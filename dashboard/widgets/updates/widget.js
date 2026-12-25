

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };

  function latestBox(l, running) {
    l = l || {};
    var L = l.latest;
    if (L && !/^https:\/\/github\.com\/dafbwd14\/Conuco\/[A-Za-z0-9\/._-]*$/.test(String(L.notes_url))) { L.notes_url = "https://github.com/dafbwd14/Conuco/releases"; }
    var word = {off: "Check off", checking: "Checking", unreachable: "Not reachable"}[l.state];
    var big = L ? L.version : (word || "Unknown"), note = L ? (l.newer ? "Newer than " + esc(running) + ". " : "You are up to date. ") +
      '<a href="' + esc(L.notes_url) + '" target="_blank" rel="noopener noreferrer">What is new</a>'
      : l.state === "off" ? "Turned off below." : l.state === "unreachable" ? "GitHub could not be read; it tries again in an hour." : "The first check runs now.";
    return "<div class=\"w-box\"><div class=\"w-muted\">Latest published</div><div class=\"w-big\">" + esc(big) + "</div><div class=\"w-note\">" + note + "</div></div>";
  }
  ConucoWidgets.register("updates", {
    render: function (el, data, ctx) {
      var u = data.updates;
      if (!u) { el.innerHTML = "<div class=\"w-muted\">Updates are managed on the admin site by the owner.</div>"; return; }
      if (el.__ready) { return; }
      el.__ready = true;
      var s = u.settings, n = u.notice || {}, p = u.plan || {};
      var h = "<div class=\"w-grid\"><div class=\"w-box\"><div class=\"w-muted\">Running</div><div class=\"w-big\">" + esc(u.running) + "</div><div class=\"w-note\">" + esc(n.date || "") + " " + esc(String(n.title || "").slice(0, 120)) + "</div></div>" +
        "<div class=\"w-box\"><div class=\"w-muted\">Plan now</div><div class=\"w-big\">" + esc(p.action) + "</div><div class=\"w-note\">Channel target " + esc(p.target) + (p.in_window ? ", inside the window" : ", outside the window") + "</div></div>" +
        latestBox(u.latest, u.running) +
        "<div class=\"w-box\"><div class=\"w-muted\">Rollback puts back</div><div class=\"w-big\">" + esc(u.rollback_to || "nothing older") + "</div><div class=\"w-note\">" + esc(u.rollback) + "</div></div></div>";
      h += "<div class=\"w-sub\">Channel</div>" + Object.keys(u.channels).map(function (k) { var c = u.channels[k]; return "<label class=\"w-row\"><input type=\"radio\" name=\"ch\" value=\"" + esc(k) + "\"" + (s.channel === k ? " checked" : "") + "> <b>" + esc(c.label) + "</b> <span class=\"w-muted\">" + esc(c.who) + "; " + esc(c.source) + (c.version ? ", " + esc(c.version) : "") + "</span></label>"; }).join("");
      h += "<div class=\"w-sub\">Schedule and maintenance window</div><div class=\"w-row\"><label><span>Check day</span><select data-k=\"check_day\">" + ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].map(function (d) { return "<option" + (d === s.check_day ? " selected" : "") + ">" + d + "</option>"; }).join("") + "</select></label>" +
        ["check_time", "window_start", "window_end"].map(function (k) { return "<label><span>" + esc(k.replace("_", " ")) + "</span><input data-k=\"" + k + "\" size=\"6\" value=\"" + esc(s[k]) + "\"></label>"; }).join("") + "</div>";
      h += "<div class=\"w-sub\">New versions</div><label class=\"w-row\"><input type=\"checkbox\" data-n=\"notify_new\"" + (s.notify_new === false ? "" : " checked") +
        "> <span>Tell me when a new version is out <span class=\"w-muted\">(reads one public file on GitHub once a day; sends nothing about this install)</span></span></label>";
      h += "<div class=\"w-row\"><button class=\"w-btn go\" data-act=\"save\">Save update settings</button><span class=\"w-msg\"></span></div><div class=\"w-note\">Automatic install is always off: an admin installs inside the window, and can roll back.</div>";
      el.innerHTML = h;
      el.querySelector("[data-act=save]").onclick = function () {
        var body = {channel: (el.querySelector("input[name=ch]:checked") || {}).value || s.channel}, msg = el.querySelector(".w-msg");
        all(el, "[data-k]").forEach(function (i) { body[i.getAttribute("data-k")] = i.value; });
        var nn = el.querySelector("[data-n=notify_new]"); if (nn) { body.notify_new = !!nn.checked; }
        ctx.submit("updates-save", {settings: body}).then(function (r) { msg.className = "w-msg " + (r.ok && r.saved ? "w-ok" : "w-err"); msg.textContent = r.ok && r.saved ? "Saved." : (arr(r.problems).join("; ") || r.error); });
      };
    }
  });
})();
