"""W94 verify: fresh reload of the rebuilt antagonist family."""
import io
import sys
import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EAD = unreal.EditorAssetLibrary
mesh = EAD.load_asset("/Game/GN_Character/GN_Grandpa_v43")
b = mesh.get_bounds()
print("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
    b.box_extent.x, b.box_extent.y, b.box_extent.z,
    b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
print("physics asset:", mesh.get_editor_property("physics_asset"))
mats = mesh.get_editor_property("materials")
for i, slot in enumerate(mats):
    mi = slot.get_editor_property("material_interface")
    print("slot %d: %s" % (i, mi.get_path_name() if mi else None))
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
print("bones:", len(names), "bad_scales:", bad)
for name in ("GN_Grandpa_Anim_GN_Endo_GN_Idle",):
    a = EAD.load_asset("/Game/GN_Character/" + name)
    if a is not None:
        print("anim", name, "OK -> skeleton", a.get_editor_property("skeleton").get_path_name())
    else:
        print("anim", name, "MISSING")
