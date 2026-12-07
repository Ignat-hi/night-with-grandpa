"""W34 mesh-path bisect: import the repaired file as STATIC mesh + as skeletal,
read both bounds. If static is clean and skeletal is garbage, the skeletal
mesh path (bind/skin) mangles it; if both garbage, the mesh data is bad.
save=False: nothing persists."""
import json
import sys

import unreal

FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx"
DEST = "/Game/TempW33"
OUT = r"E:\GNight\_staging\w34_bisect28.json"


def out(m):
    unreal.log("[W34B] " + str(m))
    print("[W34B] " + str(m), flush=True)


res = {"static": {}, "skeletal": {}, "errors": []}


def do_import(name, skeletal):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", skeletal)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", FBX)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


do_import("Probe_B28_static", False)
do_import("Probe_B28_skel", True)

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
out("listed: %s" % listed)
for p in listed:
    if "Probe_B28_static" in p and "Skeleton" not in p:
        m = ead.load_asset(p)
        if m is not None:
            b = m.get_bounds()
            res["static"] = {"ext": (round(b.box_extent.x, 1),
                                     round(b.box_extent.y, 1),
                                     round(b.box_extent.z, 1)),
                             "org": (round(b.origin.x, 1),
                                     round(b.origin.y, 1),
                                     round(b.origin.z, 1))}
            out("STATIC ext=%s org=%s" % (res["static"]["ext"], res["static"]["org"]))
    if "Probe_B28_skel" in p and "Skeleton" not in p:
        m = ead.load_asset(p)
        if m is not None:
            b = m.get_bounds()
            res["skeletal"] = {"ext": (round(b.box_extent.x, 1),
                                       round(b.box_extent.y, 1),
                                       round(b.box_extent.z, 1)),
                               "org": (round(b.origin.x, 1),
                                       round(b.origin.y, 1),
                                       round(b.origin.z, 1))}
            out("SKELETAL ext=%s org=%s" % (res["skeletal"]["ext"],
                                            res["skeletal"]["org"]))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
