// 家じゅうの電気代のページ：家電ごとに大きさと台数を選ぶと、中央値の機種と総額1位の機種の年間電気代の合計を計算し直す
// USET（build_site.py の home_energy_data）はページ側で定義する。単価・年数・回数は、ほかのページで保存した値（recalc.js と同じキー）を使う
(function () {
  var D = window.USET, box = document.getElementById('uset');
  if (!D || !D.length || !box) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function saved(k, def, int) {
    var v = read(k), n = v == null || v === '' ? NaN : int ? parseInt(v, 10) : parseFloat(v);
    if (isFinite(n) && n > 0) { any = true; return n; }
    return def;
  }
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function diff(n) { var r = rnd(n); return r > 0 ? '年' + yen(n) + '安い' : r < 0 ? '年' + yen(-n) + '高い' : '同じ'; }
  var any = false, rate = saved('kc:rate', 31), water = saved('kc:water', null);  // 31＝build_site.py の DEFAULT_RATE
  D.forEach(function (g) {
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の電力量（回数のジャンルは1回の電力量×回数）と、総額の比べ方に使う年間の費用（水道代も含む。計算の順番は recalc.js と同じ）
    g.kwh = function (k) { return g.u != null ? k * g.uu : k; };
    g.cost = function (m) { return g.u != null ? m[4] * g.uu * rate + m[5] * g.uu / 1000 * (g.ww || 0) : m[4] * rate; };
  });
  function best(g, c) {
    var b = null;
    c.m.forEach(function (m) { var t = m[3] + g.cost(m) * g.yy; if (!b || t < b.t) b = { m: m, t: t }; });
    return b.m;
  }
  function money(td, text, sub) {
    td.textContent = ''; td.appendChild(el('b', text));
    if (sub) { td.appendChild(document.createElement('br')); td.appendChild(el('span', sub, 'note')); }
  }
  var rows = box.querySelectorAll('tbody tr[data-i]');
  function draw() {
    var sm = 0, sb = 0;
    rows.forEach(function (tr) {
      var g = D[tr.dataset.i], c = g.c[tr.querySelector('.ue-c').value], k = +tr.querySelector('.ue-k').value,
          m = best(g, c), med = g.kwh(c.md) * rate * k, bc = g.kwh(m[4]) * rate * k;
      var b = tr.querySelector('.ue-b'), a = el('a');
      a.href = g.id + '/models/' + m[2] + '.html';
      a.appendChild(el('span', m[0], 'mk')); a.appendChild(document.createTextNode(' ' + m[1]));
      b.textContent = ''; b.appendChild(a);
      if (k) { b.appendChild(document.createElement('br')); b.appendChild(el('span', '年' + yen(bc), 'note')); }
      var md = tr.querySelector('.ue-m'), dd = tr.querySelector('.ue-d');
      if (k) { money(md, '年' + yen(med)); money(dd, diff(med - bc)); }
      else { md.textContent = ''; md.appendChild(el('span', '―', 'note')); dd.textContent = ''; dd.appendChild(el('span', '―', 'note')); }
      tr.classList.toggle('off', !k);
      sm += med; sb += bc;
    });
    money(box.querySelector('.ue-sm'), '年' + yen(sm), '月' + yen(sm / 12));
    money(box.querySelector('.ue-sb'), '年' + yen(sb), '月' + yen(sb / 12));
    money(box.querySelector('.ue-sd'), diff(sm - sb));
    var lm = document.getElementById('ue-lm'), lb = document.getElementById('ue-lb');
    if (lm) lm.textContent = '年' + yen(sm);
    if (lb) lb.textContent = '年' + yen(sb);
  }
  rows.forEach(function (tr) {
    tr.querySelector('td.name .note').hidden = true;
    tr.querySelector('.ue-in').hidden = false;
    tr.querySelectorAll('select').forEach(function (s) { s.addEventListener('change', draw); });
  });
  if (any) {
    var s = document.getElementById('ue-saved'), c = box.querySelector('.ue-cond');
    if (s) s.hidden = false;
    if (c) c.hidden = true;
  }
  draw();
})();
