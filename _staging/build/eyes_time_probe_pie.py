# -*- coding: utf-8 -*-
r"""
eyes_time_probe_pie.py -- DECIDE whether the material's Time node advances AT ALL in this render.

==========================================================================================
WHY THIS RUN EXISTS
==========================================================================================
    After the breath was authored, a 28-sample series over 6.38 authored cycles at a real 1.075 s
    interval came back FLAT on every patch:

        core (one eye)      mean 66.73 .. 68.37/255   c1 = 0.024
        bright-pixel        mean 189.1 .. 193.4/255   c1 = 0.022
        pair 60x60          mean 3.74 .. 6.13/255     c1 = 0.436   (the LEVEL's mask lighting)

    4.23 samples per cycle over 6.38 cycles is MARGINAL but not hopeless, so undersampling does not
    explain a completely flat series.  And there is a much sharper clue than either:

        the flat core mean is 66.7-68.4/255.  The emissive ladder measured, for the authored base of
        4.0:  multiplier 1.00 -> 67.33/255   multiplier 1.45 -> 75.48/255

    so the render is sitting at multiplier ~1.00, which is exactly what
        1.0 + 0.42*sin(1.382*t) + 0.03*sin(45.87*t)
    evaluates to at t = 0 for BOTH sines.  The graph's own constants are present in the saved asset
    (cold-read confirms envelope [0.55, 1.45] and root f(0)=4.0 vs f(T/4)=5.79), and any of the six
    possible wirings of {breath sum, 0.55, 1.45} onto {Min, Max, Input} computes the same
    clamp(breath, 0.55, 1.45) -- so the wiring cannot be the cause either.

    That leaves one explanation that fits every number: the material's Time input reads a CONSTANT
    ZERO in this render.  This script tests it directly instead of arguing about it.

==========================================================================================
THE EXPERIMENT
==========================================================================================
    Retune the breath frequency from 1.382 rad/s to PROBE_W = 0.30 rad/s -- a 20.94 s period, five
    times slower than the authored breath.  Then a Time that is advancing produces a multiplier of

        m(t) = 1.0 + 0.42*sin(0.30*t)

    which over the ~15 s probe is a huge, unmistakable signature: it climbs to +1.42 at t = 5.2 s,
    returns through 1.0 at t = 10.5 s, and falls to 0.59 at t = 15 s.  Against the ladder's measured
    transfer (about 18 luma per unit multiplier near base 4.0) that is roughly +7 luma then -7 luma,
    several times the +-1.6 luma of run-to-run noise the flat series showed.

        Time advances  -> the core mean traces that curve.  The breath is alive and the defect is
                          the SAMPLING RATE or the sample PHASE, not the material.
        Time frozen    -> the core mean stays flat at ~67.  The material's time input is dead, and
                          no amount of re-sampling or re-authoring the amplitude will ever show a
                          flicker, because a constant multiplied by anything is still constant.

    Then RESTORE 1.382 and save, so the asset is left exactly as authored even if the probe is the
    thing that fails.  The before/after value of the frequency constant is read back and printed.

    This script WRITES /Game/GN_Character/GN_Face twice, by design.  BP_Threat is not touched.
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
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_time_probe")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_time_probe_pie_result.json")
CKPT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_time_probe_pie_checkpoint.json")
MAT_PATH = "/Game/GN_Character/GN_Face"

AUTHORED_W = 1.382          # rad/s -- the authored value, restored at the end
PROBE_W = 0.30              # rad/s -- period 20.94 s, five times slower
PROBE_N = 15                # samples; ~16 s at this instrument's ~1.07 s floor
BREATH_AMP = 0.42
BASE = 4.0
PROBE_PERIOD = 2.0 * math.pi / PROBE_W

LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}
RIG_FACE_AZ_DEG = 90.0
CAM_DISTANCE_CM = 150.0
FOV = 60.0
HEAD_BOX = 200
SETTLE_STABLE = 3
SETTLE_EPS = 0.15
SETTLE_MAX = 14
SETTLE_GAP = 0.7

T0 = time.time()
ROWS = []
RESULT = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "probe_w_rad_s": PROBE_W, "probe_period_s": round(PROBE_PERIOD, 4),
          "authored_w_rad_s": AUTHORED_W,
          "expected_multiplier_formula": "1.0 + %.2f*sin(%.2f*t)" % (BREATH_AMP, PROBE_W),
          "samples": [], "warnings": [], "failures": []}


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[TIMEPROBE] %s" % m)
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
        with open(RESULT_JSON if final else CKPT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=1, default=str)
    except Exception:
        say("could not write receipt: %s" % traceback.format_exc())


def num(v, d=None):
    try:
        return float(v)
    except Exception:
        return d


def breath_freq_multiply(mat, fn):
    """-> the live Multiply whose const_b is the breath frequency, or None."""
    MP = getattr(unreal, "MaterialProperty")
    root = fn.get_material_property_input_node(mat, getattr(MP, "MP_EMISSIVE_COLOR"))
    if root is None:
        return None

    def rec(node, depth=0):
        if node is None or depth > 24:
            return None
        cn = type(node).__name__
        if cn == "MaterialExpressionMultiply":
            cb = num(node.get_editor_property("const_b"))
            if cb is not None and abs(cb - AUTHORED_W) < 0.02:
                return node
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            hit = rec(c, depth + 1)
            if hit is not None:
                return hit
        return None

    return rec(root)


def set_w(mat, fn, value):
    node = breath_freq_multiply(mat, fn)
    if node is None:
        return None, "the breath frequency Multiply (const_b %.3f) was not found" % AUTHORED_W
    before = num(node.get_editor_property("const_b"))
    node.set_editor_property("const_b", float(value))
    fn.recompile_material(mat)
    ok = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)
    return (before, num(node.get_editor_property("const_b")), ok), None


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
            rec = {"actor": str(a.get_name()), "world": str(w.get_name()),
                   "actor_yaw": round(float(a.get_actor_rotation().yaw), 3)}
            try:
                rec["rel_yaw"] = round(float(c.get_editor_property("relative_rotation").yaw), 4)
            except Exception:
                rec["rel_yaw"] = None
            try:
                t = c.get_bone_transform("head").translation
                rec["head_world"] = [round(float(t.x), 2), round(float(t.y), 2), round(float(t.z), 2)]
            except Exception as exc:
                rec["head_world"] = "%s: %s" % (type(exc).__name__, exc)
            return rec, None
    return None, "no GN_Grandpa skeletal mesh in the PIE world"


def locate_core(blob):
    w, h = F.parse(blob)[0], F.parse(blob)[1]
    bx, by = (w - HEAD_BOX) // 2, (h - HEAD_BOX) // 2
    field = F.rect_field(blob, bx, by, HEAD_BOX, HEAD_BOX)
    flat = sorted(v for r in field for v in r)
    box_max = flat[-1]
    for frac in (0.60, 0.75, 0.85):
        cl = [c for c in F.cluster_blobs(F.count_blobs(field, frac * box_max, min_px=4),
                                          merge_px=9.0) if c.get("px", 0) >= 4]
        if cl:
            big = max(cl, key=lambda k: k.get("px", 0))
            side = int(max(5, min(20, round(math.sqrt(max(1, big.get("px", 4))) * 1.8))))
            rect = [int(bx + big["cx"] - side // 2), int(by + big["cy"] - side // 2), side, side]
            return rect, {"box_max_255": round(box_max, 2), "thr_frac": frac,
                          "cluster": big, "side": side}
    return None, {"box_max_255": round(box_max, 2), "error": "no cluster"}


def hot_mean(blob, rect):
    fld = F.rect_field(blob, rect[0], rect[1], rect[2], rect[3])
    vals = [v for r in fld for v in r]
    if not vals:
        return None
    thr = 0.55 * max(vals)
    hot = [v for v in vals if v >= thr]
    return (sum(hot) / len(hot)) if hot else None


def run():
    fn = getattr(unreal, "MaterialEditingLibrary", None)
    if fn is None:
        fail("MaterialEditingLibrary not exposed")
        dump()
        return 1
    mat = unreal.load_asset(MAT_PATH)
    if mat is None:
        fail("could not load %s" % MAT_PATH)
        dump()
        return 1

    restored = False
    try:
        say("== A  RETUNE THE BREATH TO A 5x SLOWER PERIOD ==")
        rec, err = set_w(mat, fn, PROBE_W)
        if rec is None:
            fail("could not retune: %s" % err)
            dump()
            return 1
        before_w, after_w, save_ok = rec
        RESULT["retune"] = {"const_b_before": before_w, "const_b_after": after_w,
                            "saved": bool(save_ok), "probe_w": PROBE_W}
        say("  breath frequency const_b %.6f -> %.6f   save=%r" % (before_w, after_w, save_ok))
        say("  probe period = 2*pi/%.2f = %.3f s" % (PROBE_W, PROBE_PERIOD))
        say("  expected multiplier m(t) = 1.0 + %.2f*sin(%.2f*t):" % (BREATH_AMP, PROBE_W))
        for t in (0.0, 2.6, 5.2, 7.9, 10.5, 13.1, 15.7):
            say("     t=%5.1f s -> m = %.4f" % (t, 1.0 + BREATH_AMP * math.sin(PROBE_W * t)))
        dump(False)

        say("== B  PIE ==")
        H.need("unreal", H.require_editor())
        H.load_level(LEVEL_PACKAGE)
        yield from H.wait_seconds(1.5, " level-settle")
        kept = False
        for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
            eps = getattr(H.U, attr, None)
            if eps is None:
                continue
            try:
                eps.set_keep_python_script_alive(True)
                kept = True
                break
            except Exception:
                continue
        if not kept:
            fail("could not set KeepPythonScriptAlive")
            return 1

        H.MCP = H.McpClient()
        connected = False
        for _ in range(H.MCP_REACH_ATTEMPTS):
            try:
                t = H.MCP.connect_beg()
                sid = yield from H.wait_ticket(t)
                yield from H.wait_ticket(H.MCP.initialized_beg(sid))
                H.MCP.session_id = sid
                connected = True
                break
            except Exception:
                yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
        if not connected:
            fail("MCP never answered")
            return 1

        les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
        started = False
        for nm, f2 in (("editor_play_simulate", lambda: les.editor_play_simulate()),
                       ("editor_request_begin_play", lambda: les.editor_request_begin_play())):
            try:
                f2()
                started = True
                say("  PIE started via %s" % nm)
                break
            except Exception as exc:
                say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
        if not started:
            fail("no PIE entry point worked")
            return 1

        rec2 = None
        for _ in range(240):
            w = game_world()
            if w is not None:
                rec2, why = find_threat(w)
                if rec2 is not None:
                    break
            yield from H.wait_seconds(0.5, " waiting-for-threat")
        if rec2 is None:
            fail("no antagonist: %s" % why)
            stop_pie()
            return 1
        RESULT["threat"] = rec2
        say("  %s  head=%s" % (rec2["actor"], rec2.get("head_world")))
        head = rec2.get("head_world")
        if not isinstance(head, list):
            fail("no head bone world position")
            stop_pie()
            return 1
        cx, cy, hz = head
        yaw = float(rec2.get("actor_yaw") or 0.0)
        aim = (cx, cy, hz + float(POSE_OVERRIDE["dz"]))
        a = math.radians(yaw + float(POSE_OVERRIDE["az"]))
        cam = (cx + CAM_DISTANCE_CM * math.cos(a), cy + CAM_DISTANCE_CM * math.sin(a), aim[2])
        xf = xf_at(cam, aim)
        _, cam_delta, _ = yield from H.set_camera(xf)
        say("  camera readback delta %s" % cam_delta)

        before_cvars = dict(H.read_cvars(H.CVARS_TO_READ))
        neu = H.apply_neutral(game_world())
        for r in neu:
            say("  %-32s %s -> %s" % (r["cvar"], H._fmt(r.get("before")), H._fmt(r.get("after"))))
        RESULT["cvars_neutral"] = neu

        try:
            os.makedirs(EVIDENCE_DIR, exist_ok=True)
        except OSError:
            pass

        say("== C  SETTLE ==")
        hist, stable, blob0 = [], 0, None
        for i in range(SETTLE_MAX):
            blob, secs, why2 = yield from capture_once(xf)
            if blob is None:
                fail("settle capture %d no image: %s" % (i, why2))
                stop_pie()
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
        if stable < SETTLE_STABLE:
            warn("exposure did not converge to %d captures inside %.2f/255" % (SETTLE_STABLE, SETTLE_EPS))

        core, det = locate_core(blob0)
        RESULT["core"] = det
        if core is None:
            fail("no eye core found")
            stop_pie()
            return 1
        say("  core patch %s  (box max %s, thr frac %s)"
            % (core, det.get("box_max_255"), det.get("thr_frac")))

        say("== D  THE PROBE SERIES (%d samples, period %.2f s) ==" % (PROBE_N, PROBE_PERIOD))
        say("  %-4s %-8s %-10s %-10s %-10s %s"
            % ("n", "t_s", "coreMean", "hotMean", "m_expected", "cap_s"))
        t_start = time.time()
        for i in range(PROBE_N):
            t_rel = time.time() - T0
            blob, secs, why3 = yield from capture_once(xf)
            if blob is None:
                fail("probe capture %d no image: %s" % (i, why3))
                dump(False)
                stop_pie()
                return 1
            cm = F.rect_luma(blob, core[0], core[1], core[2], core[3])
            hm = hot_mean(blob, core)
            # the probe's t is measured from PIE start, which we approximate by the first sample
            m_exp = None
            RESULT["samples"].append({"i": i, "t_rel_s": round(t_rel, 3),
                                      "core_mean_255": cm["lum_mean_255"],
                                      "core_max_255": cm["max_255"],
                                      "core_clipped_px": cm["clipped_px"],
                                      "hot_mean_255": round(hm, 4) if hm else None,
                                      "capture_s": round(secs, 3)})
            say("  %-4d %-8.2f %-10.3f %-10s %-10s %.2f"
                % (i, t_rel, cm["lum_mean_255"], ("%.3f" % hm) if hm else "-", "-", secs))
            dump(False)

        say("== E  DID THE MULTIPLIER MOVE? ==")
        cm_vals = [s["core_mean_255"] for s in RESULT["samples"]]
        mn, mx = min(cm_vals), max(cm_vals)
        mean = sum(cm_vals) / len(cm_vals)
        span_frac = ((mx - mn) / mean) if mean else 0.0
        RESULT["observed"] = {"min": round(mn, 4), "max": round(mx, 4), "mean": round(mean, 4),
                              "span_over_mean": round(span_frac, 5),
                              "first": round(cm_vals[0], 4), "last": round(cm_vals[-1], 4),
                              "d_first_last": round(cm_vals[-1] - cm_vals[0], 4)}
        say("  core mean over %d samples: min %.3f  max %.3f  mean %.3f  span/mean %.5f"
            % (len(cm_vals), mn, mx, mean, span_frac))
        say("  first %.3f -> last %.3f  (delta %+.3f/255)" % (cm_vals[0], cm_vals[-1],
                                                              cm_vals[-1] - cm_vals[0]))
        # The ladder measured ~18 luma per unit multiplier near base 4.0, and the probe's
        # multiplier swings 1.42 -> 0.59, i.e. 0.83 units, worth roughly 15 luma.  Anything above a
        # few luma is therefore unambiguous.
        moved = span_frac > 0.05
        RESULT["verdict_time_advances"] = bool(moved)
        RESULT["verdict_basis"] = ("core span/mean %.5f over a probe whose multiplier is designed "
                                   "to swing 0.83 units (~15 luma at the ladder's measured "
                                   "transfer). Above 0.05 is unambiguous." % span_frac)
        say("")
        say("  TIME ADVANCES IN THIS RENDER : %s" % ("YES" if moved else "NO"))
        say("  %s" % RESULT["verdict_basis"])
        if not moved:
            say("")
            say("  => The emissive is multiplied by a CONSTANT. The breath cannot flicker at any")
            say("     amplitude and no re-sampling will ever show it. The defect is the material's")
            say("     TIME input, not the authored amplitudes.")

        try:
            back = H.restore_cvars(game_world(), before_cvars)
            RESULT["cvars_restored"] = {r["cvar"]: r.get("after") for r in back}
            for r in back:
                say("  %-32s restored -> %s" % (r["cvar"], H._fmt(r.get("after"))))
        except Exception as exc:
            warn("restore_cvars raised %s: %s" % (type(exc).__name__, exc))
        stop_pie()
        return 0
    finally:
        # ALWAYS restore the authored frequency, even on failure -- the asset must be left as
        # authored, and a probe that leaves a 5x-slowed breath behind is worse than no probe.
        try:
            rec3, err3 = set_w(mat, fn, AUTHORED_W)
            if rec3 is not None:
                restored = True
                say("== F  RESTORED the authored breath frequency ==")
                say("  const_b %.6f -> %.6f   save=%r" % (rec3[0], rec3[1], rec3[2]))
                RESULT["restore"] = {"const_b_before": rec3[0], "const_b_after": rec3[1],
                                     "saved": bool(rec3[2])}
            else:
                fail("could not restore the authored frequency: %s" % err3)
        except Exception as exc:
            fail("restore raised %s: %s" % (type(exc).__name__, exc))
        RESULT["restored"] = restored
        dump()


try:
    H.drive(run(), "eyes_time_probe_pie")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()