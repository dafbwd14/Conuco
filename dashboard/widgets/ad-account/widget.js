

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

  var me = {
    render: function (el, data, ctx) {
      if (el.__ready && busy(el)) { return; }
      fetch("/api/auth/me", {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (j) {
        if (!j.ok) { el.innerHTML = '<div class="w-muted">Sign-in is off on this dashboard, so there is no account to manage.</div>'; return; }
        var a = j.data;
        var h = '<div class="w-grid">' + tile("Signed in as", a.name) + tile("Role", a.role === "owner" ? "System admin" : a.role) + tile("Sessions", a.session_hours + " h", "", "", "at most; " + a.idle_hours + " h idle signs you out") + "</div>";
        h += '<div class="w-sub">Change password</div><div class="w-fields"><label class="w-fld"><span class="w-fl">Current password</span><input data-f="cur" type="password" placeholder="current password" autocomplete="current-password" size="22"><small class="w-fh">The one you sign in with now.</small></label><label class="w-fld"><span class="w-fl">New password</span><input data-f="new1" type="password" placeholder="new password (' + esc(a.min_password) + '+ characters)" autocomplete="new-password" size="26"><small class="w-fh">At least the length shown.</small></label><label class="w-fld"><span class="w-fl">New password again</span><input data-f="new2" type="password" placeholder="new password again" autocomplete="new-password" size="22"><small class="w-fh">Type it once more to confirm.</small></label><button class="w-btn go" data-pw="1">Change</button></div>' +
          '<div class="w-note">Changing the password signs out every other session of this account.</div>';
        h += '<div class="w-sub">Sign out everywhere</div><div class="w-row"><button class="w-btn" data-all="1">Sign out of every browser</button></div>';
        h += '<div class="w-sub">Setup guide</div><div class="w-row"><button class="w-btn" data-guide="1">Open the setup guide again</button></div>';
        if (a.single) { h += '<div class="w-note">This dashboard has one admin account. Forgot the password? Stop the dashboard and delete ~/.conuco/accounts.json; the next start asks for a new account.</div>'; }
        el.innerHTML = h + msg(el); el.__msg = null; el.__ready = true; wire(el);
        var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? x.value : ""; };
        var post = function (path, body) { return fetch(path, {method: "POST", headers: {"Content-Type": "application/json", "X-Conuco": "1"}, body: JSON.stringify(body)}).then(function (r) { return r.json(); }); };
        one(el, "[data-pw]").onclick = function () {
          var pw = f("new1");
          if (pw !== f("new2")) { el.__dirty = false; el.__msg = ["w-err", "The two new passwords differ."]; return me.render(el, data, ctx); }
          post("/api/auth/password", {current: f("cur"), password: pw}).then(function (r) { el.__dirty = false; el.__msg = r.ok ? ["w-ok", "Password changed. Other sessions are signed out."] : ["w-err", r.error || "That did not work."]; me.render(el, data, ctx); });
        };
        one(el, "[data-guide]").onclick = function () { post("/api/ad/onboarding", {action: "restart"}).then(function () { location.hash = "home"; }); };
        one(el, "[data-all]").onclick = function () { post("/api/auth/signout-all", {}).then(function () { location.href = "/login"; }); };
      }, function () { el.innerHTML = '<div class="w-muted">The account is not available.</div>'; });
    }
  };
  ConucoWidgets.register("ad-account", me);
})();
