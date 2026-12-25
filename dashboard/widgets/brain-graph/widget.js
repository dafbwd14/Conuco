







(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var none = function (el, what) { el.innerHTML = '<div class="w-empty">' + esc(what) + ' not available yet.</div>'; };
  var COL = { pattern: "#f0b44c", skills: "#5fe0b8", apps: "#5aa7ff", memory: "#a98bff", article: "#ff7a5c" };
  var spr = {};
  function sprite(col) {
    if (spr[col]) { return spr[col]; }
    var c = document.createElement("canvas"); c.width = c.height = 64; var g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, "#fff"); gr.addColorStop(0.22, col); gr.addColorStop(1, col); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    g.globalCompositeOperation = "destination-in"; var m = g.createRadialGradient(32, 32, 0, 32, 32, 32); m.addColorStop(0, "rgba(0,0,0,1)"); m.addColorStop(0.3, "rgba(0,0,0,.8)"); m.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = m; g.fillRect(0, 0, 64, 64);
    spr[col] = c; return c;
  }

  function start(el, r, g, ctx) {
    var cv = el.querySelector(".bg-roots"), tip = el.querySelector(".bg-tip");
    if (!cv || typeof cv.getContext !== "function") { return; }
    var cx = cv.getContext("2d"), run = { filter: "" }; el._bgRun = run;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!g || !Array.isArray(g.nodes) || !g.nodes.length) {   // 1.40.0: no research graph yet; say so instead of throwing
      var nt = el.querySelector(".bg-wrap"); if (nt) { nt.innerHTML = '<div class="w-muted">No research graph yet.</div>'; } return;
    }
    var hub = typeof g.hub === "number" && g.nodes[g.hub] ? g.hub : 0, edges = (g.edges || []).filter(function (e) { return g.nodes[e[0]] && g.nodes[e[1]]; });
    var N = g.nodes.map(function (n, i) { return { i: i, label: String(n[0] || ""), grp: n[1], w: +n[2] || 5, desc: String(n[3] || ""), added: n[4] || "", src: n[5] || "", theme: n[6] || n[1], key: n[7] || "", col: n[8] || COL[n[1]] || "#888", nb: [], kids: [], ph: (i * 2.399) % 6.28, bloom: 0 }; });
    edges.forEach(function (e) { N[e[0]].nb.push(N[e[1]]); N[e[1]].nb.push(N[e[0]]); });
    var H0 = N[hub], pats = N.filter(function (n) { return n.grp === "pattern" && n !== H0; }).sort(function (a, b) { return b.w - a.w; });
    var order = []; pats.forEach(function (p, i) { if (i % 2) { order.unshift(p); } else { order.push(p); } });   // heaviest in the middle
    N.forEach(function (n) {
      if (n === H0 || n.grp === "pattern") { return; }
      var ps = n.nb.filter(function (o) { return o.grp === "pattern" && o !== H0; }).sort(function (a, b) { return a.kids.length - b.kids.length || b.w - a.w; });   // hang under the least crowded pattern it links to
      n.parent = ps[0] || order.slice().sort(function (a, b) { return a.kids.length - b.kids.length; })[0] || H0; n.real = !!ps[0];
      n.parent.kids.push(n);
    });
    order.forEach(function (p) { p.parent = H0; p.real = p.nb.indexOf(H0) >= 0; p.kids.sort(function (a, b) { return a.grp < b.grp ? -1 : a.grp > b.grp ? 1 : b.w - a.w; }); });
    var ROW = 26, YA = 264, deep = YA;   // 1.5.0: shallow and deep roots take turns, so every name has two slots of width
    order.forEach(function (p, i) {   // a deep root starts under the items of its two shallow neighbours, whose names reach across it
      var above = i % 2 ? Math.max(order[i - 1].kids.length, order[i + 1] ? order[i + 1].kids.length : 0) : 0;
      p.y0 = YA + (above ? above * ROW + 16 : 0); deep = Math.max(deep, p.y0 + p.kids.length * ROW);
    });
    var W = 0, H = 0, dpr = 1, sw = 0, lab = 0, hover = null, t0 = performance.now(), signals = [];
    function layout() {
      dpr = window.devicePixelRatio || 1; W = cv.clientWidth; if (!W) { return false; }
      H = Math.max(460, deep + 4); cv.style.height = H + "px"; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      var pl = 30, pr = Math.max(40, Math.min(150, W * 0.12)); sw = (W - pl - pr) / Math.max(1, order.length); lab = sw * 2 - 22;
      H0.x = pl + (W - pl - pr) / 2; H0.y = 56; H0.r = 17;
      order.forEach(function (p, i) { p.x = pl + (i + 0.5) * sw; p.y = 158 + (i % 2) * 44; p.r = 6 + p.w * 0.9;
        p.kids.forEach(function (k, j) { k.x = p.x + (j % 2 ? 4 : -4); k.y = p.y0 + j * ROW; k.r = 3.5 + k.w * 0.7; }); });
      return true;
    }
    function fit(tx, max) {   // a name on one line, or split at a space into two; only then cut
      if (cx.measureText(tx).width <= max) { return [tx]; }
      var words = tx.split(" "), best = null;
      for (var k = 1; k < words.length; k++) {
        var a = words.slice(0, k).join(" "), b = words.slice(k).join(" "), wa = cx.measureText(a).width, wb = cx.measureText(b).width;
        if (wa <= max && wb <= max && (!best || Math.max(wa, wb) < best.w)) { best = { w: Math.max(wa, wb), l: [a, b] }; }
      }
      if (best) { return best.l; }
      while (tx.length > 4 && cx.measureText(tx + "…").width > max) { tx = tx.slice(0, -1); }
      return [tx + "…"];
    }
    function boxOf(ls, x, y, step, align) {   // where a name sits, so the name is a way in too
      var w = 0; ls.forEach(function (tx) { w = Math.max(w, cx.measureText(tx).width); });
      var x0 = align === "center" ? x - w / 2 : x; return [x0 - 3, y - 8, x0 + w + 3, y + (ls.length - 1) * step + 6];
    }
    function isTree(a, b) { return a.parent === b || b.parent === a; }
    function near(n) { return hover && (hover === n || hover.nb.indexOf(n) >= 0); }
    function lit(n) { if (run.filter && n.theme !== run.filter && n !== H0) { return 0.14; } if (hover && !near(n)) { return 0.28; } return 1; }
    function curve(a, b) { var up = a.y < b.y ? a : b, dn = a.y < b.y ? b : a, my = (up.y + dn.y) / 2; cx.beginPath(); cx.moveTo(up.x, up.y); cx.bezierCurveTo(up.x, my, dn.x, my, dn.x, dn.y); cx.stroke(); }
    function ptOn(a, b, u) { var up = a.y < b.y ? a : b, dn = a.y < b.y ? b : a, my = (up.y + dn.y) / 2, t = a === up ? u : 1 - u, q = 1 - t;
      return { x: q * q * q * up.x + 3 * q * q * t * up.x + 3 * q * t * t * dn.x + t * t * t * dn.x, y: q * q * q * up.y + 3 * q * q * t * my + 3 * q * t * t * my + t * t * t * dn.y }; }
    function fire() {
      var pool = N.filter(function (n) { return n !== H0 && (!run.filter || n.theme === run.filter); }); if (!pool.length) { return; }
      var fresh = pool.filter(function (n) { return n.added; }), n = (fresh.length && Math.random() < 0.5 ? fresh : pool)[Math.floor(Math.random() * (fresh.length && Math.random() < 0.5 ? fresh.length : pool.length))] || pool[0];
      var path = [n], c = n; while (c.parent && c.real && path.length < 4) { c = c.parent; path.push(c); }
      if (path.length < 2) { n.bloom = 1; return; }
      signals.push({ path: path, at: performance.now(), col: n.col, seg: 620 });
    }
    var timer = setInterval(function () { if (el._bgRun !== run || !cv.isConnected) { clearInterval(timer); return; } if (!reduce && !document.hidden) { fire(); } }, 1300);
    function draw(now) {
      if (el._bgRun !== run) { return; }
      if (!cv.isConnected) { el._bgRun = null; clearInterval(timer); return; }
      if (!W || cv.clientWidth !== W) { if (!layout()) { if (!reduce) { requestAnimationFrame(draw); } return; } }
      var t = reduce ? 0 : (now - t0) / 1000;

      try { frame(now, t); } catch (e) { signals = []; if (typeof console !== "undefined") { console.warn("research roots frame:", e && e.message); } }
      cx.globalCompositeOperation = "source-over"; cx.globalAlpha = 1;
      if (!reduce) { requestAnimationFrame(draw); }
    }
    function frame(now, t) {
      cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H);
      var soil = cx.createLinearGradient(0, 0, 0, H); soil.addColorStop(0, "#1a1c3a"); soil.addColorStop(0.16, "#241c14"); soil.addColorStop(0.6, "#17120e"); soil.addColorStop(1, "#0e0c0b"); cx.fillStyle = soil; cx.fillRect(0, 0, W, H);
      var gl = cx.createRadialGradient(H0.x, H0.y, 4, H0.x, H0.y, 220); gl.addColorStop(0, "rgba(240,180,76,.30)"); gl.addColorStop(1, "rgba(240,180,76,0)"); cx.fillStyle = gl; cx.fillRect(H0.x - 240, 0, 480, 280);
      cx.strokeStyle = "rgba(143,209,106,.5)"; cx.lineWidth = 1.2; cx.beginPath(); cx.moveTo(0, H0.y + 28); cx.lineTo(H0.x - 26, H0.y + 28); cx.moveTo(H0.x + 26, H0.y + 28); cx.lineTo(W, H0.y + 28); cx.stroke();
      cx.lineCap = "round";
      edges.forEach(function (e) {   // every real link: main roots thick and gold, cross links fine
        var a = N[e[0]], b = N[e[1]], tree = isTree(a, b), on = hover && (hover === a || hover === b), al = Math.min(lit(a), lit(b));
        cx.globalAlpha = on ? 1 : (tree ? 0.75 : 0.2) * (hover ? Math.max(al, 0.25) : al);
        cx.strokeStyle = on ? (hover === a ? b.col : a.col) : tree ? "#b58a3c" : "#8e97b5";
        cx.lineWidth = on ? 2.2 : tree ? ((a === H0 || b === H0) ? 2 + Math.max(a.w, b.w) * 0.35 : 1.5) : 0.8; curve(a, b);
      });
      cx.globalCompositeOperation = "lighter";
      N.forEach(function (n) {
        var z = (n === H0 ? 30 + (reduce ? 0 : 3 * Math.sin(t * 2)) : n.r * 2.1) * (hover === n ? 1.5 : 1) * (1 + n.bloom);
        cx.globalAlpha = lit(n) * (0.8 + 0.2 * Math.sin(t * 1.4 + n.ph)); cx.drawImage(sprite(n.col), n.x - z, n.y - z, z * 2, z * 2);
        if (n.bloom > 0.01) { n.bloom *= 0.95; }
      });
      signals = signals.filter(function (s) { return now - s.at < s.seg * (s.path.length - 1) + 200; });
      signals.forEach(function (s) {
        var u = Math.max(0, (now - s.at) / s.seg), k = Math.floor(u); if (k >= s.path.length - 1) { if (!s.done) { s.done = 1; s.path[s.path.length - 1].bloom = 0.6; } return; }
        for (var j = 0; j < 8; j++) { var uu = u - k - j * 0.03; if (uu < 0) { continue; } var p = ptOn(s.path[k], s.path[k + 1], uu), z = 8 - j * 0.7; cx.globalAlpha = 0.9 - j * 0.1; cx.drawImage(sprite(s.col), p.x - z, p.y - z, z * 2, z * 2); }
      });
      cx.globalCompositeOperation = "source-over";
      N.forEach(function (n) { if (n.added) { cx.globalAlpha = lit(n) * 0.9; cx.strokeStyle = "#efe6cf"; cx.lineWidth = 1.2; cx.beginPath(); cx.arc(n.x, n.y, n.r + 2.5, 0, 6.3); cx.stroke(); } });

      cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.lineWidth = 3; cx.strokeStyle = "rgba(14,12,11,.9)";
      cx.globalAlpha = 1; cx.font = "700 13px system-ui"; cx.strokeText(H0.label, H0.x, H0.y - 26); cx.fillStyle = "#f7d774"; cx.fillText(H0.label, H0.x, H0.y - 26);
      order.forEach(function (p) {   // pattern names: always whole, on two lines when one is too wide
        cx.globalAlpha = lit(p); cx.font = "600 " + (sw > 84 ? 11 : 10) + "px system-ui";
        var ls = fit(p.label, Math.max(48, sw * 2 - 34)), y = p.y - p.r - 7 - (ls.length - 1) * 12;
        cx.fillStyle = hover === p ? "#fff" : p.col; p.box = boxOf(ls, p.x, y, 12, "center");
        ls.forEach(function (tx, k) { cx.strokeText(tx, p.x, y + k * 12); cx.fillText(tx, p.x, y + k * 12); });
      });
      cx.font = "10px system-ui"; cx.textAlign = "left";
      N.forEach(function (n) {   // item names: beside the item, reaching over the next root, which hangs in the other band
        if (n === H0 || n.grp === "pattern") { return; }
        n.box = null;
        var show = hover === n || (hover && near(n)) || lab >= 70; if (!show) { return; }
        var lx = n.x + n.r + 6, ls = fit(n.label, Math.max(40, lab >= 70 ? Math.min(lab, W - lx - 6) : W - lx - 6)), y = n.y + 3.5 - (ls.length - 1) * 5.5;
        cx.globalAlpha = lit(n) * (hover === n ? 1 : 0.9); cx.fillStyle = hover === n ? "#fff" : n.col; n.box = boxOf(ls, lx, y, 11, "left");
        ls.forEach(function (tx, k) { cx.strokeText(tx, lx, y + k * 11); cx.fillText(tx, lx, y + k * 11); });
      });
      cx.textAlign = "center"; cx.globalAlpha = 1;
    }
    function pick(ev) { var rc = cv.getBoundingClientRect(), mx = ev.clientX - rc.left, my = ev.clientY - rc.top, best = null, bd = 1e9;
      N.forEach(function (n) { var d = Math.hypot(n.x - mx, n.y - my) - n.r; if (d < 9 && d < bd) { bd = d; best = n; } });
      if (!best) { N.forEach(function (n) { var b = n.box, d = Math.hypot(n.x - mx, n.y - my); if (b && mx >= b[0] && mx <= b[2] && my >= b[1] && my <= b[3] && d < bd) { bd = d; best = n; } }); }   // 1.5.0: a name is a way in too; where names overlap, the nearest item wins
      return { n: best, x: mx, y: my }; }
    cv.onmousemove = function (ev) {
      var p = pick(ev); hover = p.n; cv.style.cursor = hover ? "pointer" : "default";
      if (hover) { tip.innerHTML = '<b style="color:' + hover.col + '">' + esc(hover.label) + "</b><br>" + esc(hover.desc) + (hover.added ? "<br>New, first filed " + esc(hover.added) : "");
        tip.style.display = "block"; tip.style.left = Math.max(4, Math.min(W - 270, p.x + 14)) + "px"; tip.style.top = (p.y + 16) + "px"; } else { tip.style.display = "none"; }
      if (reduce) { draw(performance.now()); }
    };

    cv.setAttribute("tabindex", "0"); cv.setAttribute("role", "application");
    var kOrder = [H0].concat(order.reduce(function (acc, p) { return acc.concat([p], p.kids); }, []));
    cv.onkeydown = function (ev) {
      var k = ev.key, i = kOrder.indexOf(hover);
      if (k === "ArrowRight" || k === "ArrowDown") { hover = kOrder[(i + 1) % kOrder.length]; }
      else if (k === "ArrowLeft" || k === "ArrowUp") { hover = kOrder[(i - 1 + kOrder.length) % kOrder.length]; }
      else if ((k === "Enter" || k === " ") && hover && ctx && typeof ctx.detail === "function" && typeof r.detailFor === "function") { ev.preventDefault(); var sp = r.detailFor(hover.key || "hub"); if (sp) { ctx.detail(sp); } return; }
      else { return; }
      ev.preventDefault(); cv.setAttribute("aria-label", hover.label + ". " + hover.desc);
      tip.innerHTML = '<b style="color:' + hover.col + '">' + esc(hover.label) + "</b><br>" + esc(hover.desc); tip.style.display = "block";
      tip.style.left = Math.max(4, Math.min(W - 270, hover.x + 14)) + "px"; tip.style.top = (hover.y + 16) + "px";
      if (reduce) { draw(performance.now()); }
    };
    cv.onblur = function () { hover = null; tip.style.display = "none"; if (reduce) { draw(performance.now()); } };
    cv.onmouseleave = function () { hover = null; tip.style.display = "none"; if (reduce) { draw(performance.now()); } };
    cv.onclick = function (ev) {
      var n = pick(ev).n; if (!n || !ctx || typeof ctx.detail !== "function" || typeof r.detailFor !== "function") { return; }
      var sp = r.detailFor(n.key || "hub"); if (sp) { ctx.detail(sp); }
    };
    Array.prototype.forEach.call(el.querySelectorAll(".bg-grp"), function (b) {
      b.onclick = function () { var k = b.getAttribute("data-g"); run.filter = run.filter === k ? "" : k;
        Array.prototype.forEach.call(el.querySelectorAll(".bg-grp"), function (o) { o.className = "bg-grp" + (o.getAttribute("data-g") === run.filter ? " on" : ""); }); if (reduce) { draw(performance.now()); } };
    });
    if (typeof ResizeObserver === "function") { new ResizeObserver(function () { if (el._bgRun === run && cv.clientWidth !== W && layout() && reduce) { draw(performance.now()); } }).observe(cv); }
    if (typeof requestAnimationFrame === "function") { requestAnimationFrame(draw); }
  }





  var SER = ["#338CED", "#E76624", "#00A888", "#D28E05", "#E24D8B", "#0AAC23", "#9887EF", "#EB6263"];
  function series(el) {
    var out = SER.slice();
    try { var cs = window.getComputedStyle(el); for (var k = 0; k < 8; k++) { var v = cs.getPropertyValue("--ds-series-" + (k + 1)).trim(); if (/^#[0-9a-f]{6}$/i.test(v)) { out[k] = v; } } } catch (e) { /* tokens not loaded: fixed palette */ }
    return out;
  }
  var LEAF_MAX = 8;
  function nf(n) { return (+n || 0).toLocaleString("en-US"); }
  function day(d) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ""); return m ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+m[2] - 1] + " " + (+m[3]) + ", " + m[1] : ""; }
  function build(R, pal) {
    var nodes = [["Brain", "hub", 10, "Everything filed grows the Brain: " + nf(R.totals.sources) + " sources in " + nf(R.totals.areas) + " areas, plus " + nf(R.totals.packs) + " research packs.", "", "", "", "hub", "#f0b44c"]], edges = [];
    var areas = {}; (R.areas || []).forEach(function (a) { areas[a.id] = a; });
    var roots = (R.themes || []).map(function (t, i) { return { id: t.id, name: t.name, col: pal[i % 8], n: t.sources, desc: nf(t.sources) + " sources in " + t.areas.length + " areas" + (t.new ? ", " + t.new + " new" : ""),
      leaves: t.areas.map(function (id) { var a = areas[id]; return a ? { key: "area:" + id, label: a.name + " " + nf(a.sources), n: a.sources, added: a.new ? a.first : "",
        desc: nf(a.sources) + " sources: " + nf(a.shelf) + " on the shelf" + (a.held ? ", " + nf(a.held) + " waiting on a licence call" : "") + (a.waiting ? ", " + nf(a.waiting) + " not fetched yet" : "") + "." } : null; }).filter(Boolean) }; });
    if ((R.packs || []).length) {
      roots.push({ id: "packs", name: "Research packs", col: "#7A84A0", n: R.packs.length * 4, desc: R.packs.length + " research packs, each a checked reading list on one question",
        leaves: R.packs.slice().sort(function (a, b) { return (b.built || "").localeCompare(a.built || ""); }).map(function (p) { return { key: "pack:" + p.id, label: p.name, n: 3, added: p.new ? p.built : "", desc: "Research pack" + (p.built ? ", built " + day(p.built) : "") + "." }; }) });
    }
    if (R.brief) {
      var gl = R.brief.groups || {}, bc = R.brief.counts || {};
      roots.push({ id: "brief", name: "Second-brain R&D", col: "#A4ACC2", n: 20, desc: "The " + day(R.brief.as_of) + " second-brain research brief: " + (R.brief.patterns || []).length + " patterns",
        leaves: [{ key: "brief:patterns", label: (R.brief.patterns || []).length + " patterns", n: (R.brief.patterns || []).length, desc: (R.brief.patterns || []).join(", ") }].concat(Object.keys(bc).map(function (k) { return { key: "brief:" + k, label: (gl[k] || k) + " " + bc[k], n: bc[k], desc: bc[k] + " " + (gl[k] || k) + " from the brief" }; })) });
    }
    roots.forEach(function (t) {
      var ti = nodes.length; nodes.push([t.name, "pattern", Math.min(10, 2 + Math.log(1 + t.n) * 1.2), t.desc, "", "", t.id, "theme:" + t.id, t.col]); edges.push([0, ti]);
      var shown = t.leaves.slice(0, LEAF_MAX), rest = t.leaves.length - shown.length;
      shown.forEach(function (l) { var li = nodes.length; nodes.push([l.label, t.id, Math.min(7, 1 + Math.log(1 + l.n)), l.desc, l.added, "", t.id, l.key, t.col]); edges.push([ti, li]); });
      if (rest > 0) { var mi = nodes.length; nodes.push(["+" + rest + " more", t.id, 1.5, rest + " more in " + t.name + "; click to see them all", "", "", t.id, "theme:" + t.id, t.col]); edges.push([ti, mi]); }
    });
    return { nodes: nodes, edges: edges, hub: 0, roots: roots };
  }
  function details(R, roots) {
    var areas = {}; (R.areas || []).forEach(function (a) { areas[a.id] = a; });
    var stWord = { shelf: "On the shelf", held: "Waiting on a licence call", waiting: "Not fetched yet" };
    var areaRow = function (a) { return [a.name, nf(a.sources), nf(a.shelf), nf(a.held), nf(a.waiting), a.last ? day(a.last) : "–"]; };
    var head = ["Area", "Sources", "On shelf", "Waiting on Owner", "Not fetched", "Last filed"];
    var note = "From the Sources record" + (R.head ? " at " + String(R.head).split(" ")[0] : "") + ", mirrored to the NAS nightly.";
    return function (key) {
      var p = String(key || "").split(":"), kind = p[0], id = p.slice(1).join(":");
      if (kind === "hub" || kind === "all") {
        return { kind: "Research roots", title: "Everything filed", stats: [[nf(R.totals.sources), "sources"], [nf(R.totals.areas), "areas"], [nf(R.totals.packs), "research packs"]],
          table: { head: head, rows: (R.areas || []).slice().sort(function (a, b) { return b.sources - a.sources; }).map(areaRow) }, note: note };
      }
      if (kind === "theme") {
        var t = roots.filter(function (x) { return x.id === id; })[0]; if (!t) { return null; }
        if (id === "packs") { return { kind: "Research packs", title: "Research packs", stats: [[R.packs.length, "packs"]], table: { head: ["Pack", "Built"], rows: R.packs.map(function (x) { return [x.name, day(x.built) || "–"]; }) }, note: note }; }
        if (id === "brief") { return details(R, roots)("brief:"); }
        var as = t.leaves.map(function (l) { return areas[l.key.slice(5)]; }).filter(Boolean);
        return { kind: "Research theme", title: t.name, stats: [[nf(t.n), "sources"], [as.length, "areas"]], table: { head: head, rows: as.map(areaRow) }, note: note };
      }
      if (kind === "area") {
        var a = areas[id]; if (!a) { return null; }
        return { kind: "Subject area", title: a.name, badges: [a.new ? "New, first filed " + day(a.first) : "", a.errors ? a.errors + " fetch problems" : ""],
          stats: [[nf(a.sources), "sources"], [nf(a.shelf), "on the shelf"], [nf(a.held), "waiting on a licence call"], [nf(a.waiting), "not fetched yet"]],
          facts: [["First filed", day(a.first)], ["Last filed", day(a.last)], ["Main publishers", (a.publishers || []).join(", ")]],
          table: { title: "Sources, newest first", head: ["Title", "State", "Filed"], rows: (a.items || []).map(function (it) { return [it[0], stWord[it[1]] || it[1], day(it[2]) || "–"]; }) }, note: note };
      }
      if (kind === "pack") { var k = (R.packs || []).filter(function (x) { return x.id === id; })[0]; return k ? { kind: "Research pack", title: k.name, facts: [["Built", day(k.built)], ["Folder", "packs/" + k.id]], note: note } : null; }
      if (kind === "brief") { var b = R.brief || {}; return { kind: "Second-brain R&D", title: "The " + day(b.as_of) + " brief", facts: [["Read again", day(b.updated)]], lists: [["Patterns", b.patterns || []]], stats: Object.keys(b.counts || {}).map(function (g) { return [b.counts[g], (b.groups || {})[g] || g]; }), note: "The earlier hand-kept research graph; its details stay on the Second Brain R&D widgets." }; }
      if (kind === "kpi") {
        var pick = function (f) { return (R.areas || []).filter(f).sort(function (x, y) { return y.sources - x.sources; }).map(areaRow); };
        if (id === "held") { return { kind: "Research roots", title: "Waiting on a licence call", stats: [[nf(R.totals.held), "sources"]], text: [["Why", "These sources are link-only until Owner decides how an offline copy may be kept. Nothing is fetched for them."]], table: { head: head, rows: pick(function (a) { return a.held; }) }, note: note }; }
        if (id === "waiting") { return { kind: "Research roots", title: "Not fetched yet", stats: [[nf(R.totals.waiting), "sources"], [nf(R.totals.errors), "with a fetch problem"]], table: { head: head, rows: pick(function (a) { return a.waiting || a.errors; }) }, note: note }; }
        if (id === "new") { return { kind: "Research roots", title: "New in the last " + R.new_days + " days", table: { head: head, rows: pick(function (a) { return a.new; }) }, lists: [["Research packs", (R.packs || []).filter(function (x) { return x.new; }).map(function (x) { return x.name + ", built " + day(x.built); })]], note: note }; }
        return details(R, roots)("all:");
      }
      return null;
    };
  }

  ConucoWidgets.register("brain-graph", {
    render: function (el, data, ctx) {
      var R = data && data.research_roots;
      if (!R || !R.ok || !R.totals) {
        el._bgKey = null; el._bgRun = null;
        el.innerHTML = '<div class="ds-state"><span class="ds-state-ic">i</span><div><b>No research record yet</b><span>' + esc((R && R.note) || "The sources record is read from the NAS mirror every half hour; it is not available right now.") + "</span></div></div>";
        return;
      }
      var key = (R.head || "") + ":" + R.totals.sources + ":" + R.totals.packs;
      if (el._bgKey === key && el._bgRun && el.querySelector(".bg-roots")) { return; }   // already running this record
      el._bgKey = key;
      var pal = typeof window !== "undefined" ? series(el) : SER, g = build(R, pal);
      R.detailFor = details(R, g.roots);
      var T = R.totals, newA = (R.areas || []).filter(function (a) { return a.new; }), newP = (R.packs || []).filter(function (p) { return p.new; });
      var kpi = function (k, label, val, note, cls) { return '<button type="button" class="ds-kpi bg-kpi' + (cls ? " " + cls : "") + '" data-k="' + k + '"><span class="k-l">' + esc(label) + '</span><span class="k-v">' + esc(val) + '</span><span class="k-n">' + esc(note) + "</span></button>"; };
      el.innerHTML = '<div class="ds-kpis bg-kpis">' +
        kpi("all", "Sources filed", nf(T.sources), "in " + nf(T.areas) + " areas") +
        kpi("all", "On the shelf", nf(T.shelf), Math.round(100 * T.shelf / Math.max(1, T.sources)) + "% of all sources") +
        kpi("held", "Waiting on Owner", nf(T.held), "need a licence call", T.held ? "warn" : "") +
        kpi("waiting", "Not fetched yet", nf(T.waiting), T.errors ? nf(T.errors) + " with a fetch problem" : "none with a fetch problem", T.errors ? "warn" : "") +
        kpi("new", "New, last " + R.new_days + " days", nf(newA.length + newP.length), newA.length ? newA.map(function (a) { return a.name; }).slice(0, 2).join(", ") : "nothing new filed") + "</div>" +
        '<div class="bg-leg">' + g.roots.map(function (t) { return '<button type="button" class="bg-grp" data-g="' + esc(t.id) + '"><i style="background:' + t.col + '"></i>' + esc(t.name) + "</button>"; }).join("") +
        (newA.length + newP.length ? '<span><i class="bg-ring"></i>new in the last ' + R.new_days + " days</span>" : "") + "</div>" +
        '<div class="bg-wrap"><canvas class="bg-roots" aria-label="Research roots: the Brain on top, research themes as main roots, subject areas under them"></canvas><div class="bg-tip"></div></div>' +
        '<div class="bg-note">From ' + nf(T.sources) + " sources filed through " + esc(day(R.as_of)) + " in the Sources record. Each theme is a main root; each subject area hangs under its theme, sized by how many sources it holds. Hover to light a root; click a light or its name for its sources.</div>";
      Array.prototype.forEach.call(el.querySelectorAll(".bg-kpi"), function (b) { b.onclick = function () { if (ctx && typeof ctx.detail === "function") { var sp = R.detailFor("kpi:" + b.getAttribute("data-k")); if (sp) { ctx.detail(sp); } } }; });
      if (typeof document !== "undefined" && typeof window !== "undefined") { try { start(el, R, g, ctx); } catch (e) { if (typeof console !== "undefined") { console.warn("research roots:", e && e.message); } } }
    }
  });
})();
