

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };
  var ROADMAP = "";

  ConucoWidgets.register("where-what", {
    render: function (el, data, ctx) {
      var rows = Array.isArray(data.register) ? data.register : arr((data.register || {}).rows);
      var open = rows.filter(function (r) { return !/^DONE/i.test(String(F(r, "status") || "")); });
      var by = { "home server": [], MacBook: [], Owner: [] };
      open.forEach(function (r) { var m = String(F(r, "machine") || "Other"); (by[m] || (by[m] = [])).push(r); });
      el.innerHTML = '<div class="ww-cols">' + Object.keys(by).map(function (m) {
        return '<div class="ww-col"><div class="w-sub">' + esc(m) + " (" + by[m].length + ")</div>" + by[m].slice(0, 12).map(function (r) {
          var st = String(F(r, "status") || "");
          var dot = /BLOCK|FAIL/i.test(st) ? "red" : /WAIT|OPEN/i.test(st) ? "amber" : "green";
          return '<div class="ww-item" data-register="' + esc(F(r, "id")) + '"><span class="w-dot w-' + dot + '"></span>' + esc(F(r, "id")) + " " + esc(String(F(r, "item") || "").slice(0, 110)) + "</div>";
        }).join("") + "</div>";
      }).join("") + "</div>" +
        '<button type="button" class="ww-btn">Open the roadmap</button>';
      var btn = el.querySelector(".ww-btn");
      if (btn) btn.onclick = function () { if (ctx && ctx.open) ctx.open(ROADMAP); };
    }
  });
})();
