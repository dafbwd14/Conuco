












(function () {
  if (typeof window === "undefined") { return; }
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var arr = function (x) { return Array.isArray(x) ? x : []; };
  var THREE_URL = "/widgets/brain-board/vendor/three/three.module.js";
  var threeP = null;
  function loadThree() {   // a module script, fetched once and only on the first entry
    if (!threeP) { threeP = import(THREE_URL).catch(function (e) { threeP = null; throw e; }); }
    return threeP;
  }
  var glOk = null;
  function webgl() {
    if (glOk === null) { try { var c = document.createElement("canvas"); glOk = !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { glOk = false; } }
    return glOk;
  }
  function safeCol(c) { return /^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(String(c || "")) ? String(c) : "#88aaff"; }
  var current = null;

  function available() {
    var mm = window.matchMedia && window.matchMedia("(min-width: 1024px) and (hover: hover) and (pointer: fine)");
    return !!(mm && mm.matches) && webgl();
  }
  function hash(a, b) { var n = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return n - Math.floor(n); }


  var FX = 499, FY = 292;
  function fan(x, y) { return Math.atan2((x - FX) / 425, Math.max(0.01, (FY - y) / 150)); }
  function domePos(x, y, k, lo, hi) {   // lo, hi: the fan's own extent, so the crown closes the circle with no empty sky behind
    var u = (x - FX) / 425, v = (FY - y) / 150, ang = fan(x, y), q = Math.min(1.25, Math.hypot(u, v));
    if (lo == null || !(hi > lo)) { lo = -Math.PI / 2; hi = Math.PI / 2; }
    var az = ((ang - lo) / (hi - lo) * 2 - 1) * Math.PI * 0.96;                     // the fan opens to the whole circle, a small seam behind
    var h = Math.max(0, Math.min(1, (276 - y) / 272)), el = (-12 + 84 * Math.pow(h, 0.8) + 10 * (hash(y + k, x) - 0.5)) * Math.PI / 180;   // low twigs near the horizon, the top of the crown overhead
    var r = 78 + 70 * q + 100 * hash(x + k, y - k);                                  // a deep crown: the lights fill a volume you can fly through
    return { x: r * Math.cos(el) * Math.sin(az), y: r * Math.sin(el), z: -r * Math.cos(el) * Math.cos(az), az: az, el: el, r: r };
  }

  var CSS = ".cn3d{position:fixed;inset:0;z-index:70;background:radial-gradient(ellipse at 50% 40%,#121a3a 0%,#0a0d1c 55%,#05060d 100%);color:var(--ds-text-1,#E8EAF2);font:14px/20px var(--ds-font,system-ui,sans-serif);overflow:hidden}" +
    ".cn3d canvas{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab;outline:none}.cn3d canvas.drag{cursor:grabbing}.cn3d canvas.pt{cursor:pointer}" +
    ".cn3d-bar{position:absolute;z-index:3;left:var(--ds-sp-5,20px);right:var(--ds-sp-5,20px);top:var(--ds-sp-4,16px);display:flex;align-items:center;gap:var(--ds-sp-3,12px);pointer-events:none}" +
    ".cn3d-bar h2{margin:0;font:600 16px/22px var(--ds-font,system-ui);color:var(--ds-text-1,#E8EAF2)}.cn3d-bar .n{color:var(--ds-text-2,#A4ACC2);font-size:13px}" +
    ".cn3d-bar .sp{flex:1}.cn3d-bar button{pointer-events:auto}" +
    ".cn3d-x{font:500 13px/18px var(--ds-font,system-ui);color:var(--ds-text-1,#E8EAF2);background:var(--ds-surface-2,#171D33);border:1px solid var(--ds-border-strong,#323D5E);border-radius:var(--ds-radius-sm,6px);padding:6px 12px;cursor:pointer}" +
    ".cn3d-x:hover{background:var(--ds-surface-3,#1E2640)}.cn3d-x:focus-visible,.cn3d-leg button:focus-visible{outline:2px solid var(--ds-focus,#4F8DF7);outline-offset:2px}" +
    ".cn3d-leg{position:absolute;z-index:3;display:block;left:var(--ds-sp-5,20px);top:64px;max-height:calc(100% - 140px);overflow:auto;width:220px;background:rgba(10,13,24,.72);border:1px solid var(--ds-border,#232B45);border-radius:var(--ds-radius,8px);padding:var(--ds-sp-2,8px)}" +
    ".cn3d-leg h5{margin:6px 6px 2px;font:600 11px/16px var(--ds-font,system-ui);letter-spacing:.06em;text-transform:uppercase;color:var(--ds-text-3,#7A84A0);display:flex}.cn3d-leg h5 span{margin-left:auto}" +
    ".cn3d-leg button{display:flex;margin:0;align-items:center;gap:8px;width:100%;background:none;border:0;border-radius:var(--ds-radius-sm,6px);padding:4px 6px;color:var(--ds-text-2,#A4ACC2);font:13px/18px var(--ds-font,system-ui);cursor:pointer;text-align:left}" +
    ".cn3d-leg button:hover,.cn3d-leg button.on{background:var(--ds-surface-3,#1E2640);color:var(--ds-text-1,#E8EAF2)}.cn3d-leg i{width:12px;height:12px;border-radius:50%;flex:none}.cn3d-leg b{font-weight:500;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.cn3d-leg span{font-variant-numeric:tabular-nums;color:var(--ds-text-3,#7A84A0)}" +
    ".cn3d-near{position:absolute;left:0;top:0;font:12px/16px var(--ds-font,system-ui);color:var(--ds-text-1,#E8EAF2);text-shadow:0 1px 3px #000,0 0 8px #000;white-space:nowrap;pointer-events:none;opacity:0;transition:opacity .2s}" +
    ".cn3d-tip{position:absolute;z-index:4;pointer-events:none;max-width:300px;background:var(--ds-surface-1,#11162A);border:1px solid var(--ds-border-strong,#323D5E);border-radius:var(--ds-radius,8px);padding:8px 10px;font-size:12px;line-height:16px;color:var(--ds-text-2,#A4ACC2);box-shadow:var(--ds-shadow-2,0 8px 24px rgba(0,0,0,.45));display:none}.cn3d-tip b{display:block;color:var(--ds-text-1,#E8EAF2);font-weight:600;font-size:13px;line-height:18px;margin-bottom:2px}" +
    ".cn3d-lab{position:absolute;left:0;top:0;pointer-events:auto;cursor:pointer;border-radius:4px;padding:1px 4px;font:500 12px/16px var(--ds-font,system-ui);color:var(--ds-brand-cream,#EFE6CF);text-shadow:0 0 6px #000,0 0 2px #000;white-space:nowrap;transform:translate(-50%,-50%);transition:opacity .2s}.cn3d-lab:hover{background:rgba(10,13,24,.7);color:#fff}" +
    ".cn3d-hint{position:absolute;left:50%;bottom:var(--ds-sp-4,16px);transform:translateX(-50%);font:12px/16px var(--ds-font,system-ui);color:var(--ds-text-3,#7A84A0);background:rgba(10,13,24,.6);border-radius:var(--ds-radius-pill,999px);padding:4px 12px;pointer-events:none;white-space:nowrap}" +
    ".cn3d-msg{position:absolute;left:50%;top:45%;transform:translate(-50%,-50%);text-align:center;color:var(--ds-text-2,#A4ACC2)}";
  function styleOnce() {
    if (document.getElementById("cn3d-css")) { return; }
    var s = document.createElement("style"); s.id = "cn3d-css"; s.textContent = CSS; document.head.appendChild(s);
  }

  function open(M, opts) {
    opts = opts || {};
    if (current) { return current; }
    styleOnce();
    var reduce = !!opts.reduce || !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var back = document.activeElement, root = document.createElement("div"), total = M.leaves.length;
    root.className = "cn3d"; root.setAttribute("role", "dialog"); root.setAttribute("aria-modal", "true"); root.setAttribute("aria-label", "Inside the Brain canopy");
    root.innerHTML = '<canvas tabindex="0" aria-label="The Brain canopy around you: one light per filed item. Fly with W A S D or the arrow keys, Q and E for down and up, Shift for faster; drag or J L I K to look around; scroll to fly forward or back; click a light to fly to it."></canvas>' +
      '<div class="cn3d-labs"></div><div class="cn3d-bar"><h2>Inside the canopy</h2><span class="n">' + total.toLocaleString("en-US") + ' lights, one per filed item</span><span class="n cn3d-where" role="status"></span><span class="sp"></span><button type="button" class="cn3d-x cn3d-home">Start point <span aria-hidden="true">(Home)</span></button><button type="button" class="cn3d-x">Back to the tree <span aria-hidden="true">(Esc)</span></button></div>' +
      '<div class="cn3d-leg" role="navigation" aria-label="Fly into a section"></div><div class="cn3d-tip" role="status"></div>' +
      '<div class="cn3d-hint">W A S D or arrows to fly · Q E down/up · Shift faster · drag to look · click a light to fly to it, again for its card</div><div class="cn3d-msg" aria-live="polite">Growing the canopy…</div>';
    document.body.appendChild(root);
    var prevOverflow = document.documentElement.style.overflow; document.documentElement.style.overflow = "hidden";
    var cv = root.querySelector("canvas"), tip = root.querySelector(".cn3d-tip"), labs = root.querySelector(".cn3d-labs"), leg = root.querySelector(".cn3d-leg"), msg = root.querySelector(".cn3d-msg");
    var alive = true, raf = 0, api = null, cleanup = [];
    function on(el, ev, fn, o) { el.addEventListener(ev, fn, o); cleanup.push(function () { el.removeEventListener(ev, fn, o); }); }
    function close() {
      if (!alive) { return; }
      alive = false; if (raf) { cancelAnimationFrame(raf); }
      cleanup.forEach(function (f) { try { f(); } catch (e) { /* gone */ } });
      if (api && api.dispose) { api.dispose(); }
      document.documentElement.style.overflow = prevOverflow;
      if (root.parentNode) { root.parentNode.removeChild(root); }
      current = null;

      function shown(el) { return !!(el && el.isConnected && el.getClientRects().length); }
      var to = shown(back) ? back : (shown(opts.focusBack) ? opts.focusBack : null);
      if (to && typeof to.focus === "function") { try { to.focus(); } catch (e) { /* gone */ } }
      if (opts.onClose) { opts.onClose(); }

      try { document.dispatchEvent(new CustomEvent("conuco-canopy3d", { detail: { open: false } })); } catch (e) { /* old browser */ }
    }
    on(root.querySelector(".cn3d-x"), "click", close);
    on(root, "keydown", function (ev) {   // Tab stays inside the 3D view while it is open
      if (ev.key !== "Tab") { return; }
      var f = Array.prototype.filter.call(root.querySelectorAll("canvas, button"), function (x) { return !x.disabled && x.getClientRects().length > 0; }); if (!f.length) { return; }
      var i = f.indexOf(document.activeElement), j = ev.shiftKey ? (i <= 0 ? f.length - 1 : i - 1) : (i < 0 || i === f.length - 1 ? 0 : i + 1);
      ev.preventDefault(); f[j].focus();
    });
    on(window, "keydown", function (ev) {   // capture, so a details card open on top closes first and the canopy stays
      if (ev.key !== "Escape" || !alive || ev.defaultPrevented || document.querySelector(".dt-modal:not(.hidden)")) { return; }
      ev.preventDefault(); close();
    }, true);
    cv.focus();

    current = loadThree().then(function (THREE) {
      if (!alive) { return { close: close, refresh: function () {} }; }
      api = build(THREE);
      msg.style.display = "none";
      return { close: close, refresh: api.refresh, state: api.state };
    }).catch(function (e) {
      if (alive) { msg.innerHTML = "<b>The 3D view could not start.</b><br>The flat tree is still there. <button type=\"button\" class=\"cn3d-x\">Back to the tree</button>"; var b = msg.querySelector("button"); if (b) { on(b, "click", close); b.focus(); } }
      if (typeof console !== "undefined") { console.warn("Canopy 3D:", e && e.message); }
      return { close: close, refresh: function () {} };
    });
    return current;

    function build(THREE) {
      var W = root.clientWidth, H = root.clientHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
      var renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, alpha: true, powerPreference: "high-performance" });
      renderer.setPixelRatio(dpr); renderer.setSize(W, H, false); renderer.setClearColor(0x000000, 0);
      var scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(72, H > 0 ? W / H : 1, 0.5, 4000);
      scene.fog = null;


      var n = M.leaves.length, pos = new Float32Array(n * 3), col = new Float32Array(n * 3), siz = new Float32Array(n), ph = new Float32Array(n), P = [], tmp = new THREE.Color();
      var hotCol = new THREE.Color();
      function paint() {
        M.leaves.forEach(function (L, i) {
          tmp.set(safeCol(L.col));
          var s = L.hub ? 4.6 + 3 * L.hub : L.mid ? 2.6 + 1.3 * L.mid : 1.3 + 0.9 * Math.pow(hash(L.y, L.x), 3) + (L.sz || 2) * 0.1;
          if (L.hot > 0.02) { hotCol.set(L.hotCol || "#ffffff"); tmp.lerp(hotCol, 0.55); s *= 1.5; }
          col[i * 3] = tmp.r; col[i * 3 + 1] = tmp.g; col[i * 3 + 2] = tmp.b; siz[i] = s * (L.old ? 0.85 : 1);
        });
      }
      var fanLo = Infinity, fanHi = -Infinity; M.leaves.forEach(function (L) { var a = fan(L.x, L.y); fanLo = Math.min(fanLo, a); fanHi = Math.max(fanHi, a); });
      M.leaves.forEach(function (L, i) {
        var p = domePos(L.x, L.y, i % 7, fanLo, fanHi); P.push(new THREE.Vector3(p.x, p.y, p.z)); L.p3 = P[i];
        pos[i * 3] = p.x; pos[i * 3 + 1] = p.y; pos[i * 3 + 2] = p.z; ph[i] = hash(i, L.x) * 6.283;
      });
      paint();
      var geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(pos, 3)); geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
      geo.setAttribute("size", new THREE.BufferAttribute(siz, 1)); geo.setAttribute("phase", new THREE.BufferAttribute(ph, 1));
      var U = { time: { value: 0 }, scale: { value: H * dpr * 0.5 }, twinkle: { value: reduce ? 0 : 1 } };
      var mat = new THREE.ShaderMaterial({
        uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
        vertexShader: "attribute float size; attribute float phase; uniform float time; uniform float scale; uniform float twinkle; varying vec3 vC; varying float vA;" +
          "void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); float tw = 1.0 + twinkle * 0.22 * sin(time * 1.3 + phase);" +
          " gl_PointSize = clamp(size * 2.3 * tw * scale / -mv.z, 1.8, 84.0); vC = color; vA = clamp(0.55 + size * 0.12, 0.55, 1.0) * (0.85 + 0.15 * tw); gl_Position = projectionMatrix * mv; }",
        fragmentShader: "varying vec3 vC; varying float vA; void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; if (r > 1.0) discard;" +
          " float glow = exp(-r * r * 5.0); float core = smoothstep(0.32, 0.0, r); vec3 c = mix(vC, vec3(1.0, 0.97, 0.9), core * 0.65);" +
          " gl_FragColor = vec4(c * (glow + core * 0.6), (glow * 0.85 + core * 0.4) * vA); }"
      });
      var points = new THREE.Points(geo, mat); scene.add(points);


      var cloudTex = (function () {
        var c = document.createElement("canvas"); c.width = c.height = 128; var g = c.getContext("2d"), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
        gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.35, "rgba(255,255,255,.45)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
        var t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
      })();
      var clouds = [];
      M.classes.forEach(function (c) {
        (c.cells || []).forEach(function (q) {
          var L = arr(q.L); if (!L.length) { return; }
          var m = new THREE.Vector3(); L.forEach(function (x) { m.add(x.p3); }); m.divideScalar(L.length);
          var spread = 0; L.forEach(function (x) { spread = Math.max(spread, x.p3.distanceTo(m)); });
          var sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: cloudTex, color: new THREE.Color(safeCol(q.col || c.col)), transparent: true, opacity: Math.min(0.2, 0.07 + L.length / 1400), depthWrite: false, blending: THREE.AdditiveBlending }));
          sp.position.copy(m.clone().multiplyScalar(1.08)); var s = Math.max(32, Math.min(130, spread * 1.6)); sp.scale.set(s, s, 1); sp.userData.c = c; scene.add(sp); clouds.push(sp);

          var every = Math.max(1, Math.floor(L.length / 14)), cm = new THREE.SpriteMaterial({ map: cloudTex, color: new THREE.Color(safeCol(q.col || c.col)), transparent: true, opacity: 0.075, depthWrite: false, blending: THREE.AdditiveBlending });
          for (var j = 0; j < L.length; j += every) { var w = new THREE.Sprite(cm), z = 22 + 18 * hash(j, L.length); w.position.copy(L[j].p3).multiplyScalar(1.03); w.scale.set(z, z, 1); scene.add(w); clouds.push(w); }
        });
      });




      var gp = [], gcl = [], gs = [];
      M.leaves.forEach(function (L, i) {
        tmp.set(safeCol(L.col));
        for (var j = 0; j < 2; j++) {
          var a = hash(i, j + 1) * 6.283, b = hash(j + 3, i) * 2 - 1, r = 7 + 22 * hash(i + j, 7), kk = Math.sqrt(1 - b * b);
          gp.push(L.p3.x + r * kk * Math.cos(a), L.p3.y + r * b, L.p3.z + r * kk * Math.sin(a)); gcl.push(tmp.r, tmp.g, tmp.b); gs.push(40 + 72 * hash(i, j + 11));
        }
        for (var dI = 0; dI < 2; dI++) {   // dust: tiny grains scattered wider around each light
          var a2 = hash(i, dI + 21) * 6.283, b2 = hash(dI + 23, i) * 2 - 1, r2 = 10 + 55 * hash(i + dI, 27), k2 = Math.sqrt(1 - b2 * b2);
          gp.push(L.p3.x + r2 * k2 * Math.cos(a2), L.p3.y + r2 * b2, L.p3.z + r2 * k2 * Math.sin(a2)); gcl.push(tmp.r * 0.8, tmp.g * 0.8, tmp.b * 0.8); gs.push(-1);
        }
      });
      var gGeo = new THREE.BufferGeometry(); gGeo.setAttribute("position", new THREE.Float32BufferAttribute(gp, 3)); gGeo.setAttribute("color", new THREE.Float32BufferAttribute(gcl, 3)); gGeo.setAttribute("size", new THREE.Float32BufferAttribute(gs, 1));
      var gas = new THREE.Points(gGeo, new THREE.ShaderMaterial({
        uniforms: { scale: U.scale }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
        vertexShader: "attribute float size; uniform float scale; varying vec3 vC; varying float vA; varying float vD;" +
          "void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); float z = -mv.z; vC = color; vD = size < 0.0 ? 1.0 : 0.0;" +
          " if (size < 0.0) { gl_PointSize = clamp(150.0 / z, 1.0, 3.0); vA = 0.55 * smoothstep(1.0, 6.0, z); }" +
          " else { gl_PointSize = min(size * scale / z, 520.0); vA = 0.12 * smoothstep(8.0, 46.0, z); }" +
          " gl_Position = projectionMatrix * mv; }",
        fragmentShader: "varying vec3 vC; varying float vA; varying float vD; void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; if (r > 1.0) discard;" +
          " float a = vD > 0.5 ? (1.0 - r) : exp(-r * r * 3.2); gl_FragColor = vec4(vC * a * vA, a * vA); }"
      }));
      gas.frustumCulled = false; scene.add(gas);






      var gold = new THREE.Color("#d9a54e"), limbs = new THREE.Group(); scene.add(limbs);
      var fork = new THREE.Vector3(0, -84, 0), foot = new THREE.Vector3(0, -300, 0);
      var WP = [], WN = [], WC = [], WU = [], WI = [], wv = 0, nrm = new THREE.Vector3();
      function taper(curve, r0, r1, c0, c1, segs, rad, len0) {   // a tube that narrows from r0 to r1 and shades from c0 to c1; returns the path length at its end
        var F = curve.computeFrenetFrames(segs, false), base = wv, total = curve.getLength();
        for (var i = 0; i <= segs; i++) {
          var t = i / segs, P = curve.getPointAt(t), r = r0 + (r1 - r0) * Math.pow(t, 0.8);
          tmp.copy(c0).lerp(c1, t);
          for (var j = 0; j <= rad; j++) {
            var a = j / rad * Math.PI * 2, sn = Math.sin(a), cs = -Math.cos(a);
            nrm.set(cs * F.normals[i].x + sn * F.binormals[i].x, cs * F.normals[i].y + sn * F.binormals[i].y, cs * F.normals[i].z + sn * F.binormals[i].z).normalize();
            WP.push(P.x + r * nrm.x, P.y + r * nrm.y, P.z + r * nrm.z); WN.push(nrm.x, nrm.y, nrm.z); WC.push(tmp.r, tmp.g, tmp.b); WU.push(j / rad, len0 + total * t, r); wv++;
          }
        }
        var T = F.tangents[segs], E = curve.getPointAt(1), tipR = r1 * 0.9;   // a rounded, closed end: no open pipes
        tmp.copy(c1);
        for (j = 0; j <= rad; j++) { WP.push(E.x + T.x * tipR, E.y + T.y * tipR, E.z + T.z * tipR); WN.push(T.x, T.y, T.z); WC.push(tmp.r, tmp.g, tmp.b); WU.push(j / rad, len0 + total, r1 * 0.5); wv++; }
        for (i = 0; i < segs + 1; i++) { for (j = 0; j < rad; j++) { var A = base + i * (rad + 1) + j, B = A + rad + 1; WI.push(A, B, A + 1, B, B + 1, A + 1); } }
        return len0 + total;
      }
      function arc(a, b, lift, out, twist) {   // a limb's curve: it leaves its parent, swings outward and up, and reaches its end
        var m = a.clone().lerp(b, 0.5), o = b.clone().sub(a), l = o.length(); o.y = 0; o.multiplyScalar(out);
        m.add(o).add(new THREE.Vector3(0, lift, 0));
        if (twist) { m.add(new THREE.Vector3((hash(twist, 1) - 0.5) * l * 0.3, (hash(twist, 2) - 0.5) * l * 0.3, (hash(twist, 3) - 0.5) * l * 0.3)); }   // no two twigs bend alike
        return new THREE.QuadraticBezierCurve3(a.clone(), m, b.clone());
      }
      var FP = [], FC = [], leafC = new THREE.Color(), fq0 = new THREE.Vector3(), fq1 = new THREE.Vector3();
      function thread(curve, c0, c1, seg) {   // a filament: a hair of light, seen only from near
        for (var k = 0; k < seg; k++) {
          curve.getPoint(k / seg, fq0); curve.getPoint((k + 1) / seg, fq1); FP.push(fq0.x, fq0.y, fq0.z, fq1.x, fq1.y, fq1.z);
          tmp.copy(c0).lerp(c1, k / seg); FC.push(tmp.r, tmp.g, tmp.b); tmp.copy(c0).lerp(c1, (k + 1) / seg); FC.push(tmp.r, tmp.g, tmp.b);
        }
      }
      function mean(list) { var m = new THREE.Vector3(); list.forEach(function (x) { m.add(x.p3); }); return m.divideScalar(Math.max(1, list.length)); }

      var bark = gold.clone().multiplyScalar(0.9);
      var trunk = new THREE.CatmullRomCurve3([foot, new THREE.Vector3(4, -215, -3), new THREE.Vector3(-3, -125, 2), fork.clone().add(new THREE.Vector3(0, 8, 0))]);
      var trunkLen = taper(trunk, 19, 9.5, bark, gold, 48, 24, 0);
      for (var ri = 0; ri < 7; ri++) {
        var ra = ri / 7 * Math.PI * 2 + 0.4, rr0 = 70 + 30 * hash(ri, 5), rEnd = new THREE.Vector3(Math.cos(ra) * rr0, -330 - 14 * hash(ri, 2), Math.sin(ra) * rr0);
        taper(new THREE.QuadraticBezierCurve3(foot.clone().add(new THREE.Vector3(0, 26, 0)), foot.clone().add(new THREE.Vector3(Math.cos(ra) * 28, -4, Math.sin(ra) * 28)), rEnd), 9, 0.8, bark, bark.clone().multiplyScalar(0.6), 18, 12, 0);
      }
      var withL = M.classes.filter(function (c) { return c.leaves.length; }), seen = {}, groups = [];
      arr(M.fams).forEach(function (f) { var cs = arr(f.cs).filter(function (c) { return c.leaves.length; }); cs.forEach(function (c) { seen[c.id] = 1; }); if (cs.length) { groups.push(cs); } });
      withL.forEach(function (c) { if (!seen[c.id]) { groups.push([c]); } });   // a section in no group gets its own bough
      var big = 1; withL.forEach(function (c) { big = Math.max(big, c.leaves.length); });
      groups.forEach(function (cs, gi) {
        var all = []; cs.forEach(function (c) { all = all.concat(c.leaves); });
        var mF = mean(all), out = mF.clone().setY(0); if (out.lengthSq() < 1) { out.set(Math.cos(gi * 2.1), 0, Math.sin(gi * 2.1)); } out.normalize();
        var gShare = Math.sqrt(all.length / total), bStart = fork.clone().add(new THREE.Vector3(0, -6 - 9 * gi, 0)).addScaledVector(out, 6);
        var bEnd = mF.clone().multiplyScalar(0.4); bEnd.y = Math.min(bEnd.y, 6) - 14 + 6 * gi;   // boughs spread below the start point, so the heart of the crown stays open
        var rb0 = 3.4 + 4.2 * gShare, rb1 = rb0 * 0.62, bough = arc(bStart, bEnd, -10, 0.3, 0), boughLen = bough.getLength();
        taper(bough, rb0, rb1, gold, gold, 30, 16, trunkLen);
        cs.slice().sort(function (a, b) { return b.leaves.length - a.leaves.length; }).forEach(function (c, ci) {
          var m = mean(c.leaves), qcol = new THREE.Color(safeCol(c.col)), share = Math.sqrt(c.leaves.length / big);
          var bt = cs.length > 1 ? 1 - 0.42 * ci / (cs.length - 1) : 1;   // the biggest section carries on from the bough's end, the rest leave it earlier
          var start = bough.getPointAt(bt), tip0 = m.clone().multiplyScalar(0.6), l0 = trunkLen + boughLen * bt;
          var r0 = bt === 1 ? rb1 : Math.min(rb1 * 0.85, 1.3 + 2.4 * share), r1 = Math.max(0.5, Math.min(r0 * 0.45, 0.6 + 1.0 * share)), limb = arc(start, tip0, 9, 0.16, 0), limbLen = limb.getLength();
          taper(limb, r0, r1, gold, gold.clone().lerp(qcol, 0.35), 26, 12, l0);
          var cells = (c.cells || []).filter(function (q) { return arr(q.L).some(function (x) { return x.p3; }); });
          cells.forEach(function (q, qi) {
            var Q = arr(q.L).filter(function (x) { return x.p3; }), qc = new THREE.Color(safeCol(q.col || c.col));
            var lt = cells.length > 1 ? 0.5 + 0.5 * qi / (cells.length - 1) : 1, from = limb.getPointAt(lt), d = mean(Q).multiplyScalar(0.84);
            var br = lt === 1 ? r1 : Math.max(0.3, r1 * (0.35 + 0.45 * Math.sqrt(Q.length / c.leaves.length)));
            var branch = arc(from, d, 6, 0.1, 0), l1 = l0 + limbLen * lt, brLen = branch.getLength();
            taper(branch, br, 0.12, gold.clone().lerp(qcol, 0.35), gold.clone().lerp(qc, 0.6), 18, 8, l1);
            var S = Q.slice().sort(function (a, b) { return Math.atan2(a.p3.x, a.p3.z) - Math.atan2(b.p3.x, b.p3.z) || a.p3.y - b.p3.y; });
            var per = Math.max(3, Math.min(10, Math.round(Math.sqrt(S.length))));
            for (var g = 0; g < S.length; g += per) {   // 1.11.2: past the branch there is no wood, only filaments of light to each cluster of leaves and each leaf
              var grp = S.slice(g, g + per), node = mean(grp).multiplyScalar(0.94).lerp(d, 0.25), cS = gold.clone().lerp(qc, 0.8);
              var st = 0.6 + 0.4 * hash(g, qi), sFrom = branch.getPointAt(st);
              thread(arc(sFrom, node, 2.5, 0.08, g + 7 * qi + 1), gold.clone().lerp(qc, 0.6), cS, 6);
              grp.forEach(function (x, xi) { thread(arc(node, x.p3, 1, 0.05, g * 31 + xi + 3), cS, leafC.set(safeCol(x.col)), 3); });
            }
          });
        });
      });
      var woodGeo = new THREE.BufferGeometry();
      woodGeo.setAttribute("position", new THREE.Float32BufferAttribute(WP, 3)); woodGeo.setAttribute("normal", new THREE.Float32BufferAttribute(WN, 3));
      woodGeo.setAttribute("color", new THREE.Float32BufferAttribute(WC, 3)); woodGeo.setAttribute("grain", new THREE.Float32BufferAttribute(WU, 3));
      woodGeo.setIndex(wv > 65535 ? new THREE.Uint32BufferAttribute(WI, 1) : new THREE.Uint16BufferAttribute(WI, 1));
      var wood = new THREE.Mesh(woodGeo, new THREE.ShaderMaterial({
        vertexColors: true, uniforms: { time: U.time, flow: { value: reduce ? 0 : 1 } },
        vertexShader: "attribute vec3 grain; varying vec3 vC; varying vec3 vN; varying vec3 vV; varying vec3 vG; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix * normal); vV = -mv.xyz; vC = color; vG = grain; gl_Position = projectionMatrix * mv; }",
        fragmentShader: "uniform float time; uniform float flow; varying vec3 vC; varying vec3 vN; varying vec3 vV; varying vec3 vG;" +
          "void main(){ float f = 1.0 - abs(dot(normalize(vN), normalize(vV))); float dist = length(vV);" +
          " float ridges = floor(clamp(vG.z * 2.2, 3.0, 11.0));" +                                   // more furrows on thicker wood
          " float wob = sin(vG.y * 0.21) * 1.3 + sin(vG.y * 0.057 + 1.7) * 2.1;" +
          " float s = 0.5 + 0.5 * sin(vG.x * 6.2832 * ridges + wob);" +
          " vec3 barkC = mix(vec3(0.11, 0.07, 0.04), vC * 0.22, 0.4) * (0.6 + 0.4 * s) * (0.9 + 0.1 * sin(vG.y * 2.3 + vG.x * 40.0));" +           // dark wood, a little of the section's colour
          " float vein = pow(1.0 - s, 12.0);" +                                                        // light in the furrows
          " float run = pow(0.5 + 0.5 * sin(vG.y * 0.07 - time * 1.5), 5.0);" +                       // and it runs outward, trunk to tips
          " vec3 c = barkC + vC * vein * (0.22 + 1.0 * mix(0.4, run, flow));" +
          " c += mix(vec3(1.0, 0.8, 0.45), vC, 0.6) * pow(f, 3.5) * 0.3;" +                          // a lit edge
          " float thin = 1.0 - smoothstep(0.2, 0.75, vG.z);" +                                        // twigs are all light
          " vec3 tw = vC * (0.5 + 0.7 * pow(f, 1.4)) * (0.8 + 0.5 * mix(0.45, run, flow));" +
          " c = mix(c, tw, thin); c *= mix(1.0, 0.55, smoothstep(160.0, 520.0, dist));" +              // far wood sinks into the dark, so the crown reads as deep
          " float a = mix(0.12, 1.0, smoothstep(6.0, 38.0, dist)) * mix(1.0, 0.75, thin);" +             // wood thins to glass as you reach it, so it never walls you in
          " if (a < 0.999 && a < fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;" +   // a fine screen-door, not blending, so near wood neither hides the leaves behind it nor mis-sorts
          " gl_FragColor = vec4(c, 1.0); }"
      }));
      limbs.add(wood);
      if (FP.length) {
        var fg = new THREE.BufferGeometry(); fg.setAttribute("position", new THREE.Float32BufferAttribute(FP, 3)); fg.setAttribute("color", new THREE.Float32BufferAttribute(FC, 3));
        var threads = new THREE.LineSegments(fg, new THREE.ShaderMaterial({
          transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
          vertexShader: "varying vec3 vC; varying float vA; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vC = color; vA = 0.6 * (1.0 - smoothstep(40.0, 130.0, -mv.z)); gl_Position = projectionMatrix * mv; }",
          fragmentShader: "varying vec3 vC; varying float vA; void main(){ gl_FragColor = vec4(vC * vA, vA); }"
        }));
        threads.frustumCulled = false; scene.add(threads);
      }


      var lp = [], lc = [];
      arr(M.lines).forEach(function (l) { var a = l[0].p3, b = l[1].p3; if (!a || !b || a.distanceTo(b) > 75) { return; } tmp.set(safeCol(l[0].col)); lp.push(a.x, a.y, a.z, b.x, b.y, b.z); lc.push(tmp.r, tmp.g, tmp.b, tmp.r, tmp.g, tmp.b); });
      if (lp.length) {
        var lg = new THREE.BufferGeometry(); lg.setAttribute("position", new THREE.Float32BufferAttribute(lp, 3)); lg.setAttribute("color", new THREE.Float32BufferAttribute(lc, 3));
        scene.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.16, depthWrite: false, blending: THREE.AdditiveBlending })));
      }


      var sp2 = [], s2 = 0; for (var i = 0; i < 900; i++) { var a = hash(i, 3) * 6.283, z = hash(i, 9) * 2 - 1, rr = 1100, k = Math.sqrt(1 - z * z); sp2.push(rr * k * Math.cos(a), rr * z, rr * k * Math.sin(a)); s2++; }
      var sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.Float32BufferAttribute(sp2, 3));
      scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0x9fb0d8, size: 1.2, sizeAttenuation: false, transparent: true, opacity: 0.35, depthWrite: false })));


      var hiGeo = new THREE.BufferGeometry(); hiGeo.setAttribute("position", new THREE.Float32BufferAttribute([0, 0, 0], 3));
      var hi = new THREE.Points(hiGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 22, sizeAttenuation: false, map: cloudTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
      hi.visible = false; scene.add(hi);


      var tags = M.classes.filter(function (c) { return c.leaves.length; }).map(function (c) {
        var m = new THREE.Vector3(); c.leaves.forEach(function (x) { m.add(x.p3); }); m.divideScalar(c.leaves.length); m.multiplyScalar(0.9);
        var el = document.createElement("div"); el.className = "cn3d-lab"; el.textContent = c.name; labs.appendChild(el);
        return { c: c, p: m, el: el };
      });
      leg.innerHTML = arr(M.fams).map(function (f) {
        var cnt = 0; f.cs.forEach(function (c) { cnt += c.leaves.length; }); if (!f.cs.length) { return ""; }
        return "<h5>" + esc(f.name) + "<span>" + cnt.toLocaleString("en-US") + "</span></h5>" + f.cs.slice().filter(function (c) { return c.leaves.length; }).sort(function (a, b) { return b.leaves.length - a.leaves.length; }).map(function (c) {
          return '<button type="button" data-c="' + esc(c.id) + '"><i style="background:' + safeCol(c.col) + '"></i><b>' + esc(c.name) + "</b><span>" + c.leaves.length.toLocaleString("en-US") + "</span></button>";
        }).join("");
      }).join("");


      var yaw = 0, pitch = 0.32, tyaw = yaw, tpitch = pitch, vy = 0, vp = 0, idle = performance.now(), focusC = null, lastT = performance.now();
      var pos = new THREE.Vector3(0, 0, 0), tpos = pos.clone(), dir = new THREE.Vector3(), right = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), q1 = new THREE.Vector3(), keys = {};
      var REACH = 300;   // you can fly anywhere in the crown, a little past its outer lights, and down the trunk
      function clampP(p) { return Math.max(-1.5, Math.min(1.5, p)); }
      function bound(p) { var l = p.length(); if (l > REACH) { p.multiplyScalar(REACH / l); } if (p.y < -290) { p.y = -290; } return p; }
      function aim() {
        dir.set(Math.cos(pitch) * Math.sin(yaw), Math.sin(pitch), -Math.cos(pitch) * Math.cos(yaw));
        cam.position.copy(pos); cam.lookAt(q1.copy(pos).add(dir));
      }
      function face(from, to) {   // the yaw and pitch that look from one point at another, the short way round
        var d = to.clone().sub(from), ty = Math.atan2(d.x, -d.z), tp = Math.atan2(d.y, Math.hypot(d.x, d.z));
        while (ty - yaw > Math.PI) { ty -= 2 * Math.PI; } while (ty - yaw < -Math.PI) { ty += 2 * Math.PI; }
        tyaw = ty; tpitch = clampP(tp);
      }
      var tw = null;   // a flight in progress: you travel there, eased in and out, with a gentle rise on long trips
      function flyTo(p, look) {
        tpos.copy(bound(p.clone())); face(tpos, look); idle = performance.now();
        if (reduce) { tw = null; pos.copy(tpos); yaw = tyaw; pitch = tpitch; return; }   // reduced motion: you arrive at once
        var d = pos.distanceTo(tpos);
        tw = { p0: pos.clone(), p1: tpos.clone(), y0: yaw, y1: tyaw, q0: pitch, q1: tpitch, t0: performance.now(), dur: Math.max(900, Math.min(4200, 700 + d * 13)), lift: Math.min(22, d * 0.1) };
      }
      function stopFlight() { if (tw) { tw = null; tpos.copy(pos); tyaw = yaw; tpitch = pitch; } }
      function flight(now) {
        var t = Math.min(1, (now - tw.t0) / tw.dur), e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, ea = Math.min(1, e * 1.6);
        pos.copy(tw.p0).lerp(tw.p1, e); pos.y += Math.sin(Math.PI * e) * tw.lift;
        yaw = tw.y0 + (tw.y1 - tw.y0) * ea; pitch = tw.q0 + (tw.q1 - tw.q0) * ea; tyaw = yaw; tpitch = pitch; tpos.copy(pos);
        if (t >= 1) { pos.copy(tw.p1); tpos.copy(pos); tw = null; }
        idle = now;
      }
      function turnTo(c) {   // fly into a section: stop just inside its lights, facing them
        var m = new THREE.Vector3(); c.leaves.forEach(function (x) { m.add(x.p3); }); m.divideScalar(Math.max(1, c.leaves.length));
        var side = new THREE.Vector3(-m.z, 0, m.x).normalize().multiplyScalar(26);   // beside its limb, not behind it
        focusC = c; flyTo(m.clone().multiplyScalar(0.55).add(new THREE.Vector3(0, 22, 0)).add(side), m);   // just inside its lights and a little above its limb
        Array.prototype.forEach.call(leg.querySelectorAll("button"), function (b) { b.className = b.getAttribute("data-c") === c.id ? "on" : ""; });
      }
      function home() { focusC = null; flyTo(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, Math.tan(0.32), -1)); Array.prototype.forEach.call(leg.querySelectorAll("button"), function (b) { b.className = ""; }); }
      function toLight(L) {   // a click on a far light flies you to it; a click on a light you are next to opens its card
        if (pos.distanceTo(L.p3) < 26) { if (opts.openLeaf) { opts.openLeaf(L, close); } return; }
        var back = L.p3.clone().sub(pos).normalize().multiplyScalar(-15); flyTo(L.p3.clone().add(back), L.p3);
      }
      Array.prototype.forEach.call(leg.querySelectorAll("button"), function (b) {
        on(b, "click", function () { var c = M.cById[b.getAttribute("data-c")]; if (c) { turnTo(c); } });
      });
      on(root.querySelector(".cn3d-home"), "click", home);
      tags.forEach(function (t) { on(t.el, "click", function () { turnTo(t.c); }); });   // a section name on the dome flies you into it
      function arrive() { if (tw) { pos.copy(tw.p1); yaw = tw.y1; pitch = tw.q1; tpos.copy(pos); tyaw = yaw; tpitch = pitch; tw = null; } }

      if (opts.startLeaf && opts.startLeaf.p3) { toLight(opts.startLeaf); arrive(); if (opts.startLeaf.c) { focusC = opts.startLeaf.c; } }
      else if (opts.startC && M.cById[opts.startC.id] === opts.startC && opts.startC.leaves.length) { turnTo(opts.startC); arrive(); }
      var drag = null, moved = false, mouse = null;
      on(cv, "pointerdown", function (ev) { if (ev.button !== 0) { return; } stopFlight(); drag = { x: ev.clientX, y: ev.clientY }; moved = false; vy = vp = 0; cv.setPointerCapture(ev.pointerId); cv.classList.add("drag"); try { cv.focus({ preventScroll: true }); } catch (e) { /* old browser */ } });
      on(cv, "pointermove", function (ev) {
        var rc = cv.getBoundingClientRect(); mouse = { x: ev.clientX - rc.left, y: ev.clientY - rc.top };
        if (drag) {
          var dx = ev.clientX - drag.x, dy = ev.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 3) { moved = true; }
          var k = 0.0032 * (cam.fov / 72); vy = -dx * k; vp = dy * k; tyaw += vy; tpitch = clampP(tpitch + vp); drag.x = ev.clientX; drag.y = ev.clientY; idle = performance.now();
          if (reduce) { yaw = tyaw; pitch = tpitch; }
        }
      });
      on(cv, "pointerup", function (ev) {
        cv.classList.remove("drag"); var was = drag; drag = null; if (!was) { return; }
        if (!moved && hover) { toLight(hover); }
        if (moved && !reduce) { tyaw += vy * 8; tpitch = clampP(tpitch + vp * 8); }   // a little glide after a flick
      });
      on(cv, "pointercancel", function () { cv.classList.remove("drag"); drag = null; moved = false; });
      on(cv, "pointerleave", function () { mouse = null; });
      on(cv, "wheel", function (ev) { ev.preventDefault(); stopFlight(); tpos.addScaledVector(dir, -ev.deltaY * 0.11); bound(tpos); focusC = null; idle = performance.now(); if (reduce) { pos.copy(tpos); } }, { passive: false });
      var MOVE = { w: 1, arrowup: 1, s: 1, arrowdown: 1, a: 1, arrowleft: 1, d: 1, arrowright: 1, e: 1, pageup: 1, q: 1, pagedown: 1, shift: 1, j: 1, l: 1, i: 1, k: 1 };
      on(root, "keydown", function (ev) {
        if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.key === "Tab" || ev.key === "Escape") { return; }
        var t = ev.target, onBtn = t && t.tagName === "BUTTON", k = String(ev.key || "").toLowerCase();
        if (MOVE[k]) { if (k !== "shift") { stopFlight(); } keys[k] = true; if (k !== "shift") { ev.preventDefault(); } idle = performance.now(); return; }
        if (k === "home" || k === "0") { ev.preventDefault(); home(); return; }
        if (!onBtn && (k === "enter" || k === " ") && hover && opts.openLeaf) { ev.preventDefault(); opts.openLeaf(hover, close); }
      });
      on(root, "keyup", function (ev) { keys[String(ev.key || "").toLowerCase()] = false; if (ev.key === "Shift") { keys.shift = false; } });
      on(window, "blur", function () { keys = {}; });
      function steer(dt) {   // held keys move you; the moving is yours, so it runs with reduced motion too
        var f = (keys.w || keys.arrowup ? 1 : 0) - (keys.s || keys.arrowdown ? 1 : 0), r = (keys.d || keys.arrowright ? 1 : 0) - (keys.a || keys.arrowleft ? 1 : 0), u = (keys.e || keys.pageup ? 1 : 0) - (keys.q || keys.pagedown ? 1 : 0);
        var ty = (keys.l ? 1 : 0) - (keys.j ? 1 : 0), tp = (keys.i ? 1 : 0) - (keys.k ? 1 : 0);
        if (ty || tp) { tyaw += ty * 1.6 * dt; tpitch = clampP(tpitch + tp * 1.2 * dt); yaw = tyaw; pitch = tpitch; }
        if (!f && !r && !u) { return false; }
        var sp = (keys.shift ? 170 : 55) * dt; right.crossVectors(dir, UP); if (right.lengthSq() < 1e-6) { right.set(Math.cos(yaw), 0, Math.sin(yaw)); } else { right.normalize(); }
        tpos.addScaledVector(dir, f * sp).addScaledVector(right, r * sp).addScaledVector(UP, u * sp); bound(tpos); pos.copy(tpos); focusC = null; idle = performance.now();
        return true;
      }

      var near = [], NEAR = 7; for (var ni = 0; ni < NEAR; ni++) { var ne = document.createElement("div"); ne.className = "cn3d-near"; labs.appendChild(ne); near.push(ne); }
      var whereEl = root.querySelector(".cn3d-where"), whereC = null, cents = tags.map(function (t) { return { c: t.c, p: t.p.clone().divideScalar(0.9) }; });
      function whereAmI() {
        if (!whereEl) { return; }   // which section you are in, by its nearest centre; at the start point you are at the heart of the tree
        var best = null, bd = 1e12; if (pos.length() > 45) { cents.forEach(function (t) { var d = t.p.distanceToSquared(pos); if (d < bd) { bd = d; best = t.c; } }); }
        if (best === whereC && whereEl.textContent) { return; } whereC = best;
        whereEl.textContent = best ? "You are in " + best.name + " · " + best.leaves.length.toLocaleString("en-US") + " items here" : "You are at the heart of the tree";
      }
      var nearKey = "";
      function nearby(key) {
        if (key === nearKey) { return; } nearKey = key;
        whereAmI();
        var got = [], i, L, dd;
        for (i = 0; i < n; i++) { L = M.leaves[i]; dd = L.p3.distanceToSquared(pos); if (dd > 55 * 55) { continue; } v.copy(L.p3).project(cam); if (v.z > 1 || v.z < -1 || Math.abs(v.x) > 0.95 || Math.abs(v.y) > 0.95) { continue; } got.push([dd, L, v.x, v.y]); }
        got.sort(function (a, b) { return a[0] - b[0]; });
        var put = [], pickd = []; tags.forEach(function (t) { if (t.vis) { put.push([t.sx - 130, t.sy]); } });
        for (i = 0; i < got.length && pickd.length < NEAR; i++) {   // no two names on top of each other
          var gx = (got[i][2] + 1) / 2 * W, gy = (1 - got[i][3]) / 2 * H;
          if (got[i][1] === hover || put.some(function (q) { return Math.abs(q[1] - gy) < 18 && Math.abs(q[0] - gx) < 260; })) { continue; }
          put.push([gx, gy]); pickd.push(got[i]);
        }
        near.forEach(function (el, j) {
          var g = pickd[j]; if (!g) { el.style.opacity = 0; return; }
          var nn = g[1].n || {}, lab = String(nn.label || nn.id || ""); el.textContent = lab.length > 44 ? lab.slice(0, 42) + "…" : lab;
          el.style.opacity = Math.max(0.35, 1 - Math.sqrt(g[0]) / 55).toFixed(2);
          el.style.transform = "translate(" + ((g[2] + 1) / 2 * W + 10).toFixed(1) + "px," + ((1 - g[3]) / 2 * H).toFixed(1) + "px) translate(0,-50%)";
        });
      }
      function resize() { W = root.clientWidth; H = root.clientHeight; if (!W || !H) { return; } renderer.setSize(W, H, false); cam.aspect = W / H; cam.updateProjectionMatrix(); U.scale.value = H * renderer.getPixelRatio() * 0.5; dirty = true; }
      on(window, "resize", resize);
      var mq = window.matchMedia && window.matchMedia("(min-width: 1024px) and (hover: hover) and (pointer: fine)");
      if (mq && mq.addEventListener) { var mqf = function () { if (!mq.matches) { close(); } }; mq.addEventListener("change", mqf); cleanup.push(function () { mq.removeEventListener("change", mqf); }); }   // desktop only: a window made narrow goes back to the flat tree


      var hover = null, v = new THREE.Vector3(), lastPick = 0, pickKey = "", drawKey = "", dirty = true;
      function pick() {
        if (!mouse || (drag && moved)) { return null; }
        if (drag) { return hover; }
        var best = null, bd = 11 * 11, i, L;
        for (i = 0; i < n; i++) {
          L = M.leaves[i]; v.copy(L.p3).project(cam); if (v.z > 1 || v.z < -1) { continue; }
          var sx = (v.x + 1) / 2 * W, sy = (1 - v.y) / 2 * H, d = (sx - mouse.x) * (sx - mouse.x) + (sy - mouse.y) * (sy - mouse.y);
          if (d < bd) { bd = d; best = L; }
        }
        return best;
      }
      function showTip(L) {
        hover = L;
        if (!L) { tip.style.display = "none"; hi.visible = false; cv.classList.remove("pt"); return; }
        var nn = L.n || {}, ln = arr(M.adj[nn.id]).length;
        tip.innerHTML = "<b>" + esc(nn.label || nn.id) + "</b>" + esc(nn.t || "item") + (L.c ? " · " + esc(L.c.name) : "") + (L.d ? " / " + esc(L.d.name) : "") + (nn.mod ? "<br>Last changed " + esc(nn.mod) : "") + (ln ? "<br>" + ln + " link" + (ln > 1 ? "s" : "") : "") + "<br>Click for its card";
        tip.style.display = "block"; tip.style.left = Math.min(W - 320, mouse.x + 16) + "px"; tip.style.top = Math.min(H - 110, mouse.y + 16) + "px";
        hi.position.copy(L.p3); hi.material.color.set(safeCol(L.col)); hi.visible = true; cv.classList.add("pt");
      }


      var t0 = performance.now(), sv = new THREE.Vector3();
      function frame(now) {
        if (!alive) { return; }
        raf = requestAnimationFrame(frame);
        if (document.hidden) { return; }
        var dt = Math.min(0.05, (now - lastT) / 1000); lastT = now; steer(dt);
        if (!reduce && !drag && now - idle > 7000 && pos.lengthSq() < 4) { tyaw += 0.0006; }   // a slow turn when nobody is moving, at the start point only
        if (tw) { flight(now); } else {
          var e = reduce ? 1 : 0.09;
          yaw += (tyaw - yaw) * e; pitch += (tpitch - pitch) * e; pos.lerp(tpos, reduce ? 1 : 0.07);
        }
        aim(); U.time.value = reduce ? 0 : (now - t0) / 1000;
        var view = yaw.toFixed(4) + "," + pitch.toFixed(4) + "," + pos.x.toFixed(2) + "," + pos.y.toFixed(2) + "," + pos.z.toFixed(2) + "," + W + "," + H, pk = view + "," + (mouse ? mouse.x + "," + mouse.y : "-") + "," + (drag ? (moved ? 2 : 1) : 0);
        if (now - lastPick > 40 && pk !== pickKey) {
          lastPick = now; pickKey = pk; var h = pick(); if (h !== hover) { showTip(h); } else if (h && mouse) { tip.style.left = Math.min(W - 320, mouse.x + 16) + "px"; tip.style.top = Math.min(H - 110, mouse.y + 16) + "px"; }
        }
        var dk = view + "," + (hover ? hover.n && hover.n.id : "") + "," + (focusC ? focusC.id : "");
        if (reduce && !dirty && dk === drawKey) { return; }   // reduced motion: nothing moves on its own, so draw only on a change
        drawKey = dk; dirty = false;
        tags.forEach(function (t) {
          sv.copy(t.p).project(cam); var vis = sv.z < 1 && sv.z > -1 && Math.abs(sv.x) < 1.1 && Math.abs(sv.y) < 1.1;
          t.el.style.opacity = vis ? (focusC && focusC !== t.c ? 0.35 : 0.9) : 0;
          t.vis = vis; t.sx = (sv.x + 1) / 2 * W; t.sy = (1 - sv.y) / 2 * H;
          if (vis) { t.el.style.transform = "translate(" + t.sx.toFixed(1) + "px," + t.sy.toFixed(1) + "px) translate(-50%,-50%)"; }
        });
        nearby(view + "," + (hover && hover.n ? hover.n.id : ""));
        renderer.render(scene, cam);
      }
      aim(); raf = requestAnimationFrame(frame);

      return {
        refresh: function () { paint(); geo.attributes.color.needsUpdate = true; geo.attributes.size.needsUpdate = true; dirty = true; },
        dispose: function () {
          scene.traverse(function (o) { if (o.geometry) { o.geometry.dispose(); } if (o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach(function (m) { if (m.map) { m.map.dispose(); } m.dispose(); }); } });
          cloudTex.dispose(); try { renderer.forceContextLoss(); } catch (e) { /* lost already */ } renderer.dispose(); M.leaves.forEach(function (L) { delete L.p3; });
        },
        state: function () { return { yaw: yaw, pitch: pitch, pos: [pos.x, pos.y, pos.z], dist: pos.length(), wood: wv, lights: n, clouds: clouds.length, limbs: limbs.children.length, hover: hover && hover.n ? hover.n.id : null }; }
      };
    }
  }
  window.ConucoCanopy3D = { open: open, available: available, domePos: domePos };
})();
