"""w256_material_map.py -- which material owns which part of Grandpa, measured from the source art.

WHY THIS EXISTS. Three of the four remaining artefacts are questions of the form "which material
and which geometry is that?" -- the boots (do they wear the cloth material?), the shoulder band
(what covers the cape's top rim?) and the face card (is it the photo plane and nothing else?). The
render route was tried three times and cost four editor launches for one usable frame, so these
questions are answered here instead, from Art/GN_Grandpa_v43.fbx, which is data rather than pixels.

WHAT IT MEASURES, and why each number is the answer to a real question:

  * per material: triangle count, vertex count and the exact bounding box. A material whose box
    reaches down to the lowest slab and is wide is a boot; a material confined to the top is a head.
  * a height-slab occupancy table: for 20 equal slabs of the mesh's own height, the share of
    triangles belonging to each material. "Which material is at the bottom" is then a lookup, not
    an impression from an upscaled crop.
  * the radial profile of the shoulder band (z 135..150 cm), per material, so the collar question
    can be stated as a radius rather than a picture.

Scale-free by construction: z is reported both absolute (whatever the FBX units are) and as a
fraction of total height, plus a rescale to a 192 cm capsule.

Run: blender --background --factory-startup --python w256_material_map.py
Writes _staging/w256_material_map.json and prints a summary.
"""

import json
import math

import bpy

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w256_material_map.json"
SLABS = 20

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']

mats = {}
gmin = [1e18] * 3
gmax = [-1e18] * 3
total_tris = 0

for o in meshes:
    me = o.data
    mw = o.matrix_world
    for p in me.polygons:
        mi = p.material_index
        if mi < len(me.materials) and me.materials[mi] is not None:
            name = me.materials[mi].name
        else:
            name = "<none>"
        d = mats.setdefault(name, {"tris": 0, "verts": set(),
                                   "min": [1e18, 1e18, 1e18], "max": [-1e18, -1e18, -1e18]})
        d["tris"] += 1
        total_tris += 1
        for vi in p.vertices:
            v = mw @ me.vertices[vi].co
            d["verts"].add((o.name, vi))
            for k in range(3):
                d["min"][k] = min(d["min"][k], (v.x, v.y, v.z)[k])
                d["max"][k] = max(d["max"][k], (v.x, v.y, v.z)[k])
                gmin[k] = min(gmin[k], (v.x, v.y, v.z)[k])
                gmax[k] = max(gmax[k], (v.x, v.y, v.z)[k])

height = gmax[2] - gmin[2]
scale_to_192 = 192.0 / height if height > 1e-9 else None

# slab occupancy, measured on triangle centroids
slab_h = height / SLABS if height > 1e-9 else 1.0
occupancy = [dict() for _ in range(SLABS)]
for o in meshes:
    me = o.data
    mw = o.matrix_world
    for p in me.polygons:
        mi = p.material_index
        name = me.materials[mi].name if (mi < len(me.materials) and me.materials[mi]) else "<none>"
        c = mw @ p.center
        idx = int((c.z - gmin[2]) / slab_h)
        idx = max(0, min(SLABS - 1, idx))
        occupancy[idx][name] = occupancy[idx].get(name, 0) + 1

# radial profile of the shoulder band, per material (radius from the mesh's own vertical axis)
band_lo, band_hi = gmin[2] + 0.68 * height, gmin[2] + 0.80 * height
radial = {}
for o in meshes:
    me = o.data
    mw = o.matrix_world
    for p in me.polygons:
        mi = p.material_index
        name = me.materials[mi].name if (mi < len(me.materials) and me.materials[mi]) else "<none>"
        c = mw @ p.center
        if band_lo <= c.z <= band_hi:
            r = math.hypot(c.x, c.y)
            e = radial.setdefault(name, {"n": 0, "r_max": 0.0, "r_sum": 0.0})
            e["n"] += 1
            e["r_max"] = max(e["r_max"], r)
            e["r_sum"] += r

report = {
    "fbx": FBX,
    "objects": [o.name for o in meshes],
    "total_tris": total_tris,
    "bbox_min": [round(v, 4) for v in gmin],
    "bbox_max": [round(v, 4) for v in gmax],
    "height_raw": round(height, 4),
    "scale_to_192": round(scale_to_192, 6) if scale_to_192 else None,
    "materials": {},
    "slabs": [],
    "shoulder_band_raw_z": [round(band_lo, 4), round(band_hi, 4)],
    "shoulder_band_192_z": [round((band_lo - gmin[2]) * scale_to_192, 2),
                            round((band_hi - gmin[2]) * scale_to_192, 2)] if scale_to_192 else None,
    "radial_in_band_192": {},
}

for name, d in sorted(mats.items(), key=lambda kv: -kv[1]["tris"]):
    report["materials"][name] = {
        "tris": d["tris"],
        "verts": len(d["verts"]),
        "z_raw": [round(d["min"][2], 4), round(d["max"][2], 4)],
        "z_192_above_floor": [round((d["min"][2] - gmin[2]) * scale_to_192, 2),
                              round((d["max"][2] - gmin[2]) * scale_to_192, 2)] if scale_to_192 else None,
        "xy_raw": [[round(d["min"][0], 3), round(d["min"][1], 3)],
                   [round(d["max"][0], 3), round(d["max"][1], 3)]],
    }

for i, occ in enumerate(occupancy):
    tot = sum(occ.values()) or 1
    report["slabs"].append({
        "slab": i,
        "z_192": [round(i * height / SLABS * scale_to_192, 1),
                  round((i + 1) * height / SLABS * scale_to_192, 1)] if scale_to_192 else None,
        "share": {k: round(100.0 * v / tot, 1) for k, v in sorted(occ.items(), key=lambda kv: -kv[1])},
    })

for name, e in radial.items():
    report["radial_in_band_192"][name] = {
        "tris": e["n"],
        "r_max_192": round(e["r_max"] * scale_to_192, 2) if scale_to_192 else None,
        "r_mean_192": round(e["r_sum"] / e["n"] * scale_to_192, 2) if scale_to_192 and e["n"] else None,
    }

with open(OUT, "w") as fh:
    fh.write(json.dumps(report, indent=1))

print("=" * 78)
print("w256 material map -- %d tris across %d mesh object(s)" % (total_tris, len(meshes)))
print("objects        : %s" % ", ".join(report["objects"]))
print("bbox raw       : min %s  max %s" % (report["bbox_min"], report["bbox_max"]))
print("height raw     : %.4f   -> scale to a 192 cm capsule: %.6f" % (height, scale_to_192 or 0))
print("-" * 78)
for name, m in report["materials"].items():
    print("%-24s tris %6d  verts %6d  z(192) %8s  xy_raw %s"
          % (name, m["tris"], m["verts"], m["z_192_above_floor"], m["xy_raw"]))
print("-" * 78)
print("slab occupancy (share of triangles per material):")
for s in report["slabs"]:
    print("  z(192) %6.1f..%-6.1f  %s" % (s["z_192"][0], s["z_192"][1],
                                          ", ".join("%s %.0f%%" % (k, v) for k, v in s["share"].items())))
print("-" * 78)
print("shoulder band z(192) %s" % (report["shoulder_band_192_z"],))
for name, e in report["radial_in_band_192"].items():
    print("  %-24s tris %5d  r_max %.2f cm  r_mean %.2f cm" % (name, e["tris"], e["r_max_192"], e["r_mean_192"]))
print("=" * 78)
print("WROTE " + OUT)
