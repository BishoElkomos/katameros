# How the generator is put together

SPDX-License-Identifier: MIT — Copyright (c) 2026 Bishoy El Komos

```
src/katameros/        the generator (Python 3.10+, standard library only)
  calendar.py         Coptic <-> Gregorian, Easter, fasts, feasts
  lectionary.py       which readings a day takes, and the fixed feast readings
  readings.py         reading reference -> verses, from the pinned snapshot
  render.py           HTML pages and the site-wide files
  cli.py              build / check / verify / renew
templates/            page templates, kept out of the Python
data/
  snapshots/          the pinned JSON snapshot the build reads
  extract/            the script that builds a snapshot from upstream
  LICENSE-katameros-api
assets/               stylesheet, script, fonts, icon
docs/                 DATA.md (provenance), ARCHITECTURE.md, METHOD.md
tests/                calendar, lectionary, output
```

## The pipeline

1. `Snapshot` loads one gzipped JSON file. Nothing is fetched at build time, so
   the build works offline and always produces the same bytes.
2. `lectionary.readings_for_day` decides which table a day reads from, in this
   order: special cases, feasts with their own readings, Great Lent, Pentecost,
   the 29th-on-a-Sunday rule, the Sunday table, the annual table.
3. `readings.ReadingBuilder` turns references into verses, applying the
   upstream quirks (chapter splitting, versification offsets, the epistle
   ordinals inside the introductions).
4. `render` writes the pages and the site files; `cli check` verifies the
   result; `cli verify` compares it against the live site.

## Weight budget

| Item | Budget |
| --- | --- |
| Day page (Arabic, with verse text) | under 40 KB |
| Day page (English, references only) | under 12 KB |
| Stylesheet | under 10 KB |
| Script | search page only |
| Fonts | two Arabic faces, subset, local |

`cli check` fails the build if a page grows past 200 KB or a page links out to
something we do not host on purpose.
