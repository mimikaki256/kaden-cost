// トップの「型番で探す」：models.json（全機種の型番。build_site.py の find_data）を、欄に触れたときに読み込んでブラウザの中だけで探す
// ほかのページでは、ヘッダーの虫めがねを押すと base.html の小さいスクリプトが欄を作ってからこのファイルを読み込む（data-root で機種ページへのパスを直す）
(function () {
  var box = document.getElementById('find-q'), list = document.getElementById('find-list'), msg = document.getElementById('find-msg');
  if (!box || !window.fetch) return;
  document.getElementById('find').hidden = false;
  var MAX = 20, KEY = 'kc:find', rows = null, gens = [], loading = null, ROOT = box.getAttribute('data-root') || '';
  var exact = 0, goTo = '';  // 型番がちょうど一致した機種の数と、Enter（スマホの「検索」）で開くページ

  // common.py の normalize と同じ（全角・半角、大文字・小文字、区切りの違いを無視）。長音「ー」もハイフンとみなす
  function norm(s) {
    return s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, '');
  }
  function slug(s) { return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }

  function load() {
    if (!loading) {
      loading = fetch(box.getAttribute('data-src')).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).then(function (d) {
        rows = [];
        gens = d.map(function (g) { return { id: g.id, name: g.name, n: norm(g.name), a: (ALIAS[g.id] || []).map(norm), c: g.c, cn: g.c.map(norm), cu: g.cu || [], u: g.u, b: g.b, mk: g.mk.map(function (n, i) { return (g.ml && g.ml[i]) || n; }), mn: g.mk.map(function (n, i) { return norm(n + ((g.ml && g.ml[i]) || '')); }), mp: g.mp || [], sr: (g.sr || []).map(function (x) { return { t: x[0], id: x[1], n: x[2], w: x[3].map(norm), pre: x[4] }; }) }; });
        d.forEach(function (g) {
          g.m.forEach(function (x) {
            // x = [メーカーの番号, 型番, 区分の番号, 本体最安値, 年間の費用, 区分の中の総額の順位, slug, 色違いなどの型番]
            rows.push({ url: ROOT + g.id + '/models/' + (x[6] || slug(x[1])) + '.html', maker: g.mk[x[0]], model: x[1],
              genre: g.name + (x[2] < 0 ? '' : '・' + g.c[x[2]]), price: x[3], ac: x[4], rk: x[5], cw: g.cw,
              n: norm(x[1]), v: (x[7] || []).map(norm), k: norm(g.mk[x[0]] + ((g.ml && g.ml[x[0]]) || '') + g.name) });
          });
        });
      }).catch(function (e) { loading = null; throw e; });
    }
    return loading;
  }

  // 小さいほど上に出す。-1 は一致なし
  function score(r, words, all) {
    var names = [r.n].concat(r.v), best = -1;
    names.forEach(function (n) {
      var s = n === all ? 0 : n.indexOf(all) === 0 ? 1 : n.indexOf(all) > 0 ? 2 : -1;
      if (s >= 0 && (best < 0 || s < best)) best = s;
    });
    if (best >= 0) return best;
    // 「パナソニック NR-F60」のように、メーカー名・家電の名前と型番を並べたとき
    var hit = words.length && words.every(function (w) {
      return r.k.indexOf(w) >= 0 || names.some(function (n) { return n.indexOf(w) >= 0; });
    });
    return hit ? 3 : -1;
  }

  function search(q) {
    var words = q.split(/[\s　]+/).map(norm).filter(Boolean), all = words.join('');
    if (all.length < 2) return null;
    var hits = [];
    rows.forEach(function (r) { var s = score(r, words, all); if (s >= 0) hits.push([s, r]); });
    if (!hits.length) {  // 色の記号などが後ろに付いた型番（NR-F60WX3-W など）は、いちばん長く一致する機種を出す
      var len = 0;
      rows.forEach(function (r) {
        words.concat(all).forEach(function (w) {
          if (r.n.length >= 5 && r.n.length >= len && w.indexOf(r.n) === 0) {
            if (r.n.length > len) { hits = []; len = r.n.length; }
            if (!hits.some(function (h) { return h[1] === r; })) hits.push([0, r]);
          }
        });
      });
    }
    exact = hits.filter(function (h) { return h[0] === 0; }).length;
    return hits.sort(function (a, b) {
      return a[0] - b[0] || !a[1].price - !b[1].price || (a[1].n < b[1].n ? -1 : a[1].n > b[1].n ? 1 : 0);
    }).map(function (h) { return h[1]; });
  }

  // 一致がないとき：型番の前のほうが同じ機種（同じシリーズの別の年式・容量など）。古い型番で来た人が、今の近い機種へ進めるように
  // いちばん長い語（型番と思われる）の前から、5文字か半分の長いほうまで縮めて、最初に当たった長さの機種を出す
  function near(q) {
    var w = q.split(/[\s　]+/).map(norm).filter(function (x) { return /[0-9]/.test(x); })
      .sort(function (a, b) { return b.length - a.length; })[0];
    if (!w) return [];
    for (var L = w.length - 1; L >= Math.max(5, Math.ceil(w.length / 2)); L--) {
      var p = w.slice(0, L), hits = rows.filter(function (r) {
        return r.n.indexOf(p) === 0 || r.v.some(function (n) { return n.indexOf(p) === 0; });
      });
      if (hits.length) return hits.sort(function (a, b) { return !a.price - !b.price || (a.n < b.n ? -1 : a.n > b.n ? 1 : 0); });
    }
    return [];
  }

  // 「冷蔵庫 300L」「エアコン 6畳」「テレビ 50型」のように家電の名前（と大きさ）を入れたら、そのランキングへのリンクを出す
  var UNIT = { L: /^(\d+(?:\.\d+)?)(?:L|リットル)$/, KW: /^(\d+(?:\.\d+)?)KW$/, V: /^(\d+)(?:V型|V|型|インチ)$/ };
  var ALIAS = { light: ['照明'], toilet: ['トイレ', 'ウォシュレット'], gasstove: ['ガスコンロ', 'コンロ'], dishwasher: ['食器洗い'], washer: ['洗濯乾燥機'], aircon: ['クーラー'] };
  // 英字・別の呼び方で入れたメーカー名（登録のメーカー名の一部になる形へ）
  var MKA = { PANASONIC: 'パナソニック', TOSHIBA: '東芝', HITACHI: '日立', MITSUBISHI: '三菱', SHARP: 'シャープ', DAIKIN: 'ダイキン',
    IRIS: 'アイリス', HISENSE: 'ハイセンス', HAIER: 'ハイアール', SONY: 'ソニー', TIGER: 'タイガー', CORONA: 'コロナ',
    RINNAI: 'リンナイ', NITORI: 'ニトリ', 'アクア': 'AQUA', '富士通': 'ゼネラル' };
  function srHit(w, s) {
    return s.w.some(function (x) {
      return w === x || (s.pre ? w.indexOf(x) === 0 : (w.length >= 3 && x.indexOf(w) === 0) || (x.length >= 3 && w.indexOf(x) >= 0));
    });
  }
  // 「レグザ 55Z870」のように愛称と型番を並べたとき、愛称の語を除いた残りで型番を探す
  function dropSeries(q) {
    var ws = q.split(/[\s　]+/).filter(function (w) {
      var n = norm(w);
      return n && !gens.some(function (g) { return g.sr.some(function (s) { return srHit(n, s); }); });
    });
    return ws.join(' ');
  }
  function guide(q) {
    var words = q.split(/[\s　]+/).map(norm).filter(Boolean), out = [], sg = {}, sw = [];
    // 「霧ヶ峰」「ビストロ」「白くま」のように愛称（シリーズの名前）を入れたら、シリーズのページへ（家電の名前がなくても）。
    // 「霧ヶ峰 6畳」なら、下でエアコンの6畳の区分へも案内する
    gens.forEach(function (g) {
      g.sr.forEach(function (s) {
        var ws = words.filter(function (w) { return srHit(w, s); });
        sw = sw.concat(ws);
        if (ws.length) sg[g.id] = 1;
        if (ws.length || srHit(words.join(''), s)) out.push({ t: s.t + 'の' + g.name + 'のランキング（' + s.n + '機種）', u: ROOT + g.id + '/series/' + s.id + '.html' });
      });
    });
    out = out.slice(0, 3);
    gens.forEach(function (g) {
      var gw = words.filter(function (w) { return w.length >= 2 && (g.n.indexOf(w) >= 0 || w.indexOf(g.n) >= 0 || g.a.indexOf(w) >= 0); });
      if (!gw.length && !sg[g.id]) return;
      // 「パナソニック 冷蔵庫」：メーカー別のページ（<ジャンル>/maker/）へ
      var mw = [], mks = [];
      words.forEach(function (w) {
        if (w.length < 2 || gw.indexOf(w) >= 0) return;
        g.mn.forEach(function (n, i) {
          if (!g.mp[i] || (n.indexOf(w) < 0 && !(MKA[w] && n.indexOf(norm(MKA[w])) >= 0))) return;
          if (mw.indexOf(w) < 0) mw.push(w);
          if (!mks.some(function (x) { return x.u === g.mp[i]; })) mks.push({ u: g.mp[i], t: g.mk[i] });
        });
      });
      var rest = words.filter(function (w) { return gw.indexOf(w) < 0 && mw.indexOf(w) < 0 && sw.indexOf(w) < 0; }).map(function (w) { return w.replace(g.n, ''); }).filter(Boolean)
        .concat(gw.map(function (w) { return w.indexOf(g.n) === 0 ? w.slice(g.n.length) : ''; }).filter(Boolean)), hit = [];
      rest.forEach(function (w) {
        var re = g.u && UNIT[g.u], mt = re && w.match(re), v = mt && parseFloat(mt[1]);
        g.c.forEach(function (lb, i) {
          if (!g.cu[i] || hit.indexOf(i) >= 0) return;
          if (mt ? v >= g.b[i][0] && v <= g.b[i][1] : (function () {  // 区分の名前の一部（「6畳」が「16畳」に当たらないよう、前が数字でないこと）
            var k = g.cn[i].indexOf(w);
            while (k >= 0) { if (!(/[0-9.]/.test(w[0]) && /[0-9.]/.test(g.cn[i][k - 1] || ''))) return true; k = g.cn[i].indexOf(w, k + 1); }
            return false;
          })()) hit.push(i);
        });
      });
      hit.slice(0, 3).forEach(function (i) { out.push({ t: g.c[i] + 'の' + g.name + 'のランキング', u: ROOT + g.id + '/class/' + g.cu[i] + '.html' }); });
      mks.slice(0, 2).forEach(function (x) { out.push({ t: x.t + 'の' + g.name + 'のランキング', u: ROOT + g.id + '/maker/' + x.u + '.html' }); });
      out.push({ t: g.name + 'のランキング（' + g.c.length + '区分）', u: ROOT + g.id + '/' });
    });
    return out.slice(0, 4);
  }

  function el(tag, text, cls) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    e.textContent = text;
    return e;
  }

  function show() {
    var q = box.value;
    goTo = '';
    try { sessionStorage.setItem(KEY, q); } catch (e) {}
    [].forEach.call(list.parentNode.querySelectorAll('.fold, .fgo'), function (x) { x.remove(); });
    if (!q.trim()) { list.textContent = ''; msg.textContent = ''; return Promise.resolve(); }
    if (!rows) msg.textContent = '読み込み中…';
    return load().then(function () {
      if (q !== box.value) return;
      var hits = search(q), nr = false;
      if (hits && !hits.length) { var q2 = dropSeries(q); if (q2.split(' ').some(function (w) { w = norm(w); return w.length >= 4 && /[0-9]/.test(w); }) && q2 !== q.trim()) hits = search(q2) || []; }
      list.textContent = '';
      if (!hits) { msg.textContent = '2文字以上入れてください'; return; }
      var go = guide(q);
      if (go.length) {
        var ul = el('ul', '', 'fgo');
        go.forEach(function (x) { var li = document.createElement('li'), a = el('a', x.t + ' ›'); a.href = x.u; li.appendChild(a); ul.appendChild(li); });
        list.parentNode.insertBefore(ul, list);
      }
      if (!hits.length && !go.length) { hits = near(q).slice(0, 5); nr = hits.length > 0; }
      // Enter で開くのは、型番が1機種だけちょうど一致したとき（色の記号付きも）か、型番の一致がなく案内のリンクがあるとき（「冷蔵庫 300L」→区分）
      goTo = !nr && hits.length && exact === 1 ? hits[0].url : !hits.length && go.length ? go[0].u : '';
      msg.textContent = !hits.length && go.length ? ''
        : !hits.length ? '見つかりませんでした。型番の一部だけでも探せます'
        : nr ? '一致する型番はありません。型番の前のほうが同じ機種'
        : hits.length > MAX ? hits.length.toLocaleString('ja-JP') + '機種のうち' + MAX + '機種を表示。続きを入れると絞れます'
        : hits.length + '機種';
      if (hits.length) msg.textContent += '（右は本体の最安値と、初期値の単価で計算した年間の費用）';
      if (goTo) msg.textContent += (msg.textContent ? '。' : '') + 'Enter で' + (hits.length ? 'この機種' : '最初のリンク') + 'を開きます';
      hits.slice(0, MAX).forEach(function (r) {
        var li = document.createElement('li'), a = document.createElement('a'), nm = el('span', '', 'fm');
        a.href = r.url;
        var fp = r.price ? el('span', r.price.toLocaleString('ja-JP') + '円', 'fp') : el('span', '価格なし', 'fp none');
        nm.appendChild(el('small', r.maker + '｜' + r.genre + (r.rk ? '・総額' + r.rk + '位' : '')));
        nm.appendChild(el('b', r.model));
        a.appendChild(nm);
        fp.appendChild(el('small', r.cw + ' 年' + r.ac.toLocaleString('ja-JP') + '円', 'fa'));
        a.appendChild(fp);
        li.appendChild(a);
        list.appendChild(li);
      });
      if (nr || (!hits.length && !go.length)) {  // 載っていない古い機種：年間消費電力量を入れると、買い替えの電気代の差を計算できる
        var p = el('p', '載っていない型番（古い機種など）は、本体のラベルの年間消費電力量から', 'fold'), a = el('a', '買い替えの電気代の差を計算 ›');
        a.href = ROOT + 'kaikae.html#swap';
        p.appendChild(a);
        // 冷蔵庫・エアコンなど7家電は、省エネデータの古い掲載分（約1万7千機種）から型番で今の電気代を調べられる（kata.js が #型番 を読む）
        var k = el('a', '型番で今の電気代を調べる（エアコン・冷蔵庫など7家電の古い機種も） ›');
        k.href = ROOT + 'kata-denkidai.html#' + encodeURIComponent(q.trim());
        p.appendChild(document.createElement('br'));
        p.appendChild(k);
        list.parentNode.insertBefore(p, list.nextSibling);
      }
    }).catch(function () { msg.textContent = '読み込めませんでした。もう一度お試しください'; });
  }

  box.addEventListener('focus', function () { load().catch(function () {}); });
  box.addEventListener('input', show);
  // Enter（スマホのキーボードの「検索」）：1機種に決まれば開く。決まらなければキーボードを閉じて結果を見せる（スマホでは結果がキーボードに隠れていた）
  document.getElementById('find-form').addEventListener('submit', function (e) {
    e.preventDefault();
    show().then(function () {
      if (goTo) location.href = goTo;
      else if (list.querySelector('a') && matchMedia('(hover: none)').matches) box.blur();
    }).catch(function () {});
  });
  // ↓↑ キーで結果のリンクを移る（欄から↓で最初のリンク、最初のリンクで↑なら欄へ）
  function links() { return [].slice.call(list.parentNode.querySelectorAll('.fgo a, #find-list a')); }
  list.parentNode.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    var ls = links(), i = e.target === box ? -1 : ls.indexOf(e.target);
    if (!ls.length || (e.target !== box && i < 0)) return;
    var j = e.key === 'ArrowDown' ? Math.min(i + 1, ls.length - 1) : i - 1;
    if (e.target === box && e.key === 'ArrowUp') return;
    e.preventDefault();
    if (j < 0) box.focus(); else ls[j].focus();
  });
  // ヘッダーの「型番で探す」から来たら、すぐ入力できるようにする
  function jump() { if (location.hash === '#find') { document.getElementById('find').scrollIntoView(); box.focus({ preventScroll: true }); } }
  window.addEventListener('hashchange', jump);
  jump();
  window.addEventListener('load', function () { setTimeout(jump, 0); });  // 読み込みの最後にブラウザが #find へ移動し、欄の選択が外れるため
  try { if (!box.value) box.value = sessionStorage.getItem(KEY) || ''; } catch (e) {}  // 機種ページから戻ったとき
  if (box.value) show();
})();
