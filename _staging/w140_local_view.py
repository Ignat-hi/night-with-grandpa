"""w140_local_view.py -- look at the window's own geometry, in isolation.

w137 closed the hole by deleting 175 faces and refilling, and the result is a faceted
diamond that is plainly visible on the back of the cape (Saved/shots/w139_patch_back.png).
That is a second artifact standing where the first one was, so the next attempt must know
what the rim actually looks like instead of cutting a fixed ring and hoping.

Everything measured so far says the window has no boundary edges -- the 11 boundary loops
in the source are 1 face card plus the 10 hem tatters -- so the rim is a stitched lip and
`holes_fill` cannot see it. What that lip IS, and how many separate surfaces meet at the
window, is a question for the eye rather than for a counter.

So: extract only the faces touching the window's box into their own object and render them
alone, large, with cavity shading (which draws creases) from straight on, from the side and
from above. Nothing is edited; this is the anatomy of the defect.

Run headless:  blender -b -P w140_local_view.py
Writes Saved/shots/w140_local_{front,side,top}.png and _staging/w140_local.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w140_local.json"

BOX = {"x": (-0.130, 0.070), "z": (0.490, 0.760)}

R = {"errors": [], "shots": [], "faces": 0, "layers": {}}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
         key=lambda o: len(o.data.vertices))
me = ob.data
mats = [m.name if m else None for m in me.materials]


def inside(c):
    return BOX["x"][0] <= c.x <= BOX["x"][1] and BOX["z"][0] <= c.z <= BOX["z"][1]


keep = set()
for p in me.polygons:
    c = p.center
    if inside(c):
        keep.add(p.index)
R["faces"] = len(keep)

# which layers are present, and where in y
ymin, ymax = 9e9, -9e9
nmat = {}
for i in keep:
    p = me.polygons[i]
    nmat[mats[p.material_index] if p.material_index < len(mats) else str(p.material_index)] = \
        nmat.get(mats[p.material_index] if p.material_index < len(mats) else "?", 0) + 1
    for vi in p.vertices:
        y = me.vertices[vi].co.y
        ymin = min(ymin, y)
        ymax = max(ymax, y)
R["layers"] = {"materials": nmat, "y": [round(ymin, 4), round(ymax, 4)]}

# ---- build a standalone copy of just those faces --------------------------------------------
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.faces.ensure_lookup_table()

# boundary loops of what is left: these are the window's rim as the mesh actually has it
edges = [e for e in bm.edges if len(e.link_faces) == 1]
loops = []
remaining = set(edges)
while remaining:
    seed = next(iter(remaining))
    stack, comp = [seed], []
    remaining.discard(seed)
    while stack:
        cur = stack.pop()
        comp.append(cur)
        for v in cur.verts:
            for e2 in v.link_edges:
                if e2 in remaining:
                    remaining.discard(e2)
                    stack.append(e2)
    ys = [v.co.y for e in comp for v in e.verts]
    zs = [v.co.z for e in comp for v in e.verts]
    xs = [v.co.x for e in comp for v in e.verts]
    loops.append({"edges": len(comp),
                  "x": [round(min(xs), 3), round(max(xs), 3)],
                  "y": [round(min(ys), 3), round(max(ys), 3)],
                  "z": [round(min(zs), 3), round(max(zs), 3)]})
loops.sort(key=lambda l: -l["edges"])
R["boundary_loops_of_extract"] = loops
R["extract_verts"] = len(bm.verts)
R["extract_faces"] = len(bm.faces)

nme = bpy.data.meshes.new("local")
bm.to_mesh(nme)
bm.free()
for m in me.materials:
    nme.materials.append(m)
lob = bpy.data.objects.new("local", nme)
bpy.context.collection.objects.link(lob)
ob.hide_render = True


def shoot(tag, eye_dir, ortho=0.34, dist=2.0):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.55, 0.55, 0.60)
    sc.display.shading.show_backface_culling = False
    sc.display.shading.show_shadows = False
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = "BOTH"
    try:
        sc.display.shading.background_type = "VIEWPORT"
        sc.display.shading.background_color = (0.10, 0.12, 0.16)
    except Exception:
        pass
    sc.render.resolution_x = 800
    sc.render.resolution_y = 800
    cam_data = bpy.data.cameras.new("c" + tag)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("c" + tag, cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((-0.030, 0.09, 0.625))       # the window's centre, mid-depth
    d = Vector(eye_dir)
    cam.location = target + d.normalized() * dist
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = "%s/w140_local_%s.png" % (OUT, tag)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    R["shots"].append(p)


shoot("front", (0.0, -1.0, 0.0))
shoot("side", (1.0, -0.35, 0.15))
shoot("top", (0.15, -0.55, 1.0))

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("faces", "layers", "extract_verts", "extract_faces") if k in R},
                 indent=1))
print("boundary loops of the extract:")
for l in R["boundary_loops_of_extract"]:
    print("  edges=%3d  x=%s  y=%s  z=%s" % (l["edges"], l["x"], l["y"], l["z"]))
