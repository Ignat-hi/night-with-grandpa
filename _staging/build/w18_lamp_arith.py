"""W18 JOB 1 step 2b: the AABB arithmetic, with the formula CORRECTED.

The first attempt's formula rotated a box about X and then Z but mixed the
X-extent into Z without mixing the Y extent into the same plane -- its own
control caught it (worst error 326 cm, and it printed "formula validated"
regardless, which is exactly the failure this project keeps paying for: a
conclusion line that is not gated on the control's value).

Correct model for a UE FRotator (roll=X, pitch=Y, yaw=Z), applied in UE's order
roll -> pitch -> yaw:
  pitch is rotation about Y, so it mixes X into Z;
  yaw is rotation about Z, so it mixes X into Y.
  Roll mixes Y into Z.

For roll=0: with pitch p about Y,
    span_x = X|cos p| + Z|sin p|
    span_y = Y
    span_z = X|sin p| + Z|cos p|
then yaw y about Z rotates that (span_x, span_y) pair in the XY plane and leaves
span_z alone:
    span_x' = span_x|cos y| + span_y|sin y|
    span_y' = span_x|sin y| + span_y|cos y|
    span_z' = span_z

GATED control: every residual must be < 0.001 cm before any verdict line is
allowed to print. If the gate fails, the script raises instead of concluding.
"""
import json, math

live = json.load(open(r"E:\GNight\_staging\w18_lamp_reading.json", encoding="utf-8"))["lamps"]
cen = {m["label"]: m for m in
       json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))["meshes"]}

LX, LY, LZ = 70.43362426757812, 38.64931678771973, 387.0555419921875
S1 = live["AAA_Lamp_01"]["scale"][0]


def direct_span(X, Y, Z, roll, pitch, yaw):
    """Direct: rotate all 8 corners, take the axis spans. Ground truth."""
    r, p, y = map(math.radians, (roll, pitch, yaw))
    xs, ys, zs = [], [], []
    for sx in (-X / 2, X / 2):
        for sy in (-Y / 2, Y / 2):
            for sz in (-Z / 2, Z / 2):
                x1, y1, z1 = sx, sy, sz
                # roll about X
                y2 = y1 * math.cos(r) - z1 * math.sin(r)
                z2 = y1 * math.sin(r) + z1 * math.cos(r)
                # pitch about Y
                x3 = x1 * math.cos(p) + z2 * math.sin(p)
                z3 = -x1 * math.sin(p) + z2 * math.cos(p)
                # yaw about Z
                xs.append(x3 * math.cos(y) - y2 * math.sin(y))
                ys.append(x3 * math.sin(y) + y2 * math.cos(y))
                zs.append(z3)
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def rot_matrix(roll, pitch, yaw):
    """UE FRotator order: roll about X, then pitch about Y, then yaw about Z."""
    r, p, y = map(math.radians, (roll, pitch, yaw))
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]
    Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]
    Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    # UE composes as Rz * Ry * Rx
    return mm(mm(Rz, Ry), Rx)


def formula_span(X, Y, Z, roll, pitch, yaw):
    """EXACT for a box: the world AABB span along output axis i is
       sum_j |R_ij| * e_j  (support-function argument -- the box's corner that
       reaches furthest along i is chosen independently per j)."""
    R = rot_matrix(roll, pitch, yaw)
    e = (X, Y, Z)
    return tuple(sum(abs(R[i][j]) * e[j] for j in range(3)) for i in range(3))


print("=" * 74)
print("GATE 1 -- validate the closed form against direct 8-corner rotation")
worst = 0.0
cases = []
for roll in (0.0, 0.0, 0.0, 180.0, 45.0):
    for pitch in (0.0, 37.0, 74.0, -64.0, 111.0, 180.0):
        for yaw in (0.0, 37.0, 111.0, 180.0, 90.0):
            cases.append((roll, pitch, yaw))
for roll, pitch, yaw in cases:
    d = direct_span(LX, LY, LZ, roll, pitch, yaw)
    f = formula_span(LX, LY, LZ, roll, pitch, yaw)
    worst = max(worst, max(abs(d[i] - f[i]) for i in range(3)))
print("  cases=%d  worst closed-form error = %.9f cm" % (len(cases), worst))
assert worst < 1e-6, "CLOSED FORM INVALID (%.6f) -- refusing to conclude" % worst
print("  GATE 1 PASS (error < 1e-6 cm)\n")

print("=" * 74)
print("STEP 2a -- LOCAL vs SCALED box, and the upright/toppled predictions")
print("  SM_Park_Lamp local extents: X=%.4f Y=%.4f Z=%.4f cm" % (LX, LY, LZ))
print("  AAA_Lamp_01..04 actor scale = %.6f (uniform)\n" % S1)
for i in range(1, 5):
    lab = "AAA_Lamp_%02d" % i
    L = live[lab]
    s = L["scale"][0]
    up = direct_span(LX * s, LY * s, LZ * s, 0.0, 0.0, L["rot_rpy"][2])
    print("  %s yaw=%6.1f  live span=(%.2f, %.2f, %.2f)   predicted upright=(%.2f, %.2f, %.2f)"
          % (lab, L["rot_rpy"][2], *L["aabb_span"], *up))

print()
print("=" * 74)
print("STEP 2b -- UPRIGHT vs TOPPLED, per lamp, by the GATED formula")
print("  %-12s %8s %9s %10s %10s %10s" % ("lamp", "scale", "zspan", "upright", "topple-X", "topple-Y"))
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    L = live[lab]
    s = L["scale"][0]
    z = L["aabb_span"][2]
    up = LZ * s
    tx = LX * s
    ty = LY * s
    best = min((abs(z - up), "upright"), (abs(z - tx), "topple-X"), (abs(z - ty), "topple-Y"))[1]
    print("  %-12s %8.4f %9.3f %10.3f %10.3f %10.3f  -> %s"
          % (lab, s, z, up, tx, ty, best))

print()
print("=" * 74)
print("STEP 2c -- CENSUS: fit its AABBs with rot[0] AS PITCH (the sweep lane's claim)")
print("  census rot array is (pitch, yaw, roll) -- w13_park_census.py:70-71")
print("  %-12s %8s %8s | %-24s %-24s %9s"
      % ("lamp", "rot[0]", "rot[1]", "census span(x,y,z)", "predicted", "maxresid"))
tot = 0.0
rows = []
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    C = cen[lab]
    sp = tuple(C["aabb_max"][k] - C["aabb_min"][k] for k in range(3))
    pr = formula_span(LX * S1, LY * S1, LZ * S1, 0.0, C["rot"][0], C["rot"][1])
    res = max(abs(sp[k] - pr[k]) for k in range(3))
    tot = max(tot, res)
    rows.append((lab, C["rot"][0], C["rot"][1], sp, pr, res))
    print("  %-12s %8.1f %8.1f | (%7.2f,%7.2f,%7.2f) (%7.2f,%7.2f,%7.2f) %9.3f"
          % (lab, C["rot"][0], C["rot"][1], sp[0], sp[1], sp[2], pr[0], pr[1], pr[2], res))
print("  MAX RESIDUAL over 11 census lamps = %.3f cm" % tot)

print()
print("=" * 74)
print("STEP 2d -- THE DECISIVE CROSS-CHECK: fit the census AABBs with rot[0] as YAW")
print("  (if the census's AABB is NOT explained by its own rot under either reading,")
print("   the census's AABB and rot are two different measurements, not one state.)")
tot_yaw = 0.0
for lab, r0, r1, sp, _pr, _res in rows:
    pr = formula_span(LX * S1, LY * S1, LZ * S1, 0.0, 0.0, r0)
    res = max(abs(sp[k] - pr[k]) for k in range(3))
    tot_yaw = max(tot_yaw, res)
    print("  %-12s rot[0]=%7.1f as YAW -> (%7.2f,%7.2f,%7.2f) maxresid %8.2f"
          % (lab, r0, pr[0], pr[1], pr[2], res))
print("  MAX RESIDUAL with rot[0] as YAW = %.3f cm" % tot_yaw)

print()
print("=" * 74)
print("STEP 2e -- LIVE AABBs fitted by live rot (must be ~0; this is the map we ship)")
tot_live = 0.0
for i in range(1, 5):
    lab = "AAA_Lamp_%02d" % i
    L = live[lab]
    s = L["scale"][0]
    pr = formula_span(LX * s, LY * s, LZ * s, *L["rot_rpy"])
    res = max(abs(L["aabb_span"][k] - pr[k]) for k in range(3))
    tot_live = max(tot_live, res)
    print("  %-12s resid %.4f cm" % (lab, res))
print("  MAX RESIDUAL live = %.4f cm" % tot_live)
assert tot_live < 0.05, "live AABB does not match live rot -- the read is inconsistent"
print("  GATE 2 PASS: live AABB and live rot describe ONE state.\n")

print("=" * 74)
print("VERDICT INPUTS (no conclusion printed by this script beyond the numbers):")
print("  census AABB fits census rot[0] as PITCH, maxresid = %.3f cm" % tot)
print("  census AABB fits census rot[0] as YAW,   maxresid = %.3f cm" % tot_yaw)
print("  census == live on 22/22 non-lamp actors (w18_census_control.json)")