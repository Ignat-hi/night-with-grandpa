"""analyse_pin_seam_cost_2026-09-29.py -- what would a continuous COLLAR SEAM cost?

The decimated sheet's 7 fully-pinned vertices are a symptom. The question that
decides the fix is: on the AUTHORED 10,330-vertex sheet, how many vertices does a
genuine continuous collar seam actually need?

The authored pin is not a seam -- it is a FILLED CAP. z >= 1.4102 is weight 1.0 and
that band alone holds 1,248 of the 10,330 vertices (12.1% of the mesh in 1.4% of its
height), because the top of a cloak is a broad horizontal shoulder yoke.

A collar seam is the BOUNDARY of that cap, not its interior. This measures that
boundary: vertex count, and the spacing along it. That is the real floor.

Writes:  <_staging>/geo/cloth_seam_cost.json
"""

import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "blender", "out", "GN_Cloak_Sim.obj")
OUT = os.path.join(HERE, "cloth_seam_cost.json")
W1 = 1.410151333808899


def read_obj(path):
    V, F = [], []
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            if t[0] == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
            elif t[0] == "f":
                idx = [int(q.split("/")[0]) - 1 for q in t[1:]]
                for i in range(1, len(idx) - 1):
                    F.append((idx[0], idx[i], idx[i + 1]))
    return np.array(V, float), np.array(F, np.int64)


def main():
    if not os.path.exists(SRC):
        print("FATAL missing %s" % SRC)
        return 2
    V, F = read_obj(SRC)
    print("source V=%d F=%d" % (len(V), len(F)))

    et = {}
    for f in F:
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            et.setdefault((min(a, b), max(a, b)), []).append(int(f[0]))

    cap = set(int(i) for i in np.where(V[:, 2] >= W1)[0])
    print("pinned cap (z>=%.4f): %d verts  (%.1f%% of the sheet)"
          % (W1, len(cap), 100.0 * len(cap) / len(V)))

    # a vertex is ON the cap boundary if some incident edge leaves the cap
    bset = set()
    for (a, b) in et:
        if (a in cap) != (b in cap):
            bset.add(a if a in cap else b)
    print("cap BOUNDARY (the collar seam): %d verts" % len(bset))

    # sub-caps: split the cap by connected components so the seam loops are real
    nbr = defaultdict(set)
    for (a, b) in et:
        if a in cap and b in cap:
            nbr[a].add(b)
            nbr[b].add(a)
    seen, comps = set(), []
    for s in cap:
        if s in seen:
            continue
        stack, comp = [s], []
        seen.add(s)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in nbr[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    print("cap is %d connected piece(s); largest=%d verts, then %s"
          % (len(comps), len(comps[0]), [len(c) for c in comps[1:6]]))

    rep = {"source": os.path.abspath(SRC), "weight1_above_z": W1,
           "cap_verts": len(cap), "cap_fraction": len(cap) / float(len(V)),
           "cap_boundary_verts": len(bset),
           "cap_components": len(comps),
           "cap_component_sizes": [len(c) for c in comps]}

    # spacing along the seam, per component
    seams = []
    for ci, comp in enumerate(comps[:6]):
        cs = set(comp)
        # boundary of this component only: the IN-cap endpoint of an edge that leaves the cap
        cb = set()
        for (a, b) in et:
            if (a in cs) != (b in cs):
                cb.add(a if a in cs else b)
        # neighbour distance along the seam
        cn = defaultdict(set)
        for (a, b) in et:
            if a in cb and b in cb:
                cn[a].add(b)
                cn[b].add(a)
        P = V[sorted(cb)]
        d = []
        for i, u in enumerate(sorted(cb)):
            for v in cn[u]:
                if v > u:
                    d.append(float(np.linalg.norm(V[u] - V[v])))
        d = np.array(d) if d else np.zeros(1)
        seams.append({"component": ci, "cap_verts": len(comp),
                      "seam_verts": len(cb),
                      "seam_edge_spacing_m": {"min": float(d.min()),
                                              "median": float(np.median(d)),
                                              "max": float(d.max())},
                      "seam_z_range": [float(V[sorted(cb), 2].min()),
                                       float(V[sorted(cb), 2].max())]})
        print("  piece %d: cap %5d verts -> seam %4d verts  spacing %.2f/%.2f/%.2f cm"
              % (ci, len(comp), len(cb), 100 * d.min(), 100 * np.median(d),
                 100 * d.max()))
    rep["seams"] = seams

    # What the whole sheet costs if the cap is kept whole: the floor.
    rep["floor_if_cap_kept_whole"] = {"cap_plus_all_other": len(V),
                                      "cap_only": len(cap)}
    # and if only the seams are kept
    seam_total = sum(s["seam_verts"] for s in seams)
    rep["seam_total_all_pieces"] = seam_total
    print("")
    print("TOTAL seam vertices across all cap pieces: %d" % seam_total)
    print("vs cap interior cost of %d, and whole sheet of %d"
          % (len(cap) - seam_total, len(V)))

    rep["status"] = "OK"
    with open(OUT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    print("\n  -> %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
