# SPDX-License-Identifier: MIT
"""The Agpeya: seven hours, the full text, and the source named."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from katameros import agpeya as agp
from katameros import render


class Agpeya(unittest.TestCase):
    def test_seven_hours_in_order(self):
        slugs = [hour["slug"] for hour in agp.hours()]
        self.assertEqual(
            slugs,
            ["prime", "terce", "sext", "none", "vespers", "compline", "midnight"],
        )

    def test_every_hour_has_text(self):
        for hour in agp.hours():
            self.assertTrue(hour["sections"], hour["slug"])
            self.assertTrue(any(section["text"].strip() for section in hour["sections"]))

    def test_page_carries_the_text_and_the_source(self):
        path, page = render.agpeya_page("prime", "ar", "https://katameros.pages.dev")
        self.assertEqual(path, "/agpeya/prime")
        self.assertIn("صلاة باكر", page)
        self.assertIn("github.com/abanoubha/agpeya", page)
        self.assertIn(agp.hour("prime")["sections"][0]["title"], page)


if __name__ == "__main__":
    unittest.main()
