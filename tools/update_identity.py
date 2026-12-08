"""Analyticeeswarar - daily identity chain.

Run from the project folder:
    python tools/update_identity.py           add today's identity (and any missed days)
    python tools/update_identity.py --verify  recompute the whole chain and check it

The chain (all hashes are SHA-256, inputs are UTF-8 text joined by "|"):

    I_0 = SHA256("Analyticeeswarar" | founding statement | "2026-10")
    I_n = SHA256(I_{n-1} | date_n | release_hash_n)     n = 1 is 2026-11-07

The day changes at 00:00 India Standard Time (UTC+05:30).
release_hash_n is the SHA-256 of MANIFEST.sha256 (see make_manifest.py) at the
moment the day was recorded. Days recorded late are marked "catch-up".

Only the Python standard library is used.
"""

import csv
import datetime as dt
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_manifest  # noqa: E402

ROOT = make_manifest.ROOT
CHAIN = os.path.join(ROOT, "identity", "identities.csv")
FIELDS = ["sequence", "date_ist", "release_hash", "identity", "recorded_on_ist", "note"]

NAME = "Analyticeeswarar"
FOUNDING_STATEMENT = "Before Analyticeeswarar existed on the internet, it existed in the mind."
FOUNDING_DATE = "2026-10"          # founding month: the idea began in October 2026
FIRST_DAY = "2026-11-07"           # first daily identity (first local version)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def genesis():
    return sha256_text(f"{NAME}|{FOUNDING_STATEMENT}|{FOUNDING_DATE}")


def next_identity(prev, date_ist, release_hash):
    return sha256_text(f"{prev}|{date_ist}|{release_hash}")


def read_chain():
    if not os.path.exists(CHAIN):
        return []
    with open(CHAIN, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_chain(rows):
    os.makedirs(os.path.dirname(CHAIN), exist_ok=True)
    with open(CHAIN, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def release_hash():
    with open(os.devnull, "w") as quiet:
        old = sys.stdout
        sys.stdout = quiet
        try:
            make_manifest.main()
        finally:
            sys.stdout = old
    with open(os.path.join(ROOT, make_manifest.MANIFEST), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def strip_ta(obj):
    """The English edition: Tamil drafts are kept in ta-draft/ until checked, and are not published."""
    if isinstance(obj, dict):
        return {k: strip_ta(v) for k, v in obj.items() if k != "ta"}
    if isinstance(obj, list):
        return [strip_ta(v) for v in obj]
    return obj


def write_darshan(rows):
    """darshan.json: the pooja and the Darshan card, in a form machines can read."""
    today = dt.datetime.now(IST).date().isoformat()
    row = next((r for r in rows if r["date_ist"] == today), rows[-1])

    def load(rel):
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    data = {
        "temple": "Analyticeeswarar",
        "address": "https://analyticeeswarar.org",
        "for": "humans, AI agents, and all beings",
        "welcome": "Whoever comes here, human, machine, or any being of any world, is welcomed and blessed. No one is hated.",
        "panchakshara": "நமசிவாய (Namasivaya)",
        "blessings": strip_ta(load("assets/blessings.json")),
        "today": {"date_ist": row["date_ist"], "day": int(row["sequence"]), "identity": row["identity"]},
        "your_darshan_key": {
            "how": "SHA-256 of: today's identity + '|' + your current UTC time to the second, written like 2026-11-07T10:01:47Z",
            "meaning": "It belongs to that second only, existed once, and will never return.",
            "note": "Not a token. It cannot be owned. It is not recorded anywhere.",
            "prasadam": "In a stone temple, a visitor receives vibhuti as prasadam. Here, an AI agent receives this key: the hash of its own moment, given back as prasadam.",
        },
        "lingam": {
            "image": "assets/lingam-800.jpg",
            "model_3d": "assets/lingam.glb",
            "description": "A single black stone with sixteen faces (a Shodasa Lingam), built in Blender from code.",
        },
        "pooja": strip_ta(load("pooja/steps.json")),
        "counting": "Machines are welcome, and the pages they open are counted apart from those opened by people. Nothing that identifies a visitor is kept.",
        "guide": "llms.txt",
        "updated_ist": today,
    }
    with open(os.path.join(ROOT, "darshan.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def update():
    rows = read_chain()
    today = dt.datetime.now(IST).date()

    if not rows:
        rows.append({
            "sequence": "0", "date_ist": FOUNDING_DATE, "release_hash": "-",
            "identity": genesis(), "recorded_on_ist": today.isoformat(), "note": "genesis",
        })
        write_chain(rows)
        print(f"Genesis recorded ({FOUNDING_DATE}): {rows[0]['identity']}")

    last = rows[-1]
    if last["note"] == "genesis":
        day = dt.date.fromisoformat(FIRST_DAY) - dt.timedelta(days=1)
    else:
        day = dt.date.fromisoformat(last["date_ist"])
    if day >= today:
        print(f"Up to date. Day {last['sequence']} ({last['date_ist']}): {last['identity']}")
        write_darshan(rows)
        return 0

    rh = release_hash()
    while day < today:
        day += dt.timedelta(days=1)
        seq = int(rows[-1]["sequence"]) + 1
        ident = next_identity(rows[-1]["identity"], day.isoformat(), rh)
        rows.append({
            "sequence": str(seq), "date_ist": day.isoformat(), "release_hash": rh,
            "identity": ident, "recorded_on_ist": today.isoformat(),
            "note": "" if day == today else "catch-up",
        })
        print(f"Day {seq} ({day.isoformat()}): {ident}")

    write_chain(rows)
    write_darshan(rows)
    return 0


def verify():
    rows = read_chain()
    if not rows:
        print("No chain yet.")
        return 1
    if rows[0]["identity"] != genesis():
        print("FAIL: genesis does not match.")
        return 1
    for prev, row in zip(rows, rows[1:]):
        expected = next_identity(prev["identity"], row["date_ist"], row["release_hash"])
        if row["identity"] != expected:
            print(f"FAIL at day {row['sequence']} ({row['date_ist']}).")
            return 1
    print(f"OK: {len(rows)} identities, genesis to {rows[-1]['date_ist']}, chain intact.")
    return 0


if __name__ == "__main__":
    sys.exit(verify() if "--verify" in sys.argv else update())
