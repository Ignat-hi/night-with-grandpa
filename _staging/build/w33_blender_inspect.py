# W33 Blender inspect (read-only): import v43 FBX headless, dump unit system,
# object scales, armature bone rest data. Writes NOTHING (no .blend, no export).
# Run: blender --background --python w33_blender_inspect.py
import json
import sys

OUT = r"E:\GNight\_staging\w33_blender_inspect.json"

import bpy

res = {"units": {}, "objects": [], "armatures": {}, "errors": []}

us = bpy.context.scene.unit_settings
res["units"] = {"system": us.system, "scale_length": us.scale_length,
                "length_unit": us.length_unit}

bpy.ops.import_scene.fbx(
    filepath=r"E:\GNight\Art\GN_Grandpa_v43.fbx",
    use_anim=False)
res["import_kwargs"] = "defaults except use_anim=False"

for ob in bpy.data.objects:
    res["objects"].append({
        "name": ob.name, "type": ob.type,
        "scale": tuple(round(v, 4) for v in ob.scale),
        "location": tuple(round(v, 4) for v in ob.location),
        "dimensions": tuple(round(v, 4) for v in ob.dimensions)})
    if ob.type == "ARMATURE":
        ad = ob.data
        bones = {}
        for b in ad.bones:
            m = b.matrix_local
            t = m.translation
            s = m.to_scale()
            bones[b.name] = {
                "parent": b.parent.name if b.parent else None,
                "head": tuple(round(v, 4) for v in b.head_local),
                "tail": tuple(round(v, 4) for v in b.tail_local),
                "rest_t": (round(t.x, 4), round(t.y, 4), round(t.z, 4)),
                "rest_s": (round(s.x, 4), round(s.y, 4), round(s.z, 4))}
        res["armatures"][ob.name] = bones

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("W33-INSPECT wrote", OUT, "objects:", len(res["objects"]),
      "armatures:", list(res["armatures"]), flush=True)
