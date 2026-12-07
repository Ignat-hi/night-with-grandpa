"""w170_probe2.py -- the collar, measured directly, because w169 proved there is no collar loop.

w169's finding is the reason this exists. The skirt's 840 boundary edges trace to 25 loops whose
highest mean z is 26.6 cm -- every one of them is in the tattered hem. So the top of the skirt is
NOT an open rim with a boundary: it is a rolled/closed edge, which means "extrude the collar loop
upward" is not available as a repair. What is needed instead is the top vertex ring itself, and its
radial position against the hood's bottom rim, so the extension either slides under the hood or has
to taper inward.

Also measured here, because the face repair needs it:
  - the face border's per-vertex normal, so the rim turns BACKWARD (+Y) and not inward randomly;
  - the vertex groups driving the face border, so the new rim inherits exactly the same weights;
  - the UV layer name and the border's UV span, so rim UVs can be inherited rather than invented.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w170_probe2.py
"""

import bpy
import bmesh
import json
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w170_probe2.json"
R = {"errors": []}


def log(m):
    print("[w170p] " + str(m))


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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    comps = islands_of(bm)

    mi = {m.name: i for i, m in enumerate(me.materials) if m}

    def verts_of_mats(names):
        s = set()
        for p in me.polygons:
            nm = me.materials[p.material_index].name if me.materials[p.material_index] else ""
            if nm in names:
                s.update(p.vertices)
        return s

    cloth = verts_of_mats({n for n in mi if n.startswith("GN_Cloth")})
    metal = verts_of_mats({n for n in mi if n.startswith("GN_Metal")})
    face = verts_of_mats({n for n in mi if n.startswith("GN_Face")})

    ci = [c for c in comps if c & cloth]
    skirt = max(ci, key=len)
    hood = sorted(ci, key=len)[-2]
    log("skirt=%d hood=%d" % (len(skirt), len(hood)))

    # ---------- A. the skirt's top: bands, and the actual top vertices ----------
    bands = []
    for z0 in (136.0, 138.0, 140.0, 141.0, 142.0, 143.0, 143.5):
        pts = [me.vertices[i].co for i in skirt if z0 * 0.01 <= me.vertices[i].co.z < (z0 + 1.0) * 0.01]
        if not pts:
            continue
        xs = [p.x for p in pts]; ys = [p.y for p in pts]
        cx = sum(xs) / len(xs); cy = sum(ys) / len(ys)
        rad = [math.hypot(p.x - cx, p.y - cy) for p in pts]
        bands.append({
            "z_cm": [z0, z0 + 1.0], "n": len(pts),
            "x_cm": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
            "y_cm": [round(min(ys) * 100, 2), round(max(ys) * 100, 2)],
            "centre_cm": [round(cx * 100, 2), round(cy * 100, 2)],
            "radius_cm": [round(min(rad) * 100, 2), round(max(rad) * 100, 2)],
        })
        log("  skirt band %.1f-%.1f n=%4d x=%.2f..%.2f y=%.2f..%.2f centre=(%.2f,%.2f) r=%.2f..%.2f" % (
            z0, z0 + 1, len(pts), bands[-1]["x_cm"][0], bands[-1]["x_cm"][1],
            bands[-1]["y_cm"][0], bands[-1]["y_cm"][1],
            bands[-1]["centre_cm"][0], bands[-1]["centre_cm"][1],
            bands[-1]["radius_cm"][0], bands[-1]["radius_cm"][1]))
    R["skirt_bands"] = bands

    # the top ring: everything in the top 1 cm of the skirt
    zmax = max(me.vertices[i].co.z for i in skirt)
    top = [i for i in skirt if me.vertices[i].co.z >= zmax - 0.01]
    pts = [me.vertices[i].co for i in top]
    R["skirt_top"] = {
        "zmax_cm": round(zmax * 100, 3),
        "n": len(top),
        "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
        "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)],
    }
    log("  SKIRT TOP z>=%.2f cm: n=%d x=%.2f..%.2f y=%.2f..%.2f" % (
        zmax * 100 - 1, len(top), R["skirt_top"]["x_cm"][0], R["skirt_top"]["x_cm"][1],
        R["skirt_top"]["y_cm"][0], R["skirt_top"]["y_cm"][1]))

    # is the top closed?  count boundary verts among the top ring
    bset = {v.index for e in bm.edges if len(e.link_faces) == 1 for v in e.verts}
    R["skirt_top_boundary_verts"] = len([i for i in top if i in bset])
    log("  skirt top verts that are boundary: %d of %d" % (R["skirt_top_boundary_verts"], len(top)))

    # ---------- B. the hood's bottom rim, as a ring ----------
    hz = min(me.vertices[i].co.z for i in hood)
    hbot = [i for i in hood if me.vertices[i].co.z <= hz + 1.0]
    pts = [me.vertices[i].co for i in hbot]
    cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
    rad = [math.hypot(p.x - cx, p.y - cy) for p in pts]
    R["hood_bottom"] = {
        "zmin_cm": round(hz * 100, 3), "n": len(pts),
        "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
        "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)],
        "centre_cm": [round(cx * 100, 2), round(cy * 100, 2)],
        "radius_cm": [round(min(rad) * 100, 2), round(max(rad) * 100, 2)],
        "boundary_verts": len([i for i in hbot if i in bset]),
    }
    log("  HOOD BOTTOM (<=%.2f cm) n=%d x=%.2f..%.2f y=%.2f..%.2f centre=(%.2f,%.2f) r=%.2f..%.2f bnd=%d" % (
        hz * 100 + 1, len(pts), R["hood_bottom"]["x_cm"][0], R["hood_bottom"]["x_cm"][1],
        R["hood_bottom"]["y_cm"][0], R["hood_bottom"]["y_cm"][1],
        R["hood_bottom"]["centre_cm"][0], R["hood_bottom"]["centre_cm"][1],
        R["hood_bottom"]["radius_cm"][0], R["hood_bottom"]["radius_cm"][1],
        R["hood_bottom"]["boundary_verts"]))

    # ---------- C. the face border: normals, weights, UVs ----------
    fi = [c for c in comps if c & face]
    face_island = max(fi, key=len)
    bedges = [e for e in bm.edges if len(e.link_faces) == 1
              and e.verts[0].index in face_island and e.verts[1].index in face_island]
    bverts = sorted({v.index for e in bedges for v in e.verts})
    log("  FACE border edges=%d verts=%d" % (len(bedges), len(bverts)))

    # vertex normal of each border vertex, and how much it points forward (-Y) vs sideways
    tilts = []
    for i in bverts:
        n = me.vertices[i].normal
        tilts.append({"idx": i, "n": [round(n.x, 3), round(n.y, 3), round(n.z, 3)],
                      "co": [round(me.vertices[i].co.x * 100, 2),
                             round(me.vertices[i].co.y * 100, 2),
                             round(me.vertices[i].co.z * 100, 2)]})
    R["face_border_sample"] = tilts[::9]
    ny = [t["n"][1] for t in tilts]
    R["face_border_normal_y"] = [round(min(ny), 3), round(max(ny), 3)]
    log("  face border normal.y range = %.3f .. %.3f (negative = faces forward)" % (
        min(ny), max(ny)))

    # weights on the border
    groups = {}
    for i in bverts:
        for g in me.vertices[i].groups:
            nm = o.vertex_groups[g.group].name
            groups.setdefault(nm, []).append(round(g.weight, 3))
    R["face_border_groups"] = {k: {"n": len(v), "w": [min(v), max(v)]} for k, v in groups.items()}
    for k, v in R["face_border_groups"].items():
        log("  face border group %-12s n=%3d w=%.3f..%.3f" % (k, v["n"], v["w"][0], v["w"][1]))

    # ---------- D. feet: the boxes and the ankle they meet, for a lofted shoe ----------
    feet = []
    for c in comps:
        if not (c & metal) or len(c) != 8:
            continue
        pts = [me.vertices[i].co for i in c]
        groups = {}
        for i in c:
            for g in me.vertices[i].groups:
                nm = o.vertex_groups[g.group].name
                groups[nm] = groups.get(nm, 0) + len([1]) if nm not in groups else groups[nm] + 1
        feet.append({
            "verts": sorted(c),
            "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
            "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)],
            "z_cm": [round(min(p.z for p in pts) * 100, 3), round(max(p.z for p in pts) * 100, 3)],
            "groups": groups,
            "corners": [[round(p.x * 100, 2), round(p.y * 100, 2), round(p.z * 100, 2)] for p in pts],
        })
    feet.sort(key=lambda d: d["x_cm"][0])
    R["feet_boxes"] = feet
    for f in feet:
        log("  foot box v=%s x=%s y=%s z=%s groups=%s" % (
            f["verts"], f["x_cm"], f["y_cm"], f["z_cm"], f["groups"]))
        for cpt in f["corners"]:
            log("      corner %s" % cpt)

    # the ankle cubes: 178-vert islands at z 7.4..12.6, to know where a shoe's collar should end
    for c in comps:
        if not (c & metal) or len(c) != 178:
            continue
        pts = [me.vertices[i].co for i in c]
        if max(p.z for p in pts) > 0.15:
            continue
        log("  ankle cube x=%.2f..%.2f y=%.2f..%.2f z=%.2f..%.2f" % (
            min(p.x for p in pts) * 100, max(p.x for p in pts) * 100,
            min(p.y for p in pts) * 100, max(p.y for p in pts) * 100,
            min(p.z for p in pts) * 100, max(p.z for p in pts) * 100))

    R["uv_layers"] = [u.name for u in me.uv_layers]
    log("uv layers=%s  vgroups=%d" % (R["uv_layers"], len(o.vertex_groups)))

    bm.free()
    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
