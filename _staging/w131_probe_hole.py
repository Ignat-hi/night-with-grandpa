"""w131_probe_hole.py -- what KIND of opening is the pelvis hole, so the repair matches it.

w130 rendered the source cloth against a white background and the hole is there in the FBX: a clean
rectangle, ~14 x 19 cm, centred at pelvis height, exactly where the UE frame shows it. So it is
authored, not created by the import, and not a cloth tear (w121 already proved `p.ClothPhysics 0/1`
produce identical frames).

But w129's boundary-loop census found NO loop between z = 0.23 m and the face card. A void in a
surface and no boundary loop is a contradiction unless the surface around the void is not a simple
manifold -- so before touching the mesh this has to be identified. Three candidates, all testable:

  1. the rim edges are DUPLICATED (two coincident vertex chains), so each rim edge has 1 face but the
     chain belongs to a loop that w129 merged into a hem loop by a shared vertex;
  2. the "hole" is bounded by DEGENERATE faces -- zero-area quads that do not rasterise, so the
     surface is topologically closed and visually absent. `degenerate=0` in the suite refers to the
     DECIMATED sim mesh, not to this one;
  3. the opening is really an open EDGE of the garment (the front hem of a wrap) rather than a hole.

The discriminating measurements, all from the source file:
  * boundary edges with midpoint z in 0.70..1.20 m, with their coordinates;
  * faces with area < 1e-6 m2 anywhere, and specifically inside the hole's footprint;
  * a ray cast from the front (y = -2 m) at the hole's centre, reporting what it hits and how far
    behind the expected surface the first hit is.

Run headless:  blender -b -P w131_probe_hole.py
Writes _staging/w131_hole_probe.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w131_hole_probe.json"

# the hole's screen box in w130 maps back to roughly this footprint (metres, source space)
HOLE = {"x": [-0.09, 0.05], "z": [0.84, 1.06]}

R = {"fbx": FBX, "errors": [], "boundary_z070_120": [], "degenerate": {},
     "ray": [], "hole_footprint_faces": 0}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
ob = max(meshes, key=lambda o: len(o.data.vertices))
me = ob.data
mats = [m.name if m else "None" for m in me.materials]
cloth = [i for i, n in enumerate(mats) if n == "GN_Cloth"]
R["cloth_slots"] = cloth

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.faces.ensure_lookup_table()

# ---- 1. boundary edges in the suspect z band -----------------------------------------------
for e in bm.edges:
    if len(e.link_faces) != 1:
        continue
    z = (e.verts[0].co.z + e.verts[1].co.z) * 0.5
    if 0.70 <= z <= 1.20:
        R["boundary_z070_120"].append({
            "z": round(z, 4),
            "a": [round(v, 4) for v in e.verts[0].co],
            "b": [round(v, 4) for v in e.verts[1].co],
            "mat": (mats[e.link_faces[0].material_index]
                    if e.link_faces[0].material_index < len(mats) else None),
        })

# ---- 2. degenerate faces -------------------------------------------------------------------
tiny = []
inside = 0
for f in bm.faces:
    a = f.calc_area()
    if a < 1e-6:
        c = f.calc_center_median()
        tiny.append({"area": a, "c": [round(c.x, 4), round(c.y, 4), round(c.z, 4)]})
# faces whose centre falls in the hole footprint
for f in bm.faces:
    c = f.calc_center_median()
    if (HOLE["x"][0] <= c.x <= HOLE["x"][1]) and (HOLE["z"][0] <= c.z <= HOLE["z"][1]):
        inside += 1
R["hole_footprint_faces"] = inside
R["degenerate"] = {
    "count": len(tiny),
    "in_hole_band": len([t for t in tiny
                         if 0.70 <= t["c"][2] <= 1.20 and HOLE["x"][0] <= t["c"][0] <= HOLE["x"][1]]),
    "sample": tiny[:10],
}

# ---- 3. ray cast from the front -------------------------------------------------------------
deps = bpy.context.evaluated_depsgraph_get()
for pz in (0.88, 0.92, 0.96, 1.00, 1.04):
    origin = Vector((0.0, -2.0, pz))
    d = Vector((0.0, 1.0, 0.0))
    hit, loc, nor, idx = (ob.ray_cast(origin, d, depsgraph=deps)
                          if len(ob.ray_cast(origin, d, depsgraph=deps)) == 4 else (False, None, None, None))
    R["ray"].append({"z": pz, "hit": bool(hit),
                     "y": round(loc.y, 4) if loc else None,
                     "face": idx})

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("boundary_z070_120", "degenerate", "ray",
                                    "hole_footprint_faces")}, indent=1)[:4000])
