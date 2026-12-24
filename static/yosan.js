// 予算別の総額1位のページ（yosan-betsu.html）：本体の予算の欄（input.ys-b）を入れると、区分ごとに本体がその予算までの行のうち
// いちばん下（＝予算内で総額が最も安い機種。行は本体の安い順で、下ほど総額が安い）に印（tr.ysel）を付け、予算を超える行を薄く（tr.yover）する。
// 区分のどの機種も予算を超えるときは区分の行に「予算内の機種なし」。行の本体価格は tr[data-p]。値は保存しない（条件は # に残る）
(function () {
  var inp = document.querySelector('.ysb input.ys-b'), msg = document.querySelector('.ysb .ys-m');
  if (!inp) return;
  inp.parentNode.parentNode.hidden = false;
  var bodies = Array.prototype.slice.call(document.querySelectorAll('section.ysb table tbody'));
  function yen(n) { return Math.round(n).toLocaleString('ja-JP'); }
  function clear(tb) {
    tb.querySelectorAll('tr.ysel, tr.yover').forEach(function (tr) { tr.classList.remove('ysel', 'yover'); });
    tb.querySelectorAll('.ys-tag').forEach(function (e) { e.parentNode.removeChild(e); });
  }
  function paint() {
    var b = parseFloat(inp.value), on = b > 0, hit = 0;
    bodies.forEach(function (tb) {
      clear(tb);
      if (!on) return;
      var rows = tb.querySelectorAll('tr[data-p]'), sel = null;
      rows.forEach(function (tr) {
        if (parseFloat(tr.getAttribute('data-p')) <= b) sel = tr; else tr.classList.add('yover');
      });
      var tag = document.createElement('span');
      tag.className = 'ys-tag';
      if (sel) {
        hit++;
        sel.classList.add('ysel');
        tag.textContent = '予算内1位';
        sel.querySelector('td').insertBefore(tag, sel.querySelector('td').firstChild);
      } else {
        var c = tb.querySelector('tr.ycls td');
        tag.textContent = '予算内の機種なし（いちばん安い本体 ' + yen(parseFloat(rows[0].getAttribute('data-p'))) + '円）';
        tag.className = 'ys-tag ys-no';
        if (c) c.appendChild(tag);
      }
    });
    if (msg) {
      msg.hidden = !on;
      msg.textContent = on ? '本体' + yen(b) + '円までで選べるのは ' + bodies.length + '区分中 ' + hit + '区分。「予算内1位」がその予算で総額が最も安い機種です。' : '';
    }
  }
  inp.addEventListener('input', paint);
  inp.addEventListener('change', paint);
  if (inp.value) paint();
})();
