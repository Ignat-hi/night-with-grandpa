"""w101_cam.py -- take the PIE view away from whatever owns it, and measure the rig's bones.

TWO FAILURES THIS ANSWERS, both measured rather than assumed.

1. THE VIEW IS NOT THE PAWN'S. w99_paint2.py asked for shots at 400 cm and at 180 cm and got
   pixel-aligned palm trunks: moving the player pawn changed nothing, so the view belonged to
   something else (`pc.set_view_target` re-aims it explicitly). Until that is fixed every
   "close-up" in this project is the spawn camera wearing a close-up's filename.

2. THE BONES CANNOT BE READ WITH `get_bone_location` -- that function is not exposed to Python
   (`'SkeletalMeshComponent' object has no attribute 'get_bone_location'`, w100_probe.json).
   Rather than guess the replacement, this run DUMPS every bone- and socket-shaped attribute
   name on the live component and then tries them in order, recording which one answered. A
   rig measurement that silently returns the wrong thing is worse than no measurement.

`relative_scale3d` already reads 0.59 in a live world (w100_probe.json), so the mesh component
is correctly sized; if the bones turn out to be 192 cm apart while the geometry is metres wide,
the defect is between the skeleton and the vertices, not in the transform.

Nothing is teleported except the player pawn (which is a camera, not the subject).
Writes PNGs to Saved/shots and facts to _staging/w101_cam.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w101_owner", None) is not None:
    unreal.log("[W101] second execution ignored")
    raise SystemExit
unreal._w101_owner = "w101_cam"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w101_cam.json"

PAWN_Z = 101.28
BONE_CANDIDATES = ["root", "pelvis", "spine_01", "spine_02", "spine_03",
                   "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l",
                   "thigh_l", "calf_l", "foot_l"]

# label, distance cm, eye height above the threat's own z
SHOTS = [
    ("w101_all_600", 600.0, 60.0, True),
    ("w101_all_600_nocloth", 600.0, 60.0, False),
    ("w101_all_300", 300.0, 40.0, True),
    ("w101_all_900", 900.0, 80.0, True),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "api": {}, "bone_reads": {}, "view": {}, "cloth_toggles": []}
_st = {"phase": "boot", "settle": 0, "shot": 0, "wait": 0,
       "threat": None, "comp": None, "pawn": None, "pc": None, "cam": None,
       "bone_fn": None}


def L(m):
    unreal.log("[W101] " + str(m))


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


def dump_api(comp, pc, cam):
    """Record what actually exists, so the next reader does not have to guess."""
    def names(obj, keys):
        try:
            return sorted([n for n in dir(obj) if any(k in n.lower() for k in keys)])
        except Exception as e:
            return ["err " + str(e)[:80]]
    S["api"] = {
        "comp_bone_socket": names(comp, ["bone", "socket"]),
        "comp_material": names(comp, ["material"]),
        "pc_view": names(pc, ["view", "camera", "possess"]),
        "cam_reads": names(cam, ["camera"]) if cam else "no camera manager",
    }
    L("API bones/sockets: " + ",".join(S["api"]["comp_bone_socket"])[:900])


def read_bones(comp):
    """Try each candidate read; keep the first that answers with a plausible value."""
    out = {}
    fns = ["get_socket_location", "get_socket_transform", "get_bone_transform",
           "get_bone_location"]
    for fn in fns:
        if not hasattr(comp, fn):
            out[fn] = "absent"
            continue
        try:
            getattr(comp, fn)("head")
            out[fn] = "answered"
            if _st["bone_fn"] is None:
                _st["bone_fn"] = fn
        except Exception as e:
            out[fn] = "raised: " + str(e)[:90]
    S["bone_reads"]["which_functions"] = out
    reads = {}
    fn = _st["bone_fn"]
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
            except Exception as e:
                reads[b] = "err " + str(e)[:60]
    reads["_fn"] = fn
    # arithmetic the claim will rest on
    try:
        if isinstance(reads.get("root"), list) and isinstance(reads.get("head"), list):
            reads["_head_above_root_cm"] = round(reads["head"][2] - reads["root"][2], 2)
        if isinstance(reads.get("foot_l"), list) and isinstance(reads.get("head"), list):
            reads["_head_above_foot_cm"] = round(reads["head"][2] - reads["foot_l"][2], 2)
    except Exception:
        pass
    S["bone_reads"]["values"] = reads
    L("BONES " + json.dumps(reads, default=str)[:1200])
    return reads


def snapshot_view(pc, tag):
    try:
        mgr = pc.get_player_camera_manager()
        loc = v3(mgr.get_camera_location())
        rot = mgr.get_camera_rotation()
        entry = {"at": tag, "cam_loc": loc,
                 "cam_rot": [round(rot.roll, 2), round(rot.pitch, 2), round(rot.yaw, 2)]}
        try:
            vt = pc.get_view_target()
            entry["view_target"] = vt.get_name() if vt else None
            entry["view_target_class"] = vt.get_class().get_name() if vt else None
        except Exception as e:
            entry["view_target"] = "err " + str(e)[:80]
        S["view"].setdefault("samples", []).append(entry)
        L("VIEW " + json.dumps(entry, default=str))
        return entry
    except Exception as e:
        S["errors"].append("snapshot_view: " + str(e)[:150])
        return None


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


def stand_at(pawn, pc, target, dist, eye_z):
    """Put the PAWN (a camera carrier) at `dist` from the threat, facing him."""
    t = unreal.Vector(target[0], target[1], target[2])
    p = pawn.get_actor_location()
    d = unreal.Vector(t.x - p.x, t.y - p.y, 0.0)
    ln = max(1.0, math.sqrt(d.x * d.x + d.y * d.y))
    ux, uy = d.x / ln, d.y / ln
    dest = unreal.Vector(t.x - ux * dist, t.y - uy * dist, min(PAWN_Z, t.z + eye_z))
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
        c.set_attenuation_radius(7000.0)
        c.set_inner_cone_angle(45.0)
        c.set_outer_cone_angle(75.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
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
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
            cam = pc.get_player_camera_manager()
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
            pawn = pc = cam = None
        if threat is None or comp is None or pawn is None or pc is None:
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc, "cam": cam})
        dump_api(comp, pc, cam)
        S["threat_loc"] = v3(threat.get_actor_location())
        S["pawn_loc"] = v3(pawn.get_actor_location())
        read_bones(comp)
        snapshot_view(pc, "before_view_target")
        # THE FIX: the view belonged to something that was not the pawn.
        try:
            pc.set_view_target(pawn)
            S["view"]["set_view_target"] = "ok"
        except Exception as e:
            S["view"]["set_view_target"] = "err " + str(e)[:120]
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] == 10:
            # prove the camera is now ours: move the pawn and see if the camera moves with it
            snapshot_view(_st["pc"], "settle_10")
        if _st["settle"] == 20:
            loc = _st["threat"].get_actor_location()
            dest = stand_at(_st["pawn"], _st["pc"], v3(loc), 600.0, 60.0)
            S["framing_test"] = {"dest": v3(dest)}
        if _st["settle"] == 30:
            entry = snapshot_view(_st["pc"], "after_move")
            S["framing_test"]["after_move"] = entry
            try:
                S["framing_test"]["pawn_now"] = v3(_st["pawn"].get_actor_location())
            except Exception:
                pass
        if _st["settle"] >= 60:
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
        label, dist, eye_z, cloth = SHOTS[_st["shot"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            set_cloth(gw(), cloth)
            fill_light(_st["pawn"], True)
        stand_at(_st["pawn"], _st["pc"], loc, dist, eye_z)
        _st["wait"] += 1
        if _st["wait"] < 12:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            reads = S["bone_reads"].get("values", {})
            S["shots"].append({"label": label, "png": png, "dist": dist, "cloth": cloth,
                               "threat_loc": loc, "frame": f,
                               "head_above_root_cm": reads.get("_head_above_root_cm"),
                               "head_above_foot_cm": reads.get("_head_above_foot_cm")})
            L("SHOT " + png)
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
            snapshot_view(_st["pc"], "end")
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
