# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The rite books library: the data holds together and the pages get built."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import render, rites


class RiteData(unittest.TestCase):
    def test_five_books_with_unique_slugs(self):
        books = rites.books()
        self.assertEqual(len(books), 5)
        slugs = [b["id"] for b in books]
        self.assertEqual(len(set(slugs)), len(slugs))
        for slug in slugs:
            self.assertRegex(slug, r"^[a-z0-9-]+$")

    def test_the_count_matches_the_rows(self):
        for book in rites.books():
            self.assertEqual(book["section_count"], len(book["sections"]), book["id"])

    def test_sections_are_ordered_and_inside_the_book(self):
        for book in rites.books():
            pages = [s["page"] for s in book["sections"]]
            self.assertEqual(pages, sorted(pages), book["id"])
            self.assertEqual(len(set(pages)), len(pages), book["id"])
            self.assertTrue(pages, book["id"])
            self.assertLessEqual(max(pages), book["pages"], book["id"])
            self.assertGreaterEqual(min(pages), 1, book["id"])
            for section in book["sections"]:
                self.assertTrue(section["title"].strip(), book["id"])

    def test_every_book_names_the_feasts_it_serves(self):
        for book in rites.books():
            self.assertTrue(book["feasts"], book["id"])
            self.assertTrue(book["feast_match"], book["id"])
            self.assertTrue(book["toc"].strip(), book["id"])

    def test_notice_carries_the_rights_line(self):
        self.assertIn("حقوق", rites.notice())
        self.assertIn("MIT", rites.notice())

    def test_book_lookup(self):
        first = rites.books()[0]
        self.assertEqual(rites.book(first["id"])["title"], first["title"])
        self.assertIsNone(rites.book("no-such-book"))

    def test_match_day(self):
        epiphany = rites.match_day("عيد الغطاس المجيد")
        self.assertEqual([b["id"] for b in epiphany], ["epiphany-qana"])
        self.assertEqual(rites.match_day(""), [])
        self.assertEqual(rites.match_day(None), [])
        self.assertEqual(rites.match_day("يوم عادي"), [])
        nativity = [b["id"] for b in rites.match_day("عيد الميلاد المجيد")]
        self.assertIn("nativity-circumcision", nativity)


class RiteReadings(unittest.TestCase):
    def test_every_linked_feast_has_readings_and_a_date(self):
        for book in rites.books():
            for entry in rites.book_readings(book["id"]):
                self.assertTrue(entry["readings"], entry["feast"])
                self.assertTrue(1 <= entry["coptic_month"] <= 13, entry["feast"])
                self.assertTrue(1 <= entry["coptic_day"] <= 31, entry["feast"])
                for reading in entry["readings"]:
                    self.assertTrue(reading["book"] and reading["ref"], entry["feast"])

    def test_the_readings_are_the_katameros_side_not_the_book(self):
        # the file carries references and links only: no sentence of any book
        import json, os
        path = os.path.join(ROOT, "data", "rites-readings.json")
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
        for entries in payload["books"].values():
            for entry in entries:
                for reading in entry["readings"]:
                    self.assertLess(len(reading["ref"]), 40)

    def test_the_book_page_shows_the_feast_readings(self):
        book = rites.books()[2]
        page = render.rite_book_page(book["id"], "ar", "https://katameros.pages.dev")[1]
        self.assertIn("قراءات الأعياد من القطمارس", page)
        for entry in rites.book_readings(book["id"]):
            self.assertIn(entry["feast"], page)


class RitePages(unittest.TestCase):
    def test_index_lists_every_book_and_section(self):
        path, page = render.rites_index_page("ar", "https://katameros.pages.dev")
        self.assertEqual(path, "/rites")
        for book in rites.books():
            self.assertIn(book["title"], page)
            self.assertIn('href="/rites/%s"' % book["id"], page)
            for section in book["sections"]:
                self.assertIn(section["title"], page)
        self.assertIn(rites.notice(), page)

    def test_book_page_lists_the_service_in_order(self):
        book = rites.book("theotokos-transfiguration")
        path, page = render.rite_book_page(book["id"], "ar", "https://katameros.pages.dev")
        self.assertEqual(path, "/rites/%s" % book["id"])
        table = page.index("ترتيب الخدمة")
        positions = [page.index(s["title"], table) for s in book["sections"]]
        self.assertEqual(positions, sorted(positions))
        for feast in book["feasts"]:
            self.assertIn(feast, page)
        self.assertIn(rites.notice(), page)

    def test_unknown_book_raises(self):
        with self.assertRaises(KeyError):
            render.rite_book_page("no-such-book", "ar", "https://katameros.pages.dev")

    def test_rites_are_in_the_arabic_navigation(self):
        self.assertIn(("/rites", "مكتبة الطقوس"), render.NAV["ar"])


if __name__ == "__main__":
    unittest.main()
