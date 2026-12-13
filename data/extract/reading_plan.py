#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Turn the church's 2026 reading programme PDF into a day table.

The programme is the booklet of the Church of St Mary & St Mina, Minya al-Qamh
(prepared by its priests, 1742-1743 AM / 2026 AD). It is a two-page-per-month
table: one row per day, the Old Testament portion and the New Testament portion,
plus a notes column for feasts.

The PDF is typeset, not scanned, so `pdftotext -layout` gives us the rows. It
does not give them cleanly: the lam-alef ligature comes back in visual order
("األحد" for "الأحد") and a few rows are laid out with the reading before the
date. This script normalises the text, anchors each row on the expected day of
the month, and reports every row it could not read instead of guessing.

Usage:
    python3 data/extract/reading_plan.py --pdf <programme.pdf> --out data/reading-plan-2026.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from datetime import date

# The booklet's abbreviations, as printed. Where a book has both a short and a
# long form the booklet uses either, so both are listed.
BOOKS = {
    "تك": "Genesis", "تكوين": "Genesis",
    "خر": "Exodus", "خروج": "Exodus",
    "الو": "Leviticus", "الويين": "Leviticus", "الويني": "Leviticus", "لاويين": "Leviticus",
    "عد": "Numbers", "عدد": "Numbers",
    "تث": "Deuteronomy", "تثنية": "Deuteronomy",
    "يش": "Joshua", "يشوع": "Joshua",
    "قض": "Judges", "قضاة": "Judges",
    "را": "Ruth", "راعوث": "Ruth",
    "1صم": "1 Samuel", "صم": "1 Samuel", "صموئيل أول": "1 Samuel", "صموئيل": "1 Samuel",
    "2صم": "2 Samuel", "صموئيل ثان": "2 Samuel",
    "1مل": "1 Kings", "مل": "1 Kings", "ملوك أول": "1 Kings", "ملوك": "1 Kings",
    "2مل": "2 Kings", "ملوك ثان": "2 Kings",
    "1أخ": "1 Chronicles", "أخ": "1 Chronicles", "أخبار أول": "1 Chronicles", "أخبار": "1 Chronicles",
    "2أخ": "2 Chronicles", "أخبار ثان": "2 Chronicles",
    "عز": "Ezra", "عزرا": "Ezra",
    "نح": "Nehemiah", "نحميا": "Nehemiah", "حنميا": "Nehemiah",
    "أس": "Esther", "أستير": "Esther", "أستري": "Esther", "تتمة أستير": "Esther", "تتمة أستري": "Esther",
    "أي": "Job", "أيوب": "Job",
    "مز": "Psalms", "مزمور": "Psalms", "مزامير": "Psalms",
    "أم": "Proverbs", "أمثال": "Proverbs",
    "جا": "Ecclesiastes", "جامعة": "Ecclesiastes",
    "نش": "Song of Solomon", "نشيد": "Song of Solomon", "نشيد الأنشاد": "Song of Solomon",
    "أش": "Isaiah", "أشعياء": "Isaiah",
    "أر": "Jeremiah", "أرميا": "Jeremiah",
    "مراثي": "Lamentations", "مراثي أرميا": "Lamentations",
    "حز": "Ezekiel", "حزقيال": "Ezekiel",
    "دا": "Daniel", "دانيال": "Daniel", "تتمة دانيال": "Daniel",
    "هو": "Hosea", "هوشع": "Hosea",
    "يوئيل": "Joel",
    "عا": "Amos", "عاموس": "Amos",
    "عوب": "Obadiah", "عوبيديا": "Obadiah",
    "يون": "Jonah", "يونان": "Jonah",
    "مي": "Micah", "ميخا": "Micah",
    "نا": "Nahum", "ناحوم": "Nahum",
    "حب": "Habakkuk", "حبقوق": "Habakkuk",
    "صف": "Zephaniah", "صفنيا": "Zephaniah",
    "حج": "Haggai", "حجي": "Haggai",
    "زك": "Zechariah", "زكريا": "Zechariah",
    "ملا": "Malachi", "ملاخي": "Malachi", "مالخي": "Malachi",
    "طو": "Tobit", "طوبيا": "Tobit", "طوبيا": "Tobit",
    "يه": "Judith", "يهوديت": "Judith",
    "1مك": "1 Maccabees", "2مك": "2 Maccabees", "مك": "1 Maccabees",
    "مكابيني أول": "1 Maccabees", "مكابيني ثان": "2 Maccabees",
    "حك": "Wisdom of Solomon", "حكمة": "Wisdom of Solomon",
    "سي": "Sirach", "بن سيراخ": "Sirach", "يشوع بن سيراخ": "Sirach",
    "بن سرياخ": "Sirach", "يشوع بن سرياخ": "Sirach",
    "با": "Baruch", "باروخ": "Baruch",
    "مت": "Matthew", "متى": "Matthew",
    "مر": "Mark", "مرقس": "Mark",
    "لو": "Luke", "لوقا": "Luke",
    "يو": "John", "يوحنا": "John",
    "أع": "Acts", "أعمال": "Acts", "أعمال الرسل": "Acts",
    "رو": "Romans", "رومية": "Romans",
    "1كو": "1 Corinthians", "2كو": "2 Corinthians",
    "غل": "Galatians", "غالطية": "Galatians",
    "أف": "Ephesians", "أفسس": "Ephesians",
    "في": "Philippians", "فيليب": "Philippians", "فيلبي": "Philippians",
    "كو": "1 Corinthians", "كولوسي": "Colossians", "1كو": "1 Corinthians", "2كو": "2 Corinthians",
    "1تس": "1 Thessalonians", "2تس": "2 Thessalonians", "تس": "1 Thessalonians",
    "1تي": "1 Timothy", "2تي": "2 Timothy", "تي": "1 Timothy",
    "تيطس": "Titus",
    "فل": "Philemon", "فليمون": "Philemon",
    "عب": "Hebrews", "عبرانيين": "Hebrews", "عربانيني": "Hebrews",
    "يع": "James", "يعقوب": "James",
    "1بط": "1 Peter", "2بط": "2 Peter", "بط": "1 Peter",
    "1يو": "1 John", "2يو": "2 John", "3يو": "3 John",
    "يهو": "Jude", "يهوذا": "Jude",
    "رؤ": "Revelation", "الرؤيا": "Revelation",
}

BIDI = dict.fromkeys(
    map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"), None
)
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

WORD_FIXES = {
    "اإلثنني": "الإثنين",
    "الإثنني": "الإثنين",
    "اخلميس": "الخميس",
    "اجلمعة": "الجمعة",
    "مالحظات": "ملاحظات",
    "الميالد": "الميلاد",
    "العبدر": "عيد النيروز",
    "الثالثاء": "الثلاثاء",
}

WEEKDAYS = ("الأحد", "الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت")
WEEKDAY_RE = "|".join(WEEKDAYS)


def normalise(line: str) -> str:
    """Strip direction marks, fold ligatures, and undo the lam-alef reversal."""
    text = line.translate(BIDI).translate(DIGITS)
    text = unicodedata.normalize("NFKC", text).replace("\u0640", "")
    # In the extracted text the lam-alef ligature keeps its visual order, so
    # "الأ" arrives as "األ". Put it back before anything else looks at it.
    text = text.replace("األ", "الأ").replace("اإل", "الإ").replace("اآل", "الآ")
    for broken, fixed in WORD_FIXES.items():
        text = text.replace(broken, fixed)
    # The same ligature reversal inside a word: "اخلميس" for "الخميس",
    # "امليالد" for "الميلاد". A word that opens with alef + one letter + lam is
    # that shape; real "ال" words have the lam second, so they do not match.
    text = re.sub(r"(?<![\u0621-\u064A])ا([\u0621-\u064A])ل", r"ال\1", text)
    return re.sub(r"\s+", " ", text).strip()


def page_text(pdf: str, first: int, last: int) -> list[str]:
    out = subprocess.run(
        ["pdftotext", "-f", str(first), "-l", str(last), "-layout", pdf, "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [normalise(line) for line in out.split("\n") if normalise(line)]


def book_of(token: str) -> tuple[str, str] | None:
    """Longest match first, so "1كو" wins over "كو"."""
    token = token.strip(" .،()")
    for candidate in sorted(BOOKS, key=len, reverse=True):
        if token == candidate:
            return candidate, BOOKS[candidate]
    # a cell often carries a note next to the book ("صوم يونان) يونان"), so try
    # the trailing words, which is where the book name sits
    words = [w for w in re.split(r"\s+", token) if w]
    for start in range(len(words) - 1, 0, -1):
        tail = " ".join(words[start:]).strip(" .،()")
        for candidate in sorted(BOOKS, key=len, reverse=True):
            if tail == candidate:
                return candidate, BOOKS[candidate]
    return None


def split_book(text: str) -> tuple[str | None, list[int]] | None:
    """Split "تكوين 3,2,1" into the book and its chapters in reading order."""
    match = re.match(r"^([^\d]+?)\s*([\d،,\s]+)$", text.strip())
    if not match:
        return None
    book = book_of(match.group(1))
    if not book:
        return None
    chapters = [int(n) for n in re.findall(r"\d+", match.group(2))]
    # the booklet prints the chapters right to left, so restore reading order
    chapters.reverse()
    return book[1], chapters


ROW_RE = re.compile(r"(\d{1,2})\s*(%s)\s*(\d{1,2})" % WEEKDAY_RE)
# the day and weekday alone, so the Coptic day stays in the row for the parser
DAY_RE = re.compile(r"(\d{1,2})\s*(%s)" % WEEKDAY_RE)


# A footnote under the table is not a wrapped cell: it carries numbers that
# would otherwise land in the last row's chapters.
FOOTNOTE_RE = re.compile(r"يصلى|طقس|\{|\}|ش\s*1742|ملحوظة|احتفال")


def join_rows(lines):
    """Group the page's lines into one string per day, joining wrapped cells."""
    rows = []
    stopped = False
    for line in lines:
        match = ROW_RE.search(line)
        if match:
            rows.append((int(match.group(1)), line))
            stopped = False
        elif FOOTNOTE_RE.search(line):
            stopped = True
        elif rows and not stopped and not re.match(r"^(ملاحظات|ش|م|\d+$)", line):
            rows[-1] = (rows[-1][0], rows[-1][1] + " " + line)
    return rows


# Chapter counts, used only as a sanity bound: a number that cannot be a
# chapter of the book it sits next to means the split is wrong. Deuterocanonical
# additions push a few books past their Hebrew count, so the bound is generous.
MAX_CHAPTERS = {
    "Genesis": 50, "Exodus": 40, "Leviticus": 27, "Numbers": 36, "Deuteronomy": 34,
    "Joshua": 24, "Judges": 21, "Ruth": 4, "1 Samuel": 31, "2 Samuel": 24,
    "1 Kings": 22, "2 Kings": 25, "1 Chronicles": 29, "2 Chronicles": 36,
    "Ezra": 10, "Nehemiah": 13, "Esther": 16, "Job": 42, "Psalms": 151,
    "Proverbs": 31, "Ecclesiastes": 12, "Song of Solomon": 8, "Isaiah": 66,
    "Jeremiah": 52, "Lamentations": 5, "Ezekiel": 48, "Daniel": 14, "Hosea": 14,
    "Joel": 4, "Amos": 9, "Obadiah": 1, "Jonah": 4, "Micah": 7, "Nahum": 3,
    "Habakkuk": 3, "Zephaniah": 3, "Haggai": 2, "Zechariah": 14, "Malachi": 4,
    "Tobit": 14, "Judith": 16, "1 Maccabees": 16, "2 Maccabees": 15,
    "Wisdom of Solomon": 19, "Sirach": 51, "Baruch": 6, "Matthew": 28, "Mark": 16,
    "Luke": 24, "John": 21, "Acts": 28, "Romans": 16, "1 Corinthians": 16,
    "2 Corinthians": 13, "Galatians": 6, "Ephesians": 6, "Philippians": 4,
    "Colossians": 4, "1 Thessalonians": 5, "2 Thessalonians": 3, "1 Timothy": 6,
    "2 Timothy": 4, "Titus": 3, "Philemon": 1, "Hebrews": 13, "James": 5,
    "1 Peter": 5, "2 Peter": 3, "1 John": 5, "2 John": 1, "3 John": 1, "Jude": 1,
    "Revelation": 22,
}

# The books the booklet numbers with a leading digit (٢صم, ١مل, ٢أخ ...). The
# digit is the volume, not a chapter: "٢صم ٢٤" is 2 Samuel 24.
NUMBERED = {
    "صم": {1: "1 Samuel", 2: "2 Samuel"},
    "صموئيل": {1: "1 Samuel", 2: "2 Samuel"},
    "مل": {1: "1 Kings", 2: "2 Kings"},
    "ملوك": {1: "1 Kings", 2: "2 Kings"},
    "أخ": {1: "1 Chronicles", 2: "2 Chronicles"},
    "أخبار": {1: "1 Chronicles", 2: "2 Chronicles"},
    "مك": {1: "1 Maccabees", 2: "2 Maccabees"},
    # the booklet prints Corinthians as كو, with the volume digit in front
    "كو": {1: "1 Corinthians", 2: "2 Corinthians"},
}

BOOK_ALT = "|".join(sorted((re.escape(name) for name in BOOKS), key=len, reverse=True))
# A book name only counts as a whole word: "الميلاد" is a feast, not "مل".
TOKEN_RE = re.compile(
    r"(?P<book>(?<![\u0621-\u064A])(?:%s)(?![\u0621-\u064A]))|(?P<digits>\d+(?:\s*[،,]\s*\d+)*)"
    % BOOK_ALT
)


def _is_arabic(character):
    return bool(character) and "\u0621" <= character <= "\u064A"


def max_chapters(book):
    return MAX_CHAPTERS.get(book, 150)


def tokens(line):
    """Book names and digit runs, in the order the extractor laid them out.

    Each item also carries the text between it and the previous token, because
    a number standing on its own in the notes column ("50 يوم", "16 هاتور") is
    not a chapter of the book before it.
    """
    last = 0
    for match in TOKEN_RE.finditer(line):
        gap = line[last: match.start()]
        last = match.end()
        after = line[match.end(): match.end() + 1]
        if match.group("book"):
            yield "book", match.group("book"), gap, after
        else:
            yield "digits", [int(n) for n in re.findall(r"\d+", match.group("digits"))], gap, after


def resolve(book_token, ordinal):
    """Canonical book name, honouring the volume digit printed before it."""
    if book_token in NUMBERED:
        return NUMBERED[book_token].get(ordinal or 1, BOOKS[book_token])
    if ordinal and book_token in BOOKS:
        # "1صم"-style entries already carry their volume; a stray digit is a chapter
        return BOOKS[book_token]
    return BOOKS.get(book_token)


def parse_row(day, line, expected_coptic=None):
    """Read one row: the Coptic day, the portions, and any note."""
    match = DAY_RE.search(line)
    if not match:
        return {"day": day, "readings": [], "notes": "", "problems": ["no weekday in the row"]}
    # Some rows print the New Testament portion before the date; rotate those so
    # every row starts at its date, which is what the rest of the reader assumes.
    rest = (line[match.start():] + " " + line[: match.start()])
    rest = rest.replace(match.group(0), " ", 1).replace("m", " ")
    items = list(tokens(rest))

    header = []
    index = 0
    while index < len(items) and items[index][0] == "digits":
        header.extend(items[index][1])
        index += 1
    segments = []
    while index < len(items):
        if items[index][0] != "book":
            # a number that was not a chapter (a note figure) is skipped here
            index += 1
            continue
        token = items[index][1]
        index += 1
        chapters = []
        while index < len(items) and items[index][0] == "digits":
            kind, values, gap, after = items[index]
            # a number belongs to the book only while it sits right next to it
            if chapters and len(gap.strip()) > 2:
                break
            # and only while it can be a chapter of that book: "16 هاتور" in the
            # notes column is a date, not Joel 16
            bound = max_chapters(resolve(token, None) or "")
            if any(value > bound for value in values):
                break
            chapters.extend(values)
            index += 1
        segments.append({"token": token, "ordinal": None, "chapters": chapters})

    # The Coptic day and the first book's volume digit sit together before the
    # first book name, in an order the extractor does not keep.
    coptic = None
    if header:
        if len(header) == 1:
            coptic = header[0]
        else:
            pool = list(header)
            coptic = expected_coptic if expected_coptic in pool else max(pool)
            pool.remove(coptic)
            if segments and segments[0]["token"] in NUMBERED:
                for value in reversed(pool):
                    if value in (1, 2, 3):
                        segments[0]["ordinal"] = value
                        break

    # A volume digit printed before a book name often lands at the tail of the
    # previous book's chapters. Take it back, and say so, because the only way
    # to be sure is the page itself.
    assumed = []
    for position in range(1, len(segments)):
        segment = segments[position]
        previous = segments[position - 1]
        if segment["token"] not in NUMBERED or segment["ordinal"] is not None:
            continue
        if len(previous["chapters"]) > 1 and previous["chapters"][-1] in (1, 2, 3):
            segment["ordinal"] = previous["chapters"].pop()
            assumed.append(segment["token"])

    portions = []
    problems = []
    if assumed:
        problems.append("volume digit read from the previous cell: " + ", ".join(assumed))
    for segment in segments:
        book = resolve(segment["token"], segment["ordinal"])
        chapters = list(reversed(segment["chapters"]))
        if not book:
            problems.append("unknown book: " + segment["token"])
            continue
        if not chapters:
            # a book named without chapters is a note, not a portion
            continue
        over = [c for c in chapters if c > max_chapters(book)]
        if over:
            problems.append("%s: chapters past the end of the book %s" % (book, over))
        portions.append({"book": book, "book_token": segment["token"], "chapters": chapters})
    # Whatever is left once the books and numbers are gone is the notes cell:
    # a feast name on a day with no portions, or a remark beside one.
    leftover = TOKEN_RE.sub(" ", rest)
    notes = re.sub(r"[\d\s،,.()]+", " ", leftover).strip()
    if not portions and not notes:
        problems.append("no reading and no note in this row")
    return {
        "day": day,
        "coptic_day": coptic,
        "readings": portions,
        "notes": notes,
        "problems": problems,
    }


def parse_programme(pdf, first_page=6, months=12):
    """Every day of the programme, in order."""
    out = []
    expected = None
    for index in range(months):
        for page in (first_page + index * 2, first_page + index * 2 + 1):
            for day, line in join_rows(page_text(pdf, page, page)):
                row = parse_row(day, line, expected)
                if row.get("coptic_day"):
                    expected = row["coptic_day"] + 1
                out.append(row)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--json", default="")
    parser.add_argument("--first-page", type=int, default=6, help="first table page")
    args = parser.parse_args(argv)

    rows = parse_programme(args.pdf, args.first_page)
    resolved = sum(1 for row in rows for portion in row["readings"] if portion["book"])
    unresolved = [(row["day"], p["book_token"]) for row in rows for p in row["readings"] if not p["book"]]
    print("rows: %d, portions resolved: %d, unresolved: %d" % (len(rows), resolved, len(unresolved)))
    for day, token in unresolved[:20]:
        print("   unresolved book token on day %s: %r" % (day, token))
    if args.json:
        import json as _json
        _json.dump(rows, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote %s" % args.json)
    return 0


def _unused(argv=None):
    lines = page_text(args.pdf, args.first_page, args.first_page + 23)
    # a quick health report before any mapping happens
    with_m = [line for line in lines if " m " in line]
    print("lines with a reading: %d" % len(with_m))
    unknown = set()
    for line in with_m:
        for chunk in line.split(" m "):
            token = re.sub(r"[\d،,\s]+$", "", chunk).strip()
            token = re.sub(r"^[\d\s]+", "", token)
            if token and not book_of(token) and len(token) < 20:
                unknown.add(token)
    print("tokens not in the dictionary: %d" % len(unknown))
    for token in sorted(unknown)[:40]:
        print("   ", token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
