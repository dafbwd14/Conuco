




(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var UI = { armed: "", msg: "", busy: false, card: "" };
  var STATE = { current: ["green", "Running its branch head"], behind: ["amber", "Running an older commit than its branch"],
    down: ["red", "Not answering"], unknown: ["grey", "Running, commit not known"] };

  function siteRow(s) {
    var h = s.health || {}, head = s.head || {}, st = STATE[s.state] || STATE.unknown;
    return "<tr><td><span class=\"w-pill\" style=\"border-color:" + esc(s.color) + ";color:" + esc(s.color) + "\">" + esc(s.label) + "</span></td>" +
      "<td class=\"w-mono\">" + esc(s.port) + "</td><td class=\"w-mono\">" + esc(s.branch) +
      (s.host_runtime === "container" ? " <span class=\"w-muted\">container</span>" : "") + "</td>" +
      "<td>" + (h.up ? esc(h.version || "?") + " <span class=\"w-mono\">" + esc(h.commit || "") + "</span>" : "<span class=\"w-muted\">down</span>") + "</td>" +
      "<td><span class=\"w-mono\">" + esc(head.short || "") + "</span> <span class=\"w-muted\">" + esc(String(head.subject || "").slice(0, 70)) + "</span></td>" +
      "<td><span class=\"w-dot w-" + st[0] + "\"></span>" + esc(st[1]) + "</td>" + laneCell(s.lane) + "</tr>";
  }


  var LANE = { ok: ["green", "OK"], degraded: ["amber", "Degraded"], down: ["red", "Down"], "not served yet": ["grey", "Older version"], unknown: ["grey", "Unknown"] };
  function laneCell(l) {
    l = l || {}; var st = LANE[l.state] || LANE.unknown, c = l.counts || {};
    var tip = l.last_error || l.error || "";
    var bits = [];
    if (typeof c.feeds_failing === "number" && c.feeds_failing) { bits.push(c.feeds_failing + " feed" + (c.feeds_failing === 1 ? "" : "s") + " failing"); }
    if (typeof l.waiting_on_owner === "number" && l.waiting_on_owner) { bits.push(l.waiting_on_owner + " waiting on you"); }
    return "<td title=\"" + esc(tip) + "\"><span class=\"w-dot w-" + st[0] + "\"></span>" + esc(st[1]) +
      (bits.length ? " <span class=\"w-muted\">" + esc(bits.join(", ")) + "</span>" : "") + "</td>";
  }

  function promoRow(p, labels) {
    var key = p.from + ">" + p.to, armed = UI.armed === key;
    return "<div class=\"w-row\"><button class=\"w-btn" + (armed ? " arm" : "") + "\" data-act=\"promote\" data-from=\"" + esc(p.from) + "\" data-to=\"" + esc(p.to) + "\"" + (UI.busy ? " disabled" : "") + ">" +
      (armed ? "Click again to promote " : "Promote ") + esc(labels[p.from] || p.from) + " to " + esc(labels[p.to] || p.to) + "</button>" +
      (armed ? "<span class=\"w-muted\">The runner will commit " + esc(labels[p.from]) + "'s dashboard onto the " + esc(labels[p.to]) + " branch and push it.</span>" : "") + "</div>";
  }

  function render(el, data, ctx) {
    var s = data.sites, d = data.deployments;
    if (!s) { el.innerHTML = "<div class=\"w-muted\">Site data not available here. The Sites page runs on the admin site (or dev and pre-prod for testing).</div>"; return; }
    var labels = {}; arr(s.sites).forEach(function (x) { labels[x.id] = x.label; });
    var h = "<table class=\"w-table\"><tr><th>Site</th><th>Port</th><th>Branch</th><th>Running</th><th>Branch head</th><th>State</th><th>Lane status</th></tr>" +
      arr(s.sites).map(siteRow).join("") + "</table>";
    h += "<div class=\"w-sub\">Promotion</div><div class=\"w-note\">Git is the only path to a site. Dev and pre-prod rebuild from their branch within two minutes of it moving, as containers built once per dashboard version (a promotion reuses the image the site before it ran); " +
      "prod rebuilds from its installer once the prod branch moves. A promotion runs only from dev to pre-prod and from pre-prod to prod.</div>";
    h += "<div class=\"w-row\"><label class=\"w-muted\">Board card (optional) <input data-act=\"card\" size=\"10\" placeholder=\"TKT-1600\" value=\"" + esc(UI.card) + "\"></label></div>";
    h += arr(s.promotions).map(function (p) { return promoRow(p, labels); }).join("");
    if (UI.msg) { h += "<div class=\"w-msg\">" + esc(UI.msg) + "</div>"; }
    var pr = d ? arr(d.promotions) : [];
    if (pr.length && pr[0].status !== "ok" && pr[0].status !== "waiting" && pr[0].status !== "running") {   // 1.60.0: the runner's refusal is said at once, in words, not left as a red dot in a table
      h += "<div class=\"w-msg\"><b>The last promotion did not happen.</b> The runner answered \"" + esc(pr[0].status || "failed") + "\"" + (pr[0].note || pr[0].err ? ": " + esc(pr[0].note || pr[0].err) : "") + ". No site changed.</div>";
    }
    if (pr.length) {
      h += "<div class=\"w-sub\">Promotion requests</div><table class=\"w-table\"><tr><th>Request</th><th>State</th><th>Finished</th><th>Note</th></tr>" + pr.map(function (r) {
        var dotc = r.status === "ok" ? "green" : (r.status === "waiting" || r.status === "running") ? "amber" : "red";
        return "<tr><td class=\"w-mono\">" + esc(r.id) + "</td><td><span class=\"w-dot w-" + dotc + "\"></span>" + esc(r.status) + "</td><td>" + esc(String(r.finished || "").replace("T", " ").slice(0, 16)) +
          "</td><td class=\"w-muted\">" + esc(r.note || r.err || "") + "</td></tr>";
      }).join("") + "</table>";
    }
    if (d) {
      h += "<div class=\"w-sub\">Deployments</div><div class=\"w-grid\">" + arr(d.sites).map(function (x) {
        var log = arr(x.log).slice(0, 4).map(function (e) {
          return "<div><span class=\"w-dot w-" + (e.result === "deployed" ? "green" : "red") + "\"></span>" + esc(String(e.at || "").replace("T", " ").slice(5, 16)) + " <span class=\"w-mono\">" + esc(e.commit) + "</span> " + esc(e.result) +
            (e.result !== "deployed" ? " <span class=\"w-muted\">" + esc(String(e.detail || "").slice(0, 90)) + "</span>" : "") + "</div>";
        }).join("") || (x.id === "prod" ? "<div class=\"w-muted\">Installed by Install-Dashboard (see Releases).</div>" : "<div class=\"w-muted\">No deploys yet.</div>");
        var bl = arr(x.branch_log).slice(0, 3).map(function (c) { return "<div class=\"w-muted\"><span class=\"w-mono\">" + esc(c.short) + "</span> " + esc(String(c.subject).slice(0, 60)) + "</div>"; }).join("");
        return "<div class=\"w-box\"><b>" + esc(x.label) + "</b> <span class=\"w-mono w-muted\">" + esc(x.branch) + (x.installed ? " @ " + esc(x.installed) : "") + "</span>" + log +
          "<div class=\"w-note\">Newest on the branch</div>" + bl + "</div>";
      }).join("") + "</div>";
    }
    el.innerHTML = h;
    el.oninput = function (ev) { if (ev.target.getAttribute("data-act") === "card") { UI.card = ev.target.value.trim(); } };
    el.onclick = function (ev) {
      var b = ev.target.closest ? ev.target.closest("[data-act=promote]") : null;
      if (!b || UI.busy) { return; }
      var key = b.getAttribute("data-from") + ">" + b.getAttribute("data-to");
      if (UI.armed !== key) { UI.armed = key; UI.msg = ""; render(el, data, ctx); return; }
      UI.busy = true; UI.armed = ""; UI.msg = "Sending the promotion to the runner...";
      render(el, data, ctx);
      ctx.submit("site-promote", { from: b.getAttribute("data-from"), to: b.getAttribute("data-to"), card: UI.card }).then(function (r) {
        UI.busy = false;
        UI.msg = r && r.ok ? "Request " + r.id + " is with the runner. Nothing has moved yet: the runner answers within about a minute and its answer shows here." : "Not sent: " + ((r && r.error) || "the request failed");
        render(el, data, ctx);
      }, function (e) { UI.busy = false; UI.msg = "Not sent: " + e; render(el, data, ctx); });
    };
  }

  ConucoWidgets.register("site-control", { render: render });
})();
