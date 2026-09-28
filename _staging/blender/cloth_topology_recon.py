# cloth_topology_recon.py -- MEASURE the GN_Cloth_Source topology. Writes NOTHING.
#
# usage: blender --background --factory-startup --python cloth_topology_recon.py
#
# Purpose: the plan for the hood cannot be chosen from a picture. CLOTH_PREP.md
# reports the hood as "0 boundary edges" = a sealed shell, and separately reports a
# visible face gap between the hood rim and the cloak collar. Those two statements
# are only compatible if the face opening is NOT a hole in the cloth sheet, i.e.
# if the hood surface closes around the face. This script settles it with two
# independent measurements:
#
#   (1) Euler characteristic / genus per sheet, from the face-adjacency graph.
#   (2) Horizontal cross-sections of the hood at several heights, with an
#       inside/outside parity ray test. If the face centre is INSIDE the hood at
#       face height, cutting a back seam turns a sealed dome into a cowl that
#       still covers the face, and that is the wrong cut. If it is OUTSIDE, the
#       hood is a shell that never closes across the face, and a back seam is
#       exactly right.
#
# Everything printed here is read from the .blend on disk in this process.

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

SRC = r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend"
CLOTH_OBJ = "GN_Cloth_Source"

# Face height. cross-checked against Art\WIP\GN_chaos_cloth_spec_v43.md ("the
# mouth line z = 1.645") and the hood's own z range from CLOTH_PREP.md §0.
SLICE_Z = [1.50, 1.56, 1.62, 1.68, 1.74, 1.80, 1.85, 1.89]


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def edge_face_index(faces):
    m = {}
    for fi, vs in enumerate(faces):
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(fi)
    return m


def dual_components(faces):
    """Connected components of the face-adjacency graph (2 faces share an edge)."""
    efi = edge_face_index(faces)
    adj = {}
    for e, fl in efi.items():
        if len(fl) == 2 and fl[0] != fl[1]:
            adj.setdefault(fl[0], []).append(fl[1])
            adj.setdefault(fl[1], []).append(fl[0])
    seen, comps = set(), []
    for i in range(len(faces)):
        if i in seen:
            continue
        stack, comp = [i], []
        seen.add(i)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(sorted(comp))
    comps.sort(key=len, reverse=True)
    return comps, efi


def euler_and_genus(verts, faces):
    """chi = V - E + F over the sheet. For a closed orientable surface
    chi = 2 - 2g (g = genus). For a sheet with b boundary loops:
    chi = 2 - 2g - b, so g = (2 - b - chi) / 2."""
    efi = edge_face_index(faces)
    E = len(efi)
    F = len(faces)
    V = len(verts)
    b = sum(1 for e, fl in efi.items() if len(fl) == 1)
    nonman = sum(1 for e, fl in efi.items() if len(fl) > 2)
    chi = V - E + F
    return V, E, F, b, nonman, chi, (2.0 - b - chi) / 2.0


def boundary_loops(verts, faces):
    """Ordered loops over boundary edges. Guarded against pinch revisits."""
    efi = edge_face_index(faces)
    bset = {e for e, fl in efi.items() if len(fl) == 1 and e[0] != e[1]}
    badj = {}
    for a, b in bset:
        badj.setdefault(a, set()).add(b)
        badj.setdefault(b, set()).add(a)
    left = set(bset)
    loops = []
    while left:
        e0 = min(left)
        a, b = e0
        left.discard(e0)
        loop = [a, b]
        cur, prev = b, a
        while True:
            nxt = None
            for n in sorted(badj.get(cur, ())):
                if n == prev:
                    continue
                e = (cur, n) if cur < n else (n, cur)
                if e in left:
                    nxt = n
                    left.discard(e)
                    break
            if nxt is None or nxt in loop or nxt == loop[0]:
                break
            loop.append(nxt)
            prev, cur = cur, nxt
            if len(loop) > len(bset) + 2:
                break
        loops.append(loop)
    return loops, len(left)


def seg_hits_z(p0, p1, z):
    """XY intersection of segment p0->p1 with the horizontal plane at z, or None."""
    dz = p1.z - p0.z
    if abs(dz) < 1e-12:
        return None
    t = (z - p0.z) / dz
    if t < 0.0 or t > 1.0:
        return None
    return (p0.x + t * (p1.x - p0.x), p0.y + t * (p1.y - p0.y))


def seg_crossings(segs, ox, oy, dx, dy):
    """Count crossings of the ray (o, s*d), s>0, with an unordered segment set.

    Solve  o + s*d = p + u*a  for (s, u) by Cramer. With
    det = dx*ay - dy*ax  the solutions are

        s = (rx*ay - ry*ax) / det
        u = (ry*dx - rx*dy) / det          <- note the sign

    Getting u's sign wrong accepts the complement interval (-1, 0] instead of
    [0, 1), which both invents crossings and drops real ones. ray_crossings_
    control.py is the control that caught it.

    A horizontal slice of a triangle mesh is a union of per-face clipped
    polylines, and the crossings of a ray with the whole slice are the sum over
    faces of the crossings with each face's own clipped polygon. So the faces
    are clipped individually and never joined -- joining is what invents edges
    that are not in the mesh whenever the slice is more than one arc.
    """
    n = 0
    for (x0, y0), (x1, y1) in segs:
        ax, ay = x1 - x0, y1 - y0
        det = dx * ay - dy * ax
        if abs(det) < 1e-15:
            continue
        rx, ry = x0 - ox, y0 - oy
        s = (rx * ay - ry * ax) / det
        u = (ry * dx - rx * dy) / det
        if s > 1e-12 and 0.0 <= u < 1.0:
            n += 1
    return n


def proper_slice_segments(verts, faces, z):
    """Horizontal cross-section at height z, as in-plane SEGMENTS per face."""
    segs = []
    for f in faces:
        n = len(f)
        pts = []
        for k in range(n):
            a = verts[f[k]]
            b = verts[f[(k + 1) % n]]
            za, zb = a.z, b.z
            if (za - z) * (zb - z) < 0.0:
                t = (z - za) / (zb - za)
                pts.append((a.x + t * (b.x - a.x), a.y + t * (b.y - a.y)))
            elif abs(za - z) < 1e-12:
                pts.append((a.x, a.y))
        if len(pts) >= 2:
            for k in range(len(pts)):
                segs.append((pts[k], pts[(k + 1) % len(pts)]))
    return segs


def poly_area(co, f):
    a = 0.0
    for i in range(1, len(f) - 1):
        a += 0.5 * (co[f[i]] - co[f[0]]).cross(co[f[i + 1]] - co[f[0]]).length
    return a


def azimuth(v, co):
    return math.atan2(co[v].y, co[v].x)


# ============================================================== main =========
def main():
    rule("SOURCE")
    p("  %s exists=%s size=%s" % (SRC, os.path.exists(SRC),
                                   os.path.getsize(SRC) if os.path.exists(SRC) else -1))
    bpy.ops.wm.open_mainfile(filepath=SRC)
    ob = bpy.data.objects.get(CLOTH_OBJ)
    if ob is None:
        p("!! %s not in the file" % CLOTH_OBJ)
        return 1
    me = ob.data
    me.calc_loop_triangles()
    faces = [tuple(pp.vertices) for pp in me.polygons]
    co = [v.co.copy() for v in me.vertices]
    sizes = {}
    for f in faces:
        sizes[len(f)] = sizes.get(len(f), 0) + 1
    p("  objects: %s" % [(o.name, o.type) for o in bpy.data.objects])
    p("  GN_Cloth_Source: V=%d E=%d F=%d  face sizes=%s"
      % (len(co), len(me.edges), len(faces), dict(sorted(sizes.items()))))
    p("  bbox x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f]"
      % (min(c.x for c in co), max(c.x for c in co),
         min(c.y for c in co), max(c.y for c in co),
         min(c.z for c in co), max(c.z for c in co)))
    p("  vertex groups: %s" % [g.name for g in ob.vertex_groups])
    pg = ob.vertex_groups.get("GN_ClothPin")
    pin_v = [v.index for v in me.vertices
             for gd in v.groups if pg and gd.group == pg.index and gd.weight > 0.0]
    p("  GN_ClothPin: %d verts" % len(pin_v))

    comps, efi = dual_components(faces)
    rule("SHEET CENSUS -- dual-graph components, with topology")
    p("  sheets = %d" % len(comps))
    sheets = []
    for k, comp in enumerate(comps):
        cs = set(comp)
        fsub = [faces[i] for i in comp]
        vsub = sorted({v for f in fsub for v in f})
        remap = {v: n for n, v in enumerate(vsub)}
        fsub_r = [tuple(remap[v] for v in f) for f in fsub]
        V, E, F, b, nm, chi, g = euler_and_genus(vsub, fsub)
        loops, left = boundary_loops(vsub, fsub_r)
        csub = [co[v] for v in vsub]
        area = sum(poly_area(co, f) for f in fsub)
        name = ("CLOAK", "HOOD", "ORPHAN")[k] if k < 3 else ("SHEET%d" % k)
        sheets.append(dict(k=k, name=name, comp=comp, vsub=vsub, fsub=fsub,
                           fsub_r=fsub_r, remap=remap, area=area))
        p("")
        p("  [%d] %s" % (k, name))
        p("      V=%-6d E=%-6d F=%-6d  area=%.4f m2" % (V, E, F, area))
        p("      boundary edges=%-5d loops=%-4d leftover=%-4d non-manifold=%d"
          % (b, len(loops), left, nm))
        p("      Euler chi = V-E+F = %d - %d + %d = %d" % (V, E, F, chi))
        p("      genus  g = (2 - b - chi)/2 = (2 - %d - %d)/2 = %.1f" % (b, chi, g))
        if b == 0 and nm == 0:
            p("      -> CLOSED orientable surface, no free rim anywhere")
        else:
            p("      -> OPEN: %d free rim loop(s)" % len(loops))
            for j, L in enumerate(sorted(loops, key=len, reverse=True)[:6]):
                pts = [co[vsub[i]] for i in L]
                p("         loop %d: n=%-5d z=[%.4f..%.4f] perim=%.4f m"
                  % (j, len(L), min(q.z for q in pts), max(q.z for q in pts),
                     sum((pts[k] - pts[(k + 1) % len(pts)]).length for k in range(len(pts)))))
        p("      z=[%.4f..%.4f]  x=[%.4f..%.4f]  y=[%.4f..%.4f]"
          % (min(c.z for c in csub), max(c.z for c in csub),
             min(c.x for c in csub), max(c.x for c in csub),
             min(c.y for c in csub), max(c.y for c in csub)))

    # ---------------------------------------------------------- hood detail --
    hood = next((s for s in sheets if s["name"] == "HOOD"), None)
    if hood is None:
        p("!! no sheet classified as HOOD")
        return 1
    rule("HOOD CROSS-SECTIONS -- is the face INSIDE the sealed shell?")
    p("  Probe point is the face centre (0, 0, z). 8 azimuthal rays, parity test.")
    p("  odd crossings = the probe is INSIDE the hood shell at that height.")
    p("")
    p("   z       crossings per azimuth (0=+X 45=+X+Y 90=+Y 135=-X+Y 180=-X 225=-X-Y 270=-Y 315=+X-Y)")
    inside_all = []
    hverts = [co[v] for v in hood["vsub"]]
    for z in SLICE_Z:
        segs = proper_slice_segments(hverts, hood["fsub_r"], z)
        row = []
        for k in range(8):
            th = 2.0 * math.pi * k / 8.0
            row.append(seg_crossings(segs, 0.0, 0.0, math.cos(th), math.sin(th)))
        ins = [c % 2 == 1 for c in row]
        inside_all.append((z, all(ins), any(ins), len(segs)))
        p("  %6.3f   %s   segs=%-5d  %s"
          % (z, " ".join("%2d" % c for c in row), len(segs),
             "INSIDE(8/8)" if all(ins)
             else ("PARTIAL(%d/8)" % sum(ins) if any(ins) else "OUTSIDE(0/8)")))
    p("")
    p("  VERDICT on the hood's closure across the face:")
    face_z = [r for r in inside_all if 1.55 <= r[0] <= 1.75]
    if face_z and all(r[1] for r in face_z):
        p("    The face centre is INSIDE the hood at face height. The hood is a")
        p("    CLOSED volume around the head. Cutting a seam turns it into a cowl")
        p("    that STILL covers the face -> the face would never be seen.")
        p("    -> the cut must REMOVE the front of the shell, not just slit it.")
    elif face_z:
        p("    The face centre is OUTSIDE (or partial through) the hood at face")
        p("    height: the hood's front is already open, the shell wraps only the")
        p("    back and sides. A back-centre seam is the correct, minimal cut.")
    else:
        p("    inconclusive -- no slice landed in the face band")
    p("")
    p("  The probe is the AXIS (0,0,z). Note the hood's own y range is")
    ys_ = [c.y for c in hverts]
    p("  [%.4f .. %.4f] and the face centroid sits at y = -0.0435, so a +Y ray"
      % (min(ys_), max(ys_)))
    p("  from the axis starts behind the sheet. Treat a single 0 on the +Y side")
    p("  as uninformative; the load-bearing evidence is the genus calculation,")
    p("  which does not depend on this test at all.")

    rule("HOOD POLES AND THE CANDIDATE SEAM")
    vs = hood["vsub"]
    cs = [co[v] for v in vs]
    ztop = max(c.z for c in cs)
    zbot = min(c.z for c in cs)
    p("  crown z=%.5f  bottom z=%.5f  height=%.4f m" % (ztop, zbot, ztop - zbot))
    top_band = [v for v in vs if co[v].z >= ztop - 0.004]
    bot_band = [v for v in vs if co[v].z <= zbot + 0.004]
    p("  crown cap (z within 4 mm of top): %d verts" % len(top_band))
    p("  bottom cap (z within 4 mm of bottom): %d verts" % len(bot_band))

    # azimuth profile of the top band -> how many crown "points" are there
    def ang_hist(sel, nbins=16):
        h = [0] * nbins
        for v in sel:
            k = int((math.degrees(azimuth(v, co)) % 360.0) / (360.0 / nbins))
            h[min(nbins - 1, k)] += 1
        return h
    p("  crown azimuth histogram (16 bins, 0deg=+X ccw): %s" % ang_hist(top_band))
    p("  bottom azimuth histogram (16 bins)             : %s" % ang_hist(bot_band))

    # How far round is the sheet at a mid height? Measure the ANGULAR COVERAGE
    # of the vertices at z slices. A closed ring covers 360 deg; an open arc
    # covers less, and the gap tells us how big the face opening is.
    rule("HOOD ANGULAR COVERAGE PER HEIGHT (is there a face gap, and how wide?)")
    p("   z      n     azimuth coverage (deg)      largest gap (deg)   gap centred at")
    for z in SLICE_Z:
        sel = [v for v in vs if abs(co[v].z - z) < 0.006]
        if len(sel) < 8:
            p("  %6.3f  %-5d (too few)" % (z, len(sel)))
            continue
        angs = sorted(math.degrees(azimuth(v, co)) % 360.0 for v in sel)
        gaps = []
        for i in range(len(angs)):
            d = angs[(i + 1) % len(angs)] - angs[i]
            if d < 0:
                d += 360.0
            gaps.append((d, angs[i], angs[(i + 1) % len(angs)]))
        big = max(gaps)
        # a genuinely continuous ring has no large gap once you account for the
        # 360/n wrap between the last and first sample
        wrap = 360.0 / max(len(sel), 1)
        p("  %6.3f  %-5d %8.1f .. %8.1f          %8.2f  (wrap=%.2f)   %6.1f deg"
          % (z, len(sel), angs[0], angs[-1], big[0], wrap, (big[1] + big[2]) * 0.5))

    rule("BACK-CENTRE SEAM CANDIDATE (front is -Y per CLOTH_PREP.md renders)")
    p("  A seam path is a vertex chain from the crown to the bottom that sits at")
    p("  azimuth ~ +90 deg (+Y = BACK) and whose vertices are the SHORTEST path")
    p("  in the sheet's own edge graph between the two caps.")
    # build the sub-sheet's edge adjacency
    efi_h = edge_face_index(hood["fsub_r"])
    vadj = {}
    for a, b in efi_h:
        if a == b:
            continue
        vadj.setdefault(a, set()).add(b)
        vadj.setdefault(b, set()).add(a)
    import heapq
    starts = top_band if top_band else bot_band
    goals = set(bot_band) if bot_band else set(top_band)
    dist = {}
    prev = {}
    pq = []
    for s in starts:
        dist[s] = 0.0
        heapq.heappush(pq, (0.0, s))
    goal = None
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e30) + 1e-15:
            continue
        if u in goals:
            goal = u
            break
        for w in vadj.get(u, ()):
            wu = (co[hood["vsub"][w]] - co[hood["vsub"][u]]).length
            nd = d + wu
            if nd < dist.get(w, 1e30) - 1e-15:
                dist[w] = nd
                prev[w] = u
                heapq.heappush(pq, (nd, w))
    if goal is None:
        p("  !! crown and bottom caps are in different components -- no seam path")
    else:
        path = [goal]
        while path[-1] in prev:
            path.append(prev[path[-1]])
        path.reverse()
        plen = sum((co[hood["vsub"][path[i]]] - co[hood["vsub"][path[i + 1]]]).length
                   for i in range(len(path) - 1))
        p("  geodesic crown->bottom path: %d verts, %.4f m" % (len(path), plen))
        p("  %-5s %-8s %-9s %-9s %-9s %-8s" % ("i", "sheet_v", "x", "y", "z", "azim"))
        for i, v in enumerate(path):
            if i % max(1, len(path) // 18) or i == len(path) - 1:
                c = co[hood["vsub"][v]]
                p("  %-5d %-8d %-9.4f %-9.4f %-9.4f %-8.1f"
                  % (i, hood["vsub"][v], c.x, c.y, c.z,
                     math.degrees(math.atan2(c.y, c.x))))
        azs = [math.degrees(math.atan2(co[hood["vsub"][v]].y, co[hood["vsub"][v]].x))
               for v in path]
        p("  azimuth along the path: min=%.1f max=%.1f mean=%.1f deg"
          % (min(azs), max(azs), sum(azs) / len(azs)))
        p("  -> this is a path to the NEAREST bottom vertex, which on a dome is")
        p("     the sheet's own 'south pole' only if the dome is a sphere.")

    rule("ORPHAN SHEET")
    orph = next((s for s in sheets if s["name"] == "ORPHAN"), None)
    if orph:
        oc = [co[v] for v in orph["vsub"]]
        p("  V=%d F=%d area=%.6f m2 (%.1f cm2)" % (len(orph["vsub"]),
                                                    len(orph["fsub"]), orph["area"],
                                                    orph["area"] * 1e4))
        p("  bbox x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f]"
          % (min(c.x for c in oc), max(c.x for c in oc),
             min(c.y for c in oc), max(c.y for c in oc),
             min(c.z for c in oc), max(c.z for c in oc)))
        cl = sheets[0]
        near = 0
        cset = set(cl["vsub"])
        for v in orph["vsub"]:
            dmin = min((co[v] - co[w]).length for w in cset)
            if dmin < 0.05:
                near += 1
        p("  verts within 5 cm of the CLOAK: %d / %d" % (near, len(orph["vsub"])))

    rule("DONE -- no file was written by this script")
    return 0


rc = main()
print("## EXIT %d" % rc, flush=True)
