// 電気代だけの金額（本体価格・年数を含まない）を、ほかのページで保存した電気料金単価（recalc.js と同じキー kc:rate）で書き換える。
// 金額は <span class="sr-v" data-v="初期値の単価での値" data-d="小数の桁">、単価の表示は <span class="sr-r">（build_site.py の ey・eyr）。
// data-a は単価で変わらない足し算の分（本体価格など）、data-i="1" は単価に反比例する値（取り戻す年数など）。
// 初期値の単価は <script data-r> に書く。data-n はお知らせの後ろに足す1文（初期値のままの表など）。保存した値がないか初期値と同じなら何もしない
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r'));
  if (!(r0 > 0)) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var v = read('kc:rate'), rate = v == null || v === '' ? NaN : parseFloat(v);
  if (!(rate > 0 && rate <= 100) || rate === r0) return;
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  var k = rate / r0, i, e, list = document.querySelectorAll('.sr-v');
  for (i = 0; i < list.length; i++) {
    e = list[i];
    var v0 = parseFloat(e.getAttribute('data-v')), d = +e.getAttribute('data-d') || 0;
    var x = e.getAttribute('data-i') ? v0 / k : v0 * k + (parseFloat(e.getAttribute('data-a')) || 0);
    e.textContent = d ? (rnd(x * Math.pow(10, d)) / Math.pow(10, d)).toFixed(d) : rnd(x).toLocaleString('ja-JP');
  }
  list = document.querySelectorAll('.sr-r');
  for (i = 0; i < list.length; i++) list[i].textContent = String(rate);
  var p = document.createElement('p'), b = document.createElement('button');
  p.className = 'saved';
  p.textContent = '保存した単価（' + rate + '円/kWh）で計算中（初期値は' + r0 + '円/kWh）' + (me.getAttribute('data-n') || '');
  b.type = 'button'; b.textContent = '初期値に戻す';
  b.onclick = function () { try { localStorage.removeItem('kc:rate'); } catch (e) {} location.reload(); };
  p.appendChild(b);
  var lead = document.querySelector('section.lead');
  if (lead) lead.appendChild(p);
})();
