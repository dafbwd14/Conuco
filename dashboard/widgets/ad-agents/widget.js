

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

  var FEEDS = ["ad_agents"];
  var HB = {ok: "alive", degraded: "degraded", down: "down", stale: "stale, it has not checked in on time"};
  function selfRun(a, ctx) {
    var hb = a.heartbeat;
    return "Runs on its own. Last check-in: " + (hb ? when(ctx, hb.at) + ", " + (HB[hb.state] || hb.state) + (hb.note ? " (" + hb.note + ")" : "") : "none yet") +
      ". To stop it, use the kill switch in Settings.";
  }
  function facts(a) {
    var f = [];
    if (a.model) { f.push("Model: " + a.model); }
    if (arr(a.jobs).length) { f.push("Jobs: " + arr(a.jobs).join(", ")); }
    if (arr(a.tools).length) { f.push("Touches: " + arr(a.tools).join(", ")); }
    if (a.last_run) { f.push("Last run: " + a.last_run.status + (a.last_run.summary ? ", " + a.last_run.summary : "")); }
    return f.join(". ") + (f.length ? "." : "");
  }
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_agents; if (!d) { return none(el, "Agents"); }
      var ag = arr(d.agents), on = ag.filter(function (a) { return a.enabled; }).length, bad = ag.filter(function (a) { return a.state === "failing" || a.state === "broken"; }).length;
      var stale = ag.filter(function (a) { return a.state === "stale" || a.state === "down"; }).length;
      var h = '<div class="w-grid">' + tile("Agents", ag.length) + tile("On", on, on ? "w-ok" : "") + tile("Failing or broken", bad, bad ? "w-err" : "w-ok") + (stale ? tile("Not checking in", stale, "w-err") : "") + "</div>";
      if (ctx.compact) { el.innerHTML = h; return; }
      if (!ag.length) { h += '<div class="w-note">No agents in ' + esc(d.folder) + ". The package has a sample in examples/agents/hello; Or run examples/agents/disk-watch. docs/AGENT-DATA-CONTRACT.md says how to write your own in any language.</div>"; }
      h += ag.map(function (a, i) {
        if (a.state === "broken") { return '<div class="w-box w-item"><b>' + esc(a.id) + '</b> <span class="w-err">' + esc(a.note) + "</span></div>"; }
        return '<div class="w-box w-item"><div class="w-row"><b>' + esc(a.name) + '</b><span class="w-mono w-muted">' + esc(a.id) + "</span>" + (a.version ? '<span class="w-pill">' + esc(a.version) + "</span>" : "") +
          '<span class="' + (/^(failing|stale|down)$/.test(a.state) ? "w-err" : a.state === "ok" ? "w-ok" : "w-muted") + '">' + esc(a.state) + "</span></div>" +
          (a.description ? '<div class="w-note">' + esc(a.description) + "</div>" : "") +
          (!a.runnable && a.contract ? '<div class="w-note">' + esc(selfRun(a, ctx)) + "</div>" :
          '<div class="w-row"><label style="display:inline"><input type="checkbox" data-on="' + i + '"' + (a.enabled ? " checked" : "") + "> on</label> | may: " +
          arr(d.may).map(function (m) { return '<label style="display:inline"><input type="checkbox" data-may="' + i + '" value="' + esc(m) + '"' + (arr(a.may).indexOf(m) >= 0 ? " checked" : "") + "> " + esc(m) + "</label>"; }).join(" ") +
          '<button class="w-btn go" data-save="' + i + '">Save</button></div>' +
          '<div class="w-note">Runs: ' + esc(a.run ? a.run.join(" ") : "none") + ", stopped after " + esc(a.timeout_s) + " s" + (a.schedule ? ", every " + esc(a.schedule.every_minutes) + " min" + (a.schedule.paused ? " (paused)" : "") : ", no schedule") + "</div>") + (a.contract ? '<div class="w-note">' + esc(facts(a)) + "</div>" : "") + "</div>";
      }).join("");
      h += '<div class="w-note">' + esc(d.note) + "</div>";
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      all(el, "[data-save]").forEach(function (b) { b.onclick = function () { var i = b.getAttribute("data-save"), a = ag[+i];
        var may = all(el, '[data-may="' + i + '"]').filter(function (x) { return x.checked; }).map(function (x) { return x.value; });
        send(el, me, ctx, FEEDS, "ad-agent", {id: a.id, enabled: one(el, '[data-on="' + i + '"]').checked, may: may}, "Saved."); }; });
    }
  };
  ConucoWidgets.register("ad-agents", me);
})();
