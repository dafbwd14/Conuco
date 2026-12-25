




(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };

  ConucoWidgets.register("incident-timeline", {
    render: function (el, data, ctx) {
      var core = ConucoWidgets.core, now = Date.now();
      var items = arr((data.incidents || {}).items);
      var fromRegister = false;
      if (!items.length) {
        var rows = Array.isArray(data.register) ? data.register : arr((data.register || {}).rows);
        items = rows.filter(function (r) { return /FAIL|BLOCKED|INCIDENT|BROKE/i.test(String(F(r, "status") || "") + " " + String(F(r, "item") || "")); })
          .map(function (r) { return { at: F(r, "due"), title: (F(r, "id") || "") + ": " + String(F(r, "item") || "").slice(0, 160), card: F(r, "card"), severity: /FAIL/i.test(F(r, "status") || "") ? "red" : "amber" }; });
        fromRegister = items.length > 0;
      }
      if (!items.length) { el.innerHTML = '<div class="w-empty">No incidents recorded.</div>'; return; }
      var groups = core.groupIncidents(items, now);
      var week = groups.reduce(function (s, g) { return s + g.week; }, 0), last7 = groups.reduce(function (s, g) { return s + g.last7; }, 0);
      var recent = groups.filter(function (g) { return g.last7 > 0; }), older = groups.filter(function (g) { return !g.last7; });
      var kpi = function (n, l, warn) { return '<div class="ds-kpi' + (warn ? " warn" : "") + '"><span class="k-l">' + l + '</span><span class="k-v">' + n + "</span></div>"; };
      var head = '<div class="ds-kpis">' + kpi(week, "this week", week > 0) + kpi(last7, "last 7 days", last7 > 0) + kpi(groups.length, "types", false) + "</div>";
      var body = '<table class="w-table it-groups"><thead><tr><th>Type</th><th class="it-n">This week</th><th class="it-n">7 days</th><th>Latest</th></tr></thead><tbody>' +
        recent.map(function (g) {
          var red = g.items.some(function (i) { return i.severity === "red" && !i.resolved_at; });
          var st = g.week ? (red ? "red" : "amber") : "grey";
          var spec = { kind: "Incidents", title: g.type, state: st, badges: [g.week + " this week", g.last7 + " in 7 days", g.total + " on file"],
            table: { head: ["When", "Title", "Card", "Resolved"], rows: g.items.slice(0, 60).map(function (i) { return [core.when(i.at, now), i.title, i.card || "", i.resolved_at ? core.when(i.resolved_at, now) || i.resolved_at : "open"]; }) },
            lists: [["Lessons produced", [].concat.apply([], g.items.map(function (i) { return arr(i.lessons); }))], ["Rules produced", [].concat.apply([], g.items.map(function (i) { return arr(i.rules); }))]],
            cards: g.cards.filter(function (c) { return /^TKT-\d+$/.test(c); }).slice(0, 10),
            note: fromRegister ? "From the task register." : "From board/incidents on the NAS. Times are local." };
          return '<tr class="it-row"' + dt(spec) + '><td><span class="w-dot w-' + st + '"></span>' + esc(g.type) + "</td>" +
            '<td class="it-n">' + (g.week || '<span class="w-muted">0</span>') + '</td><td class="it-n">' + (g.last7 || '<span class="w-muted">0</span>') + "</td>" +
            '<td class="w-muted">' + esc(core.when(g.latest, now) || "no time") + "</td></tr>";
        }).join("") + (older.length ? '<tr class="it-row"' + dt({ kind: "Incidents", title: "Older incident types", sub: "None in the last 7 days",
          table: { head: ["Type", "On file", "Latest"], rows: older.map(function (g) { return [g.type, g.total, core.when(g.latest, now)]; }) } }) +
          '><td class="w-muted"><span class="w-dot w-grey"></span>' + older.length + ' older types, none in the last 7 days</td><td class="it-n w-muted">0</td><td class="it-n w-muted">0</td><td class="w-muted">' +
          esc(core.when(older[0].latest, now)) + "</td></tr>" : "") + "</tbody></table>";
      el.innerHTML = (fromRegister ? '<div class="w-muted">From the task register until the incident feed is installed.</div>' : "") + head + body +
        '<div class="w-foot">' + "Click a type for its incidents.</div>";
    }
  });
})();
