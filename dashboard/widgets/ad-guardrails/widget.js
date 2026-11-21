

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

  var FEEDS = ["ad_guardrails"];
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_guardrails; if (!d) { return none(el, "Guardrails"); }
      var doc = d.doc || {}, eff = (d.effective || {}).effective || {}, en = d.enforcement || {}, lv = en.guardrails || {}, pre = (d.saved || {}).preset || "medium";
      var rows = arr(doc.floor).map(function (x) { return [x, true]; }).concat(arr(doc.settings).map(function (x) { return [x, false]; }));
      var n = {enforced: 0, "partly enforced": 0, advisory: 0};
      arr(en.rules).forEach(function (r) { n[r.level] = (n[r.level] || 0) + 1; });
      rows.forEach(function (r) { if (eff[r[0].id]) { var l = (lv[r[0].id] || {}).level || "advisory"; n[l] = (n[l] || 0) + 1; } });
      var h = '<div class="w-grid">' + tile("Level", pre[0].toUpperCase() + pre.slice(1)) + tile("Enforced", n.enforced, "w-ok") + tile("Partly enforced", n["partly enforced"]) + tile("Advisory", n.advisory, "", "", "agents follow these") + "</div>";
      if (ctx.compact) { el.innerHTML = h; return; }
      h += '<div class="w-row">Level: ' + ["low", "medium", "high"].map(function (p) { return '<label style="display:inline"><input type="radio" name="adg" value="' + p + '"' + (p === pre ? " checked" : "") + "> " + p + "</label>"; }).join(" ") + ' <button class="w-btn go" data-save="1">Save</button></div>';
      h += '<div class="w-sub">What the dashboard itself does</div><table class="w-table">' + arr(en.rules).map(function (r) { return "<tr><td>" + esc(r.text) + '</td><td><span class="w-pill' + (r.level === "enforced" ? " lock" : "") + '">' + esc(r.level) + "</span></td></tr>"; }).join("") + "</table>";
      var onN = rows.filter(function (r) { return eff[r[0].id]; }).length;
      h += '<div class="w-row"><button type="button" class="w-btn" data-each="1">How each guardrail is handled (' + onN + " on of " + rows.length + ")</button></div>";
      h += '<div class="w-note">Agents read the effective guardrails from ' + esc(d.file) + " (CONUCO_GUARDRAILS). " + esc(doc.rule) + "</div>";
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      one(el, "[data-each]").onclick = function () { ctx.detail({kind: "Guardrails", title: pre[0].toUpperCase() + pre.slice(1) + " level: " + onN + " of " + rows.length + " on",
        table: {head: ["Guardrail", "On", "Level", "How"], rows: rows.map(function (r) { var l = lv[r[0].id] || {level: "advisory", how: ""}; return [r[0].text + (r[1] ? " (floor)" : ""), eff[r[0].id] ? "on" : "off", l.level, l.how]; })},
        note: "Advisory guardrails are written to " + d.file + " for agents to follow; the dashboard cannot check them."}); };
      one(el, "[data-save]").onclick = function () { var r = all(el, 'input[name="adg"]').filter(function (x) { return x.checked; })[0]; send(el, me, ctx, FEEDS, "guardrails-save", {preset: r ? r.value : "medium"}, "Saved."); };
    }
  };
  ConucoWidgets.register("ad-guardrails", me);
})();
