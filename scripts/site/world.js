/* gamedev-skills world v3: twilight, night, campfire.
   A low-resolution pixel world scaled up crisp behind the page. The home page opens at
   twilight on a lakeshore where the org avatar's developer plays a handheld with their AI
   drone beside them. Scrolling tilts the camera up into the night sky, then down to a
   campfire at the end. Inner pages get a settled night sky. Progressive enhancement:
   without it the page keeps a CSS gradient. */
(function () {
  "use strict";
  var back = document.querySelector("[data-world]");
  if (!back || !back.getContext) return;
  var ctx = back.getContext("2d", { alpha: false });
  if (!ctx) return;
  var frontEl = document.querySelector("[data-world-front]");
  var fctx = frontEl && frontEl.getContext ? frontEl.getContext("2d") : null;
  var d = document, root = d.documentElement;
  var HOME = back.getAttribute("data-world") === "home";
  var ROOT = root.getAttribute("data-root") || "";
  var mq = window.matchMedia("(prefers-reduced-motion: reduce)"), reduce = mq.matches;
  if (mq.addEventListener) mq.addEventListener("change", function (e) { reduce = e.matches; requestFrame(); });
  root.classList.add("has-world");

  /* ---------- colour ---------- */
  var HEXC = {};
  function hex(h) { var c = HEXC[h]; if (c) return c; var n = parseInt(h.slice(1), 16); return (HEXC[h] = [n >> 16 & 255, n >> 8 & 255, n & 255]); }
  function mix(a, b, t) { return [a[0] + (b[0] - a[0]) * t | 0, a[1] + (b[1] - a[1]) * t | 0, a[2] + (b[2] - a[2]) * t | 0]; }
  function rgb(c, a) {
    if (a == null || a >= 1) return c.s || (c.s = "rgb(" + c[0] + "," + c[1] + "," + c[2] + ")");
    var k = a > 0 ? Math.round(a * 32) : 0, t = c.t || (c.t = []);
    return t[k] || (t[k] = "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + k / 32 + ")");
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function smooth(a, b, v) { var t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
  function ease(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function rng(seed) { return function () { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }
  function cv(w, h) { var c = d.createElement("canvas"); c.width = Math.max(1, w); c.height = Math.max(1, h); return c; }
  var BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  function th(x, y) { return BAYER[(y & 3) * 4 + (x & 3)] / 16; }
  function hash2(x, y) { var h = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
  function vnoise(x, y) {
    var xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    var a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), e = hash2(xi + 1, yi + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + e) * u * v;
  }

  // Sky keys, top of the sky down to the horizon. Twilight keeps a warm glow on the horizon;
  // the night stays warm too (red never below blue under the top band).
  var TWI = ["#170e24", "#2a1638", "#4b2048", "#8f3f58", "#e2855f"].map(hex);
  var NIGHT = ["#0d0a12", "#150d1a", "#1f1222", "#2b1628", "#3d1d2e"].map(hex);
  var GLOW = hex("#f7b47a");
  var INK = hex("#1a0e1f"), GOLD = hex("#ffd88a"), CREAM = hex("#fff1dc"), AMBER = hex("#ffb547");
  var CORAL = hex("#ff8a6b"), ROSE = hex("#ff6e93"), MINT = hex("#8ff7d4"), GROUND = hex("#1c1520");

  /* ---------- art layers (scripts/site/art, made from the org avatar's world) ---------- */
  var ART = ["far.png", "near.png", "camp.png"];
  // near.png: the open shore between the tree clusters, and where the developer sits
  var NEAR = { w: 479, h: 160, splitL: 150, splitR: 290, stripY: 112, shore: 136, headX: 362, headY: 75, glowX: 371, glowY: 104 };
  var art = {}, tints = {};
  function loadArt() {
    if (!HOME) return;
    ART.forEach(function (file) {
      var img = new Image(), name = file.replace(".png", "");
      img.decoding = "async";
      img.onload = function () { art[name] = img; tints[name] = []; geo = null; requestFrame(); };
      img.src = ROOT + "assets/art/" + file;
    });
  }
  // the layers darken with the sky as night falls (five steps, built on demand)
  function tinted(name, k) {
    var list = tints[name], img = art[name];
    if (!list || !img) return null;
    if (list[k]) return list[k];
    var c = cv(img.width, img.height), g = c.getContext("2d");
    g.drawImage(img, 0, 0);
    if (k) { g.globalCompositeOperation = "source-atop"; g.fillStyle = rgb(hex("#120a1c"), k * 0.14); g.fillRect(0, 0, c.width, c.height); }
    return (list[k] = c);
  }

  /* ---------- sizing + state ---------- */
  var S = 4, W = 0, H = 0, SH = 0, lastVW = 0, lastVH = 0;
  var t = 0, step = -1, time = 0;
  var scrollY = window.scrollY, camY = scrollY, lastScrollT = 0;
  var COARSE = window.matchMedia("(pointer: coarse)").matches;
  var NAV_PX = parseFloat(getComputedStyle(root).getPropertyValue("--nav")) || 58;
  var mouse = { px: -999, py: -999, still: 0 };
  var paused = false;
  function pickScale(vw, vh) {
    var s = vw < 700 ? 2 : vw < 1100 ? 3 : vw <= 1900 ? 4 : vw <= 2400 ? 5 : 6;
    // short screens get finer pixels so the landscape fits under the headline
    s = Math.min(s, Math.max(2, Math.floor(vh / 235)));
    while (Math.ceil(vw / s) > 480 && s < 8) s++;
    return s;
  }
  function resize(force) {
    var vw = window.innerWidth, vh = window.innerHeight;
    // Phones resize on every toolbar show/hide; keep the taller canvas for small height changes.
    if (!force && vw === lastVW && vh <= lastVH && lastVH - vh < 200) return false;
    lastVW = vw; lastVH = vh;
    S = pickScale(vw, vh);
    W = Math.ceil(vw / S); H = Math.ceil(vh / S);
    SH = HOME ? Math.round(H * 0.5) + 120 : 0;
    [back, frontEl].forEach(function (c) {
      if (!c) return;
      c.width = W; c.height = H; c.style.width = W * S + "px"; c.style.height = H * S + "px";
    });
    ctx.imageSmoothingEnabled = false;
    if (fctx) fctx.imageSmoothingEnabled = false;
    buildStatic();
    step = -1; geo = null; skyStep = -2;
    return true;
  }
  function baseHorizon() { return Math.round(H * (W < 240 ? 0.72 : 0.76)); }

  /* ---------- static geometry ---------- */
  var stars = [], flies = [], milkyC = null;
  function buildStatic() {
    var r = rng(5), i, n = Math.round(W * H / 360);
    stars = [];
    for (i = 0; i < n; i++) stars.push({ x: r() * W, y: r() * H * 0.94, b: r(), big: r() < 0.07, p: r() * 6.28 });
    var hw = Math.max(14, W * 0.06);
    for (i = 0; i < n * 0.6; i++) {
      var u = r(), off = (r() + r() + r() - 1.5) * hw * 0.8;
      stars.push({ x: W * 0.42 + u * W * 0.5 + off, y: u * H * 0.92, b: r() * 0.55, big: false, p: r() * 6.28 });
    }
    var fr = rng(77);
    flies = [];
    for (i = 0; i < (W < 240 ? 12 : 22); i++) flies.push({ x: fr() * W, dy: fr() * 46, p: fr() * 6.28, s: 0.25 + fr() * 0.4, ox: 0, oy: 0 });
    buildMilky();
  }
  // The Milky Way: clumps of warm dust, densest along its spine, dithered only at the edges.
  function buildMilky() {
    milkyC = cv(W, H);
    var g = milkyC.getContext("2d"), img = g.createImageData(W, H), px = img.data, hw = Math.max(14, W * 0.06);
    for (var y = 0; y < H; y++) {
      var lx = W * 0.42 + (y / H) * W * 0.5;
      for (var x = 0; x < W; x++) {
        var dd = Math.abs(x - lx) / (hw * 1.3);
        if (dd >= 1) continue;
        var nz = vnoise(x * 0.08, y * 0.08) * 0.62 + vnoise(x * 0.21 + 9, y * 0.21) * 0.38;
        var v = nz * (1 - dd) * (1 - dd) * 1.25 + (th(x, y) - 0.5) * 0.07;
        if (v <= 0.27) continue;
        var o = (y * W + x) * 4;
        px[o] = 255; px[o + 1] = 214; px[o + 2] = 180; px[o + 3] = v > 0.46 ? 40 : 19;
      }
    }
    g.putImageData(img, 0, 0);
  }

  /* ---------- sky ---------- */
  // One tall canvas per palette step: the glow sits on the horizon, and the horizon sinks as
  // the camera tilts up, so drawing a window of it moves the glow with the landscape.
  var skyC = null, colC = null, colImg = null, skyStep = -2, SKY_STOPS = [0, 0.32, 0.58, 0.8, 1], LV = 30;
  function paletteAt(tt) { return TWI.map(function (c, i) { return mix(c, NIGHT[i], tt); }); }
  function levelsFor(pal) {
    var out = [];
    for (var l = 0; l <= LV; l++) {
      var f = l / LV, c = pal[pal.length - 1];
      for (var i = 0; i < SKY_STOPS.length - 1; i++) if (f <= SKY_STOPS[i + 1]) { c = mix(pal[i], pal[i + 1], (f - SKY_STOPS[i]) / (SKY_STOPS[i + 1] - SKY_STOPS[i])); break; }
      out.push(c);
    }
    return out;
  }
  function buildSky() {
    var Ht = H + SH;
    if (!skyC || skyC.width !== W || skyC.height !== Ht) {
      skyC = cv(W, Ht); colC = cv(4, Ht); colImg = colC.getContext("2d").createImageData(4, Ht); skyStep = -2;
    }
    if (skyStep === step) return;
    skyStep = step;
    var tt = HOME ? step / 32 : 1, levels = levelsFor(paletteAt(tt)), data = colImg.data;
    var hT = HOME ? SH + baseHorizon() : Ht * 1.35, glowK = HOME ? (1 - tt) : 0;
    for (var y = 0; y < Ht; y++) {
      var f = Math.min(1, y / hT), gd = hT - y, ga = gd >= 0 && gd < 16 ? (1 - gd / 16) * glowK : 0;
      for (var x = 0; x < 4; x++) {
        var b = th(x, y), c = levels[Math.min(LV, Math.floor(f * LV + b))];
        if (ga > 0) c = mix(c, GLOW, Math.floor(ga * 4 + b) / 4 * 0.85);
        var o = (y * 4 + x) * 4;
        data[o] = c[0]; data[o + 1] = c[1]; data[o + 2] = c[2]; data[o + 3] = 255;
      }
    }
    colC.getContext("2d").putImageData(colImg, 0, 0);
    var sg = skyC.getContext("2d");
    sg.fillStyle = sg.createPattern(colC, "repeat-x");
    sg.fillRect(0, 0, W, Ht);
  }

  /* ---------- sprites ---------- */
  function spriteCanvas(rows, cols, flip) {
    var c = cv(rows[0].length, rows.length), g = c.getContext("2d");
    for (var j = 0; j < rows.length; j++) for (var i = 0; i < rows[j].length; i++) {
      var ch = rows[j][flip ? rows[j].length - 1 - i : i];
      if (ch === "." || !cols[ch]) continue;
      g.fillStyle = rgb(cols[ch]); g.fillRect(i, j, 1, 1);
    }
    return c;
  }
  // 16 x 13. The visor spans x 3-12 on rows 6-8 and x 4-11 on rows 5 and 9, so 2 x 3 eyes
  // at x 5 and 9 can look one pixel any way without touching the rim.
  var DRONE = [
    ".......aa.......",
    ".......oo.......",
    "....oooooooo....",
    "...obbbbbbbbo...",
    "..obbbbbbbbbbo..",
    ".obbvvvvvvvvbbo.",
    ".obvvvvvvvvvvbo.",
    ".obvvvvvvvvvvbo.",
    ".obvvvvvvvvvvbo.",
    ".obbvvvvvvvvbbo.",
    "..osbbbbbbbbso..",
    "...oossssssoo...",
    "......o..o......"
  ];
  var DW = 16, DH = 13;
  var DRONE_COL = { o: hex("#1f1026"), b: CREAM, s: hex("#e7c6a7"), v: hex("#2b1636"), a: AMBER };
  var droneArt = {};
  function droneSprite(lean, flip) {
    var key = lean + ":" + flip;
    if (droneArt[key]) return droneArt[key];
    var rows = DRONE.map(function (row, j) {
      if (j > 3 || !lean) return row;
      return lean > 0 ? "." + row.slice(0, -1) : row.slice(1) + ".";
    });
    return (droneArt[key] = spriteCanvas(rows, DRONE_COL, flip));
  }
  var FIRE_A = [
    ".....o.....", ".....oo....", "....oyo....", "....oyyo...", "...oyyYo...", "...oyYYyo..", "..oyYWYyo..",
    "..oyYWWYyo.", ".oyYWWWYyo.", ".oyYWWWWYo.", "oyyYWWWYyyo", "oyYYWWWYYyo", "royyYYYyyor", ".rrooooorr."
  ];
  var FIRE_COL = { r: hex("#c43c32"), o: hex("#ff7a3c"), y: AMBER, Y: hex("#ffe08a"), W: CREAM };
  var fireArt = [];
  (function () {
    function shift(rows, n, dir) { return rows.map(function (row, j) { if (j > n) return row; return dir > 0 ? "." + row.slice(0, -1) : row.slice(1) + "."; }); }
    var B = shift(FIRE_A, 5, 1), C = shift(FIRE_A, 5, -1);
    var D = FIRE_A.map(function (row, j) { return j < 2 ? "..........." : row; });
    D[0] = ".....o.....";
    [FIRE_A, B, C, D].forEach(function (rows) { fireArt.push(spriteCanvas(rows, FIRE_COL, false)); });
  })();
  var GLYPHS = { z: ["###", "..#", ".#.", "#..", "###"] };
  var glyphArt = {};
  function glyph(ch, col) { var k = ch + col.join(); return glyphArt[k] || (glyphArt[k] = spriteCanvas(GLYPHS[ch], { "#": col }, false)); }
  var moonC = {};
  function moonArt(r) {
    if (moonC[r]) return moonC[r];
    var R = r + 4, c = cv(R * 2 + 1, R * 2 + 1), g = c.getContext("2d");
    for (var j = -R; j <= R; j++) for (var i = -R; i <= R; i++) {
      var d2 = i * i + j * j;
      if (d2 <= r * r + r) {
        if ((i + 4) * (i + 4) + (j - 1) * (j - 1) <= r * r + r) continue; // the dark part stays sky
        g.fillStyle = rgb(CREAM); g.fillRect(i + R, j + R, 1, 1);
      } else if (d2 <= (r + 3) * (r + 3) && th(i, j) < 0.25) {
        g.fillStyle = rgb(hex("#ffe9c4"), 0.25); g.fillRect(i + R, j + R, 1, 1);
      }
    }
    g.fillStyle = rgb(hex("#e8d5bf")); g.fillRect(R - r + 2, R - 1, 1, 1); g.fillRect(R - r + 3, R + 2, 1, 1);
    return (moonC[r] = c);
  }

  /* ---------- particles ---------- */
  var bursts = [], sparks = [], trail = [], rockets = [], sparksFw = [], zs = [];
  function burst(x, y, n, cols, spd, life, layer) {
    for (var i = 0; i < n; i++) {
      var a = i / n * 6.28 + Math.random() * 0.3, s = spd * (0.6 + Math.random() * 0.6);
      (layer || bursts).push({ x: x, y: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - spd * 0.4, life: life, max: life, c: cols[i % cols.length] });
    }
  }

  /* ---------- geometry cache ---------- */
  var geo = null;
  var nightEl = d.querySelector("[data-night]"), campEl = d.querySelector("[data-camp]");
  var demoEl = d.querySelector("[data-demo]");
  var moonOpen = !!d.querySelector(".page-hero") && window.innerWidth > 900;
  var anchors = Array.prototype.slice.call(d.querySelectorAll("[data-drone]"));
  function docRect(el, textOnly) {
    var r = el.getBoundingClientRect();
    if (textOnly && el.firstChild) {
      var range = d.createRange(); range.selectNodeContents(el);
      var rr = range.getBoundingClientRect();
      if (rr.width) r = rr;
    }
    return { top: r.top + window.scrollY, bottom: r.bottom + window.scrollY, left: r.left, right: r.right, width: r.width, height: r.height };
  }
  function measure() {
    geo = {
      night: nightEl ? docRect(nightEl).top : 0,
      camp: campEl ? docRect(campEl) : null,
      demo: demoEl ? docRect(demoEl) : null,
      anchors: anchors.map(function (el) {
        var spec = (W < 240 && el.getAttribute("data-drone-sm")) || el.getAttribute("data-drone") || "1,0.5";
        var head = el.classList.contains("sec-head") ? el.querySelector("h2") : el.hasAttribute("data-hero") ? el.querySelector("h1") : null;
        var p = spec.split(",").map(parseFloat);
        return { r: docRect(head || el, !!head), fx: p[0], fy: p[1], dx: p[2] || 0, dy: p[3] || 0, camp: el.hasAttribute("data-camp"),
          read: el.hasAttribute("data-read"), home: el.hasAttribute("data-drone-home") };
      }),
      nearMin: nearFloor()
    };
  }
  // The developer must never sit behind the hero text: find the lowest text row that shares
  // their column, and keep their head below it.
  function nearFloor() {
    var rows = [".hero h1", ".hero-sub", ".hero .install", ".hero .hud", ".hero .works"], lowest = -1e9;
    var rx = W - (NEAR.w - NEAR.splitR), x0 = (rx + 50) * S, x1 = (rx + 105) * S;
    rows.forEach(function (sel) {
      var el = d.querySelector(sel);
      if (!el) return;
      var r = el.getBoundingClientRect();
      if (r.right < x0 || r.left > x1) return;
      lowest = Math.max(lowest, (r.bottom + window.scrollY) / S);
    });
    return lowest + 4 - (NEAR.headY - 6);
  }
  function vy(docY) { return (docY - scrollY) / S; }
  if (window.ResizeObserver) new ResizeObserver(function () { geo = null; requestFrame(); }).observe(d.body);
  if (d.fonts && d.fonts.ready) d.fonts.ready.then(function () { geo = null; requestFrame(); });

  /* ---------- the drone: the developer's AI agent ---------- */
  var drone = { x: -20, y: 30, flight: null, mood: "idle", moodUntil: 0, roll: 0, hop: 0, vx: 0, flip: false, init: false,
    sleeping: false, override: null, overrideUntil: 0, zT: 0 };
  var dev = null, camp = null;
  function setMood(m, dur) { drone.mood = m; drone.moodUntil = time + (dur || 1); }
  function droneGoal() {
    if (drone.override && time < drone.overrideUntil) {
      var o = drone.override;
      if (!o.el) return o;
      var cr = o.el.getBoundingClientRect();
      if (cr.bottom > 0 && cr.top < window.innerHeight) return { x: clamp(cr.right / S - 19, 4, W - 20), y: clamp(cr.top / S - 14, 4, H - 16), perch: true };
      drone.override = null;
    }
    drone.override = null;
    if (!geo || !geo.anchors.length) return { x: W * 0.7, y: H * 0.3 };
    var vh = window.innerHeight, best = geo.anchors[0];
    for (var i = 0; i < geo.anchors.length; i++) if (geo.anchors[i].r.top - scrollY < vh * 0.62) best = geo.anchors[i];
    // at home it keeps the developer company
    if (best.home && dev && dev.y > 8 && dev.y < H - 4) return { x: clamp(dev.x - 33, 4, W - 20), y: clamp(dev.y - 11, 4, H - 16), home: true };
    // until the shore has loaded, wait low on the right where the developer will appear
    if (best.home && !dev && scrollY < window.innerHeight * 0.5) return { x: W * 0.72, y: H * 0.8, home: true };
    var x = (best.r.left + best.r.width * best.fx) / S + best.dx, y = vy(best.r.top + best.r.height * best.fy) + best.dy;
    if (best.camp && camp) { x = camp.rest[0]; y = camp.rest[1]; }
    return { x: clamp(x, 6, W - 20), y: clamp(y, 6, H - 16), camp: best.camp && !!camp, read: best.read };
  }
  function updateDrone(dt) {
    var goal = droneGoal();
    drone.sleeping = !!goal.camp && Math.abs(drone.y - goal.y) < 1.5 && Math.abs(drone.x - goal.x) < 1.5;
    if (!drone.init || reduce) { drone.x = goal.x; drone.y = goal.y; drone.init = true; drone.flight = null; }
    var far = Math.hypot(goal.x - drone.x, goal.y - drone.y);
    if (!drone.flight && far > 6) {
      var dur = clamp(0.6 + far / 260, 0.6, 1.25);
      drone.flight = { fx: drone.x, fy: drone.y, t: 0, dur: dur, lift: 14 + Math.min(14, far / 12) };
    }
    var px = drone.x;
    if (drone.flight) {
      var f = drone.flight;
      f.t += dt / f.dur;
      var k = ease(clamp(f.t, 0, 1)), cx = (f.fx + goal.x) / 2, cy = Math.min(f.fy, goal.y) - f.lift, a = 1 - k;
      drone.x = a * a * f.fx + 2 * a * k * cx + k * k * goal.x;
      drone.y = a * a * f.fy + 2 * a * k * cy + k * k * goal.y;
      if (f.t >= 1) { drone.flight = null; drone.hop = 0.12; }
    } else {
      drone.x += (goal.x - drone.x) * Math.min(1, dt * 12);
      drone.y += (goal.y - drone.y) * Math.min(1, dt * 12);
    }
    drone.vx = (drone.x - px) / Math.max(dt * 60, 0.001);
    if (Math.abs(drone.vx) > 0.15) drone.flip = drone.vx < 0;
    else if (goal.home && dev) drone.flip = false; // facing the developer
    if (drone.roll > 0) drone.roll -= dt;
    if (drone.hop > 0) drone.hop -= dt;
    if (time > drone.moodUntil) drone.mood = drone.sleeping ? "sleepy" : goal.read ? "reading" : "idle";
    var near = Math.hypot(mouse.px - (drone.x + 8), mouse.py - (drone.y + 7));
    if (drone.sleeping && near < 30 && drone.mood === "sleepy") { setMood("happy", 1.2); drone.hop = 0.25; }
    if (!drone.sleeping && mouse.still > 2.5 && near < 50 && !drone.flight && !drone.override) {
      drone.override = { x: drone.x + clamp(mouse.px - drone.x - 8, -6, 6), y: drone.y + clamp(mouse.py - drone.y - 7, -6, 6) };
      drone.overrideUntil = time + 1.5; setMood("wide", 1.5);
    }
    if (drone.sleeping && !reduce && time > drone.zT) { drone.zT = time + 3; zs.push({ x: drone.x + 14, y: drone.y - 2, life: 1.6 }); }
  }
  function drawDrone(g) {
    var lean = Math.abs(drone.vx) > 0.3 ? (drone.vx > 0 ? 1 : -1) : 0;
    var bob = drone.sleeping || reduce ? 0 : Math.round(Math.sin(time * 3) * 1.2);
    var hop = drone.hop > 0 ? -Math.round(Math.sin(drone.hop / 0.25 * Math.PI) * 4) : 0;
    var x = Math.round(drone.x), y = Math.round(drone.y) + bob + hop;
    if (!reduce && Math.abs(drone.vx) > 0.25) trail.push({ x: x + 8 - lean * 2, y: y + 13, life: 1 });
    for (var i = trail.length - 1; i >= 0; i--) { var tr = trail[i]; g.fillStyle = rgb(AMBER, tr.life * 0.6); g.fillRect(tr.x | 0, tr.y | 0, 1, 1); }
    if (!drone.sleeping) {
      var flick = Math.sin(time * 30) > 0, len = Math.abs(drone.vx) > 0.3 ? 3 : flick ? 2 : 1;
      g.fillStyle = rgb(AMBER); g.fillRect(x + 7 - lean, y + 12, 2, len);
      g.fillStyle = rgb(hex("#ff6b4a")); g.fillRect(x + 7 - lean, y + 12 + len, 2, 1);
    }
    var spr = droneSprite(lean, drone.flip);
    if (drone.roll > 0) {
      var ph = Math.floor((0.24 - drone.roll) / 0.06) % 4, sx = [1, 0.5, 0.15, 0.5][ph], w = Math.max(2, Math.round(DW * sx));
      g.drawImage(spr, x + Math.round((DW - w) / 2), y, w, DH);
      return;
    }
    g.drawImage(spr, x, y);
    if (!drone.sleeping && Math.sin(time * (drone.mood === "focus" ? 12 : 4)) > 0.2) { g.fillStyle = rgb(hex("#ffe08a")); g.fillRect(x + 7, y, 2, 1); }
    drawEyes(g, x, y);
  }
  function drawEyes(g, x, y) {
    var tx = mouse.px, ty = mouse.py;
    if (dev && drone.mood === "idle" && mouse.still > 1.5) { tx = dev.x; ty = dev.y + 10; } // watching the game
    var ex = clamp(Math.round((tx - (x + 8)) / 30), -1, 1), ey = clamp(Math.round((ty - (y + 7)) / 34), -1, 1);
    var m = drone.mood, blink = !reduce && (time % 4) < 0.12 && m === "idle";
    if (m === "reading") { ex = Math.round(Math.sin(time * 6.28)); ey = 1; }
    var lx = x + 5 + ex, rx = x + 9 + ex, top = y + 6 + ey;
    if (m === "love") {
      g.fillStyle = rgb(hex("#ff6e7a"));
      [x + 5, x + 10].forEach(function (cx) { g.fillRect(cx - 1, y + 6, 1, 1); g.fillRect(cx + 1, y + 6, 1, 1); g.fillRect(cx - 1, y + 7, 3, 1); g.fillRect(cx, y + 8, 1, 1); });
      return;
    }
    g.fillStyle = rgb(MINT);
    if (m === "happy") {
      [x + 5, x + 10].forEach(function (cx) { g.fillRect(cx - 1, y + 8, 1, 1); g.fillRect(cx, y + 7, 1, 1); g.fillRect(cx + 1, y + 8, 1, 1); });
    } else if (m === "sleepy" || blink) {
      g.fillRect(lx, y + 8, 2, 1); g.fillRect(rx, y + 8, 2, 1);
    } else if (m === "focus") {
      g.fillRect(lx, top + 1, 2, 2); g.fillRect(rx, top + 1, 2, 2);
    } else if (m === "wide") {
      g.fillRect(x + 4, y + 6, 3, 3); g.fillRect(x + 9, y + 6, 3, 3);
    } else {
      // looking up or down shortens the eyes instead of pushing them into the rim
      var eh = ey ? 2 : 3, et = y + (ey < 0 ? 5 : ey > 0 ? 7 : 6);
      g.fillRect(lx, et, 2, eh); g.fillRect(rx, et, 2, eh);
      g.fillStyle = rgb(hex("#e4fff5")); g.fillRect(lx, et, 1, 1); g.fillRect(rx, et, 1, 1);
    }
  }

  /* ---------- events ---------- */
  window.addEventListener("scroll", function () { scrollY = window.scrollY; lastScrollT = performance.now(); requestFrame(); }, { passive: true });
  window.addEventListener("pointermove", function (e) {
    mouse.px = e.clientX / S; mouse.py = e.clientY / S; mouse.still = 0;
  }, { passive: true });
  window.addEventListener("resize", debounce(function () { if (resize(false)) requestFrame(); }, 120));
  d.addEventListener("gq:copied", function (e) {
    if (reduce) return;
    drone.roll = 0.24; drone.hop = 0.25; setMood("love", 1.2);
    burst(drone.x + 8, drone.y + 5, 10, [GOLD, CREAM], 1.1, 0.7);
    var src = e.detail && e.detail.el;
    if (src && src.closest && src.closest(".cta") && camp) {
      for (var k = 0; k < 3; k++) rockets.push({ x: camp.fire[0] + (k - 1) * 22, y: camp.fire[1] - 10, vy: -1.9 - Math.random() * 0.4, t: -k * 0.22, fuse: 0.7 });
    }
    requestFrame();
  });
  d.addEventListener("gq:pick", function () { if (!reduce) { setMood("focus", 0.9); setTimeout(function () { setMood("happy", 1.2); }, 900); } });
  d.addEventListener("gq:hover", function (e) {
    var el = e.detail && e.detail.el;
    if (!el) { drone.overrideUntil = Math.min(drone.overrideUntil, time + 1.2); return; }
    drone.override = { el: el };
    drone.overrideUntil = time + 60; setMood("happy", 0.8);
    requestFrame();
  });
  function debounce(fn, ms) { var tm; return function () { clearTimeout(tm); tm = setTimeout(fn, ms); }; }

  /* ---------- the frame ---------- */
  var raf = 0, last = 0, nextDraw = 0, FRAME_MS = HOME ? 1000 / 60 : 1000 / 30, reflC = null;
  function requestFrame() { if (!raf) raf = requestAnimationFrame(frame); }
  function nightProgress() {
    if (!HOME) return 1;
    if (!geo) return 0;
    var vh = window.innerHeight;
    var a = Math.max(vh * 0.5, geo.demo ? geo.demo.top - vh * 0.25 : vh), b = Math.max(a + 1, geo.night - vh * 0.15);
    return camY < a ? 0.5 * camY / a : clamp(0.5 + 0.5 * (camY - a) / (b - a), 0, 1);
  }

  function frame(now) {
    raf = 0;
    if (!reduce && now < nextDraw - 1) { if (!d.hidden && !paused) requestFrame(); return; }
    nextDraw = Math.min(Math.max(nextDraw + FRAME_MS, now + FRAME_MS - 4), now + FRAME_MS);
    var dt = Math.min(0.05, (now - last) / 1000 || 0.016);
    last = now;
    var k60 = dt * 60;
    if (!reduce) time += dt;
    mouse.still += dt;
    if (!geo) measure();
    // critically damped follow: quick flicks become one smooth glide
    if (reduce || !HOME) camY = scrollY;
    else { camY += (scrollY - camY) * (1 - Math.exp(-dt * 6.5)); if (Math.abs(scrollY - camY) < 0.6) camY = scrollY; }
    var sy = camY / S;
    t = nightProgress();
    var ns = Math.round(t * 32);
    if (ns !== step) step = ns;
    buildSky();

    var shift = HOME ? sy * 0.55 : 0, horizon = HOME ? Math.round(baseHorizon() + shift) : 1e9;
    ctx.drawImage(skyC, 0, HOME ? Math.round(clamp(SH - shift, 0, SH)) : 0, W, H, 0, 0, W, H);

    // the Milky Way, faint at twilight and full at night
    var mA = HOME ? 0.3 + 0.7 * smooth(0.25, 0.9, t) : 0;
    if (mA > 0.02 && milkyC) { ctx.globalAlpha = mA; ctx.drawImage(milkyC, 0, 0); ctx.globalAlpha = 1; }

    // stars: a few at twilight, all of them at night, none in the horizon glow
    var starA = HOME ? 0.45 + 0.55 * t : 0.9;
    for (var i = 0; i < stars.length; i++) {
      var s = stars[i];
      if (HOME && s.b < (1 - t) * 0.5) continue;
      var fade = HOME ? clamp((horizon - 14 - s.y) / 50, 0, 1) : 1;
      if (fade <= 0) continue;
      var tw = reduce ? 0.8 : 0.55 + 0.45 * Math.sin(time * (1 + s.b * 2) + s.p);
      ctx.fillStyle = rgb(s.b > 0.75 ? GOLD : CREAM, (0.35 + s.b * 0.65) * tw * starA * fade);
      ctx.fillRect(s.x | 0, s.y | 0, 1, 1);
      if (s.big && tw > 0.85) { ctx.fillRect((s.x | 0) - 1, s.y | 0, 3, 1); ctx.fillRect(s.x | 0, (s.y | 0) - 1, 1, 3); }
    }
    var cyc = (time % 9) / 9;
    if (!reduce && t > 0.55 && cyc < 0.12) {
      var kk = cyc / 0.12, x0 = W * 0.3 + (time / 9 | 0) % 3 * W * 0.18, y0 = H * 0.1;
      for (var q = 0; q < 9; q++) { ctx.fillStyle = rgb(CREAM, (1 - q / 9) * (1 - kk)); ctx.fillRect((x0 + kk * 60 - q * 2) | 0, (y0 + kk * 22 - q * 0.7) | 0, 1, 1); }
    }

    // the moon: upper left at home, in the open sky of inner page heroes
    if (HOME || moonOpen) {
      var mr = W < 240 ? 6 : 9;
      // phones: top right, clear of the headline; wider screens: upper left at home
      // phones: top right, just below the bar; wider screens: upper left at home
      var phone = W < 240, mxp = HOME && !phone ? W * 0.14 : W * 0.84;
      var myArt = HOME && phone ? (NAV_PX + 26) / S : H * (HOME ? 0.16 : 0.2);
      ctx.drawImage(moonArt(mr), Math.round(mxp - mr - 4), Math.round(myArt - mr - 4));
    }

    // the lakeshore at twilight
    dev = null;
    if (HOME && horizon - 90 < H) drawLandscape(horizon, sy);

    // the campfire at the end
    camp = null;
    if (HOME && geo && geo.camp) drawCamp(dt);

    // fireflies near whichever ground is on screen
    var zone = dev ? dev.shore : camp ? camp.ground : null;
    if (!reduce && zone != null) for (i = 0; i < flies.length; i++) {
      var fl = flies[i];
      fl.ox = Math.sin(time * fl.s + fl.p) * 6; fl.oy = Math.cos(time * fl.s * 1.3 + fl.p) * 4;
      var fy = zone - fl.dy + fl.oy, fx = fl.x + fl.ox;
      if (fy < 0 || fy > H) continue;
      var glow = 0.5 + 0.5 * Math.sin(time * 2 + fl.p * 3);
      ctx.fillStyle = rgb(GOLD, 0.85 * glow); ctx.fillRect(fx | 0, fy | 0, 1, 1);
      ctx.fillStyle = rgb(GOLD, 0.2 * glow); ctx.fillRect((fx | 0) - 1, fy | 0, 3, 1); ctx.fillRect(fx | 0, (fy | 0) - 1, 1, 3);
    }

    drawRockets(dt, k60);

    // ----- front layer: the drone and things in flight -----
    if (fctx) fctx.clearRect(0, 0, W, H);
    var g = fctx || ctx;
    if (HOME) {
      updateDrone(dt);
      for (i = trail.length - 1; i >= 0; i--) { var tr = trail[i]; tr.life -= dt * 2.2; tr.y += 0.2 * k60; if (tr.life <= 0) trail.splice(i, 1); }
      drawDrone(g);
    }
    drawBursts(g, dt, k60);
    for (i = zs.length - 1; i >= 0; i--) {
      var z = zs[i]; z.life -= dt; z.y -= 0.12 * k60; z.x += Math.sin(time * 2 + i) * 0.05;
      if (z.life <= 0) { zs.splice(i, 1); continue; }
      g.globalAlpha = clamp(z.life / 1.6, 0, 1); g.drawImage(glyph("z", CREAM), z.x | 0, z.y | 0); g.globalAlpha = 1;
    }
    var busy = bursts.length || rockets.length || sparksFw.length || drone.flight || camY !== scrollY;
    // touch devices drop to 30 fps while nothing moves on screen, to save battery
    FRAME_MS = HOME && (!COARSE || busy || now - lastScrollT < 500) ? 1000 / 60 : 1000 / 30;
    if ((!reduce || busy) && !d.hidden && !paused) requestFrame();
  }

  function drawLandscape(horizon, sy) {
    // no cursor parallax: the scene holds still under the pointer; depth comes from the scroll
    var level = Math.min(4, Math.round(t * 5));
    var far = tinted("far", level), near = tinted("near", level);
    var nearTop = Math.round(Math.max(H + 4 - NEAR.h, geo ? geo.nearMin : 0) + sy * 0.95);
    var shoreTop = nearTop + NEAR.shore;
    if (far) {
      var fx = Math.round((W - far.width) / 2), fy = horizon - far.height;
      ctx.drawImage(far, fx, fy);
      if (fx > 0) { ctx.drawImage(far, fx - far.width, fy); ctx.drawImage(far, fx + far.width, fy); }
    }
    drawLake(horizon, shoreTop + 8 - horizon);
    if (shoreTop + 8 < H) { ctx.fillStyle = rgb(mix(GROUND, INK, t)); ctx.fillRect(0, shoreTop + 8, W, H); }
    if (!near) return;
    var ox = 0, mw = NEAR.splitR - NEAR.splitL, sh = NEAR.h - NEAR.stripY;
    // the open shore, tiled across the width; then the left pines and the developer's corner
    for (var x = (((ox % mw) + mw) % mw) - mw; x < W; x += mw) ctx.drawImage(near, NEAR.splitL, NEAR.stripY, mw, sh, x, nearTop + NEAR.stripY, mw, sh);
    var rw = NEAR.w - NEAR.splitR, rx = W - rw + ox;
    if (W >= 240) ctx.drawImage(near, 0, 0, NEAR.splitL, NEAR.h, Math.min(0, W - rw - NEAR.splitL) + ox, nearTop, NEAR.splitL, NEAR.h);
    ctx.drawImage(near, NEAR.splitR, 0, rw, NEAR.h, rx, nearTop, rw, NEAR.h);
    var hx = rx + NEAR.headX - NEAR.splitR, hy = nearTop + NEAR.headY;
    dev = { x: hx, y: hy, shore: shoreTop };
    // the handheld's glow on the developer's face
    var gx = rx + NEAR.glowX - NEAR.splitR, gy = nearTop + NEAR.glowY, flick = reduce ? 0.8 : 0.7 + 0.3 * Math.sin(time * 7) * Math.sin(time * 2.3);
    var halo = ctx.createRadialGradient(gx, gy, 0, gx, gy, 9);
    halo.addColorStop(0, "rgba(255,196,120," + (0.22 * flick).toFixed(3) + ")");
    halo.addColorStop(1, "rgba(255,196,120,0)");
    ctx.globalCompositeOperation = "lighter";
    ctx.fillStyle = halo; ctx.fillRect(gx - 9, gy - 9, 18, 18);
    ctx.globalCompositeOperation = "source-over";
  }
  function drawLake(lakeTop, lakeH) {
    if (lakeTop >= H || lakeH <= 0) return;
    var pal = paletteAt(step / 32);
    var srcTop = Math.max(0, lakeTop - 2 - Math.round((lakeH - 1) * 1.1)), srcH = lakeTop - 1 - srcTop;
    if (srcH > 0) {
      reflC = reflC || cv(W, srcH);
      if (reflC.width !== W || reflC.height < srcH) { reflC.width = W; reflC.height = Math.max(srcH, reflC.height); }
      reflC.getContext("2d").drawImage(back, 0, srcTop, W, srcH, 0, 0, W, srcH);
      for (var r = 0; r < lakeH; r++) {
        var src = lakeTop - 2 - Math.round(r * 1.1);
        if (src < srcTop) break;
        var off = reduce ? 0 : Math.round(Math.sin(time * 1.6 + r * 0.55) * (0.5 + r * 0.04));
        ctx.drawImage(reflC, 0, src - srcTop, W, 1, off, lakeTop + r, W, 1);
      }
    }
    ctx.fillStyle = rgb(mix(pal[2], pal[1], 0.5), 0.38); ctx.fillRect(0, lakeTop, W, lakeH);
    ctx.fillStyle = rgb(mix(GLOW, pal[4], 0.4 + t * 0.6), 0.28); ctx.fillRect(0, lakeTop, W, 1);
    var ga = 0.45 * (1 - t);
    if (ga > 0.03) for (var gI = 0; gI < 16; gI++) {
      var gy = lakeTop + 2 + ((gI * 7 + Math.floor(time * 3)) % Math.max(3, lakeH - 3));
      var gw = 2 + (gI % 3) * 2, gx = Math.round(W * (0.2 + (gI * 0.137) % 0.6) + Math.sin(gI * 1.7 + time * 0.8) * 6);
      ctx.fillStyle = rgb(GLOW, ga * (1 - (gy - lakeTop) / lakeH)); ctx.fillRect(gx, gy, gw, 1);
    }
  }

  // The campfire: the developer and the drone end the night by the fire. camp.png is drawn
  // around an unlit fire ring; the flames, glow and sparks are animated on top of it.
  var CAMP = { fireX: 0.499, fireY: 0.844, rest: 0.05 };
  function drawCamp(dt) {
    var c = geo.camp, base = vy(c.bottom), img = tinted("camp", 0);
    var ih = img ? img.height : 70, top = Math.round(base - ih - 2);
    if (top > H + 4) return;
    var iw = img ? img.width : W, ix = Math.round((W - iw) / 2);
    var fx = Math.round(ix + iw * CAMP.fireX), fy = Math.round(top + ih * CAMP.fireY);
    var groundY = fy + 6;
    camp = { fire: [fx, fy], ground: groundY - 10, rest: [fx + Math.round(iw * CAMP.rest), fy - 9] };
    // dark ground under and beside the scene, so it never floats
    ctx.fillStyle = rgb(hex("#0d0710")); ctx.fillRect(0, Math.round(top + ih * 0.88), W, H);
    var fr = reduce ? 0 : Math.floor(time * 10) % 4, pulse = fr % 2;
    // the fire's glow on the ground, behind everything
    [[46, 0.125, 0.1], [30, 0.25, 0.18], [16, 0.5, 0.3]].forEach(function (ring) {
      var rad = ring[0] + pulse;
      for (var j = -rad / 2; j <= rad / 2; j++) for (var i = -rad; i <= rad; i++) {
        if ((i * i) / (rad * rad) + (j * j) / (rad * rad / 4) > 1 || th(fx + i, fy + j) >= ring[1]) continue;
        ctx.fillStyle = rgb(hex("#ff8a4c"), ring[2]); ctx.fillRect(fx + i, fy + 2 + j, 1, 1);
      }
    });
    if (img) {
      ctx.drawImage(img, ix, top);
      if (ix > 0) { ctx.fillStyle = rgb(hex("#0d0710")); ctx.fillRect(0, Math.round(top + ih * 0.9), ix, H); ctx.fillRect(ix + iw, Math.round(top + ih * 0.9), W, H); }
    }
    // flames, twice the sprite size to match the scene
    ctx.drawImage(fireArt[fr], fx - 11, fy - 26, 22, 28);
    if (!reduce && Math.random() < dt * 34) sparks.push({ x: fx + (Math.random() * 10 - 5), y: fy - 24, vy: -0.45 - Math.random() * 0.5, life: 1 });
    for (var s = sparks.length - 1; s >= 0; s--) {
      var sp = sparks[s]; sp.y += sp.vy * dt * 60; sp.x += Math.sin(time * 4 + s) * 0.2 * dt * 60; sp.life -= dt * 0.7;
      if (sp.life <= 0) { sparks.splice(s, 1); continue; }
      ctx.fillStyle = rgb(GOLD, sp.life); ctx.fillRect(sp.x | 0, sp.y | 0, 1, 1);
    }
  }
  function drawRockets(dt, k60) {
    for (var i = rockets.length - 1; i >= 0; i--) {
      var r = rockets[i];
      r.t += dt;
      if (r.t < 0) continue;
      if (r.t < r.fuse) {
        r.y += r.vy * k60;
        ctx.fillStyle = rgb(CREAM); ctx.fillRect(r.x | 0, r.y | 0, 1, 2);
        for (var q = 1; q < 7; q++) { ctx.fillStyle = rgb(AMBER, 1 - q / 7); ctx.fillRect(r.x | 0, (r.y | 0) + 1 + q, 1, 1); }
      } else {
        burst(r.x, r.y, 36, [hex("#ffd27a"), CORAL, ROSE], 1.3, 1.3, sparksFw);
        rockets.splice(i, 1);
      }
    }
    for (var j = sparksFw.length - 1; j >= 0; j--) {
      var p = sparksFw[j];
      p.vx *= Math.pow(0.985, k60); p.vy = p.vy * Math.pow(0.985, k60) + 0.035 * k60;
      p.x += p.vx * k60; p.y += p.vy * k60; p.life -= dt;
      if (p.life <= 0) { sparksFw.splice(j, 1); continue; }
      if (p.life < p.max * 0.3 && Math.random() < 0.4) continue;
      ctx.fillStyle = rgb(p.c, clamp(p.life / p.max * 1.4, 0, 1)); ctx.fillRect(p.x | 0, p.y | 0, 1, 1);
    }
  }
  function drawBursts(g, dt, k60) {
    for (var i = bursts.length - 1; i >= 0; i--) {
      var b = bursts[i];
      b.x += b.vx * k60; b.y += b.vy * k60; b.vy += 0.06 * k60; b.life -= dt * 0.9;
      if (b.life <= 0) { bursts.splice(i, 1); continue; }
      var a = clamp(b.life / (b.max || 1), 0, 1);
      g.fillStyle = rgb(b.c, a); g.fillRect(b.x | 0, b.y | 0, 1, 1);
      if (a > 0.5) { g.fillRect((b.x | 0) - 1, b.y | 0, 3, 1); g.fillRect(b.x | 0, (b.y | 0) - 1, 1, 3); }
    }
  }

  // Inner pages: pause once the sky has scrolled away.
  if (!HOME && "IntersectionObserver" in window) {
    var topEl = d.querySelector(".page-hero, .doc-head");
    if (topEl) new IntersectionObserver(function (es) { paused = !es[0].isIntersecting; if (!paused) requestFrame(); }, { rootMargin: "240px 0px 0px 0px" }).observe(topEl);
  }
  d.addEventListener("visibilitychange", function () { if (!d.hidden && !paused) requestFrame(); });
  var palette = d.querySelector("[data-palette]");
  if (palette && window.MutationObserver) new MutationObserver(function () {
    paused = palette.open;
    if (!paused) requestFrame();
  }).observe(palette, { attributes: true, attributeFilter: ["open"] });

  resize(true);
  loadArt();
  requestFrame();
})();
