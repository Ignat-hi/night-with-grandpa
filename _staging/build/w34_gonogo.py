"""W34 go/no-go reads on the repaired file: temp import (save=False), then
mesh extents + counts + skeleton bone names/order vs the live 25-bone set.
Decides live replacement readiness. Nothing persists."""
import json
import sys

import unreal

FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_GO_v43"
OUT = r"E:\GNight\_staging\w34_gonogo.json"

LIVE_BONES = ["GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03",
              "neck", "head", "jaw", "clavicle_L", "upperarm_L", "forearm_L",
              "hand_L", "fingers_L", "clavicle_R", "upperarm_R", "forearm_R",
              "hand_R", "fingers_R", "thigh_L", "shin_L", "foot_L", "thigh_R",
              "shin_R", "foot_R"]


def out(m):
    unreal.log("[W34] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"checks": {}, "errors": []}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)

task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
mesh = skel = None
skel_cands = []
for p in listed:
    if p.endswith(NAME) and "Skeleton" not in p:
        mesh = ead.load_asset(p)
    if "Skeleton" in p:
        skel_cands.append(p)
out("skel candidates: %s" % skel_cands)
for p in skel_cands:
    if p.endswith(NAME + "_Skeleton"):
        skel = ead.load_asset(p)
        break
if skel is None and skel_cands:
    skel = ead.load_asset(skel_cands[0])
    out("fell back to first skeleton candidate")
if mesh is None or skel is None:
    res["errors"].append("mesh=%s skel=%s" % (mesh is not None, skel is not None))
else:
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    res["checks"]["bone_count"] = len(names)
    res["checks"]["names_match_live"] = (names == LIVE_BONES)
    out("bones=%d names_match_live=%s" % (len(names), names == LIVE_BONES))
    if names != LIVE_BONES:
        res["checks"]["name_diff"] = [n for n in names if n not in LIVE_BONES]
    # scales + translations over all bones
    bad_scale = []
    tmax = 0.0
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            loc = t.translation
            scl = t.scale3d if hasattr(t, "scale3d") else t.scale
            s = max(scl.x, scl.y, scl.z)
            tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
            if abs(s - 1.0) > 0.01:
                bad_scale.append((bn, round(s, 3)))
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s: %s" % (bn, type(exc).__name__))
    res["checks"]["bad_scales"] = bad_scale
    res["checks"]["max_abs_translation"] = round(tmax, 2)
    out("bad_scales=%s tmax=%s" % (bad_scale, round(tmax, 2)))
    # mesh extents + counts
    try:
        b = mesh.get_bounds()
        e = b.box_extent
        res["checks"]["mesh_extent"] = (round(e.x, 1), round(e.y, 1), round(e.z, 1))
        res["checks"]["mesh_origin"] = (round(b.origin.x, 1), round(b.origin.y, 1),
                                        round(b.origin.z, 1))
        out("mesh extent=%s origin=%s" % (res["checks"]["mesh_extent"],
                                          res["checks"]["mesh_origin"]))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("bounds: %s" % type(exc).__name__)
    # CONTROL: same API on the live mesh. If both read absurd, the API lies;
    # if only temp is absurd, the temp mesh is wrong.
    try:
        live = unreal.load_asset("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
        lb = live.get_bounds()
        le = lb.box_extent
        res["checks"]["live_extent"] = (round(le.x, 1), round(le.y, 1), round(le.z, 1))
        res["checks"]["live_origin"] = (round(lb.origin.x, 1), round(lb.origin.y, 1),
                                        round(lb.origin.z, 1))
        out("LIVE extent=%s origin=%s" % (res["checks"]["live_extent"],
                                          res["checks"]["live_origin"]))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("live bounds: %s" % type(exc).__name__)
    for attr in ("get_num_vertices", "get_num_triangles", "get_vertex_count",
                 "get_triangle_count", "get_lod_num"):
        try:
            fn = getattr(mesh, attr)
            res["checks"][attr] = fn() if callable(fn) else fn
        except Exception:
            pass
    out("counts: %s" % {k: v for k, v in res["checks"].items() if "num" in k or "count" in k or "lod" in k})

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
