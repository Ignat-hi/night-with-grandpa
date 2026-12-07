"""w184_exportcheck.py -- did the export keep the rig and the four clips?

The repair edits geometry only, but it re-exports through Blender's FBX exporter, and an exporter
default that drops the armature or the actions would be invisible in a vertex/polygon count. This
compares the source art against the staged file on the things a reimport actually needs:
  - armature objects and bone count
  - action names and frame ranges
  - vertex groups on the mesh (the skin weights UE binds from)
  - modifier stack (armature modifier present?)
  - UV layer names
  - custom split normals present

Run: blender -b -P w184_exportcheck.py
"""

import bpy
import json

FILES = {"source": r"E:/GNight/Art/GN_Grandpa_v43.fbx",
         "staged": r"E:/GNight/_staging/w174_patched.fbx"}
OUT = r"E:/GNight/_staging/w184_exportcheck.json"
R = {}


def log(m):
    print("[w184] " + str(m))


for tag, path in FILES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    objs = list(bpy.context.scene.objects)
    meshes = [o for o in objs if o.type == "MESH"]
    arms = [o for o in objs if o.type == "ARMATURE"]
    o = meshes[0]
    me = o.data
    acts = sorted(a.name for a in bpy.data.actions)
    ranges = {}
    for a in bpy.data.actions:
        fr = a.frame_range
        ranges[a.name] = [round(fr[0], 2), round(fr[1], 2)]
    mods = [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None)
            for m in o.modifiers]
    d = {
        "meshes": len(meshes),
        "armatures": len(arms),
        "bones": len(arms[0].data.bones) if arms else 0,
        "bone_names_sample": sorted(b.name for b in arms[0].data.bones)[:12] if arms else [],
        "actions": acts,
        "action_frames": ranges,
        "vertex_groups": len(o.vertex_groups),
        "modifiers": mods,
        "uv_layers": [u.name for u in me.uv_layers],
        "verts": len(me.vertices),
        "polys": len(me.polygons),
        "has_custom_normals": bool(me.has_custom_normals) if hasattr(me, "has_custom_normals") else None,
        "loop_normals_distinct_from_smooth": None,
    }
    # are the normals actually authored, or just smooth? measure the angle between the loop
    # normal and the face normal; authored split normals diverge from the face normal far more.
    try:
        me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
    except Exception:
        pass
    import math
    devs = []
    for p in me.polygons[:4000]:
        fn = p.normal
        for li in p.loop_indices:
            ln = me.loops[li].normal
            dot = max(-1.0, min(1.0, fn.dot(ln)))
            devs.append(math.degrees(math.acos(dot)))
    devs.sort()
    if devs:
        d["loop_vs_face_normal_deg"] = {
            "median": round(devs[len(devs) // 2], 2),
            "p95": round(devs[int(len(devs) * 0.95)], 2),
            "max": round(devs[-1], 2),
        }
    R[tag] = d
    log("%-7s meshes=%d arms=%d bones=%d actions=%s" % (
        tag, d["meshes"], d["armatures"], d["bones"], d["actions"]))
    log("        vgroups=%d mods=%s uv=%s verts=%d polys=%d custom_normals=%s" % (
        d["vertex_groups"], d["modifiers"], d["uv_layers"], d["verts"], d["polys"],
        d["has_custom_normals"]))
    log("        loop-vs-face normal: %s" % d.get("loop_vs_face_normal_deg"))

keys = ["meshes", "armatures", "bones", "actions", "vertex_groups", "uv_layers", "verts", "polys"]
same = {k: R["source"].get(k) == R["staged"].get(k) for k in keys}
R["identical_except_geometry"] = same
log("identical on %s: %s" % (keys, same))
bad = [k for k, v in same.items() if not v]
if bad:
    log("MISMATCH: %s" % bad)
else:
    log("OK: rig, clips, groups and UV names all survive the export")

with open(OUT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
