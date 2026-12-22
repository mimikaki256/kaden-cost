// 本体価格と電気代の図のページ：家電と大きさを選ぶと、区分の機種を横＝本体最安値・縦＝年間の費用の点で描く
// SCAT（build_site.py の scatter_data）はページ側で定義する。機種の値は <ジャンル>/class/<区分>.json
// （[slug, メーカーの番号, 型番, 本体価格, 年間の量, (1回の電力量, 1回の水量)]）。単価・年数・回数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.SCAT, box = document.getElementById('scat');
  if (!D || !D.length || !box || !window.fetch) return;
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
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  var NS = 'http://www.w3.org/2000/svg';
  function sv(tag, at, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in at) e.setAttribute(k, at[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  var water = saved('kc:water', null);
  D.forEach(function (g) {
    g.rr = saved(g.rk, g.r);
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の費用（回数のジャンルは1回の量×回数＋水道代。計算の順番は recalc.js と同じ）
    g.cost = function (m) { return g.u != null ? m[5] * g.uu * g.rr + (m[6] || 0) * g.uu / 1000 * (g.ww || 0) : m[4] * g.rr; };
  });
  var gs = box.querySelector('.sc-g'), cs = box.querySelector('.sc-c'), fig = box.querySelector('.sc-fig'),
      info = box.querySelector('.sc-info'), cache = {}, cur = null, seq = 0;
  function fillClasses(gi, ci) {
    var g = D[gi];
    cs.textContent = '';
    g.c.forEach(function (c, i) { var o = el('option', c.l + '（' + c.n + '機種）'); o.value = i; cs.appendChild(o); });
    cs.value = ci != null && g.c[ci] ? ci : g.d;
  }
  // 目盛り：1・2・2.5・5 ×10^k の間隔で、n 本くらい
  function ticks(lo, hi, n) {
    var raw = (hi - lo) / n, p = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), st = p;
    [1, 2, 2.5, 5, 10].some(function (f) { st = f * p; return st >= raw; });
    var out = [];
    for (var v = Math.ceil(lo / st) * st; v <= hi + st * 1e-9; v += st) out.push(v);
    return out;
  }
  function short(n) { return n >= 10000 ? (Math.round(n / 1000) / 10).toLocaleString('ja-JP') + '万' : rnd(n).toLocaleString('ja-JP'); }
  function draw() {
    if (!cur) return;
    var g = cur.g, c = cur.c, d = cur.d;
    var pts = d.m.map(function (r) {
      var a = g.cost(r);
      return { slug: r[0], mk: d.mk[r[1]], model: r[2], p: r[3], a: a, t: r[3] + a * g.yy };
    });
    var best = pts[0], cheap = pts[0];
    pts.forEach(function (x) {
      if (x.t < best.t) best = x;
      if (x.p < cheap.p || (x.p === cheap.p && x.a < cheap.a)) cheap = x;
    });
    var W = Math.max(300, Math.round(fig.clientWidth || 600)), H = Math.round(Math.min(440, Math.max(270, W * 0.62)));
    var L = 62, R = 14, T = 22, B = 40, pw = W - L - R, ph = H - T - B;
    // 飛び抜けて高い数機種で図がつぶれないよう、上から1割目の値の1.5倍より上は図の外にする（総額1位・本体最安は必ず入れる）
    function cap(k) {
      var v = pts.map(function (x) { return x[k]; }).sort(function (a, b) { return a - b; }), mx = v[v.length - 1];
      return Math.min(mx, Math.max(v[Math.floor((v.length - 1) * 0.9)] * 1.5, best[k], cheap[k]));
    }
    var xc = cap('p'), yc = cap('a'), out = pts.filter(function (x) { return x.p > xc || x.a > yc; });
    var shown = pts.filter(function (x) { return x.p <= xc && x.a <= yc; });
    var xs = shown.map(function (x) { return x.p; }), ys = shown.map(function (x) { return x.a; });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
    var px = (x1 - x0) * 0.06 || x0 * 0.1 || 1, py = (y1 - y0) * 0.1 || y0 * 0.1 || 1;
    x0 = Math.max(0, x0 - px); x1 += px; y0 = Math.max(0, y0 - py); y1 += py;
    function X(v) { return L + pw * (v - x0) / (x1 - x0); }
    function Y(v) { return T + ph * (y1 - v) / (y1 - y0); }
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H });
    var cid = 'scclip' + (++seq);
    var defs = sv('defs', {}), cp = sv('clipPath', { id: cid });
    cp.appendChild(sv('rect', { x: L, y: T, width: pw, height: ph })); defs.appendChild(cp); svg.appendChild(defs);
    ticks(x0, x1, W < 500 ? 4 : 6).forEach(function (v) {
      svg.appendChild(sv('line', { x1: X(v), y1: T, x2: X(v), y2: T + ph, 'class': 'gl' }));
      svg.appendChild(sv('text', { x: X(v), y: T + ph + 16, 'text-anchor': 'middle' }, short(v)));
    });
    ticks(y0, y1, 4).forEach(function (v) {
      svg.appendChild(sv('line', { x1: L, y1: Y(v), x2: L + pw, y2: Y(v), 'class': 'gl' }));
      svg.appendChild(sv('text', { x: L - 6, y: Y(v) + 4, 'text-anchor': 'end' }, short(v)));
    });
    svg.appendChild(sv('rect', { x: L, y: T, width: pw, height: ph, 'class': 'ax' }));
    svg.appendChild(sv('text', { x: L - 6, y: T - 8, 'text-anchor': 'start', 'class': 'axl' }, '年間の' + g.cw + '（円）'));
    svg.appendChild(sv('text', { x: L + pw, y: H - 4, 'text-anchor': 'end', 'class': 'axl' }, '本体最安値（円）→'));
    // 総額が同じになる線：本体＋年間の費用×年数＝一定（総額1位と、その1割増し）
    var lines = sv('g', { 'clip-path': 'url(#' + cid + ')' });
    [[best.t, 'iso'], [best.t * 1.1, 'iso iso10']].forEach(function (z) {
      lines.appendChild(sv('line', { x1: X(x0), y1: Y((z[0] - x0) / g.yy), x2: X(x1), y2: Y((z[0] - x1) / g.yy), 'class': z[1] }));
    });
    svg.appendChild(lines);
    var dots = sv('g', {});
    shown.filter(function (x) { return x !== best && x !== cheap; }).concat(cheap === best ? [best] : [cheap, best]).forEach(function (x) {
      var a = sv('a', { href: g.id + '/models/' + x.slug + '.html' });
      var k = x === best ? 'pt best' : x === cheap ? 'pt cheap' : 'pt';
      var circ = sv('circle', { cx: X(x.p).toFixed(1), cy: Y(x.a).toFixed(1), r: x === best || x === cheap ? 6.5 : 4.5, 'class': k });
      circ.appendChild(sv('title', {}, x.mk + ' ' + x.model + '：本体' + yen(x.p) + '・年' + yen(x.a) + '・総額' + yen(x.t)));
      a.appendChild(circ); dots.appendChild(a);
    });
    svg.appendChild(dots);
    fig.textContent = ''; fig.appendChild(svg);
    fig.setAttribute('aria-label', c.l + 'の' + g.n + 'の本体最安値と年間の' + g.cw + '（' + pts.length + '機種）');
    // 図の下の説明（総額1位と本体最安）
    info.textContent = '';
    var p0 = el('p'); p0.appendChild(el('b', c.l + 'の' + g.n));
    p0.appendChild(document.createTextNode('（価格のある' + pts.length + '機種、' + g.yy + '年・' + g.rr + g.ru + 'で計算'
      + (out.length ? '。本体か' + g.cw + 'が飛び抜けて高い' + out.length + '機種は図の外' : '') + '）'));
    info.appendChild(p0);
    function line(label, x, extra) {
      var p = el('p', label + '：'), a = el('a', x.mk + ' ' + x.model);
      a.href = g.id + '/models/' + x.slug + '.html';
      p.appendChild(a);
      p.appendChild(document.createTextNode('　本体 ' + yen(x.p) + '・' + g.cw + ' 年' + yen(x.a) + '・総額 '));
      p.appendChild(el('b', yen(x.t)));
      if (extra) p.appendChild(document.createTextNode(extra));
      info.appendChild(p);
    }
    line('総額1位', best);
    if (cheap !== best) line('本体が最安', cheap, '（総額1位より' + yen(cheap.t - best.t) + '高い）');
  }
  function load() {
    var gi = +gs.value, ci = +cs.value, g = D[gi], c = g.c[ci], url = g.id + '/class/' + c.id + '.json';
    try { history.replaceState(null, '', '#' + g.id + '/' + c.id); } catch (e) { /* 書けなくても図は出す */ }
    var done = function (d) { if (+gs.value === gi && +cs.value === ci) { cur = { g: g, c: c, d: d }; draw(); } };
    if (cache[url]) return done(cache[url]);
    fetch(url).then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { cache[url] = d; done(d); })
      .catch(function () { fig.textContent = ''; fig.appendChild(el('p', '図のデータを読み込めませんでした。', 'note')); });
  }
  // URL の #ジャンル/区分 で初めの選択を変えられる（区分ページなどからのリンク用）
  var gi0 = 0, ci0 = null, h = decodeURIComponent(location.hash.slice(1)).split('/');
  D.forEach(function (g, i) {
    if (g.id === h[0]) { gi0 = i; g.c.forEach(function (c, j) { if (c.id === h[1]) ci0 = j; }); }
  });
  gs.value = gi0; fillClasses(gi0, ci0);
  gs.addEventListener('change', function () { fillClasses(+gs.value); load(); });
  cs.addEventListener('change', load);
  box.querySelector('.sc-sel').hidden = false;
  box.querySelector('.sc-legend').hidden = false;
  if (any) document.getElementById('sc-saved').hidden = false;
  var tm;
  window.addEventListener('resize', function () { clearTimeout(tm); tm = setTimeout(draw, 150); });
  load();
})();
