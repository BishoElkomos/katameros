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


JUNK = re.compile(r"^[\s_\-.\u060C\u061B\u061F\u0660-\u0669\u200e\u200f\u0640]+|[\s_\-.\u060C\u061B\u061F\u200e\u200f\u0640]+$")


def tidy(text):
    """Drop the underscores, stray digits and dots the OCR leaves at the edges."""
    prev = None
    while prev != text:
        prev = text
        text = JUNK.sub("", text).strip()
        text = re.sub(r"(?:\s+[\u0660-\u0669\d\u0627\u0638])+$", "", text).strip()
    return text


def collapse(title, threshold=0.8, vocab=frozenset()):
    words = title.split()
    if len(words) < 4:
        return title, None
    best = None
    best_prefix = None
    for i in range(2, len(words) - 1):
        left, right = " ".join(words[:i]), " ".join(words[i:])
        if len(norm(left)) < 6 or len(norm(right)) < 6:
            continue
        ratio = SequenceMatcher(None, norm(left), norm(right)).ratio()
        lw0, rw0 = norm(left).split(), norm(right).split()
        prefix = (lw0 == rw0[:len(lw0)] or rw0 == lw0[:len(rw0)]) and min(len(lw0), len(rw0)) >= 2
        if ratio < threshold and not (prefix and ratio >= 0.6):
            continue
        if best is None or ratio > best[0]:
            best = (ratio, left, right)
        # one half is the other's opening words: the longer half is the title
        lw, rw = norm(left).split(), norm(right).split()
        if lw == rw[:len(lw)] or rw == lw[:len(rw)]:
            if best_prefix is None or ratio > best_prefix[0]:
                best_prefix = (ratio, left, right)
    if best_prefix is not None and best_prefix[0] >= threshold - 0.05:
        ratio, left, right = best_prefix
        keep = right if len(norm(right)) > len(norm(left)) else left
        return tidy(keep), (title, tidy(keep), round(ratio, 3))
    if best is None:
        return title, None
    ratio, left, right = best
    # the fuller copy wins when the halves differ by more than a letter or two:
    # the OCR's first pass is the one that gets cut short
    ll, rl = len(norm(left)), len(norm(right))
    if abs(ll - rl) >= 4:
        keep = left if ll > rl else right
        keep = tidy(keep)
        return keep, (title, keep, round(ratio, 3))
    left_ok = norm(left.split()[0]) in vocab
    right_ok = norm(right.split()[0]) in vocab
    if left_ok != right_ok:
        # one half opens with a word that opens real titles, the other is scrap
        keep = left if left_ok else right
    else:
        # the fuller copy is the title; the truncated one is the OCR's first pass
        keep = left if len(norm(left)) >= len(norm(right)) else right
    keep = tidy(keep)
    return keep, (title, keep, round(ratio, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--show", type=int, default=10)
    ap.add_argument("--threshold", type=float, default=0.8)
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
        new, info = collapse(row["title"], threshold=a.threshold, vocab=vocab)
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
