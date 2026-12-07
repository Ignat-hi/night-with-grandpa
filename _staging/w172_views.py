"""w172_views.py -- see the two shells as separate surfaces, flat-shaded, no lighting games.

WHY. Every number so far describes a rim's bounding box or a radius bucket, and the two disagree
with each other in ways that matter: the hood's hem is at z 147.40 with a plan centre at y +8.75,
the cloak's shoulder ring is at z 144.02 centred y -2.00, and their radii per angle do not line up
as either "inside" or "outside". Bucketing the lowest sliver of the hem also only sampled a
partial loop (the hem folds upward), so those radii describe part of a rim, not the rim.

A flat-shaded split view answers the actual question -- which surface is on which side of which --
without a lighting model. Skirt is grey, hood is blue, everything else is dark red.

Views:
  top       orthographic from +Z, whole garment footprint
  top_zoom  orthographic from +Z, the neck footprint only
  threeq    perspective 3/4 from front-left-above at the shoulder
  front     orthographic from the front, shoulder band only

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w172_views.py
"""

import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/Saved/shots/w172"
os.makedirs(OUT, exist_ok=True)
R = {"errors": []}


def log(m):
    print("[w172] " + str(m))


def islands_of(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], set()
        seen.add(v.index)
        while stack:
            cur = stack.pop()
            comp.add(cur.index)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        out.append(comp)
    return out


def flat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = False
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)
    m.roughness = 1.0
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    src = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = src.data
    bm = bmesh.new()
    bm.from_mesh(me)
    comps = islands_of(bm)
    mats = {m.name: i for i, m in enumerate(me.materials) if m}

    cloth = set()
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials[p.material_index] else ""
        if nm.startswith("GN_Cloth"):
            cloth.update(p.vertices)
    ci = [c for c in comps if c & cloth]
    skirt = max(ci, key=len)
    hood = sorted(ci, key=len)[-2]
    log("skirt=%d hood=%d total_comps=%d" % (len(skirt), len(hood), len(comps)))
    bm.free()

    def make(name, keep, rgb):
        o = src.copy()
        o.data = src.data.copy()
        o.name = name
        o.data.name = name + "_mesh"
        bpy.context.collection.objects.link(o)
        b = bmesh.new()
        b.from_mesh(o.data)
        b.verts.ensure_lookup_table()
        kill = [v for v in b.verts if v.index not in keep]
        bmesh.ops.delete(b, geom=kill, context="VERTS")
        b.to_mesh(o.data)
        b.free()
        o.data.materials.clear()
        o.data.materials.append(flat(name + "_m", rgb))
        return o

    body = set(range(len(me.vertices))) - set(skirt) - set(hood)
    o_skirt = make("SKIRT", skirt, (0.75, 0.75, 0.78))
    o_hood = make("HOOD", hood, (0.10, 0.35, 0.95))
    o_body = make("REST", body, (0.45, 0.06, 0.06))
    src.hide_render = True

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_backface_culling = False
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sc.render.resolution_x = 1100
    sc.render.resolution_y = 1100
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0.02, 0.02, 0.02)

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    def shoot(name, loc, target, ortho=None, res=(1100, 1100)):
        cam.location = Vector(loc)
        d = Vector(target) - Vector(loc)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if ortho:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = ortho
        else:
            cam.data.type = "PERSP"
            cam.data.lens = 50
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
        log("shot " + name)

    # whole garment from above: z is up, so this shows the two rims' footprints
    shoot("top", (0.0, 0.0, 2.5), (0.0, 0.0, 1.30), ortho=0.80)
    # the neck footprint: 44 cm across
    shoot("top_zoom", (0.0, 0.03, 2.5), (0.0, 0.03, 1.44), ortho=0.44)
    # shoulder from a 3/4 high angle
    shoot("threeq", (0.55, -1.15, 2.00), (0.0, 0.04, 1.44), ortho=0.55)
    # straight on at the shoulder band, front
    shoot("front", (0.0, -2.5, 1.44), (0.0, 0.03, 1.44), ortho=0.44)
    # straight on from behind
    shoot("back", (0.0, 2.5, 1.44), (0.0, 0.03, 1.44), ortho=0.44)

    with open(os.path.join(OUT, "report.json"), "w") as f:
        json.dump(R, f, indent=1)
    log("done -> " + OUT)


main()
