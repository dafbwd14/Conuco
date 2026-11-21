
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-llm-wiki", {
    render: function (el, data, ctx) {

      var w = data.brain_rd && data.brain_rd.wiki;
      if (!w) { return none(el, "LLM wiki pattern"); }
      el.innerHTML = '<div class="w-grid lw-layers">' + arr(w.layers).map(function (l) { return '<div class="w-box"' + dt({ kind: "LLM wiki layer", title: l[0], text: [["What it is", l[1]], ["Why it matters", w.shift]], link: w.cite ? ["Source", w.cite] : null }) + '><div class="w-sub">' + esc(l[0]) + "</div>" + esc(l[1]) + "</div>"; }).join("") + "</div>" +
        '<div class="lw-ops">' + arr(w.ops).map(function (o) { return '<span class="w-tag"' + dt({ kind: "LLM wiki operation", title: o[0], text: [["What it does", o[1]]], link: w.cite ? ["Source", w.cite] : null }) + ">" + esc(o[0]) + "</span> " + esc(o[1]); }).join("<br>") + "</div>" +
        '<div class="w-foot">' + esc(w.shift) + ' <button type="button" class="w-link">Source</button></div>';
      var b = el.querySelector(".w-link"); if (b) { b.onclick = function () { if (ctx && ctx.open) { ctx.open(w.cite); } }; }
    }
  });
})();
