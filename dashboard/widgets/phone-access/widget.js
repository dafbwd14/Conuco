



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  ConucoWidgets.register("phone-access", {
    render: function (el, data, ctx) {
      var m = data.mobile;
      if (!m) { el.innerHTML = "<div class=\"w-muted\">Phone app status is not available on this site.</div>"; return; }
      var sm = m.smoke || {}, live = m.live || {};
      var key = JSON.stringify([m.state, m.detail, m.cert_days_left, sm.at, live.ok]);
      if (el.__k === key) { return; }
      el.__k = key;
      var box = function (label, big, note, act) {
        return "<button class=\"w-box\" data-act=\"" + act + "\"><div class=\"w-muted\">" + esc(label) + "</div><div class=\"w-big\">" + esc(big) +
          "</div><div class=\"w-note\">" + esc(note) + "</div></button>";
      };
      var h = "<div class=\"w-head\"><span class=\"dot " + esc(m.state) + "\"></span> " + esc(m.detail) + "</div>";
      if (m.on) {
        h += "<div class=\"w-grid\">" +
          box("Private network", live.ok ? "Answers" : "No answer", live.detail || "", "net") +
          box("Certificate", m.cert_days_left == null ? "Unknown" : m.cert_days_left + " days", "Renews when you run apply again", "cert") +
          box("Smoke test", sm.total ? sm.passed + " of " + sm.total : "Not run", sm.at ? String(sm.at).slice(0, 16).replace("T", " ") : "", "smoke") +
          "</div>";
      } else {
        h += "<div class=\"w-grid\">" + box("Phone app", "Off", "Picked at deployment; change it here any time", "how") + "</div>";
      }
      el.innerHTML = h;
      Array.prototype.forEach.call(el.querySelectorAll("[data-act]"), function (b) {
        b.onclick = function () {
          if (!ctx.detail) { return; }
          var a = b.getAttribute("data-act");
          if (a === "smoke") {
            ctx.detail({kind: "Phone app", title: "Smoke test " + (sm.total ? sm.passed + " of " + sm.total : "not run"), state: m.state,
              table: {head: ["Test", "Result", "Detail"], rows: (sm.results || []).map(function (r) { return [r.test, r.ok ? "PASS" : "FAIL", r.detail]; })},
              note: "Run it again on the machine: bash dashboard/mobile/phone-setup.sh smoke"});
            return;
          }
          ctx.detail({kind: "Phone app", title: m.on ? "On" : "Off", state: m.state, sub: m.detail,
            facts: [["Open on a phone", m.dashboard_url], ["Set up a phone", m.enrol_url], ["Tailnet address", m.addr],
                    ["Names", (m.names || []).join(", ")], ["CA fingerprint (SHA-256)", m.ca_fingerprint],
                    ["Certificate days left", m.cert_days_left], ["CA days left", m.ca_days_left], ["Live check", live.detail],
                    ["Set up", m.applied_at]],
            text: [["Turn it on", m.turn_on], ["Turn it off", m.turn_off],
                   ["Who can open it", "Only devices enrolled in this instance's own Headscale, within its access rules. Read-only: approvals and every other change stay on the machine. A lost phone: remove it from Headscale; the app keeps no dashboard data on the phone."]]});
        };
      });
    }
  });
})();
