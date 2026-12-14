// 電気料金単価・使用年数を変えたときに、ランキング表をその場で計算し直す
// DATA（[{slug, kwh, price}]）はページ側で定義する
(function () {
  const byslug = Object.fromEntries(DATA.map(d => [d.slug, d]));
  const fmt = n => Math.round(n).toLocaleString('ja-JP');
  const rateEl = document.getElementById('rate');
  const yearsEl = document.getElementById('years');
  if (!rateEl || !yearsEl) return;
  function recalc() {
    const rate = parseFloat(rateEl.value) || 0;
    const years = parseInt(yearsEl.value) || 0;
    document.querySelectorAll('.yrs').forEach(e => e.textContent = years);
    document.querySelectorAll('table.rank[data-cls]').forEach(t => {
      const tb = t.tBodies[0];
      const rows = [...tb.rows].map(r => {
        const d = byslug[r.dataset.slug];
        if (!d) return [Infinity, r];
        const ac = d.kwh * rate, tot = d.price + ac * years;
        r.querySelector('.ac').textContent = fmt(ac) + '円';
        r.querySelector('.tot').innerHTML = '<b>' + fmt(tot) + '円</b>';
        return [tot, r];
      }).sort((a, b) => a[0] - b[0]);
      rows.forEach(([, r], i) => { r.querySelector('.no').innerHTML = '<span data-r="' + (i + 1) + '">' + (i + 1) + '</span>'; tb.appendChild(r); });
    });
  }
  rateEl.addEventListener('input', recalc);
  yearsEl.addEventListener('input', recalc);
})();
