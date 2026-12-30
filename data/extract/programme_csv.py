# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Turn the 2027 reading-programme CSV into data/programme-2027.json.

The CSV is the church's printed booklet for 2027 exported one row per day:
the Old Testament portion, the New Testament portion and a third portion the
booklet calls «مبادئ حياة», plus a notes column that carries the feast name.

Nothing is invented here. A cell that does not parse as «book + chapters» is
kept verbatim in a ``raw`` field and shown as written; a cell that is not a
reading at all is listed in ``unreadable`` and left out of the day's portions.
"""
from __future__ import annotations

import csv
import datetime as _dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

KINDS = [("العهد القديم", "old"), ("العهد الجديد", "new"), ("مبادئ حياة", "principles")]

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

#: Cells that are not readings at all (OCR of a hymn line or a torn line).
NOT_READINGS = {
    "حلن فاي ايطاف اينف )(",
    "المسيح قام باحلقيقة قام",
}

#: Obvious print/OCR ligature slips in the notes column, with the fix applied.
NOTE_FIXES = {
    "عيد الميالد المجيد": "عيد الميلاد المجيد",
    "صوم الميالد": "صوم الميلاد",
    "صوم أهل نينوي (صوم ) يونان": "صوم أهل نينوى (صوم يونان)",
    "ا لبصخة المقدسة (أسبوع )اآلالم": "البصخة المقدسة (أسبوع الآلام)",
    # 9 May 2027 is 1 Bashans: the Sunday of Thomas and the Nativity of the
    # Virgin, two feasts the booklet prints on one line and the scan ran together.
    "أحد توما ميالد العذراء": "أحد توما · ميلاد العذراء",
}


def parse_cell(text: str) -> list:
    """One cell into portions: «book chapters» or a verbatim fallback."""
    text = " ".join(text.split())
    if not text or text in NOT_READINGS:
        return []
    out = []
    for part in re.split(r"\s*؛\s*", text):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^(.*?)\s*([0-9٠-٩]+(?:\s*[،,]\s*[0-9٠-٩]+)*)$", part)
        if m:
            book = m.group(1).strip()
            chapters = [
                int(c.translate(AR_DIGITS))
                for c in re.split(r"\s*[،,]\s*", m.group(2))
            ]
            out.append({"book": book, "chapters": chapters})
        else:
            # A whole book, a verse-range psalm portion, or two books in one cell.
            m2 = re.match(r"^(.*?)\s+([0-9٠-٩]+)\s*:\s*(.+)$", part)
            if m2:
                out.append(
                    {
                        "book": m2.group(1).strip(),
                        "chapters": [int(m2.group(2).translate(AR_DIGITS))],
                        "raw": part,
                    }
                )
            else:
                out.append({"book": "", "chapters": [], "raw": part})
    return out


def main(csv_path: str, out_path: str) -> int:
    with open(csv_path, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    days, unreadable, fixes = [], [], []
    for row in rows:
        date = row["التاريخ الميلادي"].strip()
        portions = []
        for column, kind in KINDS:
            cell = (row.get(column) or "").strip()
            if not cell:
                continue
            if " ".join(cell.split()) in NOT_READINGS:
                unreadable.append({"date": date, "column": column, "text": cell})
                continue
            for portion in parse_cell(cell):
                portion["kind"] = kind
                portions.append(portion)
        note_raw = (row.get("ملاحظات") or "").strip()
        note = NOTE_FIXES.get(note_raw, note_raw)
        if note != note_raw:
            fixes.append({"date": date, "raw": note_raw, "fixed": note})
        days.append(
            {
                "date": date,
                "coptic": (row.get("التاريخ القبطي") or "").strip(),
                "weekday": (row.get("اليوم") or "").strip(),
                "portions": portions,
                "note": note,
            }
        )
    payload = {
        "source": "برنامج قراءة الكتاب المقدس ٢٠٢٧ — كنيسة العذراء ومارمينا بمنيا القمح",
        "generated": _dt.date.today().isoformat(),
        "columns": [c for c, _ in KINDS],
        "days": days,
        "unreadable": unreadable,
        "note_fixes": fixes,
    }
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print("days:", len(days), "unreadable:", len(unreadable), "note fixes:", len(fixes))
    print("days with no portion:", sum(1 for d in days if not d["portions"]))
    return 0


if __name__ == "__main__":
    sys.exit(
        main(
            sys.argv[1] if len(sys.argv) > 1 else "/downloads/bible-reading-2027-6f279e97.csv",
            sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "data", "programme-2027.json"),
        )
    )
