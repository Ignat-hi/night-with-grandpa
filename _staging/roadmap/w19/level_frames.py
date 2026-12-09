# -*- coding: utf-8 -*-
"""
w19_level_frames.py -- w19-pack-pie lane: GAP-B, per-level migration-warning
triage + ONE native-Read frame per level, and the two live Rotator-state dumps.

WHY THIS EXISTS (GAP-B)
-----------------------
`_staging/roadmap/mining_pi_2026-12-09.md` section 4, rank 2 names the open
obligation and its source: the UE 5.9 commandlet saved 673/673 project packages,
but "the EDITOR pass is still open ... open each level in the 5.9 editor, review
any migration warnings the log did not surface, and look at the frames"
(quoting `Research/handover_2026-11-26.md:440-446`, `:520-521`).  Done halves:
the w10a A1 lane loaded all four maps 3-way and the A4 lane rendered the UI --
NO level frames and NO per-level warning triage exist.

This stage closes that, one map per bounded editor process (the w18 pattern):

  1. LOAD the map explicitly and assert it THREE ways (level_probe.check_identity,
     the same instrument w10a used; EditorStartupMap is the park, so a script
     that does not load says "park" about every map -- AGENTS.md section 3 trap 7).
  2. COUNT and CLASSIFY every `LogLevel:` / `LogProperty:` line in the load
     window, or record 0 WITH A PROVEN INSTRUMENT (AGENTS.md section 2.4: never
     report a zero without proving the instrument; the `LogPython:` count is the
     positive control -- this script's own log lines must be in the same window).
     Both load-line patterns are recorded: `Cmd: MAP LOAD FILE=...` is the line
     the engine actually writes (measured 2026-12-10 in
     `_staging/testrun_w18merged_rhi.log.copy`: `[2026.12.09-11.55.12:288][  0]Cmd:
     MAP LOAD FILE="../../../../../GNight/Content/GrandpaNight/Maps/L_ParkNight.umap"
     TEMPLATE=0 ...`), and it does NOT match level_probe.py:154's
     `(Loading map|Bringing World|LoadMap|LogWorld)` regex -- both counts are
     reported so the difference is visible, never inferred.
  3. CAPTURE one frame FROM THE AUTHORED PlayerStart: move the editor viewport to
     the chosen start (its yaw, camera at PlayerStart z + 140 cm -- the player eye
     height measured in GAP_PROPS.md section 1: capsule 82 + camera offset 58,
     GNCharacter.cpp:23/:27), request SETTLE_REQUESTS `take_high_res_screenshot`
     frames so exposure advances (a single frame is unmeasurable, see
     Research/CAPTURE_EXPOSURE_ARTIFACT.md), and copy the LAST one.  The engine
     writes screenshots into FPaths::ScreenShotDir(), not the requested path
     (art_pass_park.py:943-950 and verify_loop.py:140-143), so the file is FOUND
     by prefix where the engine put it and then copied to OUT_DIR.
  4. PROVENANCE JSONL beside the frame: map, camera source + coordinates, player
     position (none -- no PIE in this stage; the PlayerStart is the authored
     stand-in), and the RHI arm read from the editor's own command line
     (w19_run.ps1:327 adds `-nullrhi` only when the stage does not ask for RHI).

THE TWO ROTATOR DUMPS (read-only; no actor is edited)
-----------------------------------------------------
  a. L_HomeDawn -- BP_Threat_C_0's live rotation vs the INTENDED facing.
     The product's one authored facing for this actor is the CS_03 staged hold:
     mark (624.0, 1197.0, 348.2), yaw -50.8 (GrandpaNightGameMode.cpp:1244-1245,
     re-read 2026-12-10; the :1092-1142 some receipts cite has MOVED).  The
     comment at :1242-1243 spells the intent out: -50.8 is atan2(-1137, 926),
     "the bearing from the mark to the shipped lens at (1550, 60, 415) ... so he
     faces the camera."
     PREMISE CORRECTION, recorded rather than papered over: `_staging/w6_home_fix.py`
     authors NO facing -- :108 re-applies `rot0` verbatim.  A secondary reference
     is DERIVED from that file's own constants (:45-47: anchor (624,1197),
     pawn (700,400)): the yaw that faces the pawn is atan2(400-1197, 700-624).
     VERDICT RULE, declared before the run: `mis_rotated = yes` iff the live yaw
     differs from the staged -50.8 by more than STAGE_YAW_TOL_DEG (10 deg).
  b. L_FactoryNight -- every actor the factory art pass generated.  The brief
     named `ingest_gap_props.py`'s PLACEMENTS; MEASURED THIS SESSION: that file's
     table is the PARK foliage plan (`PLAN = _staging/foliage/park_plan.json`,
     ingest_gap_props.py:170/173; it spawns into `/Game/Art/Park/Foliage`,
     :1236-1256), not the factory.  The FACTORY's own placement surface is
     `art_pass_factory_v2.py`: :1476 builds `(0.0, 0.0, yaw)` and :1397/:1402
     pass it POSITIONALLY into `unreal.Rotator`, whose positional order is
     (roll, pitch, yaw) -- so the tuple is correct and every generated actor's
     pitch must be 0.  BOTH scans are implemented and each runs on the map where
     its data lives: L_FactoryNight scans every `AAA_` actor
     (art_pass_factory_v2.py:148 LABEL_PRE), L_ParkNight scans the 49
     `park_plan.json` placement labels (intent pure yaw, built by
     ingest_gap_props.py:1245 as `unreal.Rotator(roll=0.0, pitch=0.0, yaw=...)`).
     Reported: count, names, live pitch/yaw/roll.  A non-zero pitch is a FINDING
     line, not a stage failure -- the stage's job is to measure.

NO SAVE, EVER.  Nothing in this file calls a save API.  The viewport camera move
does not dirty a level.  The maps on disk are not touched.

VERDICT (a claim about the INSTRUMENTS, not about the level's beauty)
  PASS         map identity 3/3; the frame was written (> 2000 B); the warning
               triage window contains at least one `LogPython:` line (the
               positive control, so a 0 warning count is a measurement); the
               map-specific rotator scan completed.  Non-zero warning counts and
               mis-rotated actors are REPORTED as FINDINGS, not gated.
  FAIL         identity, frame, instrument control, or preflight failed.
  UNVERIFIED   reserved for a run that could not reach the map at all.

OUTPUT
  E:\\GNight\\_staging\\roadmap\\w19\\level_frames\\<RUN_TAG>_<map>_playerstart.png
  E:\\GNight\\_staging\\roadmap\\w19\\level_frames\\<map>_provenance.jsonl
  E:\\GNight\\_staging\\roadmap\\w19\\level_frames\\level_frames_<map>.json

MARKERS.  Machine contract, matching the w19 runner's stage shape
(w19_run.ps1:106-160): `W19 LEVEL_FRAMES VERDICT: PASS|FAIL|UNVERIFIED ...` then
`W19 LEVEL_FRAMES DONE`.  The lane-style duplicates (`LEVEL_FRAMES VERDICT:` /
`LEVEL_FRAMES DONE`) follow.  The runner's stage table needs one row for this
script (see `stage_notes_pie.md` section 6); the map is chosen by `W19_LEVEL`
(default L_ParkNight), so ONE row is run four times with `-Env`.

RUN SHAPE.  `-ExecCmds="py <this file>"`, RHI on, MCP OFF -- this stage moves the
editor viewport with `set_level_viewport_camera_info`, which OWNS the camera and
will fight an MCP capture (`_staging/gnq/quarantine/cmd_005.py:6`).  One map per
process; the pump keeps the editor alive and the runner kills it after DONE.
"""

import json
import math
import os
import re
import sys
import time
import traceback

# The two library directories are derived from THIS file's own path.
W19_DIR = os.path.dirname(os.path.abspath(__file__))
W10A_DIR = os.path.join(os.path.dirname(W19_DIR), "w10a")
for _p in (W19_DIR, W10A_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# level_probe.py captures `_ENTRY = not C.NO_AUTORUN` at import and starts its
# own pump when True (level_probe.py:46-47, :233-237).  It is a LIBRARY here.
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402

LEVEL = (os.environ.get("W19_LEVEL") or "L_ParkNight").strip()
RUN_TAG = (os.environ.get("W19_RUN_TAG") or "LF1").strip() or "LF1"

OUT_DIR = os.path.join(W19_DIR, "level_frames")
OUT_JSON = os.path.join(OUT_DIR, "level_frames_%s.json" % LEVEL)
PROV_JSONL = os.path.join(OUT_DIR, "%s_provenance.jsonl" % LEVEL)

SHOT_W = 1280
SHOT_H = 720
EYE_CM = 140.0             # player eye: capsule half 82 + camera offset 58
SETTLE_REQUESTS = 6        # exposure must advance before the last frame is kept
SETTLE_SPACING_S = 0.4
FRAME_WAIT_S = 25.0
SCREENSHOT_DIR = r"E:\GNight\Saved\Screenshots"
PLAN_JSON = r"E:\GNight\_staging\foliage\park_plan.json"

FACTORY_LABEL_PRE = "AAA_"          # art_pass_factory_v2.py:148
PITCH_TOL_DEG = 0.5
STAGE_YAW_TOL_DEG = 10.0            # declared before the run, see the docstring
STAGE_MARK = (624.0, 1197.0, 348.2)
STAGE_YAW = -50.8                   # GrandpaNightGameMode.cpp:1244-1245
W6_ANCHOR = (624.0, 1197.0)         # _staging/w6_home_fix.py:45
W6_PAWN = (700.0, 400.0)            # _staging/w6_home_fix.py:47


def say(msg):
    C.log(msg)


def angle_delta(a, b):
    """Signed smallest difference a-b in degrees, in [-180, 180]."""
    d = (float(a) - float(b)) % 360.0
    if d > 180.0:
        d -= 360.0
    return d


def _vec(v):
    return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]


def _rot(r):
    return {"roll": round(float(r.roll), 2), "pitch": round(float(r.pitch), 2),
            "yaw": round(float(r.yaw), 2)}


def rhi_mode():
    """RHI vs -nullrhi from the editor's own command line (w19_run.ps1:327)."""
    cmd = C.attempt("cmdline",
                    lambda: str(unreal.SystemLibrary.get_command_line()), None)
    if cmd is None:
        return "UNVERIFIED (command line unreadable)"
    return "nullrhi" if "-nullrhi" in cmd.lower() else "rhi"


# ------------------------------------------------------------------ preflight
def preflight():
    checks = {}
    checks["level_known"] = LEVEL in C.MAP_PATHS
    checks["level"] = LEVEL
    al = getattr(unreal, "AutomationLibrary", None)
    checks["take_high_res_screenshot"] = bool(
        al is not None and hasattr(al, "take_high_res_screenshot"))
    ell = getattr(unreal, "EditorLevelLibrary", None)
    checks["EditorLevelLibrary.set_level_viewport_camera_info"] = bool(
        ell is not None and hasattr(ell, "set_level_viewport_camera_info"))
    les = C.attempt("les", lambda: C.les(), None)
    checks["LevelEditorSubsystem.set_level_viewport_camera_info"] = bool(
        les is not None and hasattr(les, "set_level_viewport_camera_info"))
    checks["screenshot_dir_exists"] = os.path.isdir(SCREENSHOT_DIR)
    checks["screenshot_dir"] = SCREENSHOT_DIR
    checks["out_dir_ready"] = os.path.isdir(OUT_DIR)
    checks["ok"] = bool(
        checks["level_known"] and checks["take_high_res_screenshot"]
        and (checks["EditorLevelLibrary.set_level_viewport_camera_info"]
             or checks["LevelEditorSubsystem.set_level_viewport_camera_info"])
        and checks["screenshot_dir_exists"] and checks["out_dir_ready"])
    return checks


# --------------------------------------------------------------- PlayerStart
def find_playerstarts():
    """Every PlayerStart in the editor world, by ACTOR name (never by label)."""
    sub = C.attempt("actor_sub",
                    lambda: unreal.get_editor_subsystem(unreal.EditorActorSubsystem),
                    None)
    acts = C.attempt("census", lambda: sub.get_all_level_actors(), []) if sub else []
    out = []
    for a in (acts or []):
        cn = C.attempt("class", lambda a=a: a.get_class().get_name(), "") or ""
        if cn != "PlayerStart":
            continue
        nm = C.attempt("name", lambda a=a: a.get_name(), "") or ""
        lab = C.attempt("label", lambda a=a: a.get_actor_label(), "") or ""
        loc = C.attempt("loc", lambda a=a: a.get_actor_location())
        rot = C.attempt("rot", lambda a=a: a.get_actor_rotation())
        if loc is None or rot is None:
            continue
        out.append({"name": str(nm), "label": str(lab), "loc": _vec(loc),
                    "rot": _rot(rot)})
    out.sort(key=lambda r: r["name"])
    return out, len(acts or [])


def choose_start(starts):
    """PlayerStart_0 if present (the naming the GameMode logs), else first by name."""
    for s in starts:
        if s["name"] == "PlayerStart_0":
            return s, "exact actor name PlayerStart_0"
    if starts:
        return starts[0], "first by actor name (no PlayerStart_0 in this map)"
    return None, "none"


# ------------------------------------------------------------ frame capture
def _png_candidates(prefix, after):
    """PNGs under SCREENSHOT_DIR matching `prefix`, mtime >= after, size > 2000."""
    found = []
    if not os.path.isdir(SCREENSHOT_DIR):
        return found
    for base, _dirs, files in os.walk(SCREENSHOT_DIR):
        for fn in files:
            if not fn.lower().endswith(".png") or not fn.startswith(prefix):
                continue
            p = os.path.join(base, fn)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime >= after and st.st_size > 2000:
                found.append((st.st_mtime, st.st_size, p))
    found.sort()
    return found


def capture_frame(short, ps):
    """Generator.  Move the viewport to the PlayerStart and keep the last frame."""
    loc, yaw = ps["loc"], ps["rot"]["yaw"]
    cam_loc = (loc[0], loc[1], loc[2] + EYE_CM)
    v = unreal.Vector(cam_loc[0], cam_loc[1], cam_loc[2])
    # Level horizon: roll 0, pitch 0, the START's own yaw.  The authored pitch is
    # recorded separately because set_level_viewport_camera_info's pitch
    # convention is inverted ("-60 looks UP", art_pass_park.py:1010-1017) and a
    # player standing at the start looks level anyway.
    r = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    route = None
    errors = []
    ell = getattr(unreal, "EditorLevelLibrary", None)
    if ell is not None and hasattr(ell, "set_level_viewport_camera_info"):
        try:
            ell.set_level_viewport_camera_info(v, r)
            route = "EditorLevelLibrary.set_level_viewport_camera_info"
        except Exception as exc:                                # noqa: BLE001
            errors.append("%s: %s" % (type(exc).__name__, str(exc)[:200]))
    if route is None:
        les = C.attempt("les", lambda: C.les(), None)
        if les is not None and hasattr(les, "set_level_viewport_camera_info"):
            try:
                les.set_level_viewport_camera_info(v, r)
                route = "LevelEditorSubsystem.set_level_viewport_camera_info"
            except Exception as exc:                            # noqa: BLE001
                errors.append("%s: %s" % (type(exc).__name__, str(exc)[:200]))
    if route is None:
        return {"ok": False, "why": "no working viewport-camera route",
                "errors": errors}

    prefix = "%s_%s" % (RUN_TAG, short)
    t0 = time.time()
    fired = 0
    for i in range(SETTLE_REQUESTS):
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(
                SHOT_W, SHOT_H, "%s_f%d" % (prefix, i))
            fired += 1
        except Exception as exc:                                # noqa: BLE001
            errors.append("shot %d: %s: %s" % (i, type(exc).__name__,
                                               str(exc)[:200]))
        yield from C.wait(SETTLE_SPACING_S)

    deadline = time.time() + FRAME_WAIT_S
    last = None
    stable = 0
    while time.time() < deadline:
        cand = _png_candidates(prefix, t0 - 2.0)
        if cand:
            newest = cand[-1]
            if last is not None and newest[1] == last[1] and newest[2] == last[2]:
                stable += 1
            else:
                stable = 0
            last = newest
            if stable >= 2:
                break
        yield from C.wait(0.5)

    if last is None:
        return {"ok": False, "why": "no PNG appeared under %s with prefix %r"
                % (SCREENSHOT_DIR, prefix), "requests_fired": fired,
                "errors": errors}
    dst = os.path.join(OUT_DIR, "%s_%s_playerstart.png" % (RUN_TAG, short))
    try:
        with open(last[2], "rb") as src, open(dst, "wb") as out:
            out.write(src.read())
        size = os.path.getsize(dst)
    except OSError as exc:                                      # noqa: BLE001
        return {"ok": False, "why": "copy failed: %s" % exc,
                "source_path": last[2], "requests_fired": fired}
    return {"ok": True, "path": dst, "source_path": last[2], "bytes": size,
            "requests_fired": fired,
            "pngs_seen": len(_png_candidates(prefix, t0 - 2.0)),
            "camera_source": route, "camera_loc": [round(x, 1) for x in cam_loc],
            "camera_rot": {"roll": 0.0, "pitch": 0.0, "yaw": round(yaw, 2)},
            "playerstart": ps["name"], "playerstart_loc": loc,
            "playerstart_authored_pitch": ps["rot"]["pitch"],
            "player_loc": None,
            "player_note": "no PIE in this stage -- the authored PlayerStart is "
                           "the stand-in for the player position",
            "errors": errors}


# ------------------------------------------------------- migration triage
RE_TRIAGE = {
    "loglevel": re.compile(r"LogLevel:"),
    "logproperty": re.compile(r"LogProperty:"),
    "warning": re.compile(r"Warning:"),
    "error": re.compile(r"Error:"),
    "logpython": re.compile(r"LogPython:"),
}
RE_LOAD_CORRECTED = r"Cmd: MAP LOAD FILE=.*%s"
RE_LOAD_LEVEL_PROBE = r"(Loading map|Bringing World|LoadMap|LogWorld).*%s"


def _window(mark, cap_bytes=6 * 1024 * 1024):
    txt, end, skipped = C.LOG.read_from(mark, cap_bytes)
    return txt.splitlines(), {"end_offset": int(end),
                              "skipped_bytes": int(skipped)}


def triage(short, marks):
    """Count and classify the migration-warning categories per window."""
    out = {}
    load_new = re.compile(RE_LOAD_CORRECTED % re.escape(short))
    load_old = re.compile(RE_LOAD_LEVEL_PROBE % re.escape(short))
    for name, mark in marks.items():
        lines, meta = _window(mark)
        rec = {"mark": int(mark), "window": name,
               "skipped_bytes": meta["skipped_bytes"],
               "counts": {}, "severity": {"Warning": 0, "Error": 0,
                                          "Display": 0, "other": 0},
               "lines": {}}
        for key, pat in RE_TRIAGE.items():
            hits = [ln.rstrip() for ln in lines if pat.search(ln)]
            rec["counts"][key] = len(hits)
            rec["lines"][key] = hits[:40]
            # severity over the FULL hit list, not the 40-line sample
            if key in ("loglevel", "logproperty"):
                for ln in hits:
                    if "Warning:" in ln:
                        rec["severity"]["Warning"] += 1
                    elif "Error:" in ln:
                        rec["severity"]["Error"] += 1
                    elif "Display:" in ln:
                        rec["severity"]["Display"] += 1
                    else:
                        rec["severity"]["other"] += 1
        rec["counts"]["load_corrected"] = sum(1 for ln in lines
                                              if load_new.search(ln))
        rec["counts"]["load_level_probe_regex"] = sum(1 for ln in lines
                                                      if load_old.search(ln))
        rec["load_lines_corrected"] = [ln.rstrip() for ln in lines
                                       if load_new.search(ln)][:10]
        rec["load_lines_level_probe_regex"] = [ln.rstrip() for ln in lines
                                               if load_old.search(ln)][:10]
        out[name] = rec
    return out


# ------------------------------------------------------------ rotator dumps
def _actor_rows():
    sub = C.attempt("actor_sub",
                    lambda: unreal.get_editor_subsystem(unreal.EditorActorSubsystem),
                    None)
    acts = C.attempt("census", lambda: sub.get_all_level_actors(), []) if sub else []
    rows = []
    for a in (acts or []):
        cn = C.attempt("class", lambda a=a: a.get_class().get_name(), "") or ""
        lab = C.attempt("label", lambda a=a: a.get_actor_label(), "") or ""
        nm = C.attempt("name", lambda a=a: a.get_name(), "") or ""
        rot = C.attempt("rot", lambda a=a: a.get_actor_rotation())
        if rot is None:
            continue
        rows.append({"name": str(nm), "label": str(lab), "class": str(cn),
                     "rot": _rot(rot)})
    return rows, len(acts or [])


def scan_rotations(short):
    """The map-specific rotation scan.  Intent is pure yaw for every selected set."""
    rows, total = _actor_rows()
    out = {"actors_in_map": total, "scanned": 0, "pitch_nonzero": [],
           "intent": None, "selected_by": None}
    if short == "L_FactoryNight":
        out["selected_by"] = ("actor label starts %r -- the factory art pass's "
                              "LABEL_PRE (art_pass_factory_v2.py:148)"
                              % FACTORY_LABEL_PRE)
        out["intent"] = (
            "pure yaw: art_pass_factory_v2.py:1476 builds (0.0, 0.0, yaw) and "
            ":1397/:1402 pass it POSITIONALLY into unreal.Rotator, whose "
            "positional order is (roll, pitch, yaw) -- so pitch must be 0")
        sel = [r for r in rows if r["label"].startswith(FACTORY_LABEL_PRE)]
    elif short == "L_ParkNight":
        out["selected_by"] = ("actor label is one of the park_plan.json "
                              "placement labels (ingest_gap_props.py:1236-1241)")
        out["intent"] = (
            "pure yaw: ingest_gap_props.py:1245 builds "
            "unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])")
        labels = []
        plan_error = None
        try:
            with open(PLAN_JSON, "r", encoding="utf-8") as fh:
                plan = json.load(fh)
            labels = [p.get("label") for p in plan.get("placements", [])
                      if not p.get("check_only")]
        except Exception as exc:                                # noqa: BLE001
            plan_error = "%s: %s" % (type(exc).__name__, exc)
        out["plan_labels"] = len(labels)
        out["plan_error"] = plan_error
        want = set(str(x) for x in labels if x)
        sel = [r for r in rows if r["label"] in want]
        out["missing_plan_labels"] = sorted(want - set(r["label"] for r in sel))
    else:
        out["selected_by"] = "no placement table is defined for this map"
        out["intent"] = None
        sel = []
    out["scanned"] = len(sel)
    for r in sel:
        if abs(float(r["rot"]["pitch"])) > PITCH_TOL_DEG:
            out["pitch_nonzero"].append({"name": r["name"], "label": r["label"],
                                         "class": r["class"], "rot": r["rot"]})
    out["pitch_nonzero_count"] = len(out["pitch_nonzero"])
    out["tolerance_deg"] = PITCH_TOL_DEG
    return out


def scan_threat():
    """L_HomeDawn only: BP_Threat_C_0's live rotation vs the intended facing."""
    rows, total = _actor_rows()
    target = None
    for r in rows:
        if r["name"] == "BP_Threat_C_0":
            target = r
            break
    if target is None:
        for r in rows:
            if "Threat" in r["class"] or "Grandpa" in r["class"]:
                target = r
                break
    out = {"actors_in_map": total, "found": target is not None}
    if target is None:
        out["reason"] = ("no actor named BP_Threat_C_0 and no class containing "
                         "Threat/Grandpa in %d actors" % total)
        return out
    live_yaw = float(target["rot"]["yaw"])
    pawn_yaw = math.degrees(math.atan2(W6_PAWN[1] - W6_ANCHOR[1],
                                       W6_PAWN[0] - W6_ANCHOR[0]))
    delta_stage = angle_delta(live_yaw, STAGE_YAW)
    out.update({
        "name": target["name"], "label": target["label"],
        "class": target["class"], "rot": target["rot"],
        "intent_stage_yaw": STAGE_YAW,
        "intent_source": ("GrandpaNightGameMode.cpp:1244-1245 (re-read "
                          "2026-12-10; :1242-1243 gives the bearing derivation "
                          "to the lens at (1550,60,415))"),
        "intent_stage_mark": list(STAGE_MARK),
        "w6_note": ("_staging/w6_home_fix.py:108 re-applies rot0 verbatim -- "
                    "that file authors NO facing.  The pawn-facing number is "
                    "DERIVED from its constants :45-47."),
        "pawn_facing_yaw_derived": round(pawn_yaw, 2),
        "delta_vs_stage_yaw_deg": round(delta_stage, 2),
        "delta_vs_pawn_yaw_deg": round(angle_delta(live_yaw, pawn_yaw), 2),
        "tolerance_deg": STAGE_YAW_TOL_DEG,
        "mis_rotated": bool(abs(delta_stage) > STAGE_YAW_TOL_DEG),
    })
    return out


# ------------------------------------------------------------------- output
def write_provenance(short, R, frame):
    rows = [{"record": "run", "lane": "w19-pack-pie", "stage": "level_frames",
             "run_tag": RUN_TAG, "map": short, "rhi": R.get("rhi"),
             "started": R.get("started"),
             "player_loc": None,
             "player_note": "no PIE in this stage; the authored PlayerStart is "
                            "the stand-in for the player position",
             "viewport_camera_route": frame.get("camera_source")
             if frame else None}]
    if frame:
        rows.append({"record": "frame", "map": short, "path": frame.get("path"),
                     "source_path": frame.get("source_path"),
                     "bytes": frame.get("bytes"),
                     "camera_source": frame.get("camera_source"),
                     "camera_loc": frame.get("camera_loc"),
                     "camera_rot": frame.get("camera_rot"),
                     "playerstart": frame.get("playerstart"),
                     "playerstart_loc": frame.get("playerstart_loc"),
                     "rhi": R.get("rhi")})
    try:
        with open(PROV_JSONL, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        R["provenance_jsonl"] = PROV_JSONL
        R["provenance_records"] = len(rows)
    except OSError as exc:                                      # noqa: BLE001
        R["provenance_error"] = "%s: %s" % (type(exc).__name__, exc)


def emit(verdict, detail):
    C.log("W19 LEVEL_FRAMES VERDICT: %s %s" % (verdict, detail))
    C.log("LEVEL_FRAMES VERDICT: %s %s" % (verdict, detail))
    C.log("W19 LEVEL_FRAMES DONE")
    C.log("LEVEL_FRAMES DONE")


# ---------------------------------------------------------------------- run
def run():
    C.setup_stdout()
    C.ensure_dirs()
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
    except OSError as exc:                                      # noqa: BLE001
        C.log("cannot create %s: %s" % (OUT_DIR, exc))
    script_mark = C.LOG.mark()
    R = {"started": C.iso(), "lane": "w19-pack-pie", "stage": "level_frames",
         "run_tag": RUN_TAG, "map": LEVEL, "out_dir": OUT_DIR,
         "shot_w": SHOT_W, "shot_h": SHOT_H, "eye_cm": EYE_CM,
         "verdict": None, "preflight": None, "identity": None,
         "triage": None, "frame": None, "rotations": None, "threat": None,
         "saved_anything": False}

    R["preflight"] = preflight()
    R["rhi"] = rhi_mode()
    say("=== level frames: %s (run %s) rhi=%s ===" % (LEVEL, RUN_TAG, R["rhi"]))
    if not R["preflight"]["ok"]:
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "preflight: " + ", ".join(
            k for k, v in R["preflight"].items()
            if isinstance(v, bool) and not v)
        C.write_json(OUT_JSON, R)
        emit("FAIL", "map=%s reason=%s" % (LEVEL, R["verdict_reason"]))
        return R

    try:
        # ---- identity: load ONCE and assert the map three ways ------------
        ident = yield from LP.check_identity(LEVEL, do_load=True)
        R["identity"] = ident
        if not ident.get("pass"):
            R["verdict"] = "FAIL"
            R["verdict_reason"] = "map identity 3-way failed"
            C.write_json(OUT_JSON, R)
            emit("FAIL", "map=%s reason=map-identity way1=%s way2=%s way3=%s"
                 % (LEVEL, ident.get("way1_short"), ident.get("way2_short"),
                    ident.get("way3_short")))
            return R
        C.log("LEVEL_FRAMES identity PASS map=%s actors=%s"
              % (LEVEL, ident.get("actor_count")))

        # ---- migration-warning triage -------------------------------------
        marks = {"script": script_mark}
        if ident.get("reloaded") and ident.get("load_mark") is not None:
            marks["load"] = ident["load_mark"]
        else:
            marks["whole_log"] = 0
            C.log("LEVEL_FRAMES map was already current at script start "
                  "(EditorStartupMap is the park); its boot-load lines are "
                  "scanned from offset 0 and skipped_bytes says what fell out "
                  "of the read window")
        R["triage"] = triage(LEVEL, marks)
        for wname, rec in R["triage"].items():
            C.log("LEVEL_FRAMES triage window=%s loglevel=%d logproperty=%d "
                  "severity=%s load_corrected=%d load_level_probe_regex=%d "
                  "logpython=%d skipped=%d"
                  % (wname, rec["counts"]["loglevel"],
                     rec["counts"]["logproperty"], rec["severity"],
                     rec["counts"]["load_corrected"],
                     rec["counts"]["load_level_probe_regex"],
                     rec["counts"]["logpython"], rec["skipped_bytes"]))

        # ---- one frame from the authored PlayerStart ----------------------
        starts, census_total = find_playerstarts()
        chosen, rule = choose_start(starts)
        R["playerstarts"] = starts
        R["playerstart_census"] = census_total
        R["playerstart_choice_rule"] = rule
        C.log("LEVEL_FRAMES playerstarts=%d chosen=%s rule=%s"
              % (len(starts), chosen["name"] if chosen else None, rule))
        if chosen is None:
            R["frame"] = {"ok": False, "why": "no PlayerStart actor in the map"}
        else:
            R["frame"] = yield from capture_frame(LEVEL, chosen)
        fr = R["frame"] or {}
        C.log("LEVEL_FRAMES frame ok=%s path=%s bytes=%s camera=%s"
              % (fr.get("ok"), fr.get("path"), fr.get("bytes"),
                 fr.get("camera_source")))

        # ---- the map-specific rotator dump --------------------------------
        R["rotations"] = scan_rotations(LEVEL)
        ro = R["rotations"]
        C.log("LEVEL_FRAMES rotations scanned=%d pitch_nonzero=%d %s"
              % (ro["scanned"], ro["pitch_nonzero_count"],
                 ro["selected_by"]))
        for bad in ro["pitch_nonzero"][:20]:
            C.log("LEVEL_FRAMES FINDING pitch!=0 name=%s label=%s pitch=%.2f "
                  "yaw=%.2f roll=%.2f"
                  % (bad["name"], bad["label"], bad["rot"]["pitch"],
                     bad["rot"]["yaw"], bad["rot"]["roll"]))
        if LEVEL == "L_HomeDawn":
            R["threat"] = scan_threat()
            th = R["threat"]
            if th.get("found"):
                C.log("LEVEL_FRAMES ROTATOR home live_yaw=%.2f intent_stage_yaw="
                      "%.2f delta=%.2f pawn_facing=%.2f delta_pawn=%.2f "
                      "mis_rotated=%s"
                      % (th["rot"]["yaw"], th["intent_stage_yaw"],
                         th["delta_vs_stage_yaw_deg"],
                         th["pawn_facing_yaw_derived"],
                         th["delta_vs_pawn_yaw_deg"], th["mis_rotated"]))
                C.log("LEVEL_FRAMES FINDING mis_rotated=%s live_yaw=%.2f "
                      "intent_yaw=%.2f"
                      % ("yes" if th["mis_rotated"] else "no",
                         th["rot"]["yaw"], th["intent_stage_yaw"]))
            else:
                C.log("LEVEL_FRAMES ROTATOR home threat NOT FOUND: %s"
                      % th.get("reason"))

        # ---- provenance + write ------------------------------------------
        write_provenance(LEVEL, R, R.get("frame"))
        C.log("LEVEL_FRAMES provenance %s records=%s"
              % (R.get("provenance_jsonl"), R.get("provenance_records")))

        triage_ok = any(rec["counts"]["logpython"] > 0
                        for rec in R["triage"].values())
        reasons = []
        if not fr.get("ok"):
            reasons.append("frame")
        if not triage_ok:
            reasons.append("triage-instrument-dead")
        R["verdict"] = "PASS" if not reasons else "FAIL"
        R["verdict_reason"] = ("instruments proven and frame written"
                               if not reasons else ", ".join(reasons))
        R["finished"] = C.iso()
        C.write_json(OUT_JSON, R)
        fr = R.get("frame") or {}
        ro = R["rotations"]
        primary = (R["triage"].get("load") or R["triage"].get("whole_log")
                   or R["triage"].get("script") or {})
        pc = primary.get("counts", {})
        emit(R["verdict"],
             "map=%s frame_bytes=%s loglevel=%s logproperty=%s "
             "load_lines_corrected=%s pitch_nonzero=%d rhi=%s reason=%s"
             % (LEVEL, fr.get("bytes"), pc.get("loglevel"),
                pc.get("logproperty"), pc.get("load_corrected"),
                ro["pitch_nonzero_count"], R["rhi"], R["verdict_reason"]))
        return R
    except Exception:                                           # noqa: BLE001
        R["error"] = traceback.format_exc()
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "exception in the stage body"
        try:
            C.write_json(OUT_JSON, R)
        except Exception:                                       # noqa: BLE001
            pass
        for ln in R["error"].splitlines():
            C.log("LEVEL_FRAMES EXC " + ln)
        emit("FAIL", "map=%s reason=exception" % LEVEL)
        return R


if __name__ == "__main__" or os.environ.get("W19_LEVEL_FRAMES") \
        or os.environ.get("W19_STAGE") == "level_frames":
    C.Pump(run(), "w19_level_frames").start()
