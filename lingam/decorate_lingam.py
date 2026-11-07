"""Analyticeeswarar - daily decoration (alankaram) of the Shodasa Lingam.

The stone is built by build_lingam.py and never changes. This script rebuilds
the same stone (the build is reproducible), adds the chosen decoration on top,
and renders it as a separate image. The bare stone files are never touched.

HOW TO RUN
  1. Choose the decoration and date below.
  2. In Blender: Scripting tab, open this file, Run Script (Alt+P).
     Or from a terminal:  blender -b -P decorate_lingam.py
  build_lingam.py must be in the same folder.

WHAT IT MAKES (in OUTPUT_DIR/alankaram)
  <date>-<decoration>.png   the decorated render
  alankaram_log.csv         one line per render, with its SHA-256
"""

import csv
import datetime as dt
import importlib
import math
import os
import sys

import bpy

# ---------------------------------------------------------------- settings
DECORATION = "vibhuti-kumkum"   # one of: "vibhuti", "vibhuti-kumkum", "sandal-kumkum"
DATE = None                     # None = today (India time), or "2026-11-08"
NOTE = ""                       # optional, e.g. "Pradosham"
# -------------------------------------------------------------------------


def script_dir():
    here = globals().get("__file__", "")
    if here and os.path.exists(here):
        return os.path.dirname(os.path.abspath(here))
    for t in bpy.data.texts:
        if t.filepath and os.path.basename(bpy.path.abspath(t.filepath)) == "decorate_lingam.py":
            return os.path.dirname(bpy.path.abspath(t.filepath))
    raise SystemExit("Save decorate_lingam.py next to build_lingam.py and open it from there.")


sys.path.insert(0, script_dir())
import build_lingam as B  # noqa: E402  (the stone; its main() does not run on import)
importlib.reload(B)


# ------------------------------------------------------- decoration pieces
def front_band(name, z, height, half_angle, mat, thickness=0.0025):
    """A thin strip of paste following the sixteen faces across the front."""
    bm = B.bmesh.new()
    steps = 24
    lower, upper = [], []
    step = 2 * math.pi / B.FACES
    for s in range(steps + 1):
        a = -math.pi / 2 - half_angle + 2 * half_angle * s / steps
        local = (a + math.pi / 2 + step / 2) % step - step / 2
        rr = B.LINGAM_RADIUS * math.cos(math.pi / B.FACES) / math.cos(local) + 0.002
        lower.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        upper.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + height)))
    for s in range(steps):
        bm.faces.new((lower[s], lower[s + 1], upper[s + 1], upper[s]))
    obj = B.mesh_object(name, bm, mat, smooth=True)
    sol = obj.modifiers.new("paste", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    return obj


def front_disc(name, radius, z, out, mat):
    apothem = B.LINGAM_RADIUS * math.cos(math.pi / B.FACES)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=0.003,
                                        location=(0, -apothem - out, z),
                                        rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bev = o.modifiers.new("soft", "BEVEL")
    bev.width = 0.001
    bev.segments = 2
    return o


def mark_height(info):
    return info["peetam_top"] + (info["body_top"] - info["peetam_top"]) * 0.62


def vibhuti(info):
    white = B.material("Vibhuti", (0.80, 0.79, 0.75), 0.95)
    mid = mark_height(info)
    for k, dz in enumerate((-0.048, 0.0, 0.048)):
        front_band(f"Vibhuti line {k + 1}", mid + dz, 0.020, math.radians(50), white)


def kumkum(info, with_sandal=True):
    mid = mark_height(info) + 0.010
    if with_sandal:
        front_disc("Sandal mark", 0.036, mid, 0.0055, B.material("Sandal paste", (0.78, 0.48, 0.16), 0.85))
    front_disc("Kumkum", 0.016, mid, 0.0080, B.material("Kumkum", (0.50, 0.03, 0.02), 0.7))


def sandal_band(info):
    sandal = B.material("Sandal paste", (0.78, 0.48, 0.16), 0.85)
    front_band("Sandal band", mark_height(info) - 0.03, 0.08, math.radians(55), sandal, 0.003)


DECORATIONS = {
    "vibhuti": lambda i: vibhuti(i),
    "vibhuti-kumkum": lambda i: (vibhuti(i), kumkum(i)),
    "sandal-kumkum": lambda i: (sandal_band(i), kumkum(i, with_sandal=False)),
}


# -------------------------------------------------------------------- main
def main():
    if DECORATION not in DECORATIONS:
        raise SystemExit(f"Unknown decoration '{DECORATION}'. Choose one of: {', '.join(DECORATIONS)}")
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    date = DATE or dt.datetime.now(ist).date().isoformat()

    out_dir = os.path.join(B.OUTPUT_DIR, "alankaram")
    os.makedirs(out_dir, exist_ok=True)
    png = os.path.join(out_dir, f"{date}-{DECORATION}.png")

    info = B.build_stone()             # the same bare stone, rebuilt exactly
    DECORATIONS[DECORATION](info)      # the day's decoration, on top
    B.prepare_render(info)

    bpy.context.scene.render.filepath = png
    bpy.ops.render.render(write_still=True)

    log = os.path.join(out_dir, "alankaram_log.csv")
    new = not os.path.exists(log)
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["date_ist", "decoration", "note", "image", "image_sha256",
                        "decorate_script_sha256", "build_script_sha256"])
        w.writerow([date, DECORATION, NOTE.replace(",", ";"), os.path.basename(png),
                    B.sha256_file(png), B.sha256_script("decorate_lingam.py") or "",
                    B.sha256_script("build_lingam.py") or ""])
    print(f"Done. {png}")


if __name__ == "__main__":
    main()
