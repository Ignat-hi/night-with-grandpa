"""w167_diag.py -- look at Grandpa after the cloth asset became the garment.

WHAT CHANGED SINCE w155
=======================
CA_GN_Cloak used to simulate a parametric superellipse tube (4 586 verts, closed, no
hood, x +/-46.8 cm, z 3.22..144.02). It now simulates the outer skin of the garment
itself: 5 153 verts / 9 199 tris, x -34.4..+36.9, z 12.73..144.02, open at the front
by ~118 degrees, 1 369 verts pinned in the collar band and dynamic 3 027 / tethers
3 027 / untethered 0. Receipt: _staging/w164_author.log.

So the questions are no longer "is the cloth attached to the asset"; they are visual:
  1. does the cape HANG -- i.e. drape from the collar and follow the body's silhouette
     instead of standing off it or turning into near-lens chrome;
  2. is the front opening an opening, and does the hood still sit on the head;
  3. does the sheet MOVE between two frames of the same view (a frozen cloth and a
     settled cloth look alike in a single frame, so two shots are the instrument);
  4. and the facet "rectangles" of w145-w149: are they still there.

INSTRUMENTS, AND WHY EACH IS THERE
==================================
  * cast_shadow=False on the threat. w148 established that a fill light at the camera
    projects the endoskeleton's leg shadows onto the cape's inside, which reads as a
    hole in the garment. Off, so a dark region is geometry or shading and not a shadow.
  * a 3 000-lumen wide fill, because the park at night renders the cape at luminance
    1-2 (w149), which cannot be judged.
  * cloth ON and OFF at the same view and distance (hip, side): anything that appears
    only with the cloth on is cloth, anything visible in both is body.
  * a repeated view (front_2m / front_2m_t2, front_4m / front_4m_t2) with a long hold
    between them: the only way to tell a hanging cloth from a frozen one from stills.
  * threat yaw pinned to 0, front = azimuth 0. In w107-w118 "front" was captured at
    azimuth 270, which was the BACK; that error cost several sessions.

Writes Saved/shots/w167_*.png and _staging/w167_diag.json
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w167_owner", None) is not None:
    unreal.log("[W167] second execution ignored")
    raise SystemExit
unreal._w167_owner = "w167_diag"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w167_diag.json"
PAWN_Z = 101.28
CLOTH_SECTION = 2

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "notes": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None}

# label, azimuth deg, distance cm, aim_z cm, cloth_visible, intensity lm, hold frames
PLAN = [
    ("front_4m",         0.0, 400.0, 90.0, True,  3000.0, 20),
    ("front_2m",         0.0, 250.0, 95.0, True,  3000.0, 20),
    ("front_2m_t2",      0.0, 250.0, 95.0, True,  3000.0, 90),
    ("hip_2m",           0.0, 200.0, 70.0, True,  3000.0, 20),
    ("hip_2m_nocloth",   0.0, 200.0, 70.0, False, 3000.0, 20),
    ("side_2m",        270.0, 250.0, 95.0, True,  3000.0, 20),
    ("side_2m_nocloth",270.0, 250.0, 95.0, False, 3000.0, 20),
    ("back_4m",        180.0, 400.0, 90.0, True,  3000.0, 20),
    ("feet_1m",          0.0, 120.0, 30.0, True,  3000.0, 20),
    ("front_4m_t2",      0.0, 400.0, 90.0, True,  3000.0, 120),
]

BONE_CANDIDATES = [
    "head", "neck", "spine_03", "spine_02", "spine_01", "pelvis",
    "hand.L", "hand.R", "foot.L", "foot.R", "shin.L", "shin.R",
    "upperarm.L", "upperarm.R", "clavicle.L", "clavicle.R",
]


def L(m):
    unreal.log("[W167] " + str(m))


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


def probe_bones(comp, origin):
    out = {}
    for name in BONE_CANDIDATES:
        try:
            loc = comp.get_socket_location(name)
        except Exception:
            continue
        if loc is None:
            continue
        out[name] = {"world": v3(loc),
                     "rel_cm": [round(loc.x - origin[0], 2),
                                round(loc.y - origin[1], 2),
                                round(loc.z - origin[2], 2)]}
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
        label, az, dist, aim_z, cloth_on, intensity, hold = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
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
            stand(_st["pawn"], _st["pc"], loc, az, dist)
            if not S["bones"]:
                S["bones"] = probe_bones(_st["comp"], loc)
                try:
                    S["pawn_rot"] = {"yaw": round(_st["pawn"].get_actor_rotation().yaw, 2)}
                    S["ctrl_rot"] = {"yaw": round(_st["pc"].get_control_rotation().yaw, 2)}
                except Exception:
                    pass
        _st["wait"] += 1
        if _st["wait"] < hold:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w167_%s.png" % label)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w167_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z, "cloth": cloth_on,
                               "intensity": intensity, "hold": hold, "frame": f})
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
