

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
  var FEEDS = ["ad_work"];
  var NAMES = {backlog: "Backlog", blocked: "Blocked", active: "Active", review: "Review", done: "Done"};
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_work; if (!d) { return none(el, "The work board"); }
      if (busy(el)) { return; }
      var L = d.lanes || {}, mine = arr(d.mine);
      var h = '<div class="w-grid">' + tile("Backlog", L.backlog || 0, "", "backlog") + tile("Active", L.active || 0, "", "active") +
        tile("Done", L.done || 0, "", "done") + tile("Waiting on you", d.waiting_on_you || 0, d.waiting_on_you ? "w-warn" : "w-ok") + "</div>";
      if (ctx.compact) { el.innerHTML = h; wire(el); return; }
      h += '<div class="w-sub">Add a work item</div><div class="w-row"><input data-f="title" maxlength="200" placeholder="What needs doing" aria-label="Title">' +
        '<select data-f="status" aria-label="Lane">' + d.statuses.map(function (s) { return '<option value="' + esc(s) + '">' + esc(NAMES[s] || s) + "</option>"; }).join("") + "</select>" +
        '<button class="w-btn go" data-add>Add</button></div><textarea data-f="note" rows="2" maxlength="2000" placeholder="Notes (optional)" aria-label="Notes"></textarea>';
      var show = mine.slice(0, 6);
      if (show.length) {
        h += '<div class="w-sub">Your newest items</div>' + show.map(function (x, i) {
          return '<div class="w-box w-item"><div class="w-row"><button class="w-linkbtn" data-card="' + esc(x.ID) + '">' + esc(x.Task) + '</button><span class="w-muted">' + esc(when(ctx, x.Updated)) + "</span>" +
            '<select data-mv="' + i + '" aria-label="Move">' + d.statuses.map(function (s) { return '<option value="' + esc(s) + '"' + (NAMES[s].toLowerCase() === String(x.Status).toLowerCase() || (s === "backlog" && x.Status === "Ready") || (s === "active" && x.Status === "Working") ? " selected" : "") + ">" + esc(NAMES[s] || s) + "</option>"; }).join("") + "</select></div></div>";
        }).join("");
        if (mine.length > show.length) { h += '<button class="w-linkbtn" data-more>and ' + (mine.length - show.length) + " more</button>"; }
      } else {
        h += '<div class="w-note">No items of yours yet. Agents add theirs as JSON files in ~/.conuco/agents/&lt;agent&gt;/work/ (see Library, How it works).</div>';
      }
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? x.value : ""; };
      one(el, "[data-add]").onclick = function () { this.disabled = true; send(el, me, ctx, FEEDS, "ad-work", {title: f("title"), status: f("status"), note: f("note")}, "Added."); };
      all(el, "[data-mv]").forEach(function (s) { s.onchange = function () { var x = show[+s.getAttribute("data-mv")]; send(el, me, ctx, FEEDS, "ad-work", {id: x.id, status: s.value}, "Moved to " + NAMES[s.value] + "."); }; });
      var mb = one(el, "[data-more]"); if (mb) { mb.onclick = function () { ctx.detail({kind: "Work items", title: mine.length + " of your items", table: {head: ["Item", "Status", "Updated"], rows: mine.map(function (x) { return [x.Task, x.Status, when(ctx, x.Updated)]; })}}); }; }
    }
  };
  ConucoWidgets.register("ad-work", me);
})();
