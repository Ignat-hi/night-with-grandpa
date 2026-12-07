"""w187_fbx_diff.py -- do the two cloth sim FBXs describe the same SURFACE?

The regenerated sheet and the previous one are the same byte length but different hashes, and the
files are ASCII FBX with a handful of enormous array lines, so a line diff is useless. Parse the
geometry arrays and compare the things that matter:

  * vertex count and the multiset of vertex positions (order-invariant)
  * polygon index count and the multiset of polygons expressed as sorted position triples
  * whether the difference is confined to a z band (the hood hem, which this repair moved)
  * whether any vertex BELOW the hem band moved (the skirt -- the only component the generator keeps)

The last one is the verdict that matters: the generator emits component 0 only, so if every changed
vertex sits above the skirt, the cloth asset still describes the garment it is bound to.

Run: python _staging/w187_fbx_diff.py
"""

import json
import re
import sys

NEW = r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx"
OLD = r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx.w185prev"
OUT = r"E:/GNight/_staging/w187_fbx_diff.json"


def read_block(lines, header_pred):
    """Return the float list from the first `a:` array following a matching header line."""
    for i, ln in enumerate(lines):
        if header_pred(ln):
            for j in range(i + 1, min(i + 6, len(lines))):
                s = lines[j].strip()
                if s.startswith("a:"):
                    body = s[2:].strip()
                    body = body.rstrip(",")
                    return [float(x) for x in body.split(",") if x.strip() != ""]
            return None
    return None


def load(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    verts = read_block(lines, lambda l: l.strip().startswith("Vertices: *"))
    polys = read_block(lines, lambda l: l.strip().startswith("PolygonVertexIndex: *"))
    if verts is None or polys is None:
        raise SystemExit("could not parse arrays from " + path)
    pts = [(round(verts[i], 4), round(verts[i + 1], 4), round(verts[i + 2], 4))
           for i in range(0, len(verts), 3)]
    return pts, [int(x) for x in polys]


def main():
    na, pa = load(NEW)
    nb, pb = load(OLD)
    R = {"new_verts": len(na), "old_verts": len(nb),
         "new_poly_indices": len(pa), "old_poly_indices": len(pb)}
    print("[w187] verts new=%d old=%d   poly indices new=%d old=%d"
          % (len(na), len(nb), len(pa), len(pb)))

    sa, sb = sorted(na), sorted(nb)
    R["same_vertex_multiset"] = sa == sb
    print("[w187] same vertex multiset: %s" % R["same_vertex_multiset"])

    only_a = [v for v in sa if v not in set(sb)]
    only_b = [v for v in sb if v not in set(sa)]
    R["verts_only_new"] = len(only_a)
    R["verts_only_old"] = len(only_b)
    print("[w187] verts only in new: %d   only in old: %d" % (len(only_a), len(only_b)))

    if only_a or only_b:
        for tag, lst in (("new", only_a), ("old", only_b)):
            if not lst:
                continue
            zs = [v[2] for v in lst]
            xs = [v[0] for v in lst]
            ys = [v[1] for v in lst]
            R["%s_z_range" % tag] = [round(min(zs), 3), round(max(zs), 3)]
            R["%s_x_range" % tag] = [round(min(xs), 3), round(max(xs), 3)]
            R["%s_y_range" % tag] = [round(min(ys), 3), round(max(ys), 3)]
            print("[w187] %s-only z=[%.3f..%.3f] x=[%.3f..%.3f] y=[%.3f..%.3f]"
                  % (tag, min(zs), max(zs), min(xs), max(xs), min(ys), max(ys)))

        # the partition that decides whether the cloth asset is affected
        lowest_changed = min([v[2] for v in only_a] + [v[2] for v in only_b]) if (only_a or only_b) else None
        all_z = [v[2] for v in sa]
        R["lowest_changed_z"] = round(lowest_changed, 3) if lowest_changed is not None else None
        R["sheet_z_min"] = round(min(all_z), 3)
        R["sheet_z_max"] = round(max(all_z), 3)
        print("[w187] lowest changed vertex z=%.3f  sheet z=[%.3f..%.3f]"
              % (lowest_changed, min(all_z), max(all_z)))

        # skirt = below the hem band this repair touched (hem moved from ~153.4 down to ~142.0;
        # nothing at or below the ORIGINAL hem min should have moved if the skirt is untouched)
        below = [v for v in (only_a + only_b) if v[2] < 142.0]
        R["changed_below_z142"] = len(below)
        R["sample_below_z142"] = below[:6]
        print("[w187] changed vertices below z=142.0 (the skirt): %d" % len(below))

    # polygon comparison in position space
    def poly_tuples(pts, idx):
        out = []
        start = 0
        cur = []
        for i in idx:
            if i < 0:
                cur.append(pts[~i])
                out.append(tuple(sorted(cur)))
                cur = []
            else:
                cur.append(pts[i])
        return out

    qa = sorted(poly_tuples(na, pa))
    qb = sorted(poly_tuples(nb, pb))
    R["same_polygon_multiset"] = qa == qb
    R["polygons"] = {"new": len(qa), "old": len(qb)}
    print("[w187] polygons new=%d old=%d  same multiset: %s"
          % (len(qa), len(qb), R["same_polygon_multiset"]))

    same_surface = R["same_vertex_multiset"] and R["same_polygon_multiset"]
    skirt_untouched = R.get("changed_below_z142", 0) == 0
    R["same_surface"] = same_surface
    R["skirt_untouched"] = skirt_untouched
    if same_surface:
        R["verdict"] = "IDENTICAL_SURFACE"
    elif skirt_untouched:
        R["verdict"] = "DIFFERENT_ONLY_ABOVE_Z142"
    else:
        R["verdict"] = "SKIRT_AFFECTED"
    print("[w187] VERDICT: %s" % R["verdict"])

    with open(OUT, "w") as f:
        json.dump(R, f, indent=1, default=str)
    print("[w187] wrote " + OUT)


main()
