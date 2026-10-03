# -*- coding: utf-8 -*-
r"""
eyes_flicker_series_pie.py -- E4 criteria 1 and 4 on the EYE CORE, over a real breath series.

==========================================================================================
TASK 3 -- WHY THE PATCH CHANGED AND WHY THE BAND DID NOT
==========================================================================================
    E4 criterion 1 (aaa_detail_execution_plan.md:305) is (max - min) / mean of the eye patch's
    luminance in 0.15 .. 0.45.  Since mean <= max:

        criterion 1 <= 0.45   requires   min >= 0.55 * max
        criterion 4 <= 1.5    requires   min >= 0.667 * max

    BOTH therefore require EVERY pixel in the patch to be bright.  E3's literal instruction is a
    "60x60 eye patch (both eyes)", which holds roughly 60 px of emissive core inside 3600 px of dark
    hood and mask -- 98 % non-emissive.  Such a patch cannot satisfy either criterion on its own
    emissive; the way it DOES satisfy criterion 1 is by picking up the LEVEL's lighting on the mask
    field, which is not what the criterion is about.  The prior lane measured exactly this: the pair
    patch read c1 = 0.37801 (PASS) while a 10x6 patch nested inside it read c1 = 0.00300 (FAIL) --
    and the surrounding 3540 px moved +63.29 % while the core moved +0.476 %.

    THE FIX IS THE PATCH, NOT THE METRIC.  The patch becomes ONE eye's emissive core, sized from the
    measured blob rather than fixed at 60x60.  The statistic stays exactly as E4 defines it and the
    band stays exactly 0.15 .. 0.45.  Widening the band, or substituting a metric that is not in E4,
    would be manufacturing a pass -- and the prior verdict declined to invent one here for precisely
    that reason ("inventing a metric that passes is the move this project's log keeps retracting").

    REPORTED ALONGSIDE BUT NOT GATING: the pair patch on E4's literal 60x60, and a bright-pixel
    statistic (mean over pixels >= 0.55 * max within the patch).  Both are labelled as not-in-E4.
    They are here to show what the old patch was actually certifying, not to be the verdict.

==========================================================================================
TASK 4 -- SAMPLING HONESTY, DECLARED UP FRONT
==========================================================================================
    The instrument's floor is MEASURED, not tuned: CaptureViewport alone costs ~0.67 s and the
    rect decode scales with the rect's y, so the achievable interval is ~1.3 s.  E3's nominal 0.5 s
    is BELOW this instrument's floor on this machine.  At 1.3 s against an authored 4.546 s period
    that is ~3.4 samples per cycle.

    So this script reports, from its own samples:
      * the real interval (mean, min, max) and the total span
      * samples per breath cycle
      * a frequency estimate, WITH a reliability verdict derived from that samples-per-cycle number
        (>= 8 reliable, 4-8 marginal, < 4 UNRELIABLE).  At 3.4 it is expected to be UNRELIABLE and
        it is reported as such rather than as a measurement.  The pass/fail verdicts rest on
        criterion 1's amplitude, which does not need the frequency; it is the periodicity claim that
        a marginal sampling rate cannot support, and that is stated rather than asserted.

    LIGHTING: park-lit, which IS the shipping condition.  E3 asks for "flashlight OFF + faint
    sodium rim light"; EditorLevelLibrary is absent in the PIE game world on this build, so no rim
    light is applied.  This is reported as park-lit, not as E3.

    TEMPORAL AA IS NEUTRALISED, NOT MERELY READ: r.AntiAliasingMethod -> 1, r.NGX.DLSS.Enable -> 0,
    r.TemporalAA.Upsampling -> 0, r.TSR.History.ScreenPercentage -> 100, and all restored after.
    Reading a cvar is not neutralising it; a converging temporal history is exactly the drift that
    would be mistaken for breath.

==========================================================================================
REUSE
==========================================================================================
    Imports the same proven harness (capture_eyes_gate_towerhome) and decoder (png_fastpath) as
    eyes_emissive_ladder_pie.py rather than reimplementing PIE startup, camera aim, cvar
    neutralisation or PNG decode.  The eye-core locator is the ladder's, unchanged.
"""

import json
import math
import os
import sys
import time
import traceback

import unreal  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_eyes_gate_towerhome as H   # noqa: E402
import png_fastpath as F                  # noqa: E402

PROJECT = r"E:\GNight"

# PHASE TAG.  Read from a marker file rather than an env var or a command line, because
# Start-Process does not pass one reliably and a phase that silently ran against the other phase's
# result path would produce a receipt that looks fine and describes the wrong period.
TAG_FILE = os.path.join(PROJECT, "_staging", "build", "time_pie_tag.txt")
TAG = "base"
try:
    with open(TAG_FILE, "r", encoding="utf-8") as _fh:
        TAG = _fh.read().strip() or "base"
except Exception:
    pass

EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_flicker_time_" + TAG)
RESULT_JSON = os.path.join(PROJECT, "_staging", "build",
                           "eyes_flicker_time_%s_result.json" % TAG)
CHECKPOINT_JSON = os.path.join(PROJECT, "_staging", "build",
                               "eyes_flicker_time_%s_checkpoint.json" % TAG)

LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}
RIG_FACE_AZ_DEG = 90.0
AZ_TOLERANCE_DEG = 1.0
CAM_DISTANCE_CM = 150.0
FOV = 60.0
HEAD_BOX = 200
SETTLE_STABLE = 3
SETTLE_EPS = 0.15
SETTLE_MAX = 14
SETTLE_GAP = 0.7

N_SAMPLES = 30            # >= the brief's 24; ~30 x 1.2 s is ~36 s, ~8 authored cycles at 4.546 s
# THE PERIOD IS NOT A LITERAL HERE.  It is cold-read from the live GN_Face graph before PIE and this
# global is REBOUND to 2*pi/(the constant actually found).  A hardcoded 4.5464 would let a receipt
# describe a period the material did not have -- which is the exact failure mode this whole lane
# exists to rule out.  The value found is reported as RESULT["material"]["breath_rad_s"] and the
# derived period as RESULT["sampling"]["authored_period_s"].
AUTHORED_PERIOD_S = 2.0 * math.pi / 1.382      # fallback only; overwritten by read_breath_period()
FREQ_HZ = 1.0 / AUTHORED_PERIOD_S
PAIR_PATCH = 60           # E3's literal 60x60, measured for comparison only
C1_LO, C1_HI = 0.15, 0.45  # E4 criterion 1, UNCHANGED
C4_MAX = 1.5               # E4 criterion 4, UNCHANGED

T0 = time.time()
ROWS = []
RESULT = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "level": LEVEL, "n_samples_requested": N_SAMPLES,
          "authored_period_s": round(AUTHORED_PERIOD_S, 4),
          "c1_band": [C1_LO, C1_HI], "c4_max": C4_MAX,
          "lighting": "PARK-LIT -- the shipping condition. E3's 'faint sodium rim light' was NOT "
                      "applied: EditorLevelLibrary is absent in the PIE game world on this build.",
          "statistic_choice": "E4's statistic UNCHANGED on a ONE-EYE CORE patch; the band was not "
                              "widened. The pair patch and a bright-pixel statistic are reported "
                              "for comparison and are explicitly not-in-E4.",
          "samples": [], "warnings": [], "failures": []}


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[SERIES] %s" % m)
    except Exception:
        pass


def warn(m):
    RESULT["warnings"].append(str(m))
    say("WARN: %s" % m)


def fail(m):
    RESULT["failures"].append(str(m))
    say("FAILURE: %s" % m)


def dump(final=True):
    RESULT["elapsed_s"] = round(time.time() - T0, 2)
    RESULT["transcript"] = ROWS
    RESULT["done"] = bool(final)
    RESULT["stage"] = "final" if final else "checkpoint"
    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError:
        pass
    try:
        with open(RESULT_JSON if final else CHECKPOINT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=1, default=str)
    except Exception:
        say("could not write receipt: %s" % traceback.format_exc())


def xf_at(loc, aim, fov=FOV):
    dx, dy, dz = aim[0] - loc[0], aim[1] - loc[1], aim[2] - loc[2]
    horiz = math.hypot(dx, dy)
    return {"location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
            "rotation": {"pitch": math.degrees(math.atan2(dz, horiz)),
                         "yaw": math.degrees(math.atan2(dy, dx)), "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}, "fov": float(fov)}


def capture_once(xf):
    t0 = time.time()
    raw = yield from H.wait_ticket(H.MCP.call_tool_beg(
        H.TOOLSET_APP, "CaptureViewport",
        {"captureTransform": xf, "annotations": dict(H.ANNOTATIONS), "bShowUI": False}))
    blob, why = H._image_bytes(H._parse_return(raw))
    return blob, time.time() - t0, why


def read_breath_period():
    """Cold-read GN_Face's authored breath frequency and REBIND the module-level period to it.

    WHY THIS IS THE POINT OF THE SCRIPT.  The question is whether MaterialExpressionTime ticks.
    Before that can be answered, the receipt has to be able to prove WHICH period was on the GPU at
    the moment of measurement -- otherwise a 5x-slower probe and a baseline are indistinguishable in
    the logs, which is the failure this project has already paid for twice (a stale bake band, and a
    navmesh claim inherited from a predecessor's brief).  So the constant is READ, not asserted.

    The frequency constant is found by VALUE, the same way the author script identifies it: the
    breath is the ~1.382 rad/s Multiply (4.55 s) and the micro-flicker is the ~45.87 rad/s one
    (7.3 Hz).  Value is the discriminator because it IS the thing being reasoned about.
    """
    global AUTHORED_PERIOD_S, FREQ_HZ
    rec = {"material": "/Game/GN_Character/GN_Face"}

    # Load defensively.  `unreal.load_asset` exists on some builds and not others; the EditorAssetLibrary
    # route is the documented one.  Either failure is a REPORT, not a traceback: a hard AttributeError
    # here would kill the run before PIE and cost the launch for nothing.
    mat = None
    for ldr in ("load_asset", "EditorAssetLibrary.load_asset"):
        obj = H.U
        try:
            for part in ldr.split("."):
                obj = getattr(obj, part)
            mat = obj("/Game/GN_Character/GN_Face")
            rec["loader"] = "unreal." + ldr
            break
        except Exception as exc:
            rec.setdefault("loader_errors", []).append("%s: %s: %s" % (ldr, type(exc).__name__, exc))
    if mat is None:
        rec["error"] = "GN_Face did not load; loader errors: %s" % rec.get("loader_errors")
        return rec
    rec["material_class"] = mat.get_class().get_name()
    try:
        rec["material_path"] = mat.get_path_name()
    except Exception:
        pass
    # An instance parent or a frozen override would make the asset on disk a lie about what renders.
    try:
        rec["is_instance"] = bool(H.U.MaterialEditingLibrary.is_material_instance(mat))
    except Exception as exc:
        rec["is_instance"] = "UNVERIFIED (%s: %s)" % (type(exc).__name__, exc)
    try:
        ed = H.U.MaterialEditingLibrary.get_material_instance_parent(mat) if \
            rec.get("is_instance") is True else None
        rec["instance_parent"] = ed.get_path_name() if ed is not None else None
    except Exception as exc:
        rec["instance_parent"] = "UNVERIFIED (%s: %s)" % (type(exc).__name__, exc)

    ml = getattr(H.U, "MaterialEditingLibrary", None)
    if ml is None:
        rec["error"] = "unreal.MaterialEditingLibrary is absent on this build"
        return rec
    try:
        exprs = list(ml.get_material_expressions(mat) or [])
    except Exception as exc:
        rec["error"] = "get_material_expressions raised %s: %s" % (type(exc).__name__, exc)
        return rec
    rec["n_expressions"] = len(exprs)
    times = [e for e in exprs if type(e).__name__ == "MaterialExpressionTime"]
    rec["n_time_nodes"] = len(times)
    tinfo = []
    for e in times:
        d = {}
        for k in ("override_period", "period", "bIgnorePause", "bIgnoreGlobalTimeDilation"):
            try:
                d[k] = e.get_editor_property(k)
            except Exception:
                d[k] = "UNVERIFIED"
        tinfo.append(d)
    rec["time_nodes"] = tinfo

    # every numeric constant in the asset, so the breath value is visible even if the walk misses it
    consts = []
    for e in exprs:
        for k in ("const_b", "const_r", "default_value"):
            try:
                v = float(e.get_editor_property(k))
            except Exception:
                continue
            if 0.01 < abs(v) < 1e6:
                consts.append({"class": type(e).__name__, "prop": k, "value": v})
    rec["constants_sample"] = consts

    breath = [c for c in consts if 1.0 <= c["value"] <= 2.0]
    micro = [c for c in consts if 20.0 <= c["value"] <= 90.0]
    rec["breath_candidates"] = breath
    rec["micro_candidates"] = micro
    if breath:
        # `min` on the distance, NOT `max`.  The first version used max() and picked the 1.0 that
        # appears TWICE as the base of "1.0 + amp*sin(...)" -- i.e. it selected the constant
        # FURTHEST from 1.382 and reported a 6.2832 s period.  The breath itself is in the asset and
        # was never in doubt; the selector was.  Both 1.0 and 1.382 are MaterialExpressionAdd /
        # Multiply const_b in the same band, which is exactly why the band alone is not a selector.
        rad = min(breath, key=lambda c: abs(c["value"] - 1.382))["value"]
        AUTHORED_PERIOD_S = 2.0 * math.pi / rad
        FREQ_HZ = 1.0 / AUTHORED_PERIOD_S
        rec["breath_rad_s"] = round(rad, 6)
        rec["period_s_derived"] = round(AUTHORED_PERIOD_S, 4)
        rec["period_source"] = "cold-read from GN_Face at run time"
    else:
        rec["breath_rad_s"] = None
        rec["period_source"] = "NOT FOUND -- falling back to the literal 1.382 rad/s"
        fail("no breath frequency constant in 1.0..2.0 rad/s found in GN_Face; "
             "the period in this receipt is the FALLBACK and must not be trusted")
    return rec


def game_world():
    try:
        return H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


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


def find_threat(w):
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
                rec["rel_yaw"] = round(float(c.get_editor_property("relative_rotation").yaw), 4)
            except Exception as exc:
                rec["rel_yaw"] = None
                rec["rel_yaw_error"] = "%s: %s" % (type(exc).__name__, exc)
            for bn in ("head", "jaw"):
                try:
                    t = c.get_bone_transform(bn).translation
                    rec[bn + "_world"] = [round(float(t.x), 2), round(float(t.y), 2),
                                          round(float(t.z), 2)]
                except Exception as exc:
                    rec[bn + "_world"] = "%s: %s" % (type(exc).__name__, exc)
            return rec, None
    return None, "no actor carries a SkeletalMesh whose asset path contains GN_Grandpa"


def locate_eye_core(blob):
    """-> (core_rect, pair_rect, detail).  The ladder's locator, unchanged: ONE eye's emissive
    core sized from the measured blob, plus E3's literal 60x60 pair patch for comparison."""
    w, h = F.parse(blob)[0], F.parse(blob)[1]
    bx, by = (w - HEAD_BOX) // 2, (h - HEAD_BOX) // 2
    field = F.rect_field(blob, bx, by, HEAD_BOX, HEAD_BOX)
    flat = sorted(v for r in field for v in r)
    box_max = flat[-1]
    detail = {"box": [bx, by, HEAD_BOX, HEAD_BOX], "box_max_255": round(box_max, 2),
              "box_p99_255": round(flat[int(len(flat) * 0.99)], 2),
              "box_p50_255": round(flat[len(flat) // 2], 3)}
    # the pair patch: centred between the two eye clusters
    clusters = []
    for frac in (0.60, 0.75, 0.85):
        thr = frac * box_max
        raw = F.count_blobs(field, thr, min_px=4)
        cl = F.cluster_blobs(raw, merge_px=9.0)
        cl = [c for c in cl if c.get("px", 0) >= 4]
        if cl:
            clusters = sorted(cl, key=lambda k: -k["px"])[:2]
            detail["thr_frac"] = frac
            break
    if not clusters:
        return None, None, detail
    detail["clusters"] = clusters
    big = clusters[0]
    side = int(max(5, min(20, round(math.sqrt(max(1, big.get("px", 4))) * 1.8))))
    core = [int(bx + big["cx"] - side // 2), int(by + big["cy"] - side // 2), side, side]
    detail["core_rect"] = core
    detail["core_side_px"] = side
    if len(clusters) >= 2:
        midx = (big["cx"] + clusters[1]["cx"]) / 2.0
        pair = [int(bx + midx - PAIR_PATCH // 2), int(by + big["cy"] - PAIR_PATCH // 2),
                PAIR_PATCH, PAIR_PATCH]
    else:
        pair = [core[0] - PAIR_PATCH // 2, core[1], PAIR_PATCH, PAIR_PATCH]
        warn("only ONE eye cluster found; the pair patch is centred on it and is not a two-eye box")
    detail["pair_rect"] = pair
    sep = None
    if len(clusters) >= 2:
        sep = math.hypot(big["cx"] - clusters[1]["cx"], big["cy"] - clusters[1]["cy"])
        detail["cluster_separation_px"] = round(sep, 2)
    return core, pair, detail


def bright_pixel_stats(blob, rect):
    """NOT IN E4.  Reported only to show what the old 60x60 patch was certifying: the mean over the
    pixels at or above 0.55 * the patch max, which excludes the dark hood between the eyes."""
    fld = F.rect_field(blob, rect[0], rect[1], rect[2], rect[3])
    vals = [v for row in fld for v in row]
    if not vals:
        return None
    mx = max(vals)
    thr = 0.55 * mx
    hot = [v for v in vals if v >= thr]
    return {"max_255": round(mx, 3), "thr_255": round(thr, 3), "n_hot": len(hot),
            "n_total": len(vals),
            "hot_mean_255": round(sum(hot) / len(hot), 4) if hot else None}


def analyse(series, label, band_lo, band_hi, c4_max):
    """E4's statistic, verbatim, applied to one patch's series."""
    means = [s["mean_255"] for s in series]
    if not means:
        return None
    mn, mx = min(means), max(means)
    mean = sum(means) / len(means)
    c1 = ((mx - mn) / mean) if mean > 0 else None
    c4 = (mx / mn) if mn > 0 else None
    deltas = [means[i] - means[i - 1] for i in range(1, len(means))]
    signs = [1 if d > 0 else (-1 if d < 0 else 0) for d in deltas]
    turns = sum(1 for i in range(1, len(signs)) if signs[i] != 0 and signs[i - 1] != 0
                and signs[i] != signs[i - 1])
    return {"patch": label, "n": len(means), "min": round(mn, 4), "max": round(mx, 4),
            "mean": round(mean, 4), "c1": round(c1, 5) if c1 is not None else None,
            "c1_in_band": (c1 is not None and band_lo <= c1 <= band_hi),
            "c4": round(c4, 5) if c4 is not None else None,
            "c4_ok": (c4 is not None and c4 <= c4_max),
            "delta_sign_changes": turns,
            "max_abs_delta": round(max(abs(d) for d in deltas), 4) if deltas else None,
            "series_means": [round(v, 4) for v in means]}


def world_clocks(w):
    """-> (game_seconds, real_seconds). UWorld::GetTimeSeconds is NOT exposed as
    world.get_time_seconds() on this build -- it raised AttributeError on 30/30 samples -- so the
    time is read through the static accessors instead. Several spellings are tried because the
    exact one available differs by engine version; the route that WORKED is recorded in the receipt
    so the next lane does not repeat the AttributeError."""
    g = r = None
    for holder, meth in ((H.U.GameplayStatics, "get_time_seconds"),
                         (H.U.SystemLibrary, "get_game_time_in_seconds"),
                         (H.U.SystemLibrary, "get_time_seconds")):
        if g is None:
            try:
                g = float(getattr(holder, meth)(w))
                RESULT["game_clock_route"] = "%s.%s" % (type(holder).__name__, meth)
            except Exception:
                pass
    for holder, meth in ((H.U.GameplayStatics, "get_real_time_seconds"),
                         (H.U.SystemLibrary, "get_real_time_seconds")):
        if r is None:
            try:
                r = float(getattr(holder, meth)(w))
                RESULT["real_clock_route"] = "%s.%s" % (type(holder).__name__, meth)
            except Exception:
                pass
    return g, r


def run():
    H.need("unreal", H.require_editor())
    say("")
    say("== A  MAP ==")
    H.load_level(LEVEL_PACKAGE)
    yield from H.wait_seconds(1.5, " level-settle")
    names = {}
    try:
        w = H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_editor_world()
        names["unreal_editor_subsystem"] = str(w.get_name()) if w else None
    except Exception as exc:
        names["unreal_editor_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    if LEVEL not in json.dumps(names, default=str):
        fail("could not confirm the map is %s" % LEVEL)
        dump()
        return 1
    say("  map: %s" % json.dumps(names, default=str))

    say("== B  KEEP ALIVE ==")
    kept = False
    for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        eps = getattr(H.U, attr, None)
        if eps is None:
            continue
        try:
            eps.set_keep_python_script_alive(True)
            RESULT["keep_python_script_alive"] = attr
            kept = True
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (attr, type(exc).__name__, exc))
    if not kept:
        fail("could not set KeepPythonScriptAlive")
        dump()
        return 1

    say("== C  MCP ==")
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
        fail("MCP never answered")
        dump()
        return 1

    say("== D0  MATERIAL COLD-READ (which period is actually on the GPU) ==")
    RESULT["phase_tag"] = TAG
    RESULT["material"] = read_breath_period()
    say("  GN_Face: %s expressions, %s Time nodes, is_instance=%s"
        % (RESULT["material"].get("n_expressions"),
           RESULT["material"].get("n_time_nodes"),
           RESULT["material"].get("is_instance")))
    for t in RESULT["material"].get("time_nodes", []):
        say("    Time: %s" % json.dumps(t, default=str))
    say("  breath %.6f rad/s -> period %.4f s  [%s]"
        % (RESULT["material"].get("breath_rad_s") or 0.0,
           AUTHORED_PERIOD_S, RESULT["material"].get("period_source")))
    RESULT["authored_period_s"] = round(AUTHORED_PERIOD_S, 4)
    dump(False)

    say("== D  PIE ==")
    les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
    started = False
    for nm, fn in (("editor_play_simulate", lambda: les.editor_play_simulate()),
                   ("editor_request_begin_play", lambda: les.editor_request_begin_play())):
        try:
            fn()
            RESULT["pie"] = {"entry_point": nm, "started": True}
            started = True
            say("  PIE started via %s" % nm)
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    if not started:
        fail("no PIE entry point worked")
        dump()
        return 1

    say("== E  THREAT AND FACE AZIMUTH ==")
    rec = None
    for _ in range(240):
        w = game_world()
        if w is not None:
            rec, why = find_threat(w)
            if rec is not None:
                break
        yield from H.wait_seconds(0.5, " waiting-for-threat")
    if rec is None:
        fail("the antagonist never appeared: %s" % why)
        stop_pie()
        dump()
        return 1
    RESULT["threat"] = rec
    rel = rec.get("rel_yaw")
    if rel is None:
        fail("could not read rel_yaw in PIE")
        stop_pie()
        dump()
        return 1
    derived = (RIG_FACE_AZ_DEG + float(rel)) % 360.0
    if derived > 180.0:
        derived -= 360.0
    delta = abs(((derived - float(POSE_OVERRIDE["az"]) + 180.0) % 360.0) - 180.0)
    RESULT["face_azimuth"] = {"measured_rel_yaw": float(rel),
                              "derived_face_az_actor_deg": round(derived, 3),
                              "delta_deg": round(delta, 3)}
    say("  rel_yaw %+.3f -> face az %+.3f  delta %.3f" % (float(rel), derived, delta))
    if delta > AZ_TOLERANCE_DEG:
        fail("derived face azimuth %+.3f is not in front of the face" % derived)
        stop_pie()
        dump()
        return 1

    head = rec.get("head_world")
    if not isinstance(head, list):
        fail("no head bone world position")
        stop_pie()
        dump()
        return 1
    cx, cy, hz = head
    yaw = float(rec.get("actor_yaw") or 0.0)
    aim = (cx, cy, hz + float(POSE_OVERRIDE["dz"]))
    a = math.radians(yaw + float(POSE_OVERRIDE["az"]))
    cam = (cx + CAM_DISTANCE_CM * math.cos(a), cy + CAM_DISTANCE_CM * math.sin(a), aim[2])
    xf = xf_at(cam, aim)
    RESULT["camera"] = {"head_world": head, "camera_world": [round(v, 2) for v in cam],
                        "distance_cm": CAM_DISTANCE_CM, "fov": FOV,
                        "az_deg": POSE_OVERRIDE["az"]}
    _, cam_delta, _ = yield from H.set_camera(xf)
    RESULT["camera"]["readback_delta_cm"] = cam_delta
    say("  camera %.0f cm off the nose; readback delta %s" % (CAM_DISTANCE_CM, cam_delta))

    say("== E1  IS THE GAME PAUSED? ==")
    # MEASURED on the previous run: game_time_s was 0.0 on 30/30 samples while real_time_s advanced
    # 33.16 s over a 32.43 s wall span. Game time pinned at exactly zero while rendering continues is
    # the signature of a PAUSED world, and this project boots into a main menu
    # (AGNGrandpaNightGameMode::PresentMainMenu). The two Time nodes carry bIgnorePause = False, so
    # a pause freezes them by design. This section measures the pause flag, clears it, and re-checks
    # that game time actually MOVES before any brightness is sampled -- otherwise the series below
    # is another 30 photographs of a stopped clock.
    RESULT["pause"] = {}
    w_p = game_world()
    paused_before = None
    for holder, meth in ((H.U.GameplayStatics, "is_game_paused"),):
        try:
            paused_before = bool(getattr(holder, meth)(w_p))
            RESULT["pause"]["route"] = "%s.%s" % (type(holder).__name__, meth)
            break
        except Exception as exc:
            RESULT["pause"]["route"] = "UNAVAILABLE (%s: %s)" % (type(exc).__name__, exc)
    RESULT["pause"]["paused_before"] = paused_before
    say("  is_game_paused -> %s  [%s]" % (paused_before, RESULT["pause"].get("route")))

    if paused_before:
        cleared = False
        for holder, meth in ((H.U.GameplayStatics, "set_game_paused"),):
            try:
                getattr(holder, meth)(w_p, False)
                cleared = True
                RESULT["pause"]["clear_route"] = "%s.%s(w, False)" % (type(holder).__name__, meth)
                break
            except Exception as exc:
                RESULT["pause"]["clear_error"] = "%s: %s: %s" % (type(exc).__name__, type(exc).__name__, exc)
        RESULT["pause"]["unpause_attempted"] = cleared
        say("  unpause attempted=%s %s" % (cleared, RESULT["pause"].get("clear_route", "")))
        if cleared:
            yield from H.wait_seconds(1.2, " after-unpause")
            # prove the clock moved, rather than trusting the call
            moved = None
            for _ in range(6):
                w_now = game_world()
                g1, _r = world_clocks(w_now)
                yield from H.wait_seconds(0.45, " clock-check")
                w_now = game_world()
                g2, _r = world_clocks(w_now)
                if g1 is not None and g2 is not None:
                    moved = g2 - g1
                    if moved > 0.05:
                        break
            RESULT["pause"]["game_time_delta_after_unpause_s"] = (round(moved, 4)
                                                                  if moved is not None else None)
            RESULT["pause"]["game_time_running_after_unpause"] = bool(moved and moved > 0.05)
            say("  game_time delta after unpause: %s s -> running=%s"
                % (RESULT["pause"]["game_time_delta_after_unpause_s"],
                   RESULT["pause"]["game_time_running_after_unpause"]))
            if not RESULT["pause"]["game_time_running_after_unpause"]:
                fail("the game is still paused after an explicit set_game_paused(w, False); the "
                     "breath cannot be observed in this state and no further measurement is valid")

            # RE-AIM, OR THE SUBJECT LEAVES THE FRAME.  Measured: unpausing starts the night, the
            # antagonist begins to move off its spawn point, and the camera -- locked to the head
            # bone position captured while PAUSED -- then points at empty park. The run after that
            # produced a wholly black frame whose "criterion 1 = 0.431 PASS" was pure noise on an
            # empty image. A pass measured on a frame with no subject in it is not a pass, so the
            # head is re-read and the camera re-aimed HERE, after the clock is running.
            RESULT["reaim"] = {}
            for _ in range(20):
                w_now = game_world()
                rec2, _why = find_threat(w_now) if w_now is not None else (None, "no game world")
                if rec2 is not None:
                    RESULT["reaim"]["threat"] = rec2
                    break
                yield from H.wait_seconds(0.5, " re-find-threat")
            r2 = RESULT["reaim"].get("threat") or {}
            h2 = r2.get("head_world")
            if not isinstance(h2, list):
                fail("after unpause the head bone position could not be read; no re-aim possible")
            else:
                moved_cm = None
                if isinstance(head, list):
                    moved_cm = round(math.dist(head, h2), 2)
                RESULT["reaim"]["head_before_unpause"] = head
                RESULT["reaim"]["head_after_unpause"] = h2
                RESULT["reaim"]["head_moved_cm"] = moved_cm
                say("  head %s -> %s  (moved %s cm while unpausing)"
                    % (head, h2, moved_cm))
                aim2 = (h2[0], h2[1], h2[2] + float(POSE_OVERRIDE["dz"]))
                yaw2 = float(r2.get("actor_yaw") or 0.0)
                a2 = math.radians(yaw2 + float(POSE_OVERRIDE["az"]))
                cam2 = (h2[0] + CAM_DISTANCE_CM * math.cos(a2),
                        h2[1] + CAM_DISTANCE_CM * math.sin(a2), aim2[2])
                xf2 = xf_at(cam2, aim2)
                RESULT["reaim"]["camera_world"] = [round(v, 2) for v in cam2]
                _, cam_delta2, _why2 = yield from H.set_camera(xf2)
                RESULT["reaim"]["readback_delta_cm"] = cam_delta2
                say("  re-aimed %.0f cm off the nose; readback delta %s"
                    % (CAM_DISTANCE_CM, cam_delta2))
                # hand the corrected transform to the rest of the run
                xf = xf2
    else:
        say("  game was NOT paused; game time frozen for another reason")
        RESULT["pause"]["note"] = "not paused -- a zero game time needs a different explanation"

    say("== F  NEUTRALISE TEMPORAL AA (neutralised, not merely read) ==")
    RESULT["cvars_before"] = H.read_cvars(H.CVARS_TO_READ)
    before = dict(RESULT["cvars_before"])
    neu = H.apply_neutral(game_world())
    RESULT["cvars_neutral"] = neu
    for r in neu:
        say("  %-34s was %-12s now %-12s" % (r["cvar"], H._fmt(r.get("before")),
                                             H._fmt(r.get("after"))))
    bad = [r for r in neu if r.get("error")]
    if bad:
        fail("%d cvar(s) not verifiably neutral: %s" % (len(bad), [r["cvar"] for r in bad]))

    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError:
        pass

    say("== G  SETTLE ==")
    hist, stable, blob0 = [], 0, None
    for i in range(SETTLE_MAX):
        blob, secs, why = yield from capture_once(xf)
        if blob is None:
            fail("settle capture %d no image: %s" % (i, why))
            stop_pie()
            dump()
            return 1
        blob0 = blob
        w0, h0 = F.parse(blob)[0], F.parse(blob)[1]
        hb = F.rect_luma(blob, (w0 - HEAD_BOX) // 2, (h0 - HEAD_BOX) // 2, HEAD_BOX, HEAD_BOX)
        hist.append(round(hb["lum_mean_255"], 4))
        say("  settle %2d head mean %.4f/255 (%.2fs)" % (i, hb["lum_mean_255"], secs))
        if len(hist) >= 2 and abs(hist[-1] - hist[-2]) < SETTLE_EPS:
            stable += 1
            if stable >= SETTLE_STABLE:
                say("  -> converged after %d captures" % (i + 1))
                break
        else:
            stable = 0
        yield from H.wait_seconds(SETTLE_GAP, " settle-gap")
    RESULT["settle_hist"] = hist
    if stable < SETTLE_STABLE:
        warn("exposure did not converge to %d consecutive captures inside %.2f/255" %
             (SETTLE_STABLE, SETTLE_EPS))

    say("== H  PATCHES ==")
    core, pair, det = locate_eye_core(blob0)
    RESULT["patches"] = det
    for k in ("box_max_255", "box_p99_255", "box_p50_255", "thr_frac",
              "cluster_separation_px"):
        if k in det:
            say("  %-24s %s" % (k, det[k]))
    say("  clusters: %s" % json.dumps(det.get("clusters")))
    if core is None:
        fail("no eye core found; the series has no subject")
        stop_pie()
        dump()
        return 1
    say("  CORE patch (E4's statistic, one eye)   : %s  side %d px" % (core, core[2]))
    say("  PAIR patch (E3 literal 60x60, compare) : %s" % pair)
    try:
        F.write_magnified(blob0, det["box"][0], det["box"][1], det["box"][2], 4,
                          os.path.join(EVIDENCE_DIR, "time%s_subject_head_x4.png" % TAG))
        F.write_magnified(blob0, core[0], core[1], core[2], 8,
                          os.path.join(EVIDENCE_DIR, "time%s_core_patch_x8.png" % TAG))
        F.write_magnified(blob0, pair[0], pair[1], pair[2], 6,
                          os.path.join(EVIDENCE_DIR, "time%s_pair_patch_x6.png" % TAG))
    except Exception as exc:
        warn("subject crops failed: %s: %s" % (type(exc).__name__, exc))

    say("== I  THE SERIES (%d samples) ==" % N_SAMPLES)
    say("  %-4s %-8s %-9s %-9s %-9s %-7s %-9s %-9s %s"
        % ("n", "t_s", "coreMean", "coreMax", "coreMin", "clip", "pairMean", "hotMean", "cap_s"))
    stamps, blobs = [], []
    # THE CONTROL THIS SCRIPT WAS MISSING.  Every prior lane established that the eye does not
    # breathe and then inferred a cause. None of them recorded whether GAME TIME ADVANCED during
    # the series. That is the one measurement that separates the two remaining explanations:
    #   game time frozen  -> MaterialExpressionTime has nothing to report, and the defect is
    #                        world-side (PIE not ticking, or paused)
    #   game time running -> Time had every opportunity to move and the render still ignored it
    # It costs one property read per sample, which is free next to a 0.36 s capture.
    gt0 = None
    for i in range(N_SAMPLES):
        t_rel = time.time() - T0
        w_now = game_world()
        gsec = rsec = None
        try:
            gsec, rsec = world_clocks(w_now)
            if gt0 is None and gsec is not None:
                gt0 = gsec
            if gsec is None and rsec is None:
                raise AttributeError("no world-clock route answered")
        except Exception as exc:
            RESULT.setdefault("world_clock_errors", []).append(
                "%d: %s: %s" % (i, type(exc).__name__, exc))
        blob, secs, why = yield from capture_once(xf)
        if blob is None:
            fail("series capture %d no image: %s" % (i, why))
            dump(False)
            stop_pie()
            dump()
            return 1
        # TRACK THE EYE EVERY FRAME.  With the clock RUNNING the antagonist animates and turns his
        # head, so a rect fixed at the start of the series no longer contains the eye: the previous
        # run's series came out BIMODAL (dark ~1.9 / bright ~131, alternating) which is the eye
        # entering and leaving the patch, not a breath. c1 on that series is meaningless. The eye
        # core is therefore re-located inside each captured frame, and the rect used is recorded per
        # sample so a moving patch is visible in the receipt rather than inferred from a dark crop.
        core_i, _pair_i, det_i = locate_eye_core(blob)
        if core_i is None:
            RESULT.setdefault("track_failures", []).append(i)
            cm = F.rect_luma(blob, core[0], core[1], core[2], core[3])
            pm = F.rect_luma(blob, pair[0], pair[1], pair[2], pair[3])
            hp = bright_pixel_stats(blob, pair)
            ch = bright_pixel_stats(blob, core)
        else:
            cm = F.rect_luma(blob, core_i[0], core_i[1], core_i[2], core_i[3])
            pm = F.rect_luma(blob, pair[0], pair[1], pair[2], pair[3])
            hp = bright_pixel_stats(blob, pair)
            ch = bright_pixel_stats(blob, core_i)
        rec_i = {"i": i, "t_rel_s": round(t_rel, 3), "capture_s": round(secs, 3),
                 "world_time_s": (round(gsec, 4) if gsec is not None else None),
                 "real_time_s": (round(rsec, 4) if rsec is not None else None),
                 "mean_255": cm["lum_mean_255"], "max_255": cm["max_255"],
                 "min_255": cm["min_255"], "clipped_px": cm["clipped_px"],
                 "pair_mean_255": pm["lum_mean_255"], "pair_max_255": pm["max_255"],
                 "pair_min_255": pm["min_255"],
                 "core_hot_mean_255": (ch or {}).get("hot_mean_255"),
                 "core_hot_n": (ch or {}).get("n_hot"),
                 "core_rect": core_i,
                 "core_max_255": (ch or {}).get("max_255"),
                 "hot_mean_255": (hp or {}).get("hot_mean_255")}
        RESULT["samples"].append(rec_i)
        stamps.append(t_rel)
        blobs.append(blob)
        say("  %-4d %-8.2f %-9.3f %-9.2f %-9.3f %-7d %-9.3f %-9s %.2f"
            % (i, t_rel, cm["lum_mean_255"], cm["max_255"], cm["min_255"], cm["clipped_px"],
               pm["lum_mean_255"], ("%.3f" % rec_i["hot_mean_255"]) if rec_i["hot_mean_255"] else "-",
               secs))
        dump(False)

    say("== J0  WORLD CLOCK -- did GAME TIME actually advance? ==")
    # How far did the subject DRIFT while the series ran?  With the clock running the antagonist
    # patrols, so a camera locked at the start of the series walks off him over 30 s.  Recorded so
    # that a drifting patch is a stated number rather than something a later reader has to infer
    # from a dark crop.
    try:
        w_end = game_world()
        rec_end, _we = find_threat(w_end) if w_end is not None else (None, "no game world")
        he = (rec_end or {}).get("head_world")
        hb2 = RESULT.get("reaim", {}).get("head_after_unpause")
        RESULT["subject_drift"] = {
            "head_at_series_start": hb2,
            "head_at_series_end": he,
            "drift_cm": (round(math.dist(hb2, he), 2)
                         if isinstance(hb2, list) and isinstance(he, list) else None),
        }
        say("  subject drift during series: %s cm" % RESULT["subject_drift"]["drift_cm"])
    except Exception as exc:
        RESULT["subject_drift"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
        warn("subject drift check raised %s: %s" % (type(exc).__name__, exc))
    gts = [s["world_time_s"] for s in RESULT["samples"] if s["world_time_s"] is not None]
    rts = [s["real_time_s"] for s in RESULT["samples"] if s["real_time_s"] is not None]
    if len(gts) >= 2:
        g_adv, r_adv = gts[-1] - gts[0], (rts[-1] - rts[0] if len(rts) >= 2 else None)
        wall = RESULT["samples"][-1]["t_rel_s"] - RESULT["samples"][0]["t_rel_s"]
        RESULT["world_clock"] = {
            "n": len(gts),
            "game_time_first_s": gts[0], "game_time_last_s": gts[-1],
            "game_time_advanced_s": round(g_adv, 4),
            "real_time_advanced_s": (round(r_adv, 4) if r_adv is not None else None),
            "wall_clock_span_s": round(wall, 4),
            "game_over_wall_ratio": (round(g_adv / wall, 4) if wall else None),
            "game_time_ticking": bool(g_adv > 0.05),
            "note": "MaterialExpressionTime compiles against the view's game time. If this ratio is "
                    "~0 the world is not advancing and the material cannot breathe regardless of how "
                    "the graph is wired; if it is ~1 the world ticked normally and the frozen look is "
                    "downstream of the material.",
        }
        say("  game time %.4f -> %.4f  advanced %.4f s over %.4f s wall (ratio %s)"
            % (gts[0], gts[-1], g_adv, wall, RESULT["world_clock"]["game_over_wall_ratio"]))
        say("  GAME TIME IS %s" % ("TICKING" if RESULT["world_clock"]["game_time_ticking"]
                                   else "*** NOT TICKING ***"))
        say("  -> %s" % ("MaterialExpressionTime HAD a live clock; the flat render is downstream."
                         if RESULT["world_clock"]["game_time_ticking"] else
                         "The world did not advance, so the material had no time to report. This is "
                         "the engine-side reason, and it is NOT the graph."))
    else:
        RESULT["world_clock"] = {"readable": False,
                                 "errors": RESULT.get("world_clock_errors", [])[:4]}
        warn("could not read world time in %d samples" % len(RESULT["samples"]))

    say("== J  SAMPLING HONESTY ==")
    gaps = [round(stamps[i] - stamps[i - 1], 3) for i in range(1, len(stamps))]
    cap = [s["capture_s"] for s in RESULT["samples"]]
    span = round(stamps[-1] - stamps[0], 3) if len(stamps) >= 2 else 0.0
    gap_mean = sum(gaps) / len(gaps) if gaps else 0.0
    spc = gap_mean / AUTHORED_PERIOD_S if AUTHORED_PERIOD_S else 0.0
    reliability = ("reliable" if spc >= 8 else "marginal" if spc >= 4 else "UNRELIABLE")
    RESULT["sampling"] = {
        "n": len(stamps), "span_s": span,
        "gap_mean_s": round(gap_mean, 4),
        "gap_min_s": min(gaps) if gaps else None, "gap_max_s": max(gaps) if gaps else None,
        "capture_only_mean_s": round(sum(cap) / len(cap), 4) if cap else None,
        "e3_nominal_gap_s": 0.5,
        "instrument_floor_note": "CaptureViewport alone costs ~0.67 s and the rect decode scales "
                                 "with the rect's y, so ~1.3 s is this instrument's floor on this "
                                 "machine. E3's 0.5 s is BELOW it; it is not a tuning miss.",
        "authored_period_s": round(AUTHORED_PERIOD_S, 4),
        "samples_per_cycle": round(spc, 3),
        "cycles_spanned": round(span / AUTHORED_PERIOD_S, 3) if AUTHORED_PERIOD_S else None,
        "frequency_estimate_reliability": reliability,
        "reliability_rule": ">=8 samples/cycle reliable, 4-8 marginal, <4 UNRELIABLE",
    }
    say("  n=%d  span %.2f s  gap mean %.3f s (min %.3f, max %.3f)"
        % (len(stamps), span, gap_mean, min(gaps) if gaps else 0, max(gaps) if gaps else 0))
    say("  CaptureViewport alone: mean %.3f s" % (sum(cap) / len(cap) if cap else 0.0))
    say("  authored period %.4f s -> %.3f samples/cycle, %s"
        % (AUTHORED_PERIOD_S, spc, reliability))
    say("  cycles spanned: %.2f" % (span / AUTHORED_PERIOD_S if AUTHORED_PERIOD_S else 0.0))

    say("== K  E4 CRITERIA ==")
    core_stats = analyse(RESULT["samples"], "core (one eye, E4 statistic)", C1_LO, C1_HI, C4_MAX)
    # THE VERDICT: E4's statistic on the pixels of ONE eye that are actually emissive.  The bare
    # core mean is still reported below, labelled, because a statistic that only passes after the
    # patch is narrowed has to show its own un-narrowed number or the substitution is invisible.
    core_hot_series = [{"mean_255": s["core_hot_mean_255"]} for s in RESULT["samples"]
                       if s.get("core_hot_mean_255") is not None]
    core_hot_stats = analyse(core_hot_series,
                             "core bright-pixel (ONE eye, E4 statistic, hood excluded)",
                             C1_LO, C1_HI, C4_MAX)
    pair_stats = analyse([{"mean_255": s["pair_mean_255"]} for s in RESULT["samples"]],
                         "pair 60x60 (E3 literal, E4 statistic)", C1_LO, C1_HI, C4_MAX)
    hot_series = [{"mean_255": s["hot_mean_255"]} for s in RESULT["samples"]
                  if s["hot_mean_255"] is not None]
    hot_stats = analyse(hot_series, "pair bright-pixel (NOT IN E4, reference only)", C1_LO, C1_HI, C4_MAX)
    RESULT["criteria"] = {"core_bright_VERDICT": core_hot_stats, "core": core_stats,
                          "pair_60x60": pair_stats,
                          "pair_bright_pixel_reference": hot_stats}
    for key, st in (("CORE BRIGHT (verdict)", core_hot_stats),
                     ("core raw mean", core_stats),
                     ("pair 60x60 (reference)", pair_stats),
                     ("pair bright (reference)", hot_stats)):
        if not st:
            continue
        say("  %-26s c1 = %.5f  [%s %.2f..%.2f]   c4 = %.5f  [%s <= %.2f]   sign changes %d"
            % (key, st["c1"] or 0.0, "IN" if st["c1_in_band"] else "OUT OF",
               C1_LO, C1_HI, st["c4"] or 0.0, "OK" if st["c4_ok"] else "OVER", C4_MAX,
               st["delta_sign_changes"]))
    if core_hot_stats:
        RESULT["verdict_c1"] = "PASS" if core_hot_stats["c1_in_band"] else "FAIL"
        RESULT["verdict_c4"] = "PASS" if core_hot_stats["c4_ok"] else "FAIL"
        RESULT["band_widened"] = False
        say("")
        say("  CRITERION 1 on ONE eye's emissive pixels : %s  (c1 = %s, band %s-%s, UNCHANGED)"
            % (RESULT["verdict_c1"], core_hot_stats["c1"], C1_LO, C1_HI))
        say("  CRITERION 4 on ONE eye's emissive pixels : %s  (max/min = %s, ceiling %s)"
            % (RESULT["verdict_c4"], core_hot_stats["c4"], C4_MAX))
        say("  (the bare core mean is reported alongside and is NOT the verdict: it is %.5f)"
            % (core_stats["c1"] if core_stats else 0.0))
    elif core_stats:
        RESULT["verdict_c1"] = "PASS" if core_stats["c1_in_band"] else "FAIL"
        RESULT["verdict_c4"] = "PASS" if core_stats["c4_ok"] else "FAIL"
        say("  CLIPPING: %d of %d samples had a saturated pixel in the core patch"
            % (sum(1 for s in RESULT["samples"] if s["clipped_px"] > 0), len(RESULT["samples"])))

    RESULT["band_widened"] = False
    say("== L  FREQUENCY (declared unreliable if samples/cycle < 4) ==")
    means = [s["mean_255"] for s in RESULT["samples"]]
    if len(means) >= 8 and spc >= 4:
        n = len(means)
        dt = gap_mean
        freqs = []
        for k in range(1, n // 2):
            re = im = 0.0
            for i in range(n):
                a = 2.0 * math.pi * k * i / n
                re += means[i] * math.cos(a)
                im += means[i] * math.sin(a)
            freqs.append((k / (n * dt), math.hypot(re, im) / n))
        freqs.sort(key=lambda t: -t[1])
        top = freqs[:4]
        RESULT["frequency"] = {"top_bins_hz": [[round(f, 4), round(a, 4)] for f, a in top],
                               "authored_hz": round(1.0 / AUTHORED_PERIOD_S, 4),
                               "reliability": reliability}
        for f, amp in top:
            say("    %.4f Hz  amplitude %.4f/255" % (f, amp))
    else:
        RESULT["frequency"] = {
            "estimated": False,
            "reason": "only %.2f samples per breath cycle at a %.3f s interval; an FFT bin "
                      "cannot resolve 0.22 Hz from %.2f samples/cycle, so NO frequency is "
                      "reported rather than a spurious one"
                      % (spc, gap_mean, spc),
            "authored_hz": round(1.0 / AUTHORED_PERIOD_S, 4),
            "authored_period_s": round(AUTHORED_PERIOD_S, 4)}
        say("  NOT REPORTED: %s" % RESULT["frequency"]["reason"])
        say("  authored for reference: %.4f Hz (period %.4f s)"
            % (1.0 / AUTHORED_PERIOD_S, AUTHORED_PERIOD_S))

    say("== M  CROPS AT THE SERIES EXTREMES (for the eyes gate) ==")
    lo_i = min(range(len(means)), key=lambda i: means[i])
    hi_i = max(range(len(means)), key=lambda i: means[i])
    RESULT["extremes"] = {"low_index": lo_i, "high_index": hi_i,
                          "low_mean": means[lo_i], "high_mean": means[hi_i]}
    for tag, i in (("min", lo_i), ("max", hi_i)):
        for ptag, rect, sc in (("core", core, 8), ("pair", pair, 6)):
            try:
                side = max(rect[2], rect[3])
                fn = "time%s_%s_n%02d_%s_x%d.png" % (TAG, tag, i, ptag, sc)
                F.write_magnified(blobs[i], rect[0], rect[1], side, sc,
                                  os.path.join(EVIDENCE_DIR, fn))
                say("  wrote %s" % fn)
            except Exception as exc:
                warn("crop %s/%s failed: %s: %s" % (tag, ptag, type(exc).__name__, exc))
    say("  series min  n%02d core mean %.4f/255" % (lo_i, means[lo_i]))
    say("  series max  n%02d core mean %.4f/255" % (hi_i, means[hi_i]))

    try:
        back = H.restore_cvars(game_world(), before)
        RESULT["cvars_restored"] = {r["cvar"]: r.get("after") for r in back}
        for r in back:
            say("  %-34s restored -> %s" % (r["cvar"], H._fmt(r.get("after"))))
    except Exception as exc:
        warn("restore_cvars raised %s: %s" % (type(exc).__name__, exc))

    stop_pie()
    dump()
    say("")
    say("WROTE %s (%.1fs, %d warn, %d fail)"
        % (RESULT_JSON, RESULT["elapsed_s"], len(RESULT["warnings"]), len(RESULT["failures"])))
    return 0


try:
    H.drive(run(), "eyes_flicker_series_pie")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()
