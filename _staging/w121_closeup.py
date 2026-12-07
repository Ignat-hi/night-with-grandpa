"""w121_closeup.py -- level-camera close-ups, plus the two switches that say WHAT moves the geometry.

WHY THE CAMERA CHANGED. w119 proved `set_control_rotation` carries YAW into this pawn and does not
carry PITCH: every shot came back with the horizon on the image centre while the formula asked for
6-12 degrees of elevation, and w119_front_head framed the ribcage instead of the head. A pitch that
silently does nothing is the same class of error as a default argument that matches nothing, so this
run stops relying on it: the camera sits 58 cm above the pawn, therefore pawn_z = wanted_camera_z -
58 with the camera LEVEL puts the wanted height exactly on the image centre. No pitch involved.

WHAT IT MEASURES. w120's crop of w119_front_full shows a gap between each ankle joint and its shoe,
and two clean rectangles cut in the left cape panel. Both need to be attributed before they are
called defects, because there are exactly three things that can move this mesh:

    1. the Idle animation (bone transforms),
    2. the Chaos cloth simulation (CA_GN_Cloak, 4586 tethers as of w118),
    3. the import itself (bind pose).

So the same framing is shot three times: as shipped, with `p.ClothPhysics 0`, and with the skeletal
component switched to a single-node animation mode with no asset -- which is the bind pose, not
"whatever the animation happens to be". Whatever differs between those three is caused by the thing
that was switched off, and nothing else.

Also reads the mesh's material slot names, and re-shoots section 0 alone at a framed height, because
w119_front_faceonly (hide metal + cloth) rendered NOTHING at all -- so the slot that is named GN_Face
appears to carry no triangles, and if that is true then the face on screen is somewhere else and the
w111 two_sided fix on GN_Face did not touch the thing that is visible.

Writes Saved/shots/w121_*.png and _staging/w121_closeup.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w121_owner", None) is not None:
    unreal.log("[W121] second execution ignored")
    raise SystemExit
unreal._w121_owner = "w121_closeup"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w121_closeup.json"
CAM_ABOVE_PAWN = 58.0
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "mats": {},
     "modes": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "base": None}


def L(m):
    unreal.log("[W121] " + str(m))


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


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(5000.0)
        c.set_inner_cone_angle(48.0)
        c.set_outer_cone_angle(85.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


def place(target, az_in, dist, cam_z):
    """Level camera: pawn_z = cam_z - 58, yaw only. Pitch is deliberately zero -- see the docstring."""
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn = _st["pawn"]
    pawn.set_actor_location(unreal.Vector(px, py, cam_z - CAM_ABOVE_PAWN), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


def camera_state():
    try:
        cam = _st["pc"].get_player_camera_manager()
        return {"loc": v3(cam.get_camera_location()), "rot": v3(cam.get_camera_rotation())}
    except Exception as e:
        S["errors"].append("camera_state: " + str(e)[:120])
        return {}


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "foot_l", "foot_r", "calf_l", "thigh_l"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    if isinstance(out.get("calf_l"), list) and isinstance(out.get("foot_l"), list):
        out["_foot_below_calf_cm"] = round(out["calf_l"][2] - out["foot_l"][2], 2)
    return out


# label, azimuth, distance, camera world z, hidden sections, mode
PLAN = [
    ("head_front", 0.0, 150.0, 185.0, [], "live"),
    ("torso_front", 0.0, 260.0, 140.0, [], "live"),
    ("feet_low", 0.0, 200.0, 45.0, [], "live"),
    ("feet_low_noclothsim", 0.0, 200.0, 45.0, [], "noclothsim"),
    ("full_front", 0.0, 330.0, 110.0, [], "live"),
    ("full_front_noclothsim", 0.0, 330.0, 110.0, [], "noclothsim"),
    ("full_front_bindpose", 0.0, 330.0, 110.0, [], "bindpose"),
    ("feeties_bindpose", 0.0, 200.0, 45.0, [], "bindpose"),
    ("sec0_only_face", 0.0, 150.0, 185.0, [1, 2], "live"),
    ("sec1_only_metal", 0.0, 150.0, 185.0, [0, 2], "live"),
]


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
        threat = None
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
        comp = None
        pawn = pc = None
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
        except Exception as e:
            S["errors"].append("set yaw: " + str(e)[:120])
        try:
            comp.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
        except Exception as e:
            S["errors"].append("set scale: " + str(e)[:120])
        S["base"] = v3(threat.get_actor_location())
        _st["base"] = S["base"]
        # material slot names, so "section 0 is GN_Face" stops being an assumption
        try:
            mesh = comp.get_editor_property("skeletal_mesh")
            mats = mesh.get_editor_property("materials")
            S["mats"]["slots"] = [m.get_name() if m else None for m in mats]
            S["mats"]["count"] = len(mats)
            L("MATS " + json.dumps(S["mats"]))
        except Exception as e:
            S["errors"].append("mats: " + str(e)[:200])
        S["bones"] = bone_reads(comp)
        L("BONES " + json.dumps(S["bones"], default=str))
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        try:
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        if _st["n"] >= 45:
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
        label, az, dist, cam_z, hide, mode = PLAN[_st["i"]]
        if _st["wait"] == 0:
            # ---- mode switch, once per shot, before the first framing step ----
            try:
                w = gw()
                if mode == "noclothsim":
                    unreal.SystemLibrary.execute_console_command(w, "p.ClothPhysics 0")
                    S["modes"][label] = "p.ClothPhysics 0"
                elif mode == "bindpose":
                    unreal.SystemLibrary.execute_console_command(w, "p.ClothPhysics 0")
                    _st["comp"].set_animation_mode(
                        unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                    try:
                        _st["comp"].set_animation(None)
                    except Exception:
                        pass
                    S["modes"][label] = "single_node + no anim, p.ClothPhysics 0"
                else:
                    unreal.SystemLibrary.execute_console_command(w, "p.ClothPhysics 1")
                    try:
                        _st["comp"].set_animation_mode(
                            unreal.AnimationMode.ANIMATION_BLUEPRINT)
                    except Exception:
                        pass
                    S["modes"][label] = "as shipped"
                L("MODE %s -> %s" % (label, S["modes"][label]))
            except Exception as e:
                S["errors"].append("mode %s: %s" % (label, str(e)[:200]))
            for s in range(3):
                try:
                    _st["comp"].show_material_section(s, s, s not in hide, 0)
                except Exception as e:
                    S["errors"].append("show %d: %s" % (s, str(e)[:110]))
            try:
                _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
            except Exception:
                pass
            fill_light(_st["pawn"], True)
        place(_st["base"], az, dist, cam_z)
        _st["wait"] += 1
        if _st["wait"] < 18:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w121_" + label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w121_" + label, "png": png, "azimuth": az,
                               "dist": dist, "cam_z": cam_z, "hidden": hide,
                               "mode": S["modes"].get(label), "camera": camera_state(),
                               "frame": f})
            L("SHOT %s cam=%s" % (label, json.dumps(camera_state(), default=str)))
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
            for s in range(3):
                _st["comp"].show_material_section(s, s, True, 0)
            try:
                w = gw()
                unreal.SystemLibrary.execute_console_command(w, "p.ClothPhysics 1")
            except Exception:
                pass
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
    S["notes"] = ["tick callback registered"]
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
