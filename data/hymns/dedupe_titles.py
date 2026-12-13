#!/usr/bin/env python3
"""Collapse a title the OCR glued twice inside one row.

«ذكصولوجية الشهيد اسطفانوس ذكصولوجية الشهيد اسطفانوس» becomes one copy.  Only
near-identical halves collapse: two different hymns that share a prefix
(«مرد إنجيل باكر» + «مرد إنجيل عشية») keep their words.

  python3 data/hymns/dedupe_titles.py [--dry] [--show 10]
"""
import argparse, json, re, sys
from difflib import SequenceMatcher

IDX = "data/hymns/index.json"
STRIP = re.compile(r"[\u064B-\u0652\u0670\u0640\u06D6-\u06ED]")
WEAK = re.compile(r"^[^\w\u0600-\u06FF]+$")


def norm(text):
    text = STRIP.sub("", text)
    text = re.sub(r"[أإآٱ]", "ا", text).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", text).strip()


def quality(part):
    """Prefer the half with fewer one- and two-letter scraps."""
    scraps = sum(1 for w in part.split() if len(norm(w)) <= 2)
    return (len(norm(part)), -scraps)


def collapse(title, threshold=0.9, vocab=frozenset()):
    words = title.split()
    if len(words) < 4:
        return title, None
    best = None
    for i in range(2, len(words) - 1):
        left, right = " ".join(words[:i]), " ".join(words[i:])
        if len(norm(left)) < 6 or len(norm(right)) < 6:
            continue
        ratio = SequenceMatcher(None, norm(left), norm(right)).ratio()
        if ratio >= threshold and (best is None or ratio > best[0]):
            best = (ratio, left, right)
    if best is None:
        return title, None
    ratio, left, right = best
    left_ok = norm(left.split()[0]) in vocab
    right_ok = norm(right.split()[0]) in vocab
    if left_ok != right_ok:
        # one half opens with a word that opens real titles, the other is scrap
        keep = left if left_ok else right
    else:
        keep = left if quality(left) >= quality(right) else right
    return keep, (title, keep, round(ratio, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--show", type=int, default=10)
    a = ap.parse_args()
    data = json.load(open(IDX, encoding="utf-8"))
    # words that open real titles in this corpus, learned from the index itself
    counts = {}
    for row in data["rows"]:
        head = norm(row["title"].split()[0]) if row["title"].split() else ""
        counts[head] = counts.get(head, 0) + 1
    vocab = frozenset(w for w, n in counts.items() if n >= 3)
    fixed, samples = 0, []
    for row in data["rows"]:
        new, info = collapse(row["title"], vocab=vocab)
        if info:
            fixed += 1
            if len(samples) < a.show:
                samples.append(info)
            row["title"] = new
    print("rows collapsed:", fixed, "of", len(data["rows"]))
    for old, new, ratio in samples:
        print("  %.2f  %s\n     -> %s" % (ratio, old[:90], new[:90]))
    if a.dry:
        print("dry run, nothing written")
        return
    json.dump(data, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", IDX)


if __name__ == "__main__":
    main()
