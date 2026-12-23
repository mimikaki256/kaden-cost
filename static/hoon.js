// ごはんの保温と電子レンジのあたため直しのページ：炊飯器・電子レンジの区分、保温の時間、あたためる回数から電気代を比べる
// HOON（build_site.py の hoon_data）はページ側で定義する。rice: [id, 名前, 保温 Wh/h, 炊飯 Wh/回]、mw: [id, 名前, あたため1回 Wh]。
// 単価はほかのページで保存した値（recalc.js と同じキー kc:rate）
(function () {
  var D = window.HOON, box = document.getElementById('hoon');
  if (!D || !box) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var v = read('kc:rate'), sv = v == null || v === '' ? NaN : parseFloat(v),
      rate = isFinite(sv) && sv > 0 ? sv : D.r;
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen1(n) { return (rnd(n * 10) / 10).toFixed(1) + '円'; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function q(c) { return box.querySelector(c); }
  function int(e, max) { var n = parseInt(e.value, 10); return isFinite(n) && n >= 0 ? Math.min(n, max) : 0; }
  var sr = q('.ho-r'), sm = q('.ho-m'), ih = q('.ho-h'), inn = q('.ho-n');
  function draw() {
    var r = D.rice[+sr.value], m = D.mw[+sm.value], h = int(ih, 48), n = int(inn, 10);
    if (!r || !m) return;
    var k = r[2] * h / 1000 * rate, w = m[2] * n / 1000 * rate;
    q('.ho-l1').textContent = '保温 ' + h + '時間';
    q('.ho-l2').textContent = 'レンジ ' + n + '回';
    q('.ho-k').textContent = yen1(k);
    q('.ho-w').textContent = yen1(w);
    q('.ho-ky').textContent = yen(k * 365);
    q('.ho-wy').textContent = yen(w * 365);
    var d = Math.abs(k - w);
    q('.ho-ans').textContent = rnd(d * 10) === 0 ? 'ほぼ同じ' : (k > w ? 'レンジ' : '保温') + 'のほうが1回' + yen1(d) + '安い';
    q('.ho-sub').textContent = n ? '保温' + (rnd(m[2] * n / r[2] * 10) / 10) + '時間でレンジ' + n + '回分' : 'あたためる回数が0回のとき';
  }
  q('.sz-sel').hidden = false;
  [sr, sm].forEach(function (e) { e.addEventListener('change', draw); });
  [ih, inn].forEach(function (e) { e.addEventListener('input', draw); });
  if (rate !== D.r) { var s = document.getElementById('ho-saved'); if (s) s.hidden = false; }
  draw();
})();
