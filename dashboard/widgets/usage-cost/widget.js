



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var PAL = ["#7cc46b", "#e0b45a", "#8a5a3b", "#4fbf6a", "#e5a13a", "#9fb19f", "#e05a4f", "#6b776b"];

  function donut(models) {
    var keys = Object.keys(models || {});
    var total = keys.reduce(function (s, k) { return s + (+models[k] || 0); }, 0) || 1;
    var a = 0, segs = [];
    keys.forEach(function (k, i) {
      var f = (+models[k] || 0) / total, a2 = a + f * 2 * Math.PI;
      var x1 = 40 + 30 * Math.sin(a), y1 = 40 - 30 * Math.cos(a), x2 = 40 + 30 * Math.sin(a2), y2 = 40 - 30 * Math.cos(a2);
      if (f >= 0.999) segs.push('<circle cx="40" cy="40" r="30" fill="none" stroke="' + PAL[i % PAL.length] + '" stroke-width="12"/>');
      else segs.push('<path d="M' + x1 + " " + y1 + " A30 30 0 " + (f > 0.5 ? 1 : 0) + " 1 " + x2 + " " + y2 + '" fill="none" stroke="' + PAL[i % PAL.length] + '" stroke-width="12"/>');
      a = a2;
    });
    var legend = keys.map(function (k, i) { return '<div><span class="uc-sw" style="background:' + PAL[i % PAL.length] + '"></span>' + esc(k) + " " + Math.round(100 * (+models[k] || 0) / total) + "%</div>"; }).join("");
    return '<svg viewBox="0 0 80 80" class="uc-donut">' + segs.join("") + "</svg><div class=\"uc-legend\">" + legend + "</div>";
  }

  ConucoWidgets.register("usage-cost", {
    render: function (el, data, ctx) {
      var u = data.usage || null;
      var o = data.ollama || {};
      var html = [];
      if (ctx && ctx.compact) {
        var wk = arr(u && u.weekly), cur = wk[wk.length - 1] || {}, prev = wk[wk.length - 2] || {};
        var sum = function (w) { return Object.keys(w.by_service || {}).reduce(function (t, k) { return t + (+w.by_service[k] || 0); }, 0); };
        var now = sum(cur), was = sum(prev), delta = was ? Math.round(100 * (now - was) / was) : null;
        var under = arr(u && u.apps).filter(function (a) { return a.plan_pct != null && +a.plan_pct < 33; });
        var runningC = arr(o.running || (o.ps && o.ps.models) || []).length;
        var t = function (n, l, c, spec) { return '<div class="sm-t ' + (n === 0 || n === "0" ? "zero" : c) + '"' + (spec ? dt(spec) + ' tabindex="0"' : "") + '><span class="n">' + esc(n) + '</span><span class="l">' + esc(l) + "</span></div>"; };
        var wkSpec = { kind: "Usage", title: "Weekly burn by service", table: { head: ["Week", "Units", "Local share"], rows: wk.map(function (w) { return [w.week, sum(w), Math.round(100 * (+w.local_share || 0)) + "%"]; }) } };
        var h = '<div class="sm-tiles">' + t(u ? Math.round(now) : "n/a", "units this week" + (cur.week ? " (" + cur.week + ")" : ""), "blue", wkSpec) +
          t(delta == null ? "n/a" : (delta > 0 ? "+" : "") + delta + "%", "vs last week", delta != null && delta > 25 ? "amber" : "green", wkSpec) +
          t(cur.local_share == null ? "n/a" : Math.round(100 * cur.local_share) + "%", "local share", "green", wkSpec) +
          t(under.length, "apps under a third of plan", "amber", under.length ? { kind: "Usage", title: "Apps under a third of their plan", table: { head: ["App", "Plan", "Used"], rows: under.map(function (a) { return [a.app, a.plan || "", Math.round(a.plan_pct) + "%"]; }) } } : null) +
          t(runningC, "local models loaded", "green") + "</div>";
        el.innerHTML = h + (u ? "" : '<div class="w-note">Usage roll-up not available yet.</div>'); return;
      }
      if (!u) {
        html.push('<div class="w-empty">Usage roll-up not available yet (per-card model and effort log). Local model tiles below are live.</div>');
      } else {
        html.push('<div class="uc-apps">');
        arr(u.apps).forEach(function (a) {
          var pct = a.plan_pct == null ? null : +a.plan_pct;
          var verdict = pct != null && pct < 33 ? '<div class="uc-verdict">Under a third of allowance: review plan</div>' : "";
          html.push('<div class="uc-app"' + dt({ kind: "App usage", title: a.app, badges: [a.plan].filter(Boolean), stats: [[pct == null ? "n/a" : Math.round(pct) + "%", "of plan this month"]],
            table: { title: "Model mix", head: ["Model", "Share"], rows: Object.keys(a.models || {}).map(function (k) { return [k, a.models[k] + "%"]; }) } }) + '><div class="uc-name">' + esc(a.app) + (a.plan ? ' <span class="w-muted">' + esc(a.plan) + "</span>" : "") + "</div>" +
            donut(a.models) +
            (pct != null ? '<div class="uc-gauge"><div class="uc-fill" style="width:' + Math.min(100, pct) + '%"></div></div><div class="w-muted">' + Math.round(pct) + "% of plan this month</div>" : '<div class="w-muted">Plan limit not exposed</div>') +
            verdict + "</div>");
        });
        html.push("</div>");
        var weeks = arr(u.weekly);
        if (weeks.length) {
          var svcs = {}; weeks.forEach(function (w) { Object.keys(w.by_service || {}).forEach(function (s) { svcs[s] = 1; }); });
          var sv = Object.keys(svcs);
          var max = Math.max.apply(null, weeks.map(function (w) { return sv.reduce(function (s, k) { return s + (+((w.by_service || {})[k]) || 0); }, 0); }).concat([1]));
          var bw = 600 / weeks.length;
          var bars = weeks.map(function (w, i) {
            var y = 160, out = "";
            sv.forEach(function (k, j) { var h = 140 * (+((w.by_service || {})[k]) || 0) / max; y -= h; out += '<rect x="' + (i * bw + 8) + '" y="' + y + '" width="' + (bw - 16) + '" height="' + h + '" fill="' + PAL[j % PAL.length] + '"/>'; });
            return out + '<text x="' + (i * bw + bw / 2) + '" y="176" text-anchor="middle" class="uc-axis">' + esc(w.week) + "</text>";
          }).join("");
          var line = weeks.map(function (w, i) { return (i ? "L" : "M") + (i * bw + bw / 2) + " " + (160 - 140 * (+w.local_share || 0)); }).join(" ");
          html.push('<div class="uc-sub">Weekly burn by service, local share line</div><svg viewBox="0 0 600 180" class="uc-burn">' + bars +
            '<path d="' + line + '" fill="none" stroke="#e8efe6" stroke-width="2" stroke-dasharray="4 3"/></svg>' +
            '<div class="uc-legend uc-row">' + sv.map(function (k, j) { return '<span><span class="uc-sw" style="background:' + PAL[j % PAL.length] + '"></span>' + esc(k) + "</span>"; }).join(" ") + "</div>");
        }
        var cpc = arr(u.cost_per_card);
        if (cpc.length) {
          html.push('<div class="uc-sub">Cost per card</div><table class="w-table"><thead><tr><th>Card type</th><th>Who</th><th>Cost</th></tr></thead><tbody>' +
            cpc.map(function (r) { return "<tr" + dt({ kind: "Cost per card", title: r.type, facts: Object.keys(r).map(function (k) { return [k, r[k]]; }) }) + "><td>" + esc(r.type) + "</td><td>" + esc(r.who) + "</td><td>" + esc(r.cost) + "</td></tr>"; }).join("") + "</tbody></table>");
        }
      }
      var loc = (u && u["local"]) || {};
      var models = arr(o.models || (o.tags && o.tags.models) || []).map(function (m) { return m.name || m.model; });
      var running = arr(o.running || (o.ps && o.ps.models) || []).map(function (m) { return m.name || m.model; });
      var tile = function (label, key, match) {
        var l = loc[key] || {};
        var has = models.some(function (n) { return n && n.toLowerCase().indexOf(match) >= 0; });
        var on = running.some(function (n) { return n && n.toLowerCase().indexOf(match) >= 0; });
        return '<div class="uc-local"' + dt({ kind: "Local model", title: label, state: on ? "green" : has ? "amber" : "grey", badges: [on ? "loaded" : has ? "installed, not loaded" : "not seen"],
          facts: [["Tokens/s", l.tps], ["Jobs", l.jobs], ["Taken off paid models", l.offload], ["Installed models", models.filter(function (n) { return n && n.toLowerCase().indexOf(match) >= 0; }).join(", ")], ["Running", running.filter(function (n) { return n && n.toLowerCase().indexOf(match) >= 0; }).join(", ")]] }) + '><div class="uc-name"><span class="w-dot w-' + (on ? "green" : has ? "amber" : "grey") + '"></span>' + label + "</div>" +
          '<div class="w-muted">' + (on ? "loaded" : has ? "installed, not loaded" : "not seen") + "</div>" +
          "<div>Tokens/s: " + esc(l.tps != null ? l.tps : "n/a") + "</div><div>Jobs: " + esc(l.jobs != null ? l.jobs : "n/a") + "</div>" +
          "<div>Taken off paid models: " + esc(l.offload != null ? l.offload : "n/a") + "</div></div>";
      };
      html.push('<div class="uc-locals">' + tile("Alpha", "alpha", "gpt-oss") + tile("Beta", "beta", "beta") + "</div>");
      el.innerHTML = html.join("");
    }
  });
})();
