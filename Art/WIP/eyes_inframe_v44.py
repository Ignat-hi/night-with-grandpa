# Closed-loop verification: where are the eyes in frame, and is the render
# actually bright THERE?  Read-only.  No aesthetic judgement.
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

scn = bpy.context.scene
ob = bpy.data.objects["GN_Grandpa"]
me = ob.data
uvl = me.uv_layers[0]
UV = [tuple(d.uv) for d in uvl.data]

# face verts, with UV, that fall inside the NEW painted apertures (4320 -> UV)
def uv_of(px, py):
    return (px / 4320.0, 1.0 - py / 4320.0)
targets = {}
for nm, (x0, x1, y0, y1) in (("R", (1278, 1677, 2171, 2303)),
                             ("L", (2275, 2678, 2204, 2342))):
    u0, v1 = uv_of(x0, y1); u1, v0 = uv_of(x1, y0)
    targets[nm] = (min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1))
    print(f"{nm} aperture UV box u {targets[nm][0]:.4f}..{targets[nm][1]:.4f} "
          f"v {targets[nm][2]:.4f}..{targets[nm][3]:.4f}")

sel = {"R": [], "L": []}
for p in me.polygons:
    if p.material_index != 0:
        continue
    for li in p.loop_indices:
        u, v = UV[li]
        for nm, (a, b, c2, d) in targets.items():
            if a <= u <= b and c2 <= v <= d:
                sel[nm].append(me.vertices[me.loops[li].vertex_index].co.copy())
for nm in sel:
    print(f"{nm}: {len(sel[nm])} face verts inside the painted aperture")

# NOTE: the face UV is a planar XZ projection (corr(u,x)=0.9987), so v maps to
# z directly and v is NOT flipped the way a texture image is.  Report both
# interpretations' 3D extent so the numbers are unambiguous.
for nm in sel:
    if not sel[nm]:
        continue
    xs = [p.x for p in sel[nm]]; ys = [p.y for p in sel[nm]]; zs = [p.z for p in sel[nm]]
    print(f"  {nm} 3D bbox x {min(xs):.4f}..{max(xs):.4f}  y {min(ys):.4f}..{max(ys):.4f}  "
          f"z {min(zs):.4f}..{max(zs):.4f}")
    print(f"  {nm} centre {(sum(xs)/len(xs)):.4f} {(sum(ys)/len(ys)):.4f} {(sum(zs)/len(zs)):.4f}")

print()
for shot in (1, 2, 5):
    cam = bpy.data.objects.get("GNR_Cam%d" % shot)
    if not cam:
        print("no cam", shot); continue
    print(f"--- GNR_Cam{shot}  loc {[round(v,3) for v in cam.location]} ---")
    for nm in sel:
        if not sel[nm]:
            continue
        pts = [world_to_camera_view(scn, cam, p) for p in sel[nm]]
        us = [q.x for q in pts]; vs = [q.y for q in pts]
        print(f"   {nm} ndc  x {min(us):.4f}..{max(us):.4f}  y {min(vs):.4f}..{max(vs):.4f}"
              f"   (px in {scn.render.resolution_x}x{scn.render.resolution_y}: "
              f"x {min(us)*scn.render.resolution_x:.0f}..{max(us)*scn.render.resolution_x:.0f}, "
              f"y_from_top {(1-max(vs))*scn.render.resolution_y:.0f}..{(1-min(vs))*scn.render.resolution_y:.0f})")
