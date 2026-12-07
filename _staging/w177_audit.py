"""w177_audit.py -- boundary-loop audit, on whichever FBX is passed in.

The w174 repair reported 934 -> 950 boundary edges (+16). The staged file's head band holds two
loops: 94 edges (the face rim's far edge, which the repair created) and 16 edges at x 4.2..6.3 cm,
z 160.2..167.1 cm. Running this on the SOURCE file says whether that 16-loop is pre-existing
geometry or something the repair introduced -- 934 = 840 + 94 leaves no room for a second loop, so
one of those two numbers is wrong and this measures which.

Usage: blender -b -P w177_audit.py -- <fbx path> <out json>
"""

import bpy
import bmesh
import json
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
FBX = argv[0]
OUT = argv[1]
R = {"fbx": FBX}


def log(m):
    print("[w177] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data
slot_names = [m.name if m else "(none)" for m in me.materials]
R["verts"] = len(me.vertices)
R["polys"] = len(me.polygons)
R["slots"] = slot_names
log("%s  verts=%d polys=%d slots=%s" % (FBX.split("/")[-1], len(me.vertices), len(me.polygons), slot_names))

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

bnd = [e for e in bm.edges if len(e.link_faces) == 1]
R["boundary_edges"] = len(bnd)
R["non_manifold"] = sum(1 for e in bm.edges if len(e.link_faces) > 2)
log("boundary=%d non_manifold=%d" % (R["boundary_edges"], R["non_manifold"]))

adj = {}
for e in bnd:
    a, b = e.verts[0].index, e.verts[1].index
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)

seen, loops = set(), []
for start in sorted(adj):
    if start in seen:
        continue
    stack, comp = [start], set()
    seen.add(start)
    while stack:
        cur = stack.pop()
        comp.add(cur)
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    xs = [bm.verts[i].co.x * 100 for i in comp]
    ys = [bm.verts[i].co.y * 100 for i in comp]
    zs = [bm.verts[i].co.z * 100 for i in comp]
    mats = {}
    for i in comp:
        for f in bm.verts[i].link_faces:
            nm = slot_names[f.material_index] if f.material_index < len(slot_names) else "?"
            mats[nm] = mats.get(nm, 0) + 1
    loops.append({
        "verts": len(comp),
        "edges": sum(len(adj[i]) for i in comp) // 2,
        "degrees": sorted({len(adj[i]) for i in comp}),
        "bbox_cm": [round(min(xs), 1), round(max(xs), 1), round(min(ys), 1), round(max(ys), 1),
                    round(min(zs), 1), round(max(zs), 1)],
        "faces_by_slot": mats,
    })
loops.sort(key=lambda d: (-d["edges"], d["bbox_cm"][4]))
R["loops"] = loops
for L in loops:
    log("loop edges=%4d verts=%4d degrees=%s faces=%s bbox=%s" % (
        L["edges"], L["verts"], L["degrees"], L["faces_by_slot"], L["bbox_cm"]))

with open(OUT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
