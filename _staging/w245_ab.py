"""w245_ab.py -- the same cloak, same camera, same pose: does the SIMULATION drive it?

WHY w228 ALONE CANNOT ANSWER THIS. w228 captured the six cases in order, so `a_front` and
`b_front` are 22 s apart and the threat's Idle animation has moved his head between them. Any
difference between those two frames is therefore attributable to the POSE as well as to the
cloth blend, and a comparison that cannot separate them is not evidence.

WHAT THIS DOES. One run, one camera, one placement, and the frames are taken back-to-back:

  s1    blend 1, after the sheet has settled          the simulated drape
  s0    blend 0, TWO ticks later                      pure skinning at (almost) the same pose
  s1b   blend 1, two ticks later                      proves the A/B is reversible
  s1c   blend 1, forty ticks later                    the settled drape again
  swing after a 120 cm sideways teleport and back     inertia: the body is back, the cloth is not
  settl forty ticks later                             the cloth settles

`s0` vs `s1` is the decisive pair: two ticks apart, so the pose is the same to within the Idle
animation's per-frame displacement, and the only variable is `cloth_blend_weight`. If the cape
shape differs there, the simulation is what makes it.

Writes _staging/w245_ab.json and Saved/shots/w245_<tag>.png. Read-only in the project.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w245_ab.json"

DIST = 330.0
SETTLE_FRAMES = 45
OFFSET_CM = 120.0     # the teleport that gives the cloth an impulse

# (tag, blend-or-None, ticks held before the capture, sideways offset in cm)
#
# `imp_out` is the impulse: the body is teleported 120 cm sideways and held there for six ticks,
# which leaves the sheet trailing behind it. `swing` then puts the body back -- so at that frame
# the body is where it was in `s1c` and any remaining difference is cloth that has not caught up.
STEPS = [
    ("s1", 1.0, 0, 0.0),
    ("s0", 0.0, 2, 0.0),
    ("s1b", 1.0, 2, 0.0),
    ("s1c", None, 40, 0.0),
    ("imp_out", None, 6, 120.0),
    ("swing", None, 3, 0.0),
    ("settled", None, 45, 0.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "cam": None, "idx": 0, "step": "apply", "pin": None, "target": None, "blend": None,
       "rec": None, "off": 0.0}


def L(m):
    unreal.log("[w245] " + str(m))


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
    """Re-assert the subject's transform last in the tick, so the AI cannot move it."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    off = _st["off"]
    try:
        _st["threat"].set_actor_location(
            unreal.Vector(loc.x + off, loc.y, loc.z), False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def set_blend(w):
    if w is None or _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S.setdefault("blend_readback", {})[str(w)] = float(
            _st["comp"].get_editor_property("cloth_blend_weight"))
        L("blend -> %.1f (read back %.1f)" % (w, S["blend_readback"][str(w)]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def find_threat(world):
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        try:
            if "Threat" in a.get_class().get_name():
                return a
        except Exception:
            continue
    return None


def on_tick(delta):
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def shoot(tag):
    png = "%s/w245_%s.png" % (OUT, tag)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
        return None


def _tick():
    S["frame"] += 1
    if _st["phase"] in ("settle", "shots"):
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
        threat = find_threat(world)
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["threat"] = threat
        _st["comp"] = comps[0] if comps else None
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["cam"] = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        if _st["comp"] is None or _st["cam"] is None or pawn is None:
            S["errors"].append("missing objects")
            _st["phase"] = "failed"
            save()
            return
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(8000.0)
                lights[0].set_inner_cone_angle(48.0)
                lights[0].set_outer_cone_angle(70.0)
                lights[0].set_intensity(12000.0)
        except Exception as e:
            S["errors"].append("light: " + str(e)[:140])

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        cl = _st["cam"].get_camera_location()
        cr = _st["cam"].get_camera_rotation()
        fwd = unreal.MathLibrary.get_forward_vector(cr)
        n = math.hypot(fwd.x, fwd.y)
        hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
        o = unreal.Vector(cl.x + hx * DIST, cl.y + hy * DIST, _st["pin"].z)
        yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
        _st["target"] = (o, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face))
        S["place"] = {"want": v3(o), "want_yaw": round(yaw_face, 2), "cam": v3(cl)}
        _st["phase"] = "settle"
        _st["n"] = 0
        set_blend(1.0)
        L("pin=%s place=%s" % (S["pin"], S["place"]))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < SETTLE_FRAMES:
            save()
            return
        _st["phase"] = "shots"
        _st["idx"] = 0
        _st["step"] = "apply"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shots":
        if _st["idx"] >= len(STEPS):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, blend, wait, off = STEPS[_st["idx"]]

        if _st["step"] == "apply":
            set_blend(blend)
            _st["off"] = off
            _st["rec"] = {"tag": tag, "blend": _st["blend"], "frame": S["frame"],
                          "offset_cm": off}
            _st["step"] = "wait"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "wait":
            _st["n"] += 1
            if _st["n"] <= wait:
                save()
                return
            rec = _st["rec"]
            a_loc = _st["threat"].get_actor_location()
            rec["actual"] = v3(a_loc)
            rec["png"] = shoot(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%s off=%.0f actual=%s"
              % (tag, rec["blend"], off, rec["actual"]))
            _st["idx"] += 1
            _st["step"] = "apply"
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