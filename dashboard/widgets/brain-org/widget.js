
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-org", {
    render: function (el, data, ctx) {

      var o = data.brain_rd && data.brain_rd.org;
      if (!o) { return none(el, "Org pattern"); }
      el.innerHTML = '<div class="w-grid og-files">' + arr(o.files).map(function (f) { return '<div class="w-box"' + dt({ kind: "Org brain file type", title: f[0], text: [["What it holds", f[1]], ["Pattern notes", o.notes]], link: o.cite ? ["Source", o.cite] : null }) + '><div class="w-sub">' + esc(f[0]) + '</div><span class="w-muted">' + esc(f[1]) + "</span></div>"; }).join("") + "</div>" +
        '<div class="og-loop">' + arr(o.loop).map(function (s, k) { return '<span class="w-tag"' + dt({ kind: "Correction loop step", id: (k + 1) + " of " + arr(o.loop).length, title: s, lists: [["The whole loop", arr(o.loop)]], text: [["Pattern notes", o.notes]] }) + ">" + esc(s) + "</span>"; }).join(' <span class="w-muted">&rarr;</span> ') + ' <span class="w-muted">&#8634; test added</span></div>' +
        '<div class="w-foot">' + esc(o.notes) + ' <button type="button" class="w-link">Source</button></div>';
      var b = el.querySelector(".w-link"); if (b) { b.onclick = function () { if (ctx && ctx.open) { ctx.open(o.cite); } }; }
    }
  });
})();
