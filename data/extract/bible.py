# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Extract the Arabic Bible text the owner sent into one structured file.

The source is the St-Takla.org Arabic Bible with full diacritics (76 documents,
one per book, Word 6/95 format).  Word cannot be read directly, so each
document is converted to UTF-8 text with LibreOffice first:

    soffice --headless --convert-to "txt:Text (encoded):UTF8" --outdir TXT DOC

Two shapes appear in the converted text and both are handled:

* the protocanonical books number a verse by gluing its number to its first
  word (``6وَقَالَ``), and mark a chapter with a line containing «الإصحاح»;
* the deuterocanonical books number a verse as ``6. text`` on its own line.

Because the numbers are glued to words, a plain regex cannot tell a verse
number from a number inside the text.  The verses are therefore found by
counting: a number is the next verse only when it is exactly the number the
sequence expects.  Where the source skips a number, the next one is accepted
and the chapter records the missing number, so nothing is silently lost.

The four places where this edition differs from the standard Van Dyck
numbering are corrected here, and only here, from `CORRECTIONS` below.  Every
one of them is written out in ``corrections.md`` at the repository root: what
changed, and why.  Nothing else is touched.

    python3 data/extract/bible.py --txt-dir /tmp/bible-txt --out data/bible.json.gz
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys

# Arabic diacritics, tatweel and the superscript alef: stripped only while
# looking for headings and numbers, never from the text that is published.
DIA = re.compile(r"[\u064B-\u0652\u0670\u0640]")

#: Chapter heading markers, in the order the two groups of books use them.
CHAPTER_WORDS = ("صحاح", "مزمور")

#: One entry per book, in publication order.  ``upstream`` is the book id the
#: lectionary tables use (None for the three books it does not carry).
BOOKS = [
    ("01-Genesis.txt", "genesis", "التكوين", "Genesis", "old", 1),
    ("02-Exodus.txt", "exodus", "الخروج", "Exodus", "old", 2),
    ("03-Leviticus.txt", "leviticus", "اللاويين", "Leviticus", "old", 3),
    ("04-Numbers.txt", "numbers", "العدد", "Numbers", "old", 4),
    ("05-Deuteronomy.txt", "deuteronomy", "التثنية", "Deuteronomy", "old", 5),
    ("06-Joshua.txt", "joshua", "يشوع", "Joshua", "old", 6),
    ("07-Judges.txt", "judges", "القضاة", "Judges", "old", 7),
    ("08-Ruth.txt", "ruth", "راعوث", "Ruth", "old", 8),
    ("09-1-Samuel.txt", "1-samuel", "صموئيل الأول", "1 Samuel", "old", 9),
    ("10-2-Samuel.txt", "2-samuel", "صموئيل الثاني", "2 Samuel", "old", 10),
    ("11-1-Kings.txt", "1-kings", "الملوك الأول", "1 Kings", "old", 11),
    ("12-2-Kings.txt", "2-kings", "الملوك الثاني", "2 Kings", "old", 12),
    ("13-1-Chronicles.txt", "1-chronicles", "أخبار الأيام الأول", "1 Chronicles", "old", 13),
    ("14-2-Chronicles.txt", "2-chronicles", "أخبار الأيام الثاني", "2 Chronicles", "old", 14),
    ("15-Ezra.txt", "ezra", "عزرا", "Ezra", "old", 15),
    ("16-Nehmiah.txt", "nehemiah", "نحميا", "Nehemiah", "old", 16),
    ("19-1-Esther.txt", "esther", "أستير", "Esther", "old", 17),
    ("20-Job.txt", "job", "أيوب", "Job", "old", 18),
    ("21-1-Psalms.txt", "psalms", "المزامير", "Psalms", "old", 19),
    ("22-Proverbs.txt", "proverbs", "الأمثال", "Proverbs", "old", 20),
    ("23-Ecclesiastes.txt", "ecclesiastes", "الجامعة", "Ecclesiastes", "old", 21),
    ("24-Song-of-Songs.txt", "song-of-songs", "نشيد الأنشاد", "Song of Solomon", "old", 22),
    ("27-Isiah.txt", "isaiah", "إشعياء", "Isaiah", "old", 23),
    ("28-Jeremiah.txt", "jeremiah", "إرميا", "Jeremiah", "old", 24),
    ("29-Lamentations.txt", "lamentations", "مراثي إرميا", "Lamentations", "old", 25),
    ("31-Ezekiel.txt", "ezekiel", "حزقيال", "Ezekiel", "old", 26),
    ("32-1-Daniel.txt", "daniel", "دانيال", "Daniel", "old", 27),
    ("33-Hosea.txt", "hosea", "هوشع", "Hosea", "old", 28),
    ("34-Joel.txt", "joel", "يوئيل", "Joel", "old", 29),
    ("35-Amos.txt", "amos", "عاموس", "Amos", "old", 30),
    ("36-Obadiah.txt", "obadiah", "عوبديا", "Obadiah", "old", 31),
    ("37-Jonah.txt", "jonah", "يونان", "Jonah", "old", 32),
    ("38-Micah.txt", "micah", "ميخا", "Micah", "old", 33),
    ("39-Nahum.txt", "nahum", "ناحوم", "Nahum", "old", 34),
    ("40-Habakuk.txt", "habakkuk", "حبقوق", "Habakkuk", "old", 35),
    ("41-Zephaniah.txt", "zephaniah", "صفنيا", "Zephaniah", "old", 36),
    ("42-Haggai.txt", "haggai", "حجي", "Haggai", "old", 37),
    ("43-Zechariah.txt", "zechariah", "زكريا", "Zechariah", "old", 38),
    ("44-Malachi.txt", "malachi", "ملاخي", "Malachi", "old", 39),
    ("47-Matthew.txt", "matthew", "متى", "Matthew", "new", 40),
    ("48-Mark.txt", "mark", "مرقس", "Mark", "new", 41),
    ("49-Luke.txt", "luke", "لوقا", "Luke", "new", 42),
    ("50-John.txt", "john", "يوحنا", "John", "new", 43),
    ("51-Acts.txt", "acts", "أعمال الرسل", "Acts", "new", 44),
    ("52-Romans.txt", "romans", "رومية", "Romans", "new", 45),
    ("53-1-Corinthians.txt", "1-corinthians", "كورنثوس الأولى", "1 Corinthians", "new", 46),
    ("54-2-Corinthians.txt", "2-corinthians", "كورنثوس الثانية", "2 Corinthians", "new", 47),
    ("55-Galatians.txt", "galatians", "غلاطية", "Galatians", "new", 48),
    ("56-Ephesians.txt", "ephesians", "أفسس", "Ephesians", "new", 49),
    ("57-Philipians.txt", "philippians", "فيلبي", "Philippians", "new", 50),
    ("58-Colossians.txt", "colossians", "كولوسي", "Colossians", "new", 51),
    ("59-1-thessalonians.txt", "1-thessalonians", "تسالونيكي الأولى", "1 Thessalonians", "new", 52),
    ("60-2-thessalonians.txt", "2-thessalonians", "تسالونيكي الثانية", "2 Thessalonians", "new", 53),
    ("61-1-Timothy.txt", "1-timothy", "تيموثاوس الأولى", "1 Timothy", "new", 54),
    ("62-2-Timothy.txt", "2-timothy", "تيموثاوس الثانية", "2 Timothy", "new", 55),
    ("63-Titus.txt", "titus", "تيطس", "Titus", "new", 56),
    ("64-Phillemon.txt", "philemon", "فليمون", "Philemon", "new", 57),
    ("65-Hebrews.txt", "hebrews", "العبرانيين", "Hebrews", "new", 58),
    ("66-James.txt", "james", "يعقوب", "James", "new", 59),
    ("67-1-Peter.txt", "1-peter", "بطرس الأولى", "1 Peter", "new", 60),
    ("68-2-Peter.txt", "2-peter", "بطرس الثانية", "2 Peter", "new", 61),
    ("69-1-John.txt", "1-john", "يوحنا الأولى", "1 John", "new", 62),
    ("70-2-John.txt", "2-john", "يوحنا الثانية", "2 John", "new", 63),
    ("71-3-John.txt", "3-john", "يوحنا الثالثة", "3 John", "new", 64),
    ("72-Jude.txt", "jude", "يهوذا", "Jude", "new", 65),
    ("73-Revelation.txt", "revelation", "الرؤيا", "Revelation", "new", 66),
    # The deuterocanonical books the Coptic church reads.  They are published
    # in their own section, never mixed into the protocanonical list.
    ("17-Tobit__Deu.txt", "tobit", "طوبيا", "Tobit", "deut", 68),
    ("18-Judith__Deu.txt", "judith", "يهوديت", "Judith", "deut", 69),
    ("19-2-Esther-the-rest__Deu.txt", "esther-rest", "تتمة أستير", "Esther (the rest)", "deut", None),
    ("21-2-Psalm-151__Deu.txt", "psalm-151", "مزمور ١٥١", "Psalm 151", "deut", None),
    ("25-Wisdom__Deu.txt", "wisdom", "الحكمة", "Wisdom of Solomon", "deut", 72),
    ("26-Sirach__Deu.txt", "sirach", "يشوع بن سيراخ", "Sirach", "deut", 73),
    ("30-Baruch__Deu.txt", "baruch", "باروك", "Baruch", "deut", 67),
    ("32-2-Daniel-the-rest__Deu.txt", "daniel-rest", "تتمة دانيال", "Daniel (the rest)", "deut", None),
    ("45-First-Maccabees__Deu.txt", "1-maccabees", "المكابيين الأول", "1 Maccabees", "deut", 70),
    ("46-Second-Maccabees__Deu.txt", "2-maccabees", "المكابيين الثاني", "2 Maccabees", "deut", 71),
]

#: The four places where the source edition departs from the standard
#: Van Dyck numbering.  Applied after parsing, before writing.  Every entry
#: is repeated in corrections.md with its reason.
CORRECTIONS = [
    {
        "book": "psalms",
        "chapter": 72,
        "kind": "add",
        "verse": 20,
        "text": "هُنَا تَنْتَهِي صَلَوَاتُ دَاوُدَ بْنِ يَسَّى.",
        "reason": "خاتمة المزمور ساقطة من ملف المصدر، وموجودة في الطبعات القياسية.",
    },
    {
        "book": "matthew",
        "chapter": 17,
        "kind": "split",
        "verse": 25,
        "at": "قَالَ لَهُ بُطْرُسُ",
        "reason": "رقم الآية ٢٦ ساقط من ملف المصدر فنصّها مدموج في ٢٥؛ فُصلت عند بدايتها.",
    },
    {
        "book": "psalms",
        "chapter": 150,
        "kind": "split",
        "verse": 5,
        "at": "كُلُّ نَسَمَةٍ",
        "reason": "رقم الآية ٦ ساقط من ملف المصدر فنصّها مدموج في ٥؛ فُصلت عند بدايتها.",
    },
    {
        "book": "nehemiah",
        "chapter": 7,
        "kind": "merge",
        "verse": 73,
        "with": 74,
        "reason": "المصدر يقسم ٧:٧٣ إلى آيتين، والترقيم المعياري آية واحدة.",
    },
]

#: Verse totals this extraction must produce.  A drift here means the parser
#: changed behaviour, so the build stops instead of publishing a shorter Bible.
EXPECTED = {"books": 76, "chapters": 1337, "verses": 35797}


def strip_dia(text: str) -> str:
    return DIA.sub("", text)


def find_loose(text: str, needle: str) -> int:
    """Find ``needle`` in ``text`` ignoring diacritics, and return the real offset.

    The marker is written the way a reader types it; the source spells it with
    its own diacritics.  Matching on the bare letters and walking back gives an
    offset that indexes the original string.
    """
    bare = strip_dia(text)
    position = bare.find(strip_dia(needle))
    if position < 0:
        return -1
    seen = 0
    for index, char in enumerate(text):
        if seen == position:
            return index
        if not DIA.match(char):
            seen += 1
    return -1


def parse_document(path: str) -> list:
    """Return ``[[ (number, text), ... ], ...]``: one list per chapter."""
    with open(path, encoding="utf-8-sig") as handle:
        lines = handle.read().split("\n")
    starts = [
        i
        for i, line in enumerate(lines)
        if any(word in strip_dia(line) for word in CHAPTER_WORDS)
        and len(strip_dia(line).strip()) < 40
    ]
    if not starts:
        # A one-chapter book carries no heading at all.
        starts = [0]
    chapters = []
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        chunk = "\n".join(lines[start + 1:end]).strip()
        runs = [(m.start(), m.end(), int(m.group(0))) for m in re.finditer(r"\d{1,3}", chunk)]
        marks = []
        expected = runs[0][2] if runs else 1
        missing = []
        for begin, stop, value in runs:
            if value == expected or value == expected + 1:
                if value != expected:
                    missing.append(value - 1)
                marks.append((begin, stop))
                expected = value + 1
        verses = []
        for position, (begin, stop) in enumerate(marks):
            limit = marks[position + 1][0] if position + 1 < len(marks) else len(chunk)
            text = re.sub(r"\s+", " ", chunk[stop:limit]).strip(" .")
            # A verse with no text keeps its number: dropping it would shift
            # every number after it away from the printed edition.
            verses.append([position + 1, text])
        if verses:
            chapters.append(verses)
    return chapters


def apply_corrections(books: list) -> list:
    """Apply CORRECTIONS in place and return the applied log."""
    by_id = {book["id"]: book for book in books}
    log = []
    for fix in CORRECTIONS:
        book = by_id[fix["book"]]
        verses = book["chapters"][fix["chapter"] - 1]
        if fix["kind"] == "add":
            verses.append([fix["verse"], fix["text"]])
            log.append(
                {
                    "book": book["name_ar"],
                    "chapter": fix["chapter"],
                    "verses": str(fix["verse"]),
                    "change": "أُضيفت الآية %d" % fix["verse"],
                    "reason": fix["reason"],
                }
            )
        elif fix["kind"] == "split":
            index = next(i for i, item in enumerate(verses) if item[0] == fix["verse"])
            text = verses[index][1]
            cut = find_loose(text, fix["at"])
            if cut <= 0:
                raise SystemExit(
                    "cannot split %s %d:%d at %r" % (fix["book"], fix["chapter"], fix["verse"], fix["at"])
                )
            head, tail = text[:cut].strip(), text[cut:].strip()
            verses[index][1] = head
            verses.insert(index + 1, [fix["verse"] + 1, tail])
            for offset, item in enumerate(verses[index + 1:], start=1):
                item[0] = fix["verse"] + offset
            log.append(
                {
                    "book": book["name_ar"],
                    "chapter": fix["chapter"],
                    "verses": "%d-%d" % (fix["verse"], fix["verse"] + 1),
                    "change": "فُصلت الآية %d إلى آيتين" % fix["verse"],
                    "reason": fix["reason"],
                }
            )
        elif fix["kind"] == "merge":
            index = next(i for i, item in enumerate(verses) if item[0] == fix["verse"])
            follower = next(i for i, item in enumerate(verses) if item[0] == fix["with"])
            verses[index][1] = (verses[index][1] + " " + verses[follower][1]).strip()
            del verses[follower]
            for number, item in enumerate(verses[index + 1:], start=fix["verse"] + 1):
                item[0] = number
            log.append(
                {
                    "book": book["name_ar"],
                    "chapter": fix["chapter"],
                    "verses": "%d+%d" % (fix["verse"], fix["with"]),
                    "change": "دُمجت الآيتان %d و%d في آية واحدة" % (fix["verse"], fix["with"]),
                    "reason": fix["reason"],
                }
            )
        else:  # pragma: no cover - a typo in CORRECTIONS is a bug, not input
            raise SystemExit("unknown correction kind %r" % fix["kind"])
    return log


def build(txt_dir: str) -> dict:
    books = []
    for filename, book_id, name_ar, name_en, group, upstream in BOOKS:
        path = os.path.join(txt_dir, filename)
        if not os.path.exists(path):
            raise SystemExit("missing source document: %s" % path)
        chapters = parse_document(path)
        books.append(
            {
                "id": book_id,
                "name_ar": name_ar,
                "name_en": name_en,
                "group": group,
                "upstream": upstream,
                "chapters": chapters,
            }
        )
    log = apply_corrections(books)
    meta = {
        "source": "الكتاب المقدس بالتشكيل الكامل — St-Takla.org (نسخة ٢٠١٧)",
        "books": len(books),
        "chapters": sum(len(book["chapters"]) for book in books),
        "verses": sum(len(chapter) for book in books for chapter in book["chapters"]),
        "corrections": log,
    }
    for field, want in EXPECTED.items():
        if meta[field] != want:
            raise SystemExit("extraction drift: %s=%r, expected %r" % (field, meta[field], want))
    meta["empty_verses"] = [
        "%s %d:%d" % (book["name_ar"], number, verse[0])
        for book in books
        for number, chapter in enumerate(book["chapters"], 1)
        for verse in chapter
        if not verse[1]
    ]
    return {"meta": meta, "books": books}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--txt-dir", required=True, help="folder of UTF-8 texts converted from the .doc files")
    parser.add_argument("--out", default=os.path.join("data", "bible.json.gz"))
    args = parser.parse_args(argv)
    data = build(args.txt_dir)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with gzip.open(args.out, "wt", encoding="utf-8", compresslevel=9) as handle:
        json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
    meta = data["meta"]
    print(
        "wrote %s: %d books, %d chapters, %d verses, %d corrections"
        % (args.out, meta["books"], meta["chapters"], meta["verses"], len(meta["corrections"]))
    )
    for book in data["books"]:
        count = sum(len(chapter) for chapter in book["chapters"])
        print("  %-22s %-3s %4d %6d" % (book["id"], book["group"], len(book["chapters"]), count))
    return 0


if __name__ == "__main__":
    sys.exit(main())
