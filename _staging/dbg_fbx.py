import bpy
import sys

path = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=True, automatic_bone_orientation=False)

for obj in bpy.data.objects:
    print('OBJECT %-18s type=%s loc=%s rot=%s scale=%s'
          % (obj.name, obj.type,
             tuple(round(v, 4) for v in obj.location),
             tuple(round(v, 4) for v in obj.rotation_euler),
             tuple(round(v, 4) for v in obj.scale)))
    if obj.type == 'MESH':
        print('   matrix_world diag=', [round(obj.matrix_world[i][i], 4) for i in range(4)])
        vs = list(obj.data.vertices)[:8]
        for i, v in enumerate(vs):
            print('   vert[%d] %s' % (i, tuple(round(c, 4) for c in v.co)))
        bb = obj.bound_box
        mn = tuple(round(min(c[i] for c in bb), 4) for i in range(3))
        mx = tuple(round(max(c[i] for c in bb), 4) for i in range(3))
        print('   bound_box min', mn, 'max', mx)
print('unit scale_length', bpy.context.scene.unit_settings.scale_length)
