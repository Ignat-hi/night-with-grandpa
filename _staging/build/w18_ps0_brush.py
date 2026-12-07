"""W18 JOB 3 step 11: the actor my channel filter hid -- Brush0.

Every mesh WorldStatic is eliminated (w18_ps0_candidates.json, 0/8 corners in
each of 5), and there are exactly 289 WorldStatic actors, ALL of them meshes, so
the blocker must be one of those -- OR the channel filter is not the whole roster.

It is not. In the no-channel-filter query at the capsule box, `Brush0` came back
(w18_ps0_sweep.json). Brush0 is the BSP builder brush: AGENTS.md's standing rule
says RepairDefaultBrush() re-spawns a 256 cm cube on every world init, and it is
named `Brush_0`, not `Brush_0`'s contents. A BSP brush carries BSP collision and
is a volume, so a mesh-component census structurally cannot see it.

Read it: bounds, transform, components, and whether it is WorldStatic at all.
No writes.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
CAP = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0
CBOX = {"min": {"x": CAP[0] - CAP_R, "y": CAP[1] - CAP_R, "z": CAP[2] - CAP_HH},
        "max": {"x": CAP[0] + CAP_R, "y": CAP[1] + CAP_R, "z": CAP[2] + CAP_HH}}
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."

m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


assert rv(m.call(SCENE, "get_current_level", {})) == MAP
print("MAP ASSERT A PASS:", MAP)

out = {}

for name in ("Brush_0", "Brush"):
    ref = L + name
    print("\n=== %s ===" % name)
    AR = {"refPath": ref}
    try:
        lab = rv(m.call(ACTOR, "get_label", {"actor": AR}))
        print("  label      :", lab)
        x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
        print("  loc        :", [round(x["location"][k], 2) for k in "xyz"])
        print("  rot r,p,y  :", [round(x["rotation"][k], 3) for k in ("roll", "pitch", "yaw")])
        print("  scale      :", [round(x["scale"][k], 4) for k in "xyz"])
        b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
        amin = [round(b["min"][k], 1) for k in "xyz"]
        amax = [round(b["max"][k], 1) for k in "xyz"]
        print("  AABB min   :", amin)
        print("  AABB max   :", amax)
        touches = all(amax[i] > CBOX["min"]["xyz"[i]] and amin[i] < CBOX["max"]["xyz"[i]]
                      for i in range(3))
        print("  AABB touches capsule box:", touches)
        comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
        print("  components :", json.dumps(comps)[:600])
        acc = []

        def walk(o):
            if isinstance(o, dict):
                if "refPath" in o and isinstance(o["refPath"], str):
                    acc.append(o["refPath"])
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(comps)
        for c in acc:
            kind = c.split(".")[-1].split(":")[0]
            print("    component %-28s kind=%s" % (kind, kind))
            for prop in ("CollisionEnabled", "CollisionObjectType", "BrushType",
                         "BrushColor", "bSuppressModel", "StaticMesh"):
                try:
                    v = rv(m.call(OBJ, "get_properties",
                                  {"instance": {"refPath": c}, "properties": [prop]}))
                    print("      %-22s %s" % (prop, json.dumps(v)[:150]))
                except Exception as e:
                    print("      %-22s READ FAILED %s" % (prop, str(e)[:70]))
        out[name] = {"label": lab, "amin": amin, "amax": amax, "touches": touches,
                     "components": acc}
    except Exception as e:
        print("  ERROR:", repr(e))
        out[name] = {"error": repr(e)}

# does the channel filter see it?
print("\n--- does find_actors(ObjectTypeQuery1) return the brush? ---")
for nm in ("Brush_0", "Brush"):
    h = rv(m.call(SCENE, "find_actors", {"name": nm, "tag": "",
                                         "collision_channels": []}))
    print("  label filter %-10s -> %s" % (nm, json.dumps(h)[:200]))

box = CBOX
h = rv(m.call(SCENE, "find_actors", {"bounds": box,
                                      "collision_channels": ["ObjectTypeQuery1"],
                                      "name": "", "tag": ""}))
print("  WorldStatic at the capsule box -> %s" % [x["refPath"].split(":")[-1] for x in (h or [])])

json.dump(out, open(r"E:\GNight\_staging\w18_ps0_brush.json", "w"), indent=1, default=str)
print("\nWROTE _staging/w18_ps0_brush.json")