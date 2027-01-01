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

/* The reading programme on a day page: one progress record on the device, the
   "done" mark, and the daily reminder. Nothing leaves the device.

   The record is a single object under `katameros:progress`:

     {v:1, start:"2027-01-01", name:"", y:{"2027":"<bits>"}}

   Each year's bits are one bit per day of that year's programme, in the order
   the build wrote to /progress-<year>.json. A day whose row asks for no
   reading is in that list but can never be marked, so it is never missed and
   never counts in the denominator. The older per-day keys
   (`katameros:done:<date>`) are folded into the record the first time a page
   from that year is opened, and then removed. */
(function () {
  var box = document.querySelector('.programme-actions');
  if (!box) return;
  var date = box.getAttribute('data-date');
  var year = box.getAttribute('data-year') || date.slice(0, 4);
  var index = Number(box.getAttribute('data-index'));
  var button = box.querySelector('.done-button');
  var timeInput = box.querySelector('.reminder-time');
  var line = box.querySelector('.progress-line');
  var arabic = (document.documentElement.lang || 'ar').indexOf('ar') === 0;

  var KEY = 'katameros:progress';
  var OLD = 'katameros:done:';
  var B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  var days = null;

  function empty() { return {v: 1, start: '', name: '', y: {}}; }

  function read() {
    try {
      var rec = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!rec || rec.v !== 1 || typeof rec.y !== 'object' || !rec.y) return empty();
      return rec;
    } catch (e) { return empty(); }
  }

  function write(rec) {
    try { localStorage.setItem(KEY, JSON.stringify(rec)); } catch (e) {}
  }

  function decode(str, count) {
    var out = [], buf = 0, held = 0, i, v;
    for (i = 0; i < str.length; i++) {
      v = B64.indexOf(str.charAt(i));
      if (v < 0) continue;
      buf = (buf << 6) | v; held += 6;
      if (held >= 8) { held -= 8; out.push((buf >> held) & 255); }
    }
    while (out.length < count) out.push(0);
    return out;
  }

  function encode(bytes, count) {
    var out = '', buf = 0, held = 0, i;
    for (i = 0; i < count; i++) {
      buf = (buf << 8) | (bytes[i] || 0); held += 8;
      while (held >= 6) { held -= 6; out += B64.charAt((buf >> held) & 63); }
    }
    if (held > 0) out += B64.charAt((buf << (6 - held)) & 63);
    return out;
  }

  function yearBytes(rec) {
    var need = Math.ceil((days ? days.length : 366) / 8);
    return decode((rec.y && rec.y[year]) || '', need);
  }

  function isDone(rec, at) {
    if (at < 0) return false;
    var bytes = yearBytes(rec);
    return ((bytes[at >> 3] >> (at & 7)) & 1) === 1;
  }

  function setDone(rec, at, on) {
    if (at < 0) return;
    var bytes = yearBytes(rec);
    var i = at >> 3, mask = 1 << (at & 7);
    bytes[i] = on ? (bytes[i] | mask) : (bytes[i] & ~mask);
    rec.y = rec.y || {};
    rec.y[year] = encode(bytes, bytes.length);
  }

  function hasReading(at) {
    return !days || !days[at] ? true : !!days[at].h;
  }

  /* Older pages wrote one key per day. Fold the ones from this year into the
     record, so a reader who used the button before keeps every mark. */
  function migrate(rec) {
    if (!days) return 0;
    var moved = 0, i, key, at;
    var stale = [];
    for (i = 0; i < localStorage.length; i++) {
      key = localStorage.key(i);
      if (key && key.indexOf(OLD) === 0) stale.push(key);
    }
    for (i = 0; i < stale.length; i++) {
      at = indexOfDate(stale[i].slice(OLD.length));
      if (at >= 0 && hasReading(at)) { setDone(rec, at, true); moved++; }
      if (at >= 0) localStorage.removeItem(stale[i]);
    }
    return moved;
  }

  function indexOfDate(iso) {
    if (!days) return -1;
    for (var i = 0; i < days.length; i++) if (days[i].d === iso) return i;
    return -1;
  }

  function digits(n) {
    var text = String(n);
    if (!arabic) return text;
    return text.replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.charAt(Number(d)); });
  }

  function count(rec) {
    if (!days) return null;
    var start = rec.start || '';
    var total = 0, read_ = 0, i;
    for (i = 0; i < days.length; i++) {
      if (!days[i].h) continue;
      if (start && days[i].d < start) continue;
      total++;
      if (isDone(rec, i)) read_++;
    }
    return {total: total, read: read_};
  }

  function paint() {
    var rec = read();
    var done = isDone(rec, index);
    if (button) {
      button.classList.toggle('is-done', done);
      button.textContent = done
        ? (arabic ? 'تم ✓' : 'Done ✓')
        : (arabic ? 'تم القراءة' : 'Mark as read');
      button.setAttribute('aria-pressed', done ? 'true' : 'false');
      button.disabled = !hasReading(index);
    }
    if (!line) return;
    var tally = count(rec);
    if (!tally) { line.textContent = ''; return; }
    if (!hasReading(index)) {
      line.textContent = arabic
        ? 'النهارده مافيش قراءة في البرنامج.'
        : 'The programme asks for no reading today.';
      return;
    }
    if (!tally.total) { line.textContent = ''; return; }
    var percent = Math.round(tally.read / tally.total * 100);
    line.innerHTML = arabic
      ? 'قرأت <b>' + digits(tally.read) + '</b> من <b>' + digits(tally.total) + '</b> يومًا · ' + digits(percent) + '٪'
      : 'Read <b>' + digits(tally.read) + '</b> of <b>' + digits(tally.total) + '</b> days · ' + digits(percent) + '%';
  }

  if (button) {
    button.addEventListener('click', function () {
      var rec = read();
      var done = isDone(rec, index);
      setDone(rec, index, !done);
      if (!done && !rec.start) rec.start = date;
      write(rec);
      paint();
    });
  }

  var saved = localStorage.getItem('katameros:reminder');
  if (saved && timeInput) timeInput.value = saved;
  if (timeInput) {
    timeInput.addEventListener('change', function () {
      localStorage.setItem('katameros:reminder', timeInput.value);
      if (window.Notification && Notification.permission === 'default') {
        Notification.requestPermission();
      }
    });
  }

  paint();

  if (window.fetch) {
    fetch('/progress-' + year + '.json', {cache: 'force-cache'})
      .then(function (response) { return response.json(); })
      .then(function (data) {
        days = data && data.days ? data.days : null;
        var rec = read();
        if (migrate(rec)) write(rec);
        paint();
      })
      .catch(function () {});
  }

  if (!window.Notification || Notification.permission !== 'granted') return;
  var parts = (localStorage.getItem('katameros:reminder') || '17:00').split(':');
  var now = new Date();
  var target = new Date(now.getFullYear(), now.getMonth(), now.getDate(),
                        Number(parts[0]), Number(parts[1]), 0, 0);
  var wait = target - now;
  if (wait <= 0 || wait > 12 * 60 * 60 * 1000) return;
  setTimeout(function () {
    if (isDone(read(), index)) return;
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

/* "Listen" on a chapter page: the device reads the chapter aloud.
   No audio files and no server: the browser's own Arabic voice. */
(function () {
  var button = document.getElementById('listen');
  if (!button) return;
  if (!('speechSynthesis' in window) || !window.SpeechSynthesisUtterance) {
    button.parentNode.parentNode.removeChild(button.parentNode);
    return;
  }
  var verses = document.querySelectorAll('.bible .text span.v, .passage .text span.v');
  if (!verses.length) { button.parentNode.parentNode.removeChild(button.parentNode); return; }

  var chunks = [];
  var buffer = '';
  Array.prototype.forEach.call(verses, function (span) {
    var copy = span.cloneNode(true);
    var number = copy.querySelector('i');
    if (number) number.parentNode.removeChild(number);
    var text = (copy.textContent || '').trim();
    if (!text) return;
    if ((buffer + ' ' + text).length > 180) {
      if (buffer) chunks.push(buffer);
      buffer = text;
    } else {
      buffer = buffer ? buffer + ' ' + text : text;
    }
  });
  if (buffer) chunks.push(buffer);
  if (!chunks.length) { button.parentNode.parentNode.removeChild(button.parentNode); return; }

  var speaking = false, index = 0;
  function paint(on) {
    button.setAttribute('aria-pressed', on ? 'true' : 'false');
    button.textContent = on ? 'إيقاف الاستماع' : 'استمع للإصحاح';
  }
  function speakingLanguage() {
    return document.documentElement.lang === 'en' ? 'en-US' : 'ar-EG';
  }
  function spokenVoice(language) {
    var list = window.speechSynthesis.getVoices() || [];
    var short = language.slice(0, 2);
    for (var i = 0; i < list.length; i++) if (list[i].lang.slice(0, 2) === short) return list[i];
    return null;
  }
  function next() {
    if (index >= chunks.length) { stop(); return; }
    var line = new SpeechSynthesisUtterance(chunks[index++]);
    line.lang = speakingLanguage();
    var found = spokenVoice(line.lang);
    if (found) line.voice = found;
    line.rate = 0.95;
    line.onend = next;
    line.onerror = stop;
    window.speechSynthesis.speak(line);
  }
  function stop() {
    speaking = false;
    index = 0;
    window.speechSynthesis.cancel();
    paint(false);
  }
  button.addEventListener('click', function () {
    if (speaking) { stop(); return; }
    speaking = true;
    index = 0;
    paint(true);
    window.speechSynthesis.cancel();
    next();
  });
  window.addEventListener('pagehide', stop);
})();
