// 人数から冷蔵庫の容量を選ぶページ：人数を選ぶと、容量の目安（f：1人あたり L・常備品の下限・上限・予備）の範囲に入る機種を総額の安い順に並べる
// NINZU（build_site.py の ninzu_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 定格内容積 L, 本体価格, 年間消費電力量]
// 単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.NINZU, box = document.getElementById('ninzu');
  if (!D || !box) return;
  var ROWS = 5; // build_site.py の NINZU_ROWS と同じ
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
  // build_site.py の ninzu_range と同じ
  function range(n) { var f = D.f; return [f[0] * n + f[1] + f[3], f[0] * n + f[2] + f[3]]; }
  var rate = saved(D.rk, D.r), years = saved('kc:years:' + D.id, D.y, true);
  var nin = box.querySelector('.nz-n'), ans = box.querySelector('.nz-ans'), sub = box.querySelector('.nz-sub'),
      out = box.querySelector('.nz-out'), head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var n = parseInt(nin.value, 10), r = range(n);
    out.textContent = '';
    head[3].textContent = years + '年総額';
    ans.textContent = n + '人なら' + r[0] + '～' + r[1] + 'L';
    var xs = D.m.filter(function (m) { return m[3] >= r[0] && m[3] <= r[1]; }).map(function (m) {
      var a = m[5] * rate;
      return { m: m, a: a, t: m[4] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    if (!xs.length) { sub.textContent = 'この容量の価格のある機種がありません'; return; }
    sub.textContent = 'この容量の価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, i) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(i + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + 'L', 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[4]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  nin.addEventListener('change', draw);
  if (any) { var s = document.getElementById('nz-saved'); if (s) s.hidden = false; draw(); }
})();
