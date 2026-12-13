# SPDX-License-Identifier: MIT
"""The Arabic Bible the owner sent: what it contains, and what the site shows."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import bible as bib
from katameros import render

DIA = re.compile(r"[\u064B-\u0652\u0670\u0640]")


def bare(text):
    """Compare Arabic without diacritics: the source and the page agree on letters."""
    return DIA.sub("", text)
from katameros.readings import Snapshot

DATA = os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz")
SNAPSHOT = Snapshot(DATA)


class Text(unittest.TestCase):
    def test_the_whole_bible_is_there(self):
        meta = bib.meta()
        self.assertEqual(meta["books"], 76)
        self.assertEqual(meta["chapters"], 1337)
        self.assertEqual(meta["verses"], 35797)

    def test_the_protocanonical_books_keep_their_counts(self):
        for book_id, chapters, verses in (
            ("genesis", 50, 1533),
            ("psalms", 150, 2461),
            ("matthew", 28, 1071),
            ("revelation", 22, 404),
        ):
            entry = bib.book(book_id)
            self.assertEqual(len(entry["chapters"]), chapters, book_id)
            self.assertEqual(sum(len(chapter) for chapter in entry["chapters"]), verses, book_id)

    def test_the_deuterocanonical_books_stand_apart(self):
        self.assertEqual(len(bib.books("old")), 39)
        self.assertEqual(len(bib.books("new")), 27)
        self.assertEqual(len(bib.books("deut")), 10)
        ids = {book["id"] for book in bib.books("deut")}
        self.assertIn("sirach", ids)
        self.assertIn("tobit", ids)
        self.assertNotIn("sirach", {book["id"] for book in bib.books("old")})

    def test_the_corrections_are_the_ones_written_down(self):
        self.assertEqual(len(bib.meta()["corrections"]), 4)
        psalm = bib.chapter("psalms", 72)
        self.assertEqual(len(psalm), 20)
        self.assertTrue(psalm[-1][1].startswith("هُنَا تَنْتَهِي"))
        matthew = bib.chapter("matthew", 17)
        self.assertEqual(len(matthew), 27)
        self.assertTrue(matthew[25][1].startswith("قَالَ لَهُ بُطْرُسُ"))
        self.assertEqual(len(bib.chapter("psalms", 150)), 6)
        self.assertEqual(len(bib.chapter("nehemiah", 7)), 73)
        self.assertEqual(bib.chapter("nehemiah", 7)[-1][0], 73)

    def test_a_verse_with_no_text_keeps_its_number(self):
        verses = bib.book("sirach")["chapters"][28]
        self.assertEqual(len(verses), 35)
        self.assertEqual([number for number, _ in verses if not _], [16, 17])


class Readings(unittest.TestCase):
    def test_arabic_readings_use_this_text(self):
        verses = SNAPSHOT.verses_for("11", 1, 1)
        self.assertEqual(verses[0][1], bib.chapter("genesis", 1)[0][1])

    def test_english_readings_keep_the_upstream_text(self):
        english = SNAPSHOT.verses_for("2", 1, 1)
        self.assertTrue(english[0][1].startswith("In the beginning"))

    def test_every_verse_shown_on_a_day_page_comes_from_the_source(self):
        texts = {
            book["id"]: {text for chapter in book["chapters"] for _, text in chapter if text}
            for book in bib.books()
        }
        names = {
            SNAPSHOT.book_name(book_id, "ar"): book
            for book_id, book in SNAPSHOT.bible["by_upstream"].items()
        }
        import datetime as dt

        for day in (dt.date(2026, 12, 13), dt.date(2027, 2, 24), dt.date(2028, 4, 16)):
            _, page = render.day_page(SNAPSHOT, day, "ar", render.DEFAULT_BASE, day, day)
            for block in page.split('<div class="passage">')[1:]:
                head = re.search(r'<p class="ref">(?:<a [^>]*>)?([^<]+)', block)
                self.assertIsNotNone(head)
                book = names.get(head.group(1))
                self.assertIsNotNone(book, head.group(1))
                for text in re.findall(r'<span class="v"><i>[^<]*</i> ([^<]*)</span>', block):
                    plain = text.replace("&amp;", "&").replace("&quot;", '"')
                    self.assertIn(plain, texts[book["id"]], "%s %s" % (day, head.group(1)))


class Pages(unittest.TestCase):
    def test_the_index_lists_the_three_groups(self):
        path, page = render.bible_index_page("ar", render.DEFAULT_BASE)
        self.assertEqual(path, "/bible")
        for group in ("العهد القديم", "العهد الجديد", "الأسفار القانونية الثانية"):
            self.assertIn(group, page)
        self.assertIn('href="/bible/genesis"', page)
        self.assertIn('href="/bible/sirach"', page)

    def test_a_chapter_page_carries_the_verses_and_its_neighbours(self):
        path, page = render.bible_chapter_page("psalms", 23, "ar", render.DEFAULT_BASE)
        self.assertEqual(path, "/bible/psalms/23")
        self.assertIn(bare("الرَّبُّ رَاعِيَّ"), bare(page))
        self.assertIn('href="/bible/psalms/22"', page)
        self.assertIn('href="/bible/psalms/24"', page)
        self.assertIn(render.AUTHOR_AR, page)

    def test_a_missing_chapter_is_not_a_page(self):
        path, page = render.bible_chapter_page("genesis", 51, "ar", render.DEFAULT_BASE)
        self.assertEqual(page, "")


if __name__ == "__main__":
    unittest.main()
