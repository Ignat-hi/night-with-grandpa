"""Measure one FBX in Blender exactly as the importer produces it.

Prints: Blender version, scene units, object world scales, every bone's rest
matrix_local scale + head (local, world, cm), mesh counts and world bbox, actions.
Run twice (original, candidate) for the before/after tables.

  blender.exe -b --factory-startup --python-exit-code 2 --python blender_measure.py -- <path>
"""
import io
import sys

import bpy

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PATH = argv[0] if argv else r"E:\GNight\Art\GN_Grandpa_v43.fbx"

print("BLENDER %s" % bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
us = bpy.context.scene.unit_settings
print("SCENE UNITS system=%s scale_length=%s" % (us.system, us.scale_length))
print("FILE %s" % PATH)
bpy.ops.import_scene.fbx(filepath=PATH)

for ob in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    loc, rot, sca = ob.matrix_world.decompose()
    print("OBJ %-14s type=%-8s world_scale=(%.8f, %.8f, %.8f) world_loc=(%.6f, %.6f, %.6f)"
          % (ob.name, ob.type, sca.x, sca.y, sca.z, loc.x, loc.y, loc.z))
    if ob.type == "ARMATURE":
        print("  bones=%d" % len(ob.data.bones))
        for b in ob.data.bones:
            mloc, mrot, msca = b.matrix_local.decompose()
            wh = ob.matrix_world @ b.head_local
            print("  BONE %-12s parent=%-12s matrix_local_scale=(%.9f, %.9f, %.9f)"
                  " head_local=(%.6f, %.6f, %.6f) world_head_cm=(%.6f, %.6f, %.6f)"
                  % (b.name, b.parent.name if b.parent else "-", msca.x, msca.y, msca.z,
                     b.head_local.x, b.head_local.y, b.head_local.z,
                     wh.x * 100.0, wh.y * 100.0, wh.z * 100.0))
    elif ob.type == "MESH":
        me = ob.data
        ws = [ob.matrix_world @ v.co for v in me.vertices]
        xs = [p.x for p in ws]
        ys = [p.y for p in ws]
        zs = [p.z for p in ws]
        print("  MESH verts=%d polys=%d uv=%s vgroups=%d modifiers=%s"
              % (len(me.vertices), len(me.polygons), [u.name for u in me.uv_layers],
                 len(ob.vertex_groups), [m.type for m in ob.modifiers]))
        print("  WORLD_BBOX_M  X[%.6f, %.6f] Y[%.6f, %.6f] Z[%.6f, %.6f]"
              % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
        print("  WORLD_BBOX_CM dims=(%.6f, %.6f, %.6f) height_z=%.6f cm"
              % ((max(xs) - min(xs)) * 100.0, (max(ys) - min(ys)) * 100.0,
                 (max(zs) - min(zs)) * 100.0, (max(zs) - min(zs)) * 100.0))

print("ACTIONS %d: %s" % (len(bpy.data.actions), sorted(a.name for a in bpy.data.actions)))
print("MEASURE DONE")
