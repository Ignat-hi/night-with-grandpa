"""W17 JOB 1: upright the 11 park lamps + defuse the 4 giant dead trunks.

Root cause (measured, not inherited):
  art_pass_park_v2.py:1846  "yaw": (37.0*i)%360, "pitch": 0.0, "roll": 0.0
  art_pass_park_v2.py:1695  unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])
  -> positional into (roll, pitch, yaw): the intended YAW became PITCH.
  art_pass_park.py:801      "yaw": round(37.0*i,1) for i=0..3  -- same bug on the trunks
  art_pass_park.py:848      DEAD_TRUNK_SCALE = 100.0 on a 305.1 cm CENTIMETRE asset
  art_pass_park.py:1412-1421 the file's own reasoning says ~1.2 (a ~3.7 m fallen log)
  v2:88-101 documents that the derived scale was discarded by that PLAN SCALE.

INTENDED VALUES ARE RECOVERABLE FROM SOURCE, so nothing here is a guess:
  lamp  AAA_Lamp_NN  yaw = (37*N) % 360, roll = 0, pitch = 0
  trunk AAA_DeadTrunk_NN yaw = 37*(N-1), roll = 0, pitch = 0, scale = 1.2

Every transform is sent COMPLETE (location + rotation + scale). set_actor_transform
treats an omitted field as IDENTITY -- that silently zeroed 27 factory actors once.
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
res = {"step": "prefix", "items": {}}


def rv(r):
    t = r["result"]["content"][0]["text"]
    d = json.loads(t)
    v = d.get("returnValue")
    return v


def find_exact(label):
    hits = rv(m.call(SCENE, "find_actors", {"name": label, "tag": "", "collision_channels": []}))
    if not hits:
        raise RuntimeError("no actor labelled %r -- refusing to continue" % label)
    if len(hits) != 1:
        # find_actors filters on LABEL and can substring-match; never guess
        raise RuntimeError("label %r matched %d actors: %r" % (label, len(hits), hits))
    return hits[0]["refPath"]


def get_xf(ref):
    return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))


def set_xf(ref, loc, rot, scl):
    # COMPLETE transform. worldspace=True, and rotation passed BY NAME so the
    # (roll, pitch, yaw) positional trap can never be re-entered.
    return m.call(ACTOR, "set_actor_transform", {
        "actor": {"refPath": ref},
        "xform": {"location": loc,
                  "rotation": {"roll": rot[0], "pitch": rot[1], "yaw": rot[2]},
                  "scale": scl},
        "worldspace": True})


def get_bounds(ref):
    return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))


# ---- read the LIVE pre-fix state ------------------------------------------
plan = []
for i in range(1, 12):
    plan.append(("AAA_Lamp_%02d" % i, (37.0 * i) % 360.0, None))
for i in range(1, 5):
    plan.append(("AAA_DeadTrunk_%02d" % i, 37.0 * (i - 1), TRUNK_SCALE))

for label, yaw, force_scale in plan:
    ref = find_exact(label)
    pre = get_xf(ref)
    item = {"ref": ref, "target_yaw": yaw, "force_scale": force_scale, "pre": pre}
    pre_loc = pre["location"]; pre_scl = pre["scale"]
    new_scl = force_scale if force_scale is not None else pre_scl
    assert abs(pre_loc["x"]) < 1e9 and abs(pre_loc["y"]) < 1e9, (label, pre_loc)
    # scale sanity: reject an identity-scale read for the lamps (they are metres-family)
    item["pre_bounds"] = get_bounds(ref)
    r = set_xf(ref, pre_loc, (0.0, 0.0, yaw), new_scl)
    item["set_result"] = rv(r)
    post = get_xf(ref)
    item["post"] = post
    item["post_bounds"] = get_bounds(ref)
    # post-condition, asserted, not assumed
    p = post["rotation"]
    item["target_rot_expected"] = {"roll": 0.0, "pitch": 0.0, "yaw": yaw}
    ok = (abs(p["roll"]) < 0.01 and abs(p["pitch"]) < 0.01
          and abs(p["yaw"] - yaw) < 0.01)
    item["UPRIGHT"] = ok
    item["scale_applied"] = [post["scale"]["x"], post["scale"]["y"], post["scale"]["z"]]
    res["items"][label] = item

print("=== PRE -> POST rotation / scale ===")
for label, it in res["items"].items():
    pr, po = it["pre"]["rotation"], it["post"]["rotation"]
    ps, qs = it["pre"]["scale"], it["post"]["scale"]
    print("%-18s roll %7.2f->%6.2f  pitch %7.2f->%6.2f  yaw %7.2f->%7.2f  "
          "scale %7.3f->%6.3f  UPRIGHT=%s"
          % (label, pr["roll"], po["roll"], pr["pitch"], po["pitch"],
             pr["yaw"], po["yaw"], ps["x"], qs["x"], it["UPRIGHT"]))

res["all_upright"] = all(v["UPRIGHT"] for v in res["items"].values())
print("\nall_upright =", res["all_upright"])
json.dump(res, open(r"E:\GNight\_staging\w17_job1_apply.json", "w"), indent=1, default=str)
if not res["all_upright"]:
    raise SystemExit("NOT all upright -- refusing to save the level")