

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel

  ConucoWidgets.register("backup-recovery", {
    render: function (el, data, ctx) {
      var hw = data.hardware || {};
      var b = hw.backup || {};
      var parts = b.parts || {};
      var row = function (label, p) {
        p = p || {};
        var st = p.state || "grey";
        return '<tr' + dt({ kind: "Backup", title: label, state: st, facts: [["State", st], ["Detail", p.detail || "no data"], ["Checked", p.checked_at]].concat(Object.keys(p).filter(function (k) { return ["state", "detail", "checked_at"].indexOf(k) < 0 && typeof p[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), p[k]]; })),
          note: "Overall backup: " + (b.detail || "no data") }) + '><td><span class="w-dot w-' + esc(st) + '"></span>' + label + "</td><td>" + esc(p.detail || "no data") + '</td><td class="w-muted">' + esc(p.checked_at || "") + "</td></tr>";
      };
      el.innerHTML = '<div class="br-head"><span class="w-dot w-' + esc(b.state || "grey") + '"></span><b>Backup and recovery</b> <span class="w-muted">' + esc(b.detail || "") + "</span></div>" +
        '<table class="w-table"><tbody>' + row("NAS snapshot", parts.snapshot) + row("Cloud Sync to Google Drive", parts.cloud_sync) + row("GitHub push (12-hour)", parts.github_push) + "</tbody></table>" +
        (parts.snapshot || parts.cloud_sync || parts.github_push ? "" : '<div class="w-foot">Per-part detail appears once the hardware check splits backup into snapshot, cloud_sync and github_push.</div>');
    }
  });
})();
