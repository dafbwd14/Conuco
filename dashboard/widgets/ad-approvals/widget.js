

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

  var FEEDS = ["ad_approvals"];
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_approvals; if (!d) { return none(el, "Approvals"); }
      var w = arr(d.waiting), done = arr(d.decided);
      var cnt = function (w) { return done.filter(function (x) { return x.decision === w; }).length; };
      var ok = cnt("approved"), no = cnt("rejected"), ex = cnt("expired"), other = done.length - ok - no - ex;
      var total = d.waiting_count || w.length, pages = Math.max(1, Math.ceil(w.length / 8)), pg = Math.min(el.__page || 0, pages - 1), base = pg * 8;
      var h = '<div class="w-grid">' + tile("Waiting on you", total, total ? "w-warn" : "w-ok") +
        '<div class="w-box w-click" data-decided="1"><div class="w-muted">Decided</div><div class="w-big">' + done.length + '</div><div class="w-note">' + ok + " approved, " + no + " rejected" + (ex ? ", " + ex + " expired" : "") + (other ? ", " + other + " could not be answered or unknown" : "") + "</div></div></div>";
      if (ctx.compact) { if (w[0]) { h += '<div class="w-note">Oldest: ' + esc(w[0].agent) + ": " + esc(w[0].title) + "</div>"; } el.innerHTML = h; wire(el); bind(el, d, ctx); return; }
      if (!w.length) { h += '<div class="w-note">Nothing is waiting. When an agent needs your OK before it acts, the question shows up here.</div>'; }
      h += w.slice(base, base + 8).map(function (q, j) { var i = base + j;
        return '<div class="w-box w-item"><div class="w-row"><b>' + esc(q.title) + '</b><span class="w-pill">' + esc(q.agent) + "</span>" + (q.risk && q.risk !== "normal" ? '<span class="w-pill' + (q.risk === "high" ? " lock" : "") + '">' + esc(q.risk) + " risk</span>" : "") + '<span class="w-muted">' + esc(when(ctx, q.asked)) + "</span></div>" +
          (q.detail ? '<div class="w-note">' + esc(q.detail) + "</div>" : "") +
          (q.action || q.expires ? '<div class="w-note">' + (q.action ? "Wants to: " + esc(q.action) + ". " : "") + (q.expires ? "If you do not answer by " + esc(when(ctx, q.expires)) + ", the agent takes that as a no." : "") + "</div>" : "") +
          '<div class="w-row"><input data-note="' + i + '" placeholder="note (optional)" size="30"><button class="w-btn go" data-dec="approved" data-i="' + i + '">Approve</button><button class="w-btn" data-dec="rejected" data-i="' + i + '">Reject</button></div></div>';
      }).join("");
      if (w.length > 8) { h += '<div class="w-row"><span class="w-muted">Showing ' + (base + 1) + " to " + Math.min(base + 8, w.length) + " of " + w.length + ", oldest first.</span>" +
        '<button class="w-btn" data-pg="-1"' + (pg ? "" : " disabled") + ">Previous</button><button class=\"w-btn\" data-pg=\"1\"" + (pg < pages - 1 ? "" : " disabled") + ">Next</button></div>"; }
      if (total > w.length) { h += '<div class="w-note w-warn">' + (total - w.length) + " more are waiting than this page loaded; answer some and reload.</div>"; }
      el.innerHTML = h + msg(el); el.__msg = null; wire(el); bind(el, d, ctx);
      all(el, "[data-pg]").forEach(function (b) { b.onclick = function () { el.__page = pg + (+b.getAttribute("data-pg")); me.render(el, data, ctx); }; });
      all(el, "[data-dec]").forEach(function (b) { b.onclick = function () {
        var q = w[+b.getAttribute("data-i")], n = one(el, '[data-note="' + b.getAttribute("data-i") + '"]');
        b.disabled = true;
        send(el, me, ctx, FEEDS, "ad-approve", {agent: q.agent, id: q.id, rev: q.rev || "", decision: b.getAttribute("data-dec"), note: n ? n.value : ""}, b.getAttribute("data-dec") === "approved" ? "Approved." : "Rejected.");
      }; });
    }
  };
  function bind(el, d, ctx) {
    var b = one(el, "[data-decided]"); if (!b) { return; }
    b.onclick = function () { ctx.detail({kind: "Approvals", title: arr(d.decided).length + " decided",
      table: {head: ["Agent", "Question", "Decision", "By", "When"], rows: arr(d.decided).map(function (x) { return [x.agent, x.title, x.decision, x.by, when(ctx, x.at)]; })}, note: arr(d.decided).length ? "" : "Nothing decided yet."}); };
  }
  ConucoWidgets.register("ad-approvals", me);
})();
