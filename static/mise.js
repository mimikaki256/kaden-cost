// 店で見つけた価格で総額の順位を調べるページ：型番（models.json。build_site.py の find_data）と本体価格を入れると、
// 同じ区分の価格のある機種（<ジャンル>/class/<区分>.json）の中での総額の順位と、総額1位・3位以内・10位以内に入る本体価格の上限を出す。
// 家電ごとの単価・年数・回数は KURABE（build_site.py の kurabe_data）と、ほかのページで保存した値（recalc.js と同じキー）。
// URL の #型番/価格 で開ける（入力を変えると書き換える）
(function () {
  var D = window.KURABE, TOPS = window.MISE_TOPS || [1, 3, 10], box = document.getElementById('msk');
  if (!D || !box || !window.fetch) return;
  var q = document.getElementById('ms-q'), pin = document.getElementById('ms-p'), list = document.getElementById('ms-list'),
      out = document.getElementById('ms-out');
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
  // search.js の norm と同じ（全角・半角、大文字・小文字、区切りの違いを無視）
  function norm(s) { return s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, ''); }
  function slug(s) { return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  var water = saved('kc:water', null), G = {};
  D.forEach(function (g) {
    g.rr = saved(g.rk, g.r);
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の費用（回数のジャンルは1回の量×回数＋水道代。計算の順番は recalc.js と同じ）
    g.cost = function (m) { return g.u != null ? m[5] * g.uu * g.rr + (m[6] || 0) * g.uu / 1000 * (g.ww || 0) : m[4] * g.rr; };
    G[g.id] = g;
  });
  var rows = null, cache = {}, cur = null;

  function load() {
    return fetch(box.getAttribute('data-src')).then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (d) {
      rows = [];
      d.forEach(function (f) {
        var g = G[f.id];
        if (!g) return;
        f.m.forEach(function (x) {
          // x = [メーカーの番号, 型番, 区分の番号, 本体最安値, 年間の費用（初期値）, 区分の中の総額の順位, slug, 色違いなどの型番]
          var cid = x[2] < 0 ? '' : f.cu[x[2]], c = null;
          g.c.forEach(function (y) { if (y.id === cid) c = y; });
          rows.push({ g: g, c: c, cl: x[2] < 0 ? '' : f.c[x[2]], mk: f.mk[x[0]], model: x[1], slug: x[6] || slug(x[1]), p: x[3], ac: x[4],
            n: norm(x[1]), v: (x[7] || []).map(norm) });
        });
      });
    });
  }
  function find(s) {
    var k = norm(s);
    if (k.length < 2) return [];
    var hit = [];
    rows.forEach(function (r) {
      var names = [r.n].concat(r.v), best = -1;
      names.forEach(function (n) { var t = n === k ? 0 : n.indexOf(k) === 0 ? 1 : n.indexOf(k) > 0 ? 2 : -1; if (t >= 0 && (best < 0 || t < best)) best = t; });
      if (best >= 0) hit.push({ r: r, s: best });
    });
    hit.sort(function (a, b) { return a.s - b.s || a.r.n.length - b.r.n.length; });
    return hit;
  }
  function msg(t) { out.textContent = ''; out.appendChild(el('p', t, 'note')); }
  function hash() {
    if (!cur) return;
    var p = parseInt(pin.value, 10);
    history.replaceState(null, '', '#' + encodeURIComponent(cur.model) + (p > 0 ? '/' + p : ''));
  }
  function pick(r, keepPrice) {
    cur = r;
    list.textContent = '';
    q.value = r.model;
    if (!keepPrice) pin.value = r.p > 0 ? r.p : '';
    if (!r.c) return msg(r.mk + ' ' + r.model + 'は、同じ大きさで価格のある機種が少なく、順位を出せません。');
    var url = r.g.id + '/class/' + r.c.id + '.json';
    var done = function (d) { if (cur === r) draw(r, d); };
    if (cache[url]) return done(cache[url]);
    fetch(url).then(function (x) { if (!x.ok) throw x.status; return x.json(); })
      .then(function (d) { cache[url] = d; done(d); })
      .catch(function () { msg('機種のデータを読み込めませんでした。'); });
  }
  function search() {
    if (!rows) return;
    var hit = find(q.value);
    list.textContent = '';
    if (!hit.length) { cur = null; return msg(norm(q.value).length < 2 ? '型番を2文字以上入れてください。' : '見つかりません（' + D.map(function (g) { return g.n; }).join('・') + 'の型番から探します）。'); }
    if (hit[0].s === 0 && (hit.length === 1 || hit[1].s > 0)) return pick(hit[0].r);
    out.textContent = '';
    hit.slice(0, 8).forEach(function (h) {
      var li = el('li'), b = el('button');
      b.type = 'button';
      b.appendChild(el('b', h.r.model));
      b.appendChild(document.createTextNode(' ' + h.r.mk + '・' + h.r.g.n + (h.r.cl ? '・' + h.r.cl : '')));
      b.addEventListener('click', function () { pick(h.r); hash(); pin.focus(); });
      li.appendChild(b); list.appendChild(li);
    });
    if (hit.length > 8) list.appendChild(el('li', 'ほか' + (hit.length - 8) + '機種。型番をもう少し入れてください。', 'note'));
  }
  function draw(r, d) {
    var g = r.g, Y = g.yy, mine = null, others = [];
    d.m.forEach(function (m) {
      var a = g.cost(m), x = { slug: m[0], mk: d.mk[m[1]], model: m[2], p: m[3], a: a, t: m[3] + a * Y };
      if (m[0] === r.slug) mine = x; else others.push(x);
    });
    others.sort(function (a, b) { return a.t - b.t; });
    // この機種の年間の費用：価格のある機種は区分の .json の量から。価格のない機種は models.json の初期値の費用を、保存した単価・回数の比で直す
    // （水道代のある家電は電気代と水道代に分けられないので、単価を保存していても初期値のまま＝注記を出す）
    var a, approx = false;
    if (mine) a = mine.a;
    else {
      a = r.ac;
      if (g.u == null) a = r.ac * g.rr / g.r;
      else if (g.w == null) a = r.ac * (g.rr / g.r) * (g.uu / g.u);
      else { a = r.ac * g.uu / g.u; approx = g.rr !== g.r || g.ww !== g.w; }
    }
    out.textContent = '';
    if (!others.length) return msg('同じ大きさに比べる機種がありません。');
    var P = parseInt(pin.value, 10), has = P > 0, run = a * Y, T = P + run;
    var cap = el('p', null, 'ms-cap');
    var link = el('a'); link.href = g.id + '/models/' + r.slug + '.html'; link.textContent = r.mk + ' ' + r.model;
    cap.appendChild(link);
    cap.appendChild(document.createTextNode('（' + r.cl + 'の' + g.n + '、年間の' + g.cw + ' ' + yen(a) + '・' + Y + '年で' + yen(run) + '）'));
    out.appendChild(cap);
    if (has) {
      var rank = 1;
      others.forEach(function (x) { if (x.t < T) rank++; });
      var top = others[0], res = el('div', null, 'ms-res');
      var b = el('p', null, 'ms-big');
      b.appendChild(document.createTextNode(yen(P) + 'なら ' + Y + '年の総額 '));
      b.appendChild(el('b', yen(T)));
      b.appendChild(document.createTextNode('・'));
      b.appendChild(el('b', (others.length + 1) + '機種中 ' + rank + '位'));
      res.appendChild(b);
      var s = el('p', null, 'note');
      if (rank === 1) s.textContent = '総額1位の' + top.model + '（' + yen(top.t) + '）より' + yen(top.t - T) + '安い';
      else {
        s.appendChild(document.createTextNode('総額1位は'));
        var ta = el('a', top.model); ta.href = g.id + '/models/' + top.slug + '.html';
        s.appendChild(ta);
        s.appendChild(document.createTextNode('（本体' + yen(top.p) + '・総額' + yen(top.t) + '）で、差は' + yen(T - top.t)));
      }
      if (r.p > 0 && P !== r.p) s.appendChild(document.createTextNode('。Yahoo!ショッピングの最安値' + yen(r.p) + 'より' + yen(Math.abs(P - r.p)) + (P < r.p ? '安い' : '高い')));
      res.appendChild(s);
      out.appendChild(res);
    }
    // 総額1位・3位以内・10位以内に入る本体価格（同じ総額の機種より安ければ入る）
    var t = el('table', null, 'ms-t'), tb = el('tbody'), th = el('thead'), hr = el('tr');
    ['この順位に入るには', '本体価格'].forEach(function (h) { var c = el('th', h); c.scope = 'col'; hr.appendChild(c); });
    th.appendChild(hr); t.appendChild(th);
    TOPS.forEach(function (k) {
      if (k > others.length) return;
      var lim = others[k - 1].t - run, tr = el('tr'), h = el('th', k === 1 ? '総額1位' : k + '位以内');
      h.scope = 'row'; tr.appendChild(h);
      var td = el('td');
      if (lim < 1) td.textContent = '本体0円でも届かない';
      else {
        var up = Math.ceil(lim) - 1;
        td.appendChild(el('b', yen(up) + 'まで'));
        if (has) td.appendChild(el('small', P <= up ? 'いまの価格で入る' : 'あと' + yen(P - up) + '安ければ'));
      }
      if (has && lim >= 1 && P <= Math.ceil(lim) - 1) tr.className = 'ok';
      tr.appendChild(td); tb.appendChild(tr);
    });
    t.appendChild(tb);
    out.appendChild(t);
    // 同じ大きさの機種を総額の順に見る（価格のある機種は区分ページのその行へ。recalc.js の jumpRow）
    var more = el('p', null, 'ms-more'), ma = el('a');
    ma.href = g.id + '/class/' + r.c.id + '.html' + (mine ? '#r-' + r.slug : '');
    ma.textContent = r.cl + 'の' + g.n + 'の総額ランキング（' + (others.length + 1) + '機種）を見る →';
    more.appendChild(ma);
    out.appendChild(more);
    if (approx) out.appendChild(el('p', 'この機種はYahoo!に価格がないため、年間の費用は初期値の単価で計算しています。', 'note'));
  }

  var timer = null;
  q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(search, 200); });
  pin.addEventListener('input', function () {
    if (!cur || !cur.c) return;
    var url = cur.g.id + '/class/' + cur.c.id + '.json';
    if (cache[url]) draw(cur, cache[url]);
    hash();
  });
  box.hidden = false;
  if (any) document.getElementById('ms-saved').hidden = false;
  // 型番に「/」を含む機種（LED電球 LDA4L-G/K40V1 など）は %2F で入っているので、分けてから戻す
  var h = location.hash.slice(1).split('/').map(function (x) { try { return decodeURIComponent(x); } catch (e) { return x; } });
  if (h.length > 1) h = /^\d+$/.test(h[h.length - 1]) ? [h.slice(0, -1).join('/'), h[h.length - 1]] : [h.join('/')];
  load().then(function () {
    if (h[0]) q.value = h[0];
    var hit = find(q.value);
    if (hit.length && hit[0].s === 0) {
      var p = parseInt(h[1], 10);
      if (h[0] && p > 0) pin.value = p;
      pick(hit[0].r, h[0] && p > 0);
    } else search();
  }).catch(function () { msg('機種のデータを読み込めませんでした。'); });
})();
