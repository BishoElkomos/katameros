# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The day list the progress record is indexed by."""

import datetime as dt
import json
import unittest

from katameros import progress


class YearDaysTests(unittest.TestCase):
    def test_the_year_is_complete_and_in_order(self):
        days = progress.year_days(2027)
        self.assertEqual(len(days), 365)
        self.assertEqual(days[0]["d"], "2027-01-01")
        self.assertEqual(days[-1]["d"], "2027-12-31")
        self.assertEqual([d["d"] for d in days], sorted(d["d"] for d in days))

    def test_a_feast_is_in_the_list_and_asks_for_no_reading(self):
        by_date = {d["d"]: d["h"] for d in progress.year_days(2027)}
        self.assertFalse(by_date["2027-01-07"], "عيد الميلاد")
        self.assertTrue(by_date["2027-01-01"])

    def test_the_denominator_leaves_the_feasts_out(self):
        tally = progress.counts(2027)
        self.assertEqual(tally["days"], 365)
        self.assertEqual(tally["with_reading"], 365 - 9)


class IndexTests(unittest.TestCase):
    def test_first_and_last_day(self):
        self.assertEqual(progress.index_of(dt.date(2027, 1, 1)), 0)
        self.assertEqual(progress.index_of(dt.date(2027, 12, 31)), 364)

    def test_a_day_outside_the_programme_is_minus_one(self):
        self.assertEqual(progress.index_of(dt.date(2031, 6, 1)), -1)


class PayloadTests(unittest.TestCase):
    def test_payload_carries_the_day_list(self):
        data = json.loads(progress.payload(2027))
        self.assertEqual(data["v"], 1)
        self.assertEqual(data["year"], 2027)
        self.assertEqual(len(data["days"]), 365)
        self.assertEqual(data["days"][0], {"d": "2027-01-01", "h": True})

    def test_years_lists_the_files_that_exist(self):
        self.assertIn(2027, progress.years())


if __name__ == "__main__":
    unittest.main()
