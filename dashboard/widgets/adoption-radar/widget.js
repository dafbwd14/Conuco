








(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var DAY = 864e5;
  var COL = { seed: "#5aa7ff", site: "#a98bff", pending: "#f7d774", verified: "#8fd16a", adopted: "#f0b44c", failed: "#7c8194" };
  var STAGES = [["seed", "Seeds in the soil"], ["pending", "Breaking the surface"], ["verified", "Verified sprouts"], ["adopted", "Adopted"], ["failed", "Did not take"]];

  function weight(it) {
    var w = 0, srcs = {};
    arr(it.sightings).forEach(function (s) {
      if (srcs[s.source]) return; srcs[s.source] = 1;
      w += s.verified || s.kind === "partner" ? 2 : 1;
    });
    return w;
  }
  function verifiedCount(it) { var n = 0, seen = {}; arr(it.sightings).forEach(function (s) { if ((s.verified || s.kind === "partner") && !seen[s.source]) { seen[s.source] = 1; n++; } }); return n; }
  function stageOf(x) { return x.v >= 2 || x.it.verdict === "PASS" ? "verified" : x.it.verdict === "FAIL" ? "failed" : x.it.verdict === "PENDING" ? "pending" : "seed"; }
  function short(t) { var m = /^(?:Scout intake|X intake|Reddit intake|Scout|SCOUT|Candidate idea)\s*:\s*(?:X post\s*)?(.*)$/i.exec(t || ""); var r = m ? m[1] : (t || ""); r = r.replace(/^\((.*)\)$/, "$1"); return r.length > 60 ? r.slice(0, 57) + "..." : r; }

  function radarSpec(x) {
    var it = x.it;
    return { kind: "Idea", id: it.id, title: it.title, state: x.v >= 2 ? "green" : x.stale ? "grey" : "amber",
      badges: [x.v >= 2 || it.verdict === "PASS" ? "verified" : x.stale ? "stale (over 30 days)" : "watching", x.v + " verified source" + (x.v === 1 ? "" : "s")],
      stats: [[x.w, "weight"], [arr(it.sightings).length, "sightings"]], facts: [["First seen", it.first_seen], ["Last seen", it.last_seen], ["Verdict", it.verdict], ["Card", it.card]],
      table: { title: "Sightings", head: ["When", "Source", "Kind", "Verified"], rows: arr(it.sightings).map(function (s) { return [s.at || "", s.source || "", s.kind || "", s.verified ? "yes" : ""]; }) },
      cards: it.card && /^TKT-\d+$/.test(it.card) ? [it.card] : [] };
  }
  function adoptSpec(a) {
    return { kind: "Adoption", id: a.id, title: a.title, state: "green", facts: [["When", a.at], ["Status", a.status], ["Recorded in", a.via === "QUEUE" ? "approvals queue" : "work board"]], cards: /^TKT-\d+$/.test(a.card || "") ? [a.card] : [] };
  }

  var spr = {};
  function sprite(col) {
    if (spr[col]) { return spr[col]; }
    var c = document.createElement("canvas"); c.width = c.height = 64; var g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, "#fff"); gr.addColorStop(0.22, col); gr.addColorStop(1, col); g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    g.globalCompositeOperation = "destination-in"; var m = g.createRadialGradient(32, 32, 0, 32, 32, 32); m.addColorStop(0, "rgba(0,0,0,1)"); m.addColorStop(0.3, "rgba(0,0,0,.8)"); m.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = m; g.fillRect(0, 0, 64, 64);
    spr[col] = c; return c;
  }

  function startBed(el, items, adopted, ctx) {
    var cv = el.querySelector(".ar-bed"), tip = el.querySelector(".ar-tip");
    if (!cv || typeof cv.getContext !== "function") { return; }
    var cx = cv.getContext("2d"), run = {}; el._arRun = run;
    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var now = Date.now(), day = function (s) { var t = Date.parse(s || ""); return isNaN(t) ? null : Math.floor(t / DAY); };
    var G = [];   // glyphs
    items.forEach(function (x) { var d = day(x.it.first_seen || x.it.last_seen); if (d == null) { return; } var st = stageOf(x), k0 = arr(x.it.sightings)[0] || {};
      G.push({ x: x, st: st, d: d, col: st === "seed" ? (k0.kind === "site" ? COL.site : COL.seed) : COL[st], fresh: (now - Date.parse(x.it.last_seen || x.it.first_seen)) / DAY <= 7, ph: Math.random() * 6.28 }); });
    adopted.forEach(function (a) { var d = day(a.at); if (d != null) { G.push({ a: a, st: "adopted", d: d, col: COL.adopted, fresh: (now - Date.parse(a.at)) / DAY <= 7, ph: Math.random() * 6.28 }); } });
    var d0 = Math.min.apply(null, G.map(function (g) { return g.d; }).concat([Math.floor(now / DAY) - 28])), d1 = Math.floor(now / DAY);
    var W = 0, H = 0, dpr = 1, GY = 0, hover = null, t0 = performance.now(), stars = [];
    for (var i = 0; i < 60; i++) { stars.push([Math.random(), Math.random(), Math.random() * 6.28]); }
    function layout() {
      dpr = window.devicePixelRatio || 1; W = cv.clientWidth; H = cv.clientHeight; if (!W || !H) { return false; }
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); GY = Math.round(H * 0.6);
      var pl = 34, pr = 26, span = Math.max(1, d1 - d0), dw = (W - pl - pr) / span, cnt = {};
      G.forEach(function (g) {
        var key = g.d + ":" + (g.st === "seed" || g.st === "failed" ? "s" : g.st), k = cnt[key] = (cnt[key] || 0) + 1; k--;
        var bx = pl + (g.d - d0) * dw, per = Math.max(2, Math.min(6, Math.floor(dw / 7)));
        if (g.st === "seed" || g.st === "failed") { g.px = bx + ((k % per) - (per - 1) / 2) * 7; g.py = GY + 20 + Math.floor(k / per) * 15 + (k % 2) * 4; g.tx = g.px; g.ty = g.py; }
        else if (g.st === "pending") { g.px = bx + ((k % 5) - 2) * 7; g.py = GY; g.h = 9; }
        else if (g.st === "verified") { g.px = bx + ((k % 9) - 4) * Math.min(7, Math.max(4, dw / 9)); g.py = GY; g.h = (GY - 70) * (0.16 + 0.085 * (k % 5) + 0.035 * Math.min(g.x.w, 6)); }
        else { g.px = bx + (k % 3 - 1) * 16; g.py = GY; g.h = (GY - 70) * (0.74 + 0.1 * (k % 3) + 0.05 * ((g.d * 7) % 3)); }
        if (g.h) { g.tx = g.px; g.ty = g.py - g.h; }
      });
      return true;
    }
    function lit(g) { return (!run.filter || run.filter === g.st) ? 1 : 0.13; }
    function draw(tnow) {
      if (el._arRun !== run) { return; }
      if (!cv.isConnected) { el._arRun = null; return; }
      if (!W || cv.clientWidth !== W) { if (!layout()) { if (!reduce) { requestAnimationFrame(draw); } return; } }
      var t = reduce ? 0 : (tnow - t0) / 1000;
      cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H);
      var sky = cx.createLinearGradient(0, 0, 0, GY); sky.addColorStop(0, "#0b0d1e"); sky.addColorStop(1, "#171b3a"); cx.fillStyle = sky; cx.fillRect(0, 0, W, GY);
      stars.forEach(function (s) { cx.globalAlpha = 0.2 + 0.3 * Math.sin(t * 0.8 + s[2]); cx.fillStyle = "#cfd8ff"; cx.fillRect(s[0] * W, s[1] * GY * 0.8, 1.2, 1.2); }); cx.globalAlpha = 1;
      var soil = cx.createLinearGradient(0, GY, 0, H); soil.addColorStop(0, "#2b2116"); soil.addColorStop(0.5, "#1b1510"); soil.addColorStop(1, "#100d0b"); cx.fillStyle = soil; cx.fillRect(0, GY, W, H - GY);
      var gl = cx.createLinearGradient(0, GY - 14, 0, GY + 6); gl.addColorStop(0, "rgba(143,209,106,0)"); gl.addColorStop(0.75, "rgba(143,209,106,.28)"); gl.addColorStop(1, "rgba(143,209,106,0)"); cx.fillStyle = gl; cx.fillRect(0, GY - 14, W, 20);
      cx.strokeStyle = "rgba(143,209,106,.55)"; cx.lineWidth = 1.2; cx.beginPath(); cx.moveTo(0, GY); cx.lineTo(W, GY); cx.stroke();

      var pl = 34, pr = 26, span = Math.max(1, d1 - d0), dw = (W - pl - pr) / span; cx.font = "10px ui-monospace,monospace"; cx.textAlign = "center";
      for (var d = d0; d <= d1; d++) { var dd = new Date(d * DAY); if (dd.getUTCDay() === 1 || d === d1) { var xx = pl + (d - d0) * dw; cx.strokeStyle = "rgba(160,175,220,.10)"; cx.beginPath(); cx.moveTo(xx, 8); cx.lineTo(xx, H - 20); cx.stroke();
        cx.fillStyle = "#8a90a6"; cx.fillText(d === d1 ? "today" : (dd.getUTCMonth() + 1) + "/" + dd.getUTCDate(), xx, H - 6); } }
      cx.textAlign = "left"; cx.fillStyle = "rgba(138,144,166,.8)"; cx.fillText("sprouts", 6, GY - 8); cx.fillText("soil", 6, GY + 14);

      cx.lineCap = "round";
      G.forEach(function (g) {
        if (!g.h) { return; }
        var a = lit(g) * (g.x && g.x.stale ? 0.45 : 1), sway = Math.sin(t * 0.9 + g.ph) * (g.st === "adopted" ? 3 : 2), tx = g.px + sway; g.tx = tx;
        cx.globalAlpha = a; cx.strokeStyle = g.st === "adopted" ? "#caa55a" : g.st === "pending" ? "#b9a55a" : "#5fa04a"; cx.lineWidth = g.st === "adopted" ? 2.6 : 1.3;
        cx.beginPath(); cx.moveTo(g.px, g.py); cx.quadraticCurveTo(g.px, g.py - g.h * 0.6, tx, g.ty); cx.stroke();
        if (g.st !== "pending") { cx.fillStyle = g.st === "adopted" ? "#6fae55" : "#7cc46b"; var n = g.st === "adopted" ? 3 : 1;
          for (var j = 0; j < n; j++) { var ly = g.ty + g.h * (0.18 + j * 0.22), lx = g.px + (tx - g.px) * (1 - (0.18 + j * 0.22)), s = g.st === "adopted" ? 7 : 4.5;
            cx.beginPath(); cx.ellipse(lx - s, ly, s, s * 0.42, -0.5, 0, 6.3); cx.fill(); cx.beginPath(); cx.ellipse(lx + s, ly, s, s * 0.42, 0.5, 0, 6.3); cx.fill(); } }
      });
      cx.globalCompositeOperation = "lighter";
      G.forEach(function (g) {
        var a = lit(g) * (g.x && g.x.stale ? 0.4 : 1), pulse = g.fresh ? 1 + 0.35 * Math.sin(t * 2.4 + g.ph) : 1;
        var z = (g.st === "adopted" ? 15 : g.st === "verified" ? 7 + Math.min(g.x.w, 6) * 0.6 : g.st === "pending" ? 6 : g.st === "failed" ? 5 : 7.5) * pulse * (hover === g ? 1.7 : 1);
        cx.globalAlpha = a * (g.st === "failed" ? 0.5 : g.st === "seed" ? 0.8 : 1); cx.drawImage(sprite(g.col), g.tx - z, g.ty - z, z * 2, z * 2);
        if (g.st === "adopted") { for (var j = 0; j < 5; j++) { var an = j * 1.257 + t * 0.3, zz = 8; cx.globalAlpha = a * 0.7; cx.drawImage(sprite("#8fd16a"), g.tx + Math.cos(an) * 11 - zz, g.ty + Math.sin(an) * 8 - zz, zz * 2, zz * 2); } }
      });
      cx.globalCompositeOperation = "source-over"; cx.globalAlpha = 1; cx.textAlign = "center"; cx.font = "600 10.5px system-ui";

      G.filter(function (g) { return g.st === "adopted"; }).sort(function (p, q) { return q.tx - p.tx; }).slice(0, 8).forEach(function (g, i) {
        var txt = String(g.a.title || "").replace(/^(ADOPT-?\d*|BUILD)\s*:\s*/i, ""); if (txt.length > 40) { txt = txt.slice(0, 38) + "…"; }
        var ly = 18 + i * 15, wx = cx.measureText(txt).width, right = g.tx > W * 0.55, lx = right ? Math.max(wx + 60, g.tx - 26 - i * 10) : Math.min(W - wx - 10, g.tx + 26 + i * 10);
        cx.globalAlpha = lit(g) * (hover === g ? 1 : 0.85); cx.strokeStyle = "rgba(240,180,76,.35)"; cx.lineWidth = 1; cx.beginPath(); cx.moveTo(g.tx, g.ty - 14); cx.lineTo(g.tx, ly - 3); cx.lineTo(lx + (right ? 3 : -3), ly - 3); cx.stroke();
        cx.textAlign = right ? "right" : "left"; cx.lineWidth = 3; cx.strokeStyle = "rgba(11,13,30,.9)"; cx.strokeText(txt, lx, ly); cx.fillStyle = hover === g ? "#fff" : COL.adopted; cx.fillText(txt, lx, ly);
      });
      cx.globalAlpha = 1;
      if (!reduce) { requestAnimationFrame(draw); }
    }
    function pick(ev) {
      var rc = cv.getBoundingClientRect(), mx = ev.clientX - rc.left, my = ev.clientY - rc.top, best = null, bd = 11;
      G.forEach(function (g) { if (run.filter && run.filter !== g.st) { return; } var d = Math.hypot(g.tx - mx, g.ty - my); if (d < bd) { bd = d; best = g; } });
      return { g: best, x: mx, y: my };
    }
    cv.onmousemove = function (ev) {
      var p = pick(ev); hover = p.g; cv.style.cursor = hover ? "pointer" : "default";
      if (hover) {
        var it = hover.x && hover.x.it, a = hover.a;
        tip.innerHTML = a ? '<b style="color:' + COL.adopted + '">' + esc(a.title) + "</b><br>adopted " + esc(a.at) + " · " + esc(a.id)
          : '<b style="color:' + hover.col + '">' + esc(short(it.title)) + "</b><br>" + esc({ seed: "seed in the soil", pending: "pending", verified: "verified", failed: "did not take" }[hover.st]) + (hover.x.stale ? ", stale" : "") +
            " · weight " + hover.x.w + "<br>first seen " + esc(it.first_seen || "") + " · " + esc(arr(it.sightings).map(function (s) { return s.source; }).filter(Boolean).slice(0, 3).join(", "));
        tip.style.display = "block"; tip.style.left = Math.max(4, Math.min(W - 250, p.x + 14)) + "px"; tip.style.top = Math.max(4, p.y - 54) + "px";
      } else { tip.style.display = "none"; }
      if (reduce) { draw(performance.now()); }
    };
    cv.onmouseleave = function () { hover = null; tip.style.display = "none"; if (reduce) { draw(performance.now()); } };
    cv.onclick = function (ev) { var g = pick(ev).g; if (g && ctx && typeof ctx.detail === "function") { ctx.detail(g.a ? adoptSpec(g.a) : radarSpec(g.x)); } };
    Array.prototype.forEach.call(el.querySelectorAll(".ar-stage"), function (b) {
      b.onclick = function () { var s = b.getAttribute("data-s"); run.filter = run.filter === s ? "" : s;
        Array.prototype.forEach.call(el.querySelectorAll(".ar-stage"), function (o) { o.className = "ar-stage" + (o.getAttribute("data-s") === run.filter ? " on" : ""); }); if (reduce) { draw(performance.now()); } };
    });
    if (typeof ResizeObserver === "function") { new ResizeObserver(function () { if (el._arRun === run && layout() && reduce) { draw(performance.now()); } }).observe(cv); }
    if (typeof requestAnimationFrame === "function") { requestAnimationFrame(draw); }
  }

  ConucoWidgets.register("adoption-radar", {
    render: function (el, data, ctx) {
      var d = data.adoption;
      if (!d || !Array.isArray(d.items)) { el.innerHTML = '<div class="w-empty">Radar feed not available yet (intake export in the data folder).</div>'; return; }
      var items = arr(d.items).map(function (it) {
        var age = (Date.now() - Date.parse(it.last_seen || it.first_seen || 0)) / DAY;
        return { it: it, w: weight(it), v: verifiedCount(it), stale: age > 30 };
      });
      var ready = items.filter(function (x) { return x.v >= 2 || x.it.verdict === "PASS"; });
      var adopted = arr(d.adopted), wk = function (ds) { var t = Date.parse(ds || ""); return isNaN(t) ? null : Math.floor((Date.now() - t) / (7 * DAY)); };
      var weeks = [0, 0, 0, 0]; adopted.forEach(function (a) { var k = wk(a.at); if (k != null && k >= 0 && k < 4) { weeks[k]++; } });
      var thisWeek = items.filter(function (x) { return wk(x.it.last_seen) === 0; }).length;
      var wlabel = function (i) { var t = new Date(Date.now() - (i * 7 + 6) * DAY); return (t.getMonth() + 1) + "/" + t.getDate(); };
      var kpi = function (n, l) { return '<div class="ar-kpi"><b>' + n + "</b><span>" + l + "</span></div>"; };
      var head = '<div class="ar-kpis">' + kpi(items.length, "ideas tracked") + kpi(thisWeek, "new in 7 days") + kpi(ready.length, "verified") + kpi(adopted.length, "adopted") +
        '<div class="ar-kpi ar-weeks">' + [3, 2, 1, 0].map(function (i) { return '<span title="week of ' + wlabel(i) + '"><em>' + weeks[i] + '</em><i style="height:' + (4 + weeks[i] * 10) + 'px"></i><small>' + wlabel(i) + "</small></span>"; }).join("") + '<span class="ar-wl">adopted per week</span></div></div>';
      var n = { seed: 0, pending: 0, verified: 0, failed: 0, adopted: adopted.length }; items.forEach(function (x) { n[stageOf(x)]++; });
      var stages = '<div class="ar-stages">' + STAGES.map(function (s) { return '<button type="button" class="ar-stage" data-s="' + s[0] + '"><i style="background:' + COL[s[0]] + '"></i>' + s[1] + " <b>" + n[s[0]] + "</b></button>"; }).join("") +
        '<span class="ar-key"><i style="background:' + COL.seed + '"></i>from an account <i style="background:' + COL.site + '"></i>from a site</span></div>';
      var bed = '<div class="ar-bedwrap"><canvas class="ar-bed" aria-label="Seed bed: every idea planted on the day it was first seen; seeds in the soil, verified sprouts, adopted plants"></canvas><div class="ar-tip"></div></div>';
      var acards = adopted.slice(0, 6).map(function (a) {
        return '<div class="ar-acard"' + dt(adoptSpec(a)) + '><span class="ar-at">' + esc(a.at) + '</span><span class="ar-t">' + esc(String(a.title || "").replace(/^(ADOPT-?\d*|BUILD)\s*:\s*/i, "")) + '</span><span class="ar-id">' + esc(a.id) + "</span></div>";
      }).join("");
      var recent = ready.slice().sort(function (x, y) { return String(y.it.last_seen).localeCompare(String(x.it.last_seen)); });
      var chips = recent.slice(0, 12).map(function (x) { return '<span class="ar-chip"' + dt(radarSpec(x)) + ">" + esc(short(x.it.title)) + "</span>"; }).join("") +
        (recent.length > 12 ? '<span class="ar-chip ar-more"' + dt({ kind: "Verified ideas", title: recent.length + " verified ideas", table: { title: "All verified ideas", head: ["Card", "Idea", "Seen"], rows: recent.map(function (x) { return [x.it.card || x.it.id, x.it.title, x.it.last_seen || ""]; }) } }) + ">+" + (recent.length - 12) + " more</span>" : "");
      var srcN = {}; items.forEach(function (x) { var s0 = arr(x.it.sightings)[0]; if (s0 && s0.kind === "account") { srcN[s0.source] = (srcN[s0.source] || 0) + 1; } });
      var srcs = Object.keys(srcN).sort(function (p, q) { return srcN[q] - srcN[p]; }).slice(0, 10).map(function (k) { return '<span class="ar-chip ar-src">@' + esc(k) + (srcN[k] > 1 ? " <b>" + srcN[k] + "</b>" : "") + "</span>"; }).join("");
      el.innerHTML = head + stages + bed +
        '<div class="ar-cols"><div><div class="w-sub">Adopted</div><div class="ar-agrid">' + (acards || '<div class="w-muted">None recorded yet.</div>') + "</div></div>" +
        '<div><div class="w-sub">Verified ideas <small>' + recent.length + '</small></div><div class="ar-chips">' + (chips || '<span class="w-muted">None yet.</span>') + "</div>" +
        (srcs ? '<div class="w-sub">Top accounts</div><div class="ar-chips">' + srcs + "</div>" : "") + "</div></div>" +
        '<div class="w-foot">Read left to right in time: each idea is planted on the day it was first seen. Seeds in the soil are spotted, sprouts are verified (taller = more weight), grown plants with a gold crown are adoptions. Dim = no sighting in 30 days; pulsing = seen in the last 7 days.' +
        (d.source ? " Feed: " + esc(d.source) + ". Ideas reach the approvals board through the runner job, not from this panel." : "") + "</div>";
      if (typeof document !== "undefined" && typeof window !== "undefined") { try { startBed(el, items, adopted, ctx); } catch (e) { if (typeof console !== "undefined") { console.warn("seed bed:", e && e.message); } } }
    }
  });
})();
