



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var editing = function (el) {   // do not redraw over what someone is typing
    var ae = typeof document !== "undefined" ? document.activeElement : null;
    return !!(ae && el.innerHTML && el.contains && el.contains(ae) && /^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName));
  };
  var STATES = ["not started", "signed in", "skipped"];
  var UI = { edit: {}, msg: {} };

  ConucoWidgets.register("cloud-onboarding", {
    render: function (el, data, ctx) {
      var o = data.onboarding;
      if (!o) { el.innerHTML = "<div class=\"w-muted\">The sign-in checklist is on the admin site.</div>"; return; }
      if (editing(el)) { return; }
      var ps = arr(o.providers), done = ps.filter(function (p) { return p.state === "signed in"; }).length;
      var h = "<p class=\"w-note\">This page is only for sign-ins.</p><ul class=\"w-note\">" + arr(o.rules).map(function (r) { return "<li>" + esc(r) + "</li>"; }).join("") + "</ul>" +
        "<div class=\"w-row\"><b>" + done + " of " + ps.length + " signed in</b></div><table class=\"w-table\"><tr><th>Step</th><th>Provider</th><th>How</th><th>State</th><th>Plan</th><th></th></tr>";
      h += ps.map(function (p, i) {
        var e = UI.edit[p.id] || { state: p.state, plan: p.plan || "" };
        return "<tr><td>" + (i + 1) + "</td><td><b>" + esc(p.title) + "</b>" + (p.keyref ? "<div class=\"w-muted\">Token: typed once on Setup, kept in the Keychain</div>" : "") + "</td><td class=\"w-muted\">" + esc(p.via) + "</td>" +
          "<td><select data-p=\"" + esc(p.id) + "\" data-k=\"state\">" + STATES.map(function (s) { return "<option" + (e.state === s ? " selected" : "") + ">" + esc(s) + "</option>"; }).join("") + "</select></td>" +
          "<td><input data-p=\"" + esc(p.id) + "\" data-k=\"plan\" size=\"10\" placeholder=\"Plus, Pro\" value=\"" + esc(e.plan) + "\"></td>" +
          "<td><button class=\"w-btn\" data-act=\"open\" data-url=\"" + esc(p.url) + "\">Open sign-in page</button> <button class=\"w-btn\" data-act=\"save\" data-p=\"" + esc(p.id) + "\">Save</button>" +
          (UI.msg[p.id] ? " <span class=\"w-msg\">" + esc(UI.msg[p.id]) + "</span>" : "") + "</td></tr>";
      }).join("") + "</table>";
      el.innerHTML = h;
      el.onchange = el.oninput = function (ev) {
        var pid = ev.target.getAttribute("data-p"), k = ev.target.getAttribute("data-k");
        if (!pid || !k) { return; }
        var p = ps.filter(function (x) { return x.id === pid; })[0] || {};
        var e = UI.edit[pid] = UI.edit[pid] || { state: p.state, plan: p.plan || "" };
        e[k] = ev.target.value;
      };
      el.onclick = function (ev) {
        var t = ev.target, a = t.getAttribute && t.getAttribute("data-act");
        if (a === "open") { ctx.open(t.getAttribute("data-url")); return; }
        if (a !== "save") { return; }
        var pid = t.getAttribute("data-p"), p = ps.filter(function (x) { return x.id === pid; })[0] || {};
        var e = UI.edit[pid] || { state: p.state, plan: p.plan || "" };
        ctx.submit("onboarding-save", { provider: pid, state: e.state, plan: e.plan }).then(function (r) {
          UI.msg[pid] = r && r.ok ? "Saved" : "Not saved: " + ((r && r.error) || "failed"); t.textContent = UI.msg[pid];
        }, function (err) { UI.msg[pid] = "Not saved: " + err; t.textContent = UI.msg[pid]; });
      };
    }
  });
})();
