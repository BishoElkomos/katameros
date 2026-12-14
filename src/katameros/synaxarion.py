# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The Synaxarium, read from the snapshot the site already ships.

The text is the Coptic Synaxarium as published by the katameros-api project
(MIT): one entry, sometimes more, for every day of the Coptic year, in Arabic
and English. It is reproduced in full, with the source named on every page.

The snapshot keys a day as "<month>.<day>" and stores the entries in the order
the book prints them. The 13th month is the five or six days after Mesra.
"""

from __future__ import annotations

import re

#: Which language id the snapshot uses for each site language.
LANG_KEY = {"ar": "3", "en": "2"}

ATTRIBUTION = {
    "ar": (
        "نص السنكسار من قاعدة بيانات مشروع "
        '<a href="https://github.com/pierresaid/katameros-api">katameros-api</a> '
        "(رخصة MIT على الكود)، والأصل التقليدي للسنكسار القبطي، ومنقول كما هو."
    ),
    "en": (
        "The Synaxarium text comes from the "
        '<a href="https://github.com/pierresaid/katameros-api">katameros-api</a> '
        "project's database (MIT covers its code); the text itself is the traditional "
        "Coptic Synaxarium, reproduced as published."
    ),
}

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

TAG_RE = re.compile(r"<[^>]+>")


def plain(html: str) -> str:
    """The entry as one line of text, for descriptions and search."""
    text = TAG_RE.sub(" ", html)
    return re.sub(r"\s+", " ", text).strip()


def entries(snapshot, month: int, day: int, lang: str) -> list:
    """The entries for one Coptic day, in printed order."""
    table = snapshot.synaxarium.get(LANG_KEY[lang], {})
    rows = table.get("%d.%d" % (month, day)) or []
    out = []
    for row in sorted(rows, key=lambda r: r.get("order") or 0):
        html = (row.get("text") or "").strip()
        if not html:
            continue
        out.append(
            {
                "order": row.get("order"),
                "story_id": row.get("story_id"),
                "title": (row.get("title") or "").strip(),
                "html": html,
                "text": plain(html),
            }
        )
    return out


def entry_source(item: dict, lang: str) -> str:
    """Where one entry comes from: the database and the story it was stored under.

    The snapshot carries no printed book or page number for a story, so the line
    names the database and the story id rather than inventing a page.
    """
    story = item.get("story_id")
    if lang == "ar":
        tail = (" · سيرة %s" % story) if story else ""
        return "المصدر: قاعدة بيانات katameros-api، السنكسار القبطي%s — منقول كما هو." % tail
    tail = (" · story %s" % story) if story else ""
    return "Source: the katameros-api database, the Coptic Synaxarium%s, reproduced as published." % tail


def day_title(month: int, day: int, lang: str) -> str:
    """A short title for the day's page."""
    from . import calendar as cal

    if lang == "ar":
        number = str(day).translate(ARABIC_DIGITS)
        return "سنكسار %s %s" % (number, cal.month_name(month, "ar"))
    return "Synaxarium for %d %s" % (day, cal.month_name(month, "en"))
