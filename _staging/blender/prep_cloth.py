# prep_cloth.py  -- headless Blender: extract GN_Cloth into its own cloth object.
# usage: blender --background --factory-startup --python prep_cloth.py -- <stage>
# stages: recon | build | verify
#
# SRC (v45) is opened READ-ONLY. Nothing is ever written to v44 or v45.
# NEVER enters edit mode -- all work is on mesh data (bmesh / from_pydata).

import bpy, bmesh, sys, os, math, json, heapq
import numpy as np
from mathutils import Vector

SRC = r"E:\GNight\Art\WIP\GN_Endo_v45_ClothFixed.blend"
V44 = r"E:\GNight\Art\WIP\GN_Endo_v44.blend"
DST = r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend"
OUTDIR = r"E:\GNight\Art\WIP\out"
PREVIEW = r"E:\GNight\_staging\preview"
OBJ_PATH = os.path.join(OUTDIR, "GN_Cloth_Source.obj")
FBX_PATH = os.path.join(OUTDIR, "GN_Cloth_Source.fbx")
PIN_JSON = os.path.join(PREVIEW, "cloth_pins.json")

CLOTH_OBJ_NAME = "GN_Cloth_Source"
PIN_GROUP = "GN_ClothPin"
UV0_NAME = "GN_Cloth_UV1_Cylindrical"
UV1_NAME = "GN_Cloth_UV0_TrimChart"

# ---- tunables -------------------------------------------------------------
SLIVER_MIN_EDGE = 0.0005      # 0.50 mm shortest edge
SLIVER_RATIO = 20.0           # longest/shortest
CHARTS = 16
ATLAS = 2048.0
ATLAS_FILL = 0.70

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STAGE = argv[0] if argv else "recon"


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def rule(t):
    p("")
    p("=" * 76)
    p(t)
    p("=" * 76)


# =========================================================== generic utils ==
def edge_face_index(faces):
    m = {}
    for fi, vs in enumerate(faces):
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(fi)
    return m


def region_boundary(faces):
    efi = edge_face_index(faces)
    bset, nonman = set(), 0
    for e, fl in efi.items():
        if len(fl) == 1:
            bset.add(e)
        elif len(fl) > 2:
            nonman += 1
    return bset, nonman


def boundary_components(bset):
    adj = {}
    for a, b in bset:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    seen, comps = set(), []
    for v in sorted(adj.keys()):
        if v in seen:
            continue
        stack, comp = [v], []
        seen.add(v)
        while stack:
            c = stack.pop()
            comp.append(c)
            for n in adj[c]:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        comps.append(sorted(comp))
    return comps


def boundary_walks(bset):
    """Ordered vertex walks over the boundary edges.

    Guarded: an explicit revisit test plus a global step budget, because the
    real hem has vertices where the boundary pinches (a walk legitimately
    revisits a vertex there) and an unguarded walker grows without bound.
    Returns (walks, leftover_edge_count, truncated_flag)."""
    adj = {}
    for a, b in bset:
        if a == b:
            continue
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    unused = set(e for e in bset if e[0] != e[1])
    selfs = len(bset) - len(unused)
    walks = []
    truncated = 0
    while unused:
        se = min(unused)
        a, b = se
        unused.discard(se)
        walk = [a, b]
        cur, prev = b, a
        while True:
            nxt = None
            for n in sorted(adj.get(cur, ())):
                if n == prev:
                    continue
                e = (cur, n) if cur < n else (n, cur)
                if e in unused:
                    nxt = n
                    unused.discard(e)
                    break
            if nxt is None:
                break
            if nxt in walk or nxt == walk[0]:
                break
            walk.append(nxt)
            prev, cur = cur, nxt
            if len(walk) > len(bset) + 2:
                truncated += 1
                break
        walks.append(walk)
    return walks, len(unused), (truncated, selfs)


def tri_edges(faces, co):
    lens, fmin, fmax = [], [], []
    for vs in faces:
        ls = []
        n = len(vs)
        for i in range(n):
            a, b = vs[i], vs[(i + 1) % n]
            d = (co[a] - co[b]).length
            lens.append(d)
            ls.append(d)
        ls.sort()
        fmin.append(ls[0])
        fmax.append(ls[-1])
    return lens, fmin, fmax


def poly_area(co, f):
    a = 0.0
    for i in range(1, len(f) - 1):
        a += 0.5 * (co[f[i]] - co[f[0]]).cross(co[f[i + 1]] - co[f[0]]).length
    return a


def stats(vals):
    if not vals:
        return {}
    s = sorted(vals)
    n = len(s)

    def q(f):
        return s[min(n - 1, int(f * n))]
    return dict(n=n, min=s[0], p01=q(0.01), p05=q(0.05), median=s[n // 2],
                p95=q(0.95), max=s[-1], mean=sum(s) / float(n))


def fmt(d):
    if not d:
        return "(empty)"
    return ("n=%d min=%.6f p01=%.6f p05=%.6f med=%.6f p95=%.6f max=%.6f"
            % (d["n"], d["min"], d["p01"], d["p05"], d["median"], d["p95"], d["max"]))


def vg_dict(me):
    out = {}
    for v in me.vertices:
        if v.groups:
            out[v.index] = {ge.group: ge.weight for ge in v.groups if ge.weight > 0.0}
    return out


def uv_write(layer, i, u, v):
    try:
        layer.uv[i].vector = (u, v)
    except (AttributeError, TypeError):
        layer.data[i].uv = (u, v)


def uv_read(layer, i):
    try:
        return tuple(layer.uv[i].vector)
    except (AttributeError, TypeError):
        return tuple(layer.data[i].uv)


def call_op(op, **kw):
    valid = {pr.identifier for pr in op.get_rna_type().properties}
    bad = sorted(k for k in kw if k not in valid)
    if bad:
        p("   [operator dropped kwargs: %s]" % bad)
    return op(**{k: v for k, v in kw.items() if k in valid})


def dijkstra(nodes, adj, seed):
    dist = {}
    pq = []
    for k, d in seed.items():
        dist[k] = d
        heapq.heappush(pq, (d, k))
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, float("inf")) + 1e-18:
            continue
        for v, w in adj.get(u, ()):
            nd = d + w
            if nd < dist.get(v, float("inf")) - 1e-15:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def load_src():
    p("SRC %s" % SRC)
    p("  exists=%s size=%s" % (os.path.exists(SRC),
                               os.path.getsize(SRC) if os.path.exists(SRC) else -1))
    bpy.ops.wm.open_mainfile(filepath=SRC)
    p("  opened: %s" % bpy.data.filepath)
    main = arm = None
    for o in bpy.data.objects:
        if o.type == "MESH" and not main:
            main = o
        if o.type == "ARMATURE" and not arm:
            arm = o
    p("  mesh=%s armature=%s" % (main.name if main else None,
                                 arm.name if arm else None))
    return main, arm


def slot_of(obj, matname):
    for i, m in enumerate(obj.data.materials):
        if m and m.name == matname:
            return i
    return None


# ================================================================ RECON =====
def stage_recon():
    rule("RECON -- measure only, no writes")
    main, arm = load_src()
    me = main.data
    p("  GN_Grandpa: v=%d e=%d f=%d" % (len(me.vertices), len(me.edges), len(me.polygons)))
    p("  materials : %s" % [m.name if m else None for m in me.materials])
    p("  modifiers : %s" % [(m.name, m.type) for m in main.modifiers])
    p("  parent    : %s" % (main.parent.name if main.parent else None))
    p("  armature  : %s bones=%d" % (arm.name, len(arm.data.bones)))
    p("  bone names: %s" % [b.name for b in arm.data.bones])
    p("  vgroups   : %s" % [(g.index, g.name) for g in main.vertex_groups])
    p("  uv layers : %s" % [l.name for l in me.uv_layers])

    CL = slot_of(main, "GN_Cloth")
    p("  GN_Cloth slot = %s" % CL)
    if CL is None:
        p("!! GN_Cloth slot not found")
        return 1

    p("")
    p("  --- per material slot ---")
    for i, m in enumerate(me.materials):
        pf = [pi for pi, poly in enumerate(me.polygons) if poly.material_index == i]
        vs = set()
        for pi in pf:
            vs.update(me.polygons[pi].vertices)
        zs = [me.vertices[v].co.z for v in vs]
        p("   slot %d %-10s faces=%-6d verts=%-6d z=[%.4f..%.4f]"
          % (i, m.name if m else "?", len(pf), len(vs), min(zs), max(zs)))

    cloth_polys = [pi for pi, poly in enumerate(me.polygons) if poly.material_index == CL]
    faces = [tuple(me.polygons[pi].vertices) for pi in cloth_polys]
    used = sorted({v for f in faces for v in f})
    co = [me.vertices[v].co.copy() for v in used]
    remap = {o: n for n, o in enumerate(used)}
    lf = [tuple(remap[v] for v in f) for f in faces]
    kind = {}
    for f in faces:
        kind[len(f)] = kind.get(len(f), 0) + 1
    p("")
    p("  --- CLOTH REGION ---")
    p("   polygons=%d  verts=%d  sizes=%s" % (len(lf), len(used), dict(sorted(kind.items()))))
    p("   loop triangles=%d" % sum(len(f) - 2 for f in lf))
    p("   surface area=%.6f m2" % sum(poly_area(co, f) for f in lf))

    bset, nonman = region_boundary(lf)
    comps = boundary_components(bset)
    walks, leftover, wnote = boundary_walks(bset)
    p("   boundary edges=%d  non-manifold=%d  chains=%d  walks=%d  leftover=%d note=%s"
      % (len(bset), nonman, len(comps), len(walks), leftover, wnote))
    ws = {}
    for w in walks:
        ws[len(w)] = ws.get(len(w), 0) + 1
    p("   walk sizes: %s" % dict(sorted(ws.items(), reverse=True)))
    p("   component sizes top20: %s" % sorted((len(c) for c in comps), reverse=True)[:20])
    bz = [co[i].z for e in bset for i in e]
    p("   boundary z=[%.4f..%.4f]" % (min(bz), max(bz)))
    bl = [(co[e[0]] - co[e[1]]).length for e in bset]
    p("   free edges < 2 cm = %d" % sum(1 for x in bl if x < 0.02))

    lens, fmin, fmax = tri_edges(lf, co)
    st = stats(lens)
    rule("CLOTH EDGE LENGTH DISTRIBUTION")
    p("  %s" % fmt(st))
    for thr in (0.00005, 0.0001, 0.00015, 0.0002, 0.0003, 0.0005, 0.001, 0.002, 0.02):
        p("   edges < %7.3f mm : %d" % (thr * 1000.0, sum(1 for x in lens if x < thr)))
    p("   ratio max/min   = %.1f : 1" % (st["max"] / max(st["min"], 1e-12)))
    p("   ratio p95/p05   = %.1f : 1" % (st["p95"] / max(st["p05"], 1e-12)))
    p("   ratio max/med   = %.1f : 1" % (st["max"] / st["median"]))

    rule("SLIVER CENSUS -- candidate thresholds (criterion decided from THIS)")
    vgm = vg_dict(me)
    gnames = [g.name for g in main.vertex_groups]
    p("  %-22s %8s %8s %8s %8s" % ("criterion", "faces", "verts", "apexf", "bones"))
    for T in (0.0001, 0.0002, 0.0003, 0.0005, 0.001, 0.002):
        for RA in (10.0, 20.0, 50.0, 100.0):
            sel = [i for i in range(len(lf))
                   if fmin[i] < T and (fmax[i] / max(fmin[i], 1e-12)) > RA]
            if not sel:
                continue
            vv = {v for i in sel for v in lf[i]}
            ap = [i for i in sel if max(co[v].z for v in lf[i]) > 1.84]
            bones = set()
            for v in vv:
                for gi in vgm.get(used[v], {}):
                    bones.add(gi)
            p("  T<%.2fmm & r>%5.0f %8d %8d %8d %8d"
              % (T * 1000, RA, len(sel), len(vv), len(ap), len(bones)))
    p("")
    p("  CHOSEN: T<%.2fmm & r>%.0f" % (SLIVER_MIN_EDGE * 1000, SLIVER_RATIO))
    sel = [i for i in range(len(lf))
           if fmin[i] < SLIVER_MIN_EDGE and (fmax[i] / max(fmin[i], 1e-12)) > SLIVER_RATIO]
    pv = sorted({v for i in sel for v in lf[i]})
    p("   faces=%d  vertices=%d" % (len(sel), len(pv)))
    pz = [co[v] for v in pv]
    p("   pin bbox x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f]"
      % (min(c.x for c in pz), max(c.x for c in pz), min(c.y for c in pz),
         max(c.y for c in pz), min(c.z for c in pz), max(c.z for c in pz)))
    bh = {}
    for v in pv:
        w = vgm.get(used[v], {})
        if w:
            gi = max(w, key=lambda k: w[k])
            nm = gnames[gi] if gi < len(gnames) else "?"
            bh[nm] = bh.get(nm, 0) + 1
    p("   dominant bone histogram: %s" % dict(sorted(bh.items(), key=lambda kv: -kv[1])))
    p("")
    p("  worst 12 slivers:")
    for i in sorted(sel, key=lambda i: fmin[i])[:12]:
        f = lf[i]
        p("   f%-6d min=%.5fmm max=%.3fmm r=%7.1f z=[%.4f..%.4f] %s"
          % (i, fmin[i] * 1000, fmax[i] * 1000, fmax[i] / max(fmin[i], 1e-12),
             min(co[v].z for v in f), max(co[v].z for v in f),
             " ".join("(%d,%.4f,%.4f,%.4f)" % (v, co[v].x, co[v].y, co[v].z) for v in f)))
    p("")
    p("  the two apex peaks (highest cloth verts):")
    for v in sorted(used, key=lambda v: -me.vertices[v].co.z)[:2]:
        c = me.vertices[v].co
        w = {gnames[gi] if gi < len(gnames) else gi: round(wt, 4)
             for gi, wt in vgm.get(v, {}).items()}
        p("    src v%-6d (%.4f,%.4f,%.4f) %s" % (v, c.x, c.y, c.z, w))

    rule("BONE RIDERS ON THE CLOTH")
    bc = {}
    for v in used:
        for gi, w in vgm.get(v, {}).items():
            if gi < len(gnames):
                bc[gnames[gi]] = bc.get(gnames[gi], 0) + 1
    for k in sorted(bc, key=lambda x: -bc[x]):
        p("   %-14s %6d" % (k, bc[k]))
    p("   distinct bones used by cloth = %d" % len(bc))

    rule("FRONT/BACK + HEM LOOPS")
    fslot = slot_of(main, "GN_Face")
    if fslot is not None:
        fv = set()
        for poly in me.polygons:
            if poly.material_index == fslot:
                fv.update(poly.vertices)
        fco = [me.vertices[v].co for v in fv]
        p("  GN_Face centroid = (%.4f,%.4f,%.4f) n=%d"
          % (sum(c.x for c in fco) / len(fco), sum(c.y for c in fco) / len(fco),
             sum(c.z for c in fco) / len(fco), len(fco)))
    p("  cloth bbox y=[%.4f..%.4f]" % (min(c.y for c in co), max(c.y for c in co)))
    p("  top 6 hem loops:")
    for w in sorted(walks, key=len, reverse=True)[:6]:
        vs = [co[i] for i in w]
        L = sum((co[w[j]] - co[w[j + 1]]).length for j in range(len(w) - 1))
        p("   len=%-4d x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f] perim=%.4f"
          % (len(w), min(c.x for c in vs), max(c.x for c in vs),
             min(c.y for c in vs), max(c.y for c in vs),
             min(c.z for c in vs), max(c.z for c in vs), L))
    p("")
    p("RECON-DONE")
    return 0

def dual_graph(faces, co):
    """Face-adjacency graph (an edge with exactly 2 faces), face centroids."""
    cen = []
    for f in faces:
        x = y = z = 0.0
        for v in f:
            c = co[v]
            x += c.x; y += c.y; z += c.z
        k = float(len(f))
        cen.append(Vector((x / k, y / k, z / k)))
    efi = edge_face_index(faces)
    adj = {}
    for e, fl in efi.items():
        if len(fl) == 2 and fl[0] != fl[1]:
            w = max((cen[fl[0]] - cen[fl[1]]).length, 1e-6)
            adj.setdefault(fl[0], []).append((fl[1], w))
            adj.setdefault(fl[1], []).append((fl[0], w))
    seen, comps = set(), []
    for i in range(len(faces)):
        if i in seen:
            continue
        stack, comp = [i], []
        seen.add(i)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v, _w in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(sorted(comp))
    comps.sort(key=len, reverse=True)
    return adj, cen, comps, efi


def component_census(faces, co, comps, gnames, vgm, used):
    """Per connected sheet: size, area, bbox, boundary, bone riders."""
    efi = edge_face_index(faces)
    rows = []
    for k, comp in enumerate(comps):
        cs = set(comp)
        vs = sorted({v for i in comp for v in faces[i]})
        ar = sum(poly_area(co, faces[i]) for i in comp)
        bnd = [e for e, fl in efi.items() if len(fl) == 1 and fl[0] in cs]
        cc = [co[v] for v in vs]
        bh = {}
        for v in vs:
            for gi in vgm.get(used[v], {}):
                nm = gnames[gi] if gi < len(gnames) else str(gi)
                bh[nm] = bh.get(nm, 0) + 1
        rows.append(dict(k=k, faces=len(comp), verts=len(vs), area=ar,
                         boundary=len(bnd),
                         bbox=[min(c.x for c in cc), max(c.x for c in cc),
                               min(c.y for c in cc), max(c.y for c in cc),
                               min(c.z for c in cc), max(c.z for c in cc)],
                         bones=dict(sorted(bh.items(), key=lambda kv: -kv[1]))))
    return rows


def voronoi_charts(faces, co, ncharts):
    """Partition each connected sheet into panels by GEODESIC VORONOI.

    A radial-plane cut was tried first and REJECTED: this surface is deeply
    folded, so one plane intersects it in many separate curves and the cut
    shattered the mesh into 128 components (116 of them 1-2 triangles).
    Voronoi always yields one connected cell per seed.

    Seeds are Farthest-Point-Sampled per sheet (a sheet may be a closed shell
    with no hem to seed from), budgeted in proportion to face count."""
    adj, cen, comps, efi = dual_graph(faces, co)
    budget = ncharts
    ncomp = len(comps)
    # budget by AREA, not face count: the hood has 12 744 faces but only
    # 0.41 m2, the cloak 19 880 faces and 2.72 m2.  Face-count budgeting
    # would starve the sheet that needs the charts most.
    ar = []
    for comp in comps:
        ar.append(sum(poly_area(co, faces[i]) for i in comp))
    tot = sum(ar) or 1.0
    quota = [max(1, int(round(budget * a / tot))) for a in ar]
    while sum(quota) > budget and max(quota) > 1:
        quota[quota.index(max(quota))] -= 1
    while sum(quota) < budget:
        quota[quota.index(max(range(ncomp), key=lambda i: quota[i] / max(ar[i], 1e-9)))] += 1
    seeds = []
    for k, comp in enumerate(comps):
        cs = set(comp)
        s0 = min(comp, key=lambda i: cen[i].z)
        cur = [s0]
        for _ in range(max(0, quota[k] - 1)):
            dd = dijkstra(comp, adj, {s: 0.0 for s in cur})
            nxt = max(comp, key=lambda i: dd.get(i, 0.0))
            if nxt in cur:
                break
            cur.append(nxt)
        seeds.extend(cur)
    lab, dist, pq = {}, {}, []
    for s in seeds:
        if s in lab:
            continue
        lab[s] = len(seeds[:0])  # placeholder, fixed below
    lab, dist, pq = {}, {}, []
    for i, s in enumerate(sorted(set(seeds))):
        lab[s] = i
        dist[s] = 0.0
        heapq.heappush(pq, (0.0, s))
    nlab = len(lab)
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e30) + 1e-15:
            continue
        for v, w in adj.get(u, ()):
            nd = d + w
            if nd < dist.get(v, 1e30) - 1e-15:
                dist[v] = nd
                lab[v] = lab[u]
                heapq.heappush(pq, (nd, v))
    cut = set()
    for e, fl in efi.items():
        if len(fl) == 2 and lab.get(fl[0]) != lab.get(fl[1]):
            cut.add(e)
    return ([lab[i] for i in range(len(faces))], cut, nlab, comps, adj, cen,
            quota, sorted(set(seeds)))


def order_chains(edges):
    """boundary edges -> ordered vertex chains (closed loops keep one dup)."""
    badj = {}
    for a, b in edges:
        badj.setdefault(a, set()).add(b)
        badj.setdefault(b, set()).add(a)
    left = set(edges)
    chains = []
    while left:
        e0 = min(left)
        a, b = e0
        left.discard(e0)
        ch = [a, b]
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
            if nxt is None:
                break
            if nxt == ch[0]:
                ch.append(nxt)
                break
            ch.append(nxt)
            prev, cur = cur, nxt
        chains.append(ch)
    chains.sort(key=len, reverse=True)
    return chains


def harmonic_fill(nbr, boundary_target, iters=8000, tol=1e-11):
    """Harmonic (Dirichlet) extension of a pinned boundary into a cell.

    Solves the UNWEIGHTED graph Laplacian A = D - W on the interior with the
    boundary pinned, by Jacobi-preconditioned conjugate gradients.
    Unweighted on purpose: this mesh carries 375 sliver triangles and
    cotangent weights would explode on them.  Returns (coord map, n_interior,
    n_cg_iterations)."""
    keys = sorted(nbr.keys())
    inter = [v for v in keys if v not in boundary_target]
    if not inter:
        return dict(boundary_target), 0, 0
    ii = {v: k for k, v in enumerate(inter)}
    m = len(inter)
    ia, ib = [], []
    for v in inter:
        for w in nbr[v]:
            if w in ii:
                ia.append(ii[v])
                ib.append(ii[w])
    deg = np.zeros(m, dtype=np.float64)
    bx = np.zeros(m, dtype=np.float64)
    by = np.zeros(m, dtype=np.float64)
    for k, v in enumerate(inter):
        deg[k] = float(len(nbr[v]))
        s = t = 0.0
        for w in nbr[v]:
            if w in boundary_target:
                s += boundary_target[w][0]
                t += boundary_target[w][1]
        bx[k] = s
        by[k] = t
    ia = np.array(ia, dtype=np.int64)
    ib = np.array(ib, dtype=np.int64)
    dinv = 1.0 / np.maximum(deg, 1.0)

    def Aop(x):
        # (ia, ib) already lists BOTH orderings of every interior-interior
        # edge, so ONE scatter reproduces A = D - W exactly.  Two scatters
        # would build D - 2W, which is not an M-matrix.
        return deg * x - np.bincount(ia, weights=x[ib], minlength=m)

    def residual(x, b):
        r = b - Aop(x)
        n0 = math.sqrt(float(np.dot(b, b)))
        return (math.sqrt(float(np.dot(r, r))) / n0) if n0 > 0 else 0.0

    method = "dense"
    res = 1.0
    it = 0
    if m <= 3200:
        A = np.zeros((m, m), dtype=np.float64)
        # ia/ib already contain BOTH orderings of every interior-interior
        # edge, so this assembly is symmetric as it stands.  Adding A.T here
        # would double the off-diagonals, turn A = D - W into D - 2W, and
        # destroy the M-matrix property -- which is exactly what produced
        # interior coordinates of +-30 in a 1.37 m cell.
        np.subtract.at(A, (ia, ib), 1.0)
        A[range(m), range(m)] = deg
        # tiny Tikhonov guard only; a well-posed Dirichlet cell is unaffected
        reg = 1e-12 * (float(np.trace(A)) / max(m, 1))
        A[range(m), range(m)] += reg
        xs = np.linalg.solve(A, bx)
        ys = np.linalg.solve(A, by)
        res = max(residual(xs, bx), residual(ys, by))
        bndpk = 0.0
        for q in boundary_target.values():
            bndpk = max(bndpk, abs(q[0]), abs(q[1]))
        peak = max(float(np.abs(xs).max()), float(np.abs(ys).max())) if m else 0.0
        if peak > 4.0 * max(bndpk, 1e-6):
            method = "OVERSHOOT(%.1fx boundary)" % (peak / max(bndpk, 1e-9))
    else:
        method = "cg"
        dinv2 = dinv

        def cg(b):
            x = np.zeros(m, dtype=np.float64)
            r = b - Aop(x)
            nrm0 = math.sqrt(float(np.dot(r, r)))
            if nrm0 == 0.0:
                return x, 0, 0.0
            z = dinv2 * r
            p = z.copy()
            rz = float(np.dot(r, z))
            rel = 1.0
            for itn in range(1, iters + 1):
                Ap = Aop(p)
                den = float(np.dot(p, Ap))
                if abs(den) < 1e-300:
                    return x, itn, rel
                a = rz / den
                x += a * p
                r -= a * Ap
                rel = math.sqrt(float(np.dot(r, r))) / nrm0
                if rel < tol:
                    return x, itn, rel
                z = dinv2 * r
                rz2 = float(np.dot(r, z))
                p = z + (rz2 / rz) * p
                rz = rz2
            return x, iters, rel
        xs, i1, r1 = cg(bx)
        ys, i2, r2 = cg(by)
        it = max(i1, i2)
        res = max(r1, r2)
    res_map = dict(boundary_target)
    for k, v in enumerate(inter):
        res_map[v] = (float(xs[k]), float(ys[k]))
    return res_map, m, "%s it=%d relres=%.1e" % (method, it, res)


def chart_target(co, bset, faces, cut, cf):
    """Map one cell's boundary loop onto a planar target and return the pinned
    UVs.  `shape` is 'tri' (a wedge with a hem: base = the hem arc, apex at the
    midpoint of the meridian) or 'rect' (a closed-shell cell: rectangle with
    P = 2(W+H) from the loop perimeter and W*H = cell area, so the density is
    matched as well as the perimeter)."""
    V = sorted({v for i in cf for v in faces[i]})
    nbr = {v: [] for v in V}
    bnd = set()
    for i in cf:
        f = faces[i]
        n = len(f)
        for k in range(n):
            a, b = f[k], f[(k + 1) % n]
            nbr[a].append(b)
            nbr[b].append(a)
            e = (a, b) if a < b else (b, a)
            if e in cut or e in bset:
                bnd.add(e)
    nbr = {k: sorted(set(vv)) for k, vv in nbr.items()}
    chains = order_chains(bnd)
    if not chains:
        return {}, V, nbr, dict(shape="none", chains=0, extra=0)
    core = chains[0][:-1] if (len(chains[0]) > 2 and chains[0][0] == chains[0][-1]) \
        else chains[0][:]
    nedge = len(core)
    hset = set()
    for j in range(nedge):
        a, b = core[j], core[(j + 1) % nedge]
        if ((a, b) if a < b else (b, a)) in bset:
            hset.add(j)
    best_len, start_j = 0, 0
    for s in sorted(hset):
        ln, j = 0, s
        while j in hset and ln < nedge:
            ln += 1
            j = (j + 1) % nedge
        if ln > best_len:
            best_len, start_j = ln, s
    arc = [0.0]
    for j in range(nedge):
        arc.append(arc[j] + (co[core[j]] - co[core[(j + 1) % nedge]]).length)
    P = arc[nedge]
    usetri = False
    tgt = None
    if best_len * 10 >= nedge:
        rot = core[start_j:] + core[:start_j]
        a2 = [0.0]
        for j in range(nedge):
            a2.append(a2[j] + (co[rot[j]] - co[rot[(j + 1) % nedge]]).length)
        Lhem = a2[best_len]
        Lmer = P - Lhem
        Wt = Lhem
        Ht = math.sqrt(max(0.0, (Lmer * 0.5) ** 2 - (Wt * 0.5) ** 2))
        if Ht > 1e-4 and Wt > 1e-4:
            usetri = True
            W, H = Wt, Ht
            tgt = {}
            for j, v in enumerate(rot):
                if j <= best_len:
                    tgt[v] = ((a2[j] / Lhem) * W, 0.0)
                else:
                    r = (a2[j] - Lhem) / Lmer
                    if r <= 0.5:
                        k2 = r * 2.0
                        tgt[v] = (W * (1.0 - k2 * 0.5), k2 * H)
                    else:
                        k2 = (r - 0.5) * 2.0
                        tgt[v] = (W * 0.5 * k2, H * (1.0 - k2))
    shp2 = "rect"
    if tgt is None:
        A = sum(poly_area(co, faces[i]) for i in cf)
        s2 = P * 0.5
        disc = s2 * s2 - 4.0 * A
        if disc > 1e-12 and A > 1e-12:
            W = (s2 + math.sqrt(disc)) * 0.5
            H = max((s2 - math.sqrt(disc)) * 0.5, 1e-6)
            tgt = {}
            for j, v in enumerate(core):
                s = arc[j] % P
                if s < W:
                    tgt[v] = (s, 0.0)
                elif s < W + H:
                    tgt[v] = (W, s - W)
                elif s < 2.0 * W + H:
                    tgt[v] = (2.0 * W + H - s, H)
                else:
                    tgt[v] = (0.0, 2.0 * W + H - s)
        else:
            # No closed planar shape has this cell's perimeter-to-area ratio:
            # a cut hemisphere measures P^2/A = 2*pi = 6.28 against the 12.57
            # minimum of a disc, so a density-matched closed chart is
            # geometrically impossible for a sealed shell.  Perimeter-matched
            # circle instead; the density deficit is reported, not hidden.
            shp2 = "circle"
            R = P / (2.0 * math.pi)
            W = H = 2.0 * R
            tgt = {}
            for j, v in enumerate(core):
                a = 2.0 * math.pi * (arc[j] / P if P > 1e-12 else 0.0)
                tgt[v] = (R * (1.0 + math.cos(a)), R * math.sin(a))
            A = math.pi * R * R
    shp = "tri" if usetri else shp2
    # --- break exact collinearity on the straight target runs ---------------
    # A rect/triangle target puts hundreds of boundary vertices onto 3-4
    # straight edges, so any face with three boundary vertices on one run gets
    # an exactly zero-area UV triangle -- the degenerate-MikkTSpace case.
    # Displace each boundary vertex inward by a sub-millimetre scallop at the
    # boundary-vertex wavelength: amplitude 25 % of the mean boundary edge.
    amp = 0.25 * (P / max(nedge, 1))
    K = 8
    gx = sum(q[0] for q in tgt.values()) / max(len(tgt), 1)
    gy = sum(q[1] for q in tgt.values()) / max(len(tgt), 1)
    for j, v in enumerate(core):
        q = tgt.get(v)
        if q is None:
            continue
        dx, dy = gx - q[0], gy - q[1]
        nl = math.hypot(dx, dy)
        if nl < 1e-12:
            continue
        d = amp * math.sin(2.0 * math.pi * (j % K) / K)
        tgt[v] = (q[0] + d * dx / nl, q[1] + d * dy / nl)
    extra = 0
    for ch in chains[1:]:
        extra += len(ch)
        anchor = min(core, key=lambda v: (co[v] - co[ch[0]]).length_squared)
        ax, ay = tgt[anchor]
        rr = 0.010 * max(W, 0.05)
        for j, v in enumerate(ch):
            a = 2.0 * math.pi * j / max(len(ch), 1)
            tgt[v] = (ax + rr * math.cos(a), ay + rr * math.sin(a))
    return tgt, V, nbr, dict(shape=shp, chains=len(chains), extra=extra,
                            P=P, W=W, H=H, hem_run=best_len, nedge=nedge)


def chart_triangle(faces, co, chart_of, cut, bset, nch):
    out, cverts, cfaces, info = {}, {}, {}, []
    # A Voronoi label region is not guaranteed to be face-connected, and a
    # disconnected cell makes the Dirichlet matrix singular.  Split every
    # label into its connected sub-cells first, then re-index.
    groups = {}
    for i in range(len(faces)):
        groups.setdefault(chart_of[i], []).append(i)
    cells = []
    nbrf = {}
    for e, fl in _efi(faces).items():
        if len(fl) == 2:
            nbrf.setdefault(fl[0], []).append(fl[1])
            nbrf.setdefault(fl[1], []).append(fl[0])
    for lab in sorted(groups.keys()):
        gs = set(groups[lab])
        left = list(groups[lab])
        while left:
            s0 = left.pop()
            comp = [s0]
            stack = [s0]
            seen = {s0}
            while stack:
                u = stack.pop()
                for w in nbrf.get(u, ()):
                    if w in gs and w not in seen:
                        seen.add(w)
                        stack.append(w)
                        comp.append(w)
                        if w in left:
                            left.remove(w)
            comp.sort()
            cells.append(comp)
    for c, cf in enumerate(cells):
        tgt, V, nbr, d = chart_target(co, bset, faces, cut, cf)
        if not tgt:
            continue
        res, nint, solver = harmonic_fill(nbr, tgt)
        out[c] = res
        cverts[c] = V
        cfaces[c] = cf
        ua = (max(q[0] for q in res.values()) - min(q[0] for q in res.values())) * \
             (max(q[1] for q in res.values()) - min(q[1] for q in res.values()))
        ra = sum(poly_area(co, faces[i]) for i in cf)
        d.update(chart=c, verts=len(V), tris=len(cf), interior=nint, cg=solver,
                 uvarea=ua, realarea=ra)
        info.append(d)
    face_cell = [-1] * len(faces)
    for c, cf in enumerate(cells):
        for i in cf:
            face_cell[i] = c
    return out, cverts, cfaces, info, face_cell


def _efi(faces):
    return edge_face_index(faces)

def pack(uv, cverts, atlas):
    """Uniform texel scale, 90-degree rotation allowed, shelf pack.
    Returns (scale, per-chart (ox,oy,w,h,rot,umin,vmin), extent, util)."""
    boxes = []
    raw = 0.0
    for c in sorted(uv.keys()):
        V = cverts[c]
        if not V:
            continue
        us = [uv[c][v][0] for v in V]
        vs = [uv[c][v][1] for v in V]
        umin, vmin = min(us), min(vs)
        w, h = max(us) - umin, max(vs) - vmin
        raw += w * h
        boxes.append([c, umin, vmin, w, h])
    s0 = math.sqrt(ATLAS_FILL * atlas * atlas / max(raw, 1e-12))
    # rotate tall charts flat, pack into shelves
    order = sorted(boxes, key=lambda b: -max(b[3], b[4]) * s0)
    placed = {}
    pad = max(2.0, atlas * 0.004)
    shelf_y, shelf_h, shelf_x = 0.0, 0.0, 0.0
    for b in order:
        c, umin, vmin, w, h = b
        W, H = w * s0, h * s0
        rot = 0
        if W > 2.0 * H:
            rot = 1
            W, H = H, W
        if shelf_x + W + 2 * pad > atlas and shelf_x > 0.0:
            shelf_y += shelf_h + pad
            shelf_x = 0.0
            shelf_h = 0.0
        placed[c] = (shelf_x + pad, shelf_y + pad, W, H, rot, umin, vmin)
        shelf_x += W + 2 * pad
        shelf_h = max(shelf_h, H)
    extent = (max(x + w for (x, y, w, h, _, _, _) in placed.values()),
              max(y + h for (x, y, w, h, _, _, _) in placed.values()))
    # shrink once so the whole layout fits the atlas square
    k = atlas / max(extent[0], extent[1], 1e-9)
    k = min(1.0, k)
    out = {}
    tot = 0.0
    for c, (x, y, w, h, rot, umin, vmin) in placed.items():
        out[c] = (x * k, y * k, w * k, h * k, rot, umin, vmin)
        tot += w * k * h * k
    W2 = max(x + w for (x, y, w, h, _, _, _) in out.values())
    H2 = max(y + h for (x, y, w, h, _, _, _) in out.values())
    return s0 * k, out, (W2, H2), tot / max(W2 * H2, 1e-9)


def uv_area_stats(lay, faces, loops_per_face):
    pairs = set()
    zero = 0
    tot = 0.0
    mn = 1e30
    n = 0
    for fi, f in enumerate(faces):
        k = len(f)
        pts = [uv_read(lay, n + j) for j in range(k)]
        n += k
        for q in pts:
            pairs.add((round(q[0], 5), round(q[1], 5)))
        a = 0.0
        for j in range(1, k - 1):
            a += abs((pts[j][0] - pts[0][0]) * (pts[j + 1][1] - pts[0][1])
                     - (pts[j + 1][0] - pts[0][0]) * (pts[j][1] - pts[0][1])) * 0.5
        tot += a
        if a < mn:
            mn = a
        if a < 1e-9:
            zero += 1
    return pairs, zero, tot, mn


def raster_overlap(tris, extent, cells=900):
    """tris in the same units as `extent` (w,h).  Returns (covered, frac, max)."""
    W, H = extent
    sx = cells / max(W, 1e-9)
    sy = cells / max(H, 1e-9)
    cov = {}
    for (x0, y0), (x1, y1), (x2, y2) in tris:
        gx0 = max(0, int(min(x0, x1, x2) * sx) - 1)
        gx1 = min(cells - 1, int(max(x0, x1, x2) * sx) + 1)
        gy0 = max(0, int(min(y0, y1, y2) * sy) - 1)
        gy1 = min(cells - 1, int(max(y0, y1, y2) * sy) + 1)
        for gy in range(gy0, gy1 + 1):
            py = (gy + 0.5) / sy
            for gx in range(gx0, gx1 + 1):
                px = (gx + 0.5) / sx
                a1 = (y1 - y0) * (px - x0) - (x1 - x0) * (py - y0)
                a2 = (y2 - y1) * (px - x1) - (x2 - x1) * (py - y1)
                a3 = (y0 - y2) * (px - x2) - (x0 - x2) * (py - y2)
                if (a1 >= 0 and a2 >= 0 and a3 >= 0) or (a1 <= 0 and a2 <= 0 and a3 <= 0):
                    k = gy * cells + gx
                    cov[k] = cov.get(k, 0) + 1
    tot = len(cov)
    if not tot:
        return 0, 0.0, 0
    multi = sum(1 for v in cov.values() if v > 1)
    return tot, multi / float(tot), max(cov.values())


# ============================================================== BUILD =======
def stage_build():
    rule("BUILD -- extract GN_Cloth into %s" % CLOTH_OBJ_NAME)
    main, arm = load_src()
    me = main.data
    CL = slot_of(main, "GN_Cloth")
    if CL is None:
        p("!! no GN_Cloth slot")
        return 1
    s44a = os.path.getsize(V44)
    s45a = os.path.getsize(SRC)
    p("  v44 size now = %d   v45 size now = %d" % (s44a, s45a))

    cloth_polys = [pi for pi, poly in enumerate(me.polygons) if poly.material_index == CL]
    faces = [tuple(me.polygons[pi].vertices) for pi in cloth_polys]
    used = sorted({v for f in faces for v in f})
    remap = {o: n for n, o in enumerate(used)}
    co = [me.vertices[o].co.copy() for o in used]
    lf = [tuple(remap[v] for v in f) for f in faces]
    gnames = [g.name for g in main.vertex_groups]
    vgm = vg_dict(me)
    uv_src = me.uv_layers.active
    p("  source cloth: tris=%d verts=%d ; uv layer '%s'"
      % (len(lf), len(used), uv_src.name))

    # ---- apex neighbourhood metrics (the brief's 750:1 claim) ------------
    rule("APEX METRICS (brief claims min 0.0765 mm vs median 2.15 mm)")
    lens, fmin, fmax = tri_edges(lf, co)
    ap = [i for i in range(len(lf)) if min(co[v].z for v in lf[i]) > 1.84]
    al = [(co[a] - co[b]).length for i in ap
          for a, b in zip(lf[i], lf[i][1:] + lf[i][:1])]
    p("  WHOLE cloth : %s" % fmt(stats(lens)))
    p("  apex  z>1.84: n=%d  min=%.6f med=%.6f max=%.6f  ratio max/min=%.1f"
      % (len(al), min(al), sorted(al)[len(al) // 2], max(al), max(al) / min(al)))
    p("  sub-0.10mm edges in whole cloth : %d" % sum(1 for x in lens if x < 0.0001))
    top = sorted(used, key=lambda v: -me.vertices[v].co.z)[:6]
    p("  six highest cloth verts:")
    for v in top:
        c = me.vertices[v].co
        w = {gnames[gi] if gi < len(gnames) else gi: round(wt, 4)
             for gi, wt in vgm.get(v, {}).items()}
        p("    src v%-6d (%.6f,%.6f,%.6f) %s" % (v, c.x, c.y, c.z, w))
    zcap = [me.vertices[v].co.z for v in used if me.vertices[v].co.z > 1.8950]
    p("  verts with z > 1.8950 : %d" % len(zcap))

    # ---- new mesh ---------------------------------------------------------
    me_new = bpy.data.meshes.new(CLOTH_OBJ_NAME)
    me_new.from_pydata([tuple(c) for c in co], [], [list(f) for f in lf])
    me_new.update(calc_edges=True)
    ob = bpy.data.objects.new(CLOTH_OBJ_NAME, me_new)
    bpy.context.scene.collection.objects.link(ob)
    p("")
    p("  created %s : v=%d e=%d f=%d"
      % (ob.name, len(me_new.vertices), len(me_new.edges), len(me_new.polygons)))
    mat = None
    for m in me.materials:
        if m and m.name == "GN_Cloth":
            mat = m
    me_new.materials.append(mat)
    for poly in me_new.polygons:
        poly.material_index = 0
    p("  material slots = %d -> %s"
      % (len(me_new.materials), me_new.materials[0].name if me_new.materials else None))

    # ---- vertex groups ----------------------------------------------------
    made = {}
    route = "bmesh-deform"
    try:
        bm = bmesh.new()
        bm.from_mesh(me_new)
        vl = bm.verts.layers.deform
        for gname in gnames:
            vl.new(gname)
        vl.verify()
        for i, o in enumerate(used):
            for gi, w in vgm.get(o, {}).items():
                if gi < len(gnames) and w > 0.0:
                    vl[gnames[gi]].data[bm.verts[i]].weight = w
        bm.to_mesh(me_new)
        bm.free()
    except Exception as ex:
        route = "vg.add fallback: %r" % (ex,)
    if route.startswith("vg.add"):
        for gname in gnames:
            if gname not in ob.vertex_groups:
                ob.vertex_groups.new(name=gname)
        for i, o in enumerate(used):
            for gi, w in vgm.get(o, {}).items():
                if gi < len(gnames) and w > 0.0:
                    ob.vertex_groups[gnames[gi]].add([i], w, 'REPLACE')
    for g in ob.vertex_groups:
        made[g.name] = len([v for v in me_new.vertices
                            if any(gd.group == g.index and gd.weight > 0.0
                                   for gd in v.groups)])
    p("  vertex-group route: %s" % route)
    p("  vertex groups written = %d" % len(made))
    p("   %s" % dict(sorted(made.items(), key=lambda kv: -kv[1])))
    # verify the weights survived bit-exactly
    bad = 0
    for i, o in enumerate(used):
        for gi, w in vgm.get(o, {}).items():
            if gi < len(gnames):
                got = 0.0
                for gd in me_new.vertices[i].groups:
                    if gd.group == ob.vertex_groups[gnames[gi]].index:
                        got = gd.weight
                if abs(got - w) > 1e-6:
                    bad += 1
    p("  weight mismatches vs source = %d" % bad)

    # ---- pin group --------------------------------------------------------
    sliver = [i for i in range(len(lf))
              if fmin[i] < SLIVER_MIN_EDGE and (fmax[i] / max(fmin[i], 1e-12)) > SLIVER_RATIO]
    pin_v = sorted({v for i in sliver for v in lf[i]})
    p("")
    p("  PIN criterion: min_edge < %.3f mm AND aspect > %.0f"
      % (SLIVER_MIN_EDGE * 1000, SLIVER_RATIO))
    p("   sliver faces = %d   affected vertices = %d" % (len(sliver), len(pin_v)))
    if PIN_GROUP in ob.vertex_groups:
        ob.vertex_groups.remove(ob.vertex_groups[PIN_GROUP])
    pg = ob.vertex_groups.new(name=PIN_GROUP)
    pg.add(pin_v, 1.0, 'REPLACE')
    p("   %s: weight 1.0 on %d vertices" % (PIN_GROUP, len(pin_v)))
    bh = {}
    for v in pin_v:
        w = vgm.get(used[v], {})
        if w:
            gi = max(w, key=lambda k: w[k])
            nm = gnames[gi] if gi < len(gnames) else "?"
            bh[nm] = bh.get(nm, 0) + 1
    p("   dominant bone: %s" % dict(sorted(bh.items(), key=lambda kv: -kv[1])))
    pz = [co[v] for v in pin_v]
    p("   bbox x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f]"
      % (min(c.x for c in pz), max(c.x for c in pz), min(c.y for c in pz),
         max(c.y for c in pz), min(c.z for c in pz), max(c.z for c in pz)))
    os.makedirs(PREVIEW, exist_ok=True)
    with open(PIN_JSON, "w") as fh:
        json.dump(dict(
            criterion=dict(min_edge_mm=SLIVER_MIN_EDGE * 1000, aspect=SLIVER_RATIO),
            sliver_faces=len(sliver), vertices=len(pin_v),
            bone_histogram=bh,
            bbox=dict(x=[min(c.x for c in pz), max(c.x for c in pz)],
                      y=[min(c.y for c in pz), max(c.y for c in pz)],
                      z=[min(c.z for c in pz), max(c.z for c in pz)]),
            pins=[dict(new_index=v, src_index=used[v],
                       co=[round(c, 6) for c in co[v]],
                       weights={gnames[gi] if gi < len(gnames) else str(gi): round(wt, 5)
                                for gi, wt in sorted(vgm.get(used[v], {}).items(),
                                                     key=lambda kv: -kv[1])},
                       dominant=(gnames[max(vgm[used[v]], key=lambda k: vgm[used[v]][k])]
                                 if vgm.get(used[v]) else None))
                  for v in pin_v]), fh, indent=1)
    p("   -> %s" % PIN_JSON)
    for v in sorted(pin_v, key=lambda v: -co[v].z)[:8]:
        w = {gnames[gi]: round(wt, 4) for gi, wt in vgm.get(used[v], {}).items()}
        p("    new v%-6d (%.4f,%.4f,%.4f) %s" % (v, co[v].x, co[v].y, co[v].z, w))

    # ---- UV layers ---------------------------------------------------------
    # UV INDEX ORDER MATTERS: Blender's FBX/OBJ exporters emit the ACTIVE
    # layer, and UE maps layer 0 -> UV0.  The chart unwrap is the
    # non-degenerate one, so it MUST be index 0.  Both layers are created up
    # front in the intended order, then filled in whatever order suits.
    lay1 = me_new.uv_layers.new(name=UV1_NAME)
    lay0 = me_new.uv_layers.new(name=UV0_NAME)
    n0 = 0
    for pi in cloth_polys:
        sp = me.polygons[pi]
        for j in range(len(sp.vertices)):
            q = uv_read(uv_src, sp.loop_start + j)
            uv_write(lay0, n0, q[0], q[1])
            n0 += 1
    me_new.uv_layers.active_index = 0
    p("")
    p("  UV1 '%s' : %d loops copied per-corner from '%s'" % (UV0_NAME, n0, uv_src.name))

    # ---- UV1 : chart unwrap ----------------------------------------------
    rule("UNWRAP -- %d panels by geodesic Voronoi from the hem, "
         "harmonic map onto a per-panel triangle" % CHARTS)
    bset, nonman = region_boundary(lf)
    chart_of, cut, nch, comps, adj, cen, quota, seeds = voronoi_charts(lf, co, CHARTS)
    gnames0 = [g.name for g in main.vertex_groups]
    vgm0 = vg_dict(me)
    rule("SHEET CENSUS -- the cloth slot is NOT one connected sheet")
    rows = component_census(lf, co, comps, gnames0, vgm0, used)
    p("  connected sheets (dual-graph components) = %d" % len(rows))
    p("  %-3s %-8s %-7s %-9s %-9s %-42s %s"
      % ("#", "faces", "verts", "area m2", "boundary", "bbox x/y/z", "bone riders"))
    for d in rows:
        bb = d["bbox"]
        p("  %-3d %-8d %-7d %-9.4f %-9d [%.3f..%.3f] [%.3f..%.3f] [%.3f..%.3f]  %s"
          % (d["k"], d["faces"], d["verts"], d["area"], d["boundary"],
             bb[0], bb[1], bb[2], bb[3], bb[4], bb[5],
             {k: v for k, v in list(d["bones"].items())[:4]}))
    p("")
    p("  panels: budget=%d  quota per sheet=%s  seeds=%d  labels=%d"
      % (CHARTS, quota, len(seeds), nch))
    p("  cut edges=%d   open edges=%d   non-manifold=%d" % (len(cut), len(bset), nonman))
    cf = {}
    for c in chart_of:
        cf[c] = cf.get(c, 0) + 1
    p("  faces per panel: %s" % dict(sorted(cf.items())))
    uv, cverts, cfaces, cinfo, face_cell = chart_triangle(lf, co, chart_of, cut, bset, nch)
    p("  %-4s %-7s %-6s %-6s %-6s %-5s %-8s %-8s %-7s %-7s %-6s %-8s %-8s %-8s %s"
      % ("pan", "verts", "tris", "shape", "chains", "extra", "perim", "hemrun",
         "W", "H", "int", "uvarea", "realarea", "uv/real", "solver"))
    for d in cinfo:
        p("  %-4d %-7d %-6d %-6s %-6d %-5d %-8.4f %-8d %-7.3f %-7.3f %-6d "
          "%-8.4f %-8.4f %-8.3f %s"
          % (d["chart"], d["verts"], d["tris"], d["shape"], d["chains"],
             d["extra"], d["P"], d["hem_run"], d["W"], d["H"],
             d["interior"], d["uvarea"], d["realarea"],
             d["uvarea"] / max(d["realarea"], 1e-12), d["cg"]))
    p("  extra chain verts (hem pinch fragments pinned to a small circle) = %d"
      % sum(d["extra"] for d in cinfo))
    scale, place, extent, util = pack(uv, cverts, ATLAS)
    p("  texel scale = %.3f texels / metre" % scale)
    p("  packed extent = %.1f x %.1f px   utilisation = %.2f%%" % (extent[0], extent[1],
                                                                  100.0 * util))
    for c in sorted(place):
        ox, oy, w, h, rot, umin, vmin = place[c]
        p("   panel %-3d tris=%-6d box=(%7.1f,%7.1f) %7.1f x %7.1f px rot=%d"
          % (c, len(cfaces.get(c, [])), ox, oy, w, h, rot))
    n1 = 0
    for fi, f in enumerate(lf):
        c = face_cell[fi]
        ox, oy, w, h, rot, umin, vmin = place[c]
        k = len(f)
        for j in range(k):
            uu, vv = uv[c][f[j]]
            a = (uu - umin) * scale
            b = (vv - vmin) * scale
            if rot:
                a, b = b, a
            uv_write(lay1, n1, ox + a, oy + b)
            n1 += 1
    p("  UV0 '%s' : %d loops written (chart unwrap, ACTIVE)" % (UV1_NAME, n1))

    rule("UNWRAP MEASUREMENT -- read back from the mesh")
    p1, z1, a1, m1 = uv_area_stats(lay1, lf, None)
    p("  UV1 : distinct vt = %d   zero-area tris = %d   uv area = %.4f   min tri = %.3e"
      % (len(p1), z1, a1, m1))
    p0, z0, a0, m0 = uv_area_stats(me_new.uv_layers[UV0_NAME], lf, None)
    p("  UV0 : distinct vt = %d   zero-area tris = %d   uv area = %.4f   min tri = %.3e"
      % (len(p0), z0, a0, m0))
    real_area = sum(poly_area(co, f) for f in lf)
    p("  real surface area = %.6f m2 ; UV1 texel area = %.4f m2 ; ratio = %.4f"
      "  (1.0 = the chart wastes no texels)" % (real_area, a1 / (scale * scale),
                                               (a1 / (scale * scale)) / real_area))
    tris = []
    n = 0
    for f in lf:
        k = len(f)
        pts = [uv_read(lay1, n + j) for j in range(k)]
        n += k
        for j in range(1, k - 1):
            tris.append((pts[0], pts[j], pts[j + 1]))
    cov, frac, mx = raster_overlap(tris, extent, 900)
    p("  overlap raster (900^2 over the layout): covered=%d  double-covered=%.4f%%  max=%d"
      % (cov, 100.0 * frac, mx))
    dens_note = None
    p("  texel density (uniform by construction) = %.2f texels / metre" % scale)

    # ---- skinning ---------------------------------------------------------
    for m in main.modifiers:
        if m.type == 'ARMATURE':
            nm = ob.modifiers.new(m.name, 'ARMATURE')
            nm.object = arm
            for at in ("use_vertex_groups", "use_bone_envelopes",
                       "use_deform_preserve_volume", "invert_vertex_group"):
                if hasattr(m, at) and hasattr(nm, at):
                    try:
                        setattr(nm, at, getattr(m, at))
                    except Exception:
                        pass
            p("  armature modifier '%s' -> %s" % (nm.name, nm.object.name))
    ob.parent = main.parent
    ob.matrix_parent_inverse = main.matrix_parent_inverse.copy()
    ob.matrix_world = main.matrix_world.copy()

    # ---- counts -----------------------------------------------------------
    rule("EXTRACTION COUNTS (re-verified from disk in stage `verify`)")
    me_new.calc_loop_triangles()
    bones_used = set()
    for v in ob.data.vertices:
        for ge in v.groups:
            if ge.weight > 0.0:
                bones_used.add(ob.vertex_groups[ge.group].name)
    p("  GN_Cloth_Source: vertices=%d edges=%d polygons=%d triangles=%d"
      % (len(ob.data.vertices), len(ob.data.edges), len(ob.data.polygons),
         len(ob.data.loop_triangles)))
    p("  vertex groups total = %d ; non-empty = %d ; SKIN CLUSTERS = %d"
      % (len(ob.vertex_groups), len(bones_used), len(bones_used)))
    p("  clusters: %s" % sorted(bones_used))
    p("  uv layers = %s" % [l.name for l in ob.data.uv_layers])
    zz = [v.co.z for v in ob.data.vertices]
    p("  bbox z=[%.6f..%.6f]  (source [%.6f..%.6f])"
      % (min(zz), max(zz), min(c.z for c in co), max(c.z for c in co)))
    bset2, nm2 = region_boundary(lf)
    comps2 = boundary_components(bset2)
    walks2, left2, note2 = boundary_walks(bset2)
    p("  boundary edges=%d non-manifold=%d chains=%d walks=%d leftover=%d note=%s"
      % (len(bset2), nm2, len(comps2), len(walks2), left2, note2))
    ws = {}
    for w in walks2:
        ws[len(w)] = ws.get(len(w), 0) + 1
    p("  walk sizes: %s" % dict(sorted(ws.items(), reverse=True)))
    deg = {}
    for a, b in bset2:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    pinch = sorted([v for v, d in deg.items() if d > 2])
    p("  boundary vertex degree histogram: %s"
      % {d: sum(1 for x in deg.values() if x == d) for d in sorted(set(deg.values()))})
    p("  PINCH vertices (degree>2, where two hem loops meet): %d  z=%s"
      % (len(pinch), sorted(set(round(co[v].z, 4) for v in pinch))[:6]))
    bl2 = [(co[e[0]] - co[e[1]]).length for e in bset2]
    p("  free edges < 2 cm = %d ; boundary z=[%.4f..%.4f]"
      % (sum(1 for x in bl2 if x < 0.02),
         min(co[i].z for e in bset2 for i in e),
         max(co[i].z for e in bset2 for i in e)))

    # ---- save -------------------------------------------------------------
    rule("SAVE")
    os.makedirs(OUTDIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
    p("  saved %s (%d bytes)" % (DST, os.path.getsize(DST)))
    p("  v44 %d -> %d   (must be equal)" % (s44a, os.path.getsize(V44)))
    p("  v45 %d -> %d   (must be equal)" % (s45a, os.path.getsize(SRC)))

    # ---- export -----------------------------------------------------------
    rule("EXPORT")
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = ob
    try:
        call_op(bpy.ops.export_scene.fbx, filepath=FBX_PATH, use_selection=True,
                object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                global_scale=1.0, apply_scale_options="FBX_SCALE_NONE",
                add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
                mesh_smooth_type="OFF", use_mesh_modifiers=False, use_tspace=True,
                bake_space_transform=False, bake_anim=False,
                bake_anim_use_all_bones=False, path_mode="COPY",
                embed_textures=False, axis_forward="-Z", axis_up="Y")
        p("  FBX written : %d bytes" % os.path.getsize(FBX_PATH))
    except Exception as ex:
        p("  FBX EXPORT FAILED: %r" % (ex,))
    try:
        call_op(bpy.ops.wm.obj_export, filepath=OBJ_PATH,
                export_selected_objects=True, up_axis="Z", forward_axis="Y",
                export_uv=True, export_normals=False, export_materials=False,
                export_pbr_extensions=False, apply_modifiers=False,
                export_triangulated_mesh=False, export_object_groups=False,
                export_vertex_groups=False, path_mode="AUTO")
        p("  OBJ written : %d bytes" % os.path.getsize(OBJ_PATH))
    except Exception as ex:
        p("  OBJ EXPORT FAILED: %r" % (ex,))
    with open(OBJ_PATH, "r", errors="replace") as fh:
        lines = fh.read().split("\n")
    out = []
    ins = False
    fixed = 0
    for ln in lines:
        s = ln.rstrip()
        if s.startswith("mtllib"):
            continue
        if s.startswith("s ") and s.strip() != "s 1":
            s = "s 1"
            fixed += 1
        out.append(s)
        if not ins and s.startswith("o "):
            out.append("usemtl GN_Cloth")
            ins = True
    with open(OBJ_PATH, "w", newline="\n") as fh:
        fh.write("\n".join(out))
    p("  OBJ post-process: %d smoothing line(s) forced to `s 1`, 1 usemtl inserted" % fixed)

    do_renders(ob, main, co, bset2, walks2, pin_v, used, vgm, gnames)
    p("")
    p("BUILD-DONE")
    return 0

# ============================================================== RENDERS =====
def aim(cam, aim_at, dist, viewdir):
    cam.location = Vector(aim_at) - Vector(viewdir).normalized() * dist
    cam.rotation_euler = (Vector(aim_at) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def do_renders(ob, main, co, bset, walks, pin_v, used, vgm, gnames):
    rule("RENDERS -- extracted cloth alone")
    scn = bpy.context.scene
    main.hide_viewport = True
    main.hide_render = True
    os.makedirs(PREVIEW, exist_ok=True)

    clay = bpy.data.materials.new("GN_PREVIEW_Clay")
    clay.use_nodes = True
    b = clay.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (0.42, 0.42, 0.45, 1.0)
        b.inputs["Roughness"].default_value = 0.78
    keep = ob.data.materials[0]
    ob.data.materials[0] = clay

    for n in ("GN_ShotCam", "GN_ClothCam", "GN_UVCam", "GN_CL_KEY", "GN_CL_FILL",
              "GN_CL_RIM", "GN_ClothPinViz", "GN_UVViz"):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    cd = bpy.data.cameras.new("GN_ClothCam")
    cd.clip_start = 0.01
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("GN_ClothCam", cd)
    scn.collection.objects.link(cam)
    scn.camera = cam

    def add_light(name, loc, energy, size, at):
        d = bpy.data.lights.new(name, "AREA")
        d.energy = energy
        d.size = size
        o = bpy.data.objects.new(name, d)
        scn.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ctr = Vector((0.0, 0.0, 0.95))
    # The source .blend ships its own rig (GN_KEY / GN_FILL / GN_BOUNCE).
    # Those were the un-scalable floor under the exposure: halving my lights
    # only moved the clip fraction 22 % -> 14 %, because a fixed emitter kept
    # the highlights pinned.  Mute them, then calibrate only my three.
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.hide_render = True
            o.hide_viewport = True
            p("   muted inherited light %s (%.1f W)"
              % (o.name, o.data.energy if hasattr(o.data, "energy") else -1))
    add_light("GN_CL_KEY", ctr + Vector((-1.5, -1.7, 1.7)), 210.0, 1.2, ctr)
    add_light("GN_CL_FILL", ctr + Vector((1.8, -1.3, 0.3)), 85.0, 1.6, ctr)
    add_light("GN_CL_RIM", ctr + Vector((0.2, 1.8, 1.3)), 150.0, 1.0, ctr)
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    scn.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.020, 0.023, 0.030, 1.0)
        bg.inputs[1].default_value = 1.0
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = 48
    scn.cycles.use_denoising = True
    scn.render.resolution_x = 1000
    scn.render.resolution_y = 1000
    scn.render.resolution_percentage = 100
    scn.render.film_transparent = False
    scn.render.image_settings.file_format = 'PNG'
    scn.render.image_settings.color_mode = 'RGB'
    scn.view_settings.view_transform = 'Standard'

    def shoot(path, at, dist, vd, lens=50.0, rx=1000, ry=1000):
        cd.lens = lens
        scn.render.resolution_x = rx
        scn.render.resolution_y = ry
        aim(cam, at, dist, vd)
        scn.render.filepath = path
        bpy.ops.render.render(write_still=True)
        p("   -> %-26s aim=%s dist=%.3f lens=%.0f"
          % (os.path.basename(path), tuple(round(x, 3) for x in at), dist, lens))

    # ---- measured auto-exposure -------------------------------------------
    # Guessing wattage is unreliable (a 1.2 m panel at 2.4 m is a large
    # source, not a point, and the estimate was 4x off -> 22 % of the frame
    # clipped to pure white).  Render a small probe, measure it, scale.
    def calibrate(at, dist, vd, target=0.55, rounds=7):
        probe = os.path.join(PREVIEW, "_cloth_exposure_probe.png")
        for r in range(rounds):
            shoot(probe, at, dist, vd, 50.0, 200, 200)
            img = bpy.data.images.load(probe)
            px = list(img.pixels)
            lum = sorted(px[0::4][i] for i in range(0, len(px) // 4, 3))
            bpy.data.images.remove(img)
            if not lum:
                return
            hi = lum[int(len(lum) * 0.97)]
            clipped = sum(1 for v in lum if v >= 0.999) / float(len(lum))
            p("   exposure round %d: p97=%.3f clipped=%.2f%% key=%.1f W"
              % (r, hi, 100.0 * clipped, bpy.data.objects["GN_CL_KEY"].data.energy))
            if 0.45 <= hi <= 0.68 and clipped < 0.005:
                p("   exposure converged (p97 in [0.45,0.68], clip<0.5%%)")
                break
            k = target / max(hi, 0.02)
            k = min(max(k, 0.15), 3.0)
            for o in bpy.data.objects:
                if o.type == "LIGHT" and o.name.startswith("GN_CL_"):
                    o.data.energy *= k
        try:
            os.remove(probe)
        except OSError:
            pass

    zs = [c.z for c in co]
    mid = Vector((0.0, 0.0, (min(zs) + max(zs)) * 0.5))
    p("  cloth bbox z=[%.4f..%.4f]  mid z=%.4f" % (min(zs), max(zs), mid.z))
    p("  FRONT = -Y (GN_Face centroid y = -0.0435)")
    calibrate(mid, 2.60, (0.0, -1.0, -0.08))
    shoot(os.path.join(PREVIEW, "cloth_front.png"), mid, 2.60, (0.0, -1.0, -0.08))
    shoot(os.path.join(PREVIEW, "cloth_back.png"), mid, 2.60, (0.0, 1.0, -0.08))
    shoot(os.path.join(PREVIEW, "cloth_3q.png"), mid, 2.60, (-0.80, -0.80, -0.22))

    big = max(walks, key=len)
    cen = Vector((0.0, 0.0, 0.0))
    for v in big:
        cen += co[v]
    cen /= len(big)
    p("  hem close-up on the largest loop: %d verts, centroid (%.4f,%.4f,%.4f)"
      % (len(big), cen.x, cen.y, cen.z))
    outw = Vector((cen.x, cen.y, 0.0))
    outw = outw.normalized() if outw.length > 1e-6 else Vector((0.0, -1.0, 0.0))
    shoot(os.path.join(PREVIEW, "cloth_hem_closeup.png"),
          cen, 0.34, outw + Vector((0.0, 0.0, 0.42)), lens=50.0)
    shoot(os.path.join(PREVIEW, "cloth_hem_closeup_back.png"),
          cen, 0.34, -outw + Vector((0.0, 0.0, 0.42)), lens=50.0)

    rule("PIN VISUALISATION")
    bmv = bmesh.new()
    for v in pin_v:
        res = bmesh.ops.create_icosphere(bmv, subdivisions=1, radius=0.0040)
        for el in res["verts"]:
            el.co += co[v]
    pme = bpy.data.meshes.new("GN_ClothPinViz")
    bmv.to_mesh(pme)
    bmv.free()
    pob = bpy.data.objects.new("GN_ClothPinViz", pme)
    scn.collection.objects.link(pob)
    em = bpy.data.materials.new("GN_PinEmit")
    em.use_nodes = True
    en = em.node_tree
    for nd in list(en.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            en.nodes.remove(nd)
    n1 = en.nodes.new("ShaderNodeEmission")
    n1.inputs[0].default_value = (1.0, 0.05, 0.02, 1.0)
    n1.inputs[1].default_value = 1.4
    en.links.new(n1.outputs[0], en.nodes["Material Output"].inputs[0])
    pme.materials.append(em)
    p("  pin spheres: %d  (mesh v=%d f=%d)"
      % (len(pin_v), len(pme.vertices), len(pme.polygons)))
    shoot(os.path.join(PREVIEW, "cloth_pins_front.png"), mid, 2.60, (0.0, -1.0, -0.08))
    shoot(os.path.join(PREVIEW, "cloth_pins_3q.png"), mid, 1.15, (-0.70, -0.90, -0.35))
    apx = Vector((sum(c.x for c in co) / len(co), sum(c.y for c in co) / len(co), max(zs)))
    shoot(os.path.join(PREVIEW, "cloth_pins_apex.png"), apx, 0.20, (-0.25, -1.0, -0.55), lens=60.0)

    rule("UV0 (TRIM CHART) ATLAS LAYOUT")
    l1 = ob.data.uv_layers[UV1_NAME]
    # The UVs are PER LOOP, so the atlas view has to be rebuilt loop-by-loop
    # with duplicated vertices -- building it from mesh vertex positions shows
    # the 3D shape, not the atlas (which is what the first attempt did).
    bmu = bmesh.new()
    n = 0
    tri_total = 0
    for pp in ob.data.polygons:
        k = len(pp.vertices)
        pts = [uv_read(l1, n + j) for j in range(k)]
        n += k
        for j in range(1, k - 1):
            vs = [bmu.verts.new((pts[0][0] * 0.001, pts[0][1] * 0.001, 0.0)),
                  bmu.verts.new((pts[j][0] * 0.001, pts[j][1] * 0.001, 0.0)),
                  bmu.verts.new((pts[j + 1][0] * 0.001, pts[j + 1][1] * 0.001, 0.0))]
            bmu.faces.new(vs)
            tri_total += 1
    muv = bpy.data.meshes.new("GN_UVViz")
    bmu.to_mesh(muv)
    bmu.free()
    uvo = bpy.data.objects.new("GN_UVViz", muv)
    scn.collection.objects.link(uvo)
    emat = bpy.data.materials.new("GN_UVEmit")
    emat.use_nodes = True
    en2 = emat.node_tree
    for nd in list(en2.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            en2.nodes.remove(nd)
    n2 = en2.nodes.new("ShaderNodeEmission")
    n2.inputs[0].default_value = (0.88, 0.90, 0.96, 1.0)
    n2.inputs[1].default_value = 1.2
    en2.links.new(n2.outputs[0], en2.nodes["Material Output"].inputs[0])
    muv.materials.append(emat)
    xs = [v.co.x for v in muv.vertices]
    ys = [v.co.y for v in muv.vertices]
    wpx, hpx = max(xs) - min(xs), max(ys) - min(ys)
    p("  atlas: %d tris, span %.4f x %.4f (UV units of the 1605x2048 layout)"
      % (tri_total, wpx, hpx))
    cd2 = bpy.data.cameras.new("GN_UVCam")
    cd2.type = 'ORTHO'
    cd2.ortho_scale = max(wpx, hpx) * 1.05
    cam2 = bpy.data.objects.new("GN_UVCam", cd2)
    scn.collection.objects.link(cam2)
    cam2.location = ((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, 0.5)
    cam2.rotation_euler = (0.0, 0.0, 0.0)
    scn.camera = cam2
    shoot(os.path.join(PREVIEW, "cloth_uv1_layout.png"),
          (cam2.location.x, cam2.location.y, 0.0), 0.0, (0.0, 0.0, -1.0),
          lens=50.0, rx=1100, ry=max(400, min(1800, int(1100 * hpx / max(wpx, 1e-9)))))
    scn.camera = cam

    ob.data.materials[0] = keep
    for n in ("GN_ClothCam", "GN_CL_KEY", "GN_CL_FILL", "GN_CL_RIM", "GN_UVCam",
              "GN_ClothPinViz", "GN_UVViz"):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    for mn in ("GN_PREVIEW_Clay", "GN_PinEmit", "GN_UVEmit"):
        if mn in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[mn])
    main.hide_viewport = False
    main.hide_render = False
    p("  render-only objects removed (v46 on disk is unaffected)")


# ============================================================== VERIFY ======
def parse_obj(path):
    d = dict(v=0, vt=0, vn=0, f=0, o=0, g=0, usemtl=0, mtllib=0, s=[], tri=0,
             quad=0, ngon=0, ok=0, miss=0, zmin=None, zmax=None, bad=[],
             usemtls=[], objects=[])
    vtset = set()
    fidx_max = 0
    with open(path, "r", errors="replace") as fh:
        for ln, line in enumerate(fh, 1):
            t = line.split()
            if not t:
                continue
            k = t[0]
            if k == "v":
                d["v"] += 1
                z = float(t[3])
                d["zmin"] = z if d["zmin"] is None else min(d["zmin"], z)
                d["zmax"] = z if d["zmax"] is None else max(d["zmax"], z)
            elif k == "vt":
                d["vt"] += 1
                vtset.add((round(float(t[1]), 6), round(float(t[2]), 6)))
            elif k == "vn":
                d["vn"] += 1
            elif k == "f":
                d["f"] += 1
                pp = t[1:]
                if len(pp) == 3: d["tri"] += 1
                elif len(pp) == 4: d["quad"] += 1
                else: d["ngon"] += 1
                good = 0
                for q in pp:
                    sg = q.split("/")
                    if len(sg) >= 2 and sg[1]:
                        good += 1
                        try:
                            fidx_max = max(fidx_max, int(sg[1]))
                        except ValueError:
                            pass
                if good == len(pp):
                    d["ok"] += 1
                else:
                    d["miss"] += 1
                    if len(d["bad"]) < 3:
                        d["bad"].append((ln, line.strip()[:110]))
            elif k == "o":
                d["o"] += 1
                d["objects"].append(t[1] if len(t) > 1 else "")
            elif k == "g":
                d["g"] += 1
            elif k == "usemtl":
                d["usemtl"] += 1
                d["usemtls"].append(line.strip())
            elif k == "mtllib":
                d["mtllib"] += 1
            elif k == "s":
                d["s"].append(line.strip())
    d["vtset"] = len(vtset)
    d["vtmax"] = fidx_max
    return d


def stage_verify():
    rule("VERIFY -- fresh process, re-read from disk")
    p("  DST %s exists=%s size=%s" % (DST, os.path.exists(DST),
                                     os.path.getsize(DST) if os.path.exists(DST) else -1))
    bpy.ops.wm.open_mainfile(filepath=DST)
    p("  reopened %s" % bpy.data.filepath)
    p("  objects: %s" % [(o.name, o.type) for o in bpy.data.objects])
    ob = bpy.data.objects.get(CLOTH_OBJ_NAME)
    if ob is None:
        p("!! %s MISSING in v46" % CLOTH_OBJ_NAME)
        return 1
    me = ob.data
    me.calc_loop_triangles()
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    armnames = [b.name for b in arm[0].data.bones] if arm else []
    p("")
    p("  --- GN_Cloth_Source ON DISK ---")
    p("   vertices=%d edges=%d polygons=%d triangles=%d"
      % (len(me.vertices), len(me.edges), len(me.polygons), len(me.loop_triangles)))
    p("   materials=%s" % [m.name if m else None for m in me.materials])
    p("   uv layers=%s" % [l.name for l in me.uv_layers])
    p("   modifiers=%s" % [(m.name, m.type,
                            m.object.name if getattr(m, "object", None) else None)
                           for m in ob.modifiers])
    p("   parent=%s" % (ob.parent.name if ob.parent else None))
    p("   armature bones=%d : %s" % (len(armnames), armnames))
    vgc = {}
    for g in ob.vertex_groups:
        n = 0
        for v in me.vertices:
            for gd in v.groups:
                if gd.group == g.index and gd.weight > 0.0:
                    n += 1
                    break
        vgc[g.name] = n
    p("   vertex groups=%d" % len(vgc))
    p("   %s" % dict(sorted(vgc.items(), key=lambda kv: -kv[1])))
    nonempty = [k for k, n in vgc.items() if n > 0 and k != PIN_GROUP]
    p("   non-empty bone groups = %d -> %s" % (len(nonempty), sorted(nonempty)))
    pg = ob.vertex_groups.get(PIN_GROUP)
    pin_ids, pin_w = [], set()
    if pg:
        for v in me.vertices:
            for gd in v.groups:
                if gd.group == pg.index and gd.weight > 0.0:
                    pin_ids.append(v.index)
                    pin_w.add(round(gd.weight, 6))
    p("   %s: %d verts, weights present = %s"
      % (PIN_GROUP, len(pin_ids), sorted(pin_w) if pin_w else "none"))
    if pin_ids:
        pz = [me.vertices[i].co for i in pin_ids]
        p("    bbox x=[%.4f..%.4f] y=[%.4f..%.4f] z=[%.4f..%.4f]"
          % (min(c.x for c in pz), max(c.x for c in pz), min(c.y for c in pz),
             max(c.y for c in pz), min(c.z for c in pz), max(c.z for c in pz)))
        p("    six highest:")
        for i in sorted(pin_ids, key=lambda i: -me.vertices[i].co.z)[:6]:
            c = me.vertices[i].co
            w = {ob.vertex_groups[gd.group].name: round(gd.weight, 4)
                 for gd in me.vertices[i].groups}
            p("      v%-6d (%.4f,%.4f,%.4f) %s" % (i, c.x, c.y, c.z, w))
        hb = {}
        for i in pin_ids:
            gs = [(ob.vertex_groups[gd.group].name, gd.weight)
                  for gd in me.vertices[i].groups if gd.group != pg.index]
            if gs:
                nm = max(gs, key=lambda t: t[1])[0]
                hb[nm] = hb.get(nm, 0) + 1
        p("    %s" % dict(sorted(hb.items(), key=lambda kv: -kv[1])))

    faces = [tuple(pp.vertices) for pp in me.polygons]
    co = [v.co.copy() for v in me.vertices]
    bset, nonman = region_boundary(faces)
    comps = boundary_components(bset)
    walks, leftover, wnote = boundary_walks(bset)
    lens, fmin, fmax = tri_edges(faces, co)
    st = stats(lens)
    rule("TOPOLOGY OF THE EXTRACTED CLOTH (from disk)")
    p("  boundary edges=%d non-manifold=%d chains=%d walks(loops)=%d"
      % (len(bset), nonman, len(comps), len(walks)))
    p("  leftover=%d note=%s" % (leftover, wnote))
    ws = {}
    for w in walks:
        ws[len(w)] = ws.get(len(w), 0) + 1
    p("  walk sizes: %s" % dict(sorted(ws.items(), reverse=True)))
    p("  boundary z=[%.4f..%.4f]"
      % (min(co[i].z for e in bset for i in e), max(co[i].z for e in bset for i in e)))
    bl = [(co[e[0]] - co[e[1]]).length for e in bset]
    p("  free edges < 2 cm = %d" % sum(1 for x in bl if x < 0.02))
    deg = {}
    for a, b in bset:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    p("  boundary vertex degrees: %s"
      % {d: sum(1 for x in deg.values() if x == d) for d in sorted(set(deg.values()))})
    p("  edges: %s" % fmt(st))
    for thr in (0.0001, 0.00015, 0.0002, 0.0005, 0.001, 0.002, 0.010):
        p("   < %6.3f mm : %d" % (thr * 1000, sum(1 for x in lens if x < thr)))
    p("  ratio max/min=%.1f  max/med=%.1f  p95/p05=%.1f"
      % (st["max"] / max(st["min"], 1e-12), st["max"] / st["median"],
         st["p95"] / max(st["p05"], 1e-12)))
    p("  surface area = %.6f m2" % sum(poly_area(co, f) for f in faces))

    rule("UV LAYERS ON DISK")
    for lay in me.uv_layers:
        pr, zz, aa, mm = uv_area_stats(lay, faces, None)
        p("  '%s': distinct vt=%d  zero-area=%d  uv area=%.4f  min tri=%.3e"
          % (lay.name, len(pr), zz, aa, mm))
    tris = []
    l1 = me.uv_layers[UV1_NAME]
    n = 0
    for f in faces:
        pts = [uv_read(l1, n + j) for j in range(len(f))]
        n += len(f)
        for j in range(1, len(f) - 1):
            tris.append((pts[0], pts[j], pts[j + 1]))
    xs = [q[0] for t in tris for q in t]
    ys = [q[1] for t in tris for q in t]
    ext = (max(xs) - min(xs), max(ys) - min(ys))
    cov, frac, mx = raster_overlap(tris, ext, 900)
    p("  UV1 extent = %.1f x %.1f ; overlap raster: covered=%d double=%.4f%% max=%d"
      % (ext[0], ext[1], cov, 100.0 * frac, mx))
    # island count = connected components of UV-space triangles via shared vt
    par = list(range(len(tris)))

    def fnd(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    keymap = {}
    n = 0
    for ti, f in enumerate(faces):
        keys = []
        for j in range(len(f)):
            q = uv_read(l1, n)
            n += 1
            k = (round(q[0], 4), round(q[1], 4))
            if k not in keymap:
                keymap[k] = len(keymap)
            keys.append(keymap[k])
        for a, b in zip(keys, keys[1:]):
            ra, rb = fnd(a), fnd(b)
            if ra != rb:
                par[ra] = rb
    p("  UV1 islands (connected via shared vt) = %d   (charts authored = %d)"
      % (len({fnd(i) for i in range(len(keymap))}), CHARTS))

    rule("EXPORT FILES -- parsed from disk")
    for path in (OBJ_PATH, FBX_PATH):
        p("  %s exists=%s size=%s" % (path, os.path.exists(path),
                                      os.path.getsize(path) if os.path.exists(path) else -1))
    if os.path.exists(OBJ_PATH):
        d = parse_obj(OBJ_PATH)
        p("  OBJ: v=%d vt=%d vn=%d f=%d (tri=%d quad=%d ngon=%d) o=%d g=%d"
          % (d["v"], d["vt"], d["vn"], d["f"], d["tri"], d["quad"], d["ngon"],
             d["o"], d["g"]))
        p("  OBJ: object groups = %s" % d["objects"])
        p("  OBJ: usemtl=%d %s  mtllib=%d" % (d["usemtl"], d["usemtls"], d["mtllib"]))
        p("  OBJ: smoothing lines = %s" % d["s"])
        p("  OBJ: faces with vt on EVERY corner = %d/%d (%.4f%%)  missing=%d"
          % (d["ok"], d["f"], 100.0 * d["ok"] / max(d["f"], 1), d["miss"]))
        for b in d["bad"]:
            p("  OBJ: first bad face line %d -> %s" % b)
        p("  OBJ: distinct vt pairs = %d  (constant-(0,0) UV0 would be 1)" % d["vtset"])
        p("  OBJ: max vt index referenced = %d (vt count %d) -> in range: %s"
          % (d["vtmax"], d["vt"], d["vtmax"] <= d["vt"]))
        p("  OBJ: Z-up proof, 3rd coord z=[%.6f..%.6f]" % (d["zmin"], d["zmax"]))
        p("  OBJ: expected v=%d (matches in-memory %d: %s), f=%d (matches %d: %s)"
          % (len(me.vertices), len(me.vertices), d["v"] == len(me.vertices),
             len(me.polygons), len(me.polygons), d["f"] == len(me.polygons)))
    if os.path.exists(FBX_PATH):
        raw = open(FBX_PATH, "rb").read()
        p("  FBX bytes=%d" % len(raw))
        p("  FBX: LimbNode=%d Deformer=%d SubDeformer=%d Cluster=%d"
          % (raw.count(b"LimbNode"), raw.count(b"Deformer"),
             raw.count(b"SubDeformer"), raw.count(b"Cluster")))
        miss = [nm for nm in armnames if raw.count(nm.encode()) == 0]
        p("  FBX: bone names present %d/%d ; missing=%s"
          % (len(armnames) - len(miss), len(armnames), miss))
        p("  FBX: GeometryVersion present=%s" % (b"GeometryVersion" in raw))
    p("")
    p("  v44 size=%d  v45 size=%d  v46 size=%d"
      % (os.path.getsize(V44), os.path.getsize(SRC), os.path.getsize(DST)))
    p("")
    p("VERIFY-DONE")
    return 0


# ============================================================== UNWRAP TEST =
def stage_unwrap():
    rule("UNWRAP TEST (no writes to any .blend)")
    main, arm = load_src()
    me = main.data
    CL = slot_of(main, "GN_Cloth")
    cloth_polys = [pi for pi, poly in enumerate(me.polygons) if poly.material_index == CL]
    faces = [tuple(me.polygons[pi].vertices) for pi in cloth_polys]
    used = sorted({v for f in faces for v in f})
    remap = {o: n for n, o in enumerate(used)}
    co = [me.vertices[o].co.copy() for o in used]
    lf = [tuple(remap[v] for v in f) for f in faces]
    bset, nonman = region_boundary(lf)
    gnames0 = [g.name for g in main.vertex_groups]
    vgm0 = vg_dict(me)
    rows = component_census(lf, co, dual_graph(lf, co)[2], gnames0, vgm0, used)
    p("  SHEETS = %d" % len(rows))
    for d in rows:
        bb = d["bbox"]
        p("   #%d faces=%-7d verts=%-6d area=%.4f bnd=%-5d z=[%.3f..%.3f] bones=%s"
          % (d["k"], d["faces"], d["verts"], d["area"], d["boundary"],
             bb[4], bb[5], {k: v for k, v in list(d["bones"].items())[:4]}))
    for nch in ([int(x) for x in argv[1:]] or [CHARTS]):
        rule("PANELS = %d" % nch)
        chart_of, cut, nlab, comps, adj, cen, quota, seeds = voronoi_charts(lf, co, nch)
        p("  labels=%d cut=%d open=%d quota=%s seeds=%d"
          % (nlab, len(cut), len(bset), quota, len(seeds)))
        uv, cverts, cfaces, cinfo, face_cell = chart_triangle(lf, co, chart_of, cut, bset, nlab)
        p("  %-4s %-7s %-6s %-6s %-6s %-5s %-8s %-8s %-7s %-7s %-6s %-8s %-8s %-10s %s"
          % ("pan", "verts", "tris", "shape", "chains", "extra", "perim", "hemrun",
             "W", "H", "int", "uvarea", "realarea", "uv/real", "solver"))
        for d in cinfo:
            p("  %-4d %-7d %-6d %-6s %-6d %-5d %-8.4f %-8d %-7.3f %-7.3f %-6d "
              "%-8.4f %-8.4f %-10.3f %s"
              % (d["chart"], d["verts"], d["tris"], d["shape"], d["chains"],
                 d["extra"], d["P"], d["hem_run"], d["W"], d["H"],
                 d["interior"], d["uvarea"], d["realarea"],
                 d["uvarea"] / max(d["realarea"], 1e-12), d["cg"]))
        scale, place, extent, util = pack(uv, cverts, ATLAS)
        p("  scale=%.2f texels/m  extent=%.0fx%.0f px  util=%.1f%%"
          % (scale, extent[0], extent[1], 100.0 * util))
        # measure without writing to a mesh
        zero = 0
        tot = 0.0
        mn = 1e30
        tris = []
        for fi, f in enumerate(lf):
            c = chart_of[fi]
            ox, oy, w, h, rot, umin, vmin = place[c]
            pts = []
            for v in f:
                uu, vv = uv[c][v]
                a = (uu - umin) * scale
                b = (vv - vmin) * scale
                if rot:
                    a, b = b, a
                pts.append((ox + a, oy + b))
            for j in range(1, len(f) - 1):
                x0, y0 = pts[0]
                x1, y1 = pts[j]
                x2, y2 = pts[j + 1]
                ar = abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) * 0.5
                tot += ar
                mn = min(mn, ar)
                if ar < 1e-9:
                    zero += 1
                tris.append((pts[0], pts[j], pts[j + 1]))
        real = sum(poly_area(co, f) for f in lf)
        p("  ZERO-AREA=%d/%d (%.3f%%)  min tri=%.3e  uv area=%.4f m2  "
          "uv/real=%.4f  scale=%.1f texels/m  extent=%.0fx%.0f  util=%.1f%%"
          % (zero, len(tris), 100.0 * zero / max(len(tris), 1), mn,
             tot / (scale * scale), tot / (scale * scale) / real, scale,
             extent[0], extent[1], 100.0 * util))
        zbyp = {}
        n = 0
        for fi, f in enumerate(lf):
            c = face_cell[fi]
            ox, oy, w, h, rot, umin, vmin = place[c]
            pts = []
            for v in f:
                uu, vv = uv[c][v]
                a = (uu - umin) * scale
                b = (vv - vmin) * scale
                if rot:
                    a, b = b, a
                pts.append((ox + a, oy + b))
            for j in range(1, len(f) - 1):
                x0, y0 = pts[0]
                x1, y1 = pts[j]
                x2, y2 = pts[j + 1]
                if abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) * 0.5 < 1e-9:
                    zbyp.setdefault(c, []).append(min(co[v].z for v in f))
        p("  zero-area by panel: %s" % ({k: len(v) for k, v in sorted(zbyp.items())}))
        for k, v in sorted(zbyp.items()):
            p("     panel %-3d n=%-4d  z=[%.4f..%.4f]" % (k, len(v), min(v), max(v)))
        p("  raw chart area=%.4f" % sum(
            (max(uv[c][v][0] for v in cverts[c]) - min(uv[c][v][0] for v in cverts[c]))
            * (max(uv[c][v][1] for v in cverts[c]) - min(uv[c][v][1] for v in cverts[c]))
            for c in cverts))
        cov, frac, mx = raster_overlap(tris, extent, 700)
        p("  overlap raster700: covered=%d double=%.4f%% max=%d" % (cov, 100.0 * frac, mx))
    p("")
    p("UNWRAPTEST-DONE")
    return 0


# ============================================================== RENDERS ONLY ==
def stage_renders():
    rule("RENDERS ONLY -- reopen v46 from disk, re-render, do not save")
    bpy.ops.wm.open_mainfile(filepath=DST)
    ob = bpy.data.objects.get(CLOTH_OBJ_NAME)
    main = None
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name != CLOTH_OBJ_NAME:
            main = o
    me = ob.data
    faces = [tuple(pp.vertices) for pp in me.polygons]
    co = [v.co.copy() for v in me.vertices]
    bset, nm = region_boundary(faces)
    walks, left, note = boundary_walks(bset)
    gnames = [g.name for g in ob.vertex_groups]
    pg = ob.vertex_groups.get(PIN_GROUP)
    pin_v = [v.index for v in me.vertices
             for gd in v.groups if pg and gd.group == pg.index and gd.weight > 0.0]
    do_renders(ob, main, co, bset, walks, pin_v, [], {}, gnames)
    p("")
    p("RENDERS-DONE (v46 untouched)")
    return 0


# ============================================================== DISPATCH =====
if STAGE == "recon":
    stage_recon()
elif STAGE == "unwrap":
    stage_unwrap()
elif STAGE == "build":
    stage_build()
elif STAGE == "renders":
    stage_renders()
elif STAGE == "verify":
    stage_verify()
else:
    p("unknown stage %r" % STAGE)
p("STAGE-COMPLETE %s" % STAGE)
