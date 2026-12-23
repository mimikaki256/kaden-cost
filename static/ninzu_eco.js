// 人数からエコキュートのタンク容量を選ぶページ：人数を選ぶと、目安の表（三菱電機公式）の行の容量以上の機種を総額の安い順に並べる
// NINZU_E（build_site.py の ninzu_e_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, タンク容量 L, 1＝寒冷地用, 1＝薄型, 本体価格, 年間消費電力量 kWh]
// rows: [人数の下限, 上限, 1日のお湯の量, 要る容量 L, タンク容量の文字]。単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.NINZU_E, box = document.getElementById('ninzu-e');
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
  // build_site.py の ninzu_e_row と同じ
  function pick(n) {
    var cand = [], up = [];
    D.rows.forEach(function (r, i) { if (r[0] <= n && n <= r[1]) { cand.push(i); if (r[1] === n) up.push(i); } });
    return D.rows[up.length ? up[up.length - 1] : cand[0]];
  }
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true);
  var nin = box.querySelector('.ne-n'), reg = box.querySelector('.ne-c'), typ = box.querySelector('.ne-t'),
      ans = box.querySelector('.ne-ans'), sub = box.querySelector('.ne-sub'), out = box.querySelector('.ne-out'),
      head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var n = parseInt(nin.value, 10), r = pick(n), c = parseInt(reg.value, 10), t = typ.value;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    ans.textContent = n + '人なら' + r[3] + 'L以上';
    var xs = D.m.filter(function (m) {
      return m[4] === c && m[3] >= r[3] * D.tol && (t === '' || String(m[5]) === t);
    }).map(function (m) {
      var a = m[7] * rate;
      return { m: m, a: a, t: m[6] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = (c ? '寒冷地用の' : '一般地用の') + (t === '1' ? '薄型の' : '');
    if (!xs.length) { sub.textContent = 'この容量以上の' + kind + '価格のある機種がありません'; return; }
    sub.textContent = 'この容量以上の' + kind + '価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, i) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(i + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + 'L' + (m[5] ? '・薄型' : ''), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[6]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  nin.addEventListener('change', draw);
  reg.addEventListener('change', draw);
  typ.addEventListener('change', draw);
  if (any) { var s = document.getElementById('ne-saved'); if (s) s.hidden = false; draw(); }
})();
