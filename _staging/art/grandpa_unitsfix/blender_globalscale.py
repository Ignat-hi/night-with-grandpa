"""Import the shipped FBX with explicit global_scale variants and measure.

Shows that an importer-level uniform scale multiplies the WORLD uniformly but
does not remove the per-bone factor stored in the bind data: bone matrix_local
scales stay 1.0 in Blender at every global_scale because Blender folds the node
scale into the object scale -- the discriminating evidence is the raw file.

  blender.exe -b --factory-startup --python-exit-code 2 --python blender_globalscale.py
"""
import io
import sys

import bpy

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

PATH = r"E:\GNight\Art\GN_Grandpa_v43.fbx"

for gs in (1.0, 0.01, 100.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    us = bpy.context.scene.unit_settings
    bpy.ops.import_scene.fbx(filepath=PATH, global_scale=gs)
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    aloc, arot, asca = arm.matrix_world.decompose()
    ws = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
    zs = [p.z for p in ws]
    bones = {b.name: b for b in arm.data.bones}
    def bscale(name):
        b = bones.get(name)
        if b is None:
            return None
        return [round(v, 9) for v in b.matrix_local.decompose()[2]]
    print("GLOBAL_SCALE %-6s units=%s scale_length=%s armature world scale=(%.9f,%.9f,%.9f)"
          " loc=(%.6f,%.6f,%.6f)" % (gs, us.system, us.scale_length,
                                      asca.x, asca.y, asca.z, aloc.x, aloc.y, aloc.z))
    print("   bone rest scale  root=%s pelvis=%s spine_02=%s"
          % (bscale("root"), bscale("pelvis"), bscale("spine_02")))
    print("   mesh world height = %.6f cm   (x global_scale = %.6f)"
          % ((max(zs) - min(zs)) * 100.0, gs))
print("GLOBALSCALE DONE")
