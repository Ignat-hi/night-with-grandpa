# Framing + eye-in-frame numbers for the two close-up shots (no render).
import bpy, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

scn = bpy.context.scene
ob = bpy.data.objects["GN_Grandpa"]
me = ob.data
UV = [tuple(d.uv) for d in me.uv_layers[0].data]

def uv_of(px, py):
    return (px / 4320.0, 1.0 - py / 4320.0)
sel = {"R": [], "L": []}
for nm, (x0, x1, y0, y1) in (("R", (1278, 1677, 2171, 2303)),
                             ("L", (2275, 2678, 2204, 2342))):
    u0, v1 = uv_of(x0, y1); u1, v0 = uv_of(x1, y0)
    a, b, c2, d = min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1)
    for p in me.polygons:
        if p.material_index != 0:
            continue
        for li in p.loop_indices:
            u, v = UV[li]
            if a <= u <= b and c2 <= v <= d:
                sel[nm].append(me.vertices[me.loops[li].vertex_index].co.copy())

fslot = set()
for p in me.polygons:
    if p.material_index == 0:
        for li in p.loop_indices:
            fslot.add(me.loops[li].vertex_index)
vs = [me.vertices[i].co for i in fslot]
xs = [p.x for p in vs]; ys = [p.y for p in vs]; zs = [p.z for p in vs]
C = Vector(((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2))
HH = max(zs) - min(zs)
print("face-slot region: %d verts  centre %s  height %.4f m" % (len(vs), [round(v, 4) for v in C], HH))
print("  bbox x %.4f..%.4f  y %.4f..%.4f  z %.4f..%.4f" %
      (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))

for shot in (6, 7):
    cam = bpy.data.objects.get("GNR_Cam%d" % shot)
    if not cam:
        print("GNR_Cam%d MISSING" % shot); continue
    scn.camera = cam
    rx, ry = scn.render.resolution_x, scn.render.resolution_y
    bpy.context.view_layer.update()
    tops = [v.co for v in me.vertices if v.co.z > max(zs) - 0.006]
    bots = [v.co for v in me.vertices if v.co.z < min(zs) + 0.006]
    ty = [world_to_camera_view(scn, cam, p).y for p in tops]
    by = [world_to_camera_view(scn, cam, p).y for p in bots]
    fill = abs(min(ty) - max(by)) * 100.0
    print("GNR_Cam%d  loc %s  lens %.0fmm  res %dx%d" %
          (shot, [round(v, 3) for v in cam.location], cam.data.lens, rx, ry))
    print("   MEASURED face fill = %.1f%% of frame height (gate 60-80)  -> %s" %
          (fill, "OK" if 60.0 <= fill <= 80.0 else "OUT OF BAND"))
    for nm in sel:
        pts = [world_to_camera_view(scn, cam, p) for p in sel[nm]]
        us = [q.x for q in pts]; vs2 = [q.y for q in pts]
        print("   %s eye px  x %d..%d  y_from_top %d..%d  (w %d h %d)" % (
            nm, min(us)*rx, max(us)*rx, (1-max(vs2))*ry, (1-min(vs2))*ry,
            (max(us)-min(us))*rx, (max(vs2)-min(vs2))*ry))
