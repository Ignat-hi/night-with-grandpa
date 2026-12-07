"""W94 assign materials + physics asset to the rebuilt GN_Grandpa_v43 mesh."""
import io
import sys
import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EAD = unreal.EditorAssetLibrary
DEST = "/Game/GN_Character"
mesh = EAD.load_asset(DEST + "/GN_Grandpa_v43")
mats = [EAD.load_asset(m) for m in (DEST + "/GN_Face", DEST + "/GN_Metal", DEST + "/GN_Cloth")]
for i, m in enumerate(mats):
    print("mat %d loaded:" % i, m.get_path_name() if m else None)
slots = mesh.get_editor_property("materials")
print("slots:", len(slots))
for i, slot in enumerate(slots):
    slot.set_editor_property("material_interface", mats[i])
mesh.set_editor_property("materials", slots)
phys = EAD.load_asset(DEST + "/GN_Grandpa_PhysicsAsset")
mesh.set_editor_property("physics_asset", phys)
print("save ok:", EAD.save_asset(DEST + "/GN_Grandpa_v43", only_if_is_dirty=False))
mesh = EAD.load_asset(DEST + "/GN_Grandpa_v43")
for i, slot in enumerate(mesh.get_editor_property("materials")):
    mi = slot.get_editor_property("material_interface")
    print("slot %d:" % i, mi.get_path_name() if mi else None)
print("physics asset:", mesh.get_editor_property("physics_asset"))
