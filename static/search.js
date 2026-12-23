// トップの「型番で探す」：models.json（全機種の型番。build_site.py の find_data）を、欄に触れたときに読み込んでブラウザの中だけで探す
// ほかのページでは、ヘッダーの虫めがねを押すと base.html の小さいスクリプトが欄を作ってからこのファイルを読み込む（data-root で機種ページへのパスを直す）
(function () {
  var box = document.getElementById('find-q'), list = document.getElementById('find-list'), msg = document.getElementById('find-msg');
  if (!box || !window.fetch) return;
  document.getElementById('find').hidden = false;
  var MAX = 20, KEY = 'kc:find', rows = null, loading = null, ROOT = box.getAttribute('data-root') || '';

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
        d.forEach(function (g) {
          g.m.forEach(function (x) {
            // x = [メーカーの番号, 型番, 区分の番号, 本体最安値, 年間の費用, 区分の中の総額の順位, slug, 色違いなどの型番]
            rows.push({ url: ROOT + g.id + '/models/' + (x[6] || slug(x[1])) + '.html', maker: g.mk[x[0]], model: x[1],
              genre: g.name + (x[2] < 0 ? '' : '・' + g.c[x[2]]), price: x[3], ac: x[4], rk: x[5], cw: g.cw,
              n: norm(x[1]), v: (x[7] || []).map(norm), k: norm(g.mk[x[0]] + g.name) });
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
    return hits.sort(function (a, b) {
      return a[0] - b[0] || !a[1].price - !b[1].price || (a[1].n < b[1].n ? -1 : a[1].n > b[1].n ? 1 : 0);
    }).map(function (h) { return h[1]; });
  }

  function el(tag, text, cls) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    e.textContent = text;
    return e;
  }

  function show() {
    var q = box.value;
    try { sessionStorage.setItem(KEY, q); } catch (e) {}
    if (!q.trim()) { list.textContent = ''; msg.textContent = ''; return; }
    if (!rows) msg.textContent = '読み込み中…';
    load().then(function () {
      if (q !== box.value) return;
      var hits = search(q);
      list.textContent = '';
      if (!hits) { msg.textContent = '2文字以上入れてください'; return; }
      msg.textContent = !hits.length ? '見つかりませんでした。型番の一部だけでも探せます'
        : hits.length > MAX ? hits.length.toLocaleString('ja-JP') + '機種のうち' + MAX + '機種を表示。続きを入れると絞れます'
        : hits.length + '機種';
      if (hits.length) msg.textContent += '（右は本体の最安値と、初期値の単価で計算した年間の費用）';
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
    }).catch(function () { msg.textContent = '読み込めませんでした。もう一度お試しください'; });
  }

  box.addEventListener('focus', function () { load().catch(function () {}); });
  box.addEventListener('input', show);
  document.getElementById('find-form').addEventListener('submit', function (e) { e.preventDefault(); show(); });
  // ヘッダーの「型番で探す」から来たら、すぐ入力できるようにする
  function jump() { if (location.hash === '#find') { document.getElementById('find').scrollIntoView(); box.focus({ preventScroll: true }); } }
  window.addEventListener('hashchange', jump);
  jump();
  window.addEventListener('load', function () { setTimeout(jump, 0); });  // 読み込みの最後にブラウザが #find へ移動し、欄の選択が外れるため
  try { if (!box.value) box.value = sessionStorage.getItem(KEY) || ''; } catch (e) {}  // 機種ページから戻ったとき
  if (box.value) show();
})();
