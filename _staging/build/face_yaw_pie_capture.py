# -*- coding: utf-8 -*-
r"""
face_yaw_pie_capture.py -- photograph the antagonist's head IN PIE, where the C++ sets the yaw.

WHY THIS SCRIPT EXISTS, after three editor-world capture attempts that all failed the same way
The editor-world passes set the mesh component's RelativeRotation after spawning and read it back,
and the readback always confirmed the new value -- and the render never changed.  The side-by-side at
Research/evidence/face_yaw_correction/COMPARE_az270_asauthored_vs_corrected_x3.png is the proof: two
frames from the SAME camera azimuth, one at rel_yaw 180 and one at rel_yaw -90, showing the same
hood arch, the same tooth arcade and the same ball joints.  A 90 deg rotation cannot produce that.

The cause is that a component on an already-registered editor-world actor needs its RENDER state
rebuilt after a transform change, and this build exposes no way to ask for it:
USkeletalMeshComponent has no update_component_to_world and no mark_render_transform_dirty in
Python, so there is nothing to call.  A component's stored value and the transform the renderer
uses are two different facts, and only the readback was telling the truth.

So this script stops trying to imitate the product.  It starts PIE, where the GameMode spawns the
antagonist and AGNThreat::BeginPlay sets the yaw for real, and it photographs THAT.  Nothing here
writes a component transform, so the entire class of "did my edit reach the renderer" problems is
removed rather than worked around.

THE COMPARISON IS WITHIN THIS RUN, which is the point.  All eight azimuths are captured in one PIE
session with one camera-relative light, so "which azimuth shows the face" is a controlled question:
the lighting is identical across the ring by construction.  Comparing this run's frontal frame with
an OLDER run's frontal frame would not be controlled -- the older frames put the camera at world
bearing 315 and this one puts it at 45, i.e. opposite sides of the park's fixed lamp, which is
precisely the confound that made eyes_flicker_e4 vs eyes_flicker_e5 unreadable.

CAMERA, held identical to eyes_flicker_e4/_e5 so the crops are comparable frame for frame:
    centre = the LIVE head bone's world xy, re-read per azimuth
    r = 150 cm, camera z = aim z = head_z + 16, fov = 60 (viewport default)
    azimuth = actor yaw + off, off = 0/45/.../315.  off = 0 is the actor's own +X, his nose.

IT WRITES   Research/evidence/face_yaw_correction/pie_az<NNN>.png  (8 frames)
            _staging/build/face_yaw_pie_capture_result.json
IT DOES NOT WRITE  any .uasset, .umap, Config/ or Source/ file.  PIE is ended before this returns.

RUN  _staging\build\launch_face_yaw_capture.ps1 -Script <this> -Receipt <the json>
"""

import json
import math
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import unreal  # noqa: E402  (presence check for H.drive's outside-the-editor branch)

import capture_eyes_gate_towerhome as H  # noqa: E402  proven harness, imported as a library

for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PROJECT = r"E:\GNight"
EVIDENCE_DIR = os.path.join(PROJECT, "Research", "evidence", "face_yaw_correction")
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "face_yaw_pie_capture_result.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

FOV = 60.0
AZIMUTHS = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)
CAM_DISTANCE_CM = 150.0
AIM_DZ_CM = 16.0
SETTLE_FRAMES = 4
LIGHT_OFFSET_CM = 100.0
LIGHT_LIFT_CM = 45.0
LIGHT_CD = 3000.0
TICK_BUDGET = 60 * 60 * 20

# 2026-10-04: the v43 acceptance gate needs the JUMPSCARE framing, and 150 cm is not it.
#
# The reason this is a knob and not a second script: the mesh-damage argument for the swap is
# stated in triangles-per-pixel AT THE JUMPSCARE FRAMING (~1.48 px per triangle edge on v43
# against ~0.27 on the shipped mesh), and the two defects being cleared -- the jaw rod
# bisecting the face and the mask reading as a flat photo card -- are described as "fully
# visible" at that framing. Judging them at 150 cm judges a different shot: this session's
# 150 cm PIE ring showed the mask dot-grid defect unmistakably and showed NO jaw rod in
# EITHER mesh, which is a statement about the framing rather than about the fix.
#
# So distance, azimuth list, filename prefix and output are all selectable, and the result
# records the values used. Defaults are unchanged, so an unqualified run still reproduces the
# original ring frame for frame.
#
#   GN_PIE_CAM_CM      camera distance in cm          (default 150)
#   GN_PIE_AZ          comma-separated azimuths       (default the eight-way ring)
#   GN_PIE_PREFIX      png filename prefix            (default "pie_az")
#   GN_PIE_RESULT      result json path               (default face_yaw_pie_capture_result.json)
#
# The light moves with the camera (LIGHT_OFFSET_CM is added to the distance), so a closer run
# is lit identically across its own ring and stays a controlled comparison within itself.
_env_cm = (os.environ.get("GN_PIE_CAM_CM") or "").strip()
if _env_cm:
    CAM_DISTANCE_CM = float(_env_cm)
_env_az = (os.environ.get("GN_PIE_AZ") or "").strip()
if _env_az:
    AZIMUTHS = tuple(float(x) for x in _env_az.split(",") if x.strip())
PNG_PREFIX = (os.environ.get("GN_PIE_PREFIX") or "pie_az").strip()
_env_res = (os.environ.get("GN_PIE_RESULT") or "").strip()
if _env_res:
    RESULT_JSON = _env_res

ROWS = []
RESULT = {
    "mode": None, "level": LEVEL, "started_utc": None, "elapsed_s": None,
    "map_assert": {}, "pie": {}, "threat": {}, "rel_yaw": None,
    "face_azimuth_actor_deg": None, "frames": [], "predicted_face_azimuth_deg": 0.0,
    "warnings": [], "failures": [],
}
T0 = time.time()
LIT = {"actor": None}


def say(m=""):
    line = str(m)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        H.U.log(line)
    except Exception:
        pass


def warn(m):
    RESULT["warnings"].append(str(m))
    say("  WARN  %s" % m)


def fail(m):
    RESULT["failures"].append(str(m))
    say("  FAIL  %s" % m)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


def dump():
    RESULT["elapsed_s"] = round(time.time() - T0, 2)
    try:
        with open(RESULT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=1, default=str)
    except Exception:
        say("could not write %s: %s" % (RESULT_JSON, traceback.format_exc()))


def xf_at(loc, aim, fov=FOV):
    dx, dy, dz = aim[0] - loc[0], aim[1] - loc[1], aim[2] - loc[2]
    horiz = math.hypot(dx, dy)
    return {"location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
            "rotation": {"pitch": math.degrees(math.atan2(dz, horiz)),
                         "yaw": math.degrees(math.atan2(dy, dx)), "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}, "fov": float(fov)}


def capture_once(xf):
    raw = yield from H.wait_ticket(H.MCP.call_tool_beg(
        H.TOOLSET_APP, "CaptureViewport",
        {"captureTransform": xf, "annotations": dict(H.ANNOTATIONS), "bShowUI": False}))
    return H._image_bytes(H._parse_return(raw))


def game_world():
    try:
        return H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def find_threat(w):
    """By class + SkeletalMesh asset path.  Never by a name substring -- find_actors filters on
    LABEL and has already cost this project a wrong answer once (AGENTS.md: a PlayerStart census
    that returned 0 on a level that has two)."""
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
                   "mesh_path": m.get_path_name(), "world": w.get_name()}

            # ⛔ OPTIONAL RUNTIME MESH OVERRIDE, and it exists to make the BEFORE capture at the
            # JUMPSCARE framing possible without a rebuild.
            #
            # The v43 swap lives in AGNThreat::BeginPlay, so the only way to photograph the
            # SHIPPED mesh in the same shot is to put it back on the live actor after play has
            # begun. Doing it here rather than by flipping a C++ constant and rebuilding keeps
            # the comparison otherwise perfectly controlled: same actor, same PIE world, same
            # head and jaw transforms, same single moving light, same camera, same framing.
            # Only the mesh asset differs, which is exactly the variable under test.
            #
            # It is a MEASUREMENT override, not a product change: nothing is written to disk and
            # the editor session ends without saving. GN_FORCE_MESH is unset by default.
            _force = (os.environ.get("GN_FORCE_MESH") or "").strip()
            if _force:
                try:
                    forced = H.U.load_asset(_force)
                    if forced is None:
                        warn("GN_FORCE_MESH=%s did not load; leaving the actor's own mesh"
                             % _force)
                    else:
                        c.set_skeletal_mesh(forced)
                        rec["mesh_forced_to"] = _force
                        rec["mesh_path"] = c.get_skeletal_mesh_asset().get_path_name()
                        say("  RUNTIME OVERRIDE: mesh set to %s (measurement only, nothing saved)"
                            % rec["mesh_path"])
                except Exception as exc:
                    warn("GN_FORCE_MESH override failed: %s: %s" % (type(exc).__name__, exc))

            lo = a.get_actor_location()
            ro = a.get_actor_rotation()
            rec["actor_loc"] = [round(float(lo.x), 2), round(float(lo.y), 2), round(float(lo.z), 2)]
            rec["actor_yaw"] = round(float(ro.yaw), 3)
            try:
                rr = c.get_editor_property("relative_rotation")
                rec["relative_rotation_pyr"] = [round(float(x), 4)
                                                for x in (rr.pitch, rr.yaw, rr.roll)]
                rec["rel_yaw"] = round(float(rr.yaw), 4)
            except Exception as exc:
                rec["rel_yaw"] = None
                rec["relative_rotation_pyr"] = "raised %s: %s" % (type(exc).__name__, exc)
            for bn in ("head", "jaw"):
                try:
                    t = c.get_bone_transform(bn).translation
                    rec[bn + "_world"] = [round(float(t.x), 2), round(float(t.y), 2),
                                          round(float(t.z), 2)]
                except Exception as exc:
                    rec[bn + "_world"] = "raised %s: %s" % (type(exc).__name__, exc)
            return rec, None
    return None, "no actor carries a SkeletalMesh whose asset path contains GN_Grandpa"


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


def run():
    import datetime
    RESULT["started_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
    RESULT["mode"] = "REAL"
    H.need("unreal", H.require_editor())

    banner("A  MAP ASSERT -- requested explicitly; EditorStartupMap is NOT relied on")
    H.load_level(LEVEL_PACKAGE)
    yield from H.wait_seconds(1.5, " level-settle")
    names = {}
    try:
        names["editor_level_library"] = str(H.U.EditorLevelLibrary.get_editor_world().get_name())
    except Exception as exc:
        names["editor_level_library"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        w = H.U.get_editor_subsystem(H.U.UnrealEditorSubsystem).get_editor_world()
        names["unreal_editor_subsystem"] = str(w.get_name()) if w else None
    except Exception as exc:
        names["unreal_editor_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    ok = LEVEL in json.dumps(names, default=str)
    RESULT["map_assert"] = {"requested": LEVEL_PACKAGE, "names": names, "assert_ok": ok}
    say("  map names: %s" % json.dumps(names, default=str))
    if not ok:
        fail("could not confirm the map is %s; refusing to capture" % LEVEL)
        dump()
        return 1

    banner("B  KEEP THE EDITOR ALIVE")
    # EditorPythonExecuter.cpp:71-78 calls QUIT_EDITOR on the first tick after the script returns
    # unless this flag is set, which is what silently ended the first three PIE attempts.
    kept = False
    for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        eps = getattr(H.U, attr, None)
        if eps is None:
            continue
        try:
            eps.set_keep_python_script_alive(True)
            RESULT["keep_python_script_alive"] = attr
            kept = True
            say("  unreal.%s.set_keep_python_script_alive(True)" % attr)
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (attr, type(exc).__name__, exc))
    if not kept:
        fail("could not set KeepPythonScriptAlive; the editor will quit on the next tick")
        dump()
        return 1

    banner("C  MCP")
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
        fail("MCP never answered; no frame can be captured without it")
        dump()
        return 1

    banner("D  START PIE -- the GameMode spawns the antagonist and BeginPlay sets the yaw")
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
        RESULT["pie"] = {"started": False}
        fail("no PIE entry point worked")
        dump()
        return 1

    banner("E  WAIT FOR THE ANTAGONIST")
    rec = None
    for _ in range(240):
        w = game_world()
        if w is not None:
            rec, why = find_threat(w)
            if rec is not None:
                break
        yield from H.wait_seconds(0.5, " waiting-for-threat")
    if rec is None:
        fail("the antagonist never appeared in the PIE world")
        stop_pie()
        dump()
        return 1
    RESULT["threat"] = rec
    RESULT["rel_yaw"] = rec.get("rel_yaw")
    say("  %s  class=%s" % (rec["actor"], rec["class"]))
    for k in ("mesh_path", "actor_loc", "actor_yaw", "relative_rotation_pyr",
              "head_world", "jaw_world"):
        say("  %-22s %s" % (k, json.dumps(rec.get(k), default=str)))
    rel = rec.get("rel_yaw")
    if rel is None:
        fail("could not read the threat's mesh rel_yaw in PIE")
        stop_pie()
        dump()
        return 1
    face_az = (90.0 + float(rel) + 180.0) % 360.0 - 180.0
    RESULT["face_azimuth_actor_deg"] = round(face_az, 3)
    say("  rig(+90) + rel_yaw(%+.1f) = face azimuth %+.1f actor-local" % (float(rel), face_az))
    if abs(face_az) > 1.0:
        warn("the product's own runtime yaw puts the face at %+.1f, not on his nose" % face_az)

    head = rec.get("head_world")
    if not isinstance(head, list):
        fail("no head bone world position in PIE; the camera has nothing to aim at")
        stop_pie()
        dump()
        return 1
    cx, cy, hz = head[0], head[1], head[2]
    yaw = float(rec.get("actor_yaw") or 0.0)
    aim = (cx, cy, hz + AIM_DZ_CM)
    say("  head bone world (%.2f, %.2f, %.2f)  actor yaw %.1f" % (cx, cy, hz, yaw))
    say("  aim (%.2f, %.2f, %.2f)  r=%.0f cm  light %.0f cd at r+%.0f cm along the camera bearing"
        % (aim[0], aim[1], aim[2], CAM_DISTANCE_CM, LIGHT_CD, LIGHT_OFFSET_CM))

    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)

    banner("F  CAPTURE THE RING -- one light, moved with the camera, so all eight are lit alike")
    lit = None
    w = game_world()
    if w is not None:
        lv = H.U.Vector()
        lv.x, lv.y, lv.z = cx + CAM_DISTANCE_CM + LIGHT_OFFSET_CM, cy, aim[2] + LIGHT_LIFT_CM
        lr = H.U.Rotator()
        lr.pitch, lr.yaw, lr.roll = 0.0, 0.0, 0.0
        lit = H.U.EditorLevelLibrary.spawn_actor_from_class(H.U.PointLight, lv, lr)
    if lit is None:
        warn("could not spawn a PointLight; a dark view will NOT mean 'no face'")
    else:
        lc = lit.get_component_by_class(H.U.PointLightComponent)
        if lc is None:
            warn("the PointLight exposes no PointLightComponent; frames may be unlit")
        else:
            for prop, val in (("intensity", LIGHT_CD), ("attenuation_radius", 4000.0)):
                try:
                    lc.set_editor_property(prop, val)
                except Exception as exc:
                    warn("light %s: %s: %s" % (prop, type(exc).__name__, exc))
            try:
                say("  PointLightComponent intensity read back = %.0f cd"
                    % float(lc.get_editor_property("intensity")))
            except Exception as exc:
                warn("could not read the light intensity back: %s" % exc)

    for off in AZIMUTHS:
        a = math.radians(yaw + off)
        bx, by = math.cos(a), math.sin(a)
        ldist = CAM_DISTANCE_CM + LIGHT_OFFSET_CM
        if lit is not None:
            try:
                lv = H.U.Vector()
                lv.x, lv.y, lv.z = cx + ldist * bx, cy + ldist * by, aim[2] + LIGHT_LIFT_CM
                lit.set_actor_location(lv, False, True)
            except Exception as exc:
                warn("could not place the light at az %03d: %s" % (off, exc))
        cam = (cx + CAM_DISTANCE_CM * bx, cy + CAM_DISTANCE_CM * by, aim[2])
        xf = xf_at(cam, aim, FOV)
        blob = None
        why = "no capture"
        for _ in range(SETTLE_FRAMES):
            b, why = yield from capture_once(xf)
            if b is not None:
                blob = b
        path = os.path.join(EVIDENCE_DIR, "%s%03d.png" % (PNG_PREFIX, int(off)))
        if blob is None:
            fail("az %03d: capture failed (%s)" % (off, why))
            continue
        with open(path, "wb") as fh:
            fh.write(blob)
        RESULT["frames"].append({"az": off, "camera_world": [round(c, 1) for c in cam],
                                 "png": path, "bytes": len(blob)})
        say("  az %03d  cam (%.1f, %.1f, %.1f)  -> %s (%d B)"
            % (off, cam[0], cam[1], cam[2], os.path.basename(path), len(blob)))

    banner("G  DONE")
    say("  %d frame(s) written to %s" % (len(RESULT["frames"]), EVIDENCE_DIR))
    say("  product rel_yaw %+.1f  ->  face azimuth %+.1f actor-local (predicted %.1f)"
        % (float(rel), face_az, RESULT["predicted_face_azimuth_deg"]))
    stop_pie()
    dump()
    say("")
    say("WROTE %s  (%.1fs, %d warning(s), %d failure(s))"
        % (RESULT_JSON, RESULT["elapsed_s"], len(RESULT["warnings"]), len(RESULT["failures"])))
    return 0


try:
    # H.drive is NON-BLOCKING: it registers a slate post-tick callback and RETURNS, and the
    # generator is pumped from that callback.  So nothing may be written from a `finally` around it
    # -- an outer finally fires the instant drive() returns, which is what the first run of this
    # script did: elapsed 0.02 s, an empty receipt, and a launcher that killed the editor before the
    # generator had executed a single statement.  The receipt is written from INSIDE the generator,
    # at every exit, exactly as eyes_flicker_gate_e5.py does it.
    H.drive(run(), "face_yaw_pie_capture")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()
