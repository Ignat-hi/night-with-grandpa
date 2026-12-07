"""w289_probe.py -- read-only census of the two files a v4 import has to reconcile.

WHY. Putting the reshaped garment into the shipped mesh means rebuilding
Art/GN_Grandpa_v43.fbx: delete the old GN_Cloth geometry, append GN_Cloth_Source from the v4
candidate, join, export. Every one of those steps can fail silently in a way that only shows up
three steps later (a lost vertex group -> the cloth hangs off the origin; a reordered material
slot -> the garment renders as metal). So measure both sides first, and change nothing.

Writes _staging/w289_probe.json. Opens no file for writing.

Run: blender -b -P w289_probe.py
"""

import json

import bpy

V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w289_probe.json"

R = {"errors": [], "v4": {}, "fbx": {}}


def L(m):
    print("[w289] " + str(m))


def islands(me):
    """Connected components over the edge graph, by union-find. Returns [(nverts, zmin, zmax)]."""
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[b] = a
    groups = {}
    for v in me.vertices:
        groups.setdefault(find(v.index), []).append(v.index)
    out = []
    for _, idx in groups.items():
        zs = [me.vertices[i].co.z for i in idx]
        out.append({"verts": len(idx), "z_min": round(min(zs), 3), "z_max": round(max(zs), 3)})
    out.sort(key=lambda d: -d["verts"])
    return out


def census_object(o):
    me = o.data
    d = {"name": o.name, "type": o.type, "verts": len(me.vertices), "polys": len(me.polygons),
         "edges": len(me.edges), "loc": [round(c, 4) for c in o.location],
         "scale": [round(c, 6) for c in o.scale],
         "rot_euler_deg": [round(c * 57.29577951308232, 3) for c in o.rotation_euler],
         "parent": o.parent.name if o.parent else None}
    d["materials"] = [m.name if m else None for m in me.materials]
    per_slot = {}
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials[p.material_index] else "<none>"
        per_slot[nm] = per_slot.get(nm, 0) + 1
    d["faces_per_slot"] = per_slot
    d["modifiers"] = [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None)
                      for m in o.modifiers]
    d["vertex_groups"] = len(o.vertex_groups)
    d["group_names_sample"] = sorted(g.name for g in o.vertex_groups)[:30]
    d["uv_layers"] = [u.name for u in me.uv_layers]
    # weights: how many verts carry at least one non-zero group
    unweighted = 0
    worst = 0.0
    for v in me.vertices:
        s = sum(g.weight for g in v.groups)
        if s <= 1e-6:
            unweighted += 1
        worst = max(worst, abs(s - 1.0))
    d["verts_without_weights"] = unweighted
    d["worst_weight_sum_deviation"] = round(worst, 5)
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    d["bounds"] = {"x": [round(min(xs), 3), round(max(xs), 3)],
                   "y": [round(min(ys), 3), round(max(ys), 3)],
                   "z": [round(min(zs), 3), round(max(zs), 3)]}
    d["islands"] = islands(me)[:6]
    d["island_count"] = len(islands(me))
    d["has_custom_normals"] = bool(getattr(me, "has_custom_normals", False))
    d["shade_smooth_faces"] = sum(1 for p in me.polygons if p.use_smooth)
    return d


# ------------------------------------------------------------------ 1. the v4 candidate
try:
    bpy.ops.wm.open_mainfile(filepath=V4)
    sc = bpy.context.scene
    R["v4"]["objects"] = [(o.name, o.type) for o in sc.objects]
    R["v4"]["actions"] = sorted(a.name for a in bpy.data.actions)
    for nm in ("GN_Cloth_Source", "GN_Grandpa", "GN_Endo"):
        o = bpy.data.objects.get(nm)
        if o is None:
            R["v4"][nm] = {"missing": True}
            continue
        if o.type == "MESH":
            R["v4"][nm] = census_object(o)
        else:
            R["v4"][nm] = {"name": o.name, "type": o.type,
                           "bones": len(o.data.bones) if o.type == "ARMATURE" else None}
        L("v4 %s -> %s" % (nm, "MESH" if o.type == "MESH" else o.type))
except Exception:
    import traceback
    R["errors"].append("v4: " + traceback.format_exc()[-600:])

# ------------------------------------------------------------------ 2. the shipped FBX
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    sc = bpy.context.scene
    R["fbx"]["objects"] = [(o.name, o.type) for o in sc.objects]
    R["fbx"]["actions"] = sorted(a.name for a in bpy.data.actions)
    R["fbx"]["scene_unit_scale"] = round(sc.unit_settings.scale_length, 6)
    for o in sc.objects:
        if o.type == "MESH":
            R["fbx"].setdefault("meshes", {})[o.name] = census_object(o)
        elif o.type == "ARMATURE":
            R["fbx"].setdefault("armatures", {})[o.name] = {
                "bones": len(o.data.bones), "scale": [round(c, 6) for c in o.scale]}
    L("fbx objects=%s" % (R["fbx"].get("objects"),))
except Exception:
    import traceback
    R["errors"].append("fbx: " + traceback.format_exc()[-600:])

with open(REPORT, "w") as fh:
    json.dump(R, fh, indent=1, default=str)
L("DONE errors=%d -> %s" % (len(R["errors"]), REPORT))
for e in R["errors"]:
    L("  ERROR " + e)
