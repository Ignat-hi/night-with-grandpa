# -*- coding: utf-8 -*-
"""
fm_pick_2026_09_30.py -- what surface is actually in the frame?

THE MEASUREMENT THAT FORCED THIS FILE
  Swept M_Concrete002_Ground's live UV tiling Constant (the only one left after the
  node cleanup; it is r = 4.0) over 1, 2, 4, 6, 8, 12, 16, 26 -- a 26-fold change --
  and captured the unlit albedo at the identical pose each time:

    fs_tile_1    floor mean=197.32 sd=5.68 HF=0.104   wall 2.052
    fs_tile_4    floor mean=197.31 sd=5.68 HF=0.104   wall 2.045
    fs_tile_16   floor mean=197.32 sd=5.68 HF=0.105   wall 2.046
    fs_tile_26   floor mean=197.31 sd=5.68 HF=0.105   wall 2.047

  The floor is INVARIANT to a 26-fold change in the material's own UV input.  That is
  not a weak texture, not a bad tiling and not a missing UV channel: a material whose
  UV scaling changes 26x MUST change the image, unless the surface being rendered is
  not that material.  The wall control moves slightly in every one of those frames, so
  the instrument is live.

  => The defect is NOT in the material graph.  The pixels attributed to "the floor" are
  produced by something else.  This script stops guessing and asks the level:
     1. LINE-TRACE through the exact capture pose at the sample points, and report the
        actor, component, material and distance of whatever is hit.
     2. Enumerate every large flat actor in the level, because a second floor-like
        surface (a 120 m plate, a BSP surface, an under-plate) would explain it.
     3. Report the BSP / brush census, which the docs contradict the level on.
     4. Report the lightmap situation, since the floor component is STATIC (measured)
        and a static surface with no baked lightmap takes no dynamic light at all --
        which is the leading candidate for Defect B and is a DIFFERENT fault from A.
"""

import json
import math
import os
import time
import traceback

import unreal

OUT = r"E:\GNight\Saved\shots\fm_pick_log.txt"
_lines = []
FAILS = []


def log(m=""):
    _lines.append(str(m))
    try:
        unreal.log("[FMP] " + str(m))
    except Exception as exc:                                 # noqa: BLE001
        print("log: %s: %s" % (type(exc).__name__, exc))
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines) + "\n")
    except Exception as exc:                                 # noqa: BLE001
        print("log write: %s: %s" % (type(exc).__name__, exc))


def fail(m):
    FAILS.append(str(m))
    log("  **FAIL** " + str(m))


def hdr(t):
    log("")
    log("=" * 78)
    log(t)
    log("=" * 78)


def main():
    log("FLOOR PICK / SURFACE IDENTIFICATION  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        unreal.EditorLoadingAndSavingUtils.load_map(
            r"E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap")
    except Exception as exc:                                 # noqa: BLE001
        log("load_map raised %s: %s" % (type(exc).__name__, exc))
    w = unreal.EditorLevelLibrary.get_editor_world()
    log("world = %s" % (w.get_name() if w else None))
    if not w or w.get_name() != "L_FactoryNight":
        fail("wrong world; refusing")
        return

    # ---------------------------------------------------------------- 1. traces
    hdr("1. LINE TRACE through the capture pose (700,-3000,165) yaw 256.9 pitch -14")
    log("   Screen-space FOV 90 deg horizontal over 1526 px, 16:9.  Sample points are")
    log("   the CENTRES of the two probe rectangles used offline:")
    log("     floor rect  x 760..1300  y 460..800  -> centre px (1030, 630)")
    log("     wall  rect  x 200..620   y  70..200  -> centre px ( 410, 135)")
    cam = (700.0, -3000.0, 165.0)
    yaw = 256.9
    pitch = -14.0
    # UE: X forward, Y right, Z up.  Horizontal half-FOV 45 deg, aspect 1526/862.
    ASPECT = 1526.0 / 862.0
    cy = math.cos(math.radians(yaw))
    sy = math.sin(math.radians(yaw))
    cp = math.cos(math.radians(pitch))
    sp = math.sin(math.radians(pitch))
    samples = [("FLOOR rect centre", 1030, 630), ("WALL rect centre", 410, 135),
               ("lower-centre frame", 763, 700), ("mid frame", 763, 431),
               ("upper-centre frame", 763, 200)]
    for (lbl, px, py) in samples:
        ndx = (px / 1526.0) * 2.0 - 1.0            # -1..1 across the width
        ndy = 1.0 - (py / 862.0) * 2.0             # +1..-1 down the height
        # forward
        fwd = (cp * cy, cp * sy, sp)
        # right = forward x up, normalised
        rx, ry, rz = fwd[1] * 1.0 - fwd[2] * 0.0, fwd[2] * 0.0 - fwd[0] * 1.0, 0.0
        rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
        rx, ry, rz = rx / rl, ry / rl, rz / rl
        # up = right x forward
        ux = ry * fwd[2] - rz * fwd[1]
        uy = rz * fwd[0] - rx * fwd[2]
        uz = rx * fwd[1] - ry * fwd[0]
        th = math.tan(math.radians(45.0)) * ndx
        tv = math.tan(math.radians(45.0)) * ndy / ASPECT
        d = (fwd[0] + rx * th + ux * tv, fwd[1] + ry * th + uy * tv,
             fwd[2] + rz * th + uz * tv)
        dl = math.sqrt(sum(c * c for c in d))
        end = (cam[0] + d[0] / dl * 120000.0,
               cam[1] + d[1] / dl * 120000.0,
               cam[2] + d[2] / dl * 120000.0)
        log("")
        log("  %s  px(%d,%d) ndc(%.3f,%.3f)" % (lbl, px, py, ndx, ndy))
        log("     from (%.0f,%.0f,%.0f) to (%.0f,%.0f,%.0f)"
            % (cam[0], cam[1], cam[2], end[0], end[1], end[2]))
        try:
            res = unreal.SystemLibrary.line_trace_single(
                w, unreal.Vector(cam[0], cam[1], cam[2]), unreal.Vector(*end),
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                unreal.DrawDebugTrace.NONE, True)
        except Exception as exc:                             # noqa: BLE001
            fail("%s: line_trace_single raised %s: %s" % (lbl, type(exc).__name__, exc))
            continue
        # line_trace_single returns (bool, HitResult) -- a 2-tuple, NOT the 5-tuple that
        # line_trace_multi returns.  Take 5 indexed hit[3]/hit[4] on it and the script
        # died with an IndexError that the log never recorded.  Name the shape.
        if not isinstance(res, (list, tuple)):
            fail("%s: line_trace_single returned %s, not a tuple" % (lbl, type(res).__name__))
            continue
        log("     trace return: %d entries (type %s)"
            % (len(res), type(res).__name__))
        if not res or not res[0]:
            log("     NO HIT (nothing along the ray)")
            continue
        hr = res[1]
        a = None
        for getter in ("get_actor",):
            if hasattr(hr, getter):
                a = getattr(hr, getter)()
        if a is None:
            try:
                a = hr.get_editor_property("actor")
            except Exception:                                # noqa: BLE001
                a = None
        dist = None
        try:
            dist = hr.get_editor_property("distance")
        except Exception:                                    # noqa: BLE001
            pass
        if a is None:
            log("     HIT but HitResult has no actor; raw = %s" % hr)
            continue
        log("     HIT actor=%s class=%s dist=%s" % (a.get_name(), a.get_class().get_name(), dist))
        try:
            comp = a.get_editor_property("static_mesh_component")
            if comp:
                sm = comp.get_editor_property("static_mesh")
                log("        mesh = %s" % (sm.get_name() if sm else None))
                log("        component mobility = %s" % comp.get_editor_property("mobility"))
                for i in range(comp.get_num_materials()):
                    mm = comp.get_material(i)
                    log("        slot %d -> %s" % (i, mm.get_path_name() if mm else "<none>"))
        except Exception as exc:                             # noqa: BLE001
            log("        component read raised %s: %s" % (type(exc).__name__, exc))

    # -------------------------------------------------- 2. every large flat actor
    hdr("2. EVERY LARGE / FLAT ACTOR IN THE LEVEL")
    log("   A second 120 m plate, a BSP surface or an under-plate would explain a floor")
    log("   that ignores its own material.  Listing everything with a footprint > 2000 cm.")
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    shape_logged = [False]
    for a in subs.get_all_level_actors():
        cn = a.get_class().get_name()
        o1 = e1 = None
        try:
            b = a.get_actor_bounds(False, True)
        except Exception as exc:                             # noqa: BLE001
            log("  %-34s get_actor_bounds raised %s: %s"
                % (a.get_name(), type(exc).__name__, exc))
            continue
        if not shape_logged[0]:
            log("  get_actor_bounds(False, True) -> type=%s  value=%r"
                % (type(b).__name__, b))
            shape_logged[0] = True
        if isinstance(b, (list, tuple)) and len(b) >= 2:
            o1, e1 = b[0], b[1]
        else:
            o1 = a.get_actor_location()
            e1 = b
        fx, fy, fz = e1.x * 2, e1.y * 2, e1.z * 2
        mats = ""
        if cn == "StaticMeshActor":
            try:
                comp = a.get_editor_property("static_mesh_component")
                sm = comp.get_editor_property("static_mesh")
                mats = " mesh=%s" % (sm.get_name() if sm else None)
                for i in range((comp.get_num_materials() if comp else 0)):
                    mm = comp.get_material(i)
                    mats += " slot%d=%s" % (i, mm.get_name() if mm else "<none>")
            except Exception as exc:                         # noqa: BLE001
                mats = " mats? %s" % type(exc).__name__
        if max(fx, fy) > 2000 or fz < 40:
            log("  %-34s %-24s loc=(%.0f,%.0f,%.0f)  %.0f x %.0f x %.0f cm%s"
                % (a.get_name(), cn, o1.x, o1.y, o1.z, fx, fy, fz, mats))

    # ------------------------------------------------------------ 3. BSP / brush
    hdr("3. BSP / BRUSH CENSUS (the docs contradict the level on this)")
    for a in subs.get_all_level_actors():
        cn = a.get_class().get_name()
        if "Brush" in cn or "Volume" in cn or cn == "Model":
            try:
                e1 = a.get_actor_bounds(False, True)
            except Exception as exc:                         # noqa: BLE001
                log("  %-34s %-28s bounds raised %s: %s"
                    % (a.get_name(), cn, type(exc).__name__, exc))
                continue
            if isinstance(e1, (list, tuple)) and len(e1) >= 2:
                o1, ex = e1[0], e1[1]
            else:
                o1, ex = a.get_actor_location(), e1
            log("  %-34s %-28s %.0f x %.0f x %.0f cm at (%.0f,%.0f,%.0f)"
                % (a.get_name(), cn, ex.x * 2, ex.y * 2, ex.z * 2,
                   o1.x, o1.y, o1.z))
    nbrush = len([a for a in subs.get_all_level_actors()
                  if "Brush" in a.get_class().get_name()])
    log("  actors whose class contains 'Brush': %d" % nbrush)

    # ------------------------------------------- 4. floor lightmap / static state
    hdr("4. FLOOR COMPONENT: static lighting, lightmap, why it gets no dynamic light")
    for a in subs.get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_editor_property("static_mesh_component")
        sm = comp.get_editor_property("static_mesh") if comp else None
        if not sm or sm.get_name() != "SM_FactoryFloor_v2":
            continue
        log("  actor %s" % a.get_name())
        for p in ("mobility", "static_mesh", "bCastDynamicShadow", "bAffectDistanceFieldLighting",
                  "lightmass_settings_override", "bVisibleInRayTracing"):
            try:
                v = comp.get_editor_property(p)
                if p == "lightmass_settings_override":
                    v = str(v)
                log("    %-34s = %s" % (p, v))
            except Exception as exc:                         # noqa: BLE001
                log("    %-34s raised %s: %s" % (p, type(exc).__name__, exc))
        for lf in ("lightmap_settings",):
            try:
                ls = comp.get_editor_property(lf)
                log("    %-34s = %s" % (lf, ls))
            except Exception as exc:                         # noqa: BLE001
                log("    %-34s raised %s: %s" % (lf, type(exc).__name__, exc))
        # mesh-level lightmap coords
        try:
            log("    mesh get_num_tex_coords(0) = %s   get_num_uv_channels = %s"
                % (sm.get_num_tex_coords(0),
                   unreal.EditorStaticMeshLibrary.get_num_uv_channels(sm, 0)))
        except Exception as exc:                             # noqa: BLE001
            log("    texcoord count raised %s: %s" % (type(exc).__name__, exc))
    log("")
    log("  a STATIC surface samples its LIGHTMAP, not the dynamic point lights.")
    log("  If no lightmap was baked, it receives nothing and no error is printed.")

    hdr("RESULT")
    log("  %d FAIL(S)" % len(FAILS) if FAILS else "  no failures")
    for f in FAILS:
        log("    - %s" % f)
    log("")
    log("DONE")


try:
    main()
except Exception as _exc:                                    # noqa: BLE001
    fail("UNCAUGHT %s: %s" % (type(_exc).__name__, _exc))
    for _ln in traceback.format_exc().splitlines():
        log("      " + _ln)
    log("")
    log("DONE")
try:
    unreal.SystemLibrary.quit_editor()
except Exception as exc:                                      # noqa: BLE001
    print("quit: %s: %s" % (type(exc).__name__, exc))
