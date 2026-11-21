


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  ConucoWidgets.register("report-bug", {
    render: function (el) {
      if (el.__ready) { return; }
      el.__ready = true;
      el.innerHTML = "<div class=\"w-sub\">What went wrong?</div><textarea data-f=\"note\" rows=\"4\" style=\"width:100%\" placeholder=\"What you did, what you expected, what happened. Leave out passwords and addresses.\"></textarea>" +
        "<div class=\"w-row\"><button class=\"w-btn go\" data-act=\"build\">Build the report</button><span class=\"w-msg\"></span></div>" +
        "<div data-out></div><div class=\"w-note\">The dashboard never sends this itself. You read it first, then paste it into a GitHub issue or save it as a file.</div>";
      var out = el.querySelector("[data-out]"), msg = el.querySelector(".w-msg");
      el.querySelector("[data-act=build]").onclick = function () {
        msg.textContent = "Building...";
        fetch("/api/bugreport/build", {method: "POST", headers: {"Content-Type": "application/json", "X-Conuco": "1"},
          body: JSON.stringify({note: el.querySelector("[data-f=note]").value})}).then(function (r) { return r.json(); }).then(function (j) {
          if (!j.ok) { msg.className = "w-msg w-err"; msg.textContent = j.error || "could not build the report"; return; }
          msg.textContent = "";
          var b = j.data, vc = b.version_check || {}, text = JSON.stringify(b, null, 1);
          var feeds = b.feeds || {}, bad = Object.keys(feeds).filter(function (k) { return feeds[k] !== "ok"; });
          out.innerHTML = "<div class=\"w-grid\"><div class=\"w-box\"><div class=\"w-muted\">Version</div><div class=\"w-big\">" + esc(b.dashboard.version) + "</div><div class=\"w-note\">" + esc(vc.message) + "</div></div>" +
            "<div class=\"w-box\"><div class=\"w-muted\">Feeds that failed</div><div class=\"w-big\">" + bad.length + "</div><div class=\"w-note\">of " + Object.keys(feeds).length + " read this session</div></div>" +
            "<div class=\"w-box\"><div class=\"w-muted\">Error lines</div><div class=\"w-big\">" + (b.log || []).length + "</div><div class=\"w-note\">from the dashboard's own log, scrubbed</div></div></div>" +
            (vc.state === "behind" ? "<div class=\"w-err\">Please update first: only the latest version is supported.</div>" : "") +
            "<details><summary>Read the whole report before you copy or save it</summary><pre style=\"white-space:pre-wrap;max-height:320px;overflow:auto\">" + esc(text) + "</pre></details>" +
            "<div class=\"w-row\">" + (b.issue_new ? "<button class=\"w-btn go\" data-act=\"copy\">Copy the report</button><a class=\"w-btn\" data-act=\"issue\" target=\"_blank\" rel=\"noopener noreferrer\">Open a new GitHub issue</a>" : "") +
            "<a class=\"w-btn" + (b.issue_new ? "" : " go") + "\" data-act=\"save\" download=\"conuco-bug-report-" + esc(b.made.replace(/[:]/g, "")) + ".json\">Save as a file</a></div>" +
            (b.issue_new ? "<div class=\"w-note\">The GitHub link opens an empty New issue form: nothing from this report goes with it. Copy the report, paste it there, edit what you like, then press Submit. You need a GitHub account.</div>" : "");
          var a = out.querySelector("[data-act=save]");
          a.href = URL.createObjectURL(new Blob([text], {type: "application/json"}));
          var gi = out.querySelector("[data-act=issue]");
          if (gi) {
            gi.href = b.issue_new + "?labels=bug";    // empty form: the report leaves this machine only when the user pastes it (GitHub release review, finding 2)
            out.querySelector("[data-act=copy]").onclick = function () {
              var done = function (ok) { msg.className = ok ? "w-msg" : "w-msg w-err"; msg.textContent = ok ? "Copied. Paste it into the GitHub form." : "Could not copy: use Save as a file and attach it."; };
              if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text)   // exactly the scrubbed report shown above, nothing read from the page again (GitHub review r2, finding 1)
                  .then(function () { done(true); }, function () { done(false); }); } else { done(false); }
            };
          }
        }, function () { msg.className = "w-msg w-err"; msg.textContent = "the dashboard did not answer"; });
      };
    }
  });
})();
