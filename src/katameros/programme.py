# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The church's 2026 reading programme, looked up by date.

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
DEFAULT_PATH = os.path.join(HERE, "data", "programme-2026.json")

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


@lru_cache(maxsize=4)
def load(path: str = DEFAULT_PATH) -> dict:
    """The whole programme, keyed by ISO date."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return {day["date"]: day for day in data["days"]}


def _chapters(chapters, lang: str) -> str:
    text = "، ".join(str(n) for n in chapters)
    return text.translate(ARABIC_DIGITS) if lang == "ar" else text


def portions(day: _dt.date, lang: str = "ar", path: str = DEFAULT_PATH) -> list:
    """The programme's portions for a day: a name and a chapter list each."""
    row = load(path).get(day.isoformat())
    if not row:
        return []
    out = []
    for portion in row["portions"]:
        book = portion["book"]
        name = BOOK_NAMES.get(book, book) if lang == "ar" else book
        out.append(
            {
                "book": name,
                "chapters": list(portion["chapters"]),
                "label": "%s %s" % (name, _chapters(portion["chapters"], lang)),
            }
        )
    return out


def note(day: _dt.date, path: str = DEFAULT_PATH) -> str:
    """The programme's note for a day, usually a feast name."""
    row = load(path).get(day.isoformat())
    return (row or {}).get("note", "")


def covered(day: _dt.date, path: str = DEFAULT_PATH) -> bool:
    return day.isoformat() in load(path)
