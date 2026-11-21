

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
  var FEEDS = ["ad_roster"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_roster; if (!d) { return none(el, "The roster"); }
      var ag = arr(d.agents);
      var h = '<div class="w-grid">' + tile("Agents", d.total, "", "agents") + tile("On", d.on) + tile("Awake (last hour)", d.awake) + tile("Failing", d.failing, d.failing ? "w-warn" : "w-ok") + "</div>";
      if (d.killed) { h += '<div class="w-err">The kill switch is on: nothing runs.</div>'; }
      var cls = function (a) { return a.state === "failing" || a.state === "broken" ? "fail" : a.awake ? "awake" : a.enabled ? "ok" : ""; };
      var show = ag.slice(0, ctx.compact ? 8 : 40);
      h += show.length ? '<div class="w-bots">' + show.map(function (a, i) {
        return '<button type="button" class="w-bot" data-a="' + i + '"><span class="dotx ' + cls(a) + '"></span><b>' + esc(a.name) + '</b><br><span class="w-muted">' +
          esc(a.enabled ? (a.awake ? "awake" : "on") : "off") + (a.waiting ? ", " + a.waiting + " waiting on you" : "") + (a.work ? ", " + a.work + " open items" : "") + "</span></button>"; }).join("") + "</div>" +
        (ag.length > show.length ? '<div class="w-note">and ' + (ag.length - show.length) + " more on Settings, Agents</div>" : "")
        : '<div class="w-note">No agents yet. Copy examples/agents/hello into ~/.conuco/agents/ to start.</div>';
      el.innerHTML = h; wire(el);
      all(el, "[data-a]").forEach(function (b) { b.onclick = function () { var a = show[+b.getAttribute("data-a")];
        ctx.detail({kind: "Agent", title: a.name, sub: a.id, facts: [["State", a.state || ""], ["Turned on", a.enabled ? "yes" : "no"], ["Awake in the last hour", a.awake ? "yes" : "no"],
          ["Runs every", a.every ? a.every + " min" : "only when started"], ["May", arr(a.may).join(", ") || "nothing extra"], ["Runs", a.runs + " (" + a.failed + " failed)"],
          ["Last run", a.last ? a.last.status + ", " + when(ctx, a.last.started) : "never"], ["Waiting on you", a.waiting], ["Open work items", a.work], ["Lessons proposed", a.lessons]],
          text: a.last && a.last.summary ? [["Last run said", a.last.summary]] : []}); }; });
    }
  };
  ConucoWidgets.register("ad-roster", me);
})();
