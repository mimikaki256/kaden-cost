// 一人暮らしの家電4点のページ：大きさを選び直すと、総額1位・本体最安の機種と合計を計算し直す
// HSET（build_site.py の set_data）はページ側で定義する。単価・年数・回数は、ほかのページで保存した値（recalc.js と同じキー）を使う
(function () {
  // HSET = {yp: 店へのリンクの共通の頭, g: [ジャンル…]}。区分の s は機種（m）と同じ並びのリンクの残り（なければ空）
  var H = window.HSET || {}, D = H.g, box = document.getElementById('hset');
  if (!D || !D.length || !box) return;
  D.forEach(function (g) { g.c.forEach(function (c) { c.m.forEach(function (m, i) { var s = c.s && c.s[i]; m.y = s ? H.yp + s : ''; }); }); });
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function saved(k, def, int) {
    var v = read(k), n = v == null || v === '' ? NaN : int ? parseInt(v, 10) : parseFloat(v);
    if (isFinite(n) && n > 0) { any = true; return n; }
    return def;
  }
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）。初期値の表と1円もずれないように
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  var any = false, rate = saved('kc:rate', 31), water = saved('kc:water', null);  // 31＝build_site.py の DEFAULT_RATE
  // ジャンルごとの年数・回数と、機種の年間の費用（計算の順番は build_site.py・recalc.js と同じ）
  D.forEach(function (g) {
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    g.cost = function (m) { return g.u != null ? m[4] * g.uu * rate + m[5] * g.uu / 1000 * g.ww : m[4] * rate; };
  });
  function pick(g, c) {
    var best = null, cheap = null;
    c.m.forEach(function (m) {
      var a = g.cost(m), t = m[3] + a * g.yy, x = { m: m, a: a, t: t };
      if (!best || t < best.t) best = x;
      if (!cheap || m[3] < cheap.m[3] || (m[3] === cheap.m[3] && a < cheap.a)) cheap = x;
    });
    return { best: best, cheap: cheap };
  }
  function cell(td, g, x) {
    td.textContent = '';
    var a = el('a'); a.href = g.id + '/models/' + x.m[2] + '.html';
    a.appendChild(el('span', x.m[0], 'mk')); a.appendChild(document.createTextNode(' ' + x.m[1]));
    td.appendChild(a); td.appendChild(document.createElement('br'));
    td.appendChild(el('span', '本体 ' + yen(x.m[3]), 'note')); td.appendChild(document.createElement('br'));
    td.appendChild(el('span', (g.w != null ? '電気＋水道' : '電気代') + ' 年' + yen(x.a), 'note'));
    td.appendChild(document.createElement('br'));
    td.appendChild(el('b', yen(x.t))); td.appendChild(el('span', '（' + g.yy + '年）', 'note'));
    if (x.m.y) {  // 店へのリンク（hitori.html の cell と同じ形）
      var y = el('a', 'Yahoo!', 'amzmini yh');
      y.href = x.m.y; y.rel = 'sponsored nofollow noopener'; y.target = '_blank'; y.setAttribute('aria-label', 'Yahoo!ショッピングで見る');
      td.appendChild(document.createElement('br')); td.appendChild(y);
    }
  }
  function money(td, n, sub) {
    td.textContent = ''; td.appendChild(el('b', yen(n)));
    if (sub) { td.appendChild(document.createElement('br')); td.appendChild(el('span', sub, 'note')); }
  }
  var rows = box.querySelectorAll('tbody tr[data-i]');
  function draw() {
    var sb = 0, sp = 0, bb = 0, bp = 0;
    rows.forEach(function (tr) {
      var g = D[tr.dataset.i], sel = tr.querySelector('select'), c = g.c[sel.value], r = pick(g, c);
      tr.querySelector('td.name .note').textContent = '';
      cell(tr.querySelector('.hs-b'), g, r.best);
      var same = r.cheap.m === r.best.m, p = tr.querySelector('.hs-p');
      if (same) { p.textContent = ''; p.appendChild(el('span', '同じ機種', 'note')); } else cell(p, g, r.cheap);
      money(tr.querySelector('.hs-d'), same ? 0 : r.cheap.t - r.best.t);
      sb += r.best.t; sp += r.cheap.t; bb += r.best.m[3]; bp += r.cheap.m[3];
    });
    money(box.querySelector('.hs-sb'), sb, '本体 ' + yen(bb));
    money(box.querySelector('.hs-sp'), sp, '本体 ' + yen(bp));
    money(box.querySelector('.hs-sd'), sp - sb);
    var lb = document.getElementById('hs-lb'), lc = document.getElementById('hs-lc');
    if (lb) lb.textContent = yen(sb);
    if (lc) lc.textContent = yen(sp);
    budget(sb, bp);
  }
  // 本体の予算の中で選ぶ：家電ごとに、本体の安い順でそれより安い機種のどれよりも総額が安い機種だけを候補にし（build_site.py の set_frontier）、
  // 本体の合計が予算以下で総額の合計が最も安い組み合わせ（同じなら本体の合計が安いほう。build_site.py の set_budget と同じ）
  var bud = document.getElementById('hbud'), byen = document.getElementById('hb-yen');
  function front(g, c) {
    var xs = c.m.map(function (m) { var a = g.cost(m); return { m: m, a: a, t: m[3] + a * g.yy }; });
    xs.sort(function (x, y) { return x.m[3] - y.m[3] || x.t - y.t; });
    var out = [];
    xs.forEach(function (x) { if (!out.length || x.t < out[out.length - 1].t) out.push(x); });
    return out;
  }
  function combo(ls, cap) {
    var rest = [], best = null, i;
    rest[ls.length] = 0;
    for (i = ls.length - 1; i >= 0; i--) rest[i] = rest[i + 1] + ls[i][0].m[3];
    (function go(i, p, t, pk) {
      if (i === ls.length) {
        if (!best || t < best.t || (t === best.t && p < best.p)) best = { t: t, p: p, pk: pk.slice() };
        return;
      }
      for (var j = 0; j < ls[i].length; j++) {
        var x = ls[i][j], q = p + x.m[3];
        if (q + rest[i + 1] > cap) break;
        pk.push(x); go(i + 1, q, t + x.t, pk); pk.pop();
      }
    })(0, 0, 0, []);
    return best;
  }
  function budget(sb, bp) {
    if (!bud || !byen) return;
    var gs = [], ls = [];
    rows.forEach(function (tr) { var g = D[tr.dataset.i]; gs.push(g); ls.push(front(g, g.c[tr.querySelector('select').value])); });
    var cap = parseFloat(byen.value), res = document.getElementById('hb-res'), tds = bud.querySelectorAll('td.hb-m');
    var b = isFinite(cap) ? combo(ls, cap) : null;
    res.textContent = '';
    if (!b) {
      res.appendChild(document.createTextNode('本体の安さで選んでも合計' + yen(bp) + 'かかります。予算を増やしてください。'));
      tds.forEach(function (td) { td.textContent = '—'; });
      return;
    }
    res.appendChild(document.createTextNode('本体' + yen(cap) + 'までで総額が最も安い組み合わせは'));
    res.appendChild(el('strong', yen(b.t)));
    res.appendChild(document.createTextNode('（本体 ' + yen(b.p) + '）。' +
      (rnd(b.t) > rnd(sb) ? '総額で選ぶより' + yen(b.t - sb) + '高くなります。' : '総額で選んだ組み合わせと同じです。')));
    tds.forEach(function (td, i) { cell(td, gs[i], b.pk[i]); });
  }
  if (byen) byen.addEventListener('input', function () { draw(); });
  rows.forEach(function (tr) {
    var sel = tr.querySelector('select');
    sel.hidden = false;
    sel.addEventListener('change', draw);
  });
  if (any) {
    var s = document.getElementById('hs-saved'), c = box.querySelector('.hs-cond');
    if (s) s.hidden = false;
    if (c) c.hidden = true;
  }
  draw();
})();
