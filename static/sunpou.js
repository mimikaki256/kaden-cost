// 置き場所の寸法で探すページ：家電・大きさ・幅・奥行・高さ（cm）を選ぶと、本体の寸法が収まる機種を総額の安い順に並べる
// SUNPOU（build_site.py の sunpou_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 区分の番号, 幅mm, 奥行mm, 高さmm|null,
// 本体価格, 年間の量, (1回の電力量, 1回の水量)]。単価・年数・回数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.SUNPOU, box = document.getElementById('szk');
  if (!D || !D.length || !box) return;
  var N = 20; // build_site.py の SUNPOU_N と同じ
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var any = false;
  function saved(k, def, int) {
    var v = read(k), n = v == null || v === '' ? NaN : int ? parseInt(v, 10) : parseFloat(v);
    if (isFinite(n) && n > 0) { any = true; return n; }
    return def;
  }
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function cm(v) { return v == null ? '?' : String(Math.round(v) / 10); }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var water = saved('kc:water', null);
  D.forEach(function (g) {
    g.rr = saved(g.rk, g.r);
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の費用（回数のジャンルは1回の量×回数＋水道代。計算の順番は recalc.js と同じ）
    g.cost = function (m) { return g.u != null ? m[9] * g.uu * g.rr + (m[10] || 0) * g.uu / 1000 * (g.ww || 0) : m[8] * g.rr; };
  });
  var gs = box.querySelector('.sz-g'), cs = box.querySelector('.sz-c'), ins = [box.querySelector('.sz-w'), box.querySelector('.sz-d'), box.querySelector('.sz-h')],
      cap = box.querySelector('.sz-cap'), sn = box.querySelector('.sz-sn'), out = box.querySelector('.sz-out'), head = box.querySelectorAll('thead th');
  function fillClasses(gi) {
    var g = D[gi];
    cs.textContent = '';
    var o = el('option', 'すべての大きさ'); o.value = '-1'; cs.appendChild(o);
    g.c.forEach(function (l, i) { var o = el('option', l); o.value = i; cs.appendChild(o); });
    cs.value = g.d;
  }
  function lim(inp) { var v = parseFloat(inp.value); return isFinite(v) && v > 0 ? v * 10 : null; }
  function td(tr, label, text, sub, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (sub) { c.appendChild(el('br')); c.appendChild(el('span', sub, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var g = D[+gs.value], ci = +cs.value, L = ins.map(lim);
    var pool = g.m.filter(function (m) { return ci < 0 || m[3] === ci; });
    var fit = pool.filter(function (m) {
      return (L[0] == null || m[4] <= L[0]) && (L[1] == null || m[5] <= L[1]) && (L[2] == null || (m[6] != null && m[6] <= L[2]));
    }).map(function (m, i) { var a = g.cost(m); return { m: m, i: i, a: a, t: m[7] + a * g.yy }; });
    fit.sort(function (x, y) { return x.t - y.t || x.i - y.i; });
    var lname = ci < 0 ? 'すべての大きさ' : g.c[ci];
    cap.textContent = '';
    cap.appendChild(el('b', lname + 'の' + g.n));
    var set = L.some(function (v) { return v != null; });
    cap.appendChild(document.createTextNode('：' + (set ? '収まる機種 ' + fit.length + '（大きさの分かる価格のある' + pool.length + '機種のうち）' : '大きさの分かる価格のある' + pool.length + '機種') +
      (fit.length > N ? '（総額の安い' + N + '機種を表示）' : '')));
    // どの部分の寸法か（エコキュートの貯湯ユニットなど。genre.json の sunpou_size）
    if (sn) { sn.textContent = g.sn || ''; sn.hidden = !g.sn; }
    head[2].textContent = '年間の' + g.cw;
    head[3].textContent = g.yy + '年総額';
    out.textContent = '';
    if (!fit.length) {
      var tr0 = el('tr'), c0 = el('td', '収まる機種がありません。寸法を少し大きくするか、大きさを「すべての大きさ」にしてください。', 'name');
      c0.colSpan = 4; tr0.appendChild(c0); out.appendChild(tr0);
    }
    fit.slice(0, N).forEach(function (x, k) {
      var m = x.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a');
      var mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(k + 1), 'sz-no')); mk.appendChild(document.createTextNode(g.mk[m[1]]));
      a.href = g.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', (ci < 0 ? g.c[m[3]] + '・' : '') + cm(m[4]) + '×' + cm(m[5]) + '×' + cm(m[6]) + 'cm', 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[7]));
      td(tr, '年間の' + g.cw, yen(x.a), '月 ' + yen(x.a / 12));
      td(tr, g.yy + '年総額', yen(x.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  // 条件をURLの # に残す：#<ジャンル>/<区分の id か all>/<幅>,<奥行>,<高さ>（cm。空欄は省く。例 #reizouko/all/60,65,180）。
  // ジャンルのページからの sunpou-sagasu.html#washer のようにジャンルの id だけでもよい。開く・ブックマーク・共有で同じ表になる。値は保存しない
  function apply() {
    var h, p, gi = -1;
    try { h = decodeURIComponent(location.hash.slice(1)); } catch (e) { h = ''; }
    p = h.split('/');
    D.forEach(function (g, i) { if (g.id === p[0]) gi = i; });
    if (gi < 0) return false;
    var g = D[gi], ci = g.d, vs = (p[2] || '').split(',');
    if (p[1] === 'all') ci = -1;
    else g.ci.forEach(function (id, i) { if (id === p[1]) ci = i; });
    gs.value = gi; fillClasses(gi); cs.value = ci;
    ins.forEach(function (inp, i) { var v = parseFloat(vs[i]); inp.value = isFinite(v) && v > 0 && v <= 300 ? String(v) : ''; });
    return true;
  }
  function save() {
    var gi = +gs.value, g = D[gi], ci = +cs.value, L = ins.map(function (i) { var v = parseFloat(i.value); return isFinite(v) && v > 0 ? String(v) : ''; });
    while (L.length && !L[L.length - 1]) L.pop();
    var tail = L.length ? '/' + (ci < 0 ? 'all' : g.ci[ci]) + '/' + L.join(',') : ci !== g.d ? '/' + (ci < 0 ? 'all' : g.ci[ci]) : '';
    var hs = gi || tail ? '#' + g.id + tail : '';
    try { history.replaceState(history.state, '', location.pathname + location.search + hs); } catch (e) { /* 書けなくても表は出す */ }
  }
  var shown = apply();
  if (!shown) { gs.value = 0; fillClasses(0); }
  gs.addEventListener('change', function () { fillClasses(+gs.value); draw(); save(); });
  cs.addEventListener('change', function () { draw(); save(); });
  ins.forEach(function (i) { i.addEventListener('input', function () { draw(); save(); }); });
  window.addEventListener('hashchange', function () { if (apply()) draw(); });
  if (any) { var s = document.getElementById('sz-saved'); if (s) s.hidden = false; }
  if (any || shown) draw();
})();
