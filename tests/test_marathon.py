# SPDX-License-Identifier: MIT
"""The reading marathon: plans that cover the Bible once, and a page that asks
the reader for nothing at all."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import bible as bib
from katameros import marathon
from katameros import render

BASE = "https://katameros.pages.dev"


class Plans(unittest.TestCase):
    def test_the_canonical_plan_has_the_sixty_six_books_once(self):
        order = marathon.CANON_OLD + marathon.CANON_NEW
        self.assertEqual(len(order), 66)
        self.assertEqual(len(set(order)), 66)

    def test_chronological_and_thematic_plans_cover_the_same_books(self):
        canon = set(marathon.CANON_OLD + marathon.CANON_NEW)
        self.assertEqual(set(marathon.CHRONO), canon)
        self.assertEqual(len(marathon.CHRONO), 66)
        themed = []
        for _, ids in marathon.THEMES:
            themed.extend(ids)
        self.assertEqual(set(themed), canon)
        self.assertEqual(len(themed), 66)

    def test_the_deuterocanonical_books_stay_apart(self):
        canon = set(marathon.CANON_OLD + marathon.CANON_NEW)
        self.assertEqual(len(marathon.DEUT), 10)
        self.assertFalse(canon & set(marathon.DEUT))

    def test_every_book_id_exists_in_the_text(self):
        known = {book["id"] for book in bib.books()}
        for book_id in marathon.CANON_OLD + marathon.CANON_NEW + marathon.DEUT:
            self.assertIn(book_id, known, book_id)

    def test_the_plan_totals_the_chapters_the_site_publishes(self):
        chapters = {book["id"]: len(book["chapters"]) for book in bib.books()}
        canon = marathon.CANON_OLD + marathon.CANON_NEW
        self.assertEqual(sum(chapters[book_id] for book_id in canon), 1189)
        self.assertEqual(sum(chapters[book_id] for book_id in marathon.CANON_NEW), 260)

    def test_the_memorisation_verses_carry_text(self):
        rows = marathon.payload()["verses"]
        self.assertGreater(len(rows), 40)
        for row in rows:
            self.assertTrue(row["t"].strip(), row["r"])
            self.assertTrue(row["r"].strip())


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path, cls.page = marathon.page("ar", BASE)

    def test_the_page_lives_at_marathon_and_is_arabic(self):
        self.assertEqual(self.path, "/marathon/")
        self.assertIn('dir="rtl"', self.page)
        self.assertIn('lang="ar"', self.page)

    def test_the_page_asks_for_no_account(self):
        for forbidden in ('type="password"', 'type="email"', 'name="email"'):
            self.assertNotIn(forbidden, self.page)

    def test_the_page_sends_nothing_anywhere(self):
        script = "".join(re.findall(r"<script>(.*?)</script>", self.page, re.S))
        for forbidden in ("fetch(", "XMLHttpRequest", "navigator.sendBeacon"):
            self.assertNotIn(forbidden, script)
        for url in re.findall(r'href="(https?://[^"]+)"', self.page):
            self.assertTrue(
                url.startswith(BASE) or url.startswith("https://copticcorner.pages.dev/"),
                url,
            )

    def test_the_progress_lives_in_the_browser(self):
        self.assertIn("localStorage", self.page)
        self.assertIn("katameros:marathon:v1", self.page)

    def test_the_page_stays_under_the_size_the_check_allows(self):
        self.assertLess(len(self.page), 200_000)

    def test_the_question_hides_the_answer_in_the_page(self):
        self.assertIn('<div class="m-quiz" id="m-quiz" hidden>', self.page)
        self.assertIn('id="m-test"', self.page)
        self.assertIn("$('m-verse-text').textContent = '';", self.page)

    def test_the_reminder_follows_the_plan(self):
        self.assertIn('id="m-remind"', self.page)
        self.assertIn('new Notification', self.page)

    def test_there_is_no_english_marathon_page(self):
        path, page = marathon.page("en", BASE)
        self.assertEqual(page, "")

    def test_the_carried_data_is_valid_json(self):
        import json

        block = re.search(
            r'<script type="application/json" id="m-data">(.*?)</script>', self.page, re.S
        ).group(1)
        data = json.loads(block.replace("<\\/", "</"))
        self.assertEqual(len(data["books"]), len(bib.books()))
        self.assertIn("canon", data["plans"])
        self.assertIn("theme", data["plans"])


class ArabicOnly(unittest.TestCase):
    def test_the_arabic_only_sections_carry_no_english_link(self):
        for path, page in (
            render.bible_index_page("ar", BASE),
            render.agpeya_index_page("ar", BASE),
            render.rites_index_page("ar", BASE),
            marathon.page("ar", BASE),
        ):
            self.assertNotIn('class="lang"', page, path)
            self.assertNotIn('hreflang="en"', page, path)


class Listening(unittest.TestCase):
    def test_the_day_page_reads_aloud_too(self):
        with open(os.path.join(ROOT, "assets", "site.js"), encoding="utf-8") as handle:
            script = handle.read()
        self.assertIn(".passage .text span.v", script)
        self.assertIn(".bible .text span.v", script)

    def test_a_chapter_page_carries_the_listen_button(self):
        path, page = render.bible_chapter_page("john", 3, "ar", BASE)
        self.assertEqual(path, "/bible/john/3")
        self.assertIn('id="listen"', page)
        self.assertIn("استمع", page)

    def test_the_script_that_reads_aloud_is_the_shared_one(self):
        with open(os.path.join(ROOT, "assets", "site.js"), encoding="utf-8") as handle:
            script = handle.read()
        self.assertIn("speechSynthesis", script)
        self.assertIn("ar-EG", script)


if __name__ == "__main__":
    unittest.main()
