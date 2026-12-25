





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var LADDER = [
    { n: 0, label: "Not enforced yet", hint: "Captured, no fix shipped" },
    { n: 1, label: "1 Structure", hint: "A layout or process change" },
    { n: 2, label: "2 Automatic check", hint: "A check that runs on its own" },
    { n: 3, label: "3 Rule or skill", hint: "Written into the rules or a skill" },
    { n: 4, label: "4 Human check", hint: "Needs a person to sign off" }
  ];
  var UI = { filter: "fix", q: "", sig: "", open: "", canOpen: true, L: [], list: [] };

  function day(s) { var d = new Date(String(s || "").slice(0, 10) + "T12:00:00"); return isNaN(d) ? null : d; }
  function weekStart(d) { var x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); x.setHours(12, 0, 0, 0); return x; }
  function iso(d) { return d.toISOString().slice(0, 10); }
  function short(s) { var d = day(s); return d ? d.toLocaleDateString([], { month: "short", day: "numeric" }) : ""; }
  function ladderOf(l) { var n = parseInt(l.ladder, 10); return l.became_rule ? (n >= 1 && n <= 4 ? n : 3) : (n >= 1 && n <= 4 ? n : 0); }
  function isKeep(l) { return String(l.kind || "").toLowerCase() === "sustain" || /^s-/i.test(l.id || ""); }
  function occ(l) { return arr(l.occ).length ? arr(l.occ) : (l.last_used ? [l.last_used] : []); }
  function recent(l, days) { var cut = new Date(); cut.setDate(cut.getDate() - days); return occ(l).filter(function (s) { var d = day(s); return d && d >= cut; }).length; }

  function tiles(L) {
    var avoid = L.filter(function (l) { return !isKeep(l); });
    var enforced = L.filter(function (l) { return l.became_rule; }).length;
    var needFix = avoid.filter(function (l) { return !l.became_rule; }).length;
    var rep = avoid.filter(function (l) { return recent(l, 14) > 0; }).length;
    var pct = L.length ? Math.round(100 * enforced / L.length) : 0;
    var t = [
      ["Lessons learned", L.length, avoid.length + " to avoid, " + (L.length - avoid.length) + " to keep doing"],
      ["Built into Conuco", enforced, pct + "% enforced by a rule, skill, check or structure"],
      ["Still need a fix", needFix, "mistakes captured with no fix shipped yet"],
      ["Came back lately", rep, "mistakes seen again in the last 14 days"]
    ];
    return '<div class="lr-tiles">' + t.map(function (x, i) {
      return '<div class="lr-tile' + (i === 2 && x[1] ? " lr-warn" : "") + (i === 3 && x[1] ? " lr-hot" : "") + '"><div class="lr-tl">' + esc(x[0]) + '</div><div class="lr-tv">' + esc(x[1]) +
        (i === 1 ? '<span class="lr-of"> / ' + L.length + "</span>" : "") + '</div><div class="lr-td">' + esc(x[2]) + "</div>" +
        (i === 1 ? '<div class="lr-meter"><i style="width:' + pct + '%"></i></div>' : "") + "</div>";
    }).join("") + "</div>";
  }

  function ladder(L) {
    var counts = LADDER.map(function (s) { return L.filter(function (l) { return ladderOf(l) === s.n; }).length; });
    var max = Math.max.apply(null, counts.concat([1]));
    return '<div class="lr-card"><div class="lr-h">How strongly each lesson is enforced</div><div class="lr-sub">Stronger fixes sit lower. A mistake that comes back after its fix moves down a step.</div>' +
      '<div class="lr-ladder">' + LADDER.map(function (s, i) {
        var w = Math.round(100 * counts[i] / max);
        return '<div class="lr-rung" data-tip="' + esc(s.label + ": " + counts[i] + " lesson" + (counts[i] === 1 ? "" : "s") + ". " + s.hint) + '">' +
          '<span class="lr-rl">' + esc(s.label) + '</span><span class="lr-track"><i class="lr-s' + s.n + '" style="width:' + Math.max(w, counts[i] ? 2 : 0) + '%"></i></span><span class="lr-rv">' + counts[i] + "</span></div>";
      }).join("") + "</div></div>";
  }

  function timeline(L) {
    var now = weekStart(new Date()), weeks = [];
    for (var i = 11; i >= 0; i--) { var w = new Date(now); w.setDate(w.getDate() - 7 * i); weeks.push({ k: iso(w), d: w, n: 0, ids: {} }); }
    var byK = {}; weeks.forEach(function (w) { byK[w.k] = w; });
    L.forEach(function (l) {
      if (isKeep(l)) { return; }
      occ(l).forEach(function (s) { var d = day(s); if (!d) { return; } var w = byK[iso(weekStart(d))]; if (w) { w.n++; w.ids[l.id] = 1; } });
    });
    var first = 0; while (first < weeks.length - 6 && !weeks[first].n) { first++; }   // skip empty weeks before the first record, keep at least 6
    weeks = weeks.slice(first);
    var last = weeks.length - 1;
    var max = Math.max.apply(null, weeks.map(function (w) { return w.n; }).concat([1]));
    var total = weeks.reduce(function (s, w) { return s + w.n; }, 0);
    return '<div class="lr-card"><div class="lr-h">When mistakes happened</div><div class="lr-sub">Times a lesson to avoid was seen, by week, last ' + weeks.length + " weeks (" + total + " in all)</div>" +
      '<div class="lr-cols" style="grid-template-columns:repeat(' + weeks.length + ',minmax(0,1fr))">' + weeks.map(function (w, i) {
        var h = Math.round(100 * w.n / max), names = Object.keys(w.ids);
        return '<div class="lr-col" data-tip="' + esc("Week of " + short(w.k) + ": " + w.n + " time" + (w.n === 1 ? "" : "s") + (names.length ? " (" + names.slice(0, 8).join(", ") + (names.length > 8 ? ", ..." : "") + ")" : "")) + '">' +
          '<div class="lr-bar"><i style="height:' + (w.n ? Math.max(h, 4) : 0) + '%"></i></div><div class="lr-x">' + (weeks.length <= 8 || (last - i) % 2 === 0 ? esc(short(w.k)) : "") + "</div>" +
          (w.n && w.n === max ? '<div class="lr-peak">' + w.n + "</div>" : "") + "</div>";
      }).join("") + "</div></div>";
  }

  function watch(L, V) {
    var hot = L.filter(function (l) { return !isKeep(l) && recent(l, 14) > 0; })
      .sort(function (a, b) { return recent(b, 14) - recent(a, 14) || String(b.last_used).localeCompare(String(a.last_used)); });
    var extra = arr(V).filter(function (v) { return !hot.some(function (l) { return l.id === v.rule_id || l.rule_id === v.rule_id || l.title === v.title; }); });
    if (!hot.length && !extra.length) { return '<div class="lr-card lr-calm"><div class="lr-h">Watch list</div><div class="lr-sub">No lesson to avoid has come back in the last 14 days.</div></div>'; }
    return '<div class="lr-card"><div class="lr-h">Watch list: came back in the last 14 days</div><div class="lr-sub">A repeat after a fix shipped means the fix was too weak; it moves down the ladder.</div><div class="lr-watch">' +
      hot.slice(0, 8).map(function (l) {
        var n = recent(l, 14);
        return '<div class="lr-w" data-lesson="' + esc(l.id) + '" tabindex="0" role="button"><div class="lr-wt"><span class="lr-id">' + esc(l.id) + "</span>" + esc(l.title) + '</div><div class="lr-wm"><span class="lr-badge lr-bad">' + n + "x in 14 days</span>" +
          (l.became_rule ? '<span class="lr-badge">fix shipped: ' + esc(l.rule_id || "rule") + "</span>" : '<span class="lr-badge lr-warnb">no fix yet</span>') +
          (l.card ? '<span class="w-muted">' + esc(l.card) + "</span>" : "") + "</div></div>";
      }).join("") +
      extra.slice(0, 6).map(function (v) {
        return '<div class="lr-w"><div class="lr-wt">' + esc(v.title || v.rule_id) + '</div><div class="lr-wm"><span class="lr-badge lr-bad">' + esc((+v.week_count || 0) + (+v.prev_week_count || 0)) + "x in 2 weeks</span>" +
          '<span class="w-muted">' + arr(v.cards).map(esc).join(", ") + "</span></div></div>";
      }).join("") + "</div></div>";
  }

  var FILTERS = [["fix", "Need a fix"], ["hot", "Came back"], ["built", "Built in"], ["keep", "Keep doing"], ["sub", "Subscriber lessons"], ["all", "All"]];
  function matches(l) {
    var f = UI.filter;
    if (f === "fix" && (isKeep(l) || l.became_rule)) { return false; }
    if (f === "hot" && (isKeep(l) || !recent(l, 14))) { return false; }
    if (f === "built" && !l.became_rule) { return false; }
    if (f === "keep" && !isKeep(l)) { return false; }
    if (f === "sub" && l.tier !== "subscriber") { return false; }
    if (UI.q) { var h = [l.id, l.title, l.rule_id, l.card, l.source].join(" ").toLowerCase(); if (h.indexOf(UI.q) < 0) { return false; } }
    return true;
  }
  function pips(n) { var s = ""; for (var i = 1; i <= 4; i++) { s += '<i class="' + (i <= n ? "on" : "") + '"></i>'; } return '<span class="lr-pips" title="Ladder step ' + n + ' of 4">' + s + "</span>"; }
  function dots(l) {
    var o = occ(l), shown = o.slice(-12);
    return '<span class="lr-dots" title="' + esc(o.length + " time" + (o.length === 1 ? "" : "s") + (o.length ? ": " + o.map(short).join(", ") : "")) + '">' +
      shown.map(function (s) { var d = day(s), age = d ? (Date.now() - d) / 864e5 : 99; return '<i class="' + (age <= 14 ? "new" : "") + '"></i>'; }).join("") +
      (o.length > shown.length ? '<em>+' + (o.length - shown.length) + "</em>" : "") + "</span>";
  }
  function cardHtml(l) {

    if (l.locked) {
      return '<div class="lr-lc locked" title="Subscriber lesson: the full lesson opens with a subscription">' +
        '<div class="lr-lh"><span class="lr-kind s">SUBSCRIBERS</span><span class="lr-id">' + esc(l.id) + "</span></div>" +
        '<div class="lr-lt">' + esc(l.title) + '</div><div class="lr-lx"><span class="w-muted">Subscriber lesson</span></div></div>';
    }
    var keep = isKeep(l), n = ladderOf(l);
    return '<div class="lr-lc' + (keep ? " keep" : "") + (!keep && !l.became_rule ? " open" : "") + '" data-lesson="' + esc(l.id) + '" tabindex="0" role="button" aria-label="' + esc("Open lesson " + l.id) + '">' +
      '<div class="lr-lh"><span class="lr-kind ' + (keep ? "k" : "a") + '">' + (keep ? "KEEP" : "AVOID") + '</span><span class="lr-id">' + esc(l.id) + "</span>" + pips(n) + "</div>" +
      '<div class="lr-lt">' + esc(l.title) + "</div>" +
      '<div class="lr-lf">' + dots(l) + '<span class="w-muted">' + (l.last_used ? "last " + esc(short(l.last_used)) : "") + "</span></div>" +
      '<div class="lr-lx">' + (l.became_rule ? '<span class="lr-fix">' + esc(l.rule_id || "rule") + "</span>" : (keep ? "" : '<span class="lr-nofix">no fix yet</span>')) +
      (l.card ? '<span class="w-muted">' + esc(l.card) + "</span>" : "") + "</div></div>";
  }
  function grid(L) {
    var shown = L.filter(matches).sort(function (a, b) { return String(b.last_used || "").localeCompare(String(a.last_used || "")) || String(a.id).localeCompare(String(b.id)); });
    UI.list = shown.map(function (l) { return l.id; });
    var counts = {}; FILTERS.forEach(function (f) { var keep = UI.filter; UI.filter = f[0]; var q = UI.q; UI.q = ""; counts[f[0]] = L.filter(matches).length; UI.filter = keep; UI.q = q; });
    return '<div class="lr-card"><div class="lr-bh"><div class="lr-h">Every lesson</div><div class="lr-chips">' + FILTERS.map(function (f) {
      return '<button class="lr-chip' + (UI.filter === f[0] ? " on" : "") + '" data-f="' + f[0] + '">' + esc(f[1]) + " <b>" + counts[f[0]] + "</b></button>";
    }).join("") + '</div><input class="lr-q" placeholder="Search lessons, rules, cards" value="' + esc(UI.q) + '"></div>' +
      '<div class="lr-legend"><span><span class="lr-kind a">AVOID</span> a mistake</span><span><span class="lr-kind k">KEEP</span> something that worked</span><span>' + pips(3) + " enforcement step</span><span>" +
      '<span class="lr-dots"><i></i><i class="new"></i></span> each time it happened (bright = last 14 days)</span></div>' +
      (shown.length ? '<div class="lr-lgrid">' + shown.map(cardHtml).join("") + "</div>" : '<div class="w-muted lr-none">No lessons match.</div>') + "</div>";
  }


  var REF_RE = /\b(TKT-\d+|[cs]-\d+)\b/g;
  function refs(text) { return esc(text).replace(REF_RE, '<span class="lr-ref">$1</span>'); }
  function bodyHtml(b) {
    return String(b || "").split("\n").map(function (ln) {
      var m = /^(#{1,4})\s+(.*)$/.exec(ln);
      if (m) { return '<div class="lr-bh' + m[1].length + '">' + refs(m[2]) + "</div>"; }
      if (/^\s*[-*]\s+/.test(ln)) { return '<div class="lr-bl">' + refs(ln.replace(/^\s*[-*]\s+/, "")) + "</div>"; }
      return ln.trim() ? "<div>" + refs(ln) + "</div>" : '<div class="lr-gap"></div>';
    }).join("");
  }
  function fact(k, v) { return v ? '<div class="lr-fk">' + esc(k) + '</div><div class="lr-fv">' + v + "</div>" : ""; }
  function detail(el, id) {
    var l = UI.L.filter(function (x) { return x.id === id; })[0];
    var box = el.querySelector(".lr-modal");
    if (!l || !box) { return; }
    UI.open = id;
    var keep = isKeep(l), n = ladderOf(l), step = LADDER[n] || LADDER[0];
    var lines = arr(l.occ_refs).length ? arr(l.occ_refs) : occ(l);
    var i = UI.list.indexOf(id);
    box.innerHTML = '<div class="lr-mbox" role="dialog" aria-modal="true" aria-label="' + esc("Lesson " + l.id) + '">' +
      '<div class="lr-mh"><span class="lr-kind ' + (keep ? "k" : "a") + '">' + (keep ? "KEEP" : "AVOID") + '</span><span class="lr-id">' + esc(l.id) + "</span>" +
        (i >= 0 ? '<span class="w-muted lr-pos">' + (i + 1) + " of " + UI.list.length + "</span>" : "") +
        '<span class="lr-mnav"><button class="lr-mb" data-go="-1" title="Previous (left arrow)"' + (i > 0 ? "" : " disabled") + '>&#8249;</button>' +
        '<button class="lr-mb" data-go="1" title="Next (right arrow)"' + (i >= 0 && i < UI.list.length - 1 ? "" : " disabled") + '>&#8250;</button>' +
        '<button class="lr-mb lr-close" title="Close (Esc)">&#215;</button></span></div>' +
      '<div class="lr-mt">' + esc(l.title) + "</div>" +
      '<div class="lr-mstat">' +
        '<div><b>' + occ(l).length + "</b><span>time" + (occ(l).length === 1 ? "" : "s") + " seen</span></div>" +
        '<div><b>' + (recent(l, 14) || 0) + "</b><span>in the last 14 days</span></div>" +
        '<div><b>' + pips(n) + "</b><span>" + esc(step.label) + "</span></div>" +
        '<div><b>' + (l.last_used ? esc(short(l.last_used)) : "never") + "</b><span>last seen</span></div></div>" +
      '<div class="lr-mcols"><div class="lr-facts">' +
        fact("Status", l.became_rule ? "Built in" : (keep ? "Keep doing" : '<span class="lr-nofix">No fix shipped yet</span>')) +
        fact("Enforced by", arr(l.enforced_by).length ? arr(l.enforced_by).map(function (x) { return '<div class="lr-fix lr-fixw">' + refs(x) + "</div>"; }).join("") : "") +
        fact("Enforced on", l.enforced_at ? esc(l.enforced_at) : "") +
        fact("Enforcement card", l.enforcement_ref ? refs(l.enforcement_ref) : "") +
        fact("Stage", l.stage ? esc(l.stage) : "") +
        fact("Repeat of", l.recurrence_of ? refs(l.recurrence_of) : "") +
        fact("Source", refs(l.source_ref || l.source || "")) +
        fact("Kept by", l.keeper ? esc(l.keeper) : "") +
        fact("Shelf", l.shelf ? esc(l.shelf) : "") +
        fact("Updated", l.modified ? esc(l.modified) : "") +
        fact("Tags", arr(l.tags).length ? arr(l.tags).map(function (t) { return '<span class="lr-tag">' + esc(t) + "</span>"; }).join(" ") : "") +
      '</div><div class="lr-occ"><div class="lr-fk">Each time it happened</div>' +
        (lines.length ? '<ol class="lr-ol">' + lines.slice().reverse().map(function (o) {
          var d = day(o), age = d ? (Date.now() - d) / 864e5 : 99, rest = String(o).slice(10).trim();
          return '<li class="' + (age <= 14 ? "new" : "") + '"><span class="lr-od">' + esc(short(o) || String(o).slice(0, 10)) + "</span>" + (rest ? refs(rest) : "") + "</li>";
        }).join("") + "</ol>" : '<div class="w-muted">No dated occurrences recorded.</div>') + "</div></div>" +
      '<div class="lr-fk lr-notek">The lesson</div><div class="lr-note">' + (l.body ? bodyHtml(l.body) : '<span class="w-muted">This note has no text beyond its fields.</span>') + "</div>" +
      '<div class="lr-mfoot w-muted">Brain note ' + esc(l.shelf ? l.shelf + "/" : "") + esc(l.id) + ".md. Read only: keep, rework or retire it on its lesson card.</div></div>";
    box.style.display = "flex";
    Array.prototype.forEach.call(box.querySelectorAll("[data-go]"), function (b) {
      b.onclick = function () { var j = UI.list.indexOf(UI.open) + (+b.getAttribute("data-go")); if (UI.list[j]) { detail(el, UI.list[j]); } };
    });
    box.querySelector(".lr-close").onclick = function () { closeDetail(el); };
    box.querySelector(".lr-close").focus();
  }
  function closeDetail(el) { var box = el.querySelector(".lr-modal"); UI.open = ""; if (box) { box.style.display = "none"; box.innerHTML = ""; } }
  function wireDetail(el) {
    var box = el.querySelector(".lr-modal");
    if (!box || box.nodeType !== 1) { return; }
    el.onclick = function (ev) {
      if (!UI.canOpen) { return; }
      var hit = ev.target && ev.target.closest && ev.target.closest("[data-lesson]");
      if (hit && el.contains(hit) && !box.contains(hit)) { detail(el, hit.getAttribute("data-lesson")); return; }
      if (ev.target === box) { closeDetail(el); }   // click outside the panel
    };
    el.onkeydown = function (ev) {
      if (UI.open) {
        if (ev.key === "Escape") { closeDetail(el); }
        else if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { var j = UI.list.indexOf(UI.open) + (ev.key === "ArrowRight" ? 1 : -1); if (UI.list[j]) { detail(el, UI.list[j]); } }
        return;
      }
      var hit = ev.target && ev.target.closest && ev.target.closest("[data-lesson]");
      if (UI.canOpen && hit && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); detail(el, hit.getAttribute("data-lesson")); }
    };
  }

  function wireTips(el) {
    var tip = el.querySelector(".lr-tip");
    if (!tip || tip.nodeType !== 1) { return; }
    el.onmousemove = function (ev) {
      var t = ev.target && ev.target.closest && ev.target.closest("[data-tip]");
      if (!t || !el.contains(t)) { tip.style.display = "none"; return; }
      var r = el.getBoundingClientRect();
      tip.textContent = t.getAttribute("data-tip"); tip.style.display = "block";
      tip.style.left = Math.min(r.width - 260, ev.clientX - r.left + 12) + "px"; tip.style.top = (ev.clientY - r.top + 14) + "px";
    };
    el.onmouseleave = function () { tip.style.display = "none"; };
  }
  function wireGrid(el, L) {
    Array.prototype.forEach.call(el.querySelectorAll(".lr-chip"), function (b) {
      b.onclick = function () { UI.filter = b.getAttribute("data-f"); redrawGrid(el, L); };
    });
    var q = el.querySelector(".lr-q");
    if (q && q.nodeType === 1) {
      q.oninput = function () { UI.q = q.value.trim().toLowerCase(); var pos = q.selectionStart; redrawGrid(el, L); var nq = el.querySelector(".lr-q"); nq.focus(); nq.setSelectionRange(pos, pos); };
    }
  }
  function redrawGrid(el, L) {
    var box = el.querySelector(".lr-gridbox");
    box.innerHTML = grid(L); wireGrid(el, L);
  }

  ConucoWidgets.register("lessons-rules", {
    render: function (el, data, ctx) {
      var d = data.lessons;
      if (!d) { el.innerHTML = '<div class="w-empty">Growing Pains feed not available yet (no lesson notes in the Brain and no lessons.json export).</div>'; UI.sig = ""; return; }
      var L = arr(d.lessons), V = arr(d.violations);
      var sig = (d.week_of || "") + ":" + L.length + ":" + L.map(function (l) { return l.id + (l.last_used || "") + (l.became_rule ? 1 : 0) + occ(l).length; }).join("|").length;
      UI.canOpen = !(ctx && ctx.view === "external");   // lesson text stays out of the external demo view
      UI.L = L;
      if (el.nodeType === 1 && el.querySelector(".lr-gridbox") && sig === UI.sig) { return; }   // unchanged: keep filter, search, scroll and an open lesson
      UI.sig = sig;
      el.innerHTML = '<div class="lr-wrap">' + tiles(L) + '<div class="lr-two">' + ladder(L) + timeline(L) + "</div>" + watch(L, V) +
        '<div class="lr-gridbox">' + grid(L) + "</div>" +
        '<div class="lr-foot">Source: ' + esc(d.source || "lessons export") + (d.week_of ? " · week of " + esc(short(d.week_of)) : "") +
        '. ' + (UI.canOpen ? "Click any lesson for its details. " : "") + 'Keep, rework and retire are decided on the lesson card; this page does not write.</div><div class="lr-tip"></div><div class="lr-modal"></div></div>';
      if (el.nodeType === 1) {
        el.classList.toggle("lr-clickable", UI.canOpen);
        wireTips(el); wireGrid(el, L); wireDetail(el);
        if (UI.open && UI.canOpen) { detail(el, UI.open); }
      }
    }
  });
})();
