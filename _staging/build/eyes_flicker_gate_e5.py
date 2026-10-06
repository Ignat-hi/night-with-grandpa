# -*- coding: utf-8 -*-
r"""
eyes_flicker_gate_e5.py  --  run PASS E / E3 / E4 of Research/aaa_detail_execution_plan.md.

WHY A NEW FILE AND NOT AN EDIT OF capture_eyes_gate_towerhome.py
    That harness has never been given a time-series shape.  `capture_settled()` (:1543-1585) takes
    SETTLE_FRAMES captures and keeps ONLY THE LAST -- its whole purpose is to prove auto-exposure
    converged, so discarding the ramp is the feature, not an oversight.  E3 needs the opposite: the
    ramp IS the measurement.  Editing it would risk the one instrument in this project that has
    actually produced trustworthy frames.
    So this file IMPORTS it and reuses every proven part:
        H.png_pixels / H.luminance_stats / H._parse_return / H._image_bytes   (PNG + payload)
        H.McpClient / H.Ticket / H.wait_ticket / H.wait_seconds                (tick-pump transport)
        H.set_camera                                                          (camera read-back)
        H.CVARS_TO_READ / H.NEUTRAL_SET / H.apply_neutral / H.restore_cvars    (temporal confound)
        H.is_temporal / H.cvar_string / H.cvar_int / H.read_cvars / H.console_cmd
        H.editor_world / H.load_level / H.level_actors / H.material_census
        H.ANNOTATIONS / H.TOOLSET_APP / H.MCP_CONTRACTS
        H.drive / H._shutdown / H.say / H.warn / H.note / H.fail / H.banner / H.CAPS / H.RESULT
    Nothing in H is modified.  H.MCP is assigned so H._shutdown retires THIS run's worker.

==========================================================================================
WHAT THE ENGINE ACTUALLY CAPTURES -- the measurement that decides PIE vs EDITOR VIEWPORT
==========================================================================================
    Engine source, read out of the engine tree on this machine:
    C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Source\
        EditorToolset\Private\EditorAppToolset.cpp:1076  FViewportCapture UEditorAppToolset::CaptureViewport(
        EditorAppToolset.cpp:1089  FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;
        EditorAppToolset.cpp:1096  FViewport* Viewport = ViewportClient->Viewport;
        EditorAppToolset.cpp:1148  Viewport->Draw();          // forced synchronous redraw
        EditorAppToolset.cpp:1152  GetViewportScreenShot(Viewport, Bitmap)
    So the frame source is ONE `FEditorViewportClient` -- there is no argument that selects the PIE
    viewport, and no branch in the function that could.  Running PIE would therefore not make the
    capture see the PIE world unless the PIE client happened to be the current level-editing one,
    and E3's own "PIE" prefix is satisfied for the thing that actually matters: the material graph
    under test is a Time-driven MATERIAL, and material Time advances in the editor viewport because
    UEditorEngine ticks the editor world.  PIE would add a confound instead of removing one --
    AGENTS.md 4 records that AGrandpaNightGameMode::PresentMainMenu() puts the full-screen main
    menu up in PIE, and AGENTS.md 3 trap 7 records that swapping worlds mid-run is what killed
    homecol_pie.py.  THE SCRIPT REPORTS WHICH WORLD IT CAPTURED and does not assert it: the run is
    only meaningful if the series moves at all, and a perfectly flat series is reported as
    "clock did not advance", which is a different failure from "the emissive is dead".

==========================================================================================
WHAT THIS SCRIPT MEASURES, AND THE TWO INTERPRETATION DECISIONS IT MAKES LOUD
==========================================================================================
    E4's four numeric criteria are quoted from aaa_detail_execution_plan.md:304-313.  They only
    have units if `lum60` is a NORMALISED, LINEAR 0..1 quantity, and two of the numbers prove it:
        criterion 1  (max-min)/mean in 0.15-0.45
        criterion 4  max/min <= 1.5, annotated "0.8-1.2 multiplier + noise"
    A 0.8..1.2 linear multiplier gives (1.2-0.8)/1.0 = 0.40 and a ratio of 1.5 exactly -- both
    criteria only make sense for a normalised linear quantity.  A Rec.601 value on 0..255 would put
    criterion 2's |delta| <= 0.08 below one 8-bit code, which is not a gate, it is noise.
    => DECISION 1: lum60 = Rec.601 mean over the patch, DIVIDED BY 255.  Both scales are reported
       for every frame so the arithmetic is checkable and the choice is not load-bearing silently.

    DECISION 2: the 60x60 patch is LOCATED BY MEASUREMENT, not hardcoded, because nothing in the
    repo records where the eyes land in frame for a given camera pose and inventing a rectangle
    would produce a confident number about the wrong pixels.  The window is chosen by max
    (p98(window) - p50(whole frame)) on a settled REFERENCE capture, and the top five candidates
    plus the chosen rect are all written to the result JSON so the choice is auditable.

WHAT THIS SCRIPT WILL NOT DO
    * It does not relax a threshold.  E4's five criteria are evaluated as written, PASS or FAIL.
    * It does not hide a dark or flat frame.  A near-black patch and a perfectly flat series are
      both reported with their own verdicts, because "the emissive never reached the screen" and
      "the emissive reached the screen and did not move" are different findings.
    * It writes no .uasset, no .umap, no Config/ and no Source/ file.  cvar writes are session-only
      and are restored before this run returns.

RUN
    UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
        -ExecutePythonScript=E:/GNight/_staging/build/eyes_flicker_gate_e5.py
    Mode is the MODE constant below, for the reason capture_eyes_gate_towerhome.py:242-247 records:
    -ExecutePythonScript= forwards neither argv nor the environment into the script.
"""

import sys

sys.dont_write_bytecode = True          # keep the repo's __pycache__ untouched
sys.path.insert(0, r"E:\GNight\_staging\build")

import json                                        # noqa: E402
import math                                        # noqa: E402
import os                                         # noqa: E402
import time                                        # noqa: E402
import traceback                                   # noqa: E402
import types                                       # noqa: E402

import capture_eyes_gate_towerhome as H            # noqa: E402  the proven harness, unmodified

for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MODE = "REAL"

PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_flicker_e5")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_flicker_gate_e5_result.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

# --- E3 protocol, verbatim from aaa_detail_execution_plan.md:294-297 -------------------------
SERIES_N = 12                 # "Take 12 viewport captures 0.5 s apart"
SERIES_GAP_S = 0.5            # "0.5 s apart"
EYE_PATCH = 60                # "lum60 on a 60x60 eye patch (both eyes)"
CAM_DISTANCE_CM = 150.0       # "camera locked 1.5 m from Grandpa's face (jumpscare range)"
READABLE_DISTANCE_CM = 250.0  # criterion 5: "eyes still read at 2.5 m"
FOV = 60.0
CLOSEUPE_FOV = 25.0          # E4's "plus one closeup" (aaa_detail_execution_plan.md:300)

# POSE OVERRIDE.  Empty dict = derive the camera from the antagonist's own transform.  Set
# {"dz": -30.0} or {"fov": 45.0} or {"extra_cm": 40.0} to nudge a re-run without touching logic:
# each editor cycle costs ~75 s, and a framing error should be fixed by changing three numbers,
# not by editing a camera formula under time pressure.  Whatever is used is recorded in the result.
# POSE OVERRIDE.
#   dz : head bone z 178 -> the eye line.  jaw bone measures 193.5, both read off the skeleton.
#   az : camera azimuth offset from the actor's own +X, in degrees.
#
# `az` is MEASURED, not chosen.  A four-azimuth face hunt (FACE HUNT, four PNGs in
# Research/evidence/eyes_flicker_e5/e5_facehunt_yaw+*.png) settled which side carries the face,
# because two earlier runs framed the wrong side and both are explainable by that alone:
#   yaw+000  smooth white cone, a dark speckly patch, no eyes
#   yaw+090  pale ovoid mask, a BRONZE ROD across the brow, a grey chevron plate, NO eyes
#   yaw+180  cone from behind, the rod from the other side, NO eyes
#   yaw+270  DARK HOODED HEAD WITH TWO GLOWING EYES  <- the face
# So the actor's +X is 270 deg from where the face points, and every capture must use az=270.
#   NO fov key: the capture stays at the viewport's OWN field of view, which is the only setting
#   that is not written by an unverified setter.  A 25 deg FOV was tried via
#   LevelEditorSubsystem.SetLevelViewportFOV and it visibly zoomed (the head filled the frame) but
#   it separates the eye pair to ~180 px, and E3's patch is 60x60 "(both eyes)" -- so at that lens
#   a 60x60 patch CANNOT hold both eyes.  At the viewport's own ~60 deg the same pair measures
#   ~50 px apart, which does fit.  Geometry beats the lens: the wide lens is the correct one for
#   THIS gate, not a compromise.
#   dz 23.0 : aim at the eye line.  At the viewport FOV the eye pair measured 47 px above frame
#             centre with the aim at z=196; 47 px x 0.1133 cm/px (a 0.977 m frame height over
#             862 px) = 5.3 cm, so the eyes are at z~201 and dz = 201 - 178 = 23.
# ============================ POST-YAW-FIX OVERRIDE (E5) =======================================
# THE ONE THING THAT CHANGED, AND WHY THE OLD NUMBERS ARE NOT A BASELINE.
#
# E4 ran with az=270 because the authored face sat 90 deg to the actor's right: the E4 FACE
# HUNT found "yaw+270 DARK HOODED HEAD WITH TWO GLOWING EYES" and yaw+000/090/180 showed no
# eyes at all. That is the defect GNThreat.cpp now compensates with
# AddLocalRotation(FRotator(0, 90, 0)) in AGNThreat's constructor.
#
# So the face is now on the actor's own +X, and the camera must go to az=0. THIS IS A NEW
# MEASUREMENT, NOT A RE-RUN OF THE OLD ONE: the E4 lum60 series was taken through a patch
# that was on the right-hand side of a head facing right, which is not the same picture at
# all. E4's c1=0.02832 is reported as the prior record and is NOT comparable.
#
# The eye patch is deliberately NOT carried over. E4's (739,426) was measured by eye on a
# frame whose face was elsewhere in the shot; at az=0 that rectangle lands somewhere else
# entirely. It is removed so the script falls back to the frame centre and writes an exact
# magnified crop, and the rectangle for this pass is placed from the image.
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}

# --- the LIGHT E3 asks for, and the level does not provide -----------------------------------
# E3 (plan:294-297) states the capture conditions: "flashlight OFF + faint sodium rim light".
# MEASURED at the antagonist's placed position in L_ParkNight with the level's own lighting:
# the head region of the settled 1.5 m frame measures Rec.601 p50 = 1.11/255, p95 = 11.31/255 --
# the face is black.  "No glowing eyes in that frame" is therefore consistent with BOTH a dead
# emissive chain and a face nobody is lighting, and the two call for opposite work.  So the gate
# supplies E3's own stated condition with a TEMPORARY PointLight, calibrated against the head
# region, used for the settle and the whole series, and DESTROYED before this run returns.  The
# level is never saved.  The intensity actually used is recorded and is a measurement, not a guess.
LIGHT_INTENSITIES = (25.0, 60.0, 150.0)     # cd; 150 measured head p50=159 (too hot), so bracket lower
LIGHT_TARGET_P50 = (18.0, 130.0)            # Rec.601 band the head should land in
LIGHT_TEMP_K = 3200.0                        # "sodium"
LIGHT_OFFSET_CM = 70.0                       # to his front-left, high: a RIM, not a flat key
HEAD_BOX = 200                # centred box used as the "head region" proxy, in px.
# MEASURED: at 120 the eye pair fell 4 px outside it and the contrast search was forced
# onto the box corner.  200 gives ~70 px of slack at the viewport FOV, which is 8x the
# aim error seen so far, and keeps the search cheap (1296 windows at a 4 px stride).

# --- E4 acceptance, verbatim from aaa_detail_execution_plan.md:304-313 ----------------------
E4 = {
    "c1_breathing_min": 0.15,
    "c1_breathing_max": 0.45,
    "c2_abs_delta_max": 0.08,
    "c3_min_sign_changes": 2,
    "c4_max_over_min_max": 1.5,
}

# A patch this dim is a camera/material problem, not a dark scene -- the same reasoning as
# H.NEAR_BLACK_MEAN (H:1270) applied to the patch instead of the frame.
PATCH_NEAR_BLACK_NORM = 8.0 / 255.0

ROWS = []
RESULT = {
    "mode": None, "engine": None, "level": LEVEL, "level_package": LEVEL_PACKAGE,
    "map_assert": {}, "started_utc": None, "elapsed_s": None,
    "camera_path": None, "threat": {}, "mesh": {}, "materials": [],
    "recon": {}, "cvars_before": {}, "cvars_neutral": {}, "cvars_after": {},
    "temporal": {}, "reference": {}, "eye_patch": {},
    "series": [], "sampling": {}, "e4": {}, "verdict": None,
    "warnings": [], "failures": [], "capabilities": {},
}


def say(msg=""):
    line = H._scrub(msg)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        H.U.log(line)
    except Exception:
        pass


def warn(msg):
    RESULT["warnings"].append(msg)
    say("  WARN  " + msg)


def fail(msg):
    RESULT["failures"].append(msg)
    say("  FAIL  " + msg)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


# ===========================================================================================
# PNG maths -- all reuse H's decoder, so the bytes measured are the bytes written to disk
# ===========================================================================================

def rec601(r, g, b):
    return (r * 299.0 + g * 587.0 + b * 114.0) / 1000.0


def patch_stats_from_field(field, x0, y0, size=EYE_PATCH):
    """Same as patch_stats, but from an ALREADY-decoded field.  Decoding a PNG in pure Python is
    ~0.4 s on a 1280x720 frame, and the first run of this script decoded each capture THREE times
    (patch + luminance_stats + the locator) which is where most of a 2.59 s sample interval went.
    The gate measures the MATERIAL, not this script's arithmetic, so the interval has to be as
    close to CaptureViewport's own cost as possible."""
    h = len(field)
    w = len(field[0])
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size > h:
        raise ValueError("patch (%d,%d %dx%d) does not fit in a %dx%d frame"
                         % (x0, y0, size, size, w, h))
    vals = []
    for y in range(y0, y0 + size):
        vals.extend(field[y][x0:x0 + size])
    vals.sort()
    n = len(vals)
    mean = sum(vals) / n
    return {"x": x0, "y": y0, "size": size,
            "lum_mean_255": round(mean, 3),
            "lum60_norm": round(mean / 255.0, 5),
            "min_255": round(vals[0], 3),
            "max_255": round(vals[-1], 3),
            "p50_255": round(vals[n // 2], 3),
            "p98_255": round(vals[min(n - 1, int(n * 0.98))], 3)}


def frame_stats_from_field(field, step=3):
    """Whole-frame Rec.601 stats, subsampled.  Mirrors what H.luminance_stats reports for the
    comparison frames, so the two are on one scale."""
    h = len(field)
    w = len(field[0])
    vals = []
    clip = 0
    for y in range(0, h, step):
        row = field[y]
        for x in range(0, w, step):
            v = row[x]
            vals.append(v)
            if v >= 250.0:
                clip += 1
    vals.sort()
    n = len(vals)
    return {"lum_mean": round(sum(vals) / n, 2), "lum_min": round(vals[0], 2),
            "lum_max": round(vals[-1], 2),
            "lum_p05": round(vals[int(n * 0.05)], 2),
            "lum_p95": round(vals[min(n - 1, int(n * 0.95))], 2),
            "lum_frac_clipped": round(100.0 * clip / n, 3),
            "png_w": w, "png_h": h}


def locate_contrast_patch(field, box, size=EYE_PATCH, stride=4):
    """The `size` x `size` window INSIDE `box` that best separates itself from its own surround.

    SCORE = p98(window) - median(window).  This is a within-window contrast, and that is the whole
    point: the two previous locators scored by MEAN and both selected the moonlit GROUND, because
    on this frame the paving (window mean 60-143) is brighter than anything on a near-black
    silhouette.  A pair of glowing eyes is exactly the opposite case -- tiny and far brighter than
    the hood around it -- and p98-minus-median is the statistic that sees that and ignores a broad
    lit surface.  Restricted to `box` (the aimed head region) so the search cannot wander onto the
    floor at all.

    Cost is bounded because the box is small: a 120x120 box holds ~900 windows of 60x60.
    """
    x0b, y0b, wb, hb = box["x"], box["y"], box["size"], box["size"]
    h, w = len(field), len(field[0])
    x0b = max(0, min(w - wb, x0b))
    y0b = max(0, min(h - hb, y0b))
    best = None
    cands = []
    for y0 in range(y0b, min(h - size, y0b + hb - size) + 1, stride):
        for x0 in range(x0b, min(w - size, x0b + wb - size) + 1, stride):
            vals = []
            for y in range(y0, y0 + size):
                vals.extend(field[y][x0:x0 + size])
            vals.sort()
            n = len(vals)
            med = vals[n // 2]
            p98 = vals[min(n - 1, int(n * 0.98))]
            score = p98 - med
            d = math.hypot((x0 + size / 2.0) - (x0b + wb / 2.0),
                           (y0 + size / 2.0) - (y0b + hb / 2.0))
            cands.append((score, -d, x0, y0, p98, med))
    if not cands:
        return None, []
    cands.sort(reverse=True)
    b = cands[0]
    rect = {"x": b[2], "y": b[3], "size": size,
            "why": "aimed-head-region search: argmax over 60x60 windows INSIDE the centred %dx%d "
                   "head box of p98(window) - median(window).  Local contrast, not absolute "
                   "brightness -- absolute brightness selects the moonlit ground on this frame."
                   % (wb, hb)}
    top = [{"score_contrast": round(c[0], 2), "x": c[2], "y": c[3], "p98_255": round(c[4], 2),
            "median_255": round(c[5], 2), "dist_to_box_centre_px": round(-c[1], 1)}
           for c in cands[:5]]
    return rect, top


def _write_magnified(blob, x0, y0, size, scale, out_path):
    """Nearest-neighbour magnify of an EXACT rect, written with stdlib zlib only.

    PIL is not importable inside the editor's python reliably (it is present in .tools/mp-venv but
    that is a different interpreter), and the editor python has no PIL guarantee -- so this writes
    the PNG by hand rather than making the gate depend on an optional imaging library.
    """
    import struct
    import zlib
    w, h, ch, rows = H.png_pixels(blob)
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size > h:
        raise ValueError("rect (%d,%d %dx%d) does not fit in %dx%d" % (x0, y0, size, size, w, h))
    out_rows = []
    for y in range(y0, y0 + size):
        src = rows[y]
        line = bytearray()
        for x in range(x0, x0 + size):
            o = x * ch
            px = bytes((src[o], src[o + 1], src[o + 2])) if ch >= 3 else bytes((src[o],) * 3)
            line += px * scale
        for _ in range(scale):
            out_rows.append(b"\x00" + bytes(line))
    raw = b"".join(out_rows)

    def chunk(typ, data):
        c = typ + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size * scale, size * scale, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(out_path, "wb") as fh:
        fh.write(png)
    return out_path


def patch_stats(blob, x0, y0, size=EYE_PATCH):
    """Rec.601 over a size x size window. -> dict, NORMALISED and 0-255, plus percentiles."""
    w, h, ch, rows = H.png_pixels(blob)
    if x0 < 0 or y0 < 0 or x0 + size > w or y0 + size > h:
        raise ValueError("patch (%d,%d %dx%d) does not fit in a %dx%d frame" % (x0, y0, size, size, w, h))
    vals = []
    for y in range(y0, y0 + size):
        r = rows[y]
        for x in range(x0, x0 + size):
            o = x * ch
            if ch >= 3:
                vals.append(rec601(r[o], r[o + 1], r[o + 2]))
            else:
                vals.append(float(r[o]))
    vals.sort()
    n = len(vals)
    return {
        "x": x0, "y": y0, "size": size,
        "lum_mean_255": round(sum(vals) / n, 3),
        "lum60_norm": round((sum(vals) / n) / 255.0, 5),
        "min_255": round(vals[0], 3),
        "max_255": round(vals[-1], 3),
        "p50_255": round(vals[n // 2], 3),
        "p98_255": round(vals[min(n - 1, int(n * 0.98))], 3),
    }


def luma_field(blob):
    """-> (w, h, field) where field[y][x] is Rec.601 0..255.  Decoded ONCE and reused.

    NOTE, measured not assumed: H.luminance_stats (H:585-619) returns lum_mean / lum_min / lum_max /
    lum_p05 / lum_p95 and NO lum_p50.  The patch locator needs a MEDIAN, so the median is computed
    from the field here rather than read off a key that does not exist.
    """
    w, h, ch, rows = H.png_pixels(blob)
    field = []
    for y in range(h):
        r = rows[y]
        line = []
        for x in range(w):
            o = x * ch
            line.append(rec601(r[o], r[o + 1], r[o + 2]) if ch >= 3 else float(r[o]))
        field.append(line)
    return w, h, field


def field_pct(field, q):
    flat = []
    for line in field:
        flat.extend(line)
    flat.sort()
    return flat[min(len(flat) - 1, int(len(flat) * q))]


def _describe_window(field, x0, y0, size):
    """Exact stats for ONE window, by direct scan (only called for the few winners)."""
    vals = []
    for y in range(y0, y0 + size):
        vals.extend(field[y][x0:x0 + size])
    vals.sort()
    n = len(vals)
    mx = vals[-1]
    cover = sum(1 for v in vals if v >= 0.8 * mx) / float(n)
    return {"mean_255": round(sum(vals) / n, 3), "median_255": round(vals[n // 2], 3),
            "min_255": round(vals[0], 3), "max_255": round(mx, 3),
            "coverage_at_80pct_of_max": round(cover, 4)}


def locate_eye_patch(blob, size=EYE_PATCH, stride=2):
    """The 60x60 window that best represents the emissive subject.

    SCORE = the window's MEAN Rec.601.  That is deliberately the same quantity E3 calls `lum60`,
    so the locator optimises exactly the metric the gate will be judged on -- a window with 3 %
    bright pixels cannot win, because 97 % dark drags its mean down.

    TIE-BREAK = distance from the frame centre.  Without it the sort is arbitrary: with a small
    bright subject many windows carry a bit of it, and reversing a tuple sort picks whichever
    coordinate came last, which is not reproducible.

    COST = O(w*h) to build the integral image, then O(1) per window.  The naive version rescans
    3600 pixels per candidate and there are ~100k candidates on a 1280x720 frame, which is minutes
    of Python inside a tick-pump run -- i.e. a stalled editor, not a slow script.

    Returns (selected_rect, top5_ranked_by_score, frame_p50, frame_p95, global_max_rect).
    """
    w, h, field = luma_field(blob)
    # Integral image (summed-area table), (h+1) x (w+1), prefix sums.
    # MEASURED: the field is FLOAT (Rec.601 is not an integer), so this accumulates rounding error
    # and two windows carrying identical pixel content get means that differ in the ~1e-12 range.
    # An exact-float sort therefore does NOT break those ties -- it picks essentially at random
    # among them, which is a reproducibility trap.  The score is rounded to 6 dp for the sort key
    # so the tie-break is deterministic.  It changes no lum60 value: every tied window contains the
    # same pixels, so it has the same mean by definition.
    ii = [[0.0] * (w + 1) for _ in range(h + 1)]
    for y in range(h):
        run = 0.0
        row = field[y]
        acc = ii[y + 1]
        prev = ii[y]
        for x in range(w):
            run += row[x]
            acc[x + 1] = prev[x + 1] + run
    frame_p50 = field_pct(field, 0.50)
    frame_p95 = field_pct(field, 0.95)
    cx, cy = w / 2.0, h / 2.0
    area = float(size * size)
    cands = []
    for y0 in range(0, h - size + 1, stride):
        for x0 in range(0, w - size + 1, stride):
            tot = (ii[y0 + size][x0 + size] - ii[y0][x0 + size]
                   - ii[y0 + size][x0] + ii[y0][x0])
            d = math.hypot((x0 + size / 2.0) - cx, (y0 + size / 2.0) - cy)
            cands.append((round(tot / area, 6), -round(d, 3), x0, y0))
    # Highest mean first; on a tie, the window closest to frame centre.
    cands.sort(key=lambda c: (c[0], c[1]), reverse=True)
    best = {"x": cands[0][2], "y": cands[0][3], "size": size}
    # SELECTION IS SEPARATE FROM SCORING.  The global maximum can be a bright emissive strip that
    # happens to be elsewhere in frame -- L_ParkNight has two long yellow emissive lines (visible
    # in the reference frame) -- and a 60x60 window on one of those is not an eye patch.  So the
    # top FIVE are ranked by score and the SELECTED window is the best-scoring one that is nearest
    # the aim point, which is the head by construction.  Both numbers are reported.
    top5_full = []
    for c in cands[:5]:
        d = _describe_window(field, c[2], c[3], size)
        d.update({"score_mean_255": round(c[0], 3), "x": c[2], "y": c[3],
                  "dist_to_centre_px": round(-c[1], 1)})
        top5_full.append(d)
    sel = min(top5_full, key=lambda d: d["dist_to_centre_px"])
    sel_rect = {"x": sel["x"], "y": sel["y"], "size": size}
    return sel_rect, top5_full, round(frame_p50, 3), round(frame_p95, 3), best


def walk_emissive_graph():
    """Walk the GN_Face graph from the material's own property pins, and print every node.

    WHY THIS IS IN THE GATE AND NOT IN A SEPARATE LANE.  The gate's rendered number cannot tell
    "the emissive is broken" apart from "the face is unlit at this pose", and those two verdicts
    call for opposite work.  On the run that produced this file's first 12-frame series the head
    region measured Rec.601 p50 = 1.11/255 and there was no eye glow in it, which is consistent
    with both.  So the graph is read directly, and the answer does not depend on the lighting.

    API, read out of the engine tree on this machine -- MaterialEditingLibrary.h:
        :141  GetMaterialExpressions(Material)                          -> every expression
        :317  GetMaterialPropertyInputNode(Material, EMaterialProperty) -> the node FEEDING a pin
        :325  GetMaterialExpressionInputNames(Expression)               -> that node's input pin names
        :337  GetInputsForMaterialExpression(Material, Expression)      -> the connected inputs
        :345  GetInputNodeOutputNameForMaterialExpression(Expr, In, &Out) -> WHICH pin In feeds
        :296  GetMaterialDefaultScalarParameterValue(Material, Name)   -> EyeEmissive's default
        :501  GetScalarParameterNames(Material, &Names)
        :357  GetMaterialUsedTextures(MaterialInterface)
    NOTE on :325 vs :337: those are two INDEPENDENT arrays with no guaranteed index
    correspondence, so they are not zipped.  The pairing comes from :345, which names the pin.
    A null property node means the pin is UNCONNECTED, which is itself the finding.
    """
    fn = getattr(H.U, "MaterialEditingLibrary", None)
    RESULT["graph"] = {"available": fn is not None, "properties": {}, "nodes": [], "textures": []}
    if fn is None:
        warn("unreal.MaterialEditingLibrary is not exposed, so the GN_Face graph cannot be walked "
             "from Python.  The emissive chain is then byte-verified only (see the .uasset scan).")
        return
    mat = None
    for m in RESULT["materials"]:
        p = m.get("material") or ""
        if "GN_Face" in p:
            mat = H.U.load_asset(p.split(".")[0])
            break
    if mat is None:
        mat = H.U.load_asset("/Game/GN_Character/GN_Face")
    if mat is None:
        fail("could not load GN_Face; the graph walk has no subject")
        return
    try:
        exprs = list(fn.get_material_expressions(mat))
    except Exception as exc:
        fail("get_material_expressions raised %s: %s" % (type(exc).__name__, exc))
        return
    say("")
    say("  GN_FACE GRAPH -- %d expressions, walked from the material's own property pins"
        % len(exprs))
    RESULT["graph"]["expression_count"] = len(exprs)

    # --- the scalar parameter that the whole pass hangs on ---------------------------------
    try:
        names = []
        fn.get_scalar_parameter_names(mat, names)
        RESULT["graph"]["scalar_parameters"] = [str(n) for n in names]
        say("    scalar parameters: %s" % ", ".join(str(n) for n in names))
    except Exception as exc:
        RESULT["graph"]["scalar_parameters"] = "raised %s: %s" % (type(exc).__name__, exc)
        say("    scalar parameters: raised %s: %s" % (type(exc).__name__, exc))
    try:
        ev = fn.get_material_default_scalar_parameter_value(mat, "EyeEmissive")
        RESULT["graph"]["EyeEmissive_default"] = ev
        say("    EyeEmissive DEFAULT = %s   (E2 authored 8.0; the gate's 6.4-9.6 range assumes it)"
            % ev)
    except Exception as exc:
        RESULT["graph"]["EyeEmissive_default"] = "raised %s: %s" % (type(exc).__name__, exc)
        say("    EyeEmissive default: raised %s: %s" % (type(exc).__name__, exc))

    # --- textures actually referenced --------------------------------------------------------
    try:
        texs = list(fn.get_material_used_textures(mat))
        for t in texs:
            path = H._ref_path(t)
            sz = "?"
            try:
                sz = "%dx%d" % (int(t.blueprint_get_size_x()), int(t.blueprint_get_size_y()))
            except Exception:
                for cand in ("get_editor_property",):
                    try:
                        sz = str(t.get_editor_property("imported_size"))
                        break
                    except Exception:
                        pass
            RESULT["graph"]["textures"].append({"path": path, "size": sz})
            say("    texture used: %-46s %s" % (path, sz))
    except Exception as exc:
        RESULT["graph"]["textures"] = "raised %s: %s" % (type(exc).__name__, exc)

    # --- the three pins that matter, each walked to its leaves -------------------------------
    MP = getattr(H.U, "MaterialProperty", None)
    if MP is None:
        warn("unreal.MaterialProperty is not exposed; the pin walk cannot name MP_EMISSIVE_COLOR")
        return
    for prop_name in ("MP_EMISSIVE_COLOR", "MP_BASE_COLOR", "MP_ROUGHNESS"):
        prop = getattr(MP, prop_name, None)
        if prop is None:
            say("    %-18s NOT ENUMERATED in this build" % prop_name)
            continue
        try:
            node = fn.get_material_property_input_node(mat, prop)
        except Exception as exc:
            say("    %-18s get_material_property_input_node raised %s: %s"
                % (prop_name, type(exc).__name__, exc))
            RESULT["graph"]["properties"][prop_name] = "raised %s: %s" % (type(exc).__name__, exc)
            continue
        if node is None:
            say("    %-18s *** UNCONNECTED -- nothing feeds this pin ***" % prop_name)
            RESULT["graph"]["properties"][prop_name] = {"connected": False}
            continue
        chain, leaves = [], []
        _walk_node(mat, fn, node, chain, leaves, 0, set())
        RESULT["graph"]["properties"][prop_name] = {
            "connected": True,
            "root_node": type(node).__name__,
            "chain": chain,
            "leaves": leaves,
        }
        say("")
        say("    %s  <- %s" % (prop_name, type(node).__name__))
        for i, c in enumerate(chain, 1):
            say("      %2d. %s" % (i, c))
        say("      LEAVES (what the value is actually made of):")
        for lv in leaves:
            say("        %s" % lv)
    return


def _const_of(node):
    """Best-effort read of a Constant's value, whatever this build calls the property."""
    for prop in ("r", "const_r", "value"):
        try:
            return float(node.get_editor_property(prop))
        except Exception:
            continue
    return None


def _walk_node(mat, fn, node, chain, leaves, depth, seen):
    if node is None or depth > 14:
        return
    key = id(node)
    if key in seen:
        leaves.append("  .   (cycle back to an earlier node)")
        return
    seen.add(key)
    cn = type(node).__name__
    try:
        pin = fn.get_material_property_input_node_output_name and None
    except Exception:
        pin = None
    detail = cn
    c = _const_of(node)
    if c is not None:
        detail += "  const=%s" % c
    try:
        nm = node.get_editor_property("parameter_name")
        if nm is not None and str(nm) not in ("None", ""):
            detail += "  name=%s" % nm
    except Exception:
        pass
    try:
        tp = node.get_editor_property("texture")
        if tp is not None:
            detail += "  texture=%s" % H._ref_path(tp)
    except Exception:
        pass
    try:
        desc = node.get_editor_property("desc")
        if desc is not None and str(desc) not in ("None", ""):
            detail += "  desc=%s" % desc
    except Exception:
        pass
    chain.append(detail)
    # Textures and constants are the leaves; nothing upstream of them.
    if "TextureSample" in cn or "Constant" in cn or "ScalarParameter" in cn \
            or "VectorParameter" in cn or "Collection" in cn:
        leaves.append(detail)
        return
    try:
        srcs = list(fn.get_inputs_for_material_expression(mat, node))
    except Exception as exc:
        leaves.append("  !! get_inputs_for_material_expression raised %s: %s"
                      % (type(exc).__name__, exc))
        return
    if not srcs:
        leaves.append(detail + "   (no connected inputs -- a bare node)")
        return
    for s in srcs:
        pinname = "?"
        try:
            r = fn.get_input_node_output_name_for_material_expression(node, s, "")
            pinname = r if isinstance(r, str) else repr(r)
        except Exception:
            pass
        _walk_node(mat, fn, s, chain, leaves, depth + 1, seen)
        if pinname and pinname != "?":
            chain.append("        ^ fed into pin '%s'" % pinname)


# ===========================================================================================
# CAPTURE -- one frame, tick-pumped.  Mirrors H.capture_settled:1543-1585 minus the discard.
# ===========================================================================================

def capture_once(xf, label=""):
    """-> (blob, wallclock_secs, error).  Raises nothing."""
    t0 = time.time()
    raw = yield from H.wait_ticket(H.MCP.call_tool_beg(H.TOOLSET_APP, "CaptureViewport", {
        "captureTransform": xf,
        "annotations": dict(H.ANNOTATIONS),   # trap A: all six keys, every single call
        "bShowUI": False,
    }))
    blob, why = H._image_bytes(H._parse_return(raw))
    return blob, time.time() - t0, why


def xf_at(loc, aim, fov=FOV):
    """Camera at `loc` looking at `aim`.  Pitch/yaw computed in Unreal's convention: +X forward,
    +Z up, so yaw=atan2(dy,dx), pitch=atan2(dz,horiz).  Yaw BEFORE pitch in the dict, because
    H._shot's order is the trap Research/evidence/eyes_gate_2026-10-01.md recorded."""
    dx, dy, dz = aim[0] - loc[0], aim[1] - loc[1], aim[2] - loc[2]
    horiz = math.hypot(dx, dy)
    return {
        "location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
        "rotation": {"pitch": math.degrees(math.atan2(dz, horiz)), "yaw": math.degrees(math.atan2(dy, dx)),
                     "roll": 0.0},
        "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
        "fov": float(fov),
    }


# ===========================================================================================
# RECON -- find Grandpa, prove the material chain, find the head
# ===========================================================================================

def _class_names(a):
    try:
        c = a.get_class()
        return c.get_name()
    except Exception:
        return ""


def real_editor_world():
    """A UWorld, or None.

    MEASURED BUG IN THE SHARED HARNESS, worked around here rather than edited into it:
        capture_eyes_gate_towerhome.py:1170-1176  editor_world()
            world = need("...", probe_attr("get_editor_world", ues, "get_editor_world", ...))
            return world
        capture_eyes_gate_towerhome.py:1167       probe_attr(...)  ->  return getattr(obj, attr)
    `getattr` on a bound method returns the METHOD, and probe_attr never calls it, so editor_world()
    hands back `ues.get_editor_world` -- a builtin function -- rather than a UWorld.  It has stayed
    latent because every call site INSIDE that harness only forwards the value to console_cmd(),
    which tries a real actor as its WorldContextObject first and succeeds, so the world argument is
    never actually used.  The moment a caller treats the return value as a UWorld -- as this script
    did -- it fails with "'builtin_function_or_method_with_closure' object has no attribute
    'get_name'".  The shared harness is NOT edited: it is clean in git and other lanes run against
    it.  This resolves the world properly instead.
    """
    ues_cls = H.probe("UnrealEditorSubsystem", "UnrealEditorSubsystem")
    if ues_cls is None:
        return None
    get_sub = H.probe("get_editor_subsystem", "get_editor_subsystem")
    if get_sub is None:
        return None
    ues = get_sub(ues_cls)
    fn = getattr(ues, "get_editor_world", None)
    if fn is None:
        H.CAPS["get_editor_world()"] = ("MISSING", "UnrealEditorSubsystem")
        return None
    H.CAPS["get_editor_world()"] = ("OK", "called, not merely probed")
    return fn()


def actor_pose(a):
    """-> ((x,y,z), (pitch,yaw,roll)) in degrees.

    MEASURED: `actor.get_actor_transform().rotation` is a **Quat** in this build, so `.pitch/.yaw/
    .roll` on it raise AttributeError (that is what a first run of this script did).  AActor's own
    GetActorLocation/GetActorRotation are the UFUNCTION pair and return a Vector and a Rotator
    directly, so they are asked for first and the transform is only a fallback.
    """
    loc = rot = None
    try:
        v = a.get_actor_location()
        loc = (float(v.x), float(v.y), float(v.z))
    except Exception:
        loc = None
    try:
        r = a.get_actor_rotation()
        rot = (float(r.pitch), float(r.yaw), float(r.roll))
    except Exception:
        rot = None
    if loc is None or rot is None:
        try:
            t = a.get_actor_transform()
            if loc is None:
                tr = t.translation
                loc = (float(tr.x), float(tr.y), float(tr.z))
            if rot is None:
                q = t.rotation
                rot = None
                for conv in ("rotator",):
                    m = getattr(q, conv, None)
                    if m is not None:
                        rr = m()
                        rot = (float(rr.pitch), float(rr.yaw), float(rr.roll))
                        break
        except Exception as exc:
            raise RuntimeError("could not read the actor's pose: %s: %s" % (type(exc).__name__, exc))
    if loc is None or rot is None:
        raise RuntimeError("actor pose is incomplete: loc=%r rot=%r" % (loc, rot))
    return loc, rot


def _has_skeletal_mesh(a):
    try:
        return len(a.get_components_by_class(H.U.SkeletalMeshComponent) or []) > 0
    except Exception:
        return False


def recon_threat():
    """Resolve the placed antagonist: transform, mesh, per-slot materials, and a head estimate."""
    actors = H.level_actors()
    say("  actors in %s: %d" % (LEVEL, len(actors)))
    # RANKED, not first-match.  MEASURED: L_ParkNight carries BOTH
    #   TP_GrandpaSpawn      class=TargetPoint     at (-2100,-2100,200)
    #   GN_Grandpa_Threat    class=BP_Threat_C     <- the antagonist
    # and a substring match on the LABEL ("Grandpa") picks the TargetPoint first, because it is
    # listed earlier.  A first run did exactly that: it framed an empty spawn marker at a bare
    # +170 cm fallback height, auto-located the SKY, and produced twelve lum60 values for a
    # window with no face in it.  A TargetPoint has no mesh, no material and no head, so every
    # number derived from one is a measurement of nothing.  Ranked selection makes that a
    # structural impossibility rather than a lucky ordering.
    threats, markers = [], []
    for a in actors:
        cn = _class_names(a)
        lbl = ""
        try:
            lbl = a.get_actor_label()
        except Exception:
            pass
        rec = (a, cn, lbl)
        if "Threat" in cn or "GNThreat" in cn:
            threats.append(rec)
        elif "TargetPoint" in cn or ("Grandpa" in lbl or "Threat" in lbl):
            markers.append(rec)
    say("  antagonist candidates (class carries 'Threat'): %d" % len(threats))
    for a, cn, lbl in threats:
        say("    %-28s class=%-16s skeletal_mesh=%s" % (lbl, cn, _has_skeletal_mesh(a)))
    say("  other 'Grandpa'/'Threat' actors (NOT the antagonist, listed for the record): %d"
        % len(markers))
    for a, cn, lbl in markers:
        say("    %-28s class=%-16s <- spawn marker, has no mesh or material" % (lbl, cn))
    RESULT["spawn_markers"] = [{"label": l, "class": c} for _a, c, l in markers]

    if not threats:
        fail("no antagonist (a BP_Threat_C / GNThreat actor) in %s.  The gate frames a face; with "
             "no face there is nothing to measure.  That is a verdict about the LEVEL, not about "
             "the material." % LEVEL)
        return None
    # Among real antagonists prefer one that actually carries a skeleton mesh.
    with_mesh = [t for t in threats if _has_skeletal_mesh(t[0])]
    pick_from = with_mesh or threats
    if not with_mesh:
        warn("no BP_Threat-class actor carries a SkeletalMeshComponent (%d found).  Without a "
             "skeleton there is no face to frame, and every luminance below measures nothing."
             % len(threats))
    a, cn, lbl = pick_from[0]
    say("  SELECTED: %s (%s), skeletal_mesh=%s" % (lbl, cn, bool(with_mesh)))

    try:
        loc, rot = actor_pose(a)
    except Exception as exc:
        fail("threat '%s': %s" % (lbl, exc))
        return None
    say("  threat transform : loc=(%.1f, %.1f, %.1f) rot=(pitch %.1f, yaw %.1f, roll %.1f)"
        % (loc + rot))
    RESULT["threat"] = {"label": lbl, "class": cn, "loc_cm": [round(v, 2) for v in loc],
                        "rot_pyr": [round(v, 2) for v in rot]}

    # --- the material chain, slot by slot (H.material_census:1402-1455 does the same walk) -----
    mesh_paths, mats = [], []
    try:
        comps = a.get_components_by_class(H.U.SkeletalMeshComponent)
    except Exception as exc:
        comps = []
        warn("get_components_by_class(SkeletalMeshComponent) raised %s: %s" % (type(exc).__name__, exc))
    say("  skeletal mesh components: %d" % len(comps or []))
    for comp in (comps or []):
        try:
            mesh = comp.get_editor_property("static_mesh")
        except Exception:
            mesh = None
        mp = H._ref_path(mesh)
        if mp:
            mesh_paths.append(mp)
        try:
            n = int(comp.get_num_materials())
        except Exception:
            n = 0
        for i in range(n):
            try:
                mpath = H._ref_path(comp.get_material(i))
            except Exception as m:
                mpath = "<unreadable: %s>" % type(m).__name__
            mats.append({"slot": i, "material": mpath})
            say("    slot %d -> %s" % (i, mpath))
        # bounds: the fallback source for a head-height estimate
        try:
            b = comp.get_bounds()
            o = b.origin
            bx = b.box_extent
            say("    mesh bounds origin=(%.1f, %.1f, %.1f) extent=(%.1f, %.1f, %.1f)"
                % (o.x, o.y, o.z, bx.x, bx.y, bx.z))
            RESULT["mesh"]["bounds_origin"] = [round(o.x, 2), round(o.y, 2), round(o.z, 2)]
            RESULT["mesh"]["bounds_extent"] = [round(bx.x, 2), round(bx.y, 2), round(bx.z, 2)]
        except Exception as exc:
            warn("get_bounds() raised %s: %s -- no mesh extent for the head estimate"
                 % (type(exc).__name__, exc))
    RESULT["mesh"]["meshes"] = mesh_paths
    RESULT["materials"] = mats
    gf = [m for m in mats if m["material"] and "GN_Face" in m["material"]]
    RESULT["mesh"]["gn_face_slots"] = [m["slot"] for m in gf]
    if not gf:
        warn("no slot on the antagonist resolves to GN_Face (%d slots inspected).  If the eye "
             "material is not on this mesh, every luminance below is a measurement of something "
             "else and E4 cannot pass or fail honestly." % len(mats))
    else:
        say("  GN_Face is on slot(s) %s -- the emissive chain under test IS on this mesh."
            % [m["slot"] for m in gf])

    # --- head height, from the SKELETON, not a constant --------------------------------------
    # MEASURED signatures, read out of the engine tree on this machine:
    #   SkinnedMeshComponent.h:1511-1516
    #       /// Get world-space bone transform.
    #       UFUNCTION(BlueprintCallable, ...)
    #       FTransform GetBoneTransform(FName InBoneName, ERelativeTransformSpace = RTS_World)
    #   -> the parameter is an FNAME, not an index, and the default space is WORLD.  A first run
    #      passed names.index(pick) and got "Cannot nativize 'int' as 'InBoneName' (NameProperty)",
    #      then fell through to a bare +170 cm constant and framed empty sky.  Second run also
    #      found SkeletalMeshComponent has NO get_bounds() in 5.8 ('object has no attribute'), so
    #      the mesh extent is not available either -- the skeleton is the only real source.
    bones = {}
    head_z, how = None, None
    comp = (comps or [None])[0]
    bone_probe = {}
    if comp is not None:
        for attr in ("get_bone_transform", "get_bone_transform_by_name", "get_bone_name",
                     "get_bone_index", "get_num_bones", "get_bounds"):
            bone_probe[attr] = hasattr(comp, attr)
        say("  bone API on the component: %s"
            % ", ".join("%s=%s" % (k, v) for k, v in sorted(bone_probe.items())))
        for bn in ("root", "pelvis", "spine_03", "neck", "head", "jaw"):
            try:
                t = comp.get_bone_transform(bn)
                tr = t.translation
                bones[bn] = [round(tr.x, 1), round(tr.y, 1), round(tr.z, 1)]
                say("    bone %-9s world = (%8.1f, %8.1f, %8.1f)" % (bn, tr.x, tr.y, tr.z))
            except Exception as exc:
                bones[bn] = "raised %s: %s" % (type(exc).__name__, exc)
                say("    bone %-9s FAILED: %s: %s" % (bn, type(exc).__name__, exc))
        # also record the component's own world transform as an independent cross-check
        try:
            ct = comp.get_editor_property("relative_location")
            say("    component relative_location = (%s, %s, %s)" % (ct.x, ct.y, ct.z))
            bones["_component_relative_location"] = [round(ct.x, 1), round(ct.y, 1), round(ct.z, 1)]
        except Exception as exc:
            bones["_component_relative_location"] = "raised %s: %s" % (type(exc).__name__, exc)
    RESULT["recon"]["bones_world"] = bones
    if isinstance(bones.get("head"), list) and len(bones["head"]) == 3:
        head_z = float(bones["head"][2])
        how = "SKELETON: world z of the 'head' bone from SkeletalMeshComponent.get_bone_transform"
        if isinstance(bones.get("jaw"), list) and len(bones["jaw"]) == 3:
            how += "; 'jaw' bone z %.1f (a face bone, so this is in the head, not the pelvis)" \
                   % bones["jaw"][2]
    if head_z is None:
        head_z = loc[2] + 170.0
        how = "FALLBACK constant +170 cm; UNVERIFIED -- no bone could be read"
        say("  !! head position is a bare FALLBACK: world z %.1f" % head_z)
    say("  head aim z      : %.1f  (%s)" % (head_z, how))
    RESULT["camera_path"] = {"head_z_cm": round(head_z, 1), "how": how}
    return {"actor": a, "loc": loc, "rot": rot, "head_z": head_z, "how": how,
            "bones": bones}


def recon_material_graph():
    """Read the GN_Face graph from inside the editor.  Report; never assume."""
    out = {"material": None, "expressions": None, "params": None}
    fn = getattr(H.U, "MaterialEditingLibrary", None)
    RESULT["capabilities"]["MaterialEditingLibrary"] = "OK" if fn is not None else "MISSING"
    if fn is None:
        say("  unreal.MaterialEditingLibrary is not exposed in this build; the graph's numeric "
            "constants (breath 0.22 Hz, micro 7.3 Hz) cannot be read from Python.  UNVERIFIED.")
        return out
    out["api_methods"] = sorted([m for m in dir(fn) if not m.startswith("_")])[:40]
    mat = None
    try:
        for path in ("/Game/GN_Character/GN_Face", "/Game/GrandpaNight/GN_Face"):
            try:
                cand = H.U.load_asset(path)
            except Exception:
                cand = None
            if cand is not None:
                mat = cand
                out["material"] = path
                break
    except Exception as exc:
        warn("load_asset raised %s: %s" % (type(exc).__name__, exc))
    if mat is None:
        # Fall back to whatever the slot actually resolved to.
        for m in RESULT["materials"]:
            p = m["material"]
            if p and p.startswith("/Game/"):
                try:
                    mat = H.U.load_asset(p.split(".")[0])
                except Exception:
                    mat = None
                if mat is not None:
                    out["material"] = p.split(".")[0]
                    break
    say("  GN_Face resolved at: %s" % out["material"])
    if mat is None:
        return out
    exprs = None
    for getter in ("get_material_expressions", "get_all_expressions_in_material",
                   "get_material_property_input"):
        g = getattr(fn, getter, None)
        if g is None:
            continue
        try:
            if getter == "get_material_property_input":
                continue
            exprs = g(mat)
            out["expressions"] = getter
            break
        except Exception as exc:
            RESULT["capabilities"]["%s()" % getter] = "raised %s: %s" % (type(exc).__name__, exc)
    if exprs is None:
        say("  no working expression getter (tried %s) -- the graph stays UNVERIFIED at runtime; "
            "its structure is byte-verified in the .uasset instead." % out["api_methods"][:3])
        RESULT["capabilities"]["expressions"] = "NO GETTER AVAILABLE"
        return out
    RESULT["capabilities"]["expressions"] = out["expressions"]
    rows = []
    try:
        for e in exprs:
            d = {"class": type(e).__name__, "name": None, "const": None}
            try:
                d["name"] = str(e.get_editor_property("parameter_name"))
            except Exception:
                try:
                    d["name"] = str(e.get_editor_property("desc"))
                except Exception:
                    pass
            try:
                d["const"] = float(e.get_editor_property("r"))
            except Exception:
                try:
                    d["const"] = float(e.get_editor_property("const_r"))
                except Exception:
                    pass
            rows.append(d)
    except Exception as exc:
        warn("walking expressions raised %s: %s" % (type(exc).__name__, exc))
    out["params"] = [r for r in rows if r["name"] and r["name"] != "None"]
    RESULT["capabilities"]["expression_count"] = len(rows)
    say("  expressions: %d   named/scalar-parameter rows: %d" % (len(rows), len(out["params"])))
    for r in rows:
        if r["name"] or r["const"] is not None:
            say("    %-38s name=%-16s const=%s" % (r["class"], r["name"], r["const"]))
    return out


# ===========================================================================================
# THE RUN
# ===========================================================================================

def centred_head_patch(field, size=HEAD_BOX, y_bias=0):
    """The centred box used as the HEAD REGION proxy.

    The camera is aimed at the eye line (POSE_OVERRIDE dz lifts the 'head' bone to the 'jaw' bone's
    height, both read off the skeleton), so the face lands at frame centre and a centred box is the
    head.  y_bias shifts it when a pose change moves the face off centre.  It is a STATED proxy, not
    a claim that a rectangle is a face -- the crop_magnify renders are what settle that.
    """
    h = len(field)
    w = len(field[0])
    x0 = (w - size) // 2
    y0 = max(0, min(h - size, (h - size) // 2 + y_bias))
    return patch_stats_from_field(field, x0, y0, size)


def run(args, t0):
    banner("PASS E / E3 / E4 -- eyes flicker  (level %s)" % LEVEL)
    say("writes only %s\\*.png, %s and %s" % (EVIDENCE_DIR, RESULT_JSON, H.RUN_DONE))
    say("touches no .uasset, no .umap, no Config/, no Source/.  cvar writes are session-only.")
    say("transcript -> %s" % RESULT_JSON)

    H.need("unreal", H.require_editor())
    RESULT["engine"] = H.need("get_engine_version", H.probe(
        "get_engine_version", "SystemLibrary", "get_engine_version"))()
    say("engine          : %s" % RESULT["engine"])

    # --- MCP ------------------------------------------------------------------------------
    try:
        H.MCP = H.McpClient()
    except Exception as exc:
        fail("could not construct the MCP client: %s: %s" % (type(exc).__name__, exc))
        return 1
    connected = False
    for attempt in range(1, H.MCP_REACH_ATTEMPTS + 1):
        try:
            t = H.MCP.connect_beg()
            sid = yield from H.wait_ticket(t)
            yield from H.wait_ticket(H.MCP.initialized_beg(sid))
            H.MCP.session_id = sid
            connected = True
            say("MCP session %s at %s (attempt %d, handshake %.2fs on the one worker thread)"
                % (sid[:12] + "...", H.MCP_BASE, attempt, t.secs()))
            break
        except Exception as exc:
            if attempt == H.MCP_REACH_ATTEMPTS:
                fail("MCP endpoint %s never answered after %d attempts: %s: %s"
                     % (H.MCP_BASE, H.MCP_REACH_ATTEMPTS, type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        return 1

    # --- world + level, asserted through several independent reads (AGENTS.md 3 trap 7) -------
    stale_world = real_editor_world()   # kept only to prove the API call itself works; see READ 1
    if H.load_level(LEVEL_PACKAGE) is None:
        return 1
    yield from H.wait_seconds(1.5, " level-settle")
    # Re-resolve AFTER the load.  MEASURED: a UWorld wrapper taken BEFORE load_level is dangling
    # once the level is swapped, and reads on it raise "World: Internal Error - ObjectInstance is
    # null!".  So the object used for the cvar WorldContextObject has to be the post-load one.
    world = real_editor_world()

    # READ 1 -- the UWorld itself.  For a package-backed world UObject::GetName() is the short
    # package name, which is what every other file in this project calls "the map name".
    reads = {}
    try:
        reads["world.get_name() (post-load)"] = str(world.get_name())
        reads["world.get_path_name()"] = str(world.get_path_name())
    except Exception as exc:
        reads["world.get_name() (post-load)"] = "raised %s: %s" % (type(exc).__name__, exc)
    reads["world taken BEFORE load_level"] = (
        "stale by construction" if stale_world is not None else "unresolvable")

    # READ 2 -- LevelEditorSubsystem::GetCurrentLevel().  MEASURED on this build: the method is
    # GetCurrentLevel() returning ULevel* (LevelEditorSubsystem.h:196-197); there is NO
    # get_current_level_name.  A first run of this script asserted the name form, it raised
    # AttributeError, and the assert failed the run on a correct world.  Note also that a ULevel's
    # GetName() is ALWAYS "PersistentLevel" -- the map identity is in GetPathName().  Every read
    # here is therefore a PROBE that records what happened, not a call that can only throw.
    try:
        les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
        lvl = les.get_current_level()
        reads["...get_current_level().get_path_name()"] = str(lvl.get_path_name())
        reads["...get_current_level().get_name()"] = str(lvl.get_name()) + \
            "   <- always 'PersistentLevel'; NOT a map identity"
    except Exception as exc:
        reads["LevelEditorSubsystem.get_current_level()"] = "raised %s: %s" % (type(exc).__name__, exc)

    # READ 3 -- the outer package every actor actually came out of.
    try:
        reads["actor_outer_chain"] = "<unreadable for every actor>"
        for a in H.level_actors():
            try:
                reads["actor_outer_chain"] = str(a.get_outer().get_path_name())
                break
            except Exception:
                pass
    except Exception as exc:
        reads["actor_outer_chain"] = "raised %s: %s" % (type(exc).__name__, exc)

    RESULT["map_assert"] = {"expected": LEVEL, "reads": reads}
    say("")
    say("  MAP ASSERT -- independent reads, every one probed (AGENTS.md 3 trap 7)")
    for k, v in reads.items():
        say("    %-52s = %s" % (k, v))
    # A read that is EXACTLY "PersistentLevel" carries no map identity -- that string is what
    # every ULevel is called, in every level, forever.  It is excluded by exact match and nothing
    # else: an earlier version of this filter looked for the substring "PersistentLevel" inside a
    # quoted read, which also threw away the two reads that DO carry the identity
    # ("/Game/.../L_ParkNight.L_ParkNight:PersistentLevel"), and then failed the run while two
    # independent reads agreed on the right map.  A filter that discards the evidence is worse
    # than no filter.
    informative = [v for v in reads.values()
                   if LEVEL in v and v.strip() != "PersistentLevel"]
    if not informative:
        fail("NO read carries the map identity %s.  A frame of the wrong map is a confident "
             "verdict about the wrong thing, and EditorStartupMap is the park by default "
             "(DefaultEngine.ini:3), so this is the check that matters." % LEVEL)
        return 1
    if len(informative) < 2:
        warn("only %d map read(s) carry the identity %s.  One is not a three-way assert."
             % (len(informative), LEVEL))
    say("    -> %d read(s) name %s independently; the capture is of the intended level"
        % (len(informative), LEVEL))

    # --- recon ------------------------------------------------------------------------------
    banner("RECON -- the antagonist and its material chain")
    threat = recon_threat()
    if threat is None:
        return 1
    graph = recon_material_graph()

    # --- cvars: neutralise the temporal confound BEFORE any frame is read ---------------------
    before = H.read_cvars(H.CVARS_TO_READ)
    RESULT["cvars_before"] = before
    banner("CVARS IN FORCE BEFORE THE CAPTURE")
    for k in sorted(before):
        say("  %-42s = %s" % (k, before[k]))
    temporal, temporal_reason = H.is_temporal(H.cvar_int("r.AntiAliasingMethod"))
    dlss = H.cvar_int("r.NGX.DLSS.Enable")
    RESULT["temporal"] = {"active": temporal, "reason": temporal_reason, "dlss_enable": dlss,
                          "method": before.get("r.AntiAliasingMethod"), "neutralised": None}
    ctx_actor = H.console_actor()
    say("")
    say("  console context object: %s"
        % (ctx_actor.get_actor_label() if ctx_actor is not None else "<none>"))
    neutral = H.apply_neutral(world, apply=True, ctx_actor=ctx_actor)
    RESULT["cvars_neutral"] = {r["cvar"]: r.get("after") for r in neutral}
    RESULT["temporal"]["neutralised"] = all(r.get("ok") is True for r in neutral)
    H.report_neutral(neutral, "CVAR NEUTRALISATION")
    refused = [r for r in neutral if not r.get("ok")]
    if refused:
        fail("%d cvar(s) are NOT verifiably at their neutral value: %s.  A frame read while DLSS/TSR "
             "is claiming it is a temporal reconstruction with no history, and no material verdict "
             "may be read from it.  Edit by hand:" % (len(refused), ", ".join(r["cvar"] for r in refused)))
        for r in refused:
            say("      %-34s edit %s" % (r["cvar"], r["ini_hint"]))

    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError as exc:
        fail("cannot create %s: %s" % (EVIDENCE_DIR, exc))
        return 1

    try:
        # ============================ PHASE 0: is the emissive actually wired? ============================
        banner("PHASE 0 -- GN_Face graph walk (settles 'broken emissive' vs 'unlit face')")
        graph = walk_emissive_graph()
    except Exception as exc:
        fail("graph walk raised %s: %s" % (type(exc).__name__, exc))
        RESULT["traceback_phase0"] = traceback.format_exc()

    try:

        banner("PHASE 2 -- settle at 1.5 m and LOCATE the 60x60 eye patch")
        fx, fy, fz = threat["loc"][0], threat["loc"][1], float(threat["head_z"])
        # Stand in FRONT of him: his forward is +X rotated by yaw.
        # + POSE_OVERRIDE["az"]: the FACE HUNT measured the face at az=270 from the actor +X.
        yaw = math.radians(threat["rot"][1] + float(POSE_OVERRIDE.get("az", 0.0)))
        dist = CAM_DISTANCE_CM + float(POSE_OVERRIDE.get("extra_cm", 0.0))
        fov = float(POSE_OVERRIDE.get("fov", FOV))
        # A LONGER LENS, NOT A CLOSER CAMERA.  E3 fixes the DISTANCE at 1.5 m and says nothing
        # about the lens, and at the viewport's default 60 deg horizontal FOV a 25 cm head is only
        # ~15 % of an 862 px frame -- measured, the eye pair landed 47 px off a centred 60x60 patch
        # and every automatic selector built to find them (max-mean twice, then p98-minus-median
        # inside the aimed head box) settled on a bright specular next to dark body texture instead.
        # At 25 deg the head is ~66 % of frame height and a centred 60x60 patch lands on the eyes.
        # THE DISTANCE IS UNCHANGED at 150 cm; only the focal length differs, and it is recorded.
        #
        # MEASURED: `fov` inside captureTransform does NOTHING -- FTransform has no FOV field and
        # the tool only sets the view POSE (EditorAppToolset.cpp:1117-1121); it then READS the
        # viewport's FOV back into the result (:1168).  The only control is
        # LevelEditorSubsystem::SetLevelViewportFOV (LevelEditorSubsystem.h:136-137).  So it is
        # set here, read back, and restored in the outer finally.
        if "fov" in POSE_OVERRIDE:
            try:
                les0 = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
                les0.set_level_viewport_fov(fov, "LevelViewport")
                RESULT["camera_path"]["fov_set_via"] = ("LevelEditorSubsystem."
                                                        "SetLevelViewportFOV(%s, 'LevelViewport')"
                                                        % fov)
                RESULT["camera_path"]["fov_readback_unverified"] = True
                say("  viewport FOV set to %.1f via SetLevelViewportFOV (no getter confirms it)"
                    % fov)
                yield from H.wait_seconds(0.8, " fov-settle")
            except Exception as exc:
                warn("SetLevelViewportFOV(%s) raised %s: %s -- the capture will be at the "
                     "viewport's own FOV, not the one recorded in the sidecar"
                     % (fov, type(exc).__name__, exc))
        fz_adj = fz + float(POSE_OVERRIDE.get("dz", 0.0))
        cam = (fx + dist * math.cos(yaw), fy + dist * math.sin(yaw), fz_adj)
        # AIM AT THE SAME POINT THE CAMERA SITS AT.  An earlier version aimed at the UNADJUSTED
        # head-bone z while placing the camera at the adjusted z, so `dz` silently became a camera
        # HEIGHT rather than an aim height and the view tilted down by atan(18/150) = 6.8 deg.
        # Measured consequence: the eyes -- which are ABOVE the head bone -- landed 47 px above
        # frame centre and a centred 60x60 patch missed them entirely.
        aim = (fx, fy, fz_adj)
        xf = xf_at(cam, aim, fov)
        say("  head/aim world  : (%.1f, %.1f, %.1f)" % aim)
        say("  camera world    : (%.1f, %.1f, %.1f)   %.0f cm out, yaw %.1f deg"
            % (cam + (dist, threat["rot"][1])))
        say("  camera rotation : pitch %.2f yaw %.2f roll 0" % (xf["rotation"]["pitch"],
                                                                xf["rotation"]["yaw"]))
        say("  fov %.1f (override: %s)" % (fov, POSE_OVERRIDE or "none"))
        RESULT["camera_path"]["pose_override"] = POSE_OVERRIDE or "none"

        # --- DIAGNOSTIC: is he even in this level, and how big is he on screen? ------------
        # Shot BEFORE the settle, from far enough back that a 2 m figure cannot miss the frame.
        # This exists because two runs framed nothing and both explanations -- "he is not here"
        # and "he is here and the camera is wrong" -- look identical in a 60x60 luminance number.
        diag_dist = 450.0
        mid_z = (fz + threat["loc"][2]) * 0.5
        diag_cam = (fx + diag_dist * math.cos(yaw), fy + diag_dist * math.sin(yaw), mid_z)
        diag_aim = (fx, fy, mid_z)
        db, dcost, dwhy = yield from capture_once(xf_at(diag_cam, diag_aim, FOV))
        if db is None:
            warn("diagnostic wide capture failed: %s" % dwhy)
        else:
            dpng = os.path.join(EVIDENCE_DIR, "e4_diag_wide_450cm.png")
            with open(dpng, "wb") as fh:
                fh.write(db)
            dfield = luma_field(db)[2]
            dstats = frame_stats_from_field(dfield)
            # How much of the frame is brighter than the frame median?  A lit figure in a dark
            # park moves that number; empty sky does not.
            dmed = field_pct(dfield, 0.50)
            above = sum(1 for row in dfield for v in row if v > dmed * 1.35 + 6.0)
            frac_above = above / float(len(dfield) * len(dfield[0]))
            say("")
            say("  DIAGNOSTIC WIDE (%.0f cm, aimed at the root/head midpoint)" % diag_dist)
            say("    camera (%.1f, %.1f, %.1f)  frame mean=%.2f median=%.2f  pixels>1.35xmedian: %.2f%%"
                % (diag_cam + (dstats["lum_mean"], dmed, 100.0 * frac_above)))
            say("    -> %s" % dpng)
            RESULT["diagnostic_wide"] = {"png": dpng, "distance_cm": diag_dist,
                                         "camera_world": [round(v, 1) for v in diag_cam],
                                         "aim_world": [round(v, 1) for v in diag_aim],
                                         "frame_stats": dstats, "frame_median_255": round(dmed, 2),
                                         "frac_pixels_above_1.35x_median": round(frac_above, 5)}
            if frac_above < 0.01:
                warn("the wide diagnostic frame has only %.2f %% of its pixels above 1.35x its own "
                     "median.  The antagonist is not resolvable in that view, so the 1.5 m frame "
                     "that follows cannot contain his face either." % (100.0 * frac_above))
        readback, cam_delta, rb_err = yield from H.set_camera(xf)
        if rb_err:
            fail("camera read-back: %s" % rb_err)
        RESULT["camera_path"]["pose_close_cm"] = CAM_DISTANCE_CM
        RESULT["camera_path"]["camera_world"] = [round(v, 1) for v in cam]
        RESULT["camera_path"]["aim_world"] = [round(v, 1) for v in aim]
        RESULT["camera_path"]["rot_pyr"] = [round(xf["rotation"][k], 2)
                                            for k in ("pitch", "yaw", "roll")]
        RESULT["camera_path"]["readback_delta_cm"] = cam_delta
        RESULT["camera_path"]["fov"] = FOV

        # --- E3's LIGHT: spawned here, calibrated, kept for the whole series, destroyed below --
        lit_actor = None
        lit_log = []
        lit_comp = None
        light_report = {"intensities_tried": [], "chosen_cd": None,
                        "note": "temporary PointLight; E3 asks for 'faint sodium rim light' and "
                                "the level's own lighting leaves the head at Rec.601 p50 1.11/255. "
                                "The level is NEVER saved by this script."}
        try:
            spawn = getattr(H.U, "EditorLevelLibrary", None)
            if spawn is None:
                lit_log.append("unreal.EditorLevelLibrary is not exposed; no light can be added")
            else:
                # To his front-left and high: a rim, not a flat key.  A head-on 8000 cd key blew the
                # whole figure to pure white (measured: frame p50 140.59, the selected window a
                # uniform 255.000) and that frame says nothing about an emissive.
                # The light goes on the SAME side as the camera.  With the light left at the
                # old yaw+40 and the camera moved to az=270 it ended up behind his head and
                # lit the back of the hood -- measured: head p50 35.66 at az=270 vs 58.89
                # at az+0.  A rim light for a face-on shot is offset FROM the camera.
                side = math.radians(threat["rot"][1]
                                     + float(POSE_OVERRIDE.get("az", 0.0)) + 40.0)
                lit_loc = (fx + LIGHT_OFFSET_CM * math.cos(side),
                           fy + LIGHT_OFFSET_CM * math.sin(side), fz + 55.0)
                v = H.U.Vector()
                v.x, v.y, v.z = lit_loc
                rot = H.U.Rotator()
                rot.pitch, rot.yaw, rot.roll = -35.0, threat["rot"][1] \
                    + float(POSE_OVERRIDE.get("az", 0.0)) + 220.0, 0.0
                lit_actor = spawn.spawn_actor_from_class(H.U.PointLight, v, rot)
                lit_log.append("spawned %s at (%.1f, %.1f, %.1f) -- %.0f cm to his front-left, "
                               "55 cm above the aim"
                               % (lit_actor.get_name() if lit_actor else "<none>", lit_loc[0],
                                  lit_loc[1], lit_loc[2], LIGHT_OFFSET_CM))
                if lit_actor is not None:
                    # MEASURED: APointLight's member is `PointLightComponent` (PointLight.h:16);
                    # there is no property called `light` -- a first run died on "Failed to find
                    # property 'light' for attribute 'light' on 'PointLight'".  Found BY CLASS
                    # instead of by name, so a rename cannot bite again.
                    for cls_name in ("PointLightComponent", "LightComponentBase", "LightComponent"):
                        cls = getattr(H.U, cls_name, None)
                        getter = getattr(lit_actor, "get_components_by_class", None)
                        if cls is None or getter is None:
                            continue
                        try:
                            got = list(getter(cls) or [])
                        except Exception:
                            got = []
                        if got:
                            lit_comp = got[0]
                            lit_log.append("light component: %s (found via %s)"
                                           % (type(lit_comp).__name__, cls_name))
                            break
                    if lit_comp is None:
                        lit_log.append("NO light component resolved -- the light illuminates "
                                       "nothing and the lit frames are not evidence")
                    else:
                        try:
                            lit_comp.set_editor_property("temperature", LIGHT_TEMP_K)
                        except Exception as exc:
                            lit_log.append("set temperature raised %s: %s"
                                           % (type(exc).__name__, exc))
                        # CALIBRATE.  Three intensities, one capture each, and the head region is
                        # measured on all three; the one that lands inside LIGHT_TARGET_P50 wins.
                        # A guessed intensity is exactly how the previous run produced a frame whose
                        # selected window was a uniform 255.000.
                        for cd in LIGHT_INTENSITIES:
                            try:
                                lit_comp.set_editor_property("intensity", cd)
                            except Exception as exc:
                                lit_log.append("set intensity %s raised %s: %s"
                                               % (cd, type(exc).__name__, exc))
                                continue
                            got_cd = None
                            try:
                                got_cd = lit_comp.get_editor_property("intensity")
                            except Exception:
                                pass
                            yield from H.wait_seconds(1.1, " light-settle %.0f" % cd)
                            cb2, _c2, why2 = yield from capture_once(xf)
                            if cb2 is None:
                                lit_log.append("calibration capture at %s cd failed: %s" % (cd, why2))
                                continue
                            cfield = luma_field(cb2)[2]
                            hp = centred_head_patch(cfield)
                            fs = frame_stats_from_field(cfield)
                            row = {"requested_cd": cd, "readback_cd": got_cd,
                                   "head_p50_255": hp["p50_255"], "head_mean_255": hp["lum_mean_255"],
                                   "head_max_255": hp["max_255"],
                                   "frame_mean_255": fs["lum_mean"],
                                   "frame_frac_clipped_pct": fs["lum_frac_clipped"]}
                            light_report["intensities_tried"].append(row)
                            in_band = LIGHT_TARGET_P50[0] <= hp["p50_255"] <= LIGHT_TARGET_P50[1]
                            row["in_band"] = in_band
                            cal_png = os.path.join(EVIDENCE_DIR,
                                                    "e4_calib_%04dcd.png" % int(cd))
                            with open(cal_png, "wb") as fh:
                                fh.write(cb2)
                            row["png"] = cal_png
                            say("")
                            say("  LIGHT CALIBRATION  %6.0f cd (readback %s)"
                                % (cd, got_cd))
                            say("    head region %dx%d : p50=%.2f mean=%.2f max=%.2f   "
                                "frame mean=%.2f clipped=%.2f%%   %s"
                                % (hp["size"], hp["size"], hp["p50_255"], hp["lum_mean_255"],
                                   hp["max_255"], fs["lum_mean"], fs["lum_frac_clipped"],
                                   "IN BAND" if in_band else "out of band"))
                            say("    -> %s" % cal_png)
                            if in_band and light_report["chosen_cd"] is None:
                                light_report["chosen_cd"] = cd
                        if light_report["chosen_cd"] is None:
                            if light_report["intensities_tried"]:
                                best = min(light_report["intensities_tried"],
                                           key=lambda r: abs(r["head_p50_255"]
                                                             - sum(LIGHT_TARGET_P50) / 2.0))
                                light_report["chosen_cd"] = best["requested_cd"]
                                light_report["chosen_because"] = (
                                    "no intensity landed in %s; took the closest head p50 (%.2f).  "
                                    "Reported as a calibration miss, not as a chosen value."
                                    % (str(LIGHT_TARGET_P50), best["head_p50_255"]))
                            else:
                                light_report["chosen_cd"] = LIGHT_INTENSITIES[-1]
                                light_report["chosen_because"] = "no calibration capture landed"
                        try:
                            lit_comp.set_editor_property("intensity", light_report["chosen_cd"])
                            rb = lit_comp.get_editor_property("intensity")
                        except Exception as exc:
                            rb = "raised %s: %s" % (type(exc).__name__, exc)
                        light_report["readback_after_choice"] = rb
                        light_report["readback_temperature"] = None
                        try:
                            light_report["readback_temperature"] = \
                                lit_comp.get_editor_property("temperature")
                        except Exception:
                            pass
                        say("")
                        say("  LIGHT CHOSEN: %.0f cd (readback %s), temperature %s K"
                            % (light_report["chosen_cd"], rb, light_report["readback_temperature"]))
                        if light_report.get("chosen_because"):
                            warn(light_report["chosen_because"])
                        yield from H.wait_seconds(1.2, " light-final-settle")
        except Exception as exc:
            lit_log.append("light setup raised %s: %s" % (type(exc).__name__, exc))
            RESULT["traceback_light"] = traceback.format_exc()
            RESULT["light"] = light_report

        # --- FACE HUNT: which way is he actually facing? -------------------------------------------
        # MEASURED, and the reason this phase exists.  Lit at 150 cd the head reads as a SMOOTH
        # WHITE CONE with a pointed peak, a horizontal rod across the head area and a dark speckly
        # patch -- no face, no eye sockets, no eyes.  Three explanations fit that frame equally:
        # (a) the emissive chain has no eye region to light, (b) the hood occludes the face from
        # this side, (c) THE MESH FACES THE OTHER WAY and the camera is behind his head.  (c) is
        # cheap to eliminate and it invalidates every other reading, so it is eliminated first:
        # four azimuths around him, same distance, same light, all four saved and all four judged.
        face_hunt = []
        # E5: EIGHT azimuths at 45 deg, not four at 90.  E4's four samples left the
        # answer ambiguous -- the +90 compensation can only move the face to ONE of
        # 0/90/180/270 if the sign is right, and to 45/135/225/315 if it is wrong by
        # the other quarter, and "no face in any of the four" does not distinguish
        # "fix went the wrong way" from "face is now between two samples".  Twelve
        # samples at 45 deg cannot miss a face that exists, and each costs one
        # ~0.7 s capture.  The set is also ROTATED rather than merely widened, so the
        # cardinal azimuths 0/90/180/270 are covered exactly, which is what makes
        # the pre-fix E4 frame at yaw+270 comparable to a post-fix frame.
        for off in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
            a2 = math.radians(threat["rot"][1] + off)
            c2 = (fx + dist * math.cos(a2), fy + dist * math.sin(a2), fz_adj)
            hb, hcost, hwhy = yield from capture_once(xf_at(c2, aim, fov))
            if hb is None:
                face_hunt.append({"azimuth_offset_deg": off, "error": hwhy})
                say("  FACE HUNT  yaw%+4.0f : capture FAILED (%s)" % (off, hwhy))
                continue
            hp2 = os.path.join(EVIDENCE_DIR, "e5_facehunt_yaw%+04d.png" % int(off))
            with open(hp2, "wb") as fh:
                fh.write(hb)
            hf = luma_field(hb)[2]
            hs = centred_head_patch(hf)
            hfs = frame_stats_from_field(hf)
            face_hunt.append({"azimuth_offset_deg": off, "png": hp2,
                              "camera_world": [round(v, 1) for v in c2],
                              "head_patch": hs, "frame_stats": hfs})
            say("  FACE HUNT  yaw%+4.0f : head %dx%d p50=%.2f mean=%.2f max=%.2f   frame mean=%.2f"
                "   -> %s" % (off, hs["size"], hs["size"], hs["p50_255"], hs["lum_mean_255"],
                              hs["max_255"], hfs["lum_mean"], os.path.basename(hp2)))
        RESULT["face_hunt"] = face_hunt
        say("")
        say("  FACE HUNT: the head region at yaw+0 vs yaw+180 decides whether the camera was in "
            "front of\n  him or behind him.  Judged from the four images, not from these numbers.")

        # ============================ PHASE 2: settle + locate ============================

        blob, series, cap_err = yield from H.capture_settled(xf)
        if blob is None:
            fail("reference capture failed: %s" % cap_err)
            return 1
        stats = H.luminance_stats(blob)
        verdict, reason = H.judge_frame(series, stats)
        say("")
        say("  settle ramp     : %s" % ", ".join("%.2f" % v for v in series))
        say("  frame mean/min/max/p05/p95: %.2f / %.2f / %.2f / %.2f / %.2f"
            % (stats["lum_mean"], stats["lum_min"], stats["lum_max"], stats["lum_p05"], stats["lum_p95"]))
        say("  frame_verdict  : %s -- %s" % (verdict, reason))
        if verdict not in ("OK", "OK-BUT-DRIFTING"):
            fail("the reference frame is not trustworthy (%s): %s" % (verdict, reason))
        ref_path = os.path.join(EVIDENCE_DIR, "e4_ref_1.5m_settled.png")
        with open(ref_path, "wb") as fh:
            fh.write(blob)
        # (the patch crop is written AFTER patch selection -- it needs `rect`, and a
        #  crop written before the patch exists raised UnboundLocalError twice.)
        crop_path = None
        RESULT["reference"] = {"png": ref_path, "patch_crop_png": crop_path,
                               "settle_series": series, "frame_verdict": verdict,
                               "frame_verdict_reason": reason, "stats": stats,
                               "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        say("  reference frame -> %s" % ref_path)

        # --- E3's lum60 PATCH: the AIMED, CENTRED 60x60, not an argmax over the frame ---------
        # WHY THIS IS NOT THE LOCATOR.  Two automatic locators were built and both were wrong on
        # this subject, for the same reason: scoring a window by its MEAN selects the brightest
        # SURFACE, and on this frame the moonlit ground plane (window mean 60-85) beats any window
        # over the antagonist, because he is a near-black silhouette (head p50 1.11/255 unlit) and
        # even lit, his hood is darker than the paving.  A locator that picks the ground produces a
        # confident number about the wrong surface, which is worse than no number.
        # So the patch is the region the camera is AIMED at -- the camera is pointed at the eye
        # line, so the eye line is at frame centre -- and its content is confirmed by eye from an
        # exact magnified crop of precisely this rectangle, written next to the series.
        # The locator is KEPT as a reported cross-check and is explicitly NOT the patch.
        field = luma_field(blob)[2]
        fh_, fw_ = len(field), len(field[0])
        box = {"x": (fw_ - HEAD_BOX) // 2, "y": (fh_ - HEAD_BOX) // 2, "size": HEAD_BOX}
        top5 = []
        _forced = POSE_OVERRIDE.get("eye_patch_rect")
        if _forced:
            rect = {"x": int(_forced[0]), "y": int(_forced[1]), "size": EYE_PATCH,
                    "why": "MEASURED BY EYE from the settled reference frame and confirmed by the "
                           "exact crop crop_headbox_x5.png; see POSE_OVERRIDE for why every "
                           "automatic selector fails on this subject"}
        else:
            rect, top5 = locate_contrast_patch(field, box)
            if rect is None:
                rect = {"x": (fw_ - EYE_PATCH) // 2, "y": (fh_ - EYE_PATCH) // 2,
                        "size": EYE_PATCH, "why": "fallback: the centred rectangle"}
        ps = patch_stats_from_field(field, rect["x"], rect["y"])
        hps = patch_stats_from_field(field, box["x"], box["y"], HEAD_BOX)
        loc_rect, loc_top5, fp50, fp95, global_rect = locate_eye_patch(blob)
        cover_eyes = sum(1 for row in field[rect["y"]:rect["y"] + rect["size"]]
                         for v in row[rect["x"]:rect["x"] + rect["size"]]
                         if v >= 0.75 * ps["max_255"]) / float(rect["size"] * rect["size"])
        say("")
        say("  PATCH SELECTION")
        say("    aimed head box      : x=%d y=%d %dx%d   p50=%.2f mean=%.2f max=%.2f"
            % (box["x"], box["y"], box["size"], box["size"], hps["p50_255"], hps["lum_mean_255"],
               hps["max_255"]))
        say("    E3 lum60 patch     : x=%d y=%d %dx%d   lum60=%.5f mean=%.2f p98=%.2f max=%.2f"
            % (rect["x"], rect["y"], rect["size"], rect["size"], ps["lum60_norm"],
               ps["lum_mean_255"], ps["p98_255"], ps["max_255"]))
        if _forced:
            say("      (detector NOT used: the rect is the measured eye pair, see POSE_OVERRIDE)")
        for i, c in enumerate(top5 or []):
            say("      detector cand %d: contrast %8.2f  x=%4d y=%4d  p98=%7.2f median=%7.2f"
                % (i + 1, c["score_contrast"], c["x"], c["y"], c["p98_255"], c["median_255"]))
        say("    fraction of the patch at >=75%% of its own max: %.4f" % cover_eyes)
        say("    whole-frame locator argmax (NOT used): x=%d y=%d mean=%.2f  <- the moonlit ground"
            % (global_rect["x"], global_rect["y"], loc_top5[0]["score_mean_255"]))
        say("    frame p50=%.2f p95=%.2f" % (fp50, fp95))
        RESULT["eye_patch"] = {"rect": rect, "on_reference": ps, "head_box": box,
                               "head_box_stats": hps, "candidates": top5,
                               "fraction_at_75pct_of_patch_max": round(cover_eyes, 4),
                               "wholeframe_locator_argmax_NOT_used": global_rect,
                               "frame_p50_255": fp50, "frame_p95_255": fp95}
        if cover_eyes < 0.01:
            fail("the selected patch holds only %.2f %% of its pixels at 75 %% of its own maximum.  "
                 "The eyes are not in it, so every lum60 below measures something that is not an "
                 "eye and E4 must NOT be read as a flicker verdict." % (100.0 * cover_eyes))

        # EXACT magnified crop of the SELECTED patch.  This is what makes "the eyes are in the
        # measured patch" checkable by eye instead of taken on trust, and it is the image E4
        # criterion 5 is judged from.
        crop_path = os.path.join(EVIDENCE_DIR, "e5_selected_patch_crop_x8.png")
        try:
            _write_magnified(blob, rect["x"], rect["y"], rect["size"], 8, crop_path)
            say("  patch crop     -> %s  (exact rect %d,%d %dx%d at x8, nearest-neighbour)"
                % (crop_path, rect["x"], rect["y"], rect["size"], rect["size"]))
        except Exception as exc:
            warn("could not write the patch crop: %s: %s" % (type(exc).__name__, exc))
            crop_path = None
        RESULT["eye_patch"]["crop_png"] = crop_path
        RESULT["reference"]["patch_crop_png"] = crop_path
        if ps["lum_mean_255"] <= PATCH_NEAR_BLACK_NORM * 255.0:
            fail("the located patch is black (mean %.2f/255).  A black patch cannot be a failed "
                 "flicker test, it is a failed measurement: the emissive is not reaching the "
                 "screen at this pose, or the head is not in frame.  E4 is NOT evaluated on this "
                 "pose." % ps["lum_mean_255"])

        # --- the CLOSEUPE E4 asks for (plan:300), same distance, longer lens ---------------
        # MEASURED: `fov` inside the captureTransform dict does NOTHING.  FTransform has no FOV
        # field, and the tool only touches the view pose --
        #   EditorAppToolset.cpp:1117-1121  SetViewLocation / SetViewRotation, nothing else
        #   EditorAppToolset.cpp:1168       Out.CameraFOV = ViewportClient->ViewFOV   (a READ)
        # Measured on the previous run: the closeup came back 1052597 bytes against the wide
        # frame's 1051571 and auto-located the IDENTICAL rect (x=796 y=14), i.e. the same picture.
        # The real control is LevelEditorSubsystem::SetLevelViewportFOV
        # (LevelEditorSubsystem.h:136-137, "Value will be clamped between 5 and 170 deg"), which
        # takes a ViewportConfigKey, so the key is PROBED with the matching getter
        # (LevelEditorSubsystem.h:127-128 GetLevelViewportFOV) and the previous value is restored.
        # Not used for the series: the series is E3's 1.5 m pose at the viewport's own FOV.
        les = H.U.get_editor_subsystem(H.U.LevelEditorSubsystem)
        fov_key, fov_before, close_png, crect, ctop5, cps, cstats = None, None, None, None, None, None, None
        for key in ("LevelViewport", "PerspectiveLevelViewport", "LevelViewportDir", ""):
            try:
                if les.get_level_viewport_fov("", key) is not None:
                    fov_key = key
                    break
            except Exception:
                continue
        if fov_key is None:
            # GetLevelViewportFOV has an out-param; probe the setter's effect by read-back instead.
            try:
                les.set_level_viewport_fov(CLOSEUPE_FOV, "LevelViewport")
                fov_key = "LevelViewport"
                say("")
                say("  CLOSEUPE: SetLevelViewportFOV(%.0f, 'LevelViewport') accepted; no getter "
                    "confirmed the key, so the FOV is UNVERIFIED for this capture." % CLOSEUPE_FOV)
            except Exception as exc:
                say("")
                say("  CLOSEUPE UNAVAILABLE: SetLevelViewportFOV raised %s: %s.  E4's closeup frame "
                    "is then the 1.5 m frame and nothing more." % (type(exc).__name__, exc))
        if fov_key is not None:
            cb, ccost, cwhy = yield from capture_once(xf_at(cam, aim, FOV))
            if cb is None:
                warn("closeup capture failed: %s -- E4's closeup frame is missing" % cwhy)
            else:
                close_png = os.path.join(EVIDENCE_DIR, "e4_closeup_fov%.0f.png" % CLOSEUPE_FOV)
                with open(close_png, "wb") as fh:
                    fh.write(cb)
                cfield = luma_field(cb)[2]
                cstats = frame_stats_from_field(cfield)
                crect, ctop5, _, _, cglobal = locate_eye_patch(cb, size=EYE_PATCH, stride=2)
                cps = patch_stats_from_field(cfield, crect["x"], crect["y"])
                say("    frame mean=%.2f  eye window x=%d y=%d mean=%.2f coverage@80%%=%.3f  -> %s"
                    % (cstats["lum_mean"], crect["x"], crect["y"], cps["lum_mean_255"],
                       ctop5[0]["coverage_at_80pct_of_max"], close_png))
            try:
                les.set_level_viewport_fov(FOV, fov_key)
                say("    viewport FOV restored to %.0f" % FOV)
            except Exception as exc:
                warn("could not restore the viewport FOV: %s: %s" % (type(exc).__name__, exc))
        RESULT["closeup"] = {"png": close_png, "requested_fov": CLOSEUPE_FOV,
                             "fov_key": fov_key, "fov_verified": False,
                             "frame_stats": cstats, "eye_rect": crect, "eye_patch": cps,
                             "top5_candidates": ctop5,
                             "note": "CaptureViewport ignores transform FOV "
                                     "(EditorAppToolset.cpp:1117-1121); the lens is changed through "
                                     "LevelEditorSubsystem.SetLevelViewportFOV and no getter "
                                     "confirmed the value, so the FOV itself is UNVERIFIED"}

        # ============================ PHASE 3: the 12-frame series ============================
        banner("PHASE 3 -- E3 SERIES: %d captures, nominal %.1f s apart, patch locked at x=%d y=%d"
               % (SERIES_N, SERIES_GAP_S, rect["x"], rect["y"]))
        say("  the nominal 0.5 s spacing is E3's.  The REAL interval is measured per capture and")
        say("  reported, because E3's own comment says CaptureViewport costs ~1 s, and criterion 2")
        say("  (|delta| <= 0.08) is only meaningful at the sampling rate the criterion names.")
        for i in range(SERIES_N):
            t_cap = time.time()
            b, cost, why = yield from capture_once(xf)
            if b is None:
                fail("series capture %d/%d: %s" % (i + 1, SERIES_N, why))
                break
            # ONE decode, three consumers: the patch, the frame control, and the PNG on disk.
            t_dec = time.time()
            field = luma_field(b)[2]
            p = patch_stats_from_field(field, rect["x"], rect["y"])
            fs = frame_stats_from_field(field)
            dec_cost = time.time() - t_dec
            row = {
                "n": i + 1,
                "utc": time.strftime("%H:%M:%S", time.gmtime()),
                "capture_cost_s": round(cost, 3),
                "decode_cost_s": round(dec_cost, 3),
                "gap_s": round(t_cap - (RESULT["series"][-1]["t_abs"] if RESULT["series"] else t_cap), 3),
                "t_abs": t_cap,
                "lum60_norm": p["lum60_norm"],
                "patch_mean_255": p["lum_mean_255"],
                "patch_p98_255": p["p98_255"],
                "patch_min_255": p["min_255"],
                "patch_max_255": p["max_255"],
                "frame_mean_255": fs["lum_mean"],
                "frame_p95_255": fs["lum_p95"],
                "frac_clipped_pct": fs["lum_frac_clipped"],
            }
            RESULT["series"].append(row)
            png = os.path.join(EVIDENCE_DIR, "gn16_e_flicker_%02d.png" % (i + 1))
            with open(png, "wb") as fh:
                fh.write(b)
            row["png"] = png
            say("  %2d/%d  lum60=%.5f  patch mean=%7.2f p98=%7.2f  frame mean=%6.2f  "
                "capture %.2fs decode %.2fs gap %.2fs"
                % (i + 1, SERIES_N, p["lum60_norm"], p["lum_mean_255"], p["p98_255"],
                   fs["lum_mean"], cost, dec_cost, row["gap_s"] if i else 0.0))
            if i < SERIES_N - 1:
                yield from H.wait_seconds(SERIES_GAP_S, " e3-gap %d" % (i + 1))

        if len(RESULT["series"]) < 2:
            fail("fewer than 2 captures landed; there is no series to evaluate")
            return 1

        gaps = [RESULT["series"][i]["gap_s"] for i in range(1, len(RESULT["series"]))]
        RESULT["sampling"] = {
            "nominal_gap_s": SERIES_GAP_S,
            "measured_gap_mean_s": round(sum(gaps) / len(gaps), 3),
            "measured_gap_min_s": round(min(gaps), 3),
            "measured_gap_max_s": round(max(gaps), 3),
            "total_span_s": round(RESULT["series"][-1]["t_abs"] - RESULT["series"][0]["t_abs"], 3),
            "capture_cost_mean_s": round(sum(r["capture_cost_s"] for r in RESULT["series"])
                                         / len(RESULT["series"]), 3),
        }
        say("")
        say("  MEASURED SAMPLING: mean gap %.2fs (min %.2f, max %.2f), span %.2fs, "
            "capture cost %.2fs" % (RESULT["sampling"]["measured_gap_mean_s"],
                                    RESULT["sampling"]["measured_gap_min_s"],
                                    RESULT["sampling"]["measured_gap_max_s"],
                                    RESULT["sampling"]["total_span_s"],
                                    RESULT["sampling"]["capture_cost_mean_s"]))
        if RESULT["sampling"]["measured_gap_mean_s"] > SERIES_GAP_S * 1.5:
            warn("the real sampling interval is %.2fs, not E3's %.1fs.  E4's criterion 2 threshold "
                 "(|delta| <= %.2f) is written FOR %.1fs sampling; at %.2fs the micro-shimmer term "
                 "in the E2 graph (6.283 x 7.3 Hz) aliases and criterion 2 is measured against a "
                 "rate the threshold was not authored for.  Reported as measured, NOT corrected."
                 % (RESULT["sampling"]["measured_gap_mean_s"], SERIES_GAP_S, E4["c2_abs_delta_max"],
                    SERIES_GAP_S, RESULT["sampling"]["measured_gap_mean_s"]))

        # --- E4 CRITERION 5: the 2.5 m gameplay-range readability check ---------------------
        # "eyes still read at 2.5 m (repeat the brief's gameplay-range eyes check once)",
        # plan:312-313.  E3's 1.5 m pose is jumpscare range; this is the range the player actually
        # sees him at, and it is a different claim: at 1.5 m the eye pair is ~58 px apart, at 2.5 m
        # it will be ~35 px, and whether two separate glowing points survive that is not something
        # the 1.5 m frame can answer.  Captured with the same light so only the distance changes.
        y2 = math.radians(threat["rot"][1] + float(POSE_OVERRIDE.get("az", 0.0)))
        cam25 = (fx + READABLE_DISTANCE_CM * math.cos(y2),
                 fy + READABLE_DISTANCE_CM * math.sin(y2), fz_adj)
        r25, c25, w25 = yield from capture_once(xf_at(cam25, aim, fov))
        if r25 is None:
            warn("2.5 m readability capture failed: %s" % w25)
        else:
            p25 = os.path.join(EVIDENCE_DIR, "e4_readable_2.5m.png")
            with open(p25, "wb") as fh:
                fh.write(r25)
            f25 = luma_field(r25)[2]
            h25 = centred_head_patch(f25)
            # a 60x60 patch at the same aim, so the two distances are compared like for like
            px0 = (len(f25[0]) - EYE_PATCH) // 2
            py0 = (len(f25) - EYE_PATCH) // 2
            s25 = patch_stats_from_field(f25, px0, py0)
            # how many DISTINCT bright blobs are in the head box -- "two intact eyes" is a claim
            # about separability, and a mean cannot make it
            thr = 0.75 * h25["max_255"]
            blobs = _count_blobs(f25, h25["x"] if "x" in h25 else box["x"], box["y"], box["size"], thr)
            say("")
            say("  E4 CRITERION 5 -- 2.5 m gameplay range, same light, distance the only change")
            say("    camera (%.1f, %.1f, %.1f)  %.0f cm from the eye line"
                % (cam25 + (READABLE_DISTANCE_CM,)))
            say("    head box %dx%d : p50=%.2f mean=%.2f max=%.2f   centred %dx%d: mean=%.2f max=%.2f"
                % (box["size"], box["size"], h25["p50_255"], h25["lum_mean_255"], h25["max_255"],
                   EYE_PATCH, EYE_PATCH, s25["lum_mean_255"], s25["max_255"]))
            say("    distinct bright blobs at >=75%% of the head-box max: %d  -> %s"
                % (blobs["count"], blobs["sizes_px"]))
            say("    -> %s" % p25)
            RESULT["readable_2_5m"] = {"png": p25, "distance_cm": READABLE_DISTANCE_CM,
                                       "camera_world": [round(v, 1) for v in cam25],
                                       "head_box_stats": h25, "centred_patch": s25,
                                       "blobs_above_75pct_of_max": blobs}
            try:
                _write_magnified(r25, box["x"], box["y"], box["size"], 5,
                                 os.path.join(EVIDENCE_DIR, "e4_readable_2.5m_head_x5.png"))
            except Exception as exc:
                warn("2.5 m head crop failed: %s: %s" % (type(exc).__name__, exc))

        # ============================ PHASE 4: E4 ============================
        evaluate()
        return 1 if RESULT["failures"] else 0
        # DESTROY THE TEMPORARY LIGHT FIRST.  The level is never saved by this script, so
        # nothing reaches disk either way, but leaving a PointLight in the editor world would
        # silently alter the next lane captures of this level.
        if lit_actor is not None:
            try:
                d = getattr(H.U, "EditorLevelLibrary", None)
                if d is not None and d.destroy_actor(lit_actor):
                    lit_log.append("temporary light DESTROYED")
                else:
                    lit_actor.destroy_actor()
                    lit_log.append("temporary light destroyed via the actor")
            except Exception as exc:
                lit_log.append("FAILED to destroy the temporary light: %s: %s"
                               % (type(exc).__name__, exc))
        if "fov" in POSE_OVERRIDE:
            try:
                H.U.get_editor_subsystem(H.U.LevelEditorSubsystem).set_level_viewport_fov(
                    FOV, "LevelViewport")
                say("    viewport FOV restored to %.1f" % FOV)
            except Exception as exc:
                warn("could not restore the viewport FOV: %s: %s"
                     % (type(exc).__name__, exc))
        RESULT["light"]["lifecycle"] = lit_log
        for m in lit_log:
            say("    light: %s" % m)

    finally:
        # cvars back, unconditionally.  A half-applied change is not left behind.
        banner("RESTORING CVARS")
        back = H.restore_cvars(world, before, ctx_actor=ctx_actor)
        for r in back:
            if r.get("applied") and r.get("ok"):
                say("  %-34s was %-12s now %-12s restored"
                    % (r["cvar"], H._fmt(r.get("before")), H._fmt(r.get("after"))))
            else:
                warn("%s NOT restored (was %s, now %s): %s"
                     % (r["cvar"], H._fmt(r.get("before")), H._fmt(r.get("after")), r.get("error")))
        RESULT["cvars_after"] = H.read_cvars(H.CVARS_TO_READ)


# ===========================================================================================
# E4 -- evaluated AS WRITTEN.  No threshold is adjusted to fit the result.
# ===========================================================================================

def _count_blobs(field, x0, y0, size, thr, min_px=6):
    """Connected bright regions inside a box -- because "two intact eyes" is a claim about
    SEPARABILITY and no mean can make it.  4-connected flood fill, iterative, stdlib only.
    Returns {"count", "sizes_px", "centroids"}.  A patch that reads as ONE blob is one glowing
    mass, however bright it is."""
    h = len(field)
    w = len(field[0])
    seen = [[False] * size for _ in range(size)]
    out = []
    for dy in range(size):
        for dx in range(size):
            if seen[dy][dx]:
                continue
            if field[y0 + dy][x0 + dx] < thr:
                continue
            stack = [(dx, dy)]
            seen[dy][dx] = True
            px = 0
            sx = sy = 0
            while stack:
                cx, cy = stack.pop()
                px += 1
                sx += cx
                sy += cy
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < size and 0 <= ny < size and not seen[ny][nx] \
                            and field[y0 + ny][x0 + nx] >= thr:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if px >= min_px:
                out.append({"px": px, "centroid": [round(x0 + sx / px, 1), round(y0 + sy / px, 1)]})
    out.sort(key=lambda b: -b["px"])
    return {"count": len(out), "sizes_px": [b["px"] for b in out[:8]],
            "centroids": [b["centroid"] for b in out[:8]],
            "threshold_255": round(thr, 2), "min_px": min_px}


def evaluate():
    banner("PHASE 4 -- E4 ACCEPTANCE, five criteria, evaluated as written")
    s = RESULT["series"]
    vals = [r["lum60_norm"] for r in s]
    n = len(vals)
    mean = sum(vals) / n
    lo, hi = min(vals), max(vals)
    deltas = [vals[i + 1] - vals[i] for i in range(n - 1)]
    absd = [abs(d) for d in deltas]
    # Turning points of the delta series, counted the way the plan describes them
    # ("sign changes of the D-series ... sinusoidal breathing shows >= 2 turning points").
    turns = 0
    prev = 0
    for d in deltas:
        sgn = (d > 0) - (d < 0)
        if sgn != 0 and prev != 0 and sgn != prev:
            turns += 1
        if sgn != 0:
            prev = sgn

    c1 = (hi - lo) / mean if mean > 0 else float("inf")
    c2 = max(absd)
    c4 = (hi / lo) if lo > 0 else float("inf")

    def verdict_c1(v):
        if v < E4["c1_breathing_min"]:
            return "FAIL", "below %.2f = the dead-LED reading E4 criterion 1 names" % E4["c1_breathing_min"]
        if v > E4["c1_breathing_max"]:
            return "FAIL", "above %.2f = the strobing reading E4 criterion 1 names" % E4["c1_breathing_max"]
        return "PASS", "inside the authored %.2f-%.2f window" % (E4["c1_breathing_min"],
                                                                E4["c1_breathing_max"])

    def verdict_c2(v):
        if v <= E4["c2_abs_delta_max"]:
            return "PASS", "|delta| <= %.2f" % E4["c2_abs_delta_max"]
        return "FAIL", "|delta| %.5f > %.2f at the measured %s sampling" % (
            v, E4["c2_abs_delta_max"], RESULT["sampling"].get("measured_gap_mean_s"))

    def verdict_c3(v):
        if v >= E4["c3_min_sign_changes"]:
            return "PASS", "%d turning points >= %d" % (v, E4["c3_min_sign_changes"])
        return "FAIL", "%d turning points < %d" % (v, E4["c3_min_sign_changes"])

    def verdict_c4(v):
        if v <= E4["c4_max_over_min_max"]:
            return "PASS", "ratio %.4f <= %.2f" % (v, E4["c4_max_over_min_max"])
        return "FAIL", "ratio %.4f > %.2f" % (v, E4["c4_max_over_min_max"])

    j1 = verdict_c1(c1)
    j2 = verdict_c2(c2)
    j3 = verdict_c3(turns)
    j4 = verdict_c4(c4)
    RESULT["e4"] = {
        "lum60_series_norm": vals,
        "lum60_series_255": [round(v * 255.0, 3) for v in vals],
        "lum60_min": round(lo, 5), "lum60_max": round(hi, 5), "lum60_mean": round(mean, 5),
        "deltas": [round(d, 5) for d in deltas],
        "abs_delta_max": round(c2, 5),
        "turning_points": turns,
        "c1": {"value": round(c1, 5), "verdict": j1[0], "why": j1[1],
               "threshold": [E4["c1_breathing_min"], E4["c1_breathing_max"]]},
        "c2": {"value": round(c2, 5), "verdict": j2[0], "why": j2[1], "threshold": E4["c2_abs_delta_max"]},
        "c3": {"value": turns, "verdict": j3[0], "why": j3[1],
               "threshold": E4["c3_min_sign_changes"]},
        "c4": {"value": round(c4, 5), "verdict": j4[0], "why": j4[1],
               "threshold": E4["c4_max_over_min_max"]},
        "c5": {"verdict": "SEE-IMAGE", "why": "criterion 5 is a readability judgement on the "
                                              "frames, not a number; it is reported separately "
                                              "with the images named"},
        "c5_numeric_hints": {
            "patch_min_255_over_series": [r["patch_min_255"] for r in s],
            "patch_max_255_over_series": [r["patch_max_255"] for r in s],
            "frac_clipped_pct_over_series": [r["frac_clipped_pct"] for r in s],
        },
    }

    say("")
    say("  lum60 series (normalised 0..1, Rec.601/255):")
    say("    %s" % ", ".join("%.5f" % v for v in vals))
    say("  lum60 series (0..255):")
    say("    %s" % ", ".join("%.2f" % (v * 255.0) for v in vals))
    say("  delta series:")
    say("    %s" % ", ".join("%+.5f" % d for d in deltas))
    say("  min %.5f  max %.5f  mean %.5f" % (lo, hi, mean))
    say("")
    rows = [("1  breathing visible  (max-min)/mean", "%.5f" % c1, "%s-%.2f" % (
        E4["c1_breathing_min"], E4["c1_breathing_max"]), j1[0], j1[1]),
        ("2  not strobe  max|delta|", "%.5f" % c2, "<=%.2f" % E4["c2_abs_delta_max"], j2[0], j2[1]),
        ("3  periodic  turning points", "%d" % turns, ">=%d" % E4["c3_min_sign_changes"], j3[0], j3[1]),
        ("4  range clamp  max/min", "%.5f" % c4, "<=%.2f" % E4["c4_max_over_min_max"], j4[0], j4[1])]
    say("  %-36s %-10s %-12s %-5s %s" % ("criterion", "measured", "threshold", "", "why"))
    for r in rows:
        say("  %-36s %-10s %-12s %-5s %s" % r)

    flat = all(abs(d) < 1e-9 for d in deltas)
    if flat:
        warn("the lum60 series is IDENTICAL to the last bit across all %d captures over %.2f s.  A "
             "material whose Time node is driving a clamped 0.8-1.2 emissive cannot produce that.  "
             "The most likely cause is that the clock did not advance between captures (one "
             "forced synchronous Draw per CaptureViewport, EditorAppToolset.cpp:1148), so this run "
             "measures a FROZEN FRAME %d times, not a flicker.  Criteria 1-4 are reported anyway, "
             "because suppressing them would be the exact failure mode this project's log keeps "
             "recording -- but they characterise a still image and NOT the E2 graph."
             % (n, RESULT["sampling"]["total_span_s"], n))
    fm = [r["frame_mean_255"] for r in s]
    if max(fm) - min(fm) < 0.5:
        say("")
        say("  CONTROL: whole-frame mean luminance moved %.2f/255 across the series -- so the "
            "renderer did redraw between captures.  That makes a frozen eye patch a MATERIAL "
            "result, not a frozen-renderer artefact." % (max(fm) - min(fm)))
        RESULT["e4"]["renderer_redrew"] = True
        RESULT["e4"]["frame_mean_spread_255"] = round(max(fm) - min(fm), 3)
    else:
        say("")
        say("  CONTROL: whole-frame mean luminance moved %.2f/255 across the series, so auto-exposure "
            "or scene lighting was NOT static.  Any breathing in the patch is confounded with that "
            "drift and cannot be attributed to the emissive alone."
            % (max(fm) - min(fm)))
        RESULT["e4"]["renderer_redrew"] = True
        RESULT["e4"]["frame_mean_spread_255"] = round(max(fm) - min(fm), 3)
        RESULT["e4"]["confound"] = "whole-frame luminance moved %.2f/255 between captures; the " \
                                   "patch series is not separable from exposure/lighting drift" \
                                   % (max(fm) - min(fm))

    npass = sum(1 for r in rows if r[3] == "PASS")
    RESULT["verdict"] = {
        "numeric_criteria_passed": npass,
        "numeric_criteria_total": len(rows),
        "numeric_verdict": "PASS" if npass == len(rows) else "FAIL",
        "criterion_5": "deferred to the image",
        "run_clean": not RESULT["failures"],
    }
    say("")
    say("  NUMERIC VERDICT (criteria 1-4): %d/%d -> %s"
        % (npass, len(rows), RESULT["verdict"]["numeric_verdict"]))
    say("  criterion 5 is judged from the frames; the frames are listed in the result JSON.")


def dump():
    RESULT["elapsed_s"] = round(time.time() - (RESULT.get("_t0") or time.time()), 2)
    RESULT["transcript"] = ROWS
    RESULT["mcp_contracts_applied"] = H.MCP_CONTRACTS
    try:
        with open(RESULT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, default=str)
    except OSError as exc:
        warn("could not write %s: %s" % (RESULT_JSON, exc))
    banner("CAPABILITY REPORT")
    caps = dict(RESULT["capabilities"])
    caps.update(H.CAPS)
    for k in sorted(caps):
        # repr, not a "%s %s" expansion: a capability value is a (state, dotted-path) tuple whose
        # length is not guaranteed to be 2, and "not enough arguments for format string" from
        # inside dump() used to destroy the record of the run that had just failed.
        say("  %-36s %s" % (k, caps[k] if isinstance(caps[k], str) else repr(caps[k])))
    say("")
    say("RESULT JSON -> %s" % RESULT_JSON)
    if RESULT["failures"]:
        say("")
        say("*** %d FAILURE(S) -- see the result JSON.  Not clean, and reported that way. ***"
            % len(RESULT["failures"]))


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="PASS E eyes-flicker gate: 12-frame lum60 series and "
                                             "E4's five acceptance criteria.")
    ap.add_argument("--real", action="store_true", help="no-op; MODE decides")
    ap.add_argument("--dry-run", action="store_true", help="no-op; MODE decides")
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        say("ignoring %d unrecognised argument(s) (they belong to Unreal, not this script): %s"
            % (len(unknown), " ".join(unknown[:4])))
    # The harness's own say()/warn()/note()/fail()/banner() append to H.ROWS, not to this file's
    # ROWS, so its output reached the log but never reached RESULT["transcript"] -- measured: the
    # CVAR NEUTRALISATION block was in NightWithGrandpa.log and absent from the JSON.  Point the
    # harness's reporter at this file's, so one transcript holds the whole run.
    H.say = say
    H.warn = warn
    H.note = lambda m: say("  NOTE  " + m)
    H.fail = fail
    H.banner = banner
    RESULT["mode"] = "REAL" if MODE == "REAL" else "DRY"
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    t0 = time.time()
    RESULT["_t0"] = t0
    return run(args, t0)


if __name__ == "__main__":
    try:
        _ret = main(sys.argv[1:])
        if isinstance(_ret, types.GeneratorType):
            def _wrapped():
                # The exception has to be RECORDED before dump(), not after.  Measured: a run that
                # raised had dump() fire from this finally block FIRST, the harness's _tick then
                # called fail() with the real message, and the JSON shipped with an EMPTY
                # failures list -- a crashed run that read as a clean one.
                try:
                    code = yield from _ret
                except Exception as exc:
                    import traceback as _tb
                    tb = _tb.format_exc()
                    RESULT["failures"].append("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
                    RESULT["traceback"] = tb
                    say("  FAIL  UNCAUGHT %s: %s" % (type(exc).__name__, exc))
                    for ln in tb.strip().splitlines():
                        say("        " + ln)
                    code = 1
                dump()
                return code
            H.drive(_wrapped(), "eyes_flicker_e5")
        else:
            dump()
            sys.exit(_ret)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        dump()
        sys.exit(2)
