// 電気料金単価・使用年数を変えたときに、ランキング表をその場で計算し直す
// DATA（[{slug, kwh, price, c（区分）}]）はページ側で定義する
// 使用回数で電気代が決まるジャンルは kpu（kWh/回）・wpu（L/回）もあり、#uses（回/年）・#water（円/m³）で計算する
// 入力した値はブラウザ（localStorage）に保存し、ほかのページでも使う。電気・水道の単価はサイト共通、年数・回数はジャンルごと
// メーカー・本体価格の上限での絞り込みは、同じジャンルの中だけで保つ（sessionStorage）。順位は絞り込む前のまま
(function () {
  const byslug = Object.fromEntries(DATA.map(d => [d.slug, d]));
  const DUP_N = 5; // build_site.py の DUP_N と同じ値
  const fmt = n => Math.round(n).toLocaleString('ja-JP');
  const rateEl = document.getElementById('rate');
  const yearsEl = document.getElementById('years');
  const usesEl = document.getElementById('uses');
  const waterEl = document.getElementById('water');
  if (!rateEl || !yearsEl) return;
  // 保存できない環境（プライベートモード・Cookie禁止など）では保存せずに動かす
  const storage = name => { try { const s = window[name], k = 'kc:t'; s.setItem(k, '1'); s.removeItem(k); return s; } catch (e) { return null; } };
  const ls = storage('localStorage'), ss = storage('sessionStorage');
  const get = (s, k) => { try { return s ? s.getItem(k) : null; } catch (e) { return null; } };
  const put = (s, k, v) => { try { if (s) v == null ? s.removeItem(k) : s.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } };
  const gid = document.getElementById('calc')?.dataset.g || '';
  const inputs = [[rateEl, 'kc:rate'], [yearsEl, 'kc:years:' + gid], [usesEl, 'kc:uses:' + gid], [waterEl, 'kc:water']]
    .filter(([e]) => e);
  const valid = (e, v) => v !== '' && isFinite(v) && +v >= +(e.min || -Infinity) && +v <= +(e.max || Infinity);
  const savedEl = document.getElementById('saved');
  const showSaved = () => { if (savedEl) savedEl.hidden = inputs.every(([e]) => +e.value === +e.defaultValue); };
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
  // 絞り込み：総額の安い順の表（table.rank[data-cls]）だけ。ジャンルのトップは表に出ている上位の中から選ぶ
  const fm = document.getElementById('filter');
  const mkEl = document.getElementById('f-mk'), maxEl = document.getElementById('f-max');
  const ranks = [...document.querySelectorAll('table.rank[data-cls]')];
  const mkOf = r => (r.querySelector('.mk') || {}).textContent || '';
  function filter() {
    if (!fm) return;
    const mk = mkEl.value, max = parseFloat(maxEl.value);
    const on = !!mk || max >= 0;
    let n = 0, all = 0;
    ranks.forEach(t => {
      let shown = 0;
      [...t.tBodies].forEach((b, i) => b.querySelectorAll('tr[data-slug]').forEach(r => {
        const d = byslug[r.dataset.slug];
        const ok = i > 0 || ((!mk || mkOf(r) === mk) && !(max >= 0 && !(d && d.price <= max)));
        r.hidden = r.nextElementSibling.hidden = !ok;
        if (i === 0) { all++; if (ok) shown++; }
      }));
      n += shown;
      const none = t.closest('section') && t.closest('section').querySelector('.fnone');
      if (none) none.hidden = !on || shown > 0;
    });
    const st = document.getElementById('f-st');
    st.hidden = !on;
    const top = fm.dataset.top;
    st.firstChild.textContent = [mk, max >= 0 ? fmt(max) + '円以下' : ''].filter(Boolean).join('・') + '：'
      + (top ? '各区分の上位' + top + '機種のうち' : all + '機種中') + n + '機種（順位は絞り込む前）';
    put(ss, 'kc:filter:' + gid, on ? JSON.stringify({ mk, max: max >= 0 ? max : '' }) : null);
  }
  if (fm) {
    const rows = ranks.flatMap(t => [...t.querySelectorAll('tr[data-slug]')]);
    if (!rows.length) fm.hidden = true;
    const mks = [...new Set(rows.map(mkOf).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'ja'));
    let f = {};
    try { f = JSON.parse(get(ss, 'kc:filter:' + gid)) || {}; } catch (e) { /* 壊れた値は使わない */ }
    if (f.mk && !mks.includes(f.mk)) mks.push(f.mk); // 前のページで選んだメーカー（この区分にない場合も残す）
    mks.forEach(m => mkEl.add(new Option(m, m)));
    if (f.mk) mkEl.value = f.mk;
    if (f.max !== '' && f.max >= 0) maxEl.value = f.max;
    mkEl.addEventListener('change', filter);
    maxEl.addEventListener('input', filter);
    document.getElementById('f-clr').addEventListener('click', () => { mkEl.value = ''; maxEl.value = ''; filter(); });
  }
  inputs.forEach(([e, k]) => e.addEventListener('input', () => {
    if (valid(e, e.value)) put(ls, k, +e.value === +e.defaultValue ? null : e.value);
    showSaved();
    recalc(); filter();
  }));
  if (savedEl) document.getElementById('reset').addEventListener('click', () => {
    inputs.forEach(([e, k]) => { e.value = e.defaultValue; put(ls, k, null); });
    showSaved(); recalc(); filter();
  });
  // ページを開いたとき：保存した値があれば入れて計算し直す
  let changed = false;
  inputs.forEach(([e, k]) => {
    const v = get(ls, k);
    if (v != null && valid(e, v) && +v !== +e.value) { e.value = v; changed = true; }
  });
  showSaved();
  if (changed) recalc();
  filter();
})();
