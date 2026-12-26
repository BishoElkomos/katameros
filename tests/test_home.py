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
        for href in ("/synaxarion", "/agpeya", "/bible", "/rites"):
            self.assertIn('href="%s"' % href, self.page)

    def test_the_today_block_can_move_to_the_visitors_day(self):
        # The site is generated once per build, so the day baked into the home
        # page freezes until the next deploy. The page has to be able to
        # re-point the block at the visitor's real Cairo date in the browser,
        # and still offer a way in when JavaScript is off.
        self.assertIn('id="today"', self.page)
        self.assertIn('data-day="2026-12-14"', self.page)
        self.assertIn('data-lang="ar"', self.page)
        self.assertIn('id="today-link"', self.page)
        self.assertIn('id="today-readings"', self.page)
        self.assertIn("Africa/Cairo", self.page)
        self.assertIn("<noscript>", self.page)
        self.assertIn('href="/calendar"', self.page)
        # The label goes inside JavaScript: it has to be a quoted string literal,
        # or the whole script is a syntax error and the page silently keeps the
        # day it was built on.
        self.assertIn('l.textContent="افتح قراءات اليوم كاملة";', self.page)
        english = render.home_page(
            self.snapshot, self.day, "en", "https://katameros.pages.dev", self.index
        )[1]
        self.assertIn('data-lang="en"', english)
        self.assertIn("l.textContent=\"Open today\u2019s full readings\";", english)

    def test_the_nav_puts_the_three_first_and_hides_the_rest(self):
        ordered = [href for href, _ in render.ordered_nav("ar")]
        self.assertEqual(ordered[:3], ["/", "/agpeya", "/synaxarion"])
        self.assertIn('class="nav-rest"', self.page)


if __name__ == "__main__":
    unittest.main()
