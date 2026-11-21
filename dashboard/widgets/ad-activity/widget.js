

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

  ConucoWidgets.register("ad-activity", {
    render: function (el, data, ctx) {
      var d = data.ad_activity; if (!d) { return none(el, "The activity log"); }
      var ev = arr(d.events), day = Date.now() - 864e5;
      var recent = ev.filter(function (e) { var t = Date.parse(e.at); return !isNaN(t) && t >= day; });
      var ag = recent.filter(function (e) { return e.kind === "agent"; }).length, blk = recent.filter(function (e) { return e.result === "blocked"; }).length, fl = recent.filter(function (e) { return e.result === "failed"; }).length;
      var h = '<div class="w-grid">' + tile("Last 24 hours", recent.length) + tile("By agents", ag) + tile("Settings and decisions", recent.length - ag) + (blk ? tile("Blocked", blk, "w-warn") : "") + (fl ? tile("Failed", fl, "w-err") : "") +
        '<div class="w-box w-click" data-all="1"><div class="w-muted">Recent log</div><div class="w-big">' + ev.length + '</div><div class="w-note">open</div></div></div>';
      var n = ctx.compact ? 3 : 8;
      h += ev.length ? '<table class="w-table"><tr><th>When</th><th>Who</th><th>What</th></tr>' + ev.slice(0, n).map(function (e) {
        return "<tr><td>" + esc(when(ctx, e.at)) + "</td><td>" + esc(e.who) + "</td><td>" + esc(e.action) + (e.detail ? ' <span class="w-muted">' + esc(e.detail) + "</span>" : "") + "</td></tr>"; }).join("") + "</table>"
        : '<div class="w-note">Nothing has happened yet.</div>';
      el.innerHTML = h;
      var b = one(el, "[data-all]"); if (b) { b.onclick = function () { ctx.detail({kind: "Activity log", title: ev.length + " events",
        table: {head: ["When", "Who", "What", "Detail"], rows: ev.map(function (e) { return [when(ctx, e.at), e.who, e.action, e.detail]; })}}); }; }
    }
  });
})();
