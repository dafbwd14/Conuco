





"use strict";
var SHELL = "conuco-shell-1.72.1";
var PRECACHE = ["/", "/static/tokens.css", "/static/app.css", "/static/design.css", "/static/app.js", "/static/logo-mark.svg",
  "/static/logo-trunk.svg", "/static/brain-tree-light.webp", "/static/favicon.svg", "/static/icon-192.png", "/static/apple-touch-icon.png",
  "/manifest.webmanifest"];
var OFFLINE = "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" " +
  "content=\"width=device-width,initial-scale=1\"><title>Conuco: offline</title><style>body{margin:0;min-height:100vh;" +
  "display:flex;align-items:center;justify-content:center;background:#0A0D18;color:#E8EAF2;font:16px -apple-system," +
  "system-ui,sans-serif;text-align:center;padding:24px}b{color:#E8EAF2}</style></head><body><div><p><b>Conuco is not " +
  "reachable.</b></p><p>Check that the VPN app is connected to your Conuco network, then pull down to retry.</p>" +
  "</div></body></html>";

self.addEventListener("install", function (event) {
  event.waitUntil(caches.open(SHELL).then(function (cache) {

    return Promise.all(PRECACHE.map(function (url) {
      return fetch(url, {cache: "no-store"}).then(function (r) { return r.ok ? cache.put(url, r) : null; })
        .catch(function () { return null; });
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (event) {
  event.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf("conuco-shell-") === 0 && k !== SHELL; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function shellPath(url) {
  return url.pathname === "/" || url.pathname === "/index.html" || url.pathname === "/manifest.webmanifest" ||
    /^\/(static|widgets)\/[A-Za-z0-9_.\/-]+$/.test(url.pathname);
}

self.addEventListener("fetch", function (event) {
  var req = event.request;
  if (req.method !== "GET") { return; }
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) { return; }
  if (url.pathname.indexOf("/api/") === 0 || url.pathname === "/healthz" || url.pathname === "/sw.js") { return; }  // network only, never stored
  if (req.mode === "navigate") {
    event.respondWith(fetch(req).then(function (r) {

      if (r.ok && !r.redirected && (url.pathname === "/" || url.pathname === "/index.html")) {   // 1.42.0: never the sign-in page
        var copy = r.clone(); caches.open(SHELL).then(function (c) { c.put("/", copy); });
      }
      return r;
    }).catch(function () {
      return caches.match("/", {ignoreSearch: true}).then(function (hit) {
        return hit || new Response(OFFLINE, {status: 503, headers: {"Content-Type": "text/html; charset=utf-8"}});
      });
    }));
    return;
  }
  if (!shellPath(url)) { return; }

  event.respondWith(fetch(req).then(function (r) {
    if (r.ok) { var copy = r.clone(); caches.open(SHELL).then(function (c) { c.put(req, copy); }); }
    return r;
  }).catch(function () {
    return caches.match(req).then(function (hit) { return hit || Response.error(); });
  }));
});
