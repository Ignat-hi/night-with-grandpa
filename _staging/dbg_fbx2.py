import bpy
import sys

path = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=True, automatic_bone_orientation=False)
obj = bpy.data.objects['GN_Grandpa']
print('verts count', len(obj.data.vertices))
print('min', tuple(round(min(v.co[i] for v in obj.data.vertices), 4) for i in range(3)))
print('max', tuple(round(max(v.co[i] for v in obj.data.vertices), 4) for i in range(3)))
print('bound_box corners')
for i, c in enumerate(obj.bound_box):
    print(i, tuple(round(v, 4) for v in c))
