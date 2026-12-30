# SPDX-License-Identifier: MIT
"""The church's reading programme on a day page: three parts, and honest gaps."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def build(first, last, out):
    subprocess.run(
        [
            sys.executable, "-m", "katameros.cli", "build",
            "--first", first, "--last", last, "--out", out, "--today", first,
        ],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": os.path.join(ROOT, "src")},
        check=True,
        capture_output=True,
    )


def read(out, path):
    with open(os.path.join(out, path), encoding="utf-8") as handle:
        return handle.read()


def programme_text(html):
    match = re.search(r'<section class="programme">(.*?)</section>', html, re.S)
    if not match:
        return None
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(1))).strip()


class Programme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.january = tempfile.mkdtemp(prefix="katameros-prog-jan-")
        build("2026-12-31", "2027-01-08", cls.january)
        cls.passover = tempfile.mkdtemp(prefix="katameros-prog-pass-")
        build("2027-04-26", "2027-05-02", cls.passover)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.january, ignore_errors=True)
        shutil.rmtree(cls.passover, ignore_errors=True)

    def test_2027_day_carries_the_three_parts(self):
        text = programme_text(read(self.january, "2027-01-01.html"))
        self.assertIsNotNone(text)
        self.assertIn("العهد القديم:", text)
        self.assertIn("العهد الجديد:", text)
        self.assertIn("مبادئ حياة:", text)

    def test_2026_day_keeps_its_two_parts(self):
        text = programme_text(read(self.january, "2026-12-31.html"))
        self.assertIsNotNone(text)
        self.assertIn("العهد القديم:", text)
        self.assertNotIn("مبادئ حياة", text)

    def test_a_day_the_booklet_leaves_empty_shows_no_list(self):
        # 26 April 2027 is in the booklet with no reading and no note at all.
        self.assertIsNone(programme_text(read(self.passover, "2027-04-26.html")))

    def test_a_day_with_only_a_feast_shows_the_feast_and_no_reading(self):
        text = programme_text(read(self.passover, "2027-04-30.html"))
        self.assertIsNotNone(text)
        self.assertIn("الجمعة العظيمة", text)
        self.assertNotIn("العهد القديم:", text)

    def test_the_english_page_names_books_in_english(self):
        text = programme_text(read(self.january, "en/2027-01-01.html"))
        self.assertIsNotNone(text)
        self.assertIn("Genesis", text)
        self.assertIn("Principles for life:", text)

    def test_each_language_declares_the_same_day(self):
        arabic = read(self.january, "2027-01-01.html")
        english = read(self.january, "en/2027-01-01.html")
        self.assertIn('hreflang="en" href="https://katameros.pages.dev/en/2027-01-01"', arabic)
        self.assertIn('hreflang="ar" href="https://katameros.pages.dev/2027-01-01"', english)


if __name__ == "__main__":
    unittest.main()
