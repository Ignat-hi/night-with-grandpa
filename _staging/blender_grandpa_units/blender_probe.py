"""Blender-side probe: import Art/GN_Grandpa_v43.fbx with default settings and
measure the armature/mesh exactly as the importer produces them.

Prints: Blender version, importer option list, object transforms, per-bone rest
matrix decomposition + world head, mesh world bbox, actions.

Run: blender.exe -b --factory-startup --python-exit-code 2 --python blender_probe.py
"""
import io
import sys

import bpy

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"


def v3(v):
    return "(%s)" % ", ".join("%.6f" % x for x in v)


print("BLENDER %s" % bpy.app.version_string)

rna = bpy.ops.import_scene.fbx.get_rna_type()
print("IMPORTER OPTIONS:")
for p in rna.properties:
    if p.identifier == "rna_type":
        continue
    try:
        d = getattr(p, "default", None)
    except Exception:  # noqa: BLE001
        d = "?"
    print("  %-28s type=%-8s default=%s" % (p.identifier, p.type, d))

bpy.ops.wm.read_factory_settings(use_empty=True)
us = bpy.context.scene.unit_settings
print("SCENE UNITS system=%s scale_length=%s" % (us.system, us.scale_length))

bpy.ops.import_scene.fbx(filepath=FBX)

for ob in list(bpy.context.scene.objects):
    loc, rot, sca = ob.matrix_world.decompose()
    print("OBJ %-24s type=%-8s loc=%s rot_eul=%s scale=%s"
          % (ob.name, ob.type, v3(loc), v3(rot.to_euler()), v3(sca)))
    if ob.type == "ARMATURE":
        arm = ob.data
        print("  ARMATURE bones=%d" % len(arm.bones))
        for b in arm.bones:
            mloc, mrot, msca = b.matrix_local.decompose()
            wh = ob.matrix_world @ b.head_local
            print("  BONE %-14s parent=%-14s local_scale=%s local_loc=%s head_local=%s world_head=%s"
                  % (b.name, b.parent.name if b.parent else "-", v3(msca), v3(mloc),
                     v3(b.head_local), v3(wh)))
    elif ob.type == "MESH":
        me = ob.data
        print("  MESH verts=%d polys=%d uv=%s"
              % (len(me.vertices), len(me.polygons), [u.name for u in me.uv_layers]))
        ws = [ob.matrix_world @ v.co for v in me.vertices]
        if ws:
            xs = [p.x for p in ws]
            ys = [p.y for p in ws]
            zs = [p.z for p in ws]
            print("  WORLD BBOX X[%.6f, %.6f] Y[%.6f, %.6f] Z[%.6f, %.6f] dims=(%.6f, %.6f, %.6f)"
                  % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
                     max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
        print("  GROUPS %d" % len(ob.vertex_groups))

print("ACTIONS %d" % len(bpy.data.actions))
for a in bpy.data.actions:
    print("  ACTION %-40s range=%s fcurves=%d"
          % (a.name, tuple(round(v, 2) for v in a.frame_range), len(a.fcurves)))
print("PROBE DONE")
