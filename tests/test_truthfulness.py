# SPDX-License-Identifier: MIT
"""أرقام وأسماء مصدرها البيانات نفسها: أيام الخلاف ما تتغيرش بالغلط، والرمز المجهول يفضل مجهول."""
import hashlib
import json
import os
import sys
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import bible as bib
from katameros import disputed, render
from katameros.readings import Snapshot

DATA = os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz")
SNAPSHOT = Snapshot(DATA)

#: عدد الأيام اللي اتقارنت في ٢٠ ديسمبر ٢٠٢٦. أي تغيير هنا مقصود ولازم يبان في المراجعة.
EXPECTED_DISPUTED_DAYS = 71
#: بصمة البيانات نفسها — أي تعديل غير مقصود بيفشل فورًا.
EXPECTED_FINGERPRINT = "3837c446989c72cb"


def fingerprint() -> str:
    payload = json.dumps(disputed.DISPUTED, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class DisputedDays(unittest.TestCase):
    def test_day_count_is_locked(self):
        self.assertEqual(len(disputed.DISPUTED), EXPECTED_DISPUTED_DAYS)

    def test_every_day_is_a_real_unique_date(self):
        seen = []
        for item in disputed.DISPUTED:
            parsed = date.fromisoformat(item["day"])
            self.assertNotIn(parsed, seen, "يوم مكرر: %s" % item["day"])
            seen.append(parsed)
        self.assertEqual(len(seen), len(set(seen)))

    def test_every_book_slug_is_known(self):
        for item in disputed.DISPUTED:
            for side in ("ours", "theirs"):
                for ref in item[side]:
                    self.assertIn(ref[0], disputed.BOOKS,
                                  "%s: سفر مش موجود في BOOKS: %s" % (item["day"], ref[0]))

    def test_coptic_pair_is_sane(self):
        for item in disputed.DISPUTED:
            month, day = item["coptic"]
            self.assertTrue(1 <= month <= 13, item["day"])
            self.assertTrue(1 <= day <= 30, item["day"])

    def test_labels_render_in_both_languages(self):
        for item in disputed.DISPUTED:
            for entry in item["ours"] + item["theirs"]:
                for lang in ("ar", "en"):
                    label = render._disputed_label(entry, lang)
                    self.assertTrue(label and label.strip(), "%s %s" % (item["day"], lang))

    def test_data_fingerprint_is_stable(self):
        current = fingerprint()
        if EXPECTED_FINGERPRINT is None:
            self.skipTest("البصمة لسه مش مثبتة — %s" % current)
        self.assertEqual(current, EXPECTED_FINGERPRINT,
                         "بيانات أيام الخلاف اتغيرت — لو ده مقصود حدّث البصمة والعدد في نفس الكوميت")


class UnknownStaysUnknown(unittest.TestCase):
    def test_unknown_upstream_book_is_none(self):
        self.assertIsNone(bib.for_upstream(999999))

    def test_unknown_book_id_has_no_entry_and_no_verses(self):
        self.assertIsNone(bib.book("no-such-book"))
        self.assertEqual(bib.chapter("no-such-book", 1), [])

    def test_unknown_book_has_no_name_in_either_language(self):
        for lang in ("ar", "en"):
            self.assertEqual(SNAPSHOT.book_name(999999, lang), "",
                             "الرمز المجهول لازم يفضل مجهول، مش يتخمّن")

    def test_every_real_book_has_a_name_in_both_languages(self):
        for key in SNAPSHOT.books["names"]:
            for lang in ("ar", "en"):
                self.assertTrue(SNAPSHOT.book_name(int(key), lang).strip(),
                                "سفر %s من غير اسم (%s)" % (key, lang))


if __name__ == "__main__":
    unittest.main()
