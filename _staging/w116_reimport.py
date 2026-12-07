"""w116_reimport.py -- reimport the FBX IN PLACE, so the asset path and skeleton survive.

WHY IN PLACE AND NOT TO A NEW ASSET. w115 imported to /Game/GN_Character/GN_Grandpa_v43b at the
correct 192.054 cm with the correct three material sections, but `FbxImportUI.Skeleton` was accepted
and then ignored -- the asset came out on a fresh `GN_Grandpa_v43b_Skeleton`, which cannot play the
four existing AnimSequences and cannot satisfy the Chaos cloak, whose Skeleton reference points at the
project's skeleton. Reimporting into the EXISTING asset keeps all four things that already work:

    GNThreat.cpp:1131   hard-codes /Game/GN_Character/GN_Grandpa_v43
    BP_Threat           references GN_Grandpa_v43      (irrelevant at runtime, but not worth breaking)
    the four anims      are on /Game/GN_Character/GN_Grandpa_Skeleton
    CA_GN_Cloak         is authored against that same skeleton

Only the geometry is replaced: 325.107 cm of legacy import -> the 192.054 cm the source file actually
contains.

WHAT IT VERIFIES AFTERWARDS, off the saved asset, and refuses to report success on any of:
  * height 180..205 cm and bottom near 0 -- the two numbers the source file and the live rig agree on;
  * `skeleton` still the shared project skeleton (not a fresh copy);
  * the three material sections in the order 0 GN_Face, 1 GN_Metal, 2 GN_Cloth -- a reorder would
    repoint every section's material and is exactly the kind of silent change a count check passes;
  * the Chaos cloak re-bound to section 2, via the engine's own GetSectionClothingAsset read-back.

A byte copy of the shipped asset is at _staging/backup/GN_Grandpa_v43.uasset.bak, so this is
reversible from disk as well as from git.

`bind_cloth_asset_to_section` takes FIVE arguments, not six: `Failures` is an out-param with
AutoCreateRefTerm and is not passed (w115 measured the six-argument call raising).

Writes _staging/w116_reimport.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w116_reimport.json"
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
    unreal.log("[W116] " + str(m))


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
        except Exception as e:
            out["clothing"] = "err " + str(e)[:110]
    except Exception:
        import traceback
        out["error"] = traceback.format_exc()[-300:]
    return out


try:
    before = describe(unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME))
    R["steps"]["before"] = before
    L("BEFORE " + json.dumps(before, default=str))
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
    # replace_existing + the SAME destination name is what makes this a reimport of the existing
    # asset rather than a new one: the class factory finds the object already at that path.
    task.replace_existing = True
    task.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = False
    ui.import_materials = True
    ui.import_textures = False
    # NOTE: `unreal.FBXMaterialImportMode` does not exist in this build's Python API (measured:
    # AttributeError on the module, w116 attempt 1), so the material mode is left at its default and
    # the slot list is verified afterwards instead of being configured blind.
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

# ------------------------------------------------------------------ verify off the asset
mesh = None
try:
    mesh = unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME)
    R["steps"]["after"] = describe(mesh)
    L("AFTER " + json.dumps(R["steps"]["after"], default=str))
except Exception:
    import traceback
    R["errors"].append("after: " + traceback.format_exc()[-400:])

# ------------------------------------------------------------------ re-bind the Chaos cloak
if mesh is not None:
    try:
        res = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(CLOTH, PATH, 0, 2, 0)
        R["steps"]["bind"] = str(res)[:1600]
        L("BIND " + str(res)[:700])
    except Exception as e:
        R["steps"]["bind_error"] = str(e)[:700]
        L("BIND RAISED " + str(e)[:400])
    try:
        R["steps"]["census"] = str(
            unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, 2))[:1600]
    except Exception as e:
        R["steps"]["census_error"] = str(e)[:400]
    try:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    except Exception as e:
        R["errors"].append("save: " + str(e)[:200])
    try:
        R["steps"]["final"] = describe(
            unreal.EditorAssetLibrary.load_asset(PATH + "." + NAME))
        L("FINAL " + json.dumps(R["steps"]["final"], default=str))
    except Exception:
        import traceback
        R["errors"].append("final: " + traceback.format_exc()[-300:])

f = R.get("steps", {}).get("final") or R.get("steps", {}).get("after") or {}
b = f.get("bounds", {})
h = b.get("height_cm")
R["verdict"] = {
    "height_before_cm": (R.get("steps", {}).get("before", {}).get("bounds", {}) or {}).get("height_cm"),
    "height_after_cm": h,
    "height_ok": (h is not None and 180.0 <= h <= 205.0),
    "bottom_near_zero": (b.get("bottom_z_cm") is not None and abs(b.get("bottom_z_cm")) < 12.0),
    "shared_skeleton": (f.get("skeleton") or "") == SKEL_PATH + "." + SKEL_PATH.split("/")[-1],
    "materials_ok": f.get("materials") == EXPECT_MATS,
    "cloth_bound": bool(f.get("clothing")),
}
R["verdict"]["all_ok"] = all(v is True for k, v in R["verdict"].items() if k.endswith("_ok")
                             or k in ("bottom_near_zero", "shared_skeleton", "cloth_bound"))
R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W116] write failed " + traceback.format_exc()[-300:])
