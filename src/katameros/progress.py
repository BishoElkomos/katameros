# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The day list the reading-progress record is indexed by.

The record lives on the reader's device: one bit per day of the year, in the
order that year's programme prints them. This module produces that order at
build time, so a day page can turn its own date into a bit index and know how
many days of the year actually ask for a reading.

A day whose row carries no portion (a feast, or the Holy Week) stays in the
list with ``h`` false: it can never be missed, and it never enters the
denominator.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from functools import lru_cache

from . import programme


def years() -> list:
    """Every calendar year that has a programme data file, oldest first."""
    out = []
    for name in os.listdir(programme.DATA_DIR):
        if name.startswith("programme-") and name.endswith(".json"):
            stem = name[len("programme-") : -len(".json")]
            if stem.isdigit():
                out.append(int(stem))
    return sorted(out)


@lru_cache(maxsize=8)
def year_days(year: int) -> tuple:
    """One entry per date in the year, in order, with whether it asks for a reading."""
    rows = programme.load_year(year)
    return tuple(
        {"d": day, "h": bool(row.get("portions"))}
        for day, row in sorted(rows.items())
    )


def index_of(day: _dt.date, year: int | None = None) -> int:
    """The day's position in its year's list, or -1 when the year has no row."""
    year = year or day.year
    return _positions(year).get(day.isoformat(), -1)


@lru_cache(maxsize=8)
def _positions(year: int) -> dict:
    """Date to bit index for one year, built once per build."""
    return {item["d"]: index for index, item in enumerate(year_days(year))}


def counts(year: int) -> dict:
    """How long the year is, and how many of its days ask for a reading."""
    days = year_days(year)
    return {"days": len(days), "with_reading": sum(1 for item in days if item["h"])}


def payload(year: int) -> str:
    """The JSON the page fetches: the day list and nothing else."""
    return json.dumps(
        {"v": 1, "year": year, "days": year_days(year)},
        ensure_ascii=False,
        separators=(",", ":"),
    )
