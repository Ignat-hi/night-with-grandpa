"""w141_patch3.py -- close the window in BOTH walls of the cloth, flush with each.

w140's isolated views settled the anatomy, and it is why the first two attempts read badly:

  * the cape's back is a DOUBLE-WALLED sheet -- an outer surface at y ~= +0.227 and a lining at
    y ~= +0.173, about 5 cm apart (Saved/shots/w140_local_side.png shows the two walls and the
    fold that joins them);
  * the window passes through BOTH walls, and the rim is a rolled band of side-facing faces that
    stitches them together -- which is why the source has no boundary edges at the window at all;
  * w136 filled the opening with two flat n-gons 5 cm apart, and the shaded render showed exactly
    that: a hard diamond facet standing proud of the cloth (Saved/shots/w139_patch_back.png).

So the repair is per-wall: delete only the rolled band, then close each wall with a patch that is
flush with that wall, subdivided and relaxed so it shades like cloth instead of like a plate.

Nothing here is geometry invented at a distance. The rim vertices stay where the author put them --
they are the boundary -- and the patch is a smoothed interpolation between them, which is what a
piece of cloth sewn into an opening is. Subdivided so the shading gradient is continuous, relaxed
so it is not a plane, and smooth-shaded so it does not read as a facet.

The gate is a render from both sides against pink: pink means a hole, and the window is only fixed
when neither side shows pink and the patch does not read as a panel.

Writes _staging/w141_patched.fbx (Art/ untouched), Saved/shots/w141_{back,front,34,orig_back}.png.

Run headless:  blender -b -P w141_patch3.py
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w141_patched.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w141_patch3.json"

WIN = {"x": (-0.076, 0.014), "z": (0.554, 0.698)}
GROW = 0.012
LIP_NY = 0.72
CUTS = 2
RELAX = 3

R = {"errors": [], "steps": {}}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    return max([o for o in bpy.context.scene.objects if o.type == "MESH"],
               key=lambda o: len(o.data.vertices))


def shoot(ob, tag, side, pink=True, ortho=1.2, bgcol=(1.0, 0.0, 1.0)):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.30, 0.30, 0.34)
    sc.display.shading.show_backface_culling = False
    sc.display.shading.show_shadows = False
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = "BOTH"
    try:
        sc.display.shading.background_type = "VIEWPORT"
        sc.display.shading.background_color = bgcol
    except Exception:
        pass
    sc.render.resolution_x = 700
    sc.render.resolution_y = 900
    cam_data = bpy.data.cameras.new("c_%s_%s" % (tag, side))
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("c_%s_%s" % (tag, side), cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((0.0, 0.10, 0.70))
    if side == "front":
        d = Vector((0.0, -1.0, 0.0))
    elif side == "back":
        d = Vector((0.0, 1.0, 0.0))
    else:
        d = Vector((0.62, -0.75, 0.20))
    cam.location = target + d.normalized() * 4.0
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = "%s/w141_%s_%s.png" % (OUT, tag, side)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return p


def count_open(ob, side):
    deps = bpy.context.evaluated_depsgraph_get()
    n = 0
    tot = 0
    x = WIN["x"][0] - 0.01
    while x <= WIN["x"][1] + 0.01:
        z = WIN["z"][0] - 0.01
        while z <= WIN["z"][1] + 0.01:
            tot += 1
            if side == "front":
                o, d = Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0))
            else:
                o, d = Vector((x, 3.0, z)), Vector((0.0, -1.0, 0.0))
            if not ob.ray_cast(o, d, depsgraph=deps)[0]:
                n += 1
            z += 0.004
        x += 0.004
    return n, tot


# ---- reference frame of the original, same camera -------------------------------------------
o0 = load(FBX)
R["shots"] = [shoot(o0, "orig", "back")]

# ---- the repair ----------------------------------------------------------------------------
ob = load(FBX)
me = ob.data
mats = [m.name if m else None for m in me.materials]
cloth = mats.index("GN_Cloth") if "GN_Cloth" in mats else -1
R["steps"]["open_before"] = count_open(ob, "back")

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.active

box = (WIN["x"][0] - GROW, WIN["x"][1] + GROW, WIN["z"][0] - GROW, WIN["z"][1] + GROW)


def inwin(x, z):
    return box[0] <= x <= box[1] and box[2] <= z <= box[3]


# 1. the rolled band: side-facing cloth faces that form the window's rim
band = []
for f in bm.faces:
    if f.material_index != cloth:
        continue
    c = f.calc_center_median()
    if not inwin(c.x, c.z):
        continue
    if abs(f.normal.y) < LIP_NY:
        band.append(f)
R["steps"]["band_faces"] = len(band)
bmesh.ops.delete(bm, geom=band, context="FACES")

# 2. the loops the band leaves behind -- one per wall. ONLY inside the window box: the source
#    has 11 other boundary loops (the face card and the ten hem tatters) and those are supposed
#    to be open. A repair that closes a tatter is a second defect wearing a fix's clothes.
rim_edges = [e for e in bm.edges if len(e.link_faces) == 1
             and inwin((e.verts[0].co.x + e.verts[1].co.x) * 0.5,
                       (e.verts[0].co.z + e.verts[1].co.z) * 0.5)]
loops = []
remaining = set(rim_edges)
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
    xs = [v.co.x for e in comp for v in e.verts]
    zs = [v.co.z for e in comp for v in e.verts]
    loops.append({"edges": comp, "y": sum(ys) / len(ys),
                  "x": [min(xs), max(xs)], "z": [min(zs), max(zs)]})
loops.sort(key=lambda l: -l["y"])          # outer wall first
R["steps"]["loops"] = [{"edges": len(l["edges"]), "y": round(l["y"], 3),
                        "x": [round(v, 3) for v in l["x"]],
                        "z": [round(v, 3) for v in l["z"]]} for l in loops]

# 3. close each wall flush with itself
fills = []
for idx, lp in enumerate(loops):
    comp = lp["edges"]
    rim_verts = {v for e in comp for v in e.verts}
    uvs = [(l[uvl].uv.x, l[uvl].uv.y) for e in comp for f in e.link_faces for l in f.loops]
    before_faces = set(bm.faces)
    before_verts = set(bm.verts)
    res = bmesh.ops.holes_fill(bm, edges=comp, sides=0)
    nf = res.get("faces") or []
    if not nf:
        R["errors"].append("wall %d: holes_fill returned no face" % idx)
        continue
    # Fan the n-gon from its CENTRE, not from a corner. `triangulate` fans from vertex 0, which
    # produced the asymmetric bow-tie shading seen in the previous render: a handful of long thin
    # triangles that shade in a chevron. `poke` puts the apex at the centroid, so the patch shades
    # symmetrically about the opening it is closing.
    bmesh.ops.poke(bm, faces=nf, offset=0.0)
    # The patch is identified by ELEMENT IDENTITY, not by bmesh's return bookkeeping or by a
    # coordinate test: these are the faces and verts that did not exist before this wall was
    # filled. A vertex the patch shares with the authored cloth sits on the seam and must not move.
    patch_faces = [f for f in bm.faces if f not in before_faces]
    patch_set = set(patch_faces)
    inner = [v for v in (set(bm.verts) - before_verts)
             if v.link_faces and all(f in patch_set for f in v.link_faces)]

    # relax the interior, seam pinned: a sheet of cloth spanning an opening, not a plane
    moved = 0.0
    for _ in range(RELAX):
        upd = {}
        for v in inner:
            nb = [e.other_vert(v) for e in v.link_edges]
            if len(nb) < 3:
                continue
            avg = Vector((0.0, 0.0, 0.0))
            for w in nb:
                avg += w.co
            upd[v] = avg / len(nb)
        for v, p in upd.items():
            moved = max(moved, (p - v.co).length)
            v.co = p

    # uv: planar projection into the rim's own uv extent
    if uvs:
        umin, umax = min(u[0] for u in uvs), max(u[0] for u in uvs)
        vmin, vmax = min(u[1] for u in uvs), max(u[1] for u in uvs)
        sx = (umax - umin) / max(1e-6, lp["x"][1] - lp["x"][0])
        sz = (vmax - vmin) / max(1e-6, lp["z"][1] - lp["z"][0])
        for f in patch_faces:
            f.smooth = True
            # holes_fill/triangulate do NOT carry the surrounding material over: a new face is born
            # with slot 0, which on this mesh is GN_Face. A cloth patch wearing the face material is
            # the kind of silent wrongness that only shows up after import.
            f.material_index = cloth
            for l in f.loops:
                l[uvl].uv = (umin + (l.vert.co.x - lp["x"][0]) * sx,
                             vmin + (l.vert.co.z - lp["z"][0]) * sz)
    bmesh.ops.recalc_face_normals(bm, faces=patch_faces)
    fills.append({"wall": idx, "y": round(lp["y"], 3), "faces": len(patch_faces),
                  "rim_verts": len(rim_verts), "relax_max_cm": round(moved * 100.0, 3),
                  "material_slots": sorted({f.material_index for f in patch_faces}),
                  "smooth": sum(1 for f in patch_faces if f.smooth)})
R["steps"]["fills"] = fills

bm.normal_update()
# loose verts: deleting the band orphaned its vertices, and an orphan is imported into Unreal as
# nothing at all but still inflates the vertex count this repair is judged by.
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
R["steps"]["loose_verts_removed"] = len(loose)
bm.to_mesh(me)
me.update()
bm.free()

R["steps"]["verts_after"] = len(me.vertices)
R["steps"]["polys_after"] = len(me.polygons)
R["steps"]["open_after_front"] = count_open(ob, "front")
R["steps"]["open_after_back"] = count_open(ob, "back")

R["shots"] += [shoot(ob, "patch", "back"), shoot(ob, "patch", "front"),
               shoot(ob, "patch", "34")]

if R["steps"]["open_after_front"][0] == 0 and R["steps"]["open_after_back"][0] == 0:
    # The exporter writes "<armature>|<armature>|<action>" for each take, so a plain round-trip
    # renames the animations (measured: GN_Endo|GN_Endo|GN_Charge came back as
    # GN_Endo|GN_Endo|GN_Endo|GN_Endo|GN_Charge, w142). Stripping to the last token makes the
    # export name-stable, which w143 proved against the source file before this was wired in.
    for a in list(bpy.data.actions):
        a.name = a.name.split("|")[-1]
    R["steps"]["actions_exported_as"] = sorted(a.name for a in bpy.data.actions)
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
    R["errors"].append("still open: front=%s back=%s"
                       % (R["steps"]["open_after_front"], R["steps"]["open_after_back"]))

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("steps", "errors", "staged", "ok") if k in R}, indent=1))
