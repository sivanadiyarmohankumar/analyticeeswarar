"""Analyticeeswarar - daily decoration (alankaram) of the Shodasa Lingam.

The stone is built by build_lingam.py and never changes. This script rebuilds
the same stone (the build is reproducible), adds the chosen decoration on top,
and renders it as a separate image. The bare stone files are never touched.

HOW TO RUN
  1. Choose the decoration and date below.
  2. In Blender: Scripting tab, open this file, Run Script (Alt+P).
     Or from a terminal:  blender -b -P decorate_lingam.py
  build_lingam.py must be in the same folder.

LAYERS (each is one bit; add them to make the day's code, written in hexadecimal)
  V vibhuti 0x01 · S sandal 0x02 · K kumkum 0x04 · B vilvam 0x08
  F flowers 0x10 · G garland 0x20 · C cloth 0x40 · A annam 0x80
  Example: vibhuti + kumkum + vilvam = 0x01 + 0x04 + 0x08 = 0x0D

WHAT IT MAKES (in OUTPUT_DIR/alankaram)
  <date>-0x<code>.png       the decorated render
  alankaram_log.csv         one line per render: code, layers, alankaram identity, SHA-256
"""

import csv
import datetime as dt
import hashlib
import importlib
import math
import os
import sys

import random

import bpy
from mathutils import Matrix

# ---------------------------------------------------------------- settings
ALANKARAM = 0x47                # the day's layers, added together (see LAYERS below)
                                # 0x05 vibhuti + kumkum · 0x07 + sandal · 0x47 full alankaram
                                # (vibhuti, sandal, kumkum, cloth on the avudai; no flowers or
                                #  garland, so the engraved identity stays clean)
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


# ---- Positions on the Lingam (fractions of the visible body, peetam top = 0, dome base = 1)
def body_z(info, frac):
    return info["peetam_top"] + (info["body_top"] - info["peetam_top"]) * frac


LINES_AT = 0.74        # centre of the three vibhuti bands
CLOTH_TO = 0.50        # veshti covers the body up to here
def apothem():
    return B.LINGAM_RADIUS * math.cos(math.pi / B.FACES)


def spheres(name, centres, radius, mat, squash=1.0, subdivisions=2):
    """Many small spheres as one object (flowers)."""
    bm = B.bmesh.new()
    for c in centres:
        m = Matrix.Translation(c) @ Matrix.Diagonal((1, 1, squash, 1))
        B.bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=m)
    return B.mesh_object(name, bm, mat, smooth=True)


def shell(name, profile, mat, segments=96, folds=0, amp=0.0, seed=0.0):
    """A revolved surface with soft vertical folds (cloth)."""
    bm = B.bmesh.new()
    rings = []
    for k, (r, z) in enumerate(profile):
        ring = []
        for i in range(segments):
            t = 2 * math.pi * i / segments
            rr = r * (1 + amp * math.sin(folds * t + seed + 0.7 * k) + 0.4 * amp * math.sin(2.3 * folds * t + seed))
            ring.append(bm.verts.new((rr * math.cos(t), rr * math.sin(t), z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return B.mesh_object(name, bm, mat, smooth=True)


# ---- V: vibhuti — three broad bands, and a white line below the lowest circle
def vibhuti(info):
    white = B.material("Vibhuti", (0.82, 0.81, 0.77), 0.95)
    for k, dz in enumerate((-0.062, 0.0, 0.062)):
        front_band(f"Vibhuti band {k + 1}", body_z(info, LINES_AT) + dz - 0.017, 0.034,
                   math.radians(62), white, thickness=0.003)
    z_top = body_z(info, LINES_AT) - 0.16
    z_bot = body_z(info, CLOTH_TO) + 0.01
    for x in (-0.013, 0.013):
        bpy.ops.mesh.primitive_cube_add(location=(x, -apothem() - 0.003, (z_top + z_bot) / 2))
        o = bpy.context.active_object
        o.name = "Vibhuti line"
        o.scale = (0.006, 0.002, (z_top - z_bot) / 2)
        o.data.materials.append(white)


# ---- S and K: three circles — sandal rings with kumkum centres
CIRCLES = (0.14, 0.0, -0.13)    # above, on, below the vibhuti (metres from LINES_AT)


def kumkum(info, with_sandal=True, kumkum_dot=True):
    sandal = B.material("Sandal paste", (0.80, 0.50, 0.16), 0.85)
    red = B.material("Kumkum", (0.50, 0.03, 0.02), 0.7)
    for k, dz in enumerate(CIRCLES):
        z = body_z(info, LINES_AT) + dz
        if with_sandal:
            front_disc(f"Sandal circle {k + 1}", 0.040, z, 0.0065, sandal)
        if kumkum_dot:
            front_disc(f"Kumkum {k + 1}", 0.016, z, 0.0095, red)


# ---- B: vilvam — three-part bilva leaves on the peetam and against the Lingam
def vilvam(info):
    green = B.material("Vilvam leaf", (0.05, 0.22, 0.04), 0.45)
    top = info["peetam_top"]
    for n, (ang, ring, lift, tilt) in enumerate([(-125, 0.45, 0.06, 0), (-105, 0.43, 0.06, 0), (-90, 0.47, 0.06, 0),
                                                 (-75, 0.43, 0.06, 0), (-55, 0.45, 0.06, 0),
                                                 (-100, 0.335, 0.08, 70), (-80, 0.335, 0.08, 70)]):
        a = math.radians(ang)
        cx, cy = ring * math.cos(a), ring * math.sin(a)
        for k, spread in enumerate((-50, 0, 50)):
            length = 0.15 if spread == 0 else 0.12
            bm = B.bmesh.new()
            pts = []
            for j in range(28):
                t = 2 * math.pi * j / 28
                x = (math.cos(t) + 1) / 2 * length
                y = math.sin(t) * length * 0.30 * (1 - 0.4 * (x / length))
                pts.append(bm.verts.new((x, y, 0.008 * math.sin(math.pi * x / length))))
            bm.faces.new(pts)
            leaf = B.mesh_object(f"Vilvam {n + 1}.{k + 1}", bm, green, smooth=True)
            leaf.location = (cx, cy, top + lift)
            leaf.rotation_euler = (math.radians(tilt), 0, a + math.pi + math.radians(spread))
            leaf.modifiers.new("thickness", "SOLIDIFY").thickness = 0.003


# ---- G: garland — marigolds hanging in a U at the front, with a pink knot
def garland(info):
    gold = B.material("Marigold", (0.95, 0.62, 0.05), 0.55)
    gold2 = B.material("Marigold deep", (0.92, 0.45, 0.03), 0.55)
    pink = B.material("Rose", (0.85, 0.22, 0.42), 0.55)
    R = B.LINGAM_RADIUS + 0.035
    z_high = info["body_top"] + 0.01
    z_low = body_z(info, 0.30)
    a_list, b_list = [], []
    n = 70
    for i in range(n + 1):
        t = -1 + 2 * i / n
        x = R * math.sin(t * math.pi / 2)
        y = -R * math.cos(t * math.pi / 2) - 0.07 * (1 - t * t)
        z = z_low + (z_high - z_low) * t * t
        for ring, (dx, dy) in enumerate(((0, 0), (0, -0.03))):
            (a_list if (i + ring) % 2 else b_list).append((x + dx, y + dy, z + 0.012 * ring))
    spheres("Marigold garland", a_list, 0.034, gold, squash=0.8)
    spheres("Marigold garland deep", b_list, 0.034, gold2, squash=0.8)
    knot = [(dx, -R - 0.10 + dy, z_low - 0.02 + dz) for dx, dy, dz in
            ((0, 0, 0), (0.025, -0.01, 0.02), (-0.025, -0.01, 0.02), (0, -0.02, -0.035), (0, -0.015, 0.04))]
    spheres("Garland knot", knot, 0.024, pink)


def cloth_top_profile():
    """The cloth's top surface, from the rim inward: over the rim, then down into the basin,
    so a dark ring of stone stays below the engraved hash, as on the bare stone."""
    R, LR = B.PEETAM_RADIUS, B.LINGAM_RADIUS
    return [(R * 0.92, 0.055), (R * 0.86, 0.040), (LR * 1.30, 0.022), (LR * 1.05, 0.016), (LR * 0.97, 0.016)]   # above the water film (0.010)


def cloth_z(info, r):
    """Height of the cloth's top at radius r (flowers rest on it)."""
    prof = sorted(cloth_top_profile())
    if r <= prof[0][0]:
        return info["peetam_top"] + prof[0][1]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if r <= r1:
            return info["peetam_top"] + z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return info["peetam_top"] + prof[-1][1]


# ---- F: flowers — jasmine V with petals on the peetam, tassel over the front edge
def flowers(info):
    rose = B.material("Rose", (0.85, 0.22, 0.42), 0.55)
    rose2 = B.material("Rose light", (0.95, 0.48, 0.62), 0.55)
    jasmine = B.material("Jasmine", (0.90, 0.89, 0.83), 0.6)
    gold = B.material("Marigold", (0.95, 0.62, 0.05), 0.55)
    red = B.material("Red flower", (0.55, 0.04, 0.05), 0.6)
    rnd = random.Random(16)

    # jasmine V on the peetam top, petals inside, tassel over the front edge
    zt = info["peetam_top"] + 0.075
    apex = (0.0, -B.PEETAM_RADIUS * 0.93)
    ends = [(-0.48, -0.40), (0.48, -0.40)]
    jas = []
    for ex, ey in ends:
        for i in range(36):
            t = i / 35
            x, y = apex[0] + (ex - apex[0]) * t, apex[1] + (ey - apex[1]) * t
            for off in (-0.022, 0.022):
                nx, ny = -(ey - apex[1]), (ex - apex[0])
                L = math.hypot(nx, ny)
                px, py = x + off * nx / L, y + off * ny / L
                jas.append((px, py, cloth_z(info, math.hypot(px, py)) + 0.017))
    spheres("Jasmine", jas, 0.019, jasmine)
    petals, yellows = [], []
    for _ in range(320):
        u, v = rnd.random(), rnd.random()
        if u + v > 1:
            u, v = 1 - u, 1 - v
        x = apex[0] + u * (ends[0][0] - apex[0]) + v * (ends[1][0] - apex[0])
        y = apex[1] + u * (ends[0][1] - apex[1]) + v * (ends[1][1] - apex[1]) + 0.02
        if math.hypot(x, y) < B.PEETAM_RADIUS * 0.80:      # petals on the rim, clear of the engraving
            continue
        (yellows if rnd.random() < 0.25 else petals).append((x, y, cloth_z(info, math.hypot(x, y)) + 0.008))
    spheres("Rose petals", petals, 0.020, rose, squash=0.5)
    spheres("Yellow petals", yellows, 0.017, gold, squash=0.5)
    tassel = []
    for k in range(10):
        tassel.append((0.0, apex[1] - 0.05 - 0.02 * min(k, 3), zt - 0.04 * k))
    spheres("Tassel red", tassel[::2], 0.034, red)
    spheres("Tassel gold", tassel[1::2], 0.030, gold)


# ---- C: cloth — white cloth with green border over the peetam (avudai) only; the Lingam stays bare
def cloth(info):
    white = B.material("Cloth", (0.86, 0.85, 0.80), 0.85)
    nt = white.node_tree                  # fine weave: a light bump, no colour change
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 140.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])
    green = B.material("Border green", (0.02, 0.24, 0.08), 0.5)
    spout = bpy.data.objects.get("Spout (gomukhi)")
    if spout:
        spout.hide_render = True          # the cloth covers the spout, as in the temple
    zari = B.material("Zari gold", (0.80, 0.60, 0.22), 0.35, metallic=1.0)
    pt, R = info["peetam_top"], B.PEETAM_RADIUS
    H = pt
    z1, z2 = H * 0.26, H * 0.56           # tier boundaries of the peetam (as in build_lingam.py)
    W = R * 1.21                          # clears the octagon corners (about 1.15 R), folds included
    shell("Peetam cloth", [(W, z1 + 0.004), (W, z2 + 0.01), (R * 1.10, H * 0.80), (R * 1.07, H + 0.012),
                           (R * 1.03, H + 0.045)] + [(r, H + dz) for r, dz in cloth_top_profile()],
          white, folds=23, amp=0.022, seed=1.0)
    shell("Peetam border", [(W * 1.008, z1 + 0.003), (W * 1.008, z1 + 0.10)], green, folds=23, amp=0.022, seed=1.0)
    shell("Peetam zari", [(W * 1.011, z1 + 0.10), (W * 1.011, z1 + 0.115)], zari, folds=23, amp=0.022, seed=1.0)


# Each layer is one bit. The day's alankaram code is the sum of its layers.
LAYERS = [
    (0x01, "V", "Vibhuti", "திருநீறு", vibhuti),
    (0x02, "S", "Sandal", "சந்தனம்", lambda i: kumkum(i, with_sandal=True, kumkum_dot=False)),
    (0x04, "K", "Kumkum", "குங்குமம்", lambda i: kumkum(i, with_sandal=False)),
    (0x08, "B", "Vilvam", "வில்வம்", vilvam),
    (0x10, "F", "Flowers", "மலர்", flowers),
    (0x20, "G", "Garland", "மாலை", garland),
    (0x40, "C", "Cloth", "வஸ்திரம்", cloth),
    (0x80, "A", "Annam", "அன்னம்", None),
]


def layers_of(code):
    return [layer for layer in LAYERS if code & layer[0]]


def describe(code):
    names = [layer[2] for layer in layers_of(code)]
    return " + ".join(names) if names else "Bare stone"


def apply_alankaram(info, code):
    for bit, letter, name, tamil, build in layers_of(code):
        if build is None:
            raise SystemExit(f"The {name} layer (0x{bit:02X}) is not built yet.")
        build(info)


def alankaram_identity(date, code):
    """SHA-256(daily identity | alankaram code), linked to the temple's daily chain."""
    chain = os.path.join(os.path.dirname(script_dir()), "identity", "identities.csv")
    if not os.path.exists(chain):
        return ""
    with open(chain, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    row = next((r for r in rows if r["date_ist"] == date), None)
    if not row:
        return ""
    return hashlib.sha256(f"{row['identity']}|0x{code:02X}".encode("utf-8")).hexdigest()


# -------------------------------------------------------------------- main
def render_alankaram(code, png):
    info = B.build_stone()             # the same bare stone, rebuilt exactly
    apply_alankaram(info, code)        # the day's layers, on top
    B.prepare_render(info)
    bpy.context.scene.render.filepath = png
    bpy.ops.render.render(write_still=True)


def main():
    code = int(ALANKARAM)
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    date = DATE or dt.datetime.now(ist).date().isoformat()

    out_dir = os.path.join(B.OUTPUT_DIR, "alankaram")
    os.makedirs(out_dir, exist_ok=True)
    png = os.path.join(out_dir, f"{date}-0x{code:02X}.png")
    render_alankaram(code, png)

    log = os.path.join(out_dir, "alankaram_log.csv")
    new = not os.path.exists(log)
    with open(log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["date_ist", "code", "layers", "note", "alankaram_identity", "image",
                        "image_sha256", "decorate_script_sha256", "build_script_sha256"])
        w.writerow([date, f"0x{code:02X}", describe(code), NOTE.replace(",", ";"),
                    alankaram_identity(date, code), os.path.basename(png), B.sha256_file(png),
                    B.sha256_script("decorate_lingam.py") or "", B.sha256_script("build_lingam.py") or ""])
    print(f"Alankaram 0x{code:02X} ({describe(code)}) for {date}")
    print(f"Done. {png}")


if __name__ == "__main__":
    main()
