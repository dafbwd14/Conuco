




(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var mb = function (b) { b = +b || 0; return b >= 1073741824 ? (b / 1073741824).toFixed(1) + " GB" : Math.round(b / 1048576) + " MB"; };
  var cores = function (c) { c = +c || 0; return c >= 0.1 ? c.toFixed(2) : (c * 1000).toFixed(0) + " m"; };
  var short = function (n) { return String(n || "").replace(/^conuco-/, "").replace(/-1$/, ""); };

  function chart(hist, fmt, core) {
    if (!hist.length || !arr(hist[0].points).length) { return '<div class="w-muted">No history yet.</div>'; }
    var pts = hist[0].points, t0 = pts[0][0], t1 = pts[pts.length - 1][0] || t0 + 1, mx = 0;
    hist.forEach(function (h) { arr(h.points).forEach(function (p) { mx = Math.max(mx, +p[1] || 0); }); });
    mx = mx || 1;
    var W = 600, H = 150, x = function (t) { return 40 + (W - 50) * (t - t0) / ((t1 - t0) || 1); }, y = function (v) { return 10 + (H - 30) * (1 - v / mx); };
    var grid = [0, 0.5, 1].map(function (f) { var yy = y(mx * f); return '<line x1="40" x2="' + (W - 10) + '" y1="' + yy + '" y2="' + yy + '" style="stroke:' + core.chart("grid") + '" stroke-width="1"/>' +
      '<text x="36" y="' + (yy + 3) + '" text-anchor="end" class="ct-axis">' + esc(fmt(mx * f)) + "</text>"; }).join("");
    var lines = hist.map(function (h, i) {
      var col = h.name === "other" ? core.chart("none") : core.color("", i);
      return '<polyline fill="none" stroke-width="' + (i === 0 ? 2 : 1.4) + '" style="stroke:' + col + '" points="' + arr(h.points).map(function (p) { return x(p[0]).toFixed(1) + "," + y(+p[1] || 0).toFixed(1); }).join(" ") + '"/>';
    }).join("");
    var lab = function (t) { return new Date(t * 1000).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }); };
    return '<svg class="ct-chart" viewBox="0 0 ' + W + " " + H + '">' + grid + lines + '<text x="40" y="' + (H - 4) + '" class="ct-axis">' + esc(lab(t0)) + '</text><text x="' + (W - 10) + '" y="' + (H - 4) + '" text-anchor="end" class="ct-axis">' + esc(lab(t1)) + "</text></svg>" +
      '<div class="ct-leg">' + hist.map(function (h, i) { return '<span><span class="ct-sw" style="background:' + (h.name === "other" ? core.chart("none") : core.color("", i)) + '"></span>' + esc(short(h.name)) + "</span>"; }).join("") + "</div>";
  }

  ConucoWidgets.register("container-top", {
    render: function (el, data) {
      var c = data.containers || {}, core = ConucoWidgets.core, rows = arr(c.rows), now = Date.now();
      if (!rows.length) { el.innerHTML = '<div class="w-empty">' + esc(c.detail || "No container numbers yet.") + "</div>"; return; }
      var by = {}; rows.forEach(function (r) { by[r.name] = r; });
      var shown = arr(c.shown).map(function (n) { return by[n]; }).filter(Boolean);
      var maxCpu = Math.max.apply(null, rows.map(function (r) { return +r.cpu || 0; }).concat([0.001]));
      var a = core.age(c.at, now, 300), th = c.thresholds || {};
      var full = { kind: "Containers", title: "Every container now", state: c.state, facts: [["Thresholds", "CPU " + th.cpu_cores + " cores, memory " + Math.round(100 * (th.mem_share || 0)) + "% of the VM"], ["VM memory", mb(c.mem_total_bytes)], ["Read", a.text]],
        table: { head: ["Container", "CPU (cores)", "Memory", "Share of VM"], rows: rows.map(function (r) { return [r.name, cores(r.cpu), mb(r.mem_bytes), r.mem_share == null ? "" : Math.round(1000 * r.mem_share) / 10 + "%"]; }) }, note: c.note || "" };
      var body = '<table class="ct-t"><thead><tr><th>Top by CPU' + (arr(c.over).length ? ", and over a threshold" : "") + '</th><th class="ct-n">CPU</th><th class="ct-n">Memory</th></tr></thead><tbody>' +
        shown.map(function (r) {
          return '<tr class="' + (r.over ? "ct-over" : "") + '"' + dt({ kind: "Container", title: r.name, state: r.over ? "amber" : "green", facts: [["CPU", cores(r.cpu) + " cores (5-minute average)"], ["Memory", mb(r.mem_bytes)], ["Share of VM memory", r.mem_share == null ? "" : Math.round(1000 * r.mem_share) / 10 + "%"], ["Over a threshold", r.over ? "yes" : "no"]], note: c.note || "" }) + ">" +
            '<td class="ct-name">' + esc(short(r.name)) + '<div class="ct-bar"><span style="width:' + (100 * (+r.cpu || 0) / maxCpu).toFixed(1) + '%"></span></div></td><td class="ct-n">' + esc(cores(r.cpu)) + '</td><td class="ct-n">' + esc(mb(r.mem_bytes)) + "</td></tr>";
        }).join("") + "</tbody></table>";
      var open = el._ctChart === true;
      el.innerHTML = '<div class="ds-kpis"><div class="ds-kpi' + (c.state === "amber" ? " warn" : "") + '"><span class="k-l">over a threshold</span><span class="k-v">' + arr(c.over).length + "</span></div>" +
        '<div class="ds-kpi"' + dt(full) + ' tabindex="0"><span class="k-l">containers running</span><span class="k-v">' + rows.length + "</span></div></div>" + body +
        '<div class="ct-foot"><button type="button" data-ct="1">' + (open ? "Hide chart" : "Show chart") + '</button><span>CPU, last 3 hours, top 5 and other</span><span class="' + (a.stale ? "w-amber-t" : "") + '">Read ' + esc(a.text) + "</span></div>" +
        (open ? chart(arr(c.cpu_hist), cores, core) : "");
      var b = el.querySelector("[data-ct]");
      if (b) { b.onclick = function (ev) { ev.stopPropagation(); el._ctChart = !open; ConucoWidgets.reg["container-top"].render(el, data); }; }
    }
  });
})();
