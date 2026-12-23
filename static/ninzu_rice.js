// お茶碗の杯数から炊飯器を選ぶページ：杯数を選ぶと（0.5合＝お茶碗約1杯。パナソニック公式）、その合数が炊ける機種を総額の安い順に並べる
// NINZU_RICE（build_site.py の ninzu_rice_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 炊ける合, 1＝IH式, 本体価格, 年間消費電力量 kWh]
// 単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.NINZU_RICE, box = document.getElementById('ninzu-rice');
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
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true);
  var hai = box.querySelector('.nc-h'), ov = box.querySelector('.nc-o'),
      ans = box.querySelector('.nc-ans'), sub = box.querySelector('.nc-sub'), out = box.querySelector('.nc-out'),
      head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var h = parseInt(hai.value, 10), need = h / 2, o = ov.value;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    ans.textContent = h + '杯なら' + need + '合以上';
    var xs = D.m.filter(function (m) {
      return m[3] >= need && (o === '' || String(m[4]) === o);
    }).map(function (m) {
      var a = m[6] * rate;
      return { m: m, a: a, t: m[5] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = o === '1' ? 'IH式の' : o === '0' ? 'マイコン式などの' : '';
    if (!xs.length) { sub.textContent = need + '合以上炊ける' + kind + '価格のある機種がありません'; return; }
    sub.textContent = need + '合以上炊ける' + kind + '価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, i) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(i + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + '合・' + (m[4] ? 'IH式' : 'マイコン式など'), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  hai.addEventListener('change', draw);
  ov.addEventListener('change', draw);
  if (any) { var s = document.getElementById('nc-saved'); if (s) s.hidden = false; draw(); }
})();
