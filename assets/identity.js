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
    if (!current) return null;
    return {
      identity_id: "AE-M-" + current.time,
      kind: "moment identity",
      moment_utc: current.time,
      sha256: current.hash,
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

  function wire() {
    var t = $("gen-txt"), j = $("gen-json");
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
        if (stale) set("moment-note", "Today's identity is not recorded yet; using the last recorded day. Run tools/update_identity.py.");
        fillArchive();
        wire();
        tick();
        setInterval(tick, 1000);
      })
      .catch(function () {
        set("moment-note", "The identity chain could not be read. Start the site with start-localhost.bat.");
      });
  }

  document.addEventListener("DOMContentLoaded", start);
})();
