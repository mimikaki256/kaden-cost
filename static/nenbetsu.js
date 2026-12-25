// 使う年数別の総額1位のページ：電気料金単価の欄（input.nb-rate）の単価で、区分ごとに1〜max年の総額1位を出し直す。
// 機種は #nb-data（build_site.py の nenbetsu_data の js。[slug, 型番, 本体, 初期値の単価での電気代, 変わらない分（水道代・ガス代）]、
// 初期値の総額の順）。同じ総額なら先の機種（Python の min と同じ）。初めの値はほかのページで保存した kc:rate、欄の値は保存しない
// （条件は # に残る。static/hash_state.js）。初期値のまま開いたときは生成したHTMLのまま
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r')), max = me && +me.getAttribute('data-max');
  var inp = document.querySelector('input.nb-rate'), src = document.getElementById('nb-data'), data;
  if (!(r0 > 0) || !(max > 0) || !inp || !src) return;
  try { data = JSON.parse(src.textContent); } catch (e) { return; }
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP'); }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var cnt = document.querySelector('.nb-cnt'), last = r0;
  function segs(ms, k) {
    var out = [], y, i, b, bt, t;
    for (y = 1; y <= max; y++) {
      b = -1; bt = Infinity;
      for (i = 0; i < ms.length; i++) {
        t = ms[i][2] + (ms[i][3] * k + ms[i][4]) * y;
        if (t < bt) { bt = t; b = i; }
      }
      if (out.length && out[out.length - 1].i === b) out[out.length - 1].to = y;
      else out.push({ i: b, fr: y, to: y });
    }
    return out;
  }
  function paint() {
    var r = parseFloat(inp.value);
    if (!(r >= 1 && r <= 100)) r = r0;
    if (r === last) return;
    last = r;
    var k = r / r0, n = 0;
    data.forEach(function (g) {
      var sec = document.getElementById(g.g), tb = sec && sec.querySelector('table');
      if (!tb) return;
      var html = '';
      g.c.forEach(function (c) {
        var ss = segs(c.m, k);
        if (ss.length < 2) return;
        n++;
        html += '<tbody><tr class="ycls"><td class="name" colspan="3"><a href="' + g.g + '/class/' + c.id + '.html"><b>' + esc(c.l) +
          '</b></a> <span class="note">価格のある' + c.n + '機種</span></td></tr>';
        ss.forEach(function (s) {
          var m = c.m[s.i], a = m[3] * k + m[4], now = s.fr <= g.y && g.y <= s.to;
          html += '<tr' + (now ? ' class="ytop"' : '') + '><td data-l="使う年数"><b>' + s.fr + (s.to !== s.fr ? '〜' + s.to : '') + '年</b>' +
            (now ? '<br><span class="note">目安の' + g.y + '年はここ</span>' : '') + '</td>' +
            '<td data-l="機種"><a href="' + g.g + '/models/' + m[0] + '.html">' + esc(m[1]) + '</a><br><span class="note"><span>本体 ' + yen(m[2]) +
            '円</span>・<span>年 ' + yen(a) + '円</span></span></td>' +
            '<td class="r" data-l="総額">' + yen(m[2] + a * s.fr) + '円<br><span class="note">' + s.fr + '年使った場合</span></td></tr>';
        });
        html += '</tbody>';
      });
      tb.querySelectorAll('tbody').forEach(function (b) { b.remove(); });
      tb.insertAdjacentHTML('beforeend', html);
      sec.hidden = !html;
      var a = document.querySelector('.ecojump a[href="#' + g.g + '"]');
      if (a) a.hidden = !html;
    });
    if (cnt) cnt.textContent = n;
    document.querySelectorAll('.nb-r').forEach(function (s) { s.textContent = String(r); });
  }
  // 初めの値：ほかのページで保存した電気料金単価（recalc.js と同じキー）
  try {
    var sv = parseFloat(localStorage.getItem('kc:rate'));
    if (sv >= 1 && sv <= 100 && sv !== r0) inp.value = String(sv);
  } catch (e) {}
  paint();
  inp.addEventListener('input', paint);
  inp.addEventListener('change', paint);
  var box = inp.closest('[hidden]');
  if (box) box.hidden = false;
})();
