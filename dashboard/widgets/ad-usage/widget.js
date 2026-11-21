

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
  var FEEDS = ["ad_usage"];
  var dur = function (s) { s = +s || 0; return s < 90 ? Math.round(s) + " s" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " h"; };
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_usage; if (!d) { return none(el, "Usage"); }
      var t = d.total || {}, ag = arr(d.agents), days = arr(d.by_day), max = Math.max.apply(null, [1].concat(days.map(function (x) { return x.runs; })));
      var h = '<div class="w-grid">' + tile("Runs, " + d.days + " days", t.runs || 0, "", "runs") + tile("Failed", t.failed || 0, t.failed ? "w-warn" : "w-ok", "runs") +
        tile("Run time", dur(t.seconds)) + tile("Agents that ran", ag.length) + "</div>";
      h += '<div class="w-bars" title="Runs per day, oldest on the left">' + days.map(function (x) {
        return '<span class="' + (x.runs ? (x.failed ? "f" : "") : "z") + '" style="height:' + Math.max(3, Math.round(100 * x.runs / max)) + '%" title="' + esc(x.day + ": " + x.runs + " runs, " + x.failed + " failed") + '"></span>'; }).join("") + "</div>";
      h += '<div class="w-row w-muted"><span>' + esc(days.length ? days[0].day : "") + '</span><span style="margin-left:auto">today</span></div>';
      if (!ctx.compact) {
        h += ag.length ? '<div class="w-sub">By agent</div>' + ag.slice(0, 6).map(function (a, i) {
          return '<div class="w-box w-click w-item" data-a="' + i + '"><b>' + esc(a.agent) + '</b> <span class="w-muted">' + a.runs + " runs, " + a.failed + " failed, " + dur(a.seconds) + "</span></div>"; }).join("") +
          (ag.length > 6 ? '<button class="w-linkbtn" data-all>and ' + (ag.length - 6) + " more</button>" : "")
          : '<div class="w-note">No runs in the last ' + d.days + " days.</div>";
        h += '<div class="w-note">' + esc(d.note) + "</div>";
      }
      el.innerHTML = h; wire(el);
      var table = function () { return {head: ["Agent", "Runs", "Failed", "Run time", "Average", "Last run"], rows: ag.map(function (a) { return [a.agent, a.runs, a.failed, dur(a.seconds), a.avg_s == null ? "" : dur(a.avg_s), when(ctx, a.last)]; })}; };
      all(el, "[data-a]").forEach(function (b) { b.onclick = function () { var a = ag[+b.getAttribute("data-a")];
        ctx.detail({kind: "Agent usage", title: a.agent, facts: [["Runs", a.runs], ["OK", a.ok], ["Failed", a.failed], ["Run time", dur(a.seconds)], ["Average run", a.avg_s == null ? "" : dur(a.avg_s)], ["Last run", when(ctx, a.last)]]}); }; });
      var ab = one(el, "[data-all]"); if (ab) { ab.onclick = function () { ctx.detail({kind: "Usage", title: "All agents, " + d.days + " days", table: table()}); }; }
    }
  };
  ConucoWidgets.register("ad-usage", me);
})();
