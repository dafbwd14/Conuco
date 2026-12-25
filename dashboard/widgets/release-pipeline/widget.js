


(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var lane = function (v) { return v && typeof v === "object" ? v : { commit: v }; };

  ConucoWidgets.register("release-pipeline", {
    render: function (el, data, ctx) {
      var r = data.release || {};
      var lanes = [["dev", lane(r.dev)], ["preprod", lane(r.preprod)], ["prod", lane(r.prod)]];
      var html = ['<div class="rp-banner">' + esc(r.name || "Conuco") + (r.commit ? ' <span class="w-muted">' + esc(String(r.commit).slice(0, 8)) + "</span>" : "") + "</div>", '<div class="rp-lanes">'];
      lanes.forEach(function (l, i) {
        var v = l[1];
        var c = v.commit ? String(v.commit).slice(0, 8) : "none";
        var rel = i > 0 ? r[l[0] + "_vs_" + lanes[i - 1][0]] : null;
        var differs = i > 0 && lanes[i - 1][1].commit && v.commit && lanes[i - 1][1].commit !== v.commit;
        var sameTree = differs && rel && rel.same_dashboard === true;   // 1.71.0: other commits, the very same dashboard
        var behind = differs && !sameTree && (!rel || rel.behind > 0);
        var aheadOnly = differs && !sameTree && rel && rel.behind === 0 && rel.ahead > 0;
        var parts = String(v.commit || "").split(" ");
        html.push('<div class="rp-lane"' + dt({ kind: "Release branch", id: l[0], title: v.version || parts.slice(2).join(" ") || l[0], state: v.commit ? (behind || aheadOnly ? "amber" : "green") : "grey",
          badges: [behind ? "behind " + lanes[i - 1][0] : aheadOnly ? rel.ahead + " ahead of " + lanes[i - 1][0] : (v.commit ? (sameTree ? "same dashboard as " + lanes[i - 1][0] : "in step") : "no commit")],
          facts: [["Branch", l[0]], ["Commit", parts[0]], ["Committed", v.at || parts[1]], ["Version", v.version], ["Next", v.next]], lists: [["Contents", arr(v.contents)]], note: (r.name || "Conuco") + " release pipeline." }) + '><div class="rp-name">' + l[0] + "</div>" +
          '<div class="rp-commit"><span class="w-dot w-' + (v.commit ? (behind || aheadOnly ? "amber" : "green") : "grey") + '"></span>' + esc(c) + "</div>" +
          (v.version ? "<div>" + esc(v.version) + "</div>" : "") + (v.at ? '<div class="w-muted">' + esc(v.at) + "</div>" : "") +
          (arr(v.contents).length ? '<ul class="w-list">' + arr(v.contents).slice(0, 6).map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>" : "") +
          (behind ? '<div class="w-muted">Behind ' + lanes[i - 1][0] + (rel ? " by " + rel.behind : "") + "</div>" : "") +
          (aheadOnly ? '<div class="w-muted">' + rel.ahead + " commit" + (rel.ahead === 1 ? "" : "s") + " not through " + lanes[i - 1][0] + "</div>" : "") +
          (sameTree ? '<div class="w-muted">Same dashboard as ' + lanes[i - 1][0] + "</div>" : "") +
          (v.next ? '<div class="w-muted">Next: ' + esc(v.next) + "</div>" : "") + "</div>" + (i < 2 ? '<div class="rp-arrow">&rarr;</div>' : ""));
      });
      html.push("</div>");
      var sites = arr((data.outsites || {}).sites);
      html.push('<div class="w-sub">Outsites</div>');
      if (!sites.length) html.push('<div class="w-muted">No outsites yet. Ready for future sites such as a second office: heartbeat, version, lag behind prod, lessons to the exchange.</div>');
      else html.push('<table class="w-table"><thead><tr><th>Site</th><th>Heartbeat</th><th>Version</th><th>Lag behind prod</th><th>Lessons out</th></tr></thead><tbody>' +
        sites.map(function (s) {
          var age = (Date.now() - Date.parse(s.heartbeat_at || 0)) / 6e4;
          var st = !s.heartbeat_at ? "grey" : age <= 15 ? "green" : age <= 60 ? "amber" : "red";
          return "<tr" + dt({ kind: "Outsite", title: s.name, state: st, facts: Object.keys(s).filter(function (k) { return s[k] != null && typeof s[k] !== "object"; }).map(function (k) { return [k.replace(/_/g, " "), s[k]]; }) }) + "><td>" + esc(s.name) + '</td><td><span class="w-dot w-' + st + '"></span>' + esc(s.heartbeat_at || "never") + "</td><td>" + esc(s.version) + "</td><td>" + esc(s.lag_commits != null ? s.lag_commits + " commits" : "n/a") + "</td><td>" + esc(s.lessons_out != null ? s.lessons_out : 0) + "</td></tr>";
        }).join("") + "</tbody></table>");
      el.innerHTML = html.join("");
    }
  });
})();
