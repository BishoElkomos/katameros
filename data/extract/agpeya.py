#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Read the Agpeya (the book of the seven hours) out of its SQLite database.

The text is the Agpeya as published by the abanoubha/agpeya project (MIT,
Copyright (c) 2023 Abanoub Hanna): a `prayers` table of titled pieces and a
`prayers_order` table that says which pieces make up each hour and in what
order. The wording is copied out untouched; this script only groups it.

Usage:
    curl -L -o /tmp/agpeya.db \
        https://raw.githubusercontent.com/abanoubha/agpeya/main/app/src/main/assets/agpeya
    python3 data/extract/agpeya.py --db /tmp/agpeya.db --out data/agpeya.json
"""

from __future__ import annotations

import argparse
import json
import sqlite3

#: The seven hours, in the order the book prints them, with their Arabic names.
HOURS = [
    ("prime", "باكر", "Prime"),
    ("terce", "الثالثة", "Terce"),
    ("sext", "السادسة", "Sext"),
    ("none", "التاسعة", "None"),
    ("vespers", "الغروب", "Vespers"),
    ("compline", "النوم", "Compline"),
    ("midnight", "نصف الليل", "Midnight"),
]

#: Which database group belongs to which hour. Midnight is printed in three
#: watches; they are kept in one page, in order.
GROUPS = {
    "prime": ["Prime"],
    "terce": ["Terce"],
    "sext": ["Sext"],
    "none": ["None"],
    "vespers": ["Vespers"],
    "compline": ["Compline"],
    "midnight": ["Midnight_1", "Midnight_2", "Midnight_3"],
}


def read(db: str) -> dict:
    con = sqlite3.connect(db)
    cur = con.cursor()
    cur.execute("SELECT prayer_key, title, content FROM prayers")
    pieces = {key: {"title": title, "text": content} for key, title, content in cur.fetchall()}

    hours = []
    for slug, name_ar, name_en in HOURS:
        cur.execute(
            "SELECT prayer_key FROM prayers_order WHERE prayer IN (%s) ORDER BY prayer_order"
            % ",".join("?" * len(GROUPS[slug])),
            GROUPS[slug],
        )
        sections = []
        for (key,) in cur.fetchall():
            piece = pieces.get(key)
            if not piece or not (piece["text"] or "").strip():
                continue
            sections.append(
                {
                    "key": key,
                    "title": piece["title"].strip(),
                    "text": piece["text"],
                }
            )
        hours.append({"slug": slug, "name_ar": name_ar, "name_en": name_en, "sections": sections})
    return {
        "source": {
            "name": "abanoubha/agpeya",
            "url": "https://github.com/abanoubha/agpeya",
            "licence": "MIT",
            "copyright": "Copyright (c) 2023 Abanoub Hanna",
        },
        "hours": hours,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--out", default="data/agpeya.json")
    args = parser.parse_args(argv)
    data = read(args.db)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=0)
    for hour in data["hours"]:
        print("%-10s %-10s %2d sections" % (hour["slug"], hour["name_ar"], len(hour["sections"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
