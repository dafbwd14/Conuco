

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
  var FEEDS = ["ad_runbook"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_runbook; if (!d) { return none(el, "The runbook"); }
      var h = '<div class="w-note">Built ' + esc(when(ctx, d.built)) + " from Conuco " + esc(d.version) + ". Your data lives in " + esc(d.home) + ".</div>";
      h += '<div class="w-grid">' + arr(d.procedures).map(function (p) { return '<div class="w-box"><b>' + esc(p.title) + "</b><ol>" + arr(p.steps).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ol></div>"; }).join("") + "</div>";
      h += '<div class="w-sub">What runs</div>' + arr(d.runs).map(function (r) { return '<div class="w-row"><b>' + esc(r.what) + '</b><span class="w-muted">' + esc(r.how) + '</span><span class="w-pill">' + esc(r.state) + "</span></div>"; }).join("") +
        '<div class="w-note">' + d.agents_on + " of " + d.agents + " agents turned on.</div>";
      if (arr(d.docs).length) { h += '<div class="w-sub">Guides on disk</div><div class="w-row">' + d.docs.map(function (x) { return '<span class="w-pill">' + esc(x) + "</span>"; }).join("") + '</div><div class="w-note">Read them on Library, Docs and brain.</div>'; }
      el.innerHTML = h; wire(el);
    }
  };
  ConucoWidgets.register("ad-runbook", me);
})();
