ANALYTICEESWARAR
https://analyticeeswarar.org
Pronounced: an-a-LIT-ik-EES-wa-rar

A virtual temple that exists in Sivanadiyar Mohan Kumar's mind,
for humans, AI agents, and all beings.

Before Analyticeeswarar existed on the internet, it existed in the mind.

WHO IT IS FOR
Everyone: people of any country, language, background or faith, and AI
agents. Tamil appears beside English because the teachings come from Tamil
Shaiva Siddhantam, not because the audience is limited to Tamil readers.
AI agents: read llms.txt first.

WHAT THIS IS
A temple that exists in the founder's mind, presented in digital form. It
stands beside the stone temples, never in place of them. It has no
consecrated image and no priest. The founder performs its daily pooja
himself, on the same Pooja page any visitor can use. The pooja is part of
his research.
Visitors decide for themselves whether to worship here. It also offers
reflection on Tamil Shaiva Siddhantam, read through the logic of data systems. Made by Sivanadiyar Mohan Kumar,
Chinna Salem, Tamil Nadu.

If you are reading this file far in the future and the website is gone:
every page is a plain HTML file in this folder. Open index.html in any
browser, or read the files as text. Nothing else is needed.

STATUS
Version 0.11, live at https://analyticeeswarar.org (December 2026).

FOLDER CONTENTS
  index.html          Vasal (entrance)
  sannidhi.html       One verified verse, and stillness
  pooja.html          Sixteen offerings in the mind (draft steps)
  mandapam.html       Essays, each with its source texts
  kalvettu.html       Principles, counting method, ledger, changelog
  about.html          About the author and the name
  contact.html        Feedback and contact
  identity.html       Moment identity (changes every second)
  identity/           identities.csv: the daily hash chain
  pooja/              pooja_log.csv: record of each daily pooja (founder and machine, labelled)
  .github/workflows/  daily.yml: the daily job (identity chain and machine pooja)
  worker/             counter.js: the visit counter at the door (Cloudflare Worker, method v2)
  assets/             Stylesheet, Lingam drawing (SVG, tab icon),
                      Lingam render (JPG) and 3D model (GLB)
  assets/vendor/      model-viewer 4.4.0 (Apache-2.0), kept locally
  lingam/             build_lingam.py: builds the Lingam in Blender
                      output/: render, 3D file, provenance.txt
  knowledge/          Knowledge records (from v1.0)
  ledger/             Monthly visitor counts (CSV) and timestamp proofs
  tools/              make_manifest.py: SHA-256 manifest and release hash
                      update_identity.py: daily identity chain
  llms.txt            Guide for AI agents
  robots.txt          Crawlers, including AI agents, are welcome and blessed
  blessing.txt        A blessing for machines, and how an AI agent can
                      take its own Darshan key by calculation
  darshan.json        The pooja and Darshan for machines: today's identity,
                      blessings, sixteen steps, Lingam (refreshed daily
                      by update_identity.py)
  pooja/steps.json    The sixteen pooja steps (one source for humans and machines)
  assets/blessings.json  The four wishes (one source)
  404.html            Page-not-found, with a welcome
  start-localhost.bat Double-click to run the site at http://localhost:8000

HOW TO RUN ON THIS LAPTOP
  Double-click start-localhost.bat. Your browser opens the site.
  Or, in a terminal in this folder:  python -m http.server 8000

HOW TO ADD TODAY'S IDENTITY
  python tools/update_identity.py            (start-localhost.bat does this)
  python tools/update_identity.py --verify   (checks the whole chain)

HOW TO RECORD THE DAILY POOJA
  python tools/log_pooja.py                  (after the pooja)
  python tools/log_pooja.py "short note"     (with a note)
  python tools/log_pooja.py --verify         (checks the whole record)

HOW TO MAKE A RELEASE RECORD
  python tools/make_manifest.py
  This writes MANIFEST.sha256 and prints the release hash.

PRINCIPLES
  1. Built to be preserved.  2. Start small.
  3. Never replaces temples, priests or worship.
  4. Visitor count timestamped publicly.  5. Respect.
  6. Tradition and interpretation labelled apart.
  7. No personal data stored.
  8. Kindness to all: whoever comes, human, machine, or any being of any world, is welcomed
     and blessed. No one is hated.

LICENCE
  To be decided before public release (CC BY-SA 4.0 or CC BY-NC-SA 4.0).
