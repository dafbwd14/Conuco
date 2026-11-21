



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (x) { return typeof x === "number" && isFinite(x) ? x : 0; };
  function tile(n, label, colour, key) { return '<button class="sm-t ' + (n ? colour : "zero") + '" data-lq="' + esc(key) + '"><span class="n">' + esc(n) + '</span><span class="l">' + esc(label) + "</span></button>"; }
  function state(d) {
    var L = d.limits || {}, n = num(d.pending), old = num(d.oldest_days);
    var ex = arr(d.recent_merges).slice(0, 2).map(function (m) { return m && m.exit; });
    var failed2 = ex.length === 2 && ex.every(function (e) { return e !== 0 && e != null; });
    if (n > num(L.stale_count) || old > num(L.stale_days) || failed2) { return "red"; }
    if (n > num(L.warn_count) || old > num(L.warn_days)) { return "amber"; }
    return "green";
  }
  ConucoWidgets.register("lessons-queue", {
    render: function (el, data, ctx) {
      var d = data.lessons_queue;
      if (!d || typeof d !== "object") { el.innerHTML = '<div class="w-muted">The lessons queue is not readable on this machine right now (db/lessons.json on the Brain share).</div>'; return; }
      var st = d.stale ? "grey" : state(d), L = d.limits || {}, cap = (ctx && ctx.compact) ? 3 : 8;
      var dot = function (c) { return ctx && ctx.state ? ctx.state(c) : ""; };
      var words = { red: "Over the limit", amber: "Building up", green: "Under the limit", grey: "Stale reading" }[st];
      var h = '<div class="sm-tiles">' + tile(num(d.pending), "waiting to file", num(d.pending) > num(L.stale_count) ? "red" : "amber", "pending") +
        tile(num(d.over_3_days), "over " + num(L.warn_days) + " days", num(d.oldest_days) > num(L.stale_days) ? "red" : "amber", "age") +
        tile(num(d.candidates), "candidates to vote", "blue", "cands") + "</div>";
      var merges = arr(d.recent_merges), last = merges[0];
      h += '<div class="sm-r" data-lq="alarm" tabindex="0">' + dot(st) + '<span class="tx">' + esc(words) + ": oldest " + esc(num(d.oldest_days)) + " days; shelf at " + esc(d.shelf_highest_lesson || "?") +
        '</span><span class="why">' + (last ? "last merge exit " + esc(last.exit) : "no merge seen") + "</span></div>";
      if (d.stale) { h += '<div class="w-muted">Reading is ' + esc(Math.round(num(d.age_s) / 3600)) + " h old; farm_watch health has not refreshed it.</div>"; }
      var old = arr(d.oldest);
      h += old.slice(0, cap).map(function (o, i) {
        return '<div class="sm-r" data-lq="o' + i + '" tabindex="0">' + dot(num(o.age_days) > num(L.stale_days) ? "red" : num(o.age_days) > num(L.warn_days) ? "amber" : "green") +
          '<span class="id">' + esc(num(o.age_days)) + 'd</span><span class="tx" title="' + esc(o.title || o.file) + '">' + esc(o.title || o.file) + '</span><span class="why">' + esc(o.kind) + "</span></div>";
      }).join("");
      if (ctx && ctx.compact && num(d.pending) > cap) { h += '<a class="sm-more" href="#lessons-queue">Open the lessons queue</a>'; }
      el.innerHTML = h;
      el.onclick = function (ev) {
        var t = ev.target && ev.target.closest ? ev.target.closest("[data-lq]") : null;
        if (!t || !ctx || typeof ctx.detail !== "function") { return; }
        var k = t.getAttribute("data-lq"), by = d.pending_by_kind || {}, ag = d.by_age || {};
        if (k.charAt(0) === "o") {
          var o = old[+k.slice(1)] || {};
          ctx.detail({ kind: "Pending lesson", id: o.file, title: o.title || o.file, state: num(o.age_days) > num(L.stale_days) ? "red" : "amber",
            facts: [["Waiting", num(o.age_days) + " days"], ["Kind", o.kind], ["File", "board/lessons-pending/" + o.file]],
            note: "The daily filing job stages it for the merge; Librarian keeps the shelf." });
          return;
        }
        ctx.detail({ kind: "Lessons queue", id: "lessons-pending", title: words, state: st,
          stats: [[num(d.pending), "waiting"], [num(d.oldest_days) + " d", "oldest"], [num(d.candidates), "candidates"]],
          facts: [["New lessons", by["new"]], ["Occurrence notes", by.occurrence], ["Other notes", by.other],
                  ["Under 1 day", ag.under_1_day], ["1 to 3 days", ag["1_to_3_days"]], ["3 to 7 days", ag["3_to_7_days"]], ["Over 7 days", ag.over_7_days],
                  ["Shelf highest lesson", d.shelf_highest_lesson], ["Last filed", d.last_filed || "never"], ["Read at", d.checked_at]],
          lists: [["Candidates by source", Object.keys(d.candidates_by_source || {}).map(function (s) { return s + ": " + d.candidates_by_source[s]; })],
                  ["Recent merges", merges.map(function (m) { return m.run + " exit " + m.exit; })]],
          note: "Warn over " + num(L.warn_count) + " or " + num(L.warn_days) + " days; red over " + num(L.stale_count) + ", " + num(L.stale_days) + " days, or two failed merges." });
      };
    }
  });
})();
