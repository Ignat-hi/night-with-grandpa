"""w106_bind.py -- is the mesh shattered at BIND POSE, or only when it is animated?

w105_iso isolated section 1 (GN_Metal) at 200 cm: the endoskeleton renders as disconnected
plates and rods -- the ribcage, skull and limbs are separated and floating, with pieces hanging
in mid-air beside the legs. That is either

  (a) broken geometry/skin weights baked into the ASSET, in which case no animation work can
      help and the mesh has to be reauthored or reimported; or
  (b) a pose whose bone transforms disagree with the mesh's bind pose, in which case the
      skeleton is fine and the defect is in the pose/bind relationship.

Those have opposite fixes, and one frame distinguishes them: put the component in
`AnimationSingleNode` with no anim instance, which leaves it at BIND POSE, and photograph the
same actor at the same distance and azimuth as the animated frame.

The pair is recorded together, so "the shards are the animation" cannot be claimed from a
before-frame with no after-frame beside it.

PNGs to Saved/shots, facts to _staging/w106_bind.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w106_owner", None) is not None:
    unreal.log("[W106] second execution ignored")
    raise SystemExit
unreal._w106_owner = "w106_bind"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w106_bind.json"

PAWN_Z = 101.28
DIST = 200.0

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "anim_api": {}, "mode_attempts": []}
_st = {"phase": "boot", "settle": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W106] " + str(m))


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
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


def find_threat(world):
    try:
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    return a
            except Exception:
                continue
    except Exception as e:
        S["errors"].append("actors: " + str(e)[:150])
    return None


def skel_comp(threat):
    comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
    return comps[0] if comps else None


def force_view(pc, pawn):
    try:
        pc.set_view_target_with_blend(pawn, 0.0)
        vt = pc.get_view_target()
        return vt.get_class().get_name() if vt else None
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:120])
        return "err"


def cam_loc(pc):
    try:
        mgr = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        return v3(mgr.get_camera_location())
    except Exception:
        return None


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(4000.0)
        c.set_inner_cone_angle(50.0)
        c.set_outer_cone_angle(80.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(4000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


def stand(pawn, pc, target, azimuth_deg, dist, aim_z):
    a = math.radians(azimuth_deg)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    return [round(px, 1), round(py, 1)]


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "foot_l", "hand_l"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    return out


def enter_bind_pose(comp):
    """Leave the component at bind pose, recording every step and its outcome."""
    steps = []
    def attempt(desc, fn):
        try:
            fn()
            steps.append({"step": desc, "ok": True})
        except Exception as e:
            steps.append({"step": desc, "ok": False, "err": str(e)[:140]})
    attempt("set_animation_mode(AnimationSingleNode)",
            lambda: comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE))
    attempt("set_anim_instance_class(None)",
            lambda: comp.set_anim_instance_class(None))
    attempt("set_play_rate(0)", lambda: comp.set_play_rate(0.0))
    attempt("set_skeletal_mesh_asset(same)",
            lambda: comp.set_skeletal_mesh_asset(comp.get_skeletal_mesh_asset()))
    S["mode_attempts"] = steps
    return steps


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
            les.editor_request_begin_play()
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
        threat = find_threat(world)
        comp = skel_comp(threat) if threat is not None else None
        pawn = pc = None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        if threat is None or comp is None or pawn is None or pc is None:
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            S["anim_api"]["names"] = sorted([n for n in dir(comp) if "anim" in n.lower()])
        except Exception as e:
            S["anim_api"]["names"] = "err " + str(e)[:100]
        try:
            S["anim_api"]["animation_mode"] = str(comp.get_editor_property("animation_mode"))
        except Exception as e:
            S["anim_api"]["animation_mode"] = "err " + str(e)[:100]
        try:
            S["anim_api"]["anim_instance_class"] = str(comp.get_anim_instance_class())
        except Exception as e:
            S["anim_api"]["anim_instance_class"] = "err " + str(e)[:100]
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] >= 40:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    # shot 0: animated, az 0    shot 1: BIND, az 0    shot 2: animated, az 90    shot 3: BIND, az 90
    PLAN = [("w106_anim_az000", 0.0, False), ("w106_bind_az000", 0.0, True),
            ("w106_anim_az090", 90.0, False), ("w106_bind_az090", 90.0, True)]

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, az, bind = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            force_view(_st["pc"], _st["pawn"])
            fill_light(_st["pawn"], True)
            if bind:
                enter_bind_pose(_st["comp"])
        stand(_st["pawn"], _st["pc"], loc, az, DIST, 100.0)
        _st["wait"] += 1
        if _st["wait"] < 14:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "azimuth": az, "bind_pose": bind,
                               "cam_loc": cam_loc(_st["pc"]), "threat_loc": loc,
                               "bones": bone_reads(_st["comp"]), "frame": f})
            L("SHOT %s bind=%s" % (label, bind))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
            save()
            return
        try:
            fill_light(_st["pawn"], False)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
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
