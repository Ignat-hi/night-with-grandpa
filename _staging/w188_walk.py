"""w188_walk.py -- prove the cape MOVES, with him walking.

WHY THIS SCRIPT EXISTS. Everything about the three fixes so far is a still frame plus a numeric
gate, and a settled cloth and a frozen cloth look identical in a still. The owner's bar was
"задача не закрыта, пока плащ не выглядит как плащ", so the last claim to earn is that the cape
is driven by the simulation while he walks, not that it merely looks plausible standing still.

TWO PHASES, because they answer different questions and each is blind to the other's failure.

  walk  -- let his own AI drive him (the same Wander state a real night uses), re-anchor the camera
           on him every frame so the framing is stable while he translates, and sample 4 times.
           Records, per sample: his world location and every bone socket RELATIVE TO HIS OWN
           ORIGIN. The relative set is the rig's pose; his location is the locomotion. A still
           pose with a moving actor is a sliding statue, and a moving pose with a still actor is a
           walk in place -- the two numbers separate those, and both are reported.

  pin   -- freeze his location and sample 3 times at the SAME framing. Now any pixel that changes
           in the cape is not the camera, not his origin, and not the background: it is the pose or
           the cloth. The pose is measured in the same samples, so the report can state which of
           the two moved rather than leaving the reader to guess.

If the AI does not move him (a headless editor world may not give him a navigation path), the
script says so and falls back to driving the Walk clip directly through the skeletal mesh
component -- and reports WHICH branch produced the motion, because "he walked" and "the walk clip
was played at him" are different evidence.

Same launch shape as w167_diag.ps1: py exec, -abslog, poll the JSON. Writes
Saved/shots/w188_*.png and _staging/w188_walk.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w188_owner", None) is not None:
    unreal.log("[W188] second execution ignored")
    raise SystemExit
unreal._w188_owner = "w188_walk"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w188_walk.json"
PAWN_Z = 101.28
CLOTH_SECTION = 2

BONES = ["head", "neck", "spine_03", "spine_02", "spine_01", "pelvis",
         "hand.L", "hand.R", "foot.L", "foot.R", "shin.L", "shin.R",
         "upperarm.L", "upperarm.R", "clavicle.L", "clavicle.R"]

# label, frames to hold before this shot, distance cm, azimuth deg
WALK_PLAN = [("walk_a", 45, 320.0, 0.0),
             ("walk_b", 22, 320.0, 0.0),
             ("walk_c", 22, 320.0, 0.0),
             ("walk_d", 22, 320.0, 0.0)]
PIN_PLAN = [("pin_a", 35, 320.0, 0.0),
            ("pin_b", 14, 320.0, 0.0),
            ("pin_c", 14, 320.0, 0.0)]

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "samples": [],
     "notes": [], "branch": None}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None,
       "pin_loc": None, "settle_start": None, "plan": WALK_PLAN}


def L(m):
    unreal.log("[W188] " + str(m))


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


def stand(pawn, pc, target, az_in, dist):
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


def pose_local(comp, origin):
    """Bone positions relative to his own origin -- the rig pose, with the actor factored out."""
    out = {}
    for name in BONES:
        try:
            l = comp.get_socket_location(name)
        except Exception:
            continue
        if l is None:
            continue
        out[name] = [round(l.x - origin[0], 2),
                     round(l.y - origin[1], 2),
                     round(l.z - origin[2], 2)]
    return out


def force_walk_clip(comp):
    """Fallback: drive the Walk clip straight at the mesh when his AI will not move him."""
    info = {"tried": True, "mode_set": False, "play_called": False, "asset": None,
            "attrs": {}}
    for attr in ("play_animation", "set_animation", "set_animation_mode",
                 "get_editor_property", "set_editor_property"):
        info["attrs"][attr] = hasattr(comp, attr)
    # find the Walk sequence without guessing a path
    walk = None
    try:
        for path in unreal.EditorAssetLibrary.list_assets("/Game/GN_Character", True, False):
            if "walk" in path.lower() and "anim" in path.lower():
                walk = path
                break
        if walk is None:
            for path in unreal.EditorAssetLibrary.list_assets("/Game/GN_Character", True, False):
                if "walk" in path.lower():
                    walk = path
                    break
    except Exception as e:
        info["search_error"] = str(e)[:160]
    info["asset"] = walk
    if walk:
        try:
            seq = unreal.load_asset(walk)
            info["loaded"] = seq is not None
            try:
                comp.set_editor_property("animation_mode",
                                         unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                info["mode_set"] = True
            except Exception as e:
                info["mode_error"] = str(e)[:160]
            try:
                comp.play_animation(seq, True)
                info["play_called"] = True
            except Exception as e:
                info["play_error"] = str(e)[:160]
                try:
                    comp.set_animation(seq)
                    info["play_called"] = "set_animation"
                except Exception as e2:
                    info["set_anim_error"] = str(e2)[:160]
        except Exception as e:
            info["load_error"] = str(e)[:160]
    return info


def shoot(label, dist, az):
    """Frame him at a stable distance/azimuth from his CURRENT position, then capture."""
    loc = v3(_st["threat"].get_actor_location())
    stand(_st["pawn"], _st["pc"], loc, az, dist)
    png = os.path.join(OUT, "w188_%s.png" % label)
    pose = pose_local(_st["comp"], loc)
    _st["busy"] = True
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        sample = {"label": "w188_" + label, "png": png, "frame": S["frame"],
                  "threat_loc": loc, "dist": dist, "azimuth": az, "pose_local": pose}
        S["samples"].append(sample)
        S["shots"].append({"label": "w188_" + label, "png": png})
        L("SHOT %s loc=%s pose_bones=%d" % (label, loc, len(pose)))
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
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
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
            S["errors"].append("missing actors threat=%s comp=%s pawn=%s pc=%s"
                               % (threat is not None, comp is not None,
                                  pawn is not None, pc is not None))
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            threat.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
        except Exception as e:
            S["errors"].append("set yaw: " + str(e)[:120])
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception as e:
            S["errors"].append("light: " + str(e)[:120])
        # report the instrument's own state rather than assuming it
        info = {}
        for attr in ("get_cloth_physics_enabled", "cloth_physics_enabled",
                     "get_num_materials", "get_anim_instance"):
            info[attr] = hasattr(comp, attr)
        try:
            info["num_materials"] = comp.get_num_materials()
        except Exception:
            pass
        S["component_api"] = info
        S["settle_start_loc"] = v3(threat.get_actor_location())
        L("FOUND")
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
        # keep him facing the camera while his AI does the locomotion
        try:
            _st["threat"].set_actor_rotation(
                unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
        except Exception:
            pass
        if _st["n"] >= 180:
            loc = v3(_st["threat"].get_actor_location())
            start = S.get("settle_start_loc")
            moved = None
            if start and loc:
                moved = round(math.sqrt(sum((loc[k] - start[k]) ** 2 for k in range(3))), 2)
            S["settle_moved_cm"] = moved
            S["branch"] = "ai_locomotion" if (moved or 0.0) >= 5.0 else "forced_clip"
            L("settle moved=%.2f cm -> branch=%s" % (moved or 0.0, S["branch"]))
            if S["branch"] == "forced_clip":
                S["forced_clip"] = force_walk_clip(_st["comp"])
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
            _st["phase"] = "walk"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] in ("walk", "pin"):
        plan = _st["plan"]
        if _st["i"] >= len(plan):
            if _st["phase"] == "walk":
                _st["pin_loc"] = v3(_st["threat"].get_actor_location())
                S["pin_loc"] = _st["pin_loc"]
                L("pin at %s" % (_st["pin_loc"],))
                _st["phase"] = "pin"
                _st["plan"] = PIN_PLAN
                _st["i"] = 0
                _st["wait"] = 0
            else:
                _st["phase"] = "flush"
                _st["n"] = 0
            save()
            return
        label, hold, dist, az = plan[_st["i"]]
        # in the pin phase his origin is held, so any change in the frame is pose or cloth
        if _st["phase"] == "pin" and _st["pin_loc"] is not None:
            try:
                _st["threat"].set_actor_location(
                    unreal.Vector(*_st["pin_loc"]), False, True)
                _st["threat"].set_actor_rotation(
                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
            except Exception:
                pass
        # keep him framed while he translates, so the capture is of him, not of the camera
        try:
            loc = v3(_st["threat"].get_actor_location())
            stand(_st["pawn"], _st["pc"], loc, az, dist)
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        _st["wait"] += 1
        if _st["wait"] < hold:
            save()
            return
        if _st["busy"]:
            return
        shoot(label, dist, az)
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
