"""What exactly is a degree-4 BOUNDARY vertex here: a pinch where two separate
rims touch at one vertex, a detached flap, or a fan artefact?
Decides the real rim story for the cloak sheet.
"""
import os
from collections import defaultdict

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


def probe(path, label):
    V, F = read_obj(path)
    efaces = defaultdict(list)
    vedges = defaultdict(list)
    vfaces = defaultdict(list)
    for fi, f in enumerate(F):
        for v in f:
            vfaces[v].append(fi)
        for i in range(3):
            e = und(f[i], f[(i + 1) % 3])
            efaces[e].append(fi)
            vedges[f[i]].append(e)
            vedges[f[(i + 1) % 3]].append(e)
    bdeg = defaultdict(int)
    for e, fl in efaces.items():
        if len(fl) == 1:
            bdeg[e[0]] += 1
            bdeg[e[1]] += 1
    pinch = sorted(v for v, d in bdeg.items() if d > 2)

    # does removing v disconnect the sheet?  (vertex-connected components)
    nbr = {v: sorted({b if a == v else a for a, b in vedges[v]}) for v in vedges}
    seen, comps = set(), 0
    order = []
    for s in sorted(nbr):
        if s in seen:
            continue
        comps += 1
        st, grp = [s], []
        seen.add(s)
        while st:
            u = st.pop()
            grp.append(u)
            for w in nbr[u]:
                if w not in seen:
                    seen.add(w)
                    st.append(w)
        order.append(grp)
    base = comps

    p("")
    p("=" * 74)
    p("%s  -- pinch vertices (boundary degree > 2): %d" % (label, len(pinch)))
    p("  whole-mesh vertex components = %d" % base)
    p("=" * 74)
    for v in pinch[:10]:
        # articulation test: does v hold two sheets together?
        rest = {u: [w for w in nbr[u] if w != v] for u in nbr if u != v}
        seen2, c2 = set(), 0
        for s in rest:
            if s in seen2:
                continue
            c2 += 1
            st = [s]
            seen2.add(s)
            while st:
                u = st.pop()
                for w in rest.get(u, ()):
                    if w not in seen2:
                        seen2.add(w)
                        st.append(w)
        art = (c2 > base)
        fl = vfaces[v]
        p("")
        p("  v%-6d  bdeg=%d  mesh_degree=%d  incident_faces=%d  ARTICULATION=%s"
          % (v, bdeg[v], len(vedges[v]), len(fl), art))
        p("        pos=(%.4f, %.4f, %.4f)" % (V[v][0], V[v][1], V[v][2]))
        p("        boundary edges: %s"
          % ", ".join("(%d,%d)" % e for e in sorted(
              e for e in vedges[v] if len(efaces[e]) == 1)))
        # triangles through v, as neighbour pairs
        pairs = sorted(tuple(sorted(x for x in F[i] if x != v)) for i in fl)
        p("        faces through v (neighbour pairs): %s" % (pairs,))


if __name__ == "__main__":
    probe(SRC, "SOURCE")
    probe(DEC, "DECIMATED")
