"""w115_import2.py -- reimport the FBX onto the project's OWN skeleton, at scale 1.0.

WHAT w114 ESTABLISHED, both numbers measured off the assets:

    shipped GN_Grandpa_v43            325.107 cm tall   (legacy bad import)
    fresh import of the same FBX      192.054 cm tall   (matches the source file's 192.1 cm)
    fresh import at scale 0.5906      113.427 cm tall

So the FBX is fine and the imported geometry CAN be right -- the shipped asset simply holds a mesh
1.69x its rig, and w98 hid that by scaling the component to 0.5906 (rig -> 91.6 cm, character ->
1.11 m). Nothing about the source art needed changing.

WHAT w114 COULD NOT DO: `FbxSkeletalMeshImportData` has no `skeleton` attribute in 5.8 (recorded in
w114's own options report, not assumed), so each test import created its own skeleton
(`GN_Grandpa_v43b_Skeleton`). A mesh on a different skeleton cannot play the four existing
AnimSequences and cannot be bound to the Chaos cloak, whose SkeletalMeshSoftObjectPathName points at
the project skeleton. The override lives on `FbxImportUI.Skeleton` instead, and this run uses it.

RESULT REQUIRED BEFORE ANY C++ CHANGE, all read back off the saved asset:
  * height ~192 cm, bottom near 0;
  * `skeleton` == /Game/GN_Character/GN_Grandpa_Skeleton (the shared one, not a new copy);
  * the three material slots still resolve to GN_Face / GN_Metal / GN_Cloth.

Then the cloth is bound to section 2 of the NEW mesh (BindClothAssetToSection, which exists for this),
and the census confirms the engine's own GetSectionClothingAsset resolves it.

Writes _staging/w115_import2.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w115_import2.json"
FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
DEST = "/Game/GN_Character"
SKEL_PATH = "/Game/GN_Character/GN_Grandpa_Skeleton"
NAME = "GN_Grandpa_v43b"
NEW_PATH = DEST + "/" + NAME
CLOTH = "/Game/GN_Character/CA_GN_Cloak"

R = {"phase": "run", "errors": [], "steps": {}}


def L(m):
    unreal.log("[W115] " + str(m))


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


# ------------------------------------------------------------------ clean slate
try:
    eal = unreal.EditorAssetLibrary
    for stale in (NEW_PATH, "/Game/GN_Character/GN_Grandpa_v43b_Skeleton",
                  "/Game/GN_Character/GN_Grandpa_v43c",
                  "/Game/GN_Character/GN_Grandpa_v43c_Skeleton",
                  "/Game/GN_Character/GN_Grandpa_v43_probeA"):
        if eal.does_asset_exist(stale):
            R["steps"].setdefault("deleted", []).append(stale)
            eal.delete_asset(stale)
    L("deleted stale: %s" % json.dumps(R["steps"].get("deleted", [])))
except Exception:
    import traceback
    R["errors"].append("cleanup: " + traceback.format_exc()[-300:])

# ------------------------------------------------------------------ import onto the shared skeleton
try:
    skel = unreal.EditorAssetLibrary.load_asset(SKEL_PATH)
    R["skeleton_loaded"] = skel is not None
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
    ui.import_animations = False
    ui.import_materials = True
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    opts = {}
    # `import_uniform_scale` on the mesh data is the only one of these known to exist (w114).
    for obj, key, label, val in (
            (ui.skeletal_mesh_import_data, "import_uniform_scale", "mesh.import_uniform_scale", 1.0),
            (ui.skeletal_mesh_import_data, "import_morph_targets", "mesh.import_morph_targets", False),
            (ui, "skeleton", "ui.skeleton", skel),
            (ui, "create_physics_asset", "ui.create_physics_asset", False)):
        if val is None:
            opts[label] = "skipped (None)"
            continue
        try:
            setattr(obj, key, val)
            opts[label] = "set"
        except Exception as e:
            opts[label] = "refused: " + str(e)[:130]
    R["steps"]["options"] = opts
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    R["steps"]["imported"] = True
    L("OPTIONS " + json.dumps(opts))
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-700:]
    R["errors"].append("import")

# ------------------------------------------------------------------ read it back
try:
    unreal.EditorAssetLibrary.unload_asset(NEW_PATH)
except Exception:
    pass
mesh = None
try:
    mesh = unreal.EditorAssetLibrary.load_asset(NEW_PATH + "." + NAME)
    R["steps"]["loaded"] = mesh is not None
    if mesh is not None:
        R["steps"]["asset"] = describe(mesh)
        L("ASSET " + json.dumps(R["steps"]["asset"], default=str))
except Exception:
    import traceback
    R["errors"].append("reload: " + traceback.format_exc()[-400:])

# ------------------------------------------------------------------ bind the cloak to the new mesh
if mesh is not None:
    try:
        failures = ""
        res = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(CLOTH, NEW_PATH, 0, 2, 0, failures)
        R["steps"]["bind"] = str(res)[:1500]
        L("BIND " + str(res)[:600])
    except Exception as e:
        R["steps"]["bind_error"] = str(e)[:600]
        L("BIND RAISED " + str(e)[:300])
    try:
        res = unreal.GNClothAuthorLibrary.census_cloth_binding(NEW_PATH, 0, 2)
        R["steps"]["census"] = str(res)[:1500]
        L("CENSUS " + str(res)[:600])
    except Exception as e:
        R["steps"]["census_error"] = str(e)[:400]
    try:
        unreal.EditorAssetLibrary.unload_asset(NEW_PATH)
        mesh2 = unreal.EditorAssetLibrary.load_asset(NEW_PATH + "." + NAME)
        R["steps"]["asset_after_bind"] = describe(mesh2)
        L("AFTER BIND " + json.dumps(R["steps"]["asset_after_bind"], default=str))
    except Exception:
        import traceback
        R["errors"].append("reload2: " + traceback.format_exc()[-300:])

a = R.get("steps", {}).get("asset_after_bind") or R.get("steps", {}).get("asset") or {}
b = a.get("bounds", {})
R["verdict"] = {
    "height_cm": b.get("height_cm"),
    "shared_skeleton": (a.get("skeleton") or "") == SKEL_PATH + "." + SKEL_PATH.split("/")[-1],
    "materials_ok": a.get("materials") == ["/Game/GN_Character/GN_Face.GN_Face",
                                           "/Game/GN_Character/GN_Metal.GN_Metal",
                                           "/Game/GN_Character/GN_Cloth.GN_Cloth"],
    "cloth_bound": bool(a.get("clothing")),
}
R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W115] write failed " + traceback.format_exc()[-300:])
