"""w290_junction.py -- measure the shoulder junction between the skirt island and the hood island.

WHY. w289 measured the garment as TWO islands (skirt 10 259 v, hood 6 372 v) whose Z ranges touch
(skirt top 1.440 m, hood bottom 1.436 m), and the w288 clay render still shows a see-through ring
between them. Touching in Z is not touching: if the hood's outer wall at that height sits at a
smaller radius than the skirt's rolled top edge, you look straight through the annulus between them.

Both islands are CLOSED SHELLS (w282: the hood has 0 boundary edges, and w288 found the skirt's
"rim" is a rolled-over top edge, not an open loop), so there is no pair of boundary loops to loft.
The junction is a radius mismatch, and the bridge has to be authored against the outer profile.

This measures, per 15-degree azimuth bin and per 2 cm height band, the OUTER radius of each island
across the shoulder region. Where the two profiles diverge is the annulus a player sees through, and
the profile difference is what the bridge geometry must follow.

Read-only: opens v4, writes JSON. Modifies nothing.

Run: blender -b -P w290_junction.py
"""

import json
import math

import bpy

V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
REPORT = r"E:/GNight/_staging/w290_junction.json"
GARMENT = "GN_Cloth_Source"
BINS = 24          # 15 deg
Z_LO, Z_HI = 1.30, 1.90   # metres
BAND = 0.02        # 2 cm bands

R = {"errors": [], "bands": {}, "summary": {}}


def L(m):
    print("[w290] " + str(m))


def az_of(co):
    a = math.degrees(math.atan2(co.y, co.x))
    return a + 360.0 if a < 0.0 else a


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
    skirt_id, hood_id = ranked[0], ranked[1]

    # vertex lists per island, restricted to the shoulder region
    def verts_of(cid):
        return [i for i in range(len(me.vertices)) if comp[i] == cid]

    sv, hv = verts_of(skirt_id), verts_of(hood_id)
    R["island_sizes"] = {"skirt": len(sv), "hood": len(hv)}
    R["skirt_z"] = [round(min(me.vertices[i].co.z for i in sv), 3),
                    round(max(me.vertices[i].co.z for i in sv), 3)]
    R["hood_z"] = [round(min(me.vertices[i].co.z for i in hv), 3),
                   round(max(me.vertices[i].co.z for i in hv), 3)]

    nb = int(round((Z_HI - Z_LO) / BAND))
    rows = []
    for bi in range(nb):
        z0 = Z_LO + bi * BAND
        z1 = z0 + BAND
        rec = {"z_cm": [round(z0 * 100, 1), round(z1 * 100, 1)]}
        for tag, vlist in (("skirt", sv), ("hood", hv)):
            sel = [i for i in vlist if z0 <= me.vertices[i].co.z < z1]
            if not sel:
                rec[tag] = None
                continue
            rs = [math.hypot(me.vertices[i].co.x, me.vertices[i].co.y) for i in sel]
            rec[tag] = {"n": len(sel),
                        "r_cm": [round(min(rs) * 100, 2), round(max(rs) * 100, 2)],
                        "r_mean_cm": round(sum(rs) / len(rs) * 100, 2)}
        rows.append(rec)
    R["bands"] = rows

    # per-azimuth comparison in the overlap band 1.42..1.50 (where both exist)
    z0, z1 = 1.40, 1.52
    prof = {}
    for tag, vlist in (("skirt", sv), ("hood", hv)):
        bins = {}
        for i in vlist:
            co = me.vertices[i].co
            if not (z0 <= co.z < z1):
                continue
            b = int(az_of(co) / (360.0 / BINS)) % BINS
            bins.setdefault(b, []).append(math.hypot(co.x, co.y))
        prof[tag] = {b: {"n": len(rs), "r_max_cm": round(max(rs) * 100, 2),
                         "r_min_cm": round(min(rs) * 100, 2),
                         "r_mean_cm": round(sum(rs) / len(rs) * 100, 2)}
                     for b, rs in bins.items()}
    R["overlap_band_cm"] = [z0 * 100, z1 * 100]
    R["azimuth"] = prof

    ann = {}
    for b in sorted(set(prof["skirt"]) & set(prof["hood"])):
        ann[b] = {"deg": round(b * 360.0 / BINS, 1),
                  "skirt_r_max_cm": prof["skirt"][b]["r_max_cm"],
                  "hood_r_max_cm": prof["hood"][b]["r_max_cm"],
                  "annulus_cm": round(prof["skirt"][b]["r_max_cm"] - prof["hood"][b]["r_max_cm"], 2)}
    R["annulus"] = ann
    if ann:
        a = [v["annulus_cm"] for v in ann.values()]
        R["summary"] = {"bins": len(a), "annulus_min_cm": min(a), "annulus_max_cm": max(a),
                        "annulus_mean_cm": round(sum(a) / len(a), 2)}
        L("ANNULUS %s" % (R["summary"],))
    # the height band where the two islands overlap, and their outer radii there
    for rec in rows:
        if rec["skirt"] and rec["hood"]:
            L("band %s  skirt r=%s  hood r=%s" % (rec["z_cm"], rec["skirt"]["r_cm"],
                                                  rec["hood"]["r_cm"]))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-900:])

with open(REPORT, "w") as fh:
    json.dump(R, fh, indent=1, default=str)
L("DONE errors=%d -> %s" % (len(R["errors"]), REPORT))
for e in R["errors"]:
    L("  ERROR " + e)
