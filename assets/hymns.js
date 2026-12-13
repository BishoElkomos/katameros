/* فهرس الألحان — الفلترة داخل الصفحة من /hymns.json. بيانات بس، مفيش نص ألحان. */
(function () {
  "use strict";
  var AR = "٠١٢٣٤٥٦٧٨٩";
  function ar(n) {
    return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; });
  }
  var q = document.getElementById("h-q");
  var book = document.getElementById("h-book");
  var kind = document.getElementById("h-kind");
  var tune = document.getElementById("h-tune");
  var notation = document.getElementById("h-notation");
  var count = document.getElementById("h-count");
  var tbody = document.querySelector("#h-table tbody");
  if (!q || !tbody) return;

  var rows = [];
  fetch("/hymns.json")
    .then(function (r) { return r.json(); })
    .then(function (data) {
      rows = data.rows || [];
      paint();
    })
    .catch(function () {
      count.textContent = "تعذّر تحميل الفهرس.";
    });

  function normalise(text) {
    return String(text || "")
      .replace(/[\u064B-\u0652\u0670\u06D6-\u06ED]/g, "")
      .replace(/[أإآٱ]/g, "ا")
      .replace(/ى/g, "ي")
      .replace(/ة/g, "ه")
      .replace(/\s+/g, " ")
      .trim();
  }

  function matches(row) {
    if (book.value && row.book !== book.value) return false;
    if (kind.value && row.kind !== kind.value) return false;
    if (tune.value && row.tune !== tune.value) return false;
    if (notation.value && row.notation !== notation.value) return false;
    var term = normalise(q.value);
    if (!term) return true;
    return normalise(row.title).indexOf(term) !== -1 ||
      normalise(row.book).indexOf(term) !== -1;
  }

  function cell(text, cls) {
    var td = document.createElement("td");
    if (cls) td.className = cls;
    td.textContent = text;
    return td;
  }

  function paint() {
    var shown = rows.filter(matches);
    var frag = document.createDocumentFragment();
    shown.forEach(function (row) {
      var tr = document.createElement("tr");
      tr.appendChild(cell(row.title, "title"));
      tr.appendChild(cell(row.book));
      tr.appendChild(cell(row.page ? ar(row.page) : "غير محدد"));
      tr.appendChild(cell(row.kind));
      tr.appendChild(cell(row.tune));
      frag.appendChild(tr);
    });
    tbody.textContent = "";
    tbody.appendChild(frag);
    count.textContent = "بيظهر " + ar(shown.length) + " من " + ar(rows.length) + " بندًا";
  }

  [q, book, kind, tune, notation].forEach(function (el) {
    el.addEventListener("input", paint);
    el.addEventListener("change", paint);
  });
})();
