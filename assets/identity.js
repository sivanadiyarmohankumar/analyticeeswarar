/* Analyticeeswarar — moment identity.
 *
 *   moment identity = SHA256(today's identity | UTC time to the second)
 *   e.g. SHA256("<64 hex chars>|2026-11-07T09:01:05Z")
 *
 * Today's identity is read from identity/identities.csv (the daily chain).
 * Everything is computed in the visitor's browser. Nothing is sent anywhere.
 */
(function () {
  "use strict";

  var IST_MS = 5.5 * 60 * 60 * 1000;
  var chain = [];
  var today = null;      // row used for today
  var stale = false;     // true when today's row is not yet recorded
  var current = null;    // latest computed moment
  var frozen = null;     // a moment held still (the pooja offers one and keeps it)

  function $(id) { return document.getElementById(id); }

  function hex(buf) {
    return Array.prototype.map.call(new Uint8Array(buf), function (b) {
      return ("0" + b.toString(16)).slice(-2);
    }).join("");
  }

  function sha256(text) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)).then(hex);
  }

  function istDate(ms) { return new Date(ms + IST_MS).toISOString().slice(0, 10); }
  function utcSecond(ms) { return new Date(ms).toISOString().slice(0, 19) + "Z"; }

  function parseCsv(text) {
    var lines = text.trim().split(/\r?\n/);
    var head = lines.shift().split(",");
    return lines.map(function (line) {
      var cells = line.split(","), row = {};
      head.forEach(function (h, i) { row[h] = cells[i] || ""; });
      return row;
    });
  }

  function pickToday() {
    var d = istDate(Date.now());
    var row = null;
    chain.forEach(function (r) { if (r.date_ist === d) row = r; });
    stale = !row;
    today = row || chain[chain.length - 1];
  }

  function set(id, text) { var el = $(id); if (el) el.textContent = text; }

  function tick() {
    var now = Date.now();
    if (today && istDate(now) !== today.date_ist && !stale) pickToday();
    var t = utcSecond(now);
    sha256(today.identity + "|" + t).then(function (h) {
      current = { time: t, hash: h };
      set("moment-id", h);
      set("moment-time", t.replace("T", " ").replace("Z", " UTC"));
    });
  }

  function record() {
    var c = frozen || current;
    if (!c) return null;
    return {
      identity_id: "AE-M-" + c.time,
      kind: "moment identity",
      moment_utc: c.time,
      sha256: c.hash,
      formula: "SHA256(daily_identity + '|' + moment_utc)",
      daily_identity: today.identity,
      daily_sequence: Number(today.sequence),
      daily_date_ist: today.date_ist,
      release_hash: today.release_hash,
      network: "Bitcoin via OpenTimestamps (daily chain, stamped monthly)",
      timestamp_proof: null,
      verification_status: stale
        ? "computed from the last recorded day; today's identity not yet recorded"
        : "computed; daily identity recorded; timestamp pending",
      site: "Analyticeeswarar",
      statement: "This record identifies one moment of the Analyticeeswarar site. It is not a token and cannot be owned."
    };
  }

  function download(name, text, type) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
  }

  function asText(r) {
    return [
      "ANALYTICEESWARAR — MOMENT IDENTITY",
      "",
      "Moment (UTC):        " + r.moment_utc,
      "Identity:            " + r.sha256,
      "",
      "Daily identity:      " + r.daily_identity,
      "Day:                 " + r.daily_sequence + " (" + r.daily_date_ist + ", IST)",
      "Release hash:        " + r.release_hash,
      "Network:             " + r.network,
      "Status:              " + r.verification_status,
      "",
      "How to verify:       SHA256(daily identity + \"|\" + moment) = identity",
      "",
      r.statement,
      ""
    ].join("\n");
  }


  /* ---------- Darshan card ---------- */
  var BLESSINGS = [
    "நற்பவி (Narpavi) — May only good happen."   // the founder's one wish, on every card
  ];
  var TAMIL_FONT = '"Nirmala UI", "Latha", "Noto Sans Tamil", sans-serif';
  var SERIF = 'Georgia, "Times New Roman", serif';
  var MONO = 'Consolas, "Courier New", monospace';

  function istTime(utc) {
    var d = new Date(Date.parse(utc) + IST_MS).toISOString();
    return d.slice(0, 10) + " " + d.slice(11, 19);
  }

  // Read an optional field from the page: trimmed, single-spaced, capped in length.
  function clean(id, max) {
    var el = $(id);
    return el ? el.value.replace(/\s+/g, " ").trim().slice(0, max) : "";
  }

  // Break text into at most `max` lines that fit `width`; the last line is cut with an ellipsis if needed.
  function wrap(g, text, width, max) {
    var words = text.split(" "), lines = [], cur = "";
    for (var k = 0; k < words.length; k++) {
      var tryLine = cur ? cur + " " + words[k] : words[k];
      if (g.measureText(tryLine).width <= width || !cur) { cur = tryLine; }
      else { lines.push(cur); cur = words[k]; }
    }
    if (cur) lines.push(cur);
    if (lines.length > max) {
      lines = lines.slice(0, max);
      var last = lines[max - 1];
      while (last.length > 1 && g.measureText(last + "…").width > width) last = last.slice(0, -1);
      lines[max - 1] = last + "…";
    }
    return lines;
  }

  // Counting method v3: only the name of what happened is sent ("card_made"), nothing else.
  function count(ev) {
    try {
      var u = "/count?e=" + encodeURIComponent(ev);
      if (navigator.sendBeacon) { navigator.sendBeacon(u); }
      else if (window.fetch) { fetch(u, { method: "POST", keepalive: true }).catch(function () {}); }
    } catch (e) {}
  }

  function saveBlob(blob, name) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
  }

  var ADDRESS = "https://analyticeeswarar.org/pooja.html";

  function showShare(blob, name, r) {
    var host = $("gen-card"); if (!host) return;
    var box = $("card-share");
    if (!box) {
      box = document.createElement("div");
      box.id = "card-share"; box.className = "card-share";
      host.parentNode.parentNode.insertBefore(box, host.parentNode.nextSibling);
    }
    box.innerHTML = "";
    count("card_made");
    var text = "My offering at the Analyticeeswarar temple: " + r.sha256.slice(0, 16) + "\u2026 Offer yours, free: " + ADDRESS;
    var img = document.createElement("img");
    img.alt = "Your Darshan card"; img.src = URL.createObjectURL(blob);
    box.appendChild(img);
    var row = document.createElement("p"); box.appendChild(row);
    function btn(label, fn) {
      var b = document.createElement("button"); b.type = "button"; b.textContent = label;
      b.addEventListener("click", fn); row.appendChild(b); row.appendChild(document.createTextNode(" "));
      return b;
    }
    var note = document.createElement("p"); note.className = "hint"; note.setAttribute("aria-live", "polite");
    btn("Download the card", function () { count("card_downloaded"); saveBlob(blob, name); note.textContent = "The card is saved on your device."; });
    var file = null;
    try { file = new File([blob], name, { type: "image/png" }); } catch (e) {}
    var canFile = file && navigator.canShare && navigator.canShare({ files: [file] });
    if (navigator.share) {
      btn("Share the card", function () {
        count("share_native");
        var data = canFile ? { files: [file], text: text } : { text: text, url: ADDRESS };
        navigator.share(data).catch(function () {});
      });
    }
    var wa = document.createElement("a");
    wa.href = "https://wa.me/?text=" + encodeURIComponent(text);
    wa.target = "_blank"; wa.rel = "noopener"; wa.textContent = "Share on WhatsApp";
    wa.addEventListener("click", function () { count("share_whatsapp"); });
    row.appendChild(wa); row.appendChild(document.createTextNode(" "));
    var fb = document.createElement("a");
    fb.href = "https://www.facebook.com/sharer/sharer.php?u=" + encodeURIComponent(ADDRESS);
    fb.target = "_blank"; fb.rel = "noopener"; fb.textContent = "Share on Facebook";
    fb.addEventListener("click", function () { count("share_facebook"); });
    row.appendChild(fb); row.appendChild(document.createTextNode(" "));
    btn("Share on Instagram", function () {
      count("share_instagram");
      if (canFile) {
        navigator.share({ files: [file] }).catch(function () {});
        note.textContent = "Choose Instagram in the list, then add the card to your Story or a post.";
      } else {
        saveBlob(blob, name);
        note.textContent = "The card is saved. Open Instagram on your phone and add it to your Story or a post. Instagram does not take pictures from websites directly.";
      }
    });
    btn("Copy a short message", function () {
      count("share_copy");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { note.textContent = "Message copied."; },
          function () { note.textContent = text; });
      } else { note.textContent = text; }
    });
    box.appendChild(note);
    var p2 = document.createElement("p"); p2.className = "hint";
    p2.textContent = "Sharing opens your own apps. The temple counts only that a card was shared, never what or with whom. From a computer, download the card and attach it in WhatsApp, Facebook or Instagram. Facebook shares the temple link; the picture travels best by Share or download.";
    box.appendChild(p2);
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function makeCard() {
    var r = record();
    if (!r) return;
    var W = 1080, H = 1500;
    var c = document.createElement("canvas");
    c.width = W; c.height = H;
    var g = c.getContext("2d");
    var img = new Image();
    img.onload = function () {
      g.fillStyle = "#0b0907"; g.fillRect(0, 0, W, H);
      g.strokeStyle = "#8a6a2e"; g.lineWidth = 3; g.strokeRect(28, 28, W - 56, H - 56);
      g.strokeStyle = "#3a2e1c"; g.lineWidth = 1; g.strokeRect(42, 42, W - 84, H - 84);
      g.textAlign = "center";

      // Optional words from the visitor. They exist only in this browser and are printed on this card; nothing is sent or stored.
      var name = clean("card-name", 40), town = clean("card-town", 40), msg = clean("card-msg", 110);
      var who = name && town ? name + ", " + town : name || town;
      g.font = "italic 27px " + SERIF;
      var msgLines = msg ? wrap(g, msg, 860, 2) : [];
      var personal = !!(who || msgLines.length);
      g.fillStyle = "#d9b26a"; g.font = "44px " + SERIF; g.fillText("Analyticeeswarar", W / 2, 110);
      g.fillStyle = "#8f7f6a"; g.font = "italic 22px " + SERIF; g.fillText("Darshan card  ·  analyticeeswarar.org", W / 2, 190);

      var s = personal ? 520 : 640, x = (W - s) / 2, y = 220;
      g.drawImage(img, x, y, s, s);
      g.strokeStyle = "#3a2e1c"; g.strokeRect(x, y, s, s);

      g.fillStyle = "#e8c77e"; g.font = "40px " + TAMIL_FONT; g.fillText("நமசிவாய", W / 2, y + s + 62);
      g.fillStyle = "#b89a6a"; g.font = "italic 22px " + SERIF; g.fillText("Namasivaya", W / 2, y + s + 94);

      var b = BLESSINGS[parseInt(r.sha256.slice(0, 2), 16) % BLESSINGS.length];
      g.fillStyle = "#efe6d6";
      for (var fs = 32; fs > 22; fs--) {               // shrink only if a line is too wide for the card
        g.font = fs + "px " + SERIF + ", " + TAMIL_FONT;
        if (g.measureText(b).width <= W - 140) break;
      }
      g.fillText(b, W / 2, y + s + 152);
      g.fillStyle = "#8f7f6a"; g.font = "italic 21px " + SERIF;
      g.fillText("A wish from Sivanadiyar Mohan Kumar", W / 2, y + s + 200);

      var py = y + s + 252;
      if (personal) {
        g.fillStyle = "#e8c77e"; g.font = "30px " + SERIF;
        if (who) { g.fillText("For " + who, W / 2, py); py += 40; }
        g.fillStyle = "#efe6d6"; g.font = "italic 27px " + SERIF;
        msgLines.forEach(function (ln) { g.fillText(ln, W / 2, py); py += 36; });
        py += 14;
      } else {
        py = y + s + 254;
      }
      g.fillStyle = "#e8c77e"; g.font = "italic 28px " + SERIF;
      g.fillText("Your offering is accepted", W / 2, py);

      var ky = personal ? py + 56 : y + s + 296;
      var d1 = personal ? 44 : 52, d2 = personal ? 36 : 40, f0 = personal ? 190 : 240;
      g.fillStyle = "#8f7f6a"; g.font = "20px " + SERIF;
      g.fillText("Offering of this moment: " + istTime(r.moment_utc) + " IST  ·  " + r.moment_utc.replace("T", " ").replace("Z", " UTC"), W / 2, ky);
      g.fillStyle = "#d9b26a"; g.font = "30px " + MONO;
      for (var i = 0; i < 4; i++) {
        var row = r.sha256.slice(i * 16, i * 16 + 16).replace(/(.{4})/g, "$1 ").trim();
        g.fillText(row, W / 2, ky + d1 + i * d2);
      }
      g.fillStyle = "#6f6352"; g.font = "18px " + SERIF;
      g.fillText("Day " + r.daily_sequence + " · " + r.daily_date_ist + " · daily identity " + r.daily_identity.slice(0, 16) + "…", W / 2, ky + f0);
      g.fillText("Verify: SHA-256 of (daily identity + \"|\" + moment UTC) gives this key.", W / 2, ky + f0 + 26);
      g.fillText("This moment existed once and will never return. Not a token; it cannot be owned.", W / 2, ky + f0 + 52);

      c.toBlob(function (blob) {
        var name = "darshan-" + r.moment_utc.replace(/:/g, "-") + ".png";
        showShare(blob, name, r);
        saveBlob(blob, name);
      }, "image/png");
    };
    // The visitor chooses the picture: the Lingam with full alankaram (the default), or without it:
    // the stone with only the three lines of vibhuti and the sandal mark at their centre.
    var pick = document.querySelector('input[name="card-pic"]:checked');
    img.src = pick && pick.value === "bare" ? "assets/lingam-800.jpg?v=2" : "assets/lingam-alankaram-800.jpg?v=1";
  }


  function wireTempleShare() {
    var go = $("share-temple-go"), cp = $("share-temple-copy"), note = $("share-temple-note");
    if (!cp) return;
    ["share-temple-wa", "share-temple-fb"].forEach(function (id) {
      var a = $(id); if (a) a.addEventListener("click", function () { count("temple_shared"); });
    });
    var url = "https://analyticeeswarar.org";
    var text = "Visit the Analyticeeswarar temple, a sixteen-faced Shiva Lingam that lives as a hash value:";
    if (go && navigator.share) {
      go.hidden = false;
      go.addEventListener("click", function () {
        count("temple_shared");
        navigator.share({ title: "Analyticeeswarar", text: text, url: url }).catch(function () {});
      });
    }
    var ig = $("share-temple-ig");
    if (ig) ig.addEventListener("click", function () {
      count("temple_shared");
      var msg = text + " " + url;
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(msg).catch(function () {});
      note.textContent = "Link copied. Paste it in your Instagram Story (link sticker), post caption or bio.";
    });
    cp.addEventListener("click", function () {
      count("temple_shared");
      var msg = text + " " + url;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(msg).then(function () { note.textContent = "Link copied."; },
          function () { note.textContent = msg; });
      } else { note.textContent = msg; }
    });
  }


  function wireStats() {
    var line = $("visit-line"), box = $("visit-stats");
    if (!line && !box) return;
    if (!window.fetch) return;
    function n(x) { return (x || 0).toLocaleString("en-IN"); }
    fetch("/stats.json", { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw 0; return r.json();
    }).then(function (s) {
      if (!s || !s.month) return;
      if (line) {
        line.textContent = "This month, people opened about " + n(s.month.humans) + " pages of the temple, and AI agents and other machines about " +
          n(s.month.machines) + ". All are blessed.";
        line.hidden = false;
      }
      if (box) {
        var rows = [["People", "humans"], ["AI agents", "ai_agents"], ["Search engines", "search_engines"],
                    ["Link previews (WhatsApp, Facebook…)", "link_previews"], ["Other machines", "other_bots"]];
        var h = "<table><tr><th>Pages opened by</th><th>Today</th><th>Month</th><th>All</th></tr>";
        rows.forEach(function (r) {
          h += "<tr><td>" + r[0] + "</td><td>" + n(s.today[r[1]]) + "</td><td>" + n(s.month[r[1]]) + "</td><td>" + n(s.all_time[r[1]]) + "</td></tr>";
        });
        h += "</table><p class=\"hint\">Pages opened, not separate visitors: one person reading five pages counts five. Sorted by the name each visitor\'s software gives. Approximate. India time. \"All\" counts from " + (s.all_time.since || "the start") + ". Updated about every minute.</p>";
        if (s.offerings) {
          var ev = [["Poojas completed", "pooja_done"], ["Hashes offered", "hash_offered"], ["Darshan cards made", "card_made"],
                    ["Cards downloaded", "card_downloaded"], ["Shared with the phone's share button", "share_native"],
                    ["Shared on WhatsApp", "share_whatsapp"], ["Shared on Facebook", "share_facebook"],
                    ["Shared on Instagram", "share_instagram"], ["Message copied", "share_copy"], ["Temple link shared", "temple_shared"]];
          h += "<h3>Offerings and cards</h3><table><tr><th>What</th><th>Today</th><th>Month</th><th>All</th></tr>";
          ev.forEach(function (r) {
            h += "<tr><td>" + r[0] + "</td><td>" + n(s.offerings.today[r[1]]) + "</td><td>" + n(s.offerings.month[r[1]]) + "</td><td>" + n(s.offerings.all_time[r[1]]) + "</td></tr>";
          });
          h += "</table><p class=\"hint\">Counted from 9 December 2026. Only the event is counted, never who made the card or what it says.</p>";
        }
        box.innerHTML = h; box.hidden = false;
      }
    }).catch(function () {});
  }

  function wire() {
    wireTempleShare();
    wireStats();
    var t = $("gen-txt"), j = $("gen-json"), d = $("gen-card");
    if (d) d.addEventListener("click", makeCard);
    if (t) t.addEventListener("click", function () {
      var r = record(); if (r) download(r.identity_id.replace(/:/g, "-") + ".txt", asText(r), "text/plain");
    });
    if (j) j.addEventListener("click", function () {
      var r = record(); if (r) download(r.identity_id.replace(/:/g, "-") + ".json", JSON.stringify(r, null, 2) + "\n", "application/json");
    });
  }

  function fillArchive() {
    var body = $("archive");
    if (!body) return;
    body.innerHTML = "";
    chain.slice().reverse().forEach(function (r) {
      var tr = document.createElement("tr");
      [r.sequence, r.date_ist, r.identity, r.note].forEach(function (v, i) {
        var td = document.createElement("td");
        td.textContent = v;
        if (i === 2) td.className = "hash";
        tr.appendChild(td);
      });
      body.appendChild(tr);
    });
  }

  function start() {
    if (!window.crypto || !crypto.subtle) {
      set("moment-note", "This browser cannot compute the identity here. Open the site through http://localhost:8000.");
      return;
    }
    fetch("identity/identities.csv", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
      .then(function (text) {
        chain = parseCsv(text);
        if (!chain.length) throw new Error("empty chain");
        pickToday();
        set("day-id", today.identity);
        set("day-label", "Day " + today.sequence + " · " + today.date_ist + " (IST)");
        if (stale) set("moment-note", "Today's identity is not recorded yet; the last recorded day is used until it is.");
        fillArchive();
        wire();
        tick();
        setInterval(tick, 1000);
      })
      .catch(function () {
        set("moment-note", "The identity chain could not be read. Start the site with start-localhost.bat.");
      });
  }

  // Used by the pooja: offer one moment's hash, and receive the same hash back on the Darshan card.
  window.AEIdentity = {
    current: function () { return current ? { time: current.time, hash: current.hash } : null; },
    freeze: function () { frozen = current ? { time: current.time, hash: current.hash } : null; return frozen; },
    release: function () { frozen = null; },
    blessing: function (hash) { return BLESSINGS[parseInt(hash.slice(0, 2), 16) % BLESSINGS.length]; },
    count: count
  };

  document.addEventListener("DOMContentLoaded", start);
})();
