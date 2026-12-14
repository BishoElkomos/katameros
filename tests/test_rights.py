# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Rights, credits and the structured data that repeats them."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import render

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


class RightsPage(unittest.TestCase):
    def setUp(self):
        self.page = render.rights_page("ar", "https://katameros.pages.dev")[1]

    def test_the_page_names_every_source(self):
        for needle in (
            "المولّد والتصميم",
            "st-takla.org",
            "katameros-api",
            "السنكسار",
            "الأجبية",
            "أميري",
            "برنامج القراءة",
        ):
            self.assertIn(needle, self.page)

    def test_the_excluded_data_is_named_and_excluded(self):
        self.assertIn("فهرس الألحان", self.page)
        self.assertIn("بيانات كتب الطقوس", self.page)
        self.assertIn("MIT", self.page)
        # the two indexes are outside the MIT licence, and the page says so
        self.assertEqual(self.page.count("مش مشمولة برخصة MIT"), 2)

    def test_source_links_render_as_links_not_escaped_text(self):
        for lang in ("ar", "en"):
            page = render.rights_page(lang, "https://katameros.pages.dev")[1]
            self.assertIn('<a href="https://st-takla.org', page)
            self.assertNotIn("&lt;a href", page)
            self.assertNotIn("[[st-takla]]", page)

    def test_the_page_explains_how_to_credit(self):
        self.assertIn("اذكر", self.page)


class Credits(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "CREDITS.md"), encoding="utf-8") as handle:
            self.text = handle.read()

    def test_credits_lists_every_shipped_source(self):
        for needle in (
            "katameros-api",
            "St-Takla.org",
            "أميري",
            "برنامج القراءة",
            "data/hymns",
            "data/rites.json",
        ):
            self.assertIn(needle, self.text)

    def test_credits_does_not_call_the_published_bible_van_dyck(self):
        # the text the site publishes is the diacritised edition, not Van Dyck
        self.assertNotIn("### ٢.٤ الكتاب المقدس — فان دايك", self.text)


class StructuredData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="katameros-ld-")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "katameros.cli",
                "build",
                "--first",
                "2026-12-13",
                "--last",
                "2026-12-14",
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

    def read(self, name):
        with open(os.path.join(self.out, name), encoding="utf-8") as handle:
            return handle.read()

    def blocks(self, name):
        return [json.loads(match) for match in LD_RE.findall(self.read(name))]

    def test_every_sampled_page_has_valid_json_ld(self):
        for name in ("2026-12-13.html", "bible/1-chronicles/1.html", "synaxarion/4/8.html", "rites.html"):
            blocks = self.blocks(name)
            self.assertTrue(blocks, name)
            for block in blocks:
                self.assertEqual(block["@context"], "https://schema.org")
                self.assertIn("license", block)
                self.assertTrue(block["license"].endswith("/rights"), name)

    def test_pages_with_borrowed_text_say_what_they_are_based_on(self):
        bible = self.blocks("bible/1-chronicles/1.html")[0]
        self.assertIn(
            "https://st-takla.org/Bibles/Download-Arabic-Bible-Doc.html", bible["isBasedOn"]
        )
        synaxarion = self.blocks("synaxarion/4/8.html")[0]
        self.assertIn("https://github.com/pierresaid/katameros-api", synaxarion["isBasedOn"])
        day = self.blocks("2026-12-13.html")[0]
        self.assertIn("https://github.com/pierresaid/katameros-api", day["isBasedOn"])

    def test_a_page_with_no_borrowed_text_has_no_basis(self):
        for block in self.blocks("rites.html"):
            self.assertNotIn("isBasedOn", block)


if __name__ == "__main__":
    unittest.main()
