# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Which Katameros readings belong to each rite book's feasts — index data only.

The five printed service books are © their publishers, so nothing here copies a
line of them.  What this builds is the other direction: for every feast a book
serves, the readings the Katameros lectionary gives that day, with the day page
they come from.  That is a link, not a transcription.

Run from the repository root:

    python3 data/extract/rites_readings.py
"""

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import calendar as cal  # noqa: E402
from katameros import rites  # noqa: E402
from katameros.lectionary import readings_for_day  # noqa: E402
from katameros.readings import Snapshot  # noqa: E402

YEAR = 1743
SYNAXARIUM = 6


def year_days(snapshot):
    """Every titled day of one Coptic year, with its readings."""
    days = []
    for month in range(1, 14):
        for day in range(1, cal.coptic_month_length(YEAR, month) + 1):
            gregorian = cal.to_gregorian(YEAR, month, day)
            data = readings_for_day(snapshot, gregorian, "ar")
            if not data.sections:
                continue
            readings = []
            for section in data.sections:
                for subsection in section["subsections"]:
                    if not subsection:
                        continue
                    for reading in subsection["readings"]:
                        if reading["type"] == SYNAXARIUM:
                            continue
                        for passage in reading["passages"]:
                            readings.append(
                                {
                                    "type": reading["type"],
                                    "service": section["title"],
                                    "book": passage["book_name"],
                                    "ref": passage["ref"],
                                }
                            )
            days.append(
                {
                    "title": data.title or "",
                    "coptic_day": day,
                    "coptic_month": month,
                    "gregorian": gregorian.isoformat(),
                    "readings": readings,
                }
            )
    return days


def main():
    snapshot = Snapshot(os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz"))
    days = year_days(snapshot)
    by_date = {(entry["coptic_month"], entry["coptic_day"]): entry for entry in days}
    out = {}
    for book in rites.books():
        keys = [key for key in book.get("feast_match", []) if key]
        matched = []
        seen = set()
        # a feast the book dates itself is taken from that day; anything else
        # (the movable fasts, and feasts the book leaves undated) is matched on
        # the day's own title
        for feast, when in (book.get("feast_dates") or {}).items():
            entry = by_date.get((when["month"], when["day"]))
            if entry and entry["title"] not in seen:
                seen.add(entry["title"])
                matched.append({**entry, "feast": feast, "date_source": "book"})
        titled = []
        for entry in days:
            if not entry["title"] or not any(key in entry["title"] for key in keys):
                continue
            if entry["title"] in seen:
                continue
            seen.add(entry["title"])
            titled.append({**entry, "feast": entry["title"], "date_source": "title"})
        # a book date whose day is titled as a different feast (a fixed feast
        # landing on a movable Sunday) is not that feast's readings; drop it
        dated = []
        for entry in matched:
            title = entry["title"]
            if title and not any(key in title for key in keys):
                continue
            if not title and any(
                t["feast"].split(" (")[0] == entry["feast"].split(" (")[0] for t in titled
            ):
                continue
            dated.append(entry)
        out[book["id"]] = dated + titled
    payload = {"coptic_year": YEAR, "books": out}
    path = os.path.join(ROOT, "data", "rites-readings.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    feasts = sum(len(v) for v in out.values())
    readings = sum(len(d["readings"]) for v in out.values() for d in v)
    print("days scanned: %d" % len(days))
    print("feasts matched: %d · readings linked: %d" % (feasts, readings))
    for book_id, entries in out.items():
        print("  %-30s %2d feasts · %3d readings" % (book_id, len(entries), sum(len(d["readings"]) for d in entries)))
        for entry in entries:
            print("      %-40s %-28s %d/%d  %s" % (entry["feast"][:40], (entry["title"] or "-")[:28], entry["coptic_day"], entry["coptic_month"], entry["gregorian"]))


if __name__ == "__main__":
    main()
