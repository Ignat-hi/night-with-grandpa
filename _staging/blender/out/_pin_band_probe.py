"""Compare bone-weight density: source sheet vs decimated sheet.
Also characterise the 11-vertex pin band (spacing / anchor geometry).
"""
import json
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, "cloth_pin_carrier_decimated.json")
W1, W0 = 1.410151333808899, 1.295151333808899


def p(s=""):
    print(s, flush=True)


def main():
    bpy.ops.wm.open_mainfile(
        filepath=os.path.join(HERE, "GN_Endo_v47_ClothSplit.blend"))
    src = bpy.data.objects["GN_Cloak_Sim"]
    pin = src.vertex_groups.get("GN_ClothPin")
    pinidx = pin.index

    tot, per, used = 0, [], set()
    for v in src.data.vertices:
        n = 0
        for ge in v.groups:
            if ge.group == pinidx:
                continue
            n += 1
            used.add(src.vertex_groups[ge.group].name)
        per.append(n)
        tot += n
    p("SOURCE  bone influences total = %d" % tot)
    p("        per-vertex: min=%d mean=%.2f max=%d"
      % (min(per), sum(per) / float(len(per)), max(per)))
    p("        distinct bones actually used = %d of %d non-pin groups"
      % (len(used), len(src.vertex_groups) - 1))
    p("        bones used: %s" % sorted(used))
    p("        verts with ZERO bone influence = %d"
      % sum(1 for n in per if n == 0))
    with open(REPORT) as fh:
        rep = json.load(fh)
    rep["source_bones_used_names"] = sorted(used)
    rep["roundtrip_group_names"] = rep.get("roundtrip_group_names", [])
    p("")
    p("  round trip returned %d group(s): %s"
      % (len(rep.get("roundtrip_group_names", [])),
         rep.get("roundtrip_group_names")))
    p("  ==> bones present in source but MISSING after the FBX round trip: %s"
      % sorted(set(used) - set(rep.get("roundtrip_group_names", []))))

    # pin band geometry on the coarse sheet, straight from the decimated OBJ
    V = []
    with open(os.path.join(HERE, "GN_Cloak_Sim_Decimated.obj"),
              "r", errors="replace") as fh:
        for ln in fh:
            t = ln.split()
            if t and t[0] == "v":
                V.append((float(t[1]), float(t[2]), float(t[3])))

    def w(z):
        return 1.0 if z >= W1 else (0.0 if z <= W0 else (z - W0) / (W1 - W0))

    band = [(i, c, w(c[2])) for i, c in enumerate(V) if w(c[2]) > 0.0]
    full = [(i, c) for i, c, ww in band if ww >= 1.0]
    fall = [(i, c) for i, c, ww in band if 0.0 < ww < 1.0]
    p("")
    p("COARSE PIN BAND")
    p("  fully pinned (w=1.0) : %d verts" % len(full))
    p("  falloff     (0<w<1) : %d verts" % len(fall))
    p("  band z range         : [%.4f .. %.4f]  (profile [%.4f .. %.4f])"
      % (min(c[2] for _, c, _ in band), max(c[2] for _, c, _ in band), W0, W1))
    if full:
        xs = [c[0] for _, c in full]
        ys = [c[1] for _, c in full]
        p("  fully-pinned XY extent: x [%.3f .. %.3f]  y [%.3f .. %.3f]"
          % (min(xs), max(xs), min(ys), max(ys)))
        p("  positions:")
        for i, c in full:
            p("     v%-4d (%.4f, %.4f, %.4f)  w=1.0" % (i, c[0], c[1], c[2]))
    if full:
        d = []
        for a in range(len(full)):
            for b in range(a + 1, len(full)):
                pa, pb = full[a][1], full[b][1]
                d.append(((pa[0] - pb[0]) ** 2 + (pa[1] - pb[1]) ** 2) ** 0.5)
        if d:
            d.sort()
            p("  nearest-neighbour spacing between w=1.0 anchors:")
            p("     min=%.4f m  median=%.4f m  max=%.4f m"
              % (d[0], d[len(d) // 2], d[-1]))
    with open(REPORT) as fh:
        rep = json.load(fh)
    rep["source_bone_influences"] = tot
    rep["source_bones_used"] = len(used)
    rep["coarse_pinned_xy_extent"] = ([min(c[0] for _, c in full),
                                       max(c[0] for _, c in full),
                                       min(c[1] for _, c in full),
                                       max(c[1] for _, c in full)] if full else None)
    with open(REPORT, "w", newline="\n") as fh:
        json.dump(rep, fh, indent=1)
    p("")
    p("  -> appended to %s" % os.path.basename(REPORT))


main()
