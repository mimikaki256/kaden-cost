// 電気代の計算のページ：消費電力（W）×時間と、年間消費電力量（kWh/年）から電気代を出す。
// 年間消費電力量は、DKC（build_site.py の keisan_data。区分ごとの5%きざみの分位点21点）から、同じ区分の中で少ないほうから何%かも出す。
// 電気料金単価は、ほかのページと同じキー（kc:rate）に保存する（初期値と同じなら消す。recalc.js と同じ）
(function () {
  var D = window.DKC, $ = function (id) { return document.getElementById(id); };
  var rateEl = $('dk-rate'), wEl = $('dk-w'), hEl = $('dk-h'), gEl = $('dk-g'), cEl = $('dk-c'), kEl = $('dk-kwh');
  if (!D || !rateEl || !wEl || !gEl) return;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } }
  function num(e) { var v = parseFloat(e.value); return isFinite(v) && v >= 0 ? v : NaN; }
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return n < 100 ? (Math.round(n * 10) / 10).toLocaleString('ja-JP', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) : rnd(n).toLocaleString('ja-JP'); }
  function kwhTxt(n) { return n.toLocaleString('ja-JP', { minimumFractionDigits: n < 10 ? 2 : 1, maximumFractionDigits: n < 10 ? 2 : 1 }); }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var s = parseFloat(get('kc:rate'));
  if (isFinite(s) && s >= 1 && s <= 100) rateEl.value = s;
  function rate() { var r = num(rateEl); return r >= 1 && r <= 100 ? r : +rateEl.defaultValue; }

  function watt() {
    var w = num(wEl), h = num(hEl), r = rate();
    document.querySelectorAll('#watt tr[data-n]').forEach(function (tr) {
      var n = +tr.dataset.n, k = n === 0 ? w / 1000 : w * h / 1000 * n, ok = isFinite(k);
      tr.querySelector('.dk-k').textContent = ok ? kwhTxt(k) + 'kWh' : '―';
      var y = tr.querySelector('.dk-y'); y.textContent = '';
      y.appendChild(el('b', ok ? yen(k * r) + '円' : '―'));
    });
  }
  // q（21点）の中で x が少ないほうから何%か。同じ値が続くところはその真ん中
  function pct(q, x) {
    if (x <= q[0]) return x < q[0] ? -1 : 0;
    if (x >= q[20]) return x > q[20] ? 101 : 100;
    var a = -1, b = 21;
    for (var i = 0; i < 21; i++) { if (q[i] < x) a = i; if (q[i] > x && b === 21) b = i; }
    if (b - a > 1) return (a + b) / 2 * 5;
    return (a + (x - q[a]) / (q[b] - q[a])) * 5;
  }
  function fillClasses(keepDefault) {
    var g = D[gEl.value]; cEl.textContent = '';
    g.c.forEach(function (c, i) { var o = el('option', c.l); o.value = i; if (i === g.d) o.selected = true; cEl.appendChild(o); });
    if (keepDefault) kEl.value = rnd(g.c[g.d].q[10]);
  }
  function annual() {
    var g = D[gEl.value], c = g.c[cEl.value], x = num(kEl), r = rate();
    var rows = [['入れた値', x], ['同じ大きさの真ん中', c.q[10]], ['いちばん少ない機種', c.q[0]]];
    var tb = document.querySelector('#dk-cmp tbody'); tb.textContent = '';
    rows.forEach(function (row) {
      var tr = el('tr'), td = el('td', row[0]), ok = isFinite(row[1]);
      td.appendChild(el('span', ok ? ' ' + rnd(row[1]).toLocaleString('ja-JP') + 'kWh' : '', 'note'));
      tr.appendChild(td);
      var a = el('td', null, 'r'); a.appendChild(el('b', ok ? yen(row[1] * r) + '円' : '―')); tr.appendChild(a);
      tr.appendChild(el('td', ok ? yen(row[1] * r / 12) + '円' : '―', 'r'));
      tb.appendChild(tr);
    });
    var pos = $('dk-pos'); pos.textContent = '';
    if (isFinite(x)) {
      var p = pct(c.q, x), head = '同じ大きさの' + g.n + c.n + '機種の中で、';
      pos.appendChild(document.createTextNode(head));
      if (p < 0) pos.appendChild(el('strong', 'いちばん少ない機種より少ない'));
      else if (p > 100) pos.appendChild(el('strong', 'いちばん多い機種より多い'));
      else { pos.appendChild(document.createTextNode('少ないほうから')); pos.appendChild(el('strong', '約' + Math.round(p) + '%')); }
      pos.appendChild(document.createTextNode('です。'));
    }
    var a2 = document.querySelector('#dk-links a.dk-cls');
    if (a2) { a2.hidden = !c.u; if (c.u) { a2.href = c.u; a2.textContent = g.n + ' ' + c.l + 'の総額ランキング'; } }
  }
  function all() { watt(); annual(); }
  rateEl.addEventListener('input', function () {
    var r = num(rateEl);
    if (r >= 1 && r <= 100) put('kc:rate', r === +rateEl.defaultValue ? null : String(r));
    all();
  });
  [wEl, hEl].forEach(function (e) { e.addEventListener('input', watt); });
  kEl.addEventListener('input', annual);
  gEl.addEventListener('change', function () { fillClasses(true); annual(); });
  cEl.addEventListener('change', function () { kEl.value = rnd(D[gEl.value].c[cEl.value].q[10]); annual(); });
  all();
})();
