

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };

  ConucoWidgets.register("incident-timeline", {
    render: function (el, data, ctx) {
      var items = arr((data.incidents || {}).items);
      var fromRegister = false;
      if (!items.length) {
        var rows = Array.isArray(data.register) ? data.register : arr((data.register || {}).rows);
        items = rows.filter(function (r) { return /FAIL|BLOCKED|INCIDENT|BROKE/i.test(String(F(r, "status") || "") + " " + String(F(r, "item") || "")); })
          .map(function (r) { return { at: F(r, "due"), title: (F(r, "id") || "") + ": " + String(F(r, "item") || "").slice(0, 160), card: F(r, "card"), severity: /FAIL/i.test(F(r, "status") || "") ? "red" : "amber" }; });
        fromRegister = items.length > 0;
      }
      if (!items.length) { el.innerHTML = '<div class="w-empty">No incidents recorded.</div>'; return; }
      items.sort(function (a, b) { return String(b.at || "").localeCompare(String(a.at || "")); });
      el.innerHTML = (fromRegister ? '<div class="w-muted">From the task register until the incident feed is installed.</div>' : "") +
        '<ol class="it-list">' + items.slice(0, 40).map(function (i) {
          var st = i.resolved_at ? "green" : (i.severity === "red" ? "red" : "amber");
          var spec = { kind: "Incident", title: i.title, state: st, badges: [i.resolved_at ? "resolved " + i.resolved_at : "open", i.severity],
            facts: [["When", i.at], ["Severity", i.severity], ["Resolved", i.resolved_at], ["Card", i.card]],
            lists: [["Lessons produced", arr(i.lessons)], ["Rules produced", arr(i.rules)]], cards: i.card && /^TKT-\d+$/.test(i.card) ? [i.card] : [],
            note: fromRegister ? "From the task register." : "From board/incidents on the NAS." };
          return '<li class="it-item"' + dt(spec) + '><span class="w-dot w-' + st + '"></span><span class="it-at">' + esc(i.at || "") + "</span> " + esc(i.title) +
            (i.card ? ' <span class="w-muted">' + esc(i.card) + "</span>" : "") +
            (arr(i.lessons).length || arr(i.rules).length ? '<div class="w-muted">Produced: ' + arr(i.lessons).map(esc).concat(arr(i.rules).map(esc)).join(", ") + "</div>" : "") + "</li>";
        }).join("") + "</ol>";
    }
  });
})();
