"""w99_shots.py -- reproduce the cloak spire and the off-centre face, then isolate the cause.

WHAT CHANGED FROM w98_shots.py, AND WHY
   w98 shot him black-on-black at 330/180/100 cm with the pawn's own flashlight, and the
   verdict "a coherent black hooded figure" was drawn from frames that could not show a
   black silhouette against a black sky. The owner's packaged-build screenshots show a
   tall black blade standing ABOVE his head and a face card floating off to his right.
   Both are invisible in the w98 frames.

   So this harness does three things differently:
     1. it paints him with a MODERATE fill light from the camera, bright enough to read a
        shape and dim enough not to bleach the cloth (w98 used 25000 and washed the sheet
        to white, which was then misread as the material);
     2. it shoots him at 700 / 400 / 180 / 110 cm so the AIR ABOVE HIS HEAD is in frame at
        every distance, which is where the blade is;
     3. it shoots the SAME four distances twice -- once with the cloth simulation live and
        once with p.ClothPhysics 0 -- so "the sim produces the blade" is an A/B and not an
        argument. It also records the actor bounds per shot, which is the numeric size of
        whatever is up there.

 Nothing is judged here. It writes PNGs and the measured numbers to w99_shots.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w99_shots_owner", None) is not None:
    unreal.log("[W99SHOT] second execution ignored")
    raise SystemExit
unreal._w99_shots_owner = "w99_shots"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w99_shots.json"

PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28
FRAMES = 120

# (label, angle, distance cm, pitch deg, cloth sim on?)
SHOTS = [
    ("far_on", 0.0, 700.0, 0.0, True),
    ("full_on", 0.0, 400.0, 0.0, True),
    ("torso_on", 0.0, 180.0, 0.0, True),
    ("head_on", 0.0, 110.0, 0.0, True),
    ("side_on", 90.0, 250.0, 0.0, True),
    ("far_off", 0.0, 700.0, 0.0, False),
    ("full_off", 0.0, 400.0, 0.0, False),
    ("torso_off", 0.0, 180.0, 0.0, False),
]

S = {"frame": 0, "phase": "boot", "notes": [], "errors": [], "shots": [],
     "components": [], "cvars": {}}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "busy": False,
       "threat": None, "pawn": None, "pc": None, "light": None,
       "cloth_on": None, "switch_wait": 0}


def L(m):
    unreal.log("[W99SHOT] " + str(m))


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


def comp_census(threat):
    """Every component on the threat, by class, with its bounds.

    A cloth asset replaces ONE section's geometry on the SAME SkeletalMeshComponent, so the
    blade is not necessarily a component of its own -- but if a separate cloth component
    exists, its bounds say how big it is and this is the only cheap way to know."""
    out = []
    try:
        comps = threat.get_components_by_class(unreal.ActorComponent)
    except Exception as e:
        S["errors"].append("components: " + str(e)[:150])
        return out
    for c in comps:
        try:
            entry = {"class": c.get_class().get_name(), "name": c.get_name()}
        except Exception:
            continue
        try:
            o, ext = c.get_actor_bounds(False)
            entry["bounds_origin"] = [round(o.x, 1), round(o.y, 1), round(o.z, 1)]
            entry["bounds_extent"] = [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]
        except Exception:
            pass
        out.append(entry)
    return out


def cvar_read(world):
    res = {}
    for name in ("p.ClothPhysics",):
        for fn in ("get_console_variable_string_value", "get_console_variable_int_value",
                   "get_console_variable_float_value"):
            try:
                f = getattr(unreal.SystemLibrary, fn)
                res[name + "/" + fn] = str(f(name))
            except Exception as e:
                res[name + "/" + fn] = "ERR " + str(e)[:60]
    return res


def set_cloth(world, on):
    try:
        cmd = "p.ClothPhysics %d" % (1 if on else 0)
        unreal.SystemLibrary.execute_console_command(world, cmd)
        L("console: " + cmd)
        return True
    except Exception as e:
        S["errors"].append("console: " + str(e)[:150])
        return False


def bounds_of_skel(threat):
    """Bounds of the SkeletalMeshComponent specifically -- an actor AABB can be inflated by
    the capsule, so the mesh's own bounds are the number that describes the blade."""
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
    except Exception:
        return {"error": "no skel comp class"}
    if not comps:
        return {"error": "no skel comps"}
    c = comps[0]
    try:
        o, ext = c.get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


def fill_light(pawn, threat, on):
    """A camera-side fill, deliberately moderate. 25000 (w98) bleached the cloth to white."""
    if _st["light"] is None:
        try:
            comps = pawn.get_components_by_class(unreal.SpotLightComponent)
            if not comps:
                return
            c = comps[0]
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_visibility(True)
            c.set_attenuation_radius(6000.0)
            c.set_inner_cone_angle(40.0)
            c.set_outer_cone_angle(70.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
            _st["light"] = c
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
            return
    try:
        _st["light"].set_visibility(bool(on))
        _st["light"].set_intensity(1800.0 if on else 0.0)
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
                       "bounds_at_spawn": bounds_of(threat),
                       "skel_bounds_at_spawn": bounds_of_skel(threat)}
        S["components"] = comp_census(threat)
        S["cvars_boot"] = cvar_read(world)
        L("components=%d" % len(S["components"]))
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
        label, angle, dist, pitch, want_cloth = SHOTS[_st["shot"]]
        world = gw()

        # Toggle the simulation only when the shot needs a different state, then give the
        # solver a few frames to settle in the new mode before the frame is taken.
        if _st["cloth_on"] != want_cloth:
            if set_cloth(world, want_cloth):
                _st["cloth_on"] = want_cloth
                _st["switch_wait"] = 0
            save()
            return
        if _st["switch_wait"] < 25:
            _st["switch_wait"] += 1
            save()
            return

        _st["threat"].set_actor_location(unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        place(_st["pawn"], _st["pc"], angle, dist)
        fill_light(_st["pawn"], _st["threat"], True)
        _st["hold"] += 1
        if _st["hold"] < 30:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w99_%s_f%d.png" % (label, f))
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
                               "angle_deg": angle, "cloth_sim": want_cloth,
                               "cam": [round(cam.x, 1), round(cam.y, 1), round(cam.z, 1)] if cam else None,
                               "threat_bounds": bounds_of(_st["threat"]),
                               "skel_bounds": bounds_of_skel(_st["threat"])})
            L("SHOT " + png + " cloth=%s" % want_cloth)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 40:
            save()
            return
        try:
            world = gw()
            if world is not None:
                S["cvars_end"] = cvar_read(world)
                set_cloth(world, True)
            fill_light(_st["pawn"], _st["threat"], False)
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
