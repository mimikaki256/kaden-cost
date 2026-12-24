// 食洗機と手洗いのページ：食器の点数と年間の回数から、食洗機1回の電気代＋水道代と手洗い（水道代だけ）の差、本体を取り戻す年数を出す
// TEARAI（build_site.py の tearai_data）はページ側で定義する。p: [点数, 手洗いの水量 L, 手洗いのお湯のガス m³, [[slug, メーカー, 型番, 本体最安値, kWh/回, L/回], …]]。
// 単価・回数はほかのページで保存した値（recalc.js と同じキー kc:rate・kc:water・kc:gas・kc:uses:<ジャンル>）。お湯のガス代は欄で含めない（電気でお湯を沸かす家）にもできる。並びは build_site.py と同じ（取り戻す年数の短い順）
(function () {
  var D = window.TEARAI, box = document.getElementById('tearai');
  if (!D || !box) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function saved(k, lo, hi, d) { var v = read(k), x = v == null || v === '' ? NaN : parseFloat(v); return x >= lo && x <= hi ? x : d; }
  var rate = saved('kc:rate', 1e-9, 100, D.r), water = saved('kc:water', 0, 2000, D.w), gp = saved('kc:gas', 1e-9, 2000, D.gp),
      su = saved('kc:uses:' + D.g, 1, 1500, D.u);
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function y1(n) { return (rnd(n * 10) / 10).toFixed(1); }
  function yen(n) { return rnd(n).toLocaleString('ja-JP'); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function q(c) { return box.querySelector(c); }
  var sp = q('.ta-p'), iu = q('.ta-u'), ig = q('.ta-g');
  if (su !== D.u) iu.value = Math.floor(su);
  function uses() { var n = parseInt(iu.value, 10); return isFinite(n) && n >= 1 ? Math.min(n, 1500) : D.u; }
  function med(xs) { var s = xs.slice().sort(function (a, b) { return a - b; }), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; }
  function calc(p, u) {
    var hand = p[1] / 1000 * water + (ig.value === '0' ? 0 : p[2] * gp);
    var rows = p[3].map(function (m) {
      var one = m[4] * rate + m[5] / 1000 * water, diff = (hand - one) * u;
      return { m: m, one: one, diff: diff, yrs: diff > 0 ? m[3] / diff : null };
    });
    rows.sort(function (a, b) {
      if ((a.yrs === null) !== (b.yrs === null)) return a.yrs === null ? 1 : -1;
      return (a.yrs || 0) - (b.yrs || 0) || a.m[3] - b.m[3];
    });
    return { hand: hand, rows: rows };
  }
  function yrsTxt(r, tag) {
    if (r.yrs === null) return '<span class="note">取り戻せない</span>';
    if (r.yrs >= D.far) return '<span class="note">' + D.far + '年以上</span>';
    return tag ? '<b>' + y1(r.yrs) + '年</b>' : y1(r.yrs) + '年';
  }
  function diffTxt(d) { return d > 0 ? yen(d) + '円安い' : yen(-d) + '円高い'; }
  function draw() {
    var p = D.p[+sp.value], u = uses();
    if (!p) return;
    var c = calc(p, u), h = '';
    c.rows.forEach(function (r, i) {
      var m = r.m;
      h += '<tr><td class="name"><a href="dishwasher/models/' + esc(m[0]) + '.html"><span class="mk"><span class="sz-no">' + (i + 1) + '</span> ' + esc(m[1]) + '</span> ' + esc(m[2]) + '</a> <span class="note">' + p[0] + '点</span></td>' +
        '<td class="r" data-l="本体最安値">' + yen(m[3]) + '円</td>' +
        '<td class="r" data-l="1回（電気＋水道）">' + y1(r.one) + '円</td>' +
        '<td class="r" data-l="手洗いより1年"><b>' + diffTxt(r.diff) + '</b></td>' +
        '<td class="r" data-l="本体を取り戻す">' + yrsTxt(r, true) + '</td></tr>';
    });
    q('.ta-out').innerHTML = h;
    q('.ta-ans').textContent = '手洗い（水' + p[1] + 'L' + (ig.value === '0' ? '' : '・お湯のガス') + '）は1回' + y1(c.hand) + '円';
    q('.ta-sub').textContent = '食洗機' + c.rows.length + '機種を、本体代を取り戻す年数の短い順に（年' + u + '回）';
    // 点数ごとの表も同じ単価・回数で
    var trs = document.querySelectorAll('#tensuu tr.ta-row');
    D.p.forEach(function (pp, i) {
      var tr = trs[i];
      if (!tr) return;
      var cc = calc(pp, u), b = cc.rows[0];
      tr.querySelector('.ta-h').innerHTML = y1(cc.hand) + '円<br><span class="note">水' + pp[1] + 'L' + (ig.value === '0' ? '' : '・ガス' + pp[2].toFixed(2) + 'm³') + '</span>';
      tr.querySelector('.ta-m').innerHTML = '<b>' + y1(med(cc.rows.map(function (r) { return r.one; }))) + '円</b><br><span class="note">中央値</span>';
      tr.querySelector('.ta-s').innerHTML = '<b>' + diffTxt(med(cc.rows.map(function (r) { return r.diff; }))) + '</b><br><span class="note">中央値</span>';
      tr.querySelector('.ta-b').innerHTML = '<a href="dishwasher/models/' + esc(b.m[0]) + '.html">' + esc(b.m[2]) + '</a><br><span class="note">' +
        (b.yrs === null || b.yrs >= D.far ? yrsTxt(b, false).replace(/<[^>]+>/g, '') : y1(b.yrs) + '年（本体' + yen(b.m[3]) + '円）') + '</span>';
    });
    var uc = document.querySelector('#tensuu .ta-uc');
    if (uc) uc.textContent = '年' + u + '回';
  }
  q('.sz-sel').hidden = false;
  sp.addEventListener('change', draw);
  ig.addEventListener('change', draw);
  iu.addEventListener('input', draw);
  if (rate !== D.r || water !== D.w || gp !== D.gp) { var s = document.getElementById('ta-saved'); if (s) s.hidden = false; }
  if (rate !== D.r || water !== D.w || gp !== D.gp || su !== D.u) draw();
})();
