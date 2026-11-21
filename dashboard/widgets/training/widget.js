
(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var F = function (o, k) { if (!o) return undefined; if (k in o) return o[k]; var l = k.toLowerCase(); for (var x in o) if (x.toLowerCase() === l) return o[x]; return undefined; };

  ConucoWidgets.register("training", {
    render: function (el, data, ctx) {
      var t = data.training || {};
      var run = F(t, "latest") || F(t, "run") || t;
      var plan = F(t, "plan") || {};
      var field = function (label, v) { return v == null || v === "" ? "" : "<tr><th>" + label + "</th><td>" + esc(v) + "</td></tr>"; };
      var result = String(F(run, "result") || F(run, "status") || "").toUpperCase();
      var state = /PASS|KEPT|OK/.test(result) ? "green" : /PARTIAL|RUNNING/.test(result) ? "amber" : /FAIL/.test(result) ? "red" : "grey";
      var issues = F(run, "issues") || F(run, "failures") || [];
      if (!Array.isArray(issues)) issues = [issues];
      var report = F(run, "report") || F(run, "text") || "";
      el.innerHTML =
        '<div class="tr-head"' + dt({ kind: "Training run", id: F(run, "id") || F(run, "run_dir"), title: "Training run " + (F(run, "id") || F(run, "run_dir") || ""), state: state, badges: [result || "no result yet"],
          facts: Object.keys(run || {}).filter(function (k) { var v = run[k]; return v != null && v !== "" && typeof v !== "object" && k !== "report" && k !== "text"; }).map(function (k) { return [k.replace(/_/g, " "), run[k]]; })
            .concat(Object.keys(plan || {}).filter(function (k) { return plan[k] != null && typeof plan[k] !== "object"; }).map(function (k) { return ["plan: " + k.replace(/_/g, " "), plan[k]]; })),
          lists: [["Issues found", issues.filter(Boolean)]], text: [["Run report", typeof report === "string" ? report.slice(0, 12000) : ""]], note: "View only. Never starts, stops or changes a run." }) + '><span class="w-dot w-' + state + '"></span><b>' + esc(F(run, "id") || F(run, "run_dir") || "Latest run") + "</b> " + esc(result || "no result yet") + "</div>" +
        '<table class="w-kv">' +
        field("Model", F(run, "model")) + field("Started", F(run, "started")) + field("Ended", F(run, "ended")) +
        field("Eval score", F(run, "eval") != null ? F(run, "eval") : F(run, "score")) + field("Baseline", F(run, "baseline")) +
        field("Loss", F(run, "loss")) + field("Val loss", F(run, "val_loss")) + field("Peak memory GB", F(run, "peak_gb")) +
        field("Time remaining", F(run, "remaining")) + field("Next window", F(plan, "window") || "01:00 to 06:00 ET") +
        "</table>" +
        (issues.filter(Boolean).length ? '<div class="w-sub">Issues found</div><ul class="w-list">' + issues.filter(Boolean).map(function (i) { return "<li" + dt({ kind: "Training issue", title: String(i), facts: [["Run", F(run, "id") || F(run, "run_dir")], ["Result", result]] }) + ">" + esc(i) + "</li>"; }).join("") + "</ul>" : "") +
        (report && typeof report === "string" ? '<details class="w-details"><summary>Run report</summary><pre class="w-pre">' + esc(report.slice(0, 4000)) + "</pre></details>" : "") +
        '<div class="w-foot">View only. This panel never starts, stops or changes a training run.</div>';
    }
  });
})();
