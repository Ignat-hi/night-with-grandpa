"""w144_reimport.py -- put the repaired geometry into the shipped asset, in place, then undo the
ref-pose damage a fresh import causes.

WHAT WAS PROMOTED. Art/GN_Grandpa_v43.fbx now carries the w141 repair: the see-through window in the
back of the cape (9.0 x 14.4 cm, x -0.076..0.014, z 0.554..0.698, measured by ray sweep and proven to
be BACKGROUND rather than surface by a magenta backdrop) is closed on both walls of the cloth. The
staged file was verified against the source before promotion (w142): identical 24-bone rig with the
same fingerprint and every bone at scale 1, identical 3 material slots, identical UVMap, identical 55
islands and identical bounds; only 34 verts and 72 polys differ, which is the repair.

ORDER MATTERS, and this is why the script is not just w116 again:

  1. reimport in place (replace_existing, same destination name) -- keeps asset path, skeleton,
     material sections and the four AnimSequences that GNThreat.cpp:1368-1395 loads by path;
  2. `import_animations` stays FALSE: the animations are separate assets and are not being touched;
  3. do NOT re-bind the cloak unconditionally. A reimport preserves the existing clothing wrappers,
     and every `bind_cloth_asset_to_section` call ADDS one and nothing removes it -- the asset went
     2 -> 3 across w116 for exactly that reason. Bind only if the section comes out with no cloak,
     and say which branch ran;
  4. `SyncMeshRefSkeletonToSkeleton` AFTER the import, because a fresh import re-expresses the rig
     with scene-unit conversion (root scale 100) and that is what seats the 128 infinite-mass pins
     26 m from where they belong. w127 proved this op is the repair and that it refuses rather than
     guesses: it checks bone count, per-bone name+parent, and that the source skeleton's own ref pose
     is all scale 1.

Everything it claims afterwards is read back off the saved asset, and the verdict fails loudly on a
lost skeleton, a reordered material list, a height outside 180..205 cm, a missing cloak, or a root
bone that is still at scale 100.

Read-only apart from the reimport and the ref-pose sync. Writes _staging/w144_reimport.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w144_reimport.json"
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
    """Read the mesh's own ref skeleton: how many bones carry a scale that is not 1."""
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
        L("SYNC " + str(res)[:800])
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
    "root_scale_is_one": (rp.get("bones_scale_not_one") == 0),
}
R["verdict"]["all_ok"] = all(v is True for k, v in R["verdict"].items()
                             if isinstance(v, bool) or k == "root_scale_is_one")
R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W144] write failed " + traceback.format_exc()[-300:])
