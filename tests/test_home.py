# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The home page: reading cards, the nearest feasts, and the nav."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import calendar as cal
from katameros import render
from katameros.readings import Snapshot

DATA = os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz")


class HomePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = Snapshot(DATA)
        cls.day = datetime.date(2026, 12, 14)
        cls.index = {}
        for offset, title in ((12, "عيد الميلاد"), (21, "عيد الختان"), (60, "عيد الغطاس")):
            later = cls.day + datetime.timedelta(days=offset)
            year, month, day_of_month = cal.to_coptic(later)
            cls.index[later] = {
                "coptic_year": year,
                "coptic_month": month,
                "coptic_day": day_of_month,
                "title": title,
            }
        cls.page = render.home_page(
            cls.snapshot, cls.day, "ar", "https://katameros.pages.dev", cls.index
        )[1]

    def test_readings_are_cards_that_link_to_the_reading(self):
        self.assertIn('class="reading-cards"', self.page)
        self.assertIn("/2026-12-14#r-", self.page)
        for label in ("مزمور", "إنجيل", "البولس", "الكاثوليكون", "الإبركسيس"):
            self.assertIn("<b>%s</b>" % label, self.page)

    def test_the_nearest_feasts_fill_the_page(self):
        self.assertIn("أقرب الأعياد والمناسبات", self.page)
        self.assertIn("عيد الميلاد", self.page)
        self.assertIn("عيد الغطاس", self.page)

    def test_the_sections_of_the_site_are_listed(self):
        self.assertIn("أقسام الموقع", self.page)
        for href in ("/synaxarion", "/agpeya", "/bible", "/hymns", "/rites"):
            self.assertIn('href="%s"' % href, self.page)

    def test_the_nav_puts_the_three_first_and_hides_the_rest(self):
        ordered = [href for href, _ in render.ordered_nav("ar")]
        self.assertEqual(ordered[:3], ["/", "/agpeya", "/synaxarion"])
        self.assertIn('class="nav-rest"', self.page)


if __name__ == "__main__":
    unittest.main()
