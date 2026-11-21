





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel

  ConucoWidgets.register("metrics-grafana", {
    render: function (el, data, ctx) {
      var compact = !!(ctx && ctx.compact);
      var m = data.metrics || {};
      var g = m.grafana || {}, p = m.prometheus || {};
      var st = m.state || "grey";
      var host = (typeof location !== "undefined" && location && location.hostname) || "";
      var local = host === "127.0.0.1" || host === "localhost" || host === "";
      var base = local ? (m.local_base || "") : (m.lan_port ? "https://" + host + ":" + m.lan_port : "");
      var panels = (m.panels || []).slice(0, compact ? 4 : undefined);
      var groups = compact ? [] : (m.groups || []);
      var key = [compact, st, m.detail, base, g.up, m.dashboard, panels.map(function (x) { return x.id + ":" + x.w; }).join(","),
        groups.map(function (gr) { return gr.dashboard + ":" + (gr.panels || []).map(function (x) { return x.id; }).join("."); }).join(",")].join("|");
      if (el.__mgKey === key && el.innerHTML) { return; }
      el.__mgKey = key;
      var facts = [["State", st], ["Detail", m.detail || "no data"], ["Grafana", g.up ? "up " + (g.version || "") : "not answering"],
        ["Prometheus", p.up ? "up" : "not answering"]].concat((p.targets || []).map(function (t) { return ["Target " + t.job, t.health]; }));
      var head = '<div class="mg-head"' + dt({ kind: "Metrics", title: "Metrics stack", state: st, facts: facts,
        note: "Grafana and Prometheus run in containers on this machine. Node and container numbers describe the container VM, not the Mac itself." }) +
        '><span class="w-dot w-' + esc(st) + '"></span><b>Metrics</b><span class="w-muted">' + esc(m.detail || "no data") + "</span>" +
        (g.up && base ? '<a class="mg-open" href="' + esc(base + "/d/" + (m.dashboard || "") + "/shop?orgId=1&kiosk") + '" target="_blank" rel="noopener noreferrer">Open in Grafana</a>' : "") + "</div>";
      if (!g.up || !base) {
        el.innerHTML = head + '<div class="mg-off">' + esc(!g.up ? "Grafana is not answering on this machine. The charts on the other cards are unchanged and stay in use."
          : "Panels are shown on this machine and on the home-network view when the LAN view is on.") + "</div>";
        return;
      }
      var frames = function (uid, slug, list, range, refresh) {
        return '<div class="mg-grid">' + list.map(function (x) {
          var src = base + "/d-solo/" + encodeURIComponent(uid || "") + "/" + slug + "?orgId=1&panelId=" + encodeURIComponent(x.id) +
            "&theme=dark&refresh=" + refresh + "&from=" + encodeURIComponent(range) + "&to=now&kiosk";
          return '<div class="mg-p mg-w' + (x.w === 12 ? 12 : 6) + '"><iframe title="' + esc(x.title) + '" loading="lazy" referrerpolicy="no-referrer" src="' + esc(src) + '"></iframe></div>';
        }).join("") + "</div>";
      };

      var extra = groups.map(function (gr) {
        var list = gr.panels || [];
        if (!list.length) { return ""; }
        return '<div class="mg-sub"' + dt({ kind: "Metrics", title: gr.title, facts: [["Dashboard", gr.dashboard], ["Panels", list.length], ["Range", gr.range]].concat(list.map(function (x) { return ["Panel " + x.id, x.title]; })), note: gr.note || "" }) +
          "><b>" + esc(gr.title) + '</b><span class="w-muted">' + esc(gr.note || "") + '</span><a class="mg-open" href="' +
          esc(base + "/d/" + gr.dashboard + "/" + gr.slug + "?orgId=1&kiosk") + '" target="_blank" rel="noopener noreferrer">Open in Grafana</a></div>' +
          frames(gr.dashboard, gr.slug, list, gr.range || "now-7d", "1m");
      }).join("");
      el.innerHTML = head + frames(m.dashboard, "shop", panels, "now-3h", "30s") + extra;
    }
  });
})();
