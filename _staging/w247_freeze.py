"""w247_freeze.py -- the same cloak, the same POSE: does the simulation shape the cape?

WHY w245 COULD NOT ANSWER IT, MEASURED. w245 took `s1` (blend 1) and `s0` (blend 0) "two ticks
apart", and the diff tool then reported

    s1 vs s0    cape over8 = 35.34 %   background 0.03 %   <- the A/B
    s1 vs s1b   cape over8 = 34.91 %   background 0.03 %   <- blend 1 vs blend 1

i.e. the NOISE FLOOR equalled the signal. The cause is visible in the crops: the two frames show
the figure in different body poses. `take_high_res_screenshot` costs the better part of a second of
`highres` rendering, so "two ticks apart" is really two *seconds* of Idle animation apart, and the
whole silhouette moves. A pixel diff over any region containing the body cannot separate cloth
from pose.

WHAT THIS DOES. Freezes the animation clock, not the component:

    comp.set_editor_property("global_anim_rate_scale", 0.0)

`GlobalAnimRateScale` is `UPROPERTY(EditAnywhere, BlueprintReadWrite)` on `USkeletalMeshComponent`
(SkeletalMeshComponent.h:676) and it scales the delta handed to the anim instance, so the pose
stops advancing. The cloth simulation does NOT read it -- it ticks in the component's own clothing
update -- so the sheet keeps simulating against a frozen ref pose. That gives:

    z1    blend 1, settled                      the simulated drape
    z0    blend 0, the same frozen pose         pure skinning
    z1b   blend 1 again                         the noise floor; must equal z1
    z1c   blend 1, 40 ticks later               has the sheet converged?

`z1` vs `z0` is the decisive pair: identical pose, identical camera, one variable. `z1` vs `z1b`
calibrates it -- if the noise floor is not near zero the instrument is still broken and the A/B
must not be quoted. `bPauseAnims` was rejected on purpose: the engine's own comment says it "still
refreshes bones" and it gates the animation update wholesale, which risks taking the cloth with it.

Then, with the body still frozen, the impulse:

    imp_out  the body 120 cm aside for eight ticks   the sheet lags behind it
    swing    the body back where it was              the sheet has not caught up yet
    zsettle  forty ticks later                       and it settles

`swing` shares its pose AND its position with `z1c`, so any difference between them is cloth that
is still moving -- that is the inertia evidence.

Writes _staging/w247_freeze.json and Saved/shots/w247_<tag>.png. Read-only in the project.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w247_freeze.json"

DIST = 330.0
SETTLE = 60
OFFSET_CM = 120.0

# (tag, blend-or-None, ticks held before the capture, sideways offset in cm)
STEPS = [
    ("z1", 1.0, 0, 0.0),
    ("z0", 0.0, 4, 0.0),
    ("z1b", 1.0, 4, 0.0),
    ("z1c", None, 40, 0.0),
    ("imp_out", None, 8, OFFSET_CM),
    ("swing", None, 3, 0.0),
    ("zsettle", None, 45, 0.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "cam": None, "idx": 0, "step": "apply", "pin": None, "target": None, "blend": None,
       "rec": None, "off": 0.0}


def L(m):
    unreal.log("[w247] " + str(m))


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
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    off = _st["off"]
    try:
        _st["threat"].set_actor_location(unreal.Vector(loc.x + off, loc.y, loc.z), False, True)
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


def shoot(tag):
    png = "%s/w247_%s.png" % (OUT, tag)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
        return None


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

        # FREEZE THE ANIMATION CLOCK. The cloth does not read this property, so the sheet keeps
        # simulating against a static ref pose -- which is the whole point.
        try:
            _st["comp"].set_editor_property("global_anim_rate_scale", 0.0)
            S["rate_readback"] = float(_st["comp"].get_editor_property("global_anim_rate_scale"))
            L("global_anim_rate_scale -> %.3f" % S["rate_readback"])
        except Exception as e:
            S["errors"].append("rate: " + str(e)[:140])

        _st["phase"] = "settle"
        _st["n"] = 0
        set_blend(1.0)
        L("pin=%s place=%s" % (S["pin"], S["place"]))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < SETTLE:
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
            _st["rec"] = {"tag": tag, "blend": _st["blend"], "frame": S["frame"], "offset_cm": off}
            _st["step"] = "wait"
            _st["n"] = 0
            save()
            return

        _st["n"] += 1
        if _st["n"] <= wait:
            save()
            return
        rec = _st["rec"]
        rec["actual"] = v3(_st["threat"].get_actor_location())
        rec["png"] = shoot(tag)
        S["shots"].append(rec)
        L("SHOT %s blend=%s off=%.0f actual=%s" % (tag, rec["blend"], off, rec["actual"]))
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