"""w137_patch2.py -- close the window with a RING, not a slab, and judge it on a shaded render.

w136 closed the window and proved it (`open_after = 0`) but the way it did so is not acceptable:
168 of the 200 faces inside the box were cut, because "the lip is a face whose normal is not roughly
+/-Y" is true of most of a curved, pleated surface. What was left was a flat 48-gon spanning
11 x 17 cm on a garment -- it would read as a panel, and a silhouette render cannot show that.

So the cut is narrowed to what the defect actually requires: only faces that OVERLAP the opening --
those whose centroid is within 2 cm of a see-through cell. Cutting that ring leaves the rest of the
surface exactly as authored, and the fill then spans the opening plus a two-centimetre seam.

THE GATE IS SHADED, NOT FLAT. A dark figure against white tells you the hole is gone and nothing
else. This renders both the original and the patched mesh with Workbench STUDIO lighting -- which
shades by normal, so a flat patch, a fold or an inverted face become visible -- from the front and
from a three-quarter view, at the same camera. Four images, two of each, same framing.

Writes _staging/w137_patched.fbx (nothing in Art/ is touched) and
Saved/shots/w137_{orig,patch}_{front,34}.png.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w137_patched.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w137_patch2.json"

WINDOW = {"x": (-0.076, 0.014), "z": (0.554, 0.698)}
GROW_BOX = 0.030      # how far around the window a face may sit and still be considered
RING = 0.020          # ... and still be cut: only faces this close to an open cell
LIP_NY = 0.72
CELL = 0.004

R = {"errors": [], "steps": {}}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
             key=lambda o: len(o.data.vertices))
    return ob


def open_cells(ob):
    deps = bpy.context.evaluated_depsgraph_get()
    cells = []
    x = WINDOW["x"][0]
    while x <= WINDOW["x"][1]:
        z = WINDOW["z"][0]
        while z <= WINDOW["z"][1]:
            if not ob.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)),
                               depsgraph=deps)[0]:
                cells.append((x, z))
            z += CELL
        x += CELL
    return cells


def shoot(tag, view):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"          # shades by normal: a flat patch shows up
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.42, 0.42, 0.46)
    sc.display.shading.show_backface_culling = False
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    try:
        sc.display.shading.background_type = "VIEWPORT"
        sc.display.shading.background_color = (0.55, 0.57, 0.62)
    except Exception:
        pass
    sc.render.resolution_x = 800
    sc.render.resolution_y = 1000
    cam_data = bpy.data.cameras.new("cam_" + tag)
    cam_data.lens = 60.0
    cam = bpy.data.objects.new("cam_" + tag, cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((0.0, 0.0, 0.95))
    if view == "front":
        eye = target + Vector((0.0, -3.4, 0.15))
    else:
        az = 0.6109  # 35 deg
        eye = target + Vector((3.4 * 0.0 + 3.4 * 0.0, 0.0, 0.0))
        eye = target + Vector((3.4 * 0.60, -3.4 * 0.80, 0.35))
    cam.location = eye
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = "%s/w137_%s_%s.png" % (OUT, tag, view)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return p


# ---- 1. the ORIGINAL, for comparison ---------------------------------------------------------
ob0 = load(FBX)
R["shots_orig"] = [shoot("orig", "front"), shoot("orig", "34")]
R["steps"]["orig_open"] = len(open_cells(ob0))

# ---- 2. the patch ---------------------------------------------------------------------------
ob = load(FBX)
me = ob.data
mats = [m.name if m else None for m in me.materials]
cloth = mats.index("GN_Cloth") if "GN_Cloth" in mats else -1
cells = open_cells(ob)
R["steps"]["open_before"] = len(cells)

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.active

cx = [c[0] for c in cells]
cz = [c[1] for c in cells]
box = (min(cx) - GROW_BOX, max(cx) + GROW_BOX, min(cz) - GROW_BOX, max(cz) + GROW_BOX)
R["steps"]["box"] = [round(v, 3) for v in box]


def near_open(x, z):
    best = 1e9
    for ox, oz in cells:
        d = (ox - x) ** 2 + (oz - z) ** 2
        if d < best:
            best = d
    return best ** 0.5


ring = []
for f in bm.faces:
    if f.material_index != cloth:
        continue
    c = f.calc_center_median()
    if not (box[0] <= c.x <= box[1] and box[2] <= c.z <= box[3]):
        continue
    if abs(f.normal.y) >= LIP_NY:
        continue
    if near_open(c.x, c.z) <= RING:
        ring.append(f)

R["steps"]["ring_faces"] = len(ring)
if ring:
    bmesh.ops.delete(bm, geom=ring, context="FACES")

bnd = [e for e in bm.edges if len(e.link_faces) == 1
       and box[0] <= (e.verts[0].co.x + e.verts[1].co.x) * 0.5 <= box[1]
       and box[2] <= (e.verts[0].co.z + e.verts[1].co.z) * 0.5 <= box[3]]
R["steps"]["boundary_edges"] = len(bnd)

fills = []
remaining = set(bnd)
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
    uvs = [(l[uvl].uv.x, l[uvl].uv.y) for e in comp for f in e.link_faces for l in f.loops]
    res = bmesh.ops.holes_fill(bm, edges=comp, sides=0)
    nf = res.get("faces") or []
    if uvs and nf:
        umin, umax = min(u[0] for u in uvs), max(u[0] for u in uvs)
        vmin, vmax = min(u[1] for u in uvs), max(u[1] for u in uvs)
        xs = [v.co.x for e in comp for v in e.verts]
        zs = [v.co.z for e in comp for v in e.verts]
        sx = (umax - umin) / max(1e-6, max(xs) - min(xs))
        sz = (vmax - vmin) / max(1e-6, max(zs) - min(zs))
        for f in nf:
            f.smooth = True
            for l in f.loops:
                l[uvl].uv = (umin + (l.vert.co.x - min(xs)) * sx,
                             vmin + (l.vert.co.z - min(zs)) * sz)
        bmesh.ops.triangulate(bm, faces=nf)   # UE will triangulate anyway; do it where it is visible
    fills.append({"edges": len(comp), "faces": len(nf),
                  "z": round(sum(v.co.z for e in comp for v in e.verts) /
                             max(1, 2 * len(comp)), 3)})
R["steps"]["fills"] = fills

bm.normal_update()
bm.to_mesh(me)
me.update()
bm.free()
R["steps"]["verts_after"] = len(me.vertices)
R["steps"]["polys_after"] = len(me.polygons)
af = open_cells(ob)
R["steps"]["open_after"] = len(af)

R["shots_patch"] = [shoot("patch", "front"), shoot("patch", "34")]

if R["steps"]["open_after"] == 0:
    bpy.ops.export_scene.fbx(
        filepath=STAGE, use_selection=False, object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        use_space_transform=True, bake_space_transform=False,
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        use_mesh_modifiers=False, use_tspace=False, add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
        path_mode="COPY", embed_textures=False, batch_mode="OFF")
    R["staged"] = STAGE
else:
    R["errors"].append("window still open (%d cells)" % R["steps"]["open_after"])

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("steps", "shots_orig", "shots_patch", "errors", "ok")
                  if k in R}, indent=1)[:3000])
