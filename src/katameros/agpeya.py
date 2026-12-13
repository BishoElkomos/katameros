# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The Agpeya, the book of the seven hours, as the site publishes it.

The text is the Agpeya published by the abanoubha/agpeya project (MIT,
Copyright (c) 2023 Abanoub Hanna), copied out untouched by
`data/extract/agpeya.py`. Only the Arabic edition exists in that source, so
only the Arabic site carries it.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_PATH = os.path.join(HERE, "data", "agpeya.json")

ATTRIBUTION = (
    "نص الأجبية من مستودع "
    '<a href="https://github.com/abanoubha/agpeya">abanoubha/agpeya</a> '
    "(رخصة MIT، حقوق ٢٠٢٣ Abanoub Hanna)، والأصل التقليدي لأجبية الكنيسة القبطية، "
    "ومنقول كما هو من غير أي تعديل."
)


@lru_cache(maxsize=2)
def load(path: str = DEFAULT_PATH) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def hours(path: str = DEFAULT_PATH) -> list:
    return load(path)["hours"]


def hour(slug: str, path: str = DEFAULT_PATH):
    for item in hours(path):
        if item["slug"] == slug:
            return item
    return None
