// 家じゅうの電気代のページ：家電ごとに大きさと台数を選ぶと、中央値の機種と総額1位の機種の年間電気代の合計を計算し直す
// USET（build_site.py の home_energy_data）はページ側で定義する。単価・年数・回数は、ほかのページで保存した値（recalc.js と同じキー）を使う
(function () {
  var D = window.USET, box = document.getElementById('uset');
  if (!D || !D.length || !box) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function saved(k, def, int) {
    var v = read(k), n = v == null || v === '' ? NaN : int ? parseInt(v, 10) : parseFloat(v);
    if (isFinite(n) && n > 0) { any = true; return n; }
    return def;
  }
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function diff(n) { var r = rnd(n); return r > 0 ? '年' + yen(n) + '安い' : r < 0 ? '年' + yen(-n) + '高い' : '同じ'; }
  var any = false, rate = saved('kc:rate', 31), water = saved('kc:water', null);  // 31＝build_site.py の DEFAULT_RATE
  D.forEach(function (g) {
    g.yy = saved('kc:years:' + g.id, g.y, true);
    if (g.u != null) { g.uu = saved('kc:uses:' + g.id, g.u, true); g.ww = water != null ? water : g.w; }
    // 年間の電力量（回数のジャンルは1回の電力量×回数）と、総額の比べ方に使う年間の費用（水道代も含む。計算の順番は recalc.js と同じ）
    g.kwh = function (k) { return g.u != null ? k * g.uu : k; };
    g.cost = function (m) { return g.u != null ? m[4] * g.uu * rate + m[5] * g.uu / 1000 * (g.ww || 0) : m[4] * rate; };
  });
  function best(g, c) {
    var b = null;
    c.m.forEach(function (m) { var t = m[3] + g.cost(m) * g.yy; if (!b || t < b.t) b = { m: m, t: t }; });
    return b.m;
  }
  function money(td, text, sub) {
    td.textContent = ''; td.appendChild(el('b', text));
    if (sub) { td.appendChild(document.createElement('br')); td.appendChild(el('span', sub, 'note')); }
  }
  var rows = box.querySelectorAll('tbody tr[data-i]');
  // 電気代が多い家電の順（#ue-mix）：台数が1以上の家電を、今の機種の年間電気代の多い順に。棒の長さは最も多い家電を100%に
  function share(list, sm) {
    var mix = document.getElementById('ue-mix'), ol = mix && mix.querySelector('.ue-shr');
    if (!ol) return;
    list = list.filter(function (x) { return x.v > 0; }).sort(function (a, b) { return b.v - a.v; });
    ol.textContent = '';
    list.forEach(function (x) {
      var li = el('li'), bar = el('span', '', 'ue-bar'), i = el('i'), sv = el('span', '', 'ue-sv');
      i.style.width = (x.v / list[0].v * 100).toFixed(1) + '%';
      bar.appendChild(i);
      sv.appendChild(el('b', rnd(x.v / sm * 100) + '%'));
      sv.appendChild(document.createTextNode(' 年' + yen(x.v)));
      li.appendChild(el('span', x.n, 'ue-sn')); li.appendChild(bar); li.appendChild(sv);
      ol.appendChild(li);
    });
    mix.hidden = !list.length;
  }
  // まだ使える家電を買い替えるなら（#ue-pay）：総額1位の本体最安値 ÷ 1台あたりの年間電気代の差の短い順。
  // 差がない家電は最後に「取り戻せない」。30年は model.html・recalc.js の FAR と同じ値
  var FAR = 30;
  function pay(list) {
    var box2 = document.getElementById('ue-pay'), ol = box2 && box2.querySelector('.ue-pl');
    if (!ol) return;
    list.forEach(function (x) { x.y = x.s > 0 ? x.p / x.s : null; });
    list.sort(function (a, b) { return (a.y == null) - (b.y == null) || (a.y || 0) - (b.y || 0); });
    ol.textContent = '';
    list.forEach(function (x) {
      var li = el('li'), v = el('span', '', 'ue-pv');
      if (x.y == null) { v.appendChild(el('b', '取り戻せない')); v.appendChild(el('small', '電気代が下がらない')); }
      else {
        v.appendChild(el('b', x.y >= FAR ? FAR + '年以上' : '約' + x.y.toFixed(1) + '年'));
        v.appendChild(el('small', '本体' + yen(x.p) + '÷年' + yen(x.s) + (x.y > x.yy ? '・使用年数' + x.yy + '年より長い' : '')));
      }
      if (x.y == null || x.y > x.yy) li.className = 'far';
      li.appendChild(el('span', x.n, 'ue-pn')); li.appendChild(v);
      ol.appendChild(li);
    });
    box2.hidden = !list.length;
  }
  function draw() {
    var sm = 0, sb = 0, own = false, mixl = [], payl = [];
    rows.forEach(function (tr) {
      var g = D[tr.dataset.i], c = g.c[tr.querySelector('.ue-c').value], k = +tr.querySelector('.ue-k').value,
          o = tr._own, m = best(g, c), med = (o ? o.kwh : g.kwh(c.md)) * rate * k, bc = g.kwh(m[4]) * rate * k;
      if (o) own = true;
      var b = tr.querySelector('.ue-b'), a = el('a');
      a.href = g.id + '/models/' + m[2] + '.html';
      a.appendChild(el('span', m[0], 'mk')); a.appendChild(document.createTextNode(' ' + m[1]));
      b.textContent = ''; b.appendChild(a);
      if (k) { b.appendChild(document.createElement('br')); b.appendChild(el('span', '年' + yen(bc), 'note')); }
      var md = tr.querySelector('.ue-m'), dd = tr.querySelector('.ue-d');
      if (k) { money(md, '年' + yen(med), o ? '型番の値' : ''); money(dd, diff(med - bc)); }
      else { md.textContent = ''; md.appendChild(el('span', '―', 'note')); dd.textContent = ''; dd.appendChild(el('span', '―', 'note')); }
      tr.classList.toggle('off', !k);
      sm += med; sb += bc;
      if (k) {
        mixl.push({ n: g.n, v: med });
        payl.push({ n: g.n, p: m[3], s: (med - bc) / k, yy: g.yy });
      }
    });
    share(mixl, sm);
    pay(payl);
    money(box.querySelector('.ue-sm'), '年' + yen(sm), '月' + yen(sm / 12));
    money(box.querySelector('.ue-sb'), '年' + yen(sb), '月' + yen(sb / 12));
    money(box.querySelector('.ue-sd'), diff(sm - sb));
    var lm = document.getElementById('ue-lm'), lb = document.getElementById('ue-lb');
    if (lm) lm.textContent = '年' + yen(sm);
    if (lb) lb.textContent = '年' + yen(sb);
    var ln = document.getElementById('ue-lmn'), qn = document.getElementById('ue-qn');
    if (ln) ln.textContent = own ? '（型番を入れた家電はその機種の値、ほかは同じ大きさの機種の中央値）' : '（同じ大きさの機種の中央値）';
    if (qn) qn.hidden = !own;
  }

  // 今の型番の欄：<ジャンル>/kata.json（国の省エネデータの全掲載分。build_site.py の kata_data）を欄に触れたときだけ読み、
  // 選んだ機種の年間消費電力量で「今の機種」を計算する。探し方は static/kata.js と同じ。入れた型番は保存しない
  var MAX = 5, cache = {};
  function norm(s) { return s.normalize('NFKC').toUpperCase().replace(/[\s\-‐-―−－ー_\/・()（）]/g, ''); }
  function load(src) {
    if (!cache[src]) {
      cache[src] = fetch(src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
        // x = [メーカーの番号, 型番, 年間消費電力量, 区分の番号（なければ -1）, 掲載年, まとめた色違いの末尾の記号]
        return d.m.map(function (x) {
          var sf = x[5] ? x[5].split(' ') : [];
          return { maker: d.mk[x[0]], model: x[1], kwh: x[2], ci: x[3], y: x[4], cl: x[3] < 0 ? '' : d.c[x[3]], nb: norm(x[1]),
            ns: sf.length ? sf.map(function (f) { return norm(x[1] + f); }) : [norm(x[1])] };
        });
      }).catch(function () { delete cache[src]; return null; });
    }
    return cache[src];
  }
  function label(r) { return r.maker + ' ' + r.model + '：' + (r.cl ? r.cl + '・' : '') + '年' + r.kwh.toLocaleString('ja-JP') + 'kWh' + (r.y ? '（' + r.y + '年掲載）' : ''); }
  function find(tr) {
    var q = tr.querySelector('.ue-q'), list = tr.querySelector('.ue-list'), msg = tr.querySelector('.ue-qm'), s = norm(q.value);
    list.textContent = ''; msg.textContent = '';
    if (tr._own) { tr._own = null; draw(); }
    if (s.length < 3) return;
    load(q.dataset.src).then(function (rows) {
      if (norm(q.value) !== s) return;  // 読み込みのあいだに書き換えられた
      if (!rows) { msg.textContent = '型番の一覧を読み込めませんでした。'; return; }
      var ex = [], pre = [], mid = [];
      rows.forEach(function (r) {
        var b = 3;  // 0＝型番と同じ、1＝前が同じ、2＝途中に含む（色違いのどれかで）
        r.ns.forEach(function (n) { var i = n.indexOf(s); if (i >= 0) b = Math.min(b, n === s || r.nb === s ? 0 : i === 0 ? 1 : 2); });
        if (b < 3) [ex, pre, mid][b].push(r);
      });
      var hit = ex.concat(pre, mid);
      if (!hit.length) { msg.textContent = '見つかりませんでした（大きさで計算します）。'; return; }
      if (hit.length === 1 || ex.length === 1) { pick(tr, hit[0]); return; }
      msg.textContent = hit.length > MAX ? hit.length + '機種が当たりました。続けて入れると絞れます。' : '選んでください。';
      hit.slice(0, MAX).forEach(function (r) {
        var li = el('li'), b = el('button');
        b.type = 'button';
        b.appendChild(el('b', r.maker + ' ' + r.model));
        b.appendChild(el('span', (r.cl ? r.cl + '・' : '') + '年' + r.kwh.toLocaleString('ja-JP') + 'kWh' + (r.y ? '（' + r.y + '年掲載）' : ''), 'note'));
        b.addEventListener('click', function () { q.value = r.model; pick(tr, r); });
        li.appendChild(b);
        list.appendChild(li);
      });
    });
  }
  function pick(tr, r) {
    var g = D[tr.dataset.i], msg = tr.querySelector('.ue-qm'), sel = tr.querySelector('.ue-c'), k = tr.querySelector('.ue-k'), j = -1;
    tr.querySelector('.ue-list').textContent = '';
    g.c.forEach(function (c, i) { if (c.x === r.ci) j = i; });
    if (j >= 0) sel.value = j;
    if (k.value === '0') k.value = 1;
    tr._own = r;
    msg.textContent = label(r) + (j < 0 ? '。この大きさは価格のある機種が少ないため、総額1位は選んだ大きさで出しています' : '');
    // 選び直した大きさ・台数を change で知らせる（draw と、URLの # に条件を残す hash_state.js が受け取る）
    var ev;
    try { ev = new Event('change', { bubbles: true }); } catch (x) { ev = document.createEvent('Event'); ev.initEvent('change', true, false); }
    sel.dispatchEvent(ev);
  }
  rows.forEach(function (tr) {
    tr.querySelector('td.name .note').hidden = true;
    tr.querySelector('.ue-in').hidden = false;
    tr.querySelectorAll('select').forEach(function (s) { s.addEventListener('change', draw); });
    var q = tr.querySelector('.ue-q');
    if (q && window.fetch) {
      q.addEventListener('focus', function () { load(q.dataset.src); });
      q.addEventListener('input', function () { find(tr); });
    } else if (q) q.hidden = true;
  });
  if (any) {
    var s = document.getElementById('ue-saved'), c = box.querySelector('.ue-cond');
    if (s) s.hidden = false;
    if (c) c.hidden = true;
  }
  draw();
})();
