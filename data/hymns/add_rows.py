#!/usr/bin/env python3
"""Add visually verified hymn rows that the OCR pipeline never produced.

Some scanned books have pages where the OCR pass yielded no row at all (image
decode errors, rotated pages). The heading is still readable on the page image,
so this script adds the row with an explicit visual basis instead of leaving the
book silently incomplete.

  python3 data/hymns/add_rows.py --book "— ألحان عيد البشارة" --rows rows.json [--dry]

rows: [{"pdf_page": 24, "title": "...", "kind": "لحن"}, ...]
"""
import argparse, json, sys

IDX = "data/hymns/index.json"
BASIS = "مراجعة بصرية على صورة الصفحة"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True)
    ap.add_argument("--rows", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    data = json.load(open(IDX, encoding="utf-8"))
    rows = data["rows"]
    new = json.load(open(a.rows, encoding="utf-8"))
    book_rows = [r for r in rows if r["book"].startswith(a.book)]
    if not book_rows:
        sys.exit("no rows for book %r" % a.book)
    book = book_rows[0]["book"]

    errors = []
    for n in new:
        if n.get("kind") not in ("لحن", "ترتيب", "قراءة"):
            errors.append("bad kind %r" % n.get("kind"))
        clash = [r for r in rows if r["book"] == book
                 and r["pdf_page"] == n["pdf_page"] and r["title"].strip() == n["title"].strip()]
        if clash:
            errors.append("row already exists: p%s %r" % (n["pdf_page"], n["title"]))
    if errors:
        print("FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    made = []
    for n in new:
        made.append({
            "book": book,
            "printed_page": "—",
            "title": n["title"],
            "tune": n.get("tune", "—"),
            "pdf_page": n["pdf_page"],
            "status": "مرشح",
            "ocr_variants": 0,
            "kind": n["kind"],
            "verified": "نهائي",
            "printed_page_basis": "—",
            "title_raw": n["title"],
            "basis": BASIS,
        })

    first = rows.index(book_rows[0])
    rest = [r for r in rows if r["book"] != book]
    merged = book_rows + made
    merged.sort(key=lambda r: (r["pdf_page"], 0 if r.get("ocr_variants") else 1))
    rows[:] = rest[:first] + merged + rest[first:]

    print("book %r: %d -> %d rows (+%d)" % (book, len(book_rows), len(merged), len(made)))
    if a.dry:
        print("dry run, nothing written")
        return
    json.dump(data, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", IDX)


if __name__ == "__main__":
    main()
