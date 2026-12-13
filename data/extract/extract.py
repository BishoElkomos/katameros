#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Extract a compact data snapshot from the upstream Katameros database.

The upstream project (https://github.com/pierresaid/katameros-api, MIT) ships a
95 MB SQLite file.  We only need a slice of it, and we want the repository to
stay small enough to clone quickly, so this script writes one gzipped JSON file
holding exactly what the generator reads:

  * the four lectionary reference tables (annual, Sunday, Great Lent, Pentecost)
  * the full verse text of the two Bibles we publish (Arabic Van Dyck, NKJV)
  * book names, section/sub-section/reading metadata, feast and fast names
  * the Synaxarium (Arabic + English)
  * the versification offsets used when a Bible numbers Psalms differently

Usage:
    python3 data/extract.py --db /path/to/KatamerosDatabase.db

The output is deterministic: the same database always produces the same bytes
(same gzip mtime, same key order), so regenerating the snapshot shows up as a
real change in git rather than noise.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import sqlite3
import sys
from datetime import date

# Languages we publish: 3 = Arabic, 2 = English.
# Bible 11 = Van Dyck (Arabic), Bible 2 = NKJV (English).
LANGUAGES = (3, 2)
BIBLES = (11, 2)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(REPO_ROOT, "data", "katameros-snapshot.json.gz")

READING_REF_COLUMNS = (
    "V_Psalm_Ref",
    "V_Gospel_Ref",
    "M_Psalm_Ref",
    "M_Gospel_Ref",
    "P_Gospel_Ref",
    "C_Gospel_Ref",
    "X_Gospel_Ref",
    "L_Psalm_Ref",
    "L_Gospel_Ref",
    "Prophecy",
)

#: The annual and Sunday tables have no Prophecy column upstream: there it is a
#: computed property that always returns null.
ANNUAL_COLUMNS = READING_REF_COLUMNS[:-1]


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rows(cur: sqlite3.Cursor, sql: str, params=()):
    return cur.execute(sql, params).fetchall()


def extract_lectionary(cur: sqlite3.Cursor) -> dict:
    """The four lectionary tables, keyed the way the generator looks them up."""
    out = {}

    annual = {}
    for row in rows(
        cur,
        "SELECT Month_Number, Day, " + ", ".join(ANNUAL_COLUMNS) + " FROM AnnualReadings",
    ):
        month, day = row[0], row[1]
        refs = dict(zip(ANNUAL_COLUMNS, row[2:]))
        annual["%d.%d" % (month, day)] = {k: v for k, v in refs.items() if v}
    out["annual"] = annual

    sunday = {}
    for row in rows(
        cur,
        "SELECT Month_Number, Day, " + ", ".join(ANNUAL_COLUMNS) + " FROM SundayReadings",
    ):
        month, nth = row[0], row[1]
        refs = dict(zip(ANNUAL_COLUMNS, row[2:]))
        sunday["%d.%d" % (month, nth)] = {k: v for k, v in refs.items() if v}
    out["sunday"] = sunday

    lent = {}
    for row in rows(
        cur,
        "SELECT Week, DayOfWeek, " + ", ".join(READING_REF_COLUMNS) + " FROM GreatLentReadings",
    ):
        week, dow = row[0], row[1]
        refs = dict(zip(READING_REF_COLUMNS, row[2:]))
        lent["%d.%d" % (week, dow)] = {k: v for k, v in refs.items() if v}
    out["great_lent"] = lent

    pentecost = {}
    for row in rows(
        cur,
        "SELECT Week, DayOfWeek, " + ", ".join(ANNUAL_COLUMNS) + " FROM PentecostReadings",
    ):
        week, dow = row[0], row[1]
        refs = dict(zip(ANNUAL_COLUMNS, row[2:]))
        pentecost["%d.%d" % (week, dow)] = {k: v for k, v in refs.items() if v}
    out["pentecost"] = pentecost

    return out


def extract_verses(cur: sqlite3.Cursor) -> dict:
    """Verse text per Bible, grouped by book and chapter.

    Shape: {"11": {"19.118": [[26, "..."], [27, "..."]]}}
    Numbers are stored as-is; the versification offset is applied at render
    time exactly as the upstream API does.
    """
    out = {}
    for bible_id in BIBLES:
        chapters: dict[str, list] = {}
        for book_id, chapter, number, text in cur.execute(
            "SELECT BookId, Chapter, Number, Text FROM Verses WHERE BibleId = ? "
            "ORDER BY BookId, Chapter, Number",
            (bible_id,),
        ):
            key = "%d.%d" % (book_id, chapter)
            chapters.setdefault(key, []).append([number, text])
        out[str(bible_id)] = chapters
    return out


def extract_books(cur: sqlite3.Cursor) -> dict:
    books = {str(bid): name for bid, name in rows(cur, "SELECT Id, Name FROM Books")}
    translations = {}
    for lang in LANGUAGES:
        translations[str(lang)] = {
            str(book_id): text
            for book_id, text in rows(
                cur,
                "SELECT BookId, Text FROM BooksTranslations WHERE LanguageId = ?",
                (lang,),
            )
        }
    return {"names": books, "translations": translations}


def _nested(pairs) -> dict:
    """(first, second, text) rows -> {first: {second: text}} with string keys."""
    out: dict = {}
    for first, second, text in pairs:
        out.setdefault(str(first), {})[str(second)] = text
    return out


def extract_metadata(cur: sqlite3.Cursor) -> dict:
    """Section / sub-section / reading titles, introductions and conclusions."""
    out = {}
    for lang in LANGUAGES:
        out[str(lang)] = {
            "sections": _nested(
                rows(
                    cur,
                    "SELECT SectionsId, SectionsMetadatasId, Text FROM "
                    "SectionsMetadatasTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            ),
            "subsections": _nested(
                rows(
                    cur,
                    "SELECT SubSectionsId, SubSectionsMetadatasId, Text FROM "
                    "SubSectionsMetadatasTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            ),
            "readings": _nested(
                rows(
                    cur,
                    "SELECT ReadingId, ReadingsMetadatasId, Text FROM "
                    "ReadingsMetadatasTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            ),
            "sentences": {
                str(sid): text
                for sid, text in rows(
                    cur,
                    "SELECT SentenceId, Text FROM SentencesTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            },
            "feasts": {
                str(fid): text
                for fid, text in rows(
                    cur,
                    "SELECT FeastId, Text FROM FeastsTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            },
            "fasts": {
                str(fid): text
                for fid, text in rows(
                    cur,
                    "SELECT FastId, Text FROM FastsTranslations WHERE LanguageId = ?",
                    (lang,),
                )
            },
        }
    return out


def extract_synaxarium(cur: sqlite3.Cursor) -> dict:
    """Synaxarium entries per language, keyed "month.day" and kept in order."""
    out = {}
    for lang in LANGUAGES:
        entries: dict[str, list] = {}
        for day, month, order, title, text, story_id in cur.execute(
            "SELECT Day, Month, \"Order\", Title, Text, StoryId FROM Synaxarium "
            "WHERE LanguageId = ? ORDER BY Month, Day, \"Order\"",
            (lang,),
        ):
            entries.setdefault("%d.%d" % (month, day), []).append(
                {"order": order, "title": title, "text": text, "story_id": story_id}
            )
        out[str(lang)] = entries
    return out


def extract_bibles(cur: sqlite3.Cursor) -> dict:
    return {
        str(bid): {"name": name, "language": lang, "scheme": scheme}
        for bid, name, lang, scheme in rows(
            cur, "SELECT Id, Name, LanguageId, VersificationSchemeId FROM Bibles"
        )
    }


def extract_versification(cur: sqlite3.Cursor) -> list:
    return [
        [scheme, book, chapter, offset]
        for scheme, book, chapter, offset in rows(
            cur,
            "SELECT VersificationSchemeId, BookId, Chapter, \"Offset\" FROM VerseRefMappings",
        )
    ]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="path to KatamerosDatabase.db")
    parser.add_argument("--out", default=DEFAULT_OUT, help="output .json.gz path")
    parser.add_argument("--source-commit", default="", help="upstream git commit (optional)")
    args = parser.parse_args(argv)

    if not os.path.exists(args.db):
        print("database not found: %s" % args.db, file=sys.stderr)
        return 2

    con = sqlite3.connect(args.db)
    con.text_factory = str
    cur = con.cursor()

    snapshot = {
        "meta": {
            "generated": date.today().isoformat(),
            "source": "https://github.com/pierresaid/katameros-api",
            "source_commit": args.source_commit,
            "database_sha256": sha256_of(args.db),
            "database_bytes": os.path.getsize(args.db),
            "languages": list(LANGUAGES),
            "bibles": list(BIBLES),
        },
        "bibles": extract_bibles(cur),
        "books": extract_books(cur),
        "metadata": extract_metadata(cur),
        "lectionary": extract_lectionary(cur),
        "verses": extract_verses(cur),
        "synaxarium": extract_synaxarium(cur),
        "versification": extract_versification(cur),
    }
    con.close()

    payload = json.dumps(
        snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0) as handle:
        handle.write(payload)
    data = buffer.getvalue()
    with open(args.out, "wb") as handle:
        handle.write(data)

    print(
        "wrote %s: %.2f MB JSON -> %.2f MB gzip"
        % (args.out, len(payload) / 1e6, len(data) / 1e6)
    )
    print("snapshot sha256: %s" % hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
