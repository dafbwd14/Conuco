

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("roles-view", {
    render: function (el, data) {
      var r = data.roles;
      if (!r) { el.innerHTML = "<div class=\"w-muted\">Roles are shown on the admin and test sites.</div>"; return; }
      var h = "<table class=\"w-table\"><tr><th>Role</th><th>Product</th><th>Scope</th><th>Can</th><th>Tabs</th></tr>" + arr(r.roles).map(function (x) {
        return "<tr><td><b>" + esc(x.label) + "</b></td><td>" + esc(x.product) + "</td><td>" + esc(x.scope) + "</td><td>" + arr(x.can).map(function (c) { return "<span class=\"w-pill\">" + esc(c) + "</span>"; }).join("") + arr(x.cannot).map(function (c) { return "<span class=\"w-pill w-err\">no " + esc(c) + "</span>"; }).join("") + "</td><td class=\"w-mono\">" + esc(arr(x.tabs).join(", ")) + "</td></tr>";
      }).join("") + "</table>";
      var cd = r.command_demo || {};
      if (cd.troop) {
        var c = cd.squadron.counts || {};
        h += "<div class=\"w-sub\">Command view (" + esc(cd.note) + ")</div><div class=\"w-grid\"><div class=\"w-box\"><b>Troop " + esc(cd.troop.unit) + "</b> (names)<br>" + arr(cd.troop.soldiers).map(function (s) { return esc(s.name) + ": " + esc(s.state); }).join("<br>") + "</div>" +
          "<div class=\"w-box\"><b>Squadron " + esc(cd.squadron.unit) + "</b> (counts only)<br>Qualified " + esc(c.qualified) + "<br>Requal within " + esc(cd.squadron.requal_window_days) + " days " + esc(c.requal) + "<br>Delinquent " + esc(c.delinquent) + "<br>Enrolled " + esc(c.enrolled) + "</div></div>";
      }
      h += "<div class=\"w-note\">Use View as in the header to see the menu each role gets. Accounts and sign-in per user come with the instance's OIDC broker; the first system admin is created by the customer intake.</div>";
      el.innerHTML = h;
    }
  });
})();
