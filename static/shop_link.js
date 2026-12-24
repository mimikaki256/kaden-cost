// 機種を選ぶ計算ツール（部屋の広さ・人数・寸法などから選ぶページ）の表の機種名の横に「Yahoo!で見る」を付ける。
// SHOP = {yp: リンクの共通の頭, g: {ジャンル: {slug: 残り}}}（build_site.py の tool_shops）。
// 表は各ページの JS が描き直すので、tbody の変化を見て付け直す。順位・並びは変えない（ランキングの行の yh と同じ形）
(function () {
  var S = window.SHOP;
  if (!S || !S.g) return;
  var RE = /(?:^|\/)([a-z0-9_-]+)\/models\/([^\/?#]+)\.html$/i;
  function deco(root) {
    var as = root.querySelectorAll('td.name > a[href*="/models/"]');
    for (var i = 0; i < as.length; i++) {
      var a = as[i], td = a.parentNode;
      if (td.querySelector('.yh')) continue;
      var m = RE.exec(a.getAttribute('href') || ''), d = m && S.g[m[1]], s = d && d[m[2]];
      if (!s) continue;
      var y = document.createElement('a');
      y.className = 'amzmini yh'; y.textContent = 'Yahoo!';
      y.href = S.yp + s; y.rel = 'sponsored nofollow noopener'; y.target = '_blank';
      y.setAttribute('aria-label', 'Yahoo!ショッピングで見る');
      td.appendChild(document.createTextNode(' '));
      td.appendChild(y);
    }
  }
  var bodies = document.querySelectorAll('main table tbody');
  for (var i = 0; i < bodies.length; i++) {
    deco(bodies[i]);
    if (window.MutationObserver) new MutationObserver((function (b) { return function () { deco(b); }; })(bodies[i])).observe(bodies[i], { childList: true, subtree: true });
  }
})();
