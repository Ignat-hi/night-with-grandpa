"""w98_shots.py -- the final eyes gate for the 192 cm Grandpa, framed by distance only.

WHY A NEW HARNESS. w95_cloak_pie.py aimed by moving the PAWN vertically until the
measured camera height matched the wanted aim height. That loop fights physics: the
pawn stands on the plaza, so the correction toward a low aim is clamped by the floor
and three of six shots missed (cam_z 86.3 against an aim of 122.8, cam_z 211.1
against 184.2 -- _staging/w95_cloak_facts.json). The camera's natural height is the
pawn's z plus ~58 cm, and it is FIXED, so the only free variable is distance:
with a 90 deg horizontal FOV at 16:9 the vertical half-angle is ~29.4 deg, giving a
half-height of dist*tan(29.4) = 0.563*dist. That is the whole framing model below.

   dist 330 -> z span -27..345  (whole body, head to feet)
   dist 180 -> z span  58..261  (torso to head)
   dist 100 -> z span 103..216  (chest to hood)

Nothing is judged here. It writes PNGs and the measured numbers.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w98_shots_owner", None) is not None:
    unreal.log("[W98SHOT] second execution ignored")
    raise SystemExit
unreal._w98_shots_owner = "w98_shots"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w98_shots.json"

PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28
FRAMES = 150

# (label, angle around him, distance cm, light on?)
SHOTS = [
    ("front", 0.0, 330.0, True),
    ("side", 90.0, 330.0, True),
    ("back", 180.0, 330.0, True),
    ("torso", 0.0, 180.0, True),
    ("head", 0.0, 100.0, True),
    ("dark_front", 0.0, 330.0, False),
]

S = {"frame": 0, "phase": "boot", "notes": [], "errors": [], "shots": []}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "busy": False,
       "threat": None, "pawn": None, "pc": None, "light": None}


def L(m):
    unreal.log("[W98SHOT] " + str(m))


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


def bounds_of(actor):
    try:
        o, ext = actor.get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


def flashlight(pawn, on):
    if _st["light"] is None:
        try:
            comps = pawn.get_components_by_class(unreal.SpotLightComponent)
            if not comps:
                return
            c = comps[0]
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_visibility(True)
            c.set_attenuation_radius(3000.0)
            c.set_inner_cone_angle(45.0)
            c.set_outer_cone_angle(65.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.98, 0.94, 1.0))
            _st["light"] = c
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
            return
    try:
        _st["light"].set_visibility(bool(on))
        _st["light"].set_intensity(25000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("light state: " + str(e)[:120])


def place(pawn, pc, angle, dist):
    a = math.radians(angle)
    pawn.set_actor_location(unreal.Vector(PIN[0] + math.cos(a) * dist,
                                          PIN[1] + math.sin(a) * dist,
                                          PAWN_Z), False, False)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0,
                                           yaw=(angle + 180.0) % 360.0))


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
        except Exception as e:
            S["errors"].append("begin play: " + str(e)[:200])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        pawn = pc = None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        threat = find_threat(world)
        if pawn is None or pc is None or threat is None:
            save()
            return
        S["map_name"] = world.get_name()
        S["threat"] = {"label": threat.get_actor_label(),
                       "bounds_at_spawn": bounds_of(threat)}
        _st.update({"threat": threat, "pawn": pawn, "pc": pc})
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] >= FRAMES:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["hold"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(SHOTS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, angle, dist, light_on = SHOTS[_st["shot"]]
        _st["threat"].set_actor_location(unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        place(_st["pawn"], _st["pc"], angle, dist)
        flashlight(_st["pawn"], light_on)
        _st["hold"] += 1
        if _st["hold"] < 40:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w98_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["hold"] = 0
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            cam = None
            try:
                pcm = unreal.GameplayStatics.get_player_camera_manager(_st["pc"].get_world(), 0)
                cam = pcm.get_camera_location()
            except Exception:
                pass
            S["shots"].append({"label": label, "png": png, "dist_cm": dist,
                               "angle_deg": angle, "light": light_on,
                               "cam": [round(cam.x, 1), round(cam.y, 1), round(cam.z, 1)] if cam else None,
                               "threat_bounds": bounds_of(_st["threat"])})
            L("SHOT " + png)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 60:
            save()
            return
        try:
            flashlight(_st["pawn"], False)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end play: " + str(e)[:150])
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
