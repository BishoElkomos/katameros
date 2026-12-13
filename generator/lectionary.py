# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""Which readings belong to a given day.

The Coptic lectionary is not a simple calendar lookup.  A day's readings come
from one of five sources, and the order in which they are tried matters:

1. a special case (the Kiahk Sundays, the eve of Theophany);
2. a feast with its own fixed readings (Christmas, Palm Sunday, Holy Week...);
3. the Great Lent table, keyed by week and weekday;
4. the Pentecost table, keyed by weeks after Easter;
5. otherwise the annual table, or the Sunday table when the day is a Sunday,
   with a monthly exception for the 29th falling on a Sunday.

This module reproduces that decision tree and holds the fixed feast readings as
data, so a reviewer can compare them against the printed Katameros line by line
without reading control flow.
"""

from __future__ import annotations

import datetime as _dt

from . import calendar as cal
from . import readings as rd

# --- feasts ---------------------------------------------------------------- #
CHRISTMAS, ASCENSION, LAZARUS_SATURDAY, PALM_SUNDAY = 1, 2, 3, 4
PASCHA_MONDAY, PASCHA_TUESDAY, PASCHA_WEDNESDAY, PASCHA_THURSDAY = 5, 6, 7, 8
PASCHA_FRIDAY, TEMPLE_ENTRANCE, EGYPT_ENTRANCE, ANNUNCIATION = 9, 10, 11, 12
CROSS, FAST_OF_NINEVAH, JONAS, NATIVITY_PARAMOUN = 13, 14, 15, 16
THEOPHANY_PARAMOUN, THEOPHANY, WEDDING_OF_CANA = 17, 18, 19
LENT_PREP_SATURDAY, LENT_PREP_SUNDAY, EASTER, NAYROUZ = 20, 21, 22, 23
PASCHA_SATURDAY, PENTECOST, CIRCUMCISION, TRANSFIGURATION = 24, 25, 26, 27
THOMAS_SUNDAY, APOSTLES, ST_MARY_ASSUMPTION = 28, 29, 30
NONE = -1


# --- a tiny spec language for fixed days ----------------------------------- #
class Section:
    """One section of a day's service, described declaratively."""

    def __init__(self, kind, **kwargs):
        self.kind = kind
        self.kwargs = kwargs


def vespers(psalm, gospel, prophecy=None):
    return Section("vespers", psalm=psalm, gospel=gospel, prophecy=prophecy)


def matins(psalm, gospel, prophecy=None):
    return Section("matins", psalm=psalm, gospel=gospel, prophecy=prophecy)


def liturgy(pauline, catholic, acts, psalm, gospel, extra=()):
    return Section(
        "liturgy",
        pauline=pauline,
        catholic=catholic,
        acts=acts,
        psalm=psalm,
        gospel=gospel,
        extra=extra,
    )


def hour(kind, old_testament=(), psalms=(), gospels=(), title=None, joyous=False):
    return Section(
        "hour",
        hour=kind,
        old_testament=list(old_testament),
        psalms=list(psalms),
        gospels=list(gospels),
        title=title,
        joyous=joyous,
    )


#: Fixed readings for the feasts that carry their own.  Keys are feast ids.
FEAST_SPECS = {
    CHRISTMAS: [
        vespers("19.72:10", "42.3:23-38"),
        matins("19.72:15", "43.1:14-17"),
        liturgy("58.1:1-14*@+58.2:1-4", "61.1:12-17", "44.13:26-33", "19.2:7-8", "40.2:1-12"),
    ],
    TEMPLE_ENTRANCE: [
        vespers("19.116:16-19", "42.2:15-20"),
        matins("19.66:13-15", "42.2:40-52"),
        liturgy("50.3:1-12", "61.1:12-21", "44.15:13-21", "19.50:14,23", "42.2:21-39"),
    ],
    EGYPT_ENTRANCE: [
        vespers("19.105:23,27", "40.4:12-17"),
        matins("19.106:21,22,4", "40.12:15-23"),
        liturgy("49.2:1-22", "62.4:7-19", "44.7:20-34", "19.105:36,38", "40.2:13-23"),
    ],
    ANNUNCIATION: [
        vespers("19.144:5,7", "42.7:36-50"),
        matins("19.72:6-7", "42.11:20-28"),
        liturgy("45.3:1-31", "62.1:1-10*@+62.2:1-6", "44.7:23-34", "19.45:10-11", "42.1:26-38"),
    ],
    THEOPHANY_PARAMOUN: [
        vespers("19.42:2,5", "40.4:12-22"),
        matins("19.42:7,8", "43.3:22-29"),
        liturgy("46.1:1-17", "61.1:12-19", "44.16:25-34", "19.45:2", "42.3:1-18"),
    ],
    LENT_PREP_SATURDAY: [
        vespers("19.17:1-2", "42.17:3-6"),
        matins("19.119:49,52", "41.13:33-37"),
        liturgy(
            "47.6:14-18*@+47.7:1-16", "60.1:1-12", "44.21:1-14", "19.95:1-2", "42.13:1-5"
        ),
    ],
    LENT_PREP_SUNDAY: [
        vespers("19.46:10", "41.11:22-26"),
        matins("19.100:2-3", "42.17:3-10"),
        liturgy("47.11:16-28", "61.1:1-11", "44.21:15-26", "19.2:11,10", "40.6:1-18"),
    ],
    JONAS: [
        matins("19.30:10,11", "41.8:10-21"),
        liturgy("45.10:4-18", "60.3:17-22", "44.3:22-26", "19.118:5,18", "43.2:13-25"),
    ],
    LAZARUS_SATURDAY: [
        matins(
            "19.30:3,11",
            "42.18:35-43",
            "1.49:1-28*@+23.40:9-31*@+36.3:14-20*@+38.9:9-15",
        ),
        liturgy(
            "46.2:1-8",
            "60.1:25*@+60.2:1-6",
            "44.27:38-44*@+44.28:1-10",
            "19.129:8,2",
            "43.11:1-45",
        ),
    ],
    PALM_SUNDAY: [
        vespers("19.118:26-27", "43.12:1-11"),
        matins("19.68:19,35", "42.19:1-10"),
        liturgy(
            "58.9:11-28",
            "60.4:1-11",
            "44.28:11-31",
            None,
            None,
            extra=[
                ("19.81:3,1,2", "40.21:1-17"),
                (None, "41.11:1-11"),
                (None, "42.19:29-48"),
                ("19.65:1-2", "43.12:12-19"),
            ],
        ),
    ],
    EASTER: [
        matins("19.78:65,69", "41.16:2-11"),
        liturgy("46.15:23-50", "60.3:15-4:6", "44.2:22-35", "19.118:24,25,27", "43.20:1-18"),
    ],
    PASCHA_SATURDAY: [
        liturgy(
            "46.15:1-22", "60.1:1-9", "44.3:12-21", "19.3:5,3*@+19.82:8", "40.28:1-20"
        ),
    ],
}

#: The three days of the fast of Nineveh, keyed by their offset from Easter.
NINEVAH_SPECS = {
    -69: [
        vespers("19.95:1-2", "42.13:1-5", "32.1:1-17"),
        matins("19.103:1,8", "40.7:6-12"),
        liturgy("45.6:17-23", "65.1:1-13", "44.2:38-47", "19.130:3-4", "40.12:35-45"),
    ],
    -68: [
        matins("19.103:14,15,9,10", "42.13:6-9", "32.2:2-10"),
        liturgy("51.1:21-29", "60.4:3-11", "44.17:30-34", "19.85:2-3", "42.11:29-36"),
    ],
    -67: [
        matins("19.103:13,12", "40.11:25-30", "32.3:1-10*@+32.4:1-11"),
        liturgy(
            "49.2:1-23", "62.2:12-17", "44.15:12-20", "19.32:1,5", "40.15:32-39*@+40.16:1-4"
        ),
    ],
}

#: The feast of the Cross is kept on four days with different readings.
CROSS_SPECS = {
    "base": [
        vespers("19.4:6-8", "43.8:28-42"),
        matins("19.60:4-5", "43.12:26-36"),
        liturgy("46.1:17-31", "60.2:11-25", "44.10:34-43", "19.65:1-2", "43.10:22-38"),
    ],
    "cross2": [
        vespers("19.99:9,5", "43.4:19-24"),
        matins("19.118:28,16", "43.3:14-21"),
        liturgy("48.6:11-18", "60.1:3-12", "44.4:8-18", "19.145:1-2", "43.6:35-46"),
    ],
    "cross3": [
        vespers("19.45:6,17", "40.16:21-26"),
        matins("19.74:2,12", "41.8:34-38*@+41.9:1"),
        liturgy("51.2:6-19", "62.5:13-21", "44.3:12-21", "19.61:2,3,5", "42.14:25-35"),
    ],
}

#: The 29th of the month, when it falls on a Sunday outside Amshir and Toubah.
TWENTY_NINTH_SPEC = [
    vespers("19.144:5,7", "42.7:36-50"),
    matins("19.72:6-7", "42.11:20-28"),
    liturgy("45.3:1-31", "62.1:1-10*@+62.2:1-6", "44.7:23-34", "19.45:10-11", "42.1:26-38"),
]

#: Holy Week: each day is a chain of hours with their own Old Testament readings.
PASCHA_SPECS = {
    PASCHA_MONDAY: {
        "next": PASCHA_TUESDAY,
        "hours": [
            (rd.FIRST_HOUR, ["1.1:1-31*@+1.2:1-3", "23.5:1-9", "73.1:1-19"], ["19.72:18-19"], ["41.11:12-24"]),
            (rd.THIRD_HOUR, ["23.5:20-30", "24.9:12-19"], ["19.122:1-2"], ["41.11:11-19"]),
            (rd.SIXTH_HOUR, ["2.32:7-15", "72.1:1-9"], ["19.122:4"], ["43.2:13-17"]),
            (rd.NINTH_HOUR, ["1.2:15-25*@+1.3:1-24", "23.40:1-5", "20.1:1-9"], ["19.65:5,4"], ["40.21:23-27"]),
            (rd.ELEVENTH_HOUR, ["23.50:1-3", "73.1:20-30"], ["19.13:3-4"], ["43.8:51-59"]),
        ],
        "eve": [
            (rd.EVE_FIRST_HOUR, ["38.1:1-6"], ["19.62:7,6"], ["42.13:23-30"]),
            (rd.EVE_THIRD_HOUR, ["39.1:1-9"], ["19.13:3,5"], ["42.13:31-35"]),
            (rd.EVE_SIXTH_HOUR, ["28.4:15-19*@+28.5:1-7"], ["19.91:2,3"], ["42.21:34-38"]),
            (rd.EVE_NINTH_HOUR, ["28.10:12-15*@+28.11:1-2"], ["19.33:10,11"], ["42.11:37-52"]),
            (rd.EVE_ELEVENTH_HOUR, ["30.5:6-14"], ["19.122:4"], ["41.13:32-37*@+41.14:1-2"]),
        ],
    },
    PASCHA_TUESDAY: {
        "next": PASCHA_WEDNESDAY,
        "hours": [
            (rd.FIRST_HOUR, ["2.19:1-9", "18.23:2-17*@+18.24:1-25", "28.4:1-8"], ["19.120:2,6,7"], ["43.8:21-29"]),
            (rd.THIRD_HOUR, ["5.8:11-20", "73.2:1-9", "18.27:1-20*@+18.28:1-2", "11.19:9-14"], ["19.119:154,155"], ["40.23:37-39*@+40.24:1-2"]),
            (rd.SIXTH_HOUR, ["26.21:3-13", "73.4:20-31*@+73.5:1-2", "23.1:1-9"], ["19.18:48,17"], ["43.8:12-20"]),
            (rd.NINTH_HOUR, ["1.6:5-22*@+1.7:1-24*@+1.8:1-22*@+1.9:1-7", "20.9:1-11", "23.40:9-31", "27.7:9-15", "20.8:1-12"], ["19.25:1,2,3"], ["40.24:3-35"]),
            (rd.ELEVENTH_HOUR, ["23.30:25-30", "20.6:20-35*@+20.7:1-4"], ["19.45:6*@+19.41:1"], ["40.25:14-46*@+40.26:1-2"]),
        ],
        "eve": [
            (rd.EVE_FIRST_HOUR, ["26.22:17-22", "26.22:23-29"], ["19.59:16,17"], ["40.22:1-14"]),
            (rd.EVE_THIRD_HOUR, ["30.5:18-27"], ["19.65:4"], ["40.24:36-51"]),
            (rd.EVE_SIXTH_HOUR, ["24.16:9-13"], ["19.102:1,2"], ["40.25:1-13"]),
            (rd.EVE_NINTH_HOUR, ["28.9:14-17*@+28.10:1-2"], ["19.22:20-21"], ["40.23:29-36"]),
            (rd.EVE_ELEVENTH_HOUR, ["72.7:24-30"], ["19.57:1"], ["43.11:55-57"]),
        ],
    },
    PASCHA_WEDNESDAY: {
        "next": PASCHA_THURSDAY,
        "hours": [
            (rd.FIRST_HOUR, ["2.17:1-7", "20.3:5-15", "28.5:13-6:3", "73.1:20-2:15", "73.3:12-24"], ["19.51:4*@+19.33:10"], ["43.11:46-57"]),
            (rd.THIRD_HOUR, ["2.13:17-22", "73.22:7-18", "18.27:16-20*@+18.28:1-2", "20.4:4-5:4"], ["19.41:6,1"], ["42.22:1-6"]),
            (rd.SIXTH_HOUR, ["2.14:13-15:1", "23.48:1-6", "73.23:7-14"], ["19.83:2,5"], ["43.12:1-8"]),
            (rd.NINTH_HOUR, ["1.24:1-9", "4.20:1-13", "20.1:10-23", "23.59:1-17", "38.11:11-14"], ["19.41:5-6"], ["40.26:3-16"]),
            (rd.ELEVENTH_HOUR, ["23.28:16-29"], ["19.6:2*@+19.69:17"], ["43.12:27-36"]),
        ],
        "eve": [
            (rd.EVE_FIRST_HOUR, ["26.43:5-11"], ["19.69:1,16"], ["43.10:17-21"]),
            (rd.EVE_THIRD_HOUR, ["30.4:4-13"], ["19.55:21,1"], ["41.14:3-11"]),
            (rd.EVE_SIXTH_HOUR, ["30.3:1-11"], ["19.140:1,2"], ["43.12:36-43"]),
            (rd.EVE_NINTH_HOUR, ["26.20:27-33"], ["19.7:1-2"], ["43.10:29-38"]),
            (rd.EVE_ELEVENTH_HOUR, ["24.8:4-9"], ["19.62:7,6"], ["43.12:44-50"]),
        ],
    },
    PASCHA_THURSDAY: {
        "next": PASCHA_FRIDAY,
        "hours": [
            (rd.FIRST_HOUR, ["2.17:8-16", "2.15:22-16:3", "23.58:1-9", "26.18:20-32"], ["19.55:21,12"], ["42.22:7-13"], ["44.1:15-20"]),
            (rd.THIRD_HOUR, ["2.32:30-33:5", "73.24:1-11", "38.9:11-14", "20.30:2-6"], ["19.94:21,23"], ["40.26:17-19"]),
            (rd.SIXTH_HOUR, ["24.7:2-15", "26.20:39-44", "73.12:13-13:1"], ["19.31:18,13"], ["41.14:12-16"]),
            (rd.NINTH_HOUR, ["1.22:1-19", "23.61:1-7", "1.14:17-20", "18.27:2-28:13"], ["19.23:1,2"], ["40.26:17-19"]),
            (rd.ELEVENTH_HOUR, ["23.52:13-53:12", "23.19:19-25", "38.12:11-14*@+38.13:1-9*@+38.14:1-4*@+38.14:6-9"], ["19.50:17,18"], ["43.13:21-30"]),
        ],
        "eve": [
            (rd.EVE_FIRST_HOUR, ["24.8:17-9:6"], ["19.101:1,9"], ["43.13:33-14:25", "43.14:26-15:25", "43.15:26-16:33", "43.17:1-26"]),
            (rd.EVE_THIRD_HOUR, ["26.36:16-23"], ["19.108:1,2"], ["40.26:30-35", "41.14:26-31", "42.22:31-39", "43.18:1,2"]),
            (rd.EVE_SIXTH_HOUR, ["26.22:23-28"], ["19.58:2*@+19.68:21"], ["40.26:36-46", "41.14:32-42", "42.22:40-46", "43.18:3-9"]),
            (rd.EVE_NINTH_HOUR, ["24.9:6-10", "26.21:33-37"], ["19.27:3,4", "19.34:4,5"], ["40.26:47-58", "41.14:43-54", "42.22:47-55", "43.18:10-14"]),
            (rd.EVE_ELEVENTH_HOUR, ["23.27:11-28:15"], ["19.2:1-5"], ["40.26:59-75", "41.14:55-72", "42.22:56-65", "43.18:15-27"]),
        ],
    },
    PASCHA_FRIDAY: {
        "next": PASCHA_SATURDAY,
        "hours": [
            (rd.FIRST_HOUR, ["5.8:19-9:24", "23.1:2-9", "23.2:10-21", "24.22:29-23:6", "23.24:1-13", "72.2:12-22", "18.12:18-13:1", "38.11:11-14", "33.1:16-2:3", "33.7:1-8"], ["19.27:12*@+19.35:11,12,16"], ["40.27:1-14", "41.15:1-5", "42.22:66-23:12", "43.18:28-40"]),
            (rd.THIRD_HOUR, ["1.48:1-19", "23.50:4-9", "23.3:9-15", "23.63:1-7", "30.9:4-6*@+30.9:8-10", "18.29:21-30:10"], ["19.38:17*@+19.22:16"], ["40.27:15-26", "41.15:6-25", "42.23:13-25", "43.19:1-12"]),
            (rd.SIXTH_HOUR, ["4.21:1-9", "23.53:7-12", "23.12:2-13:10", "30.8:9-12"], ["19.38:21,22*@+19.22:17,18,19,8,9"], ["40.27:27-45", "41.15:26-33", "42.23:26-44", "43.19:13-27"], None, "48.6:14-18"),
            (rd.NINTH_HOUR, ["24.11:18-12:13", "38.14:5-11", "29.2:1-3*@+29.2:10-11"], ["19.69:2,3,21"], ["40.27:46-50", "41.15:34-37", "42.23:45-46", "43.19:28-30"], None, "50.2:5-11"),
            (rd.ELEVENTH_HOUR, ["2.12:1-14", "3.23:5-12"], ["19.143:6,7*@+19.31:5"], ["40.27:51-56", "41.15:38-41", "42.23:47-49", "43.19:31-37"]),
            (rd.TWELFTH_HOUR, ["25.3:1-66", "32.1:10-2:8"], ["19.88:6*@+19.23:4*@+19.45:6,8"], ["40.27:57-61", "41.15:42-16:1", "42.23:50-56", "43.19:38-42"]),
        ],
        "eve": [],
    },
}

# --- the decision tree ----------------------------------------------------- #
class DayReadings:
    def __init__(self, title=None, sections=None, period_info=None):
        self.title = title
        self.sections = sections or []
        self.period_info = period_info

    def to_dict(self):
        return {
            "title": self.title,
            "period_info": self.period_info,
            "sections": self.sections,
        }


def _feast_candidates() -> list[dict]:
    """Every feast the resolver can return, in the order it must be tried."""
    return [
        {"feast": CHRISTMAS, "gregorian": (1, 7)},
        {"feast": NATIVITY_PARAMOUN, "validator": "nativity_paramoun"},
        {"feast": ASCENSION, "easter": 39},
        {"feast": PENTECOST, "easter": 49},
        {"feast": THOMAS_SUNDAY, "easter": 7},
        {"feast": LAZARUS_SATURDAY, "easter": -8},
        {"feast": TEMPLE_ENTRANCE, "coptic": (cal.AMSHIR, 8)},
        {"feast": EGYPT_ENTRANCE, "coptic": (cal.BASHANS, 24)},
        {"feast": ANNUNCIATION, "coptic": (cal.BARAMHAT, 29)},
        {"feast": CROSS, "coptic": (cal.BARAMHAT, 10), "spec": "base"},
        {"feast": CROSS, "coptic": (cal.THOUT, 17), "spec": "base"},
        {"feast": CROSS, "coptic": (cal.THOUT, 18), "spec": "cross2"},
        {"feast": CROSS, "coptic": (cal.THOUT, 19), "spec": "cross3"},
        {"feast": FAST_OF_NINEVAH, "easter": -69},
        {"feast": FAST_OF_NINEVAH, "easter": -68},
        {"feast": FAST_OF_NINEVAH, "easter": -67},
        {"feast": JONAS, "easter": -66},
        {"feast": PALM_SUNDAY, "easter": -7},
        {"feast": PASCHA_MONDAY, "easter": -6},
        {"feast": PASCHA_TUESDAY, "easter": -5},
        {"feast": THEOPHANY_PARAMOUN, "coptic": (cal.TOUBAH, 10)},
        {"feast": THEOPHANY, "coptic": (cal.TOUBAH, 11)},
        {"feast": WEDDING_OF_CANA, "coptic": (cal.TOUBAH, 13)},
        {"feast": LENT_PREP_SATURDAY, "easter": -57},
        {"feast": LENT_PREP_SUNDAY, "easter": -56},
        {"feast": PASCHA_WEDNESDAY, "easter": -4},
        {"feast": PASCHA_THURSDAY, "easter": -3},
        {"feast": PASCHA_FRIDAY, "easter": -2},
        {"feast": PASCHA_SATURDAY, "easter": -1},
        {"feast": EASTER, "easter": 0},
        {"feast": NAYROUZ, "coptic": (cal.THOUT, 1)},
        {"feast": CIRCUMCISION, "coptic": (cal.TOUBAH, 6)},
        {"feast": APOSTLES, "coptic": (cal.ABIB, 5)},
        {"feast": TRANSFIGURATION, "coptic": (cal.MISRA, 13)},
        {"feast": ST_MARY_ASSUMPTION, "coptic": (cal.MISRA, 16)},
    ]


def _nativity_paramoun(day: _dt.date, coptic_date) -> bool:
    paramoun = _dt.date(day.year, 1, 6)
    if coptic_date[1] != cal.KIAHK:
        return False
    if paramoun.weekday() == 6:  # Sunday: three days
        return paramoun - _dt.timedelta(days=2) <= day < paramoun
    if paramoun.weekday() == 5:  # Saturday: two days
        return paramoun - _dt.timedelta(days=1) <= day < paramoun
    return day == paramoun


def day_feast(day: _dt.date, coptic_date, easter_diff: int):
    """The feast this day keeps, or None. First match wins, as upstream."""
    for candidate in _feast_candidates():
        if "easter" in candidate and candidate["easter"] == easter_diff:
            return candidate
        if "coptic" in candidate:
            month, day_of_month = candidate["coptic"]
            if coptic_date[1] == month and coptic_date[2] == day_of_month:
                if -8 <= easter_diff <= 0:
                    continue
                return candidate
        if "gregorian" in candidate:
            month, day_of_month = candidate["gregorian"]
            if day.month == month and day.day == day_of_month:
                return candidate
        if "validator" in candidate and _nativity_paramoun(day, coptic_date):
            return candidate
    return None


# --- materialising a spec -------------------------------------------------- #
def _build_sections(builder: rd.ReadingBuilder, specs, coptic_date) -> list:
    sections = []
    month, day_of_month = coptic_date[1], coptic_date[2]
    for spec in specs:
        if spec.kind == "vespers":
            sections.append(
                builder.make_vespers(spec.kwargs["psalm"], spec.kwargs["gospel"], spec.kwargs["prophecy"])
            )
        elif spec.kind == "matins":
            sections.append(
                builder.make_matins(spec.kwargs["psalm"], spec.kwargs["gospel"], spec.kwargs["prophecy"])
            )
        elif spec.kind == "liturgy":
            section = builder.make_liturgy(
                spec.kwargs["pauline"],
                spec.kwargs["catholic"],
                spec.kwargs["acts"],
                spec.kwargs["psalm"],
                spec.kwargs["gospel"],
                month,
                day_of_month,
            )
            for psalm, gospel in spec.kwargs["extra"]:
                section["subsections"].append(builder.make_psalm_and_gospel(psalm, gospel))
            sections.append(section)
    return sections


def _pascha_sections(builder: rd.ReadingBuilder, feast_id: int, coptic_date) -> list:
    spec = PASCHA_SPECS[feast_id]
    sections = []
    for entry in spec["hours"]:
        hour_id, old_testament, psalms, gospels = entry[:4]
        acts_ref = entry[4] if len(entry) > 4 else None
        pauline_ref = entry[5] if len(entry) > 5 else None
        if isinstance(acts_ref, (list, tuple)):
            acts_ref = acts_ref[0] if acts_ref else None
        if isinstance(pauline_ref, (list, tuple)):
            pauline_ref = pauline_ref[0] if pauline_ref else None
        sections.append(
            _build_hour(
                builder, hour_id, old_testament, psalms, gospels, acts_ref, None, pauline_ref
            )
        )
    next_feast_name = builder.snap.feast_name(builder.lang, spec["next"])
    for entry in spec["eve"]:
        hour_id, old_testament, psalms, gospels = entry
        title = "%s %s %s" % (
            builder.snap.section_title(builder.lang, hour_id - 8),
            builder.snap.sentence(builder.lang, 1),
            next_feast_name,
        )
        sections.append(
            _build_hour(builder, hour_id, old_testament, psalms, gospels, None, title=title)
        )
    return sections


def _build_hour(builder, hour_id, old_testament, psalms, gospels, acts_ref, title, pauline_ref=None):
    subsections = []
    if old_testament:
        subsections.append(builder.make_old_testament(old_testament))
    if pauline_ref:
        subsections.append(
            {
                "type": rd.SUB_PAULINE,
                "title": builder.snap.reading_meta(builder.lang, rd.PAULINE, rd.META_TITLE),
                "introduction": None,
                "readings": [builder.make_pauline(pauline_ref)],
            }
        )
    if acts_ref:
        subsections.append(
            {
                "type": rd.SUB_ACTS,
                "title": builder.snap.reading_meta(builder.lang, rd.ACTS, rd.META_TITLE),
                "introduction": None,
                "readings": [builder.make_acts(acts_ref)],
            }
        )
    if psalms or gospels:
        if len(psalms) > 1 or len(gospels) > 1:
            subsections.append(builder.make_psalms_and_gospels(psalms, gospels))
        elif psalms:
            subsections.append(
                builder.make_psalm_and_gospel(psalms[0], gospels[0], joyous=False)
            )
        else:
            subsections.append(
                builder.make_psalm_and_gospel(None, gospels[0], joyous=False)
            )
    section = builder.make_section(hour_id, subsections)
    if title:
        section["title"] = title
    return section


# --- the entry point ------------------------------------------------------- #
def readings_for_day(snapshot, day: _dt.date, lang: str) -> DayReadings:
    """Readings for one Gregorian date in one language."""
    builder = rd.ReadingBuilder(snapshot, lang)
    coptic_date = cal.to_coptic(day)
    month, day_of_month = coptic_date[1], coptic_date[2]
    pascha = cal.easter(day.year)
    easter_diff = (day - pascha).days
    # .NET's DayOfWeek counts Sunday as 0; the lectionary tables are keyed that
    # way, so convert from Python's Monday=0.
    weekday = day.weekday()
    dotnet_weekday = (weekday + 1) % 7

    # 1. special cases
    kiahk = _kiahk_special_case(snapshot, builder, day, coptic_date)
    if kiahk is not None:
        return kiahk
    theophany = _theophany_eve(snapshot, builder, day, coptic_date)
    if theophany is not None:
        return theophany

    # 2. feasts
    feast = day_feast(day, coptic_date, easter_diff)
    if feast is not None:
        feast_id = feast["feast"]
        if feast_id in PASCHA_SPECS:
            return DayReadings(
                title=snapshot.feast_name(lang, feast_id),
                sections=_pascha_sections(builder, feast_id, coptic_date),
            )
        spec_key = feast.get("spec")
        if feast_id == CROSS:
            specs = CROSS_SPECS[spec_key]
        elif feast_id == FAST_OF_NINEVAH:
            specs = NINEVAH_SPECS[feast["easter"]]
        elif feast_id == NAYROUZ:
            return _annual_day(snapshot, builder, (cal.coptic_year_of(day), cal.THOUT, 1), lang, feast_id)
        elif feast_id == THEOPHANY:
            return _annual_day(snapshot, builder, (cal.coptic_year_of(day), cal.TOUBAH, 11), lang, feast_id)
        elif feast_id == WEDDING_OF_CANA:
            return _annual_day(snapshot, builder, (cal.coptic_year_of(day), cal.TOUBAH, 13), lang, feast_id)
        elif feast_id == NATIVITY_PARAMOUN:
            year = cal.coptic_year_of(day)
            annual_key = "%d.%d" % (cal.KIAHK, 28)
            return _annual_day_by_key(snapshot, builder, annual_key, lang, feast_id)
        elif feast_id in FEAST_SPECS:
            specs = FEAST_SPECS[feast_id]
        else:
            specs = None

        if specs is not None:
            return DayReadings(
                title=snapshot.feast_name(lang, feast_id),
                sections=_build_sections(builder, specs, coptic_date),
            )

    # 3. Great Lent
    lent_start, lent_end = cal.great_lent_period(day.year)
    if lent_start <= day <= lent_end:
        week = (day - lent_start).days // 7 + 1
        row = snapshot.lectionary["great_lent"].get("%d.%d" % (week, dotnet_weekday))
        if row:
            return _from_row(snapshot, builder, row, lang, feast, None, month, day_of_month)

    # 4. Pentecost
    elif 0 < easter_diff <= 49:
        week = easter_diff // 7 + 1 - (1 if weekday == 6 else 0)
        row = snapshot.lectionary["pentecost"].get("%d.%d" % (week, dotnet_weekday))
        if row:
            return _from_row(snapshot, builder, row, lang, feast, None, month, day_of_month)

    # 5. the 29th of the month on a Sunday
    elif (
        day_of_month == 29
        and weekday == 6
        and month not in (cal.AMSHIR, cal.TOUBAH)
    ):
        return DayReadings(sections=_build_sections(builder, TWENTY_NINTH_SPEC, coptic_date))

    # 6. Sunday table or annual table
    if weekday == 6:
        sundays = cal.sundays_elapsed_in_month(coptic_date)
        row = snapshot.lectionary["sunday"].get("%d.%d" % (month, sundays))
        period_info = "%d %s" % (sundays, "الأحد" if lang == "ar" else "Sunday")
    else:
        row = snapshot.lectionary["annual"].get("%d.%d" % (month, day_of_month))
        period_info = None
    if not row:
        return None
    return _from_row(snapshot, builder, row, lang, feast, period_info, month, day_of_month)


def _from_row(snapshot, builder, row, lang, feast, period_info, coptic_month, coptic_day):
    """Build the three usual sections (vespers, matins, liturgy) from a table row."""
    sections = []
    if row.get("V_Psalm_Ref"):
        sections.append(builder.make_vespers(row["V_Psalm_Ref"], row["V_Gospel_Ref"]))
    sections.append(
        builder.make_matins(row["M_Psalm_Ref"], row["M_Gospel_Ref"], row.get("Prophecy"))
    )
    sections.append(
        builder.make_liturgy(
            row["P_Gospel_Ref"],
            row["C_Gospel_Ref"],
            row["X_Gospel_Ref"],
            row["L_Psalm_Ref"],
            row["L_Gospel_Ref"],
            coptic_month,
            coptic_day,
        )
    )
    title = snapshot.feast_name(lang, feast["feast"]) if feast else None
    return DayReadings(title=title, sections=sections, period_info=period_info)


def _annual_day(snapshot, builder, coptic_date, lang, feast_id):
    """Readings from the annual table for a fixed Coptic day."""
    year, month, day_of_month = coptic_date
    return _annual_day_by_key(
        snapshot, builder, "%d.%d" % (month, day_of_month), lang, feast_id, month, day_of_month
    )


def _annual_day_by_key(snapshot, builder, key, lang, feast_id, month=None, day_of_month=None):
    row = snapshot.lectionary["annual"].get(key)
    if not row:
        return None
    if month is None:
        month, day_of_month = (int(part) for part in key.split("."))
    feast = {"feast": feast_id} if feast_id is not None else None
    return _from_row(snapshot, builder, row, lang, feast, None, month, day_of_month)


def _kiahk_special_case(snapshot, builder, day, coptic_date):
    year, month, day_of_month = coptic_date
    if month == cal.KIAHK and day.weekday() == 6 and day_of_month == 30:
        return _annual_day(snapshot, builder, (year, cal.KIAHK, 30), builder.lang, None)
    if (
        month == cal.KIAHK
        and day_of_month == 29
        and cal.to_coptic(_dt.date(day.year, 1, 7))[2] == 28
    ):
        return _annual_day(snapshot, builder, (year, cal.KIAHK, 29), builder.lang, None)
    paramoun = _dt.date(day.year + 1, 1, 6)
    if day.month != 1 and paramoun.weekday() == 6 and day.weekday() == 6:
        sundays = cal.sundays_elapsed_in_month(coptic_date)
        if month == cal.HATOUR and cal.is_last_sunday_of_month(coptic_date):
            row = snapshot.lectionary["sunday"].get("%d.1" % cal.KIAHK)
            if row:
                return _from_row(snapshot, builder, row, builder.lang, None, None, month, day_of_month)
        elif month == cal.KIAHK:
            row = snapshot.lectionary["sunday"].get("%d.%d" % (cal.KIAHK, sundays + 1))
            if row:
                return _from_row(snapshot, builder, row, builder.lang, None, None, month, day_of_month)
    return None


def _theophany_eve(snapshot, builder, day, coptic_date):
    year, month, day_of_month = coptic_date
    if month != cal.TOUBAH:
        return None
    theophany_day = cal.to_gregorian(year, cal.TOUBAH, 11)
    dow = theophany_day.weekday()
    is_paramoun = False
    if dow == 0 and ((day.weekday() == 4 and day_of_month == 8) or (day.weekday() == 5 and day_of_month == 9)):
        is_paramoun = True
    elif dow == 6 and day.weekday() == 4 and day_of_month == 9:
        is_paramoun = True
    if not is_paramoun:
        return None
    return DayReadings(
        title=snapshot.feast_name(builder.lang, THEOPHANY_PARAMOUN),
        sections=_build_sections(builder, FEAST_SPECS[THEOPHANY_PARAMOUN], coptic_date),
    )


def day_title(snapshot, day: _dt.date, lang: str) -> str | None:
    """The occasion name a day carries, if any (used by the calendar pages).

    Only feasts are titled here, matching what the live site lists: a long fast
    is not repeated on every one of its days.
    """
    coptic_date = cal.to_coptic(day)
    feast = day_feast(day, coptic_date, (day - cal.easter(day.year)).days)
    if feast is None:
        return None
    name = snapshot.feast_name(lang, feast["feast"])
    return name or None
