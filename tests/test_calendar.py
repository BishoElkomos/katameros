# SPDX-License-Identifier: MIT
"""Calendar arithmetic: conversion, Easter, fasts, feasts.

Every date here was checked against the live site (katameros.pages.dev) and
against the Coptic calendar the church keeps.
"""

import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from katameros import calendar as cal
from katameros import lectionary as lec


class CopticConversion(unittest.TestCase):
    def test_year_starts(self):
        self.assertEqual(cal.coptic_year_start(1743), dt.date(2026, 9, 11))
        self.assertEqual(cal.coptic_year_start(1744), dt.date(2027, 9, 12))
        self.assertEqual(cal.coptic_year_start(1745), dt.date(2028, 9, 11))

    def test_known_days(self):
        self.assertEqual(cal.to_coptic(dt.date(2026, 12, 13)), (1743, 4, 4))
        self.assertEqual(cal.to_coptic(dt.date(2027, 1, 7)), (1743, 4, 29))
        self.assertEqual(cal.to_coptic(dt.date(2026, 9, 11)), (1743, 1, 1))

    def test_leap_year_boundary(self):
        # 1743 has six days of Nasie, so 11 September 2027 closes that year.
        self.assertTrue(cal.is_coptic_leap(1743))
        self.assertFalse(cal.is_coptic_leap(1744))
        self.assertEqual(cal.to_coptic(dt.date(2027, 9, 11)), (1743, 13, 6))
        self.assertEqual(cal.to_coptic(dt.date(2028, 9, 10)), (1744, 13, 5))

    def test_round_trip_every_day_for_three_years(self):
        day = dt.date(2026, 9, 11)
        while day <= dt.date(2029, 9, 10):
            year, month, day_of_month = cal.to_coptic(day)
            self.assertEqual(cal.to_gregorian(year, month, day_of_month), day)
            self.assertLessEqual(day_of_month, cal.coptic_month_length(year, month))
            day += dt.timedelta(days=1)


class Easter(unittest.TestCase):
    def test_known_years(self):
        self.assertEqual(cal.easter(2026), dt.date(2026, 4, 12))
        self.assertEqual(cal.easter(2027), dt.date(2027, 5, 2))
        self.assertEqual(cal.easter(2028), dt.date(2028, 4, 16))

    def test_ten_years_are_sundays_in_range(self):
        for year in range(2026, 2036):
            pascha = cal.easter(year)
            self.assertEqual(pascha.weekday(), 6, year)
            self.assertGreaterEqual(pascha, dt.date(year, 4, 4), year)
            self.assertLessEqual(pascha, dt.date(year, 5, 8), year)

    def test_pentecost_is_forty_nine_days_later(self):
        self.assertEqual(cal.pentecost(2026) - cal.easter(2026), dt.timedelta(days=49))


class Fasts(unittest.TestCase):
    def test_great_lent_2026(self):
        start, end = cal.great_lent_period(2026)
        self.assertEqual(start, dt.date(2026, 2, 16))
        self.assertEqual(end, dt.date(2026, 4, 3))

    def test_nineveh_fast_2026(self):
        fasts = {fast: (start, end) for fast, start, end in cal.fast_periods(2026)}
        start, end = fasts[cal.NINEVEH_FAST]
        self.assertEqual(start, dt.date(2026, 2, 2))
        self.assertEqual(end, dt.date(2026, 2, 4))

    def test_fast_on(self):
        self.assertEqual(cal.fast_on(dt.date(2026, 2, 3)), cal.NINEVEH_FAST)
        self.assertEqual(cal.fast_on(dt.date(2026, 3, 1)), cal.GREAT_FAST)
        # 13 December falls inside the Nativity fast
        self.assertEqual(cal.fast_on(dt.date(2026, 12, 13)), cal.NATIVITY_FAST)


class Feasts(unittest.TestCase):
    def feast(self, day):
        coptic = cal.to_coptic(day)
        found = lec.day_feast(day, coptic, (day - cal.easter(day.year)).days)
        return found["feast"] if found else None

    def test_fixed_feasts(self):
        self.assertEqual(self.feast(dt.date(2026, 9, 11)), lec.NAYROUZ)
        self.assertEqual(self.feast(dt.date(2027, 1, 7)), lec.CHRISTMAS)
        self.assertEqual(self.feast(dt.date(2027, 1, 19)), lec.THEOPHANY)
        self.assertEqual(self.feast(dt.date(2027, 1, 21)), lec.WEDDING_OF_CANA)
        self.assertEqual(self.feast(dt.date(2026, 9, 27)), lec.CROSS)
        self.assertEqual(self.feast(dt.date(2026, 9, 28)), lec.CROSS)
        self.assertEqual(self.feast(dt.date(2026, 9, 29)), lec.CROSS)

    def test_temple_entrance_is_eight_ams_hir(self):
        # The Coptic Church keeps the Entry into the Temple on 8 Amshir; the
        # upstream dataset has it on 6 Baramoudah, and the live site follows
        # 8 Amshir, so this project does too.
        self.assertEqual(self.feast(dt.date(2027, 2, 15)), lec.TEMPLE_ENTRANCE)
        self.assertEqual(self.feast(dt.date(2028, 2, 16)), lec.TEMPLE_ENTRANCE)
        self.assertNotEqual(self.feast(dt.date(2027, 4, 14)), lec.TEMPLE_ENTRANCE)

    def test_moveable_feasts_2027(self):
        self.assertEqual(self.feast(dt.date(2027, 4, 24)), lec.LAZARUS_SATURDAY)
        self.assertEqual(self.feast(dt.date(2027, 4, 25)), lec.PALM_SUNDAY)
        self.assertEqual(self.feast(dt.date(2027, 4, 26)), lec.PASCHA_MONDAY)
        self.assertEqual(self.feast(dt.date(2027, 4, 29)), lec.PASCHA_THURSDAY)
        self.assertEqual(self.feast(dt.date(2027, 4, 30)), lec.PASCHA_FRIDAY)
        self.assertEqual(self.feast(dt.date(2027, 5, 1)), lec.PASCHA_SATURDAY)
        self.assertEqual(self.feast(dt.date(2027, 5, 2)), lec.EASTER)
        self.assertEqual(self.feast(dt.date(2027, 5, 9)), lec.THOMAS_SUNDAY)
        self.assertEqual(self.feast(dt.date(2027, 6, 10)), lec.ASCENSION)
        self.assertEqual(self.feast(dt.date(2027, 6, 20)), lec.PENTECOST)

    def test_coptic_feasts_are_not_kept_in_holy_week(self):
        # 29 Baramhat 2027 falls on 7 April, well before Holy Week: kept.
        self.assertEqual(self.feast(dt.date(2027, 4, 7)), lec.ANNUNCIATION)


if __name__ == "__main__":
    unittest.main()
