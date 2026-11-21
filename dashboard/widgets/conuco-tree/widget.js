
(function () {
  "use strict";
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var PALETTE = [[61, 122, 53], [179, 32, 52], [42, 79, 154], [31, 111, 106]];
  var MUTED = [154, 160, 184];
  var GOLD = [212, 162, 76];
  var CREAM = [239, 230, 207];
  var GREEN = [127, 166, 90];
  var RED = [224, 67, 94];
  var POD = {
    Research: [232, 197, 71], Knowledge: [79, 209, 197], Governance: [179, 157, 255],
    Relay: [244, 238, 220], Build: [242, 153, 74], Front: [242, 143, 181],
    None: [154, 160, 184]
  };

  var POD_ORDER = ["Relay", "Research", "Knowledge", "Governance", "Build", "Front"];
  var PRIVATE_PODS = ["Front", "Build", "Research", "Knowledge", "Governance"];

  var POD_ANCHORS = {
    Front: [0.20, 0.40],
    Build: [0.34, 0.33],
    Relay: [0.50, 0.24],
    Research: [0.63, 0.35],
    Knowledge: [0.72, 0.29],
    Governance: [0.82, 0.40]
  };
  var ROOT_DEFS = [
    { name: "DataDrive", fx: 0.08, fy: 0.95 },
    { name: "BrainDrive", fx: 0.29, fy: 0.93 },
    { name: "Sources", fx: 0.50, fy: 0.97 },
    { name: "Alpha", fx: 0.71, fy: 0.93 },
    { name: "Beta", fx: 0.92, fy: 0.95 }
  ];
  var LOGO_AR = 900 / 793;

  function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function clamp01(t) { return t < 0 ? 0 : (t > 1 ? 1 : t); }
  function easeInOut(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function gauss() { return (Math.random() + Math.random() + Math.random() - 1.5) / 1.5; }
  function prefersReduce() {
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
  }
  function podColor(name) { return POD[name] || POD.None; }
  function rgbCss(c) { return "rgb(" + c[0] + "," + c[1] + "," + c[2] + ")"; }

  function nameList(v) {
    return arr(v).map(function (m) {
      if (m == null) { return ""; }
      if (typeof m === "string") { return m; }
      return String(m.name || m.model || "");
    }).filter(Boolean);
  }

  function modelStatus(oll, key) {
    var up = !!(oll && oll.up);
    var loaded = nameList(oll && (oll.loaded || oll.running));
    var models = nameList(oll && oll.models);
    var hit = function (list) {
      return list.some(function (m) { return String(m).toLowerCase().indexOf(key) >= 0; });
    };
    if (!oll || (!up && !models.length && !loaded.length)) {
      return { word: "DOWN", color: "red", pulse: false };
    }
    if (!up && !loaded.length) {
      return { word: "DOWN", color: "red", pulse: false };
    }
    if (hit(loaded)) { return { word: "ACTIVE", color: "green", pulse: true }; }
    if (hit(models)) { return { word: "READY", color: "green", pulse: false }; }
    return { word: "MISSING", color: "red", pulse: false };
  }

  function nasWord(state) {
    var s = String(state || "grey").toLowerCase();
    if (s === "green") { return { word: "ONLINE", color: "green", pulse: false }; }
    if (s === "amber") { return { word: "DEGRADED", color: "amber", pulse: false }; }
    if (s === "red") { return { word: "DOWN", color: "red", pulse: false }; }
    return { word: "UNKNOWN", color: "grey", pulse: false };
  }

  function buildRootStatuses(hw, kn, oll) {
    var nas = nasWord(hw && hw.nas && hw.nas.state);
    var sourcesOk = !!(kn && arr(kn.areas).length);
    var beh = modelStatus(oll, "alpha");
    var coq = modelStatus(oll, "beta");
    return {
      DataDrive: nas,
      BrainDrive: nas,
      "Sources": sourcesOk
        ? { word: "ONLINE", color: "green", pulse: false }
        : { word: "EMPTY", color: "red", pulse: false },
      Alpha: beh,
      Beta: coq
    };
  }

  function inBrain(x, y, cx, cy, rw, rh, cutY) {
    if (y > cutY) { return false; }
    var ny = (y - cy) / rh;
    var widen = 1 + Math.max(0, -ny) * 0.15;
    var lx = cx - rw * 0.32, rx = cx + rw * 0.32;
    var wr = rw * 0.72 * widen;
    var left = Math.pow((x - lx) / wr, 2) + Math.pow(ny, 2) <= 1;
    var right = Math.pow((x - rx) / wr, 2) + Math.pow(ny, 2) <= 1;
    return left || right;
  }

  function logoBox(stageW, stageH) {
    var W = stageW, H = W / LOGO_AR;
    if (H > stageH) { H = stageH; W = H * LOGO_AR; }
    return { ox: (stageW - W) / 2, oy: (stageH - H) / 2, W: W, H: H };
  }

  function measureBox(st, stageW, stageH) {
    var img = st.img, stage = st.stage;
    if (img && stage && typeof img.getBoundingClientRect === "function" && typeof stage.getBoundingClientRect === "function") {
      try {
        var ir = img.getBoundingClientRect(), sr = stage.getBoundingClientRect();
        if (ir.width > 8 && ir.height > 8) {
          return { ox: ir.left - sr.left, oy: ir.top - sr.top, W: ir.width, H: ir.height };
        }
      } catch (e) {}
    }
    return logoBox(stageW, stageH);
  }

  function areaNodeCounts(areas) {
    var counts = areas.map(function (a) {
      return Math.max(3, Math.round((a.kb || 0) / 150));
    });
    var total = 0, i;
    for (i = 0; i < counts.length; i++) { total += counts[i]; }
    if (total > 1600 && total > 0) {
      var f = 1600 / total;
      total = 0;
      for (i = 0; i < counts.length; i++) {
        counts[i] = Math.max(3, Math.round(counts[i] * f));
        total += counts[i];
      }
      while (total > 1600) {
        var hi = 0;
        for (i = 1; i < counts.length; i++) { if (counts[i] > counts[hi]) { hi = i; } }
        if (counts[hi] <= 3) { break; }
        counts[hi]--; total--;
      }
    }
    return counts;
  }

  function pathPoint(pts, u) {
    if (!pts || pts.length < 2) { return [0, 0]; }
    var segs = pts.length - 1, f = clamp01(u) * segs, i = Math.min(segs - 1, Math.floor(f)), t = f - i;
    var a = pts[i], b = pts[i + 1];
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  }

  function emptyKG() {
    return {
      nodes: [], edges: [], layer: null, clusters: [], paths: [], pods: [], roots: [],
      bots: [], active: [], awake: [], pulseTargets: [],
      ox: 0, oy: 0, W: 0, H: 0, growth: 0, bright: 1,
      crownCx: 0, crownCy: 0, trunkBaseX: 0, trunkBaseY: 0,
      crownForkX: 0, crownForkY: 0, relayX: 0, relayY: 0, maxDist: 1
    };
  }

  function fx(box, u) { return box.ox + box.W * u; }
  function fy(box, v) { return box.oy + box.H * v; }

  function layoutCanopy(KG, kn, g, branches, box, rootStatus) {
    KG.nodes = []; KG.edges = []; KG.layer = null; KG.clusters = [];
    KG.bots = []; KG.active = []; KG.awake = []; KG.pulseTargets = []; KG.pods = []; KG.roots = [];
    KG.ox = box.ox; KG.oy = box.oy; KG.W = box.W; KG.H = box.H;
    KG.crownCx = fx(box, 0.50);
    KG.crownCy = fy(box, 0.30);
    KG.trunkBaseX = fx(box, 0.50);
    KG.trunkBaseY = fy(box, 0.80);
    KG.crownForkX = fx(box, 0.50);
    KG.crownForkY = fy(box, 0.50);
    var relayA = POD_ANCHORS.Relay;
    KG.relayX = fx(box, relayA[0]);
    KG.relayY = fy(box, relayA[1]);


    ROOT_DEFS.forEach(function (rd) {
      var st = (rootStatus && rootStatus[rd.name]) || { word: "UNKNOWN", color: "grey", pulse: false };
      var tip = [fx(box, rd.fx), fy(box, rd.fy)];
      var mid1 = [tip[0] * 0.55 + KG.trunkBaseX * 0.45, tip[1] * 0.4 + KG.trunkBaseY * 0.6];
      var mid2 = [tip[0] * 0.2 + KG.trunkBaseX * 0.8, tip[1] * 0.15 + KG.trunkBaseY * 0.85];
      var path = [tip, mid1, mid2, [KG.trunkBaseX, KG.trunkBaseY], [KG.crownForkX, KG.crownForkY]];
      KG.roots.push({
        name: rd.name, x: tip[0], y: tip[1], path: path,
        word: st.word, color: st.color, pulse: !!st.pulse
      });
    });
    KG.paths = KG.roots.map(function (r) { return r.path; });

    var growth = kn && kn.growth != null ? clamp01(kn.growth) : 0;
    KG.growth = growth;
    KG.bright = 0.6 + 0.4 * growth;
    var crownScale = 0.78 + 0.22 * growth;
    var cx = KG.crownCx, cy = KG.crownCy;
    var rw = box.W * 0.47 * crownScale, rh = box.H * 0.30 * crownScale;
    var cutY = fy(box, 0.60);
    var xMin = fx(box, 0.05), xMax = fx(box, 0.95), yMin = fy(box, 0.04), yMax = cutY;
    var inside = function (x, y) {
      if (x < xMin || x > xMax || y < yMin || y > yMax) { return false; }
      return inBrain(x, y, cx, cy, rw, rh, cutY);
    };
    var areas = (kn && kn.areas) ? kn.areas.slice() : [];
    var span = Math.max(box.W, box.H) * crownScale;
    var maxSqrt = areas.length ? Math.sqrt(Math.max(1, areas[0].kb || 0)) : 1;
    var placed = [];

    areas.forEach(function (a, i) {
      var w = Math.sqrt(Math.max(0, a.kb || 0)) / maxSqrt;
      var ang = -Math.PI / 2 + i * 2.39996;
      var rr = i === 0 ? 0.1 : 0.32 + 0.66 * Math.sqrt(i / Math.max(1, areas.length - 1));
      var px = cx + Math.cos(ang) * rw * rr * (0.92 - 0.12 * w);
      var py = cy + Math.sin(ang) * rh * rr * (0.95 - 0.2 * w) - rh * 0.08 * w;
      var tries = 0;
      while (!inside(px, py) && tries < 12) {
        rr *= 0.82; tries++;
        px = cx + Math.cos(ang) * rw * rr;
        py = cy + Math.sin(ang) * rh * rr * 0.9 - rh * 0.05;
      }
      if (!inside(px, py)) { px = cx; py = cy - rh * 0.1; }
      var cloudR = span * (0.055 + 0.08 * w);
      var j, push;
      for (j = 0; j < 6; j++) {
        push = false;
        placed.forEach(function (p) {
          var minD = (p.r + cloudR) * 0.95;
          var dx = px - p.x, dy = py - p.y, d = Math.hypot(dx, dy) || 0.01;
          if (d < minD) {
            var f = (minD - d) / d;
            px += dx * f * 0.55;
            py += dy * f * 0.55;
            push = true;
          }
        });
        if (!push) { break; }
        if (!inside(px, py)) {
          px = cx + (px - cx) * 0.7;
          py = cy + (py - cy) * 0.7;
        }
      }
      placed.push({ x: px, y: py, r: cloudR });
      KG.clusters.push({
        x: px, y: py, c: PALETTE[i % PALETTE.length], name: a.name, kb: a.kb || 0,
        local: a.kind === "local", w: w, active: false,
        ph: Math.random() * 6.28, drift: 0.6 + Math.random() * 0.8, r: cloudR
      });
    });




    var BT = typeof window !== "undefined" ? window.ConucoBrainTree : null, brainLeaves = false;
    KG.brain = false;
    if (KG.bg && BT && typeof BT.model === "function") {
      try {
        var BM = BT.model(KG.bg), sc = Math.max(0.75, KG.W / 560);


        var CROWN_W = 0.9;
        BM.leaves.forEach(function (L) {
          KG.nodes.push({ x: box.ox + (0.5 + (L.x / BM.TW - 0.5) * CROWN_W) * box.W, y: box.oy + L.y / BM.TH * box.H, k: "know", c: CREAM, css: L.c.col, al: L.al, a: false, clump: 0, name: "",
            ph: L.ph, dist: 0, r: L.sz * 0.62 * sc, pod: "" });
        });
        KG.sections = null;   // section names stay off this tree (external view); they are on the Brain tree
        brainLeaves = BM.leaves.length > 0; KG.brain = brainLeaves;
      } catch (e) { brainLeaves = false; KG.brain = false; }
    }
    if (areas.length && !brainLeaves) {
      var counts = areaNodeCounts(areas);
      areas.forEach(function (a, i) {
        var cl = KG.clusters[i], n = counts[i], k;
        for (k = 0; k < n; k++) {
          var sp = (Math.random() < 0.33 ? 2.2 : 1.2) + 0.4 * cl.w;
          var x, y, t = 0;
          do {
            x = cl.x + gauss() * cl.r * sp;
            y = cl.y + gauss() * cl.r * sp * 0.9;
            t++;
          } while (!inside(x, y) && t < 20);
          if (!inside(x, y)) { x = cl.x + gauss() * cl.r * 0.4; y = cl.y + gauss() * cl.r * 0.4; }
          KG.nodes.push({
            x: x, y: y, k: "know", c: cl.c, a: false, clump: i, name: "",
            ph: Math.random() * 6.28, dist: 0, r: (1.2 + 1.2 * cl.w) * Math.max(0.75, KG.W / 560), pod: ""
          });
        }
      });
    }

    var botByName = {};
    var gNodes = [];
    if (g && g.nodes && g.nodes.length) {
      g.nodes.forEach(function (n) {
        if (n.k !== "bot") { return; }
        var p = n.p || "None";
        var node = {
          x: 0, y: 0, k: "bot", p: p, name: n.n || "",
          c: POD[p] || POD.None, w: n.w || 1, a: !!n.a, clump: 0, cards: 0,
          ph: Math.random() * 6.28, dist: 0, r: 5
        };
        gNodes.push(node);
        if (node.name) { botByName[String(node.name).toLowerCase()] = node; }
      });
    }
    branches.forEach(function (br) {
      arr(br.bots).forEach(function (bot) {
        var key = String(bot.name || "").toLowerCase();
        var existing = botByName[key];
        if (existing) {
          existing.cards = bot.cards || existing.cards || 0;
          if (bot.awake) { existing.a = true; }
          existing.sh = bot.env === "Shadow";
          if (!existing.p || existing.p === "None") {
            existing.p = br.name || existing.p;
            existing.c = podColor(existing.p);
          }
          return;
        }
        var node = {
          x: 0, y: 0, k: "bot", p: br.name || "None", name: bot.name || "",
          c: podColor(br.name), w: 1, a: !!bot.awake, clump: 0, cards: bot.cards || 0,
          ph: Math.random() * 6.28, dist: 0, r: 5, sh: bot.env === "Shadow"
        };
        gNodes.push(node);
        if (key) { botByName[key] = node; }
      });
    });

    var podBots = {};
    gNodes.forEach(function (n) {
      if (!podBots[n.p]) { podBots[n.p] = []; }
      podBots[n.p].push(n);
    });

    Object.keys(POD_ANCHORS).forEach(function (pn) {
      var a = POD_ANCHORS[pn];
      var pcx = fx(box, a[0]), pcy = fy(box, a[1]);
      var list = podBots[pn] || [];
      var step = Math.max(box.W, box.H) * 0.028;
      list.forEach(function (n, bi) {
        var a2 = bi * 2.39996, rad = step * (0.35 + 0.75 * Math.sqrt(bi + 0.5));
        n.x = pcx + Math.cos(a2) * rad;
        n.y = pcy + Math.sin(a2) * rad * 0.85;
      });
      var outX, outY;
      if (pn === "Relay") {
        outX = pcx; outY = pcy - step * 2.4;
      } else if (a[0] < 0.45) {
        outX = pcx - step * 3.2; outY = pcy - step * 0.6;
      } else {
        outX = pcx + step * 3.2; outY = pcy - step * 0.6;
      }
      KG.pods.push({ name: pn, c: POD[pn] || POD.None, bots: list, lx: outX, ly: outY, cx: pcx, cy: pcy, tipX: pcx, tipY: pcy });
    });

    KG.trigger = botByName.trigger || null;
    KG.router = botByName.router || null;

    gNodes.forEach(function (n) {
      var idx = KG.nodes.length;
      KG.nodes.push(n);
      KG.bots.push(idx);
      if (n.a) {
        KG.awake.push(idx);
        KG.pulseTargets.push(idx);
      }
    });
    if (!KG.pulseTargets.length && KG.bots.length) {
      KG.pulseTargets.push(KG.bots[0]);
    }

    var maxD = 1;
    KG.nodes.forEach(function (n) {
      n.dist = Math.hypot(n.x - KG.crownForkX, n.y - KG.crownForkY);
      if (n.dist > maxD) { maxD = n.dist; }
    });
    KG.maxDist = maxD;
  }

  var GLOW = {};
  function glowSprite(col) {
    if (GLOW[col]) { return GLOW[col]; }
    var c = document.createElement("canvas"); c.width = c.height = 64; var g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, "#fff"); gr.addColorStop(0.22, col); gr.addColorStop(1, col); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    g.globalCompositeOperation = "destination-in"; var m = g.createRadialGradient(32, 32, 0, 32, 32, 32); m.addColorStop(0, "rgba(0,0,0,1)"); m.addColorStop(0.3, "rgba(0,0,0,.8)"); m.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = m; g.fillRect(0, 0, 64, 64);
    GLOW[col] = c; return c;
  }
  function canopyLayer(KG, w, h, dpr) {
    var cv = document.createElement("canvas");
    cv.width = Math.max(1, Math.round(w * dpr));
    cv.height = Math.max(1, Math.round(h * dpr));
    var g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    var ba = KG.bright * 0.7;
    if (KG.brain) { g.globalCompositeOperation = "lighter"; }
    KG.nodes.forEach(function (n) {
      if (n.k !== "know") { return; }
      if (n.css) { var z = n.r * 3.1; g.globalAlpha = Math.min(1, (n.al || 0.7) * (0.75 + 0.25 * KG.bright)); g.drawImage(glowSprite(n.css), n.x - z, n.y - z, z * 2, z * 2); g.globalAlpha = 1; return; }
      g.fillStyle = rgba(n.c, 0.55 * ba);
      g.beginPath(); g.arc(n.x, n.y, n.r, 0, 6.2832); g.fill();
    });
    return cv;
  }

  function lightClass(st) {
    var c = (st && st.color) || "grey";
    return c + (st && st.pulse ? " pulse" : "");
  }

  function sideHtml(branches, kn, rootStatus, hiPod, hiArea) {
    var parts = [];
    var order = ROOT_DEFS.map(function (r) { return r.name; });
    parts.push('<div class="ct-roots"><div class="ct-roots-title">Roots</div>');
    order.forEach(function (name) {
      var st = (rootStatus && rootStatus[name]) || { word: "UNKNOWN", color: "grey", pulse: false };
      parts.push('<div class="ct-root"' + dt({ kind: "Root", title: name, state: st.color, badges: [st.word], facts: Object.keys(st).filter(function (k) { return ["word", "color", "pulse"].indexOf(k) < 0 && st[k] != null && typeof st[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), st[k]]; }),
        note: "Roots feed the tree: storage, sources and the local models." }) + '><span class="ct-rl ' + esc(lightClass(st)) + '"></span>' +
        esc(name) + ' <span class="w-muted">' + esc(st.word) + "</span></div>");
    });
    parts.push("</div>");

    var byName = {};
    branches.forEach(function (b) { byName[b.name] = b; });
    POD_ORDER.forEach(function (pn) {
      var b = byName[pn] || { name: pn, bots: [] };
      var bots = arr(b.bots);
      var awake = bots.filter(function (x) { return x.awake; }).length;
      var c = podColor(pn);
      var dim = hiPod && hiPod !== pn ? " dim" : "";
      var on = hiPod === pn ? " on" : "";
      parts.push('<div class="ct-pod' + dim + on + '" data-pod="' + esc(pn) + '">');
      parts.push('<div class="ct-pod-head"><span class="ct-chip" style="background:' + rgbCss(c) + '"></span>' +
        esc(pn) + "</div>");
      parts.push('<div class="ct-pod-meta">' + bots.length + " bots, " + awake + " awake</div>");
      bots.forEach(function (bot) {
        parts.push('<div class="ct-bot"' + dt({ kind: bot.env === "Shadow" ? "Shadow bot" : "Bot", title: bot.name, state: bot.awake ? "green" : "grey", badges: [pn + " pod", bot.awake ? "awake" : "asleep", bot.env].filter(Boolean),
          facts: [["Pod", pn], ["Open cards", bot.cards == null ? 0 : bot.cards]].concat(Object.keys(bot).filter(function (k) { return ["name", "awake", "cards", "env"].indexOf(k) < 0 && bot[k] != null && typeof bot[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), bot[k]]; })),
          cardsBy: { field: "Producer", value: bot.name, title: "Cards " + bot.name + " produced, last 30 days" } }) + '><span class="ct-aw' + (bot.awake ? " on" : "") + '"></span>' +
          esc(bot.name) + (bot.env === "Shadow" ? ' <span class="w-muted" style="color:rgb(196,92,224)">shadow</span>' : "") + '<span class="w-muted">' + esc(bot.cards == null ? 0 : bot.cards) + " open</span></div>");
      });
      parts.push("</div>");
    });

    var areas = (kn && kn.areas) ? kn.areas.slice() : [];
    var totalKb = kn && kn.total_kb != null ? kn.total_kb : areas.reduce(function (s, a) { return s + (a.kb || 0); }, 0);
    if (areas.length) {
      var top = areas.slice(0, 12);
      var more = Math.max(0, areas.length - top.length);
      parts.push('<div class="ct-know"><div class="ct-know-title">Knowledge areas</div>');
      top.forEach(function (a) {
        var share = totalKb ? Math.round(1000 * (a.kb || 0) / totalKb) / 10 : 0;
        var dim = hiArea && hiArea !== a.name ? " dim" : "";
        var on = hiArea === a.name ? " on" : "";
        parts.push('<div class="ct-area' + dim + on + '" data-area="' + esc(a.name) + '"><span>' + esc(a.name) +
          '</span><span class="w-muted">' + share + '%</span><div class="ct-bar"><i style="width:' +
          Math.min(100, share) + '%"></i></div></div>');
      });
      if (more) { parts.push('<div class="ct-foot">and ' + more + " more</div>"); }
      var mb = Math.round(totalKb / 1024);
      var chunks = kn && kn.index_chunks != null ? kn.index_chunks : 0;
      parts.push('<div class="ct-foot">' + mb + " MB total &middot; " + chunks + " index chunks</div></div>");
    }
    return parts.join("");
  }

  function stopState(st) {
    if (!st) { return; }
    if (st.raf) { try { cancelAnimationFrame(st.raf); } catch (e) {} st.raf = 0; }
    if (st.ro && st.ro.disconnect) { try { st.ro.disconnect(); } catch (e2) {} }
    if (st.onWinResize) { try { window.removeEventListener("resize", st.onWinResize); } catch (e3) {} }
  }

  function statusRgb(color) {
    if (color === "green") { return GREEN; }
    if (color === "red") { return RED; }
    if (color === "amber") { return GOLD; }
    return MUTED;
  }

  function drawFrame(st, now) {
    var canvas = st.canvas, KG = st.KG;
    if (!canvas || typeof canvas.getContext !== "function") { return; }
    var dpr = window.devicePixelRatio || 1;
    var w = canvas.clientWidth || st.stage.clientWidth || 0;
    var h = canvas.clientHeight || st.stage.clientHeight || 0;
    if (w < 2 || h < 2) { return; }
    var tw = Math.round(w * dpr), th = Math.round(h * dpr);
    if (canvas.width !== tw || canvas.height !== th || st.needLayout) {
      canvas.width = tw; canvas.height = th; KG.layer = null;
      var box = measureBox(st, w, h);
      layoutCanopy(KG, st.kn, st.graph, st.branches, box, st.rootStatus);
      st.needLayout = false;
    }
    var g = canvas.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);

    var reduce = st.reduce;
    var hiPod = st.hiPod, hiArea = st.hiArea;
    var dens = 0.55 + 0.4 * KG.growth;
    var sway = reduce ? 0 : Math.sin((now / 12000) * Math.PI * 2) * 0.6 * Math.PI / 180;
    var driftX = reduce ? 0 : Math.sin(now / 8800) * 2.4;
    var driftY = reduce ? 0 : Math.cos(now / 10400) * 1.8;
    var px = KG.crownForkX, py = KG.crownForkY;

    if (!KG.layer && KG.nodes.length) {
      KG.layer = canopyLayer(KG, w, h, dpr);
    }


    g.save();
    g.beginPath();
    g.rect(KG.ox, KG.oy, KG.W, KG.H);
    g.clip();

    g.save();
    g.translate(px + driftX, py + driftY);
    g.rotate(sway);
    g.translate(-px, -py);


    KG.clusters.forEach(function (cl) {
      if (KG.brain && hiArea !== cl.name) { return; }   // 2.3.0: with the real Brain as the canopy, an area cloud shows only while it is picked
      var dim = hiArea && hiArea !== cl.name ? 0.25 : 0.95;
      if (hiPod) { dim *= 0.75; }
      var breath = (0.22 + 0.18 * (0.5 + 0.5 * Math.sin((now / 8000) * Math.PI * 2 + cl.ph))) * dens;
      var dx = reduce ? 0 : Math.sin(now / 7000 * cl.drift + cl.ph) * 3;
      var dy = reduce ? 0 : Math.cos(now / 9000 * cl.drift + cl.ph * 0.7) * 2;
      var x = cl.x + dx, y = cl.y + dy;
      var grd = g.createRadialGradient(x, y, 0, x, y, cl.r);
      grd.addColorStop(0, rgba(cl.c, breath * dim));
      grd.addColorStop(0.55, rgba(GOLD, breath * 0.14 * dim));
      grd.addColorStop(1, rgba(cl.c, 0));
      g.fillStyle = grd;
      g.beginPath(); g.arc(x, y, cl.r, 0, 6.2832); g.fill();
      if (hiArea === cl.name) {
        g.strokeStyle = rgba(CREAM, 0.5);
        g.lineWidth = 1.4;
        g.beginPath(); g.arc(x, y, cl.r * 1.05, 0, 6.2832); g.stroke();
      }
    });

    if (KG.layer) {
      g.globalAlpha = hiPod || hiArea ? 0.4 : (KG.brain ? 1 : 0.85);
      g.drawImage(KG.layer, 0, 0, w, h);
      g.globalAlpha = 1;
    }
    if (KG.brain && KG.sections && !hiPod && !hiArea) {   // the ten main sections, named in their colours
      g.textAlign = "center"; g.font = "600 " + Math.max(8.5, Math.min(11, KG.W / 70)) + "px system-ui"; g.lineWidth = 3; g.strokeStyle = "rgba(14,16,31,.85)";
      KG.sections.forEach(function (sx) { g.globalAlpha = 0.9; g.strokeText(sx.name, sx.x, sx.y); g.fillStyle = sx.col; g.fillText(sx.name, sx.x, sx.y); });
      g.globalAlpha = 1; g.textAlign = "start";
    }



    var SHADOW_C = [196, 92, 224];
    var src = KG.router || null;
    (KG.pods || []).forEach(function (pd) {
      if (pd.name === "Relay" || !src) { return; }
      var priv = pd.bots.filter(function (b) { return !b.sh; });
      if (!priv.length) { return; }
      var cx = 0, cy = 0;
      priv.forEach(function (b) { cx += b.x; cy += b.y; });
      cx /= priv.length; cy /= priv.length;
      var dim = hiPod && hiPod !== "Relay" && hiPod !== pd.name ? 0.3 : 1;
      g.strokeStyle = rgba(GOLD, 0.35 * dim);
      g.lineWidth = 1;
      g.beginPath(); g.moveTo(src.x, src.y); g.lineTo(cx, cy); g.stroke();
    });
    if (KG.trigger) {
      (KG.pods || []).forEach(function (pd) {
        var dim = hiPod && hiPod !== "Relay" && hiPod !== pd.name ? 0.3 : 1;
        pd.bots.forEach(function (b) {
          if (!b.sh || b === KG.trigger) { return; }
          g.strokeStyle = rgba(SHADOW_C, 0.4 * dim);
          g.lineWidth = 1;
          g.setLineDash([2, 4]);
          g.beginPath(); g.moveTo(KG.trigger.x, KG.trigger.y); g.lineTo(b.x, b.y); g.stroke();
          g.setLineDash([]);
        });
      });
    }

    (KG.pods || []).forEach(function (pd) {
      var dim = hiPod && hiPod !== pd.name ? 0.3 : 1;
      var privB = pd.bots.filter(function (b) { return !b.sh; });
      if (privB.length >= 2) {
        g.strokeStyle = rgba(pd.c, 0.4 * dim);
        g.lineWidth = 1;
        g.beginPath();
        privB.forEach(function (b, bi) {
          if (bi === 0) { g.moveTo(b.x, b.y); } else { g.lineTo(b.x, b.y); }
        });
        g.stroke();
      }
      pd.bots.forEach(function (n) {
        if (n.sh) {

          var Rs = (n.a ? 13 : 10) * Math.max(0.75, KG.W / 560), qs = Rs * 0.2, off = Rs * 0.18;
          var star = function (ox, oy) {
            g.beginPath();
            g.moveTo(ox, oy - Rs); g.lineTo(ox + qs, oy - qs); g.lineTo(ox + Rs, oy); g.lineTo(ox + qs, oy + qs);
            g.lineTo(ox, oy + Rs); g.lineTo(ox - qs, oy + qs); g.lineTo(ox - Rs, oy); g.lineTo(ox - qs, oy - qs);
            g.closePath();
          };
          g.fillStyle = "rgba(4,6,14," + (0.75 * dim) + ")";
          star(n.x + off, n.y + off); g.fill();
          g.fillStyle = rgba([18, 20, 34], 0.9 * dim);
          star(n.x, n.y); g.fill();
          g.strokeStyle = rgba(n.c, (n.a ? 0.9 : 0.6) * dim);
          g.lineWidth = 1;
          star(n.x, n.y); g.stroke();
          return;
        }
        if (n.a) {
          var glow = reduce ? 0.5 : 0.2 + 0.6 * (0.5 + 0.5 * Math.sin((now / 1000) * Math.PI + n.ph));
          var grd = g.createRadialGradient(n.x, n.y, 0, n.x, n.y, 14);
          grd.addColorStop(0, rgba(n.c, glow * 0.85 * dim));
          grd.addColorStop(0.45, rgba(n.c, glow * 0.3 * dim));
          grd.addColorStop(1, rgba(n.c, 0));
          g.fillStyle = grd;
          g.beginPath(); g.arc(n.x, n.y, 14, 0, 6.2832); g.fill();
        }
        var tw2 = reduce ? 1 : 0.85 + 0.15 * Math.sin(now / 900 + n.ph);
        var R = (n.a ? 15 : 11.5) * Math.max(0.75, KG.W / 560) * tw2;
        var q = R * 0.2;
        var halo = g.createRadialGradient(n.x, n.y, 0, n.x, n.y, R * 1.45);
        halo.addColorStop(0, rgba(n.c, 0.42 * dim));
        halo.addColorStop(1, rgba(n.c, 0));
        g.fillStyle = halo;
        g.beginPath(); g.arc(n.x, n.y, R * 1.45, 0, 6.2832); g.fill();
        g.fillStyle = rgba(n.c, (n.a ? 0.98 : 0.8) * dim);
        g.beginPath();
        g.moveTo(n.x, n.y - R); g.lineTo(n.x + q, n.y - q); g.lineTo(n.x + R, n.y); g.lineTo(n.x + q, n.y + q);
        g.lineTo(n.x, n.y + R); g.lineTo(n.x - q, n.y + q); g.lineTo(n.x - R, n.y); g.lineTo(n.x - q, n.y - q);
        g.closePath(); g.fill();
        g.fillStyle = rgba([255, 250, 238], 0.9 * dim);
        g.beginPath(); g.arc(n.x, n.y, 1.1, 0, 6.2832); g.fill();
      });
    });

    g.restore();


    (KG.roots || []).forEach(function (rt) {
      var col = statusRgb(rt.color);
      var pulse = rt.pulse && !reduce ? 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(now / 500)) : 1;
      g.fillStyle = rgba(col, 0.95 * pulse);
      g.beginPath(); g.arc(rt.x, rt.y, 4.2, 0, 6.2832); g.fill();
      g.strokeStyle = rgba(CREAM, 0.55);
      g.lineWidth = 1;
      g.beginPath(); g.arc(rt.x, rt.y, 5.5, 0, 6.2832); g.stroke();
      g.fillStyle = rgba(CREAM, 0.82);
      g.font = "600 9px system-ui, sans-serif";
      g.textAlign = "center";
      var ly = Math.min(rt.y + 14, KG.oy + KG.H - 3);
      g.fillText(rt.name, rt.x, ly);
      g.fillStyle = rgba(col, 0.9);
      g.font = "500 8px system-ui, sans-serif";
      g.fillText(rt.word, rt.x, Math.min(ly + 11, KG.oy + KG.H - 1));
    });


    if (!reduce) {
      if (!st.nextPulse) { st.nextPulse = now + 600; }
      var spawned = 0;
      while (now >= st.nextPulse && spawned < 3) {
        if (KG.paths.length && KG.pulseTargets.length) {
          var ti = KG.pulseTargets[Math.floor(Math.random() * KG.pulseTargets.length)];
          var bot = KG.nodes[ti];
          var ri = Math.floor(Math.random() * KG.paths.length);
          var base = KG.paths[ri];
          if (bot && base) {
            var path = base.slice();
            path.push([KG.relayX, KG.relayY]);
            path.push([bot.x, bot.y]);
            st.pulses.push({ t0: now, dur: 1600, pts: path });
          }
        }
        st.nextPulse += 600;
        spawned++;
      }
      if (now >= st.nextPulse) { st.nextPulse = now + 600; }
      var live = [], i;
      for (i = 0; i < st.pulses.length; i++) {
        var p = st.pulses[i];
        var u = (now - p.t0) / p.dur;
        if (u >= 1) { continue; }
        live.push(p);
        var pt = pathPoint(p.pts, easeInOut(u));

        if (pt[0] < KG.ox || pt[0] > KG.ox + KG.W || pt[1] < KG.oy || pt[1] > KG.oy + KG.H) { continue; }
        var fade = u < 0.1 ? u / 0.1 : (u > 0.85 ? (1 - u) / 0.15 : 1);
        var rad = 2.8 + 1.8 * Math.sin(u * Math.PI);
        var grd2 = g.createRadialGradient(pt[0], pt[1], 0, pt[0], pt[1], rad * 3.2);
        grd2.addColorStop(0, rgba(GOLD, 0.95 * fade));
        grd2.addColorStop(0.35, rgba(GOLD, 0.4 * fade));
        grd2.addColorStop(1, rgba(GOLD, 0));
        g.fillStyle = grd2;
        g.beginPath(); g.arc(pt[0], pt[1], rad * 3.2, 0, 6.2832); g.fill();
        g.fillStyle = rgba(CREAM, 0.9 * fade);
        g.beginPath(); g.arc(pt[0], pt[1], rad * 0.4, 0, 6.2832); g.fill();
      }
      st.pulses = live;
    }

    g.restore();
  }

  function loop(st) {
    st.raf = requestAnimationFrame(function (now) {
      drawFrame(st, now);
      loop(st);
    });
  }

  function bindSide(st) {
    var side = st.side;
    if (!side) { return; }
    side.onmouseover = function (ev) {
      var t = ev.target;
      while (t && t !== side) {
        if (t.getAttribute) {
          if (t.getAttribute("data-pod")) {
            if (st.hiPod !== t.getAttribute("data-pod") || st.hiArea) {
              st.hiPod = t.getAttribute("data-pod"); st.hiArea = null;
              refreshSide(st);
            }
            return;
          }
          if (t.getAttribute("data-area")) {
            if (st.hiArea !== t.getAttribute("data-area") || st.hiPod) {
              st.hiArea = t.getAttribute("data-area"); st.hiPod = null;
              refreshSide(st);
            }
            return;
          }
        }
        t = t.parentNode;
      }
    };
    side.onmouseleave = function () {
      if (st.hiPod || st.hiArea) {
        st.hiPod = null; st.hiArea = null;
        refreshSide(st);
      }
    };
    side.onclick = function (ev) {
      var t = ev.target;
      while (t && t !== side) {
        if (t.getAttribute) {
          if (t.getAttribute("data-pod")) {
            st.hiPod = st.hiPod === t.getAttribute("data-pod") ? null : t.getAttribute("data-pod");
            st.hiArea = null;
            refreshSide(st);
            return;
          }
          if (t.getAttribute("data-area")) {
            st.hiArea = st.hiArea === t.getAttribute("data-area") ? null : t.getAttribute("data-area");
            st.hiPod = null;
            refreshSide(st);
            return;
          }
        }
        t = t.parentNode;
      }
    };
  }

  function refreshSide(st) {
    if (!st.side) { return; }
    st.side.innerHTML = sideHtml(st.branches, st.kn, st.rootStatus, st.hiPod, st.hiArea);
  }

  function ensureShell(el) {
    var st = el._ctState;
    if (st && st.root && (!el.contains || el.contains(st.root))) {
      return st;
    }
    stopState(st);
    el.innerHTML = '<div class="ct-wrap"><div class="ct-stage">' +
      '<img class="ct-trunk" src="/static/logo-trunk-noring.svg" alt=""/>' +
      '<canvas class="ct-canvas" aria-label="Conuco living tree"></canvas></div>' +
      '<div class="ct-side"></div></div>';
    var root = el.firstChild;
    var stage = el.querySelector(".ct-stage");
    var canvas = el.querySelector(".ct-canvas");
    var side = el.querySelector(".ct-side");
    var img = el.querySelector(".ct-trunk");
    st = {
      root: root, stage: stage, canvas: canvas, side: side, img: img,
      KG: emptyKG(), pulses: [], nextPulse: 0, raf: 0,
      kn: null, graph: null, branches: [], rootStatus: {}, hw: null, oll: null,
      hiPod: null, hiArea: null,
      reduce: prefersReduce(), laid: false, needLayout: true, ro: null, onWinResize: null
    };
    el._ctState = st;
    bindSide(st);
    if (canvas && typeof canvas.getContext === "function" && typeof requestAnimationFrame === "function") {
      st.onWinResize = function () {
        st.KG.layer = null;
        st.needLayout = true;
      };
      window.addEventListener("resize", st.onWinResize);
      if (typeof ResizeObserver === "function" && stage) {
        st.ro = new ResizeObserver(function () { st.KG.layer = null; st.needLayout = true; });
        st.ro.observe(stage);
      }
      if (img) {
        img.onload = function () { st.needLayout = true; };
      }
      loop(st);
    }
    return st;
  }

  function applyData(st, data) {
    var t = data.tree || {};
    st.branches = arr(t.branches);
    st.kn = data.knowledge || null;
    st.graph = data.graph || null;
    st.hw = data.hardware || null;
    st.oll = data.ollama || null;
    st.rootStatus = buildRootStatuses(st.hw, st.kn, st.oll);
    st.KG.bg = data.brain_canopy && data.brain_canopy.ok ? data.brain_canopy : null;   // shape only: this widget is tagged external, so no titles or names
    st.reduce = prefersReduce();
    refreshSide(st);
    var canvas = st.canvas;
    if (!canvas || typeof canvas.getContext !== "function") { return; }
    var w = canvas.clientWidth || (st.stage && st.stage.clientWidth) || 0;
    var h = canvas.clientHeight || (st.stage && st.stage.clientHeight) || 0;
    if (w < 2 || h < 2) {
      st.needLayout = true;
      return;
    }
    layoutCanopy(st.KG, st.kn, st.graph, st.branches, measureBox(st, w, h), st.rootStatus);
    st.KG.layer = null;
    st.needLayout = false;
    st.laid = true;
  }

  ConucoWidgets.register("conuco-tree", {
    render: function (el, data, ctx) {
      var t = data.tree || {};
      var branches = arr(t.branches);
      var kn = data.knowledge || {};
      var areas = arr(kn.areas);
      var graph = data.graph || {};
      var gNodes = arr(graph.nodes);
      var hw = data.hardware || {};
      var oll = data.ollama || {};
      var hasHw = !!(hw.nas || hw.mini || hw.macbook);
      var hasOll = !!(oll.up || nameList(oll.models).length || nameList(oll.loaded).length);
      if (!branches.length && !areas.length && !gNodes.length && !hasHw && !hasOll) {
        stopState(el._ctState);
        el._ctState = null;
        el.innerHTML = '<div class="w-empty">No tree data yet.</div>';
        return;
      }
      var st = ensureShell(el);

      if (typeof window !== "undefined" && typeof document !== "undefined" && document.head && !(window.ConucoBrainTree && window.ConucoBrainTree.model) && !st.treeAsked) {
        st.treeAsked = true;
        var sc0 = document.createElement("script"); sc0.src = "/widgets/brain-board/tree.js";
        sc0.onload = function () {
          var cw = st.canvas ? st.canvas.clientWidth || 0 : 0, chh = st.canvas ? st.canvas.clientHeight || 0 : 0;
          if (cw > 2 && chh > 2) { layoutCanopy(st.KG, st.kn, st.graph, st.branches, measureBox(st, cw, chh), st.rootStatus); st.KG.layer = null; st.needLayout = false; } else { st.needLayout = true; }
        };
        document.head.appendChild(sc0);
      }
      applyData(st, data);
      if (st.needLayout && st.canvas && typeof st.canvas.getContext === "function") {
        var w = st.canvas.clientWidth || 0, h = st.canvas.clientHeight || 0;
        if (w > 2 && h > 2) {
          layoutCanopy(st.KG, st.kn, st.graph, st.branches, measureBox(st, w, h), st.rootStatus);
          st.KG.layer = null;
          st.needLayout = false;
        }
      }
    }
  });
})();
