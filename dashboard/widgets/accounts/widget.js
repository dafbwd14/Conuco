

(function () {
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  function call(method, body) {
    var opt = {method: method, cache: "no-store", headers: {}};
    if (method === "POST") { opt.headers["Content-Type"] = "application/json"; opt.headers["X-Conuco"] = "1"; opt.body = JSON.stringify(body); }
    return fetch("/api/auth/accounts", opt).then(function (r) { return r.json(); });
  }
  ConucoWidgets.register("accounts", {
    render: function (el, data, ctx) {
      if (el.__ready) { return; }
      el.__ready = true;
      function draw(j) {
        if (!j.ok) { el.innerHTML = "<div class=\"w-muted\">" + esc(j.error || "Accounts are not available here.") + "</div>"; return; }
        var a = j.data.accounts || [], by = {owner: 0, admin: 0, viewer: 0};
        a.forEach(function (x) { by[x.role] = (by[x.role] || 0) + 1; });
        var h = "<div class=\"w-grid\">" + ["owner", "admin", "viewer"].map(function (r) {
          return "<div class=\"w-box\" data-role=\"" + r + "\" style=\"cursor:pointer\"><div class=\"w-muted\">" + r + "</div><div class=\"w-big\">" + (by[r] || 0) + "</div></div>"; }).join("") + "</div>";
        h += "<div class=\"w-sub\">Add an account</div><div class=\"w-row\"><input data-f=\"name\" placeholder=\"name\" size=\"14\" autocomplete=\"off\"> " +
          "<input data-f=\"pw1\" type=\"password\" placeholder=\"password (" + esc(j.data.min_password || 12) + "+ characters)\" size=\"24\" autocomplete=\"new-password\"> " +
          "<select data-f=\"role\"><option>viewer</option><option>admin</option><option>owner</option></select> <button class=\"w-btn go\" data-act=\"add\">Add</button></div>" +
          "<div class=\"w-row\"><input data-f=\"rname\" placeholder=\"name\" size=\"14\"> <input data-f=\"pw2\" type=\"password\" placeholder=\"new password\" size=\"24\" autocomplete=\"new-password\"> " +
          "<button class=\"w-btn\" data-act=\"password\">Reset password</button> <button class=\"w-btn\" data-act=\"remove\">Remove</button></div>" +
          "<div class=\"w-msg\"></div><div class=\"w-note\">Viewers can read only; admins can change settings; only an owner manages accounts. A reset or removal signs that account out.</div>";
        el.innerHTML = h;
        Array.prototype.forEach.call(el.querySelectorAll("[data-role]"), function (b) {
          b.onclick = function () {
            var r = b.getAttribute("data-role"), rows = a.filter(function (x) { return x.role === r; });
            if (ctx.detail) { ctx.detail({kind: "Accounts", title: rows.length + " " + r + " account" + (rows.length === 1 ? "" : "s"),
              table: {head: ["Name", "Since"], rows: rows.map(function (x) { return [x.name, String(x.created || "").slice(0, 10)]; })},
              note: rows.length ? "" : "No " + r + " accounts."}); }
          };
        });
        var f = function (k) { return (el.querySelector("[data-f=" + k + "]") || {}).value || ""; };
        var msg = el.querySelector(".w-msg");
        function act(body) { call("POST", body).then(function (r) { if (r.ok) { el.__ready = false; draw({ok: true, data: {accounts: r.data.accounts, min_password: j.data.min_password}}); el.__ready = true; el.querySelector(".w-msg").className = "w-msg w-ok"; el.querySelector(".w-msg").textContent = "Done."; } else { msg.className = "w-msg w-err"; msg.textContent = r.error; } }); }
        el.querySelector("[data-act=add]").onclick = function () { var pw1 = f("pw1"); act({action: "add", name: f("name"), password: pw1, role: f("role")}); };
        el.querySelector("[data-act=password]").onclick = function () { var pw2 = f("pw2"); act({action: "password", name: f("rname"), password: pw2}); };
        el.querySelector("[data-act=remove]").onclick = function () { act({action: "remove", name: f("rname")}); };
      }
      call("GET").then(draw, function () { draw({ok: false}); });
    }
  });
})();
