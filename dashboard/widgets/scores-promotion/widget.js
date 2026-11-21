





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };
  var list = function (d, key) { return Array.isArray(d) ? d : (d && Array.isArray(d[key]) ? d[key] : []); };
  var LADDER = ["Guatiao", "Naboria", "Nitaino", "Cacique", "Duho"];
  var SHADOW = {};

  function reports(cards) {
    var reflect = cards.filter(function (c) { return /REFLECT/i.test(String(F(c, "Task") || "")); })
      .sort(function (a, b) { return String(F(b, "Updated") || "").localeCompare(String(F(a, "Updated") || "")); });
    return function (bot) {
      var re = new RegExp("(^|\\n)[^\\n]*\\b" + bot.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b[^\\n]*", "i");
      for (var i = 0; i < reflect.length; i++) {
        var m = (String(F(reflect[i], "Handoff") || "") + "\n" + String(F(reflect[i], "body") || "")).match(re);
        if (m) { return { text: m[0].trim().slice(0, 300), card: F(reflect[i], "ID") }; }
      }
      return null;
    };
  }
  function tile(n, label, colour, spec) {
    return '<div class="sm-t ' + (n ? colour : "zero") + '"' + (spec && n ? dt(spec) + ' tabindex="0"' : "") + '><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></div>";
  }

  ConucoWidgets.register("scores-promotion", {
    render: function (el, data, ctx) {
      var cards = list(data.cards, "cards");
      var roster = list(data.roster, "bots");
      var since = Date.now() - 14 * 864e5;
      var by = {};
      cards.forEach(function (c) {
        var who = F(c, "Producer"); if (!who) return;
        var t = Date.parse(F(c, "Updated") || F(c, "Last edited") || "");
        if (t && t < since) return;
        var v = String(F(c, "Verification result") || "").toUpperCase();
        var s = by[who] || (by[who] = { pass: 0, fail: 0, total: 0 });
        s.total++;
        if (v === "PASS") s.pass++; else if (v === "FAIL") s.fail++;
      });
      var levelOf = {}, shadowOf = {}, off = {}, live = {}, branchOf = {};
      (data.tree && Array.isArray(data.tree.branches) ? data.tree.branches : []).forEach(function (b) {
        (b.bots || []).forEach(function (x) { live[x.name] = x; branchOf[x.name] = b.name; if (!by[x.name]) { by[x.name] = { pass: 0, fail: 0, total: 0 }; } });
      });
      roster.forEach(function (r) {
        var n = F(r, "name"); if (!n) return;
        if (F(r, "wake_disabled")) { off[n] = true; }
        if (!by[n]) { by[n] = { pass: 0, fail: 0, total: 0 }; }
        var lv = F(r, "level"); if (lv != null) levelOf[n] = String(lv).replace(/^L/i, "");
        if (String(F(r, "environment") || F(r, "env") || "").toLowerCase() === "shadow") shadowOf[n] = true;
      });
      var selfReport = reports(cards);
      var rows = Object.keys(by).map(function (n) {
        var s = by[n], graded = s.pass + s.fail, t = live[n] || {};
        return { name: n, pass: s.pass, fail: s.fail, total: s.total, score: graded ? s.pass / graded : null, shadow: !!(shadowOf[n] || SHADOW[n]),
          awake: !!t.awake, open: t.cards || 0, off: !!off[n], branch: branchOf[n] || "", report: selfReport(n) };
      });
      var scored = rows.filter(function (r) { return r.score != null; }).sort(function (a, b) { return b.score - a.score || b.pass - a.pass; });
      var tp = 0, tf = 0; rows.forEach(function (r) { tp += r.pass; tf += r.fail; });
      var farm = tp + tf ? Math.round(100 * tp / (tp + tf)) : null;
      var top = scored.slice(0, 3).map(function (r) { return r.name; });
      var bottom = scored.slice(-3).map(function (r) { return r.name; }).filter(function (n) { return top.indexOf(n) < 0; });
      var stateOf = function (sc) { return sc == null ? "grey" : sc >= 0.85 ? "green" : sc >= 0.6 ? "amber" : "red"; };
      var reEval = rows.filter(function (r) { return bottom.indexOf(r.name) >= 0 || (r.score != null && r.score < 0.6); });
      var awake = rows.filter(function (r) { return r.awake; }), wakesOff = rows.filter(function (r) { return r.off; });
      var noReport = rows.filter(function (r) { return !r.report; });
      var cand = rows.filter(function (r) { var lv = levelOf[r.name]; return !r.shadow && r.score != null && r.score >= 0.9 && r.pass >= 3 && lv != null && +lv < 4; });
      var listSpec = function (title, list) { return { kind: "Bots", title: title, stats: [[list.length, "bots"]],
        table: { head: ["Bot", "Score", "Open cards", "Heartbeat"], rows: list.map(function (r) { return [r.name, r.score == null ? "n/a" : Math.round(r.score * 100) + "%", r.open, r.awake ? "awake" : "asleep"]; }) },
        note: "Each bot's full card is on Health, Bots and heartbeats." }; };
      if (ctx && ctx.compact) {
        var st0 = stateOf(farm == null ? null : farm / 100);
        var c = '<div class="sm-tiles"><div class="sm-t ' + (farm == null ? "zero" : st0) + '"><span class="n">' + (farm == null ? "n/a" : farm + "%") + '</span><span class="l">farm score, 14 days</span></div>' +
          tile(rows.length, "bots", "blue", listSpec("All bots", rows)) + tile(awake.length, "awake now", "green", listSpec("Awake now (a card in the last hour)", awake)) +
          tile(reEval.length, "to re-evaluate", "red", listSpec("Scores to re-evaluate", reEval)) + tile(wakesOff.length, "wakes off", "amber", listSpec("Wakes off", wakesOff)) +
          tile(noReport.length, "no self-report", "amber", listSpec("No self-report this week", noReport)) + tile(cand.length, "promotion candidates", "green", listSpec("Promotion candidates (signal only)", cand)) + "</div>";
        var att = reEval.concat(wakesOff.filter(function (r) { return reEval.indexOf(r) < 0; }));
        c += '<div class="sm-h">Needs a look <b>' + att.length + "</b></div>" + (att.length ? att.slice(0, 5).map(function (r) {
          return '<div class="sm-r" tabindex="0"' + dt(listSpec(r.name, [r])) + ">" + (ctx.state ? ctx.state(r.off && reEval.indexOf(r) < 0 ? "amber" : "red") : "") + '<span class="id">' + esc(r.name) + '</span><span class="tx">' +
            esc((r.score == null ? "no score" : "score " + Math.round(r.score * 100) + "%") + (r.off ? ", wakes off" : "")) + "</span></div>";
        }).join("") + (att.length > 5 ? '<a class="sm-more" href="#farm">and ' + (att.length - 5) + " more</a>" : "") : '<div class="sm-ok">' + (ctx.state ? ctx.state("green") : "") + "No bot below the bar.</div>");
        el.innerHTML = c; return;
      }
      var html = ['<div class="sp-head"><div class="sp-farm sp-' + stateOf(farm == null ? null : farm / 100) + '">' +
        '<div class="sp-big">' + (farm == null ? "n/a" : farm + "%") + '</div><div>Bot score, last 14 days (provisional)</div></div>' +
        '<div class="sp-ladder">' + LADDER.map(function (n, i) { return '<span class="sp-step">L' + i + " " + n + "</span>"; }).join("") + "</div></div>"];

      var sorted = rows.sort(function (a, b) { return (b.score == null ? -1 : b.score) - (a.score == null ? -1 : a.score) || b.total - a.total; });
      function botCard(r) {
        var lv = levelOf[r.name];
        var lvText = r.shadow ? "Shadow" : lv != null && LADDER[+lv] ? "L" + lv + " " + LADDER[+lv] : "Level unknown";
        var notes = [];
        if (top.indexOf(r.name) >= 0) notes.push('<span class="sp-badge sp-top">top 3</span>');
        if (bottom.indexOf(r.name) >= 0) notes.push('<span class="sp-badge sp-low">re-evaluate</span>');
        if (r.shadow) notes.push(r.score != null && r.score >= 0.9 && r.pass >= 3 ? '<span class="sp-badge sp-top">publish-ready candidate</span>' : '<span class="sp-badge">not publish-ready</span>');
        else if (r.score != null && r.score >= 0.9 && r.pass >= 3 && lv != null && +lv < 4) notes.push('<span class="sp-badge sp-up">promotion candidate</span>');
        var st = stateOf(r.score), pct = r.score == null ? null : Math.round(r.score * 100);
        if (r.off) notes.push('<span class="sp-badge sp-low">wakes off</span>');
        var spec = { kind: r.shadow ? "Shadow bot score" : "Bot score", title: r.name, state: st, badges: [lvText, r.branch, r.awake ? "awake" : "asleep"].filter(Boolean).concat(notes.map(function (n) { return n.replace(/<[^>]+>/g, ""); })),
          stats: [[pct == null ? "n/a" : pct + "%", "score, 14 days"], [r.pass, "PASS"], [r.fail, "FAIL"], [r.total, "cards produced"], [r.open, "open cards"]],
          text: [["Latest self-report" + (r.report && r.report.card ? " (" + r.report.card + ")" : ""), r.report ? r.report.text : "No self-report this week."]],
          cardsBy: { field: "Producer", value: r.name, title: "Cards " + r.name + " produced (newest first)" }, note: "Provisional until the R4 fidelity rubric is approved. Promotion needs Auditor's audit and Owner's yes." };
        return '<button type="button" class="sp-card sp-c-' + st + '"' + dt(spec) + '><span class="sp-nm">' + esc(r.name) + '</span><span class="sp-lv">' + esc(lvText) + "</span>" +
          '<span class="sp-sc sp-' + st + '"><span class="sp-big">' + (pct == null ? "n/a" : pct + "%") + "</span></span>" +
          '<span class="sp-bar"><i style="width:' + (pct == null ? 0 : pct) + '%"></i></span>' +
          '<span class="sp-nums"><span><b>' + r.pass + "</b> pass</span><span><b>" + r.fail + "</b> fail</span><span><b>" + r.total + "</b> cards</span></span>" +
          '<span class="sp-hb"><span class="w-dot w-' + (r.awake ? "green" : "grey") + '"></span>' + (r.awake ? "awake" : "asleep") + " · <b>" + esc(r.open) + "</b> open</span>" +
          '<span class="sp-rep' + (r.report ? "" : " sp-none") + '" title="' + esc(r.report ? r.report.text : "") + '">' + esc(r.report ? r.report.text : "No self-report this week") + "</span>" +
          (notes.length ? '<span class="sp-notes">' + notes.join(" ") + "</span>" : "") + "</button>";
      }
      var farmBots = sorted.filter(function (r) { return !r.shadow; }), shadowBots = sorted.filter(function (r) { return r.shadow; });
      html.push('<div class="sp-sub">Bots <small>' + farmBots.length + '</small></div><div class="sp-grid">' + farmBots.map(botCard).join("") + "</div>");
      if (shadowBots.length) { html.push('<div class="sp-sub">Shadow bots <small>' + shadowBots.length + ' · judged on publish-readiness, not the ladder</small></div><div class="sp-grid">' + shadowBots.map(botCard).join("") + "</div>"); }
      if (!rows.length) html = ['<div class="w-empty">No produced cards in the last 14 days.</div>'];
      html.push('<div class="w-foot">Promotion needs Auditor\'s audit and Owner\'s yes; candidates here are signals only.</div>');
      el.innerHTML = html.join("");
    }
  });
})();
