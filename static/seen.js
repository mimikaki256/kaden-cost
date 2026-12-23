// 表の行のどこを押しても、その行の機種名のリンク先へ進む（リンクは機種名の1つだけ。写真・ボタン・店へのリンクはそのまま）
// 1機種2行の表（tr[data-slug] と次の tr.br）では、棒の行もその機種へ。文字を選んだときと、修飾キー付きのクリックは何もしない
(function () {
  document.addEventListener('click', function (ev) {
    if (ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey || ev.defaultPrevented) return;
    var t = ev.target;
    if (!t.closest || t.closest('a, button, input, select, label, summary, textarea')) return;
    var tr = t.closest('table.rank tbody tr');
    if (!tr) return;
    if (tr.classList.contains('br') && tr.previousElementSibling) tr = tr.previousElementSibling;
    var a = tr.querySelector('td.name a[href]');
    if (!a) return;
    var sel = window.getSelection && window.getSelection();
    if (sel && String(sel).length) return;
    location.href = a.href;
  });
})();

// 最近見た機種：機種ページを開いたときにブラウザ（localStorage）へ記録し、ほかのページにリンクを出す。外部には送らない
(function () {
  var box = document.getElementById('seen'), list = document.getElementById('seen-list');
  if (!box) return;
  var KEY = 'kc:seen', KEEP = 30, SHOW = 6, d = box.dataset, ID = /^[a-z0-9][a-z0-9_-]*$/i;

  function read() {
    try {
      var a = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(a) ? a.filter(function (x) { return x && ID.test(x.g) && ID.test(x.s) && x.m; }) : [];
    } catch (e) { return []; }
  }
  function el(tag, text) { var e = document.createElement(tag); e.textContent = text || ''; return e; }

  function show() {
    var rows = read().filter(function (x) {
      return !(x.g === d.g && x.s === d.s) && (!d.only || x.g === d.only);
    }).slice(0, SHOW);
    list.textContent = '';
    rows.forEach(function (x) {
      var li = el('li'), a = el('a');
      a.href = d.root + x.g + '/models/' + x.s + '.html';
      a.appendChild(el('small', x.c));
      a.appendChild(el('b', (x.mk ? x.mk + ' ' : '') + x.m));
      li.appendChild(a);
      list.appendChild(li);
    });
    box.hidden = !rows.length;
    mark();
  }

  // 表（ランキング・人気・総額が近い機種など）で、前に機種ページを開いた機種のメーカー名の横に「見た」。
  // 年数を変えて後から足される行にも効くよう、行の data-slug で選ぶ style を作る（いま開いている機種は除く）
  function mark() {
    var g = d.only || d.g, st = document.getElementById('seen-mark');
    var sel = g ? read().filter(function (x) { return x.g === g && x.s !== d.s; }).map(function (x) {
      return 'table.rank tr[data-slug="' + x.s + '"] td.name .mk::after';
    }) : [];
    if (!sel.length) { if (st) st.remove(); return; }
    if (!st) { st = document.createElement('style'); st.id = 'seen-mark'; document.head.appendChild(st); }
    st.textContent = sel.join(',') + '{content:"見た";display:inline-block;margin-left:6px;padding:0 6px;border-radius:999px;background:var(--line);color:var(--ink2);font-size:10.5px;line-height:1.6;font-weight:400;vertical-align:1px}';
  }

  // 機種ページ：初めて見たときの本体最安値（p）とその価格の日付（pd）を残し、いまの価格と違えば価格の欄に差を出す（model.html の #kseen）
  var DAY = /^\d{4}-\d\d-\d\d$/;
  function note(p0, pd0, p, pd) {
    var e = document.getElementById('kseen');
    if (!e || !(p0 > 0) || p0 === p || pd0 >= pd) return;
    var df = p - p0, md = pd0.slice(5).split('-');
    e.className = 'kseen ' + (df < 0 ? 'dn' : 'up');
    e.textContent = '';
    var sm = el('small', (+md[0]) + '/' + (+md[1]) + 'に見たとき ');
    sm.appendChild(el('i', p0.toLocaleString('ja-JP') + '円'));
    e.appendChild(sm);
    e.appendChild(el('b', (df < 0 ? '▼' : '▲') + Math.abs(df).toLocaleString('ja-JP') + '円'));
    e.appendChild(document.createTextNode(df < 0 ? ' 値下がり' : ' 値上がり'));
    e.hidden = false;
  }
  if (d.s) {
    var old = null, all = read().filter(function (x) {
      if (x.g === d.g && x.s === d.s) { old = x; return false; }
      return true;
    });
    var me = { g: d.g, s: d.s, mk: d.mk, m: d.m, c: d.c }, P = parseInt(d.p, 10);
    if (old && old.p > 0 && DAY.test(old.pd)) { me.p = old.p; me.pd = old.pd; }
    else if (P > 0 && DAY.test(d.pd)) { me.p = P; me.pd = d.pd; }
    if (P > 0 && DAY.test(d.pd) && me.p) note(me.p, me.pd, P, d.pd);
    all.unshift(me);
    try { localStorage.setItem(KEY, JSON.stringify(all.slice(0, KEEP))); } catch (e) {}
  }
  document.getElementById('seen-x').addEventListener('click', function () {
    try { localStorage.removeItem(KEY); } catch (e) {}
    show();
  });
  show();
  window.addEventListener('pageshow', function (e) { if (e.persisted) show(); });  // 「戻る」で前の画面のまま出たとき
})();
