"""w291b_plank_control.py -- the same horizontal-cluster census, on the SHIPPED mesh.

WHY. w291 found a 2101-face horizontal band at z 135.4..147.5 cm reaching r 24.97 cm in the v4
garment, and a flat patch at exactly z 70.0 cm. Before calling either one a v4 defect, measure the
file the game actually ships (Art/GN_Grandpa_v43.fbx, which carries the w174 repairs and the
PRE-RESHAPE cloth). If the same bands are there, the reshape inherited them and v4 is strictly
better; if they are absent, v4 introduced them and the import must not happen until they are gone.

Same thresholds as w291 so the two are comparable: |normal.z| > 0.866, 2 cm z clustering.

Read-only. Writes _staging/w291b_control.json.

Run: blender -b -P w291b_plank_control.py
"""

import json
import math

import bpy

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w291b_control.json"

R = {"errors": [], "clusters": []}


def L(m):
    print("[w291b] " + str(m))


try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    o = objs[0]
    me = o.data
    R["object"] = o.name
    R["verts"] = len(me.vertices)
    R["polys"] = len(me.polygons)
    R["materials"] = [m.name if m else None for m in me.materials]

    horiz = []
    for p in me.polygons:
        n = p.normal
        if abs(n.z) > 0.866:
            c = p.center
            horiz.append({
                "z": c.z, "r": math.hypot(c.x, c.y), "x": c.x, "y": c.y, "nz": n.z,
                "area": p.area,
                "mat": me.materials[p.material_index].name if me.materials[p.material_index] else "?",
            })
    R["horizontal_faces"] = len(horiz)
    R["horizontal_area_cm2"] = round(sum(h["area"] for h in horiz) * 10000.0, 1)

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
        mats = {}
        for f in fs:
            mats[f["mat"]] = mats.get(f["mat"], 0) + 1
        cl["n"] = len(fs)
        cl["z_cm"] = [round(cl["z_min"] * 100, 1), round(cl["z_max"] * 100, 1)]
        cl["r_cm"] = [round(min(rs) * 100, 2), round(max(rs) * 100, 2)]
        cl["x_cm"] = [round(min(xs) * 100, 1), round(max(xs) * 100, 1)]
        cl["area_cm2"] = round(sum(f["area"] for f in fs) * 10000.0, 1)
        cl["mats"] = mats
        cl["nz_mean"] = round(sum(f["nz"] for f in fs) / len(fs), 3)
        cl.pop("faces")
    clusters.sort(key=lambda c: -c["area_cm2"])
    R["clusters_all"] = clusters
    R["clusters"] = clusters[:12]
    for cl in R["clusters"]:
        L("z %-14s n=%-5d area=%-8.1f r=%-14s x=%-14s mats=%s nz=%s"
          % (cl["z_cm"], cl["n"], cl["area_cm2"], cl["r_cm"], cl["x_cm"], cl["mats"],
             cl["nz_mean"]))
    # the mid-thigh window, reported exhaustively: the top-12 cut by area cannot prove absence,
    # and "not in the top 12" is not "not there".
    L("--- every cluster overlapping z 40..80 cm ---")
    for cl in sorted(clusters, key=lambda c: c["z_min"]):
        if cl["z_max"] * 100 >= 40 and cl["z_min"] * 100 <= 80:
            L("   z %-14s n=%-5d area=%-7.1f r=%-14s mats=%s nz=%s"
              % (cl["z_cm"], cl["n"], cl["area_cm2"], cl["r_cm"], cl["mats"], cl["nz_mean"]))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-900:])

with open(REPORT, "w") as fh:
    json.dump(R, fh, indent=1, default=str)
L("DONE errors=%d -> %s" % (len(R["errors"]), REPORT))
for e in R["errors"]:
    L("  ERROR " + e)
