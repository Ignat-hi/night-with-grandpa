"""w129_holes.py -- does the SOURCE mesh have a hole in the cloak, or did Unreal make one?

w119_front_cloak (re-shot after the w127 ref-pose repair) shows a bright window at pelvis height
that reads as a hole THROUGH the garment: through it you can see the ground behind him, at a
distance, which only happens if there is a gap in both the front and the back of the cape. w121
showed the same rectangle before the repair, so it is not a by-product of it.

A garment legitimately has OPEN edges -- the hem, the neck, the front opening, the face hole in the
hood. What it must not have is a CLOSED loop of boundary edges sitting in the middle of a surface:
that is a hole, and it is either authored into the FBX or created downstream.

So this measures boundary loops with their own positions and perimeters, in the source, and does not
look at Unreal at all. A loop at z ~0.85-0.95 m with a ~10 cm perimeter is the hole seen on screen;
no such loop means the hole is manufactured in the import/bind chain and the fix is elsewhere.

Run headless:  blender -b -P w129_holes.py
Writes _staging/w129_holes.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w129_holes.json"

R = {"fbx": FBX, "errors": [], "objects": [], "loops": [], "per_object": []}


def boundary_loops(bm):
    """Connected components of boundary edges (exactly one linked face)."""
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    bset = set(bnd)
    seen = set()
    loops = []
    for e in bnd:
        if e in seen:
            continue
        stack = [e]
        seen.add(e)
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for v in cur.verts:
                for e2 in v.link_edges:
                    if e2 in bset and e2 not in seen:
                        seen.add(e2)
                        stack.append(e2)
        loops.append(comp)
    return loops


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

for ob in bpy.context.scene.objects:
    R["objects"].append({"name": ob.name, "type": ob.type,
                         "loc": [round(v, 4) for v in ob.location],
                         "scale": [round(v, 4) for v in ob.scale]})

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    R["errors"].append("no mesh imported")
else:
    for ob in meshes:
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        mats = [m.name if m else "None" for m in me.materials]
        bm.faces.ensure_lookup_table()

        loops = boundary_loops(bm)
        info = {"object": ob.name, "verts": len(bm.verts), "faces": len(bm.faces),
                "loops": len(loops), "materials": mats}
        per_mat = {}
        for li, comp in enumerate(loops):
            vs = set()
            L = 0.0
            for e in comp:
                for v in e.verts:
                    vs.add(v)
                L += e.calc_length()
            if not vs:
                continue
            xs = [v.co.x for v in vs]
            ys = [v.co.y for v in vs]
            zs = [v.co.z for v in vs]
            c = Vector((sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs)))
            # dominant material of the faces adjacent to this loop
            mc = {}
            for e in comp:
                for f in e.link_faces:
                    mc[f.material_index] = mc.get(f.material_index, 0) + 1
            dom = max(mc, key=mc.get) if mc else -1
            mname = mats[dom] if 0 <= dom < len(mats) else None
            per_mat[mname] = per_mat.get(mname, 0) + 1
            R["loops"].append({
                "object": ob.name, "loop": li, "edges": len(comp), "verts": len(vs),
                "material": mname,
                "perimeter_cm": round(L * 100.0, 2),
                "centroid": [round(c.x, 3), round(c.y, 3), round(c.z, 3)],
                "bbox": {"x": [round(min(xs), 3), round(max(xs), 3)],
                         "y": [round(min(ys), 3), round(max(ys), 3)],
                         "z": [round(min(zs), 3), round(max(zs), 3)]},
                "extent_cm": [round((max(xs) - min(xs)) * 100.0, 2),
                              round((max(ys) - min(ys)) * 100.0, 2),
                              round((max(zs) - min(zs)) * 100.0, 2)],
            })
        info["loops_by_material"] = per_mat
        R["per_object"].append(info)
        bm.free()

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print("objects:", R["objects"])
print("per_object:", json.dumps(R["per_object"]))
print("loops:", len(R["loops"]))
