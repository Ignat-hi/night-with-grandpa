"""w291_plank.py -- name the two things the w288 body-on render shows and the counters do not.

WHAT THE FRAME SHOWS (Research/evidence frames w288_body_front.png, 20:44):
  * a bright HORIZONTAL PLANK across the shoulders, wider than the figure, edge-on to camera;
  * a dark SQUARE low on the skirt, about a tenth of the garment's width, at mid-thigh.

Neither is a boundary hole: w282 measured both islands as closed shells (hood 0 boundary edges,
skirt's boundaries all at the hem plus one 23-vertex notch). So they are geometry that is PRESENT and
facing the wrong way, or a patch of surface that reads flat because its normal is horizontal.

This finds them by their own properties -- faces whose normal is within 30 deg of vertical, clustered
by height -- and reports, per cluster: how many faces, the z band, the radius band, the world-space
extent, the total area, which island, and the material. A plank is a horizontal cluster with a big
radius and a big area; a square is a small horizontal cluster in the middle of an otherwise vertical
surface.

Read-only. Writes _staging/w291_plank.json.

Run: blender -b -P w291_plank.py
"""

import json
import math

import bpy

V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
REPORT = r"E:/GNight/_staging/w291_plank.json"
GARMENT = "GN_Cloth_Source"

R = {"errors": [], "clusters": []}


def L(m):
    print("[w291] " + str(m))


def island_of(me):
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[b] = a
    return [find(i) for i in range(len(me.vertices))]


try:
    bpy.ops.wm.open_mainfile(filepath=V4)
    o = bpy.data.objects[GARMENT]
    me = o.data
    comp = island_of(me)
    sizes = {}
    for c in comp:
        sizes[c] = sizes.get(c, 0) + 1
    ranked = sorted(sizes, key=lambda c: -sizes[c])
    name_of = {ranked[0]: "skirt", ranked[1]: "hood"}

    horiz = []
    for p in me.polygons:
        n = p.normal
        if abs(n.z) > 0.866:  # within 30 deg of horizontal
            c = p.center
            horiz.append({
                "i": p.index, "z": c.z, "r": math.hypot(c.x, c.y), "x": c.x, "y": c.y,
                "nz": n.z, "area": p.area,
                "island": name_of.get(comp[p.vertices[0]], "?"),
                "mat": me.materials[p.material_index].name if me.materials[p.material_index] else "?",
            })
    R["horizontal_faces"] = len(horiz)
    R["total_faces"] = len(me.polygons)
    R["horizontal_area_cm2"] = round(sum(h["area"] for h in horiz) * 10000.0, 1)

    # cluster by z with a 2 cm tolerance
    horiz.sort(key=lambda h: h["z"])
    clusters = []
    for h in horiz:
        if clusters and h["z"] - clusters[-1]["z_max"] < 0.02:
            cl = clusters[-1]
            cl["faces"].append(h)
            cl["z_max"] = h["z"]
        else:
            clusters.append({"z_min": h["z"], "z_max": h["z"], "faces": [h]})
    for cl in clusters:
        fs = cl["faces"]
        rs = [f["r"] for f in fs]
        xs = [f["x"] for f in fs]
        ys = [f["y"] for f in fs]
        islands = {}
        for f in fs:
            islands[f["island"]] = islands.get(f["island"], 0) + 1
        cl["n"] = len(fs)
        cl["z_cm"] = [round(cl["z_min"] * 100, 1), round(cl["z_max"] * 100, 1)]
        cl["r_cm"] = [round(min(rs) * 100, 2), round(max(rs) * 100, 2)]
        cl["x_cm"] = [round(min(xs) * 100, 1), round(max(xs) * 100, 1)]
        cl["y_cm"] = [round(min(ys) * 100, 1), round(max(ys) * 100, 1)]
        cl["area_cm2"] = round(sum(f["area"] for f in fs) * 10000.0, 1)
        cl["islands"] = islands
        cl["nz_mean"] = round(sum(f["nz"] for f in fs) / len(fs), 3)
        cl.pop("faces")
    # keep the biggest clusters by area -- a plank and a square both show up here
    clusters.sort(key=lambda c: -c["area_cm2"])
    R["clusters"] = clusters[:12]
    for cl in R["clusters"]:
        L("z %-14s n=%-5d area=%-8.1f r=%-14s x=%-14s islands=%s nz=%s"
          % (cl["z_cm"], cl["n"], cl["area_cm2"], cl["r_cm"], cl["x_cm"], cl["islands"],
             cl["nz_mean"]))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-900:])

with open(REPORT, "w") as fh:
    json.dump(R, fh, indent=1, default=str)
L("DONE errors=%d -> %s" % (len(R["errors"]), REPORT))
for e in R["errors"]:
    L("  ERROR " + e)
