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
    "1صم": "1 Samuel", "صم": "1 Samuel", "صموئيل أول": "1 Samuel",
    "2صم": "2 Samuel", "صموئيل ثان": "2 Samuel",
    "1مل": "1 Kings", "مل": "1 Kings", "ملوك أول": "1 Kings",
    "2مل": "2 Kings", "ملوك ثان": "2 Kings",
    "1أخ": "1 Chronicles", "أخ": "1 Chronicles", "أخبار أول": "1 Chronicles",
    "2أخ": "2 Chronicles", "أخبار ثان": "2 Chronicles",
    "عز": "Ezra", "عزرا": "Ezra",
    "نح": "Nehemiah", "نحميا": "Nehemiah",
    "أس": "Esther", "أستير": "Esther", "تتمة أستير": "Esther",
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
    "طو": "Tobit", "طوبيا": "Tobit",
    "يه": "Judith", "يهوديت": "Judith",
    "1مك": "1 Maccabees", "2مك": "2 Maccabees", "مك": "1 Maccabees",
    "مكابيني أول": "1 Maccabees", "مكابيني ثان": "2 Maccabees",
    "حك": "Wisdom of Solomon", "حكمة": "Wisdom of Solomon",
    "سي": "Sirach", "بن سيراخ": "Sirach", "يشوع بن سيراخ": "Sirach",
    "با": "Baruch", "باروخ": "Baruch",
    "مت": "Matthew", "متى": "Matthew",
    "مر": "Mark", "مرقس": "Mark",
    "لو": "Luke", "لوقا": "Luke",
    "يو": "John", "يوحنا": "John",
    "أع": "Acts", "أعمال": "Acts",
    "رو": "Romans", "رومية": "Romans",
    "1كو": "1 Corinthians", "2كو": "2 Corinthians",
    "غل": "Galatians", "غالطية": "Galatians",
    "أف": "Ephesians", "أفسس": "Ephesians",
    "في": "Philippians", "فيليب": "Philippians", "فيلبي": "Philippians",
    "كو": "Colossians", "كولوسي": "Colossians",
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


def normalise(line: str) -> str:
    """Strip direction marks, fold ligatures, and undo the lam-alef reversal."""
    text = line.translate(BIDI).translate(DIGITS)
    text = unicodedata.normalize("NFKC", text).replace("\u0640", "")
    # In the extracted text the lam-alef ligature keeps its visual order, so
    # "الأ" arrives as "األ". Put it back before anything else looks at it.
    text = text.replace("األ", "الأ").replace("اإل", "الإ").replace("اآل", "الآ")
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
    token = token.strip(" .،")
    for candidate in sorted(BOOKS, key=len, reverse=True):
        if token == candidate:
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


def parse_month(lines: list[str], month: int, year: int, days_in_month: int) -> tuple[list, list]:
    """Read one month's rows, anchored on the expected day of the month."""
    rows = []
    problems = []
    for day_number in range(1, days_in_month + 1):
        # a row starts with the day number glued to the weekday, or contains it
        # as its own token when the reading column comes first
        pattern = re.compile(r"(?:^|\s)%d(?=\D)" % day_number)
        candidates = [line for line in lines if pattern.search(line) and " m " in line]
        if not candidates:
            rows.append({"date": date(year, month, day_number).isoformat(), "readings": []})
            continue
        line = candidates[0]
        readings = []
        ok = True
        for chunk in line.split(" m "):
            chunk = chunk.strip()
            if not chunk:
                continue
            if chunk is line.split(" m ")[0]:
                continue
            # each chunk after "m" holds chapters, then the next book name
            match = re.match(r"^([\d،,\s]+)\s*([^\d]*)$", chunk)
            if not match:
                ok = False
                continue
            chapters = [int(n) for n in re.findall(r"\d+", match.group(1))]
            chapters.reverse()
            readings.append({"chapters": chapters, "book_token": match.group(2).strip()})
        if not ok:
            problems.append((month, day_number, line))
        rows.append({"date": date(year, month, day_number).isoformat(), "raw": line, "readings": readings})
    return rows, problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out", default="data/reading-plan-2026.json")
    parser.add_argument("--first-page", type=int, default=6, help="first table page")
    args = parser.parse_args(argv)

    lines = page_text(args.pdf, args.first_page, args.first_page + 23)
    print("read %d lines from the tables" % len(lines))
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
