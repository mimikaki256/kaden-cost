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
      if (x.x && x.x.d && x.x.d.price > 0) a.appendChild(el('small', '本体 ' + Math.round(x.x.d.price).toLocaleString('ja-JP') + '円（見たとき）'));
      li.appendChild(a);
      list.appendChild(li);
    });
    box.hidden = !rows.length;
    seenCmp();
    mark();
  }

  // 見た機種をまとめて並べる：同じジャンルで、機種ページを開いたときに比べるための値（x。recalc.js の mcmp が残す）がある機種を、新しい順に3機種まで
  // 比べるリスト（kc:cmp:<ジャンル>）をその機種に入れ替え、1機種目の区分ページの画面の下の欄（#cmp）を開く。機種ページでは開いている機種が1機種目
  var CMP_N = 3, cbtn = null;
  function picks() {
    var g = d.only || d.g;
    return g ? read().filter(function (x) { return x.g === g && x.x && x.x.s === x.s && x.x.d && x.x.h && ID.test(x.x.c || ''); }).slice(0, CMP_N) : [];
  }
  function seenCmp() {
    var n = picks().length + (d.s && d.p && !picks().some(function (x) { return x.s === d.s; }) ? 1 : 0); // 開いている機種の値は recalc.js があとで残す
    if (!cbtn) {
      var p = el('p'); p.className = 'seen-cmp';
      cbtn = el('button'); cbtn.type = 'button';
      p.appendChild(cbtn);
      list.parentNode.insertBefore(p, list.nextSibling);
      cbtn.addEventListener('click', function () {
        var ps = picks();
        if (ps.length < 2) return;
        try { localStorage.setItem('kc:cmp:' + ps[0].g, JSON.stringify(ps.map(function (x) { return x.x; }))); } catch (e) { return; }
        var u = new URL('../class/' + ps[0].x.c + '.html#cmp', ps[0].x.h);
        if (u.pathname === location.pathname) { location.hash = 'cmp'; location.reload(); } // 同じ区分ページでは読み直して欄を開く
        else location.href = u.href;
      });
    }
    cbtn.parentNode.hidden = n < 2;
    cbtn.textContent = '最近見た' + Math.min(n, CMP_N) + '機種を並べて比べる ›';
    cbtn.title = '比べるリストを、最近見た' + Math.min(n, CMP_N) + '機種に入れ替えます';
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
    if (old && old.x) me.x = old.x; // 比べるための値（recalc.js がこのあと新しい値に書き直す）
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

// 価格推移のグラフ（機種ページ）：押す・指で横になぞる・マウスを載せると、近い日の価格と店をグラフのすぐ上の行に出す（指で隠れないように）
// 点のデータは build_site.py の price_chart_svg が data-pts に入れる（[x, y, 日付, 価格, 店]）。左右の矢印キーでも動かせる
(function () {
  var NS = 'http://www.w3.org/2000/svg', HINT = 'グラフを押すと、その日の価格と店が出ます';
  function mk(tag, at) { var e = document.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); return e; }
  function yen(n) { return String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  Array.prototype.forEach.call(document.querySelectorAll('svg.chart[data-pts]'), function (svg) {
    var P, box = svg.parentNode;
    try { P = JSON.parse(svg.getAttribute('data-pts')); } catch (e) { return; }
    if (!Array.isArray(P) || P.length < 2 || !box || !box.parentNode) return;
    var pb = (svg.getAttribute('data-pb') || '8,144').split(',').map(Number), cur = -1, last = P[P.length - 1][3];
    var g = mk('g', { 'class': 'cxh' }), ln = mk('line', { y1: pb[0], y2: pb[1], 'class': 'cxl' }), dot = mk('circle', { r: 5, 'class': 'cxd' });
    g.appendChild(ln); g.appendChild(dot);
    g.style.display = 'none';
    svg.appendChild(g);
    var out = document.createElement('p');
    out.className = 'cxhint';
    out.setAttribute('aria-live', 'polite');
    out.textContent = HINT;
    box.parentNode.insertBefore(out, box);
    function hide() { g.style.display = 'none'; cur = -1; out.textContent = HINT; out.classList.remove('on'); }
    function show(i) {
      if (i < 0 || i >= P.length) return;
      cur = i;
      var p = P[i], d = p[3] - last;
      ln.setAttribute('x1', p[0]); ln.setAttribute('x2', p[0]);
      dot.setAttribute('cx', p[0]); dot.setAttribute('cy', p[1]);
      g.style.display = '';
      out.textContent = '';
      var a = document.createElement('span'); a.className = 'cxd8'; a.textContent = p[2];
      var b = document.createElement('b'); b.textContent = yen(p[3]) + '円';
      var c = document.createElement('small'); c.textContent = i === P.length - 1 ? '最新' : d === 0 ? '今と同じ' : '今より' + yen(d) + '円' + (d > 0 ? '高い' : '安い');
      var e = document.createElement('span'); e.className = 'cxsh'; e.textContent = p[4] || '';
      [a, b, c, e].forEach(function (x) { out.appendChild(x); });
      out.classList.add('on');
    }
    function pick(ev) {
      var r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
      if (!r.width) return;
      var vx = vb.x + (ev.clientX - r.left) * vb.width / r.width, best = 0;
      for (var i = 1; i < P.length; i++) if (Math.abs(P[i][0] - vx) < Math.abs(P[best][0] - vx)) best = i;
      if (best !== cur) show(best);
    }
    svg.addEventListener('pointerdown', pick);
    svg.addEventListener('pointermove', pick);
    svg.addEventListener('pointerleave', function (ev) { if (ev.pointerType === 'mouse') hide(); });
    svg.setAttribute('tabindex', '0');
    svg.addEventListener('keydown', function (ev) {
      if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
      ev.preventDefault();
      show(cur < 0 ? P.length - 1 : Math.max(0, Math.min(P.length - 1, cur + (ev.key === 'ArrowLeft' ? -1 : 1))));
    });
    svg.addEventListener('blur', hide);
  });
})();
