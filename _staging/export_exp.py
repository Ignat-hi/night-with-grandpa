import bpy
import sys

SRC = r'E:\GNight\Art\GN_Grandpa_v43.fbx'
OUT = sys.argv[sys.argv.index('--') + 1]
VARIANT = sys.argv[sys.argv.index('--') + 2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC, ignore_leaf_bones=True, automatic_bone_orientation=False)

# remove helper empties if any
for name in ('Camera', 'Light', 'Cube'):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)

if VARIANT == 'X_meters_bake':
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.context.scene.unit_settings.length_unit = 'METERS'
    kwargs = dict(apply_unit_scale=True, global_scale=1.0)
elif VARIANT == 'Y_cm_bake':
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.context.scene.unit_settings.length_unit = 'CENTIMETERS'
    kwargs = dict(apply_unit_scale=True, global_scale=1.0)
elif VARIANT == 'Z_m_scale100':
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.context.scene.unit_settings.length_unit = 'METERS'
    kwargs = dict(apply_unit_scale=False, global_scale=100.0)
else:
    raise SystemExit('unknown variant')

bpy.context.view_layer.update()
print('=== exporting', OUT, VARIANT, kwargs)
bpy.ops.export_scene.fbx(
    filepath=OUT,
    use_selection=False,
    apply_unit_scale=kwargs['apply_unit_scale'],
    bake_space_transform=False,
    add_leaf_bones=False,
    primary_bone_axis='Y',
    secondary_bone_axis='X',
    bake_anim=True,
    bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=True,
    bake_anim_use_all_actions=True,
    bake_anim_force_startend_keying=True,
    global_scale=kwargs['global_scale'],
    axis_forward='-Z',
    axis_up='Y',
    use_custom_props=False,
)
print('=== done', OUT)
