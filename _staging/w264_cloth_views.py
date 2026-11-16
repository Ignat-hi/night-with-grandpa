"""w264_cloth_views.py -- the cloak from six angles, with the pose held until each capture lands.

Built from w261 by textual substitution. Two instrument defects are fixed, each measured from w261's
frames rather than guessed:

1. THREE OF FOUR FRAMES CONTAINED NO SUBJECT. The report said loc_err_cm 0.0 for every case; the
   montage (_staging/w263_montage.png) shows yaw 34 framed the figure, yaw 0 clipped it at the left
   edge, and yaw 90 plus the blend-0 control did not contain it at all. hold() does run every tick,
   so the pose was not abandoned -- but the high-res screenshot renders and writes on its own
   schedule and the harness advanced on a frame count. w74 already learned this and w261 applied only
   half of it. There is now an `await` step that keeps holding the pose until the PNG exists with
   real bytes.

2. CLOSE-UPS HAVE NEVER WORKED because every earlier attempt moved the CAMERA, which the capture
   ignores (Saved/shots/grandpa_v43_face_90.png is empty gravel). The subject is now placed at a
   per-case distance along the camera's own forward, so the camera still never moves, and the key
   light is scaled with w74's calibration (I = 0.044 * d^2) so a 120 cm face shot is exposed like a
   330 cm full-figure shot.

Six cases: full figure at the angle that worked, a side view, a back view, a 120 cm face, a 175 cm
shoulder band, and the blend-0 control. Writes _staging/w264_cloth_views.json and
Saved/shots/w264_v_*.png.
"""

import json
import os
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w264_cloth_views.json"

DIST = 330.0          # camera-to-subject, cm. A 190 cm figure fills the frame at this range.
DIST_BY_TAG = {}       # filled below, per case
WAIT_FRAMES = 60      # frames the placement is held before the capture
GAP_FRAMES = 12        # frames between a capture and the next placement

OFF = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0}

# Blend 1 (simulation) is the judged case; blend 0 (pure skinning) is the control.
# yaw 34 is the only angle that framed the whole figure in w261, so the close-ups reuse it and only
# the distance changes. The camera is still never moved -- the SUBJECT moves, in front of it.
CASES = [
    ("v_full34", "34", 1.0),
    ("v_full90", "side", 1.0),
    ("v_back", "back", 1.0),
    ("v_face", "34", 1.0),
    ("v_shoulders", "34", 1.0),
    ("v_skin34", "34", 0.0),
]

DIST_BY_TAG = {
    "v_full34": 330.0,
    "v_full90": 330.0,
    "v_back": 330.0,
    "v_face": 120.0,
    "v_shoulders": 175.0,
    "v_skin34": 330.0,
}

# w74's own exposure calibration: intensity that keeps the subject on the same midtone at any range.
LIGHT_K = 0.044

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "place", "pin": None,
       "target": None, "blend": None, "rec": None}


def L(m):
    unreal.log("[w264] " + str(m))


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
    d = float(_st.get("dist", DIST))
    o = unreal.Vector(cl.x + hx * d, cl.y + hy * d, base.z)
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
                lights[0].set_intensity(4800.0)
                _st["light"] = lights[0]
                S["light"] = "pawn spot scaled per case: I = 0.044 * d^2 (w74 calibration)"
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
            _st["dist"] = DIST_BY_TAG.get(tag, DIST)
            _st["rec"]["dist_cm"] = _st["dist"]
            lgt = _st.get("light")
            if lgt is not None:
                try:
                    lgt.set_intensity(LIGHT_K * _st["dist"] * _st["dist"])
                    _st["rec"]["light_intensity"] = round(LIGHT_K * _st["dist"] * _st["dist"], 1)
                except Exception as e:
                    S["errors"].append("light %s: %s" % (tag, str(e)[:120]))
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
            png = "%s/w264_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f err=%.2fcm/%.2fdeg" % (tag, blend, rec.get("loc_err_cm", -1),
                                                        rec.get("yaw_err_deg", -1)))
            _st["step"] = "await"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "await":
            # Hold this pose until the capture is on disk. The screenshot renders and writes on its
            # own schedule; advancing on a frame count is what produced three subject-free frames in
            # w261 while the readback reported loc_err_cm 0.0 for all four.
            _st["n"] += 1
            pend = _st["rec"].get("png")
            ok = False
            if pend and os.path.exists(pend):
                try:
                    ok = os.path.getsize(pend) > 10000
                except Exception:
                    ok = False
            if ok or _st["n"] > 600:
                _st["rec"]["await_frames"] = _st["n"]
                _st["rec"]["landed"] = bool(ok)
                if not ok:
                    S["errors"].append("shot %s never landed" % _st["rec"].get("tag"))
                _st["step"] = "gap"
                _st["n"] = 0
                save()
                return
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
