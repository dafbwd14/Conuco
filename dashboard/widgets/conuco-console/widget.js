












(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var dot = function (state) { return '<span class="w-dot w-' + state + '"></span>'; };
  var S = { tab: "chat", conv: 0, convs: [], msgs: [], streaming: false, model: "", models: [], skills: [], openTask: 0, openAct: 0, think: "auto", brain: true };
  try {
    var savedThink = window.localStorage.getItem("conuco.think");
    S.think = savedThink === "on" || savedThink === "off" ? savedThink : "auto";
    S.brain = window.localStorage.getItem("conuco.brain") !== "off";
  } catch (e) { S.think = "auto"; S.brain = true; }
  function save(key, val) { try { window.localStorage.setItem(key, val); } catch (e) { /* storage off: the switch still works for this page */ } }
  function metaOf(m) {
    if (m.meta && typeof m.meta === "object") { return m.meta; }
    try { return JSON.parse(m.meta || "{}") || {}; } catch (e) { return {}; }
  }
  function metaText(meta) {
    var parts = [];
    if (meta.route) { parts.push("Auto: " + label(meta.route.by) + " chose " + (meta.route.think === true ? "THINK" : meta.route.think === false ? "DIRECT" : "its default")); }
    if (meta.budget_cut) { parts.push("thinking cut at about " + meta.budget_cut + " tokens"); }
    if (meta.brain && meta.brain.length) { parts.push("Brain: " + meta.brain.map(function (b) { return b.path; }).join(", ")); }
    else if (meta.brain_error) { parts.push("Brain not available"); }
    return parts.join(" | ");
  }
  function label(m) { m = String(m || "alpha"); return m.charAt(0).toUpperCase() + m.slice(1); }

  var C = null;   // the dashboard shell's console helpers (ctx.console, ctx.consoleStream); widgets make no network calls
  function hasRelay() { return !!(C && typeof C.console === "function" && typeof C.consoleStream === "function"); }
  function cget(path) { return C.console("GET", path); }
  function csend(method, path, body) { return C.console(method, path, body); }

  function strip(c) {
    if (!c) { return dot("red") + "Console status not available."; }
    if (!c.up) {
      return dot("red") + "<b>Console is not running</b>" + (c.error ? ' <span class="w-muted">(' + esc(c.error) + ")</span>" : "") +
        '<div class="w-muted">Start it on this machine: <span class="w-mono">python3 ~/conuco-code/conuco-console/conuco_console.py --install</span></div>';
    }
    var s = c.status || {}, wk = s.worker || {}, t = s.tasks || {};
    var running = +t.running || 0, queued = +t.queued || 0, done = +t.done || 0, failed = +t.error || 0;
    var items = [
      [s.up ? "green" : "red", "Ollama " + (s.up ? esc(s.ollama_version || "up") : "down")],
      [s.loaded ? "green" : "grey", esc(s.model || "alpha") + (s.loaded ? " loaded" : " not loaded")],
      [wk.alive ? "green" : "red", "worker " + (wk.alive ? "alive" : "down") + (wk.beat ? ' <span class="w-muted">' + esc(String(wk.beat).slice(11, 16)) + "</span>" : "")],
      [running ? "amber" : "green", "tasks: " + running + " running, " + queued + " queued, " + done + " done" + (failed ? ", " + failed + " error" : "")],
      ["grey", "proxy :" + esc(s.proxy_port || "")],
      ["grey", "console v" + esc(s.version || "?")]
    ];
    return items.map(function (i) { return '<span class="cc-item">' + dot(i[0]) + i[1] + "</span>"; }).join("") +
      (wk.error ? '<div class="cc-err">worker error: ' + esc(wk.error) + "</div>" : "");
  }

  function shell() {
    return '<div class="cc-strip"></div>' +
      '<div class="cc-tabs"><button data-t="chat">Chat</button><button data-t="tasks">Tasks</button><button data-t="activity">Activity</button></div>' +
      '<div class="cc-pane" data-p="chat"><div class="cc-chat">' +
        '<div class="cc-side"><button class="cc-btn cc-new">New chat</button><div class="cc-convs"></div></div>' +
        '<div class="cc-main"><div class="cc-msgs"></div>' +
          '<div class="cc-compose"><textarea class="cc-input" rows="3" placeholder="Talk to your local model. Enter sends, Shift+Enter for a new line."></textarea>' +
          '<div class="cc-row"><select class="cc-model"></select>' +
          '<label class="cc-thinklbl" title="Auto: the model decides per message. On: always reasons first, slower. Off: answers straight away.">Thinking <select class="cc-think"><option value="auto">Auto</option><option value="on">On</option><option value="off">Off</option></select></label>' +
          '<label class="cc-thinklbl" title="Add the closest Brain passages to each message"><input type="checkbox" class="cc-brain"> Brain</label>' +
          '<span class="cc-note w-muted"></span><button class="cc-btn cc-send">Send</button></div></div>' +
        "</div></div></div>" +
      '<div class="cc-pane" data-p="tasks"><div class="cc-newtask">' +
        '<input class="cc-ttitle" placeholder="Title (optional)"><select class="cc-tskill"><option value="">No skill</option></select>' +
        '<textarea class="cc-tprompt" rows="3" placeholder="What should your local model do? It runs in the background; results land below."></textarea>' +
        '<div class="cc-row"><span class="cc-tnote w-muted"></span><button class="cc-btn cc-tadd">Queue task</button></div></div>' +
        '<div class="cc-tasks"></div></div>' +
      '<div class="cc-pane" data-p="activity"><div class="w-muted cc-actnote">Every call to your local model: your chats, task runs, and ' + (window.CONUCO_EDITION === "tester" ? "your orchestrator\'s" : "Claude\'s") + ' calls through the logging proxy.</div><div class="cc-act"></div></div>';
  }

  function q(el, sel) { return el.querySelector(sel); }

  function showTab(el) {
    Array.prototype.forEach.call(el.querySelectorAll(".cc-tabs button"), function (b) { b.classList.toggle("on", b.getAttribute("data-t") === S.tab); });
    Array.prototype.forEach.call(el.querySelectorAll(".cc-pane"), function (p) { p.style.display = p.getAttribute("data-p") === S.tab ? "" : "none"; });
    if (S.tab === "tasks") { loadTasks(el); } else if (S.tab === "activity") { loadActivity(el); } else { loadConvs(el); }
  }


  function msgHtml(m) {
    var who = m.role === "user" ? "You" : label(m.model);
    var thought = m.role === "assistant" && (m.thinking || m.live) ?
      '<details class="cc-thought"' + (m.live && !m.content ? " open" : "") + '><summary>' + (m.live && !m.content ? "Thinking..." : "Thinking") +
      '</summary><div class="cc-text">' + esc(m.thinking || "") + "</div></details>" : "";
    var meta = m.role === "assistant" ? '<div class="cc-meta w-muted">' + esc(metaText(metaOf(m))) + "</div>" : "";
    return '<div class="cc-msg cc-' + esc(m.role) + '"><div class="cc-who">' + esc(who) + (m.created ? ' <span class="w-muted">' + esc(String(m.created).slice(5, 16)) + "</span>" : "") +
      "</div>" + thought + '<div class="cc-text cc-body">' + esc(m.content || "") + "</div>" + meta + "</div>";
  }
  function drawMsgs(el) {
    var box = q(el, ".cc-msgs");
    box.innerHTML = S.msgs.length ? S.msgs.map(msgHtml).join("") : '<div class="cc-hello"><b>Talk to ' + esc(label(S.model)) + '</b><div class="w-muted">It runs only on this machine. Nothing typed here leaves it.</div></div>';
    box.scrollTop = box.scrollHeight;
  }
  function modelText(el) {
    var i = q(el, ".cc-input"), main = q(el, ".cc-main");


    if (main) {
      if (/^[A-Za-z0-9._-]{1,60}$/.test(S.model || "")) { main.style.setProperty("--cc-wm", 'url("/api/console/logo/' + S.model + '")'); }
      else { main.style.removeProperty("--cc-wm"); }
    }
    if (i) { i.placeholder = "Talk to " + label(S.model) + ". Enter sends, Shift+Enter for a new line."; }
    if (!S.msgs.length) { drawMsgs(el); }
  }
  function drawConvs(el) {
    var box = q(el, ".cc-convs");
    box.innerHTML = S.convs.length ? S.convs.map(function (c) {
      return '<div class="cc-conv' + (c.id === S.conv ? " on" : "") + '" data-id="' + esc(c.id) + '"><span>' + esc(c.title || "Chat " + c.id) + '</span><button class="cc-x" data-del="' + esc(c.id) + '" title="Delete chat">x</button></div>';
    }).join("") : '<div class="w-muted">No chats yet.</div>';
    Array.prototype.forEach.call(box.querySelectorAll(".cc-conv"), function (d) {
      d.onclick = function (ev) {
        var del = ev.target.getAttribute && ev.target.getAttribute("data-del");
        if (del) {
          if (!window.confirm("Delete this chat?")) { return; }
          csend("DELETE", "convs/" + del).then(function () { if (+del === S.conv) { S.conv = 0; S.msgs = []; drawMsgs(el); } loadConvs(el); }).catch(function (e) { note(el, e.message); });
          return;
        }
        if (S.streaming) { return; }
        S.conv = +d.getAttribute("data-id"); drawConvs(el);
        cget("convs/" + S.conv).then(function (c) { S.msgs = arr(c.messages); drawMsgs(el); }).catch(function (e) { note(el, e.message); });
      };
    });
  }
  function loadConvs(el) { return cget("convs").then(function (c) { S.convs = arr(c); drawConvs(el); }).catch(function () {}); }
  function note(el, t) { var n = q(el, ".cc-note"); if (n) { n.textContent = t || ""; } }

  function send(el) {
    var input = q(el, ".cc-input"), text = input.value.trim();
    if (!text || S.streaming) { return; }
    var name = label(S.model), mode = S.think, think = mode === "auto" ? "auto" : mode === "on", ended = "", closed = false;
    S.streaming = true; input.value = ""; note(el, name + (mode === "auto" ? " is deciding whether to think..." : mode === "on" ? " is thinking..." : " is answering..."));
    q(el, ".cc-send").disabled = true;
    S.msgs.push({ role: "user", content: text });
    var reply = { role: "assistant", content: "", thinking: "", model: S.model, live: mode !== "off", meta: {} };
    S.msgs.push(reply); drawMsgs(el);
    var box = q(el, ".cc-msgs"), last = box.lastChild;
    var live = last && last.querySelector(".cc-body"), fold = last && last.querySelector(".cc-thought");
    var foldText = fold && fold.querySelector(".cc-text"), foldHead = fold && fold.querySelector("summary");
    var metaEl = last && last.querySelector(".cc-meta");
    function showMeta() { if (metaEl) { metaEl.textContent = metaText(reply.meta); } }
    function finish(msg) { S.streaming = false; reply.live = false; q(el, ".cc-send").disabled = false; note(el, msg || ""); loadConvs(el); }
    C.consoleStream({ conv_id: S.conv || 0, message: text, model: S.model, think: think, brain: !!S.brain }, function (ev) {
      if (ev.t === "conv") { S.conv = +ev.v; }
      else if (ev.t === "route") {
        reply.meta.route = { think: ev.think, by: ev.by, ms: ev.ms }; showMeta();
        if (ev.think === false && fold) { fold.style.display = "none"; }
        note(el, name + (ev.think === false ? " is answering..." : " is thinking...") + " (" + label(ev.by) + " chose " + (ev.think === true ? "THINK" : ev.think === false ? "DIRECT" : "its default") + ")");
      }
      else if (ev.t === "brain") { reply.meta.brain = arr(ev.sources); if (ev.error) { reply.meta.brain_error = ev.error; } showMeta(); }
      else if (ev.t === "budget") { reply.meta.budget_cut = ev.n; showMeta(); note(el, name + " reached the thinking budget (about " + ev.n + " tokens), answering..."); }
      else if (ev.t === "piece") {
        if (ev.k) { reply.thinking += ev.k; if (foldText) { foldText.textContent = reply.thinking; foldText.scrollTop = foldText.scrollHeight; box.scrollTop = box.scrollHeight; } }
        if (ev.c) {
          if (!reply.content) { note(el, name + " is answering..."); if (fold) { fold.open = false; } if (foldHead) { foldHead.textContent = "Thinking"; } }
          reply.content += ev.c; if (live) { live.textContent = reply.content; box.scrollTop = box.scrollHeight; }
        }
      }
      else if (ev.t === "error") { closed = true; reply.content += (reply.content ? "\n\n" : "") + ev.v; if (live) { live.textContent = reply.content; } }
      else if (ev.t === "done") { closed = true; ended = [ev.stats && ev.stats.tokens && ev.stats.tokens + " tokens", ev.stats && ev.stats.tps && ev.stats.tps + " tok/s", "thinking " + mode].filter(Boolean).join(", "); }
    }).then(function () {
      if (!closed) {   // the stream ended without done or error: say so instead of passing a cut-off reply as complete
        reply.content += (reply.content ? "\n\n" : "") + "[Stopped before it finished. The reply above may be incomplete.]";
        if (live) { live.textContent = reply.content; }
        ended = "stopped early";
      }
      if (foldHead) { foldHead.textContent = "Thinking"; } if (fold && !reply.thinking) { fold.style.display = "none"; } finish(ended);
    }).catch(function (e) {
      reply.content = reply.content ? reply.content + "\n\n[Interrupted: " + e.message + ". The reply above may be incomplete.]" : "Not sent: " + e.message;
      reply.live = false; drawMsgs(el); finish("interrupted");
    });
  }


  function taskState(t) { return { done: "green", running: "amber", queued: "grey", error: "red", cancelled: "grey" }[t.status] || "grey"; }
  function loadTasks(el) {
    return cget("tasks").then(function (rows) {
      var box = q(el, ".cc-tasks");
      rows = arr(rows);
      box.innerHTML = rows.length ? '<table class="w-table"><thead><tr><th>#</th><th>Task</th><th>From</th><th>Status</th><th>Created</th><th></th></tr></thead><tbody>' + rows.map(function (t) {
        var open = t.id === S.openTask;
        var acts = (t.status === "queued" || t.status === "running" ? '<button class="cc-mini" data-a="cancel" data-id="' + t.id + '">Cancel</button>' : "") +
          (t.status !== "running" && t.status !== "queued" ? '<button class="cc-mini" data-a="rerun" data-id="' + t.id + '">Rerun</button><button class="cc-mini" data-a="delete" data-id="' + t.id + '">Delete</button>' : "");
        return '<tr class="cc-trow" data-id="' + t.id + '"><td>' + t.id + "</td><td>" + esc(t.title || "") + (t.skill ? ' <span class="w-tag">' + esc(t.skill) + "</span>" : "") + "</td><td>" + esc(t.source || "") +
          "</td><td>" + dot(taskState(t)) + esc(t.status) + "</td><td>" + esc(String(t.created || "").slice(5, 16)) + '</td><td class="cc-acts">' + acts + "</td></tr>" +
          (open ? '<tr><td></td><td colspan="5"><div class="cc-detail"><div class="w-muted">Prompt</div><div class="cc-text">' + esc(t.prompt || "") + "</div>" +
            (t.result ? '<div class="w-muted">Result</div><div class="cc-text">' + esc(t.result) + "</div>" : "") +
            (t.error ? '<div class="cc-err">' + esc(t.error) + "</div>" : "") + "</div></td></tr>" : "");
      }).join("") + "</tbody></table>" : '<div class="w-muted">No tasks yet.</div>';
      Array.prototype.forEach.call(box.querySelectorAll(".cc-trow"), function (r) {
        r.onclick = function (ev) {
          var a = ev.target.getAttribute && ev.target.getAttribute("data-a"), id = ev.target.getAttribute && ev.target.getAttribute("data-id");
          if (a) {
            ev.stopPropagation();
            var call = a === "delete" ? csend("DELETE", "tasks/" + id) : csend("POST", "tasks/" + id + "/" + a, {});
            call.then(function () { loadTasks(el); }).catch(function (e) { q(el, ".cc-tnote").textContent = e.message; });
            return;
          }
          var tid = +r.getAttribute("data-id"); S.openTask = S.openTask === tid ? 0 : tid; loadTasks(el);
        };
      });
    }).catch(function (e) { q(el, ".cc-tasks").innerHTML = '<div class="w-muted">Tasks not available: ' + esc(e.message) + "</div>"; });
  }
  function addTask(el) {
    var prompt = q(el, ".cc-tprompt").value.trim(), n = q(el, ".cc-tnote");
    if (!prompt) { n.textContent = "Write what your local model should do first."; return; }
    csend("POST", "tasks", { title: q(el, ".cc-ttitle").value.trim(), prompt: prompt, skill: q(el, ".cc-tskill").value, source: "owner" })
      .then(function (r) { n.textContent = "Queued as task " + r.id + "."; q(el, ".cc-tprompt").value = ""; q(el, ".cc-ttitle").value = ""; loadTasks(el); })
      .catch(function (e) { n.textContent = e.message; });
  }


  function loadActivity(el) {
    return cget("activity?limit=150").then(function (rows) {
      var box = q(el, ".cc-act");
      rows = arr(rows);
      box.innerHTML = rows.length ? '<table class="w-table"><thead><tr><th>Time</th><th>Source</th><th>Kind</th><th>Model</th><th>Took</th><th>Status</th><th>Prompt</th></tr></thead><tbody>' + rows.map(function (a) {
        var open = a.id === S.openAct;
        return '<tr class="cc-arow" data-id="' + a.id + '"><td>' + esc(String(a.ts || "").slice(5, 19)) + "</td><td>" + esc(a.source || "") + "</td><td>" + esc(a.kind || "") + "</td><td>" + esc(a.model || "") +
          "</td><td>" + (a.duration_ms != null ? (a.duration_ms / 1000).toFixed(1) + " s" : "") + "</td><td>" + dot(a.status === "ok" ? "green" : a.status === "error" ? "red" : "grey") + esc(a.status || "") +
          '</td><td class="cc-clip">' + esc(String(a.prompt || "").slice(0, 140)) + "</td></tr>" +
          (open ? '<tr><td colspan="7"><div class="cc-detail"><div class="w-muted">Prompt</div><div class="cc-text">' + esc(a.prompt || "") + '</div><div class="w-muted">Response</div><div class="cc-text">' + esc(a.response || "") + "</div></div></td></tr>" : "");
      }).join("") + "</tbody></table>" : '<div class="w-muted">No calls logged yet.</div>';
      Array.prototype.forEach.call(box.querySelectorAll(".cc-arow"), function (r) {
        r.onclick = function () {
          var id = +r.getAttribute("data-id");
          if (S.openAct === id) { S.openAct = 0; return loadActivity(el); }
          cget("activity/" + id).then(function (full) {
            S.openAct = id;
            var row = rows.filter(function (x) { return x.id === id; })[0];
            if (row) { row.prompt = full.prompt; row.response = full.response; }
            loadActivity(el);
          }).catch(function () {});
        };
      });
    }).catch(function (e) { q(el, ".cc-act").innerHTML = '<div class="w-muted">Activity not available: ' + esc(e.message) + "</div>"; });
  }


  function wire(el) {
    Array.prototype.forEach.call(el.querySelectorAll(".cc-tabs button"), function (b) { b.onclick = function () { S.tab = b.getAttribute("data-t"); showTab(el); }; });
    q(el, ".cc-new").onclick = function () { if (S.streaming) { return; } S.conv = 0; S.msgs = []; drawMsgs(el); drawConvs(el); q(el, ".cc-input").focus(); };
    q(el, ".cc-send").onclick = function () { send(el); };
    q(el, ".cc-input").onkeydown = function (ev) { if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); send(el); } };
    q(el, ".cc-model").onchange = function () { S.model = this.value; modelText(el); };
    q(el, ".cc-think").value = S.think;
    q(el, ".cc-think").onchange = function () { S.think = this.value === "on" || this.value === "off" ? this.value : "auto"; save("conuco.think", S.think); };
    q(el, ".cc-brain").checked = !!S.brain;
    q(el, ".cc-brain").onchange = function () { S.brain = !!this.checked; save("conuco.brain", S.brain ? "on" : "off"); };
    q(el, ".cc-tadd").onclick = function () { addTask(el); };
    cget("models").then(function (m) {
      var names = arr(m.models).map(function (x) { return typeof x === "string" ? x : (x.name || ""); }).filter(Boolean);
      if (m.default && names.indexOf(m.default) < 0) { names.unshift(m.default); }
      S.model = S.model || m.default || names[0] || "";
      q(el, ".cc-model").innerHTML = names.map(function (n) { return "<option" + (n === S.model ? " selected" : "") + ">" + esc(n) + "</option>"; }).join("");
      modelText(el);
    }).catch(function () {});
    cget("skills").then(function (k) {
      q(el, ".cc-tskill").innerHTML = '<option value="">No skill</option>' + arr(k.skills).map(function (n) { return "<option>" + esc(n) + "</option>"; }).join("");
    }).catch(function () {});
    drawMsgs(el); showTab(el);
    if (S.conv) { cget("convs/" + S.conv).then(function (c) { S.msgs = arr(c.messages); drawMsgs(el); }).catch(function () {}); }
  }

  ConucoWidgets.register("conuco-console", {
    render: function (el, data, ctx) {
      C = ctx || null;
      var c = data.console || null;
      var live = el.nodeType === 1 && el.querySelector(".cc-pane");
      if (!live) {
        if (!c || !c.up) { el.innerHTML = '<div class="cc-strip">' + strip(c) + "</div>"; return; }
        el.innerHTML = shell();
        el.querySelector(".cc-strip").innerHTML = strip(c);
        if (el.nodeType === 1 && hasRelay()) { wire(el); }
        return;
      }
      el.querySelector(".cc-strip").innerHTML = strip(c);           // refresh: strip plus the open list only
      if (!S.streaming && hasRelay()) {
        if (S.tab === "tasks") { loadTasks(el); } else if (S.tab === "activity") { loadActivity(el); } else { loadConvs(el); }
      }
    }
  });
})();
