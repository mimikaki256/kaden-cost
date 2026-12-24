// 電子レンジの電気代のページ：1日のあたため回数・週のオーブン回数の欄（select.rj-n・rj-k、「s」は基準＝省エネ法の年間加熱回数 data-u・data-o）から、
// 1か月・1年の電気代（.rj-m・.rj-y）を書き直す。行の data-ms は機種ごとの「レンジ部,オーブン部,待機」の kWh/年を「;」でつないだもの（中央値の機種）、
// 総額1位の .rj-m は自分の data-ms（1機種）。単価は保存した値（kc:rate、saved_rate.js と同じ）か data-r
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r'));
  var U = me && parseFloat(me.getAttribute('data-u')), O = me && parseFloat(me.getAttribute('data-o'));
  var sn = document.querySelector('select.rj-n'), sk = document.querySelector('select.rj-k');
  if (!(r0 > 0) || !(U > 0) || !(O > 0) || !sn || !sk) return;
  var rate = r0;
  try { var v = parseFloat(localStorage.getItem('kc:rate')); if (v > 0 && v <= 100) rate = v; } catch (e) {}
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function one(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function yen(x) { return rnd(x).toLocaleString('ja-JP'); }
  function kwh(ms, n, k) {
    var xs = ms.split(';').map(function (t) {
      var p = t.split(',').map(parseFloat);
      return p[0] / U * n + p[1] / O * k + p[2];
    }).sort(function (a, b) { return a - b; });
    var h = xs.length >> 1;
    return xs.length % 2 ? xs[h] : (xs[h - 1] + xs[h]) / 2;
  }
  function paint() {
    var n = sn.value === 's' ? U : parseFloat(sn.value) * 365, k = sk.value === 's' ? O : parseFloat(sk.value) * 365 / 7;
    var rows = document.querySelectorAll('tr[data-ms]'), i;
    for (i = 0; i < rows.length; i++) {
      var tr = rows[i], m = kwh(tr.getAttribute('data-ms'), n, k) / 12 * rate;
      tr.querySelectorAll('.rj-m').forEach(function (s) {
        var own = s.getAttribute('data-ms');
        s.textContent = yen(own ? kwh(own, n, k) / 12 * rate : m);
      });
      var y = tr.querySelector('.rj-y'); if (y) y.textContent = yen(m * 12);
      var c = tr.querySelector('.rj-c');
      if (c) c.innerHTML = '1日' + (sn.value === 's' ? one(U / 365) : sn.value) + '回<br>オーブン週' + (sk.value === 's' ? one(O / 365 * 7) : sk.value) + '回';
    }
  }
  if (rate !== r0) paint();
  sn.addEventListener('change', paint);
  sk.addEventListener('change', paint);
  var box = sn.closest('[hidden]');
  if (box) box.hidden = false;
})();
