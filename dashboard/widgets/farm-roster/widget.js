

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };

  ConucoWidgets.register("farm-roster", {
    render: function (el, data, ctx) {
      var t = data.tree || {};
      var cards = Array.isArray(data.cards) ? data.cards : arr((data.cards || {}).cards);
      var reflect = cards.filter(function (c) { return /REFLECT/i.test(String(F(c, "Task") || "")); })
        .sort(function (a, b) { return String(F(b, "Updated") || "").localeCompare(String(F(a, "Updated") || "")); });
      var lineFor = function (bot) {
        var re = new RegExp("(^|\\n)[^\\n]*\\b" + bot.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b[^\\n]*", "i");
        for (var i = 0; i < reflect.length; i++) {
          var txt = String(F(reflect[i], "Handoff") || "") + "\n" + String(F(reflect[i], "body") || "");
          var m = txt.match(re);
          if (m) return { text: m[0].trim().slice(0, 300), card: F(reflect[i], "ID") };
        }
        return null;
      };
      var branches = arr(t.branches);
      if (!branches.length) { el.innerHTML = '<div class="w-empty">No roster data yet.</div>'; return; }
      el.innerHTML = branches.map(function (b) {
        return '<div class="fr-branch"><div class="w-sub">' + esc(b.name) + "</div>" + arr(b.bots).map(function (bot) {
          var r = lineFor(bot.name);
          var spec = { kind: "Bot", title: bot.name, state: bot.awake ? "green" : "grey", badges: [b.name, bot.awake ? "awake" : "asleep", bot.env || bot.environment].filter(Boolean),
            facts: [["Branch", b.name], ["Open cards", bot.cards || 0]].concat(Object.keys(bot).filter(function (k) { return ["name", "awake", "cards"].indexOf(k) < 0 && bot[k] != null && typeof bot[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), bot[k]]; })),
            text: [["Latest self-report" + (r && r.card ? " (" + r.card + ")" : ""), r ? r.text : "No self-report this week."]],
            cardsBy: { field: "Producer", value: bot.name, title: "Cards " + bot.name + " produced, last 30 days" } };
          return '<div class="fr-bot"' + dt(spec) + '><span class="w-dot w-' + (bot.awake ? "green" : "grey") + '"></span><b>' + esc(bot.name) + "</b> " +
            '<span class="w-muted">' + esc(bot.cards || 0) + " open cards</span>" +
            (r ? '<div class="fr-line">' + esc(r.text) + (r.card ? ' <span class="w-muted">' + esc(r.card) + "</span>" : "") + "</div>" : '<div class="w-muted">No self-report this week.</div>') + "</div>";
        }).join("") + "</div>";
      }).join("");
    }
  });
})();
