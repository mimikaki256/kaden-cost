// 部屋の広さから除湿機を選ぶページ：畳数と建物（木造・鉄筋）を選ぶと、目安の表（rows）の行から要る除湿能力を出し、それ以上の機種を総額の安い順に並べる
// HEYA_J（build_site.py の heya_j_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 定格除湿能力 L/日, 除湿方式, 本体価格, 1回の電力量 kWh]
// rows: [除湿能力の下限, [木造の下限, 上限], [鉄筋の下限, 上限], 表の能力の文字]。単価・回数・年数はほかのページで保存した値（recalc.js と同じキー）
(function () {
  var D = window.HEYA_J, box = document.getElementById('heya-j');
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
  // build_site.py の heya_j_need と同じ：上限（○畳未満）より狭い最初の行
  function need(t, k) {
    for (var i = 0; i < D.rows.length; i++) if (t < D.rows[i][1 + k][1]) return i;
    return -1;
  }
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true), uses = saved('kc:uses:' + D.id, D.u, true);
  var sel = box.querySelector('.hj-t'), kin = box.querySelector('.hj-k'), met = box.querySelector('.hj-m'),
      ans = box.querySelector('.hj-ans'), sub = box.querySelector('.hj-sub'), out = box.querySelector('.hj-out'),
      head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var t = parseInt(sel.value, 10), k = parseInt(kin.value, 10), mv = met ? met.value : '', i = need(t, k);
    out.textContent = '';
    head[3].textContent = years + '年総額';
    var where = (k ? '鉄筋' : '木造') + t + '畳';
    if (i < 0) { ans.textContent = where + 'は目安の表の範囲外'; sub.textContent = ''; return; }
    var lo = D.rows[i][0];
    ans.textContent = where + 'なら' + lo + 'L/日以上';
    // 計算の順番は build_site.py と同じ（電力量×回数×単価）
    var xs = D.m.filter(function (m) { return m[3] >= lo - 1e-9 && (mv === '' || m[4] === mv); }).map(function (m) {
      var a = m[6] * uses * rate;
      return { m: m, a: a, t: m[5] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = mv ? mv + '式の' : '';
    if (!xs.length) { sub.textContent = 'この能力以上の' + kind + '価格のある機種がありません'; return; }
    sub.textContent = 'この能力以上の' + kind + '価格のある' + xs.length + '機種から、総額の安い順に';
    xs.slice(0, ROWS).forEach(function (b, n) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(n + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3] + 'L/日' + (m[4] ? '・' + m[4] : ''), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  sel.addEventListener('change', draw);
  kin.addEventListener('change', draw);
  if (met) met.addEventListener('change', draw);
  if (any) { var s = document.getElementById('hj-saved'); if (s) s.hidden = false; draw(); }
})();
