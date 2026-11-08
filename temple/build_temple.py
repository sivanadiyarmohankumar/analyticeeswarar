"""Analyticeeswarar - the full temple, built from code (Version 0.3: walls, gopurams, main axis, shrines).

The temple that exists in Sivanadiyar Mohan Kumar's mind, in digital form.
Not a replica of any existing temple.

HOW TO RUN
  In Blender: Scripting tab, open this file, Run Script (Alt+P).
  Or:  blender -b -P build_temple.py

Directions: east is -Y (the walk begins there, facing west), north is +X.
All sizes are in metres and are settings below. Change a number, run again.

Version 0.1 builds: ground, outer wall, inner wall, four outer gopurams
(east Rajagopuram 9 tiers, the others 7), and the inner east gate.
Version 0.2 adds the main axis: flagstaff, offering stone, Nandi, the sixteen-pillar
hall, the inner hall and the sanctum with its vimana and the Shodasa Lingam.
Version 0.3 adds the shrines of Analyticeeswari (Ambal), Vinayagar and Murugan,
63 niches for the Nayanmars, and 112 lamps around the sanctum.
Only the Lingam is shown as an image. Every other shrine, niche and Nandi's plinth
is a placeholder holding a lamp, and is named in the walk. No statues are made.
"""

import hashlib
import math
import os

import bpy
import bmesh  # after bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- settings
OUTPUT_DIR = os.environ.get("AE_OUTPUT") or os.path.join(
    os.path.expanduser("~"), "Documents", "analyticeeswarar", "temple", "output")

# Outer wall (prakaram): x from -OUTER_X to +OUTER_X, y from OUTER_Y0 (east) to OUTER_Y1 (west)
OUTER_X = 75.0
OUTER_Y0, OUTER_Y1 = -90.0, 90.0
OUTER_WALL_HEIGHT = 6.0
WALL_THICKNESS = 1.6

# Inner wall: large, so it can hold the sanctum, Ambal, Vinayagar, Murugan,
# the 63 Nayanmars and plots for future shrines
INNER_X = 55.0
INNER_Y0, INNER_Y1 = -45.0, 75.0
INNER_WALL_HEIGHT = 5.0

# Gopurams: (tiers, width along the wall, depth through the wall, base height, tier height)
RAJAGOPURAM = dict(tiers=9, width=26.0, depth=17.0, base=11.0, tier=3.3)   # east
GOPURAM = dict(tiers=7, width=20.0, depth=13.0, base=9.0, tier=3.0)        # north, south, west
INNER_GATE = dict(tiers=3, width=13.0, depth=9.0, base=7.0, tier=2.6)      # inner east gate
TOP_SHRINK = 0.45          # top tier width as a fraction of the base width
KALASAMS_EXTRA = 2         # kalasams on the ridge = tiers + this (11 east, 9 others)

# The main axis, east to west (y). Floor of the sanctum complex is PLATFORM high.
FLAGSTAFF_Y, BALIPEETAM_Y, NANDI_Y = -74.0, -64.0, -55.0
HALL_Y = (-27.0, -6.0)        # sixteen-pillar hall (4 x 4 pillars)
HALL_HALF_WIDTH = 9.0
INNER_HALL_Y = (-6.0, 5.0)
SANCTUM_Y = (5.0, 17.0)       # outer walls of the sanctum
SANCTUM_HALF_WIDTH = 6.0
PLATFORM = 1.0
LINGAM_SCALE = 1.25
LINGAM_GLB = os.path.join(os.path.dirname(os.path.abspath(globals().get("__file__", "."))),
                          "..", "assets", "lingam.glb")
if not os.path.exists(LINGAM_GLB):
    LINGAM_GLB = os.path.join(os.path.expanduser("~"), "Documents", "analyticeeswarar",
                              "assets", "lingam.glb")
LAMP_COLOUR = (1.0, 0.55, 0.25)

# Shrines inside the inner courtyard (centre x, centre y, half size, vimana storeys)
AMBAL = dict(name="Analyticeeswari", x=26.0, y=9.0, half=5.0, tiers=2)     # north of the sanctum
VINAYAGAR = dict(name="Vinayagar", x=-44.0, y=60.0, half=3.6, tiers=1)     # south-west corner
MURUGAN = dict(name="Murugan", x=44.0, y=60.0, half=3.6, tiers=1)          # north-west corner
NAYANMARS = 63             # niches along the south wall, each with a lamp
NAYANMAR_ROW_Y = (-36.0, 56.0)
LAMPS = 112                # lamps around the sanctum, one for each meditation
LAMP_RING = (11.5, -7.0, 23.0)   # half width, east end, west end (the hall is left open)

STONE_COLOUR = (0.36, 0.32, 0.27)
PAVING_COLOUR = (0.40, 0.37, 0.33)
GROUND_COLOUR = (0.47, 0.36, 0.25)
GOLD_COLOUR = (0.80, 0.52, 0.18)

RENDER_ENGINE = "CYCLES"
SAMPLES = int(os.environ.get("AE_SAMPLES", 32))
RESOLUTION = (1280, 800)
# -------------------------------------------------------------------------


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                  bpy.data.cameras, bpy.data.worlds):
        for item in list(block):
            block.remove(item)


def material(name, colour, rough=0.85, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return mat


class Builder:
    """Collects boxes, spheres and cones into one mesh per material."""

    def __init__(self, name, mat):
        self.name, self.mat, self.bm = name, mat, bmesh.new()

    def box(self, x0, x1, y0, y1, z0, z1, frame=Matrix()):
        m = (frame @ Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
             @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)

    def sphere(self, centre, r, frame=Matrix()):
        bmesh.ops.create_uvsphere(self.bm, u_segments=14, v_segments=8, radius=r,
                                  matrix=frame @ Matrix.Translation(centre))

    def ellipsoid(self, centre, radii, frame=Matrix()):
        bmesh.ops.create_uvsphere(self.bm, u_segments=20, v_segments=12, radius=1.0,
                                  matrix=frame @ Matrix.Translation(centre)
                                  @ Matrix.Diagonal((*radii, 1)))

    def cone(self, centre, r1, r2, depth, frame=Matrix(), rot=Matrix(), segs=14):
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                              radius1=r1, radius2=r2, depth=depth,
                              matrix=frame @ Matrix.Translation(centre) @ rot)

    def finish(self, smooth=False):
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        if smooth:
            for poly in me.polygons:
                poly.use_smooth = True
        me.materials.append(self.mat)
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def pilasters(b, x0, x1, y_face, out, z0, z1, frame, step=2.4, skip=None):
    """A row of shallow pilasters on a face at y = y_face, standing out by `out`."""
    n = max(2, int((x1 - x0) / step))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if skip and skip[0] < x < skip[1]:
            continue
        ya, yb = sorted((y_face, y_face + out))
        b.box(x - 0.3, x + 0.3, ya, yb, z0, z1, frame)


def parapet(stone, w, d, z, frame):
    """The row of miniature pavilions along the top of a storey: small square
    kutas with domed tops alternating with oblong shalas with barrel tops."""
    s = max(0.7, min(1.25, d * 0.11))
    h = s * 1.1
    along_x = Matrix.Rotation(math.pi / 2, 4, "Y")
    along_y = Matrix.Rotation(math.pi / 2, 4, "X")
    for length, depth_half, axis in ((w, d / 2, "x"), (d, w / 2, "y")):
        n = max(3, int(length / (s * 2.1)))
        if n % 2 == 0:
            n += 1
        for side in (-1, 1):
            for i in range(n):
                u = -length / 2 + s / 2 + (length - s) * i / (n - 1)
                v = side * (depth_half - s * 0.35)
                kuta = (i % 2 == 0)
                a = s / 2 if kuta else s * 0.85
                if axis == "x":
                    x0, x1, y0, y1 = u - a, u + a, v - s / 2, v + s / 2
                else:
                    x0, x1, y0, y1 = v - s / 2, v + s / 2, u - a, u + a
                if axis == "y" and i in (0, n - 1):
                    continue                              # corners already placed
                stone.box(x0, x1, y0, y1, z, z + h, frame)
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                if kuta:
                    stone.sphere((cx, cy, z + h + s * 0.15), s * 0.48, frame)
                else:
                    rot = along_x if axis == "x" else along_y
                    stone.cone((cx, cy, z + h), s * 0.45, s * 0.45, 2 * a, frame, rot, segs=12)


def gopuram(stone, gold, dark, spec, frame):
    """A gopuram in local coordinates: x along the wall, y through the wall, z up.
    The passage runs along y through the middle of the base."""
    T, W, D, HB, HT = spec["tiers"], spec["width"], spec["depth"], spec["base"], spec["tier"]
    door_w, door_h = W * 0.18, HB * 0.62

    # plinth and stone base with the passage
    stone.box(-W / 2 - 1, W / 2 + 1, -D / 2 - 1, D / 2 + 1, 0, 1.0, frame)
    stone.box(-W / 2, -door_w / 2, -D / 2, D / 2, 1.0, HB, frame)
    stone.box(door_w / 2, W / 2, -D / 2, D / 2, 1.0, HB, frame)
    stone.box(-door_w / 2, door_w / 2, -D / 2, D / 2, door_h, HB, frame)
    for face, out in ((-D / 2, -0.35), (D / 2, 0.35)):
        pilasters(stone, -W / 2 + 0.6, W / 2 - 0.6, face, out, 1.0, HB - 1.2, frame,
                  skip=(-door_w / 2 - 0.5, door_w / 2 + 0.5))
    stone.box(-W / 2 - 0.9, W / 2 + 0.9, -D / 2 - 0.9, D / 2 + 0.9, HB - 1.2, HB - 0.5, frame)
    stone.box(-W / 2 - 0.4, W / 2 + 0.4, -D / 2 - 0.4, D / 2 + 0.4, HB - 0.5, HB, frame)
    parapet(stone, W, D, HB, frame)

    # storeys: each narrower, with pilasters, a window in the central bay,
    # a deep cornice and a parapet of miniature pavilions
    z = HB
    for t in range(T):
        k = (t / T) ** 0.9
        w = W * 0.92 * (1 - (1 - TOP_SHRINK) * k)
        d = D * 0.86 * (1 - 0.42 * k)
        core = HT * 0.62
        stone.box(-w / 2, w / 2, -d / 2, d / 2, z, z + core, frame)
        bay = w * 0.22
        stone.box(-bay / 2, bay / 2, -d / 2 - 0.4, d / 2 + 0.4, z, z + core, frame)
        win_w, win_h = bay * 0.45, core * 0.62
        for face in (-1, 1):
            y = face * (d / 2 + 0.4)
            dark.box(-win_w / 2, win_w / 2, min(y, y + face * 0.04), max(y, y + face * 0.04),
                     z + core * 0.12, z + core * 0.12 + win_h, frame)
        for face, out in ((-d / 2, -0.22), (d / 2, 0.22)):
            pilasters(stone, -w / 2 + 0.4, w / 2 - 0.4, face, out, z, z + core,
                      frame, step=1.8, skip=(-bay / 2 - 0.2, bay / 2 + 0.2))
        stone.box(-w / 2 - 0.7, w / 2 + 0.7, -d / 2 - 0.7, d / 2 + 0.7,
                  z + core, z + core + HT * 0.12, frame)             # cornice
        top = z + core + HT * 0.12
        parapet(stone, w, d, top, frame)
        z += HT

    # barrel-vaulted crown (shala) and the row of kalasams
    w = W * 0.92 * TOP_SHRINK * 0.98
    r = D * 0.86 * (1 - 0.42) * 0.55
    stone.box(-w / 2, w / 2, -r, r, z, z + 0.8, frame)
    vault = Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Diagonal((1.25, 1, 1, 1))
    stone.cone((0, 0, z + 0.8), r, r, w, frame, vault, segs=24)
    for cx in (-w / 2, w / 2):                              # rounded gable ends
        stone.sphere((cx * 0.97, 0, z + 0.8 + r * 0.25), r * 0.42, frame)
    n = T + KALASAMS_EXTRA
    top = z + 0.8 + r * 1.25
    for i in range(n):
        x = -w * 0.42 + w * 0.84 * i / (n - 1)
        gold.cone((x, 0, top + 0.25), 0.35, 0.35, 0.5, frame)
        gold.sphere((x, 0, top + 0.95), 0.55, frame)
        gold.cone((x, 0, top + 1.85), 0.35, 0.02, 0.9, frame)
    return top + 2.3                                         # total height


def frame_at(x, y, angle):
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(angle, 4, "Z")


def wall_ring(stone, x, y0, y1, height, gates):
    """Rectangular wall with gaps for gopurams. gates: side -> gap width."""
    t = WALL_THICKNESS

    def run_x(yc, x0, x1, gap):          # wall along x at y = yc
        for a, b in ((x0, -gap / 2), (gap / 2, x1)) if gap else ((x0, x1),):
            stone.box(a, b, yc - t / 2, yc + t / 2, 0, height)
            stone.box(a, b, yc - t / 2 - 0.3, yc + t / 2 + 0.3, height, height + 0.4)

    def run_y(xc, ya, yb, gap):          # wall along y at x = xc, gap centred on the middle
        mid = (ya + yb) / 2
        for a, b in ((ya, mid - gap / 2), (mid + gap / 2, yb)) if gap else ((ya, yb),):
            stone.box(xc - t / 2, xc + t / 2, a, b, 0, height)
            stone.box(xc - t / 2 - 0.3, xc + t / 2 + 0.3, a, b, height, height + 0.4)

    run_x(y0, -x - t / 2, x + t / 2, gates.get("east", 0))
    run_x(y1, -x - t / 2, x + t / 2, gates.get("west", 0))
    run_y(x, y0, y1, gates.get("north", 0))
    run_y(-x, y0, y1, gates.get("south", 0))


def ground(paving_mat, ground_mat):
    g = Builder("Ground", ground_mat)
    g.box(-2000, 2000, -2000, 2000, -0.5, 0)
    g.finish()
    p = Builder("Courtyard paving", paving_mat)
    p.box(-OUTER_X, OUTER_X, OUTER_Y0, OUTER_Y1, 0, 0.05)
    p.box(-14, 14, OUTER_Y0 - 60, OUTER_Y0, 0, 0.05)        # approach path from the east
    p.finish()


def pillar(b, x, y, z0, h, w=0.8):
    """A square temple pillar: base block, shaft, bracket capital."""
    b.box(x - w * 0.7, x + w * 0.7, y - w * 0.7, y + w * 0.7, z0, z0 + 0.6)
    b.box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0 + 0.6, z0 + h - 0.6)
    b.box(x - w * 0.62, x + w * 0.62, y - w * 0.62, y + w * 0.62, z0 + h * 0.45, z0 + h * 0.55)
    b.box(x - w * 1.1, x + w * 1.1, y - w * 0.45, y + w * 0.45, z0 + h - 0.6, z0 + h)


def roof(b, x0, x1, y0, y1, z, thick=0.6, over=0.8):
    b.box(x0 - over, x1 + over, y0 - over, y1 + over, z, z + thick)
    b.box(x0 - over * 0.3, x1 + over * 0.3, y0 - over * 0.3, y1 + over * 0.3,
          z + thick, z + thick + 0.5)


def flagstaff(stone, gold):
    y = FLAGSTAFF_Y
    for i, (half, h) in enumerate(((1.6, 0.5), (1.2, 0.5), (0.8, 0.6))):
        z0 = sum(hh for _, hh in ((1.6, 0.5), (1.2, 0.5), (0.8, 0.6))[:i])
        stone.box(-half, half, y - half, y + half, z0, z0 + h)
    gold.cone((0, y, 1.6 + 7.5), 0.32, 0.22, 15.0)                  # the staff
    for k in range(3):                                               # three arms near the top
        z = 1.6 + 13.2 + k * 0.45
        gold.box(-0.9 + k * 0.12, 0.9 - k * 0.12, y - 0.12, y + 0.12, z, z + 0.18)
    gold.sphere((0, y, 1.6 + 15.3), 0.35)


def balipeetam(stone):
    y = BALIPEETAM_Y
    stone.box(-1.4, 1.4, y - 1.4, y + 1.4, 0, 0.4)
    stone.box(-1.0, 1.0, y - 1.0, y + 1.0, 0.4, 1.1)
    stone.ellipsoid((0, y, 1.25), (1.1, 1.1, 0.35))                  # lotus top
    stone.ellipsoid((0, y, 1.55), (0.45, 0.45, 0.25))


def nandi(stone):
    """Nandi's pavilion with an empty plinth. Only the Lingam is shown as an image;
    every other figure is a placeholder, named in the walk."""
    y, z0 = NANDI_Y, 1.3
    stone.box(-3.2, 3.2, y - 3.2, y + 3.2, 0, 0.5)                   # pavilion floor
    stone.box(-1.0, 1.0, y - 1.9, y + 1.9, 0.5, z0)                  # plinth
    for px in (-2.6, 2.6):
        for py in (-2.6, 2.6):
            pillar(stone, px, y + py, 0.5, 4.2, 0.6)
    roof(stone, -2.8, 2.8, y - 2.8, y + 2.8, 4.7, 0.5, 0.5)


def axis_halls(stone, gold, dark, lamp_mat):
    hw = HALL_HALF_WIDTH
    y0, y1 = HALL_Y[0] - 1, SANCTUM_Y[1] + 1
    stone.box(-hw - 1, hw + 1, y0, y1, 0, PLATFORM)                  # platform
    for k in range(3):                                               # steps on the east
        stone.box(-3, 3, y0 - 1.2 + k * 0.4, y0, 0, PLATFORM * (k + 1) / 3)

    # sixteen-pillar hall: 4 x 4
    xs = [-hw + 2.2 + (2 * hw - 4.4) * i / 3 for i in range(4)]
    ys = [HALL_Y[0] + 2.0 + (HALL_Y[1] - HALL_Y[0] - 4.0) * j / 3 for j in range(4)]
    for x in xs:
        for y in ys:
            pillar(stone, x, y, PLATFORM, 5.2)
    roof(stone, -hw, hw, HALL_Y[0], HALL_Y[1], PLATFORM + 5.2)

    # inner hall: side walls, open east end, roof
    a, b = INNER_HALL_Y
    for sx in (-1, 1):
        stone.box(sx * 5.0 - 0.6, sx * 5.0 + 0.6, a, b, PLATFORM, PLATFORM + 6.0)
    for x in (-2.2, 2.2):
        pillar(stone, x, a + 0.6, PLATFORM, 6.0, 0.7)
    roof(stone, -5.6, 5.6, a, b, PLATFORM + 6.0, 0.6, 0.6)

    # sanctum: thick walls with a door on the east, then the vimana above
    sw, (s0, s1) = SANCTUM_HALF_WIDTH, SANCTUM_Y
    t, H = 2.0, 7.5
    door = 1.3
    zb = PLATFORM
    stone.box(-sw, sw, s1 - t, s1, zb, zb + H)                         # west wall
    for sx in (-1, 1):
        stone.box(sx * sw - (t if sx > 0 else 0), sx * sw + (t if sx < 0 else 0),
                  s0, s1, zb, zb + H)                                  # north and south walls
        stone.box(sx * door if sx > 0 else -sw + t, sw - t if sx > 0 else -door,
                  s0, s0 + t, zb, zb + H)                              # east wall either side of door
    stone.box(-door, door, s0, s0 + t, zb + 4.6, zb + H)               # lintel
    for face_x in (-sw, sw):                                           # pilasters on side walls
        out = 0.25 if face_x > 0 else -0.25
        for k in range(5):
            y = s0 + 1 + (s1 - s0 - 2) * k / 4
            xa, xb = sorted((face_x, face_x + out))
            stone.box(xa, xb, y - 0.3, y + 0.3, zb, zb + H - 0.6)
    stone.box(-sw - 0.7, sw + 0.7, s0 - 0.7, s1 + 0.7, zb + H - 0.6, zb + H)   # cornice
    cy = (s0 + s1) / 2
    fr = Matrix.Translation((0, cy, 0))
    parapet(stone, 2 * sw, s1 - s0, zb + H, fr)

    z = zb + H
    for w, h in ((9.0, 2.4), (6.8, 2.2), (4.8, 2.0)):                 # vimana storeys
        stone.box(-w / 2, w / 2, cy - w / 2, cy + w / 2, z, z + h * 0.7)
        stone.box(-w / 2 - 0.5, w / 2 + 0.5, cy - w / 2 - 0.5, cy + w / 2 + 0.5,
                  z + h * 0.7, z + h * 0.85)
        parapet(stone, w, w, z + h * 0.85, fr)
        z += h
    stone.cone((0, cy, z + 0.6), 1.7, 1.7, 1.2, segs=16)               # neck
    stone.ellipsoid((0, cy, z + 2.4), (2.6, 2.6, 2.1))                 # dome (stupi)
    gold.cone((0, cy, z + 4.7), 0.45, 0.45, 0.6)
    gold.sphere((0, cy, z + 5.4), 0.7)
    gold.cone((0, cy, z + 6.5), 0.45, 0.03, 1.2)

    # lamps beside the Lingam: brass stands with flames and warm light
    lingam_y = (s0 + t + s1 - t) / 2
    for sx in (-1, 1):
        x = sx * 1.6
        gold.cone((x, lingam_y - 1.0, zb + 0.6), 0.05, 0.05, 1.2)
        gold.cone((x, lingam_y - 1.0, zb + 1.22), 0.18, 0.12, 0.08)
        f = Builder(f"Flame {sx}", lamp_mat)
        f.ellipsoid((x, lingam_y - 1.0, zb + 1.36), (0.04, 0.04, 0.09))
        f.finish(smooth=True)
        light = bpy.data.objects.new(f"Lamp {sx}", bpy.data.lights.new(f"Lamp {sx}", "POINT"))
        bpy.context.scene.collection.objects.link(light)
        light.location = (x, lingam_y - 1.0, zb + 1.45)
        light.data.energy = 110
        light.data.color = LAMP_COLOUR
        light.data.shadow_soft_size = 0.05
    point_light("Arati", (0, lingam_y - 3.0, zb + 2.6), 45, 0.4)   # soft light from the doorway
    return lingam_y


def place_lingam(y):
    """Bring in the Shodasa Lingam from the site's own 3D file."""
    if not os.path.exists(LINGAM_GLB):
        print("Lingam file not found:", LINGAM_GLB)
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=LINGAM_GLB)
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.scale = o.scale * LINGAM_SCALE
            o.location = o.location * LINGAM_SCALE + Vector((0, y, PLATFORM))


def small_shrine(stone, gold, spec):
    """A shrine facing east: walls with a door, a four-pillared porch,
    a small vimana with a dome and one kalasam. Returns the floor point."""
    cx, cy, h, T = spec["x"], spec["y"], spec["half"], spec["tiers"]
    t, H, door, zb = h * 0.3, h * 1.25, h * 0.24, 0.8
    stone.box(cx - h - 0.6, cx + h + 0.6, cy - h - 4.8, cy + h + 0.6, 0, zb)
    stone.box(cx - h, cx + h, cy + h - t, cy + h, zb, zb + H)
    stone.box(cx - h, cx - h + t, cy - h, cy + h, zb, zb + H)
    stone.box(cx + h - t, cx + h, cy - h, cy + h, zb, zb + H)
    stone.box(cx - h + t, cx - door, cy - h, cy - h + t, zb, zb + H)
    stone.box(cx + door, cx + h - t, cy - h, cy - h + t, zb, zb + H)
    stone.box(cx - door, cx + door, cy - h, cy - h + t, zb + H * 0.62, zb + H)
    stone.box(cx - h - 0.5, cx + h + 0.5, cy - h - 0.5, cy + h + 0.5, zb + H - 0.4, zb + H)
    fr = Matrix.Translation((cx, cy, 0))
    parapet(stone, 2 * h, 2 * h, zb + H, fr)
    for px in (-h * 0.75, h * 0.75):                         # porch
        for py in (-h - 4.0, -h - 1.2):
            pillar(stone, cx + px, cy + py, zb, H * 0.75, 0.5)
    roof(stone, cx - h * 0.85, cx + h * 0.85, cy - h - 4.4, cy - h, zb + H * 0.75, 0.4, 0.4)
    z, w = zb + H, 2 * h * 0.85
    for k in range(T):
        stone.box(cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2, z, z + 1.4)
        stone.box(cx - w / 2 - 0.35, cx + w / 2 + 0.35, cy - w / 2 - 0.35, cy + w / 2 + 0.35,
                  z + 1.4, z + 1.7)
        parapet(stone, w, w, z + 1.7, fr)
        z += 1.9
        w *= 0.75
    stone.cone((cx, cy, z + 0.4), w * 0.3, w * 0.3, 0.8, segs=16)
    stone.ellipsoid((cx, cy, z + 1.5), (w * 0.45, w * 0.45, w * 0.38))
    gold.cone((cx, cy, z + 1.5 + w * 0.38 + 0.2), 0.3, 0.3, 0.4)
    gold.sphere((cx, cy, z + 1.5 + w * 0.38 + 0.75), 0.45)
    gold.cone((cx, cy, z + 1.5 + w * 0.38 + 1.5), 0.3, 0.02, 0.8)
    return Vector((cx, cy + t * 0.5, zb))


def shrine_lamp(at, energy=25):
    light = bpy.data.objects.new("Shrine lamp", bpy.data.lights.new("Shrine lamp", "POINT"))
    bpy.context.scene.collection.objects.link(light)
    light.location = at
    light.data.energy = energy
    light.data.color = LAMP_COLOUR
    light.data.shadow_soft_size = 0.1


def small_lamp(stone, gold, flame, x, y, z=0.0, h=0.9):
    stone.box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, z, z + 0.15)
    stone.cone((x, y, z + 0.15 + h / 2), 0.07, 0.06, h, segs=8)
    gold.cone((x, y, z + 0.15 + h + 0.04), 0.13, 0.08, 0.08, segs=10)
    flame.ellipsoid((x, y, z + 0.15 + h + 0.15), (0.03, 0.03, 0.07))


def nayanmars(stone, gold, flame):
    """63 empty niches along the south wall under a pillared colonnade, each with a lamp.
    No figures: the Nayanmars are named in the walk."""
    x_wall = -INNER_X + WALL_THICKNESS / 2
    y0, y1 = NAYANMAR_ROW_Y
    stone.box(x_wall, x_wall + 6.0, y0 - 1, y1 + 1, 0, 0.6)          # platform
    for i in range(NAYANMARS):
        y = y0 + (y1 - y0) * i / (NAYANMARS - 1)
        stone.box(x_wall, x_wall + 0.5, y - 0.6, y + 0.6, 0.6, 3.0)   # niche back
        stone.box(x_wall, x_wall + 0.9, y - 0.65, y - 0.5, 0.6, 3.0)  # niche sides
        stone.box(x_wall, x_wall + 0.9, y + 0.5, y + 0.65, 0.6, 3.0)
        stone.box(x_wall, x_wall + 0.95, y - 0.7, y + 0.7, 3.0, 3.3)
        small_lamp(stone, gold, flame, x_wall + 1.6, y, 0.6, 0.55)
    for k in range(int((y1 - y0) / 6) + 1):                           # colonnade
        pillar(stone, x_wall + 5.3, y0 + k * 6.0 + 0.5, 0.6, 4.2, 0.55)
    roof(stone, x_wall, x_wall + 5.6, y0 - 1, y1 + 1, 4.8, 0.4, 0.5)


def lamp_ring(stone, gold, flame):
    """112 lamps around the sanctum, evenly along three sides and the open east ends."""
    hw, ye, yw = LAMP_RING
    gap = HALL_HALF_WIDTH + 1.5
    segs = [((-hw, ye), (-gap, ye)), ((-hw, ye), (-hw, yw)), ((-hw, yw), (hw, yw)),
            ((hw, yw), (hw, ye)), ((hw, ye), (gap, ye))]
    lengths = [math.dist(a, b) for a, b in segs]
    total = sum(lengths)
    for i in range(LAMPS):
        d = total * (i + 0.5) / LAMPS
        for (a, b), L in zip(segs, lengths):
            if d <= L:
                x = a[0] + (b[0] - a[0]) * d / L
                y = a[1] + (b[1] - a[1]) * d / L
                small_lamp(stone, gold, flame, x, y)
                break
            d -= L


def build():
    stone_mat = material("Granite", STONE_COLOUR)
    gold_mat = material("Kalasam gold", GOLD_COLOUR, rough=0.3, metal=1.0)
    ground(material("Paving", PAVING_COLOUR, rough=0.9),
           material("Earth", GROUND_COLOUR, rough=1.0))

    stone, gold = Builder("Walls and gopurams", stone_mat), Builder("Kalasams", gold_mat)
    dark = Builder("Openings", material("Shadow", (0.02, 0.018, 0.015), rough=1.0))
    wall_ring(stone, OUTER_X, OUTER_Y0, OUTER_Y1, OUTER_WALL_HEIGHT,
              {"east": RAJAGOPURAM["width"], "west": GOPURAM["width"],
               "north": GOPURAM["width"], "south": GOPURAM["width"]})
    wall_ring(stone, INNER_X, INNER_Y0, INNER_Y1, INNER_WALL_HEIGHT,
              {"east": INNER_GATE["width"]})

    mid_y = (OUTER_Y0 + OUTER_Y1) / 2
    heights = {
        "East Rajagopuram": gopuram(stone, gold, dark, RAJAGOPURAM, frame_at(0, OUTER_Y0, 0)),
        "West gopuram": gopuram(stone, gold, dark, GOPURAM, frame_at(0, OUTER_Y1, math.pi)),
        "North gopuram": gopuram(stone, gold, dark, GOPURAM, frame_at(OUTER_X, mid_y, math.pi / 2)),
        "South gopuram": gopuram(stone, gold, dark, GOPURAM, frame_at(-OUTER_X, mid_y, -math.pi / 2)),
        "Inner east gate": gopuram(stone, gold, dark, INNER_GATE, frame_at(0, INNER_Y0, 0)),
    }
    flagstaff(stone, gold)
    balipeetam(stone)
    nandi(stone)
    flame = bpy.data.materials.new("Lamp flame")
    flame.use_nodes = True
    nodes = flame.node_tree.nodes
    nodes.remove(nodes.get("Principled BSDF"))
    em = nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*LAMP_COLOUR, 1)
    em.inputs[1].default_value = 25.0
    flame.node_tree.links.new(em.outputs[0], nodes.get("Material Output").inputs[0])
    lingam_y = axis_halls(stone, gold, dark, flame)

    flames = Builder("Lamp flames", flame)
    # Only the Lingam is shown as an image. Every other shrine holds a lit lamp
    # and is named in the walk; no figure or symbol is made for it.
    for spec in (AMBAL, VINAYAGAR, MURUGAN):
        p = small_shrine(stone, gold, spec)
        small_lamp(stone, gold, flames, p.x, p.y, p.z, 0.9)
        shrine_lamp((p.x + 0.8, p.y - 0.8, p.z + 1.2), 12)
    nayanmars(stone, gold, flames)
    lamp_ring(stone, gold, flames)
    flames.finish(smooth=True)
    stone.finish()
    gold.finish(smooth=True)
    dark.finish()
    place_lingam(lingam_y)
    return heights


def camera(name, loc, target, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 2000
    return cam


def point_light(name, loc, energy, size=0.2):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT"))
    bpy.context.scene.collection.objects.link(light)
    light.location = loc
    light.data.energy = energy
    light.data.color = LAMP_COLOUR
    light.data.shadow_soft_size = size


def light_and_world():
    """Evening: a deep dusk sky, the last low sun from the west, and lamplight."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Dusk")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.26, 0.29, 0.45, 1)
    bg.inputs[1].default_value = 0.55
    scene.world = world
    sun = bpy.data.objects.new("Evening sun", bpy.data.lights.new("Evening sun", "SUN"))
    scene.collection.objects.link(sun)
    sun.data.energy = 2.2
    sun.data.color = (1.0, 0.58, 0.32)
    sun.data.angle = math.radians(2.0)
    sun.rotation_euler = (math.radians(80), 0, math.radians(155))   # low, from the west
    # lamplight in the halls and along the walk
    for y in (-22.0, -15.0, -8.0):
        point_light("Hall lamp", (0, y, PLATFORM + 4.0), 120, 0.3)
    x_col = -INNER_X + WALL_THICKNESS / 2 + 2.5
    for y in range(int(NAYANMAR_ROW_Y[0]), int(NAYANMAR_ROW_Y[1]) + 1, 12):
        point_light("Colonnade lamp", (x_col, y, 3.0), 80, 0.3)
    hw, ye, yw = LAMP_RING
    for x in (-hw, hw):
        for y in (ye, (ye + yw) / 2, yw):
            point_light("Ring lamp", (x, y, 1.6), 40, 0.2)
    for spec in (AMBAL, VINAYAGAR, MURUGAN):
        point_light("Porch lamp", (spec["x"], spec["y"] - spec["half"] - 2.5, 3.0), 60, 0.2)
    point_light("Nandi lamp", (0, NANDI_Y, 3.6), 60, 0.2)
    point_light("Gate lamp", (0, OUTER_Y0 + 2, 5.0), 150, 0.3)


def render_settings():
    scene = bpy.context.scene
    scene.render.engine = RENDER_ENGINE
    scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    if RENDER_ENGINE == "CYCLES":
        scene.cycles.samples = SAMPLES
        scene.cycles.use_denoising = True


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    clear_scene()
    heights = build()
    light_and_world()
    render_settings()
    scene = bpy.context.scene
    walk = [   # overview, then the guided walk and pradakshinam (clockwise)
        ("Overview", (190, -230, 150), (0, -5, 5), 35),
        ("East gopuram", (9, OUTER_Y0 - 55, 1.7), (0, OUTER_Y0, 20), 22),
        ("Gateway", (0, OUTER_Y0 - 6, 1.7), (0, INNER_Y0, 4), 28),
        ("Flagstaff and Nandi", (5, OUTER_Y0 + 14, 1.7), (0, INNER_Y0, 7), 24),
        ("Sixteen-pillar hall", (2, INNER_Y0 + 8, 1.7), (0, -15, 3), 24),
        ("Darshan", (0.0, INNER_HALL_Y[0] + 3.0, PLATFORM + 1.65),
         (0, SANCTUM_Y[0] + 6.0, PLATFORM + 1.3), 70),
        ("Nayanmars", (-30, -30, 1.7), (-52, 5, 3), 24),
        ("South gopuram", (-30, 10, 1.7), (-OUTER_X, 0, 18), 28),
        ("Vinayagar", (VINAYAGAR["x"], VINAYAGAR["y"] - 14, 1.7), (VINAYAGAR["x"], VINAYAGAR["y"], 2.5), 28),
        ("West gopuram", (0, 40, 1.7), (0, OUTER_Y1, 16), 26),
        ("Murugan", (MURUGAN["x"], MURUGAN["y"] - 14, 1.7), (MURUGAN["x"], MURUGAN["y"], 2.5), 28),
        ("North gopuram", (30, 30, 1.7), (OUTER_X, 0, 16), 26),
        ("Analyticeeswari", (AMBAL["x"] + 0.3, AMBAL["y"] - AMBAL["half"] - 9, 1.7),
         (AMBAL["x"], AMBAL["y"], 2.5), 35),
        ("Back to the east", (18, OUTER_Y0 + 32, 1.7), (0, OUTER_Y0, 22), 22),
    ]
    views = {f"walk-{i:02d}.png": camera(name, loc, target, lens)
             for i, (name, loc, target, lens) in enumerate(walk)}
    wanted = os.environ.get("AE_VIEWS")
    if wanted:
        views = {k: v for k, v in views.items() if k in wanted.split(",")}
    outputs = []
    for fname, cam in views.items():
        scene.camera = cam
        scene.render.filepath = os.path.join(OUTPUT_DIR, fname)
        bpy.ops.render.render(write_still=True)
        outputs.append(scene.render.filepath)
    blend = os.path.join(OUTPUT_DIR, "temple.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    outputs.append(blend)

    lines = ["Analyticeeswarar - temple v0.3 provenance (SHA-256)", ""]
    lines += [f"{sha256_file(p)}  {os.path.basename(p)}" for p in outputs]
    lines += ["", "Heights (m):"] + [f"  {k}: {v:.1f}" for k, v in heights.items()]
    lines += [f"Blender {bpy.app.version_string}", ""]
    with open(os.path.join(OUTPUT_DIR, "provenance.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
