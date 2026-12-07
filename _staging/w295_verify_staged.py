"""w295_verify_staged.py -- does the staged FBX survive a round trip, and is the garment mirrored?

WHY, and it is the w167 lesson. Rhys re-imported a garment once and the sheet came back REFLECTED
through Y. Every lever after that was inert because the cloth field described a garment that was not
where the garment was, and it survived a whole lane of "it looks right" because nobody measured a
reflection. The instrument that finally caught it is nearest-neighbour: fit mean/max against the
surface as-is versus against its own Y-mirror.

This runs that instrument at the Blender boundary, before anything is promoted and long before a
cloth asset is authored:

  * STAGED vs V4 garment  -- nn identity must be ~0 cm (the export kept the geometry), and
    nn_mirrorY must be LARGE (it is not a reflection).
  * STAGED vs SHIPPED     -- the BODY must be untouched: nn identity over non-cloth vertices ~0 cm.

A small identity and a large mirror is pass. A small mirror and a large identity is the w167 defect
wearing a new hat, and it must stop here rather than inside a solver.

Also counts what a reimport needs: armature, bones, actions, groups, UV layers, custom normals.

Read-only. Writes _staging/w295_verify.json.

Run: blender -b -P w295_verify_staged.py
"""

import json
import math

import bpy
from mathutils import Vector, kdtree

STAGED = r"E:/GNight/_staging/w294_v43_v4.fbx"
SHIPPED = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
REPORT = r"E:/GNight/_staging/w295_verify.json"
CLOTH_MAT = "GN_Cloth"
GARMENT = "GN_Cloth_Source"

R = {"errors": [], "gates": {}, "nn": {}}


def L(m):
    print("[w295] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


def load_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    o = meshes[0]
    me = o.data
    M = o.matrix_world
    cloth_idx, body_idx = [], []
    cloth_mat_i = None
    for i, m in enumerate(me.materials):
        if m is not None and m.name == CLOTH_MAT:
            cloth_mat_i = i
    for p in me.polygons:
        tgt = cloth_idx if p.material_index == cloth_mat_i else body_idx
        for v in p.vertices:
            tgt.append(v)
    info = {
        "object": o.name, "verts": len(me.vertices), "polys": len(me.polygons),
        "materials": [m.name if m else None for m in me.materials],
        "groups": len(o.vertex_groups), "uv_layers": [u.name for u in me.uv_layers],
        "armatures": [a.name for a in arms],
        "bones": len(arms[0].data.bones) if arms else 0,
        "actions": sorted(a.name for a in bpy.data.actions),
        "custom_normals": bool(getattr(me, "has_custom_normals", False)),
        "smooth_faces": sum(1 for p in me.polygons if p.use_smooth),
        "cloth_verts": len(set(cloth_idx)), "body_verts": len(set(body_idx)),
    }
    world = [M @ v.co for v in me.vertices]
    info["z_cm"] = [round(min(p.z for p in world) * 100, 2), round(max(p.z for p in world) * 100, 2)]
    cloth_pts = [world[i] for i in sorted(set(cloth_idx))]
    body_pts = [world[i] for i in sorted(set(body_idx))]
    return info, cloth_pts, body_pts


def nn_stats(src, dst, mirror_y=False):
    """For each point in src, distance to the nearest point in dst. Per cent and max, in cm."""
    kd = kdtree.KDTree(len(dst))
    for i, p in enumerate(dst):
        kd.insert(Vector((p.x, -p.y, p.z)) if mirror_y else p, i)
    kd.balance()
    ds = []
    for p in src:
        _, _, d = kd.find(p)
        ds.append(d)
    ds.sort()
    n = len(ds)
    return {"n": n,
            "mean_cm": round(100 * sum(ds) / n, 4),
            "p90_cm": round(100 * ds[int(n * 0.9)], 4),
            "max_cm": round(100 * ds[-1], 4)}


try:
    staged_info, staged_cloth, staged_body = load_fbx(STAGED)
    R["staged"] = staged_info
    L("STAGED %s" % json.dumps({k: staged_info[k] for k in
                                ("verts", "polys", "materials", "groups", "uv_layers", "bones",
                                 "actions", "z_cm", "custom_normals", "smooth_faces")}))
    shipped_info, shipped_cloth, shipped_body = load_fbx(SHIPPED)
    R["shipped"] = shipped_info
    L("SHIPPED %s" % json.dumps({k: shipped_info[k] for k in
                                 ("verts", "polys", "materials", "groups", "uv_layers", "bones",
                                  "actions", "z_cm")}))

    bpy.ops.wm.open_mainfile(filepath=V4)
    g = bpy.data.objects[GARMENT]
    G = g.matrix_world
    v4_cloth = [G @ v.co for v in g.data.vertices]
    R["v4_cloth_verts"] = len(v4_cloth)

    R["nn"]["staged_cloth_vs_v4"] = nn_stats(staged_cloth, v4_cloth)
    R["nn"]["staged_cloth_vs_v4_mirrorY"] = nn_stats(staged_cloth, v4_cloth, mirror_y=True)
    R["nn"]["staged_body_vs_shipped_body"] = nn_stats(staged_body, shipped_body)
    R["nn"]["v4_cloth_vs_shipped_cloth"] = nn_stats(v4_cloth, shipped_cloth)
    for k, v in R["nn"].items():
        L("%-34s mean=%8.4f p90=%8.4f max=%8.4f cm" % (k, v["mean_cm"], v["p90_cm"], v["max_cm"]))

    ident = R["nn"]["staged_cloth_vs_v4"]
    mir = R["nn"]["staged_cloth_vs_v4_mirrorY"]
    body = R["nn"]["staged_body_vs_shipped_body"]
    R["gates"]["garment_identity_under_1mm"] = ident["max_cm"] < 0.1
    R["gates"]["garment_is_not_a_mirror"] = mir["mean_cm"] > 10 * max(ident["mean_cm"], 0.001)
    R["gates"]["body_untouched_under_1mm"] = body["max_cm"] < 0.1
    R["gates"]["verts_match_expectation"] = staged_info["verts"] == 26273
    R["gates"]["polys_match_expectation"] = staged_info["polys"] == 41166
    R["gates"]["three_materials_in_order"] = staged_info["materials"] == ["GN_Face", "GN_Metal", "GN_Cloth"]
    R["gates"]["four_actions"] = len(staged_info["actions"]) == 4
    R["gates"]["single_uv"] = staged_info["uv_layers"] == ["UVMap"]
    R["gates"]["bones_24"] = staged_info["bones"] == 24
    R["gates"]["all_smooth"] = staged_info["smooth_faces"] == staged_info["polys"]
    R["gates"]["height_in_range"] = 170 <= (staged_info["z_cm"][1] - staged_info["z_cm"][0]) <= 205
    R["blocking"] = [k for k, v in R["gates"].items() if v is not True]
    L("GATES blocking=%s" % (R["blocking"],))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-1600:])
    L("ERROR " + R["errors"][-1])

save()
L("DONE errors=%d" % len(R["errors"]))
