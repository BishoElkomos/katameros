# SPDX-License-Identifier: MIT — Copyright (c) 2026 Bishoy El Komos
"""Write build-stamp.json: one small file whose change asks Pages to deploy.

The daily rebuild commits this file. It records when the site was built and
which Cairo day it was built for, so a deployed site can be told apart from
an older build at a glance.
"""

import datetime as dt
import json
import pathlib
import sys

CAIRO = dt.timezone(dt.timedelta(hours=2), "Africa/Cairo")


def stamp(now: dt.datetime) -> dict:
    return {
        "built_at": now.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cairo_date": now.astimezone(CAIRO).date().isoformat(),
    }


def main(argv: list) -> None:
    target = pathlib.Path(argv[1]) if len(argv) > 1 else (
        pathlib.Path(__file__).resolve().parent.parent / "build-stamp.json"
    )
    target.write_text(
        json.dumps(stamp(dt.datetime.now(dt.timezone.utc)), indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main(sys.argv)
