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
* the Synaxarium titles for both languages;
* the versification offsets used when an edition numbers Psalms differently.

## What it leaves out

* the other ten Bibles, so the file stays small;
* the Synaxarium body text (only titles ship);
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
