// 電気料金単価・使用年数を変えたときに、ランキング表をその場で計算し直す
// DATA（[{slug, kwh, price}]）はページ側で定義する
// 使用回数で電気代が決まるジャンルは kpu（kWh/回）・wpu（L/回）もあり、#uses（回/年）・#water（円/m³）で計算する
(function () {
  const byslug = Object.fromEntries(DATA.map(d => [d.slug, d]));
  const fmt = n => Math.round(n).toLocaleString('ja-JP');
  const rateEl = document.getElementById('rate');
  const yearsEl = document.getElementById('years');
  const usesEl = document.getElementById('uses');
  const waterEl = document.getElementById('water');
  if (!rateEl || !yearsEl) return;
  function recalc() {
    const rate = parseFloat(rateEl.value) || 0;
    const years = parseInt(yearsEl.value) || 0;
    const uses = usesEl ? (parseFloat(usesEl.value) || 0) : 0;
    const water = waterEl ? (parseFloat(waterEl.value) || 0) : 0;
    document.querySelectorAll('.yrs').forEach(e => e.textContent = years);
    document.querySelectorAll('table.rank[data-cls]').forEach(t => {
      const tb = t.tBodies[0];
      // 1機種は2行（tr[data-slug] と、その次の内訳の棒 tr.br）。棒の長さは表の中の最大の総額を100%とする
      const rows = [...tb.rows].filter(r => r.dataset.slug).map(r => {
        const br = r.nextElementSibling;
        const d = byslug[r.dataset.slug];
        if (!d) return { tot: Infinity, r, br };
        const ac = (usesEl && d.kpu != null)
          ? (d.kpu * rate + (d.wpu || 0) / 1000 * water) * uses
          : d.kwh * rate;
        const tot = d.price + ac * years;
        r.querySelector('.ac').textContent = fmt(ac) + '円';
        r.querySelector('.tot').innerHTML = '<b>' + fmt(tot) + '円</b>';
        return { tot, r, br, price: d.price, run: ac * years };
      }).sort((a, b) => a.tot - b.tot);
      const max = Math.max(1, ...rows.map(x => x.tot).filter(isFinite));
      rows.forEach(({ r, br, price, run }, i) => {
        r.querySelector('.no').innerHTML = '<span data-r="' + (i + 1) + '">' + (i + 1) + '</span>';
        if (price != null) {
          br.querySelector('.cbar .p').style.width = price / max * 100 + '%';
          br.querySelector('.cbar .e').style.width = run / max * 100 + '%';
          br.querySelector('.acy').textContent = fmt(run);
        }
        tb.append(r, br);
      });
    });
  }
  [rateEl, yearsEl, usesEl, waterEl].forEach(e => e && e.addEventListener('input', recalc));
})();
