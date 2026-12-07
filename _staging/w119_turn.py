"""w119_turn.py -- a turnaround at the CONVENTION THAT IS ACTUALLY FRONT, with the actor yaw pinned.

WHY. w118 shot "front" at azimuth 270 and produced a closed white column. Reading its own frames back
in order shows why and the answer is a measurement error, not a product defect:

    w118_body_front270  (hide cloth) -> the metal body is complete: ribcage rings, spine, pelvis,
                                        legs, both feet, and the FACE seen in profile.
    w118_full_side000   (az 0)       -> the OPEN cape: two panels, the cage, pelvis and legs visible
                                        through the opening, and the face plate pointing at the camera.

So the figure's front is +X, i.e. azimuth 000 in this project's own convention, and every capture
labelled "front" at 270 in w107-w118 was photographing the back of the cloak. The source-FBX render
(Saved/shots/bfbx_v43_az270.png) used the same cos/sin placement, so it is the SAME convention and
the comparison across the two renderers was never apples to apples: Blender was handed 270 and drew
the front, Unreal was handed 270 and showed the back.

That leaves the real question open: does the garment read as a cloak, and is the face centred in the
hood, from the angle a player actually sees. This run answers it with:

    * the threat's yaw read first, then zeroed, so every azimuth below is relative to the actor and
      not to wherever it had wandered to;
    * full + cloak-only at 0/90/180/270 -- a closed silhouette at 90/270 and an opening at 0 is what
      a real cape does, and a closed silhouette at 0 as well would be the defect;
    * a face-card-only frame (hide metal + cloth) at az 0, which is the only view in which "the face
      is centred" is a statement that can be checked at all;
    * a head close-up at az 0, the front, which w118 could not take because it aimed at 270.

Writes Saved/shots/w119_*.png and _staging/w119_turn.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w119_owner", None) is not None:
    unreal.log("[W119] second execution ignored")
    raise SystemExit
unreal._w119_owner = "w119_turn"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w119_turn.json"
PAWN_Z = 101.28
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "yaw": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W119] " + str(m))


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


def stand(pawn, pc, target, az_in, dist, aim_z):
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "hand_l", "foot_l", "spine_01"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


# label, azimuth (0 = FRONT, +X), distance, aim_z, hidden sections (0=Face 1=Metal 2=Cloth)
PLAN = [
    ("front_full", 0.0, 400.0, 90.0, []),
    ("right_full", 90.0, 400.0, 90.0, []),
    ("back_full", 180.0, 400.0, 90.0, []),
    ("left_full", 270.0, 400.0, 90.0, []),
    ("front_cloak", 0.0, 400.0, 90.0, [0, 1]),
    ("left_cloak", 270.0, 400.0, 90.0, [0, 1]),
    ("back_cloak", 180.0, 400.0, 90.0, [0, 1]),
    ("front_head", 0.0, 120.0, 62.0, []),
    ("front_faceonly", 0.0, 120.0, 62.0, [1, 2]),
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
        # read the yaw BEFORE touching it: this is the number that explains every earlier frame
        try:
            r = threat.get_actor_rotation()
            S["yaw"]["read"] = {"roll": round(r.roll, 2), "pitch": round(r.pitch, 2),
                                "yaw": round(r.yaw, 2)}
            L("YAW read " + json.dumps(S["yaw"]["read"]))
        except Exception as e:
            S["errors"].append("read yaw: " + str(e)[:120])
        try:
            threat.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
            r = threat.get_actor_rotation()
            S["yaw"]["set"] = {"roll": round(r.roll, 2), "pitch": round(r.pitch, 2),
                               "yaw": round(r.yaw, 2)}
            L("YAW set " + json.dumps(S["yaw"]["set"]))
        except Exception as e:
            S["errors"].append("set yaw: " + str(e)[:120])
        try:
            comp.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
        except Exception as e:
            S["errors"].append("set scale: " + str(e)[:120])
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
        png = os.path.join(OUT, "w119_" + label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w119_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z, "hidden": hide,
                               "threat_loc": loc, "frame": f})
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
