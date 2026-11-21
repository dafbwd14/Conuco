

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

  var KN = {model: "Models", agent: "Agents", connector: "Connectors", schedule: "Schedules", system: "This machine"};
  var DOT = {ok: "green", warn: "amber", fail: "red", off: "grey"};
  var gb = function (b) { return b == null ? "" : (b / Math.pow(2, 30)).toFixed(1) + " GB"; };
  ConucoWidgets.register("ad-health", {
    render: function (el, data, ctx) {
      var d = data.ad_health; if (!d) { return none(el, "Health"); }
      var want = ctx.opts && ctx.opts.kinds ? ctx.opts.kinds : ["model", "agent", "connector", "schedule", "system"];
      var items = arr(d.items).filter(function (i) { return want.indexOf(i.kind) >= 0; });
      var bad = items.filter(function (i) { return i.state === "fail"; }), warn = items.filter(function (i) { return i.state === "warn"; });
      var h = '<div class="w-grid">' + want.map(function (k) { var b = (d.by_kind || {})[k] || {ok: 0, warn: 0, fail: 0, off: 0, total: 0};
        var cls = b.fail ? "w-err" : b.warn ? "w-warn" : b.total ? "w-ok" : "";
        return '<div class="w-box w-click" data-kind="' + k + '"><div class="w-muted">' + esc(KN[k]) + '</div><div class="w-big ' + cls + '">' + (b.total ? (b.ok + " of " + (b.total - b.off) + " healthy") : "none") + '</div><div class="w-note">' +
          [b.fail ? b.fail + " failing" : "", b.warn ? b.warn + " to check" : "", b.off ? b.off + " off" : ""].filter(Boolean).join(", ") + "</div></div>"; }).join("") + "</div>";
      var probs = bad.concat(warn);
      if (probs.length) {
        h += '<table class="w-table">' + probs.slice(0, ctx.compact ? 4 : 12).map(function (i, n) {
          return '<tr class="w-click" data-p="' + n + '"><td><span class="' + (i.state === "fail" ? "w-err" : "w-warn") + '">' + (i.state === "fail" ? "failing" : "check") + "</span></td><td>" + esc(KN[i.kind].replace(/s$/, "")) + ": <b>" + esc(i.id) + "</b></td><td>" + esc(i.note) + "</td></tr>"; }).join("") + "</table>";
        if (probs.length > (ctx.compact ? 4 : 12)) { h += '<div class="w-note">' + (probs.length - (ctx.compact ? 4 : 12)) + " more; open a tile above.</div>"; }
      } else if (items.length) { h += '<div class="w-note w-ok">Everything checked is healthy.</div>'; }
      if (!ctx.compact && want.indexOf("system") >= 0 && d.machine) {
        var m = d.machine;
        h += '<div class="w-sub">This machine</div><div class="w-grid">' + tile("Disk", m.disk ? m.disk.used_pct + "% used" : "unknown", m.disk && m.disk.used_pct >= 85 ? "w-warn" : "", "", m.disk ? gb(m.disk.free) + " free" : "") +
          tile("Memory", m.memory ? gb(m.memory.total) : "unknown", "", "", m.memory && m.memory.available ? gb(m.memory.available) + " available" : "") +
          tile("Load", m.load ? m.load.join(" / ") : "unknown", "", "", (m.cpus || "?") + " CPUs; 1, 5, 15 min") +
          tile("Dashboard", Math.round(d.uptime_s / 60) + " min up", "", "", "~/.conuco holds " + Math.round((m.conuco_bytes || 0) / 1024) + " KB") + "</div>";
        h += '<div class="w-note">Models and web connectors are checked every ' + Math.round(d.probe_every_s / 60) + " minutes while the dashboard runs.</div>";
      }
      el.innerHTML = h;
      var spec = function (i) { return {kind: KN[i.kind].replace(/s$/, "") + " health", id: i.id, title: i.id, state: DOT[i.state],
        facts: [["State", i.state], ["Now", i.note], ["Last check", when(ctx, i.checked) || "not yet"], ["Response time", i.ms != null ? i.ms + " ms" : ""], ["Detail", i.detail],
          ["Last error", i.last_error ? i.last_error.note + " (" + when(ctx, i.last_error.at) + ")" : "none"]]}; };
      all(el, "[data-p]").forEach(function (r) { r.onclick = function () { ctx.detail(spec(probs[+r.getAttribute("data-p")])); }; });
      all(el, "[data-kind]").forEach(function (b) { b.onclick = function () { var k = b.getAttribute("data-kind"), rows = items.filter(function (i) { return i.kind === k; });
        ctx.detail({kind: "Health", title: KN[k] + ": " + rows.length, table: {head: ["Name", "State", "Now", "Last check", "Response", "Last error"],
          rows: rows.map(function (i) { return [i.id, i.state, i.note, when(ctx, i.checked), i.ms != null ? i.ms + " ms" : "", i.last_error ? i.last_error.note : ""]; })},
          note: rows.length ? "" : "None yet. Add them under Settings."}); }; });
    }
  });
})();
