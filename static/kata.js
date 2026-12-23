// 今の家電の電気代を型番で調べるページ：kata.json（build_site.py の kata_data。一括CSVの全掲載分の型番）を欄に触れたときに読み込み、
// 選んだ機種の年間消費電力量と大きさを買い替えの計算欄（static/swap.js の #sw-g・#sw-c・#sw-k）に入れる。入れた型番は保存しない
(function () {
  var box = document.getElementById('kata'), q = document.getElementById('kt-q'), list = document.getElementById('kt-list'),
    msg = document.getElementById('kt-msg'), S = window.SWAP;
  if (!box || !q || !window.fetch || !S) return;
  var MAX = 10, rows = null, loading = null, msg0 = msg.textContent;
  var gs = document.getElementById('sw-g'), cs = document.getElementById('sw-c'), kw = document.getElementById('sw-k');

  // common.py の normalize と同じ（全角・半角、大文字・小文字、区切りの違いを無視）。長音「ー」もハイフンとみなす
  function norm(s) { return s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, ''); }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }

  function load() {
    if (!loading) {
      loading = fetch(box.getAttribute('data-src')).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).then(function (d) {
        rows = [];
        d.forEach(function (g) {
          g.m.forEach(function (x) {
            // x = [メーカーの番号, 型番, 年間消費電力量, 区分の番号（なければ -1）, 掲載年, まとめた色違いの末尾の記号（「-N -W」。なければ省略）]
            var sf = x[5] ? x[5].split(' ') : [];
            rows.push({ g: g, maker: g.mk[x[0]], model: x[1], name: x[1] + (sf.length ? '（' + sf.map(function (f) { return f.replace(/^-|[()]/g, ''); }).join('・') + '）' : ''),
              nb: norm(x[1]), ns: sf.length ? sf.map(function (f) { return norm(x[1] + f); }) : [norm(x[1])], kwh: x[2], ci: x[3], y: x[4] });
          });
        });
      }).catch(function () { loading = null; msg.textContent = '型番の一覧を読み込めませんでした。時間をおいてもう一度入れてください。'; });
    }
    return loading;
  }

  function label(r) { return r.g.n + (r.ci < 0 ? '' : '・' + r.g.c[r.ci]) + '・年' + r.kwh.toLocaleString('ja-JP') + 'kWh' + (r.y ? '（' + r.y + '年掲載）' : ''); }

  function choose(r, scroll) {
    list.textContent = '';
    var p = el('span', '');
    p.appendChild(el('b', r.maker + ' ' + r.name));
    p.appendChild(document.createTextNode('：' + label(r)));
    msg.textContent = '';
    msg.appendChild(p);
    var gi = -1;
    S.forEach(function (g, i) { if (g.id === r.g.id) gi = i; });
    var cid = r.ci < 0 ? null : r.g.ci[r.ci], k = -1;
    if (gi >= 0) S[gi].c.forEach(function (c, i) { if (c.i === cid) k = i; });
    if (k < 0) {
      msg.appendChild(el('span', ' この大きさは、いま価格のある機種がないため比べられません。', 'kt-no'));
      return;
    }
    gs.value = gi;
    gs.dispatchEvent(new Event('change'));
    cs.value = k;
    kw.value = r.kwh;
    kw.dispatchEvent(new Event('input'));
    var sw = document.getElementById('swap');
    if (scroll && sw && sw.scrollIntoView && window.innerWidth < 768) sw.scrollIntoView({ block: 'start' });
  }

  function search() {
    var s = norm(q.value);
    list.textContent = '';
    if (s.length < 3) { msg.textContent = msg0; return; }
    if (!rows) { msg.textContent = '読み込み中…'; load().then(function () { if (rows) search(); }); return; }
    var ex = [], pre = [], mid = [];
    rows.forEach(function (r) {
      var best = 3;  // 0＝型番と同じ、1＝前が同じ、2＝途中に含む（色違いのどれかで）
      r.ns.forEach(function (n) { var i = n.indexOf(s); if (i >= 0) best = Math.min(best, n === s || r.nb === s ? 0 : i === 0 ? 1 : 2); });
      if (best < 3) [ex, pre, mid][best].push(r);
    });
    var hit = ex.concat(pre, mid);
    if (!hit.length) { msg.textContent = '見つかりませんでした。下の欄に年間消費電力量を入れて計算できます。'; return; }
    if (hit.length === 1 || ex.length === 1) { choose(hit[0]); return; }
    msg.textContent = hit.length > MAX ? hit.length + '機種が当たりました（上から' + MAX + '機種）。型番を続けて入れると絞れます。' : hit.length + '機種が当たりました。選んでください。';
    hit.slice(0, MAX).forEach(function (r) {
      var li = el('li'), b = el('button');
      b.type = 'button';
      b.appendChild(el('b', r.maker + ' ' + r.name));
      b.appendChild(el('span', label(r), 'note'));
      b.addEventListener('click', function () { q.value = r.model; choose(r, true); });
      li.appendChild(b);
      list.appendChild(li);
    });
  }

  box.hidden = false;
  q.addEventListener('focus', load);
  q.addEventListener('input', search);
  // kata-denkidai.html#型番 で開いたときは、その型番で探す
  if (location.hash.length > 1) {
    try { q.value = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
    search();
  }
})();
