// 最近見た機種：機種ページを開いたときにブラウザ（localStorage）へ記録し、ほかのページにリンクを出す。外部には送らない
(function () {
  var box = document.getElementById('seen'), list = document.getElementById('seen-list');
  if (!box) return;
  var KEY = 'kc:seen', KEEP = 30, SHOW = 6, d = box.dataset, ID = /^[a-z0-9][a-z0-9_-]*$/i;

  function read() {
    try {
      var a = JSON.parse(localStorage.getItem(KEY) || '[]');
      return Array.isArray(a) ? a.filter(function (x) { return x && ID.test(x.g) && ID.test(x.s) && x.m; }) : [];
    } catch (e) { return []; }
  }
  function el(tag, text) { var e = document.createElement(tag); e.textContent = text || ''; return e; }

  function show() {
    var rows = read().filter(function (x) {
      return !(x.g === d.g && x.s === d.s) && (!d.only || x.g === d.only);
    }).slice(0, SHOW);
    list.textContent = '';
    rows.forEach(function (x) {
      var li = el('li'), a = el('a');
      a.href = d.root + x.g + '/models/' + x.s + '.html';
      a.appendChild(el('small', x.c));
      a.appendChild(el('b', (x.mk ? x.mk + ' ' : '') + x.m));
      li.appendChild(a);
      list.appendChild(li);
    });
    box.hidden = !rows.length;
  }

  if (d.s) {
    var all = read().filter(function (x) { return !(x.g === d.g && x.s === d.s); });
    all.unshift({ g: d.g, s: d.s, mk: d.mk, m: d.m, c: d.c });
    try { localStorage.setItem(KEY, JSON.stringify(all.slice(0, KEEP))); } catch (e) {}
  }
  document.getElementById('seen-x').addEventListener('click', function () {
    try { localStorage.removeItem(KEY); } catch (e) {}
    show();
  });
  show();
  window.addEventListener('pageshow', function (e) { if (e.persisted) show(); });  // 「戻る」で前の画面のまま出たとき
})();
