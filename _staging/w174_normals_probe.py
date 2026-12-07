"""w174_normals_probe.py -- are the FBX normals authored, or just smooth vertex normals?

A bmesh round-trip (which every geometry edit here needs) does not reliably carry Blender's custom
split-normal layer. If the authored normals are indistinguishable from smooth per-vertex normals,
losing the layer costs nothing and the repair can rebuild normals from geometry. If they encode hard
edges, the layer must be reconstructed explicitly or the metal will change shading on reimport.

Measured per material group: the angle between each loop's split normal and that vertex's
area-weighted smooth normal. Median and max.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w174_normals_probe.py
"""

import bpy
import json
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w174_normals.json"
R = {}


def log(m):
    print("[w174n] " + str(m))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = o.data
    R["has_custom_normals"] = bool(me.has_custom_normals)
    log("has_custom_normals=%s loops=%d verts=%d" % (
        me.has_custom_normals, len(me.loops), len(me.vertices)))

    # smooth per-vertex normal, area weighted
    vnorm = [Vector((0, 0, 0)) for _ in range(len(me.vertices))]
    for p in me.polygons:
        a = p.area
        n = p.normal
        for vi in p.vertices:
            vnorm[vi] += n * a
    vnorm = [v.normalized() if v.length > 1e-12 else Vector((0, 0, 1)) for v in vnorm]

    corner = me.corner_normals
    per_mat = {}
    worst_all = 0.0
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials[p.material_index] else "<none>"
        bucket = per_mat.setdefault(nm, {"n": 0, "ang": []})
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            v = me.loops[li].vertex_index
            cn = Vector(corner[li].vector)
            ang = math.degrees(cn.angle(vnorm[v])) if cn.length > 1e-9 else 180.0
            bucket["ang"].append(ang)
            worst_all = max(worst_all, ang)

    for nm, b in per_mat.items():
        a = sorted(b["ang"])
        med = a[len(a) // 2]
        p95 = a[int(len(a) * 0.95)]
        R[nm] = {"loops": len(a), "median_deg": round(med, 3),
                 "p95_deg": round(p95, 3), "max_deg": round(a[-1], 3),
                 "over_10deg": sum(1 for x in a if x > 10.0),
                 "over_30deg": sum(1 for x in a if x > 30.0)}
        log("%-10s loops=%5d median=%.2f p95=%.2f max=%.2f  >10deg=%d  >30deg=%d" % (
            nm, len(a), med, p95, a[-1], R[nm]["over_10deg"], R[nm]["over_30deg"]))
    R["worst_deg"] = round(worst_all, 3)
    log("worst deviation over the whole mesh = %.2f deg" % worst_all)

    # smooth-shading flags, to know whether the mesh wants smooth at all
    smooth = sum(1 for p in me.polygons if p.use_smooth)
    R["smooth_faces"] = smooth
    R["flat_faces"] = len(me.polygons) - smooth
    log("faces smooth=%d flat=%d" % (smooth, len(me.polygons) - smooth))

    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
