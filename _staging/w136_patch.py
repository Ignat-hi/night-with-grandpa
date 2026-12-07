"""w136_patch.py -- close the one enclosed see-through window, WITHOUT touching the source art yet.

w135's mask settled where the defect is: of every no-hit region on the front, only two are enclosed,
and one of them is the artifact seen on screen --

    x = -0.076 .. 0.014   z = 0.554 .. 0.698   =>  9.0 x 14.4 cm, 386 cells, does not touch the sweep edge

(the other, 28.8 x 3.0 cm at z ~= 1.49, is the horizontal gap between the hood's lower rim and the
cape's shoulders -- two separate shells that do not quite meet, and at 4 m it is 4-5 px of faint line).

The patch has to know the local topology first, because a window with a stitched lip is closed
differently from a window with a bare rim. So this measures, inside the window's box:

    * how many edges have 1 / 2 / 3+ linked faces (a bare rim shows as 1s);
    * the distribution of face normals about Y (the layers face +/-Y; a stitched lip does not);
    * the y range of the geometry there, so the patch is known to sit on the right layer.

Then it closes the window -- by `holes_fill` straight away when boundary edges exist, or after
cutting the lip when they do not -- re-sweeps the box, renders against white, and writes the patched
mesh to _staging/w136_patched.fbx. **Art/GN_Grandpa_v43.fbx is NOT written here.** The verdict is a
render, and a script cannot give one; the staged file is promoted only after the render has been
looked at, by w137.

Run headless:  blender -b -P w136_patch.py
Writes _staging/w136_patched.fbx, _staging/w136_patch.json, Saved/shots/w136_patched_front.png.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w136_patched.fbx"
SHOT = r"E:/GNight/Saved/shots/w136_patched_front.png"
REPORT = r"E:/GNight/_staging/w136_patch.json"

WINDOW = {"x": (-0.076, 0.014), "z": (0.554, 0.698)}
GROW = 0.012
LIP_NY = 0.72

R = {"errors": [], "steps": {}}


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
         key=lambda o: len(o.data.vertices))
me = ob.data
mats = [m.name if m else None for m in me.materials]
cloth = mats.index("GN_Cloth") if "GN_Cloth" in mats else -1
R["materials"] = mats
R["cloth_slot"] = cloth

box = (WINDOW["x"][0] - GROW, WINDOW["x"][1] + GROW,
       WINDOW["z"][0] - GROW, WINDOW["z"][1] + GROW)
R["box"] = [round(v, 3) for v in box]


def in_box(x, z):
    return box[0] <= x <= box[1] and box[2] <= z <= box[3]


def sweep_window(ob):
    deps = bpy.context.evaluated_depsgraph_get()
    n_open = 0
    n_tot = 0
    x = WINDOW["x"][0]
    while x <= WINDOW["x"][1]:
        z = WINDOW["z"][0]
        while z <= WINDOW["z"][1]:
            n_tot += 1
            if not ob.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)),
                               depsgraph=deps)[0]:
                n_open += 1
            z += 0.004
        x += 0.004
    return n_open, n_tot


ob_open, ob_tot = sweep_window(ob)
R["steps"]["open_before"] = ob_open
R["steps"]["cells_tested"] = ob_tot

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.active

# ---- 1. local topology ----------------------------------------------------------------------
local_faces = [f for f in bm.faces
               if in_box(f.calc_center_median().x, f.calc_center_median().z)]
local_edges = set()
for f in local_faces:
    for e in f.edges:
        local_edges.add(e)
counts = {}
for e in local_edges:
    n = len(e.link_faces)
    counts[n] = counts.get(n, 0) + 1
border_faces = sum(1 for f in local_faces if abs(f.normal.y) < LIP_NY)
ys = [v.co.y for f in local_faces for v in f.verts]
R["steps"]["diagnosis"] = {
    "faces_in_box": len(local_faces),
    "edges_by_link_faces": {str(k): v for k, v in sorted(counts.items())},
    "faces_not_layer_like": border_faces,
    "y_range": [round(min(ys), 3), round(max(ys), 3)] if ys else None,
}

# ---- 2. boundary edges present? ---------------------------------------------------------------
bnd = [e for e in local_edges if len(e.link_faces) == 1]
R["steps"]["boundary_edges_found"] = len(bnd)

cut = 0
if not bnd:
    lip = [f for f in local_faces if f.material_index == cloth and abs(f.normal.y) < LIP_NY]
    cut = len(lip)
    if lip:
        bmesh.ops.delete(bm, geom=lip, context="FACES")
    bnd = [e for e in bm.edges
           if len(e.link_faces) == 1
           and in_box((e.verts[0].co.x + e.verts[1].co.x) * 0.5,
                      (e.verts[0].co.z + e.verts[1].co.z) * 0.5)]
R["steps"]["lip_faces_cut"] = cut
R["steps"]["boundary_edges_after_cut"] = len(bnd)

# ---- 3. fill each connected loop ---------------------------------------------------------------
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
    fills.append({"loop_edges": len(comp), "faces_added": len(nf),
                  "z": round(sum(v.co.z for e in comp for v in e.verts) /
                             max(1, 2 * len(comp)), 3)})
R["steps"]["fills"] = fills

bm.normal_update()
bm.to_mesh(me)
me.update()
bm.free()
R["steps"]["verts_after"] = len(me.vertices)
R["steps"]["polys_before"] = 40977
R["steps"]["polys_after"] = len(me.polygons)
af_open, _ = sweep_window(ob)
R["steps"]["open_after"] = af_open

# ---- 4. render against white -------------------------------------------------------------------
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.02, 0.02, 0.025)
sc.display.shading.show_backface_culling = False
try:
    sc.display.shading.background_type = "VIEWPORT"
    sc.display.shading.background_color = (1, 1, 1)
except Exception:
    pass
sc.render.resolution_x = 900
sc.render.resolution_y = 1200
cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.1
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
target = Vector((0.0, 0.0, 0.96))
cam.location = target + Vector((0.0, -4.0, 0.0))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = SHOT
bpy.ops.render.render(write_still=True)
R["shot"] = SHOT

# ---- 5. stage the export (source art untouched) -------------------------------------------------
R["steps"]["open_after_final"] = R["steps"]["open_after"]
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
    R["errors"].append("window still open after the patch (%d cells) -- nothing staged"
                       % R["steps"]["open_after"])

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("steps", "errors", "staged", "ok") if k in R},
                 indent=1)[:4000])
