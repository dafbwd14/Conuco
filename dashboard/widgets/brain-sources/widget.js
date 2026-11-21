
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-sources", {
    render: function (el, data, ctx) {

      var r = data.brain_rd;
      if (!r || !r.sources) { return none(el, "Sources"); }
      var groups = {};
      r.sources.forEach(function (s, i) { (groups[s[2]] || (groups[s[2]] = [])).push([s, i]); });
      el.innerHTML = Object.keys(groups).map(function (g) {
        return '<div class="w-sub">' + esc(g) + " (" + groups[g].length + ")</div>" + groups[g].map(function (p) {
          return '<div class="sr-i"' + dt({ kind: "Source", title: p[0][0], badges: [g], text: [["Note", p[0][3]]], facts: [["Address", p[0][1]]], link: p[0][1] ? ["Open the source", p[0][1]] : null }) + '><button type="button" class="w-link" data-i="' + p[1] + '">' + esc(p[0][0]) + "</button>" + (p[0][3] ? ' <span class="w-muted">' + esc(p[0][3]) + "</span>" : "") + "</div>"; }).join("");
      }).join("") + '<div class="w-foot">Library on this machine: conuco/research/second-brain-rd (repos, articles, SOURCES.md). Reddit, LinkedIn and X posts are on Scout\'s intake card.</div>';
      Array.prototype.forEach.call(el.querySelectorAll(".w-link"), function (b) { b.onclick = function () { if (ctx && ctx.open) { ctx.open(r.sources[+b.getAttribute("data-i")][1]); } }; });
    }
  });
})();
