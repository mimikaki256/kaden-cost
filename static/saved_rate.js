// 電気代だけの金額（本体価格・年数を含まない）を、ほかのページで保存した電気料金単価（recalc.js と同じキー kc:rate）で書き換える。
// 金額は <span class="sr-v" data-v="初期値の単価での値" data-d="小数の桁">、単価の表示は <span class="sr-r">（build_site.py の ey・eyr）。
// data-a は単価で変わらない足し算の分（本体価格など）、data-i="1" は単価に反比例する値（取り戻す年数など。data-hs も付けば時間にも反比例）、
// data-w は水道料金単価（kc:water）に比例する分。水道の単価の表示は <span class="sr-rw">（eyw）。
// 機種ごとの電気代・水道代の並び（tr の data-te・data-tw）から出す中央値・最小・最大は <span class="sr-t" data-s="med|min|max">、
// .sr-t の data-x は掛ける数（年間の回数など）、data-d は小数の桁（なしは1）。差と取り戻す年数は .sr-c・.sr-y（下の説明）。
// その中央値のセクションの中の最小は <span class="sr-m" data-g="セクションのid">（1回の電気代のページ）。
// 初期値の単価は <script data-r>（水道は data-w）に書く。data-n はお知らせの後ろに足す1文（初期値のままの表など）。保存した値がないか初期値と同じなら何もしない
(function () {
  var me = document.currentScript, r0 = me && parseFloat(me.getAttribute('data-r'));
  if (!(r0 > 0)) return;
  var w0 = parseFloat(me.getAttribute('data-w'));
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function saved(k, lo, hi) { var v = read(k), x = v == null || v === '' ? NaN : parseFloat(v); return x >= lo && x <= hi ? x : NaN; }
  var rate = saved('kc:rate', 1e-9, 100), water = w0 > 0 ? saved('kc:water', 0, 2000) : NaN;
  if (rate === r0) rate = NaN;
  if (water === w0) water = NaN;
  // 1日の使用時間の欄（select.sr-h、data-h0 は初期値の時間）があれば、data-hs の金額をその時間の比で書き換える（保存した単価がなくても）
  var hs = document.querySelector('select.sr-h'), none = isNaN(rate) && isNaN(water);
  if (none && !hs) return;
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function fmt(x, d) { return d ? (rnd(x * Math.pow(10, d)) / Math.pow(10, d)).toFixed(d) : rnd(x).toLocaleString('ja-JP'); }
  var k = isNaN(rate) ? 1 : rate / r0, kw = isNaN(water) ? 1 : water / w0, i, e, list;
  function hk() {
    var h0 = hs && parseFloat(hs.getAttribute('data-h0')), h = hs && parseFloat(hs.value);
    return h > 0 && h0 > 0 ? h / h0 : 1;
  }
  function paint() {
    var f = hk(), all = document.querySelectorAll('.sr-v'), j, el;
    for (j = 0; j < all.length; j++) {
      el = all[j];
      var hm = el.getAttribute('data-hs') ? f : 1;
      if (none && hm === 1 && !el.hasAttribute('data-sp')) continue; // 初期値のままの金額は書いたときの文字のまま
      var v0 = parseFloat(el.getAttribute('data-v')), d = +el.getAttribute('data-d') || 0;
      var x = el.getAttribute('data-i') ? v0 / k / hm
        : v0 * (el.getAttribute('data-nr') ? 1 : k) * hm + (parseFloat(el.getAttribute('data-w')) || 0) * kw + (parseFloat(el.getAttribute('data-a')) || 0);
      el.setAttribute('data-sp', '1');
      el.textContent = fmt(x, d);
    }
  }
  paint();
  if (hs) {
    hs.addEventListener('change', paint);
    var box = hs.closest('[hidden]');
    if (box) box.hidden = false;
  }
  if (none) return;
  // 機種ごとの合計の中央値・最小・最大（statistics.median と同じ：偶数なら真ん中の2つの平均）
  function nums(s) { return (s || '').split(' ').filter(Boolean).map(parseFloat); }
  list = document.querySelectorAll('tr[data-te]');
  for (i = 0; i < list.length; i++) {
    var tr = list[i], te = nums(tr.getAttribute('data-te')), tw = nums(tr.getAttribute('data-tw'));
    var t = te.map(function (a, j) { return a * k + (tw[j] || 0) * kw; }).sort(function (a, b) { return a - b; });
    if (!t.length) continue;
    var n = t.length, st = { min: t[0], max: t[n - 1], med: n % 2 ? t[(n - 1) / 2] : (t[n / 2 - 1] + t[n / 2]) / 2 };
    tr.setAttribute('data-med', st.med);
    tr.querySelectorAll('.sr-t').forEach(function (s) {
      var dd = s.getAttribute('data-d');
      s.textContent = fmt(st[s.getAttribute('data-s')] * (parseFloat(s.getAttribute('data-x')) || 1), dd == null ? 1 : +dd);
    });
  }
  document.querySelectorAll('.sr-m').forEach(function (s) {
    var sec = document.getElementById(s.getAttribute('data-g')), m = Infinity;
    if (sec) sec.querySelectorAll('tr[data-med]').forEach(function (r) { m = Math.min(m, +r.getAttribute('data-med')); });
    if (isFinite(m)) s.textContent = fmt(m, 1);
  });
  // 2つの行（tr の data-id）の中央値の差 .sr-c（data-x 倍、正なら data-p・負なら data-n の言葉を後ろに）と、
  // 本体の差額 data-p をその差で取り戻す年数 .sr-y（差が0以下なら囲みの .sr-yw を隠す。ドラム式と縦型のページ）
  function md(id) { var t = document.querySelector('tr[data-id="' + id + '"]'); return t ? parseFloat(t.getAttribute('data-med')) : NaN; }
  function gap(s) { return (md(s.getAttribute('data-a')) - md(s.getAttribute('data-b'))) * (parseFloat(s.getAttribute('data-x')) || 1); }
  document.querySelectorAll('.sr-c').forEach(function (s) {
    var g = gap(s);
    if (!isNaN(g)) s.textContent = fmt(Math.abs(g), +s.getAttribute('data-d') || 0) + (s.getAttribute('data-u') || '') + (g > 0 ? s.getAttribute('data-p') : s.getAttribute('data-n'));
  });
  document.querySelectorAll('.sr-y').forEach(function (s) {
    var g = gap(s), y = parseFloat(s.getAttribute('data-p')) / g, w = s.closest('.sr-yw') || s;
    if (isNaN(g)) return;
    if (g > 0 && isFinite(y)) s.textContent = fmt(y, 1); else w.hidden = true;
  });
  list = document.querySelectorAll('.sr-r');
  for (i = 0; i < list.length; i++) list[i].textContent = String(isNaN(rate) ? r0 : rate);
  list = document.querySelectorAll('.sr-rw');
  for (i = 0; i < list.length; i++) list[i].textContent = String(isNaN(water) ? w0 : water);
  var p = document.createElement('p'), b = document.createElement('button'), msg = [];
  if (!isNaN(rate)) msg.push('電気' + rate + '円/kWh（初期値は' + r0 + '円/kWh）');
  if (!isNaN(water)) msg.push('水道' + water + '円/m³（初期値は' + w0 + '円/m³）');
  p.className = 'saved';
  p.textContent = (isNaN(water) ? '保存した単価（' + rate + '円/kWh）で計算中（初期値は' + r0 + '円/kWh）'
    : '保存した単価（' + msg.join('・') + '）で計算中') + (me.getAttribute('data-n') || '');
  b.type = 'button'; b.textContent = '初期値に戻す';
  b.onclick = function () { try { localStorage.removeItem('kc:rate'); if (w0 > 0) localStorage.removeItem('kc:water'); } catch (e) {} location.reload(); };
  p.appendChild(b);
  var lead = document.querySelector('section.lead');
  if (lead) lead.appendChild(p);
})();
