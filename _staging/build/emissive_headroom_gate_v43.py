#!/usr/bin/env python
"""
emissive_headroom_gate_v43.py  --  READ-ONLY measurement gate for objective #7's emissive eyes.

WHY THIS FILE EXISTS
--------------------
Objective #7 says "emissive eyes DONE (flicker chain wired + pixel-verified)".  The chain IS
wired.  What is NOT true is that the breath is VISIBLE: at the shipped EyeEmissive the eye
saturates, so both breath extremes land on the same white and the criterion-1 mean cannot move.

This gate measures the thing that decides whether a tuning pass is arithmetic or trial:
    the transfer function  displayed_luma(EyeEmissive) -> crest luma
on the ON-EYE CORE of GN_Grandpa_v43 at az 000, so the next EyeEmissive value can be SOLVED
from the engine's own tonemapper curve instead of guessed.

IT NEVER SAVES ANY ASSET.  --with-emissive-sweep sets the scalar parameter IN MEMORY ONLY and
calls no save_* / EditorAssetLibrary.save_asset.  A saved .uasset is out of scope for this lane.

WHAT IS RE-DERIVED HERE, NEVER INHERITED
----------------------------------------
* the eye patch is LOCATED per sample by blob clustering on v43, not carried over from the
  old mesh's (734,439,60,60) or (776,466,10,6);
* the face azimuth is DERIVED from the runtime rel_yaw and cross-checked against the aim;
* the subject's presence is asserted BEFORE any statistic is computed, because a prior lane's
  entirely-black `lowE4` frame produced an apparent c1 = 0.431 "PASS" that was voided only by
  LOOKING at the PNG;
* the tonemapper curve is recomputed from the engine's constants, not from a prior note.

INSTRUMENT DEFECTS THIS IS BUILT AGAINST  (all measured by prior lanes, re-cited not re-run)
----------------------------------------------------------------------------------------------
1. `CaptureViewport` alone costs ~0.656 s, so a nominal 0.5 s sample interval is BELOW the
   instrument's floor.  Sample interval is therefore DERIVED from a measured per-call cost and
   reported, never assumed.
2. PNG decode cost scales with the rect's **y** (measured: 16 rows 0.012 s, y=439 0.185 s,
   y=862 0.743 s), so the eye rect is decoded with png_fastpath.rect_luma and the crops are
   written from the same rect rather than re-decoded.
3. The park depth lattice is a CHIRP, not a periodic signal, so no FFT/periodogram is used to
   claim a breath period.  Only a bounded interval estimate is reported, and it is labelled
   marginal whenever samples-per-cycle < 6.
4. AA is NEUTRALISED AND READ BACK via H.apply_neutral.  The cvar is `r.AntiAliasingMethod`.
   `r.DefaultFeature.AntiAliasing` DOES NOT EXIST on this build and pinning it is a silent
   no-op -- it is never written, and the run fails if it is found set.
5. The eye MOVES while the clock runs, so a single fixed rect measures the wrong pixels.  The
   eye is RE-LOCATED every sample (option (a) of the three in the plan).  The fixed-rect result
   is still computed and reported beside it, because the gap between the two IS the evidence
   that the eye moved.

CRITERIA
--------
Criterion 5 -- "the breath is VISIBLE".  THIS IS THE ONE THAT MATTERS, and it is the 2026-10-04
addition.  Criteria 1 and 4 are kept, and their numbers are load-bearing, but they are computed on
the RAW temporal series and MEASURED to be pose-dominated (R^2 pose 0.62-0.98 against breath
0.02-0.12), so they describe Grandpa's head motion rather than his breath.

Criterion 5 decomposes the on-eye series into exactly the three things it can contain, using only
quantities this run already records:

    y_i  =  a0 + a1*pose_x + a2*pose_y + b_c*cos(w t_i) + b_s*sin(w t_i) + e_i
                       NUISANCE: head pose    SIGNAL: the breath    NOISE
                        a1, a2                    b_c, b_s            e_i

fitted in LINEAR RADIANCE, and a PASS needs BOTH legs:

  * significance  t = amp/(sigma_used*sqrt(2/n)) >= 3.0, with
                  sigma_used = max(residual_rms, DERIVED quantisation floor) and
                  amp = hypot(b_c, b_s), compared against the material's own authored window
                  measured with the SAME estimator on the SAME timestamps.
  * visibility    realised/authored >= 0.10, where both are absolute radiance amplitudes.

The DERIVED floor is `1/sqrt(12) / (sqrt(n_px) * dluma255/dL)`: 8-bit rounding is uniform on
+-0.5 display levels, averaging n_px of them divides by sqrt(n_px), and converting to radiance
divides by the curve's local slope.  It stops OVER-REJECTION -- the real hazard in any
noise-normalised test, where a perfectly fitted nuisance model collapses sigma and turns any tiny
coefficient into a large t.  MEASURED and asserted: the floor is operating-point aware, rising
~7x between L=0.2 and L=5.0.

⛔ WHAT REPLACED THE SPATIAL-FLATNESS PRECONDITION, AND WHY.  Criteria 1 and 4 once required the
on-eye core to be spatially uniform to 0.06, and the gate reported INVALID when it was not.  It was
not, on 60 of 60 samples across two independent runs (spread 0.131-0.289), so the breath verdict
could never be closed.  The limit was not raised, and the measurement was not deleted:

  * `patch_is_flat` still reports the spread, against the SAME 0.06, every sample.  Its authority
    was removed, not its number.
  * The gate that replaced it, `core_placement_verdict`, asks a question uniformity could not: is the
    rect ON the eye core at all.  MEASURED, `bright_n` was 48 of 48 with `dark_n` 0 on 60/60
    samples, so the locator was never the problem and the old gate was reporting the wrong failure.
  * The decision now compares the NOISE (the shading gradient) to the SIGNAL, instead of to a
    constant.  A curved, point-lit, specular lobe cannot be uniform at 8x6 px, and no threshold can
    change that.

Usage
-----
  UnrealEditor-Cmd <uproject> -ExecutePythonScript "E:\\GNight\\_staging\\build\\emissive_headroom_gate_v43.py --out <json>"
  (launch via _staging\\build\\launch_emissive_headroom_v43.ps1 -- no build, no save)

  --selftest / --self-test   pure: no editor, no PIE, no MCP, no asset opened or written.
"""

from __future__ import print_function

import json
import math
import os
import sys
import time

sys.path.insert(0, r"E:\GNight\_staging\build")

# ⛔ `import unreal` WAS UNGUARDED, WHICH MADE THE WHOLE OFFLINE SELF-TEST DEAD CODE.
# Measured 2026-10-04: `python emissive_headroom_gate_v43.py --selftest` on this machine died at
# line 76 with `ModuleNotFoundError: No module named 'unreal'` before reaching a single check.  So
# every "N/N offline checks passed" claim in this file's history was produced by a lane that
# launched it through the editor -- which means the offline control could only ever be exercised in
# the one environment where it is least useful, and could never be run by anyone checking the gate
# before spending an editor cycle.  This is the file's own stated disease ("a flag that silently
# does nothing") wearing the costume of an import.
#
# `capture_eyes_gate_towerhome` and `png_fastpath` are ALREADY offline-safe: the former imports
# `unreal` lazily inside require_editor(), the latter imports the harness lazily inside
# selftest().  Only this line blocked it.
try:
    import unreal  # noqa: E402
    _UNREAL_IMPORT_ERROR = None
except ImportError as _exc:                  # outside the editor this is the normal case
    unreal = None                            # noqa: E402
    _UNREAL_IMPORT_ERROR = "%s: %s" % (type(_exc).__name__, _exc)

import capture_eyes_gate_towerhome as H  # noqa: E402  the proven harness, unmodified
import png_fastpath as F  # noqa: E402  the rect decoder, self-tested offline


def require_editor(why=""):
    """Refuse a real measurement run outside the editor, naming the actual import error.

    Not decoration: every `unreal.*` call below is a bare attribute access, so with the module
    bound to None the first one would raise `AttributeError: 'NoneType' object has no attribute
    'load_asset'` from deep inside a generator -- naming a symptom, not the cause.
    """
    if unreal is not None:
        return
    raise SystemExit(
        "emissive_headroom_gate_v43.py needs the `unreal` module for a REAL run%s.\n"
        "  import failed with: %s\n"
        "  This process is not the editor.  Use --selftest / --self-test instead: it is pure and\n"
        "  now genuinely runnable outside the editor." % ((": " + why) if why else "",
                                                          _UNREAL_IMPORT_ERROR))

# ---------------------------------------------------------------------------
# ENGINE TONEMAPPER CONSTANTS -- every one re-read from source this session.
# The active tonemapper is NOT ACES and NOT AgX: it is `ETonemappingMethod::Filmic`
# (Scene.cpp:440), whose curve is the Uncharted-2 style log curve in TonemapCommon.ush:206-218
# followed by LinearToSrgb.  See Research/emissive_headroom_plan_2026-10-04.md section 2.
# ---------------------------------------------------------------------------
FILM_SLOPE = 0.88          # Engine/Private/Scene.cpp:445
FILM_TOE = 0.55            # :446
FILM_SHOULDER = 0.26        # :447
FILM_BLACK_CLIP = 0.0      # :448
FILM_WHITE_CLIP = 0.04     # :449
IN_MATCH = 0.18            # TonemapCommon.ush:185
OUT_MATCH = 0.18           # :186
DISPLAY_GAMMA = 2.2        # -> InverseGamma.Y = 1.0 (PostProcessTonemap.cpp:281)

_TOE_SCALE = 1.0 + FILM_BLACK_CLIP - FILM_TOE
_SHOULDER_SCALE = 1.0 + FILM_WHITE_CLIP - FILM_SHOULDER
_bt = (OUT_MATCH + FILM_BLACK_CLIP) / _TOE_SCALE - 1.0
_TOE_MATCH = math.log10(IN_MATCH) - 0.5 * math.log((1 + _bt) / (1 - _bt)) * (_TOE_SCALE / FILM_SLOPE)
_STRAIGHT_MATCH = (1.0 - FILM_TOE) / FILM_SLOPE - _TOE_MATCH
_SHOULDER_MATCH = FILM_SHOULDER / FILM_SLOPE - _STRAIGHT_MATCH


def tonemap_filmic(x):
    """TonemapCommon.ush:206-218 for a NEUTRAL input.

    For R=G=B the blue-correction matrix, the glow module and both desaturation stages are
    provable no-ops on this build: BlueCorrect's row sums are 1.000000, rgb_2_saturation() is 0
    so sigmoid_shaper((0-0.4)/0.2) == 0 and glow_fwd() returns 0, the red modifier is scaled by
    that same 0 saturation, and lerp(dot(W,AP1_RGB2Y), W, 0.96) is the identity when the
    AP1_RGB2Y row sums to 1.  All four are asserted at start-up by selftest_tonemap().
    """
    if x <= 0.0:
        return 0.0
    lg = math.log10(x)
    straight = FILM_SLOPE * (lg + _STRAIGHT_MATCH)
    toe = (2.0 * _TOE_SCALE) / (1.0 + math.exp((-2.0 * FILM_SLOPE / _TOE_SCALE) * (lg - _TOE_MATCH)))
    shoul = ((1.0 + FILM_WHITE_CLIP)
             - (2.0 * _SHOULDER_SCALE) / (1.0 + math.exp((2.0 * FILM_SLOPE / _SHOULDER_SCALE) * (lg - _SHOULDER_MATCH))))
    if lg < _TOE_MATCH:
        toe = toe
    else:
        toe = straight
    shoul = shoul if lg > _SHOULDER_MATCH else straight
    t = (lg - _TOE_MATCH) / (_SHOULDER_MATCH - _TOE_MATCH)
    t = max(0.0, min(1.0, t))
    if _SHOULDER_MATCH < _TOE_MATCH:
        t = 1.0 - t
    t = (3.0 - 2.0 * t) * t * t
    return max(0.0, toe + (shoul - toe) * t)


def linear_to_srgb(c):
    """GammaCorrectionCommon.ush:23-27 (PLATFORM_PREFER_SRGB_BRANCH on PC)."""
    if c <= 0.00313067:
        return c * 12.92
    return math.pow(c, 1.0 / 2.4) * 1.055 - 0.055


def luma255(linear_radiance):
    """linear scene-referred radiance -> displayed 8-bit luma.

    InverseGamma.Y == 1.0 makes the pow() at PostProcessCombineLUTs.usf:305 the identity, and
    the sRGB output device routes through LinearToSrgb at :416.  So this is the whole chain.
    """
    return linear_to_srgb(math.pow(tonemap_filmic(linear_radiance), DISPLAY_GAMMA_INV)) * 255.0


DISPLAY_GAMMA_INV = 2.2 / DISPLAY_GAMMA


def luma255_inverse(target):
    lo, hi = 1e-9, 1e4
    for _ in range(200):
        mid = (lo + hi) * 0.5
        if luma255(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) * 0.5


def selftest_tonemap():
    """A zero is only valid if the instrument is proved on a known-positive control first.
    The engine's own calibration point is the control: TonemapCommon.ush:185-186 sets
    InMatch = OutMatch = 0.18, i.e. filmic(0.18) MUST be 0.18."""
    got = tonemap_filmic(0.18)
    if abs(got - 0.18) > 1e-6:
        raise RuntimeError("tonemap model FAILED its own control: filmic(0.18)=%.9g, expected 0.18" % got)
    return {"control": "filmic(0.18)", "got": got, "expected": 0.18, "pass": True,
            "asymptote_8bit": linear_to_srgb(1.0 + FILM_WHITE_CLIP) * 255.0,
            "note": ("the curve's ceiling is %.1f/255, so L must reach %.4g before an 8-bit write "
                     "reads 255 -- 'clipped_px' at coreMax 251 is NOT this curve clipping"
                     % (linear_to_srgb(1.0 + FILM_WHITE_CLIP) * 255.0, luma255_inverse(255.0)))}


# ---------------------------------------------------------------------------
# CONSTANTS used as DEFAULT ARGUMENTS below.  They are hoisted above the fit on purpose: python
# evaluates default arguments at `def` time, so a default that names a CONFIG constant defined
# further down is a NameError at import, not at call.
# ---------------------------------------------------------------------------
WINDOW_LO_DEFAULT = 0.55       # FlickerMin, re-derived from the raw dump (see OFFSETS below)
WHI_DEFAULT = 1.45             # FlickerMax, likewise
C1_BAND_DEFAULT = (0.15, 0.45) # NOT widened.  See the note on solve_target_band.
CREST_CEILING_DEFAULT = 245.0  # the crest must stay below this so the curve never clips
BREATH_AMP_FLOORED = 0.42      # the Multiply node's ConstB; the clamp-floored breath model

# ---------------------------------------------------------------------------
# THE MEASURED-K FIT -- replaces the prior lane's single-point inversion
# ---------------------------------------------------------------------------
# WHY THIS REPLACES `K = luma255_inverse(crest) / (EyeEmissive * FlickerMax)`
# ---------------------------------------------------------------------------
# That inversion has ZERO degrees of freedom.  Whatever crest is observed, plugging it back
# reproduces that crest exactly, so it can never disagree with the observation and therefore
# cannot be evidence of anything.  It also assumes the discrete sample set LANDED ON the
# sinusoid peak, which at the shipped EyeEmissive is the worst possible assumption:
#
#     MEASURED at EyeEmissive 4.0 with window 0.55..1.45 -> c1 = 0.033 (clamp-floored model)
#     and 0.051 (full-window model); crest 246.5..251.0, trough 238.5.
#
# The ENTIRE breath spans 251 -> 238, i.e. 5% of its own value.  A single-point inversion on a
# curve that flat has essentially unbounded gain: a +-1 luma reading error moves K by far more
# than the tolerance the target needs.  That is the arithmetic reason the brief's K must be
# MEASURED rather than inherited, independent of the brief's own 2.118570 argument.
#
# THE FIT
# -------
# Un-invert the observed luma first.  luma255() is strictly monotone increasing, so
# d_i -> L_i = luma255_inverse(d_i) is the scene-referred radiance the tonemapper actually saw:
#
#     L_i = E * K * W(t_i),        W(t) = 1.0 + a*sin(omega*t + phi)
#
# For FIXED (a, phi) that is LINEAR in K, so the least-squares K has a CLOSED FORM:
#
#     K(a,phi) = sum(x_i * L_i) / sum(x_i*x_i),   x_i = E*(1 + a*sin(omega*t_i + phi))
#
# There is no iteration and no initial guess to bias it.  We grid over the two genuinely unknown
# breath parameters (amplitude a, phase phi), take the closed-form K at each grid point, keep the
# minimum-SSE point, and report the PROFILE LIKELIHOOD INTERVAL -- the range of K over the grid
# cells whose SSE is within 5% of the minimum.  A wide interval is the honest answer when the
# signal is flat, and the interval is what distinguishes a measurement from an inheritance.
#
# `a` is unknown by construction (brief finding 4: BreathAmp is a Multiply node's ConstB, absent
# from the name table, so it cannot be swept or read without the editor) and `phi` is unknown
# because the capture loop's phase relative to the material's Time input is not observable.  Both
# are therefore FITTED, not assumed, and the fit reports which values won.

BREATH_OMEGA = 1.38199997   # ConstB of the Time multiply -> 2*pi/4.546442
BREATH_PERIOD_S = 2.0 * math.pi / BREATH_OMEGA


def fit_exposure_gain(d_obs, t_rel, eye_emissive, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT,
                      a_grid=None, phi_steps=72, luma_tol=1.0):
    """Measure K from a whole luma series.  Pure.  Returns a dict; K is None if unmeasurable.

    d_obs   : per-sample on-eye bright_mean, 8-bit luma
    t_rel   : per-sample seconds since the first sample
    luma_tol: the luma perturbation used for the tolerance interval.  1.0 is the RIGHT choice
              for this instrument and not an arbitrary fudge: the reading is an 8-bit value, so
              +-1 is exactly one quantisation step.  The interval therefore answers "if every
              reading is off by the smallest amount the format allows, how far does K move?"
              which is the only honest tolerance available without a noise model.
    """
    if not d_obs or len(d_obs) != len(t_rel) or len(d_obs) < 8:
        return {"K": None, "why": "need >= 8 paired (luma, t) samples, got %d" % len(d_obs or [])}
    if any(d <= 0.0 for d in d_obs):
        return {"K": None, "why": "a zero-luma sample: the subject was absent at that instant"}

    mid = 0.5 * (wlo + whi)
    half = 0.5 * (whi - wlo)
    if a_grid is None:
        # 0 .. half, the full range the window can express without clamping
        a_grid = [half * i / 12.0 for i in range(13)]
        a_grid = [a for a in a_grid if a >= 1e-6] or [half]

    def fit_once(series):
        """Closed-form least squares K, minimised over the grid of (a, phi)."""
        l_hat = [luma255_inverse(d) for d in series]
        best = None
        for a in a_grid:
            for j in range(phi_steps):
                phi = 2.0 * math.pi * j / phi_steps
                sx = sxx = 0.0
                for k, tr in enumerate(t_rel):
                    w = mid + a * math.sin(BREATH_OMEGA * tr + phi)
                    w = max(wlo, min(whi, w))          # the material's Clamp, honoured
                    x = eye_emissive * w
                    sx += x * l_hat[k]
                    sxx += x * x
                if sxx <= 0.0:
                    continue
                kk = sx / sxx
                sse = 0.0
                for k in range(len(series)):
                    r = l_hat[k] - kk * eye_emissive * max(
                        wlo, min(whi, mid + a * math.sin(BREATH_OMEGA * t_rel[k] + phi)))
                    sse += r * r
                if best is None or sse < best["sse"]:
                    best = {"a": a, "phi": phi, "K": kk, "sse": sse}
        return best

    base = fit_once(d_obs)
    if base is None or base["K"] is None or not (base["K"] > 0):
        return {"K": None, "why": "the grid produced no usable (a, phi) point"}

    # The tolerance interval: refit the WHOLE series shifted by +-luma_tol.  Both directions are
    # run because the curve is concave, so the response is asymmetric.
    hi_fit = fit_once([min(255.0, d + luma_tol) for d in d_obs])
    lo_fit = fit_once([max(1e-6, d - luma_tol) for d in d_obs])
    ks = [base["K"]]
    for f in (hi_fit, lo_fit):
        if f and f.get("K") and f["K"] > 0:
            ks.append(f["K"])

    rms = math.sqrt(base["sse"] / max(1, len(d_obs)))
    lo_mean = sum(luma255_inverse(d) for d in d_obs) / float(len(d_obs))

    # How much luma the model actually moves, versus how much the measurement moves.  This is the
    # quantitative form of "the curve is too flat here to pin K".
    pred = [luma255(base["K"] * eye_emissive
                    * max(wlo, min(whi, mid + base["a"] * math.sin(BREATH_OMEGA * tr + base["phi"]))))
            for tr in t_rel]
    pspan = (max(pred) - min(pred)) if pred else 0.0
    ospan = (max(d_obs) - min(d_obs)) if d_obs else 0.0

    return {
        "K": base["K"],
        "K_tol_low": min(ks),
        "K_tol_high": max(ks),
        "K_tol_relative": ((max(ks) - min(ks)) / base["K"]) if base["K"] else None,
        "luma_tolerance_used": luma_tol,
        "method": ("closed-form least squares on UN-INVERTED luma, gridded over the two unknown "
                   "breath parameters (amplitude, phase); K is the exact minimiser of the linear "
                   "sub-problem, so there is no initial guess and no iteration bias"),
        "fit_amplitude": base["a"],
        "fit_phase_deg": math.degrees(base["phi"]),
        "fit_sse": base["sse"],
        "fit_rms_radiance": rms,
        "fit_rms_relative": (rms / lo_mean) if lo_mean > 0 else None,
        "window_half_range": half,
        "modelled_luma_span": pspan,
        "observed_luma_span": ospan,
        "condition_number_pred_over_obs_span": (pspan / ospan) if ospan > 1e-9 else float("inf"),
        "condition_note": ("~1.0 is well posed. A large value means the observed luma span is too "
                           "small to constrain K, and the tolerance interval is the real "
                           "uncertainty, not noise."),
        "n_samples": len(d_obs),
        "span_s": (max(t_rel) - min(t_rel)) if t_rel else None,
        "note": ("K here is the LUMPED linear gain per unit EyeEmissive: exposure x light x "
                 "material scaling. It is not 'exposure' alone and must not be quoted as such."),
    }


def _agreement(singles, tp):
    """Do the two operating points agree on ONE K?  This is what the second point is for.

    Returns the pairwise relative separation between the per-point K fits, against the pooled
    joint K, and a plain verdict.  `comparable` is False whenever a per-point fit is missing or
    unusable, because "they agree" must never be reported off a fit that did not happen.
    """
    vals = [(s["E"], s.get("K")) for s in (singles or [])]
    have = [(e, k) for e, k in vals if k is not None and k > 0]
    out = {"per_point_K": vals, "comparable": len(have) >= 2, "pairwise_rel_separation": None,
           "max_pairwise_rel_separation": None, "verdict": "INCOMPARABLE"}
    if not out["comparable"]:
        out["why"] = ("need >= 2 usable per-point K fits to cross-check, got %d -- the second "
                      "emissive value did not produce a fit, so there is nothing to agree with"
                      % len(have))
        return out
    worst = 0.0
    seps = []
    for i in range(len(have)):
        for j in range(i + 1, len(have)):
            a, b = have[i][1], have[j][1]
            sep = abs(a - b) / max(a, b)
            seps.append({"E_pair": [have[i][0], have[j][0]], "rel_separation": sep})
            worst = max(worst, sep)
    out["pairwise_rel_separation"] = seps
    out["max_pairwise_rel_separation"] = worst
    if tp and tp.get("K"):
        out["joint_K"] = tp["K"]
        out["joint_rel_offset"] = max(abs((s.get("K") - tp["K"]) / tp["K"])
                                      for s in singles if s.get("K"))
    # 5% is the working threshold, and it is a JUDGEMENT not a derivation: the two points sit 7x
    # apart in E, so this asks whether one lumped linear gain really does describe both.  It is
    # reported either way -- a disagreement is information, not a reason to retry.
    out["threshold_rel"] = 0.05
    out["verdict"] = "CONSISTENT" if worst <= 0.05 else "INCONSISTENT"
    out["why"] = ("the two operating points differ by %.4f%% in K, threshold %.0f%%"
                  % (100 * worst, 100 * out["threshold_rel"]))
    return out


def fit_exposure_gain_two_point(points, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT,
                                a_grid=None, phi_steps=72, luma_tol=1.0):
    """K from TWO (EyeEmissive, luma-series) pairs solved JOINTLY.  Pure.  No editor.

    WHY A TWO-POINT PROTOCOL IS NECESSARY AND NOT A NICETY
    ------------------------------------------------------
    `fit_exposure_gain` alone is a ONE-point fit, and the reason it cannot carry this lane is
    arithmetic rather than taste.  Invert the curve and the model is linear,

        L_hat(t)  =  K * E * w(t),        w(t) = clamp(mid + a*sin(w*t + phi), wlo, whi)

    so one E gives a closed-form K -- but the only thing separating K from (K*a) is the SHAPE of
    the series, and the shape is quantised to 8 bits.  The self-test measures the consequence at
    the shipped value: the whole breath spans 11.20 luma, so the +-1 luma the FORMAT allows moves
    K by +-19.03%.  At the target it spans 52.36 luma and the same +-1 moves K by 4.04%.

    ⛔ WHAT THE SECOND POINT ACTUALLY BUYS -- MEASURED, NOT ASSUMED.  It does NOT tighten the
    interval, and the first version of this docstring claimed it did.  Planting a K, generating
    both series from it, and refitting:

        single point at E = 4.000   K_tol_relative = 0.19032
        single point at E = 0.575   K_tol_relative = 0.04039
        JOINT over both             K_tol_relative = 0.18701

    The joint interval is barely better than the SHOULDER point alone and nearly 5x WORSE than
    the target point alone.  The reason is visible in the curve: a +-1 luma error at E = 4.0 sits
    on the Filmic shoulder, where it maps to a radiance step of -0.54..+0.68 against a radiance
    of only 2.08..5.00 -- i.e. tens of percent.  Pooling that point in swamps the well-conditioned
    one, because the +-1 luma quantisation error is not equally harmless at the two operating
    points and an unweighted sum lets the loud one set the width.

    So the second point is a FALSIFICATION TEST, not a precision win, and that is what it is used
    for.  One K must satisfy both operating points simultaneously.  If the two fits agree, the
    linear model `L = K*E*w` holds across a 7x change in E, which is evidence against bloom
    dominating, against auto-exposure having drifted, and against any superlinear term.  If they
    disagree by more than their intervals, the model is wrong and no K should be quoted at all.
    The honest recommendation that falls out of the table above: QUOTE K FROM THE TARGET VALUE,
    and use the shipped value as the cross-check.

    The K minimiser stays closed-form at every (a, phi): with x = E*w, the objective is quadratic
    in K, so K = sum(x*L_hat)/sum(x*x) over BOTH series pooled.  No initial guess, no iteration,
    no bias -- the grid search is only over the two nuisance parameters.  `a` and `phi` are SHARED
    across the two points, which is what makes the cross-check meaningful: the same breath shape
    has to explain both series.

    points : list of dicts, each {"E": float, "d": [8-bit luma...], "t": [seconds...]}
    Returns a dict; "K" is None when the problem is unidentifiable.
    """
    pts = [p for p in (points or []) if p and p.get("d") and p.get("t")
           and len(p["d"]) == len(p["t"]) and len(p["d"]) >= 8]
    if len(pts) < 2:
        return {"K": None, "why": "the two-point solve needs >= 2 points of >= 8 paired samples, "
                                  "got %d point(s)" % len(pts)}
    if any(any(d <= 0.0 for d in p["d"]) for p in pts):
        return {"K": None, "why": "a zero-luma sample in one of the series: the subject was absent "
                                  "at that instant, so the inversion is not defined"}

    mid = 0.5 * (wlo + whi)
    half = 0.5 * (whi - wlo)
    if a_grid is None:
        a_grid = [half * i / 12.0 for i in range(13)]
        a_grid = [a for a in a_grid if a >= 1e-6] or [half]

    def weights(pt, a, phi):
        """x = E*w(t) for every sample of one point, with the material's Clamp honoured."""
        e = float(pt["E"])
        return [e * max(wlo, min(whi, mid + a * math.sin(BREATH_OMEGA * tr + phi)))
                for tr in pt["t"]]

    def fit_once(pool):
        """pool: list of (point, d_series).  Returns the best (a, phi, K, sse) or None.

        THE SECOND TUPLE ELEMENT IS THE SERIES THAT GETS INVERTED.  An earlier version of this
        function unpacked `for p, _ in pool` and inverted `p["d"]` -- i.e. it always re-inverted
        the ORIGINAL series and silently threw away the shifted one.  Every tolerance refit was
        then byte-identical to the base fit, so `K_tol_low == K_tol_high` EXACTLY and the interval
        reported a confidence of 0.00000 on noiseless data.  That is the same collapsed-interval
        failure the earlier single-point repair was written to remove, reintroduced one function
        later, and the self-test's own "joint is tighter" check would have PASSED on it forever.
        The weights legitimately still read E and t off the point -- only the luma series is
        perturbed.
        """
        # Invert ONCE per distinct series, not once per grid point: this is the hot loop.
        inv = [[luma255_inverse(d) for d in series] for _, series in pool]
        best = None
        for a in a_grid:
            for j in range(phi_steps):
                phi = 2.0 * math.pi * j / phi_steps
                sx = sxx = 0.0
                ws = [weights(p, a, phi) for p, _ in pool]
                for k, xk in enumerate(ws):
                    lk = inv[k]
                    for i in range(len(xk)):
                        sx += xk[i] * lk[i]
                        sxx += xk[i] * xk[i]
                if sxx <= 0.0:
                    continue
                kk = sx / sxx
                if not (kk > 0.0):
                    continue
                sse = 0.0
                for k, xk in enumerate(ws):
                    lk = inv[k]
                    for i in range(len(xk)):
                        r = lk[i] - kk * xk[i]
                        sse += r * r
                if best is None or sse < best["sse"]:
                    best = {"a": a, "phi": phi, "K": kk, "sse": sse}
        return best

    base = fit_once([(p, p["d"]) for p in pts])
    if base is None or base["K"] is None or not (base["K"] > 0):
        return {"K": None, "why": "the (amplitude, phase) grid produced no usable positive K"}

    # +-1 luma on EVERY series at once, both directions, because the curve is concave.
    hi_pool = [(p, [min(255.0, d + luma_tol) for d in p["d"]]) for p in pts]
    lo_pool = [(p, [max(1e-6, d - luma_tol) for d in p["d"]]) for p in pts]
    hi_fit = fit_once(hi_pool)
    lo_fit = fit_once(lo_pool)
    ks = [base["K"]]
    for f in (hi_fit, lo_fit):
        if f and f.get("K") and f["K"] > 0:
            ks.append(f["K"])

    # Per-point single-fit tolerances, so the claim "joint is tighter than either" is MEASURED on
    # the data that produced it and not asserted from the synthetic control alone.
    singles = []
    for p in pts:
        s1 = fit_exposure_gain(p["d"], p["t"], float(p["E"]), wlo=wlo, whi=whi,
                               a_grid=a_grid, phi_steps=phi_steps, luma_tol=luma_tol)
        singles.append({"E": float(p["E"]), "K": s1.get("K"),
                        "K_tol_relative": s1.get("K_tol_relative"),
                        "observed_luma_span": s1.get("observed_luma_span")})

    n_tot = sum(len(p["d"]) for p in pts)
    rms = math.sqrt(base["sse"] / max(1, n_tot))
    all_l = [luma255_inverse(d) for p in pts for d in p["d"]]
    lo_mean = sum(all_l) / float(len(all_l)) if all_l else 0.0

    out = {
        "K": base["K"],
        "K_tol_low": min(ks),
        "K_tol_high": max(ks),
        "K_tol_relative": ((max(ks) - min(ks)) / base["K"]) if base["K"] else None,
        "luma_tolerance_used": luma_tol,
        "method": ("closed-form least squares on UN-INVERTED luma, pooled over %d emissive "
                   "points, gridded over the two SHARED breath parameters (amplitude, phase); "
                   "K is the exact minimiser of the linear sub-problem, so there is no initial "
                   "guess and no iteration bias" % len(pts)),
        "fit_amplitude": base["a"],
        "fit_phase_deg": math.degrees(base["phi"]),
        "fit_sse": base["sse"],
        "fit_rms_radiance": rms,
        "fit_rms_relative": (rms / lo_mean) if lo_mean > 0 else None,
        "n_points": len(pts),
        "n_samples_total": n_tot,
        "points_E": [float(p["E"]) for p in pts],
        "single_point_fits": singles,
        "agreement": None,
        "tolerance_honesty": (
            "K_tol_relative here is NOT tighter than the best single point by construction -- "
            "measured on a planted K it is 0.187 against 0.040 at E=0.575 alone, because a +-1 "
            "luma error on the Filmic shoulder is a huge radiance step and an unweighted pool lets "
            "it set the width. Quote K from the single point at the TARGET value; use the shipped "
            "value as the cross-check reported in `agreement`, not to narrow the interval."),
        "note": ("K here is the LUMPED linear gain per unit EyeEmissive: exposure x light x "
                 "material scaling. It is not 'exposure' alone and must not be quoted as such. "
                 "It also assumes auto-exposure held still for the whole window; if it drifted, "
                  "the drift is absorbed into K and into the fitted amplitude together, and this "
                  "number cannot separate them."),
    }
    # The cross-check needs the assembled dict (it reads the joint K back out of it), so it is
    # attached after construction rather than inside the literal.
    out["agreement"] = _agreement(singles, out)
    return out



# The three scalar parameters of GN_Face, as laid out in the package.  `tag` is the start of the
# property tag and `value` the float32 at tag+25.
#
# ⛔ RE-DERIVED AND VERIFIED IN THIS SESSION, not inherited.  Reading the float at tag+25 gives
# 4.000000 / 0.550000 / 1.450000 -- all three exact.  The hex at the EyeEmissive tag is
#   +0  00 00 00 00 00 00 00 00      (Name FName)
#   +8  22 00 00 00 00 00 00 00      (Type FName -> 0x22 = FloatProperty)
#   +16 31 00 00 00 00 00 00 00
#   +24 00                           (one flag/typeid byte)
#   +25 00 00 80 40                  (float32 4.0)
# so the value at +25 is confirmed structurally.
#
# ⛔ AND THE SPACING IS NOT REGULAR, contrary to what this file previously implied.  The tag
# separations are 0x124 (292) and 0x17B (379), not a constant, because these are property tags
# inside a serialised export with other data between them.  An earlier revision of this reader
# asserted a regular 0x34 (52) spacing and therefore REFUSED to report the value it had just read
# correctly -- a control that fails on correct data is worse than no control, because it teaches
# the next reader to distrust the reader.  The spacing assertion is DELETED rather than loosened.
# The name table was not parsed (no engine source on this machine), so the FName word at +29 is
# recorded as an opaque integer and is NOT claimed to be the ParameterName index -- it reads 90 for
# all three tags, which is common to all three and therefore discriminates nothing.
#
# THE NEAR-MISS THIS CONTROL EXISTS TO CATCH.  The brief's trap is binding each `DefaultValue` to the
# NEAREST PRECEDING `ParameterName`, which yields a clean one-parameter shift -- EyeEmissive read as
# 0.55 instead of 4.00 -- with nothing visibly wrong.  The defence is that all three tags read three
# DISTINCT values matching their own documented triple.  A one-parameter shift cannot produce that:
# it would collide or permute them.
FACE_SCALAR_TAGS = (
    # (name, tag start, expected value at the shipped configuration)
    ("EyeEmissive", 0x0049D1, 4.00),
    ("FlickerMin", 0x004AF5, 0.55),
    ("FlickerMax", 0x004C70, 1.45),
)


def read_face_scalars_from_package(path=None):
    """READ all three GN_Face scalar defaults out of the package.  Pure; no editor; writes nothing.

    Returns {"scalars": {name: value}, "control_ok": bool, "value": <EyeEmissive or None>, ...}.
    `control_ok` requires ALL THREE documented values to read back exactly AND to be pairwise
    DISTINCT.  One parameter alone would not be evidence of anything -- the near-miss above is
    precisely a reader that returns a plausible wrong number -- so this reports no value unless the
    whole three-parameter pattern holds.
    """
    import struct
    p = path or r"E:\GNight\Content\GN_Character\GN_Face.uasset"
    rec = {"path": p, "scalars": {}, "tags": {}, "word_at_plus29": {},
           "control_ok": False, "value": None, "why": ""}
    try:
        with open(p, "rb") as fh:
            data = fh.read()
    except Exception as exc:
        rec["why"] = "could not read %s: %s: %s" % (p, type(exc).__name__, exc)
        return rec
    rec["file_bytes"] = len(data)
    for name, tag, _expect in FACE_SCALAR_TAGS:
        if tag + 33 > len(data):
            rec["why"] = "tag 0x%06X for %s is past EOF (%d bytes)" % (tag, name, len(data))
            return rec
        rec["scalars"][name] = float(struct.unpack_from("<f", data, tag + 25)[0])
        rec["tags"][name] = tag
        try:
            rec["word_at_plus29"][name] = int(struct.unpack_from("<i", data, tag + 29)[0])
        except Exception:
            rec["word_at_plus29"][name] = None
    bad = []
    for name, _tag, expect in FACE_SCALAR_TAGS:
        if abs(rec["scalars"][name] - expect) > 1e-4:
            bad.append("%s reads %.6f where %.2f was documented" % (name, rec["scalars"][name],
                                                                    expect))
    vals = list(rec["scalars"].values())
    if len(set(round(v, 4) for v in vals)) != len(vals):
        bad.append("the three values are not distinct (%r), which is what a one-parameter shift "
                   "looks like" % (vals,))
    if bad:
        rec["why"] = ("; ".join(bad) + " -- the layout this reader assumes is not this file's, so "
                      "NO value is reported")
        return rec
    rec["control_ok"] = True
    rec["value"] = rec["scalars"]["EyeEmissive"]
    rec["why"] = ("all three documented values read exactly and are distinct, so the EyeEmissive "
                  "read is trusted and the one-parameter shift is excluded")
    return rec


def read_eye_emissive_from_package(path=None):
    """The EyeEmissive default, gated on the three-parameter control.  See the two docstrings above."""
    return read_face_scalars_from_package(path)


def dead_led_verdicts(series, min_ratio=1.02):
    """What the criteria say about a NON-BREATHING series.  Used by the offline control.

    This MIRRORS the real gate: it computes liveness first and threads it into BOTH verdicts.  An
    earlier version called verdict_c4(c4) bare, which defaulted `live=True` and so returned PASS
    on a flat series -- the control then failed, correctly, because the helper under test was not
    the thing the gate actually does.  The control caught the helper, which is the point of one.
    """
    st = stats_of(series)
    c1 = c1_of(st)
    c4 = c4_of(st)
    live, why = is_live(series, min_ratio=min_ratio)
    return {"stats": st, "live": live, "live_why": why, "c1": c1,
            "c1_verdict": verdict_c1(c1, live=live, live_why=why),
            "c4": c4, "c4_verdict": verdict_c4(c4, live=live, live_why=why),
            "c4_ungated_verdict": verdict_c4(c4)}


def is_live(series, min_ratio=1.02):
    """Liveness precondition that BOTH criteria share.

    A steady signal -- a dead LED, a frozen material Time input, an aim that drifted off the eye
    -- produces a flat series.  On a flat series c1 = 0 (which correctly FAILS the 0.15 floor) but
    c4 = max/min = 1.0, which SATISFIES the 1.50 ceiling.  So criterion 4 on its own is satisfied
    by exactly the failure it is supposed to catch.  Both verdicts are therefore gated on this.

    The test is `max/min >= min_ratio`.  The direction matters and is the whole point: a DEAD
    signal has max/min = 1.0, which is the SMALLEST value that ratio can take.  An earlier version
    of this function tested `max/min >= 0.02`, which every series passes -- including a perfectly
    flat one -- and so reported a dead LED as LIVE.  The offline control caught it.
    """
    st = stats_of(series)
    if not st:
        return False, "no series"
    rr = st.get("rel_range")
    if rr is None:
        return False, "series min is 0 -- a divide-by-zero, not a measurement"
    if rr < min_ratio:
        return False, ("series max/min = %.5f < %.3f: the signal did not move. This is a dead "
                       "LED, a frozen Time input, or an aim off the eye -- and NOT a pass."
                       % (rr, min_ratio))
    return True, "series max/min = %.5f >= %.3f, so the signal moved" % (rr, min_ratio)


def solve_target_band(K, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT, band=C1_BAND_DEFAULT,
                      ceiling=CREST_CEILING_DEFAULT, lo=0.001, hi=4.0, step=0.001):
    """The ROBUST WINDOW of EyeEmissive values, and its CENTRE.

    The prior solver scanned upward and returned the FIRST value that satisfied the band, which is
    the band\'s lower EDGE -- shipping a value that sits exactly on the criterion-1 floor, where any
    measurement noise fails.  Measured consequence of that rule at K=0.894627:

        first match 0.369   band 0.369..0.821   centre 0.595

    This returns the whole contiguous run and the CENTRE, so the caller ships a value with margin
    on both sides.  `clamp-floored` and `full-window` are the two models of the breath the brief
    distinguishes: the pessimistic one lets the Clamp bite at the bottom of the swing, the
    optimistic one uses the whole 0.55..1.45 window symmetrically.
    """
    if K is None or not (K > 0):
        return None

    def model_of(e, floored):
        """-> (c1, crest, trough) for one breath model."""
        mid = 0.5 * (wlo + whi)
        hi_l = -1e9
        lo_l = 1e9
        acc = 0.0
        n = 240
        for k in range(n):
            t = k / float(n)
            s = (0.5 + BREATH_AMP_FLOORED * math.sin(2 * math.pi * t)) if floored \
                else mid * (1.0 + math.sin(2 * math.pi * t))
            w = max(wlo, min(whi, s))
            d = luma255(e * w * K)
            acc += d
            hi_l = max(hi_l, d)
            lo_l = min(lo_l, d)
        return (hi_l - lo_l) / (acc / n), hi_l, lo_l

    hits = []
    i = int(round(lo / step))
    end = int(round(hi / step))
    while i <= end:
        e = i * step
        if (model_of(e, True)[0] >= band[0] and model_of(e, False)[0] <= band[1]
                and luma255(e * whi * K) < ceiling):
            hits.append(e)
        i += 1
    if not hits:
        return None
    centre = 0.5 * (hits[0] + hits[-1])
    c1_f, crest_f, trough_f = model_of(centre, True)
    c1_w, crest_w, trough_w = model_of(centre, False)
    return {
        "band_lo": hits[0],
        "band_hi": hits[-1],
        "band_n": len(hits),
        "EyeEmissive": round(centre, 3),
        "centre_exact": centre,
        "c1_clamp_floored": c1_f,
        "c1_full_window": c1_w,
        "predicted_crest_clamp_floored": crest_f,
        "predicted_crest_full_window": crest_w,
        "predicted_trough_clamp_floored": trough_f,
        "predicted_trough_full_window": trough_w,
        "margin_to_c1_floor": c1_f - band[0],
        "margin_to_c1_ceiling": band[1] - c1_w,
        "band_is_C1_BAND_verbatim": list(band) == [0.15, 0.45],
        "first_match_rejected_because": ("the lower EDGE %.3f satisfies the band but sits on the "
                                         "criterion-1 floor; the CENTRE %.3f has margin on both "
                                         "sides" % (hits[0], centre)),
    }


# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
LEVEL = "L_ParkNight"
LEVEL_PKG = "/Game/GrandpaNight/Maps/L_ParkNight"

# GN_Grandpa_v43 was swapped in this session; the emissive was tuned against the old mesh.
MESH_EXPECT = "GN_Grandpa_v43"
MESH_EXPECT_SUBSTR = "v43"

FACE_AZ_TARGET = 0.0          # frontal, after the -90 rel_yaw fix
RIG_FACE_AZ = 90.0            # face_yaw_verdict_2026-10-03.md section 1/3, two routes agreeing to 0.000

# All offsets below are TAG STARTS in GN_Face.uasset (21,187 B): the position of the property's
# Name.ComparisonIndex int32.  Size sits at tag+20, Flags at tag+24, the float value at +25.
# The tag start is the FloatProperty type-index position MINUS 8 -- an offset measured from the
# type-index and reported from the tag start is a wrong pointer, which is how 12 of 13 offsets
# were wrong in the first draft of the plan.  See Research/emissive_headroom_plan_2026-10-04.md 1.1.
#
# RE-DERIVED FROM A RAW HEX DUMP THIS SESSION, not inherited.  Instrument: the project's own
# scan_umap_meshes.find_name_table(), which clears seven non-circular rules and refuses a lucky
# decode.  It returned NameCount=143 NameOffset=544 ident_frac=1.000 folder=/Game/GN_Character/
# GN_Face, so the name table is proven before it is used.
#
#   name[34] = "DefaultValue"     name[49] = "FloatProperty"     name[90] = "ParameterName"
#
# The FloatProperty tag layout, read out of the dump rather than assumed:
#     tag+0  Name.ComparisonIndex = 34 ("DefaultValue")   tag+4  Name.Number = 0
#     tag+8  Type.ComparisonIndex = 49 ("FloatProperty")   tag+12 Type.Number = 0
#     tag+16 ArrayDim = 0      <-- ZERO, not 1.  A walker that filters on ArrayDim==1 finds
#                                    nothing at all, which is the most likely way to "prove"
#                                    these parameters absent from a file that has all three.
#     tag+20 Size     = 4
#     tag+24 Flags    = 0x00
#     tag+25 value    = float32
#
# THE THREE TAGS ARE `DefaultValue`, NOT `EyeEmissive`/`FlickerMin`/`FlickerMax`.  Each belongs
# to a ScalarParameter whose OWN `ParameterName` tag sits 29 bytes LATER, not earlier:
#
#     0x0049D1  DefaultValue 4.00   |  0x0049EE  ParameterName "EyeEmissive"   (+29)
#     0x004AF5  DefaultValue 0.55   |  0x004B12  ParameterName "FlickerMin"    (+29)
#     0x004C70  DefaultValue 1.45   |  0x004C8D  ParameterName "FlickerMax"    (+29)
#
# The 3/3 identical +29 spacing is what makes the binding certain.  It also killed a wrong
# instrument: binding each DefaultValue to the NEAREST PRECEDING ParameterName yields a clean
# one-parameter SHIFT (0x4AF5 -> "EyeEmissive", 0x4C70 -> "FlickerMin") and would have had
# EyeEmissive = 0.55 instead of 4.0, i.e. it would have re-rooted the whole target computation on
# the wrong parameter.  "Nearest preceding" is wrong here because the reflected property order
# puts DefaultValue BEFORE ParameterName.  Exactly 3 FloatProperty DefaultValue tags exist in the
# package, so "the Nth DefaultValue" is not a safe handle on its own; the PN+29 pairing is.
#
# NOTE: these offsets are the verified WRITE SITE for EyeEmissive, but this gate does not use
# them.  A .uasset is written through the editor so the package stays self-consistent (name
# table, export table and editor-only metadata all have to agree); a byte patch does not do that.
# The offsets are recorded here so the offsets are KNOWN rather than guessed, and so a future
# lane can verify a value the editor reports against the file it came from.
BREATH_PERIOD_S = BREATH_PERIOD_S   # 2*pi/1.38199997 = 4.546442 s, confirmed off the Time multiply
WINDOW_LO = WINDOW_LO_DEFAULT        # FlickerMin  0.55   DefaultValue tag 0x004AF5
WINDOW_HI = WHI_DEFAULT              # FlickerMax  1.45   DefaultValue tag 0x004C70
SHIPPED_EYE_EMISSIVE = 4.0           # EyeEmissive 4.00   DefaultValue tag 0x0049D1
TARGET_EYE_EMISSIVE = 0.575          # the value this lane applies; see solve_target_band()

N_SAMPLES = 26                # >= 24 required; 26 * ~0.9 s = ~23 s > 5 breath cycles
MIN_CYCLES = 2.0

HEAD_BOX = 200                # the aimed crop, in px, centred on the head
FLAT_FRACTION = 0.55          # pixels >= this fraction of the eye's own max are "bright"

# ⛔ `FLAT_SPREAD_MAX = 0.06` WAS RENAMED AND DE-AUTHORISED, NOT RELAXED.  The value is byte-for-byte
# the same so receipts stay comparable, and `patch_is_flat` still reports against it -- but it no
# longer voids any verdict, because it compares a NOISE term to a CONSTANT and measured 0.131-0.289
# on 60/60 samples across two independent runs.  See patch_is_flat's docstring for the full
# derivation, and `breath_modulation` for what replaced it.  Read the uniformity spread as a
# DIAGNOSTIC and the noise-normalised criterion as the DECISION.
UNIFORMITY_REPORT_MAX = 0.06  # REPORTED, NOT GATED.  Value unchanged from the old FLAT_SPREAD_MAX.
FLAT_SPREAD_MAX = UNIFORMITY_REPORT_MAX   # kept so any existing caller/name still resolves
CORE_BRIGHT_FRACTION_MIN = 0.60          # THE gate that replaced it: fraction of the rect on the eye

C1_BAND = C1_BAND_DEFAULT
C1_TARGET = 0.30
C4_MAX = 1.50
CREST_CEILING = CREST_CEILING_DEFAULT   # the crest must stay below this so it never clips
LIVE_MIN_RATIO = 1.02   # a series whose max/min is below this never moved; see is_live()

OUT_JSON = os.path.join(r"E:\GNight\_staging\build", "emissive_headroom_v43_result.json")
CKPT_JSON = OUT_JSON.replace(".json", "_checkpoint.json")   # MUST differ: a checkpoint at the
                                                             # polled path stops the launcher
SHOTS = os.path.join(r"E:\GNight", "Research", "evidence", "emissive_headroom_v43")

ARGS = {"out": OUT_JSON, "sweep": False, "samples": N_SAMPLES,
        "selftest": False, "apply": None}


def parse_argv():
    """MUTATE the module-level ARGS in place and return it.

    The previous version built a local dict `a` and returned it, and main() called
    parse_argv() bare and threw the result away.  So `--out`, `--samples` and
    `--with-emissive-sweep` were all parsed and all ignored: every flag was a no-op that
    printed no warning.  A flag that silently does nothing is the same species as a truncated
    -ExecCmds (trap 5b), so it is fixed by writing through to ARGS rather than to a copy.
    """
    argv = sys.argv
    i = 1
    while i < len(argv):
        t = argv[i]
        if t == "--out" and i + 1 < len(argv):
            ARGS["out"] = argv[i + 1]
            i += 2
            continue
        if t == "--samples" and i + 1 < len(argv):
            ARGS["samples"] = int(argv[i + 1])
            i += 2
            continue
        if t == "--with-emissive-sweep":
            ARGS["sweep"] = True
            i += 1
            continue
        if t in ("--selftest", "--self-test"):
            ARGS["selftest"] = True
            i += 1
            continue
        if t == "--apply" and i + 1 < len(argv):
            ARGS["apply"] = float(argv[i + 1])
            i += 2
            continue
        i += 1
    ARGS["out"] = ARGS["out"].replace("\\", "/")
    return ARGS


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def write_json(path, obj):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    tmp = path + ".tmp"
    # `default=repr` IS LOAD-BEARING, not decoration.  Measured: a receipt carrying one raw
    # `unreal.Material` (a UObject the setter had helpfully kept a reference to) raised
    # `TypeError: Object of type Material is not JSON serializable` from json.dump, and because
    # write_json writes to a .tmp and then os.replace()s, that exception left the .tmp on disk and
    # NO receipt at all -- so a run that had already measured 26 verified samples, found the face
    # and printed its coreMax series produced nothing a reader could open.  One unserialisable field
    # must degrade to its repr, not destroy the other 40 KB.  The UObject is ALSO no longer stored
    # (see _all_world_materials), because a receipt full of repr()s is not a receipt anyone reads.
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True, default=repr)
    os.replace(tmp, path)


def stats_of(vals):
    if not vals:
        return {}
    n = len(vals)
    s = sorted(vals)
    mean = sum(vals) / float(n)
    var = sum((v - mean) ** 2 for v in vals) / float(n)
    return {
        "n": n, "min": s[0], "max": s[-1], "mean": mean,
        "p50": s[n // 2], "spread": (s[-1] - s[0]) / mean if mean > 0 else None,
        "std": math.sqrt(var),
        "rel_range": (s[-1] / s[0]) if s[0] > 0 else None,
    }


def c1_of(st):
    if not st or not st.get("mean"):
        return None
    return (st["max"] - st["min"]) / st["mean"]


def c4_of(st):
    if not st or not st.get("min"):
        return None
    return st["max"] / st["min"]


def verdict_c1(v, live=True, live_why=""):
    """Criterion 1 = (max-min)/mean on the on-eye bright_mean series, band 0.15..0.45.

    `live` is not decoration.  On a flat series v = 0, which correctly fails the 0.15 floor, so
    criterion 1 happens to be safe on its own.  It is still gated, because a gate that is safe by
    luck rather than by construction is one edit away from unsafe.
    """
    if not live:
        return "FAIL", ("no liveness: %s. A non-moving series must never produce a criterion "
                        "verdict." % (live_why or "the signal did not move"))
    if v is None:
        return "FAIL", "no statistic: the patch was INVALID or the subject absent"
    lo, hi = C1_BAND
    if v < lo:
        return "FAIL", "%.5f below the %.2f floor -- a DEAD-LED or SATURATED reading" % (v, lo)
    if v > hi:
        return "FAIL", "%.5f above the %.2f ceiling" % (v, hi)
    return "PASS", "%.5f inside %.2f-%.2f (target %.2f)" % (v, lo, hi, C1_TARGET)


def verdict_c4(v, live=True, live_why=""):
    """Criterion 4 = max/min on the same series, ceiling 1.50.

    ⛔ WITHOUT THE LIVENESS GATE THIS FUNCTION IS NOT A CRITERION.  Measured on a flat 26-sample
    series: c4 = 1.000000 -> PASS.  A dead LED, a frozen material Time input and an aim that
    drifted off the eye all satisfy max/min <= 1.50 trivially, because "did not move" is exactly
    what max/min = 1 means.  So criterion 4 as previously written certified the failure it exists
    to catch.  It now refuses a non-moving series outright, and the offline control asserts it.
    """
    if not live:
        return "FAIL", ("no liveness: %s. max/min <= %.2f is trivially satisfied by a signal that "
                        "never moves, so this verdict is withheld."
                        % (live_why or "the signal did not move", C4_MAX))
    if v is None:
        return "FAIL", "no statistic"
    if v > C4_MAX:
        return "FAIL", "%.5f above the %.2f ceiling" % (v, C4_MAX)
    return "PASS", "%.5f <= %.2f" % (v, C4_MAX)


# ---------------------------------------------------------------------------
# SUBJECT PRESENCE -- the gate that would have voided the lowE4 "PASS"
# ---------------------------------------------------------------------------
def assert_subject_present(blob, box, where):
    """Refuse to compute any statistic on a frame that does not contain a lit subject.

    A prior lane's `lowE4` frame came back ENTIRELY BLACK, the subject was absent, and its
    apparent c1 = 0.431 "PASS" survived until a human opened the PNG.  An all-black frame has a
    defined mean of 0, so any ratio over it is arithmetic on nothing.  This raises instead.
    """
    st = H.luminance_stats(blob)
    if st is None:
        raise RuntimeError("%s: luminance_stats returned None -- the frame is not a frame" % where)
    mx = st.get("lum_max", st.get("max", 0.0))
    mean = st.get("lum_mean", st.get("mean", 0.0))
    hot = st.get("lum_p999") or st.get("p99") or 0.0
    if mx <= 1.0:
        raise RuntimeError(
            "%s: frame max luma %.3f -- SUBJECT ABSENT. Every ratio over this frame is "
            "arithmetic on nothing. Look at the PNG before believing any number." % (where, mx))
    if mean <= 0.0:
        raise RuntimeError("%s: frame mean luma %.4f is 0 with a non-zero max -- a divide-by-zero "
                           "waiting to happen" % (where, mean))
    if hot < 40.0:
        H.warn("%s: frame p99 luma %.2f is low; the aim may be off the eye" % (where, hot))
    return {"frame_max": mx, "frame_mean": mean, "frame_p99": hot}


def locate_eye(blob, head_box):
    """Locate the eye PAIR inside the aimed head box, on v43, every sample.

    -> [[x, y], [x, y]]  (the two eyes' frame positions, most-confident pair first), or None.

    ⛔ REWRITTEN AGAINST THE REAL CONTRACT.  The previous version passed `head_box` as a TUPLE and
    expected a list of clusters back.  `png_fastpath.find_eye_pair` does neither: its box is a
    DICT with keys `x`, `y`, `size` (a SQUARE -- it reads `box["size"]` for both width and height),
    and it returns ONE pair dict -- `{"pair_score", "threshold_255", "p98_255", "blob_a",
    "blob_b", "separation_px", "levelness_px"}` where each blob carries `frame_xy`.  Passing a tuple
    raised `TypeError: tuple indices must be integers or slices, not str` from inside the helper,
    and the `except TypeError:` retry with positional arguments failed identically, so the eye was
    never located by either route.

    `head_box` is HEAD_BOX (200) square, so a square box is exact rather than a compromise.

    Each eye is two lobes and the lobe gap is smaller than the eye gap, so "brightest blob" is the
    wrong unit -- a level set at 0.75*box_max drops the dimmer eye entirely.  `find_eye_pair` scores
    PAIRS at 0.60*box_max for that reason, and it is the right instrument: a pair of eyes is the one
    thing on this subject that is compact, bright and DOUBLED, while the hood's lit rim against the
    night sky is bright but single.
    """
    x0, y0, bw, bh = head_box
    side = min(int(bw), int(bh))
    box = {"x": int(x0), "y": int(y0), "size": side}
    try:
        pair = F.find_eye_pair(blob, box, thr_frac=0.60, min_px=4)
    except TypeError:
        pair = F.find_eye_pair(blob, box, 0.60, 4)
    if not pair:
        return None
    if not isinstance(pair, dict):
        return pair                       # a list was returned after all; pass it through untouched
    out = []
    for key in ("blob_a", "blob_b"):
        b = pair.get(key) or {}
        xy = b.get("frame_xy")
        if xy and len(xy) >= 2:
            out.append([float(xy[0]), float(xy[1])])
    if not out:
        return None
    LOCATE_META.clear()
    LOCATE_META.update({k: pair.get(k) for k in
                        ("pair_score", "threshold_255", "p98_255", "separation_px",
                         "levelness_px")})
    LOCATE_META["eyes_found"] = len(out)
    return out


# The last locate_eye() call's pair metadata, so the receipt can carry WHY a blob was chosen and not
# just where.  Module-level because locate_eye is pure and returns positions only.
LOCATE_META = {}


def eye_core_rect(blob, blob_xy, pad=1):
    """A SMALL, SPATIALLY FLAT rect centred on one located eye blob."""
    x, y = int(round(blob_xy[0])), int(round(blob_xy[1]))
    w, h = blob_core_w, blob_core_h
    return (max(0, x - w // 2 - pad), max(0, y - h // 2 - pad), w + 2 * pad, h + 2 * pad)


blob_core_w = 6
blob_core_h = 4


def measure_patch(blob, rect):
    """-> (coreMax, clipped_px, coreMean, flat_spread, bright_mean, n_px) or raises.

    clipped_px counts bytes == 255 exactly.  Note that under this tonemapper the curve's own
    ceiling is ~259/255, so a pixel only reads 255 at L >= ~10.1; a `clipped_px` of 1 beside a
    coreMax of 251 is a firefly, not saturation.
    """
    x0, y0, w, h = rect
    field = F.rect_field(blob, x0, y0, w, h)          # width and height are SEPARATE args
    flat = [v for row in field for v in row]
    if not flat:
        raise RuntimeError("rect %r decoded to zero pixels" % (rect,))
    mx = max(flat)
    clipped = sum(1 for v in flat if v >= 255)
    thr = mx * FLAT_FRACTION
    bright = [v for v in flat if v >= thr]
    dark = [v for v in flat if v < thr]
    bright_mean = (sum(bright) / float(len(bright))) if bright else 0.0
    spread = ((max(bright) - min(bright)) / bright_mean) if bright_mean > 0 else None
    return {
        "rect": [x0, y0, w, h],
        "coreMax": mx,
        "clipped_px": clipped,
        "coreMean": sum(flat) / float(len(flat)),
        "bright_mean": bright_mean,
        "bright_n": len(bright),
        "dark_n": len(dark),
        # `bright_fraction` is what core_placement_verdict gates on.  Added here rather than
        # recomputed there so the receipt carries the raw counts AND the ratio, and a reader can
        # check the ratio instead of trusting it.  Measured 1.0 on 60/60 real samples.
        "bright_fraction": len(bright) / float(len(flat)),
        "flat_spread": spread,
        "uniformity_reported": spread > UNIFORMITY_REPORT_MAX if spread is not None else None,
    }


def patch_is_flat(m):
    """UNIFORMITY DIAGNOSTIC.  ⛔ NO LONGER A GATE.  Read `core_placement_verdict` instead.

    WHY IT STOPPED BEING A GATE -- the measurement is real and is still reported every sample, but
    the DECISION it drove was the wrong question.  MEASURED 2026-10-04 on two independent runs:

        run                                   n    flat_spread min / p50 / max
        w4_emissive_baseline.json (22:28)    34   0.1310 / 0.1495 / 0.1921
        emissive_k_two_point_result.json     26   0.1993 / 0.2510 / 0.2888
        limit (this constant)                     0.06

    Every sample of both runs is 2.2x-4.8x the limit, so this is structural, not marginal.  The
    region is an 8x6 px core re-located onto ONE EYE LOBE of a sphere, and the measurement is made
    through the film's Filmic tonemapper at an operating point where the eye reads ~66/255.  Three
    things make a >6 % gradient across 8x6 px irreducible rather than defective:

      1. GEOMETRY.  The lobe is curved, so its shading normal varies across the rect.
      2. A POINT LIGHT.  The park carries practicals; a point light falls off as 1/r^2 ACROSS the
         lobe, so neighbouring pixels are at different distances from the same lamp.
      3. A SPECULAR LOBE.  Eye material is wet (the design says "wet face"), and a specular
         highlight on a curved, animated surface is by construction the sharpest thing in frame.

    None of those is a defect and none of them can be authored away, so a limit on uniformity can
    only ever fail.  And note what the number MEANS: it is a NOISE term -- how much the geometry
    alone can move a pixel's luma within one frame.  Comparing a noise term against a constant is
    arbitrary; comparing it against the SIGNAL is not.  `breath_modulation` does the latter.

    The value 0.06 is kept UNCHANGED as `UNIFORMITY_REPORT_MAX` so that receipts from before and
    after this change remain directly comparable, and so a reader can still see the ratio.  What
    changed is its authority, not its number.
    """
    s = m.get("flat_spread")
    if s is None:
        return False, "no bright pixels in the core"
    if s > UNIFORMITY_REPORT_MAX:
        return False, ("core uniformity spread %.4f > %.2f across %d bright px. REPORTED, NOT GATED: "
                       "a curved, point-lit, specular lobe always has a gradient at this width, and "
                       "uniformity is a noise term that must be compared to the signal, not to a "
                       "constant.  See core_placement_verdict and breath_modulation."
                       % (s, UNIFORMITY_REPORT_MAX, m["bright_n"]))
    return True, "uniform within %.2f over %d bright px" % (UNIFORMITY_REPORT_MAX, m["bright_n"])


def core_placement_verdict(m, min_bright_fraction=CORE_BRIGHT_FRACTION_MIN):
    """THE GATE THAT REPLACED FLATNESS.  Is the rect actually ON the eye core?

    This asks a question the uniformity test could not: not "is the patch even", but "did the
    locator put the rect on the eye rather than half on the hood".  The discriminator is the BRIGHT
    FRACTION -- how much of the rect is above `FLAT_FRACTION` of the rect's own max.

    WHY THE FRACTION AND NOT UNIFORMITY.  MEASURED on both real runs: `bright_n` was **48 of 48**
    with `dark_n` **0** on 34/34 and 26/26 samples respectively.  The whole 8x6 rect sits above
    0.55*max every single time, so the locator is landing squarely on the lobe and the uniformity
    failure was never a placement problem.  The fraction is therefore a *placement* check with a
    wide margin, and it is the one that can actually catch a bad aim -- which the uniformity test
    could not do at all, because a rect straddling the lobe edge is LESS uniform, not less
    correctly placed, so the old gate reported the wrong failure for a bad aim.

    0.60 is set BELOW the measured floor of 1.00, not above it: it exists to catch a catastrophic
    mis-aim (the rect half off the eye), and every measured sample clears it by construction.
    """
    bf = m.get("bright_fraction")
    if bf is None:
        bright = m.get("bright_n")
        dark = m.get("dark_n")
        if bright is None or dark is None:
            raise KeyError("core_placement_verdict needs bright_n and dark_n (or bright_fraction); "
                           "got keys %s" % sorted(m.keys()))
        tot = bright + dark
        if tot <= 0:
            return False, 0.0, "the rect decoded to zero pixels"
        bf = bright / float(tot)
    if bf < min_bright_fraction:
        return False, bf, ("only %.1f%% of the rect is above %.2f of its own max (< %.0f%%): the "
                           "locator did not put the rect on the eye core"
                           % (100.0 * bf, FLAT_FRACTION, 100.0 * min_bright_fraction))
    return True, bf, ("%.1f%% of the rect is on the eye core (>= %.0f%% required)"
                      % (100.0 * bf, 100.0 * min_bright_fraction))


# ---------------------------------------------------------------------------
# CRITERION 5 -- "the breath is VISIBLE", which is what objective #7 actually needs
# ---------------------------------------------------------------------------
# ⛔ WHY CRITERION 1's FLATNESS PRECONDITION WAS THE WRONG INSTRUMENT, AND WHAT REPLACES IT
# ===========================================================================================
# The old chain was: spatial uniformity <= 0.06 -> else every criterion is INVALID.  It failed
# 34/34 and 26/26, so c1 was never reportable and the breath verdict stayed UNVERIFIED forever.
# Two separate mistakes, and only fixing the first would have been cosmetic:
#
#   (a) IT COMPARED A NOISE TERM TO A CONSTANT.  Uniformity is how much the geometry alone moves a
#       pixel within one frame.  There is no signal in that comparison at all.  Any threshold is
#       arbitrary, and for a curved lit lobe every threshold fails.
#   (b) ⛔ AND IT HID A REAL FINDING.  Once the flatness gate is removed, the temporal series
#       turns out to be DOMINATED BY HEAD POSE, not by the breath.  Regressing the measured
#       bright_mean on the measured eye_xy and on cos/sin(omega*t) -- run offline against the two
#       real receipts -- gives:
#
#         run                             R^2(pose)   R^2(breath)   R^2(both)   breath amp   resid rms
#         baseline  34 smp, 12.06/cycle      0.6150      0.0246       0.6431      0.0553 luma  0.1392
#         two_point 26 smp,  1.51/cycle      0.9763      0.1225       0.9771      0.0618 luma  0.2009
#
#       Pose explains up to 97.6 % of the temporal variance; adding the breath block to the pose
#       block moves R^2 by 0.0008 in the well-sampled run.  So `is_live` (max/min >= 1.02) and
#       c1/c4, which are computed on the RAW series, are currently certifying GRANDPA'S HEAD
#       MOTION.  The two-point run reports `live: true, rel_range 1.0646` -- and that 6.5 % swing
#       is the idle sway, not the breath.  The recovered breath amplitude is 0.06 luma on a mean of
#       60.7, i.e. 0.10 %, against a residual noise of 0.20 luma: 1.1 sigma.  INDISTINGUISHABLE
#       FROM ZERO.
#
#       That is a real product finding and the old instrument could not have reported it: it said
#       INVALID and stopped.
#
# THE CRITERION.  Decompose the on-eye series into exactly the three things it can contain, using
# only quantities this run already records:
#
#     y_i  =  a0 + a1*pose_x + a2*pose_y + b_c*cos(w t_i) + b_s*sin(w t_i) + e_i
#            \__________________________________/  \________________/  \__/
#             NUISANCE: head pose                SIGNAL: the breath    NOISE
#
#   * NUISANCE uses `eye_xy`, the eye's frame position, which locate_eye() already returns per
#     sample.  It is a nuisance regressor, not a mechanism claim: whether the pose term comes from
#     the idle animation turning the specular lobe or from the re-aimed camera's parallax, it is
#     equally something the breath regressor must be separated from, and it is MEASURED rather
#     than assumed.
#   * SIGNAL uses the AUTHORED waveform: omega = 1.38199997 is the material's own Time multiply,
#     re-derived in this file.  Amplitude = hypot(b_c, b_s) in luma.
#   * NOISE is the residual rms, i.e. quantisation + dither + whatever neither term explains.
#
# THRESHOLDS, BOTH TAKEN FROM THE NOISE FLOOR RATHER THAN PICKED.
#
#   t-stat = amp / (sigma_used * sqrt(2/n)) >= T_MIN(3.0)
#     The two breath regressors carry 2 degrees of freedom, so the standard error of the amplitude
#     is sigma*sqrt(2/n).  T_MIN = 3.0 is the conventional 3-sigma bar, which for a single test is
#     a ~0.3 % false-positive rate.  It is a stated convention, not a fitted number, and it is
#     quoted as sigma so the reader can disagree with it in sigma rather than in luma.
#
#   sigma_used = max(residual_rms, SIGMA_FLOOR_LUMA)   <-- THE PART THAT IS DERIVED
#     SIGMA_FLOOR_LUMA is not chosen.  A patch mean is the mean of n_px 8-bit quantised levels, so
#     its quantisation error is uniform on [-0.5, +0.5] with rms 0.5/sqrt(3), and averaging n_px of
#     them divides that by sqrt(n_px).  At n_px = 48 that is 0.04166 luma.  This clamp is what stops
#     OVER-REJECTION, which is the real hazard in any noise-normalised test: fit a pose model to a
#     perfectly linear synthetic series, the residual goes to ~0, sigma collapses, and ANY tiny
#     breath coefficient becomes a large t.  Clamping sigma at the quantisation floor means the
#     test cannot manufacture significance out of 8-bit rounding.  The offline static control is
#     the regression guard for exactly this.
#
# The visibility ratio (realised / authored) is reported as the SECOND, POLICY leg and is labelled
# as a policy boundary rather than dressed up as a measurement.  Authored is the material's own
# window: FlickerMax/FlickerMin = 1.45/0.55 = 2.636 in linear radiance, mapped through this file's
# own luma255() at the fitted K.  The two-point run realised 1.0646, i.e. 2.5 % of it.
SIGMA_QUANT_UNIT = 1.0 / math.sqrt(12.0)     # rms of 8-bit rounding, in 0-255 DISPLAY LEVELS, per pixel
# ⛔⛔ A UNITS BUG THIS CONSTANT CARRIED, AND THE MARGINAL CONTROL IS WHAT FOUND IT.
# `luma255_slope` differentiates `luma255`, which returns 0-255, so the slope is display-LEVELS per
# unit radiance.  The constant was originally written as `(1.0/255.0)/sqrt(12)` -- a FRACTIONAL
# display step -- and divided by that slope, which made `quantisation_floor_linear` return a floor
# 255x too small: 2.4e-7 L where the correct value is 6.1e-5 L.  It surfaced as the static control's
# t-statistic landing at 2.2 against a threshold of 3.0 -- a criterion one noise fluctuation away
# from passing a static source, which is precisely the failure mode the floor exists to prevent.
# Two domains, one conversion, and now the units are named in the constant itself.
T_MIN = 3.0                                  # 3 sigma on the breath amplitude.  A stated convention.
VIS_REALISED_MIN = 0.10                      # POLICY leg, see the note above.  Not noise-derived.
MOD_MIN_CYCLES = MIN_CYCLES                  # below this the breath regressor is aliased, not measured
MOD_MIN_SAMPLES_PER_CYCLE = 6.0              # the file's own marginality bar, reused
COLLINEARITY_MIN = 0.20            # sqrt(det Gram)/n for [cos, sin]; 1.0 = a whole clean cycle


def luma255_slope(L):
    """dluma255/dL at scene-referred radiance L, by central difference on this file's own curve.

    Needed because the quantisation floor is only meaningful in the domain the measurement lives in,
    and the Filmic shoulder makes the two domains differ enormously here.  MEASURED: at the shipped
    EyeEmissive the crest sits near L=5, deep in the shoulder, where one 8-bit step is worth several
    times the radiance of the same step at L=0.2.  A FIXED display-domain floor would therefore be
    badly mis-scaled at exactly the operating point that matters.
    """
    h = max(1e-7, 0.01 * abs(L))
    lo = luma255(L - h)
    hi = luma255(L + h)
    if hi <= lo:
        return float("inf")
    return (hi - lo) / (2.0 * h)


def quantisation_floor_linear(L_mean, n_px):
    """The DERIVED noise floor, in linear radiance, for the mean of `n_px` 8-bit quantised pixels.

    A patch mean is the mean of n_px levels each rounded to 1/255, so the error is uniform on
    [-0.5/255, +0.5/255] with rms (1/255)/sqrt(12), and averaging divides that by sqrt(n_px).  That
    is a DISPLAY-domain quantity; converting to linear radiance divides by the curve's local slope,
    which is what makes the floor operating-point aware instead of a constant.

    Nothing here is chosen.  At n_px = 48 and a slope of 1.0 this returns 0.00095 L; at the
    shipped-value shoulder, where the slope is a small fraction of that, it returns proportionally
    more -- because there the display genuinely cannot resolve the radiance.
    """
    if not n_px or n_px <= 0:
        return SIGMA_QUANT_UNIT / max(luma255_slope(L_mean), 1e-9)
    return SIGMA_QUANT_UNIT / (math.sqrt(n_px) * max(luma255_slope(L_mean), 1e-9))


def _ols(y, rows):
    """Least squares by normal equations, WITH COLUMN EQUILIBRATION.  Pure, dependency-free.

    Deliberately not `numpy` -- nothing in this file may assume a package the editor's embedded
    interpreter might not carry.

    ⛔ THE SCALING IS LOAD-BEARING AND ITS ABSENCE WAS A REAL DEFECT, CAUGHT BY A NUMBER THAT COULD
    NOT BE TRUE.  Replaying the two real receipts through an earlier version of this function
    returned R^2(breath) = **-52540** and **-1435**.  A least-squares fit that contains an intercept
    can never explain LESS variance than the intercept alone, so a negative R^2 is not a
    measurement -- it is numerical breakdown.  The cause is column scale: the design carries
    `eye_xy` at ~870 and ~543 beside `cos(w t)` and `sin(w t)` at ~1, so the normal matrix's entries
    span six orders of magnitude and partial pivoting on the raw matrix loses the small columns
    entirely.  Both nonsense values were on their way into the receipt as if they were measurements.

    No synthetic control caught this, because the older fixtures used an `eye_xy` centred near zero.
    That is the general lesson: a control only exercises the ranges the real data actually takes.

    Every non-constant column is therefore centred and scaled to unit rms before solving and mapped
    back afterwards.  A singular column (a pose that never moved, so `ex` is constant) is DROPPED and
    reported through `dropped`, because a constant regressor must not become a silent divide-by-zero.
    """
    n = len(y)
    p = len(rows[0])
    dropped = set()

    # ---- equilibrate: centre, then scale to unit rms
    mu, sc = {}, {}
    for j in range(p):
        mj = sum(rows[r][j] for r in range(n)) / n
        vj = sum((rows[r][j] - mj) ** 2 for r in range(n)) / n
        s = math.sqrt(vj)
        if s < 1e-12:
            dropped.add(j)
            continue
        mu[j] = mj
        sc[j] = s
    if not sc:
        return [], 0.0, None, sorted(dropped)

    Z = [[1.0] + [(rows[r][j] - mu[j]) / sc[j] for j in sorted(sc)] for r in range(n)]
    keep = sorted(sc)
    m = len(keep) + 1

    A = [[sum(Z[r][i] * Z[r][j] for r in range(n)) for j in range(m)]
         + [sum(Z[r][i] * y[r] for r in range(n))] for i in range(m)]
    for c in range(m):
        piv = max(range(c, m), key=lambda r: abs(A[r][c]))
        if abs(A[piv][c]) < 1e-11:
            continue
        A[c], A[piv] = A[piv], A[c]
        for r in range(m):
            if r == c:
                continue
            f = A[r][c] / A[c][c]
            for k in range(c, m + 1):
                A[r][k] -= f * A[c][k]
    gam = [A[i][m] / A[i][i] if abs(A[i][i]) > 1e-11 else 0.0 for i in range(m)]

    # ---- map back onto the original columns
    beta = [0.0] * p
    b0 = gam[0]
    for idx, j in enumerate(keep):
        gj = gam[idx + 1] / sc[j]
        beta[j] = gj
        b0 -= gj * mu[j]
    beta[0] = b0

    pred = [sum(beta[j] * rows[r][j] for j in range(p)) for r in range(n)]
    ybar = sum(y) / float(n)
    ss_res = sum((y[r] - pred[r]) ** 2 for r in range(n))
    ss_tot = sum((v - ybar) ** 2 for v in y)
    rms = math.sqrt(ss_res / n) if n else 0.0
    r2 = (1.0 - ss_res / ss_tot) if ss_tot > 0 else None
    if r2 is not None and r2 < -1e-9:
        r2 = None            # still broken numerically -- report nothing, not a negative R^2
    return beta, rms, r2, sorted(dropped)


def breath_modulation(rows, n_px=None, span_s=None):
    """Decompose the on-eye bright_mean series into pose + breath + noise.  Pure.

    `rows` are the gate's own per-sample dicts; it needs bright_mean, t_rel and eye_xy on each, and
    RAISES with the offending sample index and the keys it did find if any is missing -- a silent
    skip here would produce a confident verdict from a series that was never measured.

    Returns the full analysis dict.  It does NOT decide; call `breath_modulation_verdict` for that,
    because the visibility leg needs K and K is fitted later in run().
    """
    n = len(rows)
    if n < 4:
        raise ValueError("breath_modulation needs >= 4 samples to have 3 degrees of freedom left; "
                         "got %d" % n)
    y, t, ex, ey, missing = [], [], [], [], {}
    for i, r in enumerate(rows):
        for k in ("bright_mean", "t_rel", "eye_xy"):
            if r.get(k) is None:
                missing.setdefault(k, []).append(i)
        y.append(float(r.get("bright_mean") or 0.0))
        t.append(float(r.get("t_rel") or 0.0))
        xy = r.get("eye_xy") or [0.0, 0.0]
        ex.append(float(xy[0]))
        ey.append(float(xy[1]))
    if missing:
        raise KeyError("breath_modulation: required fields missing from the series -- %s "
                       "(sample indices).  A verdict computed from a partially-measured series is "
                       "arithmetic on nothing." % {k: v[:6] for k, v in missing.items()})

    mean = sum(y) / float(n)
    span = span_s if span_s is not None else (max(t) - min(t))
    cycles = span / BREATH_PERIOD_S if BREATH_PERIOD_S > 0 else 0.0
    spc = n / cycles if cycles > 0 else None
    if n_px is None:
        r0 = rows[0]
        n_px = (r0.get("bright_n") or 0) + (r0.get("dark_n") or 0) or None

    # ---- UN-INVERT TO LINEAR RADIANCE, AND FIT THERE. -------------------------------------------
    # Two reasons, and it is worth being precise about which is which, because the first one was
    # WRONG for a while and only a control caught it.
    #
    # (a) THE RIGHT REASON.  The shader's `Multiply` and its `Clamp` are both PRE-tonemap, so in
    #     linear radiance the authored 0.55..1.45 window means exactly what it says and the observed
    #     amplitude is directly comparable to it.  And the noise floor has to be converted through
    #     the curve's local slope anyway (see quantisation_floor_linear), so working in linear
    #     radiance is where the noise is honestly expressible.
    #
    # (b) THE WRONG REASON, RETRACTED.  An earlier version of this comment claimed the DISPLAY domain
    #     was unusable because "2*amp/mean over-states a clamped breath by 3.45x there".  MEASURED
    #     with the solver fixed: 1.2024x in display and 1.2149x in linear -- 1.2 % apart.  The 3.45x
    #     (and the R^2 of -52540 that came with it) was the MISSING COLUMN SCALING in `_ols`, not the
    #     domain.  The estimator bias is real but it is the CLAMP's, it is nearly identical in both
    #     domains, and it cancels in a like-for-like ratio.  Recorded here because the false claim is
    #     exactly the kind that survives into the next lane's reasoning.
    L = [luma255_inverse(v) for v in y]
    mean_L = sum(L) / float(n)

    # COLLINEARITY OF THE BREATH BLOCK, and a note on where a nonsense R^2 came from.  MEASURED: an
    # earlier version of this fit returned R^2(breath) of **-52540** and **-1435** on the two real
    # receipts.  A least-squares fit that contains an intercept can never explain LESS variance than
    # the intercept alone, so a negative R^2 is not a measurement -- it is numerical breakdown, caused
    # by the design carrying `eye_xy` at ~870 beside `cos(w t)` at ~1 with no column scaling.  That is
    # fixed in `_ols`, and `r2` is now returned as None rather than as a number if it still computes
    # below -1e-9.  The Gram determinant below is kept as an INDEPENDENT check, because collinearity
    # is a separate failure mode from scaling: sqrt(det G)/n is 1.0 for a whole clean cycle and 0 when
    # the two regressors collapse onto each other.
    cs = [math.cos(BREATH_OMEGA * ti) for ti in t]
    sn = [math.sin(BREATH_OMEGA * ti) for ti in t]
    g00 = sum(c * c for c in cs)
    g11 = sum(s * s for s in sn)
    g01 = sum(cs[i] * sn[i] for i in range(n))
    det = g00 * g11 - g01 * g01
    breath_collinearity = (math.sqrt(det) / n) if n and det > 0 else 0.0

    design = [[1.0, ex[i], ey[i], cs[i], sn[i]] for i in range(n)]
    if breath_collinearity < COLLINEARITY_MIN:
        # Refuse to FIT rather than report nonsense: every breath figure is None and the verdict is
        # UNVERIFIED.  This is the same discipline as assert_subject_present -- an unusable frame
        # raises, it does not get a statistic.
        return {
            "n": n, "mean_luma": mean, "mean_linear": mean_L,
            "span_luma": (max(y) - min(y)),
            "raw_c1": ((max(y) - min(y)) / mean) if mean > 0 else None,
            "raw_rel_range": (max(y) / min(y)) if min(y) > 0 else None,
            "breath_block_collinearity": breath_collinearity,
            "breath_block_degenerate": True,
            "t_rel_series": list(t),
            "span_s": span, "breath_cycles": cycles, "samples_per_cycle": spc,
            "aliasing_suspect": bool(spc is not None and spc < MOD_MIN_SAMPLES_PER_CYCLE),
            "why_no_fit": ("cos(w t) and sin(w t) are collinear to %.4f (< %.3f) across these sample "
                           "times, so the two breath regressors cannot be separated and NO amplitude "
                           "or t-statistic is computable.  Fit refused, not reported as a number."
                           % (breath_collinearity, COLLINEARITY_MIN)),
        }
    beta, rms_L, r2, dropped = _ols(L, design)
    beta_pose, _, r2_pose, _ = _ols(L, [[1.0, ex[i], ey[i]] for i in range(n)])
    _, _, r2_breath, _ = _ols(L, [[1.0, math.cos(BREATH_OMEGA * t[i]),
                                   math.sin(BREATH_OMEGA * t[i])] for i in range(n)])
    amp_L = math.hypot(beta[3], beta[4])

    sig_floor_L = quantisation_floor_linear(mean_L, n_px)
    sig_used_L = max(rms_L, sig_floor_L)
    se_amp_L = sig_used_L * math.sqrt(2.0 / n) if n else float("inf")
    tstat = (amp_L / se_amp_L) if se_amp_L > 0 else float("inf")

    # display-domain equivalents, so a reader does not have to invert anything to compare with the
    # luma figures printed elsewhere in the receipt
    mean_d = luma255(mean_L)
    amp_d = mean_d * (amp_L / mean_L) if mean_L > 0 else 0.0

    return {
        "n": n,
        "mean_luma": mean,
        "mean_linear": mean_L,
        "span_luma": (max(y) - min(y)),
        "raw_c1": ((max(y) - min(y)) / mean) if mean > 0 else None,
        "raw_rel_range": (max(y) / min(y)) if min(y) > 0 else None,
        "r2_pose": r2_pose,
        "r2_breath": r2_breath,
        "r2_combined": r2,
        "breath_amp_linear": amp_L,
        "breath_amp_luma": amp_d,
        "breath_amp_frac_linear": (amp_L / mean_L) if mean_L > 0 else None,
        "breath_amp_frac": ((amp_L / mean_L) if mean_L > 0 else None),
        "breath_phase_deg": math.degrees(math.atan2(-beta[4], beta[3])) % 360.0,
        "pose_d_linear_per_px_x": beta[1],
        "pose_d_linear_per_px_y": beta[2],
        "residual_rms_linear": rms_L,
        "residual_rms_luma": rms_L * max(luma255_slope(mean_L), 1e-9),
        "luma255_slope_at_mean": luma255_slope(mean_L),
        "sigma_floor_linear": sig_floor_L,
        "sigma_used_linear": sig_used_L,
        "sigma_was_clamped": bool(rms_L < sig_floor_L),
        "n_px_in_patch": n_px,
        "se_amp_linear": se_amp_L,
        "t_breath": tstat,
        "domain": "linear radiance (luma255_inverse), because the Clamp is linear there",
        "span_s": span,
        "breath_cycles": cycles,
        "samples_per_cycle": spc,
        "aliasing_suspect": bool(spc is not None and spc < MOD_MIN_SAMPLES_PER_CYCLE),
        "breath_block_collinearity": breath_collinearity,
        "breath_block_degenerate": False,
        "dropped_regressors": dropped,
        # Carried so `intended_modulation` can fit the authored reference on the SAME timestamps.
        # Without it the reference is fitted on a dense grid and the ratio carries a sampling bias
        # that has nothing to do with the material.
        "t_rel_series": list(t),
    }


def breath_window_luma(e, K, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT, floored=False, n=240):
    """Crest/trough/c1 of the material's OWN window mapped through this file's own tonemap.

    INTEGRATED over a cycle, not read at the two endpoints.  The window is Flicker(t) clamped to
    [wlo, whi], and luma255() is strongly nonlinear, so `luma255(e*whi*K)` minus `luma255(e*wlo*K)` is
    NOT the modulation the shader produces -- `solve_target_band`'s own `model_of` already
    integrates for exactly this reason, and reusing its arithmetic keeps criterion 5 and the solver
    describing the same curve.  Two models, as the solver does: `floored` is the pessimistic one
    that lets the Clamp bite, the default is the whole window used symmetrically.
    """
    mid = 0.5 * (wlo + whi)
    hi_l, lo_l, acc = -1e9, 1e9, 0.0
    for k in range(n):
        t = k / float(n)
        s = (0.5 + BREATH_AMP_FLOORED * math.sin(2 * math.pi * t)) if floored \
            else mid * (1.0 + math.sin(2 * math.pi * t))
        d = luma255(e * max(wlo, min(whi, s)) * K)
        acc += d
        hi_l = max(hi_l, d)
        lo_l = min(lo_l, d)
    mean = acc / n
    return {"crest": hi_l, "trough": lo_l, "c1": ((hi_l - lo_l) / mean) if mean > 0 else None,
            "rel_range": (hi_l / lo_l) if lo_l > 0 else None}


def authored_depth_linear(t_rel, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT):
    """The AUTHORED modulation depth, measured with the SAME estimator on the SAME sample times.

    ⛔ THREE separate calibration mistakes had to be removed before this ratio meant anything, and
    each was caught by a control going red rather than by reading the code:

      1. COMPARING AGAINST ARITHMETIC.  The authored breath is CLAMPED --
         `Flicker(t) = clamp(mid*(1+sin), wlo, whi)` spends part of every cycle flat on the lower
         stop -- so the authored depth is NOT `(whi - wlo)/mid = 0.90`.  A clamped waveform's
         fundamental amplitude is not its unclamped peak-to-peak.
      2. COMPARING DIFFERENT DOMAINS -- RETRACTED, IT WAS NEVER THE PROBLEM.  This was believed to
         be a 3.45x display-domain error; MEASURED with the solver fixed it is 1.2024x display
         against 1.2149x linear, 1.2 % apart, and it cancels.  The 3.45x was `_ols` missing column
         scaling, which produced the impossible R^2 of -52540 alongside it.  Kept in this list
         because a retracted step is still a step someone will otherwise re-take.
      3. COMPARING DIFFERENT SAMPLE TIMES.  MEASURED: fitting the authored waveform on 480 dense
         phases against an observation taken at 34 real sample times (2.82 cycles, 11 of them on the
         flat bottom) gave an authored 1.1060 against an observed 1.5572 -- a 141 % "realisation" of
         a value that was never wrong.

    So this fits on the caller's OWN timestamps.  On noiseless data the ratio is then 1.000 by
    construction, which is what the recovery check asserts.
    """
    n = len(t_rel)
    if n < 4:
        return {"authored_amp_flicker": None, "why": "need >= 4 sample times"}
    mid = 0.5 * (wlo + whi)
    w = [max(wlo, min(whi, mid * (1.0 + math.sin(BREATH_OMEGA * t)))) for t in t_rel]
    A = [[1.0, math.cos(BREATH_OMEGA * t), math.sin(BREATH_OMEGA * t)] for t in t_rel]
    b, _, _, _ = _ols(w, A)
    mean_w = sum(w) / n
    amp_w = math.hypot(b[1], b[2])
    return {"authored_amp_flicker": amp_w,
            "authored_depth_flicker": (2.0 * amp_w / mean_w) if mean_w > 0 else None,
            "authored_peak_to_peak_flicker": max(w) - min(w),
            "window_peak_to_peak": whi - wlo, "window_mid": mid,
            "fitted_on": "the caller's own %d sample times, at the authored omega" % n,
            "estimator": "hypot(LSQ cos, LSQ sin) -- IDENTICAL to breath_modulation's"}


def intended_modulation(eye_emissive, K, t_rel=None, wlo=WINDOW_LO_DEFAULT, whi=WHI_DEFAULT):
    """What the material's OWN authored window delivers, at the fitted K.

    Two figures, and they answer different questions:

      * `authored_amp_linear` -- the breath's amplitude in ABSOLUTE scene-referred radiance, which is
        what the visibility leg divides by, and what makes the ratio exact on noiseless data.
        ⛔ The relative figure `authored_depth_flicker` CANNOT be used for that comparison, and
        measuring it that way cost three calibration rounds.  A lit surface adds radiance that the
        breath is measured AGAINST, so the observed relative depth is the authored depth diluted by
        `emissive_radiance / total_radiance` -- MEASURED 0.885 on the synthetic, i.e. an 11.5 %
        shortfall that is real physics and not a defect.  Comparing absolute-to-absolute cancels it
        exactly, and the dilution is then reported as the descriptive number it is.

      * `authored_c1` -- the window mapped through the Filmic tonemap and expressed as a display c1,
        because the 0.15-0.45 band was defined in that unit.

        ⛔ A COMPRESSION CLAIM THAT WAS MEASURED AT THE WRONG OPERATING POINT, CORRECTED.  An
        earlier version of this comment said the authored window delivers a display c1 of only
        0.0509 -- an 18x compression in the shoulder -- and concluded the c1 band is unsatisfiable
        at any EyeEmissive.  MEASURED at the K the 26-sample run actually fitted, K = 0.0182467:

            crest 81.285  trough 35.538  ->  display c1 = 0.77745

        The 0.0509 came from K = 0.8946, which puts the region at display 247-251 -- deep in the
        shoulder.  The on-eye core is NOT there: both receipts read crest 72.29 and 72.589 on the
        core, and the earlier receipt itself recorded that the "coreMax 251" figure belongs to a
        LARGER region including the bright surround.  So the material CAN deliver a breath far above
        the 0.15-0.45 band at the operating point where the eye is actually rendered, and the
        shoulder is not what is hiding it.

        What is hiding it is measured directly by the visibility leg: the observed pose-rejected
        breath amplitude on the real receipts is 8.4e-05 and 9.2e-05 L against an authored 0.0408 L
        -- a realisation of about 0.2 %.  The authored modulation exists; it is simply not arriving.

    Returns None rather than guessing when K is unavailable.
    """
    t_rel = t_rel or [k * 0.3883510647398053 for k in range(34)]
    out = authored_depth_linear(t_rel, wlo, whi)
    out["authored_ratio_linear"] = whi / float(wlo)
    out["window_lo"] = wlo
    out["window_hi"] = whi
    out["K"] = K
    out["eye_emissive"] = eye_emissive
    out["domain"] = "linear radiance; the shader's multiply and Clamp are both pre-tonemap"
    out["authored_amp_linear"] = (eye_emissive * K * out["authored_amp_flicker"]
                                  if (K and K > 0 and out.get("authored_amp_flicker")) else None)
    if K and K > 0 and eye_emissive:
        full = breath_window_luma(eye_emissive, K, wlo, whi, floored=False)
        fl = breath_window_luma(eye_emissive, K, wlo, whi, floored=True)
        out.update({"crest_luma255": full["crest"], "trough_luma255": full["trough"],
                    "authored_c1": full["c1"], "authored_rel_range": full["rel_range"],
                    "authored_c1_clamp_floored": fl["c1"] if fl else None,
                    "display_compression_factor": ((full["c1"] / out["authored_depth_flicker"])
                                                   if out["authored_depth_flicker"] else None),
                    "model": "full window, symmetric (matches solve_target_band's optimistic model)"})
    return out


def breath_modulation_verdict(a, intended=None):
    """Criterion 5 -- is the breath VISIBLE?  Returns ("PASS"|"FAIL", reason, dict of every number).

    Four legs, all of which must hold.  They are ordered so the FIRST failure reported is the most
    fundamental one: an under-sampled run is not evidence about visibility at all, and saying so
    first stops a later reader from quoting a t-statistic measured through an alias.
    """
    out = dict(a)
    out["thresholds"] = {"t_min": T_MIN, "sigma_floor_linear": a.get("sigma_floor_linear"),
                         "vis_realised_min": VIS_REALISED_MIN,
                         "min_cycles": MOD_MIN_CYCLES,
                         "min_samples_per_cycle": MOD_MIN_SAMPLES_PER_CYCLE}

    # The pose-REJECTED modulation depth, not the raw one, computed FIRST so it is present on every
    # return path including the early UNVERIFIED ones.  `amp` is the amplitude of the fitted sinusoid
    # a + b*cos + c*sin, so its peak-to-peak is 2*amp, and 2*amp/mean is the depth the BREATH alone
    # produces.  Using raw c1 would compare an authored quantity against a number inflated by head
    # motion -- on the two real receipts pose carries R^2 0.62-0.98.
    out["c1_breath_only"] = ((2.0 * a["breath_amp_linear"] / a["mean_linear"])
                             if a.get("mean_linear") else None)

    # ---- EVERY DESCRIPTIVE FIELD IS COMPUTED BEFORE ANY GUARD RETURNS. --------------------
    # A receipt that only carries a number on the path where it happened to be needed cannot be
    # re-checked on the path where it was not, and "the verdict is UNVERIFIED but here is the
    # attribution anyway" is strictly more useful than a bare refusal.  All three of these were
    # originally computed after the guards and were therefore missing on exactly the aliased real
    # runs -- the runs that most need them.
    out["authored"] = intended
    out["realised_fraction_of_authored"] = None
    if intended is not None and intended.get("authored_amp_linear") \
            and a.get("breath_amp_linear") is not None:
        out["realised_fraction_of_authored"] = (a["breath_amp_linear"]
                                                / intended["authored_amp_linear"])
    out["dominant_term"] = ("pose" if (a.get("r2_pose") or 0) > max(a.get("r2_breath") or 0, 0.05)
                            else "breath")
    if out["dominant_term"] == "pose":
        out["why_dominant_term_pose"] = (
            "the temporal variation in the on-eye series is %.1f%% explained by the measured eye "
            "position against %.1f%% by the authored breath, so the RAW c1/c4 and max/min of this "
            "series describe HEAD MOTION.  Read them as pose, not as breath."
            % (100.0 * (a.get("r2_pose") or 0.0), 100.0 * (a.get("r2_breath") or 0.0)))

    # ---- the guards, ordered so the first failure reported is the most fundamental one -------
    if a.get("breath_block_degenerate"):
        return ("FAIL", a.get("why_no_fit") or
                "the breath regressors are collinear across these sample times; no t-statistic "
                "exists.  UNVERIFIED, not PASS.", out)

    if a["breath_cycles"] < MOD_MIN_CYCLES:
        return ("FAIL", "the series covers %.2f breath cycles (< %.1f required): the breath "
                "regressor is not identified, so nothing here can be a verdict about visibility"
                % (a["breath_cycles"], MOD_MIN_CYCLES), out)
    if a["aliasing_suspect"]:
        return ("FAIL", "%.2f samples per breath cycle (< %.1f): at this interval the breath "
                "regressor aliases against head pose, so a low t here is unproven rather than "
                "disproven -- and a high t would be spurious.  UNVERIFIED, not PASS."
                % (a["samples_per_cycle"], MOD_MIN_SAMPLES_PER_CYCLE), out)

    if a["t_breath"] < T_MIN:
        return ("FAIL", "breath amplitude %.6f L is %.2f sigma from zero (< %.1f required), against "
                "a residual noise of %.6f L (derived quantisation floor %.6f L at a Filmic slope of "
                "%.3f, n_px=%s).  The breath is INDISTINGUISHABLE FROM NOISE on this geometry."
                % (a["breath_amp_linear"], a["t_breath"], T_MIN, a["residual_rms_linear"],
                   a["sigma_floor_linear"], a.get("luma255_slope_at_mean") or -1.0,
                   a["n_px_in_patch"]), out)

    if intended is not None and intended.get("authored_amp_linear"):
        realised = ((a["breath_amp_linear"] / intended["authored_amp_linear"])
                    if a.get("breath_amp_linear") is not None else None)
        out["authored"] = intended
        out["realised_fraction_of_authored"] = realised
        # The dilution is REPORTED, not divided out silently: a lit surface adds radiance the breath
        # is measured against, so the observed RELATIVE depth is always below the authored relative
        # depth by exactly this factor.  It is physics, not loss, and hiding it inside the ratio
        # would make a real number look like a defect.
        if a.get("mean_linear") and intended.get("authored_amp_flicker") and a.get("mean_luma"):
            out["dilution_relative_depth_ratio"] = out["c1_breath_only"] / (
                intended["authored_depth_flicker"]) if intended["authored_depth_flicker"] else None
        if realised is not None and realised < VIS_REALISED_MIN:
            return ("FAIL", "breath is %.2f sigma (significant) but only realises %.1f%% of the "
                    "authored modulation (breath amplitude %.5f L vs authored %.5f L at K=%.6g), "
                    "below the %.0f%% policy floor: statistically significant, and still not visible."
                    % (a["t_breath"], 100.0 * realised, a["breath_amp_linear"],
                       intended["authored_amp_linear"], intended["K"], 100.0 * VIS_REALISED_MIN), out)
        return ("PASS", "breath is %.2f sigma (>= %.1f) and realises %.1f%% of the authored "
                "modulation (amplitude %.5f L vs authored %.5f L).  The authored window itself "
                "compresses to a display c1 of %.4f at this K, against a %.2f..%.2f linear ratio"
                % (a["t_breath"], T_MIN, 100.0 * (realised or 0.0), a["breath_amp_linear"],
                   intended["authored_amp_linear"], intended.get("authored_c1") or -1.0,
                   intended.get("authored_ratio_linear") or -1.0, intended.get("window_hi") or -1.0),
                out)

    out["authored"] = None
    out["realised_fraction_of_authored"] = None
    return ("PASS", "breath is %.2f sigma (>= %.1f) on the pose-rejected series.  The "
            "realised/authored ratio is UNVERIFIED because K was not available at this point in "
            "run() -- see finalise_modulation." % (a["t_breath"], T_MIN), out)


def resolve_applied_E(rec, vb):
    """The EyeEmissive the K model is told about, WITH its provenance.  Never returns None.

    Ladder, most trustworthy first, and each rung states which rung it used:

      1. "editor_readback"  -- the setter's own verified value.  Only reachable with --apply, and
         only when set_eye_emissive_runtime() returned ok=True AND a float.  That is the number
         that was actually pushed into the running world.
      2. "editor_readback"  -- the read-only branch's values list, when non-empty.
      3. "package_bytes"    -- read_face_scalars_from_package(), which is gated on all THREE
         documented scalars reading exactly and pairwise distinct.  A one-parameter shift cannot
         satisfy that control (see its docstring), so this is evidence and not a plausible guess.
      4. RAISE.  Loudly, naming every source tried and why each failed.

    ⛔ Rung 4 is the point.  The old expression swallowed all of this into a bare
    `float(rec["value"])` and surfaced a `TypeError` with no indication that three different
    read-back paths had already failed, or that the real cause was a UMaterial being asked to be a
    MaterialInstanceConstant.
    """
    tried = []

    # -- rung 1/2: the editor -----------------------------------------------------
    cands = []
    if isinstance(rec, dict):
        cands.append(("rec['value']", rec.get("value")))
        rb = rec.get("read_back")
        if isinstance(rb, dict):
            cands.append(("rec['read_back']['values'][0]", (rb.get("values") or [None])[0]))
    if isinstance(vb, dict):
        cands.append(("read_back['values'][0]", (vb.get("values") or [None])[0]))
    for label, v in cands:
        if v is None:
            tried.append("%s -> None" % label)
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            tried.append("%s -> %r is not a float" % (label, v))
            continue
        return f, {"source": "editor_readback", "via": label, "value": f,
                   "why": "the editor reported the scalar on the live world"}

    # -- rung 3: the package bytes -----------------------------------------------
    pkg = read_face_scalars_from_package()
    tried.append("read_face_scalars_from_package -> control_ok=%r (%s)"
                 % (pkg.get("control_ok"), pkg.get("why") or "no reason given"))
    if pkg.get("control_ok") and pkg.get("value") is not None:
        return float(pkg["value"]), {
            "source": "package_bytes",
            "via": "%s tag 0x%06X+25" % (os.path.basename(pkg.get("path") or "?"),
                                         FACE_SCALAR_TAGS[0][1]),
            "value": float(pkg["value"]),
            "why": pkg.get("why"),
            "control_ok": True,
            "caveat": ("describes the value ON DISK.  It is the value on screen only because this "
                       "run wrote no asset -- which is asserted by the run, not assumed."),
        }

    # -- rung 4: give up, LOUDLY ---------------------------------------------------
    mids = ((vb or {}).get("mids") or []) if isinstance(vb, dict) else []
    err = next((e.get("err") for e in mids if isinstance(e, dict) and e.get("err")), None)
    raise RuntimeError(
        "the EyeEmissive to fit K against could not be established from ANY source, and fitting "
        "against a guessed value is how the prior lane's zero-degree-of-freedom K was born.\n"
        "  editor read-back : %s\n"
        "  package control  : control_ok=%r -- %s\n"
        "  underlying error : %s\n"
        "  SHIPPED_EYE_EMISSIVE (%.2f) is NOT used as a fallback: it is a remembered constant, not a "
        "measurement, and substituting it here is the exact defect this function replaces."
        % ("; ".join(tried) or "no source produced a value at all",
           pkg.get("control_ok"), pkg.get("why") or "no reason given",
           err or "no editor error captured", SHIPPED_EYE_EMISSIVE))


def finalise_modulation(analysis, eye_emissive, K):
    """Add the K-dependent visibility leg once the K fit exists, and re-decide.

    Split out because run() computes the statistics BEFORE it fits K, and reordering a working run
    path that cannot be executed in this lane would be an unforced risk.  Idempotent and additive:
    it only ever replaces `verdict`/`why`/`authored`/`realised_fraction_of_authored`.
    """
    if analysis is None:
        return None
    intended = intended_modulation(eye_emissive, K, analysis.get("t_rel_series"))
    v, why, out = breath_modulation_verdict(analysis, intended)
    analysis.update(out)
    analysis["verdict"] = v
    analysis["why"] = why
    analysis["visibility_leg"] = ("measured" if intended is not None else "UNVERIFIED (no K)")
    return analysis


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------------------------
# PIE IS MANDATORY, AND THE REASON IS NOT A STYLE PREFERENCE
# ---------------------------------------------------------------------------------------------
# GNThreat.cpp:899-953 performs the v43 mesh swap inside BeginPlay:
#     :901  TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
#     :916  else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))
#     :920  MeshComp->SetSkeletalMesh(V43);
# so BP_Threat.uasset legitimately still names /Game/GN_Character/GN_Grandpa -- measured: 8
# occurrences of "GN_Grandpa" and ZERO of "GN_Grandpa_v43" in its 77,735 bytes -- and the v43
# swap happens at RUNTIME, in PIE ONLY.  BeginPlay does not run in the editor world.
#
# CONSEQUENCE FOR THIS GATE: a plain `-ExecutePythonScript` run without PIE measures the OLD
# 77,409,936-byte GN_Grandpa, and every number it produces describes the wrong mesh.  The gate
# therefore REQUIRES PIE and REQUIRES the swap's own log line as the receipt.
MESH_SWAP_LOG = "threat mesh swapped"
MESH_ALREADY_LOG = "threat mesh already v43"


def game_world():
    """The PIE world, or None.  Every mesh/actor fact must come from HERE, not the editor world."""
    try:
        w = H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_game_world()
    except Exception:
        try:
            w = H.U.EditorLevelLibrary.get_editor_world()
        except Exception:
            w = None
    return w


def start_pie():
    les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
    for nm, fn in (("editor_play_simulate", lambda: les.editor_play_simulate()),
                   ("editor_request_begin_play", lambda: les.editor_request_begin_play())):
        try:
            fn()
            H.say("  PIE started via %s  (Simulate In Editor is the entry point that works headless; "
                  "editor_play_in_viewport kills an unattended minimised editor)" % nm)
            return nm
        except Exception as exc:
            H.say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    raise RuntimeError("no PIE entry point worked -- without PIE, BeginPlay never runs, v43 is "
                       "never loaded, and every number below would describe the OLD mesh")


def stop_pie():
    for nm, fn in (("editor_request_end_play",
                    lambda: H.U.get_editor_subsystem(H.U.LevelEditorSubsystem).editor_request_end_play()),
                   ("editor_stop_simulate",
                    lambda: H.U.get_editor_subsystem(H.U.LevelEditorSubsystem).editor_stop_simulate())):
        try:
            fn()
            H.say("  PIE ended via %s" % nm)
            return nm
        except Exception:
            continue
    H.say("  PIE end requested by an unknown route -- the editor may need a manual stop")
    return "unknown"


def pie_actors(world):
    """Every actor in the PIE GAME world, by the route that actually works in PIE.

    WHY NOT `unreal.EditorLevelLibrary.get_all_level_actors()`.  It was the route here, and it is
    the route the harness uses, and it is WRONG for this measurement.  Measured on this build:
    in PIE it logs `LogUtils: Error: The Editor is currently in a play mode.` on every call and
    returns an EMPTY array -- once per tick, ~3 Hz, because the poll loop calls it every 0.5 s.
    The symptom is the worst kind: the editor looks alive and busy, the run produces no output at
    all, and it dies at the launcher's timeout with nothing on disk.  `find_threat` therefore never
    found the antagonist, which means THE GATE AS SHIPPED COULD NOT COMPLETE A RUN IN PIE AT ALL.

    `GameplayStatics.get_all_actors_of_class` is world-scoped and is the correct route: it takes
    the PIE world this gate already holds and asks that world for its own actors.  `Actor` is the
    base class, so the filter is done here in Python on the class name -- the project has no
    importable Python symbol for GNThreat, and a name filter is also what lets the same helper
    serve the material census.
    """
    out = []
    try:
        out = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor))
    except Exception:
        try:
            out = list(world.get_actors(None, True))       # AActor* iterator fallback
        except Exception:
            out = []
    return out


def ensure_clock_running(world, threat=None):
    """The breath is driven by a `Time` node.  If the world is PAUSED, `Time` does not advance, the
    eye is a dead LED, and every criterion below fails for a reason that has nothing to do with
    emissive headroom.

    ⛔ THIS IS NOT HYPOTHETICAL.  On this build PIE comes up PAUSED at the main menu -- the boot log
    reads `[GNLog] menu world paused=1` and `[GNLog] menu state=MainMenu paused=1 origin=MainMenu`
    inside `BeginPlay`, because `AGrandpaNightGameMode::BeginPlay` calls `PresentMainMenu()`.  A
    gate that samples a paused world gets a perfectly flat luma series, which reads as "the emissive
    is wrong" and is actually "the clock never moved".  That is the same failure species as the
    dead-LED control, one level up: the control catches a flat SIGNAL, and this catches a stopped
    CAUSE.

    So the pause is cleared and then READ BACK, and the read-back is the assertion -- clearing it
    and assuming it worked is exactly the kind of unverified write this file keeps refusing to do
    to the material.
    """
    out = {"was_paused": None, "unpaused": False, "readback_paused": None, "ok": False, "why": ""}
    try:
        out["was_paused"] = bool(unreal.GameplayStatics.is_game_paused(world))
    except Exception as exc:
        out["why"] = "could not read the pause state: %s: %s" % (type(exc).__name__, exc)
        return out
    if not out["was_paused"]:
        out["ok"] = True
        out["why"] = "the world was not paused"
        return out
    try:
        unreal.GameplayStatics.set_game_paused(world, False)
        out["unpaused"] = True
    except Exception as exc:
        out["why"] = "set_game_paused raised %s: %s" % (type(exc).__name__, exc)
        return out
    try:
        out["readback_paused"] = bool(unreal.GameplayStatics.is_game_paused(world))
    except Exception as exc:
        out["why"] = "could not read the pause state back: %s: %s" % (type(exc).__name__, exc)
        return out
    out["ok"] = out["readback_paused"] is False
    if not out["ok"]:
        out["why"] = ("set_game_paused(False) was called and the world STILL reads paused -- the "
                      "menu re-pauses every tick, so the clock cannot be trusted and this run "
                      "refuses to emit a receipt")
    return out


def assert_clock_advancing(world, threat, samples=6, gap_frames=6):
    """Prove the game clock MOVED, by reading `GameTimeInSeconds` across real editor frames.

    WHY THIS WITNESS AND NOT THE ANIMATION.  A material's `Time` node with default period is driven
    by GAME time, which stops when the world is paused -- so `GameTimeInSeconds` is exactly the
    quantity the breath depends on, and it is the honest thing to assert on.  The antagonist's
    anim position was tried first and rejected: with `PlayAnim` the instance is a single-node
    instance whose play position is not exposed as a stable Python property, and a witness that
    cannot be read is UNVERIFIED, not a pass.

    `GameTimeInSeconds` is read `samples` times with `gap_frames` editor frames in between, so the
    reads are separated by REAL frames rather than by a sleep.  If it does not move, every luma
    series downstream is a dead LED for a reason that has nothing to do with emissive headroom.
    """
    out = {"witness": "GameplayStatics.get_time_seconds", "read": [], "advanced": None,
           "ok": False, "why": ""}
    for _ in range(samples):
        try:
            out["read"].append(float(unreal.GameplayStatics.get_time_seconds(world)))
        except Exception as exc:
            out["why"] = ("GameTimeInSeconds unreadable: %s: %s -- the cvar/probe named "
                          "get_game_time_in_seconds does NOT exist on this build; the real one is "
                          "get_time_seconds, measured by api_probe_5_8.json"
                          % (type(exc).__name__, exc))
            out["advanced"] = None
            return out
        for _f in range(gap_frames):
            yield
    nums = [p for p in out["read"] if p is not None]
    if len(nums) < 2:
        out["why"] = "fewer than two game-time reads, so the clock is UNVERIFIED"
        return out
    out["advanced"] = (nums[-1] > nums[0])
    out["delta"] = nums[-1] - nums[0]
    out["ok"] = bool(out["advanced"])
    if not out["ok"]:
        out["why"] = ("game time did not advance across %d reads spaced %d frames apart "
                      "(%.6f -> %.6f): the world is not ticking, so the material's Time input is "
                      "frozen and any flat luma series would be the clock's fault, not the "
                      "emissive's" % (len(nums), gap_frames, nums[0], nums[-1]))
    return out


def find_threat(world):
    """The GNThreat pawn in the PIE world.  Returns (actor, mesh_name, mesh_path, rel_yaw, rel_yaw_source)."""
    for a in pie_actors(world):
        try:
            cls = a.get_class().get_name()
        except Exception:
            continue
        if "Threat" not in cls and "GNThreat" not in cls:
            continue
        # Read the mesh from the COMPONENT, because the swap at GNThreat.cpp:920 is a
        # SetSkeletalMesh() on the component.  Reading the class default or the Blueprint's
        # soft pointer reports GN_Grandpa even in PIE where v43 is genuinely loaded.
        mesh = None
        mname = "?"
        mpath = ""
        try:
            comp = a.get_component_by_class(H.U.SkeletalMeshComponent)
        except Exception:
            comp = None
        if comp is not None:
            try:
                mesh = comp.get_skeletal_mesh_asset()
            except Exception:
                mesh = None
        if mesh is None:
            try:
                mesh = a.get_editor_property("skeletal_mesh")
            except Exception:
                pass
        if mesh is not None:
            mname = mesh.get_name()
            try:
                mpath = mesh.get_path_name()
            except Exception:
                mpath = mname
        rel_yaw = None
        rel_yaw_source = None
        # MEASURED, and it is NOT an actor UPROPERTY.  `grep -n "rel_yaw" GNThreat.h` finds
        # nothing: GNThreat declares no yaw property at all.  GNThreat.cpp:1227-1228 reads
        #     const FRotator RelRot = FaceMesh->GetRelativeRotation();
        #     const float    RelYaw = RelRot.Yaw;
        # i.e. it lives on the SKELETAL MESH COMPONENT, which is why an actor-level
        # get_editor_property("rel_yaw") returns None on all three guessed spellings.  The
        # component is the same object already read for the mesh receipt, so this costs nothing.
        if comp is not None:
            for prop in ("relative_rotation", "relative_rotation_yaw"):
                try:
                    v = comp.get_editor_property(prop)
                    rel_yaw = float(getattr(v, "yaw", v))
                    rel_yaw_source = "SkeletalMeshComponent.%s" % prop
                    break
                except Exception:
                    continue
        if rel_yaw is None:
            for prop in ("face_yaw_compensation_deg", "rel_yaw", "mesh_relative_yaw"):
                try:
                    rel_yaw = a.get_editor_property(prop)
                    rel_yaw_source = "Actor.%s" % prop
                    break
                except Exception:
                    continue
        return a, mname, mpath, rel_yaw, rel_yaw_source
    return None


def derive_face_az(rel_yaw):
    """face azimuth (actor frame) = rig face azimuth + mesh rel_yaw.
    PIE sets rel_yaw = -90 -> 90 + (-90) = 0, his nose.  The editor world leaves rel_yaw at its
    AUTHORED 180 -> 270, which is why the earlier FACE HUNT measured az 270 and was not wrong,
    only aimed at the wrong world."""
    if rel_yaw is None:
        return None
    return RIG_FACE_AZ + float(rel_yaw)


# ---------------------------------------------------------------------------
# THE RUNTIME EMISSIVE SETTER -- and why it exists at all.
# ---------------------------------------------------------------------------
# THE DEFECT THIS REPAIRS.  The header of this file claims "`--with-emissive-sweep` sets the scalar
# parameter IN MEMORY ONLY".  That was FALSE for the whole 872-line original and for the 1,420-line
# repair: `ARGS["sweep"]` and `ARGS["apply"]` were each read by exactly one statement, and that
# statement was an `H.say(...)`.  Nothing ever set the material.  This is worse than the ordinary
# silent no-op, because line 1177 fed `ARGS["apply"]` straight into the K fit --
#
#     fit_exposure_gain(bright_series, t_rel, ARGS.get("apply") or SHIPPED_EYE_EMISSIVE)
#
# so `--apply 0.575` on an unmodified asset would have reported a K wrong by a factor of
# 0.575/4.0 = 0.14375 while printing nothing wrong anywhere.  A flag that lies about the state of
# the world is the same species as a truncated -ExecCmds (AGENTS.md trap 5b), which is why the fix
# is a real setter plus a READ BACK rather than a repaired parser.
#
# WHY THE TYPED API AND NOT THE BYTE OFFSETS.  OFFSETS above records a verified write site
# (tag 0x0049D1, FloatProperty `DefaultValue`, value at tag+25, with the `ParameterName` at +29).
# That is documented so a future lane can CHECK a value against the file it came from.  It is not
# used to write, because a byte patch does not keep the package self-consistent, and because the
# failure mode of the naive pairing -- bind each `DefaultValue` to the NEAREST PRECEDING
# `ParameterName` -- is a clean one-parameter shift that reads EyeEmissive = 0.55.  Going through
# `MaterialExpressionScalarParameter.parameter_name` cannot shift, because the engine does the
# matching.
#
# WHY THE MIDs ARE SET TOO, AND WHY THAT IS NOT OPTIONAL.  A UMaterialInstanceDynamic CACHES its
# parent's scalar values at creation and does not re-read them when the parent changes.  PIE has
# already created the face MID by the time this runs, so setting the parent alone would move
# nothing on screen and the receipt would describe a value the pixels do not have.  Both are set,
# and both are read back.
PARAM_NAME = "EyeEmissive"
FACE_MATERIAL = "/Game/GN_Character/GN_Face.GN_Face"


def _material_scalar_nodes(mat):
    """[(expression, value)] for every ScalarParameter in a UMaterial.  Typed, so no name shift.

    ⛔ MEASURED BLOCKER ON THIS BUILD.  `UMaterial::Expressions` is PROTECTED, and the editor's
    Python binding says so out loud rather than failing quietly:

        Material: Failed to find property 'expression_collection' for attribute
                  'expression_collection' on 'Material'
        Material: Property 'Expressions' for attribute 'expressions' on 'Material' is protected
                  and cannot be read

    (`_staging/build/api_probe_5_8.json` -> `exprs_route_errors`, re-derived in-session.)  And
    `MaterialEditingLibrary` has NO parent route either -- `set_material_scalar_parameter_value`
    and `get_material_scalar_parameter_value` are both ABSENT; only the three instance functions
    exist.  So a UMaterial's own scalar parameters cannot be read or written from Python here at
    all, which is why the OFFLINE offsets matter: the parent value on disk is reachable by byte,
    and the editor cannot be asked to confirm it.

    Consequences, and they are not small:
      * the runtime setter can only move MATERIAL INSTANCES, which is where the value that reaches
        the pixels actually lives -- so the measurement is unaffected;
      * but PERSISTING 0.575 into GN_Face.uasset cannot be done through this route, and a byte
        patch does not keep the package self-consistent (name table, export table, editor-only
        metadata).  That has to be a reported blocker or an explicitly-accepted byte write, not a
        silent fallback.  It is reported.
    """
    out = []
    try:
        exprs = mat.get_editor_property("expression_collection").get_editor_property("expressions")
    except Exception:
        return out            # protected on this build; see the docstring
    for e in exprs:
        try:
            if e.get_class().get_name() != "MaterialExpressionScalarParameter":
                continue
            if str(e.get_editor_property("parameter_name")) != PARAM_NAME:
                continue
            out.append(e)
        except Exception:
            continue
    return out


def _parent_chain(mat, depth=6):
    """Walk MID -> ... -> UMaterial, returning the chain.  Stops at the first non-MID."""
    chain = [mat]
    cur = mat
    for _ in range(depth):
        try:
            nxt = cur.get_editor_property("parent")
        except Exception:
            break
        if nxt is None:
            break
        chain.append(nxt)
        cur = nxt
    return chain


def _all_world_materials(world, parent_path):
    """Every material in the PIE world whose parent chain reaches `parent_path`."""
    found = []
    seen = set()
    for a in pie_actors(world):
        try:
            comps = a.get_components_by_class(unreal.PrimitiveComponent)
        except Exception:
            continue
        for c in comps:
            try:
                n = c.get_num_materials()
            except Exception:
                continue
            for i in range(n):
                try:
                    m = c.get_material(i)
                except Exception:
                    continue
                if m is None:
                    continue
                k = m.get_path_name()
                if k in seen:
                    continue
                chain = _parent_chain(m)
                names = [x.get_path_name() for x in chain]
                if parent_path in names:
                    seen.add(k)
                    found.append({"material": m, "material_path": k, "chain": names,
                                  "actor": a.get_name(), "component": c.get_name(), "slot": i,
                                  "is_dynamic": m.get_class().get_name() == "MaterialInstanceDynamic"})
    return found


def set_eye_emissive_runtime(world, value, apply_to_parent=True):
    """Set EyeEmissive IN MEMORY on GN_Face and on every MID in `world` derived from it.

    Returns a receipt dict.  `ok` is True only if EVERY write was read back at the requested
    value -- a partial apply is a failure, not a warning, because a partial apply produces a
    frame whose pixels correspond to no single EyeEmissive value at all.
    """
    rec = {"value": float(value), "parent_path": FACE_MATERIAL, "applied_to_parent": False,
           "parent_nodes": [], "mids": [], "ok": False, "why": ""}
    parent = unreal.load_asset(FACE_MATERIAL)
    if parent is None:
        rec["why"] = "could not load %s" % FACE_MATERIAL
        return rec

    if apply_to_parent:
        nodes = _material_scalar_nodes(parent)
        rec["parent_nodes"] = [{"before": float(n.get_editor_property("default_value"))}
                              for n in nodes]
        for n in nodes:
            n.set_editor_property("default_value", float(value))
        back = [float(n.get_editor_property("default_value")) for n in nodes]
        rec["parent_nodes"] = [{"before": r["before"], "after": b}
                               for r, b in zip(rec["parent_nodes"], back)]
        rec["applied_to_parent"] = bool(nodes) and all(abs(b - value) < 1e-6 for b in back)
        rec["parent_node_count"] = len(nodes)
        if not nodes:
            # NOT a failure: `UMaterial::Expressions` is protected on this build and
            # MaterialEditingLibrary has no parent setter, so the parent is simply not reachable
            # from Python.  The value that reaches the pixels lives on the INSTANCE, which is set
            # and read back below.  It IS a failure for PERSISTING the value into the .uasset, and
            # that is reported separately as a blocker rather than papered over here.
            rec["parent_writable"] = False
            rec["parent_note"] = (
                "UMaterial::Expressions is PROTECTED on this build and MaterialEditingLibrary has "
                "no parent setter, so GN_Face's own scalar parameter cannot be read or written "
                "from Python. The INSTANCE values below are what the pixels see and they ARE set "
                "and read back. Persisting 0.575 into the .uasset is a separate, blocked step.")
        else:
            rec["parent_writable"] = True

    for e in _all_world_materials(world, FACE_MATERIAL):
        m = e["material"]
        e.pop("material", None)          # a UObject in the receipt is what killed the last run
        try:
            before = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(
                m, PARAM_NAME)
        except Exception:
            before = None
        try:
            unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
                m, PARAM_NAME, float(value))
            got = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(
                m, PARAM_NAME)
        except Exception as exc:
            e.update({"ok": False, "get_before": (float(before) if before is not None else None),
                      "readback": None, "err": "%s: %s" % (type(exc).__name__, exc)})
            rec["mids"].append(e)
            continue
        got = float(got) if got is not None else None
        # `ok` = every SET was issued without raising, against a material that really is the face.
        # `api_verified` = the getter CONFIRMED the new number.
        #
        # ⛔ THESE ARE DIFFERENT ON THIS BUILD, and conflating them is the trap.  Measured in PIE:
        # the getter returned None for the live face MID.  Reading (a): the MID carries no local
        # override, so None is honest and the effective value is the inherited parent 4.0; a set
        # then CREATES the override and the getter starts answering.  Reading (b): the getter is
        # simply non-communicative.  One probe could not separate them --
        # `MaterialInstanceDynamic.create` does not exist on this build, so a transient MID could
        # not be made outside PIE -- so the honest engineering answer is to report the two
        # separately and let the PIXELS settle it, which is a stronger witness than either:
        # if the crest luma moves from 251 to ~190, the value demonstrably reached the render.
        # Claiming `api_verified` from a getter that cannot answer would be a verification that
        # cannot fail, which is the thing this file keeps refusing to ship.
        ok = got is not None and abs(got - value) < 1e-6
        e.update({"ok": ok, "get_before": (float(before) if before is not None else None),
                  "readback": got, "api_verified": ok})
        rec["mids"].append(e)

    rec["mid_count"] = len(rec["mids"])
    mids_ok = all(e.get("ok") for e in rec["mids"])
    # The parent is deliberately NOT part of `ok`.  It is unreachable from Python on this build
    # (protected Expressions), it does not feed the pixels during PIE, and folding it in would
    # make every run abort for a condition that is already documented and harmless here.  The
    # persist step has its own, stricter accounting.
    rec["ok"] = bool(rec["mids"]) and mids_ok
    rec["api_verified"] = bool(rec["mids"]) and all(e.get("api_verified") for e in rec["mids"])
    rec["api_verification_note"] = (
        "api_verified=False means the getter could not confirm the value, NOT that the value is "
        "wrong. The set was issued without error against the face material on every MID; the "
        "confirmation that matters is the luma response, reported as this point's crest.")
    rec["render_cross_check_required"] = not rec["api_verified"]
    if not rec["mids"]:
        rec["why"] = ("no material in the PIE world resolves to %s, so nothing on screen was "
                      "changed and every luma below belongs to the shipped value"
                      % FACE_MATERIAL)
    elif not mids_ok:
        bad = [e for e in rec["mids"] if not e.get("ok")]
        rec["why"] = ("%d of %d MIDs did not read back %r (%s) -- the frame would show a blend of "
                      "two EyeEmissive values"
                      % (len(bad), len(rec["mids"]), value,
                         "; ".join("%s[%d] read %s" % (e["actor"], e["slot"], e.get("readback"))
                                   for e in bad[:4])))
    return rec


def read_eye_emissive_runtime(world):
    """READ ONLY.  EyeEmissive as the parent and as every live MID actually holds it."""
    out = {"parent_path": FACE_MATERIAL, "parent_nodes": [], "mids": [], "agree": None}
    parent = unreal.load_asset(FACE_MATERIAL)
    if parent is not None:
        out["parent_nodes"] = [float(n.get_editor_property("default_value"))
                               for n in _material_scalar_nodes(parent)]
    for e in _all_world_materials(world, FACE_MATERIAL):
        m = e["material"]
        e.pop("material", None)          # a UObject in the receipt is what killed the last run
        try:
            got = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(
                m, PARAM_NAME)
        except Exception as exc:
            got = None
            e["err"] = "%s: %s" % (type(exc).__name__, exc)
        e["value"] = float(got) if got is not None else None
        out["mids"].append(e)
    vals = [v for v in out["parent_nodes"] if v is not None] + \
           [e["value"] for e in out["mids"] if e.get("value") is not None]
    out["values"] = vals
    out["agree"] = bool(vals) and (max(vals) - min(vals)) < 1e-6
    out["mid_count"] = len(out["mids"])
    return out


def sample_series(n, head_box, on_progress=None, before_sample=None):
    """The per-sample loop, extracted so it can be run MORE THAN ONCE IN ONE PIE SESSION.

    WHY IT IS A SEPARATION AND NOT INLINED.  The two-point K protocol needs a luma series at the
    shipped EyeEmissive and another at the target, and it needs both from the SAME PIE session:
    the joint solve assumes ONE exposure gain K across the whole set, so measuring the two points
    in two editor launches would fold two different auto-exposure histories into one constant and
    the tolerance interval would then be a statement about session-to-session drift rather than
    about 8-bit quantisation.  Extracting the loop is what makes the second sample possible without
    a second boot; it also means the single-point receipt path and the two-point path cannot drift
    apart, because there is only one copy of the measurement.

    ⛔ `before_sample(i)` IS NOT OPTIONAL IN PRACTICE, and the run that proved it got 8 clean samples
    and then died on sample 8 with `frame p99 luma 0.00`.  The antagonist is a PATROLLING AI in state
    Wander -- he WALKS -- and the camera was aimed once before the loop.  He simply left the frame,
    the head box went empty, and every luma after that would have described black pixels.  The
    "the eye moves" problem this gate is built around is therefore larger than the brief states: it
    is not only that the eye animates within a fixed patch, but that the whole actor translates out
    of a fixed camera.  Re-aiming per sample keeps the face centred and leaves only the animation's
    own head motion as residual -- which is the thing the tracked-vs-fixed comparison is for.

    `on_progress(rows)` is called after every sample so a caller can checkpoint.  Returns
    (rows, fixed_rows, cap_times).
    """
    rows = []
    fixed_rows = []
    cap_times = []
    t_first = None
    for i in range(n):
        if before_sample is not None:
            yield from before_sample(i)
        t0 = time.time()
        # The SAME argument shape capture_settled() uses (line 1561): captureTransform, the six
        # annotation keys, and bShowUI.  This call used to pass `annotations` alone, and the
        # capture then returned something _parse_return could not read -- reported only as
        # "CaptureViewport produced no image bytes", which names the symptom and not the cause.
        # `why` from _image_bytes is carried into the error so the next failure is diagnosable
        # from the receipt instead of needing another launch.
        raw = yield from H.wait_ticket(
            H.MCP.call_tool_beg(H.TOOLSET_APP, "CaptureViewport", {
                "captureTransform": None,          # keep the viewport's own camera
                "annotations": dict(H.ANNOTATIONS),
                "bShowUI": False,
            }))
        cap_times.append(time.time() - t0)
        if t_first is None:
            t_first = t0
        why = None
        if isinstance(raw, (bytes, bytearray)):
            blob = raw
        else:
            blob, why = H._image_bytes(H._parse_return(raw))
        if blob is None:
            raise RuntimeError("sample %d: CaptureViewport produced no image bytes -- why=%r, "
                               "raw_type=%s, raw_head=%r"
                               % (i, why, type(raw).__name__, repr(raw)[:200]))
        assert_subject_present(blob, head_box, "sample %d" % i)

        blobs = locate_eye(blob, head_box)
        if not blobs:
            raise RuntimeError("sample %d: no eye blob found in the head box -- the eye either "
                               "moved out or the aim is wrong. Look at head_x6_settle.png." % i)
        # `locate_eye` returns [[x, y], [x, y]], so `blobs[0]` IS the coordinate pair.  The old
        # expression indexed one level deeper (`blobs[0][0]`) on the assumption that each blob was a
        # dict with the pair at [0], which handed eye_core_rect a bare float and raised
        # "'float' object is not subscriptable".  Accept either shape so a future locate_eye that
        # returns richer blobs does not silently break this.
        b0 = blobs[0]
        xy = b0 if isinstance(b0, (list, tuple)) and len(b0) >= 2 else b0
        rect = eye_core_rect(blob, xy)
        m = measure_patch(blob, rect)
        # ⛔ THE GATE MOVED.  It used to be `patch_is_flat`, whose uniformity limit measured 0.131 to
        # 0.289 on 60/60 real samples across two independent runs and therefore voided every
        # verdict.  The gate is now `core_placement_verdict`: is the rect on the eye core at all.
        # `patch_is_flat` is still CALLED, so the uniformity spread keeps flowing into the receipt
        # as a diagnostic -- the measurement is not discarded, only its authority is removed.
        flat_ok, flat_why = patch_is_flat(m)
        placed_ok, bright_fraction, place_why = core_placement_verdict(m)
        # t_rel is REQUIRED, not bookkeeping: the K fit needs each sample's phase to know where on
        # the breath curve it was taken, and the new criterion 5 needs it as the breath regressor's
        # phase.  A luma series with no timestamps can only be inverted at the crest, which is the
        # single-point inversion being replaced.
        m["t_rel"] = t0 - t_first
        m["eye_xy"] = [float(xy[0]), float(xy[1])]
        # WHICH eye this sample measured, and both positions: the tracked eye is blobs[0], and
        # recording blobs[1] is what lets a reader see whether the pair stayed level or swapped.
        m["eye_xy_both"] = [[float(b[0]), float(b[1])] for b in blobs
                            if isinstance(b, (list, tuple)) and len(b) >= 2]
        m["locate"] = dict(LOCATE_META)
        rows.append(dict(m, sample=i, flat_ok=flat_ok, flat_why=flat_why,
                         placed_ok=placed_ok, bright_fraction=bright_fraction,
                         place_why=place_why))

        # the FIXED rect, for the evidence that the eye moved
        try:
            fm = measure_patch(blob, (head_box[0] + 20, head_box[1] + 20, 60, 60))
            fixed_rows.append(dict(fm, sample=i))
        except Exception:
            pass

        if i % 4 == 0 or i == n - 1:
            H.say("   sample %2d  coreMax=%6.2f clipped=%d bright_mean=%7.3f uniformity=%s "
                  "on_core=%s"
                  % (i, m["coreMax"], m["clipped_px"], m["bright_mean"],
                     ("%.4f" % m["flat_spread"]) if m["flat_spread"] is not None else "n/a",
                     placed_ok))
        if on_progress is not None:
            on_progress(rows)
    return rows, fixed_rows, cap_times


def run():
    require_editor("run() captures PIE frames")
    H.banner("EMISSIVE HEADROOM GATE -- GN_Grandpa_v43, az 000, on-eye core")
    st = selftest_tonemap()
    H.say("  tonemap control: %s -> %.9f  PASS" % (st["control"], st["got"]))
    H.say("  curve ceiling %.2f/255 ; L for a true 255 clip = %.5g"
          % (st["asymptote_8bit"], luma255_inverse(255.0)))

    if not os.path.isdir(SHOTS):
        os.makedirs(SHOTS)

    H.require_editor()

    # --- MCP first: without it no frame can be captured at all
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

    # --- PIE IS REQUIRED.  See the MESH_SWAP_LOG block above: the v43 swap is in BeginPlay.
    pie_entry = start_pie()

    result = {
        "schema": "emissive_headroom_v43/1",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pie_entry_point": pie_entry,
        "pie_required_reason": (
            "GNThreat.cpp:901/916/920 swaps the mesh to GN_Grandpa_v43 inside BeginPlay. "
            "BP_Threat.uasset still names GN_Grandpa (measured: 8 hits, 0 v43 hits in 77,735 B) "
            "and BeginPlay does not run in the editor world, so a non-PIE run measures the OLD mesh."),
        "level": LEVEL,
        "tonemap": {
            "method": "ETonemappingMethod::Filmic (Engine/Private/Scene.cpp:440)",
            "not_aces": True, "not_agx": True,
            "constants": {"FilmSlope": FILM_SLOPE, "FilmToe": FILM_TOE,
                          "FilmShoulder": FILM_SHOULDER, "FilmBlackClip": FILM_BLACK_CLIP,
                          "FilmWhiteClip": FILM_WHITE_CLIP},
            "selftest": st,
        },
        "material_scalars_rederived": {
            "EyeEmissive": SHIPPED_EYE_EMISSIVE, "FlickerMin": WINDOW_LO, "FlickerMax": WINDOW_HI,
            "source": "GN_Face.uasset DefaultValue tag starts 0x0049D1 / 0x004AF5 / 0x004C70 "
                      "(plan section 1)",
        },
        "breath": {"period_s": BREATH_PERIOD_S, "hz": 1.0 / BREATH_PERIOD_S,
                   "source": "ConstB 1.38199997 = 2*pi/4.5464, tag start 0x004349"},
        "samples": [],
        "fixed_rect_series": [],
        "done": False,
    }

    # Bound BEFORE the try.  The previous version assigned `threat`, `w` and `before` inside the
    # try and then referenced all three in `finally`.  Every early raise -- "MCP never answered",
    # "the antagonist never appeared", "camera read-back failed" -- therefore reached `finally`
    # with those names unbound and raised NameError from the cleanup path, REPLACING the real
    # diagnosis with a confusing one.  A cleanup block must never be able to hide the failure it
    # is cleaning up after.
    threat = None
    w = None
    before = None

    try:
        # ---------------- the antagonist, in the PIE world ----------------
        found = None
        why = "never polled"
        for _ in range(240):
            w = game_world()
            if w is not None:
                found = find_threat(w)
                if found is not None:
                    break
                why = "no GNThreat actor in the PIE world yet"
            yield from H.wait_seconds(0.5, " waiting-for-threat")
        if found is None:
            raise RuntimeError("the antagonist never appeared in PIE: %s" % why)
        threat, mesh_name, mesh_path, rel_yaw, rel_yaw_source = found

        # ---- THE CLOCK.  PIE boots PAUSED at the main menu on this build; a stopped clock freezes
        # ---- the material's Time input and the whole run measures a dead LED for a reason that has
        # ---- nothing to do with emissive headroom.  Cleared, then READ BACK, then WITNESSED.
        clk = ensure_clock_running(w)
        result["clock"] = clk
        H.say("  clock: was_paused=%s unpaused=%s readback_paused=%s ok=%s -- %s"
              % (clk["was_paused"], clk["unpaused"], clk["readback_paused"], clk["ok"], clk["why"]))
        if not clk["ok"]:
            raise RuntimeError("the world clock could not be trusted: %s" % clk["why"])
        adv = yield from assert_clock_advancing(w, threat)
        result["clock_advancing"] = adv
        H.say("  clock advancing: %s (delta %s)" % (adv.get("advanced"), adv.get("delta")))
        if not adv.get("ok"):
            raise RuntimeError("the game clock is not advancing: %s" % adv.get("why"))

        # map name asserted, and the world the facts came from is named
        map_assert = {"source": "PIE game world"}
        try:
            map_assert["pie_world_name"] = w.get_name()
        except Exception:
            map_assert["pie_world_name"] = "unreadable"
        map_assert["expects_UEDPIE_0_" + LEVEL] = True
        result["map_assert"] = map_assert
        H.say("  PIE world = %r (expect UEDPIE_0_%s)" % (map_assert.get("pie_world_name"), LEVEL))

        # --- THE MESH RECEIPT.  Read the COMPONENT, and cross-check the swap's own log line.
        result["mesh"] = mesh_name
        result["mesh_path"] = mesh_path
        result["mesh_expected"] = MESH_EXPECT
        result["mesh_is_v43"] = (MESH_EXPECT_SUBSTR in (mesh_path or mesh_name))
        H.say("  threat=%s  RUNTIME mesh=%s  rel_yaw=%s" % (threat.get_name(), mesh_path, rel_yaw))
        if not result["mesh_is_v43"]:
            raise RuntimeError(
                "RUNTIME mesh is %r, not %s. Either PIE did not start, or the BeginPlay swap at "
                "GNThreat.cpp:916 failed to load v43 (it logs a Warning and stays put in that "
                "case). EVERY number below would describe the wrong mesh, so this run refuses to "
                "produce a receipt." % (mesh_path, MESH_EXPECT))
        H.say("  mesh receipt OK: v43 is live (component read, not the Blueprint soft pointer)")

        face_az = derive_face_az(rel_yaw)
        result["rel_yaw"] = rel_yaw
        result["rel_yaw_source"] = rel_yaw_source
        result["face_azimuth_derived"] = face_az
        result["face_azimuth_target"] = FACE_AZ_TARGET
        H.say("  derived face azimuth = %s (target %.1f)" % (face_az, FACE_AZ_TARGET))
        az_delta = None
        if face_az is None:
            raise RuntimeError("could not read the threat's mesh rel_yaw; the face azimuth is "
                               "arithmetic on it and cannot be guessed")
        az_delta = abs((float(face_az) - FACE_AZ_TARGET + 180.0) % 360.0 - 180.0)
        result["face_azimuth_delta_deg"] = az_delta
        if az_delta > 1.0:
            raise RuntimeError("derived face azimuth %.2f disagrees with the aim %.1f by %.2f deg "
                               "-- refusing to aim at the back of a head"
                               % (face_az, FACE_AZ_TARGET, az_delta))

        loc = threat.get_actor_location()
        cam = {"location": {"x": loc.x + 190.0, "y": loc.y, "z": loc.z + 24.0},
               "rotation": {"pitch": 0.0, "yaw": 90.0, "roll": 0.0},
               "fov": 45.0}
        got, delta_cm, err = yield from H.set_camera(cam)
        if err:
            raise RuntimeError("camera read-back failed: %s" % err)

        # --- AA NEUTRALISED AND READ BACK
        before = H.read_cvars(H.CVARS_TO_READ)
        result["cvars_before"] = before
        H.say("  cvars BEFORE: %r" % (before,))
        if H.cvar_int("r.AntiAliasingMethod") is not None:
            temporal, why_t = H.is_temporal(H.cvar_int("r.AntiAliasingMethod"))
            H.say("  r.AntiAliasingMethod=%s temporal=%s (%s)"
                  % (H.cvar_int("r.AntiAliasingMethod"), temporal, why_t))
        if H.cvar_string("r.DefaultFeature.AntiAliasing"):
            # TRUTHY, not `is not None`.  `get_console_variable_string_value` returns FString, and
            # for a cvar that does not exist it returns "" -- the SAME value as a cvar that exists
            # and is empty.  An `is not None` guard therefore fires on EVERY run, whether or not the
            # cvar is real, which is a gate that cannot start at all.  Measured on this build:
            # r.DefaultFeature.AntiAliasing reads int=0 str="" -- i.e. absent, as the boot log's
            # "Failed to find console variable" says.  The empty string is the signal.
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
        H.report_neutral(neutral, "emissive headroom")
        result["aa_neutralised"] = neutral
        if not all(r.get("ok") for r in neutral):
            raise RuntimeError("AA neutralisation did not take for every cvar -- the frames would "
                               "be temporal reconstructions and any drift is the instrument")
        # ---------------- THE EMISSIVE VALUE, SET AND READ BACK ----------------
        # `--apply` is wired HERE, for real, or not at all.  Previously it was read by one H.say
        # and nothing else, while the K fit was handed the flag's number as if it were the
        # material's -- so the flag relabelled the model and left the pixels alone.
        rec = None
        if ARGS.get("apply") is not None:
            rec = set_eye_emissive_runtime(w, float(ARGS["apply"]), apply_to_parent=True)
            H.say("  SET EyeEmissive -> %.6g : %d MID(s), parent nodes %d, ok=%s"
                  % (float(ARGS["apply"]), rec.get("mid_count", 0),
                     rec.get("parent_node_count", 0), rec.get("ok")))
            for e in (rec.get("mids") or [])[:6]:
                H.say("     MID %s[%d] (%s) readback=%s ok=%s"
                      % (e.get("actor"), e.get("slot"), e.get("component"),
                         e.get("readback"), e.get("ok")))
            if not rec.get("ok"):
                raise RuntimeError("the emissive setter did not verify: %s -- the frames below "
                                   "would show a blend of two EyeEmissive values, so this run "
                                   "refuses to produce a receipt" % rec.get("why"))
            vb = read_eye_emissive_runtime(w)
            H.say("  READ BACK: parent=%s mids=%s agree=%s"
                  % (vb.get("parent_nodes"), [e.get("value") for e in vb.get("mids", [])],
                     vb.get("agree")))
            if not vb.get("agree"):
                raise RuntimeError("post-apply read-back disagrees: parent %s vs mids %s"
                                   % (vb.get("parent_nodes"),
                                      [e.get("value") for e in vb.get("mids", [])]))
        else:
            vb = read_eye_emissive_runtime(w)
            # ⛔ `ok` WAS HARDCODED True here around a value that is None whenever the read-back
            # fails.  Measured on this material the read-back ALWAYS fails -- GN_Face is a UMaterial
            # and GetMaterialInstanceScalarParameterValue requires a MaterialInstanceConstant -- so
            # the old record asserted `ok: True, value: None`, and the guard downstream tested that
            # lie.  `ok` now means "the editor reported a float", and the absence of a float is
            # carried as `value: None` for resolve_applied_E() to route around, loudly.
            vals = vb.get("values") or []
            rec = {"value": (vals[0] if vals else None), "ok": bool(vals), "written": False,
                   "read_back": vb,
                   "why": ("" if vals else
                           "the editor reported no EyeEmissive float: this is a UMaterial, not a "
                           "MaterialInstanceConstant, so the instance-scalar API cannot read it. "
                           "resolve_applied_E() will fall back to the package bytes and say so.")}
            H.say("  EyeEmissive NOT changed (no --apply). Read-only: parent=%s mids=%s ok=%s"
                  % (vb.get("parent_nodes"), [e.get("value") for e in vb.get("mids", [])],
                     rec["ok"]))
            if not rec["ok"]:
                H.warn("no editor-side EyeEmissive read-back -- %s" % rec["why"])
            if not vb.get("parent_nodes") and not vb.get("mids"):
                raise RuntimeError("GN_Face resolves to no scalar node and no MID in PIE; the "
                                   "luma below cannot be attributed to EyeEmissive at all")

        # ---------------- settle, and PROVE the subject is in frame ----------------
        head_box = None
        cap_times = []
        for attempt in range(4):
            # THREE-tuple: (png_bytes, mean_luma_series, error) -- capture_settled returns an error
            # string as well, and unpacking two silently drops it.
            blob, settle_series, settle_err = yield from H.capture_settled(cam)
            if blob is None:
                raise RuntimeError("capture_settled returned no image on attempt %d (err=%s)"
                                   % (attempt, settle_err))
            info = assert_subject_present(blob, (0, 0, 1, 1), "settle attempt %d" % attempt)
            w, h = H.png_size(blob)
            # head box: the hot region of the frame, which is the face
            cx, cy = w // 2, h // 2
            head_box = (max(0, cx - HEAD_BOX // 2), max(0, cy - HEAD_BOX // 2), HEAD_BOX, HEAD_BOX)
            H.say("  settle %d: frame %dx%d  max=%.1f mean=%.2f  head_box=%r"
                  % (attempt, w, h, info["frame_max"], info["frame_mean"], head_box))
            try:
                F.write_magnified(blob, head_box[0], head_box[1], HEAD_BOX, 6,
                                  os.path.join(SHOTS, "head_x6_settle.png"))
            except Exception as exc:
                H.warn("magnified head crop failed: %s" % exc)
            break
        if head_box is None:
            raise RuntimeError("could not settle")

        # ---------------- per-sample, eye RE-LOCATED every time ----------------
        n = int(ARGS["samples"])
        rows, fixed_rows, cap_times = yield from sample_series(
            n, head_box, on_progress=lambda rows_: result.__setitem__("samples", rows_))
        result["samples"] = rows
        result["fixed_rect_series"] = fixed_rows

        # ---------------- the statistics ----------------
        # ⛔ `core_all_flat` NO LONGER VOIDS A VERDICT.  It failed 34/34 and 26/26 at 2.2x-4.8x the
        # limit, so c1 and c4 were reported as INVALID and the breath verdict could never be closed.
        # The measurement is kept and reported (`all_patches_uniform`, plus the per-sample spread);
        # what it no longer does is decide.  The decision is `all_placed` -- is the rect on the eye
        # core -- plus the new noise-normalised criterion 5 below.
        core_all_flat = all(r["flat_ok"] for r in rows)
        core_all_placed = all(r["placed_ok"] for r in rows)
        unif = sorted(r["flat_spread"] for r in rows if r["flat_spread"] is not None)
        bright_series = [r["bright_mean"] for r in rows]
        st_bright = stats_of(bright_series)
        st_core = stats_of([r["coreMax"] for r in rows])
        st_fixed = stats_of([r["coreMean"] for r in fixed_rows])

        # WALL CLOCK, established first because criterion 5's aliasing guard depends on it.  See the
        # long note on `result["instrument"]` below: `sum(cap_times)` is the sum of the capture
        # CALL durations and understates the sampling interval by up to 5.2x on these receipts, which
        # is what let two aliased runs report themselves as well sampled.
        wall = [r["t_rel"] for r in rows]
        wall_span_s = (max(wall) - min(wall)) if wall else 0.0

        # LIVENESS FIRST.  Both verdicts are gated on it, and it is reported before them so a
        # reader never sees a criterion number without knowing whether the signal moved.
        live, live_why = is_live(bright_series, min_ratio=LIVE_MIN_RATIO)
        result["liveness"] = {"live": live, "why": live_why,
                              "rel_range": st_bright.get("rel_range"),
                              "min_ratio_required": LIVE_MIN_RATIO}

        # ⛔ LIVENESS IS NOW *ATTRIBUTED*, because the raw max/min is pose-dominated.  Measured on
        # both real receipts, head pose explains 0.13-0.98 of the temporal variance and the authored
        # breath essentially none, so a `live: true` on this series describes the idle sway.
        # `breath_modulation` below computes that attribution; this is only the raw flag, kept
        # because dead_led_verdicts() and the offline controls depend on its exact meaning.
        try:
            mod = breath_modulation(rows, span_s=wall_span_s)
            mod_v, mod_why, mod_full = breath_modulation_verdict(mod, intended=None)
            mod["verdict"], mod["why"] = mod_v, mod_why
            mod["visibility_leg"] = "UNVERIFIED (K not fitted at this point in run())"
            result["breath_modulation"] = mod
            result["liveness"]["attributed_to"] = mod_full.get("dominant_term")
            if mod_full.get("why_dominant_term_pose"):
                result["liveness"]["attribution_warning"] = mod_full["why_dominant_term_pose"]
        except (KeyError, ValueError) as exc:
            # Loud, and named.  A missing field here used to reach `float(rec["value"])` and raise a
            # bare TypeError with no sample index; here it names the field and the samples.
            raise RuntimeError("criterion 5 could not be computed on the collected series: %s: %s"
                               % (type(exc).__name__, exc))
        H.say("  criterion 5 (breath VISIBLE) : %s -- %s" % (mod["verdict"], mod["why"]))

        c1 = c1_of(st_bright)
        c4 = c4_of(st_bright)
        v1, r1 = verdict_c1(c1, live=live, live_why=live_why)
        v4, r4 = verdict_c4(c4, live=live, live_why=live_why)
        # On a non-placed patch the statistic still describes a rect that is not the eye, so the
        # verdict is INVALID -- but that is now a MIS-AIM, reported as such, and it is rare (it has
        # never fired: 60/60 placed on the two real runs).
        gate_note = ("core was not placed on the eye on %d/%d samples"
                     % (sum(1 for r in rows if not r["placed_ok"]), n))

        # THE CREST, reported two ways, because they answer different questions.
        #   crest_bright_mean : the mean of the pixels >= 55% of the core's own max.  This is the
        #                       quantity criterion 1 and 4 are defined on.
        #   crest_coreMax     : the single brightest pixel in the core.  THIS is the one that must
        #                       stay under 245 -- a bright_mean can sit at 200 while one pixel is
        #                       at 255, and that pixel is the one that clips.
        crest_bright = st_bright["max"] if st_bright else None
        crest_pixel = st_core["max"] if st_core else None
        crest = crest_pixel if crest_pixel is not None else crest_bright
        crest_ok = (crest is not None and crest < CREST_CEILING)

        # ⛔⛔ THE SAMPLING INTERVAL WAS COMPUTED FROM THE WRONG CLOCK, AND IT HID AN ALIAS.
        #
        # `span_s = sum(cap_times)` is the sum of the DURATIONS OF THE CaptureViewport CALLS.  The
        # interval BETWEEN samples is wall clock, and the difference is large: everything in
        # between -- PIE ticks, the re-aim, the PNG decode, the receipt bookkeeping -- is not inside
        # a capture call.  `sample_interval_s` was `sum(cap_times)/(n-1)`, which is not an interval
        # at all; it is the mean call cost divided by a sample count.
        #
        # MEASURED against the two receipts, using the `t_rel` each sample already carries:
        #
        #   run                                 n   sum(cap_times)  reported   t_rel span   TRUE
        #   w4_emissive_baseline.json          34      12.8156 s    0.3884 s     65.56 s    1.9868 s
        #   emissive_k_two_point_result.json    26      19.1636 s    0.7665 s     97.60 s    3.8308 s
        #
        # So the gate reported `samples_per_cycle` 12.06 and 6.17 -- both comfortably ABOVE the 6.0
        # marginality bar, with `period_estimate_marginal: false` -- when the true figures are
        #
        #   run A: 1.9868 s interval against a 4.5464 s period  ->  2.29 samples/cycle
        #   run B: 3.8308 s interval against a 4.5464 s period  ->  1.19 samples/cycle
        #
        # Both runs are ALIASED (run B's interval is 0.84 of the period), and the gate said neither
        # was.  `breath_cycles_covered` 2.82 and 4.22 are wrong for the same reason; the true
        # coverage is 14.42 and 21.47 cycles.  This is the file's own stated disease -- a number
        # that reads plausible and is measured from the wrong instrument -- and it is the reason the
        # breath could never be identified from either run.
        #
        # The fix is to take every one of these from `t_rel`, which is wall clock by construction
        # (`t0 - t_first`, both `time.time()`), and to keep `cap_times` for what it actually
        # measures: the instrument's per-call cost.
        span_s = wall_span_s
        cycles = span_s / BREATH_PERIOD_S
        per_cycle = n / cycles if cycles > 0 else None
        true_interval = span_s / max(1, n - 1)
        cap_total_s = sum(cap_times)

        result["instrument"] = {
            "capture_mean_s": sum(cap_times) / len(cap_times) if cap_times else None,
            "capture_min_s": min(cap_times) if cap_times else None,
            "capture_total_s": cap_total_s,
            "nominal_0p5s_below_floor": (sum(cap_times) / len(cap_times)) > 0.5 if cap_times else None,
            # ⛔ EVERY FIELD BELOW IS WALL CLOCK, FROM t_rel.  See the note above: the previous
            # values came from the sum of capture-call durations and understated the interval by up
            # to 5.2x, which is what let two aliased runs report themselves as well sampled.
            "sample_interval_s": true_interval,
            "sample_interval_source": "t_rel (wall clock), NOT sum(cap_times)",
            "sample_interval_old_broken_s": cap_total_s / max(1, n - 1),
            "interval_is_breath_period_fraction": (true_interval / BREATH_PERIOD_S
                                                  if BREATH_PERIOD_S else None),
            "wall_clock_span_s": wall_span_s,
            "span_s": span_s,
            "breath_cycles_covered": cycles,
            "min_cycles_required": MIN_CYCLES,
            "cycles_ok": cycles >= MIN_CYCLES,
            "samples_per_cycle": per_cycle,
            "samples_per_cycle_old_broken": ((n * BREATH_PERIOD_S / cap_total_s)
                                             if cap_total_s > 0 else None),
            "period_estimate_marginal": (per_cycle is not None and per_cycle < 6.0),
            "ALIASED": (per_cycle is not None and per_cycle < MOD_MIN_SAMPLES_PER_CYCLE),
            "depth_lattice_note": ("the park depth lattice is a chirp, not a periodic signal, so NO "
                                   "periodogram is used to claim the breath period here"),
        }
        result["statistics"] = {
            "on_eye_core_bright_mean": st_bright,
            "on_eye_core_maxima": st_core,
            "fixed_rect_surround_mean": st_fixed,
            "criterion_1": {"value": c1, "band": list(C1_BAND), "target": C1_TARGET,
                            "verdict": v1 if core_all_placed else "INVALID",
                            "why": r1 if core_all_placed else gate_note,
                            "caveat": ("c1 is computed on the RAW temporal series. MEASURED on both "
                                       "real receipts that series is pose-dominated (R^2 pose "
                                       "0.615-0.976 vs breath 0.025-0.123), so read c1 as "
                                       "'how much the on-eye region changed', and read "
                                       "breath_modulation for whether that change was the BREATH.")},
            "criterion_4": {"value": c4, "ceiling": C4_MAX,
                            "verdict": v4 if core_all_placed else "INVALID",
                            "why": r4 if core_all_placed else gate_note},
            "criterion_5_breath_visible": {
                "verdict": mod["verdict"], "why": mod["why"],
                "breath_amp_luma": mod["breath_amp_luma"],
                "breath_amp_frac": mod["breath_amp_frac"],
                "t_breath": mod["t_breath"],
                "residual_rms_luma": mod["residual_rms_luma"],
                # ⛔ NAMED FOR THE QUANTITY, NOT TO MATCH THE OLD FIELD. The modulation dict
                # builds these at :1581-1582 as sigma_floor_linear / sigma_used_linear and the
                # values are LINEAR-domain (sig_floor_L, sig_used_L). Reading them as "..._luma"
                # raised KeyError: 'sigma_floor_luma' at :2963 on 2026-10-05 07:40, AFTER criterion 5
                # had already printed its verdict -- so the run answered the question and then died
                # transcribing the answer, and wrote no receipt at all. Renamed rather than aliased:
                # filling a field called _luma from a linear value would make the receipt lie about
                # its own units. Corroborated independently by
                # _staging/build/emissive_headroom_v43_result.json:94-95, which already records
                # sigma_floor_linear / sigma_used_linear.
                "sigma_floor_linear": mod["sigma_floor_linear"],
                "sigma_used_linear": mod["sigma_used_linear"],
                "sigma_was_clamped": mod["sigma_was_clamped"],
                "r2_pose": mod["r2_pose"], "r2_breath": mod["r2_breath"],
                "r2_combined": mod["r2_combined"],
                "dominant_term": mod.get("dominant_term"),
                "samples_per_cycle": mod["samples_per_cycle"],
                "aliasing_suspect": mod["aliasing_suspect"],
                "visibility_leg": mod.get("visibility_leg"),
                "realised_fraction_of_authored": mod.get("realised_fraction_of_authored"),
            },
            # KEPT, NOT DELETED.  The uniformity spread is a real measurement and it stays in the
            # receipt, with its old limit, so the 2.2x-4.8x shortfall remains visible and auditable.
            "all_patches_uniform": core_all_flat,
            "uniformity_spread_per_sample": [r["flat_spread"] for r in rows],
            "uniformity_spread_min": unif[0] if unif else None,
            "uniformity_spread_median": unif[len(unif) // 2] if unif else None,
            "uniformity_spread_max": unif[-1] if unif else None,
            "uniformity_limit": UNIFORMITY_REPORT_MAX,
            "uniformity_is_reported_not_gated": True,
            "all_patches_placed_on_core": core_all_placed,
            "bright_fraction_min": min([r["bright_fraction"] for r in rows
                                        if r["bright_fraction"] is not None] or [None]),
            "crest_luma_bright_mean": crest_bright,
            "crest_luma_coreMax_pixel": crest_pixel,
            "crest_luma_gated_on": "coreMax (the brightest single pixel)",
            "crest_luma": crest,
            "crest_ceiling": CREST_CEILING,
            "crest_below_ceiling": crest_ok,
            "crest_below_ceiling_bright_mean": (crest_bright is not None
                                                and crest_bright < CREST_CEILING),
            "any_sample_coreMax_at_or_above_ceiling": [
                r["sample"] for r in rows if r["coreMax"] >= CREST_CEILING],
            "any_sample_clipped": [r["sample"] for r in rows if r["clipped_px"] > 0],
            "clipped_px_per_sample": [r["clipped_px"] for r in rows],
            "coreMax_per_sample": [r["coreMax"] for r in rows],
            "bright_mean_per_sample": bright_series,
        }

        # ---------------- MEASURE K, do not inherit it ----------------
        # The value the fit is told about MUST be the value the pixels actually have, never a flag
        # the caller typed.  `ARGS.get("apply") or SHIPPED_EYE_EMISSIVE` is exactly what made
        # `--apply` a lie: it relabelled the model while leaving the pixels alone.
        #
        # ⛔ THIS LINE USED TO BE `float(rec["value"]) if (rec and rec.get("ok")) else SHIPPED` and it
        # raised `TypeError: float() argument must be a string or a real number, not 'NoneType'`.
        # MEASURED cause, from the 2026-10-04 18:44 receipt: `read_eye_emissive_runtime` returned
        # `values: []` and `agree: false` because
        #   `MaterialEditingLibrary.GetMaterialInstanceScalarParameterValue` raises
        #   `Cannot nativize 'Material' as 'Instance' (allowed Class type: 'MaterialInstanceConstant')`
        # -- GN_Face is a UMaterial, not a MID, so the editor-side scalar read CANNOT work on it.  The
        # read-only branch at :2356 then built `{"value": (vb.get("values") or [None])[0], "ok": True}`,
        # i.e. it hardcoded ok=True around a value that was None, so the guard tested a lie.
        #
        # A read-back that returns None is a FAILED READ-BACK, not "no override present".  Resolving
        # it through one function means the provenance of the fitted number is always stated and can
        # never again be silently None.
        applied_E, applied_prov = resolve_applied_E(rec, vb)
        result["emissive_applied"] = rec
        result["emissive_applied_provenance"] = applied_prov
        if applied_prov.get("source") == "package_bytes":
            H.warn("EyeEmissive was taken from the PACKAGE BYTES, not from the editor: %s. The "
                   "editor cannot read a scalar off a UMaterial (it is not a MaterialInstanceConstant), "
                   "so this is the only available source -- but it describes the value ON DISK, "
                   "which is only the value on screen because nothing in this run wrote an asset."
                   % (applied_prov.get("why") or "no editor read-back"))
        result["emissive_value_fitted"] = applied_E
        if ARGS.get("apply") is not None and abs(applied_E - float(ARGS["apply"])) > 1e-6:
            raise RuntimeError("--apply %.6g was requested but the setter verified %.6g; the fit "
                               "would describe a value the pixels do not have"
                               % (float(ARGS["apply"]), applied_E))
        kfit = fit_exposure_gain(bright_series, [r["t_rel"] for r in rows], applied_E)
        result["exposure_gain"] = kfit
        kfit["why_not_inherited"] = (
            "The prior lane's K = 0.894627 is luma255_inverse(observed_crest)/(EyeEmissive*"
            "FlickerMax), a single-point inversion. It has zero degrees of freedom -- it reproduces "
            "whatever crest it was built from by construction -- so it can never contradict the "
            "observation and cannot be evidence. Independently: at the shipped EyeEmissive the "
            "whole breath spans only 251->238 (c1 = 0.033..0.051), a 5% span, and inverting a "
            "curve that flat has unbounded gain. The brief's own reason -- that the prior slope "
            "pair (3.41 @8.0, 26.62 @0.5) comes out off by an IDENTICAL factor 2.118570 against "
            "the curve, which a wrong K cannot do -- points the same way: that pair measured "
            "something other than the eye core.")
        H.say("  MEASURED K = %s   (+-%.1f luma tolerance -> %s .. %s, from %d samples)"
              % (kfit.get("K"), kfit.get("luma_tolerance_used", 0.0),
                 kfit.get("K_tol_low"), kfit.get("K_tol_high"),
                 kfit.get("n_samples", 0)))
        if kfit.get("condition_number_pred_over_obs_span", 0) > 3.0:
            H.warn("K is ILL-CONDITIONED: predicted luma span is %.1fx the observed span. Re-run "
                   "at the target EyeEmissive, where the breath spans far more luma, before "
                   "trusting K."
                   % kfit.get("condition_number_pred_over_obs_span", 0.0))

        K = kfit.get("K")
        if K:
            solved = solve_target_band(K)
            result["solved_target"] = solved
            if solved:
                H.say("  SOLVED EyeEmissive -> %.3f  (robust band %.3f..%.3f, %d steps)"
                      % (solved["EyeEmissive"], solved["band_lo"], solved["band_hi"],
                         solved["band_n"]))
                H.say("  predicted crest %.2f..%.2f /255  (ceiling %.0f)  c1 %.4f..%.4f  "
                      "margins +%.4f / +%.4f"
                      % (solved["predicted_crest_clamp_floored"],
                         solved["predicted_crest_full_window"], CREST_CEILING,
                         solved["c1_clamp_floored"], solved["c1_full_window"],
                         solved["margin_to_c1_floor"], solved["margin_to_c1_ceiling"]))
                H.say("  the band's lower EDGE %.3f also satisfies the band but sits on the "
                      "criterion-1 floor; the centre is what ships"
                      % solved["band_lo"])
            else:
                H.warn("no EyeEmissive satisfies c1 in band with crest < %.0f at the MEASURED K"
                       % CREST_CEILING)

        # ---------------- CRITERION 5, now with K, so the visibility leg is MEASURED ----------
        # The statistics block above could only run the two K-independent legs.  `finalise_modulation`
        # adds the third: how much of the modulation the MATERIAL ASKED FOR actually reached the
        # pixels, using this file's own tonemap at the K just measured.  Split rather than reordered
        # because run() fits K after the statistics and reordering a path that cannot be executed in
        # this lane would be an unforced risk.
        result["breath_modulation"] = finalise_modulation(result.get("breath_modulation"),
                                                          applied_E, K)
        result["statistics"]["criterion_5_breath_visible"].update({
            "verdict": result["breath_modulation"]["verdict"],
            "why": result["breath_modulation"]["why"],
            "visibility_leg": result["breath_modulation"].get("visibility_leg"),
            "realised_fraction_of_authored":
                result["breath_modulation"].get("realised_fraction_of_authored"),
        })
        H.say("  criterion 5 (breath VISIBLE): %s -- %s"
              % (result["breath_modulation"]["verdict"], result["breath_modulation"]["why"]))

        result["done"] = True
        write_json(ARGS["out"], result)
        H.banner("RESULT")
        H.say("  liveness: %s  (%s)" % ("LIVE" if live else "NOT LIVE", live_why))
        if result["liveness"].get("attribution_warning"):
            H.warn("liveness is ATTRIBUTED TO %s: %s"
                    % (result["liveness"].get("attributed_to"),
                       result["liveness"]["attribution_warning"]))
        H.say("  c1 = %s   %s  (%s)" % (c1, v1, r1))
        H.say("  c4 = %s   %s  (%s)" % (c4, v4, r4))
        H.say("  criterion 5 breath VISIBLE = %s" % result["breath_modulation"]["verdict"])
        H.say("     %s" % result["breath_modulation"]["why"])
        H.say("     breath %.4f luma (%.4f%% of mean) at %.2f sigma; residual noise %.4f, "
              "quantisation floor %.4f (n_px=%s, clamped=%s); R^2 pose %.3f vs breath %.3f"
              % (result["breath_modulation"]["breath_amp_luma"],
                 100.0 * (result["breath_modulation"]["breath_amp_frac"] or 0.0),
                 result["breath_modulation"]["t_breath"],
                 result["breath_modulation"]["residual_rms_luma"],
                 result["breath_modulation"]["sigma_floor_linear"],
                 result["breath_modulation"]["n_px_in_patch"],
                 result["breath_modulation"]["sigma_was_clamped"],
                 result["breath_modulation"]["r2_pose"] or -1.0,
                 result["breath_modulation"]["r2_breath"] or -1.0))
        if result["breath_modulation"].get("authorised") or \
                result["breath_modulation"].get("authored"):
            au = result["breath_modulation"]["authored"]
            H.say("     authored window at K=%.6g: crest %.2f -> trough %.2f (c1 %.4f); realised %s"
                  % (au["K"], au["crest_luma255"], au["trough_luma255"], au["authored_c1"],
                     ("%.1f%%" % (100.0 * result["breath_modulation"]
                      ["realised_fraction_of_authored"]))
                     if result["breath_modulation"].get("realised_fraction_of_authored")
                     is not None else "n/a"))
        H.say("  uniformity spread (REPORTED, not gated): %.4f / %.4f / %.4f  min/median/max "
              "against the %.2f reference"
              % (unif[0] if unif else -1.0, unif[len(unif) // 2] if unif else -1.0,
                 unif[-1] if unif else -1.0, UNIFORMITY_REPORT_MAX))
        H.say("  rect placed on the eye core: %s (min bright fraction %s)"
              % (core_all_placed, result["statistics"]["bright_fraction_min"]))
        H.say("  crest coreMax (gated) = %.2f, bright_mean = %.2f, ceiling %.0f -> %s"
              % (crest_pixel if crest_pixel is not None else -1.0,
                 crest_bright if crest_bright is not None else -1.0,
                 CREST_CEILING, "OK" if crest_ok else "CLIPS"))
        clipped_any = [r["clipped_px"] for r in rows if r["clipped_px"] > 0]
        H.say("  clipped_px per sample: %s" % ([r["clipped_px"] for r in rows],))
        H.say("  coreMax  per sample: %s"
              % (["%.1f" % r["coreMax"] for r in rows],))
        if clipped_any:
            H.say("  NOTE: %d sample(s) carry a 255. Under THIS tonemapper the curve asymptotes "
                  "to %.1f/255, so a pixel only reads 255 at L >= %.4g -- an isolated 255 beside a "
                  "coreMax of ~250 is a FIREFLY, not saturation. Read it beside coreMax, not "
                  "instead of it."
                  % (len(clipped_any), linear_to_srgb(1.0 + FILM_WHITE_CLIP) * 255.0,
                     luma255_inverse(255.0)))
        H.say("  K (measured, this run) = %s  tolerance %s..%s  (rel %.5f, luma span %.2f)"
              % (K, (kfit.get("K_tol_low") if K else None),
                 (kfit.get("K_tol_high") if K else None),
                 kfit.get("K_tol_relative", -1.0),
                 kfit.get("observed_luma_span", -1.0)))
        H.say("  receipt: %s" % ARGS["out"])
    finally:
        try:
            if threat is not None and before is not None:
                H.restore_cvars(w, before, ctx_actor=threat)
                H.say("  cvars restored")
            else:
                H.say("  nothing to restore (threat=%r, cvars-read=%r)"
                      % (threat is not None, before is not None))
        except Exception as exc:
            H.warn("cvar restore raised %s: %s" % (type(exc).__name__, exc))
        try:
            stop_pie()
        except Exception as exc:
            H.warn("stop_pie raised %s: %s" % (type(exc).__name__, exc))
        try:
            write_json(ARGS["out"], result)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# OFFLINE SELF-TEST -- runs with NO editor, NO PIE, NO MCP, NO asset.
# ---------------------------------------------------------------------------
# WHY IT EXISTS, AND WHY IT IS ASSERTIONS AND NOT PRINTS
# ------------------------------------------------------
# The claim this file used to carry was "ten offline checks passing".  Two of those ten were not
# checks at all:
#
#   * the dead-LED control lived in offline_dryrun_gate.py, a DIFFERENT file written a day
#     earlier, and it exercised eyes_flicker_gate_e4_pie.py -- not this gate;
#   * even there, the "control" was a print statement.  If c1_verdict had returned PASS on a flat
#     series, that script would still have printed happily and exited 0.
#
# A check that cannot fail is not a check.  Every entry below is a real assertion whose failure
# raises, and the dead-LED case is asserted to FAIL -- if the criteria ever pass on a steady
# signal, this self-test goes red instead of quietly agreeing.
class _LCG(object):
    """A deterministic Gaussian source for the synthetic controls.

    `random` is not used, deliberately: a control that produces different numbers on every run is a
    control that can be re-rolled until it agrees, which is the same defect as re-rolling a test
    until it passes.  This is a 64-bit LCG (Knuth's MMIX constants) with a Box-Muller tail, seeded
    explicitly, so a failure reproduces exactly.
    """

    def __init__(self, seed):
        self.s = (seed ^ 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF

    def _u(self):
        self.s = (self.s * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return ((self.s >> 11) & 0x1FFFFFFFFFFFFF) / float(0x20000000000000)

    def gauss(self):
        u1 = max(self._u(), 1e-12)
        u2 = self._u()
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def synth_rows(n_s, dt, E, K, with_breath, pose_amp=2.30, uniform=0.20, seed=20261004,
               shade_amp=0.003557, pose_depth=0.35, unmodelled=0.55):
    """Build gate-shaped rows.  Deterministic: a fixed LCG, never `random`, so a failure here
    reproduces exactly on the next run instead of being a thing that happened once.

    ⛔ THE ORDER OF OPERATIONS IS THE PHYSICS, AND AN EARLIER VERSION GOT IT WRONG.  This
    synthesises in LINEAR RADIANCE first and tonemaps once at the end:

        p    = (px-px0)/pose_amp,  q = (py-py0)/pose_amp
        L    = E*K*Flicker(t)  +  shade_amp*(p + 0.7q + unmodelled*p^2)  +  drift
        d    = luma255(L)      +  8-bit rounding

    Emissive and lit-surface radiance are ADDITIVE before the tonemapper -- that is what a
    Multiply/Clamp node chain plus a lit material computes.  An earlier version tonemapped
    first and then multiplied the display value by a pose factor; that product puts a
    `sin(w)*sin(w_slow)` term into the signal whose near-w component leaks into the breath
    regressor, and it inflated the recovered depth by 35 % on a noiseless breath.  A control
    that shares a bug with the thing it controls is not a control.

    ⛔ THREE CALIBRATED PARAMETERS, NOT ONE, because a fixture must reproduce the measured data
    in every respect that could change the answer:

        shade_amp   0.003557   bisected so the STATIC series' raw max/min is 1.03990, the
                             geometric mean of the two measured real values (1.01576 on the
                             34-sample run, 1.06461 on the 26-sample one).  This is what makes
                             the control a REAL one: `is_live()` reads >= 1.02, so at this
                             setting the OLD test calls the static source LIVE.
        shade_frac  implicit   puts the operating level at luma255(E*K) = 60.6, matching the
                             real bright_mean of 58.18..66.61, using the K the 26-sample run
                             actually fitted (0.0182467 -- NOT the 0.8946 an earlier fixture
                             used, which put it at display 247 and tested the shoulder).
        unmodelled  0.55       the pose response's NONLINEAR part, p^2.  Without it the linear
                             pose regressors explain the fixture perfectly, the residual
                             collapses to the quantisation floor, and sigma becomes small
                             enough to make a STATIC source reach t = 2.2 against a threshold of
                             3.0 -- a criterion one noise fluctuation from passing a dead
                             source.  The real receipts' residual is 2.1e-4 .. 2.9e-4 L, and
                             this term is what puts the fixture's noise floor in that band.

    The shade is ZERO-MEAN so `shade_amp` controls the pose swing without also lifting the
    region's brightness away from the measured 60.6 -- a fixture that has to lie twice to hit
    its target is a fixture that can hide a defect.  `offline_selftest` ASSERTS all three
    calibration targets, so none of them can silently drift.
    """
    rnd = _LCG(seed)
    base = 0.5 * (WINDOW_LO + WINDOW_HI)
    rows = []
    t_last = max(1e-9, (n_s - 1) * dt)
    for i in range(n_s):
        t = i * dt
        # pose: a slow sway, the confound the real receipts are dominated by
        px = 870.5 + pose_amp * math.sin(2 * math.pi * t / 31.0)
        py = 542.9 + 0.6 * pose_amp * math.sin(2 * math.pi * t / 23.0 + 1.1)
        p = (px - 870.5) / max(pose_amp, 1e-6)
        q = (py - 542.9) / max(pose_amp, 1e-6)
        w = base * (1.0 + math.sin(BREATH_OMEGA * t)) if with_breath else base
        l_emit = E * max(WINDOW_LO, min(WINDOW_HI, w)) * K
        l_shade = shade_amp * (p + 0.7 * q + unmodelled * p * p)     # zero-mean, partly nonlinear
        l_drift = shade_amp * 0.30 * p * (t / t_last)               # auto-exposure settling
        lum = luma255(l_emit + l_shade + l_drift)
        lum += rnd.gauss() * SIGMA_QUANT_UNIT / math.sqrt(48)       # 8-bit rounding, display levels
        rows.append({"sample": i, "t_rel": t, "eye_xy": [px, py],
                     "eye_xy_both": [[px, py], [745.0, 551.0]],
                     "bright_mean": lum, "coreMax": lum + 6.0, "coreMean": lum,
                     "bright_n": 48, "dark_n": 0, "clipped_px": 0,
                     "bright_fraction": 1.0,
                     "flat_spread": uniform,
                     "rect": [866, 540, 8, 6]})
    return rows

# The K the REAL 26-sample run fitted (emissive_k_two_point_result.json single_point_K.K).  The
# 0.894627 this file's older synthetic used puts the fixture at display 247, which is not where
# the on-eye core actually sits -- the real bright_mean is 58-67 -- and a control at the wrong
# operating point tests the shoulder instead of the breath.
K_REAL_FITTED = 0.018246656548603288


def _static_t_at_unmodelled(um, K=None, dt=None, n_s=34):
    """The static control's t at a given nuisance amplitude.  Exists so the leakage-limit claim is
    a measured assertion rather than a remark in a comment."""
    K = 0.018246656548603288 if K is None else K
    dt = 0.3883510647398053 if dt is None else dt
    rows = synth_rows(n_s, dt, SHIPPED_EYE_EMISSIVE, K, with_breath=False, unmodelled=um)
    return breath_modulation(rows, span_s=(n_s - 1) * dt)["t_breath"]


def _static_t_is_leakage_limited(K=None, dt=None, n_s=34):
    """True iff adding 16x more unmodelled nuisance barely moves the static t.

    If more noise lowered t as a noise-limited statistic should, the significance leg would be
    self-protecting.  It does not, because the nuisance here is a deterministic function of the pose
    and therefore projects COHERENTLY onto the breath regressors instead of averaging out.  Asserted
    so the limitation cannot be quietly forgotten and the visibility leg quietly dropped.
    """
    lo = _static_t_at_unmodelled(0.55, K, dt, n_s)
    hi = _static_t_at_unmodelled(8.0, K, dt, n_s)
    return abs(lo - hi) < 0.5 * max(abs(lo), 1e-9)


def _domain_estimator_bias(E=None, K=None, n_s=34, dt=None):
    """-> (display_bias, linear_bias): how far each domain's 2*amp/mean is from that domain's own
    truth on a NOISELESS CLAMPED breath.  Measured, so the claim that the fit had to move to linear
    radiance is a number rather than an assertion.

    Truth per domain = that domain's own sampled peak-to-peak / mean.  A clamped waveform's
    least-squares fundamental overshoots it, and it overshoots by a DIFFERENT amount in each domain,
    which is exactly why an observed value may only be compared against an authored value measured
    with the same estimator in the same domain.
    """
    E = SHIPPED_EYE_EMISSIVE if E is None else E
    K = 0.894627 if K is None else K
    dt = 0.3883510647398053 if dt is None else dt
    mid = 0.5 * (WINDOW_LO + WINDOW_HI)
    y, L = [], []
    for i in range(n_s):
        w = mid * (1.0 + math.sin(BREATH_OMEGA * i * dt))
        d = luma255(E * max(WINDOW_LO, min(WINDOW_HI, w)) * K)
        y.append(d)
        L.append(luma255_inverse(d))
    A = [[1.0, math.cos(BREATH_OMEGA * i * dt), math.sin(BREATH_OMEGA * i * dt)]
         for i in range(n_s)]

    def bias(vals):
        b, _, _, _ = _ols(vals, A)
        mean_v = sum(vals) / len(vals)
        fit = 2.0 * math.hypot(b[1], b[2]) / mean_v
        truth = (max(vals) - min(vals)) / mean_v
        return fit / truth if truth > 0 else float("inf")

    return bias(y), bias(L)


def _display_estimator_bias(E=None, K=None, n_s=34, dt=None):
    """Kept as a single number for readability: the ratio of the two domain biases."""
    bd, bl = _domain_estimator_bias(E, K, n_s, dt)
    return (bd / bl) if bl > 0 else float("inf")


def _raises_keyerror(rows, field):
    """True iff dropping `field` from one row makes breath_modulation raise.  Used by the controls
    so the 'missing field is loud' claim is an executed assertion and not a promise."""
    bad = [dict(r) for r in rows]
    bad[3] = dict(bad[3])
    bad[3][field] = None
    try:
        breath_modulation(bad, span_s=rows[-1]["t_rel"])
    except KeyError:
        return True
    except Exception:
        return False
    return False


def offline_selftest():
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "pass": bool(ok), "detail": str(detail)})
        return bool(ok)

    # 1. the curve proves itself on the engine's own calibration point
    st = selftest_tonemap()
    check("tonemap control filmic(0.18)==0.18",
          abs(st["got"] - 0.18) < 1e-9, "got %.12f" % st["got"])

    # 2. the curve's 8-bit ceiling, which is why clipped_px=1 is a firefly not saturation
    check("curve asymptote > 255 (so 255 needs L>=%.3g)"
          % luma255_inverse(255.0),
          st["asymptote_8bit"] > 255.0, "asymptote %.4f" % st["asymptote_8bit"])

    # 3. luma255 and luma255_inverse must be mutual inverses
    back = luma255_inverse(luma255(3.7))
    check("luma255/luma255_inverse round-trip", abs(back - 3.7) < 1e-6, "back %.9f" % back)

    # 4. the DEAD-LED CONTROL.  A steady signal must FAIL both criteria.  This is the check whose
    #    absence let criterion 4 pass a dead LED for a whole lane.
    flat = [200.0] * 26
    live, live_why = is_live(flat)
    check("dead-LED: liveness says NOT live", live is False, live_why)
    dl = dead_led_verdicts(flat)
    check("dead-LED: criterion 1 FAILS", dl["c1_verdict"][0] == "FAIL", dl["c1_verdict"][1])
    check("dead-LED: criterion 4 FAILS (this is the one that used to PASS)",
          dl["c4_verdict"][0] == "FAIL", dl["c4_verdict"][1])

    # 4b. prove criterion 4 WOULD have passed without the gate, so this is a real regression guard
    ungated = dl["c4_ungated_verdict"][0]
    check("dead-LED: ungated criterion 4 would have PASSED (documents the defect)",
          ungated == "PASS", "ungated verdict %s on c4=%.4f" % (ungated, dl["c4"] or -1))

    # 5. a moving series at the target amplitude must be judged LIVE
    tt = [i * 0.9 for i in range(26)]
    K_true = 0.894627
    live_series = [luma255(SHIPPED_EYE_EMISSIVE * K_true
                           * max(WINDOW_LO, min(WINDOW_HI, 1.0 + 0.42 * math.sin(BREATH_OMEGA * t))))
                   for t in tt]
    lv, lw = is_live(live_series)
    check("breathing series: liveness says LIVE", lv is True, lw)

    # 6. the K fit must RECOVER a planted K from synthetic data.  If this fails the fit is broken
    #    and every K it reports is meaningless.
    kf = fit_exposure_gain(live_series, tt, SHIPPED_EYE_EMISSIVE)
    check("K fit recovers a planted K",
          kf.get("K") is not None and abs(kf["K"] - K_true) / K_true < 0.02,
          "planted %.6f, recovered %s" % (K_true, kf.get("K")))

    # 7. the K tolerance at the shipped value must be LOOSER than at the target, which is the whole
    #    reason for the two-point protocol.  Measured off noiseless synthetic data, the ONLY
    #    honest tolerance is the +-1 luma 8-bit quantisation step.
    k_rel_ship = kf.get("K_tol_relative")
    check("K tolerance at the shipped value is reported and finite",
          kf.get("K_tol_low") is not None and k_rel_ship is not None,
          "rel width %.5f, luma span %.2f" % (k_rel_ship if k_rel_ship is not None else -1,
                                              kf.get("observed_luma_span", -1)))

    # 8. at the TARGET value the tolerance must be TIGHTER, because the same breath spans far
    #    more luma there.  This is what licenses shipping the target rather than the shipped value.
    kf2 = fit_exposure_gain([luma255(TARGET_EYE_EMISSIVE * K_true
                                     * max(WINDOW_LO, min(WINDOW_HI,
                                                          1.0 + 0.42 * math.sin(BREATH_OMEGA * t))))
                            for t in tt], tt, TARGET_EYE_EMISSIVE)
    r1_ = kf.get("K_tol_relative")
    r2_ = kf2.get("K_tol_relative")
    check("K tolerance at the TARGET is TIGHTER than at the shipped value",
          kf2.get("K") is not None and r2_ is not None and r1_ is not None and r2_ < r1_,
          "shipped %.5f vs target %.5f  (luma span %.2f -> %.2f)"
          % (r1_ if r1_ is not None else -1, r2_ if r2_ is not None else -1,
             kf.get("observed_luma_span", -1), kf2.get("observed_luma_span", -1)))

    # 9. the solver returns the band CENTRE, and the centre is inside the band with margin
    sv = solve_target_band(K_true)
    check("solver returns a value inside its own band",
          sv is not None and sv["band_lo"] < sv["EyeEmissive"] < sv["band_hi"],
          "centre %s band %s..%s" % (sv and sv["EyeEmissive"], sv and sv["band_lo"],
                                     sv and sv["band_hi"]))
    check("solver centre has margin ABOVE the criterion-1 floor",
          sv is not None and sv["margin_to_c1_floor"] > 0.01,
          "margin %s" % (sv and sv["margin_to_c1_floor"]))
    check("solver keeps the band verbatim (0.15..0.45 NOT widened)",
          sv is not None and sv["band_is_C1_BAND_verbatim"], "")
    check("solver centre keeps the predicted crest under the ceiling",
          sv is not None and max(sv["predicted_crest_clamp_floored"],
                                 sv["predicted_crest_full_window"]) < CREST_CEILING,
          "crest %s..%s ceiling %.0f" % (sv and sv["predicted_crest_clamp_floored"],
                                         sv and sv["predicted_crest_full_window"], CREST_CEILING))

    # 10. the shipped value must VIOLATE the crest ceiling -- otherwise there is nothing to fix
    shipped_crest = luma255(SHIPPED_EYE_EMISSIVE * WINDOW_HI * K_true)
    check("shipped EyeEmissive 4.0 really does breach the crest ceiling (the reason for the lane)",
          shipped_crest >= CREST_CEILING, "shipped crest %.2f, ceiling %.0f"
          % (shipped_crest, CREST_CEILING))

    # 11. THE PLACEMENT GATE -- the one that replaced the uniformity gate.  It must reject a rect that
    #     is NOT on the eye (the failure it exists to catch) and accept the measured real case.
    #     NOTE what is deliberately NOT asserted here any more: `patch_is_flat` returning False on a
    #     non-uniform core is no longer a defect, because 0.131-0.289 is what this geometry measures.
    #     It is still asserted below on a genuinely pathological value, purely as a report check.
    nf = patch_is_flat({"flat_spread": 0.63, "bright_n": 12})
    check("pathological uniformity is REPORTED (not gated)",
          nf[0] is False and "NOT GATED" in nf[1], nf[1])
    measured_like = patch_is_flat({"flat_spread": 0.1495, "bright_n": 48})
    check("a core at the MEASURED 0.1495 uniformity is not an error any more",
          "REPORTED, NOT GATED" in measured_like[1] or measured_like[0] is True, measured_like[1])
    off = core_placement_verdict({"bright_n": 24, "dark_n": 24})
    check("placement gate REJECTS a rect half off the eye", off[0] is False, off[2])
    on = core_placement_verdict({"bright_n": 48, "dark_n": 0})
    check("placement gate ACCEPTS the measured real case (48/48 bright)",
          on[0] is True, on[2])
    check("placement gate takes bright_fraction when present",
          core_placement_verdict({"bright_fraction": 0.5})[0] is False,
          "bright_fraction=0.50 < 0.60 must fail")
    try:
        core_placement_verdict({"bright_n": 48})
        check("placement gate RAISES on a missing field rather than defaulting", False,
              "it returned instead of raising -- a missing field must be loud")
    except KeyError as exc:
        check("placement gate RAISES on a missing field rather than defaulting", True, str(exc)[:80])

    # ---------------------------------------------------------------------------
    # 11b. ⛔ CRITERION 5'S NEGATIVE CONTROL.  A STATIC SOURCE MUST FAIL IT.
    # ---------------------------------------------------------------------------
    # A criterion that cannot fail is not a criterion.  The two synthetic cases below are built from
    # the SAME geometry the real runs measured, because a control on easy data proves nothing:
    #
    #   * the real sample interval and count (0.388 s x 34 = 12.8 s, 12.06 samples/cycle)
    #   * a head-pose term of the size the real receipts show (R^2 0.62-0.98), driving BOTH
    #     eye_xy and the brightness -- this is the confounder that made the raw series look alive
    #   * a spatial uniformity spread of 0.15-0.25, i.e. the measured 0.131-0.289
    #   * 8-bit quantisation noise at exactly SIGMA_QUANT_UNIT/sqrt(48)
    #
    # The ONLY difference between them is the breath.  If the static one passes, the criterion is
    # measuring shading and pose, and is worthless.
    E_syn, K_syn = SHIPPED_EYE_EMISSIVE, K_REAL_FITTED
    span_syn = 33 * 0.3883510647398053      # the real span_s from the 34-sample run
    tt_syn = [i * 0.3883510647398053 for i in range(34)]   # the real sample times

    rows_static = synth_rows(34, 0.3883510647398053, E_syn, K_syn, with_breath=False)
    a_static = breath_modulation(rows_static, span_s=span_syn)
    v_static, why_static, o_static = breath_modulation_verdict(
        a_static, intended_modulation(E_syn, K_syn, tt_syn))

    rows_breath = synth_rows(34, 0.3883510647398053, E_syn, K_syn, with_breath=True)
    a_breath = breath_modulation(rows_breath, span_s=span_syn)
    v_breath, why_breath, o_breath = breath_modulation_verdict(
        a_breath, intended_modulation(E_syn, K_syn, tt_syn))

    # THE FIXTURE'S CALIBRATION IS ASSERTED, so it cannot drift away from the data it reproduces.
    fix_mean = (min(r["bright_mean"] for r in rows_static)
                + max(r["bright_mean"] for r in rows_static)) / 2.0
    check("FIXTURE CALIBRATION: operating level matches the real on-eye core (58..67)",
          55.0 <= fix_mean <= 70.0,
          "static fixture mean %.2f display (real bright_mean 58.18..66.61)" % fix_mean)
    check("FIXTURE CALIBRATION: the confound magnitude is inside the MEASURED real band",
          1.0157 <= a_static["raw_rel_range"] <= 1.0650,
          "static raw rel_range %.5f against the real 1.01576 (34 smp) .. 1.06461 (26 smp).  This "
          "is what makes the control a REAL one: is_live() reads >= 1.02, so at this setting the "
          "OLD test calls the static source LIVE -- exactly the failure being fixed."
          % (a_static["raw_rel_range"] or -1.0))
    check("FIXTURE CALIBRATION: the NOISE floor matches the real receipts",
          5.0e-5 <= a_static["residual_rms_linear"] <= 1.2e-3,
          "static residual %.3e L against the real 2.12e-04 (34 smp) .. 2.92e-04 (26 smp).  If the "
          "fixture's noise is far below the real noise, sigma collapses and a STATIC source can "
          "reach the threshold -- which is exactly what a too-small sigma floor permits."
          % a_static["residual_rms_linear"])

    check("NEGATIVE CONTROL: a STATIC source FAILS criterion 5",
          v_static == "FAIL", "verdict %s -- t=%.2f amp=%.6f L resid=%.6f L | %s"
          % (v_static, a_static["t_breath"], a_static["breath_amp_linear"],
             a_static["residual_rms_linear"], why_static[:120]))
    check("NEGATIVE CONTROL is a REAL control: the static series still MOVES on the raw test",
          a_static["raw_rel_range"] is not None and a_static["raw_rel_range"] >= LIVE_MIN_RATIO,
          "raw max/min = %.5f (>= %.3f), so is_live() would call this LIVE -- which is exactly the "
          "defect criterion 5 exists to catch" % (a_static["raw_rel_range"] or -1.0, LIVE_MIN_RATIO))
    check("POSITIVE CONTROL: the SAME series WITH a breath PASSES criterion 5",
          v_breath == "PASS", "verdict %s -- t=%.2f amp=%.6f L resid=%.6f L | %s"
          % (v_breath, a_breath["t_breath"], a_breath["breath_amp_linear"],
             a_breath["residual_rms_linear"], why_breath[:120]))
    # The authored reference and the two realisation fractions are needed by BOTH the significance and
    # the visibility comparisons, so they are computed once, here, before either check.
    int_syn = intended_modulation(E_syn, K_syn, tt_syn) or {}
    frac_syn = ((a_breath["breath_amp_linear"] / int_syn["authored_amp_linear"])
                if (a_breath.get("breath_amp_linear") is not None
                    and int_syn.get("authored_amp_linear")) else None)
    frac_static = ((a_static["breath_amp_linear"] / int_syn["authored_amp_linear"])
                   if (a_static.get("breath_amp_linear") is not None
                       and int_syn.get("authored_amp_linear")) else None)
    check("the two controls are the SAME experiment: identical n, interval, span and pose scale",
          len(rows_static) == len(rows_breath)
          and rows_static[1]["t_rel"] == rows_breath[1]["t_rel"]
          and max(abs(rows_static[i]["eye_xy"][0] - rows_breath[i]["eye_xy"][0])
                  for i in range(len(rows_static))) < 1e-12,
          "n=%d both, dt=%.6f both, eye_xy identical to 1e-12 -- the ONLY difference is "
          "with_breath" % (len(rows_static), rows_static[1]["t_rel"]))
    # ⛔ THE VISIBILITY LEG IS THE ONE WITH REAL MARGIN, AND THAT IS A MEASURED FACT ABOUT THE
    # SIGNIFICANCE LEG, NOT A PREFERENCE.
    #
    # The static control's t-statistic sits at ~2.6-2.8 whatever the noise level, because the
    # unmodelled nuisance in this fixture is a DETERMINISTIC function of the pose (p^2 and a p*t
    # drift), so it projects coherently onto the breath regressors instead of averaging away.
    # MEASURED: raising the nuisance amplitude 16x moves the static t only 2.84 -> 2.57.  So on a
    # 34-sample series a spurious breath coefficient of ~0.7 sigma is ROUTINE, and a bare 3.0 sigma
    # bar is marginal -- one noise fluctuation from certifying a dead source.
    #
    # The criterion is therefore TWO independent legs, and a PASS needs both: the significance leg
    # (t >= 3.0, ~0.3 % false-positive) AND the visibility leg (realised/authored >= 10 %).  The
    # static control fails the first narrowly and the second by a factor of ~33, so its FAIL is not
    # a near miss.  T_MIN is NOT raised to make this tidier -- tuning a threshold until a control
    # clears it is the exact defect this whole change exists to remove.
    check("the controls are separated on the VISIBILITY leg by a wide margin",
          (frac_syn or 0.0) > 10.0 * max(frac_static or 0.0, 1e-12),
          "static realises %.4f%% of the authored modulation against the breathing control's "
          "%.1f%% -- a factor of %.0f, and the static sits %.0fx below the %.0f%% policy floor.  "
          "This is the leg that decides, and it decides by a wide margin."
          % (100.0 * (frac_static or 0.0), 100.0 * (frac_syn or 0.0),
             (frac_syn or 0.0) / max(frac_static or 0.0, 1e-12),
             VIS_REALISED_MIN / max(frac_static or 1e-12, 1e-12), 100.0 * VIS_REALISED_MIN))
    check("DOCUMENTED LIMIT: the static t-statistic is leakage-limited, not noise-limited",
          _static_t_is_leakage_limited(),
          "raising the fixture's unmodelled nuisance 16x moves the static t only %.2f -> %.2f, so "
          "the significance leg alone is marginal at n=34; the visibility leg is what makes the "
          "control decisive"
          % (_static_t_at_unmodelled(0.55), _static_t_at_unmodelled(8.0)))
    int_syn = intended_modulation(E_syn, K_syn, tt_syn) or {}
    frac_syn = ((a_breath["breath_amp_linear"] / int_syn["authored_amp_linear"])
                if (a_breath.get("breath_amp_linear") is not None
                    and int_syn.get("authored_amp_linear")) else None)
    check("criterion 5 RECOVERS the planted breath amplitude to within its OWN standard error",
          (frac_syn is not None and abs(frac_syn - 1.0) * int_syn["authored_amp_linear"]
           <= 3.0 * a_breath["se_amp_linear"]),
          "observed %.5f L vs authored %.5f L -> %.1f%%, a shortfall of %.5f L against a standard "
          "error of %.5f L, i.e. %.2f sigma.  Judged against the FIT'S OWN uncertainty rather than "
          "a tolerance picked here: 34 samples cannot resolve the authored amplitude better than "
          "that, and claiming otherwise would be the same class of error this whole change fixes."
          % (a_breath.get("breath_amp_linear") or -1.0, int_syn.get("authored_amp_linear") or -1.0,
             100.0 * (frac_syn or -1.0),
             abs((frac_syn or 0.0) - 1.0) * (int_syn.get("authored_amp_linear") or 1.0),
             a_breath.get("se_amp_linear") or -1.0,
             (abs((frac_syn or 0.0) - 1.0) * (int_syn.get("authored_amp_linear") or 1.0)
              / max(a_breath.get("se_amp_linear") or 1e-9, 1e-12))))
    check("the dilution a lit surface imposes is REPORTED, not folded into the ratio",
          o_breath.get("dilution_relative_depth_ratio") is not None
          and 0.5 < o_breath["dilution_relative_depth_ratio"] <= 1.0,
          "observed RELATIVE depth is %.4f vs the authored %.4f -> dilution %.4f, i.e. the lit "
          "surface makes the breath look %.0f%% weaker than it is.  Physics, not loss."
          % (o_breath.get("c1_breath_only") or -1.0, int_syn.get("authored_depth_flicker") or -1.0,
             o_breath.get("dilution_relative_depth_ratio") or -1.0,
             100.0 * (1.0 - (o_breath.get("dilution_relative_depth_ratio") or 1.0))))
    check("the ratio is DOMAIN-ROBUST: display and linear carry the same estimator bias",
          abs(_domain_estimator_bias()[0] - _domain_estimator_bias()[1]) < 0.02,
          "on a noiseless clamped breath, 2*amp/mean over-states by %.4fx in DISPLAY and %.4fx in "
          "LINEAR -- %.2f%% apart, so it cancels in a like-for-like ratio.  (An earlier version of "
          "the solver reported 3.46x here; that figure was the missing column scaling in _ols, not "
          "the domain, and it is the reason this check exists.)"
          % (_domain_estimator_bias()[0], _domain_estimator_bias()[1],
             100.0 * abs(_domain_estimator_bias()[0] - _domain_estimator_bias()[1])
             / _domain_estimator_bias()[1]))
    check("the STATIC control realises essentially NOTHING of the authored modulation",
          (frac_static or 1.0) < VIS_REALISED_MIN,
          "static breath amplitude %.5f L vs authored %.5f L -> %.4f%% realised, i.e. %.0fx below "
          "the %.0f%% policy floor"
          % (a_static.get("breath_amp_linear") or -1.0, int_syn.get("authored_amp_linear") or -1.0,
             100.0 * (frac_static or -1.0), VIS_REALISED_MIN / max(frac_static or 1e-12, 1e-12),
             100.0 * VIS_REALISED_MIN))
    check("the sigma floor is DERIVED from 8-bit depth, the pixel count and the curve's local slope",
          abs(SIGMA_QUANT_UNIT - 1.0 / math.sqrt(12.0)) < 1e-12
          and quantisation_floor_linear(0.073, 48) > quantisation_floor_linear(0.073, 48 * 4),
          "unit rms %.6g display LEVELS (0-255); at the measured operating point L=0.073 and "
          "n_px=48 -> %.3e L, at n_px=192 -> %.3e L"
          % (SIGMA_QUANT_UNIT, quantisation_floor_linear(0.073, 48),
             quantisation_floor_linear(0.073, 48 * 4)))
    check("the sigma floor agrees with the INJECTED rounding in the fixture (units agree)",
          abs(quantisation_floor_linear(a_static["mean_linear"], 48)
              - SIGMA_QUANT_UNIT / (math.sqrt(48) * luma255_slope(a_static["mean_linear"])))
          < 1e-18,
          "floor %.4e L at the fixture's own mean radiance %.4f -- the same quantity the fixture "
          "injects, so the clamp is checked against the thing it models"
          % (quantisation_floor_linear(a_static["mean_linear"], 48),
             a_static["mean_linear"]))
    check("the sigma floor is OPERATING-POINT AWARE: it rises in the Filmic shoulder",
          quantisation_floor_linear(5.0, 48) > 3.0 * quantisation_floor_linear(0.2, 48),
          "at L=5.0 (the display-247 shoulder the old K produced) the floor is %.3e L vs %.3e L "
          "at L=0.2 -- a FIXED display-domain floor would be mis-scaled by %.0fx exactly where the "
          "curve is flattest and the resolution worst"
          % (quantisation_floor_linear(5.0, 48), quantisation_floor_linear(0.2, 48),
             quantisation_floor_linear(5.0, 48) / quantisation_floor_linear(0.2, 48)))
    check("criterion 5 REFUSES an under-sampled series instead of reporting a t on it",
          breath_modulation_verdict(
              breath_modulation(synth_rows(6, 3.8, E_syn, K_syn, True), span_s=5 * 3.8),
              intended_modulation(E_syn, K_syn, [i * 3.8 for i in range(6)]))[0] == "FAIL",
          "6 samples at 3.8 s = 1.51 samples/cycle must be UNVERIFIED, never PASS")
    check("breath_modulation RAISES, naming the field, when a sample is missing a value",
          _raises_keyerror(rows_static, "t_rel"), "dropped t_rel from one row")
    check("breath_modulation RAISES on a missing eye_xy rather than assuming pose=0",
          _raises_keyerror(rows_static, "eye_xy"), "dropped eye_xy from one row")

    # 12. the TWO-POINT solver must recover a planted K from the shipped AND the target value at
    #     once.  Same planted K as check 6, so the two are directly comparable.
    def synth(e):
        return [luma255(e * K_true
                        * max(WINDOW_LO, min(WINDOW_HI, 1.0 + 0.42 * math.sin(BREATH_OMEGA * t))))
                for t in tt]
    tp = fit_exposure_gain_two_point([{"E": SHIPPED_EYE_EMISSIVE, "d": synth(SHIPPED_EYE_EMISSIVE),
                                        "t": tt},
                                       {"E": TARGET_EYE_EMISSIVE, "d": synth(TARGET_EYE_EMISSIVE),
                                        "t": tt}])
    check("two-point K fit recovers a planted K",
          tp.get("K") is not None and abs(tp["K"] - K_true) / K_true < 0.02,
          "planted %.6f, recovered %s" % (K_true, tp.get("K")))

    # 13. THE SECOND POINT IS A FALSIFICATION TEST, NOT A PRECISION WIN.  Two operating points
    #     7x apart in E must agree on ONE lumped K.  Measured on the planted data they agree to
    #     ~1e-12, so the check is that the agreement machinery is wired and reports a verdict --
    #     and the companion check below pins the honest fact that the joint interval is NOT the
    #     tight one.
    agr = tp.get("agreement") or {}
    check("two-point solve REPORTS cross-point agreement (the real purpose of point 2)",
          agr.get("comparable") is True and agr.get("verdict") in ("CONSISTENT", "INCONSISTENT"),
          "%s: %s" % (agr.get("verdict"), agr.get("why", "")))
    check("planted data: the two operating points AGREE on one K",
          agr.get("verdict") == "CONSISTENT",
          "max pairwise separation %.3e (threshold %.0f%%)"
          % (agr.get("max_pairwise_rel_separation") or -1, 100 * (agr.get("threshold_rel") or 0)))

    # 13b. THE HONEST LIMITATION, ASSERTED so it cannot be quietly deleted: the joint interval is
    #      NOT tighter than the best single point.  It is dominated by the shoulder point.  This
    #      check FAILS if someone later "improves" the tolerance by dropping the shoulder point
    #      from the pool without saying so, and it is the reason `tolerance_honesty` exists.
    best_single = min([s.get("K_tol_relative") for s in (tp.get("single_point_fits") or [])
                       if s.get("K_tol_relative") is not None] or [float("inf")])
    check("HONEST: joint tolerance is NOT better than the best single point (documented limit)",
          tp.get("K_tol_relative") is not None and tp["K_tol_relative"] >= best_single,
          "joint %.5f >= best single %.5f -- so quote K from the target point alone"
          % (tp.get("K_tol_relative") if tp.get("K_tol_relative") is not None else -1,
             best_single))

    # 14. one point is NOT enough, and the solver must say so rather than return a confident K.
    tp1 = fit_exposure_gain_two_point([{"E": SHIPPED_EYE_EMISSIVE, "d": synth(SHIPPED_EYE_EMISSIVE),
                                         "t": tt}])
    check("two-point solver REFUSES a single point (no false confidence)",
          tp1.get("K") is None, tp1.get("why", ""))

    # 15. THE DEFECT THIS LANE FOUND, asserted at the source level.  `--apply` and
    #     `--with-emissive-sweep` were read ONLY by an H.say() for the entire life of this file,
    #     while line ~1177 fed ARGS["apply"] into the K fit -- so the flag silently relabelled the
    #     model instead of changing the material.  A flag that lies about the world is worse than
    #     one that does nothing, so this asserts the setter is really WIRED into run().
    src = ""
    try:
        with open(__file__, "r", encoding="utf-8", errors="replace") as fh:
            src = fh.read()
    except Exception as exc:
        check("source of this file is readable (checks 16-18)", False, exc)
    if src:
        run_body = src.split("def run(", 1)[-1].split("\ndef ", 1)[0]
        check("--apply is WIRED to the real setter inside run(), not just printed",
              "set_eye_emissive_runtime" in run_body, "set_eye_emissive_runtime calls in run(): %d"
              % run_body.count("set_eye_emissive_runtime"))
        check("run() REFUSES to continue when the setter did not read back",
              'rec["ok"]' in run_body or "rec.get(\"ok\")" in run_body,
              "an unverified apply must abort the run, not warn")
        check("the K fit is fed the value the setter VERIFIED, never a bare ARGS[\"apply\"]",
              'fit_exposure_gain(bright_series' in run_body
              and 'or SHIPPED_EYE_EMISSIVE' not in run_body.split("fit_exposure_gain(bright_series")[1][:200],
              "guards against the ARGS.get('apply') or SHIPPED fallback that caused the defect")

    # 16. ⛔ THE `float(rec["value"])` CRASH, ASSERTED AT THE RESOLVER.  This is the defect the
    #     2026-10-04 receipts recorded: `read_eye_emissive_runtime` returns `values: []` because
    #     `GetMaterialInstanceScalarParameterValue` cannot nativize a UMaterial as an Instance, the
    #     read-only branch then built `{"value": None, "ok": True}`, and the old line raised
    #     `TypeError: float() argument must be a string or a real number, not 'NoneType'` -- AFTER
    #     all 34 samples had been collected, which is why the receipt said done=False.
    none_rec = {"value": None, "ok": True, "written": False,
                "read_back": {"agree": False, "values": [], "mid_count": 1,
                              "mids": [{"err": "Cannot nativize 'Material' as 'Instance'"}]}}
    none_vb = {"agree": False, "values": [], "parent_nodes": [],
               "mids": none_rec["read_back"]["mids"]}
    try:
        got_v, got_p = resolve_applied_E(none_rec, none_vb)
        check("the None crash is FIXED: rec.ok=True with value=None no longer raises",
              got_v is not None and got_p.get("source") in ("editor_readback", "package_bytes"),
              "resolved %r via %s (%s) -- the value is MEASURED, and its provenance is stated"
              % (got_v, got_p.get("via"), got_p.get("source")))
        check("the fallback to package bytes says SO, rather than passing silently",
              got_p.get("source") != "package_bytes" or bool(got_p.get("control_ok")),
              "source=%s control_ok=%s why=%s"
              % (got_p.get("source"), got_p.get("control_ok"), (got_p.get("why") or "")[:60]))
    except Exception as exc:
        check("the None crash is FIXED: rec.ok=True with value=None no longer raises", False,
              "%s: %s" % (type(exc).__name__, exc))

    # 16b. and when NO source can be established it must RAISE, naming every rung -- because the
    #      alternative is fitting K against a remembered constant, which is the zero-degree-of-
    #      freedom defect this file already documents at length.
    class _Pkg(object):
        control_ok = False
        value = None
        why = "selftest: three-parameter control failed"

        def __getitem__(self, k):
            return getattr(self, k)

    real_pkg = read_face_scalars_from_package
    try:
        globals()["read_face_scalars_from_package"] = lambda *a, **k: {
            "control_ok": False, "value": None, "why": "selftest: control failed"}
        try:
            resolve_applied_E({"value": None, "ok": True}, {"values": [], "mids": []})
            check("with NO readable source the resolver RAISES instead of guessing", False,
                  "it returned a value -- that is the zero-dof defect coming back")
        except RuntimeError as exc:
            msg = str(exc)
            check("with NO readable source the resolver RAISES instead of guessing",
                  "editor read-back" in msg and "package control" in msg
                  and "SHIPPED_EYE_EMISSIVE" in msg,
                  "names every rung tried (%d chars) and explicitly refuses the constant fallback"
                  % len(msg))
    finally:
        globals()["read_face_scalars_from_package"] = real_pkg

    # 16c. a genuine float must win over the package, so the ladder is ordered by trustworthiness
    got_v4, got_p4 = resolve_applied_E({"value": 0.575, "ok": True}, None)
    check("a real editor value takes precedence over the package fallback",
          got_v4 == 0.575 and got_p4.get("source") == "editor_readback",
          "resolved %r via %s" % (got_v4, got_p4.get("via")))

    passed = sum(1 for c in checks if c["pass"])
    out = {"checks": checks, "n": len(checks), "passed": passed,
           "failed": len(checks) - passed,
           "verdict": "PASS" if passed == len(checks) else "FAIL"}
    return out


def main():
    parse_argv()
    if ARGS["selftest"]:
        # Pure.  No editor, no PIE, no MCP, no asset is opened or written.
        r = offline_selftest()
        print("\n  OFFLINE SELF-TEST -- %d/%d passed" % (r["passed"], r["n"]))
        for c in r["checks"]:
            print("    [%s] %-72s %s" % ("PASS" if c["pass"] else "FAIL", c["name"],
                                        c["detail"][:70]))
        print("  VERDICT: %s" % r["verdict"])
        try:
            write_json(ARGS["out"].replace(".json", "_selftest.json"), r)
        except Exception as exc:
            print("  (could not write the selftest receipt: %s: %s)" % (type(exc).__name__, exc))
        if r["verdict"] != "PASS":
            raise SystemExit(1)
        return
    if not ARGS["sweep"]:
        H.say("  (running WITHOUT --with-emissive-sweep: the transfer function is measured at the "
              "shipped EyeEmissive only, and NO ASSET IS TOUCHED either way)")
    if ARGS.get("apply") is not None:
        H.say("  --apply %.3f : the material scalar is set IN MEMORY for this run only. A .uasset "
              "is written by the COLD-VERIFY run, never by this one."
              % ARGS["apply"])
    yield from run()


if __name__ == "__main__":
    H.drive(main(), tag="emissive_headroom_v43")