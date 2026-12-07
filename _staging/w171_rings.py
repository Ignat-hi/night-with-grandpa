"""w171_rings.py -- plan shapes of the two rims, and a winding-consistency sweep.

WHY THE RINGS. The shoulder gap is a hole between two rigid rims: the cloak's shoulder ring
(z <= 144.02 cm, x -22.6..24.0, y -21.1..17.4) and the hood's hem (z >= 147.40 cm, x -17.6..18.7,
y -1.7..16.5). Their bounding boxes say the hood is narrower, but a box cannot answer "if I lower
the hem, does it land on cloth everywhere, or does it hang over the open front of the cape".
That needs the radius per ANGLE, for both rims about their own centres.

WHY THE WINDING SWEEP. The side render carries two solid black rectangles on the hood surface --
one at z ~= 165 cm. A hole would show the dark interior, but the hood island has 0 boundary edges,
so it is not a hole: it is a face whose winding is reversed, which makes its normal point into the
hood and its shading go to black. This is testable without a render: for every edge shared by two
faces, the edge must be traversed in OPPOSITE directions in the two face loops. Same direction in
both = one of the two faces is flipped. The sweep reports how many, and where.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w171_rings.py
"""

import bpy
import bmesh
import json
import math

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w171_rings.json"
R = {"errors": []}


def log(m):
    print("[w171] " + str(m))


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


def buckets(points, cx, cy, step=15):
    """Radius min/max per angular bucket, in cm, about (cx, cy) in metres."""
    n = 360 // step
    acc = [[None, None, 0] for _ in range(n)]
    for p in points:
        a = math.degrees(math.atan2(p.y - cy, p.x - cx))
        b = int((a + 180.0) / step) % n
        r = math.hypot(p.x - cx, p.y - cy) * 100.0
        slot = acc[b]
        slot[0] = r if slot[0] is None else min(slot[0], r)
        slot[1] = r if slot[1] is None else max(slot[1], r)
        slot[2] += 1
    return [{"deg": b * step - 180, "n": s[2],
             "r_min": None if s[0] is None else round(s[0], 2),
             "r_max": None if s[1] is None else round(s[1], 2)}
            for b, s in enumerate(acc)]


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

    mats = {m.name: i for i, m in enumerate(me.materials) if m}

    def vmats(prefix):
        s = set()
        for p in me.polygons:
            nm = me.materials[p.material_index].name if me.materials[p.material_index] else ""
            if nm.startswith(prefix):
                s.update(p.vertices)
        return s

    cloth = vmats("GN_Cloth")
    metal = vmats("GN_Metal")
    ci = [c for c in comps if c & cloth]
    skirt = max(ci, key=len)
    hood = sorted(ci, key=len)[-2]

    # ---- cloak shoulder ring, per angle about its own centre ----------------------
    zmax = max(me.vertices[i].co.z for i in skirt)
    top = [i for i in skirt if me.vertices[i].co.z >= zmax - 0.01]
    mc = {"x": sum(me.vertices[i].co.x for i in top) / len(top),
          "y": sum(me.vertices[i].co.y for i in top) / len(top)}
    R["cloak_ring"] = {"n": len(top), "z_cm": round(zmax * 100, 3),
                       "centre_cm": [round(mc["x"] * 100, 2), round(mc["y"] * 100, 2)],
                       "buckets": buckets([me.vertices[i].co for i in top], mc["x"], mc["y"])}
    log("cloak ring z=%.2f n=%d centre=(%.2f,%.2f)" % (
        zmax * 100, len(top), mc["x"] * 100, mc["y"] * 100))
    for b in R["cloak_ring"]["buckets"]:
        if b["n"]:
            log("   cloak %4d deg n=%3d r=%.2f..%.2f" % (b["deg"], b["n"], b["r_min"], b["r_max"]))

    # ---- hood hem, per angle about its own centre ---------------------------------
    hz = min(me.vertices[i].co.z for i in hood)
    hem = [i for i in hood if me.vertices[i].co.z <= hz + 0.003]
    hm = {"x": sum(me.vertices[i].co.x for i in hem) / len(hem),
          "y": sum(me.vertices[i].co.y for i in hem) / len(hem)}
    R["hood_hem"] = {"n": len(hem), "z_cm": round(hz * 100, 3),
                     "centre_cm": [round(hm["x"] * 100, 2), round(hm["y"] * 100, 2)],
                     "buckets": buckets([me.vertices[i].co for i in hem], hm["x"], hm["y"])}
    log("hood hem z=%.2f n=%d centre=(%.2f,%.2f)" % (
        hz * 100, len(hem), hm["x"] * 100, hm["y"] * 100))
    for b in R["hood_hem"]["buckets"]:
        if b["n"]:
            log("   hood %4d deg n=%3d r=%.2f..%.2f" % (b["deg"], b["n"], b["r_min"], b["r_max"]))

    # ---- metal cross-section at the gap -------------------------------------------
    bands = []
    for z0 in (138, 140, 142, 144, 146, 148, 150, 152):
        pts = [me.vertices[i].co for i in metal
               if z0 * 0.01 <= me.vertices[i].co.z < (z0 + 2) * 0.01]
        if not pts:
            continue
        bands.append({"z_cm": [z0, z0 + 2], "n": len(pts),
                      "x_cm": [round(min(p.x for p in pts) * 100, 2), round(max(p.x for p in pts) * 100, 2)],
                      "y_cm": [round(min(p.y for p in pts) * 100, 2), round(max(p.y for p in pts) * 100, 2)]})
        log("  metal z %d-%d n=%3d x=%.2f..%.2f y=%.2f..%.2f" % (
            z0, z0 + 2, len(pts), bands[-1]["x_cm"][0], bands[-1]["x_cm"][1],
            bands[-1]["y_cm"][0], bands[-1]["y_cm"][1]))
    R["metal_bands"] = bands

    # ---- winding consistency, per island ------------------------------------------
    per_island = []
    for c in comps:
        bad = []
        for e in bm.edges:
            a, b = e.verts[0].index, e.verts[1].index
            if a not in c or b not in c:
                continue
            if len(e.link_faces) != 2:
                continue
            f1, f2 = e.link_faces
            d1 = d2 = None
            for l in f1.loops:
                if l.vert.index == a and l.link_loop_next.vert.index == b:
                    d1 = 1
                elif l.vert.index == b and l.link_loop_next.vert.index == a:
                    d1 = -1
            for l in f2.loops:
                if l.vert.index == a and l.link_loop_next.vert.index == b:
                    d2 = 1
                elif l.vert.index == b and l.link_loop_next.vert.index == a:
                    d2 = -1
            if d1 is not None and d2 is not None and d1 == d2:
                ctr = (f1.calc_center_median() + f2.calc_center_median()) / 2
                bad.append({"edge": [a, b], "at_cm": [round(ctr.x * 100, 2),
                                                      round(ctr.y * 100, 2),
                                                      round(ctr.z * 100, 2)]})
        if bad:
            zs = [b["at_cm"][2] for b in bad]
            per_island.append({"verts": len(c), "bad_edges": len(bad),
                               "z_cm": [round(min(zs), 2), round(max(zs), 2)],
                               "sample": bad[:8]})
    R["winding"] = per_island
    log("WINDING: %d island(s) with inconsistent winding" % len(per_island))
    for w in per_island:
        log("   island v=%5d bad_edges=%3d z=%.1f..%.1f" % (
            w["verts"], w["bad_edges"], w["z_cm"][0], w["z_cm"][1]))
        for s in w["sample"][:5]:
            log("      at %s" % s["at_cm"])

    bm.free()
    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
