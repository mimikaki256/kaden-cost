// 炊飯器の電気代のページ：1日の炊飯回数・保温時間の欄（select.sh-n・sh-h、「s」は基準＝行の data-na・data-hb の年間の回数・時間）から、
// 1か月の電気代 .sh-m（data-ck＝炊飯 Wh/回、data-kp＝保温 Wh/h）を書き直す。単価は保存した値（kc:rate、saved_rate.js と同じ）か data-r
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r'));
  var sn = document.querySelector('select.sh-n'), sh = document.querySelector('select.sh-h');
  if (!(r0 > 0) || !sn || !sh) return;
  var rate = r0;
  try { var v = parseFloat(localStorage.getItem('kc:rate')); if (v > 0 && v <= 100) rate = v; } catch (e) {}
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function one(x) { return (Math.round(x * 10) / 10).toFixed(1); }
  function paint() {
    var rows = document.querySelectorAll('tr[data-na]'), i;
    for (i = 0; i < rows.length; i++) {
      var tr = rows[i], na = parseFloat(tr.getAttribute('data-na')), hb = parseFloat(tr.getAttribute('data-hb'));
      var n = sn.value === 's' ? na : parseFloat(sn.value) * 365, h = sh.value === 's' ? hb : parseFloat(sh.value) * 365;
      tr.querySelectorAll('.sh-m').forEach(function (s) {
        var ck = parseFloat(s.getAttribute('data-ck')), kp = parseFloat(s.getAttribute('data-kp'));
        s.textContent = rnd((ck * n + kp * h) / 12 / 1000 * rate).toLocaleString('ja-JP');
      });
      var c = tr.querySelector('.sh-c');
      if (c) c.textContent = '1日' + (sn.value === 's' ? one(na / 365) : sn.value) + '回・保温' + (sh.value === 's' ? one(hb / 365) : sh.value) + '時間';
    }
  }
  if (rate !== r0) paint();
  sn.addEventListener('change', paint);
  sh.addEventListener('change', paint);
  var box = sn.closest('[hidden]');
  if (box) box.hidden = false;
})();
