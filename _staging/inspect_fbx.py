import bpy, math, json, sys

def scale_of(m):
    sx = (sum(m[0][i] * m[0][i] for i in range(3))) ** 0.5
    sy = (sum(m[1][i] * m[1][i] for i in range(3))) ** 0.5
    sz = (sum(m[2][i] * m[2][i] for i in range(3))) ** 0.5
    return round(sx, 4), round(sy, 4), round(sz, 4)

path = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=True, automatic_bone_orientation=False)

print('=== scene ===')
print('unit scale_length:', bpy.context.scene.unit_settings.scale_length)
print('unit system:', bpy.context.scene.unit_settings.system)
print('unit length:', bpy.context.scene.unit_settings.length_unit)
print('filename:', path)

out = []
for obj in bpy.data.objects:
    out.append(f'OBJECT {obj.name} type={obj.type} loc={tuple(round(v,4) for v in obj.location)} scale={tuple(round(v,4) for v in obj.scale)} rot={tuple(round(v,4) for v in obj.rotation_euler)} parent={obj.parent.name if obj.parent else None}')
    if obj.type == 'ARMATURE':
        arm = obj.data
        out.append(f'  armature bones={len(arm.bones)}')
        # rest-matrix scale of each bone (local, relative to parent)
        for b in arm.bones:
            s = scale_of(b.matrix_local)
            tx = tuple(round(v, 4) for v in b.matrix_local.translation)
            if max(s) > 1.001 or min(s) < 0.999:
                out.append(f'  BONE {b.name} local_scale={s} trans={tx} parent={b.parent.name if b.parent else None}')
        # composed (matrix_basis-like? no: use bone.matrix for rest = matrix_local already local)
        pass
    if obj.type == 'MESH':
        bb = obj.bound_box
        mn = tuple(round(min(c[i] for c in bb), 4) for i in range(3))
        mx = tuple(round(max(c[i] for c in bb), 4) for i in range(3))
        out.append(f'  mesh verts={len(obj.data.vertices)} bbox_local_min={mn} max={mx}')

for line in out:
    print(line)

print('=== actions ===')
for act in bpy.data.actions:
    fr = act.frame_range
    print('ACTION', act.name, 'frames=%s..%s' % (fr[0], fr[1]), 'slots=%d' % len(getattr(act, 'slots', [])) if hasattr(act, 'slots') else '')
print('=== done ===')
