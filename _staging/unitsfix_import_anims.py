import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)
FBX  = r"E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx"
DEST, NAME = "/Game/GN_Character", "GN_Grandpa_v43"
PATH = DEST + "/" + NAME
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
PRE  = r"E:/GNight/_staging/unitsfix_probe_before.json"
OUT  = r"E:/GNight/_staging/unitsfix_import_anims.json"
EAL  = unreal.EditorAssetLibrary
R = {"phase": "run", "errors": [], "steps": {}}

def L(m): unreal.log("[UFX] " + str(m))

STALE = [DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Charge",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Grab",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Idle",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Walk"]
NEW = {"GN_Grandpa_Anim_GN_Endo_GN_Charge": NAME + "GN_Endo_GN_Charge",
       "GN_Grandpa_Anim_GN_Endo_GN_Grab":   NAME + "GN_Endo_GN_Grab",
       "GN_Grandpa_Anim_GN_Endo_GN_Idle":   NAME + "GN_Endo_GN_Idle",
       "GN_Grandpa_Anim_GN_Endo_GN_Walk":   NAME + "GN_Endo_GN_Walk"}

try:
    for p in STALE:
        ok = EAL.delete_asset(p)
        R["steps"].setdefault("delete", {})[p] = bool(ok)
        if not ok:
            raise RuntimeError("delete_asset failed: " + p)

    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True

    ui = unreal.FbxImportUI()
    ui.import_mesh = True          # required: import_mesh=False + animations=True creates NOTHING
    ui.import_as_skeletal = True
    ui.import_animations = True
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
    if opts.get("mesh.update_skeleton_reference_pose") != "set":
        raise RuntimeError("update_skeleton_reference_pose refused")
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    for final, imported in NEW.items():
        src = DEST + "/" + imported
        R["steps"].setdefault("found", {})[src] = bool(EAL.does_asset_exist(src))
        if not R["steps"]["found"][src]:
            raise RuntimeError("expected imported sequence not found: " + src)
    for final, imported in NEW.items():
        ok = EAL.rename_asset(DEST + "/" + imported, final)
        R["steps"].setdefault("rename", {})[final] = bool(ok)
        if not ok:
            raise RuntimeError("rename_asset failed: " + final)

    pre = json.load(open(PRE, encoding="utf-8"))["data"]
    mesh = EAL.load_asset(PATH + "." + NAME)
    mats = [EAL.load_asset(m) for m in pre.get("materials", []) if m]
    slots = mesh.get_editor_property("materials")
    for i, m in enumerate(mats[:len(slots)]):
        slots[i].set_editor_property("material_interface", m)
    mesh.set_editor_property("materials", slots)
    if pre.get("physics_asset"):
        mesh.set_editor_property("physics_asset", EAL.load_asset(pre["physics_asset"]))
    EAL.save_asset(PATH, only_if_is_dirty=False)
    for final in NEW:
        EAL.save_asset(final, only_if_is_dirty=False)
        R["steps"].setdefault("play_length", {})[final] = round(
            EAL.load_asset(final).get_play_length(), 6)
    R["steps"]["saved"] = True
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-1200:]
    R["errors"].append("anims")

try:
    R["steps"]["census"] = {}
    for sec in (0, 1, 2):
        r = unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, sec)
        R["steps"]["census"]["s%d" % sec] = repr(r)
        L("CENSUS s%d %s" % (sec, repr(r)[:800]))
    bound = "CA_GN_Cloak" in R["steps"]["census"]["s2"]
    R["steps"]["section2_bound"] = bound
    if not bound:
        res = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(CLOTH, PATH, 0, 2, 0)
        R["steps"]["bind"] = repr(res)[:1500]
        r2 = unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, 2)
        R["steps"]["census_after_bind"] = repr(r2)
        R["steps"]["section2_bound_after_bind"] = "CA_GN_Cloak" in repr(r2)
    EAL.save_asset(PATH, only_if_is_dirty=False)
except Exception:
    import traceback
    R["errors"].append("census: " + traceback.format_exc()[-600:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
