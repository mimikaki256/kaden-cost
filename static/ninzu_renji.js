// 人数から電子レンジの庫内容量を選ぶページ：人数を選ぶと、目安の表（アイリスオーヤマ公式）の行の容量の範囲に入る機種を総額の安い順に並べる
// NINZU_R（build_site.py の ninzu_r_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 総庫内容量 L, 1＝オーブンつき, 本体価格, 年間消費電力量 kWh]
// rows: [人数の下限, 上限（null＝以上）, 容量の下限, 上限（null＝以上）, 1＝上限を含まない, 容量の文字]。単価・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.NINZU_R, box = document.getElementById('ninzu-r');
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
  function pick(n) {
    for (var i = 0; i < D.rows.length; i++) { var r = D.rows[i]; if (r[0] <= n && (r[1] == null || n <= r[1])) return r; }
    return D.rows[D.rows.length - 1];
  }
  // build_site.py の ninzu_r_in と同じ
  function inR(r, v) { return v >= r[2] && (r[3] == null || (r[4] ? v < r[3] : v <= r[3])); }
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true);
  var nin = box.querySelector('.nr-n'), ov = box.querySelector('.nr-o'),
      ans = box.querySelector('.nr-ans'), sub = box.querySelector('.nr-sub'), out = box.querySelector('.nr-out'),
      head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var n = parseInt(nin.value, 10), r = pick(n), o = ov.value;
    out.textContent = '';
    head[3].textContent = years + '年総額';
    ans.textContent = n + '人' + (n >= D.hi ? '以上' : '') + 'なら' + r[5];
    var xs = D.m.filter(function (m) {
      return inR(r, m[3]) && (o === '' || String(m[4]) === o);
    }).map(function (m) {
      var a = m[6] * rate;
      return { m: m, a: a, t: m[5] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = o === '1' ? 'オーブンレンジの' : o === '0' ? '単機能レンジの' : '';
    if (!xs.length) { sub.textContent = 'この容量の' + kind + '価格のある機種がありません'; return; }
    sub.textContent = 'この容量の' + kind + '価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, i) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(i + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + 'L・' + (m[4] ? 'オーブン' : '単機能'), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  nin.addEventListener('change', draw);
  ov.addEventListener('change', draw);
  if (any) { var s = document.getElementById('nr-saved'); if (s) s.hidden = false; draw(); }
})();
