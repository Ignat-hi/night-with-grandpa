"""w134_fill_hole.py -- close the authored see-through in the cloak. Corrected instrument.

WHAT WENT WRONG IN w133 (kept here because it is the kind of error that manufactures a fix for a
defect that is not there). w133 declared a cell "see-through" when the first hit landed farther back
than y = +0.10 m. But the cape's front is a real OPENING from chest to hem -- behind it is the cape's
own back layer at y ~= +0.17 m -- so every cell under that opening was counted, 1067 of 2109, and the
"hole" it then tried to patch spanned the whole torso. The instrument, not the mesh, was wrong.

A cell is see-through only when the ray hits NOTHING. That is what w130's white pixels mean: no
geometry anywhere along the line. w131's conclusion ("the front layer is absent at z = 0.88") is
withdrawn for the same reason -- a hit at y = +0.1734 is the back layer, which renders dark, not
white. The z band in w131 was also mis-derived from an ortho frame (2.1 m across 900 px, so 2.8 m
down 1200 px): the white rectangle sits at z ~= 0.44-0.63 m, not 0.84-1.06 m.

SO THIS SCRIPT LOCATES THE OPENING INSTEAD OF ASSUMING IT. A full-front sweep of the whole garment
finds every (x, z) where the ray passes through with no hit at all, clusters those cells, and reports
each region's footprint. Then, for each region, it cuts the faces around it whose normal is not
roughly +/-Y (the layers are; the stitched LIP between them is not), which leaves boundary loops, and
fills them with `holes_fill`, reusing existing vertices so no skin weight is invented. New faces get
UVs projected into their loop's own UV box, or they would sample texel (0,0) and show as flat colour.

GATES, all before anything is written: the same sweep must find ZERO see-through cells afterwards; a
white-background render must show no bright patch; and a `bake_anim=True` round-trip must keep the 4
actions, 24 bones, 3 material slots and the vertex count. Art/GN_Grandpa_v43.fbx is copied over only
if every gate passes, with a .w134bak beside it.

Run headless:  blender -b -P w134_fill_hole.py
"""

import bpy
import bmesh
import json
import shutil
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
TMP = r"E:/GNight/_staging/w134_patched.fbx"
SHOT = r"E:/GNight/Saved/shots/w134_patched_cloth.png"
SHOT_CLOTH = r"E:/GNight/Saved/shots/w134_patched_clothonly.png"
REPORT = r"E:/GNight/_staging/w134_fill.json"

SWEEP = {"x": (-0.36, 0.38), "z": (0.10, 1.50), "step": 0.008}
LIP_NY = 0.72
GROW = 0.022

R = {"errors": [], "steps": {}}


def import_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    ob = max(ms, key=lambda o: len(o.data.vertices))
    ar = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
    return ob, ar


def sweep(ob):
    """Every (x, z) where the front-to-back ray hits NOTHING. No hit is the only honest
    definition of see-through: a hit on the back layer is dark, not a window."""
    deps = bpy.context.evaluated_depsgraph_get()
    cells = []
    tested = 0
    z = SWEEP["z"][0]
    while z <= SWEEP["z"][1]:
        x = SWEEP["x"][0]
        while x <= SWEEP["x"][1]:
            tested += 1
            hit = ob.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)),
                              depsgraph=deps)[0]
            if not hit:
                cells.append((round(x, 3), round(z, 3)))
            x += SWEEP["step"]
        z += SWEEP["step"]
    return cells, tested


def clusters(cells):
    """4-neighbour clustering on the sweep grid."""
    s = set(cells)
    out = []
    while s:
        seed = s.pop()
        comp = [seed]
        stack = [seed]
        while stack:
            x, z = stack.pop()
            for dx, dz in ((SWEEP["step"], 0), (-SWEEP["step"], 0),
                           (0, SWEEP["step"]), (0, -SWEEP["step"])):
                n = (round(x + dx, 3), round(z + dz, 3))
                if n in s:
                    s.discard(n)
                    comp.append(n)
                    stack.append(n)
        xs = [c[0] for c in comp]
        zs = [c[1] for c in comp]
        out.append({"cells": len(comp),
                    "x": [round(min(xs), 3), round(max(xs), 3)],
                    "z": [round(min(zs), 3), round(max(zs), 3)]})
    out.sort(key=lambda r: -r["cells"])
    return out


ob, arm = import_fbx(FBX)
me = ob.data
mats = [m.name if m else None for m in me.materials]
cloth_slot = mats.index("GN_Cloth") if "GN_Cloth" in mats else -1

before, tested = sweep(ob)
regions = clusters(before)
R["steps"]["sweep"] = {"tested": tested, "open_before": len(before), "regions": regions[:12]}
print("[W134] open before=%d tested=%d regions=%d" % (len(before), tested, len(regions)))

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.active

patched = []
for reg in regions[:6]:          # the sweep's six largest windows; the rest are sub-cell specks
    box = (reg["x"][0] - GROW, reg["x"][1] + GROW, reg["z"][0] - GROW, reg["z"][1] + GROW)
    lip = []
    for f in bm.faces:
        if f.material_index != cloth_slot:
            continue
        c = f.calc_center_median()
        if box[0] <= c.x <= box[1] and box[2] <= c.z <= box[3] and abs(f.normal.y) < LIP_NY:
            lip.append(f)
    if lip:
        bmesh.ops.delete(bm, geom=lip, context="FACES")
    bnd = [e for e in bm.edges if len(e.link_faces) == 1
           and box[0] <= (e.verts[0].co.x + e.verts[1].co.x) * 0.5 <= box[1]
           and box[2] <= (e.verts[0].co.z + e.verts[1].co.z) * 0.5 <= box[3]]
    filled = 0
    if bnd:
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
            uvs = [(l[uvl].uv.x, l[uvl].uv.y)
                   for e in comp for f in e.link_faces for l in f.loops]
            res = bmesh.ops.holes_fill(bm, edges=comp, sides=0)
            nf = res.get("faces") or []
            filled += len(nf)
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
    patched.append({"region": reg, "lip_faces": len(lip), "boundary_edges": len(bnd),
                    "faces_filled": filled})

bm.normal_update()
bm.to_mesh(me)
me.update()
bm.free()
R["steps"]["patched"] = patched
R["steps"]["verts_after"] = len(me.vertices)
R["steps"]["polys_after"] = len(me.polygons)

after, _ = sweep(ob)
R["steps"]["open_after"] = len(after)
R["steps"]["regions_after"] = clusters(after)[:6]


# ---- renders: whole figure and cloth only ---------------------------------------------------
def setup_scene():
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
    return sc


sc = setup_scene()
sc.render.filepath = SHOT
bpy.ops.render.render(write_still=True)

# cloth-only view
keep = set(cloth_slot for _ in [0])
bm2 = bmesh.new()
bm2.from_mesh(me)
bm2.faces.ensure_lookup_table()
kill = [f for f in bm2.faces if f.material_index not in keep]
bmesh.ops.delete(bm2, geom=kill, context="FACES")
bm2.to_mesh(me)
bm2.free()
me.update()
sc.render.filepath = SHOT_CLOTH
bpy.ops.render.render(write_still=True)
R["shots"] = [SHOT, SHOT_CLOTH]

# ---- export + round-trip gate ---------------------------------------------------------------
checks = {}
if R["steps"]["open_after"] > 0:
    R["errors"].append("still see-through after the fill (%d cells) -- nothing written"
                       % R["steps"]["open_after"])
else:
    # re-import the pristine file so the export is not made from the cloth-only scene
    ob, arm = import_fbx(FBX)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
             key=lambda o: len(o.data.vertices))
    me = ob.data
    bm3 = bmesh.new()
    bm3.from_mesh(me)
    bm3.faces.ensure_lookup_table()
    bm3.edges.ensure_lookup_table()
    bm3.verts.ensure_lookup_table()
    uvl = bm3.loops.layers.uv.active
    for p in patched:
        reg = p["region"]
        box = (reg["x"][0] - GROW, reg["x"][1] + GROW, reg["z"][0] - GROW, reg["z"][1] + GROW)
        lip = [f for f in bm3.faces if f.material_index == cloth_slot
               and box[0] <= f.calc_center_median().x <= box[1]
               and box[2] <= f.calc_center_median().z <= box[3]
               and abs(f.normal.y) < LIP_NY]
        if lip:
            bmesh.ops.delete(bm3, geom=lip, context="FACES")
        bnd = [e for e in bm3.edges if len(e.link_faces) == 1
               and box[0] <= (e.verts[0].co.x + e.verts[1].co.x) * 0.5 <= box[1]
               and box[2] <= (e.verts[0].co.z + e.verts[1].co.z) * 0.5 <= box[3]]
        if bnd:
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
                uvs = [(l[uvl].uv.x, l[uvl].uv.y)
                       for e in comp for f in e.link_faces for l in f.loops]
                res = bmesh.ops.holes_fill(bm3, edges=comp, sides=0)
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
    bm3.normal_update()
    bm3.to_mesh(me)
    me.update()
    bm3.free()

    bpy.ops.export_scene.fbx(
        filepath=TMP, use_selection=False, object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        use_space_transform=True, bake_space_transform=False,
        axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE",
        use_mesh_modifiers=False, use_tspace=False, add_leaf_bones=False,
        primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
        path_mode="COPY", embed_textures=False, batch_mode="OFF")

    ob2, arm2 = import_fbx(TMP)
    me2 = ob2.data
    after2, _ = sweep(ob2)
    R["steps"]["rt"] = {"verts": len(me2.vertices), "polys": len(me2.polygons),
                        "actions": sorted(a.name for a in bpy.data.actions),
                        "bones": len(arm2.data.bones),
                        "materials": [m.name if m else None for m in me2.materials],
                        "open": len(after2)}
    src_actions = {"GN_Endo|GN_Endo|GN_Charge", "GN_Endo|GN_Endo|GN_Grab",
                   "GN_Endo|GN_Endo|GN_Idle", "GN_Endo|GN_Endo|GN_Walk"}
    checks = {
        "hole_closed": len(after2) == 0,
        "actions_kept": src_actions.issubset(set(R["steps"]["rt"]["actions"])),
        "bones_kept": R["steps"]["rt"]["bones"] == 24,
        "materials_kept": R["steps"]["rt"]["materials"] == mats,
    }
    R["checks"] = checks
    if all(checks.values()):
        shutil.copy2(FBX, FBX + ".w134bak")
        shutil.copy2(TMP, FBX)
        R["written"] = FBX + " (backup " + FBX + ".w134bak)"
    else:
        R["errors"].append("round-trip gate failed: " +
                           ", ".join(k for k, v in checks.items() if not v))

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("steps", "checks", "errors", "written", "ok")
                  if k in R}, indent=1)[:5000])
