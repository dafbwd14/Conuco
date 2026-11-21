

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

  var FEEDS = ["ad_kill"];
  var me = {
    render: function (el, data, ctx) {
      var k = data.ad_kill; if (!k) { return none(el, "The kill switch"); }
      var on = !!k.active;
      var h = '<div class="w-row"><span class="w-big ' + (on ? "w-err" : "w-ok") + '">' + (on ? "STOPPED" : "Running") + "</span>" + (k.at ? '<span class="w-muted">since ' + esc(when(ctx, k.at)) + (k.by ? " (" + esc(k.by) + ")" : "") + "</span>" : "") + "</div>";
      if (ctx.compact) { el.innerHTML = h + '<div class="w-note">' + arr(k.running).length + " run(s) going now.</div>"; return; }
      h += '<div class="w-row">' + (on ? '<button class="w-btn go" data-act="0">Turn it off (agents may run again)</button>' : '<button class="w-btn go" data-act="1">Stop everything</button>') + "</div>";
      h += '<div class="w-sub">What it stops</div><ul>' + arr(k.stops).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>";
      h += '<div class="w-note">' + esc(k.cannot) + "</div>" + '<div class="w-note">Running now: ' + (arr(k.running).length ? esc(arr(k.running).join(", ")) : "nothing") + "</div>";
      el.innerHTML = h + msg(el); el.__msg = null;
      var b = one(el, "[data-act]"); b.onclick = function () { b.disabled = true; send(el, me, ctx, FEEDS, "ad-kill", {active: b.getAttribute("data-act") === "1"}, b.getAttribute("data-act") === "1" ? "Stopped." : "Agents may run again."); };
    }
  };
  ConucoWidgets.register("ad-kill", me);
})();
