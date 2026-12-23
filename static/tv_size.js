// 視聴距離からテレビのサイズを選ぶページ：見る距離（m）と画質を入れると、近づいて見られる画面サイズを大きい順に、サイズごとの総額1位と並べる
// TVSIZE（build_site.py の tv_size_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 画面サイズ V型, 0＝4K・1＝ハイビジョン,
// 本体価格, 年間消費電力量, 区分の番号]。単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.TVSIZE, box = document.getElementById('tvsz');
  if (!D || !box) return;
  var K = [1.5, 3], ROWS = 8; // build_site.py の TV_SIZE_K・TV_SIZE_ROWS と同じ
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
  var rate = saved(D.rk, D.r), years = saved('kc:years:' + D.id, D.y, true);
  var din = box.querySelector('.tz-d'), kin = box.querySelector('.tz-k'), ans = box.querySelector('.tz-ans'),
      sub = box.querySelector('.tz-sub'), out = box.querySelector('.tz-out'), head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var d = parseFloat(din.value), k = +kin.value;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    if (!isFinite(d) || d <= 0) { ans.textContent = '見る距離を入れてください'; sub.textContent = ''; return; }
    var lim = d * 100 / (K[k] * D.h), by = {};
    D.m.forEach(function (m) {
      if (m[4] !== k || m[3] > lim + 1e-9) return;
      var a = m[6] * rate, t = m[5] + a * years, b = by[m[3]];
      if (!b) b = by[m[3]] = { n: 0, x: null };
      b.n++;
      if (!b.x || t < b.x.t) b.x = { m: m, a: a, t: t };
    });
    var vs = Object.keys(by).map(Number).sort(function (a, b) { return b - a; }).slice(0, ROWS);
    ans.textContent = d + 'm・' + (k ? 'ハイビジョン' : '4K') + 'なら' + Math.floor(lim + 1e-9) + 'V型まで';
    sub.textContent = vs.length ? '収まる画面サイズの大きい順に、価格のある機種の総額1位' : '';
    if (!vs.length) {
      var tr0 = el('tr'), c0 = el('td', 'この距離に収まる価格のある機種がありません。距離を長くするか、画質を変えてください。', 'name');
      c0.colSpan = 4; tr0.appendChild(c0); out.appendChild(tr0);
      return;
    }
    vs.forEach(function (v) {
      var b = by[v], m = b.x.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', v + 'V型', 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', (v * D.h * K[k] / 100).toFixed(1) + 'mまで近づける・' + (b.n > 1 ? b.n + '機種中1位' : 'この大きさは1機種'), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代', yen(b.x.a), '月 ' + yen(b.x.a / 12));
      td(tr, years + '年総額', yen(b.x.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  din.addEventListener('input', draw);
  kin.addEventListener('change', draw);
  if (any) { var s = document.getElementById('tz-saved'); if (s) s.hidden = false; draw(); }
})();
