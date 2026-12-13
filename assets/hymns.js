/* فهرس الألحان — الفلترة داخل الصفحة من /hymns.json. بيانات بس، مفيش نص ألحان. */
(function () {
  "use strict";
  var AR = "٠١٢٣٤٥٦٧٨٩";
  function ar(n) {
    return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; });
  }
  var q = document.getElementById("h-q");
  var state = document.getElementById("h-state");
  var note = document.getElementById("h-note");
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

  function matches(row, ignoreState) {
    if (!ignoreState && state.value === "verified" && !row.verified) return false;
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
    var shown = rows.filter(function (row) { return matches(row, false); });
    var frag = document.createDocumentFragment();
    shown.forEach(function (row) {
      var tr = document.createElement("tr");
      if (!row.verified) {
        tr.className = "unverified";
        var dot = document.createElement("span");
        dot.className = "dot";
        dot.title = "غير متحقق";
        dot.setAttribute("aria-label", "غير متحقق");
        dot.textContent = "•";
        var titleCell = cell(row.title, "title");
        titleCell.insertBefore(dot, titleCell.firstChild);
        tr.appendChild(titleCell);
      } else {
        tr.appendChild(cell(row.title, "title"));
      }
      tr.appendChild(cell(row.book));
      tr.appendChild(cell(row.page ? ar(row.page) : "غير محدد"));
      tr.appendChild(cell(row.kind));
      tr.appendChild(cell(row.tune));
      frag.appendChild(tr);
    });
    tbody.textContent = "";
    tbody.appendChild(frag);
    var pending = rows.filter(function (row) {
      return !row.verified && matches(row, true);
    }).length;
    var text = "بيظهر " + ar(shown.length) + " من " + ar(rows.length);
    if (state.value === "verified") {
      if (pending) text += " — والباقي غير متحقق";
    } else if (pending) {
      text += " — منها " + ar(pending) + " غير متحقق";
    }
    count.textContent = text;
    note.hidden = state.value !== "all";
  }

  [q, state, book, kind, tune, notation].forEach(function (el) {
    el.addEventListener("input", paint);
    el.addEventListener("change", paint);
  });
})();
