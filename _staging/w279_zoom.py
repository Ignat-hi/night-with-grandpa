"""w279_zoom.py -- what IS the shoulder ring? Clay close-ups at the transition, before any edit.

w278 tried to slope a band at z 146.2..154.0 and moved 302 vertices by at most 2.0 cm, because the
measurement says the geometry is 2 cm lower than that: z=144 holds 578 vertices out to r=28.8 cm,
and by z=147 the widest vertex is 18.5 cm. So the "flat shelf" is a near-horizontal annulus at
z ~ 145 joining a skirt of r=29 to a hood tube of r<=19.

That is either (a) a shoulder cape-let, which is a real cloak feature and only needs its underside
to stop reading as a plate, or (b) a modelling ledge that should be a slope. A wide shot cannot
tell them apart, so this renders the transition itself, from four sides, at 75 cm of frame.
"""

import math
import os

import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v2.blend"
SHOTS = r"E:/GNight/_staging"
GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
M = obj.matrix_world
co = [M @ v.co for v in obj.data.vertices]
cx = sum(p.x for p in co) / len(co)
cy = sum(p.y for p in co) / len(co)

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x = 900
sc.render.resolution_y = 900
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "SINGLE"
sh.single_color = (0.63, 0.63, 0.64)
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.curvature_ridge_factor = 1.4
sh.curvature_valley_factor = 1.4
sh.show_shadows = True
sh.shadow_intensity = 0.5
sh.background_type = "VIEWPORT"
sh.background_color = (0.13, 0.14, 0.16)
sc.display.render_aa = "8"

cd = bpy.data.cameras.new("z")
cd.type = "ORTHO"
cd.ortho_scale = 0.78
cam = bpy.data.objects.new("z", cd)
sc.collection.objects.link(cam)
sc.camera = cam

FRONT = math.radians(270.0)
Z = 1.455


def shoot(tag, az, elevate=0.0, body_on=False):
    if body is not None:
        body.hide_render = not body_on
    a = FRONT + math.radians(az)
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), Z + elevate))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, Z)) - loc).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(SHOTS, "w279_%s.png" % tag)
    bpy.ops.render.render(write_still=True)
    print("[w279] shot %s %d bytes" % (tag, os.path.getsize(sc.render.filepath)))


shoot("front", 0.0)
shoot("left", 90.0)
shoot("back", 180.0)
shoot("low", 45.0, elevate=-0.12)   # from below: shows an underhang as a face, not an edge
print("[w279] DONE")
