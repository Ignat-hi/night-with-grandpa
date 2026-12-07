"""w226: the CAPE's OWN skin weights, read from the authored FBX.

WHY. The cloth sheet is the cape's surface, but its weights are not copied from the cape --
`AuthorClothAsset` transfers them with `FTransferBoneWeights(ClosestPointOnSurface)` from a
DynamicMesh3 built from the WHOLE LOD0 body, so a hem vertex whose nearest body triangle is
an ankle inherits that ankle. Measured on the asset (w226 census, `simbone_hist`):

    pelvis:2294 clavicle_L:676 clavicle_R:670 spine_01:500 spine_02:485 spine_03:231
    thigh_R:193 thigh_L:173 foot_L:130@1.00 foot_R:125@1.00 shin_R:101 shin_L:86
    upperarm_R:64 forearm_L:20 upperarm_L:19 forearm_R:14

442 hem vertices at weight 1.00 on feet and shins. The fix under consideration is to restrict
the transfer's SOURCE to the cape's own surface, which only works if the cape's own weights are
sane -- so this reads them from the art instead of assuming.

Also reads slot 1 (the metal body) as a CONTROL: if the histogram function reports feet and
shins there too, the instrument works and the contrast is real. If it reports the same
distribution for both, the instrument is measuring nothing.

Read-only. Writes _staging/w226_cape_weights.json.
"""
import bpy
import json

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w226_cape_weights.json"
FLOOR = 0.01

S = {"source": FBX, "floor": FLOOR, "errors": [], "slots": {}}


def slot_hist(obj, material_index):
    me = obj.data
    faces = [p for p in me.polygons if p.material_index == material_index]
    if not faces:
        return {"faces": 0, "verts": 0, "hist": {}, "error": "no faces in this slot"}
    used = sorted({vi for p in faces for vi in p.vertices})
    names = [g.name for g in obj.vertex_groups]
    counts = {}
    maxw = {}
    unweighted = 0
    for vi in used:
        v = me.vertices[vi]
        got = False
        for g in v.groups:
            if g.weight <= FLOOR:
                continue
            got = True
            name = names[g.group] if g.group < len(names) else "#%d" % g.group
            counts[name] = counts.get(name, 0) + 1
            maxw[name] = max(maxw.get(name, 0.0), g.weight)
        if not got:
            unweighted += 1
    hist = [{"bone": k, "verts": counts[k], "max_weight": round(maxw[k], 3)}
            for k in sorted(counts, key=lambda n: (-counts[n], n))]
    zmin = min(me.vertices[vi].co.z for vi in used) * 100.0
    zmax = max(me.vertices[vi].co.z for vi in used) * 100.0
    return {"faces": len(faces), "verts": len(used), "unweighted": unweighted,
            "z_cm": [round(zmin, 3), round(zmax, 3)], "hist": hist}


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
obj = bpy.data.objects["GN_Grandpa"]
S["vertex_groups"] = [g.name for g in obj.vertex_groups]
S["polygon_count"] = len(obj.data.polygons)

for idx, label in ((2, "cape_slot2"), (1, "metal_slot1"), (0, "face_slot0")):
    try:
        S["slots"][label] = slot_hist(obj, idx)
    except Exception as exc:  # noqa: BLE001 - report, never swallow silently
        S["errors"].append("%s: %s" % (label, exc))
        S["slots"][label] = {"error": str(exc)}

with open(OUT, "w") as fh:
    fh.write(json.dumps(S, indent=1))
print("[w226] wrote", OUT)
for label, rec in S["slots"].items():
    print("[w226]", label, "verts=%s z=%s unweighted=%s"
          % (rec.get("verts"), rec.get("z_cm"), rec.get("unweighted")))
    for row in rec.get("hist", [])[:20]:
        print("        %-14s %5d @ %.2f" % (row["bone"], row["verts"], row["max_weight"]))
