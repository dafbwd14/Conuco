
(function () {
  "use strict";

  var rawFetch = window.fetch.bind(window);
  window.fetch = function (url, opt) {
    return rawFetch(url, opt).then(function (r) { if (r.status === 401 && String(url).indexOf("/api/auth/") !== 0) { location.href = "/login"; } return r; });
  };
  rawFetch("/healthz", {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (h) {
    if (!h.sign_in) { return; }
    rawFetch("/api/auth/state", {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (st) {
      var top = document.querySelector("header.top"), clock = document.getElementById("clock");
      if (!top || !st.signed_in) { return; }
      var box = document.createElement("span");
      box.className = "whoami";
      box.textContent = st.name + " (" + (st.label || st.role) + ") ";
      var out = document.createElement("button");
      out.className = "treebtn";
      out.textContent = "Sign out";
      out.onclick = function () { rawFetch("/api/auth/logout", {method: "POST", headers: {"X-Conuco": "1"}}).then(function () { location.href = "/login"; }); };
      box.appendChild(out);
      top.insertBefore(box, clock);
      var va = document.querySelector(".viewas");
      if (va) { va.style.display = "none"; }   // roles are enforced by the server now, not previewed
    });
  });
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); };


  var PK_IC = {
    board: '<rect x="3" y="4" width="5" height="16" rx="1"/><rect x="10" y="4" width="5" height="11" rx="1"/><rect x="17" y="4" width="4" height="7" rx="1"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6 6 0 0 1 3.5 5.5"/>',
    doc: '<path d="M6 2h8l5 5v15H6z"/><path d="M14 2v5h5M9 13h7M9 17h7"/>',
    book: '<path d="M4 4h6a3 3 0 0 1 3 3v14a2 2 0 0 0-2-2H4zM20 4h-5a2 2 0 0 0-2 2v15a2 2 0 0 1 2-2h5z"/>',
    palette: '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 2-2s-1-1.5-1-2.5S14 15 15 15h2a4 4 0 0 0 4-4c0-4.4-4-8-9-8z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    inbox: '<path d="M3 13l3-8h12l3 8v6H3z"/><path d="M3 13h5l1.5 2.5h5L16 13h5"/>',
    sprout: '<path d="M12 21v-8M12 13c0-4-3-6-7-6 0 4 3 6 7 6zM12 11c0-4 3-7 7-7 0 4-3 7-7 7z"/>',
    shield: '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M9 12l2 2 4-4"/>',
    refresh: '<path d="M20 11a8 8 0 0 0-14.5-4.5L3 9M4 13a8 8 0 0 0 14.5 4.5L21 15"/><path d="M3 4v5h5M21 20v-5h-5"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
    chat: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    trend: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    gauge: '<path d="M4 18a8 8 0 1 1 16 0"/><path d="M12 18l4-6"/>',
    coin: '<circle cx="12" cy="12" r="9"/><path d="M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-3 .8-3 2s1.3 1.7 3 2 3 .8 3 2-1.3 2-3 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2"/>',
    link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    tree: '<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M12 7.5v5M12 12.5L5 16.5M12 12.5l7 4"/>',
    layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l6-6"/>',
    alert: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    check: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 12l3 3 5-6"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    server: '<rect x="3" y="4" width="18" height="7" rx="1.5"/><rect x="3" y="13" width="18" height="7" rx="1.5"/><path d="M7 7.5h.01M7 16.5h.01"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9z"/>',
    code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
    key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
    power: '<path d="M12 2v10"/><path d="M6.3 6.3a8 8 0 1 0 11.4 0"/>'
  };
  var PK_ICON_OF = {work: "board", usage: "chart", roster: "users", docs: "doc", runbook: "book", branding: "palette", intake: "inbox",
    seeds: "sprout", roles: "shield", friends: "users", updates: "refresh", upscaler: "spark", console: "chat", investments: "trend",
    metrics: "gauge", "usage-cost": "coin", bridge: "link", "conuco-console": "cpu", training: "cpu", bots: "tree", brain: "layers",
    "lessons-exchange": "book", radar: "radar", incidents: "alert", board: "check", jobs: "clock", hardware: "server", sites: "globe",
    infra: "code", integrations: "key", accounts: "users", "farm-ops": "power"};
  function pkIcon(id) { return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + (PK_IC[PK_ICON_OF[id]] || PK_IC.layers) + "</svg>"; }
  function pkCards(d, onOf) {
    var h = '<div class="pk-filter" role="group" aria-label="Show">' + [["all", "All"], ["on", "On"], ["off", "Off"], ["setup", "Needs setup"]].map(function (f, i) {
      return '<button type="button" class="pk-chip' + (i ? "" : " sel") + '" data-pkf="' + f[0] + '">' + f[1] + "</button>"; }).join("") + "</div>";
    (d.groups || []).forEach(function (g) {
      var items = g.items || [], n = items.filter(function (x) { return onOf(g, x); }).length;
      h += '<section class="pk-group" data-pkg="' + esc(g.id) + '"><div class="pk-head"><h3>' + esc(g.label) + '</h3><span class="pk-count" data-pkn>' + n + " of " + items.length + ' on</span></div><div class="pk-grid">';
      h += items.map(function (x) {
        var on = onOf(g, x), setup = !!x.needs && !x.ready;
        return '<div class="pk-card' + (on ? " on" : "") + '" data-pkc="' + esc(x.id) + '" data-setup="' + (setup ? 1 : 0) + '">' +
          '<div class="pk-ic">' + pkIcon(x.id) + '</div><div class="pk-txt"><div class="pk-name">' + esc(x.label) + "</div>" +
          '<div class="pk-about">' + esc(x.about || "") + "</div>" +
          (setup ? '<div class="pk-badge need" title="Needs ' + esc(x.needs) + '">Needs setup</div><div class="pk-need">Needs ' + esc(x.needs) + "</div>"
                 : '<div class="pk-badge ok">' + (x.needs ? "Ready on this machine" : "Works out of the box") + "</div>") +
          '</div><label class="pk-sw"><input type="checkbox" role="switch" data-pk="' + esc(x.id) + '" aria-label="Show ' + esc(x.label) + '"' + (on ? " checked" : "") + '><span aria-hidden="true"></span></label></div>';
      }).join("") + "</div></section>";
    });
    return '<div class="pk">' + h + "</div>";
  }
  function pkWire(root, onChange) {
    var cards = Array.prototype.slice.call(root.querySelectorAll(".pk-card"));
    var recount = function () {
      Array.prototype.forEach.call(root.querySelectorAll(".pk-group"), function (s) {
        var c = s.querySelectorAll("[data-pk]"), n = Array.prototype.filter.call(c, function (i) { return i.checked; }).length, t = s.querySelector("[data-pkn]");
        if (t) { t.textContent = n + " of " + c.length + " on"; }
      });
    };
    cards.forEach(function (c) {
      var box = c.querySelector("[data-pk]");
      box.addEventListener("change", function () { c.classList.toggle("on", box.checked); recount(); if (onChange) { onChange(); } });
      c.addEventListener("click", function (ev) { if (ev.target.closest && ev.target.closest(".pk-sw")) { return; } box.checked = !box.checked; box.dispatchEvent(new Event("change")); });
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-pkf]"), function (b) {
      b.addEventListener("click", function () {
        var f = b.getAttribute("data-pkf");
        Array.prototype.forEach.call(root.querySelectorAll("[data-pkf]"), function (o) { o.classList.toggle("sel", o === b); });
        cards.forEach(function (c) { var on = c.querySelector("[data-pk]").checked, su = c.getAttribute("data-setup") === "1";
          c.style.display = f === "all" || (f === "on" && on) || (f === "off" && !on) || (f === "setup" && su) ? "" : "none"; });
        Array.prototype.forEach.call(root.querySelectorAll(".pk-group"), function (s) {
          s.style.display = Array.prototype.some.call(s.querySelectorAll(".pk-card"), function (c) { return c.style.display !== "none"; }) ? "" : "none"; });
      });
    });
  }
  function pkCollect(root) { var want = {}; Array.prototype.forEach.call(root.querySelectorAll("[data-pk]"), function (c) { want[c.getAttribute("data-pk")] = c.checked; }); return want; }
  window.ConucoPickCards = {html: pkCards, wire: pkWire, collect: pkCollect};
  var page = (location.hash || "#home").slice(1) || "home";
  var timers = [];
  var gen = 0;   // 1.38.2: bumped on every page change; a widget from an earlier page never draws into this one





  var HEAVY_FEEDS = {brain_index: 1, brain_graph: 1, lessons: 1}, HEAVY_LIFE_MS = 300000, heavy = {};
  function apiFetch(name) {
    return fetch("/api/data/" + name, {cache: "no-store"}).then(function (r) { return r.json(); })
      .then(function (j) { if (!j.ok) { throw new Error(j.error || "error"); } return j.data; });
  }
  function api(name) {
    var h = heavy[name], now = Date.now();   // 1.61.0: any feed asked for twice within two seconds is fetched once (one page had seven widgets each fetching brain_rd)
    if (h && now - h.at < (HEAVY_FEEDS[name] ? HEAVY_LIFE_MS : 2000)) { return h.p; }
    h = heavy[name] = {at: now, p: apiFetch(name)};
    h.p.catch(function () { if (heavy[name] === h) { delete heavy[name]; } });
    return h.p;
  }
  var APPROVE_BUSY = {};   // items with a decision in flight or already recorded (TKT-1575)
  function post(path, body) {
    Object.keys(heavy).forEach(function (k) { if (!HEAVY_FEEDS[k]) { delete heavy[k]; } });
    return fetch(path, {method: "POST", headers: {"Content-Type": "application/json", "X-Conuco": "1"}, body: JSON.stringify(body)})
      .then(function (r) { Object.keys(heavy).forEach(function (k) { if (!HEAVY_FEEDS[k]) { delete heavy[k]; } }); return r.json(); });
  }

  var CONSOLE_PATH = /^[a-z]+(\/[0-9]+)?(\/(cancel|rerun))?(\?limit=[0-9]{1,4})?$/;
  function consoleCall(method, path, body) {
    if (["GET", "POST", "DELETE"].indexOf(method) < 0 || !CONSOLE_PATH.test(String(path))) { return Promise.reject(new Error("not a console route")); }
    var opt = {method: method, cache: "no-store", headers: {"Accept": "application/json"}};
    if (method !== "GET") { opt.headers["X-Conuco"] = "1"; opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body || {}); }
    return fetch("/api/console/" + path, opt).then(function (r) {
      return r.json().then(function (j) { if (!r.ok) { throw new Error(j.error || ("HTTP " + r.status)); } return j; });
    });
  }
  function consoleStream(body, onEvent) {
    return fetch("/api/console/chat", {method: "POST", headers: {"Content-Type": "application/json", "X-Conuco": "1"}, body: JSON.stringify(body || {})}).then(function (r) {
      if (!r.ok || !r.body) { return r.json().then(function (j) { throw new Error(j.error || ("HTTP " + r.status)); }); }
      var reader = r.body.getReader(), dec = new TextDecoder(), buf = "";
      function pump() {
        return reader.read().then(function (x) {
          if (x.done) { if (buf.trim()) { try { onEvent(JSON.parse(buf)); } catch (e) { /* partial line */ } } return; }
          buf += dec.decode(x.value, {stream: true});
          var lines = buf.split("\n"); buf = lines.pop();
          lines.forEach(function (ln) { if (ln.trim()) { try { onEvent(JSON.parse(ln)); } catch (e) { /* skip bad line */ } } });
          return pump();
        });
      }
      return pump();
    });
  }
  function dot(state) { return '<span class="dot ' + esc(state || "grey") + '"></span>'; }
  function card(id, span, title, extra) {
    return '<section class="card s' + span + '" id="' + id + '"><h3>' + esc(title) + (extra || "") + '</h3><div class="body muted">Loading</div></section>';
  }
  function fill(id, html) { var el = document.getElementById(id); if (el) { $(".body", el).innerHTML = html; $(".body", el).classList.remove("muted"); } }

  function failText(e) { var m = String((e && e.message) || e || ""); return /ENOENT|No such file|FileNotFound|not mounted|Errno 2/i.test(m) ? "Its source file is not there right now." : /timed? ?out|timeout/i.test(m) ? "Its source took too long to answer." : /HTTP 5|50[0-9]|refused|ECONN|Failed to fetch|NetworkError/i.test(m) ? "Its source is not answering right now." : "It could not be read right now."; }
  function failHtml(e) { var m = String((e && e.message) || e || ""); return '<div class="ds-state warn"><span class="ds-state-ic">!</span><div><b>No data yet</b><span>' + esc(failText(e)) + ' It refreshes on its own.</span>' + (m ? '<details><summary>Technical detail</summary><span class="mono">' + esc(m) + '</span></details>' : '') + '</div></div>'; }
  function fail(id, e) { fill(id, failHtml(e)); }
  function every(sec, fn) { fn(); timers.push(setInterval(fn, sec * 1000)); }


  var anim = null;
  var KG = {
    nodes: [], edges: [], layer: null, clusters: [], paths: [],
    bots: [], active: [], awake: [], pulseClumps: [],
    ox: 0, oy: 0, W: 0, H: 0, growth: 0, bright: 1,
    crownCx: 0, crownCy: 0, trunkTopX: 0, trunkTopY: 0, maxDist: 1
  };
  var PALETTE = [[61, 122, 53], [179, 32, 52], [42, 79, 154], [31, 111, 106]];
  var MUTED = [154, 160, 184];
  var GOLD = [212, 162, 76];
  var CREAM = [239, 230, 207];
  var POD = {Research: [232, 197, 71], Knowledge: [79, 209, 197], Governance: [179, 157, 255], Relay: [244, 238, 220],
             Build: [242, 153, 74], Front: [242, 143, 181], None: [154, 160, 184]};

  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  function easeIn(t) { return t * t * t; }
  function easeInOut(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function clamp01(t) { return t < 0 ? 0 : (t > 1 ? 1 : t); }
  function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }

  function localTime(ts, day, now) {   /* a stamp from another day always carries its date */
    var s = String(ts || "").replace(" ", "T"), d = new Date(/T\d.*(Z|[+-]\d\d:?\d\d)$/.test(s) ? s : s + "Z");
    if (!s || isNaN(d)) { return "unknown"; }
    return d.toLocaleString("en-US", day || d.toDateString() !== (now || new Date()).toDateString() ? {month: "short", day: "numeric", hour: "numeric", minute: "2-digit"} : {hour: "numeric", minute: "2-digit"});
  }
  function fmtNum(n) {
    var s = String(Math.round(n || 0)), out = "", i = s.length;
    while (i > 3) { out = "," + s.slice(i - 3, i) + out; i -= 3; }
    return s.slice(0, i) + out;
  }
  function gauss() { return (Math.random() + Math.random() + Math.random() - 1.5) / 1.5; }
  function prefersReduce() {
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
  }

  function statusMessages(meta, graph, oll, kn) {
    var cards = meta && meta.card_count != null ? meta.card_count : 0;
    var bots = 0, awake = 0;
    if (graph && graph.nodes) {
      graph.nodes.forEach(function (n) { if (n.k === "bot") { bots++; if (n.a) { awake++; } } });
    }
    var model = function (name) {
      if (!oll || !oll.up) { return name.toUpperCase() + " OFFLINE"; }
      var has = function (list) { return (list || []).some(function (m) { return String(m).toLowerCase().indexOf(name) === 0; }); };
      if (has(oll.loaded)) { return name.toUpperCase() + " ACTIVE"; }
      return name.toUpperCase() + (has(oll.models) ? " READY" : " NOT INSTALLED");
    };
    var beh = model("alpha") + " | " + model("beta");
    var areas = kn && kn.areas ? kn.areas.length : 0;
    var mb = kn ? Math.round((kn.total_kb || 0) / 1024) : 0;
    var chunks = kn && kn.index_chunks != null ? kn.index_chunks : 0;
    return [
      fmtNum(areas) + " KNOWLEDGE AREAS | " + fmtNum(mb) + " MB | " + fmtNum(chunks) + " INDEX CHUNKS",
      fmtNum(cards) + " CARDS | " + awake + " OF " + bots + " BOTS AWAKE | " + beh
    ];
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



  var LIGHT = false, LIGHT_ART = "/static/brain-tree-light.webp", LIGHT_RGB = [[53, 212, 114], [255, 66, 102], [74, 144, 255]], twigLum = null, lightFailed = false;
  function inLight(x, y, box) {
    var wx = (x - box.ox) / box.W * 1000, wy = (y - box.oy) / box.H * 563, u = (wx - 499) / 425, v = (wy - 140) / 134;
    return u * u + v * v <= 1 && Math.hypot(wx - 499, (wy - 262) * 1.3) > 46;
  }
  function readTwigs(img) {   // brightness of the art, so the lights can sit on its twigs; none when it cannot be read
    try {
      var c = document.createElement("canvas"), g; c.width = 1000; c.height = 563; g = c.getContext("2d", {willReadFrequently: true}); g.drawImage(img, 0, 0, 1000, 563);
      var d = g.getImageData(0, 0, 1000, 563).data;
      return function (x, y) { if (x < 0 || y < 0 || x >= 1000 || y >= 563) { return 0; } var i = (y * 1000 + x) * 4; return (d[i] + d[i + 1] + d[i + 2]) * d[i + 3]; };
    } catch (e) { return null; }
  }
  function toTwig(n, box, taken) {   // the brightest free place close by, so lights rarely share one and do not burn out to white
    var x = Math.round((n.x - box.ox) / box.W * 1000), y = Math.round((n.y - box.oy) / box.H * 563), b = -1, bx = x, by = y, dx, dy, l, cell = function (a, c) { return Math.round(a / 6) + "," + Math.round(c / 6); };
    for (var reach = 8; b < 0 && reach <= 24; reach += 8) {
      for (dx = -reach; dx <= reach; dx += 2) { for (dy = -reach; dy <= reach; dy += 2) {
        if (taken[cell(x + dx, y + dy)] || !inLight(box.ox + (x + dx) / 1000 * box.W, box.oy + (y + dy) / 563 * box.H, box)) { continue; }
        l = twigLum ? twigLum(x + dx, y + dy) : 0; l = Math.min(l, 90000) - 900 * Math.hypot(dx, dy); l = Math.max(0, l) + Math.random(); if (l > b) { b = l; bx = x + dx; by = y + dy; }
      } }
    }
    taken[cell(bx, by)] = 1; n.x = box.ox + bx / 1000 * box.W; n.y = box.oy + by / 563 * box.H;
  }
  function lightRootPaths(box) {
    var P = function (x, y) { return [box.ox + box.W * x, box.oy + box.H * y]; };
    return [[0.105, 0.845, 0.335], [0.245, 0.905, 0.335], [0.498, 0.94, 0.498], [0.755, 0.9, 0.66], [0.885, 0.845, 0.66]].map(function (a) {
      return [P(a[0], a[1]), P(a[2], 0.757), P(0.499, 0.755), P(0.499, 0.6), P(0.499, 0.445)];
    });
  }

  function buildRootPaths(box) {
    if (LIGHT) { return lightRootPaths(box); }
    var n = 8, paths = [], i;
    var bx = box.ox + box.W * 0.5, by = box.oy + box.H * 0.72;
    var cx = box.ox + box.W * 0.5, cy = box.oy + box.H * 0.52;
    for (i = 0; i < n; i++) {
      var u = i / (n - 1);
      var tx = box.ox + box.W * (0.08 + 0.84 * u);
      var ty = box.oy + box.H * (0.92 + 0.05 * (0.5 + 0.5 * Math.sin(i * 2.1)));
      var m1x = tx * 0.62 + bx * 0.38;
      var m1y = ty * 0.35 + by * 0.65;
      var m2x = tx * 0.22 + bx * 0.78;
      var m2y = ty * 0.12 + by * 0.88;
      paths.push([[tx, ty], [m1x, m1y], [m2x, m2y], [bx, by], [cx, cy]]);
    }
    return paths;
  }

  function areaNodeCounts(areas) {
    var sq = areas.map(function (a) { return Math.sqrt(Math.max(0, a.kb || 0)); }), sqSum = sq.reduce(function (s, v) { return s + v; }, 0) || 1;
    var counts = sq.map(function (v) { return Math.max(6, Math.round(1100 * v / sqSum)); });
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







  var BRAIN = {bg: null, named: false, asked: false, note: ""};
  function cssVar(n) { try { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); } catch (e) { return ""; } }
  function hexRgb(h) {   // a token may override a colour (--canopy-<section id>); the fallback is the --grey token

    h = String(h || cssVar("--grey") || "#5E6580");
    try { var g = hexRgb.g || (hexRgb.g = document.createElement("canvas").getContext("2d")); g.fillStyle = "#000"; g.fillStyle = h; h = String(g.fillStyle); } catch (e) { /* keep h */ }
    var m = /^rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(h);
    if (m) { return [+m[1], +m[2], +m[3]]; }
    var v = parseInt(h.slice(1, 7), 16); return isNaN(v) ? [128, 128, 128] : [v >> 16 & 255, v >> 8 & 255, v & 255];
  }
  function seeded(i) { var n = Math.sin(i * 127.1 + 311.7) * 43758.5453; return n - Math.floor(n); }
  function brainTree(done) {   // the Brain model's file, once; done() runs when it is there or cannot load
    if (window.ConucoBrainTree && window.ConucoBrainTree.place) { done(); return; }
    var s = document.createElement("script"); s.src = "/widgets/brain-board/tree.js"; s.onload = s.onerror = function () { done(); };
    document.head.appendChild(s);
  }
  function layoutBrain(box, img) {
    var T = window.ConucoBrainTree, bg = BRAIN.bg, M;
    if (!LIGHT || !bg || !T || !T.place) { return false; }
    try { M = T.place(T.model(bg), img && img.naturalWidth ? img : null); } catch (e) { return false; }
    if (!M || !M.leaves || !M.leaves.length) { return false; }
    var rank = {}, items = [], N, sx = box.W / 1000, sy = box.H / 563, F = M.FORK, far = function (p) { return Math.hypot(p.x - F.x, p.y - F.y); };
    (bg.nodes || []).forEach(function (n, i) { if (n.t !== "class" && n.t !== "division") { items.push({id: n.id, mod: n.mod || "", i: i}); } });
    items.sort(function (a, b) { return (a.mod ? 0 : 1) - (b.mod ? 0 : 1) || (a.mod < b.mod ? -1 : a.mod > b.mod ? 1 : 0) || a.i - b.i; });   // the canopy feed is already in this order
    items.forEach(function (x, k) { rank[x.id] = k; });
    N = Math.max(1, items.length);
    var when = function (L) { var r = rank[L.n.id]; if (r == null && L.by) { r = rank[L.by.n.id]; } return r == null ? N : r; };
    M.classes.forEach(function (c) {
      c.cells.forEach(function (q) {   // same places, new order: oldest by the branch, newest at the tip
        var spots = q.L.map(function (L) { return {x: L.x, y: L.y}; }).sort(function (a, b) { return far(a) - far(b); });
        q.L.slice().sort(function (a, b) { return when(a) - when(b); }).forEach(function (L, k) { L.x = spots[k].x; L.y = spots[k].y; });
      });
    });
    var sz = Math.max(0.8, Math.min(1.6, box.W / 700)), maxN = 1;
    M.classes.forEach(function (c) { maxN = Math.max(maxN, c.leaves.length); });
    var idx = {};
    var tokOf = function (c) { var id = String(c.id || "").toLowerCase().replace(/[^a-z0-9_-]/g, ""); return id ? cssVar("--canopy-" + id) : ""; };
    M.classes.forEach(function (c) {
      if (!c.leaves.length) { return; }
      idx[c.id] = KG.clusters.length;
      var w = Math.sqrt(c.leaves.length / maxN);
      KG.clusters.push({
        x: box.ox + c.ax * sx, y: box.oy + c.ay * sy, tok: tokOf(c) ? hexRgb(tokOf(c)) : null, c: hexRgb(tokOf(c) || c.col), name: BRAIN.named ? c.name : "", count: c.leaves.length, kb: 0,
        local: false, w: w, active: false, ph: seeded(c.i) * 6.28, drift: 0.6 + 0.8 * seeded(c.i + 50), r: Math.max(24, (c.r || 40) * sx * 0.9),
        order: 0, brain: true
      });
    });
    M.leaves.forEach(function (L, k) {
      var ci = idx[L.c.id]; if (ci == null) { return; }
      KG.nodes.push({
        x: box.ox + L.x * sx, y: box.oy + L.y * sy, k: "know", c: KG.clusters[ci].tok || hexRgb(L.col), a: false, clump: ci,
        ph: seeded(k) * 6.28, dist: 0, r: (L.hub ? 2.4 : L.mid ? 1.6 : 1.05) * sz, bud: 0, order: when(L) / N
      });
    });
    KG.edges = (M.lines || []).map(function (l) { return [M.leaves.indexOf(l[0]), M.leaves.indexOf(l[1])]; }).filter(function (e) { return e[0] >= 0 && e[1] >= 0 && KG.nodes[e[0]] && KG.nodes[e[1]]; });
    KG.clusters.forEach(function (cl, i) { KG.pulseClumps.push(i); });
    var maxD = 1;
    KG.nodes.forEach(function (n) { n.dist = Math.hypot(n.x - KG.trunkTopX, n.y - KG.trunkTopY); if (n.dist > maxD) { maxD = n.dist; } });
    KG.maxDist = maxD;
    KG.nodes.forEach(function (n) { n.bud = n.dist / maxD; });
    KG.brain = true;
    return true;
  }

  function layoutCanopy(kn, g, box) {
    KG.nodes = []; KG.edges = []; KG.layer = null; KG.clusters = [];
    KG.bots = []; KG.active = []; KG.awake = []; KG.pulseClumps = [];
    KG.ox = box.ox; KG.oy = box.oy; KG.W = box.W; KG.H = box.H;
    KG.crownCx = box.ox + box.W * 0.5;
    KG.crownCy = box.oy + box.H * (LIGHT ? 0.25 : 0.4);
    KG.trunkTopX = box.ox + box.W * 0.5;
    KG.trunkTopY = box.oy + box.H * (LIGHT ? 0.445 : 0.55);
    KG.paths = buildRootPaths(box);
    var growth = kn && kn.growth != null ? clamp01(kn.growth) : 0;
    KG.growth = growth;
    KG.bright = 0.55 + 0.45 * growth;
    KG.brain = false;
    if (LIGHT) {   // the light tree's canopy is the library or nothing: never made-up lights
      KG.growth = 1; KG.bright = 1;
      if (!layoutBrain(box, $("#hero"))) { KG.maxDist = 1; BRAIN.note = BRAIN.note || "Library not loaded: the canopy is left bare"; }
      return;
    }
    var crownScale = LIGHT ? 1 : 0.62 + 0.38 * growth;   // the light tree is full size and fills in
    var cx = KG.crownCx, cy = KG.crownCy;
    var rw = box.W * (LIGHT ? 0.425 : 0.46) * crownScale, rh = box.H * (LIGHT ? 0.238 : 0.31) * crownScale;
    var cutY = box.oy + box.H * 0.67;
    var inside = function (x, y) { return LIGHT ? inLight(x, y, box) : inBrain(x, y, cx, cy, rw, rh, cutY); };
    var areas = (kn && kn.areas) ? kn.areas.slice() : [];
    if (!areas.length) { return; }
    var maxSqrt = Math.sqrt(Math.max(1, areas[0].kb || 0));
    var span = LIGHT ? box.H * 0.95 : Math.max(box.W, box.H) * crownScale;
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
      if (!inside(px, py)) { px = cx; py = cy - rh * 0.15; }
      var cloudR = span * (0.085 + 0.11 * w);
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
      placed.push({x: px, y: py, r: cloudR});
      KG.clusters.push({
        x: px, y: py, c: LIGHT ? LIGHT_RGB[i % 3] : PALETTE[i % PALETTE.length], name: a.name, kb: a.kb || 0,
        local: a.kind === "local", w: w, active: false,
        ph: Math.random() * 6.28, drift: 0.6 + Math.random() * 0.8, r: cloudR
      });
    });
    var counts = areaNodeCounts(areas);
    areas.forEach(function (a, i) {
      var cl = KG.clusters[i], n = counts[i], k;
      for (k = 0; k < n; k++) {
        var sp = 0.95 + 0.45 * cl.w, wide = Math.random() < 0.34;
        var x, y, t = 0;
        do {
          if (wide) { x = cx + (Math.random() * 2 - 1) * rw * 1.05; y = cy + (Math.random() * 2 - 1) * rh * 1.05; }
          else { x = cl.x + gauss() * cl.r * sp; y = cl.y + gauss() * cl.r * sp * 0.9; }
          t++;
        } while (!inside(x, y) && t < 20);
        if (!inside(x, y)) { x = cl.x + gauss() * cl.r * 0.5; y = cl.y + gauss() * cl.r * 0.5; }
        KG.nodes.push({
          x: x, y: y, k: "know", c: cl.c, a: false, clump: i,
          ph: Math.random() * 6.28, dist: 0, r: (1.5 + 1.5 * cl.w) * Math.max(0.8, KG.W / 560), bud: 0
        });
      }
    });
    if (g && g.nodes) {
      var botStart = KG.nodes.length;
      var gNodes = g.nodes.map(function (n, gi) {
        var ci = 0;
        if (KG.clusters.length) {
          var key = String(n.n || "") + String(n.g || ""), h = gi * 131, ki;
          for (ki = 0; ki < key.length; ki++) { h = (h * 33 + key.charCodeAt(ki)) | 0; }
          ci = Math.abs(h) % KG.clusters.length;
        }
        var cl = KG.clusters[ci] || {x: cx, y: cy, r: span * 0.08, c: MUTED};
        var sp = n.k === "bot" ? 0.9 : 1.3;
        var x, y, t = 0;
        do {
          x = cl.x + gauss() * cl.r * sp;
          y = cl.y + gauss() * cl.r * sp * 0.9;
          t++;
        } while (!inside(x, y) && t < 14);
        if (!inside(x, y)) { x = cl.x; y = cl.y; }
        return {
          x: x, y: y, k: n.k, p: n.p || "None", c: n.k === "bot" ? (POD[n.p] || POD.None) : (cl.c || MUTED),
          w: n.w || 0.5, a: !!n.a, clump: ci,
          ph: Math.random() * 6.28, dist: 0, r: 0, bud: 0
        };
      });
      var sum = {};
      (g.edges || []).forEach(function (e) {
        var bi = e[1], ci = e[0];
        if (!gNodes[ci] || !gNodes[bi]) { return; }
        var s = sum[bi] || (sum[bi] = [0, 0, 0]);
        s[0] += gNodes[ci].x; s[1] += gNodes[ci].y; s[2]++;
      });
      Object.keys(sum).forEach(function (b) {
        var s = sum[b], n = gNodes[b];
        var nx = n.x * 0.35 + (s[0] / s[2]) * 0.65;
        var ny = n.y * 0.35 + (s[1] / s[2]) * 0.65;
        if (inside(nx, ny)) { n.x = nx; n.y = ny; }
      });
      var podNames = [], podBots = {};
      gNodes.forEach(function (n) { if (n.k === "bot") { if (!podBots[n.p]) { podBots[n.p] = []; podNames.push(n.p); } podBots[n.p].push(n); } });
      podNames.sort();
      KG.pods = [];
      podNames.forEach(function (pn, pi) {
        var ang = -Math.PI / 2 + (pi + 0.5) * (2 * Math.PI / podNames.length);
        var pr = 0.62, pcx, pcy, tries = 0;
        do { pcx = cx + Math.cos(ang) * rw * pr; pcy = cy + Math.sin(ang) * rh * pr * 0.95; pr *= 0.88; tries++; } while (!inside(pcx, pcy) && tries < 10);
        var list = podBots[pn], step = span * 0.055;
        list.forEach(function (n, bi) {
          var a2 = bi * 2.39996 + pi, rad = step * (0.6 + 0.9 * Math.sqrt(bi + 0.5)), bx, by, k2 = 0;
          do { bx = pcx + Math.cos(a2) * rad; by = pcy + Math.sin(a2) * rad * 0.85; rad *= 0.85; k2++; } while (!inside(bx, by) && k2 < 10);
          n.x = bx; n.y = by;
        });
        KG.pods.push({name: pn, c: POD[pn] || POD.None, bots: list});
      });
      gNodes.forEach(function (n) {
        var idx = KG.nodes.length;
        KG.nodes.push(n);
        if (n.k === "bot") {
          n.r = 5;
          KG.bots.push(idx);
          if (n.a) {
            KG.awake.push(idx);
            if (KG.clusters[n.clump]) { KG.clusters[n.clump].active = true; }
          }
        } else {
          n.r = (1.5 + Math.min(1.5, (n.w || 0.5) * 1.2)) * Math.max(0.8, KG.W / 560);
          if (n.a) {
            KG.active.push(idx);
            if (KG.clusters[n.clump]) { KG.clusters[n.clump].active = true; }
          }
        }
      });
      KG.edges = (g.edges || []).map(function (e) {
        return [e[0] + botStart, e[1] + botStart];
      }).filter(function (e) {
        return KG.nodes[e[0]] && KG.nodes[e[1]];
      });
    }
    KG.clusters.forEach(function (cl, i) {
      if (cl.active) { KG.pulseClumps.push(i); }
    });
    if (!KG.pulseClumps.length && KG.clusters.length) { KG.pulseClumps.push(0); }
    var maxD = 1;
    if (LIGHT) { var taken = {}; KG.nodes.forEach(function (n) { toTwig(n, box, taken); if (n.k !== "bot") { n.r *= 0.46 * Math.min(1, KG.W / 700 + 0.3); if (Math.random() < 0.3) { n.c = [255, 217, 160]; } } }); }
    KG.nodes.forEach(function (n) {
      n.dist = Math.hypot(n.x - KG.trunkTopX, n.y - KG.trunkTopY);
      if (n.dist > maxD) { maxD = n.dist; }
    });
    KG.maxDist = maxD;
    KG.nodes.forEach(function (n) {
      n.bud = n.dist / maxD;
      n.order = n.k === "bot" ? 0.72 + 0.28 * Math.random() : Math.min(1, 0.6 * n.bud + 0.4 * Math.random());
    });
  }

  function canopyLayer(w, h, dpr) {
    var cv = document.createElement("canvas");
    cv.width = Math.max(1, Math.round(w * dpr));
    cv.height = Math.max(1, Math.round(h * dpr));
    var g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    var ba = KG.bright;
    KG.edges.forEach(function (e) {
      var a = KG.nodes[e[0]], b = KG.nodes[e[1]]; if (!a || !b) { return; }
      var hot = a.a || b.a;
      g.strokeStyle = rgba(b.c || a.c, (hot ? 0.09 : 0.035) * ba);
      g.lineWidth = 1;
      g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
    });
    KG.nodes.forEach(function (n) {
      if (n.k === "bot" || (n.k === "card" && n.a)) { return; }
      g.fillStyle = rgba(n.c, 0.88 * ba);
      g.beginPath(); g.arc(n.x, n.y, n.r, 0, 6.2832); g.fill();
    });
    return cv;
  }

  function pathPoint(pts, u) {
    if (!pts || pts.length < 2) { return [0, 0]; }
    var segs = pts.length - 1, f = clamp01(u) * segs, i = Math.min(segs - 1, Math.floor(f)), t = f - i;
    var a = pts[i], b = pts[i + 1];
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  }

  function heroBox(L) {
    var hero = $("#hero"), r = hero.getBoundingClientRect(), lr = L.getBoundingClientRect();
    if (!r.width) { return null; }
    return {ox: r.left - lr.left, oy: r.top - lr.top, W: r.width, H: r.height,
      cx: r.left - lr.left + r.width / 2, cy: r.top - lr.top + r.height / 2};
  }




  function treeSeen() { try { return sessionStorage.getItem("conuco.tree.seen") === "1"; } catch (e) { return false; } }
  function treeDone() { try { sessionStorage.setItem("conuco.tree.seen", "1"); } catch (e) { /* shown again next time */ } }
  function showLoader(auto) {
    var L = $("#loader"), c = $("#sky"), hero = $("#hero"), pulseEl = $("#pulse");
    var reduce = prefersReduce();
    var done = false, exiting = false, t0 = performance.now(), skipAt = null;
    var data = {graph: null, meta: null, hw: null, oll: null, tr: null, kn: null};
    var msgs = [], msgI = 0, laid = false, closeTimer = null;
    var pulses = [], nextPulse = 0;

    LIGHT = !!(SITE && SITE.light_tree) && !lightFailed;
    L.classList.toggle("light", LIGHT);
    function noLight() {   // the picture did not load: the trunk picture and its own canopy, now and on every replay
      if (!LIGHT || showLoader.run !== run) { return; }
      LIGHT = false; lightFailed = true; KG.layer = null; laid = false; L.classList.remove("light");
      hero.onload = function () { applyLayout(); }; hero.src = "/static/logo-trunk.svg";
    }
    hero.onerror = noLight;
    if (LIGHT && hero.getAttribute("src") !== LIGHT_ART) { hero.src = LIGHT_ART; }
    if (anim) { cancelAnimationFrame(anim); anim = null; }
    L.classList.remove("hidden", "exit", "exit-text", "show-text", "on");
    hero.classList.remove("trunk", "exit");
    hero.style.opacity = "";
    hero.style.transform = "";
    pulseEl.textContent = "";
    pulseEl.style.opacity = "";
    KG.layer = null; KG.nodes = []; KG.edges = []; KG.clusters = []; KG.paths = [];
    KG.bots = []; KG.active = []; KG.awake = []; KG.pulseClumps = [];
    pulses = []; nextPulse = 0;

    var run = showLoader.run = (showLoader.run || 0) + 1;   // a replay takes over: answers and pictures of an older run are ignored
    function applyLayout() {
      if (showLoader.run !== run) { return; }
      var box = heroBox(L);
      if (!box || (!data.kn && !(LIGHT && BRAIN.bg))) { return; }
      layoutCanopy(data.kn, data.graph, box);
      laid = true;
    }

    function buildStatus() {
      msgs = (SITE && SITE.home_widgets) || window.CONUCO_EDITION === "tester" ? [] : statusMessages(data.meta, data.graph, data.oll, data.kn);
      msgI = 0;
      pulseEl.textContent = msgs[0] || "";
    }

    Promise.all([
      api("graph").catch(function () { return null; }),
      api("board_meta").catch(function () { return null; }),
      api("hardware").catch(function () { return null; }),
      (SITE && SITE.local_models === false) ? Promise.resolve(null) : api("ollama").catch(function () { return null; }),
      (SITE && SITE.local_models === false) ? Promise.resolve(null) : api("training").catch(function () { return null; }),
      api("knowledge").catch(function () { return null; }),
      (window.CONUCO_EDITION === "tester" ? Promise.reject(0) : api("brain_graph").then(function (b) { if (!b || !b.ok) { throw 0; } BRAIN.named = true; return b; }))
        .catch(function () { BRAIN.named = false; return api("brain_canopy"); }).catch(function () { return null; })
    ]).then(function (r) {
      if (showLoader.run !== run) { return; }
      data.graph = r[0]; data.meta = r[1]; data.hw = r[2]; data.oll = r[3]; data.tr = r[4]; data.kn = r[5];
      BRAIN.bg = r[6] && r[6].ok ? r[6] : null; BRAIN.note = BRAIN.bg ? "" : "Library not loaded: the canopy is left bare";
      buildStatus();
      if (BRAIN.note) { msgs.push(BRAIN.note); if (!pulseEl.textContent) { pulseEl.textContent = BRAIN.note; } }
      var go0 = function () { if (showLoader.run !== run) { return; } if (LIGHT && !hero.naturalWidth) { noLight(); return; } if (LIGHT && !twigLum) { twigLum = readTwigs(hero); } applyLayout(); };
      var go = function () { brainTree(go0); };
      if (hero.complete) { go(); } else { hero.onload = go; }
    });

    requestAnimationFrame(function () { L.classList.add("on"); });

    function beginExit() {
      if (done || exiting || showLoader.run !== run) { return; }
      exiting = true;
      skipAt = performance.now();
      pulseEl.style.opacity = "";
      L.classList.add("exit-text");
      L.classList.remove("show-text");
      hero.classList.remove("trunk");
      hero.classList.add("exit");
      L.classList.add("exit");
      if (closeTimer) { clearTimeout(closeTimer); }
      setTimeout(finish, 1000);
    }

    function finish() {
      if (done || showLoader.run !== run) { return; }
      done = true; treeDone();   /* only once it has ended or was closed: a load that is cut short shows it again */
      L.classList.add("hidden");
      if (anim) { cancelAnimationFrame(anim); anim = null; }
      if (closeTimer) { clearTimeout(closeTimer); }
    }

    function elapsed(now) {
      if (reduce) { return 11000; }
      if (skipAt != null) { return Math.min(11000, 10000 + (now - skipAt)); }
      return now - t0;
    }

    function drawCircle(g, box, t) {
      return; // outer ring removed: the logo already carries its own ring

      var p = clamp01(t / 1200);
      if (p <= 0) { return; }
      var k = easeInOut(p);
      var rad = Math.max(box.W, box.H) * 0.52;
      g.strokeStyle = "rgba(239,230,207,0.55)";
      g.lineWidth = 1;
      g.beginPath();
      g.arc(box.cx, box.cy, rad, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * k, false);
      g.stroke();
    }

    function spawnPulse(now) {
      if (!KG.paths.length || !KG.clusters.length) { return; }
      var pool = KG.pulseClumps.length ? KG.pulseClumps : [0];
      var ci = pool[Math.floor(Math.random() * pool.length)];
      var cl = KG.clusters[ci];
      if (!cl) { return; }
      var pi = Math.floor(Math.random() * KG.paths.length);
      pulses.push({t0: now, dur: 1600, path: pi, tx: cl.x, ty: cl.y});
    }

    function drawPulses(g, now, t) {
      if (t < 2000) { return; }
      var spawned = 0;
      while (now >= nextPulse && spawned < 3) {
        spawnPulse(now);
        nextPulse += 600;
        spawned++;
      }
      if (now >= nextPulse) { nextPulse = now + 600; }
      var live = [];
      for (var i = 0; i < pulses.length; i++) {
        var p = pulses[i];
        var u = (now - p.t0) / p.dur;
        if (u >= 1) { continue; }
        live.push(p);
        var base = KG.paths[p.path];
        if (!base) { continue; }
        var pts = base.slice();
        pts.push([p.tx, p.ty]);
        var pt = pathPoint(pts, easeInOut(u));
        var fade = u < 0.12 ? u / 0.12 : (u > 0.85 ? (1 - u) / 0.15 : 1);
        var rad = 3.2 + 2.2 * Math.sin(u * Math.PI);
        var grd = g.createRadialGradient(pt[0], pt[1], 0, pt[0], pt[1], rad * 3.5);
        grd.addColorStop(0, rgba(GOLD, 0.95 * fade));
        grd.addColorStop(0.35, rgba(GOLD, 0.45 * fade));
        grd.addColorStop(1, rgba(GOLD, 0));
        g.fillStyle = grd;
        g.beginPath(); g.arc(pt[0], pt[1], rad * 3.5, 0, 6.2832); g.fill();
        g.fillStyle = rgba(CREAM, 0.9 * fade);
        g.beginPath(); g.arc(pt[0], pt[1], rad * 0.45, 0, 6.2832); g.fill();
      }
      pulses = live;
    }

    var GROW_T0 = 1500, GROW_DUR = 7800, NODE_FADE = 700; // canopy builds from 1.5 s and is complete at 10 s
    function crownAlpha(t) {
      return easeOut(clamp01((t - GROW_T0) / 400));
    }

    function nodeBudScale(n, t) {
      var local = clamp01((t - GROW_T0 - (n.order != null ? n.order : n.bud) * GROW_DUR) / NODE_FADE);
      return easeOut(local);
    }

    function cloudBloom(t) {
      return easeOut(clamp01((t - GROW_T0) / 400));
    }

    function drawCrown(g, w, h, dpr, t, now) {
      if (!KG.nodes.length && !KG.clusters.length) { return; }
      var entry = crownAlpha(t);
      if (entry <= 0) { return; }
      if (!KG.layer) { KG.layer = canopyLayer(w, h, dpr); }

      var sway = LIGHT ? 0 : Math.sin((now / 12000) * Math.PI * 2) * 0.75 * Math.PI / 180;
      var driftX = LIGHT ? 0 : Math.sin(now / 8800) * 3.2;
      var driftY = LIGHT ? 0 : Math.cos(now / 10400) * 2.4;
      var px = KG.trunkTopX, py = KG.trunkTopY;
      var dens = 0.5 + 0.5 * KG.growth;

      g.save();
      g.translate(px + driftX, py + driftY);
      g.rotate(sway);
      g.translate(-px, -py);
      if (LIGHT) { g.globalCompositeOperation = "lighter"; }

      var budR = KG.maxDist * easeOut(clamp01((t - 3500) / 1200)) + 8;
      var bloom = cloudBloom(t);
      if (bloom > 0.01) {
        KG.clusters.forEach(function (cl) {
          var breath = (0.35 + 0.25 * (0.5 + 0.5 * Math.sin((now / 8000) * Math.PI * 2 + cl.ph))) * dens * (LIGHT ? 0.5 : 1);
          var dx = Math.sin(now / 7000 * cl.drift + cl.ph) * 4;
          var dy = Math.cos(now / 9000 * cl.drift + cl.ph * 0.7) * 3;
          var x = cl.x + dx, y = cl.y + dy;
          if (cl.order == null) { cl.order = Math.min(1, Math.hypot(cl.x - KG.trunkTopX, cl.y - KG.trunkTopY) / (KG.maxDist || 1)); }
          var cb = easeOut(clamp01((t - GROW_T0 - 600 - cl.order * GROW_DUR * 0.85) / 2200));
          if (cb <= 0.01) { return; }
          var grd = g.createRadialGradient(x, y, 0, x, y, cl.r * (0.6 + 0.4 * cb));
          grd.addColorStop(0, rgba(cl.c, breath * cb));
          grd.addColorStop(0.55, rgba(GOLD, breath * 0.22 * cb));
          grd.addColorStop(1, rgba(cl.c, 0));
          g.fillStyle = grd;
          g.beginPath(); g.arc(x, y, cl.r * (0.6 + 0.4 * cb), 0, 6.2832); g.fill();
          if (cl["local"] && !LIGHT) {
            g.strokeStyle = rgba(GOLD, 0.22 * breath * cb);
            g.lineWidth = 1.25;
            g.beginPath(); g.arc(x, y, cl.r * 0.82, 0, 6.2832); g.stroke();
          }
        });
      }

      if (t < GROW_T0 + GROW_DUR + NODE_FADE) {
        var ba2 = KG.bright;
        for (var ni = 0; ni < KG.nodes.length; ni++) {
          var nn = KG.nodes[ni];
          if (nn.k === "bot" || (nn.k === "card" && nn.a)) { continue; }
          var s2 = nodeBudScale(nn, t);
          if (s2 <= 0.01) { continue; }
          g.fillStyle = rgba(nn.c, 0.88 * ba2 * s2);
          g.beginPath(); g.arc(nn.x, nn.y, nn.r * (0.4 + 0.6 * s2), 0, 6.2832); g.fill();
        }
      } else {
        var lf = easeOut(clamp01((t - GROW_T0 - GROW_DUR - NODE_FADE) / 900));
        g.globalAlpha = 0.95;
        g.drawImage(KG.layer, 0, 0, w, h);
        g.globalAlpha = 1;
        if (lf < 1) { /* links settle in with the finished canopy */ }
      }

      var i, n, sc, glow, grd, flash, rr;
      for (i = 0; i < KG.active.length; i++) {
        n = KG.nodes[KG.active[i]];
        sc = nodeBudScale(n, t);
        if (sc <= 0.01) { continue; }
        flash = 0.5 + 0.5 * Math.sin(now / 420 + n.ph);
        rr = (n.r + 1.2 * flash) * sc;
        g.fillStyle = rgba(CREAM, (0.35 + 0.55 * flash) * sc * KG.bright);
        g.beginPath(); g.arc(n.x, n.y, rr, 0, 6.2832); g.fill();
      }

      (KG.pods || []).forEach(function (pd) {
        if (pd.bots.length < 2 || nodeBudScale(pd.bots[0], t) < 0.5) { return; }
        g.strokeStyle = rgba(pd.c, 0.42); g.lineWidth = 1.1; g.beginPath();
        pd.bots.forEach(function (b, bi) { if (bi === 0) { g.moveTo(b.x, b.y); } else { g.lineTo(b.x, b.y); } });
        g.stroke();
      });
      for (i = 0; i < KG.bots.length; i++) {
        n = KG.nodes[KG.bots[i]];
        sc = nodeBudScale(n, t);
        if (sc <= 0.01) { continue; }
        if (n.a) {
          glow = 0.2 + 0.6 * (0.5 + 0.5 * Math.sin((now / 1000) * Math.PI + n.ph));
          grd = g.createRadialGradient(n.x, n.y, 0, n.x, n.y, 16 * sc);
          grd.addColorStop(0, rgba(n.c, glow * 0.85));
          grd.addColorStop(0.45, rgba(n.c, glow * 0.35));
          grd.addColorStop(1, rgba(n.c, 0));
          g.fillStyle = grd;
          g.beginPath(); g.arc(n.x, n.y, 16 * sc, 0, 6.2832); g.fill();
        }
        var tw2 = 0.8 + 0.2 * Math.sin(now / 900 + n.ph), R = (LIGHT ? 0.5 : 1) * (n.a ? 17.6 : 13.6) * Math.max(0.8, KG.W / 560) * sc * tw2, q = R * 0.2;
        var halo = g.createRadialGradient(n.x, n.y, 0, n.x, n.y, R * 1.5);
        halo.addColorStop(0, rgba(n.c, 0.45 * sc)); halo.addColorStop(1, rgba(n.c, 0));
        g.fillStyle = halo; g.beginPath(); g.arc(n.x, n.y, R * 1.5, 0, 6.2832); g.fill();
        g.fillStyle = rgba(n.c, (n.a ? 0.98 : 0.8) * sc);
        g.beginPath();
        g.moveTo(n.x, n.y - R); g.lineTo(n.x + q, n.y - q); g.lineTo(n.x + R, n.y); g.lineTo(n.x + q, n.y + q);
        g.lineTo(n.x, n.y + R); g.lineTo(n.x - q, n.y + q); g.lineTo(n.x - R, n.y); g.lineTo(n.x - q, n.y - q);
        g.closePath(); g.fill();
        g.fillStyle = rgba([255, 250, 238], 0.9 * sc); g.beginPath(); g.arc(n.x, n.y, 1.2 * sc, 0, 6.2832); g.fill();
      }

      g.restore();
    }

    function frame(now) {
      if (showLoader.run !== run) { return; }
      var t = elapsed(now);
      var dpr = window.devicePixelRatio || 1;
      var w = c.clientWidth, h = c.clientHeight;
      var tw = Math.round(w * dpr), th = Math.round(h * dpr);
      if (c.width !== tw || c.height !== th) {
        c.width = tw; c.height = th; KG.layer = null;
        if (laid) { applyLayout(); }
      }
      var g = c.getContext("2d");
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, h);

      var box = heroBox(L);
      if (box) {
        if (t >= 1500 && !hero.classList.contains("trunk") && !hero.classList.contains("exit")) {
          hero.classList.add("trunk");
        }
        if (t >= 3500) { L.classList.add("show-text"); }
        if (t >= 10000 && !exiting) { beginExit(); }

        drawCircle(g, box, t);
        drawCrown(g, w, h, dpr, t, now);
        if (!reduce) { drawPulses(g, now, t); }

        if (t >= 3500 && t < 10000 && msgs.length) {
          var slot = Math.min(msgs.length - 1, Math.floor((t - 3500) / 3250));
          if (slot !== msgI) {
            msgI = slot;
            pulseEl.style.opacity = "0";
            setTimeout(function () {
              if (!done && showLoader.run === run) {
                pulseEl.textContent = msgs[msgI] || "";
                pulseEl.style.opacity = "1";
              }
            }, 1000);
          }
        }
      }

      if (!done) { anim = requestAnimationFrame(frame); }
    }

    nextPulse = performance.now() + 2200;
    anim = requestAnimationFrame(frame);


    var tipEl = L.querySelector(".ltip"), tipFor = null;
    if (!tipEl) { tipEl = document.createElement("div"); tipEl.className = "ltip"; tipEl.setAttribute("role", "status"); L.appendChild(tipEl); }
    tipEl.style.display = "none";
    function hitCluster(ev) {
      if (!KG.brain || !KG.clusters.length) { return null; }
      var lr = L.getBoundingClientRect(), x = ev.clientX - lr.left, y = ev.clientY - lr.top, best = null, bd = 1e9;
      KG.nodes.forEach(function (n) { var d = Math.hypot(n.x - x, n.y - y); if (d < bd) { bd = d; best = n; } });
      var cl = best && bd < 16 ? KG.clusters[best.clump] : null;
      return cl ? {cl: cl, x: x, y: y} : null;
    }
    function showTip(h) {
      if (!h || !h.cl) { tipEl.style.display = "none"; tipFor = null; return; }
      tipFor = h.cl;
      var sw = '<i style="background:' + rgba(h.cl.c, 1) + '"></i>';
      tipEl.innerHTML = sw + esc(h.cl.name || "Library section") + " · " + h.cl.count.toLocaleString("en-US") + (h.cl.count === 1 ? " item" : " items");
      tipEl.style.display = "block";
      tipEl.style.left = Math.min(h.x + 14, L.clientWidth - tipEl.offsetWidth - 8) + "px"; tipEl.style.top = Math.max(8, h.y - 34) + "px";
    }

    var touched = false;
    L.addEventListener("pointerdown", function (ev) { touched = ev.pointerType === "touch" || ev.pointerType === "pen"; });
    L.addEventListener("pointermove", function (ev) { if (ev.pointerType === "mouse") { touched = false; } });
    L.onmousemove = function (ev) { if (!exiting && !touched) { showTip(hitCluster(ev)); } };
    L.onmouseleave = function () { showTip(null); };
    L.onclick = function (ev) {
      var h = ev && ev.clientX != null ? hitCluster(ev) : null;
      if (h && h.cl !== tipFor) { showTip(h); return; }   // a tap: first show what it is
      showTip(null); beginExit();
    };
    window.onresize = function () { if (!done) { KG.layer = null; applyLayout(); } };

    if (reduce) {
      hero.classList.add("trunk");
      L.classList.add("show-text");
      beginExit();
    } else {
      closeTimer = setTimeout(beginExit, 10200);
    }
  }


  function freezeBanner() {
    api("freeze").then(function (f) {
      var el = $("#freeze");
      if (f && f.active) {
        el.innerHTML = "<b>CHANGE FREEZE ACTIVE</b> set by " + esc(f.set_by) + " at " + esc(f.set_at) + ". Scope: " + esc(f.scope) + ". Ends when: " + esc(f.end_condition) + ".";
        el.classList.remove("hidden");
      } else { el.classList.add("hidden"); }
    }).catch(function () {});
  }







  var HW = {hw: null, strip: null, hwAt: 0, stripAt: 0, hwErr: "", stripErr: "", hwSeq: 0, stSeq: 0, hwGot: 0, stGot: 0};
  var HW_MAX_AGE_S = 90;
  function mono() { return window.performance && performance.now ? performance.now() : Date.now(); }
  var STRIP_WORD = {red: "red: needs action", amber: "amber: warning", grey: "unknown: no fresh reading", green: "green"};
  var STRIP_TAB_LABEL = {jobs: "Scheduled tasks", status: "Runs and usage", farm: "Bots and heartbeats", approvals: "Approval queue", active: "Active cards", "health-summary": "Health summary"};
  function stripTab(src) {   // the tab whose panel owns a strip source
    src = String(src || "");
    if (/^Scheduled jobs|^Failed jobs|^Outage|^Training/.test(src)) { return "jobs"; }
    if (/^Waiting on you/.test(src)) { return "approvals"; }
    if (/^Stalled cards/.test(src)) { return "active"; }
    if (/^Lane scores|^Wake scorecard|^Bots/.test(src)) { return "farm"; }
    if (/^Hardware|^Share |^NAS/.test(src)) { return "health-summary"; }
    return "status";
  }
  function stripWhy(p) {   // the plain reason: the Status tile's own note, without its Live/Stale prefix and never an exception name
    var d = String(p.detail || "").replace(/^(Live|Stale|No data),\s*/, function (m0, w) { return w === "Live" ? "" : w.toLowerCase() + ": "; });
    d = d.replace(/:\s*[A-Z][A-Za-z]*(Error|Exception)\b.*$/, "");
    if (p.source === "Scheduled jobs" && d) { d = "these jobs failed or are overdue: " + d; }
    return d || (p.state === "grey" ? "no fresh reading" : "see its panel");
  }
  function hwRender() {
    var now = mono(), el = $("#hw");
    if (!el) { return; }
    var stOk = HW.strip && (now - HW.stripAt) / 1000 <= HW_MAX_AGE_S;
    var hwOk = stOk && HW.hw && (now - HW.hwAt) / 1000 <= HW_MAX_AGE_S;
    var s = stOk ? HW.strip : null;
    var ovState = s ? s.state : "grey";
    var ovDetail = s ? (s.problems.length ? s.problems.slice(0, 4).map(function (p) { return p.source + " " + p.state; }).join(", ") + (s.problems.length > 4 ? ", +" + (s.problems.length - 4) + " more" : "") : "all sources green")
      : "unknown: " + (HW.stripErr || "no recent answer");
    var ovTitle = s ? s.label + (s.problems.length ? ": " + s.problems.map(function (p) { return p.source + " (" + p.state + "): " + p.detail; }).join("; ") : "") : ovDetail;


    var ovSpec = s ? {kind: "Health", title: s.label, state: s.state, sub: "Worst state wins. Read " + String(s.at || "").replace("T", " ").slice(0, 16) + " UTC; refreshed every 30 s.",
      table: {head: ["Item", "State", "Why", "Open"], rows: s.problems.filter(function (p) { return p.source !== "Status overall"; }).map(function (p) { return [p.source, STRIP_WORD[p.state] || p.state, stripWhy(p), {t: STRIP_TAB_LABEL[stripTab(p.source)] || "Status", go: stripTab(p.source)}]; })},
      note: s.problems.length ? "" : "Every source is green."} : null;
    var cells = ['<div class="hwc hw-overall" role="button" tabindex="0" aria-label="' + esc((s ? s.label : "Unknown") + ": show what is behind it") + '" title="' + esc(ovTitle) + '"' + (ovSpec ? ' data-dt="' + esc(JSON.stringify(ovSpec)) + '"' : "") + ">" + dot(ovState) + '<div><div class="n">' + esc(s ? s.label : "Unknown") + '</div><div class="d">' + esc(ovDetail) + (ovSpec && s.problems.length ? " · open" : "") + "</div></div></div>"];
    var names = [["mini", "Mac mini"], ["macbook", "MacBook"], ["nas", "NAS"], ["network", "UniFi network"], ["backup", "Backup and recovery"]];
    cells = cells.concat(names.map(function (n) {
      var x = hwOk ? (HW.hw[n[0]] || {}) : {state: "grey", detail: "unknown: " + (HW.hwErr || (stOk ? "no recent answer" : "Home strip not answering"))};
      return '<div class="hwc" title="' + esc(x.detail) + '">' + dot(x.state || "grey") + '<div><div class="n">' + n[1] + '</div><div class="d">' + esc(x.detail || "no data") + "</div></div></div>";
    }));
    el.innerHTML = cells.join("");
  }
  function hardware() {
    if (SITE && SITE.home && SITE.home.indexOf("machines") < 0) { $("#hw").classList.add("hidden"); return; }   // 1.35.0

    var grp = groupOf(page); if (!grp || grp.id !== "health") { $("#hw").classList.add("hidden"); return; }
    $("#hw").classList.remove("hidden");
    hwRender();   // ages out an answer that never came back (a hung request) before asking again


    var hs = ++HW.hwSeq, ss = ++HW.stSeq, t0 = mono();
    api("hardware").then(function (h) { if (hs > HW.hwGot) { HW.hwGot = hs; HW.hw = h; HW.hwAt = t0; HW.hwErr = ""; } })
      .catch(function (e) { if (hs > HW.hwGot) { HW.hwGot = hs; HW.hw = null; HW.hwErr = String(e && e.message || e); } }).then(hwRender);
    api("home_strip").then(function (d) { if (ss > HW.stGot) { HW.stGot = ss; HW.strip = d; HW.stripAt = t0; HW.stripErr = ""; } })
      .catch(function (e) { if (ss > HW.stGot) { HW.stGot = ss; HW.strip = null; HW.stripErr = String(e && e.message || e); } }).then(hwRender);
  }



  var SH = {seq: 0, got: 0, at: 0, shown: false};
  var SH_MAX_AGE_S = 90;
  function shareTile() {
    if (SH.shown && (mono() - SH.at) / 1000 > SH_MAX_AGE_S) {
      SH.shown = false;
      fill("shares", '<span class="err">Unknown: no share listing answer for over ' + SH_MAX_AGE_S + " s</span>");
    }
    var my = ++SH.seq, t0 = mono();
    api("shares").then(function (d) {
      if (my <= SH.got) { return; }
      SH.got = my;
      if ((mono() - t0) / 1000 > SH_MAX_AGE_S) {   // r3 F13: an answer slower than the limit is old on arrival
        SH.shown = false;
        fill("shares", '<span class="err">Unknown: the share listing answered too late (over ' + SH_MAX_AGE_S + " s)</span>");
        return;
      }
      SH.at = t0; SH.shown = true;
      var rows = d.shares || [];
      if (!rows.length) { fill("shares", '<span class="muted">No shares configured</span>'); return; }
      fill("shares", '<div class="tiles">' + rows.map(function (r) {
        var word = r.listable ? (r.state === "green" ? "lists" : "lists, check") : "not listable";
        return '<div class="tile" title="' + esc(r.path + ": " + r.detail) + '"><div class="l">' + dot(r.state) + esc(r.name) + '</div><div class="s">' +
          esc(word + " · " + r.detail + (r.ms != null ? " · " + r.ms + " ms" : "")) + "</div></div>";
      }).join("") + '</div><div class="muted sb-note">A real listing of each share, ' + esc(d.timeout_s) + " s timeout, checked " + esc(String(d.at || "").replace("T", " ").slice(0, 19)) + "</div>");
    }).catch(function (e) {
      if (my <= SH.got) { return; }
      SH.got = my; SH.shown = false;
      fill("shares", '<span class="err">Unknown: share listing not answering (' + esc(String(e && e.message || e)) + ")</span>");
    });
  }
  function version() {
    api("release").then(function (r) { $("#ver").textContent = "v1"; $(".brandmark").title = r.name + " | prod " + r.prod + " | dashboard " + r.dashboard; }).catch(function () {});
  }





  var SB = {data: null, got: 0, err: ""};
  function ageText(s) {
    if (s == null || isNaN(s)) { return ""; }
    if (s < 60) { return Math.round(s) + " s"; }
    if (s < 3600) { return Math.round(s / 60) + " m"; }
    if (s < 172800) { return (Math.round(s / 360) / 10) + " h"; }
    return Math.round(s / 86400) + " d";
  }
  function spark(pts) {
    if (!pts || pts.length < 2) { return '<div class="sb-trend none">no 24 h trend yet</div>'; }
    var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts), span = (hi - lo) || 1, w = 120, h = 22;
    var d = pts.map(function (v, i) { return (i ? "L" : "M") + (i * w / (pts.length - 1)).toFixed(1) + " " + (h - 2 - (v - lo) * (h - 4) / span).toFixed(1); }).join(" ");
    return '<svg class="sb-trend" viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="none" aria-label="last 24 hours"><path d="' + d + '"/></svg>';
  }


  function sbTileState(t, nowMs, pageMaxAge) {
    var age = t.data_at ? (nowMs - new Date(t.data_at).getTime()) / 1000 : null;
    var state = t.state;
    if (state === "live") {
      if (t.expires_at) { if (!(nowMs <= new Date(t.expires_at).getTime())) { state = "stale"; } }
      else if (age == null || age > (pageMaxAge || 900)) { state = "stale"; }
    }
    return {state: state, age: age};
  }
  function sbTile(t) {
    var maxAge = typeof t.max_age_s === "number" ? t.max_age_s : (SB.data.max_age_s || 900);   // 1.43.15: own expiry (localq); 0 stays 0
    var ts = sbTileState(t, Date.now(), SB.data.max_age_s), age = ts.age, state = ts.state;
    if (SB.err && state === "live") { state = "stale"; }
    var missed = t.id === "localq" && ts.state !== "live";   // 1.43.15: a missed heartbeat is a failure; a page that lost the server is only Stale
    var colour = state === "live" ? t.colour : (t.id === "heartbeat" || missed ? "red" : "none");
    var label = missed ? "Missed" : state === "live" ? "Live" : state === "stale" ? "Stale" : "No data";
    var num = state === "nodata" || t.value == null ? "&ndash;" : esc(t.value);
    var spec = {kind: "Status tile", id: t.id, title: t.title, state: state === "live" ? t.colour : "",
      badges: [label, t.golden && "golden signal: " + t.golden].filter(Boolean),
      stats: [[t.value == null ? "No data" : t.value, t.unit], [age == null ? "n/a" : ageText(age), "data age"]],
      facts: [["Source", t.feed], ["Data time", t.data_at], ["State", label]], text: [["Detail", t.note]], note: "Rule: older than " + Math.round(maxAge / 60) + " minutes is " + (t.id === "localq" ? "Missed, and so is a missing or failed source." : "Stale; a missing or failed source is No data.")};
    return '<a class="sbt c-' + esc(colour) + " st-" + esc(state) + '" href="' + esc(t.link) + '" title="' + esc(t.note) + '">' +
      '<div class="sb-h"><span class="sb-name">' + esc(t.title) + '</span><span class="sb-info" data-dt="' + esc(JSON.stringify(spec)) + '" title="Details">i</span></div>' +
      '<div class="sb-v"><span class="sb-n">' + num + '</span><span class="sb-u">' + esc(t.unit) + "</span></div>" +
      (state === "live" ? spark(t.trend) : '<div class="sb-trend none">' + (state === "stale" ? "reading is old" : "source missing") + "</div>") +
      '<div class="sb-f"><span class="sb-s">' + label + "</span>" + (age != null ? '<span class="sb-age">data ' + esc(ageText(age)) + " old</span>" : '<span class="sb-age">no data time</span>') + "</div></a>";
  }
  function sbRender() {
    var d = SB.data;
    if (!d) { fill("sb-overview", '<span class="err">No data: status board not answering' + (SB.err ? " (" + esc(SB.err) + ")" : "") + "</span>"); fill("sb-areas", ""); return; }
    var ov = d.tiles.filter(function (t) { return t.group === "overview"; }), ar = d.tiles.filter(function (t) { return t.group !== "overview"; });
    var gotAge = (Date.now() - SB.got) / 1000;
    var head = SB.err ? '<div class="sb-warn">Status not refreshed for ' + esc(ageText(gotAge)) + ": " + esc(SB.err) + ". Tiles are marked Stale.</div>" : "";
    fill("sb-overview", head + '<div class="sbg">' + ov.map(sbTile).join("") + "</div>");
    fill("sb-areas", '<div class="sbg">' + ar.map(sbTile).join("") + "</div>" + (d.trend_note ? '<div class="muted sb-note">' + esc(d.trend_note) + "</div>" : ""));
  }

  function appLauncher() {
    api("launcher").then(function (t) {
      fill("apps", '<div class="tiles">' + t.map(function (x) {
        return '<button class="tile" data-app="' + esc(x.id) + '"><div class="l">' + dot(x.state) + esc(x.label) + '</div><div class="s">' + esc(x.status || "open") + "</div></button>";
      }).join("") + "</div>");
      Array.prototype.forEach.call(document.querySelectorAll("#apps .tile"), function (b) {
        b.onclick = function () { post("/api/launch", {app: b.getAttribute("data-app")}); };
      });
    }).catch(function (e) { fail("apps", e); });
  }




  function newVersionNote(m) {
    var g = gen;
    api("update_check").then(function (u) {
      if (g !== gen || !u || !u.newer || !u.latest || $(".ds-update", m)) { return; }
      if (!/^https:\/\/github\.com\/dafbwd14\/Conuco\/[A-Za-z0-9\/._-]*$/.test(String(u.latest.notes_url))) { u.latest.notes_url = "https://github.com/dafbwd14/Conuco/releases"; }
      var L = u.latest, d = document.createElement("div");
      d.className = "ds-update"; d.setAttribute("role", "status");
      d.innerHTML = '<span class="ds-chip">New</span><span>Conuco <b>' + esc(L.version) + "</b> is out" + (L.date ? " (" + esc(L.date) + ")" : "") +
        ". You run " + esc(u.running) + '.</span><a href="' + esc(L.notes_url) + '" target="_blank" rel="noopener noreferrer">What is new</a>' +
        '<a href="#updates">How to update</a>';
      m.insertBefore(d, m.firstChild);
    }).catch(function () { /* not an admin, offline or switched off: say nothing */ });
  }







  var GUIDE = "1", GUIDE_LAY = null, guideOff = "", guideGo = false, guideAt = "";   /* guideAt: the open guide's card on this Home */
  function guideClosed() {
    if (guideOff) { return guideOff === GUIDE; }
    try { return localStorage.getItem("conuco.guide.closed") === GUIDE; } catch (e) { return false; }
  }
  function guideSet(v) {
    guideOff = "";   /* the browser's storage decides, so every tab agrees; held here only when it refuses */
    try { if (v === GUIDE) { localStorage.setItem("conuco.guide.closed", v); } else { localStorage.removeItem("conuco.guide.closed"); } } catch (e) { guideOff = v; /* until reload */ }
  }
  function guideShow(id) {   /* after the button was pressed: bring the card into view, once it and the chat above it have drawn */
    var g = gen, left = 40, t = setInterval(function () {
      var s = document.getElementById(id), hd = document.querySelector("header.top");
      if (g !== gen || !s) { clearInterval(t); return; }
      if (--left > 0 && (!s.querySelector("[data-guide-close]") || $("#page .body.muted") === $("#page .body"))) { return; }
      clearInterval(t); s.style.scrollMarginTop = ((hd ? hd.offsetHeight : 0) + 10) + "px"; s.scrollIntoView({block: "start"});
    }, 100);
  }
  function guideButton() {   /* only where this site and the role in view can have the guide */
    var b = $("#guidebtn"); if (!b) { return; }
    var put = function () { b.classList.toggle("hidden", !(GUIDE_LAY || []).some(function (x) { return x && x.guide === true && (!x["with"] || visibleTabs().indexOf(String(x["with"])) >= 0); })); };
    put(); if (GUIDE_LAY) { return; }
    fetch("/api/layout/current").then(function (r) { return r.json(); }).then(function (r) { if (!GUIDE_LAY) { guideLayout(r); } }).catch(function () { /* no layout yet: the next Home load brings one */ });
  }
  function guideLayout(r) {   /* only a good read is kept, also one without a guide; every Home load hands its own over */
    var d = r && r.ok && r.data; if (!d || !d.pages) { return; }
    GUIDE_LAY = d.view !== "external" && Array.isArray(d.pages.home) ? d.pages.home : []; guideButton();
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target && ev.target.closest ? ev.target.closest("[data-guide-close]") : null; if (!b) { return; }
    guideSet(GUIDE);
    var s = b.closest("section"); if (s) { s.remove(); }
    if ($("#guidebtn")) { $("#guidebtn").focus(); }
  });
  function homeWidgets(m) {
    var g = gen, show = guideGo;
    guideGo = false; guideAt = "";   /* one press, one scroll, also when this load fails */
    Promise.all([fetch("/api/widgets").then(function (r) { return r.json(); }), fetch("/api/layout/current").then(function (r) { return r.json(); })]).then(function (res) {
      if (g !== gen || page !== "home") { return; }
      guideLayout(res[1]);
      var cat = res[0].data || [], lay = res[1].ok ? res[1].data : {view: "external", pages: {}};
      var slots = lay.pages && lay.pages.home;
      if (!Array.isArray(slots) || !slots.length) { return; }
      VIEW = lay.view === "external" ? "external" : "internal";
      var byId = {}; cat.forEach(function (w) { byId[w.id] = w; });
      slots = slots.filter(function (x) { var w = x && byId[x.widget]; return w && !(lay.view === "external" && w.tag === "internal") && (!x["with"] || visibleTabs().indexOf(String(x["with"])) >= 0) && !(x.guide === true && guideClosed()); }).slice(0, 12);
      var top = "", rest = "";
      slots.forEach(function (x, k) {
        var w = byId[x.widget], h = card("hx" + k, Math.max(3, Math.min(12, Number(x.w) || 12)), typeof x.title === "string" ? x.title : w.title);
        if (x.top === true) { top += h; } else { rest += h; }
      });
      if (top) { m.insertAdjacentHTML("afterbegin", top); }
      if (rest) { m.insertAdjacentHTML("beforeend", rest); }
      slots.forEach(function (x, k) { mountWidget(byId[x.widget], "hx" + k, "home", x.opts); if (x.guide === true) { guideAt = "hx" + k; if (show) { guideShow(guideAt); } } });
    }).catch(function () { /* Home keeps its fixed cards */ });
  }
  function home() {
    var m = $("#page");



    var H = SITE && SITE.home, want = function (k) { return !H || H.indexOf(k) >= 0; };
    m.innerHTML = (want("envstat") ? card("envstat", 12, "Environment status") : "") +
      (want("brief") ? card("brief", 12, "What needs you and what is broken") : "") +
      (want("hardware") ? card("hardware", 12, "Hardware") : "") + (want("apps") ? card("apps", 12, "App launcher") : "") +
      (want("overview") ? card("sb-overview", 12, "What is running") : "") + (want("areas") ? card("sb-areas", 12, "Areas") : "") +
      (want("links") ? card("homelinks", 12, "Elsewhere") : "");
    newVersionNote(m);
    homeWidgets(m);
    if (want("envstat")) { every(30, envStatus); }
    if (want("brief")) { briefCard(); }
    if (want("hardware")) {
      if (window.ConucoHardware) {
        var hwHome = window.ConucoHardware.mount("hardware", {post: post});
        every(300, hwHome.reload); every(30, hwHome.poll);
      } else { fail("hardware", "hardware.js missing"); }
    }
    if (want("apps")) { every(20, appLauncher); }
    if (want("overview") || want("areas")) {
      every(30, function () {
        api("status").then(function (d) { SB.data = d; SB.got = Date.now(); SB.err = ""; sbRender(); })
          .catch(function (e) { SB.err = String(e.message || e); sbRender(); });
      });
      timers.push(setInterval(sbRender, 15000));
    }
    if (want("links")) {
      fill("homelinks", '<div class="homelinks"><a href="#approvals">Approval queue</a><a href="#brain">Brain board and catalog</a>' +
        '<a href="#jobs">Scheduled tasks</a><a href="#status">Runs and usage</a><a href="#notes">Release notes</a></div>');
    }
  }


  function decideParts(x) {   // an item's id and the rest of its text; for a job also when it runs and the note in brackets
    var ref = x.ref || {}, text = String(x.text || ""), id = String(ref.id || ""), rest = text;
    if (id && text.indexOf(id) === 0) { rest = text.slice(id.length).replace(/^\s+/, ""); }
    if (ref.type !== "job" && rest.length >= 120) { rest += "…"; }   // the feed cuts a title at 120 characters: say so; the details hold the whole text
    var o = { id: ref.type === "job" ? id.replace(/^com\.conuco\./, "") : id, rest: rest, when: "", note: "" };
    if (ref.type === "job") {
      var m = /^(running|held|next\s+\S+)?\s*(?:\((.*)\))?$/.exec(rest);
      if (m) { o.when = m[1] || ""; o.note = m[2] || ""; }
    }
    return o;
  }
  function decideBoard(d, f) {   // f: "" for the whole board, or you, attn, jobs, work for one group
    if (!d.length) { return "Nothing running"; }
    var you = [], attn = [], jobs = [], work = [], machines = [], by = {}, held = 0;
    d.forEach(function (x) {
      if (x.state === "grey" && (x.ref || {}).type === "job") { held++; return; }   // 1.72.1: a held job is not "on track"; it is counted under the list
      var bad = x.state === "red" || x.state === "amber";
      if (x.needs_owner) { you.push(x); } else if (bad) { attn.push(x); } else if ((x.ref || {}).type === "job") { jobs.push(x); } else { work.push(x); }
    });
    jobs.sort(function (a, b) { return (decideParts(a).when === "running" ? 0 : 1) - (decideParts(b).when === "running" ? 0 : 1); });
    work.forEach(function (x) { var m = x.machine || "Unassigned"; if (!by[m]) { by[m] = []; machines.push(m); } by[m].push(x); });
    function attr(x) {   // the same data attributes as before, so a row still opens its details; the full text is the hover title
      var ref = x.ref || {}, k = ref.type === "queue" ? "data-queue" : ref.type === "job" ? "data-job" : ref.type === "register" ? "data-register" : ref.type === "card" ? "data-card" : "";
      return (k ? " " + k + '="' + esc(ref.id) + '"' : "") + ' title="' + esc(x.text + (x.owner && x.owner !== x.machine ? " | " + x.owner : "")) + '"';
    }
    function row(x, cls) {
      var p = decideParts(x), job = (x.ref || {}).type === "job";
      return '<div class="db-row' + (cls ? " " + cls : "") + '"' + attr(x) + ">" + (cls ? dot(x.state) : "") + '<span class="db-id">' + esc(p.id) + '</span><span class="db-tx">' + esc(job ? (p.note || p.when || p.rest) : p.rest) + "</span>" +
        (job ? (p.note && p.when ? '<span class="db-wn">' + esc(p.when) + "</span>" : "") : (x.owner ? '<span class="db-by">' + esc(x.owner) + "</span>" : "")) + "</div>";
    }
    function chip(x) {
      var p = decideParts(x);
      return '<div class="db-row"' + attr(x) + ">" + dot(x.state) + '<span class="db-id db-nm">' + esc(p.id) + '</span><span class="db-wn">' + esc(p.when || p.rest) + "</span></div>";
    }
    function head(label, n) { return '<div class="db-h">' + esc(label) + " <span>" + n + "</span></div>"; }
    function none(text) { return '<div class="muted">' + esc(text) + "</div>"; }
    function tile(key, n, cls, label) {
      return '<button type="button" class="db-n ' + (n ? cls : "zero") + '" data-dbf="' + key + '" aria-pressed="' + (f === key ? "true" : "false") + '" title="Show only these; click again for all"><b>' + n + "</b>" + esc(label) + "</button>";
    }
    var anyRed = attn.some(function (x) { return x.state === "red"; });
    var h = '<div class="db-sum">' + tile("you", you.length, "amber", "waiting on you") + tile("attn", attn.length, anyRed ? "red" : "amber", "need attention") +
      tile("jobs", jobs.length, "green", "jobs on track") + tile("work", work.length, "blue", "work in progress") + "</div>";
    var sYou = head("Waiting on you", you.length) + (you.map(function (x) { return row(x, "you"); }).join("") || none("Nothing is waiting on you."));
    var sAttn = head("Needs attention", attn.length) + (attn.map(function (x) { return row(x, "bad"); }).join("") || none("Nothing needs attention."));


    var CAP = f ? 1e9 : 6;
    function more(key, n) { return n > CAP ? '<button type="button" class="hb-more db-more" data-dbf="' + key + '" aria-pressed="false">View all ' + n + "</button>" : ""; }
    var sJobs = head("Jobs on track", jobs.length) + (jobs.length ? '<div class="db-grid">' + jobs.slice(0, CAP).map(chip).join("") + "</div>" + more("jobs", jobs.length) : none("No job is running or scheduled.")) + (held ? '<div class="muted">' + held + ' more held, not loaded. <a href="#jobs">Scheduled tasks</a> names them.</div>' : "");
    var sWork = head("Work in progress", work.length) + (machines.map(function (m) {
      return '<div class="db-m">' + esc(m) + ' <span class="muted">' + by[m].length + '</span></div><div class="db-grid wide">' + by[m].slice(0, CAP).map(function (x) { return row(x, ""); }).join("") + "</div>" + more("work", by[m].length);
    }).join("") || none("Nothing in progress."));
    if (f === "you") { return h + sYou; }
    if (f === "attn") { return h + sAttn; }
    if (f === "jobs") { return h + sJobs; }
    if (f === "work") { return h + sWork; }
    return h + '<div class="db-top"><div>' + sYou + sAttn + "</div><div>" + sJobs + "</div></div>" + sWork;
  }





  function briefCard() {
    every(60, function () {
      api("brief").then(function (b) {
        var needs = (b.needs_owner || []), tasks = (b.owner_tasks || []), failed = (b.failed_jobs || []), apart = (b.failed_unreported || []), below = (b.below_bar_jobs || []);
        var sync = b.board_sync || {}, tr = b.training || {};
        function grp(title, n, rows, more) {
          var h = '<div class="hb-g"><div class="hb-h"><span>' + esc(title) + '</span><b>' + esc(n) + "</b></div>";
          h += rows.length ? rows.slice(0, 3).join("") : '<div class="hb-none">Nothing here</div>';
          if (Math.max(n, rows.length) > 3) { h += '<a class="hb-more" href="' + more + '">View all ' + esc(Math.max(n, rows.length)) + "</a>"; }
          return h + "</div>";
        }
        var needRows = needs.map(function (i) { return '<div class="hb-r" data-queue="' + esc(i.id) + '"><span class="ds-chip warn">' + esc(i.id) + '</span><span class="tx">' + esc(i.title) + "</span></div>"; })
          .concat(tasks.map(function (r) { return '<div class="hb-r" data-register="' + esc(r.id) + '"><span class="ds-chip">' + esc(r.id) + '</span><span class="tx">' + esc(r.item) + "</span></div>"; }))
          .concat((b.owner_cards || []).map(function (c) { return '<div class="hb-r"><span class="ds-chip">' + esc(c.id) + '</span><span class="tx">' + esc(c.task) + "</span></div>"; }));   // 1.63.0: board cards whose next owner is Owner
        var brokeRows = failed.map(function (j) { return '<div class="hb-r" data-job="' + esc(j) + '">' + dot("red") + '<span class="tx">' + esc(String(j).replace("com.conuco.", "")) + '</span><span class="why">failed</span></div>'; })
          .concat(apart.map(function (j) { return '<div class="hb-r" data-job="' + esc(j) + '">' + dot("red") + '<span class="tx">' + esc(String(j).replace("com.conuco.", "")) + '</span><span class="why">failed, no status file</span></div>'; }))
          .concat(below.map(function (j) { return '<div class="hb-r" data-job="' + esc(j.label) + '">' + dot("amber") + '<span class="tx">' + esc(j.label.replace("com.conuco.", "")) + '</span><span class="why">' + esc(j.note) + "</span></div>"; }));
        var h = '<div class="hb">' + grp("Waiting on you", Math.max(b.needs_owner_count || 0, needs.length) + Math.max(b.owner_tasks_count || 0, tasks.length) + (b.owner_cards_count || 0), needRows, "#approvals") +
          grp("Broken or below the bar", failed.length + apart.length + below.length, brokeRows, "#jobs") + "</div>";
        h += '<div class="hb-foot">' + dot(sync.partial ? "amber" : "green") + "<span>Board sync " + esc(localTime(sync.at, true)) + " · " + esc(Number(sync.cards || 0).toLocaleString("en-US")) + " cards</span>" +
          '<span class="sep"></span><span>Last training run ' + esc(tr.run || "none") + (tr.result ? " · " + esc(tr.result) : "") + "</span></div>";
        fill("brief", h);
      }).catch(function (e) { fail("brief", e); });
    });
  }
  function approvals() {
    var m = $("#page");
    m.innerHTML = card("approvals", 12, "Approval queue") + card("decide", 12, "Decision board");
    var decide = { f: "", sig: "", d: null };   // 1.27.0: grouped Decision board; f is the group a count has filtered to
    function paintDecide() {
      var el = document.getElementById("decide"); if (!el || !decide.d) { return; }
      var body = $(".body", el), key = decide.f + "|" + JSON.stringify(decide.d);
      if (key === decide.sig && $(".db-sum", el)) { return; }   // nothing changed: leave focus and hover where they are
      var had = document.activeElement && el.contains(document.activeElement) ? document.activeElement.getAttribute("data-dbf") : null;
      body.style.minHeight = decide.f ? body.offsetHeight + "px" : "";   // a filter must not make the page jump
      decide.sig = key; fill("decide", decideBoard(decide.d, decide.f));
      if (had) { var b = el.querySelector('[data-dbf="' + had + '"]'); if (b) { b.focus(); } }
    }
    document.getElementById("decide").addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest("[data-dbf]") : null; if (!b) { return; }
      var k = b.getAttribute("data-dbf"); decide.f = decide.f === k ? "" : k; paintDecide();
    });
    every(30, function () {
      api("decisions").then(function (d) { decide.d = d || []; paintDecide(); }).catch(function (e) { decide.sig = ""; fail("decide", e); });
    });
    every(60, renderApprovals);
  }
  function lanesCard() {
    every(120, function () {
      api("lanes").then(function (l) {
        fill("lanes", '<div class="lanes">' + l.map(function (x) {
          var spec = {kind: "Lane score", title: x.lane + " lane", state: x.state, stats: [[x.score == null ? "n/a" : x.score, "score (PASS share)"], [x.pass, "PASS"], [x.fail, "FAIL"], [x.pending, "pending"]],
            facts: [["Cards in 7 days", x.cards_7d], ["Provisional", x.provisional ? "yes, until the fidelity rubric is approved" : "no"]],
            cardsBy: {field: "Lane", value: x.lane, title: "Latest cards in this lane"}, note: "Score is the PASS share of verified cards over 7 days."};
          return '<div class="lane" data-dt="' + esc(JSON.stringify(spec)) + '" title="7 days: ' + x.pass + " PASS, " + x.fail + " FAIL, " + x.pending + ' pending"><div class="muted">' + esc(x.lane) + '</div><div class="sc ' + esc(x.state) + '">' + (x.score == null ? "n/a" : esc(x.score)) + '</div><div class="muted">' + esc(x.cards_7d) + " cards, 7d</div></div>";
        }).join("") + '</div><div class="muted" style="margin-top:8px">Score is PASS share of verified cards over 7 days. Provisional until the fidelity rubric is approved. Click a lane for its cards.</div>');

      }).catch(function (e) { fail("lanes", e); });
    });
  }

  function renderApprovals() {
    api("queue").then(function (q) {
      var open = q.filter(function (i) { var d = i.dashboard; return i.needs_owner && !(d && d.decision !== "hold"); });  // approved or disapproved leave the list; held stay parked
      if (!open.length) { fill("approvals", "No approval is waiting. Tasks and cards that wait on you are listed below."); return; }
      fill("approvals", open.map(function (i) {
        var d = i.dashboard;
        return '<div class="appr"><div class="h" data-queue="' + esc(i.id) + '">' + esc(i.id) + " " + esc(i.title) + '</div><div class="b">' + esc(i.body.trim().slice(0, 900)) + '</div>' +
          (i.sha256 ? '<div class="mono muted">SHA-256 ' + esc(i.sha256.slice(0, 8)) + "..." + esc(i.sha256.slice(-6)) + "</div>" : "") +
          (d ? '<div class="pill owner">' + esc(d.decision.toUpperCase()) + " " + esc(String(d.at).slice(11, 16)) + ": " + esc(d.words) + "</div>" :
            '<div class="acts"><button class="btn ok" data-i="' + esc(i.id) + '" data-d="approve">Approve</button><button class="btn hold" data-i="' + esc(i.id) + '" data-d="hold">Hold</button><button class="btn no" data-i="' + esc(i.id) + '" data-d="disapprove">Disapprove</button></div>') + "</div>";
      }).join(""));
      Array.prototype.forEach.call(document.querySelectorAll("#approvals .acts .btn"), function (b) {
        b.onclick = function () { decide(b.getAttribute("data-i"), b.getAttribute("data-d")); };
      });
    }).catch(function (e) { fail("approvals", e); });
  }

  function decide(item, decision) {
    var verb = {approve: "Approve", hold: "Hold", disapprove: "Disapprove"}[decision];
    var M = $("#modal");
    M.innerHTML = '<div class="mbox"><h3>' + verb + " " + esc(item) + '</h3><div class="muted">Your exact words go to QUEUE.md and the card, as typed.</div>' +
      '<input id="mw" value="' + esc(verb + " " + item) + '">' + (decision === "disapprove" ? '<div>Reason (required)</div><textarea id="mr" rows="3"></textarea>' : "") +
      '<div id="me" class="err"></div><div class="acts" style="display:flex;gap:8px"><button class="btn" id="mc">Cancel</button><button class="btn ok" id="mo">Record</button></div></div>';
    M.classList.remove("hidden");
    $("#mc").onclick = function () { M.classList.add("hidden"); };
    $("#mo").disabled = !!APPROVE_BUSY[item];
    $("#mo").onclick = function () {
      var words = $("#mw").value.trim(), reason = decision === "disapprove" ? $("#mr").value.trim() : "";
      if (!words) { $("#me").textContent = "Words are required."; return; }
      if (decision === "disapprove" && !reason) { $("#me").textContent = "A reason is required to disapprove."; return; }
      var btn = $("#mo"); if (btn.disabled || APPROVE_BUSY[item]) return;   // one submit per item (TKT-1575)
      btn.disabled = true; APPROVE_BUSY[item] = true;
      var free = function (msg) { delete APPROVE_BUSY[item]; btn.disabled = false; $("#me").textContent = msg; };
      post("/api/approve", {item: item, decision: decision, words: words, reason: reason}).then(function (r) {
        if (!r || !r.ok) { free((r && r.error) || "Not saved: unknown error"); return; }
        var done = function () { delete APPROVE_BUSY[item]; M.classList.add("hidden"); renderApprovals(); };   // guard lasts until the list shows the new state
        if (r.note) { $("#me").textContent = r.note; setTimeout(done, 4000); return; }
        done();
      }, function () { free("Not saved: the dashboard did not answer. Check the queue before trying again."); });
    };
  }




  var DT = {el: null, stack: [], cards: null, cardsAt: 0};
  function dtEnsure() {
    if (DT.el) { return DT.el; }
    var m = document.createElement("div");
    m.id = "dt"; m.className = "dt-modal hidden";
    m.innerHTML = '<div class="dt-box" role="dialog" aria-modal="true"></div>';
    m.addEventListener("click", function (ev) { if (ev.target === m) { dtClose(); } });
    document.body.appendChild(m);
    DT.el = m;
    return m;
  }
  document.addEventListener("click", function (ev) { var a = ev.target && ev.target.closest && ev.target.closest("a.dt-go"); if (a) { dtClose(); } }, true);
  function dtClose() { if (DT.el) { DT.el.classList.add("hidden"); DT.el.firstChild.innerHTML = ""; } DT.stack = []; }
  function dtBack() { DT.stack.pop(); var prev = DT.stack.pop(); if (prev) { dtOpen(prev); } else { dtClose(); } }
  function safeUrl(u) { return /^https:\/\/[^\s"'<>]+$/.test(String(u || "")) ? String(u) : ""; }
  function txt(v) { return v == null ? "" : (typeof v === "object" ? JSON.stringify(v) : String(v)); }
  function dtOpen(spec) {
    if (!spec || typeof spec !== "object") { return; }
    var m = dtEnsure(), box = m.firstChild;
    DT.stack.push(spec);
    var st = spec.state ? '<span class="dot ' + esc(spec.state) + '"></span>' : "";
    var h = '<div class="dt-top"><span class="dt-kind">' + esc(spec.kind || "Details") + "</span>" + (spec.id ? '<span class="dt-id mono">' + esc(spec.id) + "</span>" : "") +
      '<span class="dt-nav">' + (DT.stack.length > 1 ? '<button class="dt-b dt-back" title="Back">&#8249;</button>' : "") + '<button class="dt-b dt-x" title="Close (Esc)">&#215;</button></span></div>' +
      '<div class="dt-title">' + st + esc(spec.title || "") + "</div>" + (spec.sub ? '<div class="dt-sub muted">' + esc(spec.sub) + "</div>" : "");
    if (spec.badges && spec.badges.length) { h += '<div class="dt-badges">' + spec.badges.filter(Boolean).map(function (b) { return '<span class="dt-badge">' + esc(b) + "</span>"; }).join("") + "</div>"; }
    if (spec.stats && spec.stats.length) { h += '<div class="dt-stats">' + spec.stats.map(function (x) { return "<div><b>" + esc(txt(x[0])) + "</b><span>" + esc(x[1]) + "</span></div>"; }).join("") + "</div>"; }
    var facts = (spec.facts || []).filter(function (f) { return f && f[1] != null && txt(f[1]) !== ""; });
    if (facts.length) { h += '<div class="dt-facts">' + facts.map(function (f) { return '<div class="dt-fk">' + esc(f[0]) + '</div><div class="dt-fv">' + esc(txt(f[1])) + "</div>"; }).join("") + "</div>"; }
    (spec.lists || []).forEach(function (l) {
      if (!l || !l[1] || !l[1].length) { return; }
      h += '<div class="dt-sec">' + esc(l[0]) + '</div><ul class="dt-list">' + l[1].map(function (x) { return "<li>" + esc(txt(x)) + "</li>"; }).join("") + "</ul>";
    });
    if (spec.table && spec.table.rows && spec.table.rows.length) {
      h += (spec.table.title ? '<div class="dt-sec">' + esc(spec.table.title) + "</div>" : "") + '<div class="dt-tw"><table class="dt-table"><thead><tr>' + (spec.table.head || []).map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") +
        "</tr></thead><tbody>" + spec.table.rows.map(function (r) { return "<tr>" + r.map(function (c) {

          if (c && typeof c === "object" && !Array.isArray(c)) {
            var go = String(c.go || "").replace(/[^a-z0-9_-]/gi, "");
            return "<td>" + (go ? '<a class="dt-go" href="#' + esc(go) + '">' + esc(c.t || "Open") + "</a>" : esc(c.t || "")) + "</td>";
          }
          return "<td>" + esc(txt(c)) + "</td>"; }).join("") + "</tr>"; }).join("") + "</tbody></table></div>";
    }
    (spec.text || []).forEach(function (t) { if (t && t[1]) { h += '<div class="dt-sec">' + esc(t[0]) + '</div><div class="dt-text">' + esc(txt(t[1])) + "</div>"; } });
    if (spec.cards && spec.cards.length) { h += '<div class="dt-sec">Board cards</div><div class="dt-cards" data-cardlist="' + esc(spec.cards.join(",")) + '"><span class="muted">Loading</span></div>'; }
    if (spec.cardsBy) { h += '<div class="dt-sec">' + esc(spec.cardsBy.title || "Board cards") + '</div><div class="dt-cards" data-cardsby="' + esc(JSON.stringify(spec.cardsBy)) + '"><span class="muted">Loading</span></div>'; }
    var link = spec.link && safeUrl(spec.link[1]);
    if (link || spec.note) { h += '<div class="dt-foot">' + (spec.note ? '<span class="muted">' + esc(spec.note) + "</span>" : "") + (link ? '<button class="dt-open" data-url="' + esc(link) + '">' + esc(spec.link[0] || "Open") + " &#8599;</button>" : "") + "</div>"; }
    box.innerHTML = h;
    m.classList.remove("hidden");
    box.scrollTop = 0;
    $(".dt-x", box).onclick = dtClose;
    var back = $(".dt-back", box); if (back) { back.onclick = dtBack; }
    var op = $(".dt-open", box); if (op) { op.onclick = function () { window.open(op.getAttribute("data-url"), "_blank", "noopener"); }; }
    dtFillCards(box);
    $(".dt-x", box).focus();
  }
  function cardsData() {
    if (DT.cards && Date.now() - DT.cardsAt < 60000) { return Promise.resolve(DT.cards); }
    return api("cards").then(function (d) { DT.cards = (d && d.cards) || []; DT.cardsAt = Date.now(); return DT.cards; });
  }
  function cardRow(c) {
    var v = String(c["Verification result"] || "").toUpperCase();
    return '<div class="dt-card" data-card="' + esc(c.ID) + '"><span class="dot ' + (v === "PASS" ? "green" : v === "FAIL" ? "red" : "grey") + '"></span><span class="mono">' + esc(c.ID) + "</span> " + esc(String(c.Task || "").slice(0, 110)) +
      '<span class="muted dt-cs">' + esc(c.Status || "") + "</span></div>";
  }
  function dtFillCards(box) {
    Array.prototype.forEach.call(box.querySelectorAll("[data-cardlist],[data-cardsby]"), function (slot) {
      cardsData().then(function (all) {
        var rows;
        if (slot.getAttribute("data-cardlist")) {
          var ids = slot.getAttribute("data-cardlist").split(",");
          rows = ids.map(function (id) { return all.filter(function (c) { return c.ID === id; })[0] || {ID: id, Task: "(not updated in the last 30 days; open for the full card)"}; });
        } else {
          var q = JSON.parse(slot.getAttribute("data-cardsby"));
          rows = all.filter(function (c) { return String(c[q.field] || "").toLowerCase() === String(q.value || "").toLowerCase(); })
            .sort(function (a, b) { return String(b.Updated || "").localeCompare(String(a.Updated || "")); }).slice(0, q.limit || 25);
        }
        slot.innerHTML = rows.length ? rows.map(cardRow).join("") : '<span class="muted">None in the last 30 days.</span>';
      }).catch(function () { slot.innerHTML = '<span class="muted">Cards not available.</span>'; });
    });
  }
  function openCard(id) {
    fetch("/api/card/" + encodeURIComponent(id), {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (j) {
      if (!j.ok) { dtOpen({kind: "Board card", id: id, title: id, note: j.error || "Not available"}); return; }
      var c = j.data, p = c.props || {}, v = String(p["Verification result"] || "").toUpperCase();
      var skip = {ID: 1, Task: 1, Result: 1, Handoff: 1, Blockers: 1, "Exact text": 1};
      var long = ["Result", "Handoff", "Blockers", "Exact text"].filter(function (k) { return p[k]; }).map(function (k) { return [k, p[k]]; });
      Object.keys(p).forEach(function (k) { if (!skip[k] && String(p[k]).length > 160) { long.push([k, p[k]]); skip[k] = 1; } });
      dtOpen({kind: "Board card", id: c.id, title: p.Task || c.id, state: v === "PASS" ? "green" : v === "FAIL" ? "red" : "",
        badges: [p.Status, p.Lane && "Lane " + p.Lane, p.Pod && "Pod " + p.Pod, p.Environment].filter(Boolean),
        facts: Object.keys(p).filter(function (k) { return !skip[k] && p[k]; }).sort().map(function (k) { return [k, p[k]]; }).concat([["Last edited", c.last_edited]]),
        text: long, link: c.url ? ["Open in Notion", c.url] : null,
        note: c.file ? "From your work board: " + c.file + "." : "From the board export on the NAS."});
    }).catch(function (e) { dtOpen({kind: "Board card", id: id, title: id, note: "Not available: " + (e.message || e)}); });
  }
  function openQueue(id) {
    api("queue").then(function (q) {
      var i = q.filter(function (x) { return x.id === id; })[0];
      if (!i) { dtOpen({kind: "Approval", id: id, title: id, note: "Not in QUEUE.md any more."}); return; }
      var d = i.dashboard;
      dtOpen({kind: "Approval", id: i.id, title: i.title, state: i.needs_owner && !d ? "amber" : "green",
        badges: [i.status, d && (d.decision.toUpperCase() + " " + String(d.at).slice(5, 16))].filter(Boolean),
        facts: [["Status", i.status], ["Your decision", d ? d.decision + ' at ' + d.at + ': "' + d.words + '"' : "not decided yet"], ["SHA-256", i.sha256]],
        text: [["Details", i.body]], cards: i.cards, note: "From board/approvals/QUEUE.md. Decide on the Home page Approvals panel."});
    }).catch(function (e) { dtOpen({kind: "Approval", id: id, title: id, note: "Not available: " + e.message}); });
  }
  function openJob(label) {
    api("jobs").then(function (jobs) {
      var j = jobs.filter(function (x) { return x.label === label; })[0];
      if (!j) { dtOpen({kind: "Scheduled job", id: label, title: label, note: "Not in the runner's job list."}); return; }
      var st = j.pid ? "green" : j.held ? "grey" : j.outcome === "ok" ? "green" : j.outcome === "below_bar" ? "amber" : "red";
      dtOpen({kind: "Scheduled job", id: j.label, title: j.label.replace("com.conuco.", ""), state: st,
        badges: [j.pid ? "running" : j.held ? "held (freeze)" : j.outcome, j.loaded ? "loaded" : "not loaded"].filter(Boolean),
        facts: Object.keys(j).filter(function (k) { return k !== "label" && j[k] != null && j[k] !== "" && typeof j[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), j[k]]; }),
        note: window.CONUCO_EDITION === "tester" ? "From the runner on this machine. Logs: ask your orchestrator to read them through the runner queue." : "From the runner on this machine. Logs: ask Claude to read them through the runner queue."});
    }).catch(function (e) { dtOpen({kind: "Scheduled job", id: label, title: label, note: "Not available: " + e.message}); });
  }
  function openRegister(id) {
    api("register").then(function (rows) {
      var r = (Array.isArray(rows) ? rows : (rows.rows || [])).filter(function (x) { return x.id === id; })[0];
      if (!r) { dtOpen({kind: "Register item", id: id, title: id, note: "Not in REGISTER.md any more."}); return; }
      dtOpen({kind: "Register item", id: r.id, title: r.item, state: /BLOCK|FAIL/i.test(r.status) ? "red" : /DONE/i.test(r.status) ? "green" : "amber",
        badges: [r.status, r.machine], facts: Object.keys(r).filter(function (k) { return k !== "id" && k !== "item" && r[k]; }).map(function (k) { return [k, r[k]]; }),
        note: "From board/REGISTER.md."});
    }).catch(function (e) { dtOpen({kind: "Register item", id: id, title: id, note: "Not available: " + e.message}); });
  }
  var CARD_RX = /\bTKT-\d{1,6}\b/g, SKIP_TAGS = {A: 1, BUTTON: 1, INPUT: 1, TEXTAREA: 1, SELECT: 1, OPTION: 1, SCRIPT: 1, STYLE: 1, CANVAS: 1, SVG: 1, TITLE: 1};
  function linkCards(root) {
    if (!root || !document.createTreeWalker) { return; }
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {acceptNode: function (n) {
      if (!CARD_RX.test(n.nodeValue)) { CARD_RX.lastIndex = 0; return NodeFilter.FILTER_REJECT; }
      CARD_RX.lastIndex = 0;
      for (var p = n.parentNode; p && p !== root.parentNode; p = p.parentNode) {
        if (p.nodeType === 1 && (SKIP_TAGS[p.tagName.toUpperCase()] || p.hasAttribute("data-card") || p.isContentEditable)) { return NodeFilter.FILTER_REJECT; }
      }
      return NodeFilter.FILTER_ACCEPT;
    }});
    var nodes = []; while (w.nextNode()) { nodes.push(w.currentNode); }
    nodes.forEach(function (n) {
      var frag = document.createDocumentFragment(), text = n.nodeValue, last = 0, m;
      CARD_RX.lastIndex = 0;
      while ((m = CARD_RX.exec(text))) {
        if (m.index > last) { frag.appendChild(document.createTextNode(text.slice(last, m.index))); }
        var sp = document.createElement("span"); sp.className = "cardref"; sp.setAttribute("data-card", m[0]); sp.setAttribute("tabindex", "0"); sp.textContent = m[0];
        frag.appendChild(sp); last = m.index + m[0].length;
      }
      if (last < text.length) { frag.appendChild(document.createTextNode(text.slice(last))); }
      n.parentNode.replaceChild(frag, n);
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-dt]:not([tabindex]),[data-queue]:not([tabindex]),[data-job]:not([tabindex]),[data-register]:not([tabindex])"), function (e) {
      e.setAttribute("tabindex", "0"); e.classList.add("dt-click");
    });
  }
  var linkTimer = 0;
  function watchLinks(root) {
    if (!root || !window.MutationObserver) { return; }
    new MutationObserver(function () { clearTimeout(linkTimer); linkTimer = setTimeout(function () { linkCards(root); if (DT.el) { linkCards(DT.el); } }, 120); })
      .observe(root, {childList: true, subtree: true, characterData: true});
  }
  function dtTarget(ev) {
    var t = ev.target;
    if (!t || !t.closest) { return null; }
    var hit = t.closest("[data-card],[data-dt],[data-queue],[data-job],[data-register]");
    if (!hit) { return null; }
    var ctl = t.closest("button,a,input,textarea,select,summary,label");   // a real control inside an item keeps its own job
    if (ctl && ctl !== hit && hit.contains(ctl) && !ctl.hasAttribute("data-card")) { return null; }
    return hit;
  }
  function dtActivate(hit) {
    if (hit.hasAttribute("data-card")) { openCard(hit.getAttribute("data-card")); }
    else if (hit.hasAttribute("data-queue")) { openQueue(hit.getAttribute("data-queue")); }
    else if (hit.hasAttribute("data-job")) { openJob(hit.getAttribute("data-job")); }
    else if (hit.hasAttribute("data-register")) { openRegister(hit.getAttribute("data-register")); }
    else { try { dtOpen(JSON.parse(hit.getAttribute("data-dt"))); } catch (e) { /* bad spec: ignore */ } }
  }
  document.addEventListener("click", function (ev) {
    var hit = dtTarget(ev);
    if (!hit) { return; }
    ev.stopPropagation();   // the item opens its details; a card link inside another item opens the card, not the item
    ev.preventDefault();
    dtActivate(hit);
  }, true);
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && DT.el && !DT.el.classList.contains("hidden")) { dtClose(); return; }
    if ((ev.key === "Enter" || ev.key === " ") && ev.target && ev.target.matches && ev.target.matches("[data-card],[data-dt],[data-queue],[data-job],[data-register]")) {
      ev.preventDefault(); dtActivate(ev.target);
    }
  });






  function runsCore() {



    var SERIES = ["#338CED", "#E76624", "#00A888", "#D28E05", "#E24D8B", "#0AAC23", "#9887EF", "#EB6263"];
    var SLOT = {claude: 1, chatgpt: 2, beta: 3, gemini: 4, grok: 5, alpha: 6, perplexity: 7, muse: 8};
    var CHART = {cloud: ["--ds-series-1", "#338CED"], local: ["--ds-series-6", "#0AAC23"], none: ["--ds-series-other", "#5E6782"],
      grid: ["--ds-grid", "rgba(255,255,255,.07)"], ink: ["--ds-text-1", "#E8EAF2"], ink2: ["--ds-text-2", "#A4ACC2"]};
    var LOCAL = {Alpha: 1, Beta: 1, Gamma: 1, script: 1};
    var ORDER = ["Claude", "ChatGPT", "Gemini", "Grok", "Perplexity", "Muse", "Cursor", "Alpha", "Beta", "Gamma", "script", "unknown"];
    function series(n) { return n >= 1 && n <= 8 ? "var(--ds-series-" + n + ", " + SERIES[n - 1] + ")" : "var(--ds-series-other, #5E6782)"; }

    function color(m, i) { var k = String(m || "").toLowerCase(); return m ? series(SLOT[k] || 0) : series((i || 0) + 1); }
    function chart(k) { var c = CHART[k] || CHART.none; return "var(" + c[0] + ", " + c[1] + ")"; }
    function isLocal(m) { var k = String(m || "").toLowerCase(); return k === "alpha" || k === "beta" || k === "gamma" || k === "script"; }   // any case
    function where(m) { return m === "unknown" ? "not named" : isLocal(m) ? "local" : "cloud"; }
    function group(m) { return m === "unknown" ? 2 : isLocal(m) ? 1 : 0; }
    function num(v) { v = +v; return isFinite(v) ? v : 0; }


    function weekGrid(weekly, n) {
      var wk = (Array.isArray(weekly) ? weekly : []).filter(function (w) { return w && typeof w === "object"; }).slice(-(n || 6)), seen = {}, sums = {};
      wk.forEach(function (w) { Object.keys(w.by_service || {}).forEach(function (m) { var v = num(w.by_service[m]); if (v > 0) { seen[m] = 1; sums[m] = (sums[m] || 0) + v; } }); });
      var models = Object.keys(seen).sort(function (a, b) {
        return group(a) - group(b) || sums[b] - sums[a] || (ORDER.indexOf(a) < 0 ? 99 : ORDER.indexOf(a)) - (ORDER.indexOf(b) < 0 ? 99 : ORDER.indexOf(b)) || (a < b ? -1 : 1);
      });
      var cell = function (m, i) { return num((wk[i].by_service || {})[m]); };
      var totals = wk.map(function (w, i) { return models.reduce(function (s, m) { return s + cell(m, i); }, 0); });
      var local = wk.map(function (w, i) { return models.reduce(function (s, m) { return s + (isLocal(m) ? cell(m, i) : 0); }, 0); });
      var named = wk.map(function (w, i) { return totals[i] - cell("unknown", i); });
      return {weeks: wk.map(function (w) { return w.week || String(w.week_of || "").slice(5); }), weekOf: wk.map(function (w) { return w.week_of || ""; }),
        models: models, cell: cell, totals: totals, local: local, named: named, sums: sums,
        localShare: wk.map(function (w, i) { return named[i] ? local[i] / named[i] : null; })};
    }

    function headline(weekly, nowMs) {
      var g = weekGrid(weekly, 2), L = g.weeks.length, cur = L - 1, prev = L - 2;
      var top = null;
      if (L) { g.models.forEach(function (m) { if (m !== "unknown" && (!top || g.cell(m, cur) > g.cell(top, cur))) { top = m; } }); }
      if (top && !g.cell(top, cur)) { top = null; }

      var d = new Date(nowMs || Date.now()), dow = (d.getUTCDay() + 6) % 7 + 1;
      var start = L && g.weekOf[cur] ? Date.parse(g.weekOf[cur] + "T00:00:00Z") : NaN;
      var thisWeek = isFinite(start) && (d - start) >= 0 && (d - start) < 7 * 864e5;
      return {week: L ? g.weeks[cur] : null, units: L ? g.totals[cur] : null, last: L > 1 ? g.totals[prev] : null,
        change: L > 1 && g.totals[prev] ? Math.round(100 * (g.totals[cur] - g.totals[prev]) / g.totals[prev]) : null,
        localShare: L ? g.localShare[cur] : null, top: top, topUnits: top ? g.cell(top, cur) : null,
        topShare: top && g.totals[cur] ? g.cell(top, cur) / g.totals[cur] : null, day: thisWeek ? dow : null, partial: thisWeek && dow < 7,
        pace: thisWeek && dow < 7 && L ? Math.round(g.totals[cur] * 7 / dow) : (L ? g.totals[cur] : null),
        paceChange: L > 1 && g.totals[prev] ? Math.round(100 * ((thisWeek && dow < 7 ? g.totals[cur] * 7 / dow : g.totals[cur]) - g.totals[prev]) / g.totals[prev]) : null};
    }

    function incidentType(title) {
      return String(title || "").replace(/\(?\bTKT-\d+\)?/g, "").replace(/\b\d{4}-\d{2}-\d{2}\b/g, "").replace(/\(\s*[,;]?\s*\)/g, "").replace(/[\s:,-]+$/, "").replace(/\s{2,}/g, " ").trim() || "Other";
    }
    function weekStart(nowMs) { var d = new Date(nowMs); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return d.getTime(); }
    function groupIncidents(items, nowMs) {
      var now = nowMs || Date.now(), wk = weekStart(now), by = {}, out = [];
      (Array.isArray(items) ? items : []).forEach(function (i) {
        var t = incidentType(i.title), at = Date.parse(i.at), g = by[t];
        if (!g) { g = by[t] = {type: t, total: 0, week: 0, last7: 0, open: 0, latest: null, latestMs: -Infinity, items: [], cards: {}}; out.push(g); }
        g.total++; g.items.push(i);
        if (!i.resolved_at) { g.open++; }
        if (i.card) { g.cards[i.card] = 1; }
        if (isFinite(at)) {
          if (at >= wk && at <= now) { g.week++; }
          if (at >= now - 7 * 864e5 && at <= now) { g.last7++; }
          if (at > g.latestMs) { g.latestMs = at; g.latest = i.at; }
        }
      });
      out.forEach(function (g) { g.cards = Object.keys(g.cards).sort(); g.items.sort(function (a, b) { return (Date.parse(b.at) || 0) - (Date.parse(a.at) || 0); }); });
      return out.sort(function (a, b) { return b.week - a.week || b.latestMs - a.latestMs || (a.type < b.type ? -1 : 1); });
    }

    function age(ts, nowMs, staleS) {
      var t = Date.parse(ts), now = nowMs || Date.now();
      if (!ts || !isFinite(t)) { return {s: null, text: "no time", stale: true}; }
      var s = Math.max(0, Math.round((now - t) / 1000));
      var text = s < 90 ? "just now" : s < 5400 ? Math.round(s / 60) + " min ago" : s < 172800 ? Math.round(s / 3600) + " h ago" : Math.round(s / 86400) + " days ago";
      return {s: s, text: text, stale: s > (staleS || 1800)};
    }

    function when(ts, nowMs) {
      var d = new Date(ts); if (!ts || isNaN(d)) { return ""; }
      var hm = d.toLocaleTimeString("en-US", {hour: "numeric", minute: "2-digit"});
      return d.getTime() >= weekStart(nowMs || Date.now()) ? d.toLocaleDateString("en-US", {weekday: "short"}) + " " + hm
        : d.toLocaleDateString("en-US", {month: "short", day: "numeric"}) + ", " + hm;
    }
    return {LOCAL: LOCAL, color: color, chart: chart, where: where, weekGrid: weekGrid, headline: headline,
      incidentType: incidentType, groupIncidents: groupIncidents, age: age, when: when, weekStart: weekStart};
  }
  window.ConucoWidgets = {reg: {}, register: function (id, w) { this.reg[id] = w; }, core: runsCore()};
  var loaded = {};
  function loadScript(src) { return new Promise(function (res, rej) { if (loaded[src]) { return res(); } var s = document.createElement("script"); s.src = src; s.onload = function () { loaded[src] = 1; res(); }; s.onerror = rej; document.head.appendChild(s); }); }
  var VIEW = "internal";

  var SUBMIT = {"suggest": "/api/suggest", "intake-save": "/api/intake/save", "intake-check": "/api/intake/check", "intake-keyref": "/api/intake/keyref",

    "intake-discover": "/api/intake/discover", "site-promote": "/api/admin/promote", "bridge-save": "/api/bridge/save",
    "bridge-task": "/api/bridge/task", "bridge-upscale": "/api/bridge/upscale", "bridge-upscale-sent": "/api/bridge/upscale-sent", "shadow-reveal": "/api/shadow/reveal",
    "shadow-promote": "/api/shadow/promote", "onboarding-save": "/api/onboarding/save",

    "guardrails-save": "/api/guardrails/save", "updates-save": "/api/updates/save", "instance-build": "/api/instance/build",
    "instance-save": "/api/instance/save", "branding-save": "/api/branding/save", "killswitch-set": "/api/killswitch/set",

    "ad-approve": "/api/ad/approve", "ad-run": "/api/ad/run", "ad-lesson": "/api/ad/lesson", "ad-model": "/api/ad/model",
    "ad-model-test": "/api/ad/model-test", "ad-agent": "/api/ad/agent", "ad-connector": "/api/ad/connector",
    "ad-connector-test": "/api/ad/connector-test", "ad-schedule": "/api/ad/schedule", "ad-kill": "/api/ad/kill", "ad-backup": "/api/ad/backup", "ad-onboarding": "/api/ad/onboarding", "ad-work": "/api/ad/work", "ad-doc": "/api/ad/doc", "ad-picks": "/api/ad/picks", "ad-addon": "/api/ad/addon", "ad-upscale": "/api/ad/upscale", "ad-chat": "/api/ad/chat"};
  function ctx(name, opts) {
    var o = opts && typeof opts === "object" ? opts : {};
    return {state: dot, esc: esc, page: name, view: VIEW, opts: o, compact: !!o.compact,
      fmt: function (ts) { var d = new Date(ts); return isNaN(d) ? String(ts || "") : d.toLocaleString([], {month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"}); },
      open: function (url) { if (/^https:\/\//.test(String(url))) { window.open(String(url), "_blank", "noopener"); } },
      console: consoleCall, consoleStream: consoleStream, detail: function (spec) { dtOpen(spec); },
      submit: function (kind, body) { var to = Object.prototype.hasOwnProperty.call(SUBMIT, kind) ? SUBMIT[kind] : ""; if (!to) { return Promise.reject(new Error("unknown submit")); } return post(to, body); }};
  }
  function widgetPage(name) {
    var m = $("#page"), g = gen;
    Promise.all([fetch("/api/widgets").then(function (r) { return r.json(); }), fetch("/api/layout/current").then(function (r) { return r.json(); })]).then(function (res) {
      if (g !== gen) { return; }   // 1.38.2: the viewer already moved to another page
      var cat = (res[0].data || []), lay = res[1].ok ? res[1].data : {view: "external", pages: {}};   // 1.35.0: a missing layout never shows internal widgets
      VIEW = lay.view === "external" ? "external" : "internal";
      var byId = {}; cat.forEach(function (w) { byId[w.id] = w; });
      var slots = (lay.pages && lay.pages[name]) || cat.filter(function (w) { return w.page === name; }).map(function (w) { return {widget: w.id, w: w.size && w.size.w || 6}; });
      slots = slots.filter(function (s) { var w = byId[s.widget]; return w && !(lay.view === "external" && w.tag === "internal"); });
      if (!slots.length) { m.innerHTML = '<div class="empty"><h2>' + esc(name[0].toUpperCase() + name.slice(1)) + '</h2>Sub-dashboards for this page are built overnight on the MacBook as drop-in widgets (board/deploy/CONTRACT.md section 5).</div>'; return; }

      slots = orderSlots(name, slots);
      m.innerHTML = slots.map(function (s, k) { var w = byId[s.widget], open = s.open && /^[a-z0-9-]+$/.test(s.open) && canGo(s.open) ? '<a class="open" href="#' + s.open + '">Open</a>' : "";
        return card("w" + k, Math.max(3, Math.min(12, s.w || 6)), s.title || w.title, (w.tag === "internal" && !s.open && !(SITE && SITE.home_widgets) ? '<span class="badge">internal</span>' : "") + open)
          .replace('<section class="card', '<section data-k="' + esc(slotKey(s)) + '" class="card').replace("<h3>", '<h3><button type="button" class="grip" draggable="true" title="Drag to move; arrow keys move it too" aria-label="Move this widget">&#8942;&#8942;</button>'); }).join("") +
        '<div class="s12 order-reset' + (savedOrder(name) ? "" : " hidden") + '"><button type="button" class="sm-more">Reset the order of this page</button></div>';
      slots.forEach(function (s, k) { mountWidget(byId[s.widget], "w" + k, name, s.opts); });
      dragOrder(m, name);
      if (EXTRA[name]) { EXTRA[name](m); }
    });
  }



  function slotKey(s) { return [s.widget, s.title || "", (s.opts && s.opts.lane) || ""].join("|"); }
  function savedOrder(name) { try { var v = JSON.parse(localStorage.getItem("conuco.order." + name) || "null"); return Array.isArray(v) ? v : null; } catch (e) { return null; } }
  function orderSlots(name, slots) {
    var o = savedOrder(name); if (!o) { return slots; }
    var at = function (s) { var i = o.indexOf(slotKey(s)); return i < 0 ? o.length : i; };
    return slots.map(function (s, i) { return [s, i]; }).sort(function (a, b) { return (at(a[0]) - at(b[0])) || (a[1] - b[1]); }).map(function (x) { return x[0]; });
  }
  function dragOrder(m, name) {
    var src = null;
    function save() {
      var keys = Array.prototype.map.call(m.querySelectorAll("section[data-k]"), function (c) { return c.getAttribute("data-k"); });
      try { localStorage.setItem("conuco.order." + name, JSON.stringify(keys)); } catch (e) { /* private window: the order lasts until reload */ }
      var r = m.querySelector(".order-reset"); if (r) { r.classList.remove("hidden"); }
    }
    Array.prototype.forEach.call(m.querySelectorAll("section[data-k]"), function (c) {
      var g = c.querySelector(".grip"); if (!g) { return; }
      g.addEventListener("dragstart", function (ev) { src = c; c.classList.add("dragging"); try { ev.dataTransfer.effectAllowed = "move"; ev.dataTransfer.setData("text/plain", c.getAttribute("data-k")); ev.dataTransfer.setDragImage(c, 20, 20); } catch (e) { /* old browser */ } });
      g.addEventListener("dragend", function () { c.classList.remove("dragging"); Array.prototype.forEach.call(m.querySelectorAll(".drop-before,.drop-after"), function (x) { x.classList.remove("drop-before", "drop-after"); }); src = null; });
      c.addEventListener("dragover", function (ev) {
        if (!src || src === c) { return; } ev.preventDefault();
        var r = c.getBoundingClientRect(), after = (ev.clientY - r.top) > r.height / 2 || ((ev.clientY - r.top) > r.height / 4 && (ev.clientX - r.left) > r.width / 2);
        c.classList.toggle("drop-after", after); c.classList.toggle("drop-before", !after);
      });
      c.addEventListener("dragleave", function () { c.classList.remove("drop-before", "drop-after"); });
      c.addEventListener("drop", function (ev) {
        if (!src || src === c) { return; } ev.preventDefault();
        var after = c.classList.contains("drop-after"); c.classList.remove("drop-before", "drop-after");
        m.insertBefore(src, after ? c.nextSibling : c); save();
      });
      g.addEventListener("keydown", function (ev) {
        var back = ev.key === "ArrowUp" || ev.key === "ArrowLeft", fwd = ev.key === "ArrowDown" || ev.key === "ArrowRight";
        if (!back && !fwd) { return; } ev.preventDefault();
        var sib = back ? c.previousElementSibling : c.nextElementSibling;
        if (!sib || !sib.hasAttribute("data-k")) { return; }
        m.insertBefore(c, back ? sib : sib.nextSibling); save(); g.focus();
      });
    });
    var rb = m.querySelector(".order-reset button");
    if (rb) { rb.onclick = function () { try { localStorage.removeItem("conuco.order." + name); } catch (e) { /* nothing saved */ } go(name); }; }
  }


  function stampRead(slot, ok) {
    var h3 = $("#" + slot + " h3"); if (!h3) { return; }
    var st = h3.querySelector(".readat");
    if (!st) { st = document.createElement("span"); st.className = "readat"; h3.appendChild(st); }
    if (ok) {
      var d = new Date(); st.setAttribute("data-at", String(d.getTime())); st.classList.remove("old");
      st.textContent = "read " + d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
      st.title = "When this page last read this widget's data from the dashboard";
    } else { st.classList.add("old"); st.textContent = st.getAttribute("data-at") ? "not refreshed since " + new Date(+st.getAttribute("data-at")).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : "not read yet"; }
  }

  function mountWidget(w, slot, pageName, opts) {



    var g = gen;
    if (!document.querySelector('link[data-w="' + w.id + '"]')) { var lk = document.createElement("link"); lk.rel = "stylesheet"; lk.href = "/widgets/" + w.id + "/widget.css"; lk.setAttribute("data-w", w.id); document.head.appendChild(lk); }
    loadScript("/widgets/" + w.id + "/" + (w.entry || "widget.js")).then(function () {
      if (g !== gen) { return; }
      every(Math.max(10, w.refresh_s || 60), function () {
        Promise.all(w.data.map(function (n) { return api(n).then(function (d) { return [n, d]; }, function () { return [n, null]; }); })).then(function (pairs) {
          if (g !== gen) { return; }
          var data = {}; pairs.forEach(function (p) { data[p[0]] = p[1]; });
          var el = $("#" + slot + " .body"); if (!el) { return; } el.classList.remove("muted"); el.className = "body w-" + w.id;
          var miss = w.data.filter(function (n) { return data[n] == null; }).concat(w.missing || []);
          if (w.needs && miss.length && miss.length === w.data.length + (w.missing || []).length) {   // 1.40.0: a picked widget whose source is missing
            var same = Array.prototype.some.call(document.querySelectorAll("#page .needs[data-needs]"), function (n) { return n.getAttribute("data-needs") === w.needs && !el.contains(n); });
            var card = $("#" + slot); if (same && card) { card.style.display = "none"; card.setAttribute("data-needs-hidden", "1"); return; }   // one box per missing source on a page
            el.innerHTML = '<div class="needs" data-needs="' + esc(w.needs) + '"><b>Needs ' + esc(w.needs) + '.</b><div class="muted">It starts working once that is in place. To hide it, turn it off under Settings, Widgets.</div></div>'; return;
          }
          stampRead(slot, miss.length < w.data.length || !w.data.length);   // 1.65.0: every widget says when its data was last read
          var shown = $("#" + slot); if (shown && shown.getAttribute("data-needs-hidden")) { shown.removeAttribute("data-needs-hidden"); shown.style.display = ""; }   // its source arrived (only a card the needs box hid; the setup guide hides others)
          try { ConucoWidgets.reg[w.id].render(el, data, ctx(pageName, opts)); } catch (e) { el.innerHTML = w.needs ? '<div class="needs"><b>This widget needs ' + esc(w.needs) + '.</b></div>' : '<span class="muted">widget error</span>'; }
          dropDeadLinks(el);   // 1.65.0: after the widget has drawn, no link to a page this site does not have
        }).catch(function (e) { fail(slot, e); });
      });
    }).catch(function () { fail(slot, "widget missing"); });
  }


  function envStatus() {
    Promise.all([api("brief"), api("decisions"), api("release").catch(function () { return {}; })]).then(function (r) {
      var b = r[0] || {}, d = r[1] || [], rel = r[2] || {};
      var jobs = d.filter(function (x) { return x.ref && x.ref.type === "job"; });
      var n = { red: 0, amber: 0, green: 0, grey: 0 }; jobs.forEach(function (j) { n[j.state] = (n[j.state] || 0) + 1; });
      var needs = (b.needs_owner_count || 0) + Math.max(b.owner_tasks_count || 0, (b.owner_tasks || []).length) + (b.owner_cards_count || 0);
      var sync = b.board_sync || {}, tr = b.training || {};


      var trAge = tr.run && /^\d{4}-\d{2}-\d{2}/.test(String(tr.run)) ? (Date.now() - new Date(String(tr.run).slice(0, 10) + "T12:00:00").getTime()) / 3600000 : 0;
      var trOld = trAge > 36;
      var trState = !tr.result || trOld ? "grey" : /pass/i.test(tr.result) && !/partial|fail/i.test(tr.result) ? "green" : "amber";


      var nFail = (b.failed_jobs || []).length, nBelow = (b.below_bar_jobs || []).length;

      var filed = b.failed_from === "status files", apart = (b.failed_unreported || []).length;
      n.red = filed ? nFail : Math.max(n.red, nFail); n.amber = Math.max(n.amber, nBelow);
      var worst = n.red || apart ? "red" : (n.amber || (sync.partial) || trState === "amber") ? "amber" : "green";
      var label = { red: "Needs attention", amber: "Running with warnings", green: "All systems normal" }[worst];
      var cls = { red: "crit", amber: "warn", green: "ok", grey: "" };
      function num(v) { return /^\d{4,}$/.test(v) ? Number(v).toLocaleString("en-US") : v; }
      function tile(state, title, big, sub, href) { big = num(big); return '<a class="ds-kpi ' + (state === "red" ? "crit" : state === "amber" ? "warn" : "") + '" href="' + (href || "#health-summary") + '"><span class="k-l">' + esc(title) + '</span><span class="k-v' + (String(big).length > 7 ? " sm" : "") + '">' + esc(big) + '</span><span class="k-n">' + esc(sub) + "</span></a>"; }
      var h = '<div class="envhead"><span class="ds-chip ' + cls[worst] + '">' + dot(worst) + esc(label) + '</span><span class="muted">' + esc(b.jobs_total || jobs.length) + " jobs watched</span></div>" +
        '<div class="ds-kpis envkpis">' +
        tile(needs ? "amber" : "green", "Waiting on you", String(needs), needs ? "approvals and tasks" : "nothing waiting", "#approvals") +

        (filed ? tile(nFail || apart ? "red" : "green", "Failed jobs", String(nFail), apart ? "and " + apart + " with no status file" : "from the jobs' own status files", "#jobs") : jobs.length ? tile(n.red ? "red" : "green", "Failed jobs", String(n.red), n.red ? "open Jobs for detail" : "none", "#jobs") : tile("grey", "Failed jobs", "n/a", "jobs are not visible from this site", "#jobs")) +
        (jobs.length ? tile(n.amber ? "amber" : "green", "Below the bar", String(n.amber), n.amber ? "ran, not clean" : "none", "#jobs") : tile("grey", "Below the bar", "n/a", "jobs are not visible from this site", "#jobs")) +
        tile("green", "Running or scheduled", String(n.green), (n.grey ? n.grey + " more held" : "none held"), "#jobs") +
        tile(sync.partial ? "amber" : "green", "Board sync", String(sync.cards || 0), "cards · " + localTime(sync.at), "#backlog") +
        tile(trState, "Training", trOld ? "No recent run" : String(tr.result || "None"), trOld ? "last " + String(tr.run).slice(0, 10) + ": " + String(tr.result || "") : String(tr.run || "no run yet"), "#health-summary") +
        tile("green", "Release", String(rel.dashboard || "-"), String(rel.name || ""), "#health-summary") + "</div>";
      var bad = jobs.filter(function (j) { return j.state === "red" || j.state === "amber"; });

      fill("envstat", h);
    }).catch(function (e) { fail("envstat", e); });
  }
  function homeCatalog() {
    fetch("/api/widgets").then(function (r) { return r.json(); }).then(function (res) {
      var w = (res.data || []).filter(function (x) { return x.id === "brain-catalog"; })[0];
      if (w) { mountWidget(w, "catalog", "home"); } else { fail("catalog", "brain-catalog widget missing"); }
    }).catch(function (e) { fail("catalog", e); });
  }



  var MENU = {menu: [{id: "home", label: "Home", tabs: [{id: "home", label: "Home"}]}], old_pages: {}, roles: {}};
  var VIEWAS = "owner";


  try { localStorage.removeItem("conuco.viewas"); VIEWAS = sessionStorage.getItem("conuco.viewas") || "owner"; } catch (e) { VIEWAS = "owner"; }



  function canGo(p) {
    if (visibleTabs().indexOf(p) >= 0) { return true; }
    if ((MENU.menu || []).some(function (g) { return g.id === p; })) { return true; }
    return !!(MENU.old_pages && Object.prototype.hasOwnProperty.call(MENU.old_pages, p) && visibleTabs().indexOf(MENU.old_pages[p]) >= 0);
  }
  function dropDeadLinks(root) {
    Array.prototype.forEach.call(root.querySelectorAll('a[href^="#"]'), function (lk) { var t = lk.getAttribute("href").slice(1); if (/^[a-z0-9-]+$/.test(t) && !canGo(t)) { lk.removeAttribute("href"); } });
  }

  document.addEventListener("click", function (ev) {
    var lk = ev.target && ev.target.closest ? ev.target.closest('#page a[href^="#"]') : null; if (!lk) { return; }
    var t = lk.getAttribute("href").slice(1); if (/^[a-z0-9-]+$/.test(t) && !canGo(t)) { ev.preventDefault(); lk.removeAttribute("href"); }
  }, true);
  function visibleTabs() {
    var r = MENU.roles && MENU.roles[VIEWAS], ok = r ? r.tabs : null, out = [];
    (MENU.menu || []).forEach(function (g) { g.tabs.forEach(function (t) { if (!ok || ok.indexOf(t.id) >= 0) { out.push(t.id); } }); });
    return out.length ? out : ["home"];
  }
  function groupOf(tab) {
    var hit = null;
    (MENU.menu || []).forEach(function (g) { g.tabs.forEach(function (t) { if (t.id === tab) { hit = g; } }); });
    return hit;
  }
  function resolveTab(p) {
    p = String(p || "home").replace(/[^a-z0-9_-]/gi, "");
    if (MENU.old_pages && Object.prototype.hasOwnProperty.call(MENU.old_pages, p) && !groupOf(p)) { p = MENU.old_pages[p]; }
    var vis = visibleTabs();
    if (vis.indexOf(p) < 0) { var g = (MENU.menu || []).filter(function (x) { return x.id === p; })[0]; p = g ? (g.tabs.map(function (t) { return t.id; }).filter(function (t) { return vis.indexOf(t) >= 0; })[0] || vis[0]) : vis[0]; }
    return p;
  }
  function paintMenu() {
    var vis = visibleTabs(), g = groupOf(page);
    Array.prototype.forEach.call(document.querySelectorAll("nav button"), function (b) {
      var gid = b.getAttribute("data-group"), grp = (MENU.menu || []).filter(function (x) { return x.id === gid; })[0];
      var has = grp && grp.tabs.some(function (t) { return vis.indexOf(t.id) >= 0; });
      b.classList.toggle("hidden", !has); b.classList.toggle("on", !!g && g.id === gid);
    });
    var sub = $("#subnav"); if (!sub) { return; }
    var tabs = g ? g.tabs.filter(function (t) { return vis.indexOf(t.id) >= 0; }) : [];
    sub.innerHTML = tabs.length > 1 ? tabs.map(function (t) { return '<button role="tab" data-tab="' + esc(t.id) + '" class="' + (t.id === page ? "on" : "") + '" aria-selected="' + (t.id === page) + '">' + esc(t.label) + "</button>"; }).join("") +
      (g && g.note ? '<span class="subnote">' + esc(g.note) + "</span>" : "") : "";
    sub.classList.toggle("hidden", tabs.length <= 1);
    Array.prototype.forEach.call(sub.querySelectorAll("button"), function (b) { b.onclick = function () { go(b.getAttribute("data-tab")); }; });
    var on = $("button.on", sub); if (on && sub.scrollWidth > sub.clientWidth) { sub.scrollLeft = on.offsetLeft - 16; }   // 1.71.8: on a phone the row scrolls sideways; the open tab stays in view
  }
  var EXTRA = {farm: function (m) { m.insertAdjacentHTML("beforeend", card("lanes", 12, "Lane scores", '<span class="badge">provisional</span>')); lanesCard(); },

    infra: function (m) { m.insertAdjacentHTML("beforeend", card("shares", 12, "NAS shares")); every(30, shareTile); }};
  var watched = false, baseTitle = "";


  function noPage(p) {
    var bar = $("#nopage"), want = String(p || "home").replace(/[^a-z0-9_-]/gi, "").slice(0, 40), miss = want && !canGo(want);
    if (!bar) { return; }
    bar.classList.toggle("hidden", !miss);
    bar.textContent = miss ? 'This site and view have no "' + want + '" page, so you are on ' + (page === "home" ? "Home" : "the first page you can open") + "." + (SITE && SITE.role === "prod" ? " Settings, roles, updates and sites are on the Admin site." : "") : "";
  }

  function nameTab() {
    var g = groupOf(page), t = g ? g.tabs.filter(function (x) { return x.id === page; })[0] : null;
    var name = t ? (t.label === g.label ? t.label : g.label + ": " + t.label) : "Home", h = $("#ptitle");
    baseTitle = baseTitle || document.title; document.title = name + " | " + baseTitle;
    if (h) { h.textContent = name; }
  }
  function go(p) {
    if (!watched && $("#page")) { watched = true; watchLinks($("#page")); }
    timers.forEach(clearInterval); timers = []; gen += 1;
    page = resolveTab(p); noPage(p);
    if ((location.hash || "").slice(1) !== page) {   // the address itself named this page (#health, #settings): correct it in place, so Back does not stop on it
      if (location.hash === "#" + p && history.replaceState) { history.replaceState(null, "", "#" + page); } else { location.hash = page; }
    }
    paintMenu(); nameTab();
    timers.push(setInterval(freezeBanner, 60000)); timers.push(setInterval(hardware, 30000)); hardware();

    if (page === "home" && !(SITE && SITE.home_widgets)) { home(); } else if (page === "approvals") { approvals(); } else { widgetPage(page); }
  }
  Array.prototype.forEach.call(document.querySelectorAll("nav button"), function (b) {
    b.onclick = function () { var grp = (MENU.menu || []).filter(function (x) { return x.id === b.getAttribute("data-group"); })[0]; go(grp ? grp.id : "home"); };
  });

  window.addEventListener("hashchange", function () {
    var h = (location.hash || "#home").slice(1) || "home";
    if (resolveTab(h) !== page || !canGo(h)) { go(h); }
  });
  function menuSetup() {
    return api("menu").then(function (mm) {
      MENU = mm;

      Array.prototype.forEach.call(document.querySelectorAll("nav button"), function (b) {
        var grp = (mm.menu || []).filter(function (x) { return x.id === b.getAttribute("data-group"); })[0];
        if (grp && grp.label) { b.textContent = grp.label; }
      });
      var sel = $("#viewas");
      if (sel) {
        sel.innerHTML = Object.keys(mm.roles || {}).map(function (k) { var r = mm.roles[k]; return '<option value="' + esc(k) + '"' + (k === VIEWAS ? " selected" : "") + ">" + esc(r.label) + (r.product !== "core" ? " (" + esc(r.product) + ")" : "") + "</option>"; }).join("");
        if (!mm.roles || !mm.roles[VIEWAS]) { VIEWAS = mm.roles && !mm.roles.owner && Object.keys(mm.roles)[0] || "owner"; sel.value = VIEWAS; }
        var vlab = sel.closest ? sel.closest("label") : null;   // 1.40.0: one role (the adopter's admin) needs no preview picker
        if (vlab) { vlab.classList.toggle("hidden", Object.keys(mm.roles || {}).length < 2); }


        var showPreview = function () {
          var bar = document.getElementById("previewbar");
          if (VIEWAS !== "owner" && mm.roles && mm.roles.owner && !mm.roles[VIEWAS]) { VIEWAS = "owner"; sel.value = "owner"; }
          var on = VIEWAS !== "owner" && mm.roles && mm.roles.owner && mm.roles[VIEWAS];
          if (!on) { if (bar) { bar.remove(); } return; }
          if (!bar) {
            bar = document.createElement("div"); bar.id = "previewbar"; bar.setAttribute("role", "status");
            bar.style.cssText = "background:#7a4b00;color:#fff;padding:6px 14px;font-size:13px;display:flex;gap:12px;align-items:center;flex-wrap:wrap";
            var hdr = document.querySelector("header"); (hdr && hdr.parentNode ? hdr.parentNode : document.body).insertBefore(bar, hdr ? hdr.nextSibling : document.body.firstChild);
          }
          bar.textContent = "";
          var t = document.createElement("span"); t.textContent = "Previewing as " + mm.roles[VIEWAS].label + ": this shows only what that role sees, not the full dashboard.";
          var back = document.createElement("button"); back.type = "button"; back.textContent = "Back to Owner"; back.style.cssText = "padding:2px 10px;cursor:pointer";
          back.addEventListener("click", function () { sel.value = "owner"; sel.onchange(); });
          bar.appendChild(t); bar.appendChild(back);
        };
        sel.onchange = function () { VIEWAS = sel.value; try { sessionStorage.setItem("conuco.viewas", VIEWAS); } catch (e) { /* preview only */ } Object.keys(heavy).forEach(function (k) { if (!HEAVY_FEEDS[k]) { delete heavy[k]; } }); showPreview(); guideButton(); go(page); };
        showPreview();
      }
    }).catch(function () { /* older server: Home only */ });
  }
  if ($("#guidebtn")) { $("#guidebtn").onclick = function () { guideSet("0"); if (page === "home" && guideAt && document.getElementById(guideAt)) { guideShow(guideAt); return; } guideGo = true; if (page === "home") { go("home"); } else { location.hash = "#home"; } }; }
  $("#treebtn").onclick = function () { showLoader(false); };
  setInterval(function () { $("#clock").textContent = new Date().toLocaleString([], {weekday: "short", hour: "2-digit", minute: "2-digit"}); }, 1000);


  var SITE = null;
  function siteSetup() {
    return api("site").then(function (s) {
      SITE = s;
      if (s.home_widgets) { window.CONUCO_EDITION = "tester"; }   // 1.40.0: widgets word their notes for the adopter
      var b = s.brand || {};
      if (b.name) { $("#bmname").textContent = b.name; }
      if (b.sub) { $("#bmsub").textContent = b.sub; }
      if (b.name && b.name !== "CONUCO") {   // 1.35.0: a customer brand names the load screen too
        Array.prototype.forEach.call(document.querySelectorAll(".loader-text .brand"), function (el) { el.textContent = b.name; });
        Array.prototype.forEach.call(document.querySelectorAll(".loader-text .tag"), function (el) { el.textContent = b.sub || ""; });
      }
      document.title = (b.title || "Conuco v1") + (s.role === "prod" ? "" : " | " + s.label);
      if (s.home_widgets && $("#treebtn")) { $("#treebtn").classList.add("hidden"); }   // 1.40.0: the adopter edition has no Conuco tree

      var hide = Array.isArray(s.hide) ? s.hide : [];
      if (hide.indexOf("tree") >= 0 && $("#treebtn")) { $("#treebtn").classList.add("hidden"); }
      if ($("#sitesw")) { $("#sitesw").classList.toggle("hidden", hide.indexOf("sites") >= 0); }
      var vaLab = document.querySelector("label.viewas");
      if (vaLab && hide.indexOf("roles") >= 0) { vaLab.style.display = "none"; }
      if (/^#[0-9A-Fa-f]{6}$/.test(s.color || "")) { document.documentElement.style.setProperty("--site", s.color); }
      document.body.classList.add("site-" + String(s.role).replace(/[^a-z]/g, ""));
      var local = /^(127\.0\.0\.1|localhost)$/.test(location.hostname);
      $("#sitesw").innerHTML = (s.sites || []).map(function (x) {
        var c = /^#[0-9A-Fa-f]{6}$/.test(x.color || "") ? x.color : "#5E6580";
        var st = ' style="--c:' + c + '"';
        if (x.id === s.id) { return '<span class="sw on"' + st + ' title="This site: ' + esc(x.label) + ", branch " + esc(x.branch) + '">' + esc(x.label) + "</span>"; }
        if (!local) { return '<span class="sw off"' + st + ' title="On the home server only (loopback)">' + esc(x.label) + "</span>"; }
        var href = location.protocol + "//" + location.hostname + ":" + Number(x.port) + "/";
        return '<a class="sw"' + st + ' href="' + esc(href) + '" title="' + esc(x.label) + ": branch " + esc(x.branch) + ", port " + Number(x.port) + '">' + esc(x.label) + "</a>";
      }).join("");
      var ban = $("#sitebanner");
      if (s.banner) { ban.textContent = s.banner; ban.classList.remove("hidden"); } else { ban.classList.add("hidden"); }

    }).catch(function () { /* no site data (older server): every page stays */ });
  }
  freezeBanner(); version();


  var treeSkip = treeSeen(); if (treeSkip) { $("#loader").classList.add("hidden"); }
  siteSetup().then(function () { hardware(); }).then(menuSetup).then(function () { guideButton(); go(page); if (!treeSkip) { showLoader(true); } });
  appShell();
})();




function appShell() {
  try {
    var h = location.hostname;
    if (!("serviceWorker" in navigator) || !window.isSecureContext || location.protocol !== "https:" ||
        h === "127.0.0.1" || h === "localhost") { return; }
    navigator.serviceWorker.register("/sw.js", {scope: "/"}).catch(function () { /* no app install; the page still works */ });
  } catch (e) { /* older browsers: the page still works */ }
}
