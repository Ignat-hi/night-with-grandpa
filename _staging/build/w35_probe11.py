"""W35 probe11: the two primitives the live apply now depends on, both on referenced assets.

probe10 measured: rename works iff the destination path is free; delete frees an UNREFERENCED
saved asset's path and its .uasset on disk; AnimSequence.skeleton and SkeletalMesh.skeleton are
READ-ONLY; CA_GN_Cloak.skeleton is WRITABLE.

Because mesh.skeleton and anim.skeleton cannot be repointed, the good skeleton must be reached
through a rename of the SAME UObject (a rename preserves object identity, so a hard reference
survives the path change) or in place.  That gives two questions:

P1 delete_asset on an asset that IS referenced by another asset (mesh -> its own skeleton -- the
   exact shape of live GN_Grandpa_v43 -> GN_Grandpa_Skeleton) -> does it return True, and does
   the path really free up (does_asset_exist False)?
P2 if yes: rename a DIFFERENT skeleton onto the freed path -> does it work, and do the
   dependent assets (the anims and the mesh that referenced the moved object) FOLLOW the
   object to its new path?
P3 delete_asset on an UNREFERENCED anim -> control, must be True.
P4 replace-in-place: does an import with replace_existing=True on a path that already holds a
   mesh actually swap the object, or does it adopt the existing one?  (Decides whether the
   anims can be replaced in place without any delete/rename at all.)

All temp (/Game/TempW35m), save=False.  No live asset is touched.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe11.json"
T = "/Game/TempW35m"
B = r"E:\GNight\_staging\blender\out"
CM36 = B + r"\GN_Grandpa_v43_cm36.fbx"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"

res = {"p": {}, "errors": []}


def out(m):
    unreal.log("[W42] " + str(m))
    print("[W42] " + str(m), flush=True)


def note(k, m):
    res["errors"].append("%s: %s" % (k, m))


def ui_for(import_mesh, with_anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", import_mesh)
    ui.set_editor_property("import_as_skeletal", import_mesh)
    ui.set_editor_property("import_animations", with_anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    smi = ui.get_editor_property("skeletal_mesh_import_data")
    for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
        try:
            smi.set_editor_property(prop, val)
        except Exception as exc:  # noqa: BLE001
            note("smi." + prop, type(exc).__name__)
    return ui


def imp(fbx, dest, mesh=True, anims=False):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", T)
    t.set_editor_property("destination_name", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui_for(mesh, anims))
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


# ---- population ----------------------------------------------------------------------
out("--- build T11_a (cm36 mesh+skel) and T11_b (cmanim2 mesh+skel+anims)")
imp(CM36, "T11_a", True, False)
imp(CMANIM2, "T11_b", True, True)
ead = unreal.EditorAssetLibrary
A_SKEL = T + "/T11_a_Skeleton"
B_SKEL = T + "/T11_b_Skeleton"
ANIMS = [T + "/T11_bGN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
res["p"]["before"] = {
    "A_skel_exists": bool(ead.does_asset_exist(A_SKEL)),
    "B_skel_exists": bool(ead.does_asset_exist(B_SKEL)),
    "A_mesh_skel": skel_of(T + "/T11_a"),
    "B_mesh_skel": skel_of(T + "/T11_b"),
    "anim_skels": {a.rsplit("/", 1)[-1]: skel_of(a) for a in ANIMS},
}
out("   A_mesh.skel=%s  B_mesh.skel=%s" % (res["p"]["before"]["A_mesh_skel"],
                                           res["p"]["before"]["B_mesh_skel"]))
out("   anim skels: %s" % json.dumps(res["p"]["before"]["anim_skels"]))

# ---- P1: delete a REFERENCED asset (the mesh points at its own skeleton) --------------
out("--- P1 delete_asset(%s)  [referenced by T11_a]" % A_SKEL)
try:
    r1 = ead.delete_asset(A_SKEL)
except Exception as exc:  # noqa: BLE001
    note("P1", "%s: %s" % (type(exc).__name__, exc))
    r1 = "EXC"
res["p"]["P1_delete_referenced"] = {
    "ret": str(r1), "exists_after": bool(ead.does_asset_exist(A_SKEL)),
    "A_mesh_skel_after": skel_of(T + "/T11_a")}
out("   ret=%s exists_after=%s  A_mesh.skel_now=%s" % (
    r1, res["p"]["P1_delete_referenced"]["exists_after"],
    res["p"]["P1_delete_referenced"]["A_mesh_skel_after"]))

# ---- P2: rename B_SKEL onto the freed path; do dependents follow the object? ----------
out("--- P2 rename T11_b_Skeleton -> T11_a_Skeleton (freed by P1)")
try:
    r2 = ead.rename_asset(B_SKEL, A_SKEL)
except Exception as exc:  # noqa: BLE001
    note("P2", "%s: %s" % (type(exc).__name__, exc))
    r2 = "EXC"
res["p"]["P2_rename_onto_freed"] = {
    "ret": str(r2),
    "src_exists": bool(ead.does_asset_exist(B_SKEL)),
    "dst_exists": bool(ead.does_asset_exist(A_SKEL)),
    "B_mesh_skel_after": skel_of(T + "/T11_b"),
    "anim_skels_after": {a.rsplit("/", 1)[-1]: skel_of(a) for a in ANIMS},
}
out("   ret=%s src_exists=%s dst_exists=%s" % (
    r2, res["p"]["P2_rename_onto_freed"]["src_exists"],
    res["p"]["P2_rename_onto_freed"]["dst_exists"]))
out("   B_mesh.skel_now=%s" % res["p"]["P2_rename_onto_freed"]["B_mesh_skel_after"])
out("   anim skels now: %s" % json.dumps(res["p"]["P2_rename_onto_freed"]["anim_skels_after"]))

# ---- P3 control: delete an unreferenced anim -------------------------------------------
out("--- P3 delete_asset(%s) [unreferenced]" % ANIMS[1])
try:
    r3 = ead.delete_asset(ANIMS[1])
except Exception as exc:  # noqa: BLE001
    note("P3", "%s: %s" % (type(exc).__name__, exc))
    r3 = "EXC"
res["p"]["P3_delete_unreferenced"] = {"ret": str(r3),
                                      "exists_after": bool(ead.does_asset_exist(ANIMS[1]))}
out("   ret=%s exists_after=%s" % (r3, res["p"]["P3_delete_unreferenced"]["exists_after"]))

# ---- P4 replace-in-place: does a re-import swap the object or adopt it? ---------------
out("--- P4 re-import T11_b (mesh=True,anims=True) with replace_existing=True")
old_mesh = unreal.load_asset(T + "/T11_b")
old_valid_before = bool(unreal.SystemLibrary.is_valid(old_mesh))
old_name = unreal.SystemLibrary.get_object_name(old_mesh) if old_mesh else None
img_old = unreal.load_asset(T + "/T11_bGN_Endo_GN_Idle")
img_old_valid = bool(unreal.SystemLibrary.is_valid(img_old)) if img_old else None
imp(CMANIM2, "T11_b", True, True)
new_mesh = unreal.load_asset(T + "/T11_b")
res["p"]["P4_replace_in_place"] = {
    "mesh_old_valid_before": old_valid_before,
    "mesh_old_name": old_name,
    "mesh_old_valid_after": bool(unreal.SystemLibrary.is_valid(old_mesh)) if old_mesh else None,
    "mesh_ptr_same": ptr(old_mesh) == ptr(new_mesh),
    "mesh_path": ptr(new_mesh),
    "idle_old_valid_after": bool(unreal.SystemLibrary.is_valid(img_old)) if img_old else None,
    "idle_ptr": ptr(unreal.load_asset(T + "/T11_bGN_Endo_GN_Idle")),
    "anim_count_after": len([a for a in ANIMS
                             if ead.does_asset_exist(a)]),
    "mesh_skel_after": skel_of(T + "/T11_b"),
}
out("   mesh old_valid_after=%s path_same=%s idle_old_valid_after=%s anim_count=%s" % (
    res["p"]["P4_replace_in_place"]["mesh_old_valid_after"],
    res["p"]["P4_replace_in_place"]["mesh_ptr_same"],
    res["p"]["P4_replace_in_place"]["idle_old_valid_after"],
    res["p"]["P4_replace_in_place"]["anim_count_after"]))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35M_DONE wrote %s" % OUT)
