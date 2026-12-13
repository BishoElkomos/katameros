# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Coptic calendar arithmetic.

Everything here is pure Python and dependency free.  The rules are the ones the
Coptic Church actually uses, and they are the same rules the upstream
katameros-api applies (it delegates them to NodaTime); the tests in
``tests/test_calendar.py`` pin them against dates published on the live site.

Two calendars meet here:

* the Coptic calendar: twelve 30-day months plus a short thirteenth month
  (Nasie / النسئ) of five days, six in the year before a leap year;
* the Gregorian calendar used for the dates visitors type.

Moveable days hang off Easter, which is computed with the Alexandrian
computus the Coptic Church follows, not the Western one.
"""

from __future__ import annotations

import datetime as _dt

#: Fixed date (Rata Die: day 1 = 0001-01-01) of 1 Thout 1 AM.
COPTIC_EPOCH = 103605

THOUT, BABAH, HATOUR, KIAHK, TOUBAH, AMSHIR = 1, 2, 3, 4, 5, 6
BARAMHAT, BARAMOUDAH, BASHANS, BAOUNAH, ABIB, MISRA, NASIE = 7, 8, 9, 10, 11, 12, 13

MONTH_NAMES_AR = (
    "توت",
    "بابه",
    "هاتور",
    "كيهك",
    "طوبة",
    "أمشير",
    "برمهات",
    "برمودة",
    "بشنس",
    "بؤونة",
    "أبيب",
    "مسرى",
    "النسئ",
)
MONTH_NAMES_EN = (
    "Thout",
    "Babah",
    "Hatour",
    "Kiahk",
    "Toubah",
    "Amshir",
    "Baramhat",
    "Baramoudah",
    "Bashans",
    "Baounah",
    "Abib",
    "Misra",
    "Nasie",
)

WEEKDAY_NAMES_AR = (
    "الاثنين",
    "الثلاثاء",
    "الأربعاء",
    "الخميس",
    "الجمعة",
    "السبت",
    "الأحد",
)
WEEKDAY_NAMES_EN = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


# --------------------------------------------------------------------------- #
# Gregorian <-> Coptic
# --------------------------------------------------------------------------- #
def is_coptic_leap(coptic_year: int) -> bool:
    """A Coptic year has six days of Nasie when (year mod 4) == 3."""
    return coptic_year % 4 == 3


def coptic_month_length(coptic_year: int, month: int) -> int:
    if month == NASIE:
        return 6 if is_coptic_leap(coptic_year) else 5
    return 30


def _rata_die(gregorian: _dt.date) -> int:
    return gregorian.toordinal()


def _from_rata_die(rd: int) -> _dt.date:
    return _dt.date.fromordinal(rd)


def _year_start(coptic_year: int) -> int:
    """Rata Die number of 1 Thout of a Coptic year."""
    return COPTIC_EPOCH + 365 * (coptic_year - 1) + coptic_year // 4


def to_coptic(gregorian: _dt.date) -> tuple[int, int, int]:
    """Gregorian date -> (coptic_year, coptic_month, coptic_day)."""
    rd = _rata_die(gregorian)
    year = (4 * (rd - COPTIC_EPOCH) + 3) // 1461 + 1
    # The closed-form year can land one year off at the boundary of a leap
    # year, so step it until the day really falls inside it.
    while rd < _year_start(year):
        year -= 1
    while rd >= _year_start(year + 1):
        year += 1
    offset = rd - _year_start(year)
    month = offset // 30 + 1
    day = offset % 30 + 1
    return year, month, day


def to_gregorian(coptic_year: int, month: int, day: int) -> _dt.date:
    """(coptic_year, month, day) -> Gregorian date."""
    rd = COPTIC_EPOCH - 1 + 365 * (coptic_year - 1) + coptic_year // 4 + 30 * (month - 1) + day
    return _from_rata_die(rd)


def coptic_year_start(coptic_year: int) -> _dt.date:
    return to_gregorian(coptic_year, THOUT, 1)


def coptic_year_of(gregorian: _dt.date) -> int:
    return to_coptic(gregorian)[0]


def resolve_in_gregorian_year(month: int, day: int, gregorian_year: int) -> _dt.date:
    """The Gregorian date of a Coptic month/day inside a given Gregorian year.

    A Coptic year starts in September, so January belongs to the Coptic year
    that began the previous September.  Asking for "Kiahk 29 in 2027" means the
    Kiahk that falls inside 2027, which is the Coptic year that began in 2026.
    """
    coptic_year = coptic_year_of(_dt.date(gregorian_year, 1, 1))
    candidate = to_gregorian(coptic_year, month, day)
    if candidate.year != gregorian_year:
        candidate = to_gregorian(coptic_year + 1, month, day)
    return candidate


# --------------------------------------------------------------------------- #
# Easter (Alexandrian computus, as the Coptic Church keeps it)
# --------------------------------------------------------------------------- #
def easter(gregorian_year: int) -> _dt.date:
    """Orthodox Easter Sunday for a Gregorian year, as a Gregorian date."""
    a = gregorian_year % 19
    b = gregorian_year % 4
    c = gregorian_year % 7
    x = (19 * a + 16) % 30
    y = (2 * b + 4 * c + 6 * x) % 7
    return _dt.date(gregorian_year, 3, 31) + _dt.timedelta(days=x + y + 3)


def pentecost(gregorian_year: int) -> _dt.date:
    return easter(gregorian_year) + _dt.timedelta(days=49)


# --------------------------------------------------------------------------- #
# Fasting periods
# --------------------------------------------------------------------------- #
NATIVITY_FAST, NINEVEH_FAST, GREAT_FAST, APOSTLES_FAST, ST_MARY_FAST = 1, 2, 3, 4, 5


def fast_periods(gregorian_year: int) -> list[tuple[int, _dt.date, _dt.date]]:
    """Start and end of every fasting period that touches a Gregorian year.

    A fast belongs to the year it starts in: the Nativity fast begins in
    November and runs into January.
    """
    pascha = easter(gregorian_year)
    return [
        (NINEVEH_FAST, pascha - _dt.timedelta(days=69), pascha - _dt.timedelta(days=67)),
        (GREAT_FAST, pascha - _dt.timedelta(days=55), pascha - _dt.timedelta(days=9)),
        (
            APOSTLES_FAST,
            pascha + _dt.timedelta(days=50),
            resolve_in_gregorian_year(ABIB, 4, gregorian_year),
        ),
        (
            ST_MARY_FAST,
            resolve_in_gregorian_year(MISRA, 1, gregorian_year),
            resolve_in_gregorian_year(MISRA, 15, gregorian_year),
        ),
        (
            NATIVITY_FAST,
            resolve_in_gregorian_year(HATOUR, 16, gregorian_year),
            _dt.date(gregorian_year + 1, 1, 6),
        ),
    ]


def great_lent_period(gregorian_year: int) -> tuple[_dt.date, _dt.date]:
    pascha = easter(gregorian_year)
    return pascha - _dt.timedelta(days=55), pascha - _dt.timedelta(days=9)


def fast_on(day: _dt.date) -> int | None:
    """Which fast covers this date, if any (fasts do not overlap)."""
    for year in (day.year - 1, day.year, day.year + 1):
        for fast_id, start, end in fast_periods(year):
            if start <= day <= end:
                return fast_id
    return None


# --------------------------------------------------------------------------- #
# Small helpers used by the lectionary rules
# --------------------------------------------------------------------------- #
def sundays_elapsed_in_month(coptic_date: tuple[int, int, int]) -> int:
    """How many Sundays have fallen in this Coptic month up to and including today."""
    year, month, day = coptic_date
    count = 0
    for d in range(1, day + 1):
        if to_gregorian(year, month, d).weekday() == 6:  # Sunday
            count += 1
    return count


def is_last_sunday_of_month(coptic_date: tuple[int, int, int]) -> bool:
    year, month, day = coptic_date
    return to_gregorian(year, month, day).weekday() == 6 and day + 7 > 30


def coptic_weekday(gregorian: _dt.date) -> int:
    """0 = Monday ... 6 = Sunday, matching Python's weekday()."""
    return gregorian.weekday()


def month_name(month: int, lang: str) -> str:
    return (MONTH_NAMES_AR if lang == "ar" else MONTH_NAMES_EN)[month - 1]


def weekday_name(gregorian: _dt.date, lang: str) -> str:
    names = WEEKDAY_NAMES_AR if lang == "ar" else WEEKDAY_NAMES_EN
    return names[gregorian.weekday()]
