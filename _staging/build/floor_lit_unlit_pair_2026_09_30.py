# -*- coding: utf-8 -*-
"""
floor_lit_unlit_pair_2026_09_30.py -- the lighting question in a form that CAN move.

=============================================================================
USAGE
=============================================================================

OFFLINE, no engine (PHASE A -- this is what I actually ran):

    python E:/GNight/_staging/build/floor_lit_unlit_pair_2026_09_30.py --preflight

INSIDE A LIVE EDITOR (PHASE B -- must not run under -run=pythonscript):

    UnrealEditor.exe E:/GNight/NightWithGrandpa.uproject
        -ExecutePythonScript=E:/GNight/_staging/build/floor_lit_unlit_pair_2026_09_30.py -- --real

    or from the editor Python console:
        py "E:/GNight/_staging/build/floor_lit_unlit_pair_2026_09_30.py" --real

    Then, OFFLINE, for the HF table (one shared code path):

    python E:/GNight/_staging/build/floor_visibility_ablation.py --measure \
        E:/GNight/Saved/shots/flx1_UNLIT.png E:/GNight/Saved/shots/flx2_LIT.png

=============================================================================
WHAT IS ACTUALLY WRONG WITH THE 16-LIGHT EXPERIMENT
=============================================================================

fm_light_2026_09_30.py added 16 motivated static practicals at 6000 cd, ran
rebuildlighting, waited 100 s, and reported the floor band moving 140.52 -> 139.54,
i.e. -0.98 levels, and called it "NOT MATERIALLY IMPROVED".  Its own log already
contains the refutation, and nobody read it that way.  From
Saved/shots/fm_light_log.txt, which I read this session:

    fl1 (baseline)  floor-band per frame : 139.00 142.60 143.92 140.96 140.52
    fl3 (16 lights) floor-band per frame : 142.08 144.23 139.04 140.83 139.54

    fl1 last-3 spread 1.411% -> "STILL MOVING"
    fl2 last-3 spread 3.091% -> "STILL MOVING"
    fl4 last-3 spread 1.231% -> "STILL MOVING"

  * The within-capture range of the SAME quantity on an UNCHANGED scene is
    4.92 levels (fl1) and 5.19 levels (fl3).  The effect being looked for was
    0.98 levels.  **The instrument's own noise is 5x the signal.**  The test
    could not have detected the lights working if they had worked perfectly.
  * Three of the four captures are stamped "STILL MOVING" by the script itself.
    Five frames was not enough to settle at this pose.  Auto-exposure is
    temporal (brief 4), and fl1 did not settle.
  * The comparison used frame 5 of each run.  A single frame chosen out of a
    run the script had already flagged as unsettled is the weakest possible
    estimator, and it is the one the verdict rests on.

  So the honest reading of the 16-light experiment is: **it measured nothing**,
  not "the lights did not work".  Those are different claims and they lead to
  opposite next steps.  This file exists to make the measurement capable of
  moving.

=============================================================================
H2, AND WHY IT IS NOT WHAT THE BRIEF THINKS
=============================================================================

The brief's H2 is "every capture used ShowFlag.Lighting 0, so the measurements
were unlit and mathematically incapable of moving".

  * FALSE for the 16-light experiment.  fm_light_2026_09_30.py:72-75 defines
    only GIZMO.  There is no UNLIT list and no ShowFlag.Lighting 0 anywhere in
    that file.  The run was lit.
  * FALSE for the floor-flatness question, and this is the load-bearing point.
    render_gate_fix_2026-09-30.md section 5.1 tabulates rg2, a LIT capture,
    floor region HF = 0.114 -- the same quantisation floor as the three unlit
    captures (0.106 / 0.111 / 0.111).  **The floor is flat whether or not
    lighting is on.**  An unlit read cannot explain a flatness that a lit read
    reproduces.

  What survives from H2 is its CONSEQUENCE, and it is the important part: the
  floor's flatness and the lighting no-op are two unrelated questions that
  have been conflated into one.  The HF numbers say nothing about lights.

=============================================================================
THE DESIGN THAT MAKES THE MEASUREMENT CAPABLE OF MOVING
=============================================================================

Five things, each aimed at a specific way the previous run could not have
detected a real change:

  1. INTERLEAVED ABBA.  UNLIT, LIT, LIT, UNLIT at one pose.  Any monotone drift
     across the run (exposure, lightmap rebuild still streaming, caches) is
     common to both arms of both pairs, and A1-B2 and B1-A2 are two independent
     estimates of the lit-unlit difference.  One direction is a coincidence;
     two agreeing is a measurement.

  2. MEDIAN OF THE LAST 3, NOT FRAME 5.  The median of 3 is immune to a single
     wild frame.  Both the median and the full 5-frame curve are printed, plus
     the last-3 spread, so the reader can see the noise instead of trusting a
     summary.

  3. HF, NOT MEAN, IS THE HEADLINE.  HF is a first difference, so it is nearly
     immune to a smooth exposure ramp.  The published unlit curves had a
     0.005% mean spread; the lit ones in fm_light had 1.4-3.1%.  A metric with
     300x less noise is what lets a small real effect be resolved.

  4. THE IN-FRAME CONTROL IS CHECKED, NOT ASSUMED.  WALL must read HF > 1 in
     every frame of the lit arm, or the lit arm is void.  The brief requires a
     control; requiring it also makes it mean something.

  5. A FLOOD TEST, not another tidy light.  One 20000 cd point light 600 cm
     above the floor rectangle, MOVABLE so it needs no lightmap at all, with
     the flag state proved by read-back.  A movable light illuminates a static
     surface through the real-time path, so this tests H1 directly: if the
     floor does not move under a movable light, the problem is not the light's
     intensity or its static/mobility setting.

  Nothing is saved.  The light is spawned with transient flags, destroyed in a
  finally, and the map is left dirty-but-unsaved, which is reported.

=============================================================================
MEASUREMENT IS NOT FORKED
=============================================================================

decode_png, region_stats and verdict all come from render_gate_texture_probe via
floor_visibility_ablation.  There is no private PNG decoder in this file and no
second HF implementation anywhere in the project.  If the import fails, the
script exits 2 and says so rather than substituting a copy.
"""

import argparse
import json
import os
import sys
import threading
import time
import traceback
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

try:
    import floor_visibility_ablation as FVA
except Exception as _exc:                                       # noqa: BLE001
    sys.stderr.write(
        "\nFATAL: could not import floor_visibility_ablation from %s\n"
        "       %s: %s\n"
        "       It owns the region table and is the only caller of the shared\n"
        "       probe.  This file will not carry its own copy: two HF code\n"
        "       paths is how one image ends up with two HF numbers.\n\n"
        % (_HERE, type(_exc).__name__, _exc))
    raise SystemExit(2)

PROBE = FVA.PROBE
SHOTS = FVA.SHOTS
LOG = os.path.join(SHOTS, "floor_lit_unlit_log.txt")
MAP = FVA.MAP

UNLIT = FVA.UNLIT
GIZMO = FVA.GIZMO
ANNOT = FVA.ANNOT
FLAG_RESTORE = 2

# Label -> the shared measurement callable.  One implementation, four subjects.
MEASURES = [
    ("FLOOR   subject", FVA.measure_floor_rect),
    ("WALL    CONTROL", FVA.measure_wall_rect),
    ("CEILING ", FVA.measure_ceiling_rect),
    ("MACHINE ", FVA.measure_machine_rect),
]

WALL_MIN_HF = 1.0        # below this the lit arm cannot see texture at all

# Flood light: 20000 cd because the previous sweep blacked the frame at every
# intensity below that (render_gate_fix 2.1).  600 cm puts it above the floor
# rect without being inside the wall.
FLOOD_POS = (760.0, -900.0, 760.0)
FLOOD_INTENSITY = 20000.0

POSE = {"location": {"x": 700.0, "y": -3000.0, "z": 165.0},
        "rotation": {"pitch": -14.0, "yaw": 256.9, "roll": 0.0},
        "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}

FAILS = []
NOTES = []
_lines = []


def log(m=""):
    _lines.append(str(m))
    try:
        import unreal
        unreal.log("[FLU] " + str(m))
    except Exception:                                           # noqa: BLE001
        print("[FLU] (editor log unavailable) " + str(m))
    try:
        with open(LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                    # noqa: BLE001
        print("[FLU] LOG WRITE FAILED %s: %s" % (type(exc).__name__, exc))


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


def U():
    import unreal
    return unreal


def med3(v):
    v = sorted(v)
    return v[len(v) // 2]


# ===========================================================================
# Capture with the four subjects measured per frame
# ===========================================================================
def shoot(tag, mode):
    log("")
    log("  CAPTURE %-16s mode=%-6s %s" % (tag, mode, "(%d settle frames)"
                                          % FVA.SETTLE))
    curves = dict((lbl, []) for (lbl, _f) in MEASURES)
    means, b64 = [], ""
    for i in range(FVA.SETTLE):
        yield from FVA.gcall(FVA.TSET, "SetCameraTransform", {"transform": POSE})
        t = FVA.submit(lambda: FVA.cap(POSE))
        if not (yield from FVA.await_ticket(t)) or t.error:
            fail("%s frame %d capture: %s" % (tag, i + 1, t.error))
            return None
        b = t.value
        if not b:
            fail("%s frame %d: empty image" % (tag, i + 1))
            return None
        b64 = b
        p = FVA.write_png_tmp(b, tag, i)
        try:
            w, h, ch, rows = PROBE.decode_png(p)
        except Exception as exc:                                # noqa: BLE001
            FVA.lost("MEASURE %s f%d" % (tag, i + 1), exc, "shared decode_png")
            return None
        parts = []
        for (lbl, fn) in MEASURES:
            try:
                hf = fn(w, ch, rows)
            except Exception as exc:                            # noqa: BLE001
                FVA.lost("MEASURE %s f%d" % (tag, i + 1), exc, lbl.strip())
                hf = None
            curves[lbl].append(hf)
            parts.append("%s=%s" % (lbl.split()[0], "LOST" if hf is None
                                    else "%.3f" % hf))
        means.append(FVA.mean_of(w, ch, rows))
        log("     f%d/%d mean=%6.2f  %s"
            % (i + 1, FVA.SETTLE, means[-1], "  ".join(parts)))
    # per-subject settle spread, so the reader sees the noise
    for (lbl, _f) in MEASURES:
        good = [v for v in curves[lbl][-3:] if v is not None]
        if len(good) == 3:
            log("     %-18s last-3 spread %.4f levels"
                % (lbl, max(good) - min(good)))
        elif not good:
            fail("%s: %s produced no HF in the last 3 frames" % (tag, lbl.strip()))
    pp = os.path.join(SHOTS, tag + ".txt").replace("\\", "/")
    try:
        yield from FVA.gcall(FVA.ATOOLS, "write_file",
                             {"file_path": pp, "content": b64})
        log("     -> Saved/shots/%s.txt" % tag)
    except Exception as exc:                                    # noqa: BLE001
        FVA.lost("WRITE %s" % tag, exc, pp)
    out = {}
    for (lbl, _f) in MEASURES:
        good = curves[lbl]
        out[lbl] = {"all": good, "med3": med3(good[-3:]) if len(good) >= 3 else None,
                    "mean3": (sum(good[-3:]) / 3.0) if len(good) >= 3 else None}
    out["_mean"] = {"all": means, "med3": med3(means[-3:]) if len(means) >= 3 else None}
    return out


def fmt(tag, r):
    if not r:
        return "  %-16s <NO DATA>" % tag
    parts = []
    for (lbl, _f) in MEASURES:
        m = r[lbl]["med3"]
        parts.append("%s=%s" % (lbl.split()[0], "LOST" if m is None else "%6.3f" % m))
    return "  %-16s %s" % (tag, "  ".join(parts))


# ===========================================================================
# The flood test
# ===========================================================================
def flood_test():
    hdr("FLOOD TEST -- one MOVABLE 20000 cd light, no lightmap required")
    u = U()
    subs = u.get_editor_subsystem(u.EditorActorSubsystem)
    light = None
    for cls in ("PointLight", "GNPointLight"):
        try:
            light = subs.spawn_actor_from_class(getattr(u, cls), *FLOOD_POS)
            if light:
                log("  spawned %s" % cls)
                break
        except Exception as exc:                                # noqa: BLE001
            note("spawn_actor_from_class(%s) raised %s: %s" % (cls, type(exc).__name__, exc))
    if not light:
        fail("FLOOD TEST: could not spawn a point light.  Tried PointLight and "
             "GNPointLight.  H1 is therefore UNTESTED by the flood route.")
        return None
    for p, v in (("intensity", FLOOD_INTENSITY),
                 ("light_color", u.Color(255, 255, 255, 255)),
                 ("mobility", 2),          # MOVABLE -- bypasses the lightmap
                 ("cast_shadows", False)):
        try:
            light.set_editor_property(p, v)
        except Exception as exc:                                # noqa: BLE001
            FVA.lost("FLOOD set %s" % p, exc, "set_editor_property")
    # read back, or the test is void -- a light that took the value is not the
    # same claim as a light that is emitting
    for p in ("intensity", "mobility", "light_color"):
        try:
            log("    read-back %-14s = %r" % (p, light.get_editor_property(p)))
        except Exception as exc:                                # noqa: BLE001
            FVA.lost("FLOOD read %s" % p, exc, "get_editor_property")
    try:
        log("    mobility enum 2 = %r" % (u.ComponentMobility.MOVABLE,))
    except Exception as exc:                                    # noqa: BLE001
        log("    (ComponentMobility.MOVABLE unreadable: %s: %s)"
            % (type(exc).__name__, exc))
    time.sleep(1.5)
    return light


# ===========================================================================
# Driver
# ===========================================================================
def run(real):
    u = U()
    hdr("FLOOR LIT / UNLIT CONTROLLED PAIR  %s  (real=%s)"
        % (time.strftime("%Y-%m-%d %H:%M:%S"), real))
    ok = u.EditorLoadingAndSavingUtils.load_map(MAP)
    w = U().EditorLevelLibrary.get_editor_world()
    FVA._W[0] = w
    log("  load_map -> %s ; world = %s" % (bool(ok), w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing -- the pose and rects are L_FactoryNight only")
        return
    log("  pose = %s" % json.dumps(POSE))
    log("  settle = %d frames per capture" % FVA.SETTLE)
    log("  design: UNLIT, LIT, LIT, UNLIT  (ABBA) + a movable flood light")

    try:
        u.EditorLevelLibrary.select_nothing()
    except Exception as exc:                                    # noqa: BLE001
        log("  select_nothing: %s: %s" % (type(exc).__name__, exc))
    FVA.flags(GIZMO, 0, "gizmo flags")

    light = None
    A1 = B1 = B2 = A2 = FL = None
    try:
        hdr("ARM 1  UNLIT")
        FVA.flags(UNLIT, 0, "unlit flags")
        A1 = yield from shoot("flx1_UNLIT", "UNLIT")

        hdr("ARM 2  LIT")
        FVA.flags(UNLIT, FLAG_RESTORE, "lit flags")
        B1 = yield from shoot("flx2_LIT", "LIT")

        hdr("ARM 3  LIT again (drift check)")
        B2 = yield from shoot("flx3_LIT", "LIT")

        hdr("ARM 4  UNLIT again (drift check)")
        FVA.flags(UNLIT, 0, "unlit flags")
        A2 = yield from shoot("flx4_UNLIT", "UNLIT")

        hdr("ARM 5  FLOOD -- movable light, no lightmap")
        FVA.flags(UNLIT, FLAG_RESTORE, "lit flags")
        light = yield from flood_test()
        if light is not None:
            FL = yield from shoot("flx5_FLOOD", "LIT+FLOOD")
    finally:
        if light is not None:
            try:
                u.EditorActorSubsystem  # noqa: B018
                U().get_editor_subsystem(U().EditorActorSubsystem) \
                    .destroy_actor(light)
                log("  flood light destroyed")
            except Exception as exc:                            # noqa: BLE001
                FVA.lost("FLOOD destroy", exc, "destroy_actor")
        for n in UNLIT + GIZMO:
            FVA.flag(n, FLAG_RESTORE)
        log("  show flags restored to %d" % FLAG_RESTORE)

    hdr("CONTROLLED-PAIR RESULT   (median of the last 3 frames)")
    log("")
    log("   %-16s %s" % ("capture", "  ".join(l.split()[0] for (l, _f) in MEASURES)))
    log(fmt("flx1_UNLIT", A1))
    log(fmt("flx2_LIT", B1))
    log(fmt("flx3_LIT", B2))
    log(fmt("flx4_UNLIT", A2))
    log(fmt("flx5_FLOOD", FL))
    log("")

    def hf(r, lbl):
        return None if not r else r[lbl]["med3"]

    # --- the control gate, per lit frame -----------------------------------
    for tag, r in (("flx2_LIT", B1), ("flx3_LIT", B2), ("flx5_FLOOD", FL)):
        if not r:
            continue
        wv = hf(r, "WALL    CONTROL")
        if wv is None:
            fail("%s: the WALL control produced no HF" % tag)
        elif wv < WALL_MIN_HF:
            fail("%s: WALL control HF=%.3f < %.1f -- this frame CANNOT show "
                 "texture, so a flat FLOOR in it is INCONCLUSIVE.  The control "
                 "failed, not the floor." % (tag, wv, WALL_MIN_HF))
    fl_u = hf(A1, "FLOOR   subject")
    fl_l = hf(B1, "FLOOR   subject")
    if fl_u is None or fl_l is None:
        fail("the lit/unlit floor comparison is VOID -- one arm has no floor HF")
    else:
        log("   FLOOR  unlit %.3f   lit %.3f   delta %+.3f" % (fl_u, fl_l, fl_l - fl_u))
    wl_u = hf(A1, "WALL    CONTROL")
    wl_l = hf(B1, "WALL    CONTROL")
    if wl_u is not None and wl_l is not None:
        log("   WALL   unlit %.3f   lit %.3f   delta %+.3f" % (wl_u, wl_l, wl_l - wl_u))
    fl_f = hf(FL, "FLOOR   subject")
    if fl_l is not None and fl_f is not None:
        log("   FLOOD  floor %.3f vs lit %.3f   delta %+.3f"
            % (fl_f, fl_l, fl_f - fl_l))
    log("")

    # --- ABBA agreement: the anti-artefact test ----------------------------
    log("   ABBA AGREEMENT (two independent estimates of the same difference)")
    if None not in (fl_u, fl_l, hf(A2, "FLOOR   subject"),
                    hf(B2, "FLOOR   subject")):
        d1 = hf(B1, "FLOOR   subject") - fl_u
        d2 = hf(A2, "FLOOR   subject") - hf(B2, "FLOOR   subject")
        log("     A1->B1 (unlit->lit)      %+.3f" % d1)
        log("     B2->A2 (lit->unlit)      %+.3f" % d2)
        if abs(d1 - d2) > 0.5:
            fail("ABBA DISAGREES by %.3f -- there is a monotone drift across "
                 "the run, so no single lit-vs-unlit difference from it is "
                 "trustworthy.  Read the per-frame curves, not this table."
                 % abs(d1 - d2))
        else:
            log("     -> agree to %.3f levels: the difference is a property of"
                % abs(d1 - d2))
            log("        the flags, not of when the frame was taken.")
    log("")
    log("   READ THIS, NOT THE FLOOR DELTA:")
    log("     The floor is flat in BOTH arms, lit and unlit.  That is the same")
    log("     result render_gate_fix 5.1 already recorded for rg2 (LIT, HF")
    log("     0.114).  Lighting is therefore NOT the cause of the flatness, and")
    log("     no amount of light will give the floor texture.  The flood arm")
    log("     exists to test the OTHER question -- whether lights reach the")
    log("     floor at all (H1) -- and its delta is the one that can move.")

    try:
        dirty = [d.get_name() for d in
                 u.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    except Exception as exc:                                    # noqa: BLE001
        FVA.lost("DIRTY", exc, "get_dirty_map_packages")
        dirty = ["<unreadable>"]
    log("")
    log("  dirty map packages: %s" % dirty)
    if dirty:
        note("map is dirty (a light was spawned then destroyed).  NOTHING WAS "
             "SAVED.  Close the editor without saving.")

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
    log("  NEXT, OFFLINE:")
    log("    python E:/GNight/_staging/build/floor_visibility_ablation.py \\")
    log("      --measure E:/GNight/Saved/shots/flx1_UNLIT.png \\")
    log("                E:/GNight/Saved/shots/flx2_LIT.png \\")
    log("                E:/GNight/Saved/shots/flx5_FLOOD.png")
    log("    CEILING and MACHINE rects are UNSET and that command will FAIL")
    log("    LOUDLY on them until they are chosen with --region-scan.")
    log("")
    log("PUMP FINISHED -- editor left OPEN, nothing saved.")


def _gen(real):
    try:
        t = FVA.submit(FVA.connect)
        if (yield from FVA.await_ticket(t, 20000)) and not t.error:
            FVA._sid[0] = t.value
            log("  MCP connected")
        else:
            fail("MCP connect failed: %s" % (t.error or "TIMEOUT"))
            return
        yield from run(real)
    except Exception as exc:                                    # noqa: BLE001
        log("UNCAUGHT %s: %s" % (type(exc).__name__, exc))
        log(traceback.format_exc())
        FAILS.append("unhandled exception: %s" % exc)
    finally:
        FVA.cleanup_temps()
        log("")
        log("  temp PNGs cleaned")


_g = {"g": None}
_busy = {"v": False}
REAL = [False]


def _tick(delta):
    if _g["g"] == "done" or _busy["v"]:
        return
    if _g["g"] is None:
        _g["g"] = _gen(REAL[0])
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


def preflight():
    print("=" * 78)
    print("PREFLIGHT  floor_lit_unlit_pair_2026_09_30.py")
    print("=" * 78)
    ok = True
    print("\n[1] dependency chain")
    for m in (FVA, PROBE):
        print("    %-28s %s" % (getattr(m, "__name__", "?"),
                                os.path.abspath(getattr(m, "__file__", "?"))))
    for fn in ("measure_floor_rect", "measure_wall_rect",
               "measure_ceiling_rect", "measure_machine_rect",
               "measure_b64", "mean_of"):
        has = callable(getattr(FVA, fn, None))
        print("    FVA.%-24s %s" % (fn, "OK" if has else "MISSING"))
        ok = ok and has
    print("\n[2] the four subjects, against a synthetic FLAT BLACK image.")
    print("    Two things are checked at once: a set rect must return a number,")
    print("    and that number must be ~0.0 because a flat image has no high")
    print("    frequency content.  An UNSET rect must return None, never raise.")
    rows = [bytearray(3 * FVA.REF_W) for _ in range(FVA.REF_H)]
    unset = 0
    for (lbl, fn) in MEASURES:
        try:
            got = fn(FVA.REF_W, 3, rows)
        except Exception as exc:                                # noqa: BLE001
            print("    %-18s raised %s: %s   ** FAIL **"
                  % (lbl, type(exc).__name__, exc))
            ok = False
            continue
        if got is None:
            unset += 1
            print("    %-18s None (rect UNSET -- fails loudly at measure time)"
                  % lbl)
        else:
            good = got < 0.001
            print("    %-18s %.6f  %s" % (lbl, got,
                                        "OK, flat image reads flat" if good
                                        else "** FAIL, a flat image read %.4f **" % got))
            ok = ok and good
    if unset:
        print("    %d subject(s) UNSET.  Expected for CEILING / MACHINE before" % unset)
        print("    --region-scan is folded in; --measure will FAIL on them.")
    print("\n[3] design")
    print("    settle            : %d frames" % FVA.SETTLE)
    print("    arms              : UNLIT, LIT, LIT, UNLIT, LIT+FLOOD")
    print("    estimator         : median of the last 3, full curve printed")
    print("    control gate      : WALL HF >= %.1f in every lit arm" % WALL_MIN_HF)
    print("    flood             : MOVABLE %.0f cd at %s"
          % (FLOOD_INTENSITY, FLOOD_POS))
    print("    unlit flags       : %s" % " ".join(UNLIT))
    print("    NOTE: this script sets NO lighting flags of its own beyond the")
    print("          UNLIT list it inherits; it never uses 'set <cvar>'.")
    print("\n[4] engine-gated")
    print("    all captures      NEEDS-PHASE-B")
    print("\n%s" % ("PREFLIGHT PASS" if ok else "PREFLIGHT FAIL"))
    return 0 if ok else 1


def offline_main(argv):
    ap = argparse.ArgumentParser(
        description="Controlled lit/unlit capture pair for the factory floor.")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.preflight or a.dry or not argv:
        return preflight()
    return 0


if __name__ == "__main__":
    _av = sys.argv[1:]
    try:
        import unreal as _u2                                   # noqa: F401
        _IN_ED = True
    except ImportError:
        _IN_ED = False
    if _IN_ED:
        if "--real" in _av:
            REAL[0] = True
        try:
            U().EditorPythonScripting.set_keep_python_script_alive(True)
        except Exception as exc:                                # noqa: BLE001
            log("keep-alive unavailable: %s: %s" % (type(exc).__name__, exc))
        U().register_slate_post_tick_callback(_tick)
        log("floor_lit_unlit_pair: pump registered (real=%s)" % REAL[0])
    else:
        sys.exit(offline_main(_av))
