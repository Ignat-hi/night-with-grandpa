"""w104_turn.py -- a turntable of the shipped Grandpa, with the numbers that explain it.

WHY A TURNTABLE AND NOT ANOTHER SINGLE FRAME.

w103 photographed the same actor at component scale 1.0 and 0.59 from three angles. The two
scales differ by exactly the w98 hack, and the bones scale with them (root->head 155.05 cm at
1.0, 91.57 cm at 0.5906), so the component transform is doing exactly what it says. But the
FRONT view at 0.5906 reads as a hooded cloaked figure while the SIDE view at the same scale
reads as a bent splinter, and those are the same geometry a quarter turn apart. One angle
cannot separate "the cloak is a flat sheet" from "the pose is hunched" from "the geometry is
wrong", and the project has already shipped two conclusions drawn from one frame each.

So: eight azimuths at a fixed distance, then two head close-ups. The head shots are the ones
that answer the user's second complaint (the face sits off-centre), because it is a claim about
where the face sits relative to the hood, not about the silhouette.

It also records, per shot:
  * `get_editor_property('bounds')` on the skeletal component -- the RENDERED bounds, which is
    the only number that can settle "the mesh is 2x its own skeleton" without pixels;
  * `get_socket_location` for root/head/foot_l -- the rig's own size;
  so the mesh-to-rig ratio is arithmetic.

Nothing is judged here. PNGs to Saved/shots, facts to _staging/w104_turn.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w104_owner", None) is not None:
    unreal.log("[W104] second execution ignored")
    raise SystemExit
unreal._w104_owner = "w104_turn"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w104_turn.json"

PAWN_Z = 101.28
AZIMUTHS = [0, 45, 90, 135, 180, 225, 270, 315]
TURN_DIST = 300.0

# label, azimuth deg, distance, aim height above the actor z
HEAD_SHOTS = [
    ("w104_head_front", 0.0, 150.0, 120.0),
    ("w104_head_3q", 40.0, 150.0, 120.0),
    ("w104_head_side", 90.0, 150.0, 120.0),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "bounds": {}, "bones": {}, "scale": None}
_st = {"phase": "boot", "settle": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "head_mode": False}


def L(m):
    unreal.log("[W104] " + str(m))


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
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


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


def skel_comp(threat):
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        return comps[0] if comps else None
    except Exception as e:
        S["errors"].append("skel comp: " + str(e)[:120])
        return None


def comp_bounds(comp):
    """The RENDERED bounds, via the reflected UPROPERTY. This is the mesh-vs-rig number."""
    out = {}
    try:
        b = comp.get_editor_property("bounds")
        origin = b.origin
        box = b.box_extent
        sphere = b.sphere_radius
        out = {"origin": v3(origin), "extent": v3(box), "sphere_radius": round(sphere, 2),
               "height_cm": round(box.z * 2.0, 2)}
    except Exception as e:
        out = {"error": str(e)[:140]}
    return out


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "foot_l"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception as e:
            out[b] = "err " + str(e)[:60]
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


def force_view(pc, pawn):
    try:
        pc.set_view_target_with_blend(pawn, 0.0)
        vt = pc.get_view_target()
        return vt.get_class().get_name() if vt else None
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:120])
        return "err"


def cam_loc(pc):
    try:
        mgr = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        return v3(mgr.get_camera_location())
    except Exception:
        return None


def fill_light(pawn, on, intensity=7000.0):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(7000.0)
        c.set_inner_cone_angle(45.0)
        c.set_outer_cone_angle(80.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(intensity if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


def stand(pawn, pc, target, azimuth_deg, dist, aim_z_offset):
    a = math.radians(azimuth_deg)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z_offset) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    return [round(px, 1), round(py, 1)]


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
        threat = find_threat(world)
        comp = skel_comp(threat) if threat is not None else None
        pawn = pc = None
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
            s = comp.get_editor_property("relative_scale3d")
            S["scale"] = [round(s.x, 4), round(s.y, 4), round(s.z, 4)]
        except Exception as e:
            S["scale"] = "err " + str(e)[:100]
        S["bounds_at_scale"] = {"scale": S["scale"], "bounds": comp_bounds(comp),
                                "bones": bone_reads(comp)}
        L("BOUNDS/SCALE " + json.dumps(S["bounds_at_scale"], default=str)[:500])
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] >= 40:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        total = len(AZIMUTHS) + len(HEAD_SHOTS)
        if _st["i"] >= total:
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        if _st["i"] < len(AZIMUTHS):
            label = "w104_az%03d" % AZIMUTHS[_st["i"]]
            az = float(AZIMUTHS[_st["i"]])
            dist, aim = TURN_DIST, 90.0
        else:
            k = _st["i"] - len(AZIMUTHS)
            label, az, dist, aim = HEAD_SHOTS[k]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        force_view(_st["pc"], _st["pawn"])
        fill_light(_st["pawn"], True, 7000.0 if _st["i"] >= len(AZIMUTHS) else 5000.0)
        dest = stand(_st["pawn"], _st["pc"], loc, az, dist, aim)
        _st["wait"] += 1
        if _st["wait"] < 12:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            b = comp_bounds(_st["comp"])
            bones = bone_reads(_st["comp"])
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "azimuth": az, "dist": dist,
                               "pawn": dest, "cam_loc": cam_loc(_st["pc"]),
                               "threat_loc": loc, "bounds": b, "bones": bones, "frame": f})
            L("SHOT %s h=%s" % (label, b.get("height_cm")))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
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
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
