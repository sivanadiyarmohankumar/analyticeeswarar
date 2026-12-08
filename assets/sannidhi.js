/* Sannidhi: three minutes of stillness, with a breathing circle (in 4 s, out 6 s). Nothing is recorded. */
(function () {
  "use strict";
  var go = document.getElementById("still-go"), stop = document.getElementById("still-stop");
  var circle = document.getElementById("breath"), word = document.getElementById("breath-word"), time = document.getElementById("breath-time");
  if (!go || !circle) return;
  var TOTAL = 180, IN = 4, OUT = 6, left = 0, tick = null, phaseT = null;

  function mmss(s) { var m = Math.floor(s / 60), r = s % 60; return m + ":" + (r < 10 ? "0" : "") + r; }
  function breathe(inhale) {
    circle.className = "breath " + (inhale ? "in" : "out");
    word.textContent = inhale ? "Breathe in" : "Breathe out";
    phaseT = setTimeout(function () { breathe(!inhale); }, (inhale ? IN : OUT) * 1000);
  }
  function end(finished) {
    clearInterval(tick); clearTimeout(phaseT); tick = phaseT = null;
    circle.className = "breath";
    word.textContent = finished ? "Namasivaya. Rest a moment before you rise." : "";
    time.textContent = "";
    go.hidden = false; go.textContent = finished ? "Sit again" : "Begin three minutes";
    stop.hidden = true;
  }
  go.addEventListener("click", function () {
    left = TOTAL; go.hidden = true; stop.hidden = false;
    time.textContent = mmss(left);
    breathe(true);
    tick = setInterval(function () {
      left -= 1; time.textContent = mmss(Math.max(left, 0));
      if (left <= 0) end(true);
    }, 1000);
  });
  stop.addEventListener("click", function () { end(false); });
})();
