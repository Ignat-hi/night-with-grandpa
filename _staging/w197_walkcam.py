"""w197_walkcam.py -- a real walking capture: his own locomotion, his own clip, a free camera.

THREE THINGS THIS FIXES THAT EVERY EARLIER CAPTURE GOT WRONG:

1. THE CAMERA WAS THE PLAYER. `stand()` parked the player pawn 320 cm in front of him, so he
   perceived the player at point-blank range and escalated Wander -> Charge -> Attack in the middle
   of the capture (w196 log :527/:553). A spawned CameraActor with `set_view_target_with_blend`
   lets the player pawn be parked kilometres away, out of every sense, so the state stays Wander
   and the gait under test is the patrol gait.

2. THE WALK CLIP NEVER PLAYED, and the reason is a guard, not a gate. `PlayAnim` logs on every
   call including a null resolve, and w196's log has NO `..._GN_Walk` line in 60 s of real
   locomotion while `GN_Endo_GN_Idle` stayed live. `UpdateMovement` calls the hysteresis only
   `if (State == Wander && AnimWander && AnimPatrol)` (GNThreat.cpp:1937), so a null `AnimPatrol`
   silently disables the whole Wander/Walk switch and he walks in the idle pose. This script
   READS the six anim properties and reports what they actually hold; if `AnimPatrol` is null it
   assigns the walk asset for the duration of the capture and says so in the report, because a
   harness may patch a property and must not pretend it did not.

3. THE FEET WERE A BROKEN INSTRUMENT. w196 read `foot.L`/`foot.R` as a constant (0,0,-96) in all
   ten frames of a 9 450 cm walk. A name that does not resolve does not raise, it returns a
   plausible number. This records, for every probed bone, whether the socket actually exists, and
   keeps `head` as the known-good control (it oscillates 0.06..1.41 cm on Idle in w193).

Writes Saved/shots/w197_*.png and _staging/w197_walkcam.json.
"""

import unreal
import json
import math
import time

REPORT = r"E:/GNight/_staging/w197_walkcam.json"
OUT = r"E:/GNight/Saved/shots"
WALK_CLIP = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"
FAR = unreal.Vector(24000.0, 24000.0, 200.0)
SHOTS = 12
HOLD = 16
LEG_CM = 2600.0
NAV_BUDGET_S = 150.0

PROBE_BONES = ["head", "neck", "pelvis", "foot.L", "foot.R", "shin.L", "shin.R",
               "thigh.L", "thigh.R", "hand.L", "hand.R", "spine_02", "clavicle.L"]
ANIM_PROPS = ["anim_wander", "anim_patrol", "anim_stalk", "anim_charge",
              "anim_attack", "anim_retreat"]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": [], "anim": {},
     "bones": {}, "nav": {}, "notes": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "cam": None,
       "t0": None, "dest": None, "last_move": 0, "patched": False}


def L(m):
    unreal.log("[w197] " + str(m))


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def proj(world, point, extent=600.0):
    try:
        return unreal.NavigationSystemV1.project_point_to_navigation(
            world, point, None, None, query_extent=unreal.Vector(extent, extent, extent))
    except Exception:
        return None


def move_status(threat):
    try:
        c = threat.get_controller()
        return str(c.get_move_status()) if c is not None else "no-controller"
    except Exception as e:
        return "raised:" + str(e)[:70]


def cur_anim(threat):
    try:
        a = threat.get_current_anim_sequence()
        return a.get_name() if a is not None else None
    except Exception:
        return None


def issue_move(threat, dest):
    info = {"dest": v3(dest)}
    try:
        ctrl = threat.get_controller()
    except Exception as e:
        info["call"] = "raised:" + str(e)[:120]
        return info
    if ctrl is None:
        info["call"] = "no controller"
        return info
    for label, fn in (("kw", lambda: ctrl.move_to_location(
                          dest, acceptance_radius=-1.0, stop_on_overlap=True,
                          use_pathfinding=True, project_destination_to_navigation=True)),
                      ("pos2", lambda: ctrl.move_to_location(dest, -1.0))):
        try:
            info["result"] = str(fn())
            info["call"] = label
            break
        except Exception as e:
            info["call"] = label + " raised: " + str(e)[:150]
    info["status_after"] = move_status(threat)
    return info


def read_anims(threat):
    out = {}
    for p in ANIM_PROPS:
        try:
            a = threat.get_editor_property(p)
            out[p] = a.get_name() if a is not None else None
        except Exception as e:
            out[p] = "unreadable: " + str(e)[:90]
    return out


def pose(comp, origin):
    out = {}
    for name in PROBE_BONES:
        rec = {"exists": None, "loc": None}
        try:
            rec["exists"] = bool(comp.does_socket_exist(name, False))
        except Exception:
            try:
                rec["exists"] = bool(comp.get_socket_location(name) is not None)
            except Exception:
                rec["exists"] = None
        try:
            l = comp.get_socket_location(name)
            if l is not None:
                rec["loc"] = [round(l.x - origin[0], 2), round(l.y - origin[1], 2),
                              round(l.z - origin[2], 2)]
        except Exception:
            pass
        out[name] = rec
    _st.setdefault("bone_seen", {})
    for k, v in out.items():
        if v.get("exists"):
            _st["bone_seen"][k] = True
    return out


def place_cam(origin):
    cam = _st["cam"]
    if cam is None:
        return
    loc = unreal.Vector(origin[0] + 520.0, origin[1] - 60.0, origin[2] + 90.0)
    cam.set_actor_location(loc, False, False)
    yaw = 180.0
    cam.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-6.0, yaw=yaw), False)


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            S["editor_world"] = w.get_name() if w else None
            if not S["editor_world"] or "L_ParkNight" not in S["editor_world"]:
                S["errors"].append("WRONG MAP: " + str(S["editor_world"]))
                _st["phase"] = "failed"
                save()
                return
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["t0"] = time.time()
            _st["phase"] = "find"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception as e:
            S["errors"].append("world: " + str(e)[:150])
        if world is None:
            save()
            return
        _st["world"] = world
        S["world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:150])
        threat = comp = pawn = pc = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is not None:
            cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = cs[0] if cs else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:120])
        if None in (threat, comp, pawn, pc):
            S["errors"].append("missing actors")
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})

        # ---- free camera, so the player pawn can leave the scene entirely
        try:
            start = threat.get_actor_location()
            cam = unreal.GameplayStatics.begin_spawn_actor_from_class(
                world, unreal.CameraActor, unreal.Vector(start.x + 520.0, start.y - 60.0,
                                                         start.z + 90.0),
                unreal.Rotator(roll=0.0, pitch=-6.0, yaw=180.0))
            if cam is not None:
                cam = unreal.GameplayStatics.finish_spawn_actor(cam)
            _st["cam"] = cam
            S["camera_spawned"] = cam is not None
            if cam is not None:
                pc.set_view_target_with_blend(cam, 0.0)
        except Exception as e:
            S["errors"].append("camera: " + str(e)[:200])

        # ---- park the player far away, out of every sense
        try:
            pawn.set_actor_location(FAR, False, False)
            S["player_parked"] = v3(pawn.get_actor_location())
        except Exception as e:
            S["errors"].append("park: " + str(e)[:150])

        S["anim"] = read_anims(threat)
        L("ANIM PROPS " + json.dumps(S["anim"], default=str)[:500])
        L("current_anim=" + str(cur_anim(threat)))
        S["anim"]["current"] = cur_anim(threat)

        # ---- harness patch, only if the guard is silently disabled
        if S["anim"].get("anim_patrol") is None:
            try:
                walk = unreal.load_asset(WALK_CLIP)
                threat.set_editor_property("anim_patrol", walk)
                _st["patched"] = True
                S["anim"]["patched_anim_patrol"] = (walk.get_name() if walk else None)
                S["notes"].append("anim_patrol was NULL at runtime; assigned the walk asset for the "
                                  "capture. GNThreat.cpp:1937 guards the Wander->Walk hysteresis on "
                                  "`AnimPatrol`, so a null silently disables it.")
                L("PATCHED anim_patrol")
            except Exception as e:
                S["errors"].append("patch anim_patrol: " + str(e)[:180])
            S["anim"]["after_patch"] = read_anims(threat)

        _st["phase"] = "navwait"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "navwait":
        _st["n"] += 1
        if _st["n"] % 60:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        tl = _st["threat"].get_actor_location()
        p = proj(_st["world"], tl, 400.0)
        S["nav"].setdefault("polls", []).append({"t": round(el, 1), "ok": p is not None})
        L("NAV t=%.0fs on_mesh=%s" % (el, p is not None))
        if p is not None or el > NAV_BUDGET_S:
            S["nav"]["ready"] = p is not None
            _st["phase"] = "stage"
            _st["n"] = 0
        save()
        return

    if _st["phase"] == "stage":
        _st["n"] += 1
        if _st["n"] < 6:
            save()
            return
        o = _st["threat"].get_actor_location()
        dest = proj(_st["world"], unreal.Vector(o.x - LEG_CM * 0.7, o.y - LEG_CM * 0.7, o.z), 900.0)
        if dest is None:
            dest = unreal.Vector(o.x - LEG_CM * 0.7, o.y - LEG_CM * 0.7, o.z)
        _st["dest"] = dest
        S["move"] = issue_move(_st["threat"], dest)
        S["walk_start"] = v3(o)
        L("MOVE " + json.dumps(S["move"], default=str)[:400])
        try:
            for s in range(4):
                _st["comp"].show_material_section(s, s, True, 0)
            _st["comp"].set_cast_shadow(False)
        except Exception as e:
            S["errors"].append("sections: " + str(e)[:120])
        # key light travelling with the camera, so the garment is legible at 5 m
        try:
            kl = unreal.GameplayStatics.begin_spawn_actor_from_class(
                _st["world"], unreal.SpotLight, unreal.Vector(1000.0, 1000.0, 400.0),
                unreal.Rotator(roll=0.0, pitch=-20.0, yaw=0.0))
            if kl is not None:
                kl = unreal.GameplayStatics.finish_spawn_actor(kl)
            _st["key"] = kl
            S["key_spawned"] = kl is not None
        except Exception as e:
            S["errors"].append("key light: " + str(e)[:160])
        _st["phase"] = "shoot"
        _st["i"] = 0
        _st["wait"] = 0
        _st["last_move"] = f
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= SHOTS:
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        o = _st["threat"].get_actor_location()
        place_cam(v3(o))
        try:
            kl = _st.get("key")
            if kl is not None:
                kl.set_actor_location(unreal.Vector(o.x + 420.0, o.y - 380.0, o.z + 300.0),
                                      False, False)
                kl.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-32.0, yaw=180.0), False)
        except Exception:
            pass
        # keep one long leg going
        if _st["i"] > 0 and f - _st["last_move"] > 70:
            st = move_status(_st["threat"])
            if "Moving" not in st and _st["dest"] is not None:
                d = _st["dest"]
                nd = proj(_st["world"],
                          unreal.Vector(d.x - LEG_CM * 0.7, d.y - LEG_CM * 0.7, d.z), 900.0)
                if nd is not None:
                    _st["dest"] = nd
                S.setdefault("reissues", []).append(issue_move(_st["threat"], _st["dest"]))
                L("REISSUE status=%s" % st)
            _st["last_move"] = f
        _st["wait"] += 1
        if _st["wait"] < HOLD:
            save()
            return
        if _st["busy"]:
            return
        png = "%s/w197_%02d.png" % (OUT, _st["i"])
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["samples"].append({"label": "w197_%02d" % _st["i"], "png": png,
                                 "loc": v3(o), "status": move_status(_st["threat"]),
                                 "anim": cur_anim(_st["threat"]),
                                 "pose": pose(_st["comp"], v3(o))})
            L("SHOT %02d loc=%s anim=%s status=%s"
              % (_st["i"], v3(o), cur_anim(_st["threat"]), move_status(_st["threat"])))
        except Exception as e:
            S["errors"].append("shot: " + str(e)[:150])
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 25:
            save()
            return
        try:
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        S["bones_resolved"] = sorted([k for k, v in _st.get("bone_seen", {}).items() if v])
        _st["phase"] = "done"
        L("DONE samples=%d errors=%d" % (len(S["samples"]), len(S["errors"])))
        save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
