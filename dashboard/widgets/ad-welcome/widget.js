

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

  var FEEDS = ["ad_onboarding", "ad_models", "ad_agents", "ad_picks"];
  var ORDER = ["account", "agent", "guardrails", "widgets", "model", "finish"];
  var NAMES = {account: "Your account", model: "A model (optional)", agent: "Turn on an agent", guardrails: "Pick guardrails", widgets: "Pick your widgets", finish: "Done"};
  function siblings(el, show) {
    var sec = el.closest ? el.closest("section") : null, pg = sec && sec.parentNode; if (!pg) { return; }
    Array.prototype.forEach.call(pg.children, function (c) { if (c !== sec) { c.style.display = show ? "" : "none"; } });
    sec.style.display = show ? "none" : "";
  }
  var me = {
    render: function (el, data, ctx) {
      var ob = data.ad_onboarding; if (!ob) { return none(el, "The setup guide"); }
      if (ob.done) { el.innerHTML = ""; siblings(el, true); return; }
      siblings(el, false);
      if (busy(el)) { return; }
      var st = {}; arr(ob.steps).forEach(function (s) { st[s.id] = s.status; });
      if (!el.__step) { el.__step = (st.model === "todo" && st.agent === "todo" && st.guardrails === "todo") ? "account" : (ORDER.filter(function (k) { return k !== "account" && st[k] === "todo"; })[0] || "finish"); }
      var cur = el.__step, ms = arr((data.ad_models || {}).models), ag = arr((data.ad_agents || {}).agents);
      var go = function (k) { el.__step = k; el.__dirty = false; el.__msg = null; reload(el, me, ctx, FEEDS); };
      var next = function () { go(ORDER[ORDER.indexOf(cur) + 1] || "finish"); };
      var h = '<div class="w-steps">' + ORDER.map(function (k, i) { var s = k === "finish" ? "" : st[k];
        return '<button type="button" class="w-btn' + (k === cur ? " on" : "") + '" data-step="' + k + '">' + (s === "done" ? "&#10003; " : s === "skipped" ? "&#8631; " : (i + 1) + ". ") + esc(NAMES[k]) + "</button>"; }).join("") + "</div>";
      if (cur === "account") {
        h += '<div class="w-big">Welcome to Conuco</div><p>Your admin account is set up and you are signed in' + (el.__me ? " as <b>" + esc(el.__me) + "</b>" : "") + '. This dashboard runs on this machine only and keeps everything in ' + esc("~/.conuco") + '.</p>' +
          '<p>This guide takes about two minutes: turn on an agent, pick your guardrails and your widgets. Connecting a model is optional; only some features use one. You can skip any step and come back from Settings.</p>' +
          '<div class="w-row"><button class="w-btn go" data-next="1">Start</button></div>';
        if (!el.__me) { fetch("/api/auth/me", {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (j) { if (j.ok) { el.__me = j.data.name; var b = one(el, "p b"); if (!b) { me.render(el, data, ctx); } } }, function () {}); }
      } else if (cur === "model") {
        h += '<div class="w-sub">Connect a model (optional)</div><p class="w-note">Only some features use a model, such as the prompt upscaler and the console; agents and approvals work without one. A local Ollama is usually at http://127.0.0.1:11434. For a cloud model use an OpenAI-compatible URL and the <b>name</b> of the environment variable that holds its key (the key itself is never stored here).</p>';
        if (ms.length) { h += '<div class="w-box">' + ms.map(function (m) { return esc(m.id) + " (" + esc(m.kind) + ", " + esc(m.url) + ") " + (m.test ? '<span class="' + (m.test.ok ? "w-ok" : "w-err") + '">' + esc(m.test.note) + "</span>" : ""); }).join("<br>") + "</div>"; }
        h += '<div class="w-fields"><label class="w-fld"><span class="w-fl">Name</span><input data-f="id" value="' + (ms.length ? "" : "local") + '" placeholder="name" size="10"><small class="w-fh">What it is: your own label for this model, used everywhere else in the dashboard. Example: local, or work-cloud. Needed: always; letters, numbers and dashes.</small></label><label class="w-fld"><span class="w-fl">Type</span><select data-f="kind"><option value="ollama">Ollama</option><option value="openai">OpenAI-compatible</option></select><small class="w-fh">What it is: how the dashboard talks to the model. Pick Ollama for a model running on this computer through Ollama. Pick OpenAI-compatible for a cloud service (OpenAI, or Google Gemini through its OpenAI-compatible address) or another server that speaks the same language. Needed: always.</small></label>' +
          '<label class="w-fld"><span class="w-fl">Address</span><input data-f="url" value="http://127.0.0.1:11434" size="28"><small class="w-fh">What it is: the web address the model answers on. Example: http://127.0.0.1:11434 for Ollama on this computer, or https://api.openai.com for OpenAI. Needed: always.</small></label><label class="w-fld"><span class="w-fl">Model</span><input data-f="model" placeholder="model (optional)" size="16"><small class="w-fh">What it is: the exact model name on that server. Examples: gpt-oss:20b (OpenAI), gemma3:12b (Google) or llama3.1:8b (Meta) in Ollama; gpt-4o-mini on OpenAI. Needed: optional; blank uses the first model the server lists.</small></label><label class="w-fld"><span class="w-fl">Key variable</span><input data-f="keyref" placeholder="key variable (cloud only)" size="22"><small class="w-fh">What it is: the NAME of an environment variable that holds your API key, not the key. Example: OPENAI_API_KEY. Set that variable in the terminal before you start the dashboard. Needed: only for cloud models; leave blank for Ollama.</small></label></div>' +
          '<div class="w-row"><button class="w-btn go" data-save="1">Save and test</button>' + (ms.length ? '<button class="w-btn go" data-next="1">Next</button>' : "") + '<button class="w-btn" data-skip="model">Skip for now</button></div>';
      } else if (cur === "agent") {
        var s = ob.sample, on = ag.filter(function (a) { return a.enabled; });
        h += '<div class="w-sub">Turn on an agent</div><p class="w-note">Agents are programs in ' + esc(ob.folder) + '. New agents start turned off. The package includes a sample, the Hello agent: it asks one question on the Approvals page and proposes one lesson, so you can see how everything fits.</p>';
        if (on.length) { h += '<div class="w-box w-ok">On: ' + esc(on.map(function (a) { return a.name; }).join(", ")) + "</div>"; }
        if (s && !s.enabled) { h += '<div class="w-row"><button class="w-btn go" data-sample="1">Turn on the Hello agent</button></div>'; }
        if (s && s.enabled) { h += '<div class="w-row"><button class="w-btn go" data-run="1">Run it now</button><span class="w-muted">Its question then waits under Workbench, Approval queue.</span></div>'; }
        if (!s && !ag.length) { h += '<p class="w-note">No agents yet. Copy examples/agents/hello from the package into ' + esc(ob.folder) + '/hello, or see Help, Agent format.</p>'; }
        h += '<div class="w-row">' + (on.length ? '<button class="w-btn go" data-next="1">Next</button>' : "") + '<button class="w-btn" data-skip="agent">Skip for now</button></div>';
      } else if (cur === "guardrails") {
        h += '<div class="w-sub">Pick guardrails</div><p class="w-note">Low, Medium or High. The dashboard enforces some of them itself (the kill switch, agents that are off, run time limits, keys stored as references only); the rest are written to ~/.conuco/guardrails.json for your agents to follow. Settings, Guardrails shows which is which.</p>' +
          '<div class="w-row">' + [["low", "Low: approvals before anything outbound or irreversible"], ["medium", "Medium (recommended): also a dry run before new automation, no public posting"], ["high", "High: also local models only"]].map(function (o) {
            return '<label><input type="radio" name="obg" value="' + o[0] + '"' + (o[0] === "medium" ? " checked" : "") + "> " + esc(o[1]) + "</label>"; }).join("") + "</div>" +
          '<div class="w-row"><button class="w-btn go" data-guard="1">Save</button><button class="w-btn" data-skip="guardrails">Skip for now</button></div>';
      } else if (cur === "widgets") {
        var pk = data.ad_picks || {groups: []};
        h += '<div class="w-sub">Pick your widgets</div><p class="w-note">Choose what shows on your pages. Approvals, runs, health, lessons and every setting are always on, and you can change this any time under Settings, Widgets. If a widget needs something you do not have yet, its card says what.</p>' +
          (window.ConucoPickCards ? window.ConucoPickCards.html(pk, function (g, x) { return pk.saved ? x.on : (x.on || (g.id === "model" && pk.has_model)); }) : "") +
          '<div class="w-row pk-bar"><button class="w-btn go" data-picks="1">Save and continue</button><button class="w-btn" data-skip="widgets">Keep the defaults</button></div>';
      } else {
        h += '<div class="w-big">You are set</div><table class="w-table">' + arr(ob.steps).map(function (x) { return "<tr><td>" + esc((NAMES[x.id] || x.id)) + '</td><td class="' + (x.status === "done" ? "w-ok" : "w-muted") + '">' + esc(x.status === "todo" ? "not yet" : x.status) + "</td></tr>"; }).join("") + "</table>" +
          '<p class="w-note">Home shows what needs you. Workbench holds approvals, your work board, runs and lessons. Health shows every add-on and this machine. Library has the docs and How it works. Settings has everything you just set, and Help explains each page.</p><div class="w-row"><button class="w-btn go" data-finish="1">Go to Home</button></div>';
      }
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? x.value.trim() : ""; };
      all(el, "[data-step]").forEach(function (b) { b.onclick = function () { go(b.getAttribute("data-step")); }; });
      all(el, "[data-next]").forEach(function (b) { b.onclick = next; });
      all(el, "[data-skip]").forEach(function (b) { b.onclick = function () { ctx.submit("ad-onboarding", {action: "skip", step: b.getAttribute("data-skip")}).then(next, next); }; });
      var sv = one(el, "[data-save]"); if (sv) { sv.onclick = function () { sv.disabled = true; var id = f("id") || "local";
        ctx.submit("ad-model", {id: id, kind: f("kind"), url: f("url"), model: f("model"), keyref: f("keyref"), default: true}).then(function (r) {
          if (!r.ok) { el.__dirty = false; el.__msg = ["w-err", r.error || "Not saved."]; return reload(el, me, ctx, FEEDS); }
          return ctx.submit("ad-model-test", {id: id}).then(function (t) { var ok = t.ok && t.test && t.test.ok;
            el.__dirty = false; el.__msg = ok ? ["w-ok", "Saved and reachable. Press Next."] : ["w-err", "Saved, but the test says: " + ((t.test && t.test.note) || t.error) + ". Fix it later under Settings, Models, or press Next."]; reload(el, me, ctx, FEEDS); });
        }); }; }
      var sm = one(el, "[data-sample]"); if (sm) { sm.onclick = function () { sm.disabled = true; send(el, me, ctx, FEEDS, "ad-agent", {id: ob.sample.id, enabled: true, may: ["write files"]}, "The Hello agent is on. Run it now, or press Next."); }; }
      var rn = one(el, "[data-run]"); if (rn) { rn.onclick = function () { rn.disabled = true; send(el, me, ctx, FEEDS, "ad-run", {agent: ob.sample.id}, "Started. Its question will wait under Workbench, Approval queue. Press Next."); }; }
      var gd = one(el, "[data-guard]"); if (gd) { gd.onclick = function () { var r = all(el, 'input[name="obg"]').filter(function (x) { return x.checked; })[0];
        ctx.submit("guardrails-save", {preset: r ? r.value : "medium"}).then(function (x) { if (x.ok && x.saved !== false) { next(); } else { el.__msg = ["w-err", x.error || arr(x.problems).join("; ")]; reload(el, me, ctx, FEEDS); } }); }; }
      if (window.ConucoPickCards && one(el, ".pk")) { window.ConucoPickCards.wire(el, function () { el.__dirty = true; }); }
      var pb = one(el, "[data-picks]"); if (pb) { pb.onclick = function () { pb.disabled = true; var want = {};
        all(el, "[data-pk]").forEach(function (c) { want[c.getAttribute("data-pk")] = c.checked; });
        if (!Object.keys(want).length) { el.__msg = ["w-err", "The widget list did not load. It has been reloaded; press Save and continue again."]; reload(el, me, ctx, FEEDS); return; }
        ctx.submit("ad-picks", {picks: want}).then(function (x) { if (x.ok) { location.reload(); } else { el.__dirty = false; el.__msg = ["w-err", x.error || "Not saved."]; reload(el, me, ctx, FEEDS); } }); }; }
      var fin = one(el, "[data-finish]"); if (fin) { fin.onclick = function () { fin.disabled = true; ctx.submit("ad-onboarding", {action: "finish"}).then(function () { el.__step = null; location.hash = "home"; reload(el, me, ctx, FEEDS); }); }; }
    }
  };
  ConucoWidgets.register("ad-welcome", me);
})();
