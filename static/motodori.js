// 元が取れる年数の計算のページ：A・B の本体価格と年間消費電力量から、本体の差額を電気代の差で取り戻す年数と、年数ごとの総額。
// MOTO（build_site.py の moto_data）はページ側で定義する。機種の値は <ジャンル>/class/<区分>.json
// （[slug, メーカーの番号, 型番, 本体価格, 年間消費電力量]。総額の安い順）。単価はほかのページと同じキー（kc:rate）に保存する
(function () {
  var D = window.MOTO, FAR = window.MOTO_FAR || 30, $ = function (id) { return document.getElementById(id); };
  var rateEl = $('mt-rate'), gEl = $('mt-g'), cEl = $('mt-c'), res = $('mt-res'), tab = $('mt-tab');
  if (!D || !D.length || !rateEl || !gEl || !window.fetch) return;
  var f = { a: { m: $('mt-ma'), p: $('mt-pa'), k: $('mt-ka') }, b: { m: $('mt-mb'), p: $('mt-pb'), k: $('mt-kb') } };
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) { /* 保存できなくても計算は続ける */ } }
  function num(e) { var v = parseFloat(e.value); return isFinite(v) && v >= 0 ? v : NaN; }
  // 丸めは Python の round と同じ（.5 は偶数へ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP'); }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var s = parseFloat(get('kc:rate'));
  if (isFinite(s) && s >= 1 && s <= 100) rateEl.value = s;
  function rate() { var r = num(rateEl); return r >= 1 && r <= 100 ? r : +rateEl.defaultValue; }
  function years(g) {
    var v = parseInt(get('kc:years:' + g.id), 10), y = isFinite(v) && v > 0 ? v : g.y, out = [1, 3, 5, 10, 15, 20];
    if (out.indexOf(y) < 0) out.push(y);
    return { y: y, list: out.sort(function (p, q) { return p - q; }) };
  }

  function calc() {
    var r = rate(), pa = num(f.a.p), pb = num(f.b.p), ka = num(f.a.k), kb = num(f.b.k);
    res.textContent = ''; var tb = tab.querySelector('tbody'); tb.textContent = '';
    if (![pa, pb, ka, kb].every(isFinite)) { res.textContent = '本体価格と年間消費電力量を入れてください。'; return; }
    var dp = pb - pa, dc = (ka - kb) * r;
    function t(s) { res.appendChild(document.createTextNode(s)); }
    function b(s) { res.appendChild(el('strong', s)); }
    if (dp > 0 && dc > 0) {
      var pay = dp / dc;
      t('Bは本体が' + yen(dp) + '円高く、電気代が年' + yen(dc) + '円安いので、');
      if (pay >= FAR) { t('差額を取り戻すには'); b(FAR + '年以上'); t('かかります。'); }
      else { b('約' + (Math.round(pay * 10) / 10).toFixed(1) + '年'); t('で差額を取り戻せます。'); }
    } else if (dp <= 0 && dc >= 0) { t('Bは本体も電気代もAより高くないので、'); b('初めからBのほうが安上がり'); t('です。'); }
    else { t('Bは本体がAより安くなく、電気代も安くないので、'); b('差額は取り戻せません'); t('。'); }
    var g = D[gEl.value], ys = years(g), gn = $('mt-gn');
    if (gn) gn.textContent = g.n;
    ys.list.forEach(function (y) {
      var ta = pa + ka * r * y, tt = pb + kb * r * y, tr = el('tr'), d = rnd(tt) - rnd(ta), td = el('td', y + '年');
      if (tt < ta) tr.className = 'on';
      if (y === ys.y) td.appendChild(el('span', '（目安）', 'note'));
      tr.appendChild(td);
      tr.appendChild(el('td', yen(ta) + '円', 'r'));
      tr.appendChild(el('td', yen(tt) + '円', 'r'));
      var x = el('td', null, 'r'); x.appendChild(el('b', (d > 0 ? '+' : d < 0 ? '−' : '±') + Math.abs(d).toLocaleString('ja-JP') + '円'));
      tr.appendChild(x); tb.appendChild(tr);
    });
  }

  var cache = {}, cur = null;
  function fillClasses(ci) {
    var g = D[gEl.value]; cEl.textContent = '';
    g.c.forEach(function (c, i) { var o = el('option', c.l + '（' + c.n + '機種）'); o.value = i; cEl.appendChild(o); });
    cEl.value = ci != null && g.c[ci] ? ci : g.d;
  }
  function setModel(k, i) {
    var x = cur.m[i]; if (!x) return;
    f[k].m.value = i; f[k].p.value = x[3]; f[k].k.value = x[4];
  }
  function load(keep) {
    var gi = gEl.value, ci = cEl.value, g = D[gi], c = g.c[ci], url = g.id + '/class/' + c.id + '.json';
    var done = function (d) {
      if (gEl.value !== gi || cEl.value !== ci) return;
      cur = d;
      ['a', 'b'].forEach(function (k) {
        var s = f[k].m; s.textContent = '';
        d.m.forEach(function (x, i) {
          var o = el('option', (i + 1) + '位 ' + d.mk[x[1]] + ' ' + x[2] + '（' + yen(x[3]) + '円・' + x[4] + 'kWh）');
          o.value = i; s.appendChild(o);
        });
      });
      // 初めは A＝本体が最安、B＝総額1位（同じなら上位10機種で電力量が最も少ない機種、それも同じなら2位）
      var ai = 0, bi = 0;
      d.m.forEach(function (x, i) { var y = d.m[ai]; if (x[3] < y[3] || (x[3] === y[3] && x[4] < y[4])) ai = i; });
      if (ai === 0) {
        var ei = 0;
        d.m.slice(0, 10).forEach(function (x, i) { var y = d.m[ei]; if (x[4] < y[4] || (x[4] === y[4] && x[3] < y[3])) ei = i; });
        bi = ei !== 0 ? ei : 1;
      }
      if (d.m[bi][3] < d.m[ai][3]) { var t = ai; ai = bi; bi = t; }
      if (keep) { f.a.m.value = ai; f.b.m.value = bi; } else { setModel('a', ai); setModel('b', bi); }
      calc();
    };
    if (cache[url]) return done(cache[url]);
    fetch(url).then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) { cache[url] = d; done(d); })
      .catch(function () { res.textContent = '機種のデータを読み込めませんでした。数字を入れて計算できます。'; });
  }
  rateEl.addEventListener('input', function () {
    var r = num(rateEl);
    if (r >= 1 && r <= 100) put('kc:rate', r === +rateEl.defaultValue ? null : String(r));
    calc();
  });
  ['a', 'b'].forEach(function (k) {
    f[k].p.addEventListener('input', calc); f[k].k.addEventListener('input', calc);
    f[k].m.addEventListener('change', function () { if (cur) { setModel(k, +f[k].m.value); calc(); } });
  });
  gEl.addEventListener('change', function () { fillClasses(); load(); });
  cEl.addEventListener('change', function () { load(); });
  // 初めの表示は書き出したときの例のまま（保存した単価・年数があれば計算し直す）。機種の一覧は裏で読み込む
  calc();
  load(true);
})();
