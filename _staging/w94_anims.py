"""W94 anims: reimport mesh+skeleton+anims from the cm FBX that carries all 100s fixed.

Why: the shipped GN_Grandpa_Anim_* assets were imported from the ORIGINAL FBX, whose four
clips carry `Lcl Scaling` = 100 on GN_Endo (the armature root). Whatever pose the shift
produces, the skinning is 100x off and the Chaos cloth pins land 100x off-seat -- the
"very broken animations" the owner reported. The cm pipeline fixes that:
   * vertices rescaled x100 (same mesh, same vertex order)
   * animation translation channels rescaled x100 (meters -> cm)
   * GN_Endo scale curves rescaled to 1.0 and its static rotation zeroed
   * skeleton reads bones scale == 1.0 in the import probe

Procedure:
   1) delete the four stale AnimSequence assets that contain the bad curves
   2) import cmanim3 with destination_name=GN_Grandpa_v43 (reuses mesh+skeleton packages,
      creates four new AnimSequence packages)
   3) rename the four new sequences to the paths the C++/Blueprints expect
   4) re-assign the physics asset and the three material slots (the re-import drops them)
   5) verify gates
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/GN_Character"
NAME = "GN_Grandpa_v43"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
OUT = r"E:\GNight\_staging\w94_anims.json"

EAD = unreal.EditorAssetLibrary

STALE = [DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Charge",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Grab",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Idle",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Walk"]

for p in STALE:
    ok = EAD.delete_asset(p)
    print("delete", p, "->", ok)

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
task.set_editor_property("save", True)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
print("import done")

listed = sorted(str(x) for x in EAD.list_assets(DEST, False, False))
print("assets in GN_Character:", json.dumps(listed))

# find the freshly created sequences (they carry the GN_Endo|GN_Endo| prefix stripped by UE)
NEW_ANIMS = {
    "GN_Grandpa_Anim_GN_Endo_GN_Charge": NAME + "GN_Endo_GN_Charge",
    "GN_Grandpa_Anim_GN_Endo_GN_Grab":   NAME + "GN_Endo_GN_Grab",
    "GN_Grandpa_Anim_GN_Endo_GN_Idle":   NAME + "GN_Endo_GN_Idle",
    "GN_Grandpa_Anim_GN_Endo_GN_Walk":   NAME + "GN_Endo_GN_Walk",
}
for final, imported in NEW_ANIMS.items():
    src = DEST + "/" + imported
    dst = DEST + "/" + final
    a = EAD.load_asset(src)
    print("anim", imported, "loaded:", a is not None)
    if a is not None:
        ok = EAD.rename_asset(src, dst)
        print("   renamed ->", dst, "ok:", ok)

mesh = EAD.load_asset(DEST + "/" + NAME)
b = mesh.get_bounds()
print("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
    b.box_extent.x, b.box_extent.y, b.box_extent.z,
    b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))

mats = ["/Game/GN_Character/GN_Face",
        "/Game/GN_Character/GN_Metal",
        "/Game/GN_Character/GN_Cloth"]
loaded = [EAD.load_asset(m) for m in mats]
slots = mesh.get_editor_property("materials")
for i, slot in enumerate(slots):
    slot.set_editor_property("material_interface", loaded[i])
mesh.set_editor_property("materials", slots)
print("materials:", [m.get_path_name() for m in mesh.get_editor_property("materials")])

phys = EAD.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
print("physics asset loaded:", phys is not None)
mesh.set_editor_property("physics_asset", phys)
EAD.save_asset(DEST + "/" + NAME, only_if_is_dirty=False)
print("saved mesh; physics assigned:", mesh.get_editor_property("physics_asset").get_path_name())

skel = mesh.get_editor_property("skeleton")
print("skeleton:", skel.get_path_name())
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
bad = []
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
        bad.append(bn)
print("bones:", len(names), "bad_scales:", json.dumps(bad))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"ok": True, "n_bones": len(names), "bad_scales": bad}, fh, indent=1)
print("wrote", OUT)
