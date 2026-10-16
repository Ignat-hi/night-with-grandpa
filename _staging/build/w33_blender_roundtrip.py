# Round-trip check: re-import the REPAIRED file into Blender, read bone data.
# Decides whether the x100 on translations comes from the Blender export
# (file holds 9500) or the UE import (file holds 95, UE multiplies).
import json

import bpy

OUT = r"E:\GNight\_staging\w33_blender_roundtrip.json"
res = {}

bpy.ops.import_scene.fbx(
    filepath=r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx",
    use_anim=False)
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        res["armature_scale"] = tuple(round(v, 3) for v in ob.scale)
        bones = {}
        for b in ob.data.bones:
            bones[b.name] = {
                "head": tuple(round(v, 3) for v in b.head_local),
                "rest_s": tuple(round(v, 3) for v in b.matrix_local.to_scale())}
        res["bones"] = bones
    if ob.type == "MESH" and "Grandpa" in ob.name:
        res["mesh_dim"] = tuple(round(v, 3) for v in ob.dimensions)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("W33-ROUNDTRIP:",
      res.get("armature_scale"),
      {k: v for k, v in list(res.get("bones", {}).items())[:3]},
      res.get("mesh_dim"), flush=True)
