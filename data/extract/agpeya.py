#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Turn the Agpeya's word-processor files into one clean JSON table.

The source is eight documents, one per hour, in the order the book prints them
(Prime, Terce, Sext, None, Vespers, Compline, Midnight, the Veil). Seven are
Word 97 files and one is a Windows-1256 HTML file; both are converted to UTF-8
text with LibreOffice or a decoder, cleaned of layout noise, and split into the
pieces each hour is made of, keeping every heading and paragraph break.

The wording is not touched. This script only removes layout noise (runs of
spaces, empty lines, stray symbols) and decides where one piece ends and the
next begins. Corrections to the text itself are listed in the review, never
applied here.

Usage:
    python3 data/extract/agpeya.py --src <folder with the eight files> --out data/agpeya.json
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys

#: (slug, Arabic name, English name, file prefix in the source folder)
HOURS = [
    ("prime", "باكر", "Prime", "1-"),
    ("terce", "الثالثة", "Terce", "2-"),
    ("sext", "السادسة", "Sext", "3-"),
    ("none", "التاسعة", "None", "4-"),
    ("vespers", "الغروب", "Vespers", "5-"),
    ("compline", "النوم", "Compline", "6-"),
    ("midnight", "نصف الليل", "Midnight", "7-"),
    ("veil", "الستر", "The Veil", "8-"),
]

SENTENCE_END = (".", ":", "؛", "؟", "!", "…")

#: Symbols the word processor left behind that carry no words.
NOISE = "\uf0a8\uf0fc\u200d\u200e\u200f"


def to_text(path: str) -> str:
    """The document as plain UTF-8 text."""
    if path.lower().endswith((".htm", ".html")):
        raw = open(path, "rb").read()
        text = raw.decode("cp1256", errors="replace")
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", text, flags=re.S | re.I)
        text = re.sub(r"<br\s*/?>|</p>|</div>|</h[1-6]>|</tr>", "\n", text, flags=re.I)
        return html.unescape(re.sub(r"<[^>]+>", "", text))
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", "/tmp", path],
        check=True,
        capture_output=True,
    )
    produced = os.path.join("/tmp", os.path.splitext(os.path.basename(path))[0] + ".txt")
    with open(produced, encoding="utf-8-sig") as handle:
        return handle.read()


def clean_lines(text: str) -> list:
    """Drop layout noise and join the lines a paragraph was broken over."""
    text = text.replace("\u00a0", " ")
    for symbol in NOISE:
        text = text.replace(symbol, "")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # a line with no letters or digits at all is layout noise (a stray bracket,
    # a diaeresis), never text: dropping it keeps it out of the section headings
    lines = [line for line in lines if any(ch.isalnum() for ch in line)]
    merged = []
    for line in lines:
        if merged and not merged[-1].endswith(SENTENCE_END) and len(merged[-1]) > 25:
            merged[-1] = merged[-1] + " " + line
        else:
            merged.append(line)
    return merged


def is_heading(line: str) -> bool:
    """A short line that does not read as a sentence is a heading."""
    if len(line) > 60 or line.endswith(SENTENCE_END):
        return False
    return len(line.split()) <= 8


def split_hour(lines: list) -> list:
    """Group the lines of one hour into pieces, each with its heading."""
    sections = []
    current = {"title": "", "paragraphs": []}
    for line in lines:
        if is_heading(line):
            if current["paragraphs"] or current["title"]:
                sections.append(current)
            current = {"title": line, "paragraphs": []}
        else:
            current["paragraphs"].append(line)
    if current["paragraphs"] or current["title"]:
        sections.append(current)
    return [section for section in sections if section["paragraphs"] or section["title"]]


def read_hour(src_dir: str, prefix: str) -> tuple:
    for name in sorted(os.listdir(src_dir)):
        if name.startswith(prefix) and name.lower().endswith((".doc", ".htm", ".html")):
            return name, clean_lines(to_text(os.path.join(src_dir, name)))
    raise SystemExit("no source file for prefix %s in %s" % (prefix, src_dir))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", required=True)
    parser.add_argument("--out", default="data/agpeya.json")
    args = parser.parse_args(argv)

    hours = []
    for slug, name_ar, name_en, prefix in HOURS:
        source, lines = read_hour(args.src, prefix)
        sections = split_hour(lines)
        words = sum(len(p.split()) for section in sections for p in section["paragraphs"])
        chars = sum(len(p) for section in sections for p in section["paragraphs"])
        print("%-9s %-12s %-34s %2d pieces %5d words %6d chars"
              % (slug, name_ar, source, len(sections), words, chars))
        hours.append(
            {
                "slug": slug,
                "name_ar": name_ar,
                "name_en": name_en,
                "source": source,
                "words": words,
                "chars": chars,
                "sections": sections,
            }
        )
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump({"hours": hours}, handle, ensure_ascii=False, indent=0)
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
