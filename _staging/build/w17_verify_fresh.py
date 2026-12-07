"""W17 JOB 1 step 5: FRESH-PROCESS verification. In-process success is not evidence.

Relauch the editor, then re-read all 15 actors from the reloaded .umap. This script
must only READ. It asserts its expectations; it does not write.
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

m = MCP(); m.connect()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


def find_exact(l):
    h = rv(m.call(SCENE, "find_actors", {"name": l, "tag": "", "collision_channels": []}))
    assert len(h) == 1, (l, h)
    return h[0]["refPath"]


def xf(r): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": r}}))
def bn(r): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": r}}))


cur = rv(m.call(SCENE, "get_current_level", {}))
print("current level:", cur)
assert cur == MAP, cur

fails, rows = [], []
print("\n--- 11 lamps: must be upright, z-span ~700 ---")
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    ref = find_exact(lab); x = xf(ref); b = bn(ref)
    r = x["rotation"]
    span = round(b["max"]["z"] - b["min"]["z"], 1)
    zlo = round(b["min"]["z"], 1)
    yaw_want = (37.0 * i) % 360.0
    dyaw = abs(((r["yaw"] - yaw_want + 180) % 360) - 180)
    ok = abs(r["roll"]) < .01 and abs(r["pitch"]) < .01 and dyaw < .01 \
        and abs(span - 699.9) < 3 and abs(zlo) < 3
    if not ok: fails.append(lab)
    rows.append({"label": lab, "rot": [r["roll"], r["pitch"], r["yaw"]],
                 "z_lo": zlo, "z_span": span, "scale": round(x["scale"]["x"], 4), "OK": ok})
    print("  %-13s rot(%5.1f,%5.1f,%6.1f) z %6.1f..%6.1f span %6.1f scale %.4f  %s"
          % (lab, r["roll"], r["pitch"], r["yaw"], zlo, b["max"]["z"], span,
             x["scale"]["x"], "OK" if ok else "FAIL"))

print("\n--- 4 trunks: must be scale 1.2, upright, size < 500 cm ---")
for i in range(1, 5):
    lab = "AAA_DeadTrunk_%02d" % i
    ref = find_exact(lab); x = xf(ref); b = bn(ref)
    r = x["rotation"]; s = x["scale"]
    size = [round(b["max"][k] - b["min"][k], 1) for k in "xyz"]
    yaw_want = 37.0 * (i - 1)
    dyaw = abs(((r["yaw"] - yaw_want + 180) % 360) - 180)
    ok = (abs(r["roll"]) < .01 and abs(r["pitch"]) < .01 and dyaw < .01
          and all(abs(s[k] - 1.2) < .001 for k in "xyz") and max(size) < 500)
    if not ok: fails.append(lab)
    rows.append({"label": lab, "rot": [r["roll"], r["pitch"], r["yaw"]],
                 "scale": [s["x"], s["y"], s["z"]], "size_cm": size,
                 "loc": [x["location"]["x"], x["location"]["y"], x["location"]["z"]],
                 "OK": ok})
    print("  %-18s rot(%5.1f,%5.1f,%6.1f) scale %.3f size %s  %s"
          % (lab, r["roll"], r["pitch"], r["yaw"], s["x"], size,
             "OK" if ok else "FAIL"))

print("\nFRESH-PROCESS VERDICT:", "ALL OK" if not fails else "FAILED: %s" % fails)
json.dump({"rows": rows, "fails": fails}, open(r"E:\GNight\_staging\w17_verify_fresh.json", "w"),
          indent=1, default=str)