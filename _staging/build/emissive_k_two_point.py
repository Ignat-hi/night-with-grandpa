#!/usr/bin/env python
"""
emissive_k_two_point.py -- MEASURE the exposure gain K, do not inherit it.

WHY A SEPARATE DRIVER INSTEAD OF TWO RUNS OF THE GATE
----------------------------------------------------
The gate measures one luma series at whatever EyeEmissive the material holds.  To cross-check K at
a SECOND operating point -- which is what makes the number falsifiable, see
fit_exposure_gain_two_point()'s docstring -- the second series has to come from the SAME PIE
session.  The joint solve assumes ONE lumped K across the whole set; two editor launches would fold
two different auto-exposure histories into one constant and the tolerance would become a statement
about session-to-session drift instead of about 8-bit quantisation.

So this driver boots once, starts PIE once, and samples twice: first at the SHIPPED value, then at
the TARGET value applied IN MEMORY through the gate's verified setter.  It then writes a receipt
and STOPS.  It DOES NOT SAVE ANY ASSET.  The value is written to disk by a separate apply run and
then cold-verified from a fresh process.

This driver imports emissive_headroom_gate_v43 as a MODULE and reuses its measurement code
(sample_series, locate_eye, measure_patch, the tonemap, the setters, the fits).  There is exactly
one copy of the measurement, so this path and the gate's own receipt path cannot drift apart.

Usage
-----
  UnrealEditor-Cmd <uproject> -ExecutePythonScript "...emissive_k_two_point.py --out <json> [pi|target|all]"
"""

from __future__ import print_function

import json
import math
import os
import sys
import time

sys.path.insert(0, r"E:\GNight\_staging\build")

import unreal  # noqa: E402

import capture_eyes_gate_towerhome as H  # noqa: E402  the proven harness, unmodified

import emissive_headroom_gate_v43 as G  # noqa: E402  the gate: measurement, tonemap, setters, fits
import png_fastpath as F  # noqa: E402

OUT = os.path.join(r"E:\GNight\_staging\build", "emissive_k_two_point_result.json")
CKPT = OUT.replace(".json", "_checkpoint.json")
FAIL_JSON = OUT.replace(".json", "_failure.json")
WHICH = "all"
SAMPLES = G.N_SAMPLES
# A PAIR OF EYES IS LEVEL.  The largest tolerated levelness, as a fraction of the head box.  On the
# bench crop that fooled the earlier gates, find_eye_pair reported levelness 186.88 px on a 1200 px
# box = 15.6%, where a real eye pair on a 200 px box sits in the low single digits.
EYE_LEVEL_MAX_FRAC = 0.08
# ...and the located pair must also be BRIGHT.  find_eye_pair only guarantees 0.60*p98, which a pair
# of dim crescents satisfies; the eyes have to sit near the top of the box.
EYE_BRIGHT_MIN_FRAC = 0.85
CAM_DIST_CM = 190.0
# The ladder is searched in this order and every rung is gated by the FACE CHECK.  24 cm is what the
# gate hard-coded and it aims at the capsule centre, not the head; the rest climb toward a ~180 cm
# head on a ~100 cm capsule.  Which rung is used is recorded in the receipt.
AIM_HEIGHT_LADDER_CM = (55.0, 85.0, 115.0, 145.0, 175.0)
# This driver's head box, in px.  The gate's own HEAD_BOX is 200, which in an 862-px-tall frame at
# 190 cm covers only ~36 cm of subject -- small enough that a head a few cm high leaves it.
HEAD_BOX_PX = 420

# The two operating points.  The shipped value is read from the ASSET at runtime rather than
# assumed, so if the asset is not at 4.0 the receipt says so instead of quietly fitting the wrong E.
POINTS = [("shipped", None), ("target", G.TARGET_EYE_EMISSIVE)]


def parse_argv():
    global OUT, CKPT, WHICH, SAMPLES, FAIL_JSON
    argv = sys.argv
    i = 1
    while i < len(argv):
        t = argv[i]
        if t == "--out" and i + 1 < len(argv):
            OUT = argv[i + 1]
            CKPT = OUT.replace(".json", "_checkpoint.json")
            FAIL_JSON = OUT.replace(".json", "_failure.json")
            i += 2
            continue
        if t == "--samples" and i + 1 < len(argv):
            SAMPLES = int(argv[i + 1])
            i += 2
            continue
        if t in ("all", "pi", "target"):
            WHICH = t
            i += 1
            continue
        i += 1
    return {"out": OUT, "which": WHICH, "samples": SAMPLES}


def connect_mcp():
    """Same handshake the gate uses.  No MCP, no frame, no number."""
    H.MCP = H.McpClient()
    connected = False
    for attempt in range(1, H.MCP_REACH_ATTEMPTS + 1):
        try:
            t = H.MCP.connect_beg()
            sid = yield from H.wait_ticket(t)
            yield from H.wait_ticket(H.MCP.initialized_beg(sid))
            H.MCP.session_id = sid
            connected = True
            H.say("  MCP session %s... (attempt %d)" % (sid[:12], attempt))
            break
        except Exception as exc:
            H.say("  attempt %d: %s: %s" % (attempt, type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        raise RuntimeError("MCP never answered; no frame can be captured without it")


def make_reaim(threat, face_az, height_cm):
    """A `before_sample` hook that re-aims the camera at the antagonist's CURRENT position.

    ⛔ HE WALKS.  Measured: with the camera aimed once, samples 0-7 were clean and sample 8 came
    back with `frame p99 luma 0.00` -- the actor had patrolled out of frame and the head box was
    empty.  He is in state `Wander` and `GNThreat` is a patrolling AI, so this is not an edge case;
    it is the expected behaviour of the subject.  Re-aiming per sample is therefore part of the
    instrument, not a refinement of it.

    The aim is recomputed from the SAME arithmetic as the initial placement -- face azimuth + 180,
    a fixed stand-off and height -- so nothing here is a hand-tuned correction, and the per-sample
    actor location is recorded so the receipt can show how far he travelled during the window.
    """
    fdx = math.cos(math.radians(face_az))
    fdy = math.sin(math.radians(face_az))
    yaw = (float(face_az) + 180.0) % 360.0
    state = {"locs": [], "readback_failures": 0}

    def hook(i):
        try:
            loc = threat.get_actor_location()
            state["locs"].append([float(loc.x), float(loc.y), float(loc.z)])
        except Exception:
            state["readback_failures"] += 1
            return
        cam = {"location": {"x": loc.x + CAM_DIST_CM * fdx, "y": loc.y + CAM_DIST_CM * fdy,
                            "z": loc.z + height_cm},
               "rotation": {"pitch": 0.0, "yaw": yaw, "roll": 0.0}, "fov": 45.0}
        got, delta_cm, err = yield from H.set_camera(cam)
        if err:
            H.warn("sample %d: camera re-aim read-back failed: %s" % (i, err))
        # One tick so the renderer applies the new view before the capture is requested.  A capture
        # issued in the same tick as the camera move returns the PREVIOUS view, which would put the
        # measurement one sample behind the actor -- a lag that looks exactly like the eye
        # drifting, which is the effect under test.
        yield from H.wait_seconds(0.12, " re-aim settle")

    hook.state = state
    return hook


def settle_and_locate_head(w, threat, cam, where, head_box_px=None):
    """Settle exposure, PROVE the face is genuinely in the box, and return the head box.

    Re-run after every emissive change: the whole point of the settle is that auto-exposure has
    converged for the LIGHTING IT IS SEEING, and changing EyeEmissive changes that lighting.

    ⛔ "SUBJECT PRESENT" IS NOT ENOUGH, and this is the check that says so.  Two earlier gates
    accepted a frame that contained no face:
      * `assert_subject_present` asks whether the frame is non-black and reasonably bright.  The
        bench crop passed it -- it is a moonlit scene, not a black frame;
      * `find_eye_pair` returned TWO blobs from that same bench crop, because a bench has two bright
        compact things in it and neither is an eye.
    So "the frame is lit" and "two blobs were found" are both satisfied by the wrong subject, and a
    luma series taken there describes a bench.  A PAIR OF EYES has a shape property the bench does
    not: the two eyes are LEVEL.  `find_eye_pair` already measures that as `levelness_px`, so the
    gate here refuses a frame whose pair is not level, and says the AIM is the suspect -- which is
    what it was.

    The threshold is a fraction of the box, not an absolute, because the box is in pixels and the
    separation scales with it.
    """
    box = None
    why = []
    for attempt in range(4):
        # THREE-tuple: (png_bytes, mean_luma_series, error)
        blob, series, settle_err = yield from H.capture_settled(cam)
        if blob is None:
            raise RuntimeError("capture_settled returned no image on attempt %d (err=%s)"
                               % (attempt, settle_err))
        info = G.assert_subject_present(blob, (0, 0, 1, 1), "%s attempt %d" % (where, attempt))
        ww, hh = H.png_size(blob)
        cx, cy = ww // 2, hh // 2
        hb = int(head_box_px or HEAD_BOX_PX)
        box = (max(0, cx - hb // 2), max(0, cy - hb // 2), hb, hb)
        eyes = G.locate_eye(blob, box)
        meta = dict(G.LOCATE_META)
        lvl = meta.get("levelness_px")
        lvl_frac = (float(lvl) / float(box[3])) if lvl is not None else None
        level_ok = (lvl_frac is not None and lvl_frac <= EYE_LEVEL_MAX_FRAC)
        found = eyes is not None and len(eyes) >= 2

        # ---- THE BRIGHTNESS GATE.  "Level pair" is not "the eyes".
        #
        # `find_eye_pair` thresholds the box at 0.60 * p98, so ANY pair it returns is at least 60%
        # of the box's 98th percentile -- which a pair of dim crescents satisfies.  Measured: the
        # face verified with `frame_max = 252` in the same settle, yet every sample's `coreMax` came
        # back ~72, i.e. the 8x6 rect around the located point contained no bright pixel at all.  The
        # located pair was level and central enough but DIM: a marginal pair near the 60% threshold,
        # not the eye.  So the located rect's own peak is measured and required to sit near the TOP
        # of the box, not merely above 60% of it.  This is what turns "a pair was found" into "the
        # eyes were found", and it is the check whose absence let a 72-luma series be reported as a
        # 251-luma crest's neighbour.
        eye_peak = None
        if found:
            peaks = []
            for e in eyes[:2]:
                try:
                    r = G.eye_core_rect(blob, e)
                    peaks.append(float(G.measure_patch(blob, r)["coreMax"]))
                except Exception:
                    pass
            if peaks:
                eye_peak = max(peaks)
        p98 = meta.get("p98_255")
        bright_frac = (eye_peak / float(p98)) if (eye_peak is not None and p98) else None
        bright_ok = (bright_frac is not None and bright_frac >= EYE_BRIGHT_MIN_FRAC)

        H.say("  settle %s: %dx%d max=%.1f mean=%.2f box=%r eyes=%s level=%s(%s) "
              "eyePeak=%s p98=%s bright_frac=%s"
              % (where, ww, hh, info["frame_max"], info["frame_mean"], box,
                 (len(eyes) if eyes else 0), lvl, ("%.4f" % lvl_frac) if lvl_frac is not None
                 else "n/a", ("%.1f" % eye_peak) if eye_peak is not None else "n/a",
                 p98, ("%.4f" % bright_frac) if bright_frac is not None else "n/a"))
        try:
            F.write_magnified(blob, box[0], box[1], box[3], 6,
                              os.path.join(G.SHOTS, "head_x6_settle_%s.png" % where))
        except Exception as exc:
            H.warn("magnified head crop (%s) failed: %s" % (where, exc))
        if found and level_ok and bright_ok:
            H.say("  settle %s: EYES VERIFIED -- 2 level, peak %.1f = %.1f%% of the box p98"
                  % (where, eye_peak, 100 * bright_frac))
            return box, {"frame": info, "eyes": eyes, "locate": meta,
                         "levelness_frac": lvl_frac, "eye_peak": eye_peak,
                         "eye_peak_over_p98": bright_frac, "face_verified": True}
        why.append("attempt %d: eyes=%s levelness_frac=%s (need 2 eyes and <= %.2f) eye_peak=%s "
                   "bright_frac=%s (need >= %.2f of the box p98)"
                   % (attempt, (len(eyes) if eyes else 0),
                      ("%.4f" % lvl_frac) if lvl_frac is not None else "n/a", EYE_LEVEL_MAX_FRAC,
                      ("%.1f" % eye_peak) if eye_peak is not None else "n/a",
                      ("%.4f" % bright_frac) if bright_frac is not None else "n/a",
                      EYE_BRIGHT_MIN_FRAC))
        H.say("  settle %s: EYES NOT VERIFIED -- %s. The AIM or the LOCATOR is the suspect; look at "
              "head_x6_settle_%s.png." % (where, why[-1], where))
    raise RuntimeError("[%s] the antagonist's EYES were never verified in the head box: %s. A luma "
                       "series from here would describe whatever else is in frame, which is how a "
                       "bench once produced a PASS." % (where, " | ".join(why)))


def run():
    args = parse_argv()
    H.banner("EXPOSURE GAIN K -- TWO-POINT, MEASURED (not inherited)")
    st = G.selftest_tonemap()
    H.say("  tonemap control: %s -> %.9f  PASS" % (st["control"], st["got"]))
    H.say("  curve ceiling %.2f/255 ; L for a true 255 clip = %.5g"
          % (st["asymptote_8bit"], G.luma255_inverse(255.0)))
    H.say("  points: %s   samples each: %d" % (POINTS, args["samples"]))

    if not os.path.isdir(G.SHOTS):
        os.makedirs(G.SHOTS)

    H.require_editor()
    yield from connect_mcp()
    pie_entry = G.start_pie()

    aim_height_used = AIM_HEIGHT_LADDER_CM[0]
    result = {
        "schema": "emissive_k_two_point/1",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pie_entry_point": pie_entry,
        "level": G.LEVEL,
        "requested_points": args["which"],
        "samples_per_point": args["samples"],
        "tonemap": {"method": "ETonemappingMethod::Filmic (Engine/Private/Scene.cpp:440)",
                    "not_aces": True, "not_agx": True, "selftest": st},
        "breath": {"period_s": G.BREATH_PERIOD_S, "hz": 1.0 / G.BREATH_PERIOD_S,
                   "window": [G.WINDOW_LO, G.WINDOW_HI], "amplitude_model": "clamp-floored + full"},
        "why_not_inherited": (
            "The prior lane's K = 0.894627 is luma255_inverse(observed_crest)/(EyeEmissive*"
            "FlickerMax): a single-point inversion with zero degrees of freedom, so it reproduces "
            "whatever crest it was built from by construction and can never contradict the "
            "observation. It is NOT used here except as the planted value inside the offline "
            "self-test's synthetic control."),
        "points": [],
        "done": False,
    }

    threat = None
    w = None
    before = None

    try:
        # ---------------- the antagonist, in the PIE world ----------------
        found = None
        why = "never polled"
        for _ in range(240):
            w = G.game_world()
            if w is not None:
                found = G.find_threat(w)
                if found is not None:
                    break
                why = "no GNThreat actor in the PIE world yet"
            yield from H.wait_seconds(0.5, " waiting-for-threat")
        if found is None:
            raise RuntimeError("the antagonist never appeared in PIE: %s" % why)
        threat, mesh_name, mesh_path, rel_yaw, rel_yaw_source = found

        # ---- THE CLOCK.  PIE boots PAUSED at the main menu on this build; a stopped clock freezes
        # ---- the material's Time input and every luma below would be a dead LED for a reason that
        # ---- has nothing to do with emissive headroom.  Cleared, then READ BACK.
        clk = G.ensure_clock_running(w)
        result["clock"] = clk
        H.say("  clock: was_paused=%s unpaused=%s readback_paused=%s ok=%s -- %s"
              % (clk["was_paused"], clk["unpaused"], clk["readback_paused"], clk["ok"], clk["why"]))
        if not clk["ok"]:
            raise RuntimeError("the world clock could not be trusted: %s" % clk["why"])
        adv = yield from G.assert_clock_advancing(w, threat)
        result["clock_advancing"] = adv
        H.say("  clock advancing: %s (delta %s) -- %s"
              % (adv.get("advanced"), adv.get("delta"), adv.get("why", "the play position moved")))
        if not adv.get("ok"):
            raise RuntimeError("the game clock is not advancing: %s" % adv.get("why"))

        try:
            result["map_assert"] = {"pie_world_name": w.get_name()}
        except Exception:
            result["map_assert"] = {"pie_world_name": "unreadable"}
        H.say("  PIE world = %r (expect UEDPIE_0_%s)"
              % (result["map_assert"]["pie_world_name"], G.LEVEL))

        # --- THE MESH RECEIPT, read from the COMPONENT, before anything is believed.
        result["mesh"] = mesh_name
        result["mesh_path"] = mesh_path
        result["mesh_expected"] = G.MESH_EXPECT
        result["mesh_is_v43"] = (G.MESH_EXPECT_SUBSTR in (mesh_path or mesh_name))
        H.say("  threat=%s  RUNTIME mesh=%s  rel_yaw=%s"
              % (threat.get_name(), mesh_path, rel_yaw))
        if not result["mesh_is_v43"]:
            raise RuntimeError(
                "RUNTIME mesh is %r, not %s. PIE did not start, or the BeginPlay swap failed. EVERY "
                "number below would describe the wrong mesh, so this run refuses to emit a receipt."
                % (mesh_path, G.MESH_EXPECT))
        H.say("  mesh receipt OK: v43 is live (component read, not the Blueprint soft pointer)")

        face_az = G.derive_face_az(rel_yaw)
        result["rel_yaw"] = rel_yaw
        result["rel_yaw_source"] = rel_yaw_source
        result["face_azimuth_derived"] = face_az
        result["face_azimuth_target"] = G.FACE_AZ_TARGET
        if face_az is None:
            raise RuntimeError("could not read the threat's mesh rel_yaw; the face azimuth is "
                               "arithmetic on it and cannot be guessed")
        az_delta = abs((float(face_az) - G.FACE_AZ_TARGET + 180.0) % 360.0 - 180.0)
        result["face_azimuth_delta_deg"] = az_delta
        if az_delta > 1.0:
            raise RuntimeError("derived face azimuth %.2f disagrees with the aim %.1f by %.2f deg "
                               "-- refusing to aim at the back of a head"
                               % (face_az, G.FACE_AZ_TARGET, az_delta))
        H.say("  derived face azimuth = %s (delta %.2f deg)" % (face_az, az_delta))

        # ---- THE CAMERA IS PLACED BY ARITHMETIC ON THE MEASURED FACE AZIMUTH, not by a constant.
        #
        # ⛔ MEASURED, AND IT MATTERS MORE THAN ANY OTHER FIX IN THIS LANE.  The gate placed the
        # camera at `actor + (190, 0, 24)` with `yaw: 90.0`.  The measured face azimuth is A = 0 deg
        # (RIG_FACE_AZ 90 + rel_yaw -90), i.e. the antagonist FACES +X -- and the camera sits at +X
        # of him.  To see a face that looks along +X, from a camera standing on its +X side, the
        # camera has to look back along -X: yaw = A + 180.  Yaw 90 looks along +Y, i.e. NINETY
        # DEGREES AWAY from the subject.
        #
        # The consequence was not subtle and not a statistic: the settle crop
        # `head_x6_settle_shipped.png`, read with the `read` tool, shows a blue-grey diagonal mass
        # and a pale slatted slab with thin dark struts -- a bench or cot in moonlight -- and NO
        # face, NO eyes and NO hood.  `assert_subject_present` passed it, because that check only
        # asks whether the frame is not black; and `find_eye_pair` even returned two "blobs" from it,
        # because two bright compact things exist in the frame and neither is an eye.  Every luma
        # series sampled at this aim would have described the wrong subject, which is the exact
        # failure the gate's own header warns about (a black frame once produced an apparent
        # c1 = 0.431 PASS that was voided only by LOOKING at the PNG).
        loc = threat.get_actor_location()
        face_dir_x = math.cos(math.radians(face_az))
        face_dir_y = math.sin(math.radians(face_az))
        cam_yaw = (float(face_az) + 180.0) % 360.0

        def cam_at(actor_loc, height_off):
            return {"location": {"x": actor_loc.x + CAM_DIST_CM * face_dir_x,
                                "y": actor_loc.y + CAM_DIST_CM * face_dir_y,
                                "z": actor_loc.z + height_off},
                    "rotation": {"pitch": 0.0, "yaw": cam_yaw, "roll": 0.0}, "fov": 45.0}

        # ---- THE AIM HEIGHT IS SEARCHED, NOT GUESSED, AND SCORED ON WHERE THE EYES LAND.
        #
        # First attempt used a ladder and took the FIRST rung that verified a face.  That is not
        # good enough, and reading the crop says why: at the rung that verified (85 cm) the face
        # sits in the LOWER-LEFT of the head box, not centred, and the measured coreMax came back
        # ~72 where the shipped value is known to crest near 251.  "A face is present" is a weaker
        # condition than "the EYES are centred", and the second is the one the measurement needs --
        # `eye_core_rect` builds an 8x6 rect around the located point, so a point that lands on the
        # jaw or on the pale swept crest instead of on an eye produces a plausible-looking bright
        # series about the wrong pixels.
        #
        # So every rung is scored by how close the located eye pair's centroid lands to the CENTRE
        # of the box, and the best-scoring verified rung is the one used.  This is a measurement
        # with the outcome recorded, not a constant that happens to work tonight.
        tried = []
        box = None
        sinfo = None
        cam = None
        for h_off in AIM_HEIGHT_LADDER_CM:
            cand = cam_at(loc, h_off)
            got, delta_cm, err = yield from H.set_camera(cand)
            if err:
                tried.append({"height_cm": h_off, "ok": False, "why": "camera read-back: %s" % err})
                continue
            try:
                box_i, sinfo_i = yield from settle_and_locate_head(w, threat, cand,
                                                                    "h%d" % h_off, HEAD_BOX_PX)
            except RuntimeError as exc:
                tried.append({"height_cm": h_off, "ok": False, "why": str(exc)[:200]})
                continue
            eyes = (sinfo_i.get("eyes") or [])
            cx = box_i[0] + box_i[2] / 2.0
            cy = box_i[1] + box_i[3] / 2.0
            if len(eyes) >= 2:
                mx = sum(e[0] for e in eyes) / len(eyes)
                my = sum(e[1] for e in eyes) / len(eyes)
                off_px = ((mx - cx) ** 2 + (my - cy) ** 2) ** 0.5
            else:
                off_px = 1e9
            off_frac = off_px / float(box_i[2])
            rec_i = {"height_cm": h_off, "ok": True,
                     "levelness_frac": sinfo_i.get("levelness_frac"),
                     "eyes_found": len(eyes),
                     "eye_offset_px": round(off_px, 1),
                     "eye_offset_frac": round(off_frac, 4),
                     "frame_max": (sinfo_i.get("frame") or {}).get("frame_max")}
            tried.append(rec_i)
            H.say("  aim %3d cm: verified, eyes=%d, offset from box centre %.1f px (%.2f%%), "
                  "levelness %.2f%%"
                  % (h_off, len(eyes), off_px, 100 * off_frac,
                     100 * (sinfo_i.get("levelness_frac") or 0)))

        good = [t for t in tried if t.get("ok")]
        if not good:
            raise RuntimeError("no aim height produced a verified face: %s"
                               % json.dumps(tried)[:700])
        best = min(good, key=lambda t: t.get("eye_offset_frac", 1e9))
        H.say("  aim height CHOSEN: %.0f cm (eyes %.2f%% from the box centre)"
              % (best["height_cm"], 100 * best["eye_offset_frac"]))
        aim_height_used = best["height_cm"]
        cam = cam_at(loc, aim_height_used)
        got, delta_cm, err = yield from H.set_camera(cam)
        if err:
            raise RuntimeError("re-aiming at the chosen height failed: %s" % err)
        box, sinfo = yield from settle_and_locate_head(w, threat, cam, "chosen", HEAD_BOX_PX)
        result["camera"] = {"aim": "face azimuth + 180, stand-off %g cm, height SEARCHED and SCORED "
                                   "on how centred the located eye pair is"
                                     % CAM_DIST_CM,
                            "face_azimuth": face_az, "dist_cm": CAM_DIST_CM,
                            "yaw": cam_yaw, "height_ladder_cm": list(AIM_HEIGHT_LADDER_CM),
                            "height_used_cm": aim_height_used, "height_tried": tried,
                            "head_box": list(box) if box else None,
                            "why": ("yaw = face_azimuth + 180 so the camera looks back ALONG the "
                                    "face direction. The previous constant yaw=90 looked 90 deg "
                                    "away and the settle crop showed a bench, not a face.")}
        H.say("  camera: face_az=%.3f dist=%g height=%g yaw %.1f  box=%r"
              % (face_az, CAM_DIST_CM, aim_height_used, cam_yaw, box))

        # --- AA NEUTRALISED AND READ BACK
        before = H.read_cvars(H.CVARS_TO_READ)
        result["cvars_before"] = before
        H.say("  cvars BEFORE: %r" % (before,))
        if H.cvar_int("r.AntiAliasingMethod") is not None:
            temporal, why_t = H.is_temporal(H.cvar_int("r.AntiAliasingMethod"))
            H.say("  r.AntiAliasingMethod=%s temporal=%s (%s)"
                  % (H.cvar_int("r.AntiAliasingMethod"), temporal, why_t))
        if H.cvar_string("r.DefaultFeature.AntiAliasing"):
            # TRUTHY, not `is not None`: an unknown cvar reads back as "", identical to an empty
            # one, so an `is not None` guard aborts every run.  Measured: int=0 str="".
            raise RuntimeError("r.DefaultFeature.AntiAliasing READS %r -- that cvar does not exist "
                               "on this build and pinning it is a silent no-op."
                               % H.cvar_string("r.DefaultFeature.AntiAliasing"))
        result["r_defaultfeature_antialiasing_absent"] = True
        # NOT `yield from`.  `H.apply_neutral` is an ORDINARY function that returns a list (it
        # contains no yield), so `yield from` on it is legal Python that yields each result dict to
        # the tick pump AND assigns None -- and the next line then raised
        # "TypeError: 'NoneType' object is not iterable" inside report_neutral.  A `yield from` on
        # a non-generator is the same species as the silent no-op: it runs, it looks right in the
        # source, and the value lands as None.
        neutral = H.apply_neutral(w, apply=True, ctx_actor=threat)
        if not neutral:
            raise RuntimeError("apply_neutral returned nothing -- the AA set never ran, so every "
                               "frame below would still be a temporal reconstruction")
        H.report_neutral(neutral, "emissive K two-point")
        result["aa_neutralised"] = neutral
        if not all(r.get("ok") for r in neutral):
            raise RuntimeError("AA neutralisation did not take for every cvar -- the frames would "
                               "be temporal reconstructions and any drift is the instrument")
        result["aa_after"] = H.read_cvars(H.CVARS_TO_READ)
        H.say("  cvars AFTER : %r" % (result["aa_after"],))

        # ================= THE TWO OPERATING POINTS, ONE PIE SESSION =================
        n = args["samples"]
        for name, want_E in POINTS:
            if args["which"] != "all" and args["which"] != name:
                continue

            # ---- set the emissive value, or establish it if no value is requested
            if want_E is None:
                # THE SHIPPED POINT CANNOT BE READ FROM THE EDITOR ON THIS BUILD, and saying so is
                # the whole point of this branch.  Three independent routes all come up empty:
                #   * `UMaterial::Expressions` is PROTECTED ("Property 'Expressions' ... is
                #     protected and cannot be read"), so the parent scalar is unreachable;
                #   * `MaterialEditingLibrary` has no parent scalar setter/getter at all;
                #   * the instance getter returns None for the live face MID, because that MID
                #     carries no local override and simply inherits 4.0 -- so the EFFECTIVE value is
                #     4.0 and there is no Python route to it.
                # So the shipped value is read from the PACKAGE, gated on the three-parameter control
                # (4.00 / 0.55 / 1.45 all exact and distinct), which also excludes the one-parameter
                # shift the brief warns about.  The read-back and the source are both recorded.
                vb = G.read_eye_emissive_runtime(w)
                pkg = G.read_face_scalars_from_package()
                result["shipped_package_read"] = pkg
                H.say("  [%s] editor routes: parent_nodes=%s mids=%s -- the effective value is "
                      "inherited and UNREADABLE from Python"
                      % (name, vb.get("parent_nodes"),
                         [e.get("value") for e in vb.get("mids", [])]))
                H.say("  [%s] package read: EyeEmissive=%s control_ok=%s -- %s"
                      % (name, pkg.get("value"), pkg.get("control_ok"), pkg.get("why")))
                if not pkg.get("control_ok"):
                    raise RuntimeError("[%s] the shipped EyeEmissive could not be established: %s"
                                       % (name, pkg.get("why")))
                E = float(pkg["value"])
                setter = {"written": False, "value": E, "read_back": vb,
                          "package_read": pkg,
                          "value_source": "GN_Face.uasset bytes at tag 0x0049D1+25, gated on the "
                                          "three-parameter control; the editor cannot report it"}
            else:
                setter = G.set_eye_emissive_runtime(w, float(want_E), apply_to_parent=True)
                H.say("  [%s] SET EyeEmissive -> %.6g : %d MID(s), parent nodes %d, ok=%s"
                      % (name, float(want_E), setter.get("mid_count", 0),
                         setter.get("parent_node_count", 0), setter.get("ok")))
                for e in (setter.get("mids") or [])[:6]:
                    H.say("       MID %s[%d] (%s) readback=%s ok=%s"
                          % (e.get("actor"), e.get("slot"), e.get("component"),
                             e.get("readback"), e.get("ok")))
                if not setter.get("ok"):
                    raise RuntimeError("[%s] the emissive setter did not verify: %s"
                                       % (name, setter.get("why")))
                vb = G.read_eye_emissive_runtime(w)
                if not vb.get("agree"):
                    raise RuntimeError("[%s] post-apply read-back disagrees: parent %s vs mids %s"
                                       % (name, vb.get("parent_nodes"),
                                          [e.get("value") for e in vb.get("mids", [])]))
                E = float(want_E)
                H.say("  [%s] READ BACK parent=%s mids=%s agree=%s"
                      % (name, vb.get("parent_nodes"),
                         [e.get("value") for e in vb.get("mids", [])], vb.get("agree")))
            setter["value_fitted"] = E

            # ---- settle for THIS lighting, then sample
            head_box, sinfo = yield from settle_and_locate_head(w, threat, cam, name)

            def _ck(rows_, _n=name, _E=E, _setter=setter, _sinfo=sinfo):
                for pp in result["points"]:
                    if pp["name"] == _n:
                        pp["samples"] = rows_
                result["checkpoint_point"] = _n
                result["checkpoint_E"] = _E
                G.write_json(CKPT, result)

            rows, fixed_rows, cap_times = yield from G.sample_series(
                n, head_box, on_progress=_ck, before_sample=make_reaim(threat, face_az, aim_height_used))

            series = [r["bright_mean"] for r in rows]
            cores = [r["coreMax"] for r in rows]
            clipped = [r["clipped_px"] for r in rows]
            st_bright = G.stats_of(series)
            st_core = G.stats_of(cores)
            span_s = sum(cap_times)
            cycles = span_s / G.BREATH_PERIOD_S
            live, live_why = G.is_live(series, min_ratio=G.LIVE_MIN_RATIO)
            c1 = G.c1_of(st_bright)
            c4 = G.c4_of(st_bright)
            v1, r1 = G.verdict_c1(c1, live=live, live_why=live_why)
            v4, r4 = G.verdict_c4(c4, live=live, live_why=live_why)
            all_flat = all(r["flat_ok"] for r in rows)

            point = {
                "name": name, "E": E, "setter": setter,
                "samples": rows, "fixed_rect_series": fixed_rows,
                "bright_series": series, "coreMax_series": cores, "clipped_px_series": clipped,
                "t_rel": [r["t_rel"] for r in rows],
                "eye_xy_series": [r["eye_xy"] for r in rows],
                "all_patches_flat": all_flat,
                "liveness": {"live": live, "why": live_why, "rel_range": st_bright.get("rel_range"),
                             "min_ratio_required": G.LIVE_MIN_RATIO},
                "criterion_1": {"value": c1, "band": list(G.C1_BAND), "target": G.C1_TARGET,
                                "verdict": v1 if all_flat else "INVALID", "why": r1 if all_flat
                                else "patch was not spatially flat on %d/%d samples"
                                % (sum(1 for r in rows if not r["flat_ok"]), n)},
                "criterion_4": {"value": c4, "ceiling": G.C4_MAX,
                                "verdict": v4 if all_flat else "INVALID", "why": r4},
                "crest_coreMax": st_core.get("max"), "crest_bright_mean": st_bright.get("max"),
                "crest_below_ceiling": (st_core.get("max") is not None
                                        and st_core["max"] < G.CREST_CEILING),
                "crest_ceiling": G.CREST_CEILING,
                "any_sample_coreMax_at_or_above_ceiling":
                    [r["sample"] for r in rows if r["coreMax"] >= G.CREST_CEILING],
                "any_sample_clipped": [r["sample"] for r in rows if r["clipped_px"] > 0],
                "instrument": {
                    "capture_mean_s": sum(cap_times) / len(cap_times) if cap_times else None,
                    "sample_interval_s": span_s / max(1, n - 1), "span_s": span_s,
                    "breath_cycles_covered": cycles, "min_cycles_required": G.MIN_CYCLES,
                    "cycles_ok": cycles >= G.MIN_CYCLES,
                    "samples_per_cycle": (n / cycles) if cycles > 0 else None,
                    "period_estimate_marginal": ((n / cycles) < 6.0) if cycles > 0 else None,
                },
                "single_point_K": G.fit_exposure_gain(series, [r["t_rel"] for r in rows], E),
                "settle_info": sinfo,
            }
            result["points"].append(point)

            H.say("  [%s] E=%.6g  liveness=%s  c1=%.4f %s  c4=%.4f %s" % (name, E,
                  "LIVE" if live else "NOT LIVE", c1, v1, c4, v4))
            H.say("  [%s] crest coreMax=%.2f bright_mean=%.2f ceiling=%.0f -> %s"
                  % (name, st_core.get("max", -1), st_bright.get("max", -1), G.CREST_CEILING,
                     "OK" if point["crest_below_ceiling"] else "CLIPS"))
            H.say("  [%s] coreMax per sample : %s" % (name, ["%.1f" % c for c in cores]))
            H.say("  [%s] clipped_px per sample: %s" % (name, clipped))
            H.say("  [%s] single-point K=%.6f  tol %.6f..%.6f (rel %.5f, luma span %.2f)"
                  % (name, point["single_point_K"].get("K") or -1,
                     point["single_point_K"].get("K_tol_low") or -1,
                     point["single_point_K"].get("K_tol_high") or -1,
                     point["single_point_K"].get("K_tol_relative") or -1,
                     point["single_point_K"].get("observed_luma_span") or -1))
            G.write_json(OUT, result)

        # ================= THE JOINT SOLVE =================
        fit_points = [{"E": p["E"], "d": p["bright_series"], "t": p["t_rel"]}
                      for p in result["points"]]
        if len(fit_points) >= 2:
            joint = G.fit_exposure_gain_two_point(fit_points)
            result["two_point_K"] = joint
            H.say("  JOINT K = %s   tol %s .. %s (rel %s)"
                  % (joint.get("K"), joint.get("K_tol_low"), joint.get("K_tol_high"),
                     joint.get("K_tol_relative")))
            agr = joint.get("agreement") or {}
            H.say("  CROSS-CHECK %s : %s" % (agr.get("verdict"), agr.get("why", "")))
            if joint.get("K"):
                sv = G.solve_target_band(joint["K"])
                result["solved_target_at_joint_K"] = sv
                if sv:
                    H.say("  at the JOINT K, the robust band is %.3f..%.3f with centre %.3f"
                          % (sv["band_lo"], sv["band_hi"], sv["EyeEmissive"]))
            # the number to actually quote: the SINGLE point at the target value
            tgt = [p for p in result["points"] if p["name"] == "target"]
            if tgt and tgt[0]["single_point_K"].get("K"):
                kq = tgt[0]["single_point_K"]
                result["K_to_quote"] = {
                    "K": kq["K"], "source": "single point at EyeEmissive=%s (best conditioned)"
                                    % tgt[0]["E"],
                    "K_tol_low": kq["K_tol_low"], "K_tol_high": kq["K_tol_high"],
                    "K_tol_relative": kq["K_tol_relative"],
                    "observed_luma_span": kq["observed_luma_span"],
                    "fit_amplitude": kq.get("fit_amplitude"),
                    "fit_phase_deg": kq.get("fit_phase_deg"),
                    "n_samples": kq.get("n_samples"),
                    "why_not_the_joint": (
                        "Measured on a planted K: single at 4.0 -> rel 0.190, single at 0.575 -> "
                        "rel 0.040, joint -> rel 0.187. The joint interval is dominated by the "
                        "shoulder point, so it is the WORST of the three, not the best. The joint "
                        "is reported as a cross-check, not as the precision figure."),
                }
                sv2 = G.solve_target_band(kq["K"])
                result["solved_target_at_quoted_K"] = sv2
                H.say("  K TO QUOTE = %.6f  (rel tol %.5f, from %d samples at E=%s)"
                      % (kq["K"], kq["K_tol_relative"] or -1, kq.get("n_samples") or 0, tgt[0]["E"]))
                if sv2:
                    H.say("  at the QUOTED K the robust band is %.3f..%.3f, centre %.3f, "
                          "predicted crest %.2f..%.2f"
                          % (sv2["band_lo"], sv2["band_hi"], sv2["EyeEmissive"],
                             sv2["predicted_crest_clamp_floored"],
                             sv2["predicted_crest_full_window"]))
        else:
            result["two_point_K"] = {"K": None,
                                     "why": "only %d point(s) sampled (%s); the two-point solve "
                                            "needs 2" % (len(fit_points), args["which"])}
            H.warn(result["two_point_K"]["why"])

        result["done"] = True
        G.write_json(OUT, result)
        H.banner("RESULT -- K MEASURED, NOT INHERITED")
        for p in result["points"]:
            H.say("  %-8s E=%-8.4f crest coreMax %-7.2f  c1 %.4f %-7s c4 %.4f %-7s  K %.6f (rel %.5f)"
                  % (p["name"], p["E"], p["crest_coreMax"] or -1,
                     p["criterion_1"]["value"] if p["criterion_1"]["value"] is not None else -1,
                     p["criterion_1"]["verdict"], p["criterion_4"]["value"]
                     if p["criterion_4"]["value"] is not None else -1,
                     p["criterion_4"]["verdict"], p["single_point_K"].get("K") or -1,
                     p["single_point_K"].get("K_tol_relative") or -1))
        if result.get("K_to_quote"):
            H.say("  K TO QUOTE: %s = %s  tol %s..%s"
                  % (result["K_to_quote"]["source"], result["K_to_quote"]["K"],
                     result["K_to_quote"]["K_tol_low"], result["K_to_quote"]["K_tol_high"]))
        agr = (result.get("two_point_K") or {}).get("agreement") or {}
        H.say("  cross-check: %s (%s)" % (agr.get("verdict"), agr.get("why", "")))
        H.say("  receipt: %s" % OUT)
    finally:
        # WHY QUIT HERE.  `H.drive`'s _shutdown deliberately "leaves the editor alone. The caller
        # kills it", so on an exception the tick pump never finishes and the editor sits there until
        # the launcher's timeout.  That cost 40 minutes per failed attempt, five times over, and it
        # looks exactly like a slow machine.  A failure is recorded in the receipt and the editor is
        # asked to leave, so a broken run costs about two minutes and says WHY.
        result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        result["failed"] = result.get("failed")
        try:
            if threat is not None and before is not None:
                H.restore_cvars(w, before, ctx_actor=threat)
                H.say("  cvars restored")
        except Exception as exc:
            H.warn("cvar restore raised %s: %s" % (type(exc).__name__, exc))
        try:
            G.stop_pie()
        except Exception as exc:
            H.warn("stop_pie raised %s: %s" % (type(exc).__name__, exc))
        try:
            G.write_json(OUT, result)
            H.say("  receipt written (done=%s failed=%s)" % (result.get("done"),
                                                              (result.get("failed") or "")[:90]))
        except Exception:
            pass
        if not result.get("done"):
            try:
                unreal.SystemLibrary.quit_editor()
            except Exception:
                pass


def main():
    # A failure has to REACH the receipt.  `H.drive` only prints it, and the launcher polls the
    # receipt, so without this the reason for a run lives in the log while the launcher waits out
    # its whole timeout on a run that already failed.
    try:
        yield from run()
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        H.say("  FAILED: %s: %s" % (type(exc).__name__, exc))
        try:
            with open(FAIL_JSON, "w") as fh:
                json.dump({"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                           "traceback": tb[-4000:], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                        time.gmtime())},
                          fh, indent=1, sort_keys=True)
            H.say("  failure receipt -> %s" % FAIL_JSON)
        except Exception as exc2:
            H.say("  (could not write the failure receipt: %s)" % exc2)
        raise


if __name__ == "__main__":
    H.drive(main(), tag="emissive_k_two_point")
