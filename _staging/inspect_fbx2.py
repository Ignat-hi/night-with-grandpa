import bpy, sys

path = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=True, automatic_bone_orientation=False)

print('=== scene units ===')
print('scale_length', bpy.context.scene.unit_settings.scale_length,
      'system', bpy.context.scene.unit_settings.system,
      'unit', bpy.context.scene.unit_settings.length_unit)

for obj in bpy.data.objects:
    print('OBJECT', obj.name, 'loc', tuple(round(v, 4) for v in obj.location),
          'scale', tuple(round(v, 4) for v in obj.scale))
    if obj.type == 'ARMATURE':
        print('  bones:')
        for b in obj.data.bones:
            s = b.matrix_local.to_scale()
            l = b.matrix_local.to_translation()
            print('   BONE %-16s local_loc=(%.4f,%.4f,%.4f) local_scale=(%.4f,%.4f,%.4f) parent=%s' % (
                b.name, l.x, l.y, l.z, s.x, s.y, s.z, b.parent.name if b.parent else '-'))
    if obj.type == 'MESH':
        bb = obj.bound_box
        mn = tuple(round(min(c[i] for c in bb), 4) for i in range(3))
        mx = tuple(round(max(c[i] for c in bb), 4) for i in range(3))
        print('  mesh verts', len(obj.data.vertices), 'bbox', mn, '->', mx)

print('=== actions ===')
for act in bpy.data.actions:
    fr = act.frame_range
    scale_curves = 0
    loc_curves = 0
    other = {}
    def inspect_action(act):
        global scale_curves, loc_curves
        for slot in getattr(act, 'slots', []):
            pass
    # Classic API: iterate fcurves if available
    fcurves = getattr(act, 'fcurves', None)
    if fcurves is not None:
        iters = list(fcurves)
    else:
        iters = []
        for slot in getattr(act, 'slots', []):
            try:
                anim_fcurve_layer = slot
            except Exception:
                pass
    for fc in iters:
        if fc.data_path.endswith(('scale', 'scale_x')) or 'scale' in fc.data_path:
            scale_curves += 1
        elif any(loc in fc.data_path for loc in ['location', 'loc']):
            loc_curves += 1
        key = fc.data_path
        other[key] = other.get(key, 0) + 1
    print('ACTION', act.name, 'frames %.1f..%.1f' % (fr[0], fr[1]),
          'fcurves=%d scale=%d loc=%d' % (len(iters), scale_curves, loc_curves))
    paths = sorted(other.items())
    for k, v in paths[:15]:
        print('    path %s -> %d' % (k, v))
print('=== done ===')
