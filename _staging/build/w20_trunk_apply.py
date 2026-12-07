"""W20 JOB 2 step 2: re-place the dead trunks whose scale was derived on the wrong axis.

WHAT IS ACTUALLY WRONG, MEASURED (not inherited):
  `SM_Park_DeadTrunk2` has local bounds X 405.350 / Y 105.661 / Z 105.372 cm
  (derived from two actors with different rotations that agree to 0.001 cm --
   AAA_Dead_02 at rot(0,0,0) and AAA_Dead_08 at rot(0,-90,0)).
  The four actors placed from it all sit at scale 4.933586, and
      520 / 105.372 = 4.9349
  which is `axis="z"`: the target taken off the Z extent of a mesh that is long in X.
  Result: a 1999.83 cm = 20 m log.  So the axis bug is REAL AND LIVE.

  ⛔ The brief's "Reading Z gave scale 1.000" is REFUTED -- the live scale is 4.933586.
  ⛔ The brief's "scale 0.260" is the RATIO 520/1999.83, not the actor scale. Writing
     0.260 into the actor would give an X extent of 105.4 cm (1.05 m), not 5.2 m.
     The value that actually makes X read 520 cm is 520/405.350 = 1.282841, which is
     the same number written as current_scale x ratio.

THE FIX (and only this):
  scale 4.933586 -> 1.282841 on all four SM_Park_DeadTrunk2 actors, and loc.z shifted
  so the log's underside sits at the ground contact every correctly-placed fallen
  timber in this park already sits at (-3.328 cm, AAA_DeadTrunk_01..04, all four).
  x, y and rotation are NOT touched -- the transposed rotations on this family are a
  SEPARATE defect (art_pass_park_v2.py:1695 arg order) and are reported, not silently
  rewritten.
  Post-conditions are asserted, including an 8-corner AABB prediction from the mesh
  bounds and the live rotation, so a number that merely looks right cannot pass.
"""
import hashlib
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
OUT = r"E:\GNight\_staging\w20_trunk_apply.json"

TARGET_LEN_CM = 520.0
GROUND_Z_CM = -3.328          # AAA_DeadTrunk_01..04, all four, post-W17
# local bounds of SM_Park_DeadTrunk2, derived and cross-checked in w20_trunk_arith.py
MESH_LOCAL = {"x": 405.350, "y": 105.661, "z": 105.372}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


def mat(roll, pitch, yaw):
    """UE rotator -> row-major 3x3, R = Rz(yaw) . Ry(pitch) . Rx(roll)."""
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr]]


def predict(mrot, s):
    """World AABB extent from local mesh bounds, rotation and uniform scale."""
    R = mat(*[mrot[k] for k in ("roll", "pitch", "yaw")])
    return [round(s * sum(abs(R[i][j]) * MESH_LOCAL[ax] for j, ax in enumerate("xyz")), 2)
            for i in range(3)]


m = MCP()
m.connect()
res = {"step": "w20_dead_trunks",
       "target_len_cm": TARGET_LEN_CM, "ground_z_cm": GROUND_Z_CM,
       "mesh_local_cm": MESH_LOCAL,
       "bp_threat_sha_start": sha(BP), "bp_threat_size_start": os.path.getsize(BP)}

cur = rv(m.call(SCENE, "get_current_level", {}))
res["assert_current_level"] = cur
assert cur == MAP, "wrong world %r" % cur

hits = rv(m.call(SCENE, "find_actors", {"name": "AAA_Dead", "tag": "", "collision_channels": []}))
res["family_found"] = len(hits)

targets, controls = [], []
for h in hits:
    ref = h["refPath"]
    lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    comps = rv(m.call(ACTOR, "get_components", {"actor": {"refPath": ref}}))
    mesh = None
    for c in comps or []:
        p = rv(m.call(OBJ, "get_properties", {"instance": c, "properties": ["StaticMesh"]}))
        if isinstance(p, str):
            try:
                v = json.loads(p).get("StaticMesh")
            except Exception:
                continue
            if isinstance(v, dict) and v.get("refPath"):
                mesh = v["refPath"].split(".")[-1]
                break
    xf = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    bn = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    rec = {"label": lab, "ref": ref, "mesh": mesh,
           "pre_loc": xf["location"], "pre_rot": xf["rotation"], "pre_scale": xf["scale"],
           "pre_aabb": bn,
           "pre_size_cm": [round(bn["max"][k] - bn["min"][k], 2) for k in "xyz"]}
    (targets if mesh == "SM_Park_DeadTrunk2" else controls).append(rec)

new_scale = TARGET_LEN_CM / MESH_LOCAL["x"]
res["derived_new_scale"] = round(new_scale, 6)
res["axis_z_would_have_given"] = round(TARGET_LEN_CM / MESH_LOCAL["z"], 6)
res["live_scale_all_targets"] = sorted({round(t["pre_scale"]["x"], 6) for t in targets})

# The HEAD reading, so the receipt's "before" column is the committed state and not
# whatever this script last wrote. _staging/w20_trunk_measure.json was taken against
# HEAD in a separate process before anything was edited.
HEAD = {r["label"]: r for r in
        json.load(open(r"E:\GNight\_staging\w20_trunk_measure.json", encoding="utf-8"))["family"]}
res["head_state_source"] = "_staging/w20_trunk_measure.json (measured against HEAD a2c685c)"

print("targets (SM_Park_DeadTrunk2): %d | control actors: %d" % (len(targets), len(controls)))
print("mesh local X %.3f cm -> new scale %.6f (axis='z' would have been %.6f)\n"
      % (MESH_LOCAL["x"], new_scale, res["axis_z_would_have_given"]))

for t in targets:
    pre_pred = predict(t["pre_rot"], t["pre_scale"]["x"])
    ok_pre = max(abs(pre_pred[i] - t["pre_size_cm"][i]) for i in range(3)) < 1.0
    # LOCATION. A uniform actor scale scales every local offset about the actor
    # origin by (new_s / old_s), for any rotation, because the local mesh box is
    # symmetric: world = loc + R . (s . local). So the underside offset from the
    # origin scales linearly, and only the ORIGIN has to move.
    #
    # ⛔ The first attempt at this subtracted the half-extent as well and put the
    # logs 400-1700 cm into the air. It failed its own OK_ground gate, and the
    # failure is what pinned the model down: with loc.z set to +418.55 the measured
    # underside came back +376.44, and 418.55 - 376.44 = 42.10 = the underside offset
    # the NEW scale implies. So world_min_z = loc.z + local_underside(new_s), exactly.
    local_under_pre = t["pre_aabb"]["min"]["z"] - t["pre_loc"]["z"]
    local_under_new = local_under_pre * (new_scale / t["pre_scale"]["x"])
    new_loc_z = GROUND_Z_CM - local_under_new
    t["derived_local_underside_pre"] = round(local_under_pre, 3)
    t["derived_local_underside_new"] = round(local_under_new, 3)
    t["derived_loc_z"] = round(new_loc_z, 3)
    t["pre_prediction_cm"] = pre_pred
    t["pre_prediction_matches_measured"] = ok_pre

    rv_ok = rv(m.call(ACTOR, "set_actor_transform", {
        "actor": {"refPath": t["ref"]},
        "xform": {"location": {"x": t["pre_loc"]["x"], "y": t["pre_loc"]["y"], "z": new_loc_z},
                  "rotation": {"roll": t["pre_rot"]["roll"], "pitch": t["pre_rot"]["pitch"],
                               "yaw": t["pre_rot"]["yaw"]},
                  "scale": {"x": new_scale, "y": new_scale, "z": new_scale}},
        "worldspace": True}))
    post_x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": t["ref"]}}))
    post_b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": t["ref"]}}))
    post_size = [round(post_b["max"][k] - post_b["min"][k], 2) for k in "xyz"]
    post_pred = predict(post_x["rotation"], post_x["scale"]["x"])
    t.update({"set_ok": rv_ok, "post_loc": post_x["location"], "post_rot": post_x["rotation"],
              "post_scale": post_x["scale"], "post_aabb": post_b, "post_size_cm": post_size,
              "post_prediction_cm": post_pred})
    t["OK_scale"] = all(abs(post_x["scale"][k] - new_scale) < 0.001 for k in "xyz")
    t["OK_rot_untouched"] = all(abs(post_x["rotation"][k] - t["pre_rot"][k]) < 0.01
                                for k in ("roll", "pitch", "yaw"))
    t["OK_xy_untouched"] = (abs(post_x["location"]["x"] - t["pre_loc"]["x"]) < 0.01 and
                            abs(post_x["location"]["y"] - t["pre_loc"]["y"]) < 0.01)
    t["OK_ground"] = abs(post_b["min"]["z"] - GROUND_Z_CM) < 0.5
    t["ground_residual_cm"] = round(post_b["min"]["z"] - GROUND_Z_CM, 3)
    t["OK_prediction"] = max(abs(post_pred[i] - post_size[i]) for i in range(3)) < 1.0
    t["long_axis_cm"] = max(post_size)
    t["head_size_cm"] = HEAD.get(t["label"], {}).get("aabb_size_cm")
    t["head_scale"] = HEAD.get(t["label"], {}).get("scale")
    t["head_aabb_min_z"] = (HEAD.get(t["label"], {}).get("aabb", {}) or {}).get("min", {}).get("z")
    t["head_loc_z"] = (HEAD.get(t["label"], {}).get("loc", {}) or {}).get("z")
    t["pre_size_cm"] = t["head_size_cm"]
    t["pre_scale"] = t["head_scale"]
    t["pre_loc"] = HEAD.get(t["label"], {}).get("loc")
    t["pre_rot"] = HEAD.get(t["label"], {}).get("rot_roll_pitch_yaw")
    t["pre_aabb"] = HEAD.get(t["label"], {}).get("aabb")
    print("  %-16s scale %7.4f -> %7.4f | loc.z %8.2f -> %8.2f | AABB %s -> %s"
          % (t["label"], t["pre_scale"]["x"], post_x["scale"]["x"],
             t["pre_loc"]["z"], post_x["location"]["z"], t["pre_size_cm"], post_size))
    print("                 rot (%.1f,%.1f,%.1f) UNCHANGED | xy unchanged | set=%s"
          % (post_x["rotation"]["roll"], post_x["rotation"]["pitch"], post_x["rotation"]["yaw"], rv_ok))

res["targets"] = targets
res["controls"] = controls

print("\nCONTROLS -- the families that must NOT move, read live:")
for c in controls:
    print("  %-18s %-22s AABB %s" % (c["label"], c["mesh"], c["pre_size_cm"]))

res["bp_threat_sha_before_save"] = sha(BP)
res["bp_threat_size_before_save"] = os.path.getsize(BP)
json.dump(res, open(OUT, "w"), indent=1, default=str)

allok = all(t["OK_scale"] and t["OK_rot_untouched"] and t["OK_xy_untouched"] and t["OK_ground"]
            and t["OK_prediction"] for t in targets)
res["all_ok"] = allok
json.dump(res, open(OUT, "w"), indent=1, default=str)
print("\nall_ok =", allok)
print("wrote", OUT)
if not allok:
    raise SystemExit("post-conditions not met -- NOT saving")