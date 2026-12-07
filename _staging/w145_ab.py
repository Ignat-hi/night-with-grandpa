"""w145_ab.py -- two answers in one editor launch, because they share one setup.

QUESTION 1: the black rectangles in w119's az-270 view. w145_sweep_side.py proved the MESH is
closed there (all 10 boundary loops sit at the hem, z 12.7..27.9 cm; the window band has none),
so whatever is drawing them is not a hole in the geometry. The remaining candidates are the hem's
rectangular tatter slots and the CLOTH SIM, and only an A/B separates them: the same frames with
p.ClothPhysics 1 and with p.ClothPhysics 0. With the sim off the mesh renders in its animated
pose, i.e. exactly the geometry the sweep measured.

QUESTION 2: "does it look like a cloak". w119 shot at ~2 s after begin_play. Cloth starts from
the animated pose and gravity has to pull it into a drape, so a 2 s frame is a TRANSIENT. This run
settles 600 ticks first and shoots the same angles, so the settled silhouette can be judged.

Both phases use the same conventions as w119: front is azimuth 0 (+X), the actor's yaw is zeroed
before anything is measured, and the camera is level (this pawn does not carry pitch through
set_control_rotation).

Writes Saved/shots/w145_{late,nosim}_*.png and _staging/w145_ab.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w145_owner", None) is not None:
    unreal.log("[W145] second execution ignored")
    raise SystemExit
unreal._w145_owner = "w145_ab"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w145_ab.json"
PAWN_Z = 101.28
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "yaw": {},
     "cvar": {}, "bounds": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "prefix": "late"}


def L(m):
    unreal.log("[W145] " + str(m))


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


def cloth_cvar(value):
    """p.ClothPhysics is the engine's own gate for creating a clothing simulation instance
    (SkeletalMeshComponentPhysics.cpp:59, default 1). Setting it before begin_play is what
    makes the 'sim off' arm a real arm and not a hope."""
    w = None
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        pass
    try:
        unreal.SystemLibrary.execute_console_command(w, "p.ClothPhysics %d" % value)
        L("cvar p.ClothPhysics -> %d" % value)
    except Exception as e:
        S["errors"].append("cvar set: " + str(e)[:140])
    for fn in ("get_console_variable_float_value", "get_console_variable_int_value"):
        try:
            S["cvar"][fn] = round(getattr(unreal.SystemLibrary, fn)("p.ClothPhysics"), 3)
        except Exception as e:
            S["cvar"][fn] = "err: " + str(e)[:90]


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


def stand(pawn, pc, target, az_in, dist, aim_z):
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def bounds_of(comp):
    for fn in ("get_bounds", "get_editor_property"):
        try:
            if fn == "get_bounds":
                b = comp.get_bounds()
            else:
                b = comp.get_editor_property("bounds")
            return {"origin": v3(b.origin), "extent": v3(b.box_extent)}
        except Exception as e:
            last = str(e)[:90]
    return {"err": last}


PLAN = [
    ("front_full", 0.0, 400.0, 90.0, []),
    ("front_cloak", 0.0, 400.0, 90.0, [0, 1]),
    ("left_cloak", 270.0, 400.0, 90.0, [0, 1]),
    ("back_cloak", 180.0, 400.0, 90.0, [0, 1]),
    ("right_cloak", 90.0, 400.0, 90.0, [0, 1]),
    ("front_head", 0.0, 120.0, 62.0, []),
]


def find_actors():
    world = gw()
    if world is None:
        return False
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
        return False
    _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
    try:
        threat.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
        r = threat.get_actor_rotation()
        S["yaw"][_st["prefix"]] = {"roll": round(r.roll, 2), "pitch": round(r.pitch, 2),
                                   "yaw": round(r.yaw, 2)}
    except Exception as e:
        S["errors"].append("set yaw: " + str(e)[:120])
    try:
        comp.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
    except Exception as e:
        S["errors"].append("set scale: " + str(e)[:120])
    for b in ("root", "head"):
        try:
            S["bones"][_st["prefix"] + "_" + b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    S["bounds"].append({"phase": _st["prefix"], "at": "find", "b": bounds_of(comp)})
    L("FOUND prefix=%s bones=%s" % (_st["prefix"], json.dumps(S["bones"], default=str)))
    return True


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
            cloth_cvar(1)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["phase"] = "find"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        if find_actors():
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
        need = 600 if _st["prefix"] == "late" else 90
        if _st["n"] == need:
            S["bounds"].append({"phase": _st["prefix"], "at": "settled", "b": bounds_of(_st["comp"])})
        if _st["n"] >= need:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "switch" if _st["prefix"] == "late" else "flush"
            _st["n"] = 0
            save()
            return
        label, az, dist, aim_z, hide = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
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
        stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
        _st["wait"] += 1
        if _st["wait"] < 16:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w145_%s_%s.png" % (_st["prefix"], label))
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w145_%s_%s" % (_st["prefix"], label), "png": png,
                               "azimuth": az, "dist": dist, "aim_z": aim_z, "hidden": hide,
                               "threat_loc": loc, "frame": f,
                               "bounds": bounds_of(_st["comp"])})
            L("SHOT %s_%s" % (_st["prefix"], label))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    # ---- second arm: end play, disable the cloth sim, begin play again -------------------------
    if _st["phase"] == "switch":
        _st["n"] += 1
        if _st["n"] == 1:
            try:
                for s in range(3):
                    _st["comp"].show_material_section(s, s, True, 0)
                fill_light(_st["pawn"], False)
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
            except Exception as e:
                S["errors"].append("end play 1: " + str(e)[:150])
        if _st["n"] == 40:
            cloth_cvar(0)
        if _st["n"] == 70:
            try:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            except Exception as e:
                S["errors"].append("begin play 2: " + str(e)[:150])
        if _st["n"] >= 70:
            _st["prefix"] = "nosim"
            _st["phase"] = "find"
            _st["n"] = 0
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
            fill_light(_st["pawn"], False)
            cloth_cvar(1)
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
