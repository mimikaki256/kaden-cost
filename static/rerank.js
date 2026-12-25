// メーカー別・シリーズ別・仕様で選ぶ・型番のシリーズ・メーカー×区分・幅で選ぶページの「計算の条件」の欄（templates/_rerank.html の #rrk）。
// 入れた単価・年数（回数のジャンルは回数・水道料金も）と、ほかのページで保存した値で、表の年間の費用・総額・内訳の棒と、
// 同じ区分の全機種の中での総額の順位を計算し直す。区分の全機種の値は class/<区分>.json（機種ページの「ほかの機種と比べる」と同じ）を、
// 値が初期値と違うときだけ読む。保存のキーは recalc.js と同じ（電気・ガス・水道の単価はサイト共通、年数・回数はジャンルごと。初期値なら消す）
(function () {
  const f = document.getElementById('rrk');
  if (!f || !window.fetch) return;
  const DUP_N = 5; // build_site.py・recalc.js の DUP_N と同じ値
  const rnd = n => { const q = Math.floor(n), d = n - q; return d > 0.5 || (d === 0.5 && q % 2) ? q + 1 : q; };
  const fmt = n => rnd(n).toLocaleString('ja-JP');
  const ls = (() => { try { const s = localStorage, k = 'kc:t'; s.setItem(k, '1'); s.removeItem(k); return s; } catch (e) { return null; } })();
  const get = k => { try { return ls ? ls.getItem(k) : null; } catch (e) { return null; } };
  const put = (k, v) => { try { if (ls) v == null ? ls.removeItem(k) : ls.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } };
  const g = f.dataset.g, root = f.dataset.groot;
  const el = id => document.getElementById(id);
  const ins = [[el('rr-rate'), f.dataset.rk || 'kc:rate'], [el('rr-years'), 'kc:years:' + g], [el('rr-uses'), 'kc:uses:' + g], [el('rr-water'), 'kc:water']].filter(([e]) => e);
  const num = (k, x) => (x == null || x === '') ? NaN : /^kc:(years|uses):/.test(k) ? parseInt(x, 10) : parseFloat(x);
  // 「冷房だけ」（エアコン。ランキング・機種ページと同じ sessionStorage の kc:kmode:<ジャンル>）。冷房の値（class/<区分>.json の8番目）のない機種は表から外す
  const ss = (() => { try { const s = sessionStorage, k = 'kc:t'; s.setItem(k, '1'); s.removeItem(k); return s; } catch (e) { return null; } })();
  const kEl = el('rr-kmode'), kk = 'kc:kmode:' + g, kon = el('rr-kon');
  const kAlt = () => !!kEl && kEl.value === 'a';
  const valid = (e, v) => isFinite(v) && v >= +e.min && v <= +e.max;
  const tables = [...document.querySelectorAll('table.rank[data-cs]')];
  const note = document.querySelector('.rrd'), reset = el('rr-reset'), msg = el('rr-msg');
  // 区分の一覧：{ slug: [本体, 電力量, 1回の電力量, 1回の水量] }。区分ごとに1回だけ読む
  const cache = {};
  const load = c => cache[c] || (cache[c] = fetch(root + 'class/' + encodeURIComponent(c) + '.json')
    .then(r => r.ok ? r.json() : { m: [] }).then(j => (j.m || []).map(m => [m[0], m[3], m[4], m[5], m[6], m[7]])).catch(() => []));
  // 初期値の表（HTML のまま）に戻すため、行の並びと書き換える所を最初に覚えておく
  const orig = tables.map(t => ({ t, rows: [...t.querySelectorAll('tr[data-slug]')].map(r => ({ r, br: r.nextElementSibling, html: r.innerHTML, bhtml: r.nextElementSibling.innerHTML, both: r.classList.contains('both') })) }));
  const isDef = () => !kAlt() && ins.every(([e, k]) => { const x = num(k, e.value); return !valid(e, x) || x === num(k, e.defaultValue); });
  function vals() {
    const v = {};
    ins.forEach(([e, k]) => { const x = num(k, e.value); v[e.id.slice(3)] = valid(e, x) ? x : num(k, e.defaultValue); });
    return v;
  }
  let seq = 0, dirty = false, cmpRedraw = null; // cmpRedraw：比べるボタン（初期値の表に戻すと行の中身ごと戻るので付け直す）
  function apply() {
    const def = isDef(), my = ++seq;
    if (reset) reset.hidden = def;
    if (kon) kon.hidden = !kAlt();
    if (note) note.hidden = true; // 条件はこの欄に出ているので、説明文の「（単価…で計算）」は隠す
    document.querySelectorAll('.ccmp').forEach(p => { p.hidden = !def; }); // 中央値の1行は初期値のときだけ（このページの全機種の値はないため）
    const v = vals();
    document.querySelectorAll('.yrs').forEach(e => { e.textContent = v.years; });
    if (def) { // 初期値：ページの HTML のまま（Python で計算した金額と1円もずれないように）
      if (dirty) orig.forEach(({ t, rows }) => rows.forEach(x => { x.r.innerHTML = x.html; x.br.innerHTML = x.bhtml; x.r.classList.toggle('both', x.both); x.r.hidden = x.br.hidden = false; t.tBodies[0].append(x.r, x.br); }));
      dirty = false;
      if (msg) msg.textContent = '';
      if (cmpRedraw) cmpRedraw();
      return;
    }
    const cost = d => kAlt() ? (d[5] == null ? NaN : d[5] * v.rate) : (d[3] != null && v.uses != null) ? d[3] * v.uses * v.rate + (d[4] != null ? d[4] * v.uses / 1000 * (v.water || 0) : 0) : d[2] * v.rate;
    const cs = [...new Set(tables.flatMap(t => t.dataset.cs.split(' ')).filter(Boolean))];
    if (msg) msg.textContent = '計算しています…';
    Promise.all(cs.map(load)).then(lists => {
      if (my !== seq) return; // 続けて入れたときは最後の値だけ
      const info = {};
      dirty = true;
      lists.forEach(ms => {
        const tot = ms.map(d => ({ s: d[0], p: d[1], ac: cost(d) })).filter(x => isFinite(x.ac)).map(x => Object.assign(x, { t: x.p + x.ac * v.years }));
        tot.sort((a, b) => a.t - b.t).forEach((x, i) => { x.rk = i + 1; info[x.s] = x; });
      });
      orig.forEach(({ t, rows }) => {
        const xs = rows.map(x => Object.assign({}, x, { d: info[x.r.dataset.slug] }));
        const max = Math.max(1, ...xs.filter(x => x.d).map(x => x.d.t));
        xs.forEach(({ r, br, d }) => {
          r.hidden = br.hidden = !d && kAlt(); // 冷房だけ：冷房の値のない機種は隠す
          if (!d) return;
          const no = r.querySelector('.no span'), ac = r.querySelector('.ac'), tb = r.querySelector('.tot b'), gap = r.querySelector('.tot .t1d');
          if (no) no.dataset.r = no.textContent = d.rk;
          if (ac) ac.innerHTML = fmt(d.ac) + '円<small class="mo">月' + fmt(d.ac / 12) + '円</small>';
          if (tb) tb.textContent = fmt(d.t) + '円';
          if (gap) gap.textContent = '';
          r.classList.toggle('both', !!r.dataset.poprank && d.rk <= DUP_N);
          const bar = br.querySelector('.cbar');
          if (bar) {
            bar.classList.remove('ov');
            bar.querySelector('.p').style.width = d.p / max * 100 + '%';
            bar.querySelector('.e').style.width = d.ac * v.years / max * 100 + '%';
          }
          const acy = br.querySelector('.acy'), acm = br.querySelector('.acm');
          if (acy) acy.textContent = fmt(d.ac * v.years);
          if (acm) acm.textContent = '（月' + fmt(d.ac / 12) + '円）';
          br.querySelectorAll('.yrs').forEach(e => { e.textContent = v.years; });
        });
        // 総額の安い順に並べ直す（型番のシリーズのページは大きさの順のまま）
        if (!t.hasAttribute('data-keep')) xs.slice().sort((a, b) => (a.d ? a.d.rk : 1e9) - (b.d ? b.d.rk : 1e9)).forEach(x => t.tBodies[0].append(x.r, x.br));
      });
      if (msg) msg.textContent = '順位は同じ' + (f.dataset.cn || '区分') + 'の全機種の中で計算し直しました';
    });
  }
  ins.forEach(([e, k]) => {
    const x = num(k, get(k));
    if (valid(e, x)) e.value = x;
    e.addEventListener('input', () => {
      const n = num(k, e.value);
      if (!valid(e, n)) return;
      put(k, n === num(k, e.defaultValue) ? null : String(n));
      apply();
    });
    e.addEventListener('change', () => { const n = num(k, e.value); e.value = valid(e, n) ? n : num(k, e.defaultValue); });
  });
  if (kEl) {
    kEl.value = (() => { try { return ss && ss.getItem(kk) === 'a' ? 'a' : ''; } catch (e) { return ''; } })();
    kEl.addEventListener('change', () => { try { if (ss) kAlt() ? ss.setItem(kk, 'a') : ss.removeItem(kk); } catch (e) { /* 保存できなくても計算は続ける */ } apply(); });
  }
  if (reset) reset.addEventListener('click', () => {
    if (kEl) { kEl.value = ''; try { if (ss) ss.removeItem(kk); } catch (e) { /* 同上 */ } }
    ins.forEach(([e, k]) => { e.value = e.defaultValue; put(k, null); e.dispatchEvent(new Event('change', { bubbles: true })); });
    apply();
  });
  // 比べるリスト：ランキングの「比べる」と同じ localStorage の kc:cmp:<ジャンル> に3機種まで入れる（行の順位の下のボタン）。
  // 並べるのは区分ページの画面の下の欄（recalc.js。区分ページを #cmp で開くと欄が開いた状態になる）。計算用の値は class/<区分>.json から
  (function () {
    const N = 3, key = 'kc:cmp:' + g;
    const cells = () => document.querySelectorAll('table.rank[data-cs] tr[data-slug] > td.no');
    if (!cells().length) return;
    const read = () => { try { return (JSON.parse(get(key)) || []).filter(x => x && x.s && x.d).slice(0, N); } catch (e) { return []; } };
    const bar = document.createElement('div');
    bar.className = 'cmpbar'; bar.hidden = true;
    bar.innerHTML = '<div class="cb-row"><span class="cb-n" aria-live="polite"></span><a class="cb-go" hidden>並べて比べる ›</a><button type="button" class="cb-x">選択を解除</button></div>';
    document.body.append(bar);
    const n = bar.querySelector('.cb-n'), go = bar.querySelector('.cb-go');
    let note = '';
    function draw() {
      const ps = read(), on = new Set(ps.map(x => x.s));
      cells().forEach(td => {
        let b = td.querySelector('.cmpck');
        if (!b) { b = document.createElement('button'); b.type = 'button'; b.className = 'cmpck'; td.append(b); }
        const p = String(on.has(td.parentNode.dataset.slug));
        if (b.getAttribute('aria-pressed') !== p) { b.setAttribute('aria-pressed', p); b.textContent = p === 'true' ? '比較中' : '比べる'; }
      });
      bar.hidden = !ps.length;
      document.body.classList.toggle('has-cmp', ps.length > 0);
      n.innerHTML = note || '比べる機種 <b>' + ps.length + '</b>/' + N + (ps.length < 2 ? '<small>もう1機種選ぶと並べられます</small>' : '');
      note = '';
      // 開く区分ページ：選んだ機種がみな同じ区分ならその区分、違えば最後に選んだ機種の区分（欄にはほかの区分の機種も並ぶ）
      const c = (ps.filter(x => x.c).pop() || {}).c;
      go.hidden = ps.length < 2 || !c;
      if (c) go.href = root + 'class/' + encodeURIComponent(c) + '.html#cmp';
    }
    const save = ps => { put(key, ps.length ? JSON.stringify(ps) : null); draw(); };
    document.addEventListener('click', ev => {
      const b = ev.target.closest('table.rank button.cmpck');
      if (!b) return;
      const r = b.closest('tr'), s = r.dataset.slug, ps = read(), i = ps.findIndex(x => x.s === s);
      if (i >= 0) { ps.splice(i, 1); save(ps); return; }
      if (ps.length >= N) { note = N + '機種まで選べます。どれかを外してください'; draw(); return; }
      const cs = r.closest('table').dataset.cs.split(' ').filter(Boolean), a = r.querySelector('td.name a');
      if (!a || !cs.length) return;
      b.disabled = true;
      Promise.all(cs.map(load)).then(lists => {
        b.disabled = false;
        let c = '', d = null;
        lists.forEach((ms, k) => { const x = !d && ms.find(m => m[0] === s); if (x) { c = cs[k]; d = x; } });
        const cur = read();
        if (!d || cur.some(x => x.s === s) || cur.length >= N) { draw(); return; }
        const z = r.cells[2], y = r.nextElementSibling && r.nextElementSibling.querySelector('a.yh'), mk = a.querySelector('.mk'), md = a.querySelector('b');
        cur.push({ s, c, mk: mk ? mk.textContent : '', md: md ? md.textContent : a.textContent, h: a.href, z: z && z.firstChild ? z.firstChild.textContent : '', y: y ? y.href : '',
          d: { price: d[1], kwh: d[2], kpu: d[3], wpu: d[4], k2: d[5] } });
        save(cur);
      });
    });
    bar.querySelector('.cb-x').addEventListener('click', () => save([]));
    window.addEventListener('storage', e => { if (e.key === key) draw(); }); // ほかのタブで選んだとき
    window.addEventListener('pageshow', e => { if (e.persisted) draw(); }); // 区分ページから「戻る」で前の画面のまま出たとき
    cmpRedraw = draw;
    draw();
  })();
  f.hidden = false;
  apply();
  // 使う年数のボタン（_ychips.html）
  document.querySelectorAll('.ychips[data-for="rr-years"]').forEach(box => {
    const t = el('rr-years'), bs = [...box.querySelectorAll('button[data-y]')];
    const sync = () => { const y = String(parseInt(t.value, 10)); bs.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.y === y))); };
    bs.forEach(b => b.addEventListener('click', () => { t.value = b.dataset.y; t.dispatchEvent(new Event('input')); sync(); }));
    t.addEventListener('input', sync); t.addEventListener('change', sync);
    if (reset) reset.addEventListener('click', () => setTimeout(sync));
    box.hidden = false; sync();
  });
})();
// 区分の目次（nav.toc.stk。_rows.html の ctoc）。recalc.js のジャンルのトップと同じ処理：画面の上に貼り付く（CSS の sticky）。いま見ている区分の項目に色を付け、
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
