























(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var editing = function (el) {   // do not redraw over what someone is typing
    var ae = typeof document !== "undefined" ? document.activeElement : null;
    return !!(ae && el.innerHTML && el.contains && el.contains(ae) && /^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName));
  };
  var CRED = /(ghp_|github_pat_|sk-[A-Za-z0-9]{20}|ntn_[A-Za-z0-9]{20}|tskey-|-----BEGIN)/;   // same list as ai_bridge.py
  var LONE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(^|[^\uD800-\uDBFF])[\uDC00-\uDFFF]/;   // unpaired surrogate: encodeURIComponent throws
  var MAX = 12000;                // ai_bridge SEND_MAX_CHARS: under the deep link's ~14,000 character cut
  var COPY_MAX = 200000;          // ai_bridge LOG_MAX_CHARS: the longest copy the log takes
  var UI = { prompt: "", out: null, text: "", busy: false, msg: "", send: "" };

  function onPhone() { return typeof navigator !== "undefined" && /iPhone|iPad|iPod|Android/.test(String(navigator.userAgent || "")); }
  function remote() { return typeof location !== "undefined" && location.protocol === "https:"; }   // the LAN or phone view
  var WEB = { id: "claude-web", short: "Claude", label: "claude.ai (the Claude app opens it if installed)", base: "https://claude.ai/new?q=", app: false };
  function plain(r) {   // what a failed upscale says on screen: the server's own sentence, or plain words, never raw text
    var e = String((r && r.error) || "");
    if (/^(forbidden|origin|host|not found)$/.test(e) || /read-only|local only|taken only on this machine/.test(e)) {
      return "this view does not take changes. Use the dashboard on this machine.";
    }

    if (!/^[A-Z][^<>{}\[\]\\\/|=_`]{3,160}[.!]$/.test(e) || /Error\b|Expecting|Traceback|errno/.test(e)) {
      return "the local model could not finish it. Try again in a few minutes.";
    }
    return e;
  }
  function peer(t) { return (t && t.short) || "your AI app"; }   // 1.40.0: no AI app is assumed for an adopter
  function target(d) {     // the current setting wins; "no app" (null) is a setting too (ChatGPT round 7)
    var t = (d && Object.prototype.hasOwnProperty.call(d, "send")) ? d.send || null : (UI.out && UI.out.send) || null;
    if (t && t.app && onPhone()) { return Object.assign({}, WEB, { max_chars: t.max_chars }); }   // no desktop app on a phone
    return t;
  }
  function why(t, text) {
    if (!String(text || "").trim()) { return "Nothing to send"; }
    if (CRED.test(text)) { return "This text looks like it carries a credential, so it is not sent or copied. Take it out first."; }
    if (LONE.test(text)) { return "The text has a broken character, so it gets no link. Retype the odd character, or use Copy."; }
    if (text.length > ((t && t.max_chars) || MAX)) { return "Too long for a link (" + text.length + " characters, the most is " + ((t && t.max_chars) || MAX) + "). Shorten it, or use Copy."; }
    return "";
  }
  function href(t, text) {
    if (!(t && t.base) || why(t, text)) { return ""; }
    try { return t.base + encodeURIComponent(text); } catch (e) { return ""; }
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      var ok = document.execCommand("copy"); document.body.removeChild(ta); return !!ok;
    } catch (e) { return false; }
  }
  function copy(text) {
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
      }
    } catch (e) { /* fall through */ }
    return Promise.resolve(fallbackCopy(text));
  }
  function snap(t, via, text) {       // the log record, taken at click time (counts only, never the text)
    if (!UI.out || !UI.out.id || !t) { return null; }
    return { id: UI.out.id, target: t.id, via: via, edited: text !== UI.out.upscaled, chars: Math.max(1, text.length) };
  }
  function logSend(ctx, rec) {        // a failed log never blocks the send
    if (rec) { ctx.submit("bridge-upscale-sent", rec).then(function () {}, function () {}); }
  }
  function setMsg(el, text, isErr) {
    var m = el.querySelector("[data-act=sendmsg]");
    if (m) { m.textContent = text; m.className = isErr ? "w-err" : "w-msg"; }
  }
  function refreshSend(el, d) {      // after an edit: new link, or no link and the reason, without a redraw
    var t = target(d), a = el.querySelector("[data-act=send]"), w = why(t, UI.text), h = href(t, UI.text);
    if (a && a.setAttribute) {
      if (h) { a.setAttribute("href", h); a.removeAttribute("aria-disabled"); a.className = "w-btn w-primary"; }
      else { a.removeAttribute("href"); a.setAttribute("aria-disabled", "true"); a.className = "w-btn w-primary w-off"; }
    }
    var c = el.querySelector("[data-act=copy]");
    if (c) { c.disabled = !!(String(UI.text).trim() === "" || CRED.test(UI.text)); }
    setMsg(el, w && w !== "Nothing to send" ? w : UI.send, !!(w && w !== "Nothing to send"));
  }

  var W = {
    render: function (el, data, ctx, force) {   // force: a result the person asked for replaces the editor and link together
      var d = data.handoffs;
      if (!d) {
        el.innerHTML = "<div class=\"w-muted\">" + (remote()
          ? "The Upscaler is not available on this view. It works on this machine and in the phone app; this home-network view is read-only."
          : "Handoffs run on prod (and on dev and pre-prod for testing). The admin site governs them on its AI Bridge page.") + "</div>";
        return;
      }
      if (!force && editing(el)) { return; }
      var sh = d.shadow || {}, cur = arr(sh.periods)[0], models = arr(sh.models);

      var mc = d.model_check || {}, down = Object.keys(mc.models || {}).filter(function (k) { return !(mc.models[k] || {}).ok; });
      var upDown = !mc.upscale_ok, warn = "", cfgBad = mc.kind === "config", queueBad = mc.kind === "queue";
      if (cfgBad) {   // a settings problem, not an outage: say what to change
        warn += '<div class="w-msg">Upscale settings: ' + esc(mc.why) + '. Pick a local model for Upscale on the admin site.</div>';
      }
      if (queueBad) {
        warn += '<div class="w-msg">' + esc(String(mc.why || "").charAt(0).toUpperCase() + String(mc.why || "").slice(1)) + '. Upscale and blind copies fail until it answers.</div>';
      } else if (down.length) {   // shown alongside a settings warning, never hidden by it
        warn += '<div class="w-msg">Not answering through the local model queue: ' +
          down.map(function (k) { return esc(k) + " (" + esc((mc.models[k] || {}).why || "no answer") + ")"; }).join(", ") +
          (upDown && !cfgBad ? ". Upscale fails until it answers." : ". Blind copies from that model fail.") + "</div>";
      }
      if (ctx && ctx.compact) {   // 1.36.0 Workbench summary: counts only; the box and the history stay on the Upscaler tab
        var up = d.upscale || {}, sealed = models.reduce(function (n, m) { return n + (cur ? (cur.sealed || {})[m] || 0 : 0); }, 0);
        var t1 = function (n, l, c) { return '<a class="sm-t ' + (n ? c : "zero") + '" href="#bridge"><span class="n">' + esc(n) + '</span><span class="l">' + esc(l) + "</span></a>"; };
        el.innerHTML = warn + '<div class="sm-tiles">' + t1(cur ? cur.tasks : 0, "handoffs this period", "blue") + t1(sealed, "blind copies sealed", "blue") +
          t1(up.prompts || 0, "prompts upscaled", "green") + t1(up.sent || 0, "sent to an AI app", "green") + "</div>" +
          '<div class="w-note">' + (d.counts ? "Prod: these scores count." : "Test site: scores never count.") + ' <a href="#handoffs">Open the Chat</a> to ask a model.</div>';
        return;
      }
      var h = "<div class=\"w-row\">" + (d.counts ? "<span class=\"w-pill\">Prod: these scores count</span>" : "<span class=\"w-pill\">Test site: scores never count</span>") +
        "<span class=\"w-muted\">Inbox: <span class=\"w-mono\">" + esc(d.inbox) + "</span></span></div>";
      h += "<div class=\"w-grid\"><div class=\"w-box\"><div class=\"w-muted\">This period</div><div class=\"w-big\">" + esc(cur ? cur.tasks : 0) + "</div><div class=\"w-muted\">tasks" + (cur ? " in " + esc(cur.period) : "") + "</div></div>" +
        models.map(function (m) {
          var n = cur ? (cur.sealed || {})[m] || 0 : 0;
          return "<div class=\"w-box\"><div class=\"w-muted\">" + esc(m) + " sealed</div><div class=\"w-big\">" + esc(n) + "</div><div class=\"w-muted\">blind copies answered</div></div>";
        }).join("") + "</div>";
      h += "<div class=\"w-sub\">Connections</div><div class=\"w-row\">" + arr(d.connections).map(function (c) {
        return "<span class=\"w-pill\">" + (c.enabled ? "" : "off: ") + esc(c["local"]) + " to " + esc(c.peer) + " (" + (c.route === "board" ? "board" : "app") + ")</span>";
      }).join("") + "</div>";
      var rec = arr(sh.recent);
      h += "<div class=\"w-sub\">Recent handoffs</div>" + (rec.length ? "<table class=\"w-table\"><tr><th>When</th><th>Type</th><th>Owner</th><th>Options</th><th>Sealed by</th></tr>" + rec.slice(0, 12).map(function (t) {
        return "<tr><td>" + esc(String(t.at || "").replace("T", " ").slice(5, 16)) + "</td><td>" + esc(t.type) + "</td><td>" + esc(t.owner_ai) + "</td><td>" + esc(t.options) + "</td><td>" +
          (arr(t.sealed).length ? esc(arr(t.sealed).join(", ")) : "<span class=\"w-muted\">waiting for the next shadow run</span>") + "</td></tr>";
      }).join("") + "</table>" : "<div class=\"w-muted\">No handoffs recorded on this site yet.</div>");
      var t = target(d);
      if (!UI.keepBox) { el.innerHTML = h + warn; return; }   // 1.59.0: the Chat is the only message box on this page; the old Upscale box below is kept in code, switched off
      h += warn + "<div class=\"w-sub\">Upscale a prompt, then send it to " + esc(peer(t)) + "</div><textarea data-act=\"prompt\" placeholder=\"A short request; the local model writes it out in full\">" + esc(UI.prompt) + "</textarea>" +
        "<div class=\"w-row\"><button class=\"w-btn\" data-act=\"upscale\"" + (UI.busy ? " disabled" : "") + ">Upscale</button>" + (UI.msg ? "<span class=\"w-msg\">" + esc(UI.msg) + "</span>" : "") + "</div>";
      if (UI.out) {
        var w = why(t, UI.text), lk = href(t, UI.text), bad = w && w !== "Nothing to send";
        h += "<div class=\"w-box w-upout\"><div class=\"w-muted\">" + esc(UI.out.raw_tokens) + " raw tokens to " + esc(UI.out.upscaled_tokens) +
          " upscaled (estimate, 4 characters a token). Edit it here if you want." + (t ? " Send to " + esc(peer(t)) + " opens it in " + esc(t.label) + " with the prompt box filled; nothing is sent until you press Enter there." : "") + "</div>" +
          "<textarea data-act=\"out\" class=\"w-out\" spellcheck=\"false\">" + esc(UI.text) + "</textarea>" +
          "<div class=\"w-row\">" + (t ? "<a data-act=\"send\" class=\"w-btn w-primary" + (lk ? "\" href=\"" + esc(lk) + "\"" : " w-off\" aria-disabled=\"true\"") +
            (t.app ? "" : " target=\"_blank\" rel=\"noopener noreferrer\"") + ">Send to " + esc(peer(t)) + "</a>" : "") +
          "<button class=\"w-btn\" data-act=\"copy\"" + (String(UI.text).trim() && !CRED.test(UI.text) ? "" : " disabled") + ">Copy</button>" +
          "<span data-act=\"sendmsg\" class=\"" + (bad ? "w-err" : "w-msg") + "\">" + esc(bad ? w : UI.send) + "</span></div></div>";
      }
      el.innerHTML = h;
      el.oninput = function (ev) {
        var a = ev.target.getAttribute && ev.target.getAttribute("data-act");
        if (a === "prompt") { UI.prompt = ev.target.value; }
        else if (a === "out") { UI.text = ev.target.value; UI.send = ""; refreshSend(el, d); }
      };
      el.onclick = function (ev) {
        var tg = ev.target && ev.target.closest ? (ev.target.closest("[data-act]") || ev.target) : ev.target;
        var act = tg && tg.getAttribute && tg.getAttribute("data-act");
        if (act === "send") {
          var ed = el.querySelector("[data-act=out]");
          if (ed && typeof ed.value === "string") { UI.text = ed.value; }   // the link is always the text on screen
          var st = target(d), w2 = why(st, UI.text), h2 = href(st, UI.text);
          if (w2 || !st || !h2) { ev.preventDefault(); setMsg(el, w2 || "No send target on this site", true); return; }
          if (tg.setAttribute) { tg.setAttribute("href", h2); }   // read when the browser follows the link, after this handler
          var sText = UI.text;
          logSend(ctx, snap(st, "link", sText));
          UI.send = "Asked to open " + st.label + " with the prompt filled. Nothing is sent until you press Enter there. If " + peer(st) + " did not open, use Copy and paste it.";
          setMsg(el, UI.send, false);
          copy(sText).then(function (ok) {         // started inside the click, so the browser allows it
            UI.send += ok ? " The text is on the clipboard too." : " Copying to the clipboard did not work here.";
            setMsg(el, UI.send, false);
          });
          return;                  // the link itself asks the system to open the app
        }
        if (act === "copy") {
          var ce = el.querySelector("[data-act=out]");
          if (ce && typeof ce.value === "string") { UI.text = ce.value; }
          var ct = target(d), cText = UI.text;
          if (CRED.test(cText)) { setMsg(el, why(ct, cText), true); return; }
          if (cText.length > COPY_MAX) { setMsg(el, "Too long to copy here (" + cText.length + " characters, the most is " + COPY_MAX + "). Shorten it.", true); return; }
          var cRec = snap(ct || { id: "none" }, "copy", cText);
          copy(cText).then(function (ok) {
            UI.send = ok ? "Copied. Paste it into " + peer(ct) + " with Cmd+V." : "Copy did not work here: select the text and press Cmd+C.";
            if (ok) { logSend(ctx, cRec); }
            setMsg(el, UI.send, !ok);
          });
          return;
        }
        if (act !== "upscale" || UI.busy) { return; }
        if (String(UI.prompt).trim().length < 3) { UI.msg = "Type a request first"; W.render(el, data, ctx); return; }
        if (CRED.test(UI.prompt)) { UI.msg = "That request looks like it carries a credential. Take it out first."; W.render(el, data, ctx); return; }
        UI.busy = true; UI.msg = "Asking the local model..."; tg.disabled = true;
        ctx.submit("bridge-upscale", { prompt: UI.prompt }).then(function (r) {
          UI.busy = false;
          if (r && r.ok) {
            UI.out = r; UI.text = String(r.upscaled || ""); UI.send = "";
            UI.msg = r.credential_in_output ? "The model's text looks like it carries a credential. Check it before sending." : "";
          } else { UI.msg = "Not upscaled: " + plain(r); }
          W.render(el, data, ctx, true);
        }, function () { UI.busy = false; UI.msg = "Not upscaled: the dashboard did not answer. Check the connection and try again."; W.render(el, data, ctx, true); });
      };
    }
  };
  ConucoWidgets.register("handoffs", W);
})();
