// 1回の電気代・水道代のページ：ジャンルごとの「週の回数」（select.ik-n、data-n0 は基準の年間の回数）から、1か月・1年 .ik-m を書き直す。
// data-s="med" は行の機種ごとの1回の電気代・水道代（tr の data-te・data-tw。初期値の単価）の合計の中央値、data-y="1" なら1年、
// data-be・data-bw は総額1位の機種の1回の電気代・水道代。単価は保存した値（kc:rate・kc:water、saved_rate.js と同じ）か data-r・data-w
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r')), w0 = me && parseFloat(me.getAttribute('data-w'));
  var sels = document.querySelectorAll('select.ik-n');
  if (!(r0 > 0) || !sels.length) return;
  function saved(k, lo, hi) { try { var v = localStorage.getItem(k), x = v == null || v === '' ? NaN : parseFloat(v); return x >= lo && x <= hi ? x : NaN; } catch (e) { return NaN; } }
  var r = saved('kc:rate', 1e-9, 100), w = w0 > 0 ? saved('kc:water', 0, 2000) : NaN;
  var k = isNaN(r) ? 1 : r / r0, kw = isNaN(w) ? 1 : w / w0, moved = k !== 1 || kw !== 1;
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function nums(s) { return (s || '').split(' ').filter(Boolean).map(parseFloat); }
  function med(tr) {
    var te = nums(tr.getAttribute('data-te')), tw = nums(tr.getAttribute('data-tw'));
    var t = te.map(function (a, j) { return a * k + (tw[j] || 0) * kw; }).sort(function (a, b) { return a - b; }), n = t.length;
    return n ? (n % 2 ? t[(n - 1) / 2] : (t[n / 2 - 1] + t[n / 2]) / 2) : NaN;
  }
  function paint(sel) {
    var sec = sel.closest('section'), uses = parseFloat(sel.value) * 365 / 7;
    if (!sec || !(uses > 0)) return;
    sec.querySelectorAll('tr[data-te]').forEach(function (tr) {
      var m = med(tr);
      tr.querySelectorAll('.ik-m').forEach(function (s) {
        var one = s.hasAttribute('data-be') ? parseFloat(s.getAttribute('data-be')) * k + parseFloat(s.getAttribute('data-bw') || 0) * kw : m;
        if (isNaN(one)) return;
        s.textContent = rnd(one * uses / (s.getAttribute('data-y') ? 1 : 12)).toLocaleString('ja-JP');
      });
    });
  }
  Array.prototype.forEach.call(sels, function (sel) {
    var n0 = parseFloat(sel.getAttribute('data-n0'));
    // 基準の回数が週の整数でなければ（年365回以外）、選んだときだけ書き直す
    if (moved || Math.abs(parseFloat(sel.value) * 365 / 7 - n0) > 0.5) paint(sel);
    sel.addEventListener('change', function () { paint(sel); });
    var box = sel.closest('[hidden]');
    if (box) box.hidden = false;
  });
})();
