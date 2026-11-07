/* Analyticeeswarar — turn the Lingam face by face and read the key engraved in the stone.
 * The founding identity is engraved around the base: 4 characters on each of the 16 faces.
 */
(function () {
  "use strict";
  var KEY = "4b0257e0181fb8fdfb8a8b210f8325f8d6f92993cb6943ee2c2bb927014f8eba";
  var HEX = "0123456789abcdef";
  var face = 0;

  function $(id) { return document.getElementById(id); }

  function showKey() {
    var box = $("stone-key");
    box.innerHTML = "";
    for (var i = 0; i < 16; i++) {
      var s = document.createElement("span");
      s.textContent = KEY.slice(4 * i, 4 * i + 4);
      s.className = "key-part" + (i === face ? " current" : "");
      s.title = "Face " + HEX[i];
      (function (k) { s.addEventListener("click", function () { go(k); }); })(i);
      box.appendChild(s);
      if (i % 4 === 3) box.appendChild(document.createElement("br"));
    }
    $("face-label").textContent = "Face " + HEX[face] + " of 16  ·  engraved: " + KEY.slice(4 * face, 4 * face + 4);
  }

  function go(k) {
    face = (k + 16) % 16;
    var mv = document.querySelector("model-viewer");
    if (mv) {
      mv.autoRotate = false;
      if (mv.resetTurntableRotation) mv.resetTurntableRotation(0);
      mv.cameraTarget = "0m 0.66m 0m";
      mv.cameraOrbit = (22.5 * face) + "deg 84deg 2.0m";
      mv.fieldOfView = "18deg";
    }
    showKey();
  }

  document.addEventListener("DOMContentLoaded", function () {
    $("turn-left").addEventListener("click", function () { go(face - 1); });
    $("turn-right").addEventListener("click", function () { go(face + 1); });
    $("turn-whole").addEventListener("click", function () {
      var mv = document.querySelector("model-viewer");
      if (mv) { mv.cameraTarget = "auto auto auto"; mv.cameraOrbit = "0deg 78deg auto"; mv.fieldOfView = "auto"; mv.autoRotate = true; }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") go(face - 1);
      if (e.key === "ArrowRight") go(face + 1);
    });
    showKey();
  });
})();
