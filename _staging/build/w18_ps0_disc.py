"""W18 JOB 3 step 7: is find_actors' `bounds` an AABB test or a COLLISION query?

The engine reproduces pawn_fits=0 (w18_ps0_night.log:6458). My static analysis
says nothing blocks the marker. find_actors(capsule AABB) returns exactly one
actor, AAA_Treeline_05, whose AABB contains the capsule AABB -- but whose MESH
the capsule does not touch, because a rotated box's AABB contains points the box
does not.

Two readings of `bounds`:
  A) AABB overlap against the actor's world bounds -> my elimination is valid and
     the blocker is something find_actors does not return.
  B) a real collision/shape query -> Treeline_05's COLLISION reaches the marker
     and my local-frame math is wrong.

DISCRIMINATOR: probe two boxes that are both inside Treeline_05's AABB.
  INSIDE-MESH  a point at the tree's own origin (its trunk base) -- must be a hit
               under either reading.
  OUTSIDE-MESH a point in the AABB but 218 cm BELOW the mesh's local box, i.e.
               exactly where the marker computes to.
A hit under reading (A) and a miss under (B) separates them cleanly.

Also: W17's C2 control and this pass both use the same tool, so a positive and a
negative control bracket every number.
"""
import json, math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
R, HH = 34.0, 82.0
TREE_LOC, TREE_ROT, TREE_SCALE = (1250.0, -2500.0, 0.0), (0.0, -55.0, 0.0), 2.6416

m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


assert rv(m.call(SCENE, "get_current_level", {})) == MAP
print("MAP ASSERT A PASS:", MAP)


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


Rmat = rot_matrix(*TREE_ROT)
RT = [[Rmat[j][i] for j in range(3)] for i in range(3)]


def l2w(p):
    v = [sum(Rmat[i][j] * p[j] for j in range(3)) * TREE_SCALE for i in range(3)]
    return tuple(v[i] + TREE_LOC[i] for i in range(3))


def probe(p, label, pad=0.0):
    b = {"min": {"x": p[0] - R - pad, "y": p[1] - R - pad, "z": p[2] - HH - pad},
         "max": {"x": p[0] + R + pad, "y": p[1] + R + pad, "z": p[2] + HH + pad}}
    hits = rv(m.call(SCENE, "find_actors",
                     {"bounds": b, "collision_channels": ["ObjectTypeQuery1"],
                      "name": "", "tag": ""})) or []
    labs = []
    for h in hits:
        ref = h["refPath"] if isinstance(h, dict) else h
        labs.append(rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}})))
    print("  %-52s -> %d  %s" % (label, len(hits), labs))
    return labs


print("\n--- BRACKETING CONTROLS ---")
probe(TREE_LOC, "C1 POSITIVE: the tree's own origin (inside its trunk)", 0)
probe((-2500.0, 4400.0, 124.0), "C2 NEGATIVE: PlayerStart_1, engine pawn_fits=1", 0)

print("\n--- THE DISCRIMINATOR: a point in the tree's AABB but OUTSIDE its mesh ---")
# local (246.58, 151.42, -220.16) is where the marker lands; take that exact
# local point and convert to world with the tree's transform.
local_pt = (246.58, 151.42, -220.16)
wp = l2w(local_pt)
print("  tree local (%.2f, %.2f, %.2f) -> world (%.1f, %.1f, %.1f)"
      % (local_pt + wp))
probe(wp, "D1 local point that is OUTSIDE the mesh (z local -220)")

print("\n--- and the marker itself, as a fraction of the tree's own local box ---")
print("  tree local box: x -205.23..215.54  y -111.42..295.65  z -1.70..338.96")
for zl in (-1.0, 10.0, 50.0, 100.0, 200.0):
    wp2 = l2w((246.58, 151.42, zl))
    probe(wp2, "D2 local (246.58,151.42,%.0f) -> world" % zl)

print("\n--- sweep the marker box over a wide z range ---")
for z in (0, 50, 100, 118, 150, 200, 282, 400, 600, 900):
    labs = probe((2100.0, -2100.0, float(z)), "z=%4d at marker XY" % z)
    if labs:
        print("        ^ z=%d is INSIDE something: %s" % (z, labs))

json.dump({"discriminator_world": wp}, open(r"E:\GNight\_staging\w18_ps0_disc.json", "w"),
          indent=1)
print("\nWROTE _staging/w18_ps0_disc.json")