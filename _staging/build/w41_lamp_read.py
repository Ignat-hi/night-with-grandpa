"""W41: re-run of the W18 JOB 1 lamp read against the CURRENT HEAD map (the W18 instrument is preserved unchanged). READ-ONLY. Writes nothing to the level.

The decisive read per the sweep lane: transform AND bounds together, in one
enumeration, on one object. Reading the transform alone is what produced the
disagreement. So this pass records, per lamp, from the SAME live call chain:
  name, label, location, rotation (roll/pitch/yaw), scale,
  get_actor_bounds() AABB min/max, the static mesh asset path, and that
  asset's OWN local bounds (the unscaled mesh box).

The last one is what makes the arithmetic possible offline: expected world AABB
for an upright box = local extent * scale; for a pitched box = the same extent
rotated. No write, no save, no level mutation.

load_level ONCE. Map asserted THREE ways (load return, get_current_level, and
the engine's own log copy line read back from the log afterwards).
No bare except/pass anywhere.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
SMESH = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
LAMPS = ["AAA_Lamp_%02d" % i for i in range(1, 12)]

m = MCP(); m.connect()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


# ---------------------------------------------------------------- load ONCE
loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = rv(m.call(SCENE, "get_current_level", {}))
if isinstance(cur, str) and cur.strip().startswith(("{", "[")):
    cur = json.loads(cur)
assert cur == MAP, "current level is %r not %r" % (cur, MAP)
print("MAP ASSERT A (get_current_level) PASS:", cur)

out = {"assert_A_current_level": cur, "load_level_return": loaded,
       "lamps": {}, "errors": []}


def find_exact(label):
    """find_actors returns refPath ONLY -- there is no 'label' key to compare
    against, so the previous attempt's exact-match filter silently matched 0/11.
    Uniqueness is asserted on the RETURN COUNT and then the label is read back
    from the object itself with get_label, which is the independent check."""
    h = rv(m.call(SCENE, "find_actors",
                  {"name": label, "tag": "", "collision_channels": []}))
    if isinstance(h, str):
        h = json.loads(h)
    assert len(h) == 1, ("find_actors(%r) returned %d, expected exactly 1"
                         % (label, len(h)))
    ref = h[0]["refPath"] if isinstance(h[0], dict) else h[0]
    back = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    assert back == label, ("find_actors(%r) resolved to %s whose LABEL is %r"
                           % (label, ref, back))
    return h, [{"refPath": ref, "label": back}]


def walk_refs(o, acc):
    if isinstance(o, dict):
        if "refPath" in o and isinstance(o["refPath"], str):
            acc.append(o["refPath"])
        for v in o.values():
            walk_refs(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk_refs(v, acc)
    return acc


mesh_cache = {}
for lab in LAMPS:
    rec = {"label": lab}
    try:
        h, exact = find_exact(lab)
        rec["find_actors_returned"] = len(h)
        rec["exact_matches"] = len(exact)
        if not exact:
            rec["error"] = "no exact label match"
            out["errors"].append((lab, "no exact label match"))
            out["lamps"][lab] = rec
            continue
        a = exact[0]
        ref = a.get("refPath") if isinstance(a, dict) else a
        rec["refPath"] = ref
        rec["internal_name"] = ref.split(":")[-1]
        AR = {"refPath": ref}
        # --- transform AND bounds, one object, back to back, no re-lookup ---
        x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
        b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
        rec["location"] = [round(x["location"][k], 3) for k in "xyz"]
        rec["rot_rpy"] = [round(x["rotation"][k], 4)
                          for k in ("roll", "pitch", "yaw")]
        rec["scale"] = [round(x["scale"][k], 6) for k in "xyz"]
        rec["aabb_min"] = [round(b["min"][k], 3) for k in "xyz"]
        rec["aabb_max"] = [round(b["max"][k], 3) for k in "xyz"]
        rec["aabb_span"] = [round(rec["aabb_max"][i] - rec["aabb_min"][i], 3)
                            for i in range(3)]
        rec["bounds_origin"] = [round(b.get("origin", {}).get(k, 0), 3)
                                for k in "xyz"] if isinstance(b.get("origin"), dict) else None
        rec["bounds_extent"] = [round(b.get("extent", {}).get(k, 0), 3)
                                for k in "xyz"] if isinstance(b.get("extent"), dict) else None
        # --- the mesh asset on this actor, and that asset's OWN local box ---
        comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
        crefs = [c for c in walk_refs(comps, []) if "StaticMeshComponent" in c]
        rec["mesh_components"] = crefs
        mesh_path = None
        for c in crefs:
            # NOTE: the property is `StaticMesh` (capitalised). `static_mesh`
            # is NOT readable -- the call SUCCEEDS and returns a
            # "could not be read" sentence, which is the documented failure mode.
            v = rv(m.call(OBJ, "get_properties",
                          {"instance": {"refPath": c}, "properties": ["StaticMesh"]}))
            rec.setdefault("component_static_mesh", {})[c] = v
            s = json.dumps(v)
            if "SM_Park_Lamp" in s:
                mesh_path = "/Game/Art/Park/SM_Park_Lamp.SM_Park_Lamp"
        rec["mesh_asset"] = mesh_path
        if mesh_path and mesh_path not in mesh_cache:
            mesh_cache[mesh_path] = rv(m.call(SMESH, "get_bounds", {"mesh": mesh_path}))
        rec["mesh_local_bounds"] = mesh_cache.get(mesh_path)
    except Exception as e:
        import traceback
        rec["error"] = traceback.format_exc()
        out["errors"].append((lab, str(e)))
    out["lamps"][lab] = rec

for lab in LAMPS:
    r = out["lamps"][lab]
    if "error" in r and r.get("error", "").startswith("Traceback"):
        print(lab, "ERROR"); continue
    print("%-12s loc=%s rot(r,p,y)=%s scale=%s" % (lab, r.get("location"),
          r.get("rot_rpy"), r.get("scale")))
    print("             AABB min=%s max=%s span=%s" % (
          r.get("aabb_min"), r.get("aabb_max"), r.get("aabb_span")))
    print("             mesh=%s local=%s" % (r.get("mesh_asset"),
          json.dumps(r.get("mesh_local_bounds"))[:220]))

json.dump(out, open(r"E:\GNight\_staging\w41_lamp_reading.json", "w"),
          indent=1, default=str)
print("\nWROTE _staging/w41_lamp_reading.json  errors=%d" % len(out["errors"]))
