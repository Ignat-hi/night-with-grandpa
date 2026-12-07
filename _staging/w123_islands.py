"""w123_islands.py -- per-island bounds of the SOURCE FBX, focused on the feet.

WHY. w121_torso_front shows each leg ending in a ball joint with the shoe hanging below it as a
separate floating block. There are only two ways that can be true:

    (a) the source model has a gap there (authoring defect inherited from the FBX), or
    (b) the source is continuous and something in Unreal separated the shoe from the shin
        (skinning to a bone that moved, or a cloth binding that took the section over).

Blender answers (a) definitively, and cheaply: connected components of the imported mesh, each with
its own bounds, material and dominant vertex group. If the shoe island's top is below the shin
island's bottom in the source, the gap is authored and the fix belongs in the model. If they overlap,
the gap is manufactured in Unreal and the fix belongs in the pipeline.

Run headless:  blender -b -P w123_islands.py
Writes _staging/w123_islands.json and Saved/shots/w123_src_feet.png.
"""

import bpy
import json
import os
import bmesh
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w123_islands.json"
SHOT = r"E:/GNight/Saved/shots/w123_src_feet.png"

R = {"fbx": FBX, "errors": [], "islands": [], "feet": {}}

# clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
R["mesh_objects"] = [o.name for o in meshes]
if not meshes:
    R["errors"].append("no mesh imported")
else:
    ob = max(meshes, key=lambda o: len(o.data.vertices))
    R["main_object"] = ob.name
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()

    # connected components over edges
    seen = set()
    comps = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        seen.add(v.index)
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur.index)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        comps.append(comp)

    mats = [m.name if m else "None" for m in me.materials]
    vgroups = [g.name for g in ob.vertex_groups]

    for ci, comp in enumerate(comps):
        xs = [bm.verts[i].co.x for i in comp]
        ys = [bm.verts[i].co.y for i in comp]
        zs = [bm.verts[i].co.z for i in comp]
        # dominant material by polygon count touching this component
        cset = set(comp)
        matcount = {}
        for p in bm.faces:
            if p.verts[0].index in cset:
                matcount[p.material_index] = matcount.get(p.material_index, 0) + 1
        dom = max(matcount, key=matcount.get) if matcount else -1
        # dominant vertex group by summed weight
        wsum = {}
        for i in comp:
            for g in me.vertices[i].groups:
                wsum[g.group] = wsum.get(g.group, 0.0) + g.weight
        dg = max(wsum, key=wsum.get) if wsum else -1
        R["islands"].append({
            "i": ci, "verts": len(comp), "faces": sum(matcount.values()),
            "bbox": {"x": [round(min(xs), 4), round(max(xs), 4)],
                     "y": [round(min(ys), 4), round(max(ys), 4)],
                     "z": [round(min(zs), 4), round(max(zs), 4)]},
            "material": mats[dom] if 0 <= dom < len(mats) else None,
            "group": vgroups[dg] if 0 <= dg < len(vgroups) else None,
        })

    # feet: every island whose lowest point is in the bottom 25 cm
    feet = [i for i in R["islands"] if i["bbox"]["z"][1] < 0.25]
    feet.sort(key=lambda i: i["bbox"]["z"][0])
    R["feet"]["islands"] = [{k: i[k] for k in ("i", "verts", "faces", "bbox", "material", "group")}
                            for i in feet]
    # the gap question: for each foot-ish island, the highest island below it that shares x/y
    zs_all = sorted({i["bbox"]["z"][1] for i in R["islands"]})
    R["feet"]["distinct_top_zs_below_0_4"] = [round(z, 4) for z in zs_all if z < 0.4][-12:]

    # a render framed on the feet, so the numbers can be looked at
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 60.0
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    target = Vector((0.0, 0.0, 0.12))
    cam.location = Vector((0.0, -1.15, 0.22))
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="AREA"))
    key.data.energy = 120.0
    key.data.size = 2.0
    key.location = Vector((0.8, -1.4, 1.2))
    kd = target - key.location
    key.rotation_euler = kd.to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(key)

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in
                     bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    sc.render.resolution_x = 900
    sc.render.resolution_y = 900
    sc.render.filepath = SHOT
    sc.world = bpy.data.worlds.new("w") if sc.world is None else sc.world
    try:
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
    except Exception as e:
        R["errors"].append("world: " + str(e)[:120])
    try:
        bpy.ops.render.render(write_still=True)
        R["shot"] = SHOT
    except Exception as e:
        R["errors"].append("render: " + str(e)[:200])

    bm.free()

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ("mesh_objects", "main_object", "errors", "feet")}, indent=1))
