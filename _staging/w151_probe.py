"""w151: identify shoe + arm geometry in the repaired FBX.

Read-only. Imports Art/GN_Grandpa_v43.fbx into a factory-empty Blender scene and
reports, per object: vert/poly counts, material slots, bounds, armature modifier.
Then per material index (i.e. GN_Face / GN_Metal / GN_Cloth) reports the bounds of
the faces in that slot, so the shoes (metal) and the cape (cloth) can be separated.

Writes _staging/w151_probe.json
"""
import bpy
import json
import os
import sys

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w151_probe.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

report = {"fbx": FBX, "objects": [], "material_groups": []}

for ob in bpy.data.objects:
    entry = {
        "name": ob.name,
        "type": ob.type,
        "parent": ob.parent.name if ob.parent else None,
        "location": [round(v, 4) for v in ob.location],
        "scale": [round(v, 6) for v in ob.scale],
    }
    if ob.type == "MESH":
        me = ob.data
        entry["verts"] = len(me.vertices)
        entry["polys"] = len(me.polygons)
        entry["materials"] = [m.name if m else None for m in me.materials]
        entry["modifiers"] = [
            {"type": m.type, "object": getattr(getattr(m, "object", None), "name", None)}
            for m in ob.modifiers
        ]
        entry["vertex_groups"] = len(ob.vertex_groups)
        # world-space bounds
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        if xs:
            entry["bounds_local"] = {
                "x": [round(min(xs), 4), round(max(xs), 4)],
                "y": [round(min(ys), 4), round(max(ys), 4)],
                "z": [round(min(zs), 4), round(max(zs), 4)],
            }
        # per material slot bounds
        groups = {}
        for poly in me.polygons:
            mi = poly.material_index
            groups.setdefault(mi, []).append(poly)
        for mi, polys in sorted(groups.items()):
            vids = set()
            for p in polys:
                for vi in p.vertices:
                    vids.add(vi)
            vx = [me.vertices[i].co.x for i in vids]
            vy = [me.vertices[i].co.y for i in vids]
            vz = [me.vertices[i].co.z for i in vids]
            report["material_groups"].append({
                "object": ob.name,
                "material_index": mi,
                "material": (me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else None),
                "polys": len(polys),
                "verts": len(vids),
                "bounds_local": {
                    "x": [round(min(vx), 4), round(max(vx), 4)],
                    "y": [round(min(vy), 4), round(max(vy), 4)],
                    "z": [round(min(vz), 4), round(max(vz), 4)],
                },
            })
    elif ob.type == "ARMATURE":
        entry["bones"] = [b.name for b in ob.data.bones]
        entry["bone_count"] = len(ob.data.bones)
    report["objects"].append(entry)

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("WROTE", OUT)
for o in report["objects"]:
    print(o["type"], o["name"], o.get("verts"), o.get("polys"), o.get("materials"))
for g in report["material_groups"]:
    print("slot", g["material_index"], g["material"], "polys", g["polys"], "z", g["bounds_local"]["z"])
