/* Analyticeeswarar — pooja: sixteen steps, one for each face of the Lingam.
 * Draft steps for the founder's practice. Offered in the mind; nothing is recorded or sent.
 */
(function () {
  "use strict";

  var STEPS = [
    ["Arrive", "Sit down. Let the body become still and steady.", "அமருங்கள். உடல் அசைவின்றி நிலைபெறட்டும்."],
    ["Breathe", "Take three slow breaths. Let the mind slow with them.", "மூன்று மெதுவான மூச்சுகள். மனமும் அவற்றோடு அமைதியாகட்டும்."],
    ["See", "Look at the Lingam. Let your eyes rest on it.", "லிங்கத்தைப் பாருங்கள். கண்கள் அதில் ஓய்வெடுக்கட்டும்."],
    ["Hold within", "Close your eyes. Hold its form within you.", "கண்களை மூடுங்கள். அதன் வடிவை உள்ளே தாங்குங்கள்."],
    ["Invite", "In your mind, invite Shiva into the temple of your heart.", "மனதில், உங்கள் இதயக் கோவிலுக்குச் சிவனை அழையுங்கள்."],
    ["Water", "Pour clear water over the Lingam, in your mind.", "மனதில், லிங்கத்தின் மேல் தெளிந்த நீரை ஊற்றுங்கள்."],
    ["Milk", "Pour milk, slowly, over all sixteen faces.", "பதினாறு முகங்களின் மேலும் மெதுவாகப் பால் ஊற்றுங்கள்."],
    ["Sacred ash", "Offer vibhuti.", "திருநீறு அர்ப்பணியுங்கள்."],
    ["Sandal", "Offer sandal paste.", "சந்தனம் அர்ப்பணியுங்கள்."],
    ["Flowers", "Offer flowers, one for each thought you let go.", "நீங்கள் விட்டுவிடும் ஒவ்வொரு எண்ணத்துக்கும் ஒரு மலர் அர்ப்பணியுங்கள்."],
    ["Light", "Offer a lamp. Let its light fill the sanctum.", "ஒரு விளக்கை அர்ப்பணியுங்கள். அதன் ஒளி கருவறையை நிரப்பட்டும்."],
    ["Fragrance", "Offer fragrance.", "நறுமணம் அர்ப்பணியுங்கள்."],
    ["Food", "Offer food, as you would to an honoured guest.", "மதிப்புக்குரிய விருந்தினருக்குப் படைப்பது போல் உணவு படையுங்கள்."],
    ["The name", "Say நமசிவாய (Namasivaya), aloud or within, as many times as you wish.", "நமசிவாய என்று, உரக்கவோ உள்ளுக்குள்ளோ, விரும்பும் அளவு சொல்லுங்கள்."],
    ["Yourself", "Offer yourself: your work, your errors, your day.", "உங்களையே அர்ப்பணியுங்கள்: உங்கள் பணி, உங்கள் பிழைகள், உங்கள் நாள்."],
    ["Silence", "Sit in silence. Then bow, and return.", "மௌனத்தில் அமருங்கள். பின் வணங்கி, திரும்புங்கள்."]
  ];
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
    $("next").addEventListener("click", next);
    $("back").addEventListener("click", function () { if (i > 0) { i -= 1; show(); } });
    $("chant-add").addEventListener("click", function () { chants += 1; $("chant-n").textContent = chants; });
  });
})();
