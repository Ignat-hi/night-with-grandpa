"""w155_diag.py -- identify the protruding limb, with shadows out of the picture.

w149 judged the cloak on the park's own night light and the result was a set of near-black
frames (cloak lum 1-2 from the front) that could only be read after a 5x gain, which turns
ground into white and makes a shadow indistinguishable from geometry. w148 had already shown
that a fill light at the camera paints the endoskeleton's leg shadows onto the cape's inside.

So this run separates the two things that were being confused:
  * cast_shadow OFF on the threat mesh -> no self-shadowing, no cape-on-ground shadow;
  * a 3000-lumen fill at the camera, wide cone -> the figure is actually lit;
  * the cloth section (2) hidden in half the frames -> the skeleton is visible in the same pose,
    so a limb that appears in both frames is geometry, and one that appears only with the cloth
    on is a shadow.

Also logs world positions of the hand/foot/head bones, so the limb's reach can be compared
with the cape's own measured x extent (cloth x -34.4..+36.9 cm in the bind pose, w151).

Writes Saved/shots/w155_*.png and _staging/w155_diag.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w155_owner", None) is not None:
    unreal.log("[W155] second execution ignored")
    raise SystemExit
unreal._w155_owner = "w155_diag"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w155_diag.json"
PAWN_Z = 101.28
CLOTH_SECTION = 2

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "notes": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None}

# label, azimuth, distance, aim_z, cloth_visible, intensity
PLAN = [
    ("lit_front_4m",        0.0, 400.0, 90.0, True,  3000.0),
    ("lit_front_2m",        0.0, 250.0, 95.0, True,  3000.0),
    ("lit_front_2m_nocloth", 0.0, 250.0, 95.0, False, 3000.0),
    ("lit_hip_2m",          0.0, 200.0, 70.0, True,  3000.0),
    ("lit_hip_2m_nocloth",  0.0, 200.0, 70.0, False, 3000.0),
    ("lit_side_2m",       270.0, 250.0, 95.0, True,  3000.0),
    ("lit_back_4m",       180.0, 400.0, 90.0, True,  3000.0),
    ("lit_feet_1m",         0.0, 120.0, 30.0, True,  3000.0),
    ("lit_feet_1m_nocloth", 0.0, 120.0, 30.0, False, 3000.0),
]

BONE_CANDIDATES = [
    "head", "neck", "spine_03", "spine02", "spine_02", "pelvis", "hips",
    "hand.L", "hand.R", "hand_l", "hand_r", "lowerarm_l", "lowerarm_r",
    "forearm.L", "forearm.R", "foot.L", "foot.R", "foot_l", "foot_r",
    "shin.L", "shin.R", "toe.L", "toe.R",
]


def L(m):
    unreal.log("[W155] " + str(m))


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


def probe_bones(comp, origin):
    out = {}
    for name in BONE_CANDIDATES:
        try:
            loc = comp.get_socket_location(name)
        except Exception:
            continue
        if loc is None:
            continue
        out[name] = {
            "world": v3(loc),
            "rel_cm": [round(loc.x - origin[0], 2),
                       round(loc.y - origin[1], 2),
                       round(loc.z - origin[2], 2)],
        }
    return out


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
            S["yaw"] = {"yaw": round(threat.get_actor_rotation().yaw, 2)}
        except Exception as e:
            S["errors"].append("set yaw: " + str(e)[:120])
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception as e:
            S["errors"].append("light: " + str(e)[:120])
        try:
            S["num_sections"] = comp.get_num_materials()
        except Exception:
            pass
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
        label, az, dist, aim_z, cloth_on, intensity = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            # section visibility
            for s in range(4):
                try:
                    show = True if s != CLOTH_SECTION else bool(cloth_on)
                    _st["comp"].show_material_section(s, s, show, 0)
                except Exception:
                    pass
            try:
                _st["comp"].set_cast_shadow(False)
            except Exception as e:
                S["errors"].append("cast_shadow: " + str(e)[:120])
            try:
                _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
            except Exception:
                pass
            try:
                c = _st["light"]
                if c is not None:
                    c.set_mobility(unreal.ComponentMobility.MOVABLE)
                    c.set_visibility(True)
                    c.set_attenuation_radius(6000.0)
                    c.set_inner_cone_angle(45.0)
                    c.set_outer_cone_angle(70.0)
                    c.set_intensity(float(intensity))
            except Exception as e:
                S["errors"].append("light setup: " + str(e)[:140])
            stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
            # bone probe once, on the first frame of the first shot
            if not S["bones"]:
                S["bones"] = probe_bones(_st["comp"], loc)
                try:
                    S["pawn_rot"] = {"yaw": round(_st["pawn"].get_actor_rotation().yaw, 2)}
                    S["ctrl_rot"] = {"yaw": round(_st["pc"].get_control_rotation().yaw, 2)}
                except Exception:
                    pass
        _st["wait"] += 1
        if _st["wait"] < 20:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w155_%s.png" % label)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w155_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z, "cloth": cloth_on,
                               "intensity": intensity, "frame": f})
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
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            try:
                _st["comp"].set_cast_shadow(True)
            except Exception:
                pass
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
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
