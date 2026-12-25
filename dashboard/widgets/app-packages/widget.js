




(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var OPEN = typeof WeakMap === "function" ? new WeakMap() : null;  /* Gemini r1: open/closed per widget box, not shared */
  function isOpen(el) { return OPEN ? !!OPEN.get(el) : !!el.__open; }
  function setOpen(el, v) { if (OPEN) { OPEN.set(el, v); } else { el.__open = v; } }
  var DOT = { ok: "green", degraded: "amber", down: "red", unknown: "grey" };
  function tile(n, label, colour) { return '<div class="sm-t ' + (n ? colour : "zero") + '"><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></div>"; }
  function row(p) {
    var st = p.status || {}, f = p.files || {};
    var fileTxt = p.files ? (f.missing || f.changed || f.outside ? (f.missing + f.changed + f.outside) + " file(s) do not match" + (f.first_problem ? " (first: " + f.first_problem + ")" : "") : f.ok + " file(s) match") : "";
    return "<tr><td>" + esc(p.name || p.folder) + ' <span class="w-mono w-muted">' + esc(p.id || "") + " " + esc(p.version || "") + "</span></td>" +
      "<td>" + esc(p.type || "?") + (p.for_here === false ? ' <span class="w-muted">not for this edition</span>' : "") + "</td>" +
      "<td>" + (p.valid ? '<span class="w-dot w-green"></span>Manifest OK' : '<span class="w-dot w-red"></span>' + esc(arr(p.problems).slice(0, 2).join("; "))) + "</td>" +
      '<td class="w-muted">' + esc(fileTxt) + "</td>" +
      "<td>" + (p.type === "app" ? '<span class="w-dot w-' + (DOT[st.state] || "grey") + '"></span>' + esc(st.state || "not read") + (st.last_error ? ' <span class="w-muted">' + esc(st.last_error) + "</span>" : "") : '<span class="w-muted">no page</span>') + "</td></tr>";
  }
  function render(el, data, ctx) {
      var a = data.apps;
      if (!a) { el.innerHTML = '<div class="w-muted">The apps list is on the admin site.</div>'; return; }
      var c = a.counts || {}, pk = arr(a.packages);
      var h = '<div class="sm-tiles">' + tile(c.packages || 0, "packages", "green") + tile(c.invalid || 0, "manifest problems", "red") +
        tile(c.files_mismatch || 0, "file mismatches", "red") + tile(c.apps_ok || 0, "apps OK", "green") +
        tile((c.apps_degraded || 0) + (c.apps_down || 0), "apps degraded or down", "amber") + tile(c.waiting_on_owner || 0, "waiting on you", "amber") + "</div>";
      h += '<div class="w-note">Read only. Packages are checked, not loaded: ' + esc(a.signing || "") + ". Folder: <span class=\"w-mono\">" + esc(a.apps_dir || "") + "</span></div>";
      if (!pk.length) { h += '<div class="w-muted">No packages in the apps folder yet.</div>'; }
      else {
        h += '<button class="w-btn" data-act="toggle">' + (isOpen(el) ? "Hide the packages" : "Show the " + pk.length + " package" + (pk.length === 1 ? "" : "s")) + "</button>";
        if (isOpen(el)) { h += '<table class="w-table"><tr><th>Package</th><th>Type</th><th>Manifest</th><th>Files</th><th>Status</th></tr>' + pk.map(row).join("") + "</table>"; }
      }
      el.innerHTML = h;
      el.onclick = function (ev) {
        var b = ev.target.closest ? ev.target.closest("[data-act=toggle]") : null;
        if (b) { setOpen(el, !isOpen(el)); render(el, data, ctx); }
      };
  }

  ConucoWidgets.register("app-packages", { render: render });
})();
