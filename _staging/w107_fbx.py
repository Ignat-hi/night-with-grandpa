"""w107_fbx.py -- ask the SOURCE file what it actually contains.

WHY THIS EXISTS, in one line of evidence: w106 rendered Grandpa at bind pose and at his animated
pose and the two frames differ by 61 pixels out of 1 315 412. The shatter is therefore in the
mesh, not in the animation -- and that leaves exactly two possibilities, which have opposite
fixes:

  * the FBX is a coherent humanoid and the Unreal import is what tears it apart, in which case a
    reimport at the right units fixes it and no art work is needed;
  * the FBX is already a cloud of loose plates, in which case no import setting can help and the
    geometry has to be authored.

This script answers that by measuring the file itself in Blender, headless:

  * per-OBJECT dimensions and world bounds -- is the whole thing 3.25 m tall?
  * per-MATERIAL vertex bounds -- is the cloak (GN_Cloth) larger than the body (GN_Metal), which
    would explain a cloak that towers over a small figure?
  * connected-component ("island") count of the body mesh -- 1 island means a surface, hundreds
    mean a pile of plates;
  * per-vertex skin-weight sums -- unweighted or zero-weight vertices are the classic cause of
    geometry that flies off a skeleton, and they are invisible from a render.

Writes JSON to _staging/w107_fbx.json. Reads nothing, changes nothing.
"""

import bpy
import json
import math
import os
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/_staging/w107_fbx.json"

R = {"fbx": FBX, "blender": bpy.app.version_string, "errors": [], "objects": [],
     "materials": [], "islands": {}, "weights": {}, "armature": {}}


def L(m):
    print("[W107] " + str(m))


def bounds_of(coords):
    if not coords:
        return None
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    zs = [c[2] for c in coords]
    return {"min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            "size": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3),
                     round(max(zs) - min(zs), 3)]}


# ------------------------------------------------------------------ import
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
except Exception as e:
    R["errors"].append("factory reset: %s" % e)

try:
    bpy.ops.import_scene.fbx(filepath=FBX)
    L("imported %s" % FBX)
except Exception as e:
    R["errors"].append("import: %s" % e)
    L("IMPORT FAILED %s" % e)

scene = bpy.context.scene
R["unit_scale"] = scene.unit_settings.scale_length

# ------------------------------------------------------------------ objects
for ob in bpy.data.objects:
    info = {"name": ob.name, "type": ob.type,
            "scale": [round(v, 5) for v in ob.scale],
            "loc": [round(v, 3) for v in ob.location]}
    if ob.type == "MESH":
        me = ob.data
        info["verts"] = len(me.vertices)
        info["polys"] = len(me.polygons)
        info["materials"] = [m.name if m else None for m in me.materials]
        # world-space bounds (the imported object's own transform included)
        coords = [list(ob.matrix_world @ v.co) for v in me.vertices]
        info["world_bounds"] = bounds_of(coords)
        R.setdefault("_mesh_data", {})[ob.name] = {
            "coords": coords,
            "poly_material": [p.material_index for p in me.polygons],
        }
    if ob.type == "ARMATURE":
        info["bones"] = len(ob.data.bones)
    R["objects"].append(info)

# ------------------------------------------------------------------ per-material bounds
# The question this answers: is GN_Cloth bigger than GN_Metal? A cloak that towers over the body
# is a cloak that reads as a spike.
for name, data in (R.get("_mesh_data") or {}).items():
    coords = data["coords"]
    mats = []
    for ob in bpy.data.objects:
        if ob.name == name and ob.type == "MESH":
            mats = [m.name if m else "None" for m in ob.data.materials]
    per = {}
    seen = {}
    vmats = {}
    # map polygon -> vertices -> material, so per-material vertex sets are by polygon
    for ob in bpy.data.objects:
        if ob.name != name or ob.type != "MESH":
            continue
        me = ob.data
        for p in me.polygons:
            mi = p.material_index
            vmats.setdefault(mi, set()).update(p.vertices)
    for mi, vids in vmats.items():
        cs = [coords[i] for i in vids if i < len(coords)]
        per[str(mi)] = {"material": mats[mi] if mi < len(mats) else "?",
                        "verts": len(vids), "bounds": bounds_of(cs)}
    R["materials"].append({"mesh": name, "sections": per})

# ------------------------------------------------------------------ islands + weights (largest mesh)
big = None
for ob in bpy.data.objects:
    if ob.type == "MESH":
        if big is None or len(ob.data.vertices) > len(big.data.vertices):
            big = ob

if big is not None:
    me = big.data
    L("largest mesh: %s verts=%d polys=%d" % (big.name, len(me.vertices), len(me.polygons)))

    # connected components, via union-find over polygon edges
    try:
        parent = list(range(len(me.vertices)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        for e in me.edges:
            union(e.vertices[0], e.vertices[1])
        comp = {}
        for v in range(len(me.vertices)):
            comp.setdefault(find(v), 0)
            comp[find(v)] += 1
        sizes = sorted(comp.values(), reverse=True)
        R["islands"] = {"count": len(comp), "largest": sizes[:12],
                        "verts": len(me.vertices),
                        "loose_verts_singletons": sum(1 for s in sizes if s <= 3)}
        L("islands: %d  top sizes %s" % (len(comp), sizes[:8]))
    except Exception as e:
        R["errors"].append("islands: %s" % e)

    # skin weights
    try:
        groups = {g.index: g.name for g in big.vertex_groups}
        R["weights"]["groups"] = sorted(groups.values())
        zero, partial, full = 0, 0, 0
        sums = []
        for v in me.vertices:
            s = sum(g.weight for g in v.groups)
            sums.append(s)
            if s <= 1e-6:
                zero += 1
            elif s < 0.999:
                partial += 1
            else:
                full += 1
        sums.sort()
        R["weights"]["verts"] = len(me.vertices)
        R["weights"]["zero_weight"] = zero
        R["weights"]["partial_weight"] = partial
        R["weights"]["full_weight"] = full
        R["weights"]["sum_min"] = round(sums[0], 4) if sums else None
        R["weights"]["sum_p50"] = round(sums[len(sums) // 2], 4) if sums else None
        R["weights"]["sum_max"] = round(sums[-1], 4) if sums else None
        L("weights: zero=%d partial=%d full=%d" % (zero, partial, full))
    except Exception as e:
        R["errors"].append("weights: %s" % e)

# ------------------------------------------------------------------ armature extent
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        bs = ob.data.bones
        pts = []
        for b in bs:
            pts.append(list(ob.matrix_world @ b.head_local))
            pts.append(list(ob.matrix_world @ b.tail_local))
        R["armature"] = {"object": ob.name, "bones": len(bs),
                         "bounds": bounds_of(pts),
                         "names": [b.name for b in bs][:40]}
        # root -> head distance, the number the PIE probe measured as 155.05 cm
        by = {b.name: b for b in bs}
        for cand in ("head", "Head"):
            if cand in by:
                root = None
                for rn in ("root", "Root"):
                    if rn in by:
                        root = by[rn]
                        break
                if root is not None:
                    R["armature"]["root_to_head"] = round(
                        (ob.matrix_world @ by[cand].head_local).z -
                        (ob.matrix_world @ root.head_local).z, 3)
        L("armature: %s" % json.dumps({k: v for k, v in R["armature"].items()
                                       if k != "names"}))

R.pop("_mesh_data", None)

try:
    with open(OUT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
    L("wrote %s" % OUT)
except Exception as e:
    L("WRITE FAILED %s" % e)
