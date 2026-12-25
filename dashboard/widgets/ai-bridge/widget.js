




(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var clone = function (o) { return JSON.parse(JSON.stringify(o == null ? {} : o)); };
  var UI = { cfg: null, sig: "", dirty: false, msg: "", add: { local: "alpha", peer: "", route: "board" } };

  function draw(el, ctx, b) {
    var c = UI.cfg, sh = c.shadow || {}, up = c.upscale || {}, locals = arr(c.local_models);
    var types = arr(b.task_types);
    var h = "<div class=\"w-note\">Local models never act on their own: every handoff is done by its owning AI. Your local models get blind copies " +
      "whose answers stay sealed until this site reveals them at the end of the shadow period. Only prod scores count.</div>";
    h += "<div class=\"w-sub\">Local models</div><div class=\"w-row\">" + locals.map(function (m) { return "<span class=\"w-pill\">" + esc(m.label) + " <span class=\"w-mono\">" + esc(m.model) + "</span></span>"; }).join("") + "</div>";
    h += "<div class=\"w-sub\">Connections</div><table class=\"w-table\"><tr><th>On</th><th>Local model</th><th>Peer AI</th><th>Route</th><th>Note</th></tr>" +
      arr(c.connections).map(function (x, i) {
        return "<tr><td><input type=\"checkbox\" data-conn=\"" + i + "\"" + (x.enabled ? " checked" : "") + "></td><td>" + esc(x["local"]) + "</td><td>" + esc(x.peer) + "</td><td>" +
          (x.route === "board" ? "Notion work board" : "direct app") + "</td><td class=\"w-muted\">" + esc(x.note || "") + "</td></tr>";
      }).join("") + "</table>";
    h += "<div class=\"w-row\">Add: <select data-add=\"local\">" + locals.map(function (m) { return "<option" + (UI.add["local"] === m.id ? " selected" : "") + " value=\"" + esc(m.id) + "\">" + esc(m.label) + "</option>"; }).join("") +
      "</select><input data-add=\"peer\" placeholder=\"Peer AI, for example Gemini\" value=\"" + esc(UI.add.peer) + "\"><select data-add=\"route\"><option value=\"board\"" + (UI.add.route === "board" ? " selected" : "") +
      ">Notion work board</option><option value=\"app\"" + (UI.add.route === "app" ? " selected" : "") + ">Direct app</option></select><button class=\"w-btn\" data-act=\"addconn\">Add connection</button></div>";
    h += "<div class=\"w-sub\">Shadow mode</div><div class=\"w-row\"><label><input type=\"checkbox\" data-sh=\"enabled\"" + (sh.enabled ? " checked" : "") + "> On</label>" +
      "<label>Period (days) <input type=\"number\" min=\"1\" max=\"31\" data-sh=\"period_days\" value=\"" + esc(sh.period_days) + "\" style=\"width:70px\"></label>" +
      "<label>Most blind copies per run <input type=\"number\" min=\"1\" max=\"500\" data-sh=\"max_per_run\" value=\"" + esc(sh.max_per_run || 40) + "\" style=\"width:80px\"></label></div>" +
      "<div class=\"w-row\">Models shadowing: " + locals.map(function (m) { return "<label><input type=\"checkbox\" data-shm=\"" + esc(m.id) + "\"" + (arr(sh.models).indexOf(m.id) >= 0 ? " checked" : "") + "> " + esc(m.label) + "</label>"; }).join(" ") + "</div>" +
      "<div class=\"w-row\">Task types: " + types.map(function (t) { return "<label><input type=\"checkbox\" data-sht=\"" + esc(t) + "\"" + (arr(sh.task_types).indexOf(t) >= 0 ? " checked" : "") + "> " + esc(t) + "</label>"; }).join(" ") + "</div>";
    h += "<div class=\"w-sub\">Prompt upscaling</div><div class=\"w-row\"><label><input type=\"checkbox\" data-up=\"enabled\"" + (up.enabled ? " checked" : "") + "> On</label> with <select data-up=\"model\">" +
      locals.map(function (m) { return "<option value=\"" + esc(m.id) + "\"" + (up.model === m.id ? " selected" : "") + ">" + esc(m.label) + "</option>"; }).join("") + "</select>" +
      (arr(b.send_targets).length ? " then Send opens it in <select data-up=\"send_to\">" + (b.neutral ? "<option value=\"\"" + (up.send_to ? "" : " selected") + ">no app: Copy only</option>" : "") + arr(b.send_targets).map(function (x) {
        return "<option value=\"" + esc(x.id) + "\"" + ((up.send_to || (b.neutral ? "" : "claude-chat")) === x.id ? " selected" : "") + ">" + esc(x.label) + "</option>"; }).join("") + "</select>" : "") +
      "<span class=\"w-muted\">The prompt box is filled; nothing is sent until Enter is pressed in that app. Raw and upscaled token counts, and each send, are logged for every prompt (Usage panel); never the text.</span></div>";
    h += "<div class=\"w-row\"><button class=\"w-btn\" data-act=\"save\"" + (UI.dirty ? "" : " disabled") + ">Save settings</button>" +
      (UI.dirty ? "<span class=\"w-msg\">Unsaved changes</span>" : (b.configured ? "<span class=\"w-muted\">Saved</span>" : "<span class=\"w-muted\">Using the default settings; save to keep them.</span>")) +
      (UI.msg ? "<span class=\"w-msg\">" + esc(UI.msg) + "</span>" : "") + "</div>";
    el.innerHTML = h;
  }

  ConucoWidgets.register("ai-bridge", {
    render: function (el, data, ctx) {
      var b = data.bridge;
      if (!b || !b.config) { el.innerHTML = "<div class=\"w-muted\">Bridge settings are on the admin site (or dev and pre-prod for testing).</div>"; return; }
      var sig = JSON.stringify(b.config);
      if (!UI.cfg || (!UI.dirty && sig !== UI.sig)) { UI.cfg = clone(b.config); UI.sig = sig; }
      if (UI.dirty && el.innerHTML) { return; }       // never redraw over unsaved edits
      draw(el, ctx, b);
      el.onchange = el.oninput = function (ev) {
        var t = ev.target, c = UI.cfg, sh = c.shadow = c.shadow || {}, up = c.upscale = c.upscale || {};
        if (t.hasAttribute("data-conn")) { c.connections[+t.getAttribute("data-conn")].enabled = t.checked; }
        else if (t.hasAttribute("data-sh")) { var k = t.getAttribute("data-sh"); sh[k] = k === "enabled" ? t.checked : parseInt(t.value, 10) || 0; }
        else if (t.hasAttribute("data-shm") || t.hasAttribute("data-sht")) {
          var key = t.hasAttribute("data-shm") ? "models" : "task_types", v = t.getAttribute(t.hasAttribute("data-shm") ? "data-shm" : "data-sht");
          sh[key] = arr(sh[key]).filter(function (x) { return x !== v; }); if (t.checked) { sh[key].push(v); }
        } else if (t.hasAttribute("data-up")) { var u = t.getAttribute("data-up"); up[u] = u === "enabled" ? t.checked : t.value; }
        else if (t.hasAttribute("data-add")) { UI.add[t.getAttribute("data-add")] = t.value; return; }
        else { return; }
        if (!UI.dirty) { UI.dirty = true; var btn = el.querySelector("[data-act=save]"); if (btn) { btn.disabled = false; } }
      };
      el.onclick = function (ev) {
        var a = ev.target.getAttribute && ev.target.getAttribute("data-act");
        if (a === "addconn") {
          var peer = String(UI.add.peer || "").trim();
          if (!/^[A-Za-z][A-Za-z0-9 ._-]{0,39}$/.test(peer)) { UI.msg = "Name the peer AI (letters, numbers, spaces)"; draw(el, ctx, b); return; }
          var id = (UI.add["local"] + "-" + peer).toLowerCase().replace(/[^a-z0-9-]+/g, "-").slice(0, 60);
          UI.cfg.connections = arr(UI.cfg.connections).concat([{ id: id, local: UI.add["local"], peer: peer, route: UI.add.route, enabled: true, note: "" }]);
          UI.add.peer = ""; UI.dirty = true; UI.msg = ""; draw(el, ctx, b);
        } else if (a === "save") {
          UI.msg = "Saving...";
          ctx.submit("bridge-save", { config: UI.cfg }).then(function (r) {
            if (r && r.ok) { UI.dirty = false; UI.msg = "Saved"; UI.sig = ""; b.configured = true; } else { UI.msg = "Not saved: " + ((r && r.error) || "failed"); }
            draw(el, ctx, b);
          }, function (e) { UI.msg = "Not saved: " + e; draw(el, ctx, b); });
        }
      };
    }
  });
})();
