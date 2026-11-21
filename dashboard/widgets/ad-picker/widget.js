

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
  var FEEDS = ["ad_picks"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_picks; if (!d) { return none(el, "The widget list"); }
      var groups = arr(d.groups), n = function (g) { return arr(g.items).filter(function (x) { return x.on; }).length; };
      var h = '<div class="w-grid">' + tile("Picked", d.on + " of " + d.total) + groups.map(function (g) { return tile(g.label, n(g) + " of " + arr(g.items).length); }).join("") + "</div>";
      if (ctx.compact) { el.innerHTML = h; wire(el); return; }
      if (busy(el)) { return; }
      h += '<p class="w-note">Pick the widgets you want on your pages. Approvals, runs, health, lessons and every setting are always on. A widget marked Needs setup still installs; its card says what it needs and it starts working once that is in place.</p>';
      var PC = window.ConucoPickCards;
      if (!PC) { el.innerHTML = h; return; }
      h += PC.html(d, function (g, x) { return x.on; }) + '<div class="pk-bar"><span class="pk-dirty" data-dirty></span><button class="w-btn go" data-save>Save</button></div>';
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var start = JSON.stringify(PC.collect(el)), dirty = one(el, "[data-dirty]");
      PC.wire(el, function () { el.__dirty = true; var n = 0, a = JSON.parse(start), b = PC.collect(el); Object.keys(b).forEach(function (k) { n += a[k] !== b[k]; });
        dirty.textContent = n ? n + " change" + (n > 1 ? "s" : "") + " not saved yet" : ""; });
      one(el, "[data-save]").onclick = function () { this.disabled = true; var want = PC.collect(el);
        if (!Object.keys(want).length) { el.__dirty = false; el.__msg = ["w-err", "The widget list did not load. It has been reloaded; press Save again."]; return reload(el, me, ctx, FEEDS); }
        ctx.submit("ad-picks", {picks: want}).then(function (r) { if (r && r.ok) { location.reload(); } else { el.__dirty = false; el.__msg = ["w-err", (r && r.error) || "Not saved."]; reload(el, me, ctx, FEEDS); } }); };
    }
  };
  ConucoWidgets.register("ad-picker", me);
})();
