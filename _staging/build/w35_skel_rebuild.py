"""W35 skeleton-rebuild probe (save=False): answer the three questions the live write needs.

Q1  After a reimport, does the MESH's OWN bind pose (`ref_skeleton.final_ref_bone_pose`) carry
    scale 1.0 with cm locals, or is the 100 still there?  (The earlier probe only read the
    SKELETON asset, which a reimport REUSES unchanged -- so it told us nothing about the mesh.)
Q2  If the old skeleton is DELETED first, does the fresh import give all-25 ref-bone scales 1.0?
Q3  What is the fresh skeleton ASSET NAMED -- `GN_Grandpa_Skeleton` (anims keep working with no
    rename) or `<mesh>_Skeleton` (needs a rename)?

Nothing is saved.  The in-process deletion and the reimport are both discarded on exit.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_skel_rebuild.json"
LIVE_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
LIVE_SKEL_PATH = "/Game/GN_Character/GN_Grandpa_Skeleton"
FOLDER = "/Game/GN_Character"
FBX = r"E:\GNight\_staging\w35_live\GN_Grandpa_v43.fbx"

res = {"q1_mesh_bindpose": {}, "q2_after_delete": {}, "q3_assets": {}, "errors": []}


def out(m):
    unreal.log("[W38] " + str(m))
    print("[W38] " + str(m), flush=True)


def note(where, m):
    res["errors"].append("%s: %s" % (where, m))


def pose_table(rs, tag, where):
    """Read an FReferenceSkeleton: bone names + local translation/scale."""
    v = {}
    try:
        infos = rs.get_editor_property("final_ref_bone_info")
        poses = rs.get_editor_property("final_ref_bone_pose")
        names = [str(i.get_editor_property("name")) for i in infos]
        v["bone_count"] = len(names)
        bad, watch, tmax = [], {}, 0.0
        for n, p in zip(names, poses):
            loc = p.translation
            scl = p.scale3d if hasattr(p, "scale3d") else p.scale
            s = max(abs(scl.x), abs(scl.y), abs(scl.z))
            tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
            if abs(s - 1.0) > 0.01:
                bad.append([n, round(s, 4)])
            if n in ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "head"):
                watch[n] = {"t": [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)],
                            "s": [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)]}
        v["bad_scales"] = bad
        v["scales_all_one"] = (len(bad) == 0)
        v["max_abs_translation"] = round(tmax, 3)
        v["watch"] = watch
        v["names_head"] = names[:4]
    except Exception as exc:  # noqa: BLE001
        note(where, "%s: %s" % (type(exc).__name__, exc))
    out("%s -> bones=%s all_one=%s bad=%s tmax=%s" % (
        tag, v.get("bone_count"), v.get("scales_all_one"), v.get("bad_scales"),
        v.get("max_abs_translation")))
    return v


def mesh_bindpose(mesh, tag, where):
    try:
        rs = mesh.get_editor_property("ref_skeleton")
    except Exception as exc:  # noqa: BLE001
        note(where + ".get_ref_skeleton", "%s: %s" % (type(exc).__name__, exc))
        return {}
    return pose_table(rs, tag, where)


def skel_ptr(mesh):
    try:
        sk = mesh.get_editor_property("skeleton")
        return str(sk.get_path_name()) if sk else None
    except Exception as exc:  # noqa: BLE001
        note("skel_ptr", "%s: %s" % (type(exc).__name__, exc))
        return None


def list_skeletons():
    got = {}
    try:
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        flt = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "Skeleton")],
                              package_paths=[FOLDER], recursive_paths=True)
        for d in ar.get_assets(flt):
            got[str(d.package_name) + "." + str(d.asset_name)] = True
    except Exception as exc:  # noqa: BLE001
        note("registry", "%s: %s" % (type(exc).__name__, exc))
    try:
        got.update({str(x.get_path_name()): True
                    for x in unreal.EditorAssetLibrary.list_assets(FOLDER, recursive=True)
                    if str(x).endswith("_Skeleton")})
    except Exception as exc:  # noqa: BLE001
        note("list_assets", "%s: %s" % (type(exc).__name__, exc))
    return sorted(got)


# ---------- Q1: the live mesh's own bind pose, before anything changes ----------
out("=== Q1: live mesh ref_skeleton (bind pose) ===")
mesh = unreal.load_asset(LIVE_MESH)
out("mesh loaded=%s skeleton_ptr=%s" % (mesh is not None, skel_ptr(mesh) if mesh else None))
if mesh is not None:
    res["q1_mesh_bindpose"] = mesh_bindpose(mesh, "Q1 live mesh bindpose", "q1")
out("skeletons before: %s" % (list_skeletons(),))

# ---------- Q2/Q3: delete the old skeleton, reimport, re-measure ----------
out("=== Q2/Q3: delete %s, then reimport (save=False) ===" % LIVE_SKEL_PATH)
try:
    deleted = unreal.EditorAssetLibrary.delete_asset(LIVE_SKEL_PATH)
except Exception as exc:  # noqa: BLE001
    deleted = "EXC %s: %s" % (type(exc).__name__, exc)
    note("delete_asset", str(deleted))
out("delete_asset -> %s" % (deleted,))
res["delete_asset"] = str(deleted)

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
task.set_editor_property("destination_path", FOLDER)
task.set_editor_property("destination_name", "GN_Grandpa_v43")
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

out("=== Q3: assets after import ===")
res["q3_assets"] = list_skeletons()
out("skeletons after: %s" % (res["q3_assets"],))

mesh2 = unreal.load_asset(LIVE_MESH)
out("mesh2 loaded=%s skeleton_ptr=%s" % (mesh2 is not None, skel_ptr(mesh2) if mesh2 else None))
if mesh2 is not None:
    res["q2_after_delete"] = {"skeleton_ptr": skel_ptr(mesh2),
                              "mesh_bindpose": mesh_bindpose(mesh2, "Q2 mesh bindpose", "q2")}
    for cand in sorted(set([p.split(".")[0] for p in res["q3_assets"]])):
        sk = unreal.load_asset(cand + "." + cand.split("/")[-1])
        if sk is not None:
            try:
                res["q2_after_delete"]["skeleton_" + cand.split("/")[-1]] = pose_table(
                    sk.get_editor_property("reference_skeleton"), "Q2 skel " + cand, "q2")
            except Exception as exc:  # noqa: BLE001
                note("q2.skel." + cand, "%s: %s" % (type(exc).__name__, exc))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_SKEL_REBUILD_DONE wrote %s" % OUT)
