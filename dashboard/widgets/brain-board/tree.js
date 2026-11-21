










(function () {
  if (typeof window === "undefined") { return; }
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var ACOL = { Claude: "#ff9d4d", Librarian: "#4FD16B", ChatGPT: "#cfd6e4", Gemini: "#5CD6FF", Cursor: "#B39DFF", Alpha: "#FFD166" };
  var SPARE = ["#FF6B6B", "#C6F26B", "#3DDC97", "#FF8C42", "#7FE08A"];


  var ROOTS = [{ name: "DataDrive", fx: 0.08, fy: 0.95 }, { name: "BrainDrive", fx: 0.29, fy: 0.93 }, { name: "Sources", fx: 0.5, fy: 0.97 },
    { name: "Alpha", fx: 0.71, fy: 0.93 }, { name: "Beta", fx: 0.92, fy: 0.95 }];
  var ROOTCOL = "#e8b85a";
  var TW = 1000, TH = Math.round(1000 * 793 / 900);



  function model(BG) {
    var CS = 1;
    var CR = { cx: 500, cy: TH * 0.37, rw: TW * 0.5, rh: TH * 0.35, cut: TH * 0.62 };
    var FORK = { x: 500, y: TH * 0.55 }, BASE = { x: 500, y: TH * 0.8 };
    var seed = 20261110, rnd = function () { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
    var gauss = function () { return (rnd() + rnd() + rnd() - 1.5) / 1.5; };
    function inBrain(x, y) {
      if (y > CR.cut) { return false; }
      var ny = (y - CR.cy) / CR.rh, widen = 1 + Math.max(0, -ny) * 0.15, lx = CR.cx - CR.rw * 0.32, rx = CR.cx + CR.rw * 0.32, wr = CR.rw * 0.72 * widen;
      return Math.pow((x - lx) / wr, 2) + ny * ny <= 1 || Math.pow((x - rx) / wr, 2) + ny * ny <= 1;
    }


    var nC = Math.max(1, arr(BG.classes).length);
    var classes = arr(BG.classes).map(function (c, i) { return { id: String(c.id), name: String(c.name || c.id), i: i, divs: [], leaves: [], col: "hsl(" + ((18 + i * 300 / nC) % 360) + ",80%,60%)" }; });
    var cById = {}, dById = {}, leafById = {}, leaves = [], adj = {};
    classes.forEach(function (c) { cById[c.id] = c; });
    arr(BG.nodes).forEach(function (n) { if (n.t === "division" && cById[n.cls]) { var d = { id: String(n.id).slice(2), name: String(n.label || ""), c: cById[n.cls], leaves: [] }; dById[d.id] = d; cById[n.cls].divs.push(d); } });
    var parent = {};
    arr(BG.edges).forEach(function (e) {
      if (e.k === "filed") { parent[e.t] = e.s; }
      else { (adj[e.s] = adj[e.s] || []).push(e.t); (adj[e.t] = adj[e.t] || []).push(e.s); }
    });
    function addLeaf(n, c, d) { var L = { n: n, c: c, d: d, t: n.t, ph: rnd() * 6.28, hot: 0, hotCol: "#fff" }; leaves.push(L); leafById[n.id] = L; c.leaves.push(L); if (d) { d.leaves.push(L); } return L; }
    var later = [];
    arr(BG.nodes).forEach(function (n) {
      if (n.t === "class" || n.t === "division") { return; }
      var p = String(parent[n.id] || (n.div ? "D:" + n.div : n.cls ? "C:" + n.cls : "")), d = null, c = null;
      if (p.indexOf("D:") === 0) { d = dById[p.slice(2)]; c = d && d.c; } else if (p.indexOf("C:") === 0) { c = cById[p.slice(2)]; }
      if (!c && n.cls) { c = cById[n.cls]; }
      if (!c) { later.push(n); return; }
      if (!d && c.divs.length) { d = c.divs[Math.floor(rnd() * c.divs.length)]; }
      addLeaf(n, c, d);
    });
    later.forEach(function (n) {   // cited board cards hang by the first note that cites them
      var by = null; arr(adj[n.id]).some(function (id) { by = leafById[id]; return !!by; });
      if (by) { addLeaf(n, by.c, by.d).by = by; } else if (classes.length) { addLeaf(n, classes[Math.floor(rnd() * classes.length)], null); }
    });
    var maxN = Math.max.apply(null, classes.map(function (c) { return c.leaves.length; }).concat([1]));
    classes.forEach(function (c, i) {
      var u = (i + 0.5) / classes.length * 2 - 1, up = i % 2 === 0;
      c.ax = CR.cx + u * CR.rw * 0.92; c.ay = CR.cy + (up ? -0.42 : 0.2) * CR.rh * (1 - 0.35 * u * u);
      c.r = (70 + 80 * Math.sqrt(c.leaves.length / maxN)) * CS;
      c.mid = { x: (FORK.x + c.ax) / 2 + (c.ax - FORK.x) * 0.1, y: Math.min(FORK.y, c.ay) - 20 };
      c.divs.forEach(function (d, j) {
        var th = j * 2.399, rr = c.r * 0.95 * Math.sqrt((j + 0.5) / c.divs.length);
        d.x = c.ax + Math.cos(th) * rr; d.y = c.ay + Math.sin(th) * rr * 0.8; d.r = (16 + 3.4 * Math.sqrt(d.leaves.length)) * CS;
        if (!inBrain(d.x, d.y)) { d.x = c.ax + (d.x - c.ax) * 0.4; d.y = c.ay + (d.y - c.ay) * 0.4; }
      });
      c.leaves.forEach(function (L) {
        var ox = L.by && L.by.x != null ? L.by.x : L.d ? L.d.x : c.ax, oy = L.by && L.by.y != null ? L.by.y : L.d ? L.d.y : c.ay, sg = L.by ? 9 : L.d ? L.d.r : c.r * 0.5, x, y, k = 0;
        do { x = ox + gauss() * sg * 1.5; y = oy + gauss() * sg * 1.3; k++; } while (!inBrain(x, y) && k < 30);
        if (!inBrain(x, y)) { x = c.ax + gauss() * 12; y = Math.min(c.ay, CR.cut - 6); }
        L.x = x; L.y = y;
      });
    });
    var now0 = Date.now();
    leaves.forEach(function (L) {
      var age = L.n.mod ? (now0 - new Date(L.n.mod).getTime()) / 86400000 : null;
      L.old = L.t === "note" && (age == null || isNaN(age) || age > 30);   // unconfirmed: no change in 30+ days
      L.sz = L.t === "note" ? 3.3 : L.t === "card" ? 1.7 : L.t === "source" ? 2.2 : 1.6;
      L.al = L.t === "note" ? (L.old ? 0.6 : 1) : L.t === "source" ? 0.7 : L.t === "card" ? 0.8 : 0.42;
    });
    var leafByNote = {}; leaves.forEach(function (L) { leafByNote[L.n.note || String(L.n.id).replace(/^[A-Z]:/, "")] = L; });
    return { TW: TW, TH: TH, CR: CR, FORK: FORK, BASE: BASE, inBrain: inBrain, rnd: rnd, gauss: gauss, classes: classes, cById: cById, dById: dById, leafById: leafById, leaves: leaves, adj: adj, leafByNote: leafByNote };
  }

  function html() {
    return '<div class="bb-gwrap bb-treew"><canvas class="bb-tree" aria-label="The Conuco tree: the Brain is its canopy, one light per filed item"></canvas>' +
      '<div class="bt-info"></div><div class="bb-tip"></div><span class="bb-banner"></span>' +
      '<span class="bb-hint">Hover a light · click a section to walk in · click a light for its card · Ctrl or Cmd + scroll to zoom · click the sky to reset</span><div class="bt-chips"></div></div>';
  }

  function start(host, S, ctx, opts) {
    opts = opts || {};
    var cv = host.querySelector(".bb-tree"), tip = host.querySelector(".bb-tip"), info = host.querySelector(".bt-info"), chips = host.querySelector(".bt-chips"), banner = host.querySelector(".bb-banner");
    if (!cv || typeof cv.getContext !== "function") { throw new Error("no canvas"); }
    var cx = cv.getContext("2d"), BG = S.bg, alive = true;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var growth = S.kn && S.kn.growth != null ? Math.max(0, Math.min(1, +S.kn.growth)) : 0.5, CS = 1;   /* 1.6.1: the canopy is drawn full size and fills in as the Brain grows (Owner 15:27 ET "Expand the canopy. It will fill in as we grow the brain") */
    var img = new Image(); img.src = opts.art || "/static/logo-trunk-noring.svg"   /* 1.6.1: no ring (Owner 2026-11-10 15:27 ET "Get rid of the circle") */;
    var M = model(BG), CR = M.CR, FORK = M.FORK, BASE = M.BASE, inBrain = M.inBrain, rnd = M.rnd, gauss = M.gauss, classes = M.classes, cById = M.cById, dById = M.dById, leafById = M.leafById, leaves = M.leaves, adj = M.adj, leafByNote = M.leafByNote;


    var roots = [], rootBy = {};
    function buildRoots() {
      roots = ROOTS.map(function (r) { return { name: r.name, col: ROOTCOL, x: TW * r.fx, y: TH * r.fy }; });
      rootBy = {}; roots.forEach(function (r) { rootBy[r.name] = r; });
    }
    var spareOf = {}, spareN = 0;
    function acol(actor) { if (ACOL[actor]) { return ACOL[actor]; } if (!spareOf[actor]) { spareOf[actor] = SPARE[spareN++ % SPARE.length]; } return spareOf[actor]; }
    function rootFor(ev, L) {   // which store the event came through
      if (rootBy[ev.actor]) { return rootBy[ev.actor]; }                                  // Alpha and Beta feed from their own roots
      if (L && L.t === "source") { return rootBy["Sources"]; }                     // a source comes up from Conuco Sources
      if (ev.kind !== "write" && ev.card) { return rootBy["DataDrive"]; }                   // a board card citing a note: the board lives in DataDrive
      return rootBy["BrainDrive"];                                                     // merges and everything else: the Brain share
    }
    function events() { return arr(S.act && S.act.events).filter(function (e) { return !S.actor || e.actor === S.actor; }); }
    function glow() {
      buildRoots(); leaves.forEach(function (L) { if (L.hot <= 1) { L.hot = 0; } });
      events().forEach(function (e) { var L = leafByNote[e.note]; if (L && L.hot < 1) { L.hot = e.kind === "write" ? 1 : 0.6; L.hotCol = acol(e.actor); } });
      if (banner) {
        banner.style.display = S.state === "live" ? "none" : "inline-block"; banner.className = "bb-banner" + (S.state === "nodata" ? " red" : "");
        banner.textContent = S.state === "nodata" ? "No data: access log not written" : "Stale: access log is old, signals paused";
      }
      panel();
    }


    var spr = {};
    function sprite(col, soft) {
      var key = col + (soft ? "s" : ""); if (spr[key]) { return spr[key]; }
      var c = document.createElement("canvas"); c.width = c.height = 64; var g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      gr.addColorStop(0, soft ? col : "#fff"); gr.addColorStop(soft ? 0.3 : 0.22, col); gr.addColorStop(1, col); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
      g.globalCompositeOperation = "destination-in"; var m = g.createRadialGradient(32, 32, 0, 32, 32, 32); m.addColorStop(0, "rgba(0,0,0,1)"); m.addColorStop(0.3, "rgba(0,0,0,.8)"); m.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = m; g.fillRect(0, 0, 64, 64);
      spr[key] = c; return c;
    }
    var stars = []; for (var si = 0; si < 40; si++) { var sx, sy, k2 = 0; do { sx = 150 + rnd() * 700; sy = 110 + rnd() * 400; k2++; } while (!inBrain(sx, sy) && k2 < 20); stars.push({ x: sx, y: sy, s: 3 + rnd() * 6, ph: rnd() * 6.28, gold: rnd() < 0.5 }); }


    var W = 0, H = 0, dpr = 1, HOME = { x: 500, y: TH * 0.5, k: 1 }, V = { x: HOME.x, y: HOME.y, k: 1 }, T = { x: HOME.x, y: HOME.y, k: 1 }, focus = null, hover = null, t0 = performance.now(), drag = null, moved = false;
    function size() { dpr = window.devicePixelRatio || 1; W = cv.clientWidth; H = cv.clientHeight; if (W && H) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); } }
    function base() { return Math.min(W / 1120, H / (TH + 40)); }
    function toWorld(px, py) { var s = base() * V.k; return { x: (px - W / 2) / s + V.x, y: (py - H / 2) / s + V.y }; }
    size();
    var ro = typeof ResizeObserver === "function" ? new ResizeObserver(function () { size(); if (reduce) { draw(performance.now()); } }) : null; if (ro) { ro.observe(cv); }


    function q(p0, p1, p2, t) { var u = 1 - t; return { x: u * u * p0.x + 2 * u * t * p1.x + t * t * p2.x, y: u * u * p0.y + 2 * u * t * p1.y + t * t * p2.y }; }
    var signals = [], seen = {}, queue = [], idx = 0, lastFire = 0;
    function pathFor(L, r) {
      var pts = [], i;
      for (i = 0; i <= 8; i++) { pts.push(q(r, { x: (r.x + BASE.x) / 2, y: r.y - 8 }, BASE, i / 8)); }
      for (i = 1; i <= 6; i++) { pts.push({ x: BASE.x + Math.sin(i * 1.05) * 9, y: BASE.y + (FORK.y - BASE.y) * i / 6 }); }
      for (i = 1; i <= 10; i++) { pts.push(q(FORK, L.c.mid, { x: L.c.ax, y: L.c.ay }, i / 10)); }
      if (L.d) { pts.push({ x: L.d.x, y: L.d.y }); } pts.push({ x: L.x, y: L.y }); return pts;
    }
    function fire(ev) {
      var L = leafByNote[ev.note]; if (!L || !roots.length) { return; }
      var pts = pathFor(L, rootFor(ev, L)); if (ev.kind !== "write") { pts.reverse(); }
      signals.push({ pts: pts, at: performance.now(), dur: 2300, col: acol(ev.actor), L: L, write: ev.kind === "write" });
    }
    function enqueue() {   // new events replay over two minutes; a quiet tree replays the day's events one at a time
      var fresh = events().filter(function (e) { var k = e.key || e.at + e.note; if (seen[k]) { return false; } seen[k] = 1; return true; });
      fresh.forEach(function (e, i) { queue.push({ e: e, at: Date.now() + 120000 * (i + 1) / (fresh.length + 1) }); });
    }
    events().forEach(function (e) { seen[e.key || e.at + e.note] = 1; });
    var timer = setInterval(function () {
      if (!cv.isConnected) { destroy(); return; }
      if (reduce || S.state !== "live" || document.hidden) { return; }
      var now = Date.now(), due = queue.filter(function (x) { return x.at <= now; }); queue = queue.filter(function (x) { return x.at > now; });
      due.forEach(function (x) { fire(x.e); });
      if (!due.length && now - lastFire > 2600) { var ev = events(); if (ev.length) { lastFire = now; fire(ev[idx++ % ev.length]); } }
    }, 700);


    function star(x, y, r, col, al) { cx.globalAlpha = al; cx.fillStyle = col; cx.beginPath(); for (var i = 0; i < 8; i++) { var a = i * Math.PI / 4, rr = i % 2 ? r * 0.28 : r; cx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } cx.closePath(); cx.fill(); }
    function draw(now) {
      if (!alive) { return; }
      if (!cv.isConnected) { destroy(); return; }
      if (!W || !H) { size(); }
      var t = reduce ? 0 : (now - t0) / 1000, s;
      V.x += (T.x - V.x) * 0.1; V.y += (T.y - V.y) * 0.1; V.k += (T.k - V.k) * 0.1;
      cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H);
      s = base() * V.k; cx.translate(W / 2, H / 2); cx.scale(s, s); cx.translate(-V.x, -V.y);
      cx.globalCompositeOperation = "lighter";
      classes.forEach(function (c) { var z = c.r * 1.5 * (1 + 0.04 * Math.sin(t * 0.7 + c.i)); cx.globalAlpha = focus && focus !== c ? 0.05 : 0.2; cx.drawImage(sprite(c.col, 1), c.ax - z, c.ay - z, z * 2, z * 2); });
      cx.globalCompositeOperation = "source-over"; cx.globalAlpha = 1;
      if (img.complete && img.naturalWidth) { cx.drawImage(img, 0, 0, TW, TH); }
      cx.lineCap = "round";
      classes.forEach(function (c) {   // light in the branches: one vein per class from the fork
        var hl = (hover && hover.c === c) || focus === c; cx.strokeStyle = c.col; cx.globalAlpha = focus && focus !== c ? 0.06 : hl ? 0.75 : 0.22; cx.lineWidth = hl ? 2.4 : 1.4;
        cx.beginPath(); cx.moveTo(FORK.x, FORK.y); cx.quadraticCurveTo(c.mid.x, c.mid.y, c.ax, c.ay); cx.stroke();
      });
      var hl = hover && hover.L;
      if (hl) {   // the hovered light's real links: note to note, note to the cards that cite it
        cx.strokeStyle = "#efe6cf"; cx.lineWidth = 0.9 / Math.sqrt(V.k); cx.globalAlpha = 0.8;
        arr(adj[hl.n.id]).forEach(function (id) { var o = leafById[id]; if (o) { cx.beginPath(); cx.moveTo(hl.x, hl.y); cx.lineTo(o.x, o.y); cx.stroke(); } });
      }
      cx.globalCompositeOperation = "lighter";
      leaves.forEach(function (L) {
        var dim = focus && focus !== L.c ? 0.12 : 1, tw = 0.72 + 0.28 * Math.sin(t * 1.5 + L.ph), z = L.sz * (hl === L ? 2.8 : 1) * 2.6;
        cx.globalAlpha = L.al * tw * dim; cx.drawImage(sprite(L.c.col), L.x - z, L.y - z, z * 2, z * 2);
        if (L.hot > 0.02) { var hz = z * (2.2 + L.hot); cx.globalAlpha = Math.min(0.9, 0.45 * L.hot) * dim; cx.drawImage(sprite(L.hotCol), L.x - hz, L.y - hz, hz * 2, hz * 2); if (L.hot > 1) { L.hot = Math.max(1, L.hot * 0.99); } }
      });
      stars.forEach(function (st) { star(st.x, st.y, st.s * (0.8 + 0.3 * Math.sin(t * 1.2 + st.ph)), st.gold ? "#e8b85a" : "#f4f0e2", (focus ? 0.25 : 0.75) * (0.6 + 0.4 * Math.sin(t + st.ph))); });
      roots.forEach(function (r) { var z = 15 + 3 * Math.sin(t * 1.3 + r.x); cx.globalAlpha = 0.75; cx.drawImage(sprite(r.col), r.x - z, r.y - z, z * 2, z * 2); });
      signals = signals.filter(function (sg) { return now - sg.at < sg.dur + 600; });
      signals.forEach(function (sg) {
        var u = (now - sg.at) / sg.dur, n = sg.pts.length - 1;
        for (var j = 0; j < 18; j++) {
          var uu = u - j * 0.011; if (uu < 0 || uu > 1) { continue; }
          var f = uu * n, a = sg.pts[Math.floor(f)], b = sg.pts[Math.min(n, Math.floor(f) + 1)], qq = f - Math.floor(f), z = 11 - j * 0.5;
          cx.globalAlpha = 0.95 - j * 0.05; cx.drawImage(sprite(sg.col), a.x + (b.x - a.x) * qq - z, a.y + (b.y - a.y) * qq - z, z * 2, z * 2);
        }
        if (u >= 1 && !sg.done) { sg.done = 1; if (sg.write) { sg.L.hot = 3; sg.L.hotCol = sg.col; } }
      });
      cx.globalCompositeOperation = "source-over"; cx.globalAlpha = 1; cx.textAlign = "center";
      roots.forEach(function (r) { cx.fillStyle = r.col; cx.font = "600 11px ui-monospace,monospace"; cx.fillText(r.name, r.x, r.y + 26); });
      cx.globalAlpha = 1;
      classes.forEach(function (c) {   // the ten main sections are always named on the crown (Owner 15:15 ET "These are the main Sections")
        var on = focus === c || (hover && hover.c === c); if (focus && !on) { return; }
        var ly = c.ay - (c.i % 2 === 0 ? c.r * 0.62 + 8 : -c.r * 0.5 - 16), txt = c.id + " " + c.name;
        cx.font = "600 " + ((on ? 13 : 10.5) / Math.sqrt(V.k)) + "px system-ui"; cx.lineWidth = 3 / Math.sqrt(V.k); cx.strokeStyle = "rgba(14,16,31,.85)"; cx.globalAlpha = on ? 1 : 0.9;
        cx.strokeText(txt, c.ax, ly); cx.fillStyle = on ? "#fff" : c.col; cx.fillText(txt, c.ax, ly);
      });
      cx.globalAlpha = 1;
      if (focus) { cx.font = (8.5 / Math.sqrt(V.k)) + "px system-ui"; cx.fillStyle = "rgba(240,238,230,.85)"; focus.divs.forEach(function (d) { if (d.leaves.length) { cx.fillText(d.name, d.x, d.y - d.r - 2); } }); }
      if (!reduce) { raf = requestAnimationFrame(draw); }
    }
    var raf = 0;


    function at(ev) { var rc = cv.getBoundingClientRect(); return toWorld(ev.clientX - rc.left, ev.clientY - rc.top); }
    function pick(ev) {
      var w = at(ev), best = null, bd = 8 / Math.sqrt(V.k);
      leaves.forEach(function (L) { if (focus && focus !== L.c) { return; } var d = Math.hypot(L.x - w.x, L.y - w.y); if (d < bd) { bd = d; best = { L: L, c: L.c }; } });
      if (!best && inBrain(w.x, w.y)) { var cd = 1e9; classes.forEach(function (c) { var d = Math.hypot(c.ax - w.x, c.ay - w.y) / c.r; if (d < cd) { cd = d; best = { c: c }; } }); }
      return best;
    }
    function setFocus(c, quiet) {
      focus = c; T = c ? { x: c.ax, y: c.ay, k: Math.min(3.2, 300 / c.r) } : { x: HOME.x, y: HOME.y, k: 1 };
      panel(); if (chips) { Array.prototype.forEach.call(chips.children, function (b) { b.className = c && b.getAttribute("data-c") === c.id ? "on" : ""; }); }
      if (reduce || quiet) { V.x = T.x; V.y = T.y; V.k = T.k; if (reduce) { draw(performance.now()); } }
      if (opts.onFocus && !quiet) { opts.onFocus(c ? c.id : null); }   // 1.6.4: the host (Brain catalog) follows the section in focus
    }
    cv.onmousedown = function (ev) { drag = { x: ev.clientX, y: ev.clientY, vx: T.x, vy: T.y }; moved = false; };
    cv.onmousemove = function (ev) {
      if (drag) {
        var s = base() * V.k, dx = ev.clientX - drag.x, dy = ev.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 4) { moved = true; }
        if (moved) { T.x = V.x = drag.vx - dx / s; T.y = V.y = drag.vy - dy / s; if (reduce) { draw(performance.now()); } return; }
      }
      hover = pick(ev);
      if (hover && hover.L) { var n = hover.L.n, ln = arr(adj[n.id]).length;
        tip.innerHTML = '<b style="color:' + hover.c.col + '">' + esc(n.label || n.id) + "</b><br>" + esc(n.t) + " · " + esc(hover.c.name) + (hover.L.d ? " / " + esc(hover.L.d.name) : "") + (n.mod ? " · " + esc(n.mod) : "") + (ln ? "<br>" + ln + " link" + (ln > 1 ? "s" : "") : "") + (hover.L.old ? "<br>unconfirmed: no change in 30+ days" : ""); }
      else if (hover) { tip.innerHTML = '<b style="color:' + hover.c.col + '">' + esc(hover.c.name) + "</b><br>" + hover.c.leaves.length + " items · click to walk in"; }
      var rc = cv.getBoundingClientRect(); tip.style.display = hover ? "block" : "none"; tip.style.left = Math.min(W - 290, ev.clientX - rc.left + 14) + "px"; tip.style.top = (ev.clientY - rc.top + 14) + "px"; cv.style.cursor = hover ? "pointer" : "grab";
      if (reduce) { draw(performance.now()); }
    };
    cv.onmouseup = function () { drag = null; };
    cv.onmouseleave = function () { drag = null; hover = null; tip.style.display = "none"; };
    cv.onwheel = function (ev) { if (!ev.ctrlKey && !ev.metaKey) { return; }   /* 1.6.5: plain scrolling moves the page; zoom needs Ctrl or Cmd (or a pinch), so scrolling past the tree never shifts it */
      ev.preventDefault(); var w = at(ev), k = Math.max(0.8, Math.min(6, T.k * (ev.deltaY < 0 ? 1.15 : 1 / 1.15))), f = 1 - T.k / k; T.x += (w.x - T.x) * f; T.y += (w.y - T.y) * f; T.k = k; if (reduce) { V.x = T.x; V.y = T.y; V.k = k; draw(performance.now()); } };
    cv.onclick = function (ev) {
      if (moved) { moved = false; return; }
      var p = pick(ev); if (!p) { setFocus(null); V.x = V.x; return; }
      if (p.L && (focus === p.c || V.k > 1.6)) { openLeaf(p.L); return; }
      setFocus(p.c);
    };
    function openLeaf(L) {
      var n = L.n, id = n.note || String(n.id).replace(/^[A-Z]:/, "");
      if (opts.onOpen && n.note && n.t !== "card") { opts.onOpen(n.note); return; }
      if (!ctx || typeof ctx.detail !== "function") { return; }
      var es = events().filter(function (e) { return leafByNote[e.note] === L; }).reverse();
      ctx.detail({ kind: { note: "Brain note", source: "Brain source", inbox: "Inbox item", card: "Board card" }[n.t] || "Indexed item", id: id, title: n.label || id,
        stats: [[arr(adj[n.id]).length, "links"], [es.length, "events, 24 h"], [es.filter(function (e) { return e.kind === "write"; }).length, "writes"]],
        facts: [["Type", n.t], ["Class", L.c.id + " " + L.c.name], ["Division", L.d ? L.d.name : ""], ["Topic", n.topic], ["Last confirmed", n.mod || "not dated"], ["Check", L.old ? "unconfirmed: no change in 30+ days" : "ok"]],
        lists: [["Linked to", arr(adj[n.id]).map(function (x) { var o = leafById[x]; return o ? (o.n.label || x) + " (" + o.t + ")" : null; }).filter(Boolean).slice(0, 60)]],
        table: es.length ? { title: "Events, newest first", head: ["Time", "Actor", "Kind", "Card", "Record"], rows: es.slice(0, 60).map(function (e) { return [String(e.at).replace("T", " ").slice(0, 16), e.actor, e.kind + (e.outcome ? " " + e.outcome : ""), e.card, e.record]; }) } : undefined,
        note: "From the live library index (" + (BG.generation || "") + ") and BrainDrive/db/access." });
    }
    function count(a, t) { return a.filter(function (L) { return L.t === t; }).length; }
    function panel() {
      if (!info) { return; }
      var set = focus ? focus.leaves : leaves, hot = set.filter(function (L) { return L.hot; }).length;
      info.innerHTML = "<h4>" + (focus ? esc(focus.id + " " + focus.name) : "The Brain is the canopy") + '</h4><span class="n">' + set.length + "</span> lights<br>" +
        count(set, "note") + " notes · " + count(set, "source") + " sources · " + count(set, "inbox") + " inbox · " + count(set, "card") + " cards<br>" + hot + " touched in 24 h · canopy " + Math.round(growth * 100) + "% filled";
    }
    if (chips) {
      chips.innerHTML = classes.map(function (c) { return '<button type="button" data-c="' + esc(c.id) + '"><i style="background:' + c.col + '"></i>' + esc(c.name) + " " + c.leaves.length + "</button>"; }).join("");
      Array.prototype.forEach.call(chips.children, function (b) { b.onclick = function () { var c = cById[b.getAttribute("data-c")]; setFocus(focus === c ? null : c); }; });
    }
    function destroy() { alive = false; clearInterval(timer); if (raf && typeof cancelAnimationFrame === "function") { cancelAnimationFrame(raf); } if (ro) { ro.disconnect(); } }
    img.onload = function () { if (alive && reduce) { draw(performance.now()); } };
    glow(); if (opts.focus && cById[opts.focus]) { setFocus(cById[opts.focus], true); }
    raf = requestAnimationFrame(draw);
    return { update: function () { glow(); enqueue(); if (reduce) { draw(performance.now()); } }, destroy: destroy, counts: function () { return { leaves: leaves.length, classes: classes.length, roots: roots.length }; } };
  }
  window.ConucoBrainTree = { html: html, start: start, model: model };
})();
