


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var DOT = { done: "green", partial: "amber", gap: "red", decision: "amber" };

  ConucoWidgets.register("infra-status", {
    render: function (el, data) {
      var d = data.infra;
      if (!d) { el.innerHTML = "<div class=\"w-muted\">The infrastructure status is on the admin site.</div>"; return; }
      var items = arr(d.items), n = {};
      items.forEach(function (i) { n[i.status] = (n[i.status] || 0) + 1; });
      var h = "<div class=\"w-row\">" + ["done", "partial", "gap", "decision"].map(function (s) {
        return "<span class=\"w-pill\"><span class=\"w-dot w-" + DOT[s] + "\"></span>" + esc(s) + " " + (n[s] || 0) + "</span>";
      }).join("") + "<span class=\"w-muted\">as of " + esc(d.as_of || "") + "</span></div>";
      h += "<table class=\"w-table\"><tr><th>Area</th><th>Item</th><th>State</th><th>Now</th><th>Next</th><th>Evidence</th></tr>" + items.map(function (i) {
        return "<tr><td>" + esc(i.area) + "</td><td><b>" + esc(i.item) + "</b></td><td><span class=\"w-dot w-" + (DOT[i.status] || "grey") + "\"></span>" + esc(i.status) + "</td>" +
          "<td>" + esc(i.now) + "</td><td class=\"w-muted\">" + esc(i.next) + "</td><td class=\"w-mono\">" +
          arr(i.evidence_present).map(esc).join("<br>") + (arr(i.evidence_missing).length ? "<span class=\"w-err\"><br>missing: " + arr(i.evidence_missing).map(esc).join(", ") + "</span>" : "") + "</td></tr>";
      }).join("") + "</table>";
      el.innerHTML = h;
    }
  });
})();
