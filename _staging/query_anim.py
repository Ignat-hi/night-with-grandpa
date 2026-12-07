import bpy


def walk_fcurves(act):
    if bpy.app.version >= (4, 0):
        try:
            for layer in act.layers:
                for strip in layer.strips:
                    for chb in strip.channelbags:
                        for fc in chb.fcurves:
                            yield fc
            return
        except Exception:
            pass
    for fc in act.fcurves:
        yield fc


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'E:\GNight\Art\GN_Grandpa_v43.fbx',
                          ignore_leaf_bones=True, automatic_bone_orientation=False)
for act in bpy.data.actions:
    print('===', act.name)
    for fc in walk_fcurves(act):
        if 'scale' in fc.data_path.lower():
            vals = [k.co[1] for k in fc.keyframe_points]
            print('  ', fc.data_path, fc.array_index, 'n=%d first=%s val=%s'
                  % (len(vals), vals[:4], vals[:2]))
for obj in bpy.data.objects:
    print('OBJECT', obj.name, 'type=%s loc=%s rot=%s scale=%s'
          % (obj.type,
             tuple(round(v, 4) for v in obj.location),
             tuple(round(v, 4) for v in obj.rotation_euler),
             tuple(round(v, 4) for v in obj.scale)))

print('DONE')
