"""W94 probe: validate the Blender round-trip file for the v43 antagonist.

Imports, for the CURRENT shipping file and the candidate fix, into /Game/TempW94:
  * skeletal + anims, default import settings
Then measures, like probe2:
  * import errors
  * skeleton ref pose scales (all 25 bones)
  * mesh bounds (get_bounds)
  * animations found
save=False: nothing persists.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w94_fixed_probe.json"
DEST = "/Game/TempW94"
ORIG = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
EXP = r"E:\GNight\_staging\w35globals\gn_v43_fixed.fbx"

res = {"errors": [], "imports": {}}
EAD = unreal.EditorAssetLibrary


def out(m):
    unreal.log("[W94] " + str(m))
    print("[W94] " + str(m), flush=True)


specs = [
    ("ORIG_defaults", ORIG, True, True),
    ("FIXED_defaults", EXP, True, True),
    ("ORIG_defaults_noanims", ORIG, True, False),
    ("FIXED_defaults_noanims", EXP, True, False),
]
for name, fbx, skeletal, anims in specs:
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", skeletal)
    ui.set_editor_property("import_animations", anims)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
    name_fb = "Probe94_%s" % name
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name_fb)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    listed = [str(x) for x in EAD.list_assets(DEST, True, False)]
    res["imports"][name] = {
        "fbx": fbx, "anims": anims,
        "files": [p for p in listed if name_fb in p],
    }
    out("imported %s -> %d assets" % (name, len(res["imports"][name]["files"])))

mesh = skel = None
for p in res["imports"]["FIXED_defaults"]["files"]:
    if p.endswith(".%s" % "Probe94_FIXED_defaults") and "Skeleton" not in p:
        mesh = EAD.load_asset(p)
        res["imports"]["FIXED_defaults"]["mesh_path"] = p
    if "Skeleton" in p:
        skel = EAD.load_asset(p)
        res["imports"]["FIXED_defaults"]["skel_path"] = p
if mesh is not None:
    try:
        b = mesh.get_bounds()
        res["imports"]["FIXED_defaults"]["get_bounds"] = {
            "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
            "origin": [b.origin.x, b.origin.y, b.origin.z],
            "sphere": b.sphere_radius,
        }
    except Exception as exc:
        res["errors"].append("get_bounds: %s" % type(exc).__name__)
if skel is not None:
    try:
        rp = skel.get_reference_pose()
        names = [str(x) for x in rp.get_bone_names()]
        rows = {}
        for bn in names:
            ref = rp.get_ref_bone_pose(bn)
            sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
            rows[bn] = [sc.x, sc.y, sc.z]
        bad = {k: v for k, v in rows.items() if any(abs(c - 1.0) > 1e-3 for c in v)}
        res["imports"]["FIXED_defaults"]["n_bones"] = len(names)
        res["imports"]["FIXED_defaults"]["bad_scales"] = bad
        out("EXPZ bones=%d bad_scales=%s" % (len(names), json.dumps(bad)))
    except Exception as exc:
        res["errors"].append("skel: %s" % type(exc).__name__)
else:
    res["errors"].append("EXPZ skeleton not loadable")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote %s" % OUT)
