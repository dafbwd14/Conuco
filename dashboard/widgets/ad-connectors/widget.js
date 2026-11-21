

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

  var FEEDS = ["ad_connectors"];
  var me = {
    render: function (el, data, ctx) {
      if (busy(el)) { return; }
      var d = data.ad_connectors; if (!d) { return none(el, "Connectors"); }
      var cs = arr(d.connectors), on = cs.filter(function (c) { return c.enabled; }).length;
      var ready = cs.filter(function (c) { return /^(ready|reachable)/.test(c.status); }).length;
      var h = '<div class="w-grid">' + tile("Connectors", cs.length) + tile("On", on) + tile("Ready", ready + " of " + cs.length, ready < cs.length ? "w-warn" : "w-ok") + "</div>";
      if (ctx.compact) { el.innerHTML = h; return; }
      h += cs.length ? '<table class="w-table"><tr><th>Name</th><th>Kind</th><th>Program or URL</th><th>Agents</th><th>Status</th><th></th></tr>' + cs.map(function (c, i) {
        return "<tr><td>" + esc(c.id) + (c.enabled ? "" : ' <span class="w-pill">off</span>') + "</td><td>" + esc(c.kind) + '</td><td class="w-mono">' + esc(c.kind === "stdio" ? c.command.join(" ") : c.url) + "</td><td>" + esc(arr(c.agents).join(", ") || "none") + '</td><td class="' + (/^(ready|reachable)/.test(c.status) ? "w-ok" : "w-muted") + '">' + esc(c.status) + "</td><td>" +
          '<button class="w-btn" data-test="' + i + '">Test</button> <button class="w-btn" data-rm="' + i + '">Remove</button></td></tr>'; }).join("") + "</table>"
        : '<div class="w-note">No connectors yet.</div>';
      h += '<div class="w-sub">Add or change a connector</div><div class="w-fields"><label class="w-fld"><span class="w-fl">Name</span><input data-f="id" placeholder="name, like files" size="12"><small class="w-fh">A short name you choose, like files.</small></label><label class="w-fld"><span class="w-fl">Type</span><select data-f="kind"><option value="stdio">stdio (a local program)</option><option value="http">http (a URL)</option></select><small class="w-fh">stdio runs a program on this machine; http talks to a server at a URL.</small></label>' +
        '<label class="w-fld"><span class="w-fl">Command or URL</span><input data-f="target" placeholder="npx -y @modelcontextprotocol/server-filesystem /data  or  https://..." size="44"><small class="w-fh">The program to run with its arguments, or the server address.</small></label></div><div class="w-fields"><label class="w-fld"><span class="w-fl">Agents</span><input data-f="agents" placeholder="agents, comma separated" size="24"><small class="w-fh">Which agents may use it, separated by commas.</small></label><label class="w-fld"><span class="w-fl">Key variable</span><input data-f="keyref" placeholder="key variable (optional)" size="22"><small class="w-fh">Optional. The name of the environment variable that holds its key.</small></label>' +
        '<label style="display:inline"><input type="checkbox" data-f="enabled" checked> on</label><button class="w-btn go" data-save="1">Save</button></div>';
      el.innerHTML = h + msg(el); el.__msg = null; wire(el);
      var f = function (k) { var x = one(el, '[data-f="' + k + '"]'); return x ? (x.type === "checkbox" ? x.checked : x.value.trim()) : ""; };
      one(el, "[data-save]").onclick = function () { var kind = f("kind"), b = {id: f("id"), kind: kind, keyref: f("keyref"), enabled: f("enabled"), agents: f("agents") ? f("agents").split(",").map(function (s) { return s.trim(); }).filter(Boolean) : []};
        if (kind === "stdio") { b.command = f("target").split(/\s+/).filter(Boolean); } else { b.url = f("target"); }
        send(el, me, ctx, FEEDS, "ad-connector", b, "Saved."); };
      all(el, "[data-test]").forEach(function (b) { b.onclick = function () { b.disabled = true; send(el, me, ctx, FEEDS, "ad-connector-test", {id: cs[+b.getAttribute("data-test")].id}, "Tested."); }; });
      all(el, "[data-rm]").forEach(function (b) { b.onclick = function () { send(el, me, ctx, FEEDS, "ad-connector", {id: cs[+b.getAttribute("data-rm")].id, remove: true}, "Removed."); }; });
    }
  };
  ConucoWidgets.register("ad-connectors", me);
})();
