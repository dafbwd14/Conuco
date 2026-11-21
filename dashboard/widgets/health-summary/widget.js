


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  function tile(n, label, colour, tab) { return '<a class="sm-t ' + (n || n === "-" ? colour : "zero") + '" href="#' + tab + '"><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></a>"; }
  ConucoWidgets.register("health-summary", {
    render: function (el, data, ctx) {
      var bots = arr(data.roster && data.roster.bots), off = bots.filter(function (b) { return b.wake_disabled; });
      var lanes = arr(data.lanes), low = lanes.filter(function (l) { return l.state === "red" || l.state === "amber"; });
      var infra = arr(data.infra && data.infra.items), open = infra.filter(function (i) { return !/^(done|complete|ok)$/i.test(String(i.status || "")); });
      var rel = data.release || {};

      var h = '<div class="sm-tiles">' + tile(low.length, "lanes below the bar", lanes.some(function (l) { return l.state === "red"; }) ? "red" : "amber", "farm") +
        tile(open.length, "infra items not done", "amber", "infra") + tile(rel.dashboard || rel.name || "-", "release on this site", "green", "releases") + "</div>";
      var att = low.map(function (l) { return {dt: {kind: "Lane score", title: l.lane + " lane", state: l.state, stats: [[l.score == null ? "n/a" : l.score, "score"], [l.pass, "PASS"], [l.fail, "FAIL"], [l.pending, "pending"]],
          cardsBy: {field: "Lane", value: l.lane, title: "Latest cards in this lane"}}, st: l.state, id: l.lane + " lane", tx: "score " + (l.score == null ? "n/a" : l.score) + ", " + l.fail + " FAIL in 7 days"}; })
        .concat(open.map(function (i) { return {dt: {kind: "Infra item", title: i.item, badges: [i.area, i.status], facts: [["Now", i.now], ["Next", i.next]], lists: [["Evidence missing", arr(i.evidence_missing)]]}, st: "amber", id: i.area, tx: i.item + ": " + (i.status || "")}; }));
      h += '<div class="sm-h">Needs a look <b>' + att.length + "</b></div>";
      h += att.length ? att.slice(0, 6).map(function (a) {
        return '<div class="sm-r" data-dt="' + esc(JSON.stringify(a.dt)) + '" tabindex="0">' + (ctx && ctx.state ? ctx.state(a.st) : "") + '<span class="id">' + esc(a.id) + '</span><span class="tx">' + esc(a.tx) + "</span></div>";
      }).join("") + (att.length > 6 ? '<a class="sm-more" href="#infra">and ' + (att.length - 6) + " more</a>" : "")
        : '<div class="sm-ok">' + (ctx && ctx.state ? ctx.state("green") : "") + "Every lane is at the bar and every infra item is done.</div>";
      el.innerHTML = h;
    }
  });
})();
