





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var editing = function (el) {   // do not redraw over what someone is typing
    var ae = typeof document !== "undefined" ? document.activeElement : null;
    return !!(ae && el.innerHTML && el.contains && el.contains(ae) && /^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName));
  };
  var pct = function (x) { return x == null ? "-" : Math.round(100 * x) + "%"; };
  var UI = { words: {}, msg: "", busy: false, armed: "" };
  var SITES = [["prod", "Prod (counts)"], ["preprod", "Pre-prod (test)"], ["dev", "Dev (test)"]];

  function scoreCell(s) {
    if (!s) { return "<span class=\"w-muted\">none</span>"; }
    return pct(s.rate) + " of " + s.n + (s.chance_corrected != null ? ", chance-corrected " + s.chance_corrected : (s.n ? " <span class=\"w-muted\">(under 30)</span>" : "")) +
      (s.abstain ? ", " + s.abstain + " abstained" : "") + (s.invalid ? ", " + s.invalid + " unreadable" : "");
  }

  function siteBlock(id, label, v) {
    if (!v) { return ""; }
    var models = arr(v.models);
    var h = "<div class=\"w-sub\">" + esc(label) + "</div>";
    if (!arr(v.periods).length) { return h + "<div class=\"w-muted\">No shadow tasks yet.</div>"; }
    h += "<table class=\"w-table\"><tr><th>Period</th><th>Tasks</th>" + models.map(function (m) { return "<th>" + esc(m) + " sealed</th>"; }).join("") + "<th>Ends</th><th></th></tr>" +
      arr(v.periods).map(function (p) {
        var key = id + ":" + p.period, armed = UI.armed === key;
        var btn = p.revealed ? "<span class=\"w-muted\">revealed</span>" : p.can_reveal ? "<button class=\"w-btn" + (armed ? " arm" : "") + "\" data-act=\"reveal\" data-site=\"" + esc(id) + "\" data-period=\"" + esc(p.period) + "\">" +
          (armed ? "Click again to reveal" : "Reveal and score") + "</button>" : "<span class=\"w-muted\">sealed until it ends</span>";
        return "<tr><td class=\"w-mono\">" + esc(p.period) + "</td><td>" + esc(p.tasks) + "</td>" + models.map(function (m) { return "<td>" + esc((p.sealed || {})[m] || 0) + "</td>"; }).join("") +
          "<td>" + esc(String(p.ends || "").replace("T", " ").slice(0, 16)) + "</td><td>" + btn + "</td></tr>";
      }).join("") + "</table>";
    arr(v.revealed).slice(0, 3).forEach(function (r) {
      h += "<div class=\"w-box\" style=\"margin-top:6px\"><b>" + esc(r.period) + "</b> <span class=\"w-muted\">revealed " + esc(String(r.revealed_at || "").replace("T", " ").slice(0, 16)) + (r.counts ? "" : ", test only") + "</span>" +
        Object.keys(r.per_model || {}).map(function (m) {
          var s = r.per_model[m], bt = s.by_type || {};
          return "<div><b>" + esc(m) + "</b>: " + scoreCell(s) + "<div class=\"w-muted\">" + Object.keys(bt).map(function (t) { return esc(t) + " " + pct(bt[t].rate) + " of " + bt[t].n; }).join(" | ") + "</div></div>";
        }).join("") + "</div>";
    });
    return h;
  }

  function ladderBlock(b) {
    var el = b.eligibility || {}, names = arr(b.ladder_names);
    var ids = Object.keys(el);
    if (!ids.length) { return ""; }
    var h = "<div class=\"w-sub\">Taino ladder</div><div class=\"w-note\">" + names.map(function (n, i) { return "L" + i + " " + esc(n); }).join(" | ") +
      ". Proposed bar to move up: " + arr(b.ladder_bar).map(function (x, i) { return "L" + i + " to L" + (i + 1) + " " + pct(x); }).join(", ") + ", on 30 or more scored prod tasks. Owner decides.</div><div class=\"w-grid\">";
    h += ids.map(function (m) {
      var e = el[m];
      return "<div class=\"w-box\"><b>" + esc(m) + "</b> <span class=\"w-pill\">L" + esc(e.level) + " " + esc(e.name) + "</span>" +
        "<div class=\"w-muted\">" + (e.period ? "Latest prod period " + esc(e.period) + ": " + pct(e.rate) + " of " + esc(e.n) : "No revealed prod period yet") + "</div>" +
        (e.next != null ? (e.eligible ? "<div class=\"w-row\"><input data-words=\"" + esc(m) + "\" placeholder=\"Owner's words\" value=\"" + esc(UI.words[m] || "") + "\"><button class=\"w-btn\" data-act=\"promote\" data-model=\"" + esc(m) + "\">Promote to L" + esc(e.next) + " " + esc(e.next_name) + "</button></div>"
          : "<div class=\"w-muted\">Not eligible for L" + esc(e.next) + " " + esc(e.next_name) + " yet (bar " + pct(e.bar) + ")</div>") : "<div class=\"w-muted\">Top of the ladder</div>") +
        arr(e.history).slice(-2).map(function (x) { return "<div class=\"w-muted\">" + esc(String(x.at || "").slice(0, 10)) + " L" + esc(x.from) + " to L" + esc(x.to) + ": " + esc(x.words || x.why || "") + "</div>"; }).join("") + "</div>";
    }).join("") + "</div>";
    return h;
  }

  ConucoWidgets.register("shadow-scores", {
    render: function (el, data, ctx) {
      var b = data.bridge;
      if (!b) { el.innerHTML = "<div class=\"w-muted\">Shadow scores are on the admin site.</div>"; return; }
      if (editing(el)) { return; }
      var by = b.shadow_by_site || (b.shadow ? (function () { var o = {}; o[b.shadow.site] = b.shadow; return o; })() : {});
      var h = "<div class=\"w-note\">Sealed answers are never shown before the period is revealed. A prod period can be revealed once it has ended.</div>";
      SITES.forEach(function (s) { h += siteBlock(s[0], s[1], by[s[0]]); });
      h += ladderBlock(b);
      if (UI.msg) { h += "<div class=\"w-msg\">" + esc(UI.msg) + "</div>"; }
      el.innerHTML = h;
      el.oninput = function (ev) { var m = ev.target.getAttribute("data-words"); if (m) { UI.words[m] = ev.target.value; } };
      el.onclick = function (ev) {
        var t = ev.target, a = t.getAttribute && t.getAttribute("data-act");
        if (!a || UI.busy) { return; }
        if (a === "reveal") {
          var key = t.getAttribute("data-site") + ":" + t.getAttribute("data-period");
          if (UI.armed !== key) { UI.armed = key; t.textContent = "Click again to reveal"; t.classList.add("arm"); return; }
          UI.busy = true; UI.armed = "";
          ctx.submit("shadow-reveal", { site: t.getAttribute("data-site"), period: t.getAttribute("data-period") }).then(function (r) {
            UI.busy = false; UI.msg = r && r.ok ? "Revealed " + r.period + "; scores show on the next refresh." : "Not revealed: " + ((r && r.error) || "failed");
            t.textContent = UI.msg;
          }, function (e) { UI.busy = false; UI.msg = "Not revealed: " + e; t.textContent = UI.msg; });
        } else if (a === "promote") {
          var m = t.getAttribute("data-model"), words = String(UI.words[m] || "").trim();
          if (words.length < 2) { UI.msg = "Type Owner's words first"; t.textContent = UI.msg; return; }
          UI.busy = true;
          ctx.submit("shadow-promote", { model: m, words: words }).then(function (r) {
            UI.busy = false; UI.msg = r && r.ok ? m + " is now L" + r.level + " " + r.name : "Not promoted: " + ((r && r.error) || "failed");
            t.textContent = UI.msg;
          }, function (e) { UI.busy = false; UI.msg = "Not promoted: " + e; t.textContent = UI.msg; });
        }
      };
    }
  });
})();
