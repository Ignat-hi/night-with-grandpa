"""W18 JOB 3 step 9: enumerate EVERY WorldStatic actor and test the capsule myself.

find_actors' `bounds` is an AABB test, proven twice:
  * it returns AAA_Treeline_05 for a probe at the marker, which computes to
    218 cm BELOW that mesh's own local bounds, and
  * the park floor appears at a probe z of 0 and 50 and vanishes at 100, which is
    exactly its AABB top edge (world z 7.13) and nothing to do with a capsule.
So a hit from find_actors is not evidence of a collision, and a miss is not
evidence of clearance. It cannot answer the engine's question.

Instead: take the FULL roster of authored mesh actors from the validated census
(w18_census_control.json: 22/22 non-lamp actors match the live map to 0.09 cm),
keep every actor whose AABB overlaps the capsule box, and re-read each one LIVE
so nothing rests on the census alone. Then test each in its own local frame.

The capsule comes from the CDO, not from arithmetic: CanPawnFitAt calls
GetScaledCapsuleSize on AGNCharacter's CDO, and GNCharacter.cpp:151 is
InitCapsuleSize(34.0f, 82.0f).

GATE: the transform machinery round-trips < 1e-6 cm before any verdict.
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
CAP = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0
CBOX = ((CAP[0] - CAP_R, CAP[1] - CAP_R, CAP[2] - CAP_HH),
        (CAP[0] + CAP_R, CAP[1] + CAP_R, CAP[2] + CAP_HH))

m = MCP()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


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


def make_w2l(loc, rot, scale):
    R = rot_matrix(*rot)
    RT = [[R[j][i] for j in range(3)] for i in range(3)]

    def w2l(p):
        v = [(p[i] - loc[i]) / scale[i] for i in range(3)]
        return tuple(sum(RT[i][j] * v[j] for j in range(3)) for i in range(3))
    return w2l


# GATE
w = make_w2l((1250.0, -2500.0, 0.0), (0.0, -55.0, 0.0), (2.6416, 2.6416, 2.6416))
R = rot_matrix(0.0, -55.0, 0.0)
worst = 0.0
for _ in range(200):
    q = (CAP[0] + 137.0, CAP[1] + 911.0, CAP[2] + 53.0)
    back = [sum(R[i][j] * w(q)[j] for j in range(3)) * 2.6416 + (1250.0, -2500.0, 0.0)[i]
            for i in range(3)]
    worst = max(worst, max(abs(back[i] - q[i]) for i in range(3)))
print("GATE transform round-trip: %.9f cm" % worst)
assert worst < 1e-6
print("GATE PASS\n")

census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
lo, hi = CBOX
cands = []
for mm_ in census["meshes"]:
    amin, amax = mm_["aabb_min"], mm_["aabb_max"]
    if all(amax[i] > lo[i] and amin[i] < hi[i] for i in range(3)):
        cands.append(mm_["label"])
print("census roster (289 authored meshes) -> %d with an AABB overlapping the capsule box:"
      % len(cands))
for c in cands:
    print("   %s" % c)

m.connect()
assert rv(m.call(SCENE, "get_current_level", {})) == MAP
print("\nMAP ASSERT A PASS:", MAP)

rows = []
for lab in cands:
    h = rv(m.call(SCENE, "find_actors", {"name": lab, "tag": "", "collision_channels": []}))
    if not h:
        rows.append({"label": lab, "status": "NOT FOUND LIVE"})
        continue
    ref = h[0]["refPath"] if isinstance(h[0], dict) else h[0]
    AR = {"refPath": ref}
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
    d = {"label": rv(m.call(ACTOR, "get_label", {"actor": AR})),
         "internal": ref.split(":")[-1],
         "loc": [round(x["location"][k], 2) for k in "xyz"],
         "rot_rpy": [round(x["rotation"][k], 3) for k in ("roll", "pitch", "yaw")],
         "scale": [round(x["scale"][k], 5) for k in "xyz"],
         "amin": [round(b["min"][k], 1) for k in "xyz"],
         "amax": [round(b["max"][k], 1) for k in "xyz"]}
    d["origin_dist"] = round(math.hypot(d["loc"][0] - CAP[0], d["loc"][1] - CAP[1]), 1)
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
    sm = [c for c in acc if "StaticMeshComponent" in c]
    d["sm"] = sm
    if not sm:
        d["verdict"] = "NO MESH COMPONENT"
        rows.append(d)
        continue
    mp = None
    try:
        v = rv(m.call(OBJ, "get_properties",
                      {"instance": {"refPath": sm[0]}, "properties": ["StaticMesh"]}))
        mp = json.loads(json.dumps(v))["StaticMesh"]["refPath"]
    except Exception as e:
        d["mesh_err"] = repr(e)
    d["mesh"] = mp
    if not mp:
        d["verdict"] = "MESH UNREADABLE"
        rows.append(d)
        continue
    mb = rv(m.call(SMESH, "get_bounds", {"mesh": mp}))
    mlo = [mb["min"][k] for k in "xyz"]
    mhi = [mb["max"][k] for k in "xyz"]
    d["mesh_local_min"] = [round(v, 2) for v in mlo]
    d["mesh_local_max"] = [round(v, 2) for v in mhi]
    w2l = make_w2l(tuple(d["loc"]), tuple(d["rot_rpy"]), tuple(d["scale"]))
    corners = [w2l((CAP[0] + sx, CAP[1] + sy, CAP[2] + sz))
               for sx in (-CAP_R, CAP_R) for sy in (-CAP_R, CAP_R)
               for sz in (-CAP_HH, CAP_HH)]
    n = sum(1 for q in corners
            if all(mlo[i] - 1e-6 <= q[i] <= mhi[i] + 1e-6 for i in range(3)))
    d["corners_inside_mesh"] = n
    c = w2l(CAP)
    d["capsule_centre_local"] = [round(v, 2) for v in c]
    out = []
    for i, a in enumerate("xyz"):
        if c[i] < mlo[i]:
            out.append((a, round(c[i] - mlo[i], 2)))
        elif c[i] > mhi[i]:
            out.append((a, round(c[i] - mhi[i], 2)))
    d["outside_faces"] = out
    d["verdict"] = ("CANNOT BLOCK" if n == 0 else "CAN BLOCK (%d/8)" % n)
    rows.append(d)

print("\n--- LIVE verdict for each candidate ---")
print("  %-20s %10s %9s  %s" % ("label", "origin_d", "corners", "verdict"))
for d in sorted(rows, key=lambda q: q.get("origin_dist", 1e9)):
    print("  %-20s %10s %9s  %s"
          % (d.get("label"), d.get("origin_dist"), d.get("corners_inside_mesh"),
             d.get("verdict")))
    if d.get("outside_faces"):
        print("       local centre %s vs mesh %s .. %s ; outside on %s"
              % (d["capsule_centre_local"], d["mesh_local_min"], d["mesh_local_max"],
                 d["outside_faces"]))

json.dump(rows, open(r"E:\GNight\_staging\w18_ps0_candidates.json", "w"), indent=1, default=str)
print("\nWROTE _staging/w18_ps0_candidates.json")