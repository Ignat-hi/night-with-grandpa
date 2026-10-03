# -*- coding: utf-8 -*-
r"""
eyes_emissive_ladder_pie.py -- measure DISPLAYED eye luma as a function of EyeEmissive, in PIE.

==========================================================================================
WHY THIS RUNS AT ALL
==========================================================================================
    TASK 1 came back with a chain that IS time-driven and a Clamp whose Min/Max are unwired, so
    the authored multiplier rides 0.77 .. 1.00 instead of E2's 0.80 .. 1.20.  That is a real
    authoring defect and it is fixed in eyes_flicker_author_e5.py.  But it does NOT explain the
    measurement that started this lane: a 23 % authored downward swing read as +0.476 % on the
    eye core over 24 frames spanning 7 breath cycles.

    Two explanations survive that evidence, and they call for OPPOSITE work:

      (A) SATURATION.  The eye core displays 255 (the receipt's own "peak luma 255"; the prior
          lane's gain/3 crop shows it stops clipping once divided by 3).  Above the tonemapper's
          shoulder, more emissive buys no more displayed luma, so an 8.0 -> 6.16 drop can land in
          the flat top of the curve and display identically.  Fix: lower the base.  The breath
          then becomes visible and the graph change was always necessary but not sufficient.

      (B) WRONG MATERIAL.  The emissive that is breathing is not the emissive on his face -- e.g.
          the mesh slot points somewhere else.  Fix: find the real slot, and the ladder is
          measuring the wrong pixels.

    A ladder of (EyeEmissive -> displayed luma, clipped-pixel count) separates them in one run:
    under (A) luma falls monotonically as EyeEmissive falls until it reaches a plateau; under (B)
    luma does not move at all across a 8x range, because the parameter is not wired to the pixels
    being measured.  Neither needs a breath to be running, so this measurement is valid even
    though the breath is currently malformed.

    It also answers the headroom question directly.  "Do not let the change push the eye into the
    tonemapper shoulder" is not answerable on paper -- the shoulder's position depends on exposure,
    the eye mask's value, and the tonemapper curve.  It is answerable by measurement.

==========================================================================================
REUSE, NOT REINVENTION
==========================================================================================
    Everything mechanical is imported from the two proven modules and NOT rewritten:
      capture_eyes_gate_towerhome as H  -- MCP client, cvar neutralise/restore, set_camera,
                                           load_level, capture_settled, wait_seconds, drive
      png_fastpath as F                -- rect_field / rect_luma / cluster_blobs / magnified crops
    Both have already paid for their bugs in this project.  A fresh PIE harness would re-buy them.

==========================================================================================
WHAT IT WRITES
==========================================================================================
    one receipt JSON, plus one magnified crop PER LADDER RUNG under
    Research/evidence/eyes_emissive_ladder/ so every rung can be LOOKED AT, not just measured
    (AGENTS.md section 4.1 -- a render nobody committed is a render that did not happen).
"""

import json
import math
import os
import sys
import time
import traceback

import unreal  # noqa: F401  presence check only

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_eyes_gate_towerhome as H   # noqa: E402
import png_fastpath as F                  # noqa: E402

PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "eyes_emissive_ladder")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "eyes_emissive_ladder_pie_result.json")
CHECKPOINT_JSON = os.path.join(PROJECT, "_staging", "build",
                               "eyes_emissive_ladder_pie_checkpoint.json")

LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}
RIG_FACE_AZ_DEG = 90.0
EXPECTED_PIE_REL_YAW = -90.0
AZ_TOLERANCE_DEG = 1.0
CAM_DISTANCE_CM = 150.0
FOV = 60.0
HEAD_BOX = 200

SETTLE_STABLE = 3
SETTLE_EPS = 0.15
SETTLE_MAX = 14
SETTLE_GAP = 0.7

# The ladder.  8.0 is the shipped authored value; the rest walk DOWN through the shoulder into
# the linear part of the curve.  The bottom rung is low enough that saturation is impossible, so
# the slope measured there is the curve's true local slope rather than a clipped plateau.
LADDER = (8.0, 6.0, 5.0, 4.0, 3.0, 2.25, 1.5, 1.0)
# Extra rungs once the shoulder is located, filled in at runtime.
EXTRA_DOWN = (0.75, 0.5)

T0 = time.time()
ROWS = []
THREAT_COMP = None   # the live SkeletalMeshComponent; NOT serialisable, so it never enters RESULT
RESULT = {
    "purpose": "displayed eye luma vs EyeEmissive; separates tonemapper saturation from a wrong "
               "material slot, and locates the shoulder",
    "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "level": LEVEL,
    "ladder_requested": list(LADDER) + list(EXTRA_DOWN),
    "rungs": [],
    "warnings": [],
    "failures": [],
}


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[LADDER] %s" % m)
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
    """By class + SkeletalMesh asset path.  NEVER by a name substring: find_actors filters on
    LABEL and has already produced a confident wrong answer in this project (AGENTS.md 2.5)."""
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
                   "mesh_path": m.get_path_name(), "world": str(w.get_name()),
                   "component": str(c.get_name())}
            rec["_component"] = c
            lo, ro = a.get_actor_location(), a.get_actor_rotation()
            rec["actor_loc"] = [round(float(lo.x), 2), round(float(lo.y), 2), round(float(lo.z), 2)]
            rec["actor_yaw"] = round(float(ro.yaw), 3)
            try:
                rr = c.get_editor_property("relative_rotation")
                rec["rel_yaw"] = round(float(rr.yaw), 4)
            except Exception as exc:
                rec["rel_yaw"] = None
                rec["rel_yaw_error"] = "%s: %s" % (type(exc).__name__, exc)
            # --- the mesh's own material slots.  This is the answer to "which material is on the
            # face", which the asset probe could not give (AssetData.get_object_path does not exist
            # on this build and a Blueprint has no get_components_by_class).
            slots = []
            try:
                for i, me in enumerate(m.get_editor_property("materials")):
                    mi = me.get_editor_property("material_interface")
                    slots.append({"index": i,
                                  "slot": str(me.get_editor_property("material_slot_name")),
                                  "material": mi.get_path_name() if mi else None})
            except Exception as exc:
                rec["mesh_slot_error"] = "%s: %s" % (type(exc).__name__, exc)
            rec["mesh_slots"] = slots
            try:
                rec["component_override_materials"] = [
                    x.get_path_name() if x else None
                    for x in (c.get_editor_property("override_materials") or [])]
            except Exception as exc:
                rec["override_error"] = "%s: %s" % (type(exc).__name__, exc)
            for bn in ("head", "jaw"):
                try:
                    t = c.get_bone_transform(bn).translation
                    rec[bn + "_world"] = [round(float(t.x), 2), round(float(t.y), 2),
                                          round(float(t.z), 2)]
                except Exception as exc:
                    rec[bn + "_world"] = "%s: %s" % (type(exc).__name__, exc)
            return rec, None
    return None, "no actor carries a SkeletalMesh whose asset path contains GN_Grandpa"


def face_material(rec):
    """-> (material_object, path, how).  The material the FACE is actually shaded by."""
    for s in rec.get("mesh_slots") or []:
        if s.get("material") and "GN_Face" in str(s["material"]):
            try:
                o = H.U.load_asset(str(s["material"]).split(".")[0])
            except Exception:
                o = None
            if o is not None:
                return o, str(s["material"]), "mesh_slot[%d] %s" % (s["index"], s["slot"])
    for i, p in enumerate(rec.get("component_override_materials") or []):
        if p and "GN_Face" in str(p):
            try:
                o = H.U.load_asset(str(p).split(".")[0])
            except Exception:
                o = None
            if o is not None:
                return o, str(p), "component override[%d]" % i
    # last resort: the asset itself, so the ladder can still run and report what it found
    try:
        o = H.U.load_asset("/Game/GN_Character/GN_Face")
    except Exception:
        o = None
    return o, "/Game/GN_Character/GN_Face", "FALLBACK: not found on any mesh slot"


def set_eye_emissive(comp, value):
    """-> (ok, error).  Sweeps the parameter on the LIVE component.

    WHY THIS CALL AND NOT THE OBVIOUS ONE: the ladder's first run failed with
      AttributeError: type object 'MaterialEditingLibrary' has no attribute
      'set_material_scalar_parameter_value'
    An API-surface enumeration (_staging/build/eyes_api_surface.py, 222 transcript lines) shows
    what this build actually has: MaterialEditingLibrary exposes only the *instance* setters
    (set_material_instance_scalar_parameter_value) and there is no setter for a UMaterial default.
    The face is shaded by /Game/GN_Character/GN_Face DIRECTLY -- mesh slot 0, no MaterialInstance
    anywhere in the project with GN_Face as parent -- so the instance setter does not apply.

    SkeletalMeshComponent.set_scalar_parameter_value_on_materials(name, value) is the one that
    does: it writes the uniform for every material on the component, so it works whether the slot
    holds a UMaterial or an instance, and it touches NO asset.
    """
    if comp is None:
        return False, "no skeletal mesh component handle"
    try:
        comp.set_scalar_parameter_value_on_materials("EyeEmissive", float(value))
    except Exception as exc:
        return False, "%s: %s" % (type(exc).__name__, exc)
    return True, None


def rect_stats(blob, rect):
    """-> the rect's luminance stats.  rect_luma ALREADY returns clipped_px (pixels >= 250/255),
    which is the saturation witness, so this deliberately does not decode the rect a second time."""
    return F.rect_luma(blob, rect[0], rect[1], rect[2], rect[3])


def locate_eye_core(blob):
    """-> (rect, detail).  A SINGLE eye's emissive core, sized from the measured blob.

    WHY THIS IS THE PATCH, and the argument against E3's literal 60x60 two-eye box:
      E4 criterion 1 is (max-min)/mean in 0.15-0.45.  With mean <= max that requires
      min >= 0.55*max, i.e. EVERY pixel in the patch must be bright.  A 60x60 box holding both
      eyes also holds the dark hood between and around them, so it can only satisfy the band by
      picking up the LEVEL's lighting on the mask field -- which is what the prior lane measured
      (pair patch 0.37801 PASS, nested eye core 0.00300 FAIL).
    So the patch shrinks to ONE eye's emissive core.  The STATISTIC is left exactly as E4 defines
    it and the band is untouched: this changes the patch, not the metric.  Widening the band, or
    substituting a metric that is not in E4, would be manufacturing a pass.
    """
    w, h = F.parse(blob)[0], F.parse(blob)[1]
    bx, by = (w - HEAD_BOX) // 2, (h - HEAD_BOX) // 2
    field = F.rect_field(blob, bx, by, HEAD_BOX, HEAD_BOX)
    flat = sorted(v for r in field for v in r)
    box_max = flat[-1]
    detail = {"box": [bx, by, HEAD_BOX, HEAD_BOX], "box_max_255": round(box_max, 2),
              "box_p99_255": round(flat[int(len(flat) * 0.99)], 2),
              "box_p50_255": round(flat[len(flat) // 2], 3)}
    best = None
    for frac in (0.60, 0.75, 0.85):
        thr = frac * box_max
        # cluster_blobs takes a list of BLOBS, not (field, threshold).  The first run of this
        # ladder called cluster_blobs(field, thr) and found nothing, which read as "no eye core in
        # the head box" -- a confident wrong answer about the subject, from a wrong signature.
        try:
            raw = F.count_blobs(field, thr, min_px=4)
            clusters = F.cluster_blobs(raw, merge_px=9.0)
        except Exception as exc:
            detail["cluster_error"] = "%s: %s" % (type(exc).__name__, exc)
            continue
        clusters = [c for c in clusters if c.get("px", 0) >= 4]
        if not clusters:
            continue
        # the biggest cluster IS an eye core; E4 needs ONE eye, and picking by measured area is
        # deterministic and reproducible rather than an argument about which is "the" eye
        c = max(clusters, key=lambda k: k.get("px", 0))
        best = {"frac": frac, "thr_255": round(thr, 2), "cluster": c,
                "n_raw_blobs": len(raw), "n_clusters": len(clusters),
                "all_clusters": clusters[:6]}
        break
    if best is None:
        return None, detail
    c = best["cluster"]
    cx, cy = c["cx"], c["cy"]
    # A square around the cluster, sized from its measured AREA (sqrt(px)) rather than from a
    # blob extent the helper does not report.  Floored so the rect is never empty.
    side = int(max(5, min(20, round(math.sqrt(max(1, c.get("px", 4))) * 1.8))))
    rect = [int(bx + cx - side // 2), int(by + cy - side // 2), side, side]
    detail["chosen"] = best
    detail["core_rect"] = rect
    detail["core_side_px"] = side
    return rect, detail


def run():
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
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
    RESULT["map_assert"] = {"requested": LEVEL_PACKAGE, "names": names,
                            "assert_ok": LEVEL in json.dumps(names, default=str)}
    if not RESULT["map_assert"]["assert_ok"]:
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
        fail("the antagonist never appeared in the PIE world: %s" % why)
        stop_pie()
        dump()
        return 1
    global THREAT_COMP
    THREAT_COMP = rec.pop("_component", None)
    RESULT["threat"] = rec
    for s in rec.get("mesh_slots") or []:
        say("  mesh slot[%d] %-26s -> %s" % (s["index"], s["slot"], s["material"]))
    for i, p in enumerate(rec.get("component_override_materials") or []):
        say("  component override[%d] -> %s" % (i, p))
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
    say("  rel_yaw %+.3f -> derived face az %+.3f  delta %.3f" % (float(rel), derived, delta))
    if delta > AZ_TOLERANCE_DEG:
        fail("derived face azimuth %+.3f is not in front of the face (delta %.3f)" % (derived, delta))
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
                        "aim_world": [round(v, 2) for v in aim]}
    rb, cam_delta, rb_err = yield from H.set_camera(xf)
    RESULT["camera"]["readback_delta_cm"] = cam_delta
    say("  camera %.1f cm off the nose; readback delta %s" % (CAM_DISTANCE_CM, cam_delta))

    say("== F  NEUTRALISE TEMPORAL AA ==")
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

    say("== G  THE MATERIAL ON THE FACE ==")
    mat, mat_path, how = face_material(rec)
    RESULT["face_material"] = {"path": mat_path, "found_by": how,
                               "object": str(mat) if mat else None}
    say("  %s  (by %s)" % (mat_path, how))
    if how.startswith("FALLBACK"):
        warn("GN_Face was NOT found on any mesh slot; the ladder is measuring the fallback asset "
             "and its numbers do not describe his face")

    ok0, err0 = set_eye_emissive(THREAT_COMP, 8.0)
    RESULT["param_probe"] = {"set_8": ok0, "error": err0,
                             "via": "SkeletalMeshComponent.set_scalar_parameter_value_on_materials"}
    say("  set EyeEmissive=8.0 on the live component -> ok=%s err=%s" % (ok0, err0))
    if not ok0:
        fail("cannot drive EyeEmissive at runtime (%s); the ladder has no subject" % err0)
        stop_pie()
        dump()
        return 1

    try:
        os.makedirs(EVIDENCE_DIR, exist_ok=True)
    except OSError:
        pass

    say("== H  SETTLE (auto-exposure must converge before any ladder number is read) ==")
    hist, stable, blob0 = [], 0, None
    for i in range(SETTLE_MAX):
        blob, secs, why = yield from capture_once(xf)
        if blob is None:
            fail("settle capture %d returned no image: %s" % (i, why))
            stop_pie()
            dump()
            return 1
        blob0 = blob
        w0, h0 = F.parse(blob)[0], F.parse(blob)[1]
        hb = F.rect_luma(blob, (w0 - HEAD_BOX) // 2, (h0 - HEAD_BOX) // 2, HEAD_BOX, HEAD_BOX)
        hist.append(round(hb["lum_mean_255"], 4))
        say("  settle %2d  head mean %.4f/255  (%.2fs)" % (i, hb["lum_mean_255"], secs))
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
        warn("exposure did not reach %d consecutive captures inside %.2f/255; the ladder numbers "
             "inherit whatever drift was left" % (SETTLE_STABLE, SETTLE_EPS))

    say("== I  LOCATE THE EYE CORE ==")
    rect, det = locate_eye_core(blob0)
    RESULT["eye_core"] = det
    for k in ("box_max_255", "box_p99_255", "box_p50_255"):
        say("  %-14s %s" % (k, det.get(k)))
    if rect is None:
        fail("no eye core found in the aimed head box; the ladder has no subject")
        stop_pie()
        dump()
        return 1
    say("  chosen core rect %s   (%s)" % (rect, json.dumps(det.get("chosen"))))
    # a magnified crop of the subject, committed for the eyes gate
    try:
        F.write_magnified(blob0, det["box"][0], det["box"][1], det["box"][2], 4,
                          os.path.join(EVIDENCE_DIR, "ladder_subject_head_x4.png"))
    except Exception as exc:
        warn("subject crop failed: %s: %s" % (type(exc).__name__, exc))

    say("== J  THE LADDER ==")
    say("  %-8s %-9s %-9s %-9s %-9s %-7s  %s"
        % ("EyeEm", "coreMean", "coreMax", "coreMin", "sat>=250", "cap_s", "crop"))
    for v in tuple(LADDER) + tuple(EXTRA_DOWN):
        ok, err = set_eye_emissive(THREAT_COMP, v)
        if not ok:
            fail("could not set EyeEmissive=%s: %s" % (v, err))
            break
        # let the parameter propagate and auto-exposure react before reading
        for _ in range(3):
            blob, secs, why = yield from capture_once(xf)
            if blob is None:
                fail("ladder capture at %s returned no image: %s" % (v, why))
                stop_pie()
                dump()
                return 1
            yield from H.wait_seconds(0.35, " rung-settle")
        m = rect_stats(blob, rect)
        sat = m["clipped_px"]
        crop = ""
        try:
            # write_magnified takes a SINGLE side, so the crop is a square of max(w,h) around the
            # rect's top-left: nothing in the subject is cropped away, which is what a visual gate
            # needs.  The NUMBERS above come from the exact rect, not from this square.
            side = max(rect[2], rect[3])
            fn = "ladder_em%05.2f_core_x8.png" % v
            F.write_magnified(blob, rect[0], rect[1], side, 3,
                              os.path.join(EVIDENCE_DIR, fn))
            crop = fn
        except Exception as exc:
            warn("crop at %s failed: %s: %s" % (v, type(exc).__name__, exc))
        rung = {"eye_emissive": v,
                "core_mean_255": round(m["lum_mean_255"], 4),
                "core_max_255": round(m["max_255"], 3),
                "core_min_255": round(m["min_255"], 3),
                "core_p99_255": round(m.get("p99_255", 0.0), 3),
                "saturated_px": sat, "core_rect": rect, "crop": crop}
        RESULT["rungs"].append(rung)
        say("  %-8.2f %-9.3f %-9.2f %-9.3f %-9d %-7.2f  %s"
            % (v, rung["core_mean_255"], rung["core_max_255"], rung["core_min_255"],
               sat, secs, crop))
        dump(False)

    say("== K  READ THE TRANSFER CURVE ==")
    rs = RESULT["rungs"]
    if len(rs) >= 2:
        for a, b in zip(rs, rs[1:]):
            dmean = b["core_mean_255"] - a["core_mean_255"]
            dem = b["eye_emissive"] - a["eye_emissive"]
            slope = (dmean / dem) if dem else None
            say("  %5.2f -> %5.2f : dMean %+8.3f  slope %s"
                % (a["eye_emissive"], b["eye_emissive"], dmean,
                   ("%.4f" % slope) if slope is not None else "n/a"))
            b["slope_from_prev"] = slope
        lo = min(rs, key=lambda r: r["eye_emissive"])
        hi = max(rs, key=lambda r: r["eye_emissive"])
        dyn = hi["core_mean_255"] - lo["core_mean_255"]
        RESULT["dynamic_range"] = {
            "from_emissive": hi["eye_emissive"], "to_emissive": lo["eye_emissive"],
            "mean_high": hi["core_mean_255"], "mean_low": lo["core_mean_255"],
            "delta_mean": round(dyn, 4),
            "relative": round(dyn / lo["core_mean_255"], 5) if lo["core_mean_255"] else None}
        say("  dynamic range over the ladder: %+.3f/255  (relative %.4f)"
            % (dyn, RESULT["dynamic_range"]["relative"] or 0.0))
        # the plateau test: is the top of the ladder flat?
        top = [r for r in rs if r["eye_emissive"] >= 6.0]
        if len(top) >= 2:
            spread = max(r["core_mean_255"] for r in top) - min(r["core_mean_255"] for r in top)
            sat_spread = max(r["saturated_px"] for r in top) - min(r["saturated_px"] for r in top)
            RESULT["plateau_test"] = {"rungs": [r["eye_emissive"] for r in top],
                                      "core_mean_spread": round(spread, 4),
                                      "saturated_px_spread": sat_spread}
            say("  plateau test over EyeEmissive >= 6.0: core mean spread %.4f/255, "
                "saturated-pixel spread %d" % (spread, sat_spread))
            say("  -> %s" % ("FLAT: the top of the ladder is a plateau, so the breath cannot show"
                             if spread < 1.0 else
                             "the top of the ladder still moves; no plateau at this range"))
        RESULT["verdict_material_slot"] = ("GN_Face is on a mesh slot" if not how.startswith("FALLBACK")
                                           else "GN_Face NOT on any mesh slot -- FALLBACK used")
        say("  material slot verdict: %s" % RESULT["verdict_material_slot"])

    say("== L  BREATH-PAIR PROBE: what criterion 1 would ACTUALLY read for a candidate breath ==")
    # WHY THIS STAGE EXISTS.  The ladder above measures the transfer curve d(displayed)/d(emissive),
    # and that curve is strongly COMPRESSED near the top: about 3.4 luma per emissive unit at
    # EyeEmissive 8.0 against 26.6 at 0.5.  So the obvious inference -- "author E2's 0.8..1.2
    # multiplier and the displayed swing follows" -- is wrong by roughly a factor of three, and
    # §E2's own window lands BELOW E4's 0.15 floor.  Inferring that from a fitted curve is still an
    # inference.  So each candidate is measured directly: park the emissive at the breath's trough,
    # its mean and its crest as three STATIC values, and read the displayed luma at each.  That is
    # the exact quantity criterion 1 is about, with the nonlinearity and any clipping included,
    # and it costs three captures per candidate.
    #
    # c1 is reported two ways because the cycle mean of a curve-compressed sinusoid is not its
    # midpoint: MID uses displayed(base), MIDPOINT uses (hi+lo)/2.  The truth lies between them.
    CANDIDATES = ((8.0, 0.20),   # §E2 exactly as specified -- the control
                  (8.0, 0.45), (4.0, 0.45), (3.0, 0.45), (2.0, 0.42), (2.0, 0.50))
    RESULT["breath_candidates"] = []
    say("  %-16s %-8s %-8s %-8s %-8s %-8s %-8s %-6s"
        % ("(base,amp)", "lo_em", "hi_em", "lo_disp", "mid_disp", "hi_disp", "c1_mid", "sat"))
    for base, amp in CANDIDATES:
        vals = {}
        crops = {}
        for tag, em in (("lo", base * (1.0 - amp)), ("mid", base), ("hi", base * (1.0 + amp))):
            ok, err = set_eye_emissive(THREAT_COMP, em)
            if not ok:
                fail("could not set EyeEmissive=%s: %s" % (em, err))
                stop_pie()
                dump()
                return 1
            for _ in range(3):
                blob, secs, why = yield from capture_once(xf)
                if blob is None:
                    fail("breath-probe capture (%s, %s) returned no image: %s" % (base, em, why))
                    stop_pie()
                    dump()
                    return 1
                yield from H.wait_seconds(0.35, " probe-settle")
            m = rect_stats(blob, rect)
            vals[tag] = {"emissive": round(em, 5), "disp": m["lum_mean_255"],
                         "disp_max": m["max_255"], "sat": m["clipped_px"]}
            try:
                fn = "breath_b%05.2f_a%05.2f_%s_head_x4.png" % (base, amp, tag)
                F.write_magnified(blob, det["box"][0], det["box"][1], det["box"][2], 4,
                                  os.path.join(EVIDENCE_DIR, fn))
                crops[tag] = fn
            except Exception as exc:
                warn("breath-probe crop (%s,%s,%s) failed: %s: %s"
                     % (base, amp, tag, type(exc).__name__, exc))
        lo, mid, hi = vals["lo"]["disp"], vals["mid"]["disp"], vals["hi"]["disp"]
        c1_mid = ((hi - lo) / mid) if mid > 0 else None
        c1_midpoint = ((hi - lo) / ((hi + lo) / 2.0)) if (hi + lo) > 0 else None
        mm = (hi / lo) if lo > 0 else None
        rec = {"base": base, "amp": amp, "points": vals, "crops": crops,
               "c1_mid": round(c1_mid, 5) if c1_mid is not None else None,
               "c1_midpoint": round(c1_midpoint, 5) if c1_midpoint is not None else None,
               "disp_max_over_min": round(mm, 5) if mm is not None else None,
               "crest_sat_px": vals["hi"]["sat"],
               "crest_disp_max": vals["hi"]["disp_max"]}
        RESULT["breath_candidates"].append(rec)
        say("  (%4.2f,%5.2f)  %-8.3f %-8.3f %-8.3f %-8.3f %-8.3f %-8.4f %-6d"
            % (base, amp, vals["lo"]["emissive"], vals["hi"]["emissive"], lo, mid, hi,
               c1_mid or 0.0, vals["hi"]["sat"]))
        dump(False)
    say("")
    say("  %-16s %-9s %-9s %-11s %-9s  %s"
        % ("(base,amp)", "c1_mid", "c1_midpt", "dispMax/Min", "crestSat", "verdict vs E4"))
    for rec in RESULT["breath_candidates"]:
        c1 = rec["c1_mid"]
        mm = rec["disp_max_over_min"]
        ok1 = (c1 is not None and 0.15 <= c1 <= 0.45)
        ok4 = (mm is not None and mm <= 1.5)
        v = "c1 %s (%.4f), c4 %s (%.4f)" % ("PASS" if ok1 else "FAIL", c1 or 0.0,
                                            "PASS" if ok4 else "FAIL", mm or 0.0)
        rec["c1_in_band"] = ok1
        rec["c4_ok"] = ok4
        rec["crest_saturated"] = rec["crest_sat_px"] > 0
        say("  (%4.2f,%5.2f)  %-9.4f %-9.4f %-11.4f %-9d  %s%s"
            % (rec["base"], rec["amp"], c1 or 0.0, rec["c1_midpoint"] or 0.0, mm or 0.0,
               rec["crest_sat_px"], v, "   CREST SATURATED" if rec["crest_saturated"] else ""))
    good = [r for r in RESULT["breath_candidates"]
            if r.get("c1_in_band") and r.get("c4_ok") and not r.get("crest_saturated")]
    RESULT["breath_choice"] = {
        "candidates_passing_all_three": [[r["base"], r["amp"]] for r in good],
        "rule": "c1 inside E4's 0.15-0.45, displayed max/min <= 1.5 (E4 criterion 4), and NO "
                "saturated pixel at the crest -- the last is the brief's 'do not push the eye "
                "into the tonemapper shoulder'"}
    say("")
    say("  candidates satisfying c1 AND c4 AND an unsaturated crest: %s"
        % (RESULT["breath_choice"]["candidates_passing_all_three"] or "NONE"))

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
    H.drive(run(), "eyes_emissive_ladder_pie")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()