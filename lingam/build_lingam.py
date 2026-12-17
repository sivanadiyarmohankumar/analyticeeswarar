"""Analyticeeswarar - Shodasa (16-faced) Lingam, built from code.

Inspired by the Shodasa Lingam form; not a replica of any consecrated murti.

HOW TO RUN
  In Blender: open the Scripting tab, open this file, press Run Script (Alt+P).
  Or from a terminal:  blender -b -P build_lingam.py

WHAT IT MAKES (in OUTPUT_DIR)
  lingam.png         still render of the bare stone Lingam
  lingam.glb         3D file for the website
  lingam.blend       Blender file
  provenance.txt     SHA-256 of this script and every output

All shapes and colours come from the settings below. Change a number, run again.
This script makes the stone only. Decoration (alankaram) is a separate layer:
see decorate_lingam.py.
"""

import hashlib
import math
import os

import bpy
import bmesh  # after bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- settings
OUTPUT_DIR = os.environ.get("AE_OUTPUT") or os.path.join(os.path.expanduser("~"), "Documents", "analyticeeswarar", "lingam", "output")

FACES = 16                 # Shodasa: sixteen faces
LINGAM_RADIUS = 0.30       # metres, centre to a corner
LINGAM_HEIGHT = 0.60       # visible body above the peetam, below the dome
DOME_HEIGHT = 0.28         # height of the rounded top
DOME_RINGS = 12            # smoothness of the dome (facets stay)

PEETAM_RADIUS = 0.80       # round peetam (avudaiyar)
PEETAM_HEIGHT = 0.55
SPOUT_SIDE = 1             # 1 = spout to the viewer's right, -1 = left
SPOUT_LENGTH = 0.30

SPIRAL_MARKS = 0           # gold marks on the dome in a golden-angle spiral (0 = none)
# Two versions of the same stone are rendered: without alankaram (lingam.png, the bare
# stone) and with alankaram (lingam-alankaram.png: vibhuti, sandal and kumkum by hand).
ALANKARAM = True
SANDAL_MARK = os.environ.get("AE_SANDAL", "1") != "0"   # AE_SANDAL=0 renders the vibhuti alone (a pooja step)
VIBHUTI_COLOUR = (0.86, 0.85, 0.82)
SANDAL_COLOUR = (0.78, 0.55, 0.22)     # sandal paste
KUMKUM_COLOUR = (0.55, 0.015, 0.02)

GOLDEN_RATIO = True        # derive the proportions below from phi (an analytic choice)

# The stone is always bare. Daily decoration (alankaram) is added by decorate_lingam.py.
ENGRAVE_IDENTITY = True    # founding identity, 4 characters per face
FOUNDING_IDENTITY = "4b0257e0181fb8fdfb8a8b210f8325f8d6f92993cb6943ee2c2bb927014f8eba"

STONE_COLOUR = (0.012, 0.012, 0.014)   # polished black stone
STONE_ROUGHNESS = 0.10
PEETAM_ROUGHNESS = 0.30
ENGRAVING_COLOUR = (0.83, 0.60, 0.22)  # gold leaf
LAMP_COLOUR = (1.0, 0.55, 0.25)        # oil lamp

SANCTUM = True             # stone floor, dark wall with a lamp above, brass lamp in front
SURFACE_DETAIL = True      # fine grain in the stone (render only; the .glb stays plain)

# Lighting: "lamp" = lit only by the oil lamps, in a dark sanctum (from December 2026);
#           "studio" = the original soft studio lights (November 2026).
LIGHTING = os.environ.get("AE_LIGHTING", "lamp")

RENDER_ENGINE = "CYCLES"   # "CYCLES" (best) or "BLENDER_EEVEE_NEXT"/"BLENDER_EEVEE" (fast)
SAMPLES = int(os.environ.get("AE_SAMPLES", 128))
RESOLUTION = (int(os.environ.get("AE_RES", 1600)),) * 2
# -------------------------------------------------------------------------

PHI = (1 + 5 ** 0.5) / 2
if GOLDEN_RATIO:
    _D = 2 * LINGAM_RADIUS                      # width of the Lingam
    _VISIBLE = PHI * _D                         # body + dome = phi x width
    LINGAM_HEIGHT = _VISIBLE / PHI              # body (equals the width)
    DOME_HEIGHT = _VISIBLE / PHI ** 2           # dome; body + dome = visible height
    PEETAM_RADIUS = PHI ** 2 * _D / 2           # peetam width = phi^2 x width
    PEETAM_HEIGHT = LINGAM_HEIGHT               # peetam as tall as the body
    SPOUT_LENGTH = PEETAM_RADIUS / PHI ** 2


def clear_scene():
    """Remove everything from the scene, keeping this script open in Blender."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                  bpy.data.cameras, bpy.data.curves, bpy.data.worlds):
        for item in list(block):
            block.remove(item)


def set_input(node, names, value):
    """Set the first matching socket; names differ between Blender versions."""
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def material(name, colour, roughness, metallic=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    set_input(p, ["Base Color"], (*colour, 1.0))
    set_input(p, ["Roughness"], roughness)
    set_input(p, ["Metallic"], metallic)
    set_input(p, ["Coat Weight", "Clearcoat"], coat)
    set_input(p, ["Coat Roughness", "Clearcoat Roughness"], 0.05)
    return m


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_object(name, bm, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = smooth
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def prism(name, sides, radius, z0, z1, mat, rotate=0.0):
    """A regular prism. Used for the hidden Brahma (4) and Vishnu (8) parts."""
    bm = bmesh.new()
    ring0, ring1 = [], []
    for i in range(sides):
        a = rotate + 2 * math.pi * i / sides
        ring0.append(bm.verts.new((radius * math.cos(a), radius * math.sin(a), z0)))
        ring1.append(bm.verts.new((radius * math.cos(a), radius * math.sin(a), z1)))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    return mesh_object(name, bm, mat)


def rudra_part(z0, mat):
    """The visible Lingam: a 16-sided body with a 16-faceted dome."""
    bm = bmesh.new()
    rot = math.pi / FACES          # put a flat face, not a corner, towards the viewer
    rings = []

    def ring(radius, z):
        return [bm.verts.new((radius * math.cos(rot + 2 * math.pi * i / FACES - math.pi / 2),
                              radius * math.sin(rot + 2 * math.pi * i / FACES - math.pi / 2), z))
                for i in range(FACES)]

    rings.append(ring(LINGAM_RADIUS, z0))
    top = z0 + LINGAM_HEIGHT
    rings.append(ring(LINGAM_RADIUS, top))
    for k in range(1, DOME_RINGS):
        phi = (math.pi / 2) * k / DOME_RINGS
        rings.append(ring(LINGAM_RADIUS * math.cos(phi), top + DOME_HEIGHT * math.sin(phi)))
    apex = bm.verts.new((0, 0, top + DOME_HEIGHT))

    for r0, r1 in zip(rings, rings[1:]):
        for i in range(FACES):
            j = (i + 1) % FACES
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    last = rings[-1]
    for i in range(FACES):
        bm.faces.new((last[i], last[(i + 1) % FACES], apex))
    bm.faces.new(list(reversed(rings[0])))
    obj = mesh_object("Rudra part (16 faces)", bm, mat)
    bev = obj.modifiers.new("soft edges", "BEVEL")
    bev.width = 0.011
    bev.segments = 4
    bev.limit_method = "ANGLE"
    return obj, top


def spiral_marks(body_top):
    """SPIRAL_MARKS small gold marks on the dome, placed by the golden angle (about 137.5 degrees),
    the spiral of seeds in a sunflower head. Each mark covers an equal share of the dome's area.
    112: the meditations of Shiva. 112 = 16 faces x 7."""
    if not SPIRAL_MARKS:
        return None
    gold = material("Spiral marks", ENGRAVING_COLOUR, 0.28, metallic=1.0)
    golden_angle = math.pi * (3 - math.sqrt(5))          # 137.507... degrees
    lowest = math.radians(12)                            # stop just above where the dome meets the body
    rot = math.pi / FACES
    bm = bmesh.new()
    for k in range(SPIRAL_MARKS):
        t = (k + 0.5) / SPIRAL_MARKS
        elev = math.asin(1 - t * (1 - math.sin(lowest)))  # equal-area steps from the top down
        theta = k * golden_angle
        # distance from the axis to the faceted dome at this angle
        step = 2 * math.pi / FACES
        local = (theta - (rot - math.pi / 2) - step / 2) % step - step / 2
        ring = LINGAM_RADIUS * math.cos(elev)
        r_face = ring * math.cos(math.pi / FACES) / math.cos(local)
        z = body_top + DOME_HEIGHT * math.sin(elev)
        normal = Vector((math.cos(theta) * math.sin(math.pi / 2 - elev) / max(LINGAM_RADIUS, 1e-6),
                         math.sin(theta) * math.sin(math.pi / 2 - elev) / max(LINGAM_RADIUS, 1e-6),
                         math.sin(elev) / DOME_HEIGHT)).normalized()
        centre = Vector((r_face * math.cos(theta), r_face * math.sin(theta), z)) + normal * 0.0003
        m = Matrix.Translation(centre) @ normal.to_track_quat("Z", "Y").to_matrix().to_4x4() \
            @ Matrix.Diagonal((1, 1, 0.12, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0074, matrix=m)
    obj = mesh_object(f"Spiral of {SPIRAL_MARKS} marks", bm, gold, smooth=True)
    return obj


def lathe(name, profile, segments, mat, rotate=0.0, smooth=True):
    """Revolve a (radius, z) profile around the vertical axis.
    With few segments (4, 8, 16) and smooth=False it makes a faceted, many-sided form."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(rotate + 2 * math.pi * i / segments),
                                    r * math.sin(rotate + 2 * math.pi * i / segments), z))
                      for i in range(segments)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return mesh_object(name, bm, mat, smooth=smooth)


def peetam(mat):
    """The peetam in three visible tiers: square (4), octagon (8), sixteen faces (16),
    doubling each time. (Texts allow square and many-sided pithas. In tradition the
    Brahma (square) and Vishnu (octagonal) parts belong to the Lingam's shaft and stay hidden;
    they are built hidden below, so these visible tiers are not labelled with their names.)
    Each tier turns a flat face to the viewer,
    lined up with the faces of the Lingam above. Raised rim and shallow basin on top,
    and a spout (gomukhi) for the abhishekam water."""
    R, H = PEETAM_RADIUS, PEETAM_HEIGHT
    rim = 0.028

    def circum(apothem, n):            # corner radius of an n-sided form with this apothem
        return apothem / math.cos(math.pi / n)

    def front_flat(n):                 # rotation that turns a flat face towards the viewer
        return -math.pi / 2 + math.pi / n

    z1, z2 = H * 0.26, H * 0.56        # tier boundaries
    a16 = R * math.cos(math.pi / 16)   # apothem of the sixteen-sided top
    a8, a4 = a16 * 1.07, a16 * 1.15    # each lower tier steps out

    def torus_band(za, zb, k_in, k_out, n=9):       # a rounded band (kumudam)
        return [(za + (zb - za) * i / (n - 1), k_in + (k_out - k_in) * math.sin(math.pi * i / (n - 1)))
                for i in range(n)]

    def flare(za, zb, k_a, k_b, n=7):               # a lotus curve opening upward (padmam)
        return [(za + (zb - za) * i / (n - 1), k_a + (k_b - k_a) * (1 - math.cos(math.pi * i / (n - 1))) / 2)
                for i in range(n)]

    tiers = [
        ("Peetam tier 1: square", 4, a4,
         [(0.0, 1.00), (z1 * 0.30, 1.00), (z1 * 0.36, 0.975), (z1 - 0.035, 0.975), (z1, 0.94)]),
        ("Peetam tier 2: octagon", 8, a8,
         [(z1, 0.95), (z1 + 0.012, 0.975)] + torus_band(z1 + 0.012, z2 - 0.03, 0.975, 1.015)
         + [(z2 - 0.018, 0.955), (z2, 0.955)]),
        ("Peetam tier 3: sixteen faces", 16, a16,
         [(z2, 0.90), (z2 + 0.045, 0.90)] + flare(z2 + 0.045, H * 0.90, 0.90, 1.035)
         + [(H * 0.905, 1.045), (H, 1.045)]),
    ]
    obj = None
    for name, n, ap, steps in tiers:
        prof = [(circum(ap * k, n), z) for z, k in steps]
        if n == 16:   # raised rim and basin on the top tier
            prof += [(circum(ap * 1.02, n), H + rim), (circum(ap * 0.93, n), H + rim),
                     (circum(ap * 0.90, n), H), (LINGAM_RADIUS * 0.95, H)]
        else:
            prof += [(circum(ap * 0.5, n), steps[-1][0])]
        o = lathe(name, prof, n, mat, rotate=front_flat(n), smooth=False)
        bev = o.modifiers.new("soft edges", "BEVEL")
        bev.width = 0.006
        bev.segments = 3
        bev.limit_method = "ANGLE"
        obj = obj or o

    # Spout: lofted cross-sections from the peetam outward, tapering and dipping slightly.
    bm = bmesh.new()
    sections = []
    steps = 12
    x_start, x_end = R * 0.86, R + SPOUT_LENGTH
    for k in range(steps + 1):
        t = k / steps
        x = x_start + (x_end - x_start) * t
        half = 0.20 * (1 - t) + 0.085 * t           # half width
        top = H + rim * (1 - t) - 0.05 * t * t      # gentle downward curve
        depth = 0.16 * (1 - t) + 0.07 * t           # thickness
        groove = half * 0.45
        gdepth = 0.035 * (1 - 0.4 * t)
        pts = [(-half, top - depth), (half, top - depth), (half, top), (groove, top),
               (groove * 0.7, top - gdepth), (-groove * 0.7, top - gdepth), (-groove, top), (-half, top)]
        sections.append([bm.verts.new((SPOUT_SIDE * x, y, z)) for y, z in pts])
    n = len(sections[0])
    for a, b in zip(sections, sections[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(sections[0])))
    bm.faces.new(sections[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    spout = mesh_object("Spout (gomukhi)", bm, mat, smooth=True)
    bev = spout.modifiers.new("soft edges", "BEVEL")
    bev.width = 0.006
    bev.segments = 3
    bev.limit_method = "ANGLE"
    return obj, H


def engrave(z_base):
    """Founding identity: 64 hex characters, 4 on each of the 16 faces."""
    gold = material("Engraving", ENGRAVING_COLOUR, 0.35, metallic=1.0)
    apothem = LINGAM_RADIUS * math.cos(math.pi / FACES)
    z = z_base + 0.06
    for i in range(FACES):
        chars = FOUNDING_IDENTITY[4 * i: 4 * i + 4]
        # face 0 at the front; the identity reads left to right around the Lingam
        theta = -math.pi / 2 + 2 * math.pi * i / FACES
        curve = bpy.data.curves.new(f"id-{i:02d}", type="FONT")
        curve.body = chars
        curve.size = 0.045
        curve.extrude = 0.0008
        curve.align_x = "CENTER"
        obj = link(bpy.data.objects.new(f"Identity face {i + 1:02d} ({chars})", curve))
        obj.location = ((apothem + 0.0012) * math.cos(theta), (apothem + 0.0012) * math.sin(theta), z)
        obj.rotation_euler = (math.pi / 2, 0, theta + math.pi / 2)
        obj.data.materials.append(gold)
    # convert text to meshes so they export to .glb
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type == "FONT":
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")


def granite(mat, polish=0.10, oil=0.6, dust=0.30):
    """Black granite as it looks in a sanctum: fine pale flecks, soft mottling,
    an oiled polish with smears, tiny pits, and pale dust settled in the corners.
    Render only."""
    nt = mat.node_tree
    N, L = nt.nodes.new, nt.links.new
    p = nt.nodes.get("Principled BSDF")
    coord = N("ShaderNodeTexCoord")

    def noise(scale, detail=6.0, stretch=None):
        n = N("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        set_input(n, ["Detail"], detail)
        if stretch:
            m = N("ShaderNodeMapping")
            m.inputs["Scale"].default_value = stretch
            L(coord.outputs["Object"], m.inputs["Vector"])
            L(m.outputs["Vector"], n.inputs["Vector"])
        else:
            L(coord.outputs["Object"], n.inputs["Vector"])
        return n

    def ramp(src, p0, p1, c0, c1):
        r = N("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = p0, (*c0, 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = p1, (*c1, 1)
        L(src, r.inputs["Fac"])
        return r

    def mix(fac, a, b):
        m = N("ShaderNodeMix")
        m.data_type = "RGBA"
        for sock, val in (("Factor", fac), ("A", a), ("B", b)):
            target = [i for i in m.inputs if i.name == sock and i.type in ("VALUE", "RGBA")]
            target = target[0] if sock == "Factor" else [i for i in m.inputs if i.name == sock and i.type == "RGBA"][0]
            if hasattr(val, "links") or hasattr(val, "is_linked"):
                L(val, target)
            else:
                target.default_value = val
        return [o for o in m.outputs if o.type == "RGBA"][0]

    mottle = ramp(noise(7.0, 5.0).outputs["Fac"], 0.30, 0.75, (0.006, 0.006, 0.007), (0.024, 0.023, 0.024))
    flecks = ramp(noise(650.0, 2.0).outputs["Fac"], 0.60, 0.68, (0, 0, 0), (1, 1, 1))
    colour = mix(flecks.outputs["Color"], mottle.outputs["Color"], (0.11, 0.11, 0.115, 1))

    ao = N("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.06
    ao.samples = 8
    crevice = ramp(ao.outputs["AO"], 0.55, 0.95, (dust, dust, dust), (0, 0, 0))
    colour = mix(crevice.outputs["Color"], colour, (0.16, 0.145, 0.125, 1))
    L(colour, p.inputs["Base Color"])

    smear = noise(18.0, 3.0, stretch=(1.0, 1.0, 0.12))          # oil and water run downward
    rough = N("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = polish * 0.5
    rough.inputs["To Max"].default_value = polish * 2.4
    L(smear.outputs["Fac"], rough.inputs["Value"])
    add = N("ShaderNodeMath")
    add.operation = "ADD"
    add.use_clamp = True
    L(rough.outputs["Result"], add.inputs[0])
    L(crevice.outputs["Color"], add.inputs[1])
    L(add.outputs["Value"], p.inputs["Roughness"])
    set_input(p, ["Coat Weight", "Clearcoat"], oil)
    set_input(p, ["Coat Roughness", "Clearcoat Roughness"], 0.08)

    pits = ramp(noise(260.0, 1.0).outputs["Fac"], 0.28, 0.36, (0, 0, 0), (1, 1, 1))
    b1 = N("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.05
    b1.inputs["Distance"].default_value = 0.002
    L(pits.outputs["Color"], b1.inputs["Height"])
    b2 = N("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.03
    b2.inputs["Distance"].default_value = 0.004
    L(noise(55.0, 4.0).outputs["Fac"], b2.inputs["Height"])
    L(b1.outputs["Normal"], b2.inputs["Normal"])
    L(b2.outputs["Normal"], p.inputs["Normal"])


def vibhuti(mat, body_bottom, body_top):
    """Three broad bands of vibhuti across the front of the Lingam, as applied by hand:
    slightly uneven, streaked by the fingers, thinner at the ends. Render only."""
    nt = mat.node_tree
    N, L = nt.nodes.new, nt.links.new
    p = nt.nodes.get("Principled BSDF")
    coord = N("ShaderNodeTexCoord")
    xyz = N("ShaderNodeSeparateXYZ")
    L(coord.outputs["Object"], xyz.inputs[0])

    def math_(op, a, b=None, clamp=False):
        m = N("ShaderNodeMath")
        m.operation = op
        m.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                L(v, m.inputs[i])
        return m.outputs[0]

    def smooth(value, lo, hi, out_lo, out_hi):
        r = N("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        for name, v in (("From Min", lo), ("From Max", hi), ("To Min", out_lo), ("To Max", out_hi)):
            r.inputs[name].default_value = v
        L(value, r.inputs["Value"])
        return r.outputs["Result"]

    def noise(scale, stretch, detail=3.0):
        m = N("ShaderNodeMapping")
        m.inputs["Scale"].default_value = stretch
        L(coord.outputs["Object"], m.inputs["Vector"])
        n = N("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        set_input(n, ["Detail"], detail)
        L(m.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Fac"]

    height = body_top - body_bottom
    wobble = math_("MULTIPLY", math_("SUBTRACT", noise(5.0, (1, 1, 1)), 0.5), 0.016)
    z = math_("ADD", xyz.outputs["Z"], wobble)
    bands = None
    for k, centre in enumerate((0.705, 0.795, 0.885)):               # as fractions of the body height
        d = math_("ABSOLUTE", math_("SUBTRACT", z, body_bottom + height * centre))
        band = smooth(d, height * 0.020, height * 0.034, 1.0, 0.0)
        bands = band if bands is None else math_("MAXIMUM", bands, band)
    ragged = math_("MULTIPLY", math_("SUBTRACT", noise(9.0, (0.2, 0.2, 6.0)), 0.5), 0.06)
    across = math_("ADD", math_("ABSOLUTE", xyz.outputs["X"]), ragged)
    ends = smooth(across, LINGAM_RADIUS * 0.40, LINGAM_RADIUS * 0.54, 1.0, 0.0)
    front = math_("LESS_THAN", xyz.outputs["Y"], 0.0)
    streaks = smooth(noise(4.0, (1.0, 1.0, 60.0), 4.0), 0.30, 0.62, 0.35, 1.0)   # finger strokes
    grain = smooth(noise(300.0, (1, 1, 1), 1.0), 0.30, 0.55, 0.75, 1.0)
    mask = math_("MULTIPLY", math_("MULTIPLY", math_("MULTIPLY", bands, ends), front),
                 math_("MULTIPLY", streaks, grain), clamp=True)

    def blend(mask, socket, value, colour=False):
        m = N("ShaderNodeMix")
        m.data_type = "RGBA" if colour else "FLOAT"
        a, b, out = (6, 7, 2) if colour else (2, 3, 0)
        L(mask, m.inputs[0])
        if socket.links:
            L(socket.links[0].from_socket, m.inputs[a])
        else:
            m.inputs[a].default_value = socket.default_value
        m.inputs[b].default_value = value
        L(m.outputs[out], socket)

    # one mark of sandal paste with kumkum at its centre, in the middle of the vibhuti
    dz = math_("SUBTRACT", xyz.outputs["Z"], body_bottom + height * 0.795)
    dist = math_("SQRT", math_("ADD", math_("MULTIPLY", xyz.outputs["X"], xyz.outputs["X"]),
                               math_("MULTIPLY", dz, dz)))
    dist = math_("ADD", dist, math_("MULTIPLY", math_("SUBTRACT", noise(40.0, (1, 1, 1)), 0.5), 0.006))
    sandal = math_("MULTIPLY", smooth(dist, 0.026, 0.031, 1.0, 0.0), front)
    kumkum = math_("MULTIPLY", smooth(dist, 0.011, 0.014, 1.0, 0.0), front)
    if not SANDAL_MARK:
        sandal = math_("MULTIPLY", sandal, 0.0)
        kumkum = math_("MULTIPLY", kumkum, 0.0)
    marks = math_("MAXIMUM", mask, sandal)

    coat = [i for i in p.inputs if i.name in ("Coat Weight", "Clearcoat")][0]
    blend(mask, p.inputs["Base Color"], (*VIBHUTI_COLOUR, 1), colour=True)
    blend(sandal, p.inputs["Base Color"], (*SANDAL_COLOUR, 1), colour=True)
    blend(kumkum, p.inputs["Base Color"], (*KUMKUM_COLOUR, 1), colour=True)
    blend(marks, p.inputs["Roughness"], 0.92)
    blend(marks, coat, 0.0)
    b = N("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.35
    b.inputs["Distance"].default_value = 0.0015
    L(math_("ADD", marks, sandal), b.inputs["Height"])
    if p.inputs["Normal"].links:
        L(p.inputs["Normal"].links[0].from_socket, b.inputs["Normal"])
    L(b.outputs["Normal"], p.inputs["Normal"])


def water(peetam_top):
    """A thin film of abhishekam water lying in the basin around the Lingam. Render only."""
    m = bpy.data.materials.new("Water")
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    set_input(p, ["Base Color"], (1, 1, 1, 1))
    set_input(p, ["Roughness"], 0.0)
    set_input(p, ["IOR"], 1.33)
    set_input(p, ["Transmission Weight", "Transmission"], 1.0)
    a16 = PEETAM_RADIUS * math.cos(math.pi / 16)
    r_out = a16 * 0.905 / math.cos(math.pi / 16)
    z = peetam_top + 0.010
    lathe("Water in the basin", [(LINGAM_RADIUS * 0.9, z - 0.004), (LINGAM_RADIUS * 0.9, z), (r_out, z),
                                 (r_out, z - 0.004)], 16, m, rotate=-math.pi / 2 + math.pi / 16, smooth=False)


def standing_lamp(x, y, brass):
    """A tall brass lamp (kuthuvilakku) with a lit wick."""
    prof = [(0.0, 0.0), (0.17, 0.0), (0.175, 0.02), (0.12, 0.04), (0.06, 0.07), (0.035, 0.12),
            (0.03, 0.26), (0.06, 0.29), (0.06, 0.31), (0.03, 0.34), (0.026, 0.52), (0.055, 0.55),
            (0.055, 0.57), (0.028, 0.60), (0.028, 0.70), (0.05, 0.72), (0.125, 0.745), (0.13, 0.775),
            (0.10, 0.775), (0.035, 0.76), (0.03, 0.80), (0.045, 0.84), (0.02, 0.89), (0.0, 0.93)]
    lamp = lathe("Standing lamp", prof, 48, brass)
    lamp.location = (x, y, 0)
    toward = -0.105 if x > 0 else 0.105                     # the wick on the side facing the Lingam
    flame("Standing lamp flame", (x + toward, y, 0.775 + 0.045), 0.075)


def add_grain(mat, base, scale=380.0, rough=(0.08, 0.20), bump=0.015):
    """Fine stone grain: varied colour, varied gloss, tiny bump. Render only."""
    nt = mat.node_tree
    p = nt.nodes.get("Principled BSDF")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    set_input(noise, ["Detail"], 8.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (base[0] * 0.6, base[1] * 0.6, base[2] * 0.6, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (base[0] * 2.6, base[1] * 2.5, base[2] * 2.4, 1)
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])

    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = scale / 12
    nt.links.new(coord.outputs["Object"], noise2.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough[0]
    mr.inputs["To Max"].default_value = rough[1]
    nt.links.new(noise2.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], p.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], p.inputs["Normal"])


def emission(name, colour, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    set_input(p, ["Base Color"], (*colour, 1))
    set_input(p, ["Emission Color", "Emission"], (*colour, 1))
    set_input(p, ["Emission Strength"], strength)
    return m


# In lamp lighting the flames are the light: the two standing lamps light the stone from
# both sides (raking across the sixteen faces); the small wall lamp lights the wall behind.
FLAME_ENERGY = {"Standing lamp flame": 70, "Wall lamp flame": 9}


def flame(name, loc, height):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=height / 2, location=loc)
    f = bpy.context.active_object
    f.name = name
    f.scale = (0.45, 0.45, 1.0)
    f.data.materials.append(emission(name + " glow", LAMP_COLOUR, 22))
    for poly in f.data.polygons:
        poly.use_smooth = True
    data = bpy.data.lights.new(name + " light", "POINT")
    data.energy = FLAME_ENERGY.get(name, 14) if LIGHTING == "lamp" else 14
    data.color = LAMP_COLOUR
    data.shadow_soft_size = 0.035 if LIGHTING == "lamp" else 0.02
    light = link(bpy.data.objects.new(name + " light", data))
    light.location = (loc[0], loc[1], loc[2] + height * 0.2)
    return f


def sanctum(top):
    """Floor, back wall with a small lamp above the Lingam, brass lamp in front."""
    floor_mat = material("Floor stone", (0.020, 0.019, 0.018), 0.35)
    wall_mat = material("Wall stone", (0.030, 0.026, 0.022) if LIGHTING == "studio" else (0.010, 0.008, 0.007), 0.85)
    brass = material("Brass", (0.75, 0.52, 0.22), 0.3, metallic=1.0)
    if SURFACE_DETAIL:
        add_grain(floor_mat, (0.030, 0.028, 0.026), scale=60, rough=(0.18, 0.45), bump=0.05)
        add_grain(wall_mat, (0.050, 0.043, 0.036) if LIGHTING == "studio" else (0.016, 0.013, 0.011),
                  scale=9, rough=(0.75, 0.95), bump=0.06 if LIGHTING == "studio" else 0.03)
        for mat_, size, strength in ((wall_mat, (0.9, 0.42), 0.9), (floor_mat, (1.1, 1.1), 0.35)):
            nt = mat_.node_tree                              # courses of stone blocks / floor slabs
            pr = nt.nodes.get("Principled BSDF")
            brick = nt.nodes.new("ShaderNodeTexBrick")
            brick.inputs["Scale"].default_value = 1.0
            brick.inputs["Mortar Size"].default_value = 0.012
            brick.inputs["Brick Width"].default_value = size[0]
            brick.inputs["Row Height"].default_value = size[1]
            brick.inputs["Color1"].default_value = (1, 1, 1, 1)
            brick.inputs["Color2"].default_value = (0.8, 0.8, 0.8, 1)
            brick.inputs["Mortar"].default_value = (0, 0, 0, 1)
            uv = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(uv.outputs["Object"], brick.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = strength
            bump.inputs["Distance"].default_value = 0.02
            nt.links.new(brick.outputs["Color"], bump.inputs["Height"])
            old = pr.inputs["Normal"].links[0].from_socket if pr.inputs["Normal"].links else None
            if old:
                nt.links.new(old, bump.inputs["Normal"])
            nt.links.new(bump.outputs["Normal"], pr.inputs["Normal"])

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    bpy.context.active_object.name = "Floor"
    bpy.context.active_object.data.materials.append(floor_mat)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 1.9, 3), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.name = "Back wall"
    bpy.context.active_object.data.materials.append(wall_mat)

    # Small lamp on the wall above the Lingam
    flame("Wall lamp flame", (0, 1.82, top + 1.05), 0.07)

    # Two standing brass lamps, one on each side of the Lingam
    standing_lamp(-1.08, 0.40, brass)
    standing_lamp(1.08, 0.40, brass)


def lights_and_camera(top):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Sanctum")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.010, 0.008, 0.007, 1)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    def light(name, kind, loc, energy, colour, size=0.3, aim=None):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = colour
        if kind == "AREA":
            data.size = size
        obj = link(bpy.data.objects.new(name, data))
        obj.location = loc
        target = Vector(aim) if aim else Vector((0, 0, top * 0.75))
        obj.rotation_euler = (target - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return obj

    if LIGHTING == "studio":
        light("Key lamp", "AREA", (0.5, -1.5, top + 1.1), 85, LAMP_COLOUR, 0.7)
        light("Side glow right", "AREA", (1.3, -0.5, top * 0.8), 14, LAMP_COLOUR, 0.4)
        light("Soft fill left", "AREA", (-1.9, -1.5, top), 16, (0.85, 0.88, 1.0), 2.2)
        light("Rim behind", "AREA", (0.0, 1.2, top + 0.9), 14, (1.0, 0.7, 0.45), 0.8)
    else:
        bg.inputs[0].default_value = (0.004, 0.003, 0.0025, 1)
        # A devotee's lamp held low in front, out of the picture: a small warm glow on the
        # front faces, so the stone is read in lamplight rather than studio light.
        # the warm spill of oil lamps standing in front of the shrine (out of frame):
        # low, broad and dim, so it reads as lamplight, not a studio softbox
        for side in (-1, 1):
            light(f"Front lamp spill {side:+d} (unseen)", "AREA", (side * 1.3, -2.1, top * 0.30), 6, LAMP_COLOUR, 1.0)
            # left and right: lamps beside the shrine, grazing the sides of the stone
            sl = light(f"Side lamp {side:+d} (unseen)", "AREA", (side * 1.5, -0.7, top * 0.85), 12, LAMP_COLOUR, 0.5)
            sl.visible_camera = False
        # centre (main): the aarti lamp held in front at the devotee's height, broad and dim
        main = light("Main aarti lamp (unseen)", "AREA", (0.0, -2.5, top * 0.85), 16, LAMP_COLOUR, 1.6)
        main.visible_camera = False
        # The main lamp lights only the avudai (peetam, spout, water) and the floor below it;
        # it never falls on the Lingam itself, so the stone carries no reflection of it.
        lit = bpy.data.collections.new("Main lamp lights only the avudai")
        for o in bpy.data.objects:
            if (o.type == "MESH" and o.name.startswith(("Peetam", "Spout", "Water", "Floor"))
                    and not o.name.startswith(("Peetam cloth", "Peetam border", "Peetam zari"))):
                lit.objects.link(o)
        main.light_linking.receiver_collection = lit
        # a hanging lamp above the shrine, out of frame: warm light falling on the crown
        crown = light("Hanging lamp above (unseen)", "AREA", (0.2, -0.35, top + 1.4), 30, LAMP_COLOUR, 0.6,
                      aim=(0, 0, top * 0.9))
        crown.visible_camera = False

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 70
    cam = link(bpy.data.objects.new("Camera", cam_data))
    cam.location = (0.0, -4.7, top * 0.95 + 0.35)
    aim = Vector((0, 0, top * 0.62))
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = (aim - cam.location).length - LINGAM_RADIUS
    cam_data.dof.aperture_fstop = 4.0
    scene.camera = cam


def render_settings():
    scene = bpy.context.scene
    try:
        scene.render.engine = RENDER_ENGINE
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = SAMPLES
        try:
            scene.cycles.use_denoising = True
        except AttributeError:
            pass
    scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "AgX"
        for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
            try:
                scene.view_settings.look = look
                break
            except TypeError:
                pass
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    if LIGHTING == "lamp":
        scene.view_settings.exposure = 0.6     # lamplight is dim; open the "eye" a little


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def sha256_script(name):
    """SHA-256 of a script file, whether run from disk or from Blender's text editor."""
    here = globals().get("__file__", "")
    if here and os.path.basename(here) == name and os.path.exists(here):
        return sha256_file(here)
    for t in bpy.data.texts:
        if t.filepath and os.path.basename(bpy.path.abspath(t.filepath)) == name:
            return sha256_file(bpy.path.abspath(t.filepath))
    path = os.path.join(os.path.dirname(os.path.abspath(here or ".")), name)
    return sha256_file(path) if os.path.exists(path) else None


def build_stone():
    """Build the bare stone Lingam and peetam. Returns key measurements."""
    clear_scene()
    stone = material("Black stone (polished)", STONE_COLOUR, STONE_ROUGHNESS, coat=0.6)
    stone_peetam = material("Black stone (peetam)", STONE_COLOUR, PEETAM_ROUGHNESS, coat=0.3)

    _, peetam_top = peetam(stone_peetam)

    # Hidden parts, in traditional order and fully enclosed by the peetam:
    # square Brahma part at the bottom, octagonal Vishnu part above it.
    hidden = material("Hidden part", STONE_COLOUR, 0.6)
    split = peetam_top * 0.4
    brahma = prism("Brahma part (4 faces, hidden)", 4, LINGAM_RADIUS * 1.05, 0.01, split, hidden, math.pi / 4)
    vishnu = prism("Vishnu part (8 faces, hidden)", 8, LINGAM_RADIUS * 1.02, split, peetam_top - 0.01, hidden, math.pi / 8)
    for o in (brahma, vishnu):
        o.hide_render = True

    _, body_top = rudra_part(peetam_top, stone)
    spiral_marks(body_top)
    if ENGRAVE_IDENTITY:
        engrave(peetam_top)
    return {"stone": stone, "stone_peetam": stone_peetam,
            "peetam_top": peetam_top, "body_top": body_top}


def export_glb(path):
    """The 3D file for the website: Lingam and peetam only, plain materials."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_cameras=False, export_lights=False)


def prepare_render(info):
    """Stone grain, sanctum, lights, camera and render settings (render only)."""
    if SURFACE_DETAIL:
        granite(info["stone"], polish=STONE_ROUGHNESS, oil=0.6, dust=0.25)
        granite(info["stone_peetam"], polish=PEETAM_ROUGHNESS * 0.75, oil=0.35, dust=0.45)
        water(info["peetam_top"])
    if SANCTUM:
        sanctum(info["body_top"] + DOME_HEIGHT)
    lights_and_camera(info["body_top"])
    render_settings()


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    png = os.path.join(OUTPUT_DIR, "lingam.png")
    glb = os.path.join(OUTPUT_DIR, "lingam.glb")
    blend = os.path.join(OUTPUT_DIR, "lingam.blend")

    info = build_stone()
    export_glb(glb)
    prepare_render(info)

    bpy.context.scene.render.filepath = png
    if not os.environ.get("AE_SKIP_BARE"):                   # set to render only the alankaram picture
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    renders = [png] if os.path.exists(png) else []
    if ALANKARAM and SURFACE_DETAIL:
        vibhuti(info["stone"], info["peetam_top"], info["body_top"])
        png2 = os.path.join(OUTPUT_DIR, "lingam-alankaram.png")
        bpy.context.scene.render.filepath = png2
        bpy.ops.render.render(write_still=True)
        renders.append(png2)

    lines = ["Analyticeeswarar - Shodasa Lingam provenance (SHA-256)", ""]
    h = sha256_script("build_lingam.py")
    if h:
        lines.append(f"{h}  build_lingam.py")
    for path in renders + [glb, blend]:
        lines.append(f"{sha256_file(path)}  {os.path.basename(path)}")
    lines += ["", "lingam.png: the bare stone, without alankaram.",
              "lingam-alankaram.png: the same stone with vibhuti, sandal and kumkum.",
              f"Founding identity engraved: {FOUNDING_IDENTITY}",
              f"Golden ratio proportions: {GOLDEN_RATIO}",
              f"Blender {bpy.app.version_string}", ""]
    with open(os.path.join(OUTPUT_DIR, "provenance.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    print(f"Done. Files in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
