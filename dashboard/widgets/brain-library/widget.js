
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-library", {
    render: function (el, data, ctx) {

      var l = data.brain_rd && data.brain_rd.library, b = data.brain || {};
      if (!l) { return none(el, "Library model"); }
      var cls = arr(b.classes);
      el.innerHTML = '<table class="w-table">' + arr(l.layers).map(function (x) { return "<tr" + dt({ kind: "Library model", title: x[0], text: [["What it is", x[1]]], note: "From the Second Brain R&D brief, panel 06." }) + '><td class="lb-k">' + esc(x[0]) + "</td><td>" + esc(x[1]) + "</td></tr>"; }).join("") + "</table>" +
        '<div class="w-sub">Classes</div>' +
        (cls.length ? '<table class="w-table">' + cls.map(function (c) { return "<tr" + dt({ kind: "Library class", id: c.call, title: c.name, stats: [[c.notes, "notes"]] }) + '><td class="w-mono">' + esc(c.call) + "</td><td>" + esc(c.name) + '</td><td class="w-mono">' + esc(c.notes) + "</td></tr>"; }).join("") + "</table>"
          : '<div class="w-muted">Class list pending (A44, MacBook indexing). Counts appear here once CATALOG.md carries call numbers.</div>') +
        '<div class="w-foot w-mono">' + esc(l.example) + "</div>";
    }
  });
})();
