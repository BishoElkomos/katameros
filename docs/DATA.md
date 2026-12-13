# Where the data comes from

The generator reads one file: `katameros-snapshot.json.gz`. It is built from
the upstream Katameros database, which is published under the MIT licence.

| Field | Value |
| --- | --- |
| Upstream project | [pierresaid/katameros-api](https://github.com/pierresaid/katameros-api) |
| Upstream commit | `891171d0698626ac7a5f16e4cb89ddfded63a804` (5 December 2026) |
| Source file | `Core/KatamerosDatabase.db` |
| Source SHA-256 | `cdf9c531ae6878902c24a1310ea1a6cc30c11a57ce754353a3cde583b1bf9143` |
| Source size | 95,158,272 bytes |
| Snapshot SHA-256 | `c37aa05616fc4d3d82d92ea3e569f7380c95766133c66b6e0ac5d4199258506b` |
| Snapshot size | 4.1 MB gzipped (16.5 MB of JSON) |

## What the snapshot keeps

* the four lectionary tables — annual (366 rows), Sunday (52), Great Lent (53),
  Pentecost (50);
* the complete text of the two Bibles we publish: Arabic Van Dyck (id 11) and
  NKJV (id 2);
* book names, and the section, sub-section and reading titles and
  introductions in Arabic and English;
* feast and fast names in both languages;
* the Synaxarium in full, body text included, for both languages;
* the versification offsets used when an edition numbers Psalms differently.

## The Arabic Bible text (the second data file)

The Arabic pages show the readings from the diacritised Bible the owner
supplied, not from the Van Dyck text inside the snapshot. It is its own file,
built by `data/extract/bible.py`, so the two sources can be refreshed apart.

| Field | Value |
| --- | --- |
| Source | the owner's 76-document set, St-Takla.org, Arabic Bible with diacritics |
| Text files | Word 6/95, converted with `soffice --headless --convert-to "txt:Text (encoded):UTF8"` |
| Books / chapters / verses | 76 / 1,337 / 35,797 |
| Corrections | 4, each recorded in `corrections.md` |
| File SHA-256 | `9e3f6d6845ce9222277b05389b56d32e14dbe462822dbb7e63e5ea6f4e404c7a` |
| File size | 1715357 bytes gzipped |

Books the lectionary numbers (1-73) are mapped to these books by the
`upstream` field in `data/extract/bible.py`; three books here have no upstream
number (the rest of Esther, Psalm 151, the rest of Daniel).

## The English pages

The English pages list references only, so the snapshot's English Bible text
(id 2) is used for nothing that gets published.

## What it leaves out

* the other ten Bibles, so the file stays small;
* the C# API itself, which we reimplemented in Python.

## Refreshing it

```bash
git clone --depth 1 --filter=blob:none --no-checkout https://github.com/pierresaid/katameros-api
cd katameros-api
git sparse-checkout init --no-cone
printf '/*\n!Core/KatamerosDatabase.db\n' > .git/info/sparse-checkout
git checkout
python3 data/extract/extract.py --db Core/KatamerosDatabase.db \
    --source-commit "$(git rev-parse HEAD)"
```

`extract.py` is deterministic: the same database always produces the same
bytes, so a refresh that changes nothing shows no diff in git.
