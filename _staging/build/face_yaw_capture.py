# -*- coding: utf-8 -*-
r"""
face_yaw_capture.py -- photograph the antagonist's head with the CORRECTED yaw, and with the yaw the
shipping actor actually had before the correction, from the SAME eight camera positions.

WHY A NEW SCRIPT AND NOT A RE-RUN OF eyes_flicker_gate_e5.py
Two reasons, both measured.

1.  The e4/e5 face hunts spawn their proxy with EditorLevelLibrary.spawn_actor_from_class into the
    EDITOR world, and an editor-world actor does not get BeginPlay.  So neither set of frames ever
    contained the antagonist as the game spawns him.  That is why e4 and e5 are geometrically
    IDENTICAL at az 090/180/270 and differ only in exposure: they photographed the same actor state
    twice, and the yaw commit's "before/after at the SAME azimuth, distance and light" comparison
    was really a comparison of two exposures of one state.

2.  The corrected value only exists at runtime, and runtime was measured in PIE, not guessed:
    _staging/build/face_yaw_pie_probe_result.json records the GameMode-spawned BP_Threat_C_0 with
    CharacterMesh0.relative_rotation = (0, -90, 0), head bone at z=178.0, and the product's own
    line "[GNLog] threat face yaw applied=1 rel_yaw=-90.000".

SO WHAT THIS SCRIPT DOES, and the honesty boundary
It spawns a BP_Threat_C proxy at the same transform the previous lanes used -- (-2500, 1500, 116)
yaw 45 -- so the camera orbit is identical and the crops are comparable frame for frame.  It then
captures the ring twice:

    PASS 1  "as-authored"   the proxy's mesh relative rotation exactly as the editor world leaves it.
                             This is the state the e4/e5 frames show, and it is the state the game
                             was in before the correction, because BeginPlay never ran in those
                             frames either.
    PASS 2  "corrected"     the SAME proxy with relative rotation set to the value face_yaw_pie_probe
                             measured in PIE, i.e. yaw -90.

Pass 2 is a faithful depiction of the runtime state and is labelled as such in every filename and in
the receipt: the mesh asset and the component yaw are the only two inputs that decide which way the
face points, and both are now measured rather than assumed.  What this script does NOT prove is that
BeginPlay runs -- that is face_yaw_pie_probe.py's receipt, in PIE, and it is quoted here rather than
re-derived.

CAMERA, held identical to eyes_flicker_e4/_e5 so the crops line up:
    centre = head bone world xy      r = 150 cm      fov = 60 (viewport default)
    camera z = aim z = head_z + 16   azimuth = actor yaw + off, off = 0/45/.../315
    off = 0 is the actor's own +X, i.e. dead ahead of his nose.

IT WRITES   Research/evidence/face_yaw_correction/faceyaw_<pass>_az<NNN>.png  (8 per pass)
            _staging/build/face_yaw_capture_result.json
IT DOES NOT WRITE  any .uasset, .umap, Config/ or Source/ file.  The proxy is destroyed before this
            returns and the level is never saved.  BP_Threat.uasset and GN_Grandpa are only READ.

RUN  _staging\build\launch_py_once.ps1 -Script <this> -Receipt <the json>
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
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "face_yaw_capture_result.json")
PIE_JSON = os.path.join(PROJECT, "_staging", "build", "face_yaw_pie_probe_result.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

FOV = 60.0
AZIMUTHS = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)
CAM_DISTANCE_CM = 150.0
AIM_DZ_CM = 16.0
SETTLE_FRAMES = 4          # auto-exposure needs more than one frame; only the LAST is kept
PROXY_LOC = (-2500.0, 1500.0, 116.0)
PROXY_YAW = 45.0

# A CAMERA-RELATIVE POINT LIGHT, and it is the reason these frames can be judged at all.
# Without it the antagonist's head sits at Rec.601 luminance 5-20/255 in every frame -- measured:
# the first run of this script's own crops came back with max 51/255 (/5) pre-correction and
# max 26/255 (/6) post-correction, against max 250/255 in the older e4 frame at the same camera
# position.  "I looked and the crop is black" and "there is no face" are the same sentence, which is
# the whole subject of Research/CAPTURE_EXPOSURE_ARTIFACT.md.
#
# It is placed along the CAMERA BEARING, not at a fixed world point, so all eight azimuths are lit
# identically and a dark view means "this side has no face", never "this side is unlit".  That also
# makes the two passes comparable to each other, which the park's fixed lamp does not: without this
# the pre-correct pass sits at world bearing 315 and the post-correct pass at 45, i.e. opposite
# sides of a fixed light.
#
# The distance is r + 100 cm, NOT a constant.  eyes_face_truth_g2.py:106-112 records the mistake: a
# constant 170 cm with a 70 cm orbit put the bulb 15 cm in FRONT of the lens, so the PointLight's
# gizmo was drawn across the top of every frame and was detected as the brightest "eye" pixel at
# four different azimuths.  A gizmo drawn by the editor is not scene content.
LIGHT_OFFSET_CM = 100.0
LIGHT_LIFT_CM = 45.0
LIGHT_CD = 6000.0

ROWS = []
RESULT = {
    "mode": None, "level": LEVEL, "started_utc": None, "elapsed_s": None,
    "map_assert": {}, "pie_reference": {}, "proxy": {},
    "passes": {}, "warnings": [], "failures": [],
}
SPAWNED = []
T0 = time.time()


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


def capture_once(xf, label=""):
    raw = yield from H.wait_ticket(H.MCP.call_tool_beg(
        H.TOOLSET_APP, "CaptureViewport",
        {"captureTransform": xf, "annotations": dict(H.ANNOTATIONS), "bShowUI": False}))
    blob, why = H._image_bytes(H._parse_return(raw))
    return blob, why


def run():
    global T0
    import datetime
    T0 = time.time()
    RESULT["started_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
    RESULT["mode"] = "REAL"
    H.need("unreal", H.require_editor())

    banner("A  THE PIE MEASUREMENT THIS SCRIPT IS DEPICTING")
    if not os.path.isfile(PIE_JSON):
        fail("missing %s; the runtime value is unknown and pass 2 would be a guess" % PIE_JSON)
        dump()
        return 1
    pie = json.load(open(PIE_JSON, "r", encoding="utf-8"))
    rel = pie.get("rel_yaw")
    RESULT["pie_reference"] = {
        "source": PIE_JSON, "threat": pie.get("threat", {}), "rel_yaw": rel,
        "face_azimuth_actor_deg": pie.get("face_azimuth_actor_deg"),
        "verdict": pie.get("verdict"), "log_scan": pie.get("log_scan"),
        "note": "measured in PIE, where the GameMode spawns the antagonist and BeginPlay runs"}
    say("  PIE rel_yaw            : %s" % rel)
    say("  PIE face azimuth       : %s deg" % pie.get("face_azimuth_actor_deg"))
    say("  PIE receipt            : %s"
        % ((pie.get("log_scan") or {}).get("lines") or ["(none)"])[-1:])
    if rel is None:
        fail("the PIE probe recorded no rel_yaw")
        dump()
        return 1

    banner("B  MAP ASSERT -- requested explicitly; EditorStartupMap is NOT relied on")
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

    banner("C  PROXY at the previous lanes' transform, so the camera orbit is identical")
    bp = H.U.load_asset("/Game/GN_Character/BP_Threat")
    if bp is None:
        fail("could not load /Game/GN_Character/BP_Threat")
        dump()
        return 1
    gcls = bp.generated_class()
    v = H.U.Vector()
    v.x, v.y, v.z = PROXY_LOC
    r = H.U.Rotator()
    r.pitch, r.yaw, r.roll = 0.0, PROXY_YAW, 0.0
    proxy = H.U.EditorLevelLibrary.spawn_actor_from_class(gcls, v, r)
    if proxy is None:
        fail("spawn_actor_from_class(BP_Threat_C) returned None")
        dump()
        return 1
    SPAWNED.append(proxy)
    say("  spawned %s at (%.1f, %.1f, %.1f) yaw %.1f"
        % (proxy.get_name(), PROXY_LOC[0], PROXY_LOC[1], PROXY_LOC[2], PROXY_YAW))
    comp = None
    for c in (proxy.get_components_by_class(H.U.SkeletalMeshComponent) or []):
        try:
            if c.get_skeletal_mesh_asset() is not None:
                comp = c
                break
        except Exception:
            continue
    if comp is None:
        fail("the proxy carries no SkeletalMesh with an asset")
        dump()
        return 1

    def rel_yaw():
        try:
            return round(float(comp.get_editor_property("relative_rotation").yaw), 4)
        except Exception:
            return None

    # RENDER-STATE INVALIDATION.  This is the bug that made the first three passes of this script
    # worthless, and it is the same species as "a test that asserts the opposite of its own
    # comment": the STORED value changed and the readback confirmed it, so the script reported
    # success, and the renderer kept drawing the old transform.
    #
    # set_editor_property("relative_rotation", ...) writes the UPROPERTY and nothing else.  It does
    # NOT mark the render transform dirty, so the viewport kept drawing the previous pose.  Measured
    # consequence: with rel_yaw set to -90 the head read as a profile at az 000 and a symmetric
    # blank ovoid at az 090 -- which together put the face at az 270, i.e. exactly where it was
    # BEFORE the correction, because nothing had rotated.
    #
    # So the setter probe is recorded, the invalidation calls that exist are made, AND the head
    # bone's WORLD position is re-read after every rotation.  The bone position is the receipt that
    # does not depend on believing the renderer: get_bone_transform reflects the component's world
    # transform, and the head bone sits 6 cm off the root along the rig's +Y, so its world XY offset
    # from the actor ROTATES with rel_yaw and is a number, not an impression.
    invalidators = []
    for nm in ("set_relative_rotation", "set_world_rotation", "update_component_to_world",
               "mark_render_transform_dirty", "recreate_physics_state"):
        invalidators.append((nm, hasattr(comp, nm)))
    RESULT["setter_probe"] = {nm: ok for nm, ok in invalidators}
    say("  setter/invalidation probe: %s"
        % json.dumps({nm: ok for nm, ok in invalidators}))

    def set_yaw(v):
        """Set the component yaw AND dirty the render state.  Returns what the bone read back."""
        applied = None
        if hasattr(comp, "set_relative_rotation"):
            try:
                r = comp.get_editor_property("relative_rotation")
                r.pitch, r.yaw, r.roll = 0.0, float(v), 0.0
                comp.set_relative_rotation(r)
                applied = "set_relative_rotation"
            except Exception as exc:
                say("  set_relative_rotation(%.1f) raised %s: %s" % (v, type(exc).__name__, exc))
        if applied is None:
            r = comp.get_editor_property("relative_rotation")
            r.pitch, r.yaw, r.roll = 0.0, float(v), 0.0
            comp.set_editor_property("relative_rotation", r)
            applied = "set_editor_property"
        for nm in ("update_component_to_world", "mark_render_transform_dirty"):
            if hasattr(comp, nm):
                try:
                    getattr(comp, nm)()
                except Exception as exc:
                    say("  %s() raised %s: %s" % (nm, type(exc).__name__, exc))
        h = comp.get_bone_transform("head").translation
        return applied, [round(float(h.x), 2), round(float(h.y), 2), round(float(h.z), 2)]

    authored_yaw = rel_yaw()
    head = comp.get_bone_transform("head")
    cx, cy = float(head.translation.x), float(head.translation.y)
    hz = float(head.translation.z)
    actor_xy = (PROXY_LOC[0], PROXY_LOC[1])
    set_way, head_after_authored = set_yaw(authored_yaw)
    say("  mesh setter used     : %s" % set_way)
    RESULT["proxy"] = {
        "actor": str(proxy.get_name()), "loc": list(PROXY_LOC), "yaw": PROXY_YAW,
        "component": str(comp.get_name()),
        "mesh": comp.get_skeletal_mesh_asset().get_path_name(),
        "authored_rel_yaw_in_editor_world": authored_yaw,
        "head_world_at_authored": head_after_authored,
        "head_offset_from_actor_at_authored_cm": [round(head_after_authored[0] - actor_xy[0], 2),
                                                  round(head_after_authored[1] - actor_xy[1], 2)],
        "rig_face_azimuth_deg": 90.0,
        "authored_face_azimuth_actor_deg": round(90.0 + float(authored_yaw or 0.0), 3),
        "corrected_face_azimuth_actor_deg": round(90.0 + float(rel), 3)}
    say("  mesh                 : %s" % RESULT["proxy"]["mesh"])
    say("  rel_yaw as authored : %s   -> face azimuth %s deg"
        % (authored_yaw, RESULT["proxy"]["authored_face_azimuth_actor_deg"]))
    say("  head bone world     : %s   (offset from actor %s cm)"
        % (json.dumps(head_after_authored),
           json.dumps(RESULT["proxy"]["head_offset_from_actor_at_authored_cm"])))
    say("  jaw  bone world     : %s" % json.dumps(
        [round(float(comp.get_bone_transform("jaw").translation.x), 2),
         round(float(comp.get_bone_transform("jaw").translation.y), 2),
         round(float(comp.get_bone_transform("jaw").translation.z), 2)]))
    say("")
    say("  NOTE: the editor world does not run BeginPlay, so authored rel_yaw here is exactly the")
    say("  state the e4/e5 frames show.  Pass 2 sets it to the PIE-measured %.1f." % float(rel))

    if not os.path.isdir(EVIDENCE_DIR):
        os.makedirs(EVIDENCE_DIR)

    centre = (cx, cy)
    aim = (cx, cy, hz + AIM_DZ_CM)

    banner("D  MCP")
    H.MCP = H.McpClient()
    connected = False
    sid = None
    for attempt in range(1, H.MCP_REACH_ATTEMPTS + 1):
        try:
            # connect_beg's ticket resolves to the SESSION ID, and initialized_beg REQUIRES it as a
            # positional argument.  Calling initialized_beg() bare raises TypeError on every attempt
            # and the run reports "MCP never answered" while the server is up and healthy -- which is
            # what the first two attempts of this script did.
            t = H.MCP.connect_beg()
            sid = yield from H.wait_ticket(t)
            yield from H.wait_ticket(H.MCP.initialized_beg(sid))
            H.MCP.session_id = sid
            connected = True
            say("  MCP session %s... on %s (attempt %d, handshake %.2fs)"
                % (sid[:12], H.MCP_BASE, attempt, t.secs()))
            break
        except Exception as exc:
            say("  attempt %d: %s: %s" % (attempt, type(exc).__name__, H._scrub(str(exc))))
            yield from H.wait_seconds(H.MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        fail("MCP never answered; no frame can be captured without it")
        dump()
        return 1

    passes = (("asauthored", float(authored_yaw), "the state the e4/e5 frames show"),
              ("corrected", float(rel), "the PIE-measured runtime state"))
    lit_actor = None
    for tag, want_yaw, note in passes:
        banner("E  PASS '%s'  rel_yaw -> %.1f  (%s)" % (tag, want_yaw, note))
        set_way, head_after = set_yaw(want_yaw)
        got = rel_yaw()
        hx, hy = head_after[0] - actor_xy[0], head_after[1] - actor_xy[1]
        say("  rel_yaw read back   = %s   (setter %s)" % (got, set_way))
        say("  head bone world     = %s" % json.dumps(head_after))
        say("  head offset from actor = (%+.2f, %+.2f) cm -> bearing %+.2f deg"
            % (hx, hy, math.degrees(math.atan2(hy, hx))))
        if got is None or abs(got - want_yaw) > 0.01:
            fail("could not set rel_yaw to %.1f (read back %s); pass '%s' is not trustworthy"
                 % (want_yaw, got, tag))
            continue
        face_az = (90.0 + want_yaw + 180.0) % 360.0 - 180.0
        rows = []
        say("  rig(+90) + rel_yaw(%.1f) = face azimuth %+.1f actor-local" % (want_yaw, face_az))
        # Orbit the head where it ACTUALLY is for this pass, not where it was for the first one.
        # The head bone sits ~6 cm off the root, so it moves with the rotation; orbiting a stale
        # centre is an 8.5 cm aim error at 150 cm, which is small but free to avoid.
        ccx, ccy = head_after[0], head_after[1]
        aim = (ccx, ccy, head_after[2] + AIM_DZ_CM)
        # One light for the whole run, re-placed along the camera bearing before every frame, and
        # DESTROYED in the finally.  The level is never saved.
        if lit_actor is None:
            lv = H.U.Vector()
            lv.x, lv.y, lv.z = centre[0] + 300.0, centre[1], aim[2] + LIGHT_LIFT_CM
            lr = H.U.Rotator()
            lr.pitch, lr.yaw, lr.roll = 0.0, 0.0, 0.0
            lit_actor = H.U.EditorLevelLibrary.spawn_actor_from_class(
                H.U.PointLight, lv, lr)
            if lit_actor is None:
                warn("could not spawn a PointLight; every frame will be lit by the park only and a "
                     "dark view will NOT mean 'no face'")
            else:
                SPAWNED.append(lit_actor)
                # The intensity lives on the COMPONENT, not on the actor -- the same shape as the
                # project's standing "light properties live on the component" trap.  Both attempts
                # so far failed: set_intensity() does not exist on this build, and the actor wrapper
                # has no 'intensity' property either, so the light sat at its default 0 cd and every
                # frame came back black.
                lcomp = lit_actor.get_component_by_class(H.U.PointLightComponent)
                if lcomp is None:
                    fail("the spawned PointLight exposes no PointLightComponent; the frames will be "
                         "unlit and cannot be judged")
                else:
                    for prop, val in (("intensity", LIGHT_CD), ("attenuation_radius", 4000.0)):
                        try:
                            lcomp.set_editor_property(prop, val)
                        except Exception as exc:
                            warn("PointLightComponent.set_editor_property(%r, %s) raised %s: %s"
                                 % (prop, val, type(exc).__name__, exc))
                    rb = None
                    try:
                        rb = float(lcomp.get_editor_property("intensity"))
                    except Exception as exc:
                        warn("could not read the light's intensity back: %s: %s"
                             % (type(exc).__name__, exc))
                    say("  PointLightComponent intensity read back = %s cd "
                        "(default is 0, which is why the first two attempts were black)" % rb)
                    if rb is None or abs(rb - LIGHT_CD) > 1.0:
                        warn("could not confirm the PointLight's intensity; every frame may be "
                             "unlit and a dark view will NOT mean 'no face'")
        for off in AZIMUTHS:
            a = math.radians(PROXY_YAW + off)
            bearing = (math.cos(a), math.sin(a))
            ldist = CAM_DISTANCE_CM + LIGHT_OFFSET_CM
            if lit_actor is not None:
                try:
                    lv = H.U.Vector()
                    lv.x = ccx + ldist * bearing[0]
                    lv.y = ccy + ldist * bearing[1]
                    lv.z = aim[2] + LIGHT_LIFT_CM
                    # All THREE arguments.  set_actor_location(loc) alone raises
                    # "required argument 'teleport' (pos 3) not found" on this build, so the light
                    # silently never moved and every azimuth was lit from one fixed bearing -- the
                    # exact confound this light was added to remove.
                    lit_actor.set_actor_location(lv, False, True)
                except Exception as exc:
                    warn("could not place the light at az %03d: %s" % (off, exc))
            cam = (ccx + CAM_DISTANCE_CM * bearing[0],
                   ccy + CAM_DISTANCE_CM * bearing[1], aim[2])
            xf = xf_at(cam, aim, FOV)
            blob = None
            why = "no capture"
            for _ in range(SETTLE_FRAMES):
                b, why = yield from capture_once(xf)
                if b is not None:
                    blob = b          # keep the LAST settled frame, discard the rest
            path = os.path.join(EVIDENCE_DIR, "faceyaw_%s_az%03d.png" % (tag, int(off)))
            if blob is None:
                fail("az %03d: capture failed (%s)" % (off, why))
                continue
            with open(path, "wb") as fh:
                fh.write(blob)
            rows.append({"az": off, "camera_world": [round(c, 1) for c in cam],
                         "png": path, "bytes": len(blob)})
            say("    az %03d  cam (%.1f, %.1f, %.1f)  -> %s  (%d B)"
                % (off, cam[0], cam[1], cam[2], os.path.basename(path), len(blob)))
        RESULT["passes"][tag] = {
            "rel_yaw": want_yaw, "face_azimuth_actor_deg": round(face_az, 3), "note": note,
            "light_cd": LIGHT_CD, "light_offset_cm": LIGHT_OFFSET_CM, "frames": rows}

    banner("F  DONE")
    for tag, want_yaw, note in passes:
        p = RESULT["passes"].get(tag) or {}
        say("  %-12s rel_yaw %+7.1f  face azimuth %+7.1f  frames %d  -- %s"
            % (tag, want_yaw, p.get("face_azimuth_actor_deg", float("nan")),
               len(p.get("frames") or []), note))
    dump()
    say("")
    say("WROTE %s  (%.1fs, %d warning(s), %d failure(s))"
        % (RESULT_JSON, RESULT["elapsed_s"], len(RESULT["warnings"]), len(RESULT["failures"])))
    return 0


def drive_all():
    """A generator, because H.drive pumps a generator from a slate post-tick callback.

    The cleanup lives in a finally so the proxy is destroyed even when run() fails partway --
    otherwise a half-finished run leaves a BP_Threat_C in L_ParkNight's editor world and the next
    lane's census counts an actor that should not be there.
    """
    try:
        yield from run()
    finally:
        for a in SPAWNED:
            try:
                H.U.EditorLevelLibrary.destroy_actor(a)
                say("destroyed proxy %s" % a.get_name())
            except Exception as exc:
                warn("could not destroy %s: %s" % (a, exc))
        dump()


try:
    H.drive(drive_all(), "face_yaw_capture")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("driver exception: %s" % traceback.format_exc())
    dump()
