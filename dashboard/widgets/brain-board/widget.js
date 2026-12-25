






(function () {
  "use strict";
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var FIXED = { Claude: "#E8833A", ChatGPT: "#E9EDF2", Gemini: "#6EA8FF", Perplexity: "#2FBFA7", Cursor: "#B48CFF",
    script: "#9AA3B5", Owner: "#F7D774", Alpha: "#7CC46B", Beta: "#4FBF6A", unknown: "#6B7280" };
  var GROK = ["#FF6B6B", "#FFB347", "#4FD16B", "#5CD6FF", "#C6F26B", "#FF8C42", "#B39DFF", "#3DDC97", "#FFD166", "#7FE08A"];   // 1.19.1: no pink, Owner 14:40 ET "Change the pink hue to green"
  var CLS = ["#f0b44c", "#5fe0b8", "#5aa7ff", "#a98bff", "#ff7a5c", "#e86fb0", "#9ad04f", "#4fd1e8", "#f7d774", "#c0a2ff"];
  var MAX_AGE = 900, WIN = 86400;
  function hash(s) { var h = 0; s = String(s); for (var i = 0; i < s.length; i++) { h = (h * 31 + s.charCodeAt(i)) | 0; } return Math.abs(h); }
  function colour(actor, family) {
    if (FIXED[actor]) { return FIXED[actor]; }
    if (family === "Grok") { return GROK[hash(actor) % GROK.length]; }
    return FIXED.unknown;   // any actor outside the palette draws in the unknown grey (QC fix 3)
  }
  function age(ts) { if (!ts) { return null; } var t = new Date(ts).getTime(); return isNaN(t) ? null : (Date.now() - t) / 1000; }   // 1.0.2: no time means no age (was 1970)
  function fileAge(ts) { var a = age(ts); return a != null && a < -300 ? null : a; }   // 1.43.10: a write time over 5 minutes ahead is unknown, never fresh
  function ageText(s) { if (s == null) { return "no time"; } if (s < 3600) { return Math.round(s / 60) + " m"; } if (s < 172800) { return Math.round(s / 360) / 10 + " h"; } return Math.round(s / 86400) + " d"; }
  var ST = {};   // per mount: {sig, actor, raf, ...}

  function num(v) {   // 1.10.2: 166,139 not 166139; a numeric string is grouped too, anything else (NaN, text) is shown as it came
    var n = typeof v === "number" ? v : (typeof v === "string" && /^\s*-?\d+(\.\d+)?\s*$/.test(v) ? Number(v) : NaN);
    return isFinite(n) ? n.toLocaleString("en-US") : String(v);
  }


  function ring(layers, ctx) {
    var n = layers.length || 1, R = 120, r0 = 70, cx = 170, cy = 170, out = [], labels = [];   // 1.10.1: labels are drawn last, so no segment covers them
    layers.forEach(function (L, i) {
      var a0 = -Math.PI / 2 + i * 2 * Math.PI / n + .03, a1 = a0 + 2 * Math.PI / n - .06;
      var a = age(L.at), st = L.state !== "ok" || a == null ? "nodata" : a < 86400 ? "green" : a < 7 * 86400 ? "amber" : "red";
      var col = st === "green" ? "var(--green)" : st === "amber" ? "var(--amber)" : st === "red" ? "var(--red)" : "var(--line)";
      function p(rr, aa) { return (cx + rr * Math.cos(aa)).toFixed(1) + " " + (cy + rr * Math.sin(aa)).toFixed(1); }
      var large = a1 - a0 > Math.PI ? 1 : 0;
      var d = "M" + p(R, a0) + " A" + R + " " + R + " 0 " + large + " 1 " + p(R, a1) + " L" + p(r0, a1) + " A" + r0 + " " + r0 + " 0 " + large + " 0 " + p(r0, a0) + " Z";
      var mid = (a0 + a1) / 2, cm = Math.cos(mid), side = Math.abs(cm) > 0.45;   // 1.10.2: side labels sit outside the ring, anchored away from it (Gemini grade 12-09)
      var lx = cx + (R + (side ? 14 : 26)) * cm, ly = cy + (R + 26) * Math.sin(mid), anc = !side ? "middle" : cm < 0 ? "end" : "start";
      var spec = { kind: "Brain layer", id: L.id, title: L.name, state: st === "nodata" ? "" : st,
        stats: [[L.size == null ? "No data" : L.size, L.unit || ""], [ageText(a), "since last touched"]],
        facts: [["Last touched", L.at], ["State", st === "nodata" ? "No data" : st]], text: [["Note", L.note]],
        note: "Ring colour: touched in the last day green, in the last week amber, older red, no reading grey. The thin outer arc is how much of the 7-day freshness window is left." };

      var fresh = st === "nodata" ? 0 : Math.max(0.04, 1 - a / (7 * 86400)), fa1 = a0 + (a1 - a0) * fresh, RO = R + 7;
      if (fresh > 0) { out.push('<path class="fr" d="M' + p(RO, a0) + " A" + RO + " " + RO + " 0 " + (fa1 - a0 > Math.PI ? 1 : 0) + " 1 " + p(RO, fa1) + '" stroke="' + col + '" fill="none" stroke-width="3" stroke-linecap="round"/>'); }
      out.push('<path class="seg seg-' + st + '" d="' + d + '" fill="' + col + '" style="color:' + col + '" fill-opacity="' + (st === "nodata" ? ".25" : ".62") + '" stroke="var(--panel)" stroke-width="2"' + (st === "nodata" ? ' stroke-dasharray="4 3"' : "") + ' data-dt="' + esc(JSON.stringify(spec)) + '"><title>' + esc(L.name) + "</title></path>");
      labels.push('<text x="' + lx.toFixed(1) + '" y="' + ly.toFixed(1) + '" text-anchor="' + anc + '">' + esc(L.name) + '</text><text class="sub" x="' + lx.toFixed(1) + '" y="' + (ly + 13).toFixed(1) + '" text-anchor="' + anc + '">' +
        esc(L.size == null ? "No data" : num(L.size) + " " + (L.unit || "")) + " · " + esc(ageText(a)) + "</text>");
    });
    out.unshift('<circle cx="170" cy="170" r="66" class="core"/>');
    out.push('<text x="170" y="166" text-anchor="middle" style="font-weight:700;font-size:14px">Brain</text><text class="sub" x="170" y="183" text-anchor="middle">layers</text>');
    return '<svg class="bb-ring" viewBox="-110 -10 560 360" role="img" aria-label="Brain layer ring">' + out.join("") + labels.join("") + "</svg>";
  }


  function panel(q, num, sub, spec, extra) {
    return '<div class="bb-p" data-dt="' + esc(JSON.stringify(spec)) + '"><div class="bb-q">' + esc(q) + '</div><div class="bb-n">' + num + '</div><div class="bb-s">' + sub + "</div>" + (extra || "") + "</div>";
  }
  function panels(b) {
    var h = [];
    var g = b.guardrail || {};
    if (g.checked == null) { h.push(panel("Guardrail checks, 24 h", "&ndash;", '<span class="bb-nd">No data</span>', { kind: "Guardrail", title: "Guardrail checks", note: g.note || "No data" })); }
    else {
      h.push(panel("Guardrail checks, 24 h", esc(g.checked), esc(g.allowed) + " allowed, " + esc(g.blocked) + " blocked, " + esc(g.failed) + " failed",
        { kind: "Guardrail", title: "Runner checks, last 24 hours", stats: [[g.checked, "checked"], [g.allowed, "allowed"], [g.blocked, "blocked"], [g.failed, "failed"]],
          facts: [["Last block", g.last_block ? g.last_block.at + " " + g.last_block.action : "none"], ["Reason", g.last_block && g.last_block.reason], ["Source", g.source]] },
        (g.blocked ? '<span class="bb-stamp">BLOCKED</span>' : "") +
        '<div class="bb-s bb-last">Last block: ' + (g.last_block ? esc(String(g.last_block.at || "").replace("T", " ").slice(0, 16) + " " + (g.last_block.action || "")) + (g.last_block.reason ? " \u2014 " + esc(String(g.last_block.reason).slice(0, 90)) : "") : "none in 24 h") + "</div>"));
    }
    var l = b.lessons || {};
    if (l.added == null) { h.push(panel("Lessons, 7 days", "&ndash;", '<span class="bb-nd">No data</span>', { kind: "Lessons", title: "Lessons", note: l.note || "No data" })); }
    else {
      h.push(panel("Lessons, 7 days", esc(l.added) + " / " + esc(l.merged == null ? "?" : l.merged) + " / " + esc(l.deleted), "added / merged / deleted (deleted held at 0)",
        { kind: "Lessons", title: "Lesson notes, last 7 days", stats: [[l.added, "added"], [l.merged, "merged"], [l.deleted, "deleted"]],
          facts: [["Last change", l.at], ["Source", l.source]], note: l.deleted ? "A lesson was deleted: the log is append-only, check the history." : "Append-only: deleted should stay 0." },
        l.deleted ? '<span class="bb-stamp">DELETED</span>' : ""));
    }
    var c = b.critic || {}, rows = arr(c.rows), W = 0, M = 0;
    rows.forEach(function (r) { W += r.wins; M += r.mistakes; });
    h.push(panel("Wins and mistakes, 7 days", esc(W) + " / " + esc(M), rows.length ? "wins / mistakes across " + rows.length + " bots" : '<span class="bb-nd">No verified cards</span>',
      { kind: "Critic tally", title: "Wins and mistakes per bot, 7 days", table: { head: ["Bot", "Wins", "Mistakes", "Cards"], rows: rows.map(function (r) { return [r.bot, r.wins, r.mistakes, r.cards.join(" ")]; }) },
        facts: [["Source", c.source], ["Board export", c.at]] },
      rows.length ? '<div class="bb-s bb-last">' + rows.slice().sort(function (x, y) { return (y.wins + y.mistakes) - (x.wins + x.mistakes); }).slice(0, 3).map(function (r) { return esc(r.bot) + " " + esc(r.wins) + "/" + esc(r.mistakes); }).join(" \u00b7 ") + (rows.length > 3 ? " \u00b7 more on click" : "") + "</div>" : ""));
    function clip(s, n) {   /* 1.43.1: cut at a word, with an ellipsis, never mid-token (TKT-1548 grade) */
      s = String(s); if (s.length <= n) return s;
      var c = s.slice(0, n), sp = c.lastIndexOf(" ");
      return (sp > n * 0.6 ? c.slice(0, sp) : c).replace(/[\s,;(]+$/, "") + "\u2026";
    }
    function lines(key, q, empty, maxAge, nPrev) {   /* 1.43.2 (Codex FIX 1): empty, malformed, stale or undated is never shown as current */
      var t = b[key] || {}, ls = Array.isArray(t.lines) ? t.lines.filter(function (x) { return typeof x === "string" && x.trim(); }) : null;
      if (!ls || !ls.length) { h.push(panel(q, "&ndash;", '<span class="bb-nd">No data: ' + esc(ls ? "the file has no lines" : empty) + "</span>", { kind: q, title: q, note: empty })); return; }
      var a = fileAge(t.at), facts = [["File written", t.at || "unknown"], ["Index published", t.index_at]];
      var prev = esc(clip(ls.slice(0, nPrev).join(" \u00b7 "), 150));
      if (a == null) { prev = '<span class="bb-nd">Freshness unknown: </span>' + prev; }
      else if (a > maxAge) { prev = '<span class="bb-nd">Stale, written ' + esc(ageText(a)) + " ago: </span>" + prev; }
      h.push(panel(q, esc(ls.length), prev, { kind: q, title: q, lists: [["Lines", ls]], facts: facts }));
    }
    lines("today", "Today", "today.md is not written yet", 129600, 1);
    lines("gaps", "Gaps the Brain cannot answer", "gaps.md is not written yet", 691200, 2);
    return '<div class="bb-panels">' + h.join("") + "</div>";
  }








  var PAL = [[61, 122, 53], [179, 32, 52], [42, 79, 154], [31, 111, 106]], GOLD = [212, 162, 76], CREAM = [239, 230, 207];
  function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function hex(h) { h = String(h).replace("#", ""); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
  function clamp01(t) { return t < 0 ? 0 : (t > 1 ? 1 : t); }
  function easeInOut(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function rnd(seed) { var s = seed % 2147483647; if (s <= 0) { s += 2147483646; } return function () { s = s * 16807 % 2147483647; return (s - 1) / 2147483646; }; }
  function inBrain(x, y, cx, cy, rw, rh, cutY) {
    if (y > cutY) { return false; }
    var ny = (y - cy) / rh, widen = 1 + Math.max(0, -ny) * 0.15, lx = cx - rw * 0.32, rx = cx + rw * 0.32, wr = rw * 0.72 * widen;
    return Math.pow((x - lx) / wr, 2) + ny * ny <= 1 || Math.pow((x - rx) / wr, 2) + ny * ny <= 1;
  }
  function nodeCounts(areas) {
    var sq = areas.map(function (a) { return Math.sqrt(Math.max(0, a.kb || 0)); }), sum = sq.reduce(function (s, v) { return s + v; }, 0) || 1;
    var c = sq.map(function (v) { return Math.max(6, Math.round(1100 * v / sum)); }), tot = c.reduce(function (s, v) { return s + v; }, 0);
    if (tot > 1600) { var f = 1600 / tot; c = c.map(function (v) { return Math.max(3, Math.round(v * f)); }); }
    return c;
  }

  function layout(kn, B) {
    var R = rnd(7919), gauss = function () { return (R() + R() + R() - 1.5) / 1.5; };
    var M = { clusters: [], nodes: [], paths: [], cx: B.ox + B.W * 0.5, cy: B.oy + B.H * 0.4, tx: B.ox + B.W * 0.5, ty: B.oy + B.H * 0.55 };
    var growth = kn && kn.growth != null ? clamp01(kn.growth) : 0, sc = 0.62 + 0.38 * growth;
    M.growth = growth; M.bright = 0.55 + 0.45 * growth;
    var cx = M.cx, cy = M.cy, rw = B.W * 0.46 * sc, rh = B.H * 0.31 * sc, cut = B.oy + B.H * 0.67;
    M.rw = rw; M.rh = rh;
    var inside = function (x, y) { return inBrain(x, y, cx, cy, rw, rh, cut); };
    var bx = B.ox + B.W * 0.5, by = B.oy + B.H * 0.72, i;
    for (i = 0; i < 8; i++) {
      var u = i / 7, px0 = B.ox + B.W * (0.08 + 0.84 * u), py0 = B.oy + B.H * (0.92 + 0.05 * (0.5 + 0.5 * Math.sin(i * 2.1)));
      M.paths.push([[px0, py0], [px0 * 0.62 + bx * 0.38, py0 * 0.35 + by * 0.65], [px0 * 0.22 + bx * 0.78, py0 * 0.12 + by * 0.88], [bx, by], [M.tx, M.ty]]);
    }
    var areas = arr(kn && kn.areas).slice();
    if (!areas.length) { return M; }
    var maxSqrt = Math.sqrt(Math.max(1, areas[0].kb || 0)), span = Math.max(B.W, B.H) * sc, placed = [];
    areas.forEach(function (a, i) {
      var w = Math.sqrt(Math.max(0, a.kb || 0)) / maxSqrt, ang = -Math.PI / 2 + i * 2.39996;
      var rr = i === 0 ? 0.1 : 0.32 + 0.66 * Math.sqrt(i / Math.max(1, areas.length - 1));
      var px = cx + Math.cos(ang) * rw * rr * (0.92 - 0.12 * w), py = cy + Math.sin(ang) * rh * rr * (0.95 - 0.2 * w) - rh * 0.08 * w, tries = 0;
      while (!inside(px, py) && tries < 12) { rr *= 0.82; tries++; px = cx + Math.cos(ang) * rw * rr; py = cy + Math.sin(ang) * rh * rr * 0.9 - rh * 0.05; }
      if (!inside(px, py)) { px = cx; py = cy - rh * 0.15; }
      var r = span * (0.085 + 0.11 * w), j, push;
      for (j = 0; j < 6; j++) {
        push = false;
        placed.forEach(function (p) {
          var minD = (p.r + r) * 0.95, dx = px - p.x, dy = py - p.y, d = Math.hypot(dx, dy) || 0.01;
          if (d < minD) { var f = (minD - d) / d; px += dx * f * 0.55; py += dy * f * 0.55; push = true; }
        });
        if (!push) { break; }
        if (!inside(px, py)) { px = cx + (px - cx) * 0.7; py = cy + (py - cy) * 0.7; }
      }
      placed.push({ x: px, y: py, r: r });
      M.clusters.push({ x: px, y: py, r: r, w: w, c: PAL[i % PAL.length], name: a.name, kb: a.kb || 0, docs: a.docs || 0, local: a.kind === "local",
        ph: R() * 6.28, drift: 0.6 + R() * 0.8, nodes: [] });
    });
    var counts = nodeCounts(areas), scale = Math.max(0.8, B.W / 560);
    M.clusters.forEach(function (cl, i) {
      for (var k = 0; k < counts[i]; k++) {
        var sp = 0.95 + 0.45 * cl.w, wide = R() < 0.34, x, y, t = 0;
        do {
          if (wide) { x = cx + (R() * 2 - 1) * rw * 1.05; y = cy + (R() * 2 - 1) * rh * 1.05; }
          else { x = cl.x + gauss() * cl.r * sp; y = cl.y + gauss() * cl.r * sp * 0.9; }
          t++;
        } while (!inside(x, y) && t < 20);
        if (!inside(x, y)) { x = cl.x + gauss() * cl.r * 0.5; y = cl.y + gauss() * cl.r * 0.5; }
        var n = { x: x, y: y, c: cl.c, r: (1.5 + 1.5 * cl.w) * scale, clump: i, own: !wide };
        M.nodes.push(n); if (!wide) { cl.nodes.push(n); }
      }
      if (!cl.nodes.length) { cl.nodes.push({ x: cl.x, y: cl.y, c: cl.c, r: 2, clump: i }); }
    });
    return M;
  }
  function areaMap(kn, bi) {
    var byName = {}, byNote = {};
    arr(kn && kn.areas).forEach(function (a, i) { byName[String(a.name).toLowerCase()] = i; });
    arr(bi && bi.items).forEach(function (it) {
      var hit = -1;
      String(it.topic || "").toLowerCase().split(/[;,]/).some(function (t) { t = t.trim(); if (byName[t] != null) { hit = byName[t]; return true; } return false; });
      if (hit < 0) { String(it.path || "").toLowerCase().split("/").some(function (p) { if (byName[p] != null) { hit = byName[p]; return true; } return false; }); }
      if (hit >= 0) { byNote[it.id] = hit; }
    });
    return function (e) {
      if (byNote[e.note] != null) { return byNote[e.note]; }
      var hit = -1;
      String(e.note || "").toLowerCase().split(/[\/-]/).some(function (p) { if (p.length > 2 && byName[p] != null) { hit = byName[p]; return true; } return false; });
      return hit;   // -1: the note has no knowledge area, it lights the Brain library glow
    };
  }
  function graphHtml(act) {
    return '<div class="bb-gwrap"><canvas class="bb-cv" aria-label="Live Brain canopy: knowledge areas lit by the access log"></canvas><div class="bb-tip"></div>' +
      '<span class="bb-banner"></span></div><div class="bb-actors"></div>' +
      '<div class="bb-note">The canopy is the Brain: one clump per knowledge area, bigger clump for a bigger area, and the crown grows with the index. ' +
      'Lit particles are access-log events in the actor\'s colour, writes bright and reads faint, fading over 24 hours; pulses climb the roots for a write and drop to the trunk for a read. ' +
      'Notes with no knowledge area light the Brain library glow at the top of the trunk. Click a clump for its events. Sources: ' + esc(arr(act && act.sources).join("; ") || "access log") +
      ". Not recorded yet: " + esc((act && act.not_recorded) || "") + ".</div>";
  }
  function startGraph(el, S, ctx) {
    var cv = el.querySelector(".bb-cv"); if (!cv || !cv.getContext) { return; }
    var g = cv.getContext("2d"), tip = el.querySelector(".bb-tip"), banner = el.querySelector(".bb-banner");
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (S.raf) { cancelAnimationFrame(S.raf); S.raf = 0; }
    var img = S.img || (S.img = new Image()); if (!img.src) { img.src = "/static/logo-trunk.svg"; }
    var W = 0, H = 0, M = null, layer = null, me = {}, pulses = [], nextPulse = 0, cursor = 0; S.run = me;
    function events() { return arr(S.act && S.act.events).filter(function (e) { var a = age(e.at); return a != null && a <= WIN && (!S.actor || e.actor === S.actor); }); }
    function size() {
      var w = cv.clientWidth, h = cv.clientHeight; if (!w || !h || !img.complete || !img.naturalWidth) { return false; }
      if (w !== W || h !== H || !M) {
        W = w; H = h; var d = window.devicePixelRatio || 1; cv.width = Math.round(W * d); cv.height = Math.round(H * d); g.setTransform(d, 0, 0, d, 0, 0);
        var ar = img.naturalWidth / img.naturalHeight, bh = Math.min(H * 0.98, W / ar), bw = bh * ar;
        S.B = { ox: (W - bw) / 2, oy: (H - bh) / 2, W: bw, H: bh };
        M = layout(S.kn, S.B); layer = null;
      }
      return true;
    }
    function buildLayer() {
      var d = window.devicePixelRatio || 1, c = document.createElement("canvas"); c.width = Math.round(W * d); c.height = Math.round(H * d);
      var lg = c.getContext("2d"); lg.setTransform(d, 0, 0, d, 0, 0);
      M.nodes.forEach(function (n) { lg.fillStyle = rgba(n.c, 0.88 * M.bright); lg.beginPath(); lg.arc(n.x, n.y, n.r, 0, 6.2832); lg.fill(); });
      return c;
    }
    function lit(es) {   // which particle each event lights: fixed per event key, so a refresh does not reshuffle
      var out = [];
      es.forEach(function (e) {
        var ci = S.areaOf(e), ag = age(e.at), fade = 1 - ag / WIN;
        if (ci >= 0 && M.clusters[ci]) { var cl = M.clusters[ci]; out.push({ e: e, ci: ci, n: cl.nodes[hash(e.key || e.at + e.note) % cl.nodes.length], fade: fade }); }
        else { out.push({ e: e, ci: -1, fade: fade }); }
      });
      return out;
    }
    function spawn(now, L) {
      if (!L.length || !M.paths.length) { return; }
      var it = L[cursor % L.length]; cursor++;
      var tgt = it.ci >= 0 ? M.clusters[it.ci] : { x: M.tx, y: M.ty - M.rh * 0.1 };
      var path = M.paths[hash((it.e.key || "") + cursor) % M.paths.length].concat([[tgt.x, tgt.y]]);
      if (it.e.kind !== "write") { path = [[tgt.x, tgt.y], [M.tx, M.ty], [M.tx, M.ty + S.B.H * 0.12]]; }
      pulses.push({ t0: now, dur: it.e.kind === "write" ? 1700 : 1300, pts: path, c: hex(colour(it.e.actor, it.e.family)), a: it.e.kind === "write" ? 1 : 0.55, fade: Math.max(0.35, it.fade) });
    }
    function pathPoint(pts, u) { var segs = pts.length - 1, f = clamp01(u) * segs, i = Math.min(segs - 1, Math.floor(f)), t = f - i, a = pts[i], b = pts[i + 1]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
    function draw(now) {
      g.clearRect(0, 0, W, H);
      var live = S.state === "live", B = S.B;
      g.globalAlpha = live ? 1 : 0.6; g.drawImage(img, B.ox, B.oy, B.W, B.H); g.globalAlpha = 1;
      if (!M.clusters.length) { g.fillStyle = "#9AA3B5"; g.font = "13px ui-sans-serif, system-ui"; g.textAlign = "center"; g.fillText("No data: knowledge areas not readable", W / 2, B.oy + B.H * 0.35); g.textAlign = "start"; return; }
      if (!layer) { layer = buildLayer(); }
      var mo = reduce ? 0 : now, sway = Math.sin((mo / 12000) * Math.PI * 2) * 0.75 * Math.PI / 180;
      g.save(); g.translate(M.tx + Math.sin(mo / 8800) * 3.2, M.ty + Math.cos(mo / 10400) * 2.4); g.rotate(sway); g.translate(-M.tx, -M.ty);
      var dens = 0.5 + 0.5 * M.growth, L = lit(events()), heat = {};
      L.forEach(function (x) { var k = x.ci; heat[k] = Math.max(heat[k] || 0, x.fade * (x.e.kind === "write" ? 1 : 0.5)); });
      M.clusters.forEach(function (cl, i) {
        var breath = (0.35 + 0.25 * (0.5 + 0.5 * Math.sin((mo / 8000) * Math.PI * 2 + cl.ph))) * dens;
        var x = cl.x + Math.sin(mo / 7000 * cl.drift + cl.ph) * 4, y = cl.y + Math.cos(mo / 9000 * cl.drift + cl.ph * 0.7) * 3;
        var col = live ? cl.c : [110, 116, 128], grd = g.createRadialGradient(x, y, 0, x, y, cl.r);
        grd.addColorStop(0, rgba(col, breath)); grd.addColorStop(0.55, rgba(GOLD, breath * 0.22 * (live ? 1 : 0.3))); grd.addColorStop(1, rgba(col, 0));
        g.fillStyle = grd; g.beginPath(); g.arc(x, y, cl.r, 0, 6.2832); g.fill();
        if (cl["local"]) { g.strokeStyle = rgba(GOLD, 0.22 * breath); g.lineWidth = 1.25; g.beginPath(); g.arc(x, y, cl.r * 0.82, 0, 6.2832); g.stroke(); }
        if (heat[i] && live) { g.strokeStyle = rgba(CREAM, 0.18 + 0.4 * heat[i]); g.lineWidth = 1; g.beginPath(); g.arc(x, y, cl.r * 0.95, 0, 6.2832); g.stroke(); }
      });
      g.globalAlpha = live ? 0.95 : 0.45; g.drawImage(layer, 0, 0, W, H); g.globalAlpha = 1;

      L.forEach(function (x) {
        var c = live ? hex(colour(x.e.actor, x.e.family)) : [107, 114, 128], wr = x.e.kind === "write";
        var a = live ? Math.max(0.12, (wr ? 0.95 : 0.4) * x.fade) : 0.3, p = x.n || { x: M.tx + (hash(x.e.key || "") % 21 - 10) * 1.6, y: M.ty - M.rh * 0.1 - (hash((x.e.key || "") + "y") % 15), r: 2 };
        var tw = live && !reduce && age(x.e.at) < 900 ? 0.6 + 0.4 * Math.sin(now / 300 + hash(x.e.key || "") % 7) : 1, rr = (p.r + (wr ? 2.2 : 1.2)) * tw;
        var halo = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, rr * 3);
        halo.addColorStop(0, rgba(c, a * 0.5)); halo.addColorStop(1, rgba(c, 0));
        g.fillStyle = halo; g.beginPath(); g.arc(p.x, p.y, rr * 3, 0, 6.2832); g.fill();
        g.fillStyle = rgba(c, a); g.beginPath(); g.arc(p.x, p.y, rr, 0, 6.2832); g.fill();
      });
      if (heat[-1]) {   // Brain library glow where the trunk meets the crown
        var gx = M.tx, gy = M.ty - M.rh * 0.1, gr = 26, gg = g.createRadialGradient(gx, gy, 0, gx, gy, gr);
        gg.addColorStop(0, rgba(CREAM, (live ? 0.25 : 0.1) + 0.3 * heat[-1])); gg.addColorStop(1, rgba(CREAM, 0));
        g.fillStyle = gg; g.beginPath(); g.arc(gx, gy, gr, 0, 6.2832); g.fill();
      }
      g.restore();

      if (live && !reduce) {
        if (now >= nextPulse) { spawn(now, L); nextPulse = now + (L.length ? Math.max(350, 2400 - L.length * 40) : 1e9); }
        pulses = pulses.filter(function (p) {
          var u = (now - p.t0) / p.dur; if (u >= 1) { return false; }
          var pt = pathPoint(p.pts, easeInOut(u)), f = (u < 0.12 ? u / 0.12 : (u > 0.85 ? (1 - u) / 0.15 : 1)) * p.a * p.fade, rad = 3 + 2 * Math.sin(u * Math.PI);
          var gr2 = g.createRadialGradient(pt[0], pt[1], 0, pt[0], pt[1], rad * 3.5);
          gr2.addColorStop(0, rgba(p.c, 0.95 * f)); gr2.addColorStop(0.35, rgba(p.c, 0.45 * f)); gr2.addColorStop(1, rgba(p.c, 0));
          g.fillStyle = gr2; g.beginPath(); g.arc(pt[0], pt[1], rad * 3.5, 0, 6.2832); g.fill();
          g.fillStyle = rgba(CREAM, 0.9 * f); g.beginPath(); g.arc(pt[0], pt[1], rad * 0.45, 0, 6.2832); g.fill();
          return true;
        });
      }
      if (S.hover != null && S.hover >= 0 && M.clusters[S.hover]) {
        var h = M.clusters[S.hover]; g.strokeStyle = "rgba(239,230,207,.7)"; g.lineWidth = 1.2; g.beginPath(); g.arc(h.x, h.y, h.r * 0.9, 0, 6.2832); g.stroke();
      }
    }
    function frame(now) {
      if (!cv.isConnected || S.run !== me) { return; }
      if (size()) { draw(now); }
      S.raf = requestAnimationFrame(frame);
    }
    nextPulse = performance.now() + 800;
    S.raf = requestAnimationFrame(frame);
    function at(ev) {
      if (!M) { return null; }
      var rc = cv.getBoundingClientRect(), x = ev.clientX - rc.left, y = ev.clientY - rc.top, best = null, bd = 1e9;
      M.clusters.forEach(function (cl, i) { var d = Math.hypot(cl.x - x, cl.y - y) / cl.r; if (d < 0.8 && d < bd) { bd = d; best = i; } });
      if (best == null && Math.hypot(M.tx - x, M.ty - M.rh * 0.1 - y) < 26) { best = -1; }
      return best;
    }
    function evAt(i) { return events().filter(function (e) { return S.areaOf(e) === i; }); }
    function title(i) { return i === -1 ? "Brain library (notes with no knowledge area)" : M.clusters[i].name; }
    cv.onmousemove = function (ev) {
      var i = at(ev); S.hover = i; cv.style.cursor = i != null ? "pointer" : "default";
      if (i == null) { tip.style.display = "none"; return; }
      var es = evAt(i), rc = cv.getBoundingClientRect(), cl = M.clusters[i];
      tip.innerHTML = "<b>" + esc(title(i)) + "</b><br>" + (cl ? esc(cl.docs) + " files, " + esc(Math.round(cl.kb / 1024)) + " MB indexed" + (cl["local"] ? " (local)" : "") + "<br>" : "") +
        (es.length ? esc(es.length) + " events in 24 h" : "no events in 24 h");
      tip.style.left = (ev.clientX - rc.left + 12) + "px"; tip.style.top = (ev.clientY - rc.top + 12) + "px"; tip.style.display = "block";
    };
    cv.onmouseleave = function () { S.hover = null; tip.style.display = "none"; };
    cv.onclick = function (ev) {
      var i = at(ev); if (i == null) { return; }
      var es = evAt(i).slice().reverse(), cl = M.clusters[i];
      ctx.detail({ kind: i === -1 ? "Brain library" : "Knowledge area", id: i === -1 ? "brain-library" : cl.name, title: title(i),
        stats: (cl ? [[cl.docs, "files"], [Math.round(cl.kb / 1024), "MB indexed"]] : []).concat([[es.length, "events, 24 h"], [es.filter(function (e) { return e.kind === "write"; }).length, "writes"]]),
        table: { title: "Events, newest first", head: ["Time", "Actor", "Kind", "Note", "Card", "Record"],
          rows: es.slice(0, 60).map(function (e) { return [String(e.at).replace("T", " ").slice(0, 16), e.actor + (e.family && e.family !== e.actor ? " (" + e.family + ")" : ""), e.kind + (e.outcome ? " " + e.outcome : ""), e.note, e.card, e.record]; }) },
        note: "Clump size: indexed volume of the area (Conuco Sources). Events: BrainDrive/db/access (the Brain access log); every row names the record it came from." });
    };
    banner.style.display = S.state === "live" ? "none" : "inline-block";
    banner.className = "bb-banner" + (S.state === "nodata" ? " red" : "");
    banner.textContent = S.state === "nodata" ? "No data: access log not written" + (S.err ? " (" + S.err + ")" : "") : "Stale: access log " + ageText(S.feedAge) + " old";
  }








  var CY_FILES = ["layout-base.js", "cose-base.js", "cytoscape-fcose.js", "cytoscape.min.js"], cyP = null;
  function loadCy() {
    if (typeof window === "undefined" || typeof document === "undefined" || !document.head) { return Promise.reject(new Error("no browser")); }
    if (window.cytoscape && window.cytoscapeFcose) { return Promise.resolve(window.cytoscape); }
    if (cyP) { return cyP; }
    cyP = CY_FILES.reduce(function (p, f) {
      return p.then(function () { return new Promise(function (res, rej) {
        var s = document.createElement("script"); s.src = "/widgets/brain-board/vendor/" + f; s.onload = res;
        s.onerror = function () { rej(new Error(f + " not served")); }; document.head.appendChild(s); }); });
    }, Promise.resolve()).then(function () {
      if (!window.cytoscape || !window.cytoscapeFcose) { throw new Error("Cytoscape did not load"); }
      try { window.cytoscape.use(window.cytoscapeFcose); } catch (e) { /* already registered */ }
      return window.cytoscape;
    }).catch(function (e) { cyP = null; throw e; });
    return cyP;
  }
  var CLSCOL = ["#5fe0b8", "#5aa7ff", "#f0b44c", "#a98bff", "#ff7a5c", "#e86fb0", "#9ad04f", "#4fd1e8", "#f7d774", "#c0a2ff", "#7fa65a", "#e0435e"];
  var treeP = null;
  function loadTree() {
    if (typeof window === "undefined" || typeof document === "undefined" || !document.head) { return Promise.reject(new Error("no browser")); }
    if (window.ConucoBrainTree) { return Promise.resolve(window.ConucoBrainTree); }
    if (treeP) { return treeP; }
    treeP = new Promise(function (res, rej) {
      var s = document.createElement("script"); s.src = "/widgets/brain-board/tree.js";
      s.onload = function () { if (window.ConucoBrainTree) { res(window.ConucoBrainTree); } else { rej(new Error("tree.js did not load")); } };
      s.onerror = function () { rej(new Error("tree.js not served")); }; document.head.appendChild(s);
    }).catch(function (e) { treeP = null; throw e; });
    return treeP;
  }
  function treeNote(act) {
    return '<div class="bb-note">The Brain is the canopy of the Conuco tree: one light per filed note, source, inbox item and cited board card; each main section (class) has its own part of the crown, red, green or blue, with one cluster per division; about a third of the lights are gold. The brightest lights are the items with the most links in their section. ' +
      'Roots are what feeds the Brain: DataDrive (the board), BrainDrive (merges), Sources, Alpha and Beta. A write climbs root, trunk, branch, leaf in the colour of the AI that made it and the leaf flares; a read comes back down. Lights touched in the last 24 hours glow in that AI\'s colour. Sources: ' +
      esc(arr(act && act.sources).join("; ") || "access log") + ". Not recorded yet: " + esc((act && act.not_recorded) || "") + ".</div>";
  }
  function graphHtmlCy(act) {
    return '<div class="bb-gwrap bb-cyw"><div class="bb-cy" aria-label="Live Brain graph"></div><div class="bb-legend"></div><div class="bb-tip"></div>' +
      '<span class="bb-banner"></span><span class="bb-hint">Drag to pan · scroll to zoom · click a node</span></div><div class="bb-actors"></div>' +
      '<div class="bb-note">The canopy of the Conuco tree is the live Brain: every class hangs on its own branch, every division, note and source is filed under it, the crown grows with the knowledge index, with links between notes and to the board cards they cite. ' +
      'Glowing nodes were touched in the last 24 hours, in the actor\'s colour (writes bright, reads faint, fading); new events replay over two minutes with the node\'s links pulsing. Sources: ' +
      esc(arr(act && act.sources).join("; ") || "access log") + ". Not recorded yet: " + esc((act && act.not_recorded) || "") + ".</div>";
  }
  function startCy(el, S, ctx, cytoscape, opts) {
    opts = opts || {}; var canopy = opts.canopy !== false;   // 1.5.0: canopy (Home, Brain board) or nucleus (Brain catalog, no tree)
    var box = el.querySelector(".bb-cy"), tip = el.querySelector(".bb-tip"), banner = el.querySelector(".bb-banner"), legend = el.querySelector(".bb-legend");
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (S.cy) { try { S.cy.destroy(); } catch (e) { /* gone */ } S.cy = null; }
    var BG = S.bg || {}, ns = arr(BG.nodes), es = arr(BG.edges), clsIdx = {};
    arr(BG.classes).forEach(function (c, i) { clsIdx[c.id] = i; });
    function ccol(cls) { return cls === "card" ? "#d4a24c" : clsIdx[cls] != null ? CLSCOL[clsIdx[cls] % CLSCOL.length] : "#9aa3b5"; }
    var deg = {}; es.forEach(function (e) { deg[e.s] = (deg[e.s] || 0) + 1; deg[e.t] = (deg[e.t] || 0) + 1; });
    var pos = S.cyPos && S.cyPosGen === BG.generation ? S.cyPos : null;
    var els = ns.map(function (n) {
      var d = deg[n.id] || 0, sz = n.t === "class" ? 26 : n.t === "division" ? 12 + Math.min(10, Math.sqrt(n.n || 0) * 1.5) : n.t === "card" ? 7 : n.t === "note" ? 6 + Math.min(8, d * 1.2) : 4 + Math.min(4, d * 0.6);

      var ageD = n.mod ? (Date.now() - new Date(n.mod + "T12:00:00Z").getTime()) / 86400000 : null;
      var o = { data: { id: n.id, label: n.label, t: n.t, col: ccol(n.cls), sz: sz, note: n.note || "", cls: n.cls, topic: n.topic || "", div: n.div || "", mod: n.mod || "" },
        classes: (n.t === "note" && ageD != null && ageD > 30 ? "unconfirmed " : "") + (n.t === "note" && d <= 1 ? "orphan" : "") };
      if (pos && pos[n.id]) { o.position = pos[n.id]; }
      return o;
    }).concat(es.map(function (e, i) { return { data: { id: "e" + i, source: e.s, target: e.t, k: e.k } }; }));



    var TW = 1000, TH = Math.round(TW * 793 / 900), OX = -TW / 2, OY = -TH / 2;
    var growth = S.kn && S.kn.growth != null ? clamp01(S.kn.growth) : 0.5, csc = 0.62 + 0.38 * growth;
    var CR = { cx: 0, cy: OY + TH * 0.4, rw: TW * 0.46 * csc, rh: TH * 0.31 * csc, cut: OY + TH * 0.67, tx: 0, ty: OY + TH * 0.55 };
    if (!canopy) {   // nucleus: the Brain core in the middle, one spoke per class, the whole web around it
      els.push({ data: { id: "__core", t: "core", label: "Brain", col: "#efe6cf", sz: 34, cls: "" } });
      arr(BG.classes).forEach(function (k, i) { els.push({ data: { id: "sp" + i, source: "__core", target: "C:" + k.id, k: "spoke" } }); });
    }
    if (canopy) { els.unshift({ data: { id: "__tree", t: "tree", col: "#0e101f", sz: 1, label: "" }, position: { x: 0, y: 0 }, locked: true, selectable: false, grabbable: false, classes: "tree" });
    els.push({ data: { id: "__trunk", t: "trunk", label: "", col: "#0e101f", sz: 1 }, position: { x: CR.tx, y: CR.ty - 6 }, locked: true, selectable: false, grabbable: false, classes: "trunk" });
    arr(BG.classes).forEach(function (k, i) { els.push({ data: { id: "br" + i, source: "__trunk", target: "C:" + k.id, k: "branch" } }); }); }
    var cy = S.cy = cytoscape({
      container: box, elements: els, minZoom: 0.08, maxZoom: 4, boxSelectionEnabled: false, autoungrabify: false,
      style: [
        { selector: "node", style: { "width": "data(sz)", "height": "data(sz)", "background-color": "data(col)", "background-opacity": 0.5, "border-width": 0,
          "label": "", "color": "#d9d3c2", "font-size": 9, "font-family": "ui-monospace, Menlo, monospace", "text-valign": "top", "text-margin-y": -3,
          "underlay-color": "data(col)", "underlay-opacity": 0.07, "underlay-padding": 3, "underlay-shape": "ellipse" } },
        { selector: "node[t = 'class']", style: { "label": "", "font-size": 14, "font-weight": 700, "color": "data(col)", "text-outline-color": "#0e101f", "text-outline-width": 3,
          "background-opacity": 0.55, "border-width": 1.5, "border-color": "#efe6cf", "border-opacity": 0.35, "underlay-opacity": 0.14, "underlay-padding": 10 } },
        { selector: "node[t = 'division']", style: { "label": "", "font-size": 8, "text-outline-color": "#0e101f", "text-outline-width": 2, "min-zoomed-font-size": 7, "background-opacity": 0.4 } },
        { selector: "node[t = 'card']", style: { "shape": "diamond", "background-color": "#d4a24c", "background-opacity": 0.5 } },
        { selector: "node[t = 'note']", style: { "background-opacity": 0.6, "border-width": 1, "border-color": "#efe6cf", "border-opacity": 0.35 } },
        { selector: "node.tree", style: { "shape": "rectangle", "width": TW, "height": TH, "background-image": "/static/logo-trunk.svg", "background-image-crossorigin": "null", "background-fit": "contain",
          "background-opacity": 0.001, "background-image-opacity": 0.95, "border-width": 0, "underlay-opacity": 0, "events": "no", "z-index-compare": "manual", "z-index": 0, "label": "" } },
        { selector: "node[t = 'core']", style: { "label": "data(label)", "font-size": 13, "font-weight": 700, "color": "#0e101f", "text-valign": "center", "text-margin-y": 0, "background-opacity": 0.95, "underlay-opacity": 0.35, "underlay-padding": 14, "underlay-color": "#efe6cf" } },
        { selector: "edge[k = 'spoke']", style: { "curve-style": "straight", "width": 1.6, "line-color": "#efe6cf", "opacity": 0.35 } },
        { selector: "node.trunk", style: { "width": 1, "height": 1, "background-opacity": 0, "underlay-opacity": 0, "events": "no", "label": "" } },
        { selector: "node[t != 'tree']", style: { "z-index-compare": "manual", "z-index": 10 } },
        { selector: "edge[k = 'branch']", style: { "curve-style": "unbundled-bezier", "control-point-distances": 30, "control-point-weights": 0.5, "width": 3, "line-color": "#e8dcc0", "opacity": 0.55, "z-index-compare": "manual", "z-index": 5 } },
        { selector: "edge", style: { "curve-style": "haystack", "haystack-radius": 0, "width": 0.5, "line-color": "#8a8fb0", "opacity": 0.12 } },
        { selector: "edge[k = 'link']", style: { "line-color": "#efe6cf", "opacity": 0.6, "width": 1.2 } },
        { selector: "edge[k = 'cites']", style: { "line-color": "#d4a24c", "opacity": 0.2, "width": 0.7 } },
        { selector: "node.orphan", style: { "background-opacity": 0.12, "border-width": 1.5, "border-color": "data(col)", "border-opacity": 0.9 } },
        { selector: "node.unconfirmed", style: { "border-style": "dashed", "border-width": 1.5, "border-color": "#9aa3b5", "border-opacity": 1 } },
        { selector: "node.hot", style: { "underlay-color": "data(hot)", "underlay-opacity": "data(hotA)", "underlay-padding": "data(hotP)", "border-width": 2, "border-color": "data(hot)", "border-opacity": 0.9, "z-index": 20 } },
        { selector: "node.hover", style: { "label": "data(label)", "font-size": 10, "text-outline-color": "#0e101f", "text-outline-width": 2, "z-index": 30 } },
        { selector: "edge.signal", style: { "line-style": "dashed", "line-dash-pattern": [10, 6], "width": 3, "opacity": 1, "line-color": "data(pc)", "z-index": 26, "curve-style": "straight" } },
        { selector: "edge.pulse", style: { "line-color": "data(pc)", "opacity": 1, "width": 2.4, "z-index": 25 } },
        { selector: ".faded", style: { "opacity": 0.12 } }
      ],
      layout: { name: "preset" }
    });

    var treeImg = new Image(); treeImg.onload = function () { if (S.cy === cy) { cy.$id("__tree").style({ "background-opacity": 0.002 }); cy.style().update(); } }; treeImg.src = "/static/logo-trunk.svg";
    var graphEls = cy.elements().not(".tree, .trunk, [k = 'branch']");
    var warp = function () {   // force layout -> brain-shaped crown above the trunk (square to disc to the loader's two-lobe crown)
      var nodes = graphEls.nodes(), bb = nodes.boundingBox(), mx = (bb.x1 + bb.x2) / 2, my = (bb.y1 + bb.y2) / 2, sx = Math.max(1, bb.w / 2), sy = Math.max(1, bb.h / 2);
      cy.batch(function () {
        nodes.forEach(function (n) {
          var u = Math.max(-1, Math.min(1, (n.position("x") - mx) / sx)), v = Math.max(-1, Math.min(1, (n.position("y") - my) / sy));
          var dx = u * Math.sqrt(1 - v * v / 2), dy = v * Math.sqrt(1 - u * u / 2);
          var x = CR.cx + dx * CR.rw * 0.98, y = CR.cy + dy * CR.rh * 0.98, k = 0;
          while (!inBrain(x, y, CR.cx, CR.cy, CR.rw, CR.rh, CR.cut) && k < 12) { x = CR.cx + (x - CR.cx) * 0.9; y = CR.cy + (y - CR.cy) * 0.9; k++; }
          n.position({ x: x, y: y });
        });
      });
    };
    var frame = function () { cy.fit(cy.$id("__tree"), 16); };
    if (!canopy) { frame = function () { cy.fit(undefined, 24); }; warp = function () {}; }
    if (!pos) {
      graphEls.layout({ name: "fcose", quality: "default", randomize: true, animate: false, fit: false, nodeRepulsion: function () { return 9000; },
        idealEdgeLength: function (e) { var k = e.data("k"); return k === "spoke" ? 260 : k === "filed" ? (canopy ? 38 : 26) : 70; }, edgeElasticity: function () { return 0.35; }, gravity: 0.35, gravityRange: 3.2, numIter: 2500, packComponents: false, nodeSeparation: 60,
        stop: function () { warp(); savePos(); frame(); } }).run();
    }
    function savePos() { var p = {}; cy.nodes().not(".tree, .trunk").forEach(function (n) { p[n.id()] = { x: n.position("x"), y: n.position("y") }; }); S.cyPos = p; S.cyPosGen = BG.generation; }
    if (pos) { frame(); }
    cy.on("dragfree", "node", savePos);

    var c = BG.counts || {};

    legend.classList.toggle("open", !!S.legendOpen);
    legend.onclick = function () { S.legendOpen = !S.legendOpen; legend.classList.toggle("open", S.legendOpen); var t = legend.querySelector(".bb-lt"); if (t) { t.textContent = S.legendOpen ? "hide" : "show"; } };
    legend.innerHTML = '<div class="bb-lh">Legend <span class="bb-lt">' + (S.legendOpen ? "hide" : "show") + '</span></div><div class="bb-lb">' + arr(BG.classes).map(function (k) {
      var n = cy.nodes().filter(function (m) { return m.data("cls") === k.id; }).length; return '<div><i style="background:' + ccol(k.id) + '"></i>' + esc(k.name) + '<b>' + esc(n) + "</b></div>"; }).join("") +
      '<div class="bb-lsep"></div><div><i class="dia"></i>Board cards<b>' + esc(c.card || 0) + '</b></div><div>Notes<b>' + esc(c.note || 0) + '</b></div><div>Sources<b>' + esc((c.source || 0) + (c.inbox || 0)) +
      '</b></div><div>Note links<b>' + esc(BG.links || 0) + '</b></div><div>Card citations<b>' + esc(BG.cites || 0) + '</b></div><div class="bb-lsep"></div>' +
      '<div><i class="hol"></i>Orphan notes (nothing links)<b>' + esc(cy.nodes(".orphan").length) + '</b></div><div><i class="dsh"></i>Unconfirmed 30+ days<b>' + esc(cy.nodes(".unconfirmed").length) + "</b></div></div>";

    function events() { return arr(S.act && S.act.events).filter(function (e) { var a = age(e.at); return a != null && a <= WIN && (!S.actor || e.actor === S.actor); }); }
    function nodeOf(e) { var n = cy.getElementById("N:" + e.note); if (n && n.length) { return n; } if (e.card) { var k = cy.getElementById("K:" + e.card); if (k && k.length) { return k; } } return null; }
    S.cyQueue = S.cyQueue || []; S.cySeen = S.cySeen || null;
    function applyGlow() {
      var live = S.state === "live", best = {};
      events().forEach(function (e) { var n = nodeOf(e); if (!n) { return; } var f = 1 - age(e.at) / WIN, w = e.kind === "write" ? 1 : 0.45, s = f * w;
        if (!best[n.id()] || best[n.id()].s < s) { best[n.id()] = { s: s, c: live ? colour(e.actor, e.family) : "#6B7280" }; } });
      cy.batch(function () {
        cy.nodes(".hot").forEach(function (n) { if (!best[n.id()]) { n.removeClass("hot"); } });
        Object.keys(best).forEach(function (id) { var b = best[id], n = cy.getElementById(id);
          n.data({ hot: b.c, hotA: live ? Math.max(0.18, 0.6 * b.s) : 0.2, hotP: 6 + 10 * b.s }); n.addClass("hot"); });
      });

      var seen = S.cySeen; if (!seen) { seen = S.cySeen = {}; arr(S.act && S.act.events).forEach(function (e) { seen[e.key || e.at + e.note] = 1; }); return; }
      var fresh = arr(S.act && S.act.events).filter(function (e) { var k = e.key || e.at + e.note; if (seen[k]) { return false; } seen[k] = 1; return true; });
      fresh.forEach(function (e, i) { S.cyQueue.push({ e: e, at: Date.now() + 120000 * (i + 1) / (fresh.length + 1) }); });
    }




    var ROOT = canopy ? "__trunk" : "__core";
    function hopPath(n) {
      var d = n.data(), ids = [ROOT];
      if (d.cls && cy.getElementById("C:" + d.cls).length) { ids.push("C:" + d.cls); }
      if (d.div && cy.getElementById("D:" + d.div).length) { ids.push("D:" + d.div); }
      if (ids[ids.length - 1] !== n.id()) { ids.push(n.id()); }
      var hops = [];
      for (var i = 1; i < ids.length; i++) { var ed = cy.getElementById(ids[i - 1]).edgesWith(cy.getElementById(ids[i])); if (ed.length) { hops.push(ed); } }
      return hops;
    }
    function pulse(e) {
      var n = nodeOf(e); if (!n || reduce || S.state !== "live") { return; }
      var c = colour(e.actor, e.family), hops = hopPath(n), edges = n.connectedEdges().not("[k = 'branch'], [k = 'spoke']");
      if (e.kind !== "write") { hops = hops.slice().reverse(); }
      var step = 380, lit = cy.collection();
      hops.forEach(function (ed, i) {
        setTimeout(function () {
          if (S.cy !== cy) { return; }
          ed.stop(true, true); ed.data("pc", c); ed.addClass("pulse signal"); lit = lit.union(ed);
          ed.animate({ style: { "line-dash-offset": -48 } }, { duration: step * 1.4 });
        }, i * step);
      });
      var arrive = (e.kind === "write" ? hops.length : 0) * step;
      setTimeout(function () {
        if (S.cy !== cy) { return; }
        n.stop(true, true); edges.stop(true, true);
        edges.data("pc", c); edges.addClass("pulse");
        n.animate({ style: { "underlay-padding": 26, "underlay-opacity": 0.9 } }, { duration: 500 }).animate({ style: { "underlay-padding": 8, "underlay-opacity": 0.5 } }, { duration: 1400 });
      }, arrive);
      setTimeout(function () { if (S.cy === cy) { edges.removeClass("pulse"); lit.removeClass("pulse signal"); lit.style("line-dash-offset", 0); applyGlow(); } }, arrive + hops.length * step + 2200);
    }
    S.cyGlow = applyGlow; applyGlow();
    var me = {}; S.run = me;
    var timer = setInterval(function () {
      if (!box.isConnected || S.run !== me || S.cy !== cy) { clearInterval(timer); return; }
      var now = Date.now(), due = S.cyQueue.filter(function (q) { return q.at <= now; });
      S.cyQueue = S.cyQueue.filter(function (q) { return q.at > now; });
      due.forEach(function (q) { pulse(q.e); });

      if (!due.length && !reduce && S.state === "live" && now - (S.cyIdle || 0) > 6000) { var ev = events(); if (ev.length) { S.cyIdle = now; pulse(ev[(S.cyIdx = ((S.cyIdx || 0) + 1)) % ev.length]); } }
    }, 1000);

    cy.on("mouseover", "node[t != 'tree'][t != 'trunk'][t != 'core']", function (ev) {
      var n = ev.target, es2 = events().filter(function (e) { var m = nodeOf(e); return m && m.id() === n.id(); }), d = n.data();
      n.addClass("hover"); box.style.cursor = "pointer";
      var rp = ev.renderedPosition || n.renderedPosition();
      tip.innerHTML = "<b>" + esc(d.label) + "</b><br>" + esc(d.t) + (d.note && d.note !== d.label ? " · " + esc(d.note) : "") + " · " + esc(n.degree()) + " links<br>" + (es2.length ? esc(es2.length) + " events in 24 h" : "no events in 24 h");
      tip.style.left = (rp.x + 14) + "px"; tip.style.top = (rp.y + 14) + "px"; tip.style.display = "block";
    });
    cy.on("mouseout", "node", function (ev) { ev.target.removeClass("hover"); box.style.cursor = "default"; tip.style.display = "none"; });
    cy.on("tap", "node[t != 'tree'][t != 'trunk'][t != 'core']", function (ev) {
      var n = ev.target, d = n.data(), nb = n.neighborhood("node").not(".tree, .trunk");
      if (opts.onOpen && d.note && d.t !== "card") { cy.batch(function () { graphEls.addClass("faded"); n.closedNeighborhood().removeClass("faded"); }); opts.onOpen(d.note); return; }
      cy.batch(function () { graphEls.addClass("faded"); n.closedNeighborhood().removeClass("faded"); });
      var es2 = events().filter(function (e) { var m = nodeOf(e); return m && m.id() === n.id(); }).reverse();
      ctx.detail({ kind: { "class": "Brain class", division: "Brain division", note: "Brain note", card: "Board card" }[d.t] || "Indexed item", id: d.note || d.id.slice(2), title: d.label,
        stats: [[n.degree(), "links"], [es2.length, "events, 24 h"], [es2.filter(function (e) { return e.kind === "write"; }).length, "writes"]],
        facts: [["Type", d.t], ["Topic", d.topic], ["Division", d.div], ["Last confirmed", d.mod || "not dated"], ["Checks", (n.hasClass("orphan") ? "orphan: nothing links to it. " : "") + (n.hasClass("unconfirmed") ? "unconfirmed: no change in 30+ days." : "") || "ok"]],
        lists: [["Linked to", nb.map(function (m) { return m.data("label") + " (" + m.data("t") + ")"; }).slice(0, 60)]],
        table: es2.length ? { title: "Events, newest first", head: ["Time", "Actor", "Kind", "Note", "Card", "Record"],
          rows: es2.slice(0, 60).map(function (e) { return [String(e.at).replace("T", " ").slice(0, 16), e.actor + (e.family && e.family !== e.actor ? " (" + e.family + ")" : ""), e.kind + (e.outcome ? " " + e.outcome : ""), e.note, e.card, e.record]; }) } : undefined,
        note: "From the live library index (" + esc(BG.generation || "") + ") and BrainDrive/db/access. Click empty space to clear the highlight." });
    });
    cy.on("tap", function (ev) { if (ev.target === cy) { graphEls.removeClass("faded"); } });
    banner.style.display = S.state === "live" ? "none" : "inline-block";
    banner.className = "bb-banner" + (S.state === "nodata" ? " red" : "");
    banner.textContent = S.state === "nodata" ? "No data: access log not written" + (S.err ? " (" + S.err + ")" : "") : "Stale: access log " + ageText(S.feedAge) + " old";
  }
  function actorsBar(el, S) {
    var bar = el.querySelector(".bb-actors"); if (!bar) { return; }
    var acts = (S.act && S.act.actors) || {}, names = Object.keys(acts).sort();
    bar.innerHTML = '<button type="button" data-a=""' + (S.actor ? "" : ' class="on"') + ">All actors</button>" + names.map(function (n) {
      var a = acts[n]; return '<button type="button" data-a="' + esc(n) + '"' + (S.actor === n ? ' class="on"' : "") + '><i style="background:' + colour(n, a.family) + '"></i>' + esc(n) + " " + esc(a.write) + "w " + esc(a.read) + "r</button>";
    }).join("") + (names.length ? "" : '<span class="bb-nd">No events in the last 24 hours</span>');
    if (typeof bar.querySelectorAll !== "function") { return; }
    Array.prototype.forEach.call(bar.querySelectorAll("button"), function (b) { b.onclick = function () { S.actor = b.getAttribute("data-a") || ""; actorsBar(el, S); }; });
  }


  if (typeof window !== "undefined") window.ConucoBrainGraph = { load: loadCy, html: graphHtmlCy, start: startCy, actorsBar: actorsBar, age: age, MAX_AGE: MAX_AGE };
  ConucoWidgets.register("brain-board", {
    render: function (el, data, ctx) {
      var key = (ctx && ctx.page) || "brain", S = ST[key] = ST[key] || { pos: {}, actor: "" };
      var b = data.brain_board || {}, act = data.brain_activity, bi = data.brain_index, kn = data.knowledge;


      function fresh(t, max) { var a = fileAge(t && t.at); return (t && t.at) + ":" + (a == null ? "u" : a > max ? "s" : "f"); }
      var sig = JSON.stringify([b.at, fresh(b.today, 129600), fresh(b.gaps, 691200), bi && bi.generation, kn && kn.total_kb, kn && kn.areas && kn.areas.length, data.brain_graph && data.brain_graph.generation, !!(data.brain_graph && data.brain_graph.ok)]);

      if (!act || act.state !== "ok") { S.state = "nodata"; S.err = act && act.error ? String(act.error).slice(0, 80) : ""; }
      else { S.feedAge = age(act.written_at); S.state = S.feedAge == null || S.feedAge > MAX_AGE ? "stale" : "live"; }
      S.act = act;
      if (S.sig === sig && S.tree && el.querySelector(".bb-tree")) { actorsBar(el, S); try { S.tree.update(); } catch (e) { /* tree gone */ } return; }
      if (S.sig === sig && S.cy && S.cyGlow && el.querySelector(".bb-cy")) { actorsBar(el, S); try { S.cyGlow(); } catch (e) { /* graph gone */ } var bn0 = el.querySelector(".bb-banner"); if (bn0) { bn0.style.display = S.state === "live" ? "none" : "inline-block"; bn0.textContent = S.state === "nodata" ? "No data: access log not written" : "Stale: access log " + ageText(S.feedAge) + " old"; } return; }
      if (S.sig === sig && el.querySelector(".bb-cv")) { actorsBar(el, S); var bn = el.querySelector(".bb-banner"); if (bn) { bn.style.display = S.state === "live" ? "none" : "inline-block"; bn.textContent = S.state === "nodata" ? "No data: access log not written" : "Stale: access log " + ageText(S.feedAge) + " old"; } return; }
      S.sig = sig;
      S.kn = kn; S.bi = bi && bi.ok !== false ? bi : null; S.areaOf = areaMap(kn, S.bi);
      if (S.cy) { try { S.cy.destroy(); } catch (e) { /* gone */ } S.cy = null; }
      if (S.tree) { try { S.tree.destroy(); } catch (e) { /* gone */ } S.tree = null; }


      var top = ctx && ctx.compact ? "" : '<div class="bb-top">' + ring(arr(b.layers), ctx) + panels(b) + "</div>";
      S.bg = data.brain_graph && data.brain_graph.ok ? data.brain_graph : null;

      function flat(why) {
        el.innerHTML = top + graphHtml(act); actorsBar(el, S); startGraph(el, S, ctx);
        var n = el.querySelector(".bb-note"); if (n && typeof n.insertAdjacentHTML === "function") { n.insertAdjacentHTML("afterbegin", '<span class="bb-nd">Live graph not available (' + esc(why) + '), showing the flat canopy. </span>'); }
      }
      if (!S.bg) { flat(data.brain_graph && data.brain_graph.error ? data.brain_graph.error : "brain graph feed missing"); }
      else {

        var cyPath = function () { el.innerHTML = top + graphHtmlCy(act); actorsBar(el, S);
          loadCy().then(function (cytoscape) { if (S.sig === sig) { startCy(el, S, ctx, cytoscape); } }).catch(function (e) { if (S.sig === sig) { flat(e.message); } }); };
        el.innerHTML = top + '<div class="bb-gwrap bb-treew" style="height:760px"></div>';   // shown while tree.js loads
        loadTree().then(function (TR) {
          if (S.sig !== sig) { return; }
          el.innerHTML = top + TR.html() + '<div class="bb-actors"></div>' + treeNote(act); actorsBar(el, S);
          S.tree = TR.start(el, S, ctx, {});
          var bar = el.querySelector(".bb-actors"); if (bar) { bar.addEventListener("click", function () { setTimeout(function () { if (S.tree) { S.tree.update(); } }, 0); }); }
        }).catch(function (e) { if (S.sig === sig) { if (typeof console !== "undefined") { console.warn("Brain tree fell back:", e && e.message); } cyPath(); } });
      }
    }
  });
})();
