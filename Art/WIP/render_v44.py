# v44 render rig.  Called with SHOT=<n> via a global set by the caller.
# Geometry-driven framing: the region under test is measured from the mesh and
# the camera distance solved so it fills a target fraction of frame HEIGHT.
# Lighting: side / three-quarter-front key at eye level.  Never top-lit,
# never backlit, no rim (a rim is a backlight).
import bpy, bmesh, math
from mathutils import Vector

SHOT = 1  # SHOTNUM
SUFFIX = ""  # SUFFIXMARK
PREFIX = "E:/GNight/Art/WIP/v44_shot"
TARGET_FILL = 0.70          # 60-80% band, aim mid
RES = {}

scn = bpy.context.scene
scn.render.engine = "CYCLES"
try:
    scn.cycles.device = "CPU"
    scn.cycles.samples = 128
    scn.cycles.use_denoising = True
    scn.cycles.max_bounces = 6
    scn.cycles.transmission_bounces = 2
except Exception as e:
    print("CYCLES_SETUP_WARN", e)
scn.render.film_transparent = False
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGB"
scn.view_settings.view_transform = "AgX"
scn.view_settings.exposure = 0.0

ob = bpy.data.objects["GN_Grandpa"]
arm = bpy.data.objects["GN_Endo"]
me = ob.data

# ---- material integrity: the FBX round-trip / paint must not have emptied slots
print("=== MATERIAL INTEGRITY ===")
print("slots:", [(i, m.name if m else "<<NONE>>") for i, m in enumerate(me.materials)])
for i, m in enumerate(me.materials):
    if m is None:
        print("  !! slot", i, "EMPTY")
    else:
        nimg = sum(1 for n in (m.node_tree.nodes if m.node_tree else [])
                   if n.type == "TEX_IMAGE" and n.image)
        print(f"  slot {i} {m.name:10s} use_nodes={m.use_nodes} images={nimg} "
              f"render_method={getattr(m,'surface_render_method','?')}")
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
tris = {}
for f in bm.faces:
    tris[f.material_index] = tris.get(f.material_index, 0) + 1
bm.free()
print("tris per slot:", tris)

# ---- region under test, straight from geometry --------------------------
def region(lo_z, hi_z):
    vs = [v.co for v in me.vertices if lo_z <= v.co.z <= hi_z]
    xs = [p.x for p in vs]; ys = [p.y for p in vs]; zs = [p.z for p in vs]
    c = Vector(((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2))
    return c, max(zs) - min(zs), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

_fslotset = set()
for p in me.polygons:
    if p.material_index == 0:
        for li in p.loop_indices:
            _fslotset.add(me.loops[li].vertex_index)

def region_face():
    vs = [me.vertices[i].co for i in _fslotset]
    xs = [p.x for p in vs]; ys = [p.y for p in vs]; zs = [p.z for p in vs]
    c = Vector(((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2))
    return c, max(zs) - min(zs), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

if SHOT in (1, 2, 5):
    C, HH, BBX = region(1.25, 2.00)          # head + shoulders
elif SHOT == 3:
    C, HH, BBX = region(-0.05, 1.95)         # full body
elif SHOT == 4:
    C, HH, BBX = region(0.90, 1.95)          # hood + upper cape
elif SHOT in (6, 7):
    C, HH, BBX = region_face()               # face mask only, tight
else:
    C, HH, BBX = region(-0.05, 1.95)
print(f"SHOT {SHOT} region centre {[round(x,4) for x in C]} height {HH:.4f} m")
print(f"          bbox {[round(x,4) for x in BBX]}")

# ---- camera: solve distance so region height = TARGET_FILL of frame -----
def make_cam(name, az_deg, el_deg, focal, resx, resy, fill=TARGET_FILL):
    cam = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cam.lens = focal
    cam.sensor_fit = "AUTO"
    cam.sensor_width = 36.0
    o = bpy.data.objects.get(name)
    if o is None or o.type != "CAMERA":
        o = bpy.data.objects.new(name, cam)
        scn.collection.objects.link(o)
    o.data = cam
    scn.render.resolution_x = resx
    scn.render.resolution_y = resy
    scn.render.resolution_percentage = 100
    # AUTO fit -> sensor 36mm applies to the larger dimension
    big, small = (resy, resx) if resy >= resx else (resx, resy)
    sensor_vert = 36.0 if resy >= resx else 36.0 * (resy / resx)
    want = HH / fill                        # world extent that must be visible
    d = want * focal / sensor_vert
    az = math.radians(az_deg); el = math.radians(el_deg)
    dirv = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el),
                   math.sin(el)))
    o.location = C + dirv * d
    # aim at the region centre
    fwd = (C - o.location).normalized()
    o.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    return o, d

# ---- lights: side / 3-4 front, eye level.  No top, no back, no rim. -----
for nm in ("GN_KEY", "GN_FILL", "GN_BOUNCE"):
    L = bpy.data.objects.get(nm)
    if L: L.data.energy = 0.0
# ALSO zero the previous shot's rig.  Without this a shot that declares no key
# light silently inherits the last shot's lamps -- which is how v44_shot6
# "dark" came out at mean luminance 143.
for nm in ("GNR_Key", "GNR_Fill", "GNR_Rim"):
    L = bpy.data.objects.get(nm)
    if L: L.data.energy = 0.0

def add_light(name, kind, az_deg, el_deg, energy, dist, colour=(1, 1, 1), size=1.0):
    lt = bpy.data.lights.get(name) or bpy.data.lights.new(name, kind)
    lt.type = kind
    lt.energy = energy
    lt.color = colour
    if kind == "AREA":
        lt.shape = "RECTANGLE"
        lt.size = size
        lt.size_y = size * 0.6
    o = bpy.data.objects.get(name)
    if o is None or o.type != "LIGHT":
        o = bpy.data.objects.new(name, lt)
        scn.collection.objects.link(o)
    o.data = lt
    az = math.radians(az_deg); el = math.radians(el_deg)
    dirv = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el)))
    o.location = C + dirv * dist
    fwd = (C - o.location).normalized()
    o.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    return o

# ---- world --------------------------------------------------------------
w = scn.world or bpy.data.worlds.new("GN_World")
scn.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
def set_bg(rgb, strength):
    bg.inputs[0].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bg.inputs[1].default_value = strength

CFG = {
    # key/fill = dict(az, el, energy, dist, colour)
    1: dict(az=32, el=4, focal=85, rx=1400, ry=1750,
            key=None, fill=None, world=(0.010, 0.013, 0.022, 1.0),
            tag="dark_emissive_only"),
    2: dict(az=30, el=4, focal=85, rx=1400, ry=1750,
            key=dict(az=62, el=10, e=260.0, dist=None, col=(1.0, 0.94, 0.86)),
            fill=dict(az=-48, el=6, e=42.0, dist=None, col=(0.62, 0.72, 0.95)),
            world=(0.020, 0.024, 0.036, 1.0), tag="head_lit"),
    3: dict(az=26, el=6, focal=50, rx=1100, ry=1900,
            key=dict(az=58, el=10, e=520.0, dist=None, col=(1.0, 0.93, 0.84)),
            fill=dict(az=-46, el=6, e=110.0, dist=None, col=(0.60, 0.70, 0.95)),
            world=(0.030, 0.036, 0.052, 1.0), tag="full_body"),
    4: dict(az=196, el=6, focal=80, rx=1400, ry=1750,
            key=dict(az=232, el=12, e=340.0, dist=None, col=(1.0, 0.92, 0.82)),
            fill=dict(az=160, el=8, e=70.0, dist=None, col=(0.58, 0.68, 0.95)),
            world=(0.024, 0.028, 0.042, 1.0), tag="rear_three_quarter"),
    5: dict(az=18, el=3, focal=85, rx=1400, ry=1750,
            key=dict(az=48, el=8, e=340.0, dist=None, col=(1.0, 0.96, 0.90)),
            fill=dict(az=-40, el=5, e=70.0, dist=None, col=(0.66, 0.74, 0.92)),
            world=(0.045, 0.048, 0.058, 1.0), tag="material_pass"),
    6: dict(az=22, el=2, focal=85, rx=1400, ry=1750,
            key=None, fill=None, world=(0.010, 0.013, 0.022, 1.0),
            tag="face_closeup_dark"),
    7: dict(az=20, el=2, focal=85, rx=1400, ry=1750,
            key=dict(az=54, el=6, e=55.0, dist=0.85, col=(1.0, 0.94, 0.86)),
            fill=dict(az=-44, el=4, e=14.0, dist=1.1, col=(0.62, 0.72, 0.95)),
            world=(0.020, 0.024, 0.036, 1.0), tag="face_closeup_lit"),
}
c = CFG[SHOT]
cam, dist = make_cam("GNR_Cam%d" % SHOT, c["az"], c["el"], c["focal"], c["rx"], c["ry"])
scn.camera = cam

for tagname, spec, dflt in (("GNR_Key", c["key"], 0.45), ("GNR_Fill", c["fill"], 0.70)):
    if not spec:
        continue
    dd = spec["dist"] if spec["dist"] else max(1.2, dist * dflt)
    add_light(tagname, "AREA", spec["az"], spec["el"], spec["e"], dd, spec["col"])
set_bg(c["world"][:3], c["world"][3])

# ---- clear on-screen error text / verify framing ------------------------
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
tops = [v.co for v in me.vertices if abs(v.co.z - BBX[5]) < 0.02]
bots = [v.co for v in me.vertices if abs(v.co.z - BBX[4]) < 0.02]
def yspan(pts):
    ys = [world_to_camera_view(scn, cam, p).y for p in pts]
    return (min(ys), max(ys))
ty = yspan(tops); by = yspan(bots)
fill = abs(ty[0] - by[1]) * 100.0
print(f"SHOT {SHOT} camera dist {dist:.3f} m  res {c['rx']}x{c['ry']}  focal {c['focal']}mm")
print(f"  azimuth {c['az']}deg elevation {c['el']}deg")
print(f"  MEASURED region fill = {fill:.1f}% of frame height  (gate 60-80%)")
if not (60.0 <= fill <= 80.0):
    print("  !! FILL OUT OF GATE BAND")
# how far off-frame horizontally
xs_l = []
for v in me.vertices:
    if BBX[4] <= v.co.z <= BBX[5]:
        xs_l.append(world_to_camera_view(scn, cam, v.co).x)
print(f"  horizontal ndc {min(xs_l):.3f}..{max(xs_l):.3f} (0..1 = frame)")
print("  key:", "OFF" if not c["key"] else
      "az %s el %s E=%s" % (c["key"]["az"], c["key"]["el"], c["key"]["e"]),
      "| fill:", "none" if not c["fill"] else
      "az %s el %s E=%s" % (c["fill"]["az"], c["fill"]["el"], c["fill"]["e"]))
print("  world rgb/strength:", c["world"])
print("  view_transform", scn.view_settings.view_transform,
      "| engine", scn.render.engine, "| samples", scn.cycles.samples)

out = f"{PREFIX}{SHOT}{SUFFIX}_{c['tag']}.png"
scn.render.filepath = out
print("RENDERING ->", out)
bpy.ops.render.render(write_still=True)
print("DONE", out)
