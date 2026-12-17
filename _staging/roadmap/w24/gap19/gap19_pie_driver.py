# -*- coding: utf-8 -*-
r"""gap19_pie_driver.py — GAP-19 (hearing model) certification matrix driver.

WHAT THIS IS
    The executable half of `_staging/roadmap/w23/w23_gap19_matrix.md`. It runs the
    M0-M7 arms of the w22 design's section 5 against the REAL product path —
    `UAISense_Hearing::ReportNoiseEvent` -> `AGNThreat::OnPerceptionUpdated` — and
    prints one parseable block per arm plus a final `GAP19 VERDICT:` line.

WHAT IT IS NOT
    It runs no build, opens no editor by itself, writes no source file. It is meant
    to be executed INSIDE one editor lane via `-ExecCmds="py <this file>"` after a
    green build (AGENTS.md section 2.3: kill -> build -> relaunch).

LAUNCH (one editor lane; -ExecCmds MUST stay quoted, AGENTS.md section 3 trap 5b)
    W24 COPY (2026-12-10): this file is the w23 driver verbatim except the
    recorded changes at the top of the W24 section below; launch paths follow.
    set W10A_ABSLOG=E:\GNight\_staging\roadmap\w24\gap19\gap19_pie.log
    UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -nosplash -unattended ^
      -nopause -NoLiveCoding ^
      -ExecCmds="py E:/GNight/_staging/roadmap/w24/gap19/gap19_pie_driver.py" ^
      -abslog=E:\GNight\_staging\roadmap\w24\gap19\gap19_pie.log
    Poll the log for `[w23] GAP19 DONE`; then kill the editor, COPY the log with a
    bounded retry, and analyse the copy (AGENTS.md section 3 trap 5b).

OUTPUT
    `[w23] GAP19 ...` lines in the log; `_staging/roadmap/w24/gap19/gap19_pie_result.json`
    with every sample, every configuration write (before/after) and the verdict.
    A session that dies leaves the JSON partial: `finished` unset, `error` set.

HONESTY RULES BAKED IN
    * The map is asserted three independent ways and a mismatch aborts the run.
    * Exactly one AGNThreat must exist; zero or two aborts the session.
    * Every probe emission's D3 is printed with the reach it is compared against.
    * `state_before` is printed for every sample; a sample that starts outside
      Wander is VOID, never reused (the landing-teleport trap).
    * Configuration writes (chase lure off, locomotion speeds pinned, reset timers
      shortened) are read back, printed, restored, and carried in the JSON. The
      hearing gate itself — range, the two thresholds, the loudness ladder — is
      NEVER written.
    * Two reflection capabilities (`report_noise_event`,
      `get_currently_perceived_actors`) have never been called from Python in this
      project. They are probed at run time; if the emission API is missing the run
      is INSTRUMENT FAILED, never a product verdict.
"""

import math
import os
import re
import sys
import time
import traceback

W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
if W10A_DIR not in sys.path:
    sys.path.insert(0, W10A_DIR)

import unreal          # noqa: E402  (engine module, only inside the editor)
import w10a_common as C  # noqa: E402

# W24 lane ownership (2026-12-10): the w23 driver wrote its JSON into the w23
# directory. This lane owns only `_staging/roadmap/w24/gap19/`, so the output
# constant moved here (old -> new recorded in the w24 receipt).
OUT_DIR = r"E:\GNight\_staging\roadmap\w24\gap19"
REPORT = os.path.join(OUT_DIR, "gap19_pie_result.json")

DRIVER = "gap19_pie_driver"
VERSION = 1
MAP_EXPECT = "L_ParkNight"
PLAYER_START = C.PLAYER_START_0
CORNERS = [(5800.0, 5800.0), (5800.0, -5800.0), (-5800.0, 5800.0), (-5800.0, -5800.0)]
OFFSETS = (-100.0, -75.0, -50.0, -25.0, 25.0, 50.0, 75.0, 100.0)
TOL_CM = 25.0
FALLBACK_BODY_DZ = 81.3      # measured pawn z minus floor z at PlayerStart_0
MISSING = object()

# --------------------------------------------------------------------- log shapes
# Every regex below is copied from a UE_LOG format string read in this session.
RX_CHASE_NOISE = re.compile(
    r"chase noise gait=(walk|crouch|sprint) loudness=([0-9.]+) sprintMult=([0-9.]+)")
RX_STATE = re.compile(r"threat state -> ([A-Za-z]+)")
# W24 change 20: every UE log line carries a millisecond timestamp, so an
# inter-event interval is readable from the log itself. The poll-based M7B
# silence measurement starts when the driver READS the chase-noise line, which
# flushes tens of ms after the event -- attempt 10 measured 2.94 s where the
# two lines say 18.02.56:109 -> 18.02.59:121 = 3.012 s
# (gap19_pie_20261210-230310.log.copy:5455, :5468).
RX_LOG_TS = re.compile(r"^\[(\d{4}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}:\d{3})\]")


def log_ts(line):
    """Epoch seconds from a UE log line's `[YYYY.MM.DD-HH.MM.SS:mmm]` prefix."""
    m = RX_LOG_TS.match(line or "")
    if not m:
        return None
    s = m.group(1)
    try:
        base = time.mktime(time.strptime(s[:19], "%Y.%m.%d-%H.%M.%S"))
    except ValueError:
        return None
    return base + int(s[20:23]) / 1000.0

# W24 change 22: accept= may be NEGATIVE. A Wander request logs accept=-1.0cm
# (attempt 12, gap19_pie_20261217-082602.log.copy: 26 of 33 move-request lines
# were Wander with accept=-1.0cm and the old `[0-9.]+` matched only the 7
# Stalk/Charge lines). latest_wander_leg_dist() therefore found no Wander leg
# at all and wait_short_wander_leg always burned its 120 s and returned None.
RX_MOVE_REQ = re.compile(
    r"threat move request state=(\w+) result=(\w+) dest=\((-?[0-9.]+),(-?[0-9.]+),(-?[0-9.]+)\)"
    r" dist=([0-9.]+)cm accept=(-?[0-9.]+)cm")
RX_PRESET = re.compile(
    r"threat difficulty preset=(\w+) phase=(\d+) speed=([0-9.]+) hearing=([0-9.]+)"
    r" attack=([0-9.]+) scare=([0-9.]+) wander_radius=([0-9.]+)")
# W24 change 5: the play-world leg must match the ENGINE'S OWN LogPlayLevel line,
# not any line that happens to contain the play-world package name. The bare
# `UEDPIE_\d+_<Map>` pattern also matches (a) this driver's own `MAP editor=...
# playlevel=...` echo, whose playlevel field quotes the previous match, and (b) a
# `LogWorld: BeginTearingDown for .../UEDPIE_0_L_ParkNight` line. Both were
# observed on 2026-12-10 in the first complete boot: session B1's "playlevel" was
# a LogWorld teardown line and session C1's was the driver's own LogPython echo
# (_staging/roadmap/w24/gap19/gap19_pie_20261210-210608.log.copy) -- i.e. a
# session could have PASSED the map assertion on evidence that is not a play-world
# creation line. Requiring the LogPlayLevel: prefix removes both false-positive
# classes while still matching "LogPlayLevel: Creating play world package: ..."
# and the "LogPlayLevel: ... to /Game/.../UEDPIE_0_<Name>" copy-line shape.
RX_PLAYLEVEL = re.compile(r"LogPlayLevel:.*UEDPIE_\d+_" + MAP_EXPECT)
RX_CUTSCENE_DONE = re.compile(r"cutscene endpoint FINISHED")

# The census. Names are the Python (snake_case) forms of UPROPERTYs re-read in
# GNThreat.h / GNCharacter.h / GrandpaNightGameMode.h this session.
# W24 change 10: a bool UPROPERTY's Python name DROPS the leading "b" --
# PyGenUtil::PythonizePropertyName strips it (PyGenUtil.cpp:2582-2591, UE 5.9:
# `if (InName[NameOffset] == 'b' && FChar::IsUpper(InName[NameOffset+1]))
# NameOffset += 1;`). "b_charge_on_loud_noise" therefore never resolves and the
# lookup fails with "Failed to find property" (gap19_pie_20261210-214105.log.copy
# :3808); the name Python exposes is "charge_on_loud_noise".
THREAT_FIELDS = [
    "hearing_range", "base_eye_height", "attack_distance",
    "stalk_hearing_threshold", "charge_hearing_threshold", "charge_on_loud_noise",
    "hearing_max_age", "stalk_commit_delay", "noise_silence_window",
    "stalk_give_up_time", "charge_timeout", "retreat_duration",
    "flashlight_lethal_range", "flashlight_beam_dot_threshold",
    "flashlight_vertical_lethal_range", "flashlight_scare_time",
    "wander_speed", "stalk_speed", "charge_speed", "wander_radius",
]
PAWN_FIELDS = [
    "rain_masking_factor", "puddle_noise_multiplier", "footstep_noise_loudness",
    "crouched_noise_multiplier", "sprint_noise_loudness_multiplier",
    "landing_noise_loudness", "footstep_interval_distance", "flashlight_range",
]

# ------------------------------------------------------------------------- output
OUT_LINES = []


def out(msg):
    s = "[w23] GAP19 " + str(msg)
    OUT_LINES.append(s)
    try:
        unreal.log(s)
    except Exception as exc:                              # noqa: BLE001
        print(s + "   (unreal.log failed: %s: %s)" % (type(exc).__name__, exc))


def raw(msg):
    """A line with no prefix. Used only for the final `GAP19 VERDICT:` block."""
    OUT_LINES.append(str(msg))
    try:
        unreal.log(str(msg))
    except Exception as exc:                              # noqa: BLE001
        print(str(msg) + "   (unreal.log failed: %s: %s)" % (type(exc).__name__, exc))


def iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


# -------------------------------------------------------------------- reflection
def prop(obj, name):
    """-> (value, error). `value is MISSING` means the property is not reflected."""
    if obj is None:
        return MISSING, "no_object"
    try:
        return obj.get_editor_property(name), None
    except Exception as exc:                              # noqa: BLE001
        return MISSING, "%s: %s" % (type(exc).__name__, str(exc)[:140])


def num(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def equalish(a, b):
    if isinstance(b, bool):
        return bool(a) == b
    if isinstance(b, (int, float)) and isinstance(a, (int, float)):
        return abs(float(a) - float(b)) <= 1e-6
    return a == b


def fmt1(v):
    x = num(v)
    return "%.1f" % x if x is not None else "None"


def fmt4(v):
    x = num(v)
    return "%.4f" % x if x is not None else "None"


# ------------------------------------------------------------------------- maths
def xyz(v):
    return (float(getattr(v, "x", 0.0)), float(getattr(v, "y", 0.0)),
            float(getattr(v, "z", 0.0)))


def d3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def dxy(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def unit_xy(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-3:
        return (1.0, 0.0)
    return (dx / n, dy / n)


# -------------------------------------------------------------------- live log
class Live(object):
    """One PIE session's log window. Every poll advances by the READ offset."""

    def __init__(self):
        self.tail = C.LogTail()
        self.mark = self.tail.mark()
        self.lines = []
        self.skipped = 0
        self.polls = 0

    def pump(self):
        txt, end, skipped = self.tail.read_from(self.mark)
        self.mark = end
        self.skipped += skipped
        self.polls += 1
        if txt:
            self.lines.extend(txt.splitlines())
        return txt

    def find(self, rx, since=0):
        if isinstance(rx, str):
            rx = re.compile(rx)
        for i in range(max(0, int(since)), len(self.lines)):
            m = rx.search(self.lines[i])
            if m:
                return i, m
        return -1, None

    def count(self, rx, since=0):
        if isinstance(rx, str):
            rx = re.compile(rx)
        return sum(1 for ln in self.lines[max(0, int(since)):] if rx.search(ln))


LIVE = None


def live():
    return LIVE


# ------------------------------------------------------------------- UE objects
def valid(actor):
    if actor is None:
        return False
    try:
        return bool(unreal.SystemLibrary.is_valid(actor))
    except Exception:                                     # noqa: BLE001
        return True


def game_world():
    try:
        return C.gw()
    except Exception:                                     # noqa: BLE001
        return None


def all_of_class(world, class_name):
    cls = getattr(unreal, class_name, None)
    if cls is None or world is None:
        return []
    try:
        return list(unreal.GameplayStatics.get_all_actors_of_class(world, cls))
    except Exception:                                     # noqa: BLE001
        return []


def player_pawn(world):
    if world is None:
        return None
    try:
        return unreal.GameplayStatics.get_player_pawn(world, 0)
    except Exception:                                     # noqa: BLE001
        return None


def state_of(actor):
    if not valid(actor):
        return None
    try:
        v = actor.get_threat_state()
    except Exception:                                     # noqa: BLE001
        return None
    name = getattr(v, "name", None)
    return str(name or v).split(".")[-1].lower()


def eye_of(actor):
    """The hearing listener point: actor + BaseEyeHeight (Pawn.cpp:355-358)."""
    loc = xyz(actor.get_actor_location())
    h, err = prop(actor, "base_eye_height")
    if h is MISSING:
        return (loc[0], loc[1], loc[2] + 64.0), 64.0, err
    return (loc[0], loc[1], loc[2] + float(h)), float(h), None


# ------------------------------------------------------------------ nav helpers
def nav_project(world, x, y, z, extent):
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, unreal.Vector(float(x), float(y), float(z)), None, None,
            unreal.Vector(float(extent), float(extent), float(extent)))
    except Exception as exc:                              # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:160])
    if r is None:
        # W24 change 21: was the literal string "None", which printed
        # `placement: None` / `w1_placement: None` and read like a Python
        # None from a missing attribute. A null return from
        # ProjectPointToNavigation means "no polygon in the extent" (attempt
        # 11: the Recast bake was still building, gap19_pie_20261210-233009
        # .log.copy:3899, :4003). Say what happened.
        return None, "projection returned None (no nav polygon)"
    if isinstance(r, (tuple, list)):
        r = r[1] if len(r) > 1 else (r[0] if r else None)
    if r is None:
        return None, "empty_return"
    return xyz(r), None


def floor_point(ctx, x, y):
    """A nav-projected floor point plus the MEASURED standing body offset."""
    p, err = nav_project(ctx["world"], x, y, PLAYER_START[2] + 60.0, 600.0)
    if p is None:
        p, err = nav_project(ctx["world"], x, y, PLAYER_START[2], 1000.0)
    if p is None:
        return None, err
    dz = ctx.get("body_dz") or FALLBACK_BODY_DZ
    return (p[0], p[1], p[2] + dz), None


def floor_point_scan(ctx, dist, bearings=(0.0, 20.0, -20.0, 40.0, -40.0,
                                          60.0, -60.0, 90.0, -90.0),
                     timeout=30.0):
    """A nav floor point `dist` from the threat EYE on a scanned bearing, with
    a bounded retry while the threat walks.

    W24 change 18. The bearing scan (change 15) handles an unlucky DIRECTION;
    the retry handles an unlucky MOMENT, and attempt 9 measured both halves in
    one run. Session A's threat stood at (0,2600) and no projection at any of
    the nine bearings and any of 700/850/1000 cm found navmesh -- "M1 placement
    retry: start_d=700/850/1000 failed (placement: None)"
    (gap19_pie_20261210-224922.log.copy:116-119), and "M7C VERDICT VOID
    reason=w1_placement: None" on the identical call (:113) -- while session
    A2, after the threat had walked on, placed the same projection at 1036.6 cm
    (:132). The threat wanders at 170 cm/s, so a bounded wait changes its
    position by hundreds of cm; the measured distance D3 is read live after
    the drop, so no arm's geometry depends on the wait.
    """
    t0 = time.time()
    last_err = None
    while True:
        eye, _h, _e = eye_of(ctx["threat"])
        pl = xyz(ctx["pawn"].get_actor_location())
        u = unit_xy(eye, pl)
        for deg in bearings:
            a = math.radians(deg)
            ux = u[0] * math.cos(a) - u[1] * math.sin(a)
            uy = u[0] * math.sin(a) + u[1] * math.cos(a)
            p, err = floor_point(ctx, eye[0] + ux * dist, eye[1] + uy * dist)
            if p is not None:
                if deg:
                    out("placement bearing rotated %.0f deg "
                        "(straight line off-mesh)" % deg)
                return p, None
            last_err = err
        if time.time() - t0 >= timeout:
            return None, last_err
        yield


NAV_BUILD_DONE = "ProcessTileTasksAndGetUpdatedTiles build time"
NAV_BUILD_START = "RebuildAll building NavData"


def wait_navmesh_ready(world, threat, timeout=720.0):
    """W24 change 19: a bounded NAVMESH-READINESS gate, run BEFORE autoplay.

    The first PIE session of the process runs while the Recast build is still
    in flight, and every nav projection in it returns None. Measured, from the
    product's own log:
      - attempt 10: "threat nav projection FAILED (attempt 1/60) ...
        reason=no-polygon-within-max-ladder-extent -- the navmesh was never
        built there - the Recast bake may still be running"
        (gap19_pie_20261210-230310.log.copy:3627) through attempt 21 (:4056)
        across all of session A, with
        "FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build
        time: 272.77s" landing at 18:01:24 (:5124) -- AFTER session A ended
        (17:59:43, :4063). Session A2 then placed the same kind of point fine
        (:4280, meas_d=1001.6).
      - attempt 9: the build took 108.96s (gap19_pie_20261210-224922.log
        .copy:4687); the first projection landed at 17:45:56 (:3913), four
        seconds after M1 had already VOIDed on placement (:3827-:3829).
    So the VOID is the environment's build state, not any arm's geometry. The
    gate waits for the mesh, and it runs before `gn.night.autoplay` so the
    night clock does not advance and no chase beat can fire during the wait.
    A probe that never lands leaves the arms to VOID exactly as before.

    W24 change 21: the 360 s bound was shorter than the measured bake of the
    very attempt that added it -- attempt 11 logged
    "FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time:
    637.46s" at 18:28:19 (gap19_pie_20261210-233009.log.copy:5153), while the
    360 s gate expired at 18:23:51 (:3722). Bound -> 720 s. AND a single
    successful projection is NOT readiness: at 18:26:54, ~100 s before the
    build line, the pawn's 200 cm floor probe still read
    "nav snap refused reason=no-polygon-in-slab desired_z=118.0" (:4304) and
    the M5 walk step never fired (:4306). So the primary signal is now the
    full-bake completion line in the engine log (LogNavigationDataBuild);
    a projection is accepted early only when the log tail announces no
    pending `RebuildAll building NavData` bake at all.
    """
    t0 = time.time()
    t_last = -1e9
    last_err = None
    probe = {"world": world}
    tail = C.LogTail()
    mark = tail.mark()
    pre = tail.since(max(0, mark - 1024 * 1024))
    build_done = NAV_BUILD_DONE in pre
    bake_pending = (not build_done) and (NAV_BUILD_START in pre)
    if build_done:
        out("NAVREADY build-time line already present before the session")
    buf = ""
    first_ok = None
    last_probe = -1e9

    def nav_probe():
        eye, _h, _e = eye_of(threat)
        last = None
        for dist in (1000.0, 700.0):
            for deg in (0.0, 45.0, -45.0, 90.0, -90.0, 135.0, -135.0, 180.0):
                a = math.radians(deg)
                p, err = floor_point(probe, eye[0] + math.sin(a) * dist,
                                     eye[1] + math.cos(a) * dist)
                if p is not None:
                    return dist, last
                last = err
        return None, last

    while True:
        txt, end, skipped = tail.read_from(mark)
        mark = end
        if skipped:
            buf = ""
        if txt:
            buf += txt
            cut = buf.rfind("\n")
            if cut >= 0:
                head, buf = buf[:cut], buf[cut + 1:]
            else:
                head = ""
            if (not build_done) and (NAV_BUILD_DONE in head):
                build_done = True
                line = [ln for ln in head.splitlines() if NAV_BUILD_DONE in ln][-1]
                out("NAVREADY navmesh build COMPLETE after %.1fs: %s"
                    % (time.time() - t0, line.strip()[:160]))
        waited = time.time() - t0
        # W24 change 22: ALWAYS probe, every 1 s. The old gate probed only
        # when `build_done` was true or when no bake was announced in the
        # pre-window; the 1 MB pre-window carries the editor-startup
        # `RebuildAll building NavData` line (attempt 12 copy:3273, 02:18:15)
        # so bake_pending stayed true for the whole run and the gate never
        # probed once -- it burned the full 720 s in A2, B1, C1 and D although
        # the mesh was already usable (M5/M2/M3/M4 all ran right after the
        # timeout). The build-complete line is a bonus signal, not the gate.
        if build_done or (waited - last_probe >= 1.0):
            last_probe = waited
            dist, last = nav_probe()
            if last is not None:
                last_err = last
            if dist is not None:
                if first_ok is None:
                    first_ok = waited
                if build_done or waited - first_ok >= 5.0:
                    out("NAVREADY navmesh placed a %.0f cm point after %.1fs "
                        "(build_done=%s)" % (dist, waited, build_done))
                    return True
        if waited >= timeout:
            out("NAVREADY navmesh NOT ready after %.0fs (last_err=%s "
                "build_done=%s bake_pending=%s) -- arms that need a projected "
                "floor will VOID" % (waited, last_err, build_done, bake_pending))
            return False
        if waited - t_last >= 15.0:
            t_last = waited
            out("NAVREADY waiting %.0fs for the navmesh build (build_done=%s "
                "last_err=%s)" % (waited, build_done, last_err))
        yield from C.wait(0.5)


def measure_body_dz(ctx):
    pl = xyz(ctx["pawn"].get_actor_location())
    p, err = nav_project(ctx["world"], pl[0], pl[1], pl[2] + 20.0, 400.0)
    if p is None:
        return None, err
    return pl[2] - p[2], None


def safe_corner(ctx, min_dist=4500.0):
    """The farthest nav-valid corner (or the authored start) from the threat."""
    tl = xyz(ctx["threat"].get_actor_location())
    best = None
    for (x, y) in [(PLAYER_START[0], PLAYER_START[1])] + list(CORNERS):
        p, err = floor_point(ctx, x, y)
        if p is None:
            continue
        dd = dxy(p, tl)
        if best is None or dd > best[0]:
            best = (dd, p, err)
    if best is None:
        return None, None, "no nav point"
    if best[0] < min_dist:
        return None, best[0], "farthest=%.0fcm < %.0fcm" % (best[0], min_dist)
    return best[1], best[0], None


# ------------------------------------------------------------------- pawn verbs
def teleport(pawn, point):
    try:
        pawn.set_actor_location(
            unreal.Vector(float(point[0]), float(point[1]), float(point[2])),
            False, True)
        return True, None
    except Exception as exc:                              # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:180])


def move_input(pawn, dir_xy, scale=1.0):
    try:
        pawn.add_movement_input(
            unreal.Vector(float(dir_xy[0]), float(dir_xy[1]), 0.0), float(scale))
        return True, None
    except Exception as exc:                              # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:180])


def set_sprint(pawn, on):
    try:
        pawn.set_sprint_held(bool(on))
        return True, None
    except Exception as exc:                              # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:180])


def set_flashlight(pawn, on):
    try:
        pawn.set_flashlight(bool(on))
        return True, None
    except Exception as exc:                              # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:180])


def gaits(pawn):
    """The live loudness ladder, through the same getter EmitFootstepNoise uses."""
    vals = {}
    errs = {}
    for key, args in (("crouch", (False, True)), ("walk", (False, False)),
                      ("sprint", (True, False))):
        try:
            vals[key] = float(pawn.get_gait_noise_loudness(args[0], args[1]))
            errs[key] = None
        except Exception as exc:                          # noqa: BLE001
            vals[key] = None
            errs[key] = "%s: %s" % (type(exc).__name__, str(exc)[:140])
    return vals, errs


def in_puddle(pawn):
    try:
        return bool(pawn.is_in_puddle()), None
    except Exception as exc:                              # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:140])


def view_aim(pawn):
    """The player's view rotation as a unit 3D vector, or (None, why)."""
    try:
        ctrl = pawn.get_controller()
    except Exception as exc:                              # noqa: BLE001
        return None, "get_controller: %s" % str(exc)[:120]
    if ctrl is None:
        return None, "no controller (pawn not possessed)"
    try:
        rot = ctrl.get_control_rotation()
    except Exception as exc:                              # noqa: BLE001
        return None, "get_control_rotation: %s" % str(exc)[:120]
    # W24 change 14: `unreal.KismetMathLibrary` is NOT an attribute of this
    # build's `unreal` module -- measured, gap19_pie_20261210-221041.log.copy
    # :5116 "M7B VERDICT VOID reason=view_aim: get_forward_vector: module
    # 'unreal' has no attribute 'KismetMathLibrary'", and no script in this
    # repo has ever used that class successfully (grep: driver-only). Compute
    # the forward vector from the rotator directly; this is exactly
    # KismetMathLibrary::GetForwardVector (X = cos(P)cos(Y), Y = cos(P)sin(Y),
    # Z = sin(P); UE rotators are degrees).
    try:
        pitch, yaw = float(rot.pitch), float(rot.yaw)
    except Exception as exc:                              # noqa: BLE001
        return None, "rotator_fields: %s" % str(exc)[:120]
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    v = (cp * cy, cp * sy, sp)
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    if n < 1e-6:
        return None, "zero aim"
    return (v[0] / n, v[1] / n, v[2] / n), None


# --------------------------------------------------------------- noise emission
PROBE = {"state": "unprobed", "detail": ""}
SENSE = {"state": "unprobed", "detail": ""}


def probe_emit_api():
    cls = getattr(unreal, "AISense_Hearing", None)
    if cls is None:
        PROBE.update(state="missing", detail="unreal.AISense_Hearing not exposed")
        return False
    if getattr(cls, "report_noise_event", None) is None:
        PROBE.update(state="missing", detail="no report_noise_event attribute")
        return False
    PROBE.update(state="ok", detail="unreal.AISense_Hearing.report_noise_event")
    return True


def emit(world, point, loudness, instigator, tag):
    if PROBE["state"] != "ok":
        return False, "api %s (%s)" % (PROBE["state"], PROBE["detail"])
    try:
        unreal.AISense_Hearing.report_noise_event(
            world, unreal.Vector(float(point[0]), float(point[1]), float(point[2])),
            float(loudness), instigator, 0.0, str(tag))
        return True, None
    except Exception as exc:                              # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:220])


def probe_point(ctx, dist):
    """Eye height, horizontal ray pointing AWAY from the player: exact 3D D."""
    eye, _h, _e = eye_of(ctx["threat"])
    pl = xyz(ctx["pawn"].get_actor_location())
    u = unit_xy(pl, eye)                     # player -> threat, i.e. away
    return (eye[0] + u[0] * dist, eye[1] + u[1] * dist, eye[2])


# ------------------------------------------------------------- sense reflection
def sense_query(ctx):
    """-> (names|None, error). None = the API is not callable in this build."""
    threat = ctx["threat"]
    try:
        comp = threat.get_component_by_class(unreal.AIPerceptionComponent)
    except Exception as exc:                              # noqa: BLE001
        return None, "get_component_by_class: %s" % str(exc)[:160]
    if comp is None:
        return None, "no AIPerceptionComponent"
    hearing = getattr(unreal, "AISense_Hearing", None)
    if hearing is None:
        return None, "no AISense_Hearing class"
    try:
        res = comp.get_currently_perceived_actors(hearing)
    except Exception as exc:                              # noqa: BLE001
        return None, "get_currently_perceived_actors: %s" % str(exc)[:200]
    if isinstance(res, tuple):
        arr = None
        for part in res:
            try:
                arr = list(part)
                break
            except TypeError:
                continue
        if arr is None:
            return None, "tuple without an array: %r" % (res,)
        res = arr
    try:
        items = list(res)
    except TypeError:
        return None, "non-iterable return: %s" % type(res).__name__
    names = []
    for a in items:
        try:
            names.append(str(a.get_name()))
        except Exception:                                 # noqa: BLE001
            names.append("?")
    return names, None


def sense_has(ctx):
    names, err = sense_query(ctx)
    if names is None:
        return None, err
    return (ctx["pawn_name"] in names), names


def probe_sense_api(ctx):
    names, err = sense_query(ctx)
    if names is None:
        SENSE.update(state="missing", detail=str(err))
        return False
    SENSE.update(state="ok", detail="%d perceived at census" % len(names))
    return True


# ------------------------------------------------------------------- generators
def wait_state(threat, targets, timeout):
    t0 = time.time()
    while True:
        LIVE.pump()
        s = state_of(threat)
        if s in targets:
            return s, time.time() - t0
        if time.time() - t0 > timeout:
            return None, time.time() - t0
        yield


def settle_wander(ctx, timeout=18.0):
    st = state_of(ctx["threat"])
    if st == "wander":
        return "wander", 0.0
    if st is None:
        return None, 0.0
    if st == "attack":
        return "attack", 0.0
    return (yield from wait_state(ctx["threat"], ("wander",), timeout))


def wait_chase_gate(pawn, timeout):
    """Poll the chase gate through the BlueprintPure is_chase_active().

    W24 change 16: the sprint gait is gated on a LIVE CHASE BEAT.
    ApplySprintGait resolves bSprintActive = bChaseGateOpen && bSprintHeld &&
    ... (GNCharacter.cpp:781-794), and SetChaseGateOpen is deliberately NOT a
    UFUNCTION -- the GameMode is its only writer (GNCharacter.h:780-797; calls
    at GrandpaNightGameMode.cpp:2862 and :2962). Measured in attempt 8: M7B
    held Shift+W with no beat open and the engine emitted a WALK step
    (gap19_pie_20261210-222207.log.copy:5133 "chase noise gait=walk
    loudness=0.4125", :5134 "threat state -> Stalk") -- not the charge-class
    step M7b's precondition needs. The beats are on the night clock: CHASE_1
    at clock-1.00h (GrandpaNightGameMode.cpp:159) = 80 s at the shipped
    RealSecondsPerGameHour 80 (GrandpaNightGameMode.h:517); CHASE_2 at 3.00h
    (:170). The bound below covers CHASE_1 from any session start that leaves
    it still ahead, and CHASE_2 in the same way.
    """
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if pawn.is_chase_active():
                return True, time.time() - t0, None
        except Exception as exc:                          # noqa: BLE001
            return (False, time.time() - t0,
                    "%s: %s" % (type(exc).__name__, str(exc)[:140]))
        yield
    return False, time.time() - t0, "timeout"


def drop_player(ctx, point):
    """Teleport to a floor point and let the body settle (one teleport, one wait)."""
    ok, err = teleport(ctx["pawn"], point)
    if not ok:
        return None, "teleport: " + err
    yield from C.wait(0.45)
    LIVE.pump()
    return state_of(ctx["threat"]), None


def wait_heard_clear(ctx, timeout=7.0):
    """Wait until the previous stimulus is out of the sense list (freshness)."""
    t0 = time.time()
    while True:
        LIVE.pump()
        has, names = sense_has(ctx)
        if has is None:
            yield from C.wait(4.7)
            return True, 4.7, "no_sense_api"
        if not has:
            return True, time.time() - t0, ",".join(names)
        if time.time() - t0 > timeout:
            return False, time.time() - t0, ",".join(names)
        yield


def wait_heard(ctx, mode, timeout):
    """-> (heard|None, dt, how). `None` only when the observable is missing."""
    t0 = time.time()
    while True:
        LIVE.pump()
        if mode == "sense":
            has, names = sense_has(ctx)
            if has is None:
                return None, time.time() - t0, "sense_api_gone"
            if has:
                return True, time.time() - t0, "sense:" + ",".join(names)
        else:
            st = state_of(ctx["threat"])
            if st in ("stalk", "charge"):
                return True, time.time() - t0, "state:" + st
        if time.time() - t0 > timeout:
            return False, time.time() - t0, "timeout"
        yield


def find_move_request(since, state_wanted, dest_near=None, tol=150.0):
    """The first move request after `since` matching state and (optionally) dest.

    Walks PAST non-matching requests with an advancing cursor -- returning the
    first regex match and re-reading it forever would hang the caller on a
    Wander request that sits between two Stalk ones.
    """
    cur = max(0, int(since))
    while True:
        i, m = LIVE.find(RX_MOVE_REQ, cur)
        if m is None:
            return None
        dest = (float(m.group(3)), float(m.group(4)), float(m.group(5)))
        ok_state = (m.group(1).lower() == state_wanted)
        ok_dest = (dest_near is None or dxy(dest, dest_near) <= tol)
        if ok_state and ok_dest:
            return {"index": i, "state": m.group(1), "result": m.group(2),
                    "dest": dest, "dist": float(m.group(6)),
                    "accept": float(m.group(7)), "line": LIVE.lines[i][:240]}
        cur = i + 1


# --------------------------------------------------------------- result helpers
def new_res(arm):
    return {"arm": arm, "samples": [], "summary": {}, "verdict": "VOID",
            "reason": "", "started": iso()}


def finish(res, verdict, reason=""):
    res["verdict"] = verdict
    res["reason"] = reason
    res["finished"] = iso()
    out("%s VERDICT %s%s" % (res["arm"], verdict,
                             (" reason=" + reason) if reason else ""))
    return res


def session_alive(ctx):
    return valid(ctx["threat"]) and valid(ctx["pawn"]) and game_world() is not None


# --------------------------------------------------------------------- writes
class Writes(object):
    """Every configuration write, with its readback and its restore."""

    def __init__(self):
        self.items = []

    def set(self, obj, name, value, why):
        before, err = prop(obj, name)
        rec = {"property": name, "why": why, "before": None if before is MISSING else before,
               "wanted": value, "after": None, "ok": False, "error": None}
        if err:
            rec["error"] = "read_before: " + err
        else:
            try:
                obj.set_editor_property(name, value)
                after, err2 = prop(obj, name)
                rec["after"] = None if after is MISSING else after
                if err2:
                    rec["error"] = "read_after: " + err2
                elif not equalish(after, value):
                    rec["error"] = "readback %r != wanted %r" % (after, value)
                else:
                    rec["ok"] = True
            except Exception as exc:                      # noqa: BLE001
                rec["error"] = "set: %s: %s" % (type(exc).__name__, str(exc)[:200])
        self.items.append(rec)
        out("WRITE property=%s wanted=%r before=%r after=%r ok=%d why=%s%s"
            % (name, value, rec["before"], rec["after"], 1 if rec["ok"] else 0, why,
               "" if not rec["error"] else " error=" + rec["error"]))
        return rec["ok"], rec["error"]

    def restore_all(self, obj):
        bad = 0
        for rec in reversed(self.items):
            if rec["before"] is None:
                continue
            try:
                obj.set_editor_property(rec["property"], rec["before"])
                after, err = prop(obj, rec["property"])
                ok = (err is None and equalish(after, rec["before"]))
            except Exception as exc:                      # noqa: BLE001
                ok, err = False, str(exc)[:160]
            out("RESTORE property=%s value=%r ok=%d%s"
                % (rec["property"], rec["before"], 1 if ok else 0,
                   "" if ok else " error=" + str(err)[:160]))
            if not ok:
                bad += 1
        return bad


# ---------------------------------------------------------------- arm: census
def arm_m0(ctx):
    res = new_res("M0")
    values = {}
    missing = []
    for group, fields, obj in (("threat", THREAT_FIELDS, ctx["threat"]),
                               ("pawn", PAWN_FIELDS, ctx["pawn"])):
        for name in fields:
            v, err = prop(obj, name)
            if v is MISSING:
                missing.append(group + "." + name)
                out("M0 field=%s MISSING err=%s" % (name, err))
            else:
                values[group + "." + name] = v
                out("M0 field=%s value=%s -> OK" % (name, fmt4(v)))
    gait, gerr = gaits(ctx["pawn"])
    out("M0 gaits crouch=%s walk=%s sprint=%s errors=%s"
        % (fmt4(gait["crouch"]), fmt4(gait["walk"]), fmt4(gait["sprint"]),
           {k: v for k, v in gerr.items() if v}))
    base, rain_v = None, None
    try:
        base = float(values.get("pawn.footstep_noise_loudness"))
        rain_v = float(values.get("pawn.rain_masking_factor"))
    except (TypeError, ValueError):
        pass
    pud, perr = in_puddle(ctx["pawn"])
    ordered = (None not in (gait["crouch"], gait["walk"], gait["sprint"])
               and gait["crouch"] < gait["walk"] < gait["sprint"])
    composition = None
    if base is not None and rain_v is not None and gait["walk"] is not None:
        composition = abs(gait["walk"] - base * rain_v) <= 1e-4
    idx, m = LIVE.find(RX_PRESET)
    preset = None
    if m:
        preset = {"preset": m.group(1), "phase": int(m.group(2)),
                  "speed": float(m.group(3)), "hearing": float(m.group(4)),
                  "attack": float(m.group(5)), "scare": float(m.group(6)),
                  "wander_radius": float(m.group(7)), "line": LIVE.lines[idx]}
        out("M0 preset %s" % preset["line"].strip()[:240])
    else:
        out("M0 preset MISSING (no 'threat difficulty preset=' line in this session)")
    hearing_live = num(values.get("threat.hearing_range"))
    preset_ok = (preset is not None and hearing_live is not None
                 and abs(preset["hearing"] - hearing_live) <= 0.1)
    res["summary"] = {"fields": len(THREAT_FIELDS) + len(PAWN_FIELDS),
                      "missing": missing, "gaits": gait, "gait_errors": gerr,
                      "ordered": ordered, "composition": composition,
                      "preset": preset, "preset_ok": preset_ok,
                      "in_puddle": pud, "puddle_error": perr,
                      "values": dict((k, str(v)) for k, v in values.items())}
    out("M0 SUMMARY fields=%d missing=%d crouch=%s walk=%s sprint=%s ordered=%d "
        "composition=%d preset_hearing=%s live_hearing=%s -> %s"
        % (len(THREAT_FIELDS) + len(PAWN_FIELDS), len(missing),
           fmt4(gait["crouch"]), fmt4(gait["walk"]), fmt4(gait["sprint"]),
           1 if ordered else 0, 1 if composition else 0,
           fmt1(preset["hearing"]) if preset else "None", fmt1(hearing_live),
           "PASS" if (not missing and ordered and composition and preset_ok) else "FAIL"))
    ctl = getattr(ctx["ctx_writes"], "items", [])
    res["summary"]["writes"] = ctl
    if missing:
        return finish(res, "FAIL", "missing_fields=%d" % len(missing))
    if not ordered:
        return finish(res, "FAIL", "gait_ladder_not_ordered")
    if composition is False:
        return finish(res, "FAIL", "walk_loudness_ne_composition")
    if not preset_ok:
        return finish(res, "FAIL", "preset_line_vs_live_hearing")
    return finish(res, "PASS")


# ------------------------------------------------------------- arm: M1 and M5
def real_walk_sample(ctx, arm, start_dist, timeout=2.0):
    """One real-verb walk step toward the threat. -> sample dict."""
    res = {"ok": False, "why": "", "sample": {}}
    threat, pawn = ctx["threat"], ctx["pawn"]
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        res["why"] = "settle_before=%s" % st
        return res
    eye, h, _e = eye_of(threat)
    # W24 changes 15 + 18: a static scan cannot tell "no navmesh on this
    # bearing" from "not yet". Attempt 8 measured the first case and attempt 9
    # the second (see floor_point_scan). meas_d is read live after the drop, so
    # the arm's geometry (D3 vs reach) is unchanged.
    p, err = yield from floor_point_scan(ctx, start_dist, timeout=30.0)
    if p is None:
        res["why"] = "placement: " + str(err)
        return res
    st, err = yield from drop_player(ctx, p)
    if st is None:
        res["why"] = "post_teleport: " + str(err)
        return res
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        res["why"] = "settle_after_teleport=%s" % st
        return res
    live_v, live_err = gaits(pawn)
    row = {"arm": arm, "start_dist": start_dist, "state_before": "wander",
           "live": live_v, "live_errors": live_err, "line": None, "line_loudness": None,
           "read_at": None, "meas_d": None, "state_after": None, "heard": None,
           "eye_h": h, "moved_cm": None}
    pl0 = xyz(pawn.get_actor_location())
    ok, err = move_input(pawn, (0.0, 0.0))
    if not ok:
        res["why"] = "move_input: " + err
        return res
    idx0 = len(LIVE.lines)
    t0 = time.time()
    line_hit = None
    while True:
        LIVE.pump()
        # The line is a bonus receipt: the chase-noise log is deduplicated on
        # loudness (GNCharacter.cpp:2945), so only the FIRST walk of a session prints.
        i, m = LIVE.find(RX_CHASE_NOISE, idx0)
        if m is not None:
            line_hit = (i, m)
            break
        s = state_of(threat)
        if s in ("stalk", "charge"):
            row["read_at"] = "promotion"
            break
        if time.time() - t0 > timeout:
            row["read_at"] = "timeout"
            break
        eye2, _h2, _e2 = eye_of(threat)
        move_input(pawn, unit_xy(xyz(pawn.get_actor_location()), eye2), 1.0)
        yield
    LIVE.pump()
    eye2, _h2, _e2 = eye_of(threat)
    row["meas_d"] = d3(eye2, xyz(pawn.get_actor_location()))
    st_after, dt2 = yield from wait_state(threat, ("stalk", "charge", "attack"), 1.0)
    row["state_after"] = st_after
    row["heard"] = 1 if st_after in ("stalk", "charge") else 0
    # W24 changes 8 + 12: state_of() reads the LIVE object, while the [GNLog]
    # line reaches the -abslog file LATER -- so the loop can break on
    # `promotion` before the chase-noise line has been flushed, and an existing
    # line is then read as absent. Measured twice:
    #   attempt 6: line `chase noise gait=walk loudness=0.4125 sprintMult=3.00`
    #     at gap19_pie_20261210-214105.log.copy:4038, verdict 27 ms later at
    #     :4051 with line_loudness=None;
    #   attempt 7: the same, at gap19_pie_20261210-221041.log.copy:4006 vs
    #     :4019 -- change 8's single re-find sat BEFORE the wait_state() pump
    #     and still raced the flush.
    # Retry at COMPOSITION time, bounded to 2.0 s: late logging is a flush
    # latency, not an absent stimulus, and the line is required by matrix
    # section 9's pass bar. No verdict semantics change.
    t_line = time.time()
    while line_hit is None and time.time() - t_line < 2.0:
        LIVE.pump()
        i, m = LIVE.find(RX_CHASE_NOISE, idx0)
        if m is not None:
            line_hit = (i, m)
            break
        yield
    if line_hit is not None:
        row["read_at"] = "line"
        row["line"] = LIVE.lines[line_hit[0]].strip()[:240]
        row["line_loudness"] = float(line_hit[1].group(2))
        row["gait"] = line_hit[1].group(1)
        row["meas_d"] = d3(eye2, xyz(pawn.get_actor_location()))
    # W24 change 21: a walk step that never happened is an ENVIRONMENT
    # precondition failure, not a hearing verdict. Attempt 11's session A2 ran
    # on a partially-built mesh (full bake landed 18:28:19, :5153): the placement
    # projection succeeded (meas_d=1145.2) but the pawn's 200 cm floor probe
    # read "nav snap refused reason=no-polygon-in-slab desired_z=118.0"
    # (gap19_pie_20261210-233009.log.copy:4304) and the pawn did not move, so no
    # chase-noise line was ever produced (:4306 line_loudness=None, heard=0,
    # read_at=timeout) and M5 returned FAIL walk_not_stalk (:4307). Discriminate
    # by measured displacement: pawn did NOT move -> VOID (precondition absent);
    # pawn DID move but no line -> the row is kept and the arm FAILs as before.
    pl1 = xyz(pawn.get_actor_location())
    row["moved_cm"] = dxy(pl0, pl1)
    if (line_hit is None and row["state_after"] not in ("stalk", "charge")
            and row["moved_cm"] < 20.0):
        res["ok"] = False
        res["why"] = ("no_walk_step (pawn moved %.1f cm, line=none, heard=0, "
                      "read_at=%s -- movement gated by navmesh/floor probe, "
                      "not a hearing verdict)" % (row["moved_cm"], row["read_at"]))
        res["sample"] = row
        return res
    # Leave the neighbourhood at once: a Stalk walks to the stale noise point.
    corner, cdist, cerr = safe_corner(ctx, 4500.0)
    if corner is not None:
        yield from drop_player(ctx, corner)
    else:
        out("%s WARN no safe corner (%s)" % (arm, cerr))
    res["ok"] = True
    res["sample"] = row
    return res


def arm_m1(ctx):
    res = new_res("M1")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    # W24 change 13: the nominal 700 cm point is nav-projected toward the player
    # and can land off the park's baked mesh (attempt 7: both projection boxes
    # returned None -- gap19_pie_20261210-221041.log.copy:3807
    # "M1 VERDICT VOID reason=placement: None"), while the same call at 1000 cm
    # worked in the same session ("meas_d=1127.7"). Walk the bracket instead of
    # VOIDing on one unlucky projection: 700 / 850 / 1000 are all inside the
    # matrix's 300 .. 0.75 x reach = 1237 cm window for reach = 1650.
    got = {"ok": False, "why": "not_attempted"}
    for start_d in (700.0, 850.0, 1000.0):
        got = yield from real_walk_sample(ctx, "M1", start_d)
        if got["ok"]:
            break
        out("M1 placement retry: start_d=%.0f failed (%s)" % (start_d, got["why"]))
        if not str(got["why"]).startswith("placement"):
            break
    if not got["ok"]:
        return finish(res, "VOID", got["why"])
    row = got["sample"]
    res["samples"].append(row)
    h = ctx["eye_h"]
    if row["live"].get("walk") is None:
        return finish(res, "VOID", "walk_loudness_unreadable: %s"
                      % row["live_errors"].get("walk"))
    reach = h["hearing_range"] * row["live"]["walk"]
    loud_ok = (row["line_loudness"] is not None
               and abs(row["line_loudness"] - row["live"]["walk"]) <= 1e-4)
    d_ok = row["meas_d"] is not None and 300.0 <= row["meas_d"] <= 0.75 * reach
    verdict = "PASS" if (loud_ok and d_ok and row["heard"] == 1) else "FAIL"
    out("M1 sample=0 start_d=%.0f meas_d=%.1f moved=%.1f reach=%.1f line_loudness=%s "
        "live_loudness=%s state_before=%s state_after=%s heard=%d read_at=%s -> %s"
        % (row["start_dist"], row["meas_d"], row["moved_cm"], reach, fmt4(row["line_loudness"]),
           fmt4(row["live"]["walk"]), row["state_before"], row["state_after"],
           row["heard"], row["read_at"], verdict))
    res["summary"] = {"reach": reach, "loudness_ok": loud_ok, "dist_ok": d_ok,
                      "line_present": row["line_loudness"] is not None,
                      "hear": row["heard"]}
    if row["line_loudness"] is None:
        return finish(res, "FAIL", "no_chase_noise_line")
    return finish(res, verdict, "" if verdict == "PASS" else "control_failed")


def arm_m5(ctx):
    res = new_res("M5")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    got = yield from real_walk_sample(ctx, "M5", 1000.0)
    if not got["ok"]:
        return finish(res, "VOID", got["why"])
    row = got["sample"]
    res["samples"].append(row)
    h = ctx["eye_h"]
    if row["live"].get("walk") is None:
        return finish(res, "VOID", "walk_loudness_unreadable: %s"
                      % row["live_errors"].get("walk"))
    reach = h["hearing_range"] * row["live"]["walk"]
    loud_ok = (row["line_loudness"] is not None
               and abs(row["line_loudness"] - row["live"]["walk"]) <= 1e-4)
    d_ok = row["meas_d"] is not None and 300.0 <= row["meas_d"] <= reach - 100.0
    no_charge = row["state_after"] in ("stalk", None)
    verdict = "PASS" if (loud_ok and d_ok and row["heard"] == 1 and no_charge) else "FAIL"
    out("M5 sample=0 start_d=%.0f meas_d=%.1f moved=%.1f reach=%.1f line_loudness=%s "
        "live_loudness=%s state_before=%s state_after=%s heard=%d read_at=%s -> %s"
        % (row["start_dist"], row["meas_d"], row["moved_cm"], reach, fmt4(row["line_loudness"]),
           fmt4(row["live"]["walk"]), row["state_before"], row["state_after"],
           row["heard"], row["read_at"], verdict))
    res["summary"] = {"reach": reach, "loudness_ok": loud_ok, "dist_ok": d_ok,
                      "line_present": row["line_loudness"] is not None,
                      "hear": row["heard"], "no_charge": no_charge,
                      "moved_cm": row["moved_cm"]}
    if verdict == "PASS":
        return finish(res, "PASS", "")
    if row["line_loudness"] is None:
        return finish(res, "FAIL", "no_chase_noise_line")
    return finish(res, "FAIL", "walk_not_stalk")


# ------------------------------------------------------- arm: M2 / M3 boundary
def boundary_arm(ctx, arm, kind, writes_obj):
    """kind: 'walk' | 'sprint'. -> result dict. Caller supplies the write object."""
    res = new_res(arm)
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    loud = live_v[kind]
    if loud is None:
        return finish(res, "VOID", "loudness_unreadable: " + str(live_err.get(kind)))
    reach = h["hearing_range"] * loud
    # Pin the listener's eye: the engine evaluates D3 at the sense digest, and a
    # wandering threat would smear a 25 cm bracket by up to ~85 cm.
    pin_ok = True
    for name in ("wander_speed", "stalk_speed", "charge_speed"):
        ok, _err = writes_obj.set(threat, name, 0.0,
                                  "%s: pin the listener for an exact D3" % arm)
        pin_ok = pin_ok and ok
    if not pin_ok:
        writes_obj.restore_all(threat)
        return finish(res, "VOID", "speed_pin_failed")
    # Shorten the reset ladder for THIS arm only; restored before M6b/M7c measure it.
    if arm == "M2":
        ok, _err = writes_obj.set(threat, "stalk_give_up_time", 1.0,
                                  "M2: reset cost only")
        if not ok:
            out("M2 reset write failed -- natural %.1f s per sample"
                % h["stalk_give_up_time"])
    else:
        ok, _err = writes_obj.set(threat, "charge_timeout", 2.0, "M3: reset cost only")
        if not ok:
            writes_obj.restore_all(threat)
            return finish(res, "VOID", "charge_timeout_write_failed (a 12 s charge "
                          "from 4500 cm reaches the player before the timeout)")
    mode = ctx["heard_mode"]
    near = scored = mism = 0
    heard_n = exp_n = 0
    bracket_lo = bracket_hi = 0
    samples = []
    for rep in range(ctx.get("repeats", 1)):
        for off in OFFSETS:
            if not session_alive(ctx):
                break
            st, dt = yield from settle_wander(ctx, 18.0)
            if st != "wander":
                out("%s sample skip: pre_state=%s" % (arm, st))
                continue
            if mode == "sense":
                ok, dt, names = yield from wait_heard_clear(ctx, 7.0)
                if not ok:
                    out("%s sample skip: stimulus_not_cleared names=%s" % (arm, names))
                    continue
            dist = reach + off
            if dist < 300.0:
                continue
            p = probe_point(ctx, dist)
            meas = d3(eye_of(threat)[0], p)
            sb = state_of(threat)
            ok, err = emit(ctx["world"], p, loud, pawn, "gap19_%s_%d_%d" % (arm, rep, len(samples)))
            if not ok:
                out("%s EMIT FAILED %s" % (arm, err))
                writes_obj.restore_all(threat)
                return finish(res, "VOID", "emit: " + str(err))
            heard, hdt, how = yield from wait_heard(ctx, mode, 0.9)
            if heard is None:
                writes_obj.restore_all(threat)
                return finish(res, "VOID", "observable_lost: " + how)
            sa = state_of(threat)
            pred = 1 if meas <= reach else 0
            is_near = abs(meas - reach) <= TOL_CM
            row = {"rep": rep, "off": off, "meas_d": meas, "reach": reach,
                   "predicted": pred, "heard": 1 if heard else 0, "near": 1 if is_near else 0,
                   "state_before": sb, "state_after": sa, "how": how,
                   "loudness": loud, "kind": kind}
            samples.append(row)
            if is_near:
                near += 1
            else:
                scored += 1
                exp_n += pred
                heard_n += row["heard"]
                if pred != row["heard"]:
                    mism += 1
                if row["heard"] and meas <= reach:
                    bracket_lo = 1
                if (not row["heard"]) and meas >= reach:
                    bracket_hi = 1
            out("%s sample=%d rep=%d req_d=%.1f meas_d=%.1f reach=%.1f predicted=%d "
                "heard=%d near=%d state_before=%s state_after=%s how=%s -> %s"
                % (arm, len(samples) - 1, rep, dist, meas, reach, pred, row["heard"],
                   row["near"], sb, sa, how,
                   "PASS" if (is_near or pred == row["heard"]) else "FAIL"))
    res["samples"] = samples
    res["summary"] = {"reach": reach, "loudness": loud, "kind": kind,
                      "samples": len(samples), "scored": scored, "near": near,
                      "expected_heard": exp_n, "actual_heard": heard_n,
                      "mismatches": mism, "bracket_lo": bracket_lo,
                      "bracket_hi": bracket_hi, "heard_mode": mode}
    bad = writes_obj.restore_all(threat)
    out("%s restore_bad=%d" % (arm, bad))
    if samples and scored == 0:
        return finish(res, "VOID", "only_near_samples")
    if not samples:
        return finish(res, "VOID", "no_samples")
    verdict = "PASS" if (mism == 0 and bracket_lo and bracket_hi and bad == 0) else "FAIL"
    if bad:
        verdict = "FAIL"
    out("%s SUMMARY samples=%d scored=%d near=%d expected_heard=%d actual_heard=%d "
        "mismatches=%d bracket_lo=%d bracket_hi=%d -> %s"
        % (arm, len(samples), scored, near, exp_n, heard_n, mism,
           bracket_lo, bracket_hi, verdict))
    return finish(res, verdict, "" if verdict == "PASS" else "boundary_mismatch")


def arm_m2(ctx):
    return (yield from boundary_arm(ctx, "M2", "walk", ctx["m2_writes"]))


def arm_m3(ctx):
    return (yield from boundary_arm(ctx, "M3", "sprint", ctx["m3_writes"]))


# ----------------------------------------------------------------- arm: M4
def trace(world, a, b, ignore):
    """-> (hit|None, actor_name, error).

    W24 change 21 (supersedes change 9). Attempts 10/11 VOIDed M4 on the first
    bearing with "line_trace_single None; kismet: AttributeError: module
    'unreal' has no attribute 'KismetSystemLibrary'"
    (gap19_pie_20261210-230310.log.copy:5104,
    gap19_pie_20261210-233009.log.copy:5133). Two driver mistakes, both proven:

      1. `unreal.KismetSystemLibrary` does not exist in Python. The engine
         class is UKismetSystemLibrary but `UCLASS(meta=(ScriptName=
         "SystemLibrary"))` (KismetSystemLibrary.h:101-102) renames its Python
         binding to `unreal.SystemLibrary` -- the SAME object called on the
         line above; `LineTraceSingle` is its UFUNCTION at :1270.
      2. `unreal.SystemLibrary.line_trace_single` returns a BARE FHitResult on
         a hit and None on a miss in this build -- measured in this repo:
         `_staging/build/art_pass_factory_v2.py:2157-2192` ("returns a bare
         HitResult on a hit and None on a miss -- NOT a (bool, HitResult)
         tuple") and `_staging/build/levelL_fix.py:27,86-100`. Change 9
         required a tuple, so the very first clear bearing (None = miss)
         became a trace_error that VOIDed the arm.

    The channel is `ECC_VISIBILITY`, the non-deprecated name of the same
    value as TRACE_TYPE_QUERY1 (attempt 8 logged the deprecation:
    "Use 'TraceTypeQuery.ECC_VISIBILITY'"). Return shapes handled: None ->
    miss; bare FHitResult -> hit iff blocking_hit, actor from `hit_actor`
    (property) or get_actor(); (bool, FHitResult) -> legacy tuple shape.
    """
    try:
        chan = getattr(unreal.TraceTypeQuery, "ECC_VISIBILITY")
    except AttributeError:
        chan = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
    args = (world, unreal.Vector(float(a[0]), float(a[1]), float(a[2])),
            unreal.Vector(float(b[0]), float(b[1]), float(b[2])),
            chan, True, list(ignore), unreal.DrawDebugTrace.NONE, True)
    try:
        res = unreal.SystemLibrary.line_trace_single(*args)
    except Exception as exc:                              # noqa: BLE001
        return None, None, "SystemLibrary.line_trace_single: %s: %s" % (
            type(exc).__name__, str(exc)[:200])
    if res is None:
        return False, None, None
    hit = False
    hr = None
    if isinstance(res, (tuple, list)):
        if len(res) < 1:
            return False, None, None
        hit = bool(res[0])
        hr = res[1] if len(res) > 1 else None
    else:
        hr = res
        try:
            hit = bool(hr.blocking_hit)
        except Exception:                                 # noqa: BLE001
            try:
                hit = bool(hr.get_editor_property("blocking_hit"))
            except Exception:                             # noqa: BLE001
                hit = True
    actor = None
    if hit:
        if hr is None:
            actor = "hit_no_actor"
        else:
            act = None
            try:
                if hasattr(hr, "get_actor"):
                    act = hr.get_actor()
            except Exception:                             # noqa: BLE001
                act = None
            if act is None:
                try:
                    act = hr.hit_actor
                except Exception:                         # noqa: BLE001
                    act = None
            if act is None:
                try:
                    act = hr.get_editor_property("hit_actor")
                except Exception:                         # noqa: BLE001
                    act = None
            try:
                actor = str(act.get_name()) if act is not None else "hit_no_actor"
            except Exception:                             # noqa: BLE001
                actor = "hit_unreadable"
    return hit, actor, None


def arm_m4(ctx):
    res = new_res("M4")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    loud = live_v["walk"]
    if loud is None:
        return finish(res, "VOID", "loudness_unreadable: " + str(live_err.get("walk")))
    reach = h["hearing_range"] * loud
    w = ctx["m4_writes"]
    pin_ok = True
    for name in ("wander_speed", "stalk_speed", "charge_speed"):
        ok, _err = w.set(threat, name, 0.0, "M4: pin the listener for an exact D3")
        pin_ok = pin_ok and ok
    if not pin_ok:
        w.restore_all(threat)
        return finish(res, "VOID", "speed_pin_failed")
    w.set(threat, "stalk_give_up_time", 1.0, "M4: reset cost only")
    eye, _e, _x = eye_of(threat)
    ignore = [threat, pawn]
    # W26 change: the probe is a RING-PLUS-LADDER, not a single 1000 cm ring.
    # Attempt 15 measured an open spot where 36/36 bearings at 1000 cm cleared
    # at eye height (blocked=0 clear=36 -> VOID), while attempt 13 from a
    # different wander spot found 8/36 blocked. So: (1) the 36 uniform
    # bearings are supplemented with rays toward the level's StaticMeshActors
    # within 2100 cm XY of the eye (deterministic, live actor positions, no
    # hardcoded coordinates); (2) if the 1000 cm ring finds no blocker, the
    # same directions are re-probed at rmax = min(1400, 0.85*reach) and then
    # 700 / 500 cm -- every radius is inside the hearing reach (1650 cm at
    # walk loudness) so the "heard" expectation is unchanged, and
    # meas_d is still read live.
    dirs = []
    for i in range(36):
        ang = 2.0 * math.pi * i / 36.0
        dirs.append((math.cos(ang), math.sin(ang), round(math.degrees(ang), 1)))
    seen_deg = set()
    added = 0
    for a in all_of_class(ctx["world"], "StaticMeshActor"):
        if not valid(a):
            continue
        try:
            loc = xyz(a.get_actor_location())
        except Exception:                                 # noqa: BLE001
            continue
        dx = loc[0] - eye[0]
        dy = loc[1] - eye[1]
        dd = math.hypot(dx, dy)
        if dd < 1.0 or dd > 2100.0:
            continue
        deg = round(math.degrees(math.atan2(dy, dx)), 1)
        if deg in seen_deg:
            continue
        seen_deg.add(deg)
        dirs.append((dx / dd, dy / dd, deg))
        added += 1
        if added >= 90:
            break
    rmax = min(1400.0, 0.85 * reach)
    ladder = [1000.0] + [r for r in (rmax, 700.0, 500.0)
                         if r < 995.0 or r > 1005.0]
    blocked, clear1000, terr = [], [], []
    ring_n = 0
    tried = []
    for rad in ladder:
        tried.append(rad)
        for (ux, uy, deg) in dirs:
            p = (eye[0] + ux * rad, eye[1] + uy * rad, eye[2])
            hit, actor, err = trace(ctx["world"], eye, p, ignore)
            if err is not None:
                terr.append(err)
                continue
            rec = {"bearing_deg": deg, "point": p, "radius": rad,
                   "hit": bool(hit), "actor": actor}
            if rad == 1000.0:
                ring_n += 1
                if not hit:
                    clear1000.append(rec)
            if hit:
                blocked.append(rec)
        if blocked:
            break
    clear = clear1000
    if blocked and not clear:
        # a fully blocked 1000 cm ring: take the clear point from rmax
        rad = rmax
        for (ux, uy, deg) in dirs:
            p = (eye[0] + ux * rad, eye[1] + uy * rad, eye[2])
            hit, actor, err = trace(ctx["world"], eye, p, ignore)
            if err is None and not hit:
                clear.append({"bearing_deg": deg, "point": p, "radius": rad,
                              "hit": False, "actor": None})
    if terr:
        w.restore_all(threat)
        return finish(res, "VOID", "trace_error: " + terr[0])
    out("M4 probe bearings=%d (36 ring + %d actor rays) ring1000=%d blocked=%d "
        "clear=%d radii_tried=%s" % (len(dirs), added, ring_n, len(blocked),
                                     len(clear),
                                     ",".join("%.0f" % r for r in tried)))
    if not blocked or not clear:
        w.restore_all(threat)
        return finish(res, "VOID", "no_blocker_found(blocked=%d clear=%d)"
                      % (len(blocked), len(clear)))
    blk, clr = blocked[0], clear[0]

    def prove(rec):
        n = 0
        for _ in range(5):
            hit, _a, err = trace(ctx["world"], eye, rec["point"], ignore)
            if err is None and hit:
                n += 1
        return n

    blk_n = prove(blk)
    clr_n = prove(clr)
    out("M4 blocker hit=%s blocked=%d/5 clear=%d/5 bearing_blocked=%.1f "
        "bearing_clear=%.1f" % (blk["actor"], blk_n, clr_n,
                                blk["bearing_deg"], clr["bearing_deg"]))
    if blk_n != 5 or clr_n != 0:
        w.restore_all(threat)
        return finish(res, "VOID", "blocker_not_deterministic(blocked=%d clear=%d)"
                      % (blk_n, clr_n))
    mode = ctx["heard_mode"]
    samples = []
    for rep in range(5):
        for kind, rec in (("clear", clr), ("blocked", blk)):
            if not session_alive(ctx):
                break
            st, dt = yield from settle_wander(ctx, 18.0)
            if st != "wander":
                out("M4 sample skip: pre_state=%s" % st)
                continue
            if mode == "sense":
                ok, dt, names = yield from wait_heard_clear(ctx, 7.0)
                if not ok:
                    out("M4 sample skip: not cleared names=%s" % names)
                    continue
            meas = d3(eye_of(threat)[0], rec["point"])
            ok, err = emit(ctx["world"], rec["point"], loud, pawn,
                           "gap19_M4_%d_%s" % (rep, kind))
            if not ok:
                w.restore_all(threat)
                return finish(res, "VOID", "emit: " + str(err))
            heard, hdt, how = yield from wait_heard(ctx, mode, 0.9)
            if heard is None:
                w.restore_all(threat)
                return finish(res, "VOID", "observable_lost: " + how)
            row = {"rep": rep, "kind": kind, "meas_d": meas, "reach": reach,
                   "heard": 1 if heard else 0, "how": how,
                   "state_after": state_of(threat)}
            samples.append(row)
            out("M4 sample=%d kind=%s req_d=1000.0 meas_d=%.1f reach=%.1f heard=%d "
                "how=%s state_after=%s -> %s"
                % (len(samples) - 1, kind, meas, reach, row["heard"], how,
                   row["state_after"], "PASS" if heard else "FAIL"))
    bad = w.restore_all(threat)
    heard_kinds = {"clear": [s["heard"] for s in samples if s["kind"] == "clear"],
                   "blocked": [s["heard"] for s in samples if s["kind"] == "blocked"]}
    clear_all = bool(heard_kinds["clear"]) and all(heard_kinds["clear"])
    block_all = bool(heard_kinds["blocked"]) and all(heard_kinds["blocked"])
    res["samples"] = samples
    res["summary"] = {"blocker": blk, "clear": clr, "blocked_traces": blk_n,
                      "clear_traces": clr_n, "reach": reach, "loudness": loud,
                      "clear_heard": heard_kinds["clear"],
                      "blocked_heard": heard_kinds["blocked"], "restore_bad": bad}
    verdict = ("PASS" if (clear_all and block_all and bad == 0) else "FAIL")
    out("M4 SUMMARY pairs=%d clear_heard=%d blocked_heard=%d blocked_traces=%d "
        "clear_traces=%d -> %s"
        % (len(samples) // 2, sum(heard_kinds["clear"]), sum(heard_kinds["blocked"]),
           blk_n, clr_n, verdict))
    return finish(res, verdict, "" if verdict == "PASS" else "occlusion_changed_the_gate")


# ----------------------------------------------------------------- arm: M6a
STALK_ACCEPT_CM = 440.0   # StalkAcceptanceRadius, GNThreat.h:65 (logged accept=440.0cm)


def rot_xy(u, deg):
    a = math.radians(deg)
    return (u[0] * math.cos(a) - u[1] * math.sin(a),
            u[0] * math.sin(a) + u[1] * math.cos(a))


def latest_wander_req():
    """(dest, dist) of the newest move-request line, when it is a Wander leg."""
    cur = len(LIVE.lines) - 1
    while cur >= 0:
        m = RX_MOVE_REQ.search(LIVE.lines[cur])
        if m is not None:
            if m.group(1).lower() == "wander":
                return ((float(m.group(3)), float(m.group(4)), float(m.group(5))),
                        float(m.group(6)))
            return None, None
        cur -= 1
    return None, None


def m6a_place_w1(ctx, eye0, dest, r, ss, giveup, walk_reach):
    """W1 for M6A(b) -- see arm_m6a. Returns (point, info) or (None, None).

    The threat finishes its current Wander leg at `dest`, then (idle) issues
    the Stalk request to W1 and walks it at StalkSpeed, stopping within
    StalkAcceptanceRadius (440 cm) of W1 and going idle -- that idle is what
    lets the next request (to the crouch point W2) be issued
    (GNThreat.cpp:2328-2338). Measured attempt 13: the threat keeps moving at
    StalkSpeed once promoted (2409 cm in 10.715 s = 4.08 s x 170 + 6.64 s x
    260), so the remaining leg takes r/ss. Estimate arrival from Stalk entry
    = (r + max(0, |dest-W1| - 440)) / ss and accept only when it fits inside
    0.74 x StalkGiveUpTime (10.36 s of 14 s). W1 itself must be heard as a
    walk: 3D <= 0.9 x HearingRange x walk.
    """
    u0 = unit_xy(eye0, dest)
    # W26 change: the ladder now reaches 1400 cm (0.9 x walk reach 1485 still
    # bounds dist_eye) and is ordered from the LARGEST feasible L down: along
    # the eye->dest line the remaining Stalk travel is d = r - L, so the
    # largest L minimises est = (2r - L - 440) / ss. With L <= 1400 and the
    # bar at 0.82 x giveup (11.48 s) every r <= ~2410 cm is plannable, and r
    # shrinks at 170 cm/s while the threat walks its leg, so the plan loop
    # below always reaches a plannable r within ~7 s of a fresh leg.
    lmax = min(1400.0, r - 620.0)
    radii = []
    L = lmax
    while L >= 250.0:
        radii.append(L)
        L -= 100.0
    for extra in (r + 700.0, r + 900.0):
        if 250.0 <= extra <= 1400.0:
            radii.append(extra)
    for L in radii:
        for deg in (0.0, 20.0, -20.0, 40.0, -40.0, 60.0, -60.0, 90.0, -90.0,
                    120.0, -120.0, 150.0, -150.0, 180.0):
            u = rot_xy(u0, deg)
            cand, _err = floor_point(ctx, eye0[0] + u[0] * L,
                                     eye0[1] + u[1] * L)
            if cand is None:
                continue
            dist_eye = d3(eye0, cand)
            if dist_eye > 0.9 * walk_reach:
                continue
            d = dxy(cand, dest)
            if d < 620.0:
                continue
            est = (r + max(0.0, d - STALK_ACCEPT_CM)) / ss
            if est > 0.82 * giveup:
                continue
            return cand, {"L": L, "deg": deg, "d_dest": d, "est_s": est,
                          "dist_eye": dist_eye}
    return None, None


def m6a_place_w2(ctx, eye2, w1, crouch_reach):
    """W2 for M6A(b): a nav floor point INSIDE the crouch reach
    (HearingRange x crouch = 742 cm; placed <= 0.75 x that) and >= 800 cm
    from W1, on the bearing that continues away from W1 (the threat's first
    Stalk leg ends near W1, so the retarget is a fresh walk of its own)."""
    back = unit_xy(w1, eye2)
    for L in (430.0, 380.0, 330.0, 280.0, 230.0, 180.0):
        for deg in (0.0, 30.0, -30.0, 60.0, -60.0, 90.0, -90.0,
                    120.0, -120.0, 150.0, -150.0, 180.0):
            u = rot_xy(back, deg)
            cand, _err = floor_point(ctx, eye2[0] + u[0] * L,
                                     eye2[1] + u[1] * L)
            if cand is None:
                continue
            if d3(eye2, cand) > 0.75 * crouch_reach:
                continue
            if dxy(cand, w1) < 800.0:
                continue
            return cand
    return None


def arm_m6a(ctx):
    res = new_res("M6A")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    crouch = live_v["crouch"]
    walk = live_v["walk"]
    if crouch is None or walk is None:
        return finish(res, "VOID", "loudness_unreadable: %s" % (live_err,))
    mode = ctx["heard_mode"]
    # (a) a crouch is heard but does not promote out of Wander
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state=%s" % st)
    if mode == "sense":
        yield from wait_heard_clear(ctx, 7.0)
    dist = min(500.0, 0.6 * h["hearing_range"] * crouch)
    p = probe_point(ctx, dist)
    meas = d3(eye_of(threat)[0], p)
    ok, err = emit(ctx["world"], p, crouch, pawn, "gap19_M6A_a")
    if not ok:
        return finish(res, "VOID", "emit: " + str(err))
    heard_a, dta, howa = yield from wait_heard(ctx, mode, 0.9)
    if heard_a is None:
        return finish(res, "VOID", "observable_lost: " + howa)
    yield from C.wait(0.25)
    st_a = state_of(threat)
    loud_ok_a = crouch < ctx["eye_h"]["stalk_hearing_threshold"]
    a_pass = (st_a == "wander")
    heard_note = "heard" if heard_a else "unheard"
    out("M6A a req_d=%.1f meas_d=%.1f loudness=%s stalk_thr=%s state_before=wander "
        "state_after=%s %s -> %s"
        % (dist, meas, fmt4(crouch), fmt4(h["stalk_hearing_threshold"]), st_a,
           heard_note, "PASS" if (a_pass and loud_ok_a) else "FAIL"))
    # (b) an already-Stalk threat creeps to a crouch: the crouch is heard,
    # refreshes the tracked noise location, and the next Stalk move request
    # -- issued only when the path is idle (GNThreat.cpp:2328-2338) -- targets
    # the crouch point.
    #
    # W24 change 23: attempt 13 FAILed this half on two instrument defects
    # (gap19_pie_20261217-090416.log.copy; M6A SUMMARY no_promote=1 retarget=0):
    #  1) W2 was placed 900 cm horizontally from the eye (3D ~1110 cm). The
    #     crouch is audible only to HearingRange x loudness = 4000 x 0.1856 =
    #     742 cm (M2/M3 measured the same binary gate at 1650/4950 for walk/
    #     sprint), so the crouch was never heard and never tracked.
    #  2) OnPerceptionUpdated only refreshes the tracking (GNThreat.cpp:2142-
    #     2154); the Stalk request waits for bMoveIdle, and Stalk gives up at
    #     StateTimer > StalkGiveUpTime = 14 s counted from Stalk ENTRY
    #     (GNThreat.cpp:2614; a newer noise does not reset it). The walk was
    #     emitted mid-wander-leg: 6.6 s of leg left, then the request pointed
    #     2216 cm away (8.5 s at 260 cm/s), so the give-up fired at 14.0 s
    #     before the threat ever went idle in Stalk.
    # The protocol below: wait (bounded) for a Wander leg whose remaining
    # distance r fits the Stalk window; put W1 inside the walk reach on a
    # point chosen so that (r + max(0, |dest-W1| - 440)) / 260 <= 0.74 x 14 s
    # (440 = StalkAcceptanceRadius, GNThreat.h:65); emit the walk at W1; when
    # the Stalk request to W1 appears, emit the crouch at W2 placed INSIDE
    # the crouch reach and >= 800 cm from W1; the retarget arrives once he
    # reaches W1 and goes idle.
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state_b=%s" % st)
    if mode == "sense":
        yield from wait_heard_clear(ctx, 7.0)
    walk_reach = h["hearing_range"] * walk
    crouch_reach = h["hearing_range"] * crouch
    giveup = h["stalk_give_up_time"]
    ss, sserr = prop(threat, "stalk_speed")
    ss = float(ss) if ss is not MISSING else 260.0
    # W26 change: the wait is bounded to 20 s (attempt 14 waited 90 s, the
    # night clock reached CHASE_1 at 80 s and the idle player was killed; a
    # plan is reachable within ~8 s of any fresh leg because r shrinks while
    # the threat walks at 170 cm/s).
    t_plan = time.time()
    w1 = None
    pinfo = None
    plan_r = None
    dest = None
    while time.time() - t_plan < 20.0:
        LIVE.pump()
        dest, _wdist = latest_wander_req()
        if dest is not None and state_of(threat) == "wander":
            eye0, _eh0, _ee0 = eye_of(threat)
            r = dxy(eye0, dest)
            w1, pinfo = m6a_place_w1(ctx, eye0, dest, r, ss, giveup, walk_reach)
            if w1 is not None:
                plan_r = r
                break
        yield from C.wait(0.1)
    if w1 is None:
        return finish(res, "VOID", "no_plan_within_20s (stalk_speed=%s err=%s "
                      "dest=%s state=%s)" % (ss, sserr, dest, state_of(threat)))
    out("M6A b plan r=%.0fcm stalk_speed=%.0f w1=(%.0f,%.0f,%.0f) L=%.0f deg=%.0f "
        "d_dest=%.0f dist_eye=%.0f est=%.1fs giveup=%.0f walk_reach=%.0f "
        "crouch_reach=%.0f"
        % (plan_r, ss, w1[0], w1[1], w1[2], pinfo["L"], pinfo["deg"],
           pinfo["d_dest"], pinfo["dist_eye"], pinfo["est_s"], giveup,
           walk_reach, crouch_reach))
    idx_req = len(LIVE.lines)      # before the emission: no Stalk request is missed
    ok, err = emit(ctx["world"], w1, walk, pawn, "gap19_M6A_b1")
    if not ok:
        return finish(res, "VOID", "emit_b1: " + str(err))
    heard_b, dtb, howb = yield from wait_heard(ctx, mode, 0.9)
    if heard_b is None:
        return finish(res, "VOID", "observable_lost_b: " + howb)
    if not heard_b:
        return finish(res, "FAIL", "walk_at_%d_unheard" % int(pinfo["dist_eye"]))
    st, dts = yield from wait_state(threat, ("stalk",), 1.2)
    if st != "stalk":
        return finish(res, "FAIL", "walk_did_not_stalk(state=%s)" % st)
    req1 = None
    t0 = time.time()
    while time.time() - t0 < 12.0:
        LIVE.pump()
        hit = find_move_request(idx_req, "stalk", w1, 150.0)
        if hit is not None:
            hit["dev"] = dxy(hit["dest"], w1)
            req1 = hit
            break
        if state_of(threat) not in ("stalk", None):
            break
        yield
    if req1 is None:
        return finish(res, "VOID", "no_retarget_to_w1")
    out("M6A b w1=(%.0f,%.0f,%.0f) request_dev=%.1fcm line=%s"
        % (w1[0], w1[1], w1[2], req1["dev"], req1["line"]))
    # W2: inside the crouch reach, >= 800 cm from W1, placed away from W1.
    eye2, _e3, _x2 = eye_of(threat)
    w2 = m6a_place_w2(ctx, eye2, w1, crouch_reach)
    if w2 is None:
        return finish(res, "VOID", "no_w2_bearing")
    idx_c = len(LIVE.lines)
    ok, err = emit(ctx["world"], w2, crouch, pawn, "gap19_M6A_b2")
    if not ok:
        return finish(res, "VOID", "emit_b2: " + str(err))
    req2 = None
    t0 = time.time()
    while time.time() - t0 < 12.0:
        LIVE.pump()
        hit = find_move_request(idx_c, "stalk", w2, 150.0)
        if hit is not None:
            hit["dev"] = dxy(hit["dest"], w2)
            req2 = hit
            break
        if state_of(threat) not in ("stalk", None):
            break
        yield
    st_end = state_of(threat)
    b_pass = req2 is not None and st_end in ("stalk", None)
    out("M6A b w2=(%.0f,%.0f,%.0f) w2_dist=%.0f/%.0f w2_from_w1=%.0f w2_dev=%s "
        "state_end=%s -> %s"
        % (w2[0], w2[1], w2[2], d3(eye2, w2), crouch_reach, dxy(w2, w1),
           ("%.1f" % req2["dev"]) if req2 else "None",
           st_end, "PASS" if b_pass else "FAIL"))
    res["samples"] = [{"part": "a", "meas_d": meas, "loudness": crouch,
                       "state_after": st_a, "heard": 1 if heard_a else 0},
                      {"part": "b", "w1": w1, "w2": w2, "req1": req1, "req2": req2,
                       "state_end": st_end, "plan": pinfo, "plan_r": plan_r,
                       "w2_dist": d3(eye2, w2), "crouch_reach": crouch_reach}]
    res["summary"] = {"crouch": crouch, "walk": walk,
                      "stalk_threshold": h["stalk_hearing_threshold"],
                      "a_pass": a_pass, "loud_ok_a": loud_ok_a, "b_pass": b_pass,
                      "plan_r": plan_r,
                      "plan_est_s": pinfo["est_s"] if pinfo else None,
                      "w2_dist": d3(eye2, w2), "crouch_reach": crouch_reach}
    verdict = "PASS" if (a_pass and loud_ok_a and b_pass) else "FAIL"
    out("M6A SUMMARY crouch=%s stalk_thr=%s no_promote=%d retarget=%d -> %s"
        % (fmt4(crouch), fmt4(h["stalk_hearing_threshold"]),
           1 if a_pass and loud_ok_a else 0, 1 if b_pass else 0, verdict))
    return finish(res, verdict, "" if verdict == "PASS" else "tracking_contract")


# ----------------------------------------------------------------- arm: M6b
def arm_m6b(ctx):
    res = new_res("M6B")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    sprint, crouch = live_v["sprint"], live_v["crouch"]
    if sprint is None or crouch is None:
        return finish(res, "VOID", "loudness_unreadable")
    mode = ctx["heard_mode"]
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state=%s" % st)
    if mode == "sense":
        yield from wait_heard_clear(ctx, 7.0)
    corner, cdist, cerr = safe_corner(ctx, 4500.0)
    if corner is None:
        return finish(res, "VOID", "no_safe_corner: %s" % cerr)
    yield from drop_player(ctx, corner)
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "post_teleport=%s" % st)
    p = probe_point(ctx, 2000.0)
    ok, err = emit(ctx["world"], p, sprint, pawn, "gap19_M6B_sprint")
    if not ok:
        return finish(res, "VOID", "emit: " + str(err))
    heard, dt, how = yield from wait_heard(ctx, mode, 0.9)
    if heard is None:
        return finish(res, "VOID", "observable_lost: " + how)
    if not heard:
        return finish(res, "FAIL", "sprint_at_2000_unheard")
    st, dts = yield from wait_state(threat, ("charge",), 1.5)
    if st != "charge":
        return finish(res, "FAIL", "sprint_did_not_charge(state=%s)" % st)
    # A crouch heard mid-Charge must not demote him. Two reads, then move the
    # player so the Charge re-targets a fresh, far goal.
    p2 = probe_point(ctx, 650.0)
    ok, err = emit(ctx["world"], p2, crouch, pawn, "gap19_M6B_crouch")
    if not ok:
        return finish(res, "VOID", "emit_crouch: " + str(err))
    yield from C.wait(0.25)
    s1 = state_of(threat)
    yield from C.wait(0.25)
    s2 = state_of(threat)
    corner2, _c2, _e2 = safe_corner(ctx, 4500.0)
    if corner2 is not None:
        yield from drop_player(ctx, corner2)
    st, dtw = yield from wait_state(threat, ("wander",), 14.0)
    ok = (s1 == "charge" and s2 == "charge" and st == "wander")
    out("M6B sprint=%s charge_thr=%s s1=%s s2=%s timeout_wander=%s in=%.1fs -> %s"
        % (fmt4(sprint), fmt4(h["charge_hearing_threshold"]), s1, s2, st, dtw,
           "PASS" if ok else "FAIL"))
    res["summary"] = {"sprint": sprint, "crouch": crouch,
                      "charge_threshold": h["charge_hearing_threshold"],
                      "s1": s1, "s2": s2, "timeout_state": st, "timeout_dt": dtw}
    return finish(res, "PASS" if ok else "FAIL",
                  "" if ok else "crouch_demoted_or_no_timeout")


# ----------------------------------------------------------------- arm: M7a
def latest_wander_leg_dist():
    """Distance of the latest logged move request if it is a Wander leg."""
    cur = len(LIVE.lines) - 1
    while cur >= 0:
        m = RX_MOVE_REQ.search(LIVE.lines[cur])
        if m is not None:
            if m.group(1).lower() == "wander":
                return float(m.group(6)), cur
            return None, cur
        cur -= 1
    return None, None


def wait_short_wander_leg(limit_cm=2000.0, timeout=120.0):
    """Yield until the threat is on a Wander leg short enough to finish inside
    StalkGiveUpTime once promoted.

    W24 change 21. GNThreat.cpp:2328 issues the Stalk move request only while
    `bMoveIdle` (path status Idle, GNThreat.cpp:2254-2255); until then the path
    the threat is already following runs on. StalkGiveUpTime is 14.0 s at
    Normal (GNDifficultyProfile.cpp:117, logged `giveup=14.0`) and StalkSpeed
    260 cm/s (:99), so a remaining path longer than ~3640 cm (less with turns)
    never goes idle before the give-up. Attempt 11's M7A ran right after M6B in
    the same session: M6B's Charge had committed to the far corner at 7858 cm
    (gap19_pie_20261210-233009.log.copy:5364 "threat move request state=Charge
    ... dist=7858cm") and timed out at 18:28:47.155 with the path still running
    (:5376); M7A's Stalk ran 18:28:47.173 (:5383) to 18:29:01.173 (:5404,
    exactly 14.0 s) with ZERO `state=Stalk` request, and the stale path only
    ended at 18:29:10.652 (:5418, a fresh Wander request). Attempt 10 measured
    the same (:5351 Stalk -> :5372 Wander, :5377-:5378): Stalk 18:01:52.118 ->
    Wander 18:02:06.119. For
    contrast, a Stalk request DOES appear when the path ends in time -- attempt
    10 :4519/:4543 logged `state=Stalk` requests 0.44 s / 0.75 s after M2's
    promotions. A Wander request's `dist` is the straight-line threat->dest at
    request time (GNLogNavRequest), and the latest move request in a settled
    Wander state IS the current leg, so requiring dist <= limit_cm guarantees
    the leg ends well inside the 14 s Stalk window. Returns the dist, or None
    on timeout (the arm then proceeds exactly as before).
    """
    t0 = time.time()
    while True:
        LIVE.pump()
        dist, _i = latest_wander_leg_dist()
        if dist is not None and dist <= limit_cm:
            return dist
        if time.time() - t0 >= timeout:
            out("M7A WARN no short Wander leg within %.0fs (last=%s); proceeding"
                % (timeout, dist))
            return None
        yield


def arm_m7a(ctx):
    res = new_res("M7A")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    walk = live_v["walk"]
    if walk is None:
        return finish(res, "VOID", "loudness_unreadable")
    mode = ctx["heard_mode"]
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state=%s" % st)
    if mode == "sense":
        yield from wait_heard_clear(ctx, 7.0)
    # W24 change 21: wait for a Wander leg short enough that the threat goes
    # idle (and issues the Stalk move request) inside the 14 s give-up window
    # (see wait_short_wander_leg). M7A now runs FIRST in session E (run()).
    leg = yield from wait_short_wander_leg(2000.0, 120.0)
    if leg is not None:
        out("M7A Wander leg dist=%.0f cm (<= 2000) ready for the promotion" % leg)
    # W24 change 18: bounded placement retry (see floor_point_scan). This call
    # succeeded in every attempt so far, but it is the same projection that
    # VOIDed M7C in session A, and the retry costs nothing when it lands first.
    w1, werr = yield from floor_point_scan(ctx, 1000.0, timeout=30.0)
    if w1 is None:
        return finish(res, "VOID", "w1_placement: " + str(werr))
    ok, err = emit(ctx["world"], w1, walk, pawn, "gap19_M7A")
    if not ok:
        return finish(res, "VOID", "emit: " + str(err))
    heard, dth, how = yield from wait_heard(ctx, mode, 0.9)
    if heard is None:
        return finish(res, "VOID", "observable_lost: " + how)
    if not heard:
        return finish(res, "FAIL", "walk_at_1000_unheard")
    yield from C.wait(0.5)
    early, names_e = sense_has(ctx)
    yield from C.wait(4.1)
    late, names_l = sense_has(ctx)
    st_late = state_of(threat)
    idx_exp = len(LIVE.lines)
    req = None
    t0 = time.time()
    while time.time() - t0 < 10.0:
        LIVE.pump()
        hit = find_move_request(idx_exp, "stalk", w1, 150.0)
        if hit is not None:
            hit["dev"] = dxy(hit["dest"], w1)
            req = hit
            break
        if state_of(threat) not in ("stalk", None):
            break
        yield
    sense_half = None
    if early is None or late is None:
        sense_half = None
    else:
        sense_half = bool(early) and (not late)
    pass_all = (st_late in ("stalk", None) and req is not None
                and (sense_half is None or sense_half))
    # W24 change 11: the format string carried six %s and five arguments --
    # "request_after_expiry" had none -- so the first session-E run of this arm
    # died with "TypeError: not enough arguments for format string"
    # (gap19_pie_20261210-214105.log.copy:5142, traceback naming this line),
    # and M7B never ran. The missing value is whether a post-expiry move
    # request exists, which is exactly `req is not None`.
    out("M7A sense_early=%s sense_late=%s state_late=%s request_after_expiry=%s "
        "w1_dev=%s -> %s"
        % (("None" if early is None else int(bool(early))),
           ("None" if late is None else int(bool(late))), st_late,
           int(req is not None),
           ("%.1f" % req["dev"]) if req else "None", "PASS" if pass_all else "FAIL"))
    if sense_half is None:
        out("M7A sense_api=%s -- expiry half is VOID (I-2 absent)" % SENSE["detail"])
    res["samples"] = [{"w1": w1, "early": early, "late": late, "state": st_late,
                       "request": req}]
    res["summary"] = {"early": early, "late": late, "state_late": st_late,
                      "request_dev": (req["dev"] if req else None),
                      "sense_half": sense_half, "sense_api": SENSE}
    if sense_half is None:
        return finish(res, "VOID", "no_sense_api_expiry_unobservable")
    if req is None:
        return finish(res, "VOID", "no_post_expiry_request (retention unobservable "
                      "without I-5)")
    return finish(res, "PASS" if pass_all else "FAIL",
                  "" if pass_all else "expiry_reset_or_lost_fix")


# ----------------------------------------------------------------- arm: M7b
def arm_m7b(ctx):
    res = new_res("M7B")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    sprint = live_v["sprint"]
    if sprint is None:
        return finish(res, "VOID", "loudness_unreadable")
    if sprint < h["charge_hearing_threshold"]:
        return finish(res, "VOID", "sprint_below_charge_gate: %.4f < %.4f"
                      % (sprint, h["charge_hearing_threshold"]))
    mode = ctx["heard_mode"]
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state=%s" % st)
    aim, aerr = view_aim(pawn)
    if aim is None:
        return finish(res, "VOID", "view_aim: " + aerr)
    if abs(aim[2]) > 0.09:                                # > ~5 deg pitch
        return finish(res, "VOID", "aim_pitch_too_large aim_z=%.3f (cannot place a "
                      "level beam)" % aim[2])
    tl = xyz(threat.get_actor_location())
    horiz = math.hypot(aim[0], aim[1])
    if horiz < 0.9:
        return finish(res, "VOID", "aim_near_vertical")
    ux, uy = aim[0] / horiz, aim[1] / horiz
    p, perr = floor_point(ctx, tl[0] - ux * 1500.0, tl[1] - uy * 1500.0)
    if p is None:
        return finish(res, "VOID", "beam_placement: " + str(perr))
    st, err = yield from drop_player(ctx, p)
    if st is None:
        return finish(res, "VOID", "post_teleport: " + str(err))
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "settle_after_teleport=%s" % st)
    # W24 change 16: the sprint in step 3 needs a LIVE CHASE BEAT, because
    # ApplySprintGait gates bSprintActive on bChaseGateOpen and the gate is
    # beat-owned and not a UFUNCTION (see wait_chase_gate). Attempt 8 held
    # Shift+W with no beat open and the engine emitted a WALK step, which
    # cannot arm the charge-class silence commit this arm exists to test.
    # Wait for the beat the night actually schedules, then re-place: the
    # threat has wandered while the gate was shut, so the earlier 1500 cm
    # placement and its `tl` are stale.
    gate_ok, gate_s, gate_err = yield from wait_chase_gate(pawn, 150.0)
    if not gate_ok:
        return finish(res, "VOID", "no_chase_gate after %.1fs (%s): sprint is "
                      "refused outside a beat (bChaseGateOpen), so the "
                      "charge-class step cannot be produced"
                      % (gate_s, gate_err))
    out("M7B chase gate open after %.1fs; re-placing for the beam" % gate_s)
    tl = xyz(threat.get_actor_location())
    p, perr = floor_point(ctx, tl[0] - ux * 1500.0, tl[1] - uy * 1500.0)
    if p is None:
        return finish(res, "VOID", "beam_placement_after_gate: " + str(perr))
    st, err = yield from drop_player(ctx, p)
    if st is None:
        return finish(res, "VOID", "post_gate_teleport: " + str(err))
    st, dt = yield from settle_wander(ctx, 6.0)
    if st != "wander":
        return finish(res, "VOID", "settle_after_gate=%s" % st)
    # Print the beam geometry BEFORE trusting it: the threat's own check is
    # dot(GetViewRotation().Vector(), (MyLoc-PlayerLoc).normal) > 0.925.
    pl = xyz(pawn.get_actor_location())
    to_t = (tl[0] - pl[0], tl[1] - pl[1], tl[2] - pl[2])
    n = math.sqrt(to_t[0] ** 2 + to_t[1] ** 2 + to_t[2] ** 2)
    dot = ((aim[0] * to_t[0] + aim[1] * to_t[1] + aim[2] * to_t[2]) / n) if n > 1e-3 else 0.0
    dist = n
    out("M7B beam aim_dot=%.4f dist_cm=%.1f dot_thr=%s lethal_range=%s"
        % (dot, dist, fmt4(h["flashlight_beam_dot_threshold"]),
           fmt1(h["flashlight_lethal_range"])))
    if dot <= h["flashlight_beam_dot_threshold"] or dist < 1000.0:
        return finish(res, "VOID", "beam_geometry dot=%.3f dist=%.0f" % (dot, dist))
    ok, err = set_flashlight(pawn, True)
    if not ok:
        return finish(res, "VOID", "set_flashlight: " + err)
    st, dt = yield from wait_state(threat, ("retreat",), 3.0)
    set_flashlight(pawn, False)
    if st != "retreat":
        return finish(res, "VOID", "beam_did_not_retreat(state=%s)" % st)
    out("M7B retreat after %.2fs; waiting out the half-duration gate" % dt)
    yield from C.wait(4.35)                    # StateTimer > RetreatDuration*0.5
    # Sprint-follow until the first sprint step; stop the frame it appears.
    idx0 = len(LIVE.lines)
    t0 = time.time()
    line = None
    any_line = None
    promoted = False
    sprint_active_seen = False
    cur = idx0
    while True:
        LIVE.pump()
        i, m = LIVE.find(RX_CHASE_NOISE, cur)
        if m is not None:
            any_line = (i, m.group(1), float(m.group(2)))
            cur = i + 1                       # advance past non-sprint lines too
            if m.group(1) == "sprint":
                line = (i, any_line[2])
                break
        try:
            sprint_active_seen = sprint_active_seen or bool(pawn.is_chase_sprint_active())
        except Exception:                                 # noqa: BLE001
            pass
        if state_of(threat) == "stalk":
            promoted = True
            break
        if time.time() - t0 > 1.6:
            break
        pl2 = xyz(pawn.get_actor_location())
        tl2 = xyz(threat.get_actor_location())
        move_input(pawn, unit_xy(pl2, tl2), 1.0)
        set_sprint(pawn, True)
        yield
    set_sprint(pawn, False)
    # Bounded re-find: the [GNLog] line flushes tens of ms after the live state
    # changes -- the same race change 12 documents for M5. 2.0 s, then decide.
    t_line = time.time()
    while line is None and time.time() - t_line < 2.0:
        LIVE.pump()
        i, m = LIVE.find(RX_CHASE_NOISE, cur)
        if m is not None:
            any_line = (i, m.group(1), float(m.group(2)))
            cur = i + 1
            if m.group(1) == "sprint":
                line = (i, any_line[2])
                break
        yield
    if line is not None:
        loud = line[1]
        loud_src = "line"
        # W24 change 20: the ENGINE clock of the noise event, not the moment
        # this driver read the line (see RX_LOG_TS / log_ts).
        ts_noise = log_ts(LIVE.lines[line[0]]) if line[0] < len(LIVE.lines) else None
    else:
        # W24 change 16: the old fallback substituted the LIVE sprint getter
        # here, which turned an unmet precondition into a FAIL: attempt 8 read
        # a WALK line at 0.4125 and still printed "step=sprint loudness=1.2375
        # src=live_getter(line=absent_dedup)"
        # (gap19_pie_20261210-222207.log.copy:5148). Report what the window
        # actually contains and VOID when it holds no charge-class step: a
        # charge-class step is this arm's PRECONDITION, not its result, and
        # VOID-on-missing-precondition is the contract.
        gait = any_line[1] if any_line is not None else "absent"
        gloud = any_line[2] if any_line is not None else None
        try:
            sprint_now = bool(pawn.is_chase_sprint_active())
        except Exception:                                 # noqa: BLE001
            sprint_now = None
        return finish(res, "VOID", "no_sprint_step gait=%s loudness=%s promoted=%d "
                      "sprint_active_seen=%s sprint_now=%s (the charge-class step "
                      "is the arm's precondition)" % (gait, fmt4(gloud),
                      1 if promoted else 0, sprint_active_seen, sprint_now))
    t_step = time.time()
    st, dts = yield from wait_state(threat, ("stalk", "charge"), 1.2)
    stalk_seen = promoted or (st == "stalk") or (state_of(threat) == "stalk")
    if not stalk_seen:
        return finish(res, "FAIL", "retreat_did_not_stalk(state=%s loud=%.4f)" % (st, loud))
    st2, dtc = yield from wait_state(threat, ("charge", "attack"), 8.0)
    # W24 change 20: measure the silence on the engine clock when both lines
    # are readable. The poll delta starts at the moment the driver READ the
    # noise line, which is tens of ms after the event: attempt 10 printed
    # silence_s=2.94 -> FAIL against the 2.95 bar
    # (gap19_pie_20261210-230310.log.copy:5479) while its own two log lines
    # read 18.02.56:109 -> 18.02.59:121 = 3.012 s (:5455, :5468). The scan
    # stops at a `-> Wander` line: a Charge after a give-up is a different
    # episode and must not be read as this commit. Falls back to the poll
    # delta (and says so) when either timestamp is missing.
    silence = time.time() - t_step
    silence_src = "poll"
    if ts_noise is not None:
        ts_charge = None
        t_l = time.time()
        while True:
            LIVE.pump()
            j = line[0] + 1
            while j < len(LIVE.lines):
                ms = RX_STATE.search(LIVE.lines[j])
                if ms is not None:
                    sname = ms.group(1).lower()
                    if sname == "wander":
                        break
                    if sname in ("charge", "attack"):
                        ts_charge = log_ts(LIVE.lines[j])
                        break
                j += 1
            if ts_charge is not None or time.time() - t_l >= 1.0:
                break
            yield from C.wait(0.1)
        if ts_charge is not None and ts_charge >= ts_noise:
            silence = ts_charge - ts_noise
            silence_src = "log"
    corner, _c, _e = safe_corner(ctx, 4500.0)
    if corner is not None:
        yield from drop_player(ctx, corner)
    ok = (st2 == "charge" and silence >= h["noise_silence_window"] - 0.05
          and loud >= h["charge_hearing_threshold"])
    out("M7B step=sprint loudness=%s src=%s charge_thr=%s retreat=1 stalk=%d "
        "charge=%s silence_s=%.2f silence_src=%s bar=%.2f -> %s"
        % (fmt4(loud), loud_src, fmt4(h["charge_hearing_threshold"]),
           1 if stalk_seen else 0, st2, silence, silence_src,
           h["noise_silence_window"], "PASS" if ok else "FAIL"))
    res["samples"] = [{"loudness": loud, "state_after_step": st, "state_final": st2,
                       "silence_s": silence, "silence_src": silence_src,
                       "beam_dot": dot, "beamed": 1}]
    res["summary"] = {"sprint": sprint, "charge_threshold": h["charge_hearing_threshold"],
                      "silence": silence, "silence_src": silence_src,
                      "window": h["noise_silence_window"],
                      "commit_delay": h["stalk_commit_delay"], "beam_dot": dot}
    return finish(res, "PASS" if ok else "FAIL",
                  "" if ok else "no_silence_commit")


# ----------------------------------------------------------------- arm: M7c
def arm_m7c(ctx):
    res = new_res("M7C")
    if not session_alive(ctx):
        return finish(res, "VOID", "session_ended")
    h = ctx["eye_h"]
    pawn, threat = ctx["pawn"], ctx["threat"]
    live_v, live_err = gaits(pawn)
    walk = live_v["walk"]
    if walk is None:
        return finish(res, "VOID", "loudness_unreadable")
    mode = ctx["heard_mode"]
    st, dt = yield from settle_wander(ctx, 18.0)
    if st != "wander":
        return finish(res, "VOID", "pre_state=%s" % st)
    # W24 change 18: bounded placement retry (see floor_point_scan) -- the
    # static projection VOIDed here in attempts 6-9 on the threat's early-night
    # position (gap19_pie_20261210-224922.log.copy:113).
    w1, werr = yield from floor_point_scan(ctx, 1000.0, timeout=30.0)
    if w1 is None:
        return finish(res, "VOID", "w1_placement: " + str(werr))
    if mode == "sense":
        yield from wait_heard_clear(ctx, 7.0)
    ok, err = emit(ctx["world"], w1, walk, pawn, "gap19_M7C")
    if not ok:
        return finish(res, "VOID", "emit: " + str(err))
    heard, dth, how = yield from wait_heard(ctx, mode, 0.9)
    if heard is None:
        return finish(res, "VOID", "observable_lost: " + how)
    if not heard:
        return finish(res, "FAIL", "walk_at_1000_unheard")
    st, dts = yield from wait_state(threat, ("stalk",), 1.2)
    if st != "stalk":
        return finish(res, "FAIL", "walk_did_not_stalk(state=%s)" % st)
    t_promo = time.time()
    charge_in_window = 0
    t0 = time.time()
    while time.time() - t0 < 4.5:
        LIVE.pump()
        if state_of(threat) == "charge":
            charge_in_window = 1
            break
        yield
    if charge_in_window:
        corner, _c, _e = safe_corner(ctx, 4500.0)
        if corner is not None:
            yield from drop_player(ctx, corner)
        return finish(res, "FAIL", "walk_tail_committed_to_charge")
    st2, dtg = yield from wait_state(threat, ("wander",), 17.0)
    giveup = time.time() - t_promo
    ok = (st2 == "wander"
          and giveup >= h["stalk_give_up_time"] - 0.5
          and giveup <= h["stalk_give_up_time"] + 2.0)
    out("M7C loudness=%s charge_thr=%s charge_seen=0 giveup_s=%.2f bar=%s "
        "state_after=%s -> %s"
        % (fmt4(walk), fmt4(h["charge_hearing_threshold"]), giveup,
           fmt1(h["stalk_give_up_time"]), st2, "PASS" if ok else "FAIL"))
    res["samples"] = [{"loudness": walk, "giveup_s": giveup, "state_after": st2}]
    res["summary"] = {"loudness": walk,
                      "charge_threshold": h["charge_hearing_threshold"],
                      "giveup_s": giveup, "giveup_expected": h["stalk_give_up_time"]}
    return finish(res, "PASS" if ok else "FAIL",
                  "" if ok else "giveup_time_off")


# ------------------------------------------------------------------- session
ARM_FUNCS = {"M0": arm_m0, "M1": arm_m1, "M5": arm_m5, "M2": arm_m2,
             "M3": arm_m3, "M4": arm_m4, "M6A": arm_m6a, "M6B": arm_m6b,
             "M7A": arm_m7a, "M7B": arm_m7b, "M7C": arm_m7c}


def assert_map(R, world, session, mark):
    # W24 change 4: leg 1 (matrix section 3) is `LevelEditorSubsystem
    # .get_current_level()` AT BOOT -- the matrix says "at boot" literally, and
    # run() already performs exactly that read and refuses to start on a mismatch
    # (the `BOOT map=` line, which is still a hard precondition). It cannot be
    # re-read here, and no in-session replacement exists on this build: while PIE
    # is running BOTH `LevelEditorSubsystem.get_current_level()` returns None AND
    # `UnrealEditorSubsystem.get_editor_world()` returns None -- measured
    # 2026-12-10, `EXC map.editor: AttributeError: 'NoneType' object has no
    # attribute 'get_map_name'`
    # (_staging/roadmap/w24/gap19/gap19_pie_20261210-211152.log.copy:3705), after
    # the first attempt had already failed all 10 sessions on the same None
    # (gap19_pie_20261210-210608.log.copy). The boot read is therefore carried
    # into each session record; legs 2 (the engine's LogPlayLevel play-world line)
    # and 3 (the PIE world's literal path) remain independent in-session reads and
    # both must still name the expected map for the assertion to pass.
    ed = R.get("boot_map")
    txt = C.LOG.since(mark)
    m = RX_PLAYLEVEL.search(txt)
    play_line = None
    for ln in txt.splitlines():
        if RX_PLAYLEVEL.search(ln):
            play_line = ln.strip()[:240]
            break
    try:
        wp = str(world.get_path_name())
    except Exception as exc:                              # noqa: BLE001
        wp = None
    world_ok = bool(wp) and (MAP_EXPECT in wp) and ("UEDPIE_" in wp)
    ok = (ed == MAP_EXPECT and m is not None and world_ok)
    session["map"] = {"editor": ed, "playlevel": play_line, "world": wp, "ok": ok}
    out("MAP editor=%s playlevel=%s world=%s -> %s"
        % (ed, (play_line or "None")[:80], (wp or "None")[:120],
           "PASS" if ok else "FAIL"))
    return ok


DLSS_CVAR = "r.NGX.DLSS.Enable"


def pin_dlss_off(world, R, where):
    """W24 change 6: keep the DLSS feature out of the PIE viewport.

    Measured on this host 2026-12-10: the editor creates its NGX DLSS feature at
    boot without trouble, then at PIE start destroys it and immediately creates a
    replacement for the PIE viewport -- and that second create intermittently
    returns NVSDK_NGX_Result_FAIL_PlatformError, which the DLSS plugin turns into
    a fatal assert:
      Assertion failed: (((ResultCreate) & 0xFFF00000) != NVSDK_NGX_Result_Fail)
      [Plugins/DLSS/Source/NGXD3D12RHI/Private/NGXD3D12RHI.cpp:374]
      NGX_D3D12_CREATE_DLSS_EXT ... failed! (3134193666
      NVSDK_NGX_Result_FAIL_PlatformError), SrcRect=[0x0->1320x746]
    (_staging/roadmap/w24/gap19/gap19_pie_attempt3_crash.log.copy:3687-3704).
    The same destroy/create pair succeeded in the 16:11 run (:3662/:3685), so it
    is a race in the plugin's destroy-then-create path, not a product defect --
    and it kills the editor before any arm runs. `r.NGX.DLSS.Enable` is the
    plugin's single switch, "0 = off, 1 = SR or RR"
    (Source/GrandpaNight/GNGameUserSettings.cpp:481); the hearing arms use no
    rendering at all, so the pin changes nothing they measure. Every write is
    read back and recorded in the JSON (`render_pins`) so the receipt can state
    the value actually in force, not the value intended.
    """
    if world is None:
        out("RENDERER %s: no world -- DLSS pin skipped" % where)
        return
    before = C.attempt(
        "cvar.dlss.before",
        lambda: int(unreal.SystemLibrary.get_console_variable_int_value(DLSS_CVAR)),
        None)
    C.attempt("cvar.dlss.set",
              lambda: unreal.SystemLibrary.execute_console_command(
                  world, DLSS_CVAR + " 0"),
              None)
    after = C.attempt(
        "cvar.dlss.after",
        lambda: int(unreal.SystemLibrary.get_console_variable_int_value(DLSS_CVAR)),
        None)
    out("RENDERER %s: %s %s -> %s" % (where, DLSS_CVAR, before, after))
    R.setdefault("render_pins", []).append(
        {"where": where, "cvar": DLSS_CVAR, "before": before, "after": after})


EDITOR_NAV_OK = {"ready": False}


def wait_editor_navmesh_ready(timeout=300.0):
    """W24 change 22: finish the editor-world Recast build BEFORE the first PIE.

    Attempt 12: the first PIE world (pie-A, 02:18:20.5) was copied 4.6 s after
    the editor finished loading the startup map (02:18:15.93) while the Recast
    rebuild triggered by that load was still running, so the PIE world's copy
    had no navmesh: every projection returned None for the whole session
    (M7C, M6A, M1 VOID; 15 minutes, gap19_pie_20261217-082602.log.copy).
    Every later PIE world (pie-A2 02:33:11 onward) was copied after the
    editor-world bake had finished and had the mesh. w10a night2 measured the
    idle-editor bake at 6.66 s (RebuildAll 00:28:45.451 -> build time 6.66s
    00:28:52.158, PIE created 00:28:54.610); the w25 suite at 5.74 s. So when
    the editor is idle before PIE the completion line lands in seconds.
    Bounded; on timeout PIE starts anyway and the PIE-side gate still applies.
    """
    if EDITOR_NAV_OK["ready"]:
        return True
    t0 = time.time()
    tail = C.LogTail()
    mark = tail.mark()
    pre = tail.since(max(0, mark - 1024 * 1024))
    if NAV_BUILD_DONE in pre:
        EDITOR_NAV_OK["ready"] = True
        out("EDITOR_NAV build-complete line already present before the gate")
        return True
    buf = ""
    last_log = -1e9
    while True:
        txt, end, skipped = tail.read_from(mark)
        mark = end
        if skipped:
            buf = ""
        if txt:
            buf += txt
            cut = buf.rfind("\n")
            if cut >= 0:
                head, buf = buf[:cut], buf[cut + 1:]
            else:
                head = ""
            if NAV_BUILD_DONE in head:
                line = [ln for ln in head.splitlines() if NAV_BUILD_DONE in ln][-1]
                EDITOR_NAV_OK["ready"] = True
                out("EDITOR_NAV editor-world Recast build COMPLETE after %.1fs: %s"
                    % (time.time() - t0, line.strip()[:160]))
                return True
        waited = time.time() - t0
        if waited >= timeout:
            out("EDITOR_NAV WARN no Recast build-complete line within %.0fs -- "
                "starting PIE anyway" % waited)
            return False
        if waited - last_log >= 15.0:
            last_log = waited
            out("EDITOR_NAV waiting %.0fs for the editor-world Recast build" % waited)
        yield from C.wait(0.5)


def run_session(R, tag, arm_names):
    session = {"tag": tag, "started": iso(), "arms": [], "writes": []}
    global LIVE
    LIVE = Live()
    mark = C.LOG.mark()
    route = None
    try:
        yield from wait_editor_navmesh_ready(300.0)
        route = yield from C.start_pie()
        session["pie_route"] = route
        world = yield from C.wait_game_world(300.0)
        pin_dlss_off(world, R, "pie-%s" % tag)
        yield from C.wait(2.0)
        if not assert_map(R, world, session, mark):
            raise RuntimeError("map assertion failed: %s"
                               % str(session.get("map"))[:300])
        # W24 change 19: wait, bounded, for the Recast build BEFORE the night
        # starts (see wait_navmesh_ready). The threat is a placed actor and
        # spawns at world start -- its own retry loop logs attempt 1 at frame 4
        # of the PIE world (gap19_pie_20261210-230310.log.copy:3627).
        threats0 = []
        t0 = time.time()
        while time.time() - t0 < 15.0:
            threats0 = all_of_class(world, "GNThreat")
            if threats0:
                break
            yield from C.wait(0.25)
        if len(threats0) == 1:
            # W24 change 21: 360 -> 720 s; attempt 11's bake measured 637.46 s
            # (gap19_pie_20261210-233009.log.copy:5153, 18:28:19).
            yield from wait_navmesh_ready(world, threats0[0], 720.0)
        else:
            out("NAVREADY skipped: expected 1 GNThreat before autoplay, found %d"
                % len(threats0))
        # Start the night through the product's own one-shot console command
        # (GNMenuSystem.cpp:3256-3263, the route w10a used for four nights).
        rv = C.attempt("autoplay.exec", lambda: unreal.SystemLibrary.execute_console_command(
            world, "gn.night.autoplay"), None)
        out("AUTOPLAY issued return=%s" % str(rv)[:160])
        pawn = None
        t0 = time.time()
        while time.time() - t0 < 40.0:
            yield from C.wait(0.5)
            pawn = player_pawn(game_world())
            if pawn is not None:
                break
        if pawn is None:
            raise RuntimeError("no player pawn within 40 s of autoplay")
        # The intro cutscene can stage-hold the threat (GNThreat.cpp:2127 gates the
        # whole handler on bStagedHold). Wait for its FINISHED line, bounded.
        cut = None
        t0 = time.time()
        while time.time() - t0 < 45.0:
            LIVE.pump()
            i, m = LIVE.find(RX_CUTSCENE_DONE)
            if m is not None:
                cut = LIVE.lines[i].strip()[:200]
                break
            yield from C.wait(0.5)
        out("CUTSCENE %s" % (cut or "not observed within 45 s (continuing; the "
                             "threat state is the fallback)"))
        threats = []
        t0 = time.time()
        while time.time() - t0 < 10.0:
            threats = all_of_class(world, "GNThreat")
            if threats:
                break
            yield from C.wait(0.25)
        if len(threats) != 1:
            raise RuntimeError("expected exactly 1 GNThreat, found %d" % len(threats))
        threat = threats[0]
        ctx = {"world": world, "threat": threat, "pawn": pawn,
               "pawn_name": str(C.attempt("pawn.name", pawn.get_name, "?")),
               "ctx_writes": Writes(), "m2_writes": Writes(),
               "m3_writes": Writes(), "m4_writes": Writes(),
               "repeats": 1}
        # The dict holds references to the live lists, so assigning it now captures
        # writes made later by the arms -- including in a session that dies mid-way.
        session["writes"] = {"session": ctx["ctx_writes"].items,
                             "m2": ctx["m2_writes"].items,
                             "m3": ctx["m3_writes"].items,
                             "m4": ctx["m4_writes"].items}
        session["pawn"] = {"name": ctx["pawn_name"],
                           "loc": [round(v, 1) for v in xyz(pawn.get_actor_location())],
                           "dist_xy_from_start": round(
                               dxy(xyz(pawn.get_actor_location()), PLAYER_START), 1)}
        out("PAWN name=%s loc=%s dist_xy_from_start=%.1f"
            % (ctx["pawn_name"], session["pawn"]["loc"],
               session["pawn"]["dist_xy_from_start"]))
        eye, eh, eerr = eye_of(threat)
        out("THREAT class=%s loc=%s state=%s eye=(%.1f,%.1f,%.1f) base_eye_height=%s%s"
            % (str(C.attempt("threat.class", lambda: threat.get_class().get_name(), "?")),
               [round(v, 1) for v in xyz(threat.get_actor_location())],
               state_of(threat), eye[0], eye[1], eye[2], fmt1(eh),
               "" if eerr is None else " err=" + eerr))
        if state_of(threat) is None:
            raise RuntimeError("GetThreatState unreadable on the threat")
        dz, dzerr = measure_body_dz(ctx)
        if dz is None:
            out("BODY_DZ unreadable (%s) -- falling back to %.1f" % (dzerr, FALLBACK_BODY_DZ))
            dz = FALLBACK_BODY_DZ
        ctx["body_dz"] = dz
        out("BODY_DZ measured=%.2f (player z minus nav floor under the pawn)" % dz)
        # Census of the live instance before any emission.
        h = {}
        for name in ("hearing_range", "stalk_hearing_threshold",
                     "charge_hearing_threshold", "charge_timeout",
                     "stalk_give_up_time", "noise_silence_window",
                     "stalk_commit_delay", "hearing_max_age",
                     "flashlight_lethal_range", "flashlight_beam_dot_threshold",
                     "attack_distance"):
            v, err = prop(threat, name)
            if v is MISSING:
                raise RuntimeError("required property missing on the threat: %s (%s)"
                                   % (name, err))
            h[name] = float(v)
        ctx["eye_h"] = h
        out("CENSUS hearing=%.1f stalk_thr=%.4f charge_thr=%.4f attack=%.1f "
            "silence=%.1f commit=%.1f giveup=%.1f timeout=%.1f"
            % (h["hearing_range"], h["stalk_hearing_threshold"],
               h["charge_hearing_threshold"], h["attack_distance"],
               h["noise_silence_window"], h["stalk_commit_delay"],
               h["stalk_give_up_time"], h["charge_timeout"]))
        # The chase script's lure is a 2.0-loudness emission with reach 8000 that
        # always promotes. Off for the hearing arms; read back and restored.
        gm = C.attempt("game_mode", lambda: unreal.GameplayStatics.get_game_mode(world), None)
        if gm is not None:
            # W24 change 10 (second site): same b-prefix rule -- the Python name
            # is "chase_emits_lure" (PyGenUtil.cpp:2582-2591). Under the old
            # "b_chase_emits_lure" every session logged
            # "WRITE property=b_chase_emits_lure ... ok=0 ... Failed to find
            # property" (gap19_pie_20261210-214105.log.copy:3800) and the lure
            # stayed ARMED; no chase beat fired in that run (0 "chase start"
            # lines), so no measurement was confounded, but the disarm must work
            # for the re-run to keep that true by construction.
            ctx["ctx_writes"].set(gm, "chase_emits_lure", False,
                                  "the beat lure always promotes; removed from the "
                                  "hearing arms")
        else:
            out("WARN no GameMode -- the chase lure stays as configured; a beat "
                "within the session voids overlapping samples")
        # Capability + first census of the sense API. The heard-mode is decided ONCE,
        # in the first session, and never switched mid-run: mixing two observables
        # under one verdict would make the matrix unreadable.
        probe_sense_api(ctx)
        out("PROBE sense api=%s detail=%s" % (SENSE["state"], SENSE["detail"]))
        if R.get("heard_mode") is None:
            R["heard_mode"] = "sense" if SENSE["state"] == "ok" else "promote"
            out("MODE heard=%s decided in this session" % R["heard_mode"])
        ctx["heard_mode"] = R["heard_mode"]
        session["heard_mode"] = R["heard_mode"]
        if ctx["heard_mode"] == "sense" and SENSE["state"] != "ok":
            out("MODE session=%s but the sense query is unavailable now -- the "
                "hearing arms will VOID; the mode is NOT switched mid-run"
                % ctx["heard_mode"])
        for name in arm_names:
            if not session_alive(ctx):
                out("%s skipped: session ended" % name)
                continue
            fn = ARM_FUNCS.get(name)
            if fn is None:
                out("%s skipped: unknown arm" % name)
                continue
            # W24 change 7: an arm may be a plain function (it returns its result
            # dict) or a generator (it yields ticks). `yield from` on a plain
            # return iterates the dict's KEYS and evaluates to None, so
            # absorb() then died on `res["arm"]` -- measured as
            # "SESSION A ERROR TypeError: 'NoneType' object is not subscriptable"
            # (gap19_pie_20261210-214105.log.copy:3835, traceback at
            # absorb() :1866). M0 is the one plain arm; M0's FAIL was printed
            # but never absorbed because of this.
            g = fn(ctx)
            res = (yield from g) if hasattr(g, "send") else g
            absorb(R, res)
            session["arms"].append({"arm": res["arm"], "verdict": res["verdict"],
                                    "reason": res["reason"]})
            if name in ("M0", "M1") and res["verdict"] != "PASS":
                raise RuntimeError("%s is not PASS -- instrument failed, stopping "
                                   "this session" % name)
        # Restore the session-level lure; the per-arm writes were restored inside
        # their arms. If the restore fails, say so -- the next session is a fresh
        # world, but this one's remaining evidence is suspect.
        if gm is not None:
            bad = ctx["ctx_writes"].restore_all(gm)
            if bad:
                out("WARN lure restore bad=%d" % bad)
    except Exception as exc:                              # noqa: BLE001
        session["error"] = "%s: %s" % (type(exc).__name__, exc)
        session["traceback"] = traceback.format_exc()
        out("SESSION %s ERROR %s" % (tag, session["error"]))
    finally:
        try:
            if route is not None:
                yield from C.stop_pie()
            yield from C.wait_no_game_world(180.0)
        except Exception as exc:                          # noqa: BLE001
            session["pie_stop_error"] = "%s: %s" % (type(exc).__name__, exc)
            out("SESSION %s stop error %s" % (tag, session["pie_stop_error"]))
    session["finished"] = iso()
    session["log_lines"] = len(LIVE.lines)
    session["log_skipped"] = LIVE.skipped
    R["sessions"].append(session)
    return session


# ------------------------------------------------------------------ aggregate
def absorb(R, res):
    R["arms"].setdefault(res["arm"], {"runs": []})["runs"].append(res)


def arm_verdict(entry):
    vs = [r["verdict"] for r in entry["runs"]]
    if not vs:
        return "VOID"
    if "FAIL" in vs:
        return "FAIL"
    if all(v == "VOID" for v in vs):
        return "VOID"
    if any(v == "VOID" for v in vs):
        return "PARTIAL"
    return "PASS"


def summarise(R):
    counts = {"PASS": 0, "FAIL": 0, "VOID": 0, "PARTIAL": 0}
    per = {}
    for arm, entry in R["arms"].items():
        v = arm_verdict(entry)
        per[arm] = v
        counts[v] = counts.get(v, 0) + 1
    R["arm_verdicts"] = per
    R["counts"] = counts
    instrument = per.get("M0") == "PASS" and per.get("M1") == "PASS"
    if R.get("fatal") or not instrument:
        return "INSTRUMENT FAILED"
    if counts["FAIL"]:
        return "FAIL"
    if counts["VOID"] or counts["PARTIAL"]:
        return "PARTIAL"
    return "PASS"


def run():
    R = {"driver": DRIVER, "version": VERSION, "started": iso(),
         "log_path": C.LOG_PATH, "log_source": C.LOG_SOURCE,
         "boot_map": None, "sessions": [], "arms": {}, "verdict": None,
         "heard_mode": None, "fatal": None}
    try:
        os.makedirs(OUT_DIR)
    except OSError:
        pass
    out("driver start version=%d map_expected=%s log=%s source=%s"
        % (VERSION, MAP_EXPECT, C.LOG_PATH, C.LOG_SOURCE))
    if not probe_emit_api():
        out("PROBE emit api=%s detail=%s" % (PROBE["state"], PROBE["detail"]))
        R["fatal"] = "report_noise_event not callable -- INSTRUMENT FAILED (%s)" % PROBE["detail"]
        R["finished"] = iso()
        C.write_json(REPORT, R)
        raw("GAP19 VERDICT: INSTRUMENT FAILED reason=%s json=%s" % (R["fatal"], REPORT))
        out("DONE ok=0 json=%s" % REPORT)
        return R
    # W24 change 3: wait for the editor world before asserting the boot map.
    # The w10a master and night2 drivers both do this (w10a_master.py:106-108,
    # w10a_night2.py:120-124: `C.ew() is not None and C.current_level_path() is
    # not None`, 900 s). Without it a first-tick execution can read a null map
    # name and the driver refuses to start ("boot map is None"). It returns on
    # the first tick when the world is already up, so it never delays a ready
    # editor; on failure it takes the same fatal path as before.
    try:
        yield from C.wait_for(
            lambda: C.ew() is not None and C.current_level_path() is not None,
            900.0, "editor world ready")
    except Exception as exc:                              # noqa: BLE001
        R["fatal"] = "no editor world: %s: %s" % (type(exc).__name__, exc)
        R["finished"] = iso()
        C.write_json(REPORT, R)
        raw("GAP19 VERDICT: INSTRUMENT FAILED reason=%s json=%s" % (R["fatal"], REPORT))
        out("DONE ok=0 json=%s" % REPORT)
        return R
    R["boot_map"] = C.attempt("boot.map", C.current_map_short, None)
    out("BOOT map=%s" % R["boot_map"])
    if R["boot_map"] != MAP_EXPECT:
        R["fatal"] = "boot map is %r, not %s -- refusing to start" % (R["boot_map"], MAP_EXPECT)
        R["finished"] = iso()
        C.write_json(REPORT, R)
        raw("GAP19 VERDICT: INSTRUMENT FAILED reason=%s json=%s" % (R["fatal"], REPORT))
        out("DONE ok=0 json=%s" % REPORT)
        return R
    # W24 change 6: pin DLSS off BEFORE the first PIE (the editor world exists
    # here; it does not exist once PIE is running -- see assert_map). The PIE
    # viewport's DLSS create is the call that intermittently asserts; see
    # pin_dlss_off's docstring for the two crash logs it is derived from.
    pin_dlss_off(C.attempt("pin.editor_world", C.ew, None), R, "editor-pre-PIE")
    try:
        # W24 change 17: M7C and M6A now run BEFORE M1 inside the same fresh
        # PIE. The runner stops a session when M0/M1 is not PASS (line ~1949,
        # the matrix's instrument-failure contract), so with the authored order
        # ["M0","M1","M7C","M6A"] every attempt so far (6, 7, 8) lost M7C and
        # M6A to M1's placement VOID and they were never measured even once.
        # The group membership is unchanged; only the order inside the fresh
        # PIE moves, and M7C/M6A are self-contained (each settles Wander and
        # waits for the sense list to clear).
        # W26 change: M6A runs BEFORE M7C inside session A. Attempt 14 showed
        # that after M7C the threat can still be walking a long Stalk move
        # (3296 cm at 260, then WanderSpeed after the give-up) with no new
        # Wander request for 55 s, so M6A(b) found no Wander leg to plan on;
        # M6A now starts on the session's fresh Wander cycle (request logged
        # ~2 s after PIE start) and M7C follows it (its settle_wander waits out
        # M6A's remaining Stalk). M1 stays last (a real walk promotes the
        # threat; the same trailing position it had in attempt 13).
        yield from run_session(R, "A", ["M0", "M6A", "M7C", "M1"])
        yield from run_session(R, "A2", ["M5"])
        reps = 3 if R.get("heard_mode") == "promote" else 1
        out("PLAN boundary sessions=%d (mode=%s, 1 sweep per session)"
            % (reps, R.get("heard_mode")))
        for i in range(reps):
            yield from run_session(R, "B%d" % (i + 1), ["M2"])
        for i in range(reps):
            yield from run_session(R, "C%d" % (i + 1), ["M3"])
        yield from run_session(R, "D", ["M4"])
        # W24 change 21: group membership is unchanged (matrix section 15:
        # Group E = M6b, M7a, M7b in one fresh PIE), only the order inside the
        # fresh PIE moves, as change 17 did for group A. Attempts 10 and 11 ran
        # M6B first; its Charge commits to the far corner at 7858 cm
        # (gap19_pie_20261210-233009.log.copy:5364) and outlives ChargeTimeout,
        # so M7A's Stalk started on that stale path, never saw PathFollowing
        # idle, and VOIDed without a single Stalk request for two attempts
        # (:5383-:5410; attempt 10 :5377-:5378). M7A first runs on the fresh
        # session's short Wander legs; M7B ends in Charge, and M6B's own
        # settle_wander(18 s) lets that Charge time out (ChargeTimeout 12 s)
        # back to Wander before it emits its sprint.
        yield from run_session(R, "E", ["M7A", "M7B", "M6B"])
    except Exception as exc:                              # noqa: BLE001
        R["error"] = "%s: %s" % (type(exc).__name__, exc)
        R["traceback"] = traceback.format_exc()
        out("RUN ERROR %s" % R["error"])
    R["probe_api"] = {"state": PROBE["state"], "detail": PROBE["detail"]}
    R["sense_api"] = {"state": SENSE["state"], "detail": SENSE["detail"]}
    R["verdict"] = summarise(R)
    R["finished"] = iso()
    C.write_json(REPORT, R)
    per = R.get("arm_verdicts", {})
    mism = 0
    for entry in R["arms"].values():
        for runres in entry["runs"]:
            s = runres.get("summary") or {}
            mism += int(s.get("mismatches") or 0)
    raw("GAP19 VERDICT: %s arms=%d passed=%d failed=%d void=%d heard_mode=%s "
        "mismatches=%d json=%s"
        % (R["verdict"], len(per), R["counts"].get("PASS", 0),
           R["counts"].get("FAIL", 0),
           R["counts"].get("VOID", 0) + R["counts"].get("PARTIAL", 0),
           R.get("heard_mode"), mism, REPORT))
    for arm in ("M0", "M1", "M2", "M3", "M4", "M5", "M6A", "M6B", "M7A", "M7B", "M7C"):
        out("ARM %s %s" % (arm, per.get(arm, "NOT RUN")))
    ok = 1 if R["verdict"] in ("PASS", "PARTIAL") else 0
    out("DONE ok=%d json=%s" % (ok, REPORT))
    return R


if not getattr(C, "NO_AUTORUN", False):
    C.setup_stdout()
    C.log("gap19_pie_driver: start pid=%s" % os.getpid())
    C.Pump(run(), "gap19_pie_driver").start()
