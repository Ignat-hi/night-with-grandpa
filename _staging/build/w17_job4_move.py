"""JOB 4 step 3: move AAA_ApronTree_07 clear of the PlayerStart_0 marker.

The marker (2100,-2100) sits 13 cm from ApronTree_07 (2112,-2095). The brief forbids
moving PlayerStart_0, so the tree moves. The apron is a 4x2 grid at x = -2112,-1248,
+1248,+2112 and y = -2095 (outer) / -1420 (inner); the destination keeps y and z and
extends the row along +x so the column pitch is not broken by a nudge.

Ground slab (SM_Ground_Park, z 0..7.1) is EXCLUDED from the clearance test: it is
below the capsule (z 118..282) and appears in every box that reaches z=0, so
counting it is a false positive that would make every candidate look blocked.
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."
DEST = (3200.0, -2095.0, 0.0)
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")

def hits(box):
    r = m.call(SCENE, "find_actors", {"name": "", "tag": "",
                                     "collision_channels": ["ObjectTypeQuery1"],
                                     "bounds": {"min": box[0], "max": box[1],
                                                "isValid": True}})
    return [h["refPath"].split(":")[-1] for h in (rv(r) or [])]

def label_of(ref): return rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
def named(hits_):
    out = []
    for h in hits_:
        try: out.append((h, label_of(L + h)))
        except Exception: out.append((h, "?"))
    return out

# ---- clearance test at the destination, ABOVE the ground ------------------
# tree half-extents (from its own AABB) + margin, z from 100 (clear of the slab)
HX, HY = 380.0, 200.0
box = ({"x": DEST[0] - HX, "y": DEST[1] - HY, "z": 100.0},
       {"x": DEST[0] + HX, "y": DEST[1] + HY, "z": 700.0})
pre = named(hits(box))
print("clearance at DEST %s (z>=100): %s" % (DEST, pre))

# ---- capsule box at the marker, before and after --------------------------
CAP = ({"x": 2066.0, "y": -2134.0, "z": 118.0}, {"x": 2134.0, "y": -2066.0, "z": 282.0})
print("capsule box BEFORE:", named(hits(CAP)))

assert not pre, "destination is not clear: %s -- refusing to move" % pre

ref = L + "StaticMeshActor_162"
x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
print("\nAAA_ApronTree_07 BEFORE loc=(%.1f,%.1f,%.1f) rot=%s scale=%.4f"
      % (x["location"]["x"], x["location"]["y"], x["location"]["z"],
         [round(x["rotation"][k], 1) for k in ("roll", "pitch", "yaw")], x["scale"]["x"]))

# COMPLETE transform; rotation and scale carried over UNCHANGED from the read.
m.call(ACTOR, "set_actor_transform", {
    "actor": {"refPath": ref},
    "xform": {"location": {"x": DEST[0], "y": DEST[1], "z": DEST[2]},
              "rotation": {"roll": x["rotation"]["roll"], "pitch": x["rotation"]["pitch"],
                           "yaw": x["rotation"]["yaw"]},
              "scale": x["scale"]},
    "worldspace": True})

post = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
print("AAA_ApronTree_07 AFTER  loc=(%.1f,%.1f,%.1f) rot=%s scale=%.4f"
      % (post["location"]["x"], post["location"]["y"], post["location"]["z"],
         [round(post["rotation"][k], 1) for k in ("roll", "pitch", "yaw")],
         post["scale"]["x"]))
print("  new AABB x[%.1f..%.1f] y[%.1f..%.1f] z[%.1f..%.1f]"
      % (b["min"]["x"], b["max"]["x"], b["min"]["y"], b["max"]["y"],
         b["min"]["z"], b["max"]["z"]))
print("  distance from marker (2100,-2100): %.1f cm"
      % (((post["location"]["x"] - 2100) ** 2 + (post["location"]["y"] + 2100) ** 2) ** 0.5))

print("\ncapsule box AFTER:", named(hits(CAP)))
print("clearance at DEST after:", named(hits(box)))

r = m.call(ASSET, "save_assets", {"asset_paths": [MAP]})
print("\nsave:", txt(r)[:200])
json.dump({"dest": DEST, "capsule_before": named(hits(CAP))},
          open(r"E:\GNight\_staging\w17_job4_move.json", "w"), indent=1, default=str)