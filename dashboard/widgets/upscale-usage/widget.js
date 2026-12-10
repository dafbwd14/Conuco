



(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var num = function (n) { var s = String(Math.round(+n || 0)), o = "", i = s.length; while (i > 3) { o = "," + s.slice(i - 3, i) + o; i -= 3; } return s.slice(0, i) + o; };

  ConucoWidgets.register("upscale-usage", {
    render: function (el, data) {
      var u = data.upscale;
      if (!u) { el.innerHTML = "<div class=\"w-muted\">No upscaling log on this machine yet.</div>"; return; }
      var h = "<div class=\"w-grid\">" + [["Prompts upscaled", num(u.prompts)], ["Raw tokens", num(u.raw_tokens)], ["Upscaled tokens", num(u.upscaled_tokens)],
        ["Upscaled per raw", u.ratio == null ? "-" : u.ratio + "x"],
        ["Send clicks", num(u.sent) + (u.send_rate == null ? "" : " (" + Math.round(u.send_rate * 100) + "%)")], ["Edited before sending", num(u.edited)]].map(function (t) {
        return "<div class=\"w-box\"><div class=\"w-muted\">" + esc(t[0]) + "</div><div class=\"w-big\">" + esc(t[1]) + "</div></div>";
      }).join("") + "</div>";
      var r = arr(u.recent);

      var rows = r.slice(0, 40).map(function (x) { return [String(x.at || "").replace("T", " ").slice(5, 16), x.site, x.model, num(x.raw_tokens), num(x.upscaled_tokens), x.model_tokens ? num(x.model_tokens) : "-", x.sent ? x.sent + (x.edited ? ", edited" : "") : "not sent"]; });
      h += r.length ? "<div class=\"w-muted\" style=\"margin-top:8px;cursor:pointer\" tabindex=\"0\" data-dt=\"" + esc(JSON.stringify({ kind: "Upscaling", title: "Recent upscaled prompts", table: { head: ["When", "Site", "Model", "Raw", "Upscaled", "Model count", "Sent"], rows: rows }, note: "The prompt text is never logged." })) +
        "\">Latest " + esc(String(r[0].at || "").replace("T", " ").slice(5, 16)) + " on " + esc(r[0].site || "") + ". <u>See the " + rows.length + " most recent</u></div>"
        : "<div class=\"w-muted\" style=\"margin-top:6px\">No prompt has been upscaled yet. Use the box on the Handoffs page.</div>";
      h += "<div class=\"w-note\">Counts are an estimate: " + esc(u.measure || "4 characters a token") + ". The prompt text is never logged.</div>";
      el.innerHTML = h;
    }
  });
})();
