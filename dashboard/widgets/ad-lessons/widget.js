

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

  var FEEDS = ["ad_lessons"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_lessons; if (!d) { return none(el, "Lessons"); }
      var c = d.counts || {}, ls = arr(d.lessons), prop = ls.filter(function (x) { return x.status === "proposed"; });
      var h = '<div class="w-grid">' + tile("To review", c.proposed || 0, c.proposed ? "w-warn" : "w-ok") +
        '<div class="w-box w-click" data-st="adopted"><div class="w-muted">Adopted</div><div class="w-big">' + (c.adopted || 0) + "</div></div>" +
        '<div class="w-box w-click" data-st="rejected"><div class="w-muted">Rejected</div><div class="w-big">' + (c.rejected || 0) + "</div></div></div>";
      ls.filter(function (x) { return x.status === "conflict"; }).forEach(function (x) { h += '<div class="w-note w-warn">' + esc(x.agent) + ", " + esc(x.id) + ": " + esc(x.conflict) + ".</div>"; });
      if (ctx.opts && ctx.opts.adopted) {
        var ad = ls.filter(function (x) { return x.status === "adopted"; });
        h += ad.length ? '<div class="w-sub">Adopted lessons</div>' + ad.slice(0, ctx.compact ? 3 : 20).map(function (x, i) { return '<div class="w-box w-click w-item" data-ad="' + i + '"><b>' + esc(x.title) + '</b> <span class="w-pill">' + esc(x.agent) + "</span></div>"; }).join("")
          : '<div class="w-note">No adopted lessons yet. Review proposed ones on Workbench, Lessons queue.</div>';
        el.innerHTML = h;
        all(el, "[data-ad]").forEach(function (b) { b.onclick = function () { var x = ad[+b.getAttribute("data-ad")]; ctx.detail({kind: "Lesson", title: x.title, sub: "from " + x.agent + ", adopted by " + (x.by || "") + " " + when(ctx, x.decided), text: [["Lesson", x.body]]}); }; });
        all(el, "[data-st]").forEach(function (b) { b.onclick = function () { location.hash = "lessons-queue"; }; });
        return;
      }
      if (!ctx.compact) {
        h += prop.slice(0, 8).map(function (x, i) { return '<div class="w-box w-item"><div class="w-row"><b>' + esc(x.title) + '</b><span class="w-pill">' + esc(x.agent) + '</span><span class="w-muted">' + esc(when(ctx, x.at)) + "</span></div>" +
          (x.body ? '<div class="w-note">' + esc(x.body) + "</div>" : "") + (x.conflict ? '<div class="w-note w-warn">This lesson is ' + esc(x.conflict) + ".</div>" : "") + '<div class="w-row"><button class="w-btn go" data-l="' + i + '" data-s="adopted">Adopt</button><button class="w-btn" data-l="' + i + '" data-s="rejected">Reject</button></div></div>'; }).join("");
        if (!prop.length) { h += '<div class="w-note">Nothing to review. When an agent learns something, it shows up here for you to adopt or reject. Adopting one makes it available to agents that read lessons.</div>'; }
      }
      el.innerHTML = h + msg(el); el.__msg = null;
      all(el, "[data-l]").forEach(function (b) { b.onclick = function () { b.disabled = true; send(el, me, ctx, FEEDS, "ad-lesson", {key: prop[+b.getAttribute("data-l")].key, status: b.getAttribute("data-s")}, "Saved."); }; });
      all(el, "[data-st]").forEach(function (b) { b.onclick = function () { var s = b.getAttribute("data-st"), rows = ls.filter(function (x) { return x.status === s; });
        ctx.detail({kind: "Lessons", title: rows.length + " " + s, table: {head: ["Lesson", "Agent", "By", "When"], rows: rows.map(function (x) { return [x.title, x.agent, x.by, when(ctx, x.decided)]; })}, note: rows.length ? "" : "None yet."}); }; });
    }
  };
  ConucoWidgets.register("ad-lessons", me);
})();
