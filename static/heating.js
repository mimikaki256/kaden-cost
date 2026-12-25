/* 暖房の燃料代くらべ：単価・時間を変えたら表を計算し直す（計算は build_site.py の heating_tables と同じ） */
(function () {
  var D = window.HEATING;
  if (!D) return;
  var BANDS = D.bands;
  function median(a) { a = a.slice().sort(function (x, y) { return x - y; }); var n = a.length; return n ? (n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2) : null; }
  function pct(a, p) { a = a.slice().sort(function (x, y) { return x - y; }); if (!a.length) return null; var k = (a.length - 1) * p, f = Math.floor(k), c = Math.min(f + 1, a.length - 1); return a[f] + (a[c] - a[f]) * (k - f); }
  function get(id) { return parseFloat(document.getElementById(id).value); }
  function perHour(kind, r, P) {
    if (kind === "aircon") return r[1] / 1000 * P.elec;
    if (kind === "oil") return r[1] * P.kerosene + r[2] / 1000 * P.elec;
    var hv = kind === "lpg" ? D.heat_value.lpg : D.heat_value.citygas;
    var price = kind === "lpg" ? P.lpg : P.citygas;
    return r[1] * 3.6 / hv * price + r[2] / 1000 * P.elec;
  }
  function src(kind) { return kind === "lpg" || kind === "citygas" ? D.gas : D[kind]; }
  function fmt(n, d) { return n == null ? "—" : n.toLocaleString("ja-JP", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function update() {
    var P = { elec: get("p-elec"), kerosene: get("p-kerosene"), citygas: get("p-citygas"), lpg: get("p-lpg") };
    var hours = get("p-hours"), days = get("p-days");
    for (var k in P) if (!(P[k] > 0)) return;
    var rows = [];
    D.kinds.forEach(function (kd) {
      var v = src(kd.id).map(function (r) { return perHour(kd.id, r, P) / r[0]; });
      rows.push({ id: kd.id, med: median(v), lo: pct(v, 0.1), hi: pct(v, 0.9) });
    });
    rows.sort(function (a, b) { return a.med - b.med; });
    var tb = document.getElementById("heat-rank");
    var top = Math.max.apply(null, rows.map(function (r) { return r.med; }));
    rows.forEach(function (r, i) {
      var tr = tb.querySelector('tr[data-kind="' + r.id + '"]');
      tr.querySelector(".no").innerHTML = '<span data-r="' + (i + 1) + '">' + (i + 1) + "</span>";
      tr.querySelector(".med").textContent = fmt(r.med, 1);
      var hx = tr.querySelector(".hx"), bar = tr.querySelector(".hbar i");
      if (hx) hx.textContent = i ? "1位の" + fmt(r.med / rows[0].med, 1) + "倍" : "いちばん安い";
      if (bar) bar.style.width = Math.round(r.med / top * 1000) / 10 + "%";
      tr.querySelector(".rng").textContent = fmt(r.lo, 1) + "〜" + fmt(r.hi, 1);
      tb.appendChild(tr);
    });
    BANDS.forEach(function (b) {
      var low = null, lowM = Infinity, have = 0;
      D.kinds.forEach(function (kd) {
        var v = src(kd.id).filter(function (r) { return r[0] >= b.min && r[0] <= b.max; })
          .map(function (r) { return perHour(kd.id, r, P); });
        var m = median(v);
        var cell = document.querySelector('[data-band="' + b.id + '"][data-k="' + kd.id + '"]');
        if (cell) cell.innerHTML = m == null ? "—" : fmt(m, 1) + "円<small>月" + fmt(m * hours * days) + "円</small>";
        if (m != null) { have++; if (m < lowM) { lowM = m; low = cell; } }
      });
      // その出力でいちばん安い燃料（2種類以上の値があるときだけ。build_site.py の heating_tables の low と同じ）
      document.querySelectorAll('[data-band="' + b.id + '"]').forEach(function (c) { c.classList.toggle("low", have >= 2 && c === low); });
    });
    document.querySelectorAll(".js-hours").forEach(function (e) { e.textContent = hours; });
    document.querySelectorAll(".js-days").forEach(function (e) { e.textContent = days; });
  }
  document.querySelectorAll(".heat-inputs input").forEach(function (el) { el.addEventListener("input", update); });
  // ほかのページで保存した電気料金単価（kc:rate）・ガス料金単価（kc:gas、ガステーブルと同じ都市ガスの円/m³）を初めの値にする。保存はしない
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  var used = [];
  [["kc:rate", "p-elec", "電気", "円/kWh", 100], ["kc:gas", "p-citygas", "都市ガス", "円/m³", 2000]].forEach(function (x) {
    var inp = document.getElementById(x[1]), v = parseFloat(read(x[0]));
    if (!inp || !(v > 0 && v <= x[4]) || v === parseFloat(inp.value)) return;
    used.push(x[2] + v + x[3] + "（初期値は" + inp.value + x[3] + "）");
    inp.value = v;
  });
  if (used.length) {
    var p = document.createElement("p"), lead = document.querySelector("section.lead");
    p.className = "saved";
    p.textContent = "ほかのページで保存した単価（" + used.join("・") + "）で計算中。下の欄で変えられます";
    if (lead) lead.appendChild(p);
    update();
  }
})();
