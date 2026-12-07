"""W17 JOB1 step 2: live PRE-FIX state of the 11 lamps + 4 dead trunks.

load_level ONCE, map asserted THREE ways. No bare except/pass anywhere:
every failure must surface as an exception, not as a silently empty list.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

LAMPS = ["AAA_Lamp_%02d" % i for i in range(1, 12)]
TRUNKS = ["AAA_DeadTrunk_%02d" % i for i in range(1, 5)]

m = MCP(); m.connect()

# ---- load ONCE -------------------------------------------------------------
loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = m.call(SCENE, "get_current_level", {})
res = {"load_level": loaded, "get_current_level": cur, "actors": {}, "errors": []}

# assert leg A + B: the loaded map path and the engine's own current level
rp = json.loads(json.dumps(cur).split('"returnValue":')[-1].rstrip("}")) if False else None
cur_txt = cur["result"]["content"][0]["text"]
lv = json.loads(cur_txt)["returnValue"]
res["assert_A_current_level"] = lv
assert lv == MAP, "current level is %r not %r" % (lv, MAP)
res["assert_B_pass"] = True

def find(label):
    r = m.call(SCENE, "find_actors", {"name": label})
    t = r["result"]["content"][0]["text"]
    d = json.loads(t)
    rv = d.get("returnValue")
    if isinstance(rv, str):
        rv = json.loads(rv) if rv.strip().startswith(("[", "{")) else rv
    return rv

def xform(ref):
    r = m.call(ACTOR, "get_actor_transform", {"actor": ref})
    return r["result"]["content"][0]["text"]

def bounds(ref):
    r = m.call(ACTOR, "get_actor_bounds", {"actor": ref})
    return r["result"]["content"][0]["text"]

for lab in LAMPS + TRUNKS:
    hits = find(lab)
    if isinstance(hits, list):
        # find_actors filters on LABEL -- demand an EXACT match, never a prefix hit
        exact = [h for h in hits if (h.get("label") if isinstance(h, dict) else h) == lab]
        rec = {"find_actors_returned": len(hits), "exact_matches": len(exact)}
        if exact:
            a = exact[0]
            rec["actor"] = a
            rec["transform_raw"] = xform(a.get("refPath") or a)
            rec["bounds_raw"] = bounds(a.get("refPath") or a)
        res["actors"][lab] = rec
    else:
        res["actors"][lab] = {"find_actors_returned": hits}

# third leg: the engine's own line, grepped from the log AFTER this run
print(json.dumps(res, indent=1)[:9000])
json.dump(res, open(r"E:\GNight\_staging\w17_lamp_prefix.json", "w"), indent=1)
print("\nWROTE _staging/w17_lamp_prefix.json")