"""w169_probe.py -- the four relationships the three repairs depend on.

Read-only. Writes _staging/w169_probe.json.

1. THE SKIRT'S COLLAR RIM. Genuine boundary loop traces (walk boundary edges), because the
   skirt has 840 boundary edges and they are NOT one loop: the tattered hem is most of them
   and the collar is the loop with the highest mean z. If that loop is narrower than the
   hood's bottom cross-section, extending it upward slides UNDER the hood and the 3.38 cm gap
   closes with no new silhouette. If it is wider, the extension has to taper inward or it
   becomes a visible shelf.

2. THE HOOD'S BOTTOM CROSS-SECTION, at 1 cm bands from 147.4 to 152 cm, so the two rims can be
   compared at the same heights rather than at their overall bounding boxes.

3. THE FACE PLATE'S BORDER, and the hood's front-most surface at the same heights: the plate
   sits at y -7.92..-2.65 cm while the hood's front-most point is y = -1.73 cm, so the plate
   is entirely IN FRONT of the hood and its border is unoccluded. A backward rim only hides if
   the rim ends behind the hood's brim, so the brim's y at the plate's own z band is measured.

4. THE FEET. Full boxes (the earlier pass printed x and z only), the y extent, and the vertex
   groups that drive them -- new shoe geometry has to inherit the same bones or it will not
   follow the feet.

Run headless:  "C:/.../Blender 5.2/blender.exe" -b -P w169_probe.py
"""

import bpy
import bmesh
import json
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w169_probe.json"
R = {"errors": []}


def log(m):
    print("[w169] " + str(m))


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


def boundary_loops(bm, island):
    """Trace closed loops out of the boundary edges of one island."""
    edges = [e for e in bm.edges
             if len(e.link_faces) == 1
             and e.verts[0].index in island and e.verts[1].index in island]
    adj = {}
    for e in edges:
        a, b = e.verts[0].index, e.verts[1].index
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    loops, seen = [], set()
    for e in edges:
        start = e.verts[0].index
        if start in seen:
            continue
        loop, cur, prev = [], start, None
        while True:
            loop.append(cur)
            seen.add(cur)
            nxt = [n for n in adj.get(cur, []) if n != prev]
            if not nxt:
                break
            nxt = nxt[0] if len(nxt) == 1 else min(nxt)
            prev, cur = cur, nxt
            if cur == start or cur in seen:
                break
        if len(loop) >= 3:
            loops.append(loop)
    return loops, len(edges)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    comps = islands_of(bm)

    mi_cloth = [i for i, m in enumerate(me.materials) if m and m.name.startswith("GN_Cloth")]
    mi_metal = [i for i, m in enumerate(me.materials) if m and m.name.startswith("GN_Metal")]
    mi_face = [i for i, m in enumerate(me.materials) if m and m.name.startswith("GN_Face")]

    def island_verts(pred):
        s = set()
        for p in me.polygons:
            if pred(p.material_index):
                s.update(p.vertices)
        return s

    cloth_v = island_verts(lambda i: i in mi_cloth)
    metal_v = island_verts(lambda i: i in mi_metal)
    face_v = island_verts(lambda i: i in mi_face)

    cloth_islands = [c for c in comps if c & cloth_v]
    skirt = max(cloth_islands, key=lambda c: len(c))
    hood = max(cloth_islands, key=lambda c: max(me.vertices[i].co.z for i in c) if c is not skirt else -9)
    if hood is skirt:
        hood = sorted(cloth_islands, key=lambda c: len(c))[-2]
    log("skirt verts=%d  hood verts=%d" % (len(skirt), len(hood)))

    # ---- 1. collar loop -------------------------------------------------------------
    loops, nb_edges = boundary_loops(bm, skirt)
    log("skirt boundary edges=%d  loops=%d  sizes=%s" % (
        nb_edges, len(loops), sorted((len(l) for l in loops), reverse=True)[:8]))
    loop_info = []
    for l in loops:
        pts = [me.vertices[i].co for i in l]
        cz = sum(p.z for p in pts) / len(pts)
        loop_info.append({
            "n": len(l),
            "mean_z_cm": round(cz * 100, 3),
            "z_cm": [round(min(p.z for p in pts) * 100, 2), round(max(p.z for p in pts) * 100, 2)],
            "cx_cm": round(sum(p.x for p in pts) / len(pts) * 100, 2),
            "cy_cm": round(sum(p.y for p in pts) / len(pts) * 100, 2),
            "verts": sorted(l),
        })
    loop_info.sort(key=lambda d: -d["mean_z_cm"])
    for d in loop_info[:6]:
        log("  loop n=%4d mean_z=%.2f cm  z=%.1f..%.1f  centre=(%.2f, %.2f)" % (
            d["n"], d["mean_z_cm"], d["z_cm"][0], d["z_cm"][1], d["cx_cm"], d["cy_cm"]))
    collar = loop_info[0]
    R["collar"] = {k: collar[k] for k in ("n", "mean_z_cm", "z_cm", "cx_cm", "cy_cm")}
    # radial extent of the collar ring about its own centroid
    cx, cy = collar["cx_cm"] / 100.0, collar["cy_cm"] / 100.0
    rad = [math.hypot(me.vertices[i].co.x - cx, me.vertices[i].co.y - cy) for i in collar["verts"]]
    R["collar"]["radius_cm"] = [round(min(rad) * 100, 2), round(max(rad) * 100, 2)]
    log("  COLLAR radius about its centroid: %.2f .. %.2f cm" % (
        R["collar"]["radius_cm"][0], R["collar"]["radius_cm"][1]))

    # ---- 2. hood cross-sections -----------------------------------------------------
    bands = []
    for z0 in (147.4, 148.0, 149.0, 150.0, 151.0, 152.0, 154.0):
        z1 = z0 + 1.0
        pts = [me.vertices[i].co for i in hood if z0 * 0.01 <= me.vertices[i].co.z < z1 * 0.01]
        if not pts:
            continue
        xs = [p.x for p in pts]; ys = [p.y for p in pts]
        bands.append({
            "z_cm": [z0, z1], "n": len(pts),
            "x_cm": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
            "y_cm": [round(min(ys) * 100, 2), round(max(ys) * 100, 2)],
        })
        log("  hood band z %.0f-%.0f: n=%4d x=%.2f..%.2f y=%.2f..%.2f cm" % (
            z0, z1, len(pts), bands[-1]["x_cm"][0], bands[-1]["x_cm"][1],
            bands[-1]["y_cm"][0], bands[-1]["y_cm"][1]))
    R["hood_bands"] = bands

    # ---- 3. face border vs hood brim ------------------------------------------------
    face_loops = []
    # face is one island, so trace its boundary within that island
    face_island = max([c for c in comps if c & face_v], key=lambda c: len(c))
    floops, fb_edges = boundary_loops(bm, face_island)
    for l in floops:
        pts = [me.vertices[i].co for i in l]
        face_loops.append({
            "n": len(l),
            "z_cm": [round(min(p.z for p in pts) * 100, 2), round(max(p.z for p in pts) * 100, 2)],
            "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)],
            "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
        })
    R["face_border_loops"] = face_loops
    R["face_boundary_edges"] = fb_edges
    log("FACE border: edges=%d loops=%d" % (fb_edges, len(face_loops)))
    for d in face_loops:
        log("   loop n=%d z=%.1f..%.1f y=%.2f..%.2f x=%.2f..%.2f cm" % (
            d["n"], d["z_cm"][0], d["z_cm"][1], d["y_cm"][0], d["y_cm"][1],
            d["x_cm"][0], d["x_cm"][1]))
    # hood front-most y per 2 cm z band over the face's z range
    brim = []
    for z0 in range(150, 176, 2):
        pts = [me.vertices[i].co for i in hood
               if z0 * 0.01 <= me.vertices[i].co.z < (z0 + 2) * 0.01]
        if not pts:
            continue
        brim.append({"z_cm": [z0, z0 + 2], "y_min_cm": round(min(p.y for p in pts) * 100, 2)})
    R["hood_brim"] = brim
    for b in brim:
        log("   hood z %d-%d front-most y = %.2f cm" % (b["z_cm"][0], b["z_cm"][1], b["y_min_cm"]))

    # ---- 4. feet -------------------------------------------------------------------
    feet = []
    for c in comps:
        if not (c & metal_v):
            continue
        zs = [me.vertices[i].co.z for i in c]
        if max(zs) >= 0.15:
            continue
        pts = [me.vertices[i].co for i in c]
        groups = {}
        for i in c:
            for g in me.vertices[i].groups:
                nm = o.vertex_groups[g.group].name
                groups[nm] = groups.get(nm, 0) + 1
        feet.append({
            "verts": len(c),
            "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
            "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)],
            "z_cm": [round(min(p.z for p in pts) * 100, 3), round(max(p.z for p in pts) * 100, 3)],
            "size_cm": [round((max(p[k] for p in pts) - min(p[k] for p in pts)) * 100, 2)
                        for k in range(3)],
            "groups": groups,
        })
    feet.sort(key=lambda d: d["x_cm"][0])
    R["feet"] = feet
    for f in feet:
        log("  foot v=%3d x=%s y=%s z=%s size=%s groups=%s" % (
            f["verts"], f["x_cm"], f["y_cm"], f["z_cm"], f["size_cm"], f["groups"]))

    # what drives the ankle islands at 7.4..12.6 too
    for c in comps:
        if not (c & metal_v):
            continue
        zs = [me.vertices[i].co.z for i in c]
        if not (max(zs) < 0.15 or len(c) == 178):
            continue
        if len(c) != 178:
            continue
        pts = [me.vertices[i].co for i in c]
        groups = {}
        for i in c:
            for g in me.vertices[i].groups:
                nm = o.vertex_groups[g.group].name
                groups[nm] = groups.get(nm, 0) + 1
        log("  ankle v=%d x=%.2f..%.2f y=%.2f..%.2f z=%.2f..%.2f groups=%s" % (
            len(c), min(p.x for p in pts) * 100, max(p.x for p in pts) * 100,
            min(p.y for p in pts) * 100, max(p.y for p in pts) * 100,
            min(p.z for p in pts) * 100, max(p.z for p in pts) * 100, groups))

    bm.free()
    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
