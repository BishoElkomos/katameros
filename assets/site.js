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
      a.href = base + '/' + row.d;
      a.textContent = row.d + ' — ' + row.c + (row.t ? ' — ' + row.t : '');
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
             normalise(row.t).indexOf(q) >= 0;
    }));
  }

  fetch('/days-' + lang + '.json')
    .then(function (response) { return response.json(); })
    .then(function (data) { rows = data; if (input.value) search(input.value); })
    .catch(function () { rows = []; });

  input.addEventListener('input', function () { if (rows) search(input.value); });
})();
