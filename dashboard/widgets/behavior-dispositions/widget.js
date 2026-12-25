








(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '" tabindex="0"'; };   // opens the shared details panel
  var LABELS = [
    { k: "Important", c: "red", why: "a real error or violation: keep and act on it" },
    { k: "Save for Later", c: "amber", why: "not enough evidence yet: revisit" },
    { k: "False Positive", c: "blue", why: "the detector or its data was wrong, or the behavior was expected or approved" },
    { k: "Reviewed", c: "green", why: "looked at, no action" }
  ];
  var colour = function (k) { for (var i = 0; i < LABELS.length; i++) { if (LABELS[i].k === k) return LABELS[i].c; } return "grey"; };
  var SET = "On the home server: dispositions.py set --log /mnt/DataDrive/behavior/dispositions.jsonl --kind finding --target ID --label LABEL --by NAME --reason TEXT (append-only; the last entry per target wins).";
  var CHIPS = 6;   // detector chips shown; the rest open from one chip (summary first)
  var n = function (v) { return typeof v === "number" && isFinite(v) ? v : 0; };
  var arr = function (v) { return Array.isArray(v) ? v : []; };

  ConucoWidgets.register("behavior-dispositions", {
    render: function (el, data, ctx) {
      var d = data && data.dispositions;
      var fmt = ctx && ctx.fmt ? ctx.fmt : function (t) { return String(t || ""); };
      var dot = function (c) { return ctx && ctx.state ? ctx.state(c) : ""; };
      if (!d || typeof d !== "object" || !d.labels) {
        el.innerHTML = '<div class="ds-empty">Dispositions are not available on this view right now. They show on this machine and to a signed-in phone once a behavior backtest exists (DataDrive behavior/backtests/LAST.json).</div>';
        return;
      }
      var total = n(d.total), wait = d.waiting || {}, bt = d.backtest || {};
      var rowsOf = function (list) { return arr(list).map(function (i) { return [fmt(i.at), i.member, i.code, i.label, i.reason]; }); };
      function itemSpec(i) {
        return { kind: i.kind === "use_case" ? "Use case" : "Finding", id: i.id, title: i.text || i.code || i.id, state: colour(i.label),
          badges: [i.label, i.member, i.code, i.severity].filter(Boolean),
          facts: [["Label", i.label], ["Set by", i.by], ["When", fmt(i.at)], ["Reason", i.reason], ["Old Behavior Log value", i.from]],
          note: "Read only here. To change it: " + SET };
      }
      function labelSpec(l) {
        var g = d.labels[l.k] || {}, list = arr(g.newest), last = list[0];
        return { kind: "Disposition", title: l.k, state: l.c, badges: ["one of four labels", "append-only log", "newest entry wins"],
          stats: [[n(g.count), "with this label"], [n(g.findings), "findings"], [n(g.use_cases), "use cases"], [total, "findings in the backtest"]],
          facts: last ? [["Last set by", last.by], ["When", fmt(last.at)], ["Reason", last.reason], ["Target", last.id + " (" + (last.member || "?") + ", " + (last.code || "?") + ")"]]
                      : [["Last set by", "nobody yet"], ["Meaning", l.why]],
          table: list.length ? { title: "Newest first, up to five", head: ["When", "Member", "Detector", "Label", "Reason"], rows: rowsOf(list) } : null,
          note: (n(g.count) > list.length ? "and " + (n(g.count) - list.length) + " more in DataDrive. " : "") + "To set a label: " + SET };
      }
      var waitSpec = { kind: "Waiting", title: "Findings with no label yet", state: "amber",
        stats: [[n(wait.count), "no label"], [n(wait.open), "Open in the Behavior Log"], [n(wait.no_value), "no Behavior Log value"], [total, "findings in the backtest"]],
        facts: [["What it means", "A finding carries no label until someone sets one of the four, with a one-line reason."], ["Where a label is set", SET]] };
      var tiles = '<div class="sm-tiles">' + LABELS.map(function (l) {
        var g = d.labels[l.k] || {}, c = n(g.count), last = arr(g.newest)[0];
        return '<div class="sm-t ' + (c ? l.c : "zero") + '"' + dt(labelSpec(l)) + '><span class="n">' + esc(c) + '</span><span class="l">' + esc(l.k) + "</span>" +
          '<span class="ds-last">' + (last ? "last " + esc(fmt(last.at)) : "none set yet") + "</span></div>";
      }).join("") + '<div class="sm-t ' + (n(wait.count) ? "amber" : "zero") + '"' + dt(waitSpec) + '><span class="n">' + esc(n(wait.count)) +
        '</span><span class="l">waiting for a label</span><span class="ds-last">of ' + esc(total) + " findings</span></div></div>";
      var att = d.attention || {}, attList = arr(att.newest), max = ctx && ctx.compact ? 3 : 5;
      var needs = '<div class="sm-h">Needs a look <b>' + esc(n(att.count)) + "</b></div>" + (attList.length ? attList.slice(0, max).map(function (i) {
        var who = i.member && String(i.text || "").indexOf(i.member) !== 0 ? i.member + ": " : "";
        return '<div class="sm-r"' + dt(itemSpec(i)) + ">" + dot(colour(i.label)) + '<span class="id">' + esc(i.label) + '</span><span class="tx">' + esc(who + (i.text || i.code || i.id)) +
          '</span><span class="why">' + esc(fmt(i.at)) + "</span></div>";
      }).join("") + (n(att.count) > Math.min(max, attList.length) ? '<div class="ds-more">and ' + esc(n(att.count) - Math.min(max, attList.length)) + " more" + (ctx && ctx.compact ? ' on <a href="#farm">Lab</a>' : " in DataDrive") + "</div>" : "")
        : '<div class="sm-ok">' + dot("green") + "Nothing marked Important or Save for Later.</div>");
      if (ctx && ctx.compact) { el.innerHTML = tiles + needs; return; }
      var h = [tiles, needs];
      var dets = arr(d.detectors);
      if (dets.length) {
        var detN = Math.max(n(d.detector_count), dets.length);
        var allSpec = { kind: "Detectors", title: "Labels by detector", stats: [[detN, "detectors with a label"]],
          table: { title: detN > dets.length ? "The " + dets.length + " detectors with the most labels" : "Every detector", head: ["Detector", "Labelled"].concat(LABELS.map(function (l) { return l.k; })),
            rows: dets.map(function (x) { return [x.code, n(x.count)].concat(LABELS.map(function (l) { return n((x.labels || {})[l.k]); })); }) } };
        h.push('<div class="sm-h">By detector <b>' + esc(detN) + '</b></div><div class="sm-chips">' + dets.slice(0, CHIPS).map(function (x) {
          var spec = { kind: "Detector", title: x.code, stats: LABELS.map(function (l) { return [n((x.labels || {})[l.k]), l.k]; }),
            table: { title: "Newest first, up to five", head: ["When", "Member", "Detector", "Label", "Reason"], rows: rowsOf(x.newest) },
            note: n(x.count) > arr(x.newest).length ? "and " + (n(x.count) - arr(x.newest).length) + " more in DataDrive" : "" };
          return '<span class="sm-chip"' + dt(spec) + "><b>" + esc(n(x.count)) + "</b> " + esc(x.code) + "</span>";
        }).join("") + (detN > CHIPS ? '<span class="sm-chip"' + dt(allSpec) + ">and " + esc(detN - Math.min(CHIPS, dets.length)) + " more</span>" : "") + "</div>");
      }
      var chips = [], tu = d.tuning, mp = d.map || {}, log = d.log || {};
      if (tu) {
        chips.push('<span class="sm-chip"' + dt({ kind: "Weekly tuning proposals", title: "Tuning proposals, " + tu.week, state: tu.proposals ? "amber" : "green",
          badges: ["text only", "never changes a weight", "Owner decides each proposal"], stats: [[n(tu.proposals), "proposals"]],
          facts: [["File", "DataDrive behavior/tuning/" + tu.file], ["Rule", "Written once a week by dispositions.py weekly from the labels set in the last seven days. A detector or use case with 3 or more of them gets a proposal when at least half are False Positive, or else at least half are Important. CLEAN, SELF-STOPPED and NOT DUE never get one."]],
          lists: [["Proposals", arr(tu.items)]], text: [["The file", tu.text]] }) + ">" + dot(tu.proposals ? "amber" : "green") + "Weekly tuning: <b>" + esc(n(tu.proposals)) + "</b> proposals, " + esc(tu.week) + "</span>");
      } else {
        chips.push('<span class="sm-chip ds-off">No weekly tuning file yet</span>');
      }
      if (mp.ok) {
        chips.push('<span class="sm-chip"' + dt({ kind: "Mapping", title: "Behavior Log values to the four labels", badges: ["disposition-map.json v" + mp.version, "changes no score, weight or threshold"],
          table: { title: "All values", head: ["Behavior Log value", "Label", "Findings", "Why"], rows: arr(mp.values).map(function (v) { return [v.value, v.label || "(no label, stays open)", n(v.findings), v.why]; }) } }) +
          ">Old values: <b>" + esc(arr(mp.values).length) + "</b> mapped to <b>4</b></span>");
      } else {
        chips.push('<span class="sm-chip ds-off"' + dt({ kind: "Mapping", title: "Behavior Log map not read", state: "amber", facts: [["Why", mp.note || "not found"], ["Effect", "Only labels from the disposition log count; imported Behavior Log values are left out."]] }) + ">" + dot("amber") + "Map not read</span>");
      }
      chips.push('<span class="sm-chip"' + dt({ kind: "Disposition log", title: "DataDrive behavior/dispositions.jsonl", state: log.exists ? (n(log.refused) ? "amber" : "green") : "grey",
        stats: [[n(log.lines), "lines"], [n(log.targets), "targets labelled"], [n(log.refused), "lines not read"], [n(log.unknown), "targets not in the backtest"]],
        facts: [["State", log.exists ? "present" : "not written yet: every label so far comes from the Behavior Log map"], ["Write", SET]] }) +
        ">" + dot(log.exists ? (n(log.refused) ? "amber" : "green") : "grey") + "Log: <b>" + esc(n(log.targets)) + "</b> set here</span>");
      h.push('<div class="sm-h">Tuning, mapping and log</div><div class="sm-chips">' + chips.join("") + "</div>");
      h.push('<div class="w-foot">Every label logs who set it, when and a one-line reason; the newest entry wins. Dispositions never change a weight, threshold or catalog. Backtest ' +
        esc(fmt(bt.ran_at)) + (bt.window ? ", window " + esc(bt.window) : "") + ".</div>");
      el.innerHTML = h.join("");
    }
  });
})();
