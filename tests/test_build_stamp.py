# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The daily build stamp that asks Cloudflare Pages to publish a fresh build."""

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BuildStamp(unittest.TestCase):
    def test_the_stamp_records_the_cairo_day(self):
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "build-stamp.json")
            subprocess.run(
                [sys.executable, os.path.join(ROOT, "scripts", "build_stamp.py"), target],
                check=True,
            )
            with open(target, encoding="utf-8") as handle:
                data = json.load(handle)
        self.assertRegex(data["built_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertRegex(data["cairo_date"], r"^\d{4}-\d{2}-\d{2}$")
        built = dt.datetime.strptime(data["built_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=dt.timezone.utc
        )
        cairo = built.astimezone(dt.timezone(dt.timedelta(hours=2))).date().isoformat()
        self.assertEqual(data["cairo_date"], cairo)


if __name__ == "__main__":
    unittest.main()
