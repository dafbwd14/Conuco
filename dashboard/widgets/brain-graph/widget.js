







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
    var N = g.nodes.map(function (n, i) { return { i: i, label: String(n[0] || ""), grp: n[1], w: +n[2] || 5, desc: String(n[3] || ""), added: n[4] || "", src: n[5] || "", col: COL[n[1]] || "#888", nb: [], kids: [], ph: Math.random() * 6.28, bloom: 0 }; });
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
    function lit(n) { if (run.filter && n.grp !== run.filter && n !== H0) { return 0.14; } if (hover && !near(n)) { return 0.28; } return 1; }
    function curve(a, b) { var up = a.y < b.y ? a : b, dn = a.y < b.y ? b : a, my = (up.y + dn.y) / 2; cx.beginPath(); cx.moveTo(up.x, up.y); cx.bezierCurveTo(up.x, my, dn.x, my, dn.x, dn.y); cx.stroke(); }
    function ptOn(a, b, u) { var up = a.y < b.y ? a : b, dn = a.y < b.y ? b : a, my = (up.y + dn.y) / 2, t = a === up ? u : 1 - u, q = 1 - t;
      return { x: q * q * q * up.x + 3 * q * q * t * up.x + 3 * q * t * t * dn.x + t * t * t * dn.x, y: q * q * q * up.y + 3 * q * q * t * my + 3 * q * t * t * my + t * t * t * dn.y }; }
    function fire() {
      var pool = N.filter(function (n) { return n !== H0 && (!run.filter || n.grp === run.filter); }); if (!pool.length) { return; }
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
      if (hover) { tip.innerHTML = '<b style="color:' + hover.col + '">' + esc(hover.label) + "</b><br>" + esc((g.groups || {})[hover.grp] || hover.grp) + (hover === H0 ? " · hub" : "") + (hover.added ? " · added " + esc(hover.added) : "") + " · " + hover.nb.length + " links<br>" + esc(hover.desc) + (hover.src ? '<br><span class="bg-src">' + esc(hover.src) + "</span>" : "");
        tip.style.display = "block"; tip.style.left = Math.max(4, Math.min(W - 270, p.x + 14)) + "px"; tip.style.top = (p.y + 16) + "px"; } else { tip.style.display = "none"; }
      if (reduce) { draw(performance.now()); }
    };
    cv.onmouseleave = function () { hover = null; tip.style.display = "none"; if (reduce) { draw(performance.now()); } };
    cv.onclick = function (ev) {
      var n = pick(ev).n; if (!n || !ctx || typeof ctx.detail !== "function") { return; }
      ctx.detail({ kind: "Research node", title: n.label, badges: [(g.groups || {})[n.grp] || n.grp, n === H0 ? "hub" : "", n.added ? "new " + n.added : ""].filter(Boolean),
        stats: [[n.nb.length, "connections"], [n.w, "weight"]], text: [["What it is", n.desc]].concat(n.src ? [["Source", n.src]] : []),
        lists: [["Connected to", n.nb.map(function (m) { return m.label + " (" + ((g.groups || {})[m.grp] || m.grp) + ")"; })]],
        note: (r.label || "Second Brain R&D") + (r.updated ? ", updated " + r.updated : "") + "." });
    };
    Array.prototype.forEach.call(el.querySelectorAll(".bg-grp"), function (b) {
      b.onclick = function () { var k = b.getAttribute("data-g"); run.filter = run.filter === k ? "" : k;
        Array.prototype.forEach.call(el.querySelectorAll(".bg-grp"), function (o) { o.className = "bg-grp" + (o.getAttribute("data-g") === run.filter ? " on" : ""); }); if (reduce) { draw(performance.now()); } };
    });
    if (typeof ResizeObserver === "function") { new ResizeObserver(function () { if (el._bgRun === run && cv.clientWidth !== W && layout() && reduce) { draw(performance.now()); } }).observe(cv); }
    if (typeof requestAnimationFrame === "function") { requestAnimationFrame(draw); }
  }

  ConucoWidgets.register("brain-graph", {
    render: function (el, data, ctx) {
      var r = data.brain_rd, g = r && r.graph;
      if (!g || !g.nodes) { return none(el, "Research graph"); }
      var key = (r.as_of || "") + ":" + (r.updated || "") + ":" + g.nodes.length + ":" + (g.edges || []).length;
      if (el._bgKey === key && el._bgRun && el.querySelector(".bg-roots")) { return; }   // already running this graph
      el._bgKey = key;
      var cnt = {}, fresh = 0; g.nodes.forEach(function (n) { cnt[n[1]] = (cnt[n[1]] || 0) + 1; if (n[4]) { fresh++; } });
      el.innerHTML = '<div class="bg-leg">' + Object.keys(g.groups || {}).map(function (k) { return '<button type="button" class="bg-grp" data-g="' + esc(k) + '"><i style="background:' + (COL[k] || "#888") + '"></i>' + esc(g.groups[k]) + " <b>" + (cnt[k] || 0) + "</b></button>"; }).join("") +
        (fresh ? '<span><i class="bg-ring"></i>new since the brief (' + fresh + ")</span>" : "") + "</div>" +
        '<div class="bg-wrap"><canvas class="bg-roots" aria-label="Research roots: the Brain on top, patterns as main roots, repos, apps, specs and articles under the pattern they support"></canvas><div class="bg-tip"></div></div>' +
        '<div class="bg-note">Research is what the Brain grows from: the Brain on top, the patterns as its main roots, and each repo, app, memory spec and article under the pattern it supports. Every line is a real link. From the 2026-11-05 brief plus the research read on ' + esc(r.updated || "") + "; links not yet read are not shown. Hover to light connections; click a light or its name for the card.</div>";
      if (typeof document !== "undefined" && typeof window !== "undefined") { try { start(el, r, g, ctx); } catch (e) { if (typeof console !== "undefined") { console.warn("research roots:", e && e.message); } } }
    }
  });
})();
