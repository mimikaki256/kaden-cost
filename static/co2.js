// 家電のCO2排出量のページ：電気1kWhあたりのCO2の欄（input.co-kg）の係数で、.co-v の kg を書き直す。
// .co-v の data-k は kWh、data-f は k（10kg未満は小数1桁、ほかは整数）・i（整数）・r（data-y＝行の中央値の kWh が10kg未満なら小数1桁）。
// 初期値（data-kg）のままなら生成したHTMLのまま。欄の値は保存しない（条件は # に残る。static/hash_state.js）
(function () {
  var me = document.currentScript, k0 = me && parseFloat(me.getAttribute('data-kg'));
  var inp = document.querySelector('input.co-kg');
  if (!(k0 > 0) || !inp) return;
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function d1(v) { return (rnd(v * 10) / 10).toFixed(1); }
  function int(v) { return rnd(v).toLocaleString('ja-JP'); }
  function paint() {
    var c = parseFloat(inp.value);
    if (!(c > 0 && c <= 2)) c = k0;
    document.querySelectorAll('.co-v').forEach(function (el) {
      var v = parseFloat(el.getAttribute('data-k')) * c, f = el.getAttribute('data-f');
      if (!isFinite(v)) return;
      if (f === 'i') el.textContent = int(v);
      else if (f === 'r' && parseFloat(el.getAttribute('data-y')) * c < 10) el.textContent = d1(v);
      else el.textContent = Math.abs(v) < 10 ? d1(v) : int(v);
    });
  }
  inp.addEventListener('input', paint);
  inp.addEventListener('change', paint);
  var box = inp.closest('[hidden]');
  if (box) box.hidden = false;
})();
