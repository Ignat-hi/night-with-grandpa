"""w112_capture.py -- photograph Grandpa after the TwoSided fix, from the FRONT this time.

WHAT CHANGED SINCE THE LAST CAPTURE. _staging/w111_fix_mat.json says all three materials now read
back `two_sided = True` off the saved assets (GN_Cloth, GN_Face, GN_Metal; before = False). If the
lattice was backface culling, these frames show a garment instead of its interior.

WHAT THIS RUN ALSO SETTLES, because it was never measured: whether the DRAWN mesh is larger than its
own skeleton. w108 recorded a frame in which the figure filled a 333 cm frame at 300 cm and was cut
off at the top, while the same frame's bones put his head only 16 cm above the camera -- which cannot
both be true. So this run reads the component's rendered bounds (`bounds`, `bounds_origin`,
`bounds_extent`) in the SAME frame as the bone positions. If the bounds say ~325 cm tall while
root->head is 155 cm, the inverse bind matrices disagree with the pose and the repair is a
ref-skeleton sync, not an art pass. If the bounds say ~190 cm, the earlier framing was simply wrong.

Azimuth convention, corrected: the face card sits at Y -0.079..-0.026 in the source, so the FRONT is
-Y, i.e. azimuth 270. Every earlier capture used 0/90/225 and never once photographed his face.

Writes Saved/shots/w112_*.png and _staging/w112_capture.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w112_owner", None) is not None:
    unreal.log("[W112] second execution ignored")
    raise SystemExit
unreal._w112_owner = "w112_capture"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w112_capture.json"

PAWN_Z = 101.28
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "scale": None,
     "bones": {}, "bounds": {}, "bounds_at_shots": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W112] " + str(m))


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


def force_view(pc, pawn):
    try:
        pc.set_view_target_with_blend(pawn, 0.0)
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:120])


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
        c.set_attenuation_radius(5000.0)
        c.set_inner_cone_angle(48.0)
        c.set_outer_cone_angle(85.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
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
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


def rendered_bounds(comp):
    """The renderer's own idea of the component's extent, in world space."""
    out = {}
    for prop in ("bounds_origin", "bounds_extent", "bounds", "cached_bounds"):
        try:
            v = comp.get_editor_property(prop)
            if hasattr(v, "x"):
                out[prop] = v3(v)
            elif hasattr(v, "origin"):
                out[prop] = {"origin": v3(v.origin), "box_extent": v3(v.box_extent),
                             "sphere_radius": round(v.sphere_radius, 2)}
            else:
                out[prop] = str(v)[:200]
        except Exception as e:
            out[prop] = "err " + str(e)[:90]
    return out


PLAN = [
    ("front270_500", 270.0, 500.0, 90.0),
    ("side000_500", 0.0, 500.0, 90.0),
    ("back090_500", 90.0, 500.0, 90.0),
    ("quarter225_500", 225.0, 500.0, 90.0),
    ("head270_170", 270.0, 170.0, 152.0),
    ("front270_300", 270.0, 300.0, 95.0),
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
            S["waiting"] = {"threat": threat is not None, "comp": comp is not None,
                            "pawn": pawn is not None, "pc": pc is not None}
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            comp.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
            S["scale"] = [SCALE, SCALE, SCALE]
        except Exception as e:
            S["errors"].append("set scale: " + str(e)[:120])
        S["bones"] = bone_reads(comp)
        S["bounds"] = rendered_bounds(comp)
        try:
            mesh = comp.get_skeletal_mesh_asset()
            S["mesh"] = mesh.get_path_name()
            arr = mesh.get_editor_property("mesh_clothing_assets")
            S["clothing"] = [c.get_path_name() for c in arr] if arr else []
        except Exception as e:
            S["clothing"] = "err " + str(e)[:130]
        L("BONES " + json.dumps(S["bones"], default=str))
        L("BOUNDS " + json.dumps(S["bounds"], default=str))
        L("CLOTHING " + json.dumps(S["clothing"], default=str)[:300])
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        force_view(_st["pc"], _st["pawn"])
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
        label, az, dist, aim_z = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            force_view(_st["pc"], _st["pawn"])
            fill_light(_st["pawn"], True)
        stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
        _st["wait"] += 1
        if _st["wait"] < 16:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w112_" + label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w112_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z,
                               "cam_loc": cam_loc(_st["pc"]), "threat_loc": loc,
                               "bones": bone_reads(_st["comp"]),
                               "bounds": rendered_bounds(_st["comp"]), "frame": f})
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
