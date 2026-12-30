# SPDX-License-Identifier: MIT
"""The generated site keeps its promises: attribution, no external links, RTL."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import render


class GeneratedSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="katameros-test-")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "katameros.cli",
                "build",
                "--first",
                "2026-12-13",
                "--last",
                "2026-12-15",
                "--out",
                cls.out,
                "--today",
                "2026-12-13",
            ],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": os.path.join(ROOT, "src")},
            check=True,
            capture_output=True,
        )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def read(self, name):
        with open(os.path.join(self.out, name), encoding="utf-8") as handle:
            return handle.read()

    def test_author_name_is_on_every_arabic_page(self):
        for name in ("2026-12-13.html", "index.html", "calendar.html", "occasions.html"):
            self.assertIn(render.AUTHOR_AR, self.read(name), name)

    def test_arabic_pages_are_right_to_left(self):
        page = self.read("2026-12-13.html")
        self.assertIn('dir="rtl"', page)
        self.assertIn('lang="ar"', page)

    def test_no_unexpected_external_requests(self):
        for name in ("2026-12-13.html", "2026-12-13/en.html"):
            path = os.path.join(self.out, name)
            if not os.path.exists(path):
                path = os.path.join(self.out, "en", "2026-12-13.html")
            text = open(path, encoding="utf-8").read()
            for url in re.findall(r'href="(https?://[^"]+)"', text):
                self.assertTrue(
                    "katameros-api" in url
                    or "katameros.app" in url
                    or "BishoElkomos/katameros" in url
                    or "katameros.pages.dev" in url
                    or "st-takla.org" in url
                    or "copticcorner.pages.dev" in url
                    # the Bohairic Coptic text is credited where it is shown
                    or "ebible.org" in url,
                    url,
                )
            self.assertNotIn("fonts.googleapis.com", text)
            self.assertNotIn("pagead2", text)

    def test_english_page_lists_references_without_text(self):
        page = self.read("en/2026-12-13.html")
        self.assertIn("Romans", page)
        self.assertNotIn("بُولُسُ", page)

    def test_home_shows_the_readings_as_cards(self):
        page = self.read("index.html")
        self.assertIn('class="reading-cards"', page)
        self.assertGreaterEqual(page.count('<li><a href="/'), 3)

    def test_home_fills_the_page_below_the_browse_cards(self):
        page = self.read("index.html")
        self.assertIn("أقسام الموقع", page)
        # the three-day test build has no titled day ahead, so the upcoming block
        # is checked in tests/test_home.py against a synthetic index
        self.assertNotIn('<section class="upcoming"></section>', page)

    def test_the_nav_keeps_three_links_and_the_rest_behind_more(self):
        page = self.read("index.html")
        self.assertIn('class="nav-toggle"', page)
        self.assertIn("المزيد", page)

    def test_sitemap_covers_both_languages(self):
        sitemap = self.read("sitemap.xml")
        self.assertIn("/2026-12-13</loc>", sitemap)
        self.assertIn('hreflang="en" href="https://katameros.pages.dev/en/2026-12-13"', sitemap)
        self.assertIn('hreflang="en"', sitemap)


if __name__ == "__main__":
    unittest.main()
