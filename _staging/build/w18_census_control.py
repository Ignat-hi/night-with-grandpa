"""W18 JOB 1 part 4: is the census STALE, or did the lamps change?

Two candidate explanations for the census/live lamp disagreement:
  (a) the census was taken of a DIFFERENT map state (stale), or
  (b) the same map, and the lamps changed afterwards.

The control that separates them: compare census vs live on actors the art pass
did NOT touch the rotation of. If the census agrees with live everywhere except
the 11 lamps, the map is the same map and only the lamps differ. If it disagrees
broadly, the census is of an older map.

Also reports the editor's DIRTY state, because Job 2 loads a different level and
an unsaved L_ParkNight would be discarded by that load.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


cur = rv(m.call(SCENE, "get_current_level", {}))
assert cur == MAP, cur
print("MAP ASSERT A PASS:", cur)

census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
cby = {m_["label"]: m_ for m_ in census["meshes"]}


def live_of(label):
    h = rv(m.call(SCENE, "find_actors", {"name": label, "tag": "", "collision_channels": []}))
    if not h:
        return None
    ref = h[0]["refPath"] if isinstance(h[0], dict) else h[0]
    if rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}})) != label:
        return None
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    return {"loc": [round(x["location"][k], 2) for k in "xyz"],
            "rot_rpy": [round(x["rotation"][k], 2) for k in ("roll", "pitch", "yaw")],
            "scale": [round(x["scale"][k], 4) for k in "xyz"],
            "amin": [round(b["min"][k], 2) for k in "xyz"],
            "amax": [round(b["max"][k], 2) for k in "xyz"]}


# control set: 24 actors the art pass placed that are NOT lamps
CONTROL = ([("AAA_Cover_%02d" % i) for i in range(1, 13)] +
           [("AAA_Chain_%02d" % i) for i in range(1, 5)] +
           [("AAA_WallMoss_%02d" % i) for i in range(1, 5)] +
           ["SM_Gazebo", "SM_Carousel", "SM_Ground_Park_Geo"])

print("\n--- CONTROL: census vs live on NON-lamp actors ---")
same_loc = same_aabb = n = 0
rows = []
for lab in CONTROL:
    L = live_of(lab)
    if L is None:
        rows.append((lab, "NOT FOUND LIVE", None))
        continue
    C = cby.get(lab)
    if C is None:
        rows.append((lab, "not in census", None))
        continue
    n += 1
    dl = max(abs(L["loc"][k] - C["loc"][k]) for k in range(3))
    da = max(abs(L["amin"][k] - C["aabb_min"][k]) for k in range(3)) + \
         max(abs(L["amax"][k] - C["aabb_max"][k]) for k in range(3))
    same_loc += dl < 0.5
    same_aabb += da < 1.0
    rows.append((lab, "dloc=%.2f daabb=%.2f" % (dl, da),
                 "census_rot=%s live_rot_rpy=%s" % (C["rot"], L["rot_rpy"])))
for lab, a, b in rows:
    print("  %-20s %-26s %s" % (lab, a, b or ""))
print("  CONTROL SUMMARY: %d compared, loc match(<0.5cm)=%d, AABB match(<1cm)=%d"
      % (n, same_loc, same_aabb))

# dirty state of the loaded map -- decisive for whether Job 2's load_level
# would discard uncommitted park work
print("\n--- DIRTY / SAVE STATE of %s ---" % MAP)
for probe in ("L_ParkNight", "/Game/GrandpaNight/Maps/L_ParkNight"):
    try:
        r = m.call(ACTOR, "get_label", {"actor": {"refPath": probe}})
        print("  probe %s ->" % probe, r["result"]["content"][0]["text"][:200])
    except Exception as e:
        print("  probe %s raised" % probe, e)

json.dump({"control": rows, "n": n, "loc_match": same_loc, "aabb_match": same_aabb},
          open(r"E:\GNight\_staging\w18_census_control.json", "w"), indent=1)
print("\nWROTE _staging/w18_census_control.json")