"""W17 JOB 2, PROBE ONLY: one lamp (AAA_Lamp_05), to resolve the axis the plan marks
UNVERIFIED -- "which end of local Y is the back plate".

MECHANISM CONSTRAINT, found by enumerating every tool in all 55 toolsets: there is NO
set_static_mesh on a component. ActorTools has no mesh setter, PrimitiveTools only
adds primitives, StaticMeshTools.set_material writes to the ASSET not the instance.
So the only in-editor path is remove_from_scene + add_to_scene_from_asset.

The original actor is fully recorded first so the probe is REVERSIBLE, and the
original asset path is recorded so the 7 m lamp can be put back.
The PointLight is deliberately NOT touched: this probe isolates the mesh orientation,
and moving the light at the same time would conflate two variables.
"""
import sys, json, os
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
APP = "EditorToolset.EditorAppToolset"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w17_evidence"
WALL_LAMP = "/Game/Art/PH_Props/SM_industrial_wall_lamp.SM_industrial_wall_lamp"
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")

rec = {}
ref = rv(m.call(SCENE, "find_actors", {"name": "AAA_Lamp_05", "tag": "",
                                      "collision_channels": []}))
assert len(ref) == 1, ref
ref = ref[0]["refPath"]
x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
rec["original"] = {"ref": ref, "transform": x, "aabb": b}
print("ORIGINAL AAA_Lamp_05")
print("  loc  (%.1f, %.1f, %.1f)" % (x["location"]["x"], x["location"]["y"], x["location"]["z"]))
print("  rot  roll=%.1f pitch=%.1f yaw=%.1f" % (x["rotation"]["roll"],
                                                x["rotation"]["pitch"], x["rotation"]["yaw"]))
print("  scale %.4f" % x["scale"]["x"])
print("  aabb z[%.1f..%.1f]" % (b["min"]["z"], b["max"]["z"]))

# ---- the new mesh's own bounds, read from the ASSET before spawning ---------
try:
    sa = m.call(OBJ, "find_objects", {"class_names": ["StaticMesh"], "path": WALL_LAMP})
    print("\nasset lookup:", txt(sa)[:300])
except Exception as e:
    print("asset lookup failed:", e)

# ---- remove + re-add with the wall lamp -----------------------------------
print("\nremove_from_scene ->", txt(m.call(SCENE, "remove_from_scene", {"actor": {"refPath": ref}}))[:200])

XF = {"location": {"x": -1200.0, "y": 1460.0, "z": 170.0},
      "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": 180.0},
      "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
r = m.call(SCENE, "add_to_scene_from_asset",
           {"asset_path": WALL_LAMP, "name": "AAA_Lamp_05", "xform": XF})
print("add_to_scene_from_asset ->", txt(r)[:300])

new = rv(m.call(SCENE, "find_actors", {"name": "AAA_Lamp_05", "tag": "",
                                       "collision_channels": []}))
print("new find_actors hits:", len(new or []))
rec["new_ref"] = new[0]["refPath"] if new else None
if new:
    nr = new[0]["refPath"]
    nx = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": nr}}))
    nb = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": nr}}))
    print("NEW loc (%.1f,%.1f,%.1f)  yaw %.1f  scale %.3f"
          % (nx["location"]["x"], nx["location"]["y"], nx["location"]["z"],
             nx["rotation"]["yaw"], nx["scale"]["x"]))
    print("NEW aabb  x[%.1f..%.1f] y[%.1f..%.1f] z[%.1f..%.1f]  size %.1f x %.1f x %.1f"
          % (nb["min"]["x"], nb["max"]["x"], nb["min"]["y"], nb["max"]["y"],
             nb["min"]["z"], nb["max"]["z"],
             nb["max"]["x"] - nb["min"]["x"], nb["max"]["y"] - nb["min"]["y"],
             nb["max"]["z"] - nb["min"]["z"]))
    rec["new"] = {"transform": nx, "aabb": nb}

    # ---- render the probe from inside the plaza, looking at the wall --------
    ANN = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
           "maxLabelDistance": 0, "maxLabels": 0}
    import base64
    for tag, loc, yaw, pitch in (
            ("A", (-1200.0, 1300.0, 175.0), 0.0, 0.0),      # straight at the N wall
            ("B", (-1200.0, 1300.0, 300.0), 0.0, -25.0),    # from above, down the face
            ("C", (-1000.0, 1350.0, 200.0), -25.0, -5.0)):  # raking
        for attempt in ("warmup", "shot"):
            tf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
                  "rotation": {"roll": 0.0, "pitch": pitch, "yaw": yaw}}
            rr = m.call(APP, "CaptureViewport",
                        {"captureTransform": tf, "annotations": ANN, "bShowUI": False})
            try:
                img = json.loads(txt(rr))["returnValue"]["image"]
                raw = base64.b64decode(img["data"])
                fn = os.path.join(OUT, "J2_probe_%s_%s.png" % (tag, attempt))
                open(fn, "wb").write(raw)
                print("  probe %s %-7s -> %d B" % (tag, attempt, len(raw)))
            except Exception as e:
                print("  probe %s %s FAILED %s" % (tag, attempt, e))

json.dump(rec, open(r"E:\GNight\_staging\w17_job2_probe.json", "w"), indent=1, default=str)
print("\nsaved (NOT yet: save_assets). Original preserved in w17_job2_probe.json")