


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  function tile(n, label, colour, tab) { return '<a class="sm-t ' + (n ? colour : "zero") + '" href="#' + tab + '"><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></a>"; }
  ConucoWidgets.register("library-summary", {
    render: function (el, data) {
      var L = data.lessons || {}, lessons = arr(L.lessons), viol = arr(L.violations).reduce(function (n, v) { return n + (v.week_count || 0); }, 0);

      var src = data.brain_index_summary || data.brain_index, bi = src && src.ok !== false ? src : null, classes = bi ? arr(bi.classes) : [];
      var items = bi ? (bi.item_count || arr(bi.items).length || classes.reduce(function (n, c) { return n + arr(c.divisions).reduce(function (m, d) { return m + (d.notes || 0); }, 0); }, 0)) : 0;
      var ad = arr(data.adoption && data.adoption.items), adopted = ad.filter(function (i) { return i.adopted || i.kind === "adoption"; }).length;
      var notes = data.notes || {}, last = arr(notes.releases)[0];
      el.innerHTML = '<div class="sm-tiles">' + tile(lessons.length, "lessons", "blue", "lessons") + tile(viol, "rule breaks this week", "amber", "lessons") +
        tile(items, "Brain items in " + classes.length + " sections", "green", "brain") + tile(ad.length, "research ideas tracked", "blue", "research") +
        (adopted ? tile(adopted, "adopted", "green", "research") : "") + tile(notes.running || (last && last.version) || "-", last ? "running; latest note " + last.date : "running", "green", "notes") + "</div>";
    }
  });
})();
