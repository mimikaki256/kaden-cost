// 節電の工夫で下がる電気代のページ（setsuden-kouka.html）：印（input.sd-c）を付けた工夫の「1年」の金額を足し、下の帯（#sdsum）に1年・1か月の合計を出す。
// 金額は各行の1年の <span class="sr-v" data-v data-w>（初期値の単価での値）から、保存した単価（kc:rate・kc:water、saved_rate.js と同じ）で計算する。
// 印はページの順の番号を URL の # に「x0-3-12」の形で残す（共有・ブックマーク用。見出しへの # とは重ならない）。印は保存しない
(function () {
  var me = document.currentScript, box = document.getElementById('sdsum');
  var cs = Array.prototype.slice.call(document.querySelectorAll('input.sd-c'));
  if (!me || !box || !cs.length) return;
  var r0 = parseFloat(me.getAttribute('data-r')), w0 = parseFloat(me.getAttribute('data-w'));
  function saved(k, lo, hi) {
    var v = null;
    try { v = localStorage.getItem(k); } catch (e) {}
    var x = v == null || v === '' ? NaN : parseFloat(v);
    return x >= lo && x <= hi ? x : NaN;
  }
  var rate = saved('kc:rate', 1e-9, 100), water = w0 > 0 ? saved('kc:water', 0, 2000) : NaN;
  var k = r0 > 0 && !isNaN(rate) ? rate / r0 : 1, kw = w0 > 0 && !isNaN(water) ? water / w0 : 1;
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(x) { return rnd(x).toLocaleString('ja-JP'); }
  function val(c) {
    var tr = c.closest('tr'), s = tr && tr.querySelector('td[data-l="1年"] .sr-v');
    if (!s) return 0;
    return (parseFloat(s.getAttribute('data-v')) || 0) * k + (parseFloat(s.getAttribute('data-w')) || 0) * kw;
  }
  var v = box.querySelector('.sdv'), m = box.querySelector('.sdm'), t = box.querySelector('.sdt'), x = box.querySelector('.sdx');
  function paint(keep) {
    var sum = 0, on = [];
    cs.forEach(function (c, i) {
      var tr = c.closest('tr');
      if (tr) tr.classList.toggle('sdon', c.checked);
      if (c.checked) { sum += val(c); on.push(i); }
    });
    t.textContent = on.length ? '印を付けた' + on.length + 'つの工夫の合計' : '印を付けた工夫の合計';
    v.textContent = yen(sum) + '円';
    m.textContent = on.length ? '（1か月 ' + yen(sum / 12) + '円）' : '';
    x.hidden = !on.length;
    if (keep || !window.history || !history.replaceState) return;
    var u = location.pathname + location.search + (on.length ? '#x' + on.join('-') : '');
    history.replaceState(null, '', u);
  }
  // 読み込み：# が「x番号-番号…」のときだけ印を付ける（見出しの id への # はそのまま）
  var h = location.hash.slice(1);
  if (/^x\d+(-\d+)*$/.test(h)) {
    h.slice(1).split('-').forEach(function (n) { var c = cs[+n]; if (c) c.checked = true; });
  }
  cs.forEach(function (c) { c.addEventListener('change', function () { paint(false); }); });
  x.addEventListener('click', function () { cs.forEach(function (c) { c.checked = false; }); paint(false); });
  box.hidden = false;
  paint(true);
})();
