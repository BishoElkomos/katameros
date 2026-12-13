# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The Arabic Bible the site reads from, and the pages that publish it.

The text is the fully diacritised edition the owner sent, extracted by
``data/extract/bible.py`` into ``data/bible.json.gz``: 76 books, 1,337
chapters, 35,797 verses.  It is the text the readings are shown from, so what
a reader sees on a day page and what they see in the Bible section cannot
drift apart.

Three things this module keeps straight:

* the books the lectionary tables number (1-73) are mapped to the books here,
  so a reading reference resolves to the same text the section shows;
* the deuterocanonical books stand in their own group, never mixed into the
  protocanonical list;
* two verses of Sirach 29 carry a number but no text in the source.  Their
  numbers are kept (dropping them would shift the rest of the chapter away
  from the printed edition) and they are skipped when rendering.
"""

from __future__ import annotations

import gzip
import json
import os
from functools import lru_cache

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_PATH = os.path.join(HERE, "data", "bible.json.gz")

GROUPS = {
    "old": "العهد القديم",
    "new": "العهد الجديد",
    "deut": "الأسفار القانونية الثانية",
}
GROUP_NOTE = {
    "deut": "أسفار تقرأها الكنيسة القبطية وتستشهد بها في طقوسها، منفصلة عن الأسفار القانونية.",
}


@lru_cache(maxsize=2)
def load(path: str = DEFAULT_PATH) -> dict:
    """Read the extracted text once and index it both ways."""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        data = json.load(handle)
    data["by_id"] = {book["id"]: book for book in data["books"]}
    data["by_upstream"] = {
        book["upstream"]: book for book in data["books"] if book["upstream"] is not None
    }
    return data


def books(group: str | None = None, path: str = DEFAULT_PATH) -> list:
    items = load(path)["books"]
    if group is None:
        return items
    return [book for book in items if book["group"] == group]


def book(book_id: str, path: str = DEFAULT_PATH):
    return load(path)["by_id"].get(book_id)


def for_upstream(upstream_id: int, path: str = DEFAULT_PATH):
    """The book the lectionary calls ``upstream_id``, if this text has it."""
    return load(path)["by_upstream"].get(upstream_id)


def chapter(book_id: str, number: int, path: str = DEFAULT_PATH) -> list:
    """Verses of one chapter as ``[[number, text], ...]``, empty texts dropped."""
    entry = book(book_id, path)
    if entry is None or not 1 <= number <= len(entry["chapters"]):
        return []
    return [[n, text] for n, text in entry["chapters"][number - 1] if text]


def meta(path: str = DEFAULT_PATH) -> dict:
    return load(path)["meta"]
