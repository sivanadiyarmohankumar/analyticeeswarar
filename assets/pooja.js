/* Analyticeeswarar — pooja: sixteen steps, one for each face of the Lingam.
 * The founder's own steps. Offered in the mind; nothing is recorded or sent.
 */
(function () {
  "use strict";

  var STEPS = [];  // loaded from pooja/steps.json
  var CHANT_STEP = 13;
  var LAMP_STEP = 12;   // step 13: the lamp is waved before the Lingam, clockwise
  var HEX = "0123456789abcdef";

  var i = -1, chants = 0;
  var OFFERINGS = [];   // what may be poured in the abhishekam, from pooja/steps.json
  var POUR_STEPS = { 5: true, 6: true };   // steps 6 and 7 pour; step 6 goes through offerings 1-15, step 7 pours the last
  var seq = 0;                              // which offering is chosen in step 6
  var wasPouring = false;
  function $(id) { return document.getElementById(id); }

  function lastIndex() { return OFFERINGS.length - 1; }

  // Step 6 offers 1 to 15 one at a time, in order; step 7 offers the last (the holy water of the full pot).
  function showOffering() {
    var n = i === 6 ? lastIndex() : seq;
    var o = OFFERINGS[n];
    if (!o) return;
    window.Abhishekam.setOffering(o.id);
    $("pour-name").textContent = (n + 1) + " of " + OFFERINGS.length + " · " + o.en;
    $("pour-prev").hidden = i === 6;
    $("pour-next").hidden = i === 6;
    $("pour-prev").disabled = seq === 0;
    $("pour-next").disabled = seq >= lastIndex() - 1;
  }

  function buildTray() {
    var tray = $("tray");
    var name = document.createElement("p");
    name.id = "pour-name";
    name.className = "pour-name";
    name.setAttribute("aria-live", "polite");
    tray.appendChild(name);
    var row = document.createElement("div");
    row.className = "pour-row";
    var prev = document.createElement("button");
    prev.type = "button"; prev.id = "pour-prev"; prev.textContent = "‹ Previous";
    prev.addEventListener("click", function () { if (seq > 0) { seq -= 1; showOffering(); } });
    var next = document.createElement("button");
    next.type = "button"; next.id = "pour-next"; next.textContent = "Next offering ›";
    next.addEventListener("click", function () { if (seq < lastIndex() - 1) { seq += 1; showOffering(); } });
    var hold = document.createElement("button");
    hold.type = "button";
    hold.id = "pour";
    hold.textContent = "Hold to pour";
    hold.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      try { hold.setPointerCapture(e.pointerId); } catch (x) {}
      window.Abhishekam.start();
    });
    ["pointerup", "pointercancel", "lostpointercapture", "blur"].forEach(function (n) {
      hold.addEventListener(n, window.Abhishekam.stop);
    });
    hold.addEventListener("keydown", function (e) {
      if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); window.Abhishekam.start(); }
    });
    hold.addEventListener("keyup", window.Abhishekam.stop);
    hold.addEventListener("contextmenu", function (e) { e.preventDefault(); });
    row.appendChild(prev); row.appendChild(hold); row.appendChild(next);
    tray.appendChild(row);
  }

  // The picture of the stone follows the pooja: bare for the abhishekam,
  // then vibhuti (step 8), then sandal and kumkum (step 9 onward).
  // Steps 6 and 7 pour the sixteen offerings, ending with the holy water.
  function stone(complete) {
    if (!window.Abhishekam) return;
    var pour = !complete && POUR_STEPS[i] !== undefined && OFFERINGS.length > 0;
    window.Abhishekam.setStage(complete || i > 7 ? "alankaram" : i === 7 ? "vibhuti" : "bare");
    if (wasPouring && !pour) { window.Abhishekam.wipe(); }
    window.Abhishekam.enable(pour);
    $("tray").hidden = !pour;
    $("pour-hint").hidden = !pour;
    if (pour) { if (i === 5 && !wasPouring) { seq = 0; } showOffering(); }
    wasPouring = pour;
    lamp(!complete && i === LAMP_STEP);
  }

  // Step 13: the lamp circles the Lingam clockwise, with its light on the stone.
  var lampOn = false;
  function lamp(show) {
    if (!window.Abhishekam) return;
    $("aarti").hidden = !show;
    $("aarti-hint").hidden = !show;
    if (show && !lampOn) {
      lampOn = true;
      window.Abhishekam.aartiReset();
      lampDone = false; roundText(0, false);
      var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      setLamp(!still);
    } else if (!show && lampOn) {
      lampOn = false;
      setLamp(false);
    }
  }
  var lampDone = false;
  function roundText(n, done) {
    var cw = Math.min(n, 3), acw = Math.max(0, n - 3);
    $("aarti-n").textContent = done ? "three times each way, complete"
      : n <= 3 ? "clockwise " + cw + " of 3" : "anticlockwise " + acw + " of 3";
    if (done) { lampDone = true; $("aarti-go").setAttribute("aria-pressed", "false"); $("aarti-go").textContent = "Wave the lamp again"; ring(false); }
  }
  function setLamp(on) {
    if (on && lampDone) { window.Abhishekam.aartiReset(); lampDone = false; roundText(0, false); }
    window.Abhishekam.aarti(on);
    $("aarti-go").setAttribute("aria-pressed", String(on));
    $("aarti-go").textContent = on ? "Rest the lamp" : "Wave the lamp";
  }

  function drawFaces() {
    var svg = $("faces"), ns = "http://www.w3.org/2000/svg", R = 100, r = 62;
    for (var k = 0; k < 16; k++) {
      // face 0 at the front (bottom of the view), increasing clockwise as seen from above
      var a0 = Math.PI / 2 + (k - 0.5) * 2 * Math.PI / 16;
      var a1 = Math.PI / 2 + (k + 0.5) * 2 * Math.PI / 16;
      var p = [[r * Math.cos(a0), r * Math.sin(a0)], [R * Math.cos(a0), R * Math.sin(a0)],
               [R * Math.cos(a1), R * Math.sin(a1)], [r * Math.cos(a1), r * Math.sin(a1)]];
      var poly = document.createElementNS(ns, "polygon");
      poly.setAttribute("points", p.map(function (q) { return q[0].toFixed(2) + "," + q[1].toFixed(2); }).join(" "));
      poly.setAttribute("class", "face");
      poly.setAttribute("id", "face-" + k);
      svg.appendChild(poly);
      var am = (a0 + a1) / 2, t = document.createElementNS(ns, "text");
      t.setAttribute("x", (81 * Math.cos(am)).toFixed(2));
      t.setAttribute("y", (81 * Math.sin(am) + 4).toFixed(2));
      t.setAttribute("class", "face-label");
      t.setAttribute("id", "label-" + k);
      t.textContent = HEX[k];
      svg.appendChild(t);
    }
    var c = document.createElementNS(ns, "text");
    c.setAttribute("x", 0); c.setAttribute("y", 6); c.setAttribute("id", "faces-centre");
    c.setAttribute("class", "faces-centre"); c.textContent = "0 / 16";
    svg.appendChild(c);
  }

  // Where a step matches one of the traditional sixteen offerings (one common list), its name is shown.
  var TRAD = { 4: "Avahana (invitation)", 5: "Snana (bathing)", 6: "Snana (bathing)",
    7: "Anulepana (anointing)", 8: "Anulepana (anointing)", 9: "Pushpa (flowers)", 10: "Naivedya (food)",
    11: "Dhupa (incense)", 12: "Dipa (the lamp)", 15: "Namaskara and visarjana (bowing, and farewell)" };

  // ---- The bell: a soft temple bell made in the browser. Off unless the visitor turns it on. ----
  var bellOn = false, actx = null;
  function ring(strong, soft) {
    if (!bellOn) return;
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      if (actx.state === "suspended") actx.resume();
      // the temple bell for the steps; a small, softer bell for each Namasivaya
      var t = actx.currentTime, base = soft ? 784 : 523, vol = soft ? 0.09 : strong ? 0.22 : 0.14, len = soft ? 0.5 : 1;
      var parts = [[0.5, 1, 4.5], [1, 0.8, 3.8], [1.19, 0.45, 3], [1.71, 0.35, 2.4], [2, 0.3, 2], [2.74, 0.2, 1.5], [3.76, 0.12, 1.1]];
      var out = actx.createGain(); out.gain.value = vol; out.connect(actx.destination);
      parts.forEach(function (p) {
        var o = actx.createOscillator(), g = actx.createGain();
        o.type = "sine"; o.frequency.value = base * p[0];
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(p[1], t + 0.01);
        g.gain.exponentialRampToValueAtTime(0.0001, t + p[2] * len);
        o.connect(g); g.connect(out); o.start(t); o.stop(t + p[2] * len + 0.05);
      });
    } catch (e) {}
  }

  // ---- Offerings you can see: flowers, food and incense, at their steps. ----
  var petals = false;
  function el(cls) { var d = document.createElement("div"); d.className = cls; return d; }
  function visuals(complete) {
    var v = $("visuals"); if (!v) return;
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if ((complete || i >= 9) && !petals) {
      petals = true;
      var colours = ["#fffaf0", "#f6a21a", "#ffd34d", "#d8342a", "#fff3d6", "#f08a1d"];
      for (var k = 0; k < 30; k++) {
        var p = el("petal" + (still ? " rest" : ""));
        p.style.left = (24 + Math.random() * 52) + "%";
        p.style.setProperty("--rest", (70 + Math.random() * 12) + "%");
        p.style.setProperty("--spin", (Math.random() * 540 - 270) + "deg");
        p.style.background = colours[k % colours.length];
        p.style.animationDelay = (Math.random() * 2.2).toFixed(2) + "s";
        v.appendChild(p);
      }
    } else if (!complete && i < 9 && petals) {
      petals = false;
      Array.prototype.slice.call(v.querySelectorAll(".petal")).forEach(function (n) { n.remove(); });
    }
    toggle(v, "food", !complete && i === 10, foodSvg);
    toggle(v, "incense", !complete && i === 11, incenseSvg);
  }
  function toggle(v, cls, on, make) {
    var n = v.querySelector("." + cls);
    if (on && !n) { n = el(cls); n.innerHTML = make(); v.appendChild(n); }
    else if (!on && n) { n.remove(); }
  }
  function foodSvg() {
    return '<svg viewBox="0 0 120 60"><path d="M4 40 C30 10, 90 8, 116 34 C90 54, 30 58, 4 40 Z" fill="#3f8a3a"/>' +
      '<path d="M8 40 C40 30, 80 30, 112 35" stroke="#7fbf6a" stroke-width="1.2" fill="none"/>' +
      '<ellipse cx="52" cy="34" rx="20" ry="10" fill="#fbf6ea"/><ellipse cx="52" cy="30" rx="13" ry="7" fill="#fffdf6"/>' +
      '<path d="M76 38 C84 26, 98 24, 104 28 C98 30, 88 34, 80 40 Z" fill="#f2cf3b" stroke="#c9a12a" stroke-width="0.8"/>' +
      '<circle cx="30" cy="38" r="5" fill="#e0522d"/><circle cx="37" cy="41" r="4" fill="#f08a1d"/></svg>';
  }
  function incenseSvg() {
    return '<svg viewBox="0 0 40 120"><rect x="12" y="104" width="16" height="10" rx="2" fill="#8a5a1c"/>' +
      '<line x1="20" y1="104" x2="20" y2="62" stroke="#5a3b1e" stroke-width="2"/><circle cx="20" cy="61" r="1.8" fill="#ff7a2a"/>' +
      '<path class="wisp w1" d="M20 58 C14 48, 26 40, 20 30 C14 20, 26 12, 20 2" stroke="#d9d2c8" stroke-width="2" fill="none"/>' +
      '<path class="wisp w2" d="M20 58 C26 48, 14 40, 20 30 C26 20, 14 12, 20 2" stroke="#e8e2da" stroke-width="1.5" fill="none"/></svg>';
  }

  function show() {
    for (var k = 0; k < 16; k++) {
      $("face-" + k).setAttribute("class", "face" + (k < i ? " lit" : k === i ? " now" : ""));
      $("label-" + k).setAttribute("class", "face-label" + (k < i ? " on" : ""));
    }
    $("faces-centre").textContent = Math.max(i, 0) + " / 16";
    if (i < 0) return;
    stone(false);
    var s = STEPS[i];
    $("step-count").textContent = "Face " + HEX[i] + " · step " + (i + 1) + " of 16 · " + s[0];
    $("step-en").textContent = s[1];
    var tr = TRAD[i];
    $("step-trad").hidden = !tr;
    $("step-trad").textContent = tr ? "Traditional offering: " + tr : "";
    visuals(false);
    if (window.innerWidth <= 640 && $("stage").scrollIntoView) {
      var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      $("stage").scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
    }
    $("chant").hidden = i !== CHANT_STEP;
    $("back").hidden = i === 0;
    $("next").textContent = i === 15 ? "Offered · complete" : "Offered";
  }

  // After the sixteenth step the moment is held still, and its hash is offered to the Lingam.
  function offerHash() {
    var id = window.AEIdentity, m = id && id.freeze();
    $("offer").hidden = true; $("accepted").hidden = true;
    if (!m) {
      // The moment could not be computed here; the card still offers a hash when it can.
      $("accepted").hidden = false;
      $("accepted-blessing").textContent = "May every moment bring you closer to Shiva.";
      return;
    }
    var rows = [];
    for (var r = 0; r < 4; r++) { rows.push(m.hash.slice(r * 16, r * 16 + 16).replace(/(.{4})/g, "$1 ").trim()); }
    $("offer-hash").textContent = rows.join("\n");
    $("offer-time").textContent = "Moment: " + m.time.replace("T", " ").replace("Z", " UTC");
    $("accepted-blessing").textContent = id.blessing(m.hash);
    $("offer").hidden = false;
  }


  // The offered hash: its 64 digits drift down and settle at the feet of the Lingam,
  // just below the engraved founding hash, glow for a moment, and fade into the stone.
  // Drawn over the picture only; nothing is sent anywhere.
  function offerToFeet(done) {
    var src = $("offer-hash"), stage = $("stage"), hex = (src.textContent || "").replace(/[^0-9a-f]/g, "");
    if (!src || !stage || hex.length !== 64 || !document.body.animate) { done(); return; }
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var narrow = window.matchMedia && window.matchMedia("(max-width: 760px)").matches;
    if (narrow && stage.scrollIntoView) stage.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "center" });
    setTimeout(function () {
      var a = src.getBoundingClientRect(), b = stage.getBoundingClientRect();
      var layer = document.createElement("div");
      layer.className = "offer-layer"; layer.setAttribute("aria-hidden", "true");
      stage.appendChild(layer);              // travels with the Lingam if the page moves
      var size = Math.max(7, Math.min(11, b.width * 0.4 / 32 * 1.55));
      var landed = 0;
      for (var k = 0; k < 64; k++) {
        var d = document.createElement("span");
        d.className = "offer-digit"; d.textContent = hex[k]; d.style.fontSize = size + "px";
        layer.appendChild(d);
        // from: the digit's place in the four rows of sixteen shown on the page
        var fx = a.left - b.left + a.width * ((k % 16) + 0.5) / 16, fy = a.top - b.top + a.height * (Math.floor(k / 16) + 0.5) / 4;
        // to: two rows of thirty-two in the basin, at the Lingam's feet
        var tx = b.width * (0.30 + 0.40 * ((k % 32) + 0.5) / 32);
        var ty = b.height * (k < 32 ? 0.612 : 0.638);
        var mx = (fx + tx) / 2 + (Math.random() - 0.5) * 60, my = Math.min(fy, ty) - 40 - Math.random() * 60;
        var frames = still
          ? [{ transform: "translate(" + tx + "px," + ty + "px)", opacity: 0 },
             { transform: "translate(" + tx + "px," + ty + "px)", opacity: 1 }]
          : [{ transform: "translate(" + fx + "px," + fy + "px) scale(1.5)", opacity: 0 },
             { transform: "translate(" + fx + "px," + fy + "px) scale(1.5)", opacity: 1, offset: 0.08 },
             { transform: "translate(" + mx + "px," + my + "px) scale(1.1)", opacity: 1, offset: 0.55 },
             { transform: "translate(" + tx + "px," + ty + "px) scale(1)", opacity: 1 }];
        var anim = d.animate(frames, { duration: still ? 600 : 1300, delay: still ? 0 : k * 22,
                                       easing: "cubic-bezier(.45,.05,.35,1)", fill: "forwards" });
        anim.onfinish = function () {
          landed += 1;
          if (landed < 64) return;
          layer.classList.add("glow");
          setTimeout(function () {
            layer.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 1100, fill: "forwards" })
              .onfinish = function () { layer.remove(); };
            done();
          }, 900);
        };
      }
    }, narrow ? 450 : 0);
  }

  function next() {
    if (i === 15) {
      for (var k = 0; k < 16; k++) {
        $("face-" + k).setAttribute("class", "face lit");
        $("label-" + k).setAttribute("class", "face-label on");
      }
      $("faces-centre").textContent = "16 / 16";
      document.querySelector(".step").hidden = true;
      $("done").hidden = false;
      stone(true);
      visuals(true);
      if (window.AEIdentity && window.AEIdentity.count) window.AEIdentity.count("pooja_done");
      ring(true);
      offerHash();
      return;
    }
    i += 1;
    show();
    ring(i === 0);        // the bell rings once at each of the sixteen steps
  }

  document.addEventListener("DOMContentLoaded", function () {
    drawFaces();
    fetch("pooja/steps.json", { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        STEPS = d.steps.map(function (s) { return [s.name, s.en]; });
        OFFERINGS = d.offerings || [];
        if (window.Abhishekam) {
          window.Abhishekam.init($("stone"), OFFERINGS); buildTray();
          window.Abhishekam.onRound(function (n, done) { roundText(n, done); });
        }
      })
      .catch(function () { $("step-en").textContent = "The steps could not be loaded. Start the site with start-localhost.bat."; });
    $("aarti-go").addEventListener("click", function () { setLamp($("aarti-go").getAttribute("aria-pressed") !== "true"); });
    $("next").addEventListener("click", next);
    $("bell").addEventListener("click", function () {
      bellOn = !bellOn;
      this.setAttribute("aria-pressed", String(bellOn));
      this.textContent = bellOn ? "Bell: on" : "Bell: off";
      if (bellOn) ring(false);
    });
    $("back").addEventListener("click", function () { if (i > 0) { i -= 1; show(); } });
    $("offer-go").addEventListener("click", function () {
      var btn = $("offer-go");
      if (btn.disabled) return;
      btn.disabled = true;
      ring(false);
      if (window.AEIdentity && window.AEIdentity.count) window.AEIdentity.count("hash_offered");
      offerToFeet(function () {
        $("offer").hidden = true;
        $("accepted").hidden = false;
        btn.disabled = false;
        $("accepted").scrollIntoView && $("accepted").scrollIntoView({ block: "nearest" });
      });
    });
    $("chant-add").addEventListener("click", function () { chants += 1; $("chant-n").textContent = chants; ring(false, true); });
  });
})();
