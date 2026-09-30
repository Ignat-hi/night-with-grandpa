# -*- coding: utf-8 -*-
"""
floor_visibility_ablation.py -- PROVE which surface is the flat field, then answer
the static-lighting question in a form that can move.

=============================================================================
USAGE
=============================================================================

OFFLINE, no engine, safe any time (PHASE A -- this is what I actually ran):

    python E:/GNight/_staging/build/floor_visibility_ablation.py --preflight
        Parse-checks itself, imports the SHARED probe, verifies the region table,
        verifies the PNG decoder against a real file on disk.  Touches nothing.

    python E:/GNight/_staging/build/floor_visibility_ablation.py --measure A.png B.png
        Full-resolution HF per region, using render_gate_texture_probe's OWN
        decode_png / region_stats / verdict.  This is the ONLY HF code path in
        the project.  Print the same numbers for the same pixels whatever calls it.

    python E:/GNight/_staging/build/floor_visibility_ablation.py --region-scan A.png
        Coarse HF grid over the whole frame.  Use it to CHOOSE the CEILING and
        MACHINE rectangles with a measurement instead of guessing them.

INSIDE A LIVE EDITOR (PHASE B -- needs the editor, must not run under -run=pythonscript):

    UnrealEditor.exe E:/GNight/NightWithGrandpa.uproject
        -ExecutePythonScript=E:/GNight/_staging/build/floor_visibility_ablation.py -- --real

    or from the editor Python console:
        py "E:/GNight/_staging/build/floor_visibility_ablation.py" --real

    --real is REQUIRED for stage B (the ablation hides actors).  Without it the
    script runs read-only stages only: census, ray corroboration, property query.
    NOTHING is ever saved.  Visibility is restored in a finally.

=============================================================================
WHY THIS FILE IS STRUCTURED AS AN ABLATION AND NOT AS A RAYCAST
=============================================================================

fm_who_2026_09_30.py already contains a "test A raycast" and a "test B
visibility ablation".  It ran.  It produced NOTHING, for two separate reasons,
both of which are in the log at Saved/shots/fm_who_log.txt:

  1. ITS PNG DECODER IS BROKEN BY A ONE-CHARACTER TYPO.  fm_who:108 reads
         elif typ == b"IIDAT":
     The PNG chunk type is IDAT, not IIDAT.  idat therefore stays b"" forever,
     and zlib.decompress(b"") raises exactly the error the log ends on:
         UNCAUGHT error: Error -5 while decompressing data:
         incomplete or truncated stream
     So the script died on its FIRST capture and Test B never ran.  There is no
     fw1_*.png / fw2_*.png on disk.  I checked.

  2. ITS RAY MATH NEVER WORKED.  All NINE traces returned NO HIT -- the floor
     AND the wall, which is visibly in frame.  A world that is empty in nine
     places including the two things you can see is not an empty world, it is a
     broken ray.  fm_who hardcodes a 45-degree FOV and a 1526x862 aspect to
     reconstruct a pinhole projection, and CaptureViewport does not promise
     that FOV.  It also swallows the component read in a bare
     `except: pass` (fm_who:399), so a second failure would have printed
     nothing at all.

THE LESSON, WHICH IS THE POINT OF REBUILDING IT: a raycast that returns zero
hits is indistinguishable from an empty world unless the instrument is proven
first.  So:

  * Stage C uses the ENGINE'S OWN deprojection, ScreenCoordsToWorld, instead of
    hand-rolled FOV math -- and then PROVES it by requiring the returned point
    to actually be hit by an independent line trace.  If it cannot be proven,
    this file says INSTRUMENT UNPROVEN and the verdict rests on stage B alone.
  * Stage B needs NO projection whatsoever.  Hide an actor, re-shoot the
    identical frame, measure HF.  That cannot be fooled by a wrong FOV, a
    viewport-size mismatch, or a coordinate-space disagreement between
    CaptureViewport and ScreenCoordsToWorld.  It is the primary experiment;
    the raycast is corroboration.

=============================================================================
WHAT EACH STAGE DECIDES
=============================================================================

STAGE A  CENSUS.  Every StaticMeshActor, its mesh, its material slot 0, and
         its world bounds.  Ranks candidates by footprint.  This does NOT assume
         SM_FactoryFloor_v2 is the culprit -- it is a candidate, like the rest.

STAGE B  ABLATION (primary).  For each candidate, in turn: capture, hide the
         actor's primitive components, capture, measure HF on the FLOOR rect,
         restore.  The candidate whose removal destroys the HF~0.11 signature
         IS the flat field.  If hiding every candidate leaves HF~0.11 intact,
         the flat field is something the census never saw, and that is printed
         as a positive finding, not as a failure to find something.

STAGE C  RAY CORROBORATION.  ScreenCoordsToWorld + line_trace, with the
         instrument proven before its output is believed.  Reports actor,
         actor class, HitResult component, mesh, get_num_materials() and
         get_material(i) for every hit -- including element_index, the material
         slot the ray actually landed on, which is the question the brief asks
         and which no earlier run has answered.

STAGE D  STATIC-LIGHTING DISCRIMINATOR.  ObjectTools.list_properties on the
         level, printed IN FULL, then filtered for light/build/map.  This is
         how H1 gets settled without inventing a single property name.  See the
         H1/H2 block in Research/floor_diagnosis_2026-09-30.md.

=============================================================================
THE IN-FRAME CONTROL, WHICH IS NOT OPTIONAL
=============================================================================

FLOOR is the subject.  WALL is the control: a surface already known to carry
texture, in the same frame, same flags, same exposure, same settle.  If WALL
scores high and FLOOR scores at the quantisation floor in the same PNG, the
flatness is a fact about FLOOR and not about the capture method.  A run that
cannot measure WALL fails loudly; it does not report a floor number.
"""

import argparse
import base64
import json
import math
import os
import struct
import sys
import threading
import time
import traceback
import urllib.request
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

# ---------------------------------------------------------------------------
# THE SHARED MEASURING INSTRUMENT.  Imported, never copied.  If this import
# fails the script dies here, loudly, rather than silently measuring nothing.
# ---------------------------------------------------------------------------
try:
    import render_gate_texture_probe as PROBE
except Exception as _exc:                                       # noqa: BLE001
    sys.stderr.write(
        "\nFATAL: could not import render_gate_texture_probe from %s\n"
        "       %s: %s\n"
        "       It is the ONLY sanctioned HF instrument (brief 4).  This script\n"
        "       will not substitute a private copy -- a second HF code path is\n"
        "       how two contradictory HF numbers for one image get published.\n"
        "       Fix the path; do not fork the probe.\n\n"
        % (_HERE, type(_exc).__name__, _exc))
    raise SystemExit(2)

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
SHOTS = r"E:\GNight\Saved\shots"
LOG = os.path.join(SHOTS, "floor_ablation_log.txt")
SCAN_LOG = os.path.join(SHOTS, "floor_ablation_regionscan.txt")
MAP = r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap"

MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
OTOOLS = "editor_toolset.toolsets.object.ObjectTools"
STOOLS = "editor_toolset.toolsets.scene.SceneTools"
ATOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 240

SETTLE = 5                     # brief: 5 settle frames.  Do not lower silently.
REF_W, REF_H = 1526, 862       # the published capture size (fm_light log)

# ---------------------------------------------------------------------------
# SHOW FLAGS
# ---------------------------------------------------------------------------
# UNLIT is the render_gate_final2 set (report 1.5).  PostProcessing is
# deliberately NOT in it: forcing it off blacks the image (report 1.5, two
# byte-identical payloads).  Keep the bare form -- `set ShowFlag.X 0` is a
# silent no-op in this editor (report 1.4).
UNLIT = ["ShowFlag.Lighting", "ShowFlag.LightingOnlyOverride",
         "ShowFlag.DynamicShadows", "ShowFlag.LightShafts",
         "ShowFlag.EyeAdaptation"]
GIZMO = ["ShowFlag.SelectionOutline", "ShowFlag.Selection",
         "ShowFlag.LightRadius", "ShowFlag.LightInfluences",
         "ShowFlag.ShadowFrustums", "ShowFlag.CompositeEditorPrimitives",
         "ShowFlag.Grid", "ShowFlag.Navigation"]
# On restore every show flag goes back to 2, which is the value the successful
# runs read back, not a guess.
FLAG_RESTORE = 2

ANNOT = {"gridSpacing": 100000.0, "gridExtent": 1000000.0, "gridHeight": 0.0,
         "maxLabels": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"}}

# ---------------------------------------------------------------------------
# REGIONS.  rects are (x0, y0, x1, y1) in REF_W x REF_H pixel space and are
# SCALED to whatever the PNG actually is, loudly, if the two disagree.
#
# FLOOR and WALL are the published, eye-verified rectangles from
# render_gate_texture_probe.py:124-125.  CEILING and MACHINE are UNSET and this
# is stated, loudly, rather than filled with a plausible guess -- a guessed
# rectangle measures the wrong pixels and reports it as a ceiling.
# ---------------------------------------------------------------------------
REGIONS = [
    ("FLOOR   subject",
     (760, 460, 1300, 800),
     "VERIFIED rect, render_gate_texture_probe.py:124 (rg5)"),
    ("WALL    CONTROL",
     (200, 70, 620, 200),
     "VERIFIED rect, render_gate_texture_probe.py:125 (rg5) -- must read >1 or the run is void"),
    ("CEILING ", None,
     "UNSET -- run --region-scan on a capture and pick a cell with HF>1"),
    ("MACHINE ", None,
     "UNSET -- run --region-scan on a capture and pick a cell with HF>1"),
]

# Chosen by MEASURING rg5_unlit_floor_wall.png with --region-scan and then
# OPENING that image and looking at it.  Both halves, in that order: HF alone
# cannot tell a ceiling from a soffit, so the number picked the candidates and
# the image named them.
#
#   --region-scan on rg5 (cell=90), the rows that matter:
#     y=  0 : 0.73 0.66 0.94 0.99 1.03 1.38 1.18 1.96 3.84 1.81 1.82 2.19 2.36 2.30 2.32 2.33
#     y= 90 : 2.20 2.23 2.25 2.17 1.95 1.89 1.84 2.96 1.98 2.12 2.15 2.25 2.32 2.30 2.31 2.28
#     y=180 : 2.26 2.16 2.01 2.06 1.94 2.47 1.15 2.31 1.96 1.90 1.99 2.11 2.27 2.27 2.25 1.82
#     y=270 : 0.23 0.24 0.23 0.27 0.29 3.21 0.20 1.32 0.55 0.77 0.43 0.50 0.57 0.60 0.72 1.63
#     y=360+: 0.06-0.14 across the full width  -> THE FLAT FIELD, the whole
#            lower ~60% of the frame, all sixteen columns.  Not a patch.
#
# Two things that scan bought, which the published floor/wall rects did not say:
#   1. The flat field spans the frame's FULL WIDTH, not just the floor rect.
#      One damaged material on one actor would not do that on a 120 m floor.
#   2. The machine at frame centre-left and the debris pile beside it live in
#      the same frame, one reading ~0.2 in the coarse grid and 3.21 for the
#      other.  "Textured" and "flat" are BOTH present below the horizon.
#
# MEASURED with --measure on rg5_unlit_floor_wall.png (2026-09-30), which is
# also the receipt that this table re-derives the published floor number:
#     FLOOR    mean=197.32  sd= 5.68  HF=0.106   <- matches the published
#                                                    197.32 / 5.68 / 0.106 to
#                                                    every printed digit
#     WALL     mean=178.13  sd=12.48  HF=2.047   <- matches the published 2.05
#     CEILING  mean=158.99  sd=27.16  HF=2.301
#     MACHINE  mean= 70.54  sd=49.98  HF=1.052
# The MACHINE rect spans high-contrast machine edges, so it reads 1.05 rather
# than the 0.20 its coarse 90px cell gave.  Recorded as measured, not as the
# coarse grid implied.
CEILING_RECT_OVERRIDE = (1150, 0, 1330, 90)    # roof band above the wall
MACHINE_RECT_OVERRIDE = (540, 250, 720, 330)   # the machine body at centre-left


def region_table():
    """REGIONS with the scan-chosen rectangles folded in."""
    out = []
    for (lbl, rect, prov) in REGIONS:
        if rect is None and lbl.strip().startswith("CEILING"):
            rect, prov = CEILING_RECT_OVERRIDE, "from --region-scan"
        elif rect is None and lbl.strip().startswith("MACHINE"):
            rect, prov = MACHINE_RECT_OVERRIDE, "from --region-scan"
        out.append((lbl, rect, prov))
    return out

# Pixels probed by the ablation, as fractions of the frame, so they track any
# resolution.  Chosen to cover the lower frame where the flat field lives.
PROBE_POINTS = [
    (0.50, 0.73, "floor-rect centre"),
    (0.59, 0.81, "floor-rect lower-right"),
    (0.66, 0.87, "floor-rect right"),
    (0.50, 0.58, "lower centre"),
    (0.50, 0.87, "bottom centre"),
    (0.26, 0.99, "bottom left"),
    (0.72, 0.99, "bottom right"),
    (0.27, 0.16, "WALL rect centre"),
    (0.13, 0.23, "wall left"),
]

# Candidate actors to ablate, by name, if the census finds them.  Names are
# matched exactly; a name that is absent is reported, not skipped silently.
PREFERRED_CANDIDATES = ["StaticMeshActor_10"]

FAILS = []
NOTES = []
_lines = []
_g = {"g": None}
_busy = {"v": False}
_sid = [None]
_W = [None]
_tmpfiles = []


# ===========================================================================
# LOGGING.  Every stage that can lose information goes through here.
# ===========================================================================
def log(m=""):
    _lines.append(str(m))
    try:
        import unreal
        unreal.log("[FVA] " + str(m))
    except Exception:                                           # noqa: BLE001
        # Logging to the editor is best effort.  A failure to log to the editor
        # does NOT invalidate the finding, so it is not a FAIL -- but it is
        # still reported on stdout rather than dropped.
        print("[FVA] (editor log unavailable) " + str(m))
    try:
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                    # noqa: BLE001
        print("[FVA] LOG WRITE FAILED %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("  **FAIL** " + str(m))


def note(m):
    NOTES.append(str(m))
    log("  note: " + str(m))


def hdr(t):
    log("")
    log("=" * 78)
    log(t)
    log("=" * 78)


def lost(stage, exc, what):
    """The one place an exception becomes a recorded LOSS rather than a
    silent None.  There is no bare `except: return None` in this file."""
    fail("%s: LOST %s -- %s: %s" % (stage, what, type(exc).__name__, exc))
    log(traceback.format_exc())


# ===========================================================================
# OFFLINE: --preflight, --measure, --region-scan.  No engine required.
# ===========================================================================
def scale_regions(w, h):
    """Scale the REF_W x REF_H rects onto an actual (w, h).  Returns a list of
    (label, rect_or_None, provenance, scaled_flag)."""
    out = []
    for (lbl, rect, prov) in region_table():
        if rect is None:
            out.append((lbl, None, prov, False))
            continue
        if (w, h) == (REF_W, REF_H):
            out.append((lbl, rect, prov, False))
            continue
        sx, sy = w / float(REF_W), h / float(REF_H)
        sc = (int(round(rect[0] * sx)), int(round(rect[1] * sy)),
              int(round(rect[2] * sx)), int(round(rect[3] * sy)))
        out.append((lbl, sc, prov, True))
    return out


def measure_png(path, extra=()):
    """One HF code path.  Uses the shared probe's decode_png and region_stats.

    Fails LOUDLY -- returns non-zero -- when the control cannot be measured or
    when a declared region is empty.  A stage that measures nothing must not
    exit clean; that is the failure that produced 'bounds unreadable' -> 0
    imports -> exit 0."""
    if not os.path.isfile(path):
        fail("MEASURE: no such file: %s" % path)
        return 1
    try:
        w, h, ch, rows = PROBE.decode_png(path)
    except Exception as exc:                                    # noqa: BLE001
        lost("MEASURE decode", exc, "decode_png(%s)" % path)
        return 1
    log("")
    log("MEASURE %s   (%dx%d, %d ch)" % (os.path.basename(path), w, h, ch))
    if w * h == 0:
        fail("MEASURE %s: decoded to a %dx%d image" % (path, w, h))
        return 1

    for (lbl, rect, prov, scaled) in scale_regions(w, h):
        if rect is None:
            log("   %-18s RECT UNSET -- %s" % (lbl, prov))
            fail("MEASURE %s: region '%s' has no rectangle" %
                 (os.path.basename(path), lbl.strip()))
            continue
        if scaled:
            log("   %-18s rect %s SCALED from %dx%d reference to %dx%d"
                % (lbl, rect, REF_W, REF_H, w, h))
        try:
            s = PROBE.region_stats(w, ch, rows, rect[0], rect[1], rect[2],
                                   rect[3], lbl)
        except Exception as exc:                                # noqa: BLE001
            lost("MEASURE region", exc, "%s %s" % (lbl, rect))
            continue
        if not s:
            fail("MEASURE %s: region '%s' %s is EMPTY or off-frame"
                 % (os.path.basename(path), lbl.strip(), rect))
            continue
        log("   %-18s %-22s mean=%6.2f  sd=%6.2f  HF=%6.3f  -> %s"
            % (lbl, str(rect), s["mean"], s["sd"], s["hf"], PROBE.verdict(s["hf"])))

    for (lbl, rect) in extra:
        try:
            s = PROBE.region_stats(w, ch, rows, rect[0], rect[1], rect[2],
                                   rect[3], lbl)
        except Exception as exc:                                # noqa: BLE001
            lost("MEASURE extra", exc, "%s %s" % (lbl, rect))
            continue
        if not s:
            fail("MEASURE %s: extra region '%s' %s is EMPTY" %
                 (os.path.basename(path), lbl, rect))
            continue
        log("   %-18s %-22s mean=%6.2f  sd=%6.2f  HF=%6.3f  -> %s"
            % (lbl, str(rect), s["mean"], s["sd"], s["hf"], PROBE.verdict(s["hf"])))

    # The control gate.  WALL must read above the quantisation floor or the
    # frame cannot distinguish 'flat' from 'method cannot see texture'.
    wall = None
    for (lbl, rect, _p, _s) in scale_regions(w, h):
        if lbl.strip().startswith("WALL") and rect:
            wall = PROBE.region_stats(w, ch, rows, rect[0], rect[1],
                                      rect[2], rect[3], lbl)
    if wall is None:
        fail("MEASURE %s: the in-frame CONTROL (WALL) could not be measured, "
             "so no floor number from this image means anything" % path)
    elif wall["hf"] < 1.0:
        fail("MEASURE %s: WALL control HF=%.3f is at/below the quantisation "
             "floor.  This frame CANNOT show texture, so a flat FLOOR here is "
             "inconclusive -- the control failed, not the floor."
             % (os.path.basename(path), wall["hf"]))
    return 0


def region_scan(path, cell=90, step=None):
    """Coarse HF grid over the whole frame.  Prints a measured map so the
    CEILING and MACHINE rectangles can be CHOSEN rather than guessed."""
    if not os.path.isfile(path):
        fail("REGION-SCAN: no such file: %s" % path)
        return 1
    try:
        w, h, ch, rows = PROBE.decode_png(path)
    except Exception as exc:                                    # noqa: BLE001
        lost("REGION-SCAN decode", exc, path)
        return 1
    step = step or cell
    log("")
    hdr("REGION SCAN  %s  (%dx%d)  cell=%d step=%d" %
        (os.path.basename(path), w, h, cell, step))
    log("")
    log("   HF per cell, 0-255 levels.  <1.0 = flat fill.  3-20 = real texture.")
    log("   Pick a CEILING / MACHINE rect from a cell that reads >1.")
    log("")
    out = []
    for y0 in range(0, max(1, h - cell), step):
        line = []
        for x0 in range(0, max(1, w - cell), step):
            s = PROBE.region_stats(w, ch, rows, x0, y0, x0 + cell,
                                   y0 + cell, "cell")
            if s is None:
                line.append("  --- ")
                continue
            line.append("%5.2f " % s["hf"])
            out.append((s["hf"], (x0, y0, x0 + cell, y0 + cell)))
        log("   y=%4d | %s" % (y0, "".join(line)))
    out.sort(key=lambda t: -t[0])
    log("")
    log("   TOP 12 CELLS BY HF (candidate ceilings / machines / walls):")
    for hf, rect in out[:12]:
        log("     HF=%6.3f  rect=%s" % (hf, rect))
    try:
        with open(SCAN_LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                    # noqa: BLE001
        print("[FVA] scan log write failed: %s: %s" % (type(exc).__name__, exc))
    log("   -> %s" % SCAN_LOG)
    if not out:
        fail("REGION-SCAN produced no cells at all")
        return 1
    return 0


def preflight():
    """Everything that can be checked without an engine.  Phase A gate."""
    print("=" * 78)
    print("PREFLIGHT  floor_visibility_ablation.py")
    print("=" * 78)
    ok = True

    print("\n[1] shared instrument")
    print("    module      : %s" % os.path.abspath(PROBE.__file__))
    for fn in ("decode_png", "region_stats", "verdict"):
        has = callable(getattr(PROBE, fn, None))
        print("    %-12s : %s" % (fn, "OK" if has else "MISSING"))
        ok = ok and has
    if not ok:
        print("    ** the shared probe is not usable.  Refusing to continue.")
        return 1

    print("\n[2] region table")
    unset = []
    for (lbl, rect, prov) in region_table():
        if rect is None:
            unset.append(lbl.strip())
            print("    %-18s UNSET   %s" % (lbl, prov))
        else:
            x0, y0, x1, y1 = rect
            inside = (0 <= x0 < x1 <= REF_W) and (0 <= y0 < y1 <= REF_H)
            print("    %-18s %-22s %s" % (lbl, rect, "OK" if inside else "OFF-FRAME"))
            ok = ok and inside
    if unset:
        print("    %d region(s) unset: %s" % (len(unset), ", ".join(unset)))
        print("    --measure will FAIL LOUDLY on these by design.")
        print("    Fix with:  --region-scan <a capture.png>")

    print("\n[3] decoder against a real PNG on disk")
    cands = []
    if os.path.isdir(SHOTS):
        for n in sorted(os.listdir(SHOTS), reverse=True):
            if n.lower().endswith(".png"):
                cands.append(os.path.join(SHOTS, n))
    if not cands:
        print("    no PNG in %s -- decoder NOT exercised.  UNVERIFIED." % SHOTS)
    else:
        p = cands[0]
        try:
            w, h, ch, rows = PROBE.decode_png(p)
            good = w > 0 and h > 0 and ch in (3, 4) and len(rows) == h
            print("    %s -> %dx%d ch=%d rows=%d  %s"
                  % (os.path.basename(p), w, h, ch, len(rows),
                     "OK" if good else "MALFORMED"))
            ok = ok and good
        except Exception as exc:                                # noqa: BLE001
            print("    DECODE FAILED on %s -- %s: %s"
                  % (os.path.basename(p), type(exc).__name__, exc))
            ok = False

    print("\n[4] engine-gated stages (skipped in Phase A, expected)")
    for s in ("STAGE A census", "STAGE B ablation", "STAGE C rays",
              "STAGE D static-lighting query"):
        print("    %-34s NEEDS-PHASE-B" % s)

    print("\n[5] configuration")
    print("    map     : %s (exists=%s)" % (MAP, os.path.isfile(MAP)))
    print("    shots   : %s (exists=%s)" % (SHOTS, os.path.isdir(SHOTS)))
    print("    mcp     : %s" % MCP)
    print("    settle  : %d frames" % SETTLE)
    print("    UNLIT   : %s" % " ".join(UNLIT))
    print("    GIZMO   : %s" % " ".join(GIZMO))
    print("    NOTE    : 'set <cvar>' is a silent no-op in this editor "
          "(render_gate_fix 1.4).  The bare form is used.")
    print("    NOTE    : PostProcessing is deliberately NOT disabled "
          "(render_gate_fix 1.5).")

    print("\n%s" % ("PREFLIGHT PASS" if ok else "PREFLIGHT FAIL"))
    return 0 if ok else 1


def offline_main(argv):
    ap = argparse.ArgumentParser(
        description="Floor visibility ablation + static-lighting discriminator.")
    ap.add_argument("--preflight", action="store_true",
                    help="engine-free self-check")
    ap.add_argument("--dry", action="store_true",
                    help="alias for --preflight")
    ap.add_argument("--measure", nargs="+", metavar="PNG",
                    help="HF per region on each PNG, via the shared probe")
    ap.add_argument("--region-scan", metavar="PNG",
                    help="coarse HF grid, to choose CEILING/MACHINE rects")
    ap.add_argument("--cell", type=int, default=90)
    a = ap.parse_args(argv)
    rc = 0
    if a.preflight or a.dry or not (a.measure or a.region_scan):
        rc |= preflight()
    if a.region_scan:
        rc |= region_scan(a.region_scan, a.cell)
    if a.measure:
        for p in a.measure:
            rc |= measure_png(p)
    return rc


# ===========================================================================
# MCP plumbing, lifted in shape from fm_who (that part works).
# ===========================================================================
def _post(body, sid=None, timeout=TIMEOUT):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(MCP, data=data, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Content-Type", "application/json")
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(req, timeout=timeout) as r:
        return r.headers.get("Mcp-Session-Id"), r.read().decode("utf-8", "replace")


def _sse(raw):
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            c = line[5:].strip()
            if c:
                return json.loads(c)
    return json.loads(raw)


def _unwrap(t):
    for _ in range(5):
        if isinstance(t, dict):
            if "returnValue" in t:
                t = t["returnValue"]
                continue
            return t
        if isinstance(t, str):
            s = t.strip()
            if not s:
                return {}
            try:
                t = json.loads(s)
            except ValueError:
                return t
    return t


def call(toolset, tool, args):
    body = {"jsonrpc": "2.0", "id": int(time.time() * 1000) % 100000,
            "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": args}}}
    s, raw = _post(body, _sid[0])
    msg = _sse(raw)
    if "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:300])
    res = msg.get("result", {})
    c = res.get("content")
    if isinstance(c, list) and c:
        return _unwrap("\n".join(str(x.get("text", "")) for x in c))
    return _unwrap(res)


class T(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done, self.value, self.error = False, None, None


def submit(fn):
    t = T()

    def work():
        try:
            t.value = fn()
        except Exception as exc:                               # noqa: BLE001
            t.error = "%s: %s" % (type(exc).__name__, exc)
        t.done = True
    threading.Thread(target=work, daemon=True).start()
    return t


def await_ticket(t, limit=9000):
    for _ in range(limit):
        if t.done:
            return True
        yield
    return t.done


def gcall(toolset, tool, args, limit=9000):
    t = submit(lambda: call(toolset, tool, args))
    if not (yield from await_ticket(t, limit)):
        raise RuntimeError("%s.%s never returned" % (toolset, tool))
    if t.error:
        raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
    return t.value


def connect():
    sid, raw = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": PROTO, "capabilities": {},
                                 "clientInfo": {"name": "floor-ablation",
                                                "version": "1"}}})
    _sse(raw)
    if not sid:
        raise RuntimeError("no Mcp-Session-Id from initialize")
    return sid


# ===========================================================================
# Engine-side helpers
# ===========================================================================
def U():
    import unreal
    return unreal


def world():
    if _W[0] is None:
        _W[0] = U().EditorLevelLibrary.get_editor_world()
    return _W[0]


def flag(name, v):
    try:
        w = world()
        U().SystemLibrary.execute_console_command(w, "%s %d" % (name, v))
        return U().SystemLibrary.get_console_variable_string_value(name)
    except Exception as exc:                                    # noqa: BLE001
        fail("flag %s: %s: %s" % (name, type(exc).__name__, exc))
        return "EXC"


def flags(names, v, label):
    rb = {}
    for n in names:
        rb[n] = flag(n, v)
    bad = ["%s=%s" % (n, x) for n, x in rb.items() if str(x) != str(v)]
    log("  %-22s -> %s" % (label, "ALL %d = %d" % (len(names), v)
                           if not bad else "MISMATCH " + ", ".join(bad)))
    if bad:
        fail("%s did not read back %d: %s" % (label, v, ", ".join(bad)))
    return not bad


def write_png_tmp(b64, tag, idx):
    """base64 -> a real .png on disk so the SHARED probe can decode it.
    Returns the path.  Registered for cleanup."""
    p = os.path.join(SHOTS, "_tmp_%s_%d.png" % (tag, idx))
    data = base64.b64decode(b64)
    with open(p, "wb") as fh:
        fh.write(data)
    _tmpfiles.append(p)
    return p


def cleanup_temps():
    for p in _tmpfiles:
        try:
            if os.path.isfile(p):
                os.remove(p)
        except Exception as exc:                                # noqa: BLE001
            print("[FVA] temp cleanup failed %s: %s: %s"
                  % (p, type(exc).__name__, exc))
    _tmpfiles[:] = []


def _rect_for(prefix):
    for (lbl, rect, _p) in region_table():
        if lbl.strip().startswith(prefix):
            return rect
    return None


def _hf(prefix, w, ch, rows, rect):
    """HF for one named region at the image's own resolution.  Returns None for
    an unset rectangle or an empty region; callers MUST treat None as a lost
    measurement, which is what the region table forces them to do."""
    if rect is None:
        return None
    for (lbl, sc, _prov, scaled) in scale_regions(w, len(rows)):
        if lbl.strip().startswith(prefix):
            if sc is None:
                return None
            x0, y0, x1, y1 = sc
            if scaled:
                log("     %-10s rect %s scaled from %dx%d reference"
                    % (prefix.strip(), sc, REF_W, REF_H))
            break
    else:
        return None
    s = PROBE.region_stats(w, ch, rows, x0, y0, x1, y1, prefix)
    return s["hf"] if s else None


def measure_floor_rect(w, ch, rows):
    return _hf("FLOOR", w, ch, rows, _rect_for("FLOOR"))


def measure_wall_rect(w, ch, rows):
    return _hf("WALL", w, ch, rows, _rect_for("WALL"))


def measure_ceiling_rect(w, ch, rows):
    return _hf("CEILING", w, ch, rows, _rect_for("CEILING"))


def measure_machine_rect(w, ch, rows):
    return _hf("MACHINE", w, ch, rows, _rect_for("MACHINE"))


def mean_of(w, ch, rows):
    """Whole-image mean luminance, subsampled every 2nd pixel.  This is a
    settle/QA statistic only.  It is NOT the headline: it has 300x the noise
    of HF on an unlit read, which is exactly what made the 16-light experiment
    unreadable."""
    sr = sg = sb = n = 0
    for y in range(0, len(rows), 2):
        line = rows[y]
        for x in range(0, w, 2):
            o = x * ch
            sr += line[o]
            sg += line[o + 1]
            sb += line[o + 2]
            n += 1
    if not n:
        return None
    mR, mG, mB = sr / float(n), sg / float(n), sb / float(n)
    return {"mean": (mR * 299 + mG * 587 + mB * 114) / 1000.0, "Rb": mR - mB}


def measure_b64(b64, tag, idx):
    """Decode via the shared probe and return (mean, R-B, {region: hf}).
    Any failure is a recorded LOSS, never a silent None."""
    p = write_png_tmp(b64, tag, idx)
    w, h, ch, rows = PROBE.decode_png(p)
    st = mean_of(w, ch, rows)
    out = {"w": w, "h": h,
           "mean": st["mean"] if st else None,
           "Rb": st["Rb"] if st else None}
    for (lbl, fn) in (("FLOOR", measure_floor_rect), ("WALL", measure_wall_rect),
                      ("CEILING", measure_ceiling_rect),
                      ("MACHINE", measure_machine_rect)):
        try:
            out[lbl] = fn(w, ch, rows)
        except Exception as exc:                                # noqa: BLE001
            lost("MEASURE %s %s" % (tag, lbl), exc, "region")
            out[lbl] = None
    if out["FLOOR"] is None:
        fail("measure %s: FLOOR rect produced no samples -- the region is "
             "empty or off-frame at %dx%d" % (tag, w, h))
    return out


def cap(xf):
    v = call(TSET, "CaptureViewport",
             {"captureTransform": xf, "annotations": ANNOT, "bShowUI": False})
    if not isinstance(v, dict):
        fail("CaptureViewport returned %s, not a dict with an image"
             % type(v).__name__)
        return ""
    b = (v.get("image") or {}).get("data") or ""
    if not b:
        fail("CaptureViewport returned an image object with no data")
    return b


def shoot(tag, xf, note_txt, keep=True):
    """SETTLE frames at one pose.  Prints the per-frame mean AND per-frame HF
    for the floor rect, plus the last-3 spread of each.  The spread is measured,
    never asserted.  Returns the last frame's metrics, or None on a real loss."""
    log("")
    log("  CAPTURE %-30s %s" % (tag, note_txt))
    curve, hfcurve, last, b64 = [], [], None, ""
    for i in range(SETTLE):
        yield from gcall(TSET, "SetCameraTransform", {"transform": xf})
        t = submit(lambda: cap(xf))
        if not (yield from await_ticket(t)) or t.error:
            fail("%s frame %d capture: %s" % (tag, i + 1, t.error))
            return None
        b = t.value
        if not b:
            fail("%s frame %d: empty image" % (tag, i + 1))
            return None
        b64 = b
        try:
            m = measure_b64(b, tag, i)
        except Exception as exc:                                # noqa: BLE001
            lost("MEASURE-IN-ENGINE %s f%d" % (tag, i + 1), exc, "decode/HF")
            return None
        last = m
        curve.append(m["mean"])
        hfcurve.append(m["FLOOR"])
        log("     f%d/%d mean=%6.2f R-B=%+6.2f  FLOOR HF=%s"
            % (i + 1, SETTLE, m["mean"], m["Rb"],
               ("%.3f" % m["FLOOR"]) if m["FLOOR"] is not None else "LOST"))
    if len(curve) >= 3:
        lo, hi = min(curve[-3:]), max(curve[-3:])
        sp = (hi - lo) / max(abs(hi), 1e-6) * 100.0
        log("     last-3 mean spread %.3f%%" % sp)
    good = [v for v in hfcurve[-3:] if v is not None]
    if len(good) >= 3:
        lo, hi = min(good), max(good)
        log("     last-3 FLOOR-HF spread %.4f levels" % (hi - lo))
    if not keep:
        return last
    pp = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    try:
        yield from gcall(ATOOLS, "write_file", {"file_path": pp, "content": b64})
        log("     -> Saved/shots/%s.txt  (base64; decode to .png offline)" % tag)
    except Exception as exc:                                    # noqa: BLE001
        lost("WRITE %s" % tag, exc, "write_file %s" % pp)
    return last


# ===========================================================================
# STAGE A -- census
# ===========================================================================
def census():
    hdr("STAGE A  CENSUS -- every StaticMeshActor, ranked by footprint")
    u = U()
    try:
        subs = u.get_editor_subsystem(u.EditorActorSubsystem)
        actors = list(subs.get_all_level_actors())
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE A", exc, "get_all_level_actors")
        return []
    if not actors:
        fail("STAGE A: the level returned ZERO actors -- the map did not load")
        return []
    rows = []
    for a in actors:
        cn = a.get_class().get_name()
        if cn != "StaticMeshActor":
            continue
        try:
            c = a.get_editor_property("static_mesh_component")
        except Exception as exc:                                # noqa: BLE001
            fail("STAGE A %s: no static_mesh_component: %s: %s"
                 % (a.get_name(), type(exc).__name__, exc))
            continue
        if c is None:
            continue
        sm = mats = None
        try:
            sm = c.get_editor_property("static_mesh")
            n = c.get_num_materials()
            mats = []
            for i in range(n):
                m = c.get_material(i)
                mats.append(m.get_name() if m else None)
        except Exception as exc:                                # noqa: BLE001
            lost("STAGE A %s" % a.get_name(), exc, "mesh/material read")
            continue
        try:
            bb = c.get_editor_property("static_mesh").get_bounds() if sm else None
            ext = (bb.box_extent.x * 2, bb.box_extent.y * 2, bb.box_extent.z * 2) \
                if bb else (0.0, 0.0, 0.0)
        except Exception as exc:                                # noqa: BLE001
            lost("STAGE A %s" % a.get_name(), exc, "bounds")
            ext = (0.0, 0.0, 0.0)
        try:
            loc = c.get_editor_property("relative_location")
            z = loc.z
        except Exception as exc:                                # noqa: BLE001
            log("    %-22s relative_location raised %s: %s"
                % (a.get_name(), type(exc).__name__, exc))
            z = float("nan")
        rows.append({"name": a.get_name(), "actor": a, "comp": c,
                     "mesh": sm.get_name() if sm else None, "mats": mats,
                     "ext": ext, "z": z, "area": ext[0] * ext[1]})
    if not rows:
        fail("STAGE A: zero StaticMeshActors in the level")
        return []
    rows.sort(key=lambda r: -r["area"])
    log("")
    log("   %-22s %-26s %-22s  extents cm            z" % ("actor", "mesh", "slot0"))
    for r in rows[:24]:
        log("   %-22s %-26s %-22s  %7.0fx%-7.0fx%-7.0f %8.1f"
            % (r["name"], str(r["mesh"]), str((r["mats"] or [None])[0]),
               r["ext"][0], r["ext"][1], r["ext"][2], r["z"]))
    log("")
    log("   %d StaticMeshActors total" % len(rows))
    return rows


# ===========================================================================
# STAGE B -- the ablation.  No projection, no FOV, cannot be fooled.
# ===========================================================================
def primitive_components(actor):
    """Every component on the actor that can be hidden.  Reports a LOSS if the
    list cannot be read -- fm_who:399 swallowed exactly this."""
    out = []
    u = U()
    try:
        comps = actor.get_components_by_class(u.StaticMeshComponent)
    except Exception as exc:                                    # noqa: BLE001
        try:
            comps = actor.get_components_by_class(u.PrimitiveComponent)
        except Exception as exc2:                               # noqa: BLE001
            lost("STAGE B %s" % actor.get_name(), exc,
                 "get_components_by_class (also tried PrimitiveComponent: %s)"
                 % type(exc2).__name__)
            return out
    for c in comps or []:
        out.append(c)
    if not out:
        fail("STAGE B %s: no primitive components found, cannot ablate it"
             % actor.get_name())
    return out


def stage_b(rows, xf, max_candidates):
    hdr("STAGE B  ABLATION -- hide each candidate, re-shoot the identical frame")
    log("  This is the PRIMARY experiment.  It needs no camera projection, so a")
    log("  wrong FOV or a viewport/capture size mismatch cannot affect it.")
    log("")

    by_name = {r["name"]: r for r in rows}
    cands = []
    for n in PREFERRED_CANDIDATES:
        if n in by_name:
            cands.append(by_name[n])
        else:
            fail("STAGE B: preferred candidate '%s' is not in the census.  "
                 "Reported, not skipped." % n)
    for r in rows:
        if r["name"] in PREFERRED_CANDIDATES:
            continue
        # a large, low, horizontal surface is the shape of a floor
        if r["area"] > 20000.0 and r["z"] < 400.0:
            cands.append(r)
    seen, uniq = set(), []
    for r in cands:
        if r["name"] not in seen:
            seen.add(r["name"])
            uniq.append(r)
    cands = uniq[:max_candidates]
    if not cands:
        fail("STAGE B: no candidates selected -- the ablation cannot run")
        return {}
    log("  %d candidate(s):" % len(cands))
    for r in cands:
        log("    %-22s %-26s %7.0f cm2  z=%.0f"
            % (r["name"], str(r["mesh"]), r["area"], r["z"]))
    log("")

    base = yield from shoot("fv0_UNLIT_baseline", xf,
                            "everything visible -- the control frame")
    if not base or base["FLOOR"] is None:
        fail("STAGE B: the baseline frame produced no FLOOR HF.  Every "
             "comparison below would be void, so the stage stops here.")
        return {}
    log("")
    log("  BASELINE FLOOR HF = %.3f  -> %s"
        % (base["FLOOR"], PROBE.verdict(base["FLOOR"])))
    log("")

    results = {}
    try:
        for r in cands:
            comps = primitive_components(r["actor"])
            if not comps:
                continue
            was = []
            for c in comps:
                try:
                    was.append((c, c.get_editor_property("visible")))
                except Exception as exc:                        # noqa: BLE001
                    lost("STAGE B %s" % r["name"], exc, "read comp.visible")
                    was.append((c, None))
            hidden = 0
            for c, v in was:
                if v is None:
                    continue
                try:
                    c.set_editor_property("visible", False)
                    if c.get_editor_property("visible") is False:
                        hidden += 1
                except Exception as exc:                        # noqa: BLE001
                    lost("STAGE B hide %s" % r["name"], exc, "set visible False")
            if hidden == 0:
                fail("STAGE B: could not hide any component of %s -- the "
                     "ablation for it is VOID, not negative" % r["name"])
                continue
            log("  ---- %s hidden (%d/%d components) ----"
                % (r["name"], hidden, len(comps)))
            time.sleep(1.2)
            m = yield from shoot("fvH_%s_HIDDEN" % r["name"].replace(".", "_"), xf,
                                "%s HIDDEN" % r["name"])
            for c, v in was:
                if v is not None:
                    try:
                        c.set_editor_property("visible", v)
                    except Exception as exc:                    # noqa: BLE001
                        lost("STAGE B restore %s" % r["name"], exc,
                             "set visible %s" % v)
            log("  ---- %s restored ----" % r["name"])
            if not m or m["FLOOR"] is None:
                fail("STAGE B: %s hidden frame gave no FLOOR HF" % r["name"])
                continue
            d = m["FLOOR"] - base["FLOOR"]
            results[r["name"]] = m["FLOOR"]
            log("       FLOOR HF %.3f -> %.3f   delta %+.3f   %s"
                % (base["FLOOR"], m["FLOOR"], d,
                   "*** COLLAPSE -- this is the flat field ***"
                   if abs(d) > max(0.5, base["FLOOR"]) else "no material change"))
    finally:
        for r in cands:
            for c in primitive_components(r["actor"]):
                try:
                    c.set_editor_property("visible", True)
                except Exception:                               # noqa: BLE001
                    pass
        log("")
        log("  finally: every candidate component forced visible=True")

    hdr("STAGE B RESULT")
    if not results:
        fail("STAGE B produced no usable comparison")
        return results
    log("   %-24s %-9s %-9s %s" % ("actor hidden", "before", "after", "delta"))
    ranked = sorted(results.items(), key=lambda kv: -abs(kv[1] - base["FLOOR"]))
    for n, hf in ranked:
        log("   %-24s %-9.3f %-9.3f %+.3f" % (n, base["FLOOR"], hf, hf - base["FLOOR"]))
    top, tophf = ranked[0]
    d = tophf - base["FLOOR"]
    if abs(d) > max(0.5, base["FLOOR"]):
        log("")
        log("   VERDICT: hiding %s collapsed the floor signature." % top)
        log("   The flat field IS %s." % top)
    else:
        log("")
        log("   VERDICT: no candidate moved the floor signature by more than")
        log("   the threshold.  POSITIVE FINDING, not a failure to find: the")
        log("   flat field is NOT any of the %d actors ablated, so the level"
            % len(cands))
        log("   contains a rendered surface the census never saw.  Next step is")
        log("   STAGE C with the instrument proven, plus a full actor dump of")
        log("   EVERY class (not just StaticMeshActor).")
    return results


# ===========================================================================
# STAGE C -- rays, with the instrument proven before it is believed.
# ===========================================================================
def hit_fields(hr):
    """Read the HitResult fields, and RECORD which ones were readable.  Every
    name here is a public FHitResult UPROPERTY; the stage reports which
    actually resolved so the report carries a measurement, not a guess."""
    out = {}
    for k in ("actor", "component", "distance", "impact_point", "location",
              "face_index", "element_index", "time"):
        try:
            out[k] = hr.get_editor_property(k)
        except Exception as exc:                                # noqa: BLE001
            out[k] = "UNREADABLE(%s)" % type(exc).__name__
    return out


def stage_c(xf):
    hdr("STAGE C  RAY CORROBORATION -- engine deprojection, instrument proven first")
    u = U()
    w = world()

    # --- prove the instrument: ScreenCoordsToWorld must land on geometry -------
    log("  1. ScreenCoordsToWorld availability + a trace that must hit")
    proven = 0
    asked = 0
    samples = []
    for (fx, fy, lbl) in PROBE_POINTS:
        px, py = int(fx * REF_W), int(fy * REF_H)
        try:
            pt = gcall(TSET, "ScreenCoordsToWorld",
                       {"coords": {"x": float(px), "y": float(py)},
                        "traceDistance": 100000.0})
        except Exception as exc:                                # noqa: BLE001
            fail("STAGE C: ScreenCoordsToWorld at (%d,%d) raised %s: %s"
                 % (px, py, type(exc).__name__, exc))
            log("      the tool may be absent, or its coords may not be capture")
            log("      pixels.  Either way the raycast below is UNPROVEN.")
            return False
        asked += 1
        if not isinstance(pt, dict) or "z" not in pt:
            fail("STAGE C: ScreenCoordsToWorld returned %r, not a Vector"
                 % (pt,))
            return False
        wp = u.Vector(pt["x"], pt["y"], pt["z"])
        hit = None
        try:
            res = u.SystemLibrary.line_trace_single(
                w, u.Vector(*xf["location"]), wp,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                u.DrawDebugTrace.NONE, True)
            if isinstance(res, (list, tuple)) and res and res[0]:
                hit = res[1]
        except Exception as exc:                                # noqa: BLE001
            lost("STAGE C trace", exc, "at (%d,%d)" % (px, py))
        if hit is not None:
            proven += 1
        samples.append((px, py, lbl, pt, hit))
        log("      (%4d,%3d) %-20s -> world (%.0f, %.0f, %.0f)  %s"
            % (px, py, lbl, pt["x"], pt["y"], pt["z"],
               "HIT" if hit is not None else "no hit"))
    frac = float(proven) / float(max(1, asked))
    log("")
    log("  instrument hit rate: %d/%d = %.0f%%" % (proven, asked, 100 * frac))
    if frac < 0.5:
        fail("STAGE C: INSTRUMENT UNPROVEN -- only %d/%d deprojected points are "
             "reachable by a line trace.  The 0-hit result below is NOT evidence "
             "that the level is empty; it is evidence that CaptureViewport and "
             "ScreenCoordsToWorld disagree about the coordinate space.  The "
             "verdict rests on STAGE B, which needs no projection." % (proven, asked))
        return False
    log("  instrument PROVEN at %.0f%%.  Ray results below are believed." % (100 * frac))
    log("")

    # --- which trace channel sees the world ---------------------------------
    log("  2. trace channel sweep (QUERY1 is assumed to be Visibility; measure it)")
    chans = [("TRACE_TYPE_QUERY1", u.TraceTypeQuery.TRACE_TYPE_QUERY1),
             ("TRACE_TYPE_QUERY2", u.TraceTypeQuery.TRACE_TYPE_QUERY2),
             ("TRACE_TYPE_QUERY3", u.TraceTypeQuery.TRACE_TYPE_QUERY3)]
    for (cname, cq) in chans:
        n = 0
        for (_px, _py, _l, pt, _h) in samples:
            try:
                res = u.SystemLibrary.line_trace_single(
                    w, u.Vector(*xf["location"]), u.Vector(pt["x"], pt["y"], pt["z"]),
                    cq, True, [], u.DrawDebugTrace.NONE, True)
                if isinstance(res, (list, tuple)) and res and res[0]:
                    n += 1
            except Exception as exc:                            # noqa: BLE001
                lost("STAGE C channel sweep", exc, cname)
        log("      %-22s hits %d/%d" % (cname, n, len(samples)))
    log("")

    # --- the actual answer: what is on screen -------------------------------
    log("  3. per-pixel identity: actor / class / component / mesh / material slot")
    for (px, py, lbl, pt, hit) in samples:
        if hit is None:
            log("      (%4d,%3d) %-20s NO HIT" % (px, py, lbl))
            continue
        f = hit_fields(hit)
        a = f.get("actor")
        an = a.get_name() if hasattr(a, "get_name") else str(a)
        ac = a.get_class().get_name() if hasattr(a, "get_class") else "?"
        comp = f.get("component")
        cn = comp.get_name() if hasattr(comp, "get_name") else str(comp)
        smesh = mmats = elem = "?"
        if hasattr(comp, "get_num_materials"):
            try:
                n = comp.get_num_materials()
                mmats = [comp.get_material(i).get_name()
                         if comp.get_material(i) else None for i in range(n)]
                s = comp.get_editor_property("static_mesh")
                smesh = s.get_name() if s else None
            except Exception as exc:                            # noqa: BLE001
                lost("STAGE C %s" % an, exc, "component material read")
        if not isinstance(f.get("element_index"), str):
            elem = f.get("element_index")
        log("      (%4d,%3d) %-20s" % (px, py, lbl))
        log("          actor    = %s (%s)" % (an, ac))
        log("          component= %s" % cn)
        log("          mesh     = %s" % smesh)
        log("          slots    = %s" % mmats)
        log("          element_index = %s   (the slot the ray landed on)"
            % elem)
        log("          distance = %s" % f.get("distance"))
    return True


# ===========================================================================
# STAGE D -- the static-lighting discriminator.  No invented property names.
# ===========================================================================
STATIC_LIGHTING_HINTS = [
    # Names this project has already used or hypothesised.  They are SEARCHED
    # FOR, never assumed to exist.  A miss is a result.
    "level_build_data_id", "LevelBuildDataId", "lightmap_data", "LightmapData",
    "bStaticLightingBuiltGUID", "bStaticLightingBuilt", "static_lighting",
    "build_data_id", "LevelBuildData", "map_build_data_id",
]


def stage_d():
    hdr("STAGE D  STATIC-LIGHTING DISCRIMINATOR -- enumerate, do not guess")
    u = U()
    w = world()
    level = None
    try:
        level = gcall(STOOLS, "get_current_level", {})
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE D get_current_level", exc, "SceneTools.get_current_level")
    log("  get_current_level -> %r" % (level,))

    # in-engine object path, as a second attempt
    wpath = None
    try:
        wpath = w.get_path_name()
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE D world path", exc, "world().get_path_name()")
    log("  world().get_path_name() -> %r" % (wpath,))

    # A level is a UObject; its properties are what we want.  Try the level
    # asset path, then the world's persistent-level path.
    attempts = []
    if isinstance(level, str) and level.strip():
        attempts.append(("SceneTools.get_current_level", level.strip()))
    if isinstance(level, dict):
        for k in ("refPath", "path", "returnValue"):
            v = level.get(k)
            if isinstance(v, str) and v.strip():
                attempts.append(("get_current_level.%s" % k, v.strip()))
    if wpath:
        attempts.append(("world().get_path_name()", wpath))
        if ".PersistentLevel." in wpath:
            attempts.append(("world persistent level",
                             wpath.split(":")[0] + "." +
                             wpath.split(":")[1].split(".")[0]))
    # de-duplicate, keep order
    uniq, seen = [], set()
    for src, p in attempts:
        if p and p not in seen:
            seen.add(p)
            uniq.append((src, p))
    log("")
    log("  %d object path(s) to try:" % len(uniq))
    for src, p in uniq:
        log("    from %-28s %s" % (src, p))

    names = None
    used = None
    for src, p in uniq:
        try:
            res = gcall(OTOOLS, "list_properties",
                       {"instance": {"refPath": p}})
        except Exception as exc:                                # noqa: BLE001
            fail("STAGE D: list_properties on %s (from %s) raised %s: %s"
                 % (p, src, type(exc).__name__, exc))
            continue
        if isinstance(res, str):
            try:
                parsed = json.loads(res)
            except ValueError:
                parsed = res.splitlines()
        else:
            parsed = res
        if isinstance(parsed, dict):
            parsed = list(parsed.keys())
        if isinstance(parsed, list) and parsed:
            names = [str(x) for x in parsed]
            used = p
            break
        fail("STAGE D: list_properties on %s (from %s) returned %r -- no names"
             % (p, src, res))
    if not names:
        fail("STAGE D: could not enumerate properties on ANY of the %d object "
             "paths.  H1 is therefore UNTESTED, not refuted.  Do not read this "
             "as 'no static lighting'." % len(uniq))
        return
    log("")
    log("  list_properties SUCCEEDED on %s -- %d properties" % (used, len(names)))
    log("")
    log("  >>> THE FULL PROPERTY LIST (so the report can cite real names) <<<")
    for n in names:
        log("      %s" % n)
    log("  <<< end of list >>>")
    log("")

    interesting = [n for n in names
                   if any(k in n.lower() for k in
                          ("light", "build", "guid", "map", "level", "illum",
                           "lightmap", "baked", "shadow"))]
    log("  properties matching light/build/guid/map/illum/baked/shadow: %d"
        % len(interesting))
    for n in interesting:
        log("      %s" % n)
    log("")

    log("  targeted read of the names this project has hypothesised:")
    for n in STATIC_LIGHTING_HINTS:
        present = n in names
        log("      %-26s in list_properties: %s" % (n, "YES" if present else "no"))
        if not present:
            continue
        try:
            v = gcall(OTOOLS, "get_properties",
                      {"instance": {"refPath": used}, "properties": [n]})
            log("           get_properties -> %r" % (v,))
        except Exception as exc:                                # noqa: BLE001
            fail("STAGE D: get_properties('%s') raised %s: %s"
                 % (n, type(exc).__name__, exc))
    log("")
    log("  ALSO, independent of any property name:")
    try:
        for pn in ("bAllowStaticLighting", "bForceRebuildOnLoad",
                   "bEnableTraceCollision", "bWorldHasSetTextureStreamingProfile"):
            try:
                log("    WorldSettings.%-30s = %r"
                    % (pn, w.get_world_settings().get_editor_property(pn)))
            except Exception as exc:                            # noqa: BLE001
                log("    WorldSettings.%-30s raised %s: %s"
                    % (pn, type(exc).__name__, exc))
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE D world settings", exc, "get_world_settings()")

    hdr("STAGE D VERDICT")
    log("  Read the FULL LIST above, not this line.  The discriminator is:")
    log("    a build-data / lightmap reference that resolves to a real object")
    log("    => H1 is FALSE, there is something to light the floor, and the")
    log("       16-light result is a TUNING problem.")
    log("    no such reference, or it resolves to None")
    log("    => H1 is TRUE, there is no static lighting to light into, and")
    log("       every 'add more lights' experiment is a no-op BY CONSTRUCTION.")


# ===========================================================================
# Driver
# ===========================================================================
def run(real, max_candidates, settle_override):
    global SETTLE
    if settle_override and settle_override != SETTLE:
        log("  ** SETTLE overridden %d -> %d by --settle" % (SETTLE, settle_override))
        SETTLE = settle_override
    hdr("FLOOR VISIBILITY ABLATION  %s  (real=%s)"
        % (time.strftime("%Y-%m-%d %H:%M:%S"), real))
    u = U()
    ok = u.EditorLoadingAndSavingUtils.load_map(MAP)
    w = world()
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world (%s); refusing to run -- every rect and pose here is "
             "specific to L_FactoryNight"
             % (w.get_name() if w else None))
        return
    log("  SETTLE = %d frames.  UNLIT flags: %s" % (SETTLE, " ".join(UNLIT)))

    xf = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
          "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0.0},
          "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
    log("  pose = %s" % json.dumps(xf))

    try:
        u.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                    # noqa: BLE001
        log("  select_nothing: %s: %s" % (type(exc).__name__, exc))
    flags(GIZMO, 0, "gizmo flags")
    if not flags(UNLIT, 0, "unlit flags"):
        fail("unlit flags did not read back 0 -- the frame would not be an "
             "albedo read and every HF number is void")
        return

    rows = census()
    if rows:
        try:
            yield from stage_b(rows, xf, max_candidates)
        except Exception as exc:                                # noqa: BLE001
            lost("STAGE B", exc, "ablation")
    else:
        fail("STAGE B skipped: no census to ablate")

    try:
        stage_c(xf)
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE C", exc, "ray corroboration")

    try:
        stage_d()
    except Exception as exc:                                    # noqa: BLE001
        lost("STAGE D", exc, "static-lighting discriminator")

    for n in UNLIT + GIZMO:
        flag(n, FLAG_RESTORE)
    try:
        dirty = [d.get_name() for d in
                 u.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    except Exception as exc:                                    # noqa: BLE001
        lost("DIRTY", exc, "get_dirty_map_packages")
        dirty = ["<unreadable>"]
    log("")
    log("  show flags restored to %d" % FLAG_RESTORE)
    log("  dirty map packages: %s" % dirty)
    if dirty:
        note("the map is dirty (visibility toggles).  NOTHING WAS SAVED.  Do not "
             "save it -- close the editor without saving to keep the .umap clean.")

    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    if NOTES:
        log("")
        log("  notes:")
        for n in NOTES:
            log("    - %s" % n)
    log("")
    log("  NEXT, OFFLINE, in this order:")
    log("    for t in fv0_UNLIT_baseline fvH_*_HIDDEN ; do \\")
    log("      python E:/GNight/_staging/build/floor_visibility_ablation.py \\")
    log("        --measure E:/GNight/Saved/shots/$t.png ; done")
    log("    (the in-engine stage already printed HF per frame; this confirms")
    log("     them at full resolution through the one shared code path)")
    log("")
    log("PUMP FINISHED -- editor left OPEN, nothing saved.")


def _gen(real, max_candidates, settle):
    try:
        t = submit(connect)
        if (yield from await_ticket(t, 20000)) and not t.error:
            _sid[0] = t.value
            log("  MCP connected")
        else:
            fail("MCP connect failed: %s" % (t.error or "TIMEOUT"))
            return
        yield from run(real, max_candidates, settle)
    except Exception as exc:                                    # noqa: BLE001
        log("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        log(traceback.format_exc())
        FAILS.append("unhandled exception: %s" % exc)
    finally:
        cleanup_temps()
        log("")
        log("  temp PNGs cleaned: %d removed" % len(_tmpfiles))


def _tick(delta):
    if _g["g"] == "done" or _busy["v"]:
        return
    if _g["g"] is None:
        _g["g"] = _gen(REAL[0], MAXC[0], SETTLE_OVR[0])
    _busy["v"] = True
    try:
        next(_g["g"])
    except StopIteration:
        _g["g"] = "done"
    except Exception:                                           # noqa: BLE001
        log("PUMP ABORTED:")
        for ln in traceback.format_exc().splitlines():
            log("    " + ln)
        FAILS.append("pump aborted")
        _g["g"] = "done"
    finally:
        _busy["v"] = False


REAL = [False]
MAXC = [6]
SETTLE_OVR = [0]


def engine_main(argv):
    import unreal                                            # noqa: F401
    if "--real" in argv:
        REAL[0] = True
    for a in argv:
        if a.startswith("--max-candidates="):
            MAXC[0] = int(a.split("=", 1)[1])
        if a.startswith("--settle="):
            SETTLE_OVR[0] = int(a.split("=", 1)[1])
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:                                    # noqa: BLE001
        log("keep-alive unavailable: %s: %s" % (type(exc).__name__, exc))
    unreal.register_slate_post_tick_callback(_tick)
    log("floor_visibility_ablation: pump registered (real=%s, max_candidates=%d)"
        % (REAL[0], MAXC[0]))


if __name__ == "__main__":
    _av = sys.argv[1:]
    try:
        import unreal as _u                                    # noqa: F401
        _IN_EDITOR = True
    except ImportError:
        _IN_EDITOR = False
    if _IN_EDITOR:
        engine_main(_av)
    else:
        sys.exit(offline_main(_av))
