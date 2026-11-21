

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("release-notes", {
    render: function (el, data) {
      var n = data.notes;
      if (!n) { el.innerHTML = "<div class=\"w-muted\">No release notes.</div>"; return; }
      el.innerHTML = arr(n.releases).map(function (r, i) {
        return "<details" + (i === 0 ? " open" : "") + "><summary><b>" + esc(r.version) + "</b> <span class=\"w-muted\">" + esc(r.date) + "</span>" + (r.version === n.running ? " <span class=\"w-pill lock\">running</span>" : "") + " " + esc(String(r.title).slice(0, 160)) + "</summary><pre>" + esc(r.body) + "</pre></details>";
      }).join("");
    }
  });
})();
