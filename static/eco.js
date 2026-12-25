// 電気代が安い機種のページ：電気料金単価の欄（input.ec-rate）の単価で、区分ごとに総額1位・総額の上位10機種のうち電気代などが最も安い機種・
// 本体が高い分・年間で安い分・差額を取り戻す年数を出し直す。機種は #ec-data（build_site.py の eco_data の js。
// [slug, 型番, メーカー, 本体, 年間消費電力量, 水道代]、初期値の総額の順。どの単価（data-lo〜data-hi の0.1円ごと）でも上位10に入りうる機種だけ）。
// 総額は build_site.py と同じ順の計算、同じ総額なら先の機種。欄の値は0.1円単位に丸める。初めの値はほかのページで保存した kc:rate、
// 欄の値は保存しない（条件は # に残る。static/hash_state.js）。初期値のまま開いたときは生成したHTMLのまま
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r'));
  var top = me && +me.getAttribute('data-top'), far = me && +me.getAttribute('data-far');
  var lo = me && +me.getAttribute('data-lo'), hi = me && +me.getAttribute('data-hi');
  var inp = document.querySelector('input.ec-rate'), src = document.getElementById('ec-data'), data;
  if (!(r0 > 0) || !(top > 0) || !inp || !src) return;
  try { data = JSON.parse(src.textContent); } catch (e) { return; }
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP'); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function med(a) { a = a.slice().sort(function (x, y) { return x - y; }); var n = a.length; return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; }
  var last = r0, fixed = document.querySelector('.ec-fixed');
  function cell(m, cls, tail) {
    return '<a href="' + cls + '/models/' + m.s + '.html">' + esc(m.md) + '</a><br><span class="note">' + esc(m.mk) + '・本体 ' + yen(m.p) +
      '円<br>年 ' + yen(m.a) + '円' + (tail || '') + '</span>';
  }
  function paint() {
    var r = Math.round(parseFloat(inp.value) * 10) / 10;
    if (!(r >= lo && r <= hi)) r = r0;
    if (r === last) return;
    last = r;
    var nSame = 0, pays = [];
    data.forEach(function (g) {
      var sec = document.getElementById(g.g), tb = sec && sec.querySelector('tbody');
      if (!tb) return;
      var html = '';
      g.c.forEach(function (c) {
        var ms = c.m.map(function (x, i) {
          var a = x[4] * r + x[5];
          return { s: x[0], md: x[1], mk: x[2], p: x[3], a: a, t: x[3] + a * g.y, i: i };
        }).sort(function (x, y) { return x.t - y.t || x.i - y.i; });
        var best = ms[0], rk = 1, eco = ms[0], j;
        for (j = 1; j < Math.min(top, ms.length); j++) {
          if (ms[j].a < eco.a || (ms[j].a === eco.a && ms[j].p < eco.p)) { eco = ms[j]; rk = j + 1; }
        }
        var same = eco === best, dp = eco.p - best.p, dc = best.a - eco.a, pay = !same && dc > 0 ? dp / dc : null, dt = eco.t - best.t;
        if (same) nSame++; else if (pay !== null) pays.push(pay);
        html += '<tr' + (same ? ' class="same"' : '') + '><td class="name"><a href="' + g.g + '/class/' + c.id + '.html"><b>' + esc(c.l) +
          '</b></a><span class="note">価格のある' + c.n + '機種</span></td><td data-l="' + esc(g.cw) + 'が最安">' + cell(eco, g.g, '・総額' + rk + '位') + '</td>';
        if (same) {
          html += '<td data-l="総額1位"><b>同じ機種</b><br><span class="note">総額 ' + yen(best.t) + '円</span></td>' +
            '<td class="r" data-l="本体が高い分">―</td><td class="r" data-l="年間で安い分">―</td><td class="r" data-l="取り戻す">―</td>';
        } else {
          html += '<td data-l="総額1位">' + cell(best, g.g) + '</td><td class="r" data-l="本体が高い分">' + yen(dp) + '円</td>' +
            '<td class="r" data-l="年間で安い分">' + yen(dc) + '円</td><td class="r" data-l="取り戻す">' +
            (pay === null ? '―' : pay >= far ? far + '年以上' : '約' + (rnd(pay * 10) / 10).toFixed(1) + '年') +
            '<br><span class="note">' + g.y + '年の総額は' + (dt > 0 ? yen(dt) + '円高い' : '同じ') + '</span></td>';
        }
        html += '</tr>';
      });
      tb.innerHTML = html;
    });
    // リードの数：出し直さない区分（ガスのジャンル）の分は生成したときの値（.ec-fixed の data-same・data-pays）を足す
    if (fixed) {
      nSame += +fixed.getAttribute('data-same') || 0;
      (fixed.getAttribute('data-pays') || '').split(' ').filter(Boolean).forEach(function (v) { pays.push(parseFloat(v)); });
    }
    var ns = document.querySelector('.ec-same'), mp = document.querySelector('.ec-pay'), mpb = document.querySelector('.ec-payb');
    if (ns) ns.textContent = nSame;
    if (mp) mp.textContent = pays.length ? rnd(med(pays)) : '';
    if (mpb) mpb.hidden = !pays.length;
    document.querySelectorAll('.ec-r').forEach(function (s) { s.textContent = String(r); });
  }
  // 初めの値：ほかのページで保存した電気料金単価（recalc.js と同じキー）
  try {
    var sv = Math.round(parseFloat(localStorage.getItem('kc:rate')) * 10) / 10;
    if (sv >= lo && sv <= hi && sv !== r0) inp.value = String(sv);
  } catch (e) {}
  paint();
  inp.addEventListener('input', paint);
  inp.addEventListener('change', paint);
  var box = inp.closest('[hidden]');
  if (box) box.hidden = false;
})();
