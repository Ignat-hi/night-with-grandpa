import bpy
from mathutils import Vector

scn = bpy.context.scene
cam = bpy.data.objects.get("GN_ShotCam")
for c in list(cam.constraints):
    cam.constraints.remove(c)
scn.camera = cam
scn.render.engine = 'CYCLES'
scn.cycles.samples = 128
scn.cycles.use_denoising = True
try:
    scn.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
scn.render.resolution_x = 1280
scn.render.resolution_y = 1280
scn.render.image_settings.file_format = 'PNG'

def shoot(pos, target, lens, path):
    cam.data.lens = lens
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered:", path)

shoot((0.0, -1.6, 1.66), (0.0,-0.06,1.64), 50, r"E:/GNight/Art/WIP/endo_v26_pov.png")
shoot((0.0, -3.4, 1.05), (0,0,0.95), 40, r"E:/GNight/Art/WIP/endo_v26_front.png")
shoot((3.2, 0.0, 1.05), (0,0,0.95), 42, r"E:/GNight/Art/WIP/endo_v26_right.png")
scn.render.engine = 'BLENDER_EEVEE'
print("ALL CYCLES RENDERS DONE")
