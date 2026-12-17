/* Analyticeeswarar — abhishekam: pouring offerings over the Lingam.
 * A drawn effect on the picture of the stone. Nothing is recorded or sent.
 *
 * Abhishekam.init(canvas, offerings)   offerings: the list in pooja/steps.json
 * Abhishekam.setStage(name)            "alankaram" | "bare" | "vibhuti" (the picture shown)
 * Abhishekam.setOffering(id)           what the next pouring will be
 * Abhishekam.enable(true|false)        whether pressing the stone pours
 * Abhishekam.wipe()                    wipe the stone and the basin clean
 * Abhishekam.start() / .stop()         pour / stop (used by the Hold to pour button)
 * Abhishekam.aarti(true|false)        the lamp circles the Lingam: three times clockwise, then three times anticlockwise
 * Abhishekam.onRound(fn)              fn(n, done) is called each time the lamp completes a round (1 to 6); done after the sixth
 */
(function () {
  "use strict";

  var PICTURES = { alankaram: "assets/lingam-800.jpg?v=2", bare: "assets/lingam-bare-800.jpg?v=2",
                   vibhuti: "assets/lingam-vibhuti-800.jpg?v=2" };
  // Where things are in the picture, as fractions of its size
  var G = { cx: 0.500, top: 0.157, domeBase: 0.272, hw: 0.123, base: 0.569, baseRy: 0.022,
            poolY: 0.568, poolRx: 0.300, poolRy: 0.052,
            spoutA: [0.800, 0.574], spoutB: [0.944, 0.588], floor: 0.86, lip: 0.040 };
  var domeH = G.domeBase - G.top;
  var WATER = [200, 230, 255];

  var canvas, ctx, S, coat, cctx, wet, wctx;
  var images = {}, stage = "alankaram", from = "alankaram", fade = 1;
  var kinds = {}, kind = null, enabled = false, pouring = false, wiping = false;
  var running = false, last = 0, wetLeft = 0, vessel = 0;
  var drops = [], falling = [], pool = { level: 0, rgb: [255, 253, 246], flow: 0 };
  // The lamp waved before the Lingam: an upright circle, an O, clockwise as the visitor sees it.
  var aar = { on: false, th: 0, prog: 0, rounds: 0, glow: 0, trail: [], cb: null };
  var TURN = 2 * Math.PI, EACH_WAY = 3;   // three rounds clockwise, then three anticlockwise
  var AAR = { cx: 0.500, cy: 0.400, r: 0.150, ms: 5200 };   // an upright circle before the stone; a round in 5.2 seconds

  function px(v) { return v * S; }
  function rgba(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + a + ")"; }
  function mix(a, b, m) { return [a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, a[2] + (b[2] - a[2]) * m]; }

  function lingamPath(c) {
    c.beginPath();
    c.moveTo(px(G.cx - G.hw), px(G.base));
    c.lineTo(px(G.cx - G.hw), px(G.domeBase));
    c.ellipse(px(G.cx), px(G.domeBase), px(G.hw), px(domeH), 0, Math.PI, 2 * Math.PI);
    c.lineTo(px(G.cx + G.hw), px(G.base));
    c.ellipse(px(G.cx), px(G.base), px(G.hw), px(G.baseRy), 0, 0, Math.PI);
    c.closePath();
  }

  function drawPicture(c) {
    var a = images[from], b = images[stage];
    if (a && a.complete && a.naturalWidth) { c.drawImage(a, 0, 0, S, S); }
    if (b && b.complete && b.naturalWidth) {
      c.globalAlpha = fade;
      c.drawImage(b, 0, 0, S, S);
      c.globalAlpha = 1;
    }
  }

  function spawn(n) {
    for (var i = 0; i < n; i++) {
      drops.push({ k: kind, u: Math.random() * 2 - 1, a: 0.03, stage: 0, vy: 0,
                   sp: (0.75 + Math.random() * 0.6) * kind.speed,
                   x: px(G.cx), y: px(G.top), ox: px(G.cx), oy: px(G.top) });
    }
  }

  function step(k) {
    var arrived = 0;
    for (var i = drops.length - 1; i >= 0; i--) {
      var d = drops[i];
      d.ox = d.x; d.oy = d.y;
      if (d.stage === 0) {                                   // over the dome
        d.a += (0.030 + 0.055 * d.a) * k * d.sp;
        if (d.a >= Math.PI / 2) { d.a = Math.PI / 2; d.stage = 1; d.vy = 0.0035 * d.sp; }
        d.x = px(G.cx + d.u * G.hw * 0.97 * Math.sin(d.a));
        d.y = px(G.domeBase - domeH * Math.cos(d.a));
      } else {                                               // down the faces
        d.vy += 0.00030 * k * d.k.speed;
        d.y += px(d.vy) * k;
        if (d.y >= px(G.base + G.baseRy * Math.sqrt(Math.max(0, 1 - d.u * d.u)))) {
          arrived++;
          if (d.k.clear) {
            pool.level = Math.max(0, pool.level - 0.0022 * d.k.wash);
          } else {
            pool.rgb = pool.level < 0.03 ? d.k.rgb.slice() : mix(pool.rgb, d.k.rgb, 0.03);
            pool.level = Math.min(1, pool.level + 0.0035);
          }
          drops.splice(i, 1);
        }
      }
    }
    pool.flow += ((arrived > 0 ? 1 : 0) - pool.flow) * 0.04 * k;
    if (pool.flow > 0.08 && Math.random() < 0.5 * pool.flow * k) {
      falling.push({ x: px(G.spoutB[0]) + (Math.random() - 0.5) * px(0.004), y: px(G.spoutB[1]), vy: px(0.002),
                     c: mix(WATER, pool.rgb, pool.level), m: pool.level });
    }
    for (var j = falling.length - 1; j >= 0; j--) {
      var f = falling[j];
      f.vy += px(0.00045) * k; f.y += f.vy * k;
      if (f.y > px(G.floor)) { falling.splice(j, 1); }
    }
    if (wiping) {
      pool.level *= Math.pow(0.90, k);
      if (pool.level < 0.004) { pool.level = 0; }
    }
  }

  function drawVessel(unit, alpha) {
    // the lip of a brass vessel, entering from above
    var cx = px(G.cx), lip = px(G.lip);
    ctx.save();
    ctx.globalAlpha = alpha;
    var g = ctx.createRadialGradient(cx + 22 * unit, -8 * unit, 4 * unit, cx + 34 * unit, -22 * unit, 62 * unit);
    g.addColorStop(0, "#f3cf7a"); g.addColorStop(0.45, "#b9822a"); g.addColorStop(1, "#5a3a0c");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx + 40 * unit, -26 * unit, 58 * unit, 0, 2 * Math.PI);          // the belly, mostly above the picture
    ctx.fill();
    ctx.beginPath();                                                          // the neck, tilted toward the stone
    ctx.moveTo(cx + 2 * unit, 8 * unit);
    ctx.lineTo(cx - 9 * unit, lip - 3 * unit);
    ctx.lineTo(cx + 12 * unit, lip + 3 * unit);
    ctx.lineTo(cx + 34 * unit, 22 * unit);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = "#f6dc96"; ctx.lineWidth = 3 * unit; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(cx - 10 * unit, lip - 3.5 * unit); ctx.lineTo(cx + 13 * unit, lip + 3.5 * unit); ctx.stroke();
    ctx.restore();
  }

  function aartiPos(th) {
    // th = 0 at the top, then right, bottom, left: clockwise on the screen, in the plane facing the visitor
    return { x: px(AAR.cx + AAR.r * Math.sin(th)), y: px(AAR.cy - AAR.r * Math.cos(th)), s: 1, behind: false };
  }

  function flame(x, y, h, w, unit, t, seed) {
    var sway = Math.sin(t / 140 + seed) * 2.2 * unit;
    h *= 0.92 + 0.08 * Math.sin(t / 85 + seed * 2);
    var fg = ctx.createLinearGradient(x, y + 2 * unit, x, y - h);
    fg.addColorStop(0, "rgba(255,246,190,1)"); fg.addColorStop(0.4, "rgba(255,190,60,0.95)"); fg.addColorStop(1, "rgba(255,90,20,0)");
    ctx.fillStyle = fg;
    ctx.beginPath();
    ctx.moveTo(x, y + 2 * unit);
    ctx.bezierCurveTo(x - w, y - h * 0.25, x - w * 0.5 + sway, y - h * 0.7, x + sway, y - h);
    ctx.bezierCurveTo(x + w * 0.5 + sway, y - h * 0.7, x + w, y - h * 0.25, x, y + 2 * unit);
    ctx.fill();
  }

  // The deepa-aarti lamp: a brass plate with five flames, as it is waved in the temple.
  function drawFlame(x, y, sc, unit, t, a) {
    var u = unit * sc;
    ctx.save();
    ctx.globalAlpha = a;
    // the plate
    var g = ctx.createLinearGradient(x - 34 * u, y, x + 34 * u, y + 10 * u);
    g.addColorStop(0, "#f2d17f"); g.addColorStop(0.5, "#b8832b"); g.addColorStop(1, "#5c3a0e");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.ellipse(x, y + 6 * u, 36 * u, 9 * u, 0, 0, Math.PI);
    ctx.lineTo(x + 12 * u, y + 17 * u); ctx.lineTo(x - 12 * u, y + 17 * u);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#f6dc96";
    ctx.beginPath(); ctx.ellipse(x, y + 6 * u, 36 * u, 6.5 * u, 0, 0, 2 * Math.PI); ctx.fill();
    ctx.fillStyle = "#3a2208";
    ctx.beginPath(); ctx.ellipse(x, y + 6 * u, 31 * u, 4.6 * u, 0, 0, 2 * Math.PI); ctx.fill();
    // the light of the five flames
    ctx.globalCompositeOperation = "lighter";
    var gl = ctx.createRadialGradient(x, y - 22 * u, 2 * u, x, y - 22 * u, 110 * u);
    gl.addColorStop(0, "rgba(255,190,90,0.6)"); gl.addColorStop(1, "rgba(255,120,30,0)");
    ctx.fillStyle = gl; ctx.fillRect(x - 130 * u, y - 150 * u, 260 * u, 200 * u);
    ctx.globalCompositeOperation = "source-over";
    // the flames, the middle one tallest
    var off = [-26, -13, 0, 13, 26], hh = [26, 33, 40, 33, 26];
    for (var q = 0; q < 5; q++) { flame(x + off[q] * u, y + 4 * u + Math.abs(off[q]) * 0.12 * u, hh[q] * u, 8 * u, 1, t, q * 1.7 + x * 0.01); }
    ctx.restore();
  }

  function drawAarti(unit, t, behindPass) {
    if (aar.glow < 0.01 && aar.trail.length === 0) { return; }
    // the fire leaves a fading ring of light behind it
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (var q = 0; q < aar.trail.length; q++) {
      var tp = aar.trail[q];
      if (tp.behind !== behindPass) { continue; }
      var f = (q + 1) / aar.trail.length;
      var tg = ctx.createRadialGradient(tp.x, tp.y - 14 * unit, 1, tp.x, tp.y - 14 * unit, 26 * unit * tp.s);
      tg.addColorStop(0, "rgba(255,170,60," + (0.34 * f * f * aar.glow).toFixed(3) + ")");
      tg.addColorStop(1, "rgba(255,110,20,0)");
      ctx.fillStyle = tg; ctx.fillRect(tp.x - 30 * unit, tp.y - 46 * unit, 60 * unit, 60 * unit);
    }
    ctx.restore();
    var p = aartiPos(aar.th);
    if (p.behind !== behindPass) { return; }
    if (!behindPass) {
      // the lamplight on the stone
      ctx.save();
      lingamPath(ctx); ctx.clip();
      ctx.globalCompositeOperation = "lighter";
      var lg = ctx.createRadialGradient(p.x, p.y - 20 * unit, 4 * unit, p.x, p.y - 20 * unit, 0.26 * S);
      lg.addColorStop(0, "rgba(255,185,90," + (0.34 * aar.glow).toFixed(3) + ")");
      lg.addColorStop(1, "rgba(255,120,40,0)");
      ctx.fillStyle = lg; ctx.fillRect(0, 0, S, S);
      ctx.restore();
    }
    drawFlame(p.x, p.y, p.s, unit, t, Math.min(1, aar.glow * 1.6));
  }

  function draw(t) {
    var unit = S / 800;
    ctx.globalCompositeOperation = "source-over";
    drawPicture(ctx);

    // the basin: offerings gather, water clears them
    if (pool.level > 0.01 || pool.flow > 0.02) {
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(px(G.cx), px(G.poolY), px(G.poolRx), px(G.poolRy), 0, 0, 2 * Math.PI);
      ctx.clip();
      ctx.fillStyle = rgba(pool.rgb, (0.88 * pool.level).toFixed(3));
      ctx.fillRect(0, 0, S, S);
      ctx.strokeStyle = rgba(mix(WATER, pool.rgb, pool.level * 0.6), (0.25 * pool.flow).toFixed(3));
      ctx.lineWidth = 1.5 * unit;
      for (var r = 0; r < 3; r++) {                           // ripples spreading from the stone
        var ph = ((t / 900) + r / 3) % 1;
        ctx.beginPath();
        ctx.ellipse(px(G.cx), px(G.poolY), px(G.hw + (G.poolRx - G.hw) * ph),
                    px(G.baseRy + (G.poolRy - G.baseRy) * ph), 0, 0, 2 * Math.PI);
        ctx.stroke();
      }
      ctx.restore();
    }

    drawAarti(unit, t, true);                                // the lamp, while it is behind the stone

    // the stone stands in front of the back of the basin
    ctx.save();
    lingamPath(ctx);
    ctx.clip();
    drawPicture(ctx);
    ctx.drawImage(coat, 0, 0);
    wctx.globalCompositeOperation = "destination-out";       // water trails thin out behind each drop
    wctx.fillStyle = "rgba(0,0,0,0.085)";
    wctx.fillRect(0, 0, S, S);
    wctx.globalCompositeOperation = "source-over";
    wctx.lineCap = ctx.lineCap = cctx.lineCap = "round";
    for (var i = 0; i < drops.length; i++) {
      var d = drops[i];
      if (d.k.clear) {
        wctx.strokeStyle = rgba(mix([185, 215, 240], d.k.rgb, 0.5), 0.55); wctx.lineWidth = 2.2 * unit;
        wctx.beginPath(); wctx.moveTo(d.ox, d.oy); wctx.lineTo(d.x, d.y); wctx.stroke();
        cctx.globalCompositeOperation = "destination-out";   // and wash away what clings
        cctx.strokeStyle = "rgba(0,0,0," + (0.22 * d.k.wash).toFixed(3) + ")"; cctx.lineWidth = 13 * unit;
      } else {
        ctx.strokeStyle = rgba(d.k.rgb, d.k.alpha); ctx.lineWidth = d.k.width * unit;
        ctx.beginPath(); ctx.moveTo(d.ox, d.oy); ctx.lineTo(d.x, d.y); ctx.stroke();
        cctx.globalCompositeOperation = "source-over";       // it clings to the stone
        cctx.strokeStyle = rgba(d.k.rgb, d.k.cling); cctx.lineWidth = 15 * unit;
      }
      cctx.beginPath(); cctx.moveTo(d.ox, d.oy); cctx.lineTo(d.x, d.y); cctx.stroke();
    }
    ctx.globalCompositeOperation = "lighter";
    ctx.globalAlpha = 0.8;
    ctx.drawImage(wet, 0, 0);
    ctx.globalAlpha = 1;
    ctx.restore();
    ctx.globalCompositeOperation = "source-over";
    drawAarti(unit, t, false);                               // and in front of it

    cctx.globalCompositeOperation = "destination-out";       // what clings slowly thins
    cctx.fillStyle = "rgba(0,0,0," + (wiping ? 0.09 : 0.006) + ")";
    cctx.fillRect(0, 0, S, S);

    // the stream from the vessel
    if (vessel > 0.02) { drawVessel(unit, Math.min(1, vessel)); }
    if (pouring && kind) {
      var w = (kind.clear ? 7 : 9) * unit, top = px(G.lip), bottom = px(G.top) + 2 * unit, n = 10;
      ctx.beginPath();
      for (var s = 0; s <= n; s++) {
        ctx.lineTo(px(G.cx) - w * (0.5 + 0.5 * s / n) + Math.sin(t / 70 + s * 0.9) * 1.2 * unit, top + (bottom - top) * s / n);
      }
      for (var s2 = n; s2 >= 0; s2--) {
        ctx.lineTo(px(G.cx) + w * (0.5 + 0.5 * s2 / n) + Math.sin(t / 70 + s2 * 0.9) * 1.2 * unit, top + (bottom - top) * s2 / n);
      }
      ctx.closePath();
      ctx.fillStyle = rgba(kind.rgb, kind.clear ? 0.50 : 0.95);
      ctx.fill();
      if (kind.clear) {                                       // a bright thread inside the water
        ctx.strokeStyle = "rgba(255,255,255,0.55)"; ctx.lineWidth = 1.5 * unit;
        ctx.beginPath(); ctx.moveTo(px(G.cx) - 1.5 * unit, top); ctx.lineTo(px(G.cx) - 1.5 * unit, bottom); ctx.stroke();
      }
      ctx.fillStyle = rgba(kind.rgb, kind.clear ? 0.55 : 0.9);
      for (var b = 0; b < 5; b++) {                           // splash where it meets the stone
        var ang = Math.PI * (1.05 + 0.9 * Math.random()), rad = (6 + 14 * Math.random()) * unit;
        ctx.beginPath();
        ctx.arc(px(G.cx) + Math.cos(ang) * rad, px(G.top) + Math.sin(ang) * rad * 0.6 + 3 * unit,
                (1 + Math.random() * 1.6) * unit, 0, 2 * Math.PI);
        ctx.fill();
      }
    }

    // out through the spout
    if (pool.flow > 0.03) {
      ctx.strokeStyle = rgba(mix(WATER, pool.rgb, pool.level), Math.min(0.9, (0.35 + 0.55 * pool.level) * pool.flow * 1.4).toFixed(3));
      ctx.lineWidth = 5 * unit; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(px(G.spoutA[0]), px(G.spoutA[1])); ctx.lineTo(px(G.spoutB[0]), px(G.spoutB[1])); ctx.stroke();
    }
    for (var j = 0; j < falling.length; j++) {
      var f = falling[j];
      ctx.strokeStyle = rgba(f.c, (0.45 + 0.45 * f.m).toFixed(3));
      ctx.lineWidth = 3 * unit; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(f.x, f.y - Math.min(18 * unit, f.vy * 2.2)); ctx.lineTo(f.x, f.y); ctx.stroke();
    }
  }

  function frame(t) {
    var k = Math.min(3, (t - last) / 16.7) || 1;
    last = t;
    if (fade < 1) { fade = Math.min(1, fade + k / 85); }                  // about a second and a half
    vessel += ((pouring ? 1.2 : 0) - vessel) * 0.12 * k;
    aar.glow += ((aar.on ? 1 : 0) - aar.glow) * 0.05 * k;
    if (aar.on) {
      var full = 2 * EACH_WAY * TURN, done = false;
      aar.prog += Math.min(50, t - (frame.prev || t)) * TURN / AAR.ms;
      if (aar.prog >= full) { aar.prog = full; aar.on = false; done = true; }
      aar.th = aar.prog <= EACH_WAY * TURN ? aar.prog : full - aar.prog;   // forward, then back the other way
      var pos = aartiPos(aar.th);
      aar.trail.push(pos);
      if (aar.trail.length > 70) { aar.trail.shift(); }
      var rn = Math.min(2 * EACH_WAY, Math.floor(aar.prog / TURN + 1e-9));
      if (rn !== aar.rounds || done) { aar.rounds = rn; if (aar.cb) { aar.cb(rn, done); } }
    } else if (aar.trail.length) {
      aar.trail.shift();
    }
    frame.prev = t;
    if (pouring && kind) { spawn(Math.round((kind.clear ? 8 : 5) * k)); }
    step(k);
    if (!pouring && drops.length === 0 && !wiping) { pool.level = Math.max(0, pool.level - 0.0006 * k); }
    draw(t);
    wetLeft = pouring || drops.length ? 40 : wetLeft - 1;                 // let the last trails fade out
    if (wiping) { wipeLeft -= k; if (wipeLeft <= 0) { wiping = false; } }
    if (pouring || drops.length || falling.length || pool.flow > 0.01 || pool.level > 0.001 ||
        wetLeft > 0 || fade < 1 || wiping || vessel > 0.02 || aar.on || aar.glow > 0.01 || aar.trail.length) {
      requestAnimationFrame(frame);
    } else {
      running = false;
      draw(t);
    }
  }
  var wipeLeft = 0;

  function wake() { if (!running && ctx) { running = true; last = performance.now(); frame.prev = 0; requestAnimationFrame(frame); } }
  function start() { if (enabled && kind) { pouring = true; wake(); } }
  function stop() { pouring = false; }

  function init(el, offerings) {
    canvas = el;
    ctx = canvas.getContext("2d");
    S = Math.round(Math.min(1600, 800 * Math.min(2, window.devicePixelRatio || 1)));
    canvas.width = canvas.height = S;
    coat = document.createElement("canvas"); coat.width = coat.height = S; cctx = coat.getContext("2d");
    wet = document.createElement("canvas"); wet.width = wet.height = S; wctx = wet.getContext("2d");
    (offerings || []).forEach(function (o) {
      kinds[o.id] = { id: o.id, rgb: o.rgb, clear: !!o.clear, wash: o.wash === undefined ? 1 : o.wash,
                      alpha: o.alpha === undefined ? 0.85 : o.alpha, cling: o.cling === undefined ? 0.3 : o.cling,
                      speed: o.speed === undefined ? 1 : o.speed, width: o.width === undefined ? 4 : o.width };
    });
    Object.keys(PICTURES).forEach(function (name) {
      var im = new Image();
      im.onload = function () { if (!running) { draw(performance.now()); } };
      im.src = PICTURES[name];
      images[name] = im;
    });
    canvas.addEventListener("pointerdown", function (e) {
      if (!enabled) { return; }
      e.preventDefault();
      try { canvas.setPointerCapture(e.pointerId); } catch (x) {}
      start();
    });
    ["pointerup", "pointercancel", "lostpointercapture", "blur"].forEach(function (n) { canvas.addEventListener(n, stop); });
    canvas.addEventListener("contextmenu", function (e) { if (enabled) { e.preventDefault(); } });
    canvas.addEventListener("keydown", function (e) {
      if (enabled && (e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); start(); }
    });
    canvas.addEventListener("keyup", function (e) { if (e.key === " " || e.key === "Enter") { stop(); } });
  }

  window.Abhishekam = {
    init: init,
    start: start,
    stop: stop,
    setStage: function (name) {
      if (name === stage || !PICTURES[name]) { return; }
      from = stage; stage = name; fade = 0; wake();
    },
    setOffering: function (id) { kind = kinds[id] || kind; },
    enable: function (on) {
      enabled = !!on;
      if (!enabled) { stop(); }
      if (canvas) { canvas.style.cursor = enabled ? "pointer" : "default"; }
    },
    wipe: function () { wiping = true; wipeLeft = 70; wake(); },
    aarti: function (on) {
      aar.on = !!on;
      wake();
    },
    aartiReset: function () { aar.th = 0; aar.prog = 0; aar.rounds = 0; aar.trail = []; },
    onRound: function (fn) { aar.cb = fn; }
  };
})();
