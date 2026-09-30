# -*- coding: utf-8 -*-
"""
AI INPUT HARNESS -- can Grandpa reach Stalk and Charge without a keyboard?

WHAT THIS DOES
==============
Outcome #5 needs AGNThreat to leave Wander. The chain is real:

  GNCharacter.cpp:299   if (!bDead && GetVelocity().Size() > 40.0f)
  GNCharacter.cpp:302     if (DistSinceLastStep >= FootstepIntervalDistance)
  GNCharacter.cpp:305       EmitFootstepNoise()
  GNCharacter.cpp:1620      UAISense_Hearing::ReportNoiseEvent(...)
  GNThreat.cpp:1266         AGNThreat::OnPerceptionUpdated

Three substitute input methods were already measured and FAILED: a teleport
gives zero velocity; one MCP python step means no tick between write and read;
poking CharMoveComp.Velocity is overwritten from input next tick. The recorded
conclusion was "the unblocking input is a human at the keyboard".

THIS SCRIPT DISPUTES THAT CONCLUSION. Gravity is an input source.

  A fall is the only source of velocity available to a bridge that cannot
  synthesize a key. It is genuine physics velocity written by
  UCharacterMovementComponent -- not a poked value -- so the 40 cm/s gate at
  GNCharacter.cpp:299 passes honestly. And the same fall ends in Landed(),
  which calls MakeNoiseForAI(LandingNoiseLoudness) at GNCharacter.cpp:740
  with NO input at all.

  The window is narrow and this is the whole trick:

    FootstepIntervalDistance = 120.0f   GNCharacter.h:1051
    FallDeathHeight          = 150.0f   GNCharacter.h:1067

  Landed() at :730 triggers TriggerDeath() and RETURNS if the drop exceeds
  150 cm, so the landing noise never fires. The footstep at :302 needs 120 cm
  of travel. So a drop in [120, 150] does BOTH, and a drop outside it does
  neither. Target 135 cm: 15 cm of margin on each side.

    walk    loudness 0.55  >= StalkHearingThreshold  0.30  -> STALK
    landing loudness 0.90  >= ChargeHearingThreshold 0.75  -> CHARGE

  One fall of 135 cm should reach BOTH target states.

WHAT IT RUNS ON
===============
An editor tick callback (navpatrol.py house pattern), so real PIE ticks pass
between phases. That is what repairs failure #2: the velocity is read on tick
N+k after the write on tick N, never in the same Python step.

WHAT IT STILL CANNOT PROVE
==========================
Read this before believing a green line.

1. IT PROVES NOTHING IF PIE IS NOT RUNNING. Gravity and Landed() only exist
   during real world ticks. In the editor world the actor is frozen and this
   script will report NO_PIE_WORLD. That is a setup failure, not a game bug.

2. IT PROVES NOTHING IF THE THREAT IS TOO FAR OR DISABLED. Hearing is linear
   with no ceiling (AISense_Hearing.cpp:147): audible = HearingRange *
   Loudness, and HearingRange is 4000 cm (GNThreat.h:98). Walk is audible to
   2200 cm (22 m), the landing to 3600 cm (36 m). The script measures this and
   reports PRECONDITION_FAILED rather than a false pass. A human at the
   keyboard walking 22 m away is NOT equivalent to a fall next to him, and
   this harness only models the latter.

3. A POSITIVE RESULT PROVES THE PROMOTION LOGIC, NOT THE MOVEMENT. Grandpa
   can be promoted to Charge by hearing you land while standing still, frozen
   at z=113 (the nav_patrol_report.txt defect). This harness deliberately does
   not touch that. Stalk+Charge and "he actually walks at you" are separate
   outcomes and only the first is in scope here.

4. IT CANNOT INJECT A KEY, AND NOTHING ON THE BRIDGE CAN. Verified in the 5.8
   source, not assumed:
     - InjectInputForTesting / InputKeyForTesting: 0 hits in the entire
       Engine tree. UInputAction has no test hook; EnhancedInputComponent.h
       has no injection member.
     - UPlayerInput::InputKey (PlayerInput.h:618 and :622) carries no
       UFUNCTION macro, so neither overload is reflection-exposed and the
       Python bridge cannot call it.
   So the tick-separated-input route (option 2) is unreachable from Python and
   is only available to a C++ automation test. See the report.

5. EMITFOOTSTEPNOISE IS PRIVATE. AGNCharacter.h:851 sits under private: (:829)
   and MakeNoiseForAI at :924 is a bare UFUNCTION() with no BlueprintCallable,
   so neither is reachable from Python. There is no synthetic-footstep seam
   without editing Source, which this lane must not do. The fall route was
   chosen because it needs no Source edit at all.

VERDICT IS NEVER ASSERTED AS TRUE BY THIS SCRIPT. It reports measurements and
labels each one PROVEN / NOT_PROVEN / UNVERIFIED.

Run: inside the editor with L_ParkNight in PIE. Reads the threat state through
the reflection-exposed GetThreatState() (GNThreat.h:174), not by log-scraping.
Pure ASCII (fix_navmesh.py:652 convention).
"""

import math
import traceback

import unreal

OUT = r"E:\GNight\_staging\ai_input_harness_report.txt"

# --- the window, from the header constants. Do not drift these. -------------
FOOTSTEP_INTERVAL_CM = 120.0   # GNCharacter.h:1051
FALL_DEATH_CM = 150.0          # GNCharacter.h:1067
VELOCITY_GATE_CM_S = 40.0      # GNCharacter.cpp:299
DROP_TARGET_CM = 135.0         # midpoint of [120, 150]
DROP_TOLERANCE_CM = 6.0

# audible = HearingRange(4000) * loudness, GNThreat.h:98
AUDIBLE_WALK_CM = 4000.0 * 0.55
AUDIBLE_LAND_CM = 4000.0 * 0.90

SETTLE_S = 20.0        # wait for PIE + nav before touching anything
FALL_WATCH_S = 12.0    # longest fall we will wait out
HANG_S = 60.0          # no-PIE abort

_s = {
    "phase": 0, "t": 0.0, "pie_t": None,
    "threat": None, "player": None, "cmov": None,
    "floor_z": None, "drop_cm": None, "start_z": None,
    "base_state": None, "states": [], "dist_cm": None,
    "peak_speed": 0.0, "peak_state": "?", "dead": None,
    "landed_z": None, "landed": False, "speed_at_write": None,
    "precond": [], "samples": 0,
}

_l = []


def out(m):
    _l.append(str(m))
    try:
        unreal.log("[AIHARNESS] " + str(m))
    except Exception:
        pass


def flush():
    try:
        with open(OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_l))
    except Exception:
        pass


def game_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception:
        return None


def state_name(pwn):
    """GetThreatState() is BlueprintPure (GNThreat.h:174)."""
    try:
        v = pwn.get_threat_state()
        return str(v).split(".")[-1]
    except Exception:
        return "?"


def find_threat(w):
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character):
        if "Threat" in a.get_name():
            return a
    return None


def find_player(w):
    try:
        p = unreal.GameplayStatics.get_player_pawn(w, 0)
        if p is not None:
            return p
    except Exception:
        pass
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character):
        n = a.get_name()
        if "Threat" not in n:
            return a
    return None


def trace_floor(w, x, y, ztop):
    """Line trace straight down. Returns hit Z or None.

    The BlueprintCallable overload (KismetSystemLibrary.h:1270) takes
    DrawDebugType and has an FHitResult& OUT param, so the Python binding
    returns a TUPLE (bHit, FHitResult) -- not a hit object. Both shapes are
    handled here because this lane cannot execute the bridge to confirm which
    one the binding actually hands back, and a wrong guess must degrade to a
    reported precondition failure, never to a silent zero.
    """
    try:
        start = unreal.Vector(x, y, ztop)
        end = unreal.Vector(x, y, ztop - 4000.0)
        res = unreal.SystemLibrary.line_trace_single(
            w, start, end,
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False, [], unreal.DrawDebugTrace.NONE)
    except Exception as e:
        out("  trace ERR %s" % e)
        return None

    hit = None
    if isinstance(res, (tuple, list)):
        for part in res:
            if part is not None and hasattr(part, "get_editor_property"):
                hit = part
                break
        if hit is None:
            return None
    elif res is not None and hasattr(res, "get_editor_property"):
        hit = res
    else:
        return None

    try:
        if not bool(hit.get_editor_property("blocking_hit")):
            return None
        p = hit.get_editor_property("impact_point")
        return float(p.z)
    except Exception as e:
        out("  trace read ERR %s" % e)
        return None


# --------------------------------------------------------------------------
def setup():
    w = game_world()
    if w is None:
        out("no PIE world")
        return False

    threat = find_threat(w)
    player = find_player(w)
    if threat is None:
        out("no threat actor")
        return False
    if player is None:
        out("no player pawn")
        return False

    _s["threat"] = threat
    _s["player"] = player
    _s["base_state"] = state_name(threat)
    out("threat=%s  player=%s" % (threat.get_name(), player.get_name()))
    out("baseline threat state=%s" % _s["base_state"])

    try:
        en = bool(threat.is_threat_enabled())
        out("threat enabled=%s" % en)
        if not en:
            _s["precond"].append("THREAT DISABLED (IsThreatEnabled false)")
    except Exception as e:
        out("  IsThreatEnabled ERR %s" % e)
        _s["precond"].append("IsThreatEnabled unreadable: %s" % e)

    tl = threat.get_actor_location()
    pl = player.get_actor_location()
    _s["dist_cm"] = math.sqrt((pl.x - tl.x) ** 2 + (pl.y - tl.y) ** 2
                              + (pl.z - tl.z) ** 2)
    out("player=(%.1f,%.1f,%.1f) threat=(%.1f,%.1f,%.1f) dist=%.0fcm"
        % (pl.x, pl.y, pl.z, tl.x, tl.y, tl.z, _s["dist_cm"]))
    out("audible: walk<=%.0fcm  landing<=%.0fcm"
        % (AUDIBLE_WALK_CM, AUDIBLE_LAND_CM))
    if _s["dist_cm"] > AUDIBLE_WALK_CM:
        _s["precond"].append(
            "PLAYER %.0fcm AWAY > walk audibility %.0fcm -- this harness "
            "CANNOT reproduce a distant approach" % (_s["dist_cm"], AUDIBLE_WALK_CM))

    fz = trace_floor(w, pl.x, pl.y, pl.z + 300.0)
    if fz is None:
        fz = trace_floor(w, pl.x, pl.y, pl.z + 100.0)
    if fz is None:
        out("no floor under player; falling back to player Z")
        fz = float(pl.z)
        _s["precond"].append("FLOOR TRACE FAILED, assumed player Z as ground")
    _s["floor_z"] = float(fz)
    out("floor_z=%.1f (player was at z=%.1f)" % (fz, pl.z))

    # --- THE WRITE -------------------------------------------------------
    # Full explicit transform. AGENTS.md 2.5: omitted fields are read as
    # IDENTITY, not "no change", and a scale-only call zeroed 27 actors.
    _s["start_z"] = fz + DROP_TARGET_CM
    tgt = unreal.Vector(float(pl.x), float(pl.y), _s["start_z"])
    ok = None
    try:
        player.set_actor_location(tgt, False, True)
        ok = "set_actor_location(sweep=False,teleport=True)"
    except Exception as e:
        out("  set_actor_location ERR %s" % e)
    if ok is None:
        out("CANNOT TELEPORT PLAYER -- aborting, no fallback exists")
        return False
    out("wrote %s -> z=%.1f (drop target %.0fcm, window [%.0f,%.0f])"
        % (ok, _s["start_z"], DROP_TARGET_CM,
           FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM))

    # Force the falling transition so OnMovementModeChanged -> FallStartZ runs.
    # SetMovementMode is BlueprintCallable (CharacterMovementComponent.h:1275).
    # Gravity alone would arm MOVE_Falling anyway; this only removes the
    # one-tick delay, so a failure here is NOT fatal and must not look like one.
    armed = False
    try:
        cm = player.get_editor_property("character_movement")
        _s["cmov"] = cm
        mm = getattr(unreal, "MovementMode", None)
        cand = []
        if mm is not None:
            for nm in ("MOVE_Falling", "MOVE_FALLING"):
                if hasattr(mm, nm):
                    cand.append(getattr(mm, nm))
        for c in cand:
            try:
                cm.set_movement_mode(c)
                out("forced MOVE_Falling via %s (FallStartZ armed next tick)" % c)
                armed = True
                break
            except Exception:
                continue
        if not armed:
            out("could not name MOVE_Falling; relying on gravity to arm the "
                "fall (viable, just one tick later)")
    except Exception as e:
        out("  set_movement_mode ERR %s (gravity should still arm it)" % e)

    # This read is the whole point of failure #2: written and read in the same
    # step, velocity is zero. The fall fixes it on later ticks.
    try:
        v = player.get_velocity()
        _s["speed_at_write"] = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
    except Exception:
        _s["speed_at_write"] = None
    out("velocity in the SAME tick as the write = %.2f cm/s  <-- this is why "
        "one-step injection failed" % (_s["speed_at_write"] or 0.0))

    out("")
    out("--- now WATCHING REAL TICKS; no more writes ---")
    flush()
    _s["phase"] = 2
    _s["t"] = 0.0
    return True


def watch(delta):
    player = _s["player"]
    threat = _s["threat"]
    _s["t"] += delta

    try:
        v = player.get_velocity()
        sp = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
        if sp > _s["peak_speed"]:
            _s["peak_speed"] = sp
            _s["peak_state"] = state_name(threat)
    except Exception:
        pass

    st = state_name(threat)
    if st != _s["peak_state"]:
        _s["peak_state"] = st
        out("  t=%5.2f  THREAT STATE -> %s   (player speed=%.0f cm/s)"
            % (_s["t"], st, _s["peak_speed"]))
    if not _s["states"] or _s["states"][-1] != st:
        _s["states"].append(st)

    loc = player.get_actor_location()
    dropped = _s["start_z"] - float(loc.z)
    _s["drop_cm"] = dropped

    try:
        _s["dead"] = bool(player.is_dead())
    except Exception:
        pass

    _s["samples"] += 1
    if _s["samples"] <= 40 and _s["samples"] % 4 == 0:
        out("  t=%5.2f z=%7.2f drop=%6.1fcm speed=%6.1f cm/s state=%s"
            % (_s["t"], float(loc.z), dropped, _s["peak_speed"], st))

    if not _s["landed"] and dropped >= FALL_DEATH_CM:
        _s["landed"] = True
        _s["landed_z"] = float(loc.z)

    if _s["t"] >= FALL_WATCH_S:
        verdict()


def verdict():
    out("")
    out("=== VERDICT (measurements only, nothing asserted) ===")
    drop = _s["drop_cm"] or 0.0
    out("")
    out("drop achieved      = %.1f cm   (window [%.0f, %.0f])"
        % (drop, FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM))

    if drop >= FALL_DEATH_CM:
        out("  drop >= FallDeathHeight -> Landed() called TriggerDeath() and")
        out("  RETURNED at GNCharacter.cpp:730, so the 0.9 landing noise never")
        out("  fired. Overshot the window. LOWER DROP_TARGET_CM.")
    if drop < FOOTSTEP_INTERVAL_CM:
        out("  drop < FootstepIntervalDistance -> the footstep block at :302")
        out("  never fired, so no 0.55 noise. RAISE DROP_TARGET_CM.")

    out("")
    out("peak velocity       = %.1f cm/s   (gate at :299 is > %.0f)"
        % (_s["peak_speed"], VELOCITY_GATE_CM_S))
    if _s["speed_at_write"] is not None:
        out("  same-tick write velocity was %.2f cm/s; real ticks produced "
            "%.1f. This is the mechanism." % (_s["speed_at_write"], _s["peak_speed"]))

    if _s["peak_speed"] > VELOCITY_GATE_CM_S:
        out("  PROVEN: velocity gate opens on GENUINE physics velocity,")
        out("  not a poked value. UCharacterMovementComponent wrote it.")
    else:
        out("  NOT PROVEN: velocity gate never opened. No tick physics,")
        out("  or gravity is disabled on this character.")

    out("")
    out("player died        = %s" % _s["dead"])
    out("threat states seen = %s" % (" -> ".join(_s["states"]) or "?"))
    reached = set(_s["states"])
    out("")
    if "Stalk" in reached:
        out("  PROVEN: Stalk reached. 0.55 walk noise >= 0.30 threshold.")
    else:
        out("  NOT PROVEN: Stalk never reached.")
    if "Charge" in reached:
        out("  PROVEN: Charge reached. 0.90 landing noise >= 0.75 threshold.")
    else:
        out("  NOT PROVEN: Charge never reached.")

    if _s["precond"]:
        out("")
        out("PRECONDITION FAILURES (these invalidate the run above):")
        for p in _s["precond"]:
            out("  - " + p)

    out("")
    out("STILL UNVERIFIED BY THIS SCRIPT, ALWAYS:")
    out("  1. That Grandpa WALKS at you. He can be promoted while frozen.")
    out("     nav_patrol_report.txt: 90 s, max distance 0 cm. Separate outcome.")
    out("  2. That a walking player produces the same states. A fall is not")
    out("     a keypress; gait loudness 0.55 here is the walk value but the")
    out("     INPUT PATH is not exercised.")
    out("  3. Anything at all, if PIE was not running.")
    out("")
    out("DONE")
    flush()
    _s["phase"] = 3


def on_tick(delta):
    if _s["phase"] == 0:
        _s["t"] += delta
        if _s["t"] < SETTLE_S:
            return False
        w = game_world()
        if w is None:
            if _s["t"] > HANG_S:
                out("TIMEOUT: no PIE world. Gravity needs real ticks.")
                out("DONE")
                flush()
                _s["phase"] = 3
            return False
        if _s["pie_t"] is None:
            _s["pie_t"] = _s["t"]
            out("PIE world=%s" % w.get_name())
            return False
        held = _s["t"] - _s["pie_t"]
        ready = True
        try:
            nav = unreal.NavigationSystemV1.get_navigation_system(w)
            if nav is not None:
                ready = not nav.is_navigation_being_built_or_locked(w)
        except Exception:
            pass
        if (not ready or held < 20.0) and held < 180.0:
            return False
        try:
            if not setup():
                out("DONE")
                flush()
                _s["phase"] = 3
        except Exception:
            out("EXCEPTION in setup:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 3
        return False

    if _s["phase"] == 2:
        try:
            watch(delta)
        except Exception:
            out("EXCEPTION in watch:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 3
    return False


def main():
    out("AI INPUT HARNESS start")
    out("window=[%.0f,%.0f]cm target=%.0fcm velocity gate=%.0fcm/s"
        % (FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM, DROP_TARGET_CM,
           VELOCITY_GATE_CM_S))
    out("route: gravity + Landed(), NOT key injection (no bridge hook exists)")
    c = getattr(unreal, "EditorPythonScripting", None)
    if c is not None and hasattr(c, "set_keep_python_script_alive"):
        try:
            c.set_keep_python_script_alive(True)
            out("keepalive set")
        except Exception:
            c = None
    if c is not None:
        unreal.register_slate_post_tick_callback(on_tick)
    else:
        out("no keepalive; aborting")
        flush()


try:
    main()
except Exception:
    out("EXCEPTION in main:")
    out(traceback.format_exc())
    flush()
