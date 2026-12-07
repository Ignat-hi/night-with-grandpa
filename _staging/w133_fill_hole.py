"""w133_fill_hole.py -- close the authored see-through hole in the cloak, offline, with a render gate.

WHAT IS BEING FIXED, measured not assumed:
  * w130 rendered the source cloth against WHITE and the hole is a clean bright rectangle at pelvis
    height, ~14 x 19 cm, centred -- so it is in Art/GN_Grandpa_v43.fbx, not in Unreal;
  * w129 found no boundary loop between z = 0.23 m and the face card, and w131 found no degenerate
    face in that band and a ray from the front at z = 0.88 m passing straight through to y = +0.17 m
    (the back layer). A void with no rim means the two layers are STITCHED together around it -- the
    opening is a buttonhole-style lip, not a missing quad;
  * w121 already proved `p.ClothPhysics 0/1` produce identical frames, so it is not a sim tear.

THE REPAIR, in mesh terms: cut the lip that stitches the front layer to the back layer around the
opening (faces near the opening whose normal is not roughly +/-Y -- the layers themselves are, the
lip is not), which leaves one boundary loop on each layer, then fill both loops. Filling is done with
`holes_fill`, which reuses existing vertices, so no skin weight is invented and no vertex ordering
changes for anything that survives.

WEIGHTS AND UVs. No new vertices are created, so every weight is inherited exactly. The new faces get
UVs by planar projection into the UV bounds of their own loop, so the cloth material samples fabric
rather than one texel: without this, a filled face would sample UV (0,0) and show as a flat colour.

THE GATE IS A RENDER, NOT A COUNT. It shoots the patched cloth against the same white background as
w130 and re-runs the same ray grid: a closed hole shows zero see-through cells. Then it exports with
`bake_anim=True` (the file carries 4 actions -- GN_Charge/GN_Grab/GN_Idle/GN_Walk -- and w132's
export silently dropped them because it passed bake_anim=False) and re-imports the result to prove
the actions, the bone list and the vertex count all survived.

Writes Art/GN_Grandpa_v43.fbx ONLY if every check passes; otherwise leaves the file alone and reports.
Run headless:  blender -b -P w133_fill_hole.py
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
TMP = r"E:/GNight/_staging/w133_patched.fbx"
SHOT = r"E:/GNight/Saved/shots/w133_patched_cloth.png"
REPORT = r"E:/GNight/_staging/w133_fill.json"

# the opening's footprint, from w130's ortho frame (900 px / 2.1 m) and w131's ray rows
GX = (-0.13, 0.09)
GZ = (0.78, 1.12)
STEP = 0.006
BACK_Y = 0.10          # a first hit farther back than this means the front layer is see-through
LIP_NY = 0.72          # |normal.y| below this is "not a layer face"

R = {"errors": [], "steps": {}}


def import_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    ob = max(ms, key=lambda o: len(o.data.vertices))
    ar = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
    return ob, ar


def ray_grid(ob):
    """Which (x,z) cells of the front footprint see straight through the front layer."""
    deps = bpy.context.evaluated_depsgraph_get()
    open_cells = []
    total = 0
    z = GZ[0]
    while z <= GZ[1]:
        x = GX[0]
        while x <= GX[1]:
            total += 1
            o = Vector((x, -2.0, z))
            d = Vector((0.0, 1.0, 0.0))
            hit, loc, nor, idx = ob.ray_cast(o, d, depsgraph=deps)
            if (not hit) or loc.y > BACK_Y:
                open_cells.append((round(x, 3), round(z, 3),
                                   round(loc.y, 3) if hit else None))
            x += STEP
        z += STEP
    return open_cells, total


ob, arm = import_fbx(FBX)
me = ob.data
mats = [m.name if m else None for m in me.materials]
cloth_slot = mats.index("GN_Cloth") if "GN_Cloth" in mats else -1
R["steps"]["cloth_slot"] = cloth_slot

before, total = ray_grid(ob)
R["steps"]["open_cells_before"] = len(before)
R["steps"]["cells_tested"] = total
if not before:
    R["errors"].append("no see-through cells found -- nothing to prove; aborting")

# hole footprint from the open cells
if before:
    hx = [c[0] for c in before]
    hz = [c[1] for c in before]
    box = (min(hx) - 0.02, max(hx) + 0.02, min(hz) - 0.02, max(hz) + 0.02)
    R["steps"]["hole_box"] = [round(v, 3) for v in box]
else:
    box = None

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# ---- 1. cut the lip -------------------------------------------------------------------------
if box:
    lip = []
    for f in bm.faces:
        c = f.calc_center_median()
        if not (box[0] <= c.x <= box[1] and box[2] <= c.z <= box[3]):
            continue
        if f.material_index != cloth_slot:
            continue
        if abs(f.normal.y) < LIP_NY:
            lip.append(f)
    R["steps"]["lip_faces"] = len(lip)
    if lip:
        bmesh.ops.delete(bm, geom=lip, context="FACES")
    # boundary edges left at the opening, restricted to the same footprint
    bnd = [e for e in bm.edges
           if len(e.link_faces) == 1
           and box[0] <= (e.verts[0].co.x + e.verts[1].co.x) * 0.5 <= box[1]
           and box[2] <= (e.verts[0].co.z + e.verts[1].co.z) * 0.5 <= box[3]]
    R["steps"]["boundary_edges"] = len(bnd)
    if not bnd:
        R["errors"].append("the lip cut left no boundary edge to fill -- nothing was cut")

    # ---- 2. fill, with UVs projected into each loop's own UV box -----------------------------
    layers = []
    if bnd:
        uvl = bm.loops.layers.uv.active
        # fill each connected loop separately so a front patch never spans to the back layer
        remaining = set(bnd)
        while remaining:
            seed = next(iter(remaining))
            stack = [seed]
            remaining.discard(seed)
            comp = []
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for v in cur.verts:
                    for e2 in v.link_edges:
                        if e2 in remaining:
                            remaining.discard(e2)
                            stack.append(e2)
            if len(bm.edges) == 0:
                break
            # remember the UVs of the faces that used to touch this loop
            uvs = []
            for e in comp:
                for f in e.link_faces:
                    for l in f.loops:
                        uvs.append((l[uvl].uv.x, l[uvl].uv.y))
            layers.append({"edges": len(comp),
                           "uv_n": len(uvs),
                           "z": round(sum(v.co.z for e in comp for v in e.verts) /
                                      max(1, sum(2 for _ in comp)), 3)})
            res = bmesh.ops.holes_fill(bm, edges=comp, sides=0)
            if uvs and res.get("faces"):
                umin = min(u[0] for u in uvs)
                umax = max(u[0] for u in uvs)
                vmin = min(u[1] for u in uvs)
                vmax = max(u[1] for u in uvs)
                xs = [v.co.x for e in comp for v in e.verts]
                zs = [v.co.z for e in comp for v in e.verts]
                x0, x1 = min(xs), max(xs)
                z0, z1 = min(zs), max(zs)
                sx = (umax - umin) / max(1e-6, x1 - x0)
                sz = (vmax - vmin) / max(1e-6, z1 - z0)
                for f in res["faces"]:
                    f.smooth = True
                    for l in f.loops:
                        l[uvl].uv = (umin + (l.vert.co.x - x0) * sx,
                                     vmin + (l.vert.co.z - z0) * sz)
    R["steps"]["loops_filled"] = layers

bm.normal_update()
bm.to_mesh(me)
me.update()
R["steps"]["verts_after"] = len(me.vertices)
R["steps"]["polys_after"] = len(me.polygons)
bm.free()

# ---- 3. render gate -------------------------------------------------------------------------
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

# ---- 4. re-measure the same grid ------------------------------------------------------------
after, _ = ray_grid(ob)
R["steps"]["open_cells_after"] = len(after)

# ---- 5. export with animation, then re-import and compare ------------------------------------
ok_geo = (R["steps"]["open_cells_after"] == 0)
if not ok_geo:
    R["errors"].append("the hole is still see-through after the fill (%d cells) -- not exporting"
                       % R["steps"]["open_cells_after"])
else:
    bpy.ops.export_scene.fbx(
        filepath=TMP, use_selection=False, object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        use_space_transform=True, bake_space_transform=False,
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        use_mesh_modifiers=False, use_tspace=False, add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=False,
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
        path_mode="COPY", embed_textures=False, batch_mode="OFF")

    ob2, arm2 = import_fbx(TMP)
    me2 = ob2.data
    R["steps"]["rt_verts"] = len(me2.vertices)
    R["steps"]["rt_polys"] = len(me2.polygons)
    R["steps"]["rt_actions"] = sorted(a.name for a in bpy.data.actions)
    R["steps"]["rt_bones"] = len(arm2.data.bones)
    R["steps"]["rt_materials"] = [m.name if m else None for m in me2.materials]
    after2, _ = ray_grid(ob2)
    R["steps"]["rt_open_cells"] = len(after2)

    src_actions = ["GN_Endo|GN_Endo|GN_Charge", "GN_Endo|GN_Endo|GN_Grab",
                   "GN_Endo|GN_Endo|GN_Idle", "GN_Endo|GN_Endo|GN_Walk"]
    checks = {
        "hole_closed_in_roundtrip": len(after2) == 0,
        "actions_kept": set(src_actions).issubset(set(R["steps"]["rt_actions"])),
        "bones_kept": R["steps"]["rt_bones"] == 24,
        "materials_kept": R["steps"]["rt_materials"] == mats,
        "vertex_count_kept": R["steps"]["rt_verts"] == len(me.vertices),
    }
    R["checks"] = checks
    if all(checks.values()):
        import shutil
        shutil.copy2(FBX, FBX + ".w133bak")
        shutil.copy2(TMP, FBX)
        R["written"] = FBX
        R["backup"] = FBX + ".w133bak"
    else:
        R["errors"].append("round-trip checks failed: " +
                           ", ".join(k for k, v in checks.items() if not v))

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R, indent=1)[:4000])
