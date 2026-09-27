# Correct fill measurement: project the SAME vert set that was used to frame.
import bpy
from bpy_extras.object_utils import world_to_camera_view
scn = bpy.context.scene
me = bpy.data.objects["GN_Grandpa"].data
fslot = set()
for p in me.polygons:
    if p.material_index == 0:
        for li in p.loop_indices:
            fslot.add(me.loops[li].vertex_index)
co = [me.vertices[i].co for i in fslot]
zs = [c.z for c in co]
zmin, zmax = min(zs), max(zs)
print("face region: %d verts, z %.4f..%.4f (h %.4f m)" % (len(co), zmin, zmax, zmax - zmin))
for shot in (1, 2, 5, 6, 7):
    cam = bpy.data.objects.get("GNR_Cam%d" % shot)
    if not cam:
        continue
    scn.camera = cam
    rx, ry = scn.render.resolution_x, scn.render.resolution_y
    bpy.context.view_layer.update()
    if shot in (1, 2, 5):
        # head+shoulders: all verts in the z band that was used for framing
        band = [v.co for v in me.vertices if 1.25 <= v.co.z <= 2.00]
    else:
        band = co
    ys = [world_to_camera_view(scn, cam, p).y for p in band]
    xs = [world_to_camera_view(scn, cam, p).x for p in band]
    fill = (max(ys) - min(ys)) * 100.0
    print("  cam%d  res %dx%d  MEASURED fill %5.1f%%  %s   ndc x %.3f..%.3f  y %.3f..%.3f"
          % (shot, rx, ry, fill, "OK" if 60.0 <= fill <= 80.0 else "OUT OF BAND",
             min(xs), max(xs), min(ys), max(ys)))
