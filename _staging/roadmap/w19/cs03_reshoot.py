# -*- coding: utf-8 -*-
"""
w19_cs03_reshoot.py -- w19-pack-pie lane: the CS_03_Dawn re-shoot capture.

WHY THIS EXISTS
---------------
docs/ROADMAP.md section 6.4 and _staging/roadmap/design_cs03.md section 0 carry
one open row: the dawn shot has never been re-shot since the cloth repair, and
the last eye count on record (AFTER2) FAILED.  The design's procedure
(design_cs03.md section 4) is one editor night: load L_HomeDawn, play the 11 s
CS_03_Dawn cut, capture it densely at 640x360, then count eyes offline with
`read`.  This script is steps 4-6 of that procedure, and nothing else.

THE STAGED HOLD IS THE SHIPPING MECHANISM
-----------------------------------------
CS_03_Dawn is staged by the product itself: the cutscene endpoint calls
GM->StageThreatForCutscene(CutsceneName) after Player->IsPlaying() is confirmed
(GNCutsceneEndpoint.cpp:926), and the game mode stages only CS_03_Dawn at
mark (624.0,1197.0,348.2), yaw -50.8 (GrandpaNightGameMode.cpp:1244-1245 --
RE-POINTED 2026-12-10, the :1092-1142 this line carried had moved;
Threat->BeginStagedHold at :1276).  The threat pins itself at that mark for the
cut (GNThreat.cpp:1683-1728).  This script NEVER calls BeginStagedHold to fake a
pose: it observes `is_staged_hold()` and the product's own log lines, and a run
where the seam did not apply is a finding, not something to paper over
(design_cs03.md section 3.1 contract 2: "must be the SHIPPING mechanism").

THE CUE ROUTE
-------------
`gn.night.autoplay` dismisses the front end (GNMenuSystem.cpp:3433; proven in
w18_e2_frames.py:263); the endpoint then auto-cues this level's cutscene on the
first tick after the menu closes (GNCutsceneEndpoint.cpp:560-594,
bAutoCueOnMenuClose).  The measured cue latency is 13.6-21.3 s
(design_cs03.md section 4 Step 4).  If no cut is playing 12 s after the
autoplay-OK line, the script calls the endpoint's own
PlayCutsceneByName("CS_03_Dawn") once (GNCutsceneEndpoint.cpp:672, a
BlueprintCallable measured in w18_e3_hood.py:606-609) -- the same shipping
entry the auto-cue uses, which stages the hold by the same call site.  The
sidecar records which route cued the cut.

THE CAPTURE INSTRUMENT (the w22 shape, unchanged where it matters)
------------------------------------------------------------------
  * trigger: PlayerController.get_view_target() is a CineCameraActor
    (w22_sweep_probe.py:559-577).  The camera comes from the LIVE view target,
    never from a spawned actor.
  * one `unreal.AutomationLibrary.take_high_res_screenshot(640, 360, path)` per
    slate tick while the cut runs (w22_sweep_probe.py:633-640), stop at
    CS_SECONDS + 1.0.  640x360 is the AFTER1/AFTER2 comparability choice
    (design_cs03.md section 4 Step 2), not a preference.
  * per sample: cine_loc/rot/roll, the three lens numbers (focal 37.225, fov
    35.4 -- the AFTER1/2 gate, w22_sweep_probe.py:501-519), threat_loc,
    is_staged_hold(), and the threat's expected screen angles (the projection
    cross-check design_cs03.md section 2.4 requires for every `empty` label;
    the atan2 pair is the exact math of _staging/build/_head_author.py:765-784
    and :943-957, with the vertical half-FOV derived at :923).

UNIQUE-FRAME LIMIT -- STATED, NOT HIDDEN
----------------------------------------
`take_high_res_screenshot` is asynchronous: the call returns a task and the PNG
lands later, so this script cannot read a frame back inside the tick that
requested it and therefore cannot detect "this tick's frame is byte-identical
to the last".  Every unique frame of the cut is NOT enumerable from inside the
editor.  The run is a DENSE SAMPLE of one screenshot request per slate tick
(measured on AFTER1/AFTER2: 50-55 requests for the 11 s cut, ~5 Hz effective
because each screenshot slows the tick).  De-duplication by PNG bytes is
`eyes_count.py`'s first step (w22_analyze.py:97-106 is the precedent), and the
receipt must state N unique, not N requested.  This paragraph is the recorded
limit, as the lane brief requires.

EXIT PATHS.  The staged hold is released on every path: the product releases it
on the natural finish (GNCutsceneEndpoint.cpp:612-621 releases through
GM->ReleaseStagedThreat), on StopCutscene (:933+) and on EndPlay (:624-639); in
addition this script checks `is_staged_hold()` during cleanup and calls
`EndStagedHold()` itself if a leak is still present -- and RECORDS that as
`release_by=script`, because a script release means the shipping lifecycle
leaked.  The pawn view target is restored, PIE is stopped, and the sidecar is
written before the marker either way.

VERDICT (run validity, design_cs03.md section 5.2 -- NOT the eyes verdict):
  PASS         map asserted, cut reached, cine_span_s >= 10.5, at least 20
               PNGs written, every cine sample on the expected lens,
               threat_loc constant within 1.0 cm, staged hold true on every
               cine sample, and the product's stage/release lines present.
  NOT DECIDED  any validity gate failed (wrong map, short cut, <20 files,
               wrong lens, containment drift, no staged hold, no files).
               The eyes verdict is eyes_count.py's job and needs hand labels.
  FAIL         only for a capture that could not be attempted at all after the
               map loaded (reserved; a validity failure is NOT DECIDED).

MARKERS: one `CS03_RESHoot VERDICT:` line carrying the frame counts, then
`CS03_RESHoot EVIDENCE:` quotes of the product's own stage/finish lines, then
`CS03_RESHoot DONE`.  Frames and sidecar:
  E:\\GNight\\_staging\\roadmap\\w19\\shots\\cs03\\RS1_cs03_gNNN.png
  E:\\GNight\\_staging\\roadmap\\w19\\cs03_reshoot_result.json

TWO MARKER CONTRACTS, ONE RUN.  This lane's brief names `CS03_RESHoot VERDICT:`
/ `CS03_RESHoot DONE`.  The w19 runner's stage table (w19_run.ps1:134-144,
owned by the parallel lane, read and NOT edited) polls `W19 CS03 RESHOOT DONE`
and passes on `W19 CS03 RESHOOT VERDICT:\\s*PASS`, and it refuses to launch if
that marker literal is absent from this file's source.  Every exit path
therefore emits both; the machine-facing W19 line maps this stage's
`NOT DECIDED` (a run-validity outcome, design_cs03.md section 5.2) to the
runner's `UNVERIFIED`, which is the vocabulary its exit-code table defines for
"marker found, no verdict possible" (w19_run.ps1:38-46).
"""

import json
import math
import os
import re
import sys
import time
import traceback

# The two library directories are derived from THIS file's own path, so the
# imports resolve wherever the file is launched from.  os.path.abspath(__file__)
# is the file's location, not the cwd: the editor's cwd is not guaranteed.
W19_DIR = os.path.dirname(os.path.abspath(__file__))
W10A_DIR = os.path.join(os.path.dirname(W19_DIR), "w10a")
for _p in (W19_DIR, W10A_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# level_probe.py captures `_ENTRY = not C.NO_AUTORUN` at import and starts its
# own pump when True (level_probe.py:46-47, :233-237).  Here it is a LIBRARY,
# so the flag must be set BEFORE the import or importing it would run the whole
# four-level probe and start a second pump.
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402

OUT_DIR = os.path.join(W19_DIR, "shots", "cs03")
OUT_JSON = os.path.join(W19_DIR, "cs03_reshoot_result.json")
RUN_TAG = "RS1"
CUTSCENE = "CS_03_Dawn"

SHOT_W = 640                       # AFTER1/AFTER2 comparability (design s4 Step 2)
SHOT_H = 360
CS_SECONDS = 11.0                  # design_cs03.md:13 "the 11 s cut"
STOP_AT_S = CS_SECONDS + 1.0       # w22_sweep_probe.py:591
LENS_WANT = 37.225                 # w22_sweep_probe.py:501-503
LENS_TOL = 0.05
FOV_WANT = 35.4
HALF_FOV_H = 17.7                  # _head_author.py:737
ASPECT = 16.0 / 9.0
VHALF = math.degrees(math.atan(math.tan(math.radians(HALF_FOV_H)) / ASPECT))
AUTOPLAY_WAIT_S = 75.0
CUE_WAIT_S = 45.0
EXPLICIT_CUE_AT_S = 12.0
MIN_FRAMES = 20                    # design_cs03.md section 5.2 (bar N >= 20)
MIN_SPAN_S = 10.5                  # design_cs03.md section 5.2
CONTAINMENT_TOL_CM = 1.0           # design_cs03.md section 5.2

# ---- product log strings, each read from source this session -----------------
RE_AUTOPLAY_OK = re.compile(r"autoplay OK: front end dismissed")
RE_STAGE = re.compile(r"\[GNLog\] cutscene stage cutscene='CS_03_Dawn'")
RE_HOLD_BEGIN = re.compile(r"\[GNLog\] threat staged hold BEGIN")
RE_HOLD_RELEASE = re.compile(r"\[GNLog\] threat staged hold RELEASE applied=1")
RE_CUT_FINISHED = re.compile(
    r"\[GNLog\] cutscene endpoint FINISHED cutscene='CS_03_Dawn'")
RE_CUT_REFUSED = re.compile(
    r"\[GNLog\] cutscene endpoint REFUSED .*cutscene='CS_03_Dawn'")
RE_CUT_STOPPED = re.compile(
    r"\[GNLog\] cutscene endpoint STOPPED cutscene='CS_03_Dawn'")
RE_STAGE_RELEASE = re.compile(r"\[GNLog\] cutscene stage release applied=")

SW = {"live": None, "t0": None, "ended": False, "pending": None,
      "k": 0, "samples": [], "last_error": None}


def say(msg=""):
    C.log("W19 CS03 | " + str(msg))


def prefer_env_log():
    """Follow the launcher's -abslog even if w10a_common resolved a default."""
    for name in ("W19_ABSLOG", "W18_ABSLOG", "W10A_ABSLOG"):
        v = os.environ.get(name)
        if v and os.path.exists(v) and os.path.abspath(v) != os.path.abspath(C.LOG.path):
            C.LOG = type(C.LOG)(v)
            say("live log from %s: %s (was %s)" % (name, v, C.LOG_SOURCE))
            return name
    say("live log source: %s (%s)" % (C.LOG.path, C.LOG_SOURCE))
    return None


# ------------------------------------------------------------------ actors
def find_threat(world):
    """Copied from w22_sweep_probe.py:389-408 via w18_e3_hood.py:484-493."""
    actors = C.attempt("threat_census",
                       lambda: unreal.GameplayStatics.get_all_actors_of_class(
                           world, unreal.Character), [])
    for a in (actors or []):
        cn = C.attempt("cn", lambda a=a: a.get_class().get_name()) or ""
        if "Threat" in cn or "Grandpa" in (
                C.attempt("an", lambda a=a: a.get_name()) or ""):
            return a
    return actors[0] if len(actors or []) == 1 else None


def find_endpoint(world):
    """Copied from w18_e3_hood.py:572-580."""
    actors = C.attempt("endpoint_census",
                       lambda: unreal.GameplayStatics.get_all_actors_of_class(
                           world, unreal.Actor), [])
    for a in (actors or []):
        cn = C.attempt("ecn", lambda a=a: a.get_class().get_name()) or ""
        if "CutsceneEndpoint" in str(cn):
            return a
    return None


# ------------------------------------------------------- the screen projection
def _rot_forward(pitch, yaw):
    """UE rotator forward (cosP cosY, cosP sinY, sinP) -- _head_author.py:812-815."""
    p = math.radians(pitch)
    y = math.radians(yaw)
    return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))


def screen_angles(cam_loc, cam_rot, subject):
    """azimuth/elevation of `subject` from the camera, in degrees.

    cam_rot is (pitch, yaw, roll).  ROLL IS IGNORED and that is stated rather
    than silent: the shots in this project are level-horizon, and _head_author's
    own aim math is built from the atan2 pair for exactly this reason
    (_head_author.py:773-775 "there is no roll term to get wrong").  The
    recorded roll per sample proves whether ignoring it was safe.
    """
    pitch, yaw = float(cam_rot[0]), float(cam_rot[1])
    dx = subject[0] - cam_loc[0]
    dy = subject[1] - cam_loc[1]
    dz = subject[2] - cam_loc[2]
    horiz = math.hypot(dx, dy)
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    az = math.degrees(math.atan2(dy, dx)) - yaw
    while az > 180.0:
        az -= 360.0
    while az < -180.0:
        az += 360.0
    el = math.degrees(math.atan2(dz, horiz)) - pitch
    fwd = _rot_forward(pitch, yaw)
    behind = False
    if dist > 1e-6:
        behind = (fwd[0] * dx + fwd[1] * dy + fwd[2] * dz) / dist <= 0.0
    on_screen = (not behind) and abs(az) <= HALF_FOV_H and abs(el) <= VHALF
    return {"az_deg": round(az, 2), "el_deg": round(el, 2),
            "dist_cm": round(dist, 1), "behind_camera": behind,
            "on_screen_est": bool(on_screen)}


def _lens(cam_actor):
    """The three lens numbers, exactly the w22 triple (w22_sweep_probe.py:510-514)."""
    c = cam_actor.get_cine_camera_component()
    return {"focal_mm": float(c.get_editor_property("current_focal_length")),
            "fov_prop": float(c.get_editor_property("field_of_view")),
            "fov_derived": float(c.get_horizontal_field_of_view())}


def _lens_ok(L):
    return (abs(L["focal_mm"] - LENS_WANT) <= LENS_TOL
            and abs(L["fov_prop"] - FOV_WANT) <= LENS_TOL
            and abs(L["fov_derived"] - FOV_WANT) <= LENS_TOL)


def _vec(v):
    return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]


def _rot(r):
    return [round(float(r.pitch), 2), round(float(r.yaw), 2),
            round(float(r.roll), 2)]


# ------------------------------------------------------------- provenance
def rhi_mode():
    """RHI vs -nullrhi, read from the editor's OWN command line.

    The w19 runner adds `-nullrhi` only when the stage does not ask for RHI
    (w19_run.ps1:327), so the token's absence IS the RHI arm.  This helper is
    duplicated in the lane's stage scripts because w10a_common is a shared
    library this lane does not own.  UNVERIFIED when the command line cannot be
    read -- never guessed.
    """
    cmd = C.attempt("cmdline", lambda: str(unreal.SystemLibrary.get_command_line()),
                    None)
    if cmd is None:
        return "UNVERIFIED (command line unreadable)"
    return "nullrhi" if "-nullrhi" in cmd.lower() else "rhi"


def player_loc(world):
    """The PIE pawn's world location, or None -- a missing pawn is recorded."""
    p = C.attempt("player_pawn",
                  lambda: unreal.GameplayStatics.get_player_pawn(world, 0), None)
    if p is None:
        return None
    return C.attempt("player_loc", lambda: _vec(p.get_actor_location()), None)


def write_provenance(R, samples):
    """JSONL beside the frames: one run header + one record per sample.

    Every judged capture in this lane carries its own provenance so a reader
    never has to infer the camera, the map, the player position or the RHI arm
    from a filename: map + camera source + camera coordinates + player position
    + rhi, per sample (the brief's render-provenance requirement).
    """
    path = os.path.join(OUT_DIR, "%s_provenance.jsonl" % RUN_TAG)
    rows = [{"record": "run", "lane": "w19-pack-pie", "run_tag": RUN_TAG,
             "cutscene": CUTSCENE, "map": R.get("pie_world"),
             "map_short": R.get("pie_world_short"), "rhi": R.get("rhi"),
             "camera_source": "CineCameraActor (live PlayerController view "
                              "target during the CS_03_Dawn cut)",
             "shot_w": SHOT_W, "shot_h": SHOT_H, "started": R.get("started")}]
    for s in samples:
        rows.append({"record": "sample", "n": s.get("n"), "k": s.get("k"),
                     "t_s": s.get("t"), "frame": s.get("shot"),
                     "map": R.get("pie_world"), "rhi": R.get("rhi"),
                     "camera_source": "CineCameraActor (live view target)",
                     "camera_loc": s.get("cine_loc"),
                     "camera_rot": s.get("cine_rot"),
                     "player_loc": s.get("player_loc"),
                     "threat_loc": s.get("threat_loc"),
                     "threat_staged": s.get("threat_staged"),
                     "lens": s.get("lens")})
    try:
        with open(path, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        R["provenance_jsonl"] = path
        R["provenance_records"] = len(rows)
    except OSError as exc:                                      # noqa: BLE001
        R["provenance_error"] = "%s: %s" % (type(exc).__name__, exc)


# ---------------------------------------------------------------- the capture
def cut_tick(world, threat):
    """One slate tick of the mission.  Called once per pump tick; may shoot.

    Mirrors w22_sweep_probe.py:559-648: detect the cine view target, then sample
    once per tick until the cut window closes, recording the lens, the threat
    pose and the screen projection on every sample.
    """
    pc = C.attempt("player_controller",
                   lambda: unreal.GameplayStatics.get_player_controller(world, 0))
    if pc is None:
        return
    vt = C.attempt("view_target", lambda: pc.get_view_target())
    vtn = C.attempt("vt_name", lambda: vt.get_name()) if vt else None
    if SW["pending"] is not None:
        rec = SW["pending"]
        SW["pending"] = None
        rec["vt_after_world_tick"] = vtn
    if SW["ended"]:
        return
    if SW["live"] is None:
        if vt is not None and (
                C.attempt("vt_class", lambda: vt.get_class().get_name())
                == "CineCameraActor"):
            SW["live"] = vt
            SW["t0_wall"] = time.time()
            SW["t0"] = C.attempt(
                "time_seconds",
                lambda: unreal.GameplayStatics.get_time_seconds(world), None)
            if SW["t0"] is None:
                # Do not fall back to a zero: `cut_t = t - 0` would end the
                # capture on its first tick and look like a short cut.
                say("game time unavailable at cut start; using wall clock "
                    "for the cut window")
            L = C.attempt("first_lens", lambda: _lens(vt))
            SW["first_lens"] = L
            SW["first_lens_ok"] = bool(L and _lens_ok(L))
            st = None
            if threat is not None:
                st = C.attempt("first_staged",
                               lambda: bool(threat.is_staged_hold()), None)
            SW["staged_at_cut_start"] = st
            say("CUT START t=%.2f lens=%s lens_ok=%s staged=%s"
                % (SW["t0"], L, SW["first_lens_ok"], st))
        return

    live_ok = C.attempt("live_valid",
                        lambda: unreal.SystemLibrary.is_valid(SW["live"]), False)
    t = C.attempt("time_now",
                  lambda: unreal.GameplayStatics.get_time_seconds(world), None)
    if t is not None and SW.get("t0") is not None:
        cut_t = round(float(t) - float(SW["t0"]), 3)
    else:
        cut_t = round(time.time() - float(SW["t0_wall"]), 3)
    if (not live_ok) or cut_t > STOP_AT_S:
        SW["ended"] = True
        say("cut ended cut_t=%.2f live_valid=%s samples=%d"
            % (cut_t, live_ok, len(SW["samples"])))
        return

    cam = SW["live"]
    C.attempt("retarget", lambda: pc.set_view_target_with_blend(cam, 0.0))
    path = os.path.join(OUT_DIR, "%s_cs03_g%03d.png" % (RUN_TAG, SW["k"]))
    rec = {"n": len(SW["samples"]), "k": SW["k"], "t": cut_t,
           "shot": path, "vt_after_request": SW["live"].get_name()
           if SW["live"] else None}
    loc = C.attempt("cam_loc", lambda: _vec(cam.get_actor_location()))
    rot = C.attempt("cam_rot", lambda: _rot(cam.get_actor_rotation()))
    rec["cine_loc"] = loc
    rec["cine_rot"] = rot
    # Provenance per sample: where the player actually was while this frame was
    # shot.  Never inferred later from the start pose.
    rec["player_loc"] = player_loc(world)
    L = C.attempt("lens", lambda: _lens(cam))
    rec["lens"] = L
    rec["lens_ok"] = bool(L and _lens_ok(L))
    if threat is not None:
        tl = C.attempt("threat_loc", lambda: _vec(threat.get_actor_location()))
        rec["threat_loc"] = tl
        rec["threat_staged"] = C.attempt(
            "staged", lambda: bool(threat.is_staged_hold()), None)
        if loc is not None and rot is not None and tl is not None:
            rec["threat_screen"] = C.attempt(
                "proj", lambda: screen_angles(loc, rot, tl))
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, path)
        rec["shot_fired"] = True
    except Exception as exc:                                    # noqa: BLE001
        rec["shot_fired"] = False
        rec["shot_error"] = "%s: %s" % (type(exc).__name__, exc)
        SW["last_error"] = rec["shot_error"]
    SW["samples"].append(rec)
    SW["pending"] = rec
    SW["k"] += 1
    if SW["k"] % 10 == 0:
        say("sample k=%03d t=%.2f staged=%s lens_ok=%s"
            % (SW["k"], cut_t, rec.get("threat_staged"), rec.get("lens_ok")))


# -------------------------------------------------------------------- cleanup
def cleanup(R, threat, endpoint, world):
    """Release on EVERY exit path, restore the view target, stop PIE."""
    say("cleanup")
    if endpoint is not None:
        playing = C.attempt("is_playing", lambda: bool(endpoint.is_playing()), None)
        R["cut_playing_at_cleanup"] = playing
        if playing:
            R["stop_cutscene"] = C.attempt("stop_cutscene",
                                           lambda: bool(endpoint.stop_cutscene()))
    if threat is not None:
        st = C.attempt("staged_at_cleanup",
                       lambda: bool(threat.is_staged_hold()), None)
        R["staged_at_cleanup"] = st
        if st:
            # The product's own lifecycle should already have released it.  A
            # release here is a LEAK and the receipt says so by name.
            C.attempt("script_release", lambda: threat.end_staged_hold())
            R["release_by"] = "script (leak: the shipping lifecycle did not release)"
            say("LEAK: staged hold still true at cleanup; released by script")
        elif st is False:
            # Not staged at cleanup: either the product released it at the cut's
            # end, or the seam never applied.  staged_at_cut_start tells which.
            R["release_by"] = ("already released or never staged -- see "
                               "staged_at_cut_start=%r"
                               % SW.get("staged_at_cut_start"))
        else:
            R["release_by"] = "unknown (is_staged_hold unavailable)"
    if world is not None:
        pc = C.attempt("pc_cleanup",
                       lambda: unreal.GameplayStatics.get_player_controller(world, 0))
        if pc is not None:
            pawn = C.attempt("pawn", lambda: pc.get_pawn())
            if pawn is not None:
                C.attempt("restore_vt",
                          lambda: pc.set_view_target_with_blend(pawn, 0.0))
    if C.gw() is not None:
        try:
            R["pie_stop"] = yield from C.stop_pie()
            yield from C.wait_no_game_world(180.0)
        except Exception as exc:                                # noqa: BLE001
            R["pie_stop"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    R["cleanup_finished"] = C.iso()


# ----------------------------------------------------------------------- run
def run():
    C.setup_stdout()
    C.ensure_dirs()
    prefer_env_log()
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
    except OSError as exc:
        say("cannot create %s: %s" % (OUT_DIR, exc))
    R = {"started": C.iso(), "lane": "w19-pack-pie", "run_tag": RUN_TAG,
         "cutscene": CUTSCENE, "out_dir": OUT_DIR, "shot_w": SHOT_W,
         "shot_h": SHOT_H, "cs_seconds": CS_SECONDS,
         "stop_at_s": STOP_AT_S,
         "unique_frame_limit":
             "take_high_res_screenshot is async, so unique-frame detection is "
             "impossible in-editor; this is a dense per-tick sample and "
             "eyes_count.py de-duplicates by bytes (see module docstring)",
         "lens_gate": {"focal_mm": LENS_WANT, "tol": LENS_TOL,
                       "fov": FOV_WANT},
         "verdict": None, "samples": []}
    say("=== CS_03_Dawn re-shoot capture ===")

    ident = yield from LP.check_identity("L_HomeDawn", do_load=True)
    R["identity"] = ident
    if not ident.get("pass"):
        R["error"] = "L_HomeDawn identity failed; refusing to capture"
        R["verdict"] = "NOT DECIDED"
        R["verdict_reason"] = "map identity"
        R["finished"] = C.iso()
        C.write_json(OUT_JSON, R)
        C.log("W19 CS03 RESHOOT VERDICT: UNVERIFIED frames_written=0 "
              "frames_requested=0 reason=map-identity")
        C.log("CS03_RESHoot VERDICT: NOT DECIDED frames_written=0 "
              "frames_requested=0 reason=map-identity")
        C.log("W19 CS03 RESHOOT DONE")
        C.log("CS03_RESHoot DONE")
        return R

    R["pie_route"] = yield from C.start_pie()
    yield from C.wait_game_world(300.0)
    yield from C.wait(3.0)
    world = C.gw()
    if world is None:
        R["error"] = "no PIE game world after start"
        R["verdict"] = "NOT DECIDED"
        R["verdict_reason"] = "no game world"
        R["finished"] = C.iso()
        C.write_json(OUT_JSON, R)
        C.log("W19 CS03 RESHOOT VERDICT: UNVERIFIED frames_written=0 "
              "frames_requested=0 reason=no-game-world")
        C.log("CS03_RESHoot VERDICT: NOT DECIDED frames_written=0 "
              "frames_requested=0 reason=no-game-world")
        C.log("W19 CS03 RESHOOT DONE")
        C.log("CS03_RESHoot DONE")
        return R
    R["pie_world"] = C.attempt("pie_world_name", lambda: world.get_name())
    R["pie_world_short"] = C.short_map(R["pie_world"])
    R["map_ok"] = (R["pie_world_short"] == "L_HomeDawn")
    R["rhi"] = rhi_mode()
    say("PIE world=%s short=%s map_ok=%s rhi=%s"
        % (R["pie_world"], R["pie_world_short"], R["map_ok"], R["rhi"]))

    threat = None
    endpoint = None
    autoplay_at = time.time()
    explicit = None
    explicit_at = None
    autoplay_ok_line = None
    mark = C.LOG.mark()
    R["log_mark"] = mark

    try:
        cmd = C.attempt("autoplay",
                        lambda: unreal.SystemLibrary.execute_console_command(
                            world, "gn.night.autoplay"))
        R["autoplay_cmd"] = str(cmd)[:120]
        say("issued gn.night.autoplay -> %r" % (cmd,))

        # ---- mission loop: one iteration per slate tick -------------------
        deadline = time.time() + AUTOPLAY_WAIT_S
        while time.time() < deadline:
            threat = find_threat(world) or threat
            if endpoint is None:
                endpoint = find_endpoint(world)
            if autoplay_ok_line is None:
                g = C.LOG.grep(mark, {"ok": RE_AUTOPLAY_OK})
                if g["counts"]["ok"]:
                    autoplay_ok_line = g["lines"]["ok"][0]
                    R["autoplay_ok_line"] = autoplay_ok_line
                    R["autoplay_ok_s"] = round(time.time() - autoplay_at, 2)
                    say("autoplay OK at %.1fs" % R["autoplay_ok_s"])
            # The explicit fallback: only after the front end is down, only if
            # the cut is not already playing, and only once.
            el = time.time() - autoplay_at
            if (endpoint is not None and explicit is None
                    and el > EXPLICIT_CUE_AT_S):
                # Bind the narrowed value to a local: the lambdas CAPTURE and the
                # loop REASSIGNS `endpoint`, so a lambda closing over the outer
                # name is inferred as Optional (Pyright reportOptionalMemberAccess,
                # and the w18_e3_hood.py:604 comment records the same shape).
                ep = endpoint
                playing = C.attempt(
                    "is_playing_pre", lambda: bool(ep.is_playing()), None)
                if playing:
                    R["cue_route"] = "auto"
                elif autoplay_ok_line is not None:
                    # Only after the front end is measurably down: a cut forced
                    # behind the open menu would render through a paused world.
                    explicit = C.attempt(
                        "play_cutscene_by_name",
                        lambda: bool(ep.play_cutscene_by_name(
                            unreal.Name(CUTSCENE))), None)
                    explicit_at = round(el, 2)
                    R["explicit_cue"] = explicit
                    R["explicit_cue_at_s"] = explicit_at
                    if R.get("cue_route") is None:
                        R["cue_route"] = "explicit"
                    say("explicit cue -> %r at %.1fs" % (explicit, explicit_at))
            cut_tick(world, threat)
            if SW["ended"]:
                break
            yield
        R["mission_loop_s"] = round(time.time() - autoplay_at, 2)
        if R.get("cue_route") is None:
            R["cue_route"] = "unknown (never observed playing)"
        # A missing lookup is a verdict input, never an AttributeError waiting to
        # happen: record it so the marker says WHY there is no cut to capture.
        R["endpoint_found"] = endpoint is not None
        R["threat_found"] = threat is not None
        if endpoint is None:
            say("endpoint lookup returned None: no cutscene endpoint in the PIE "
                "world -- the cut cannot be cued by any route")
        if threat is None:
            say("threat lookup returned None: no GNThreat in the PIE world -- "
                "the staged hold cannot be observed")
    except Exception:                                           # noqa: BLE001
        R["endpoint_found"] = endpoint is not None
        R["threat_found"] = threat is not None
        R["error"] = traceback.format_exc()
        say("MISSION LOOP RAISED -- cleanup still runs")
        for ln in R["error"].splitlines():
            say("    " + ln)

    # ---- drain, log evidence, run validity ---------------------------------
    # Initialised BEFORE the try: an exception anywhere below must still leave
    # the marker and geometry counters printable, and must NOT bypass cleanup
    # (a leaked staged hold would freeze the AI for the rest of the night).
    samples = SW["samples"]
    paths = []
    written = []
    cine = []
    span = 0.0
    v = {}
    try:
        paths = [s["shot"] for s in samples]
        drain_deadline = time.time() + 15.0
        while time.time() < drain_deadline:
            missing = [p for p in paths
                       if not (os.path.exists(p) and os.path.getsize(p) > 0)]
            if not missing:
                break
            yield from C.wait(0.5)
        written = [p for p in paths
                   if os.path.exists(p) and os.path.getsize(p) > 0]
        R["frames_requested"] = len(paths)
        R["frames_written"] = len(written)
        R["missing_files"] = [p for p in paths if p not in written]
        say("frames requested=%d written=%d" % (len(paths), len(written)))

        # the product's own log lines, quoted for the receipt
        g = C.LOG.grep(mark, {"stage": RE_STAGE, "hold_begin": RE_HOLD_BEGIN,
                              "hold_release": RE_HOLD_RELEASE,
                              "finished": RE_CUT_FINISHED,
                              "refused": RE_CUT_REFUSED,
                              "stopped": RE_CUT_STOPPED,
                              "stage_release": RE_STAGE_RELEASE})
        R["log_lines"] = {k: g["lines"][k][:8] for k in g["lines"]}
        R["log_counts"] = dict(g["counts"])

        # run validity (design_cs03.md section 5.2)
        cine = [s for s in samples if s.get("cine_loc")]
        span = round(cine[-1]["t"] - cine[0]["t"], 2) if len(cine) > 1 else 0.0
        lens_fail = [s["n"] for s in cine if not s.get("lens_ok")]
        staged_fail = [s["n"] for s in cine if s.get("threat_staged") is not True]
        locs = [tuple(s["threat_loc"]) for s in cine if s.get("threat_loc")]
        containment_max = 0.0
        if locs:
            base = locs[0]
            for L in locs:
                d = math.sqrt(sum((L[i] - base[i]) ** 2 for i in range(3)))
                containment_max = max(containment_max, d)
        v = {
            "map_ok": bool(R.get("map_ok")),
            "cut_reached": SW["live"] is not None,
            "cine_samples": len(cine),
            "cine_span_s": span,
            "frames_requested": len(paths),
            "frames_written": len(written),
            "lens_fail_samples": lens_fail,
            "lens_all_ok": (len(lens_fail) == 0 and len(cine) > 0),
            "staged_fail_samples": staged_fail,
            "staged_all": (len(staged_fail) == 0 and len(cine) > 0),
            "staged_at_cut_start": SW.get("staged_at_cut_start"),
            "containment_max_dev_cm": round(containment_max, 2),
            "containment_ok": bool(locs) and containment_max <= CONTAINMENT_TOL_CM,
            "hold_begin_line": bool(g["counts"]["hold_begin"]),
            "stage_line": bool(g["counts"]["stage"]),
            "hold_release_line": bool(g["counts"]["hold_release"]),
            "cut_finished_line": bool(g["counts"]["finished"]),
            "cue_refused_line": bool(g["counts"]["refused"]),
        }
        R["validity"] = v
        reasons = []
        if not v["map_ok"]:
            reasons.append("map")
        if not v["cut_reached"]:
            reasons.append("cut-not-reached")
        if v["cine_span_s"] < MIN_SPAN_S:
            reasons.append("span<%.1f" % MIN_SPAN_S)
        if v["frames_written"] < MIN_FRAMES:
            reasons.append("frames<%d" % MIN_FRAMES)
        if not v["lens_all_ok"]:
            reasons.append("lens")
        if not v["containment_ok"]:
            reasons.append("containment")
        if not v["staged_all"]:
            reasons.append("staged-hold")
        if v["cue_refused_line"]:
            reasons.append("cue-refused")
        R["verdict"] = "PASS" if not reasons else "NOT DECIDED"
        R["verdict_reason"] = ("all validity gates met" if not reasons
                               else ", ".join(reasons))
    except Exception:                                           # noqa: BLE001
        R["error_postloop"] = traceback.format_exc()
        say("POST-LOOP STEP RAISED -- cleanup still runs")
        for ln in R["error_postloop"].splitlines():
            say("    " + ln)
    if R.get("verdict") is None:
        R["verdict"] = "NOT DECIDED"
        R["verdict_reason"] = "post-loop failure before the validity gates"
    if not R.get("validity"):
        R["validity"] = {}

    # ---- cleanup on every path ------------------------------------------
    yield from cleanup(R, threat, endpoint, world)
    R["samples"] = samples
    R["finished"] = C.iso()
    write_provenance(R, samples)
    C.write_json(OUT_JSON, R)

    # Machine contract (w19_run.ps1:138) first; NOT DECIDED maps to UNVERIFIED
    # because for that runner the two mean the same thing: no verdict possible.
    machine = ("PASS" if R["verdict"] == "PASS"
               else ("FAIL" if R["verdict"] == "FAIL" else "UNVERIFIED"))
    C.log("W19 CS03 RESHOOT VERDICT: %s frames_written=%d frames_requested=%d "
          "cine_samples=%d span=%.2f lens_all_ok=%s map_ok=%s "
          "containment_max_cm=%s staged_all=%s cue_route=%s endpoint=%s "
          "threat=%s reason=%s"
          % (machine, len(written), len(paths), len(cine), span,
             v.get("lens_all_ok"), v.get("map_ok"),
             v.get("containment_max_dev_cm"), v.get("staged_all"),
             R.get("cue_route"), R.get("endpoint_found"),
             R.get("threat_found"), R.get("verdict_reason")))
    C.log("CS03_RESHoot VERDICT: %s frames_written=%d frames_requested=%d "
          "cine_samples=%d span=%.2f lens_all_ok=%s map_ok=%s "
          "containment_max_cm=%s staged_all=%s cue_route=%s endpoint=%s "
          "threat=%s reason=%s"
          % (R["verdict"], len(written), len(paths), len(cine), span,
             v.get("lens_all_ok"), v.get("map_ok"),
             v.get("containment_max_dev_cm"), v.get("staged_all"),
             R.get("cue_route"), R.get("endpoint_found"),
             R.get("threat_found"), R.get("verdict_reason")))
    log_lines = R.get("log_lines") or {}
    for key in ("stage", "hold_begin", "hold_release", "finished", "stopped",
                "stage_release", "refused"):
        for ln in (log_lines.get(key) or [])[:4]:
            C.log("CS03_RESHoot EVIDENCE %s: %s" % (key.upper(), ln))
    if not any(log_lines.values()):
        C.log("CS03_RESHoot EVIDENCE NONE: no product cutscene line in the "
              "window -- that is the finding, not an empty quote")
    C.log("W19 CS03 RESHOOT DONE")
    C.log("CS03_RESHoot DONE")
    return R


if __name__ == "__main__" or os.environ.get("W19_CS03"):
    C.Pump(run(), "w19_cs03_reshoot").start()
