"""W94 cmanim3: import the known-good cm candidate into /Game/TempW94cm and measure gates."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94cm"
NAME = "Probe94_CM3"
FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.fbx"
OUT = r"E:\GNight\_staging\w94_cm3_probe.json"

EAD = unreal.EditorAssetLibrary

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", True)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
listed = [str(x) for x in EAD.list_assets(DEST, True, False)]
print("imported:", json.dumps(listed))

res = {"files": listed, "errors": []}
mesh = None
skel = None
for p in listed:
    if "Skeleton" in p:
        skel = EAD.load_asset(p)
    elif p.endswith("." + NAME):
        mesh = EAD.load_asset(p)
if mesh is not None:
    try:
        b = mesh.get_bounds()
        res["get_bounds"] = {
            "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
            "origin": [b.origin.x, b.origin.y, b.origin.z],
            "sphere": b.sphere_radius,
        }
    except Exception as exc:
        res["errors"].append("get_bounds: %s" % type(exc).__name__)
if skel is not None:
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    rows = {}
    for bn in names:
        ref = rp.get_ref_bone_pose(bn)
        sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
        rot = ref.rotation.rotator()
        rows[bn] = {
            "t": [round(v, 4) for v in (ref.translation.x, ref.translation.y, ref.translation.z)],
            "s": [round(v, 4) for v in (sc.x, sc.y, sc.z)],
            "r": [round(v, 4) for v in (rot.roll, rot.pitch, rot.yaw)],
        }
    bad = {k: v["s"] for k, v in rows.items() if any(abs(c - 1.0) > 1e-3 for c in v["s"])}
    res["n_bones"] = len(names)
    res["bad_scales"] = bad
    res["rows"] = rows
    print("bones:", len(names), "bad_scales:", json.dumps(bad))
    for bn in ("root", "pelvis", "spine_02", "head"):
        v = rows[bn]
        print("  %-10s t=(%9.2f,%9.2f,%9.2f) s=(%9.1f,%9.1f,%9.1f) r=(%6.1f,%6.1f,%6.1f)" % (
            bn, v["t"][0], v["t"][1], v["t"][2], v["s"][0], v["s"][1], v["s"][2], v["r"][0], v["r"][1], v["r"][2]))
else:
    res["errors"].append("skeleton not found")
anims = [p for p in listed if NAME + "GN" in p]
print("anims:", json.dumps(anims))
res["anims"] = anims
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1)
print("wrote", OUT)
