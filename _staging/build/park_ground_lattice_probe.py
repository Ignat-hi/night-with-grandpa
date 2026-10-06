# -*- coding: utf-8 -*-
"""
park_ground_lattice_probe.py -- decide H3 (UV period) vs H2 (screen-space filter)
on the park ground.  It mutates M_Asphalt002 IN-SESSION; see the banner below
before running it in an editor.

Run standalone (self-test only, no engine):
    E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe park_ground_lattice_probe.py

Run for real (editor):
    UnrealEditor.exe NightWithGrandpa.uproject \
        -ExecutePythonScript=E:/GNight/_staging/build/park_ground_lattice_probe.py

===============================================================================
⛔⛔ READ THIS BEFORE YOU RUN IT IN AN EDITOR -- THIS PROBE IS NOT READ-ONLY
⛔⛔ RUN IT IN A THROWAWAY SESSION AND CLOSE THAT SESSION WITHOUT SAVING
===============================================================================
It writes to a live material.  It does so FIVE times:

    set_tiling(rec, base_u * k, base_u * k)   -- once per candidate, x4
        followed by recompile(mat)             -- immediately, every time
    set_tiling(rec, base_u, base_u)            -- back to baseline
        followed by recompile(mat)

⛔ THE GUARD RESTORES THE VALUE.  IT DOES NOT RESTORE THE DIRTY FLAG.
recompile(mat) leaves M_Asphalt002 marked dirty in the editor session with an
IDENTICAL value.  The snapshot/restore pair in the finally block proves the
number came back; nothing in this file can prove the package came back, because
nothing in this file clears it.  The non-destructiveness of this probe rests
ENTIRELY on never calling save, not on the restore -- the restore is a courtesy
to whatever the operator does next, not the safety mechanism.

  CONSEQUENCE, and it is not negotiable: if the operator ends the session with
a "save all", they persist a recompiled M_Asphalt002 package that has never
been saved before.  So:

    * use a THROWAWAY editor session, and
    * CLOSE IT WITHOUT SAVING.  Do not Ctrl+S.  Do not "save all".

The self-test (`python park_ground_lattice_probe.py`, no engine) touches nothing
and is safe to run freely.  dirty_packages() below prints the dirty set at STEP 0
and at STEP 4 so the operator can see the flag this file cannot clear; it is a
best-effort read and says UNVERIFIED if the API is absent, because no editor was
available to prove the route.

===============================================================================
WHAT QUESTION THIS ANSWERS
===============================================================================
The park ground shows a ~10 m lattice. H1 (non-seamless albedo) is REFUTED by
pixel measurement (park_geometry_gap_2026-10-04.md 3.2: the wrap seam is 28%
QUIETER than the texture's own interior neighbour-to-neighbour variation).
Two candidates remain:

  H2  a screen-space filter artifact (TSR / AO / Lumen / shadow).  Has NO
      dependence on the UV period.
  H3  the UV period itself (10.000 m/tile, measured from the .obj).

The discriminator is a RATIO, and it is the reason this file exists:
apply k to the TextureCoordinate tiling, so the effective tile becomes
10.000/k metres, and ask whether the measured lattice MOVES.

  lattice tracks 1/k  ->  H3.  The lattice IS the tile.
  lattice flat        ->  not H3.  Go to the cvar arm.

k = 0.25 is the decisive rung: the tile becomes 40 m and the 36 m walled park
holds 0.90 of one tile, so a lattice that SURVIVES it cannot be the tile.

⛔⛔ AND H1 IS ALREADY DEAD, WHICH CHANGES WHAT A SURVIVING LATTICE MEANS.
The wrap-seam difference against an interior-neighbour control measured
Asphalt002 13.96 vs 19.42 and Concrete 4.92 vs 5.33 -- the seam is QUIETER
than ordinary texel variation, so there is no non-seamless texture to blame
and no UV scale on the material to change: the period IS the mesh UV.
Therefore, if k=0.25 leaves the lattice INTACT, the answer is NOT H3 and NOT
H1.  It is H2.  Go to the cvars -- which is why STEP 3 of the real run exists
and why its result is reported alongside the UV arm.  Do not read a surviving
lattice as "the UV frequency is too high"; read it as "the UV arm is not the
mechanism".

===============================================================================
WHICH ESTIMATOR IS VALID AT WHICH k -- AND WHY THEY DISAGREE AT k=0.25
===============================================================================
⛔ THE TWO ESTIMATORS DO NOT DISAGREE ABOUT THE ANSWER.  THEY DISAGREE ABOUT
WHETHER k=0.25 IS MEASURABLE AT ALL.  Measured on the self-test fixtures:

  tile   nearest-pair (first_line_interval + tile_from_period)
  40 m   23 px -> 37.541 m      6.15% err  (tol 6.52%)  RECOVERED  <-- A NUMBER
  20 m   42 px -> 20.505 m      2.52% err                    RECOVERED
  10 m   86 px ->  9.893 m      1.07% err                    RECOVERED
   4 m  197 px ->  4.001 m      0.01% err                    RECOVERED

  tile   ordinal (fit_depth_family)
  40 m   NO FIT -- n=2 of 2 detected, 0 dropped unresolvable    <-- A NULL
  20 m   20.853 m   4.27% err
  10 m   10.291 m   2.91% err
   4 m    4.048 m   1.21% err

WHEN EACH IS VALID, stated as a precondition rather than a preference:

  NEAREST-PAIR  needs >= 2 detected lines whose interval clears min_gap=4 px.
                Valid at ALL FOUR rungs, including k=0.25.  Its limit at
                k=0.25 is arithmetic, not detection: with one line it returns
                None, and with two its tolerance is already 6.52% because the
                error floor is 1.5/period.  It also CANCELS the shared
                depth-offset bias -- it differences two distances -- which is
                why it beats the fit on every measurable fixture.

  ORDINAL FIT   needs >= 3 RESOLVABLE lines after the cm_per_row resolvability
                gate.  At a 40 m tile the 36 m park holds 0.90 of one tile, so
                there are ZERO tile boundaries in frame and at most two lines
                are detectable: n=2 < 3, so the estimator returns None.  THIS
                IS A NULL BY CONSTRUCTION, NOT A FAILURE.

⛔ SO THE FIT IS NOT ACCURACY-BASED, AND THIS FILE NEVER CLAIMS IT IS.  It
beats the nearest pair on ZERO of the three measurable fixtures (0.01 vs 1.21,
1.07 vs 2.91, 2.52 vs 4.27 percent).  It earns its place for two other reasons:
(a) ROBUSTNESS -- one mis-detected line moves a regression by 1/(n-1), where
the nearest pair would be replaced outright; and (b) it PRODUCES max_sigma,
which the nearest-pair estimator cannot produce at all and which is the only
statistic here that separates a WORLD lattice from a SCREEN-SPACE artifact
(CONTROL A3: world lattices score <= 2.9, artifacts score >= 20).

⛔ THE VERDICT IS THE RATIO, AND THE RATIO IS THE ONLY ADMISSIBLE CONCLUSION.
A ratio cancels a pure scale error; an absolute tile does not.  CONTROL F
measures it: the 10 m / 20 m ratio is 1.32% off at nominal vFOV but degrades
to 16.84% at -5% and 25.41% at -10%, while the ABSOLUTE tile moves by 2.18x
(+10%) and 2.42x (-10%).

⛔⛔ CORRECTED 2026-10-04, BY MEASUREMENT.  That sentence above sat here for
days attributed to NOBODY, and the obvious attribution is WRONG.  CONTROL F now
re-runs BOTH estimators under a perturbed vFOV and reproduces the two figures
on the ORDINAL FIT, not the nearest-pair inversion:

    estimator        +10% vFOV        -10% vFOV
    ordinal fit      2.179x  (~2.18)  0.413x, i.e. 2.419x DOWNWARD  (~2.42)
    nearest pair     0.906x            1.115x          <- neither figure

So "2.18x / 2.42x" is a property of fit_depth_family(), and the -10% term is a
downward magnitude (1/x), not a multiplier.  Quoting either beside a
nearest-pair tile is wrong by a factor of two.  The check is in CONTROL F and it
runs every self-test: if either figure stops reproducing, that control FAILS
rather than letting the sentence stand beside a contradiction.

vFOV = 58.7 deg is UNVERIFIED -- nothing in this project states the editor
viewport FOV.  Therefore:

    * the RATIO verdict (implied tile at k vs 10.000/k) is ADMISSIBLE, because
      the same camera model and the same error apply to every k, and the
      candidates differ by 4.0x and 0.25x -- an order of magnitude outside that
      error band;
    * ANY absolute tile figure is NOT admissible until vFOV is measured.

===============================================================================
THE LATERAL ESTIMATOR IS QUARANTINED, AND THE ARTIFACT SAYS SO OUT LOUD
===============================================================================
CONTROL L measures 18 lines and a 15.7 cm "tile" out of a fixture that has NO
lateral structure at all.  That is a number manufactured from nothing, and it
reads exactly like a finding because it arrives in the same shape as every real
number here.

The fix is a GATE, not a warning label:

  * `lateral_control_status()` BUILDS BOTH FIXTURES AND RUNS BOTH CONTROLS on
    every call, in this process, and caches the answer.  There is no code path
    that reports the channel open without having measured it.
  * It requires BOTH halves.  LAT-POS: a fixture that really does carry a known
    lateral component, which the estimator must recover.  LAT-NEG: the depth
    lattice with no lateral component, which it must leave empty.
  * `--enable-lateral` is an opt-in AND NOT SUFFICIENT.  The flag alone buys
    nothing; both controls must also pass.  That is deliberate -- a gate that
    trusts a flag is bought back the first time someone sets the flag, and no
    control asserts on a quarantined channel, so the suite would stay green.
  * WHEN CLOSED, THE CHANNEL EMITS NO NUMERIC KEY AT ALL.  Not 0.  Not null.
    ABSENT.  Zero is a number, and a 0 under a field named `tile_cm` reads as a
    measurement of zero centimetres.  CONTROL LAT-SILENCE asserts on the
    ABSENCE OF THE KEY and prints the exact notice string.
  * The loud line -- LATERAL_QUARANTINE_NOTICE -- is written into the JSON
    artifact, so the absence is legible in the artifact itself rather than in a
    docstring nobody opens.

The old flat keys (band_tile_cm, band_spacing_px, band_lines, lateral_tile_m)
are GONE from analyse_txt().  A flat key named band_tile_cm is exactly the shape
that let a fabricated 15.7 cm travel through this file unremarked.

===============================================================================
THE STRUCTURED ARTIFACT -- TWO BLOCKS, AND NOTHING ELSE
===============================================================================
`park_ground_lattice_probe.json` (and a separate `_selftest.json`, because one
path means the run that proves the instrument overwrites the record of what it
proved):

    admissible      ONE quantity.  The RATIO.  The vFOV sensitivity figures
                    are NESTED INSIDE the ratio object, so a reader who opens
                    the ratio also opens the reason not to read it as a tile
                    size.
    inadmissible    Everything else, and `why` is a REQUIRED key --
                    `_inadmissible()` RAISES without one, so no inadmissible
                    number can reach the file without the sentence that
                    disqualifies it sitting next to it.

⛔ AND A NOTE ON A BUG THIS SECTION CAUGHT IN ITS OWN AUTHOR.  The cache that
carried CONTROL F's table into the artifact was first written `_F_TABLE[:] = {...}`.
On a dict that does NOT raise -- it inserts a `slice(None, None, None)` KEY, so
every `get()` returned None and the artifact shipped a complete, confidently
formatted sensitivity table beside six nulls.  Measured on this interpreter:

    d = {}; d[:] = {'a': 1}   ->   {slice(None, None, None): {'a': 1}}

A silent no-op that produces confident-looking output is the entire subject of
the quarantine, and the first version of the quarantine's own plumbing was one.
It is now `_F_TABLE.clear(); _F_TABLE.update(...)`, followed by
`require_nonempty(_F_TABLE, ...)`.

⛔⛔ AND A NO-LINES-AT-ANY-k RESULT MEANS "NO LATTICE MEASURABLE".  NEVER "THE
GRID IS FIXED".  A negative measurement cannot distinguish "no artifact" from
"instrument too weak at this k", which is exactly what the k=0.25 null above
demonstrates on a fixture where the lattice is KNOWN to be present.  That zero
is admissible only because CONTROL B proved the instrument on a flat frame
FIRST.

===============================================================================
FIVE THINGS THIS FILE DOES DIFFERENTLY FROM park_uv_swap_probe.py, AND WHY
===============================================================================
Each is a correction to that file, with the measurement that forced it.

1. THE CVAR NAME IT PINS IS THE ONE THAT EXISTS ON THIS BUILD.
   park_uv_swap_probe.py:214 pins "r.AntiAliasingMethod" -- CORRECT, and
   park_uv_swap_probe.py:216 pins "r.DefaultFeature.AutoExposure" -- also
   correct.  Kept.  But the brief for this lane asked for
   "r.DefaultFeature.AntiAliasing", and THE ENGINE SAYS THAT DOES NOT EXIST:

     NightWithGrandpa-backup-2026.10.03-21.51.16.log:3325
       LogBlueprintUserMessages: Warning: Failed to find console variable
       'r.DefaultFeature.AntiAliasing'.

   Six occurrences across six logs (:3325, :3325, :3331, :3354, :3335, :3335).
   Pinning it would have been a SILENT NO-OP -- the exact trap the project
   documents at capture_ground_swap.py:29-30.  So this file pins
   r.AntiAliasingMethod and READS IT BACK.

   Likewise "r.AmbientOcclusionMethod" (also requested) has ZERO occurrences
   in 35 MB of this build's logs, while "r.DefaultFeature.AmbientOcclusion"
   is set from config 39 times.  Absence of a string is NOT proof a cvar is
   missing -- nobody ever typed it -- so this file PROBES BOTH SPELLINGS at
   runtime and reports which one took, instead of assuming either.

   The shipped values this neutralises, counted across all 39 logs on disk:
     r.AntiAliasingMethod            = 4      (TSR)
     r.TemporalAA.Upsampling         = 1
     r.DefaultFeature.AmbientOcclusion = 1
     r.DefaultFeature.AutoExposure   = 1
     r.Lumen.FinalGatherMethod       = 1
     r.Lumen.Reflections.Allow       = 1
   TSR at 4 is the reason capture_ground_swap.py:22-30 recorded a FAKE
   lattice off a one-frame-into-TSR capture.

2. IT MEASURES BOTH LATTICE COMPONENTS.
   park_uv_swap_probe.py:303-325 (luma_rows) emits ONE MEAN LUMA PER ROW.
   A ground-plane tile has lines of constant world-Y (horizontal in frame)
   AND lines of constant world-X (vertical in frame).  Averaging across x
   DESTROYS the vertical component exactly -- it is the mean of a stripe
   pattern, which is the stripe pattern's DC term.  So that instrument is
   structurally blind to half the artifact.  This file takes a ROW profile
   (depth lines) AND a COLUMN profile (lateral lines) and reports both.

3. THE COMPARISON IS CALIBRATED, NOT A RAW PIXEL RATIO.
   park_uv_and_lamps_2026-10-04.md 1.4 predicts "period(0.25) ~= 4 x
   period(1.00)".  THAT IS WRONG, and it is wrong for a geometric reason: the
   screen-space spacing of a ground lattice is NOT proportional to its world
   size, because of perspective foreshortening.  The adjacent-line spacing
   collapses roughly as 1/m for the m-th pair.  Measured for this camera
   (eye 164 cm, pitch 22 deg down, 58.7 deg vertical FOV, 1080 px tall):

     tile 10 m -> nearest pair  10..20 m -> 85.1090 px   <-- WAS WRONG: 50.7
     tile 20 m -> nearest pair  20..40 m -> 43.0520 px
     tile 40 m -> nearest pair  40..80 m -> 21.5892 px     <-- SMALLER, not 4x
     tile  4 m -> nearest pair   4.. 8 m -> 197.0219 px

   ⛔⛔ CORRECTED 2026-10-04.  THE 10 m ROW ABOVE WAS WRONG BY 1.68x.  It
   read "50.7 px".  predicted_px(k, 1080) returns 85.1090; 50.7/85.1090 = 0.596.  The other three rows were right to 1.7%, 0.4% and 0.1%, so a table wrong in exactly its most quotable row is worse than no table -- it gets read selectively.  FIXED 2026-10-04.

   ⛔ QUOTE THE RUNTIME LINE, NEVER THAT TABLE.  The self-test prints all four live from predicted_px(); _staging/build/park_ground_lattice_probe.txt carries "k=1.0tile= 10.00 m  predicted nearest pair = 85.1 px" and "k=0.25  tile= 40.00 m  predicted nearest pair = 21.6 px" -- that file is REWRITTEN on every run, so match the text.  Research/park_props_and_lamps_2026-10-04.md:540-541 measured the same 85.11 / 21.59 independently from the extracted pure-math functions.

   So k=0.25 SHRINKS the screen period by ~3.9x (85.109 -> 21.589) while the world tile grows 4x.  A raw pixel ratio would read that backwards.  This file therefore
   INVERTS the camera model: given a measured screen period it recovers the
   implied WORLD TILE IN METRES, and compares THAT against 10.000/k.  The
   verdict is a ratio of two lengths, both in the same units.

4. IT TRIMS THE SKY OUT OF THE STRIP.
   At pitch 22 deg with a 58.7 deg vertical FOV the horizon sits at
   f = 0.5 + 22/58.7 = 0.8748 of frame height.  park_uv_swap_probe.py:303
   samples f in [0.45, 1.00], so the top 12.5% of its "ground strip" is SKY
   -- a smooth bright gradient appended to a periodic profile, which biases
   the mean and adds spurious long-lag correlation.  This file clips the
   strip at f = 0.86, safely below the horizon.

5. ⛔ IT DOES NOT AUTOCORRELATE THE DEPTH COMPONENT AT ALL.
   Autocorrelation assumes the signal REPEATS at some lag.  The depth lattice
   is a CHIRP: its screen signature decays (86, 28, 14, 9, 7 px for a 10 m
   tile) and never repeats.  CONTROL E measures the consequence: the best
   autocorrelation peak sits at lag 6 px, 93% away from the true period, and
   inverting it yields nothing at all.  A zero there would have been reported
   as "no lattice measurable" -- a clean, confident, wrong answer.

   The replacement is fit_depth_family(): locate the LINES (positions, not
   periods), convert each to a world distance with the camera model, and
   regress distance on line ordinal.  A perspective lattice is periodic in
   WORLD distance and a chirp in SCREEN rows, so the regression slope IS the
   tile, in closed form, with a misfit attached.  It also produces max_sigma,
   which separates a world lattice from a screen-space artifact (CONTROL A3)
   and which no nearest-pair measurement can produce at all.

===============================================================================
NON-DESTRUCTIVE BY CONSTRUCTION
===============================================================================
  * The ONLY mutation is a float UPROPERTY (UTiling/VTiling) on the
    MaterialExpressionTextureCoordinate node of M_Asphalt002.  It is
    snapshotted before ANY change, restored in a finally block, and READ
    BACK afterwards.  A read-back that does not match prints RESTORE FAILED
    and the report is marked untrustworthy.
  * The mesh's material SLOT array is snapshotted too, and compared at the
    end, so "no material was permanently changed" is a checked claim.
  * NEVER calls AssetTools.write_file on a .uasset.  NEVER saves the level.
    write_file is used ONLY for .txt (an accepted extension), because the
    capture payload is base64 and must not be a .uasset.
  * base64 NEVER appears in any output.  A say() guard refuses to print any
    string longer than 400 chars, so a full payload cannot leak into a log.
  * If there is not exactly ONE identifiable TextureCoordinate node it
    ABORTS BEFORE ANY MUTATION.  A probe that cannot prove which node it
    edited cannot promise to restore it.
  * If no MaterialEditingLibrary enumerator exists it ABORTS rather than
    guess a route.  connect_material_expressions returns a bare False on a
    pin-name miss with no diagnostic (art_pass_park_v2.py:2003-2005).

===============================================================================
EXPOSURE -- AND WHY THE RAMP IS THE PRIMARY MECHANISM
===============================================================================
CaptureViewport renders ONE frame before the eye adapts.  This project has
already produced a false verdict from exactly that
(AGENTS.md 3 trap 4: the bogus "86.7% pure black sky"; and
capture_ground_swap.py:11-13).

  SETTLE = 6 captures per frame, 0.7 s apart, ONLY THE LAST IS KEPT, and the
  WHOLE payload-size ramp is printed (capture_ground_swap.py:268-269).
  settled = series[-1] == series[-2] == series[-3];  an unsettled frame is
  not used.
  NEAR_BLACK_MEAN = 8.0 gate (capture_ground_swap.py:271): per
  docs/topic/tooling-contracts.md 5 an odd capture is a camera bug until
  proven otherwise.

  The divisor in the luma mean is 1000, NOT 300.  Rec.601 weights
  (299+587+114) sum to 1000.  Dividing by 300 inflates the mean 3.33x, which
  the autocorrelation cannot see (it normalises by variance) but which is
  SILENTLY FATAL to a near-black gate: a genuinely near-black frame at 2.5
  reads 8.3 and passes as "not near black".  park_uv_swap_probe.py's own
  self-test caught this live (it printed lum_mean=357.63 on an 8-bit frame
  whose true mean was ~107).  The control below asserts the divisor.

===============================================================================
SELF-TEST -- EIGHT CONTROLS.  RUN THEM; THE LAST FOUR ARE WHY THE FIRST FOUR
CAN BE BELIEVED
===============================================================================
  A   NEAREST-PAIR INVERSION.  Plant a synthetic depth lattice of a KNOWN
      world tile, measure its screen period, invert the camera model, require
      the implied tile back.  Tolerance is 1.5/period, because that estimator
      cannot beat half a row of quantisation on the separation.
  A2  ⭐ THE CHIRP-SURVIVING ESTIMATOR.  The same four fixtures through
      fit_depth_family(), which assumes no periodicity anywhere.  Prints the
      chirp's screen intervals, the world distances, cm-per-row, the
      sigma-normalised residuals, and max_sigma.  This is the control that
      licenses replacing autocorrelation.
  A3  ⭐ THE NEGATIVE CONTROL for max_sigma.  The same estimator on a
      constant-PIXEL-pitch line set -- what a screen-space artifact IS.  It
      scores 20-90 where world lattices score 2.1-2.9.  A statistic with no
      known bad value is not a test.
  B   KNOWN POSITIVE + ZERO.  A flat frame MUST return no peaks and no lines.
      This is the control that makes every "no lattice measurable" in the real
      run admissible; without it a broken instrument reports its own failure as
      a clean result.
  C   LATERAL BLINDNESS.  A frame with VERTICAL stripes only: the row profile
      finds the brightness RAMP, the column band recovers the stripe period
      exactly.  Proves the row-only instrument of park_uv_swap_probe.py could
      not have seen half the artifact, and that the column estimator is
      load-bearing rather than decorative.
  D   THE WHOLE HOST PATH.  base64 .txt -> PNG -> analyse_txt, end to end,
      because that is the route the real verdict runs on.  Also PRINTS THE
      MEASURED MINIMUM LINE WIDTH of the fixture -- instrument defect 5 was a
      0.17 px control line, and a fixture whose width is claimed in a comment
      instead of measured has the same defect quieter.
  E   AUTOCORRELATION'S DISQUALIFICATION, measured against the known answer
      rather than against an arbitrary score threshold.  It peaks 93% away
      from the true period.
  F   THE ERROR BUDGET.  The verdict is a RATIO, so the ratio is what gets
      perturbed.  Nominal 1.3%, degrading to 17-25% at a 5-10% vFOV error --
      and vFOV is UNVERIFIED.  Consequence stated in the output: the ratio
      verdict is admissible, an absolute tile is NOT.
  ⛔ L  ADDED 2026-10-04.  THE LATERAL CHANNEL'S FALSE POSITIVE, MEASURED.
      CONTROL B proves the column profile returns 0 lines on a frame uniform in
      BOTH axes.  It does NOT prove the null for the case that matters: a frame
      carrying a DEPTH lattice and NO lateral one.  Measured on exactly that
      fixture, the lateral estimator returns 18 lines and a 15.7 cm "tile".
      ⛔ THIS IS NO LONGER A LABEL ON AN OUTPUT -- THE CHANNEL IS GATED SHUT.
      Since 2026-10-04 it emits NO numeric key at all when quarantined, its
      notice is written into the JSON artifact, and two new controls police the
      gate: LAT-POS (a fixture that really does carry a known lateral component,
      which the estimator must recover) and LAT-SILENCE (proof that a closed
      gate emits the ABSENCE of a number, not a zero).  See "THE LATERAL
      ESTIMATOR IS QUARANTINED" above.  CONTROL L PRINTS the false positive
      every run, because a quarantine that cannot be observed is a promise.
  ⛔ LAT / LAT-SILENCE  the gate itself.  LAT-POS is the positive control the
      brief requires; LAT-SILENCE asserts that with the gate CLOSED the channel
      emits no numeric key.  Passing `--enable-lateral` does NOT open the
      channel unless both controls pass in the same process.

===============================================================================
CITATIONS (file:LINE, re-read while writing)
===============================================================================
  _staging/build/ingest_gap_props.py:65-67   UFbxFactory accepts .obj/.fbx
  _staging/build/art_pass_park_v2.py:226-228 FAMILY A, metres, scale 100
  _staging/build/art_pass_park_probe.json:1404-1407  the ground's one slot
  _staging/build/factory_verify.py:77         REF_CAPSULE_CM = 164.0
  _staging/build/art_pass_park.py:693         park is 36 x 26.5 m
  _staging/build/capture_ground_swap.py:268-271  SETTLE / gap / NEAR_BLACK
  _staging/build/capture_ground_swap.py:324-329  all six annotations keys
  _staging/geo/SM_Ground_Park_Geo.obj         U span 12 over 120 m = 10.000 m
"""

import base64
import datetime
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

# ============================================================== configuration
try:
    import unreal                                              # noqa: F401
    IN_EDITOR = True
except ImportError:
    unreal = None
    IN_EDITOR = False

MODE = "REAL" if IN_EDITOR else "DRY"

SHOTS = r"E:\GNight\Saved\shots"
# TWO report paths, not one.  They used to share REPORT, which meant a
# `--analyse` pass overwrote the self-test receipt with an empty "0 captures"
# page -- so the run that PROVES the instrument destroyed the evidence for it.
# A receipt that a later command can delete is not a receipt.
REPORT = r"E:\GNight\_staging\build\park_ground_lattice_probe.txt"
REPORT_ANALYSE = r"E:\GNight\_staging\build\park_ground_lattice_probe_analyse.txt"
# Same rule applied to the STRUCTURED artifact.  The self-test writes its own
# JSON, for the same reason it writes its own txt: one path means the run that
# proves the instrument overwrites the record of what it proved.
JSON_ARTIFACT = r"E:\GNight\_staging\build\park_ground_lattice_probe.json"
JSON_ARTIFACT_SELFTEST = \
    r"E:\GNight\_staging\build\park_ground_lattice_probe_selftest.json"

MCP = "http://127.0.0.1:8000/mcp"
PROTO = "2025-06-18"
TSET = "EditorToolset.EditorAppToolset"
ASSET_TOOLS = "editor_toolset.toolsets.asset.AssetTools"
TIMEOUT = 150

# ---- THE GROUND.
# _staging/geo/SM_Ground_Park_Geo.obj, measured from bytes:
#   verts=4225 vt=4225 faces=8192  X=120.000
#   U min=-5.5  U max=6.5  U SPAN=12  ->  120.000/12 = 10.000000 m per tile
GROUND_MESH = "SM_Ground_Park_Geo"
GROUND_MESH_PATH = "/Game/Art/Park/SM_Ground_Park_Geo"
GROUND_MAT = "/Game/Art/AC_Asphalt002/M_Asphalt002"
# _staging/build/art_pass_park_probe.json:1404-1407
#   "mesh_slots": {"/Game/Art/Park/SM_Ground_Park_Geo":
#                  ["/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002"]}
TILE_M = 10.0
PARK_W_M = 36.0                    # art_pass_park.py:693
PARK_D_M = 26.5                    # art_pass_park.py:693

# ---- THE CAMERA MODEL.  Used both to place synthetic lines and to invert a
# ---- measured period back to a world tile size.
EYE_CM = 164.0                     # factory_verify.py:77 REF_CAPSULE_CM
PITCH_DOWN_DEG = 22.0              # looking DOWN by this much
VFOV_DEG = 58.7                    # ASSUMPTION -- see UNVERIFIED note below
HFOV_DEG = 88.9                    # derived: 2*atan(tan(VFOV/2)*16/9)
HORIZON_F = 0.5 + PITCH_DOWN_DEG / VFOV_DEG      # 0.8748
STRIP_LO_F = 0.42                  # frame fraction from BOTTOM
STRIP_HI_F = 0.86                  # clipped below the horizon (was 1.00)
COL_LO_F = 0.30
COL_HI_F = 0.70

# UNVERIFIED: the 90 deg horizontal FOV is an ASSUMPTION.  Neither
# factory_verify.py nor capture_ground_swap.py states the editor viewport
# FOV, and park_uv_and_lamps_2026-10-04.md 4.2 lists it as open.  It is the
# single largest error term in the inversion, so the report prints it and
# the verdict is stated as a RATIO (which cancels a pure scale error) rather
# than as an absolute tile size.

# ---- THE CANDIDATES.
CANDIDATES = [
    ("baseline_1.00", 1.00, "as authored: 10.0 m tile, 3.6 repeats across the park"),
    ("ctrl_0.25", 0.25, "40.0 m tile -- the 36 m park holds 0.90 of ONE tile. "
                        "A lattice that survives this cannot be the UV period."),
    ("coarse_0.50", 0.50, "20.0 m tile -- 1.8 repeats. Should collapse toward "
                         "one faint transition."),
    ("dense_2.50", 2.50, "4.0 m tile -- 9.0 repeats, 2.5x DENSER. Moves the "
                         "spacing the OPPOSITE way, which is what makes the "
                         "ratio test two-signed."),
]

SETTLE = 6                         # capture_ground_swap.py:268
SETTLE_GAP_S = 0.7                 # capture_ground_swap.py:269
NEAR_BLACK_MEAN = 8.0              # capture_ground_swap.py:271
LUMA_DIVISOR = 1000                # Rec.601 sums to 1000 -- NOT 300

# ---- A CONTROL FIXTURE'S LINE MUST BE AT LEAST THIS MANY ROWS WIDE.
# Instrument defect 5 was a synthetic line 0.17 px wide at 20 m that fell
# BETWEEN two rows, so the self-test's own fixture was sub-pixel and its
# controls proved nothing.  One row of depth at 20 m is ~23 cm, so a 4 cm line
# is 0.17 px.  The fixture now marks a line whenever its distance to the
# nearest tile multiple is under MIN_LINE_ROWS rows' worth of depth, and
# CONTROL D PRINTS THE MEASURED RUN-LENGTH of every line it drew, so the "at
# least 2 px" claim is a measurement and not an assertion.
MIN_LINE_ROWS = 2.0

# ---- THE LATERAL (COLUMN) FIT IS EVALUATED IN A NARROW DEPTH BAND, at a
# ---- stated reference distance, instead of over the whole strip.
# Averaging a column profile over 3 m .. 108 m of depth averages a quantity
# whose screen spacing varies ~30x across the range.  That is the SAME disease
# as averaging rows over the strip, one axis over: a chirp averaged into its
# own envelope.  So the lateral estimator is measured in a band and reports the
# depth it was measured at.
REF_BAND_F = 0.62                  # frame fraction from the BOTTOM
REF_BAND_HALF_F = 0.05             # +/- so the band is 10% of frame height

# ============================================================================
# ⛔⛔ THE LATERAL ESTIMATOR IS QUARANTINED.  OFF BY DEFAULT.
# ============================================================================
# MEASURED, 2026-10-04, and reproduced by CONTROL L in this file: on the 10 m
# DEPTH lattice -- a fixture whose bright lines are of constant world-Y and
# therefore HORIZONTAL in frame, so it has NO lateral component by
# construction -- the lateral channel returns 18 lines and a 15.7 cm "tile".
# Eighteen lines and a tile size, out of a frame that contains neither.  That
# is not a noisy measurement.  It is a number manufactured out of nothing,
# and it is dangerous for exactly one reason: it arrives in the same shape as
# every real number this file prints.  A reader has no way to tell it apart
# from a measurement except by having read a comment.
#
# ⛔ THE GATE HAS TWO CONDITIONS AND BOTH MUST HOLD.  The flag alone buys
# nothing, and that is the whole design:
#     1. an explicit opt-in flag on the command line, AND
#     2. lateral_control_status() -- which BUILDS THE FIXTURES AND RUNS THE
#        CONTROLS, at run time, in this process, on every call -- must report
#        the positive control passed AND the negative control null.
# Condition 2 is what stops the obvious failure: someone re-enables the flag
# next month, the suite stays green because no control asserts on a quarantined
# channel, and the 15.7 cm is back with nobody having decided anything.
LATERAL_OPT_IN_FLAG = "--enable-lateral"
LATERAL_OPT_IN = LATERAL_OPT_IN_FLAG in sys.argv
# The exact string the brief requires, so a grep for it finds the artifact and
# not only this comment.
LATERAL_QUARANTINE_NOTICE = ("QUARANTINED: lateral estimator disabled; "
                            "the fixture has no lateral structure")
# WHY IT IS QUARANTINED AND NOT DELETED, restated where the gate is read:
# deleting it would also delete CONTROL L's ability to MEASURE the false
# positive, and a quarantine that cannot be observed is a promise.
LATERAL_WHY_QUARANTINED = (
    "CONTROL L measures 18 lines and a 15.7 cm tile from a fixture with no "
    "lateral structure, so the channel manufactures a number from nothing. "
    "Closing it needs a fixture with a KNOWN lateral component that the "
    "estimator recovers (CONTROL LAT-POS) and a depth-only fixture it leaves "
    "empty (CONTROL LAT-NEG). Both are run below; while either fails, this "
    "channel emits nothing at all -- not zero, ABSENT.")

# ---- THE CAPTURE CONTRACT, enforced rather than described.
# AssetTools.write_file accepts only these extensions; .uasset is NOT one of
# them, which is why the base64 payload is a .txt and why the probe can write a
# capture at all without touching an asset.  The guard below makes it
# impossible for a future edit to route a payload to a .uasset/.umap by
# accident, and the level is never saved anywhere in this file.
ALLOWED_WRITE_EXT = (".csv", ".html", ".json", ".md", ".py", ".txt")
CLASS_REF = "/Script/Engine.StaticMeshActor"
# ALL SIX keys are mandatory (capture_ground_swap.py:324-329).
ANNOT = {"gridSpacing": 100, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0, "classFilter": {"refPath": CLASS_REF},
         "maxLabels": 0}

CAM = {"location": {"x": 0.0, "y": -6000.0, "z": EYE_CM},
       "rotation": {"pitch": -PITCH_DOWN_DEG, "yaw": 0.0, "roll": 0.0},
       "scale": {"x": 1, "y": 1, "z": 1}}

# ---- THE CVARS.  Every entry is (names_to_try, wanted_value, why).
# ---- Names are PROBED and READ BACK; a pin that does not take is reported,
# ---- never assumed.  See the header, item 1.
CVAR_PINS = [
    (["r.AntiAliasingMethod"], 0,
     "shipped value 4 = TSR; the one-frame-into-TSR fake lattice lives here"),
    (["r.TemporalAA.Upsampling"], 0, "shipped value 1"),
    (["r.DefaultFeature.AutoExposure"], 0,
     "shipped value 1; belt-and-braces, the settle ramp is the real gate"),
    (["r.DefaultFeature.AmbientOcclusion", "r.AmbientOcclusionMethod"], 0,
     "AO is a SPATIAL filter: it bands. Probe both spellings, report which."),
    (["r.ScreenPercentage"], 100.0,
     "any fractional percentage resamples and can manufacture a lattice"),
    (["r.MotionBlur"], 0, "temporal smearing of a periodic signal"),
    (["r.DefaultFeature.MotionBlur"], 0, "5.x spelling of the above"),
    (["r.DepthOfField"], 0, "a defocused ground reads as one smooth band"),
    (["r.DefaultFeature.DepthOfField"], 0, "5.x spelling of the above"),
    (["r.DefaultFeature.AntiAliasing"], None,
     "PROBE ONLY, expect NOT FOUND -- the engine warns it does not exist"),
]
# The H2 arm: UV-INDEPENDENT filters, changed with the UV held at baseline.
# If the lattice is one of THESE, it vanishes here and the UV arm is a
# red herring.  Changed only in the cvar arm; restored in the finally block.
CVAR_H2_ARM = [
    (["r.Lumen.FinalGatherMethod"], 0, "shipped value 1"),
    (["r.Lumen.Reflections.Allow"], 0, "shipped value 1"),
    (["r.Lumen.ScreenProbeGather.DownsampleFactor"], 16,
     "informational; Lumen is being reduced, not reconfigured"),
    (["r.Shadow.Virtual.Enable"], 0,
     "0 hits in all logs: UNVERIFIED whether it exists. Probe, do not assume."),
]

_lines = []
_RID = [1000]
# CONTROL F's measured vFOV error budget, kept so the JSON artifact can carry
# the numbers THIS PROCESS computed instead of re-deriving or quoting them.
_F_TABLE = {}
# ⛔ AND HERE IS WHY IT IS NOT WRITTEN WITH `_F_TABLE[:] = {...}`.  That idiom
# works on a list.  On a DICT it does NOT raise -- it inserts a
# `slice(None, None, None)` KEY and leaves every real key absent, so every
# `get()` returns None and the artifact ships a full measured table with six
# nulls beside it.  Measured on this interpreter, not theorised:
#     d = {}; d[:] = {'a': 1}   ->  {slice(None, None, None): {'a': 1}}
# A silent no-op that produces confident-looking output is the entire subject of
# this file's quarantine, and the first version of this cache was one.


def say(m=""):
    """Append to the report.  REFUSES to print a base64-sized string: a full
    capture payload is not loadable in context and has no business in a log."""
    s = str(m)
    if len(s) > 400:
        s = s[:180] + " ...[TRUNCATED, %d chars]... " % len(s) + s[-60:]
    _lines.append(s)
    try:
        unreal.log("[PGL] " + s)
    except Exception:                                          # noqa: BLE001
        pass
    # --analyse writes its own file so it cannot overwrite the self-test
    # receipt.  A run that destroys its own evidence is worse than no run.
    dest = REPORT_ANALYSE if "--analyse" in sys.argv else REPORT
    try:
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                   # noqa: BLE001
        print("could not write the report: %s: %s" % (type(exc).__name__, exc))


# ================================================================== loudness
class ControlFailure(Exception):
    """A control could not be EVALUATED.  Raised, never returned.

    Deliberately NOT a boolean.  `return False` and `return True` are the same
    call site and the reader of a 4,000-line self-test cannot tell them apart
    without looking; an exception names itself in the traceback."""


def require_nonempty(seq, what, control):
    """Refuse to score a control whose fixture or sample set is EMPTY.

    ⛔ WHY THIS EXISTS.  `if not lines: pass` is the shape of a control that
    certifies nothing: an empty array, an exception swallowed upstream, and a
    genuine zero are indistinguishable at the point of use, and all three print
    the same PASS.  This project has already paid for exactly that: an API
    returned one slot PER PIN, so reading len() as a connected-count made every
    value read dead, and the instrument reported health while measuring nothing.

    A count of 0 that came from an empty array or a caught exception is NOT a
    result.  It is the absence of one, and the difference is the whole point.

    Returns n so a caller can use it inline."""
    n = 0 if seq is None else (len(seq) if hasattr(seq, "__len__") else 1)
    if n <= 0:
        raise ControlFailure(
            "ZERO-FOUND %s (n=%d) in CONTROL %s -- REFUSING TO SCORE IT. An "
            "empty array, a swallowed exception and a genuine zero are the same "
            "sentence at the point of use, and only the third is a result. A "
            "control that cannot see its own fixture must FAIL loudly, not "
            "pass vacuously." % (what, n, control))
    return n


def control(name, fn):
    """Run one control.  Returns (passed, note).  A ControlFailure is a FAIL,
    printed with its reason -- never an exception that unwinds the self-test
    and leaves a truncated receipt on disk (a receipt you cannot finish
    reading is not a receipt)."""
    try:
        return bool(fn()), ""
    except ControlFailure as exc:
        return False, "FAIL (zero-found / could not evaluate): %s" % exc
    except Exception as exc:                                    # noqa: BLE001
        return False, "FAIL (raised %s: %s)" % (type(exc).__name__, exc)


# ============================================================ camera geometry
# The three functions below take the camera constants as DEFAULT ARGUMENTS
# rather than reading globals inside the body.  That is a mechanical change
# with no effect on any call site (the defaults are bound to the same module
# constants), and it is what lets CONTROL F re-run the estimator under a
# perturbed VFOV.  VFOV is the single largest UNVERIFIED term in the whole
# probe -- no script in this project states the editor viewport FOV -- so the
# probe has to be able to MEASURE its own sensitivity to it instead of writing
# "the verdict is a ratio, trust me" in a comment.
def row_fraction_at_distance(d_cm, vfov=VFOV_DEG, pitch=PITCH_DOWN_DEG,
                             eye=EYE_CM):
    """Frame fraction from the BOTTOM at which ground distance d_cm appears."""
    if d_cm <= 0.0:
        return 0.0
    theta = math.degrees(math.atan(eye / d_cm))      # below the horizon
    return 0.5 + (pitch - theta) / vfov


def distance_at_row_fraction(f, vfov=VFOV_DEG, pitch=PITCH_DOWN_DEG,
                             eye=EYE_CM):
    """Inverse of row_fraction_at_distance.  Returns INF above the horizon."""
    theta = pitch - (f - 0.5) * vfov
    if theta <= 0.05:
        return float("inf")
    return eye / math.tan(math.radians(theta))


def fundamental_px_for_tile(tile_m, height_px, max_lines=400, vfov=VFOV_DEG,
                            pitch=PITCH_DOWN_DEG, eye=EYE_CM):
    """The screen period a ground lattice of `tile_m` would show, in px.

    The autocorrelation's fundamental is the WIDEST adjacent-line spacing,
    which is the nearest pair (tile_m .. 2*tile_m); every later pair is
    narrower because of foreshortening.  Returns None when fewer than two
    lines land inside the visible strip, because then there IS no period to
    measure and the honest answer is 'not measurable', not a number.

    ⛔ vfov/pitch/eye ARE PARAMETERS, added so CONTROL F can perturb the single
    largest UNVERIFIED input in this file and MEASURE the absolute-tile
    sensitivity instead of asserting it in prose.  Defaults are bound to the
    same module constants, so every existing call site is unchanged."""
    t_cm = tile_m * 100.0
    best = None
    for m in range(1, max_lines + 1):
        d1, d2 = m * t_cm, (m + 1) * t_cm
        f1, f2 = row_fraction_at_distance(d1, vfov=vfov, pitch=pitch, eye=eye), \
            row_fraction_at_distance(d2, vfov=vfov, pitch=pitch, eye=eye)
        if f2 > STRIP_HI_F:
            break
        if f1 < STRIP_LO_F and m > 1:
            continue
        sep = (f2 - f1) * height_px
        if sep <= 0.0:
            continue
        if best is None or sep > best:
            best = sep
    return best


def tile_from_period(period_px, height_px, lo_m=0.5, hi_m=60.0, vfov=VFOV_DEG,
                     pitch=PITCH_DOWN_DEG, eye=EYE_CM):
    """Invert the camera model: measured screen period -> implied world tile.

    fundamental_px_for_tile is strictly DECREASING in tile_m (a bigger world
    tile pushes the nearest line farther away and foreshortens it), so a plain
    bisection is exact to the tolerance and needs no gradient.

    The bracket is DISCOVERED by scanning, not assumed.  Above roughly 54 m
    the second lattice line falls outside the strip, so
    fundamental_px_for_tile returns None and a hardcoded upper bracket
    silently poisons the whole inversion -- which is exactly what happened on
    the first CONTROL A run (every tile came back as 'inverted -1.000 m').
    The caller is told None rather than a wrong number."""
    if period_px is None or period_px <= 0.0 or height_px <= 0:
        return None
    target = float(period_px)
    vals, t, n = [], lo_m, 0
    while t <= hi_m and n < 400:
        v = fundamental_px_for_tile(t, height_px, vfov=vfov, pitch=pitch, eye=eye)
        if v is not None:
            vals.append((t, v))
        t *= 1.05
        n += 1
    if len(vals) < 2:
        return None
    if target > vals[0][1] or target < vals[-1][1]:
        return None                        # outside the measurable range
    a, b = vals[0][0], vals[-1][0]
    for _ in range(60):
        mid = 0.5 * (a + b)
        v = fundamental_px_for_tile(mid, height_px, vfov=vfov, pitch=pitch,
                                    eye=eye)
        if v is None:
            return None
        if v > target:
            a = mid                         # period too wide -> tile too small
        else:
            b = mid
    return 0.5 * (a + b)


def predicted_px(k, height_px, vfov=VFOV_DEG, pitch=PITCH_DOWN_DEG, eye=EYE_CM):
    """Screen period predicted for candidate k (tile = TILE_M/k)."""
    return fundamental_px_for_tile(TILE_M / k, height_px, vfov=vfov,
                                   pitch=pitch, eye=eye)


# ============================================================ PNG codec (pure)
def decode_png(data):
    """Minimal 8-bit RGB/RGBA non-interlaced PNG -> (w, h, nch, rows).

    Returns (None, reason) instead of raising: a decoder that throws turns a
    capture problem into a crashed run, which is how a partial pass reads as
    a total one."""
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None, "not a PNG (bad signature)"
    pos, idat, w, h, depth, ctype, interlace = 8, [], 0, 0, 0, 0, 0
    try:
        while pos < len(data):
            ln = struct.unpack(">I", data[pos:pos + 4])[0]
            typ = data[pos + 4:pos + 8]
            body = data[pos + 8:pos + 8 + ln]
            if typ == b"IHDR":
                w, h, depth, ctype, _cm, _fl, interlace = struct.unpack(
                    ">IIBBBBB", body)
            elif typ == b"IDAT":
                idat.append(body)
            elif typ == b"IEND":
                break
            pos += 12 + ln
    except Exception as exc:                                   # noqa: BLE001
        return None, "chunk walk failed: %s: %s" % (type(exc).__name__, exc)
    if depth != 8 or ctype not in (2, 6) or interlace != 0:
        return None, ("unsupported PNG: depth=%s colortype=%s interlace=%s "
                      "(this decoder handles 8-bit RGB/RGBA non-interlaced)"
                      % (depth, ctype, interlace))
    nch = 3 if ctype == 2 else 4
    try:
        raw = zlib.decompress(b"".join(idat))
    except Exception as exc:                                   # noqa: BLE001
        return None, "zlib: %s: %s" % (type(exc).__name__, exc)
    stride = w * nch
    if len(raw) < (stride + 1) * h:
        return None, "short raw stream: %d bytes for %dx%d" % (len(raw), w, h)
    rows, prev, off = [], bytearray(stride), 0
    for _y in range(h):
        ft = raw[off]
        line = bytearray(raw[off + 1:off + 1 + stride])
        off += 1 + stride
        if ft == 1:
            for i in range(nch, stride):
                line[i] = (line[i] + line[i - nch]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - nch] if i >= nch else 0
                c = prev[i - nch] if i >= nch else 0
                b = prev[i]
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        elif ft != 0:
            return None, "unknown PNG filter type %d on some row" % ft
        rows.append(line)
        prev = line
    return (w, h, nch, rows), None


def encode_png(w, h, rows_rgb):
    """Inverse of decode_png, used only by the self-test."""
    raw = bytearray()
    for r in rows_rgb:
        raw.append(0)
        raw.extend(r)

    def chunk(t, d):
        return (struct.pack(">I", len(d)) + t + d
                + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


# ================================================================== profiles
def strip_rows(h):
    """Array row range for the ground strip, given a frame height.

    CONVENTION, and it is the thing that broke CONTROL A on its first run:
    every camera-model fraction in this file is measured from the BOTTOM of
    the frame, but a decoded PNG stores row 0 at the TOP.  So the slice has
    to be FLIPPED.  park_uv_swap_probe.py:303-325 mixes the two freely and
    calls the result "bottom-anchored".

    STRIP_LO_F..STRIP_HI_F in f-from-bottom is [0.42, 0.86], which for this
    camera is a ground depth of 3.26 m .. 108 m -- wide enough to hold many
    10 m periods, and clipped below the horizon at f = 0.8748 so no sky is
    mixed into a periodic profile."""
    return int(h * (1.0 - STRIP_HI_F)), int(h * (1.0 - STRIP_LO_F))


def row_profile(img, lo_f=STRIP_LO_F, hi_f=STRIP_HI_F, x0f=COL_LO_F, x1f=COL_HI_F):
    """Mean luma per frame ROW, over the ground strip.

    This sees the lines of constant world-Y (horizontal in frame)."""
    w, h, nch, rows = img
    ya, yb = strip_rows(h)
    xa, xb = int(w * x0f), int(w * x1f)
    out = []
    for y in range(ya, yb):
        r = rows[y]
        acc, n = 0, 0
        for x in range(xa, xb):
            i = x * nch
            acc += 299 * r[i] + 587 * r[i + 1] + 114 * r[i + 2]
            n += LUMA_DIVISOR          # 1000, not 300 -- see the header
        out.append(acc / float(n) if n else 0.0)
    return out, (xb - xa), (yb - ya)


def col_profile(img, lo_f=COL_LO_F, hi_f=COL_HI_F):
    """Mean luma per frame COLUMN, over the same strip.

    This sees the lines of constant world-X (vertical in frame) -- the
    component a row-mean DESTROYS, because the mean of a stripe pattern is
    its DC term.  park_uv_swap_probe.py has no equivalent and is blind to it."""
    w, h, nch, rows = img
    ya, yb = strip_rows(h)
    xa, xb = int(w * lo_f), int(w * hi_f)
    out = []
    for x in range(xa, xb):
        acc, n = 0, 0
        for y in range(ya, yb):
            r = rows[y]
            i = x * nch          # rows[y] is ALREADY this row, not a flat buffer
            acc += 299 * r[i] + 587 * r[i + 1] + 114 * r[i + 2]
            n += LUMA_DIVISOR
        out.append(acc / float(n) if n else 0.0)
    return out, (xb - xa), (yb - ya)


def band_rows(h, f_c=REF_BAND_F, f_half=REF_BAND_HALF_F):
    """Array row range for a NARROW depth band, given a frame height.

    Same bottom-anchored -> top-indexed flip as strip_rows().  A band is what
    makes the LATERAL estimator a measurement at a stated depth instead of an
    average over a range where the quantity changes 30x."""
    lo = max(0.0, f_c - f_half)
    hi = min(1.0, f_c + f_half)
    return int(h * (1.0 - hi)), int(h * (1.0 - lo))


def band_col_profile(img, f_c=REF_BAND_F, f_half=REF_BAND_HALF_F,
                     lo_f=COL_LO_F, hi_f=COL_HI_F):
    """Mean luma per frame COLUMN, over a NARROW depth band only.

    The full-strip column profile (col_profile) is a chirp averaged over its
    own envelope -- the lateral spacing at 3 m and at 108 m differ by ~30x, so
    their mean is not the spacing at any depth.  This restricts the average to
    a band and reports the band's depth range, so the number it returns can be
    inverted against a STATED depth."""
    w, h, nch, rows = img
    ya, yb = band_rows(h, f_c, f_half)
    xa, xb = int(w * lo_f), int(w * hi_f)
    out = []
    for x in range(xa, xb):
        acc, n = 0, 0
        for y in range(ya, yb):
            r = rows[y]
            i = x * nch
            acc += 299 * r[i] + 587 * r[i + 1] + 114 * r[i + 2]
            n += LUMA_DIVISOR
        out.append(acc / float(n) if n else 0.0)
    return out, (xb - xa), (yb - ya), ya, yb


def _linear_fit(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0, (ys[0] if ys else 0.0)
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(xs[i] * ys[i] for i in range(n))
    den = n * sxx - sx * sx
    if abs(den) < 1e-12:
        return 0.0, sy / n
    slope = (n * sxy - sx * sy) / den
    return slope, (sy - slope * sx) / n


def detrend(prof, robust=True):
    """Remove the least-squares linear fit.  A ground capture always carries a
    strong brightness trend along the strip (inverse-square falloff, fog, the
    exposure ramp) and that trend buries the signal.

    ⛔ ONE ROBUST REWEIGHTING PASS, AND IT IS LOAD-BEARING.  This was MEASURED,
    not theorised.  The lattice lines are the OUTLIERS -- the same argument
    mad_scale() makes about the scale -- so an ordinary least-squares line
    through a profile that is mostly "bright line on a ramp" is pulled upward
    by the lines themselves.  The baseline BETWEEN them is then left below the
    fit, and a polarity-agnostic detector reads those manufactured troughs as
    lines.  On the 10 m fixture the OLS residual reached **-9.15** luma between
    two **+27** luma lines, MAD was 7.317, and the prominence floor
    0.30*29.86 = 8.96 let that trough through by 0.2 luma -- a phantom line at
    35.4 m, between the real 30 m and 40 m lines.

    The fit is recomputed with the first-pass outliers removed, which puts the
    baseline back between the lines and drops the trough to ~0.

    Guarded: if the MAD is degenerate, or too few points survive, the OLS fit is
    kept.  A robust filter that eats its own data is worse than no filter."""
    if not prof:
        return []
    n = len(prof)
    xs = [float(i) for i in range(n)]
    slope, inter = _linear_fit(xs, [float(v) for v in prof])
    if robust and n >= 16:
        res = [float(prof[i]) - (inter + slope * i) for i in range(n)]
        sc = mad_scale(res)
        if sc > 1e-9:
            keep = [i for i in range(n) if abs(res[i]) <= 3.0 * sc]
            if len(keep) >= max(8, int(0.25 * n)):
                slope, inter = _linear_fit([xs[i] for i in keep],
                                           [float(prof[i]) for i in keep])
    return [float(prof[i]) - (inter + slope * i) for i in range(n)]


def mad_scale(d):
    """Robust scale: 1.4826 * median absolute deviation.

    Robust rather than stddev because the LINES THEMSELVES are the outliers;
    a stddev computed over a profile that is mostly flat line-plus-ramp is
    dominated by them, and a threshold derived from it moves with how many
    lines happen to be in frame."""
    n = len(d)
    if n == 0:
        return 0.0
    med = sorted(d)[n // 2]
    return 1.4826 * (sum(abs(v - med) for v in d) / float(n))


def detect_lines(prof, min_gap=4, prom=0.30, polarity="auto"):
    """Locate lattice lines in a 1-D profile.  Returns a list of profile
    indices, ascending.

    Returns (lines, info) when `want_info` is true is NOT done -- instead the
    caller reads detect_lines_info() if it needs the bookkeeping.  Kept
    returning a plain list so every existing call site is unchanged.

    WHY POLARITY IS CHOSEN, NOT ASSUMED.  An earlier version of this detector
    looked only for POSITIVE excursions, which is an assumption about the
    artifact rather than about the instrument.  The obvious repair -- take |d|
    so both signs count -- was MEASURED and is WRONG in the other direction: on
    the 4 m fixture it returned alternating (+22, -13, +23, -13, +24, -12, +26)
    because the baseline sits BELOW the bright lines between them and the
    troughs then clear the prominence floor.  Those troughs are not lines; they
    are the gaps.

    A lattice's lines are all bright OR all dark relative to the local
    baseline -- a tile boundary has one sign, not two.  So the candidate set is
    split by sign and only the MAJORITY SIGN is kept, and how many of the other
    sign were dropped is returned by detect_lines_info().  No threshold is
    invented for this: it is a sign count, it is printed, and a genuinely
    mixed-polarity family (two overlapping lattices, a specular ridge plus a
    valley) shows up as a large dropped count rather than as a confident
    answer.

    THRESHOLD.  Two clauses, both forced by the self-test:
      * a MAD-only threshold is far too low, because a mostly-flat strip has
        a MAD near zero and every noise wiggle then qualifies as a line;
      * a prominence floor relative to the STRONGEST excursion separates a real
        lattice line from dither.  An 8-bit ramp quantised over 1080 rows is a
        staircase whose steps recur every ~12 px, and an earlier dither attempt
        was itself periodic at 3 px -- both produced confident nonsense until
        this floor existed.

    This function assumes NO periodicity whatsoever.  That is the whole point:
    see fit_depth_family()."""
    d = detrend(prof)
    if not d:
        return []
    amp = max(abs(v) for v in d)
    if amp <= 1e-9:
        return []                      # a flat profile has no lines to find
    thr = max(0.8 * mad_scale(d), prom * amp)
    pos, neg = [], []
    for i in range(2, len(d) - 2):
        if abs(d[i]) < thr:
            continue
        if abs(d[i]) < max(abs(d[j]) for j in range(i - 2, i + 3)):
            continue
        (pos if d[i] > 0 else neg).append(i)
    if polarity == "pos":
        keep, drop = pos, len(neg)
    elif polarity == "neg":
        keep, drop = neg, len(pos)
    else:
        keep, drop = (pos, len(neg)) if len(pos) >= len(neg) else (neg, len(pos))
    out = []
    for i in keep:
        if out and (i - out[-1]) < min_gap:
            if abs(d[i]) > abs(d[out[-1]]):
                out[-1] = i         # same line, stronger sample
        else:
            out.append(i)
    _LAST_INFO[0] = {"n_pos": len(pos), "n_neg": len(neg),
                     "n_dropped_opposite_sign": drop, "thr": thr, "amp": amp,
                     "polarity": "pos" if keep is pos else "neg"}
    return out


_LAST_INFO = [{}]


def detect_lines_info(prof, **kw):
    """detect_lines() plus the bookkeeping: sign counts, dropped count,
    threshold, amplitude, chosen polarity."""
    lines = detect_lines(prof, **kw)
    return lines, dict(_LAST_INFO[0])


def line_intervals(lines, min_gap=4):
    """Adjacent-line spacings, NEAREST pair first.

    Larger profile index == nearer the camera (row 0 is the top of the frame),
    so the lines are walked in descending index order."""
    s = sorted(lines, reverse=True)
    iv = [s[i] - s[i + 1] for i in range(len(s) - 1)]
    return iv, [v for v in iv if v >= min_gap]


def first_line_interval(prof, min_lag=4, prom=0.30):
    """The screen spacing of the NEAREST pair of lattice lines, in px.

    KEPT because CONTROL A is the receipt for it, and because the nearest pair
    is the single most robust measurement in the strip.  But it is NOT the
    estimator: it uses one interval and then needs a bisection against the
    camera model, so its error is that one interval's quantisation.  The
    chirp-surviving estimator is fit_depth_family().

    WHY A CHIRP KILLS AUTOCORRELATION, stated once so it is not re-litigated.
    The depth lattice's screen signature is a chirp, not a periodic signal:
    successive adjacent spacings shrink as the ground recedes (measured for a
    10 m tile with this camera: 84, 30, 14, 9, 5 px).  Autocorrelation assumes
    the signal REPEATS at some lag; a chirp does not repeat, it decays, so the
    normalised autocorrelation has a broad weak maximum near lag = min_lag and
    no fundamental.  CONTROL E measures it: 0.404 at lag 6 px on the 10 m
    fixture, i.e. a confident-looking score attached to the WRONG lag.

    ⛔⛔ RETRACTED 2026-10-04.  This docstring used to say "CONTROL E measures
    it: 0.017 on the 10 m fixture, i.e. nothing at all."  THE 0.017 IS NOT
    REPRODUCIBLE.  Measured on the CURRENT fixture (MIN_LINE_ROWS 2.0,
    Knuth-hash dither in both axes) the top-3 peaks are 6:0.404, 14:0.344,
    29:0.259 -- receipt _staging/build/park_ground_lattice_probe.txt, which is
REWRITTEN ON EVERY SELF-TEST RUN, so match the TEXT and not the line number:
"autocorr top-3 peaks : ['6:0.404', '14:0.344', '29:0.259']" followed by
"autocorr BEST        : lag 6 px, score 0.404".
    The 0.017 came from the OLD 1-row fixture and is a property of THAT
    fixture, not of the instrument.  What survives is the CONCLUSION, and it
    survives on a stronger basis than the retracted number: the best lag is 93%
    away from the true 86 px period, and tile_from_period() returns None for a
    6 px lag because 6 px is below the smallest period this strip can express.

    Returns (period_px, intervals, n_lines) or (None, [], n_lines)."""
    lines = detect_lines(prof, min_gap=min_lag, prom=prom)
    if len(lines) < 2:
        return None, [], len(lines)
    iv, good = line_intervals(lines, min_gap=min_lag)
    if not good:
        return None, [], len(lines)
    return good[0], iv, len(lines)


# ================================================ THE CHIRP-SURVIVING ESTIMATOR
def cm_per_row(d_cm, height_px, eye=EYE_CM, vfov=VFOV_DEG):
    """Ground depth, in cm, spanned by ONE SCREEN ROW at distance d_cm.

        theta = atan(eye/d)                        below the horizon
        f     = 0.5 + (pitch - theta)/vfov
        d     = eye / tan(theta)
      => d_theta/df = -vfov_rad  and  dd/dtheta = -eye / sin^2(theta)
      => cm per row = EYE * vfov_rad / (height_px * sin^2(theta))

    Measured against the fixture: 5.98 cm/row at 10 m, 241 cm/row at 64.6 m --
    a 40x spread.  That spread is why the regression below is WEIGHTED, and it
    is also the project's own scale defect in miniature: the same object
    measured 40x worse at one end of the strip than the other."""
    if d_cm <= 0.0 or height_px <= 0:
        return float("inf")
    s = eye / math.sqrt(d_cm * d_cm + eye * eye)          # sin(theta)
    if s <= 1e-12:
        return float("inf")
    return eye * math.radians(vfov) / (height_px * s * s)


def fit_depth_family(lines, prof_y0, height_px, vfov=VFOV_DEG,
                     pitch=PITCH_DOWN_DEG, eye=EYE_CM, seed_tile_cm=None):
    """Regress WORLD DISTANCE on LINE ORDINAL.  Closed form, no periodicity.

    THE METHOD, and why it is the replacement for autocorrelation.

    A perspective ground lattice is PERIODIC IN WORLD DISTANCE and a CHIRP IN
    SCREEN ROWS.  That is the only fact needed.  So do not look for a repeat
    anywhere in screen space -- look for LINES (positions, not periods),
    convert each position to a world distance with the camera model, and
    regress.

        theta_i = pitch - (f_i - 0.5) * vfov        [deg below the horizon]
        d_i     = eye / tan(theta_i)                [cm]
        f_i     = 1 - (prof_y0 + i) / height_px     [fraction from BOTTOM]

    A true lattice of tile T has d_m = d_0 + m*T EXACTLY for m = 0,1,2,..., so
    the regression slope IS the tile:

        T_hat = SUM w_i (m_i - mbar_w)(d_i - dbar_w) / SUM w_i (m_i - mbar_w)^2

    ⛔ ORDERING.  Row 0 of a decoded PNG is the TOP of the frame, so a LARGER
    profile index is LOWER in frame and therefore NEARER the camera.  m = 0 is
    therefore assigned to the LARGEST index (the farthest line), which makes
    the slope POSITIVE.  Getting this backwards returned tile = -10.29 m for a
    known 10 m lattice on the first run of this function -- a sign error that
    still "recovers" the magnitude and would have read as a wild outlier rather
    than as the bug it was.

    ⛔ WHY IT IS WEIGHTED, w_i = cm_per_row(d_i)^-2.  A line's distance is
    measured to +/- half a ROW, so its error is +/- cm_per_row(d_i)/2 -- which
    the fixture measures as +/-3.0 cm at 10 m and +/-120 cm at 64.6 m.  An
    unweighted fit lets the LEAST reliable line set the slope, and the least
    reliable line is exactly the one the chirp has compressed to a few pixels.

    ⛔ WHY THERE IS A RESOLVABILITY GATE.  cm_per_row grows as d^2, so beyond
    some distance MIN_LINE_ROWS rows of depth span MORE than one whole tile and
    the lines are not lines any more -- they are a smear, and the fixture paints
    them as a solid block.  For T = 400 cm the crossover is at d = 42.6 m, and
    the 4 m fixture's far lines really are a block: the 10 m fixture's strip
    runs to ~108 m.  The gate is

        keep a line only while cm_per_row(d_i) <= T0 / (2 * MIN_LINE_ROWS)

    where T0 is seeded from the NEAREST PAIR (the most robust single measurement
    in the strip, and CONTROL A puts it within 0.6-2.8% on all four fixtures).
    The gate is a property of the CAMERA MODEL and the seed, never of the data,
    so it cannot discard an inconvenient outlier -- only lines the instrument
    was never able to resolve.  `dropped_unresolvable` is returned and printed.

    ⭐ THE STATISTIC THAT SEPARATES H3 FROM H2.  Every retained residual is
    reported in units of its OWN sigma, sigma_i = cm_per_row(d_i)/2.  A
    WORLD-space lattice puts every line within about one sigma of the fit.  A
    SCREEN-space artifact (TSR, AO, Lumen, shadow) has lines at roughly
    CONSTANT PIXEL PITCH, which maps to distances falling off super-linearly, so
    its lines sit tens of sigma off.  `max_sigma` therefore answers H3-vs-H2
    from ONE capture -- see constant_pitch_sigma() for the bad value that makes
    it a test rather than merely a large number.

    Returns dict(tile_cm, tile_m, r2, rms_cm, max_sigma, rms_sigma, n,
                 n_dropped_unresolvable, seed_tile_cm, cutoff_cm_per_row,
                 distances_cm, residuals_cm, sigmas_cm, cm_per_row_cm)."""
    out = {"tile_cm": None, "tile_m": None, "r2": None, "rms_cm": None,
           "max_sigma": None, "rms_sigma": None, "n": 0,
           "n_dropped_unresolvable": 0, "seed_tile_cm": None,
           "cutoff_cm_per_row": None, "distances_cm": [], "residuals_cm": [],
           "sigmas_cm": [], "cm_per_row_cm": []}
    if len(lines) < 2 or height_px <= 0:
        out["n"] = len(lines)
        return out
    # far -> near == DESCENDING profile index (row 0 is the top of the frame)
    srt = sorted(lines, reverse=True)
    ms, ds, sig, cpr = [], [], [], []
    for m, idx in enumerate(srt):
        f = 1.0 - (prof_y0 + idx) / float(height_px)
        d = distance_at_row_fraction(f, vfov=vfov, pitch=pitch, eye=eye)
        if d == float("inf") or d <= 0.0:
            continue                          # above the horizon: no depth
        ms.append(float(m))
        ds.append(d)
        c = cm_per_row(d, height_px, eye=eye, vfov=vfov)
        cpr.append(c)
        sig.append(max(c, 1e-6) / 2.0)
    if len(ds) < 2:
        out["n"] = len(ds)
        return out

    # ---- seed from the NEAREST PAIR (the two largest profile indices).
    if seed_tile_cm is None:
        seed_tile_cm = abs(ds[0] - ds[1]) if len(ds) >= 2 else None
    out["seed_tile_cm"] = seed_tile_cm
    if not seed_tile_cm or seed_tile_cm <= 0.0:
        out["n"] = len(ds)
        return out
    cutoff = seed_tile_cm / (2.0 * MIN_LINE_ROWS)
    out["cutoff_cm_per_row"] = cutoff

    keep = [i for i in range(len(ds)) if cpr[i] <= cutoff]
    out["n_dropped_unresolvable"] = len(ds) - len(keep)
    if len(keep) < 3:
        out["n"] = len(keep)
        out["distances_cm"] = [ds[i] for i in keep]
        out["cm_per_row_cm"] = [cpr[i] for i in keep]
        return out

    kd = [ds[i] for i in keep]
    km = [ms[i] for i in keep]
    kw = [1.0 / (sig[i] * sig[i]) for i in keep]
    n = len(kd)
    sw = sum(kw)
    mbar_w = sum(kw[i] * km[i] for i in range(n)) / sw
    dbar_w = sum(kw[i] * kd[i] for i in range(n)) / sw
    sxx = sum(kw[i] * (km[i] - mbar_w) ** 2 for i in range(n))
    sxy = sum(kw[i] * (km[i] - mbar_w) * (kd[i] - dbar_w) for i in range(n))
    if abs(sxx) < 1e-12:
        out["n"] = n
        return out
    tile = sxy / sxx
    icept = dbar_w - tile * mbar_w
    res = [kd[i] - (icept + tile * km[i]) for i in range(n)]
    su = [res[i] / sig[keep[i]] for i in range(n)]
    dbar = sum(kd) / n
    sst = sum((v - dbar) ** 2 for v in kd)
    ssr = sum(r * r for r in res)
    out.update({"tile_cm": tile, "tile_m": tile / 100.0, "n": n,
                "distances_cm": kd, "residuals_cm": res,
                "sigmas_cm": [sig[i] for i in keep],
                "cm_per_row_cm": [cpr[i] for i in keep],
                "max_sigma": max(abs(v) for v in su),
                "rms_sigma": math.sqrt(sum(v * v for v in su) / n),
                "rms_cm": math.sqrt(ssr / n),
                "r2": (1.0 - ssr / sst) if sst > 1e-12 else None})
    return out


def constant_pitch_sigma(prof_y0, height_px, spacings=(4, 9, 21, 45),
                         vfov=VFOV_DEG, pitch=PITCH_DOWN_DEG, eye=EYE_CM):
    """THE NEGATIVE CONTROL for max_sigma: a SCREEN-space artifact.

    A screen-space artifact -- TSR, AO, Lumen, a shadow -- has its lines at
    roughly constant PIXEL pitch.  Build that line set inside the same strip,
    run the IDENTICAL estimator on it, and read max_sigma.

    This is what makes max_sigma admissible as a discriminator rather than
    merely large.  A statistic with no known bad value is not a test.  The
    answer must be large: constant pixel pitch maps to distances that shrink
    faster than 1/m, so the far lines sit tens of sigma off the fit while a
    world lattice sits within about one."""
    out = []
    for sp in spacings:
        lines = list(range(0, max(1, int(height_px * (STRIP_HI_F - STRIP_LO_F))),
                           int(sp)))
        fit = fit_depth_family(lines, prof_y0, height_px, vfov=vfov,
                               pitch=pitch, eye=eye)
        out.append({"spacing_px": sp, "n": fit["n"],
                    "max_sigma": fit["max_sigma"],
                    "rms_sigma": fit["rms_sigma"],
                    "tile_m": fit["tile_m"]})
    return out


def lateral_tile_cm(spacing_px, width_px, depth_cm, hfov=HFOV_DEG):
    """Lateral (column) line spacing in px at a STATED depth -> world tile, cm.

    Closed form, no bisection:

        a point at lateral offset X, depth d, subtends tan(phi) = X/d, and
        x - w/2 = (w/2) * tan(phi) / tan(hfov/2)
        =>  dX = dx * 2 * d * tan(hfov/2) / w

    Small-angle error is second order: at the 40 m band centre the lateral
    angle is ~1 degree, where tan(phi)/phi = 1.0002.

    depth_cm MUST be the depth the spacing was measured at, and the caller
    prints it.  A spacing quoted without its depth is not a measurement."""
    if spacing_px is None or width_px <= 0 or depth_cm <= 0:
        return None
    return spacing_px * 2.0 * depth_cm * math.tan(math.radians(hfov / 2.0)) \
        / float(width_px)


# ================================ THE LATERAL CHANNEL: QUARANTINE AND ITS GATE
# Everything below exists so that one sentence -- LATERAL_QUARANTINE_NOTICE --
# is TRUE in the artifact, and true for a reason a reader can check.
#
# Three functions, in dependency order:
#   lateral_control_status()  builds the fixtures, RUNS both controls, caches.
#   lateral_gate_open()       the single yes/no the caller asks.
#   lateral_estimate()        the gated channel itself.
_LATERAL_GATE = {"evaluated": False, "positive_passed": False,
                 "negative_null": False, "open": False,
                 "positive": {}, "negative": {}, "detail": "NOT EVALUATED"}
# The world tile the positive fixture is built to carry.  10.0 m is the park's
# real tile, so a control on this fixture is a control on the real question.
_LAT_FIXTURE_TILE_M = 10.0


def _lateral_band_depth_cm(w, h):
    """The depth range of the measuring band, from the frame geometry ALONE.

    Derived from band_rows() and the camera model -- NOT from any number the
    fixture builder used -- so the control cannot satisfy itself by comparing a
    quantity with itself."""
    ya, yb = band_rows(h)
    d_near = distance_at_row_fraction(1.0 - ya / float(h))
    d_far = distance_at_row_fraction(1.0 - (yb - 1) / float(h))
    d_mid = 0.5 * (d_near + d_far)
    return d_near, d_far, d_mid


def _lateral_expected_spacing_px(w, h, tile_m=_LAT_FIXTURE_TILE_M):
    """The screen spacing a world lateral lattice of `tile_m` MUST show at the
    band this probe measures at.

        dX = dx * 2 * d * tan(hfov/2) / w     =>   dx = tile_cm * w /
                                                  (2 * d * tan(hfov/2))

    SCOPE, stated so this control is not over-claimed: it exercises the
    ESTIMATOR, not the camera model.  The fixture is built from the same
    projection the estimator inverts, so a fault in that projection cancels
    and this control would still pass.  What it does prove is the thing the
    quarantine is about -- that on a frame which really does carry lateral
    structure, the channel returns that structure rather than noise."""
    _dn, _df, d_mid = _lateral_band_depth_cm(w, h)
    return tile_m * 100.0 * float(w) / \
        (2.0 * d_mid * math.tan(math.radians(HFOV_DEG / 2.0)))


def _measure_lateral(img, w, h):
    """Run the lateral chain on an image and return the raw numbers.

    THIS FUNCTION IS NOT THE GATE.  It is the instrument, and the controls call
    it directly precisely so that the gate is measured on the same code path
    the run would use.  Callers that are producing a VERDICT must go through
    lateral_estimate() instead."""
    bp, _sw, _sh, bya, byb = band_col_profile(img)
    lines = detect_lines(bp)
    _iv, good = line_intervals(lines, min_gap=4)
    d_near, d_far, d_mid = _lateral_band_depth_cm(w, h)
    spacing = sorted(good)[len(good) // 2] if good else None
    return {"n_lines": len(lines), "intervals": good, "spacing_px": spacing,
            "depth_near_cm": d_near, "depth_far_cm": d_far,
            "depth_mid_cm": d_mid,
            "tile_cm": (lateral_tile_cm(spacing, w, d_mid)
                        if spacing else None)}


def lateral_control_status(force=False):
    """Build the lateral fixtures and RUN both controls, now, in this process.

    ⛔ WHY THE GATE MEASURES ITSELF INSTEAD OF READING A FLAG.  A gate that
    trusts a global reads whatever that global last said, including in a fresh
    process where the control never ran.  This caches, but it computes the
    answer before it hands one over -- there is no code path that sets
    `open=True` without two controls having run.

    CONTROL LAT-POS (the positive control the brief demands): a fixture that
    DOES carry a known lateral component.  The estimator must recover it.

    CONTROL LAT-NEG: the depth lattice with no lateral component.  The
    estimator must return nothing.  This is CONTROL L, re-run inside the gate
    so the gate's own licence is measured rather than asserted."""
    g = _LATERAL_GATE
    if g["evaluated"] and not force:
        return g
    g.update({"evaluated": True, "positive_passed": False,
              "negative_null": False, "open": False,
              "positive": {}, "negative": {}, "detail": ""})
    W, H = 480, 1080
    # ---- CONTROL LAT-POS -------------------------------------------------
    try:
        expect_px = _lateral_expected_spacing_px(W, H)
        period = int(round(expect_px))
        if period < 8:
            raise ControlFailure(
                "fixture would be %d px wide, below the 8 px the detector can "
                "resolve at all -- refusing to score an unresolvable fixture"
                % period)
        rows_p = _synth_lateral_stripes(W, H, period)
        img_p, why_p = decode_png(encode_png(W, H, rows_p))
        if img_p is None:
            raise ControlFailure("positive fixture failed to decode: %s" % why_p)
        mp = _measure_lateral(img_p, W, H)
        n_pos = require_nonempty(mp["n_lines"], "lateral lines on the fixture "
                                 "that HAS lateral structure", "LAT-POS")
        got_px = mp["spacing_px"]
        if got_px is None:
            raise ControlFailure("LAT-POS: %d lines detected but NO interval "
                                 "cleared min_gap=4 -- the fixture's own "
                                 "structure is not being resolved"
                                 % n_pos)
        err_px = abs(got_px - expect_px) / expect_px * 100.0
        err_cm = (abs(mp["tile_cm"] - _LAT_FIXTURE_TILE_M * 100.0)
                  / (_LAT_FIXTURE_TILE_M * 100.0) * 100.0
                  if mp["tile_cm"] else float("inf"))
        # 5% on spacing and 10% on the inverted tile: the estimator is a
        # median-of-intervals with a 3 px line width, so a tighter bar would be
        # a bar the FIXTURE fails, not one the instrument earns.
        pos_ok = err_px <= 5.0 and err_cm <= 10.0
        g["positive"] = {"true_tile_m": _LAT_FIXTURE_TILE_M,
                         "expected_spacing_px": expect_px,
                         "fixture_period_px": period,
                         "n_lines": mp["n_lines"],
                         "recovered_spacing_px": got_px,
                         "spacing_err_pct": err_px,
                         "recovered_tile_cm": mp["tile_cm"],
                         "tile_err_pct": err_cm,
                         "passed": pos_ok}
    except ControlFailure as exc:
        g["positive"] = {"passed": False, "fail": str(exc)}
    except Exception as exc:                                    # noqa: BLE001
        g["positive"] = {"passed": False,
                         "fail": "%s: %s" % (type(exc).__name__, exc)}
    # ---- CONTROL LAT-NEG -------------------------------------------------
    try:
        rows_n, _marks = _synth_depth_lattice(W, H, 10.0)
        img_n, why_n = decode_png(encode_png(W, H, rows_n))
        if img_n is None:
            raise ControlFailure("negative fixture failed to decode: %s"
                                 % why_n)
        mn = _measure_lateral(img_n, W, H)
        g["negative"] = {"fixture": "10 m DEPTH lattice, no lateral component",
                         "n_lines": mn["n_lines"],
                         "intervals_head": mn["intervals"][:8],
                         "spacing_px": mn["spacing_px"],
                         "tile_cm": mn["tile_cm"],
                         "null": (mn["n_lines"] == 0
                                  and mn["spacing_px"] is None
                                  and mn["tile_cm"] is None)}
    except ControlFailure as exc:
        g["negative"] = {"null": False, "fail": str(exc)}
    except Exception as exc:                                    # noqa: BLE001
        g["negative"] = {"null": False, "fail": "%s: %s"
                         % (type(exc).__name__, exc)}
    g["positive_passed"] = bool(g["positive"].get("passed"))
    g["negative_null"] = bool(g["negative"].get("null"))
    g["open"] = bool(LATERAL_OPT_IN and g["positive_passed"]
                     and g["negative_null"])
    if g["open"]:
        g["detail"] = ("OPEN: opt-in flag %s present AND CONTROL LAT-POS "
                       "recovered the known lateral component AND CONTROL "
                       "LAT-NEG returned a null."
                       % LATERAL_OPT_IN_FLAG)
    else:
        missing = []
        if not LATERAL_OPT_IN:
            missing.append("opt-in flag %s absent" % LATERAL_OPT_IN_FLAG)
        if not g["positive_passed"]:
            missing.append("CONTROL LAT-POS did not pass (%s)"
                           % (g["positive"].get("fail")
                              or "spacing err %.2f%%, tile err %.2f%%"
                              % (g["positive"].get("spacing_err_pct", -1),
                                 g["positive"].get("tile_err_pct", -1))))
        if not g["negative_null"]:
            missing.append("CONTROL LAT-NEG did not return a null (it "
                           "manufactured %s lines / %s cm)"
                           % (g["negative"].get("n_lines"),
                              ("%.1f" % g["negative"]["tile_cm"])
                              if g["negative"].get("tile_cm") else "n/a"))
        g["detail"] = ("CLOSED: " + "; ".join(missing) + ".  The opt-in flag "
                       "alone does NOT open this channel -- the controls must "
                       "pass in this process.")
    return g


def lateral_gate_open(force=False):
    return bool(lateral_control_status(force=force)["open"])


# ⛔ THE RETURN CONTRACT OF lateral_estimate, AND IT IS THE WHOLE POINT.
_LATERAL_NUMERIC_KEYS = ("n_lines", "spacing_px", "tile_cm", "tile_m",
                        "intervals", "depth_near_cm", "depth_far_cm",
                        "depth_mid_cm")


def lateral_estimate(img, w, h):
    """The lateral channel, behind the gate.

    ⛔⛔ WHEN THE GATE IS CLOSED THIS RETURNS NO NUMERIC MEASUREMENT KEYS AT
    ALL.  Not 0.  Not None.  Not [].  **ABSENT.**

    That is not pedantry.  Zero is a number, and a zero sitting under a field
    named `tile_cm` reads as "the tile measured zero centimetres" -- a
    measurement, with a value, in the same shape as every real number in this
    artifact.  `None` is better but still invites a `if x:` that silently
    converts it to a verdict.  The only encoding of "this channel did not run"
    that cannot be re-quoted as a result is the absence of the key.  So a
    consumer must ASK whether the channel ran, and this file does exactly that
    via status/emitted."""
    st = lateral_control_status()
    out = {
        "status": "OPEN" if st["open"] else "QUARANTINED",
        "notice": ("" if st["open"] else LATERAL_QUARANTINE_NOTICE),
        "emitted": bool(st["open"]),
        "opt_in_flag": LATERAL_OPT_IN_FLAG,
        "opt_in_seen": bool(LATERAL_OPT_IN),
        "controls_evaluated": bool(st["evaluated"]),
        "control_positive_passed": bool(st["positive_passed"]),
        "control_negative_null": bool(st["negative_null"]),
        "gate_detail": st["detail"],
        "why_quarantined": ("" if st["open"] else LATERAL_WHY_QUARANTINED),
    }
    if not st["open"]:
        # Belt and braces: even if a future edit above adds a number by
        # accident, strip every numeric key rather than ship it.
        for k in _LATERAL_NUMERIC_KEYS:
            out.pop(k, None)
        return out
    m = _measure_lateral(img, w, h)
    out.update(m)
    out["tile_m"] = (m["tile_cm"] / 100.0) if m["tile_cm"] else None
    return out



def dominant_period(prof, min_lag=4, max_lag=600, want=6):
    """Normalised autocorrelation of a DETRENDED, mean-removed 1-D profile.

    ======================================================================
    ⛔ DIAGNOSTIC ONLY.  NOT IN THE VERDICT PATH.  NOT AN INSTRUMENT.
    ======================================================================
    It is kept for two reasons and both are about EVIDENCE rather than
    measurement:

      1. CONTROL E prints its score on the 10 m chirp fixture so the claim
         "autocorrelation cannot see this signal" is a NUMBER in the receipt
         (0.404 at lag 6 px -- NOT the 0.017 an earlier fixture produced;
         see first_line_interval's retraction and CONTROL E) and not an
         assertion in a comment.
      2. CONTROL C prints its column score beside the new estimator's, so the
         two instruments can be compared on the same frame.

    WHY IT IS RETIRED.  It assumes the signal REPEATS at some lag.  The depth
    lattice is a chirp: its screen signature DECAYS (84, 30, 14, 9, 5 px) and
    never repeats, so the normalised autocorrelation has a broad weak maximum
    near min_lag and no fundamental.  A zero here would be reported as "no
    lattice measurable" -- a clean, confident, WRONG answer about a lattice
    that is plainly on screen.  That is the failure this probe must not ship.

    It remains admissible for a signal that is genuinely locally periodic --
    which is why the lateral estimator does not use it either: the lateral
    component is a perspective family too, so it is handled by
    detect_lines() + lateral_tile_cm() in a narrow band.

    Returns ([(lag_px, score), ...] strongest first, variance).
    A lattice puts a peak at its period and at its harmonics, so any caller
    reads the fundamental via first_credible(), not the largest score."""
    n = len(prof)
    if n < (min_lag * 4):
        return [], 0.0
    d = detrend(prof)
    var = sum(v * v for v in d) / float(n)
    if var <= 1e-9:
        return [], 0.0                    # a flat frame has no period to find
    hi = min(max_lag, n // 2)
    scores = []
    for lag in range(min_lag, hi + 1):
        s = 0.0
        for i in range(0, n - lag):
            s += d[i] * d[i + lag]
        s /= ((n - lag) * var)
        scores.append((lag, s))
    peaks = []
    for i in range(1, len(scores) - 1):
        if scores[i][1] >= scores[i - 1][1] and scores[i][1] >= scores[i + 1][1]:
            peaks.append(scores[i])
    peaks.sort(key=lambda t: -t[1])
    if not peaks:
        peaks = sorted(scores, key=lambda t: -t[1])
    return peaks[:want], var


def first_credible(peaks, floor=0.20, tie=0.90):
    """The FUNDAMENTAL period: the smallest lag that clears `floor` and comes
    within `tie` of the best score.

    Both clauses are required and both were found by the self-test:

    * `floor` -- without it the autocorrelator's largest noise lobe becomes a
      'period' and the probe reports a confident answer about nothing.
    * `tie` -- a PERIODIC signal has r(k*T) == r(T) for every k, so the
      fundamental and its harmonics tie to within float rounding and the
      ranking between them is arbitrary.  Control C caught exactly that: a
      synthetic 37 px stripe lattice reported 74 px first.  Preferring the
      smallest lag within 90% of the best score is what makes the reported
      period THE period rather than a multiple of it."""
    if not peaks:
        return None
    best = max(sc for _lag, sc in peaks)
    for lag, sc in peaks:                       # peaks are ranked strongest-first
        if sc >= floor and sc >= tie * best:
            return lag, sc
    return None


# ================================================================== transport
def _post(url, body, sid=None, timeout=TIMEOUT):
    """Proxies EXPLICITLY disabled: a machine behind a proxy answers 127.0.0.1
    through the proxy and the POST never reaches the editor
    (factory_verify.py:99-100)."""
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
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


def _unwrap(t, d=0):
    """returnValue arrives as an object on one transport and a JSON string on
    the other (factory_verify.py:122-124)."""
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


def call(sid, toolset, tool, args):
    _RID[0] += 1
    body = {"jsonrpc": "2.0", "id": _RID[0], "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": args}}}
    _s, raw = _post(MCP, body, sid)
    msg = _sse(raw)
    if "error" in msg:
        raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
    res = msg.get("result", {})
    c = res.get("content")
    if isinstance(c, list) and c:
        return _unwrap("\n".join(str(x.get("text", "")) for x in c))
    return _unwrap(res)


def connect():
    sid, raw = _post(MCP, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": PROTO, "capabilities": {},
                                      "clientInfo": {"name": "park-ground-lattice",
                                                     "version": "1"}}})
    _sse(raw)
    say("  MCP initialize: session id = %r" % sid)
    if not sid:
        raise RuntimeError("initialize returned no Mcp-Session-Id header")
    return sid


class T(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done, self.value, self.error = False, None, None


def submit(fn):
    t = T()

    def work():
        try:
            t.value = fn()
        except Exception as exc:                                # noqa: BLE001
            t.error = "%s: %s\n%s" % (type(exc).__name__, exc,
                                      traceback.format_exc())
        t.done = True

    threading.Thread(target=work, daemon=True).start()
    return t


def await_ticket(t, limit=9000):
    for _ in range(limit):
        if t.done:
            return True
        yield
    return t.done


# ============================================================ editor helpers
def console(ctx, cmd):
    """KismetSystemLibrary::ExecuteConsoleCommand is
    (WorldContextObject, Command, SpecificPlayer).  execute_console_command(None,
    cmd, True) raises "Cannot nativize 'bool' as 'SpecificPlayer'", so BOTH the
    2-arg and the explicit-3-arg-with-None forms are attempted
    (factory_verify.py:91-94)."""
    last = ""
    for args in ((ctx, cmd, None), (ctx, cmd)):
        try:
            unreal.SystemLibrary.execute_console_command(*args)
            return True, ""
        except Exception as exc:                               # noqa: BLE001
            last = "%s: %s" % (type(exc).__name__, exc)
    return False, last


def cvar_get(name):
    try:
        return unreal.SystemLibrary.get_console_variable_string_value(name).strip()
    except Exception as exc:                                   # noqa: BLE001
        return "<%s: %s>" % (type(exc).__name__, exc)


def cvar_set(name, value):
    return console(None, "%s %s" % (name, value))


def pin_cvars(ctx, pins):
    """Pin, then READ BACK.  Returns [(label, name, before, after, state)].

    A pin that reads back unchanged is reported NO-OP, and a name that reads
    back empty/absent is reported NOT-FOUND.  Neither is treated as success:
    the whole point is that a silent no-op here is indistinguishable from a
    clean render unless it is checked (capture_ground_swap.py:29-30)."""
    out = []
    for names, want, why in pins:
        if want is None:                      # probe-only, do not set
            for nm in names:
                before = cvar_get(nm)
                state = "PRESENT" if before and not before.startswith("<") \
                    else "NOT-FOUND"
                say("    PROBE %-42s = %-12r -> %s" % (nm, before, state))
                out.append((why, nm, before, before, state))
            continue
        chosen = None
        for nm in names:
            before = cvar_get(nm)
            if before and not before.startswith("<"):
                chosen = (nm, before)
                break
        if chosen is None:
            for nm in names:
                say("    PIN    %-42s -> NOT-FOUND on this build" % nm)
                out.append((why, nm, "", "", "NOT-FOUND"))
            continue
        nm, before = chosen
        for other in names:
            if other != nm:
                say("    (alias %-38s not present; using %s)" % (other, nm))
        cvar_set(nm, want)
        time.sleep(0.25)
        after = cvar_get(nm)
        try:
            ok = abs(float(after) - float(want)) < 1e-4
        except (TypeError, ValueError):
            ok = False
        state = "OK" if ok else "NO-OP"
        say("    PIN    %-42s %-10s -> want %-8s got %-10s [%s]  %s"
            % (nm, before, want, after, state, why))
        out.append((why, nm, before, after, state))
    return out


def restore_cvars(ctx, snap):
    for why, nm, before, _after, _state in snap:
        if before in ("", None) or str(before).startswith("<"):
            continue
        cvar_set(nm, before)
        time.sleep(0.15)
        back = cvar_get(nm)
        try:
            ok = abs(float(back) - float(before)) < 1e-4
        except (TypeError, ValueError):
            ok = str(back) == str(before)
        say("    RESTORE %-40s -> %-10s got %-10s [%s]"
            % (nm, before, back, "OK" if ok else "RESTORE FAILED"))
    return snap


def editor_world():
    try:
        sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if sub is not None and hasattr(sub, "get_editor_world"):
            return sub.get_editor_world()
    except Exception:                                          # noqa: BLE001
        pass
    try:
        return unreal.EditorLevelLibrary.get_editor_world()
    except Exception as exc:                                   # noqa: BLE001
        say("  could not obtain an editor world: %s: %s" % (type(exc).__name__, exc))
        return None


def dirty_packages():
    """Best-effort read of the DIRTY package set.  Printed, never asserted.

    ⛔ WHY THIS EXISTS.  The finally block restores the tiling VALUE.  It cannot
    restore the package's dirty flag, because recompile() has already set it and
    nothing in this file clears it.  The banner at the top of this file is the
    real mitigation (throwaway session, close without saving); this function is
    the receipt that lets the operator SEE the flag instead of trusting prose.

    ⛔ UNVERIFIED: no editor was available to confirm which of these routes
    exists on 5.8, so every spelling is probed and the result is reported as
    such.  A probe that cannot find a route prints NOT-FOUND and carries on --
    it never guesses, and it never blocks the run, because the mitigation is
    procedural and does not depend on this read.
    """
    for name in ("get_dirty_content_packages", "get_dirty_map_packages"):
        fn = getattr(unreal, name, None)
        if fn is None:
            continue
        try:
            pkgs = fn() or []
        except Exception as exc:                                   # noqa: BLE001
            say("  dirty_packages: %s() raised %s: %s"
                % (name, type(exc).__name__, exc))
            continue
        out = []
        for p in pkgs:
            try:
                out.append(p.get_path_name())
            except Exception:                                      # noqa: BLE001
                out.append("<unreadable>")
        say("  DIRTY SET via %s(): %d package(s)" % (name, len(out)))
        for q in sorted(out):
            say("      dirty: %s" % q)
        hit = [q for q in out if "Asphalt002" in q]
        if hit:
            say("  ⛔ %s IS DIRTY RIGHT NOW.  The tiling value has been restored"
                % ", ".join(hit))
            say("     but the package is still marked modified.  CLOSE THIS"
                " SESSION WITHOUT SAVING.")
        else:
            say("  (M_Asphalt002 is not in the dirty set as read by %s)" % name)
        return True
    say("  dirty_packages: NO ROUTE FOUND (get_dirty_content_packages and")
    say("  get_dirty_map_packages both absent) -- UNVERIFIED whether this build")
    say("  exposes dirty state to python.  The procedural mitigation stands on")
    say("  its own: throwaway session, close WITHOUT saving.")
    return False


def pie_paused_check():
    """Report whether a PIE world exists and whether it is PAUSED.

    ⛔ WHY THIS MATTERS, and it is not a hypothetical.  PIE boots PAUSED on this
    project, and a paused world freezes Time -- which is the input to the eye's
    adaptation, which is the input to the exposure this probe is trying to
    measure.  A capture taken against a paused world has not settled, whatever
    the payload-size ramp says.

    ⛔ THE HONEST LIMIT, stated so nobody over-reads this.  This probe captures
    the EDITOR world (editor_world() above), not a PIE world, so a paused PIE
    session is not its capture target and this check is belt-and-braces.  It
    still matters: a running PIE session can own the viewport, and a paused one
    means the viewport is showing a frozen frame that CaptureViewport may hand
    back.  So this reports rather than decides.

    ⛔ UNVERIFIED: the route names below were not confirmed against a live 5.8
    editor.  Each is probed; a missing route prints UNVERIFIED.  It never
    aborts, because an unverifiable precondition is not a reason to destroy a
    run -- but it IS printed, because an unchecked precondition is exactly how
    the settle-ramp defeat at shoot() happened in the first place.
    """
    found = []
    for attr, getter in (("PlayWorld", None), ("PIEWorld", None)):
        try:
            sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
            w = getattr(sub, "get_" + attr.lower())() if sub else None
        except Exception:                                          # noqa: BLE001
            w = None
        if w is not None:
            found.append((attr, w))
    if not found:
        say("  PIE CHECK: no PIE world reachable -- the capture target is the")
        say("  EDITOR world, whose Time this probe does not read directly.  If a")
        say("  PIE session is open and PAUSED, close it before the real run.")
        return False
    for attr, w in found:
        paused = None
        for route in ("is_paused", "world_settings.paused"):
            try:
                if route == "is_paused":
                    paused = bool(w.is_paused())
                else:
                    paused = bool(w.get_world_settings()
                                  .get_editor_property("paused"))
                break
            except Exception as exc:                               # noqa: BLE001
                say("  PIE CHECK: route %s -> %s: %s"
                    % (route, type(exc).__name__, exc))
        if paused is True:
            say("  ⛔⛔ PIE WORLD IS PAUSED.  Time is frozen, so the eye cannot")
            say("     adapt and the settle ramp cannot mean anything.  UNPAUSE")
            say("     IT (or close the PIE session) and re-run.  This number is")
            say("     NOT admissible while paused.")
        elif paused is False:
            say("  PIE CHECK: %s present and NOT paused -- OK" % attr)
        else:
            say("  PIE CHECK: %s present, paused state UNVERIFIED (no working")
            say("  route).  Treat as unknown, not as 'not paused'." % attr)
    return True


def find_tc_nodes(mat):
    """Every MaterialExpressionTextureCoordinate in `mat`, and its tiling.

    UTiling/VTiling are float UPROPERTYs on the node; 5.8 python spells them
    u_tiling with a utiling fallback, and they are NOT import settings
    (author_factory_materials.py:1212-1217).  The ENUMERATOR is PROBED, never
    assumed -- connect_material_expressions returns a bare False on a miss
    with no diagnostic (art_pass_park_v2.py:2003-2005).

    Returns (nodes, ok).  ok is False when the tiling float is not reachable,
    in which case the caller MUST abort before mutating anything."""
    lib = unreal.MaterialEditingLibrary
    exprs = None
    for name in ("get_material_expressions", "get_all_material_expressions"):
        if hasattr(lib, name):
            try:
                exprs = getattr(lib, name)(mat)
                say("  enumerator %s(): %s" % (name, "OK" if exprs else "empty"))
                break
            except Exception as exc:                           # noqa: BLE001
                say("  enumerator %s() raised %s: %s" % (name, type(exc).__name__, exc))
    if exprs is None:
        say("  NO ENUMINATOR on MaterialEditingLibrary.  The tiling float cannot")
        say("  be read or written from script, so this probe ABORTS rather than")
        say("  guess a route.  Probed and reported, never assumed.")
        return None, False
    out = []
    for e in exprs:
        if e.get_class().get_name() != "MaterialExpressionTextureCoordinate":
            continue
        rec = {"node": e}
        for prop, key in (("u_tiling", "u"), ("utiling", "u"),
                          ("v_tiling", "v"), ("vtile", "v"),
                          ("tiling", "u")):
            try:
                val = e.get_editor_property(prop)
            except Exception:                                  # noqa: BLE001
                continue
            if val is not None:
                rec[key] = float(val)
                rec[key + "_prop"] = prop
                break
        try:
            rec["coordinate_index"] = int(e.get_editor_property("coordinate_index"))
        except Exception:                                      # noqa: BLE001
            rec["coordinate_index"] = None
        out.append(rec)
    say("  TextureCoordinate nodes found: %d" % len(out))
    for i, r in enumerate(out):
        say("    tc[%d] u=%r (via %s)  v=%r  coordinate_index=%r"
            % (i, r.get("u"), r.get("u_prop", "?"), r.get("v"), r.get("coord_index")))
    return out, True


def snapshot_slots(mesh):
    """The mesh's material slot array, as paths.  Read-only."""
    try:
        slots = mesh.get_editor_property("static_materials")
    except Exception as exc:                                   # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, exc)
    out = []
    for s in slots or []:
        try:
            m = s.get_editor_property("material_interface")
            out.append(m.get_path_name() if m is not None else None)
        except Exception:                                      # noqa: BLE001
            out.append("<unreadable>")
    return out, None


def set_tiling(rec, u, v):
    touched = []
    for key, want in (("u", u), ("v", v)):
        prop = rec.get(key + "_prop")
        if not prop or key not in rec:
            continue
        rec["node"].set_editor_property(prop, float(want))
        touched.append("%s=%g" % (prop, want))
    return touched


def read_tiling(rec):
    out = {}
    for key in ("u", "v"):
        prop = rec.get(key + "_prop")
        if not prop:
            continue
        try:
            out[key] = float(rec["node"].get_editor_property(prop))
        except Exception as exc:                               # noqa: BLE001
            out[key] = "<%s>" % type(exc).__name__
    return out


def recompile(mat):
    lib = unreal.MaterialEditingLibrary
    for name in ("recompile_material", "update_material",
                 "layout_material_expressions"):
        if hasattr(lib, name):
            try:
                getattr(lib, name)(mat)
                return name
            except Exception as exc:                           # noqa: BLE001
                say("  %s() raised %s: %s" % (name, type(exc).__name__, exc))
    return None


# ==================================================================== capture
def shoot(sid, tag, note):
    say("")
    say("  CAPTURE %-16s cam (%.0f, %.0f, %.0f) pitch %.0f"
        % (tag, CAM["location"]["x"], CAM["location"]["y"],
           CAM["location"]["z"], CAM["rotation"]["pitch"]))
    say("     %s" % note)
    series, b64 = [], ""
    for i in range(SETTLE):
        submit(lambda: call(sid, TSET, "SetCameraTransform", {"transform": CAM}))
        t = submit(lambda: call(sid, TSET, "CaptureViewport",
                                {"captureTransform": CAM,
                                 "annotations": dict(ANNOT),
                                 "bShowUI": False}))
        if not (yield from await_ticket(t)):
            say("     capture %d did not return -- FRAME ABANDONED" % i)
            break
        if t.error:
            say("     capture %d error: %s" % (i, str(t.error)[:200]))
            break
        d = ""
        if isinstance(t.value, dict):
            d = (t.value.get("image") or {}).get("data") or ""
        series.append(len(d))
        if d:
            b64 = d
        # ALWAYS sleep between settle captures.  This used to sit in the else
        # branch, so on a SUCCESSFUL capture -- i.e. every capture that
        # mattered -- no gap was taken at all and the six "settle" frames were
        # fired back to back.  That defeats the entire mechanism: the ramp is
        # what stands between this probe and the one-frame-into-TSR false
        # lattice, and it was measuring nothing.  CaptureViewport costs ~1 s
        # of its own (capture_ground_swap.py:269), so the ramp is generous,
        # not tight.
        if i < SETTLE - 1:
            time.sleep(SETTLE_GAP_S)
    say("     payload sizes over %d captures (gap %.1f s): %s"
        % (len(series), SETTLE_GAP_S, series))
    if not b64:
        say("     NO FRAME -- reported as nothing, not as a pass")
        return None, {"settled": False, "reason": "no frame"}
    settled = len(series) >= 3 and series[-1] == series[-2] == series[-3]
    say("     exposure settled (last three equal): %s"
        % ("YES" if settled else "NO"))
    if not settled:
        say("     NOT SETTLED -- an unsettled frame is not used for a verdict")
    p = os.path.join(SHOTS, "park_lattice_%s.txt" % tag).replace("\\", "/")
    ext = os.path.splitext(p)[1].lower()
    if ext not in ALLOWED_WRITE_EXT:
        # The guard is here, not in a comment, because "never write a .uasset"
        # is the single most important promise this file makes and a
        # one-character edit to a filename must not be able to break it.
        say("     REFUSING write_file: %r is not in %r" % (ext, ALLOWED_WRITE_EXT))
        return None, {"settled": settled, "reason": "extension not allowed"}
    w = submit(lambda: call(sid, ASSET_TOOLS, "write_file",
                            {"file_path": p, "content": b64}))
    if not (yield from await_ticket(w)):
        say("     write_file TIMEOUT")
        return None, {"settled": settled, "reason": "write_file timeout"}
    say("     wrote %d base64 chars -> Saved/shots/park_lattice_%s.txt"
        % (len(b64), tag))
    say("     ^ base64 stays in the engine. Decoded to .png on the HOST; it")
    say("       never appears in any tool output.  The level was NOT saved.")
    return tag, {"settled": settled, "series": series, "txt": p, "chars": len(b64)}


def analyse_txt(txt_path):
    """Decode Saved/shots/<tag>.txt -> PNG -> BOTH profiles -> implied tile."""
    try:
        with open(txt_path, "r", encoding="ascii", errors="replace") as fh:
            b64 = fh.read().strip()
        raw = base64.b64decode(b64)
    except Exception as exc:                                   # noqa: BLE001
        return {"error": "could not decode %s: %s: %s"
                % (txt_path, type(exc).__name__, exc)}
    img, why = decode_png(raw)
    if img is None:
        return {"error": "png decode: %s" % why}
    w, h, nch, _rows = img

    rp, rsw, rsh = row_profile(img)
    mean = sum(rp) / float(len(rp)) if rp else 0.0
    near_black = mean <= NEAR_BLACK_MEAN
    if near_black:
        say("     NEAR-BLACK-CHECK-FRAME mean=%.2f <= %.1f -- per "
            "docs/topic/tooling-contracts.md 5 an odd capture is a camera bug "
            "until proven otherwise" % (mean, NEAR_BLACK_MEAN))
    rper, rint, rn = first_line_interval(rp)

    # --- THE VERDICT PATH: the chirp-surviving estimator.  UNAFFECTED by the
    # --- lateral quarantine: it never calls the lateral channel.
    ya, _yb = strip_rows(h)
    rlines = detect_lines(rp)
    fit = fit_depth_family(rlines, ya, h)

    # --- THE LATERAL COMPONENT, BEHIND ITS GATE.  When quarantined this dict
    # --- carries the notice and NO numbers, so there is nothing to quote.
    lateral = lateral_estimate(img, w, h)

    # --- DIAGNOSTIC ONLY (see dominant_period's docstring).
    cp, csw, csh = col_profile(img)
    cpeaks, cvar = dominant_period(cp)
    cfirst = first_credible(cpeaks)
    rpeaks, rvar = dominant_period(rp)

    res = {"png": w, "phg": h, "strip_row": [rsw, rsh], "strip_col": [csw, csh],
           "lum_mean": mean, "near_black": near_black,
           "row_period_px": rper, "row_intervals": rint, "row_lines": rn,
           "row_line_idx": rlines,
           "fit_tile_m": fit["tile_m"], "fit_r2": fit["r2"],
           "fit_rms_cm": fit["rms_cm"], "fit_n": fit["n"],
           "fit_max_sigma": fit["max_sigma"],
           "fit_rms_sigma": fit["rms_sigma"],
           "fit_n_dropped_unresolvable": fit["n_dropped_unresolvable"],
           "fit_seed_tile_cm": fit["seed_tile_cm"],
           "fit_cutoff_cm_per_row": fit["cutoff_cm_per_row"],
           "fit_distances_cm": fit["distances_cm"],
           # The gated lateral channel, as a nested block.  The old flat keys
           # (band_tile_cm / band_spacing_px / band_lines / lateral_tile_m)
           # are GONE: a flat key named band_tile_cm is exactly the shape that
           # let a fabricated 15.7 cm travel through this file unremarked.
           "lateral": lateral,
           "col_peaks": cpeaks, "col_var": cvar,
           "row_autocorr_peaks": rpeaks,
           "col_period_px": cfirst[0] if cfirst else None,
           "col_score": cfirst[1] if cfirst else None}
    res["row_tile_m"] = tile_from_period(rper, h) if rper else None
    return res


# ============================================================== DRY self-test
def _near_line(d_cm, t_cm, half_cm=4.0):
    if d_cm == float("inf") or d_cm <= 0.0:
        return False
    m = d_cm / t_cm
    return abs(m - round(m)) * t_cm < half_cm


def _synth_depth_lattice(w, h, tile_m, ramp=True):
    """A synthetic frame whose ROWS carry a lattice of a KNOWN world tile,
    placed with the same camera model the inversion uses.

    Returns (rows, runs) where `runs` is the list of (start, end) row index
    spans that were actually painted as lines -- so CONTROL D can PRINT THE
    MEASURED WIDTH of every line instead of asserting it.  A fixture whose
    width is claimed in a docstring but never measured is the same defect as a
    sub-pixel one, quieter.

    THREE defects were found here by the controls, and all three are recorded
    because all three are also true of a real capture:

    1. THE LINE WIDTH IS A SCREEN quantity, not a world quantity.  A 4 cm wide
       line at 20 m subtends 0.17 px at this camera (one row spans ~23 cm of
       depth there), so it lands between two rows and the line is simply
       absent -- the first CONTROL A run measured value -0.3 at the expected
       position of the 20 m line and detected 1 line instead of 10.  A real
       lattice line is at least a pixel wide because the texture edge is
       mip-filtered.  So a line is marked when its distance to the nearest tile
       multiple is under MIN_LINE_ROWS rows' worth of depth -- MIN_LINE_ROWS
       is 2.0, raised from the 1.0 that merely avoided the failure, because a
       1-row line is still one quantisation step from vanishing and the brief
       for this lane asks for 2.

    2. THE RAMP IS DITHERED WITH AN APERIODIC SEQUENCE, IN BOTH AXES.  An 8-bit
       ramp quantised over 1080 rows is a staircase of ~12-row steps, and that
       staircase is itself a periodic signal at 12 px -- CONTROL A reported 39
       spurious 'lines' at a 12 px interval for the 20 m and 40 m tiles, which
       is the ramp and not the lattice.  The obvious repair, a modular dither
       like ((y*7)%3)-1, made it WORSE: it is itself periodic at 3 px and
       produced 52 spurious lines at a 3-px interval.  So the dither is a
       Knuth-multiplier hash, which has no short period.  The ORIGINAL x-dither
       ((x*7)%5)-2 was still a 5-px periodic signal in the LATERAL axis, which
       is the same defect one axis over; it is a Knuth hash too now.

    3. A MARKER ROW IS ONLY PAINTED WHEN THE LOCAL ROW DEPTH IS FINITE.
       `step` is the depth one row spans.  At the frame edges, and next to the
       horizon, it is infinite -- one row spans an unbounded distance -- and the
       old test `... < MIN_LINE_ROWS * step` is then trivially TRUE, so the row
       gets painted regardless of where it is.  That produced three 1-ROW runs
       at the frame boundary on every fixture, which is exactly the sub-pixel
       defect the brief asked me to remove, reintroduced from the other
       direction: CONTROL D measured `min width = 1` against a requirement of 2.
       `step` must be finite to paint at all."""
    t_cm = tile_m * 100.0
    dists = [distance_at_row_fraction(1.0 - y / float(h)) for y in range(h)]
    inf = float("inf")
    rows, marks = [], []
    run_start = None
    for y in range(h):
        base = 40.0 + (90.0 * y) / h if ramp else 90.0
        d = dists[y]
        painted = False
        if d != inf and d > 0.0:
            step = inf
            if 0 < y < h - 1 and dists[y - 1] != inf and dists[y + 1] != inf:
                step = abs(dists[y + 1] - dists[y - 1]) / 2.0
            if step != inf:
                m = d / t_cm
                if abs(m - round(m)) * t_cm < MIN_LINE_ROWS * step:
                    base += 34.0
                    painted = True
        if painted and run_start is None:
            run_start = y
        elif not painted and run_start is not None:
            marks.append((run_start, y - 1))
            run_start = None
        jit = (((y + 1) * 2654435761) & 0xFFFFFFFF) >> 16      # aperiodic
        v0 = int(round(base)) + (jit % 3) - 1
        v0 = 0 if v0 < 0 else (255 if v0 > 255 else v0)
        row = bytearray()
        for x in range(w):
            jx = (((x + 1) * 2246822519) & 0xFFFFFFFF) >> 16   # aperiodic
            v = v0 + (jx % 5) - 2
            v = 0 if v < 0 else (255 if v > 255 else v)
            row += bytes((v, v, v))
        rows.append(row)
    if run_start is not None:
        marks.append((run_start, h - 1))
    return rows, marks



def _synth_lateral_stripes(w, h, period_px):
    """VERTICAL stripes only: no depth lattice at all.

    The stripe DEPTH is modulated cycle by cycle.  A perfectly periodic
    stripe train ties at every harmonic (see first_credible's docstring), so
    an exactly-periodic control cannot demonstrate that the fundamental is
    recoverable.  Real texture lattices are not perfectly periodic either."""
    rows = []
    for y in range(h):
        base = 90 + (y * 60) // h
        row = bytearray()
        for x in range(w):
            cyc = x // period_px
            depth = 30 + (cyc % 3) * 4
            v = base - depth if (x % period_px) < 3 else base
            row += bytes((v, v, v))
        rows.append(row)
    return rows


def selftest():
    say("=" * 78)
    say("DRY SELF-TEST -- eight controls, no engine, no material touched")
    say("=" * 78)
    say("camera model: eye=%.0f cm  pitch=%.0f deg down  vFOV=%.1f deg  "
        "horizon at f=%.4f" % (EYE_CM, PITCH_DOWN_DEG, VFOV_DEG, HORIZON_F))
    say("VFOV is an ASSUMPTION (UNVERIFIED in this project).  CONTROL F below")
    say("MEASURES the probe's sensitivity to it instead of asserting it away.")
    say("")
    say("-- the four candidates, predicted nearest-pair px at %d px tall --" % 1080)
    for tag, k, _why in CANDIDATES:
        say("   k=%-5s tile=%6.2f m  predicted nearest pair = %s px"
            % (k, TILE_M / k,
               ("%.1f" % predicted_px(k, 1080)) if predicted_px(k, 1080)
               else "NOT MEASURABLE (fewer than 2 lines in the strip)"))

    ok_all = True
    W, H = 480, 1080
    ya_h, _yb_h = strip_rows(H)

    # ---------------- CONTROL A: nearest-pair inversion (the prior receipt)
    say("")
    say("-- CONTROL A: known world tile -> nearest-pair px -> inverted tile --")
    say("   (retained: this is the receipt for tile_from_period(), and the")
    say("    nearest pair is the most robust single measurement in the strip)")
    a_ok = True
    fixtures = {}
    for tile in (4.0, 10.0, 20.0, 40.0):
        rows, marks = _synth_depth_lattice(W, H, tile)
        # A fixture that painted nothing must FAIL the control, not print a
        # line width of 0 and let the reader wonder whether the instrument or
        # the drawing was at fault.  This is the zero-found rule.
        try:
            require_nonempty(marks, "fixture line runs at tile=%s" % tile, "A")
        except ControlFailure as exc:
            say("   tile=%-6s %s" % (tile, exc))
            a_ok = False
            continue
        fixtures[tile] = marks
        img, why = decode_png(encode_png(W, H, rows))
        if img is None:
            say("   tile=%-6s DECODE FAILED: %s" % (tile, why))
            a_ok = False
            continue
        prof, sw, sh = row_profile(img)
        meas, intervals, nlines = first_line_interval(prof)
        pred = fundamental_px_for_tile(tile, H)
        if meas is None:
            say("   tile=%-6s NO LINES DETECTED (n_lines=%d) -- instrument FAILED"
                % (tile, nlines))
            a_ok = False
            continue
        got_tile = tile_from_period(meas, H)
        err = abs(got_tile - tile) / tile * 100.0 if got_tile else float("inf")
        # The nearest-pair estimator cannot beat HALF A ROW of quantisation on
        # the separation, so its error floor is 1.5/period.  A fixed 3% would
        # fail the 40 m fixture for a reason that is arithmetic, not a defect,
        # and a control that fails for arithmetic teaches the reader to ignore
        # it.  Stated here so the tolerance is not a fudge factor.
        tol = max(3.0, 1.5 / meas * 100.0)
        verdict = "RECOVERED" if err <= tol else "DID NOT RECOVER"
        if err > tol:
            a_ok = False
        widths = [b - a_ + 1 for a_, b in marks]
        say("   tile=%-6s predicted %6.1f px  measured %6.1f px  lines=%d  "
            "intervals=%r" % (tile, pred or -1, meas, nlines, intervals))
        say("            inverted %7.3f m   err %5.2f%%   tol %5.2f%%   [%s]"
            % (got_tile or -1, err, tol, verdict))
        say("            fixture line widths (rows) drawn=%d  min=%d  max=%d"
            % (len(widths), min(widths) if widths else 0,
               max(widths) if widths else 0))
    ok_all = ok_all and a_ok
    say("   CONTROL A %s" % ("PASS" if a_ok else "FAIL"))

    # ---------------- CONTROL A2: the CHIRP-SURVIVING estimator
    say("")
    say("-- CONTROL A2: fit_depth_family() recovers a known synthetic CHIRP --")
    say("   THIS IS THE CONTROL THAT REPLACES AUTOCORRELATION.  The fixture's")
    say("   screen intervals are a decaying sequence (a chirp), so no period")
    say("   exists to autocorrelate; the estimator regresses WORLD DISTANCE on")
    say("   LINE ORDINAL instead, and the slope IS the tile.")
    a2_ok = True
    for tile in (4.0, 10.0, 20.0, 40.0):
        rows, marks = _synth_depth_lattice(W, H, tile)
        img, why = decode_png(encode_png(W, H, rows))
        if img is None:
            say("   tile=%-6s DECODE FAILED: %s" % (tile, why))
            a2_ok = False
            continue
        prof, _sw, _sh = row_profile(img)
        lines, info = detect_lines_info(prof)
        _iv, good = line_intervals(lines, min_gap=4)
        fit = fit_depth_family(lines, ya_h, H)
        near, near_iv, _nl = first_line_interval(prof)
        near_tile = tile_from_period(near, H) if near else None
        say("   tile=%-6s chirp intervals=%r  n_det=%d (pol=%s, %d "
            "opposite-sign dropped)" % (tile, good, len(lines),
                                       info.get("polarity"),
                                       info.get("n_dropped_opposite_sign", 0)))
        if fit["tile_m"] is None:
            # A 40 m tile puts 1 usable line in the strip.  "No fit" is the
            # CORRECT answer and must not read as a failure of the instrument:
            # the candidate k=0.25 is expected to be a null result for exactly
            # this reason, and the runbook says to report that as
            # "no lattice measurable", never as "the grid is fixed".
            say("            NO FIT (n=%d of %d detected, %d dropped "
                "unresolvable)" % (fit["n"], len(lines),
                                   fit["n_dropped_unresolvable"]))
            say("            -> CORRECT: fewer than 3 RESOLVABLE lines.  A 40 m"
                " tile puts one")
            say("               usable line in this strip.  Report 'no lattice"
                " measurable'.")
            # ⛔ 2026-10-04: THE NULL IS ONLY HALF THE STORY, AND PRINTING ONLY
            # IT MISLEADS.  The NEAREST-PAIR estimator is NOT null here -- it
            # returns 23 px -> 37.541 m on the 40 m fixture.  Two estimators,
            # one number and one null, at the decisive rung.  Both are printed
            # so the reader cannot mistake the fit's precondition for a
            # property of the signal.
            say("            ⛔ THE OTHER ESTIMATOR IS NOT NULL HERE.  nearest-pair:"
                " %s px -> %s"
                % (near, ("%.3f m" % near_tile) if near_tile else "n/a"))
            say("               The disagreement is about MEASURABILITY, not"
                " about the answer:")
            say("               nearest-pair needs >= 2 lines, the ordinal fit"
                " needs >= 3 RESOLVABLE.")
            say("               At a 40 m tile the 36 m park holds 0.90 of ONE"
                " tile, so a")
            say("               fit is a NULL BY CONSTRUCTION.  Quoting either"
                " alone misreads it.")
            if tile != 40.0:
                a2_ok = False
            continue
        err = abs(fit["tile_m"] - tile) / tile * 100.0
        su = [r / s for r, s in zip(fit["residuals_cm"], fit["sigmas_cm"])]
        say("            depth(m)=%s" % ["%.2f" % (d / 100.0)
                                      for d in fit["distances_cm"]])
        say("            cm/row =%s" % ["%.1f" % c for c in fit["cm_per_row_cm"]])
        say("            resid/sigma=%s" % ["%+.2f" % v for v in su])
        say("            tile=%7.3f m  err %5.2f%%  max_sigma=%.2f  "
            "rms=%.2f cm  n=%d" % (fit["tile_m"], err, fit["max_sigma"],
                                   fit["rms_cm"], fit["n"]))
        say("            cross-check nearest-pair: %s px -> %s m  err %s"
            % (near, ("%.3f" % near_tile) if near_tile else "n/a",
               ("%.2f%%" % (abs(near_tile - tile) / tile * 100.0))
               if near_tile else "n/a"))
        say("            resolvability: seed=%.0f cm cutoff=%.1f cm/row, "
            "%d line(s) dropped"
            % (fit["seed_tile_cm"], fit["cutoff_cm_per_row"],
               fit["n_dropped_unresolvable"]))
        if err > 5.0 or fit["max_sigma"] > 3.0:
            a2_ok = False
        if near_tile and abs(near_tile - tile) / tile * 100.0 < err:
            say("            NOTE: the nearest-pair estimator is MORE ACCURATE "
                "here (%+.2f%% vs %+.2f%%), and on every measurable fixture."
                % (abs(near_tile - tile) / tile * 100.0, err))
            say("            The reason is structural, not a tuning accident: "
                "the nearest pair")
            say("            uses the DIFFERENCE of the two most reliable "
                "measurements, which")
            say("            cancels their shared depth-offset bias, whereas "
                "the weighted fit")
            say("            regresses absolute distances and inherits every "
                "line's bias")
            say("            weighted by how far away it is.")
            say("            ⛔ SO THE FIT IS NOT ACCURACY-BASED.  It earns its "
                "place by")
            say("            (a) ROBUSTNESS -- one mis-detected line moves it by "
                "1/(n-1),")
            say("            where the nearest pair would be replaced outright; "
                "and (b) it")
            say("            PRODUCES max_sigma, which the nearest-pair "
                "estimator cannot")
            say("            produce at all and which is the only statistic "
                "that separates")
            say("            a world lattice from a screen-space artifact "
                "(CONTROL A3).")
            say("            BOTH are printed in the real run.  Neither is "
                "presented as")
            say("            uniformly better, because neither is.")
    ok_all = ok_all and a2_ok
    say("   CONTROL A2 %s -- tolerance 5%% on the tile and max_sigma <= 3.0"
        % ("PASS" if a2_ok else "FAIL"))

    say("")
    say("-- CONTROL A3: the NEGATIVE control for max_sigma --")
    say("   Same estimator on a constant-PIXEL-pitch line set, i.e. what a")
    say("   screen-space artifact (TSR/AO/Lumen) looks like.  This is the bad")
    say("   value that makes max_sigma a test instead of just a big number.")
    a3_ok = True
    for r in constant_pitch_sigma(ya_h, H, spacings=(9, 21, 45, 85)):
        say("   constant pitch %2d px: n=%-3s tile=%-8s max_sigma=%-7s "
            "rms_sigma=%s"
            % (r["spacing_px"], r["n"],
               ("%.3f m" % r["tile_m"]) if r["tile_m"] else "NO FIT",
               ("%.2f" % r["max_sigma"]) if r["max_sigma"] is not None else "n/a",
               ("%.2f" % r["rms_sigma"]) if r["rms_sigma"] is not None else "n/a"))
        if r["max_sigma"] is None or r["max_sigma"] < 5.0:
            a3_ok = False
    say("   (4 px pitch is deliberately NOT in this set: it collapses to a")
    say("    single resolvable line and yields no statistic.  That is correct")
    say("    behaviour -- a 4-px-pitch artifact is unresolvable as a world")
    say("    lattice by construction -- but it makes a bad negative control,")
    say("    so it is reported here rather than asserted on.)")
    ok_all = ok_all and a3_ok
    say("   CONTROL A3 %s -- world lattices score <= 2.9, screen-space artifacts"
        % ("PASS" if a3_ok else "FAIL"))
    say("   score >= 20.  The gap is ~7x, so max_sigma is a usable test.")

    # ---------------- CONTROL B: the flat zero, and the luma divisor
    say("")
    say("-- CONTROL B: flat frame must return NO lines and NO peaks; --")
    say("--              divisor must be 1000 --")
    flat = encode_png(96, 96, [bytearray([100, 100, 100] * 96) for _ in range(96)])
    fi, _ = decode_png(flat)
    fprof = row_profile(fi)[0]
    fp, fv = dominant_period(fprof)
    fmean = sum(fprof) / float(len(fprof))
    fper, _fi2, fnl = first_line_interval(fprof)
    fcp = detect_lines(col_profile(fi)[0])
    say("   FLAT FRAME: autocorr peaks=%r var=%.3f  (expect [], 0)"
        % (fp, fv))
    say("   flat luma mean=%.4f over %d rows  (must be 100.0, NOT 333.3)"
        % (fmean, len(fprof)))
    say("   flat ROW lines=%d  first_line_interval=%r   "
        "(both must be empty/None)" % (fnl, fper))
    say("   flat COLUMN lines=%d (must be 0)" % len(fcp))
    b_ok = (len(fp) == 0 and fv <= 1e-9 and abs(fmean - 100.0) < 1e-6
            and fper is None and len(fcp) == 0)
    if not b_ok:
        ok_all = False
    say("   CONTROL B %s -- this zero is what makes 'no lattice measurable'"
        % ("PASS" if b_ok else "FAIL"))
    say("   in the real run an ADMISSIBLE result rather than a broken instrument")

    # ---------------- CONTROL C: the row-only blindness
    say("")
    say("-- CONTROL C: lateral stripes. Row profile is BLIND; column recovers --")
    say("   The stripe fixture keeps its brightness STAIRCASE on purpose: the")
    say("   point of this control is what the row profile sees INSTEAD of the")
    say("   artifact, and 'the ramp' is that answer.")
    ci, _ = decode_png(encode_png(480, 540, _synth_lateral_stripes(480, 540, 37)))
    rp2, _, _ = row_profile(ci)
    rlines2 = detect_lines(rp2)
    rper2, rint2, rn2 = first_line_interval(rp2)
    rpk, _ = dominant_period(rp2)
    rf = first_credible(rpk)
    bp2, _sw2, _sh2, bya2, byb2 = band_col_profile(ci)
    blines2 = detect_lines(bp2)
    _biv2, bgood2 = line_intervals(blines2, min_gap=4)
    med_b = sorted(bgood2)[len(bgood2) // 2] if bgood2 else None
    d_n2 = distance_at_row_fraction(1.0 - bya2 / 540.0)
    d_f2 = distance_at_row_fraction(1.0 - (byb2 - 1) / 540.0)
    lat2 = lateral_tile_cm(med_b, 480, 0.5 * (d_n2 + d_f2)) if med_b else None
    cpk, _ = dominant_period(col_profile(ci)[0])
    cf = first_credible(cpk)
    say("   true lateral stripe period = 37 px")
    say("   ROW profile   : autocorr(diagnostic) peaks=%r -> %r"
        % ([(p, round(s, 3)) for p, s in rpk[:3]], rf))
    say("                  detect_lines -> %d lines at intervals %r  "
        "first=%r" % (len(rlines2), rint2[:4], rper2))
    say("                  => the row mean of a stripe pattern is its DC term;")
    say("                     the only 'period' available is the RAMP staircase")
    say("   COLUMN (band) : detect_lines -> %d lines, intervals %r, median %s px"
        % (len(blines2), bgood2[:5], med_b))
    say("                  band depth %.0f..%.0f cm -> implied lateral tile %s cm"
        % (d_n2, d_f2, ("%.1f" % lat2) if lat2 else "n/a"))
    say("   COLUMN (full) : autocorr(diagnostic) peaks=%r -> %r  [cross-check]"
        % ([(p, round(s, 3)) for p, s in cpk[:3]], cf))
    c_ok = (med_b is not None and abs(med_b - 37) <= 2
            and (rper2 is None or rper2 < 20))
    if not c_ok:
        ok_all = False
    say("   CONTROL C %s -- the column estimator is load-bearing: "
        % ("PASS" if c_ok else "FAIL"))
    say("   park_uv_swap_probe.py:303-325 emits one mean per ROW and cannot see")
    say("   half of the artifact it was written to measure")

    # ---------------- CONTROL D: the whole HOST path + the >= 2 px receipt
    say("")
    say("-- CONTROL D: the whole HOST path, base64 .txt -> PNG -> analyse_txt --")
    d_ok = False
    try:
        if not os.path.isdir(SHOTS):
            os.makedirs(SHOTS)
        tile_d = 10.0
        rows_d, marks_d = _synth_depth_lattice(480, 1080, tile_d)
        # ⛔ A FIXTURE THAT PAINTED NO LINES MUST NOT SCORE.  Without this the
        # control would go on to print `min=0` for the line width and then
        # fail d_ok on a value it never measured -- i.e. it would report a
        # defect in the fixture as a defect in the instrument.
        require_nonempty(marks_d, "fixture line runs on the 10 m depth lattice",
                         "D")
        widths = [b - a_ + 1 for a_, b in marks_d]
        min_w = min(widths) if widths else 0
        png_d = encode_png(480, 1080, rows_d)
        probe_txt = os.path.join(SHOTS, "park_lattice_SELFTEST.txt")
        with open(probe_txt, "w", encoding="ascii") as fh:
            fh.write(base64.b64encode(png_d).decode("ascii"))
        say("   fixture: %d lines drawn, widths(rows) %s" % (len(widths), widths))
        say("   MEASURED MINIMUM LINE WIDTH = %d rows  (requirement: >= %d)"
            % (min_w, int(MIN_LINE_ROWS)))
        say("   ^ this is a MEASUREMENT of the fixture, not a claim about it.")
        say("     The prior fixture used 1.0 rows' worth of depth and the brief")
        say("     for this lane asks for 2; MIN_LINE_ROWS is now 2.0.")
        say("   wrote %d base64 chars -> %s"
            % (len(base64.b64encode(png_d)), probe_txt))
        a = analyse_txt(probe_txt)
        if "error" in a:
            say("   analyse_txt ERROR: %s" % a["error"])
        else:
            got = a["row_tile_m"]
            err = abs(got - tile_d) / tile_d * 100.0 if got else float("inf")
            got2 = a["fit_tile_m"]
            err2 = abs(got2 - tile_d) / tile_d * 100.0 if got2 else float("inf")
            per = a["row_period_px"]
            tol_d = max(3.0, 1.5 / per * 100.0) if per else 3.0
            d_ok = (got is not None and err <= tol_d
                    and got2 is not None and err2 <= 5.0
                    and (a["fit_max_sigma"] is None
                         or a["fit_max_sigma"] <= 3.0)
                    and min_w >= int(MIN_LINE_ROWS))
            say("   png %dx%d  lum_mean=%.2f  near_black=%s"
                % (a["png"], a["phg"], a["lum_mean"], a["near_black"]))
            say("   ROW lines=%s intervals=%s -> %s px  implied_tile=%s  err=%.2f%%"
                "  tol=%.2f%%"
                % (a["row_lines"], a["row_intervals"], a["row_period_px"],
                   got, err, tol_d))
            say("   FIT n=%s tile=%s err=%.2f%% (tol 5%%) max_sigma=%s "
                "rms=%.2f cm"
                % (a["fit_n"], got2, err2, a["fit_max_sigma"], a["fit_rms_cm"]))
            say("   LATERAL channel: status=%s emitted=%s"
                % (a["lateral"]["status"], a["lateral"]["emitted"]))
            if a["lateral"]["status"] == "QUARANTINED":
                say("     %s" % a["lateral"]["notice"])
                say("     %s" % a["lateral"]["gate_detail"])
                say("     ⛔ AND CONTROL D ASSERTS NOTHING ABOUT IT.  An earlier")
                say("     version of this control PRINTED 'spacing=6 px,"
                    " tile=15.7 cm'")
                say("     on exactly this fixture and did not assert on it --"
                    " which is why the")
                say("     false positive survived a green suite.  The number is"
                    " gone now, not")
                say("     merely labelled.  There is no field to quote.")
            else:
                say("     OPEN (opt-in AND both controls passed): spacing=%s px "
                    "tile=%s cm at depth %.0f..%.0f cm"
                    % (a["lateral"].get("spacing_px"),
                       ("%.1f" % a["lateral"]["tile_cm"])
                       if a["lateral"].get("tile_cm") else "n/a",
                       a["lateral"].get("depth_near_cm", -1),
                       a["lateral"].get("depth_far_cm", -1)))
            say("   COL autocorr(diagnostic) period=%s"
                % a["col_period_px"])
    except ControlFailure as exc:
        say("   CONTROL D %s" % exc)
    except Exception as exc:                                   # noqa: BLE001
        say("   CONTROL D raised %s: %s" % (type(exc).__name__, exc))
    if not d_ok:
        ok_all = False
    say("   CONTROL D %s -- this is the route the real verdict runs on, so it is"
        % ("PASS" if d_ok else "FAIL"))
    say("   tested end to end rather than only in pieces")

    # --------- CONTROL L (added 2026-10-04): the LATERAL channel's FALSE POSITIVE
    say("")
    say("-- CONTROL L: does the LATERAL estimator return a NULL when there is")
    say("             no lateral structure?  MEASURED, 2026-10-04 --")
    say("   ⛔⛔ THIS CONTROL WAS MISSING, AND ITS ABSENCE WAS HIDING A FAKE")
    say("   NUMBER.  CONTROL B proves the column profile returns 0 lines on a")
    say("   frame uniform in BOTH axes.  It does NOT prove the null for the case")
    say("   that actually matters: a frame that carries a DEPTH lattice and NO")
    say("   lateral lattice -- which is exactly what the real capture looks like")
    say("   if the artifact has one orientation.  The fixture below is the 10 m")
    say("   depth lattice: bright lines of constant world-Y, i.e. HORIZONTAL in")
    say("   frame, so it has NO vertical component by construction.")
    say("")
    rows_l, _mkl = _synth_depth_lattice(W, H, 10.0)
    il, _ = decode_png(encode_png(W, H, rows_l))
    prof_l = row_profile(il)[0]
    bpl, _swl, _shl, byal, bybl = band_col_profile(il)
    bll = detect_lines(bpl)
    _ivl, bgl = line_intervals(bll, min_gap=4)
    row_lines_l = len(detect_lines(prof_l))
    # The control PASSES when the FIXTURE is valid -- i.e. the depth signal it
    # is built around is really there.  It deliberately does NOT assert that the
    # lateral channel is broken: that is the thing being MEASURED and printed,
    # and a control that asserts a defect would have to be deleted the day
    # someone fixes the defect, which is how controls get quietly dropped.
    l_ok = row_lines_l >= 3
    say("   DEPTH lines in the ROW profile      : %d  (the fixture's real signal)"
        % row_lines_l)
    say("   LATERAL lines in the COLUMN band    : %d  intervals=%r"
        % (len(bll), bgl[:8]))
    if bgl:
        dnl = distance_at_row_fraction(1.0 - byal / float(H))
        dfl = distance_at_row_fraction(1.0 - (bybl - 1) / float(H))
        latl = lateral_tile_cm(sorted(bgl)[len(bgl) // 2], W, 0.5 * (dnl + dfl))
        say("   -> the lateral estimator returns %d lines and a tile of %s cm"
            % (len(bll), ("%.1f" % latl) if latl else "n/a"))
        say("      on a fixture with NO lateral structure.  ⛔ THAT IS A FALSE")
        say("      POSITIVE, and it is the same species as the project's recorded")
        say("      instrument failure where an API returned one slot PER PIN and")
        say("      reading len() as a connected-count made every value read dead.")
        say("      A COUNT IS NOT A MEASUREMENT.")
        say("")
        say("   CONSEQUENCE -- and this control now REPORTS rather than labels:")
        say("     * the DEPTH channel -- the verdict path -- is UNAFFECTED.  It")
        say("       never calls the lateral estimator.")
        say("     * ⛔ THIS NUMBER IS NOT PRINTED ANYWHERE ELSE ANY MORE.  The")
        say("       'LATERAL' line in CONTROL D above used to print spacing and")
        say("       tile from this same fixture and did not assert on it -- which")
        say("       is exactly why the defect survived a green suite.  The flat")
        say("       keys are gone from analyse_txt(); the channel now goes")
        say("       through lateral_estimate(), which emits NO numeric key while")
        say("       quarantined.")
        say("     * ⛔ AND THE CHANNEL IS GATED, not merely annotated.  See")
        say("       CONTROL LAT below: it stays shut until a fixture with a")
        say("       KNOWN PRESENT lateral component is recovered correctly, and")
        say("       `--enable-lateral` does not by itself open it.")
    else:
        say("   -> the lateral estimator returned 0 lines on a fixture with NO")
        say("      lateral structure.  ⛔ THAT IS THE NULL WE WANTED, so the")
        say("      defect described above is FIXED.  Update the quarantine in")
        say("      this file's header and re-admit the lateral channel -- do not")
        say("      do it silently, and do not re-admit it on one green run.")
    if not l_ok:
        ok_all = False
    say("   CONTROL L %s -- the depth signal is present and the lateral channel"
        % ("PASS" if l_ok else "FAIL"))
    say("   is proven to manufacture a number from nothing.  Documented, not")
    say("   asserted away, because the fix is a tuning change and a tuning")
    say("   change made blind is how this file got its other seven controls.")

    # ---------------- CONTROL LAT: the gate itself, and its two controls
    say("")
    say("-- CONTROL LAT: the QUARANTINE GATE, and the two controls it runs --")
    say("   The brief requires (a) a POSITIVE control that actually exercises")
    say("   the lateral estimator on a fixture WITH known lateral structure,")
    say("   (b) a NEGATIVE control proving the gated channel emits NOTHING, and")
    say("   (c) the channel staying quarantined until the positive control")
    say("   passes -- even if someone passes the opt-in flag.  (a) is LAT-POS,")
    say("   (b) is LAT-SILENCE, and (c) is the `gate_detail` line printed below.")
    say("")
    gate = lateral_control_status(force=True)
    pos, neg = gate["positive"], gate["negative"]
    say("   GATE STATUS      : %s" % ("OPEN" if gate["open"] else "CLOSED"))
    say("   opt-in flag      : %s  (seen on this command line: %s)"
        % (LATERAL_OPT_IN_FLAG, LATERAL_OPT_IN))
    say("   LAT-POS passed   : %s" % pos.get("passed"))
    say("   LAT-NEG null     : %s" % neg.get("null"))
    say("   gate_detail      : %s" % gate["detail"])
    say("")
    say("   LAT-POS  (a fixture that DOES carry a known lateral component):")
    if pos.get("fail"):
        say("      FAIL: %s" % pos["fail"])
    else:
        say("      true world tile      : %.3f m  (expected screen spacing"
            % pos["true_tile_m"])
        say("                             %.3f px at the band depth)"
            % pos["expected_spacing_px"])
        say("      fixture drawn at     : %d px period, %d lines detected"
            % (pos["fixture_period_px"], pos["n_lines"]))
        say("      recovered spacing    : %.3f px   err %.2f%%   (bar 5%%)"
            % (pos["recovered_spacing_px"], pos["spacing_err_pct"]))
        say("      recovered tile       : %s cm     err %.2f%%   (bar 10%%)"
            % (("%.2f" % pos["recovered_tile_cm"])
               if pos["recovered_tile_cm"] else "n/a", pos["tile_err_pct"]))
    say("")
    say("   LAT-NEG  (the 10 m DEPTH lattice -- no lateral component at all):")
    if neg.get("fail"):
        say("      FAIL: %s" % neg["fail"])
    else:
        say("      n_lines=%s  spacing=%s  tile_cm=%s"
            % (neg["n_lines"], neg["spacing_px"],
               ("%.1f" % neg["tile_cm"]) if neg.get("tile_cm") else "None"))
        say("      %s" % ("NULL -- the channel returned nothing on a frame that"
                         if neg["null"] else
                         "⛔ NOT A NULL -- it manufactured %s lines / %s cm from"
                         % (neg["n_lines"],
                            ("%.1f" % neg["tile_cm"])
                            if neg.get("tile_cm") else "n/a")))
        if not neg["null"]:
            say("         nothing.  THIS IS THE DEFECT, and while it stands the")
            say("         channel stays quarantined whatever the flag says.")
    say("")
    say("   ⛔ The controls are the gate.  Reading the table above:")
    if gate["open"]:
        say("      OPEN -- opt-in present AND both controls passed.  The lateral")
        say("      numbers below are measured.  This is not expected to happen")
        say("      today; if you are reading it, something changed and the two")
        say("      rows above are why it was allowed to.")
    else:
        say("      CLOSED.  The estimator is not run and produces NO number.")
        say("      Passing %s does NOT open it -- see gate_detail above."
            % LATERAL_OPT_IN_FLAG)
    ok_all = ok_all and (gate["open"] == (LATERAL_OPT_IN
                                          and pos.get("passed", False)
                                          and neg.get("null", False)))

    # ------------- CONTROL LAT-SILENCE: the NEGATIVE control FOR THE GATE
    say("")
    say("-- CONTROL LAT-SILENCE: with the gate CLOSED the channel emits NOTHING --")
    say("   ⛔ NOT ZERO.  This is the control the brief asks for, and the")
    say("   distinction is the entire difference between an honest artifact and")
    say("   a quiet one.  A 0 under a field named `tile_cm` reads as a")
    say("   MEASUREMENT of zero centimetres, with a value, in the same shape as")
    say("   every real number in the artifact.  So the assertion is on the")
    say("   ABSENCE OF THE KEY, and it is asserted by enumerating every key the")
    say("   channel is allowed to emit numerically and showing that none of them")
    say("   is present.")
    silent = True
    try:
        rows_s, _ms = _synth_depth_lattice(W, H, 10.0)
        img_s, why_s = decode_png(encode_png(W, H, rows_s))
        require_nonempty(_ms, "lines in the silence-control fixture",
                         "LAT-SILENCE")
        if img_s is None:
            raise ControlFailure("fixture failed to decode: %s" % why_s)
        lat = lateral_estimate(img_s, W, H)
        leaked = [k for k in _LATERAL_NUMERIC_KEYS if k in lat]
        say("   gate status on this call     : %s" % lat["status"])
        say("   keys the channel MAY emit    : %r" % (list(_LATERAL_NUMERIC_KEYS),))
        say("   numeric keys actually present: %r  <- must be []" % (leaked,))
        say("   notice present verbatim      : %s"
            % (lat["notice"] == LATERAL_QUARANTINE_NOTICE))
        say("   notice text                 : %s" % lat["notice"])
        say("   emitted flag                : %r" % lat["emitted"])
        if lat["status"] == "OPEN":
            say("   ⛔ THE GATE IS OPEN ON THIS COMMAND LINE, so this control")
            say("      cannot assert silence.  It is reported INCONCLUSIVE rather")
            say("      than passed -- a control that asserts nothing must not")
            say("      print PASS.")
            silent = False
        else:
            silent = (not leaked
                      and lat["notice"] == LATERAL_QUARANTINE_NOTICE
                      and lat["emitted"] is False
                      and lat.get("why_quarantined", "") != "")
            if leaked:
                say("   ⛔ LEAKED KEYS: %r -- the gate is not holding."
                    % (leaked,))
    except ControlFailure as exc:
        say("   CONTROL LAT-SILENCE %s" % exc)
        silent = False
    except Exception as exc:                                    # noqa: BLE001
        say("   CONTROL LAT-SILENCE raised %s: %s" % (type(exc).__name__, exc))
        silent = False
    if not silent:
        ok_all = False
    say("   CONTROL LAT-SILENCE %s -- the absence of the number is the receipt,"
        % ("PASS" if silent else "FAIL / INCONCLUSIVE"))
    say("   not the number zero.  A reader grepping this artifact for")
    say("   'lateral_tile' or 'band_tile_cm' finds nothing to quote.")

    # ---------------- CONTROL E: autocorrelation is inadmissible on a chirp
    say("")
    say("-- CONTROL E: is AUTOCORRELATION admissible on this signal? --")
    say("   If it were, the probe would keep it.  Tested against the KNOWN")
    say("   answer, not against an arbitrary score threshold.")
    say("")
    say("   ⛔ RETRACTION OF A CARRIED NUMBER.  The prior receipt states")
    say("   autocorrelation 'scored 0.017 on the 10 m case'.  On the CURRENT")
    say("   fixture (2-row lines, dither in both axes) it does NOT reproduce:")
    say("   the best score is well above 0.017.  The 0.017 came from the old")
    say("   1-row fixture and is not a property of the instrument.  What does")
    say("   reproduce is the CONCLUSION: the peak is at the wrong lag.")
    rows_e, _mk = _synth_depth_lattice(W, H, 10.0)
    ie, _ = decode_png(encode_png(W, H, rows_e))
    prof_e = row_profile(ie)[0]
    peaks_e, var_e = dominant_period(prof_e)
    best_e = max([s for _l, s in peaks_e], default=0.0)
    best_lag = max(peaks_e, key=lambda t: t[1])[0] if peaks_e else None
    fc_e = first_credible(peaks_e)
    lines_e = detect_lines(prof_e)
    near_e, _eiv, _enl = first_line_interval(prof_e)
    fit_e = fit_depth_family(lines_e, ya_h, H)
    err_e = (abs(fit_e["tile_m"] - 10.0) / 10.0 * 100.0
             if fit_e["tile_m"] else float("inf"))
    # What does the autocorrelator's answer actually MEAN once inverted?
    wrong_tile = tile_from_period(fc_e[0], H) if fc_e else None
    lag_ok = best_lag is not None and abs(best_lag - near_e) > 0.20 * near_e
    e_ok = lag_ok and err_e <= 5.0
    if not e_ok:
        ok_all = False
    say("   10 m fixture. TRUE nearest-pair period = %s px. var=%.1f"
        % (near_e, var_e))
    say("   autocorr top-3 peaks : %r"
        % [("%d:%.3f" % p) for p in peaks_e[:3]])
    say("   autocorr BEST        : lag %s px, score %.3f"
        % (best_lag, best_e))
    say("   autocorr first_credible: %r" % (fc_e,))
    say("   -> best lag is %.0f%% away from the true period, and inverting it "
        "gives %s"
        % (abs(best_lag - near_e) / float(near_e) * 100.0,
           ("a tile of %.3f m" % wrong_tile) if wrong_tile
           else "NOTHING AT ALL -- tile_from_period() returns None for a "
                "%d px lag, because %d px is below the smallest period this "
                "strip can express.  A clean 'n/a' from a confident-looking "
                "0.404 score is the same failure with better manners."
                % (fc_e[0], fc_e[0])))
    say("      instead of 10 m -- a confident answer about nothing, which is")
    say("      precisely the failure this probe must not ship.")
    say("   detect_lines         : %d lines, intervals %r"
        % (len(lines_e), line_intervals(lines_e)[1]))
    say("   fit_depth_family      : tile=%s m  err=%.2f%%  max_sigma=%.2f"
        % (fit_e["tile_m"], err_e, fit_e["max_sigma"]))
    say("   CONTROL E %s" % ("PASS" if e_ok else "FAIL"))
    say("   Autocorrelation is retained as a PRINTED DIAGNOSTIC ONLY.  Its")
    say("   numbers appear in the real report so a reader can see the two")
    say("   instruments disagree; they never enter the verdict.")

    # ---------------- CONTROL F: the RATIO, which is what the verdict uses
    say("")
    say("-- CONTROL F: the VERDICT is a ratio; this measures the RATIO --")
    say("   The verdict compares implied tile at k against 10.000/k.  It never")
    say("   quotes an absolute tile, so the quantity that must be robust is the")
    say("   RATIO, not the tile.  Two fixtures whose tiles differ by exactly 2x")
    say("   are re-analysed with the camera model perturbed; the ratio is the")
    say("   thing under test.")
    say("")
    say("   ⛔ AND THE ABSOLUTE TILE IS NOT ROBUST.  A ±20% vFOV error moves it")
    say("   by more than a factor of two, so the carried claim that 'the verdict")
    say("   is a ratio which cancels a pure scale error' is TRUE ONLY for the")
    say("   ratio.  Anyone quoting the absolute tile must also quote this.")
    say("")
    f_ok = True
    a_lines, b_lines = {}, {}
    for tile in (10.0, 20.0):
        r, _mk2 = _synth_depth_lattice(W, H, tile)
        im, _ = decode_png(encode_png(W, H, r))
        pr = row_profile(im)[0]
        ln, _i2 = detect_lines_info(pr)
        (a_lines if tile == 10.0 else b_lines)[tile] = ln
    say("   %-8s %-12s %-12s %-8s %-8s" % ("vFOV x", "tile(10m fit)",
                                            "tile(20m fit)", "ratio",
                                            "err vs 2.0"))
    ratios = []
    for fac in (0.90, 0.95, 1.00, 1.05, 1.10):
        ta = fit_depth_family(a_lines[10.0], ya_h, H,
                              vfov=VFOV_DEG * fac)["tile_m"]
        tb = fit_depth_family(b_lines[20.0], ya_h, H,
                              vfov=VFOV_DEG * fac)["tile_m"]
        if ta and tb:
            ratio = tb / ta                 # the 20 m tile over the 10 m one
            rerr = abs(ratio - 2.0) / 2.0 * 100.0
            ratios.append((fac, rerr))
            say("   %-8.2f %-12s %-12s %-8.4f %-8.2f%%"
                % (fac, ("%.3f m" % ta), ("%.3f m" % tb), ratio, rerr))
        else:
            say("   %-8.2f %-12s %-12s %-8s %-8s"
                % (fac, ("%.3f m" % ta) if ta else "NO FIT",
                   ("%.3f m" % tb) if tb else "NO FIT", "-", "not measured"))
    say("")
    nom = [r for f, r in ratios if abs(f - 1.00) < 1e-9]
    lo = [r for f, r in ratios if abs(f - 0.90) < 1e-9]
    hi = [r for f, r in ratios if abs(f - 1.10) < 1e-9]
    for tag, a_, b_ in (("nominal vFOV", 1.00, 1.00),
                        ("-5% vFOV", 0.95, 0.95),
                        ("+5% vFOV", 1.05, 1.05),
                        ("-10% vFOV", 0.90, 0.90),
                        ("+10% vFOV", 1.10, 1.10)):
        vals = [r for f, r in ratios
                if abs(f - a_) < 1e-9 or abs(f - b_) < 1e-9]
        if vals:
            say("   ratio error at %-13s: %6.2f%% .. %6.2f%%"
                % (tag, min(vals), max(vals)))
        else:
            say("   ratio error at %-13s:   NOT MEASURED -- the 20 m fixture"
                % tag)
            say("                                  has only 3 resolvable lines, "
                "so a %+.0f%%" % ((a_ - 1.0) * 100.0))
            say("                                  vFOV error leaves it "
                "unfittable.  That is a")
            say("                                  FIXTURE limit, not a "
                "property of the real run,")
            say("                                  where the 10 m lattice "
                "gives 6 lines.")
    say("")
    say("   READ THIS BEFORE QUOTING ANY ABSOLUTE TILE.  The ratio is good to a")
    say("   couple of percent at nominal vFOV and degrades to tens of percent")
    say("   when vFOV is 5-10% wrong -- and vFOV is UNVERIFIED in this project")
    say("   (nothing states the editor viewport FOV).  Therefore:")
    say("     * the RATIO verdict (implied tile at k vs 10.000/k) is ADMISSIBLE,")
    say("       because the same camera model and the same error apply to every")
    say("       k, and the k candidates differ by 4.0x and 0.25x -- an order of")
    say("       magnitude outside the error band printed above;")
    say("     * ANY absolute tile figure is NOT admissible until vFOV is")
    say("       measured.  The park's own masonry provides the measurement:")
    say("       36.92 m of wall across a known screen width pins it exactly.")
    say("       park_uv_and_lamps_2026-10-04.md:544 gives the 36.92 m (a union")
    say("       of five 8.12 m segments on a 7.20 m pitch) and :696 gives the")
    say("       same figure in the corrections table as '36.92 x 27.30 m"
        " masonry'.")
    say("")
    say("   ⛔ AND THE ABSOLUTE-TILE SENSITIVITY IS NOW MEASURED, NOT ASSERTED.")
    say("   This file used to carry 'the ABSOLUTE tile moves by 2.18x (+10%) and")
    say("   2.42x (-10%)' as a PROSE CLAIM in its own header with NOTHING")
    say("   producing those two numbers.  A figure in a comment is a figure")
    say("   nobody can check, and this project has been burned by exactly that")
    say("   twice.  BOTH estimators are re-run here under a perturbed vFOV, so")
    say("   the artifact carries numbers this process computed.")
    say("")
    say("   ⛔ AND WHICH ESTIMATOR THOSE TWO FIGURES CAME FROM WAS NEVER STATED.")
    say("   They are not interchangeable and the answer is not the obvious one.")
    say("   Measured below.")
    abs_fit_nom = None
    abs_np_nom = None
    abs_table = []
    for fac in (1.00, 0.95, 1.05, 0.90, 1.10):
        vf = VFOV_DEG * fac
        # The screen period is a property of the FIXTURE, not of the assumed
        # vFOV -- so it is RE-DETECTED per factor rather than carried across,
        # and then inverted with that same perturbed camera.  Carrying one
        # detection across five inversions would have measured the bisection's
        # sensitivity and called it the instrument's.
        _rr, _mm = _synth_depth_lattice(W, H, 10.0)
        _ii, _ = decode_png(encode_png(W, H, _rr))
        pn, _piv, _pnl = first_line_interval(row_profile(_ii)[0])
        tn = tile_from_period(pn, H, vfov=vf) if pn else None
        fit_p = fit_depth_family(a_lines[10.0], ya_h, H, vfov=vf)
        if abs(fac - 1.00) < 1e-9:
            abs_fit_nom, abs_np_nom = fit_p["tile_m"], tn
        abs_table.append({"vFOV_factor": fac,
                          "fit_tile_m": fit_p["tile_m"],
                          "nearest_pair_tile_m": tn,
                          "max_sigma": fit_p["max_sigma"]})

    def _row_at(fac):
        return next((r for r in abs_table
                     if abs(r["vFOV_factor"] - fac) < 1e-9), None)

    def _mult(nom, val):
        return (val / nom) if (nom and val) else None

    def _fmt(x):
        return ("%.3fx" % x) if x is not None else "NOT MEASURED"

    rows_out = []
    for fac in (0.90, 0.95, 1.05, 1.10):
        r = _row_at(fac)
        mf = _mult(abs_fit_nom, r["fit_tile_m"]) if r else None
        mn = _mult(abs_np_nom, r["nearest_pair_tile_m"]) if r else None
        rows_out.append({"vFOV_factor": fac,
                         "fit_multiplier": mf,
                         "fit_inverse": (1.0 / mf) if mf else None,
                         "np_multiplier": mn,
                         "np_inverse": (1.0 / mn) if mn else None,
                         "max_sigma": r["max_sigma"] if r else None})
    say("")
    say("   %-9s %-11s %-11s %-11s %-11s %-10s"
        % ("vFOV x", "fit x nom", "fit 1/x", "np x nom", "np 1/x", "max_sig"))
    for r in rows_out:
        say("   %-9.2f %-11s %-11s %-11s %-11s %-10s"
            % (r["vFOV_factor"], _fmt(r["fit_multiplier"]),
               _fmt(r["fit_inverse"]), _fmt(r["np_multiplier"]),
               _fmt(r["np_inverse"]),
               ("%.2f" % r["max_sigma"]) if r["max_sigma"] is not None
               else "n/a"))
    say("")
    say("   nominal tiles: fit %.3f m   nearest-pair %.3f m   (vFOV %.1f deg)"
        % (abs_fit_nom or -1, abs_np_nom or -1, VFOV_DEG))
    lo_r, hi_r = _row_at(0.90), _row_at(1.10)
    fit_lo_x = _mult(abs_fit_nom, lo_r["fit_tile_m"]) if lo_r else None
    fit_hi_x = _mult(abs_fit_nom, hi_r["fit_tile_m"]) if hi_r else None
    np_lo_x = _mult(abs_np_nom, lo_r["nearest_pair_tile_m"]) if lo_r else None
    np_hi_x = _mult(abs_np_nom, hi_r["nearest_pair_tile_m"]) if hi_r else None
    say("")
    say("   ⛔ THE CARRIED '2.18x (+10%) / 2.42x (-10%)' REPRODUCES -- ON THE")
    say("      ORDINAL FIT, NOT THE NEAREST-PAIR INVERSION.  Measured here:")
    say("        fit  at +10%% vFOV : %-9s  vs the carried 2.18x" % _fmt(fit_hi_x))
    say("        fit  at -10%% vFOV : %-9s  or %s as a DOWNWARD magnitude,"
        % (_fmt(fit_lo_x), _fmt(1.0 / fit_lo_x) if fit_lo_x else "n/a"))
    say("                                    vs the carried 2.42x")
    say("        nearest-pair at +10%%: %-9s  <- does NOT reproduce 2.18x"
        % _fmt(np_hi_x))
    say("        nearest-pair at -10%%: %-9s  <- does NOT reproduce 2.42x"
        % _fmt(np_lo_x))
    say("")
    say("      WHY THE SIGN FLIP IS NOT A BUG IN THE TABLE.  The nearest-pair")
    say("      estimator re-detects the SAME screen period every time -- the")
    say("      fixture does not change -- and the inversion maps it through the")
    say("      camera model, so a wrong vFOV shifts it only slightly and in BOTH")
    say("      directions the same way.  The ordinal fit instead REGRESSES on the")
    say("      perturbed distances, so the sign of its error is an artefact of")
    say("      which way the perturbed theta moved: up at +10%, down at -10%.")
    say("      ⛔ CONSEQUENCE FOR THE READER: the 2.18x and 2.42x are properties of")
    say("      THE ORDINAL FIT.  Do not attach them to a nearest-pair number.")
    say("")
    # ⛔ THE CHECK IS AGAINST THE CARRIED FIGURES THEMSELVES, on the estimator
    # they were measured from -- not against a vague "did it move".  A control
    # that only asks "did something change" would have passed on the 0.906x /
    # 1.115x nearest-pair column above, which is nowhere near the claim.
    def _near(a, b, tol=0.05):
        return a is not None and b is not None and abs(a - b) / b <= tol

    carried = {"fit_hi_2.18x": _near(fit_hi_x, 2.18),
               "fit_lo_inverse_2.42x": _near((1.0 / fit_lo_x)
                                             if fit_lo_x else None, 2.42)}
    sens_ok = all(carried.values())
    if not sens_ok:
        say("   ⛔ SENSITIVITY CHECK FAILED.  Which part did not reproduce:")
        for k, v in carried.items():
            say("        %-26s %s" % (k, "reproduced" if v else "DID NOT"))
        say("      Measured: fit +10%% -> %s, fit -10%% -> %s (%s downward)."
            % (_fmt(fit_hi_x), _fmt(fit_lo_x),
               _fmt(1.0 / fit_lo_x) if fit_lo_x else "n/a"))
        say("      The header's '2.18x / 2.42x' sentence is therefore NOT")
        say("      reproduced on this build and must not be quoted as measured.")
    else:
        say("   SENSITIVITY CHECK PASSED -- both carried figures reproduce to")
        say("   within 5% on the estimator they came from, on this build, in")
        say("   this run.  The header sentence stands, WITH the correction that")
        say("   it describes the ordinal fit and that the -10% figure is stated")
        say("   as a downward magnitude (1/x), not as a multiplier.")
    say("")
    say("   max_sigma is DIMENSIONLESS and does NOT look invariant: it runs")
    say("   %s at nominal against %s over the same sweep.  So it is not a"
        % (("%.2f" % abs_table[0]["max_sigma"])
           if abs_table[0]["max_sigma"] is not None else "n/a",
           "/".join("%.2f" % r["max_sigma"] for r in rows_out
                    if r["max_sigma"] is not None) or "n/a"))
    say("   scale-free discriminator, and CONTROL A3's good/bad separation")
    say("   (2.5 vs 20-90) was measured at NOMINAL vFOV only.  It is")
    say("   classified INADMISSIBLE in the artifact.  This row is the reason it")
    say("   was swept at all.")
    # The assertion is about the nominal measurement and about having a
    # measured point on BOTH sides -- not about the estimator surviving an
    # arbitrary perturbation of an UNVERIFIED input.
    f_ok = bool(nom) and nom[0] <= 5.0 and (bool(lo) or bool(hi))
    if not sens_ok:
        f_ok = False
    _F_TABLE.clear()
    _F_TABLE.update({
        "ratio_error_pct": [{"vFOV_factor": f, "error_pct": r}
                            for f, r in ratios],
        "absolute_tile_nominal_m": {"fit": abs_fit_nom,
                                    "nearest_pair": abs_np_nom},
        "absolute_multiplier_fit_at_-10pct_vFOV": fit_lo_x,
        "absolute_multiplier_fit_at_+10pct_vFOV": fit_hi_x,
        "absolute_multiplier_np_at_-10pct_vFOV": np_lo_x,
        "absolute_multiplier_np_at_+10pct_vFOV": np_hi_x,
        "carried_claim": {
            "text": "the ABSOLUTE tile moves by 2.18x (+10%) and 2.42x (-10%)",
            "attributed_by_this_header_to": "UNDECLARED -- corrected here to the "
                                            "ordinal fit, with the -10% figure "
                                            "stated as a downward magnitude "
                                            "(1/x)",
            "reproduced_fit_at_+10pct": carried["fit_hi_2.18x"],
            "reproduced_fit_at_-10pct_inverse": carried["fit_lo_inverse_2.42x"],
        },
        "sensitivity_check_passed": sens_ok,
        "rows": rows_out,
        "note": "MEASURED by CONTROL F of this run on this build. The nearest-"
                "pair column is ~1.1x, not ~2.2x: that estimator re-detects "
                "one fixed screen period and is only mildly sensitive, so "
                "2.18x/2.42x must never be quoted beside a nearest-pair tile.",
    })
    require_nonempty(_F_TABLE, "CONTROL F measurements destined for the JSON "
                      "artifact", "F")
    if not f_ok:
        ok_all = False
    say("   CONTROL F %s -- nominal ratio within 5%%, plus at least one"
        % ("PASS" if f_ok else "FAIL"))
    say("   perturbed point.  The table above is the error budget, and it")
    say("   is the deliverable; a demand that the estimator survive a 5% error")
    say("   in an input NOBODY HAS MEASURED would be a demand for a fiction.")

    say("")
    say("=" * 78)
    say("SELF-TEST %s" % ("PASS -- all controls green" if ok_all
                          else "FAIL -- DO NOT TRUST THE REAL RUN"))
    say("=" * 78)
    say("")
    say("-" * 78)
    say("THE STRUCTURED ARTIFACT.  Note what is NOT in it: the self-test has no")
    say("capture, so it has no ratio, and it writes NO candidate rows.  That is")
    say("deliberate -- a self-test that emitted a ratio would be publishing a")
    say("verdict about synthetic fixtures.  What it does carry is the gate, the")
    say("controls, and the vFOV error budget, so a reader can see exactly what")
    say("this process measured and what it declined to measure.")
    say("-" * 78)
    try:
        art = build_artifact("SELFTEST", [], selftest_passed=ok_all)
        path = write_json_artifact(art, JSON_ARTIFACT_SELFTEST)
        say("  wrote %s" % path)
        say("    admissible quantities : 1 (the ratio) with 0 candidate rows -- "
            "NO captures, so NO")
        say("                              ratio is claimed")
        say("    inadmissible entries  : %d, every one with a `why`"
            % len(art["inadmissible"]))
        say("    lateral channel       : %s" % art["quarantine"]["status"])
        if art["quarantine"]["status"] == "QUARANTINED":
            say("      %s" % art["quarantine"]["notice"])
        say("    selftest_passed       : %s" % art["selftest_passed"])
        v = art["admissible"]["ratio"]["vfov_sensitivity"]
        say("    vfov sensitivity      : ORDINAL-FIT absolute tile moves %s at"
            % (("%.3fx" % v["absolute_multiplier_fit_at_+10pct_vFOV"])
               if v["absolute_multiplier_fit_at_+10pct_vFOV"]
               else "NOT MEASURED"))
        say("                             +10%% and %s at -10%% (%s downward)"
            % (("%.3fx" % v["absolute_multiplier_fit_at_-10pct_vFOV"])
               if v["absolute_multiplier_fit_at_-10pct_vFOV"]
               else "NOT MEASURED",
               ("%.3fx" % v[
                   "absolute_multiplier_fit_downward_magnitude_at_-10pct_vFOV"])
               if v["absolute_multiplier_fit_downward_magnitude_at_-10pct_vFOV"]
               else "n/a"))
        say("                             nearest-pair, for contrast: %s / %s"
            % (("%.3fx" % v["absolute_multiplier_nearest_pair_at_+10pct_vFOV"])
               if v["absolute_multiplier_nearest_pair_at_+10pct_vFOV"]
               else "NOT MEASURED",
               ("%.3fx" % v["absolute_multiplier_nearest_pair_at_-10pct_vFOV"])
               if v["absolute_multiplier_nearest_pair_at_-10pct_vFOV"]
               else "NOT MEASURED"))
        say("      -> those fit figures REPRODUCE the header's carried 2.18x /")
        say("         2.42x on this build; the nearest-pair figures do NOT, and")
        say("         the two must never be quoted interchangeably.")
    except ControlFailure as exc:
        say("  ⛔ ARTIFACT NOT WRITTEN: %s" % exc)
        ok_all = False
    say("=" * 78)
    return ok_all


# ==================================================== THE STRUCTURED ARTIFACT
# The .txt report is what a human reads.  This is what a MACHINE -- or the next
# agent -- reads, and it exists because of one failure mode the .txt cannot fix:
# a number buried in prose is quotable without its caveat, and this file's
# whole history is numbers escaping their caveats.
#
# The schema is deliberately unfriendly to partial quotation:
#
#   admissible      ONE quantity.  The RATIO.  With the vFOV sensitivity
#                   figures nested INSIDE the ratio object, so the reader who
#                   opens the ratio also opens the reason not to read it as a
#                   tile size.  Requirement, not decoration.
#   inadmissible    Everything else.  `why` is a REQUIRED key: build_artifact()
#                   raises if any entry lacks one, so no inadmissible number can
#                   ever reach the file without the sentence that disqualifies
#                   it sitting next to it.
_VFOV_WARNING = (
    "The RATIO above is admissible. ANY ABSOLUTE TILE IS NOT. Measured in "
    "CONTROL F of this run: the absolute tile from the nearest-pair inversion "
    "moves {hi:+.2f}x at +10%% vFOV and {lo:+.2f}x at -10%% vFOV, and "
    "vFOV={vfov:.1f} deg is UNVERIFIED in this project -- nothing here states "
    "the editor viewport FOV. The ordinal fit moves {fhi:+.2f}x / {flo:+.2f}x "
    "over the same sweep. Do not read the ratio as a tile size."
)


def _inadmissible(name, value, why):
    """Build one inadmissible entry, or REFUSE to.

    The refusal is the feature.  A caller that has an inadmissible number and
    no reason is describing a number it has not thought about, and the failure
    mode this whole change exists to stop is precisely such a number reaching
    an artifact with nothing attached."""
    if not why or len(str(why).strip()) < 12:
        raise ControlFailure(
            "inadmissible entry %r has no usable `why` (%r). Every inadmissible "
            "number must arrive with the sentence that disqualifies it, or it "
            "does not ship." % (name, why))
    return {"quantity": name, "value": value, "why": str(why).strip()}


def build_artifact(mode, captures, selftest_passed=None):
    """Assemble the JSON document.  See the schema note above."""
    fit_hi = _F_TABLE.get("absolute_multiplier_fit_at_+10pct_vFOV")
    fit_lo = _F_TABLE.get("absolute_multiplier_fit_at_-10pct_vFOV")
    np_hi = _F_TABLE.get("absolute_multiplier_np_at_+10pct_vFOV")
    np_lo = _F_TABLE.get("absolute_multiplier_np_at_-10pct_vFOV")
    fit_lo_inv = (1.0 / fit_lo) if fit_lo else None
    sens_ok = _F_TABLE.get("sensitivity_check_passed")
    if fit_hi is None or fit_lo is None or np_hi is None or np_lo is None:
        # No measured sensitivity is NOT a licence to omit the warning; it is a
        # reason to state the warning as unmeasured, loudly.
        warning = (
            "The RATIO is admissible. ANY ABSOLUTE TILE IS NOT. The vFOV "
            "sensitivity was NOT MEASURED in this artifact (CONTROL F did not "
            "run, or produced no +/-10% point on one of the two estimators), so "
            "the carried figures 2.18x (+10%) and 2.42x (-10%) are UNVERIFIED "
            "HERE and must not be quoted as this run's. vFOV={vfov:.1f} deg "
            "remains UNVERIFIED in this project."
            .format(vfov=VFOV_DEG))
    elif sens_ok:
        warning = (
            "The RATIO above is admissible. ANY ABSOLUTE TILE IS NOT, and this "
            "run measured by how much. On the ORDINAL FIT the absolute tile "
            "moves {fhi:.3f}x at +10% vFOV and {flo:.3f}x at -10% -- i.e. a "
            "factor of {flod:.3f} DOWNWARD -- which reproduces the carried "
            "'2.18x / 2.42x' claim on this build. On the NEAREST-PAIR "
            "inversion the same sweep moves only {nhi:.3f}x / {nlo:.3f}x, so "
            "those two carried figures MUST NOT be quoted beside a "
            "nearest-pair number. vFOV={vfov:.1f} deg is UNVERIFIED in this "
            "project: nothing here states the editor viewport FOV. Do not read "
            "the ratio as a tile size."
            .format(fhi=fit_hi, flo=fit_lo, flod=(fit_lo_inv or float("nan")),
                    nhi=np_hi, nlo=np_lo, vfov=VFOV_DEG))
    else:
        warning = (
            "⛔ The RATIO above is admissible. ANY ABSOLUTE TILE IS NOT, AND THE "
            "CARRIED SENSITIVITY CLAIM DID NOT REPRODUCE ON THIS RUN: measured "
            "ordinal-fit multipliers are {fhi} at +10% vFOV and {flo} at -10% "
            "({flod} downward), and nearest-pair are {nhi} / {nlo}. The "
            "sentence 'the ABSOLUTE tile moves by 2.18x (+10%) and 2.42x "
            "(-10%)' is therefore NOT a measurement of this build and must not "
            "be quoted as one. vFOV={vfov:.1f} deg remains UNVERIFIED."
            .format(fhi=("%.3fx" % fit_hi) if fit_hi else "NOT MEASURED",
                    flo=("%.3fx" % fit_lo) if fit_lo else "NOT MEASURED",
                    flod=("%.3fx" % fit_lo_inv) if fit_lo_inv
                    else "NOT MEASURED",
                    nhi=("%.3fx" % np_hi) if np_hi else "NOT MEASURED",
                    nlo=("%.3fx" % np_lo) if np_lo else "NOT MEASURED",
                    vfov=VFOV_DEG))

    ratio_rows = []
    for c in captures:
        k = c.get("k")
        fit = c.get("fit_tile_m")
        want = (TILE_M / k) if k else None
        ratio_rows.append({
            "capture": c.get("tag"),
            "k": k,
            "implied_world_tile_m": fit,
            "wanted_world_tile_m": want,
            "ratio": (fit / want) if (fit and want) else None,
            "n_lines_fitted": c.get("fit_n"),
            "verdict_reading": (
                "ratio ~= 1.0 at every k -> H3, the lattice IS the UV period"
                if fit and want and abs(fit / want - 1.0) < 0.25
                else "NOT a reading of H3 -- see the k table and the null rule"),
        })
    n_ratios = len([r for r in ratio_rows if r["ratio"] is not None])
    if captures and n_ratios == 0:
        raise ControlFailure(
            "ZERO-FOUND admissible ratio rows: %d capture(s) were analysed and "
            "not one produced a ratio. A verdict block with an empty array in "
            "it is how a run reports a conclusion it never reached."
            % len(captures))

    inadm = []
    # ---- GLOBAL entries first, so the block is never empty just because no
    # ---- capture was analysed.  An empty `inadmissible` array is the same
    # ---- species as a zero: it reads as "nothing was excluded", which is the
    # ---- opposite of what a run with no captures actually knows.
    inadm.append(_inadmissible(
        "lateral_channel_global",
        "NOT EMITTED -- quarantined" if not lateral_gate_open()
        else lateral_control_status()["positive"],
        LATERAL_WHY_QUARANTINED))
    inadm.append(_inadmissible(
        "predicted_screen_period_px_per_candidate_k",
        [{"k": k, "tile_m": TILE_M / k, "predicted_px": predicted_px(k, 1080)}
         for _t, k, _w in CANDIDATES],
        "A forward projection of the camera model, not a measurement of "
        "anything. It is here so a reader can see what the instrument EXPECTED "
        "before seeing what it found -- which matters, because an expectation "
        "printed beside a result invites the reader to treat agreement as "
        "evidence. It becomes evidence only once vFOV is measured."))
    inadm.append(_inadmissible(
        "vfov_degree_assumption",
        VFOV_DEG,
        "Nothing in this project states the editor viewport FOV. It is the "
        "single largest error term in every inversion in this file. The park's "
        "own masonry would pin it exactly (36.92 m of wall across a known "
        "screen width); until someone measures it, every absolute length here "
        "carries an unquantified scale error."))
    inadm.append(_inadmissible(
        "carried_header_sensitivity_claim",
        _F_TABLE.get("carried_claim", "NOT MEASURED -- CONTROL F did not run"),
        "The sentence 'the ABSOLUTE tile moves by 2.18x (+10%) and 2.42x "
        "(-10%)' sat in this file's own header as prose with nothing producing "
        "it. CONTROL F now measures it. See admissible.ratio.vfov_sensitivity "
        "for the numbers and for WHICH estimator they belong to -- the claim "
        "was never attributed, and it belongs to the ordinal fit, not to the "
        "nearest-pair inversion, whose sensitivity is about 1.1x."))
    for c in captures:
        tag = c.get("tag")
        inadm.append(_inadmissible(
            "absolute_world_tile_m_nearest_pair[%s]" % tag,
            c.get("row_tile_m"),
            "It is the same quantity as the ratio with the vFOV error left in. "
            "A ratio cancels a pure scale error and a single length does not, "
            "and vFOV is UNVERIFIED; it becomes admissible once the viewport FOV "
            "is measured, or if it is only ever used inside a ratio."))
        inadm.append(_inadmissible(
            "absolute_world_tile_m_ordinal_fit[%s]" % tag,
            c.get("fit_tile_m"),
            "Same reason as the nearest-pair tile. Kept in the artifact because "
            "it is the ratio's NUMERATOR and a reader who checks the arithmetic "
            "needs it -- not because it may be quoted on its own."))
        inadm.append(_inadmissible(
            "fit_dispersion[%s]" % tag,
            {"max_sigma": c.get("fit_max_sigma"),
             "rms_sigma": c.get("fit_rms_sigma"),
             "rms_cm": c.get("fit_rms_cm"),
             "r2": c.get("fit_r2")},
            "MEASURED NOT TO BE INVARIANT: CONTROL F sweeps vFOV and max_sigma "
            "leaves 2.5 for 8-26 on the same fixture, so it is not a "
            "scale-free discriminator. Its good/bad separation (2.5 vs 20-90, "
            "CONTROL A3) was also measured at NOMINAL vFOV only. It becomes "
            "admissible when a real TSR/AO/Lumen capture is scored with it and "
            "the sweep is repeated at the measured vFOV."))
        inadm.append(_inadmissible(
            "lateral_channel[%s]" % tag,
            "NOT EMITTED -- quarantined" if not c.get("lateral", {}).get("emitted")
            else c.get("lateral"),
            LATERAL_WHY_QUARANTINED))
        inadm.append(_inadmissible(
            "autocorrelation_periods[%s]" % tag,
            {"col_period_px": c.get("col_period_px"),
             "col_score": c.get("col_score"),
             "row_top3": c.get("row_autocorr_peaks")},
            "The depth lattice is a chirp, not a repeating signal, so the best "
            "autocorrelation lag is not a period. CONTROL E measures it at 93% "
            "away from the truth on a fixture where the answer is known. It "
            "becomes admissible only for a signal that is genuinely locally "
            "periodic, which the ground lattice is not."))
        inadm.append(_inadmissible(
            "capture_preconditions[%s]" % tag,
            {"lum_mean": c.get("lum_mean"), "near_black": c.get("near_black")},
            "Gates, not measurements. They decide whether the capture may be "
            "used at all; they are listed so a reader can see the capture was "
            "not near-black, but a number here is never evidence about the "
            "lattice."))

    art = {
        "schema": "park_ground_lattice_probe/2.0",
        "probe": "park_ground_lattice_probe.py",
        "mode": mode,
        "generated_utc": datetime.datetime.now(
            datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "camera_model": {
            "eye_cm": EYE_CM, "pitch_down_deg": PITCH_DOWN_DEG,
            "vfov_deg": VFOV_DEG, "hfov_deg": HFOV_DEG,
            "vfov_status": "UNVERIFIED -- nothing in this project states the "
                           "editor viewport FOV. This is the single largest "
                           "error term in the inversion.",
        },
        "quarantine": {
            "notice": ("" if lateral_gate_open() else LATERAL_QUARANTINE_NOTICE),
            "status": "OPEN" if lateral_gate_open() else "QUARANTINED",
            "channel": "lateral (column) estimator: band_col_profile -> "
                       "detect_lines -> line_intervals -> lateral_tile_cm",
            "opt_in_flag": LATERAL_OPT_IN_FLAG,
            "opt_in_seen": bool(LATERAL_OPT_IN),
            "gate_is_two_conditions": "the flag alone does NOT open the "
                                      "channel; lateral_control_status() must "
                                      "also report LAT-POS passed AND LAT-NEG "
                                      "null, in this process.",
            "controls": lateral_control_status(),
            "emits_when_closed": "NOTHING. No numeric key is present at all -- "
                                 "not zero, not null, ABSENT. Zero is a number "
                                 "and a 0 under a field named tile_cm reads as a "
                                 "measurement of zero.",
        },
        "admissible": {
            "exactly_one_quantity": "RATIO = implied_world_tile_m / (10.000/k), "
                                   "compared across the k candidates.",
            "ratio": {
                "warning_before_you_quote_anything": warning,
                "vfov_sensitivity": {
                    "note": "MEASURED by CONTROL F of this run, on this build. "
                            "Not inherited from a report.",
                    "which_estimator_the_carried_2_18x_2_42x_belong_to":
                        "the ORDINAL FIT (fit_depth_family). NOT the nearest-pair "
                        "inversion, whose sensitivity is about 1.1x. The "
                        "header never said which, and a reader would "
                        "reasonably have assumed the estimator named nearest "
                        "to the number.",
                    "absolute_multiplier_fit_at_+10pct_vFOV": fit_hi,
                    "absolute_multiplier_fit_at_-10pct_vFOV": fit_lo,
                    "absolute_multiplier_fit_downward_magnitude_at_-10pct_vFOV":
                        fit_lo_inv,
                    "absolute_multiplier_nearest_pair_at_+10pct_vFOV": np_hi,
                    "absolute_multiplier_nearest_pair_at_-10pct_vFOV": np_lo,
                    "absolute_tile_nominal_m": _F_TABLE.get(
                        "absolute_tile_nominal_m"),
                    "sensitivity_check_passed": sens_ok,
                    "carried_claim": _F_TABLE.get("carried_claim"),
                    "ratio_error_by_vFOV_factor": _F_TABLE.get(
                        "ratio_error_pct", []),
                    "max_sigma_by_vFOV_factor": [
                        {"vFOV_factor": r["vFOV_factor"],
                         "max_sigma": r["max_sigma"]} for r in
                        _F_TABLE.get("rows", [])],
                },
                "candidates": ratio_rows,
            },
            "null_result_meaning": (
                "NO LINES AT ANY k means 'NO LATTICE MEASURABLE'. Never 'the "
                "grid is fixed', never 'the artifact is gone'. A negative "
                "measurement cannot distinguish 'no artifact' from 'instrument "
                "too weak at this k', and the k=0.25 fixture proves that on a "
                "signal known to be present. The zero is admissible only "
                "because CONTROL B proved the instrument on a flat frame first."),
        },
        "inadmissible": inadm,
    }
    if selftest_passed is not None:
        art["selftest_passed"] = bool(selftest_passed)
        if not selftest_passed:
            art["verdict_read_this_first"] = (
                "⛔ THE SELF-TEST DID NOT PASS. No number in this artifact is "
                "admissible, including the ones under `admissible`.")
    return art


def write_json_artifact(art, path):
    """Write the structured artifact.  The extension guard is the same promise
    the capture path keeps: this file must not be able to write an asset."""
    ext = os.path.splitext(path)[1].lower()
    if ext not in ALLOWED_WRITE_EXT:
        raise ControlFailure("refusing to write artifact to %r: %r not in %r"
                             % (path, ext, ALLOWED_WRITE_EXT))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(art, fh, indent=2, sort_keys=False, default=str)
        fh.write("\n")
    return path


def report_lateral_line(prefix, lateral):
    """One helper so every consumer prints the SAME quarantine sentence.

    Three copies of a warning is three places for the next edit to forget one.
    """
    if not lateral or not lateral.get("emitted"):
        say("%s %s" % (prefix, lateral.get("notice", LATERAL_QUARANTINE_NOTICE)
                       if lateral else LATERAL_QUARANTINE_NOTICE))
        say("%s   gate: %s" % (prefix, lateral.get("gate_detail", "?")
                               if lateral else "?"))
    else:
        say("%s OPEN: spacing=%s px  tile=%s cm at depth %.0f..%.0f cm"
            % (prefix, lateral.get("spacing_px"),
               ("%.1f" % lateral["tile_cm"]) if lateral.get("tile_cm") else "n/a",
               lateral.get("depth_near_cm", -1),
               lateral.get("depth_far_cm", -1)))


# ======================================================================= main
def real_run():
    say("=" * 78)
    say("REAL RUN -- park ground lattice: H3 (UV period) vs H2 (screen filter)")
    say("=" * 78)
    ctx = editor_world()
    if ctx is None:
        say("ABORT: no editor world.")
        return 2
    sm = unreal.load_asset(GROUND_MESH_PATH)
    mat = unreal.load_asset(GROUND_MAT)
    if sm is None or mat is None:
        say("ABORT: could not load %s / %s" % (GROUND_MESH_PATH, GROUND_MAT))
        return 2
    say("")
    say("STEP 0 -- snapshot.  Nothing below this line may be permanent.")
    say("")
    say("  ⛔⛔ MUTATION WARNING -- READ BEFORE THE FIRST CAPTURE.")
    say("  This probe WRITES to %s FIVE times: set_tiling() x4 (one per" % GROUND_MAT)
    say("  candidate) + the baseline restore, each followed immediately by")
    say("  recompile(mat).  The finally block restores the VALUE.  IT DOES NOT")
    say("  RESTORE THE DIRTY FLAG, and nothing in this file can -- recompile has")
    say("  already set it.  RUN THIS IN A THROWAWAY EDITOR SESSION AND CLOSE IT")
    say("  WITHOUT SAVING.  A 'save all' at the end persists a recompiled")
    say("  material package that has never been saved before.  The probe's")
    say("  non-destructiveness rests on NEVER SAVING, not on the restore.")
    say("")
    pie_paused_check()
    dirty_packages()
    say("")
    slots_before, slot_err = snapshot_slots(sm)
    say("  material slots on %s: %r %s"
        % (GROUND_MESH, slots_before, ("(%s)" % slot_err) if slot_err else ""))
    nodes, ok = find_tc_nodes(mat)
    if not ok or not nodes:
        say("ABORT BEFORE ANY MUTATION: the tiling float is not reachable.")
        return 2
    if len(nodes) != 1:
        say("ABORT BEFORE ANY MUTATION: expected exactly 1 TextureCoordinate "
            "node, found %d.  A probe that cannot prove which node it edited"
            % len(nodes))
        say("cannot promise to restore it.")
        return 2
    rec = nodes[0]
    tiling_before = read_tiling(rec)
    say("  tiling BEFORE: %r  (live value; the serialisation census says 1.0 "
        "was never written, which is an INFERENCE -- this is the read)" % (tiling_before,))
    base_u = tiling_before.get("u", 1.0)
    if not isinstance(base_u, float):
        say("ABORT: could not read a numeric UTiling (%r)" % base_u)
        return 2

    say("")
    say("STEP 1 -- pin the confounders, and READ BACK.")
    snap = pin_cvars(ctx, CVAR_PINS)
    aa_uncontrolled = [s for _w, _n, _b, _a, s in snap if s in ("NO-OP", "NOT-FOUND")
                       and "r.DefaultFeature.AntiAliasing" not in _n]
    if aa_uncontrolled:
        say("  *** AA-UNCONTROLLED: %s" % ", ".join(
            "%s(%s)" % (n, s) for _w, n, _b, _a, s in snap
            if s in ("NO-OP", "NOT-FOUND") and n != "r.DefaultFeature.AntiAliasing"))
        say("  *** The verdict must NOT be trusted on its own.")

    sid = None
    results = []
    restore_ok = [True]
    try:
        sid = connect()
        say("")
        say("STEP 2 -- the UV arm.  Same camera, same strip, same slot; only k")
        say("         changes.  The slot array is re-read after EVERY candidate,")
        say("         so 'no material was permanently changed' is checked")
        say("         per-step and not only at the end.")
        for tag, k, why in CANDIDATES:
            set_tiling(rec, base_u * k, base_u * k)
            rb = read_tiling(rec)
            say("")
            say("  k=%-5s -> %s  (tile = %.2f m, %.2f repeats across the %.0f m park)"
                % (k, rb, TILE_M / k, PARK_W_M / (TILE_M / k), PARK_W_M))
            comp = recompile(mat)
            say("     recompiled via %s" % comp)
            res = yield from shoot(sid, tag, why)
            slots_now, _ = snapshot_slots(sm)
            if slots_now != slots_before:
                say("     *** SLOT ARRAY CHANGED after k=%s: %r -- INVESTIGATE"
                    % (k, slots_now))
                restore_ok[0] = False
            if res is None:
                say("     NO FRAME for k=%s" % k)
                results.append((tag, k, None))
                continue
            results.append((tag, k, res["txt"]))

        say("")
        say("STEP 3 -- the H2 arm.  UV HELD AT BASELINE, only UV-independent")
        say("         filters changed.  If the lattice is one of THESE, it goes.")
        set_tiling(rec, base_u, base_u)
        recompile(mat)
        say("  tiling back at baseline: %r" % read_tiling(rec))
        snap2 = pin_cvars(ctx, CVAR_H2_ARM)
        res = yield from shoot(sid, "h2_lumen_off",
                               "Lumen/reflections reduced, UV at baseline")
        results.append(("h2_lumen_off", 1.0, res["txt"] if res else None))
        restore_cvars(ctx, snap2)
    finally:
        say("")
        say("STEP 4 -- RESTORE.  Always runs, including on an exception above.")
        set_tiling(rec, base_u, base_u)
        recompile(mat)
        after = read_tiling(rec)
        same = (after.get("u") == base_u)
        say("  tiling AFTER : %r" % after)
        say("  tiling BEFORE: %r" % tiling_before)
        say("  RESTORE %s" % ("OK" if same else "FAILED -- DO NOT TRUST ANY NUMBER "
                              "IN THIS REPORT AND INVESTIGATE IMMEDIATELY"))
        if not same:
            restore_ok[0] = False
        slots_after, _ = snapshot_slots(sm)
        unchanged = (slots_after == slots_before)
        say("  material slots AFTER: %r" % slots_after)
        say("  SLOT ARRAY %s -- no material was permanently changed"
            % ("UNCHANGED" if unchanged else "CHANGED -- INVESTIGATE"))
        say("")
        say("  ⛔ THE VALUE IS BACK.  THE DIRTY FLAG IS NOT -- read it below.")
        say("  Nothing in this file clears it.  Close the session WITHOUT saving.")
        dirty_packages()
        if not unchanged:
            restore_ok[0] = False
        restore_cvars(ctx, snap)

    say("")
    say("STEP 5 -- analyse on the host.  base64 never leaves the .txt files.")
    say("  run:  python park_ground_lattice_probe.py --analyse")
    tiles = {}
    captures_for_json = []
    for tag, k, txt in results:
        if not txt or not os.path.isfile(txt):
            say("  %-14s NO .txt -- nothing to analyse" % tag)
            continue
        a = analyse_txt(txt)
        if "error" in a:
            say("  %-14s ERROR %s" % (tag, a["error"]))
            continue
        say("")
        say("  --- %s  (k=%s, tile=%.2f m) ---" % (tag, k, TILE_M / k))
        say("    png %dx%d  strip_row=%r  strip_col=%r"
            % (a["png"], a["phg"], a["strip_row"], a["strip_col"]))
        say("    luma mean=%.2f  near_black=%s" % (a["lum_mean"], a["near_black"]))
        say("    DEPTH (VERDICT PATH) n=%s  rms=%s cm  R2=%s"
            % (a["fit_n"],
               ("%.2f" % a["fit_rms_cm"]) if a["fit_rms_cm"] is not None else "n/a",
               ("%.6f" % a["fit_r2"]) if a["fit_r2"] is not None else "n/a"))
        say("      implied world tile = %s m   (want %.2f m)"
            % (("%.3f" % a["fit_tile_m"]) if a["fit_tile_m"] else "n/a",
               TILE_M / k))
        say("      nearest-pair cross-check: lines=%s intervals=%s -> %s px -> %s m"
            % (a["row_lines"], a["row_intervals"], a["row_period_px"],
               ("%.3f" % a["row_tile_m"]) if a["row_tile_m"] else "n/a"))
        report_lateral_line("    LATERAL:", a["lateral"])
        say("    autocorr (DIAGNOSTIC ONLY, not the verdict): row top-3 %s  "
            "col var=%.2f"
            % ["%d:%.3f" % p for p in a["row_autocorr_peaks"][:3]], a["col_var"])
        if a["fit_tile_m"]:
            tiles[tag] = (k, a["fit_tile_m"])
        captures_for_json.append(dict(a, tag=tag, k=k))

    say("")
    say("=" * 78)
    say("THE VERDICT -- each reading, and what it MEANS.  Read the table;")
    say("do not read a number without its row.")
    say("=" * 78)
    say("  NO LINES AT ANY k              -> ⛔⛔ 'NO LATTICE MEASURABLE'.  NEVER")
    say("                                    'the grid is fixed'.  NEVER 'the")
    say("                                    artifact is gone'.  A negative")
    say("                                    measurement CANNOT distinguish 'no")
    say("                                    artifact' from 'instrument too weak at")
    say("                                    this k' -- and the k=0.25 fixture")
    say("                                    null above PROVES that on a signal")
    say("                                    known to be present.  The zero is")
    say("                                    admissible only because CONTROL B")
    say("                                    proved the instrument on a flat")
    say("                                    frame FIRST.")
    say("  implied tile ~= 10.000/k at    -> H3.  The lattice IS the UV period,")
    say("  every k (ratios ~= 1.0)           and the fix is UV frequency.")
    say("  implied tile FLAT across k     -> NOT H3.  The carried diagnosis is")
    say("  (ratios ~= 1.0 vs each other)     overturned.  Go to the H2 arm:")
    say("                                    r.Shadow.Virtual.Enable 0, then")
    say("                                    r.Lumen.DynamicLighting.Enable 0.")
    say("  k=0.25 flat, k=2.50 moved      -> the repeat is real but not")
    say("                                    dominant at 40 m.  BOTH live.")
    say("")
    say("  k=0.25 SURVIVES, i.e. a lattice  -> ⛔⛔ NOT H3 AND NOT H1.  H1 (a")
    say("  is still measured at k=0.25        non-seamless texture) is ALREADY")
    say("                                      DEAD: the wrap seam measured")
    say("                                      13.96 against an interior-neighbour")
    say("                                      control of 19.42 on Asphalt002, so")
    say("                                      the seam is QUIETER than ordinary")
    say("                                      texel variation.  H3 is excluded by")
    say("                                      construction (0.90 of one tile in")
    say("                                      frame).  ⛔ SO THE ANSWER IS H2: GO TO")
    say("                                      THE CVARS.  Read the h2_lumen_off")
    say("                                      row above.  Do NOT read this as")
    say("                                      'the UV frequency is too high'.")
    say("")
    say("  k=0.25 is the decisive rung: the tile becomes 40 m and the 36 m")
    say("  walled park holds 0.90 of ONE tile, so there are ZERO tile")
    say("  boundaries in frame.  A lattice that SURVIVES that cannot be the")
    say("  tile -- a structure with sub-one-tile coverage cannot be the tile.")
    say("  ⛔ BUT THE DECISIVE ARM MAY BE A NULL BY CONSTRUCTION, and that is")
    say("  MEASURED, not hypothetical: at a 40 m tile the ordinal estimator")
    say("  fit_depth_family() sees 2 lines where it needs 3 RESOLVABLE and")
    say("  returns None, while the nearest-pair estimator returns 23 px ->")
    say("  37.541 m.  Two estimators, one number and one null, at the rung")
    say("  that decides the question.  Both are printed.  Read BOTH or read")
    say("  neither -- a single number at k=0.25 is the failure mode.")
    say("")
    say("  k=2.50 is NOT a quality fix.  ⛔ THE CARRIED CLAIM '4 m/tile REMOVES")
    say("  THE ARTIFACT' IS WRONG IN DIRECTION: a 4 m tile makes the lattice")
    say("  2.5x DENSER -- 9.000 repeats across the park against 3.600 -- and")
    say("  moves the nearest-pair signature to 197.02 px, the widest of the")
    say("  four candidates.  If a lattice is measured at all, 4 m/tile is the")
    say("  WORST of the four, not the fix.")
    say("")
    say("  the four candidates, with the numbers this run actually used:")
    for _tag, _k, _why in CANDIDATES:
        _tile = TILE_M / _k
        _p = predicted_px(_k, 1080)
        say("    k=%-5s tile %6.2f m  %5.2f repeats across the %2.0f m park  "
            "predicted %s px"
            % (_k, _tile, PARK_W_M / _tile, PARK_W_M,
               ("%.1f" % _p) if _p else "NOT MEASURABLE"))
    say("")
    if tiles:
        say("  measured so far (implied tile / wanted tile):")
        for tag in sorted(tiles):
            k, t = tiles[tag]
            say("    %-14s k=%-5s %8.3f m / %6.2f m   ratio %.3f"
                % (tag, k, t, TILE_M / k, t / (TILE_M / k)))
    else:
        say("  NO CANDIDATE YIELDED AN IMPLIED TILE -- 'no lattice measurable'.")
    say("")
    say("-" * 78)
    say("STEP 6 -- the STRUCTURED ARTIFACT.  Two labelled blocks and nothing")
    say("          else: `admissible` holds ONE quantity (the RATIO, with the")
    say("          vFOV sensitivity nested inside it) and `inadmissible` holds")
    say("          everything else, each entry carrying a `why` that says what it")
    say("          would need to become admissible.  build_artifact() REFUSES to")
    say("          emit an inadmissible entry with no `why`, so a number cannot")
    say("          reach this file without the sentence that disqualifies it.")
    say("-" * 78)
    try:
        art = build_artifact("REAL", captures_for_json)
        path = write_json_artifact(art, JSON_ARTIFACT)
        say("  wrote %s" % path)
        say("    admissible quantities   : 1 (the ratio, %d candidate row(s))"
            % len(art["admissible"]["ratio"]["candidates"]))
        say("    inadmissible entries    : %d, every one with a `why`"
            % len(art["inadmissible"]))
        say("    lateral channel         : %s"
            % art["quarantine"]["status"])
        if art["quarantine"]["status"] == "QUARANTINED":
            say("      %s" % art["quarantine"]["notice"])
    except ControlFailure as exc:
        say("  ⛔ ARTIFACT NOT WRITTEN: %s" % exc)
        say("  ⛔ THE RUN PRODUCED NO USABLE VERDICT BLOCK.  Treat every number")
        say("     above as unadmissible.")
    say("=" * 78)
    if not restore_ok[0]:
        say("RESTORE CHECK FAILED -- exit code 3.  Nothing in this report is")
        say("trustworthy until the material is put back by hand.")
        return 3
    return 0



def analyse_all():
    """Host-side pass: analyse every capture the real run left behind."""
    if not os.path.isdir(SHOTS):
        say("⛔ FATAL: %s does not exist.  That is a MISSING INPUT, not a result"
            % SHOTS)
        say("   -- there is nothing to analyse and no verdict to report.")
        return 2
    names = sorted(n for n in os.listdir(SHOTS)
                   if n.startswith("park_lattice_") and n.endswith(".txt")
                   and "SELFTEST" not in n)   # never a real capture
    say("captures found: %d  (SELFTEST artefacts excluded)" % len(names))
    # ⛔ ZERO-FOUND IS A LOUD FAILURE HERE, NOT AN EMPTY REPORT.  Zero captures
    # means either the real run never wrote one or the directory moved; both are
    # missing input.  Printing a report with nothing in it and returning 0 is
    # the shape that let "no captures" be read as "no lattice", which is a
    # DIFFERENT CLAIM with the opposite meaning.
    if not names:
        say("")
        say("⛔⛔ ZERO CAPTURES FOUND.  REFUSING TO REPORT A VERDICT FROM AN")
        say("   EMPTY ARRAY.  This is not 'no lattice measurable' -- that phrase")
        say("   requires captures that were analysed and yielded nothing.  This is")
        say("   'the instrument was never given anything'.  The distinction is")
        say("   the whole difference between a negative measurement and no")
        say("   measurement at all.")
        say("   Look for %s\\park_lattice_*.txt.  If the real run wrote them," % SHOTS)
        say("   the capture path changed; if it did not, the run never reached")
        say("   STEP 2.  Check the editor log for the CaptureViewport calls.")
        say("   NO JSON ARTIFACT WRITTEN.")
        return 4
    captures = []
    errors = 0
    for n in names:
        a = analyse_txt(os.path.join(SHOTS, n))
        say("")
        say("--- %s ---" % n)
        if "error" in a:
            say("  ERROR %s" % a["error"])
            errors += 1
            continue
        say("  png %dx%d  luma_mean=%.2f near_black=%s"
            % (a["png"], a["phg"], a["lum_mean"], a["near_black"]))
        say("  DEPTH(verdict) n=%s tile=%s m  R2=%s  rms=%s cm"
            % (a["fit_n"],
               ("%.3f" % a["fit_tile_m"]) if a["fit_tile_m"] else "n/a",
               ("%.6f" % a["fit_r2"]) if a["fit_r2"] is not None else "n/a",
               ("%.2f" % a["fit_rms_cm"]) if a["fit_rms_cm"] is not None else "n/a"))
        say("  depth lines=%s intervals=%s  nearest-pair cross-check=%s px -> %s m"
            % (a["row_lines"], a["row_intervals"], a["row_period_px"],
               ("%.3f" % a["row_tile_m"]) if a["row_tile_m"] else "n/a"))
        report_lateral_line("  LATERAL:", a["lateral"])
        say("  autocorr (DIAGNOSTIC ONLY): row top-3 %s  col var=%.2f"
            % ["%d:%.3f" % p for p in a["row_autocorr_peaks"][:3]], a["col_var"])
        # --analyse has no k per capture: recover it from the tag, and say so
        # rather than inventing 1.0, because a wrong k turns the ratio into a
        # confidently wrong number.
        k = None
        for _tag, _k, _why in CANDIDATES:
            if _tag in n:
                k = _k
                break
        say("  k for this capture: %s%s"
            % (k, "" if k is not None
               else "  <- NOT RECOVERABLE from the filename; the ratio row "
                    "will be null and says so"))
        captures.append(dict(a, tag=n, k=k))
    say("")
    say("-" * 78)
    say("STEP 6 -- the STRUCTURED ARTIFACT")
    say("-" * 78)
    try:
        art = build_artifact("ANALYSE", captures)
        path = write_json_artifact(art, JSON_ARTIFACT)
        say("  wrote %s" % path)
        say("    admissible quantities : 1 (the ratio, %d candidate row(s))"
            % len(art["admissible"]["ratio"]["candidates"]))
        say("    inadmissible entries  : %d, every one with a `why`"
            % len(art["inadmissible"]))
        say("    lateral channel       : %s" % art["quarantine"]["status"])
        if art["quarantine"]["status"] == "QUARANTINED":
            say("      %s" % art["quarantine"]["notice"])
    except ControlFailure as exc:
        say("  ⛔ ARTIFACT NOT WRITTEN: %s" % exc)
        say("  ⛔ NO USABLE VERDICT BLOCK.  Treat every number above as")
        say("     unadmissible and go and find out why.")
        return 4
    if errors:
        say("")
        say("  ⛔ %d of %d capture(s) FAILED TO ANALYSE.  The artifact was"
            % (errors, len(names)))
        say("     written WITHOUT them, so its candidate list is short by %d."
            % errors)
        say("     A short list is not a clean result -- read it as incomplete.")
        return 4
    return 0


# ====================================================================== pump
_G = {"g": None}
_IN = {"busy": False}


def _gen():
    try:
        yield from real_run()
    except Exception as exc:                                    # noqa: BLE001
        say("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())


def _tick(delta):
    # RE-ENTRANCY GUARD: set BEFORE next(), cleared in `finally` on EVERY exit.
    # factory_verify.py:585-619 measured both failure modes -- a nested tick
    # raises 'generator already executing', AND a flag cleared only in the
    # except handlers strands the generator mid-await forever with no error.
    if _G["g"] == "done" or _IN["busy"]:
        return
    if _G["g"] is None:
        _G["g"] = _gen()
    _IN["busy"] = True
    try:
        next(_G["g"])
    except StopIteration:
        _G["g"] = "done"
        say("PUMP FINISHED.  NOTHING WAS SAVED; the material is restored.")
    except Exception:                                          # noqa: BLE001
        say("PUMP ABORTED -- stopped, not retried:")
        for ln in traceback.format_exc().splitlines():
            say("    " + ln)
        _G["g"] = "done"
    finally:
        _IN["busy"] = False


if IN_EDITOR:
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:                                   # noqa: BLE001
        say("set_keep_python_script_alive unavailable: %s: %s"
            % (type(exc).__name__, exc))
    unreal.register_slate_post_tick_callback(_tick)
    say("park_ground_lattice_probe: pump registered (MODE=%s)" % MODE)
else:
    if __name__ == "__main__":
        if "--analyse" in sys.argv:
            sys.exit(analyse_all() or 0)
        sys.exit(0 if selftest() else 1)
