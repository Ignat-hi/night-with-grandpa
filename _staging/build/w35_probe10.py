"""W35 probe10: instrument the rename/replace primitives the live apply depends on.

WHY.  probe9 proved `import_mesh=False, import_animations=True` creates NOTHING (silently -- no
error, 0 assets), so the 4 anims can only be replaced by a task with `import_mesh=True, ...,
import_animations=True`, and that task binds every asset it creates to ONE destination name:
mesh=<dest>, skeleton=<dest>_Skeleton, anims=<dest><StackLabel>.  The shipped layout needs
mesh=GN_Grandpa_v43 but anims=GN_Grandpa_Anim_GN_Endo_GN_*, i.e. TWO different dest values, so
the apply must MOVE something afterwards.  The skeleton rename in `w35_apply_live.py` returned
False; this probe measures WHY and whether the move is possible at all.

Q1 rename an UNSAVED temp asset onto a FREE name            -> control: is rename_asset usable?
Q2 rename an UNSAVED temp asset onto an OCCUPIED unsaved name -> does the package occupant block it?
Q3 after save_asset + delete_asset, does the .uasset leave the DISK?  (delete is in-memory only?)
Q4 rename onto a path whose asset was delete_asset'd (file still on disk) -> works?
Q5 is AnimSequence.skeleton writable?  (the fallback that would remove the skeleton-move entirely)
Q6 is SkeletalMesh.skeleton writable?
Q7 does C:\...\Content mirror the package path (so a bad result can be removed by hand)?

Everything here is temp (/Game/TempW35k) and save=False.  No live asset is modified.
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe10.json"
T = "/Game/TempW35k"
DISK = r"E:\GNight\Content\TempW35k"
B = r"E:\GNight\_staging\blender\out"
CM36 = B + r"\GN_Grandpa_v43_cm36.fbx"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"

res = {"q": {}, "errors": [], "disk": {}}


def out(m):
    unreal.log("[W41] " + str(m))
    print("[W41] " + str(m), flush=True)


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


def imp(fbx, dest, mesh=True, anims=False, save=False):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", T)
    t.set_editor_property("destination_name", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", save)
    t.set_editor_property("options", ui_for(mesh, anims))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])


def disk_of(pkg_path):
    """Package path -> the .uasset on disk, plus existence."""
    rel = pkg_path.replace("/Game/", "").split(".")[0]
    f = os.path.join(r"E:\GNight\Content", rel.replace("/", "\\") + ".uasset")
    return {"file": f, "exists": os.path.exists(f)}


def rn(a, b):
    try:
        r = unreal.EditorAssetLibrary.rename_asset(a, b)
    except Exception as exc:  # noqa: BLE001
        note("rename", "%s: %s" % (type(exc).__name__, exc))
        r = "EXC"
    out("   rename_asset(%s -> %s) = %s ; exists(src)=%s exists(dst)=%s" % (
        a.rsplit("/", 1)[-1], b.rsplit("/", 1)[-1], r,
        unreal.EditorAssetLibrary.does_asset_exist(a),
        unreal.EditorAssetLibrary.does_asset_exist(b)))
    return r


# ---- build the temp population -------------------------------------------------------
out("--- build temp assets: T10_a (cm36 mesh), T10_b (cmanim2 mesh+anims), T10_c (cm36 mesh)")
imp(CM36, "T10_a", True, False, save=False)
imp(CMANIM2, "T10_b", True, True, save=False)
imp(CM36, "T10_c", True, False, save=True)  # saved, so it owns a .uasset on disk
for n in ("T10_a", "T10_a_Skeleton", "T10_b", "T10_b_Skeleton", "T10_c", "T10_c_Skeleton",
          "T10_bGN_Endo_GN_Walk"):
    p = T + "/" + n
    res["q"].setdefault("exists", {})[n] = bool(unreal.EditorAssetLibrary.does_asset_exist(p))
out("   exists: %s" % json.dumps(res["q"]["exists"]))

anim_path = T + "/T10_bGN_Endo_GN_Walk"
res["disk"]["T10_c_before"] = disk_of(T + "/T10_c")

# ---- Q1 rename to a FREE name --------------------------------------------------------
out("--- Q1 rename T10_a -> T10_z (free)")
res["q"]["Q1_free_target"] = rn(T + "/T10_a", T + "/T10_z")

# ---- Q2 rename onto an OCCUPIED (unsaved) name ---------------------------------------
out("--- Q2 rename T10_z -> T10_b (occupied, never saved)")
res["q"]["Q2_occupied_unsaved"] = rn(T + "/T10_z", T + "/T10_b")

# ---- Q3/Q4 delete a SAVED asset: does the disk file go?  does rename then work? -------
out("--- Q3 delete T10_c (saved) and watch the disk")
try:
    d = unreal.EditorAssetLibrary.delete_asset(T + "/T10_c")
except Exception as exc:  # noqa: BLE001
    note("del.T10_c", "%s: %s" % (type(exc).__name__, exc))
    d = "EXC"
res["q"]["Q3_delete_ret"] = str(d)
res["disk"]["T10_c_after_delete"] = disk_of(T + "/T10_c")
out("   delete_asset=%s exists_in_editor=%s disk=%s" % (
    d, unreal.EditorAssetLibrary.does_asset_exist(T + "/T10_c"),
    res["disk"]["T10_c_after_delete"]["exists"]))
try:
    s = unreal.EditorAssetLibrary.save_asset(T + "/T10_c", only_if_is_dirty=True)
except Exception as exc:  # noqa: BLE001
    s = "EXC %s" % type(exc).__name__
res["disk"]["T10_c_after_save_of_deleted"] = disk_of(T + "/T10_c")
out("   save(only_if_dirty) after delete -> %s ; disk=%s" % (
    s, res["disk"]["T10_c_after_save_of_deleted"]["exists"]))

out("--- Q4 rename T10_b_Skeleton onto the just-deleted T10_c_Skeleton path")
res["q"]["Q4_onto_deleted"] = rn(T + "/T10_b_Skeleton", T + "/T10_c_Skeleton")

# ---- Q5 AnimSequence.skeleton writable? ---------------------------------------------
out("--- Q5/Q6 writability")
a = unreal.load_asset(anim_path)
skel = unreal.load_asset(T + "/T10_a_Skeleton") or unreal.load_asset(T + "/T10_b_Skeleton")
q5 = {"anim_loaded": a is not None, "skel_loaded": skel is not None}
if a is not None and skel is not None:
    try:
        cur = a.get_editor_property("skeleton")
        q5["current"] = str(cur.get_path_name()) if cur else None
    except Exception as exc:  # noqa: BLE001
        note("q5.read", type(exc).__name__)
        q5["current"] = "EXC"
    try:
        a.set_editor_property("skeleton", skel)
        now = a.get_editor_property("skeleton")
        q5["writable"] = True
        q5["after"] = str(now.get_path_name()) if now else None
    except Exception as exc:  # noqa: BLE001
        q5["writable"] = False
        q5["exc"] = "%s: %s" % (type(exc).__name__, exc)
res["q"]["Q5_anim_skeleton_writable"] = q5
out("   anim.skeleton current=%s writable=%s after=%s" % (
    q5.get("current"), q5.get("writable"), q5.get("after")))

m = unreal.load_asset(T + "/T10_b")
q6 = {"mesh_loaded": m is not None}
if m is not None and skel is not None:
    try:
        cur = m.get_editor_property("skeleton")
        q6["current"] = str(cur.get_path_name()) if cur else None
    except Exception as exc:  # noqa: BLE001
        q6["current"] = "EXC"
        note("q6.read", type(exc).__name__)
    try:
        m.set_editor_property("skeleton", skel)
        now = m.get_editor_property("skeleton")
        q6["writable"] = True
        q6["after"] = str(now.get_path_name()) if now else None
    except Exception as exc:  # noqa: BLE001
        q6["writable"] = False
        q6["exc"] = "%s: %s" % (type(exc).__name__, exc)
res["q"]["Q6_mesh_skeleton_writable"] = q6
out("   mesh.skeleton current=%s writable=%s after=%s" % (
    q6.get("current"), q6.get("writable"), q6.get("after")))

# ---- Q7 live cloak skeleton writability (set to its CURRENT value: a no-op mutation) ---
cloak = unreal.load_asset("/Game/GN_Character/CA_GN_Cloak")
q7 = {"loaded": cloak is not None}
if cloak is not None:
    try:
        cur = cloak.get_editor_property("skeleton")
        q7["current"] = str(cur.get_path_name()) if cur else None
        cloak.set_editor_property("skeleton", cur)
        q7["writable"] = True
    except Exception as exc:  # noqa: BLE001
        q7["writable"] = False
        q7["exc"] = "%s: %s" % (type(exc).__name__, exc)
res["q"]["Q7_cloak_skeleton_writable"] = q7
out("   cloak.skeleton current=%s writable=%s" % (q7.get("current"), q7.get("writable")))

res["disk"]["T10_c_final"] = disk_of(T + "/T10_c")
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35K_DONE wrote %s" % OUT)
