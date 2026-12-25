





(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var FR = { fresh: ["var(--bc-fresh)", "#0E101F", "Fresh, under 30 days"], aging: ["var(--bc-aging)", "#0E101F", "Aging, 30 to 90 days"], stale: ["var(--bc-stale)", "#EFE6CF", "Stale or undated"] };
  var KIND = { note: "Note", source: "Source", inbox: "Inbox" };
  var S = { tab: "catalog", view: "ring", q: "", cls: "all", bcls: null, div: null, card: null, ans: {}, ix: { q: "", cls: "all", kind: "all", st: "all" } };
  var D = null, EL = null;

  function ageDays(d) { var m = /(\d{4}-\d{2}-\d{2})/.exec(d || ""); if (!m) { return null; } return Math.floor((Date.now() - Date.parse(m[1] + "T12:00:00")) / 86400000); }
  function fresh(d) { var a = ageDays(d); return a == null ? "stale" : a < 30 ? "fresh" : a < 90 ? "aging" : "stale"; }
  function prep(d) {
    var byDiv = {}, divs = {}, cls = {};
    arr(d.classes).forEach(function (c) { cls[c.id] = c; arr(c.divisions).forEach(function (v) { v.cls = c.id; divs[v.id] = v; byDiv[v.id] = []; }); });
    arr(d.items).forEach(function (it) {
      it.fr = fresh(it.date); it.card = (d.cards || {})[it.id] || null;
      var v = divs[it.division]; it.crumb = v ? v.cls + " " + cls[v.cls].name + " > " + v.id + " " + v.name : (it.division || "Unfiled");
      it.cls = v ? v.cls : ""; (byDiv[it.division] = byDiv[it.division] || []).push(it);
    });
    arr(d.classes).forEach(function (c) {
      var n = { fresh: 0, aging: 0, stale: 0 };
      arr(c.divisions).forEach(function (v) { var m = { fresh: 0, aging: 0, stale: 0 }; arr(byDiv[v.id]).forEach(function (it) { m[it.fr]++; n[it.fr]++; }); v.fr = topOf(m); v.total = arr(byDiv[v.id]).length; });
      c.fr = topOf(n); c.total = n.fresh + n.aging + n.stale;
    });
    d._byDiv = byDiv; d._divs = divs; d._cls = cls;
    d._built = arr(d.items).filter(function (i) { return i.card; }).length;
    return d;
  }
  function topOf(m) { return m.fresh >= m.aging && m.fresh >= m.stale && m.fresh > 0 ? "fresh" : m.aging >= m.stale && m.aging > 0 ? "aging" : "stale"; }
  function find(id) { return arr(D.items).filter(function (i) { return i.id === id; })[0]; }

  function face(it) {
    var c = it.card, sum = c && c.summary ? '<span class="s">' + esc(c.summary) + "</span>" : '<span class="s none">Card not built yet. ' + esc(KIND[it.kind] || it.kind) + (it.topic ? ", topic " + esc(it.topic) : "") + ".</span>";
    return '<button type="button" class="bc-face" data-act="open" data-id="' + esc(it.id) + '"><span class="t">' + esc((c && c.title) || it.title || it.id) + "</span>" + sum +
      '<span class="c"><span>' + esc(it.crumb) + "</span><span>" + esc(KIND[it.kind] || it.kind) + "</span></span></button>";
  }
  function btn(cls, act, val, on, label, extra) { return '<button type="button" class="' + cls + (on ? " on" : "") + '" data-act="' + act + '" data-v="' + esc(val) + '" aria-pressed="' + (on ? "true" : "false") + '"' + (extra || "") + ">" + label + "</button>"; }




  function matches(it, q) {
    if (S.cls !== "all" && it.cls !== S.cls) { return false; }
    if (S.ix.kind !== "all" && it.kind !== S.ix.kind) { return false; }
    if (S.ix.st !== "all" && it.status !== S.ix.st) { return false; }
    if (!q) { return true; }
    return ((it.card ? it.card.title + " " + it.card.summary : "") + " " + it.title + " " + it.topic + " " + it.crumb + " " + it.id + " " + it.source + " " + it.path).toLowerCase().indexOf(q) >= 0;
  }
  function classTiles() {
    return '<div class="bc-classes">' + arr(D.classes).map(function (c) {
      var n = { fresh: 0, aging: 0, stale: 0 }, built = 0, dv = arr(c.divisions);
      dv.forEach(function (v) { arr(D._byDiv[v.id]).forEach(function (it) { n[it.fr]++; if (it.card) { built++; } }); });
      var tot = c.total || 1, top = dv.slice().sort(function (x, y) { return y.total - x.total; }).slice(0, 3);
      return '<button type="button" class="bc-class" data-act="cls" data-v="' + esc(c.id) + '"><span class="id">' + esc(c.id) + '</span><span class="nm">' + esc(c.name) + "</span>" +
        '<span class="bar">' + ["fresh", "aging", "stale"].map(function (k) { return n[k] ? '<i style="width:' + (100 * n[k] / tot).toFixed(1) + "%;background:" + FR[k][0] + '"></i>' : ""; }).join("") + "</span>" +
        '<span class="st"><b>' + c.total + "</b> items · " + dv.length + " divisions · " + built + " with a card face shown</span>" +
        '<span class="dv">' + top.map(function (v) { return esc(v.id + " " + v.name) + " (" + v.total + ")"; }).join("<br>") + "</span></button>";
    }).join("") + "</div>";
  }
  function catalogResults() {
    var q = S.q.toLowerCase().trim();
    if (!q && S.cls === "all" && S.ix.kind === "all" && S.ix.st === "all") {
      return '<div class="bc-line">' + arr(D.classes).length + " classes, " + arr(D.items).length + " items. Pick a class to see its cards by division, or search.</div>" + classTiles();
    }
    var list = arr(D.items).filter(function (it) { return matches(it, q); });
    list.sort(function (x, y) { return String(x.division).localeCompare(String(y.division)) || String(x.title).localeCompare(String(y.title)); });
    var lim = S.limit || 120, shown = list.slice(0, lim), h = "", cur = null, grp = [];
    function flush() { if (grp.length) { h += '<div class="bc-grid">' + grp.map(face).join("") + "</div>"; grp = []; } }
    shown.forEach(function (it) {
      if (it.division !== cur) {
        flush(); cur = it.division; var v = D._divs[cur];
        h += '<h4 class="bc-divh">' + esc(v ? v.id + " " + v.name : (cur || "Unfiled")) + ' <small>' + arr(D._byDiv[cur]).filter(function (x) { return matches(x, q); }).length + "</small></h4>";
      }
      grp.push(it);
    });
    flush();
    var c = S.cls !== "all" && D._cls[S.cls];
    return '<div class="bc-crumb">' + btn("bc-link", "cls", "all", false, "All classes") + (c ? " › <b>" + esc(c.id + " " + c.name) + "</b>" : "") + "</div>" +
      '<div class="bc-line">' + list.length + " of " + arr(D.items).length + " items" + (q ? ' match "' + esc(S.q) + '"' : "") + (list.length > lim ? ", showing " + lim : "") + ". Grouped by division, in index order.</div>" +
      (list.length ? h + (list.length > lim ? '<button type="button" class="bc-btn" data-act="more" data-v="1">Show more</button>' : "") :
        '<div class="bc-panel"><b>Nothing in the Brain answers that yet.</b><span class="sub">Add it to gaps.md on the NAS; the gap becomes a research card.</span></div>');
  }
  function catalog() {
    var sts = {}; arr(D.items).forEach(function (i) { sts[i.status] = 1; });
    var sel = function (key, label, cur, opts) { return "<label>" + label + '<select data-ix="' + key + '">' + opts.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (cur === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>"; }).join("") + "</select></label>"; };
    return '<div class="bc-filters"><label style="flex:2 1 260px">Search the catalog<input id="bc-q" class="bc-search" type="search" data-in="q" value="' + esc(S.q) + '" placeholder="Title, topic, class, id, source or path"></label>' +
      sel("cls", "Class", S.cls, [["all", "All classes"]].concat(arr(D.classes).map(function (c) { return [c.id, c.id + " " + c.name]; }))) +
      sel("kind", "Kind", S.ix.kind, [["all", "Any kind"], ["note", "Note"], ["source", "Source"], ["inbox", "Inbox"]]) +
      sel("st", "Status", S.ix.st, [["all", "Any status"]].concat(Object.keys(sts).sort().map(function (x) { return [x, x || "(blank)"]; }))) + "</div>" +
      '<div class="bc-res">' + catalogResults() + "</div>";
  }



  function etTime(iso) {
    var d = new Date(iso); if (isNaN(d)) { return ""; }
    try { var day = d.toLocaleDateString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric" }), now = new Date().toLocaleDateString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric" });
      return (day === now ? "" : day + ", ") + d.toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" }); } catch (e) { return String(iso).slice(0, 16).replace("T", " "); }
  }
  function nf(n) { return (+n || 0).toLocaleString("en-US"); }
  function pct(a, b) { return b ? Math.round(100 * a / b) + "%" : "–"; }
  function recheck() {
    var by = { "Needs a source": [], "Status open or blank": [], "Undated": [], "Older than 60 days": [] };
    arr(D.items).forEach(function (i) {
      if (i.kind !== "note") { return; }
      var a = ageDays(i.date), hit = false;
      if (!i.source) { by["Needs a source"].push(i); hit = true; }
      if (/^(unknown|open|)$/i.test(i.status || "")) { by["Status open or blank"].push(i); hit = true; }
      if (a == null) { by["Undated"].push(i); hit = true; } else if (a > 60) { by["Older than 60 days"].push(i); hit = true; }
      if (hit) { (by._all = by._all || []).push(i); }
    });
    return by;
  }
  function tdRow(act, v, label, chip, why) {
    return '<div class="bc-td-r" role="button" tabindex="0" data-act="' + act + '" data-v="' + esc(v) + '">' + (chip || "") + '<span class="tx">' + esc(label) + '</span><span class="why">' + esc(why || "") + "</span></div>";
  }
  function tdGroup(title, count, rows, moreAct, total) {
    return '<div class="bc-td-g"><div class="bc-td-h"><span>' + esc(title) + '</span><b>' + esc(count) + "</b></div>" + rows.slice(0, 3).join("") +
      (total > 3 ? '<button type="button" class="bc-td-more" data-act="' + moreAct + '">View all ' + total + "</button>" : "") + "</div>";
  }
  function today() {
    var T = G.today, rc = recheck(), rcN = arr(rc._all).length;
    var gapsN = T && T.gaps && T.gaps.count != null ? T.gaps.count : (D.gaps ? D.gaps.length : null);
    if (!T || !T.ok) {
      return '<div class="ds-state"><span class="ds-state-ic">i</span><div><b>No daily read yet</b><span>' + esc((T && T.note) || "The Brain's daily summary is not available right now; it refreshes every five minutes.") + "</span></div></div>";
    }
    var jobs = arr(T.jobs), fails = jobs.filter(function (j) { return j.failed; }).length, P = T.pipeline || {}, held = (T.held && T.held.count) || 0, al = arr(T.alerts);
    var att = jobs.length + (held ? 1 : 0) + al.length;
    var kpi = function (act, label, val, note, cls) { return '<button type="button" class="ds-kpi bc-kpi' + (cls ? " " + cls : "") + '" data-act="' + act + '"><span class="k-l">' + esc(label) + '</span><span class="k-v">' + esc(val) + '</span><span class="k-n">' + esc(note) + "</span></button>"; };
    var h = '<div class="bc-td"><div class="ds-kpis bc-kpis">' +
      kpi("td-jobs", "Jobs failing, last 24 h", jobs.length, jobs.length ? nf(T.job_events) + " failed runs" : "Every job ran clean", fails ? "crit" : jobs.length ? "warn" : "") +
      kpi("td-pipe", "Card drafts, last 24 h", nf(P.drafts), P.runs ? pct(P.passed, P.points) + " of points passed" : "No pipeline run in 24 h", P.runs ? "" : "warn") +
      kpi("td-rc", "Notes to re-check", nf(rcN), "of " + nf(arr(D.items).filter(function (i) { return i.kind === "note"; }).length) + " notes", rcN ? "warn" : "") +
      kpi("td-gaps", "Open questions", gapsN == null ? "–" : nf(gapsN), gapsN == null ? "Question log not started" : "Questions the Brain could not answer", "") + "</div>";
    var jr = jobs.slice().sort(function (a, b) { return (b.failed ? 1 : 0) - (a.failed ? 1 : 0) || b.count - a.count; }).map(function (j) {
      return tdRow("td-job", j.job, j.name, '<span class="ds-chip ' + (j.failed ? "crit" : "warn") + '">' + (j.failed ? "Failing" : "Stopped") + "</span>",
        (j.count > 1 ? j.count + "× · " : "") + etTime(j.last_at));
    });
    if (held) { jr.push(tdRow("td-held", "", "Inbox folders held with no class home", '<span class="ds-chip warn">Held</span>', held + " folders")); }
    al.forEach(function (a, k) { jr.push(tdRow("td-alert", String(k), a.text, '<span class="ds-chip warn">Alert</span>', etTime(a.at))); });
    var att0 = jr.length ? tdGroup("Needs attention", att, jr, "td-jobs", jr.length) :
      '<div class="bc-td-g"><div class="bc-td-h"><span>Needs attention</span><b>0</b></div><span class="bc-td-q">Nothing failed or was held in the last 24 hours.</span></div>';
    var last = P.last, tr = arr(P.trend), mx = Math.max.apply(null, [1].concat(tr.map(function (r) { return r.drafts; })));
    var pipe = '<div class="bc-td-g"><div class="bc-td-h"><span>Card pipeline</span><b>' + nf(P.drafts) + "</b></div>" +
      (last ? '<div class="bc-td-s">Last run ' + esc(etTime(last.at)) + ": " + nf(last.drafts) + " drafts, " + nf(last.parked) + " parked; " + nf(last.passed) + " of " + nf(last.points) + " points passed (" + pct(last.passed, last.points) + ")" + (last.failed ? ", " + last.failed + " failed" : "") + ".</div>" : '<span class="bc-td-q">No pipeline run recorded yet.</span>') +
      (tr.length ? '<div class="bc-td-bars" role="img" aria-label="Card drafts per pipeline run, last ' + tr.length + ' runs">' + tr.map(function (r) {
        var hgt = Math.max(4, Math.round(56 * r.drafts / mx)), ok = r.points ? r.passed / r.points : 0;
        return '<button type="button" class="bc-td-bar" data-act="td-pipe" title="' + esc(etTime(r.at) + ": " + nf(r.drafts) + " drafts, " + pct(r.passed, r.points) + " of points passed") + '" style="height:' + hgt + 'px"><i style="height:' + Math.round(100 * ok) + '%"></i></button>';
      }).join("") + '</div><div class="bc-td-leg"><span><i class="a"></i>Drafts per run</span><span><i class="b"></i>Share of points that passed</span></div>' : "") + "</div>";
    var rk = ["Needs a source", "Status open or blank", "Undated", "Older than 60 days"].filter(function (k) { return rc[k].length; });
    var rcg = tdGroup("Re-check queue", nf(rcN), rk.map(function (k) { return tdRow("td-rck", k, k, "", nf(rc[k].length) + " notes"); }), "td-rc", rk.length);
    var paths = D.paths ? arr(D.paths) : [];
    var lp = paths.length ? tdGroup("Learning paths", paths.length, paths.map(function (p, k) { return tdRow("td-path", String(k), p.name, "", arr(p.steps).length + " cards"); }), "td-paths", paths.length) :   // View all past three
      '<div class="bc-td-g"><div class="bc-td-h"><span>Learning paths</span><b>0</b></div><span class="bc-td-q">None yet.</span></div>';
    return h + '<div class="bc-td-grid">' + att0 + pipe + rcg + lp + '</div><div class="bc-td-foot">From the Brain\'s daily read, last ' + esc(T.window_h || 24) + " hours" + (T.written_at ? ", updated " + esc(etTime(T.written_at)) : "") + ". Times are Eastern.</div></div>";
  }
  function todayDetail(a, v) {
    var T = G.today || {}, jobs = arr(T.jobs), P = T.pipeline || {};
    if (a === "td-job") {
      var j = jobs.filter(function (x) { return x.job === v; })[0]; if (!j) { return null; }
      return { kind: "Job", title: j.name, state: j.failed ? "red" : "amber", badges: [j.failed ? "Failing" : "Stopped", j.owner ? "Owner " + j.owner : ""],
        stats: [[j.count, "runs in 24 h"], [j.failed, "failed"], [j.parked, "stopped"]], facts: [["Latest", j.reason], ["Last run", etTime(j.last_at)]],
        table: { title: "Runs, newest first", head: ["When (ET)", "Result", "What happened"], rows: arr(j.events).map(function (e) { return [etTime(e.at), e.state === "FAILED" ? "Failed" : "Stopped", e.reason]; }) },
        note: "From the Brain's daily read (today.md), last 24 hours." };
    }
    if (a === "td-jobs") {
      return { kind: "Today", title: "Needs attention, last 24 hours", stats: [[jobs.length, "jobs"], [T.job_events || 0, "failed or stopped runs"], [(T.held && T.held.count) || 0, "folders held"]],
        table: { head: ["Job", "Result", "Times", "Last (ET)", "Latest reason"], rows: jobs.map(function (j) { return [j.name, j.failed ? "Failing" : "Stopped", j.count, etTime(j.last_at), j.reason]; }) },
        lists: [["Alerts", arr(T.alerts).map(function (x) { return etTime(x.at) + " · " + x.text; })], ["Inbox holds", arr(T.held && T.held.events).map(function (x) { return etTime(x.at) + " · " + x.folders + " folders held with no class home"; })]],
        note: "Each job's own log has the technical detail." };
    }
    if (a === "td-held") { return { kind: "Today", title: "Inbox folders held", lists: [["Holds", arr(T.held && T.held.events).map(function (x) { return etTime(x.at) + " · " + x.folders + " folders held with no class home"; })]], note: "The inbox gate holds a folder until a class is chosen for it." }; }
    if (a === "td-alert") { var x = arr(T.alerts)[+v]; return x ? { kind: "Alert", title: x.text, facts: [["When", etTime(x.at)]] } : null; }
    if (a === "td-pipe") {
      return { kind: "Card pipeline", title: "Card drafts, last 24 hours", stats: [[nf(P.drafts), "drafts"], [nf(P.parked), "parked"], [pct(P.passed, P.points), "of points passed"], [P.runs || 0, "runs"]],
        table: { title: "Recent runs", head: ["Run (ET)", "Version", "Drafts", "Parked", "Points passed", "Failed"], rows: arr(P.trend).slice().reverse().map(function (r) { return [etTime(r.at), r.version, nf(r.drafts), nf(r.parked), nf(r.passed) + " of " + nf(r.points), r.failed]; }) },
        note: "A parked draft waits for its span and support checks." };
    }
    if (a === "td-rc" || a === "td-rck") {
      var rc = recheck(), keys = a === "td-rck" ? [v] : ["Needs a source", "Status open or blank", "Undated", "Older than 60 days"];
      return { kind: "Re-check queue", title: a === "td-rck" ? v : "Notes to re-check", stats: keys.map(function (k) { return [nf(arr(rc[k]).length), k.toLowerCase()]; }),
        lists: keys.map(function (k) { return [k, arr(rc[k]).slice(0, 200).map(function (i) { return i.title + (i.division ? " (" + i.division + ")" : ""); })]; }),
        note: "Open a note from the Catalog tab to fix it. Lists show the first 200." };
    }
    if (a === "td-gaps") {
      var gl = T.gaps && T.gaps.lines ? T.gaps.lines : arr(D.gaps);
      return { kind: "Gaps", title: "Open questions", text: gl.length ? [] : [["Not started", "When the Brain cannot answer a question, it goes in gaps.md on the NAS and becomes a research card."]], lists: [["Questions", gl]] };
    }
    if (a === "td-paths") { return { kind: "Learning paths", title: "Learning paths", stats: [[arr(D.paths).length, "paths"]], table: { head: ["Path", "Cards"], rows: arr(D.paths).map(function (p) { return [p.name, arr(p.steps).length]; }) } }; }
    if (a === "td-path") { var p = arr(D.paths)[+v]; return p ? { kind: "Learning path", title: p.name, text: [["About", p.desc || ""]], lists: [["Steps", arr(p.steps).map(function (id, k) { var x = find(id); return (k + 1) + ". " + (x ? ((x.card && x.card.title) || x.title) : id); })]] } : null; }
    return null;
  }
  function ring() {   // 1.14.0 (Owner 12:51 ET "This should be multi collored"): class colors; freshness is the thin outer band
    var cl = arr(D.classes), sum = 0; cl.forEach(function (c) { sum += Math.max(c.total, 2); });
    var acc = 0, stops = [], fstops = [], labels = "", prevM = -99, flip = false;
    cl.forEach(function (c, i) {
      var a0 = acc / sum * 360; acc += Math.max(c.total, 2); var a1 = acc / sum * 360, col = NC[i % NC.length], dimmed = S.bcls && S.bcls !== c.id;
      var gap = "var(--panel-2) " + (a1 - 1.2).toFixed(2) + "deg " + a1.toFixed(2) + "deg";
      stops.push((dimmed ? col + "55" : col) + " " + a0.toFixed(2) + "deg " + (a1 - 1.2).toFixed(2) + "deg", gap);
      fstops.push(FR[c.fr][0] + " " + a0.toFixed(2) + "deg " + (a1 - 1.2).toFixed(2) + "deg", gap);
      var md = (a0 + a1) / 2; flip = md - prevM < 16 ? !flip : false; prevM = md;
      var m = md * Math.PI / 180, rr = flip ? 262 : 226, x = 270 + rr * Math.sin(m), y = 270 - rr * Math.cos(m);
      labels += btn("bc-chip bc-rl", "bcls", c.id, S.bcls === c.id, '<i class="bc-sw" style="background:' + col + '"></i>' + esc(c.id + " " + c.name), ' style="left:' + x.toFixed(0) + "px;top:" + y.toFixed(0) + "px;border-color:" + col + '"');
    });
    var sc = S.bcls && D._cls[S.bcls];
    return '<div class="bc-ringbox"><div class="bc-fring" aria-hidden="true" style="background:conic-gradient(' + fstops.join(",") + ')"></div><div class="bc-ring" aria-hidden="true" style="background:conic-gradient(' + stops.join(",") + ')"></div><div class="bc-hole"><span class="a">' +
      esc(sc ? "CLASS " + sc.id : "GENERATION " + (D.generation || "").slice(0, 8)) + '</span><span class="b">' + esc(sc ? sc.name : "The Brain") + '</span><span class="d">' +
      esc(sc ? sc.total + " items, " + arr(sc.divisions).length + " divisions" : arr(D.items).length + " items") + "</span></div>" + labels + "</div>" +
      '<div class="bc-line" style="text-align:center">Segment size = items in the section. Colour = the section, the same as on the Brain tree. Thin outer band = how fresh its items are. Click a label to open the section.</div>';
  }





  var NC = ["#eb7847", "#ebca47", "#baeb47", "#68eb47", "#47eb78", "#47ebca", "#47baeb", "#4768eb", "#7847eb", "#ca47eb"];
  var NUC = { pos: {}, run: null }, CTX = null;
  function nucModel() {
    if (D._nuc) { return D._nuc; }
    var nodes = [{ k: "core", t: "Brain", r: 20, c: "#EFE6CF", core: true }], edges = [], idx = { core: 0 }, topics = {}, df = {};
    arr(D.classes).forEach(function (c, i) {
      var col = NC[i % NC.length];
      idx["c" + c.id] = nodes.length;
      nodes.push({ k: "c" + c.id, t: c.id + " " + c.name, r: Math.min(14, 7 + Math.sqrt(c.total) * .35), c: col, cls: c.id, total: c.total, fr: c.fr, hub: true });
      edges.push([0, idx["c" + c.id], 1]);
      arr(c.divisions).forEach(function (v) {
        idx["d" + v.id] = nodes.length;
        nodes.push({ k: "d" + v.id, t: v.id + " " + v.name, r: Math.max(3, Math.min(9, 3 + Math.sqrt(v.total) * .45)), c: col, cls: c.id, div: v.id, total: v.total, fr: v.fr });
        edges.push([idx["c" + c.id], idx["d" + v.id], 2]);
        var ts = {}; arr(D._byDiv[v.id]).forEach(function (it) { String(it.topic || "").split(/[;,]/).forEach(function (w) { w = w.trim().toLowerCase(); if (w) { ts[w] = 1; } }); });
        topics[v.id] = ts; Object.keys(ts).forEach(function (w) { df[w] = (df[w] || 0) + 1; });
      });
    });
    var ids = Object.keys(topics), nd = ids.length || 1, cand = [];
    for (var i = 0; i < ids.length; i++) for (var j = i + 1; j < ids.length; j++) {
      var A = ids[i], B = ids[j], na = nodes[idx["d" + A]], nb = nodes[idx["d" + B]];
      if (!na || !nb || na.cls === nb.cls) { continue; }
      var sh = 0; for (var w in topics[A]) { if (topics[B][w] && df[w] < nd * .3) { sh++; } }
      if (sh >= 1) { cand.push([idx["d" + A], idx["d" + B], 3, sh]); }
    }
    cand.sort(function (x, y) { return y[3] - x[3]; });
    edges = edges.concat(cand.slice(0, 40));
    D._nuc = { nodes: nodes, edges: edges };
    return D._nuc;
  }





  var G = { actor: "" };
  function liveGraph() { return !!(G.bg && G.bg.ok && typeof window !== "undefined" && typeof document !== "undefined"); }
  function nucleus() {
    if (liveGraph()) {
      var act = G.act, eng = window.ConucoBrainGraph;
      return '<div class="w-brain-board bc-nucgraph">' + (eng ? eng.html(act) : '<div class="bb-gwrap bb-cyw"><div class="bb-cy"></div><div class="bb-legend"></div><div class="bb-tip"></div><span class="bb-banner"></span></div><div class="bb-actors"></div>') + "</div>";
    }
    return '<div class="bc-nucwrap"><canvas class="bc-nuccv" aria-label="Nucleus view of the Brain: classes and divisions as a live graph"></canvas><div class="bc-nuctip"></div></div>' +
      '<div class="bc-nucleg">' + arr(D.classes).map(function (c, i) { return '<button type="button" data-act="bcls" data-v="' + esc(c.id) + '"' + (S.bcls === c.id ? ' class="on"' : "") + '><i style="background:' + NC[i % NC.length] + '"></i>' + esc(c.id + " " + c.name) + "</button>"; }).join("") +
      '<span><i class="ring"></i>ring = freshness</span></div>' +
      '<div class="bc-line" style="text-align:center">Hubs are classes, dots are divisions (size = items), faint links join divisions that share topics. Phase 2 adds the live access log: each AI\'s reads and writes in its own color.</div>';
  }
  function loadOnce(tag, attr, url) {
    return new Promise(function (res, rej) {
      if (document.querySelector(tag + '[data-bc="' + url + '"]')) { return res(); }
      var e = document.createElement(tag); e.setAttribute("data-bc", url);
      if (tag === "link") { e.rel = "stylesheet"; e.href = url; document.head.appendChild(e); return res(); }
      e.src = url; e.onload = res; e.onerror = function () { rej(new Error(url + " not served")); }; document.head.appendChild(e);
    });
  }
  function startLive() {
    var host = EL.querySelector(".bc-nucgraph"); if (!host) { return; }
    var a = G.act; if (!a || a.state !== "ok") { G.state = "nodata"; } else { var ag = (Date.now() - new Date(a.written_at).getTime()) / 1000; G.feedAge = isNaN(ag) ? null : ag; G.state = G.feedAge == null || G.feedAge > 900 ? "stale" : "live"; }
    G.kn = G.knw;
    var need = window.ConucoBrainGraph ? Promise.resolve() : loadOnce("link", "href", "/widgets/brain-board/widget.css").then(function () { return loadOnce("script", "src", "/widgets/brain-board/widget.js"); });
    need.then(function () {
      var eng = window.ConucoBrainGraph; if (!eng) { throw new Error("graph engine missing"); }
      if (!host.querySelector(".bb-cy")) { host.innerHTML = eng.html(G.act); }
      var nt = host.querySelector(".bb-note"); if (nt) { nt.textContent = "Explorer view of the Brain: the core in the middle, one spoke per main section, then every division, note, source and cited board card, with the links between notes. Glowing nodes were touched in the last 24 hours in that AI's colour; signals run along the real links. Click an item to open its card. The Brain itself is the canopy of the tree on Home."; }
      eng.actorsBar(host, G);
      return eng.load().then(function (cytoscape) {
        if (!host.isConnected) { return; }
        eng.start(host, G, CTX || {}, cytoscape, { canopy: false, onOpen: function (id) { if (find(id)) { S.card = id; paint(); } } });
      });
    }).catch(function (e) { G.bg = null; paint(); if (typeof console !== "undefined") { console.warn("Nucleus live graph fell back:", e && e.message); } });
  }




  function treeView() {
    return '<div class="w-brain-board bc-treehost">' + (window.ConucoBrainTree ? window.ConucoBrainTree.html() : '<div class="bb-gwrap bb-treew" style="height:640px"></div>') + "</div>";
  }
  function startTree() {
    var host = EL.querySelector(".bc-treehost"); if (!host) { return; }
    var a = G.act; if (!a || a.state !== "ok") { G.state = "nodata"; } else { var ag = (Date.now() - new Date(a.written_at).getTime()) / 1000; G.state = isNaN(ag) || ag > 900 ? "stale" : "live"; }
    G.kn = G.knw;
    if (G.tree) { try { G.tree.destroy(); } catch (e) { /* gone */ } G.tree = null; }
    var need = window.ConucoBrainTree ? Promise.resolve() : loadOnce("link", "href", "/widgets/brain-board/widget.css").then(function () { return loadOnce("script", "src", "/widgets/brain-board/tree.js"); });
    need.then(function () {
      var TR = window.ConucoBrainTree; if (!TR) { throw new Error("tree engine missing"); }
      if (!host.isConnected) { return; }
      if (!host.querySelector(".bb-tree")) { host.innerHTML = TR.html(); }
      G.tree = TR.start(host, G, CTX || {}, { focus: S.bcls,
        onOpen: function (id) { if (find(id)) { S.card = id; paint(); } },
        onFocus: function (cid) { S.bcls = cid; S.div = null; var sd = EL.querySelector(".bc-side"); if (sd) { sd.innerHTML = side(); } } });
    }).catch(function (e) { S.view = "ring"; paint(); if (typeof console !== "undefined") { console.warn("Catalog tree fell back to the ring:", e && e.message); } });
  }
  function treeOk() { return !!(G.bg && G.bg.ok && typeof window !== "undefined" && typeof document !== "undefined" && document.head); }
  function startNucleus() {
    if (liveGraph()) { return startLive(); }
    var cv = EL && EL.querySelector && EL.querySelector(".bc-nuccv"); if (!cv || typeof cv.getContext !== "function") { return; }
    var tip = EL.querySelector(".bc-nuctip"), cx = cv.getContext("2d"), M = nucModel(), N = M.nodes, E = M.edges;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var mono = (getComputedStyle(EL).getPropertyValue("--mono") || "").trim() || "ui-monospace, monospace";
    if (NUC.raf && typeof cancelAnimationFrame === "function") { cancelAnimationFrame(NUC.raf); NUC.raf = 0; }   // end the previous loop now
    var W = 0, H = 0, dpr = 1, P = null, hover = -1, t = 0, me = {}; NUC.run = me;
    function size() {
      var nw = Math.round(cv.clientWidth || 0), nh = Math.round(cv.clientHeight || 0); if (!nw || !nh) { return false; }
      if (nw === W && nh === H) { return true; }
      W = nw; H = nh; dpr = window.devicePixelRatio || 1; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (!P) {
        var fresh = false;
        P = N.map(function (n, i) {
          var o = NUC.pos[n.k]; if (o) { return { x: o.x * W, y: o.y * H, vx: 0, vy: 0 }; }
          fresh = true; var a = i * 2.399; return { x: W / 2 + Math.cos(a) * W * .3 * Math.sqrt(i / N.length), y: H / 2 + Math.sin(a) * H * .3 * Math.sqrt(i / N.length), vx: 0, vy: 0 };
        });
        if (fresh) { for (var k = 0; k < 300; k++) { step(); } }
      }
      return true;
    }
    function step() {
      var L = Math.min(W, H);
      for (var i = 0; i < P.length; i++) for (var j = i + 1; j < P.length; j++) {
        var a = P[i], b = P[j], dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy || 1, d = Math.sqrt(d2), f = (N[i].hub || N[j].hub ? 1800 : 520) / d2;
        a.vx -= dx / d * f; a.vy -= dy / d * f; b.vx += dx / d * f; b.vy += dy / d * f;
      }
      E.forEach(function (e) {
        var a = P[e[0]], b = P[e[1]], dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 1;
        var rest = e[2] === 1 ? L * .26 : e[2] === 2 ? L * .09 : L * .3, k = e[2] === 3 ? .0008 : .008, f = (d - rest) * k;
        a.vx += dx / d * f; a.vy += dy / d * f; b.vx -= dx / d * f; b.vy -= dy / d * f;
      });
      P.forEach(function (p, i) {
        if (i === 0) { p.x = W / 2; p.y = H / 2; p.vx = p.vy = 0; return; }
        p.vx += (W / 2 - p.x) * .0008; p.vy += (H / 2 - p.y) * .0008; p.vx *= .85; p.vy *= .85;
        p.x = Math.max(16, Math.min(W - 16, p.x + p.vx)); p.y = Math.max(16, Math.min(H - 16, p.y + p.vy));
      });
    }
    function pill(x, y, w, h) { cx.beginPath(); if (cx.roundRect) { cx.roundRect(x, y, w, h, 7); } else { cx.rect(x, y, w, h); } }
    function dim(n) { return S.bcls && !n.core && n.cls !== S.bcls; }
    function draw() {
      cx.clearRect(0, 0, W, H);
      E.forEach(function (e, i) {
        var a = P[e[0]], b = P[e[1]], na = N[e[0]], nb = N[e[1]], on = hover === e[0] || hover === e[1];
        var faded = dim(na) && dim(nb);
        cx.strokeStyle = on ? nb.c : e[2] === 3 ? "rgba(169,139,255," + (faded ? .05 : .16) + ")" : "rgba(120,140,160," + (faded ? .07 : .24) + ")";
        cx.lineWidth = on ? 1.4 : 1; cx.setLineDash(e[2] === 3 ? [3, 4] : []);
        cx.beginPath(); cx.moveTo(a.x, a.y); cx.lineTo(b.x, b.y); cx.stroke();
        if (!reduce && !faded) { var q = (t * .5 + i * .137) % 1; cx.fillStyle = on ? nb.c : "rgba(255,255,255,.35)"; cx.fillRect(a.x + (b.x - a.x) * q - 1, a.y + (b.y - a.y) * q - 1, 2, 2); }
      });
      cx.setLineDash([]);
      P.forEach(function (p, i) {
        var n = N[i], r = n.r * (n.core && !reduce ? 1 + .08 * Math.sin(t * 2) : 1), sel = (n.div && n.div === S.div) || (n.hub && n.cls === S.bcls);
        cx.globalAlpha = dim(n) ? .25 : 1;
        cx.shadowColor = n.c; cx.shadowBlur = i === hover || sel ? 24 : n.hub || n.core ? 16 : 9; cx.fillStyle = n.c;
        cx.beginPath(); cx.arc(p.x, p.y, r, 0, 7); cx.fill(); cx.shadowBlur = 0;
        if (n.fr && !n.core) { cx.strokeStyle = FR[n.fr][0]; cx.lineWidth = n.hub ? 2.5 : 1.5; cx.beginPath(); cx.arc(p.x, p.y, r + 2.5, 0, 7); cx.stroke(); }
        if (sel) { cx.strokeStyle = "#EFE6CF"; cx.lineWidth = 1.5; cx.beginPath(); cx.arc(p.x, p.y, r + 6, 0, 7); cx.stroke(); }
        if (n.core) { cx.fillStyle = "#0E101F"; cx.font = "bold 11px " + mono; cx.fillText("Brain", p.x - 17, p.y + 4); }
        else if (n.hub || i === hover || sel || (S.bcls && n.cls === S.bcls && n.r >= 5)) {
          cx.font = "10px " + mono; var w = cx.measureText(n.t).width + 10;
          cx.fillStyle = "rgba(0,0,0,.7)"; cx.strokeStyle = n.c; cx.lineWidth = 1; pill(p.x - w / 2, p.y - r - 20, w, 15); cx.fill(); cx.stroke();
          cx.fillStyle = n.c; cx.fillText(n.t, p.x - w / 2 + 5, p.y - r - 9);
        }
        cx.globalAlpha = 1;
      });
    }
    function save() { if (P && W && H) { P.forEach(function (p, i) { NUC.pos[N[i].k] = { x: p.x / W, y: p.y / H }; }); } }
    function frame() {
      if (!cv.isConnected || NUC.run !== me) { save(); return; }
      if (size()) { step(); t += .02; draw(); }
      if (!reduce) { NUC.raf = requestAnimationFrame(frame); } else { save(); }
    }
    NUC.raf = requestAnimationFrame(frame);
    function at(ev) {
      if (!P) { return -1; } var rc = cv.getBoundingClientRect(), x = ev.clientX - rc.left, y = ev.clientY - rc.top, best = -1;
      P.forEach(function (p, i) { if (Math.hypot(p.x - x, p.y - y) < N[i].r + 7) { best = i; } }); return best;
    }
    cv.onmousemove = function (ev) {
      hover = at(ev); cv.style.cursor = hover > 0 ? "pointer" : "default";
      if (hover > 0) {
        var n = N[hover], rc = cv.getBoundingClientRect();
        tip.style.display = "block"; tip.innerHTML = '<b style="color:' + n.c + '">' + esc(n.t) + "</b><br>" + esc(n.total) + " items, " + esc(FR[n.fr] ? FR[n.fr][2].toLowerCase() : "") + (n.hub ? "<br>Click to open the class" : "<br>Click to open the division");
        tip.style.left = Math.min(W - 200, ev.clientX - rc.left + 14) + "px"; tip.style.top = (ev.clientY - rc.top + 10) + "px";
      } else { tip.style.display = "none"; }
      if (reduce) { draw(); }
    };
    cv.onmouseleave = function () { hover = -1; tip.style.display = "none"; if (reduce) { draw(); } };
    cv.onclick = function (ev) {
      var i = at(ev); if (i <= 0) { return; } var n = N[i]; save();
      if (n.hub) { S.bcls = S.bcls === n.cls ? null : n.cls; S.div = null; } else { S.div = n.div; S.bcls = n.cls; }
      paint();
    };
  }
  function SC(c) { var i = arr(D.classes).indexOf(c); return NC[(i < 0 ? 0 : i) % NC.length]; }
  function shelves() {
    return '<div class="bc-shelves">' + arr(D.classes).map(function (c) {
      return '<div class="bc-case' + (S.bcls === c.id ? " on" : "") + '"><button type="button" class="h" data-act="bcls" data-v="' + esc(c.id) + '"><small><i class="bc-sw" style="background:' + SC(c) + '"></i> ' + esc(c.id) + " · " + c.total + ' items</small>' + esc(c.name) + '</button><div class="bc-books">' +
        arr(c.divisions).map(function (v) { var f = [SC(c), "#0e101f"], dimv = v.fr === "fresh" ? 1 : v.fr === "aging" ? 0.62 : 0.34; return '<button type="button" class="bc-book bc-fr-' + esc(v.fr) + (S.div === v.id ? " on" : "") + '" data-act="div" data-v="' + esc(v.id) + '" title="' + esc(v.id + " " + v.name + ", " + v.total + " items") + '" aria-label="' + esc(v.id + " " + v.name + ", " + v.total + " items") + '" style="height:' + Math.round(40 + Math.min(150, Math.log(1 + v.total) * 32)) + "px;background:linear-gradient(180deg," + f[0] + "," + f[0] + "9c);opacity:" + dimv + ";color:" + f[1] + '">' + esc(v.name) + "</button>"; }).join("") +
        "</div></div>";
    }).join("") + '</div><div class="bc-line">Each bookcase is a main section, in its colour on the Brain tree. Each spine is a division: taller holds more, brighter is fresher (dim = stale or undated). Click a spine to open the division.</div>';
  }
  function side() {
    var c = S.bcls && D._cls[S.bcls];
    if (!c) { return '<h4>Pick a class</h4><span class="bc-line">Class, then division, then card: three clicks and you are reading.</span>'; }
    var h = '<span class="bc-line">CLASS ' + esc(c.id) + "</span><h4>" + esc(c.name) + "</h4>" + arr(c.divisions).map(function (v) {
      return '<button type="button" class="bc-div' + (S.div === v.id ? " on" : "") + '" data-act="div" data-v="' + esc(v.id) + '" aria-pressed="' + (S.div === v.id) + '"><i class="bc-sw" style="background:' + FR[v.fr][0] + '"></i><span class="k">' + esc(v.id) + '</span><span class="n">' + esc(v.name) + '</span><span class="k">' + v.total + "</span></button>";
    }).join("");
    if (S.div) {
      var its = arr(D._byDiv[S.div]), v = D._divs[S.div];
      h += '<span class="bc-line">' + its.length + " items in " + esc(v ? v.name : S.div) + (its.length > 40 ? ", showing 40" : "") + (v && v.scope ? ". " + esc(v.scope) : "") + "</span>" + its.slice(0, 40).map(face).join("");
    }
    return h;
  }
  function browse() {
    if (S.view !== "shelves") { S.view = "shelves"; }   // 1.4.1: the Tree, Ring and Nucleus views are retired; the Brain tree lives on the Brain board
    var v = S.view === "tree" ? treeView() : S.view === "nucleus" ? nucleus() : S.view === "shelves" ? shelves() : ring();
    return '<div class="bc-top"><div class="bc-views" role="group" aria-label="Choose a view">' + /* 1.4.1: one Brain tree per page, the one on the Brain board; Browse is Shelves only */ "" +
      '</div><div class="bc-legend">' + ["fresh", "aging", "stale"].map(function (k) { return '<span><i class="bc-sw" style="background:' + FR[k][0] + '"></i>' + FR[k][2] + "</span>"; }).join("") + "</div></div>" +
      '<div class="bc-cols"><div class="bc-main">' + v + '</div><aside class="bc-side" aria-label="Selected class and division">' + side() + "</aside></div>";
  }

  function cardPanel() {
    var it = find(S.card); if (!it) { return ""; }
    var c = it.card || {}, keys = arr(c.keys), note = arr(c.note), srcs = arr(c.sources), qs = arr(c.questions);
    var h = '<div class="bc-ov"><button type="button" class="x" data-act="close" aria-label="Close card"></button><article class="bc-card" role="dialog" aria-modal="true" aria-label="' + esc(c.title || it.title) + '">' +
      '<div style="display:flex;justify-content:space-between;gap:10px"><span class="crumb">' + esc(it.crumb) + '</span><button type="button" class="bc-btn" data-act="close">Close</button></div>' +
      "<h3>" + esc(c.title || it.title || it.id) + "</h3>" + (c.summary ? '<div style="font-size:15px;line-height:1.55">' + esc(c.summary) + "</div>" : '<div class="muted">This card is not built yet. The card pipeline writes the two-sentence summary (Beta), the one-page note (Alpha) and its checks. Until then, here is what the index knows.</div>');
    if (keys.length) { h += '<span class="lbl">Key points</span><ul>' + keys.map(function (k) { return "<li>" + esc(k) + "</li>"; }).join("") + "</ul>"; }
    if (note.length || srcs.length) {
      h += '<div class="note"><span class="lbl">The note: one-pager' + (c.status ? " · " + esc(c.status) : "") + "</span><ol>" + note.map(function (n) { n = arr(n); return "<li>" + esc(n[0]) + ' <span class="crumb">[' + esc(n[1]) + (n[2] ? ", " + esc(n[2]) : "") + "]</span></li>"; }).join("") + "</ol>" +
        (srcs.length ? '<span class="lbl">Sources</span>' + srcs.map(function (s, k) { s = Array.isArray(s) ? s : [s, ""]; return '<div style="font-size:13px">[' + (k + 1) + "] " + esc(s[0]) + (/^https:\/\//.test(s[1] || "") ? ' <button type="button" class="bc-link" data-act="url" data-v="' + esc(s[1]) + '">' + esc(s[1]) + "</button>" : "") + "</div>"; }).join("") : "") + "</div>";
    }
    h += '<span class="lbl">Check yourself</span>' + (qs.length ? qs.map(function (q, qi) {
      var key = it.id + ":" + qi, ch = S.ans[key], done = ch != null, right = ch === q.answer;
      return '<div class="bc-q"><b>' + esc(q.q) + "</b>" + arr(q.options).map(function (o, oi) { return '<button type="button" class="bc-opt' + (done && oi === q.answer ? " ok" : done && oi === ch ? " no" : "") + '" data-act="ans" data-v="' + esc(key) + "|" + oi + '">' + esc(o) + "</button>"; }).join("") +
        (done ? '<span class="bc-fb ' + (right ? "ok" : "no") + '">' + (right ? "Right. " : "Not quite. ") + esc(q.why || "") + "</span>" : "") + "</div>";
    }).join("") : '<span class="muted" style="font-size:13px">Practice questions are built from a checked note. ' + (it.card ? "None written for this card yet." : "This item has no card yet.") + "</span>");
    h += '<span class="lbl">Facets</span><div class="facets"><span>Id</span><span class="mono">' + esc(it.id) + "</span><span>Kind</span><span>" + esc(KIND[it.kind] || it.kind) + "</span><span>Topic</span><span>" + esc(it.topic || "-") + "</span><span>Source</span><span>" +
      (/^https:\/\//.test(it.source) ? '<button type="button" class="bc-link" data-act="url" data-v="' + esc(it.source) + '">' + esc(it.source) + "</button>" : esc(it.source || "none")) + "</span><span>Date</span><span>" + esc(it.date || "-") + "</span><span>Status</span><span>" + esc(it.status || "-") + "</span><span>Owner</span><span>" + esc(it.owner || "-") + '</span><span>Path</span><span class="mono">' + esc(it.path) + "</span></div>";
    return h + "</article></div>";
  }

  function paint() {
    if (!EL) { return; }
    var body = S.tab === "today" ? today() : S.tab === "browse" ? browse() : catalog();
    EL.innerHTML = '<div class="bc-top"><div class="bc-tabs" role="tablist">' + btn("bc-btn", "tab", "catalog", S.tab === "catalog", "Catalog") + btn("bc-btn", "tab", "today", S.tab === "today", "Today") + btn("bc-btn", "tab", "browse", S.tab === "browse", "Browse") +
      '</div><div class="bc-stats"><span><b>' + arr(D.items).length + "</b> items</span><span><b>" + arr(D.classes).length + "</b> classes</span><span><b>" + D._built + "</b> with a card face shown</span><span>index " + esc((D.generation || "").slice(0, 15)) + "</span></div></div>" +
      body + cardPanel();
    if (S.tab === "browse" && S.view === "nucleus") { startNucleus(); }
    if (S.tab === "browse" && S.view === "tree") { startTree(); } else if (G.tree) { try { G.tree.destroy(); } catch (e) { /* gone */ } G.tree = null; }
  }

  ConucoWidgets.register("brain-catalog", {
    render: function (el, data, ctx) {
      var d = data && data.brain_index; CTX = ctx;
      G.act = data && data.brain_activity; G.knw = data && data.knowledge; G.today = data && data.brain_today;
      if (data && data.brain_graph && data.brain_graph.ok) { if (!G.bg || G.bg.generation !== data.brain_graph.generation) { G.bg = data.brain_graph; G.cyPos = null; } }
      if (G.cy && G.cyGlow) { try { G.cyGlow(); } catch (e) { /* graph gone */ } }
      if (G.tree) { try { G.tree.update(); } catch (e) { /* tree gone */ } }
      if (!d || !d.ok) { el.innerHTML = '<div class="w-empty">Brain catalog not available yet' + (d && d.error ? ": " + esc(d.error) : "") + ".</div>"; return; }


      var pg0 = (ctx && ctx.page) || "brain", key = (d.generation || "") + ":" + arr(d.items).length + ":" + Object.keys(d.cards || {}).length + ":" + (G.bg ? G.bg.generation : "nograph") + ":" + (G.today ? G.today.now + ":" + G.today.job_events : "notoday");
      if (el === EL && key === S.key && S.page === pg0 && D) { return; }
      S.key = key;
      D = prep(d); EL = el;

      var pg = (ctx && ctx.page) || "brain";
      if (S.tab === "index") { S.tab = "catalog"; }
      if (S.page !== pg) {   // page switch: every filter and selection starts clean (review fix: no state bleed between pages)
        S.page = pg; S.tab = "browse"; S.view = "shelves"; S.card = null;   // 1.4.0: opens on Shelves; the Tree view is one click away   // 1.17.1: Home opens on the live Nucleus graph
        S.q = ""; S.cls = "all"; S.bcls = null; S.div = null; S.limit = 120; S.ix = { q: "", cls: "all", kind: "all", st: "all" };
      }
      el.onclick = function (ev) {
        var t = ev && ev.target && ev.target.closest ? ev.target.closest("[data-act]") : null; if (!t) { return; }
        var a = t.getAttribute("data-act"), v = t.getAttribute("data-v");
        if (a === "tab") { S.tab = v; } else if (a === "view") { S.view = v; } else if (a === "cls") { S.cls = v; S.limit = 120; }
        else if (a === "more") { S.limit = (S.limit || 120) + 120; }
        else if (a === "bcls") { S.bcls = S.bcls === v ? null : v; S.div = null; }
        else if (a === "div") { S.div = v; var dv = D._divs[v]; if (dv) { S.bcls = dv.cls; } }
        else if (a === "open") { S.card = t.getAttribute("data-id"); } else if (a === "close") { S.card = null; }
        else if (a === "ans") { var p = v.split("|"); S.ans[p[0]] = +p[1]; }
        else if (a === "url") { if (ctx && ctx.open) { ctx.open(v); } return; }
        else if (/^td-/.test(a)) { var sp = todayDetail(a, v); if (sp && ctx && typeof ctx.detail === "function") { ctx.detail(sp); } return; }
        paint();
        if (a === "open" || a === "ans") { var f = EL.querySelector && EL.querySelector(".bc-card"); if (f && f.focus) { f.setAttribute("tabindex", "-1"); if (a === "open") { f.focus(); } } }
      };
      el.oninput = function (ev) {
        var t = ev && ev.target; if (!t || !t.getAttribute) { return; }
        if (t.getAttribute("data-in") === "q") { S.q = t.value; S.limit = 120; var r = EL.querySelector(".bc-res"); if (r) { r.innerHTML = catalogResults(); } }
      };
      el.onchange = function (ev) {
        var t = ev && ev.target; if (!t || !t.getAttribute) { return; }
        var k = t.getAttribute("data-ix"); if (!k) { return; }
        if (k === "cls") { S.cls = t.value; } else { S.ix[k] = t.value; } S.limit = 120;
        var x = EL.querySelector(".bc-res"); if (x) { x.innerHTML = catalogResults(); }
      };
      el.onkeydown = function (ev) {
        if (ev && (ev.key === "Enter" || ev.key === " ") && ev.target && ev.target.getAttribute && ev.target.getAttribute("role") === "button" && ev.target.click) { ev.preventDefault(); ev.target.click(); return; }   // 1.5.0: Today rows open from the keyboard
        if (ev && ev.key === "Escape" && S.card) { S.card = null; paint(); } };
      var a = typeof document !== "undefined" ? document.activeElement : null;
      if (a && el.contains && el.contains(a) && (a.tagName === "INPUT" || a.tagName === "SELECT")) { return; }   // do not repaint under someone typing
      paint();
    }
  });
})();
