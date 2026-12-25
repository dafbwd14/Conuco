






(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var short = function (j) { return String(j.label || "").replace("com.conuco.", ""); };
  function state(j) { return j.held ? "grey" : j.outcome === "failed" ? "red" : j.outcome === "below_bar" ? "amber" : "green"; }
  function why(j) { return j.held ? "held (not loaded)" : j.outcome === "failed" ? (j.outcome_note || "failed") : j.outcome === "below_bar" ? (j.outcome_note || "below the bar") : "ok"; }
  function when(j, ctx) {
    if (j.pid) { return "running now"; }
    if (j.next_run) { return ctx && ctx.fmt ? ctx.fmt(j.next_run) : j.next_run; }
    return j.keepalive ? "always on" : j.interval ? "every " + j.interval + " s" : "on demand";
  }
  var GROUPS = [
    {id: "always", label: "Always on", test: function (j) { return !!j.keepalive; }},
    {id: "interval", label: "Every few minutes", test: function (j) { return !j.keepalive && !!j.interval; }},
    {id: "calendar", label: "On a schedule", test: function (j) { return !j.keepalive && !j.interval && !!j.next_run; }},
    {id: "demand", label: "On demand or held", test: function () { return true; }}];
  function worst(list) {
    var s = list.map(state);
    return s.indexOf("red") >= 0 ? "red" : (s.indexOf("amber") >= 0 || s.indexOf("grey") >= 0) ? "amber" : "green";
  }
  function tile(n, label, colour, spec) {
    return '<div class="sm-t ' + (n ? colour : "zero") + '"' + (spec ? ' data-dt="' + esc(JSON.stringify(spec)) + '" tabindex="0"' : "") + '><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></div>";
  }
  function tableSpec(title, jobs, ctx, sub) {
    return {kind: "Scheduled jobs", title: title, sub: sub || "", stats: [[jobs.length, "jobs"]],
      table: {head: ["Job", "Last outcome", "Next run"], rows: jobs.map(function (j) { return [short(j), why(j), when(j, ctx)]; })},
      note: "Click a job on the Scheduled tasks tab for its own details. " + (window.CONUCO_EDITION === "tester" ? "Cloud scheduled tasks live in your AI apps." : "Cloud scheduled tasks live in the Claude app.")};
  }
  ConucoWidgets.register("scheduled-tasks", {
    render: function (el, data, ctx) {
      if (!data.jobs) { el.innerHTML = "<div class=\"w-muted\">Job list not readable here (containers cannot see the host's launchd).</div>"; return; }
      var jobs = arr(data.jobs), compact = !!(ctx && ctx.compact);
      if (!jobs.length && window.CONUCO_EDITION !== "tester") { el.innerHTML = '<div class="w-muted">The home server\'s jobs are not visible from this site. Home counts the failed ones from their status files; production lists them all.</div>'; return; }
      var failed = jobs.filter(function (j) { return !j.held && j.outcome === "failed"; });
      var below = jobs.filter(function (j) { return !j.held && j.outcome === "below_bar"; });
      var held = jobs.filter(function (j) { return j.held; });
      var running = jobs.filter(function (j) { return j.pid; });
      var att = failed.concat(below);   // 1.72.1: a held job is held on purpose. 58 of them buried the two that failed; the count opens their list
      var h = '<div class="sm-tiles">' + tile(jobs.length, "jobs on this machine", "blue", tableSpec("All scheduled jobs", jobs, ctx)) +
        tile(failed.length, "failed last run", "red", failed.length ? tableSpec("Failed on their last run", failed, ctx) : null) +
        tile(below.length, "below the bar", "amber", below.length ? tableSpec("Ran, not clean", below, ctx) : null) +
        tile(held.length, "held", "blue", held.length ? tableSpec("Held (not loaded)", held, ctx) : null) +
        tile(running.length, "running now", "green", running.length ? tableSpec("Running now", running, ctx) : null) + "</div>";
      h += '<div class="sm-h">Needs a look <b>' + att.length + "</b></div>";
      h += att.length ? att.map(function (j) {
        return '<div class="sm-r" data-job="' + esc(j.label) + '" tabindex="0">' + (ctx && ctx.state ? ctx.state(state(j)) : "") + '<span class="id">' + esc(short(j)) + '</span><span class="tx">' + esc(why(j)) + '</span><span class="why">' + esc(when(j, ctx)) + "</span></div>";
      }).join("") : '<div class="sm-ok">' + (ctx && ctx.state ? ctx.state("green") : "") + (held.length ? "Every job that is not held" : "All " + jobs.length + " jobs") + " ran clean on " + (held.length ? "its" : "their") + " last run.</div>";
      if (held.length) { h += '<div class="w-note">' + held.length + (held.length === 1 ? " held job is" : " held jobs are") + " not listed here. Click the held count for their names.</div>"; }
      if (!compact) {
        var left = jobs.slice(), groups = GROUPS.map(function (g) { var mine = left.filter(g.test); left = left.filter(function (j) { return mine.indexOf(j) < 0; }); return {g: g, jobs: mine}; });
        h += '<div class="sm-h">By how they run</div><div class="sm-chips">' + groups.filter(function (x) { return x.jobs.length; }).map(function (x) {
          return '<button type="button" class="sm-chip" data-dt="' + esc(JSON.stringify(tableSpec(x.g.label, x.jobs, ctx))) + '">' + (ctx && ctx.state ? ctx.state(worst(x.jobs)) : "") + esc(x.g.label) + " <b>" + x.jobs.length + "</b></button>";
        }).join("") + "</div>";
        var next = jobs.filter(function (j) { return j.next_run && !j.held; }).sort(function (a, b) { return String(a.next_run).localeCompare(String(b.next_run)); })[0];
        if (next) { h += '<div class="w-note">Next scheduled: <span class="w-mono" data-job="' + esc(next.label) + '">' + esc(short(next)) + "</span> at " + esc(when(next, ctx)) + ". " + (window.CONUCO_EDITION === "tester" ? "Cloud scheduled tasks are managed in your AI apps." : "Cloud scheduled tasks (backlog feed, reflect, reports) are managed in the Claude app, Scheduled.") + "</div>"; }
      }
      el.innerHTML = h;
    }
  });
})();
