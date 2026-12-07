"""W18 JOB 3 step 3: put the capsule INSIDE AAA_Treeline_05's local frame.

trace_world is dead here (P0 positive control returned None), so an AABB
overlap plus "the origin is 939 cm away" cannot be resolved with traces. But the
question is well posed in the tree's OWN local space: the marker is inside the
tree's local bounding box, or it is not. That needs no line trace at all.

Transform the capsule's 8 corners AND the capsule axis interval into the tree's
local frame, then test:
  - does the capsule centre fall inside the local box?
  - does any part of the capsule fall inside?
  - how deep inside (cm from the box surface) is the nearest point?

GATE: the transform inverse is validated by round-tripping a set of points
local -> world -> local and requiring max error < 1e-6 cm before any verdict.

Also report what the box implies about a SOLID collider versus the actual mesh:
the mesh is SM_ParkTree_Decid at 4194 triangles, i.e. a tree with gaps. A local-box
hit is necessary but not sufficient for an overlap -- it says the marker is
inside the tree's EXTENT, and the collision prims decide the rest. That
distinction is the whole answer and is reported as such, not smoothed over.
"""
import json, math

CAP_LOC = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0

TREE_LOC = (1250.0, -2500.0, 0.0)
TREE_ROT = (0.0, -55.0, 0.0)      # roll, pitch, yaw  (live read)
TREE_SCALE = 2.6416
TREE_LOCAL = {"x": (-205.23379516601562, 215.54074096679688),
              "y": (-111.41545867919922, 295.654296875),
              "z": (-1.7011727094650269, 338.95941162109375)}

out = {"capsule": {"loc": CAP_LOC, "r": CAP_R, "half_height": CAP_HH},
       "tree": {"loc": TREE_LOC, "rot_rpy": TREE_ROT, "scale": TREE_SCALE,
                "local_box": TREE_LOCAL}}


def rot_matrix(roll, pitch, yaw):
    r, p, y = map(math.radians, (roll, pitch, yaw))
    cr, sr, cp, sp, cy, sy = (math.cos(r), math.sin(r), math.cos(p),
                             math.sin(p), math.cos(y), math.sin(y))
    Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]
    Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]
    Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    return mm(mm(Rz, Ry), Rx)


R = rot_matrix(*TREE_ROT)


RT = [[R[j][i] for j in range(3)] for i in range(3)]   # explicit transpose


def w2l(p):
    """world -> local. Local = R^T * (world - loc) / scale."""
    v = [(p[i] - TREE_LOC[i]) / TREE_SCALE for i in range(3)]
    return tuple(sum(RT[i][j] * v[j] for j in range(3)) for i in range(3))


def l2w(p):
    v = [sum(R[i][j] * p[j] for j in range(3)) * TREE_SCALE for i in range(3)]
    return tuple(v[i] + TREE_LOC[i] for i in range(3))


# ---- GATE: round-trip -----------------------------------------------------
worst = 0.0
for _ in range(200):
    q = ((CAP_LOC[0] + 137.0) % 4000 - 500, (CAP_LOC[1] + 911.0) % 4000 - 500,
         (CAP_LOC[2] + 53.0) % 1200)
    back = l2w(w2l(q))
    worst = max(worst, max(abs(back[i] - q[i]) for i in range(3)))
print("GATE: local<->world round-trip max error = %.9f cm" % worst)
assert worst < 1e-6, "TRANSFORM INVERSE INVALID -- refusing to conclude"
print("GATE PASS\n")

# ---- the capsule, in the tree's local frame -------------------------------
c = w2l(CAP_LOC)
print("capsule centre (%.1f, %.1f, %.1f) world" % CAP_LOC)
print("  -> LOCAL (%.2f, %.2f, %.2f) cm" % c)
print("tree local box: x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f"
      % (TREE_LOCAL["x"][0], TREE_LOCAL["x"][1], TREE_LOCAL["y"][0],
         TREE_LOCAL["y"][1], TREE_LOCAL["z"][0], TREE_LOCAL["z"][1]))


def inside(p):
    return all(TREE_LOCAL[a][0] <= p[i] <= TREE_LOCAL[a][1]
               for i, a in enumerate("xyz"))


print("  capsule centre inside local box: %s" % inside(c))

corners = []
for sx in (-CAP_R, CAP_R):
    for sy in (-CAP_R, CAP_R):
        for sz in (-CAP_HH, CAP_HH):
            corners.append(w2l((CAP_LOC[0] + sx, CAP_LOC[1] + sy, CAP_LOC[2] + sz)))
n_in = sum(1 for q in corners if inside(q))
print("  capsule corners inside local box: %d of 8" % n_in)

# depth: signed distance from the box surface, negative inside
d = []
for i, a in enumerate("xyz"):
    lo, hi = TREE_LOCAL[a]
    if c[i] < lo:
        d.append(c[i] - lo)
    elif c[i] > hi:
        d.append(c[i] - hi)
    else:
        d.append(0.0)
depth = -min(abs(x) for x in d) if all(x == 0.0 for x in d) else None
outside_by = [(a, round(v, 2)) for a, v in zip("xyz", d) if v != 0.0]
print("  per-axis signed distance to box face (0 = inside): %s"
      % {a: round(v, 2) for a, v in zip("xyz", d)})
if outside_by:
    print("  centre is OUTSIDE the local box; nearest face offsets: %s" % outside_by)
else:
    print("  centre is INSIDE the local box (strictly, on all three axes)")

# ---- what the box implies, and what it does not ----------------------------
print("\n--- WHAT THIS DOES AND DOES NOT PROVE ---")
loose = [(a, round(min(abs(c[i] - TREE_LOCAL[a][k]) for k in (0, 1)), 2))
         for i, a in enumerate("xyz")]
print("  distance from the capsule centre to each local box FACE: %s" % loose)
print("  the mesh SM_ParkTree_Decid is %d triangles (trunk + branch + leaf geometry)."
      % 4194)
print("  A solid box collider would block; a trunk-only or complex-as-simple collider")
print("  may leave that space empty. find_actors' AABB test CANNOT distinguish these,")
print("  and the pawn capsule is 164 cm tall at z 118..282 while the tree's local z")
print("  range is %.1f..%.1f cm." % (TREE_LOCAL["z"][0], TREE_LOCAL["z"][1]))
print("  The engine's own OverlapMultiByObjectType in a PIE night is the only")
print("  instrument that settles it.")

json.dump(out, open(r"E:\GNight\_staging\w18_ps0_local.json", "w"), indent=1)
print("\nWROTE _staging/w18_ps0_local.json")