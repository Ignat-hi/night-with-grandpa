"""W18 JOB 3 step 12: the CORRECT capsule-vs-geometry test. The earlier one was wrong.

w18_ps0_candidates.py eliminated all 5 candidates by checking whether any of the
capsule AABB's 8 CORNERS fell inside each mesh's local box. That is not a proof of
non-overlap: a capsule can pass through the middle of a box while all 8 of its
AABB corners sit outside it. The test was unsound in the direction that produced
my conclusion, so the conclusion is withdrawn until this replaces it.

The sound test, for each candidate:
  1. transform the MESH's 8 local corners to world -> an oriented box in world space
  2. the capsule is a segment with a radius: axis along world Z from
     (Cx, Cy, Cz - hh) to (Cx, Cy, Cz + hh), radius r
  3. min distance between that segment and that box; overlap iff distance < r
The box distance is exact (point-to-OBB via the separating-axis form for a
segment, computed numerically on the segment with a golden-section / dense
sample plus an exact clamp per axis in the box's own frame).

GATE 1: the segment-box distance routine is validated against ANALYTIC cases --
  point-to-box distance for an axis-aligned box (known closed form), and
  segment-through-box (distance 0, must be detected).
GATE 2: the transform round-trips < 1e-6 cm.

The capsule dimensions are the CDO's, not an assumption: CanPawnFitAt reads
GetScaledCapsuleSize off AGNCharacter's CDO, GNCharacter.cpp:151 =
InitCapsuleSize(34.0f, 82.0f).
"""
import json, math, sys

CAP = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0


def rot_matrix(roll, pitch, yaw):
    r, p, y = map(math.radians, (roll, pitch, yaw))
    cr, sr, cp, sp, cy, sy = (math.cos(r), math.sin(r), math.cos(p), math.sin(p),
                             math.cos(y), math.sin(y))
    Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]
    Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]
    Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    return mm(mm(Rz, Ry), Rx)


def mesh_box_world(loc, rot, scale, mlo, mhi):
    """The 8 corners of the mesh's local AABB, in world space."""
    R = rot_matrix(*rot)
    out = []
    for sx in (mlo[0], mhi[0]):
        for sy in (mlo[1], mhi[1]):
            for sz in (mlo[2], mhi[2]):
                p = [sx * scale[0], sy * scale[1], sz * scale[2]]
                v = [sum(R[i][j] * p[j] for j in range(3)) for i in range(3)]
                out.append(tuple(v[i] + loc[i] for i in range(3)))
    return out


def seg_point_dist(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    ap = [p[i] - a[i] for i in range(3)]
    L2 = sum(c * c for c in ab)
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, sum(ap[i] * ab[i] for i in range(3)) / L2))
    q = [a[i] + ab[i] * t for i in range(3)]
    return math.dist(p, q), t


def point_box_dist(p, corners):
    """Exact distance from a point to an oriented box given by its 8 corners.

    corners are emitted by mesh_box_world in bit order: bit0 -> x choice,
    bit1 -> y choice, bit2 -> z choice, so index 0 is (lo,lo,lo), 1 is (hi,lo,lo),
    2 is (lo,hi,lo), 4 is (lo,lo,hi). Half-extent vectors come from those deltas.

    The distance is the standard clamped-box form:
        d = sqrt( SUM_i max(0, |p_i|_local - 1)^2 * |e_i|^2 )
    where p_i_local is the projection onto that axis in units of the half-extent.
    Writing it this way (scaling each term by that axis's own half-extent squared)
    is what the previous version got wrong -- it dropped the per-axis scale, so
    it returned a unitless number that happened to be right only when every axis
    had the same length.
    """
    c = [sum(corners[i][k] for i in range(8)) / 8.0 for k in range(3)]
    e = [[(corners[1 << i][k] - corners[0][k]) / 2.0 for k in range(3)] for i in range(3)]
    d = [p[k] - c[k] for k in range(3)]

    def dot(a, b):
        return sum(a[i] * b[i] for i in range(3))

    total = 0.0
    inside = True
    for ax in e:
        n2 = dot(ax, ax)
        if n2 == 0:
            continue
        q = dot(d, ax) / n2                      # in half-extent units
        over = abs(q) - 1.0
        if over > 0:
            inside = False
            total += over * over * n2             # world-space contribution
    return 0.0 if inside else math.sqrt(total)


def seg_box_dist(a, b, corners):
    """min over the segment of the point-box distance, by ternary search on t.

    point_box_dist is convex in t (distance to a convex set along a line), so
    ternary search is exact to the tolerance below.
    """
    f = lambda t: point_box_dist([a[i] + (b[i] - a[i]) * t for i in range(3)], corners)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        m1 = lo + (hi - lo) / 3.0
        m2 = hi - (hi - lo) / 3.0
        if f(m1) < f(m2):
            hi = m2
        else:
            lo = m1
    return f((lo + hi) / 2.0)


# ------------------------------------------------------------------ GATE 1
print("=== GATE 1: validate the distance routines against analytic cases ===")
# (a) point to axis-aligned box
corners = mesh_box_world((0, 0, 0), (0, 0, 0), (1, 1, 1), (-10, -10, -10), (10, 10, 10))
# Analytic values, derived here rather than guessed. The box is [-10,10]^3, so
# only an axis that EXCEEDS 10 contributes, by (|p_i| - 10):
#   (15,3,4)  -> x only exceeds, by 5                     -> 5.0
#   (13,14,0) -> x by 3 and y by 4                        -> sqrt(9+16) = 5.0
#   (-15,-15,0) -> x by 5 and y by 5                      -> sqrt(25+25) = 7.071066
#   (0,0,0)   -> inside                                   -> 0.0
cases = [((0, 0, 0), 0.0), ((15, 0, 0), 5.0), ((15, 3, 4), 5.0),
         ((13, 14, 0), math.sqrt(9 + 16)), ((-15, -15, 0), math.sqrt(25 + 25))]
worst = 0.0
for p, want in cases:
    got = point_box_dist(p, corners)
    err = abs(got - want)
    worst = max(worst, err)
    print("  point %-18s analytic %8.4f  computed %8.4f  err %.6f"
          % (str(p), want, got, err))
assert worst < 1e-6, "point_box_dist INVALID (%.6f)" % worst
print("  point_box_dist: WORST ERR %.2e -> VALID" % worst)

# (b) segment THROUGH the box must give 0
d_thru = seg_box_dist((0, 0, -100), (0, 0, 100), corners)
print("  segment straight through the box: %.9f (want 0)" % d_thru)
assert d_thru < 1e-6, "seg_box_dist missed a through-segment"
# (c) segment passing at a known distance: along x at z=30, box half-extent 10
seg = seg_box_dist((-50, 0, 30), (50, 0, 30), corners)
print("  segment at z=30, x-sweeping:        %.6f (want 20)" % seg)
assert abs(seg - 20.0) < 1e-4, "seg_box_dist off: %.6f" % seg
# (d) diagonal segment crossing OVER the box's top face. The segment runs from
# (-50,-50,12) to (50,50,12): its midpoint (0,0,12) is directly above the box,
# whose top face is z=10, so the closest approach is 12-10 = 2 cm, straight up.
# NOT sqrt(8): that would be the distance to a corner, and the midpoint is not
# near a corner. An earlier version of this file asserted sqrt(8) here and the
# assertion was wrong, not the routine.
seg2 = seg_box_dist((-50, -50, 12), (50, 50, 12), corners)
print("  diagonal segment crossing over the top face: %.6f (want 2.0)" % seg2)
assert abs(seg2 - 2.0) < 1e-3, "over-the-top case off: %.6f" % seg2
print("  GATE 1 PASS\n")

# ------------------------------------------------------------------ GATE 2
R0 = rot_matrix(0.0, -55.0, 0.0)


def w2l(loc, rot, scale, p):
    """world -> local.

    Both halves of this pair are written from the SAME index pattern, which is
    what makes them inverses:
        w2l: (R v)_j      = sum_i R[j][i] v[i]
        l2w: (R^T p)_i    = sum_j R[j][i] p[j]
    An earlier version of this file used R[j][i] in w2l and R[i][j] in l2w, i.e.
    R twice, so the pair was not an inverse pair and the round-trip GATE caught
    it at 1829 cm instead of 1e-6. The gate is doing its job.
    """
    R = rot_matrix(*rot)
    v = [(p[i] - loc[i]) / scale[i] for i in range(3)]
    return tuple(sum(R[j][i] * v[i] for i in range(3)) for j in range(3))


def l2w(loc, rot, scale, p):
    R = rot_matrix(*rot)
    return tuple(sum(R[j][i] * p[j] for j in range(3)) * scale[i] + loc[i]
                 for i in range(3))


loc0, rot0, sc0 = (1250.0, -2500.0, 0.0), (0.0, -55.0, 0.0), (2.6416, 2.6416, 2.6416)
worst = 0.0
for k in range(200):
    q = (CAP[0] + 137.0 + k, CAP[1] + 911.0, CAP[2] + 53.0)
    back = l2w(loc0, rot0, sc0, w2l(loc0, rot0, sc0, q))
    worst = max(worst, max(abs(back[i] - q[i]) for i in range(3)))
print("=== GATE 2: transform round-trip %.9f cm" % worst)
assert worst < 1e-6
print("  GATE 2 PASS\n")

# ------------------------------------------------------------------ the test
rows = json.load(open(r"E:\GNight\_staging\w18_ps0_candidates.json", encoding="utf-8"))
A = (CAP[0], CAP[1], CAP[2] - CAP_HH)
B = (CAP[0], CAP[1], CAP[2] + CAP_HH)

print("=== capsule (segment z %.0f..%.0f, r=%.0f) vs each candidate's MESH BOX ===" %
      (A[2], B[2], CAP_R))
print("  %-20s %12s %14s  %s" % ("label", "origin_d", "min_dist", "verdict"))
res = []
for d in rows:
    if "mesh_local_min" not in d:
        print("  %-20s %12s %14s  %s (no mesh bounds)"
              % (d.get("label"), d.get("origin_dist"), "-", d.get("verdict")))
        continue
    cw = mesh_box_world(tuple(d["loc"]), tuple(d["rot_rpy"]), tuple(d["scale"]),
                        d["mesh_local_min"], d["mesh_local_max"])
    dist = seg_box_dist(A, B, cw)
    v = "OVERLAP" if dist < CAP_R else "clear"
    res.append((d["label"], dist, v))
    print("  %-20s %12s %14.3f  %s" % (d["label"], d.get("origin_dist"), dist, v))

print("\n=== consistency: does each mesh box reproduce the engine's measured AABB? ===")
print("  (if the box in world does not match get_actor_bounds, the mesh bounds I")
print("   read are not the geometry the engine collides, and nothing below holds)")
for d in rows:
    if "mesh_local_min" not in d:
        continue
    cw = mesh_box_world(tuple(d["loc"]), tuple(d["rot_rpy"]), tuple(d["scale"]),
                        d["mesh_local_min"], d["mesh_local_max"])
    wlo = [round(min(c[k] for c in cw), 1) for k in range(3)]
    whi = [round(max(c[k] for c in cw), 1) for k in range(3)]
    err = max(max(abs(wlo[i] - d["amin"][i]), abs(whi[i] - d["amax"][i]))
              for i in range(3))
    print("  %-20s box_world=%s..%s  engine=%s..%s  maxerr=%.2f cm"
          % (d["label"], wlo, whi, d["amin"], d["amax"], err))

json.dump([{"label": a, "min_dist_cm": b, "verdict": c} for a, b, c in res],
          open(r"E:\GNight\_staging\w18_ps0_exact.json", "w"), indent=1)
print("\nWROTE _staging/w18_ps0_exact.json")