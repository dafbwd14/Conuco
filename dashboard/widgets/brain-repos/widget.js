
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-repos", {
    render: function (el, data, ctx) {

      var r = data.brain_rd && data.brain_rd.repos;
      if (!r) { return none(el, "Repo matrix"); }
      var fitCls = {3: "w-green", 2: "w-amber", 1: "w-red"};
      el.innerHTML = '<div class="rp-scroll"><table class="w-table"><tr>' + arr(r.cols).map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") + "</tr>" +
        arr(r.rows).map(function (x, i) {
          return "<tr" + dt({ kind: "Repo", title: x[0], state: { 3: "green", 2: "amber", 1: "red" }[x[7]], badges: [r.fit[String(x[7])]],
            facts: arr(r.cols).slice(1, 7).map(function (c, k) { return [c, x[k + 1]]; }), link: x[8] ? ["Open on GitHub", x[8]] : null, note: "Cloned and checked 2026-11-05." }) + '><td><button type="button" class="w-link" data-i="' + i + '">' + esc(x[0]) + "</button></td>" + x.slice(1, 7).map(function (c) { return "<td>" + esc(c) + "</td>"; }).join("") +
            '<td><span class="w-dot ' + fitCls[x[7]] + '"></span>' + esc(r.fit[String(x[7])]) + "</td></tr>";
        }).join("") + "</table></div>" +
        '<div class="w-foot">Cloned and checked 2026-11-05. Fit = fit for the Brain (Markdown on the NAS plus Alpha). AGPL matters if Conuco ever ships it.</div>';
      Array.prototype.forEach.call(el.querySelectorAll(".w-link"), function (b) { b.onclick = function () { if (ctx && ctx.open) { ctx.open(r.rows[+b.getAttribute("data-i")][8]); } }; });
    }
  });
})();
