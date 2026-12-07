import bpy

OUT = r'E:\GNight\_staging\w94_minimal.fbx'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.armature_add(location=(0, 0, 0))
arm = bpy.context.object
arm.name = 'MinimalArm'
arm.data.name = 'MinimalArm'
bpy.context.view_layer.update()

# keep default 1 bone with default name 'Bone'
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 1.0
bpy.context.scene.unit_settings.length_unit = 'METERS'

bpy.ops.export_scene.fbx(
    filepath=OUT,
    use_selection=False,
    apply_unit_scale=True,
    bake_space_transform=False,
    add_leaf_bones=False,
    primary_bone_axis='Y',
    secondary_bone_axis='X',
    bake_anim=False,
    axis_forward='-Z',
    axis_up='Y',
)
print('wrote', OUT)
