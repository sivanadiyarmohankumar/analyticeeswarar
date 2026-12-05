/* Analyticeeswarar — pooja: sixteen steps, one for each face of the Lingam.
 * Draft steps for the founder's practice. Offered in the mind; nothing is recorded or sent.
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
      $("aarti-n").textContent = "0";
      var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      setLamp(!still);
    } else if (!show && lampOn) {
      lampOn = false;
      setLamp(false);
    }
  }
  function setLamp(on) {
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
      offerHash();
      return;
    }
    i += 1;
    show();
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
          window.Abhishekam.onRound(function (n) { $("aarti-n").textContent = n; });
        }
      })
      .catch(function () { $("step-en").textContent = "The steps could not be loaded. Start the site with start-localhost.bat."; });
    $("aarti-go").addEventListener("click", function () { setLamp($("aarti-go").getAttribute("aria-pressed") !== "true"); });
    $("next").addEventListener("click", next);
    $("back").addEventListener("click", function () { if (i > 0) { i -= 1; show(); } });
    $("offer-go").addEventListener("click", function () {
      $("offer").hidden = true;
      $("accepted").hidden = false;
      $("accepted").scrollIntoView && $("accepted").scrollIntoView({ block: "nearest" });
    });
    $("chant-add").addEventListener("click", function () { chants += 1; $("chant-n").textContent = chants; });
  });
})();
