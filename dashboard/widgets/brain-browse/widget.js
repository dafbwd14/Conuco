


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (n) { return (+n || 0).toLocaleString("en-US"); };
  var PAGE = 100, KINDS = [["notes", "Notes"], ["sources", "Sources"], ["cards", "Cards"]];
  var UI = { kind: "notes", cls: "", q: "", offset: 0, page: null, err: "", busy: false, seq: 0 };

  function classes(data) {
    var g = data.brain_graph || {}, by = {};
    arr(g.nodes).forEach(function (n) { if (n.t === "class") { by[String(n.id).slice(2)] = n; } });
    return arr(g.classes).map(function (c) { var n = by[String(c.id)] || {}; return { id: String(c.id), name: String(c.name || c.id), notes: +n.notes || 0, sources: +n.sources || 0, cards: n.cards && typeof n.cards === "object" ? (+n.cards.draft || 0) + (+n.cards.parked || 0) + (+n.cards.other || 0) : null }; });
  }
  function load(el, data) {
    var my = ++UI.seq; UI.busy = true; UI.err = "";
    var u = "/api/library/list?kind=" + encodeURIComponent(UI.kind) + "&class=" + encodeURIComponent(UI.cls) + "&offset=" + UI.offset + "&limit=" + PAGE + "&q=" + encodeURIComponent(UI.q);
    fetch(u, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (j) {
      if (my !== UI.seq) { return; }
      UI.busy = false; if (j && j.ok) { UI.page = j.data; } else { UI.page = null; UI.err = (j && j.error) || "the list did not load"; }
      draw(el, data);
    }, function () { if (my !== UI.seq) { return; } UI.busy = false; UI.page = null; UI.err = "the dashboard did not answer"; draw(el, data); });
  }
  function cols(kind) {
    if (kind === "sources") { return [["title", "Source"], ["class", "Section"], ["use", "Use"], ["state", "In the index?"], ["id", "Id"]]; }
    if (kind === "cards") { return [["title", "Card"], ["class", "Section"], ["kind", "Kind"], ["status", "Status"], ["division", "Subtopic"], ["id", "Id"]]; }
    return [["title", "Note"], ["class", "Section"], ["division", "Subtopic"], ["status", "Status"], ["id", "Id"]];
  }
  function cell(r, k, kind) {
    if (k === "state" && kind === "sources") { return r.in_index === true || r.in_index === "true" ? "yes" : esc(r.state || "no"); }
    if (k === "title") { return esc(r.title || r.id) + (r.private_topic === true || r.private_topic === "true" ? ' <span class="w-pill">private topic</span>' : ""); }
    return esc(r[k] == null ? "" : r[k]);
  }
  function draw(el, data) {
    var cs = classes(data), p = UI.page, tot = { notes: 0, sources: 0, cards: 0 }, anyCards = false;
    cs.forEach(function (c) { tot.notes += c.notes; tot.sources += c.sources; if (c.cards != null) { tot.cards += c.cards; anyCards = true; } });
    var h = '<div class="w-note">The whole internal Brain: ' + num(tot.notes) + " notes and " + num(tot.sources) + " sources and inbox items in the index" + (anyCards ? ", " + num(tot.cards) + " cards" : "") + ". Sources lists every known source, in the index or not, so it is longer. Pick a kind and a section, or search. This list is on this dashboard only.</div>";
    h += '<div class="w-row">' + KINDS.map(function (k) { return '<button type="button" class="w-btn' + (UI.kind === k[0] ? " w-primary" : "") + '" data-kind="' + k[0] + '">' + k[1] + "</button>"; }).join("") +
      '<select data-act="cls" aria-label="Section">' + '<option value="">All sections</option>' + cs.map(function (c) { return '<option value="' + esc(c.id) + '"' + (UI.cls === c.id ? " selected" : "") + ">" + esc(c.id + " " + c.name) + "</option>"; }).join("") + "</select>" +
      '<input data-act="q" size="24" placeholder="Search title or id" value="' + esc(UI.q) + '" aria-label="Search title or id"><button type="button" class="w-btn" data-act="go">Search</button></div>';
    if (UI.err) { h += '<div class="w-msg">Not shown: ' + esc(UI.err) + "</div>"; }
    else if (!p) { h += '<div class="w-muted">Loading the list...</div>'; }
    else {
      var a = p.total ? p.offset + 1 : 0, b = Math.min(p.total, p.offset + arr(p.rows).length), c = cols(UI.kind);
      h += '<div class="w-row"><b>' + num(a) + " to " + num(b) + " of " + num(p.total) + "</b>" +
        '<button type="button" class="w-btn" data-act="prev"' + (p.offset > 0 ? "" : " disabled") + '>Earlier</button><button type="button" class="w-btn" data-act="next"' + (b < p.total ? "" : " disabled") + ">Later</button>" +
        (UI.busy ? '<span class="w-muted">Loading...</span>' : "") + "</div>";
      if (p.note) { h += '<div class="w-msg">' + esc(p.note) + "</div>"; }
      h += arr(p.rows).length ? '<table class="w-table"><tr>' + c.map(function (x) { return "<th>" + x[1] + "</th>"; }).join("") + "</tr>" + arr(p.rows).map(function (r) {
        return "<tr>" + c.map(function (x) { return "<td" + (x[0] === "id" ? ' class="w-mono w-muted"' : "") + ">" + cell(r, x[0], UI.kind) + "</td>"; }).join("") + "</tr>"; }).join("") + "</table>"
        : '<div class="w-muted">Nothing matches.</div>';
    }
    el.innerHTML = h;
    el.onclick = function (ev) {
      var t = ev.target, k = t.getAttribute && t.getAttribute("data-kind"), act = t.getAttribute && t.getAttribute("data-act");
      if (k) { UI.kind = k; UI.offset = 0; load(el, data); return; }   // 1.64.0: the section picker only changes when the reader changes it
      if (act === "prev") { UI.offset = Math.max(0, UI.offset - PAGE); load(el, data); }
      else if (act === "next") { UI.offset += PAGE; load(el, data); }
      else if (act === "go") { var q = el.querySelector("[data-act=q]"); UI.q = q ? q.value.trim() : ""; UI.offset = 0; load(el, data); }
    };
    el.onchange = function (ev) { if (ev.target.getAttribute("data-act") === "cls") { UI.cls = ev.target.value; UI.offset = 0; load(el, data); } };
    el.onkeydown = function (ev) { if (ev.key === "Enter" && ev.target.getAttribute && ev.target.getAttribute("data-act") === "q") { UI.q = ev.target.value.trim(); UI.offset = 0; load(el, data); } };
  }

  ConucoWidgets.register("brain-browse", {
    render: function (el, data) {
      if (el.getAttribute("data-bb") === "1" && UI.page) { return; }   // a timed refresh never throws away the page being read
      el.setAttribute("data-bb", "1"); draw(el, data); load(el, data);
    }
  });
})();
