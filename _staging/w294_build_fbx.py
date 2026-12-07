"""w294_build_fbx.py -- rebuild Art/GN_Grandpa_v43.fbx with the reshaped garment, and gate it.

WHAT THIS DOES, in order, and why in this order:

  1. import the SHIPPED fbx. It is the only file that carries the w174 repairs (lofted boots, the
     lowered hood hem, the extruded face-card rim). Exporting from GN_Endo_v46_ClothPrep.blend
     instead would silently revert all three, because that blend predates them.
  2. measure the shipped mesh's `UVMap` over its CLOTH faces -- that is the layer the material
     samples, and the rebuild has to reproduce it.
  3. append GN_Cloth_Source from the v4 candidate. libraries.load, not a scene merge, so only the
     garment comes across.
  4. choose which of the garment's two UV layers is the one to keep, BY MEASUREMENT: the layer whose
     UV bounding box is closest to the shipped `UVMap`. The garment's layers are
     GN_Cloth_UV0_TrimChart and GN_Cloth_UV1_Cylindrical; "UV0" is the naming convention, not proof.
  5. point the garment's material slot at the BODY's GN_Cloth datablock. Without this, join() sees a
     different material datablock, appends it, and the asset ships with four slots where the engine
     expects three -- and the cloth renders with the wrong material.
  6. delete the body's cloth faces (material GN_Cloth) plus any vertex left with no face.
  7. join, then gate: material order, per-slot face counts, vertex count, group count, unweighted
     vertices, bounds, island count.
  8. export with w174's exact flags (mesh_smooth_type="FACE", so faces must be marked smooth or the
     cape ships faceted).

Nothing is promoted here. The output is _staging/w294_v43_v4.fbx, and w295verifies it after a
round-trip through the importer.

Read-only on every input. Writes _staging/w294_build.json.

Run: blender -b -P w294_build_fbx.py
"""

import json
import os

import bpy

V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
FBX_IN = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w294_v43_v4.fbx"
REPORT = r"E:/GNight/_staging/w294_build.json"

BODY = "GN_Grandpa"
GARMENT = "GN_Cloth_Source"
CLOTH_MAT = "GN_Cloth"

R = {"errors": [], "gates": {}, "uv": {}, "before": {}, "after": {}}


def L(m):
    print("[w294] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


def uv_bbox(me, layer_name, only_mat=None):
    """UV bbox of a UV layer, optionally restricted to faces using one material name."""
    lay = me.uv_layers.get(layer_name)
    if lay is None:
        return None
    us, vs = [], []
    for p in me.polygons:
        if only_mat is not None:
            nm = me.materials[p.material_index].name if me.materials[p.material_index] else ""
            if nm != only_mat:
                continue
        for li in p.loop_indices:
            uv = lay.data[li].uv
            us.append(uv.x)
            vs.append(uv.y)
    if not us:
        return None
    return {"u": [round(min(us), 4), round(max(us), 4)],
            "v": [round(min(vs), 4), round(max(vs), 4)], "n": len(us)}


def faces_per_slot(me):
    out = {}
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials[p.material_index] else "<none>"
        out[nm] = out.get(nm, 0) + 1
    return out


def islands(me):
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[b] = a
    seen = {}
    for i in range(len(me.vertices)):
        seen.setdefault(find(i), []).append(i)
    return len(seen)


try:
    # ---------------------------------------------------------------- 1. the shipped mesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX_IN)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if len(meshes) != 1:
        raise RuntimeError("expected 1 mesh in the shipped fbx, got %d" % len(meshes))
    body = meshes[0]
    bme = body.data
    R["before"] = {
        "object": body.name,
        "verts": len(bme.vertices), "polys": len(bme.polygons),
        "materials": [m.name if m else None for m in bme.materials],
        "faces_per_slot": faces_per_slot(bme),
        "groups": len(body.vertex_groups),
        "uv_layers": [u.name for u in bme.uv_layers],
        "islands": islands(bme),
        "armatures": [a.name for a in arms],
        "actions": sorted(a.name for a in bpy.data.actions),
    }
    L("BEFORE verts=%d polys=%d mats=%s" % (len(bme.vertices), len(bme.polygons),
                                            R["before"]["materials"]))
    R["uv"]["shipped_cloth_uvmap"] = uv_bbox(bme, "UVMap", CLOTH_MAT)

    cloth_slot = None
    for i, m in enumerate(bme.materials):
        if m is not None and m.name == CLOTH_MAT:
            cloth_slot = i
    R["gates"]["body_has_cloth_slot"] = cloth_slot is not None
    if cloth_slot is None:
        raise RuntimeError("no %s material slot on the shipped mesh" % CLOTH_MAT)
    body_cloth_mat = bme.materials[cloth_slot]

    # ---------------------------------------------------------------- 3. append the garment
    # libraries.load pulls INDIRECT dependencies too: the garment's armature modifier pointed at
    # GN_Endo in the v4 file, so its four actions come across under clean names (GN_Idle ...) while
    # the shipped file already has them as GN_Endo|GN_Endo|GN_Idle. Exporting both sets would create
    # four duplicate AnimSequences in Unreal, so the baseline is recorded and the extras are removed.
    actions_baseline = {a.name for a in bpy.data.actions}
    with bpy.data.libraries.load(V4) as (data_from, data_to):
        if GARMENT not in data_from.objects:
            raise RuntimeError("%s not in %s (found %s)" % (GARMENT, V4, data_from.objects))
        data_to.objects = [GARMENT]
    cloth = data_to.objects[0]
    Bpy_extra = [a for a in bpy.data.actions if a.name not in actions_baseline]
    R["actions_brought_by_append"] = sorted(a.name for a in Bpy_extra)
    for a in Bpy_extra:
        bpy.data.actions.remove(a)
    if cloth.animation_data is not None:
        cloth.animation_data_clear()
    R["actions_after_append_cleanup"] = sorted(a.name for a in bpy.data.actions)
    bpy.context.scene.collection.objects.link(cloth)
    cme = cloth.data
    R["garment"] = {
        "verts": len(cme.vertices), "polys": len(cme.polygons),
        "materials": [m.name if m else None for m in cme.materials],
        "groups": len(cloth.vertex_groups),
        "uv_layers": [u.name for u in cme.uv_layers],
        "matrix_world_identity": all(
            abs(cloth.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-6
            for i in range(4) for j in range(4)),
        "modifiers": [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None)
                      for m in cloth.modifiers],
    }
    L("GARMENT verts=%d polys=%d uv=%s identity=%s"
      % (len(cme.vertices), len(cme.polygons), R["garment"]["uv_layers"],
         R["garment"]["matrix_world_identity"]))

    # ---------------------------------------------------------------- 4. which UV layer to keep
    boxes = {n: uv_bbox(cme, n) for n in [u.name for u in cme.uv_layers]}
    R["uv"]["garment"] = boxes
    target = R["uv"]["shipped_cloth_uvmap"]

    def dist(b):
        if not b or not target:
            return 1e9
        return (abs(b["u"][0] - target["u"][0]) + abs(b["u"][1] - target["u"][1]) +
                abs(b["v"][0] - target["v"][0]) + abs(b["v"][1] - target["v"][1]))

    ranked = sorted([n for n, b in boxes.items() if b], key=lambda n: dist(boxes[n]))
    keep = ranked[0] if ranked else None
    R["uv"]["chosen"] = keep
    R["uv"]["ranking"] = [{"layer": n, "bbox_distance": round(dist(boxes[n]), 4)} for n in ranked]
    L("UV chosen=%s ranking=%s" % (keep, R["uv"]["ranking"]))
    R["gates"]["uv_chosen"] = keep is not None
    if keep is None:
        raise RuntimeError("garment carried no usable UV layer")

    for other in [u.name for u in cme.uv_layers]:
        if other != keep:
            cme.uv_layers.remove(cme.uv_layers[other])
    cme.uv_layers[0].name = "UVMap"
    R["uv"]["kept_as"] = "UVMap"

    # ---------------------------------------------------------------- 5. one material datablock
    cme.materials[0] = body_cloth_mat
    R["gates"]["garment_material_shared"] = cme.materials[0] is body_cloth_mat

    # ---------------------------------------------------------------- smoothing + transform
    for p in cme.polygons:
        p.use_smooth = True          # mesh_smooth_type="FACE" exports these flags
    R["gates"]["garment_all_smooth"] = all(p.use_smooth for p in cme.polygons)

    cloth.modifiers.clear()          # join() keeps the active object's modifiers only
    cloth.parent = None
    if not R["garment"]["matrix_world_identity"]:
        bpy.context.view_layer.objects.active = cloth
        cloth.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        L("garment transform applied")

    # ---------------------------------------------------------------- 6. remove the old cloth
    # bmesh, not the operator: `bpy.ops.mesh.delete` silently deleted nothing in the first run
    # (verts 26 335 -> 26 335), and an operator that fails quietly at this step ships every vertex
    # twice. bmesh either removes the faces or raises.
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(bme)
    bm.faces.ensure_lookup_table()
    doomed = [f for f in bm.faces if bme.materials[f.material_index] is body_cloth_mat]
    R["gates"]["old_cloth_faces_present"] = len(doomed) > 0
    R["old_cloth_faces"] = len(doomed)
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(bme)
    bm.free()
    bme.update()
    R["after_delete"] = {"verts": len(bme.vertices), "polys": len(bme.polygons),
                         "removed_verts": len(loose), "faces_per_slot": faces_per_slot(bme)}
    L("AFTER DELETE verts=%d polys=%d (removed %d loose verts)"
      % (len(bme.vertices), len(bme.polygons), len(loose)))
    R["gates"]["delete_actually_removed"] = (
        0 < len(bme.vertices) < R["before"]["verts"] and
        R["after_delete"]["faces_per_slot"].get("GN_Cloth") in (0, None))

    # ---------------------------------------------------------------- 7. join
    bpy.ops.object.select_all(action="DESELECT")
    cloth.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    mme = merged.data
    R["after"] = {
        "object": merged.name,
        "verts": len(mme.vertices), "polys": len(mme.polygons),
        "materials": [m.name if m else None for m in mme.materials],
        "faces_per_slot": faces_per_slot(mme),
        "groups": len(merged.vertex_groups),
        "uv_layers": [u.name for u in mme.uv_layers],
        "islands": islands(mme),
        "smooth_faces": sum(1 for p in mme.polygons if p.use_smooth),
    }
    unweighted = sum(1 for v in mme.vertices if sum(g.weight for g in v.groups) <= 1e-6)
    R["after"]["unweighted"] = unweighted
    zs = [v.co.z for v in mme.vertices]
    R["after"]["z_cm"] = [round(min(zs) * 100, 2), round(max(zs) * 100, 2)]
    R["uv"]["merged_cloth_uvmap"] = uv_bbox(mme, "UVMap", CLOTH_MAT)
    L("AFTER JOIN verts=%d polys=%d mats=%s groups=%d islands=%d unweighted=%d"
      % (len(mme.vertices), len(mme.polygons), R["after"]["materials"],
         R["after"]["groups"], R["after"]["islands"], unweighted))

    # ---------------------------------------------------------------- gates
    expect_mats = ["GN_Face", "GN_Metal", "GN_Cloth"]
    R["gates"]["material_order"] = [m.name if m else None for m in mme.materials] == expect_mats
    R["gates"]["no_duplicate_material"] = not any(
        (m.name if m else "").endswith(".001") for m in mme.materials)
    R["gates"]["cloth_faces_match_v4"] = (R["after"]["faces_per_slot"].get("GN_Cloth") ==
                                         R["garment"]["polys"])
    R["gates"]["no_unweighted"] = unweighted == 0
    R["gates"]["single_uv"] = len(mme.uv_layers) == 1
    R["gates"]["all_smooth"] = R["after"]["smooth_faces"] == len(mme.polygons)
    R["gates"]["height_cm_in_range"] = 170.0 <= (R["after"]["z_cm"][1] - R["after"]["z_cm"][0]) <= 205.0
    R["gates"]["armature_survived"] = any(o.type == "ARMATURE" for o in bpy.context.scene.objects)
    # island count: the shipped mesh had N, two of them were the old garment, and the new garment
    # brings its own two. So N - 2 + 2 == N. A change means geometry was merged or duplicated.
    R["gates"]["island_count_unchanged"] = R["after"]["islands"] == R["before"]["islands"]
    R["actions_before"] = R["before"]["actions"]
    R["actions_now"] = sorted(a.name for a in bpy.data.actions)
    R["gates"]["actions_survived"] = R["actions_now"] == R["actions_before"]

    blocking = [k for k, v in R["gates"].items() if v is not True]
    R["blocking"] = blocking
    L("GATES blocking=%s" % (blocking,))

    if blocking:
        raise RuntimeError("refusing to export: %s" % blocking)

    # ---------------------------------------------------------------- 8. export (w174 flags)
    for a in list(bpy.data.actions):
        a.name = a.name.split("|")[-1]
    R["actions_exported_as"] = sorted(a.name for a in bpy.data.actions)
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
    R["staged_bytes"] = os.path.getsize(STAGE)
    L("STAGED %s (%d bytes)" % (STAGE, R["staged_bytes"]))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-1600:])
    L("ERROR " + R["errors"][-1])

save()
L("DONE errors=%d" % len(R["errors"]))
