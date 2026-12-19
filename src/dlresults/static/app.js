// DL Complexity Results — small progressive enhancements.
(function () {
  "use strict";

  // Typeset LaTeX ($...$) in labels, descriptions and notes with KaTeX, if it loaded.
  function renderMath(el) {
    if (typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(el, {
      delimiters: [
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false }
      ],
      throwOnError: false
    });
  }
  renderMath(document.body);

  // Index page: navigate when a problem is selected.
  document.querySelectorAll("select[data-navigate]").forEach(function (sel) {
    sel.addEventListener("change", function () {
      if (sel.value) window.location.href = sel.value;
    });
  });

  // Order pages: clicking an element (in the Hasse diagram or a popup) shows its details.
  var elDialog = document.getElementById("el-dialog");
  if (elDialog && typeof elDialog.showModal === "function") {
    var elBody = elDialog.querySelector(".d-body");
    var showElement = function (hash) {
      var tpl = hash && hash.indexOf("#el-") === 0 && document.getElementById(decodeURIComponent(hash.slice(1)));
      if (!tpl || !tpl.hasAttribute("data-element")) return false;
      elBody.replaceChildren(tpl.content.cloneNode(true));
      renderMath(elBody);
      if (!elDialog.open) elDialog.showModal();
      elDialog.scrollTop = 0;
      return true;
    };
    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#el-"]');
      if (a && showElement(a.getAttribute("href"))) ev.preventDefault();
    });
    elDialog.addEventListener("click", function (ev) {
      if (ev.target === elDialog) elDialog.close();
    });
    showElement(location.hash);
  }

  var section = document.querySelector("[data-results]");
  if (!section) return;

  var tables = Array.prototype.slice.call(section.querySelectorAll("[data-table]"));
  var extraSelects = Array.prototype.slice.call(section.querySelectorAll("select[data-extra]"));
  var transposeBtn = section.querySelector("[data-transpose]");
  var hideEmpty = section.querySelector("[data-hide-empty]");
  var key = "dlresults:" + location.pathname;
  var state = {};
  try { state = JSON.parse(localStorage.getItem(key) || "{}"); } catch (e) { state = {}; }

  function save() {
    try { localStorage.setItem(key, JSON.stringify(state)); } catch (e) { /* ignore */ }
  }

  function update() {
    var extra = extraSelects.map(function (s) { return s.value; }).join("|");
    var orient = state.transposed ? "transposed" : "normal";
    tables.forEach(function (t) {
      t.hidden = !(t.dataset.extra === extra && t.dataset.orient === orient);
    });
    if (transposeBtn) transposeBtn.setAttribute("aria-pressed", state.transposed ? "true" : "false");
    section.classList.toggle("hide-empty", !!state.hideEmpty);
    if (hideEmpty) hideEmpty.checked = !!state.hideEmpty;
  }

  extraSelects.forEach(function (s, i) {
    var saved = state.extra && state.extra[i];
    if (saved && Array.prototype.some.call(s.options, function (o) { return o.value === saved; })) s.value = saved;
    s.addEventListener("change", function () {
      state.extra = extraSelects.map(function (x) { return x.value; });
      save(); update();
    });
  });
  if (transposeBtn) transposeBtn.addEventListener("click", function () {
    state.transposed = !state.transposed; save(); update();
  });
  if (hideEmpty) hideEmpty.addEventListener("change", function () {
    state.hideEmpty = hideEmpty.checked; save(); update();
  });
  update();

  // Cell details dialog.
  var dialog = document.getElementById("cell-dialog");
  var body = dialog && dialog.querySelector(".d-body");
  if (!dialog || typeof dialog.showModal !== "function") return;

  section.addEventListener("click", function (ev) {
    var btn = ev.target.closest(".cell-btn");
    if (!btn) return;
    var tpl = document.getElementById("cell-" + btn.dataset.cell);
    if (!tpl) return;
    body.replaceChildren(tpl.content.cloneNode(true));
    renderMath(body);
    dialog.showModal();
    dialog.scrollTop = 0;
  });
  dialog.addEventListener("click", function (ev) {
    if (ev.target === dialog) dialog.close();           // click on backdrop
    if (ev.target.closest("[data-close]")) dialog.close(); // link into the page
  });
})();
