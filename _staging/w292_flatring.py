"""w292_flatring.py -- tilt the two flat shelves the reshape introduced, and prove it in a frame.

WHY. w291 found, in v4, two horizontal patches that do not exist in the shipped mesh:
    z 55.0 cm   168 faces  17.0 cm^2   r 21.5..35.2   nz +0.498
    z 70.0 cm   140 faces  11.6 cm^2   r 19.2..31.7   nz -0.998
The control (w291b, Art/GN_Grandpa_v43.fbx) has NO horizontal cluster anywhere in z 40..80 cm, so
these are new, and the z=70 one is the dark square the w288 body-on frame shows at mid-thigh. A
patch that faces straight down reads as a hole because it is lit from above.

Each patch is an annulus of faces whose vertices all sit at one height, so the surface doubles over
into a shelf. The repair gives the shelf a slope: every vertex in it is moved vertically by
K * (r - r_median), so the annulus becomes a shallow cone. That preserves the garment's radius at
every azimuth (the silhouette does not move) and only redistributes the height inside the shelf.

A GUARD, because a wrong repair is worse than a square: the move is applied only where the measured
pattern is actually a shelf -- at least 40 vertices within 1.2 mm of one height, spanning at least
4 cm of radius. Anything else is reported and left alone.

Then the census is re-run on the RESULT (the z 40..80 window must be empty), and two clay frames are
rendered with the w288 harness so the verdict is a picture, not a number.

Writes Art/WIP/GN_Cloak_Candidate_v7.blend. v4 is opened read-only and never written.

Run: blender -b -P w292_flatring.py
"""

import json
import math
import os

import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v7.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w292_flatring.json"
GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

TARGETS = (0.550, 0.700)   # metres, from w291
SNAP = 0.0012              # 1.2 mm
K = 0.50                   # vertical cm per radial cm
CLAMP = 0.040              # metres
MIN_VERTS = 40
MIN_SPAN = 0.040           # metres of radius

R = {"errors": [], "shelves": [], "verify": {}, "shots": []}


def L(m):
    print("[w292] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


def horizontal_census(me, z_lo, z_hi):
    """Faces within 30 deg of horizontal whose centre is inside [z_lo, z_hi]. Same rule as w291."""
    out = []
    for p in me.polygons:
        if abs(p.normal.z) <= 0.866:
            continue
        c = p.center
        if z_lo <= c.z <= z_hi:
            out.append({"z": c.z, "r": math.hypot(c.x, c.y), "nz": p.normal.z, "area": p.area})
    return out


try:
    bpy.ops.wm.open_mainfile(filepath=SRC)
    obj = bpy.data.objects[GARMENT]
    body = bpy.data.objects.get(BODY)
    me = obj.data
    M = obj.matrix_world
    world = [M @ v.co for v in me.vertices]
    cx = sum(p.x for p in world) / len(world)
    cy = sum(p.y for p in world) / len(world)
    z_mid = 0.5 * (min(p.z for p in world) + max(p.z for p in world))

    R["before"] = {"horizontal_in_40_80": len(horizontal_census(me, 0.40, 0.80))}

    moved_total = 0
    for t in TARGETS:
        idx = [i for i, p in enumerate(world) if abs(p.z - t) < SNAP]
        rs = [math.hypot(world[i].x - cx, world[i].y - cy) for i in idx]
        rec = {"z_cm": round(t * 100, 1), "verts": len(idx)}
        if idx:
            rec["r_cm"] = [round(min(rs) * 100, 2), round(max(rs) * 100, 2)]
            rec["span_cm"] = round((max(rs) - min(rs)) * 100, 2)
        shelf = bool(idx) and len(idx) >= MIN_VERTS and (max(rs) - min(rs)) >= MIN_SPAN
        rec["is_shelf"] = shelf
        if not shelf:
            rec["action"] = "left alone (guard)"
            R["shelves"].append(rec)
            L("z=%.1f cm: %d verts, guard refused" % (t * 100, len(idx)))
            continue
        r_med = sorted(rs)[len(rs) // 2]
        moved = 0
        for i, r in zip(idx, rs):
            dz = K * (r - r_med)
            dz = max(-CLAMP, min(CLAMP, dz))
            if abs(dz) < 1e-6:
                continue
            v = me.vertices[i]
            # move in the object's own local space: the garment's matrix has no scale here, but
            # convert the world-space dz back through it so the repair is frame-correct.
            v.co.z += dz / (M.to_3x3() @ Vector((0, 0, 1))).z
            moved += 1
        me.update()
        world = [M @ v.co for v in me.vertices]
        rec["moved"] = moved
        rec["action"] = "tilted into a cone (K=%.2f)" % K
        rec["dz_max_cm"] = round(min(CLAMP, max(abs(K * (max(rs) - r_med)), abs(K * (min(rs) - r_med)))) * 100, 2)
        moved_total += moved
        R["shelves"].append(rec)
        L("z=%.1f cm: %d verts, moved %d, %s" % (t * 100, len(idx), moved, rec["action"]))

    R["moved_total"] = moved_total
    R["after"] = {"horizontal_in_40_80": len(horizontal_census(me, 0.40, 0.80))}
    L("horizontal faces in z 40..80 cm: %d -> %d"
      % (R["before"]["horizontal_in_40_80"], R["after"]["horizontal_in_40_80"]))
    R["verify"]["horizontal_cleared"] = R["after"]["horizontal_in_40_80"] == 0

    # weights must be untouched: the repair moves vertices, it does not re-skin them
    R["verify"]["verts"] = len(me.vertices)
    R["verify"]["polys"] = len(me.polygons)
    R["verify"]["groups"] = len(obj.vertex_groups)
    unweighted = sum(1 for v in me.vertices if sum(g.weight for g in v.groups) <= 1e-6)
    R["verify"]["unweighted"] = unweighted

    bpy.ops.wm.save_as_mainfile(filepath=DST)
    save()

    # ---------------------------------------------------------------- clay frames (w288 harness)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1020
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.62, 0.63)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.curvature_ridge_factor = 1.3
    sh.curvature_valley_factor = 1.3
    sh.show_shadows = False
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.14, 0.15, 0.17)
    sc.display.render_aa = "8"

    cd = bpy.data.cameras.new("c")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def shoot(tag, az, body_on=False, ortho=2.05, zc=None):
        if body is not None:
            body.hide_render = not body_on
        cd.ortho_scale = ortho
        a = math.radians(270.0 + az)
        zz = z_mid if zc is None else zc
        loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz))
        cam.location = loc
        cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(SHOTS, "w292_%s.png" % tag)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        R["shots"].append({"tag": tag, "png": path})
        save()

    shoot("body_front", 0.0, True)
    shoot("cloak_three_quarter", 315.0)
    shoot("thigh_front", 0.0, True, ortho=0.55, zc=0.72)
    L("DONE moved=%d shots=%d errors=%d" % (moved_total, len(R["shots"]), len(R["errors"])))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-1200:])
    L("ERROR " + R["errors"][-1])

save()
for e in R["errors"]:
    L("  ERROR " + e)
