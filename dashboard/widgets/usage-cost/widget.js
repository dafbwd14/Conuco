









(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var C = function () { return ConucoWidgets.core; };
  var UNIT = "Model uses: cards updated that week that name the model in Model used (not tokens). A card naming two models counts once for each.";
  var FEED_STALE_S = 1800, HB_STALE_S = 3600;   // the roll-up is written every 10 minutes, the queue heartbeat every 45
  var LOCALS = [["alpha", "Alpha"], ["beta", "Beta"], ["gamma", "Gamma"]];
  var pct = function (v) { return v == null ? "n/a" : Math.round(100 * v) + "%"; };


  function tile(n, l, cls, spec, sub) {
    cls = cls === "warn" || cls === "crit" ? " " + cls : "";
    return '<div class="ds-kpi' + cls + '"' + (spec ? dt(spec) + ' tabindex="0"' : "") + '><span class="k-l">' + esc(l) + '</span><span class="k-v' + (String(n).length > 7 ? " sm" : "") + '">' + esc(n) + "</span>" +
      (sub ? '<span class="k-n">' + sub + "</span>" : "") + "</div>";
  }
  function gridSpec(weekly, share) {
    var g = C().weekGrid(weekly, 6), last = g.weeks.length - 1;
    var f = function (v, i) { return v ? (share ? Math.round(100 * v / (g.totals[i] || 1)) + "%" : String(v)) : "-"; };
    return { kind: "Usage", title: "Model uses by week", facts: [["Unit", UNIT], ["Local", "Alpha, Beta, Gamma and script run on your machines"]],
      table: { head: ["Model", "Where"].concat(g.weeks), rows: g.models.map(function (m) { return [m, C().where(m)].concat(g.weeks.map(function (w, i) { return f(g.cell(m, i), i); })); })
        .concat([["Total", "all"].concat(g.totals.map(function (v) { return String(v); }))]) }, sub: last >= 0 ? "Latest week " + g.weeks[last] : "" };
  }
  function spark(vals, col) {
    var mx = Math.max.apply(null, vals.concat([1])), n = vals.length, w = 64, h = 18;
    if (n < 2) { return ""; }
    var pts = vals.map(function (v, i) { return (i * (w - 4) / (n - 1) + 2).toFixed(1) + "," + (h - 2 - (h - 4) * v / mx).toFixed(1); });
    return '<svg class="uc-spark" viewBox="0 0 ' + w + " " + h + '" aria-hidden="true"><polyline points="' + pts.join(" ") + '" fill="none" style="stroke:' + col + '" stroke-width="1.6" stroke-linejoin="round"/>' +
      '<circle cx="' + pts[n - 1].split(",")[0] + '" cy="' + pts[n - 1].split(",")[1] + '" r="2" style="fill:' + col + '"/></svg>';
  }
  function localState(l, nowMs) {
    var a = C().age(l.heartbeat_at || l.checked_at, nowMs, HB_STALE_S);
    var st = l.state || "not seen";
    var dot = st === "active" ? "green" : st === "paused" ? "grey" : st === "idle" ? "amber" : "grey";
    var label = st === "idle" && l.idle_min != null ? "idle " + (l.idle_min >= 90 ? Math.round(l.idle_min / 60) + " h" : l.idle_min + " min") : st;
    return { dot: dot, label: label, age: a };
  }

  function compact(el, u, o, inc) {
    var wk = arr(u && u.weekly), h = C().headline(wk), now = Date.now();
    var loc = (u && u.local) || {}, active = LOCALS.filter(function (x) { return (loc[x[0]] || {}).state === "active"; }).length;
    var spec = gridSpec(wk, false), a = C().age(u && u.written_at, now, FEED_STALE_S);
    el.innerHTML = '<div class="ds-kpis">' +
      tile(h.units == null ? "n/a" : h.units, "model uses this week" + (h.partial ? " (day " + h.day + " of 7)" : ""), "", spec) +
      tile(h.paceChange == null ? "n/a" : (h.paceChange > 0 ? "+" : "") + h.paceChange + "%", (h.partial ? "pace" : "change") + " vs last week (" + (h.last == null ? "n/a" : h.last) + ")", "", spec) +
      tile(pct(h.localShare), "local share", "", spec) +
      tile(h.top || "n/a", "top model" + (h.topUnits ? " (" + h.topUnits + ")" : ""), "", spec) +
      tile(active + " of 3", "local models active", active ? "" : "warn", null) + "</div>" +
      '<div class="w-muted uc-age' + (a.stale ? " uc-stale" : "") + '">Usage data ' + esc(a.text) + (a.stale ? ", stale" : "") + "</div>";
  }



  function reviewBudgets(rb, nowMs) {
    var head = '<div class="uc-sub">Reviewer budgets <span class="w-muted">free plans; part of each cap is held for scheduled tasks</span></div>';
    if (!rb || rb.state === "not_installed") { return head + '<div class="w-empty">' + esc((rb && rb.note) || "Reviewer budget not reported yet.") + "</div>"; }
    if (rb.state !== "ok") { return head + '<div class="w-empty">Reviewer budget not readable: ' + esc(rb.error || "unknown error") + ".</div>"; }
    var cloud = arr(rb.reviewers).filter(function (r) { return !r.local; }), locals = arr(rb.reviewers).filter(function (r) { return r.local; });

    var bulkOut = function (r) { return !!r.blocked_until || (r.cap != null && r.left_bulk === 0); };
    var left = function (v) { return v == null ? "no cap" : v + " left"; };
    var out = cloud.filter(bulkOut).length;
    var cells = cloud.map(function (r) {
      var cap = r.cap > 0 ? r.cap : 0, used = r.used || 0, res = r.reserve || 0;
      var cls = r.blocked_until ? " uc-rb-crit" : (bulkOut(r) ? " uc-rb-warn" : "");
      var state = r.blocked_until ? "limit reached, back " + C().when(r.blocked_until, nowMs) : bulkOut(r) ? "bulk out, " + left(r.left_scheduled) + " for scheduled" : r.left_bulk == null ? "no cap" : r.left_bulk + " left for bulk";
      var win = r.window === "week" ? "7 days" : r.window === "day" ? "today" : r.window;
      var spec = { kind: "Reviewer budget", title: r.reviewer, state: r.blocked_until ? "red" : cls ? "amber" : "green", badges: [r.family, r.cap_source === "learned" ? "learned cap" : "seed cap"],
        facts: [["Window", win + (r.resets_at && r.resets_at !== "rolling" ? ", resets " + C().when(r.resets_at, nowMs) : ", rolling")], ["Used", (r.used || 0) + " of " + (r.cap == null ? "no cap" : r.cap)],
          ["Bulk work", (r.used_bulk || 0) + " used, " + left(r.left_bulk)], ["Scheduled tasks", (r.used_scheduled || 0) + " used, " + left(r.left_scheduled) + " (reserve " + res + ")"],
          ["Cap", r.cap_source === "learned" ? "learned from a real limit hit" : "seed guess (UNVERIFIED until the first limit hit)"],
          ["Top callers", arr(r.top_callers).filter(Array.isArray).map(function (c) { return String(c[0] == null ? "?" : c[0]) + " " + String(c[1] == null ? 0 : c[1]); }).join(", ") || "none"], ["Blocked until", r.blocked_until || "not blocked"]] };
      var w = function (v) { return cap ? Math.min(100, 100 * v / cap).toFixed(1) : 0; };
      return '<div class="uc-rb' + cls + '"' + dt(spec) + ' tabindex="0"><div class="uc-name">' + esc(r.reviewer) + ' <span class="w-muted">' + esc(win) + "</span></div>" +
        '<div class="uc-rb-bar"><span style="width:' + w(used) + "%;background:" + esc(C().chart("cloud")) + '"></span><i style="width:' + w(res) + '%"></i></div>' +
        '<div class="uc-lnum"><b>' + esc(r.used || 0) + '</b><span>of ' + esc(r.cap == null ? "-" : r.cap) + "</span></div>" +
        '<div class="w-muted">' + esc(state) + "</div></div>";
    }).join("");
    var share = rb.local_share_24h == null ? "n/a" : pct(rb.local_share_24h);
    return head + '<div class="w-muted uc-unit">' + out + " of " + cloud.length + " out for bulk work. Local first pass (" + esc(locals.map(function (r) { return r.reviewer; }).join(", ")) +
      ", no quota): " + share + " of reviews in 24 hours. Click a reviewer for its window and callers.</div><div class=\"uc-rbs\">" + cells + "</div>";
  }

  ConucoWidgets.register("usage-cost", {
    render: function (el, data, ctx) {
      var u = data.usage || null, o = data.ollama || {}, inc = arr((data.incidents || {}).items), now = Date.now(), core = C();
      if (!core) { el.innerHTML = '<div class="w-empty">This page needs the Runs and usage core in static/app.js.</div>'; return; }
      if (ctx && ctx.compact) { compact(el, u, o, inc); return; }
      if (!u || u.state === "error") {
        el.innerHTML = '<div class="w-empty">Usage roll-up not available' + (u && u.error ? ": " + esc(u.error) : " yet") + ".</div>"; return;
      }
      var wk = arr(u.weekly), h = core.headline(wk, now), g = core.weekGrid(wk, 6), L = g.weeks.length, cur = L - 1, prev = L - 2;
      var share = el._ucShare === true, html = [];
      var feedAge = core.age(u.written_at, now, FEED_STALE_S);
      var loc = u.local || {};
      var hbTimes = LOCALS.map(function (x) { return (loc[x[0]] || {}).heartbeat_at; }).filter(Boolean);
      hbTimes.sort(function (a, b) { return (Date.parse(b) || 0) - (Date.parse(a) || 0); });   // newest first (Gemini r1 #6)
      var hbAge = core.age(hbTimes[0], now, HB_STALE_S);
      var groups = core.groupIncidents(inc, now), incWeek = groups.reduce(function (s, x) { return s + x.week; }, 0);
      var stale = feedAge.stale || (hbTimes.length && hbAge.stale);


      var spec = gridSpec(wk, false);
      html.push('<div class="ds-kpis uc-head">' +
        tile(h.units == null ? "n/a" : h.units, "model uses this week", "", spec,
          (h.partial ? "so far, day " + h.day + " of 7, on pace for " + esc(h.pace) + "; " : "") + "last week " + esc(h.last == null ? "n/a" : h.last) +
          (h.paceChange == null ? "" : ' <b class="' + (h.paceChange >= 0 ? "uc-up" : "uc-down") + '">' + (h.paceChange > 0 ? "+" : "") + h.paceChange + "%</b>")) +
        tile(pct(h.localShare), "local share this week", "", { kind: "Usage", title: "Local share by week", facts: [["Counted", "Alpha, Beta, Gamma and script, of every model use that names a model"]],
          table: { head: ["Week", "Local", "Cloud", "Not named", "Local share"], rows: g.weeks.map(function (w, i) { return [w, g.local[i], g.named[i] - g.local[i], g.totals[i] - g.named[i], pct(g.localShare[i])]; }) } }) +
        tile(h.top || "n/a", "top model this week", "", spec, h.top ? esc(h.topUnits) + " uses, " + pct(h.topShare) : "") +
        tile(incWeek, "incidents this week", incWeek ? "warn" : "", { kind: "Incidents", title: "Incidents by type", table: { head: ["Type", "This week", "Last 7 days", "Latest"],
          rows: groups.map(function (x) { return [x.type, x.week, x.last7, core.when(x.latest, now)]; }) } }, groups.filter(function (x) { return x.week; }).length + " types") +
        tile(stale ? "stale" : "fresh", "data freshness", stale ? "warn" : "", { kind: "Data freshness", title: "How old each reading is", state: stale ? "amber" : "green",
          facts: [["Usage roll-up", feedAge.text + " (" + core.when(u.written_at, now) + ")"], ["Local queue heartbeat", hbTimes.length ? hbAge.text + " (" + core.when(hbTimes[0], now) + ")" : "no reading"],
            ["Stale after", "30 min for the roll-up (written every 10 min), 60 min for the heartbeat (every 45 min)"], ["Feed", u.feed]] },
          "usage " + esc(feedAge.text)) + "</div>");


      if (L) {
        var maxNow = 1; g.models.forEach(function (m) { maxNow = Math.max(maxNow, g.cell(m, cur), prev >= 0 ? g.cell(m, prev) : 0); });
        var cellFmt = function (m, i) { var v = g.cell(m, i); return v ? (share ? Math.round(100 * v / (g.totals[i] || 1)) + "%" : v) : '<span class="w-muted">-</span>'; };
        var lastGroup = null, k = h.partial ? 7 / h.day : 1;   // a partial week is compared at its pace
        var rows = g.models.map(function (m, j) {
          var col = core.color(m, j), wh = core.where(m), grp = wh === "cloud" ? "Cloud" : wh === "local" ? "Local (on your machines)" : "Not named";
          var sep = grp !== lastGroup ? '<tr class="uc-grp"><td colspan="' + (L + 4) + '">' + esc(grp) + "</td></tr>" : ""; lastGroup = grp;
          var vNow = g.cell(m, cur), vPrev = prev >= 0 ? g.cell(m, prev) : 0;
          var mspec = { kind: "Model", title: m, badges: [wh], facts: [["Unit", UNIT], ["This week", vNow + " of " + g.totals[cur]], ["Last week", prev >= 0 ? vPrev + " of " + g.totals[prev] : "n/a"], ["Six weeks", g.sums[m] || 0]],
            table: { head: ["Week", "Uses", "Share of week"], rows: g.weeks.map(function (w, i) { return [w, g.cell(m, i), g.totals[i] ? Math.round(100 * g.cell(m, i) / g.totals[i]) + "%" : "-"]; }) } };
          return sep + '<tr class="uc-row"' + dt(mspec) + '><td class="uc-mname"><span class="uc-sw" style="background:' + col + '"></span>' + esc(m === "unknown" ? "not named" : m) + "</td>" +
            g.weeks.map(function (w, i) { return '<td class="uc-num' + (i === cur ? " uc-cur" : "") + (i < L - 2 ? " uc-old" : "") + '">' + cellFmt(m, i) + "</td>"; }).join("") +
            '<td class="uc-trend">' + spark(g.weeks.map(function (w, i) { return g.cell(m, i); }), core.chart("cloud")) + "</td>" +
            '<td class="uc-vs"><div class="uc-hb"><span style="width:' + (100 * vNow / maxNow).toFixed(1) + "%;background:" + core.chart("cloud") + '"></span></div>' +
            '<div class="uc-hb uc-hb-prev"><span style="width:' + (100 * vPrev / maxNow).toFixed(1) + '%"></span></div></td>' +
            '<td class="uc-num uc-delta">' + (vPrev ? ((vNow * k >= vPrev ? "+" : "") + Math.round(100 * (vNow * k - vPrev) / vPrev) + "%") : vNow ? "new" : "-") + "</td></tr>";
        }).join("");
        var tot = '<tr class="uc-tot"><td>Total</td>' + g.totals.map(function (v, i) { return '<td class="uc-num' + (i === cur ? " uc-cur" : "") + (i < L - 2 ? " uc-old" : "") + '">' + (share ? (v ? "100%" : "-") : v) + "</td>"; }).join("") +
          '<td class="uc-trend">' + spark(g.totals, core.chart("cloud")) + '</td><td></td><td class="uc-num uc-delta">' + (h.paceChange == null ? "-" : (h.paceChange > 0 ? "+" : "") + h.paceChange + "%") + "</td></tr>";
        html.push('<div class="uc-sub">Which models are doing the work <span class="uc-tog"><button data-uc="n" class="' + (share ? "" : "on") + '">Uses</button><button data-uc="s" class="' + (share ? "on" : "") + '">Share of week</button></span></div>' +
          '<div class="w-muted uc-unit">' + esc(UNIT) + (h.partial ? " The latest week is partial (day " + h.day + " of 7); its change is at pace: uses so far times 7 over " + h.day + "." : "") + " Click a model for its weeks.</div>" +
          '<div class="uc-gridw"><table class="w-table uc-grid"><thead><tr><th>Model</th>' + g.weeks.map(function (w, i) { return '<th class="uc-num' + (i === cur ? " uc-cur" : "") + (i < L - 2 ? " uc-old" : "") + '">' + esc(w) + "</th>"; }).join("") +
          '<th>Trend</th><th>This week <span class="uc-key"><i></i>' + (h.partial ? "so far" : "") + ' vs last <i class="p"></i></span></th><th class="uc-num">' + (h.partial ? "Pace vs last" : "Change") + "</th></tr></thead><tbody>" + rows + tot + "</tbody></table></div>");


        var bw = 600 / L;
        var bars = g.weeks.map(function (w, i) {
          var t = g.totals[i] || 1, lo = g.local[i] / t, cl = (g.named[i] - g.local[i]) / t, un = 1 - lo - cl, x = i * bw + bw * 0.22, wd = bw * 0.56, y = 10, out = "";
          [[cl, core.chart("cloud"), "cloud"], [lo, core.chart("local"), "local"], [un, core.chart("none"), "not named"]].forEach(function (p) {
            if (p[0] <= 0) { return; } var hh = 80 * p[0];
            out += '<rect x="' + x + '" y="' + y + '" width="' + wd + '" height="' + hh + '" style="fill:' + p[1] + '"><title>' + esc(w + " " + p[2] + ": " + Math.round(100 * p[0]) + "%") + "</title></rect>";
            y += hh;
          });
          var ls = g.localShare[i];
          return out + '<text x="' + (i * bw + bw / 2) + '" y="106" text-anchor="middle" class="uc-axis">' + esc(w) + "</text>" +
            (ls != null ? '<text x="' + (i * bw + bw / 2) + '" y="' + (10 + 80 * cl + 80 * lo / 2 + 4) + '" text-anchor="middle" class="uc-lbl">' + (lo >= 0.08 ? Math.round(100 * ls) + "%" : "") + "</text>" : "");
        }).join("");
        html.push('<div class="uc-sub">Local and cloud by week <span class="w-muted uc-key2"><span class="uc-sw" style="background:' + core.chart("cloud") + '"></span>cloud <span class="uc-sw" style="background:' + core.chart("local") + '"></span>local ' +
          '<span class="uc-sw" style="background:' + core.chart("none") + '"></span>not named</span></div><svg viewBox="0 0 600 112" class="uc-burn uc-share"' + dt({ kind: "Usage", title: "Local share by week",
            table: { head: ["Week", "Local", "Cloud", "Not named", "Local share"], rows: g.weeks.map(function (w, i) { return [w, g.local[i], g.named[i] - g.local[i], g.totals[i] - g.named[i], pct(g.localShare[i])]; }) } }) + ">" + bars + "</svg>" +
          '<div class="w-muted uc-unit">Local share is local model uses over every use that names a model.</div>');
      }


      var loaded = arr(o.loaded).map(function (n) { return String(n).toLowerCase(); });
      html.push('<div class="uc-sub">Local models <span class="w-muted">last 24 hours</span></div><div class="uc-locals">' + LOCALS.map(function (x) {
        var l = loc[x[0]] || {}, s = localState(l, now), lastSeen = l.last_seen ? core.when(l.last_seen, now) : "never";
        var n = function (v) { return v == null ? "n/a" : String(v).replace(/\B(?=(\d{3})+(?!\d))/g, ","); };
        return '<div class="uc-local"' + dt({ kind: "Local model", title: x[1], state: s.dot, badges: [s.label, loaded.indexOf(x[0]) >= 0 ? "loaded" : ""],
          facts: [["State", s.label], ["Output tokens/s", l.tps], ["Answered calls, 24 h", l.jobs_24h], ["Failed calls, 24 h", l.failed_24h], ["Output tokens, 24 h", l.tokens_out_24h],
            ["Done, last 60 min", l.done_60m], ["In progress", l.in_progress], ["Last output", l.last_seen ? core.when(l.last_seen, now) + " (" + core.age(l.last_seen, now).text + ")" : "never"],
            ["Reading taken", s.age.text], ["Sources", arr(l.source).join(", ") || "none"]], note: u.local_basis || "" }) + ' tabindex="0">' +
          '<div class="uc-name"><span class="w-dot w-' + s.dot + '"></span>' + x[1] + ' <span class="w-muted">' + esc(s.label) + "</span></div>" +
          '<div class="uc-lnum"><b>' + n(l.tps) + '</b><span>tokens/s</span></div><div class="uc-lnum"><b>' + n(l.jobs_24h) + '</b><span>calls' + (l.failed_24h ? ", " + n(l.failed_24h) + " failed" : "") + "</span></div>" +
          '<div class="w-muted">Last output ' + esc(lastSeen) + "</div>" +
          '<div class="uc-age' + (s.age.stale ? " uc-stale" : "") + '">Reading ' + esc(s.age.text) + (s.age.stale ? ", stale" : "") + "</div></div>";
      }).join("") + "</div>");

      html.push(reviewBudgets(data.review_budget, now));
      el.innerHTML = html.join("");
      Array.prototype.forEach.call(el.querySelectorAll(".uc-tog button"), function (b) {
        b.onclick = function (ev) { ev.stopPropagation(); el._ucShare = b.getAttribute("data-uc") === "s"; ConucoWidgets.reg["usage-cost"].render(el, data, ctx); };
      });
    }
  });
})();
