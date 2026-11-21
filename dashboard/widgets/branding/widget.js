

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var all = function (el, sel) { return el && el.querySelectorAll ? Array.prototype.slice.call(el.querySelectorAll(sel)) : []; };
  ConucoWidgets.register("branding", {
    render: function (el, data, ctx) {
      var b = data.branding;
      if (!b) { el.innerHTML = "<div class=\"w-muted\">Branding is set on the admin site.</div>"; return; }
      if (el.__ready) { return; }
      el.__ready = true;
      el.innerHTML = ["name", "sub", "title"].map(function (k) { return "<label><span>" + esc({name: "Name on the header", sub: "Line under the name", title: "Browser tab title"}[k]) + "</span><input data-k=\"" + k + "\" maxlength=\"40\" value=\"" + esc(b.brand[k]) + "\"></label>"; }).join("") +
        "<div class=\"w-row\"><button class=\"w-btn go\" data-act=\"save\">Save branding</button><span class=\"w-msg\"></span></div><div class=\"w-note\">" + esc(b.rules) + " File: " + esc(b.file) + ".</div>";
      el.querySelector("[data-act=save]").onclick = function () {
        var body = {}, msg = el.querySelector(".w-msg");
        all(el, "[data-k]").forEach(function (i) { body[i.getAttribute("data-k")] = i.value; });
        ctx.submit("branding-save", body).then(function (r) { msg.className = "w-msg " + (r.ok && r.saved ? "w-ok" : "w-err"); msg.textContent = r.ok && r.saved ? "Saved; reload to see the header." : (arr(r.problems).join("; ") || r.error); });
      };
    }
  });
})();
