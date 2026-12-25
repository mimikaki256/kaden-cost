// 買い替えのページの計算欄：今の家電の年間消費電力量から、いま買える機種との電気代の差と、本体代の元が取れる年数を出す
// SWAP（区分ごとの候補の機種。build_site.py の swap_data）はページ側で定義する。入れた値は、電気の単価（サイト共通の kc:rate）以外は保存しない
(function () {
  var D = window.SWAP, box = document.getElementById('swap');
  if (!D || !D.length || !box) return;
  var root = box.getAttribute('data-root') || '';  // ジャンル別のページ（<ジャンル>/kaikae.html）では '../'
  var $ = function (id) { return document.getElementById(id); };
  var gs = $('sw-g'), cs = $('sw-c'), kw = $('sw-k'), rt = $('sw-r'), out = $('sw-out');
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function yen(n) { return Math.round(n).toLocaleString('ja-JP') + '円'; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function fill(sel, names) {
    sel.textContent = '';
    names.forEach(function (n, i) { var o = el('option', n); o.value = i; sel.appendChild(o); });
  }
  function classes() {
    fill(cs, D[gs.value].c.map(function (c) { return c.l; }));
    kw.value = '';  // 家電が変われば、前の数字は当てはまらない
  }

  function row(label, g, m, now, rate, years) {
    var tr = el('tr'), td = el('td', '', 'name'), a = el('a'), save = (now - m[3]) * rate;
    a.href = root + g.id + '/models/' + m[1] + '.html';
    // m[0] は「メーカー 型番」。型番だけを太字の1かたまりにし（スマホでハイフンの所で割れないよう）、メーカーは上の小さい行へ
    var sp = m[0].lastIndexOf(' ');
    a.appendChild(el('span', sp > 0 ? label + '・' + m[0].slice(0, sp) : label, 'mk'));
    a.appendChild(el('b', sp > 0 ? m[0].slice(sp + 1) : m[0]));
    td.appendChild(a);
    td.appendChild(el('span', '本体 ' + yen(m[2]) + '・年' + m[3].toLocaleString('ja-JP') + 'kWh', 'note'));
    tr.appendChild(td);
    var s = Math.round(save), d = el('td', '', 'r tot');
    d.appendChild(el('b', s > 0 ? '−' + yen(s) : s < 0 ? '＋' + yen(-s) : '同じ'));
    tr.appendChild(d);
    var p = el('td', '', 'r'), y = m[2] / save;
    if (s > 0) {
      p.appendChild(el('b', y > 99 ? '99年超' : '約' + (y < 10 ? y.toFixed(1) : Math.round(y)) + '年'));
      p.appendChild(document.createElement('br'));
      p.appendChild(el('span', y <= years ? years + '年以内' : years + '年では取れない', 'note'));
    } else p.textContent = '取れない';
    tr.appendChild(p);
    return tr;
  }

  function show() {
    out.textContent = '';
    var now = parseFloat(kw.value), rate = parseFloat(rt.value);
    if (!(now > 0) || !(rate > 0)) return;
    var g = D[gs.value], ms = g.c[cs.value].m;
    var years = parseInt(read('kc:years:' + g.id), 10);
    if (!(years > 0)) years = g.y;
    var tot = function (m) { return m[2] + m[3] * rate * years; };
    var best = ms.reduce(function (a, b) { return tot(b) < tot(a) ? b : a; }), eco = ms[ms.length - 1];  // 最後の機種が消費電力量の最も少ない機種
    var p = el('p', '今の電気代は年');
    p.appendChild(el('b', yen(now * rate)));
    p.appendChild(document.createTextNode('（月' + yen(now * rate / 12) + '）。買い替えたときの差：'));
    out.appendChild(p);
    var t = el('table', '', 'rank rv'), h = el('tr'), th = el('thead'), tb = el('tbody');
    [['いま買える機種', ''], ['電気代の差（年）', 'r'], ['元が取れる年数', 'r']].forEach(function (x) { h.appendChild(el('th', x[0], x[1])); });
    th.appendChild(h);
    if (best === eco) tb.appendChild(row(years + '年の総額も電気代も最安', g, best, now, rate, years));
    else {
      tb.appendChild(row(years + '年の総額が最安', g, best, now, rate, years));
      tb.appendChild(row('電気代が最安', g, eco, now, rate, years));
    }
    t.appendChild(th); t.appendChild(tb); out.appendChild(t);
    // 表の機種のほかも見たい人へ：同じ大きさのランキング（区分ページ）へ
    var c = g.c[cs.value];
    if (c.i) {
      var mp = el('p', '', 'more-link'), ma = el('a', 'ほかの機種も見る：' + c.l + 'の' + g.n + 'の総額ランキング ›');
      ma.href = root + g.id + '/class/' + c.i + '.html';
      mp.appendChild(ma); out.appendChild(mp);
    }
  }

  fill(gs, D.map(function (g) { return g.n; }));
  D.forEach(function (g, i) { if (g.id === 'reizouko') gs.value = i; });
  classes();
  var saved = parseFloat(read('kc:rate'));
  if (saved > 0) rt.value = saved;
  gs.addEventListener('change', function () { classes(); show(); });
  cs.addEventListener('change', show);
  kw.addEventListener('input', show);
  rt.addEventListener('input', function () {
    var v = parseFloat(rt.value);
    try { if (v > 0 && v <= 100) { if (v === +rt.defaultValue) localStorage.removeItem('kc:rate'); else localStorage.setItem('kc:rate', v); } } catch (e) {}
    show();
  });
  box.hidden = false;
})();
