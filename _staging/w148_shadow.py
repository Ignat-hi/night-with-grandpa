"""w148_shadow.py -- are the black rectangles a SHADOW, and if so, of what.

State of the evidence before this run:
  * w145_sweep_side.py: the cloth mesh is closed at az 270 (all 10 boundary loops at the hem,
    z 12.7..27.9 cm; the window band has none).
  * w146_probe_rect.py: every ray in the band z 25..85 cm hits a FRONT-facing surface, no
    backfaces, no deep cells -> not a hole and not an inverted patch.
  * w145_ab.py: the rectangles are identical with p.ClothPhysics 0 -> not the simulation.
  * w147_blender_view.py: the same mesh, same angle, plain diffuse, camera-side sun -> uniform,
    NO rectangles -> not the geometry and not the material.

That leaves SHADOWING, and the shadow caster that is present in the cloth-only frames is the
endoskeleton: show_material_section hides a section from the colour pass, and this project has
never verified whether it also removes it from the shadow depth pass. The fill light is a
6000-lumen spot AT THE CAMERA, which is a hard single source -- exactly the setup that projects
two crisp rectangular shadows of the two legs onto the inside of the cape.

Four frames at az 270, cloth only:
  A control        -- fill light at the camera, shadows on
  B cast_shadow 0  -- same light, the threat mesh casts no shadow at all
  C light moved    -- same shadows, light from above-front: a shadow MOVES, geometry does not
  D fill light off -- moonlight only

Run: powershell -File _staging/w148_shadow.ps1
Writes Saved/shots/w148_{a,b,c,d}_left_cloak.png and _staging/w148_shadow.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w148_owner", None) is not None:
    unreal.log("[W148] second execution ignored")
    raise SystemExit
unreal._w148_owner = "w148_shadow"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w148_shadow.json"
PAWN_Z = 101.28

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "yaw": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None}

PLAN = [
    ("a_control", "camera", True, 6000.0),
    ("b_noshadow", "camera", False, 6000.0),
    ("c_lightmoved", "above", True, 6000.0),
    ("d_lightoff", "camera", True, 0.0),
]


def L(m):
    unreal.log("[W148] " + str(m))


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
        if _st["n"] >= 60:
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
        label, mode, cast, intensity = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            # cloth only: face and metal hidden from the colour pass
            for s in range(3):
                try:
                    _st["comp"].show_material_section(s, s, s not in (0, 1), 0)
                except Exception as e:
                    S["errors"].append("show %d: %s" % (s, str(e)[:110]))
            try:
                _st["comp"].set_cast_shadow(bool(cast))
            except Exception as e:
                S["errors"].append("cast_shadow: " + str(e)[:120])
            try:
                _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
            except Exception:
                pass
            stand(_st["pawn"], _st["pc"], loc, 270.0, 400.0, 90.0)
            # the light: camera-side (attached spot, as w119 does) or moved above-front
            try:
                c = _st["light"]
                if c is not None:
                    c.set_mobility(unreal.ComponentMobility.MOVABLE)
                    c.set_visibility(True)
                    c.set_attenuation_radius(5000.0)
                    c.set_inner_cone_angle(48.0)
                    c.set_outer_cone_angle(85.0)
                    c.set_intensity(float(intensity))
                    if mode == "above":
                        c.set_world_location(unreal.Vector(loc[0] + 150.0, loc[1] - 250.0,
                                                           loc[2] + 320.0))
                        c.set_world_rotation(unreal.Rotator(roll=0.0, pitch=-45.0, yaw=180.0))
            except Exception as e:
                S["errors"].append("light setup: " + str(e)[:140])
        _st["wait"] += 1
        if _st["wait"] < 20:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w148_%s.png" % label)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w148_" + label, "png": png, "mode": mode,
                               "cast_shadow": cast, "intensity": intensity, "frame": f})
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
            for s in range(3):
                _st["comp"].show_material_section(s, s, True, 0)
            _st["comp"].set_cast_shadow(True)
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
