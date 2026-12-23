// 機種を選んで比べるページ：家電・大きさ・3機種までを選ぶと、本体・年間の費用・総額・順位と仕様を1つの表に並べる
// KURABE（build_site.py の kurabe_data）はページ側で定義する。機種の値は <ジャンル>/class/<区分>.json
// （m: [slug, メーカーの番号, 型番, 本体価格, 年間の量, (1回の電力量, 1回の水量)]、sp: 仕様の見出しと単位、sv: 機種ごとの仕様の値）。
// 単価・年数・回数はほかのページで保存した値（recalc.js と同じキー）。URL の #ジャンル/区分/機種,機種 で選んだ状態を開ける
(function () {
  var D = window.KURABE, box = document.getElementById('khk');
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
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var water = saved('kc:water', null);
  D.forEach(function (g) {
    g.rr = saved(g.rk, g.r);
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の費用（回数のジャンルは1回の量×回数＋水道代。計算の順番は recalc.js と同じ）
    g.cost = function (m) { return g.u != null ? m[5] * g.uu * g.rr + (m[6] || 0) * g.uu / 1000 * (g.ww || 0) : m[4] * g.rr; };
  });
  var gs = box.querySelector('.kh-g'), cs = box.querySelector('.kh-c'), ms = box.querySelectorAll('.kh-m'),
      out = box.querySelector('.kh-out'), cache = {}, cur = null;
  function fillClasses(gi, ci) {
    var g = D[gi];
    cs.textContent = '';
    g.c.forEach(function (c, i) { var o = el('option', c.l + '（' + c.n + '機種）'); o.value = i; cs.appendChild(o); });
    cs.value = ci != null && g.c[ci] ? ci : g.d;
  }
  // 区分の機種を、今の単価・年数での総額の安い順に（同じ総額は .json の並び＝初期値の順位の順）
  function rows(g, d) {
    var xs = d.m.map(function (r, i) {
      var a = g.cost(r);
      return { i: i, slug: r[0], mk: d.mk[r[1]], model: r[2], p: r[3], a: a, t: r[3] + a * g.yy };
    });
    xs.sort(function (x, y) { return x.t - y.t || x.i - y.i; });
    xs.forEach(function (x, k) { x.rank = k + 1; });
    return xs;
  }
  // 初めの3機種：総額1位・本体が最安（1位と同じなら次の機種）・残りで総額が最も安い機種
  function defaults(xs) {
    var cheap = xs[0];
    xs.forEach(function (x) { if (x.p < cheap.p || (x.p === cheap.p && x.a < cheap.a)) cheap = x; });
    var pick = [xs[0].slug];
    if (cheap !== xs[0]) pick.push(cheap.slug);
    xs.some(function (x) { if (pick.indexOf(x.slug) < 0) pick.push(x.slug); return pick.length >= 3; });
    return pick;
  }
  function fillModels(xs, pick) {
    Array.prototype.forEach.call(ms, function (s, k) {
      s.textContent = '';
      if (k > 0) { var o0 = el('option', '（選ばない）'); o0.value = ''; s.appendChild(o0); }
      xs.forEach(function (x) { var o = el('option', x.rank + '位 ' + x.mk + ' ' + x.model); o.value = x.slug; s.appendChild(o); });
      s.value = pick[k] || (k > 0 ? '' : xs[0].slug);
    });
  }
  function td(tr, text, bold, sub) {
    var c = el('td');
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (sub) { c.appendChild(el('br')); c.appendChild(el('small', sub)); }
    tr.appendChild(c);
  }
  function draw() {
    if (!cur) return;
    var g = cur.g, c = cur.c, d = cur.d, xs = cur.xs, by = {};
    xs.forEach(function (x) { by[x.slug] = x; });
    var sel = [];
    Array.prototype.forEach.call(ms, function (s) { if (s.value && by[s.value] && sel.indexOf(by[s.value]) < 0) sel.push(by[s.value]); });
    if (!sel.length) sel.push(xs[0]);
    try { history.replaceState(null, '', '#' + g.id + '/' + c.id + '/' + sel.map(function (x) { return x.slug; }).join(',')); } catch (e) { /* 書けなくても表は出す */ }
    var lo = Math.min.apply(null, sel.map(function (x) { return x.t; }));
    out.textContent = '';
    var cap = el('p', null, 'kh-cap');
    cap.appendChild(el('b', c.l + 'の' + g.n));
    cap.appendChild(document.createTextNode('（価格のある' + xs.length + '機種、' + g.yy + '年・' + g.rr + g.ru + 'で計算）'));
    out.appendChild(cap);
    var wrap = el('div', null, 'kh-wrap'), t = el('table', null, 'kh-t'), th = el('thead'), hr = el('tr'), tb = el('tbody');
    var h0 = el('th', '機種'); h0.scope = 'col'; hr.appendChild(h0);
    sel.forEach(function (x) {
      var h = el('th'), a = el('a');
      h.scope = 'col'; a.href = g.id + '/models/' + x.slug + '.html';
      a.appendChild(el('small', x.mk)); a.appendChild(el('br')); a.appendChild(document.createTextNode(x.model));
      h.appendChild(a); hr.appendChild(h);
    });
    th.appendChild(hr); t.appendChild(th);
    function row(label, cls, fn) {
      var tr = el('tr', null, cls), h = el('th', label);
      h.scope = 'row'; tr.appendChild(h);
      sel.forEach(function (x) { fn(tr, x); });
      tb.appendChild(tr);
    }
    row('総額の順位', '', function (tr, x) { td(tr, x.rank + '位'); });
    row('本体最安値', '', function (tr, x) { td(tr, yen(x.p)); });
    row('年間の' + g.cw, '', function (tr, x) { td(tr, yen(x.a), false, '月' + yen(x.a / 12)); });
    row(g.yy + '年の総額', 'kh-tot', function (tr, x) { td(tr, yen(x.t), true, rnd(x.t - lo) > 0 ? '+' + yen(x.t - lo) : ''); });
    // 仕様（どの機種にも値がない項目は出さない。違う値は太字）
    (d.sp || []).forEach(function (s, k) {
      var vs = sel.map(function (x) { var v = d.sv[x.i] ? d.sv[x.i][k] : ''; return v === '' || v == null ? '' : String(v); });
      if (!vs.some(function (v) { return v !== ''; })) return;
      var diff = vs.some(function (v) { return v !== vs[0]; }), i = 0;
      row(s[0] + (s[1] ? '（' + s[1] + '）' : ''), 'kh-sp', function (tr) { var v = vs[i++]; td(tr, v === '' ? '—' : v, diff); });
    });
    t.appendChild(tb); wrap.appendChild(t); out.appendChild(wrap);
  }
  function load(pick) {
    var gi = +gs.value, ci = +cs.value, g = D[gi], c = g.c[ci], url = g.id + '/class/' + c.id + '.json';
    var done = function (d) {
      if (+gs.value !== gi || +cs.value !== ci) return;
      var xs = rows(g, d), ok = (pick || []).filter(function (s) { return xs.some(function (x) { return x.slug === s; }); });
      cur = { g: g, c: c, d: d, xs: xs };
      fillModels(xs, ok.length ? ok : defaults(xs));
      draw();
    };
    if (cache[url]) return done(cache[url]);
    fetch(url).then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { cache[url] = d; done(d); })
      .catch(function () { out.textContent = ''; out.appendChild(el('p', '機種のデータを読み込めませんでした。', 'note')); });
  }
  var gi0 = 0, ci0 = null, h = decodeURIComponent(location.hash.slice(1)).split('/');
  D.forEach(function (g, i) {
    if (g.id === h[0]) { gi0 = i; g.c.forEach(function (c, j) { if (c.id === h[1]) ci0 = j; }); }
  });
  gs.value = gi0; fillClasses(gi0, ci0);
  gs.addEventListener('change', function () { fillClasses(+gs.value); load(); });
  cs.addEventListener('change', function () { load(); });
  Array.prototype.forEach.call(ms, function (s) { s.addEventListener('change', draw); });
  box.querySelector('.kh-sel').hidden = false;
  if (any) document.getElementById('kh-saved').hidden = false;
  load(ci0 != null && h[2] ? h[2].split(',') : null);
})();
