"""w114_import.py -- does the FBX import produce a mesh that matches its own skeleton?

THE DISAGREEMENT, BOTH HALVES MEASURED:

    source file (Blender, _staging/w107_fbx.json)   mesh 192.1 cm tall, rig 179.5 cm, root->head 158.0
    shipped asset (w113, get_bounds)                mesh 325.1 cm tall, bottom z 9.5, top z 334.6
    live PIE at component scale 1.0 (w112)          rig root->head 155.05 cm

192 -> 325 is a factor of 1.6924. The skeleton came through at 1:1 (155 vs 158); the mesh did not. So
the asset holds geometry 1.69x its own rig, and every bone-driven thing (the Chaos cloak, the capsule,
melee reach) is inside a mesh it does not match. w98 "fixed" this by scaling the COMPONENT to
192/325.1 = 0.5906, which shrinks the rig to 91.6 cm and leaves the ratio exactly where it was -- it
made the character 1.11 m tall to hide a 1.69x mismatch.

AND THE REF POSE IS NOT THE CAUSE, measured in the same run (w113_sync.json): the sync op reported
`bones_with_scale_not_one = 0, max_abs_scale_minus_one = 0, root_scale_x = 1.0` BEFORE and after,
name/parent lists matching 1:1, and the bounds did not move by a millimetre. The 100x root scale that
this project fought in October is gone from this asset. What remains is the import.

THIS RUN therefore imports the same FBX twice into NEW assets, at two scales, binding both to the
EXISTING skeleton so the rig is shared and unchanged:

    GN_Grandpa_v43b  scale 1.0      -- does a clean import reproduce 325 cm, or 192?
    GN_Grandpa_v43c  scale 0.5906   -- if 1.0 gives 325, this gives 192 and is the sized candidate

Both are new assets. Nothing shipped is touched: GN_Grandpa_v43, its clothing binding, its materials
and its LODs are all read-only here. The comparison is asset bounds against asset bounds, plus the
material slots the import resolved, so "it looks right" is never the argument.

Writes _staging/w114_import.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w114_import.json"
FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
DEST = "/Game/GN_Character"
SKEL_PATH = "/Game/GN_Character/GN_Grandpa_Skeleton"
OLD = "/Game/GN_Character/GN_Grandpa_v43"

R = {"phase": "run", "errors": [], "imports": [], "old": {}}


def L(m):
    unreal.log("[W114] " + str(m))


def bounds_of(mesh):
    out = {}
    try:
        b = mesh.get_bounds()
        out["height_cm"] = round(b.box_extent.z * 2.0, 3)
        out["width_cm"] = round(b.box_extent.x * 2.0, 3)
        out["bottom_z_cm"] = round(b.origin.z - b.box_extent.z, 3)
        out["top_z_cm"] = round(b.origin.z + b.box_extent.z, 3)
        out["origin"] = [round(b.origin.x, 3), round(b.origin.y, 3), round(b.origin.z, 3)]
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
            out["skeleton"] = "err " + str(e)[:100]
        try:
            # SkeletalMesh has no get_material(); the slots live in the reflected
            # `materials` array of FSkeletalMaterial.
            arr = mesh.get_editor_property("materials")
            out["materials"] = [sm.material_interface.get_path_name()
                                if sm.material_interface else None for sm in arr]
        except Exception as e:
            out["materials"] = "err " + str(e)[:100]
        try:
            arr = mesh.get_editor_property("mesh_clothing_assets")
            out["clothing"] = [c.get_path_name() for c in arr] if arr else []
        except Exception as e:
            out["clothing"] = "err " + str(e)[:100]
        try:
            out["lod_count"] = mesh.get_editor_property("lod_info").num_lods
        except Exception:
            pass
    except Exception:
        import traceback
        out["error"] = traceback.format_exc()[-300:]
    return out


def do_import(name, uniform_scale):
    info = {"destination_name": name, "import_uniform_scale": uniform_scale}
    try:
        skel = unreal.EditorAssetLibrary.load_asset(SKEL_PATH)
        info["skeleton_loaded"] = skel is not None
        task = unreal.AssetImportTask()
        task.filename = FBX
        task.destination_path = DEST
        task.destination_name = name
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
        sm = ui.skeletal_mesh_import_data
        # Every option is set through a guard: an option name that does not exist in 5.8 must show up
        # in the report, not abort the import. w114's first attempt died on `combine_meshes`, which is
        # a FbxMeshImportData member and not a FbxSkeletalMeshImportData one.
        wanted = {"import_uniform_scale": uniform_scale,
                  "import_morph_targets": False,
                  "update_skeleton_reference_pose": False}
        applied = {}
        for k, v in wanted.items():
            try:
                setattr(sm, k, v)
                applied[k] = "set"
            except Exception as e:
                applied[k] = "refused: " + str(e)[:120]
        if skel is not None:
            try:
                sm.skeleton = skel
                applied["skeleton"] = "set"
            except Exception as e:
                applied["skeleton"] = "refused: " + str(e)[:120]
        info["options"] = applied
        task.options = ui
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        tools.import_asset_tasks([task])
        info["imported"] = True
        mesh = unreal.EditorAssetLibrary.load_asset(DEST + "/" + name + "." + name)
        info["loaded"] = mesh is not None
        if mesh is not None:
            info.update(describe(mesh))
    except Exception:
        import traceback
        info["fatal"] = traceback.format_exc()[-600:]
        R["errors"].append("import " + name)
    L("%s -> %s" % (name, json.dumps(info.get("bounds"), default=str)))
    R["imports"].append(info)


try:
    old = unreal.EditorAssetLibrary.load_asset(OLD)
    if old is not None:
        R["old"] = describe(old)
        L("OLD " + json.dumps(R["old"].get("bounds"), default=str))
except Exception:
    import traceback
    R["errors"].append("old: " + traceback.format_exc()[-300:])

do_import("GN_Grandpa_v43b", 1.0)
do_import("GN_Grandpa_v43c", 0.5906)

# The verdict, stated so that neither outcome can be read as a pass by accident.
old_h = (R.get("old") or {}).get("bounds", {}).get("height_cm")
b = [i.get("bounds", {}).get("height_cm") for i in R["imports"]]
R["verdict"] = {
    "old_height_cm": old_h,
    "scale1_height_cm": b[0] if len(b) > 0 else None,
    "scale059_height_cm": b[1] if len(b) > 1 else None,
    "import_reproduces_mismatch": (b[0] is not None and old_h is not None
                                   and abs(b[0] - old_h) < 5.0),
    "scaled_import_matches_rig": (b[1] is not None and 180.0 <= b[1] <= 205.0),
}
R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W114] write failed " + traceback.format_exc()[-300:])
