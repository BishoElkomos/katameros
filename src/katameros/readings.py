# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Turn a reading reference into text, using the pinned data snapshot.

A "reference" is the compact notation the lectionary tables use, e.g.
``"19.42:2,5"`` (Psalms 42:2,5) or ``"5.8:19-9:24"`` (Deuteronomy 8:19 to
9:24).  This module resolves those against the snapshot exactly the way the
upstream katameros-api does, including its quirks:

* a ref spanning chapters is split into one passage per chapter, because the
  first chapter runs to its end;
* a Bible that numbers Psalms differently gets its per-chapter offset applied
  on read and removed again on display, so the printed ref always matches the
  lectionary, not the edition;
* the introductions of the Pauline and Catholic epistles carry placeholder
  brackets (``[الأولى][الثانية][الثالثة]``) that are resolved from the book.

Keeping those quirks is the point: the output has to agree with what the church
already reads on the live site.
"""

from __future__ import annotations

import gzip
import json
import re

from . import bible

# --- enum values, mirroring the upstream database -------------------------- #
PSALM, GOSPEL, PAULINE, CATHOLIC, ACTS, SYNAXARIUM, PROPHECY, GOSPEL_LENT = 1, 2, 3, 4, 5, 6, 7, 8

VESPERS, MATINS, LITURGY = 1, 2, 3
FIRST_HOUR, THIRD_HOUR, SIXTH_HOUR, NINTH_HOUR, ELEVENTH_HOUR = 4, 5, 6, 7, 8
EVE_FIRST_HOUR, EVE_THIRD_HOUR, EVE_SIXTH_HOUR, EVE_NINTH_HOUR, EVE_ELEVENTH_HOUR = 9, 10, 11, 12, 13
TWELFTH_HOUR = 14

SUB_PSALM_GOSPEL, SUB_PROPHECY, SUB_PAULINE, SUB_CATHOLIC, SUB_ACTS, SUB_PSALM, SUB_GOSPEL = 1, 2, 3, 4, 5, 6, 7
SUB_SYNAXARIUM = 10

META_TITLE, META_INTRODUCTION, META_CONCLUSION = 1, 2, 3

MODE_COMPLETE, MODE_SIMPLE = 1, 2

#: Books whose epistle introduction names the letter in the singular.
_SINGULAR_EPISTLES = {56, 57, 59, 55}  # Titus, Philemon, James, 2 Timothy
#: Book id -> which bracket slot holds the ordinal (1st, 2nd or 3rd letter).
_ORDINAL_SLOT = {
    46: 0, 47: 1, 48: 0, 49: 0, 50: 0, 51: 0, 52: 0, 53: 1, 54: 0, 55: 1,
    56: 0, 57: 0, 58: 0, 59: 0, 60: 0, 61: 1, 62: 0, 63: 1, 64: 2, 65: 0,
}

_BRACKET = re.compile(r"\[([^\]]*)\]")


#: language code -> upstream language id
LANG_ID = {"ar": "3", "en": "2"}


class Snapshot:
    """Read-only view over the extracted data file."""

    def __init__(self, path: str, bible_text: bool = True):
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            self.data = json.load(handle)
        #: The owner's Arabic Bible, which supplies the verse text the Arabic
        #: pages show.  ``None`` keeps the upstream text (used by tests that
        #: check the upstream data itself).
        self.bible = bible.load() if bible_text else None
        #: Chapters where this edition and the upstream one number verses
        #: differently, filled while reading.  The build prints them.
        self.bible_notes: list = []
        self.meta = self.data["meta"]
        self.bibles = self.data["bibles"]
        self.books = self.data["books"]
        self.lectionary = self.data["lectionary"]
        self.verses = self.data["verses"]
        self.synaxarium = self.data["synaxarium"]
        self._offsets = {
            (scheme, book, chapter): offset
            for scheme, book, chapter, offset in self.data["versification"]
        }

    # -- lookups ----------------------------------------------------------- #
    def bible_for(self, lang: str) -> str:
        for bible_id, info in self.bibles.items():
            if info["language"] == (3 if lang == "ar" else 2):
                return bible_id
        raise KeyError("no bible for language %s" % lang)

    def book_name(self, book_id: int, lang: str) -> str:
        table = self.books["translations"].get(LANG_ID[lang], {})
        return table.get(str(book_id)) or self.books["names"].get(str(book_id), "")

    def verses_for(self, bible_id: str, book_id: int, chapter: int):
        upstream = self.verses[bible_id].get("%d.%d" % (book_id, chapter), [])
        entry = None
        if self.bible is not None and self.bibles.get(bible_id, {}).get("language") == 3:
            entry = self.bible["by_upstream"].get(book_id)
        if entry is None or not 1 <= chapter <= len(entry["chapters"]):
            return upstream
        raw = entry["chapters"][chapter - 1]
        if not raw:
            return upstream
        if upstream and len(upstream) != len(raw):
            self.bible_notes.append((entry["name_ar"], chapter, len(raw), len(upstream)))
        # A verse the source leaves empty keeps its number but shows nothing.
        return [[number, text] for number, text in raw if text]

    def last_verse_number(self, bible_id: str, book_id: int, chapter: int) -> int:
        verses = self.verses_for(bible_id, book_id, chapter)
        return verses[-1][0] if verses else 0

    def offset(self, bible_id: str, book_id: int, chapter: int) -> int:
        scheme = self.bibles[bible_id]["scheme"]
        if not scheme:
            return 0
        return self._offsets.get((scheme, book_id, chapter), 0)

    def meta_text(self, lang: str, table: str, first: int, second: int) -> str | None:
        return self.data["metadata"][LANG_ID[lang]][table].get(str(first), {}).get(str(second))

    def section_title(self, lang: str, section_type: int) -> str:
        return self.meta_text(lang, "sections", section_type, META_TITLE) or ""

    def subsection_title(self, lang: str, subsection_type: int) -> str:
        return self.meta_text(lang, "subsections", subsection_type, META_TITLE) or ""

    def subsection_intro(self, lang: str, subsection_type: int) -> str | None:
        return self.meta_text(lang, "subsections", subsection_type, META_INTRODUCTION)

    def reading_meta(self, lang: str, reading_type: int, meta: int) -> str | None:
        return self.meta_text(lang, "readings", reading_type, meta)

    def feast_name(self, lang: str, feast_id: int) -> str:
        return self.data["metadata"][LANG_ID[lang]]["feasts"].get(str(feast_id), "")

    def fast_name(self, lang: str, fast_id: int) -> str:
        return self.data["metadata"][LANG_ID[lang]]["fasts"].get(str(fast_id), "")

    def sentence(self, lang: str, sentence_id: int) -> str:
        return self.data["metadata"][LANG_ID[lang]]["sentences"].get(str(sentence_id), "")

    def synaxarium_entries(self, lang: str, month: int, day: int) -> list:
        return self.synaxarium.get(LANG_ID[lang], {}).get("%d.%d" % (month, day), [])


def get_refs(refs_str: str) -> list[str]:
    """Split a reading reference into one passage reference per chapter."""
    out: list[str] = []
    for part in re.split(r"\*@\+|@", refs_str):
        part = part.strip()
        if not part:
            continue
        if part.count(":") > 1:
            pieces = re.split(r"[-:]", part)
            book = pieces[0].split(".")[0]
            chapter_1 = pieces[0].split(".")[1]
            verse_1 = pieces[1]
            chapter_2 = pieces[2]
            verse_2 = "1"
            verse_end = pieces[3]
            if len(pieces) > 4:
                verse_2 = pieces[3]
                verse_end = pieces[4]
            out.append("%s.%s:%s-end" % (book, chapter_1, verse_1))
            current = int(chapter_1)
            target = int(chapter_2)
            while target > current + 1:
                current += 1
                out.append("%s.%d:1-end" % (book, current))
            out.append("%s.%s:%s-%s" % (book, chapter_2, verse_2, verse_end))
        else:
            out.append(part)
    return out


class ReadingBuilder:
    """Builds the readings for one day in one language."""

    def __init__(self, snapshot: Snapshot, lang: str):
        self.snap = snapshot
        self.lang = lang
        self.bible = snapshot.bible_for(lang)

    # -- passages ---------------------------------------------------------- #
    def make_passage(self, passage_ref: str) -> dict:
        book_id_str, chapter_str, verses_ref = passage_ref.split(".", 1)[0], None, None
        parts = re.split(r"[.:]", passage_ref)
        book_id = int(parts[0])
        chapter = int(parts[1])
        verses_ref = parts[2]

        offset = self.snap.offset(self.bible, book_id, chapter)
        all_verses = self.snap.verses_for(self.bible, book_id, chapter)

        selected: list[list] = []
        comma_order = None
        if "-" in verses_ref:
            low, high = verses_ref.split("-", 1)
            start = int(low) + offset
            if high == "end":
                selected = [v for v in all_verses if v[0] >= start]
            else:
                end = int(high) + offset
                selected = [v for v in all_verses if start <= v[0] <= end]
        elif "," in verses_ref:
            comma_order = [int(x) for x in verses_ref.split(",")]
            wanted = {n + offset for n in comma_order}
            selected = [v for v in all_verses if v[0] in wanted]
        else:
            number = int(verses_ref) + offset
            selected = [v for v in all_verses if v[0] == number]

        if offset:
            selected = [[number - offset, text] for number, text in selected]

        if comma_order is not None:
            order = {n: i for i, n in enumerate(comma_order)}
            selected = sorted(selected, key=lambda v: order.get(v[0], 1 << 30))

        display_ref = verses_ref
        if "end" in verses_ref and selected:
            display_ref = verses_ref.replace("end", str(selected[-1][0]))

        return {
            "book": book_id,
            "book_name": self.snap.book_name(book_id, self.lang),
            "chapter": chapter,
            "ref": "%d:%s" % (chapter, display_ref),
            "verses": selected,
        }

    # -- readings ---------------------------------------------------------- #
    def make_reading(self, refs_str: str, reading_type: int, mode: int = MODE_COMPLETE) -> dict:
        passages = [self.make_passage(ref) for ref in get_refs(refs_str)]
        reading = {
            "type": reading_type,
            "source_ref": refs_str,
            "passages": passages,
            "introduction": None,
            "conclusion": None,
            "title": None,
            "html": None,
        }
        if mode == MODE_COMPLETE:
            reading["introduction"] = self.snap.reading_meta(self.lang, reading_type, META_INTRODUCTION)
            reading["conclusion"] = self.snap.reading_meta(self.lang, reading_type, META_CONCLUSION)
        return reading

    def _letters(self, text: str) -> str:
        return "".join(ch for ch in text if ch.isalpha())

    def _ordinalise(self, introduction: str, book_id: int, last_index: int = -1) -> str:
        """Resolve the ``[الأولى][الثانية][الثالثة]`` slot to the right ordinal."""
        if not introduction:
            return ""
        first = introduction.find("[")
        last = last_index if last_index != -1 else introduction.rfind("]")
        if first == -1 or last == -1:
            return introduction
        matches = _BRACKET.findall(introduction)
        slot = _ORDINAL_SLOT.get(book_id)
        ordinal = ""
        if slot is not None and len(matches) > slot:
            ordinal = matches[slot]
        return introduction[:first] + ordinal + introduction[last + 1:]

    def make_pauline(self, ref: str) -> dict:
        reading = self.make_reading(ref, PAULINE)
        passage = reading["passages"][0]
        recipient = self._letters(passage["book_name"])
        if reading["introduction"]:
            intro = reading["introduction"].replace("$", recipient)
            intro = self._ordinalise(intro, passage["book"], intro.find("] "))
            first = intro.find("[")
            last = intro.rfind("]")
            if first != -1 and last != -1:
                matches = _BRACKET.findall(intro)
                singular = matches[0] if matches else ""
                plural = matches[1] if len(matches) > 1 else singular
                noun = singular if passage["book"] in _SINGULAR_EPISTLES else plural
                intro = intro[:first] + noun + intro[last + 1:]
            reading["introduction"] = intro
        return reading

    def make_catholic(self, ref: str) -> dict:
        reading = self.make_reading(ref, CATHOLIC)
        passage = reading["passages"][0]
        if reading["introduction"]:
            intro = reading["introduction"].replace("$", self._letters(passage["book_name"]))
            reading["introduction"] = self._ordinalise(intro, passage["book"])
        return reading

    def make_acts(self, ref: str) -> dict:
        return self.make_reading(ref, ACTS)

    def make_psalm_and_gospel(self, psalm_ref, gospel_ref, joyous: bool = True) -> dict:
        subsection = {
            "type": SUB_PSALM_GOSPEL,
            "title": self.snap.subsection_title(self.lang, SUB_PSALM_GOSPEL),
            "introduction": None,
            "readings": [],
        }
        if joyous:
            subsection["introduction"] = self.snap.subsection_intro(self.lang, SUB_PSALM_GOSPEL)

        if psalm_ref:
            subsection["readings"].append(self.make_reading(psalm_ref, PSALM))

        gospel = self.make_reading(gospel_ref, GOSPEL if joyous else GOSPEL_LENT)
        evangelist = self._letters(gospel["passages"][0]["book_name"])
        if not psalm_ref:
            gospel["introduction"] = None
        elif gospel["introduction"] and "$" in gospel["introduction"]:
            gospel["introduction"] = gospel["introduction"].replace("$", evangelist)
        subsection["readings"].append(gospel)

        if joyous and subsection["introduction"] and "$" in subsection["introduction"]:
            subsection["introduction"] = subsection["introduction"].replace("$", evangelist)
        return subsection

    def make_psalms_and_gospels(self, psalm_refs, gospel_refs) -> dict:
        subsection = {
            "type": SUB_PSALM_GOSPEL,
            "title": self.snap.subsection_title(self.lang, SUB_PSALM_GOSPEL),
            "introduction": None,
            "readings": [],
        }
        for ref in psalm_refs:
            subsection["readings"].append(self.make_reading(ref, PSALM, MODE_SIMPLE))
        for ref in gospel_refs:
            subsection["readings"].append(self.make_reading(ref, GOSPEL, MODE_SIMPLE))
        return subsection

    def make_old_testament(self, refs) -> dict:
        """Prophecy sub-section, merging consecutive chapters of the same book."""
        if isinstance(refs, str):
            refs = [refs]
        subsection = {
            "type": SUB_PROPHECY,
            "title": self.snap.subsection_title(self.lang, SUB_PROPHECY),
            "introduction": None,
            "readings": [],
        }
        conclusion = self.snap.reading_meta(self.lang, PROPHECY, META_CONCLUSION)
        for ref in refs:
            for single in get_refs(ref):
                reading = self.make_reading(single, PROPHECY)
                reading["conclusion"] = conclusion
                previous = subsection["readings"][-1] if subsection["readings"] else None
                merged = False
                if previous:
                    prev_passage = previous["passages"][0]
                    passage = reading["passages"][0]
                    last_number = self.snap.last_verse_number(
                        self.bible, prev_passage["book"], prev_passage["chapter"]
                    )
                    if (
                        prev_passage["book"] == passage["book"]
                        and prev_passage["chapter"] == passage["chapter"] - 1
                        and passage["verses"]
                        and passage["verses"][0][0] == 1
                        and prev_passage["verses"]
                        and prev_passage["verses"][-1][0] == last_number
                    ):
                        tail = previous["passages"][-1]
                        tail["verses"] = tail["verses"] + [
                            verse for p in reading["passages"] for verse in p["verses"]
                        ]
                        tail["ref"] = "%s-%s:%s" % (
                            tail["ref"].split("-")[0],
                            reading["passages"][-1]["ref"].split(":")[0],
                            reading["passages"][-1]["ref"].split("-")[1],
                        )
                        merged = True
                if not merged:
                    subsection["readings"].append(reading)
        return subsection

    def make_synaxarium(self, coptic_month: int, coptic_day: int) -> dict | None:
        entries = self.snap.synaxarium_entries(self.lang, coptic_month, coptic_day)
        if not entries:
            return None
        return {
            "type": SUB_SYNAXARIUM,
            "title": self.snap.reading_meta(self.lang, SYNAXARIUM, META_TITLE),
            "introduction": None,
            "readings": [
                {
                    "type": SYNAXARIUM,
                    "title": entry["title"],
                    "html": None,
                    "passages": [],
                    "introduction": None,
                    "conclusion": None,
                    "story_id": entry["story_id"],
                }
                for entry in entries
            ],
        }

    # -- sections ---------------------------------------------------------- #
    def make_section(self, section_type: int, subsections: list) -> dict:
        return {
            "type": section_type,
            "title": self.snap.section_title(self.lang, section_type),
            "subsections": [s for s in subsections if s],
        }

    def make_vespers(self, psalm, gospel, prophecy=None) -> dict:
        subs = []
        if prophecy:
            subs.append(self.make_old_testament(prophecy))
        subs.append(self.make_psalm_and_gospel(psalm, gospel))
        return self.make_section(VESPERS, subs)

    def make_matins(self, psalm, gospel, prophecy=None) -> dict:
        subs = []
        if prophecy:
            subs.append(self.make_old_testament(prophecy))
        subs.append(self.make_psalm_and_gospel(psalm, gospel))
        return self.make_section(MATINS, subs)

    def make_liturgy(self, pauline, catholic, acts, psalm, gospel, coptic_month, coptic_day) -> dict:
        subs = [
            {
                "type": SUB_PAULINE,
                "title": self.snap.reading_meta(self.lang, PAULINE, META_TITLE),
                "introduction": None,
                "readings": [self.make_pauline(pauline)],
            },
            {
                "type": SUB_CATHOLIC,
                "title": self.snap.reading_meta(self.lang, CATHOLIC, META_TITLE),
                "introduction": None,
                "readings": [self.make_catholic(catholic)],
            },
            {
                "type": SUB_ACTS,
                "title": self.snap.reading_meta(self.lang, ACTS, META_TITLE),
                "introduction": None,
                "readings": [self.make_acts(acts)],
            },
            self.make_synaxarium(coptic_month, coptic_day),
        ]
        if gospel:
            subs.append(self.make_psalm_and_gospel(psalm, gospel))
        return self.make_section(LITURGY, subs)
