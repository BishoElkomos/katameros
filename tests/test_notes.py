# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The notes page says what the site promised: the method, the disputed days, the fixes."""

import datetime as dt
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import calendar as cal
from katameros import render

BASE = "https://katameros.pages.dev"
FIRST = dt.date(2026, 9, 11)
LAST = dt.date(2028, 9, 10)


class NotesPage(unittest.TestCase):
    def setUp(self):
        self.path_ar, self.ar = render.notes_page("ar", BASE, FIRST, LAST)
        self.path_en, self.en = render.notes_page("en", BASE, FIRST, LAST)

    def test_it_has_a_path_in_both_languages(self):
        self.assertEqual(self.path_ar, "/notes")
        self.assertEqual(self.path_en, "/en/notes")
        self.assertIn('hreflang="en"', self.ar)
        self.assertIn('hreflang="ar"', self.en)

    def test_the_arabic_page_is_right_to_left_and_signed(self):
        self.assertIn('dir="rtl"', self.ar)
        self.assertIn(render.AUTHOR_AR, self.ar)

    def test_every_disputed_day_is_named_and_linked(self):
        for item in render.NOTED_DAYS:
            year, month, day_of_month = item["coptic"]
            day = cal.to_gregorian(year, month, day_of_month)
            self.assertIn(item["ar"][0], self.ar)
            self.assertIn('href="/%s"' % day.isoformat(), self.ar)
            self.assertIn(item["en"][0], self.en)
            self.assertIn('href="/en/%s"' % day.isoformat(), self.en)

    def test_a_day_outside_the_built_range_is_named_but_not_linked(self):
        path, page = render.notes_page("ar", BASE, dt.date(2026, 12, 13), dt.date(2026, 12, 15))
        self.assertEqual(path, "/notes")
        self.assertIn(render.NOTED_DAYS[0]["ar"][0], page)
        self.assertNotIn('href="/2027-02-15"', page)

    def test_the_corrections_link_to_the_chapter_they_touch(self):
        self.assertIn('href="/bible/psalms/72"', self.ar)
        self.assertIn('href="/bible/matthew/17"', self.ar)
        self.assertIn('href="/bible/nehemiah/7"', self.ar)
        self.assertIn('href="/bible/3-john/1"', self.ar)

    def test_the_days_under_review_are_listed_with_both_sides(self):
        from katameros import disputed

        self.assertIn("أيام قيد التحقق", self.ar)
        self.assertIn("Days under review", self.en)
        first = disputed.DISPUTED[0]
        self.assertIn(first["day"], self.ar)
        self.assertIn("سبت النور", self.ar)
        self.assertIn("Joyous Saturday", self.en)
        self.assertGreater(len(disputed.DISPUTED), 10)
        # the English table carries English book names, not the Arabic ones
        self.assertIn("Corinthians", self.en)
        self.assertNotIn("كورنثوس", self.en)

    def test_it_carries_no_unexpected_external_link(self):
        import re

        allowed = (
            "katameros-api",
            "katameros.app",
            "github.com/BishoElkomos/katameros",
            "st-takla.org",
            "copticcorner.pages.dev",
            "ebible.org",
        )
        for page in (self.ar, self.en):
            for url in re.findall(r'href="(https?://[^"]+)"', page):
                if url.startswith(BASE):
                    continue
                self.assertTrue(any(token in url for token in allowed), url)


if __name__ == "__main__":
    unittest.main()
