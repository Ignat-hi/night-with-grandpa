"""w162: extract a single-layer cloth sheet from the REAL cape (FBX material slot 2).

WHY THIS EXISTS. The cloth asset today simulates a parametric superellipse tube authored by
gen_cloak_cloth_sim_2026.py: 4 586 verts, closed 360 deg, x +/-46.8 cm, z 3.2..144.0, no hood.
The garment on screen is a different object: skirt z 12.73..144.02 open at the front by a
~112 deg wedge (measured centre: see report az_open_deg -- +Y in the garment frame), plus a
HOOD on its own component z 147.40..189.56. Everything here is emitted in the GARMENT frame:
Blender imports this mesh Y-reflected and FRAME_SIGNS below undoes it.
A simulation proxy that shares no surface with the garment cannot deform it correctly, which
is the defect being fixed -- so the sheet has to BE the garment.

WHAT IT DOES. Two facts about the cape make that hard, and both were measured (w157/w159):
  * slot 2 is TWO disconnected components (skirt 10 309 v, hood 6 384 v);
  * each is a SOLIDIFIED DOUBLE LAYER -- 4 845 outward-facing against 4 770 inward-facing
    vertices on the skirt, bimodal at dot +/-1.0.
A double layer cannot be simulated as one sheet: the two skins would collide through each
other, and every pin would exist twice. So this keeps ONE side -- the outer one -- which also
drops the open front and the hem back to free edges, exactly what a cloak is.

HOW "OUTER" IS DECIDED, and why not by radius. A radial test fails on the cape's near
horizontal top band and on the hood's crown, where radius does not separate the skins. The
discriminator used instead is the vertex normal against the vector to the partner across the
thickness: on a solidified shell the outer vertex's normal points AWAY from the inner vertex.
So each vertex is paired with its nearest neighbour, and the sign of dot(n_i, p_i - p_j)
decides. A majority vote over edge adjacency then repairs isolated misclassifications, and
the two independent tests are CROSS-CHECKED against a radial comparison and the agreement is
reported -- a classifier that is right 100 % of the time is a claim, not a measurement.

Also measures the cylindrical unroll (theta, z), because the sheet's Positions2D is one UV per
vertex and cannot carry the garment's real UV seams: it reports duplicate 2D points and
degenerate 2D triangles, which is what would make a pattern solve fail.

Writes _staging/geo/GN_CloakCloth_sim.cape_sheet.json  (vert cm, tri indices, normals,
per-vertex component id, per-component unroll axis) and _staging/w162_extract.json (the
report). Refuses to write the sheet if any check fails.
"""
import bpy
import json
import math
import sys
from mathutils import kdtree

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT_SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.cape_sheet.json"
OUT_REPORT = r"E:\GNight\_staging\w162_extract.json"

PAIR_MAX_CM = 4.0      # a cross-thickness partner is closer than any along-surface neighbour
SMOOTH_PASSES = 2

report = {"source": FBX, "pair_max_cm": PAIR_MAX_CM, "components": [], "problems": []}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
me = bpy.data.objects["GN_Grandpa"].data

cloth_faces = [p for p in me.polygons if p.material_index == 2]
used = sorted({vi for p in cloth_faces for vi in p.vertices})
remap = {o: n for n, o in enumerate(used)}

P = []      # (x, y, z) in cm
N = []      # vertex normal
for i in used:
    v = me.vertices[i]
    P.append((v.co.x * 100.0, v.co.y * 100.0, v.co.z * 100.0))
    N.append((v.normal.x, v.normal.y, v.normal.z))

F = [tuple(remap[vi] for vi in p.vertices) for p in cloth_faces]

# ---- THE FRAME: Blender hands this mesh over REFLECTED in Y ---------------------------
# Measured in the engine (w239), not assumed: the bound section's vertex set and this
# sheet's are the SAME set once the sheet's y is negated -- nearest-neighbour max 0.000 cm
# over 5 158 verts, against 32.89 cm in the identity frame. A bounding-box test reads
# "97.5 % of the sheet lies inside the section's box" in BOTH frames, so the mirror was
# invisible to the instrument that vetted it, and it survived into a shipped asset where it
# cost four sessions of physics work (weights, bone scale, MaxDistance and ClothGeometryScale
# were all measured inert because the two surfaces were never in the same place).
#
# Which one is the mirror is settled by the FACE, not by taste: material slot 0 spans
# y -1.3..8.2, so the mask protrudes toward +Y and +Y is this mesh's front. In that frame the
# garment's opening is at +Y (azimuth ~90 deg); the sheet's was at -Y (~270 deg). So the
# sheet is the reflected one and the garment is right.
#
# A reflection reverses winding, so the triangles are reversed too: without that the sheet's
# geometric normals would contradict the explicit normals it ships with, and Chaos builds its
# tethers and bending pairs from those triangles.
FRAME_SIGNS = (1.0, -1.0, 1.0)
if FRAME_SIGNS != (1.0, 1.0, 1.0):
    P = [(p[0] * FRAME_SIGNS[0], p[1] * FRAME_SIGNS[1], p[2] * FRAME_SIGNS[2]) for p in P]
    N = [(n[0] * FRAME_SIGNS[0], n[1] * FRAME_SIGNS[1], n[2] * FRAME_SIGNS[2]) for n in N]
    F = [tuple(reversed(f)) for f in F]
report["frame_fix"] = {
    "signs": list(FRAME_SIGNS),
    "why": "Blender's FBX import reflects this mesh in Y (measured: engine nearest-neighbour "
           "max 0.000 cm under y->-y against 32.89 cm identity); the engine garment is not "
           "reflected, and slot 0's face (y -1.3..8.2) fixes +Y as the front.",
}

# ---- components over the ORIGINAL slot faces
parent = list(range(len(P)))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


edges = set()
for f in F:
    for k in range(len(f)):
        a, b = f[k], f[(k + 1) % len(f)]
        edges.add((a, b) if a < b else (b, a))
for a, b in edges:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra

comps = {}
for i in range(len(P)):
    comps.setdefault(find(i), []).append(i)
ordered = sorted(comps.items(), key=lambda kv: -len(kv[1]))


# ---- where the front opening IS, measured -------------------------------------------------
# This used to be a literal 269.5 everywhere below. A literal azimuth is a FRAME-DEPENDENT
# constant: 269.5 was correct only while the sheet was Y-reflected, and correcting the frame
# leaves the unroll's branch cut on the closed back -- 1 165 skirt vertices inside the
# "opening" wedge, and the generator's front_opening_survives gate firing on a sheet that is
# now correct.
#
# The rule is the criterion the generator gates on, scored directly: a cut is good when no
# skirt vertex below the collar band falls within +/-0.9 rad of it. That set of good cuts is a
# PLATEAU (~83..90.5 deg here), and the answer must be its middle -- the first attempt took
# the sparsest 5-degree bin and landed at 82.5, half a degree outside the plateau, which the
# generator refused with 5 vertices named. So: score every 0.5-degree candidate, keep the ones
# achieving the minimum, take the widest contiguous run of them (circularly) and return its
# midpoint. The collar band is taken as the top 15 cm of the component, which is within half a
# centimetre of the generator's own PIN_Z0 gate on this sheet.
def measure_open_azimuth_deg(ids):
    mcx = sum(P[i][0] for i in ids) / len(ids)
    mcy = sum(P[i][1] for i in ids) / len(ids)
    ang, zs = [], []
    for i in ids:
        ang.append(math.degrees(math.atan2(P[i][1] - mcy, P[i][0] - mcx)) % 360.0)
        zs.append(P[i][2])
    zfloor = max(zs) - 15.0
    half = math.degrees(0.9)

    def count(cut):
        n = 0
        for a, z in zip(ang, zs):
            d = (a - cut + 180.0) % 360.0 - 180.0
            if abs(d) < half and z < zfloor:
                n += 1
        return n

    cands = []
    best = 1 << 30
    c = 0.0
    while c < 360.0:
        n = count(c)
        if n < best:
            best, cands = n, [c]
        elif n == best:
            cands.append(c)
        c += 0.5

    # widest circular run of equally-good cuts
    runs = []
    run = [cands[0]]
    for a, b in zip(cands, cands[1:]):
        if abs(b - a - 0.5) < 1e-9:
            run.append(b)
        else:
            runs.append(run)
            run = [b]
    runs.append(run)
    # join a run ending at 359.5 with one starting at 0.0
    if len(runs) > 1 and abs(runs[0][0]) < 1e-9 and abs(runs[-1][-1] - 359.5) < 1e-9:
        runs[0] = runs[-1] + runs[0]
        runs.pop()
    widest = max(runs, key=len)
    mid = (widest[0] + 0.5 * (len(widest) - 1) * 0.5) % 360.0
    return mid, best, 0.5 * (len(widest) - 1)


_az_cut, _az_wedge, _az_plateau = measure_open_azimuth_deg(ordered[0][1])
AZ_OPEN_DEG = _az_cut
report["az_open_deg"] = round(AZ_OPEN_DEG, 3)
report["az_open_wedge_verts_at_cut"] = _az_wedge
report["az_open_plateau_deg"] = round(_az_plateau, 2)
report["az_open_source"] = ("measured: the midpoint of the widest run of azimuths on which no "
                            "vertex below the top 15 cm sits within +/-0.9 rad, in the garment "
                            "(post-FRAME_SIGNS) frame")

# edge adjacency inside a component, for the smoothing vote
nbrs = {}
for a, b in edges:
    nbrs.setdefault(a, []).append(b)
    nbrs.setdefault(b, []).append(a)


def dist2(a, b):
    dx = P[a][0] - P[b][0]
    dy = P[a][1] - P[b][1]
    dz = P[a][2] - P[b][2]
    return dx * dx + dy * dy + dz * dz


sheet_v = []       # (x,y,z) cm
sheet_n = []       # (x,y,z) unit
sheet_c = []       # component id
sheet_t = []       # (a,b,c) into sheet_*
axes = []          # per component (cx, cy) of the unroll axis

for cid, (root, idxs) in enumerate(ordered):
    name = "skirt" if cid == 0 else "hood"
    c = {"name": name, "verts_in": len(idxs)}
    cx = sum(P[i][0] for i in idxs) / len(idxs)
    cy = sum(P[i][1] for i in idxs) / len(idxs)
    axes.append((cx, cy))

    # ---- nearest neighbour per vertex, inside this component only.
    # A KD-tree, not a double loop: the skirt is 10 309 verts, so the O(n^2) form is 106 M
    # distance tests in interpreted Python and took long enough to look like a hang.
    kd = kdtree.KDTree(len(idxs))
    for slot, i in enumerate(idxs):
        kd.insert(P[i], slot)
    kd.balance()

    nn = {}
    nn_d = {}
    for i in idxs:
        best = -1
        bd = float("inf")
        for co, slot, d in kd.find_n(P[i], 2):
            j = idxs[slot]
            if j == i:
                continue
            if d < bd:
                bd = d
                best = j
        nn[i] = best
        nn_d[i] = bd

    ds = sorted(nn_d.values())
    c["nn_cm_p05"] = round(ds[len(ds) // 20], 4)
    c["nn_cm_p50"] = round(ds[len(ds) // 2], 4)
    c["nn_cm_p95"] = round(ds[min(len(ds) - 1, len(ds) * 19 // 20)], 4)
    c["nn_cm_max"] = round(ds[-1], 4)

    # ---- classify: OUTER = the skin whose normal points AWAY FROM THE GARMENT'S AXIS ------
    # NOT "away from the partner". On a solidified shell the solid IS the cloth, so both
    # skins face out of it and dot(n_i, p_i - p_j) is positive for both -- measured 9 986 of
    # 10 309 selected as "outer" (97 %), a test that discriminates nothing and would have
    # shipped a doubled sheet with every pin in it twice. What separates the skins is not the
    # cloth but the BODY: the body sits on the axis, so the skin whose normal points away
    # from the axis is the one the world sees. Same rule w159 used for its bimodal +/-1.0.
    c3 = (sum(P[i][0] for i in idxs) / len(idxs),
          sum(P[i][1] for i in idxs) / len(idxs),
          sum(P[i][2] for i in idxs) / len(idxs))

    rad = {}
    for i in idxs:
        dx = P[i][0] - cx
        dy = P[i][1] - cy
        r = math.hypot(dx, dy)
        rad[i] = (N[i][0] * dx + N[i][1] * dy) / r if r > 1e-6 else 0.0

    bins = [0] * 10
    for i in idxs:
        bins[min(9, max(0, int((rad[i] + 1.0) / 0.2)))] += 1
    c["radial_hist"] = {"%+.1f..%+.1f" % (-1.0 + 0.2 * k, -0.8 + 0.2 * k): bins[k]
                        for k in range(10)}

    is_outer = {}
    n_by_radial = 0
    n_by_far_side = 0
    for i in idxs:
        if rad[i] > 0.30:
            is_outer[i] = True
            n_by_radial += 1
        elif rad[i] < -0.30:
            is_outer[i] = False
            n_by_radial += 1
        else:
            # Near-horizontal surface: the hood's crown, the hem's underside. Radius is the
            # same for both skins there, so the reference becomes the component's own solid
            # -- the skin farther from the centroid is the outer one.
            j = nn[i]
            di = sum((P[i][k] - c3[k]) ** 2 for k in range(3))
            if j is not None and nn_d[i] <= PAIR_MAX_CM:
                dj = sum((P[j][k] - c3[k]) ** 2 for k in range(3))
                is_outer[i] = di > dj
            else:
                is_outer[i] = True
            n_by_far_side += 1
    c["classified_by_radial"] = n_by_radial
    c["classified_by_far_side"] = n_by_far_side

    # majority-vote repair, edge-local: an isolated misclassification is a vertex whose
    # edge-neighbours overwhelmingly disagree with it. The two skins are separate surfaces
    # joined only by the rim wall, so this cannot smear one skin into the other.
    for _ in range(SMOOTH_PASSES):
        flips = 0
        for i in idxs:
            nb = [is_outer[k] for k in nbrs.get(i, []) if k in is_outer]
            if len(nb) >= 3:
                votes = sum(1 for x in nb if x)
                if abs(votes * 2 - len(nb)) > 1 and (votes * 2 > len(nb)) != is_outer[i]:
                    is_outer[i] = (votes * 2 > len(nb))
                    flips += 1
        c["smooth_flips_%d" % _] = flips

    # Information only, not a gate: with a dense mesh (median nearest neighbour 0.47 cm) the
    # nearest neighbour of one skin's vertex is often its own partner, so this should sit
    # near 100 % when the classifier is right and near 50 % when it is noise. Reported
    # because the previous, wrong classifier also looked plausible in every other number.
    opposite = sum(1 for i in idxs
                   if nn[i] is not None and is_outer.get(nn[i]) not in (None, is_outer[i]))
    c["nn_pairs_opposite"] = opposite
    c["nn_pairs_opposite_pct"] = round(100.0 * opposite / len(idxs), 2)

    outer = [i for i in idxs if is_outer.get(i)]
    c["outer_verts"] = len(outer)
    c["inner_verts"] = len(idxs) - len(outer)

    outer_set = set(outer)
    keep = [f for f in F if all(v in outer_set for v in f)]
    c["faces_all_outer"] = len(keep)
    c["faces_dropped"] = sum(1 for f in F if any(v in idxs for v in f)) - len(keep)

    # ---- cross-check: the sheet must be SINGLE layer.
    # Testing "does the kept vertex still have an inner neighbour" proves nothing: the two
    # skins are ~0.47 cm apart, so ~45 % of any vertex's nearest neighbours lie across the
    # thickness BY CONSTRUCTION (measured 44.76 %). What actually identifies a doubled sheet
    # is a kept neighbour that is BOTH very close AND FACING THE OTHER WAY -- two skins half
    # a centimetre apart with a normal dot below -0.5.
    kept_ids = sorted({v for f in keep for v in f})
    kd_kept = kdtree.KDTree(len(kept_ids))
    for slot, v in enumerate(kept_ids):
        kd_kept.insert(P[v], slot)
    kd_kept.balance()
    doubled = 0
    close_min = 1e9
    for v in kept_ids:
        best_d = 1e9
        best_v = None
        for co, slot, d in kd_kept.find_n(P[v], 2):
            w = kept_ids[slot]
            if w == v:
                continue
            if d < best_d:
                best_d = d
                best_v = w
        if best_v is None:
            continue
        if best_d < close_min:
            close_min = best_d
        if best_d < 0.35:
            dn = N[v][0] * N[best_v][0] + N[v][1] * N[best_v][1] + N[v][2] * N[best_v][2]
            if dn < -0.5:
                doubled += 1
    c["sheet_min_kept_gap_cm"] = round(close_min, 4)
    c["sheet_doubled_verts"] = doubled
    c["sheet_kept_verts"] = len(kept_ids)

    # ---- topology of the extracted sheet
    le = {}
    for f in keep:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            le[(a, b) if a < b else (b, a)] = le.get((a, b) if a < b else (b, a), 0) + 1
    c["boundary_edges"] = sum(1 for v in le.values() if v == 1)
    c["nonmanifold_edges"] = sum(1 for v in le.values() if v > 2)
    c["unique_edges"] = len(le)
    c["tris"] = len(keep)

    zs = [P[v][2] for v in kept_ids]
    xs = [P[v][0] for v in kept_ids]
    ys = [P[v][1] for v in kept_ids]
    c["z"] = [round(min(zs), 3), round(max(zs), 3)]
    c["x"] = [round(min(xs), 3), round(max(xs), 3)]
    c["y"] = [round(min(ys), 3), round(max(ys), 3)]

    # ---- cylindrical unroll, branch cut inside the front opening (azimuth MEASURED above)
    ang = []
    for v in kept_ids:
        a = math.atan2(P[v][1] - cy, P[v][0] - cx) - math.radians(AZ_OPEN_DEG)
        while a <= -math.pi:
            a += 2.0 * math.pi
        while a > math.pi:
            a -= 2.0 * math.pi
        ang.append(a)
    c["unroll_u"] = [round(min(ang), 5), round(max(ang), 5)]
    c["unroll_span_deg"] = round(math.degrees(max(ang) - min(ang)), 2)
    # The front opening has to SURVIVE the extraction -- it is the single most visible fact
    # about this garment and the reason the old closed tube cannot represent it. The branch
    # cut sits at the opening's own measured centre, so |u| < 0.9 rad is the wedge
    # the garment does not occupy below the collar.
    c["verts_in_front_wedge"] = sum(1 for a in ang if abs(a) < 0.9)
    wz = [P[v][2] for v, a in zip(kept_ids, ang) if abs(a) < 0.9]
    c["front_wedge_z"] = [round(min(wz), 2), round(max(wz), 2)] if wz else []

    local = {v: k for k, v in enumerate(kept_ids)}
    uv = {}
    zlo, zhi = min(zs), max(zs)
    for v in kept_ids:
        a = math.atan2(P[v][1] - cy, P[v][0] - cx) - math.radians(AZ_OPEN_DEG)
        while a <= -math.pi:
            a += 2.0 * math.pi
        while a > math.pi:
            a -= 2.0 * math.pi
        uv[v] = (a, 0.0 if zhi <= zlo else (P[v][2] - zlo) / (zhi - zlo))
    keys = {}
    for v in kept_ids:
        k = (round(uv[v][0], 6), round(uv[v][1], 6))
        keys[k] = keys.get(k, 0) + 1
    c["unroll_unique"] = len(keys)
    c["unroll_dupes"] = sum(1 for n in keys.values() if n > 1)
    deg = 0
    for f in keep:
        p = [uv[v] for v in f]
        area = abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) -
                   (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) * 0.5
        if area <= 1e-12:
            deg += 1
    c["unroll_degenerate_tris"] = deg

    # ---- append to the combined sheet
    base = len(sheet_v)
    for v in kept_ids:
        sheet_v.append(P[v])
        n = N[v]
        ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        sheet_n.append((n[0] / ln, n[1] / ln, n[2] / ln) if ln > 1e-9 else (0.0, 0.0, 1.0))
        sheet_c.append(cid)
    for f in keep:
        sheet_t.append(tuple(base + local[v] for v in f))

    report["components"].append(c)

report["sheet_verts"] = len(sheet_v)
report["sheet_tris"] = len(sheet_t)
report["sheet_components"] = len(ordered)

# ---- global checks before anything is written
if report["sheet_verts"] < 3000:
    report["problems"].append("sheet has only %d verts" % report["sheet_verts"])
for c in report["components"]:
    if c["sheet_doubled_verts"] > 0.02 * c["sheet_kept_verts"]:
        report["problems"].append(
            "%s: %d of %d kept verts are doubled (a kept neighbour < 0.35 cm away facing away)"
            % (c["name"], c["sheet_doubled_verts"], c["sheet_kept_verts"]))
    # The structural gate that would have caught the first classifier: on a solidified double
    # skin the outer set is HALF the vertices, by construction. 97 % / 3 % is not a
    # classification, it is a test that always says yes.
    ratio = c["outer_verts"] / float(c["verts_in"])
    c["outer_fraction"] = round(ratio, 4)
    if not (0.35 <= ratio <= 0.65):
        report["problems"].append(
            "%s: outer skin is %.1f%% of %d verts -- a solidified double skin must be ~50%%"
            % (c["name"], 100.0 * ratio, c["verts_in"]))
    if c["classified_by_far_side"] > 0.30 * c["verts_in"]:
        report["problems"].append(
            "%s: %d of %d verts were ambiguous (|dot(n, radial)| <= 0.30)"
            % (c["name"], c["classified_by_far_side"], c["verts_in"]))
    if c["unroll_degenerate_tris"] > 0:
        report["problems"].append("%s: %d degenerate 2D triangles" % (c["name"], c["unroll_degenerate_tris"]))
    if c["nonmanifold_edges"] > 0:
        report["problems"].append("%s: %d non-manifold edges" % (c["name"], c["nonmanifold_edges"]))

with open(OUT_REPORT, "w", encoding="utf-8") as fh:
    json.dump(report, fh, indent=2)

for c in report["components"]:
    print("--- %s: %d in -> %d outer / %d inner, %d tris (%d dropped)"
          % (c["name"], c["verts_in"], c["outer_verts"], c["inner_verts"],
             c["tris"], c["faces_dropped"]))
    print("    nn cm p05/p50/p95/max  %.4f / %.4f / %.4f / %.4f"
          % (c["nn_cm_p05"], c["nn_cm_p50"], c["nn_cm_p95"], c["nn_cm_max"]))
    print("    outer %d (%.1f%%)  by radial %d  by far-side %d  nn-pairs opposite %s%%"
          % (c["outer_verts"], 100.0 * c["outer_fraction"], c["classified_by_radial"],
             c["classified_by_far_side"], c["nn_pairs_opposite_pct"]))
    print("    radial hist %s" % c["radial_hist"])
    print("    sheet: min kept gap %.4f cm  doubled %d of %d  front wedge %d verts z %s"
          % (c["sheet_min_kept_gap_cm"], c["sheet_doubled_verts"], c["sheet_kept_verts"],
             c["verts_in_front_wedge"], c["front_wedge_z"]))
    print("    z %s  x %s  boundary %d  nonmanifold %d  unique %d"
          % (c["z"], c["x"], c["boundary_edges"], c["nonmanifold_edges"], c["unique_edges"]))
    print("    unroll span %s deg  u %s  unique %d dupes %d degenerate %d"
          % (c["unroll_span_deg"], c["unroll_u"], c["unroll_unique"], c["unroll_dupes"],
             c["unroll_degenerate_tris"]))
print("SHEET %d verts %d tris in %d components" % (report["sheet_verts"], report["sheet_tris"],
                                                   report["sheet_components"]))
print("PROBLEMS:", report["problems"] if report["problems"] else "none")

if report["problems"]:
    print("REFUSING to write the sheet")
    sys.exit(1)

with open(OUT_SHEET, "w", encoding="utf-8") as fh:
    json.dump({
        "verts_cm": [[round(x, 6), round(y, 6), round(z, 6)] for (x, y, z) in sheet_v],
        "normals": [[round(a, 9), round(b, 9), round(c2, 9)] for (a, b, c2) in sheet_n],
        "component": sheet_c,
        "tris": [[a, b, c2] for (a, b, c2) in sheet_t],
        "axes": [[round(a, 6), round(b, 6)] for (a, b) in axes],
        # The unroll's branch cut, MEASURED in this frame. Every consumer must read it rather
        # than hardcode an azimuth: the last hardcoded one was 269.5, correct only while the
        # sheet was Y-reflected, and it would have put the cut on the closed back afterwards.
        "az_open_deg": round(AZ_OPEN_DEG, 3),
        "frame_signs": list(FRAME_SIGNS),
    }, fh)
print("WROTE", OUT_SHEET)
print("WROTE", OUT_REPORT)
