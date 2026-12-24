// 計算ツールの条件をURLの # に残す：data-h の付いた入力欄の値を、ページの順に「,」でつなぐ（例 heya-eakon.html#14,1）。
// その URL を開くと同じ条件で表を作り直す（ブックマーク・共有・ほかのページからのリンク用）。初期値のままの値は後ろから省き、
// 全部が初期値なら # を消す。ページの JS（入力欄に change・input を付けたもの）のあとに読み込む。値は保存しない
(function () {
  var els = Array.prototype.slice.call(document.querySelectorAll('[data-h]'));
  if (!els.length || !window.history || !history.replaceState) return;
  var defs = els.map(function (e) { return e.value; });
  function ok(e, v) {
    if (e.tagName === 'SELECT') {
      for (var i = 0; i < e.options.length; i++) if (e.options[i].value === v) return true;
      return false;
    }
    var n = parseFloat(v), lo = parseFloat(e.min), hi = parseFloat(e.max);
    return /^\d+(\.\d+)?$/.test(v) && !(isFinite(lo) && n < lo) && !(isFinite(hi) && n > hi);
  }
  function fire(e) {
    ['input', 'change'].forEach(function (t) {
      var ev;
      try { ev = new Event(t, { bubbles: true }); } catch (x) { ev = document.createEvent('Event'); ev.initEvent(t, true, false); }
      e.dispatchEvent(ev);
    });
  }
  // 読み込み：ページの中の id（目次のリンクなど）と同じ # は条件ではない。1つ目が合わなければ何もしない
  function load() {
    var h = location.hash.slice(1), vs;
    if (!h || document.getElementById(h)) return;
    try { vs = decodeURIComponent(h).split(','); } catch (x) { return; }
    if (!ok(els[0], vs[0])) return;
    var changed = [];
    els.forEach(function (e, i) {
      if (i < vs.length && ok(e, vs[i]) && e.value !== vs[i]) { e.value = vs[i]; changed.push(e); }
    });
    changed.forEach(fire);
  }
  load();
  window.addEventListener('hashchange', load);
  function save() {
    var vs = els.map(function (e) { return e.value; }), n = vs.length;
    if (!ok(els[0], vs[0])) return; // 入れ直している途中（空欄など）は前の # のまま
    while (n && vs[n - 1] === defs[n - 1]) n--;
    var url = location.pathname + location.search + (n ? '#' + vs.slice(0, n).map(encodeURIComponent).join(',') : '');
    try { history.replaceState(history.state, '', url); } catch (x) {}
  }
  els.forEach(function (e) {
    e.addEventListener('change', save);
    if (e.tagName === 'INPUT') e.addEventListener('input', save);
  });
})();
