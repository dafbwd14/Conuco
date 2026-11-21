

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  var one = function (el, sel) { return el && el.querySelector ? el.querySelector(sel) : null; };
  var when = function (ctx, ts) { return ts ? (ctx && ctx.fmt ? ctx.fmt(ts) : String(ts)) : ""; };
  var tile = function (label, value, cls, go, sub) { return '<div class="w-box' + (go ? ' w-click" data-go="' + esc(go) : "") + '"><div class="w-muted">' + esc(label) + '</div><div class="w-big ' + (cls || "") + '">' + esc(value) + "</div>" + (sub ? '<div class="w-note">' + esc(sub) + "</div>" : "") + "</div>"; };
  function busy(el) { var a = document.activeElement; return !!(el.__dirty || (a && el.contains(a) && /^(INPUT|SELECT|TEXTAREA)$/.test(a.tagName))); }
  function wire(el) { all(el, "input,select,textarea").forEach(function (i) { var d = function () { el.__dirty = true; }; i.addEventListener("input", d); i.addEventListener("change", d); }); all(el, "[data-go]").forEach(function (b) { b.onclick = function () { location.hash = b.getAttribute("data-go"); }; }); }
  function msg(el) { return el.__msg ? '<div class="w-msg ' + el.__msg[0] + '">' + esc(el.__msg[1]) + "</div>" : '<div class="w-msg"></div>'; }
  function reload(el, me, ctx, feeds) {
    Promise.all(feeds.map(function (n) { return fetch("/api/data/" + n, {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (j) { return [n, j.ok ? j.data : null]; }, function () { return [n, null]; }); }))
      .then(function (p) { var d = {}; p.forEach(function (x) { d[x[0]] = x[1]; }); el.__dirty = false; me.render(el, d, ctx); });
  }
  function send(el, me, ctx, feeds, kind, body, okText) {
    return ctx.submit(kind, body).then(function (r) {
      var ok = r && r.ok && r.saved !== false && r.started !== false;
      el.__msg = ok ? ["w-ok", okText || "Done."] : ["w-err", (r && (r.error || arr(r.problems).join("; "))) || "That did not work."];
      reload(el, me, ctx, feeds); return r;
    }, function () { el.__msg = ["w-err", "The dashboard did not answer."]; reload(el, me, ctx, feeds); });
  }
  function none(el, what) { el.innerHTML = '<div class="w-muted">' + esc(what) + " is not available.</div>"; }

  var FEEDS = ["ad_models"];
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_models; if (!d) { return none(el, "Models"); }
      var ms = arr(d.models), up = ms.filter(function (m) { return m.test && m.test.ok; }).length, down = ms.filter(function (m) { return m.test && !m.test.ok; }).length;
      var def = ms.filter(function (m) { return m.default; })[0];
      var h = '<div class="w-grid">' + tile("Models", ms.length) + tile("Up", up, up ? "w-ok" : "") + tile("Down", down, down ? "w-err" : "") + tile("Default", def ? def.id : "none", def ? "" : "w-warn") + "</div>";
      if (ctx.compact) { el.innerHTML = h; return; }
      h += ms.length ? '<table class="w-table"><tr><th>Name</th><th>Kind</th><th>URL and model</th><th>Key</th><th>Test</th><th></th></tr>' + ms.map(function (m, i) {
        var t = m.test;
        return "<tr><td>" + esc(m.id) + (m.default ? ' <span class="w-pill lock">default</span>' : "") + "</td><td>" + esc(m.kind) + '</td><td class="w-mono">' + esc(m.url) + (m.model ? "<br>" + esc(m.model) : "") + "</td><td>" +
          (m.keyref ? '<span class="w-mono">' + esc(m.keyref) + "</span> " + (m.key_set ? '<span class="w-ok">set</span>' : '<span class="w-err">not set</span>') : '<span class="w-muted">none</span>') + "</td><td>" +
          (t ? '<span class="' + (t.ok ? "w-ok" : "w-err") + '">' + esc(t.note) + "</span>" : '<span class="w-muted">not tested</span>') + "</td><td>" +
          '<button class="w-btn" data-test="' + i + '">Test</button> ' + (m.default ? "" : '<button class="w-btn" data-def="' + i + '">Make default</button> ') + '<button class="w-btn" data-rm="' + i + '">Remove</button></td></tr>'; }).join("") + "</table>"
        : '<div class="w-note">No models yet. A local Ollama is usually http://127.0.0.1:11434.</div>';
      h += '<div class="w-sub">Add or change a model</div><div class="w-fields"><label class="w-fld"><span class="w-fl">Name</span><input data-f="id" placeholder="name, like local" size="12"><small class="w-fh">What it is: your own label for this model, used everywhere else in the dashboard. Example: local, or work-cloud. Needed: always; letters, numbers and dashes.</small></label><label class="w-fld"><span class="w-fl">Type</span><select data-f="kind"><option value="ollama">Ollama</option><option value="openai">OpenAI-compatible</option></select><small class="w-fh">What it is: how the dashboard talks to the model. Pick Ollama for a model running on this computer through Ollama. Pick OpenAI-compatible for a cloud service (OpenAI, or Google Gemini through its OpenAI-compatible address) or another server that speaks the same language. Needed: always.</small></label>' +
        '<label class="w-fld"><span class="w-fl">Address</span><input data-f="url" placeholder="http://127.0.0.1:11434" size="28"><small class="w-fh">What it is: the web address the model answers on. Example: http://127.0.0.1:11434 for Ollama on this computer, or https://api.openai.com for OpenAI. Needed: always.</small></label><label class="w-fld"><span class="w-fl">Model</span><input data-f="model" placeholder="model (optional)" size="16"><small class="w-fh">What it is: the exact model name on that server. Examples: gpt-oss:20b (OpenAI), gemma3:12b (Google) or llama3.1:8b (Meta) in Ollama; gpt-4o-mini on OpenAI. Needed: optional; blank uses the first model the server lists.</small></label><label class="w-fld"><span class="w-fl">Key variable</span><input data-f="keyref" placeholder="key variable, like OPENAI_API_KEY" size="26"><small class="w-fh">What it is: the NAME of an environment variable that holds your API key, not the key. Example: OPENAI_API_KEY. Set that variable in the terminal before you start the dashboard. Needed: only for cloud models; leave blank for Ollama.</small></label>' +
        '<label style="display:inline"><input type="checkbox" data-f="default"> default</label><button class="w-btn go" data-save="1">Save</button></div>' +
        '<div class="w-note">The key itself stays in your environment (for example in the shell that starts the dashboard). Settings keeps only the variable\'s name.</div>';
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? (x.type === "checkbox" ? x.checked : x.value.trim()) : ""; };
      one(el, "[data-save]").onclick = function () { send(el, me, ctx, FEEDS, "ad-model", {id: f("id"), kind: f("kind"), url: f("url"), model: f("model"), keyref: f("keyref"), default: f("default")}, "Saved."); };
      all(el, "[data-test]").forEach(function (b) { b.onclick = function () { b.disabled = true; b.textContent = "Testing"; send(el, me, ctx, FEEDS, "ad-model-test", {id: ms[+b.getAttribute("data-test")].id}, "Tested."); }; });
      all(el, "[data-def]").forEach(function (b) { b.onclick = function () { var m = ms[+b.getAttribute("data-def")]; send(el, me, ctx, FEEDS, "ad-model", {id: m.id, kind: m.kind, url: m.url, model: m.model, keyref: m.keyref, default: true}, "Default set."); }; });
      all(el, "[data-rm]").forEach(function (b) { b.onclick = function () { send(el, me, ctx, FEEDS, "ad-model", {id: ms[+b.getAttribute("data-rm")].id, remove: true}, "Removed."); }; });
    }
  };
  ConucoWidgets.register("ad-models", me);
})();
