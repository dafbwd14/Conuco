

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

  ConucoWidgets.register("ad-home", {
    render: function (el, data, ctx) {
      var h = data.ad_home; if (!h) { return none(el, "The status summary"); }
      var m = h.models || {}, a = h.agents || {}, r = h.runs_24h || {}, ap = h.approvals || {}, l = h.lessons || {}, b = h.backup;
      var out = "";
      if (h.killed) { out += '<div class="w-row"><span class="w-big w-err">Kill switch is on</span><span class="w-muted">Nothing runs until it is turned off in Settings.</span><a class="w-link" href="#killswitch">Kill switch</a></div>'; }
      out += '<div class="w-grid">' +
        tile("Approvals waiting", ap.waiting || 0, ap.waiting ? "w-warn" : "w-ok", "approve", ap.oldest ? "oldest: " + ap.oldest.title : "nothing waits on you") +
        tile("Runs failed (24 h)", (r.failed || 0) + " of " + (r.total || 0), (r.failed || r.lost) ? "w-err" : "w-ok", "runs", (r.last_failed ? r.last_failed.agent + ": " + (r.last_failed.summary || "failed") + ". " : "") + (r.lost ? r.lost + " lost. " : "") + (r.unknown ? r.unknown + " unknown. " : "") + "From the current run logs.") +
        tile("Agents", (a.on || 0) + " on of " + (a.total || 0) + (a.alive ? ", " + a.alive + " checking in" : ""), (a.failing || a.stale || a.down) ? "w-err" : "", "agents", (a.failing ? a.failing + " failing" : "none failing") + (a.running ? ", " + a.running + " running" : "") + ((a.stale || a.down) ? ", " + ((a.stale || 0) + (a.down || 0)) + " not checking in" : "")) +
        tile("Models", m.total ? (m.up || 0) + " up of " + m.total : "none yet", m.down ? "w-err" : (m.total ? "w-ok" : "w-warn"), "models", m.total ? (m.down || 0) + " down, " + (m.untested || 0) + " not tested" : "add one in Settings, Models") +
        tile("Lessons to review", l.proposed || 0, l.proposed ? "w-warn" : "", "lessons", (l.adopted || 0) + " adopted, " + (l.rejected || 0) + " rejected") +
        tile("Last backup", b ? when(ctx, b.at) : "never", b ? "" : "w-warn", "backups", b ? Math.round((b.bytes || 0) / 1024) + " KB" : "make one in Settings, Backups") +
        "</div>";
      if (!a.on) { out += '<div class="w-box w-click" data-go="help"><b>No agent is working yet.</b><div class="w-note">To see the dashboard in action, run the sample agent. Help, Your first agent shows how; it takes two minutes.</div></div>'; }
      out += '<div class="w-note">Conuco Dashboard ' + esc(h.version || "") + ". Your data lives in ~/.conuco on this machine.</div>";
      el.innerHTML = out; wire(el);
    }
  });
})();
