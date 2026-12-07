"""W35 live apply: replace the shipped Grandpa mesh+skeleton with the cm36 import, so the ref
pose carries root scale 1.0 and centimetre locals.

WHY.  `ChaosClothingSimulationCloth.cpp:1004-1006` (measured this session,
Engine/Plugins/ChaosCloth/Source/ChaosCloth/Private/ChaosCloth/ChaosClothingSimulationCloth.cpp):
    ReferenceSpaceTransform = Mesh->GetReferenceBoneTransform();
    ReferenceSpaceTransform.SetScale3D(FVec3(1.f));
The shipped ref pose carries `GN_Endo` scale 100 with METRE-valued locals (pelvis t=(0,-0.95,0)),
so stripping the scale makes pelvis 0.95 CM.  cm36 carries scale 1 with CM locals
(pelvis t=(0,-95,0)); composed world poses are identical (118.12 cm either way), which is why
the cloth pins, the 4 AnimSequences and the PhysicsAsset need no re-authoring.

WHY THE RENAME.  A reimport REUSES an existing skeleton unchanged (measured: BEFORE == AFTER),
so the stale ref pose survives.  Deleting it first makes the importer build a CORRECT one, but
under the name `<mesh>_Skeleton` = `GN_Grandpa_v43_Skeleton` (measured).  The 4 anims point at
`/Game/GN_Character/GN_Grandpa_Skeleton`, so the fresh skeleton is renamed onto that path.

GATES (all must pass or nothing is saved):
  G1 referencers of the old skeleton are only the mesh, its physics asset and the 4 anims
  G2 25 bones, every ref-bone scale 1.0 in a FRESH skeleton created from cm36
  G3 mesh bounds stay 35.62 / 25.83 / 96.03 at origin 1.27 / 0.53 / 93.54
  G4 the mesh ends up pointing at /Game/GN_Character/GN_Grandpa_Skeleton
  G5 `mesh_clothing_assets` still holds exactly 1 entry
  G6 all 4 anims still point at /Game/GN_Character/GN_Grandpa_Skeleton
Backups: _staging/backup/w35_pre_cm36/ (mesh, skeleton, physics asset, 4 anims, cloak, textures).
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# Presence of the marker file makes this a dry run (all in-memory, nothing saved), so the
# referencer list and the gates can be eyeballed before the real write.
DRY = os.path.exists(r"E:\GNight\_staging\w35_DRY.marker")
OUT = r"E:\GNight\_staging\w35_apply_live.json"
FOLDER = "/Game/GN_Character"
MESH_PATH = FOLDER + "/GN_Grandpa_v43"
SKEL_PATH = FOLDER + "/GN_Grandpa_Skeleton"
NEW_SKEL_PATH = FOLDER + "/GN_Grandpa_v43_Skeleton"
PHYS_PATH = FOLDER + "/GN_Grandpa_PhysicsAsset"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
FBX = r"E:\GNight\_staging\w35_live\GN_Grandpa_v43.fbx"
EXPECT_BOUNDS = {"half": [35.62, 25.83, 96.03], "origin": [1.27, 0.53, 93.54]}

res = {"dry": DRY, "gates": {}, "referencers": {}, "before": {}, "after": {}, "errors": []}


def out(m):
    unreal.log("[W39] " + str(m))
    print("[W39] " + str(m), flush=True)


def note(where, m):
    res["errors"].append("%s: %s" % (where, m))


def ptr_of(obj):
    try:
        return str(obj.get_path_name()) if obj is not None else None
    except Exception as exc:  # noqa: BLE001
        note("ptr_of", "%s: %s" % (type(exc).__name__, exc))
        return None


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


def cloth_of(mesh):
    try:
        arr = mesh.get_editor_property("mesh_clothing_assets")
        return {"count": len(arr) if arr else 0,
                "list": [ptr_of(x) for x in arr] if arr else []}
    except Exception as exc:  # noqa: BLE001
        note("cloth", "%s: %s" % (type(exc).__name__, exc))
        return {"count": None, "list": []}


def refpose_of(skel, tag):
    v = {}
    try:
        rp = skel.get_reference_pose()
        names = [str(x) for x in rp.get_bone_names()]
        bad, watch, tmax = [], {}, 0.0
        for bn in names:
            t = rp.get_ref_bone_pose(bn)
            loc, scl = t.translation, (t.scale3d if hasattr(t, "scale3d") else t.scale)
            s = max(abs(scl.x), abs(scl.y), abs(scl.z))
            tmax = max(tmax, abs(loc.x), abs(loc.y), abs(loc.z))
            if abs(s - 1.0) > 0.01:
                bad.append([str(bn), round(s, 4)])
            if str(bn) in ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "head"):
                watch[str(bn)] = {"t": [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)],
                                  "s": [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)]}
        v = {"bone_count": len(names), "bad_scales": bad, "scales_all_one": len(bad) == 0,
             "max_abs_translation": round(tmax, 3), "watch": watch}
    except Exception as exc:  # noqa: BLE001
        note(tag, "%s: %s" % (type(exc).__name__, exc))
    out("%s -> bones=%s all_one=%s bad=%s tmax=%s" % (
        tag, v.get("bone_count"), v.get("scales_all_one"), v.get("bad_scales"),
        v.get("max_abs_translation")))
    return v


def anim_skel():
    d = {}
    for a in ANIMS:
        obj = unreal.load_asset(FOLDER + "/" + a)
        if obj is None:
            d[a] = None
            continue
        try:
            d[a] = ptr_of(obj.get_editor_property("skeleton"))
        except Exception as exc:  # noqa: BLE001
            note("anim." + a, "%s: %s" % (type(exc).__name__, exc))
            d[a] = "EXC"
    return d


# ---------------- BEFORE ----------------
mesh = unreal.load_asset(MESH_PATH)
out("mesh loaded=%s" % (mesh is not None,))
res["before"] = {
    "bounds": bounds_of(mesh) if mesh else None,
    "skeleton_ptr": ptr_of(mesh.get_editor_property("skeleton")) if mesh else None,
    "cloth": cloth_of(mesh) if mesh else None,
    "physics_ptr": ptr_of(mesh.get_editor_property("physics_asset")) if mesh else None,
    "anims": anim_skel(),
}
skel = unreal.load_asset(SKEL_PATH)
if skel is not None:
    res["before"]["refpose"] = refpose_of(skel, "BEFORE skeleton refpose")
out("before: %s" % json.dumps(res["before"], default=str))

for a in ANIMS + ["GN_Grandpa_v43", "GN_Grandpa_Skeleton", "GN_Grandpa_PhysicsAsset"]:
    try:
        refs = unreal.EditorAssetLibrary.find_package_referencers_for_asset(
            FOLDER + "/" + a, load_assets_to_confirm=True)
        res["referencers"][a] = sorted({str(r) for r in refs})
    except Exception as exc:  # noqa: BLE001
        note("referencers." + a, "%s: %s" % (type(exc).__name__, exc))
out("referencers: %s" % json.dumps(res["referencers"], default=str))

# ---------------- G1 ----------------
# G1a is the POSITIVE CONTROL: the 4 anims reference the skeleton package, so a referencer
# query that returns nothing here is a broken instrument, not a clean bill of health.
allowed = {"/Game/GN_Character/GN_Grandpa_v43", "/Game/GN_Character/GN_Grandpa_Skeleton",
           "/Game/GN_Character/GN_Grandpa_PhysicsAsset"}
allowed |= {FOLDER + "/" + a for a in ANIMS}
refs = res["referencers"].get("GN_Grandpa_Skeleton") or []
anim_hits = [r for r in refs if r.rsplit("/", 1)[-1] in ANIMS]
extra = [r for r in refs if r not in allowed]
res["gates"]["G1a_instrument_proven"] = (len(anim_hits) > 0)
res["gates"]["G1b_referencers_known"] = (len(extra) == 0)
out("G1a instrument_proven=%s anim_hits=%s (refs=%s)" % (
    res["gates"]["G1a_instrument_proven"], anim_hits, len(refs)))
out("G1b referencers_known=%s extra=%s" % (res["gates"]["G1b_referencers_known"], extra))
if not res["gates"]["G1a_instrument_proven"]:
    out("ABORT: referencer query found no anim referring to the skeleton -- instrument unproven")
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    raise SystemExit(0)

# ---------------- delete + import + rename ----------------
try:
    deleted = unreal.EditorAssetLibrary.delete_asset(SKEL_PATH)
except Exception as exc:  # noqa: BLE001
    deleted = "EXC %s: %s" % (type(exc).__name__, exc)
    note("delete_asset", str(deleted))
res["delete_asset"] = str(deleted)
out("delete_asset(%s) -> %s" % (SKEL_PATH, deleted))
if deleted is not True:
    out("ABORT: skeleton not deleted; nothing imported, nothing saved")
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    raise SystemExit(0)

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
out("imported %s -> %s" % (FBX, MESH_PATH))

# ---------------- G2: fresh skeleton on the cm36 import ----------------
fresh = unreal.load_asset(NEW_SKEL_PATH)
res["fresh_skeleton"] = refpose_of(fresh, "G2 fresh skeleton refpose") if fresh else {}
res["gates"]["G2_fresh_scales_one"] = bool(res["fresh_skeleton"].get("scales_all_one"))
res["gates"]["G2_fresh_bone_count_25"] = (res["fresh_skeleton"].get("bone_count") == 25)

# ---------------- rename the fresh skeleton onto the expected path ----------------
renamed = False
try:
    renamed = unreal.EditorAssetLibrary.rename_asset(NEW_SKEL_PATH, SKEL_PATH)
except Exception as exc:  # noqa: BLE001
    note("rename_asset", "%s: %s" % (type(exc).__name__, exc))
out("rename_asset(%s -> %s) -> %s" % (NEW_SKEL_PATH, SKEL_PATH, renamed))
res["rename"] = str(renamed)
if not renamed:
    # fallback: AssetTools (AssetRenameManager, does the reference fixup)
    try:
        ad = unreal.AssetRenameData()
        ad.set_editor_property("asset", fresh)
        ad.set_editor_property("new_package_path", FOLDER)
        ad.set_editor_property("new_name", "GN_Grandpa_Skeleton")
        renamed = unreal.AssetToolsHelpers.get_asset_tools().rename_assets([ad])
    except Exception as exc:  # noqa: BLE001
        note("rename_assets", "%s: %s" % (type(exc).__name__, exc))
    out("AssetTools.rename_assets -> %s" % (renamed,))
    res["rename_assets"] = str(renamed)

# ---------------- AFTER ----------------
mesh2 = unreal.load_asset(MESH_PATH)
res["after"] = {
    "bounds": bounds_of(mesh2) if mesh2 else None,
    "skeleton_ptr": ptr_of(mesh2.get_editor_property("skeleton")) if mesh2 else None,
    "cloth": cloth_of(mesh2) if mesh2 else None,
    "physics_ptr": ptr_of(mesh2.get_editor_property("physics_asset")) if mesh2 else None,
    "anims": anim_skel(),
}
skel2 = unreal.load_asset(SKEL_PATH)
if skel2 is not None:
    res["after"]["refpose"] = refpose_of(skel2, "AFTER skeleton refpose")
out("after: %s" % json.dumps(res["after"], default=str))

g = res["gates"]
g["G3_bounds_kept"] = (res["after"]["bounds"] == EXPECT_BOUNDS)
g["G4_mesh_points_at_expected_skeleton"] = (
    res["after"]["skeleton_ptr"] == SKEL_PATH + ".GN_Grandpa_Skeleton")
g["G5_cloth_count_1"] = (res["after"]["cloth"]["count"] == 1)
g["G6_anims_kept"] = all(v == SKEL_PATH + ".GN_Grandpa_Skeleton"
                         for v in res["after"]["anims"].values())
g["G7_after_scales_one"] = bool(res["after"].get("refpose", {}).get("scales_all_one"))
out("GATES %s" % json.dumps(g, default=str))

ok = all(g.values())
res["saved"] = False
if ok and not DRY:
    for p in [MESH_PATH, SKEL_PATH, PHYS_PATH] + [FOLDER + "/" + a for a in ANIMS]:
        try:
            did = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=True)
            out("save_asset(%s) -> %s" % (p, did))
        except Exception as exc:  # noqa: BLE001
            note("save." + p, "%s: %s" % (type(exc).__name__, exc))
    res["saved"] = True
    out("SAVED live mesh + skeleton + anims")
elif not ok:
    out("NOT SAVED: a gate failed: %s" % [k for k, v in g.items() if not v])
else:
    out("DRY RUN: gates passed, nothing saved")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_APPLY_LIVE_DONE saved=%s wrote %s" % (res["saved"], OUT))
