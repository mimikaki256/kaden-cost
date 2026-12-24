// 機種を選んで比べるページ：家電・大きさ・3機種までを選ぶと、本体・年間の費用・総額・順位と仕様を1つの表に並べる
// KURABE（build_site.py の kurabe_data）はページ側で定義する。機種の値は <ジャンル>/class/<区分>.json
// （m: [slug, メーカーの番号, 型番, 本体価格, 年間の量, (1回の電力量, 1回の水量)]、sp: 仕様の見出しと単位、sv: 機種ごとの仕様の値）。
// 単価・年数・回数はほかのページで保存した値（recalc.js と同じキー）。URL の #ジャンル/区分/機種,機種 で選んだ状態を開ける。
// 機種の欄には、選んだ区分のほかに、となりの区分（g.c の並びで前後）の機種も出す（大きさで迷う人が、違う大きさの機種どうしを比べられるように。順位はそれぞれの区分の中）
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
  function rows(g, d, c) {
    var xs = d.m.map(function (r, i) {
      var a = g.cost(r);
      return { i: i, slug: r[0], mk: d.mk[r[1]], model: r[2], p: r[3], a: a, t: r[3] + a * g.yy, c: c, d: d };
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
  // groups：[{c, xs}]（初めが選んだ区分、続いてとなりの区分）。となりの区分があるときは区分ごとにまとめて出す
  function fillModels(groups, pick) {
    var xs = groups[0].xs;
    Array.prototype.forEach.call(ms, function (s, k) {
      s.textContent = '';
      if (k > 0) { var o0 = el('option', '（選ばない）'); o0.value = ''; s.appendChild(o0); }
      groups.forEach(function (gr) {
        var box = s;
        if (groups.length > 1) { box = el('optgroup'); box.label = gr.c.l + '（' + gr.xs.length + '機種）'; s.appendChild(box); }
        gr.xs.forEach(function (x) { var o = el('option', x.rank + '位 ' + x.mk + ' ' + x.model); o.value = x.slug; box.appendChild(o); });
      });
      s.value = pick[k] || (k > 0 ? '' : xs[0].slug);
      if (!s.value) s.value = k > 0 ? '' : xs[0].slug;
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
    var g = cur.g, c = cur.c, xs = cur.xs, by = {};
    cur.groups.forEach(function (gr) { gr.xs.forEach(function (x) { by[x.slug] = x; }); });
    var sel = [];
    Array.prototype.forEach.call(ms, function (s) { if (s.value && by[s.value] && sel.indexOf(by[s.value]) < 0) sel.push(by[s.value]); });
    if (!sel.length) sel.push(xs[0]);
    try { history.replaceState(null, '', '#' + g.id + '/' + c.id + '/' + sel.map(function (x) { return x.slug; }).join(',')); } catch (e) { /* 書けなくても表は出す */ }
    var lo = Math.min.apply(null, sel.map(function (x) { return x.t; })),
        mixed = sel.some(function (x) { return x.c !== c; }), cls = [];
    sel.forEach(function (x) { if (cls.indexOf(x.c) < 0) cls.push(x.c); });
    out.textContent = '';
    var cap = el('p', null, 'kh-cap');
    cap.appendChild(el('b', cls.map(function (z) { return z.l; }).join('と') + 'の' + g.n));
    cap.appendChild(document.createTextNode('（' + (mixed ? '' : '価格のある' + xs.length + '機種、') + g.yy + '年・' + g.rr + g.ru + 'で計算）'));
    out.appendChild(cap);
    var wrap = el('div', null, 'kh-wrap'), t = el('table', null, 'kh-t'), th = el('thead'), hr = el('tr'), tb = el('tbody');
    var h0 = el('th', '機種'); h0.scope = 'col'; hr.appendChild(h0);
    sel.forEach(function (x) {
      var h = el('th'), a = el('a');
      h.scope = 'col'; a.href = g.id + '/models/' + x.slug + '.html';
      a.appendChild(el('small', x.mk)); a.appendChild(el('br')); a.appendChild(document.createTextNode(x.model));
      h.appendChild(a);
      if (mixed) { h.appendChild(el('br')); h.appendChild(el('small', x.c.l, 'kh-cl')); }
      hr.appendChild(h);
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
    // 区分ごとの .json で仕様の項目が違うことがあるので、見出し（名前＋単位）で合わせる
    var heads = [], keyOf = function (s) { return s[0] + '\t' + (s[1] || ''); };
    [c].concat(cls).forEach(function (z) {
      var dd = z === c ? cur.d : sel.filter(function (x) { return x.c === z; })[0].d;
      (dd.sp || []).forEach(function (s) { if (!heads.some(function (h) { return keyOf(h) === keyOf(s); })) heads.push(s); });
    });
    heads.forEach(function (s) {
      var vs = sel.map(function (x) {
        var k = -1;
        (x.d.sp || []).some(function (t, j) { if (keyOf(t) === keyOf(s)) { k = j; return true; } return false; });
        var v = k >= 0 && x.d.sv[x.i] ? x.d.sv[x.i][k] : '';
        return v === '' || v == null ? '' : String(v);
      });
      if (!vs.some(function (v) { return v !== ''; })) return;
      var diff = vs.some(function (v) { return v !== vs[0]; }), i = 0;
      row(s[0] + (s[1] ? '（' + s[1] + '）' : ''), 'kh-sp', function (tr) { var v = vs[i++]; td(tr, v === '' ? '—' : v, diff); });
    });
    t.appendChild(tb); wrap.appendChild(t);
    if (sel.length >= 2) chart(g, sel);
    out.appendChild(wrap);
  }
  // 使う年数と総額の折れ線（本体＋年間の費用×年。表の上に出す）。総額が入れ替わる年に点、使用年数より先で入れ替わるときは30年まで横軸をのばす
  var NS = 'http://www.w3.org/2000/svg', FAR = 30;
  function sv(tag, at, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in at) e.setAttribute(k, at[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function ticks(lo, hi, n) {
    var raw = (hi - lo) / n, p = Math.pow(10, Math.floor(Math.log(raw) / Math.LN10)), st = p;
    [1, 2, 2.5, 5, 10].some(function (f) { st = f * p; return st >= raw; });
    var r = [];
    for (var v = Math.ceil(lo / st) * st; v <= hi + st * 1e-9; v += st) r.push(v);
    return r;
  }
  function short(n) { return n >= 10000 ? (Math.round(n / 1000) / 10).toLocaleString('ja-JP') + '万' : rnd(n).toLocaleString('ja-JP'); }
  function chart(g, sel) {
    var cross = [];
    sel.forEach(function (x, i) {
      sel.slice(i + 1).forEach(function (y) {
        var lo = x.p < y.p ? x : y, hi = lo === x ? y : x;  // lo＝本体が安いほう
        if (lo.p === hi.p || lo.a <= hi.a) return;          // 本体も年間の費用も安い（ずっと安い）ときは入れ替わらない
        cross.push({ lo: lo, hi: hi, t: (hi.p - lo.p) / (lo.a - hi.a) });
      });
    });
    var Y = g.yy;
    cross.forEach(function (z) { if (z.t > Y && z.t <= FAR) Y = Math.min(FAR, Math.ceil(z.t) + 1); });
    var fig = el('figure', null, 'kh-fig'), W = Math.max(300, Math.round(out.clientWidth || 600)), H = Math.round(Math.min(360, Math.max(230, W * 0.5)));
    var L = 54, R = 12, T = 22, B = 40, pw = W - L - R, ph = H - T - B;
    var y0 = Math.min.apply(null, sel.map(function (x) { return x.p; })), y1 = Math.max.apply(null, sel.map(function (x) { return x.p + x.a * Y; }));
    var py = (y1 - y0) * 0.08 || y1 * 0.1 || 1;
    y0 = Math.max(0, y0 - py); y1 += py;
    function X(v) { return L + pw * v / Y; }
    function V(v) { return T + ph * (y1 - v) / (y1 - y0); }
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H });
    ticks(0, Y, W < 500 ? 5 : 8).forEach(function (v) {
      svg.appendChild(sv('line', { x1: X(v), y1: T, x2: X(v), y2: T + ph, 'class': 'gl' }));
      svg.appendChild(sv('text', { x: X(v), y: T + ph + 16, 'text-anchor': 'middle' }, v));
    });
    ticks(y0, y1, 4).forEach(function (v) {
      svg.appendChild(sv('line', { x1: L, y1: V(v), x2: L + pw, y2: V(v), 'class': 'gl' }));
      svg.appendChild(sv('text', { x: L - 6, y: V(v) + 4, 'text-anchor': 'end' }, short(v)));
    });
    svg.appendChild(sv('rect', { x: L, y: T, width: pw, height: ph, 'class': 'ax' }));
    if (Y > g.yy) {
      svg.appendChild(sv('line', { x1: X(g.yy), y1: T, x2: X(g.yy), y2: T + ph, 'class': 'yy' }));
      svg.appendChild(sv('text', { x: X(g.yy) - 4, y: T + 14, 'text-anchor': 'end', 'class': 'axl' }, g.yy + '年'));
    }
    svg.appendChild(sv('text', { x: L - 6, y: T - 8, 'text-anchor': 'start', 'class': 'axl' }, '総額（円）'));
    svg.appendChild(sv('text', { x: L + pw, y: H - 2, 'text-anchor': 'end', 'class': 'axl' }, '使う年数 →'));
    sel.forEach(function (x, i) {
      var ln = sv('line', { x1: X(0), y1: V(x.p).toFixed(1), x2: X(Y), y2: V(x.p + x.a * Y).toFixed(1), 'class': 'ln k' + i });
      ln.appendChild(sv('title', {}, x.mk + ' ' + x.model + '：本体' + yen(x.p) + '＋年' + yen(x.a)));
      svg.appendChild(ln);
    });
    cross.forEach(function (z) {
      if (z.t > Y) return;
      var c = sv('circle', { cx: X(z.t).toFixed(1), cy: V(z.lo.p + z.lo.a * z.t).toFixed(1), r: 4.5, 'class': 'cx' });
      c.appendChild(sv('title', {}, (Math.round(z.t * 10) / 10) + '年で総額が入れ替わる'));
      svg.appendChild(c);
    });
    fig.appendChild(svg);
    fig.setAttribute('role', 'img');
    fig.setAttribute('aria-label', '使う年数と総額（' + sel.map(function (x) { return x.model; }).join('・') + '）');
    var lg = el('figcaption', null, 'kh-lg');
    sel.forEach(function (x, i) {
      var s = el('span');
      s.appendChild(el('i', null, 'k' + i));
      s.appendChild(document.createTextNode(x.model));
      lg.appendChild(s);
    });
    fig.appendChild(lg);
    out.appendChild(fig);
    // 入れ替わる年（本体が安いほうが、何年目から総額で高くなるか）
    var ul = el('ul', null, 'kh-cx');
    cross.sort(function (a, b) { return a.t - b.t; }).forEach(function (z) {
      var li = el('li'), t = Math.round(z.t * 10) / 10;
      li.appendChild(el('b', z.lo.model));
      li.appendChild(document.createTextNode(' は本体が' + yen(z.hi.p - z.lo.p) + '安いが、' + (z.t > FAR ? FAR + '年たっても' : z.t < 1 ? '1年たたずに' : '約' + t + '年で') + ' '));
      li.appendChild(el('b', z.hi.model));
      li.appendChild(document.createTextNode(z.t > FAR ? ' より総額が安いまま' : ' に総額で抜かれる' + (z.t > g.yy ? '（' + g.yy + '年より先）' : '')));
      ul.appendChild(li);
    });
    if (!cross.length) ul.appendChild(el('li', '選んだ機種どうしで総額の順番が入れ替わる年はありません（本体も' + g.cw + 'も安い機種が、ずっと安い）。'));
    out.appendChild(ul);
  }
  function get(url) {
    if (cache[url]) return Promise.resolve(cache[url]);
    return fetch(url).then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { cache[url] = d; return d; });
  }
  function load(pick) {
    var gi = +gs.value, ci = +cs.value, g = D[gi], c = g.c[ci];
    var near = [g.c[ci - 1], g.c[ci + 1]].filter(Boolean);
    get(g.id + '/class/' + c.id + '.json').then(function (d) {
      // となりの区分は読めなくても、選んだ区分だけで表を出す
      return Promise.all(near.map(function (z) { return get(g.id + '/class/' + z.id + '.json').catch(function () { return null; }); }))
        .then(function (ds) {
          if (+gs.value !== gi || +cs.value !== ci) return;
          var xs = rows(g, d, c), groups = [{ c: c, xs: xs }];
          ds.forEach(function (dz, k) { if (dz && dz.m && dz.m.length) groups.push({ c: near[k], xs: rows(g, dz, near[k]) }); });
          var all = [];
          groups.forEach(function (gr) { all = all.concat(gr.xs); });
          var ok = (pick || []).filter(function (s) { return all.some(function (x) { return x.slug === s; }); });
          cur = { g: g, c: c, d: d, xs: xs, groups: groups };
          fillModels(groups, ok.length ? ok : defaults(xs));
          draw();
        });
    }).catch(function () { out.textContent = ''; out.appendChild(el('p', '機種のデータを読み込めませんでした。', 'note')); });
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
