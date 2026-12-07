"""w149_clean.py -- the cloak as a player sees it, not as my fill light makes it.

Every judgement so far was made on frames lit by a 6000-lumen spot sitting AT THE CAMERA. w148
measured what that does: it projects the endoskeleton's hard leg shadows onto the inside of the
cape, which read as two punched rectangular holes (that region brightens from lum 3-6 to 42-80
with cast_shadow off, and the ground shadow disappears at the same time, so the probe is honest).
A light that creates the artefact you are hunting is not an instrument.

So this run takes the same angles with:
  * NO fill light at all -- the park's own night lighting, which is what the player actually gets;
  * a 1500-lumen fill (a quarter of w119's) at 4 m and 2 m, as the closest stand-in for a hand
    flashlight, since the pawn's spot is the only light this rig can aim.

Full body, nothing hidden, so the silhouette and the material are judged together.

Writes Saved/shots/w149_*.png and _staging/w149_clean.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w149_owner", None) is not None:
    unreal.log("[W149] second execution ignored")
    raise SystemExit
unreal._w149_owner = "w149_clean"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w149_clean.json"
PAWN_Z = 101.28

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "yaw": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None}

PLAN = [
    ("front_4m_nolight", 0.0, 400.0, 90.0, 0.0),
    ("front_2m_nolight", 0.0, 200.0, 95.0, 0.0),
    ("left_4m_nolight", 270.0, 400.0, 90.0, 0.0),
    ("back_4m_nolight", 180.0, 400.0, 90.0, 0.0),
    ("front_4m_flash", 0.0, 400.0, 90.0, 1500.0),
    ("front_2m_flash", 0.0, 200.0, 95.0, 1500.0),
]


def L(m):
    unreal.log("[W149] " + str(m))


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


def stand(pawn, pc, target, az_in, dist, aim_z):
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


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
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            threat.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
            r = threat.get_actor_rotation()
            S["yaw"] = {"yaw": round(r.yaw, 2)}
        except Exception as e:
            S["errors"].append("set yaw: " + str(e)[:120])
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception as e:
            S["errors"].append("light: " + str(e)[:120])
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
        if _st["n"] >= 120:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        label, az, dist, aim_z, intensity = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            for s in range(3):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            try:
                _st["comp"].set_cast_shadow(True)
            except Exception:
                pass
            try:
                _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
            except Exception:
                pass
            try:
                c = _st["light"]
                if c is not None:
                    c.set_mobility(unreal.ComponentMobility.MOVABLE)
                    c.set_visibility(True)
                    c.set_attenuation_radius(4000.0)
                    c.set_inner_cone_angle(30.0)
                    c.set_outer_cone_angle(55.0)
                    c.set_intensity(float(intensity))
            except Exception as e:
                S["errors"].append("light setup: " + str(e)[:140])
            stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
        _st["wait"] += 1
        if _st["wait"] < 20:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w149_%s.png" % label)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w149_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z, "intensity": intensity,
                               "frame": f})
            L("SHOT %s" % label)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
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
            if _st["light"] is not None:
                _st["light"].set_intensity(0.0)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"] = ["tick callback registered"]
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
