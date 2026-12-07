"""probe15a: can a mesh whose ON-DISK skeleton reference points at a path be left alone while
that skeleton is deleted and recreated at the same path?

This decides the live approach. If YES, the live plan never writes GN_Grandpa_v43.uasset at all
=> the inline cloth binding is 100% safe and we never depend on reimport-adoption preserving it.
If NO, we must reimport the live mesh (and measure whether the cloth entry survives).

Mirrors the live shape exactly:
  live mesh GN_Grandpa_v43  (on-disk, saved long ago, references GN_Grandpa_Skeleton)
  delete GN_Grandpa_Skeleton
  a good skeleton is built at another dest and RENAMED onto GN_Grandpa_Skeleton
  the live mesh is NEVER saved again

Temp analogue (/Game/TempW35q):
  1 import cmanim2 -> dest A_live, save=True            (mesh on disk with a valid skel ref)
  2 read mesh.skeleton                                  (expect A_live_Skeleton)
  3 delete A_live_Skeleton                              (mesh ptr -> None; mirrors live)
  4 import cmanim2 -> dest Bnew                         (good Bnew_Skeleton + anims)
  5 rename Bnew_Skeleton -> A_live_Skeleton             (ret; anims follow)
  6 save A_live_Skeleton + the 4 anims -- but NOT the mesh A_live
  7 in-process re-read of A_live.skeleton (expect none/None; documents the in-process gap)

probe15b then reads A_live.skeleton in a FRESH process, which is the actual claim under test.
Nothing under Content/GN_Character is touched.
"""
import io
import json
import os
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe15a.json"
B = r"E:\GNight\_staging\blender\out"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
FOLDER = "/Game/TempW35q"
SUF = ("Idle", "Walk", "Charge", "Grab")

ead = unreal.EditorAssetLibrary
res = {"steps": [], "errors": []}


def out(m):
    unreal.log("[W47] " + str(m))
    print("[W47] " + str(m), flush=True)


def note(k, e):
    res["errors"].append("%s: %s" % (k, e))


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


def frame0(pkg):
    a = unreal.load_asset(pkg)
    if a is None:
        return "NOT_LOADED"
    try:
        p = a.get_anim_pose_at_frame(0, unreal.AnimPoseEvaluationOptions())
        mx = 0.0
        for bn in [str(x) for x in p.get_bone_names()]:
            try:
                sv = p.get_ref_bone_pose(bn).scale3d
                mx = max(mx, abs(sv.x), abs(sv.y), abs(sv.z))
            except Exception:  # noqa: BLE001
                pass
        return round(mx, 6)
    except Exception as exc:  # noqa: BLE001
        note("frame0", type(exc).__name__)
        return "EXC"


def refpose_bad(pkg):
    o = unreal.load_asset(pkg)
    if o is None:
        return "NOT_LOADED"
    try:
        p = o.get_reference_pose()
        bad = []
        for bn in [str(x) for x in p.get_bone_names()]:
            sv = p.get_ref_bone_pose(bn).scale3d
            if max(abs(sv.x - 1.0), abs(sv.y - 1.0), abs(sv.z - 1.0)) > 1e-3:
                bad.append([bn, [round(sv.x, 6), round(sv.y, 6), round(sv.z, 6)]])
        return bad
    except Exception as exc:  # noqa: BLE001
        return "EXC " + type(exc).__name__


def imp(dest, anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", bool(anims))
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    try:
        smi = ui.get_editor_property("skeletal_mesh_import_data")
        smi.set_editor_property("use_t0_as_ref_pose", False)
        smi.set_editor_property("convert_scene_unit", False)
    except Exception as exc:  # noqa: BLE001
        note("smi", type(exc).__name__)
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", CMANIM2)
    t.set_editor_property("destination_path", FOLDER)
    t.set_editor_property("destination_name", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])


def folder():
    try:
        return sorted(str(x).split("/")[-1].split(".")[0]
                      for x in ead.list_assets(FOLDER, recursive=False, include_folder=False))
    except Exception as exc:  # noqa: BLE001
        note("list", type(exc).__name__)
        return "EXC"


A = FOLDER + "/A_live"
AS = A + "_Skeleton"
B = FOLDER + "/Bnew"
BS = B + "_Skeleton"
ANIMS_B = [B + "GN_Endo_GN_" + s for s in SUF]

out("converter %s bytes=%s" % (os.path.isfile(CMANIM2),
                               os.path.getsize(CMANIM2) if os.path.isfile(CMANIM2) else None))
out("folder before = %s" % folder())

# 1 import the "live mesh" and SAVE it (this is what puts a valid skeleton ref on disk)
out("--- 1 import dest A_live (mesh+anims), save=True")
imp("A_live", True)
ead.save_asset(A, only_if_is_dirty=False)
res["step1"] = {"folder": folder(),
                "mesh_exists": bool(ead.does_asset_exist(A)),
                "skel_exists": bool(ead.does_asset_exist(AS)),
                "mesh_skel": skel_of(A),
                "anims": [bool(ead.does_asset_exist(a)) for a in
                          [A + "GN_Endo_GN_" + s for s in SUF]]}
out("   %s" % json.dumps(res["step1"], default=str))

# 2 mirror the live defect: the skeleton at that path is the bad one? (cmanim2 is GOOD, so here
#   we simply confirm the ref is live before the delete)
res["step2_mesh_skel_before_delete"] = skel_of(A)
out("   mesh.skel before delete = %s" % res["step2_mesh_skel_before_delete"])

# 3 delete the skeleton at the referenced path
out("--- 3 delete %s" % AS)
try:
    r3 = ead.delete_asset(AS)
except Exception as exc:  # noqa: BLE001
    note("del", "%s: %s" % (type(exc).__name__, exc))
    r3 = "EXC"
res["step3"] = {"ret": str(r3), "skel_exists": bool(ead.does_asset_exist(AS)),
                "mesh_skel_now": skel_of(A)}
out("   ret=%s skel_exists=%s mesh.skel_now=%s" % (r3, res["step3"]["skel_exists"],
                                                  res["step3"]["mesh_skel_now"]))

# 4 build a good skeleton at another dest
out("--- 4 import dest Bnew (mesh+anims)")
imp("Bnew", True)
res["step4"] = {"bs_exists": bool(ead.does_asset_exist(BS)),
                "bs_refpose_bad": refpose_bad(BS),
                "anims": {a.rsplit("/", 1)[-1]: {"exists": bool(ead.does_asset_exist(a)),
                                                "skel": skel_of(a), "frame0": frame0(a)}
                          for a in ANIMS_B}}
out("   bs_exists=%s bs_refpose_bad=%s" % (res["step4"]["bs_exists"], res["step4"]["bs_refpose_bad"]))
for k, v in res["step4"]["anims"].items():
    out("   %s exists=%s skel=%s frame0=%s" % (k, v["exists"], v["skel"], v["frame0"]))

# 5 rename the good skeleton ONTO the referenced path
out("--- 5 rename %s -> %s" % (BS, AS))
try:
    r5 = ead.rename_asset(BS, AS)
except Exception as exc:  # noqa: BLE001
    note("ren", "%s: %s" % (type(exc).__name__, exc))
    r5 = "EXC"
res["step5"] = {"ret": str(r5), "as_exists": bool(ead.does_asset_exist(AS)),
                "as_refpose_bad": refpose_bad(AS),
                "mesh_skel_now": skel_of(A),
                "anims_skel_now": {a.rsplit("/", 1)[-1]: skel_of(a) for a in ANIMS_B}}
out("   ret=%s as_exists=%s as_refpose_bad=%s mesh.skel_now=%s"
    % (r5, res["step5"]["as_exists"], res["step5"]["as_refpose_bad"],
       res["step5"]["mesh_skel_now"]))
out("   anims_skel_now=%s" % json.dumps(res["step5"]["anims_skel_now"], default=str))

# 6 save the skeleton + anims, DO NOT save the mesh
out("--- 6 save skeleton + anims, NOT the mesh")
saved = []
for p in [AS] + ANIMS_B:
    try:
        saved.append([p.rsplit("/", 1)[-1], bool(ead.save_asset(p, only_if_is_dirty=False))])
    except Exception as exc:  # noqa: BLE001
        note("save." + p, type(exc).__name__)
        saved.append([p.rsplit("/", 1)[-1], "EXC"])
res["step6_saved"] = saved
out("   saved=%s" % json.dumps(saved, default=str))
out("   mesh file on disk: %s bytes"
    % (os.path.getsize(r"E:\GNight\Content\TempW35q\A_live.uasset")
       if os.path.isfile(r"E:\GNight\Content\TempW35q\A_live.uasset") else "ABSENT"))

# 7 in-process re-read (documents that a dangling ptr does NOT re-resolve in the same session)
res["step7_inprocess_mesh_skel"] = skel_of(A)
out("--- 7 in-process mesh.skel = %s  (None expected: a dangling ptr does not re-resolve live)"
    % res["step7_inprocess_mesh_skel"])
res["folder_after"] = folder()
out("folder after = %s" % res["folder_after"])
out("errors=%s" % res["errors"])
out("PROBE15A_DONE -> %s" % OUT)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
