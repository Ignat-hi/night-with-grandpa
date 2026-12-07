"""w152: island map of the GN_Metal slot (the endoskeleton).

Splits the metal faces into connected components (mesh islands) and reports each
island's bounds, so the leg rods, ankle balls, shoe boxes, arms, ribs and skull
become named-by-shape parts. Read-only.

Writes _staging/w152_islands.json
"""
import bpy
import bmesh
import json

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w152_islands.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

ob = bpy.data.objects["GN_Grandpa"]
me = ob.data

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# keep only metal faces
metal_faces = [f for f in bm.faces if f.material_index == 1]
bm.faces.ensure_lookup_table()

# union-find over metal faces sharing a vertex
parent = {}

def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a

def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

for f in metal_faces:
    parent[f.index] = f.index

vert_to_face = {}
for f in metal_faces:
    for v in f.verts:
        vert_to_face.setdefault(v.index, []).append(f.index)

for v, faces in vert_to_face.items():
    first = faces[0]
    for other in faces[1:]:
        union(first, other)

islands = {}
for f in metal_faces:
    r = find(f.index)
    islands.setdefault(r, []).append(f)

out = []
for root, faces in islands.items():
    vids = set()
    for f in faces:
        for v in f.verts:
            vids.add(v.index)
    xs = [bm.verts[i].co.x for i in vids]
    ys = [bm.verts[i].co.y for i in vids]
    zs = [bm.verts[i].co.z for i in vids]
    out.append({
        "faces": len(faces),
        "verts": len(vids),
        "x": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
        "y": [round(min(ys) * 100, 2), round(max(ys) * 100, 2)],
        "z": [round(min(zs) * 100, 2), round(max(zs) * 100, 2)],
        "size_cm": [round((max(xs) - min(xs)) * 100, 2),
                    round((max(ys) - min(ys)) * 100, 2),
                    round((max(zs) - min(zs)) * 100, 2)],
        "centre_cm": [round((max(xs) + min(xs)) / 2 * 100, 2),
                      round((max(ys) + min(ys)) / 2 * 100, 2),
                      round((max(zs) + min(zs)) / 2 * 100, 2)],
    })

out.sort(key=lambda d: -d["verts"])
bm.free()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"metal_islands": len(out), "islands": out}, f, indent=2)

print("metal islands:", len(out))
print(f"{'faces':>6} {'verts':>6}  {'x range':>18} {'y range':>18} {'z range':>18}  centre")
for d in out:
    print(f"{d['faces']:6d} {d['verts']:6d}  "
          f"[{d['x'][0]:7.1f},{d['x'][1]:7.1f}] "
          f"[{d['y'][0]:7.1f},{d['y'][1]:7.1f}] "
          f"[{d['z'][0]:7.1f},{d['z'][1]:7.1f}]  "
          f"({d['centre_cm'][0]:6.1f},{d['centre_cm'][1]:6.1f},{d['centre_cm'][2]:6.1f})")
