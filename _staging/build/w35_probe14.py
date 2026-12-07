"""W35 probe14: the ONE remaining question that decides whether the apply needs C++ at all.

The apply must end with ONE good skeleton shared by: the live mesh GN_Grandpa_v43, the 4 anims,
and CA_GN_Cloak.  Measured facts that constrain the sequence:
  (a) an import at dest D creates mesh D, skeleton <D>_Skeleton, anims <D><stack>, all bound to
      <D>_Skeleton (probe12 T0, probe13 enumeration)
  (b) a re-import ADOPTS an existing dest MESH (identity kept -- probe12 P4/T3) and REBINDS it to
      the skeleton it builds (probe12 T3)   <- this is how the live mesh gets a good skeleton
  (c) an import does NOT create anims when the dest mesh already exists (probe12 T4)
  (d) rename moves the same UObject, so every dependent hard ref follows (probe11 P2, probe12 T5)
  (e) AnimSequence.skeleton / SkeletalMesh.skeleton are READ-ONLY
So the plan under test is:
  1 delete the 4 live anims, 2 delete the live skeleton, 3 import into a FRESH anim dest
  (creates the 4 anims at the shipped paths + skeleton S), 4 rename S onto the live skeleton path,
  5 import the live mesh as mesh-only at its own dest, where `<dest>_Skeleton` is now S's path.
Step 5 is the crux: does the importer REUSE the existing <dest>_Skeleton object (then mesh and
anims share S -- perfect, no C++), or REPLACE it (then the 4 anims' read-only pointers, which
point at S, are severed -- exactly probe12 T3's [None,None,None,None])?

The detector is the anims' read-only skeleton pointer, which T3 proved detects exactly this.
Destinations are temp (/Game/TempW35p); save=False; nothing on disk is touched.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_probe14.json"
T = "/Game/TempW35p"
B = r"E:\GNight\_staging\blender\out"
CMANIM2 = B + r"\GN_Grandpa_v43_cmanim2.fbx"
CM36 = B + r"\GN_Grandpa_v43_cm36.fbx"
SUF = ("Idle", "Walk", "Charge", "Grab")

res = {"t": {}, "errors": []}


def out(m):
    unreal.log("[W45] " + str(m))
    print("[W45] " + str(m), flush=True)


def note(k, m):
    res["errors"].append("%s: %s" % (k, m))


def ptr(o):
    try:
        return str(o.get_path_name()) if o is not None else None
    except Exception as exc:  # noqa: BLE001
        note("ptr", type(exc).__name__)
        return None


def imp(fbx, dest, anims):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", bool(anims))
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
        return None
    try:
        p = a.get_anim_pose_at_frame(0, unreal.AnimPoseEvaluationOptions())
        mx = 0.0
        for bn in [str(x) for x in p.get_bone_names()]:
            try:
                s = p.get_ref_bone_pose(bn).scale3d
                mx = max(mx, abs(s.x), abs(s.y), abs(s.z))
            except Exception:  # noqa: BLE001
                pass
        return round(mx, 6)
    except Exception as exc:  # noqa: BLE001
        note("frame0", type(exc).__name__)
        return "EXC"


def folder():
    try:
        return sorted(str(x).split("/")[-1].split(".")[0]
                      for x in unreal.EditorAssetLibrary.list_assets(T, recursive=False,
                                                                   include_folder=False))
    except Exception as exc:  # noqa: BLE001
        note("list_assets", type(exc).__name__)
        return "EXC"


ead = unreal.EditorAssetLibrary

# ---- step 3 analogue: fresh import that creates skeleton S2 + the shipped-name anims ----
BASE = "ACore"
BASE_SKEL = T + "/" + BASE + "_Skeleton"
BASE_ANIMS = [T + "/" + BASE + "GN_Endo_GN_" + s for s in SUF]
out("--- step3: import %s (fresh, mesh+anims) -> skeleton S2 + 4 anims" % BASE)
imp(CMANIM2, BASE, True)
S2 = unreal.load_asset(BASE_SKEL)
res["t"]["step3"] = {
    "skel": ptr(S2), "exists": bool(ead.does_asset_exist(BASE_SKEL)),
    "anim_frame0": [frame0(a) for a in BASE_ANIMS],
    "anim_skels": [skel_of(a) for a in BASE_ANIMS],
}
out("   S2=%s" % res["t"]["step3"]["skel"])
out("   anim frame0 max scale (want 1.0): %s" % res["t"]["step3"]["anim_frame0"])

# ---- step 3b: delete the junk mesh; control that the SKELETON survives ---------------
out("--- step3b: delete the junk mesh %s (mesh deletion must NOT kill its skeleton)" % (T + "/" + BASE))
try:
    ead.delete_asset(T + "/" + BASE)
except Exception as exc:  # noqa: BLE001
    note("step3b", type(exc).__name__)
res["t"]["step3b"] = {
    "mesh_exists": bool(ead.does_asset_exist(T + "/" + BASE)),
    "skel_survived": bool(ead.does_asset_exist(BASE_SKEL)),
    "anims_survived": [bool(ead.does_asset_exist(a)) for a in BASE_ANIMS],
}
out("   mesh_exists=%s skel_survived=%s anims_survived=%s"
    % (res["t"]["step3b"]["mesh_exists"], res["t"]["step3b"]["skel_survived"],
       res["t"]["step3b"]["anims_survived"]))

# ---- step 4 analogue: rename S2 onto a FREED path (the live skeleton path) ----------
SHIPPED_SKEL = T + "/Freed_Skeleton"
out("--- step4: rename S2 %s -> %s (freed path)" % (BASE_SKEL, SHIPPED_SKEL))
try:
    r4 = ead.rename_asset(BASE_SKEL, SHIPPED_SKEL)
except Exception as exc:  # noqa: BLE001
    note("step4", "%s: %s" % (type(exc).__name__, exc))
    r4 = "EXC"
res["t"]["step4"] = {
    "ret": str(r4), "dst": bool(ead.does_asset_exist(SHIPPED_SKEL)),
    "anim_skels_after": [skel_of(a) for a in BASE_ANIMS],
}
out("   ret=%s dst=%s anim_skels_now=%s" % (r4, res["t"]["step4"]["dst"],
                                            res["t"]["step4"]["anim_skels_after"]))

# ---- step 5: THE CRUX. import as mesh-only into a dest whose <dest>_Skeleton == S2's path
#      Dest "Freed" => <dest>_Skeleton == /Game/TempW35p/Freed_Skeleton == S2 (renamed).
DEST = "Freed"
MESH = T + "/" + DEST
out("--- step5 CRUX: import mesh-only at dest %s, where %s_Skeleton already holds S2" % (DEST, DEST))
imp(CM36, DEST, False)
res["t"]["step5"] = {
    "mesh_exists": bool(ead.does_asset_exist(MESH)),
    "skel_exists": bool(ead.does_asset_exist(SHIPPED_SKEL)),
    "mesh_skel": skel_of(MESH),
    "anim_exists": [bool(ead.does_asset_exist(a)) for a in BASE_ANIMS],
    "anim_skels_after": [skel_of(a) for a in BASE_ANIMS],
}
out("   mesh_exists=%s skel_exists=%s" % (res["t"]["step5"]["mesh_exists"],
                                          res["t"]["step5"]["skel_exists"]))
out("   mesh.skel_now=%s   (want %s)" % (res["t"]["step5"]["mesh_skel"], SHIPPED_SKEL))
out("   anims_exist=%s" % res["t"]["step5"]["anim_exists"])
out("   anim_skels_now=%s" % res["t"]["step5"]["anim_skels_after"])

# ---- step 6: does a later import with anims=True at that dest create anims? (T4 rule) -
out("--- step6: import anims=True at the SAME dest (existing mesh) -- does it create anims?")
before = folder()
imp(CMANIM2, DEST, True)
after = folder()
res["t"]["step6"] = {"before": before, "after": after,
                     "new": [x for x in after if x not in before] if isinstance(after, list) else "?"}
out("   new assets: %s" % res["t"]["step6"]["new"])

# ---- verdicts -----------------------------------------------------------------------
reused = res["t"]["step5"]["mesh_skel"] == SHIPPED_SKEL \
    and all(s == SHIPPED_SKEL for s in res["t"]["step5"]["anim_skels_after"])
res["gates"] = {
    "skeleton_survives_mesh_delete": bool(res["t"]["step3b"]["skel_survived"])
    and not res["t"]["step3b"]["mesh_exists"],
    "anims_follow_rename": all(s == SHIPPED_SKEL for s in res["t"]["step4"]["anim_skels_after"]),
    "mesh_import_reused_existing_skeleton": reused,
    "anim_ptrs_severed_by_mesh_import": [s for s in res["t"]["step5"]["anim_skels_after"]
                                         if s in (None, "NOT_LOADED")],
    "anims_created_when_mesh_already_exists": res["t"]["step6"]["new"] not in ([], "?"),
    "final_folder": after,
}
out("VERDICT step5_reuse=%s (True => NO mesh delete, NO C++ re-bind needed)" % reused)
out("GATES %s" % json.dumps(res["gates"], default=str))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % res["errors"])
out("PROBE_W35P_DONE wrote %s" % OUT)
