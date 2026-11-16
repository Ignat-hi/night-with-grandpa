"""w285_face_vs_hood.py -- is the head INSIDE the hood's cavity, and which way does each face?

w283 tried to cut a face opening in the hood and found 0 faces to cut, because the window (azimuth
270 +/- 50, z 147..176) is ALREADY empty: bins 220..319 deg hold zero hood faces in that z range. So
the hood's mouth exists. The question was never "open it", it is "is the head in it".

The numbers that make this ambiguous, all measured, all in DIFFERENT frames:

  hood (Blender)      x -17.7..18.2   y -1.7..16.4   z 143.6..181.9      mouth faces -Y, centre y=+8.1
  face plate (UE)     centroid [-0.03, -5.29, 161.37]                      y = -5.29 in UE units
  w167                records that the Blender->UE import MIRRORS Y

If the import mirrors Y, then in Blender the face sits at y = +5.29 and is INSIDE the hood's y span;
if it does not, the face sits at y = -5.29, i.e. 3.6 cm in FRONT of the hood's mouth, and the hood is
a shell behind the head. Those two readings prescribe opposite fixes, so this measures the face plate
and the head bone in BLENDER's own coordinates and compares them with the hood directly.

Also prints the skirt's material census, so the next reader knows which slot is the hood.
"""

import json
import math

import bmesh
import bpy

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v3.blend"
REPORT = r"E:/GNight/_staging/w285_face_vs_hood.json"
GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"
ARMATURE = "GN_Endo"

R = {"errors": []}


def L(m):
    print("[w285] " + str(m))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
arm = bpy.data.objects.get(ARMATURE)

# ---- the hood's own bounds, in Blender world space ---------------------------------------------
M = obj.matrix_world
bm = bmesh.new()
bm.from_mesh(obj.data)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
co = {v.index: (M @ v.co) for v in bm.verts}
top = max(bm.verts, key=lambda v: co[v.index].z)
stack, hood = [top], {top}
while stack:
    v = stack.pop()
    for e in v.link_edges:
        for nb in e.verts:
            if nb not in hood:
                hood.add(nb)
                stack.append(nb)
R["hood_cm"] = {
    "x": [round(100 * min(co[v.index].x for v in hood), 1), round(100 * max(co[v.index].x for v in hood), 1)],
    "y": [round(100 * min(co[v.index].y for v in hood), 1), round(100 * max(co[v.index].y for v in hood), 1)],
    "z": [round(100 * min(co[v.index].z for v in hood), 1), round(100 * max(co[v.index].z for v in hood), 1)],
}
L("hood x=%(x)s y=%(y)s z=%(z)s (cm)" % R["hood_cm"])

# ---- the face plate, per material slot, on the body --------------------------------------------
if body is None:
    R["errors"].append("no %r object" % BODY)
else:
    BM = body.matrix_world
    mats = [ms.material.name if ms.material else "(none)" for ms in body.material_slots]
    R["body_materials"] = mats
    L("body materials: %s" % mats)
    R["face_plates"] = {}
    for mi, name in enumerate(mats):
        verts = set()
        for p in body.data.polygons:
            if p.material_index == mi:
                verts.update(p.vertices)
        if not verts:
            continue
        ps = [BM @ body.data.vertices[i].co for i in verts]
        info = {
            "verts": len(verts),
            "centroid_cm": [round(100 * sum(p.x for p in ps) / len(ps), 1),
                            round(100 * sum(p.y for p in ps) / len(ps), 1),
                            round(100 * sum(p.z for p in ps) / len(ps), 1)],
            "x": [round(100 * min(p.x for p in ps), 1), round(100 * max(p.x for p in ps), 1)],
            "y": [round(100 * min(p.y for p in ps), 1), round(100 * max(p.y for p in ps), 1)],
            "z": [round(100 * min(p.z for p in ps), 1), round(100 * max(p.z for p in ps), 1)],
        }
        R["face_plates"][name] = info
        L("body material %-10s verts=%-6d centroid=%s y=%s z=%s" % (
            name, info["verts"], info["centroid_cm"], info["y"], info["z"]))

# ---- the bones that place the head -------------------------------------------------------------
if arm is not None:
    AM = arm.matrix_world
    R["bones_cm"] = {}
    for b in arm.data.bones:
        if b.name not in ("head", "neck", "spine_03", "pelvis"):
            continue
        h = AM @ b.head_local
        t = AM @ b.tail_local
        R["bones_cm"][b.name] = {
            "head": [round(100 * h.x, 1), round(100 * h.y, 1), round(100 * h.z, 1)],
            "tail": [round(100 * t.x, 1), round(100 * t.y, 1), round(100 * t.z, 1)],
        }
        L("bone %-9s head=%s tail=%s" % (b.name, R["bones_cm"][b.name]["head"],
                                         R["bones_cm"][b.name]["tail"]))

# ---- the one comparison that decides it --------------------------------------------------------
verdict = {}
if body is not None and "GN_Face" in R.get("face_plates", {}):
    fy = R["face_plates"]["GN_Face"]["centroid_cm"][1]
    fz = R["face_plates"]["GN_Face"]["centroid_cm"][2]
    hy = R["hood_cm"]["y"]
    hz = R["hood_cm"]["z"]
    verdict["face_y_cm"] = fy
    verdict["hood_y_cm"] = hy
    verdict["face_inside_hood_y"] = bool(hy[0] <= fy <= hy[1])
    verdict["face_inside_hood_z"] = bool(hz[0] <= fz <= hz[1])
    verdict["head_is_behind_hood_mouth"] = bool(fy < hy[0])
    verdict["offset_cm"] = round(fy - hy[0], 1)
    L("VERDICT face y=%.1f  hood y=%s  inside_y=%s  face z=%.1f inside_z=%s  offset_from_mouth=%.1fcm" % (
        fy, hy, verdict["face_inside_hood_y"], fz, verdict["face_inside_hood_z"],
        verdict["offset_cm"]))
R["verdict"] = verdict

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))
L("DONE")
