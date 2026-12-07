"""W94 cm: import cmanim candidates into /Game/TempW94cm and compare bounds + scales."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94cm"
CANDIDATES = [
    ("CM3", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.fbx"),
    ("CM2", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim2.fbx"),
    ("CM", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim.fbx"),
    ("CM36", r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.fbx"),
]
OUT = r"E:\GNight\_staging\w94_cm_probe.json"

EAD = unreal.EditorAssetLibrary

res = {}

for tag, fbx in CANDIDATES:
    name = "Probe94_" + tag
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    listed = [str(x) for x in EAD.list_assets(DEST, True, False)]
    files = [p for p in listed if name in p]
    print(tag, "imported:", json.dumps(files))
    entry = {"fbx": fbx, "files": files, "errors": []}
    mesh = None
    skel = None
    for p in files:
        if "Skeleton" in p:
            skel = EAD.load_asset(p)
        elif p.endswith("." + name):
            mesh = EAD.load_asset(p)
    if mesh is not None:
        try:
            b = mesh.get_bounds()
            entry["get_bounds"] = {
                "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
                "origin": [b.origin.x, b.origin.y, b.origin.z],
                "sphere": b.sphere_radius,
            }
        except Exception as exc:
            entry["errors"].append("get_bounds: %s" % type(exc).__name__)
    if skel is not None:
        rp = skel.get_reference_pose()
        names = [str(x) for x in rp.get_bone_names()]
        rows = {}
        for bn in names:
            ref = rp.get_ref_bone_pose(bn)
            sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
            rows[bn] = [round(v, 4) for v in (sc.x, sc.y, sc.z)]
        bad = {k: v for k, v in rows.items() if any(abs(c - 1.0) > 1e-3 for c in v)}
        entry["n_bones"] = len(names)
        entry["bad_scales"] = bad
        print(tag, "bones:", len(names), "bad:", json.dumps(bad),
              "bounds:", json.dumps(entry.get("get_bounds")))
    res[tag] = entry

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1)
print("wrote", OUT)
