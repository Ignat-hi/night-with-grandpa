"""W35 probe12: dry-run the exact live sequence on temp analogues, to settle the two
adoption questions probe11 left open.

Measured so far:
  rename_asset works iff the destination path is free (probe10 Q1/Q2)
  delete_asset frees even a REFERENCED asset's path and its disk .uasset (probe11 P1/P3)
  rename carries the SAME UObject, so every hard reference follows the path change
      (probe11 P2: mesh + all 4 anims re-read the new skeleton path)
  AnimSequence.skeleton / SkeletalMesh.skeleton are READ-ONLY; CA_GN_Cloak.skeleton is writable
  a re-import with replace_existing=True ADOPTS the existing object (probe11 P4) and does NOT
      recreate an asset that was deleted beforehand (P4: the deleted Walk anim stayed gone)

The live sequence is:
  delete the 4 old anims  ->  delete the old skeleton  ->  import cm36/cmanim2 with
  dest=GN_Grandpa_v43, mesh=True, anims=True  ->  rename <dest>_Skeleton onto GN_Grandpa_Skeleton
  ->  rename the 4 new anims onto GN_Grandpa_Anim_*  ->  repoint CA_GN_Cloak

Two facts decide whether that works, and neither is measured yet:
  T3 after the skeleton is deleted, does a re-import of the SAME dest REBIND the (adopted) mesh
     to the skeleton it creates, or does the mesh keep a dangling pointer?
  T4 after the anims are deleted, does a re-import CREATE them fresh (bound to the new
     skeleton), or does it skip paths that are already gone?
If T3 rebinds and T4 creates, the sequence needs no mesh replacement and the cloth binding stays.

Temp only (/Game/TempW35n), save=False.  No live asset touched, nothing written to disk.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe12.json"
T = "/Game/TempW35n"
B = r"E:\GNight\_staging\blender\out"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
SUF = ("Idle", "Walk", "Charge", "Grab")

res = {"t": {}, "errors": []}


def out(m):
    unreal.log("[W43] " + str(m))
    print("[W43] " + str(m), flush=True)


def note(k, m):
    res["errors"].append("%s: %s" % (k, m))


def imp(fbx, dest):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            note("smi." + prop, type(exc).__name__)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", T)
    t.set_editor_property("destination_name", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])


def ptr(o):
    try:
        return str(o.get_path_name()) if o is not None else None
    except Exception as exc:  # noqa: BLE001
        note("ptr", type(exc).__name__)
        return None


def skel_of(pkg):
    o = unreal.load_asset(pkg)
    if o is None:
        return "NOT_LOADED"
    try:
        return ptr(o.get_editor_property("skeleton"))
    except Exception as exc:  # noqa: BLE001
        return "EXC " + type(exc).__name__


def anim_paths(dest):
    return [T + "/" + dest + "GN_Endo_GN_" + s for s in SUF]


def frame0_scales(pkg):
    a = unreal.load_asset(pkg)
    if a is None:
        return None
    try:
        pose = a.get_anim_pose_at_frame(0, unreal.AnimPoseEvaluationOptions())
        mx = 0.0
        for bn in [str(x) for x in pose.get_bone_names()]:
            try:
                t = pose.get_ref_bone_pose(bn)
                s = t.scale3d if hasattr(t, "scale3d") else t.scale
                mx = max(mx, abs(s.x), abs(s.y), abs(s.z))
            except Exception:  # noqa: BLE001
                pass
        return round(mx, 6)
    except Exception as exc:  # noqa: BLE001
        note("frame0." + pkg.rsplit("/", 1)[-1], type(exc).__name__)
        return "EXC"


ead = unreal.EditorAssetLibrary
DEST = "A12"
MESH = T + "/" + DEST
SKEL = T + "/" + DEST + "_Skeleton"
ANIMS = anim_paths(DEST)

# ---- build the analogue with the REAL converter file ---------------------------------
out("--- build %s (cmanim2, mesh+anims)" % DEST)
imp(CMANIM2, DEST)
res["t"]["T0_initial"] = {
    "mesh": bool(ead.does_asset_exist(MESH)),
    "skel": bool(ead.does_asset_exist(SKEL)),
    "anims": [bool(ead.does_asset_exist(a)) for a in ANIMS],
    "mesh_skel": skel_of(MESH),
    "anim_skels": [skel_of(a) for a in ANIMS],
    "anim_frame0_maxscale": [frame0_scales(a) for a in ANIMS],
}
out("   exists mesh=%s skel=%s anims=%s" % (
    res["t"]["T0_initial"]["mesh"], res["t"]["T0_initial"]["skel"],
    res["t"]["T0_initial"]["anims"]))
out("   mesh.skel=%s" % res["t"]["T0_initial"]["mesh_skel"])
out("   anim frame0 max scale (converted, want 1.0): %s"
    % res["t"]["T0_initial"]["anim_frame0_maxscale"])

old_mesh = unreal.load_asset(MESH)

# ---- T2: delete the skeleton only -----------------------------------------------------
out("--- T2 delete the skeleton %s (mesh holds a read-only ptr to it)" % SKEL)
try:
    r = ead.delete_asset(SKEL)
except Exception as exc:  # noqa: BLE001
    note("T2", "%s: %s" % (type(exc).__name__, exc))
    r = "EXC"
res["t"]["T2_delete_skel"] = {"ret": str(r), "exists": bool(ead.does_asset_exist(SKEL)),
                              "mesh_skel_after": skel_of(MESH)}
out("   ret=%s exists=%s mesh.skel_now=%s" % (
    r, res["t"]["T2_delete_skel"]["exists"], res["t"]["T2_delete_skel"]["mesh_skel_after"]))

# ---- T3: re-import the same dest; does the adopted mesh rebind? ------------------------
out("--- T3 re-import %s, mesh+anims  (mesh should be adopted; skeleton rebuilt)" % DEST)
imp(CMANIM2, DEST)
res["t"]["T3_reimport"] = {
    "mesh_old_handle_valid": bool(unreal.SystemLibrary.is_valid(old_mesh)) if old_mesh else None,
    "mesh_path": ptr(unreal.load_asset(MESH)),
    "skel_exists": bool(ead.does_asset_exist(SKEL)),
    "mesh_skel_after": skel_of(MESH),
    "anims_exist": [bool(ead.does_asset_exist(a)) for a in ANIMS],
    "anim_skels_after": [skel_of(a) for a in ANIMS],
}
out("   mesh old_handle_valid=%s skel_exists=%s" % (
    res["t"]["T3_reimport"]["mesh_old_handle_valid"], res["t"]["T3_reimport"]["skel_exists"]))
out("   mesh.skel_now=%s  (want %s)" % (res["t"]["T3_reimport"]["mesh_skel_after"], SKEL))
out("   anims_exist=%s anim_skels=%s" % (res["t"]["T3_reimport"]["anims_exist"],
                                         res["t"]["T3_reimport"]["anim_skels_after"]))

# ---- T4: delete the 4 anims, re-import again; are they CREATED fresh? ------------------
out("--- T4 delete the 4 anims, then re-import (does the importer recreate deleted paths?)")
for a in ANIMS:
    try:
        ead.delete_asset(a)
    except Exception as exc:  # noqa: BLE001
        note("T4.del", "%s: %s" % (type(exc).__name__, exc))
res["t"]["T4_after_delete"] = {"anims_exist": [bool(ead.does_asset_exist(a)) for a in ANIMS]}
imp(CMANIM2, DEST)
res["t"]["T4_reimport"] = {
    "anims_exist": [bool(ead.does_asset_exist(a)) for a in ANIMS],
    "anim_skels": [skel_of(a) for a in ANIMS],
    "anim_frame0_maxscale": [frame0_scales(a) for a in ANIMS],
}
out("   after delete: %s" % res["t"]["T4_after_delete"]["anims_exist"])
out("   after re-import: exist=%s" % res["t"]["T4_reimport"]["anims_exist"])
out("   anim_skels=%s" % res["t"]["T4_reimport"]["anim_skels"])
out("   anim frame0 max scale (want 1.0): %s" % res["t"]["T4_reimport"]["anim_frame0_maxscale"])

# ---- T5: rename the skeleton and see dependents follow ---------------------------------
FINAL_SKEL = T + "/A12_Final_Skeleton"
out("--- T5 rename %s -> %s" % (SKEL, FINAL_SKEL))
try:
    r5 = ead.rename_asset(SKEL, FINAL_SKEL)
except Exception as exc:  # noqa: BLE001
    note("T5", "%s: %s" % (type(exc).__name__, exc))
    r5 = "EXC"
res["t"]["T5_rename"] = {
    "ret": str(r5), "src_exists": bool(ead.does_asset_exist(SKEL)),
    "dst_exists": bool(ead.does_asset_exist(FINAL_SKEL)),
    "mesh_skel_after": skel_of(MESH),
    "anim_skels_after": [skel_of(a) for a in ANIMS],
}
out("   ret=%s src=%s dst=%s" % (r5, res["t"]["T5_rename"]["src_exists"],
                                 res["t"]["T5_rename"]["dst_exists"]))
out("   mesh.skel_now=%s" % res["t"]["T5_rename"]["mesh_skel_after"])
out("   anim_skels_now=%s" % res["t"]["T5_rename"]["anim_skels_after"])

res["gates"] = {
    "G_anim_frame0_scales_one": all(
        isinstance(x, float) and abs(x - 1.0) <= 0.01
        for x in res["t"]["T0_initial"]["anim_frame0_maxscale"]),
    "T3_mesh_rebound_to_rebuilt_skeleton": (res["t"]["T3_reimport"]["mesh_skel_after"] == SKEL),
    "T3_anims_created_and_bound": all(
        e and s == SKEL for e, s in zip(res["t"]["T3_reimport"]["anims_exist"],
                                        res["t"]["T3_reimport"]["anim_skels_after"])),
    "T4_anims_recreated": all(res["t"]["T4_reimport"]["anims_exist"]),
    "T5_dependents_follow": (res["t"]["T5_rename"]["mesh_skel_after"] == FINAL_SKEL
                             and all(s == FINAL_SKEL
                                     for s in res["t"]["T5_rename"]["anim_skels_after"])),
}
out("GATES %s" % json.dumps(res["gates"], default=str))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35N_DONE wrote %s" % OUT)
