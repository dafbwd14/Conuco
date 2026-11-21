

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("updates", {
    render: function (el, data, ctx) {
      var u = data.updates;
      if (!u) { el.innerHTML = "<div class=\"w-muted\">Updates are managed on the admin site by the owner.</div>"; return; }
      if (el.__ready) { return; }
      el.__ready = true;
      var s = u.settings, n = u.notice || {}, p = u.plan || {};
      var h = "<div class=\"w-grid\"><div class=\"w-box\"><div class=\"w-muted\">Running</div><div class=\"w-big\">" + esc(u.running) + "</div><div class=\"w-note\">" + esc(n.date || "") + " " + esc(String(n.title || "").slice(0, 120)) + "</div></div>" +
        "<div class=\"w-box\"><div class=\"w-muted\">Plan now</div><div class=\"w-big\">" + esc(p.action) + "</div><div class=\"w-note\">Channel target " + esc(p.target) + (p.in_window ? ", inside the window" : ", outside the window") + "</div></div>" +
        "<div class=\"w-box\"><div class=\"w-muted\">Rollback puts back</div><div class=\"w-big\">" + esc(u.rollback_to || "nothing older") + "</div><div class=\"w-note\">" + esc(u.rollback) + "</div></div></div>";
      h += "<div class=\"w-sub\">Channel</div>" + Object.keys(u.channels).map(function (k) { var c = u.channels[k]; return "<label class=\"w-row\"><input type=\"radio\" name=\"ch\" value=\"" + esc(k) + "\"" + (s.channel === k ? " checked" : "") + "> <b>" + esc(c.label) + "</b> <span class=\"w-muted\">" + esc(c.who) + "; " + esc(c.source) + (c.version ? ", " + esc(c.version) : "") + "</span></label>"; }).join("");
      h += "<div class=\"w-sub\">Schedule and maintenance window</div><div class=\"w-row\"><label><span>Check day</span><select data-k=\"check_day\">" + ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].map(function (d) { return "<option" + (d === s.check_day ? " selected" : "") + ">" + d + "</option>"; }).join("") + "</select></label>" +
        ["check_time", "window_start", "window_end"].map(function (k) { return "<label><span>" + esc(k.replace("_", " ")) + "</span><input data-k=\"" + k + "\" size=\"6\" value=\"" + esc(s[k]) + "\"></label>"; }).join("") + "</div>";
      h += "<div class=\"w-row\"><button class=\"w-btn go\" data-act=\"save\">Save update settings</button><span class=\"w-msg\"></span></div><div class=\"w-note\">Automatic install is always off: an admin installs inside the window, and can roll back.</div>";
      el.innerHTML = h;
      el.querySelector("[data-act=save]").onclick = function () {
        var body = {channel: (el.querySelector("input[name=ch]:checked") || {}).value || s.channel}, msg = el.querySelector(".w-msg");
        all(el, "[data-k]").forEach(function (i) { body[i.getAttribute("data-k")] = i.value; });
        ctx.submit("updates-save", {settings: body}).then(function (r) { msg.className = "w-msg " + (r.ok && r.saved ? "w-ok" : "w-err"); msg.textContent = r.ok && r.saved ? "Saved." : (arr(r.problems).join("; ") || r.error); });
      };
    }
  });
})();
