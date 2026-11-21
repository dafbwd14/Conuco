

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("killswitch", {
    render: function (el, data, ctx) {
      var k = data.killswitch;
      if (!k) { el.innerHTML = "<div class=\"w-muted\">The kill switch is run from the admin site.</div>"; return; }
      var s = k.state || {}, on = !!s.active;
      var h = "<div class=\"w-row\"><span class=\"w-big " + (on ? "w-err" : "w-ok") + "\">" + (on ? "STOPPED" : "Running") + "</span>" +
        (s.at ? "<span class=\"w-muted\">since " + esc(ctx && ctx.fmt ? ctx.fmt(s.at) : s.at) + "</span>" : "") +
        (s.note ? "<span class=\"w-err\">" + esc(s.note) + "</span>" : "") + "</div>";
      h += "<div class=\"w-row\">" + (on ? "<button class=\"w-btn go\" data-act=\"off\">Resume everything</button>" : "<button class=\"w-btn go\" data-act=\"stop\">Stop everything</button>") + "<span class=\"w-msg\"></span></div>";
      h += "<div class=\"w-sub\">What it stops</div><ul>" + arr(k.stops).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>";
      if (on) {
        h += "<div class=\"w-sub\">Resume one at a time</div><table class=\"w-table\"><tr><th>Job</th><th></th></tr>" + arr(k.jobs).map(function (j) {
          var back = arr(s.resumed).indexOf(j) >= 0;
          return "<tr><td class=\"w-mono\">" + esc(j.replace("com.conuco.", "")) + "</td><td>" + (back ? "<span class=\"w-ok\">resumed</span>" : "<button class=\"w-btn\" data-resume=\"" + esc(j) + "\">Resume</button>") + "</td></tr>";
        }).join("") + "</table>";
      }
      var bh = k.by_hand || {};
      h += "<div class=\"w-sub\">By hand (this switch cannot reach them)</div><div class=\"w-box\">" + esc(bh.bots_and_email) + "<br>" + esc(bh.cloud_note) + "<div class=\"w-row\">" + arr(bh.cloud_tasks).map(function (t) { return "<span class=\"w-pill\">" + esc(t) + "</span>"; }).join("") + "</div></div>";
      el.innerHTML = h;
      var msg = el.querySelector ? el.querySelector(".w-msg") : null;
      var send = function (body) { ctx.submit("killswitch-set", body).then(function (r) { if (msg) { msg.className = "w-msg " + (r.ok && r.saved ? "w-ok" : "w-err"); msg.textContent = r.ok && r.saved ? (r.nas_flag ? "Done." : "Done; the NAS flag could not be written.") : (arr(r.problems).join("; ") || r.error); } }); };
      all(el, "[data-act]").forEach(function (b) { b.onclick = function () { send({act: b.getAttribute("data-act")}); }; });
      all(el, "[data-resume]").forEach(function (b) { b.onclick = function () { send({act: "resume", name: b.getAttribute("data-resume")}); }; });
    }
  });
})();
