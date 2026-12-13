# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The rite books library: what each printed service book covers, as data only.

A book records its title, the feasts it serves, its printed page count and the
order of its sections with their printed page numbers.  It carries no text from
the books: those are © their publishers, and publishing their words needs their
permission.  Only the structure (names, order, page numbers) is published here.
"""

from __future__ import annotations

import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
DATA = os.path.join(_ROOT, "data", "rites.json")

_cache = None


def _load() -> dict:
    global _cache
    if _cache is None:
        with open(DATA, encoding="utf-8") as handle:
            _cache = json.load(handle)
    return _cache


def notice() -> str:
    """The rights line every rite page carries."""
    return _load()["notice"]


def books() -> list:
    """The five books, in the order the library lists them."""
    return _load()["books"]


def book(slug: str):
    """One book by its slug, or None."""
    for item in books():
        if item["id"] == slug:
            return item
    return None


COUNT_WORDS = {
    0: "صفر",
    1: "واحد",
    2: "اثنان",
    3: "ثلاثة",
    4: "أربعة",
    5: "خمسة",
    6: "ستة",
    7: "سبعة",
    8: "ثمانية",
    9: "تسعة",
    10: "عشرة",
    11: "أحد عشر",
    12: "اثنا عشر",
}


def count_word(number: int) -> str:
    """A small count as an Arabic word.

    Arabic-Indic ٥ is a bare circle and reads as a zero at small sizes, so the
    number of sections is written out rather than set in digits.
    """
    return COUNT_WORDS.get(int(number), str(number))


def match_day(title: str) -> list:
    """The books that serve a day whose occasion title is ``title``.

    Matching is on the occasion name the lectionary gives the day, so a feast
    that one book covers links straight to that book.  A day can match more
    than one book (the Nativity and its circumcision, for instance).
    """
    text = "" if title is None else str(title)
    if not text.strip():
        return []
    found = []
    for item in books():
        if any(key and key in text for key in item.get("feast_match", [])):
            found.append(item)
    return found
