





(function (root) {
  "use strict";
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); };
  var SVG = function (body) { return '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + "</svg>"; };
  var ICONS = {
    "mac-mini": SVG('<rect x="3" y="8" width="18" height="8" rx="2.5"/><path d="M7 16v1.5M17 16v1.5"/><circle cx="17" cy="12" r=".6" fill="currentColor"/>'),
    "nas": SVG('<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M5 9h14M5 15h14"/><circle cx="8" cy="6" r=".6" fill="currentColor"/><circle cx="8" cy="12" r=".6" fill="currentColor"/><circle cx="8" cy="18" r=".6" fill="currentColor"/>'),
    "server": SVG('<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/><path d="M7 7h.01M7 17h.01M11 7h6M11 17h6"/>'),
    "desktop": SVG('<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M9 20h6M12 16v4"/>'),
    "laptop": SVG('<rect x="5" y="5" width="14" height="10" rx="1.5"/><path d="M2 19h20"/>'),
    "network": SVG('<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="3" y="16" width="6" height="5" rx="1"/><rect x="15" y="16" width="6" height="5" rx="1"/><path d="M12 8v4M6 16v-4h12v4"/>')
  };
  var SELF_MESSAGE = "You're on this machine. Launch from another device to test remote access.";
  var current = null, bound = false;   // Home is re-rendered on every visit; page-wide listeners bind once

  function icon(key) { return ICONS[key] || ICONS.server; }
  function dotState(st) { if (!st || st.reachable == null) { return "grey"; } return st.reachable || st.shares_ok ? "green" : "red"; }
  function statusText(st) {
    if (!st || st.reachable == null) { return "status unknown"; }
    if (st.reachable) { return "reachable, " + st.latency_ms + " ms"; }
    if (st.shares_ok) { return "up: its shares read well (its own port does not answer this dashboard; on a Mac, check Local Network access)"; }
    return "unreachable" + (st.error ? " (" + st.error + ")" : "");
  }

  function visibleActions(dev, st) {
    var out = [];
    (dev.actions || []).forEach(function (a, i) {
      if (a.requires_open_port && !(st && st.open_ports && st.open_ports[String(a.port)] === true)) { return; }
      out.push({a: a, i: i});
    });
    return out;
  }
  function primaryIndex(dev) {
    for (var i = 0; i < (dev.actions || []).length; i++) { if (dev.actions[i].primary) { return i; } }
    return 0;
  }
  function tileTitle(dev, st) {
    var p = dev.actions[primaryIndex(dev)];
    return dev.name + ": " + statusText(st) + "\nClick: " + p.label + " (" + p.url + ")" + (dev.notes ? "\n\n" + dev.notes : "");
  }
  function hostLine(dev, st) { return dev.host + (st && st.ip && st.ip !== dev.host ? " · " + st.ip : ""); }
  function detailSpec(dev, st) {
    return {kind: "Hardware", id: dev.id, title: dev.name, sub: dev.role, state: dotState(st),
      facts: [["Host", dev.host], ["LAN IP", st && st.ip], ["Also known as", (dev.aliases || []).join(", ")], ["Status", statusText(st)],
              ["Checked", st && st.checked_at], ["Health port", dev.health.port + " (TCP, " + dev.health.timeout_ms + " ms timeout)"]],
      lists: [["Actions", dev.actions.map(function (a) { return a.label + (a.primary ? " (tile click)" : "") + ": " + a.url; })]],
      note: dev.notes || ""};
  }


  function renderTiles(reg, statusById) {
    statusById = statusById || {};
    var devs = (reg && reg.devices) || [], errs = (reg && reg.errors) || [];
    var h = "";
    if (devs.length) {
      h += '<div class="tiles hwtiles">' + devs.map(function (d) {
        var st = statusById[d.id], p = d.actions[primaryIndex(d)];
        return '<div class="hwtile" data-hw="' + esc(d.id) + '">' +
          '<button class="tile hwmain" data-hw-act="' + primaryIndex(d) + '" title="' + esc(tileTitle(d, st)) + '">' +
          '<div class="l"><span class="dot ' + dotState(st) + '"></span><span class="hwicon">' + icon(d.icon) + "</span>" + esc(d.name) + "</div>" +
          '<div class="s">' + esc(d.role) + "</div>" +
          '<div class="s hwsub"><span class="hwgo">&#9656; ' + esc(p.label) + '</span> <span class="mono hwhost">' + esc(hostLine(d, st)) + "</span></div>" +
          "</button>" +
          '<button class="hwkebab" title="More actions" aria-label="More actions for ' + esc(d.name) + '" aria-haspopup="menu">&#8942;</button>' +
          '<div class="hwmsg hidden" role="status"></div></div>';
      }).join("") + "</div>";
    } else {
      h += '<div class="muted">No devices in the registry (data/hardware.json).</div>';
    }
    if (errs.length) {
      h += '<div class="hwerrs">' + errs.map(function (e) { return '<div class="err">Registry entry skipped: ' + esc(e) + "</div>"; }).join("") + "</div>";
    }
    return h;
  }
  function menuHtml(dev, st) {
    var h = "";
    visibleActions(dev, st).forEach(function (x) {
      if (!x.a.primary) { h += '<button class="hwmi" role="menuitem" data-hw-act="' + x.i + '">' + esc(x.a.label) + '<span class="muted mono">' + esc(x.a.protocol) + "</span></button>"; }
      if (x.a.rdp_file) { h += '<a class="hwmi" role="menuitem" href="' + esc(x.a.rdp_file) + '" download data-hw-rdp="1">Download .rdp file<span class="muted mono">' + esc(x.a.label) + "</span></a>"; }
    });
    h += '<button class="hwmi" role="menuitem" data-dt="' + esc(JSON.stringify(detailSpec(dev, st))) + '">Details</button>';
    return h;
  }





  function answer(j) { return j && typeof j === "object" && !Array.isArray(j) && "ok" in j ? j : {ok: true, data: j}; }
  function mount(cardId, opts) {
    opts = opts || {};
    var reg = null, status = {}, loading = null, menu = null, msgTimers = {};
    var card = function () { return document.getElementById(cardId); };
    var body = function () { var c = card(); return c && c.querySelector(".body"); };
    var dev = function (id) { return reg && reg.devices.filter(function (d) { return d.id === id; })[0]; };
    function getJson(url) { return fetch(url, {cache: "no-store"}).then(function (r) { return r.json(); }); }

    function showMsg(id, text, kind, ms) {
      var c = card(), el = c && c.querySelector('.hwtile[data-hw="' + id + '"] .hwmsg');
      if (!el) { return; }
      el.textContent = text; el.className = "hwmsg " + (kind || "");
      clearTimeout(msgTimers[id]);
      msgTimers[id] = setTimeout(function () { el.className = "hwmsg hidden"; }, ms || 8000);
    }
    function closeMenu() { if (menu) { menu.parentNode && menu.parentNode.removeChild(menu); menu = null; } }
    function openMenu(id, x, y) {
      closeMenu();
      var d = dev(id); if (!d) { return; }
      menu = document.createElement("div");
      menu.className = "hwmenu"; menu.setAttribute("role", "menu"); menu.setAttribute("data-hw", id);
      menu.innerHTML = menuHtml(d, status[id]);
      document.body.appendChild(menu);
      var w = menu.offsetWidth || 220, hgt = menu.offsetHeight || 120;
      menu.style.left = Math.max(8, Math.min(x, window.innerWidth - w - 8)) + "px";
      menu.style.top = Math.max(8, Math.min(y, window.innerHeight - hgt - 8)) + "px";
      var first = menu.querySelector(".hwmi"); if (first) { first.focus(); }
    }
    function act(id, i) {
      var d = dev(id), a = d && d.actions[i];
      if (!a) { return; }
      if (d.self) { showMsg(id, reg.self_message || SELF_MESSAGE, "warn", 10000); return; }
      if (a.protocol === "https" && !reg.viewer_local) {   // viewer on another machine: its own browser opens the tab
        var w = window.open("", "_blank");
        if (w) { w.opener = null; w.location.href = a.url; showMsg(id, "Opened " + a.label + " in a new tab", "ok", 4000); }
        else { showMsg(id, "The browser blocked the new tab. Open " + a.url + " yourself.", "err", 15000); }
        return;
      }
      showMsg(id, "Opening " + a.label + "…", "ok", 4000);
      opts.post("/api/hardware/launch", {id: id, action: i}).then(function (r) {
        if (r && r.ok) { return; }
        showMsg(id, (r && r.error) || "Launch failed", r && r.self ? "warn" : "err", 10000);
      }).catch(function (e) { showMsg(id, "Launch failed: " + (e.message || e), "err", 10000); });
    }
    function paintStatus() {
      var b = body(); if (!b || !reg) { return; }
      reg.devices.forEach(function (d) {
        var t = b.querySelector('.hwtile[data-hw="' + d.id + '"]'); if (!t) { return; }
        var st = status[d.id];
        t.querySelector(".dot").className = "dot " + dotState(st);
        t.querySelector(".hwmain").title = tileTitle(d, st);
        t.querySelector(".hwhost").textContent = hostLine(d, st);
      });
    }
    function wire() {
      var b = body(); if (!b || b.getAttribute("data-hw-wired")) { return; }
      b.setAttribute("data-hw-wired", "1");
      b.addEventListener("click", function (ev) {
        var tile = ev.target.closest(".hwtile"); if (!tile) { return; }
        var id = tile.getAttribute("data-hw");
        if (ev.target.closest(".hwkebab")) { var r = ev.target.closest(".hwkebab").getBoundingClientRect(); openMenu(id, r.right - 200, r.bottom + 4); return; }
        var main = ev.target.closest(".hwmain"); if (main) { act(id, parseInt(main.getAttribute("data-hw-act"), 10)); }
      });
      b.addEventListener("contextmenu", function (ev) {
        var tile = ev.target.closest(".hwtile"); if (!tile) { return; }
        ev.preventDefault(); openMenu(tile.getAttribute("data-hw"), ev.clientX, ev.clientY);
      });
    }
    function onDocClick(ev) {
      if (!menu) { return; }
      var item = ev.target.closest && ev.target.closest(".hwmenu .hwmi");
      if (item && menu.contains(item)) {
        var id = menu.getAttribute("data-hw");
        if (item.hasAttribute("data-hw-act")) { act(id, parseInt(item.getAttribute("data-hw-act"), 10)); }
        else if (item.hasAttribute("data-hw-rdp") && dev(id) && dev(id).self) { ev.preventDefault(); showMsg(id, reg.self_message || SELF_MESSAGE, "warn", 10000); }
        closeMenu(); return;
      }
      if (!menu.contains(ev.target) && !(ev.target.closest && ev.target.closest(".hwkebab"))) { closeMenu(); }
    }

    function reload() {
      loading = (typeof opts.registry === "function" ? Promise.resolve().then(opts.registry).then(answer) : getJson("/api/hardware/registry")).then(function (j) {
        if (!j.ok) { throw new Error(j.error || "registry error"); }
        reg = j.data;
        var b = body(); if (!b) { return; }
        b.removeAttribute("data-hw-wired");
        b.innerHTML = renderTiles(reg, status); b.classList.remove("muted");
        wire();
      }).catch(function (e) { var b = body(); if (b) { b.innerHTML = '<span class="err">No data: ' + esc(e.message || e) + "</span>"; b.classList.remove("muted"); } });
      return loading;
    }
    function poll() {
      if (document.hidden) { return; }   // paused while the tab is hidden; resumes on visibilitychange
      (loading || reload()).then(function () {
        if (!reg || !reg.devices.length) { return; }
        return (typeof opts.status === "function" ? Promise.resolve().then(opts.status).then(answer) : getJson("/api/hardware/status")).then(function (j) {
          if (!j.ok || !Array.isArray(j.data)) { throw new Error(j.error || "status is not a list"); }
          status = {}; j.data.forEach(function (s) { if (s && s.id != null) { status[s.id] = s; } });
          paintStatus();
        });
      }).catch(function () { status = {}; paintStatus(); });   // unknown: grey dots
    }
    if (current) { current.closeMenu(); }
    current = {reload: reload, poll: poll, closeMenu: closeMenu, onDocClick: onDocClick, card: card};
    if (!bound) {
      bound = true;
      document.addEventListener("click", function (ev) { if (current) { current.onDocClick(ev); } }, true);   // capture: before the details panel handler
      document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && current) { current.closeMenu(); } });
      document.addEventListener("visibilitychange", function () { if (!document.hidden && current && current.card()) { current.poll(); } });
    }
    return {reload: reload, poll: poll};
  }

  root.ConucoHardware = {icon: icon, dotState: dotState, statusText: statusText, visibleActions: visibleActions, primaryIndex: primaryIndex,
    renderTiles: renderTiles, menuHtml: menuHtml, detailSpec: detailSpec, mount: mount, SELF_MESSAGE: SELF_MESSAGE};
})(typeof window !== "undefined" ? window : globalThis);
