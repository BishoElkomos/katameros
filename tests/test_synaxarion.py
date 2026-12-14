# SPDX-License-Identifier: MIT
"""The Synaxarium: the snapshot holds it, and the pages reproduce it in full.

The text is the katameros-api project's (MIT); these tests check that a day
with entries comes out with its text and the attribution that has to ship
beside it.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from katameros import render
from katameros import synaxarion as syn
from katameros.readings import Snapshot

DATA = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "snapshots",
    "katameros-snapshot.json.gz",
)


class Synaxarion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = Snapshot(DATA)

    def test_first_day_has_entries_in_both_languages(self):
        for lang in ("ar", "en"):
            entries = syn.entries(self.snapshot, 1, 1, lang)
            self.assertTrue(entries, "no entries for 1 Tout in %s" % lang)
            self.assertTrue(entries[0]["text"].strip())

    def test_plain_text_has_no_tags(self):
        entries = syn.entries(self.snapshot, 1, 1, "ar")
        self.assertNotIn("<p>", entries[0]["text"])
        self.assertNotIn("</p>", entries[0]["text"])

    def test_page_carries_the_text_and_the_source(self):
        path, page = render.synaxarion_page(self.snapshot, 1, 1, "ar", "https://katameros.pages.dev")
        self.assertEqual(path, "/synaxarion/1/1")
        self.assertIn("github.com/pierresaid/katameros-api", page)
        self.assertIn("السنكسار", page)
        self.assertIn(syn.entries(self.snapshot, 1, 1, "ar")[0]["html"][:40], page)

    def test_every_entry_names_its_source(self):
        for month, day in ((4, 5), (4, 7), (1, 1)):
            entries = syn.entries(self.snapshot, month, day, "ar")
            self.assertTrue(entries, "%d/%d" % (month, day))
            for item in entries:
                line = syn.entry_source(item, "ar")
                self.assertIn("katameros-api", line)
                if item.get("story_id"):
                    self.assertIn(str(item["story_id"]), line)

    def test_every_entry_has_a_title_heading(self):
        _, page = render.synaxarion_page(self.snapshot, 4, 7, "ar", "https://katameros.pages.dev")
        for item in syn.entries(self.snapshot, 4, 7, "ar"):
            if item.get("title"):
                self.assertIn("<h2>%s</h2>" % item["title"], page)

    def test_index_lists_the_months(self):
        path, page = render.synaxarion_index_page(self.snapshot, "ar", "https://katameros.pages.dev")
        self.assertEqual(path, "/synaxarion")
        self.assertIn("/synaxarion/1/1", page)
        self.assertIn("/synaxarion/13/", page)


if __name__ == "__main__":
    unittest.main()
