"""w200_refpose.py -- is the 100x bone scale still in the bind chain? Read it, do not infer it.

THE MEASUREMENT THAT MOTIVATED THIS. w199's one-flag A/B put the same actor, same camera and same
frame budget either side of `bDisableClothSimulation`:

    sim OFF -> a clean, correctly proportioned draped figure, no shards at all
    sim ON  -> the garment torn into blades spanning tens of metres across the park

and the PRE-reimport uasset (`GN_Grandpa_v43.uasset.w185bak`, SHA256 6B3C33DE...) explodes exactly
the same way, so this is not a regression from the w185 reimport -- the cloak has been like this all
along, which is precisely the bar the owner set ("пока плащ не выглядит как плащ" / the cape must
look like a cape).

The project's own w30 receipt names the mechanism: the Grandpa bind chain carries a 100x bone scale
(metre->cm baked as bone scale at FBX import), Chaos strips the reference-bone scale to 1
(ChaosClothingSimulationCloth.cpp:1005-1006, FRigidTransform3), so the infinite-mass pins freeze
100x off their seat and drag the sheet apart. That was true when it was written; the skeleton has
since been re-synced (w185 `SyncMeshRefSkeletonToSkeleton`, `root_scale_x 100 -> 1.0`), so whether the
100 survives AT RUNTIME TODAY is an open question and not something to carry forward on trust.

This reads it. `get_socket_transform` returns a composed FTransform, and its `.scale3d` is the number
w30 quoted (`spine02 s=(100,100,100)`). Read in the EDITOR world, no PIE: the reference pose is what
the cloth binds against, and it is the cheapest possible instrument for it.

Read-only. Writes _staging/w200_refpose.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w200_refpose.json"
BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head",
         "clavicle.L", "upperarm.L", "hand.L", "thigh.L", "shin.L", "foot.L",
         "clavicle.R", "hand.R", "thigh.R", "shin.R", "foot.R"]

S = {"errors": [], "bones": {}, "notes": []}


def L(m):
    unreal.log("[w200] " + str(m))


def v3(v):
    try:
        return [round(v.x, 4), round(v.y, 4), round(v.z, 4)]
    except Exception:
        return None


def save():
    # the poller waits on `phase`; write it so a failed probe ends the wait instead of the timeout
    S["phase"] = "done" if S.get("done") else ("failed" if S["errors"] and not S.get("bones")
                                               else "running")
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


S["python"] = "ok"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
S["editor_world"] = world.get_name() if world else None
L("world=%s" % S["editor_world"])

# find BP_Threat in the editor world
threat = None
comps = []
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
S["actor_count"] = len(actors)
for a in actors:
    try:
        cn = a.get_class().get_name()
    except Exception:
        continue
    if "Threat" in cn or "Threat" in (a.get_actor_label() or ""):
        S.setdefault("threat_candidates", []).append(
            {"label": a.get_actor_label(), "class": cn})
        if threat is None:
            threat = a
if threat is None:
    S["errors"].append("no BP_Threat actor in the editor world")
    save()
    raise SystemExit

S["threat_label"] = threat.get_actor_label()
S["threat_class"] = threat.get_class().get_name()
S["threat_loc"] = v3(threat.get_actor_location())

cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
comp = cs[0] if cs else None
if comp is None:
    S["errors"].append("threat has no SkeletalMeshComponent")
    save()
    raise SystemExit

S["component_name"] = comp.get_name()
S["component_scale"] = v3(comp.get_editor_property("relative_scale3d")) if True else None
try:
    S["component_world_scale"] = v3(comp.get_component_scale())
except Exception as e:
    S["errors"].append("component scale: " + str(e)[:120])

# the mesh asset, so the next reader knows which one is bound
try:
    mesh = comp.get_editor_property("skeletal_mesh")
    S["skeletal_mesh"] = mesh.get_name() if mesh else None
    if mesh:
        try:
            sk = mesh.get_editor_property("skeleton")
            S["skeleton"] = sk.get_name() if sk else None
        except Exception:
            pass
        try:
            S["mesh_imported_bounds"] = v3(mesh.get_editor_property("imported_bounds"))
        except Exception:
            pass
        try:
            cl = mesh.get_editor_property("mesh_clothing_assets")
            S["clothing_assets"] = [c.get_name() for c in cl] if cl else []
        except Exception as e:
            S["errors"].append("clothing assets: " + str(e)[:140])
except Exception as e:
    S["errors"].append("skeletal mesh: " + str(e)[:140])

# cloth flags on the component
for prop in ("cloth_geometry_scale", "disable_cloth_simulation", "bDisableClothSimulation",
             "cloth_blend_weight", "master_pose_component"):
    try:
        v = comp.get_editor_property(prop)
        try:
            v = v.get_name() if hasattr(v, "get_name") else v
        except Exception:
            pass
        S.setdefault("cloth_props", {})[prop] = str(v)
    except Exception:
        pass

# ---- the actual measurement: composed bone scale, in whatever spaces this build actually has.
# `RTS_Component` does not exist here (measured: AttributeError), so enumerate instead of guessing --
# the same class of error as w194's `project_point_to_navigation` arity. Print the members.
SPACE_NAMES = [m for m in dir(unreal.RelativeTransformSpace) if m.startswith("RTS_")]
S["transform_spaces_seen"] = SPACE_NAMES
L("RelativeTransformSpace members: %s" % SPACE_NAMES)
SPACES = []
for m in SPACE_NAMES:
    try:
        SPACES.append((m, getattr(unreal.RelativeTransformSpace, m)))
    except Exception:
        pass
if not SPACES:
    S["errors"].append("no RelativeTransformSpace members enumerable")
for name in BONES:
    rec = {}
    for label, space in SPACES:
        try:
            t = comp.get_socket_transform(name, space)
            rec[label] = {"loc": v3(t.translation), "scale": v3(t.scale3d)}
        except Exception as e:
            rec[label] = {"err": str(e)[:90]}
    try:
        rec["exists"] = bool(comp.does_socket_exist(name, False))
    except Exception:
        pass
    S["bones"][name] = rec

# summarise: how many bones carry a scale that is not 1, and the worst offender.
# Prefer the widest/outermost space available (world first) since that is the one the cloth sits in.
def _scale_of(rec):
    for key in [k for k, _ in SPACES]:
        sc = (rec.get(key) or {}).get("scale")
        if sc:
            return sc
    return None


bad = []
for name, rec in S["bones"].items():
    sc = _scale_of(rec)
    if not sc:
        continue
    worst = max(abs(sc[0] - 1.0), abs(sc[1] - 1.0), abs(sc[2] - 1.0))
    if worst > 0.01:
        bad.append({"bone": name, "scale": sc, "deviation": round(worst, 4)})
bad.sort(key=lambda r: -r["deviation"])
S["scaled_bones"] = bad
S["scaled_bone_count"] = len(bad)
S["max_scale_deviation"] = bad[0]["deviation"] if bad else 0.0

L("scaled_bones=%d worst=%s" % (len(bad), bad[0] if bad else None))
L("mesh_clothing=%s" % S.get("clothing_assets"))
L("cloth_props=%s" % S.get("cloth_props"))

S["done"] = True
save()
L("DONE errors=%d" % len(S["errors"]))
