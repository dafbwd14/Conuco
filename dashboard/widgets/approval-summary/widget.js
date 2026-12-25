



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  function tile(n, label, colour) { return '<a class="sm-t ' + (n ? colour : "zero") + '" href="#approvals"><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></a>"; }
  ConucoWidgets.register("approval-summary", {
    render: function (el, data, ctx) {
      if (!data.queue) { el.innerHTML = '<div class="w-muted">The approval queue is not readable on this machine right now.</div>'; return; }
      var q = arr(data.queue), today = new Date().toISOString().slice(0, 10);
      var waiting = q.filter(function (i) { return i.needs_owner && !i.dashboard; });
      var held = q.filter(function (i) { return i.needs_owner && i.dashboard && i.dashboard.decision === "hold"; });
      var decided = q.filter(function (i) { return i.dashboard && i.dashboard.decision !== "hold" && String(i.dashboard.at).slice(0, 10) === today; });

      var b = data.brief || {}, other = (b.owner_tasks_count || 0) + (b.owner_cards_count || 0);
      var h = '<div class="sm-tiles">' + tile(waiting.length, "approvals waiting", "amber") + (data.brief ? tile(other, "tasks and cards on you", "amber") : "") + tile(held.length, "held", "amber") + tile(decided.length, "decided today", "green") + "</div>";
      var show = waiting.concat(held), cap = (ctx && ctx.compact) ? 4 : 8;
      h += show.length ? show.slice(0, cap).map(function (i) {
        return '<div class="sm-r" data-queue="' + esc(i.id) + '" tabindex="0">' + (ctx && ctx.state ? ctx.state("amber") : "") + '<span class="id">' + esc(i.id) + '</span><span class="tx" title="' + esc(i.title) + '">' + esc(i.title) +
          '</span><span class="why">' + (i.dashboard ? "held" : "waiting") + "</span></div>";
      }).join("") + (show.length > cap ? '<a class="sm-more" href="#approvals">and ' + (show.length - cap) + " more on the Approval queue</a>" : "")
        : '<div class="sm-ok">' + (ctx && ctx.state ? ctx.state("green") : "") + (other ? "No approval is waiting." : "Nothing waiting on you.") + "</div>";
      if (other) { h += '<a class="sm-more" href="#approvals">See the ' + other + " tasks and cards that wait on you</a>"; }
      el.innerHTML = h;
    }
  });
})();
