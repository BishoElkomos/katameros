# SPDX-License-Identifier: MIT
"""Readings for known days, pinned against the live site."""

import datetime as dt
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import lectionary as lec
from katameros.readings import Snapshot

DATA = os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz")


def refs(day, lang="ar"):
    data = lec.readings_for_day(SNAPSHOT, day, lang)
    out = []
    for section in data.sections:
        for subsection in section["subsections"]:
            for reading in subsection["readings"]:
                if reading["type"] == 6:
                    continue
                for passage in reading["passages"]:
                    out.append("%s %s" % (passage["book_name"], passage["ref"]))
    return out


SNAPSHOT = Snapshot(DATA)


class KnownDays(unittest.TestCase):
    def test_sunday_13_december_2026(self):
        self.assertEqual(
            refs(dt.date(2026, 12, 13), "en"),
            [
                "Psalms 13:1,3",
                "Mark 14:3-9",
                "Psalms 102:19-21",
                "Mark 12:41-44",
                "Romans 1:1-17",
                "James 1:1-18",
                "Acts 1:1-14",
                "Psalms 102:13,16",
                "Luke 1:1-25",
            ],
        )

    def test_christmas_has_its_own_readings(self):
        self.assertEqual(
            refs(dt.date(2027, 1, 7), "en"),
            [
                "Psalms 72:10",
                "Luke 3:23-38",
                "Psalms 72:15",
                "John 1:14-17",
                "Hebrews 1:1-14",
                "Hebrews 2:1-4",
                "2 Peter 1:12-17",
                "Acts 13:26-33",
                "Psalms 2:7-8",
                "Matthew 2:1-12",
            ],
        )

    def test_good_friday_is_the_longest_day(self):
        # Six hours, each with its Old Testament readings: far more than any
        # ordinary day, which carries nine or ten references.
        data = lec.readings_for_day(SNAPSHOT, dt.date(2027, 4, 30), "ar")
        self.assertEqual(len(data.sections), 6)
        self.assertGreater(len(refs(dt.date(2027, 4, 30))), 55)

    def test_synaxarium_titles_are_present(self):
        data = lec.readings_for_day(SNAPSHOT, dt.date(2026, 12, 13), "ar")
        titles = []
        for section in data.sections:
            for subsection in section["subsections"]:
                for reading in subsection["readings"]:
                    if reading["type"] == 6:
                        titles.append(reading["title"])
        self.assertEqual(len(titles), 3)
        self.assertIn("أندراوس", titles[0])

    def test_every_day_of_the_published_range_builds(self):
        day = dt.date(2026, 9, 11)
        while day <= dt.date(2028, 9, 10):
            for lang in ("ar", "en"):
                data = lec.readings_for_day(SNAPSHOT, day, lang)
                self.assertIsNotNone(data, "%s %s" % (day, lang))
                self.assertTrue(data.sections, "%s %s" % (day, lang))
            day += dt.timedelta(days=1)

    def test_arabic_readings_carry_verse_text(self):
        data = lec.readings_for_day(SNAPSHOT, dt.date(2026, 12, 13), "ar")
        first = data.sections[0]["subsections"][0]["readings"][0]
        self.assertTrue(first["passages"][0]["verses"])
        self.assertGreater(len(first["passages"][0]["verses"][0][1]), 10)


if __name__ == "__main__":
    unittest.main()
