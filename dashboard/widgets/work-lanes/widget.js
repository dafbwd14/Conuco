





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var DAY = 86400000, PANEL_MAX = 150;
  var LANES = {backlog: {title: "Backlog", st: ["ready", "blocked", "awaiting approval", "queued", "new"], staleDays: 14},
               active: {title: "Active", st: ["working", "verifying", "in progress", "review"], staleDays: 3},
               done: {title: "Done", st: ["complete", "done", "closed", "retired"]}};
  var low = function (s) { return String(s == null ? "" : s).toLowerCase(); };
  var age = function (c, now) { var t = Date.parse(c.Updated); return isNaN(t) ? null : (now - t) / DAY; };
  function cardsSpec(title, rows, sub) {
    var ids = rows.slice(0, PANEL_MAX).map(function (c) { return c.ID; });
    return {kind: "Board cards", title: title, sub: (sub ? sub + ". " : "") + (rows.length > PANEL_MAX ? "Newest " + PANEL_MAX + " of " + rows.length + "." : rows.length + " card(s)."),
      cards: ids, note: "Click a card for the full card. " + (window.CONUCO_EDITION === "tester" ? "From your work board (~/.conuco/work and each agent's work folder)." : "From the board export on the NAS.")};
  }
  function tile(n, label, colour, spec) {
    return '<div class="sm-t ' + (n ? colour : "zero") + '"' + (spec && n ? ' data-dt="' + esc(JSON.stringify(spec)) + '" tabindex="0"' : "") + '><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></div>";
  }
  function chips(title, rows, field, ctx, dotFor) {
    var by = {}, keys = [];
    rows.forEach(function (c) { var k = String(c[field] || "").trim() || "none"; if (!by[k]) { by[k] = []; keys.push(k); } by[k].push(c); });
    keys.sort(function (a, b) { return by[b].length - by[a].length; });
    return '<div class="sm-h">' + esc(title) + '</div><div class="sm-chips">' + keys.map(function (k) {
      return '<button type="button" class="sm-chip" data-dt="' + esc(JSON.stringify(cardsSpec(title.replace(/^By /, "") + ": " + k, by[k]))) + '">' +
        (dotFor && ctx && ctx.state ? ctx.state(dotFor(by[k])) : "") + esc(k) + " <b>" + by[k].length + "</b></button>";
    }).join("") + "</div>";
  }
  function row(c, why, colour, ctx) {
    return '<div class="sm-r" data-card="' + esc(c.ID) + '" tabindex="0">' + (ctx && ctx.state ? ctx.state(colour) : "") + '<span class="id">' + esc(c.ID) + '</span><span class="tx" title="' + esc(c.Task) + '">' +
      esc(String(c.Task || "").slice(0, 140)) + '</span><span class="why">' + esc(why) + "</span></div>";
  }
  ConucoWidgets.register("work-lanes", {
    render: function (el, data, ctx) {
      var key = (ctx && ctx.opts && ctx.opts.lane) || (ctx && ctx.page) || "backlog";
      var lane = LANES[key] || LANES.backlog, compact = !!(ctx && ctx.compact), now = Date.now();
      if (!data.cards) { el.innerHTML = "<div class=\"w-muted\">Board cards are not readable on this machine right now.</div>"; return; }
      var cards = Array.isArray(data.cards) ? data.cards : arr(data.cards && data.cards.cards);
      var rows = cards.filter(function (c) { return lane.st.indexOf(low(c.Status)) >= 0; });
      rows.sort(function (a, b) { return String(b.Updated || "").localeCompare(String(a.Updated || "")); });
      var all = cardsSpec(lane.title + " cards", rows, "Updated in the last 30 days");
      var h;
      if (lane === LANES.done) {
        var d1 = rows.filter(function (c) { var a = age(c, now); return a != null && a <= 1; }), d7 = rows.filter(function (c) { var a = age(c, now); return a != null && a <= 7; });
        var fails = rows.filter(function (c) { return low(c["Verification result"]) === "fail"; });
        h = '<div class="sm-tiles">' + tile(d1.length, "closed in 24 h", "green", cardsSpec("Closed in the last 24 hours", d1)) + tile(d7.length, "closed this week", "green", cardsSpec("Closed in the last 7 days", d7)) +
          tile(rows.length, "closed in 30 days", "blue", all) + tile(fails.length, "closed with a FAIL", "amber", cardsSpec("Closed with verification FAIL", fails)) + "</div>";
        var days = [];
        for (var i = 13; i >= 0; i--) { days.push(rows.filter(function (c) { var a = age(c, now); return a != null && a > i && a <= i + 1; }).length); }
        var top = Math.max.apply(null, days.concat([1]));
        h += '<div class="sm-h">Closed per day, last 14 days</div><div class="sm-bars" role="img" aria-label="Closed per day, last 14 days: ' + days.join(", ") + '">' +
          days.map(function (n) { return '<span style="height:' + Math.round(100 * n / top) + '%" title="' + n + ' closed"></span>'; }).join("") + '</div><div class="sm-bl"><span>14 days ago</span><span>today</span></div>';
        if (!compact) { h += chips("By lane", rows, "Lane", ctx) + chips("By status", rows, "Status", ctx); }
        el.innerHTML = h; return;
      }
      var waiting = rows.filter(function (c) { return low(c["Next owner"]) === "owner" || low(c.Status) === "awaiting approval"; });
      var blocked = rows.filter(function (c) { return low(c.Status) === "blocked" && waiting.indexOf(c) < 0; });
      var stale = rows.filter(function (c) { var a = age(c, now); return a != null && a > lane.staleDays && waiting.indexOf(c) < 0 && blocked.indexOf(c) < 0; });
      var failed = rows.filter(function (c) { return low(c["Verification result"]) === "fail"; });
      h = '<div class="sm-tiles">' + tile(rows.length, lane.title.toLowerCase() + " cards", "blue", all) +
        tile(waiting.length, "waiting on you", "amber", cardsSpec("Waiting on you", waiting)) +
        tile(blocked.length, "blocked", "red", cardsSpec("Blocked", blocked)) +
        tile(stale.length, "no update in " + lane.staleDays + "+ days", "amber", cardsSpec("Stale: no update in " + lane.staleDays + " days or more", stale)) +
        (lane === LANES.active ? tile(failed.length, "verification FAIL", "red", cardsSpec("Verification FAIL", failed)) : "") + "</div>";
      var att = waiting.map(function (c) { return [c, "waiting on you", "amber"]; }).concat(blocked.map(function (c) { return [c, "blocked", "red"]; }),
        stale.map(function (c) { return [c, Math.floor(age(c, now)) + " days quiet", "amber"]; }));
      var cap = compact ? 4 : 8;
      h += '<div class="sm-h">Needs a look <b>' + att.length + "</b></div>";
      h += att.length ? att.slice(0, cap).map(function (x) { return row(x[0], x[1], x[2], ctx); }).join("") +
        (att.length > cap ? '<button type="button" class="sm-more" data-dt="' + esc(JSON.stringify(cardsSpec("Needs a look in " + lane.title, att.map(function (x) { return x[0]; })))) + '">and ' + (att.length - cap) + " more</button>" : "")
        : '<div class="sm-ok">' + (ctx && ctx.state ? ctx.state("green") : "") + "Nothing waiting on you, blocked or stale.</div>";
      if (!compact) {
        var dotFor = function (list) { return list.some(function (c) { return low(c.Status) === "blocked"; }) ? "red" : list.some(function (c) { return stale.indexOf(c) >= 0 || waiting.indexOf(c) >= 0; }) ? "amber" : "green"; };
        h += chips("By next owner", rows, "Next owner", ctx, dotFor) + chips("By lane", rows, "Lane", ctx, dotFor);
      }
      el.innerHTML = h;
    }
  });
})();
