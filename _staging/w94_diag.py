"""W94 diag: why does the rebuilt mesh not render in the editor world?

Probes (read-only except for play_animation):
 - actor/comp visibility + hidden flags, mesh asset, scales, locations
 - bone transforms in reference pose vs after playing Idle
 - one capture in REFERENCE POSE (no anim) vs one with Idle, closer + brighter
Writes PNGs to Saved/shots, facts to _staging/w94_diag.json. Restores nothing
(editor world only; temp light spawned then destroyed; level NOT saved).
"""
import json
import math
import os
import sys

import unreal

REPORT = r"E:/GNight/_staging/w94_diag.json"
OUT = r"E:/GNight/Saved/shots"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
IDLE = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"

SENTINEL = r"E:/GNight/_staging/w94_diag_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94DIAG] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")

S = {"notes": [], "errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0, "comp": None, "actor": None, "light": None}


def save():
    try:
        with open(REPORT, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def L(m):
    unreal.log("[W94DIAG] " + str(m))


def ew():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception as e:
        S["errors"].append("get_editor_world: " + str(e)[:150])
        return None


def bone_loc(comp, name):
    try:
        t = comp.get_bone_transform(name)
        return [round(t.translation.x, 2), round(t.translation.y, 2), round(t.translation.z, 2)]
    except Exception as e:
        return "EXC %s: %s" % (type(e).__name__, str(e)[:120])


def set_camera(loc, rot):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    for fn in (lambda: les.set_level_viewport_camera_info(loc, rot, ""),
               lambda: les.set_level_viewport_camera_info(loc, rot),
               lambda: unreal.EditorLevelLibrary.set_level_viewport_camera_info(loc, rot)):
        try:
            fn()
            return True
        except Exception:
            continue
    return False


def shoot(label, head, fwd, dist):
    png = os.path.join(OUT, label + ".png")
    if os.path.exists(png):
        os.remove(png)
    loc = unreal.Vector(head.x + fwd.x * dist, head.y + fwd.y * dist, head.z)
    rot = unreal.MathLibrary.find_look_at_rotation(loc, head)
    S["camera_ok"] = set_camera(loc, rot)
    S["camera_loc"] = [round(loc.x), round(loc.y), round(loc.z)]
    if _state["light"] is not None:
        try:
            _state["light"].set_actor_location(loc, False, False)
        except Exception:
            pass
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
    except Exception as e:
        S["errors"].append("shot %s: %s" % (label, str(e)[:150]))
    return png


def on_tick(delta):
    S["frame"] = S.get("frame", 0) + 1
    f = S["frame"]

    if _state["phase"] == "boot":
        if f < 30:
            save()
            return
        w = ew()
        name = w.get_name() if w else None
        S["editor_world"] = name
        if not name or "L_ParkNight" not in name:
            S["errors"].append("WRONG MAP: " + str(name))
            _state["phase"] = "failed"
            save()
            return
        actor = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    actor = a
                    break
            except Exception:
                continue
        if actor is None:
            S["errors"].append("no Threat actor")
            _state["phase"] = "failed"
            save()
            return
        comp = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))[0]
        S["actor_label"] = actor.get_actor_label()
        S["actor_loc"] = [round(v, 1) for v in (actor.get_actor_location().x, actor.get_actor_location().y, actor.get_actor_location().z)]
        S["actor_scale"] = [round(v, 3) for v in (actor.get_actor_scale3d().x, actor.get_actor_scale3d().y, actor.get_actor_scale3d().z)]
        # visibility probes
        for attr in ("is_visible", "hidden_in_game"):
            try:
                S["comp_%s" % attr] = getattr(comp, attr)
            except Exception as e:
                S["comp_%s" % attr] = "EXC %s" % str(e)[:80]
        try:
            S["actor_visible"] = actor.is_visible()
        except Exception as e:
            S["actor_visible"] = "EXC %s" % str(e)[:80]
        S["mesh_before"] = comp.get_skeletal_mesh_asset().get_name()
        comp.set_skeletal_mesh(unreal.load_asset(V43))
        S["mesh_after"] = comp.get_skeletal_mesh_asset().get_name()
        try:
            cs = comp.get_component_scale()
            S["comp_scale"] = [round(v, 3) for v in (cs.x, cs.y, cs.z)]
        except Exception:
            S["comp_scale"] = "unavailable (no get_component_scale in this build)"
        # reference-pose bone positions (before any animation)
        S["ref_bones"] = {b: bone_loc(comp, b) for b in ("pelvis", "spine_02", "head", "hand.L", "foot.L")}
        a = actor.get_actor_location()
        head = unreal.Vector(a.x, a.y, a.z + 70.0)
        fwd = actor.get_actor_forward_vector()
        _state["head"] = head
        _state["fwd"] = fwd
        try:
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, unreal.Vector(head.x + fwd.x * 90, head.y + fwd.y * 90, head.z + 60),
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(3000.0)
            c.set_attenuation_radius(5000.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.96, 0.9, 1.0))
            c.set_cast_shadows(False)
            _state["light"] = light
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
        _state["comp"] = comp
        _state["actor"] = actor
        _state["phase"] = "refshot"
        _state["settle"] = 0
        save()
        return

    if _state["phase"] == "refshot":
        _state["settle"] += 1
        if _state["settle"] == 1:
            p = shoot("w94_diag_refpose", _state["head"], _state["fwd"], 250.0)
            S["notes"].append("requested refpose")
        pending = os.path.join(OUT, "w94_diag_refpose.png")
        if _state["settle"] > 5 and os.path.exists(pending):
            S["notes"].append("landed refpose (%d bytes)" % os.path.getsize(pending))
            # now play Idle and re-probe bones
            try:
                seq = unreal.load_asset(IDLE)
                _state["comp"].play_animation(seq, True)
                _state["comp"].set_position(seq.get_play_length() * 0.5)
                S["notes"].append("playing Idle len=%s" % seq.get_play_length())
            except Exception as e:
                S["errors"].append("play Idle: " + str(e)[:150])
            _state["phase"] = "animshot"
            _state["settle"] = 0
        elif _state["settle"] > 400:
            S["errors"].append("refpose shot never appeared")
            _state["phase"] = "animshot"
            _state["settle"] = 0
        save()
        return

    if _state["phase"] == "animshot":
        _state["settle"] += 1
        if _state["settle"] == 1:
            comp = _state["comp"]
            S["anim_bones"] = {b: bone_loc(comp, b) for b in ("pelvis", "spine_02", "head", "hand.L", "foot.L")}
            p = shoot("w94_diag_idle", _state["head"], _state["fwd"], 250.0)
        pending = os.path.join(OUT, "w94_diag_idle.png")
        if _state["settle"] > 5 and os.path.exists(pending):
            S["notes"].append("landed idle (%d bytes)" % os.path.getsize(pending))
            # cleanup: destroy light, close (editor will be killed by launcher)
            try:
                if _state["light"] is not None:
                    unreal.EditorLevelLibrary.destroy_actor(_state["light"])
            except Exception:
                pass
            _state["phase"] = "done"
        elif _state["settle"] > 400:
            S["errors"].append("idle shot never appeared")
            _state["phase"] = "done"
        save()
        return

    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    L("tick registered")
except Exception:
    import traceback
    L("register failed: %s" % traceback.format_exc()[:500])
