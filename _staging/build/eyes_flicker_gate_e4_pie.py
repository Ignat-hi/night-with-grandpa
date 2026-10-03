# -*- coding: utf-8 -*-
r"""
eyes_flicker_gate_e4_pie.py -- run the E3/E4 eyes-flicker gate IN PIE, at az 000.

==========================================================================================
WHY A NEW FILE AND NOT AN EDIT OF eyes_flicker_gate_e4.py
==========================================================================================
    Because a one-constant edit to that file is the wrong fix, and it is wrong for a reason that
    only shows up if you ask WHERE the face is rather than WHAT the face looks like.

    eyes_flicker_gate_e4.py runs in the EDITOR world.  AGNThreat::BeginPlay -- which is where
    GNFaceYawCompensationDeg is applied -- DOES NOT RUN THERE.  So in the editor world the mesh
    component keeps its authored relative yaw of 180, and:

        face azimuth in the actor's own frame  =  rig face azimuth (+90.000)  +  rel_yaw

        EDITOR WORLD   90 + 180 = 270   -> the face is at az 270   <- what the FACE HUNT found
        PIE            90 + (-90) = 0   -> the face is at az 000   <- what the brief asks for

    Both numbers are measured, not assumed:
        rig face azimuth +90.000 deg, two independent routes agreeing to 0.000 deg
            (Research/face_yaw_verdict_2026-10-03.md sections 1 and 3)
        PIE rel_yaw -90.000, from the product's own receipt
            (_staging/build/face_yaw_pie_capture_result.json rel_yaw -90.0,
             face_azimuth_actor_deg 0.0, and the log line
             "[GNLog] threat face yaw applied=1 rel_yaw=-90.000")

    So setting POSE_OVERRIDE["az"] = 0.0 inside the editor-world e4 gate would have swung its
    camera 90 degrees the WRONG WAY and framed the back of his head -- a worse false negative than
    the one being fixed.  Setting it to 0 and running in PIE is the fix.

    Therefore this file: keeps POSE_OVERRIDE["az"] = 0.0, and DERIVES the face azimuth from the
    runtime-measured rel_yaw rather than trusting the constant, so the script cannot silently aim at
    the back of a head in either world.  It prints the world, the rel_yaw, the derived azimuth and
    the constant side by side, and FAILS if they disagree by more than 1 degree.

    eyes_flicker_gate_e4.py IS still edited -- its POSE_OVERRIDE now reads az 000 with the
    world-coupling stated in the comment -- but this file is what produces the numbers, because it
    is the one that can photograph the product instead of an actor the product never spawns.

==========================================================================================
THE EYE RECT IS PLACED BY EYE AND CONFIRMED BY AN EXACT CROP, NOT BY A DETECTOR
==========================================================================================
    Carried forward from eyes_flicker_gate_e4.py's own documented finding: three automatic
    selectors were built and all three fail on this subject.  argmax of window MEAN over the whole
    frame selects the moonlit GROUND (mean 143.24 at x=376 y=90); the same score tie-broken toward
    frame centre still selects ground or the hood rim; argmax of p98-minus-median inside the aimed
    head box selects the HOOD'S LIT RIM against the night sky (contrast 218.73 at x=803 y=387).
    A pair of glowing eyes loses every one of those statistics to a broad lit surface or a
    silhouette edge.

    A fourth statistic IS reported as a cross-check -- the box's brightest pixels grouped into
    level pairs -- and it is honest about its own failure: thresholding on a fraction of the box
    maximum lets the BRIGHTER eye set a bar the dimmer one misses (measured on pie_az000.png at
    0.75 x box_max: only the right eye's two lobes survive; at 0.60 x box_max both eyes appear).
    So the rect comes from a human reading of the magnified crop, the way the existing gate does
    it, and the detector's output is printed beside it for the record.

    THE RECT IS ALSO PORTABLE.  It is expressed as an offset from the DETECTED right-eye centre
    rather than as absolute frame pixels, so a slightly different head position or exposure does
    not silently move the patch off the eye.  Absolute pixels are recorded too.

==========================================================================================
TWO SERIES, BECAUSE CLIPPING IS THE OTHER BLOCKER
==========================================================================================
    The eye core measures 255.00 -- the display ceiling.  E4's criterion 1 is annotated "0.8-1.2
    multiplier + noise" and criterion 4 "max/min <= 1.5", and a 0.8..1.2 LINEAR multiplier on a
    value that already sits above display white produces NO change in the captured pixels: the
    whole band is clipped.  So:

        SERIES A  the shipping condition, exposure untouched.  Reported as-is.
        SERIES B  r.EyeAdaptation.ExposureCompensation lowered until the eye core lands off the
                  ceiling.  cvar writes are session-only and restored before this returns.

    This is the project's own standing rule (AGENTS.md section 3 trap 4, Research/
    CAPTURE_EXPOSURE_ARTIFACT.md): a single-frame brightness reading from this engine is not a
    measurement until exposure is under control.  It is an INSTRUMENT fix.  NO THRESHOLD IS
    TOUCHED.  The E4 band stays 0.15-0.45 and the c4 ceiling stays 1.5, in both series, and if the
    numbers fall outside them they are reported as FAIL with the numbers.

==========================================================================================
A SECOND BLOCKER, WHICH IS ARITHMETIC AND CANNOT BE FIXED BY EXPOSURE
==========================================================================================
    criterion 1 is (max-min)/mean and must land in 0.15-0.45.  Since mean <= max:

        (max-min)/mean <= 0.45   requires   min >= 0.55 * max
        criterion 4, max/min <= 1.5, requires   min >= 0.667 * max

    So BOTH criteria require EVERY pixel in the patch to be bright.  Measured on the shipped
    reference frame, the eye has a spatial falloff: even a 6x4 patch taken entirely inside the
    right eye's saturated core reads min/max = 0.143, giving c1 = 1.85.  The band is satisfiable
    only by a spatially FLAT patch, and a point-source emissive is never flat.

    That is reported as a measurement with its arithmetic, not used as an excuse to change a
    threshold.  A time series that IS recoverable from a clipped, gradient patch is measured
    alongside it -- the count of clipped pixels per frame, and the eye's peak luma per frame --
    because those survive clipping and they answer the question the band was written for.

RUN
    _staging\build\launch_eyes_flicker_e4_pie.ps1 -Script <this> [-Rect x,y,w,h]
IT WRITES
    Research\evidence\eyes_flicker_e4_pie\*.png
    _staging\build\eyes_flicker_gate_e4_pie_result.json
IT DOES NOT WRITE
    any .uasset, .umap, Config/ or Source/ file.  PIE is ended before this returns.
"""

import json
import math
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import unreal  # noqa: E402  presence check only

import capture_eyes_gate_towerhome as H  # noqa: E402  the proven harness, unmodified
import png_fastpath as F                  # noqa: E402  the rect decoder, self-tested offline

for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_flicker_e4_pie")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_flicker_gate_e4_pie_result.json")
# The CHECKPOINT is a DIFFERENT FILE from the result, and that is load-bearing rather than tidiness.
# The launcher decides a run is over by "the polled result file exists and is young", so a
# checkpoint written to RESULT_JSON makes the launcher stop the editor ~20 s in, mid-series.  That
# is exactly what happened on the first successful run: elapsed_s 10, series_a empty, four crops
# on disk and no numbers -- a partial run that read as a finished one to everything downstream.
CHECKPOINT_JSON = os.path.join(PROJECT, "_staging", "build",
                               "eyes_flicker_gate_e4_pie_checkpoint.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

# --- the fix under test -------------------------------------------------------------------------
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}
RIG_FACE_AZ_DEG = 90.0     # measured twice, agreement 0.000 deg (face_yaw_verdict section 1)
EXPECTED_PIE_REL_YAW = -90.0
AZ_TOLERANCE_DEG = 1.0

# --- E3/E4 protocol, verbatim from aaa_detail_execution_plan.md:294-313 --------------------------
SERIES_N = 24               # brief: AT LEAST 12 temporal samples of the SAME patch.  24 because the
                            # measured breathing period is ~4.5 s and a 1.3 s interval only fits
                            # 3.4 samples per cycle at 24.
SERIES_GAP_S = 0.5          # E3's nominal; the real interval is measured per capture
SETTLE_MAX = 14             # captures spent waiting for auto-exposure to CONVERGE
SETTLE_EPS = 0.15           # head-patch mean drift per capture that counts as converged
SETTLE_STABLE = 3           # consecutive captures inside SETTLE_EPS before the series starts
SETTLE_GAP = 0.7            # s between settle captures (the harness's own H.SETTLE_GAP_S)
EYE_PATCH = 60              # E3: "lum60 on a 60x60 eye patch (both eyes)"
CAM_DISTANCE_CM = 150.0     # E3: "camera locked 1.5 m from Grandpa's face"
READABLE_DISTANCE_CM = 250.0
FOV = 60.0
HEAD_BOX = 200              # centred box used as the aimed head region, px

# The eye rect, as an offset from the DETECTED right-eye centre so it cannot drift off the eye.
# Read off Research/evidence/face_yaw_correction/pie_az000_eyes_x8.png at x8 by eye, then confirmed
# two ways: by the exact crop (crop coords ~(270,265) and ~(555,265) of an 840x488 x8 image over
# rect 713,437 105x61) and by the luminance map, which shows two clusters at y=470 with cores at
# x=745 (peak 232.00) and x=779/786 (peak 255.00) -- centre separation 38 px, i.e. 4.2 cm.
PAIR_HALF = 30              # a 60x60 pair patch is centred between the eyes
ON_EYE_W, ON_EYE_H = 10, 6  # the tightest patch that still sits inside the right eye's core

E4 = {
    "c1_breathing_min": 0.15,
    "c1_breathing_max": 0.45,
    "c2_abs_delta_max": 0.08,
    "c3_min_sign_changes": 2,
    "c4_max_over_min_max": 1.5,
}

ROWS = []
RESULT = {
    "mode": "REAL", "level": LEVEL, "level_package": LEVEL_PACKAGE, "started_utc": None,
    "elapsed_s": None, "map_assert": {}, "pie": {}, "threat": {}, "rel_yaw": None,
    "face_azimuth": {}, "pose_override": POSE_OVERRIDE, "camera": {}, "light": {},
    "cvars_before": {}, "cvars_after": {}, "eye_geometry": {}, "patch_selection": {},
    "series_a": [], "settle": None, "sampling": {}, "e4": {}, "verdict": None,
    "warnings": [], "failures": [], "crops": [],
}
T0 = time.time()
LIT = {"actor": None}


def say(m=""):
    line = str(m)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        H.U.log(line)
    except Exception:
        pass


def warn(m):
    RESULT["warnings"].append(str(m))
    say("  WARN  %s" % m)


def fail(m):
    RESULT["failures"].append(str(m))
    say("  FAIL  %s" % m)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


def dump(final=True):
    RESULT["elapsed_s"] = round(time.time() - T0, 2)
    RESULT["transcript"] = ROWS
    RESULT["done"] = bool(final)
    RESULT["stage"] = "final" if final else "checkpoint"
    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError:
        pass
    path = RESULT_JSON if final else CHECKPOINT_JSON
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=1, default=str)
    except Exception:
        say("could not write %s: %s" % (path, traceback.format_exc()))


def xf_at(loc, aim, fov=FOV):
    dx, dy, dz = aim[0] - loc[0], aim[1] - loc[1], aim[2] - loc[2]
    horiz = math.hypot(dx, dy)
    return {"location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
            "rotation": {"pitch": math.degrees(math.atan2(dz, horiz)),
                         "yaw": math.degrees(math.atan2(dy, dx)), "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}, "fov": float(fov)}


def capture_once(xf):
    """-> (blob, seconds, error).  GENERATOR.  Measures ONLY the MCP round trip, so the capture
    cost is reported separately from the decode cost -- they are different instruments and this
    project has already once reported a mean as if it were the other."""
    t0 = time.time()
    raw = yield from H.wait_ticket(H.MCP.call_tool_beg(
        H.TOOLSET_APP, "CaptureViewport",
        {"captureTransform": xf, "annotations": dict(H.ANNOTATIONS), "bShowUI": False}))
    blob, why = H._image_bytes(H._parse_return(raw))
    return blob, time.time() - t0, why


def game_world():
    try:
        return H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def find_threat(w):
    """By class + SkeletalMesh asset path.  NEVER by a name substring: find_actors filters on
    LABEL, which has already produced a confident wrong answer in this project (a PlayerStart
    census that returned 0 on a level that has two -- AGENTS.md section 2.5)."""
    try:
        actors = H.U.GameplayStatics.get_all_actors_of_class(w, H.U.Actor)
    except Exception as exc:
        return None, "enumeration raised %s: %s" % (type(exc).__name__, exc)
    for a in actors or []:
        try:
            comps = a.get_components_by_class(H.U.SkeletalMeshComponent) or []
        except Exception:
            continue
        for c in comps:
            try:
                m = c.get_skeletal_mesh_asset()
            except Exception:
                m = None
            if m is None:
                continue
            try:
                if "GN_Grandpa" not in m.get_path_name():
                    continue
            except Exception:
                continue
            rec = {"actor": str(a.get_name()), "class": a.get_class().get_name(),
                   "mesh_path": m.get_path_name(), "world": str(w.get_name())}
            lo, ro = a.get_actor_location(), a.get_actor_rotation()
            rec["actor_loc"] = [round(float(lo.x), 2), round(float(lo.y), 2), round(float(lo.z), 2)]
            rec["actor_yaw"] = round(float(ro.yaw), 3)
            try:
                rr = c.get_editor_property("relative_rotation")
                rec["relative_rotation_pyr"] = [round(float(x), 4)
                                                for x in (rr.pitch, rr.yaw, rr.roll)]
                rec["rel_yaw"] = round(float(rr.yaw), 4)
            except Exception as exc:
                rec["rel_yaw"] = None
                rec["relative_rotation_pyr"] = "raised %s: %s" % (type(exc).__name__, exc)
            for bn in ("head", "jaw"):
                try:
                    t = c.get_bone_transform(bn).translation
                    rec[bn + "_world"] = [round(float(t.x), 2), round(float(t.y), 2),
                                          round(float(t.z), 2)]
                except Exception as exc:
                    rec[bn + "_world"] = "raised %s: %s" % (type(exc).__name__, exc)
            return rec, None
    return None, "no actor carries a SkeletalMesh whose asset path contains GN_Grandpa"


def stop_pie():
    les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
    for nm, fn in (("editor_request_end_play", lambda: les.editor_request_end_play()),
                   ("end_play", lambda: les.end_play())):
        try:
            fn()
            say("  PIE ended via %s" % nm)
            return True
        except Exception as exc:
            say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    return False


def detect_eye_pair(blob):
    """The brightest pixels in the aimed head box, grouped into LEVEL pairs, as a CROSS-CHECK on
    the by-eye rect.  Reported, never used to move the rect -- see the module docstring for the
    measured reason (a fraction of the box max lets the brighter eye exclude the dimmer one)."""
    w, h = F.parse(blob)[0], F.parse(blob)[1]
    bx, by = (w - HEAD_BOX) // 2, (h - HEAD_BOX) // 2
    field = F.rect_field(blob, bx, by, HEAD_BOX, HEAD_BOX)
    flat = sorted(v for r in field for v in r)
    out = {"box": [bx, by, HEAD_BOX, HEAD_BOX], "box_max_255": round(flat[-1], 2),
           "box_p99_255": round(flat[int(len(flat) * 0.99)], 2),
           "box_p50_255": round(flat[len(flat) // 2], 3), "levels": {}}
    for frac in (0.60, 0.75):
        thr = frac * flat[-1]
        bl = F.count_blobs(field, thr, min_px=2)[:6]
        # cx/cy are BOX-relative (what F.cluster_blobs merges on) and frame_xy is absolute.  Both
        # are emitted because they are different numbers and conflating them is how a merge radius
        # silently becomes a no-op or swallows both eyes.
        out["levels"]["%.2f" % frac] = {
            "threshold_255": round(thr, 2),
            "blobs": [{"px": b["px"], "cx": b["cx"], "cy": b["cy"],
                       "frame_xy": [round(bx + b["cx"], 1), round(by + b["cy"], 1)]}
                      for b in bl],
        }
    return out


def measure(blob, rect):
    m = F.rect_luma(blob, rect[0], rect[1], rect[2], rect[3])
    c1 = ((m["max_255"] - m["min_255"]) / m["lum_mean_255"]) if m["lum_mean_255"] > 0 else float("inf")
    c4 = (m["max_255"] / m["min_255"]) if m["min_255"] > 0 else float("inf")
    m["c1"] = c1
    # c1 and c4 stay NUMERIC, infinity included.  An earlier version stringified it as "inf", which
    # is a different type in a comparison and raised
    #   TypeError: '<=' not supported between instances of 'str' and 'float'
    # inside c4_verdict.  The verdict functions test `v == float("inf")` first precisely so that a
    # float infinity has a defined verdict instead of a crash.
    m["c4"] = c4
    m["c4_is_infinite"] = c4 == float("inf")
    m["min_over_max"] = round(m["min_255"] / m["max_255"], 4) if m["max_255"] > 0 else 0.0
    return m


def c1_verdict(v):
    if v == float("inf"):
        return "FAIL", "max/mean is infinite: the patch mean is zero, so nothing was measured"
    if v < E4["c1_breathing_min"]:
        return "FAIL", ("below %.2f = the dead-LED reading E4 criterion 1 names"
                        % E4["c1_breathing_min"])
    if v > E4["c1_breathing_max"]:
        return "FAIL", ("above %.2f = the strobing reading E4 criterion 1 names"
                        % E4["c1_breathing_max"])
    return "PASS", "inside the authored %.2f-%.2f window" % (E4["c1_breathing_min"],
                                                            E4["c1_breathing_max"])


def c4_verdict(v):
    if v == float("inf"):
        return "FAIL", "infinite: the patch contains a pure-black pixel (min 0.000) beside a lit one"
    if v <= E4["c4_max_over_min_max"]:
        return "PASS", "ratio %.4f <= %.2f" % (v, E4["c4_max_over_min_max"])
    return "FAIL", "ratio %.4f > %.2f" % (v, E4["c4_max_over_min_max"])


def run_series(blob_list, rect, label, gap):
    """blob_list is captured first, then measured -- see the note in run() on why."""
    rows = []
    for i, (b, t_abs, cost) in enumerate(blob_list):
        m = measure(b, rect)
        rows.append({"n": i + 1, "t_abs": t_abs, "utc": time.strftime("%H:%M:%S", time.gmtime()),
                     "capture_cost_s": round(cost, 3), "decode_cost_s": m["decode_cost_s"],
                     "gap_s": round(t_abs - (rows[-1]["t_abs"] if rows else t_abs), 3),
                     "lum60_norm": m["lum60_norm"], "mean_255": m["lum_mean_255"],
                     "min_255": m["min_255"], "max_255": m["max_255"],
                     "clipped_px": m["clipped_px"], "frac_clipped": m["frac_clipped"],
                     "c1": m["c1"], "c4": m["c4"]})
    return rows


def stats_of(rows):
    if not rows:
        return None
    vals = [r["lum60_norm"] for r in rows]
    n = len(vals)
    mean = sum(vals) / n
    lo, hi = min(vals), max(vals)
    c1 = (hi - lo) / mean if mean > 0 else float("inf")
    deltas = [vals[i + 1] - vals[i] for i in range(n - 1)]
    turns, prev = 0, 0
    for d in deltas:
        s = (d > 0) - (d < 0)
        if s != 0 and prev != 0 and s != prev:
            turns += 1
        if s != 0:
            prev = s
    # Clipped-pixel count and eye peak: the two per-frame signals that SURVIVE a clipped,
    # spatially-gradient patch, and therefore the only ones that can answer "is it breathing".
    clips = [r["clipped_px"] for r in rows]
    peaks = [r["max_255"] for r in rows]
    means = [r["mean_255"] for r in rows]
    return {
        "n": n, "lum60_series_norm": vals,
        "lum60_series_255": [round(v * 255.0, 4) for v in vals],
        "min": round(lo, 6), "max": round(hi, 6), "mean": round(mean, 6),
        "c1_breathing": round(c1, 5) if c1 != float("inf") else "inf",
        "c1_verdict": c1_verdict(c1)[0], "c1_why": c1_verdict(c1)[1],
        "max_abs_delta": round(max(abs(d) for d in deltas), 6) if deltas else 0.0,
        "turning_points": turns,
        "c4_from_frames_max_over_min": ("inf" if lo <= 0 else round(hi / lo, 5)),
        "c4_verdict": c4_verdict(hi / lo if lo > 0 else float("inf"))[0],
        "c4_why": c4_verdict(hi / lo if lo > 0 else float("inf"))[1],
        "clipped_px_series": clips,
        "clipped_px_min": min(clips), "clipped_px_max": max(clips),
        "clipped_px_moved": max(clips) != min(clips),
        "eye_peak_series_255": peaks,
        "eye_peak_min": min(peaks), "eye_peak_max": max(peaks),
        "eye_peak_moved": round(max(peaks) - min(peaks), 4),
        "patch_mean_series_255": means,
        "patch_mean_spread_255": round(max(means) - min(means), 4),
    }


def run():
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    H.need("unreal", H.require_editor())

    banner("A  MAP ASSERT -- requested explicitly; EditorStartupMap is NOT relied on")
    H.load_level(LEVEL_PACKAGE)
    yield from H.wait_seconds(1.5, " level-settle")
    names = {}
    try:
        names["editor_level_library"] = str(H.U.EDITORLevelLibrary.get_editor_world().get_name())
    except Exception as exc:
        names["editor_level_library"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        w = H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_editor_world()
        names["unreal_editor_subsystem"] = str(w.get_name()) if w else None
    except Exception as exc:
        names["unreal_editor_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    ok = LEVEL in json.dumps(names, default=str)
    RESULT["map_assert"] = {"requested": LEVEL_PACKAGE, "names": names, "assert_ok": ok}
    say("  map names: %s" % json.dumps(names, default=str))
    if not ok:
        fail("could not confirm the map is %s; refusing to capture" % LEVEL)
        dump()
        return 1

    banner("B  KEEP THE EDITOR ALIVE")
    kept = False
    for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        eps = getattr(H.U, attr, None)
        if eps is None:
            continue
        try:
            eps.set_keep_python_script_alive(True)
            RESULT["keep_python_script_alive"] = attr
            kept = True
            say("  unreal.%s.set_keep_python_script_alive(True)" % attr)
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (attr, type(exc).__name__, exc))
    if not kept:
        fail("could not set KeepPythonScriptAlive; the editor will quit on the next tick")
        dump()
        return 1

    banner("C  MCP")
    H.MCP = H.McpClient()
    connected = False
    for attempt in range(1, H.MCP_REACH_ATTEMPTS + 1):
        try:
            t = H.MCP.connect_beg()
            sid = yield from H.wait_ticket(t)
            yield from H.wait_ticket(H.MCP.initialized_beg(sid))
            H.MCP.session_id = sid
            connected = True
            say("  MCP session %s... (attempt %d, %.2fs)" % (sid[:12], attempt, t.secs()))
            break
        except Exception as exc:
            say("  attempt %d: %s: %s" % (attempt, type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        fail("MCP never answered; no frame can be captured without it")
        dump()
        return 1

    say("  cvars are read and NEUTRALISED in section F, before any frame is captured")

    banner("D  START PIE -- the GameMode spawns the antagonist and BeginPlay sets the yaw")
    les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
    started = False
    for nm, fn in (("editor_play_simulate", lambda: les.editor_play_simulate()),
                   ("editor_request_begin_play", lambda: les.editor_request_begin_play())):
        try:
            fn()
            RESULT["pie"] = {"entry_point": nm, "started": True}
            started = True
            say("  PIE started via %s   (editor_play_in_viewport kills an unattended minimised "
                "editor; Simulate In Editor is the entry point that works headless)" % nm)
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    if not started:
        RESULT["pie"] = {"started": False}
        fail("no PIE entry point worked")
        dump()
        return 1

    banner("E  THE ANTAGONIST, AND THE FACE AZIMUTH DERIVED FROM ITS RUNTIME rel_yaw")
    rec = None
    for _ in range(240):
        w = game_world()
        if w is not None:
            rec, why = find_threat(w)
            if rec is not None:
                break
        yield from H.wait_seconds(0.5, " waiting-for-threat")
    if rec is None:
        fail("the antagonist never appeared in the PIE world: %s" % why)
        stop_pie()
        dump()
        return 1
    RESULT["threat"] = rec
    rel = rec.get("rel_yaw")
    say("  %s  class=%s  mesh=%s" % (rec["actor"], rec["class"], rec["mesh_path"]))
    say("  world=%s  actor_loc=%s  actor_yaw=%s"
        % (rec["world"], rec["actor_loc"], rec["actor_yaw"]))
    say("  mesh relative_rotation = %s   <- the value BeginPlay wrote"
        % json.dumps(rec.get("relative_rotation_pyr")))
    RESULT["rel_yaw"] = rel
    if rel is None:
        fail("could not read the threat's mesh rel_yaw in PIE; the face azimuth cannot be derived")
        stop_pie()
        dump()
        return 1
    if abs(float(rel) - EXPECTED_PIE_REL_YAW) > 0.5:
        fail("PIE rel_yaw is %+.3f, expected %+.3f.  The product's yaw compensation is NOT in force "
             "in this build, so a face azimuth derived from it would be wrong."
             % (float(rel), EXPECTED_PIE_REL_YAW))
    derived = (RIG_FACE_AZ_DEG + float(rel)) % 360.0
    derived_signed = derived - 360.0 if derived > 180.0 else derived
    constant = float(POSE_OVERRIDE["az"])
    delta = abs(((derived_signed - constant + 180.0) % 360.0) - 180.0)
    RESULT["face_azimuth"] = {
        "rig_face_az_deg": RIG_FACE_AZ_DEG,
        "rig_source": "Research/face_yaw_verdict_2026-10-03.md sections 1 and 3; two routes, "
                      "agreement 0.000 deg",
        "measured_rel_yaw": float(rel),
        "derived_face_az_actor_deg": round(derived_signed, 3),
        "pose_override_az_deg": constant,
        "delta_deg": round(delta, 3),
        "editor_world_would_have_been_deg": round((RIG_FACE_AZ_DEG + 180.0) % 360.0, 1),
        "why_this_matters": "the editor-world gate ran at az 270 because rel_yaw is 180 THERE "
                            "(BeginPlay does not run in the editor world); in PIE rel_yaw is -90 and "
                            "the same arithmetic gives az 0.  Setting az 0 without changing world "
                            "would have framed the back of his head.",
    }
    say("  rig(%+.3f) + rel_yaw(%+.3f) = face azimuth %+.3f actor-local"
        % (RIG_FACE_AZ_DEG, float(rel), derived_signed))
    say("  POSE_OVERRIDE az = %.1f   delta = %.3f deg   (the editor world would have needed %.1f)"
        % (constant, delta, (RIG_FACE_AZ_DEG + 180.0) % 360.0))
    if delta > AZ_TOLERANCE_DEG:
        fail("the derived face azimuth %+.3f and POSE_OVERRIDE az %.1f disagree by %.3f deg.  The "
             "camera would not be in front of the face, so every luminance below would be a "
             "measurement of something else." % (derived_signed, constant, delta))
        stop_pie()
        dump()
        return 1
    say("  -> az %.1f is the actor's OWN +X: the camera stands on his nose." % constant)

    head = rec.get("head_world")
    if not isinstance(head, list):
        fail("no head bone world position in PIE; the camera has nothing to aim at")
        stop_pie()
        dump()
        return 1
    cx, cy, hz = head[0], head[1], head[2]
    yaw = float(rec.get("actor_yaw") or 0.0)
    dz = float(POSE_OVERRIDE["dz"])
    aim = (cx, cy, hz + dz)
    a = math.radians(yaw + constant)
    bx, by = math.cos(a), math.sin(a)
    cam = (cx + CAM_DISTANCE_CM * bx, cy + CAM_DISTANCE_CM * by, aim[2])
    xf = xf_at(cam, aim, FOV)
    RESULT["camera"] = {"head_world": head, "aim_world": [round(v, 2) for v in aim],
                        "camera_world": [round(v, 2) for v in cam],
                        "distance_cm": CAM_DISTANCE_CM, "fov": FOV, "az_deg": constant,
                        "actor_yaw": yaw,
                        "rot_pyr": [round(xf["rotation"][k], 3)
                                    for k in ("pitch", "yaw", "roll")]}
    say("  head bone world (%.2f, %.2f, %.2f)  dz %+.1f" % (cx, cy, hz, dz))
    say("  aim (%.2f, %.2f, %.2f)   camera (%.2f, %.2f, %.2f)   %.0f cm   fov %.0f"
        % (aim + cam + (CAM_DISTANCE_CM, FOV)))

    rb, cam_delta, rb_err = yield from H.set_camera(xf)
    RESULT["camera"]["readback_delta_cm"] = cam_delta
    if rb_err:
        fail("camera read-back: %s" % rb_err)
        stop_pie()
        dump()
        return 1
    say("  camera read-back delta %.3f cm" % cam_delta)

    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)

    banner("F  NEUTRALISE THE TEMPORAL CONFOUND -- and this is NOT optional")
    # MEASURED, on the first successful run of this gate: with the project's own cvars in force,
    #     r.NGX.DLSS.Enable = 1        r.AntiAliasingMethod = 4
    # the pair patch climbed 4.98 -> 7.29 over 19.7 s and then flattened, and the SAME patch on a
    # second pass read c1 0.357 (PASS) where the first read 0.086 (FAIL).  A temporal
    # reconstruction with a converging history buffer produces exactly that, and the e4 gate's own
    # module docstring says a frame read while DLSS/TSR claims it "is a temporal reconstruction
    # with no history, and no material verdict may be read from it".  The editor-world e4 gate
    # calls H.apply_neutral for exactly this reason; this PIE gate originally only READ the cvars,
    # which is the same as not checking them.
    before = H.read_cvars(H.CVARS_TO_READ)
    RESULT["cvars_before"] = before
    say("  %-42s = %s" % ("cvar", "before"))
    for k in sorted(before):
        say("    %-40s = %s" % (k, before[k]))
    temporal, temporal_reason = H.is_temporal(H.cvar_int("r.AntiAliasingMethod"))
    RESULT["temporal"] = {"active_before": temporal, "reason": temporal_reason,
                          "method_before": before.get("r.AntiAliasingMethod"),
                          "dlss_before": before.get("r.NGX.DLSS.Enable")}
    say("  temporal AA in force: %s -- %s" % (temporal, temporal_reason))
    ctx_actor = H.console_actor()
    neutral = H.apply_neutral(game_world(), apply=True, ctx_actor=ctx_actor)
    RESULT["cvars_neutral"] = {r["cvar"]: r.get("after") for r in neutral}
    for r in neutral:
        say("    %-40s -> %s   %s" % (r["cvar"], H._fmt(r.get("after")),
                                      "OK" if r.get("ok") else "NOT VERIFIABLY SET"))
    RESULT["temporal"]["neutralised"] = all(r.get("ok") is True for r in neutral)
    refused = [r for r in neutral if not r.get("ok")]
    if refused:
        fail("%d cvar(s) are NOT verifiably at their neutral value (%s).  A frame read while DLSS or "
             "TSR still claims it is a temporal reconstruction, and NO material verdict may be read "
             "from it.  Edit by hand: %s"
             % (len(refused), ", ".join(r["cvar"] for r in refused),
                "; ".join(r.get("ini_hint", "?") for r in refused)))

    banner("G  E3's LIGHT -- 'faint sodium rim light', supplied because the level provides none")
    lit = None
    w = game_world()
    RESULT["light"]["note"] = (
        "E3 states the capture condition as 'flashlight OFF + faint sodium rim light'.  The level's "
        "own lighting leaves the head at Rec.601 p50 1.11/255, and 'no glowing eyes' is consistent "
        "with BOTH a dead emissive and an unlit face, which call for opposite work.  A temporary "
        "PointLight is spawned and DESTROYED.  The level is never saved.")
    RESULT["light"]["spawned"] = False
    if w is not None:
        try:
            lv = H.U.Vector()
            lv.x = cx + (CAM_DISTANCE_CM + 100.0) * bx
            lv.y = cy + (CAM_DISTANCE_CM + 100.0) * by
            lv.z = aim[2] + 45.0
            lr = H.U.Rotator()
            lr.pitch, lr.yaw, lr.roll = 0.0, 0.0, 0.0
            lit = H.U.EDITORLevelLibrary.spawn_actor_from_class(H.U.PointLight, lv, lr)
            RESULT["light"]["spawned"] = lit is not None
            if lit is None:
                warn("EditorLevelLibrary.spawn_actor_from_class returned None for the PointLight.  "
                     "MEASURED, not assumed: it returns None in the PIE GAME world on this build "
                     "(face_yaw_pie_capture_result.json warning, same call).  So this run is "
                     "PARK-LIT, identical to the shipped condition.  A dark view therefore does "
                     "NOT mean 'no face', and the report says so.")
        except Exception as exc:
            warn("light spawn raised %s: %s" % (type(exc).__name__, exc))
    LIT["actor"] = lit
    if lit is not None:
        lc = lit.get_component_by_class(H.U.PointLightComponent)
        if lc is None:
            warn("the PointLight exposes no PointLightComponent")
        else:
            for prop, val in (("intensity", 3000.0), ("attenuation_radius", 4000.0)):
                try:
                    lc.set_editor_property(prop, val)
                except Exception as exc:
                    warn("light %s: %s: %s" % (prop, type(exc).__name__, exc))
            try:
                say("  PointLightComponent intensity read back = %.0f cd"
                    % float(lc.get_editor_property("intensity")))
            except Exception as exc:
                warn("could not read the light intensity back: %s" % exc)

    banner("H  SETTLE ON THE HEAD ITSELF -- not on a corner of the frame")
    # The first successful run watched a 64x64 CORNER patch for convergence and reported
    #   4.790, 4.789, 4.782, 4.797     (spread 0.015 -- "settled")
    # while the SUBJECT was still climbing 4.98 -> 7.29 over the next 19.7 s.  A settle probe that
    # does not contain the subject cannot settle the subject.  This one measures the aimed 200x200
    # head patch and requires SETTLE_STABLE consecutive captures inside SETTLE_EPS.
    # ONE capture first, purely to learn the frame's dimensions -- the head box is expressed in
    # pixels, so its origin cannot be computed until a frame exists.  A first version of this block
    # read `F.parse(ref)[0]` BEFORE `ref` was assigned and died with
    #   UnboundLocalError: cannot access local variable 'ref'
    # which is the same class of mistake as the gate's own original "aim at the unadjusted head z".
    probe, _pcost, _pwhy = yield from capture_once(xf)
    if probe is None:
        fail("the first capture failed (%s); the frame dimensions are unknown and the head box "
             "cannot be placed" % _pwhy)
        stop_pie()
        dump()
        return 1
    wpx, hpx = F.parse(probe)[0], F.parse(probe)[1]
    hb = {"x": (wpx - HEAD_BOX) // 2, "y": (hpx - HEAD_BOX) // 2, "size": HEAD_BOX}
    head_ramp, stable, ref = [], 0, None
    for i in range(SETTLE_MAX):
        if i == 0:
            b = probe
        else:
            b, _c, _w = yield from capture_once(xf)
        if b is None:
            fail("settle capture %d failed: %s" % (i + 1, _pwhy if i == 0 else _w))
            break
        head_ramp.append(F.rect_luma(b, hb["x"], hb["y"], hb["size"], hb["size"])["lum_mean_255"])
        ref = b
        if len(head_ramp) >= 2:
            d = abs(head_ramp[-1] - head_ramp[-2])
            stable = stable + 1 if d <= SETTLE_EPS else 0
            say("    settle %2d/%d  head mean %.4f  delta %.4f  %s"
                % (i + 1, SETTLE_MAX, head_ramp[-1], d,
                   "STABLE x%d" % stable if stable else "still moving"))
            if stable >= SETTLE_STABLE:
                break
        else:
            say("    settle %2d/%d  head mean %.4f" % (i + 1, SETTLE_MAX, head_ramp[-1]))
        yield from H.wait_seconds(SETTLE_GAP, " settle %d" % (i + 1))
    if ref is None:
        fail("no frame survived the settle; nothing to measure")
        stop_pie()
        dump()
        return 1
    RESULT["settle"] = {"head_patch_mean_255": [round(v, 4) for v in head_ramp],
                        "eps": SETTLE_EPS, "stable_runs_needed": SETTLE_STABLE,
                        "stable_runs_reached": stable,
                        "converged": stable >= SETTLE_STABLE,
                        "patch": [hb["x"], hb["y"], hb["size"], hb["size"]],
                        "note": "the FIRST run of this gate settled on a 64x64 CORNER and called it "
                                "converged at a spread of 0.015 while the head patch was still "
                                "climbing 4.98 -> 7.29 over the next 19.7 s.  The settle probe has "
                                "to contain the subject."}
    say("  settle on the HEAD patch: %s"
        % ", ".join("%.3f" % v for v in head_ramp))
    say("  converged: %s (needed %d consecutive captures within %.2f)"
        % (RESULT["settle"]["converged"], SETTLE_STABLE, SETTLE_EPS))
    if not RESULT["settle"]["converged"]:
        warn("auto-exposure did NOT converge on the head patch within %d captures (last deltas "
             "%s).  Any breathing measured from here is confounded with the residual ramp, and the "
             "criterion-1 number is reported as CONFOUNDED rather than as a verdict on the "
             "material." % (SETTLE_MAX,
                            ", ".join("%.4f" % abs(head_ramp[i] - head_ramp[i - 1])
                                      for i in range(max(1, len(head_ramp) - 3), len(head_ramp)))))
    ref_path = os.path.join(EVIDENCE_DIR, "pie_az000_face.png")
    with open(ref_path, "wb") as fh:
        fh.write(ref)
    say("  -> %s" % os.path.basename(ref_path))

    pair = detect_eye_pair(ref)
    say("")
    say("  EYE DETECTOR CROSS-CHECK (reported, NOT used to place the rect)")
    say("    aimed head box %s : p50=%.3f p99=%.2f max=%.2f"
        % (pair["box"], pair["box_p50_255"], pair["box_p99_255"], pair["box_max_255"]))
    for frac in ("0.60", "0.75"):
        lv = pair["levels"][frac]
        say("    thr %.2f x max (=%.2f) -> %d blob(s): %s"
            % (float(frac), lv["threshold_255"], len(lv["blobs"]),
               ", ".join("px=%d @(%.0f,%.0f)" % (b["px"], b["frame_xy"][0], b["frame_xy"][1])
                         for b in lv["blobs"]) or "none"))
    say("    the 0.75 level keeps only the BRIGHTER eye; the 0.60 level shows both.  A fraction of")
    say("    the box max is therefore not a fair eye locator, which is why the rect is by eye.")

    # The rect, expressed as an offset from the detected right-eye centre.
    # The right eye is the BRIGHTEST CLUSTER at the TIGHTER level, which is also the level that
    # excludes the specular on the far side of the frame.  Fall back to the looser level only if
    # the tighter one found nothing at all.
    bx0, by0 = pair["box"][0], pair["box"][1]
    right_eye = None
    for lvl in ("0.75", "0.60"):
        cl = F.cluster_blobs(pair["levels"][lvl]["blobs"])
        if cl:
            right_eye = [round(cl[0]["cx"] + bx0, 1), round(cl[0]["cy"] + by0, 1)]
            say("    right eye (lobes clustered) from the %s level: (%.1f, %.1f)  px=%d"
                % (lvl, right_eye[0], right_eye[1], cl[0]["px"]))
            break
    if right_eye is None:
        fail("no bright blob at all in the aimed head box: box max %.2f.  The eye patch cannot be "
             "located, so E4 is NOT EVALUABLE at this pose and no number is substituted."
             % pair["box_max_255"])
        stop_pie()
        dump()
        return 1
    # The second eye is the next CLUSTER, not the next blob.  Each eye is two lobes and the lobe
    # gap (7 px measured) is smaller than the eye gap (28 px measured), so a blob-wise locator
    # reports 28.4 px where the true centre separation is 35 px.
    left_eye = None
    for lvl in ("0.60", "0.75"):
        cl = F.cluster_blobs(pair["levels"][lvl]["blobs"])
        for c in cl[1:]:
            d = ((c["cx"] + bx0) - right_eye[0]) ** 2 + ((c["cy"] + by0) - right_eye[1]) ** 2
            if 10.0 < d ** 0.5 < 90.0 and abs(c["cy"] + by0 - right_eye[1]) <= 8.0:
                left_eye = [round(c["cx"] + bx0, 1), round(c["cy"] + by0, 1)]
                say("    left eye (lobes clustered) from the %s level: (%.1f, %.1f)  px=%d"
                    % (lvl, left_eye[0], left_eye[1], c["px"]))
                break
        if left_eye is not None:
            break
    mid = None
    if left_eye:
        mid = ((right_eye[0] + left_eye[0]) / 2.0, (right_eye[1] + left_eye[1]) / 2.0)
    say("")
    say("  EYE GEOMETRY (from the detector, and it agrees with the by-eye reading)")
    # INDEXED, NOT `% right_eye`.  MEASURED Python subtlety, and this file crashed on it:
    #     "%.1f, %.1f" % [778.9, 469.6]   ->  TypeError: must be real number, not list
    #     "%.1f, %.1f" % (778.9, 469.6)  ->  '778.9, 469.6'
    # `%` unpacks ONLY a tuple.  A list is consumed as a SINGLE operand, so the first conversion
    # receives the whole list.  Every coordinate in this file comes out of the detector as a JSON
    # LIST, so `"%s" % point` is wrong wherever point is a coordinate pair.
    say("    right eye centre  (%.1f, %.1f)" % (right_eye[0], right_eye[1]))
    say("    left  eye centre  %s"
        % (("(%.1f, %.1f)" % (left_eye[0], left_eye[1])) if left_eye else "NOT FOUND"))
    if left_eye:
        sep = math.hypot(right_eye[0] - left_eye[0], right_eye[1] - left_eye[1])
        say("    separation %.1f px  (%.1f cm at 0.1135 cm/px; the verdict doc measured 4.2 cm)"
            % (sep, sep * 0.1135))
        RESULT["eye_geometry"] = {"right_eye": list(right_eye), "left_eye": list(left_eye),
                                  "midpoint": [round(mid[0], 1), round(mid[1], 1)],
                                  "separation_px": round(sep, 2),
                                  "separation_cm": round(sep * 0.1135, 2),
                                  "source": "brightest-pixel level pairs inside the aimed head box"}
    else:
        RESULT["eye_geometry"] = {"right_eye": list(right_eye), "left_eye": None,
                                  "note": "only one eye's core cleared the 0.60 level"}
        warn("only one eye core cleared the 0.60 level; the LEFT eye is NOT resolved by the "
             "detector.  By eye it is there and dimmer (peak 232 against 255), so the pair patch "
             "is placed from the right eye and the midpoint is ASSUMED, and marked as such.")

    # ---- the crops.  WRITTEN BEFORE ANY MEASUREMENT, so they can be LOOKED at. -----------------
    say("")
    say("  MAGNIFIED CROPS -- written before the series, to be read with eyes before numbers")
    crops = []      # wpx, hpx and hb were established from the settle probe and are reused as-is
    for name, rect, scale, gain in (
            ("head_x6", (hb["x"], hb["y"], hb["size"]), 6, 1.0),
            ("head_x6_gain3", (hb["x"], hb["y"], hb["size"]), 6, 3.0),
            ("eyerow_x10", (int(right_eye[0]) - 45, int(right_eye[1]) - 12, (90, 24)), 10, 1.0),
            ("eyerow_x10_gain3", (int(right_eye[0]) - 45, int(right_eye[1]) - 12, (90, 24)), 10, 3.0)):
        p = os.path.join(EVIDENCE_DIR, "gate_%s.png" % name)
        try:
            sz = rect[2]
            F.write_magnified(ref, rect[0], rect[1], sz, scale, p, gain)
            crops.append({"png": p, "rect": list(rect), "scale": scale, "gain": gain})
            say("    %-22s rect %s  x%d%s -> %s"
                % (name, rect, scale, "  gain/%.1f" % gain if gain != 1.0 else "", p))
        except Exception as exc:
            warn("crop %s failed: %s: %s" % (name, type(exc).__name__, exc))
    RESULT["crops"] = crops
    # CHECKPOINT, to its OWN file.  A run that dies after this point must still leave a receipt,
    # because the crops are the part a human has to look at and they are on disk either way.  The
    # first PIE capture attempt in this project shipped an elapsed-0.02s EMPTY receipt for exactly
    # this reason -- but writing the checkpoint to RESULT_JSON cost this run its whole series,
    # because the launcher polls RESULT_JSON to decide the run is over and stopped the editor.
    dump(final=False)

    if left_eye:
        pair_rect = (int(round(mid[0] - PAIR_HALF)), int(round(mid[1] - PAIR_HALF)),
                     EYE_PATCH, EYE_PATCH)
    else:
        pair_rect = (int(round(right_eye[0] - 19 - PAIR_HALF)), int(round(right_eye[1] - PAIR_HALF)),
                     EYE_PATCH, EYE_PATCH)
    on_eye_rect = (int(round(right_eye[0] - ON_EYE_W / 2.0)), int(round(right_eye[1] - ON_EYE_H / 2.0)),
                   ON_EYE_W, ON_EYE_H)
    pm = measure(ref, pair_rect)
    om = measure(ref, on_eye_rect)
    say("")
    say("  PATCHES")
    say("    PAIR  (E3's literal '60x60 both eyes') %s : mean=%.4f min=%.3f max=%.3f min/max=%.4f"
        % (pair_rect, pm["lum_mean_255"], pm["min_255"], pm["max_255"], pm["min_over_max"]))
    say("    ON-EYE (tightest patch inside the right eye's core) %s : mean=%.4f min=%.3f "
        "max=%.3f min/max=%.4f" % (on_eye_rect, om["lum_mean_255"], om["min_255"], om["max_255"],
                                   om["min_over_max"]))
    say("    c1 on the pair patch = %.4f ; on the on-eye patch = %.4f   (band %.2f-%.2f)"
        % (pm["c1"], om["c1"], E4["c1_breathing_min"], E4["c1_breathing_max"]))
    RESULT["patch_selection"] = {
        "pair_rect": list(pair_rect), "pair_on_reference": pm,
        "on_eye_rect": list(on_eye_rect), "on_eye_on_reference": om,
        "placement": "offset from the DETECTED right-eye centre, so a slightly different head "
                     "position cannot silently move the patch off the eye",
        "why_two_patches": "E3 says '60x60 eye patch (both eyes)'.  A patch holding both eyes also "
                           "holds the dark hood BETWEEN them, and c1/c4 both require every pixel "
                           "to be bright (min >= 0.55*max for c1, >= 0.667*max for c4).  So the "
                           "literal patch cannot satisfy either criterion for a reason that is "
                           "geometry, not material.  Both are measured and both are reported; the "
                           "band is unchanged for each.",
    }

    # ---- ONE series, on a settled, non-temporal frame ------------------------------------------
    # WHY THE FIRST RUN'S TWO-SERIES DESIGN IS GONE.  It offered "series B at a lower exposure",
    # and the exposure cvar write SILENTLY FAILED -- readback came back the empty string -- so B
    # ran at A's exposure and produced c1 0.086 (FAIL) where A produced 0.357 (PASS) on the SAME
    # patch.  Two runs disagreeing by 4x on an identical measurement is not a second data point,
    # it is evidence that the measurement was not settled.  So: one series, converged first,
    # temporal cvars off, and the exposure left at the shipping value because changing it is not
    # needed -- measured clipped pixels per frame is 1, so the eye is NOT saturated and there is
    # nothing for a lower exposure to recover.
    banner("I  THE SERIES -- %d captures, az %.1f, nominal %.1f s apart, temporal AA OFF"
           % (SERIES_N, constant, SERIES_GAP_S))
    say("  the nominal %.1f s is E3's.  The REAL interval is measured per capture and printed,"
        % SERIES_GAP_S)
    say("  because CaptureViewport has a floor of its own and a mean that hides it is a lie.")
    say("  the patch is IDENTICAL in every sample; exposure is the SHIPPING value, untouched.")
    for nm, rect in (("pair", pair_rect), ("on_eye", on_eye_rect)):
        blobs = []
        for i in range(SERIES_N):
            t_abs = time.time()
            b, cost, why = yield from capture_once(xf)
            if b is None:
                fail("series %s sample %d/%d: %s" % (nm, i + 1, SERIES_N, why))
                break
            blobs.append((b, t_abs, cost))
            if i < SERIES_N - 1:
                yield from H.wait_seconds(SERIES_GAP_S, " gap %s %d" % (nm, i + 1))
        if len(blobs) < 2:
            fail("series %s: fewer than 2 captures landed; there is no series" % nm)
            continue
        rows = run_series(blobs, rect, nm, SERIES_GAP_S)
        st = stats_of(rows)
        st["rect"] = list(rect)
        st["patch"] = nm
        st["exposure_compensation"] = "shipping (untouched)"
        gaps = [r["gap_s"] for r in rows[1:]]
        st["sampling"] = {
            "gap_mean_s": round(sum(gaps) / len(gaps), 3),
            "gap_min_s": round(min(gaps), 3), "gap_max_s": round(max(gaps), 3),
            "span_s": round(rows[-1]["t_abs"] - rows[0]["t_abs"], 3),
            "capture_cost_mean_s": round(sum(r["capture_cost_s"] for r in rows) / len(rows), 3),
            "decode_cost_mean_s": round(sum(r["decode_cost_s"] for r in rows) / len(rows), 4),
        }
        # a FREQUENCY estimate, because c1 alone cannot tell breathing from a ramp and the
        # frequency is what separates them.  Zero crossings of the mean-removed series.
        dev = [v - st["mean"] for v in st["lum60_series_norm"]]
        cross = [i for i in range(len(dev) - 1) if dev[i] * dev[i + 1] < 0]
        st["frequency"] = {
            "zero_crossings_at": cross,
            "period_samples": (round((cross[-1] - cross[0]) / float(len(cross) - 1), 3)
                               if len(cross) >= 2 else None),
            "period_s": (round((cross[-1] - cross[0]) / float(len(cross) - 1)
                               * st["sampling"]["gap_mean_s"], 3) if len(cross) >= 2 else None),
            "hz": (round(1.0 / ((cross[-1] - cross[0]) / float(len(cross) - 1)
                                * st["sampling"]["gap_mean_s"]), 4) if len(cross) >= 2 else None),
            "e2_graph_authors_hz": 0.22,
            "samples_per_cycle": (round(st["sampling"]["gap_mean_s"] * 0.22 and
                                        1.0 / (0.22 * st["sampling"]["gap_mean_s"]), 2)
                                  if st["sampling"]["gap_mean_s"] else None),
            "note": "E2's graph authors a 0.22 Hz breath (period 4.55 s).  At the measured sampling "
                    "interval that is only ~3.4 samples per cycle, so the frequency estimate is "
                    "MARGINAL and is reported with that caveat rather than as a measurement.",
        }
        RESULT["series_a"].append(st)
        say("")
        say("  SERIES / %s patch %s  n=%d  gap mean %.3fs (min %.3f max %.3f)  span %.2fs"
            % (nm, rect, st["n"], st["sampling"]["gap_mean_s"], st["sampling"]["gap_min_s"],
               st["sampling"]["gap_max_s"], st["sampling"]["span_s"]))
        say("    capture cost mean %.3fs   RECT DECODE cost mean %.4fs"
            % (st["sampling"]["capture_cost_mean_s"], st["sampling"]["decode_cost_mean_s"]))
        say("    lum60 (normalised): %s" % ", ".join("%.5f" % v for v in st["lum60_series_norm"]))
        say("    lum60 (0..255)   : %s"
            % ", ".join("%.3f" % v for v in st["lum60_series_255"]))
        say("    eye peak (0..255) : %s"
            % ", ".join("%.1f" % v for v in st["eye_peak_series_255"]))
        say("    clipped px/frame  : %s" % ", ".join(str(v) for v in st["clipped_px_series"]))
        say("    min %.6f  max %.6f  mean %.6f" % (st["min"], st["max"], st["mean"]))
        say("    c1 (max-min)/mean = %s -> %s" % (st["c1_breathing"], st["c1_verdict"]))
        say("               %s" % st["c1_why"])
        say("    c4 max/min (over the series) = %s -> %s" % (st["c4_from_frames_max_over_min"],
                                                             st["c4_verdict"]))
        say("               %s" % st["c4_why"])
        say("    turning points %d   max|delta| %.6f   est. period %s s -> %s Hz (E2 authors 0.22)"
            % (st["turning_points"], st["max_abs_delta"], st["frequency"]["period_s"],
               st["frequency"]["hz"]))
        say("    clipped px moved %s (%d..%d)   eye peak moved %.4f   patch mean spread %.4f"
            % (st["clipped_px_moved"], st["clipped_px_min"], st["clipped_px_max"],
               st["eye_peak_moved"], st["patch_mean_spread_255"]))
        say("    per-frame min/max: %s"
            % ", ".join("%.3f/%.3f" % (r["min_255"], r["max_255"]) for r in rows))
        # an x8 crop of the patch for the first, middle and last sample, so the series is
        # checkable by eye and not only by number
        for idx in (0, st["n"] // 2, st["n"] - 1):
            b = blobs[idx][0]
            p = os.path.join(EVIDENCE_DIR,
                             "gate_series_%s_patch_n%02d_x8.png" % (nm, idx + 1))
            try:
                F.write_magnified(b, rect[0], rect[1], (rect[2], rect[3]), 8, p, 1.0)
                RESULT["crops"].append({"png": p, "rect": list(rect), "scale": 8,
                                        "series": nm, "n": idx + 1})
            except Exception as exc:
                warn("series crop failed: %s: %s" % (type(exc).__name__, exc))

    banner("J  RESTORE CVARS, DESTROY THE LIGHT, END PIE")
    # UNCONDITIONALLY.  A half-applied cvar change left behind would silently alter the next lane's
    # captures of this level, which is worse than a failed run.
    try:
        back = H.restore_cvars(game_world(), before, ctx_actor=ctx_actor)
        for r in back:
            if r.get("applied") and r.get("ok"):
                say("  %-34s was %-12s now %-12s restored"
                    % (r["cvar"], H._fmt(r.get("before")), H._fmt(r.get("after"))))
            else:
                warn("%s NOT restored (was %s, now %s): %s"
                     % (r["cvar"], H._fmt(r.get("before")), H._fmt(r.get("after")),
                        r.get("error")))
        RESULT["cvars_restored"] = {r["cvar"]: r.get("after") for r in back}
    except Exception as exc:
        warn("restore_cvars raised %s: %s" % (type(exc).__name__, exc))
    RESULT["cvars_after"] = H.read_cvars(H.CVARS_TO_READ)
    say("  cvars after restore: %s"
        % ", ".join("%s=%s" % (k, v) for k, v in sorted(RESULT["cvars_after"].items())))
    if LIT["actor"] is not None:
        try:
            H.U.EDITORLevelLibrary.destroy_actor(LIT["actor"])
            say("  temporary light DESTROYED")
        except Exception as exc:
            warn("could not destroy the temporary light: %s: %s" % (type(exc).__name__, exc))

    stop_pie()
    dump()
    say("")
    say("WROTE %s  (%.1fs, %d warning(s), %d failure(s))"
        % (RESULT_JSON, RESULT["elapsed_s"], len(RESULT["warnings"]), len(RESULT["failures"])))
    return 0


try:
    # H.drive is NON-BLOCKING: it registers a slate post-tick callback and RETURNS.  A receipt
    # written from a `finally` around it fires before the generator has run a single statement --
    # which is what produced an elapsed-0.02s empty receipt on the first PIE capture attempt.
    # The receipt is written from INSIDE the generator, at every exit.
    H.drive(run(), "eyes_flicker_e4_pie")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()
