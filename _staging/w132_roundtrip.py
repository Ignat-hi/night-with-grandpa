"""w132_roundtrip.py -- is a Blender FBX round-trip of the Grandpa source LOSSLESS?

WHY THIS GATE EXISTS. The pelvis hole is authored in Art/GN_Grandpa_v43.fbx (w130 rendered the cloth
against white and it is there; w131 measured no boundary edge and no degenerate face in its band, so it
is a closed-mesh tunnel, not a missing-quad rim). The only way to close it is to edit the source mesh
and re-export. That touches EVERYTHING a reimport depends on: bone names and order, skin weights, UV
sets, material slots, and -- if the file carries any -- animation.

So this does not edit anything. It imports the FBX, re-exports it with the settings the edit will use,
imports the result into a fresh scene, and compares the two numerically. A round-trip that changes any
of these numbers is a round-trip that must not be used, and the hole gets reported instead of patched.

Compared: vertex count, polygon count, island count, material slot names, UV layer names and count,
vertex-group names, bone names and parent order, total weight mass, bounds, and a checksum over the
vertex positions.

Run headless:  blender -b -P w132_roundtrip.py
Writes _staging/w132_roundtrip.json and _staging/w132_roundtrip.fbx.
"""

import bpy
import bmesh
import json
import hashlib
import struct

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT_FBX = r"E:/GNight/_staging/w132_roundtrip.fbx"
REPORT = r"E:/GNight/_staging/w132_roundtrip.json"

R = {"source": FBX, "errors": [], "diff": {}}


def stats(tag):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    d = {"tag": tag, "mesh_objects": len(meshes), "armatures": len(arms),
         "actions": len(bpy.data.actions), "action_names": [a.name for a in bpy.data.actions][:8]}
    if not meshes:
        d["error"] = "no mesh"
        return d
    ob = max(meshes, key=lambda o: len(o.data.vertices))
    me = ob.data
    d["verts"] = len(me.vertices)
    d["polys"] = len(me.polygons)
    d["materials"] = [m.name if m else None for m in me.materials]
    d["uv_layers"] = [u.name for u in me.uv_layers]
    d["vgroups"] = [g.name for g in ob.vertex_groups]
    d["bones"] = [b.name for b in arms[0].data.bones] if arms else []
    d["bone_parents"] = [arms[0].data.bones[b.name].parent.name
                         if arms[0].data.bones[b.name].parent else None
                         for b in arms[0].data.bones] if arms else []
    # object transforms
    d["loc"] = [round(v, 5) for v in ob.location]
    d["scale"] = [round(v, 5) for v in ob.scale]
    # weight mass: sum of every group weight, a single number that moves if weights are renormalised
    me_v = me.vertices
    mass = 0.0
    for v in me_v:
        for g in v.groups:
            mass += g.weight
    d["weight_mass"] = round(mass, 3)
    # bounds
    if me_v:
        xs = [v.co.x for v in me_v]
        ys = [v.co.y for v in me_v]
        zs = [v.co.z for v in me_v]
        d["bounds"] = {"x": [round(min(xs), 4), round(max(xs), 4)],
                       "y": [round(min(ys), 4), round(max(ys), 4)],
                       "z": [round(min(zs), 4), round(max(zs), 4)]}
    # position checksum, order-sensitive
    h = hashlib.sha256()
    for v in me_v:
        h.update(struct.pack("<3f", round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)))
    d["pos_sha"] = h.hexdigest()[:32]
    # island count
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, comps = set(), 0
    for v in bm.verts:
        if v.index in seen:
            continue
        comps += 1
        stack = [v]
        seen.add(v.index)
        while stack:
            cur = stack.pop()
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
    d["islands"] = comps
    bm.free()
    return d


# ---- pass 1: the file as shipped ------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
A = stats("source")
R["source_stats"] = A

# ---- re-export with the settings the edit would use -----------------------------------------
exp = dict(
    filepath=OUT_FBX,
    use_selection=False,
    object_types={"ARMATURE", "MESH"},
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE",
    use_space_transform=True,
    bake_space_transform=False,
    axis_forward="-Z",
    axis_up="Y",
    mesh_smooth_type="FACE",
    use_mesh_modifiers=False,
    use_tspace=False,
    add_leaf_bones=False,
    primary_bone_axis="Y",
    secondary_bone_axis="X",
    use_armature_deform_only=False,
    bake_anim=False,
    path_mode="COPY",
    embed_textures=False,
    batch_mode="OFF",
)
try:
    bpy.ops.export_scene.fbx(**exp)
    R["exported"] = OUT_FBX
except Exception as e:
    R["errors"].append("export: " + str(e)[:300])

# ---- pass 2: read the round-tripped file back ------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    bpy.ops.import_scene.fbx(filepath=OUT_FBX)
    B = stats("roundtrip")
    R["roundtrip_stats"] = B
except Exception as e:
    R["errors"].append("reimport: " + str(e)[:300])
    B = {}

if A and B:
    keys = ["verts", "polys", "islands", "materials", "uv_layers", "vgroups", "bones",
            "bone_parents", "weight_mass", "bounds", "pos_sha", "loc", "scale"]
    for k in keys:
        if A.get(k) != B.get(k):
            R["diff"][k] = {"source": A.get(k), "roundtrip": B.get(k)}
    R["lossless"] = (len(R["diff"]) == 0)

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print("DIFF:", json.dumps(R["diff"], indent=1)[:3000])
print("lossless:", R.get("lossless"))
print("errors:", R["errors"])
