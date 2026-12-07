"""w179_probe_hole.py -- is the notch in the hood an actual gap, and what is behind it?

The w178 ID pass rendered a black rectangle at screen (x 730-780, y 375-480) on a model whose
every surface was an opaque emission shader. Black there can only be the background, which means
rays leave the shell -- but w177 found no cloth boundary loop above z 27.9 cm, so "hole" and
"no boundary edges" cannot both be true without something else going on. Rather than pick one,
cast the camera's own rays through that screen region and report, per ray, whether it hits
anything and which material slot it hits.

Screen region maps back to the model at roughly x +10.7 cm, z 170..176 cm.

Run: blender -b -P w179_probe_hole.py
"""

import bpy
import bmesh
import json
import math
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
FBX = argv[0]
OUT = argv[1]
R = {}


def log(m):
    print("[w179] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data
slots = [m.name if m else "(none)" for m in me.materials]

sc = bpy.context.scene
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 85
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
cam.location = Vector((0.0, -1.55, 1.66))
cam.rotation_euler = (Vector((0.0, -0.06, 1.63)) - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()

W = H = 1100
sensor = cam_data.sensor_width
half = math.atan((sensor * 0.5) / cam_data.lens)
qd = cam.matrix_world.to_quaternion()
dg = bpy.context.evaluated_depsgraph_get()


def cast(px, py):
    u = (px / W) * 2.0 - 1.0
    v = 1.0 - (py / H) * 2.0
    d = qd @ Vector((u * math.tan(half), v * math.tan(half), -1.0)).normalized()
    hit, loc, nrm, idx, obj, _mtx = sc.ray_cast(dg, cam.location, d, distance=20.0)
    if not hit:
        return {"px": px, "py": py, "hit": None}
    slot = "?"
    if obj is o and idx is not None and idx < len(me.polygons):
        slot = slots[me.polygons[idx].material_index]
    return {"px": px, "py": py, "hit": slot,
            "x_cm": round(loc.x * 100, 2), "y_cm": round(loc.y * 100, 2),
            "z_cm": round(loc.z * 100, 2),
            "n": [round(c, 3) for c in nrm]}


# dense scan of the notch, then the mirrored region on the other side
scan = []
for py in range(360, 500, 10):
    for px in range(710, 800, 10):
        scan.append(cast(px, py))
misses = [s for s in scan if s["hit"] is None]
R["notch_scan"] = scan
R["notch_misses"] = len(misses)
R["notch_total"] = len(scan)
log("notch scan: %d/%d rays MISSED the model" % (len(misses), len(scan)))
if misses:
    log("   miss bbox px=%d..%d py=%d..%d" % (min(m["px"] for m in misses), max(m["px"] for m in misses),
                                              min(m["py"] for m in misses), max(m["py"] for m in misses)))
hits = {}
for s in scan:
    if s["hit"]:
        hits[s["hit"]] = hits.get(s["hit"], 0) + 1
R["notch_hits_by_slot"] = hits
log("   hits by slot: %s" % hits)

mirror = []
for py in range(360, 500, 10):
    for px in range(1100 - 800, 1100 - 710, 10):
        mirror.append(cast(px, py))
R["mirror_misses"] = sum(1 for s in mirror if s["hit"] is None)
R["mirror_total"] = len(mirror)
log("mirrored region: %d/%d rays missed" % (R["mirror_misses"], R["mirror_total"]))
mh = {}
for s in mirror:
    if s["hit"]:
        mh[s["hit"]] = mh.get(s["hit"], 0) + 1
R["mirror_hits_by_slot"] = mh
log("   mirrored hits by slot: %s" % mh)

# a miss that hits nothing is a gap; then ask what the second surface along that ray is
if misses:
    m = misses[len(misses) // 2]
    u = (m["px"] / W) * 2.0 - 1.0
    v = 1.0 - (m["py"] / H) * 2.0
    d = qd @ Vector((u * math.tan(half), v * math.tan(half), -1.0)).normalized()
    chain, org = [], cam.location.copy()
    for _ in range(6):
        hit, loc, nrm, idx, obj, _mm = sc.ray_cast(dg, org, d, distance=20.0)
        if not hit:
            chain.append({"hit": None})
            break
        slot = slots[me.polygons[idx].material_index] if (obj is o and idx is not None) else getattr(obj, "name", "?")
        chain.append({"hit": slot, "x_cm": round(loc.x * 100, 2), "y_cm": round(loc.y * 100, 2),
                      "z_cm": round(loc.z * 100, 2), "n": [round(c, 3) for c in nrm]})
        org = loc + d * 0.0005
    R["ray_chain_through_notch"] = chain
    for c in chain:
        log("   chain %s" % c)

with open(OUT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
