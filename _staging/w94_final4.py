"""W94 final v4: reimport the antagonist family from cmanim3 (NOT fix3).

WHY v4 EXISTS
-------------
w94_final3 imported gn_v43_fix3.fbx, in which patch_gn_fix3.py zeroed GN_Endo's
rotation (Model + anim curves) from the authored -90 to 0. The anim locals for
every other bone (root ~90 etc.) are AUTHORED relative to GN_Endo=-90
(ORIG's rig), so zeroing GN_Endo rotates every animated frame by +90 deg about
the root. Measured symptoms of the v3 import:
  * get_bounds half=[49.22, 162.55, 66.17] origin=[0, 172.03, -18.68]
    sphere=182.28 (Y-long = lying) vs the mesh-only cm36 import
    half=[35.62, 25.83, 96.03] origin=[1.27, 0.53, 93.54] sphere=105.63 (standing)
  * editor render (Saved/shots/w94_drop2.png, w94_drop4.png): hunched figure
    floating above the ground (arms hanging, cloak draped on shoulders) vs the
    old mesh in the identical harness (Saved/shots/w94_drop5.png): standing
    full white cloak. Geometry/normals/indices are byte-identical between the
    cm36 and fix3 FBX JSONs, so the difference is the rig, not the mesh.
  * cloth sim span still 627.7cm vs the 400cm bar (down from 5934cm once scale
    was fixed, but pins still off-seat by the 90-deg root rotation).

cmanim3 already carries the scale/unit fix from w35_cmanim.py (GN_Endo scale
100->1 on Model + 12 anim S curves, anim translations x100, vertices cm) AND
keeps the authored -90 rotation on GN_Endo (Model + anim). It is the ORIG rig
with only scale/units corrected: the skeleton probes for it read bad_scales={}
(w94_cm_probe.json, CM3).

This script repeats final3's safe sequence (anims -> mesh -> skeleton delete
order, full import, rename skeleton + 4 anims) then:
  * assigns GN_Face/GN_Metal/GN_Cloth via the SkeletalMeshTools toolset route
    (mesh.modify() + new unreal.SkeletalMaterial + mesh.materials = ...), which
    is the ONLY route that survives save+reload (proven in w94_matfix: cold
    readback GN_Face/GN_Metal/GN_Cloth, WorldGrid 0 after)
  * ensures the PhysicsAsset is assigned (already correct in v3)
  * re-points CA_GN_Cloak's Skeleton/PhysicsAsset refs if dangling (they were
    already correct in v3: both pointed at the same paths)
  * re-binds CA_GN_Cloak to section 2 via UGNClothAuthorLibrary
    (BindClothAssetToSection is the only supported route; MeshClothingAssets is
    read-only from Python), with a census before/after
  * prints bounds + bone scales for the standing check (expect sphere ~105)
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/GN_Character"
NAME = "GN_Grandpa_v43"
FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cmanim3.fbx"
OUT = r"E:\GNight\_staging\w94_final4.json"
CLOTH_PATH = DEST + "/CA_GN_Cloak"
PHYS_PATH = DEST + "/GN_Grandpa_PhysicsAsset"
SKEL_PATH = DEST + "/GN_Grandpa_Skeleton"
MESH_PATH = DEST + "/" + NAME

EAD = unreal.EditorAssetLibrary
R = {"errors": []}


def log(m):
    print("[w94final4] %s" % m)


DELETE_LIST = (DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Charge",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Grab",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Idle",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Walk",
               DEST + "/GN_Grandpa_v43",
               DEST + "/GN_Grandpa_Skeleton")

for p in DELETE_LIST:
    log("delete %s -> %s" % (p, EAD.delete_asset(p)))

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
log("import done: %s" % sorted(str(x) for x in EAD.list_assets(DEST, False, False)))

log("rename Skeleton: %s" % EAD.rename_asset(DEST + "/" + NAME + "_Skeleton", SKEL_PATH))

NEW_ANIMS = {
    NAME + "GN_Endo_GN_Charge": "GN_Grandpa_Anim_GN_Endo_GN_Charge",
    NAME + "GN_Endo_GN_Grab": "GN_Grandpa_Anim_GN_Endo_GN_Grab",
    NAME + "GN_Endo_GN_Idle": "GN_Grandpa_Anim_GN_Endo_GN_Idle",
    NAME + "GN_Endo_GN_Walk": "GN_Grandpa_Anim_GN_Endo_GN_Walk",
}
for src_name, dst_name in NEW_ANIMS.items():
    log("rename %s -> %s: %s" % (src_name, dst_name, EAD.rename_asset(DEST + "/" + src_name, DEST + "/" + dst_name)))

mesh = EAD.load_asset(MESH_PATH)
mats = [EAD.load_asset(m) for m in (DEST + "/GN_Face", DEST + "/GN_Metal", DEST + "/GN_Cloth")]
R["mats_loaded"] = [m is not None for m in mats]

# --- materials via the proven toolset route -----------------------------------
sys.path.append(r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python")
from editor_toolset.toolsets import skeletal_mesh as tools_mod
slot_names = tools_mod.SkeletalMeshTools.get_material_slots(mesh)
log("slots: %s" % slot_names)
for slot in slot_names:
    mat = {"GN_Face": mats[0], "GN_Metal": mats[1], "GN_Cloth": mats[2]}.get(slot)
    ok = tools_mod.SkeletalMeshTools.set_material(mesh, slot, mat)
    log("set_material %s -> %s (%s)" % (slot, mat.get_path_name(), ok))
EAD.save_asset(MESH_PATH, only_if_is_dirty=False)
mesh = EAD.load_asset(MESH_PATH)
R["materials_cold"] = [tools_mod.SkeletalMeshTools.get_material(mesh, s).get_path_name() for s in slot_names]
log("materials cold: %s" % R["materials_cold"])

# --- physics --------------------------------------------------------------------
phys = EAD.load_asset(PHYS_PATH)
cur = mesh.get_editor_property("physics_asset")
if not (cur and cur.get_path_name() == phys.get_path_name()):
    mesh.set_editor_property("physics_asset", phys)
    EAD.save_asset(MESH_PATH, only_if_is_dirty=False)
    mesh = EAD.load_asset(MESH_PATH)
R["physics"] = mesh.get_editor_property("physics_asset").get_path_name()
log("physics: %s" % R["physics"])

# --- cloth asset refs -------------------------------------------------------------
cloth = EAD.load_asset(CLOTH_PATH)
skel = EAD.load_asset(SKEL_PATH)
for prop, want in (("skeleton", skel), ("physics_asset", phys)):
    try:
        cur = cloth.get_editor_property(prop)
        if not (cur and cur.get_path_name() == want.get_path_name()):
            cloth.set_editor_property(prop, want)
            log("set cloth %s -> %s" % (prop, want.get_path_name()))
    except Exception as exc:
        log("cloth %s exc: %s" % (prop, exc))
EAD.save_asset(CLOTH_PATH, only_if_is_dirty=False)
cloth = EAD.load_asset(CLOTH_PATH)
R["cloth_skeleton"] = cloth.get_editor_property("skeleton").get_path_name()
R["cloth_phys"] = cloth.get_editor_property("physics_asset").get_path_name()
log("cloth skeleton=%s physics=%s" % (R["cloth_skeleton"], R["cloth_phys"]))

# --- cloth binding (census before/after) -----------------------------------------
lib = unreal.GNClothAuthorLibrary
before = lib.census_cloth_binding(MESH_PATH, 0, 2)
log("census BEFORE: %r" % (before,))
ok, raw = (False, None)
try:
    ok, raw = True, lib.bind_cloth_asset_to_section(CLOTH_PATH, MESH_PATH, 0, 2, 0)
    log("bind: %r" % (raw,))
except Exception as exc:
    R["errors"].append("bind: %s: %s" % (type(exc).__name__, str(exc)[:300]))
after = lib.census_cloth_binding(MESH_PATH, 0, 2)
log("census AFTER: %r" % (after,))
R["census_after"] = repr(after)[:900]

# --- bounds + scales (standing check) --------------------------------------------
mesh = EAD.load_asset(MESH_PATH)
b = mesh.get_bounds()
R["bounds"] = {"half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
               "origin": [b.origin.x, b.origin.y, b.origin.z],
               "sphere": b.sphere_radius}
log("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
    b.box_extent.x, b.box_extent.y, b.box_extent.z,
    b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
bad = []
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
        bad.append(bn)
R["n_bones"] = len(names)
R["bad_scales"] = bad
log("bones: %d bad_scales %s" % (len(names), bad))
for name in ("GN_Grandpa_Anim_GN_Endo_GN_Idle",):
    a = EAD.load_asset(DEST + "/" + name)
    log("anim %s -> skeleton %s" % (name, a.get_editor_property("skeleton").get_path_name() if a else None))

R["ok"] = True
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1)
log("wrote %s errors=%s" % (OUT, R["errors"]))
print("[w94final4] done")
