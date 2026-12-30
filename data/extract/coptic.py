# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Build data/coptic-nt.json.gz from the eBible COPBHC verse export.

Source file: derived/jsonl/copbhc.jsonl from github.com/zemdregon/uberBible,
which is eBible.org's COPBHC USFM normalised one verse per line:

    {"id": "copbhc:Matt.1.1", "text": "ⲠϪⲰⲘ …",
     "meta": {"book_osis": "Matt", "chapter": 1, "verse": 1, …}}

COPBHC is public domain (eBible.org). Nothing is changed but the shape: the
verse text is kept exactly as the source has it, capitals and punctuation
included, and the page sets it in lower case with CSS. Coptic is unicase, so
that is a display choice, not an edit to the text.

    python3 data/extract/coptic.py /path/to/copbhc.jsonl
"""

from __future__ import annotations

import collections
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "coptic-nt.json.gz")

META = {
    "source": "eBible.org COPBHC — Bohairica 1.2 (2006), Bohairic NT in standardized form, based on Horner (1898)",
    "license": "Public Domain",
    "url": "https://ebible.org/find/show.php?id=copbhc",
    "note": "Verse text only, no tokenisation. Extracted by data/extract/coptic.py; the text is unedited.",
}


def main(path: str) -> None:
    books = collections.defaultdict(lambda: collections.defaultdict(dict))
    count = 0
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            meta = row["meta"]
            books[meta["book_osis"]][str(meta["chapter"])][str(meta["verse"])] = row["text"].strip()
            count += 1
    payload = {
        "meta": dict(META, verses=count, books=len(books)),
        "books": {osis: dict(chapters) for osis, chapters in books.items()},
    }
    with gzip.open(OUT, "wt", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    print("%d verses, %d books -> %s (%d bytes)" % (count, len(books), OUT, os.path.getsize(OUT)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 data/extract/coptic.py /path/to/copbhc.jsonl")
    main(sys.argv[1])
