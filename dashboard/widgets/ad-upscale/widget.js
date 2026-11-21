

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
  var FEEDS = ["ad_upscale", "ad_addons"];
  var me = {
    render: function (el, data, ctx) {
      var d = data.ad_upscale, ad = data.ad_addons; if (!d || !ad) { return none(el, "The upscaler"); }
      var a = arr(ad.addons).filter(function (x) { return x.id === "upscaler"; })[0] || {};
      var h = '<div class="w-grid">' + tile("Prompts upscaled", d.prompts) + tile("This week", d.week) + tile("Model", a.model || "none", a.model ? "" : "w-warn", a.model ? "" : "models") +
        tile("Average time", d.avg_ms == null ? "n/a" : (d.avg_ms < 1500 ? d.avg_ms + " ms" : Math.round(d.avg_ms / 1000) + " s")) + "</div>";
      if (ctx.compact) { el.innerHTML = h; wire(el); return; }
      if (busy(el)) { return; }
      if (!a.model) { h += '<div class="needs"><b>Add a model under Settings, Models first.</b> Ollama on this machine is usually http://127.0.0.1:11434.</div>'; }
      h += '<div class="w-sub">Your rough idea</div><textarea data-f="prompt" rows="4" maxlength="4000" placeholder="e.g. help me plan a weekly backup check for my agents"></textarea>' +
        '<div class="w-row">' + (arr(ad.models).length > 1 ? '<select data-f="model" aria-label="Model">' + arr(ad.models).map(function (m) { return '<option value="' + esc(m) + '"' + (m === a.model ? " selected" : "") + ">" + esc(m) + "</option>"; }).join("") + "</select>" : "") +
        '<button class="w-btn go" data-up' + (a.model ? "" : " disabled") + '>Upscale</button><span class="w-muted" data-wait></span></div>';
      if (el.__out) {
        var o = el.__out;
        h += '<div class="w-sub">Upscaled by ' + esc(o.model) + '</div><pre data-out>' + esc(o.upscaled) + "</pre>" + (o.key_in_output ? '<div class="w-err">The answer looks like it carries a key; do not paste it anywhere.</div>' : "") +
          '<div class="w-row"><button class="w-btn go" data-copy>Copy</button><button class="w-btn" data-backlog>Put it on my Backlog</button></div>';
      }
      h += '<div class="w-note">' + esc(d.note) + " Your text goes only to the model you picked under Settings, Models.</div>";
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      if (el.__draft) { one(el, '[data-f="prompt"]').value = el.__draft; }
      var up = one(el, "[data-up]"); if (up) { up.onclick = function () {
        var txt = one(el, '[data-f="prompt"]').value, sel = one(el, '[data-f="model"]'); el.__draft = txt; up.disabled = true; one(el, "[data-wait]").textContent = "Asking your model...";
        ctx.submit("ad-upscale", {prompt: txt, model: sel ? sel.value : undefined}).then(function (r) {
          el.__dirty = false; if (r && r.ok) { el.__out = r; el.__msg = ["w-ok", "Done in " + Math.round(r.ms / 100) / 10 + " s."]; } else { el.__msg = ["w-err", (r && r.error) || "That did not work."]; }
          reload(el, me, ctx, FEEDS); }, function () { el.__dirty = false; el.__msg = ["w-err", "The dashboard did not answer."]; reload(el, me, ctx, FEEDS); }); }; }
      var cp = one(el, "[data-copy]"); if (cp) { cp.onclick = function () { var t = el.__out.upscaled;
        (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { cp.textContent = "Copied"; }, function () { var r = document.createRange(); r.selectNodeContents(one(el, "[data-out]")); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); cp.textContent = "Selected: press Ctrl-C"; }); }; }
      var bl = one(el, "[data-backlog]"); if (bl) { bl.onclick = function () { bl.disabled = true; var t = el.__out.upscaled;
        ctx.submit("ad-work", {title: (el.__draft || t).split("\n")[0].slice(0, 120), status: "backlog", note: t.slice(0, 2000)}).then(function (r) { el.__msg = r && r.ok ? ["w-ok", "On your Backlog."] : ["w-err", (r && r.error) || "Not saved."]; el.__dirty = false; reload(el, me, ctx, FEEDS); }); }; }
    }
  };
  ConucoWidgets.register("ad-upscale", me);
})();
