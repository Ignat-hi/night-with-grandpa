"""factory_rotator_probe.py -- READ-ONLY rotator census/probe for L_FactoryNight.

Lane: roadmap P2 (factory rotator map). Prepared 2026-12-07; runs later in an
editor lane. NOTHING in here edits, moves, rotates, or saves an actor.

WHY THIS EXISTS (measured, not inherited)
-----------------------------------------
docs/ROADMAP.md:257 carries "Factory rotator map not re-run after the tuple
fix" (from _staging/roadmap/oc_1_todos.md #7).  Two facts complicate it:

  * the FACTORY TUPLE fix in the art tables is at
    _staging/build/art_pass_factory.py:1499-1503 and
    _staging/build/art_pass_factory_v2.py:1748-1752 -- both now carry
    (0.0, -62.0, 18.0) with the comment "Sweep 2026-10-16, map NOT re-run";
  * the LIVE MAP was nevertheless fixed separately a day later:
    _staging/build/w33_factory_spots.py re-aimed 6 SpotLights and saved
    (commit 1952324; receipt _staging/w33_factory_spots.json: fixed=6,
    left=0, errors=0, saved=true).

So what is missing is not a fix but a RE-READ: whether the 2026-10-17 state
survived the UE 5.9 migration (ce1fa9e) and later re-saves.  This probe is
that read.  It also re-tests the tower Rotator fix's method on the factory,
which never got a w44-style fresh-process verify of its own.

METHOD -- reproduced from the receipts, exactly
-----------------------------------------------
Gate A (rotation).  _staging/gnq/cmd_010.py:35-55 (receipt
_staging/w44_tower_fresh_verify.json):

    got  = [round(r.roll, 3), round(r.pitch, 3), round(r.yaw, 3)]
    want = [round(exp[0], 3), round(exp[1], 3), round(exp[2], 3)]
    got == want  -> ok, else bad
    plus the guard "roll == 0 and pitch != 0" for a wall-turn/tilt row.

The components are read BY NAME (r.roll / r.pitch / r.yaw) and written in one
stated order everywhere: [roll, pitch, yaw] degrees.  This is load-bearing:
_staging/w13_park_census.py:70-71 wrote [pitch, yaw, roll] and that ordering
produced a 630 cm "toppled" artefact on the park lamps (w18_RECEIPT.md:77-89).

Gate B (bounds).  _staging/build/w18_lamp_arith.py:76-82, the gated fit that
settled the park-lamps incident.  For a box of local full span e = (X,Y,Z)
scaled to (X*sx, Y*sy, Z*sz) and rotated by a UE FRotator (roll about X, then
pitch about Y, then yaw about Z, i.e. R = Rz @ Ry @ Rx), the world AABB span
along axis i is exactly

    span_i = sum_j |R_ij| * e_j                      (support function)

The closed form is validated in this script against direct 8-corner rotation
over 150 roll/pitch/yaw combinations BEFORE any verdict line may print -- the
same gate as w18 (worst error must be < 1e-6 cm; on failure the script raises
instead of concluding).  Its purpose is the park-lamps lesson: a rotation
triple and an AABB are two measurements, and they must fit each other or the
instrument is lying.

WHAT IS JUDGED, AND WHAT IS ONLY REPORTED
-----------------------------------------
* Script-owned actors are those whose label starts with "AAA_" (LABEL_PRE:
  _staging/build/art_pass_factory.py:1075, _v2.py:148).
* AAA_Task_* SpotLights: plan target (roll=0, pitch=-62, yaw=18) -- the fixed
  table value (art_pass_factory_v2.py:1748-1752) and the exact value w33
  wrote into the live map (w33_factory_spots.py:54).  Judged ok/bad with the
  w44 3-decimal equality; the w33 read-back tolerance (0.5 deg,
  w33_factory_spots.py:58) is reported as delta_max but does not soften the
  verdict.
* Other AAA_* StaticMeshActors: every factory producer writes yaw into the
  THIRD slot and zero into the first two (art_pass_factory_v2.py:1476
  ``(0.0, 0.0, yaw)`` and :1810 ``(0.0, 0.0, 0.0)``; also
  Research/rotator_scale_bug_sweep_2026-10-07.md:204).  A script-owned prop
  carrying roll or pitch >= ROT_TOL contradicts its own table and is bad.
* Non-AAA_ StaticMeshActors: the fingerprint is PRINTED as SUSPECT only.
  The probe owns no plan row for them, so it does not call them defects.
  The two documented fingerprints are
    FACTORY_TASK_BUG  roll ~ -62, pitch ~ +18   (w33_factory_spots.py:49-50)
    TOWER_WALL_BUG    |roll| ~ 90, pitch ~ 0    (tower_rotator_fix:26-31)
* Gate B runs on every StaticMeshActor with a readable mesh and a readable
  actor AABB.  A disagreement above BOUNDS_TOL is ``bounds_bad``: it means
  the rotation read and the bounds read do not describe one state, so the
  whole instrument needs a look before any number it printed is trusted.

READ-ONLY GUARANTEE
-------------------
No actor.modify(), no set_actor_*, no save_dirty_packages, no load policy
that discards changes.  The only file written is the JSON receipt.

USAGE
-----
Editor lane (the exact command, via the canonical runner):
    pwsh -File E:\\GNight\\_staging\\run_pyscript.ps1 ^
         -Script E:\\GNight\\_staging\\roadmap\\editor\\factory_rotator_probe.py ^
         -Tag factory_rotator_probe -TimeoutSeconds 900
  run_pyscript.ps1 launches UnrealEditor-Cmd.exe with
  -ExecutePythonScript=<script> -unattended -nopause -nosplash -log
  -NoLiveCoding -nullrhi -abslog=...; map loading under -nullrhi on this path
  is proven in _staging/pyscript_cams2.log:1267-1268 (Null RHI) + :2669
  (L_FactoryNight loaded).

Local (no editor; prints the plan and runs the math gate):
    python -I factory_rotator_probe.py --dry
"""

import io
import json
import math
import sys

# write_through is LOAD-BEARING for the launcher's log poll (proven text:
# _staging/w99_e1_clothfix.py:23-27 -- without it prints sit in an 8 KB block
# buffer and the first poll sees nothing).
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)

DRY = "--dry" in sys.argv[1:]

MAP = "/Game/GrandpaNight/Maps/L_FactoryNight"
OUT = r"E:\GNight\_staging\roadmap\factory_rotator_probe.json"

# run_pyscript.ps1 writes -abslog=E:\GNight\_staging\pyscript_<Tag>.log with
# Tag=factory_rotator_probe; the second path is the default live log if the
# probe is launched by hand without -abslog.
LOG_CANDIDATES = (
    r"E:\GNight\_staging\pyscript_factory_rotator_probe.log",
    r"E:\GNight\Saved\Logs\NightWithGrandpa.log",
)

TASK_LABEL_PREFIX = "AAA_Task_"
SCRIPT_ACTOR_PREFIX = "AAA_"
# (roll, pitch, yaw) degrees -- art_pass_factory_v2.py:1748-1752 and
# w33_factory_spots.py:54, both the same triple.
TASK_TARGET_RPY = (0.0, -62.0, 18.0)
# The positional splat (-62, 18, 0) fed through Rotator(*rot) yields exactly
# this: roll=-62, pitch=+18, yaw=0 (w33_factory_spots.py:49-50).
TASK_BUG_RPY = (-62.0, 18.0, 0.0)
# The only factory task roster ever measured (w33 receipt, 2026-10-17).
KNOWN_TASK_LABELS = tuple("AAA_Task_%02d" % i for i in range(6))

ROT_TOL = 0.5      # degrees; w33_factory_spots.py:58 read-back tolerance
BOUNDS_TOL = 0.5   # cm; w18's live gate was 0.05 cm for one known asset
FINGERPRINT_TOL = 2.0  # degrees; w33_factory_spots.py:50

_UNREAL = None


def say(msg):
    line = "[FROTP] " + str(msg)
    if _UNREAL is not None:
        _UNREAL.log(line)
    print(line, flush=True)


# ---------------------------------------------------------------------------
# Gate B mathematics -- copied from _staging/build/w18_lamp_arith.py:38-82,
# which was gated against direct 8-corner rotation before it settled the park
# lamps.  Keep the two functions identical in behaviour to that script.
# ---------------------------------------------------------------------------

def direct_span(X, Y, Z, roll, pitch, yaw):
    """Ground truth: rotate all 8 corners, take the axis spans."""
    r, p, y = map(math.radians, (roll, pitch, yaw))
    xs, ys, zs = [], [], []
    for sx in (-X / 2, X / 2):
        for sy in (-Y / 2, Y / 2):
            for sz in (-Z / 2, Z / 2):
                x1, y1, z1 = sx, sy, sz
                # roll about X
                y2 = y1 * math.cos(r) - z1 * math.sin(r)
                z2 = y1 * math.sin(r) + z1 * math.cos(r)
                # pitch about Y
                x3 = x1 * math.cos(p) + z2 * math.sin(p)
                z3 = -x1 * math.sin(p) + z2 * math.cos(p)
                # yaw about Z
                xs.append(x3 * math.cos(y) - y2 * math.sin(y))
                ys.append(x3 * math.sin(y) + y2 * math.cos(y))
                zs.append(z3)
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def rot_matrix(roll, pitch, yaw):
    """UE FRotator order: roll about X, then pitch about Y, then yaw about Z."""
    r, p, y = map(math.radians, (roll, pitch, yaw))
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]
    Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]
    Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    return mm(mm(Rz, Ry), Rx)   # UE composes as Rz * Ry * Rx


def formula_span(e, roll, pitch, yaw):
    """Exact box AABB span: span_i = sum_j |R_ij| * e_j (support function)."""
    R = rot_matrix(roll, pitch, yaw)
    return tuple(sum(abs(R[i][j]) * e[j] for j in range(3)) for i in range(3))


def math_gate():
    """Validate the closed form before any verdict may print. Raises on fail."""
    # The same 150-case grid as w18_lamp_arith.py:89-92, and the same probe
    # box (SM_Park_Lamp's local spans, w18_RECEIPT.md:61-62).
    lx, ly, lz = 70.43362426757812, 38.64931678771973, 387.0555419921875
    cases = []
    for roll in (0.0, 0.0, 0.0, 180.0, 45.0):
        for pitch in (0.0, 37.0, 74.0, -64.0, 111.0, 180.0):
            for yaw in (0.0, 37.0, 111.0, 180.0, 90.0):
                cases.append((roll, pitch, yaw))
    worst = 0.0
    for roll, pitch, yaw in cases:
        d = direct_span(lx, ly, lz, roll, pitch, yaw)
        f = formula_span((lx, ly, lz), roll, pitch, yaw)
        worst = max(worst, max(abs(d[i] - f[i]) for i in range(3)))
    say("GATE1 closed-form AABB fit: cases=%d worst_error=%.9f cm"
        % (len(cases), worst))
    if worst >= 1e-6:
        raise RuntimeError(
            "closed-form AABB fit INVALID (worst %.9f cm >= 1e-6) -- "
            "refusing to conclude anything from Gate B" % worst)
    say("GATE1 PASS (worst < 1e-6 cm)")
    return worst


# ---------------------------------------------------------------------------
# Engine log -- the third, non-Python map assertion.
# ---------------------------------------------------------------------------

def engine_load_line():
    """Best effort: the engine's own MAP LOAD line for L_FactoryNight.

    Returns (path, line, problems): on success problems is empty; on failure
    path/line are None and problems names each file it could not read.
    Reads a bounded tail (the log can be hundreds of MB) with the specific
    exceptions recorded, never a bare except.
    """
    tail_bytes = 1 << 19
    problems = []
    for path in LOG_CANDIDATES:
        try:
            with open(path, "rb") as fh:
                fh.seek(0, 2)
                size = fh.tell()
                fh.seek(max(0, size - tail_bytes))
                blob = fh.read()
        except OSError as exc:
            problems.append("%s: %s: %s" % (path, type(exc).__name__, exc))
            continue
        text = blob.decode("utf-8", "replace")
        for line in reversed(text.splitlines()):
            if (("Cmd: MAP LOAD FILE=" in line and "L_FactoryNight.umap" in line)
                    or ("LogPlayLevel" in line and "L_FactoryNight" in line)):
                return path, line.strip(), []
        problems.append("%s: readable, but no matching line in the last %d "
                        "bytes" % (path, tail_bytes))
    return None, None, problems


# ---------------------------------------------------------------------------
# Dry mode
# ---------------------------------------------------------------------------

def dry_plan():
    say("DRY plan -- no editor, no world, no writes")
    say("  map      : %s" % MAP)
    say("  method A : got=[round(roll,3),round(pitch,3),round(yaw,3)] == "
        "want=[round(exp,3)...]  (cmd_010.py:41-50)")
    say("  target   : AAA_Task_* SpotLights -> roll/pitch/yaw = %s"
        % (list(TASK_TARGET_RPY),))
    say("  roster   : %s (w33 receipt; any extras are judged by the same "
        "target)" % (list(KNOWN_TASK_LABELS),))
    say("  rule B   : AAA_* StaticMeshActors are yaw-only per the art table "
        "(roll=0, pitch=0)")
    say("  bounds   : span_i = sum_j |R_ij| * e_j, gated against 8-corner "
        "rotation (w18)")
    say("  tol      : rot=%.3f deg, bounds=%.3f cm, fingerprint=%.1f deg"
        % (ROT_TOL, BOUNDS_TOL, FINGERPRINT_TOL))
    say("  writes   : %s (only, and only when run in the editor)" % OUT)
    say("  command  : pwsh -File E:\\GNight\\_staging\\run_pyscript.ps1 "
        "-Script E:\\GNight\\_staging\\roadmap\\editor\\factory_rotator_probe.py "
        "-Tag factory_rotator_probe -TimeoutSeconds 900")


# ---------------------------------------------------------------------------
# In-editor probe
# ---------------------------------------------------------------------------

def _r3(rot):
    return [round(float(rot[0]), 3), round(float(rot[1]), 3),
            round(float(rot[2]), 3)]


def _v3(v):
    return [round(float(v.x), 3), round(float(v.y), 3), round(float(v.z), 3)]


def run_probe(unreal):
    errors = []      # read failures: any of these fail the verdict
    notes = []       # informational: do not fail the verdict
    recs = []
    summary = {
        "map": MAP, "out": OUT,
        "rot_order": "roll,pitch,yaw (degrees)",
        "task_target_rpy": list(TASK_TARGET_RPY),
        "rot_tol_deg": ROT_TOL, "bounds_tol_cm": BOUNDS_TOL,
        "verdict": "FAIL",
    }

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    for name, obj in (("LevelEditorSubsystem", les),
                      ("EditorActorSubsystem", eas),
                      ("UnrealEditorSubsystem", ues)):
        if obj is None:
            say("FATAL: %s unavailable" % name)
            summary["errors"] = ["%s unavailable" % name]
            _write(summary)
            return 2

    # ---- load ONCE, explicitly. EditorStartupMap is the park (AGENTS trap 7).
    loaded = None
    load_how = "LevelEditorSubsystem.load_level"
    try:
        loaded = les.load_level(MAP)
        say("load_level(%s) -> %r" % (MAP, loaded))
    except Exception as exc:  # noqa: BLE001 -- recorded, then fallback tried
        errors.append("load_level raised %s: %s" % (type(exc).__name__, exc))
        say("load_level RAISED %s: %s" % (type(exc).__name__, exc))
    if not loaded:
        load_how = "EditorLoadingAndSavingUtils.load_map"
        try:
            loaded = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
            say("load_map fallback -> %r" % (loaded,))
        except Exception as exc:  # noqa: BLE001 -- recorded, cannot load
            errors.append("load_map raised %s: %s" % (type(exc).__name__, exc))
            say("load_map RAISED %s: %s" % (type(exc).__name__, exc))
            loaded = None
    if not loaded:
        say("FATAL: could not load %s -- edit the launch (try -Rhi) and re-run"
            % MAP)
        summary["errors"] = errors + ["cannot load map"]
        _write(summary)
        return 2

    # ---- assert the map name THREE independent ways (AGENTS trap 7).
    w = ues.get_editor_world()
    way_world_name = w.get_name() if w else None
    way_world_path = w.get_path_name() if w else None
    way_level_package = None
    way_level_name = None
    try:
        cur = les.get_current_level()
        if cur is not None:
            way_level_name = cur.get_name()
            way_level_package = cur.get_outermost().get_name()
    except Exception as exc:  # noqa: BLE001 -- recorded as a failed assert
        errors.append("get_current_level raised %s: %s"
                      % (type(exc).__name__, exc))
    log_path, log_line, log_problems = engine_load_line()
    say("way1 get_current_level outermost = %r" % (way_level_package,))
    say("way1b get_current_level name      = %r" % (way_level_name,))
    say("way2 editor world get_name        = %r" % (way_world_name,))
    say("way2b editor world path           = %r" % (way_world_path,))
    say("way3 engine log line              = %r" % (log_line,))
    if log_line is None:
        say("way3 engine log                  = UNAVAILABLE (%s)"
            % ("; ".join(log_problems) if log_problems else "no matching line",))
    asserts = {
        "load_how": load_how,
        "way1_level_package": way_level_package,
        "way1b_level_name": way_level_name,
        "way2_world_name": way_world_name,
        "way2b_world_path": way_world_path,
        "way3_log_path": log_path,
        "way3_log_line": log_line,
        "way3_unavailable_reasons": log_problems,
    }
    ok1 = bool(way_level_package and
               way_level_package.endswith("L_FactoryNight"))
    ok2 = way_world_name == "L_FactoryNight"
    # way3 is the engine's own line and is gated only when readable (the
    # brief's "if readable"); its absence is recorded, never hidden.
    if not (ok1 and ok2):
        say("FATAL wrong world after load: way1=%r way2=%r way3=%r"
            % (way_level_package, way_world_name, log_line))
        summary["asserts"] = asserts
        summary["errors"] = errors + ["map assertion failed"]
        _write(summary)
        return 2
    if log_line is None:
        notes.append("way3 UNAVAILABLE: engine MAP LOAD line not readable (%s)"
                     % ("; ".join(log_problems) if log_problems
                        else "no matching line"))
    summary["asserts"] = asserts

    # ---- FULL census by real enumeration. find_actors filters LABEL, not
    # actor name (AGENTS 2.5) -- it is not used here.
    actors = list(eas.get_all_level_actors())
    say("actors enumerated: %d" % len(actors))
    class_hist = {}
    for a in actors:
        label = ""
        cls = "?"
        rec = {"label": label, "class": cls, "rot_rpy": None,
               "loc": None, "scale": None, "bounds_origin": None,
               "bounds_extent": None}
        try:
            label = a.get_actor_label()
            rec["label"] = label
        except Exception as exc:  # noqa: BLE001 -- recorded, actor still counted
            errors.append("label read failed on %r: %s: %s"
                          % (a, type(exc).__name__, exc))
        try:
            cls = a.get_class().get_name()
            rec["class"] = cls
        except Exception as exc:  # noqa: BLE001 -- recorded
            errors.append("%s: class read failed: %s: %s"
                          % (label, type(exc).__name__, exc))
        class_hist[cls] = class_hist.get(cls, 0) + 1
        try:
            r = a.get_actor_rotation()
            rec["rot_rpy"] = [float(r.roll), float(r.pitch), float(r.yaw)]
        except Exception as exc:  # noqa: BLE001 -- recorded
            errors.append("%s: rotation read failed: %s: %s"
                          % (label, type(exc).__name__, exc))
        try:
            rec["loc"] = _v3(a.get_actor_location())
            s = a.get_actor_scale3d()
            rec["scale"] = [float(s.x), float(s.y), float(s.z)]
        except Exception as exc:  # noqa: BLE001 -- recorded
            errors.append("%s: transform read failed: %s: %s"
                          % (label, type(exc).__name__, exc))
        try:
            o, e = a.get_actor_bounds(False)
            rec["bounds_origin"] = _v3(o)
            rec["bounds_extent"] = _v3(e)
        except Exception as exc:  # noqa: BLE001
            if cls == "StaticMeshActor":
                errors.append("%s: actor bounds read failed: %s: %s"
                              % (label, type(exc).__name__, exc))
            else:
                notes.append("%s (%s): actor bounds unavailable: %s: %s"
                             % (label, cls, type(exc).__name__, exc))
        recs.append(rec)
    summary["class_hist"] = class_hist
    summary["actors"] = len(actors)

    # ---- Gate A: AAA_Task_* SpotLights vs the fixed table target.
    task_recs = [r for r in recs
                 if r["class"] == "SpotLight"
                 and r["label"].startswith(TASK_LABEL_PREFIX)]
    other_spots = [r for r in recs
                   if r["class"] == "SpotLight"
                   and not r["label"].startswith(TASK_LABEL_PREFIX)]
    task_ok, task_bad = [], []
    seen = set()
    for rec in task_recs:
        seen.add(rec["label"])
        if rec["rot_rpy"] is None:
            # The read failure is already in errors (which fails the verdict);
            # count it as bad here so the actor is not silently omitted.
            task_bad.append(rec["label"])
            rec["verdict"] = "unread"
            say("TASK bad %-18s reason=rotation unread (see errors)"
                % rec["label"])
            continue
        got = _r3(rec["rot_rpy"])
        want = _r3(TASK_TARGET_RPY)
        delta = max(abs(rec["rot_rpy"][i] - TASK_TARGET_RPY[i])
                    for i in range(3))
        bug = (abs(rec["rot_rpy"][0] - TASK_BUG_RPY[0]) < FINGERPRINT_TOL
               and abs(rec["rot_rpy"][1] - TASK_BUG_RPY[1]) < FINGERPRINT_TOL)
        rec["delta_max_deg"] = round(delta, 4)
        rec["bug_fingerprint"] = bug
        if got == want:
            task_ok.append(rec["label"])
            rec["verdict"] = "ok"
            say("TASK ok  %-18s rot_rpy=%s delta_max=%.4f"
                % (rec["label"], got, delta))
        else:
            task_bad.append(rec["label"])
            rec["verdict"] = "bad"
            say("TASK bad %-18s rot_rpy=%s want=%s delta_max=%.4f%s"
                % (rec["label"], got, want, delta,
                   " FINGERPRINT=(-62,18,0)" if bug else ""))
        # w44's structural guard (cmd_010.py:52-55): a tilt row must have
        # roll ~ 0 and pitch != 0. Printed, not separately gated -- the
        # equality above already enforces it; this keeps the method visible.
        if abs(rec["rot_rpy"][0]) > 0.01:
            say("  GUARD roll is nonzero on %s: %s"
                % (rec["label"], got))
        if abs(rec["rot_rpy"][1]) < 0.01:
            say("  GUARD pitch is zero on %s: %s"
                % (rec["label"], got))
    task_missing = [lab for lab in KNOWN_TASK_LABELS if lab not in seen]
    for lab in task_missing:
        say("TASK MISSING %s (present in the w33 receipt roster)" % lab)
    if not task_recs:
        say("TASK none: no SpotLight labelled %s* on this map"
            % TASK_LABEL_PREFIX)
    for rec in other_spots:
        say("SPOT other %-18s rot_rpy=%s (not script-owned; census only)"
            % (rec["label"],
               _r3(rec["rot_rpy"]) if rec["rot_rpy"] is not None
               else "UNREAD"))

    # ---- Gate A (meshes) + Gate B: bounds self-consistency.
    sm_recs = [r for r in recs if r["class"] == "StaticMeshActor"]
    sm_ok, sm_bad, bounds_ok, bounds_bad, bounds_unread = [], [], [], [], []

    # index actors by label for the bounds pass (labels can repeat in
    # principle; get_all_level_actors is the enumeration, find_actors is
    # never used).
    actors_by_label = {}
    for a, rec in zip(actors, recs):
        actors_by_label.setdefault(rec["label"], []).append(a)

    for rec in sm_recs:
        label = rec["label"]
        script_owned = label.startswith(SCRIPT_ACTOR_PREFIX)
        if rec["rot_rpy"] is None:
            # The rotation read already failed and is in errors (which fails
            # the verdict); nothing below can be computed without it.
            rec["rot_verdict"] = "unread"
            rec["bounds_verdict"] = "unread"
            bounds_unread.append(label)
            continue
        roll, pitch, yaw = rec["rot_rpy"]
        if script_owned:
            if abs(roll) < ROT_TOL and abs(pitch) < ROT_TOL:
                sm_ok.append(label)
                rec["rot_verdict"] = "ok"
                say("SM ok  %-22s rot_rpy=%s"
                    % (label, _r3(rec["rot_rpy"])))
            else:
                sm_bad.append(label)
                rec["rot_verdict"] = "bad"
                say("SM bad %-22s rot_rpy=%s reason=script-owned prop "
                    "carries roll/pitch; the art table writes yaw only"
                    % (label, _r3(rec["rot_rpy"])))
        else:
            for fp_name, fp in (("FACTORY_TASK_BUG", TASK_BUG_RPY),
                                ("TOWER_WALL_BUG", (90.0, 0.0, 0.0))):
                if (abs(roll - fp[0]) < FINGERPRINT_TOL
                        and abs(pitch - fp[1]) < FINGERPRINT_TOL):
                    rec["suspect"] = fp_name
                    say("SUSPECT %-20s rot_rpy=%s fingerprint=%s "
                        "(not script-owned; reported, not a verdict)"
                        % (label, _r3(rec["rot_rpy"]), fp_name))
        # Gate B
        mine = actors_by_label.get(label) or []
        a = mine.pop(0) if mine else None
        if a is None:
            bounds_unread.append(label)
            rec["bounds_verdict"] = "unread"
            notes.append("%s: actor not retrievable for the bounds pass" % label)
            continue
        resid = None
        try:
            comp = a.static_mesh_component
        except Exception as exc:  # noqa: BLE001
            comp = None
            notes.append("%s: static_mesh_component unavailable: %s: %s"
                         % (label, type(exc).__name__, exc))
        mesh = None
        if comp is not None:
            try:
                mesh = comp.static_mesh
            except Exception as exc:  # noqa: BLE001
                notes.append("%s: component.static_mesh unavailable: %s: %s"
                             % (label, type(exc).__name__, exc))
        ext = None
        if mesh is not None:
            try:
                b = mesh.get_bounds()
                ext = getattr(b, "box_extent", None)
            except Exception as exc:  # noqa: BLE001
                notes.append("%s: mesh.get_bounds failed: %s: %s"
                             % (label, type(exc).__name__, exc))
        if ext is None or rec["bounds_extent"] is None or rec["scale"] is None:
            bounds_unread.append(label)
            rec["bounds_verdict"] = "unread"
            notes.append("%s: bounds gate not runnable (mesh/extent/scale "
                         "unavailable)" % label)
            continue
        # local full span = 2 * half-extent; scale is the actor's world scale
        e = (2.0 * float(ext.x) * rec["scale"][0],
             2.0 * float(ext.y) * rec["scale"][1],
             2.0 * float(ext.z) * rec["scale"][2])
        meas = (2.0 * rec["bounds_extent"][0],
                2.0 * rec["bounds_extent"][1],
                2.0 * rec["bounds_extent"][2])
        pred = formula_span(e, roll, pitch, yaw)
        resid = max(abs(pred[i] - meas[i]) for i in range(3))
        # Second chance before calling it a defect (project lesson: a fit
        # miss can be the instrument, w18_RECEIPT.md:77-89). Compose the
        # component's own relative scale if it differs from identity.
        if resid > BOUNDS_TOL and comp is not None:
            try:
                rel = comp.get_editor_property("relative_scale3d")
                e2 = (e[0] * float(rel.x), e[1] * float(rel.y),
                      e[2] * float(rel.z))
                pred2 = formula_span(e2, roll, pitch, yaw)
                resid2 = max(abs(pred2[i] - meas[i]) for i in range(3))
                rec["relative_scale3d"] = [float(rel.x), float(rel.y),
                                           float(rel.z)]
                if resid2 < resid:
                    resid = resid2
                    rec["bounds_fit_used_component_scale"] = True
            except Exception as exc:  # noqa: BLE001
                notes.append("%s: relative_scale3d unavailable: %s: %s"
                             % (label, type(exc).__name__, exc))
        rec["bounds_resid_cm"] = round(resid, 4)
        if resid <= BOUNDS_TOL:
            bounds_ok.append(label)
            rec["bounds_verdict"] = "ok"
        else:
            bounds_bad.append(label)
            rec["bounds_verdict"] = "bad"
            say("BOUNDS bad %-18s resid=%.3f cm rot_rpy=%s "
                "pred=%s meas=%s"
                % (label, resid, _r3([roll, pitch, yaw]),
                   tuple(round(v, 2) for v in pred),
                   tuple(round(v, 2) for v in meas)))

    # ---- verdict
    summary.update({
        "static_mesh": len(sm_recs),
        "spotlights": len(task_recs) + len(other_spots),
        "task_ok": task_ok, "task_bad": task_bad,
        "task_missing": task_missing,
        "sm_ok": sm_ok, "sm_bad": sm_bad,
        "bounds_ok": len(bounds_ok), "bounds_bad": bounds_bad,
        "bounds_unread": bounds_unread,
        "suspects": [r["label"] for r in recs if r.get("suspect")],
        "errors": errors, "notes": notes,
        "census": recs,
    })
    fail = []
    if task_bad:
        fail.append("task_bad=%d" % len(task_bad))
    if task_missing:
        fail.append("task_missing=%d" % len(task_missing))
    if sm_bad:
        fail.append("sm_bad=%d" % len(sm_bad))
    if bounds_bad:
        fail.append("bounds_bad=%d" % len(bounds_bad))
    if not task_recs:
        fail.append("no AAA_Task_* SpotLights found")
    if errors:
        fail.append("errors=%d" % len(errors))
    verdict = "PASS" if not fail else "FAIL"
    summary["verdict"] = verdict
    summary["fail_reasons"] = fail
    say("SUMMARY actors=%d static_mesh=%d spotlights=%d task_ok=%d "
        "task_bad=%d task_missing=%d sm_ok=%d sm_bad=%d bounds_ok=%d "
        "bounds_bad=%d bounds_unread=%d suspects=%d errors=%d notes=%d"
        % (len(actors), len(sm_recs), len(task_recs) + len(other_spots),
           len(task_ok), len(task_bad), len(task_missing), len(sm_ok),
           len(sm_bad), len(bounds_ok), len(bounds_bad),
           len(bounds_unread), len(summary["suspects"]), len(errors),
           len(notes)))
    say("VERDICT %s%s" % (verdict,
                          (" (" + ", ".join(fail) + ")") if fail else ""))
    _write(summary)
    say("wrote %s" % OUT)
    say("FROTP DONE")
    return 0


def _write(payload):
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1, default=str)
    except OSError as exc:
        say("FATAL: cannot write %s: %s: %s"
            % (OUT, type(exc).__name__, exc))


def main():
    global _UNREAL
    math_gate()
    if DRY:
        dry_plan()
    try:
        import unreal
    except ImportError as exc:
        if DRY:
            say("DRY: unreal is not importable here (%s: %s) -- expected "
                "outside the editor; syntax and math gate are the local "
                "validation" % (type(exc).__name__, exc))
            return 0
        raise
    _UNREAL = unreal
    if DRY:
        say("DRY: unreal IS importable (inside the editor); not loading the "
            "map, not touching any actor")
        return 0
    return run_probe(unreal)


if __name__ == "__main__":
    raise SystemExit(main())
