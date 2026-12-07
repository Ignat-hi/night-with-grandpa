"""W21 J2 step 1+3: MEASURE the dead-trunk family live and verify the 20 m fix.

Read-only. Loads the level EXPLICITLY and asserts the map name three independent
ways before touching anything (AGENTS.md trap 7: EditorStartupMap is the park, and
every script boots there without saying so).

The three ways, this session:
  way1  SceneTools.get_current_level
  way2  the engine's own LogPlayLevel / "Load of map" line in the live log
  way3  a park-UNIQUE actor enumeration (AAA_Treeline_05 exists only in L_ParkNight)
         + AssetTools.exists on the map package
"""
import hashlib
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
UMAP = r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
OUT = r"E:\GNight\_staging\w21_trunk_measure.json"
LIVELOG = os.environ.get("W21_LIVELOG", r"E:\GNight\Saved\Logs\NightWithGrandpa.log")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


def rv(r):
    t = r["result"]["content"][0]["text"] if isinstance(r, dict) and "result" in r else json.dumps(r)
    return json.loads(t).get("returnValue")


def read_tail_log(path, nlines=400):
    """Shared-handle read; the editor holds -abslog open."""
    try:
        fs = open(path, "r", encoding="utf-8", errors="replace")
        try:
            lines = fs.readlines()
            return lines[-nlines:]
        finally:
            fs.close()
    except Exception as e:
        return ["<unreadable: %s>" % e]


m = MCP()
m.connect()
res = {
    "bp_threat_sha_start": sha(BP), "bp_threat_size_start": os.path.getsize(BP),
    "umap_sha_start": sha(UMAP), "umap_size_start": os.path.getsize(UMAP),
}

# ---------------- map identity, three independent ways -------------------------
NO_LOAD = "--no-load" in sys.argv
if NO_LOAD:
    # The night runner already called load_level ONCE. Reloading the same map here
    # would be a second world swap for no measurement gain.
    print("--no-load: trusting the caller's single load_level")
else:
    rv(m.call(SCENE, "load_level", {"level_path": MAP}))
    time.sleep(8)
cur = rv(m.call(SCENE, "get_current_level", {}))
res["map_way1_get_current_level"] = cur
print("way1 get_current_level =", cur)

loglines = read_tail_log(LIVELOG, 600)
# Editor mode has no LogPlayLevel; the engine's own equivalent is the `Cmd: MAP LOAD
# FILE="...L_ParkNight.umap"` echo. (The UEDPIE_0_ copy line only exists once PIE is
# up, which is the night run's job.)
pl = [l for l in loglines if "MAP LOAD FILE=" in l and "L_ParkNight" in l]
res["map_way2_engine_cmd_mapload"] = [l.strip()[:200] for l in pl[-3:]]
print("way2 engine Cmd: MAP LOAD hits in live log =", len(pl))
for l in pl[-2:]:
    print("   ", l.strip()[:190])

uniq = rv(m.call(SCENE, "find_actors", {"name": "AAA_Treeline_05", "tag": "",
                                       "collision_channels": []}))
res["map_way3_park_unique_actor_count"] = len(uniq or [])
res["map_way3_asset_exists"] = rv(m.call(ASSET, "exists", {"path": MAP}))
print("way3 AAA_Treeline_05 count =", len(uniq or []),
      "| map asset exists =", res["map_way3_asset_exists"])

assert cur == MAP, "way1 FAILED: %r" % cur
assert len(pl) >= 1, "way2 FAILED: no LogPlayLevel for L_ParkNight in the live log"
assert len(uniq or []) >= 1 and res["map_way3_asset_exists"], "way3 FAILED"
print("MAP IDENTITY: all three ways OK\n")

# ---------------- the dead-trunk family --------------------------------------
hits = rv(m.call(SCENE, "find_actors", {"name": "AAA_Dead", "tag": "",
                                       "collision_channels": []}))
hits = hits or []
print("find_actors('AAA_Dead') ->", len(hits), "actors")
res["family_count"] = len(hits)

rows = []
for h in hits:
    ref = h["refPath"]
    lab = h.get("label") or rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    xf = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    bn = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    mesh = None
    for c in (rv(m.call(ACTOR, "get_components", {"actor": {"refPath": ref}})) or []):
        p = rv(m.call(OBJ, "get_properties", {"instance": c, "properties": ["StaticMesh"]}))
        if not isinstance(p, str):
            continue
        try:
            d = json.loads(p)
        except Exception:
            continue
        v = d.get("StaticMesh")
        if isinstance(v, dict) and v.get("refPath"):
            mesh = v["refPath"].split(".")[-1]
        break
    size = [round(bn["max"][k] - bn["min"][k], 2) for k in "xyz"]
    rows.append({"label": lab, "mesh": mesh,
                 "loc": {k: round(xf["location"][k], 3) for k in "xyz"},
                 "rot_roll_pitch_yaw": {k: round(xf["rotation"][k], 3) for k in ("roll", "pitch", "yaw")},
                 "scale": {k: round(xf["scale"][k], 9) for k in "xyz"},
                 "aabb_size_cm": size, "aabb_min": bn["min"], "aabb_max": bn["max"]})
    print("%-18s %-22s scale=%.9f  AABB=%s" % (lab, mesh, xf["scale"]["x"], size))

res["family"] = rows

# ---------------- the two named actors in the brief ---------------------------
def row(label):
    for r in rows:
        if r["label"] == label:
            return r
    return None


TARGET = "AAA_Dead_02"      # dead_tree_trunk_02, SM_Park_DeadTrunk2, was 20 m in X
SIBLING = "AAA_DeadTrunk_01"  # the ~3.66 m sibling
res["named"] = {}
for lab in (TARGET, SIBLING):
    r = row(lab)
    res["named"][lab] = r
    print("\n%s : %s\n   scale=%s\n   AABB=%s" % (lab, r["mesh"], r["scale"], r["aabb_size_cm"]))

t = row(TARGET)
s = row(SIBLING)
res["verdict"] = {
    "target_label": TARGET, "target_mesh": t["mesh"], "target_scale": t["scale"],
    "target_x_cm": t["aabb_size_cm"][0],
    "target_long_axis_cm": max(t["aabb_size_cm"]),
    "sibling_label": SIBLING, "sibling_mesh": s["mesh"],
    "sibling_long_axis_cm": max(s["aabb_size_cm"]),
    "TARGET_IS_20M": t["aabb_size_cm"][0] > 1500.0,
    "TARGET_IN_4_TO_6M": 400.0 < t["aabb_size_cm"][0] < 700.0,
    "SIBLING_IS_3_66M": abs(max(s["aabb_size_cm"]) - 366.12) < 1.0,
}
json.dump(res, open(OUT, "w"), indent=1, default=str)
print("\nverdict:", json.dumps(res["verdict"], indent=1))
print("wrote", OUT)
print("BP_Threat SHA256 =", res["bp_threat_sha_start"], res["bp_threat_size_start"])
print("umap      SHA256 =", res["umap_sha_start"], res["umap_size_start"])
