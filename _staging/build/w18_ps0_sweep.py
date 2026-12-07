"""W18 JOB 3 step 4: validate find_actors' bounds+channel filter, then re-query.

AAA_Treeline_05 is eliminated by w18_ps0_local.py: the capsule centre lands at
local z = -220 cm, i.e. 218 cm BELOW the mesh's own local bounds (z -1.7..339.0),
and 31 cm past its local x face. Collision prims are built from the mesh, so
none of them can reach a point outside the mesh's bounds. The AABB overlap was a
bounding-box artefact of a canopy pitched -55 degrees.

That leaves find_actors having returned exactly 1 hit and that hit being
eliminated -- which would mean NOTHING blocks the marker, contradicting the PIE
line pawn_fits=0. So the filter itself must be validated before its empty result
is believed. Two controls, and both are checked against the ENGINE'S OWN verdict
from a measured night:

  C1 POSITIVE  the capsule box at AAA_ApronTree_07's trunk. That tree is WorldStatic
               and physically there; a correct filter MUST return it.
  C2 NEGATIVE  the same-sized capsule box at PlayerStart_1, which the engine
               measured pawn_fits=1 (clear). A correct filter MUST return nothing.

Only if C1 hits and C2 is empty is the tool trusted for PlayerStart_0. The query
also runs with NO channel filter, to catch blockers that are not meshes (volumes,
brushes, BSP) and would be invisible to a WorldStatic-mesh-only sweep.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
R, HH = 34.0, 82.0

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


def box_at(x, y, z):
    return {"min": {"x": x - R, "y": y - R, "z": z - HH},
            "max": {"x": x + R, "y": y + R, "z": z + HH}}


def sweep(loc, channels, label):
    b = box_at(*loc)
    # collision_channels is REQUIRED by the schema -- omitting it returns a
    # non-JSON error string, not an empty list. [] means "no channel filter".
    args = {"bounds": b, "name": "", "tag": "",
            "collision_channels": (channels if channels is not None else [])}
    hits = rv(m.call(SCENE, "find_actors", args)) or []
    names = []
    for h in hits:
        ref = h["refPath"] if isinstance(h, dict) else h
        lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
        names.append("%s (%s)" % (lab, ref.split(":")[-1]))
    print("  %-46s -> %d hit(s) %s" % (label, len(hits), names))
    return names


print("--- C1 POSITIVE CONTROL: AAA_ApronTree_07's own trunk (a real blocker) ---")
c1 = sweep((3200.0, -2095.0, 0.0), ["ObjectTypeQuery1"], "WorldStatic at ApronTree_07 (3200,-2095,0)")
print("--- C2 NEGATIVE CONTROL: PlayerStart_1, engine-measured pawn_fits=1 (clear) ---")
c2 = sweep((-2500.0, 4400.0, 124.0), ["ObjectTypeQuery1"], "WorldStatic at PlayerStart_1 (-2500,4400,124)")
c1_ok = len(c1) >= 1
c2_ok = len(c2) == 0
print("  C1 pass=%s   C2 pass=%s" % (c1_ok, c2_ok))

print("\n--- THE QUERY: PlayerStart_0 (2100,-2100,200) ---")
q_ws = sweep((2100.0, -2100.0, 200.0), ["ObjectTypeQuery1"], "WorldStatic only")
q_any = sweep((2100.0, -2100.0, 200.0), None, "NO channel filter (catches non-mesh blockers)")

print("\n--- sweep the marker in a widening box, WorldStatic only ---")
print("  (a real blocker stays present as the box grows; a one-off AABB artefact")
print("   disappears the moment the box tightens around the capsule)")
for pad in (0, 10, 34, 100, 200):
    b = {"min": {"x": 2100 - R - pad, "y": -2100 - R - pad, "z": 200 - HH - pad},
         "max": {"x": 2100 + R + pad, "y": -2100 + R + pad, "z": 200 + HH + pad}}
    hits = rv(m.call(SCENE, "find_actors",
                     {"bounds": b, "collision_channels": ["ObjectTypeQuery1"],
                      "name": "", "tag": ""})) or []
    names = []
    for h in hits:
        ref = h["refPath"] if isinstance(h, dict) else h
        names.append(rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}})))
    print("    pad=%4dcm -> %d  %s" % (pad, len(hits), names))

verdict_instrument = "TRUSTED" if (c1_ok and c2_ok) else "NOT TRUSTED"
print("\nINSTRUMENT: %s (C1=%s C2=%s)" % (verdict_instrument, c1_ok, c2_ok))
if verdict_instrument == "TRUSTED" and not q_ws:
    print("=> find_actors finds NO WorldStatic blocker at the marker capsule box.")
else:
    print("=> cannot conclude from this instrument; see the counts above.")

json.dump({"C1_ApronTree_07": c1, "C2_PlayerStart_1": c2,
           "query_worldstatic": q_ws, "query_no_filter": q_any,
           "instrument": verdict_instrument},
          open(r"E:\GNight\_staging\w18_ps0_sweep.json", "w"), indent=1)
print("WROTE _staging/w18_ps0_sweep.json")