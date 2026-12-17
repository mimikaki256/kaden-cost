// 電気料金単価・使用年数を変えたときに、ランキング表をその場で計算し直す
// DATA（[{slug, kwh, price, c（区分）}]）はページ側で定義する
// 使用回数で電気代が決まるジャンルは kpu（kWh/回）・wpu（L/回）もあり、#uses（回/年）・#water（円/m³）で計算する
(function () {
  const byslug = Object.fromEntries(DATA.map(d => [d.slug, d]));
  const DUP_N = 5; // build_site.py の DUP_N と同じ値
  const fmt = n => Math.round(n).toLocaleString('ja-JP');
  const rateEl = document.getElementById('rate');
  const yearsEl = document.getElementById('years');
  const usesEl = document.getElementById('uses');
  const waterEl = document.getElementById('water');
  if (!rateEl || !yearsEl) return;
  // 1機種は2行（tr[data-slug] と、その次の内訳の棒 tr.br）。棒の長さは表の中の最大の総額を100%とする
  function read(t, cost, years) {
    return [...t.querySelectorAll('tr[data-slug]')].map(r => {
      const d = byslug[r.dataset.slug];
      const br = r.nextElementSibling;
      if (!d) return { tot: Infinity, r, br };
      const ac = cost(d);
      return { tot: d.price + ac * years, r, br, d, ac, run: ac * years };
    });
  }
  function draw(rows) {
    const max = Math.max(1, ...rows.map(x => x.tot).filter(isFinite));
    rows.filter(x => x.d).forEach(({ r, br, d, ac, tot, run }) => {
      r.querySelector('.ac').textContent = fmt(ac) + '円';
      r.querySelector('.tot').innerHTML = '<b>' + fmt(tot) + '円</b>';
      br.querySelector('.cbar .p').style.width = d.price / max * 100 + '%';
      br.querySelector('.cbar .e').style.width = run / max * 100 + '%';
      br.querySelector('.acy').textContent = fmt(run);
    });
  }
  function recalc() {
    const rate = parseFloat(rateEl.value) || 0;
    const years = parseInt(yearsEl.value) || 0;
    const uses = usesEl ? (parseFloat(usesEl.value) || 0) : 0;
    const water = waterEl ? (parseFloat(waterEl.value) || 0) : 0;
    const cost = d => (usesEl && d.kpu != null)
      ? (d.kpu * rate + (d.wpu || 0) / 1000 * water) * uses
      : d.kwh * rate;
    document.querySelectorAll('.yrs').forEach(e => e.textContent = years);
    // 総額のランキング：安い順に並べ替える。ジャンルのトップは上位だけを見せ、残りの候補は2つ目の tbody（hidden）に置く
    const pos = {};
    document.querySelectorAll('table.rank[data-cls]').forEach(t => {
      const [main, more] = t.tBodies;
      const top = more ? Number(t.dataset.top) : Infinity;
      const rows = read(t, cost, years).sort((a, b) => a.tot - b.tot);
      draw(rows.slice(0, top));
      rows.forEach(({ r, br }, i) => {
        const no = r.querySelector('.no span');
        no.dataset.r = no.textContent = i + 1;
        pos[r.dataset.slug] = i + 1;
        r.classList.toggle('both', !!r.dataset.poprank && i < DUP_N); // 人気も総額も上位
        (i < top ? main : more).append(r, br);
      });
    });
    // 人気の機種：並びは人気順のまま、同じ区分の総額1位との差を出し直す
    const best = {};
    DATA.forEach(d => { if (d.c) best[d.c] = Math.min(best[d.c] ?? Infinity, d.price + cost(d) * years); });
    document.querySelectorAll('table.rank[data-pop]').forEach(t => {
      const rows = read(t, cost, years).filter(x => x.d);
      draw(rows);
      rows.forEach(({ r, br, d, tot }) => {
        const over = tot - best[d.c];
        br.querySelector('.vsd').textContent = over < 0.5 ? 'です' : 'より ＋' + fmt(over) + '円';
        const p = pos[d.slug];
        r.classList.toggle('both', p <= DUP_N); // 人気も総額も上位
        if (p) br.querySelector('.dup i').textContent = p;
      });
    });
  }
  [rateEl, yearsEl, usesEl, waterEl].forEach(e => e && e.addEventListener('input', recalc));
})();
