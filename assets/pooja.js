/* Analyticeeswarar — pooja: sixteen steps, one for each face of the Lingam.
 * Draft steps for the founder's practice. Offered in the mind; nothing is recorded or sent.
 */
(function () {
  "use strict";

  var STEPS = [];  // loaded from pooja/steps.json
  var CHANT_STEP = 13;
  var HEX = "0123456789abcdef";

  var i = -1, chants = 0;
  function $(id) { return document.getElementById(id); }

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
    var s = STEPS[i];
    $("step-count").textContent = "Face " + HEX[i] + " · step " + (i + 1) + " of 16 · " + s[0];
    $("step-en").textContent = s[1];
    $("step-ta").textContent = s[2];
    $("chant").hidden = i !== CHANT_STEP;
    $("back").hidden = i === 0;
    $("next").textContent = i === 15 ? "Offered · complete" : "Offered";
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
      return;
    }
    i += 1;
    show();
  }

  document.addEventListener("DOMContentLoaded", function () {
    drawFaces();
    fetch("pooja/steps.json", { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) { STEPS = d.steps.map(function (s) { return [s.name, s.en, s.ta]; }); })
      .catch(function () { $("step-en").textContent = "The steps could not be loaded. Start the site with start-localhost.bat."; });
    $("next").addEventListener("click", next);
    $("back").addEventListener("click", function () { if (i > 0) { i -= 1; show(); } });
    $("chant-add").addEventListener("click", function () { chants += 1; $("chant-n").textContent = chants; });
  });
})();
