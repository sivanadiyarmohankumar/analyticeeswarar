"""Analyticeeswarar - Shodasa (16-faced) Lingam, built from code.

Inspired by the Shodasa Lingam form; not a replica of any consecrated murti.

HOW TO RUN
  In Blender: open the Scripting tab, open this file, press Run Script (Alt+P).
  Or from a terminal:  blender -b -P build_lingam.py

WHAT IT MAKES (in OUTPUT_DIR)
  lingam.png         still render
  lingam.glb         3D file for the website
  lingam.blend       Blender file
  provenance.txt     SHA-256 of this script and every output

All shapes and colours come from the settings below. Change a number, run again.
"""

import hashlib
import math
import os

import bpy
import bmesh  # after bpy
from mathutils import Vector

# ---------------------------------------------------------------- settings
OUTPUT_DIR = os.environ.get("AE_OUTPUT") or os.path.join(os.path.expanduser("~"), "Documents", "analyticeeswarar", "lingam", "output")

FACES = 16                 # Shodasa: sixteen faces
LINGAM_RADIUS = 0.30       # metres, centre to a corner
LINGAM_HEIGHT = 0.60       # visible body above the peetam, below the dome
DOME_HEIGHT = 0.28         # height of the rounded top
DOME_RINGS = 8             # smoothness of the dome (facets stay)

PEETAM_RADIUS = 0.80       # round peetam (avudaiyar)
PEETAM_HEIGHT = 0.55
SPOUT_SIDE = 1             # 1 = spout to the viewer's right, -1 = left
SPOUT_LENGTH = 0.30

GOLDEN_RATIO = True        # derive the proportions below from phi (an analytic choice, not an Agamic rule)

SHOW_VIBHUTI = True        # three white lines and one kumkum dot
ENGRAVE_IDENTITY = True    # founding identity, 4 characters per face
FOUNDING_IDENTITY = "4b0257e0181fb8fdfb8a8b210f8325f8d6f92993cb6943ee2c2bb927014f8eba"

STONE_COLOUR = (0.012, 0.012, 0.014)   # polished black stone
STONE_ROUGHNESS = 0.10
PEETAM_ROUGHNESS = 0.30
ENGRAVING_COLOUR = (0.55, 0.42, 0.16)  # faint gold
LAMP_COLOUR = (1.0, 0.55, 0.25)        # oil lamp

RENDER_ENGINE = "CYCLES"   # "CYCLES" (best) or "BLENDER_EEVEE_NEXT"/"BLENDER_EEVEE" (fast)
SAMPLES = int(os.environ.get("AE_SAMPLES", 128))
RESOLUTION = (1600, 1600)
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
    bev.width = 0.004
    bev.segments = 2
    bev.limit_method = "ANGLE"
    return obj, top


def lathe(name, profile, segments, mat):
    """Revolve a (radius, z) profile around the vertical axis."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / segments),
                                    r * math.sin(2 * math.pi * i / segments), z))
                      for i in range(segments)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return mesh_object(name, bm, mat, smooth=True)


def peetam(mat):
    R, H = PEETAM_RADIUS, PEETAM_HEIGHT
    profile = [
        (R * 1.02, 0.00), (R * 1.02, H * 0.10),      # base band
        (R * 0.98, H * 0.13), (R * 0.95, H * 0.20),  # step in
        (R * 0.95, H * 0.72),                        # drum
        (R * 0.98, H * 0.78), (R * 1.00, H * 0.84),  # moulding
        (R * 1.00, H * 0.95), (R * 0.98, H * 1.00),  # top rim
    ]
    obj = lathe("Peetam", profile, 96, mat)

    # Spout (gomukhi), at the top tier, tapering outward.
    bm = bmesh.new()
    x0, x1 = R * 0.80, R + SPOUT_LENGTH
    w0, w1 = 0.24, 0.14
    zb, zt = H * 0.84, H * 1.00
    pts = [(x0, -w0, zb), (x1, -w1, zb + 0.02), (x1, w1, zb + 0.02), (x0, w0, zb),
           (x0, -w0, zt), (x1, -w1, zt - 0.02), (x1, w1, zt - 0.02), (x0, w0, zt)]
    v = [bm.verts.new((SPOUT_SIDE * x, y, z)) for x, y, z in pts]
    for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    spout = mesh_object("Spout (gomukhi)", bm, mat)
    bev = spout.modifiers.new("soft edges", "BEVEL")
    bev.width = 0.012
    bev.segments = 3
    return obj, H


def front_band(name, z, height, radius, half_angle, mat):
    """A thin strip following the 16 faces across the front."""
    bm = bmesh.new()
    steps = 24
    lower, upper = [], []
    apothem_scale = 1.0
    for s in range(steps + 1):
        a = -math.pi / 2 - half_angle + 2 * half_angle * s / steps
        # distance from centre to the 16-sided surface at this angle
        step = 2 * math.pi / FACES
        local = (a + math.pi / 2 + step / 2) % step - step / 2
        rr = radius * math.cos(math.pi / FACES) / math.cos(local) * apothem_scale + 0.002
        lower.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        upper.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + height)))
    for s in range(steps):
        bm.faces.new((lower[s], lower[s + 1], upper[s + 1], upper[s]))
    return mesh_object(name, bm, mat, smooth=True)


def vibhuti(z_body_top, z_base):
    white = material("Vibhuti", (0.85, 0.84, 0.80), 0.9)
    red = material("Kumkum", (0.55, 0.04, 0.03), 0.6)
    mid = z_base + (z_body_top - z_base) * 0.60
    for k, dz in enumerate((-0.05, 0.0, 0.05)):
        front_band(f"Vibhuti line {k + 1}", mid + dz, 0.022, LINGAM_RADIUS, math.radians(48), white)
    apothem = LINGAM_RADIUS * math.cos(math.pi / FACES)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.03, depth=0.004,
                                        location=(0, -apothem - 0.007, mid + 0.011),
                                        rotation=(math.pi / 2, 0, 0))
    dot = bpy.context.active_object
    dot.name = "Kumkum"
    dot.data.materials.append(red)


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


def lights_and_camera(top):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Sanctum")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.004, 0.003, 0.003, 1)
    bg.inputs[1].default_value = 1.0
    scene.world = world

    def light(name, kind, loc, energy, colour, size=0.3):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = colour
        if kind == "AREA":
            data.size = size
        obj = link(bpy.data.objects.new(name, data))
        obj.location = loc
        direction = Vector((0, 0, top * 0.75)) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return obj

    light("Lamp above", "AREA", (0.0, -1.1, top + 0.9), 45, LAMP_COLOUR, 0.6)
    light("Oil lamp right", "POINT", (1.0, -0.7, top + 0.1), 18, LAMP_COLOUR)
    light("Soft fill left", "AREA", (-1.6, -1.2, top), 20, (0.8, 0.85, 1.0), 1.5)
    light("Rim behind", "AREA", (0.0, 1.2, top + 0.8), 40, (1.0, 0.7, 0.45), 0.8)

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 55
    cam = link(bpy.data.objects.new("Camera", cam_data))
    cam.location = (0.0, -3.6, top + 0.45)
    cam.rotation_euler = (Vector((0, 0, top * 0.62)) - cam.location).to_track_quat("-Z", "Y").to_euler()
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
    except TypeError:
        scene.view_settings.view_transform = "Filmic"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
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
    if SHOW_VIBHUTI:
        vibhuti(body_top, peetam_top)
    if ENGRAVE_IDENTITY:
        engrave(peetam_top)

    lights_and_camera(body_top)
    render_settings()

    png = os.path.join(OUTPUT_DIR, "lingam.png")
    glb = os.path.join(OUTPUT_DIR, "lingam.glb")
    blend = os.path.join(OUTPUT_DIR, "lingam.blend")

    bpy.context.scene.render.filepath = png
    bpy.ops.render.render(write_still=True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_cameras=False, export_lights=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend)

    lines = ["Analyticeeswarar - Shodasa Lingam provenance (SHA-256)", ""]
    script_hash = None
    if os.path.exists(os.path.abspath(__file__)):
        script_hash = sha256_file(os.path.abspath(__file__))
    else:  # run from Blender's text editor: hash the script as saved on disk
        for t in bpy.data.texts:
            if t.filepath and os.path.basename(bpy.path.abspath(t.filepath)) == "build_lingam.py":
                script_hash = sha256_file(bpy.path.abspath(t.filepath))
    if script_hash:
        lines.append(f"{script_hash}  build_lingam.py")
    for path in [png, glb, blend]:
        lines.append(f"{sha256_file(path)}  {os.path.basename(path)}")
    lines += ["", f"Founding identity engraved: {FOUNDING_IDENTITY}",
              f"Golden ratio proportions: {GOLDEN_RATIO}",
              f"Blender {bpy.app.version_string}", ""]
    with open(os.path.join(OUTPUT_DIR, "provenance.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    print(f"Done. Files in {OUTPUT_DIR}")


main()
