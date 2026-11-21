
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-consensus", {
    render: function (el, data, ctx) {

      var c = data.brain_rd && data.brain_rd.consensus;
      if (!c) { return none(el, "Consensus tally"); }
      el.innerHTML = arr(c.bars).map(function (b) {
        return '<div class="cs-row"' + dt({ kind: "Field agreement", title: b[0], state: b[2] ? "amber" : "green", badges: [b[2] ? "still contested" : "agreed"], stats: [[b[1] + "/" + c.of, "sources"], [Math.round(b[1] / c.of * 100) + "%", "share"]], text: [["Basis", c.basis], ["Note", c.note]] }) + '><span class="cs-l">' + esc(b[0]) + '</span><span class="cs-t"><i class="' + (b[2] ? "cs-d" : "") + '" style="width:' + Math.round(b[1] / c.of * 100) + '%"></i></span><span class="w-mono">' + esc(b[1]) + "/" + esc(c.of) + "</span></div>";
      }).join("") + '<div class="w-foot">' + esc(c.basis) + ". Amber = still contested. " + esc(c.note) + "</div>";
    }
  });
})();
