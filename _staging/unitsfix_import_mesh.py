import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)
FBX  = r"E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx"
DEST, NAME = "/Game/GN_Character", "GN_Grandpa_v43"
PATH = DEST + "/" + NAME
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
OUT  = r"E:/GNight/_staging/unitsfix_import_mesh.json"
EAL  = unreal.EditorAssetLibrary
R = {"phase": "run", "errors": [], "steps": {}}

def L(m): unreal.log("[UFX] " + str(m))

def describe():
    mesh = EAL.load_asset(PATH + "." + NAME)
    if mesh is None:
        return {"mesh": None}
    b = mesh.get_bounds()
    out = {"height_cm": round(b.box_extent.z * 2.0, 4),
           "origin_z_cm": round(b.origin.z, 4),
           "skeleton": (mesh.get_editor_property("skeleton").get_path_name()
                        if mesh.get_editor_property("skeleton") else None),
           "materials": [s.material_interface.get_path_name() if s.material_interface else None
                         for s in mesh.get_editor_property("materials")],
           "clothing": [c.get_path_name()
                        for c in (mesh.get_editor_property("mesh_clothing_assets") or [])]}
    try:
        pa = mesh.get_editor_property("physics_asset")
        out["physics_asset"] = pa.get_path_name() if pa else None
    except Exception as exc:
        out["physics_asset_error"] = str(exc)[:120]
    return out

try:
    R["steps"]["before"] = describe()
    L("BEFORE " + json.dumps(R["steps"]["before"], default=str))

    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True

    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = False
    ui.import_materials = True
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH

    opts = {}
    def setp(obj, key, label, val):
        try:
            setattr(obj, key, val)
            opts[label] = "set"
        except Exception as exc:
            opts[label] = "refused: " + str(exc)[:130]

    setp(ui, "skeleton", "ui.skeleton", EAL.load_asset(SKEL))
    setp(ui, "create_physics_asset", "ui.create_physics_asset", False)
    setp(ui.skeletal_mesh_import_data, "import_uniform_scale",
         "mesh.import_uniform_scale", 1.0)
    setp(ui.skeletal_mesh_import_data, "update_skeleton_reference_pose",
         "mesh.update_skeleton_reference_pose", True)
    R["steps"]["options"] = opts
    L("OPTIONS " + json.dumps(opts))
    if opts.get("mesh.update_skeleton_reference_pose") != "set":
        raise RuntimeError("update_skeleton_reference_pose was refused; the shared skeleton "
                           "would keep the 100x ref pose. Refusing to import.")

    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    R["steps"]["imported"] = True
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-1200:]
    R["errors"].append("import")

try:
    R["steps"]["after"] = describe()
    L("AFTER " + json.dumps(R["steps"]["after"], default=str))
    R["steps"]["skeleton_saved"] = bool(EAL.save_asset(SKEL, only_if_is_dirty=False))
    EAL.save_asset(PATH, only_if_is_dirty=False)
except Exception:
    import traceback
    R["errors"].append("after: " + traceback.format_exc()[-500:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
