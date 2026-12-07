"""W17 JOB 1b: defuse the 4 giant PH_dead_tree_trunk actors.

scale 100 -> 1.2   (art_pass_park.py:1421 EXPLICIT_SCALE; :1412-1415 the file's own
                    reasoning "a ~3.7 m log"; 305.1 x 1.2 = 366.1 cm cross-checks)
rot   (roll,pitch,yaw) = (0, 0, 37*(i-1))
                    (art_pass_park.py:801 authors yaw=37*i for i=0..3; the pitch
                     present in the level is art_pass_park.py:1506's arg-order bug)

location UNCHANGED. COMPLETE transform every time -- set_actor_transform treats an
omitted field as IDENTITY. Post-conditions asserted, not assumed.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
TRUNK_SCALE = 1.2

m = MCP(); m.connect()
res = {"step": "trunks", "items": {}}


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


def find_exact(label):
    h = rv(m.call(SCENE, "find_actors", {"name": label, "tag": "", "collision_channels": []}))
    if len(h) != 1:
        raise RuntimeError("label %r matched %d actors: %r" % (label, len(h), h))
    return h[0]["refPath"]


def xf(ref): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
def bn(ref): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))

# the map is already the park (EditorStartupMap); load ONCE and assert
cur = rv(m.call(SCENE, "get_current_level", {}))
res["assert_current_level"] = cur
assert cur == MAP, "current level %r != %r" % (cur, MAP)

for i in range(1, 5):
    lab = "AAA_DeadTrunk_%02d" % i
    yaw = 37.0 * (i - 1)
    ref = find_exact(lab)
    pre, pb = xf(ref), bn(ref)
    pre_size = [round(pb["max"][k] - pb["min"][k], 1) for k in "xyz"]
    m.call(ACTOR, "set_actor_transform", {
        "actor": {"refPath": ref},
        "xform": {"location": pre["location"],
                  "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": yaw},
                  "scale": {"x": TRUNK_SCALE, "y": TRUNK_SCALE, "z": TRUNK_SCALE}},
        "worldspace": True})
    post, qb = xf(ref), bn(ref)
    post_size = [round(qb["max"][k] - qb["min"][k], 1) for k in "xyz"]
    r = post["rotation"]; s = post["scale"]
    ok_rot = (abs(r["roll"]) < 0.01 and abs(r["pitch"]) < 0.01 and abs(r["yaw"] - yaw) < 0.01)
    ok_scale = all(abs(s[k] - TRUNK_SCALE) < 0.001 for k in "xyz")
    ok_loc = all(abs(post["location"][k] - pre["location"][k]) < 0.01 for k in "xyz")
    ok_size = max(post_size) < 500.0          # a fallen log, not a 30 km AABB
    res["items"][lab] = {"ref": ref, "target_yaw": yaw, "pre_rot": pre["rotation"],
                         "post_rot": r, "pre_scale": pre["scale"], "post_scale": s,
                         "pre_size_cm": pre_size, "post_size_cm": post_size,
                         "loc_unchanged": ok_loc, "OK_rot": ok_rot,
                         "OK_scale": ok_scale, "OK_size_under_500cm": ok_size,
                         "post_bounds": qb}
    print("%-18s scale %6.1f -> %5.3f | rot %s -> %s | size %s -> %s | loc kept=%s"
          % (lab, pre["scale"]["x"], s["x"],
             "(%.0f,%.0f,%.0f)" % (pre["rotation"]["roll"], pre["rotation"]["pitch"], pre["rotation"]["yaw"]),
             "(%.0f,%.0f,%.0f)" % (r["roll"], r["pitch"], r["yaw"]),
             pre_size, post_size, ok_loc))

res["all_ok"] = all(v["OK_rot"] and v["OK_scale"] and v["OK_size_under_500cm"]
                    and v["loc_unchanged"] for v in res["items"].values())
print("\nall_ok =", res["all_ok"])
json.dump(res, open(r"E:\GNight\_staging\w17_trunk_apply.json", "w"), indent=1, default=str)
if not res["all_ok"]:
    raise SystemExit("trunk fix did not satisfy its own post-conditions")