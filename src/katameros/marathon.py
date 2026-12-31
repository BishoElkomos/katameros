# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
"""The reading marathon: a plan page over the Bible this site already carries.

The page is one HTML file with its own script.  It asks nothing of the reader:
no account, no e-mail, no name, no number.  Progress lives in the browser's
localStorage, so it stays on the device and the site never learns who read
what.

Four ready plans and a free one:

* ``canon``  the books in the order the printed Bible puts them;
* ``nt``     the New Testament first, then the Old;
* ``chrono`` the story in rough historical order, then the prophets by period,
             then the writings, then the New Testament;
* ``theme``  whole books grouped by subject, read theme by theme;
* ``free``   whatever books the reader ticks, in the order chosen.

Only the text of this site is used: the Arabic Van Dyck edition in
``data/bible.json.gz``.  Nothing is copied from another reading site, and the
page carries no commentary, no explanation of the text and no modern
translation that is not public domain.
"""

from __future__ import annotations

import datetime as _dt
import json

from . import bible as bib
from . import render

PATH = "/marathon/"

#: The books of the Arabic Protestant canon, in printed order.
CANON_OLD = [
    "genesis", "exodus", "leviticus", "numbers", "deuteronomy", "joshua",
    "judges", "ruth", "1-samuel", "2-samuel", "1-kings", "2-kings",
    "1-chronicles", "2-chronicles", "ezra", "nehemiah", "esther", "job",
    "psalms", "proverbs", "ecclesiastes", "song-of-songs", "isaiah",
    "jeremiah", "lamentations", "ezekiel", "daniel", "hosea", "joel", "amos",
    "obadiah", "jonah", "micah", "nahum", "habakkuk", "zephaniah", "haggai",
    "zechariah", "malachi",
]
CANON_NEW = [
    "matthew", "mark", "luke", "john", "acts", "romans", "1-corinthians",
    "2-corinthians", "galatians", "ephesians", "philippians", "colossians",
    "1-thessalonians", "2-thessalonians", "1-timothy", "2-timothy", "titus",
    "philemon", "hebrews", "james", "1-peter", "2-peter", "1-john", "2-john",
    "3-john", "jude", "revelation",
]
#: The deuterocanonical books, offered as an addition and never mixed in.
DEUT = [
    "tobit", "judith", "esther-rest", "psalm-151", "wisdom", "sirach",
    "baruch", "daniel-rest", "1-maccabees", "2-maccabees",
]

#: Rough historical order: the story first, then the prophets by their period,
#: then the writings, then the New Testament.  The page says it is an
#: approximation, because the exact date of every book is a matter of study.
CHRONO = (
    [
        "genesis", "exodus", "leviticus", "numbers", "deuteronomy", "joshua",
        "judges", "ruth", "1-samuel", "2-samuel", "1-kings", "2-kings",
        "1-chronicles", "2-chronicles", "ezra", "nehemiah", "esther",
    ]
    + [
        "obadiah", "joel", "jonah", "amos", "hosea", "micah", "isaiah",
        "nahum", "zephaniah", "habakkuk", "jeremiah", "lamentations",
        "ezekiel", "daniel", "haggai", "zechariah", "malachi",
    ]
    + ["job", "psalms", "proverbs", "ecclesiastes", "song-of-songs"]
    + CANON_NEW
)

#: Whole books grouped by subject, read theme by theme.
THEMES = [
    ("البداية والقصة", [
        "genesis", "exodus", "leviticus", "numbers", "deuteronomy", "joshua",
        "judges", "ruth", "1-samuel", "2-samuel", "1-kings", "2-kings",
        "1-chronicles", "2-chronicles", "ezra", "nehemiah", "esther",
    ]),
    ("الصلاة والحكمة", ["psalms", "job", "proverbs", "ecclesiastes", "song-of-songs"]),
    ("الأنبياء والرجاء", [
        "isaiah", "jeremiah", "lamentations", "ezekiel", "daniel", "hosea",
        "joel", "amos", "obadiah", "jonah", "micah", "nahum", "habakkuk",
        "zephaniah", "haggai", "zechariah", "malachi",
    ]),
    ("المسيح والشهادة", ["matthew", "mark", "luke", "john", "acts"]),
    ("الإيمان والحياة", [
        "romans", "1-corinthians", "2-corinthians", "galatians", "ephesians",
        "philippians", "colossians", "1-thessalonians", "2-thessalonians",
        "1-timothy", "2-timothy", "titus", "philemon", "hebrews", "james",
        "1-peter", "2-peter", "1-john", "2-john", "3-john", "jude",
    ]),
    ("الرجاء الأخير", ["revelation"]),
]

#: Verses for the day's memorisation.  Only references live here; the text is
#: read from the site's own edition at build time, so nothing is retyped.
VERSE_REFS = [
    ("john", 3, 16), ("psalms", 23, 1), ("genesis", 1, 1), ("matthew", 5, 3),
    ("matthew", 6, 33), ("john", 14, 6), ("romans", 8, 28), ("philippians", 4, 13),
    ("psalms", 119, 105), ("proverbs", 3, 5), ("isaiah", 40, 31),
    ("jeremiah", 29, 11), ("joshua", 1, 9), ("1-corinthians", 13, 4),
    ("1-corinthians", 13, 13), ("galatians", 5, 22), ("ephesians", 2, 8),
    ("hebrews", 11, 1), ("james", 1, 22), ("1-peter", 5, 7), ("1-john", 4, 8),
    ("revelation", 21, 4), ("matthew", 11, 28), ("john", 8, 32),
    ("psalms", 46, 1), ("psalms", 27, 1), ("isaiah", 41, 10),
    ("lamentations", 3, 22), ("micah", 6, 8), ("matthew", 22, 37),
    ("mark", 12, 31), ("luke", 6, 31), ("john", 1, 1), ("acts", 1, 8),
    ("romans", 12, 2), ("2-timothy", 3, 16), ("titus", 2, 11),
    ("hebrews", 4, 12), ("james", 4, 8), ("1-john", 1, 9), ("psalms", 51, 10),
    ("proverbs", 15, 1), ("ecclesiastes", 3, 1), ("deuteronomy", 6, 5),
    ("exodus", 20, 12), ("numbers", 6, 24), ("1-samuel", 16, 7),
    ("2-chronicles", 7, 14), ("job", 19, 25), ("isaiah", 53, 5),
    ("zephaniah", 3, 17), ("matthew", 28, 19), ("luke", 2, 14), ("john", 15, 5),
    ("romans", 5, 8), ("1-corinthians", 10, 13), ("2-corinthians", 5, 17),
    ("ephesians", 6, 11), ("colossians", 3, 23), ("1-thessalonians", 5, 16),
    ("2-thessalonians", 3, 3), ("1-timothy", 4, 12), ("2-timothy", 1, 7),
    ("hebrews", 13, 8), ("1-peter", 2, 9), ("2-peter", 3, 9), ("1-john", 3, 1),
    ("jude", 1, 24), ("revelation", 3, 20),
]


# --------------------------------------------------------------------------- #
# the data the page carries
# --------------------------------------------------------------------------- #
def _book_rows() -> list:
    """Every book with its Arabic name, its group and its chapter count."""
    rows = []
    for item in bib.books():
        rows.append(
            {
                "id": item["id"],
                "n": item["name_ar"],
                "g": item["group"],
                "c": len(item["chapters"]),
            }
        )
    return rows


def _verses() -> list:
    """The memorisation verses, with the text this site already publishes."""
    rows = []
    for book_id, chapter, verse in VERSE_REFS:
        item = bib.book(book_id)
        if item is None or not 1 <= chapter <= len(item["chapters"]):
            continue
        text = ""
        for number, value in item["chapters"][chapter - 1]:
            if number == verse and value:
                text = value
                break
        if not text:
            continue
        label = "المزمور" if book_id == "psalms" else ""
        reference = "%s %d:%d" % (item["name_ar"], chapter, verse)
        if label:
            reference = "المزمور %d:%d" % (chapter, verse)
        rows.append({"r": reference, "t": text})
    return rows


def payload() -> dict:
    """Everything the page's script needs, as one JSON object."""
    return {
        "books": _book_rows(),
        "plans": {
            "canon": {"o": CANON_OLD + CANON_NEW},
            "nt": {"o": CANON_NEW + CANON_OLD},
            "chrono": {"o": CHRONO},
            "theme": {"groups": [{"t": title, "o": ids} for title, ids in THEMES]},
        },
        "deut": DEUT,
        "verses": _verses(),
    }


# --------------------------------------------------------------------------- #
# the page
# --------------------------------------------------------------------------- #
SCRIPT = r"""
(function () {
  var DATA = JSON.parse(document.getElementById('m-data').textContent);
  var KEY = 'katameros:marathon:v1';
  var BY = {};
  DATA.books.forEach(function (b) { BY[b.id] = b; });

  var root = document.documentElement;
  var $ = function (id) { return document.getElementById(id); };

  function load() {
    var fallback = { plan: 'canon', cpd: 3, start: today(), deut: false, free: [], ntFirst: false, done: {}, streak: { last: '', n: 0 } };
    try {
      var raw = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!raw) return fallback;
      Object.keys(fallback).forEach(function (k) { if (raw[k] === undefined) raw[k] = fallback[k]; });
      if (!raw.done || typeof raw.done !== 'object') raw.done = {};
      if (!raw.streak || typeof raw.streak !== 'object') raw.streak = { last: '', n: 0 };
      return raw;
    } catch (e) { return fallback; }
  }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
  }

  function today() {
    var now = new Date();
    var m = String(now.getMonth() + 1), d = String(now.getDate());
    return now.getFullYear() + '-' + (m.length < 2 ? '0' + m : m) + '-' + (d.length < 2 ? '0' + d : d);
  }

  function dayNumber(text) {
    var parts = String(text || '').split('-');
    if (parts.length !== 3) return 0;
    var stamp = Date.UTC(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return Math.floor(stamp / 86400000);
  }

  var state = load();

  function arabicDigits(value) {
    return String(value).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[Number(d)]; });
  }

  function orderOf(plan) {
    if (plan === 'theme') {
      var out = [];
      DATA.plans.theme.groups.forEach(function (g) { out = out.concat(g.o); });
      return out;
    }
    return (DATA.plans[plan] || DATA.plans.canon).o.slice();
  }

  function booksForPlan() {
    var ids;
    if (state.plan === 'free') {
      ids = state.free.slice();
      if (state.ntFirst) {
        var nt = ids.filter(function (id) { return BY[id] && BY[id].g === 'new'; });
        var rest = ids.filter(function (id) { return !BY[id] || BY[id].g !== 'new'; });
        ids = nt.concat(rest);
      }
    } else {
      ids = orderOf(state.plan);
      if (state.deut) ids = ids.concat(DATA.deut);
    }
    return ids.filter(function (id) { return BY[id]; });
  }

  function sequence() {
    var out = [];
    booksForPlan().forEach(function (id) {
      var book = BY[id];
      for (var c = 1; c <= book.c; c++) out.push(id + '.' + c);
    });
    return out;
  }

  var seq = sequence();
  var total = seq.length;

  function doneCount() {
    var n = 0;
    for (var i = 0; i < seq.length; i++) if (state.done[seq[i]]) n++;
    return n;
  }

  function doneInPlanAll() {
    // a chapter read in another plan still counts towards a badge
    return Object.keys(state.done).length;
  }

  function label(key) {
    var parts = key.split('.');
    var book = BY[parts[0]];
    if (!book) return key;
    var number = Number(parts[1]);
    var name = book.id === 'psalms' ? 'المزمور ' + arabicDigits(number) : book.n + ' ' + arabicDigits(number);
    return name;
  }

  function href(key) {
    var parts = key.split('.');
    return '/bible/' + parts[0] + '/' + parts[1];
  }

  // ---- progress, streak, badges -------------------------------------------
  function markChapter(key, on) {
    if (on) {
      state.done[key] = 1;
      var now = today();
      if (state.streak.last !== now) {
        var gap = dayNumber(now) - dayNumber(state.streak.last);
        state.streak.n = (state.streak.last && gap === 1) ? state.streak.n + 1 : 1;
        state.streak.last = now;
      }
    } else {
      delete state.done[key];
    }
    save();
    paint();
  }

  function badgeList() {
    var read = doneInPlanAll();
    var percent = total ? Math.round(doneCount() * 100 / total) : 0;
    var ntAll = DATA.plans.nt.o.filter(function (id) { return BY[id].g === 'new'; });
    var ntDone = ntAll.every(function (id) {
      for (var c = 1; c <= BY[id].c; c++) if (!state.done[id + '.' + c]) return false;
      return true;
    });
    return [
      ['أول إصحاح', read >= 1],
      ['١٠ إصحاحات', read >= 10],
      ['١٠٠ إصحاح', read >= 100],
      ['٥٠٠ إصحاح', read >= 500],
      ['ربع الخطة', percent >= 25],
      ['نص الخطة', percent >= 50],
      ['الخطة كاملة', total > 0 && doneCount() === total],
      ['٧ أيام متصلة', state.streak.n >= 7],
      ['٣٠ يوم متصل', state.streak.n >= 30],
      ['العهد الجديد كامل', ntDone]
    ];
  }

  function fmtPercent(value) {
    if (value > 0 && value < 10) {
      var small = Math.round(value * 10) / 10;
      return arabicDigits(String(small)).replace('.', '٫');
    }
    return arabicDigits(Math.round(value));
  }

  function paint() {
    var done = doneCount();
    var percent = total ? Math.round(done * 100 / total) : 0;
    var exact = total ? done * 100 / total : 0;
    var perDay = Number(state.cpd) || 1;
    var days = Math.ceil(total / perDay);

    $('m-total').textContent = arabicDigits(total);
    $('m-done').textContent = arabicDigits(done);
    $('m-bar').style.width = percent + '%';
    $('m-bar').parentNode.setAttribute('aria-valuenow', String(percent));
    $('m-percent').textContent = fmtPercent(exact) + '٪';
    $('m-streak').textContent = arabicDigits(state.streak.n);
    $('m-flame').className = 'm-flame' + (state.streak.n > 0 ? ' lit' : '');

    var finish = '';
    if (days) {
      var startStamp = dayNumber(state.start) + (days - 1);
      var date = new Date(startStamp * 86400000);
      finish = 'بمعدل ' + arabicDigits(perDay) + ' في اليوم تخلص في ' + arabicDigits(days) + ' يوم، يعني حوالي ' +
        arabicDigits(date.getUTCDate()) + ' ' + ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'][date.getUTCMonth()] + ' ' + arabicDigits(date.getUTCFullYear()) + '.';
    }
    $('m-eta').textContent = 'المجموع ' + arabicDigits(total) + ' إصحاح. ' + finish;

    // today's portion
    var list = $('m-today-list');
    list.innerHTML = '';
    var index = dayNumber(today()) - dayNumber(state.start);
    if (index < 0) {
      list.innerHTML = '<p class="m-empty">الخطة بتبدأ ' + arabicDigits(state.start) + '. لو عايز تبدأ النهارده، غيّر تاريخ البداية فوق.</p>';
    } else if (!total) {
      list.innerHTML = '<p class="m-empty">اختار أسفار الخطة الحرة الأول.</p>';
    } else if (index * perDay >= total) {
      list.innerHTML = '<p class="m-empty">وصلت لآخر الخطة. لو حابب تعيدها، غيّر تاريخ البداية.</p>';
    } else {
      var from = index * perDay;
      var portion = seq.slice(from, from + perDay);
      var heading = document.createElement('p');
      heading.className = 'm-today-count';
      heading.textContent = 'يوم ' + arabicDigits(index + 1) + ' من ' + arabicDigits(days) + ' — ' + arabicDigits(portion.length) + ' إصحاح';
      list.appendChild(heading);
      portion.forEach(function (key) {
        var row = document.createElement('div');
        row.className = 'm-row' + (state.done[key] ? ' is-done' : '');
        var box = document.createElement('input');
        box.type = 'checkbox';
        box.checked = !!state.done[key];
        box.id = 'm-c-' + key;
        box.addEventListener('change', function () { markChapter(key, box.checked); });
        var link = document.createElement('a');
        link.href = href(key);
        link.textContent = label(key);
        var lab = document.createElement('label');
        lab.setAttribute('for', box.id);
        lab.appendChild(link);
        row.appendChild(box);
        row.appendChild(lab);
        list.appendChild(row);
      });
      var all = document.createElement('button');
      all.type = 'button';
      all.className = 'm-btn';
      all.textContent = 'علّم قراية النهارده كلها';
      all.addEventListener('click', function () {
        portion.forEach(function (key) { if (!state.done[key]) { state.done[key] = 1; } });
        var now = today();
        if (state.streak.last !== now) {
          var gap = dayNumber(now) - dayNumber(state.streak.last);
          state.streak.n = (state.streak.last && gap === 1) ? state.streak.n + 1 : 1;
          state.streak.last = now;
        }
        save();
        paint();
      });
      list.appendChild(all);
    }

    // badges
    var wrap = $('m-badges');
    wrap.innerHTML = '';
    var badges = badgeList();
    var earned = 0;
    badges.forEach(function (pair) {
      if (pair[1]) earned++;
      var span = document.createElement('span');
      span.className = 'm-badge' + (pair[1] ? ' got' : '');
      span.textContent = pair[0];
      wrap.appendChild(span);
    });
    $('m-badge-count').textContent = arabicDigits(earned) + ' من ' + arabicDigits(badges.length);
  }

  // ---- the verse of the day ----------------------------------------------
  function normalise(text) {
    return String(text || '')
      .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/ة/g, 'ه')
      .replace(/[^\u0621-\u064A]/g, '')
      .trim();
  }

  function paintVerse() {
    var verses = DATA.verses || [];
    if (!verses.length) return;
    var pick = verses[dayNumber(today()) % verses.length];
    $('m-verse-text').textContent = pick.t;
    $('m-verse-ref').textContent = pick.r;
    var words = pick.t.split(/\s+/).filter(function (w) { return normalise(w).length > 3; });
    if (!words.length) words = pick.t.split(/\s+/);
    var target = words.reduce(function (a, b) { return normalise(b).length > normalise(a).length ? b : a; }, words[0]);
    var core = target.replace(/^[^\u0621-\u064A]+|[^\u0621-\u064A]+$/g, '') || target;
    var hidden = pick.t.replace(core, '⬜⬜⬜');
    $('m-quiz-text').textContent = hidden;
    var answer = normalise(core);
    $('m-answer').value = '';
    $('m-quiz-result').textContent = '';
    // The full verse is what the reader memorises, so it is on the page. While
    // the question is open it leaves the page: nothing in the rendered document
    // gives the missing word away.
    $('m-quiz').hidden = true;
    $('m-test').hidden = false;
    $('m-test').onclick = function () {
      $('m-verse-text').textContent = '';
      $('m-quiz').hidden = false;
      $('m-test').hidden = true;
    };
    $('m-check').onclick = function () {
      var given = normalise($('m-answer').value);
      if (!given) { $('m-quiz-result').textContent = 'اكتب الكلمة الأول.'; return; }
      $('m-quiz-result').textContent = given === answer ? 'صح ✓' : 'مش هي. جرّب تاني أو ورّيني الإجابة.';
      $('m-quiz-result').className = 'm-result' + (given === answer ? ' ok' : '');
    };
    $('m-reveal').onclick = function () {
      $('m-verse-text').textContent = pick.t;
      $('m-quiz-text').textContent = pick.t;
      $('m-quiz-result').textContent = 'الكلمة: ' + core;
      $('m-quiz-result').className = 'm-result';
    };
  }

  // ---- the controls -------------------------------------------------------
  function syncControls() {
    Array.prototype.forEach.call(document.querySelectorAll('input[name="m-plan"]'), function (radio) {
      radio.checked = radio.value === state.plan;
    });
    $('m-deut').checked = !!state.deut;
    $('m-deut').disabled = state.plan === 'free';
    $('m-start').value = state.start;
    $('m-cpd').value = String(state.cpd);
    $('m-free').hidden = state.plan !== 'free';
    $('m-ntfirst').checked = !!state.ntFirst;
    Array.prototype.forEach.call(document.querySelectorAll('input[name="m-book"]'), function (box) {
      box.checked = state.free.indexOf(box.value) >= 0;
    });
  }

  function rebuild() {
    seq = sequence();
    total = seq.length;
    save();
    paint();
  }

  Array.prototype.forEach.call(document.querySelectorAll('input[name="m-plan"]'), function (radio) {
    radio.addEventListener('change', function () {
      if (!radio.checked) return;
      state.plan = radio.value;
      if (state.plan === 'free' && !state.free.length) {
        state.free = DATA.plans.canon.o.slice();
      }
      syncControls();
      rebuild();
    });
  });

  $('m-deut').addEventListener('change', function () { state.deut = $('m-deut').checked; rebuild(); });
  $('m-ntfirst').addEventListener('change', function () { state.ntFirst = $('m-ntfirst').checked; rebuild(); });
  $('m-start').addEventListener('change', function () {
    state.start = $('m-start').value || today();
    rebuild();
  });
  $('m-cpd').addEventListener('change', function () { state.cpd = Number($('m-cpd').value) || 1; rebuild(); });
  Array.prototype.forEach.call(document.querySelectorAll('input[name="m-book"]'), function (box) {
    box.addEventListener('change', function () {
      var id = box.value;
      var at = state.free.indexOf(id);
      if (box.checked && at < 0) state.free.push(id);
      if (!box.checked && at >= 0) state.free.splice(at, 1);
      rebuild();
    });
  });
  $('m-free-all').addEventListener('click', function () {
    state.free = DATA.plans.canon.o.concat(DATA.deut);
    syncControls();
    rebuild();
  });
  $('m-free-none').addEventListener('click', function () {
    state.free = [];
    syncControls();
    rebuild();
  });
  $('m-reset').addEventListener('click', function () {
    if (!confirm('هيتشال كل التقدم المحفوظ في المتصفح. متأكد؟')) return;
    state.done = {};
    state.streak = { last: '', n: 0 };
    save();
    paint();
  });

  // ---- theme and text size -----------------------------------------------
  function setTheme(dark) {
    root.classList.toggle('m-dark', dark);
    root.classList.toggle('m-light', !dark);
    try { localStorage.setItem('katameros:marathon:dark', dark ? '1' : '0'); } catch (e) {}
    $('m-theme').textContent = dark ? 'وضع نهاري' : 'وضع ليلي';
    $('m-theme').setAttribute('aria-pressed', dark ? 'true' : 'false');
  }
  function setSize(step) {
    root.classList.remove('m-fs-1', 'm-fs-2', 'm-fs-3');
    if (step > 0) root.classList.add('m-fs-' + step);
    try { localStorage.setItem('katameros:marathon:size', String(step)); } catch (e) {}
  }

  var savedTheme = '0', savedSize = '0';
  try {
    savedTheme = localStorage.getItem('katameros:marathon:dark') || '0';
    savedSize = localStorage.getItem('katameros:marathon:size') || '0';
  } catch (e) {}
  setTheme(savedTheme === '1');
  setSize(Number(savedSize) || 0);

  $('m-theme').addEventListener('click', function () { setTheme(!root.classList.contains('m-dark')); });
  $('m-smaller').addEventListener('click', function () { setSize(1); });
  $('m-bigger').addEventListener('click', function () { setSize(3); });
  $('m-normal').addEventListener('click', function () { setSize(0); });

  // A daily nudge that follows the plan: if the reminder time comes round and
  // today's portion is not marked done, the device says so. The same stored
  // time as the day page, so the reader sets it once.
  var remind = $('m-remind');
  remind.value = localStorage.getItem('katameros:reminder') || '17:00';
  remind.addEventListener('change', function () {
    try { localStorage.setItem('katameros:reminder', remind.value); } catch (e) {}
    if (window.Notification && Notification.permission === 'default') Notification.requestPermission();
  });

  function scheduleReminder() {
    if (!window.Notification || Notification.permission !== 'granted') return;
    var parts = (localStorage.getItem('katameros:reminder') || '17:00').split(':');
    var now = new Date();
    var target = new Date(now.getFullYear(), now.getMonth(), now.getDate(),
                          Number(parts[0]), Number(parts[1]), 0, 0);
    var wait = target - now;
    if (wait <= 0 || wait > 12 * 60 * 60 * 1000) return;
    setTimeout(function () {
      var index = dayNumber(today()) - dayNumber(state.start);
      var perDay = Number(state.cpd) || 1;
      var from = index * perDay;
      if (from < 0 || from >= seq.length) return;
      var left = seq.slice(from, from + perDay).filter(function (key) { return !state.done[key]; });
      if (!left.length) return;
      new Notification('ماراثون القراءة', {
        body: 'قراية النهارده لسه مستنياك: ' + arabicDigits(left.length) + ' إصحاح',
        icon: '/assets/icon-192.png'
      });
    }, wait);
  }

  syncControls();
  paint();
  paintVerse();
  scheduleReminder();
})();
"""


def _plan_card(value: str, title: str, description: str, checked: bool = False) -> str:
    return (
        '<label class="m-plan">'
        '<input type="radio" name="m-plan" value="%s"%s/>'
        "<b>%s</b><span>%s</span>"
        "</label>" % (value, " checked" if checked else "", title, description)
    )


def body() -> str:
    data = payload()
    chapters = {row["id"]: row["c"] for row in data["books"]}
    canon_total = sum(chapters.get(book_id, 0) for book_id in CANON_OLD + CANON_NEW)
    nt_total = sum(chapters.get(book_id, 0) for book_id in CANON_NEW)
    deut_total = sum(chapters.get(book_id, 0) for book_id in DEUT)

    parts = []
    parts.append('<div class="marathon">')
    parts.append('<section class="page-head">')
    parts.append('<p class="eyebrow"><a href="/">القطمارس</a> · أداة قراءة</p>')
    parts.append("<h1>ماراثون القراءة</h1>")
    parts.append(
        '<p class="lead">خطة تقرأ بيها الكتاب المقدس كله أو جزء منه، على مهلك وبالترتيب اللي تختاره. '
        "الأداة دي جزء من موقع القطمارس، مش برنامج تابع لإيبارشية ولا لكنيسة. "
        "مفيش تسجيل ولا حساب ولا بيانات بتطلب منك: كل حاجة بتتحفظ في المتصفح بتاعك، ومحدش غيرك بيشوفها.</p>"
    )
    parts.append("</section>")

    parts.append('<div class="m-toolbar">')
    parts.append('<button type="button" class="m-btn" id="m-theme" aria-pressed="false">وضع ليلي</button>')
    parts.append('<span class="m-size"><button type="button" class="m-btn" id="m-smaller" aria-label="خط أصغر">أ−</button>')
    parts.append('<button type="button" class="m-btn" id="m-normal">خط عادي</button>')
    parts.append('<button type="button" class="m-btn" id="m-bigger" aria-label="خط أكبر">أ+</button></span>')
    parts.append('<button type="button" class="m-btn m-quiet" id="m-reset">مسح التقدم</button>')
    parts.append("</div>")

    # plan picker
    parts.append('<section class="m-block">')
    parts.append("<h2>١. اختار الخطة</h2>")
    parts.append('<div class="m-plans">')
    parts.append(
        _plan_card(
            "canon",
            "الترتيب كما هو",
            "التكوين ← الرؤيا، %d سفر، %s إصحاح" % (len(CANON_OLD) + len(CANON_NEW), render.digits(canon_total, "ar")),
            checked=True,
        )
    )
    parts.append(
        _plan_card(
            "nt",
            "العهد الجديد الأول",
            "٢٧ سفر، %s إصحاح، وبعدهم العهد القديم" % render.digits(nt_total, "ar"),
        )
    )
    parts.append(_plan_card("chrono", "تاريخي", "القصة بترتيبها الزمني التقريبي، وبعدها الأنبياء والحكمة والعهد الجديد"))
    parts.append(_plan_card("theme", "موضوعي", "الأسفار مجموعة بالموضوع: قصة، صلاة وحكمة، أنبياء، المسيح، رسائل، رجاء"))
    parts.append(_plan_card("free", "خطة حرة", "تختار الأسفار بنفسك، وتحدد تبدأ منين وكام إصحاح في اليوم"))
    parts.append("</div>")
    parts.append(
        '<label class="m-check"><input type="checkbox" id="m-deut"/> '
        "ضيف الأسفار القانونية الثانية في آخر الخطة (%s سفر، %s إصحاح)</label>"
        % (render.digits(len(DEUT), "ar"), render.digits(deut_total, "ar"))
    )
    parts.append("</section>")

    # free plan
    parts.append('<section class="m-block" id="m-free" hidden>')
    parts.append("<h2>أسفار الخطة الحرة</h2>")
    parts.append('<div class="m-free-actions">')
    parts.append('<button type="button" class="m-btn" id="m-free-all">الكتاب كله</button>')
    parts.append('<button type="button" class="m-btn" id="m-free-none">مسح الاختيار</button>')
    parts.append('<label class="m-check"><input type="checkbox" id="m-ntfirst"/> العهد الجديد الأول</label>')
    parts.append("</div>")
    for group, title in (("old", "العهد القديم"), ("new", "العهد الجديد"), ("deut", "الأسفار القانونية الثانية")):
        rows = [row for row in data["books"] if row["g"] == group]
        if not rows:
            continue
        parts.append('<p class="m-group-title">%s</p>' % title)
        parts.append('<div class="m-books">')
        for row in rows:
            parts.append(
                '<label class="m-book"><input type="checkbox" name="m-book" value="%s"/> '
                "%s <em>%s</em></label>" % (row["id"], render.esc(row["n"]), render.digits(row["c"], "ar"))
            )
        parts.append("</div>")
    parts.append("</section>")

    # speed
    parts.append('<section class="m-block">')
    parts.append("<h2>٢. ظبط السرعة</h2>")
    parts.append('<div class="m-settings">')
    parts.append('<label>أبدأ من <input type="date" id="m-start" min="2026-01-01" max="2100-12-31"/></label>')
    parts.append('<label>كام إصحاح في اليوم <select id="m-cpd">')
    for value in (1, 2, 3, 4, 5, 6, 8, 10, 15, 20):
        parts.append('<option value="%d">%s</option>' % (value, render.digits(value, "ar")))
    parts.append("</select></label>")
    parts.append("</div>")
    parts.append('<p class="m-eta" id="m-eta"></p>')
    parts.append("</section>")

    # today
    parts.append('<section class="m-block m-today">')
    parts.append("<h2>٣. قراية النهارده</h2>")
    parts.append('<div id="m-today-list"></div>')
    parts.append("</section>")

    # progress
    parts.append('<section class="m-block m-progress">')
    parts.append("<h2>٤. تقدمك</h2>")
    parts.append('<div class="m-progress-top">')
    parts.append('<span class="m-flame" id="m-flame" aria-hidden="true">🔥</span>')
    parts.append('<span class="m-streak-line">شعلتك: <b id="m-streak">٠</b> يوم متصل</span>')
    parts.append('<span class="m-count-line">قرأت <b id="m-done">٠</b> من <b id="m-total">٠</b></span>')
    parts.append("</div>")
    parts.append('<div class="m-bar-wrap" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" aria-label="نسبة التقدم">')
    parts.append('<div class="m-bar" id="m-bar"></div>')
    parts.append("</div>")
    parts.append('<p class="m-percent-line"><b id="m-percent">٠٪</b> من الخطة</p>')
    parts.append('<p class="m-badge-line">شاراتك: <b id="m-badge-count">٠ من ١٠</b></p>')
    parts.append('<div class="m-badges" id="m-badges"></div>')
    parts.append(
        '<p class="m-remind">تذكير يومي: <input type="time" id="m-remind"/> '
        '<span class="m-hint">لو لسه ماقريتش، المتصفح ينبهك في الوقت ده</span></p>'
    )
    parts.append("</section>")

    # verse
    parts.append('<section class="m-block m-verse">')
    parts.append("<h2>٥. آية النهارده للحفظ</h2>")
    parts.append('<p class="m-verse-text" id="m-verse-text"></p>')
    parts.append('<p class="m-verse-ref" id="m-verse-ref"></p>')
    parts.append('<button type="button" class="m-btn" id="m-test">اختبر حفظي</button>')
    parts.append('<div class="m-quiz" id="m-quiz" hidden>')
    parts.append('<p class="m-quiz-label">في كلمة واحدة مخفية. افتكرها:</p>')
    parts.append('<p class="m-quiz-text" id="m-quiz-text"></p>')
    parts.append('<div class="m-quiz-actions">')
    parts.append('<input type="text" id="m-answer" autocomplete="off" spellcheck="false" aria-label="الكلمة المخفية"/>')
    parts.append('<button type="button" class="m-btn" id="m-check">اتأكد</button>')
    parts.append('<button type="button" class="m-btn m-quiet" id="m-reveal">ورّيني الإجابة</button>')
    parts.append("</div>")
    parts.append('<p class="m-result" id="m-quiz-result"></p>')
    parts.append("</div>")
    parts.append("</section>")

    # notes
    parts.append('<section class="m-block m-note">')
    parts.append("<h2>ملاحظات</h2>")
    parts.append(
        "<ul>"
        "<li>الأداة دي جدول قراءة بس: مفيش تفسير ولا شرح للنص، والنص نفسه هو نص فان دايك الموجود في قسم الكتاب المقدس على الموقع.</li>"
        "<li>مفيش تسجيل ولا حساب ولا رقم قومي، ومفيش أي حاجة بتتبعت للسيرفر: التقدم بيتحفظ في متصفحك، ولو مسحت بيانات المتصفح بيروح معاها.</li>"
        "<li>الترتيب التاريخي اجتهاد تقريبي لترتيب الأسفار، ومش ترتيب الكنيسة في القطمارس ولا ترتيب برنامج قراءة معتمد.</li>"
        "<li>الخطة بتتقرأ على مهلك: لو فاتك يوم، التقدم ما بيضيعش، وبتكمل من مكانك.</li>"
        "<li>التذكير اليومي بيتبعت من المتصفح نفسه: على الآيفون لازم تضيف الموقع على الشاشة الرئيسية الأول (iOS 16.4 وأحدث) عشان التنبيهات تشتغل.</li>"
        "</ul>"
    )
    parts.append("</section>")

    parts.append(
        '<script type="application/json" id="m-data">%s</script>'
        % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    )
    parts.append("<script>%s</script>" % SCRIPT)
    parts.append("</div>")
    return "".join(parts)


def page(lang: str, base: str) -> tuple:
    """The marathon page.  Arabic only, like the Bible and Agpeya sections."""
    if lang != "ar":
        return PATH, ""
    html = render.shell(
        lang,
        PATH,
        "ماراثون القراءة | القطمارس",
        "خطة لقراءة الكتاب المقدس كله أو جزء منه: أربع خطط جاهزة وخطة حرة، مع تقدم وشعلة وشارات محفوظة في متصفحك بلا تسجيل.",
        body(),
        base,
        other_language=False,
    )
    return PATH, html
