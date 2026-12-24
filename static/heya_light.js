// 部屋の広さからシーリングライトを選ぶページ：畳数を選ぶと、目安の表（rows）の行の明るさの下限以上の機種を総額の安い順に並べる
// HEYA_L（build_site.py の heya_l_data）はページ側で定義する。m: [slug, メーカーの番号, 型番, 全光束 lm, 調色（1＝できる）, 本体価格, 年間消費電力量, 取り替えの目安]
// rows: [畳数, 明るさの下限 lm, 標準の明るさ lm, 表示の文字]。単価・年数はほかのページで保存した値（recalc.js と同じキー）
// h0: 年間消費電力量のもとの年間点灯時間。1日の点灯の欄（値＝年間の点灯時間）を変えると電力量をその比で計算する（W×時間なので比例）
(function () {
  var D = window.HEYA_L, box = document.getElementById('heya-l');
  if (!D || !box) return;
  var ROWS = 5; // build_site.py の NINZU_ROWS と同じ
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
  var rate = saved('kc:rate', D.r), years = saved('kc:years:' + D.id, D.y, true);
  var sel = box.querySelector('.hl-t'), ton = box.querySelector('.hl-c'), hrs = box.querySelector('.hl-h'),
      ans = box.querySelector('.hl-ans'), sub = box.querySelector('.hl-sub'), out = box.querySelector('.hl-out'),
      head = box.querySelectorAll('thead th');
  function td(tr, label, text, small, bold) {
    var c = el('td', null, 'r');
    c.setAttribute('data-l', label);
    if (bold) c.appendChild(el('b', text)); else c.appendChild(document.createTextNode(text));
    if (small) { c.appendChild(el('br')); c.appendChild(el('span', small, 'note')); }
    tr.appendChild(c);
  }
  function draw() {
    var t = parseFloat(sel.value), tn = ton.value === '1', row = null,
        hv = hrs ? parseFloat(hrs.value) : NaN, f = D.h0 && isFinite(hv) && hv !== D.h0 ? hv / D.h0 : 1;
    D.rows.forEach(function (r) { if (r[0] === t) row = r; });
    out.textContent = '';
    head[3].textContent = years + '年総額';
    if (!row) return;
    var lo = row[1];
    ans.textContent = t + '畳なら' + lo.toLocaleString('ja-JP') + 'lm以上';
    // 計算の順番は build_site.py と同じ（電力量×単価）
    var xs = D.m.filter(function (m) { return m[3] >= lo && (!tn || m[4]); }).map(function (m) {
      var a = (f === 1 ? m[6] : m[6] * f) * rate;
      return { m: m, a: a, t: m[5] + a * years };
    }).sort(function (a, b) { return a.t - b.t; });
    var kind = tn ? '調色できる' : '';
    if (!xs.length) { sub.textContent = 'この明るさ以上の' + kind + '価格のある機種がありません'; return; }
    sub.textContent = 'この明るさ以上の' + kind + '機種を、総額の安い順に';
    if (f !== 1) sub.textContent += '（1日' + Math.round(hv / 365 * 10) / 10 + '時間点灯で計算）';
    xs.slice(0, ROWS).forEach(function (b, n) {
      var m = b.m, tr = el('tr'), nm = el('td', null, 'name'), a = el('a'), mk = el('span', null, 'mk');
      mk.appendChild(el('span', String(n + 1), 'sz-no')); mk.appendChild(document.createTextNode(' ' + D.mk[m[1]]));
      a.href = D.id + '/models/' + m[0] + '.html';
      a.appendChild(mk); a.appendChild(document.createTextNode(' ' + m[2]));
      nm.appendChild(a);
      nm.appendChild(document.createTextNode(' '));
      nm.appendChild(el('span', m[3].toLocaleString('ja-JP') + 'lm・' + m[7] + (m[4] ? '・調色' : ''), 'note'));
      tr.appendChild(nm);
      td(tr, '本体最安値', yen(m[5]));
      td(tr, '年間の電気代', yen(b.a), '月 ' + yen(b.a / 12));
      td(tr, years + '年総額', yen(b.t), null, true);
      out.appendChild(tr);
    });
  }
  box.querySelector('.sz-sel').hidden = false;
  sel.addEventListener('change', draw);
  ton.addEventListener('change', draw);
  if (hrs) hrs.addEventListener('change', draw);
  if (any) { var s = document.getElementById('hl-saved'); if (s) s.hidden = false; draw(); }
})();
