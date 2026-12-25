

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  function fieldHtml(f, ans, spec, prefix) {
    var v = ans[f.id], id = prefix + f.id;
    if (f.type === "text") { return "<label><span>" + esc(f.label) + (f.required ? " *" : "") + "</span><input data-f=\"" + esc(f.id) + "\" value=\"" + esc(v || "") + "\"></label>"; }
    if (f.type === "bool") { return "<label class=\"w-row\"><input type=\"checkbox\" data-f=\"" + esc(f.id) + "\"" + (v ? " checked" : "") + "> " + esc(f.label) + "</label>"; }
    var choices = f.choices || [];
    if (f.from === "product") { choices = arr((spec.modules || {})[ans.product]).map(function (m) { return m.id; }).concat(arr(spec.core_modules).map(function (m) { return m.id; })); }
    if (f.from === "product_roles") { choices = arr((spec.product_roles || {})[ans.product]).map(function (m) { return m.id; }); }
    if (f.type === "choice") { return "<label><span>" + esc(f.label) + (f.required ? " *" : "") + "</span><select data-f=\"" + esc(f.id) + "\"><option value=\"\"></option>" + choices.map(function (c) { return "<option" + (c === v ? " selected" : "") + ">" + esc(c) + "</option>"; }).join("") + "</select></label>"; }
    if (f.type === "multi") { return "<div><span class=\"w-muted\">" + esc(f.label) + "</span>" + (choices.length ? "" : " <span class=\"w-muted\">(pick the product first)</span>") + choices.map(function (c) { return "<label class=\"w-row\"><input type=\"checkbox\" data-m=\"" + esc(f.id) + "\" value=\"" + esc(c) + "\"" + (arr(v).indexOf(c) >= 0 ? " checked" : "") + "> " + esc(c) + "</label>"; }).join("") + "</div>"; }
    if (f.type === "object") { var o = v || {}; return "<div><span class=\"w-muted\">" + esc(f.label) + "</span><div class=\"w-row\">" + Object.keys(f.item).map(function (k) { return "<input data-o=\"" + esc(f.id) + "." + esc(k) + "\" placeholder=\"" + esc(k) + "\" value=\"" + esc(o[k] || "") + "\">"; }).join("") + "</div></div>"; }
    if (f.type === "list") {
      var rows = arr(v); if (!rows.length) { rows = [{}]; }
      return "<div><span class=\"w-muted\">" + esc(f.label) + "</span>" + rows.map(function (r, i) {
        return "<div class=\"w-row\">" + Object.keys(f.item).map(function (k) { var it = f.item[k];
          return Array.isArray(it) ? "<select data-l=\"" + esc(f.id) + "." + i + "." + esc(k) + "\"><option value=\"\">" + esc(k) + "</option>" + it.map(function (c) { return "<option" + (c === r[k] ? " selected" : "") + ">" + esc(c) + "</option>"; }).join("") + "</select>" : "<input data-l=\"" + esc(f.id) + "." + i + "." + esc(k) + "\" placeholder=\"" + esc(k) + "\" value=\"" + esc(r[k] || "") + "\">"; }).join("") + "</div>";
      }).join("") + "<button class=\"w-btn\" data-add=\"" + esc(f.id) + "\">Add a box</button></div>";
    }
    return "";
  }
  function collect(el, ans) {
    all(el, "[data-f]").forEach(function (i) { ans[i.getAttribute("data-f")] = i.type === "checkbox" ? i.checked : i.value; });
    var ms = {};
    all(el, "[data-m]").forEach(function (i) { var k = i.getAttribute("data-m"); ms[k] = ms[k] || []; if (i.checked) { ms[k].push(i.value); } });
    Object.keys(ms).forEach(function (k) { ans[k] = ms[k]; });
    all(el, "[data-o]").forEach(function (i) { var p = i.getAttribute("data-o").split("."); ans[p[0]] = ans[p[0]] || {}; ans[p[0]][p[1]] = i.value; });
    all(el, "[data-l]").forEach(function (i) { var p = i.getAttribute("data-l").split("."); ans[p[0]] = arr(ans[p[0]]); ans[p[0]][+p[1]] = ans[p[0]][+p[1]] || {}; ans[p[0]][+p[1]][p[2]] = i.value; });
    return ans;
  }
  function stepper(el, spec, kind, ctx, intro) {
    var st = {i: 0, ans: {}}, secs = spec.sections;
    function result(r) {
      var h = r.valid ? "<div class=\"w-ok\">Valid. " + arr(r.panels).length + " admin panels would be built from it.</div>" : "<div class=\"w-err\">" + arr(r.problems).map(esc).join("<br>") + "</div>";
      if (r.valid) { h += "<div class=\"w-row\">" + arr(r.panels).map(function (p) { return "<span class=\"w-pill\">" + esc(p.title) + "</span>"; }).join("") + "</div><pre>" + esc(JSON.stringify(r.config, null, 2)) + "</pre>"; }
      return h;
    }
    function draw() {
      var s = secs[st.i];
      var h = (intro || "") + "<div class=\"w-steps\">" + secs.map(function (x, i) { return "<button class=\"w-btn" + (i === st.i ? " on" : "") + "\" data-go=\"" + i + "\">" + (i + 1) + ". " + esc(x.title) + "</button>"; }).join("") + "</div>";
      h += s.id === "review" ? "<pre>" + esc(JSON.stringify(st.ans, null, 2)) + "</pre><div class=\"w-row\"><button class=\"w-btn\" data-act=\"build\">Check and preview</button><button class=\"w-btn go\" data-act=\"save\">Save instance config</button><button class=\"w-btn\" data-act=\"export\">Download answers</button></div><div class=\"w-out\"></div>"
        : s.fields.map(function (f) { return fieldHtml(f, st.ans, spec, kind); }).join("");
      h += "<div class=\"w-row\">" + (st.i > 0 ? "<button class=\"w-btn\" data-nav=\"-1\">Back</button>" : "") + (st.i < secs.length - 1 ? "<button class=\"w-btn go\" data-nav=\"1\">Next</button>" : "") +
        (kind === "customer" ? "<label class=\"w-btn\">Import answers<input type=\"file\" accept=\".json,application/json\" data-act=\"import\" style=\"display:none\"></label>" : "") + "</div>";
      el.innerHTML = h;
      var keep = function () { collect(el, st.ans); };
      all(el, "[data-go]").forEach(function (b) { b.onclick = function () { keep(); st.i = +b.getAttribute("data-go"); draw(); }; });
      all(el, "[data-nav]").forEach(function (b) { b.onclick = function () { keep(); st.i += +b.getAttribute("data-nav"); draw(); }; });
      all(el, "[data-add]").forEach(function (b) { b.onclick = function () { keep(); var k = b.getAttribute("data-add"); st.ans[k] = arr(st.ans[k]); st.ans[k].push({}); draw(); }; });
      var sel = el.querySelector("[data-f=product]"); if (sel) { sel.onchange = function () { keep(); draw(); }; }
      var imp = el.querySelector("[data-act=import]");
      if (imp) { imp.onchange = function () { var f = imp.files && imp.files[0]; if (!f || f.size > 65536) { return; } var rd = new FileReader(); rd.onload = function () { try { var o = JSON.parse(rd.result); if (o && typeof o === "object") { st.ans = o.answers || o; st.i = secs.length - 1; draw(); } } catch (e) { /* not JSON: ignore */ } }; rd.readAsText(f); }; }
      var out = el.querySelector(".w-out");
      var act = function (kindAct) { ctx.submit(kindAct, {kind: kind, answers: st.ans}).then(function (r) {
        if (!r.ok) { out.innerHTML = "<div class=\"w-err\">" + esc(r.error) + "</div>"; return; }
        out.innerHTML = kindAct === "instance-save" ? (r.saved ? "<div class=\"w-ok\">Saved to " + esc(r.path) + " with " + arr(r.panels).length + " panels.</div>" : "<div class=\"w-err\">" + arr(r.problems).map(esc).join("<br>") + "</div>") : result(r);
      }).catch(function (e) { out.innerHTML = "<div class=\"w-err\">" + esc(e.message || e) + "</div>"; }); };
      var bb = el.querySelector("[data-act=build]"); if (bb) { bb.onclick = function () { act("instance-build"); }; }
      var sb = el.querySelector("[data-act=save]"); if (sb) { sb.onclick = function () { act("instance-save"); }; }
      var eb = el.querySelector("[data-act=export]");
      if (eb) { eb.onclick = function () { var a = document.createElement("a"); a.href = "data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify({kind: kind, answers: st.ans}, null, 2)); a.download = kind + "-intake-answers.json"; a.click(); }; }
    }
    draw();
  }
  var README = "<div class=\"w-box\" style=\"margin-bottom:10px\"><div class=\"w-big\">Conuco: a harness for all your AI needs</div>" +
    "<p>Conuco runs on your own hardware and puts your AI tools, your local model and your machines behind one dashboard.</p><ul>" +
    "<li><b>Home</b> tells you what needs you, what is running and what is broken.</li>" +
    "<li><b>Workbench</b> starts with a prompt upscaler: a rough idea goes in, your local model raises it to a clear prompt, and one click copies it or sends it to the approval queue as a card.</li>" +
    "<li><b>Health</b> watches scheduled tasks, bots, model runs, usage per platform and deployments.</li>" +
    "<li><b>Library</b> keeps the lessons, docs and release notes; yours starts with the published lessons from the exchange.</li>" +
    "<li><b>Settings</b> holds users and roles, guardrails, connections and branding.</li></ul>" +
    "<p>Guardrails come as Low, Medium or High over a floor that never turns off: everything leaving your machine is sanitized, nothing sensitive leaves it, and no bot ever gets a credential.</p>" +
    "<p>Updates come on the beta channel for exchange members; nothing installs without you. Your copy contains none of anyone else's bots, cards, customers or internals.</p></div>";
  ConucoWidgets.register("friends-onboarding", {
    render: function (el, data, ctx) {
      var d = data.core_intake;
      if (!d) { el.innerHTML = README + "<div class=\"w-muted\">The intake form runs on the admin site.</div>"; return; }
      if (el.__ready) { return; }
      el.__ready = true;
      stepper(el, d.friends, "friends", ctx, README);
    }
  });
})();
