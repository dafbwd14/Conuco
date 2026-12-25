





























(function () {
  if (typeof window === "undefined") { return; }
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var ACOL = { Claude: "#ff9d4d", Librarian: "#4FD16B", ChatGPT: "#cfd6e4", Gemini: "#5CD6FF", Cursor: "#B39DFF", Alpha: "#FFD166" };
  var SPARE = ["#FF6B6B", "#C6F26B", "#3DDC97", "#FF8C42", "#7FE08A"];


  var ROOTS = [{ name: "DataDrive", fx: 0.105, fy: 0.845, col: "#5b9dff", jx: 0.335 }, { name: "BrainDrive", fx: 0.245, fy: 0.905, col: "#5b9dff", jx: 0.335 },
    { name: "Sources", fx: 0.498, fy: 0.94, col: "#f0b860", jx: 0.498 }, { name: "Alpha", fx: 0.755, fy: 0.9, col: "#4fd982", jx: 0.66 }, { name: "Beta", fx: 0.885, fy: 0.845, col: "#4fd982", jx: 0.66 }];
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
    arr(BG.nodes).forEach(function (n) { var c0 = n.t === "class" ? cById[String(n.id).slice(2)] : null; if (c0) { c0.notes = +n.notes || 0; c0.sources = +n.sources || 0; c0.tot = c0.notes + c0.sources; c0.cards = n.cards && typeof n.cards === "object" ? (+n.cards.draft || 0) + (+n.cards.parked || 0) + (+n.cards.other || 0) : null; } });   // 1.57.0: true totals from the index, not a count of the lights drawn
    arr(BG.nodes).forEach(function (n) { if (n.t === "division" && cById[n.cls]) { var d = { id: String(n.id).slice(2), name: String(n.label || ""), c: cById[n.cls], leaves: [], tot: (+n.notes || 0) + (+n.sources || 0) }; dById[d.id] = d; cById[n.cls].divs.push(d); } });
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


  var LH = 563, ART = "/static/brain-tree-light.webp";


  function totOf(c) { return Math.max(c.tot || 0, c.leaves.length); }   // a class shows its true total; the lights are a sample
  function cardsOf(c) { return c.cards == null ? "" : " · " + c.cards.toLocaleString("en-US") + " cards"; }
  var GROUPS = [{ name: "Technology", from: 138, to: 238, ids: ["300", "100", "200"] }, { name: "Work", from: 250, to: 326, ids: ["800", "500", "600", "000"] }, { name: "Life and learning", from: 338, to: 387, ids: ["900", "400", "700"] }];
  function hue(h, k) {   // a bright colour as #rrggbb; blue and violet are lifted, because the eye sees them darker. k: 1 lighter, 2 deeper, so subtopics side by side differ
    h = (h % 360 + 360) % 360; var l = (h > 205 && h < 292 ? 0.64 : h > 80 && h < 200 ? 0.5 : 0.58) + [0, 0.1, -0.06][k || 0], a = Math.min(l, 1 - l) * 0.95;
    return "#" + [0, 8, 4].map(function (n) { var q = (n + h / 30) % 12; return ("0" + Math.round(255 * (l - a * Math.max(-1, Math.min(q - 3, 9 - q, 1)))).toString(16)).slice(-2); }).join("");
  }
  function inCrown(x, y) {   // an ellipse with an uneven edge, like the twigs of the art
    var u = (x - 499) / 425, v = (y - 142) / 132, a = Math.atan2(v, u), e = 0.95 + 0.035 * Math.sin(a * 7 + 1) + 0.03 * Math.sin(a * 13 + 2) + 0.02 * Math.sin(a * 29);
    return u * u + v * v <= e * e && Math.hypot(x - 499, (y - 262) * 1.3) > 46;
  }
  function hash(a, b) { var n = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return n - Math.floor(n); }
  function twigs(img) {   // brightness of the art, so lights can sit on its twigs; null when it cannot be read
    try {
      var c = document.createElement("canvas"), w = 1000, g; c.width = w; c.height = LH; g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0, w, LH);
      var d = g.getImageData(0, 0, w, LH).data; return function (x, y) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= w || y >= LH) { return 0; } var i = (y * w + x) * 4; return (d[i] + d[i + 1] + d[i + 2]) * d[i + 3] / 255; };
    } catch (e) { return null; }
  }
  function spots(need, lum) {   // evenly spaced places in the crown, each moved onto the brightest twig close by
    var gap = Math.sqrt(425 * 134 * Math.PI / need) * 0.82, out, tries = 0;
    do {
      var cell = gap, grid = {}; out = [];
      for (var i = 1, n = need * 9; i < n && out.length < need * 1.15; i++) {
        var x = 74 + 850 * ((i * 0.7548776662) % 1), y = 4 + 272 * ((i * 0.5698402909) % 1), bx, by, b = 0;
        bx = x += 5 * Math.sin(i * 12.9898); by = y += 5 * Math.sin(i * 78.233);
        if (!inCrown(x, y)) { continue; }
        if (lum) { for (var dx = -3; dx <= 3; dx++) { for (var dy = -3; dy <= 3; dy++) { var l = lum(x + dx, y + dy); if (l > b) { b = l; bx = x + dx; by = y + dy; } } } if (b < 60 && i % 7) { continue; } }
        var gx = Math.floor(bx / cell), gy = Math.floor(by / cell), ok = true;
        for (var ix = gx - 1; ok && ix <= gx + 1; ix++) { for (var iy = gy - 1; ok && iy <= gy + 1; iy++) { var q = grid[ix + "," + iy]; for (var k = 0; q && k < q.length; k++) { if (Math.hypot(q[k].x - bx, q[k].y - by) < gap) { ok = false; break; } } } }
        if (ok) { var pt = { x: bx, y: by }; out.push(pt); (grid[gx + "," + gy] = grid[gx + "," + gy] || []).push(pt); }
      }
      gap *= 0.86;
    } while (out.length < need && ++tries < 14);
    while (out.length && out.length < need) { out.push({ x: out[out.length % 997 % out.length].x + (out.length % 7) - 3, y: out[out.length % 997 % out.length].y + (out.length % 5) - 2 }); }
    return out;
  }
  function split(pts, items, set) {   // compact cells: halve the places along their longer side, with the items' weight
    if (!items.length) { return; }
    if (items.length === 1) { set(items[0], pts); return; }
    var tot = 0, acc = 0, i = 0, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; items.forEach(function (it) { tot += it.w; });
    while (i < items.length - 1 && (i === 0 || acc + items[i].w <= tot / 2)) { acc += items[i].w; i++; }
    pts.forEach(function (p) { x0 = Math.min(x0, p.a); x1 = Math.max(x1, p.a); y0 = Math.min(y0, p.r); y1 = Math.max(y1, p.r); });
    var ax = (x1 - x0) * 1.6 > y1 - y0 ? "a" : "r"; pts.sort(function (a, b) { return a[ax] - b[ax]; });
    var cut = Math.round(pts.length * acc / tot); split(pts.slice(0, cut), items.slice(0, i), set); split(pts.slice(cut), items.slice(i), set);
  }
  function middle(a) { var x = 0, y = 0; a.forEach(function (p) { x += p.x; y += p.y; }); return { x: x / (a.length || 1), y: y / (a.length || 1) }; }
  function place(M, img) {
    var F = M.FORK = { x: 499, y: 250 }, tot = 0, at = 0, need = M.leaves.length; M.BASE = { x: 499, y: 424 }; M.TH = LH;
    M.fams = GROUPS.map(function (f) { return { name: f.name, from: f.from, to: f.to, cs: [], w: 0 }; });
    M.classes.forEach(function (c) {   // the area follows the count; the power keeps a small section or subtopic big enough to read
      var k = GROUPS.length - 1; GROUPS.forEach(function (f, i) { if (f.ids.indexOf(c.id) >= 0) { k = i; } }); c.f = M.fams[k]; c.o = GROUPS[k].ids.indexOf(c.id); if (c.o < 0) { c.o = 99 + c.i; }
      c.w = Math.pow(c.leaves.length + 4, 0.65); c.f.cs.push(c); c.f.w += c.w; tot += c.w;
      var loose = c.leaves.filter(function (L) { return !L.d; }); c.cells = c.divs.filter(function (d) { return d.leaves.length; }).map(function (d) { return { d: d, L: d.leaves }; }); if (loose.length) { c.cells.push({ L: loose }); }
      var all = 0; c.cells.forEach(function (q) { q.w = Math.pow(q.L.length + 1, 0.8); all += q.w; }); c.cells.forEach(function (q) { need = Math.max(need, Math.ceil((q.L.length + 2) * 1.05 * all / q.w)); q.part = q.w / all; });
    });
    M.classes.forEach(function (c) { c.cells.forEach(function (q) { need = Math.max(need, Math.ceil((q.L.length + 2) * 1.05 * tot / (c.w * q.part))); }); });

    var pts = spots(need, img ? twigs(img) : null);
    pts.forEach(function (p) { var u = (p.x - F.x) / 425, v = (292 - p.y) / 150, q = Math.hypot(u, v); p.r = q * 250; p.a = (Math.atan2(u, Math.max(0.01, v)) + 0.07 * Math.sin(q * 9 + 1) + 0.03 * Math.sin(q * 23)) * 160; });
    pts.sort(function (a, b) { return a.a - b.a; });
    M.fams.forEach(function (f) {
      var h = f.from, all = 0; f.cs.sort(function (a, b) { return a.o - b.o; }); f.cs.forEach(function (c) { all += Math.sqrt(c.w); });
      f.cs.forEach(function (c) {
        c.pts = pts.slice(Math.round(at / tot * pts.length), Math.round((at + c.w) / tot * pts.length)); at += c.w;
        var wide = (f.to - f.from) * Math.sqrt(c.w) / all, n = c.cells.length; c.col = hue(h + wide / 2);
        c.divs.forEach(function (d) { d.col = c.col; }); c.cells.forEach(function (q, i) { q.col = n > 1 ? hue(Math.max(130, Math.min(388, h + wide * (1.6 * (i + 0.5) / n - 0.3))), i % 3) : c.col; if (q.d) { q.d.col = q.col; } q.L.forEach(function (L) { L.col = q.col; }); });
        h += wide;
      });
    });
    var order = M.classes;
    order.forEach(function (c) {
      var mine = c.pts || [], m = middle(mine); c.pts = null; if (!mine.length) { m = { x: F.x, y: 142 }; } c.ax = m.x; c.ay = m.y;
      var far = 0; mine.forEach(function (p) { far = Math.max(far, Math.hypot(p.x - m.x, p.y - m.y)); }); c.r = far || 40;
      c.mid = { x: F.x + (c.ax - F.x) * 0.42, y: F.y - 42 + (c.ay - F.y) * 0.3 };
      c.divs.forEach(function (d) { d.x = c.ax; d.y = c.ay; d.r = 8; });
      split(mine, c.cells, function (it, cell) {
        it.area = cell.slice(); var o = middle(cell), n = it.L.length, big = 0;
        cell.forEach(function (p) { p.d = Math.hypot(p.x - o.x, p.y - o.y); big = Math.max(big, p.d); });
        cell.forEach(function (p) { p.s = Math.sin(p.x * 127.1 + p.y * 311.7) * 43758.5453 % 1; }); cell.sort(function (a, b) { return a.s - b.s; });   // scattered, not in filing order
        for (var z = 0; z < n; z++) { var p = cell[Math.min(cell.length - 1, Math.floor((z + 0.5) * cell.length / n))] || o; it.L[z].x = p.x; it.L[z].y = p.y; }
        if (it.d) { it.d.x = o.x; it.d.y = o.y; it.d.r = big; }
      });
    });

    M.hubs = []; M.lines = []; M.mist = null; M.art = null; M.leaves.forEach(function (L) { L.hub = 0; L.mid = 0; });   // place() runs again when the art has loaded
    order.forEach(function (c) {
      var deg = function (L) { return (M.adj[L.n.id] || []).length; }, by = c.leaves.slice().sort(function (a, b) { return deg(b) - deg(a) || (a.n.id < b.n.id ? -1 : 1); }), want = Math.min(12, Math.max(2, Math.round(c.leaves.length * 0.03))), got = [];
      by.forEach(function (L) { if (got.length < want && got.every(function (g) { return Math.hypot(g.x - L.x, g.y - L.y) > 34; })) { got.push(L); } });
      got.forEach(function (L, k) { L.hub = 1 - 0.5 * k / got.length; M.hubs.push(L); });

      var mid = [], most = Math.min(60, Math.max(5, Math.round(c.leaves.length * 0.09)));
      by.forEach(function (L) { if (mid.length < most && !L.hub && got.concat(mid).every(function (g) { return Math.hypot(g.x - L.x, g.y - L.y) > 11; })) { mid.push(L); } });
      mid.forEach(function (L) { L.mid = 0.55 + 0.45 * hash(L.x, L.y); });
      var star = got.concat(mid), done = {};
      star.forEach(function (L, i) {
        star.map(function (o, j) { return { o: o, j: j, d: Math.hypot(o.x - L.x, o.y - L.y) }; }).filter(function (q) { return q.j !== i && q.d < 62; }).sort(function (a, b) { return a.d - b.d; }).slice(0, L.hub ? 5 : 2).forEach(function (q) {
          var k = Math.min(i, q.j) + "-" + Math.max(i, q.j); if (!done[k]) { done[k] = 1; M.lines.push([L, q.o, 0.3 * (1 - q.d / 90)]); }
        });
      });
    });
    M.inBrain = inCrown;
    return M;
  }

  function html() {
    var touch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;
    return '<div class="bb-gwrap bb-treew"><canvas class="bb-tree" aria-label="The Conuco tree: the Brain is its canopy, one light per filed item"></canvas>' +
      '<div class="bt-info"></div><div class="bb-tip"></div><span class="bb-banner"></span>' +
      '<button type="button" class="btn bt-enter" hidden>Enter the canopy</button>' +
      '<span class="bb-hint">' + (touch ? "Tap a section to walk in · tap a light for its card · tap the sky to reset" : "Hover a light · click a section to walk in · double-click to enter it in 3D · click a light for its card · Ctrl or Cmd + scroll to zoom · click the sky to reset") + '</span><div class="bt-chips"></div></div>';
  }


  var glOk = null;
  function desk() {
    var mm = window.matchMedia && window.matchMedia("(min-width: 1024px) and (hover: hover) and (pointer: fine)");
    if (!mm || !mm.matches) { return false; }
    if (glOk === null) { try { var c = document.createElement("canvas"); glOk = !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { glOk = false; } }
    return glOk;
  }
  var c3P = null;
  function load3d() {
    if (window.ConucoCanopy3D) { return Promise.resolve(window.ConucoCanopy3D); }
    if (c3P) { return c3P; }
    c3P = new Promise(function (res, rej) {
      var s = document.createElement("script"); s.src = "/widgets/brain-board/canopy3d.js";
      s.onload = function () { if (window.ConucoCanopy3D) { res(window.ConucoCanopy3D); } else { rej(new Error("canopy3d.js did not load")); } };
      s.onerror = function () { rej(new Error("canopy3d.js not served")); }; document.head.appendChild(s);
    }).catch(function (e) { c3P = null; throw e; });
    return c3P;
  }

  function start(host, S, ctx, opts) {
    opts = opts || {};
    var cv = host.querySelector(".bb-tree"), tip = host.querySelector(".bb-tip"), info = host.querySelector(".bt-info"), chips = host.querySelector(".bt-chips"), banner = host.querySelector(".bb-banner");
    if (!cv || typeof cv.getContext !== "function") { throw new Error("no canvas"); }
    var cx = cv.getContext("2d"), BG = S.bg, alive = true;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var growth = S.kn && S.kn.growth != null ? Math.max(0, Math.min(1, +S.kn.growth)) : 0.5, CS = 1;   /* 1.6.1: the canopy is drawn full size and fills in as the Brain grows (Owner 15:27 ET "Expand the canopy. It will fill in as we grow the brain") */
    var img = new Image(), M = place(model(BG), null), FORK = M.FORK, BASE = M.BASE, inBrain = M.inBrain, classes = M.classes, cById = M.cById, leafById = M.leafById, leaves = M.leaves, adj = M.adj, leafByNote = M.leafByNote;


    var roots = [], rootBy = {};
    function buildRoots() {
      roots = ROOTS.map(function (r) { return { name: r.name, col: r.col, x: TW * r.fx, y: LH * r.fy, j: { x: TW * r.jx, y: BASE.y + 1 } }; });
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


    var W = 0, H = 0, dpr = 1, HOME = { x: 500, y: 284, k: 1 }, V = { x: HOME.x, y: HOME.y, k: 1 }, T = { x: HOME.x, y: HOME.y, k: 1 }, focus = null, hover = null, t0 = performance.now(), drag = null, moved = false;
    function size() { dpr = window.devicePixelRatio || 1; W = cv.clientWidth; H = cv.clientHeight; if (W && H) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); } var y = small() ? 300 : 284; if (T.k === 1 && T.y === HOME.y) { T.y = V.y = y; } HOME.y = y; }
    function small() { return W < 700; }   // a phone or a narrow window
    function base() { return small() ? Math.min(W / 890, H / 660) : Math.min(W / 1000, H / 610); }
    function toWorld(px, py) { var s = base() * V.k; return { x: (px - W / 2) / s + V.x, y: (py - H / 2) / s + V.y }; }
    size();
    var ro = typeof ResizeObserver === "function" ? new ResizeObserver(function () { size(); still = null; if (reduce) { draw(performance.now()); } }) : null; if (ro) { ro.observe(cv); }


    function q(p0, p1, p2, t) { var u = 1 - t; return { x: u * u * p0.x + 2 * u * t * p1.x + t * t * p2.x, y: u * u * p0.y + 2 * u * t * p1.y + t * t * p2.y }; }
    var signals = [], seen = {}, queue = [], idx = 0, lastFire = 0;
    function pathFor(L, r) {
      var pts = [], i;
      for (i = 0; i <= 6; i++) { pts.push(q(r, { x: r.x + (r.j.x - r.x) * 0.6, y: r.y - (r.y - r.j.y) * 0.45 }, r.j, i / 6)); }
      if (r.j.x !== BASE.x) { pts.push({ x: (r.j.x + BASE.x) / 2, y: BASE.y }, BASE); }
      for (i = 1; i <= 6; i++) { pts.push({ x: BASE.x + Math.sin(i * 1.05) * 7, y: BASE.y + (FORK.y - BASE.y) * i / 6 }); }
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


    var still = null;   // the parts that do not move, kept as one picture while the view rests
    function dot(g, L, col, z, al) { g.globalAlpha = al; g.drawImage(sprite(col), L.x - z, L.y - z, z * 2, z * 2); }
    function flare(g, L, col, z, al) {   // a bright node: halo and glow in the colour of its section, a small solid core
      dot(g, L, col, z * 3.4, al * 0.42); dot(g, L, col, z * 1.5, al * 0.75);
      g.globalAlpha = Math.min(1, al * 1.1); g.fillStyle = "#fff4dc"; g.beginPath(); g.arc(L.x, L.y, z * 0.42, 0, 6.2832); g.fill();
    }
    function blend() {   // the hues of the areas on a coarse grid, mixed over about 50 units, so one colour runs into the next
      var w = 100, h = 57, n = w * h, f = [0, 1, 2, 3, 4].map(function () { return new Float32Array(n); }), c = document.createElement("canvas"), g = c.getContext("2d"), d, i; c.width = w; c.height = h;
      classes.forEach(function (c0) { c0.cells.forEach(function (k) { var v = parseInt(k.col.slice(1), 16), q = [v >> 16, v >> 8 & 255, v & 255]; (k.area || []).forEach(function (p) { var o = Math.min(h - 1, p.y / 10 | 0) * w + Math.min(w - 1, p.x / 10 | 0); for (var z = 0; z < 3; z++) { f[z][o] += q[z] * q[z]; } f[3][o]++; f[4][o] += Math.min(q[0], q[1], q[2]) / Math.max(q[0], q[1], q[2], 1); }); }); });
      for (i = 0; i < n; i++) { if (f[3][i]) { f[0][i] /= f[3][i]; f[1][i] /= f[3][i]; f[2][i] /= f[3][i]; f[4][i] /= f[3][i]; f[3][i] = 1; } }   // each cell counts once, so a dense area does not push over its edge
      f = f.map(function (a) {
        for (var pass = 0; pass < 4; pass++) { var b = new Float32Array(n), st = pass % 2 ? w : 1; for (var y = 0; y < h; y++) { for (var x = 0; x < w; x++) { for (var r = -2, t = 0; r <= 2; r++) { var u = pass % 2 ? y + r : x + r; if (u >= 0 && u < (pass % 2 ? h : w)) { t += a[y * w + x + r * st]; } } b[y * w + x] = t / 5; } } a = b; }
        return a;
      });
      d = g.createImageData(w, h);
      for (i = 0; i < n; i++) {
        var m = f[3][i]; if (m < 0.004) { continue; } var q = [0, 1, 2].map(function (z) { return Math.sqrt(f[z][i] / m); }), lo = Math.min(q[0], q[1], q[2]), hi = Math.max(q[0], q[1], q[2]), cut = Math.max(0, lo - hi * f[4][i] / m);   // a mix of two hues stays as strong as the two and does not turn grey
        for (var z = 0; z < 3; z++) { d.data[i * 4 + z] = q[z] - cut * (hi - q[z]) / (hi - lo || 1); } d.data[i * 4 + 3] = 255 * Math.min(1, m * 3);
      }
      g.putImageData(d, 0, 0); return c;
    }
    function tint() {   // the art with its twigs in the hue of their section; the colour fades out towards the trunk
      var w = img.naturalWidth, h = img.naturalHeight, a = document.createElement("canvas"), t = document.createElement("canvas"), g = t.getContext("2d"), m;
      t.width = 1000; t.height = LH; a.width = w; a.height = h; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high"; g.drawImage(blend(), 0, 0, 1000, 570);
      g.clearRect(0, 300, 1000, LH - 300); g.clearRect(455, 262, 90, 38);   // never the roots, never the trunk, also when there are few items
      g.globalCompositeOperation = "destination-out"; g.translate(FORK.x, FORK.y + 12); g.scale(1, 0.8); m = g.createRadialGradient(0, 0, 40, 0, 0, 230);
      m.addColorStop(0, "rgba(0,0,0,1)"); m.addColorStop(0.2, "rgba(0,0,0,.86)"); m.addColorStop(0.5, "rgba(0,0,0,.42)"); m.addColorStop(0.8, "rgba(0,0,0,.08)"); m.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = m; g.fillRect(-235, -330, 470, 660);
      g = a.getContext("2d"); g.drawImage(img, 0, 0, w, h);
      try {   // only the twigs take the colour: the sky between them stays as it is
        var px = g.getImageData(0, 0, w, h), d = px.data, k; for (k = 0; k < d.length; k += 4) { d[k + 3] = Math.max(0, Math.min(255, (d[k] + d[k + 1] - 34) * 4)) * d[k + 3] / 255; } g.putImageData(px, 0, 0);
      } catch (e) { return img; }
      g.globalCompositeOperation = "source-in"; g.drawImage(t, 0, 0, w, h); t.width = w; t.height = h; g = t.getContext("2d");
      g.drawImage(img, 0, 0, w, h); g.globalCompositeOperation = "color"; g.drawImage(a, 0, 0);

      g = a.getContext("2d"); g.globalCompositeOperation = "source-in"; g.drawImage(t, 0, 0); g.globalCompositeOperation = "destination-out";
      m = g.createLinearGradient(0, 0, w, 0); [[0, 0], [0.2, 0.1], [0.4, 1], [0.6, 1], [0.78, 0.1], [1, 0]].forEach(function (q) { m.addColorStop(q[0], "rgba(0,0,0," + q[1] + ")"); }); g.fillStyle = m; g.fillRect(0, 0, w, h);
      g = t.getContext("2d"); g.globalCompositeOperation = "lighter"; g.globalAlpha = 0.75; g.drawImage(a, 0, 0); return t;
    }
    function mist() {   // one soft cloud of colour per section, broken up by noise so it reads as a nebula and not as a blob
      var w = 560, h = 210, noise = document.createElement("canvas"), n = noise.getContext("2d"), tot = 0; noise.width = w; noise.height = h;
      [[14, 6, 1], [30, 12, 0.6], [64, 25, 0.45], [130, 50, 0.3]].forEach(function (o, k) {
        var t = document.createElement("canvas"), g = t.getContext("2d"), d, i; t.width = o[0]; t.height = o[1]; d = g.createImageData(o[0], o[1]);
        for (i = 0; i < o[0] * o[1]; i++) { d.data[i * 4] = d.data[i * 4 + 1] = d.data[i * 4 + 2] = 255 * hash(i + 1, k + 3); d.data[i * 4 + 3] = 255; }
        g.putImageData(d, 0, 0); n.imageSmoothingEnabled = true; n.imageSmoothingQuality = "high"; n.globalAlpha = k ? o[2] : 1; n.drawImage(t, 0, 0, w, h);
      });
      var px = n.getImageData(0, 0, w, h), j, v; for (j = 0; j < px.data.length; j += 4) { v = (px.data[j] / 255 - 0.34) / 0.36; v = Math.max(0, Math.min(1, v)); px.data[j + 3] = 255 * (0.1 + 0.9 * v * v * (3 - 2 * v)); } n.putImageData(px, 0, 0);

      n.globalAlpha = 1; n.globalCompositeOperation = "destination-out"; n.scale(0.5, 0.5); n.translate(60, 60);
      var low = n.createLinearGradient(0, 262, 0, 300), stem = n.createRadialGradient(499, 300, 60, 499, 300, 100); [low, stem].forEach(function (q, k) { q.addColorStop(k, "rgba(0,0,0,0)"); q.addColorStop(1 - k, "rgba(0,0,0,1)"); n.fillStyle = q; n.fillRect(-60, k ? 190 : 262, 1120, 200); });
      classes.forEach(function (c) { tot += c.w; });
      M.mist = classes.map(function (c) {
        var t = document.createElement("canvas"), g = t.getContext("2d"), step = Math.max(1, Math.floor(c.leaves.length / 260)), m = Math.ceil(c.leaves.length / step), over = m / (179000 * c.w / tot) * 3500, al = Math.max(0.02, Math.min(0.4, 0.75 / over)), i, L;
        t.width = w; t.height = h; g.scale(0.5, 0.5); g.translate(60, 60); g.globalAlpha = al;
        for (i = 0; i < c.leaves.length; i += step) { L = c.leaves[i]; g.drawImage(sprite(L.col, 1), L.x - 46, L.y - 40, 92, 80); }
        g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = "destination-in"; g.drawImage(noise, 0, 0); return { c: c, cv: t };
      });
    }
    function view(g) { var s = base() * V.k; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.translate(W / 2, H / 2); g.scale(s, s); g.translate(-V.x, -V.y); }
    function scene(g) {
      var zk = 1 / Math.sqrt(V.k); view(g);
      if (img.complete && img.naturalWidth) { if (!M.art) { M.art = tint(); } g.globalAlpha = focus ? 0.5 : 1; g.drawImage(M.art, 0, 0, TW, LH); }
      g.globalCompositeOperation = "lighter"; g.lineCap = "round";
      if (!M.mist) { mist(); }
      M.mist.forEach(function (m) { g.globalAlpha = focus && focus !== m.c ? 0.08 : hover && hover.c === m.c ? 1 : 0.72; g.drawImage(m.cv, -60, -60, 1120, 420); });
      g.lineWidth = 0.42 * zk;
      M.lines.forEach(function (l) { var c = l[0].c; if (focus && focus !== c) { return; } g.globalAlpha = l[2] * (hover && hover.c === c ? 1.8 : 1); g.strokeStyle = l[0].col; g.beginPath(); g.moveTo(l[0].x, l[0].y); g.lineTo(l[1].x, l[1].y); g.stroke(); });
      leaves.forEach(function (L) {   // most lights are fine dust on the twigs, a few are larger: the crown gets depth
        if (L.hub) { return; } var dim = focus && focus !== L.c ? 0.1 : 1, v = hash(L.y, L.x);
        if (L.mid) { dot(g, L, L.col, 4.6 * L.mid * zk, 0.5 * dim); dot(g, L, L.col, 2.3 * L.mid * zk, dim); return; }
        dot(g, L, L.col, (0.75 + 0.95 * v * v * v + L.sz * 0.12) * zk, (0.35 + 0.6 * L.al * v) * dim);
      });
      g.globalCompositeOperation = "source-over"; g.globalAlpha = 1;
    }
    function draw(now) {
      if (!alive) { return; }
      if (paused) { raf = 0; return; }   // 1.11.0: the 3D canopy is open; the flat tree rests
      if (!cv.isConnected) { destroy(); return; }
      if (!W || !H) { size(); }
      var t = reduce ? 0 : (now - t0) / 1000, hl = hover && hover.L, zk;
      V.x += (T.x - V.x) * 0.1; V.y += (T.y - V.y) * 0.1; V.k += (T.k - V.k) * 0.1;
      var rest = Math.abs(T.x - V.x) + Math.abs(T.y - V.y) < 0.05 && Math.abs(T.k - V.k) < 0.0005, key = [W, H, dpr, focus && focus.id, hover && hover.c.id, T.x, T.y, T.k, img.naturalWidth].join();
      if (rest) { V.x = T.x; V.y = T.y; V.k = T.k; }
      zk = 1 / Math.sqrt(V.k);
      cx.setTransform(1, 0, 0, 1, 0, 0); cx.globalAlpha = 1; cx.globalCompositeOperation = "source-over"; cx.clearRect(0, 0, cv.width, cv.height);
      if (rest && W && H) {
        if (!still || still.key !== key) { still = still || document.createElement("canvas"); still.width = cv.width; still.height = cv.height; scene(still.getContext("2d")); still.key = key; }
        cx.drawImage(still, 0, 0);
      } else { scene(cx); }
      view(cx); cx.lineCap = "round";
      if (hl) {   // the hovered light's real links: note to note, note to the cards that cite it
        cx.strokeStyle = "#fff0d2"; cx.lineWidth = 0.9 * zk; cx.globalAlpha = 0.8;
        arr(adj[hl.n.id]).forEach(function (id) { var o = leafById[id]; if (o) { cx.beginPath(); cx.moveTo(hl.x, hl.y); cx.lineTo(o.x, o.y); cx.stroke(); } });
      }
      cx.globalCompositeOperation = "lighter";
      M.hubs.forEach(function (L) { var dim = focus && focus !== L.c ? 0.12 : 1; flare(cx, L, L.col, (2.4 + 2.6 * L.hub) * zk * (0.92 + 0.12 * Math.sin(t * 1.1 + L.ph)), dim * (0.72 + 0.28 * Math.sin(t * 1.3 + L.ph))); });
      leaves.forEach(function (L) {   // touched in 24 hours: a ring of the AI's colour around the light
        if (L.hot <= 0.02) { return; } var dim = focus && focus !== L.c ? 0.1 : 1; dot(cx, L, L.hotCol, (1.6 + 2 * L.hot) * zk, Math.min(0.9, 0.3 * L.hot) * dim * (0.7 + 0.3 * Math.sin(t * 1.6 + L.ph)));
        if (L.hot > 1) { L.hot = Math.max(1, L.hot * 0.99); }
      });
      if (hl) { flare(cx, hl, hl.col, 6 * zk, 1); }
      roots.forEach(function (r) { flare(cx, r, r.col, 3.6 + 0.4 * Math.sin(t * 1.3 + r.x), 0.9); });
      signals = signals.filter(function (sg) { return now - sg.at < sg.dur + 600; });
      signals.forEach(function (sg) {
        var u = (now - sg.at) / sg.dur, n = sg.pts.length - 1;
        for (var j = 0; j < 48; j++) {   // one smooth tail, not a row of beads
          var uu = u - j * 0.0034; if (uu < 0 || uu > 1) { continue; }
          var f = uu * n, a = sg.pts[Math.floor(f)], b = sg.pts[Math.min(n, Math.floor(f) + 1)], qq = f - Math.floor(f), z = j ? 4.2 - j * 0.07 : 6;
          cx.globalAlpha = j ? 0.42 * (1 - j / 48) : 0.95; cx.drawImage(sprite(sg.col), a.x + (b.x - a.x) * qq - z, a.y + (b.y - a.y) * qq - z, z * 2, z * 2);
        }
        if (u >= 1 && !sg.done) { sg.done = 1; if (sg.write) { sg.L.hot = 3; sg.L.hotCol = sg.col; } }
      });
      cx.globalCompositeOperation = "source-over"; cx.globalAlpha = 1; cx.textAlign = "center";
      var px = small() ? 1 / (base() * V.k) : 1; cx.fillStyle = "#e9e2d0"; cx.font = "500 " + (small() ? 10 * px : 11.5) + "px system-ui";
      if (!small() || !focus) { roots.forEach(function (r, i) { cx.fillText(r.name, small() ? Math.max(r.x, 60 + cx.measureText(r.name).width / 2) : r.x, small() ? LH + 16 + (i % 2 ? 13 * px : 0) : LH + 8); }); }
      cx.textAlign = "center";
      if (focus) { divNames(); }
      if (!reduce) { raf = requestAnimationFrame(draw); }
    }
    var raf = 0, paused = !!document.querySelector(".cn3d"), c3 = null;
    function divNames() {   // the divisions of the section in focus, biggest first; a name that would cover another moves down, and one with no room in view is left out (hover names it)
      var u = 1 / (base() * V.k), h = 14 * u, put = []; cx.font = "500 " + 11 * u + "px system-ui"; cx.lineWidth = 3 * u; cx.lineJoin = "round"; cx.strokeStyle = "rgba(0,2,14,.85)";
      focus.divs.filter(function (d) { return d.leaves.length; }).sort(function (a, b) { return b.leaves.length - a.leaves.length; }).forEach(function (d) {
        var w = cx.measureText(d.name).width / 2 + 4 * u, hw = W * u / 2, x = Math.max(V.x - hw + w, Math.min(V.x + hw - w, d.x)), y = d.y, k = 0, hit = function (o) { return Math.abs(o.x - x) < o.w + w && Math.abs(o.y - y) < h; };
        if (w > hw || Math.abs(d.x - V.x) > hw) { return; }
        while (put.some(hit) && k++ < 24) { y += h / 2; }
        if (put.some(hit) || Math.abs(y - V.y) > H * u / 2 - h) { return; }
        put.push({ x: x, y: y, w: w }); cx.strokeText(d.name, x, y); cx.fillStyle = "#fff6e4"; cx.fillText(d.name, x, y);
      });
    }


    function at(ev) { var rc = cv.getBoundingClientRect(); return toWorld(ev.clientX - rc.left, ev.clientY - rc.top); }
    function pick(ev) {
      var w = at(ev), best = null, bd = 8 / Math.sqrt(V.k);
      leaves.forEach(function (L) { if (focus && focus !== L.c) { return; } var d = Math.hypot(L.x - w.x, L.y - w.y); if (d < bd) { bd = d; best = { L: L, c: L.c }; } });
      if (!best && inBrain(w.x, w.y)) { var cd = 1e9; leaves.forEach(function (L) { var d = Math.hypot(L.x - w.x, L.y - w.y); if (d < cd) { cd = d; best = { c: L.c }; } }); }   // the section of the closest light
      return best;
    }
    function setFocus(c, quiet) {
      focus = c; T = c ? { x: c.ax, y: c.ay, k: Math.max(1.3, Math.min(3.2, 230 / c.r)) } : { x: HOME.x, y: HOME.y, k: 1 };
      panel(); if (chips) { rowsOf().forEach(function (b) { var on = !!c && b.getAttribute("data-c") === c.id; b.className = on ? "on" : ""; b.setAttribute("aria-expanded", on); b.nextSibling.hidden = !on; }); }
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
        tip.innerHTML = '<b style="color:' + hover.L.col + '">' + esc(n.label || n.id) + "</b><br>" + esc(n.t) + " · " + esc(hover.c.name) + (hover.L.d ? " / " + esc(hover.L.d.name) : "") + (n.mod ? " · " + esc(n.mod) : "") + (ln ? "<br>" + ln + " link" + (ln > 1 ? "s" : "") : "") + (hover.L.old ? "<br>unconfirmed: no change in 30+ days" : ""); }
      else if (hover) { tip.innerHTML = '<b style="color:' + hover.c.col + '">' + esc(hover.c.name) + "</b><br>" + totOf(hover.c).toLocaleString("en-US") + " notes and sources" + cardsOf(hover.c) + " · click to walk in"; }
      var rc = cv.getBoundingClientRect(); tip.style.display = hover ? "block" : "none"; tip.style.left = Math.min(W - 290, ev.clientX - rc.left + 14) + "px"; tip.style.top = (ev.clientY - rc.top + 14) + "px"; cv.style.cursor = hover ? "pointer" : "grab";
      if (reduce) { draw(performance.now()); }
    };
    cv.onmouseup = function () { drag = null; };
    cv.onmouseleave = function () { drag = null; hover = null; tip.style.display = "none"; if (reduce) { draw(performance.now()); } };
    cv.onwheel = function (ev) { if (!ev.ctrlKey && !ev.metaKey) { return; }   /* 1.6.5: plain scrolling moves the page; zoom needs Ctrl or Cmd (or a pinch), so scrolling past the tree never shifts it */
      ev.preventDefault(); var w = at(ev), k = Math.max(0.8, Math.min(6, T.k * (ev.deltaY < 0 ? 1.15 : 1 / 1.15))), f = 1 - T.k / k; T.x += (w.x - T.x) * f; T.y += (w.y - T.y) * f; T.k = k; if (reduce) { V.x = T.x; V.y = T.y; V.k = k; draw(performance.now()); } };
    cv.onclick = function (ev) {
      if (moved) { moved = false; return; }
      if (ev.detail > 1) { return; }   // 1.11.1: the second click of a double-click enters the 3D view (ondblclick), it does not also act here
      var p = pick(ev); if (!p) { setFocus(null); V.x = V.x; return; }
      if (p.L && (focus === p.c || V.k > 1.6)) {
        if (enter && desk()) { clearTimeout(clickT); clickT = setTimeout(function () { if (alive && !paused) { openLeaf(p.L); } }, 260); } else { openLeaf(p.L); }
        return;
      }
      setFocus(p.c);
    };
    var clickT = 0;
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
    function count(a, t) { return a.filter(function (L) { return L.t === t; }).length.toLocaleString("en-US"); }
    function panel() {
      if (!info) { return; }
      var set = focus ? focus.leaves : leaves, hot = set.filter(function (L) { return L.hot; }).length;
      info.innerHTML = "<h4>" + (focus ? esc(focus.id + " " + focus.name) : "The Brain is the canopy") + '</h4><span class="n">' + set.length.toLocaleString("en-US") + "</span> lights: " + (set.length - set.filter(function (L) { return L.t === "card"; }).length).toLocaleString("en-US") + " items in the index" + (+count(set, "card").replace(/,/g, "") ? " and " + count(set, "card") + " board cards they cite" : "") + "<br>" +
        count(set, "note") + " notes · " + count(set, "source") + " sources<br>" + count(set, "inbox") + " inbox · " + count(set, "card") + " cards<br>" + hot.toLocaleString("en-US") + " touched in 24 h · canopy " + Math.round(growth * 100) + "% filled";
    }
    if (chips) {   // the legend: group, section, and the subtopics of the section in focus. The swatch runs through the colours of the subtopics. Point at a row to light its area, click to walk in
      chips.innerHTML = M.fams.map(function (f) {
        var n = 0; f.cs.forEach(function (c) { n += totOf(c); }); if (!f.cs.length) { return ""; }
        return '<div class="bt-fam"><h5>' + esc(f.name) + "<span>" + n.toLocaleString("en-US") + "</span></h5>" + f.cs.slice().sort(function (a, b) { return totOf(b) - totOf(a) || a.i - b.i; }).map(function (c) {
          var cs = c.cells.map(function (q) { return q.col; }), bar = cs.length > 1 ? "linear-gradient(90deg," + cs.join() + ")" : c.col;
          return '<button type="button" aria-expanded="false" data-c="' + esc(c.id) + '"><i style="background:' + bar + '"></i><b>' + esc(c.name) + "</b><span>" + totOf(c).toLocaleString("en-US") + (c.cards == null ? "" : " + " + c.cards.toLocaleString("en-US") + " cards") + '</span></button><div class="bt-sub" hidden>' +
            c.cells.filter(function (q) { return q.d; }).sort(function (a, b) { return b.L.length - a.L.length; }).map(function (q) { return '<div><i style="background:' + q.col + '"></i><b>' + esc(q.d.name) + "</b><span>" + Math.max(q.d.tot || 0, q.L.length).toLocaleString("en-US") + "</span></div>"; }).join("") + "</div>"; }).join("") + "</div>";
      }).join("");
      rowsOf().forEach(function (b) {
        var c = cById[b.getAttribute("data-c")], show = function (h) { hover = h; if (reduce) { draw(performance.now()); } };
        b.onclick = function () { setFocus(focus === c ? null : c); }; b.onmouseenter = b.onfocus = function () { show({ c: c }); }; b.onmouseleave = b.onblur = function () { show(null); };
      });
    }
    function rowsOf() { return Array.prototype.slice.call(chips.querySelectorAll("button")); }

    var enter = host.querySelector(".bt-enter");
    function showEnter() { if (enter) { enter.hidden = !desk(); } }
    showEnter();
    var mqE = window.matchMedia && window.matchMedia("(min-width: 1024px) and (hover: hover) and (pointer: fine)");
    if (mqE && mqE.addEventListener) { mqE.addEventListener("change", showEnter); }
    function onC3(ev) { if (ev && ev.detail && ev.detail.open === false && paused && !c3) { resume(); } }   // the 3D view a previous tree opened has closed
    document.addEventListener("conuco-canopy3d", onC3);
    function resume() { paused = false; if (enter) { enter.disabled = false; } if (!alive) { return; } if (reduce) { draw(performance.now()); } else if (!raf) { raf = requestAnimationFrame(draw); } }
    if (enter) {
      enter.onclick = function () { go3d(null, null); };
    }

    function where() {
      if (focus) { return focus; }
      if (V.k < 1.25) { return null; }
      var best = null, bd = 1e9; classes.forEach(function (c) { if (!c.leaves.length) { return; } var d = Math.hypot(c.ax - V.x, c.ay - V.y); if (d < bd) { bd = d; best = c; } }); return best;
    }
    function go3d(c, L) {
      if (!enter || paused || !desk()) { return; }
      clearTimeout(clickT); enter.disabled = true; paused = true; tip.style.display = "none"; hover = null;
      var startC = c || (L ? null : where());
      load3d().then(function (C3) {
        return C3.open(M, { reduce: reduce, focusBack: host.querySelector(".bt-chips button") || cv, startC: startC, startLeaf: L || null,
          openLeaf: function (L2, close) { if (opts.onOpen && L2.n.note && L2.n.t !== "card") { close(); } openLeaf(L2); },
          onClose: function () { c3 = null; resume(); } });
      }).then(function (h) { if (paused && alive) { c3 = h; } else if (!alive && h && h.close) { h.close(); } }).catch(function (e) {
        resume();
        if (banner) { banner.style.display = "inline-block"; banner.className = "bb-banner"; banner.textContent = "The 3D canopy could not start; the flat tree stays"; }
        if (typeof console !== "undefined") { console.warn("Canopy 3D:", e && e.message); }
      });
    }
    cv.ondblclick = function (ev) { if (!desk()) { return; } clearTimeout(clickT); var p = pick(ev); if (p && p.c) { ev.preventDefault(); go3d(p.L ? null : p.c, p.L || null); } };
    if (chips) {   // the legend moves when a section opens, so the second click of a double-click can land beside the row: count two quick clicks anywhere in the legend
      var lastRow = null, lastAt = 0;
      chips.addEventListener("click", function (ev) {
        var b = ev.target && ev.target.closest ? ev.target.closest("button[data-c]") : null, now = performance.now();
        var hit = b ? cById[b.getAttribute("data-c")] : null;   // enter on the same row twice, or on a second click that fell beside it
        if (lastRow && now - lastAt < 450 && desk() && (!hit || hit === lastRow)) { ev.stopPropagation(); ev.preventDefault(); var c = lastRow; lastRow = null; if (focus !== c) { setFocus(c); } go3d(c, null); return; }
        lastRow = hit; lastAt = now;
      }, true);
      rowsOf().forEach(function (b) { b.title = desk() ? "Click to walk in · double-click to enter it in 3D" : ""; });
    }
    function destroy() { document.removeEventListener("conuco-canopy3d", onC3); if (mqE && mqE.removeEventListener) { mqE.removeEventListener("change", showEnter); } alive = false; clearTimeout(clickT); clearInterval(timer); if (raf && typeof cancelAnimationFrame === "function") { cancelAnimationFrame(raf); } if (ro) { ro.disconnect(); } }
    img.onload = function () { if (!alive) { return; } place(M, img); still = null; signals = []; hover = null; tip.style.display = "none"; if (focus) { setFocus(focus, true); } if (reduce) { draw(performance.now()); } };
    img.src = opts.art || ART;
    glow(); if (opts.focus && cById[opts.focus]) { setFocus(cById[opts.focus], true); }
    raf = requestAnimationFrame(draw);
    return { update: function () { glow(); enqueue(); if (c3 && c3.refresh) { c3.refresh(); } if (reduce && !paused) { draw(performance.now()); } }, destroy: destroy, counts: function () { return { leaves: leaves.length, classes: classes.length, roots: roots.length }; } };
  }
  window.ConucoBrainTree = { html: html, start: start, model: model, place: place };   // 1.10.1: place() too, for the loader tree (app.js)
})();
