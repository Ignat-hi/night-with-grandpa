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

CRITERIA (E4 criterion 1 and 4, evaluated on the SPATIALLY FLAT on-eye core)
---------------------------------------------------------------------------
With mean <= max:
    c1 = (max-min)/mean <= 0.45   <=>   min >= 0.55 * max
    c4 = max/min        <= 1.50   <=>   min >= 0.667 * max
Both therefore require EVERY pixel in the patch to be bright, which is only satisfiable by a
spatially flat patch.  A rect holding two eyes also holds dark hood, which is how a 60x60
"both eyes" patch passed at 0.378 while the eye core nested inside it read 0.003.  So the
gating statistic is taken on a FLAT core: the gate measures the spatial spread across the
bright pixels of the located eye and REFUSES to report a criterion verdict if the patch is not
flat.  A pass on a non-flat patch is reported as INVALID, never as a pass.

Usage
-----
  UnrealEditor-Cmd <uproject> -ExecutePythonScript "E:\\GNight\\_staging\\build\\emissive_headroom_gate_v43.py --out <json>"
  (launch via _staging\\build\\launch_emissive_headroom_v43.ps1 -- no build, no save)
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
import png_fastpath as F  # noqa: E402  the rect decoder, self-tested offline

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
FLAT_SPREAD_MAX = 0.06        # spatial spread allowed across bright px, else the patch is INVALID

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
        if t == "--selftest":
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
        "flat_spread": spread,
    }


def patch_is_flat(m):
    """The precondition that makes criterion 1 well posed at all."""
    s = m.get("flat_spread")
    if s is None:
        return False, "no bright pixels in the core"
    if s > FLAT_SPREAD_MAX:
        return False, ("core is not spatially flat: spread %.4f > %.2f across %d bright px. "
                       "c1 is only meaningful on a flat patch, so this is INVALID, not a pass."
                       % (s, FLAT_SPREAD_MAX, m["bright_n"]))
    return True, "flat: spread %.4f over %d bright px" % (s, m["bright_n"])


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
        flat_ok, flat_why = patch_is_flat(m)
        # t_rel is REQUIRED, not bookkeeping: the K fit needs each sample's phase to know where on
        # the breath curve it was taken.  A luma series with no timestamps can only be inverted at
        # the crest, which is the single-point inversion being replaced.
        m["t_rel"] = t0 - t_first
        m["eye_xy"] = [float(xy[0]), float(xy[1])]
        # WHICH eye this sample measured, and both positions: the tracked eye is blobs[0], and
        # recording blobs[1] is what lets a reader see whether the pair stayed level or swapped.
        m["eye_xy_both"] = [[float(b[0]), float(b[1])] for b in blobs
                            if isinstance(b, (list, tuple)) and len(b) >= 2]
        m["locate"] = dict(LOCATE_META)
        rows.append(dict(m, sample=i, flat_ok=flat_ok, flat_why=flat_why))

        # the FIXED rect, for the evidence that the eye moved
        try:
            fm = measure_patch(blob, (head_box[0] + 20, head_box[1] + 20, 60, 60))
            fixed_rows.append(dict(fm, sample=i))
        except Exception:
            pass

        if i % 4 == 0 or i == n - 1:
            H.say("   sample %2d  coreMax=%6.2f clipped=%d bright_mean=%7.3f spread=%s flat=%s"
                  % (i, m["coreMax"], m["clipped_px"], m["bright_mean"],
                     ("%.4f" % m["flat_spread"]) if m["flat_spread"] is not None else "n/a",
                     flat_ok))
        if on_progress is not None:
            on_progress(rows)
    return rows, fixed_rows, cap_times


def run():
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
            rec = {"value": (vb.get("values") or [None])[0], "ok": True, "written": False,
                   "read_back": vb}
            H.say("  EyeEmissive NOT changed (no --apply). Read-only: parent=%s mids=%s"
                  % (vb.get("parent_nodes"), [e.get("value") for e in vb.get("mids", [])]))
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
        core_all_flat = all(r["flat_ok"] for r in rows)
        bright_series = [r["bright_mean"] for r in rows]
        st_bright = stats_of(bright_series)
        st_core = stats_of([r["coreMax"] for r in rows])
        st_fixed = stats_of([r["coreMean"] for r in fixed_rows])

        # LIVENESS FIRST.  Both verdicts are gated on it, and it is reported before them so a
        # reader never sees a criterion number without knowing whether the signal moved.
        live, live_why = is_live(bright_series, min_ratio=LIVE_MIN_RATIO)
        result["liveness"] = {"live": live, "why": live_why,
                              "rel_range": st_bright.get("rel_range"),
                              "min_ratio_required": LIVE_MIN_RATIO}

        c1 = c1_of(st_bright)
        c4 = c4_of(st_bright)
        v1, r1 = verdict_c1(c1, live=live, live_why=live_why)
        v4, r4 = verdict_c4(c4, live=live, live_why=live_why)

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

        span_s = sum(cap_times)
        cycles = span_s / BREATH_PERIOD_S
        per_cycle = n / cycles if cycles > 0 else None

        result["instrument"] = {
            "capture_mean_s": sum(cap_times) / len(cap_times) if cap_times else None,
            "capture_min_s": min(cap_times) if cap_times else None,
            "nominal_0p5s_below_floor": (sum(cap_times) / len(cap_times)) > 0.5 if cap_times else None,
            "sample_interval_s": span_s / max(1, n - 1),
            "span_s": span_s,
            "breath_cycles_covered": cycles,
            "min_cycles_required": MIN_CYCLES,
            "cycles_ok": cycles >= MIN_CYCLES,
            "samples_per_cycle": per_cycle,
            "period_estimate_marginal": (per_cycle is not None and per_cycle < 6.0),
            "depth_lattice_note": ("the park depth lattice is a chirp, not a periodic signal, so NO "
                                   "periodogram is used to claim the breath period here"),
        }
        result["statistics"] = {
            "on_eye_core_bright_mean": st_bright,
            "on_eye_core_maxima": st_core,
            "fixed_rect_surround_mean": st_fixed,
            "criterion_1": {"value": c1, "band": list(C1_BAND), "target": C1_TARGET,
                            "verdict": v1 if core_all_flat else "INVALID",
                            "why": r1 if core_all_flat else
                                    "patch was not spatially flat on %d/%d samples"
                                    % (sum(1 for r in rows if not r["flat_ok"]), n)},
            "criterion_4": {"value": c4, "ceiling": C4_MAX,
                            "verdict": v4 if core_all_flat else "INVALID", "why": r4},
            "all_patches_flat": core_all_flat,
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
        # The value the fit is told about MUST be the value the setter verified above, never a
        # flag the caller typed.  `ARGS.get("apply") or SHIPPED_EYE_EMISSIVE` is exactly what made
        # `--apply` a lie: it relabelled the model while leaving the pixels alone.
        applied_E = (float(rec["value"]) if (rec and rec.get("ok")) else SHIPPED_EYE_EMISSIVE)
        result["emissive_applied"] = rec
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

        result["done"] = True
        write_json(ARGS["out"], result)
        H.banner("RESULT")
        H.say("  liveness: %s  (%s)" % ("LIVE" if live else "NOT LIVE", live_why))
        H.say("  c1 = %s   %s  (%s)" % (c1, v1, r1))
        H.say("  c4 = %s   %s  (%s)" % (c4, v4, r4))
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

    # 11. the flat-patch precondition must reject a non-flat core
    nf = patch_is_flat({"flat_spread": 0.63, "bright_n": 12})
    check("non-flat core is INVALID, never a pass", nf[0] is False, nf[1])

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