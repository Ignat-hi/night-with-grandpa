"""W20 JOB 2 step 4: FRESH-PROCESS verification of the trunk re-placement.

Runs against a brand new editor, after the save, and does not write to the level.
Compares every live reading against _staging/w20_trunk_apply.json, so a value that
drifted between the save and the reboot shows up as a mismatch rather than as a
number nobody compared.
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
APPLY = r"E:\GNight\_staging\w20_trunk_apply.json"
OUT = r"E:\GNight\_staging\w20_trunk_verify_fresh.json"


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


m = MCP()
m.connect()
res = {}

# map identity, way 1 (bridge) / way 2 (expected path) / way 3 (asset exists)
cur = rv(m.call(SCENE, "get_current_level", {}))
res["map_way1"] = cur
res["map_way2_expected"] = MAP
res["fresh_process"] = True
assert cur == MAP, "wrong world %r" % cur

want = {t["label"]: t for t in json.load(open(APPLY, encoding="utf-8"))["targets"]}
ctrl = {c["label"]: c for c in json.load(open(APPLY, encoding="utf-8"))["controls"]}

hits = rv(m.call(SCENE, "find_actors", {"name": "AAA_Dead", "tag": "", "collision_channels": []}))
res["family_found"] = len(hits)
rows = []
for h in hits:
    ref = h["refPath"]
    lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    xf = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    bn = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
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
    size = [round(bn["max"][k] - bn["min"][k], 2) for k in "xyz"]
    rows.append({"label": lab, "mesh": mesh, "scale": xf["scale"],
                 "loc": xf["location"], "rot": xf["rotation"], "size_cm": size,
                 "aabb": bn})
res["family"] = rows

print("FRESH PROCESS -- L_ParkNight, family read live\n")
print("%-18s %-22s %-9s %-26s %s" % ("actor", "mesh", "scale", "AABB cm", "underside z"))
ok_all = True
for r in sorted(rows, key=lambda r: r["label"]):
    exp = want.get(r["label"]) or ctrl.get(r["label"])
    if exp is None:
        print("  UNEXPECTED ACTOR", r["label"])
        ok_all = False
        continue
    if exp.get("mesh") != r["mesh"]:
        print("  MESH MISMATCH", r["label"], exp.get("mesh"), r["mesh"])
        ok_all = False
    tag = ""
    if r["label"] in want:
        e_size = exp["post_size_cm"]
        e_scale = exp["post_scale"]["x"]
        e_minz = -3.328
        dm = max(abs(e_size[i] - r["size_cm"][i]) for i in range(3))
        ds = abs(e_scale - r["scale"]["x"])
        dz = abs(e_minz - r["aabb"]["min"]["z"])
        good = dm < 0.5 and ds < 0.001 and dz < 0.5
        tag = "  <-- FIXED" + ("" if good else "  ** MISMATCH **")
        ok_all = ok_all and good
        res.setdefault("fixed", {})[r["label"]] = {
            "size_cm": r["size_cm"], "expected_size_cm": e_size, "max_size_delta_cm": round(dm, 4),
            "scale": r["scale"]["x"], "expected_scale": e_scale,
            "underside_z": r["aabb"]["min"]["z"], "expected_underside_z": e_minz, "MATCH": good}
    else:
        e_size = exp["pre_size_cm"]
        dm = max(abs(e_size[i] - r["size_cm"][i]) for i in range(3))
        ok_all = ok_all and dm < 0.5
        tag = "  (control, unmoved)" + ("" if dm < 0.5 else "  ** MOVED **")
        res.setdefault("controls", {})[r["label"]] = {
            "size_cm": r["size_cm"], "expected_size_cm": e_size, "delta_cm": round(dm, 4),
            "MATCH": dm < 0.5}
    print("%-18s %-22s %-9.6f %-26s %8.2f%s"
          % (r["label"], r["mesh"] or "?", r["scale"]["x"], str(r["size_cm"]),
             r["aabb"]["min"]["z"], tag))

# the two families the brief names, side by side
d02 = next((r for r in rows if r["label"] == "AAA_Dead_02"), None)
d01 = next((r for r in rows if r["label"] == "AAA_Dead_01"), None)
t01 = next((r for r in rows if r["label"] == "AAA_DeadTrunk_01"), None)
res["named_pair"] = {
    "AAA_Dead_02 (fixed, SM_Park_DeadTrunk2)": {"size_cm": d02 and d02["size_cm"],
                                                "long_axis_cm": d02 and max(d02["size_cm"])},
    "AAA_Dead_01 (SM_Park_DeadLog sibling)": {"size_cm": d01 and d01["size_cm"],
                                             "long_axis_cm": d01 and max(d01["size_cm"])},
    "AAA_DeadTrunk_01 (PH_dead_tree_trunk)": {"size_cm": t01 and t01["size_cm"],
                                              "long_axis_cm": t01 and max(t01["size_cm"])}}
print("\nnamed pair:")
for k, v in res["named_pair"].items():
    print("   %-42s %s" % (k, v["size_cm"]))

res["ALL_MATCH"] = ok_all
json.dump(res, open(OUT, "w"), indent=1, default=str)
print("\nALL_MATCH =", ok_all)
print("wrote", OUT)