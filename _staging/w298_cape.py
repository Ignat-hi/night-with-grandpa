"""w298_cape.py -- the cloak, close up, with the SUBJECT moved instead of the camera.

WHY w227 FAILED, MEASURED. w227 placed the player pawn and shot from the resulting camera. The
recorded frames say why that cannot work:

    want z = 236.0   (pin.z 116 + CAM_Z 120)
    cam  z = 157.6   on ALL SIX cases

The camera never rose, and three cases recorded the *same* `cam_loc` for three different requested
angles. Two independent causes:

  1. `set_actor_location` on the player PAWN is immediately undone in z by the
     CharacterMovementComponent, which re-lands the capsule on the floor. Moving the pawn does not
     move the camera; it moves the camera horizontally and then it falls back.
  2. `place()` derived the orbit direction from `threat.get_actor_rotation().yaw` -- the LIVE yaw,
     which the AI rewrites every tick. So "34" and "90" were measured against different actor
     orientations and `a_34` and `a_side` produced an identical target. The angle labels were not
     describing anything.

WHAT THIS DOES. The camera is left exactly where the pawn spawns it, and it is never moved again, so
there is no interpolation and no lag to model. The THREAT is placed `DIST` cm along the camera's own
horizontal forward, and both its location and its yaw are re-written every tick from the post-tick
callback, so the AI cannot rotate it away mid-case. Each case then holds the placement for
WAIT_FRAMES frames with the cloth simulating, and only then is the frame captured -- with nothing
moving in that tick.

The requested transform and the actor's ACTUAL transform are both recorded at shot time, so the
evidence checks itself instead of being read on trust.

SIX FRAMES: front / 34 / side, at `cloth_blend_weight` 0 (pure skinning: the ground truth the
simulation must agree with) and 1 (pure simulation). The question is not "is the cloth pretty" --
it is "does the simulated sheet produce the same cloak the mesh draws, or does it add geometry that
is not on the body".

Writes _staging/w298_cape.json and Saved/shots/w298_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w298_cape.json"

DIST = 330.0          # camera-to-subject, cm. A 190 cm figure fills the frame at this range.
WAIT_FRAMES = 12      # frames the placement is held before the capture
GAP_FRAMES = 8        # frames between a capture and the next placement

OFF = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0}

CASES = [
    ("a_front", "front", 0.0),
    ("a_34", "34", 0.0),
    ("a_side", "side", 0.0),
    ("b_front", "front", 1.0),
    ("b_34", "34", 1.0),
    ("b_side", "side", 1.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "place", "pin": None,
       "target": None, "blend": None, "rec": None}


def L(m):
    unreal.log("[w298] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def hold():
    """Re-assert the subject's transform. Runs last in the tick, so it wins over the AI."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    try:
        _st["threat"].set_actor_location(loc, False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def set_blend(w):
    if _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S.setdefault("blend_readback", {})[str(w)] = float(
            _st["comp"].get_editor_property("cloth_blend_weight"))
        L("blend -> %.1f (read back %s)" % (w, S["blend_readback"][str(w)]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def place(side):
    cam = _st["cam"]
    cl = cam.get_camera_location()
    cr = cam.get_camera_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    base = _st["pin"]
    o = unreal.Vector(cl.x + hx * DIST, cl.y + hy * DIST, base.z)
    # Face the camera: the mesh's front is -Y in its local frame, so world front is
    # (sin yaw, -cos yaw) and solving that against the camera direction gives this yaw.
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + OFF[side])
    _st["target"] = (o, rot)
    hold()
    return {"side": side, "want": v3(o), "want_yaw": round(rot.yaw, 2),
            "cam": v3(cl), "cam_rot": [round(cr.pitch, 2), round(cr.yaw, 2), round(cr.roll, 2)]}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    keep = [ln for ln in text.split("\n") if "buf_" in ln or "count=" in ln]
    keep = [ln for ln in keep if "asset[2]" in ln] or keep[:2]
    L("MEASURE %s :: %s" % (tag, " | ".join(keep)[:600]))
    return " | ".join(keep)[:1200]


def on_tick(delta):
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1
    if _st["phase"] in ("settle", "shoot"):
        hold()

    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        try:
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception:
            pass
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        _st["threat"] = threat
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["comp"] = cs[0] if cs else None
        _st["pawn"] = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["pc"] = unreal.GameplayStatics.get_player_controller(world, 0)
        _st["cam"] = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        if None in (_st["pawn"], _st["pc"], _st["cam"], _st["comp"]):
            S["errors"].append("missing objects")
            _st["phase"] = "failed"
            save()
            return
        # The park at night is unlit at this range; an unlit frame cannot be judged.
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(8000.0)
                lights[0].set_inner_cone_angle(48.0)
                lights[0].set_outer_cone_angle(70.0)
                lights[0].set_intensity(12000.0)
                S["light"] = "pawn spot raised to 12000"
        except Exception as e:
            S["errors"].append("light: " + str(e)[:140])

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["scene"] = {
            "cam_loc": v3(_st["cam"].get_camera_location()),
            "cam_rot": [round(x, 2) for x in (
                _st["cam"].get_camera_rotation().pitch,
                _st["cam"].get_camera_rotation().yaw,
                _st["cam"].get_camera_rotation().roll)],
            "pawn": v3(_st["pawn"].get_actor_location()),
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pin=%s scene cam=%s" % (S["pin"], S["scene"]["cam_loc"]))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["step"] = "place"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, side, blend = CASES[_st["idx"]]

        if _st["step"] == "gap":
            _st["n"] += 1
            if _st["n"] < GAP_FRAMES:
                return
            _st["step"] = "place"
            _st["n"] = 0
            _st["idx"] += 1
            save()
            return

        if _st["step"] == "place":
            set_blend(blend)
            _st["rec"] = {"tag": tag, "side": side, "blend": blend, "frame": S["frame"]}
            _st["rec"]["place"] = place(side)
            _st["step"] = "wait"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "wait":
            _st["n"] += 1
            if _st["n"] < WAIT_FRAMES:
                save()
                return
            _st["step"] = "shot"
            save()
            return

        if _st["step"] == "shot":
            rec = _st["rec"]
            # Nothing is moved in this tick: the frame about to be captured is the one that has
            # been on screen for WAIT_FRAMES frames at this placement and this blend.
            try:
                a_loc = _st["threat"].get_actor_location()
                a_rot = _st["threat"].get_actor_rotation()
                rec["actual"] = v3(a_loc)
                rec["actual_yaw"] = round(float(a_rot.yaw), 2)
                want = rec["place"]["want"]
                rec["loc_err_cm"] = round(math.dist((a_loc.x, a_loc.y, a_loc.z),
                                                    (want[0], want[1], want[2])), 2)
                rec["yaw_err_deg"] = round(
                    (rec["actual_yaw"] - rec["place"]["want_yaw"] + 180.0) % 360.0 - 180.0, 2)
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            png = "%s/w298_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f err=%.2fcm/%.2fdeg" % (tag, blend, rec.get("loc_err_cm", -1),
                                                        rec.get("yaw_err_deg", -1)))
            _st["step"] = "gap"
            _st["n"] = 0
            save()
            return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 12:
            save()
            return
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()


