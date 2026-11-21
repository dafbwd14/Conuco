

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("runbook", {
    render: function (el, data, ctx) {
      var r = data.runbook;
      if (!r) { el.innerHTML = "<div class=\"w-muted\">Runbook not available.</div>"; return; }
      var h = "<div class=\"w-note\">Built " + esc(ctx && ctx.fmt ? ctx.fmt(r.generated_at) : r.generated_at) + " from dashboard " + esc(r.version) + ".</div>";
      h += "<div class=\"w-sub\">Procedures</div>" + arr(r.procedures).map(function (p) { return "<div class=\"w-box\" style=\"margin:6px 0\"><b>" + esc(p.title) + "</b><ol>" + arr(p.steps).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ol></div>"; }).join("");
      h += "<div class=\"w-sub\">Sites</div><table class=\"w-table\"><tr><th>Site</th><th>Branch</th><th>Port</th><th>Runs as</th></tr>" + arr(r.sites).map(function (s) { return "<tr><td>" + esc(s.label) + "</td><td>" + esc(s.branch) + "</td><td>" + esc(s.port) + "</td><td>" + esc(s.runtime) + "</td></tr>"; }).join("") + "</table>";
      h += "<div class=\"w-sub\">Scheduled jobs</div>" + (arr(r.jobs).length ? "<table class=\"w-table\"><tr><th>Job</th><th>Loaded</th><th>Next run</th></tr>" + arr(r.jobs).map(function (j) { return "<tr><td class=\"w-mono\">" + esc(j.label) + "</td><td>" + (j.loaded ? "yes" : "no") + "</td><td>" + esc(j.next_run || (j.keepalive ? "always on" : "-")) + "</td></tr>"; }).join("") + "</table>" : "<div class=\"w-muted\">No job list on this host.</div>");
      h += "<div class=\"w-sub\">Docs on disk</div>" + (arr(r.docs).length ? arr(r.docs).map(function (d) { return "<span class=\"w-pill\">" + esc(d) + "</span>"; }).join("") : "<div class=\"w-muted\">none</div>");
      el.innerHTML = h;
    }
  });
})();
