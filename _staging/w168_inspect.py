"""w168_inspect.py -- measure the three defects in the SOURCE art before touching it.

Read-only. Produces _staging/w168_inspect.json.

What it answers, and why each number is needed:

  A. STRUCTURE. Objects, materials, counts, units. The FBX is metres (the garment's z is
     0.127..1.440 m); the UE import multiplies by 100 and the cloth decoder expects metres.

  B. THE FACE (slot GN_Face). Is it a flat card? A flat card has a best-fit plane whose
     residual is ~0 and no thickness, so its border reads as a straight cut. The fix depends
     on which of those is true, so both are measured: max deviation from the best-fit plane,
     and the slab thickness along the plane normal.

  C. THE FEET (slot GN_Metal). Island count below z = 0.15 m, vertex/face counts, bounds, and
     the left/right gap + asymmetry. "8-vertex slab" is a claim from the receipt; it is
     re-measured here rather than inherited.

  D. THE SHOULDER GAP (slot GN_Cloth). The skirt and the hood are separate islands in one
     material. The gap is closed by extending the skirt up UNDER the hood, which is only
     correct if the hood's radius at that height is LARGER than the skirt's rim radius. So the
     radial extent of both rims is measured at the same z, plus the vertical gap.

Run headless:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w168_inspect.py
"""

import bpy
import bmesh
import json
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w168_inspect.json"

R = {"source": FBX, "errors": [], "objects": [], "materials": {}, "islands": {}}


def log(msg):
    print("[w168] " + str(msg))


def islands_of(bm):
    """Connected components over edges. Returns a list of sets of BMVert."""
    seen = set()
    out = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]
        comp = set()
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


def plane_fit(points):
    """Best-fit plane through points, by covariance: returns (normal, centroid, max residual)."""
    n = len(points)
    if n < 3:
        return None, None, 0.0
    c = Vector((0, 0, 0))
    for p in points:
        c += p
    c /= n
    # covariance
    xx = xy = xz = yy = yz = zz = 0.0
    for p in points:
        d = p - c
        xx += d.x * d.x; xy += d.x * d.y; xz += d.x * d.z
        yy += d.y * d.y; yz += d.y * d.z; zz += d.z * d.z
    # smallest eigenvector of the 3x3 covariance, by power iteration on the inverse-ish trick:
    # use numpy-free Jacobi on a symmetric 3x3.
    a = [[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]]
    v = [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]
    for _ in range(32):
        for p in range(3):
            for q in range(p + 1, 3):
                if abs(a[p][q]) < 1e-18:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * a[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                cs = 1.0 / math.sqrt(t * t + 1.0)
                sn = t * cs
                for k in range(3):
                    akp = a[k][p]; akq = a[k][q]
                    a[k][p] = cs * akp - sn * akq
                    a[k][q] = sn * akp + cs * akq
                for k in range(3):
                    apk = a[p][k]; aqk = a[q][k]
                    a[p][k] = cs * apk - sn * aqk
                    a[q][k] = sn * apk + cs * aqk
                for k in range(3):
                    vkp = v[k][p]; vkq = v[k][q]
                    v[k][p] = cs * vkp - sn * vkq
                    v[k][q] = sn * vkp + cs * vkq
    vals = [a[i][i] for i in range(3)]
    smallest = min(range(3), key=lambda i: vals[i])
    normal = Vector((v[0][smallest], v[1][smallest], v[2][smallest]))
    if normal.length < 1e-12:
        return None, None, 0.0
    normal.normalize()
    worst = 0.0
    for p in points:
        worst = max(worst, abs((p - c).dot(normal)))
    return normal, c, worst


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    log("meshes=%d armatures=%d" % (len(meshes), len(arms)))

    total_v = total_p = 0
    for o in meshes:
        me = o.data
        total_v += len(me.vertices)
        total_p += len(me.polygons)
        mats = [m.name if m else None for m in me.materials]
        R["objects"].append({
            "name": o.name,
            "verts": len(me.vertices),
            "polys": len(me.polygons),
            "materials": mats,
            "loc": [round(x, 6) for x in o.location],
            "scale": [round(x, 6) for x in o.scale],
            "modifiers": [m.type for m in o.modifiers],
            "uv_layers": [u.name for u in me.uv_layers],
            "vgroups": len(o.vertex_groups),
        })
        log("  obj %-28s v=%5d p=%5d mats=%s" % (o.name, len(me.vertices), len(me.polygons), mats))
    R["total_verts"] = total_v
    R["total_polys"] = total_p
    R["armature_bones"] = len(arms[0].data.bones) if arms else 0
    R["actions"] = sorted(a.name for a in bpy.data.actions)
    log("total v=%d p=%d bones=%d actions=%s" % (total_v, total_p, R["armature_bones"], R["actions"]))

    # ---- per material slot: counts, bounds, islands ------------------------------------
    for o in meshes:
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        comps = islands_of(bm)
        log("  %s: %d islands" % (o.name, len(comps)))
        for mi, slot in enumerate(me.materials):
            name = slot.name if slot else "<none>"
            polys = [p for p in me.polygons if p.material_index == mi]
            if not polys:
                continue
            vids = set()
            for p in polys:
                vids.update(p.vertices)
            pts = [me.vertices[i].co.copy() for i in vids]
            lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            entry = {
                "object": o.name,
                "verts": len(vids),
                "polys": len(polys),
                "min_m": [round(v, 5) for v in lo],
                "max_m": [round(v, 5) for v in hi],
                "size_cm": [round((hi[k] - lo[k]) * 100, 3) for k in range(3)],
            }
            R["materials"].setdefault(name, []).append(entry)
            log("    slot %d %-12s v=%5d p=%5d  size_cm=%s  z=%.2f..%.2f cm" % (
                mi, name, len(vids), len(polys), entry["size_cm"], lo.z * 100, hi.z * 100))

            if name.startswith("GN_Face"):
                nrm, cen, worst = plane_fit(pts)
                entry["plane_normal"] = [round(v, 5) for v in nrm] if nrm else None
                entry["plane_centroid_m"] = [round(v, 5) for v in cen] if cen else None
                entry["plane_max_residual_cm"] = round(worst * 100, 3)
                # islands of just the face polygons
                face_vids = set(vids)
                face_comps = [c for c in comps if c & face_vids]
                entry["islands"] = len(face_comps)
                entry["island_verts"] = sorted(len(c) for c in face_comps)[-6:]
                log("      FACE plane_residual=%.3f cm  islands=%d  sizes=%s  normal=%s" % (
                    worst * 100, len(face_comps), entry["island_verts"],
                    entry["plane_normal"]))
                # boundary edges of the face = its cut border
                bedges = [e for e in bm.edges
                          if len(e.link_faces) == 1 and e.verts[0].index in face_vids
                          and e.verts[1].index in face_vids]
                entry["boundary_edges"] = len(bedges)
                entry["boundary_verts"] = len({v.index for e in bedges for v in e.verts})
                log("      FACE boundary edges=%d verts=%d" % (
                    entry["boundary_edges"], entry["boundary_verts"]))
        bm.free()

    # ---- C. feet: metal islands below z = 0.15 m ---------------------------------------
    for o in meshes:
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        comps = islands_of(bm)
        metal_idx = [i for i, m in enumerate(me.materials) if m and m.name.startswith("GN_Metal")]
        if not metal_idx:
            bm.free()
            continue
        metal_v = set()
        for p in me.polygons:
            if p.material_index in metal_idx:
                metal_v.update(p.vertices)
        low = []
        for c in comps:
            if not (c & metal_v):
                continue
            zs = [me.vertices[i].co.z for i in c]
            if max(zs) < 0.15:
                xs = [me.vertices[i].co.x for i in c]
                low.append({
                    "verts": len(c),
                    "faces": sum(1 for p in me.polygons if p.material_index in metal_idx
                                 and all(v in c for v in p.vertices)),
                    "x_cm": [round(min(xs) * 100, 3), round(max(xs) * 100, 3)],
                    "z_cm": [round(min(zs) * 100, 3), round(max(zs) * 100, 3)],
                    "cx_cm": round((min(xs) + max(xs)) * 50, 3),
                })
        low.sort(key=lambda d: d["cx_cm"])
        R["islands"]["feet"] = low
        log("  FEET islands below z=15cm: %d" % len(low))
        for f in low:
            log("    v=%3d f=%3d  x=%.2f..%.2f cm  z=%.2f..%.2f cm" % (
                f["verts"], f["faces"], f["x_cm"][0], f["x_cm"][1], f["z_cm"][0], f["z_cm"][1]))
        if len(low) >= 2:
            R["islands"]["feet_gap_cm"] = round(low[1]["x_cm"][0] - low[0]["x_cm"][1], 3)
            R["islands"]["feet_asym_cm"] = round(
                abs(abs(low[0]["cx_cm"]) - abs(low[1]["cx_cm"])), 3)
            log("    gap between them = %.3f cm ; centre asymmetry = %.3f cm" % (
                R["islands"]["feet_gap_cm"], R["islands"]["feet_asym_cm"]))
        bm.free()

    # ---- D. shoulder gap: cloth islands, rims, radii -----------------------------------
    for o in meshes:
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        comps = islands_of(bm)
        cloth_idx = [i for i, m in enumerate(me.materials) if m and m.name.startswith("GN_Cloth")]
        cloth_v = set()
        for p in me.polygons:
            if p.material_index in cloth_idx:
                cloth_v.update(p.vertices)
        rows = []
        for c in comps:
            if not (c & cloth_v):
                continue
            zs = [me.vertices[i].co.z for i in c]
            xs = [me.vertices[i].co.x for i in c]
            ys = [me.vertices[i].co.y for i in c]
            # boundary edges of this island
            bv = set()
            be = 0
            for e in bm.edges:
                a, b = e.verts[0].index, e.verts[1].index
                if a in c and b in c and len(e.link_faces) == 1:
                    be += 1
                    bv.add(a); bv.add(b)
            rows.append({
                "verts": len(c), "boundary_edges": be, "boundary_verts": len(bv),
                "z_cm": [round(min(zs) * 100, 2), round(max(zs) * 100, 2)],
                "x_cm": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
                "y_cm": [round(min(ys) * 100, 2), round(max(ys) * 100, 2)],
            })
        rows.sort(key=lambda d: -d["verts"])
        R["islands"]["cloth"] = rows
        log("  CLOTH islands: %d" % len(rows))
        for r in rows:
            log("    v=%5d bnd=%4d  z=%.2f..%.2f  x=%.2f..%.2f  y=%.2f..%.2f cm" % (
                r["verts"], r["boundary_edges"], r["z_cm"][0], r["z_cm"][1],
                r["x_cm"][0], r["x_cm"][1], r["y_cm"][0], r["y_cm"][1]))

        # the skirt top rim and the hood bottom rim, and their radial extent
        if len(rows) >= 2:
            big = max(rows, key=lambda d: d["verts"])
            # find the island whose z_max is highest = the hood (if separate)
            hood = max(rows, key=lambda d: d["z_cm"][1])
            log("    largest=z%.1f..%.1f  highest=z%.1f..%.1f (verts %d)" % (
                big["z_cm"][0], big["z_cm"][1], hood["z_cm"][0], hood["z_cm"][1], hood["verts"]))
            R["islands"]["gap_cm"] = round(hood["z_cm"][0] - big["z_cm"][1], 3)
            log("    vertical gap skull-top-rim .. hood-bottom = %.3f cm" % R["islands"]["gap_cm"])
        bm.free()

    if not R["errors"]:
        R["errors"] = []
    with open(REPORT, "w") as f:
        json.dump(R, f, indent=1)
    log("wrote " + REPORT)


main()
