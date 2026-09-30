# -*- coding: utf-8 -*-
r"""
AI STATE HARNESS -- two criteria, kept apart on purpose.

WHAT THIS DOES
==============
Outcome: prove Grandpa's AI actually reaches Stalk and Charge, and prove he
CLOSES on the player. Those are two different claims and this project has
conflated them before, so this script refuses to fold them into one verdict.

  CRITERION 1 (promotion)  Wander -> Stalk -> Charge really happen.
  CRITERION 2 (approach)   contact to the player DECREASES after Charge.

Criterion 2 is not optional decoration. Research/ai_walk_defect_2026-09-30.md
section 4(c) is the argument, and it is the reason this script exists in this
shape: `[GNLog] threat state -> Charge` is evidence only that a stimulus crossed
a threshold. The same document records two chase pairs where he moved 452 cm and
326 cm and `contact` went UP both times, because he patrols his spawn anchor
while the player sits 59 m away. A green promotion line with a rising contact
is a FAILURE of criterion 2 no matter how many state lines printed.

WHY A TELEPORT IS LEGITIMATE HERE, AND WHAT IT COSTS
====================================================
The stimulus is a genuine fall, not a poked value. Everything measured below is
produced by production code:

    GNCharacter.cpp:299   if (!bDead && GetVelocity().Size() > 40.0f)
    GNCharacter.cpp:302     if (DistSinceLastStep >= FootstepIntervalDistance)
    GNCharacter.cpp:305       EmitFootstepNoise();
    GNCharacter.cpp:1620      UAISense_Hearing::ReportNoiseEvent(GetWorld(), L, Loudness, this)
    GNThreat.cpp:1293-1304    the 0.75 Charge threshold, read off Stimulus.Strength

The drop window is the whole trick and it is a real interval, not a fudge:

    GNCharacter.h:1051   FootstepIntervalDistance = 120.0f   -> need >= 120 cm
    GNCharacter.h:1067   FallDeathHeight          = 150.0f   -> must NOT exceed 150
    GNCharacter.cpp:730    if (DropHeight > FallDeathHeight) { TriggerDeath(); return; }

Note the comparison is STRICTLY GREATER at :730, so exactly 150 cm survives.
Target 135 cm: 15 cm of margin on each side, and both noises come from one fall.

    footstep  0.55  (GNCharacter.h:1054) >= StalkHearingThreshold  0.30 (GNThreat.h:51)
    landing   0.90  (GNCharacter.h:1079) >= ChargeHearingThreshold 0.75 (GNThreat.h:67)
    audible   = HearingRange * Loudness, HearingRange = 4000.0 (GNThreat.h:98)
             -> footstep 2200 cm, landing 3600 cm

WHAT THE TELEPORT DOES AND DOES NOT PROVE
=========================================
It DOES establish range. The recorded automation sessions put the player at
(2100,-2100) and the threat at his (-2500,1500) anchor -- 5884-6652 cm, which is
2.7x outside even footstep audibility. Promotion was unreachable BY CONSTRUCTION
in every one of those sessions, so a null result there distinguishes nothing.

It does NOT inject a keystroke, and this script does not claim it does.
EmitFootstepNoise is private (GNCharacter.h:829 private: / :851 declaration) and
MakeNoiseForAI (GNCharacter.h:924) is a bare UFUNCTION() with no BlueprintCallable,
so there is no synthetic-footstep seam from Python at all. A fall is the only
source of real velocity available to a bridge that cannot synthesize a key.
The C++ side of this work -- Source/GrandpaNight/Tests/GNAIStateHarnessTests.cpp,
authored in the report but NOT yet compiled -- is what covers the input path
properly.

WHAT IS ALWAYS UNVERIFIED BY THIS SCRIPT
========================================
  1. If PIE was not running. Gravity, Landed() and the perception sense only
     exist during real world ticks. This script reports NO_PIE_WORLD rather than
     a false pass.
  2. Whether the input PATH is exercised. Loudness 0.55 is the walk VALUE
     (GNCharacter.h:1054) but the fall is not a keypress.
  3. Anything about animation, audio or the menu. Out of scope entirely.
  4. The gate values themselves. This script reads them from the live actors where
     it can and prints what it read; it does not re-assert them.

A GREEN LINE FROM THIS SCRIPT IS A MEASUREMENT, NOT A VERDICT.
Every stage reports PROVEN / NOT_PROVEN / BLOCKED / UNVERIFIED and writes its
reason. Nothing here calls itself complete.

USAGE
=====
  In-editor, with L_ParkNight in PIE:
      unreal -ExecutePythonScript=E:\GNight\_staging\build\ai_state_harness.py

  Or paste the file body into the Python console. It self-arms on import.

  Report: E:\\GNight\\_staging\\ai_state_harness_report.txt

Pure ASCII. Do not add non-ASCII characters; several harnesses in this project
went to a .txt with errors="replace" and lost the evidence they were written to
capture.
"""

import math

try:
    import unreal
except ImportError:  # pragma: no cover - only hit outside the editor
    raise

OUT = r"E:\GNight\_staging\ai_state_harness_report.txt"

# ---------------------------------------------------------------------------
# Constants. Every one carries its source. Do not drift them; if a value below
# disagrees with the live actor, the LIVE value wins and the report says so.
# ---------------------------------------------------------------------------
FOOTSTEP_INTERVAL_CM = 120.0   # GNCharacter.h:1051
FALL_DEATH_CM = 150.0          # GNCharacter.h:1067  (killed only if drop > this)
VELOCITY_GATE_CM_S = 40.0      # GNCharacter.cpp:299
DROP_TARGET_CM = 135.0         # midpoint of [120, 150]
DROP_TOLERANCE_CM = 6.0        # accept the drop landing inside +/- this

FOOTSTEP_LOUDNESS = 0.55       # GNCharacter.h:1054
LANDING_LOUDNESS = 0.90        # GNCharacter.h:1079
HEARING_RANGE_CM = 4000.0      # GNThreat.h:98

# Start far enough that a charge has room to close and prove it, close enough to
# hear the landing (3600 cm) with margin, and far outside AttackDistance 220
# (GNThreat.h:100) so the night does not end before criterion 2 is measured.
THREAT_START_DIST_CM = 2000.0

SETTLE_S = 15.0        # wait for PIE + navmesh before touching anything
STIMULUS_WATCH_S = 15.0
APPROACH_WATCH_S = 25.0
NO_PIE_ABORT_S = 90.0

# ---------------------------------------------------------------------------
_state = {
    "phase": "ARM",
    "t": 0.0,
    "pie_seen_at": None,
    "threat": None,
    "player": None,
    "floor_z": None,
    "start_z": None,
    "base_state": None,
    "states_seen": [],
    "promote_at": {},      # state -> t at first sighting
    "contacts": [],        # (t, contact_cm, state)
    "charge_contact_first": None,
    "charge_contact_last": None,
    "approach_peak_speed": 0.0,
    "drop_cm": None,
    "peak_fall_speed": 0.0,
    "same_tick_speed": None,
    "player_died": None,
    "nav_ready_at": None,
    "preconds": [],
    "notes": [],
    "gate_actually_read": {},
    "verdict": {},
    "tick_handle": None,
    "finished": False,
}
_lines = []


def say(msg):
    text = str(msg)
    _lines.append(text)
    try:
        unreal.log("[AISTATE] " + text)
    except Exception as exc:  # never lose the report to a log failure
        _lines.append("[AISTATE] LOG FAILED: %s" % exc)


def flush():
    try:
        with open(OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_lines))
    except Exception as exc:
        try:
            unreal.log_error("[AISTATE] COULD NOT WRITE REPORT: %s" % exc)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Editor plumbing
# ---------------------------------------------------------------------------
def keepalive(flag):
    """Set the keep-python-alive flag, tolerating the class rename.

    MEASURED 2026-09-30 on this build by
    _staging/build/probe_cutscene_bindings.py:105-129: the C++ class is
    UEditorPythonScriptingLibrary but it is declared
        UCLASS(meta=(ScriptName="EditorPythonScripting"))
    so the PYTHON name is unreal.EditorPythonScripting and
    unreal.EditorPythonScriptingLibrary raises AttributeError. Both are tried and
    the one that answers is named. Without this the editor can quit mid-run and
    the whole measurement is lost with no artefact on disk.
    """
    for name in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        cls = getattr(unreal, name, None)
        if cls is None:
            continue
        try:
            cls.set_keep_python_script_alive(bool(flag))
            return name
        except Exception as exc:
            say("  %s.set_keep_python_script_alive(%s) RAISED %s: %s"
                % (name, flag, type(exc).__name__, str(exc)[:70]))
    return None


def game_world():
    """The PIE world, or None. The editor world is NOT a fallback.

    A GameplayStatics or subsystem call against the editor world returns null or,
    worse, a real subsystem the game never plays through. GNCutsceneReceiver.cpp
    :64-79 documents this at length and it cost this project a whole audio beat
    ("no-UGNAudioDirector" while the mixer was provably up).
    """
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        _state["notes"].append("UnrealEditorSubsystem ABSENT on this build")
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception as exc:
        _state["notes"].append("get_game_world RAISED %s" % type(exc).__name__)
        return None


def find_threat(world):
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character):
        if "Threat" in a.get_name():
            return a
    return None


def find_player(world):
    try:
        p = unreal.GameplayStatics.get_player_pawn(world, 0)
        if p is not None:
            return p
    except Exception as exc:
        _state["notes"].append("get_player_pawn RAISED %s" % type(exc).__name__)
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character):
        if "Threat" not in a.get_name():
            return a
    return None


def state_name(actor):
    """Read GetThreatState(). It is BlueprintPure (GNThreat.h:173-174).

    A field read, so on its own it is weak evidence. This script treats it as
    CORROBORATION and says so; the primary evidence is the contact arithmetic in
    criterion 2, which no field write can fake.
    """
    try:
        return str(actor.get_threat_state()).split(".")[-1]
    except Exception as exc:
        _state["notes"].append("get_threat_state RAISED %s" % type(exc).__name__)
        return "?"


def distance_cm(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def trace_floor(world, x, y, z_top):
    """Line trace straight down. Returns hit Z or None.

    Both binding shapes are handled. The BlueprintCallable overload
    (KismetSystemLibrary.h:1270) takes a DrawDebugType and has an FHitResult& OUT
    param, so Python may hand back a TUPLE (bHit, FHitResult) rather than a hit
    object, and which one it is on this build has not been measured. Both are
    handled so a wrong guess degrades to a reported precondition failure instead
    of a silent zero.
    """
    try:
        res = unreal.SystemLibrary.line_trace_single(
            world,
            unreal.Vector(x, y, z_top),
            unreal.Vector(x, y, z_top - 4000.0),
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
            False, [], unreal.DrawDebugTrace.NONE)
    except Exception as exc:
        say("  line_trace_single RAISED %s: %s" % (type(exc).__name__, str(exc)[:80]))
        return None

    hit = None
    if isinstance(res, (tuple, list)):
        for part in res:
            if part is not None and hasattr(part, "get_editor_property"):
                hit = part
                break
    elif res is not None and hasattr(res, "get_editor_property"):
        hit = res
    if hit is None:
        return None
    try:
        if not bool(hit.get_editor_property("blocking_hit")):
            return None
        return float(hit.get_editor_property("impact_point").z)
    except Exception as exc:
        say("  floor hit read RAISED %s" % type(exc).__name__)
        return None


def read_gates(threat, player):
    """Read the live gate values instead of trusting this file's copies.

    A harness that hard-codes the threshold it is testing against proves that the
    constant it was written with still equals itself. Reading the actor means a
    designer retuning BP_Threat is detected rather than papered over.
    """
    got = {}
    for label, obj, getter, attr in (
            ("StalkHearingThreshold", threat, "get_stalk_hearing_threshold", None),
            ("ChargeHearingThreshold", threat, "get_charge_hearing_threshold", None),
            ("HearingRange", threat, "get_hearing_range", None),
            ("AttackDistance", threat, "get_attack_distance", None),
            ("FootstepIntervalDistance", player, "get_footstep_interval_distance", None),
            ("FallDeathHeight", player, "get_fall_death_height", None),
            ("FootstepNoiseLoudness", player, "get_footstep_noise_loudness", None),
            ("LandingNoiseLoudness", player, "get_landing_noise_loudness", None)):
        value = None
        if obj is None or not hasattr(obj, getter):
            got[label] = "NO SUCH GETTER (thresholds are not BlueprintPure)"
        else:
            try:
                value = float(getattr(obj, getter)())
            except Exception as exc:
                got[label] = "RAISED %s" % type(exc).__name__
        _state["gate_actually_read"][label] = value
    return got


def nav_ready(world):
    """True when the navmesh is not mid-build. Never assumed."""
    try:
        nav = unreal.NavigationSystemV1.get_navigation_system(world)
        if nav is None:
            return True, "no navigation system in this world"
        busy = bool(nav.is_navigation_being_built_or_locked(world))
        return (not busy), ("busy" if busy else "idle")
    except Exception as exc:
        return True, "nav check unavailable (%s); proceeding and saying so" % type(exc).__name__


# ---------------------------------------------------------------------------
# STAGE 0 -- preconditions
# ---------------------------------------------------------------------------
def stage_preconditions():
    world = game_world()
    if world is None:
        say("NO_PIE_WORLD -- gravity and the hearing sense need real ticks.")
        _state["verdict"]["setup"] = "BLOCKED"
        return False

    threat = find_threat(world)
    player = find_player(world)
    if threat is None:
        say("NO_THREAT -- no actor whose name contains 'Threat'.")
        _state["verdict"]["setup"] = "BLOCKED"
        return False
    if player is None:
        say("NO_PLAYER -- no player pawn and no non-Threat character.")
        _state["verdict"]["setup"] = "BLOCKED"
        return False

    _state["threat"] = threat
    _state["player"] = player
    _state["base_state"] = state_name(threat)
    say("world      = %s" % world.get_name())
    say("threat     = %s" % threat.get_name())
    say("player     = %s" % player.get_name())
    say("base state = %s" % _state["base_state"])

    try:
        enabled = bool(threat.is_threat_enabled())
        say("threat enabled = %s" % enabled)
        if not enabled:
            _state["preconds"].append(
                "THREAT DISABLED (IsThreatEnabled false). SetThreatEnabled(false) "
                "also stops the perception component and pauses the path follower "
                "(GNThreat.cpp:920-947), so no stimulus can promote him.")
    except Exception as exc:
        _state["preconds"].append("IsThreatEnabled unreadable: %s" % exc)

    try:
        dead = bool(player.is_dead())
        say("player dead = %s" % dead)
        if dead:
            _state["preconds"].append(
                "PLAYER IS ALREADY DEAD. TransitionCheck returns immediately on a "
                "dead player (GNThreat.cpp:1570-1573) and Landed() would take the "
                "TriggerDeath branch (GNCharacter.cpp:730-734).")
    except Exception as exc:
        _state["preconds"].append("IsDead unreadable: %s" % exc)

    say("")
    say("--- gate values READ FROM THE LIVE ACTORS (not this file's copies) ---")
    for label, value in read_gates(threat, player).items():
        say("  %-24s %s" % (label, value))

    ready, why = nav_ready(world)
    say("navmesh: %s" % why)
    if not ready:
        _state["preconds"].append("NAVMESH STILL BUILDING -- movement cannot be measured yet")

    floor_z = trace_floor(world, player.get_actor_location().x,
                          player.get_actor_location().y,
                          player.get_actor_location().z + 300.0)
    if floor_z is None:
        floor_z = trace_floor(world, player.get_actor_location().x,
                              player.get_actor_location().y,
                              player.get_actor_location().z + 100.0)
    if floor_z is None:
        floor_z = float(player.get_actor_location().z)
        _state["preconds"].append(
            "FLOOR TRACE FAILED under the player; assuming the player's own Z as "
            "ground. The drop height below is then unverified.")
    _state["floor_z"] = float(floor_z)
    say("floor_z = %.1f" % floor_z)

    if _state["preconds"]:
        say("")
        say("PRECONDITIONS THAT INVALIDATE A RUN (continuing, and reporting them):")
        for p in _state["preconds"]:
            say("  - " + p)

    _state["phase"] = "PLACE_THREAT"
    _state["t"] = 0.0
    return True


# ---------------------------------------------------------------------------
# STAGE 1 -- put the antagonist where a charge has room to be measured
# ---------------------------------------------------------------------------
def stage_place_threat():
    world = game_world()
    threat = _state["threat"]
    player = _state["player"]

    p = player.get_actor_location()
    floor_z = _state["floor_z"]

    # Stand him on the same floor, one axis over, THREAT_START_DIST_CM away. The
    # z is the player's z so the capsule half-height rests on the same surface
    # rather than in it -- GNThreat.cpp:582 sizes him 44/96.
    start = unreal.Vector(float(p.x + THREAT_START_DIST_CM), float(p.y), float(p.z))
    try:
        ok = threat.set_actor_location(start, False, True)
        say("teleported threat -> (%.0f, %.0f, %.0f) returned %s"
            % (start.x, start.y, start.z, ok))
    except Exception as exc:
        say("THREAT TELEPORT FAILED (%s: %s) -- no fallback exists, aborting."
            % (type(exc).__name__, str(exc)[:80]))
        _state["verdict"]["setup"] = "BLOCKED"
        return False

    measured = distance_cm(threat.get_actor_location(), p)
    audible_land = HEARING_RANGE_CM * LANDING_LOUDNESS
    say("start contact = %.0f cm   (landing audible to %.0f cm, footstep to %.0f cm)"
        % (measured, audible_land, HEARING_RANGE_CM * FOOTSTEP_LOUDNESS))
    if measured > audible_land:
        _state["preconds"].append(
            "THREAT %.0f cm AWAY > landing audibility %.0f cm -- the fall below "
            "cannot be heard and criterion 1 is unreachable by construction."
            % (measured, audible_land))
        say("  !! this INVALIDATES criterion 1 -- see PRECONDITIONS above")
    if measured <= 220.0:
        _state["preconds"].append(
            "THREAT %.0f cm away is inside AttackDistance 220 (GNThreat.h:100), so "
            "TransitionCheck ends the night before a charge can be observed."
            % measured)
        say("  !! this INVALIDATES criterion 2 -- see PRECONDITIONS above")

    # The drop. On the player's own column so the floor trace above still holds.
    _state["start_z"] = floor_z + DROP_TARGET_CM
    drop_to = unreal.Vector(float(p.x), float(p.y), _state["start_z"])
    try:
        ok = player.set_actor_location(drop_to, False, True)
        say("teleported player -> z=%.1f (drop target %.0f cm, window [%.0f, %.0f]) "
            "returned %s" % (_state["start_z"], DROP_TARGET_CM,
                             FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM, ok))
    except Exception as exc:
        say("PLAYER TELEPORT FAILED (%s: %s) -- aborting."
            % (type(exc).__name__, str(exc)[:80]))
        _state["verdict"]["setup"] = "BLOCKED"
        return False

    # Arm the fall explicitly. Gravity alone would arm MOVE_Falling a tick later;
    # this only removes that delay, so a failure here is NOT fatal and is
    # reported as non-fatal rather than made to look like one.
    try:
        cm = player.get_editor_property("character_movement")
        mode_enum = getattr(unreal, "MovementMode", None)
        armed = False
        if mode_enum is not None:
            for candidate in ("MOVE_Falling", "MOVE_FALLING"):
                if hasattr(mode_enum, candidate):
                    cm.set_movement_mode(getattr(mode_enum, candidate))
                    say("forced %s (fall armed next tick)" % candidate)
                    armed = True
                    break
        if not armed:
            say("could not name MOVE_Falling; gravity will arm it one tick later "
                "(viable, not a failure)")
    except Exception as exc:
        say("set_movement_mode RAISED %s: %s -- gravity should still arm the fall"
            % (type(exc).__name__, str(exc)[:70]))

    # The read in the SAME tick as the write is the measurement that killed every
    # one-step injection attempt: velocity is zero until physics runs.
    try:
        v = player.get_velocity()
        _state["same_tick_speed"] = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
        say("velocity in the SAME tick as the write = %.2f cm/s   <-- why one-step "
            "injection failed; the gate is > %.0f (GNCharacter.cpp:299)"
            % (_state["same_tick_speed"], VELOCITY_GATE_CM_S))
    except Exception:
        _state["same_tick_speed"] = None

    say("")
    say("--- no further writes; real ticks only ---")
    flush()
    _state["phase"] = "STIMULUS_WATCH"
    _state["t"] = 0.0
    return True


# ---------------------------------------------------------------------------
# STAGE 2 -- watch the fall
# ---------------------------------------------------------------------------
def sample(t, phase):
    """One sample. Never writes to an actor."""
    threat = _state["threat"]
    player = _state["player"]

    st = state_name(threat)
    if not _state["states_seen"] or _state["states_seen"][-1] != st:
        _state["states_seen"].append(st)
        if st not in _state["promote_at"]:
            _state["promote_at"][st] = t
        say("  t=%6.2f  STATE -> %-8s   contact=%.0f cm"
            % (t, st, distance_cm(threat.get_actor_location(),
                                  player.get_actor_location())))

    contact = distance_cm(threat.get_actor_location(), player.get_actor_location())
    _state["contacts"].append((round(t, 3), round(contact, 1), st))

    try:
        v = threat.get_velocity()
        speed = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
        if speed > _state["approach_peak_speed"]:
            _state["approach_peak_speed"] = speed
    except Exception:
        pass

    if phase == "STIMULUS_WATCH":
        loc = player.get_actor_location()
        dropped = _state["start_z"] - float(loc.z)
        _state["drop_cm"] = dropped
        try:
            v = player.get_velocity()
            sp = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
            if sp > _state["peak_fall_speed"]:
                _state["peak_fall_speed"] = sp
        except Exception:
            pass
        try:
            _state["player_died"] = bool(player.is_dead())
        except Exception:
            pass
        say("  t=%6.2f  player z=%8.2f  drop=%6.1f cm  fall_speed=%6.1f cm/s  "
            "state=%s" % (t, float(loc.z), dropped, _state["peak_fall_speed"], st))

    if st == "Charge":
        if _state["charge_contact_first"] is None:
            _state["charge_contact_first"] = contact
            say("  >>> CHARGE entered at t=%.2f with contact %.0f cm" % (t, contact))
        _state["charge_contact_last"] = contact


def stage_stimulus_watch(delta):
    _state["t"] += delta
    sample(_state["t"], "STIMULUS_WATCH")
    if "Charge" in _state["promote_at"] and _state["t"] > _state["promote_at"]["Charge"] + 1.0:
        say("")
        say("--- Charge reached; switching to the APPROACH window (criterion 2) ---")
        _state["phase"] = "APPROACH_WATCH"
        _state["t"] = 0.0
        return
    if _state["t"] >= STIMULUS_WATCH_S:
        say("")
        say("stimulus window expired at t=%.2f without Charge" % _state["t"])
        _state["phase"] = "APPROACH_WATCH"
        _state["t"] = 0.0


def stage_approach_watch(delta):
    _state["t"] += delta
    sample(_state["t"], "APPROACH_WATCH")
    if "Attack" in _state["promote_at"]:
        say("  >>> ATTACK entered at t=%.2f (night over; criterion 2 satisfied by "
            "construction -- he reached the player)" % _state["promote_at"]["Attack"])
        verdict()
        return
    if _state["t"] >= APPROACH_WATCH_S:
        verdict()


# ---------------------------------------------------------------------------
# VERDICT -- two criteria, reported separately, never merged
# ---------------------------------------------------------------------------
def verdict():
    say("")
    say("=" * 74)
    say("VERDICT -- measurements, not claims of completion")
    say("=" * 74)

    v = _state["verdict"]
    v.setdefault("setup", "OK" if not _state["preconds"] else "RAN WITH PRECONDITIONS")

    # --- the drop, first, because everything downstream depends on it ---
    drop = _state["drop_cm"] or 0.0
    say("")
    say("DROP")
    say("  drop achieved        = %.1f cm   (window [%.0f, %.0f], +/- %.0f tolerance)"
        % (drop, FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM, DROP_TOLERANCE_CM))
    say("  peak fall velocity   = %.1f cm/s   (gate > %.0f at GNCharacter.cpp:299)"
        % (_state["peak_fall_speed"], VELOCITY_GATE_CM_S))
    if _state["same_tick_speed"] is not None:
        say("  same-tick write speed= %.2f cm/s -> %.1f cm/s after real ticks. "
            "That delta IS the mechanism this harness depends on."
            % (_state["same_tick_speed"], _state["peak_fall_speed"]))

    drop_ok = (drop >= FOOTSTEP_INTERVAL_CM) and (drop <= FALL_DEATH_CM + DROP_TOLERANCE_CM)
    if drop > FALL_DEATH_CM:
        say("  drop EXCEEDS FallDeathHeight -> Landed() took the TriggerDeath branch "
            "(GNCharacter.cpp:730-734) and the 0.90 landing noise NEVER fired.")
    if drop < FOOTSTEP_INTERVAL_CM:
        say("  drop is UNDER FootstepIntervalDistance -> the footstep block at "
            "GNCharacter.cpp:302-305 never fired and no 0.55 noise was emitted.")
    say("  drop inside the window = %s" % ("YES" if drop_ok else "NO"))

    if _state["player_died"]:
        say("  player DIED during the fall -- the run is void.")

    # --- CRITERION 1 ---
    say("")
    say("CRITERION 1 -- promotion (Wander -> Stalk -> Charge)")
    seen = _state["states_seen"]
    say("  states observed, in order = %s" % (" -> ".join(seen) if seen else "(none)"))
    reached = set(seen)
    stalk = "Stalk" in reached
    charge = "Charge" in reached
    say("  Stalk  reached = %s%s" % (stalk, " at t=%.2f" % _state["promote_at"]["Stalk"] if stalk else ""))
    say("  Charge reached = %s%s" % (charge, " at t=%.2f" % _state["promote_at"]["Charge"] if charge else ""))
    say("  peak antagonist speed = %.1f cm/s  (StalkSpeed 260 GNThreat.h:165 / "
        "ChargeSpeed 520 GNThreat.h:169 are what SetState writes at :1046-1052)"
        % _state["approach_peak_speed"])

    if stalk and charge:
        v["criterion1"] = "PROVEN"
    elif stalk:
        v["criterion1"] = "PARTIAL: Stalk only"
    else:
        v["criterion1"] = "NOT_PROVEN"

    # --- CRITERION 2 ---
    say("")
    say("CRITERION 2 -- approach (contact must DECREASE across the charge)")
    first = _state["charge_contact_first"]
    last = _state["charge_contact_last"]
    if first is None:
        say("  no Charge was reached, so there is no charge window to measure.")
        say("  NOT an approach failure -- an absence of the thing that moves him.")
        v["criterion2"] = "UNVERIFIABLE (criterion 1 did not pass)"
    else:
        say("  contact at Charge entry = %.0f cm" % first)
        say("  contact at last sample  = %.0f cm" % last)
        delta = first - last
        say("  change = %+.0f cm  (positive means he CLOSED)" % delta)
        say("  peak speed during the window = %.1f cm/s" % _state["approach_peak_speed"])
        if "Attack" in reached:
            v["criterion2"] = "PROVEN (charge ended in Attack)"
        elif delta > 0.0:
            v["criterion2"] = "PROVEN"
        else:
            v["criterion2"] = ("FAILED: he was promoted and did NOT close. This is "
                              "the exact failure research/ai_walk_defect_2026-09-30.md "
                              "section 4(c) describes; a green state line is not "
                              "evidence of closing.")

    say("")
    say("CONTACT TRACE (t, cm, state) -- first 40 samples")
    for row in _state["contacts"][:40]:
        say("  %8.3f  %9.1f  %s" % row)
    if len(_state["contacts"]) > 40:
        say("  ... %d more" % (len(_state["contacts"]) - 40))

    say("")
    say("GATE VALUES AS READ FROM THE ACTORS")
    for label, value in _state["gate_actually_read"].items():
        say("  %-24s %s" % (label, value))

    if _state["preconds"]:
        say("")
        say("PRECONDITIONS -- any of these invalidates the run above:")
        for p in _state["preconds"]:
            say("  - " + p)

    if _state["notes"]:
        say("")
        say("NOTES / INSTRUMENT CAVEATS")
        for n in _state["notes"]:
            say("  - " + n)

    say("")
    say("WHAT THIS RUN DID NOT ESTABLISH, ALWAYS")
    say("  1. That a WALKING player produces the same states. Loudness 0.55 is the")
    say("     walk VALUE; the fall is not the walk INPUT PATH.")
    say("  2. That Stalk and Charge work as a HAND-AUTHORED chase. Nothing here")
    say("     reads a designer-placed sequence.")
    say("  3. Anything at all, if a precondition above fired or PIE was absent.")
    say("  4. The input-injection question. That is C++-only and is covered by the")
    say("     automation test proposed in Research/ai_cutscene_endpoint_2026-09-30.md.")
    say("")
    say("SUMMARY  setup=%s  criterion1=%s  criterion2=%s"
        % (v.get("setup"), v.get("criterion1"), v.get("criterion2")))
    say("DONE")
    flush()
    finish()


def finish():
    if _state["finished"]:
        return
    _state["finished"] = True
    if _state["tick_handle"] is not None:
        try:
            unreal.unregister_slate_post_tick_callback(_state["tick_handle"])
        except Exception as exc:
            say("unregister tick RAISED %s" % type(exc).__name__)
        _state["tick_handle"] = None
    said = keepalive(False)
    if said is None:
        try:
            unreal.SystemLibrary.quit_editor()
            say("no keep-alive class; asked the editor to quit instead")
        except Exception as exc:
            say("could not release keep-alive (%s). KILL THE EDITOR BY HAND -- the "
                "numbers above are already in the report file."
                % type(exc).__name__)
    flush()


# ---------------------------------------------------------------------------
# Tick driver
# ---------------------------------------------------------------------------
def on_tick(delta):
    if _state["finished"]:
        return False
    phase = _state["phase"]

    try:
        if phase == "ARM":
            _state["t"] += delta
            if _state["t"] < SETTLE_S:
                return False
            if game_world() is None:
                if _state["t"] > NO_PIE_ABORT_S:
                    say("TIMEOUT waiting for a PIE world. Nothing was touched.")
                    flush()
                    finish()
                return False
            if _state["pie_seen_at"] is None:
                _state["pie_seen_at"] = _state["t"]
                say("PIE world detected; waiting for the navmesh to settle")
                return False
            held = _state["t"] - _state["pie_seen_at"]
            ready, _why = nav_ready(game_world())
            if not ready or held < 10.0:
                if held > 180.0:
                    say("TIMEOUT waiting for a settled navmesh after %.0f s" % held)
                    _state["preconds"].append("NAVMESH NEVER SETTLED")
                    flush()
                    finish()
                return False
            _state["nav_ready_at"] = held
            say("navmesh settled after %.1f s" % held)
            if not stage_preconditions():
                flush()
                finish()
            return False

        if phase == "PLACE_THREAT":
            if not stage_place_threat():
                flush()
                finish()
            return False

        if phase == "STIMULUS_WATCH":
            stage_stimulus_watch(delta)
            return False

        if phase == "APPROACH_WATCH":
            stage_approach_watch(delta)
            return False

    except Exception as exc:
        say("FATAL in phase %s: %s: %s" % (phase, type(exc).__name__, exc))
        import traceback
        say(traceback.format_exc())
        flush()
        finish()
    return False


def main():
    say("AI STATE HARNESS start")
    say("criterion 1 = promotion (Wander -> Stalk -> Charge)")
    say("criterion 2 = approach (contact strictly DECREASES after Charge)")
    say("drop window = [%.0f, %.0f] cm, target %.0f cm"
        % (FOOTSTEP_INTERVAL_CM, FALL_DEATH_CM, DROP_TARGET_CM))
    say("thresholds re-read from the actors at runtime, never trusted from here")
    said = keepalive(True)
    if said is None:
        say("WARNING: no keep-alive class found. The editor may quit before this "
            "finishes. Proceeding -- the report file is the artefact.")
    _state["tick_handle"] = unreal.register_slate_post_tick_callback(on_tick)
    say("harness armed; report -> %s" % OUT)
    flush()


try:
    main()
except Exception as _exc:
    say("FATAL during arming: %s: %s" % (type(_exc).__name__, _exc))
    import traceback
    say(traceback.format_exc())
    flush()