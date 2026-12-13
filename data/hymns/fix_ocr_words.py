#!/usr/bin/env python3
"""Fix a handful of title words the OCR misspells the same way every time.

Only whole words are touched, and only forms that are not real Arabic words in
this corpus (مديع / مديج / مدي for مديح, الكبي for الكبير).  Every replacement is
counted and printed so the change stays visible.

  python3 data/hymns/fix_ocr_words.py [--dry]
"""
import argparse, json, re

IDX = "data/hymns/index.json"
RULES = [
    (r"(?<![\w\u0600-\u06FF])مديع(?![\w\u0600-\u06FF])", "مديح"),
    (r"(?<![\w\u0600-\u06FF])مديج(?![\w\u0600-\u06FF])", "مديح"),
    (r"(?<![\w\u0600-\u06FF])مدي(?![\w\u0600-\u06FF])", "مديح"),
    (r"الكبي(?!ر)", "الكبير"),
    (r"(?<![\w\u0600-\u06FF])الأكصولوجية", "الذكصولوجية"),
    (r"(?<![\w\u0600-\u06FF])إيصالية", "إبصالية"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    data = json.load(open(IDX, encoding="utf-8"))
    fixed, samples = 0, []
    for row in data["rows"]:
        old = row["title"]
        new = old
        for pat, rep in RULES:
            new = re.sub(pat, rep, new)
        if new != old:
            fixed += 1
            samples.append((old, new))
            row["title"] = new
    print("rows fixed:", fixed)
    for old, new in samples:
        print("  %s\n     -> %s" % (old[:90], new[:90]))
    if a.dry:
        print("dry run, nothing written")
        return
    json.dump(data, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", IDX)


if __name__ == "__main__":
    main()
