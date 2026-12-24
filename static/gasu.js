// ガスコンロのガス代のページ：都市ガス・LPガスの単価の欄（input.gu-c・gu-l）から、ガス代（.gu-v）と総額1位（td[data-ms]）を書き直す。
// .gu-v の data-m は年間ガス消費量（都市ガスの m³）、data-t は c（都市ガス）か l（LPガス。data-q＝都市ガスとLPガスの熱量の比を掛けた m³）、
// data-x は m（1か月）・y（1年）・n（使用年数分 data-y）。td[data-ms] は順位の順の [slug, 型番, 本体, m³]（build_site.py の gasu_data）。
// 都市ガスの単価の初めの値は、ほかのページで保存した値（kc:gas、ガステーブルのランキングと同じ）。この欄の値は保存しない（条件は # に残る）
(function () {
  var me = document.currentScript, c0 = me && parseFloat(me.getAttribute('data-c')), l0 = me && parseFloat(me.getAttribute('data-l'));
  var q = me && parseFloat(me.getAttribute('data-q')), Y = me && parseFloat(me.getAttribute('data-y')), G = me && me.getAttribute('data-g');
  var ic = document.querySelector('input.gu-c'), il = document.querySelector('input.gu-l');
  if (!(c0 > 0) || !(l0 > 0) || !(q > 0) || !(Y > 0) || !ic || !il) return;
  try { var v = parseFloat(localStorage.getItem('kc:gas')); if (v > 0 && v <= 2000 && v !== c0) ic.value = v; } catch (e) {}
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(x) { return rnd(x).toLocaleString('ja-JP'); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return '&#' + ch.charCodeAt(0) + ';'; }); }
  function val(el, d0) { var x = parseFloat(el.value); return x > 0 ? x : d0; }
  function link(m) { return '<a href="' + G + '/models/' + encodeURIComponent(m[0]) + '.html">' + esc(m[1]) + '</a>'; }
  function best(ms, k) {
    var b = null, bt = Infinity;
    ms.forEach(function (m) { var t = m[2] + m[3] * k * Y; if (t < bt) { bt = t; b = m; } });
    return [b, bt];
  }
  function paint() {
    var c = val(ic, c0), l = val(il, l0), kl = q * l;
    document.querySelectorAll('.gu-v').forEach(function (el) {
      var m = parseFloat(el.getAttribute('data-m')), x = el.getAttribute('data-x');
      el.textContent = yen(m * (el.getAttribute('data-t') === 'l' ? kl : c) * (x === 'm' ? 1 / 12 : x === 'n' ? Y : 1));
    });
    var k = document.querySelector('.gu-k'); if (k) k.textContent = (Math.round(kl / c * 10) / 10).toFixed(1);
    document.querySelectorAll('td[data-ms]').forEach(function (td) {
      var ms; try { ms = JSON.parse(td.getAttribute('data-ms')); } catch (e) { return; }
      if (!ms.length) return;
      var cb = best(ms, c), lb = best(ms, kl), b = cb[0];
      var h = link(b) + '<br><span class="note"><span>本体 ' + yen(b[2]) + '円</span>・<span>都市ガスで総額 ' + yen(cb[1]) +
        '円</span>・<span>LPガスで ' + yen(b[2] + b[3] * kl * Y) + '円</span></span>';
      if (lb[0] !== b) h += '<br><span class="note">LPガスの単価では ' + link(lb[0]) + ' が1位（総額 ' + yen(lb[1]) + '円）</span>';
      td.innerHTML = h;
    });
  }
  if (val(ic, c0) !== c0) paint();
  ic.addEventListener('input', paint);
  il.addEventListener('input', paint);
  var box = ic.closest('[hidden]');
  if (box) box.hidden = false;
})();
