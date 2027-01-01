# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Command line entry point: build the site, check it, verify it.

    python3 -m katameros.cli build            # render every page into dist/
    python3 -m katameros.cli check            # sanity checks over the output
    python3 -m katameros.cli verify --days 20 # compare against the live site
    python3 -m katameros.cli renew --year 1745  # extend the range by a Coptic year
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import random
import re
import shutil
import sys
import time

from . import calendar as cal, progress
from . import render
from .lectionary import day_title, readings_for_day
from .readings import Snapshot

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DATA = os.path.join(HERE, "data", "snapshots", "katameros-snapshot.json.gz")
DEFAULT_OUT = os.path.join(HERE, "dist")
DEFAULT_BASE = "https://katameros.pages.dev"

#: The two Coptic years the live site publishes today.
FIRST_DAY = _dt.date(2026, 9, 11)
LAST_DAY = _dt.date(2028, 9, 10)


def _date_range(first: _dt.date, last: _dt.date):
    day = first
    while day <= last:
        yield day
        day += _dt.timedelta(days=1)


def _write_file(root: str, relative: str, text: str) -> None:
    target = os.path.join(root, relative)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(text)


def agpeya_search_rows() -> list:
    """One search row per hour, carrying a slice of its text."""
    from . import agpeya as agp

    rows = []
    for item in agp.hours():
        body = " ".join(
            paragraph for section in item["sections"] for paragraph in section["paragraphs"]
        )
        rows.append(
            {
                "d": "",
                "c": "الأجبية",
                "t": "صلاة %s" % item["name_ar"],
                "x": body[:280],
                "u": "/agpeya/%s" % item["slug"],
            }
        )
    return rows


def synaxarion_search_rows(snapshot, lang: str) -> list:
    """One search row per Coptic day, carrying a slice of the day's text."""
    from . import synaxarion as syn

    rows = []
    table = snapshot.synaxarium.get(syn.LANG_KEY[lang], {})
    for key in table:
        month_text, _, day_text = key.partition(".")
        try:
            month, day = int(month_text), int(day_text)
        except ValueError:
            continue
        entries = syn.entries(snapshot, month, day, lang)
        if not entries:
            continue
        body = " ".join(entry["text"] for entry in entries)
        rows.append(
            {
                "d": "",
                "c": "%d %s" % (day, cal.month_name(month, lang)),
                "t": syn.day_title(month, day, lang),
                "x": body[:280],
                "u": (
                    "/synaxarion/%d/%d" % (month, day)
                    if lang == "ar"
                    else "/en/synaxarion/%d/%d" % (month, day)
                ),
            }
        )
    return rows


def build(args) -> int:
    started = time.time()
    snapshot = Snapshot(args.data)
    first = _dt.date.fromisoformat(args.first)
    last = _dt.date.fromisoformat(args.last)
    out = args.out
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)

    index: dict = {}
    pairs: list = []
    count = 0

    for day in _date_range(first, last):
        coptic_year, coptic_month, coptic_day = cal.to_coptic(day)
        title_ar = day_title(snapshot, day, "ar")
        title_en = day_title(snapshot, day, "en")
        for lang in args.langs:
            path, page = render.day_page(snapshot, day, lang, args.base, first, last)
            _write_file(out, path.lstrip("/") + ("index.html" if path.endswith("/") else ".html"), page)
            count += 1
        index[day] = {
            "coptic_year": coptic_year,
            "coptic_month": coptic_month,
            "coptic_day": coptic_day,
            "title": title_ar if "ar" in args.langs else title_en,
        }
        pairs.append((render.path_for(day, "ar"), render.path_for(day, "en")))

    years = sorted({info["coptic_year"] for info in index.values()})
    for lang in args.langs:
        for path, page in (
            render.home_page(snapshot, args.today and _dt.date.fromisoformat(args.today) or _dt.date.today(), lang, args.base, index),
            render.calendar_index_page(years, lang, args.base),
            render.occasions_page(index, lang, args.base),
            render.search_page(lang, args.base),
            render.rights_page(lang, args.base),
            render.notes_page(lang, args.base, first, last),
        ):
            _write_file(out, path.lstrip("/") + ("index.html" if path.endswith("/") else ".html"), page)
            count += 1
        for year in years:
            path, page = render.calendar_year_page(year, lang, args.base)
            _write_file(out, path.lstrip("/") + ".html", page)
            count += 1
            for month in range(1, 14):
                path, page = render.calendar_month_page(year, month, lang, args.base, index)
                _write_file(out, path.lstrip("/") + ".html", page)
                count += 1
        if lang == "ar":
            # The hymn index and the Bible text the site carries are Arabic
            # editions, so their sections are Arabic only, like the Agpeya.
            path, page = render.rites_index_page("ar", args.base)
            _write_file(out, path.lstrip("/") + ".html", page)
            count += 1
            for item in render.rit.books():
                path, page = render.rite_book_page(item["id"], "ar", args.base)
                _write_file(out, path.lstrip("/") + ".html", page)
                count += 1
            # The Bible text the site carries is the Arabic edition, so the
            # section that publishes it is Arabic only, like the Agpeya.
            path, page = render.bible_index_page(lang, args.base)
            _write_file(out, path.lstrip("/") + ".html", page)
            count += 1
            for item in render.bib.books():
                path, page = render.bible_book_page(item["id"], lang, args.base)
                _write_file(out, path.lstrip("/") + ".html", page)
                count += 1
                for number in range(1, len(item["chapters"]) + 1):
                    path, page = render.bible_chapter_page(item["id"], number, lang, args.base)
                    _write_file(out, path.lstrip("/") + ".html", page)
                    count += 1
            # the Agpeya text the site carries is the Arabic edition only
            path, page = render.agpeya_index_page(lang, args.base)
            _write_file(out, path.lstrip("/") + ".html", page)
            count += 1
            for item in render.agp.hours():
                path, page = render.agpeya_page(item["slug"], lang, args.base)
                _write_file(out, path.lstrip("/") + ".html", page)
                count += 1
        path, page = render.synaxarion_index_page(
            snapshot,
            lang,
            args.base,
            args.today and _dt.date.fromisoformat(args.today) or _dt.date.today(),
        )
        _write_file(out, path.lstrip("/") + ".html", page)
        count += 1
        table = snapshot.synaxarium.get(render.syn.LANG_KEY[lang], {})
        for key in table:
            month_text, _, day_text = key.partition(".")
            try:
                month_number, day_number = int(month_text), int(day_text)
            except ValueError:
                continue
            path, page = render.synaxarion_page(snapshot, month_number, day_number, lang, args.base)
            _write_file(out, path.lstrip("/") + ".html", page)
            count += 1
        _write_file(
            out,
            "days-%s.json" % lang,
            render.search_index_json(
                index,
                lang,
                synaxarion_search_rows(snapshot, lang)
                + (agpeya_search_rows() if lang == "ar" else []),
            ),
        )

    # The progress record's day list: one small file per programme year, so a
    # day page can map its own date to a bit without carrying the programme.
    for year in progress.years():
        _write_file(out, "progress-%d.json" % year, progress.payload(year))
        count += 1


    # The reading marathon: one Arabic page, its own script, nothing to log in to.
    path, page = render.marathon_page("ar", args.base)
    if page:
        _write_file(out, "marathon/index.html", page)
        count += 1

    sitemap_pairs = pairs + [
        ("/", "/en/"),
        ("/calendar", "/en/calendar"),
        ("/occasions", "/en/occasions"),
        ("/search", "/en/search"),
        ("/rites", "/rites"),
        ("/synaxarion", "/en/synaxarion"),
        ("/agpeya", "/agpeya"),
        ("/bible", "/bible"),
        ("/rights", "/en/rights"),
        ("/notes", "/en/notes"),
        ("/marathon/", "/marathon/"),
    ]
    for item in render.rit.books():
        sitemap_pairs.append(("/rites/%s" % item["id"], "/rites/%s" % item["id"]))
    for item in render.agp.hours():
        sitemap_pairs.append(("/agpeya/%s" % item["slug"], "/agpeya/%s" % item["slug"]))
    for item in render.bib.books():
        sitemap_pairs.append(("/bible/%s" % item["id"], "/bible/%s" % item["id"]))
        for number in range(1, len(item["chapters"]) + 1):
            sitemap_pairs.append(
                ("/bible/%s/%d" % (item["id"], number), "/bible/%s/%d" % (item["id"], number))
            )
    for key in snapshot.synaxarium.get("3", {}):
        month_text, _, day_text = key.partition(".")
        try:
            sitemap_pairs.append(
                ("/synaxarion/%d/%d" % (int(month_text), int(day_text)),
                 "/en/synaxarion/%d/%d" % (int(month_text), int(day_text)))
            )
        except ValueError:
            continue
    for year in years:
        sitemap_pairs.append(("/calendar/%d" % year, "/en/calendar/%d" % year))
        for month in range(1, 14):
            sitemap_pairs.append(
                ("/calendar/%d-%d" % (year, month), "/en/calendar/%d-%d" % (year, month))
            )
    _write_file(out, "sitemap.xml", render.sitemap_xml(sitemap_pairs, args.base))
    _write_file(
        out,
        "robots.txt",
        "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % args.base,
    )
    _write_file(out, "404.html", _not_found_page(args.base))
    _write_file(out, "offline.html", _offline_page())

    for asset in (
        "style.css",
        "site.js",
        "sw.js",
        "favicon.svg",
        "manifest.webmanifest",
        "icon-192.png",
        "icon-512.png",
        "fonts/amiri-ar.woff2",
        "fonts/OFL.txt",
    ):
        source = os.path.join(HERE, "assets", asset)
        if os.path.exists(source):
            target = os.path.join(out, "assets", asset)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(source, target)
    # A service worker only controls the pages under its own folder, so this one
    # has to sit at the site root, where the pages register it.
    service_worker = os.path.join(HERE, "assets", "sw.js")
    if os.path.exists(service_worker):
        shutil.copyfile(service_worker, os.path.join(out, "sw.js"))

    if snapshot.bible_notes:
        print("chapters where this edition numbers verses differently:")
        for name, chapter, ours, upstream in sorted(set(snapshot.bible_notes)):
            print("  %s %d: %d verses here, %d upstream" % (name, chapter, ours, upstream))
    elapsed = time.time() - started
    print(
        "built %d pages for %d days in %.1fs (%.0f pages/s)"
        % (count, len(index), elapsed, count / elapsed if elapsed else 0)
    )
    return 0


def _not_found_page(base: str) -> str:
    return (
        "<!DOCTYPE html>\n<html dir=\"rtl\" lang=\"ar\"><head><meta charset=\"utf-8\"/>"
        "<title>الصفحة غير موجودة | القطمارس</title>"
        "<meta name=\"robots\" content=\"noindex\"/>"
        "<link rel=\"stylesheet\" href=\"/assets/style.css\"/></head><body>"
        "<main id=\"main\"><h1>الصفحة غير موجودة</h1>"
        "<p>ابدأ من <a href=\"/\">قراءات اليوم</a> أو <a href=\"/search\">ابحث بتاريخ</a>.</p>"
        "<p dir=\"ltr\" lang=\"en\">Page not found. Start from <a href=\"/en/\">today's readings</a>.</p>"
        "<p class=\"sources\">موقع القطمارس — من إعداد %s</p>"
        "</main></body></html>\n" % render.AUTHOR_AR
    )


def _offline_page() -> str:
    source = os.path.join(HERE, "assets", "offline.html")
    if os.path.exists(source):
        with open(source, encoding="utf-8") as handle:
            return handle.read()
    return _not_found_page("")


def check(args) -> int:
    """Sanity checks over the generated site. Returns non-zero on failure."""
    problems = []
    pages = 0
    for root, _, files in os.walk(args.out):
        for name in files:
            if not name.endswith(".html"):
                continue
            pages += 1
            path = os.path.join(root, name)
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            relative = os.path.relpath(path, args.out)
            if not relative.startswith("en/"):
                if render.AUTHOR_AR not in text:
                    problems.append("%s: author name missing" % relative)
            if len(text) > 200_000:
                problems.append("%s: page over 200 KB (%d)" % (relative, len(text)))
            for match in re.finditer(r'href="(https?://[^"]+)"', text):
                url = match.group(1)
                # the sources the text is credited to are the only outside links
                if url.startswith(args.base) or "katameros-api" in url or "katameros.app" in url:
                    continue
                if "github.com/BishoElkomos/katameros" in url:
                    continue
                if "st-takla.org" in url:
                    continue
                # the Bohairic Coptic text, credited on the day pages
                if "ebible.org" in url:
                    continue
                # the hymn index now lives on the Coptic Corner site
                if "copticcorner.pages.dev" in url:
                    continue
                problems.append("%s: unexpected external link %s" % (relative, url))
            if 'dir="rtl"' not in text and not relative.startswith("en/"):
                problems.append("%s: Arabic page is not right-to-left" % relative)
    print("checked %d pages" % pages)
    if problems:
        for problem in problems[:40]:
            print("  FAIL", problem)
        print("%d problems" % len(problems))
        return 1
    print("all checks passed")
    return 0


def verify(args) -> int:
    """Compare generated pages against the live site, day by day."""
    import urllib.request

    snapshot = Snapshot(args.data)
    first = _dt.date.fromisoformat(args.first)
    last = _dt.date.fromisoformat(args.last)
    days = list(_date_range(first, last))
    random.seed(args.seed)
    sample = sorted(random.sample(days, min(args.days, len(days))))
    failures = 0
    for day in sample:
        for lang in ("ar", "en"):
            path, page = render.day_page(snapshot, day, lang, args.base, first, last)
            ours = _signature(page, lang)
            url = args.live.rstrip("/") + path
            request = urllib.request.Request(
                url, headers={"User-Agent": "katameros-verify/1.0 (+https://github.com/BishoElkomos/katameros)"}
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    theirs = _signature(response.read().decode("utf-8"), lang)
            except Exception as error:  # network problems are reported, not hidden
                print("SKIP %s %s (%s)" % (day, lang, error))
                failures += 1
                continue
            if ours == theirs:
                print("OK   %s %s  %d refs" % (day, lang, len(ours)))
            else:
                failures += 1
                print("DIFF %s %s" % (day, lang))
                missing = [ref for ref in theirs if ref not in ours]
                extra = [ref for ref in ours if ref not in theirs]
                if missing:
                    print("   live only : %s" % ", ".join(missing[:8]))
                if extra:
                    print("   ours only : %s" % ", ".join(extra[:8]))
                if not missing and not extra:
                    print("   same references, different order")
    print("%d of %d comparisons matched" % (len(sample) * 2 - failures, len(sample) * 2))
    return 0 if failures == 0 else 1


def _signature(page: str, lang: str) -> list:
    """The list of reading references a page shows, in order.

    Comparing references rather than raw HTML keeps the check about content:
    a different template is fine, a different reading is not.  The pattern
    reads both our own markup and the live site's, so the comparison is fair.
    """
    refs = []
    for match in re.finditer(r"<span[^>]*>([^<]*\d[^<]*)</span>", page):
        reference = render.normalise_number(match.group(1)).replace(" ", "")
        if not re.match(r"^\d+:[\d,\-]+(:[\d,\-]+)?$", reference):
            continue
        before = page[: match.start()]
        book = before.rsplit(">", 1)[-1].strip()
        book = re.sub(r"\s+", " ", book)
        if not book or len(book) > 40:
            continue
        refs.append("%s %s" % (book, reference))
    if not refs:
        # the live English pages print the whole reference as plain text
        for match in re.finditer(r'<div class="kat-ref">([^<]+)</div>', page):
            text = re.sub(r"\s+", " ", match.group(1)).strip()
            found = re.match(r"^(.*?)\s*(\d+:[\d,\-]+(:[\d,\-]+)?)$", text)
            if found:
                refs.append(
                    "%s %s" % (found.group(1), found.group(2).replace(" ", ""))
                )
    return refs


def renew(args) -> int:
    """Print the date range for one more Coptic year, for the CI reminder."""
    year = args.year
    start = cal.coptic_year_start(year)
    end = cal.coptic_year_start(year + 1) - _dt.timedelta(days=1)
    print("Coptic year %d: %s .. %s" % (year, start, end))
    print("build it with: python3 -m generator.cli build --first %s --last %s" % (start, end))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="katameros", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    common = dict(default=argparse.SUPPRESS)

    build_parser = sub.add_parser("build", help="render the whole site")
    build_parser.add_argument("--data", default=DEFAULT_DATA)
    build_parser.add_argument("--out", default=DEFAULT_OUT)
    build_parser.add_argument("--base", default=DEFAULT_BASE)
    build_parser.add_argument("--first", default=FIRST_DAY.isoformat())
    build_parser.add_argument("--last", default=LAST_DAY.isoformat())
    build_parser.add_argument("--langs", default="ar,en")
    build_parser.add_argument("--today", default="", help="date to treat as today (for tests)")
    build_parser.set_defaults(func=build)

    check_parser = sub.add_parser("check", help="run sanity checks over the output")
    check_parser.add_argument("--out", default=DEFAULT_OUT)
    check_parser.add_argument("--base", default=DEFAULT_BASE)
    check_parser.set_defaults(func=check)

    verify_parser = sub.add_parser("verify", help="compare with the live site")
    verify_parser.add_argument("--data", default=DEFAULT_DATA)
    verify_parser.add_argument("--base", default=DEFAULT_BASE)
    verify_parser.add_argument("--live", default="https://katameros.pages.dev")
    verify_parser.add_argument("--first", default=FIRST_DAY.isoformat())
    verify_parser.add_argument("--last", default=LAST_DAY.isoformat())
    verify_parser.add_argument("--days", type=int, default=20)
    verify_parser.add_argument("--seed", type=int, default=20261213)
    verify_parser.set_defaults(func=verify)

    renew_parser = sub.add_parser("renew", help="show the range of the next Coptic year")
    renew_parser.add_argument("--year", type=int, required=True)
    renew_parser.set_defaults(func=renew)

    args = parser.parse_args(argv)
    if getattr(args, "langs", None) and isinstance(args.langs, str):
        args.langs = [part.strip() for part in args.langs.split(",") if part.strip()]
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
