"""w143_name_probe.py -- what action name must be set so the exported take name is unchanged?

Measured in w142: a plain round-trip does NOT preserve take names --

    source : GN_Endo|GN_Endo|GN_Charge
    staged : GN_Endo|GN_Endo|GN_Endo|GN_Endo|GN_Charge

Each export appears to add two "GN_Endo|" tokens, so a promoted file would make Unreal's importer
see take names it has never seen and mint new animation assets beside the four that
GNThreat.cpp:1368-1395 loads BY PATH:

    /Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle    (and _Walk / _Charge / _Grab)

Those four are separate packages and would not be broken, but a repair that silently renames the
animations is a repair that has to be explained every time someone looks at the content browser.

So this measures the rule instead of assuming it: rename every action to its LAST token, export,
re-import, and print what comes back.

Nothing is written outside _staging. Run:  blender -b -P w143_name_probe.py
"""

import bpy
import json

ORIG = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
PROBE = r"E:/GNight/_staging/w143_name_probe.fbx"
REPORT = r"E:/GNight/_staging/w143_name_probe.json"

R = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=ORIG)
R["source_actions"] = sorted(a.name for a in bpy.data.actions)

for a in list(bpy.data.actions):
    a.name = a.name.split("|")[-1]
R["renamed_to"] = sorted(a.name for a in bpy.data.actions)

bpy.ops.export_scene.fbx(
    filepath=PROBE, use_selection=False, object_types={"ARMATURE", "MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
    use_space_transform=True, bake_space_transform=False,
    axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
    use_mesh_modifiers=False, use_tspace=False, add_leaf_bones=False,
    primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
    bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
    bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
    path_mode="COPY", embed_textures=False, batch_mode="OFF")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=PROBE)
R["after_roundtrip"] = sorted(a.name for a in bpy.data.actions)
R["matches_source"] = R["after_roundtrip"] == R["source_actions"]

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
