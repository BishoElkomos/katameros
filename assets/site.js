/* SPDX-License-Identifier: MIT
   Copyright (c) 2026 Bishoy El Komos (بيشوي القمص ويصا صبحي إبراهيم)
   In-page search over the day index. No network calls beyond the index file. */

(function () {
  var input = document.getElementById('q');
  var list = document.getElementById('results');
  if (!input || !list) return;

  var lang = document.documentElement.lang === 'en' ? 'en' : 'ar';
  var base = lang === 'en' ? '/en' : '';
  var rows = null;

  function normalise(text) {
    return (text || '')
      .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/ة/g, 'ه')
      .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 1632); })
      .toLowerCase();
  }

  function render(items) {
    list.innerHTML = '';
    items.slice(0, 40).forEach(function (row) {
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.href = row.u ? row.u : base + '/' + row.d;
      a.textContent = (row.d ? row.d + ' — ' : '') + row.c + (row.t ? ' — ' + row.t : '');
      li.appendChild(a);
      list.appendChild(li);
    });
    if (!items.length) {
      list.innerHTML = '<li>' + (lang === 'en' ? 'Nothing found.' : 'لا نتائج.') + '</li>';
    }
  }

  function search(query) {
    var q = normalise(query).trim();
    if (!q) { list.innerHTML = ''; return; }
    render(rows.filter(function (row) {
      return normalise(row.d).indexOf(q) >= 0 ||
             normalise(row.c).indexOf(q) >= 0 ||
             normalise(row.t).indexOf(q) >= 0 ||
             normalise(row.x).indexOf(q) >= 0;
    }));
  }

  fetch('/days-' + lang + '.json')
    .then(function (response) { return response.json(); })
    .then(function (data) { rows = data; if (input.value) search(input.value); })
    .catch(function () { rows = []; });

  input.addEventListener('input', function () { if (rows) search(input.value); });
})();

/* The reading programme on a day page: a local "done" mark and a daily
   reminder. Both live in localStorage; nothing leaves the device. */
(function () {
  var box = document.querySelector('.programme-actions');
  if (!box) return;
  var date = box.getAttribute('data-date');
  var doneKey = 'katameros:done:' + date;
  var button = box.querySelector('.done-button');
  var timeInput = box.querySelector('.reminder-time');  /* a select of the day's hours */

  function paint() {
    var done = localStorage.getItem(doneKey) === '1';
    button.classList.toggle('is-done', done);
    button.textContent = done ? 'تم ✓' : 'تم القراءة';
    button.setAttribute('aria-pressed', done ? 'true' : 'false');
  }

  button.addEventListener('click', function () {
    if (localStorage.getItem(doneKey) === '1') {
      localStorage.removeItem(doneKey);
    } else {
      localStorage.setItem(doneKey, '1');
    }
    paint();
  });

  var saved = localStorage.getItem('katameros:reminder');
  if (saved) timeInput.value = saved;
  timeInput.addEventListener('change', function () {
    localStorage.setItem('katameros:reminder', timeInput.value);
    if (window.Notification && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  });

  paint();

  if (!window.Notification || Notification.permission !== 'granted') return;
  var parts = (localStorage.getItem('katameros:reminder') || '17:00').split(':');
  var now = new Date();
  var target = new Date(now.getFullYear(), now.getMonth(), now.getDate(),
                        Number(parts[0]), Number(parts[1]), 0, 0);
  var wait = target - now;
  if (wait <= 0 || wait > 12 * 60 * 60 * 1000) return;
  setTimeout(function () {
    if (localStorage.getItem(doneKey) === '1') return;
    new Notification('برنامج القراءة', { body: 'قراءة النهارده مستنياك', icon: '/icon-192.png' });
  }, wait);
})();

/* The Coptic under each reading. Shown by default, hidden by one button, and
   the choice is remembered. The class is set before paint from the inline
   script in the page head, so a reader who hid it never sees it flash back. */
(function () {
  var button = document.getElementById('coptic-toggle');
  if (!button) return;
  var root = document.documentElement;
  var KEY = 'katameros-coptic';

  function paint(shown) {
    root.classList.toggle('nocoptic', !shown);
    button.setAttribute('aria-pressed', shown ? 'true' : 'false');
    button.textContent = shown ? 'إخفاء النص القبطي' : 'إظهار النص القبطي';
  }

  paint(!root.classList.contains('nocoptic'));

  button.addEventListener('click', function () {
    var shown = root.classList.contains('nocoptic');
    try { localStorage.setItem(KEY, shown ? '1' : '0'); } catch (e) {}
    paint(shown);
  });
})();
