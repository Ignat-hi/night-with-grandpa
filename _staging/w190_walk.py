"""w190_walk.py -- the walking capture, with the world clock measured instead of assumed.

WHAT w188 GOT WRONG. It reported `settle_moved_cm=0`, a frozen rig (max bone delta 0.00 cm over 66
frames) and a clip fallback that found no asset. w189 then measured the frames it produced: zero
changed pixels in two control patches and ~12 in the cape, i.e. a deterministic render of a world
that is not advancing. So the instrument was broken, not the character -- and a frozen world also
explains why the AI never wandered, why the pose never moved and why the cloth never settled.

So this script spends its first phase proving the world TICKS, because every later number is
meaningless without it:

  * read the game world's name -- `UEDPIE_0_` prefix means a real PIE instance, bare `L_ParkNight`
    means we are looking at the editor world and no game is running;
  * read and then CLEAR the paused flag (`UGameplayStatics::IsGamePaused` / `SetGamePaused`);
  * sample `GetTimeSeconds` three times, 30 frames apart, and report the deltas. A delta of ~0 with
    a nonzero frame count is a paused or non-advancing world, stated as such.

Only then does it drive the walk. The clip path is not searched for, it is the one GNThreat.cpp
loads, read out of the source this session:
  /Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk

Modes tried in order, each reported: his own AI (preferred -- real locomotion, `Wander` state as a
real night uses it), then ANIMATION_SINGLE_NODE + play_animation on that clip.

Six samples, 20 frames apart, camera re-anchored on him every frame, recording per sample: his world
location, the world clock, and the 16 bone sockets RELATIVE TO HIS ORIGIN. Relative bone positions
are the rig pose with the actor factored out, so locomotion and animation cannot be confused.

Writes Saved/shots/w190_*.png and _staging/w190_walk.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w190_owner", None) is not None:
    unreal.log("[W190] second execution ignored")
    raise SystemExit
unreal._w190_owner = "w190_walk"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w190_walk.json"
PAWN_Z = 101.28
WALK_CLIP = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"
DIST = 320.0
SHOTS = 6
HOLD = 20

BONES = ["head", "neck", "spine_03", "spine_02", "spine_01", "pelvis",
         "hand.L", "hand.R", "foot.L", "foot.R", "shin.L", "shin.R",
         "upperarm.L", "upperarm.R", "clavicle.L", "clavicle.R"]

S = {"frame": 0, "phase": "boot", "errors": [], "samples": [], "notes": [],
     "clock": [], "branch": None}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None}


def L(m):
    unreal.log("[W190] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def gw():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def clock(world):
    try:
        return round(float(unreal.GameplayStatics.get_time_seconds(world)), 3)
    except Exception:
        return None


def stand(pawn, pc, target, dist):
    px = target[0] + dist
    py = target[1]
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


def pose_local(comp, origin):
    out = {}
    for name in BONES:
        try:
            l = comp.get_socket_location(name)
        except Exception:
            continue
        if l is None:
            continue
        out[name] = [round(l.x - origin[0], 2), round(l.y - origin[1], 2),
                     round(l.z - origin[2], 2)]
    return out


def drive_walk(comp):
    """Try the clip directly. Report which call actually landed."""
    info = {"clip": WALK_CLIP, "loaded": False, "mode_set": False, "played": None}
    try:
        seq = unreal.load_asset(WALK_CLIP)
        info["loaded"] = seq is not None
        if seq is None:
            return info
        try:
            info["mode_enum_available"] = hasattr(unreal, "AnimationMode")
            comp.set_editor_property(
                "animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            info["mode_set"] = True
        except Exception as e:
            info["mode_error"] = str(e)[:200]
        try:
            comp.play_animation(seq, True)
            info["played"] = "play_animation"
        except Exception as e:
            info["play_error"] = str(e)[:200]
            try:
                comp.set_animation(seq)
                info["played"] = "set_animation"
            except Exception as e2:
                info["set_anim_error"] = str(e2)[:200]
        try:
            info["animation_mode_after"] = str(comp.get_editor_property("animation_mode"))
        except Exception:
            pass
    except Exception as e:
        info["error"] = str(e)[:200]
    return info


def shoot(label, origin):
    stand(_st["pawn"], _st["pc"], origin, DIST)
    png = os.path.join(OUT, "w190_%s.png" % label)
    pose = pose_local(_st["comp"], origin)
    _st["busy"] = True
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        S["samples"].append({"label": "w190_" + label, "png": png, "frame": S["frame"],
                             "threat_loc": origin, "clock_s": clock(_st["world"]),
                             "pose_local": pose})
        L("SHOT %s loc=%s clock=%s bones=%d"
          % (label, origin, clock(_st["world"]), len(pose)))
    except Exception as e:
        S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
    _st["busy"] = False


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            S["editor_world"] = w.get_name() if w else None
            if not S["editor_world"] or "L_ParkNight" not in S["editor_world"]:
                S["errors"].append("WRONG MAP: " + str(S["editor_world"]))
                _st["phase"] = "failed"
                save()
                return
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["phase"] = "find"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        _st["world"] = world
        S["game_world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause probe: " + str(e)[:200])
        threat = comp = pawn = pc = None
        try:
            for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
                try:
                    if "Threat" in a.get_class().get_name():
                        threat = a
                        break
                except Exception:
                    continue
        except Exception as e:
            S["errors"].append("actors: " + str(e)[:150])
        if threat is not None:
            comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = comps[0] if comps else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        if threat is None or comp is None or pawn is None or pc is None:
            S["errors"].append("missing threat=%s comp=%s pawn=%s pc=%s"
                               % (threat is not None, comp is not None,
                                  pawn is not None, pc is not None))
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        S["threat_class"] = threat.get_class().get_name()
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception as e:
            S["errors"].append("light: " + str(e)[:120])
        S["settle_start_loc"] = v3(threat.get_actor_location())
        S["settle_start_clock"] = clock(world)
        L("FOUND world=%s paused_before=%s" % (S["game_world"], S.get("paused_before")))
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        try:
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        if _st["n"] in (30, 60, 90):
            S["clock"].append({"frame": f, "clock_s": clock(_st["world"])})
        if _st["n"] >= 120:
            loc = v3(_st["threat"].get_actor_location())
            start = S.get("settle_start_loc")
            moved = round(math.sqrt(sum((loc[k] - start[k]) ** 2 for k in range(3))), 2) if start else None
            S["settle_moved_cm"] = moved
            c0, c1 = S.get("settle_start_clock"), clock(_st["world"])
            S["settle_clock_delta_s"] = (round(c1 - c0, 3)
                                         if (c0 is not None and c1 is not None) else None)
            S["world_advances"] = bool((S["settle_clock_delta_s"] or 0.0) > 0.2)
            L("settle moved=%.2f cm clock_delta=%.3f s world_advances=%s"
              % (moved or 0.0, S["settle_clock_delta_s"] or 0.0, S["world_advances"]))
            if (moved or 0.0) >= 5.0:
                S["branch"] = "ai_locomotion"
            else:
                S["branch"] = "driven_clip"
                S["driven"] = drive_walk(_st["comp"])
                L("DRIVE " + json.dumps(S["driven"], default=str)[:600])
            try:
                for s in range(4):
                    _st["comp"].show_material_section(s, s, True, 0)
                _st["comp"].set_cast_shadow(False)
            except Exception as e:
                S["errors"].append("section setup: " + str(e)[:140])
            try:
                c = _st["light"]
                if c is not None:
                    c.set_mobility(unreal.ComponentMobility.MOVABLE)
                    c.set_visibility(True)
                    c.set_attenuation_radius(6000.0)
                    c.set_inner_cone_angle(45.0)
                    c.set_outer_cone_angle(70.0)
                    c.set_intensity(3000.0)
            except Exception as e:
                S["errors"].append("light setup: " + str(e)[:140])
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= SHOTS:
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        origin = v3(_st["threat"].get_actor_location())
        try:
            stand(_st["pawn"], _st["pc"], origin, DIST)
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        _st["wait"] += 1
        if _st["wait"] < HOLD:
            save()
            return
        if _st["busy"]:
            return
        shoot("%02d" % _st["i"], origin)
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 30:
            save()
            return
        try:
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            if _st["light"] is not None:
                _st["light"].set_intensity(0.0)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE samples=%d errors=%d" % (len(S["samples"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
