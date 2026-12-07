"""w158: is the cape's front actually open? Angular coverage per height band.

w157 found 840 boundary edges in 10 loops, every one inside the hem band (z 12.9..27.9 cm),
and two components (skirt z 12.73..144.02, hood z 147.40..189.56). A garment with an open
front MUST have a tall free boundary running up each side of that opening, so the loop
inventory and the frames disagree. One of them is being read wrong.

This settles it without a render: for each 5 cm band of z, take every vertex, compute its
azimuth about the vertical axis through the component's centroid, and report the LARGEST
ANGULAR GAP in the coverage. A closed tube has a small gap (only the sampling step); an
open front shows a persistent gap of tens of degrees across a tall z range.

Also reports the gap direction, so "open at the front" (azimuth ~ -90 deg, i.e. -Y, the
side the shoes point to and the side the camera sees at yaw 0) can be confirmed rather than
assumed, and the radius range per band so a too-wide proxy would be obvious.

Writes _staging/w158_gap.json
"""
import bpy
import json
import math

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w158_gap.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
me = bpy.data.objects["GN_Grandpa"].data

faces = [p for p in me.polygons if p.material_index == 2]
used = sorted({vi for p in faces for vi in p.vertices})
remap = {o: n for n, o in enumerate(used)}
verts = [(me.vertices[i].co.x * 100, me.vertices[i].co.y * 100, me.vertices[i].co.z * 100)
         for i in used]

parent = list(range(len(verts)))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


edges = set()
for p in faces:
    f = [remap[vi] for vi in p.vertices]
    for k in range(len(f)):
        a, b = f[k], f[(k + 1) % len(f)]
        edges.add((a, b) if a < b else (b, a))
for a, b in edges:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

comps = {}
for i in range(len(verts)):
    comps.setdefault(find(i), []).append(i)

out = {"source": FBX, "bands_cm": 5, "components": []}

for root, idxs in sorted(comps.items(), key=lambda kv: -len(kv[1])):
    zs = [verts[i][2] for i in idxs]
    cx = sum(verts[i][0] for i in idxs) / len(idxs)
    cy = sum(verts[i][1] for i in idxs) / len(idxs)
    z0, z1 = min(zs), max(zs)
    bands = []
    z = z0
    while z < z1:
        sel = [verts[i] for i in idxs if z <= verts[i][2] < z + 5.0]
        if len(sel) >= 6:
            angs = sorted(math.degrees(math.atan2(v[1] - cy, v[0] - cx)) % 360.0 for v in sel)
            gap = 0.0
            gap_mid = 0.0
            for k in range(len(angs)):
                a = angs[k]
                b = angs[(k + 1) % len(angs)] + (360.0 if k == len(angs) - 1 else 0.0)
                if b - a > gap:
                    gap = b - a
                    gap_mid = (a + (b - a) / 2.0) % 360.0
            radii = [math.hypot(v[0] - cx, v[1] - cy) for v in sel]
            bands.append({
                "z": [round(z, 1), round(z + 5.0, 1)],
                "n": len(sel),
                "max_gap_deg": round(gap, 1),
                "gap_at_deg": round(gap_mid, 1),
                "r": [round(min(radii), 1), round(max(radii), 1)],
            })
        z += 5.0
    out["components"].append({
        "verts": len(idxs),
        "z": [round(z0, 2), round(z1, 2)],
        "centre_cm": [round(cx, 2), round(cy, 2)],
        "max_gap_overall_deg": max((b["max_gap_deg"] for b in bands), default=0),
        "bands": bands,
    })

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

for ci, c in enumerate(out["components"]):
    print(f"--- component {ci}: {c['verts']} verts  z {c['z']}  centre {c['centre_cm']}"
          f"  max gap {c['max_gap_overall_deg']} deg")
    for b in c["bands"]:
        bar = "#" * int(b["max_gap_deg"] / 2)
        print(f"   z {b['z'][0]:6.1f}-{b['z'][1]:6.1f} n={b['n']:5d} "
              f"gap={b['max_gap_deg']:5.1f} deg at {b['gap_at_deg']:6.1f}  "
              f"r {b['r'][0]:5.1f}-{b['r'][1]:5.1f}  {bar}")
print("WROTE", OUT)
