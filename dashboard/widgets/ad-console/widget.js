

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
  var FEEDS = ["ad_console"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_console; if (!d) { return none(el, "The console"); }
      var h = '<div class="w-grid" data-tiles>' + tile("Model", d.model || "none", d.model ? "" : "w-warn", d.model ? "" : "models") + tile("Replies so far", d.replies) +
        tile("Average reply", d.avg_ms == null ? "n/a" : (d.avg_ms < 1500 ? d.avg_ms + " ms" : Math.round(d.avg_ms / 1000) + " s")) + (d.local_only ? tile("Guardrail", "local models only") : "") + "</div>";
      if (ctx.compact) { el.innerHTML = h; wire(el); return; }
      if (el.__built && one(el, "[data-tiles]")) {   // keep the conversation; refresh the counts and the Send button
        var tl = one(el, "[data-tiles]"), tmp = document.createElement("div"); tmp.innerHTML = h; tl.innerHTML = tmp.firstChild.innerHTML;
        var sbx = one(el, "[data-send]"); if (sbx && !el.__waiting) { sbx.disabled = !d.model; }
        var nd = one(el, "[data-needmodel]"); if (nd && d.model) { nd.remove(); }
        return;
      }
      el.__built = true; el.__log = el.__log || [];
      if (!d.model) { h += '<div class="needs" data-needmodel><b>Add a model under Settings, Models first.</b> Ollama on this machine is usually http://127.0.0.1:11434.</div>'; }
      h += '<div class="w-chat" data-chat></div><textarea data-f="say" rows="3" maxlength="8000" placeholder="Ask your model something. Enter sends; Shift-Enter makes a new line."></textarea>' +
        '<div class="w-row">' + (arr(d.models).length > 1 ? '<select data-f="model" aria-label="Model">' + arr(d.models).map(function (m) { return '<option value="' + esc(m) + '"' + (m === d.model ? " selected" : "") + ">" + esc(m) + "</option>"; }).join("") + "</select>" : "") +
        '<button class="w-btn go" data-send' + (d.model ? "" : " disabled") + '>Send</button><button class="w-btn" data-clear>New conversation</button><span class="w-muted" data-wait></span></div>' +
        '<div class="w-note">' + esc(d.note) + "</div>";
      el.innerHTML = h; wire(el);
      var box = one(el, "[data-chat]"), ta = one(el, '[data-f="say"]'), wait = one(el, "[data-wait]"), sb = one(el, "[data-send]");
      var draw = function () { box.innerHTML = el.__log.map(function (m) { return '<div class="w-say ' + (m.role === "user" ? "me" : "ai") + '">' + esc(m.content) + "</div>"; }).join("") || '<div class="w-muted">Nothing yet.</div>'; box.scrollTop = box.scrollHeight; };
      draw();
      var go = function () {
        var txt = ta.value.trim(); if (!txt || sb.disabled) { return; }
        el.__log.push({role: "user", content: txt}); ta.value = ""; draw(); sb.disabled = true; el.__waiting = true; wait.textContent = "Waiting for your model...";
        var sel = one(el, '[data-f="model"]');
        ctx.submit("ad-chat", {messages: el.__log.slice(-40).map(function (m) { return {role: m.role, content: m.content.slice(0, 8000)}; }), model: sel ? sel.value : undefined}).then(function (r) {
          sb.disabled = false; el.__waiting = false;
          if (r && r.ok) { el.__log.push({role: "assistant", content: r.reply}); wait.textContent = r.model + ", " + Math.round(r.ms / 100) / 10 + " s"; }
          else { el.__log.pop(); ta.value = txt; wait.textContent = (r && r.error) || "That did not work."; }
          draw(); }, function () { sb.disabled = false; el.__waiting = false; el.__log.pop(); ta.value = txt; wait.textContent = "The dashboard did not answer."; draw(); });
      };
      sb.onclick = go;
      ta.addEventListener("keydown", function (ev) { if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); go(); } });
      one(el, "[data-clear]").onclick = function () { el.__log = []; wait.textContent = ""; draw(); };
    }
  };
  ConucoWidgets.register("ad-console", me);
})();
