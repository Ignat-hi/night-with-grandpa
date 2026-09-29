"""measure_patrol.py -- STEP 5 DELIVERABLE.  READ-ONLY DIAGNOSTIC.

WHAT THIS IS
============
The one remaining AI defect is that GNThreat does not patrol.  Every lane so far
has measured the WRONG thing: the position (always 0 cm) and the move request
(always "succeeds").  Those two facts together cannot distinguish

    (A) the request ABORTS, so the pawn is never told to move, from
    (B) the request HOLDS a live destination, and the pawn physically cannot move

and the two have completely different fixes.  This script measures the
distinguishing quantities, per tick, in a real PIE session on the real
L_ParkNight with its real baked navmesh.

WHAT IT READS, AND WHY IT IS READABLE AT ALL
============================================
The obvious calls are NOT reachable from Python, and that is the whole reason
this file probes instead of assuming:

  * UPathFollowingComponent::GetStatus()   -- PathFollowingComponent.h, INLINE,
                                               no UFUNCTION  -> NOT reflected.
  * UPathFollowingComponent::GetPath()     -- INLINE, returns FNavPathSharedPtr.
  * UPathFollowingComponent::GetStatusDesc() -- AIMODULE_API FString, no UFUNCTION.
  * UPathFollowingComponent::HasValidPath()  -- INLINE, and it is the literal
                                                 `Path.IsValid() && Path->IsValid()`
                                                 the brief asks for.

  None of those are UFUNCTIONs, so `unreal` cannot call them.  What IS reflected
  is the AAIController forwarder layer, and it is enough:

  * AAIController::GetMoveStatus()               UFUNCTION(BlueprintCallable)
        -- this IS the path-following status, forwarded.
  * AAIController::HasPartialPath()              UFUNCTION(BlueprintCallable)
        -- true when the current path is PARTIAL, i.e. it does not reach the
           destination.  Combined with the status histogram this reconstructs
           the path-validity picture that HasValidPath() would have given.
  * AAIController::GetPathFollowingComponent()   UFUNCTION(BlueprintCallable)
  * UCharacterMovementComponent::CurrentFloor    UPROPERTY(VisibleInstanceOnly,
        BlueprintReadOnly) -- so CurrentFloor.bWalkableFloor IS readable, which
        is the third measurement.

So: status = YES.  path validity = PARTIAL (HasPartialPath proxy, and the exact
inline HasValidPath() is proven unreadable and recorded as such).  floor hit =
YES, bWalkableFloor read straight off CurrentFloor.

IT CHANGES NO ASSET.  It loads a map, runs PIE, reads, writes a text report, and
stops PIE.  It does not save anything and does not touch a .uasset.

THE PIE-START PROBE
===================
Whether PIE can be started from a -ExecutePythonScript run is not assumed, it is
probed: the script enumerates the candidate entry points, prints which exist,
and calls the first that does.  If none does, it says so LOUDLY and writes a
report saying so, rather than exiting quietly and letting someone read an empty
file as "no problem found" -- which is the exact failure this project has been
paying for repeatedly.
"""

import json
import os
import time
import traceback

OUT = r"E:\GNight\_staging\build\patrol_measurement.txt"
JSON_OUT = r"E:\GNight\_staging\build\patrol_measurement.json"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

DURATION_S = 60.0
SAMPLE_PERIOD_S = 0.25

import unreal

_lines = []


def say(msg):
    unreal.log("PATROL_MEASURE: %s" % msg)
    _lines.append(str(msg))


def dump():
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(_lines))
    except Exception as exc:
        unreal.log("PATROL_MEASURE: could not write %s: %s" % (OUT, exc))


# ---------------------------------------------------------------- reflection probe
def probe():
    """Record exactly which of the interesting calls this build exposes.

    NOTE ON A MEASURED TRAP: hasattr() on the CLASS object is NOT a valid probe in
    UE Python.  The first run of this script reported GetMoveStatus / HasPartialPath
    / GetPathFollowingComponent as "ABSENT (not reflected)" -- and then the very
    same script successfully CALLED get_path_following_component() and
    has_partial_path() on the live controller.  The class object simply does not
    expose the UFUNCTION members the way dir()/hasattr() expect; they resolve on
    the instance.  So the authoritative probe is the per-sample call, and this
    function only records the expectation.  The verdict is taken from the samples.
    """
    say("=== REFLECTION PROBE (expectation only -- see the note in the source) ===")
    say("  class-level hasattr() is UNRELIABLE in UE Python and is reported below")
    say("  for completeness only. The authoritative reading is the per-sample call.")
    try:
        ac = unreal.AIController
        for nm, why in (
            ("GetMoveStatus", "UFUNCTION(BlueprintCallable) -> the path-following status"),
            ("HasPartialPath", "UFUNCTION(BlueprintCallable) -> path-reaches-destination proxy"),
            ("GetPathFollowingComponent", "UFUNCTION(BlueprintCallable)"),
            ("GetStatus", "PathFollowingComponent.h INLINE -> genuinely NOT reflected"),
            ("GetStatusDesc", "no UFUNCTION -> genuinely NOT reflected"),
            ("HasValidPath", "PathFollowingComponent.h INLINE -> genuinely NOT reflected"),
        ):
            say("  unreal.AIController.%-30s class_attr=%-5s   %s"
                % (nm, hasattr(ac, nm), why))
    except Exception as exc:
        say("  AIController probe failed: %s" % exc)
    return {}


# ---------------------------------------------------------------- PIE start probe
def find_pie_starter():
    """Return (callable, description) for whatever can start PIE, else (None, why)."""
    attempts = []

    # 1. EditorLevelLibrary -- the classic, deprecated-but-present entry point.
    try:
        ell = unreal.EditorLevelLibrary
        for nm in ("editor_play_simulate", "editor_play_in_viewport", "editor_request_begin_play"):
            if hasattr(ell, nm):
                attempts.append((getattr(ell, nm), "unreal.EditorLevelLibrary.%s()" % nm))
    except Exception as exc:
        say("  EditorLevelLibrary: %s" % exc)

    # 2. Any editor subsystem exposing a play-ish method.
    for sub in ("LevelEditorSubsystem", "UnrealEdSubsystem"):
        try:
            s = unreal.get_editor_subsystem(getattr(unreal, sub))
            d = [m for m in dir(s)
                 if ("play" in m.lower() or "simulat" in m.lower()) and not m.startswith("_")]
            say("  %s play-ish methods: %s" % (sub, d))
            for nm in d:
                if nm.lower().startswith("editor_play"):
                    attempts.append((getattr(s, nm), "%s.%s()" % (sub, nm)))
        except Exception as exc:
            say("  %s: %s" % (sub, exc))

    if attempts:
        return attempts[0]
    return (None, "no PIE-start entry point found; candidates probed: EditorLevelLibrary, "
                  "LevelEditorSubsystem, UnrealEdSubsystem")


# ---------------------------------------------------------------- world / actor find
def pie_world():
    for getter in ("get_game_world", "get_editor_world"):
        try:
            ell = unreal.EditorLevelLibrary
            if hasattr(ell, getter):
                w = getattr(ell, getter)()
                if w is not None:
                    return w
        except Exception:
            pass
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEdSubsystem).get_game_world()
    except Exception:
        return None


def find_threat(world):
    """The threat pawn, by class-name match so no Python binding of GNThreat is needed."""
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character)
    except Exception as exc:
        say("  get_all_actors_of_class failed: %s" % exc)
        return None
    for a in actors:
        try:
            cn = a.get_class().get_name()
        except Exception:
            continue
        if "Threat" in cn:
            say("  found pawn: %s  class=%s" % (a.get_name(), cn))
            return a
    say("  %d Character actors, none whose class name contains 'Threat'" % len(actors))
    return None


def world_time(w):
    """World seconds, to prove the world is actually advancing."""
    if w is None:
        return None
    try:
        return float(unreal.SystemLibrary.get_game_time_in_seconds(w))
    except Exception:
        return None


def movement_comp(pawn):
    for c in pawn.get_components_by_class(unreal.CharacterMovementComponent):
        return c
    return None


# ---------------------------------------------------------------- one sample
def sample(pawn, n):
    row = {"n": n, "t": round(time.time() - T0, 2)}
    try:
        loc = pawn.get_actor_location()
        row["x"], row["y"], row["z"] = loc.x, loc.y, loc.z
    except Exception as exc:
        row["err_loc"] = str(exc)
        return row

    ctrl = None
    try:
        ctrl = pawn.get_controller()
    except Exception:
        pass
    if ctrl is None:
        row["err_ctrl"] = "no controller"
        return row

    try:
        st = ctrl.get_move_status()
        # UE Python returns an enum OBJECT named 'PathFollowingStatus'.  int() on it
        # raises, so record the token AND the value rather than guessing one:
        #   Idle=0 Waiting=1 Paused=2 Moving=3
        row["status"] = str(st)
        v = getattr(st, "value", None)
        if v is None and hasattr(st, "get_editor_property"):
            try:
                v = st.get_editor_property("value")
            except Exception:
                v = None
        row["status_val"] = v if isinstance(v, int) else None
    except Exception as exc:
        row["err_status"] = str(exc)
    try:
        row["partial"] = bool(ctrl.has_partial_path())
    except Exception as exc:
        row["err_partial"] = str(exc)
    try:
        pfc = ctrl.get_path_following_component()
        row["has_pfc"] = pfc is not None
        if pfc is not None:
            # the inline ones, proven absent, recorded explicitly
            row["pfc_hasstatus"] = hasattr(pfc, "get_status")
            row["pfc_hasvalidpath"] = hasattr(pfc, "has_valid_path")
    except Exception as exc:
        row["err_pfc"] = str(exc)

    mc = movement_comp(pawn)
    if mc is not None:
        try:
            cf = mc.get_editor_property("current_floor")
            row["walkable"] = bool(cf.get_editor_property("walkable_floor"))
            try:
                ld = cf.get_editor_property("line_dist")
                row["line_dist"] = round(float(ld), 2)
            except Exception:
                pass
            try:
                nrm = cf.get_editor_property("impact_normal")
                row["n_z"] = round(float(nrm.z), 3)
            except Exception:
                pass
        except Exception as exc:
            row["err_floor"] = str(exc)
    else:
        row["err_mc"] = "no CharacterMovementComponent"
    return row


# ---------------------------------------------------------------- state
T0 = time.time()
_state = {"samples": [], "last": 0.0, "pawn": None}


def _tick(delta):
    try:
        if time.time() - T0 > DURATION_S:
            finish()
            return False
        if time.time() - _state["last"] < SAMPLE_PERIOD_S:
            return True
        _state["last"] = time.time()

        w = pie_world()
        if _state["pawn"] is None:
            if w is None:
                return True
            _state["pawn"] = find_threat(w)
            if _state["pawn"] is None:
                return True
        row = sample(_state["pawn"], len(_state["samples"]))
        _state["samples"].append(row)
        if len(_state["samples"]) % 10 == 1:
            say("  t=%6.1fs  %s" % (row["t"], json.dumps(row)))
        # Dump as we go, so a process that dies at t=40s still leaves evidence on
        # disk.  A run that only writes at the end is a run that can report nothing.
        if len(_state["samples"]) % 40 == 0:
            dump()
        return True
    except Exception:
        say("TICK EXCEPTION:\n" + traceback.format_exc())
        finish()
        return False


def finish():
    try:
        if _state["handle"] is not None:
            unreal.unregister_slate_post_tick_callback(_state["handle"])
    except Exception:
        pass
    analyse()
    try:
        unreal.EditorLevelLibrary.editor_request_end_play()
    except Exception:
        pass
    dump()
    unreal.log("PATROL_MEASURE: DONE -- report at %s" % OUT)


# ---------------------------------------------------------------- analysis
def analyse():
    S = _state["samples"]
    say("")
    say("=== RESULT ===")
    say("samples collected: %d over %.0f s" % (len(S), DURATION_S))
    if not S:
        say("NO SAMPLES. The measurement did not happen -- this is NOT a 'no bug' result.")
        return

    good = [r for r in S if "x" in r]
    say("samples with a position: %d" % len(good))
    if not good:
        say("NO POSITIONS. Sample errors: %s" % json.dumps(S[:3]))
        return

    xs = [r["x"] for r in good]
    ys = [r["y"] for r in good]
    zs = [r["z"] for r in good]
    say("x range = %.1f cm   (min %.1f  max %.1f)" % (max(xs) - min(xs), min(xs), max(xs)))
    say("y range = %.1f cm   (min %.1f  max %.1f)" % (max(ys) - min(ys), min(ys), max(ys)))
    say("z range = %.1f cm   (min %.1f  max %.1f)" % (max(zs) - min(zs), min(zs), max(zs)))

    x0, y0, z0 = xs[0], ys[0], ys[0]
    x0, y0, z0 = good[0]["x"], good[0]["y"], good[0]["z"]
    d = [((r["x"] - x0) ** 2 + (r["y"] - y0) ** 2 + (r["z"] - z0) ** 2) ** 0.5 for r in good]
    say("max distance from start = %.1f cm" % max(d))
    say("START  x=%.1f y=%.1f z=%.1f" % (x0, y0, z0))
    last = good[-1]
    say("END    x=%.1f y=%.1f z=%.1f" % (last["x"], last["y"], last["z"]))

    # cumulative walked distance, so 'moved a little then stopped' is distinguishable
    walked = 0.0
    for i in range(1, len(good)):
        walked += (((good[i]["x"] - good[i - 1]["x"]) ** 2 +
                    (good[i]["y"] - good[i - 1]["y"]) ** 2 +
                    (good[i]["z"] - good[i - 1]["z"]) ** 2) ** 0.5)
    say("cumulative path length walked = %.1f cm" % walked)

    def hist(key):
        h = {}
        for r in good:
            if key in r:
                h[str(r[key])] = h.get(str(r[key]), 0) + 1
        return h

    say("")
    say("--- PATH FOLLOWING (the decisive measurement) ---")
    say("GetMoveStatus() histogram          : %s" % json.dumps(hist("status")))
    say("  (0=Idle 1=Waiting 2=Paused 3=Moving -- verify against EPathFollowingStatus)")
    say("HasPartialPath() histogram         : %s" % json.dumps(hist("partial")))
    say("HasPathFollowingComponent histogram: %s" % json.dumps(hist("has_pfc")))
    say("pfc exposes get_status()           : %s" % json.dumps(hist("pfc_hasstatus")))
    say("pfc exposes has_valid_path()       : %s" % json.dumps(hist("pfc_hasvalidpath")))

    say("")
    say("--- FLOOR HIT (the third measurement) ---")
    say("CurrentFloor.bWalkableFloor        : %s" % json.dumps(hist("walkable")))
    say("CurrentFloor.LineDist histogram    : %s" % json.dumps(hist("line_dist")))

    say("")
    say("--- SAMPLE ERRORS (if any) ---")
    for k in ("err_loc", "err_ctrl", "err_status", "err_partial", "err_pfc", "err_floor", "err_mc"):
        h = hist(k)
        if h:
            say("  %s: %s" % (k, json.dumps(h)))

    say("")
    say("--- first 12 raw samples ---")
    for r in S[:12]:
        say("  " + json.dumps(r))
    say("--- last 6 raw samples ---")
    for r in S[-6:]:
        say("  " + json.dumps(r))

    say("")
    say("--- VERDICT ON THE TWO HYPOTHESES ---")
    st_h = hist("status")
    moved = max(d) > 1.0 if good else False
    hold = any(k.startswith(("Moving", "PathFollowingStatus.MOVING")) for k in st_h)
    idle = any(k.startswith(("Idle", "PathFollowingStatus.IDLE")) for k in st_h)
    if hold and not moved:
        say("  (B) THE REQUEST HOLDS A LIVE DESTINATION AND THE PAWN CANNOT MOVE.")
        say("      -> GetMoveStatus reported MOVING while x/y range stayed at ~0.")
        say("      -> the fault is BELOW path following: the movement/collision layer, not the navmesh request.")
    elif idle and not moved:
        say("  (A) THE REQUEST DOES NOT PERSIST: status is IDLE for the whole window,")
        say("      i.e. no path is being followed at all. The fault is in the request/hold logic.")
    else:
        say("  INCONCLUSIVE -- read the histograms above; neither (A) nor (B) matched cleanly.")
    say("  bWalkableFloor histogram: %s" % json.dumps(hist("walkable")))

    try:
        with open(JSON_OUT, "w", encoding="utf-8") as fh:
            json.dump(S, fh, indent=1)
    except Exception:
        pass


# ---------------------------------------------------------------- main
def main():
    _state["handle"] = None
    say("PATROL MEASUREMENT -- read-only, changes no asset")
    say("map=%s  duration=%.0fs  period=%.2fs" % (MAP, DURATION_S, SAMPLE_PERIOD_S))
    probe()

    say("")
    say("=== LOADING MAP ===")
    try:
        ok = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
        say("  load_map(%s) -> %s" % (MAP, ok))
    except Exception as exc:
        say("  load_map FAILED: %s" % exc)

    say("")
    say("=== STARTING PIE ===")
    starter, desc = find_pie_starter()
    if starter is None:
        say("*** COULD NOT START PIE: %s" % desc)
        say("*** THE MEASUREMENT DID NOT RUN. This is not evidence about the bug.")
        dump()
        return
    say("  using %s" % desc)
    try:
        starter()
        say("  PIE start call returned")
    except Exception as exc:
        say("  PIE start raised: %s" % exc)
        say("  traceback:\n" + traceback.format_exc())

    time.sleep(4.0)
    w = pie_world()
    say("  pie_world -> %s" % (w.get_name() if w else "None"))

    # ------------------------------------------------------------------
    # WHY THIS IS A SYNCHRONOUS LOOP AND NOT A TICK CALLBACK
    # ------------------------------------------------------------------
    # MEASURED, twice, not guessed: a -ExecutePythonScript run is SINGLE-SHOT.
    # The engine requests exit the moment the script returns, and the ~2 minutes
    # of log traffic after the script ends is the SHUTDOWN sequence (RHI teardown,
    # EOS SDK), not runtime.  Both earlier attempts registered
    # register_slate_post_tick_callback and got exactly ONE sample, at t=6.6s --
    # the single Slate tick that happens between registration and exit.  So the
    # async pattern cannot produce a 90-second trace and was abandoned.
    #
    # The question that decides everything is whether the PIE world ticks while
    # THIS script is still running.  If it does, a blocking sample loop measures a
    # live world.  world time is sampled twice around a sleep to answer that
    # explicitly rather than leaving it implied.
    # ------------------------------------------------------------------
    say("")
    say("=== DOES THE PIE WORLD TICK WHILE THIS SCRIPT BLOCKS? ===")
    t_a = world_time(w)
    say("  world time before sleep = %s" % t_a)
    time.sleep(3.0)
    t_b = world_time(w)
    say("  world time after  3.0s = %s" % t_b)
    advancing = (t_a is not None and t_b is not None and (t_b - t_a) > 0.05)
    say("  WORLD IS ADVANCING: %s  (delta=%s)"
        % (advancing, (round(t_b - t_a, 3) if (t_a is not None and t_b is not None) else "n/a")))
    if not advancing:
        say("  *** WORLD DOES NOT TICK. A blocking loop would measure a frozen")
        say("  *** world and every position would be identical BY CONSTRUCTION.")
        say("  *** Any 'x range = 0' produced that way is an ARTIFACT of the")
        say("  *** measurement, not evidence about the bug. Reported as such.")

    say("")
    say("=== SAMPLING (blocking, %.0f s) ===" % DURATION_S)
    _state["pawn"] = find_threat(w)
    deadline = time.time() + DURATION_S
    n = 0
    while time.time() < deadline:
        if _state["pawn"] is None:
            w2 = pie_world()
            if w2 is not None:
                _state["pawn"] = find_threat(w2)
            if _state["pawn"] is None:
                time.sleep(0.5)
                continue
        row = sample(_state["pawn"], n)
        _state["samples"].append(row)
        n += 1
        if n % 10 == 1:
            say("  t=%6.1fs  %s" % (row["t"], json.dumps(row)))
        if n % 40 == 0:
            dump()
        time.sleep(SAMPLE_PERIOD_S)
    say("  collected %d samples" % len(_state["samples"]))
    analyse()
    dump()
    say("PATROL_MEASURE: DONE -- report at %s" % OUT)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        say("MAIN EXCEPTION:\n" + traceback.format_exc())
        dump()
