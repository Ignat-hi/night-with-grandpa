"""W35 apply-cm36 (DRY): replicate a CONTENT-BROWSER REIMPORT of the live Grandpa mesh from
the cm36 FBX, with save=False, and measure exactly what survives.

The fix, in one line: ORIG carries root refbone scale 100 with METRE-valued local
translations (pelvis t=(0,-0.95,0)); the composed WORLD pose is the same 118.12 cm either
way, but Chaos strips refbone scale to 1 (ChaosClothingSimulationCloth.cpp:1005-1006,
FRigidTransform3) and then reads pelvis 0.95 as 0.95 CM - the 100x pin error. cm36 carries
scale 1 with CM locals (pelvis t=(0,-95,0)), so stripping is a no-op.

Because the composed world poses are IDENTICAL, nothing downstream should need re-authoring:
the cloth pins, the 4 AnimSequences and the PhysicsAsset all live in bone space against the
same world pose. This script proves or refutes that:

  BEFORE / AFTER, all from the LIVE asset:
    * mesh bounds                    (must stay 35.62 / 25.83 / 96.03)
    * which skeleton the mesh points at  (must stay /Game/GN_Character/GN_Grandpa_Skeleton)
    * ref-bone scales                (must go from GN_Endo=100 to all 1.0)
    * mesh_clothing_assets           (must survive)
    * per-section clothing data      (must survive, if readable)

save=False: nothing is written.  Re-run with SAVE=True only after the AFTER block is clean.
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_apply_cm36.json"
LIVE_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
LIVE_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
DEST_PATH = "/Game/GN_Character"
DEST_NAME = "GN_Grandpa_v43"
FBX = r"E:\GNight\_staging\w35_live\GN_Grandpa_v43.fbx"

SAVE = False

res = {"before": {}, "after": {}, "errors": [], "save": SAVE}


def out(m):
    unreal.log("[W37] " + str(m))
    print("[W37] " + str(m), flush=True)


def note(where, m):
    res["errors"].append("%s: %s" % (where, m))


def bounds_of(mesh):
    try:
        b = mesh.get_bounds()
        return {"half": [round(b.box_extent.x, 2), round(b.box_extent.y, 2),
                         round(b.box_extent.z, 2)],
                "origin": [round(b.origin.x, 2), round(b.origin.y, 2),
                           round(b.origin.z, 2)]}
    except Exception as exc:  # noqa: BLE001
        note("bounds", "%s: %s" % (type(exc).__name__, exc))
        return None


def read_cloth(mesh):
    c = {}
    try:
        arr = mesh.get_editor_property("mesh_clothing_assets")
        c["mesh_clothing_assets"] = [str(x.get_path_name()) for x in arr] if arr else []
        c["count"] = len(c["mesh_clothing_assets"])
    except Exception as exc:  # noqa: BLE001
        note("cloth.assets", "%s: %s" % (type(exc).__name__, exc))
    secs = {}
    for meth in ("get_section_clothing_asset", "get_section_cloth_asset"):
        fn = getattr(mesh, meth, None)
        if fn is None:
            continue
        for lod in range(2):
            for sec in range(4):
                try:
                    a = fn(lod, sec)
                    if a is not None:
                        secs["%s:%s:%s" % (meth, lod, sec)] = str(a.get_path_name())
                except Exception:  # noqa: BLE001
                    pass
    c["sections"] = secs
    return c


def read_pose(mesh, where):
    v = {}
    try:
        sk = mesh.get_editor_property("skeleton")
        v["skeleton_ptr"] = str(sk.get_path_name()) if sk else None
    except Exception as exc:  # noqa: BLE001
        note(where + ".skelptr", "%s: %s" % (type(exc).__name__, exc))
    skel = None
    try:
        skel = unreal.load_asset(LIVE_SKEL)
        v["skeleton_loaded"] = skel is not None
    except Exception as exc:  # noqa: BLE001
        note(where + ".skelload", "%s: %s" % (type(exc).__name__, exc))
    if skel is not None:
        try:
            rp = skel.get_reference_pose()
            names = [str(x) for x in rp.get_bone_names()]
            v["bone_count"] = len(names)
            bad, watch, tmax = [], {}, 0.0
            for bn in names:
                t = rp.get_ref_bone_pose(bn)
                loc = t.translation
                scl = t.scale3d if hasattr(t, "scale3d") else t.scale
                s = max(abs(scl.x), abs(scl.y), abs(scl.z))
                tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
                if abs(s - 1.0) > 0.01:
                    bad.append((str(bn), round(s, 4)))
                if str(bn) in ("GN_Endo", "root", "pelvis", "spine_01", "spine_02"):
                    watch[str(bn)] = {"t": (round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)),
                                      "s": (round(scl.x, 4), round(scl.y, 4), round(scl.z, 4))}
            v["bad_scales"] = bad
            v["max_abs_translation"] = round(tmax, 3)
            v["watch"] = watch
            v["scales_all_one"] = (len(bad) == 0)
        except Exception as exc:  # noqa: BLE001
            note(where + ".refpose", "%s: %s" % (type(exc).__name__, exc))
    # the mesh's OWN ref skeleton, which is what the importer writes
    for meth in ("get_ref_skeleton_bone_names", "get_reference_pose"):
        if hasattr(mesh, meth):
            try:
                v["mesh_" + meth] = "available"
            except Exception:  # noqa: BLE001
                pass
    return v


def snapshot(where):
    s = {}
    mesh = unreal.load_asset(LIVE_MESH)
    s["mesh_loaded"] = mesh is not None
    if mesh is not None:
        s["bounds"] = bounds_of(mesh)
        s.update(read_pose(mesh, where))
        s["cloth"] = read_cloth(mesh)
    return s


out("=== BEFORE (live asset as shipped) ===")
res["before"] = snapshot("before")
out(json.dumps(res["before"], indent=1, default=str))

# --- the reimport, replicating Content Browser -> Reimport ---
ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
smi = ui.get_editor_property("skeletal_mesh_import_data")
for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
    try:
        smi.set_editor_property(prop, val)
    except Exception as exc:  # noqa: BLE001
        note("smi." + prop, "%s: %s" % (type(exc).__name__, exc))

task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST_PATH)
task.set_editor_property("destination_name", DEST_NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", SAVE)
task.set_editor_property("options", ui)
out("=== REIMPORT %s -> %s/%s (save=%s) ===" % (FBX, DEST_PATH, DEST_NAME, SAVE))
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

out("=== AFTER ===")
res["after"] = snapshot("after")
out(json.dumps(res["after"], indent=1, default=str))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)

b, a = res["before"], res["after"]
out("VERDICT")
out("  refpose_scale100_before=%s  scales_all_one_after=%s" % (
    b.get("bad_scales") == [] or b.get("bad_scales"), a.get("scales_all_one")))
out("  skeleton_ptr_before=%s after=%s" % (b.get("skeleton_ptr"), a.get("skeleton_ptr")))
out("  bounds_after=%s" % (a.get("bounds"),))
out("  cloth_before=%s after=%s" % (b.get("cloth", {}).get("count"),
                                    a.get("cloth", {}).get("count")))
out("  cloth_sections_after=%s" % (a.get("cloth", {}).get("sections"),))
out("errors=%s" % (res["errors"],))
out("W35_APPLY_CM36_DONE wrote %s" % OUT)
