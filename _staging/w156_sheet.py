"""w156: what is GN_CloakCloth_sim.fbx, and can it be the cape that is drawn?

The header of GNClothCollectionAuthor.h says the cloth sim mesh is a STANDALONE sheet of
4,586 used verts that shares no vertex order with GN_Grandpa. If that sheet is what the
sections-bound cloth asset renders, then the drawn cloak is NOT Art/GN_Grandpa_v43.fbx and
every FBX-level measurement of the cape describes something else. The in-game frames have a
pointed hood, so the discriminator is simple: does this sheet contain the hood?

Reports bounds, counts and the z histogram, then writes the same numbers for the FBX's cloth
slot next to it so the two can be compared directly.

Writes _staging/w156_sheet.json
"""
import bpy
import json
import os

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"
FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w156_sheet.json"

out = {}


def bounds_of(objs):
    xs, ys, zs = [], [], []
    for ob in objs:
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            xs.append(w.x * 100)
            ys.append(w.y * 100)
            zs.append(w.z * 100)
    if not xs:
        return None
    return {"x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)]}


# ---------------- the sim sheet
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SHEET)
mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
out["sheet"] = {
    "file": SHEET,
    "objects": [{"name": o.name, "verts": len(o.data.vertices),
                 "polys": len(o.data.polygons),
                 "materials": [m.name if m else None for m in o.data.materials]}
                for o in mesh_objs],
    "total_verts": sum(len(o.data.vertices) for o in mesh_objs),
    "total_polys": sum(len(o.data.polygons) for o in mesh_objs),
    "bounds_cm": bounds_of(mesh_objs),
    "armatures": [o.name for o in bpy.data.objects if o.type == "ARMATURE"],
}

# z histogram in 20 cm bands -> shows whether a hood (z>150) is present
b = out["sheet"]["bounds_cm"]
hist = {}
for ob in mesh_objs:
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        band = int((w.z * 100) // 20) * 20
        hist[band] = hist.get(band, 0) + 1
out["sheet"]["z_hist_20cm"] = {str(k): hist[k] for k in sorted(hist)}

# ---------------- the FBX cloth slot, same measure
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = bpy.data.objects["GN_Grandpa"]
me = ob.data
cloth_verts = set()
for p in me.polygons:
    if p.material_index == 2:
        for vi in p.vertices:
            cloth_verts.add(vi)
xs = [me.vertices[i].co.x * 100 for i in cloth_verts]
ys = [me.vertices[i].co.y * 100 for i in cloth_verts]
zs = [me.vertices[i].co.z * 100 for i in cloth_verts]
hist2 = {}
for i in cloth_verts:
    band = int((me.vertices[i].co.z * 100) // 20) * 20
    hist2[band] = hist2.get(band, 0) + 1
out["fbx_cloth"] = {
    "file": FBX,
    "verts": len(cloth_verts),
    "polys": sum(1 for p in me.polygons if p.material_index == 2),
    "bounds_cm": {"x": [round(min(xs), 2), round(max(xs), 2)],
                  "y": [round(min(ys), 2), round(max(ys), 2)],
                  "z": [round(min(zs), 2), round(max(zs), 2)]},
    "z_hist_20cm": {str(k): hist2[k] for k in sorted(hist2)},
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)

print("=== sim sheet ===")
print(json.dumps(out["sheet"], indent=1)[:1200])
print("=== fbx cloth slot ===")
print(json.dumps(out["fbx_cloth"], indent=1)[:1200])
print("WROTE", OUT)
