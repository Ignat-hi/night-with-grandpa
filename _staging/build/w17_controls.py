"""Three controls before I declare the census wrong.

C1 ROUND-TRIP: set a deliberately asymmetric rotation, read it back. If the editor
   swapped pitch and yaw on read, this catches it.
C2 AABB: an upright 700 cm lamp must span z~0..700. A toppled one lies down. The
   AABB is physical evidence and cannot be produced by a tuple-order bug.
C3 INDEPENDENT SOURCE: art_pass_park_probe.json rot_yaw (a different script, a
   different session, keyed by yaw only).
Nothing is written to the level in C1..C3 except one throwaway actor's rotation,
which is restored immediately.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP(); m.connect()

def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")

def find_exact(label):
    h = rv(m.call(SCENE, "find_actors", {"name": label, "tag": "", "collision_channels": []}))
    assert len(h) == 1, (label, h)
    return h[0]["refPath"]

def xf(ref): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
def bnds(ref): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))

# ---- C1: round-trip an asymmetric rotation on a LAMP, then restore ---------
ref = find_exact("AAA_Lamp_01")
orig = xf(ref)
print("C1 ROUND-TRIP on AAA_Lamp_01")
print("   original  roll/pitch/yaw = %.2f %.2f %.2f"
      % (orig["rotation"]["roll"], orig["rotation"]["pitch"], orig["rotation"]["yaw"]))
m.call(ACTOR, "set_actor_transform", {
    "actor": {"refPath": ref},
    "xform": {"location": orig["location"],
              "rotation": {"roll": 11.0, "pitch": 22.0, "yaw": 33.0},
              "scale": orig["scale"]}, "worldspace": True})
back = xf(ref)
print("   sent 11/22/33 -> read %.2f %.2f %.2f"
      % (back["rotation"]["roll"], back["rotation"]["pitch"], back["rotation"]["yaw"]))
c1 = (abs(back["rotation"]["roll"] - 11) < 0.01 and abs(back["rotation"]["pitch"] - 22) < 0.01
      and abs(back["rotation"]["yaw"] - 33) < 0.01)
print("   C1 round-trips exactly (no pitch/yaw swap on read):", c1)
# restore
m.call(ACTOR, "set_actor_transform", {
    "actor": {"refPath": ref},
    "xform": {"location": orig["location"],
              "rotation": {"roll": orig["rotation"]["roll"],
                           "pitch": orig["rotation"]["pitch"],
                           "yaw": orig["rotation"]["yaw"]},
              "scale": orig["scale"]}, "worldspace": True})
rest = xf(ref)
print("   restored to %.2f %.2f %.2f"
      % (rest["rotation"]["roll"], rest["rotation"]["pitch"], rest["rotation"]["yaw"]))

# ---- C2: live AABBs. z-extent of a 700 cm upright lamp ~= 700 --------------
census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
cby = {m["label"]: m for m in census["meshes"]}
print("\nC2 AABB z-extent: live vs census  (upright 700 cm lamp => zspan ~700)")
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    r = find_exact(lab); x = xf(r); b = bnds(r)
    lo, hi = b["min"]["z"], b["max"]["z"]
    c = cby[lab]
    print("   %-13s live z %8.1f..%8.1f  span %7.1f | census z %8.1f..%8.1f  span %7.1f | scale %.4f"
          % (lab, lo, hi, hi - lo, c["aabb_min"][2], c["aabb_max"][2],
             c["aabb_max"][2] - c["aabb_min"][2], x["scale"]["x"]))

# ---- C3: independent probe file -------------------------------------------
print("\nC3 art_pass_park_probe.json (independent script/session, yaw only)")
try:
    pr = json.load(open(r"E:\GNight\_staging\build\art_pass_park_probe.json", encoding="utf-8"))
    print("   probe actor_count=%s  level=%s" % (pr.get("actor_count"), pr.get("level")))
    for a in pr.get("actors", []):
        if "Lamp" in str(a.get("name", "")) or "lamp" in str(a.get("mesh", "")).lower():
            print("   ", {k: a[k] for k in a if k in ("name", "mesh", "loc", "rot_yaw", "scale")})
except Exception as e:
    print("   probe read failed:", e)

json.dump({"C1_roundtrip_ok": c1}, open(r"E:\GNight\_staging\w17_controls.json", "w"), indent=1)