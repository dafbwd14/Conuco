
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-takeaways", {
    render: function (el, data, ctx) {

      var t = data.brain_rd && data.brain_rd.takeaways;
      if (!t) { return none(el, "Takeaways"); }
      el.innerHTML = '<div class="w-grid tk-grid">' + arr(t).map(function (x, i) {
        var st = String(x[3] || ""), dot = /live|built|saved/i.test(st) ? "w-green" : /not started/i.test(st) ? "w-grey" : "w-amber";
        return '<div class="w-box"' + dt({ kind: "Brain v2 move", id: String(i + 1), title: x[0], state: dot.replace("w-", ""), badges: [x[1], st].filter(Boolean), text: [["What to do", x[2]]], note: "From the Second Brain R&D brief, panel 07." }) + '><div class="tk-h"><span class="tk-n">' + (i + 1) + '</span><span class="w-tag">' + esc(x[1]) + '</span></div><div class="w-sub">' + esc(x[0]) + '</div><div class="w-muted">' + esc(x[2]) + '</div><div class="tk-st"><span class="w-dot ' + dot + '"></span>' + esc(st) + "</div></div>";
      }).join("") + "</div>";
    }
  });
})();
