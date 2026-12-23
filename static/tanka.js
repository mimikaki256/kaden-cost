// 電気料金単価の計算のページ：（請求額−基本料金）÷使用量で単価を出し、表の総額1位の年間電気代（ガス代）を計算し直す。
// 「この単価で計算する」で、ほかのページと同じキー（電気 kc:rate、ガス kc:gas。recalc.js と同じ範囲）に保存する。
// TANKA は build_site.py の tanka_data（e＝電気、g＝ガス。k＝年間の量、y＝使用年数）
(function () {
  var D = window.TANKA, $ = function (id) { return document.getElementById(id); };
  if (!D) return;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } }
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP'); }
  function num(e) { var v = parseFloat(e.value); return isFinite(v) && v >= 0 ? v : NaN; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  // p：入力欄の頭（tk／tg）、rows：TANKA の行、key：保存のキー、max：保存できる単価の上限、unit：円/○ の○、p0：初期値
  function setup(p, rows, sec, key, max, unit, p0) {
    var bill = $(p + '-bill'), base = $(p + '-base'), use = $(p + (p === 'tk' ? '-kwh' : '-m3'));
    var res = $(p + '-rate'), save = $(p + '-save'), cmp = $(p + '-cmp'), saved = $(p + '-saved');
    if (!bill || !sec || !rows || !rows.length) return;
    var cmp0 = cmp.textContent, cur = NaN;
    function stored() { var s = parseFloat(get(key)); return isFinite(s) && s >= 1 && s <= max ? s : NaN; }
    function showSaved() {
      var s = stored();
      saved.hidden = !isFinite(s);
      if (isFinite(s)) saved.querySelector('b').textContent = s;
    }
    function table(r) {
      sec.querySelectorAll('tr[data-i]').forEach(function (tr) {
        var x = rows[+tr.dataset.i], y = tr.querySelector('.tk-y'), d = tr.querySelector('.tk-d');
        y.textContent = ''; d.textContent = '';
        if (!isFinite(r)) { y.textContent = '―'; d.appendChild(document.createTextNode('―')); }
        else {
          var a = x.k * r, a0 = x.k * p0, diff = (a - a0) * x.y;
          y.appendChild(el('b', '年' + yen(a) + '円')); y.appendChild(el('br')); y.appendChild(el('span', '月' + yen(a / 12) + '円', 'note'));
          d.appendChild(el('b', (rnd(diff) > 0 ? '+' : rnd(diff) < 0 ? '−' : '±') + yen(Math.abs(diff)) + '円'));
        }
        d.appendChild(el('br')); d.appendChild(el('span', x.y + '年分', 'note'));
      });
    }
    function calc() {
      var b = num(bill), s = num(base), u = num(use);
      if (!isFinite(s)) s = 0;
      cur = isFinite(b) && u > 0 && b - s > 0 ? Math.round((b - s) / u * 100) / 100 : NaN;
      var ok = isFinite(cur) && cur >= 1 && cur <= max;
      res.textContent = (ok ? cur.toLocaleString('ja-JP', { maximumFractionDigits: 2 }) : '―') + ' 円/' + unit;
      save.disabled = !ok;
      if (ok) {
        var dd = Math.round((cur - p0) * 100) / 100;
        cmp.textContent = '初期値の' + p0 + '円より' + (dd === 0 ? '変わらない' : Math.abs(dd).toLocaleString('ja-JP', { maximumFractionDigits: 2 }) + '円' + (dd > 0 ? '高い' : '安い'));
      } else cmp.textContent = isFinite(cur) ? '単価が1〜' + max + '円の範囲になりません。金額と使用量を確かめてください' : cmp0;
      table(ok ? cur : stored());
    }
    [bill, base, use].forEach(function (e) { e.addEventListener('input', calc); });
    save.addEventListener('click', function () {
      if (!isFinite(cur)) return;
      put(key, cur === p0 ? null : String(cur)); // 初期値と同じなら消す（recalc.js と同じ）
      showSaved(); save.textContent = '保存しました';
      setTimeout(function () { save.textContent = 'この単価で計算する'; }, 1500);
    });
    saved.querySelector('.tk-reset').addEventListener('click', function () { put(key, null); showSaved(); calc(); });
    showSaved(); calc();
  }
  var g0 = D.g && D.g.length ? D.g : null;
  setup('tk', D.e, $('denki'), 'kc:rate', 100, 'kWh', D.p0e);
  if (g0) setup('tg', g0, $('gas'), 'kc:gas', 2000, 'm³', D.p0g);
})();
