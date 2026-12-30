# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The church's reading programme (2026, 2027), looked up by date.

The programme is the booklet of the Church of St Mary & St Mina, Minya al-Qamh:
one row per day with a portion from the Old Testament and one from the New.
`data/extract/reading_plan.py` reads it out of the PDF; this module serves the
result to the site, so a day page can show what the programme asks for today
next to the day's lectionary readings.

Every row was checked against the printed page before it was published here;
the rows the extractor could not read cleanly are marked in the data file and
are simply not shown.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from functools import lru_cache

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(HERE, "data")
DEFAULT_PATH = os.path.join(DATA_DIR, "programme-2026.json")

#: The order the programme's three portions are shown in, with their labels.
KINDS = (
    ("old", "العهد القديم", "Old Testament"),
    ("new", "العهد الجديد", "New Testament"),
    ("principles", "مبادئ حياة", "Principles for life"),
)

#: How the programme's books are written out in Arabic on the site.
BOOK_NAMES = {
    "Genesis": "تكوين", "Exodus": "خروج", "Leviticus": "لاويين", "Numbers": "عدد",
    "Deuteronomy": "تثنية", "Joshua": "يشوع", "Judges": "قضاة", "Ruth": "راعوث",
    "1 Samuel": "صموئيل أول", "2 Samuel": "صموئيل ثان", "1 Kings": "ملوك أول",
    "2 Kings": "ملوك ثان", "1 Chronicles": "أخبار أول", "2 Chronicles": "أخبار ثان",
    "Ezra": "عزرا", "Nehemiah": "نحميا", "Esther": "أستير", "Job": "أيوب",
    "Psalms": "مزامير", "Proverbs": "أمثال", "Ecclesiastes": "جامعة",
    "Song of Solomon": "نشيد الأنشاد", "Isaiah": "أشعياء", "Jeremiah": "أرميا",
    "Lamentations": "مراثي أرميا", "Ezekiel": "حزقيال", "Daniel": "دانيال",
    "Hosea": "هوشع", "Joel": "يوئيل", "Amos": "عاموس", "Obadiah": "عوبديا",
    "Jonah": "يونان", "Micah": "ميخا", "Nahum": "ناحوم", "Habakkuk": "حبقوق",
    "Zephaniah": "صفنيا", "Haggai": "حجي", "Zechariah": "زكريا", "Malachi": "ملاخي",
    "Tobit": "طوبيا", "Judith": "يهوديت", "1 Maccabees": "مكابيين أول",
    "2 Maccabees": "مكابيين ثان", "Wisdom of Solomon": "الحكمة", "Sirach": "يشوع بن سيراخ",
    "Baruch": "باروخ", "Matthew": "متى", "Mark": "مرقس", "Luke": "لوقا",
    "John": "يوحنا", "Acts": "أعمال الرسل", "Romans": "رومية",
    "1 Corinthians": "كورنثوس أولى", "2 Corinthians": "كورنثوس ثانية",
    "Galatians": "غلاطية", "Ephesians": "أفسس", "Philippians": "فيلبي",
    "Colossians": "كولوسي", "1 Thessalonians": "تسالونيكي أولى",
    "2 Thessalonians": "تسالونيكي ثانية", "1 Timothy": "تيموثاوس أولى",
    "2 Timothy": "تيموثاوس ثانية", "Titus": "تيطس", "Philemon": "فليمون",
    "Hebrews": "عبرانيين", "James": "يعقوب", "1 Peter": "بطرس أولى",
    "2 Peter": "بطرس ثانية", "1 John": "يوحنا أولى", "2 John": "يوحنا ثانية",
    "3 John": "يوحنا ثالثة", "Jude": "يهوذا", "Revelation": "الرؤيا",
}

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

#: The 2027 booklet writes its books in Arabic, so the English side needs the
#: way back. Built from BOOK_NAMES with the booklet's spellings normalised.
_EXTRA_EN = {
    "أخبار الأيام أول": "1 Chronicles", "أخبار الأيام ثان": "2 Chronicles",
    "تتمة أستير": "Esther (additions)", "تتمة دانيال": "Daniel (additions)",
}


def _normalise_arabic_book(name: str) -> str:
    name = name.strip()
    if name.startswith("ال") and len(name) > 2:
        name = name[2:]
    for long, short in (("الأولى", "أولى"), ("الأول", "أول"), ("الثانية", "ثانية"), ("الثاني", "ثان")):
        name = name.replace(long, short)
    return name


_ENGLISH_BOOKS = {_normalise_arabic_book(ar): en for en, ar in BOOK_NAMES.items()}
_ENGLISH_BOOKS.update(_EXTRA_EN)


def english_book(name: str) -> str:
    """The English name of a book the programme writes in Arabic, or the same name."""
    return _ENGLISH_BOOKS.get(_normalise_arabic_book(name), name)


@lru_cache(maxsize=4)
def load(path: str = DEFAULT_PATH) -> dict:
    """The whole programme, keyed by ISO date."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return {day["date"]: day for day in data["days"]}


def path_for(year: int) -> str:
    """The data file for one calendar year, whether or not it exists."""
    return os.path.join(DATA_DIR, "programme-%d.json" % year)


def load_year(year: int) -> dict:
    """The programme for a year, or nothing when that year has no booklet yet."""
    path = path_for(year)
    if not os.path.exists(path):
        return {}
    return load(path)


def _chapters(chapters, lang: str) -> str:
    if lang == "ar":
        return "، ".join(str(n) for n in chapters).translate(ARABIC_DIGITS)
    return ", ".join(str(n) for n in chapters)


def portions(day: _dt.date, lang: str = "ar", path: str | None = None) -> list:
    """The programme's portions for a day, each with the part it belongs to.

    The 2026 booklet has two portions a day, the 2027 booklet three: the Old
    Testament, the New Testament, and what it calls «مبادئ حياة». A portion
    the extractor could not read as book + chapters keeps the printed text in
    ``raw`` and is shown exactly as printed.
    """
    rows = load(path) if path else load_year(day.year)
    row = rows.get(day.isoformat())
    if not row:
        return []
    out = []
    for index, portion in enumerate(row["portions"]):
        book = portion["book"]
        name = BOOK_NAMES.get(book, book) if lang == "ar" else english_book(book)
        kind = portion.get("kind") or ("old" if index == 0 else "new")
        if portion.get("chapters"):
            label = "%s %s" % (name, _chapters(portion["chapters"], lang))
        else:
            label = portion.get("raw") or name
        out.append(
            {
                "book": name,
                "chapters": list(portion.get("chapters") or []),
                "kind": kind,
                "label": label,
                "raw": portion.get("raw", ""),
            }
        )
    return out


def note(day: _dt.date, path: str | None = None) -> str:
    """The programme's note for a day, usually a feast name."""
    rows = load(path) if path else load_year(day.year)
    return (rows.get(day.isoformat()) or {}).get("note", "")


def covered(day: _dt.date, path: str | None = None) -> bool:
    rows = load(path) if path else load_year(day.year)
    return day.isoformat() in rows
