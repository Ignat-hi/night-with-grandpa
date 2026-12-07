"""w253_closeups.py -- close-ups of the three unresolved artefacts, plus a MATERIAL SLOT ABLATION.

WHY THIS EXISTS, AND WHY THE OLD FRAMES COULD NOT ANSWER IT.

The w228/w247 frames are 1526x862 with the subject placed 330 cm away, so the whole 190 cm figure
is about 600 px tall. The head is then ~60 px and the boots ~30 px. Everything said about the face,
the feet and the shoulder band in the last two passes was read off a 4-5x LANCZOS upscale of those
60 px, which is why the verdicts kept changing.

MEASURED BEFORE WRITING THIS, AND IT RETRACTED ONE OF MY OWN CLAIMS:

    w228_b_front  cape body   clip(all channels >=250)  0.0%   lum>=230  0.0%   mean 67.9  p99 181.7
    w247_z1b      cape body   clip 0.0%   mean 67.0   p99 183.7   (blend 1)
    w247_z0       cape body   clip 0.0%   mean 67.7   p99 181.3   (blend 0)

There is NO clipping. The cape is a mid-grey whose bright side sits near 180, and the reason it
*read* as white plastic is local contrast against the dark lining plus the upscale. The material is
also a real PBR material, not a flat colour -- GN_Cloth references T_GNCloth_BaseColor_Dark,
T_GNCloth_Normal (3.2 MB) and T_GNCloth_ORM (3.4 MB). So "flat white material" is refuted by file
inspection as well as by pixels. Any further material verdict needs pixels that are not 60 px tall.

THE TWO INSTRUMENTS.

1. A PITCHED PAWN CAMERA. `pc.set_control_rotation()` is the route the w101-w106 camera passes used
   (54 call sites), and `take_high_res_screenshot()` is what w228/w247 proved writes these PNGs.
   The camera POSITION is not moved: w228's own header records that moving the pawn is undone in z
   by the movement component. Pitch is the only lever, and the camera height is a measured 159.28 cm,
   so each case computes its own pitch from the feature height it wants at frame centre:

       pitch = degrees(atan2(feature_z - 159.28, dist))

2. A LIGHT THAT SCALES WITH DISTANCE. The pawn spot is at the camera, so illuminance follows
   inverse-square: the same 12000 intensity that exposes the figure correctly at 330 cm would be
   9x too hot at 110 cm. Each case therefore sets intensity = LIGHT_AT_330 * (dist/330)^2, which
   keeps the *exposure* comparable and makes these frames readable against the accepted w228 ones.

THE ABLATION, which is the part that answers questions pixels alone cannot.

The character has exactly three materials -- GN_Face (a photo), GN_Metal, GN_Cloth -- so every
triangle on him belongs to one of them. Painting ONE slot with GN_Metal and photographing the same
framing identifies what that slot contains by what turns bronze:

    slot 2 (cloth) <- GN_Metal   cape turns bronze -> slot 2 is the cape. If the BOOTS turn too,
                                 the boots are in the cloth slot, which is a real defect.
    slot 0 (face)  <- GN_Metal   face card turns bronze -> slot 0 is the face card.
                                 If the shoulder ledge turns, the ledge is that slot.

PIE only: `set_material` here mutates the live component and nothing is saved, so the asset on disk
is untouched. Each case restores the boot-time materials before it runs.

SELF-CHECKS, because w227's failure was that the camera silently never rose and three cases recorded
the same transform:

  * the REQUESTED and the ACTUAL camera rotation are both recorded per shot, with the pitch error;
  * `project_world_to_screen` is asked where the head (z 170) and the feet (z 5) land in the frame,
    so "is the feature actually in this picture" is data, not an assumption;
  * the subject's requested and actual placement and yaw are recorded, as in w228.

Writes _staging/w253_closeups.json and Saved/shots/w253_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w253_closeups.json"

CAM_Z = 159.28         # measured from w228_cape.json scene.cam_loc[2]
LIGHT_AT_330 = 12000.0  # w228's value at 330 cm; scaled by (dist/330)^2 per case
WAIT_FRAMES = 14
GAP_FRAMES = 8

METAL = "/Game/GN_Character/GN_Metal"

# (tag, dist_cm, side, feature_z_cm_aimed_at, blend, slot_overrides)
#   side   : 0 front, 34 three-quarter, 90 profile
#   feature_z: the height that must land at frame centre
CASES = [
    # control, identical framing to the accepted w228_b_front
    ("full",       330.0, 0.0,  CAM_Z,  1.0, {}),
    # the face card, at 3x the linear resolution of the w228 frames
    ("face",       110.0, 0.0,  171.0,  1.0, {}),
    ("face34",     110.0, 34.0, 171.0,  1.0, {}),
    # the shoulder band / collar ledge, in three views
    ("shoulders",  150.0, 0.0,  143.0,  1.0, {}),
    ("shoulders34", 150.0, 34.0, 143.0, 1.0, {}),
    ("shoulders_side", 150.0, 90.0, 143.0, 1.0, {}),
    # the boots, looking down from the eye line
    ("feet",       110.0, 0.0,  12.0,   1.0, {}),
    ("feet34",     110.0, 34.0, 12.0,   1.0, {}),
    # --- ablation: what is in each material slot ---
    ("abl_slot2_metal_shoulders", 150.0, 0.0, 143.0, 1.0, {2: METAL}),
    ("abl_slot0_metal_shoulders", 150.0, 0.0, 143.0, 1.0, {0: METAL}),
    ("abl_slot2_metal_feet",      110.0, 0.0, 12.0,  1.0, {2: METAL}),
    ("abl_slot0_metal_feet",      110.0, 0.0, 12.0,  1.0, {0: METAL}),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "place", "pin": None,
       "target": None, "blend": None, "rec": None, "yaw0": None, "orig_mats": {},
       "metal": None}


def L(m):
    unreal.log("[w253] " + str(m))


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
    """Re-assert the subject's transform last in the tick, so the AI cannot rotate it away."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    try:
        _st["threat"].set_actor_location(loc, False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def set_pitch(pitch):
    """Pitch the pawn camera. The camera POSITION is never touched (w228: the movement component
    re-lands the pawn and the camera silently does not rise)."""
    try:
        _st["pc"].set_control_rotation(
            unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(_st["yaw0"])))
        return True
    except Exception as e:
        S["errors"].append("pitch %.1f: %s" % (pitch, str(e)[:140]))
        return False


def set_light(dist):
    try:
        lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
        if not lights:
            S["errors"].append("no spot light on the pawn")
            return None
        it = LIGHT_AT_330 * (dist / 330.0) ** 2
        lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
        lights[0].set_visibility(True)
        lights[0].set_attenuation_radius(8000.0)
        lights[0].set_inner_cone_angle(48.0)
        lights[0].set_outer_cone_angle(70.0)
        lights[0].set_intensity(it)
        return round(it, 1)
    except Exception as e:
        S["errors"].append("light: " + str(e)[:140])
        return None


def apply_slots(overrides):
    """Restore the boot-time materials, then paint the requested slots with metal."""
    comp = _st["comp"]
    try:
        for i, m in _st["orig_mats"].items():
            comp.set_material(i, m)
    except Exception as e:
        S["errors"].append("restore materials: " + str(e)[:140])
    if not overrides:
        return {}
    out = {}
    for i, path in overrides.items():
        try:
            mat = _st["metal"] if path == METAL else unreal.load_asset(path)
            comp.set_material(int(i), mat)
            got = comp.get_material(int(i))
            out[str(i)] = got.get_name() if got else None
        except Exception as e:
            S["errors"].append("slot %s -> %s: %s" % (i, path, str(e)[:140]))
    return out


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


def pitch_for(feature_z, dist):
    return math.degrees(math.atan2(float(feature_z) - CAM_Z, float(dist)))


def place(side, dist, pitch):
    cam = _st["cam"]
    cl = cam.get_camera_location()
    yaw = _st["yaw0"]
    hx = math.cos(math.radians(yaw))
    hy = math.sin(math.radians(yaw))
    base = _st["pin"]
    o = unreal.Vector(cl.x + hx * dist, cl.y + hy * dist, base.z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + float(side))
    _st["target"] = (o, rot)
    hold()
    return {"side": side, "dist": dist, "pitch_want": round(pitch, 2),
            "want": v3(o), "want_yaw": round(rot.yaw, 2),
            "cam": v3(cl), "cam_rot_before": [round(x, 2) for x in (
                cam.get_camera_rotation().pitch, cam.get_camera_rotation().yaw,
                cam.get_camera_rotation().roll)]}


def screen_of(z):
    """Where a point on the subject's vertical axis lands in the frame. Data, not trust."""
    try:
        loc = _st["threat"].get_actor_location()
        p = unreal.Vector(loc.x, loc.y, z)
        ok, pos = unreal.GameplayStatics.project_world_to_screen(_st["pc"], p, True)
        return {"ok": bool(ok), "x": round(pos.x, 1), "y": round(pos.y, 1)}
    except Exception as e:
        return {"err": str(e)[:120]}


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

        # what the character is actually made of, recorded before anything is painted
        comp = _st["comp"]
        try:
            n = int(comp.get_num_materials())
            S["slots"] = {"count": n, "names": []}
            for i in range(n):
                m = comp.get_material(i)
                S["slots"]["names"].append(m.get_name() if m else None)
                _st["orig_mats"][i] = m
            S["slots"]["base_color_refs"] = []
            for i in range(n):
                m = comp.get_material(i)
                if m:
                    try:
                        S["slots"]["base_color_refs"].append(
                            m.get_editor_property("base_color").__class__.__name__)
                    except Exception:
                        S["slots"]["base_color_refs"].append(None)
        except Exception as e:
            S["errors"].append("slots: " + str(e)[:140])

        try:
            _st["metal"] = unreal.load_asset(METAL)
            S["metal_asset"] = _st["metal"].get_name() if _st["metal"] else None
        except Exception as e:
            S["errors"].append("load metal: " + str(e)[:140])

        _st["yaw0"] = float(_st["cam"].get_camera_rotation().yaw)
        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["scene"] = {
            "cam_loc": v3(_st["cam"].get_camera_location()),
            "cam_rot": [round(x, 2) for x in (
                _st["cam"].get_camera_rotation().pitch, _st["cam"].get_camera_rotation().yaw,
                _st["cam"].get_camera_rotation().roll)],
            "pawn": v3(_st["pawn"].get_actor_location()),
            "cam_z": CAM_Z,
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pin=%s cam=%s yaw0=%.1f slots=%s" % (
            S["pin"], S["scene"]["cam_loc"], _st["yaw0"], S.get("slots", {}).get("names")))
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
        tag, dist, side, feature_z, blend, overrides = CASES[_st["idx"]]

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
            pitch = pitch_for(feature_z, dist)
            set_pitch(pitch)
            _st["rec"] = {"tag": tag, "side": side, "dist": dist, "blend": blend,
                          "feature_z": feature_z, "frame": S["frame"],
                          "light_intensity": set_light(dist),
                          "slots_painted": apply_slots(overrides)}
            _st["rec"]["place"] = place(side, dist, pitch)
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
            # Nothing moves in this tick: the frame captured is the one that has been on screen
            # for WAIT_FRAMES frames at this placement, this pitch and this blend.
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
                cr = _st["cam"].get_camera_rotation()
                rec["cam_actual"] = [round(cr.pitch, 2), round(cr.yaw, 2), round(cr.roll, 2)]
                rec["pitch_err_deg"] = round(cr.pitch - rec["place"]["pitch_want"], 2)
                rec["screen_head"] = screen_of(rec["feature_z"] + 27.0)
                rec["screen_feature"] = screen_of(rec["feature_z"])
                rec["screen_feet"] = screen_of(5.0)
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            png = "%s/w253_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            S["shots"].append(rec)
            L("SHOT %s dist=%.0f pitch=%.1f(actual %.1f) err=%.1fcm light=%s" % (
                tag, dist, rec["place"]["pitch_want"], rec.get("cam_actual", [0])[0],
                rec.get("loc_err_cm", -1), rec.get("light_intensity")))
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
            apply_slots({})
        except Exception:
            pass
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
