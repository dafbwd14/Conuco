
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };

  ConucoWidgets.register("brain-status", {
    render: function (el, data, ctx) {

      var b = data.brain;
      if (!b || !b.shelves) { return none(el, "Brain status"); }
      var lm = b.last_merge || {};
      var held = b.held_count || 0;
      el.innerHTML = '<div class="bs-top"><div class="bs-big">' + esc(b.total_notes) + '</div><div class="w-muted">notes on the shelves</div></div>' +
        '<table class="w-table">' + b.shelves.map(function (s) {
          return "<tr" + dt({ kind: "Brain shelf", title: s.shelf, stats: [[s.notes, "notes"], [b.total_notes ? Math.round(100 * s.notes / b.total_notes) + "%" : "0%", "of the Brain"]], note: "Counts from the Brain on this machine (~/brain-git)." }) + "><td>" + esc(s.shelf) + '</td><td class="bs-n">' + esc(s.notes) + "</td></tr>"; }).join("") + "</table>" +
        '<div class="w-sub"><span class="w-dot ' + (held ? "w-amber" : "w-green") + '"></span>' + esc(held) + " held for Librarian</div>" +
        (held ? '<div class="w-mono">' + arr(b.held).map(function (n) { return "<div" + dt({ kind: "Held note", title: n, badges: ["held for Librarian"], facts: [["Where", "_staging/_rejected on the Brain"], ["Why", "the reason file " + n + ".reason.txt explains it"]], note: "Librarian reviews held notes; the next merge retries them." }) + ">" + esc(n) + "</div>"; }).join("") + "</div>" : "") +
        '<div class="w-foot"' + dt({ kind: "Brain merge", title: "Last merge " + (lm.run || "none"), stats: [[lm.accepted || 0, "accepted"], [lm.rejected || 0, "rejected"], [lm.unchanged || 0, "unchanged"], [lm.still_held || 0, "still held"]], facts: [["Next merge", b.next_merge]], note: "From the newest merge receipt on the Brain share; the next time is what the job guard says is due." }) + '>Last merge ' + esc(lm.at ? (ctx && ctx.fmt ? ctx.fmt(lm.at) : lm.at) : (lm.run || "none")) + (lm.exit ? " (ended with exit " + esc(lm.exit) + ")" : "") + (lm.run ? ": " + esc(lm.accepted) + " accepted, " + esc(lm.rejected) + " rejected, " + esc(lm.unchanged) + " unchanged" : "") +
        "<br>Next merge " + esc(ctx && ctx.fmt ? ctx.fmt(b.next_merge) : b.next_merge) + "</div>";
    }
  });
})();
