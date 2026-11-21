

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("guardrails", {
    render: function (el, data, ctx) {
      var g = data.guardrails;
      if (!g) { el.innerHTML = "<div class=\"w-muted\">Guardrails are set on the admin site.</div>"; return; }
      if (el.__ready) { return; }   // keep unsaved edits through refreshes
      el.__ready = true;
      var doc = g.doc, saved = g.saved || {}, preset = saved.preset || "medium", custom = saved.custom || {};
      function draw() {
        var base = doc.presets[preset];
        var h = "<div class=\"w-sub\">Floor (always on)</div>" + arr(doc.floor).map(function (f) { return "<span class=\"w-pill lock\">&#128274; " + esc(f.text) + "</span>"; }).join("");
        h += "<div class=\"w-row\"><label><span>Preset</span><select data-k=\"preset\">" + ["low", "medium", "high"].map(function (p) { return "<option value=\"" + p + "\"" + (p === preset ? " selected" : "") + ">" + esc(doc.presets[p].label) + "</option>"; }).join("") + "</select></label></div>";
        h += "<table class=\"w-table\"><tr><th>Guardrail</th><th>Preset</th><th>Effective</th></tr>" + arr(doc.settings).map(function (s) {
          var on = base[s.id] === true, eff = on || custom[s.id] === true;
          return "<tr><td>" + esc(s.text) + "</td><td>" + (on ? "on" : "off") + "</td><td><input type=\"checkbox\" data-s=\"" + esc(s.id) + "\"" + (eff ? " checked" : "") + (on ? " disabled title=\"On in this preset; admins cannot loosen it\"" : "") + "></td></tr>";
        }).join("") + "</table><div class=\"w-row\"><button class=\"w-btn go\" data-act=\"save\">Save guardrails</button><span class=\"w-msg\"></span></div><div class=\"w-note\">" + esc(doc.rule) + "</div>";
        el.innerHTML = h;
        el.querySelector("[data-k=preset]").onchange = function () { preset = this.value; custom = {}; draw(); };
        all(el, "[data-s]").forEach(function (b) { b.onchange = function () { var k = b.getAttribute("data-s"); if (b.checked) { custom[k] = true; } else { delete custom[k]; } }; });
        el.querySelector("[data-act=save]").onclick = function () {
          var msg = el.querySelector(".w-msg");
          ctx.submit("guardrails-save", {preset: preset, custom: custom}).then(function (r) {
            msg.className = "w-msg " + (r.ok && r.saved ? "w-ok" : "w-err");
            msg.textContent = r.ok && r.saved ? "Saved." : (arr(r.problems).join("; ") || r.error || "Not saved.");
          }).catch(function (e) { msg.className = "w-msg w-err"; msg.textContent = String(e.message || e); });
        };
      }
      draw();
    }
  });
})();
