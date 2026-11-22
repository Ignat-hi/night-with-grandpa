"""w299_mats.py -- which material slot does the cloak actually occupy?

WHY. The w298 frames render the garment near-white while the `GN_Cloth` material's albedo
measures 25/255 (dark). Two candidate causes and they need different fixes:

  (a) the garment's faces are in the WRONG slot (the FBX carries GN_Face, GN_Metal,
      GN_Cloth, and 24 Blender groups collapse onto 3 slots -- a mis-mapped group would
      put cloth faces in the face or metal slot, and a pale skin material on a 1.4 m
      sheet is exactly a white shroud);
  (b) the right slot, wrong material (albedo not bound, roughness uniform).

This counts FACES PER MATERIAL SLOT on the staged FBX, and reports the z-range of each
slot's faces so the answer is readable: the garment is z 12.7..144 cm, the hood and head
above it, the endoskeleton inside.

Writes _staging/w299_mats.json.
"""

import json
import sys

import bpy

FBX = r"E:/GNight/_staging/w294_v43_v4.fbx"
OUT = r"E:/GNight/_staging/w299_mats.json"

R = {"fbx": FBX, "errors": [], "slots": [], "objects": []}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)

    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        names = [ms.material.name if ms.material else "<none>" for ms in ob.material_slots]
        counts = {}
        zr = {}
        for poly in me.polygons:
            i = poly.material_index
            counts[i] = counts.get(i, 0) + 1
            zs = [me.vertices[v].co.z for v in poly.vertices]
            lo, hi = min(zs), max(zs)
            if i not in zr:
                zr[i] = [lo, hi]
            else:
                zr[i][0] = min(zr[i][0], lo)
                zr[i][1] = max(zr[i][1], hi)
        rec = {
            "object": ob.name,
            "verts": len(me.vertices),
            "polys": len(me.polygons),
            "slot_names": names,
            "faces_per_slot": {str(k): v for k, v in sorted(counts.items())},
            "z_range_per_slot_cm": {
                str(k): [round(v[0] * 100.0, 2), round(v[1] * 100.0, 2)] for k, v in sorted(zr.items())
            },
        }
        R["objects"].append(rec)

    # flatten: slot name -> face count across every mesh
    agg = {}
    for rec in R["objects"]:
        for idx_s, n in rec["faces_per_slot"].items():
            idx = int(idx_s)
            nm = rec["slot_names"][idx] if idx < len(rec["slot_names"]) else "<oob>"
            agg[nm] = agg.get(nm, 0) + n
    R["slots"] = [{"name": k, "faces": v} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]

    print("W299 slots: " + json.dumps(R["slots"]))
    for rec in R["objects"]:
        print("W299 %s verts=%d polys=%d" % (rec["object"], rec["verts"], rec["polys"]))
        print("W299   names=%s" % json.dumps(rec["slot_names"]))
        print("W299   faces=%s" % json.dumps(rec["faces_per_slot"]))
        print("W299   z_cm=%s" % json.dumps(rec["z_range_per_slot_cm"]))


try:
    main()
    R["phase"] = "done"
except Exception as e:
    import traceback
    R["errors"].append(traceback.format_exc()[-2000:])
    R["phase"] = "failed"
    print("W299 FAILED: %s" % e)

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
sys.exit(0)
