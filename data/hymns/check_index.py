#!/usr/bin/env python3
"""Invariants for data/hymns/index.json, including per-book row counts.

Fails if a book's row count differs from the committed baseline, so a row that
disappears (or an OCR duplicate that sneaks back in) can never pass unnoticed.
Rewrite the baseline only on purpose:  python3 data/hymns/check_index.py --write-baseline
"""
import argparse, json, sys

IDX = "data/hymns/index.json"
BASE = "data/hymns/rowcounts.json"
OK_BASIS = {"مراجعة بصرية على صورة الصفحة", "قراءتان متطابقتان"}
REQ = ("book", "pdf_page", "title", "kind", "verified")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="fail if any row is final without a recorded basis (use before calling the index final)")
    a = ap.parse_args()

    data = json.load(open(IDX, encoding="utf-8"))
    rows = data["rows"]
    counts, bad, debt = {}, [], 0

    for i, r in enumerate(rows):
        for k in REQ:
            if k not in r or r[k] in (None, ""):
                bad.append(f"row {i}: missing {k}")
        if r.get("kind") not in ("لحن", "ترتيب", "قراءة"):
            bad.append(f"row {i} (p{r.get('pdf_page')}): bad kind {r.get('kind')!r}")
        if r.get("verified") not in ("نهائي", "مش متحقق"):
            bad.append(f"row {i} (p{r.get('pdf_page')}): bad verified {r.get('verified')!r}")
        if r.get("verified") == "نهائي" and r.get("basis") not in OK_BASIS:
            debt += 1
        b = r["book"].split()[0]
        counts[b] = counts.get(b, 0) + 1

    seen = {}
    for r in rows:
        key = (r["book"], r["pdf_page"], r["title"].strip())
        seen[key] = seen.get(key, 0) + 1
    for key, n in seen.items():
        if n > 1:
            bad.append(f"duplicate row {key} x{n}")

    if a.write_baseline:
        json.dump({"counts": counts, "unbased_final": debt}, open(BASE, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1, sort_keys=True)
        print("baseline written: rows", counts, "unbased_final", debt)
    else:
        base = json.load(open(BASE, encoding="utf-8"))
        for b in sorted(set(base["counts"]) | set(counts)):
            if base["counts"].get(b) != counts.get(b):
                bad.append(f"book {b}: {base['counts'].get(b)} rows in baseline, {counts.get(b)} now")
        if a.strict and debt:
            bad.append(f"{debt} rows are final without a recorded basis (strict mode)")
        elif debt > base.get("unbased_final", 0):
            bad.append(f"rows final without a recorded basis went up: {base.get('unbased_final')} -> {debt}")

    fin = sum(1 for r in rows if r.get("verified") == "نهائي")
    print(f"rows {len(rows)} · final {fin} · unchecked {len(rows)-fin} · final-without-basis {debt}")
    print("per book:", dict(sorted(counts.items())))
    if bad:
        print("FAILED:")
        for e in bad:
            print("  -", e)
        sys.exit(1)
    print("all checks pass")


if __name__ == "__main__":
    main()
