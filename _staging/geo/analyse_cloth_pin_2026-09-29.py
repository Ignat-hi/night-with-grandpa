"""analyse_cloth_pin_2026-09-29.py -- independent measurement of the decimated
cloak sim sheet. Reads ONLY the two .obj files; trusts NO prior report.

Why this exists: the reported 7.67 cm "max_vert_deviation" is a
vertex-to-nearest-VERTEX distance (decimate_cloth_sim.py:230 ->
max_vert_deviation, computed against the source vertex cloud). The number that
governs whether the cloth hangs like the authored cloth is point-to-SURFACE.
Both are computed here so the difference is a measurement, not an assertion.

Writes:  <_staging>/geo/cloth_pin_analysis.json
"""

import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "blender", "out", "GN_Cloak_Sim.obj")
DEC = os.path.join(HERE, "..", "blender", "out", "GN_Cloak_Sim_Decimated.obj")
OUT = os.path.join(HERE, "cloth_pin_analysis.json")

W1 = 1.410151333808899   # weight 1.0 above this z
W0 = 1.295151333808899   # weight 0.0 below this z


def read_obj(path):
    V, F, UV = [], [], []
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            if t[0] == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
            elif t[0] == "vt":
                UV.append((float(t[1]), float(t[2])))
            elif t[0] == "f":
                idx = [int(q.split("/")[0]) - 1 for q in t[1:]]
                for i in range(1, len(idx) - 1):
                    F.append((idx[0], idx[i], idx[i + 1]))
    return np.array(V, float), np.array(F, np.int64), UV


def edges_of(F):
    e = {}
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            e.setdefault((min(a, b), max(a, b)), []).append(fi)
    return e


def loops_from_bnd(bnd_adj):
    seen, out = set(), []
    for start in bnd_adj:
        if start in seen:
            continue
        loop, cur, prev = [], start, None
        while True:
            loop.append(cur)
            seen.add(cur)
            nxt = [n for n in bnd_adj[cur] if n != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            if cur == start:
                break
        if len(loop) > 2:
            out.append(loop)
    return out


def point_tri_dist(P, A, B, C):
    """Exact point-to-triangle distance, broadcasting P (n,3) against
    triangles A,B,C (m,3) -> (n,m). Each row of P is tested against every
    triangle; the caller takes the min."""
    P = P[:, None, :]
    A, B, C = A[None, :, :], B[None, :, :], C[None, :, :]
    AB, AC, AP = B - A, C - A, P - A
    d1 = np.einsum("ijk,ijk->ij", AB, AP)
    d2 = np.einsum("ijk,ijk->ij", AC, AP)
    bp = P - B
    d3 = np.einsum("ijk,ijk->ij", AB, bp)
    d4 = np.einsum("ijk,ijk->ij", AC, bp)
    cp = P - C
    d5 = np.einsum("ijk,ijk->ij", AB, cp)
    d6 = np.einsum("ijk,ijk->ij", AC, cp)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-30, 1e-30, denom)
    v = np.clip(vb / denom, 0.0, 1.0)
    w = np.clip(vc / denom, 0.0, 1.0)
    m = (d1 <= 0) & (d2 <= 0)
    v[m], w[m] = 0.0, 0.0
    m = (d3 >= 0) & (d4 <= d3)
    v[m], w[m] = 1.0, 0.0
    m = (d6 >= 0) & (d5 <= d6)
    v[m], w[m] = 0.0, 1.0
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    t = np.where(np.abs(d1 - d3) < 1e-30, 0.0,
                 d1 / np.where(np.abs(d1 - d3) < 1e-30, 1.0, d1 - d3))
    v[m], w[m] = t[m], 0.0
    m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    t = np.where(np.abs(d2 - d6) < 1e-30, 0.0,
                 d2 / np.where(np.abs(d2 - d6) < 1e-30, 1.0, d2 - d6))
    v[m], w[m] = 0.0, t[m]
    m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    den = (d4 - d3) + (d5 - d6)
    t = np.where(np.abs(den) < 1e-30, 0.0,
                 (d4 - d3) / np.where(np.abs(den) < 1e-30, 1.0, den))
    v[m], w[m] = 1.0 - t[m], t[m]
    q = A + v[..., None] * AB + w[..., None] * AC
    return np.linalg.norm(P - q, axis=2)


def main():
    for pth in (SRC, DEC):
        if not os.path.exists(pth):
            print("FATAL missing %s" % pth)
            return 2
    rep = {"source_obj": os.path.abspath(SRC), "decimated_obj": os.path.abspath(DEC),
           "pin_profile": {"weight1_above_z": W1, "weight0_below_z": W0}}

    Vs, Fs, _ = read_obj(SRC)
    Vd, Fd, UVd = read_obj(DEC)
    print("source     V=%d F=%d" % (len(Vs), len(Fs)))
    print("decimated  V=%d F=%d  vt=%d" % (len(Vd), len(Fd), len(UVd)))

    # ---- topology of the decimated sheet ---------------------------------
    et = edges_of(Fd)
    bnd_adj = defaultdict(set)
    for (a, b), fl in et.items():
        if len(fl) == 1:
            bnd_adj[a].add(b)
            bnd_adj[b].add(a)
    bnd_verts = set(bnd_adj)
    interior = [i for i in range(len(Vd)) if i not in bnd_verts]
    rep["decimated_topology"] = {
        "V": len(Vd), "F": len(Fd), "E": len(et),
        "boundary_edges": sum(1 for fl in et.values() if len(fl) == 1),
        "boundary_verts": len(bnd_verts),
        "interior_verts": len(interior),
        "boundary_fraction": len(bnd_verts) / float(len(Vd)),
        "euler_VmEpF": len(Vd) - len(et) + len(Fd),
    }
    print("  decimated: boundary_verts=%d interior_verts=%d (%.1f%% boundary)"
          % (len(bnd_verts), len(interior),
             100.0 * len(bnd_verts) / len(Vd)))

    # same for the source, for the ratio
    ets = edges_of(Fs)
    sbnd = set()
    for (a, b), fl in ets.items():
        if len(fl) == 1:
            sbnd.add(a)
            sbnd.add(b)
    rep["source_topology"] = {"V": len(Vs), "F": len(Fs),
                              "boundary_verts": len(sbnd),
                              "boundary_fraction": len(sbnd) / float(len(Vs))}
    print("  source:    boundary_verts=%d (%.1f%%)"
          % (len(sbnd), 100.0 * len(sbnd) / len(Vs)))

    # ---- edge length distribution: the real cloth-quality metric ---------
    E = np.array(list(et.keys()), np.int64)
    L = np.linalg.norm(Vd[E[:, 0]] - Vd[E[:, 1]], axis=1)
    els = edges_of(Fs)
    Es = np.array(list(els.keys()), np.int64)
    Ls = np.linalg.norm(Vs[Es[:, 0]] - Vs[Es[:, 1]], axis=1)
    rep["edge_length_m"] = {
        "source": {"n": int(len(Ls)), "min": float(Ls.min()), "median": float(np.median(Ls)),
                   "mean": float(Ls.mean()), "max": float(Ls.max())},
        "decimated": {"n": int(len(L)), "min": float(L.min()), "median": float(np.median(L)),
                      "mean": float(L.mean()), "max": float(L.max())},
        "median_ratio_dec_over_src": float(np.median(L) / np.median(Ls)),
    }
    print("  edge len median: source %.2f cm -> decimated %.2f cm  (x%.1f)"
          % (100 * np.median(Ls), 100 * np.median(L),
             np.median(L) / np.median(Ls)))
    print("  edge len max:    source %.2f cm -> decimated %.2f cm"
          % (100 * Ls.max(), 100 * L.max()))

    # ---- deviation: vertex-to-vertex AND point-to-surface -----------------
    A, B, C = Vs[Fs[:, 0]], Vs[Fs[:, 1]], Vs[Fs[:, 2]]
    d_surf = np.empty(len(Vd))
    CH = 16
    for i in range(0, len(Vd), CH):
        d_surf[i:i + CH] = point_tri_dist(Vd[i:i + CH], A, B, C).min(axis=1)
    # vertex-to-vertex, brute force in chunks
    d_vert = np.empty(len(Vd))
    for i in range(0, len(Vd), 200):
        blk = Vd[i:i + 200]
        d_vert[i:i + 200] = np.linalg.norm(blk[:, None, :] - Vs[None, :, :],
                                           axis=2).min(axis=1)
    rep["deviation_m"] = {
        "vertex_to_nearest_vertex": {"min": float(d_vert.min()),
                                     "median": float(np.median(d_vert)),
                                     "mean": float(d_vert.mean()),
                                     "max": float(d_vert.max())},
        "vertex_to_nearest_TRIANGLE": {"min": float(d_surf.min()),
                                       "median": float(np.median(d_surf)),
                                       "mean": float(d_surf.mean()),
                                       "max": float(d_surf.max())},
        "argmax_surf_vertex": int(np.argmax(d_surf)),
    }
    print("  deviation v->v   : max %.2f cm" % (100 * d_vert.max()))
    print("  deviation v->SURF: max %.2f cm  mean %.2f cm  <-- the real one"
          % (100 * d_surf.max(), 100 * d_surf.mean()))

    # ---- the pin band on the decimated sheet -----------------------------
    w = np.clip((Vd[:, 2] - W0) / (W1 - W0), 0.0, 1.0)
    w[Vd[:, 2] >= W1] = 1.0
    full = [int(i) for i in np.where(w >= 0.999)[0]]
    fall = [int(i) for i in np.where((w > 0.0) & (w < 0.999))[0]]
    free = [int(i) for i in np.where(w <= 0.0)[0]]
    print("")
    print("  PIN on decimated sheet: full=%d falloff=%d free=%d"
          % (len(full), len(fall), len(free)))

    def ring_stats(idx, label):
        if len(idx) == 0:
            return None
        P = Vd[idx]
        # angular position about the z axis, using centroid of the set
        cx, cy = P[:, 0].mean(), P[:, 1].mean()
        ang = np.arctan2(P[:, 1] - cy, P[:, 0] - cx)
        order = np.argsort(ang)
        P, ang = P[order], ang[order]
        d = np.linalg.norm(np.diff(P, axis=0), axis=1)
        # close the ring
        if len(P) > 2:
            d = np.append(d, np.linalg.norm(P[0] - P[-1]))
        return {"n": len(idx), "centroid_xy": [float(cx), float(cy)],
                "z_range": [float(P[:, 2].min()), float(P[:, 2].max())],
                "consecutive_gap_m": {"min": float(d.min()), "median": float(np.median(d)),
                                      "max": float(d.max())},
                "gaps_sorted_m": [round(float(x), 5) for x in np.sort(d)[::-1]],
                "verts": [[round(float(c), 5) for c in p] for p in P]}

    rep["pin_full"] = ring_stats(full, "full")
    rep["pin_falloff"] = ring_stats(fall, "falloff")
    if rep["pin_full"]:
        g = rep["pin_full"]["consecutive_gap_m"]
        print("  FULLY-PINNED ring: n=%d  gaps min %.1f cm / median %.1f cm / max %.1f cm"
              % (len(full), 100 * g["min"], 100 * g["median"], 100 * g["max"]))
        print("  FULLY-PINNED z: %.4f .. %.4f   centroid xy %s"
              % (rep["pin_full"]["z_range"][0], rep["pin_full"]["z_range"][1],
                 [round(x, 4) for x in rep["pin_full"]["centroid_xy"]]))
    print("  every gap (m), largest first: %s"
          % (rep["pin_full"]["gaps_sorted_m"] if rep["pin_full"] else []))

    # ---- is the FULL pin band even reachable? ----------------------------
    zmax = float(Vd[:, 2].max())
    top = [int(i) for i in np.argsort(-Vd[:, 2])[:20]]
    rep["top_of_sheet"] = {
        "z_max": zmax,
        "verts_above_W0": int((Vd[:, 2] >= W0).sum()),
        "verts_above_W1": int((Vd[:, 2] >= W1).sum()),
        "z_gap_between_top_two": float(np.sort(Vd[:, 2])[-1] - np.sort(Vd[:, 2])[-2]),
        "z_gap_top10": [round(float(x), 5) for x in
                        np.diff(np.sort(Vd[:, 2])[-11:])[::-1]],
        "top20_indices": top,
        "top20_z": [round(float(Vd[i, 2]), 5) for i in top],
    }
    print("  verts above W0 (%.4f): %d   above W1 (%.4f): %d"
          % (W0, rep["top_of_sheet"]["verts_above_W0"], W1,
             rep["top_of_sheet"]["verts_above_W1"]))
    print("  z gap between the two highest verts: %.2f cm"
          % (100 * rep["top_of_sheet"]["z_gap_between_top_two"]))
    print("  z gaps in the top 10 (m): %s" % rep["top_of_sheet"]["z_gap_top10"])

    # ---- what the SOURCE pin band looked like, for the ratio -------------
    ws = np.clip((Vs[:, 2] - W0) / (W1 - W0), 0.0, 1.0)
    ws[Vs[:, 2] >= W1] = 1.0
    sfull = [int(i) for i in np.where(ws >= 0.999)[0]]
    rep["source_pin"] = {
        "full": len(sfull),
        "falloff": int(((ws > 0.0) & (ws < 0.999)).sum()),
        "any": int((ws > 0.0).sum()),
        "full_ring_median_gap_m": float(np.median(np.linalg.norm(
            np.diff(Vs[np.argsort(np.arctan2(Vs[sfull, 1] - Vs[sfull, 1].mean(),
                                              Vs[sfull, 0] - Vs[sfull, 0].mean()))], axis=0),
            axis=1))) if len(sfull) > 2 else None,
        "z_range": [float(Vs[sfull, 2].min()), float(Vs[sfull, 2].max())] if sfull else None,
    }
    print("  SOURCE full-pinned verts: %d (z %.4f..%.4f)"
          % (len(sfull), rep["source_pin"]["z_range"][0],
             rep["source_pin"]["z_range"][1]))

    # ---- hem drop --------------------------------------------------------
    rep["hem"] = {"source_z_min": float(Vs[:, 2].min()),
                  "decimated_z_min": float(Vd[:, 2].min()),
                  "drop_m": float(Vs[:, 2].min() - Vd[:, 2].min())}
    print("  hem: source z_min %.4f -> decimated %.4f  (drop %.2f cm)"
          % (Vs[:, 2].min(), Vd[:, 2].min(),
             100 * (Vs[:, 2].min() - Vd[:, 2].min())))

    rep["status"] = "OK"
    with open(OUT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    print("\n  -> %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
