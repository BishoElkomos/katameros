# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The Bohairic Coptic text shown under the Arabic reading.

Source: eBible.org **COPBHC** — *Bohairica 1.2* (2006), the Bohairic New
Testament in standardized form, based on Horner's edition of 1898. Public
domain. ``data/extract/coptic.py`` turns the verse-level source into
``data/coptic-nt.json.gz``; this module only looks verses up.

Why this source and not a treebank corpus: the corpora that carry the Bohairic
text do not carry verse numbers. Their sentences are editorial, not versified,
so a verse could only be guessed at. COPBHC is versified by construction, so
every Coptic verse sits beside the Arabic verse with the same number or is not
shown at all.

The Coptic is Bohairic and covers the 27 books of the New Testament: 7,956
verses. Its numbering agrees with the Arabic edition this site reads from on
7,951 of 7,956 verses. The five that do not agree are the known versification
variants at the end of a chapter (Acts 19:41, 2 Cor 13:14 and 1 Tim 6:22 exist
in the Arabic only; Rev 12:18 in the Coptic only). A verse with no Coptic
counterpart is shown in Arabic alone, never with a guessed alignment.

The data file is build-time only. Nothing here is shipped to the browser: a
day page carries just the verses that page shows.
"""

from __future__ import annotations

import gzip
import html
import json
import os
from functools import lru_cache

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_PATH = os.path.join(HERE, "data", "coptic-nt.json.gz")

SOURCE_URL = "https://ebible.org/find/show.php?id=copbhc"

#: How the books this site reads are named in the Coptic source.
OSIS = {
    "Matthew": "Matt",
    "Mark": "Mark",
    "Luke": "Luke",
    "John": "John",
    "Acts": "Acts",
    "Romans": "Rom",
    "1 Corinthians": "1Cor",
    "2 Corinthians": "2Cor",
    "Galatians": "Gal",
    "Ephesians": "Eph",
    "Philippians": "Phil",
    "Colossians": "Col",
    "1 Thessalonians": "1Thess",
    "2 Thessalonians": "2Thess",
    "1 Timothy": "1Tim",
    "2 Timothy": "2Tim",
    "Titus": "Titus",
    "Philemon": "Phlm",
    "Hebrews": "Heb",
    "James": "Jas",
    "1 Peter": "1Pet",
    "2 Peter": "2Pet",
    "1 John": "1John",
    "2 John": "2John",
    "3 John": "3John",
    "Jude": "Jude",
    "Revelation": "Rev",
}


@lru_cache(maxsize=1)
def _data():
    with gzip.open(DEFAULT_PATH, "rt", encoding="utf-8") as handle:
        return json.load(handle)["books"]


def verse(osis: str, chapter: int, number: int) -> str:
    """The Coptic of one verse, or "" when the source does not have it."""
    book = _data().get(osis)
    if not book:
        return ""
    return book.get(str(chapter), {}).get(str(number), "")


def passage_block(passage: dict) -> str:
    """The Coptic of one passage as a block under the Arabic, or ""."""
    from . import bible as bib

    entry = bib.for_upstream(passage["book"])
    if not entry:
        return ""
    osis = OSIS.get(entry["name_en"])
    if not osis:
        return ""
    rows = []
    for number, _text in passage["verses"]:
        coptic = verse(osis, passage["chapter"], number)
        if coptic:
            rows.append(
                '<span class="cv"><i>%s</i> %s</span>' % (number, html.escape(coptic))
            )
    if not rows:
        return ""
    return (
        '<div class="coptext" lang="cop" dir="ltr">'
        '<p class="coplabel" dir="rtl">النص القبطي (بحيري)</p>'
        '<p class="copl">%s</p></div>' % " ".join(rows)
    )
