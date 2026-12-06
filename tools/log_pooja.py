"""Analyticeeswarar - record of the founder's daily pooja.

Run from the project folder after the pooja:
    python tools/log_pooja.py                     record today's pooja by the founder
    python tools/log_pooja.py "a short note"      record it with a note
    python tools/log_pooja.py --machine           record today's automated machine pooja
    python tools/log_pooja.py --verify            check the whole record

Two kinds of daily pooja are kept in the same chained record, and each is labelled
by who performed it. The machine pooja is an automated offering of the day's identity
hash, made by the daily job. It is not a person's worship and never stands in for the
founder's pooja. Each performer is recorded at most once a day.

Each entry is chained to the one before it:
    entry_hash = SHA256(previous entry_hash | sequence | date | time | performed_by | note)
so no past entry can be changed without breaking every entry after it.
Only the Python standard library is used.
"""

import csv
import datetime as dt
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "pooja", "pooja_log.csv")
FIELDS = ["sequence", "date_ist", "time_ist", "performed_by", "note", "previous_hash", "entry_hash"]
PERFORMED_BY = "Sivanadiyar Mohan Kumar (founder)"
MACHINE = "Daily job (machine, automated)"
CHAIN = os.path.join(ROOT, "identity", "identities.csv")
GENESIS = "0" * 64
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def entry_hash(prev, seq, date, time, who, note):
    text = f"{prev}|{seq}|{date}|{time}|{who}|{note}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_log():
    if not os.path.exists(LOG):
        return []
    with open(LOG, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def todays_identity(date):
    try:
        with open(CHAIN, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["date_ist"] == date:
                    return r["identity"]
    except OSError:
        pass
    return ""


def record(note, who=PERFORMED_BY):
    rows = read_log()
    now = dt.datetime.now(IST)
    date, time = now.date().isoformat(), now.strftime("%H:%M")
    for r in rows:
        if r["date_ist"] == date and r["performed_by"] == who:
            print(f"Today's pooja by {who} is already recorded (entry {r['sequence']}).")
            return 0
    if who == MACHINE and not note:
        ident = todays_identity(date)
        note = "automated offering of the day's identity " + ident if ident else "automated offering"
    note = note.replace(",", ";").replace("\n", " ").strip()
    prev = rows[-1]["entry_hash"] if rows else GENESIS
    seq = str(len(rows) + 1)
    h = entry_hash(prev, seq, date, time, who, note)
    rows.append({"sequence": seq, "date_ist": date, "time_ist": time, "performed_by": who,
                 "note": note, "previous_hash": prev, "entry_hash": h})
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Pooja {seq} recorded: {date} {time} IST, {who}")
    print(f"Entry hash: {h}")
    return 0


def verify():
    rows = read_log()
    if not rows:
        print("No pooja recorded yet.")
        return 1
    prev = GENESIS
    for r in rows:
        expected = entry_hash(prev, r["sequence"], r["date_ist"], r["time_ist"], r["performed_by"], r["note"])
        if r["previous_hash"] != prev or r["entry_hash"] != expected:
            print(f"FAIL at entry {r['sequence']} ({r['date_ist']}).")
            return 1
        prev = r["entry_hash"]
    print(f"OK: {len(rows)} poojas recorded, {rows[0]['date_ist']} to {rows[-1]['date_ist']}, record intact.")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--verify" in args:
        sys.exit(verify())
    if "--machine" in args:
        args.remove("--machine")
        sys.exit(record(" ".join(args), MACHINE))
    sys.exit(record(" ".join(args)))
