"""W32 lamp census: read-only. The probe precondition failed because AAA_Lamp_05
is ALREADY at the plan target ((-1200,1460,170) yaw 180, light at (-1200,1436,170)).
So: census all 11 housings + all 11 lights (transform, bounds, mesh path, light
loc) and judge offline against the plan acceptance criteria. NO WRITES, NO SAVE.
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT_JSON = r"E:\GNight\_staging\w32_lamp_census.json"

LAMPS = ["AAA_Lamp_%02d" % i for i in range(1, 12)]
LIGHTS = (["Lamp_%d" % i for i in range(4)]
          + ["ParkLamp_N0", "ParkLamp_N1", "ParkLamp_N2",
             "ParkLamp_S0", "ParkLamp_S1", "ParkLamp_W0", "ParkLamp_E0"])

m = MCP()
m.connect()


def rv(r):
    try:
        return json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    except Exception as exc:
        raise RuntimeError("unparseable MCP return: %s" % type(exc).__name__)


loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = rv(m.call(SCENE, "get_current_level", {}))
if isinstance(cur, str) and cur.strip().startswith(("{", "[")):
    cur = json.loads(cur)
if cur != MAP:
    raise RuntimeError("current level %r != %r" % (cur, MAP))
print("MAP ASSERT PASS:", cur, flush=True)


def build_label_map():
    # find_actors(name=) is a LOOSE matcher (e.g. 'Lamp_0' returns 10 hits),
    # so enumerate the 'Lamp' superset ONCE and resolve exact labels
    # client-side, verifying each with get_label like w18.
    h = rv(m.call(SCENE, "find_actors",
                  {"name": "Lamp", "tag": "", "collision_channels": []}))
    if isinstance(h, str):
        h = json.loads(h)
    refs = [x["refPath"] if isinstance(x, dict) else x for x in h]
    print("superset enumeration: %d refs" % len(refs), flush=True)
    label_map = {}
    for ref in refs:
        back = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
        label_map.setdefault(back, []).append(ref)
    return label_map


LABEL_MAP = build_label_map()


def find_one(label):
    matches = LABEL_MAP.get(label, [])
    if len(matches) != 1:
        raise RuntimeError("label %r resolved to %d actors" % (label, len(matches)))
    return matches[0]


def read_actor(label):
    ref = find_one(label)
    t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    if isinstance(t, str):
        t = json.loads(t)
    if isinstance(b, str):
        b = json.loads(b)
    rec = {"ref": ref, "transform": t, "bounds": b}
    try:
        comp = rv(m.call(ACTOR, "get_root_component", {"actor": {"refPath": ref}}))
        comp_ref = comp["refPath"] if isinstance(comp, dict) else comp
        props = rv(m.call(OBJ, "get_properties",
                          {"instance": {"refPath": comp_ref},
                           "properties": ["StaticMesh", "OverrideMaterials"]}))
        if isinstance(props, str):
            props = json.loads(props)
        rec["comp"] = props
    except Exception as exc:
        rec["comp_error"] = "%s" % type(exc).__name__
    return rec


out = {"map": cur, "lamps": {}, "lights": {}}
for lab in LAMPS:
    out["lamps"][lab] = read_actor(lab)
    t = out["lamps"][lab]["transform"]
    print("%-12s loc=(%7.1f,%7.1f,%6.1f) rot(p=%6.1f y=%6.1f r=%5.1f) scl=(%.2f,%.2f,%.2f)" % (
        lab, t["location"]["x"], t["location"]["y"], t["location"]["z"],
        t["rotation"]["pitch"], t["rotation"]["yaw"], t["rotation"]["roll"],
        t["scale"]["x"], t["scale"]["y"], t["scale"]["z"]), flush=True)
for lab in LIGHTS:
    out["lights"][lab] = read_actor(lab)
    t = out["lights"][lab]["transform"]
    print("%-12s loc=(%7.1f,%7.1f,%6.1f)" % (
        lab, t["location"]["x"], t["location"]["y"], t["location"]["z"]), flush=True)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
print("wrote", OUT_JSON, flush=True)
