"""Analyticeeswarar - build the SHA-256 manifest and release hash.

Run from the project folder:
    python tools/make_manifest.py

Writes MANIFEST.sha256 (one line per file: "<sha256>  <path>") and prints the
release hash, which is the SHA-256 of MANIFEST.sha256 itself. Only the Python
standard library is used, so this keeps working for a very long time.
"""

import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = "MANIFEST.sha256"
SKIP_DIRS = {".git", "__pycache__"}
SKIP_FILES = {MANIFEST}
SKIP_SUFFIXES = (".ots",)  # timestamp proofs are added after hashing


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def main():
    lines = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name in SKIP_FILES or name.endswith(SKIP_SUFFIXES):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            lines.append(f"{sha256_file(full)}  {rel}")

    lines.sort(key=lambda line: line.split("  ", 1)[1])
    content = "\n".join(lines) + "\n"
    with open(os.path.join(ROOT, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)

    release_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    print(f"{len(lines)} files hashed into {MANIFEST}")
    print(f"Release hash: {release_hash}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
