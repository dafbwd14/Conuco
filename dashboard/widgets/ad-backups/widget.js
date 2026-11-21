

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

  var FEEDS = ["ad_backups"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_backups; if (!d) { return none(el, "Backups"); }
      var bs = arr(d.backups), last = bs[0], rel = arr(d.releases);
      var h = '<div class="w-grid">' + tile("Running version", d.running || "") + tile("Last backup", last ? when(ctx, last.at) : "never", last ? "" : "w-warn") +
        '<div class="w-box w-click" data-list="1"><div class="w-muted">Backups kept</div><div class="w-big">' + bs.length + '</div><div class="w-note">' + esc(d.folder) + "</div></div></div>";
      if (ctx.compact) { el.innerHTML = h; bindList(); return; }
      h += '<div class="w-row"><button class="w-btn go" data-make="1">Make a backup now</button></div>';
      h += '<div class="w-sub">Restore</div><div class="w-note">Stop the dashboard, then run:</div><pre>' + esc(d.restore) + "</pre><div class=\"w-note\">The folder it replaces is kept beside it (.before-restore-...).</div>";
      h += '<div class="w-sub">Updates</div><div class="w-note">' + esc(d.update) + "</div>";
      if (rel[0]) { h += '<div class="w-box"><b>' + esc(rel[0].version) + "</b> " + esc(rel[0].date || "") + " " + esc(rel[0].title || "") + "<pre>" + esc(rel[0].body) + "</pre></div>"; }
      if (rel.length > 1) { h += '<div class="w-row"><button type="button" class="w-linkbtn" data-older="1">' + (rel.length - 1) + " older release(s)</button></div>"; }
      el.innerHTML = h + msg(el); el.__msg = null; bindList();
      var mk = one(el, "[data-make]"); mk.onclick = function () { mk.disabled = true; send(el, me, ctx, FEEDS, "ad-backup", {}, "Backup made."); };
      var o = one(el, "[data-older]"); if (o) { o.onclick = function () { ctx.detail({kind: "Release notes", title: "Older releases", text: rel.slice(1).map(function (r) { return [r.version + " " + (r.date || ""), r.body]; })}); }; }
      function bindList() { var b = one(el, "[data-list]"); if (b) { b.onclick = function () { ctx.detail({kind: "Backups", title: bs.length + " backups in " + d.folder, table: {head: ["File", "Made", "Size"], rows: bs.map(function (x) { return [x.name, when(ctx, x.at), Math.round(x.bytes / 1024) + " KB"]; })}, note: bs.length ? "" : "No backups yet."}); }; } }
    }
  };
  ConucoWidgets.register("ad-backups", me);
})();
