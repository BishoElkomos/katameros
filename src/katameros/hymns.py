# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The hymn index: names, books and pages, as data only.

The index records what a hymn is called and where it sits in its printed book.
It carries no hymn text: the books are © Mena Sobhy, and publishing their words
needs his permission.  See data/hymns/open-issues.md for the review state.
"""

from __future__ import annotations

import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
INDEX = os.path.join(_ROOT, "data", "hymns", "index.json")

UNKNOWN = "غير محدد"
DASH = "—"
ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
COPYRIGHT = (
    "الأسماء والصفحات بيانات فهرس. نصوص الكتب حقوق محفوظة © مينا صبحي، "
    "والنشر الحرفي موقوف على إذن المؤلف."
)


def _clean(value) -> str:
    text = "" if value is None else str(value).strip()
    if text in ("", "—", "-", "None"):
        return UNKNOWN
    return text


def _dash(value) -> str:
    """An attribute the index does not record yet reads as a dash, not a word."""
    text = _clean(value)
    return DASH if text == UNKNOWN else text


def season_of(book: str) -> str:
    """The book's name alone: «السنوي», «كيهك والميلاد».

    The number stays in the index, where it orders the rows; on the page it only
    added noise, and the Arabic-Indic zero reads as a stray dot in this font.
    """
    label = book.replace("— ", "").strip()
    return re.sub(r"^\d+\s+", "", label).strip()


def rows() -> list[dict]:
    """Every indexed hymn, newest review state included, as plain data."""
    with open(INDEX, encoding="utf-8") as handle:
        data = json.load(handle)
    out = []
    for row in data["rows"]:
        out.append(
            {
                "title": row["title"].strip(),
                "book": season_of(row["book"]),
                "kind": _clean(row.get("kind")),
                "tune": _dash(row.get("tune")),
                "notation": _dash(row.get("notation")),
                "page": "" if row.get("printed_page") in (None, "", "—") else str(row["printed_page"]),
                "pdf": row.get("pdf_page"),
                "state": row.get("verified") or "",
                "verified": row.get("verified") == "نهائي",
            }
        )
    return out


def site_json() -> str:
    """The data file the /hymns page filters in the browser."""
    return json.dumps(
        {"rows": rows(), "copyright": COPYRIGHT},
        ensure_ascii=False,
        separators=(",", ":"),
    )
