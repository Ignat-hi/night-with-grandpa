"""Independent verification of GN_Cloak_Sim_Decimated.obj.

Deliberately does NOT import decimate_cloth_sim.py. Own parser, own topology,
own deviation metric. Purpose is to disagree with the script if it lied.
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

SRC = r"E:\GNight\_staging\blender\out\GN_Cloak_Sim.obj"
DEC = r"E:\GNight\_staging\blender\out\GN_Cloak_Sim_Decimated.obj"


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 74)
    p(t)
    p("=" * 74)


def read_obj(path):
    """Own parser. Returns V, F(list of 0-based int tuples), counts."""
    V, F = [], []
    nvt = 0
    raw_face_len = {}
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            k = t[0]
            if k == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
            elif k == "vt":
                nvt += 1
            elif k == "f":
                idx = []
                for q in t[1:]:
                    idx.append(int(q.split("/")[0]))
                raw_face_len[len(idx)] = raw_face_len.get(len(idx), 0) + 1
                for i in range(1, len(idx) - 1):
                    F.append((idx[0] - 1, idx[i] - 1, idx[i + 1] - 1))
    return np.asarray(V, float), F, nvt, raw_face_len


def undirected(a, b):
    return (a, b) if a < b else (b, a)


def topo(V, F, label):
    r = {}
    efaces = defaultdict(list)
    vfaces = defaultdict(list)
    for fi, f in enumerate(F):
        for x in f:
            vfaces[x].append(fi)
        for i in range(3):
            e = undirected(f[i], f[(i + 1) % 3])
            efaces[e].append(fi)
    bnd = [e for e, fl in efaces.items() if len(fl) == 1]
    nm = [e for e, fl in efaces.items() if len(fl) > 2]
    used = sorted(vfaces.keys())
    nused = len(used)

    # Euler
    chi = nused - len(efaces) + len(F)

    # face-connected components
    fadj = defaultdict(set)
    for e, fl in efaces.items():
        if len(fl) == 2:
            fadj[fl[0]].add(fl[1])
            fadj[fl[1]].add(fl[0])
    seen, ncomp = set(), 0
    comp_sizes = []
    for i in range(len(F)):
        if i in seen:
            continue
        ncomp += 1
        st = [i]
        seen.add(i)
        n = 0
        while st:
            u = st.pop()
            n += 1
            for w in fadj.get(u, ()):
                if w not in seen:
                    seen.add(w)
                    st.append(w)
        comp_sizes.append(n)

    # vertex-connected components (independent of the face walk)
    vadj = defaultdict(set)
    for a, b in efaces:
        vadj[a].add(b)
        vadj[b].add(a)
    vseen, vcomp = set(), 0
    for i in used:
        if i in vseen:
            continue
        vcomp += 1
        st = [i]
        vseen.add(i)
        while st:
            u = st.pop()
            for w in vadj.get(u, ()):
                if w not in vseen:
                    vseen.add(w)
                    st.append(w)

    # boundary LOOPS: walk the cycle, each boundary vertex must have degree 2
    badj = defaultdict(list)
    for a, b in bnd:
        badj[a].append(b)
        badj[b].append(a)
    bset = set(bnd)
    loops, open_chains, bad_deg = [], [], 0
    for v in badj:
        if len(badj[v]) != 2:
            bad_deg += 1
    left = set(bset)
    while left:
        u0, v0 = min(left)
        left.discard((u0, v0))
        edges = [(u0, v0)]
        cur, prev = v0, u0
        closed = False
        while True:
            nxt = None
            for w in badj[cur]:
                if w == prev:
                    continue
                e = undirected(cur, w)
                if e in left:
                    nxt = w
                    edges.append(e)
                    left.discard(e)
                    break
            if nxt is None:
                # walked off the end without returning to the seed
                break
            prev, cur = cur, nxt
            if cur == u0:
                closed = True
                break
        (loops if closed else open_chains).append(edges)
    loops.sort(key=len, reverse=True)

    # degenerate / duplicate faces
    deg = sum(1 for f in F if len(set(f)) < 3)
    seen_f, dupf = set(), 0
    for f in F:
        k = tuple(sorted(f))
        if k in seen_f:
            dupf += 1
        seen_f.add(k)

    # area
    tri = V[np.asarray(F, np.int64)]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * float(np.sum(np.linalg.norm(cr, axis=1)))

    # unused verts + index range
    oob = sum(1 for f in F for x in f if x < 0 or x >= len(V))
    unused = len(V) - nused

    # coincident positions
    _, cnt = np.unique(np.round(V, 6), axis=0, return_counts=True)

    r.update(label=label, V_declared=len(V), V_used=nused, E=len(efaces),
             F=len(F), boundary_edges=len(bnd), boundary_loops=len(loops),
             loop_sizes=[len(x) for x in loops], open_boundary_chains=len(open_chains),
             bnd_verts_with_degree_not_2=bad_deg,
             components_face=ncomp, components_vertex=vcomp,
             component_face_sizes=sorted(comp_sizes, reverse=True),
             nonmanifold_edges=len(nm), chi=chi,
             genus_from_loops=(2.0 - len(loops) - chi) / 2.0,
             degenerate_faces=deg, duplicate_faces=dupf,
             out_of_range_indices=oob, unused_verts=unused,
             coincident_positions=int((cnt > 1).sum()),
             area_m2=area,
             bounds_min=[float(x) for x in V.min(axis=0)],
             bounds_max=[float(x) for x in V.max(axis=0)],
             z_range=[float(V[:, 2].min()), float(V[:, 2].max())])
    return r


def ptri_dist2(P, A, B, C):
    """Vectorised squared point-triangle distance. Ericson regions."""
    ab = B - A
    ac = C - A
    ap = P - A
    d1 = (ab * ap).sum(-1)
    d2 = (ac * ap).sum(-1)
    bp = P - B
    d3 = (ab * bp).sum(-1)
    d4 = (ac * bp).sum(-1)
    cp = P - C
    d5 = (ab * cp).sum(-1)
    d6 = (ac * cp).sum(-1)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-300, 1e-300, den)
    v = vb / den
    w = vc / den
    q = A + v[..., None] * ab + w[..., None] * ac

    def setq(mask, val):
        return np.where(mask[..., None], val, q)

    mA = (d1 <= 0) & (d2 <= 0)
    mB = (d3 >= 0) & (d4 <= d3)
    mC = (d6 >= 0) & (d5 <= d6)
    mAB = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    mAC = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    mBC = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)

    vv = d1 / np.where(np.abs(d1 - d3) < 1e-300, 1e-300, (d1 - d3))
    q = setq(mA, A)
    q = setq(mB, B)
    q = setq(mC, C)
    q = setq(mAB, A + vv[..., None] * ab)
    ww = d2 / np.where(np.abs(d2 - d6) < 1e-300, 1e-300, (d2 - d6))
    q = setq(mAC, A + ww[..., None] * ac)
    denBC = (d4 - d3) + (d5 - d6)
    denBC = np.where(np.abs(denBC) < 1e-300, 1e-300, denBC)
    wBC = (d4 - d3) / denBC
    q = setq(mBC, B + wBC[..., None] * (C - B))
    d = ((P - q) ** 2).sum(-1)
    return d


def min_dist_to_mesh(P, V, F, chunk=24):
    F = np.asarray(F, np.int64)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    out = np.empty(len(P))
    for i in range(0, len(P), chunk):
        pts = P[i:i + chunk, None, :]
        d2 = ptri_dist2(pts, A[None], B[None], C[None])
        out[i:i + chunk] = np.sqrt(d2.min(axis=1))
    return out


def main():
    rule("INDEPENDENT READ")
    Vs, Fs, vt_s, fl_s = read_obj(SRC)
    Vd, Fd, vt_d, fl_d = read_obj(DEC)
    p("  SRC  V-lines=%d  vt=%d  face-lens=%s  -> tris=%d"
      % (len(Vs), vt_s, fl_s, len(Fs)))
    p("  DEC  V-lines=%d  vt=%d  face-lens=%s  -> tris=%d"
      % (len(Vd), vt_d, fl_d, len(Fd)))

    rule("INDEPENDENT TOPOLOGY")
    ts = topo(Vs, Fs, "source")
    td = topo(Vd, Fd, "decimated")
    for k in ("V_used", "E", "F", "boundary_edges", "boundary_loops",
              "loop_sizes", "open_boundary_chains", "bnd_verts_with_degree_not_2",
              "components_face", "components_vertex", "nonmanifold_edges",
              "chi", "genus_from_loops", "degenerate_faces", "duplicate_faces",
              "out_of_range_indices", "unused_verts", "coincident_positions",
              "area_m2", "z_range"):
        p("  %-30s src=%-28s dec=%s" % (k, ts[k], td[k]))

    rule("PIN BAND ON THE COARSE SHEET (re-derived from the SAME z profile)")
    w1, w0 = 1.410151333808899, 1.295151333808899
    z = Vd[:, 2]
    w = np.zeros(len(z))
    w[z >= w1] = 1.0
    m = (z >= w0) & (z < w1)
    w[m] = (z[m] - w0) / (w1 - w0)
    p("  weight 1.0 : %d" % int((w >= 1.0).sum()))
    p("  falloff    : %d" % int(((w > 0) & (w < 1)).sum()))
    p("  PINNED>0   : %d  (%.1f%% of the coarse sheet)"
      % (int((w > 0).sum()), 100.0 * (w > 0).sum() / len(w)))
    zs = Vs[:, 2]
    ws = np.zeros(len(zs))
    ws[zs >= w1] = 1.0
    mm = (zs >= w0) & (zs < w1)
    ws[mm] = (zs[mm] - w0) / (w1 - w0)
    p("  source sheet PINNED>0 = %d (%.1f%%)" % (int((ws > 0).sum()),
                                                  100.0 * (ws > 0).sum() / len(ws)))
    p("  coarse verts ABOVE the band (z>=w0): %d"
      % int((z >= w0).sum()))

    rule("DEVIATION -- symmetric, point-to-SURFACE (not vertex-to-vertex)")
    p("  The script measured coarse-VERTEX to nearest SUBSAMPLED SOURCE VERTEX")
    p("  (V[::2], 5165 of 10330). That is a different, looser metric. Both below.")
    sub = Vs[::2]
    dvv = np.sqrt(((Vd[:, None, :] - sub[None, :, :]) ** 2).sum(-1)).min(axis=1)
    p("  [script's metric, recomputed] max=%.5f mean=%.5f"
      % (dvv.max(), dvv.mean()))

    d_cv = min_dist_to_mesh(Vd, Vs, Fs)
    p("  [coarse VERTEX -> source SURFACE ] max=%.5f mean=%.5f"
      % (d_cv.max(), d_cv.mean()))

    # interior samples of every coarse triangle
    bary = [(0.34, 0.33), (0.33, 0.34), (0.34, 0.34), (0.32, 0.36)]
    pts = []
    for f in Fd:
        a, b, c = Vd[f[0]], Vd[f[1]], Vd[f[2]]
        for (u, v) in bary:
            pts.append(a + u * (b - a) + v * (c - a))
    P = np.asarray(pts)
    d_ci = min_dist_to_mesh(P, Vs, Fs)
    p("  [coarse FACE INTERIOR -> source SURFACE, %d samples]" % len(P))
    p("      max=%.5f mean=%.5f" % (d_ci.max(), d_ci.mean()))
    p("  ==> worst coarse->source surface deviation = %.5f m = %.2f cm"
      % (max(d_cv.max(), d_ci.max()), 100.0 * max(d_cv.max(), d_ci.max())))

    d_sc = min_dist_to_mesh(Vs, Vd, Fd)
    p("  [source VERTEX -> coarse SURFACE ] max=%.5f mean=%.5f"
      % (d_sc.max(), d_sc.mean()))

    rule("VERDICT")
    checks = [
        ("decimated V < 300", td["V_used"] < 300, td["V_used"]),
        ("all indices in range", td["out_of_range_indices"] == 0,
         td["out_of_range_indices"]),
        ("no unused vertices", td["unused_verts"] == 0, td["unused_verts"]),
        ("zero non-manifold edges", td["nonmanifold_edges"] == 0,
         td["nonmanifold_edges"]),
        ("zero degenerate faces", td["degenerate_faces"] == 0, td["degenerate_faces"]),
        ("zero duplicate faces", td["duplicate_faces"] == 0, td["duplicate_faces"]),
        ("single component (face)", td["components_face"] == 1, td["components_face"]),
        ("single component (vertex)", td["components_vertex"] == 1,
         td["components_vertex"]),
        ("all 10 rims survive", td["boundary_loops"] == 10, td["boundary_loops"]),
        ("no open boundary chains", td["open_boundary_chains"] == 0,
         td["open_boundary_chains"]),
        ("every boundary vert deg 2", td["bnd_verts_with_degree_not_2"] == 0,
         td["bnd_verts_with_degree_not_2"]),
        ("zero coincident positions", td["coincident_positions"] == 0,
         td["coincident_positions"]),
        ("area within 25%% of source",
         abs(td["area_m2"] - ts["area_m2"]) / ts["area_m2"] < 0.25,
         "%.4f vs %.4f" % (td["area_m2"], ts["area_m2"])),
        ("z-extent preserved within 5cm",
         abs(td["z_range"][1] - ts["z_range"][1]) < 0.05,
         "%.4f vs %.4f" % (td["z_range"][1], ts["z_range"][1])),
    ]
    allok = True
    for name, ok, val in checks:
        p("  [%s] %-32s %s" % ("PASS" if ok else "FAIL", name, val))
        allok = allok and bool(ok)
    p("")
    p("  ALL STRUCTURAL CHECKS: %s" % ("PASS" if allok else "*** FAIL ***"))

    out = {"source": ts, "decimated": td,
           "script_metric_recomputed": {"max": float(dvv.max()),
                                         "mean": float(dvv.mean())},
           "coarse_vertex_to_source_surface": {"max": float(d_cv.max()),
                                               "mean": float(d_cv.mean())},
           "coarse_interior_to_source_surface": {"max": float(d_ci.max()),
                                                 "mean": float(d_ci.mean()),
                                                 "samples": len(P)},
           "source_vertex_to_coarse_surface": {"max": float(d_sc.max()),
                                               "mean": float(d_sc.mean())},
           "coarse_pin_census": {"w1": int((w >= 1.0).sum()),
                                 "falloff": int(((w > 0) & (w < 1)).sum()),
                                 "pinned": int((w > 0).sum())},
           "checks": [{"name": n, "pass": bool(o), "value": str(v)}
                      for n, o, v in checks],
           "all_structural_pass": allok}
    with open(os.path.join(os.path.dirname(DEC), "_independent_verify.json"),
              "w", newline="\n") as fh:
        json.dump(out, fh, indent=1)
    p("  wrote _independent_verify.json")
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
