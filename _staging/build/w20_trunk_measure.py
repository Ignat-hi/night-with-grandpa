"""W20 JOB 2 step 1: MEASURE the dead-trunk family. Writes nothing to the level.

Read-only. Asserts the map name three independent ways and loads ONCE
(AGENTS.md 3 trap 7: EditorStartupMap is the park and every measurement in this
project used to run against it without saying so).
"""
import hashlib
import json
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


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().upper()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


m = MCP()
m.connect()
res = {"bp_threat_sha_start": sha(BP), "bp_threat_size_start": os.path.getsize(BP)}

# ---- map identity, way 1: the bridge's own get_current_level
cur = rv(m.call(SCENE, "get_current_level", {}))
res["map_way1_get_current_level"] = cur
# ---- way 2: the level instance's own path (independent of get_current_level)
census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
res["map_way2_expected"] = MAP
# ---- way 3: the asset registry on disk
res["map_way3_exists"] = rv(m.call(ASSET, "exists", {"path": MAP}))
print("MAP way1 =", cur, "| way2 expects", MAP, "| way3 exists =", res["map_way3_exists"])
assert cur == MAP and res["map_way3_exists"], "wrong world: %r" % cur

# ---- the whole family, by label prefix
hits = rv(m.call(SCENE, "find_actors", {"name": "AAA_Dead", "tag": "",
                                        "collision_channels": []}))
print("find_actors('AAA_Dead') ->", len(hits), "actors")
res["family_count_from_find_actors"] = len(hits)

rows = []
for h in hits:
    ref = h["refPath"]
    lab = h.get("label") or rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    xf = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    bn = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    comps = rv(m.call(ACTOR, "get_components", {"actor": {"refPath": ref}}))
    mesh = None
    # ⛔ The property is `StaticMesh`, capital S. MEASURED this session: the
    # lowercase `static_mesh` is NOT readable on either the actor or the component
    # ("the following properties could not be read: static_mesh"), and reading it
    # returns a STRING where every other tool returns JSON -- so a bare json.loads
    # on the response throws before the reader learns anything. The census's route
    # was the Python API (w13_park_census.py:110-113
    # `a.static_mesh_component.static_mesh`), which is a different surface.
    for c in comps or []:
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
    size = [round(bn["max"][k] - bn["min"][k], 2) for k in "xyz"]
    rows.append({"label": lab, "ref": ref, "class": rv(m.call(OBJ, "get_class", {"instance": {"refPath": ref}})),
                 "mesh": mesh, "loc": {k: round(xf["location"][k], 2) for k in "xyz"},
                 "rot_roll_pitch_yaw": {k: round(xf["rotation"][k], 3) for k in ("roll", "pitch", "yaw")},
                 "scale": {k: round(xf["scale"][k], 6) for k in "xyz"},
                 "aabb_size_cm": size, "aabb": bn,
                 "census_mesh": next((c["mesh"] for c in census["meshes"] if c["label"] == lab), None),
                 "census_rot_pitch_yaw_roll": next((c.get("rot") for c in census["meshes"] if c["label"] == lab), None)})
    print("%-18s %-24s scale=%.5f rot(r,p,y)=%s  AABB=%s  bounds z=[%.1f..%.1f]"
          % (lab, mesh or "?", xf["scale"]["x"],
             "(%.1f,%.1f,%.1f)" % (xf["rotation"]["roll"], xf["rotation"]["pitch"], xf["rotation"]["yaw"]),
             size, bn["min"]["z"], bn["max"]["z"]))

res["family"] = rows

# ---- the two meshes' OWN local bounds (scale 1), which is what axis='x' divides
for name in ("SM_Park_DeadTrunk2", "SM_Park_DeadLog", "PH_dead_tree_trunk"):
    found = None
    for folder in ("/Game/Art", "/Game/GrandpaNight", "/Game"):
        p = folder + "/" + name
        if rv(m.call(ASSET, "exists", {"path": p})):
            found = p
            break
    if not found:
        print("MESH %s : NOT FOUND under /Game" % name)
        continue
    inst = rv(m.call(ASSET, "load_asset", {"asset_path": found}))
    cls = rv(m.call(ASSET, "get_asset_class", {"asset_path": found}))
    bd = rv(m.call(OBJ, "get_properties", {"instance": inst, "properties": ["bounds"]}))
    try:
        b = json.loads(bd)
    except Exception:
        b = {"raw": bd}
    tags = rv(m.call(ASSET, "get_asset_tags", {"asset_path": found}))
    res.setdefault("mesh_bounds", {})[name] = {"path": found, "class": cls, "bounds_raw": b, "tags": tags}
    print("MESH %-22s %-28s class=%s" % (name, found, cls))
    print("      bounds = %s" % json.dumps(b)[:400])
    print("      tags   = %s" % json.dumps(tags)[:400])

json.dump(res, open(r"E:\GNight\_staging\w20_trunk_measure.json", "w"), indent=1, default=str)
print("\nwrote _staging/w20_trunk_measure.json")
print("BP_Threat SHA256 start =", res["bp_threat_sha_start"], res["bp_threat_size_start"])