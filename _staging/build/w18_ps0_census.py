"""W18 JOB 3 step 8: full census near PlayerStart_0, with each candidate tested in
its OWN local frame.

Established so far:
  * the engine reproduces pawn_fits=0 (w18_ps0_night.log:6458, fresh spawn)
  * find_actors' `bounds` is an AABB test, NOT a collision query: it returns
    AAA_Treeline_05 for a probe point that computes to 218 cm BELOW that mesh's
    own local bounds. So a hit from it is not evidence of a collision, and a miss
    is not evidence of clearance.
  * trace_world is dead in this park (P0 control returned None).

So no MCP instrument here answers the question directly. What is left is exact:
enumerate every actor whose WORLD AABB comes near the marker, then for each one
transform the capsule into ITS local frame and test against ITS OWN mesh bounds.
A mesh's collision prims are built from that mesh, so a point outside the mesh's
local bounds cannot be reached by its collision -- that elimination is sound,
and it is per-actor.

Capsule from the CDO, measured not assumed: CanPawnFitAt reads
GetScaledCapsuleSize off AGNCharacter's CDO, and GNCharacter.cpp:151 is
InitCapsuleSize(34.0f, 82.0f) -> 34 radius, 82 half-height, 164 cm tall.

GATE: local<->world round-trip < 1e-6 cm on this transform before any verdict.
"""
import json, math, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
SMESH = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
CAP_LOC = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0
NEAR = 700.0          # census radius: generous on purpose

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


def make_xf(loc, rot, scale):
    R = rot_matrix(*rot)
    RT = [[R[j][i] for j in range(3)] for i in range(3)]

    def w2l(p):
        v = [(p[i] - loc[i]) / scale[i] for i in range(3)]
        return tuple(sum(RT[i][j] * v[j] for j in range(3)) for i in range(3))

    def l2w(p):
        v = [sum(R[i][j] * p[j] for j in range(3)) * scale[i] for i in range(3)]
        return tuple(v[i] + loc[i] for i in range(3))
    return w2l, l2w


# GATE the transform machinery once, generically
loc0, rot0, sc0 = (1250.0, -2500.0, 0.0), (0.0, -55.0, 0.0), (2.6416, 2.6416, 2.6416)
w2l, l2w = make_xf(loc0, rot0, sc0)
worst = 0.0
for _ in range(300):
    q = ((CAP_LOC[0] * 7 + 137.0) % 4000 - 500, (CAP_LOC[1] * 3 + 911.0) % 4000 - 500,
         (CAP_LOC[2] * 5 + 53.0) % 1200)
    back = l2w(w2l(q))
    worst = max(worst, max(abs(back[i] - q[i]) for i in range(3)))
print("GATE transform round-trip: %.9f cm" % worst)
assert worst < 1e-6, "TRANSFORM MACHINERY INVALID"
print("GATE PASS\n")

box = {"min": {"x": CAP_LOC[0] - NEAR, "y": CAP_LOC[1] - NEAR, "z": CAP_LOC[2] - NEAR},
       "max": {"x": CAP_LOC[0] + NEAR, "y": CAP_LOC[1] + NEAR, "z": CAP_LOC[2] + NEAR}}
hits = rv(m.call(SCENE, "find_actors",
                 {"bounds": box, "collision_channels": [], "name": "", "tag": ""})) or []
print("actors with an AABB within %d cm of the marker: %d" % (NEAR, len(hits)))

rows = []
for h in hits:
    ref = h["refPath"] if isinstance(h, dict) else h
    AR = {"refPath": ref}
    d = {"internal": ref.split(":")[-1]}
    try:
        d["label"] = rv(m.call(ACTOR, "get_label", {"actor": AR}))
        x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
        b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
    except Exception as e:
        d["error"] = repr(e)
        rows.append(d)
        continue
    d["loc"] = [round(x["location"][k], 2) for k in "xyz"]
    d["rot_rpy"] = [round(x["rotation"][k], 3) for k in ("roll", "pitch", "yaw")]
    d["scale"] = [round(x["scale"][k], 5) for k in "xyz"]
    d["amin"] = [round(b["min"][k], 1) for k in "xyz"]
    d["amax"] = [round(b["max"][k], 1) for k in "xyz"]
    # distance from the actor's ORIGIN to the capsule axis (xz + y)
    d["origin_dist"] = round(math.hypot(d["loc"][0] - CAP_LOC[0],
                                        d["loc"][1] - CAP_LOC[1]), 1)
    aabb_touches = all(d["amax"][i] > CAP_LOC[i] - {"x": CAP_R, "y": CAP_R, "z": CAP_HH}["xyz"[i]]
                       and d["amin"][i] < CAP_LOC[i] + {"x": CAP_R, "y": CAP_R, "z": CAP_HH}["xyz"[i]]
                       for i in range(3))
    d["aabb_touches_capsule"] = aabb_touches
    # the mesh on it, and the mesh's own LOCAL bounds -> the decisive test
    comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
    acc = []

    def walk(o):
        if isinstance(o, dict):
            if "refPath" in o and isinstance(o["refPath"], str):
                acc.append(o["refPath"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(comps)
    smrefs = [c for c in acc if "StaticMeshComponent" in c]
    d["sm_components"] = smrefs
    if not smrefs:
        d["verdict"] = "NO STATIC MESH COMPONENT -- not eliminable this way"
        rows.append(d)
        continue
    mp = None
    try:
        v = rv(m.call(OBJ, "get_properties",
                      {"instance": {"refPath": smrefs[0]}, "properties": ["StaticMesh"]}))
        mp = json.loads(json.dumps(v))["StaticMesh"]["refPath"]
    except Exception as e:
        d["mesh_read_error"] = repr(e)
    d["mesh"] = mp
    if not mp:
        rows.append(d)
        continue
    try:
        mb = rv(m.call(SMESH, "get_bounds", {"mesh": mp}))
    except Exception as e:
        d["mesh_bounds_error"] = repr(e)
        rows.append(d)
        continue
    d["mesh_local"] = {"min": [mb["min"][k] for k in "xyz"],
                       "max": [mb["max"][k] for k in "xyz"]}
    w2l, _ = make_xf(tuple(d["loc"]), tuple(d["rot_rpy"]), tuple(d["scale"]))
    corners = []
    for sx in (-CAP_R, CAP_R):
        for sy in (-CAP_R, CAP_R):
            for sz in (-CAP_HH, CAP_HH):
                corners.append(w2l((CAP_LOC[0] + sx, CAP_LOC[1] + sy, CAP_LOC[2] + sz)))
    lo, hi = d["mesh_local"]["min"], d["mesh_local"]["max"]
    n_in = sum(1 for q in corners
               if all(lo[i] - 1e-6 <= q[i] <= hi[i] + 1e-6 for i in range(3)))
    d["capsule_corners_inside_mesh"] = n_in
    c = w2l(CAP_LOC)
    d["capsule_centre_local"] = [round(v, 2) for v in c]
    face = []
    for i, a in enumerate("xyz"):
        if c[i] < lo[i]:
            face.append((a, round(c[i] - lo[i], 2)))
        elif c[i] > hi[i]:
            face.append((a, round(c[i] - hi[i], 2)))
        else:
            face.append((a, 0.0))
    d["outside_faces"] = [f for f in face if f[1] != 0.0]
    d["verdict"] = ("CANNOT BLOCK (0/8 capsule corners inside its mesh)"
                    if n_in == 0 else "CAN BLOCK (%d/8 corners inside its mesh)" % n_in)
    rows.append(d)

print()
meshish = [d for d in rows if d.get("sm_components")]
print("--- %d actors with a static mesh component ---" % len(meshish))
print("  %-20s %-11s %9s %s" % ("label", "origin_d", "aabb_hit", "verdict"))
for d in sorted(meshish, key=lambda q: q.get("origin_dist", 1e9)):
    print("  %-20s %11s %9s %s" % (d.get("label"), d.get("origin_dist"),
                                   d.get("aabb_touches_capsule"), d.get("verdict")))
print("\n--- actors with NO static mesh component (cannot be eliminated this way) ---")
for d in rows:
    if not d.get("sm_components"):
        print("  %-26s %-22s %s" % (d.get("label", "?"), d.get("internal"), d.get("verdict")))

print("\n--- detail on every actor that CANNOT be ruled out ---")
for d in meshish:
    if str(d.get("verdict", "")).startswith("CANNOT"):
        print("  %s  loc=%s rot=%s scale=%s" % (d["label"], d["loc"], d["rot_rpy"], d["scale"]))
        print("     mesh=%s" % d.get("mesh"))
        print("     mesh local=%s" % json.dumps(d.get("mesh_local")))
        print("     capsule centre in its local frame = %s" % d.get("capsule_centre_local"))
        print("     outside faces = %s" % d.get("outside_faces"))

json.dump(rows, open(r"E:\GNight\_staging\w18_ps0_census.json", "w"), indent=1, default=str)
print("\nWROTE _staging/w18_ps0_census.json")