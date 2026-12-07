"""w185_reimport.py -- put the w174 repaired geometry into the shipped asset, in place, then undo the
ref-pose damage a fresh import causes. Supersedes w144_reimport.py; the body is w144's, unchanged,
because that path is proven. Only the description and the report path differ.

WHAT WAS PROMOTED. Art/GN_Grandpa_v43.fbx now carries the w174 repair (backup .w174bak), which fixed
three named defects and left everything else untouched:

  * FEET. The two 8-vertex foot cuboids are gone. Their soles were pitched in OPPOSITE directions
    (foot.R toe-down 3.34 cm, foot.L toe-up 2.51 cm), one sank to z -2.489 cm, and neither reached
    the ankle cube at z 7.40 cm. Replaced by two mirrored lofted boots: 146 v / 160 f each, flat sole
    at exactly z 0.0000, 24.3 cm long, superellipse rings, heel top z 8.6 cm so the ankle cube
    sockets into it, weighted foot.L / foot.R with a 0.6/0.4 shin blend above z 7.2.
  * SHOULDER GAP. The hood hem was lowered (max -5.4 cm, falloff from z 156.0) to 142.002 cm, under
    the collar crest at 144.02 cm, closing the ragged see-through slit between them. The hood is not
    part of the cloth simulation, so this is a mesh edit and not a re-authored garment.
  * FACE CARD. The plate's 94-vertex border is extruded backward 4.72..7.52 cm so its cut edge passes
    behind the hood's front plane, the rim carries one flat dark atlas UV so it reads as shadow
    instead of the bright "paper edge", and the plate is domed 1.5 cm at its centre (border unmoved)
    so it no longer catches a single flat frontal value.

  A cylindrical bend was tried first and MEASURED WRONG: the w183 slot-ID frame showed GN_Metal wedges
  inside the GN_Face plate, because the metal skull sits within millimetres behind the face and any
  backward motion exposes it. The dome only moves forward, away from the metal.

VERIFIED ON THE STAGED FILE BEFORE PROMOTION (w174 gates, w177/w179/w180/w181 audit, w182 render gate,
w184 export check): verts 25965 -> 26335, polys 40905 -> 41307, boundary edges 934 -> 934 (the rim
closes what it opens), non-manifold 0, flat faces 0, skirt island coordinate-identical (10309 verts),
1 armature / 24 bones / 4 actions with identical names / 23 vertex groups / armature modifier / UVMap /
custom split normals preserved, and materials GN_Face / GN_Metal / GN_Cloth in slots 0 / 1 / 2.

ORDER MATTERS, and this is why the script is not just w116 again:

  1. reimport in place (replace_existing, same destination name) -- keeps asset path, skeleton,
     material sections and the four AnimSequences that GNThreat.cpp loads by path;
  2. `import_animations` stays FALSE: the animations are separate assets and are not being touched;
  3. do NOT re-bind the cloak unconditionally. A reimport preserves the existing clothing wrappers,
     and every `bind_cloth_asset_to_section` call ADDS one and nothing removes it -- the asset went
     2 -> 3 across w116 for exactly that reason. Bind only if the section comes out with no cloak,
     and say which branch ran;
  4. `SyncMeshRefSkeletonToSkeleton` AFTER the import, because a fresh import re-expresses the rig
     with scene-unit conversion (root scale 100) and that is what seats the 128 infinite-mass pins
     26 m from where they belong.

Everything it claims afterwards is read back off the saved asset, and the verdict fails loudly on a
lost skeleton, a reordered material list, a height outside 180..205 cm, a missing cloak, or a root
bone that is still at scale 100.

Writes _staging/w185_reimport.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w185_reimport.json"
FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
DEST = "/Game/GN_Character"
NAME = "GN_Grandpa_v43"
PATH = DEST + "/" + NAME
SKEL_PATH = "/Game/GN_Character/GN_Grandpa_Skeleton"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
EXPECT_MATS = ["/Game/GN_Character/GN_Face.GN_Face",
               "/Game/GN_Character/GN_Metal.GN_Metal",
               "/Game/GN_Character/GN_Cloth.GN_Cloth"]

R = {"phase": "run", "errors": [], "steps": {}}


def L(m):
    unreal.log("[W144] " + str(m))


def bounds_of(mesh):
    out = {}
    try:
        b = mesh.get_bounds()
        out.update({"height_cm": round(b.box_extent.z * 2.0, 3),
                    "width_cm": round(b.box_extent.x * 2.0, 3),
                    "bottom_z_cm": round(b.origin.z - b.box_extent.z, 3),
                    "top_z_cm": round(b.origin.z + b.box_extent.z, 3)})
    except Exception:
        import traceback
        out["error"] = traceback.format_exc()[-300:]
    return out


def describe(mesh):
    out = {}
    if mesh is None:
        return {"mesh": None}
    try:
        out["class"] = mesh.get_class().get_name()
        out["bounds"] = bounds_of(mesh)
        try:
            out["skeleton"] = mesh.get_editor_property("skeleton").get_path_name()
        except Exception as e:
            out["skeleton"] = "err " + str(e)[:110]
        try:
            arr = mesh.get_editor_property("materials")
            out["materials"] = [sm.material_interface.get_path_name()
                                if sm.material_interface else None for sm in arr]
        except Exception as e:
            out["materials"] = "err " + str(e)[:110]
        try:
            arr = mesh.get_editor_property("mesh_clothing_assets")
            out["clothing"] = [c.get_path_name() for c in arr] if arr else []
            out["clothing_count"] = len(out["clothing"])
        except Exception as e:
            out["clothing"] = "err " + str(e)[:110]
    except Exception:
        import traceback
        out["error"] = traceback.format_exc()[-300:]
    return out


def ref_pose_scan(mesh):
    """How many bones in the SKELETON ASSET carry a scale that is not 1.

    ⛔ NOT a measurement of the mesh inline ref pose, and it cannot be made into one from Python:
    `mesh.skeleton` is the USkeleton asset, and in 5.8 that asset's `bone_tree` is TArray<FBoneNode>
    whose members are name / parent_index / translation_retargeting_mode -- there is no `transform`
    member, so both scans returned "BoneNode: Failed to find property 'transform'". Its
    `bones_scale_not_one` key is therefore ABSENT, and `None == 0` evaluated to False, which is how
    the first run of this script reported `root_scale_is_one: False` on a mesh whose root scale the
    sync had just measured at 1.0.

    The authority for the mesh ref pose is the sync's own stage output (`sync_stages`), which is
    measured in C++ off the asset the sync repairs. This function is kept for the record and its
    result is reported as available-or-not, never as a verdict. What it still measures usefully: the
    shared skeleton asset is all scale 1 (`source_skeleton` stage agrees), so 100x cannot be coming
    from there.
    """
    out = {}
    try:
        rs = mesh.get_editor_property("skeleton")
        skel_ok = rs is not None
        out["skeleton_loaded"] = skel_ok
        if skel_ok:
            bones = rs.get_editor_property("bone_tree")
            bad, total, worst = 0, 0, 0.0
            for b in bones:
                total += 1
                t = b.get_editor_property("transform")
                s = t.scale3d
                d = max(abs(s.x - 1.0), abs(s.y - 1.0), abs(s.z - 1.0))
                if d > 1e-4:
                    bad += 1
                    worst = max(worst, d)
            out.update({"bones": total, "bones_scale_not_one": bad,
                        "worst_deviation": round(worst, 6)})
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


try:
    before_mesh = unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME)
    R["steps"]["before"] = describe(before_mesh)
    R["steps"]["ref_pose_before"] = ref_pose_scan(before_mesh)
    L("BEFORE " + json.dumps(R["steps"]["before"], default=str))
except Exception:
    import traceback
    R["errors"].append("before: " + traceback.format_exc()[-300:])

# ------------------------------------------------------------------ reimport in place
try:
    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = False          # the four AnimSequences are separate assets
    ui.import_materials = True
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    opts = {}
    for obj, key, label, val in (
            (ui.skeletal_mesh_import_data, "import_uniform_scale", "mesh.import_uniform_scale", 1.0),
            (ui, "skeleton", "ui.skeleton", unreal.EditorAssetLibrary.load_asset(SKEL_PATH)),
            (ui, "create_physics_asset", "ui.create_physics_asset", False),
            (ui, "auto_compute_lod_distances", "ui.auto_compute_lod_distances", False)):
        try:
            setattr(obj, key, val)
            opts[label] = "set"
        except Exception as e:
            opts[label] = "refused: " + str(e)[:130]
    R["steps"]["options"] = opts
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    R["steps"]["reimported"] = True
    L("OPTIONS " + json.dumps(opts))
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-800:]
    R["errors"].append("reimport")
    L("REIMPORT FAILED " + traceback.format_exc()[-400:])

mesh = None
try:
    mesh = unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME)
    R["steps"]["after"] = describe(mesh)
    L("AFTER " + json.dumps(R["steps"]["after"], default=str))
except Exception:
    import traceback
    R["errors"].append("after: " + traceback.format_exc()[-400:])

# ------------------------------------------------------------------ cloak: keep, do not stack
if mesh is not None:
    try:
        R["steps"]["census_before_bind"] = str(
            unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, 2))[:1200]
        L("CENSUS " + R["steps"]["census_before_bind"][:600])
    except Exception as e:
        R["steps"]["census_before_bind"] = "err " + str(e)[:300]

    bags = R["steps"].get("after", {}).get("clothing") or []
    if bags:
        R["steps"]["bind_branch"] = "kept existing wrappers (%d), NOT re-binding" % len(bags)
    else:
        try:
            res = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(CLOTH, PATH, 0, 2, 0)
            R["steps"]["bind"] = str(res)[:1200]
            R["steps"]["bind_branch"] = "no wrapper survived the reimport; bound section 2"
        except Exception as e:
            R["steps"]["bind_error"] = str(e)[:500]
            R["steps"]["bind_branch"] = "bind raised"
    L("BIND BRANCH " + str(R["steps"]["bind_branch"]))

# ------------------------------------------------------------------ ref pose: undo the 100x
    try:
        res = unreal.GNClothAuthorLibrary.sync_mesh_ref_skeleton_to_skeleton(PATH, SKEL_PATH)
        R["steps"]["sync_return"] = str(res)[:1600]
        # The sync's stages are the authority on the MESH inline ref pose -- they are measured in
        # C++ off the asset the sync repaired, which Python cannot read (`bone_tree` has no
        # `transform` member). Parse them into numbers instead of leaving the struct unreadable.
        stages = {}
        try:
            for st in res.stages:
                def _field(o, *names):
                    for nm in names:
                        v = getattr(o, nm, None)
                        if v is not None:
                            return v
                    return None
                nums = {}
                for pair in (_field(st, "numbers", "Numbers") or []):
                    try:
                        nums[str(pair[0])] = float(pair[1])
                    except Exception:
                        pass
                stages[str(_field(st, "stage", "Stage"))] = {
                    "passed": bool(_field(st, "b_passed", "bPassed")),
                    "numbers": nums,
                    "notes": str(_field(st, "notes", "Notes"))[:200],
                }
        except Exception as e:
            stages = {"parse_error": str(e)[:200]}
        R["steps"]["sync_stages"] = stages
        L("SYNC STAGES " + json.dumps(stages, default=str)[:900])
    except Exception as e:
        R["steps"]["sync_error"] = str(e)[:600]
        L("SYNC RAISED " + str(e)[:400])

    try:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        R["steps"]["saved"] = True
    except Exception as e:
        R["errors"].append("save: " + str(e)[:200])

    try:
        final = unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME)
        R["steps"]["final"] = describe(final)
        R["steps"]["ref_pose_after"] = ref_pose_scan(final)
        L("FINAL " + json.dumps(R["steps"]["final"], default=str))
        L("REF POSE " + json.dumps(R["steps"]["ref_pose_after"], default=str))
    except Exception:
        import traceback
        R["errors"].append("final: " + traceback.format_exc()[-300:])

f = R.get("steps", {}).get("final") or {}
b = f.get("bounds", {})
h = b.get("height_cm")
rp = R.get("steps", {}).get("ref_pose_after") or {}
after_stage = (R.get("steps", {}).get("sync_stages") or {}).get("after") or {}
after_num = after_stage.get("numbers") or {}
# `root_scale_is_one` is read from the sync's `after` stage, which measures the MESH inline ref pose
# in C++. The skeleton-asset scan above cannot see that pose, and its input does not exist in 5.8,
# so it is reported as usable-or-not and never votes.
root_scale_ok = (after_num.get("bones_with_scale_not_one") == 0.0 and
                 abs(float(after_num.get("root_scale_x", 0.0)) - 1.0) < 1e-4)
R["verdict"] = {
    "height_before_cm": (R.get("steps", {}).get("before", {}).get("bounds") or {}).get("height_cm"),
    "height_after_cm": h,
    "height_ok": (h is not None and 180.0 <= h <= 205.0),
    "bottom_near_zero": (b.get("bottom_z_cm") is not None and abs(b.get("bottom_z_cm")) < 12.0),
    "shared_skeleton": (f.get("skeleton") or "") == SKEL_PATH + "." + SKEL_PATH.split("/")[-1],
    "materials_ok": f.get("materials") == EXPECT_MATS,
    "cloth_bound": bool(f.get("clothing")),
    "cloth_wrappers_not_grown": (f.get("clothing_count") is not None and
                                 f.get("clothing_count") <=
                                 (R.get("steps", {}).get("before", {}).get("clothing_count") or 0)),
    "root_scale_is_one": root_scale_ok,
    "sync_stages_all_passed": bool(after_stage.get("passed")) if after_stage else None,
    "ref_pose_scan_usable": not bool(rp.get("error")),
}

R["verdict"]["all_ok"] = all(v is True for k, v in R["verdict"].items()
                             if isinstance(v, bool) and k != "ref_pose_scan_usable")
# `ref_pose_scan_usable` records whether the skeleton-asset scan could read its input at all; it is
# False because USkeleton.bone_tree has no `transform` member in 5.8. It is provenance, not a gate.
R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W144] write failed " + traceback.format_exc()[-300:])
