








(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var dt = function (o) { return ' data-dt="' + esc(JSON.stringify(o)) + '"'; };   // opens the shared details panel
  var money = function (v) { return v == null || isNaN(+v) ? "n/a" : (+v).toLocaleString("en-US", { style: "currency", currency: "USD" }); };
  var qtyf = function (v) { return v == null ? "" : (+v).toLocaleString("en-US", { maximumFractionDigits: 4 }); };
  var pctf = function (v, d) { return v == null || isNaN(+v) ? "n/a" : (+v).toFixed(d == null ? 1 : d) + "%"; };
  var chg = function (v) { return v == null || isNaN(+v) ? "n/a" : (+v > 0 ? "+" : "") + (+v).toFixed(2) + "%"; };
  var UI = { view: "inv", open: {}, full: false };   // 1.14.2: opens as a summary card; click for all the data (Owner 13:00 ET)

  function spark(points, w, h) {
    if (!points || points.length < 2) { return ""; }
    var ys = points.map(function (p) { return +p[1] || 0; }), min = Math.min.apply(null, ys), max = Math.max.apply(null, ys), span = max - min || 1;
    var d = points.map(function (p, i) { return (i ? "L" : "M") + (i * (w - 4) / (points.length - 1) + 2).toFixed(1) + " " + (h - 2 - ((+p[1] || 0) - min) / span * (h - 4)).toFixed(1); }).join(" ");
    return '<svg class="iv-spark" viewBox="0 0 ' + w + " " + h + '" width="' + w + '" height="' + h + '"><path d="' + d + '"/></svg>';
  }
  function history(h, sym) {
    return arr(h.history).map(function (s) { return [s.date, sym ? (s.by_symbol || {})[sym] : s.total]; }).filter(function (p) { return p[1] != null; });
  }
  function srcBadge(r) {
    if (r.price_source === "live") { return '<span class="iv-src live" title="Live quote ' + esc(r.quote_at || "") + '">live</span>'; }
    return '<span class="iv-src" title="' + (r.no_public_quote ? "No public quote; CSV price kept until the next drop" : "CSV price (no fresh quote)") + '">' + (r.no_public_quote ? "CSV, no quote" : "CSV") + "</span>";
  }

  function header(h) {
    var c = h.concentration || {}, lc = c.largest_company, hist = history(h);
    var moved = h.total_csv && h.total ? h.total - h.total_csv : 0;
    var dropAge = /^\d{4}-\d{2}-\d{2}/.test(String(h.as_of || "")) ? Math.floor((Date.now() - new Date(String(h.as_of).slice(0, 10) + "T12:00:00").getTime()) / 86400000) : 0;
    var old = dropAge > 14 ? '<div class="w-msg">The holdings file is from ' + esc(String(h.as_of).slice(0, 10)) + ", " + dropAge + " days ago. Prices are current; what is held is not, until a new file is dropped.</div>" : "";   // 1.65.0
    return old + '<div class="iv-top"><div class="iv-total"><div class="iv-tl">Portfolio total</div><div class="iv-tv">' + money(h.total) + "</div>" +
      '<div class="iv-td">' + esc(h.symbols) + " investments across " + arr(h.accounts).length + " accounts · drop " + esc(h.as_of || "") +
      (moved ? ' · <span class="' + (moved >= 0 ? "iv-up" : "iv-down") + '">' + (moved >= 0 ? "+" : "") + money(moved) + "</span> since the CSV" : "") + "</div>" +
      (hist.length > 1 ? '<div class="iv-hist">' + spark(hist, 180, 34) + '<span class="w-muted">' + hist.length + " drops</span></div>" : "") + "</div>" +
      '<div class="iv-conc">' +
        '<div class="iv-c"' + dt({ kind: "Concentration", title: "Top 2 holdings", stats: [[pctf(c.top2_pct), "of the portfolio"]], lists: [["Holdings", arr(c.top2)]] }) + '><b>' + pctf(c.top2_pct) + "</b><span>top 2 holdings (" + arr(c.top2).map(esc).join(" + ") + ")</span><i style=\"width:" + Math.min(100, +c.top2_pct || 0) + '%"></i></div>' +
        (lc ? '<div class="iv-c"' + dt({ kind: "Concentration", title: "Largest single company", stats: [[pctf(lc.pct), "of the portfolio"]], facts: [["Company", lc.name], ["Symbol", lc.symbol]] }) + '><b>' + pctf(lc.pct) + "</b><span>largest single company (" + esc(lc.symbol) + ")</span><i style=\"width:" + Math.min(100, +lc.pct || 0) + '%"></i></div>' : "") +
        arr(h.groups).map(function (g) { return '<div class="iv-c iv-g"' + dt({ kind: "Exposure group", title: g.name, stats: [[money(g.value), "combined"], [pctf(g.pct), "of the portfolio"]], lists: [["Holdings with the same exposure", arr(g.members)]] }) + '><b>' + pctf(g.pct) + "</b><span>" + esc(g.name) + " · " + money(g.value) + " (" + arr(g.members).map(esc).join(" + ") + ")</span><i style=\"width:" + Math.min(100, +g.pct || 0) + '%"></i></div>'; }).join("") +
      "</div></div>";
  }
  function flags(h) {
    var f = arr(h.flags);
    return f.length ? '<div class="iv-flags">' + f.map(function (x) { return '<div class="iv-flag ' + esc(x.kind) + '">&#9888; ' + esc(x.text) + "</div>"; }).join("") + "</div>" : "";
  }
  function byInvestment(h) {
    var rows = arr(h.rows);
    return '<table class="w-table iv-table"><thead><tr><th>#</th><th>Symbol</th><th>Name</th><th>Asset class</th><th class="n">Total qty</th><th class="n">Price</th><th class="n">Market value</th><th class="n">% of portfolio</th><th>Accounts</th><th>As of</th></tr></thead><tbody>' +
      rows.map(function (r) {
        var open = UI.open[r.symbol], multi = arr(r.accounts).length > 1, hist = history(h, r.symbol);
        var main = '<tr class="iv-row' + (open ? " open" : "") + '" data-sym="' + esc(r.symbol) + '"><td class="w-muted">' + r.rank + '</td><td><span class="iv-car">' + (open ? "&#9662;" : "&#9656;") + "</span><b>" + esc(r.symbol) + "</b>" +
          arr(r.groups).map(function (g) { return ' <span class="iv-gtag">' + esc(g) + "</span>"; }).join("") + "</td><td>" + esc(r.name) + "</td><td>" + esc(r.asset_class) + '</td><td class="n">' + qtyf(r.qty) + '</td><td class="n">' + money(r.price) + " " + srcBadge(r) +
          (r.price_conflict ? ' <span class="iv-warn" title="' + esc("Same fund, two prices in the CSV: " + arr(r.csv_prices).join(" vs ")) + '">&#9888; 2 prices</span>' : "") +
          '</td><td class="n"><b>' + money(r.value) + '</b></td><td class="n"><span class="iv-pbar"><i style="width:' + Math.min(100, +r.pct || 0) + '%"></i></span>' + pctf(r.pct) + "</td><td>" + arr(r.accounts).map(function (a) { return esc(a.account); }).join(", ") + '</td><td class="w-muted">' + esc(r.as_of) + "</td></tr>";
        if (!open) { return main; }
        return main + '<tr class="iv-sub"><td></td><td colspan="9"><div class="iv-subbox"><table class="w-table"><thead><tr><th>Account</th><th class="n">Qty</th><th class="n">CSV price</th><th class="n">Value now</th><th class="n">CSV value</th><th>As of</th><th>Note</th></tr></thead><tbody>' +
          arr(r.accounts).map(function (a) { return "<tr><td>" + esc(a.account) + '</td><td class="n">' + qtyf(a.qty) + '</td><td class="n">' + money(a.csv_price) + '</td><td class="n">' + money(a.value) + '</td><td class="n">' + money(a.csv_value) + '</td><td class="w-muted">' + esc(a.as_of) + '</td><td class="w-muted">' + esc(a.note) + "</td></tr>"; }).join("") +
          "</tbody></table>" + (hist.length > 1 ? '<div class="iv-hist">' + spark(hist, 220, 36) + '<span class="w-muted">value at each drop</span></div>' : '<div class="w-muted iv-hnote">Value over time builds as new CSV drops arrive.</div>') +
          (multi ? "" : "") + "</div></td></tr>";
      }).join("") + '</tbody><tfoot><tr><td></td><td colspan="5"><b>Total</b></td><td class="n"><b>' + money(h.total) + '</b></td><td class="n">100%</td><td colspan="2"></td></tr></tfoot></table>';
  }
  function byAccount(h) {
    return '<div class="iv-accts">' + arr(h.accounts).map(function (a) {
      var v = a.vested;
      return '<div class="iv-acct"><div class="iv-ah"><b>' + esc(a.account) + '</b><span class="iv-av">' + money(a.value) + '</span><span class="w-muted">' + pctf(a.pct) + "</span></div>" +
        (v ? '<div class="iv-vest"><span>Vested ' + money(v.vested) + " of " + money(v.of) + " (" + pctf(100 * v.vested / v.of, 0) + ')</span><span class="iv-vbar"><i style="width:' + Math.min(100, 100 * v.vested / v.of) + '%"></i></span></div>' : "") +
        '<table class="w-table"><tbody>' + arr(a.holdings).map(function (x) { return "<tr><td><b>" + esc(x.symbol) + '</b> <span class="w-muted">' + esc(x.name) + '</span></td><td class="w-muted">' + esc(x.asset_class) + '</td><td class="n">' + qtyf(x.qty) + '</td><td class="n">' + money(x.value) + "</td></tr>"; }).join("") +
        '</tbody></table><div class="w-muted iv-asof">as of ' + esc(a.as_of) + "</div></div>";
    }).join("") + "</div>";
  }
  function byClass(h) {
    var rows = arr(h.rows);
    return '<div class="iv-classes">' + arr(h.classes).map(function (c) {
      return '<div class="iv-cls"><div class="iv-ch"><b>' + esc(c.asset_class) + '</b><span>' + money(c.value) + '</span><span class="w-muted">' + pctf(c.pct) + '</span></div><span class="iv-pbar wide"><i style="width:' + Math.min(100, +c.pct || 0) + '%"></i></span>' +
        '<div class="iv-cm">' + arr(c.symbols).map(function (s) { var r = rows.filter(function (x) { return x.symbol === s; })[0] || {}; return '<span class="iv-chip">' + esc(s) + " " + pctf(r.pct) + "</span>"; }).join("") + "</div></div>";
    }).join("") + "</div>";
  }
  function watch(h) {
    var W = arr(h.watch);
    return '<div class="w-sub">Watchlist</div><table class="w-table"><thead><tr><th>Watch</th><th class="n">Price</th><th class="n">Day</th><th class="n">Week</th><th>Quote time</th><th>News and earnings</th></tr></thead><tbody>' +
      W.map(function (w) {
        var cls = w.chg_day_pct == null ? "" : +w.chg_day_pct >= 0 ? "iv-up" : "iv-down";
        return "<tr" + dt({ kind: "Watch", id: w.symbol, title: w.name, stats: [[w.price != null ? w.price : "n/a", "price"], [chg(w.chg_day_pct), "day"], [chg(w.chg_week_pct), "week"]], facts: [["Quote time", w.at], ["Note", w.note || w.error]] }) +
          "><td><b>" + esc(w.symbol) + '</b> <span class="w-muted">' + esc(w.name) + '</span></td><td class="n">' + (w.price != null ? (+w.price).toLocaleString("en-US", { maximumFractionDigits: 2 }) : "n/a") + '</td><td class="n ' + cls + '">' + chg(w.chg_day_pct) + '</td><td class="n">' + chg(w.chg_week_pct) +
          '</td><td class="w-muted">' + esc(w.at || "") + '</td><td class="w-muted">' + esc(w.note || (w.error ? "quote unavailable" : "no feed yet")) + "</td></tr>";
      }).join("") + "</tbody></table>";
  }

  function draw(el, h) {
    var VIEWS = [["inv", "By Investment"], ["acct", "By Account"], ["cls", "By Asset Class"]];
    if (!UI.full && arr(h.rows).length) {
      var nf = arr(h.flags).length;
      el.innerHTML = '<button type="button" class="iv-summary" data-full="1">' + header(h) +
        '<span class="iv-more">' + (nf ? '<span class="iv-flagn">' + nf + " price check" + (nf === 1 ? "" : "s") + "</span>" : "") +
        "View all holdings, accounts and watchlist ›</span></button>";
      if (el.nodeType === 1) { var sb = el.querySelector(".iv-summary"); if (sb) { sb.onclick = function () { UI.full = true; draw(el, h); }; } }
      return;
    }
    el.innerHTML = '<div class="iv-note">Internal. Watch-only research, not advice. No broker logins; holdings stay on this machine.' +
      (arr(h.rows).length ? ' <button type="button" class="iv-back">‹ Back to summary</button>' : "") + "</div>" +
      (arr(h.rows).length ? header(h) + flags(h) +
        '<div class="iv-tabs">' + VIEWS.map(function (v) { return '<button class="iv-tab' + (UI.view === v[0] ? " on" : "") + '" data-v="' + v[0] + '">' + v[1] + "</button>"; }).join("") +
        '<span class="w-muted iv-q">Prices: ' + (h.quotes_at ? "live quotes " + esc(String(h.quotes_at).slice(11, 16)) + ", " : "") + "CSV for funds with no public quote</span></div>" +
        '<div class="iv-view">' + (UI.view === "acct" ? byAccount(h) : UI.view === "cls" ? byClass(h) : byInvestment(h)) + "</div>"
        : '<div class="w-empty">No holdings CSV in the drop folder yet: ' + esc(h.drop || "DataDrive/investments/drop") + " (holdings_YYYY-MM-DD.csv).</div>") +
      watch(h) +
      '<div class="w-foot">Source: ' + esc(h.latest_file || "no drop yet") + " in " + esc(h.drop || "") + ". Each new CSV drop adds a dated snapshot. TRADE LINE: research only; Owner alone trades.</div>";
    if (el.nodeType !== 1) { return; }
    var bk = el.querySelector(".iv-back"); if (bk) { bk.onclick = function () { UI.full = false; draw(el, h); }; }
    Array.prototype.forEach.call(el.querySelectorAll(".iv-tab"), function (b) { b.onclick = function () { UI.view = b.getAttribute("data-v"); draw(el, h); }; });
    Array.prototype.forEach.call(el.querySelectorAll(".iv-row"), function (r) {
      r.onclick = function () { var s = r.getAttribute("data-sym"); UI.open[s] = !UI.open[s]; draw(el, h); };
    });
  }

  ConucoWidgets.register("investments", {
    render: function (el, data, ctx) { draw(el, data.holdings || {}); }
  });
})();
