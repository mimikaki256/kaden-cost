// 人数から洗濯機の容量を選ぶページ：人数を選ぶと、要る容量（f：1人あたり kg・足す kg）以上の機種を総額（電気代＋水道代）の安い順に並べる
// NINZU_W（build_site.py の ninzu_w_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 洗濯容量 kg, 1＝ドラム式, 本体価格, 1回の電力量 kWh, 1回の水量 L]
// 単価・回数・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.NINZU_W, box = document.getElementById('ninzu-w');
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
  // build_site.py の ninzu_w_need と同じ（小数1桁）
  function need(n) { return Math.round((D.f[0] * n + D.f[1]) * 10) / 10; }
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true),
      uses = saved('kc:uses:' + D.id, D.u, true), water = saved('kc:water', D.w);
  var nin = box.querySelector('.nw-n'), typ = box.querySelector('.nw-t'), ans = box.querySelector('.nw-ans'),
      sub = box.querySelector('.nw-sub'), out = box.querySelector('.nw-out'), head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var n = parseInt(nin.value, 10), k = need(n), t = typ.value;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    ans.textContent = n + '人なら' + k + 'kg以上';
    // 計算の順番は build_site.py と同じ（電力量×回数×単価＋水量×回数÷1000×水道単価）
    var xs = D.m.filter(function (m) { return m[3] >= k && (t === '' || String(m[4]) === t); }).map(function (m) {
      var a = m[6] * uses * rate + m[7] * uses / 1000 * water;
      return { m: m, a: a, t: m[5] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = t === '1' ? 'ドラム式の' : t === '0' ? '縦型の' : '';
    if (!xs.length) { sub.textContent = 'この容量以上の' + kind + '価格のある機種がありません'; return; }
    sub.textContent = 'この容量以上の' + kind + '価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, i) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(i + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + 'kg・' + (m[4] ? 'ドラム式' : '縦型'), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代＋水道代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  nin.addEventListener('change', draw);
  typ.addEventListener('change', draw);
  if (any) { var s = document.getElementById('nw-saved'); if (s) s.hidden = false; draw(); }
})();
