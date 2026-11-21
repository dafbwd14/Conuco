

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  var one = function (el, sel) { return el && el.querySelector ? el.querySelector(sel) : null; };
  var when = function (ctx, ts) { return ts ? (ctx && ctx.fmt ? ctx.fmt(ts) : String(ts)) : ""; };
  var tile = function (label, value, cls, go, sub) { return '<div class="w-box' + (go ? ' w-click" data-go="' + esc(go) : "") + '"><div class="w-muted">' + esc(label) + '</div><div class="w-big ' + (cls || "") + '">' + esc(value) + "</div>" + (sub ? '<div class="w-note">' + esc(sub) + "</div>" : "") + "</div>"; };
  function busy(el) { var a = document.activeElement; return !!(el.__dirty || (a && el.contains(a) && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName))); }
  function wire(el) { all(el, "input,select,textarea").forEach(function (i) { var d = function () { el.__dirty = true; }; i.addEventListener("input", d); i.addEventListener("change", d); }); all(el, "[data-go]").forEach(function (b) { b.onclick = function () { location.hash = b.getAttribute("data-go"); }; }); }
  function msg(el) { return el.__msg ? '<div class="w-msg ' + el.__msg[0] + '">' + esc(el.__msg[1]) + "</div>" : '<div class="w-msg"></div>'; }
  function reload(el, me, ctx, feeds) {
    Promise.all(feeds.map(function (n) { return fetch("/api/data/" + n, {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (j) { return [n, j.ok ? j.data : null]; }, function () { return [n, null]; }); }))
      .then(function (p) { var d = {}; p.forEach(function (x) { d[x[0]] = x[1]; }); el.__dirty = false; me.render(el, d, ctx); });
  }
  function send(el, me, ctx, feeds, kind, body, okText) {
    return ctx.submit(kind, body).then(function (r) {
      var ok = r && r.ok && r.saved !== false && r.started !== false;
      el.__msg = ok ? ["w-ok", okText || "Done."] : ["w-err", (r && (r.error || arr(r.problems).join("; "))) || "That did not work."];
      reload(el, me, ctx, feeds); return r;
    }, function () { el.__msg = ["w-err", "The dashboard did not answer."]; reload(el, me, ctx, feeds); });
  }
  function none(el, what) { el.innerHTML = '<div class="w-muted">' + esc(what) + " is not available.</div>"; }

  var FEEDS = ["ad_runs"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_runs; if (!d) { return none(el, "Runs"); }
      var c = d.counts || {}, rr = arr(d.runs), ag = arr(d.agents);
      var h = '<div class="w-grid">' + tile("Failed", c.failed || 0, c.failed ? "w-err" : "w-ok") + tile("Running", c.running || 0) + tile("Succeeded", c.ok || 0, "") + (c.lost ? tile("Lost", c.lost, "w-err", null, "started but never finished") : "") + (c.unknown ? tile("Unknown", c.unknown, "w-warn", null, "ended without a status the dashboard knows") : "") + "</div>" + (d.window ? '<div class="w-note">Counts cover ' + esc(d.window) + ".</div>" : "");
      if (d.killed) { h += '<div class="w-row w-err">The kill switch is on: nothing new starts.</div>'; }
      if (ctx.compact) { var f = rr.filter(function (r) { return r.status === "failed"; })[0]; if (f) { h += '<div class="w-note w-err">Last failure: ' + esc(f.agent) + ": " + esc(f.summary || "failed") + "</div>"; } el.innerHTML = h; return; }
      if (!ag.length) { h += '<div class="w-note">No agents yet. Copy examples/agents/hello to ~/.conuco/agents/hello and turn it on in Settings, Agents. Or run examples/agents/disk-watch.</div>'; }
      h += '<table class="w-table"><tr><th>Agent</th><th>Last run</th><th>Runs</th><th></th></tr>' + ag.map(function (a, i) {
        var mine = rr.filter(function (r) { return r.agent === a.id; }), last = mine[0], bad = mine.filter(function (r) { return r.status === "failed" || r.status === "lost"; }).length;
        return '<tr><td><button type="button" class="w-linkbtn" data-agent="' + i + '">' + esc(a.name || a.id) + "</button>" + (a.enabled ? "" : ' <span class="w-pill">off</span>') + "</td><td>" +
          (last ? '<span class="' + (/^(failed|lost)$/.test(last.status) ? "w-err" : last.status === "ok" ? "w-ok" : "") + '">' + esc(last.status) + "</span> " + esc(when(ctx, last.started || last.finished)) + (arr(last.problems).length ? ' <span class="w-warn">(log problem)</span>' : "") + (last.next_run ? ' <span class="w-muted">next ' + esc(when(ctx, last.next_run)) + "</span>" : "") : '<span class="w-muted">never</span>') + "</td><td>" +
          mine.length + (bad ? ' <span class="w-err">(' + bad + " failed or lost)</span>" : "") + "</td><td>" +
          (a.runnable ? '<button class="w-btn go" data-run="' + esc(a.id) + '"' + (a.enabled && !d.killed ? "" : " disabled") + ">Run now</button>" : "") + "</td></tr>";
      }).join("") + "</table>";
      el.innerHTML = h + msg(el); el.__msg = null;
      all(el, "[data-run]").forEach(function (b) { b.onclick = function () { b.disabled = true; send(el, me, ctx, FEEDS, "ad-run", {agent: b.getAttribute("data-run")}, "Started.").then(function () { setTimeout(function () { reload(el, me, ctx, FEEDS); }, 2500); }); }; });
      all(el, "[data-agent]").forEach(function (b) { b.onclick = function () {
        var a = ag[+b.getAttribute("data-agent")], mine = rr.filter(function (r) { return r.agent === a.id; }), last = mine[0];
        ctx.detail({kind: "Agent runs", id: a.id, title: a.name || a.id, state: last ? (last.status === "failed" ? "red" : last.status === "ok" ? "green" : "amber") : "grey",
          stats: [[mine.length, "runs"], [mine.filter(function (r) { return r.status === "failed"; }).length, "failed"]],
          table: {title: "Recent runs", head: ["Started", "Finished", "Result", "Job", "Summary", "Next run", "Log problems"], rows: mine.slice(0, 30).map(function (r) { return [r.started ? when(ctx, r.started) : "(no start line)", when(ctx, r.finished), r.status, r.trigger, r.summary, when(ctx, r.next_run), arr(r.problems).join("; ")]; })},
          text: last ? [["Output of the last run", last.output || "(no output)"]] : [], note: (mine.length ? "" : "This agent has not run yet. ") + (d.window ? "Covers " + d.window + "." : "")});
      }; });
    }
  };
  ConucoWidgets.register("ad-runs", me);
})();
