#!/usr/bin/env python3
"""Apply visually verified hymn titles to data/hymns/index.json, with hard arithmetic checks.

Titles are pinned to a PDF page, not to row order, so a dropped or shifted row
fails loudly instead of silently moving every title one row up.

  python3 data/hymns/apply_titles.py --book 06 --map titles.json [--drop drops.json] [--dry]

map:  [{"pdf_page": 13, "title": "...", "basis": "مراجعة بصرية على صورة الصفحة"}, ...]
drop: [{"pdf_page": 131, "title_prefix": "مزمور الإنجيل الرابع", "why": "صف مكرر من OCR"}, ...]
"""
import argparse, json, sys

IDX = "data/hymns/index.json"
OK_BASIS = {"مراجعة بصرية على صورة الصفحة", "قراءتان متطابقتان"}


def load():
    with open(IDX, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True, help="book id prefix, e.g. 10")
    ap.add_argument("--map", required=True)
    ap.add_argument("--drop", default=None)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--revisit", action="store_true",
                    help="also match rows already marked final but with no recorded basis")
    a = ap.parse_args()

    data = load()
    rows = data["rows"]
    before = sum(1 for r in rows if r["book"].startswith(a.book))
    drops = json.load(open(a.drop, encoding="utf-8")) if a.drop else []
    titles = json.load(open(a.map, encoding="utf-8"))

    errors = []

    # 1. drops must resolve to exactly one row each
    removed = []
    for d in drops:
        hit = [r for r in rows
               if r["book"].startswith(a.book)
               and r["pdf_page"] == d["pdf_page"]
               and r["title"].startswith(d["title_prefix"])]
        if len(hit) != 1:
            errors.append(f"drop {d['pdf_page']} {d['title_prefix']!r}: matched {len(hit)} rows, expected 1")
            continue
        removed.append(hit[0])

    # 2. each title must resolve to exactly one still-unchecked row on that page
    applied = []
    for t in titles:
        if t.get("basis") not in OK_BASIS:
            errors.append(f"page {t['pdf_page']}: basis {t.get('basis')!r} is not an accepted basis")
        hit = [r for r in rows
               if r["book"].startswith(a.book)
               and r["pdf_page"] == t["pdf_page"]
               and (r["verified"] != "نهائي"
                    or (a.revisit and r.get("basis") not in OK_BASIS))
               and r not in removed
               and r["title"].startswith(t.get("match", ""))]
        if len(hit) != 1:
            errors.append(f"page {t['pdf_page']} match={t.get('match','')!r}: matched {len(hit)} unchecked rows, expected 1")
            continue
        applied.append((hit[0], t["title"]))

    # 3. arithmetic: before - dropped == after, applied == len(titles)
    if errors:
        print("FAILED before writing:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    for r in removed:
        rows.remove(r)
    for r, title in applied:
        r["title_raw"] = r.get("title_raw") or r["title"]
        r["title"] = title
        r["verified"] = "نهائي"
        r["basis"] = "مراجعة بصرية على صورة الصفحة"

    after = sum(1 for r in rows if r["book"].startswith(a.book))
    if after != before - len(drops):
        print(f"FAILED: book {a.book} had {before} rows, dropped {len(drops)}, now {after}")
        sys.exit(1)
    if len(applied) != len(titles):
        print(f"FAILED: applied {len(applied)} of {len(titles)} titles")
        sys.exit(1)

    left = [r for r in rows if r["book"].startswith(a.book) and r["verified"] != "نهائي"]
    print(f"book {a.book}: {before} -> {after} rows (dropped {len(drops)}), applied {len(applied)} titles, {len(left)} still unchecked")
    for r in left:
        print("  still unchecked: p%s %s" % (r["pdf_page"], r["title"][:50]))

    if a.dry:
        print("dry run, nothing written")
        return
    with open(IDX, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("written", IDX)

    # keep the row-count baseline in step with a justified drop
    if drops:
        import subprocess
        subprocess.run([sys.executable, "data/hymns/check_index.py", "--write-baseline"], check=True)


if __name__ == "__main__":
    main()
