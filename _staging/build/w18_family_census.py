"""W18 JOB 1 part 2: is the census STALE, or does it describe a map state that
never shipped?

The census rows are an exact algebraic fingerprint of the Rotator arg-order bug
applied to the authored yaw (37*i), including FRotator's own |pitch|>90
normalisation. That is proven offline in w18_lamp_arith.py. What it does NOT
tell us is whether that state was ever ON DISK, or whether it is a live in-memory
state the census saw and nobody saved.

The test: art_pass_park_v2.py authors 36 AAA_Cover_*, 6 AAA_Chain_*, 16
AAA_WallMoss_* in addition to the 11 lamps. If the live map has those, the art
pass WAS applied to this map; if it has none of them, the census describes a map
the project does not have. Count them live, by LABEL, with the exact-match
assertion (find_actors returns refPath only -- never a 'label' key to compare).
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

m = MCP(); m.connect()
loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = json.loads(m.call(SCENE, "get_current_level",
                        {})["result"]["content"][0]["text"]).get("returnValue")
assert cur == MAP, cur
print("MAP ASSERT A PASS:", cur)


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


# full label census: enumerate a broad name filter per family and read each
# hit's label back from the object itself.
FAMILIES = {
    "AAA_Lamp": ["AAA_Lamp_%02d" % i for i in range(1, 12)],
    "AAA_Cover": ["AAA_Cover_%02d" % i for i in range(1, 40)],
    "AAA_Chain": ["AAA_Chain_%02d" % i for i in range(1, 10)],
    "AAA_WallMoss": ["AAA_WallMoss_%02d" % i for i in range(1, 20)],
    "AAA_DeadTrunk": ["AAA_DeadTrunk_%02d" % i for i in range(1, 6)],
    "AAA_ApronTree": ["AAA_ApronTree_%02d" % i for i in range(1, 10)],
    "AAA_Treeline": ["AAA_Treeline_%02d" % i for i in range(1, 25)],
}
present, absent, extras = {}, {}, {}
for fam, names in FAMILIES.items():
    p, a = [], []
    for lab in names:
        h = rv(m.call(SCENE, "find_actors",
                      {"name": lab, "tag": "", "collision_channels": []}))
        if isinstance(h, str):
            h = json.loads(h)
        hit = None
        for x in h:
            ref = x["refPath"] if isinstance(x, dict) else x
            back = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
            if back == lab:
                hit = {"refPath": ref, "label": back}
        if hit:
            p.append(lab)
        else:
            a.append(lab)
    present[fam] = p
    absent[fam] = a

for fam in FAMILIES:
    print("%-15s present %2d / asked %2d   -> %s"
          % (fam, len(present[fam]), len(FAMILIES[fam]),
             ("MISSING: " + ", ".join(absent[fam])) if absent[fam] else "(all present)"))

out = {"assert_A": cur, "present": present, "absent": absent,
       "census_present_counts": {"AAA_Lamp": 11, "AAA_Cover": 36,
                                 "AAA_Chain": 6, "AAA_WallMoss": 16}}
json.dump(out, open(r"E:\GNight\_staging\w18_family_census.json", "w"), indent=1)
print("\nWROTE _staging/w18_family_census.json")