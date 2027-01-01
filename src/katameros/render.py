# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Render the static site: day pages, calendar, occasions, search, sitemap.

Pages are plain strings built here; there is no template engine to install and
nothing to compile.  Every page is written twice, once per language, from the
same data, so the two versions cannot drift apart.

Design notes that matter for an Arabic-first site:

* every page declares ``dir="rtl"`` and ``lang="ar"`` on the Arabic side;
* numbers are written in the digits the reader expects (Arabic-Indic on the
  Arabic pages, Latin on the English ones);
* the reading text is set in a serif face with generous line height, because
  people read it aloud in church;
* no external requests: the fonts, the stylesheet and the script all ship with
  the site, so a page works on a bad connection in a church hall.
"""

from __future__ import annotations

import datetime as _dt
import html
import json
import os
import re

from . import agpeya as agp, progress
from . import rites as rit
from . import bible as bib
from . import calendar as cal
from . import disputed
from . import programme
from . import readings as rd
from . import synaxarion as syn
from .lectionary import DayReadings
from . import coptic as cop

SITE_NAME = {"ar": "القطمارس", "en": "Katameros"}
AUTHOR_AR = "د. بيشوي القمص ويصا"
AUTHOR_EN = "Dr. Bishoy Elkomos"
DEFAULT_BASE = "https://katameros.pages.dev"

GREGORIAN_MONTHS_AR = (
    "يناير",
    "فبراير",
    "مارس",
    "أبريل",
    "مايو",
    "يونيو",
    "يوليو",
    "أغسطس",
    "سبتمبر",
    "أكتوبر",
    "نوفمبر",
    "ديسمبر",
)
GREGORIAN_MONTHS_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

#: The sections that publish Arabic only: the Bible text, the Agpeya, the
#: rites library and the reading marathon.  Their pages carry no English link.
ARABIC_ONLY = {"bible", "agpeya", "rites", "marathon"}

#: The links a reader reaches for most, kept in the bar on a phone.
NAV_PRIMARY = {
    "ar": ["/", "/agpeya", "/synaxarion", "/notes"],
    "en": ["/en/", "/en/calendar", "/en/occasions", "/en/notes"],
}


def ordered_nav(lang: str) -> list:
    """The nav with its primary links first, the rest after them."""
    items = list(NAV[lang])
    primary = NAV_PRIMARY.get(lang, [])
    by_href = {item[0]: item for item in items}
    first = [by_href[href] for href in primary if href in by_href]
    return first + [item for item in items if item[0] not in primary]


NAV = {
    "ar": [
        ("/", "القطمارس"),
        ("/calendar", "التقويم القبطي"),
        ("/occasions", "الأعياد والأصوام"),
        ("/synaxarion", "السنكسار"),
        ("/agpeya", "الأجبية"),
        ("/bible", "الكتاب المقدس"),
        ("/marathon/", "ماراثون القراءة"),
        ("/rites", "مكتبة الطقوس"),
        ("/notes", "ملاحظات"),
        ("/search", "بحث"),
        ("https://copticcorner.pages.dev/", "زاوية قبطية"),
    ],
    "en": [
        ("/en/", "Katameros"),
        ("/en/calendar", "Coptic calendar"),
        ("/en/occasions", "Feasts &amp; fasts"),
        ("/en/synaxarion", "Synaxarium"),
        ("/en/notes", "Notes"),
        ("/en/search", "Search"),
    ],
}


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def digits(text: str, lang: str) -> str:
    """Write numbers in the digits the page's readers use."""
    return str(text).translate(ARABIC_DIGITS) if lang == "ar" else str(text)


def esc(text) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def path_for(day: _dt.date, lang: str) -> str:
    return ("/%s" % day.isoformat()) if lang == "ar" else ("/en/%s" % day.isoformat())


def url_for(day: _dt.date, lang: str, base: str) -> str:
    return base + path_for(day, lang)


def gregorian_label(day: _dt.date, lang: str) -> str:
    months = GREGORIAN_MONTHS_AR if lang == "ar" else GREGORIAN_MONTHS_EN
    return digits("%d %s %d" % (day.day, months[day.month - 1], day.year), lang)


def coptic_label(day: _dt.date, lang: str) -> str:
    year, month, day_of_month = cal.to_coptic(day)
    return digits(
        "%d %s %d" % (day_of_month, cal.month_name(month, lang), year), lang
    )


def reading_ref_label(passage: dict, lang: str) -> str:
    chapter, _, verses = passage["ref"].partition(":")
    return digits("%s: %s" % (chapter, verses), lang)


def normalise_number(text: str) -> str:
    return str(text).translate({ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")})


# --------------------------------------------------------------------------- #
# page shell
# --------------------------------------------------------------------------- #
def shell(
    lang: str,
    path: str,
    title: str,
    description: str,
    body: str,
    base: str,
    alternate_path: str | None = None,
    json_ld: dict | None = None,
    sources: list | None = None,
    other_language: bool = True,
) -> str:
    """Wrap a page body in the shared document shell.

    ``other_language`` is False for the sections that exist in Arabic only: the
    page then says so instead of pointing a reader at a translation that is not
    there.
    """
    # The sections that exist in Arabic only say so: no link to a translation
    # that is not there, and no alternate pointing at a 404.
    if lang == "ar" and path.strip("/").split("/")[0] in ARABIC_ONLY:
        other_language = False
    other = "en" if lang == "ar" else "ar"
    alt = alternate_path if alternate_path is not None else path
    if lang == "ar":
        alt = "/en/" + path.lstrip("/") if path != "/" else "/en/"
    else:
        alt = path[3:] or "/"
    canonical = base + path
    def _nav_link(href, label):
        return '<a href="%s"%s>%s</a>' % (
            href,
            ' aria-current="page"' if href == path else "",
            label,
        )

    ordered = ordered_nav(lang)
    # The links the reader reaches for stay in the bar (NAV_PRIMARY decides how
    # many); the rest open from "more" on a phone, where they would take two rows.
    primary_count = len(NAV_PRIMARY.get(lang, [])) or 3
    head, tail = ordered[:primary_count], ordered[primary_count:] + [
        ("/rights" if lang == "ar" else "/en/rights", "حقوق واستخدام" if lang == "ar" else "Rights and use")
    ]
    nav_items = "".join(_nav_link(href, label) for href, label in head)
    if tail:
        nav_items += (
            '<input type="checkbox" id="nav-more" class="nav-toggle"/>'
            '<label for="nav-more" class="nav-more-label">%s</label>'
            '<span class="nav-rest">%s</span>'
            % (
                "المزيد" if lang == "ar" else "More",
                "".join(_nav_link(href, label) for href, label in tail),
            )
        )
    author = {
        "@type": "Person",
        "name": AUTHOR_AR if lang == "ar" else AUTHOR_EN,
        "url": base,
    }
    payload = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": canonical,
        "inLanguage": lang,
        "author": author,
        "copyrightHolder": author,
        "copyrightYear": 2026,
        "license": base + ("/rights" if lang == "ar" else "/en/rights"),
        "isAccessibleForFree": True,
    }
    if sources:
        # The pages that carry someone else's text say what it is based on, so a
        # machine reading the page can follow the credit the page shows.
        payload["isBasedOn"] = [url for url in sources if url]
    if json_ld:
        payload.update(json_ld)
        payload.setdefault("author", author)
    ld = '<script type="application/ld+json">%s</script>' % json.dumps(
        payload, ensure_ascii=False
    )
    return """<!--
  {site} — {title}
  © 2026 {author}. المولّد والتصميم وتنظيم البيانات من عمل المؤلف، برخصة MIT.
  النصوص المنقولة (الكتاب المقدس، السنكسار، الأجبية) ملك أصحابها، ومصادرها في {rights}
-->
<!DOCTYPE html>
<html dir="{dir}" lang="{lang}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
<meta name="description" content="{description}"/>
<link rel="canonical" href="{canonical}"/>
{alternates}
<meta property="og:type" content="article"/>
<meta property="og:site_name" content="{site}"/>
<meta property="og:title" content="{title}"/>
<meta property="og:description" content="{description}"/>
<meta property="og:url" content="{canonical}"/>
<meta name="robots" content="index, follow, max-image-preview:large"/>
<meta name="author" content="{author}"/>
<meta name="copyright" content="© 2026 {author} — المولّد والتصميم وتنظيم الصفحة من عمله، والنصوص المنقولة ملك أصحابها ({rights})"/>
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"/>
<link rel="apple-touch-icon" href="/assets/icon-192.png"/>
<link rel="manifest" href="/assets/manifest.webmanifest"/>
<meta name="theme-color" content="#16223c"/>
<meta name="google-site-verification" content="gkJpiXLiCqgG6hcSm38kWQr82kggHaudkzSATCXl5r0"/>
<link rel="stylesheet" href="/assets/style.css"/>
<script>try{{if(localStorage.getItem('katameros-coptic')==='0')document.documentElement.className+=' nocoptic'}}catch(e){{}}</script>
{ld}
</head>
<body>
<a class="skip" href="#main">{skip}</a>
<header class="top">
  <a class="brand" href="{home}">{brand}</a>
  <nav aria-label="{navlabel}">{nav}</nav>
{langlink_html}
</header>
<main id="main">
{body}
</main>
<script src="/assets/site.js" defer></script>
<script>if('serviceWorker' in navigator){{addEventListener('load',function(){{navigator.serviceWorker.register('/sw.js')}})}}</script>
<footer>
  <p>{byline}</p>
  <p class="credit">{credit}</p>
  <nav aria-label="{footlabel}">{foot}</nav>
</footer>
</body>
</html>
""".format(
        dir="rtl" if lang == "ar" else "ltr",
        lang=lang,
        title=esc(title),
        description=esc(description),
        canonical=esc(canonical),
        base=esc(base),
        # Each page declares the same page in the other language, not the home.
        ar=(path if lang == "ar" else (path[3:] or "/")),
        en=(("/en" + path if path != "/" else "/en/") if lang == "ar" else path),
        site=esc(SITE_NAME[lang]),
        ld=ld,
        skip="انتقل إلى المحتوى" if lang == "ar" else "Skip to content",
        home="/" if lang == "ar" else "/en/",
        brand=(
            'القطمارس <b>كل يوم</b>' if lang == "ar" else "Katameros <b>Daily</b>"
        ),
        navlabel="التنقل الرئيسي" if lang == "ar" else "Main navigation",
        nav=nav_items,
        alt=esc(alt),
        other=other,
        langlink="EN" if lang == "ar" else "عربي",
        alternates=(
            '<link rel="alternate" hreflang="%s" href="%s"/>\n'
            '<link rel="alternate" hreflang="%s" href="%s"/>\n'
            '<link rel="alternate" hreflang="x-default" href="%s"/>'
            % (
                lang,
                esc(canonical),
                other,
                esc(base + alt),
                # x-default is the Arabic page, the way the rest of the site does it
                esc(base + (path if lang == "ar" else alt)),
            )
            if other_language
            else '<link rel="alternate" hreflang="%s" href="%s"/>\n'
            '<link rel="alternate" hreflang="x-default" href="%s"/>'
            % (lang, esc(canonical), esc(base + (path if lang == "ar" else alt)))
        ),
        langlink_html=(
            '  <a class="lang" href="%s" hreflang="%s" lang="%s">%s</a>'
            % (esc(base + alt), other, other, "EN" if lang == "ar" else "عربي")
            if other_language
            else ""
        ),
        body=body,
        author=AUTHOR_AR if lang == "ar" else AUTHOR_EN,
        rights=esc(base + ("/rights" if lang == "ar" else "/en/rights")),
        byline=(
            "موقع القطمارس — من إعداد %s" % AUTHOR_AR
            if lang == "ar"
            else "Katameros — prepared by %s" % AUTHOR_EN
        ),
        credit=(
            'النص القبطي (العهد الجديد بالبحيري): هورنر 1898، طبعة Bohairica 1.2، ملك عام، عبر eBible.org'
            if lang == "ar"
            else 'Coptic text (Bohairic NT): Horner 1898, Bohairica 1.2, public domain, via eBible.org'
        ),
        footlabel="روابط أساسية" if lang == "ar" else "Main links",
        # the footer repeats the three the bar carries, and nothing that is not
        # reachable from the bar: rights sits in its "more"
        foot="".join(['<a href="%s">%s</a>' % (href, label) for href, label in ordered[:3]]),
    )


# --------------------------------------------------------------------------- #
# day pages
# --------------------------------------------------------------------------- #
def _render_reading(reading: dict, lang: str, show_text: bool) -> str:
    parts = []
    for passage in reading["passages"]:
        # The book name opens the chapter in the Bible section, so a reader can
        # go on reading where the lection stops.
        book_name = esc(passage["book_name"])
        if lang == "ar":
            entry = bib.for_upstream(passage["book"])
            if entry and 1 <= passage["chapter"] <= len(entry["chapters"]):
                book_name = '<a href="/bible/%s/%d">%s</a>' % (
                    entry["id"],
                    passage["chapter"],
                    book_name,
                )
        parts.append(
            '<div class="passage"><p class="ref">%s <span dir="ltr">%s</span></p>'
            % (book_name, esc(reading_ref_label(passage, lang)))
        )
        if show_text and passage["verses"]:
            verses = " ".join(
                '<span class="v"><i>%s</i> %s</span>'
                % (esc(digits(number, lang)), esc(text))
                for number, text in passage["verses"]
            )
            parts.append("<p class=\"text\">%s</p>" % verses)
            # The Coptic sits under the Arabic, never beside it: at 390 px two
            # columns leave about 170 px each, which is unreadable for a
            # script that has no word spacing to fall back on.
            coptic_block = cop.passage_block(passage)
            if coptic_block:
                parts.append(coptic_block)
        parts.append("</div>")
    return "".join(parts)


#: The reading types the lectionary uses, named the way the church says them.
READING_LABELS = {
    rd.PSALM: ("مزمور", "Psalm"),
    rd.GOSPEL: ("إنجيل", "Gospel"),
    rd.PAULINE: ("البولس", "Pauline"),
    rd.CATHOLIC: ("الكاثوليكون", "Catholic"),
    rd.ACTS: ("الإبركسيس", "Acts"),
    rd.PROPHECY: ("نبوة", "Prophecy"),
    rd.GOSPEL_LENT: ("إنجيل", "Gospel"),
}


def reading_label(reading_type, lang: str) -> str:
    pair = READING_LABELS.get(reading_type)
    return (pair[0] if lang == "ar" else pair[1]) if pair else ""


def reading_anchor(section_index: int, sub_index: int, reading_index: int) -> str:
    """A stable id for one reading, so a card can jump straight to it."""
    return "r-%d-%d-%d" % (section_index, sub_index, reading_index)


def reading_cards(data, day, lang: str) -> list:
    """The day's readings as cards: type, service and the passages it covers."""
    cards = []
    for section_index, section in enumerate(data.sections):
        for sub_index, subsection in enumerate(section["subsections"]):
            if not subsection:
                continue
            for reading_index, reading in enumerate(subsection["readings"]):
                if reading["type"] == rd.SYNAXARIUM:
                    continue
                refs = [
                    "%s %s" % (passage["book_name"], reading_ref_label(passage, lang))
                    for passage in reading["passages"]
                ]
                if not refs:
                    continue
                cards.append(
                    {
                        "label": reading_label(reading["type"], lang),
                        "service": section["title"],
                        "refs": refs,
                        "href": "%s#%s"
                        % (path_for(day, lang), reading_anchor(section_index, sub_index, reading_index)),
                    }
                )
    return cards


def _render_section(section: dict, lang: str, show_text: bool, section_index: int = 0) -> str:
    out = ['<section class="service">', "<h2>%s</h2>" % esc(section["title"])]
    for sub_index, subsection in enumerate(section["subsections"]):
        if not subsection:
            continue
        out.append('<div class="sub">')
        if subsection["title"]:
            out.append("<h3>%s</h3>" % esc(subsection["title"]))
        for reading_index, reading in enumerate(subsection["readings"]):
            if reading["type"] == rd.SYNAXARIUM:
                out.append(
                    '<div class="syn"><h4>%s</h4><a class="src" href="https://katameros.app/" '
                    'rel="noopener">%s</a></div>'
                    % (
                        esc(reading["title"]),
                        "النص الكامل في تطبيق القطمارس ←"
                        if lang == "ar"
                        else "Full text in the Katameros app →",
                    )
                )
                continue
            if reading["introduction"]:
                out.append('<p class="intro">%s</p>' % esc(reading["introduction"]))
            out.append(
                '<div class="reading" id="%s">%s</div>'
                % (
                    reading_anchor(section_index, sub_index, reading_index),
                    _render_reading(reading, lang, show_text),
                )
            )
            if reading["conclusion"]:
                out.append('<p class="concl">%s</p>' % esc(reading["conclusion"]))
        out.append("</div>")
    out.append("</section>")
    return "".join(out)




#: The hours the reminder offers, as the reader says them: 12 is noon, then
#: 1 to 11 through the afternoon and evening.
REMINDER_HOURS = (
    [(12, "١٢ الضهر")]
    + [
        (h, "%s العصر" % "٥" if h == 17 else str(h - 12).translate(ARABIC_DIGITS))
        for h in range(13, 23)
    ]
    + [(23, "١١ بالليل")]
)


def reminder_select(lang: str, selected: int = 17) -> str:
    """The daily reminder picker, in the hours people actually use."""
    options = []
    for hour, label in REMINDER_HOURS:
        if lang != "ar":
            label = "%d:00" % hour
        chosen = " selected" if hour == selected else ""
        options.append('<option value="%02d:00"%s>%s</option>' % (hour, chosen, label))
    return '<select class="reminder-time">%s</select>' % "".join(options)



def day_page(
    snapshot,
    day: _dt.date,
    lang: str,
    base: str,
    first_day: _dt.date,
    last_day: _dt.date,
) -> tuple[str, str]:
    """Return (path, html) for one day page."""
    from .lectionary import readings_for_day

    data = readings_for_day(snapshot, day, lang)
    if data is None:
        data = DayReadings()
    show_text = lang == "ar"

    if data.title:
        heading = data.title
    else:
        heading = (
            "قراءات يوم %s %s" % (cal.weekday_name(day, "ar"), gregorian_label(day, "ar"))
            if lang == "ar"
            else "Readings for %s, %s"
            % (cal.weekday_name(day, "en"), gregorian_label(day, "en"))
        )

    body = ['<article class="day">']
    body.append('<header class="day-head">')
    body.append("<h1>%s</h1>" % esc(heading))
    body.append(
        '<p class="coptic">%s <span class="sep">—</span> %s</p>'
        % (
            esc(coptic_label(day, lang)),
            esc(
                ("الموافق " if lang == "ar" else "")
                + cal.weekday_name(day, lang)
                + " "
                + gregorian_label(day, lang)
            ),
        )
    )
    body.append(
        '<div class="listen"><button type="button" id="listen" class="listen-button" '
        'aria-pressed="false">%s</button></div>'
        % ("استمع لقراءات اليوم" if lang == "ar" else "Listen to today's readings")
    )
    body.append("</header>")

    # The printed service book that carries this feast's rite, when one does.
    rite_books = rit.match_day(heading) if lang == "ar" else []
    if rite_books:
        body.append(
            '<p class="synaxarion-link">%s %s</p>'
            % (
                esc("طقس العيد في كتاب:"),
                " · ".join(
                    '<a href="/rites/%s">%s</a>' % (esc(b["id"]), esc(b["title"]))
                    for b in rite_books
                ),
            )
        )

    # What the church's reading programme asks for this day, beside the day's
    # lectionary readings. The programme is a separate table from the lectionary
    # and carries one file per year (2026, 2027).
    programme_portions = programme.portions(day, lang)
    programme_note = programme.note(day) if lang == "ar" else ""
    if programme_portions or programme_note:
        body.append('<section class="programme">')
        body.append(
            "<h2>%s</h2>"
            % ("برنامج قراءة الكنيسة" if lang == "ar" else "The church's reading programme")
        )
        if programme_note:
            body.append('<p class="programme-note">%s</p>' % esc(programme_note))
        if programme_portions:
            grouped = {}
            for portion in programme_portions:
                grouped.setdefault(portion["kind"], []).append(portion)
            body.append('<ul class="programme-list">')
            for kind, label_ar, label_en in programme.KINDS:
                items = grouped.get(kind)
                if not items:
                    continue
                body.append(
                    "<li><b>%s:</b> %s</li>"
                    % (
                        esc(label_ar if lang == "ar" else label_en),
                        " · ".join(esc(item["label"]) for item in items),
                    )
                )
            body.append("</ul>")
        body.append(
            '<div class="programme-actions" data-date="%s" data-year="%d" data-index="%d">'
            % (day.isoformat(), day.year, progress.index_of(day))
        )
        body.append(
            '<button type="button" class="done-button">%s</button>'
            % ("تم القراءة" if lang == "ar" else "Mark as read")
        )
        body.append('<label class="reminder">%s %s</label>' % (
            "تذكير يومي" if lang == "ar" else "Daily reminder",
            reminder_select(lang),
        ))
        body.append('<p class="progress-line" aria-live="polite"></p>')
        body.append("</div>")
        body.append("</section>")

    if lang == "ar":
        body.append('<p class="synaxarion-link"><a href="/agpeya">الأجبية</a></p>')

    coptic_year, coptic_month, coptic_day = cal.to_coptic(day)
    body.append(
        '<p class="synaxarion-link"><a href="%s">%s</a></p>'
        % (
            ("/synaxarion/%d/%d" % (coptic_month, coptic_day))
            if lang == "ar"
            else ("/en/synaxarion/%d/%d" % (coptic_month, coptic_day)),
            esc(
                "سنكسار %d %s" % (coptic_day, cal.month_name(coptic_month, "ar"))
                if lang == "ar"
                else "Synaxarium for %d %s"
                % (coptic_day, cal.month_name(coptic_month, "en"))
            ),
        )
    )

    nav = []
    if first_day <= day - _dt.timedelta(days=1) <= last_day:
        nav.append(
            '<a rel="prev" href="%s">%s</a>'
            % (path_for(day - _dt.timedelta(days=1), lang), "→ اليوم السابق" if lang == "ar" else "← Previous day")
        )
    else:
        nav.append("<span></span>")
    nav.append(
        '<a class="calendar-link" href="%s">%s</a>'
        % (
            "/calendar/%d" % cal.to_coptic(day)[0] if lang == "ar" else "/en/calendar/%d" % cal.to_coptic(day)[0],
            esc(
                digits(
                    "%s %d"
                    % (cal.month_name(cal.to_coptic(day)[1], lang), cal.to_coptic(day)[0]),
                    lang,
                )
            ),
        )
    )
    if first_day <= day + _dt.timedelta(days=1) <= last_day:
        nav.append(
            '<a rel="next" href="%s">%s</a>'
            % (path_for(day + _dt.timedelta(days=1), lang), "اليوم التالي ←" if lang == "ar" else "Next day →")
        )
    else:
        nav.append("<span></span>")
    body.append('<nav class="day-nav" aria-label="التنقل بين الأيام">%s</nav>' % "".join(nav))

    if not show_text:
        body.append(
            '<p class="note">%s <a href="%s">%s</a>.</p>'
            % (
                "The full Arabic text (Van Dyck) is on the" if lang == "en" else "",
                path_for(day, "ar"),
                "Arabic page for this day" if lang == "en" else "",
            )
        )

    sections_html = "".join(
        _render_section(section, lang, show_text, section_index)
        for section_index, section in enumerate(data.sections)
    )
    has_coptic = show_text and 'class="coptext"' in sections_html
    if has_coptic:
        body.append(
            '<p class="coptic-toggle-row"><button id="coptic-toggle" type="button" '
            'aria-pressed="true" aria-controls="main">إخفاء النص القبطي</button>'
            '<span class="coptic-hint">العهد الجديد بالبحيري تحت كل قراءة</span></p>'
        )
    body.append(sections_html)
    if has_coptic:
        body.append(
            '<p class="sources copcredit">النص القبطي: العهد الجديد باللهجة البحيرية، '
            'هورنر 1898، طبعة Bohairica 1.2، <b>ملك عام</b>، عبر '
            '<a href="https://ebible.org/find/show.php?id=copbhc" rel="noopener">eBible.org</a>. '
            'بيتعرض تحت الآية العربية بنفس رقمها، والآيات اللي ملهاش مقابل قبطي بتظهر عربي بس.</p>'
        )

    body.append(
        '<p class="sources">%s</p>'
        % (
            "القراءات من بيانات مشروع <a href=\"https://github.com/pierresaid/katameros-api\" "
            'rel="noopener">katameros-api</a> (رخصة MIT). نص الكتاب المقدس: الطبعة العربية المشكولة '
            'من <a href="https://st-takla.org/Bibles/Download-Arabic-Bible-Doc.html" rel="nofollow noopener" '
            'target="_blank">st-takla.org</a> — منشورة كما وصلت من صاحب المشروع، والنص مش من عندنا.'
            if lang == "ar"
            else 'Readings from the open <a href="https://github.com/pierresaid/katameros-api" '
            'rel="noopener">katameros-api</a> dataset (MIT). English pages list the references only.'
        )
    )
    body.append("</article>")

    page_title = (
        "%s | %s" % (heading, SITE_NAME[lang]) if lang == "en" else "%s | %s" % (heading, SITE_NAME[lang])
    )
    description = (
        "%s — %s" % (heading, coptic_label(day, lang))
        if lang == "ar"
        else "%s — %s" % (heading, coptic_label(day, lang))
    )
    json_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": heading,
        "inLanguage": lang,
        "datePublished": day.isoformat(),
        "author": {"@type": "Person", "name": AUTHOR_AR if lang == "ar" else AUTHOR_EN},
        "publisher": {"@type": "Organization", "name": SITE_NAME[lang], "url": base},
        "url": url_for(day, lang, base),
    }
    page = shell(
        lang,
        path_for(day, lang),
        page_title,
        description,
        "".join(body),
        base,
        json_ld=json_ld,
        sources=[SYN_SOURCE_URL] + ([BIBLE_SOURCE_URL] if show_text else []),
    )
    return path_for(day, lang), page


# --------------------------------------------------------------------------- #
# index pages
# --------------------------------------------------------------------------- #
def _day_summary(data, lang: str) -> str:
    """One line naming what is read, used on the home and calendar pages."""
    bits = []
    for section in data.sections:
        for subsection in section["subsections"]:
            if not subsection:
                continue
            for reading in subsection["readings"]:
                if reading["type"] == rd.SYNAXARIUM:
                    continue
                for passage in reading["passages"]:
                    bits.append(
                        "%s %s" % (passage["book_name"], reading_ref_label(passage, lang))
                    )
    return " · ".join(bits)


def _today_date_script(lang: str) -> str:
    """Re-point the homepage's "today" block at the visitor's real day.

    The site is generated once per build, so the day baked into the homepage
    freezes until the next deploy. This script moves the block to today's
    Cairo date in the browser. Without JavaScript the baked day stays on the
    page and the fallback links below still reach the calendar and the search.
    """
    label = "افتح قراءات اليوم كاملة" if lang == "ar" else "Open today’s full readings"
    note = (
        'لو الجافاسكريبت متوقف، اختَر تاريخًا من <a href="/calendar">التقويم</a> '
        'أو <a href="/search">البحث</a>.'
        if lang == "ar"
        else 'If JavaScript is off, pick a date from the <a href="/en/calendar">calendar</a> '
        'or <a href="/en/search">search</a>.'
    )
    js = """<script>(function(){
var s=document.getElementById('today');
if(!s||!window.Intl)return;
var baked=s.getAttribute('data-day'),lang=s.getAttribute('data-lang'),iso=null;
try{
  var parts=new Intl.DateTimeFormat('en-GB',{timeZone:'Africa/Cairo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  var o={};
  for(var i=0;i<parts.length;i++){o[parts[i].type]=parts[i].value;}
  iso=o.year+'-'+o.month+'-'+o.day;
}catch(e){return;}
if(!iso||iso===baked)return;
var href=(lang==='ar'?'/':'/en/')+iso;
var label;
try{
  label=new Intl.DateTimeFormat(lang==='ar'?'ar-EG':'en-GB',{timeZone:'Africa/Cairo',weekday:'long',day:'numeric',month:'long',year:'numeric'}).format(new Date());
}catch(e){label=iso;}
var a=document.getElementById('today-link');
if(a){a.setAttribute('href',href);a.textContent=label;}
var d=document.getElementById('today-date');
if(d){d.textContent=label;}
var box=document.getElementById('today-readings');
if(box){
  var p=document.createElement('p');
  p.className='summary';
  var l=document.createElement('a');
  l.setAttribute('href',href);
  l.textContent=LABEL_JSON;
  p.appendChild(l);
  box.innerHTML='';
  box.appendChild(p);
}
})();</script>"""
    # The label goes into JavaScript, so it must be a real string literal:
    # dropping the raw Arabic text in unquoted is a syntax error that kills the
    # whole script (the site then silently keeps the baked day).
    return (
        js.replace("LABEL_JSON", json.dumps(label, ensure_ascii=False))
        + '<noscript><p class="summary">' + note + "</p></noscript>"
    )


def home_page(snapshot, day, lang: str, base: str, index: dict) -> tuple[str, str]:
    from .lectionary import readings_for_day

    data = readings_for_day(snapshot, day, lang) or DayReadings()
    title = (
        "القطمارس: قراءات الكنيسة القبطية كل يوم"
        if lang == "ar"
        else "Katameros: the Coptic Orthodox daily readings"
    )
    description = (
        "قراءات القطمارس اليومية بالعربية: العشية وباكر والقداس، مع التقويم القبطي والأعياد والأصوام والبحث في أي تاريخ."
        if lang == "ar"
        else "Daily Coptic Orthodox readings (vespers, matins, liturgy) with the Coptic calendar, feasts and fasts, and search by date."
    )
    body = ['<section class="hero">']
    body.append("<h1>%s</h1>" % ("القطمارس" if lang == "ar" else "Katameros"))
    body.append(
        '<p class="lead">%s</p>'
        % (
            "قراءات اليوم في الكنيسة القبطية الأرثوذكسية، عربي وإنجليزي، بلا إعلانات ولا اشتراك."
            if lang == "ar"
            else "Today's readings in the Coptic Orthodox Church, in Arabic and English, with no ads and no subscription."
        )
    )
    body.append(
        '<p class="updated">%s <time datetime="%s">%s</time></p>'
        % (
            "آخر تحديث:" if lang == "ar" else "Last updated:",
            _dt.date.today().isoformat(),
            esc(gregorian_label(_dt.date.today(), lang)),
        )
    )
    body.append("</section>")
    body.append('<section class="install">')
    body.append(
        '<h2>%s</h2>'
        % ("ثبّت الموقع على موبايلك" if lang == "ar" else "Keep it on your phone")
    )
    body.append(
        '<p class="lead">%s</p>'
        % (
            "الموقع بيشتغل بدون إنترنت بعد أول زيارة، وممكن تفتحه من أيقونة على الشاشة الرئيسية."
            if lang == "ar"
            else "The site keeps working offline after the first visit, and it can sit on your home screen."
        )
    )
    body.append(
        '<ul class="install-steps">%s</ul>'
        % "".join(
            "<li><b>%s</b> %s</li>" % (esc(name), esc(step))
            for name, step in (
                (
                    ("آيفون وآيباد (Safari)", "زر المشاركة ← «إضافة إلى الشاشة الرئيسية»"),
                    ("أندرويد (Chrome)", "قائمة النقط الثلاث ← «تثبيت التطبيق» أو «إضافة إلى الشاشة الرئيسية»"),
                    ("كمبيوتر (Chrome أو Edge)", "أيقونة التثبيت في شريط العنوان، أو قائمة المتصفح ← «تثبيت»"),
                )
                if lang == "ar"
                else (
                    ("iPhone and iPad (Safari)", "Share, then Add to Home Screen"),
                    ("Android (Chrome)", "Three-dot menu, then Install app or Add to Home screen"),
                    ("Desktop (Chrome or Edge)", "The install icon in the address bar, or the browser menu, then Install"),
                )
            )
        )
    )
    body.append("</section>")
    body.append(
        '<section class="today" id="today" data-day="%s" data-lang="%s">'
        % (day.isoformat(), lang)
    )
    body.append(
        '<p class="eyebrow">%s</p>' % ("قراءات اليوم" if lang == "ar" else "Today's readings")
    )
    body.append(
        '<h2><a id="today-link" href="%s">%s</a></h2>'
        % (
            path_for(day, lang),
            esc(data.title or "%s %s" % (cal.weekday_name(day, lang), gregorian_label(day, lang))),
        )
    )
    body.append(
        '<p class="coptic" id="today-date">%s <span class="sep">—</span> %s</p>'
        % (esc(coptic_label(day, lang)), esc(gregorian_label(day, lang)))
    )
    cards = reading_cards(data, day, lang)
    body.append('<div id="today-readings">')
    if cards:
        body.append('<ul class="reading-cards">')
        # An odd number of cards would leave a hole in the last row, so the last
        # one takes the whole row instead.
        odd = len(cards) % 2 == 1
        for position, card in enumerate(cards):
            wide = ' class="wide"' if odd and position == len(cards) - 1 else ""
            body.append(
                '<li%s><a href="%s"><b>%s</b><span class="svc">%s</span>'
                '<span class="refs">%s</span></a></li>'
                % (
                    wide,
                    esc(card["href"]),
                    esc(card["label"]),
                    esc(card["service"]),
                    " · ".join(esc(ref) for ref in card["refs"]),
                )
            )
        body.append("</ul>")
    else:
        body.append('<p class="summary">%s</p>' % esc(_day_summary(data, lang)))
    body.append("</div>")
    body.append(_today_date_script(lang))
    body.append("</section>")
    body.append('<section class="browse"><h2>%s</h2><ul class="cards">' % ("تصفّح" if lang == "ar" else "Browse"))
    coptic_year = cal.to_coptic(day)[0]
    body.append(
        '<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
        % (
            "/calendar/%d" % coptic_year if lang == "ar" else "/en/calendar/%d" % coptic_year,
            esc(
                ("السنة القبطية %d" % coptic_year)
                if lang == "ar"
                else ("Coptic year %d" % coptic_year)
            ),
            "شهورها وأيامها" if lang == "ar" else "Its months and days",
        )
    )
    body.append(
        '<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
        % (
            "/occasions" if lang == "ar" else "/en/occasions",
            "الأعياد والأصوام" if lang == "ar" else "Feasts &amp; fasts",
            "كل يوم له اسم مناسبة" if lang == "ar" else "Every titled day of the year",
        )
    )
    body.append(
        '<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
        % (
            "/search" if lang == "ar" else "/en/search",
            "بحث" if lang == "ar" else "Search",
            "ابحث بتاريخ أو مناسبة" if lang == "ar" else "Search by date or occasion",
        )
    )
    body.append("</ul></section>")

    # The nearest titled days, so the page does not stop at the browse cards.
    upcoming = []
    for offset in range(1, 150):
        later = day + _dt.timedelta(days=offset)
        info = index.get(later)
        if info and info.get("title"):
            upcoming.append((later, info))
        if len(upcoming) >= 4:
            break
    if upcoming:
        body.append(
            '<section class="upcoming"><h2>%s</h2><ul class="cards">'
            % ("أقرب الأعياد والمناسبات" if lang == "ar" else "Next feasts and commemorations")
        )
        for later, info in upcoming:
            body.append(
                '<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
                % (
                    path_for(later, lang),
                    esc(info["title"]),
                    esc(
                        digits(
                            "%d %s" % (info["coptic_day"], cal.month_name(info["coptic_month"], lang)),
                            lang,
                        )
                    ),
                )
            )
        body.append("</ul></section>")

    if lang == "ar":
        new_items = [
            ("/synaxarion", "السنكسار", "سير القديسين لكل يوم، بالنص الكامل"),
            ("/agpeya", "الأجبية", "صلوات السواعي السبع"),
            ("/bible", "الكتاب المقدس", "النص العربي المشكول كاملًا"),
            ("https://copticcorner.pages.dev/al7an/", "فهرس الألحان", "٥٠٦ أسماء لحن — بقى على موقع زاوية قبطية"),
            ("/rites", "مكتبة الطقوس", "خمسة كتب طقس بترتيب خدمتها"),
        ]
        body.append(
            '<section class="whatsnew"><h2>%s</h2><ul class="cards">' % "أقسام الموقع"
        )
        for href, name, note in new_items:
            body.append(
                '<li><a href="%s"><b>%s</b><span>%s</span></a></li>' % (href, esc(name), esc(note))
            )
        body.append("</ul></section>")

    body.append('<section class="about"><h2>%s</h2>' % ("عن الموقع" if lang == "ar" else "About"))
    body.append(
        "<p>%s</p>"
        % (
            'موقع ثابت سريع، من غير سيرفر ولا قاعدة بيانات، مبني بمولّد مفتوح المصدر في '
            '<a href="https://github.com/BishoElkomos/katameros" rel="noopener">ريبو القطمارس</a>. '
            'القراءات من بيانات <a href="https://github.com/pierresaid/katameros-api" rel="noopener">katameros-api</a> (رخصة MIT). '
            'وإزاي بتتختار، والأيام اللي المصادر بتختلف عليها، وتصحيحات النص، كلها في '
            '<a href="/notes">صفحة الملاحظات</a>.'
            if lang == "ar"
            else 'A fast static site, no server and no database, built by the open-source generator in the '
            '<a href="https://github.com/BishoElkomos/katameros" rel="noopener">Katameros repository</a>. '
            'Readings from the <a href="https://github.com/pierresaid/katameros-api" rel="noopener">katameros-api</a> dataset (MIT). '
            'How a day is chosen, the days the sources disagree on and the corrections to the text are all on '
            '<a href="/en/notes">the notes page</a>.'
        )
    )
    body.append("</section>")
    page_title = "%s | %s" % (title, AUTHOR_AR if lang == "ar" else AUTHOR_EN)
    path = "/" if lang == "ar" else "/en/"
    return path, shell(lang, path, page_title, description, "".join(body), base)


def calendar_index_page(years, lang: str, base: str) -> tuple[str, str]:
    body = ['<section class="page-head">']
    body.append("<h1>%s</h1>" % ("التقويم القبطي" if lang == "ar" else "Coptic calendar"))
    body.append(
        "<p>%s</p>"
        % (
            "ثلاثة عشر شهرًا، ثلاثون يومًا لكل شهر، والنسئ خمسة أو ستة."
            if lang == "ar"
            else "Thirteen months: thirty days each, and Nasie of five or six."
        )
    )
    body.append("</section>")
    for year in years:
        start = cal.coptic_year_start(year)
        end = cal.coptic_year_start(year + 1) - _dt.timedelta(days=1)
        body.append('<section class="year">')
        body.append(
            '<h2><a href="%s">%s</a></h2>'
            % (
                "/calendar/%d" % year if lang == "ar" else "/en/calendar/%d" % year,
                esc("%s %d" % (cal.month_name(1, lang), year)),
            )
        )
        body.append(
            '<p class="range">%s — %s</p>'
            % (esc(gregorian_label(start, lang)), esc(gregorian_label(end, lang)))
        )
        body.append("</section>")
    path = "/calendar" if lang == "ar" else "/en/calendar"
    title = "التقويم القبطي | القطمارس" if lang == "ar" else "Coptic calendar | Katameros"
    description = (
        "السنتان القبطيتان ١٧٤٣ و١٧٤٤ بشهورهما وأيام كل شهر."
        if lang == "ar"
        else "The Coptic years 1743 and 1744, month by month."
    )
    return path, shell(lang, path, title, description, "".join(body), base)


def calendar_year_page(year: int, lang: str, base: str) -> tuple[str, str]:
    body = ['<section class="page-head">']
    body.append(
        '<p class="eyebrow"><a href="%s">%s</a></p>'
        % ("/calendar" if lang == "ar" else "/en/calendar", "التقويم" if lang == "ar" else "Calendar")
    )
    body.append(
        "<h1>%s</h1>"
        % esc(("السنة القبطية %d" % year) if lang == "ar" else ("Coptic year %d" % year))
    )
    body.append("</section>")
    body.append('<ul class="months">')
    for month in range(1, 14):
        start = cal.to_gregorian(year, month, 1)
        length = cal.coptic_month_length(year, month)
        end = cal.to_gregorian(year, month, length)
        body.append(
            '<li><a href="%s"><b>%s</b><span>%s — %s</span><em>%s</em></a></li>'
            % (
                "/calendar/%d-%d" % (year, month) if lang == "ar" else "/en/calendar/%d-%d" % (year, month),
                esc(cal.month_name(month, lang)),
                esc(gregorian_label(start, lang)),
                esc(gregorian_label(end, lang)),
                esc(("%d يومًا" % length) if lang == "ar" else ("%d days" % length)),
            )
        )
    body.append("</ul>")
    path = "/calendar/%d" % year if lang == "ar" else "/en/calendar/%d" % year
    title = ("السنة القبطية %d | القطمارس" % year) if lang == "ar" else ("Coptic year %d | Katameros" % year)
    description = (
        "شهور السنة القبطية %d وتواريخها الميلادية." % year
        if lang == "ar"
        else "The months of Coptic year %d and their Gregorian dates." % year
    )
    return path, shell(lang, path, title, description, "".join(body), base)


def calendar_month_page(year: int, month: int, lang: str, base: str, index: dict) -> tuple[str, str]:
    length = cal.coptic_month_length(year, month)
    body = ['<section class="page-head">']
    body.append(
        '<p class="eyebrow"><a href="%s">%s</a></p>'
        % (
            "/calendar/%d" % year if lang == "ar" else "/en/calendar/%d" % year,
            esc(("%s %d" % (cal.month_name(1, lang), year))),
        )
    )
    body.append("<h1>%s %d</h1>" % (esc(cal.month_name(month, lang)), year))
    body.append("</section>")
    body.append('<table class="month"><thead><tr>')
    heads = ["اليوم", "الميلادي", "المناسبة"] if lang == "ar" else ["Day", "Gregorian", "Occasion"]
    body.append("".join("<th>%s</th>" % head for head in heads))
    body.append("</tr></thead><tbody>")
    for day_of_month in range(1, length + 1):
        day = cal.to_gregorian(year, month, day_of_month)
        info = index.get(day)
        body.append(
            '<tr><td><a href="%s">%s</a></td><td><a href="%s">%s</a></td><td>%s</td></tr>'
            % (
                path_for(day, lang),
                esc(digits(day_of_month, lang)),
                path_for(day, lang),
                esc(gregorian_label(day, lang)),
                esc(info["title"] if info and info["title"] else "—"),
            )
        )
    body.append("</tbody></table>")
    path = "/calendar/%d-%d" % (year, month) if lang == "ar" else "/en/calendar/%d-%d" % (year, month)
    title = "%s %d | %s" % (cal.month_name(month, lang), year, SITE_NAME[lang])
    description = (
        "أيام شهر %s من السنة القبطية %d بتواريخها الميلادية ومناسباتها."
        % (cal.month_name(month, lang), year)
        if lang == "ar"
        else "Every day of %s %d with its Gregorian date and occasion."
        % (cal.month_name(month, lang), year)
    )
    return path, shell(lang, path, title, description, "".join(body), base)


#: The hours the church prays in daylight, and the ones after sunset.
AGPEYA_DAY = {"prime", "terce", "sext", "none"}

_TIME_RE = re.compile(r"[^.،\n]{0,20}تقابل[^.،\n]{0,60}")


def agpeya_time_hint(item: dict) -> str:
    """The hour's own statement of which clock hour it matches, if it makes one.

    The book says it in its own words («وتقابل الثانية عشرة ظهرا بالتوقيت
    الإفرنجي»), so the card repeats that line instead of inventing a time.
    """
    text = " ".join(
        paragraph for section in item["sections"] for paragraph in section.get("paragraphs", [])
    )
    match = _TIME_RE.search(text)
    return match.group(0).strip(" .،") if match else ""


def agpeya_first_line(item: dict) -> str:
    """The opening line of the prayer, for the card."""
    for section in item["sections"]:
        for paragraph in section.get("paragraphs", []):
            text = paragraph.strip()
            if len(text) > 40:
                return text
    return ""


def agpeya_index_page(lang: str, base: str) -> tuple[str, str]:
    body = ['<section class="page-head">']
    body.append('<p class="eyebrow">القطمارس</p>')
    body.append("<h1>الأجبية</h1>")
    body.append(
        '<p class="lede">%s</p>'
        % esc("صلوات الأجبية الثماني بترتيبها في اليوم: أربع نهارية وأربع بعد الغروب، كل صلاة في صفحتها بالنص الكامل.")
    )
    body.append("</section>")
    body.append('<ul class="months hours">')
    for item in agp.hours():
        day = item["slug"] in AGPEYA_DAY
        hint = agpeya_time_hint(item)
        first = agpeya_first_line(item)
        body.append(
            '<li class="hour %s"><a href="/agpeya/%s">'
            '<b>صلاة %s</b>'
            '<span class="tag">%s</span>'
            '%s%s'
            '<span class="meta">%s</span>'
            "</a></li>"
            % (
                "day" if day else "night",
                item["slug"],
                esc(item["name_ar"]),
                "نهارية" if day else "مساء وليل",
                ('<span class="when">%s</span>' % esc(hint)) if hint else "",
                ('<span class="snip">%s</span>' % esc(first)) if first else "",
                esc(
                    "%d قطعة · %d كلمة"
                    % (len(item["sections"]), item.get("words", 0))
                ),
            )
        )
    body.append("</ul>")
    path = "/agpeya"
    return path, shell(
        lang,
        path,
        "الأجبية | القطمارس",
        "صلوات الأجبية السبع بالنص الكامل: باكر، الثالثة، السادسة، التاسعة، الغروب، النوم، ونصف الليل.",
        "".join(body),
        base,
    )


def agpeya_page(slug: str, lang: str, base: str) -> tuple[str, str]:
    item = agp.hour(slug)
    if item is None:
        return "/agpeya", ""
    body = ['<article class="synaxarion">']
    body.append('<section class="page-head">')
    body.append('<p class="eyebrow"><a href="/agpeya">الأجبية</a></p>')
    body.append("<h1>صلاة %s</h1>" % esc(item["name_ar"]))
    body.append("</section>")
    for section in item["sections"]:
        body.append('<section class="agpeya-piece">')
        if section["title"]:
            body.append("<h2>%s</h2>" % esc(section["title"]))
        for paragraph in section["paragraphs"]:
            body.append("<p>%s</p>" % esc(paragraph))
        body.append("</section>")
    body.append("</article>")
    path = "/agpeya/%s" % slug
    return path, shell(
        lang,
        path,
        "صلاة %s | القطمارس" % item["name_ar"],
        "صلاة %s من الأجبية القبطية بالنص الكامل." % item["name_ar"],
        "".join(body),
        base,
    )


# --------------------------------------------------------------------------- #
# the Bible section
# --------------------------------------------------------------------------- #
def bible_index_page(lang: str, base: str) -> tuple[str, str]:
    """Every book the site carries, in three groups."""
    body = ['<section class="page-head">']
    body.append('<p class="eyebrow">القطمارس</p>')
    body.append("<h1>الكتاب المقدس</h1>")
    body.append(
        '<p class="lead">النص الكامل بالتشكيل، %s سفرًا. القراءات في صفحات الأيام '
        "مأخوذة من هذا النص نفسه.</p>" % digits(str(len(bib.books())), lang)
    )
    body.append("</section>")
    for group in ("old", "new", "deut"):
        items = bib.books(group)
        if not items:
            continue
        body.append('<section class="browse">')
        body.append("<h2>%s</h2>" % esc(bib.GROUPS[group]))
        if group in bib.GROUP_NOTE:
            body.append('<p class="note">%s</p>' % esc(bib.GROUP_NOTE[group]))
        body.append('<ul class="months">')
        for item in items:
            body.append(
                '<li><a href="/bible/%s"><b>%s</b><span>%s إصحاح</span></a></li>'
                % (item["id"], esc(item["name_ar"]), digits(str(len(item["chapters"])), lang))
            )
        body.append("</ul>")
        body.append("</section>")
    body.append(bible_attribution(lang))
    path = "/bible"
    return path, shell(
        lang,
        path,
        "الكتاب المقدس | القطمارس",
        "الكتاب المقدس كاملًا بالتشكيل: العهد القديم والعهد الجديد والأسفار القانونية الثانية.",
        "".join(body),
        base,
        sources=[BIBLE_SOURCE_URL],
    )


def bible_book_page(book_id: str, lang: str, base: str) -> tuple[str, str]:
    """One book: its chapters, and nothing else, so the page stays light."""
    item = bib.book(book_id)
    if item is None:
        return "/bible", ""
    chapters = item["chapters"]
    label = "المزمور" if item["id"] == "psalms" else "الإصحاح"
    body = ['<section class="page-head">']
    body.append(
        '<p class="eyebrow"><a href="/bible">الكتاب المقدس</a> · %s</p>'
        % esc(bib.GROUPS[item["group"]])
    )
    body.append("<h1>%s</h1>" % esc(item["name_ar"]))
    body.append(
        '<p class="summary">%s %s · %s آية</p>'
        % (
            digits(str(len(chapters)), lang),
            "مزمورًا" if item["id"] == "psalms" else "إصحاحًا",
            digits(str(sum(len(chapter) for chapter in chapters)), lang),
        )
    )
    body.append("</section>")
    body.append('<ul class="months">')
    for number in range(1, len(chapters) + 1):
        body.append(
            '<li><a href="/bible/%s/%d"><b>%s %s</b></a></li>'
            % (item["id"], number, label, digits(str(number), lang))
        )
    body.append("</ul>")
    body.append(bible_attribution(lang))
    path = "/bible/%s" % book_id
    return path, shell(
        lang,
        path,
        "%s | الكتاب المقدس | القطمارس" % item["name_ar"],
        "%s كاملًا بالتشكيل، %s إصحاحًا." % (item["name_ar"], digits(str(len(chapters)), lang)),
        "".join(body),
        base,
        sources=[BIBLE_SOURCE_URL],
    )


def bible_chapter_page(book_id: str, number: int, lang: str, base: str) -> tuple[str, str]:
    """One chapter, with the neighbours one tap away."""
    item = bib.book(book_id)
    if item is None or not 1 <= number <= len(item["chapters"]):
        return "/bible", ""
    verses = bib.chapter(book_id, number)
    label = "المزمور" if item["id"] == "psalms" else "الإصحاح"
    body = ['<article class="bible">']
    body.append('<section class="page-head">')
    body.append(
        '<p class="eyebrow"><a href="/bible">الكتاب المقدس</a> · '
        '<a href="/bible/%s">%s</a></p>' % (item["id"], esc(item["name_ar"]))
    )
    body.append("<h1>%s %s</h1>" % (label, digits(str(number), lang)))
    body.append("</section>")
    nav = ['<nav class="chapnav" aria-label="التنقل بين الإصحاحات">']
    if number > 1:
        nav.append('<a href="/bible/%s/%d">→ %s السابق</a>' % (item["id"], number - 1, label))
    nav.append('<a href="/bible/%s">كل الإصحاحات</a>' % item["id"])
    if number < len(item["chapters"]):
        nav.append('<a href="/bible/%s/%d">%s التالي ←</a>' % (item["id"], number + 1, label))
    nav.append("</nav>")
    body.append("".join(nav))
    body.append(
        '<div class="listen"><button type="button" id="listen" class="listen-button" '
        'aria-pressed="false">استمع للإصحاح</button></div>'
    )
    rendered = " ".join(
        '<span class="v"><i>%s</i> %s</span>' % (esc(digits(str(verse), lang)), esc(text))
        for verse, text in verses
        if text
    )
    body.append('<p class="text">%s</p>' % rendered)
    body.append(bible_attribution(lang))
    body.append("".join(nav))
    body.append("</article>")
    path = "/bible/%s/%d" % (book_id, number)
    return path, shell(
        lang,
        path,
        "%s %s | الكتاب المقدس | القطمارس" % (item["name_ar"], digits(str(number), lang)),
        "%s %s من %s بالتشكيل الكامل." % (label, digits(str(number), lang), item["name_ar"]),
        "".join(body),
        base,
        sources=[BIBLE_SOURCE_URL],
    )


def rights_page(lang: str, base: str) -> tuple[str, str]:
    """What is the author's work here, and what belongs to someone else."""
    if lang == "ar":
        rows = [
            ("المولّد والتصميم", "كود بايثون الذي يبني الموقع، والتصميم والواجهة، وتنظيم البيانات، وبنية الصفحات، والاختبارات: من عمل %s، © ٢٠٢٦، برخصة MIT." % AUTHOR_AR),
            ("الكتاب المقدس — النص العربي المشكول", 'النسخة المشكولة التي وصلت من المالك من [[st-takla]]، منشورة كما هي، والنص مش من عمل الموقع. تصحيحات الترقيم الأربعة مسجّلة في corrections.md، ولا تغيير في النص غيرها.'),
            ("الكتاب المقدس — NKJV", "غير منشور في الموقع. الصفحات الإنجليزية تعرض المراجع فقط، والنص يبقى عند ناشره."),
            ("بيانات القطمارس", "من مشروع katameros-api برخصة MIT (جداول القراءات والأعياد والأصوام)."),
            ("نص السنكسار", "النص التقليدي للسنكسار القبطي، منقول كما هو من قاعدة بيانات katameros-api."),
            ("نصوص الأجبية", "الصلوات القبطية، تراث كنسي متاح للجميع، منقولة كما هي."),
            ("خط أميري", "برخصة SIL Open Font License 1.1، وملف الرخصة مشحون مع الخط."),
            ("فهرس الألحان", "أسماء الألحان وأرقام صفحاتها وأنواعها من خمسة عشر كتاب ألحان مطبوع (إعداد المرتل مينا صبحي). كل الحقوق محفوظة ومش مشمولة برخصة MIT؛ المنشور فهرس فقط، ومفيش أي نص من نصوص الألحان. الفهرس انتقل لموقع زاوية قبطية: https://copticcorner.pages.dev/al7an/"),
            ("بيانات كتب الطقوس", "أسماء أقسام خمسة كتب طقس مطبوعة وترتيبها وأرقام صفحاتها. كل الحقوق محفوظة لأصحاب الكتب ومش مشمولة برخصة MIT؛ المنشور فهرس وترتيب فقط، ومفيش أي نص من الكتب على الموقع."),
            ("برنامج القراءة ٢٠٢٦", "جدول تواريخ وقراءات من كتيّب برنامج قراءة الكنيسة — كنيسة العذراء ومارمينا بمنيا القمح. الجدول وقائع، ولا يدّعي الموقع ملكيته."),
        ]
        head = "حقوق واستخدام"
        lede = ("هذا الموقع مبني بمولّد كتبه %s. المولّد والتصميم وتنظيم البيانات من عمله، "
                "والنصوص المنقولة ملك أصحابها كما هو موضّح أدناه. لا يدّعي الموقع ملكية أي نص ليس من عمله." % AUTHOR_AR)
        how = ("لو أعدت استخدام المولّد أو التصميم: اذكر اسم المؤلف ورابط الموقع، مع نص رخصة MIT. "
               "ولو أعدت استخدام أي نص منقول: اتبع رخصة مصدره المذكورة أعلاه، واذكر المصدر.")
        contact = "لأي استفسار عن الحقوق: من خلال الموقع %s." % base
    else:
        rows = [
            ("The generator and the design", "The Python that builds this site, the design and interface, the arrangement of the data, the page structure and the tests are %s's work, © 2026, MIT licensed." % AUTHOR_EN),
            ("Bible text — diacritised Arabic", 'The diacritised edition supplied by the project owner from [[st-takla]], published as received; the text is not this site\'s work. The four numbering corrections are recorded in corrections.md; nothing else was changed.'),
            ("Bible text — NKJV", "Not published here. The English pages list references only; the text stays with its publisher."),
            ("Lectionary data", "From the katameros-api project under the MIT licence (reading, feast and fast tables)."),
            ("Synaxarium text", "The traditional Coptic Synaxarium, reproduced as published in the katameros-api database."),
            ("Agpeya text", "The Coptic prayers, church heritage in common use, reproduced as they stand."),
            ("Amiri font", "SIL Open Font License 1.1, shipped with its licence file."),
            ("Hymn index", "Hymn names, their printed page numbers and types, from fifteen printed hymn books (prepared by al-murattil Mena Sobhy). All rights reserved and not covered by the MIT licence; only the index is published, no hymn text appears on this site."),
            ("Rite books index", "The section names, order and printed page numbers of five printed service books. All rights reserved to the books' publishers and not covered by the MIT licence; only the index is published, no text from the books appears on this site."),
            ("Reading programme 2026", "A table of dates and portions from the printed programme of the Church of St Mary & St Mina, Minya al-Qamh. The table is a schedule of facts; this site claims no ownership of it."),
        ]
        head = "Rights and use"
        lede = ("This site is built by a generator written by %s. The generator, the design and the "
                "arrangement of the data are the author's work; the texts reproduced here belong to "
                "their sources as set out below. The site claims no ownership of any text that is not "
                "the author's." % AUTHOR_EN)
        how = ("If you reuse the generator or the design, credit the author and link to this site, and "
               "keep the MIT notice. If you reuse any reproduced text, follow the licence of its source "
               "above and name that source.")
        contact = "Questions about rights: through the site at %s." % base

    body = ['<section class="page-head">']
    body.append('<p class="eyebrow">%s</p>' % esc(SITE_NAME[lang]))
    body.append("<h1>%s</h1>" % esc(head))
    body.append('<p class="lede">%s</p>' % esc(lede))
    body.append("</section>")
    body.append('<dl class="rights-list">')
    for term, text in rows:
        cell = esc(text)
        for token, anchor in _RIGHTS_LINKS.items():
            cell = cell.replace(esc(token), anchor)
        body.append("<dt>%s</dt><dd>%s</dd>" % (esc(term), cell))
    body.append("</dl>")
    body.append("<h2>%s</h2>" % ("كيف تنسب" if lang == "ar" else "How to credit"))
    body.append("<p>%s</p>" % esc(how))
    body.append("<p>%s</p>" % esc(contact))
    path = "/rights" if lang == "ar" else "/en/rights"
    title = "%s | %s" % (head, SITE_NAME[lang])
    return path, shell(lang, path, title, lede[:150], "".join(body), base)


# --------------------------------------------------------------------------- #
# notes page
# --------------------------------------------------------------------------- #
#: The days the comparison before publishing found the sources disagreeing on,
#: plus the one day the owner settled himself.  The Coptic date is the key; the
#: Gregorian date and the link are worked out at build time, so the page never
#: points at a day the build did not produce.
NOTED_DAYS = [
    {
        "coptic": (1743, 6, 8),
        "ar": (
            "٨ أمشير",
            "عيد دخول السيد المسيح الهيكل",
            "قواعد التقويم اللي المولّد اتبنى عليها بتحط العيد ٦ برمودة، والكنيسة والتطبيق "
            "اللي البيانات جاية منه بيحطوه ٨ أمشير. الموقع بيتبع ٨ أمشير، و٦ برمودة عنده يوم عادي.",
        ),
        "en": (
            "8 Amshir",
            "The Entry of our Lord into the Temple",
            "The calendar rules the generator was built on place the feast on 6 Baramouda; "
            "the Coptic Church, and the application the data comes from, keep it on 8 Amshir. "
            "This site follows 8 Amshir, and 6 Baramouda is an ordinary day here.",
        ),
    },
    {
        "coptic": (1743, 8, 23),
        "ar": (
            "٢٣ برمودة",
            "الخلاف في مجموعة القراءات كلها",
            "في سنة ١٧٤٣ وقع اليوم سبت النور؛ شوف القسم اللي تحت.",
        ),
        "en": (
            "23 Baramouda",
            "The whole set of readings differs",
            "In 1743 the day fell on Joyous Saturday; see the section below.",
        ),
    },
    {
        "coptic": (1743, 6, 30),
        "ar": (
            "٣٠ أمشير",
            "الخلاف في مجموعة القراءات كلها",
            "في سنة ١٧٤٣ وقع اليوم في أول أسبوع من الصوم الكبير.",
        ),
        "en": (
            "30 Amshir",
            "The whole set of readings differs",
            "In 1743 the day fell in the first week of Great Lent.",
        ),
    },
    {
        "coptic": (1743, 11, 26),
        "ar": (
            "٢٦ أبيب",
            "الخلاف في مجموعة القراءات كلها",
            "مفيش عيد ولا صوم على اليوم في ١٧٤٣.",
        ),
        "en": (
            "26 Abib",
            "The whole set of readings differs",
            "The day carries no feast or fast in 1743.",
        ),
    },
]

#: The four places the published Bible text differs from the file it came in,
#: taken from corrections.md in the repository.
BIBLE_CORRECTIONS = [
    (
        "مزامير ٧٢",
        "Psalms 72",
        "psalms",
        72,
        "اتضافت الآية ٢٠: «هُنَا تَنْتَهِي صَلَوَاتُ دَاوُدَ بْنِ يَسَّى.»",
        "Verse 20 was added: “The prayers of David the son of Jesse are ended.”",
        "خاتمة المزمور كانت ساقطة من ملف المصدر، وموجودة في الطبعات القياسية.",
        "The psalm's closing verse was missing from the source file and is present in the standard editions.",
    ),
    (
        "متى ١٧",
        "Matthew 17",
        "matthew",
        17,
        "الآية ٢٥ كانت شايلة نص ٢٥ و٢٦ مع بعض، والرقم ٢٦ ساقط؛ فُصلت عند «قَالَ لَهُ بُطْرُسُ»، فصار الإصحاح ٢٧ آية.",
        "Verse 25 carried the text of 25 and 26 together and the number 26 was missing; the two were split at “Peter said unto him”, so the chapter now has 27 verses.",
        "الرقم ٢٦ مش موجود في المصدر والنص موجود، والفصل بيرجّع الترقيم المعياري.",
        "The number 26 is absent from the source while its text is there; splitting restores the standard numbering.",
    ),
    (
        "مزامير ١٥٠",
        "Psalms 150",
        "psalms",
        150,
        "الآية ٥ كانت شايلة نص ٥ و٦ مع بعض؛ فُصلت عند «كُلُّ نَسَمَةٍ»، فصار المزمور ٦ آيات.",
        "Verse 5 carried the text of 5 and 6 together; the two were split at “Let every thing that hath breath”, so the psalm now has 6 verses.",
        "الرقم ٦ مش موجود في المصدر والنص موجود.",
        "The number 6 is absent from the source while its text is there.",
    ),
    (
        "نحميا ٧",
        "Nehemiah 7",
        "nehemiah",
        7,
        "المصدر بيقسم ٧:٧٣ لآيتين (٧٣ و٧٤)، ودُمجوا في آية واحدة، فصار الإصحاح ٧٣ آية.",
        "The source splits 7:73 into two verses (73 and 74); they were joined into one, so the chapter now has 73 verses.",
        "الترقيم المعياري آية واحدة، والنص ما اتغيّرش.",
        "The standard numbering is a single verse, and the text is unchanged.",
    ),
]

#: Places the source itself is unusual, left exactly as it came.
SOURCE_NOTES = [
    (
        "سيراخ ٢٩:١٦-١٧",
        "Sirach 29:16-17",
        "sirach",
        29,
        "رقمان بلا نص في المصدر. الترقيم محفوظ زي ما هو عشان ما يزحزش اللي بعده، والآيتين ما بيتعرضوش في الصفحة.",
        "Two numbers with no text in the source. The numbering is kept as it stands so nothing after it shifts, and the two verses are not shown on the page.",
    ),
    (
        "١ تيموثاوس ٦:٢٢",
        "1 Timothy 6:22",
        "1-timothy",
        6,
        "المصدر بيفرد «النعمة معك. آمين» آية ٢٢، والترقيم المعياري بيضمّها لـ٢١. سبناها زي المصدر لأنها زيادة في آخر الإصحاح.",
        "The source gives “Grace be with thee. Amen.” its own verse 22; the standard numbering keeps it in 21. It is left as the source has it, an addition at the end of the chapter.",
    ),
    (
        "٣ يوحنا ١:١٥",
        "3 John 1:15",
        "3-john",
        1,
        "المصدر بيفرد السلام آية ١٥، والترقيم المعياري ١٤ آية. سبناها زي المصدر لأنها زيادة في آخر الإصحاح.",
        "The source gives the greeting its own verse 15; the standard numbering has 14 verses. It is left as the source has it, an addition at the end of the chapter.",
    ),
    (
        "نحميا ٧:٦٨",
        "Nehemiah 7:68",
        "nehemiah",
        7,
        "مش موجود في الطبعة دي، وموجود في طبعات تانية. ما اتضافش.",
        "Absent from this edition and present in others. It was not added.",
    ),
]


def _disputed_label(item, lang: str) -> str:
    """One reading as the page in that language writes it."""
    slug, first, last = item
    name_ar, name_en = disputed.BOOKS[slug]
    if lang == "ar":
        if first == last:
            return "%s %s" % (name_ar, digits(first, lang))
        if last == first + 1:
            return "%s، الإصحاحان %s و%s" % (name_ar, digits(first, lang), digits(last, lang))
        return "%s، الإصحاحات %s إلى %s" % (name_ar, digits(first, lang), digits(last, lang))
    if first == last:
        return "%s %d" % (name_en, first)
    # English reads left to right, so a hyphen cannot flip the range the way it
    # does inside an Arabic line.
    return "%s %d-%d" % (name_en, first, last)


def notes_page(lang: str, base: str, first=None, last=None) -> tuple[str, str]:
    """The notes page: the method, the days in dispute, the recorded corrections.

    ``first`` and ``last`` are the range the build covered; a day outside it is
    named but not linked, so the page never carries a link to a page that is not
    there.
    """
    arabic = lang == "ar"
    # الأرقام من البيانات نفسها — مش نسخة مكتوبة بإيد بتتقادم لما DISPUTED يتغير.
    disputed_days = len(disputed.DISPUTED)
    # السنة القبطية ١٧٤٣ اللي المقارنة اتعملت عليها: ١١ سبتمبر ٢٠٢٦ → ١١ سبتمبر ٢٠٢٧.
    compared_days = (_dt.date(2027, 9, 11) - _dt.date(2026, 9, 11)).days
    agreed_days = compared_days - disputed_days

    def day_link(day: _dt.date) -> str:
        if first is not None and last is not None and not (first <= day <= last):
            return ""
        return '<br/><a href="%s">%s</a>' % (
            path_for(day, lang),
            "افتح اليوم" if arabic else "Open the day",
        )

    if arabic:
        head = "ملاحظات"
        lede = (
            "كل قرار في بيانات الموقع مكتوب هنا: من أين تأتي القراءات، وإزاي بتتختار، "
            "والأيام اللي المصادر بتختلف عليها، والتصحيحات اللي عملناها في النص. "
            "الهدف إنك تقدر تقارن أي يوم بكتاب كنيستك وتعرف الموقع ماشي على إيه."
        )
        method_head = "إزاي بتُبنى قراءات اليوم"
        method = [
            (
                "الجداول",
                "جداول القراءات والأعياد والأصوام من مشروع katameros-api برخصة MIT. "
                "النسخة اللي الموقع بيتبني منها مثبّتة عندنا (كوميت 891171d، ٥ ديسمبر ٢٠٢٦)، "
                "وبتتقرأ وقت البناء بس، فمفيش أي طلب لسيرفر حد وقت الزيارة.",
            ),
            (
                "اختيار القراءة",
                "قراءات اليوم بتتختار بالترتيب ده: حالة خاصة (آحاد كيهك، برمون الغطاس)، "
                "وبعدها عيد له قراءات ثابتة (الميلاد، الشعانين، البصخة، العنصرة)، "
                "وبعدها جدول الصوم الكبير، وبعدها جدول الخمسين، وأخيرًا الجدول السنوي، "
                "وجدول الآحاد لو اليوم حد.",
            ),
            (
                "النص",
                "القراءات العربية بتتعرض من النص المشكول اللي وصل من المالك، ومصدره st-takla.org. "
                "الصفحات الإنجليزية بتعرض المراجع بس من غير نص.",
            ),
            (
                "الفحص",
                "البناء بيمشي على ٨٠ اختبار، وفحص بيتأكد من الروابط الخارجة واتجاه الصفحة "
                "ونسبة العمل للمؤلف، وأمر تحقق بيقارن الأيام بصفحاتها المنشورة.",
            ),
        ]
        days_head = "أيام المصادر بتختلف عليها"
        days_lede = (
            "قبل النشر قارنّا القراءات بمصادر مستقلة: %s يوم من %s اتفقوا في كل القراءات، "
            "و%s يوم فيهم خلاف. تلاتة منهم الخلاف في مجموعة القراءات كلها، والباقي فرق آية "
            "واحدة في أول القراءة أو آخرها. نصوص القراءات من بيانات katameros-api، "
            "وقواعد اختيار قراءة اليوم هي نفس قواعد التطبيق اللي البيانات جاية منه."
        ) % (digits(agreed_days, "ar"), digits(compared_days, "ar"), digits(disputed_days, "ar"))
        days_note = (
            "الورقة الكاملة بالـ%s يوم، النسختين جنب بعض، بتتراجع على القطمارس المطبوع، "
            "وهتتضاف هنا في جدول لوحده أول ما تخلص المراجعة. "
            "ولو يوم عندك مختلف مع كتاب كنيستك، ابعته وهنراجعه."
        ) % digits(disputed_days, "ar")
        corr_head = "تصحيحات في نص الكتاب المقدس"
        corr_lede = (
            "النص المنشور هو النسخة المشكولة اللي وصلت من المالك. اللي اتغيّر فيه أربع مواضع، "
            "كلها في الترقيم أو نقص في ملف المصدر، ومفيش أي تبديل في المفردات."
        )
        source_head = "ملاحظات على المصدر من غير تغيير"
        review_head = "أيام قيد التحقق على القطمارس المطبوع"
        review_lede = (
            "الأيام دي اختلفت فيها قراءات الموقع عن صفحة القطمارس في st-takla.org، في مقارنة "
            "اتعملت ٢٠ ديسمبر ٢٠٢٦ على السنة القبطية ١٧٤٣. الجدول بيقول عند مين القراءة الزيادة، "
            "ومش بيحكم مين الصح: الحكم بيتعمل على القطمارس المطبوع. المزامير مستبعدة من المقارنة "
            "لأن ترقيمها مختلف (سبعينية وعبرية)، ولأن st-takla كتير بتكتفي بمزمور الإنجيل."
        )
        review_labels = ("اليوم", "عندنا زيادة", "عندهم زيادة")
        review_note = (
            "%s يوم من %s. اللي يتحسم بعد المراجعة يتشال من الجدول ده، ويتحوّل لملاحظة على "
            "صفحة اليوم نفسه."
        ) % (digits(disputed_days, "ar"), digits(compared_days, "ar"))
        bright_head = "سبت النور: نطاق مختلف"
        bright_text = (
            "في ٢٣ برمودة ١٧٤٣ (١ مايو ٢٠٢٧) عندنا ست قراءات: ١ كورنثوس ١٥: ١-٢٢، "
            "١ بطرس ١: ١-٩، اعمال ٣: ١٢-٢١، مزمور ٣، مزمور ٨٢، وإنجيل متى ٢٨: ١-٢٠. "
            "وصفحة st-takla لنفس اليوم بتضم كمان قراءات خدمة سبت النور، وفيها سفر الرؤيا كامل "
            "إصحاح ورا إصحاح (١ إلى ٢٢) مع قراءات من العهد القديم. يعني الفرق في نطاق اللي "
            "الصفحتين بيعرضوه، والمراجعة على القطمارس المطبوع هي اللي تحدد لو الموقع محتاج "
            "يعرض خدمة اليوم كاملة."
        )
        report_head = "إزاي تبلّغ عن خطأ"
        report_lead = (
            "لو لقيت قراءة مختلفة عن كتاب كنيستك، أو رقم آية غلط، افتح مشكلة في ريبو المشروع: "
        )
        report_tail = (
            " واكتب اليوم والتاريخ والقراءة اللي عندك. تصحيحات النص الكتابي مسجّلة كاملة في "
            "corrections.md في نفس الريبو."
        )
        head_labels = ("اليوم", "الملاحظة")
        title = "ملاحظات: منهج التحرير، وأيام الخلاف، والتصحيحات | %s" % SITE_NAME[lang]
    else:
        head = "Notes"
        lede = (
            "Every decision behind the data on this site is written down here: where the "
            "readings come from, how a day's readings are chosen, the days the sources "
            "disagree on, and the corrections made to the text. The point is that you can "
            "compare any day with your church's Katameros and know what this site follows."
        )
        method_head = "How a day's readings are built"
        method = [
            (
                "The tables",
                "The reading, feast and fast tables come from the katameros-api project under "
                "the MIT licence. The copy this site is built from is pinned in the repository "
                "(commit 891171d, 5 December 2026) and read at build time only, so a visit "
                "makes no request to anyone's server.",
            ),
            (
                "Choosing the readings",
                "A day's readings are taken in this order: a special case (the Kiahk Sundays, "
                "the eve of Theophany); a feast with its own fixed readings (Nativity, Palm "
                "Sunday, Holy Week, Pentecost); the Great Lent table; the Pentecost table; and "
                "otherwise the annual table, or the Sunday table when the day is a Sunday.",
            ),
            (
                "The text",
                "The Arabic readings are shown from the diacritised edition supplied by the "
                "project owner, sourced from st-takla.org. The English pages list references "
                "only, with no text.",
            ),
            (
                "The checks",
                "The build runs 80 tests, a check on outgoing links, page direction and the "
                "author's attribution, and a verify command that compares days against their "
                "published pages.",
            ),
        ]
        days_head = "Days the sources disagree on"
        days_lede = (
            "Before publishing, the readings were compared with independent sources: %d of "
            "%d days agreed in every reading, and %d differed. Three of those differ in the "
            "whole set of readings; the rest differ by one verse at the start or the end of a "
            "reading. The reading texts come from the katameros-api data, and the rules that "
            "choose a day's readings are the ones the application behind that data uses."
        ) % (agreed_days, compared_days, disputed_days)
        days_note = (
            "The full sheet of the %d days, both versions side by side, is being checked "
            "against the printed Katameros and will be added here as its own table once that "
            "review is done. If a day here differs from your church's book, send it and it will "
            "be reviewed."
        ) % disputed_days
        corr_head = "Corrections to the Bible text"
        corr_lede = (
            "The published text is the diacritised edition supplied by the owner. Four places "
            "were changed, all of them numbering or a gap in the source file; no wording was "
            "altered."
        )
        source_head = "Source notes left unchanged"
        review_head = "Days under review against the printed Katameros"
        review_lede = (
            "On these days this site's readings differ from the Katameros page at st-takla.org, "
            "in a comparison made on 20 December 2026 over the Coptic year 1743. The table says "
            "which side carries the extra reading; it does not decide which side is right, which "
            "is settled against the printed Katameros. Psalms are left out of the comparison: the "
            "Septuagint and Hebrew numberings differ, and st-takla often lists only the psalm of "
            "the gospel."
        )
        review_labels = ("Day", "Extra here", "Extra there")
        review_note = (
            "71 of 365 days. A day that is settled drops out of this table and becomes a note on "
            "the day's own page."
        )
        bright_head = "Joyous Saturday: a different scope"
        bright_text = (
            "On 23 Baramouda 1743 (1 May 2027) this site carries six readings: 1 Corinthians "
            "15:1-22, 1 Peter 1:1-9, Acts 3:12-21, Psalm 3, Psalm 82 and Matthew 28:1-20. The "
            "st-takla page for the same day also carries the readings of the Joyous Saturday "
            "service itself, including the whole book of Revelation chapter by chapter (1 to 22) "
            "with readings from the Old Testament. The difference is in what each page covers, "
            "and the review against the printed Katameros is what decides whether this site needs "
            "to show the whole service of that day."
        )
        report_head = "Reporting an error"
        report_lead = (
            "If a reading differs from your church's book, or a verse number is wrong, open an "
            "issue in the project repository: "
        )
        report_tail = (
            " Include the day, the date and the reading you have. The Bible text corrections "
            "are recorded in full in corrections.md in the same repository."
        )
        head_labels = ("Day", "Note")
        title = "Notes: the method, the disputed days, the corrections | %s" % SITE_NAME[lang]

    body = ['<section class="page-head">']
    body.append('<p class="eyebrow">%s</p>' % esc(SITE_NAME[lang]))
    body.append("<h1>%s</h1>" % esc(head))
    body.append('<p class="lede">%s</p>' % esc(lede))
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(method_head))
    body.append('<dl class="rights-list">')
    for term, text in method:
        body.append("<dt>%s</dt><dd>%s</dd>" % (esc(term), esc(text)))
    body.append("</dl></section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(days_head))
    body.append("<p>%s</p>" % esc(days_lede))
    body.append('<table class="month"><thead><tr>')
    body.append("".join("<th>%s</th>" % esc(label) for label in head_labels))
    body.append("</tr></thead><tbody>")
    for item in NOTED_DAYS:
        year, month, day_of_month = item["coptic"]
        day = cal.to_gregorian(year, month, day_of_month)
        label, occasion, note = item[lang]
        cell = '<b>%s</b> <span class="source">%s</span><br/><span class="coptic">%s</span>' % (
            esc(label),
            esc(gregorian_label(day, lang)),
            esc(occasion),
        )
        body.append(
            "<tr><td>%s</td><td>%s%s</td></tr>" % (cell, esc(note), day_link(day))
        )
    body.append("</tbody></table>")
    body.append("<p>%s</p>" % esc(days_note))
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(corr_head))
    body.append("<p>%s</p>" % esc(corr_lede))
    body.append('<dl class="rights-list">')
    for name_ar, name_en, book, chapter, what_ar, what_en, why_ar, why_en in BIBLE_CORRECTIONS:
        name = name_ar if arabic else name_en
        body.append(
            '<dt><a href="/bible/%s/%d">%s</a></dt><dd>%s %s</dd>'
            % (
                book,
                chapter,
                esc(name),
                esc(what_ar if arabic else what_en),
                esc(why_ar if arabic else why_en),
            )
        )
    body.append("</dl>")
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(source_head))
    body.append('<dl class="rights-list">')
    for name_ar, name_en, book, chapter, note_ar, note_en in SOURCE_NOTES:
        name = name_ar if arabic else name_en
        body.append(
            '<dt><a href="/bible/%s/%d">%s</a></dt><dd>%s</dd>'
            % (book, chapter, esc(name), esc(note_ar if arabic else note_en))
        )
    body.append("</dl>")
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(review_head))
    body.append("<p>%s</p>" % esc(review_lede))
    body.append('<table class="month"><thead><tr>')
    body.append("".join("<th>%s</th>" % esc(label) for label in review_labels))
    body.append("</tr></thead><tbody>")
    for item in disputed.DISPUTED:
        day = _dt.date.fromisoformat(item["day"])
        month, day_of_month = item["coptic"]
        label = "%s %s" % (digits(day_of_month, lang), cal.month_name(month, lang))
        cell = '<b>%s</b><br/><span class="source">%s</span>%s' % (
            esc(label),
            esc(gregorian_label(day, lang)),
            day_link(day),
        )
        separator = "، " if arabic else ", "
        body.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                cell,
                esc(separator.join(_disputed_label(entry, lang) for entry in item["ours"]) or "—"),
                esc(separator.join(_disputed_label(entry, lang) for entry in item["theirs"]) or "—"),
            )
        )
    body.append("</tbody></table>")
    body.append("<p>%s</p>" % esc(review_note))
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(bright_head))
    body.append("<p>%s</p>" % esc(bright_text))
    body.append("</section>")

    body.append('<section class="about"><h2>%s</h2>' % esc(report_head))
    body.append(
        '<p>%s<a href="https://github.com/BishoElkomos/katameros/issues" rel="noopener">GitHub</a>%s</p>'
        % (esc(report_lead), esc(report_tail))
    )
    body.append("</section>")

    path = "/notes" if arabic else "/en/notes"
    return path, shell(lang, path, title, lede[:150], "".join(body), base)


def _shift_coptic_day(year: int, month: int, day: int, delta: int) -> tuple:
    """The Coptic day ``delta`` days away, across month and year edges."""
    month_length = cal.coptic_month_length(year, month)
    day += delta
    if day < 1:
        month -= 1
        if month < 1:
            year, month = year - 1, 13
        day = cal.coptic_month_length(year, month)
    elif day > month_length:
        month += 1
        if month > 13:
            year, month = year + 1, 1
        day = 1
    return year, month, day


def synaxarion_index_page(snapshot, lang: str, base: str, today=None) -> tuple[str, str]:
    """Today's Synaxarium in full, then every day of the Coptic year."""
    from . import synaxarion as syn

    table = snapshot.synaxarium.get(syn.LANG_KEY[lang], {})
    days_by_month: dict = {}
    for key in table:
        month_text, _, day_text = key.partition(".")
        try:
            days_by_month.setdefault(int(month_text), []).append(int(day_text))
        except ValueError:
            continue

    body = ['<section class="page-head">']
    body.append(
        '<p class="eyebrow">%s</p>' % ("القطمارس" if lang == "ar" else "Katameros")
    )
    body.append("<h1>%s</h1>" % ("السنكسار" if lang == "ar" else "The Synaxarium"))
    body.append(
        '<p class="lede">%s</p>'
        % (
            "سير القديسين والشهداء لكل يوم من أيام السنة القبطية."
            if lang == "ar"
            else "The lives of the saints and martyrs for every day of the Coptic year."
        )
    )
    body.append("</section>")

    if today is not None:
        year, month, day = cal.to_coptic(today)
        prev_year, prev_month, prev_day = _shift_coptic_day(year, month, day, -1)
        next_year, next_month, next_day = _shift_coptic_day(year, month, day, 1)
        body.append('<section class="synax-today">')
        body.append(
            '<p class="eyebrow">%s</p>' % ("سنكسار اليوم" if lang == "ar" else "Today's Synaxarium")
        )
        body.append(
            "<h2>%s</h2>" % esc(syn.day_title(month, day, lang))
        )
        body.append(
            '<p class="coptic">%s <span class="sep">—</span> %s</p>'
            % (esc(coptic_label(today, lang)), esc(gregorian_label(today, lang)))
        )
        items = syn.entries(snapshot, month, day, lang)
        if items:
            for item in items:
                body.append('<section class="synaxarion-entry">')
                if item.get("title"):
                    body.append("<h3>%s</h3>" % esc(item["title"]))
                body.append(item["html"])
                body.append(
                    '<p class="entry-source">%s</p>' % esc(syn.entry_source(item, lang))
                )
                body.append("</section>")
        else:
            body.append(
                '<p class="note">%s</p>'
                % esc("ناقص: مفيش سيرة مسجّلة لهذا اليوم في المصدر." if lang == "ar" else "Missing: no life recorded for this day in the source.")
            )
        nav = [
            '<a rel="prev" href="/synaxarion/%d/%d">→ %s</a>'
            % (
                prev_month,
                prev_day,
                "سنكسار أمس" if lang == "ar" else "Yesterday",
            ),
            '<a rel="next" href="/synaxarion/%d/%d">%s ←</a>'
            % (next_month, next_day, "سنكسار غدًا" if lang == "ar" else "Tomorrow"),
        ]
        body.append('<nav class="day-nav">%s</nav>' % "".join(nav))
        body.append("</section>")

    body.append(
        '<section class="synax-archive"><h2>%s</h2>'
        % ("أرشيف أيام السنة" if lang == "ar" else "Every day of the year")
    )
    for month in sorted(days_by_month):
        body.append('<section class="month-block">')
        body.append("<h2>%s</h2>" % esc(cal.month_name(month, lang)))
        body.append('<ul class="day-links">')
        for day in sorted(set(days_by_month[month])):
            href = (
                "/synaxarion/%d/%d" % (month, day)
                if lang == "ar"
                else "/en/synaxarion/%d/%d" % (month, day)
            )
            body.append(
                '<li><a href="%s">%s</a></li>'
                % (href, esc(digits("%d %s" % (day, cal.month_name(month, lang)), lang)))
            )
        body.append("</ul>")
        body.append("</section>")
    body.append("</section>")
    body.append('<p class="source">%s</p>' % syn.ATTRIBUTION[lang])

    path = "/synaxarion" if lang == "ar" else "/en/synaxarion"
    title = "السنكسار | القطمارس" if lang == "ar" else "The Synaxarium | Katameros"
    description = (
        "سنكسار الكنيسة القبطية لكل يوم من أيام السنة، بالنص الكامل."
        if lang == "ar"
        else "The Coptic Synaxarium for every day of the year, in full."
    )
    return path, shell(lang, path, title, description, "".join(body), base)


def synaxarion_page(snapshot, month: int, day: int, lang: str, base: str) -> tuple[str, str]:
    """One Coptic day's Synaxarium, in full."""
    from . import synaxarion as syn

    items = syn.entries(snapshot, month, day, lang)
    path = (
        "/synaxarion/%d/%d" % (month, day)
        if lang == "ar"
        else "/en/synaxarion/%d/%d" % (month, day)
    )
    index_path = "/synaxarion" if lang == "ar" else "/en/synaxarion"

    body = ['<article class="synaxarion">']
    body.append('<section class="page-head">')
    body.append(
        '<p class="eyebrow"><a href="%s">%s</a></p>'
        % (index_path, "السنكسار" if lang == "ar" else "The Synaxarium")
    )
    body.append("<h1>%s</h1>" % esc(syn.day_title(month, day, lang)))
    body.append("</section>")
    for item in items:
        body.append('<section class="synaxarion-entry">')
        if item.get("title"):
            body.append("<h2>%s</h2>" % esc(item["title"]))
        body.append(item["html"])
        body.append('<p class="entry-source">%s</p>' % esc(syn.entry_source(item, lang)))
        body.append("</section>")
    body.append('<p class="source">%s</p>' % syn.ATTRIBUTION[lang])
    body.append("</article>")

    title = "%s | %s" % (syn.day_title(month, day, lang), SITE_NAME[lang])
    description = (items[0]["text"][:155] + "…") if items else syn.day_title(month, day, lang)
    return path, shell(
        lang, path, title, description, "".join(body), base, sources=[SYN_SOURCE_URL]
    )


def occasions_page(index: dict, lang: str, base: str) -> tuple[str, str]:
    body = ['<section class="page-head">']
    body.append("<h1>%s</h1>" % ("الأعياد والأصوام" if lang == "ar" else "Feasts &amp; fasts"))
    body.append(
        "<p>%s</p>"
        % (
            "كل يوم له اسم مناسبة في القطمارس: عيد أو صوم أو تذكار. هذه قائمة الأيام التي تحمل عنوانًا."
            if lang == "ar"
            else "Every titled day of the Coptic year: a feast, a fast or a commemoration."
        )
    )
    body.append("</section>")
    by_month: dict = {}
    for day in sorted(index):
        info = index[day]
        if not info["title"]:
            continue
        by_month.setdefault((info["coptic_year"], info["coptic_month"]), []).append((day, info))
    for (year, month), entries in sorted(by_month.items()):
        body.append('<section class="occ-month">')
        body.append("<h2>%s %d</h2>" % (esc(cal.month_name(month, lang)), year))
        body.append('<ul class="occ">')
        for day, info in entries:
            body.append(
                '<li><a href="%s"><b>%s</b> %s <span>%s</span></a></li>'
                % (
                    path_for(day, lang),
                    esc("%s %s" % (digits(info["coptic_day"], lang), cal.month_name(month, lang))),
                    esc(info["title"]),
                    esc(gregorian_label(day, lang)),
                )
            )
        body.append("</ul></section>")
    path = "/occasions" if lang == "ar" else "/en/occasions"
    title = "الأعياد والأصوام | القطمارس" if lang == "ar" else "Feasts & fasts | Katameros"
    description = (
        "قائمة أيام السنة القبطية التي تحمل اسم مناسبة، بتواريخها الميلادية."
        if lang == "ar"
        else "Every titled day of the Coptic year with its Gregorian date."
    )
    return path, shell(lang, path, title, description, "".join(body), base)


def search_page(lang: str, base: str) -> tuple[str, str]:
    body = ['<section class="page-head">']
    body.append("<h1>%s</h1>" % ("ابحث في القطمارس" if lang == "ar" else "Search Katameros"))
    body.append(
        "<p>%s</p>"
        % (
            "اكتب تاريخًا مثل 2026-12-13، أو اسم مناسبة، أو اسم سفر. البحث يعمل داخل الصفحة من فهرس الأيام."
            if lang == "ar"
            else "Type a date like 2026-12-13, an occasion, or a book name. Search runs inside the page from the day index."
        )
    )
    body.append("</section>")
    body.append(
        '<section class="search"><label for="q">%s</label>'
        '<input id="q" type="search" autocomplete="off" placeholder="%s"/>'
        '<ol id="results"></ol></section>'
        % (
            "بحث" if lang == "ar" else "Search",
            "2026-12-13 أو كيهك أو عيد الميلاد" if lang == "ar" else "2026-12-13, Kiahk, Christmas",
        )
    )
    if lang == "ar":
        body.append('<section class="whatsnew"><h2>%s</h2><ul class="cards">' % "أو ابدأ من هنا")
        for href, name, note in (
            ("/calendar/%d" % cal.to_coptic(_dt.date.today())[0], "التقويم القبطي", "شهور السنة وأيامها"),
            ("/occasions", "الأعياد والأصوام", "كل يوم له اسم مناسبة"),
            ("/synaxarion", "السنكسار", "سنكسار اليوم بالنص الكامل"),
            ("/agpeya", "الأجبية", "صلوات السواعي الثماني"),
        ):
            body.append(
                '<li><a href="%s"><b>%s</b><span>%s</span></a></li>' % (href, esc(name), esc(note))
            )
        body.append("</ul></section>")
        body.append(
            '<section class="whatsnew"><h2>%s</h2><p class="note">%s</p></section>'
            % (
                "أمثلة تكتبها",
                "«عيد الميلاد» · «كيهك» · «صوم يونان» · «2026-12-13» · «مزامير» — اكتب جزءًا من الاسم والنتيجة تظهر تحتها.",
            )
        )
    body.append('<script src="/assets/site.js" defer></script>')
    path = "/search" if lang == "ar" else "/en/search"
    title = "بحث | القطمارس" if lang == "ar" else "Search | Katameros"
    description = (
        "ابحث في أيام القطمارس بالتاريخ أو المناسبة."
        if lang == "ar"
        else "Search the Katameros days by date or occasion."
    )
    return path, shell(lang, path, title, description, "".join(body), base)



def rites_index_page(lang: str, base: str) -> tuple[str, str]:
    """The rite books library: five printed books, their feasts and their order."""
    body = ['<section class="page-head">']
    body.append("<h1>مكتبة الطقوس</h1>")
    body.append(
        '<p class="lede">%s</p>'
        % esc("خمس كتب طقس مطبوعة: كل كتاب والأعياد اللي يخدمها، وترتيب أقسامه بأرقام صفحاته.")
    )
    body.append("</section>")
    body.append(
        '<div class="h-intro">'
        "<h2>عن المكتبة</h2>"
        "<p>كل كتاب طقس مطبوع بيخدم عيد أو مجموعة أعياد. هنا تلاقي الكتاب، والأعياد اللي "
        "بيخدمها، وعدد صفحاته، وترتيب أقسامه بالصفحات — عشان تعرف تفتح على الجزء اللي "
        "محتاجه في الخدمة من غير ما تقلّب الكتاب كله.</p>"
        "<h2>فيمَ يفيد</h2>"
        "<p>تدوس على اسم الكتاب تشوف ترتيب خدمته كامل، وتدوس على اسم العيد في التقويم "
        "تلاقي كتاب طقسه لو موجود.</p>"
        "<p><strong>تنبيه:</strong> المكتبة بيانات بس — أسماء أقسام وترتيب وصفحات، "
        "ومفيش أي نص من نصوص الكتب.</p>"
        "</div>"
    )
    for item in rit.books():
        body.append('<section class="rite-book">')
        body.append(
            '<h2><a href="/rites/%s">%s</a></h2>' % (esc(item["id"]), esc(item["title"]))
        )
        body.append('<p class="rite-meta">%s</p>' % esc("الأعياد: " + "، ".join(item["feasts"])))
        body.append(
            '<p class="rite-meta">%s</p>'
            % esc(
                "الصفحات: %s · الأقسام: %s"
                % (
                    digits(str(item["pages"]), lang),
                    digits(str(item["section_count"]), lang),
                )
            )
        )
        body.append('<ol class="rite-sections">')
        for section in item["sections"]:
            body.append(
                "<li>%s <b>%s</b></li>"
                % (esc(section["title"]), esc("ص " + digits(str(section["page"]), lang)))
            )
        body.append("</ol>")
        body.append("</section>")
    body.append('<p class="note">%s</p>' % esc(rit.notice()))
    path = "/rites"
    title = "مكتبة الطقوس | القطمارس"
    description = "خمس كتب طقس مطبوعة: الأعياد اللي يخدمها كل كتاب، وعدد صفحاته، وترتيب أقسامه بأرقام الصفحات."
    return path, shell(lang, path, title, description, "".join(body), base)


def rite_book_page(slug: str, lang: str, base: str) -> tuple[str, str]:
    """One rite book: what it serves and the order of its service."""
    item = rit.book(slug)
    if item is None:
        raise KeyError(slug)
    body = ['<section class="page-head">']
    body.append('<p class="eyebrow"><a href="/rites">%s</a></p>' % esc("مكتبة الطقوس"))
    body.append("<h1>%s</h1>" % esc(item["title"]))
    body.append(
        '<p class="lede">%s</p>'
        % esc(
            "الصفحات: %s · الأقسام: %s"
            % (digits(str(item["pages"]), lang), digits(str(item["section_count"]), lang))
        )
    )
    body.append("</section>")
    body.append("<h2>%s</h2>" % esc("الأعياد اللي يخدمها"))
    body.append(
        '<ul class="rite-feasts">%s</ul>'
        % "".join("<li>%s</li>" % esc(feast) for feast in item["feasts"])
    )
    body.append("<h2>%s</h2>" % esc("ترتيب الخدمة"))
    body.append('<table class="month"><thead><tr>')
    body.append("<th>%s</th><th>%s</th></tr></thead><tbody>" % (esc("القسم"), esc("الصفحة")))
    for section in item["sections"]:
        body.append(
            "<tr><td>%s</td><td>%s</td></tr>"
            % (esc(section["title"]), esc(digits(str(section["page"]), lang)))
        )
    body.append("</tbody></table>")

    feast_entries = rit.book_readings(item["id"])
    if feast_entries:
        body.append(
            "<h2>%s</h2>" % esc("قراءات الأعياد من القطمارس")
        )
        body.append(
            '<p class="note">%s</p>'
            % esc(
                "قراءات القطمارس لكل عيد بيخدمه الكتاب، مع لينك اليوم. "
                "الجدول ده بيانات القطمارس مربوطة بالكتاب — مش نص من الكتاب."
            )
        )
        body.append('<table class="month"><thead><tr>')
        body.append(
            "<th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>"
            % (esc("العيد"), esc("التاريخ القبطي"), esc("القراءات"), esc("القطمارس"))
        )
        for entry in feast_entries:
            refs = "<br/>".join(
                '<span class="rd"><b>%s</b> %s <span dir="ltr">%s</span></span>'
                % (
                    esc(reading_label(reading["type"], lang)),
                    esc(reading["book"]),
                    esc(digits(reading["ref"], lang)),
                )
                for reading in entry["readings"]
            )
            body.append(
                '<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="/%s">%s</a></td></tr>'
                % (
                    esc(entry["feast"]),
                    esc(
                        digits(
                            "%d %s" % (entry["coptic_day"], cal.month_name(entry["coptic_month"], lang)),
                            lang,
                        )
                    ),
                    refs or esc("—"),
                    esc(entry["gregorian"]),
                    esc("اليوم"),
                )
            )
        body.append("</tbody></table>")

    body.append('<p class="note">%s</p>' % esc(rit.notice()))
    body.append('<p class="note">%s</p>' % esc("المصدر: " + item["toc"] + "."))
    if item.get("note"):
        body.append('<p class="note">%s</p>' % esc(item["note"]))
    path = "/rites/%s" % item["id"]
    title = "%s | القطمارس" % item["title"]
    description = "ترتيب خدمة %s بأرقام الصفحات، والأعياد اللي يخدمها." % item["title"]
    return path, shell(lang, path, title, description, "".join(body), base)


BIBLE_SOURCE_URL = "https://st-takla.org/Bibles/Download-Arabic-Bible-Doc.html"
SYN_SOURCE_URL = "https://github.com/pierresaid/katameros-api"

#: The rights page prints these tokens as links; the rest of each cell is escaped.
_RIGHTS_LINKS = {
    "[[st-takla]]": (
        '<a href="https://st-takla.org/Bibles/Download-Arabic-Bible-Doc.html" '
        'rel="nofollow noopener" target="_blank">st-takla.org</a>'
    ),
    "[[katameros-api]]": (
        '<a href="https://github.com/pierresaid/katameros-api" rel="nofollow noopener" '
        'target="_blank">katameros-api</a>'
    ),
}


def bible_attribution(lang: str) -> str:
    """The line that names where the diacritised text comes from.

    The Arabic text is the edition the project owner supplied, taken from
    st-takla.org. It is not our text, so every page that shows it says where it
    came from and links back to the source.
    """
    if lang != "ar":
        return ""
    return (
        '<p class="note">%s <a href="%s" rel="nofollow noopener" target="_blank">%s</a> %s</p>'
        % (
            esc("النص العربي المشكول من طبعة موقع st-takla.org — منشور كما وصل من صاحب المشروع، والنص مش من عندنا."),
            BIBLE_SOURCE_URL,
            esc("st-takla.org"),
            esc("(المصدر)"),
        )
    )


# --------------------------------------------------------------------------- #
# site-wide files
# --------------------------------------------------------------------------- #
def marathon_page(lang: str, base: str) -> tuple:
    """The reading marathon page, built by its own module."""
    from . import marathon

    return marathon.page(lang, base)


def sitemap_xml(pairs, base: str) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for ar_path, en_path in sorted(set(pairs)):
        lines.append(
            "<url><loc>%s%s</loc>"
            '<xhtml:link rel="alternate" hreflang="ar" href="%s%s"/>'
            '<xhtml:link rel="alternate" hreflang="en" href="%s%s"/>'
            "</url>" % (base, ar_path, base, ar_path, base, en_path)
        )
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def search_index_json(index: dict, lang: str, synaxarion_rows=None) -> str:
    """The search index: every day, plus the Synaxarium entries if given."""
    rows = list(synaxarion_rows or [])
    for day in sorted(index):
        info = index[day]
        rows.append(
            {
                "d": day.isoformat(),
                "c": "%d %s %d"
                % (info["coptic_day"], cal.month_name(info["coptic_month"], lang), info["coptic_year"]),
                "t": info["title"] or "",
                "r": info.get("books", ""),
            }
        )
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
