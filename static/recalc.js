// 電気料金単価・使用年数を変えたときに、ランキング表をその場で計算し直す
// DATA（[{slug, kwh, price, c（区分）}]）はページ側で定義する
// 使用回数で電気代が決まるジャンルは kpu（kWh/回）・wpu（L/回）もあり、#uses（回/年）・#water（円/m³）で計算する
// 入力した値はブラウザ（localStorage）に保存し、ほかのページでも使う。電気・水道の単価はサイト共通、年数・回数はジャンルごと
// メーカー・本体価格の上限・仕様（光の色など）での絞り込みは、同じジャンルの中だけで保つ（sessionStorage）。順位は絞り込む前のまま
(function () {
  const DUP_N = 5; // build_site.py の DUP_N と同じ値
  const MED_MIN = 5; // build_site.py の MED_MIN と同じ値（区分の価格のある機種がこの数未満なら中央値との差を出さない）
  const BAR_N = 30; // 総額の表の棒は安い順に BAR_N 位の総額を100%にする（_ranking.html の clip_n と同じ値）
  const FAR = 30; // 元を取るのにこの年数以上かかるときは、年数を出さない（model.html と同じ値）
  const flip = y => y >= FAR ? '逆転するのは' + FAR + '年以上先です。' : '約' + y.toFixed(1) + '年で逆転します。';
  // 丸めは build_site.py（Python の round：ちょうど .5 は偶数へ）と同じにして、初期値の表と1円ずれないようにする
  const rnd = n => { const f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; };
  const fmt = n => rnd(n).toLocaleString('ja-JP');
  // 保存できない環境（プライベートモード・Cookie禁止など）では保存せずに動かす
  const storage = name => { try { const s = window[name], k = 'kc:t'; s.setItem(k, '1'); s.removeItem(k); return s; } catch (e) { return null; } };
  const ls = storage('localStorage'), ss = storage('sessionStorage');
  const get = (s, k) => { try { return s ? s.getItem(k) : null; } catch (e) { return null; } };
  // 年数・回数は整数（小数を入れても、保存・読み込み・計算のどこでも小数点以下を切り捨てて、全ページで同じ値にする）
  const num = (k, x) => (x == null || x === '') ? NaN : /^kc:(years|uses):/.test(k) ? parseInt(x, 10) : parseFloat(x);
  const put = (s, k, v) => { try { if (s) v == null ? s.removeItem(k) : s.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } };
  if (typeof MODEL !== 'undefined') { (MODEL.np ? noPrice : modelPage)(MODEL); return; }
  if (typeof DATA === 'undefined') { // サイトのトップ：一覧は初期値で計算。入力した値が保存されていれば、その旨を1行出す
    const e = document.getElementById('home-saved');
    let keys = [];
    try { keys = ls ? Object.keys(ls).filter(k => /^kc:(rate|gas|water|years:|uses:)/.test(k)) : []; } catch (err) { /* 読めなければ出さない */ }
    if (e && keys.length) e.hidden = false;
    return;
  }
  const byslug = Object.fromEntries(DATA.map(d => [d.slug, d]));
  const rateEl = document.getElementById('rate');
  const yearsEl = document.getElementById('years');
  const usesEl = document.getElementById('uses');
  const waterEl = document.getElementById('water');
  // 計算に入れる電力量（エアコンの「冷房だけ」＝DATA の k2。genre.json の kwh_alt）。同じジャンルの中だけで保つ（sessionStorage）。値のない機種は隠す
  const kmodeEl = document.getElementById('kmode');
  const kAlt = () => !!kmodeEl && kmodeEl.value === 'a';
  if (!rateEl || !yearsEl) return;
  const gid = document.getElementById('calc')?.dataset.g || '';
  const inputs = [[rateEl, rateEl.dataset.key || 'kc:rate'], [yearsEl, 'kc:years:' + gid], [usesEl, 'kc:uses:' + gid], [waterEl, 'kc:water']]
    .filter(([e]) => e);
  const valid = (e, v) => v !== '' && isFinite(v) && +v >= +(e.min || -Infinity) && +v <= +(e.max || Infinity);
  const savedEl = document.getElementById('saved');
  const showSaved = () => { if (savedEl) savedEl.hidden = inputs.every(([e, k]) => num(k, e.value) === +e.defaultValue); };
  // 1機種は2行（tr[data-slug] と、その次の内訳の棒 tr.br）。棒の長さは表の中の最大の総額を100%とする
  function read(t, cost, years) {
    return [...t.querySelectorAll('tr[data-slug]')].map(r => {
      const d = byslug[r.dataset.slug];
      const br = r.nextElementSibling;
      const ac = d ? cost(d) : NaN;
      if (!isFinite(ac)) return { tot: Infinity, r, br };
      return { tot: d.price + ac * years, r, br, d, ac, run: ac * years };
    });
  }
  // cap：棒の100%にする総額（総額の表は安い順に BAR_N 位の総額＝_ranking.html の bar_max と同じ）。それより高い機種は棒を100%にして端をぼかす（.ov）
  function draw(rows, cap) {
    const max = cap || Math.max(1, ...rows.map(x => x.tot).filter(isFinite));
    rows.filter(x => x.d).forEach(({ r, br, d, ac, tot, run }) => {
      r.querySelector('.ac').innerHTML = fmt(ac) + '円<small class="mo">月' + fmt(ac / 12) + '円</small>';
      r.querySelector('.tot b').textContent = fmt(tot) + '円'; // 下の「1位より＋○円」（.t1d）は残す
      const s = Math.max(max, tot), bar = br.querySelector('.cbar');
      bar.classList.toggle('ov', tot > max * 1.0005);
      bar.querySelector('.p').style.width = d.price / s * 100 + '%';
      bar.querySelector('.e').style.width = run / s * 100 + '%';
      br.querySelector('.acy').textContent = fmt(run);
      br.querySelector('.acm').textContent = '（月' + fmt(ac / 12) + '円）';
    });
  }
  // 年間の費用の計算式（今の入力値で）。計算の順番は build_site.py と同じにする（浮動小数点の誤差まで一致させ、初期値の表と1円もずれないように）
  function costFn() {
    const rate = parseFloat(rateEl.value) || 0;
    const uses = usesEl ? (parseInt(usesEl.value, 10) || 0) : 0;
    const water = waterEl ? (parseFloat(waterEl.value) || 0) : 0;
    const alt = kAlt();
    return d => (usesEl && d.kpu != null)
      ? d.kpu * uses * rate + (d.wpu != null ? d.wpu * uses / 1000 * water : 0)
      : alt ? (d.k2 != null ? d.k2 * rate : NaN) : d.kwh * rate;
  }
  function recalc() {
    const years = parseInt(yearsEl.value) || 0;
    const cost = costFn();
    document.querySelectorAll('.yrs').forEach(e => e.textContent = years);
    // 総額のランキング：安い順に並べ替える。ジャンルのトップは上位だけを見せ、残りの候補は2つ目の tbody（hidden）に置く
    const pos = {};
    document.querySelectorAll('table.rank[data-cls]').forEach(t => {
      const [main, more] = t.tBodies;
      const top = more ? Number(t.dataset.top) : Infinity;
      const rows = read(t, cost, years).sort((a, b) => a.tot - b.tot);
      const fin = rows.filter(x => isFinite(x.tot));
      draw(rows.slice(0, top), fin.length && fin[Math.min(fin.length, top, BAR_N) - 1].tot);
      const b1 = fin.length ? fin[0].tot : NaN;
      rows.forEach(({ r, br, tot }, i) => {
        const no = r.querySelector('.no span');
        const gap = r.querySelector('.tot .t1d'); // 総額1位との差（区分の1位は空）
        if (gap) gap.textContent = isFinite(tot) && tot - b1 >= 0.5 ? '1位より＋' + fmt(tot - b1) + '円' : '';
        no.dataset.r = no.textContent = i + 1;
        pos[r.dataset.slug] = i + 1;
        r.classList.toggle('both', !!r.dataset.poprank && i < DUP_N); // 人気も総額も上位
        (i < top ? main : more).append(r, br);
      });
    });
    // 人気の機種：並びは人気順のまま、同じ区分の総額1位との差を出し直す
    const best = {};
    DATA.forEach(d => { const v = d.price + cost(d) * years; if (d.c && isFinite(v)) best[d.c] = Math.min(best[d.c] ?? Infinity, v); });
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
    // 凡例の「★ 人気も安さも上位」は、その区分に当たる行があるときだけ（_rows.html の legend の on と同じ）
    document.querySelectorAll('section.cls .legend .bk[data-dup]').forEach(b => { b.hidden = !b.closest('section.cls').querySelector('tr.both'); });
    // 区分の説明文：総額1位が本体最安と同じか、年間の電気代（＋水道代）の差
    document.querySelectorAll('.insight[data-cls]').forEach(p => {
      const t = document.querySelector('table.rank[data-cls="' + p.dataset.cls + '"]');
      const r = t && t.querySelector('tr[data-slug]');
      if (!r) return;
      const same = r.dataset.slug === p.dataset.body;
      p.querySelector('.i-same').hidden = !same;
      p.querySelector('.i-diff').hidden = same;
      const a = r.querySelector('td.name a'), b = p.querySelector('.i-best');
      b.href = a.href;
      b.textContent = a.querySelector('.mk').textContent + ' ' + a.querySelector('b').textContent;
      const cs = DATA.filter(d => d.c === p.dataset.cls).map(cost).filter(isFinite);
      p.querySelector('.i-gap').textContent = fmt(Math.max(...cs) - Math.min(...cs));
    });
    // となりの区分の総額1位
    document.querySelectorAll('[data-best]').forEach(e => {
      const v = best[e.dataset.best];
      if (v != null && isFinite(v)) e.querySelector('.bv').textContent = fmt(v);
    });
    cards();
    // 区分ページの最初の画面の総額1位：表の1位の行（絞り込み・並び替えに関係なく順位の数字が1の行）で書き直す
    document.querySelectorAll('a.c1st[data-cls]').forEach(a => {
      const t = document.querySelector('table.rank[data-cls="' + a.dataset.cls + '"]:not([data-pop])');
      const r = t && [...t.querySelectorAll('tr[data-slug]')].find(x => x.querySelector('.no span').textContent === '1');
      a.hidden = !r;
      if (!r || a.dataset.slug === r.dataset.slug + tot1(r)) return;
      const n = r.querySelector('td.name a'), ph = r.querySelector('.ph');
      const cm = a.querySelector('.cm');
      cm.querySelector('.mk').textContent = n.querySelector('.mk').textContent;
      cm.querySelector('b').textContent = n.querySelector('b').textContent;
      const sz = r.querySelector('td.name .nsz');
      let cz = cm.querySelector('.csz');
      if (sz) { if (!cz) { cz = document.createElement('span'); cz.className = 'csz'; cm.append(cz); } cz.textContent = sz.textContent; } else if (cz) cz.remove();
      a.querySelector('.cv b').textContent = tot1(r);
      a.querySelector('.cbp').textContent = r.cells[3].firstChild.textContent.replace('円', ''); // 値下がりの印（.pdn）は除く
      a.querySelector('.cba').textContent = r.querySelector('.ac').firstChild.textContent.replace('円', '');
      if (ph) a.querySelector('.ci').innerHTML = ph.innerHTML;
      a.dataset.slug = r.dataset.slug + tot1(r);
    });
  }
  const tot1 = r => r.querySelector('.tot b').textContent;
  const noOf = r => +r.querySelector('.no span').textContent; // 総額の順位
  // 上位3機種の写真カード：総額の表（1つ目の tbody）の見えている行のうち、総額の順位の上から3機種で作り直す（表の並び順には左右されない）
  function cards() {
    document.querySelectorAll('.top3[data-cls]').forEach(box => {
      const t = document.querySelector('table.rank[data-cls="' + box.dataset.cls + '"]');
      if (!t) return;
      const rows = [...t.tBodies[0].querySelectorAll('tr[data-slug]')].filter(r => !r.hidden).map(r => [noOf(r), r]) // 順位は1行1回だけ読む（区分ページは数百行あるため）
        .sort((a, b) => a[0] - b[0]).slice(0, 3).map(x => x[1]);
      const old = Object.fromEntries([...box.children].map(a => [a.dataset.slug, a]));
      box.textContent = '';
      box.hidden = !rows.length;
      rows.forEach(r => {
        let a = old[r.dataset.slug];
        if (!a) {
          const n = r.querySelector('td.name a'), ph = r.querySelector('.ph');
          a = document.createElement('a');
          a.className = 'card'; a.dataset.slug = r.dataset.slug; a.href = n.href;
          a.innerHTML = '<span class="cn"></span><span class="cimg"></span><span class="mk"></span><b class="md"></b>'
            + '<span class="cv"><span class="yrs"></span>年総額<b></b></span><small class="cp"></small>';
          a.querySelector('.cimg').innerHTML = ph ? ph.innerHTML : '';
          a.querySelector('.mk').textContent = n.querySelector('.mk').textContent;
          a.querySelector('.md').textContent = n.querySelector('b').textContent;
          const sz = r.querySelector('td.name .nsz'); // 区分の中で大きさが違うときだけ行にある（_rows.html の sz_sp）
          if (sz) { const e = document.createElement('small'); e.className = 'csz'; e.textContent = sz.textContent; a.querySelector('.md').after(e); }
          a.querySelector('.cp').textContent = '本体 ' + r.cells[3].firstChild.textContent; // 値下がりの印（.pdn）は除く
        }
        const no = r.querySelector('.no span').textContent;
        const cn = a.querySelector('.cn');
        cn.textContent = cn.dataset.r = no;
        a.querySelector('.cv .yrs').textContent = yearsEl.value ? parseInt(yearsEl.value, 10) || '' : '';
        a.querySelector('.cv b').textContent = r.querySelector('.tot b').textContent;
        box.append(a);
      });
    });
  }
  // 並び替え（区分ページだけ）：表の行を本体価格・年間の費用の安い順に並べる。順位の数字は総額の順位のまま
  const sortEl = document.getElementById('f-sort');
  function sortRows() {
    if (!sortEl) return;
    const by = sortEl.value, cost = costFn();
    const key = r => { const d = byslug[r.dataset.slug]; return !by ? 0 : !d ? Infinity : by === 'price' ? d.price : (isFinite(cost(d)) ? cost(d) : Infinity); };
    ranks.forEach(t => {
      const rows = [...t.tBodies[0].querySelectorAll('tr[data-slug]')].map(r => ({ r, br: r.nextElementSibling, k: key(r), n: noOf(r) }));
      rows.sort((a, b) => (a.k === b.k ? 0 : a.k - b.k) || a.n - b.n);
      t.tBodies[0].append(...rows.flatMap(x => [x.r, x.br]));
    });
    document.getElementById('f-sn').hidden = !by;
    popHide();
    document.querySelectorAll('h3 .srt').forEach(e => e.textContent = sortEl.selectedOptions[0].text); // 表の見出し
  }
  // 絞り込み：総額の安い順の表（table.rank[data-cls]）だけ。ジャンルのトップは表に出ている上位の中から選ぶ
  const fm = document.getElementById('filter');
  const mkEl = document.getElementById('f-mk'), maxEl = document.getElementById('f-max');
  const wEl = document.getElementById('f-w'), dEl = document.getElementById('f-d'); // 置き場所の幅・奥行（cm）。行の data-w・data-d（mm）と比べ、大きさの登録がない機種は隠す
  const ranks = [...document.querySelectorAll('table.rank[data-cls]')];
  // 機種の多い区分ページ：上から30機種だけ見せる表（table.rank.clip）。ボタンか、絞り込み・行へのジャンプで全部を開く
  const mrOf = t => { const w = t.closest('.tablewrap'), p = w && w.nextElementSibling; return p && p.classList.contains('morerows') ? p : null; };
  const unclip = (t, focus) => {
    if (!t || !t.classList.contains('clip')) return;
    t.classList.remove('clip');
    const p = mrOf(t); if (p) p.remove();
    const a = focus && t.tBodies[0].rows[60] && t.tBodies[0].rows[60].querySelector('td.name a');
    if (a) a.focus({ preventScroll: true });
  };
  ranks.forEach(t => { const p = mrOf(t); if (p) p.querySelector('button').addEventListener('click', () => unclip(t, true)); });
  const spEls = [...document.querySelectorAll('#filter .f-sp')]; // 仕様（genre.json の filters）。行の data-f<番号> と比べる
  const mkOf = r => (r.querySelector('.mk') || {}).textContent || '';
  // 型番の絞り込み（区分ページだけ。保存しない）。search.js の norm と同じ（全角・半角、大文字・小文字、区切りの違いを無視）
  const qEl = document.getElementById('f-q');
  const szEl = document.getElementById('f-sz'); // 大きさ（区分ページだけ。区分の中の大きさが2〜8種類のとき。行の data-sz と比べる。保存しない）
  const norm = s => s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, '');
  const qKey = new WeakMap();
  const qOf = r => { let k = qKey.get(r); if (k === undefined) { k = norm(r.querySelector('td.name a').textContent); qKey.set(r, k); } return k; };
  let fWas = true; // 前の呼び出しで行を隠したか（開いたときは念のため1回は全行を見る）
  // 絞り込み・並び替えの間は「人気の機種」の表（見出し・注記ごと）を隠す。絞り込みが効かない表が、絞り込んだ表の上に画面何枚分も続いていたため
  let fOn = false;
  const pops = [...document.querySelectorAll('.tablewrap.pop')].map(w => [w.previousElementSibling, w, w.nextElementSibling].filter(e => e && (e === w || e.tagName === 'H3' || e.classList.contains('popnote'))));
  function popHide() { const h = fOn || !!(sortEl && sortEl.value); pops.forEach(es => es.forEach(e => { if (e.hidden !== h) e.hidden = h; })); }
  function filter() {
    if (!fm) return;
    const mk = mkEl.value, max = parseFloat(maxEl.value);
    const sp = spEls.filter(e => e.value).map(e => ['data-f' + e.dataset.i, e.value]);
    const q = qEl ? norm(qEl.value) : '';
    const sz = szEl ? szEl.value : '';
    const pw = wEl ? parseFloat(wEl.value) : NaN, pd = dEl ? parseFloat(dEl.value) : NaN;
    const pl = pw > 0 || pd > 0;
    const fits = r => !pl || (r.dataset.w && !(pw > 0 && +r.dataset.w > pw * 10) && !(pd > 0 && +r.dataset.d > pd * 10));
    const on = !!sz || !!mk || max >= 0 || sp.length > 0 || !!q || pl;
    const alt = kAlt(); // 「冷房だけ」のとき、冷房の電力量のない機種は隠す（絞り込みの表示には数えない）
    let n = 0, all = 0;
    const skip = !on && !alt && !fWas; // 絞り込みがなく、隠した行もない：行には触らない（区分ページは数百行あり、開いたときの処理を軽くする）
    fWas = on || alt;
    fOn = on; popHide();
    if (on) ranks.forEach(t => unclip(t)); // 隠した行で数え方がずれないよう、絞り込むときは全部を見せる
    ranks.forEach(t => {
      let shown = 0;
      if (skip) { shown = t.tBodies[0] ? t.tBodies[0].querySelectorAll('tr[data-slug]').length : 0; all += shown; }
      else [...t.tBodies].forEach((b, i) => b.querySelectorAll('tr[data-slug]').forEach(r => {
        const d = byslug[r.dataset.slug];
        const ok = i > 0 || ((!mk || mkOf(r) === mk) && !(max >= 0 && !(d && d.price <= max))
          && sp.every(([k, v]) => r.getAttribute(k) === v) && (!q || qOf(r).includes(q)) && (!sz || r.dataset.sz === sz) && fits(r)) && !(alt && d && d.k2 == null);
        if (r.hidden !== !ok) r.hidden = r.nextElementSibling.hidden = !ok; // 変わる行だけ書き換える
        if (i === 0) { all++; if (ok) shown++; }
      }));
      n += shown;
      const none = t.closest('section') && t.closest('section').querySelector('.fnone');
      if (none) none.hidden = !on || shown > 0;
    });
    const st = document.getElementById('f-st');
    st.hidden = !on;
    const top = fm.dataset.top;
    const plTxt = pl ? '置き場所 ' + [pw > 0 ? '幅' + pw : '', pd > 0 ? '奥行' + pd : ''].filter(Boolean).join('×') + 'cm以下' : '';
    st.firstChild.textContent = [q ? '「' + qEl.value.trim() + '」' : '', sz, mk, max >= 0 ? fmt(max) + '円以下' : '', plTxt, ...sp.map(x => x[1])].filter(Boolean).join('・') + '：'
      + (top ? '各区分の上位' + top + '機種のうち' : all + '機種中') + n + '機種（順位は絞り込む前' + (pl ? '。大きさの登録がない機種は除く' : '') + '）';
    spEls.forEach(e => { keep[e.dataset.i] = e.value; }); // この区分にない項目は、選んだ値をそのまま残す
    const any = on || Object.values(keep).some(Boolean);
    put(ss, 'kc:filter:' + gid, any ? JSON.stringify({ mk, max: max >= 0 ? max : '', sp: keep, pw: pw > 0 ? pw : '', pd: pd > 0 ? pd : '' }) : null);
    cards();
  }
  // メーカーの選択肢：表にある機種のメーカー（隠しの行を読み込んだら足す）
  // メーカー別・仕様で選ぶ・幅で選ぶページの「○機種をすべて見る」から来たとき（#mk=…&f0=…&w=…）：その条件だけで絞り込む（ほかの絞り込みは外す）。読んだら # は消す
  // ジャンルのトップの「容量で見る」から来たとき（#sz=101～150L）：大きさだけで絞り込む（大きさは保存しないので、この値は下で欄に入れる）
  const fh = fm && /^#((?:mk|f\d+|w|d|sz)=[^#]*)$/.exec(location.hash);
  let szH = '';
  if (fh) {
    const q = new URLSearchParams(fh[1]), sp0 = {};
    szH = q.get('sz') || '';
    q.forEach((v, k) => { if (/^f\d+$/.test(k)) sp0[k.slice(1)] = v; });
    put(ss, 'kc:filter:' + gid, JSON.stringify({ mk: q.get('mk') || '', max: '', sp: sp0, pw: +q.get('w') || '', pd: +q.get('d') || '' }));
    try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* 消せなくても絞り込みは使える */ }
  }
  let f = {};
  try { f = JSON.parse(get(ss, 'kc:filter:' + gid)) || {}; } catch (e) { /* 壊れた値は使わない */ }
  const keep = { ...f.sp };
  function fillMakers(cur) {
    const mks = [...new Set(ranks.flatMap(t => [...t.querySelectorAll('tr[data-slug]')]).map(mkOf).filter(Boolean))];
    if (cur && !mks.includes(cur)) mks.push(cur); // 前のページで選んだメーカー（この区分にない場合も残す）
    mks.sort((a, b) => a.localeCompare(b, 'ja'));
    mkEl.length = 1;
    mks.forEach(m => mkEl.add(new Option(m, m)));
    mkEl.value = cur || '';
  }
  if (fm) {
    if (!ranks.some(t => t.querySelector('tr[data-slug]'))) fm.hidden = true;
    const tg = fm.querySelector('.ftg'); // スマホでたたんだ絞り込みを開く・閉じる
    if (tg) tg.addEventListener('click', () => { const o = fm.classList.toggle('open'); tg.setAttribute('aria-expanded', o); });
    fillMakers(f.mk);
    if (f.max !== '' && f.max >= 0) maxEl.value = f.max;
    [[wEl, f.pw], [dEl, f.pd]].forEach(([e, v]) => { if (e) { e.value = v > 0 ? v : ''; e.addEventListener('input', filter); } });
    spEls.forEach(e => {
      const v = keep[e.dataset.i];
      if (v && ![...e.options].some(o => o.value === v)) e.add(new Option(v, v)); // 前のページで選んだ値（この区分にない場合も残す）
      e.value = v || '';
      e.addEventListener('change', filter);
    });
    mkEl.addEventListener('change', filter);
    maxEl.addEventListener('input', filter);
    if (qEl) { qEl.value = ''; qEl.addEventListener('input', filter); }
    if (szEl) { szEl.value = [...szEl.options].some(o => o.value === szH) ? szH : ''; szEl.addEventListener('change', filter); }
    if (sortEl) { sortEl.value = ''; sortEl.addEventListener('change', sortRows); }
    document.getElementById('f-clr').addEventListener('click', () => { mkEl.value = ''; maxEl.value = ''; if (wEl) wEl.value = ''; if (dEl) dEl.value = ''; if (qEl) qEl.value = ''; if (szEl) szEl.value = ''; spEls.forEach(e => { e.value = ''; }); Object.keys(keep).forEach(k => delete keep[k]); filter(); });
  }
  // ジャンルのトップ：値を変えると上位に入りうる機種の行は別のファイル（table の data-more）。値を変えるときに読み込む
  // 読み込めなかったときは、表にある機種だけで計算し、次に値を変えたときにもう一度読み込む
  const lazy = ranks.filter(t => t.dataset.more && t.tBodies[1]);
  let moreP = null;
  function loadMore() {
    if (!lazy.length) return Promise.resolve();
    if (!moreP) moreP = fetch(lazy[0].dataset.more).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); }).then(html => {
      const doc = new DOMParser().parseFromString(html, 'text/html');
      lazy.splice(0).forEach(t => {
        const src = doc.querySelector('table[data-cls="' + t.dataset.cls + '"] tbody');
        if (src) t.tBodies[1].append(...src.children);
      });
      if (fm) fillMakers(mkEl.value);
    }).catch(() => { moreP = null; });
    return moreP;
  }
  const update = () => loadMore().then(() => { recalc(); sortRows(); filter(); cmpDraw(); });
  document.getElementById('calc')?.addEventListener('focusin', () => loadMore(), { once: true });
  inputs.forEach(([e, k]) => e.addEventListener('input', () => {
    const n = num(k, e.value);
    if (valid(e, n)) put(ls, k, n === +e.defaultValue ? null : String(n));
    showSaved();
    update();
  }));
  inputs.forEach(([e, k]) => e.addEventListener('change', () => { // 入力を終えたら、計算に使った整数を欄に出す
    const n = num(k, e.value);
    if (/^kc:(years|uses):/.test(k) && isFinite(n) && String(n) !== e.value) e.value = n;
  }));
  const kNote = () => { const e = document.getElementById('kmode-on'); if (e) e.hidden = !kAlt(); };
  if (kmodeEl) kmodeEl.addEventListener('change', () => { put(ss, 'kc:kmode:' + gid, kAlt() ? 'a' : null); kNote(); update(); });
  if (savedEl) document.getElementById('reset').addEventListener('click', () => {
    inputs.forEach(([e, k]) => { e.value = e.defaultValue; put(ls, k, null); });
    showSaved(); update();
  });
  // 並べて比べる：表の行の「比べる」で3機種まで選び、画面の下の欄に本体・年間の費用・総額を並べる
  // 選んだ機種は同じジャンルの中で保つ（localStorage の kc:cmp:<ジャンル>。区分ページとジャンルのトップで共通）。価格はページの DATA を優先し、なければ選んだときの値
  const CMP_N = 3, ckey = 'kc:cmp:' + gid;
  let picks = [], cmsg = '';
  try { picks = (JSON.parse(get(ls, ckey)) || []).filter(x => x && x.s && x.d).slice(0, CMP_N); } catch (e) { picks = []; }
  picks.forEach(x => { if (!x.c && byslug[x.s]) x.c = byslug[x.s].c; }); // 区分を持たない前の保存の値
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const head = i => { const t = document.querySelector('table.rank[data-cls] thead'); return t ? t.rows[0].cells[i].textContent : ''; };
  const cbar = document.createElement('div');
  cbar.className = 'cmpbar'; cbar.hidden = true;
  cbar.innerHTML = '<div class="cb-body" id="cb-body" hidden><div class="tablewrap"><table class="cbt"></table>'
    + '<p class="cb-sh"><button type="button" class="cb-share">この比較をリンクで送る</button><span class="cb-shm" aria-live="polite"></span></p></div></div>'
    + '<div class="cb-row"><span class="cb-n" aria-live="polite"></span><button type="button" class="cb-open" aria-expanded="false" aria-controls="cb-body">並べて比べる</button><button type="button" class="cb-x">選択を解除</button></div>';
  document.body.append(cbar);
  const cbody = cbar.querySelector('.cb-body'), copen = cbar.querySelector('.cb-open');
  function cmpTable() {
    const years = parseInt(yearsEl.value) || 0, cost = costFn();
    const rs = picks.map(x => { const d = byslug[x.s] || x.d, ac = cost(d); return { x, p: d.price, ac, tot: d.price + ac * years, y: yurl(x) }; });
    const min = Math.min(...rs.map(r => r.tot).filter(isFinite));
    const no = '<span class="muted">−</span>'; // 「冷房だけ」で冷房の電力量のない機種
    const row = (th, f) => '<tr><th>' + th + '</th>' + rs.map(r => '<td>' + f(r) + '</td>').join('') + '</tr>';
    cbar.querySelector('.cbt').innerHTML = '<tr><th></th>' + rs.map(r => '<th><a href="' + esc(r.x.h) + '"><span class="mk">' + esc(r.x.mk) + '</span>' + esc(r.x.md)
      + '</a><button type="button" class="cb-rm" data-s="' + esc(r.x.s) + '" aria-label="' + esc(r.x.md) + 'を外す">×</button></th>').join('') + '</tr>'
      + (rs.some(r => r.x.z) ? row(esc(head(2)), r => esc(r.x.z || '')) : '')
      + row('本体最安値', r => fmt(r.p) + '円')
      + row(esc(head(4)), r => isFinite(r.ac) ? fmt(r.ac) + '円<small>月' + fmt(r.ac / 12) + '円</small>' : no)
      + row(years + '年総額', r => isFinite(r.tot) ? '<b>' + fmt(r.tot) + '円</b>' : no)
      + (rs.length > 1 ? row('総額の差', r => !isFinite(r.tot) ? no : r.tot - min < 0.5 ? '<span class="cb-best">最安</span>' : '＋' + fmt(r.tot - min) + '円') : '')
      + cmpBack(rs, row)
      + cmpSpecs()
      + (rs.some(r => r.y) ? row('店', r => r.y ? '<a class="cb-shop" aria-label="Yahoo!ショッピングで見る" href="' + esc(r.y) + '" rel="sponsored nofollow noopener" target="_blank">Yahoo!<span>で見る</span></a>' : '<span class="muted">−</span>') : '');
  }
  // 差額が戻る年数：本体がいちばん安い機種と比べ、本体の差額を年間の費用の差で取り戻す年数（機種ページの「ほかの機種と比べる」と同じ計算、FAR 年以上は年数を出さない）
  function cmpBack(rs, row) {
    if (rs.length < 2) return '';
    const b = rs.reduce((a, r) => r.p < a.p ? r : a);
    if (rs.every(r => r.p === b.p)) return '';
    return row('差額が戻る年数<small>本体最安と比べ</small>', r => {
      if (r === b) return '<span class="muted">本体が最安</span>';
      if (r.p === b.p || !isFinite(r.ac) || !isFinite(b.ac)) return '<span class="muted">−</span>';
      if (r.ac >= b.ac) return '<span class="muted">戻らない</span>';
      const y = (r.p - b.p) / (b.ac - r.ac);
      return y >= FAR ? FAR + '年以上' : '約' + y.toFixed(1) + '年';
    });
  }
  // 仕様の行：選んだ機種の区分の一覧 class/<区分>.json（機種ページの「ほかの機種と比べる」と同じ）を開いたときに読み、届いたら表を書き直す
  // どの機種にも値がない項目は出さない。同じ値の行は薄く、違う行は太字（機種ページと同じ）
  const specs = {};
  function cmpSpecs() {
    const cs = [...new Set(picks.map(x => x.c).filter(Boolean))];
    if (!window.fetch || !cs.length) return '';
    const todo = cs.filter(c => !(c in specs));
    if (todo.length) {
      todo.forEach(c => { specs[c] = null; });
      Promise.all(todo.map(c => fetch(new URL('../class/' + encodeURIComponent(c) + '.json', picks.find(x => x.c === c).h))
        .then(r => r.ok ? r.json() : {}).catch(() => ({})).then(j => { specs[c] = j; })))
        .then(() => { if (!cbody.hidden) cmpTable(); });
    }
    if (cs.some(c => !specs[c])) return '';
    const labels = [], vals = picks.map(x => { // 仕様の見出し（区分ごとに値のない項目は省かれているので、見出しの名前で合わせる）→ 値
      const j = specs[x.c] || {}, sp = j.sp || [], i = (j.m || []).findIndex(m => m[0] === x.s), sv = i >= 0 && j.sv ? j.sv[i] || [] : [], o = {};
      sp.forEach((p, k) => { if (!labels.some(l => l[0] === p[0])) labels.push(p); if (sv[k] !== undefined && sv[k] !== '') o[p[0]] = sv[k] + p[1]; });
      return o;
    });
    return labels.map(([l]) => {
      const vs = vals.map(o => o[l] || '');
      if (!vs.some(Boolean) || vs.every((v, i) => v === picks[i].z)) return ''; // 上の大きさの行と同じなら出さない
      return '<tr class="sp' + (vs.every(v => v === vs[0]) ? ' eq' : '') + '"><th>' + esc(l) + '</th>' + vs.map(v => '<td>' + (v ? esc(v) : '<span class="muted">−</span>') + '</td>').join('') + '</tr>';
    }).join('');
  }
  // 店へのリンク：いまのページの行にあればその URL（毎日の価格の出品）、なければ選んだときの URL
  const yhref = r => { const a = r && (r.querySelector('a.yh') || (r.nextElementSibling && r.nextElementSibling.querySelector('a.yh'))); return a ? a.href : ''; };
  const yurl = x => yhref(document.querySelector('table.rank tr[data-slug="' + CSS.escape(x.s) + '"]')) || x.y || '';
  function cmpDraw() {
    const on = new Set(picks.map(x => x.s));
    document.querySelectorAll('table.rank tr[data-slug] > td.no').forEach(td => { // 1回で、ボタンを付けて状態を書く（変わるときだけ）
      let b = td.querySelector('.cmpck');
      if (!b) {
        b = document.createElement('button');
        b.type = 'button'; b.className = 'cmpck';
        td.append(b);
      }
      const p = String(on.has(td.parentNode.dataset.slug));
      if (b.getAttribute('aria-pressed') !== p) {
        b.setAttribute('aria-pressed', p);
        b.textContent = p === 'true' ? '比較中' : '比べる';
      }
    });
    cbar.hidden = !picks.length;
    document.body.classList.toggle('has-cmp', picks.length > 0);
    cbar.querySelector('.cb-n').innerHTML = cmsg || '比べる機種 <b>' + picks.length + '</b>/' + CMP_N + (picks.length < 2 ? '<small>もう1機種選ぶと並べられます</small>' : '');
    copen.disabled = picks.length < 2;
    if (picks.length < 2) cbody.hidden = true;
    copen.setAttribute('aria-expanded', !cbody.hidden);
    copen.textContent = cbody.hidden ? '並べて比べる' : '閉じる';
    if (!cbody.hidden) cmpTable();
  }
  const cmpSave = () => { put(ls, ckey, picks.length ? JSON.stringify(picks) : null); cmsg = ''; cmpDraw(); };
  document.addEventListener('click', ev => {
    const b = ev.target.closest('.cmpck, .cb-rm');
    if (!b) return;
    const r = b.closest('tr'), s = b.dataset.s || r.dataset.slug, i = picks.findIndex(x => x.s === s);
    if (i >= 0) { picks.splice(i, 1); cmpSave(); return; }
    if (picks.length >= CMP_N) { cmsg = CMP_N + '機種まで選べます。どれかを外してください'; cmpDraw(); return; }
    const a = r.querySelector('td.name a'), d = byslug[s], z = r.cells[2];
    if (!a || !d) return;
    picks.push({ s, c: d.c, mk: a.querySelector('.mk').textContent, md: a.querySelector('b').textContent, h: a.href,
      z: z && z.firstChild ? z.firstChild.textContent : '', y: yhref(r), d: { price: d.price, kwh: d.kwh, kpu: d.kpu, wpu: d.wpu, k2: d.k2 } });
    cmpSave();
  });
  copen.addEventListener('click', () => { cbody.hidden = !cbody.hidden; cmpDraw(); });
  if (location.hash === '#cmp' && picks.length > 1) cbody.hidden = false; // 機種ページの「並べて比べる」から来たときは開いておく
  cbar.querySelector('.cb-x').addEventListener('click', () => { picks = []; cbody.hidden = true; cmpSave(); });
  cmpDraw();
  // この比較をリンクで送る：#cmp=<区分>~<slug>,…（ページの URL は今のまま、ハッシュなので検索のページは増えない）。家族に相談するときなどに
  // スマホは共有の画面（navigator.share）、PC はリンクをコピー。開いた側は区分の一覧 class/<区分>.json から機種名と計算用の値を読み、比べるリストをその機種に置き換えて欄を開く
  const shm = cbar.querySelector('.cb-shm');
  cbar.querySelector('.cb-share').addEventListener('click', () => {
    const u = location.href.split('#')[0] + '#cmp=' + picks.map(x => encodeURIComponent((x.c || '') + '~' + x.s)).join(',');
    const done = t => { shm.textContent = t; };
    if (navigator.share) { navigator.share({ title: document.title, url: u }).catch(() => {}); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(u).then(() => done('リンクをコピーしました'), () => done('このリンクを送ってください：' + u));
    else done('このリンクを送ってください：' + u);
  });
  const shared = /^#cmp=(.+)$/.exec(location.hash), rlink = document.querySelector('table.rank td.name a');
  if (shared && rlink && window.fetch) {
    const want = shared[1].split(',').map(t => decodeURIComponent(t).split('~')).filter(t => t.length === 2 && t[1]).slice(0, CMP_N);
    const gbase = new URL('../', rlink.href), cs = [...new Set(want.map(t => t[0]).filter(Boolean))];
    Promise.all(cs.map(c => fetch(new URL('class/' + encodeURIComponent(c) + '.json', gbase)).then(r => r.ok ? r.json() : {}).catch(() => ({})).then(j => [c, j])))
      .then(js => {
        const got = Object.fromEntries(js), np = [];
        want.forEach(([c, s]) => {
          const j = got[c] || {}, m = (j.m || []).find(v => v[0] === s);
          if (!m) return;
          const r = document.querySelector('table.rank tr[data-slug="' + CSS.escape(s) + '"]'), z = r && r.cells[2];
          const d = byslug[s] || { price: m[3], kwh: m[4], kpu: m[5], wpu: m[6], k2: m[7] };
          np.push({ s, c, mk: (j.mk || [])[m[1]] || '', md: m[2], h: new URL('models/' + encodeURIComponent(s) + '.html', gbase).href,
            z: z && z.firstChild ? z.firstChild.textContent : '', y: yhref(r), d: { price: d.price, kwh: d.kwh, kpu: d.kpu, wpu: d.wpu, k2: d.k2 } });
        });
        if (np.length < 2) return;
        if (np.some(x => !x.z)) np.forEach(x => { x.z = ''; }); // このページにない機種は大きさが分からないので、大きさは仕様の行に任せる
        picks = np; cbody.hidden = false; cmpSave();
        history.replaceState(null, '', location.pathname + location.search + '#cmp');
      });
  }
  // 計算の条件の札：計算式の欄が画面の上に流れ、ランキングの表が見えているあいだだけ、左下に「13年・31円/kWh 変える ↑」を出す
  // 押すと計算式の欄へ戻る（入力欄にはフォーカスしない＝スマホでキーボードを出さない）。比べる欄が出ているときは CSS で隠す
  const fbox = document.getElementById('calc')?.closest('.formula');
  if (fbox && ranks.length) {
    const cond = document.createElement('button');
    cond.type = 'button'; cond.className = 'cond'; cond.hidden = true;
    cond.setAttribute('aria-label', '計算の条件（使う年数・単価）を変える');
    document.body.append(cond);
    const unit = rateEl.parentNode.textContent.trim();
    const condTxt = () => {
      const y = num('kc:years:', yearsEl.value), r = parseFloat(rateEl.value);
      let t = (isFinite(y) ? y : '－') + '年・' + (isFinite(r) ? r : '－') + unit;
      if (usesEl) t += '・' + usesEl.value + '回/年';
      if (kAlt()) t += '・冷房だけ';
      const st = document.getElementById('f-st');
      if (st && !st.hidden) t += '・絞り込み中';
      return t;
    };
    let tick = 0;
    const place = () => {
      tick = 0;
      const vh = window.innerHeight, on = fbox.getBoundingClientRect().bottom < 0
        && ranks.some(t => { const b = t.getBoundingClientRect(); return b.top < vh && b.bottom > 0; });
      if (on) { const h = esc(condTxt()) + '<b>変える ↑</b>'; if (cond.innerHTML !== h) cond.innerHTML = h; }
      if (cond.hidden === on) cond.hidden = !on;
    };
    const later = () => { if (!tick) tick = requestAnimationFrame(place); };
    window.addEventListener('scroll', later, { passive: true });
    window.addEventListener('resize', later);
    document.addEventListener('input', later);
    document.addEventListener('change', later);
    cond.addEventListener('click', () => {
      fbox.scrollIntoView({ block: 'start', behavior: 'smooth' });
      fbox.classList.remove('flash'); void fbox.offsetWidth; fbox.classList.add('flash');
    });
  }
  // ページを開いたとき：保存した値があれば入れて計算し直す
  let changed = false;
  inputs.forEach(([e, k]) => {
    const v = num(k, get(ls, k));
    if (valid(e, v) && v !== +e.value) { e.value = v; changed = true; }
  });
  if (kmodeEl) { kmodeEl.value = get(ss, 'kc:kmode:' + gid) === 'a' ? 'a' : ''; if (kAlt()) changed = true; kNote(); }
  showSaved();
  filter();
  (changed ? update() : Promise.resolve()).then(() => {
    jumpRow();
    // 「○機種をすべて見る」から来たとき：絞り込みの欄と結果の1行（と上位3機種のカード）から見せる。区分の総額1位の欄は絞り込む前のままのため
    if (fh && !document.getElementById('f-st').hidden) window.scrollTo(0, fm.getBoundingClientRect().top + window.scrollY - 12);
  });
  // 機種ページの「総額の安さ○位」から来たとき（#r-<slug>）：その機種の行に色を付けて画面の中ほどへ。絞り込みで隠れていれば解除する
  function jumpRow() {
    const m = /^#r-([a-z0-9-]+)$/.exec(location.hash);
    const r = m && ranks.map(t => t.tBodies[0] && t.tBodies[0].querySelector('tr[data-slug="' + m[1] + '"]')).find(Boolean);
    if (!r) return;
    if (r.hidden && fm) document.getElementById('f-clr').click();
    unclip(r.closest('table'));
    r.classList.add('hit');
    r.scrollIntoView({ block: 'center' });
  }

  // 価格のない機種のページ：入力欄（#mcalc）か保存した値で、年間の費用・使う年数分の費用と、
  // 「いま買える同じ区分の機種」（#alt。総額・年間の差・元が取れる年数・区分の中の順位・並び）を計算し直す。この機種の本体価格は0として扱う
  function noPrice(M) {
    const keys = { rate: [M.rk || 'kc:rate', 1, M.rmax || 100], years: ['kc:years:' + M.g, 1, M.ymax], uses: ['kc:uses:' + M.g, 0, 5000], water: ['kc:water', 0, 2000] };
    const v = {};
    const ok = (n, x) => isFinite(x) && x >= keys[n][1] && x <= keys[n][2];
    Object.entries(keys).forEach(([n, [k]]) => {
      if (M[n] == null) return;
      const x = num(k, get(ls, k));
      v[n] = ok(n, x) ? x : M[n];
    });
    const changed = () => Object.keys(v).some(n => v[n] !== M[n]);
    const kEl = document.getElementById('m-kmode'), kk = 'kc:kmode:' + M.g;
    let alt = !!kEl && get(ss, kk) === 'a';
    const elec = t => (t.length > 2 && t[2] != null) ? t[2] * v.uses * v.rate : alt ? (t[4] != null ? t[4] * v.rate : NaN) : t[1] * v.rate;
    const wat = t => (t.length > 2 && t[2] != null && t[3] != null && v.water != null) ? t[3] * v.uses / 1000 * v.water : 0;
    const cost = t => elec(t) + wat(t);
    const tot = t => t[0] + cost(t) * v.years;
    const saved = document.getElementById('saved');
    const fields = Object.keys(v).map(n => [n, document.getElementById('m-' + n)]).filter(([, e]) => e);
    fields.forEach(([n, e]) => {
      e.value = v[n];
      e.addEventListener('input', () => {
        const x = num(keys[n][0], e.value);
        if (!ok(n, x)) return;
        v[n] = x;
        put(ls, keys[n][0], x === M[n] ? null : String(x));
        apply();
      });
      e.addEventListener('change', () => { if (String(v[n]) !== e.value) e.value = v[n]; });
    });
    if (saved) document.getElementById('reset').addEventListener('click', () => {
      Object.keys(v).forEach(n => { v[n] = M[n]; put(ls, keys[n][0], null); });
      fields.forEach(([n, e]) => { e.value = v[n]; });
      apply();
    });
    if (kEl) {
      kEl.value = alt ? 'a' : '';
      kEl.addEventListener('change', () => { alt = kEl.value === 'a'; put(ss, kk, alt ? 'a' : null); apply(); });
    }
    if (changed() || alt) apply();
    function apply() {
      if (saved) saved.hidden = !changed();
      const me = M.m[M.me], cm = cost(me);
      const set = (sel, txt) => document.querySelectorAll(sel).forEach(e => e.textContent = txt);
      set('.yrs', v.years);
      set('#t-run', fmt(cm * v.years));
      set('.n-rate', v.rate); set('.n-uses', v.uses); set('.n-water', v.water);
      set('.n-ac', fmt(cm)); set('.n-mo', fmt(cm / 12)); set('.n-el', fmt(elec(me))); set('.n-wc', fmt(wat(me)));
      document.querySelectorAll('.n-ex').forEach(e => e.textContent = fmt(e.dataset.k * v.rate));
      if (M.dry) set('.n-dry', fmt(M.dry * v.uses * v.rate));
      perLine(v);
      medLine(M, cost, me);
      if (kEl) {
        const kn = document.getElementById('m-kmode-on'), kl = document.querySelector('.n-kl'), kw = document.querySelector('.n-kwh'), kr = document.querySelector('.k.run .kl');
        if (kn) kn.hidden = !alt;
        if (kr) { kr.dataset.o = kr.dataset.o || kr.textContent; kr.textContent = kr.dataset.o + (alt ? '（' + kEl.options[1].textContent + '）' : ''); }
        if (kl) { kl.dataset.o = kl.dataset.o || kl.textContent; kl.textContent = alt ? kEl.dataset.l : kl.dataset.o; }
        if (kw) { kw.dataset.o = kw.dataset.o || kw.textContent; kw.textContent = alt ? fmt(me[4]) : kw.dataset.o; }
        document.querySelectorAll('[data-x="' + M.ka + '"]').forEach(e => { e.hidden = alt; });
      }
      // いま買える同じ区分の機種：年間の差は model.html と同じく、どちらも円に丸めてから引く
      const all = M.cls.map(tot).filter(isFinite);
      const rank = x => 1 + all.filter(y => y < x - 0.5).length;
      const tb = document.querySelector('#alt tbody');
      if (!tb) return;
      const rows = [...tb.querySelectorAll('tr[data-slug]')].map(r => ({ r, t: M.m[r.dataset.slug] }));
      rows.forEach(({ r, t }) => { r.hidden = !t || !isFinite(tot(t)); });
      rows.filter(({ r }) => !r.hidden).sort((a, b) => tot(a.t) - tot(b.t)).forEach(({ r, t }) => {
        const T = tot(t), no = r.querySelector('.no span'), d = rnd(cost(t)) - rnd(cm), df = r.querySelector('.df');
        if (no) no.dataset.r = no.textContent = rank(T);
        r.querySelector('.tot').innerHTML = '<b>' + fmt(T) + '円</b>';
        let h = d === 0 ? '同じ' : (d > 0 ? '+' : '−') + Math.abs(d).toLocaleString('ja-JP') + '円';
        if (d < 0) { const pb = t[0] / -d; h += '<small class="pb">' + (pb >= FAR ? '元が取れるのは' + FAR + '年以上' : '約' + pb.toFixed(1) + '年で元が取れる') + '</small>'; }
        if (df) df.innerHTML = h;
        tb.appendChild(r);
      });
    }
  }

  // 機種ページ：入力欄（#mcalc）か保存した値で、総額・内訳・順位・総額が近い機種を計算し直す。入力した値は保存し、ほかのページでも使う
  // 機種ページの3つの数字の「同じ○○の中央値より年○円安い・高い」（model.html の .vmed）。区分の価格のある機種（M.cls）の年間の費用の中央値と比べる
  // 機種ページの年間の費用の下の「冷房1時間 約○円」「1回 約○円」「1日 約○円」（build_site.py の mper・sen と同じ桁：1円未満は小数2桁、それ以上は1桁）
  function perLine(v) {
    document.querySelectorAll('.n-per').forEach(e => {
      const y = e.dataset.k * v.rate + (+e.dataset.w || 0) / 1000 * (+v.water || 0);
      if (isFinite(y)) e.textContent = y < 1 ? y.toFixed(2) : y.toLocaleString('ja-JP', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    });
  }
  function medLine(M, cost, me) {
    const e = document.querySelector('.vmed');
    if (!e) return;
    const xs = M.cls.map(cost).filter(isFinite).sort((a, b) => a - b), n = xs.length, c = cost(me);
    e.hidden = n < MED_MIN || !isFinite(c);
    if (e.hidden) return;
    const md = n % 2 ? xs[(n - 1) / 2] : (xs[n / 2 - 1] + xs[n / 2]) / 2, d = rnd(c) - rnd(md);
    e.className = 'vmed' + (d < 0 ? ' lo' : d > 0 ? ' hi' : '');
    e.innerHTML = e.dataset.p + (d === 0 ? 'と同じ' : 'より<i class="vd">年<b>' + Math.abs(d).toLocaleString('ja-JP') + '円</b>' + (d < 0 ? '安い' : '高い') + '</i>');
  }

  // 機種ページの店の帯：最初の画面の店へのボタン（.ctas）が画面の上に流れたあと、画面の下に細い帯「機種名　最安値 69,800円 Yahoo!で見る › ×」を出す
  // 長いページを下まで読んだあと、店へ進むのに上まで戻らなくてよいように。本文の文字に札が重ならないよう、白地の帯（比べる欄 .cmpbar と同じ形）にする
  // ページの最後の店へのリンク（.endbuy）が見えるとき・入力欄に触れているとき（スマホのキーボード）・× を押したあと（このタブのあいだ）は出さない
  function shopPill() {
    const ctas = document.querySelector('.pricebox .ctas'), buy = ctas && ctas.querySelector('a.buy:not(.amz)');
    const pv = document.querySelector('.pricebox .keys .k .kv'), h1 = document.querySelector('main > h1');
    const foot = document.querySelector('section.endbuy') || document.querySelector('footer.site');
    if (!buy || !pv || get(ss, 'kc:noshop')) return;
    const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
    const box = document.createElement('div');
    box.className = 'mshop'; box.hidden = true;
    box.innerHTML = '<div class="ms-in"><span class="ms-m">' + esc(h1 ? [...h1.childNodes].filter(n => !(n.classList && n.classList.contains('h1sub'))).map(n => n.textContent).join('').trim() : '') + '</span>'
      + '<a><span>最安値 <b>' + esc(pv.textContent.trim()) + '</b></span><i>Yahoo!で見る ›</i></a>'
      + '<button type="button" aria-label="この帯を閉じる">×</button></div>';
    const a = box.querySelector('a');
    a.href = buy.href; a.rel = buy.rel; a.target = '_blank';
    document.body.append(box);
    let tick = 0, off = false;
    const place = () => {
      tick = 0;
      const vh = window.innerHeight, ae = document.activeElement;
      const typing = ae && /^(INPUT|SELECT|TEXTAREA)$/.test(ae.tagName);
      const on = !off && !typing && ctas.getBoundingClientRect().bottom < 0 && (!foot || foot.getBoundingClientRect().top > vh);
      if (box.hidden === on) { box.hidden = !on; document.body.classList.toggle('has-mshop', on); }
    };
    const later = () => { if (!tick) tick = requestAnimationFrame(place); };
    window.addEventListener('scroll', later, { passive: true });
    window.addEventListener('resize', later);
    document.addEventListener('focusin', later);
    document.addEventListener('focusout', () => setTimeout(later, 0));
    box.querySelector('button').addEventListener('click', () => { off = true; put(ss, 'kc:noshop', '1'); box.hidden = true; document.body.classList.remove('has-mshop'); });
  }
  function modelPage(M) {
    shopPill();
    const keys = { rate: [M.rk || 'kc:rate', 1, M.rmax || 100], years: ['kc:years:' + M.g, 1, M.ymax], uses: ['kc:uses:' + M.g, 0, 5000], water: ['kc:water', 0, 2000] };
    const v = {};
    const ok = (n, x) => isFinite(x) && x >= keys[n][1] && x <= keys[n][2];
    Object.entries(keys).forEach(([n, [k]]) => {
      if (M[n] == null) return;
      const x = num(k, get(ls, k));
      v[n] = ok(n, x) ? x : M[n];
    });
    const changed = () => Object.keys(v).some(n => v[n] !== M[n]);
    // 「冷房だけ」（エアコン。ランキングと同じ sessionStorage の kc:kmode:<ジャンル>）。冷房の値のない機種は NaN になり、順位・表から外す
    const kEl = document.getElementById('m-kmode'), kk = 'kc:kmode:' + M.g;
    let alt = !!kEl && get(ss, kk) === 'a';
    // t = [本体価格, 年間kWh, (1回のkWh, 1回のL, 冷房だけのkWh)]
    const elec = t => (t.length > 2 && t[2] != null) ? t[2] * v.uses * v.rate : alt ? (t[4] != null ? t[4] * v.rate : NaN) : t[1] * v.rate;
    const wat = t => (t.length > 2 && t[2] != null && t[3] != null && v.water != null) ? t[3] * v.uses / 1000 * v.water : 0;
    const cost = t => elec(t) + wat(t);
    const tot = t => t[0] + cost(t) * v.years;
    const refresh = compare(M, v, cost, tot);
    const saved = document.getElementById('saved');
    const fields = Object.keys(v).map(n => [n, document.getElementById('m-' + n)]).filter(([, e]) => e);
    fields.forEach(([n, e]) => {
      e.value = v[n];
      e.addEventListener('input', () => {
        const x = num(keys[n][0], e.value);
        if (!ok(n, x)) return;
        v[n] = x;
        put(ls, keys[n][0], x === M[n] ? null : String(x));
        apply();
      });
      e.addEventListener('change', () => { if (String(v[n]) !== e.value) e.value = v[n]; }); // 計算に使った値（整数）を欄に出す
    });
    if (saved) document.getElementById('reset').addEventListener('click', () => {
      Object.keys(v).forEach(n => { v[n] = M[n]; put(ls, keys[n][0], null); });
      fields.forEach(([n, e]) => { e.value = v[n]; });
      apply();
    });
    if (kEl) {
      kEl.value = alt ? 'a' : '';
      kEl.addEventListener('change', () => { alt = kEl.value === 'a'; put(ss, kk, alt ? 'a' : null); apply(); });
    }
    // 散布図の点を押すと、その機種の型番・本体・年間の費用・総額の差を図の下に出す（一覧は「ほかの機種と比べる」と同じ class/<区分>.json）
    let mapS = null, mapSel = null;
    const cmapEl = document.getElementById('cmap');
    if (cmapEl && refresh.load) cmapEl.addEventListener('click', e => {
      const pb = e.target.closest('button.mpc');
      if (pb) { refresh.show(pb.dataset.slug); return; }
      const svg = e.target.closest('svg');
      if (!svg || !mapS || !svg.getScreenCTM) return;
      const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
      const q = pt.matrixTransform(svg.getScreenCTM().inverse());
      refresh.load().then(() => {
        let b = null, bd = Infinity;
        (refresh.list() || []).forEach(o => {
          const c = cost(o.t);
          if (o.slug === M.me || !isFinite(c) || o.t[0] > mapS.x1 || c > mapS.y1) return;
          const dx = mapS.X(o.t[0]) - q.x, dy = mapS.Y(c) - q.y, dd = dx * dx + dy * dy;
          if (dd < bd) { bd = dd; b = o; }
        });
        mapSel = b && bd <= 400 ? b.slug : null; // 図の単位で20以内（スマホで約16px）
        mapPick();
      });
    });
    if (changed() || alt) apply(); else { vsChart(); costMap(); yRank(); storeBox(); }
    mcmp();
    oldSwap(true);
    oldFind();
    // 今の家電の型番から年間消費電力量を入れる（<ジャンル>/kata.json＝国の省エネデータの全掲載分。欄に触れたときだけ読む。型番は保存しない）。
    // 探し方は static/kata.js と同じ（全角・半角、区切りの違いを無視。型番と同じ→前が同じ→途中に含む の順）
    function oldFind() {
      const box = document.getElementById('mswap'), q = document.getElementById('old-q'), list = document.getElementById('old-list'),
        msg = document.getElementById('old-qm'), el = document.getElementById('old-k');
      if (!box || !q || !list || !msg || !el || !box.dataset.kata || !window.fetch) return;
      const MAX = 8, msg0 = msg.textContent;
      // 上の norm（型番の絞り込み）はこの時点ではまだ作られていないので、同じものをここで作る
      const nrm = s => s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, '');
      const mk = (tag, text, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
      let rows = null, loading = null;
      const load = () => loading || (loading = fetch(box.dataset.kata).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
        rows = d.m.map(x => {
          // x = [メーカーの番号, 型番, 年間消費電力量, 区分の番号（なければ -1）, 掲載年, まとめた色違いの末尾の記号（「-N -W」。なければ省略）]
          const sf = x[5] ? x[5].split(' ') : [];
          return { mk: d.mk[x[0]].normalize('NFKC'), model: x[1], name: x[1] + (sf.length ? '（' + sf.map(f => f.replace(/^-|[()]/g, '')).join('・') + '）' : ''),
            nb: nrm(x[1]), ns: sf.length ? sf.map(f => nrm(x[1] + f)) : [nrm(x[1])], kwh: x[2], c: x[3] < 0 ? '' : d.c[x[3]], y: x[4] };
        });
      }).catch(() => { loading = null; msg.textContent = '型番の一覧を読み込めませんでした。時間をおいてもう一度入れてください。'; }));
      const lab = r => (r.c ? r.c + '・' : '') + '年' + r.kwh.toLocaleString('ja-JP') + 'kWh' + (r.y ? '（' + r.y + '年掲載）' : '');
      const choose = r => {
        list.textContent = '';
        msg.textContent = '';
        msg.appendChild(mk('b', r.mk + ' ' + r.name));
        msg.appendChild(document.createTextNode('：' + lab(r) + 'で計算しています。'));
        el.value = r.kwh;
        el.dispatchEvent(new Event('input'));
      };
      const search = () => {
        const s = nrm(q.value);
        list.textContent = '';
        if (s.length < 3) { msg.textContent = msg0; return; }
        if (!rows) { msg.textContent = '読み込み中…'; load().then(() => { if (rows) search(); }); return; }
        const hit = [[], [], []];
        rows.forEach(r => {
          let best = 3;  // 0＝型番と同じ、1＝前が同じ、2＝途中に含む（色違いのどれかで）
          r.ns.forEach(n => { const i = n.indexOf(s); if (i >= 0) best = Math.min(best, n === s || r.nb === s ? 0 : i === 0 ? 1 : 2); });
          if (best < 3) hit[best].push(r);
        });
        const all = hit[0].concat(hit[1], hit[2]);
        if (!all.length) { msg.textContent = '見つかりませんでした。年間消費電力量の欄に、本体のラベルの値を入れてください。'; return; }
        if (all.length === 1 || hit[0].length === 1) { choose(all[0]); return; }
        msg.textContent = all.length > MAX ? all.length + '機種が当たりました（上から' + MAX + '機種）。続けて入れると絞れます。' : all.length + '機種が当たりました。選んでください。';
        all.slice(0, MAX).forEach(r => {
          const li = mk('li'), b = mk('button');
          b.type = 'button';
          b.appendChild(mk('b', r.mk + ' ' + r.name));
          b.appendChild(mk('span', lab(r), 'note'));
          b.addEventListener('click', () => { q.value = r.model; choose(r); });
          li.appendChild(b);
          list.appendChild(li);
        });
      };
      q.addEventListener('focus', load);
      q.addEventListener('input', search);
    }
    // 今使っている家電から買い替えたときの電気代の差（年間消費電力量、照明・電球は消費電力W×年の点灯時間）。値はジャンルごとに保存
    function oldSwap(init) {
      const box = document.getElementById('mswap'), el = document.getElementById('old-k'), out = document.getElementById('old-out'), me = M.m[M.me];
      if (!box || !el || !out || !me) return;
      const k = 'kc:old:' + M.g, h = +box.dataset.h || 0;
      if (init) {
        const x = parseFloat(get(ls, k));
        if (isFinite(x) && x > 0) el.value = x;
        el.addEventListener('input', () => {
          const y = parseFloat(el.value);
          put(ls, k, isFinite(y) && y > 0 ? String(y) : null);
          oldSwap();
        });
        box.hidden = false;
      }
      const x = parseFloat(el.value);
      if (!(isFinite(x) && x > 0 && x <= +el.max)) { out.innerHTML = ''; return; }
      const kwh = h ? x * h / 1000 : x, d = (kwh - me[1]) * v.rate; // 正＝この機種のほうが安い
      if (Math.abs(d) < 0.5) { out.innerHTML = '電気代は今とほぼ同じです。'; return; }
      if (d < 0) { out.innerHTML = '電気代は今より<b>年' + fmt(-d) + '円高く</b>なります（この機種は年' + fmt(me[1]) + 'kWh）。'; return; }
      const pb = me[0] / d;
      out.innerHTML = '電気代は<b>年' + fmt(d) + '円</b>（月' + fmt(d / 12) + '円）安くなり、' + v.years + '年で' + fmt(d * v.years) + '円の差です。'
        + (pb >= FAR ? '本体価格（' + fmt(me[0]) + '円）を電気代の差で取り戻すには' + FAR + '年以上かかります。'
          : '本体価格（' + fmt(me[0]) + '円）は<b>約' + pb.toFixed(1) + '年</b>で電気代の差で取り戻せる計算です。');
    }
    // 使う年数ごとの総額の順位（年数のボタンと同じ年数＋入力中の年数）。短く使うと上位か、長く使うと上位かを1行で。押すとその年数で計算し直す
    function yRank() {
      const box = document.getElementById('yrank'), me = M.m[M.me], yi = document.getElementById('m-years');
      if (!box || !me || !yi) return;
      const ys = [...new Set([...document.querySelectorAll('.ychips[data-for="m-years"] button[data-y]')].map(b => +b.dataset.y).concat([v.years]))].sort((a, b) => a - b);
      const live = M.cls.filter(t => isFinite(cost(t)));
      if (!isFinite(cost(me)) || live.length < 3 || ys.length < 2) { box.hidden = true; return; }
      const rk = y => { const x = me[0] + cost(me) * y; return 1 + live.filter(t => t[0] + cost(t) * y < x - 0.5).length; };
      if (!box.dataset.on) {
        box.dataset.on = '1';
        box.addEventListener('click', e => {
          const b = e.target.closest('button[data-y]');
          if (!b) return;
          yi.value = b.dataset.y;
          yi.dispatchEvent(new Event('input', { bubbles: true }));
          yi.dispatchEvent(new Event('change', { bubbles: true }));
        });
      }
      box.innerHTML = '<p class="yrh">使う年数ごとの総額の順位<small>（同じ' + box.dataset.cn + 'の' + live.length + '機種中' + (alt ? '・冷房だけ' : '') + '）</small></p><p class="yrt">'
        + ys.map(y => { const r = rk(y); return '<button type="button" data-y="' + y + '" aria-pressed="' + (y === v.years) + '"><span>' + y + '年</span><b' + (r <= 3 ? ' class="t3"' : '') + '>' + r + '<small>位</small></b></button>'; }).join('') + '</p>'
        + (() => { const r0 = rk(ys[0]), r1 = rk(ys[ys.length - 1]);
          return '<p class="yrn">' + (r0 < r1 ? '短く使うほど順位が上がります（本体の安さが効く機種）。' : r0 > r1 ? '長く使うほど順位が上がります（' + (document.getElementById('cmap')?.dataset.cw || M.cw || '電気代') + 'の少なさが効く機種）。' : ys.every(y => rk(y) === r0) ? '使う年数を変えても順位は同じです。' : '') + '</p>'; })();
      box.hidden = false;
    }
    // 店で見た本体価格（#m-store。保存しない）での総額と順位。空のときは、総額1位・3位以内・10位以内になる本体価格の上限を出す（今の最安値より安い必要があるものだけ）
    function storeBox() {
      const box = document.getElementById('mstore'), inp = document.getElementById('m-store'), out = document.getElementById('m-store-out'), me = M.m[M.me];
      if (!box || !inp || !out || !me) return;
      const c = cost(me);
      // 同じ区分のほかの機種の総額（M.cls にはこの機種も入っているので1つだけ除く）
      const all = M.cls.filter(t => isFinite(cost(t))), i = all.findIndex(t => t[0] === me[0] && t[1] === me[1] && t[2] === me[2] && t[4] === me[4]);
      const others = all.filter((t, j) => j !== i).map(tot).sort((a, b) => a - b);
      if (!isFinite(c) || others.length < 2) { box.hidden = true; return; }
      if (!box.dataset.on) { box.dataset.on = '1'; inp.addEventListener('input', storeBox); }
      const rank = p => 1 + others.filter(x => x < p + c * v.years - 0.5).length, n = others.length + 1;
      const p = parseInt(inp.value, 10), cn = box.dataset.cn, yr = v.years + '年' + (alt ? '・冷房だけ' : '');
      let h = '';
      if (p > 0) {
        const r = rank(p), r0 = rank(me[0]), d = p - me[0];
        h = '<p class="msr">' + fmt(p) + '円なら' + yr + 'の総額 <b>' + fmt(p + c * v.years) + '円</b>・同じ' + cn + 'の' + n + '機種中 <b class="r">' + r + '位</b>'
          + '<small>（' + (d === 0 ? '今の最安値と同じ' : '今の最安値より' + fmt(Math.abs(d)) + '円' + (d > 0 ? '高い' : '安い')) + (r !== r0 ? '。最安値なら' + r0 + '位' : '') + '）</small></p>';
      }
      // k位以内になる本体価格の上限：ほかの機種の k 番目に安い総額 − この機種の使う年数分の費用 より安い価格（static/mise.js と同じ）
      const lim = [1, 3, 10].filter(k => k < n).map(k => [k, Math.ceil(others[k - 1] - c * v.years) - 1]).filter(([, x]) => x > 0);
      const cur = p > 0 ? p : me[0], need = lim.filter(([, x]) => x < cur);
      if (need.length) h += '<p class="msl">' + (p > 0 ? '' : '<span class="m0">今の最安値で' + rank(me[0]) + '位</span>') + need.map(([k, x]) => '<span>本体 <b>' + fmt(x) + '円</b>以下で総額' + (k === 1 ? '1位' : k + '位以内') + '</span>').join('') + '</p>';
      else if (lim.length) h += '<p class="msl"><span>' + (p > 0 ? 'この価格' : '今の最安値') + 'で総額1位です</span></p>';
      if (box.dataset.href) h += '<p class="msm"><a href="' + box.dataset.href + '#' + encodeURIComponent(box.dataset.md) + (p > 0 ? '/' + p : '') + '">ほかの機種の店の価格も調べる ›</a></p>';
      out.innerHTML = h;
      box.hidden = false;
    }
    // 本体最安の機種との総額の線（使った年数ごとの 本体＋それまでの費用）。線が交わる年が、本体の差額を取り戻す年
    function vsChart() {
      const box = document.getElementById('vs-chart'), me = M.m[M.me], base = M.base && M.m[M.base];
      if (!box || !me || !base) return;
      const cm = cost(me), cb = cost(base), dp = me[0] - base[0], dc = cb - cm;
      if (!isFinite(cb)) { box.hidden = true; return; }
      const pb = dc > 0 && dp > 0 ? dp / dc : null;
      const X = Math.max(1, Math.min(FAR, Math.max(v.years, pb && pb < FAR ? Math.ceil(pb * 1.25) : 0)));
      const at = (t, y) => t[0] + cost(t) * y;
      const W = 400, H = 190, L = 6, R = 14, T = 10, B = 24;
      // 縦軸は0からでなく、本体価格の少し下から（線の差と交わる点を見やすく）
      const top = Math.max(at(me, X), at(base, X)) * 1.1 || 1, lo0 = Math.min(me[0], base[0]) * 0.8; // 上は線の端の金額の文字の分を空ける
      const st = (() => { const r = (top - lo0) / 3 || 1, p = Math.pow(10, Math.floor(Math.log10(r))); return [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= r); })();
      const lo = Math.max(0, lo0);
      const x = y => L + (W - L - R) * y / X, yy = p => T + (H - T - B) * (1 - (p - lo) / (top - lo));
      const ln = (t, c) => '<line x1="' + x(0).toFixed(1) + '" y1="' + yy(t[0]).toFixed(1) + '" x2="' + x(X).toFixed(1) + '" y2="' + yy(at(t, X)).toFixed(1) + '" class="line ' + c + '"/>';
      const tx = (px, py, s, c, a) => '<text x="' + px.toFixed(1) + '" y="' + py.toFixed(1) + '" class="lbl' + (c ? ' ' + c : '') + '"' + (a ? ' text-anchor="' + a + '"' : '') + '>' + s + '</text>';
      let s = '', gl = '';  // 縦軸の金額は線の後に描く（白い縁で線の上でも読めるように）
      for (let p = Math.ceil(lo / st) * st || st; p < top; p += st) { s += '<line x1="' + L + '" y1="' + yy(p).toFixed(1) + '" x2="' + (W - R) + '" y2="' + yy(p).toFixed(1) + '" class="grid"/>'; gl += tx(L, yy(p) - 4, fmt(p) + '円'); }
      if (v.years < X) s += '<line x1="' + x(v.years).toFixed(1) + '" y1="' + T + '" x2="' + x(v.years).toFixed(1) + '" y2="' + (H - B) + '" class="yl"/>';
      s += ln(base, 'b') + ln(me, 'm') + gl;
      // 使う年数（入力欄の値）の点と、そこまでの総額の金額：高いほうの線は点の上、安いほうは点の下に書く
      const yv = Math.min(v.years, X), vx = x(yv), vs = [[me, 'm'], [base, 'b']].map(([t, c]) => ({ c, p: at(t, yv), y: yy(at(t, yv)), k: (yy(t[0]) - yy(at(t, X))) / (x(X) - x(0)) }));
      vs.sort((a, b) => a.p - b.p || (a.c === 'm' ? -1 : 1)); // vs[0]＝安いほう（同じならこの機種を下）
      const occ = [], va = vx > W - R - 44 ? 'end' : vx < L + 44 ? 'start' : 'middle'; // 文字の幅は約8文字×0.6em
      vs.forEach((o, i) => {
        o.t = fmt(o.p) + '円'; o.w = o.t.length * 9 + 4;
        o.ty = i ? o.y - 9 : o.y + 16 + o.k * (va === 'middle' ? o.w / 2 : va === 'end' ? o.w : 0); // 下に書くときは、左へ下がる自分の線にかからない高さに
        const x0 = va === 'end' ? vx + 4 - o.w : va === 'start' ? vx - 4 : vx - o.w / 2;
        o.b = [x0, o.ty - 14, x0 + o.w, o.ty + 3];
        o.ok = o.ty - 14 >= 0 && o.ty <= H - B - 2; // 下の年数の文字と重なるなら書かない
      });
      const hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
      if (pb && pb <= X) {
        const px = x(pb), py = yy(at(me, pb));
        // 文字は線のない側に置く：線は右上がりなので、点の右下か左上。左端の縦軸の金額・下端の年数・使う年数の金額と重ならない方を選ぶ（文字の幅は約100）
        const lb = '約' + pb.toFixed(1) + '年で逆転';
        const lux = Math.max(L + 106, px - 10), top2 = Math.min(...vs.filter(o => o.ok).map(o => o.b[1])) - 4;
        const cand = [ // [文字の x, y, 揃え, 枠]：点の右下、左上、使う年数の金額より上の左上
          px + 10 + 100 <= W - R && py + 20 <= H - B + 6 ? [px + 10, py + 20, 'start'] : null,
          [lux, Math.max(T + 12, py - 12), 'end'],
          top2 - 3 >= 14 && top2 - 3 < py - 12 ? [lux, top2 - 3, 'end'] : null,
        ].filter(Boolean).map(c => c.concat([c[2] === 'start' ? [c[0], c[1] - 14, c[0] + 100, c[1] + 3] : [c[0] - 100, c[1] - 14, c[0], c[1] + 3]]));
        const pick = cand.find(c => !vs.some(o => o.ok && hit(c[3], o.b))) || cand[0];
        s += '<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="4.5" class="dot x"/>' + tx(pick[0], pick[1], lb, 'xl', pick[2]);
        occ.push(pick[3]);
      }
      vs.forEach(o => {
        s += '<circle cx="' + vx.toFixed(1) + '" cy="' + o.y.toFixed(1) + '" r="3.5" class="dot v ' + o.c + '"/>';
        if (o.ok && !occ.some(b => hit(b, o.b))) s += tx(va === 'end' ? vx + 4 : va === 'start' ? vx - 4 : vx, o.ty, o.t, 'v ' + o.c, va);
      });
      s += tx(L, H - 5, '0年') + (v.years < X ? tx(x(v.years), H - 5, v.years + '年', 'yl', 'middle') : '') + (v.years < X && x(X) - x(v.years) < 40 ? '' : tx(W - R, H - 5, X + '年', '', 'end')); // 使う年数の文字と重なるときは右端の年数を省く
      const cw = box.dataset.cw || M.cw || '電気代';
      box.innerHTML = '<p class="vsleg"><span><i class="m"></i>この機種</span><span><i class="b"></i>本体最安の' + box.dataset.bm + '</span></p>'
        + '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img" aria-label="使った年数ごとの総額（本体＋' + cw + '）。' + (pb && pb <= X ? '約' + pb.toFixed(1) + '年でこの機種のほうが安くなります' : X + '年までこの機種のほうが高いままです') + '">' + s + '</svg>'
        + '<p class="note">横は使った年数、縦はそれまでにかかったお金（本体＋' + cw + '）。' + (pb && pb <= X ? '線が交わる年より長く使うと、この機種のほうが安く済みます。' : X + '年までは線が交わらず、本体最安の機種のほうが安く済みます。') + '</p>';
      box.hidden = false;
    }
    // 同じ区分の機種の本体価格（横）と年間の費用（縦）の散らばり。点線＝この機種と総額が同じ線で、左下の機種はこの機種より総額が安い
    function costMap() {
      const box = document.getElementById('cmap'), me = M.m[M.me];
      if (!box || !me) return;
      const T0 = t => t[0] + t[1] * v.years; // [本体, 年間の費用]
      const pts = M.cls.map(t => [t[0], cost(t)]).filter(p => isFinite(p[1])), mp = [me[0], cost(me)];
      if (pts.length < MED_MIN || !isFinite(mp[1])) { box.hidden = true; return; }
      const myT = T0(mp), best = pts.reduce((a, p) => T0(p) < T0(a) ? p : a);
      const q = (a, f) => a.slice().sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * f))];
      // 軸の上限は9割の機種が入る値（飛び抜けて高い機種で点が片寄らないように。この機種と総額1位は必ず入れる）
      const px = pts.map(p => p[0]), py = pts.map(p => p[1]);
      let x1 = Math.max(q(px, 0.9), mp[0], best[0]), x0 = Math.min(...px), y1 = Math.max(q(py, 0.9), mp[1], best[1]), y0 = Math.min(...py);
      const xr = x1 - x0 || x1 || 1, yr = y1 - y0 || y1 || 1;
      x0 = Math.max(0, x0 - xr * 0.06); x1 += xr * 0.06; y0 = Math.max(0, y0 - yr * 0.1); y1 += yr * 0.12;
      const W = 400, H = 230, L = 62, R = 10, T = 8, B = 24; // 左は縦軸の金額の分を空ける（点や印の文字と重ならないように）
      const X = p => L + (W - L - R) * (p - x0) / (x1 - x0), Y = c => T + (H - T - B) * (1 - (c - y0) / (y1 - y0));
      const step = r => { const p = Math.pow(10, Math.floor(Math.log10(r || 1))); return [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= r); };
      const tx = (a, b, t, c, an) => '<text x="' + a.toFixed(1) + '" y="' + b.toFixed(1) + '" class="lbl' + (c ? ' ' + c : '') + '"' + (an ? ' text-anchor="' + an + '"' : '') + '>' + t + '</text>';
      const man = n => n >= 10000 ? (Math.round(n / 1000) / 10).toLocaleString('ja-JP') + '万円' : fmt(n) + '円';
      let s = '<defs><clipPath id="cmap-c"><rect x="' + L + '" y="' + T + '" width="' + (W - L - R) + '" height="' + (H - T - B) + '"/></clipPath></defs>', gl = '';
      const sy = step((y1 - y0) / 4), sx = step((x1 - x0) / 4);
      for (let c = Math.ceil(y0 / sy) * sy; c < y1; c += sy) { s += '<line x1="' + L + '" y1="' + Y(c).toFixed(1) + '" x2="' + (W - R) + '" y2="' + Y(c).toFixed(1) + '" class="grid"/>'; gl += tx(L - 4, Y(c) + 5, fmt(c) + '円', '', 'end'); }
      for (let p = Math.ceil(x0 / sx) * sx; p < x1; p += sx) {
        s += '<line x1="' + X(p).toFixed(1) + '" y1="' + T + '" x2="' + X(p).toFixed(1) + '" y2="' + (H - B) + '" class="grid"/>';
        if (X(p) > L + 18 && X(p) < W - R - 22) gl += tx(X(p), H - 5, man(p), '', 'middle');
      }
      // この機種と総額が同じ線（本体＋年間の費用×年数＝この機種の総額）
      s += '<line x1="' + X(x0).toFixed(1) + '" y1="' + Y((myT - x0) / v.years).toFixed(1) + '" x2="' + X(x1).toFixed(1) + '" y2="' + Y((myT - x1) / v.years).toFixed(1) + '" class="iso" clip-path="url(#cmap-c)"/>';
      let lo = 0, out = 0, dots = '';
      pts.forEach(p => {
        const cheap = T0(p) < myT - 0.5;
        if (cheap) lo++;
        if (p[0] > x1 || p[1] > y1) { out++; return; }
        dots += '<circle cx="' + X(p[0]).toFixed(1) + '" cy="' + Y(p[1]).toFixed(1) + '" r="3.5" class="pt' + (cheap ? ' lo' : '') + '"/>';
      });
      s += dots + gl;
      // 総額1位とこの機種の印。文字は点の右に、入らなければ左に。2つが近いときは上下に分ける
      const mk = [[mp, 'me', 'この機種']];
      if (best !== mp && (best[0] !== mp[0] || best[1] !== mp[1]) && T0(best) < myT - 0.5) mk.unshift([best, 'b1', '総額1位']);
      let prev = null;
      mk.forEach(([p, c, t]) => {
        const cx = X(p[0]), cy = Y(p[1]), w = t.length * 15 + 8, right = cx + 10 + w <= W - R;
        let ty = cy + 5;
        if (prev && Math.abs(prev - ty) < 18 && Math.abs(cx - X(mk[0][0][0])) < w + 20) ty = prev < ty ? Math.max(ty, prev + 18) : Math.min(ty, prev - 18);
        ty = Math.min(Math.max(ty, T + 14), H - B - 4);
        s += '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="' + (c === 'me' ? 6.5 : 5.5) + '" class="pt ' + c + '"/>' + tx(right ? cx + 10 : cx - 10, ty, t, c, right ? 'start' : 'end');
        prev = ty;
      });
      const cw = box.dataset.cw || M.cw || '電気代';
      mapS = { X, Y, x1, y1 };
      const kn = alt && kEl ? '（' + kEl.options[1].textContent + '）' : '';
      box.innerHTML = '<p class="vsleg">横＝本体価格、縦＝年間の' + cw + kn + (refresh.load ? '<span>点を押すと型番が出ます</span>' : '') + '</p>'
        + '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img" aria-label="同じ' + (box.dataset.cn || '区分') + 'の' + pts.length + '機種の本体価格と年間の' + cw + '。' + v.years + '年の総額がこの機種より安い機種は' + lo + '機種">' + s + '</svg>'
        + '<p class="note">点線は' + v.years + '年の総額がこの機種と同じ線。' + (lo ? '点線より左下の<b>' + lo + '機種</b>は、この機種より総額が安く済みます。' : '点線より左下（総額が安い側）に機種はなく、この機種が総額1位です。')
        + (out ? '本体か' + cw + 'が高い' + out + '機種は図の外です。' : '') + '</p><p class="mpick" aria-live="polite"></p>';
      box.hidden = false;
      mapPick();
    }
    // 散布図で選んだ機種：点に輪を付け、図の下に型番・本体・年間の費用・総額の差と「並べて比べる」
    function mapPick() {
      const box = document.getElementById('cmap'), cap = box && box.querySelector('.mpick'), svg = box && box.querySelector('svg');
      if (!cap || !mapS) return;
      const L = refresh.list && refresh.list(), o = mapSel && L && L.find(x => x.slug === mapSel), c = o ? cost(o.t) : NaN;
      if (!o || !isFinite(c)) { cap.innerHTML = ''; return; }
      if (o.t[0] <= mapS.x1 && c <= mapS.y1) svg.insertAdjacentHTML('beforeend', '<circle cx="' + mapS.X(o.t[0]).toFixed(1) + '" cy="' + mapS.Y(c).toFixed(1) + '" r="8.5" class="sel"/>');
      const d = tot(M.m[M.me]) - tot(o.t), esc = t => String(t).replace(/[&<>"]/g, ch => '&#' + ch.charCodeAt(0) + ';');
      cap.innerHTML = '<a href="' + esc(o.slug) + '.html">' + esc(o.name) + '</a> 本体 ' + fmt(o.t[0]) + '円・年' + fmt(c) + '円、' + v.years + '年総額 <b>' + fmt(tot(o.t)) + '円</b>'
        + '<span class="muted">（この機種より' + (Math.abs(d) < 0.5 ? '同じ' : fmt(Math.abs(d)) + '円' + (d > 0 ? '安い' : '高い')) + '）</span>'
        + '<button type="button" class="mpc" data-slug="' + esc(o.slug) + '">並べて比べる ↓</button>';
    }
    // 比べるリスト：ランキングの「比べる」と同じ localStorage の kc:cmp:<ジャンル> に、この機種を入れる・外す。並べるのは区分ページの画面の下の欄（#cmp で開く）
    function mcmp() {
      const box = document.getElementById('mcmp'), t = M.m[M.me];
      if (!box || !t) return;
      const k = 'kc:cmp:' + M.g, N = 3, b = box.querySelector('button'), n = box.querySelector('.mc-n'), go = box.querySelector('a');
      const load = () => { try { return (JSON.parse(get(ls, k)) || []).filter(x => x && x.s && x.d).slice(0, N); } catch (e) { return []; } };
      const draw = msg => {
        const ps = load(), on = ps.some(x => x.s === M.me);
        b.setAttribute('aria-pressed', String(on));
        b.textContent = on ? '✓ 比べるリストに入っています' : '＋ 比べるリストに入れる';
        n.textContent = msg || (ps.length ? ps.length + '/' + N + '機種' : 'ランキングで' + N + '機種まで並べて比べられます');
        go.hidden = !ps.length;
        go.textContent = ps.length > 1 ? '並べて比べる ›' : 'ランキングでもう1機種選ぶ ›';
      };
      b.addEventListener('click', () => {
        const ps = load(), i = ps.findIndex(x => x.s === M.me);
        if (i >= 0) ps.splice(i, 1);
        else if (ps.length >= N) { draw(N + '機種まで。並べる欄で外してから入れてください'); return; }
        else ps.push(ent());
        put(ls, k, ps.length ? JSON.stringify(ps) : null);
        draw();
      });
      const ent = () => {
        const y = document.querySelector('.ctas a.buy:not(.amz)');
        return { s: M.me, c: M.c, mk: box.dataset.mk, md: box.dataset.md, h: location.href.split('#')[0], z: box.dataset.z, y: y ? y.href : '',
          d: { price: t[0], kwh: t[1], kpu: t[2], wpu: t[3], k2: t[4] } };
      };
      // 「最近見た機種」（seen.js が先に記録した kc:seen のこの機種）にも同じ値を残し、見た機種をまとめて並べられるようにする（seen.js の seenCmp）
      try {
        const sv = JSON.parse(get(ls, 'kc:seen') || '[]'), me = Array.isArray(sv) && sv.find(x => x && x.g === M.g && x.s === M.me);
        if (me) { me.x = ent(); put(ls, 'kc:seen', JSON.stringify(sv)); }
      } catch (e) { /* 履歴が壊れていても計算は続ける */ }
      box.hidden = false;
      draw();
    }
    function apply() {
      if (saved) saved.hidden = !changed();
      refresh();
      const all = M.cls.map(tot).filter(isFinite);
      const rank = x => 1 + all.filter(y => y < x - 0.5).length;
      const me = M.m[M.me], myTot = tot(me), myRank = rank(myTot);
      const set = (sel, txt) => document.querySelectorAll(sel).forEach(e => e.textContent = txt);
      set('.yrs', v.years);
      set('#t-run', fmt(cost(me) * v.years));
      set('#t-sum', fmt(myTot)); set('.n-tot', fmt(myTot));
      const kb = document.querySelector('.kbar');
      if (kb && myTot > 0) { const p = me[0] / myTot * 100; kb.children[0].style.width = p + '%'; kb.children[1].style.width = (100 - p) + '%'; }
      set('.n-rate', v.rate); set('.n-uses', v.uses); set('.n-water', v.water);
      set('.n-ac', fmt(cost(me))); set('.n-mo', fmt(cost(me) / 12)); set('.n-el', fmt(elec(me))); set('.n-wc', fmt(wat(me)));
      document.querySelectorAll('.n-ex').forEach(e => e.textContent = fmt(e.dataset.k * v.rate)); // 冷房だけ・節電機能を使った場合など
      if (M.dry) set('.n-dry', fmt(M.dry * v.uses * v.rate)); // 毎回、乾燥まで使った場合の電気代（洗濯機）
      perLine(v); // 冷房1時間・1回・1日など（.n-per）
      medLine(M, cost, me);
      if (kEl) { // 「冷房だけ」：計算式の電力量・電気代の少なさの順位を書き換え、「冷房だけに使うと」の行は隠す
        const kn = document.getElementById('m-kmode-on'), kl = document.querySelector('.n-kl'), kw = document.querySelector('.n-kwh'), ek = document.querySelector('#my-ek b');
        if (kn) kn.hidden = !alt;
        const kr = document.querySelector('.k.run .kl'); // 上の3つの数字の「年間電気代」にも冷房だけと書く
        if (kr) { kr.dataset.o = kr.dataset.o || kr.textContent; kr.textContent = kr.dataset.o + (alt ? '（' + kEl.options[1].textContent + '）' : ''); }
        if (kl) { kl.dataset.o = kl.dataset.o || kl.textContent; kl.textContent = alt ? kEl.dataset.l : kl.dataset.o; }
        if (kw) { kw.dataset.o = kw.dataset.o || kw.textContent; kw.textContent = alt ? fmt(me[4]) : kw.dataset.o; }
        if (ek) { ek.dataset.o = ek.dataset.o || ek.textContent; ek.textContent = alt ? 1 + M.cls.filter(t => t[4] != null && t[4] < me[4]).length : ek.dataset.o; }
        document.querySelectorAll('[data-x="' + M.ka + '"]').forEach(e => { e.hidden = alt; });
        // 「本体も電気代も安い機種」は期間消費電力量で選んでいるので、冷房だけのときは出さない
        ['dom', 'my-dm'].forEach(id => { const e = document.getElementById(id); if (e) e.hidden = alt; });
        document.querySelectorAll('.mtoc a[href="#dom"]').forEach(e => { e.hidden = alt; });
      }
      const rk = document.getElementById('my-rk');
      if (rk) { rk.dataset.r = myRank; rk.querySelector('b').textContent = myRank; }
      const m1 = document.getElementById('m1st'); // 最初の画面の「総額1位の○○なら○円安い」：その機種がいまも1位で、この機種より安いときだけ
      if (m1) {
        const b1 = M.m[m1.dataset.s], bt = b1 ? tot(b1) : NaN;
        m1.hidden = !(isFinite(bt) && bt <= Math.min(...all) + 0.5 && bt < myTot - 0.5);
        if (!m1.hidden) m1.querySelector('.d1').textContent = fmt(myTot - bt);
      }
      set('.me-rk', myRank);
      const dup = document.getElementById('my-dup');
      if (dup) dup.hidden = myRank > DUP_N;
      const dn = document.getElementById('my-dupnote');
      if (dn) dn.hidden = myRank > DUP_N;
      const vs = document.getElementById('vs-t'), base = M.base && M.m[M.base];
      if (vs && base && !isFinite(cost(base))) vs.textContent = (M.cw || '電気代') + 'は、本体最安の機種に冷房だけの値がなく比べられません。';
      else if (vs && base) {
        const dc = cost(base) - cost(me), dp = me[0] - base[0];
        vs.innerHTML = (M.cw || '電気代') + 'は' + (Math.abs(dc) < 0.5 ? '同じ' : '年' + fmt(Math.abs(dc)) + '円' + (dc > 0 ? '安い' : '高い')) + 'です。'
          + (dc > 0 && dp / dc >= FAR ? '本体の差額を' + (M.cw || '電気代') + 'の差で取り戻すには、' + FAR + '年以上かかる計算です。'
          : dc > 0 && dp > 0 ? '本体の差額は<b>約' + (dp / dc).toFixed(1) + '年</b>で' + (M.cw || '電気代') + 'の差で取り戻せる計算です。' : Math.abs(dc) < 0.5 ? '総額は使う年数にかかわらず本体の差の分だけ高いままです。' : dc < 0 ? (M.cw || '電気代') + 'も高いので、長く使うほど総額の差は広がります。' : '');
      }
      vsChart();
      costMap();
      yRank();
      storeBox();
      oldSwap();
      // 区分が違う機種（table.sib）：総額と年間の費用を計算し直す。順位はほかの区分の中の順位で、ここでは計算できないので、初期値でないときは隠す
      document.querySelectorAll('table.sib tr[data-t]').forEach(r => {
        const t = JSON.parse(r.dataset.t), b = r.querySelector('.no span[data-r]');
        r.hidden = !isFinite(tot(t));
        if (r.hidden) return;
        r.querySelector('.tot').innerHTML = '<b>' + fmt(tot(t)) + '円</b>';
        r.querySelector('.df').textContent = fmt(cost(t)) + '円';
        if (b) b.hidden = changed() || alt;
      });
      // 総額が近い機種・同じ条件で総額が安い機種（table.same。順位が飛ぶのは当たり前なので「⋮」は付けない。条件の中の順位は隠す）
      document.querySelectorAll('.same-rk').forEach(e => { e.hidden = changed() || alt; });
      document.querySelectorAll('table.near:not(.sib) tbody').forEach(tb => {
        const sm = tb.parentNode.classList.contains('same');
        // 先頭に足した総額1位（data-top）は、保存した年数・単価でこの機種より安くなければ出さない
        tb.querySelectorAll('tr[data-slug]:not([data-top])').forEach(r => { r.hidden = !isFinite(tot(M.m[r.dataset.slug])); });
        tb.querySelectorAll('tr[data-top]').forEach(r => { r.hidden = !(tot(M.m[r.dataset.slug]) < myTot); });
        const rows = [...tb.querySelectorAll('tr[data-slug]:not([hidden])')].map(r => ({ r, t: tot(M.m[r.dataset.slug]) })).sort((a, b) => a.t - b.t);
        rows.forEach(({ r, t }) => {
          const no = r.querySelector('.no span');
          no.dataset.r = no.textContent = rank(t);
          r.querySelector('.tot').innerHTML = '<b>' + fmt(t) + '円</b>';
          if (r.dataset.slug !== M.me) {
            const d = (t >= myTot ? '+' + fmt(t - myTot) : '−' + fmt(myTot - t)) + '円', dt = r.querySelector('.df .dt');
            if (dt) dt.textContent = d; else r.querySelector('.df').textContent = d;
            // 差の内訳（本体の差＋使う年数分の電気代などの差。model.html の dsplit）
            const ds = r.querySelectorAll('.df .dsp i');
            if (ds.length === 2) {
              const sg = n => (rnd(n) === 0 ? '±0' : n > 0 ? '+' + fmt(n) : '−' + fmt(-n)) + '円', dp = M.m[r.dataset.slug][0] - me[0];
              ds[0].textContent = sg(dp); ds[1].textContent = sg(t - myTot - dp);
            }
          }
          tb.append(r);
        });
        // 順位が飛ぶところ（総額1位と、この機種の近く）に「⋮」の行
        tb.querySelectorAll('tr.gap').forEach(g => g.remove());
        if (!sm) rows.forEach(({ r }, i) => {
          if (i && +r.querySelector('.no span').dataset.r - rows[i - 1].r.querySelector('.no span').dataset.r > 1) {
            const g = document.createElement('tr');
            g.className = 'gap'; g.setAttribute('aria-hidden', 'true');
            g.innerHTML = '<td colspan="6">⋮</td>';
            r.before(g);
          }
        });
      });
    }
  }

  // 機種ページ：同じ区分のほかの機種と並べる（区分の機種一覧 class/<区分>.json は、欄が見えそうになったら読み込む）
  // 返す関数は、年数・単価が変わったときに順位・総額1位のボタン・表を計算し直す
  function compare(M, v, cost, tot) {
    const box = document.getElementById('cmp');
    if (!box || !window.fetch) return () => {};
    const sel = document.getElementById('cmp-sel'), out = document.getElementById('cmp-out');
    const qs = [...box.querySelectorAll('button[data-q]')];
    const cw = (M.cw || '電気代') + (M.water != null ? '＋水道代' : '');
    const me = M.m[M.me];
    const esc = t => String(t).replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';');
    let list = null, loading = null, sp = [];
    box.hidden = false;
    function load() {
      if (!loading) loading = fetch(box.dataset.src).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(j => {
        // x = [slug, メーカーの番号, 型番, 本体価格, 年間kWh, (1回のkWh, 1回のL)]
        // sp = 仕様の見出しと単位、sv = 機種ごとの仕様の値（m と同じ順）
        sp = j.sp || [];
        list = j.m.map((x, i) => ({ slug: x[0], name: j.mk[x[1]] + ' ' + x[2], t: x.slice(3), s: (j.sv || [])[i] || [] }));
        order();
      }).catch(() => { loading = null; box.hidden = true; });
      return loading;
    }
    function order() { // 総額の安い順に並べ、選択欄の順位と「総額1位」「本体最安」のボタンを付け直す
      list.forEach(o => o.tot = tot(o.t));
      const ok = list.filter(o => isFinite(o.tot)).sort((a, b) => a.tot - b.tot); // 「冷房だけ」で冷房の値のない機種は外す
      const cur = sel.value;
      while (sel.options.length > 1) sel.remove(1);
      ok.forEach((o, i) => { if (o.slug !== M.me) sel.add(new Option((i + 1) + '位 ' + o.name, o.slug)); });
      sel.value = cur;
      // 本体最安・年間の費用が最少の機種は、同じ値が並べば総額の安いほう（ok は総額の安い順なので先のもの）
      const best = ok[0], body = ok.reduce((a, b) => b.t[0] < a.t[0] ? b : a);
      const run = ok.reduce((a, b) => cost(b.t) < cost(a.t) - 0.5 ? b : a);
      const pick = { best, body, run };
      qs.forEach(b => {
        const q = b.dataset.q, o = pick[q];
        // この機種自身・総額1位と同じなら出さない。年間の費用が最少の機種は、本体最安と同じでも出さない
        b.hidden = !o || o.slug === M.me || (q !== 'best' && o === best) || (q === 'run' && o === body);
        if (o) b.dataset.slug = o.slug;
      });
    }
    function show(slug) {
      const o = list && list.find(x => x.slug === slug);
      qs.forEach(b => b.classList.toggle('on', !!o && b.dataset.slug === slug)); // いま比べている機種のボタンに色
      if (!o) { out.innerHTML = ''; return; }
      sel.value = slug;
      const dp = me[0] - o.t[0], dc = cost(o.t) - cost(me), dt = tot(me) - tot(o.t);
      const y = n => '年' + fmt(Math.abs(n)) + '円';
      let line;
      if (Math.abs(dp) < 1 && Math.abs(dc) < 0.5) line = '本体価格も' + cw + 'も同じです。';
      else if (dp > 0 && dc > 0) line = '本体が' + fmt(dp) + '円高いが、' + cw + 'が' + y(dc) + '安く、' + flip(dp / dc);
      else if (dp < 0 && dc < 0) line = '本体が' + fmt(-dp) + '円安いが、' + cw + 'が' + y(dc) + '高く、' + flip(dp / dc);
      else if (dp >= 0 && dc <= 0) line = '本体も' + cw + 'も高いか同じで、逆転しません。';
      else line = '本体も' + cw + 'も安いか同じで、逆転しません。';
      const row = (h, a, b) => '<tr><th>' + h + '</th><td>' + a + '</td><td>' + b + '</td></tr>';
      // 仕様：どちらにも値がない項目は出さない。同じ値の行は薄くして、違うところを目立たせる
      const ms = (list.find(x => x.slug === M.me) || { s: [] }).s;
      const val = (x, i) => x ? esc(x + sp[i][1]) : '—';
      const specs = sp.map((p, i) => (ms[i] || o.s[i])
        ? '<tr class="sp' + (ms[i] === o.s[i] ? ' eq' : '') + '"><th>' + esc(p[0]) + '</th><td>' + val(ms[i], i) + '</td><td>' + val(o.s[i], i) + '</td></tr>' : '').join('');
      out.innerHTML = '<p class="cmpl">この機種は' + line + '<span class="muted">（' + v.years + '年総額は' + (Math.abs(dt) < 0.5 ? '同じ' : fmt(Math.abs(dt)) + '円' + (dt < 0 ? '安い' : '高い')) + '）</span></p>'
        + '<table class="spec cmpt"><tr><th></th><th>この機種</th><th><a href="' + esc(o.slug) + '.html">' + esc(o.name) + '</a></th></tr>'
        + row('本体価格', fmt(me[0]) + '円', fmt(o.t[0]) + '円')
        + row('年間' + cw, fmt(cost(me)) + '円', fmt(cost(o.t)) + '円')
        + row('<span class="yrs">' + v.years + '</span>年総額', '<b>' + fmt(tot(me)) + '円</b>', '<b>' + fmt(tot(o.t)) + '円</b>')
        + specs + '</table>';
    }
    sel.addEventListener('change', () => show(sel.value));
    qs.forEach(b => b.addEventListener('click', () => load().then(() => show(b.dataset.slug))));
    ['pointerdown', 'focusin'].forEach(e => box.addEventListener(e, load, { once: true }));
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); load(); } }, { rootMargin: '400px' });
      io.observe(box);
    } else load();
    const re = () => { if (list) { order(); if (sel.value) show(sel.value); else out.innerHTML = ''; } };
    // 散布図（#cmap）の点を押したときに使う：一覧の読み込み・一覧・この欄で並べる
    re.load = load; re.list = () => list;
    re.show = slug => load().then(() => { show(slug); box.scrollIntoView({ block: 'start', behavior: 'smooth' }); });
    return re;
  }
})();

// ジャンルのトップの区分の目次（nav.toc.stk）：画面の上に貼り付く（CSS の sticky）。いま見ている区分の項目に色を付け、
// スマホでは横にスクロールしてその項目を見せる。ページ内リンクで飛んだ見出しが目次に隠れないよう、目次の高さを --toch に入れる
(function () {
  const toc = document.querySelector('nav.toc.stk');
  if (!toc || toc.dataset.tocOn) return; // rerank.js にも同じ処理（メーカー別などのページ）。両方読み込んでも1回だけ
  toc.dataset.tocOn = '1';
  const links = [...toc.querySelectorAll('a[href^="#"]')];
  const secs = links.map(a => document.getElementById(a.getAttribute('href').slice(1)));
  let cur = null, busy = false;
  function update() {
    busy = false;
    const h = toc.offsetHeight;
    document.documentElement.style.setProperty('--toch', h + 'px');
    toc.classList.toggle('stuck', toc.getBoundingClientRect().top <= 0.5 && window.scrollY > 0);
    let on = null;
    secs.forEach((s, i) => { if (s && !s.hidden && s.getBoundingClientRect().top <= h + 40) on = links[i]; });
    if (on === cur) return;
    if (cur) { cur.classList.remove('on'); cur.removeAttribute('aria-current'); }
    cur = on;
    if (!on) return;
    on.classList.add('on'); on.setAttribute('aria-current', 'true');
    if (toc.scrollWidth > toc.clientWidth) { // 横スクロールの目次：項目が見えていなければ、左に少し余白を残して見せる
      const l = on.getBoundingClientRect().left - toc.getBoundingClientRect().left + toc.scrollLeft, r = l + on.offsetWidth;
      if (l < toc.scrollLeft + 12 || r > toc.scrollLeft + toc.clientWidth - 12) toc.scrollTo({ left: Math.max(0, l - 24), behavior: 'smooth' });
    }
  }
  const req = () => { if (!busy) { busy = true; requestAnimationFrame(update); } };
  window.addEventListener('scroll', req, { passive: true });
  window.addEventListener('resize', req);
  update();
})();
// 明細から単価を出す（details.rbill。請求額÷使用量）。「この単価で計算」で単価の欄に入れ、input を送ってほかの計算と同じ流れで計算し直す（値の保存もそちら）
(function () {
  document.querySelectorAll('details.rbill').forEach(d => {
    const t = document.getElementById(d.dataset.for);
    if (!t) { d.hidden = true; return; }
    const [yen, qty] = d.querySelectorAll('input'), out = d.querySelector('output'), btn = d.querySelector('button');
    let r = NaN;
    const calc = () => {
      r = Math.round(parseFloat(yen.value) / parseFloat(qty.value) * 10) / 10;
      const ok = isFinite(r) && r >= +t.min && r <= +t.max;
      out.textContent = ok ? r.toLocaleString('ja-JP') : '－';
      btn.disabled = !ok;
    };
    yen.addEventListener('input', calc);
    qty.addEventListener('input', calc);
    btn.addEventListener('click', () => {
      t.value = r;
      t.dispatchEvent(new Event('input', { bubbles: true }));
      t.dispatchEvent(new Event('change', { bubbles: true }));
      d.open = false;
      t.focus({ preventScroll: true });
    });
  });
})();
// 使う年数のボタン（.ychips）。押すと年数の欄に入れて input・change を送り、ほかの計算と同じ流れで計算し直す（値の保存もそちら）。
// 欄の値と同じボタンに印を付ける（手で打ったとき・「初期値に戻す」のときも合わせる）
(function () {
  document.querySelectorAll('.ychips').forEach(box => {
    const t = document.getElementById(box.dataset.for);
    if (!t) return;
    const bs = [...box.querySelectorAll('button[data-y]')];
    const sync = () => { const y = String(parseInt(t.value, 10)); bs.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.y === y))); };
    bs.forEach(b => b.addEventListener('click', () => {
      t.value = b.dataset.y;
      t.dispatchEvent(new Event('input', { bubbles: true }));
      t.dispatchEvent(new Event('change', { bubbles: true }));
      sync();
    }));
    t.addEventListener('input', sync);
    t.addEventListener('change', sync);
    document.getElementById('reset')?.addEventListener('click', () => setTimeout(sync));
    box.hidden = false;
    sync();
    setTimeout(sync); // 保存した値を欄に入れる処理より後にもう1回
  });
})();
// 機種ページの「総額が近い・同じ条件で安い・本体も電気代も安い・型番が近い・大きさが違う機種」の表（main > section.mtp）を
// タブにまとめて1つずつ見せる（スマホで表が5つ続いてページが長くなりすぎないように）。表の hidden は計算の側（冷房だけで隠すなど）が
// 使うので、タブで隠すのは class の toff。タブの並びは開いている表のカードの先頭へ移す。目次・順位の札などのページ内リンク（#dom など）と
// URL の # でもそのタブを開く。#near の下のリンク（.mlinks）も開いている表のカードの末尾へ移す
(function () {
  const ps = [...document.querySelectorAll('main > section.mtp[data-tl]')];
  if (ps.length < 2) return;
  const hd = document.createElement('div');
  hd.className = 'mthd';
  hd.innerHTML = '<h2>近い機種・安い機種</h2><div class="mtbar" role="tablist" aria-label="比べる機種の表"></div>';
  const bar = hd.lastChild;
  const ml = document.querySelector('#near > .mlinks'); // ランキング・選び方などへのリンク。どのタブでも表の下に出す
  let cur = null;
  const bs = ps.map(p => {
    const b = document.createElement('button');
    b.type = 'button';
    b.id = 'tb-' + p.id;
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-controls', p.id);
    b.textContent = p.dataset.tl;
    p.setAttribute('role', 'tabpanel');
    p.setAttribute('aria-labelledby', b.id);
    p.classList.add('mtpon');
    b.addEventListener('click', () => show(p));
    bar.append(b);
    return b;
  });
  function show(p) {
    cur = p;
    ps.forEach((x, i) => {
      const on = x === p;
      x.classList.toggle('toff', !on);
      bs[i].setAttribute('aria-selected', String(on));
      bs[i].tabIndex = on ? 0 : -1;
    });
    p.prepend(hd);
    if (ml) p.append(ml);
    const b = bs[ps.indexOf(p)];
    if (bar.scrollWidth > bar.clientWidth) bar.scrollLeft = b.offsetLeft - bar.offsetLeft - (bar.clientWidth - b.offsetWidth) / 2;
  }
  function sync() {
    ps.forEach((x, i) => { bs[i].hidden = x.hidden; });
    if (!cur || cur.hidden) show(ps.find(x => !x.hidden) || ps[0]);
  }
  // 左右の矢印キーでタブを移る
  bar.addEventListener('keydown', e => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const vis = ps.filter(x => !x.hidden), i = vis.indexOf(cur);
    const n = vis[(i + (e.key === 'ArrowRight' ? 1 : vis.length - 1)) % vis.length];
    if (n) { show(n); bs[ps.indexOf(n)].focus(); e.preventDefault(); }
  });
  const open = id => { const p = ps.find(x => x.id === id); if (p && !p.hidden) { show(p); return p; } return null; };
  // ページ内リンクは、既定の移動の前にタブを開いてから、そのカードの先頭へ
  document.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('a[href^="#"]');
    const p = a && open(a.getAttribute('href').slice(1));
    if (!p) return;
    e.preventDefault();
    history.replaceState(null, '', a.getAttribute('href'));
    p.scrollIntoView({ block: 'start' });
  });
  window.addEventListener('hashchange', () => open(location.hash.slice(1)));
  const mo = new MutationObserver(sync);
  ps.forEach(p => mo.observe(p, { attributes: true, attributeFilter: ['hidden'] }));
  const h0 = ps.find(x => '#' + x.id === location.hash && !x.hidden);
  show(h0 || ps.find(x => !x.hidden) || ps[0]);
  sync();
  if (h0) setTimeout(() => h0.scrollIntoView({ block: 'start' }));
})();
// 機種ページの「○年トータルコスト」のグラフ2つ（本体最安との線 #gp-vs・同じ区分の中での位置 #gp-map）。幅759px以下はタブで1つずつ、
// 広い画面は2列に並べる（どちらも CSS の #total .gpair.two）。散布図は機種が少ないなどで描かない（#cmap の hidden）ことがあり、
// そのときは見出しだけ残らないよう #gp-map を隠し、タブも出さない。タブで隠すのは class の toff
(function () {
  const w = document.getElementById('gpair'), ps = w ? [...w.querySelectorAll(':scope > .gp[data-tl]')] : [];
  const cm = document.getElementById('cmap'), pm = document.getElementById('gp-map');
  if (pm && cm) {
    const hm = () => { pm.hidden = cm.hidden; };
    new MutationObserver(hm).observe(cm, { attributes: true, attributeFilter: ['hidden'] });
    hm();
  }
  if (ps.length < 2 || !cm) return;
  const hd = document.createElement('div');
  hd.className = 'gthd';
  hd.innerHTML = '<div class="mtbar" role="tablist" aria-label="グラフ"></div>';
  const bar = hd.firstChild;
  let cur = ps[0];
  const bs = ps.map(p => {
    const b = document.createElement('button');
    b.type = 'button';
    b.id = 'tb-' + p.id;
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-controls', p.id);
    b.textContent = p.dataset.tl;
    b.addEventListener('click', () => show(p));
    bar.append(b);
    return b;
  });
  w.prepend(hd);
  function show(p) {
    cur = p;
    ps.forEach((x, i) => {
      const on = x === p;
      x.classList.toggle('toff', !on);
      bs[i].setAttribute('aria-selected', String(on));
      bs[i].tabIndex = on ? 0 : -1;
    });
  }
  function sync() {
    const two = !cm.hidden;
    w.classList.toggle('two', two);
    ps.forEach(p => {
      if (two) { p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', 'tb-' + p.id); }
      else { p.removeAttribute('role'); p.removeAttribute('aria-labelledby'); p.classList.remove('toff'); }
    });
    if (two) show(cur);
  }
  bar.addEventListener('keydown', e => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const n = ps[(ps.indexOf(cur) + 1) % ps.length];
    show(n); bs[ps.indexOf(n)].focus(); e.preventDefault();
  });
  new MutationObserver(sync).observe(cm, { attributes: true, attributeFilter: ['hidden'] });
  sync();
})();
