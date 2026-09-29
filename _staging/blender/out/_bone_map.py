"""Which bones govern which part of the COARSE sheet, and what is the z
consequence of spine_02 being dropped in the FBX round trip?
"""
import os

import bpy
from mathutils import Vector, kdtree

HERE = os.path.dirname(os.path.abspath(__file__))
W1, W0 = 1.410151333808899, 1.295151333808899


def p(s=""):
    print(s, flush=True)


def read_obj(path):
    V = []
    with open(path, "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if t and t[0] == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))
    return V


def main():
    bpy.ops.wm.open_mainfile(
        filepath=os.path.join(HERE, "GN_Endo_v47_ClothSplit.blend"))
    src = bpy.data.objects["GN_Cloak_Sim"]
    pinidx = src.vertex_groups["GN_ClothPin"].index
    names = {g.index: g.name for g in src.vertex_groups}
    src_co = [v.co.copy() for v in src.data.vertices]
    src_bone = [None] * len(src_co)
    for v in src.data.vertices:
        for ge in v.groups:
            if ge.group != pinidx and ge.weight > 0.0:
                src_bone[v.index] = names[ge.group]

    kd = kdtree.KDTree(len(src_co))
    for i, c in enumerate(src_co):
        kd.insert(c, i)
    kd.balance()
    V = read_obj(os.path.join(HERE, "GN_Cloak_Sim_Decimated.obj"))

    per = {}
    zs = {}
    for c in V:
        _, si, _ = kd.find(Vector(c))
        b = src_bone[si]
        per[b] = per.get(b, 0) + 1
        zs.setdefault(b, []).append(c[2])
    p("")
    p("COARSE SHEET (299 verts) -- bone assignment after nearest-vertex transfer")
    for b, n in sorted(per.items(), key=lambda x: -x[1]):
        p("  %-12s %3d verts  z [%.3f .. %.3f]" % (b, n, min(zs[b]), max(zs[b])))
    p("")
    p("  bones whose z range OVERLAPS spine_02's (collision on drop):")
    s2 = zs.get("spine_02", [])
    if s2:
        lo, hi = min(s2), max(s2)
        p("    spine_02 governs %d verts, z [%.3f .. %.3f]" % (per["spine_02"], lo, hi))
        for b, zz in sorted(zs.items()):
            if b == "spine_02":
                continue
            if min(zz) <= hi and max(zz) >= lo:
                p("      %-12s z [%.3f .. %.3f]  <-- OVERLAPS"
                  % (b, min(zz), max(zz)))
    p("")
    p("  bottom-of-cloak band (z < 0.30, i.e. the hem and tabs):")
    for b, zz in sorted(zs.items()):
        n = sum(1 for z in zz if z < 0.30)
        if n:
            p("    %-12s %d verts" % (b, n))
    return 0


main()
