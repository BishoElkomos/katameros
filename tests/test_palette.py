# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The palette keeps its contrast in both themes, and the nav and footer agree."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from katameros import render


def _luminance(colour: str) -> float:
    colour = colour.lstrip("#")
    channels = [int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(one: str, two: str) -> float:
    high, low = sorted((_luminance(one), _luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def tokens(block: str) -> dict:
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", block))


class Palette(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "assets", "style.css"), encoding="utf-8") as handle:
            css = handle.read()
        light_block = re.search(r":root\s*\{(.*?)\}", css, re.S).group(1)
        dark_block = re.search(r"prefers-color-scheme: dark\).*?:root\s*\{(.*?)\}", css, re.S).group(1)
        cls.light = tokens(light_block)
        cls.dark = {**cls.light, **tokens(dark_block)}

    def check(self, theme: dict, name: str):
        for foreground in ("ink", "ink-soft", "gold"):
            for surface in ("paper", "card"):
                ratio = contrast(theme[foreground], theme[surface])
                self.assertGreaterEqual(
                    ratio, 4.5, "%s: --%s on --%s is %.2f" % (name, foreground, surface, ratio)
                )

    def test_light_theme_is_AA(self):
        self.check(self.light, "light")

    def test_dark_theme_is_AA(self):
        self.check(self.dark, "dark")


class Navigation(unittest.TestCase):
    def test_footer_repeats_only_the_primary_links_and_rights(self):
        page = render.rights_page("ar", "https://katameros.pages.dev")[1]
        footer = re.search(r'<footer>(.*?)</footer>', page, re.S).group(1)
        hrefs = re.findall(r'href="([^"]+)"', footer)
        primary = [href for href, _ in render.ordered_nav("ar")[:3]]
        self.assertEqual(hrefs, primary)
        self.assertEqual(len(hrefs), len(set(hrefs)))

    def test_nothing_in_the_footer_is_missing_from_the_bar(self):
        page = render.rights_page("ar", "https://katameros.pages.dev")[1]
        footer = re.search(r'<footer>(.*?)</footer>', page, re.S).group(1)
        nav = re.search(r"<nav aria-label=\"التنقل الرئيسي\">(.*?)</nav>", page, re.S).group(1)
        for href in re.findall(r'href="([^"]+)"', footer):
            self.assertIn('href="%s"' % href, nav, href)


class SynaxarionIndex(unittest.TestCase):
    def test_it_opens_on_today(self):
        from katameros.readings import Snapshot
        import datetime

        snapshot = Snapshot(os.path.join(ROOT, "data", "snapshots", "katameros-snapshot.json.gz"))
        page = render.synaxarion_index_page(
            snapshot, "ar", "https://katameros.pages.dev", datetime.date(2026, 12, 14)
        )[1]
        self.assertIn("سنكسار اليوم", page)
        self.assertIn("سنكسار أمس", page)
        self.assertIn("سنكسار غدًا", page)
        self.assertIn("أرشيف أيام السنة", page)
        # today's own entries come before the archive
        self.assertLess(page.index("سنكسار اليوم"), page.index("أرشيف أيام السنة"))


if __name__ == "__main__":
    unittest.main()
