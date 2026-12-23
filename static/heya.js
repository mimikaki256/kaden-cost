// 部屋の広さからエアコンを選ぶページ：畳数を入れると、足りる冷房能力の帯（guide_table の行）を小さい順に、帯ごとの総額1位と並べる
// HEYA（build_site.py の heya_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 冷房能力 kW, 本体価格, 年間消費電力量,
// 冷房期間消費電力量（ないとき0）, 帯の番号]。t: 帯 [表の文字, 畳数（表より大きい帯は null）, 上限の kW]。n・nc: 帯ごとの機種数（冷房＋暖房・冷房だけ）
// 単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.HEYA, box = document.getElementById('heya');
  if (!D || !box) return;
  var ROWS = 5; // build_site.py の HEYA_ROWS と同じ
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
  var tin = box.querySelector('.hy-t'), kin = box.querySelector('.hy-k'), ans = box.querySelector('.hy-ans'),
      sub = box.querySelector('.hy-sub'), out = box.querySelector('.hy-out'), head = box.querySelectorAll('thead th');
  var last = D.t[D.t.length - 2][1];
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var t = parseFloat(tin.value), k = kin ? +kin.value : 0, cnt = k ? D.nc : D.n;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    if (!isFinite(t) || t <= 0) { ans.textContent = '部屋の広さ（畳）を入れてください'; sub.textContent = ''; return; }
    var by = {};
    D.m.forEach(function (m) {
      var tier = D.t[m[7]], kwh = k ? m[6] : m[5];
      if (!kwh || (tier[1] != null && tier[1] < t)) return;
      var a = kwh * rate, tot = m[4] + a * years, b = by[m[7]];
      if (!b || tot < b.t) by[m[7]] = { m: m, a: a, t: tot };
    });
    var is = Object.keys(by).map(Number).sort(function (a, b) { return a - b; }).slice(0, ROWS);
    if (!is.length) {
      ans.textContent = t + '畳に足りる価格のある機種がありません';
      sub.textContent = '';
      return;
    }
    var t0 = D.t[is[0]];
    ans.textContent = t + '畳なら' + t0[2] + 'から';
    sub.textContent = (t > last ? last + '畳より広い部屋は表の目安の外です。' : '') + '足りる冷房能力の小さい順に、価格のある機種の総額1位';
    is.forEach(function (i) {
      var b = by[i], m = b.m, tier = D.t[i], n = cnt[i], tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', tier[0], 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', (tier[1] != null ? tier[1] + '畳の目安' : last + '畳より広い部屋') + '・' + (n > 1 ? n + '機種中1位' : 'この能力は1機種'), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[4]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  tin.addEventListener('input', draw);
  if (kin) kin.addEventListener('change', draw);
  if (any) { var s = document.getElementById('hy-saved'); if (s) s.hidden = false; draw(); }
})();
