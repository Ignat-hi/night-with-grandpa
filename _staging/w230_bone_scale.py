"""w230: the bone transforms the CLOTH RENDER is multiplied by, at runtime.

WHY. The simulation's own positions are NOT exploding: `MeasureClothSimulation` reports
`buf_span=(61.26,136.63,86.36)` against an authored rest box of 71.25 x 47.23 x 131.29, and the
numbers are byte-identical at `cloth_blend_weight` 0 and 1, which is expected -- the blend only
changes what the renderer uses, not what the solver computes. So the solver is bounded and the
picture still tears into metre-scale fans.

A fan is the signature of a per-vertex transform being applied at the wrong SCALE: every vertex
keeps its direction and its distance from an axis gets multiplied, so a garment becomes a starburst.
w98 measured exactly that 100x scale in this bind chain (`spine02 s=(100,100,100)`, composed rows
100/100/100 on both meshes) and traced it to metre->cm baked as bone scale at FBX import. That was
predicted to be fixed by a unit-correct reimport, and w185 did reimport -- but nothing has since
measured the scale.

So this prints, for every bone the cloth sheet is actually weighted to, the runtime world transform's
scale and its location. A scale of ~1.0 means the w98 defect is closed. A scale of ~100 means it is
not, and no solver lever can matter.

Read-only. Writes _staging/w230_bone_scale.json.
"""

import json

import unreal

REPORT = r"E:/GNight/_staging/w230_bone_scale.json"

BONES = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_L", "clavicle_R",
         "neck", "head", "thigh_L", "thigh_R", "foot_L", "foot_R"]

S = {"phase": "boot", "errors": [], "bones": {}, "frame": 0}
_st = {"phase": "boot", "n": 0, "busy": False, "done": False}


def L(m):
    unreal.log("[w230] " + str(m))


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def v3(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]


def read_bones(comp):
    out = {}
    for name in BONES:
        try:
            tr = comp.get_socket_transform(name, unreal.RelativeTransformSpace.RTS_WORLD)
            out[name] = {"loc": v3(tr.translation), "scale": v3(tr.scale3d)}
            L("%-12s scale=(%.4f, %.4f, %.4f) loc=(%.2f, %.2f, %.2f)"
              % (name, tr.scale3d.x, tr.scale3d.y, tr.scale3d.z,
                 tr.translation.x, tr.translation.y, tr.translation.z))
        except Exception as e:
            out[name] = {"error": str(e)[:160]}
            L("%-12s ERROR %s" % (name, str(e)[:160]))
    return out


def tick_frame_readable(comp):
    # Two independent reads: RTS_WORLD (composes the whole chain) and RTS_COMPONENT (excludes the
    # component's own scale). A 100 that shows up in BOTH is baked into the skeleton; a 100 that
    # shows up only in WORLD is the component's world scale and is not the defect.
    both = {}
    for name in ("pelvis", "spine_02", "clavicle_L"):
        row = {}
        for tag, space in (("world", unreal.RelativeTransformSpace.RTS_WORLD),
                           ("comp", unreal.RelativeTransformSpace.RTS_COMPONENT)):
            try:
                tr = comp.get_socket_transform(name, space)
                row[tag] = {"scale": v3(tr.scale3d), "loc": v3(tr.translation)}
            except Exception as e:
                row[tag] = {"error": str(e)[:120]}
        both[name] = row
        L("%-12s world_scale=%s comp_scale=%s" % (name, row["world"].get("scale"),
                                                  row["comp"].get("scale")))
    return both


def on_tick(delta):
    if _st["busy"] or _st["done"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1
    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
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
        try:
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception:
            pass
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        if not comps:
            S["errors"].append("no skeletal component")
            _st["phase"] = "failed"
            save()
            return
        comp = comps[0]
        _st["comp"] = comp
        try:
            wt = comp.get_world_transform()
            S["component_scale"] = v3(wt.scale3d)
            S["component_loc"] = v3(wt.translation)
        except Exception as e:
            S["errors"].append("world transform: " + str(e)[:160])
        try:
            S["blend"] = float(comp.get_editor_property("cloth_blend_weight"))
        except Exception as e:
            S["errors"].append("blend: " + str(e)[:120])
        try:
            S["prop_count"] = len(comp.get_editor_property("cloth_blend_weight") and [] or [])
        except Exception:
            pass
        S["component_name"] = comp.get_name()
        S["component_class"] = comp.get_class().get_name()
        _st["phase"] = "settle"
        _st["n"] = 0
        L("component=%s class=%s scale=%s" % (S["component_name"], S["component_class"],
                                             S.get("component_scale")))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 45:
            save()
            return
        S["bones"] = read_bones(_st["comp"])
        S["both_spaces"] = tick_frame_readable(_st["comp"])
        _st["phase"] = "flush"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 6:
            save()
            return
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass
        _st["phase"] = "done"
        _st["done"] = True
        L("DONE errors=%d" % len(S["errors"]))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
