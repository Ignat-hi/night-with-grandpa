"""Rim audit: how many free boundary LOOPS really exist, and where is the mesh
not a clean manifold-with-boundary?

A boundary LOOP is only well defined if every boundary vertex has boundary
degree exactly 2. Where that fails the decomposition is ambiguous, so this
uses union-find (unambiguous: the two edges at a degree-2 vertex are forced
into one cycle) and then reports every class that is NOT a clean closed cycle.
"""
import os
import sys
from collections import defaultdict, Counter

import numpy as np

SRC = r"E:\GNight\_staging\blender\out\GN_Cloak_Sim.obj"
DEC = r"E:\GNight\_staging\blender\out\GN_Cloak_Sim_Decimated.obj"


def p(s=""):
    print(s, flush=True)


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
    return np.asarray(V, float), F


def und(a, b):
    return (a, b) if a < b else (b, a)


class DSU:
    def __init__(s):
        s.p = {}

    def find(s, x):
        s.p.setdefault(x, x)
        while s.p[x] != x:
            s.p[x] = s.p[s.p[x]]
            x = s.p[x]
        return x

    def union(s, a, b):
        ra, rb = s.find(a), s.find(b)
        if ra != rb:
            s.p[ra] = rb


def audit(path, label):
    V, F = read_obj(path)
    p("")
    p("=" * 74)
    p("%s   %s" % (label, os.path.basename(path)))
    p("=" * 74)
    efaces = defaultdict(int)
    for f in F:
        for i in range(3):
            efaces[und(f[i], f[(i + 1) % 3])] += 1
    bnd = [e for e, c in efaces.items() if c == 1]
    bdeg = Counter()
    for a, b in bnd:
        bdeg[a] += 1
        bdeg[b] += 1
    p("  V=%d  E=%d  F=%d  boundary_edges=%d  boundary_verts=%d"
      % (len(V), len(efaces), len(F), len(bnd), len(bdeg)))
    hist = Counter(bdeg.values())
    p("  boundary-degree histogram: %s"
      % ", ".join("deg%d=%d" % (k, hist[k]) for k in sorted(hist)))
    p("  clean manifold-with-boundary would be: deg2=%d only"
      % len(bnd) // 2 if set(hist) == {2} else "  *** NOT CLEAN ***")

    bad = sorted([v for v, d in bdeg.items() if d != 2])
    if bad:
        p("  %d boundary vertices with degree != 2:" % len(bad))
        for v in bad[:24]:
            p("     v%-6d deg=%d  pos=(%.4f, %.4f, %.4f)"
              % (v, bdeg[v], V[v][0], V[v][1], V[v][2]))
        if len(bad) > 24:
            p("     ... and %d more" % (len(bad) - 24))

    # union-find over boundary edges, merged at every degree-2 boundary vertex
    d = DSU()
    for e in bnd:
        d.find(("E", e))
    for v, deg in bdeg.items():
        if deg == 2:
            es = [e for e in bnd if v in e]
            if len(es) == 2:
                d.union(("E", es[0]), ("E", es[1]))
    cls = defaultdict(list)
    for e in bnd:
        cls[d.find(("E", e))].append(e)
    p("  union-find classes over %d boundary edges: %d"
      % (len(bnd), len(cls)))
    clean, unclean = [], []
    for k, es in cls.items():
        vs = {x for e in es for x in e}
        degs = {bdeg[x] for x in vs}
        (clean if degs == {2} else unclean).append((len(es), sorted(vs), degs))
    clean.sort(key=lambda x: -x[0])
    unclean.sort(key=lambda x: -x[0])
    p("  CLEAN closed loops (%d): %s" % (len(clean), [c[0] for c in clean]))
    p("  NON-clean classes (%d):" % len(unclean))
    for n, vs, degs in unclean:
        p("     edges=%-4d verts=%-4d degrees=%s" % (n, len(vs), sorted(degs)))
    tot = sum(c[0] for c in clean) + sum(c[0] for c in unclean)
    p("  edge total check: %d (must equal %d)" % (tot, len(bnd)))
    p("")
    p("  ==> TRUE FREE RIM LOOPS = %d   (unambiguous closed cycles)"
      % len(clean))
    p("  ==> AMBIGUOUS / non-cycle boundary classes = %d" % len(unclean))
    return {"label": label, "boundary_edges": len(bnd),
            "true_loops": len(clean), "loop_sizes": [c[0] for c in clean],
            "nonclean_classes": len(unclean),
            "bdeg_histogram": {str(k): hist[k] for k in sorted(hist)},
            "bad_bdeg_verts": len(bad)}


if __name__ == "__main__":
    a = audit(SRC, "SOURCE")
    b = audit(DEC, "DECIMATED")
    p("")
    p("=" * 74)
    p("COMPARISON")
    p("=" * 74)
    p("  source    true rims = %d  %s" % (a["true_loops"], a["loop_sizes"]))
    p("  decimated true rims = %d  %s" % (b["true_loops"], b["loop_sizes"]))
    p("  preserved = %s" % (b["true_loops"] >= a["true_loops"]))
