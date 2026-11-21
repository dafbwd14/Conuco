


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
  var FEEDS = ["ad_docs"];
  var kb = function (n) { n = +n || 0; return n < 1024 ? n + " B" : n < 1048576 ? Math.round(n / 1024) + " KB" : (n / 1048576).toFixed(1) + " MB"; };
  function openDoc(ctx, p, shipped) {
    ctx.submit("ad-doc", {path: p, shipped: !!shipped}).then(function (r) {
      if (!r || !r.ok) { ctx.detail({kind: "Document", title: p, note: (r && r.error) || "Could not open it."}); return; }
      ctx.detail({kind: shipped ? "Guide" : "Note", title: r.title, sub: (shipped ? "docs/" : "~/.conuco/docs/") + r.path, text: [["", r.text + (r.cut ? "\n\n(cut at 200 KB)" : "")]]});
    });
  }
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_docs; if (!d) { return none(el, "Docs"); }
      var o = ctx.opts || {}, folder = o.folder, files = arr(d.files), shelves = arr(d.shelves), shipped = arr(d.shipped);
      if (folder) { files = files.filter(function (f) { return f.folder === folder; }); }
      var where = d.root + (folder ? "/" + folder : "");
      var h = '<div class="w-grid">' + tile(folder ? "Notes in " + folder : "Your notes", folder ? files.length : d.count) +
        (folder ? "" : tile("Shelves", shelves.length) + tile("Guides that ship", shipped.length, "", "help")) + "</div>";
      if (!folder && shelves.length && !ctx.compact) {
        h += '<div class="w-sub">Shelves</div><div class="w-row">' + shelves.slice(0, 12).map(function (s, i) { return '<button class="w-btn" data-sh="' + i + '">' + esc(s.name) + " <b>" + s.count + "</b></button>"; }).join("") + "</div>";
      }
      var show = files.slice(0, ctx.compact ? 3 : 8);
      if (show.length) {
        h += '<div class="w-sub">Newest</div>' + show.map(function (f, i) { return '<div class="w-box w-click w-item" data-f="' + i + '"><b>' + esc(f.title) + '</b> <span class="w-muted">' + esc(f.path) + ", " + kb(f.bytes) + ", " + esc(when(ctx, f.modified)) + "</span></div>"; }).join("");
        if (files.length > show.length && !ctx.compact) { h += '<button class="w-linkbtn" data-all>and ' + (files.length - show.length) + " more</button>"; }
      } else {
        h += '<div class="w-note">Nothing here yet. Drop .md or .txt files in ' + esc(where) + (folder ? "" : "; each folder becomes a shelf (research/ shows on Library, Research)") + ". Nothing is uploaded anywhere.</div>";
      }
      if (!folder && !ctx.compact && shipped.length) {
        h += '<div class="w-sub">Guides that ship with Conuco</div><div class="w-row">' + shipped.map(function (s, i) { return '<button class="w-btn" data-sp="' + i + '">' + esc(s.title) + "</button>"; }).join("") + "</div>";
      }
      el.innerHTML = h; wire(el);
      all(el, "[data-f]").forEach(function (b) { b.onclick = function () { openDoc(ctx, show[+b.getAttribute("data-f")].path); }; });
      all(el, "[data-sp]").forEach(function (b) { b.onclick = function () { openDoc(ctx, shipped[+b.getAttribute("data-sp")].path, true); }; });
      var list = function (title, rows) { ctx.detail({kind: "Notes", title: title, table: {head: ["Note", "File", "Size", "Changed"], rows: rows.slice(0, 300).map(function (f) { return [f.title, f.path, kb(f.bytes), when(ctx, f.modified)]; })}, note: "Open a note from the page, or read it in " + d.root + "."}); };
      all(el, "[data-sh]").forEach(function (b) { b.onclick = function () { var s = shelves[+b.getAttribute("data-sh")]; list(s.name + ": " + s.count + " notes", arr(d.files).filter(function (f) { return f.folder === s.folder; })); }; });
      var ab = one(el, "[data-all]"); if (ab) { ab.onclick = function () { list(files.length + " notes", files); }; }
    }
  };
  ConucoWidgets.register("ad-docs", me);
})();
