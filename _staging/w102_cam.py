"""w102_cam.py -- own the camera, then measure the rig.

WHAT WENT WRONG IN w101, so the correction is explicit rather than lucky:
`pc.get_player_camera_manager()` does not exist on this project's `GNMenuPlayerController`, and
it was called inside the block that resolves pawn/controller, so the exception threw away a
pawn that had been found successfully and the run never left the `find` phase. The camera
accessors that ARE present in this repo's history are `unreal.GameplayStatics
.get_player_camera_manager(world, 0)` (used by _staging/w99_shots.py) and
`pc.get_view_target()` / `pc.set_view_target_with_blend(actor, 0.0)` (both measured in
_staging/w24_nothreat_probe.py). This file uses those and nothing else.

THE CAMERA IS FORCED EVERY FRAME. A cutscene endpoint auto-plays at BeginPlay and can possess a
CineCameraActor, so a single `set_view_target` at startup would be silently undone by the next
sequence tick -- exactly the bug that made w99's "400 cm" and "180 cm" shots identical. The view
target is re-asserted on every captured frame and the view target actually in force is recorded
with each shot, so a frame taken through somebody else's lens cannot masquerade as mine.

THE BONES ARE READ THROUGH WHATEVER API ANSWERS. `get_bone_location` is not exposed (w100);
this run dumps every bone/socket-shaped attribute name and then tries the candidates, recording
which one returned a value, so the number quoted later has a named source.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w102_owner", None) is not None:
    unreal.log("[W102] second execution ignored")
    raise SystemExit
unreal._w102_owner = "w102_cam"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w102_cam.json"

PAWN_Z = 101.28
BONE_CANDIDATES = ["root", "pelvis", "spine_01", "spine_02", "spine_03",
                   "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l",
                   "thigh_l", "calf_l", "foot_l"]

# label, distance cm, cloth on
SHOTS = [
    ("w102_all_600", 600.0, True),
    ("w102_all_600_nocloth", 600.0, False),
    ("w102_all_300", 300.0, True),
    ("w102_all_300_nocloth", 300.0, False),
    ("w102_all_900", 900.0, True),
    ("w102_all_1500", 1500.0, True),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "api": {}, "bone_reads": {}, "view": {}, "cloth_toggles": [], "teleport_test": {}}
_st = {"phase": "boot", "settle": 0, "shot": 0, "wait": 0,
       "threat": None, "comp": None, "pawn": None, "pc": None, "cam": None,
       "bone_fn": None}


def L(m):
    unreal.log("[W102] " + str(m))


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


def dump_api(comp, pc):
    try:
        S["api"]["bone_socket_names"] = sorted(
            [n for n in dir(comp) if "bone" in n.lower() or "socket" in n.lower()])
    except Exception as e:
        S["api"]["bone_socket_names"] = "err " + str(e)[:100]
    try:
        S["api"]["pc_view_names"] = sorted(
            [n for n in dir(pc) if "view" in n.lower() or "camera" in n.lower()])
    except Exception as e:
        S["api"]["pc_view_names"] = "err " + str(e)[:100]
    S["api"]["has_set_view_target_with_blend"] = hasattr(pc, "set_view_target_with_blend")
    S["api"]["has_get_view_target"] = hasattr(pc, "get_view_target")
    L("API bone/socket: " + ",".join(S["api"]["bone_socket_names"])[:800])
    L("API pc view: " + ",".join(S["api"]["pc_view_names"])[:500])


def read_bones(comp):
    out = {}
    attempts = {}
    for fn in ("get_socket_location", "get_socket_transform", "get_bone_transform"):
        if not hasattr(comp, fn):
            attempts[fn] = "absent"
            continue
        try:
            getattr(comp, fn)("head")
            attempts[fn] = "answered"
            if _st["bone_fn"] is None:
                _st["bone_fn"] = fn
        except Exception as e:
            attempts[fn] = "raised: " + str(e)[:90]
    S["bone_reads"]["attempts"] = attempts
    fn = _st["bone_fn"]
    reads = {"_fn": fn}
    if fn:
        for b in BONE_CANDIDATES:
            try:
                v = getattr(comp, fn)(b)
                if hasattr(v, "translation"):
                    reads[b] = v3(v.translation)
                elif hasattr(v, "x"):
                    reads[b] = v3(v)
                else:
                    reads[b] = str(v)[:60]
            except Exception:
                try:
                    # get_socket_transform may require a space argument
                    v = getattr(comp, fn)(b, unreal.RelativeTransformSpace.RTS_WORLD)
                    reads[b] = v3(v.translation) if hasattr(v, "translation") else str(v)[:60]
                except Exception as e2:
                    reads[b] = "err " + str(e2)[:60]
    for a, b_, key in (("root", "head", "_head_above_root_cm"),
                       ("foot_l", "head", "_head_above_foot_cm")):
        try:
            if isinstance(reads.get(a), list) and isinstance(reads.get(b_), list):
                reads[key] = round(reads[b_][2] - reads[a][2], 2)
        except Exception:
            pass
    # how wide is the skin, not just how tall the bones: a torn mesh has a huge X spread
    try:
        xs = [v[0] for k, v in reads.items() if isinstance(v, list)]
        zs = [v[2] for k, v in reads.items() if isinstance(v, list)]
        if xs and zs:
            reads["_bone_x_spread_cm"] = round(max(xs) - min(xs), 2)
            reads["_bone_z_span_cm"] = round(max(zs) - min(zs), 2)
    except Exception:
        pass
    S["bone_reads"]["values"] = reads
    L("BONES " + json.dumps(reads, default=str)[:1200])
    return reads


def force_view(pc, pawn):
    """Re-assert the view target; return the class name actually in force afterwards."""
    try:
        try:
            want = pc.get_view_target()
            if want is not None and want.get_name() == pawn.get_name():
                return "GNCharacter(already)"
        except Exception:
            pass
        try:
            pc.set_view_target_with_blend(pawn, 0.0)
        except Exception:
            pc.set_view_target(pawn)
        try:
            vt = pc.get_view_target()
            return vt.get_class().get_name() if vt else None
        except Exception:
            return "set-ok-read-failed"
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:150])
        return "err"


def camera_samples(pc):
    out = {}
    try:
        mgr = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        out["cam_loc"] = v3(mgr.get_camera_location())
        r = mgr.get_camera_rotation()
        out["cam_rot"] = [round(r.roll, 2), round(r.pitch, 2), round(r.yaw, 2)]
    except Exception as e:
        out["cam_err"] = str(e)[:120]
    return out


def set_cloth(world, on):
    try:
        unreal.SystemLibrary.execute_console_command(world, "p.ClothPhysics %d" % (1 if on else 0))
        got = "?"
        try:
            got = str(unreal.SystemLibrary.get_console_variable_string_value("p.ClothPhysics"))
        except Exception:
            pass
        S["cloth_toggles"].append({"want": on, "readback": got})
    except Exception as e:
        S["errors"].append("cloth toggle: " + str(e)[:150])


def stand_at(pawn, pc, target, dist):
    t = unreal.Vector(target[0], target[1], target[2])
    p = pawn.get_actor_location()
    d = unreal.Vector(t.x - p.x, t.y - p.y, 0.0)
    ln = max(1.0, math.sqrt(d.x * d.x + d.y * d.y))
    ux, uy = d.x / ln, d.y / ln
    dest = unreal.Vector(t.x - ux * dist, t.y - uy * dist, PAWN_Z)
    pawn.set_actor_location(dest, False, False)
    yaw = math.degrees(math.atan2(uy, ux))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    return dest


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(9000.0)
        c.set_inner_cone_angle(45.0)
        c.set_outer_cone_angle(75.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(8000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:150])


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
        dump_api(comp, pc)
        S["threat_loc"] = v3(threat.get_actor_location())
        S["pawn_loc"] = v3(pawn.get_actor_location())
        read_bones(comp)
        S["view"]["before"] = {"forced": force_view(pc, pawn), **camera_samples(pc)}
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] == 5:
            S["teleport_test"]["before"] = {"pawn": v3(_st["pawn"].get_actor_location()),
                                            **camera_samples(_st["pc"])}
            loc = _st["threat"].get_actor_location()
            S["teleport_test"]["dest"] = v3(
                stand_at(_st["pawn"], _st["pc"], v3(loc), 600.0))
        if _st["settle"] == 12:
            S["teleport_test"]["after"] = {"pawn": v3(_st["pawn"].get_actor_location()),
                                           **camera_samples(_st["pc"])}
            S["teleport_test"]["pawn_moved"] = (
                S["teleport_test"]["before"]["pawn"] != S["teleport_test"]["after"]["pawn"])
            S["teleport_test"]["cam_moved"] = (
                S["teleport_test"]["before"].get("cam_loc") !=
                S["teleport_test"]["after"].get("cam_loc"))
        if _st["settle"] >= 40:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(SHOTS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, dist, cloth = SHOTS[_st["shot"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            set_cloth(gw(), cloth)
            fill_light(_st["pawn"], True)
        vt = force_view(_st["pc"], _st["pawn"])
        stand_at(_st["pawn"], _st["pc"], loc, dist)
        _st["wait"] += 1
        if _st["wait"] < 12:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            reads = S["bone_reads"].get("values", {})
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "dist": dist, "cloth": cloth,
                               "threat_loc": loc, "frame": f, "view_target": vt,
                               "bones": reads,
                               **camera_samples(_st["pc"])})
            L("SHOT " + png + " vt=" + str(vt))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["shot"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
            save()
            return
        try:
            read_bones(_st["comp"])
            set_cloth(gw(), True)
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
