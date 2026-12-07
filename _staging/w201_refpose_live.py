"""w201_refpose_live.py -- the same bone-scale read, on the mesh that actually renders.

w200 measured the EDITOR world and found `GN_Grandpa` -- the mesh the Blueprint holds -- with
`root/pelvis/spine_01/spine_02/spine_03/neck/head` all at scale (100,100,100). That is the w30
mechanism verbatim: "the bind chain carries a 100x bone scale (metre->cm baked as bone scale at FBX
import)". But it is also the WRONG MESH: `GNThreat.cpp` hard-codes
`/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43` at :1131 and calls `SetSkeletalMesh` at :1150, so
in play the component holds v43 and the blueprint's `GN_Grandpa` is never drawn. `GN_Grandpa` also
reports NO clothing assets, which is consistent with it not being the cloth carrier.

So this reads the live component in PIE, after the swap, and answers three things at once:
  * does v43 still carry a 100x composed bone scale (the cause), or was it normalised in w185?
  * which clothing assets are bound to the live mesh?
  * what does the cloth path see: cloth_geometry_scale, blend weight, simulation disabled?

Read-only. Writes _staging/w201_refpose_live.json.
"""

import unreal
import json
import time

REPORT = r"E:/GNight/_staging/w201_refpose_live.json"
BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head",
         "clavicle.L", "upperarm.L", "hand.L", "thigh.L", "shin.L", "foot.L"]

S = {"phase": "boot", "frame": 0, "errors": [], "bones": {}, "notes": []}
_st = {"phase": "boot", "n": 0, "world": None, "threat": None, "comp": None, "t0": None}


def L(m):
    unreal.log("[w201] " + str(m))


def v3(v):
    try:
        return [round(v.x, 4), round(v.y, 4), round(v.z, 4)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def measure(comp):
    out = {}
    space = unreal.RelativeTransformSpace.RTS_WORLD
    for name in BONES:
        rec = {}
        try:
            t = comp.get_socket_transform(name, space)
            rec["loc"] = v3(t.translation)
            rec["scale"] = v3(t.scale3d)
        except Exception as e:
            rec["err"] = str(e)[:90]
        out[name] = rec
    return out


def summarise(bones):
    bad = []
    for name, rec in bones.items():
        sc = rec.get("scale")
        if not sc:
            continue
        worst = max(abs(sc[0] - 1.0), abs(sc[1] - 1.0), abs(sc[2] - 1.0))
        if worst > 0.01:
            bad.append({"bone": name, "scale": sc, "deviation": round(worst, 4)})
    bad.sort(key=lambda r: -r["deviation"])
    return bad


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["t0"] = time.time()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        S["game_world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:120])
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat in PIE")
            _st["phase"] = "failed"
            save()
            return
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["threat"] = threat
        _st["comp"] = cs[0] if cs else None
        S["threat_loc"] = v3(threat.get_actor_location())
        # give BeginPlay's SetSkeletalMesh a few frames to land before trusting the component
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 45:
            save()
            return
        comp = _st["comp"]
        if comp is None:
            S["errors"].append("no skeletal mesh component")
            _st["phase"] = "failed"
            save()
            return
        try:
            mesh = comp.get_editor_property("skeletal_mesh")
            S["live_mesh"] = mesh.get_name() if mesh else None
            if mesh is not None:
                try:
                    sk = mesh.get_editor_property("skeleton")
                    S["skeleton"] = sk.get_name() if sk else None
                except Exception:
                    pass
                try:
                    cl = mesh.get_editor_property("mesh_clothing_assets")
                    S["clothing_assets"] = [c.get_name() for c in cl] if cl else []
                except Exception as e:
                    S["errors"].append("clothing: " + str(e)[:140])
                try:
                    secs = mesh.get_editor_property("skeletal_mesh_render_data")
                    S["has_render_data"] = secs is not None
                except Exception:
                    pass
        except Exception as e:
            S["errors"].append("mesh: " + str(e)[:140])
        for prop in ("cloth_geometry_scale", "disable_cloth_simulation", "bDisableClothSimulation",
                     "cloth_blend_weight", "predicted_lod"):
            try:
                v = comp.get_editor_property(prop)
                if hasattr(v, "get_name"):
                    v = v.get_name()
                S.setdefault("cloth_props", {})[prop] = str(v)
            except Exception:
                pass
        try:
            S["relative_scale3d"] = v3(comp.get_editor_property("relative_scale3d"))
        except Exception:
            pass
        try:
            S["component_to_world_scale"] = v3(comp.get_component_transform().scale3d)
        except Exception:
            pass
        S["bones"] = measure(comp)
        S["scaled_bones"] = summarise(S["bones"])
        S["scaled_bone_count"] = len(S["scaled_bones"])
        S["max_scale_deviation"] = (S["scaled_bones"][0]["deviation"]
                                    if S["scaled_bones"] else 0.0)
        L("live_mesh=%s skeleton=%s clothing=%s"
          % (S.get("live_mesh"), S.get("skeleton"), S.get("clothing_assets")))
        L("cloth_props=%s" % S.get("cloth_props"))
        L("component_to_world_scale=%s" % S.get("component_to_world_scale"))
        L("scaled_bones=%d max_dev=%s worst=%s"
          % (S["scaled_bone_count"], S["max_scale_deviation"],
             S["scaled_bones"][0] if S["scaled_bones"] else None))
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:120])
        _st["phase"] = "done"
        L("DONE errors=%d" % len(S["errors"]))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
