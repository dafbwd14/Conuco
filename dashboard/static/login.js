
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var setup = false;
  function post(path, body) {
    return fetch(path, {method: "POST", headers: {"Content-Type": "application/json", "X-Conuco": "1"}, body: JSON.stringify(body)})
      .then(function (r) { return r.json(); });
  }
  fetch("/api/auth/state", {cache: "no-store"}).then(function (r) { return r.json(); }).then(function (s) {
    if (s.signed_in) { location.replace("/"); return; }
    if (s.setup_needed) {
      setup = true;
      $("lead").textContent = s.setup_here ? "First run: create the owner account for this dashboard." :
        "This dashboard has no accounts yet. Create the first one on the machine it runs on.";
      $("againrow").hidden = false;
      $("password").setAttribute("autocomplete", "new-password");
      $("go").textContent = "Create owner account";
      $("foot").textContent = "Use at least 12 characters. The password is stored only as a salted hash on this machine.";
      if (!s.setup_here) { $("go").disabled = true; }
    }
  });
  $("f").addEventListener("submit", function (e) {
    e.preventDefault();
    var name = $("name").value.trim().toLowerCase(), pw = $("password").value;
    if (setup && pw !== $("again").value) { $("msg").textContent = "The two passwords differ."; return; }
    $("go").disabled = true;
    post(setup ? "/api/auth/setup" : "/api/auth/login", {name: name, password: pw}).then(function (r) {
      if (r.ok) { location.replace("/"); return; }
      $("msg").textContent = r.error || "Sign-in failed.";
      $("go").disabled = false;
    }, function () { $("msg").textContent = "The dashboard did not answer."; $("go").disabled = false; });
  });
})();
