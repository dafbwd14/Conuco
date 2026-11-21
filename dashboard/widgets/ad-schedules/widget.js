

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

  var FEEDS = ["ad_schedules"];
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_schedules; if (!d) { return none(el, "Schedules"); }
      var ss = arr(d.schedules), act = ss.filter(function (s) { return !s.paused; }).length, bad = ss.filter(function (s) { return s.last && s.last.status === "failed"; }).length;
      var h = '<div class="w-grid">' + tile("Schedules", ss.length) + tile("Active", d.killed ? "0 (kill switch)" : act, d.killed ? "w-err" : "") + tile("Last run failed", bad, bad ? "w-err" : "w-ok") + "</div>";
      if (ctx.compact) { el.innerHTML = h; return; }
      h += ss.length ? '<table class="w-table"><tr><th>Agent</th><th>Every</th><th>Last run</th><th>Next</th><th></th></tr>' + ss.map(function (s, i) {
        return "<tr><td>" + esc(s.agent) + "</td><td>" + esc(s.every_minutes) + " min" + (s.paused ? ' <span class="w-pill">paused</span>' : "") + "</td><td>" + (s.last ? '<span class="' + (s.last.status === "failed" ? "w-err" : "w-ok") + '">' + esc(s.last.status) + "</span> " + esc(when(ctx, s.last.started)) : '<span class="w-muted">never</span>') +
          "</td><td>" + esc(s.next ? (/^\d{4}-/.test(s.next) ? when(ctx, s.next) : s.next) : "paused") + '</td><td><button class="w-btn" data-pause="' + i + '">' + (s.paused ? "Resume" : "Pause") + '</button> <button class="w-btn" data-rm="' + i + '">Remove</button></td></tr>'; }).join("") + "</table>"
        : '<div class="w-note">No schedules yet.</div>';
      h += '<div class="w-sub">Add or change a schedule</div><div class="w-fields"><label class="w-fld"><span class="w-fl">Agent</span><select data-f="agent">' + arr(d.agents).map(function (a) { return "<option>" + esc(a) + "</option>"; }).join("") + '</select><small class="w-fh">The agent to run.</small></label> every <label class="w-fld"><span class="w-fl">Every (minutes)</span><input data-f="every" type="number" min="5" max="10080" value="60" size="6"><small class="w-fh">From 5 minutes up to one week (10080).</small></label> minutes <button class="w-btn go" data-save="1"' + (arr(d.agents).length ? "" : " disabled") + ">Save</button></div>" +
        '<div class="w-note">Schedules run only while the dashboard runs, and only agents that are turned on. 5 minutes to a week.</div>';
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? x.value : ""; };
      one(el, "[data-save]").onclick = function () { send(el, me, ctx, FEEDS, "ad-schedule", {agent: f("agent"), every_minutes: parseInt(f("every"), 10)}, "Saved."); };
      all(el, "[data-pause]").forEach(function (b) { b.onclick = function () { var s = ss[+b.getAttribute("data-pause")]; send(el, me, ctx, FEEDS, "ad-schedule", {agent: s.agent, every_minutes: s.every_minutes, paused: !s.paused}, s.paused ? "Resumed." : "Paused."); }; });
      all(el, "[data-rm]").forEach(function (b) { b.onclick = function () { send(el, me, ctx, FEEDS, "ad-schedule", {agent: ss[+b.getAttribute("data-rm")].agent, remove: true}, "Removed."); }; });
    }
  };
  ConucoWidgets.register("ad-schedules", me);
})();
