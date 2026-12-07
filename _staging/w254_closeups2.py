"""w254_closeups2.py -- close-ups from a camera THIS SCRIPT OWNS, aimed from measured bounds.

WHAT WENT WRONG IN w253, MEASURED, AND WHY THAT INSTRUMENT IS ABANDONED.

w253 pitched the pawn camera and captured with take_high_res_screenshot. The camera obeyed: 11 of
12 shots recorded the requested pitch to +/-0.00 deg, and the frames show the pitched view (the
pitch -53 deg frame really is ground, the pitch 0 frame really is the carousel). The subject obeyed
too: `loc_err_cm` was 0.00 in every case, read from the actor in the same tick as the capture.

And yet every frame between 110 and 150 cm is EMPTY, while 330 cm contains him. Measured, not
guessed:

    frame                     centre-band px >150 luma
    w228_b_front  (CONTROL)              6855  2.003%
    w253_shoulders                        163  0.048%   <- empty
    w253_shoulders34                      167  0.049%   <- empty
    w253_shoulders_side                   155  0.045%   <- empty
    w253_face34                           166  0.049%   <- empty
    w253_full    (330 cm)                1475  0.431%   <- subject present
    w253_feet                            7716  2.255%   <- this is the LIT GRAVEL, not the subject

The 330 cm control also proves the mesh is drawn where the actor is: its silhouette spans z 29..219
with the feet on the park floor, i.e. a 190 cm figure at the right place. So "the actor is somewhere
else" and "the camera did not move" are both refuted, and the remaining explanation is about the
player-camera route itself. That route has now failed twice (w227's camera that never rose, w253's
empty close range), so this script stops using it.

THE INSTRUMENT: a SceneCapture2D this script spawns and aims, as w100_probe.py and w74_capture.py
do, with `KismetRenderingLibrary.export_render_target` writing the PNG instead of the screenshot
queue. Nothing about the player camera, the pawn, control rotation or viewport size is involved.

THE FRAMING IS DERIVED FROM THE MESH, NOT ASSUMED. Each shot reads
`comp.get_actor_bounds(False)` and places the feature by fraction of the MEASURED box:

    head      = bounds.origin.z + 0.78 * bounds.box_extent.z
    shoulders = bounds.origin.z + 0.42 * bounds.box_extent.z
    feet      = bounds.origin.z - 0.88 * bounds.box_extent.z

so a wrong assumption about where the pelvis sits cannot silently point the lens at the ground --
which is exactly the failure being designed out. The camera is then placed `dist` along the azimuth
(0 = in front, the mesh faces -Y), aimed at that point, and both the requested and the actual
transform are recorded per shot.

EXPOSURE IS PINNED, because this project already has a receipt that single-frame captures are
unreadable when eye adaptation is allowed to run (CAPTURE_EXPOSURE_ARTIFACT.md): the capture
component gets a PostProcessSettings with auto_exposure_method = AEM_MANUAL. A movable point light
rides 40 cm above the lens, intensity scaled by (dist/330)^2 so every frame is exposed like the
accepted w228 ones, and each case records the value it used.

MATERIAL SLOT ABLATION, unchanged from w253 in intent: paint ONE slot with GN_Metal and see what
turns bronze. This is how "are the boots cloth?" and "is the shoulder ledge cloth?" get answered
without editing the asset -- PIE mutations are discarded and nothing is saved.

Writes _staging/w254_closeups2.json and _staging/w254_shots/w254_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/_staging/w254_shots"
REPORT = r"E:/GNight/_staging/w254_closeups2.json"

LIGHT_AT_330 = 12000.0
WAIT_FRAMES = 12
GAP_FRAMES = 6
RT_W, RT_H = 1600, 1200

METAL = "/Game/GN_Character/GN_Metal"

# (tag, az_deg, dist_cm, feature, fov, exposure_mult, slot_overrides)
#   feature: 'head' | 'shoulders' | 'feet' | 'mid'   -- resolved against measured bounds
#   az_deg : 0 = in front of the mesh (it faces -Y), 34 = three-quarter, 90 = profile
CASES = [
    ("full",          0.0, 340.0, "mid",       60.0, 1.0, {}),
    ("face",          0.0,  90.0, "head",      25.0, 3.0, {}),
    ("face34",       34.0,  90.0, "head",      25.0, 3.0, {}),
    ("face_side",    90.0,  90.0, "head",      25.0, 3.0, {}),
    ("shoulders",     0.0, 120.0, "shoulders", 40.0, 2.0, {}),
    ("shoulders34",  34.0, 120.0, "shoulders", 40.0, 2.0, {}),
    ("shoulders_side", 90.0, 120.0, "shoulders", 40.0, 2.0, {}),
    ("feet",          0.0, 110.0, "feet",      40.0, 2.0, {}),
    ("feet34",       34.0, 110.0, "feet",      40.0, 2.0, {}),
    ("abl2_shoulders", 0.0, 120.0, "shoulders", 40.0, 2.0, {2: METAL}),
    ("abl0_shoulders", 0.0, 120.0, "shoulders", 40.0, 2.0, {0: METAL}),
    ("abl2_feet",      0.0, 110.0, "feet",      40.0, 2.0, {2: METAL}),
    ("abl0_feet",      0.0, 110.0, "feet",      40.0, 2.0, {0: METAL}),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "cap": None, "rt": None, "light": None,
       "idx": 0, "step": "place", "pin": None, "target": None, "rec": None,
       "orig_mats": {}, "metal": None}


def L(m):
    unreal.log("[w254] " + str(m))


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
    try:
        _st["threat"].set_actor_location(loc, False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def make_camera():
    """A SceneCapture2D this script owns, so no player camera can ignore the framing."""
    if _st["cap"] is not None:
        return True
    try:
        w = _st["world"]
        try:
            cap = w.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0),
                                           unreal.Rotator(0.0, 0.0, 0.0))
        except Exception:
            cap = unreal.GameplayStatics.spawn_actor_from_class(
                w, unreal.SceneCapture2D, unreal.Vector(0, 0, 0), unreal.Rotator(0.0, 0.0, 0.0))
        if cap is None:
            S["errors"].append("SceneCapture2D spawn returned None")
            return False
        rt = unreal.KismetRenderingLibrary.create_render_target2d(
            w, RT_W, RT_H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
        if rt is None:
            S["errors"].append("create_render_target2d returned None")
            return False
        comp = cap.capture_component2d
        comp.set_editor_property("texture_target", rt)
        comp.set_editor_property("capture_every_frame", False)
        # PINNED EXPOSURE: single-frame eye adaptation is the documented reason dark captures read
        # as black (Research/CAPTURE_EXPOSURE_ARTIFACT.md). Manual exposure, recorded either way.
        # min == max forces a FIXED exposure (min>max would clamp, min==max is a single luminance).
        # With exposure pinned, frame brightness is linear in the light intensity, so one frame
        # calibrates the rest instead of every shot re-adapting from a cold history.
        try:
            pps = unreal.PostProcessSettings()
            pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
            pps.set_editor_property("auto_exposure_bias", 0.0)
            pps.set_editor_property("auto_exposure_min_brightness", 1.0)
            pps.set_editor_property("auto_exposure_max_brightness", 1.0)
            comp.set_editor_property("post_process_settings", pps)
            got = comp.get_editor_property("post_process_settings")
            S["exposure"] = {
                "method": str(got.get_editor_property("auto_exposure_method")),
                "bias": float(got.get_editor_property("auto_exposure_bias")),
                "min": float(got.get_editor_property("auto_exposure_min_brightness")),
                "max": float(got.get_editor_property("auto_exposure_max_brightness"))}
        except Exception as e:
            S["errors"].append("pinned exposure: " + str(e)[:200])
        _st["cap"] = cap
        _st["rt"] = rt
        S["capture_api"] = {"has_capture_scene": hasattr(comp, "capture_scene"),
                            "has_export": hasattr(unreal.KismetRenderingLibrary,
                                                  "export_render_target")}
        L("capture actor ready %s" % S["capture_api"])
        return True
    except Exception as e:
        import traceback
        S["errors"].append("make_camera: " + traceback.format_exc()[-300:])
        return False


def lens_light(dist, mult):
    try:
        if _st["light"] is None:
            l = _st["world"].spawn_actor_from_class(unreal.PointLight, unreal.Vector(0, 0, 0),
                                                    unreal.Rotator(0.0, 0.0, 0.0))
            if l is None:
                S["errors"].append("PointLight spawn returned None")
                return None
            _st["light"] = l
        c = _st["light"].point_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_attenuation_radius(max(1500.0, dist * 4.0))
        it = LIGHT_AT_330 * (dist / 330.0) ** 2 * mult
        c.set_intensity(it)
        cam = _st["cap"].get_actor_location()
        _st["light"].set_actor_location(unreal.Vector(cam.x, cam.y, cam.z + 40.0), False, False)
        return round(it, 1)
    except Exception as e:
        S["errors"].append("lens_light: " + str(e)[:150])
        return None


def bounds():
    try:
        b = _st["comp"].get_actor_bounds(False)
        return b[0], b[1] if isinstance(b, (list, tuple)) else (b.origin, b.box_extent)
    except Exception as e:
        S["errors"].append("bounds: " + str(e)[:150])
        return None, None


def feature_z(feature, origin, ext):
    return {"head": origin.z + 0.78 * ext.z,
            "shoulders": origin.z + 0.42 * ext.z,
            "feet": origin.z - 0.88 * ext.z,
            "mid": origin.z}[feature]


def aim(az_deg, dist, fz, cx, cy):
    az = math.radians(float(az_deg))
    # azimuth 0 puts the lens in FRONT of the mesh: the mesh faces -Y.
    cam = unreal.Vector(cx + math.sin(az) * dist, cy - math.cos(az) * dist, fz)
    d = unreal.Vector(cx - cam.x, cy - cam.y, fz - cam.z)
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    _st["cap"].set_actor_location(cam, False, False)
    _st["cap"].set_actor_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
    return cam, [round(pitch, 2), round(yaw, 2)]


def apply_slots(overrides):
    comp = _st["comp"]
    try:
        for i, m in _st["orig_mats"].items():
            comp.set_material(i, m)
    except Exception as e:
        S["errors"].append("restore materials: " + str(e)[:140])
    out = {}
    for i, path in overrides.items():
        try:
            mat = _st["metal"] if path == METAL else unreal.load_asset(path)
            comp.set_material(int(i), mat)
            got = comp.get_material(int(i))
            out[str(i)] = got.get_name() if got else None
        except Exception as e:
            S["errors"].append("slot %s: %s" % (i, str(e)[:140]))
    return out


def set_blend(w):
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        return float(_st["comp"].get_editor_property("cloth_blend_weight"))
    except Exception as e:
        S["errors"].append("blend: " + str(e)[:120])
        return None


def shoot(name):
    try:
        comp = _st["cap"].capture_component2d
        comp.capture_scene()
        ok = unreal.KismetRenderingLibrary.export_render_target(
            _st["world"], _st["rt"], OUT, "w254_" + name)
        if not ok:
            S["errors"].append("export_render_target said False: " + name)
            return False
        return True
    except Exception as e:
        S["errors"].append("shoot %s: %s" % (name, str(e)[:200]))
        return False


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
        if None in (_st["threat"], _st["comp"]):
            S["errors"].append("missing objects")
            _st["phase"] = "failed"
            save()
            return

        comp = _st["comp"]
        try:
            n = int(comp.get_num_materials())
            S["slots"] = {"count": n, "names": []}
            for i in range(n):
                m = comp.get_material(i)
                S["slots"]["names"].append(m.get_name() if m else None)
                _st["orig_mats"][i] = m
        except Exception as e:
            S["errors"].append("slots: " + str(e)[:140])
        try:
            _st["metal"] = unreal.load_asset(METAL)
        except Exception as e:
            S["errors"].append("load metal: " + str(e)[:140])

        _st["pin"] = threat.get_actor_location()
        rot = threat.get_actor_rotation()
        _st["target"] = (_st["pin"], unreal.Rotator(roll=0.0, pitch=0.0, yaw=rot.yaw))
        S["pin"] = v3(_st["pin"])
        S["pin_yaw"] = round(float(rot.yaw), 2)

        # The question w253 could not answer: where does the PLAYER camera think the mesh is?
        o, e = bounds()
        if o is not None:
            S["bounds"] = {"origin": v3(o), "extent": v3(e),
                           "actor_loc": v3(threat.get_actor_location()),
                           "comp_loc": v3(comp.get_component_location())}
            if _st["pc"] is not None:
                proj = {}
                for lbl, z in (("head", o.z + 0.78 * e.z), ("mid", o.z), ("feet", o.z - 0.88 * e.z)):
                    try:
                        pos = unreal.GameplayStatics.project_world_to_screen(
                            _st["pc"], unreal.Vector(o.x, o.y, z), True)
                        proj[lbl] = [round(pos.x, 1), round(pos.y, 1)]
                    except Exception as ex:
                        proj[lbl] = "err " + str(ex)[:90]
                S["player_cam_projection"] = proj
                S["player_cam"] = {"loc": v3(_st["cam"].get_camera_location()) if _st["cam"] else None}

        if not make_camera():
            _st["phase"] = "failed"
            save()
            return
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pin=%s bounds=%s slots=%s" % (S["pin"], S.get("bounds"), S["slots"]["names"]))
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
        tag, az, dist, feat, fov, mult, overrides = CASES[_st["idx"]]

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
            rec = {"tag": tag, "az": az, "dist": dist, "feature": feat, "fov": fov,
                   "frame": S["frame"], "blend_readback": set_blend(1.0),
                   "slots_painted": apply_slots(overrides)}
            o, e = bounds()
            if o is None:
                S["errors"].append("no bounds for " + tag)
                rec["bounds"] = None
            else:
                fz = feature_z(feat, o, e)
                rec["bounds"] = {"origin": v3(o), "extent": v3(e), "feature_z": round(fz, 2)}
                cam, rot = aim(az, dist, fz, o.x, o.y)
                rec["cam"] = v3(cam)
                rec["cam_rot"] = rot
                try:
                    _st["cap"].capture_component2d.set_editor_property("fov_angle", float(fov))
                    rec["fov_readback"] = float(
                        _st["cap"].capture_component2d.get_editor_property("fov_angle"))
                except Exception as ex:
                    S["errors"].append("fov: " + str(ex)[:120])
                rec["light_intensity"] = lens_light(dist, mult)
            _st["rec"] = rec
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
            rec["shot_ok"] = shoot(rec["tag"])
            S["shots"].append(rec)
            L("SHOT %s az=%.0f dist=%.0f f=%s fov=%.0f light=%s ok=%s" % (
                rec["tag"], rec["az"], rec["dist"], rec["feature"], rec["fov"],
                rec["light_intensity"], rec["shot_ok"]))
            _st["step"] = "gap"
            _st["n"] = 0
            save()
            return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 10:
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
    # NOTE: unreal.Paths has no make_directory in 5.8 -- the directory is created by the launcher.
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
