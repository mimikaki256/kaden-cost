// 部屋ごとのエアコンと照明のページ：部屋ごとに畳数を選ぶと、エアコン（足りる冷房能力のいちばん小さい帯）と照明（目安の明るさ以上）の
// 総額1位を部屋ごとに並べて合計する。HEYA・HEYA_L は部屋の広さからエアコン・照明のページと同じデータ（build_site.py の heya_data・
// heya_l_data。中身は static/heya.js・heya_light.js の説明）。選び方は build_site.py の madori_pick と同じ。単価・年数は保存した値
(function () {
  var A = window.HEYA, L = window.HEYA_L, box = document.getElementById('madori');
  if (!A || !L || !box) return;
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var any = false;
  function saved(k, def, int) {
    var v = read(k), n = v == null || v === '' ? NaN : int ? parseInt(v, 10) : parseFloat(v);
    if (isFinite(n) && n > 0) { any = true; return n; }
    return def;
  }
  // 丸めは Python の round と同じ（.5 は偶数へ。recalc.js の rnd と同じ）
  function rnd(n) { var f = Math.floor(n), d = n - f; return d > 0.5 || (d === 0.5 && f % 2) ? f + 1 : f; }
  function yen(n) { return rnd(n).toLocaleString('ja-JP') + '円'; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var rate = saved(A.rk || 'kc:rate', A.r), ya = saved('kc:years:' + A.id, A.y, true), yl = saved('kc:years:' + L.id, L.y, true);
  var rs = box.querySelectorAll('.md-r'), kind = box.querySelector('.md-k'), ans = box.querySelector('.md-ans'),
      sub = box.querySelector('.md-sub'), out = box.querySelector('.md-out'), cheap = box.querySelector('.md-cheap');
  function best(xs, c) {
    var b = null;
    xs.forEach(function (x) {
      if (!b || (c ? x.p < b.p || (x.p === b.p && x.t < b.t) : x.t < b.t)) b = x;
    });
    return b;
  }
  // t 畳の部屋の [エアコン, 照明]（総額1位。c なら本体最安）。なければ null
  function pick(t, c) {
    var ac = [], i0 = Infinity, lt = [], row = null;
    A.m.forEach(function (m) {
      var tier = A.t[m[7]];
      if (!m[5] || (tier[1] != null && tier[1] < t)) return;
      var a = m[5] * rate;
      ac.push({ m: m, a: a, t: m[4] + a * ya, p: m[4], i: m[7] });
      if (m[7] < i0) i0 = m[7];
    });
    ac = ac.filter(function (x) { return x.i === i0; });
    L.rows.forEach(function (r) { if (r[0] === t) row = r; });
    if (row) L.m.forEach(function (m) {
      if (m[3] < row[1]) return;
      var a = m[6] * rate;
      lt.push({ m: m, a: a, t: m[5] + a * yl, p: m[5] });
    });
    return [best(ac, c), best(lt, c)];
  }
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var k = +kind.value, s = { p: 0, a: 0, t: 0, cp: 0, ct: 0 }, n = 0, rows = 0;
    out.textContent = '';
    cheap.textContent = '';
    Array.prototype.forEach.call(rs, function (sel, ri) {
      var t = parseFloat(sel.value);
      if (!(t > 0)) return;
      n++;
      var b = pick(t, false), c = pick(t, true);
      [0, 1].forEach(function (j) {
        if ((k === 1 && j === 1) || (k === 2 && j === 0) || !b[j]) return;
        var x = b[j], m = x.m, D = j ? L : A, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk'),
            tier = j ? null : A.t[m[7]], y = j ? yl : ya;
        mk.appendChild(el('span', String(ri + 1), 'sz-no'));
        mk.appendChild(document.createTextNode(' ' + t + '畳の' + (j ? '照明' : 'エアコン')));
        a.href = D.id + '/models/' + m[0] + '.html';
        a.appendChild(mk); a.appendChild(document.createTextNode(' ' + D.mk[m[1]] + ' ' + m[2]));
        nm.appendChild(a);
        nm.appendChild(document.createTextNode(' '));
        nm.appendChild(el('span', j ? m[3].toLocaleString('ja-JP') + 'lm・' + m[7] : tier[2] + (tier[1] != null ? '・' + tier[1] + '畳の目安' : ''), 'note'));
        tr.appendChild(nm);
        td(tr, '本体最安値', yen(x.p));
        td(tr, '年間の電気代', yen(x.a), '月 ' + yen(x.a / 12));
        td(tr, '総額', yen(x.t), y + '年', true);
        out.appendChild(tr);
        s.p += x.p; s.a += x.a; s.t += x.t; s.cp += c[j].p; s.ct += c[j].t;
        rows++;
      });
    });
    if (!rows) {
      ans.textContent = n ? '選んだ広さに足りる価格のある機種がありません' : '部屋の広さを選んでください';
      sub.textContent = '';
      return;
    }
    ans.textContent = '本体' + yen(s.p) + '・電気代 年' + yen(s.a) + '（月' + yen(s.a / 12) + '）・総額' + yen(s.t);
    sub.textContent = n + '部屋ごとに、足りる大きさの価格のある機種の総額1位';
    if (rnd(s.ct) > rnd(s.t)) {
      cheap.appendChild(document.createTextNode('本体最安の機種だけで選ぶと、本体は' + yen(s.p - s.cp) + '安いが総額は'));
      cheap.appendChild(el('strong', yen(s.ct - s.t) + '高い'));
      cheap.appendChild(document.createTextNode('。'));
    }
  }
  box.querySelector('.sz-sel').hidden = false;
  Array.prototype.forEach.call(rs, function (sel) { sel.addEventListener('change', draw); });
  kind.addEventListener('change', draw);
  if (any) { var e = document.getElementById('md-saved'); if (e) e.hidden = false; draw(); }
})();
