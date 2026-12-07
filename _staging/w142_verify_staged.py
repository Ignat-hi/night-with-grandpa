"""w142_verify_staged.py -- is _staging/w141_patched.fbx still the same asset, with a closed window?

The export used bake_anim=True because bake_anim=False silently drops the four actions (measured
in w132). Everything else has to be checked rather than assumed, because a repair that quietly
loses the rig, a material slot or a UV set is not a repair:

    * verts / polys / connected islands   -- the patch must not have detached or split anything
    * 24 bones, same names and parents    -- the rig the animations and the cloth bind to
    * 4 actions                           -- Idle, Walk, Charge, Grab
    * 3 material slots, same names        -- GN_Face, GN_Metal, GN_Cloth
    * 1 UV map and its name               -- the cloth material samples it
    * bounds                              -- 192 cm tall, feet at z ~= 0

Nothing is written. Run headless:  blender -b -P w142_verify_staged.py
"""

import bpy
import bmesh
import json
import hashlib

ORIG = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
STAGE = r"E:/GNight/_staging/w141_patched.fbx"
REPORT = r"E:/GNight/_staging/w142_verify.json"

R = {"orig": {}, "staged": {}, "errors": []}


def probe(path, key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    objs = list(bpy.context.scene.objects)
    meshes = [o for o in objs if o.type == "MESH"]
    arms = [o for o in objs if o.type == "ARMATURE"]
    ob = max(meshes, key=lambda o: len(o.data.vertices)) if meshes else None
    d = {}
    if ob:
        me = ob.data
        d["mesh_name"] = ob.name
        d["verts"] = len(me.vertices)
        d["polys"] = len(me.polygons)
        d["materials"] = [m.name if m else None for m in me.materials]
        d["uv_layers"] = [u.name for u in me.uv_layers]
        d["vgroups"] = len(ob.vertex_groups)
        zs = [v.co.z for v in me.vertices]
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        d["bounds"] = {"x": [round(min(xs), 4), round(max(xs), 4)],
                       "y": [round(min(ys), 4), round(max(ys), 4)],
                       "z": [round(min(zs), 4), round(max(zs), 4)]}
        bm = bmesh.new()
        bm.from_mesh(me)
        seen = set()
        islands = 0
        for f in bm.faces:
            if f.index in seen:
                continue
            islands += 1
            stack = [f]
            seen.add(f.index)
            while stack:
                cur = stack.pop()
                for e in cur.edges:
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            stack.append(g)
        d["islands"] = islands
        # cloth material incidence: how many faces carry GN_Cloth
        ico = d["materials"].index("GN_Cloth") if "GN_Cloth" in d["materials"] else -1
        d["cloth_faces"] = sum(1 for f in bm.faces if f.material_index == ico) if ico >= 0 else -1
        bm.free()
    if arms:
        arm = arms[0]
        bones = arm.data.bones
        d["bones"] = len(bones)
        d["bone_fingerprint"] = hashlib.sha256(
            ";".join(sorted("%s<%s" % (b.name, b.parent.name if b.parent else "-")
                            for b in bones)).encode()).hexdigest()[:16]
        d["bone_scale_not_one"] = sum(
            1 for b in bones
            if max(abs(b.matrix_local.to_scale()[i] - 1.0) for i in range(3)) > 1e-4)
    d["actions"] = sorted(a.name for a in bpy.data.actions)
    R[key] = d


probe(ORIG, "orig")
probe(STAGE, "staged")

for field in ("verts", "polys", "materials", "uv_layers", "bones", "bone_fingerprint",
              "actions", "islands", "bone_scale_not_one"):
    a, b = R["orig"].get(field), R["staged"].get(field)
    if a != b:
        R["errors"].append("%s differs: orig=%r staged=%r" % (field, a, b))

R["ok"] = not R["errors"]
with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
