"""
pie_moving_player_night.py -- a full 360 s PIE night on L_ParkNight with a player
that ACTUALLY MOVES AND MAKES NOISE ON A SCHEDULE, so that every promotion in
AGNThreat::OnPerceptionUpdated is reachable and every log line is emitted.

STATUS: WRITTEN 2026-10-06, LANE W11-6. **NEVER RUN.** No editor was launched, no build was
made, and there is no receipt on disk. Every claim this docstring makes about behaviour is
read off source with a `file:line`, or off a log ALREADY on disk. Anything about what the
script WILL do is a design claim, and a design claim is not a measurement. The engine lane
runs it; this lane does not.

================================================================================
1. THE GAP, AND WHAT IS ACTUALLY MISSING FROM IT
================================================================================

Every promotion in `AGNThreat::OnPerceptionUpdated` is loudness-gated, and the only
`UAISense_Hearing::ReportNoiseEvent` call sites in the whole module are player actions. So
an unattended PIE night with a stationary player emits nothing.

That part is right. But the framing "Stalk and Charge have never been observed" is
OUT OF DATE, and it matters because the design below is built on the true version:

  * `_staging/pie_L_ParkNight_223254.log` (2026-10-04, the run whose fall-off-the-world
    defect prompted the floor guard) contains, in its own engine log:
        :3367  `[GNLog] threat state -> Charge`        <-- 0.17 s after `verbdriver beat=0 verb=jump`
        :3395  `[GNLog] threat state -> Stalk`         <-- 0.016 s after `gait=walk loudness=0.5500`
        :3437  `[GNLog] threat state -> Charge`        <-- 0.015 s after `gait=sprint loudness=1.6500`
  * `_staging/pie_w9reverb_045626.log` (2026-10-05, AFTER the floor guard) contains
        :3420  `threat state -> Charge`   (after the t=8 jump)
        :3642  `threat state -> Charge`   (after `gait=sprint loudness=1.6500`)
    ...and NO `Stalk` at all. Five `threat state` lines in that file: Wander, Charge,
    Wander, Charge, Wander.

So Stalk and Charge ARE reachable at runtime; AGENTS.md section 4's "only `Wander` is
reachable at runtime" is true of an UNATTENDED night and false of a driven one, and the
`ff6c9c1` claim ("the ladder is OBSERVED") is backed by the unit test while this file's
park runs already showed it live. Both facts are stated here because the design below
depends on the second one being fragile.

WHY THE 2026-10-05 RUN MISSED STALK -- and it is an ORDERING defect, not a gate defect.
This is the single most important finding in this lane, because it is invisible in the
source and only shows in a log:

    verb at t=8   : Jump   -> landing loudness 0.9 >= 0.75  -> `SetState(Charge)`
    verb at t=12  : crouch -> 0.2475 < 0.30, no promotion, still Charge
    verb at t=21  : walk   -> 0.55 >= 0.30, but `OnPerceptionUpdated`'s Stalk arm is
                              `State == EGNThreatState::Wander && bLoudEnoughToStalk`
                              (GNThreat.cpp:1798). State is CHARGE, so the arm does not
                              fire. The walk is heard and tracked and promotes NOTHING.
    t=20..24      : Charge's 12 s timeout (GNThreat.cpp:2189) -> `SetState(Wander)`
                    -- which does NOT route through Stalk.

The shipped default script therefore spends its only walk beat on a state that cannot
accept it. `MakeDefaultParkNightScript`'s own comment says "t=21 Walk. 0.55 >= 0.30, so
this is the STALK evidence" (GNVerbDriver.h:540). It is not, in that ordering, and the
10-05 log is the proof.

THIS SCRIPT THEREFORE DRIVES THE ORDER, not just the verbs. Its schedule puts the
Stalk-producing walk BEFORE any Charge-producing verb, and repeats it after the Charge
times out, so Stalk has two independent chances.

================================================================================
2. THE LOUDNESS LADDER, RE-DERIVED THIS SESSION (2026-10-06)
================================================================================

Nothing below is inherited. Every value was read out of the source in this session, and
the widely-cited pointers were re-derived rather than trusted -- the brief's warning is
correct: `GNVerbDriver.h:16` still says `OnPerceptionUpdated` is at `GNThreat.cpp:1393`,
which is the `AddDynamic` line, not the definition.

EMITTERS -- the ONLY two `ReportNoiseEvent` call sites in the module, confirmed by a
module-wide grep:

  E1  GNCharacter.cpp:1693   `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this)`
                             reached only from `EmitFootstepNoise` (:1624), which is called
                             from `Tick` at :361 behind two gates:
                               :355  `if (!bDead && GetVelocity().Size() > 40.0f)`
                               :358  `if (DistSinceLastStep >= FootstepIntervalDistance)`
  E2  GNCharacter.cpp:1698   the same call inside `MakeNoiseForAI` (:1696), whose two
                             callers are a jump landing (:803, `LandingNoiseLoudness`) and
                             the dying-torch noise (:1605, `DyingFlashlightNoiseLoudness`).

LOUDNESS VALUES, and the precedence that combines them (`GetGaitNoiseLoudness`,
GNCharacter.cpp:1202-1217 -- deliberately the same three lines `EmitFootstepNoise`
runs at :1627/:1664):

  FootstepNoiseLoudness      0.55    GNCharacter.h:1079
  CrouchedNoiseMultiplier    0.45    GNCharacter.h:1083
  SprintNoiseLoudnessMultiplier 3.00 GNCharacter.h:745
  LandingNoiseLoudness       0.90    GNCharacter.h:1104
  DyingFlashlightNoiseLoudness 0.35  GNCharacter.h:703

  crouch-walk   0.55 * 0.45            = 0.2475   BELOW StalkHearingThreshold
  walk          0.55                   = 0.5500   >= Stalk
  sprint        0.55 * 3.0             = 1.6500   >= Charge
  jump landing  hard-coded             = 0.9000   >= Charge
  dying torch   hard-coded             = 0.3500   >= Stalk, < Charge

THRESHOLDS, and the single line that consumes each:

  StalkHearingThreshold  0.30   GNThreat.h:51   consumed at GNThreat.cpp:1788
  ChargeHearingThreshold 0.75   GNThreat.h:67   consumed at GNThreat.cpp:1787
  bChargeOnLoudNoise     true   GNThreat.h:76   ANDed into the Charge gate at :1786
  HearingRange        4000.0    GNThreat.h:98   audible = HearingRange * Loudness, so
                                                 walk 2200 cm, sprint 6600 cm

The four promoted transitions, all in `OnPerceptionUpdated` (GNThreat.cpp:1759):
  :1790  Wander|Stalk  AND loud >= 0.75                -> Charge
  :1798  Wander        AND loud >= 0.30                -> Stalk
  :1802  Retreat       AND StateTimer > 4.0 AND >= 0.30-> Stalk
  :2078`TransitionCheck` proximity <= AttackDistance 220 -> Attack   (GNThreat.cpp:2146)
  :2113 beam in FlashlightLethalRange 900 + vertical     -> Attack
  :2119 beam held >= FlashlightScareTime 1.2 s           -> Retreat

SPRINT REACHABLE FRACTION -- CONFIRMED, and it is 12.8 %.
  CHASE_1 YardSprint  TriggerGameHour 1.0  DurationSeconds 20.0  GrandpaNightGameMode.cpp:143-144
  CHASE_2 TowerClimb  TriggerGameHour 3.0  DurationSeconds 26.0  GrandpaNightGameMode.cpp:154-155
  RealSecondsPerGameHour = 60.0 (GrandpaNightGameMode.h:328), night ends at hour 6.0
  => 360 s.  (20 + 26) / 360 = 46/360 = 0.12778 = 12.78 % -> "12.8 %" CONFIRMED.
  Windows in wall seconds: CHASE_1 [60.0, 80.0], CHASE_2 [180.0, 206.0].
  The gate is real and is not a formality: `ApplySprintGait` (GNCharacter.cpp:527-537)
  ANDs `bChaseGateOpen` with `bSprintHeld`, so `SetSprintHeld(true)` outside a window
  produces loudness 0.55, not 1.65. The 10-05 log shows the window open at :3614
  `chase start ... gate=1` and the sprint beat firing at :3632, and `gait=sprint` at
  :3637 -- inside the window, 1.65, Charge at :3642.

THE BATTERY NEVER REACHES ITS LOW BAND IN A NIGHT, and this is measured, not assumed:
`FlashlightBatteryCapacity` 480 (GNCharacter.h:630) at `FlashlightBatteryDrainRate` 1.0/s
(:638), and `GetBatteryBand` opens the low band below 480 * 0.20 = 96, i.e. after 384 s
of burn -- longer than the 360 s night. So `bFlickering` never becomes true and the
0.35 dying-torch noise NEVER FIRES in a standard night. The battery's proof in this
script is therefore the CHARGE VALUE FALLING, and the script records
`battery_delta_s` rather than asserting a band crossing it cannot reach.

================================================================================
3. WHAT THIS SCRIPT MAKES REACHABLE THAT IS NOT TODAY
================================================================================

(a) STALK, reliably, by ORDERING the verbs. See section 1. The 10-05 park run shows it
    is currently missed on the default script, and missed silently.

(b) RETREAT -- the FNAF4 flashlight dilemma, and the one thing NOTHING on disk has ever
    produced. It needs the beam held for `FlashlightScareTime` 1.2 s at a range above
    `FlashlightLethalRange` 900, and the beam test is
        dot(Player->GetActorForwardVector(), ToGrandpa) > FlashlightBeamDotThreshold 0.925
    (GNThreat.cpp:2100, threshold GNThreat.h:114). `AGNVerbDriver` CANNOT satisfy it,
    and the file says so in its own words at GNVerbDriver.cpp:1044-1046: "the driver
    never turns the pawn, because steering is pathfinding and the driver's job is to
    press verbs, not to route." Its input is `AddMovementInput(Pawn->GetActorForwardVector())`
    against a forward vector pinned to the spawn yaw -- measured, `pie_w9reverb_045626.log:3741`
    reads `fwd=(-1.00,0.00,0.00)`. So no shipped driver has ever aimed the torch, and
    Attack-by-beam and Retreat are both unreachable through `gn.night.verbdriver`.
    THIS SCRIPT OWNS THE YAW, via `AddControllerYawInput` -- which is not an invention:
    it is literally the body of `HandleLook` (GNCharacter.cpp:837), and
    `bUseControllerRotationYaw = true` (:165) makes the pawn's forward follow it.

(c) ATTACK -- terminal, so it needs its own arm (section 5). `SetState(Attack)` runs the
    player's death path inside the same call (GNThreat.cpp:1547-1575) and the night
    resolves a LOSS. A single run therefore CANNOT prove both a dawn Win and an Attack;
    asking for both in one receipt is asking for a contradiction.

(d) peek / listen / battery as PROVEN-OBSERVED rather than merely scheduled. All three
    are `UFUNCTION(BlueprintCallable)` on `AGNCharacter` (GNCharacter.h:499/:503/:534) so
    they are callable from Python, and each has readback predicates this script samples
    every tick rather than trusting the call.

(e) A per-state TICK COUNT, and a second independent count of the same fact scraped from
    the engine's own log lines. See section 7.

================================================================================
4. WHY THE SCRIPT DRIVES THE PAWN DIRECTLY AND DOES NOT USE AGNVerbDriver
================================================================================

`gn.night.verbdriver` works -- PROVEN on disk: `pie_w9reverb_045626.log` has 17
`verbdriver beat=` lines and a terminal `verbdriver FINISHED beats_applied=9
beats_rejected=0 ... floor_probe_blocks=34 floor_guard_trips=0 movement_suppressed=0`.
It is still the wrong instrument here, for four reasons, each measured or read:

  1. `MakeDefaultParkNightScript()` is `static` and explicitly NOT a UFUNCTION
     (GNVerbDriver.h:553-556), so Python cannot install a corrected schedule -- and the
     schedule is the defect (section 1).
  2. It cannot aim (GNVerbDriver.cpp:1044-1046), and aiming is requirement (b).
  3. Its one-shot bootstrap is armed from the command line (`-ExecCmds`), so a run that
     wants a DIFFERENT schedule must either pass a different command (impossible; there
     is one hard-coded factory call at GNVerbDriver.cpp:1484) or re-arm from Python via
     `SetScript` + `ResetRun`, which needs the same class binding it was trying to avoid.
  4. If the harness ALSO passes `gn.night.verbdriver`, two writers would fight over one
     pawn -- the exact hazard GNVerbDriver.cpp:1480-1482 names. So this script DETECTS a
     driver already in the world, disables its tick, and records that it did.

CONTAINMENT IS REDONE HERE RATHER THAN BORROWED, and the reason is a measured instrument
fault: the ahead-floor probe is a trace, and AGENTS.md section 2.5 records that
`line_trace_single` "returns `null` at 0/5 points in the PARK". A guard built on a probe
this project has already measured as broken in the target level is not a guard. This
script instead uses the arm-agnostic half only -- a FROZEN Z datum latched from the pawn's
own first grounded sample, plus a hard travel cap, plus steering TOWARD the threat -- and
reports `floor_guard_trips`, `min_pawn_z`, `max_travel_cm` as numbers rather than a
boolean, so a reader can judge containment without trusting a flag.

================================================================================
5. ARMS. WHY ONE RUN CANNOT PROVE EVERYTHING
================================================================================

`beam_mode`, in the config:

  "retreat_only"  present the beam only while 1100 cm < d <= 2400 cm. Retreat fires at
                  1.2 s of exposure. If he closes inside 1100, back away 2 s and
                  re-check. EXPECTED: Wander, Stalk, Charge and Retreat all observed, and
                  the night ends `night survived state=Win`.
  "attack"        present the beam from t>=60 with no withdrawal, so the lethal-range
                  test at GNThreat.cpp:2113 fires. EXPECTED: Attack observed, and the
                  night resolves a LOSS with `trigger=threat_attack`.
  "off"           never light the torch. Control arm: everything except the beam.

The 1100 cm figure is `FlashlightLethalRange` 900 + 200 cm of margin, chosen so a
one-frame approach while the light is already on cannot cross the lethal test. It is a
harness constant and is named `BEAM_SAFE_MIN_CM` in the code so a reader can see it is a
choice, not a measurement.

================================================================================
6. THE MAP, ASSERTED THREE INDEPENDENT WAYS (AGENTS.md section 3 trap 7)
================================================================================

`EditorStartupMap` is the park (`Config/DefaultEngine.ini:3`) whatever this script
believes, so `load_level` is explicit and the load happens ONCE, before PIE, at module
scope -- never inside the slate post-tick callback. Swapping worlds inside a tick is what
produced `EditorServer.cpp:1951 "World Memory Leaks"` and killed a run meant to verify a
fix (`_staging/homecol_pie.py:9-14`).

  CH1  `EditorLevelLibrary.get_current_level()`, read in the phase where it is valid
       (pre-PIE; it returns None once PIE owns the tick, MEASURED in w7_camcut_pie.py).
  CH2  The engine's OWN line, read out of the live log by this script:
         LogPlayLevel: ... to /Game/GrandpaNight/Maps/UEDPIE_0_<Map>
       Channel 2 is independent of every Python accessor here, which is the point.
  CH3  The PIE world's own name. `UWorld::GetMapName()` in PIE returns the world's
       object name, and `World.get_name()` in Python returns the same string; the
       docstring says so rather than pretending Python called a C++ method. `get_path_name()`
       is recorded beside it as the same fact by a second accessor.
  CH4  A bonus fourth: the THREAT actor's `get_outer().get_name()` -- a different object
       reaching the same world fact by a different route.

The load route is `MAP LOAD FILE="<abs .umap>"`, not the MCP `load_level`, because the
MCP route refuses with "the level has unsaved changes" and leaves the editor on the park
(`_staging/build/w5_load_level.py:5-17`), and refusing to save a foreign lane's dirty
package is this script's decision not to make. The load is POLLED, never slept once: an
immediate read returns the OLD world, which is how a "loaded" run goes on to measure the
previous level.

================================================================================
7. COUNTERS, AND THEIR POSITIVE CONTROLS
================================================================================

The project's most expensive recurring failure is a sweep that reports 0 hits for real
evidence. So every counter here has a control that MUST be non-zero, and the verdict is
the STRING "UNDETERMINED ..." rather than a boolean `false` whenever a control fails --
because a boolean false built on a dead instrument is indistinguishable from a measured
negative. That exact failure already happened once in this repo: the first
`cutscene_camcut_pie` run died on its first sample with AttributeError and still wrote
`"CAMERA_CUT_TOOK_VIEW_TARGET": false` with `"samples": 0`
(`_staging/build/w7_camcut_pie.py:513-533`).

  COUNTERS (all in the JSON receipt, all integers unless noted)

    tick_frames_total          how many samples the tick took at all
    state_ticks{Wander,Stalk,Charge,Attack,Retreat}
    state_seconds{Wander,...}   the same counts x the measured sample period
    state_first_t{}, state_last_t{}   when each state was first/last seen
    state_source_log_count{}    INDEPENDENT count, scraped from `[GNLog] threat state -> X`
                                in the live log. Two counters for one fact.
    player_steps_product       `UGNAudioDirector::GetPlayerFootstepCount()` -- the
                                PRODUCT's own footstep bus count (GNAudioDirector.h:609,
                                BlueprintPure, added 2026-10-06 by lane W8-1). Read from a
                                POLLED subsystem handle every tick, not once at setup.
                                ⛔ IT IS A KNOWN-ZERO RIGHT NOW: the header records that the
                                three Play* footstep entry points had exactly ONE caller
                                each and every one was a CONSOLE command
                                (`gn.audio.step`, GNAudioDirector.cpp:2934), so nothing in
                                the shipping path reaches them. A 0 here is therefore the
                                EXPECTED result and is NOT a failure of this instrument --
                                it is lane W8-1's open defect, measured. It is recorded and
                                not used as a control, and `player_steps_source` always
                                names which of the two counters is live.
    player_steps_estimate      ticks where speed > 40 cm/s AND distance since the last
                                estimate >= FootstepIntervalDistance 120
    gait_ticks{walk,crouch,sprint,idle}
    loudness_gait_now / loudness_gait_min / loudness_gait_max
                               from `GetGaitNoiseLoudness(sprint, crouch)` -- the loudness
                               the pawn WOULD emit at its current gait, labelled as such.
                               It is NOT the threat's `LastNoiseLoudness`: that field is a
                               plain member with no UPROPERTY (GNThreat.h:375) and is
                               unreachable from Python. Stated so nobody reads this as
                               "he heard 1.65".
    loudness_threshold_crossings{stalk,charge}
                               ticks where loudness_gait_now crossed 0.30 / 0.75 against
                               the previous tick. This is the gate being exercised, counted.
    battery_start / battery_end / battery_min / battery_delta_s / battery_band_seen[]
    flashlight_on_ticks / flashlight_off_ticks / flashlight_on_edges / flashlight_off_edges
    peek_ticks / peek_on_edges
                                `peek_on_edges` counts ATTEMPTS, not successes. The peek's
                                refusal reasons are the product's own log lines
                                (`peek refused reason=light-off | battery-exhausted |
                                no-charge`, GNCharacter.cpp:1017/1023/1032) and are scraped
                                as `peek_refused`, so an attempt that was refused and an
                                attempt that worked are distinguishable in the receipt rather
                                than both reading as "a peek happened".
    listen_ticks / listen_on_edges
    crouch_ticks / sprint_held_ticks / sprint_active_ticks
    jump_attempts / jump_airborne_ticks
    beam_presented_ticks / beam_in_cone_ticks / beam_distance_min / beam_distance_max
    threat_distance_min / threat_distance_max
    floor_guard_trips / min_pawn_z / max_travel_cm
    anim_play_lines             `[GNLog] threat anim play` count scraped from the log

  POSITIVE CONTROLS -- each MUST be non-zero or the verdict is UNDETERMINED

    POS-1  tick_frames_total >= 1
           The sampler ran. Without it every counter below is a measured zero.
    POS-2  player_ticks_over_40cmps >= 1
           The velocity gate at GNCharacter.cpp:355 passed at least once. THIS is the
           control that matters most: it is the gate in front of the only emitter that
           produces Stalk, and a run where it never passes has NOT tested the ladder --
           it has proved the pawn never moved.
    POS-3  the live log was READABLE
           `scrape_log_counts()["readable"] is True`. It is NOT a demand for a
           `[GNLog] threat state` hit, and the difference is the point: if the log cannot be
           read then BOTH the CH2 map channel and the independent state count are VOID, and
           the script says so rather than quietly dropping them. Requiring a threat-state
           HIT here would be wrong -- `Wander` may legitimately never print, because
           `SetState` early-outs on an unchanged state (GNThreat.cpp:1495) and `State`
           defaults to Wander. A run can spend 360 s in Wander with zero lines, and that
           is a correct zero rather than a broken log.
           The threat-line count is still CROSS-CHECKED against the sampled ticks below
           (`states_both_agree`), which catches the real failure this control cannot:
           a readable log that is silently missing this session's lines.
    POS-4  loudness_threshold_crossings["charge"] >= 1
           The schedule actually pushed loudness across 0.75. If it did not, Charge was
           never on the table and a zero Charge counter means nothing.
    POS-5  battery_delta_abs > 0
           The battery model moved. In a frozen fixture it would not, so this
           distinguishes a real ticking world from a stalled one.
    POS-6  threat_object_reads >= 1
           `get_threat_state()` returned a real enum, so the state counter reads the
           engine and not a default.
    POS-7  map_channels_agree >= 3
           Three of CH1..CH4 independently said the requested map.

  CONTROLS THAT ARE EXPECTED TO BE ZERO, and whose non-zero is a FAILURE

    NEG-1  floor_guard_trips == 0
    NEG-2  max_travel_cm <= TRAVEL_CAP_CM
    NEG-3  min_pawn_z >= floor_datum - FLOOR_MARGIN_CM, OR floor_guard_trips > 0
           The third is not a boolean because the guard is a REACTION, not a prevention:
           a trip means the invariant fired, which is the mechanism working, but it also
           means the night's movement evidence is void. So `min_pawn_z` and
           `floor_guard_trips` are both reported as numbers and the reader decides; a script
           that reported only "containment: PASS" would be reporting that it did not notice.

  CONTROLS THAT ARE EXPECTED ZERO, and whose NON-ZERO is a FINDING RATHER THAN A PASS
    Z-1  `player_steps_product == 0` is the EXPECTED value (section 7, POS note above). It
         is not scored. If it is non-zero, lane W8-1's missing-call defect is closed and
         that is a finding worth reading, not a reason to relax anything.

================================================================================
8. TRAPS THIS SCRIPT ENCODES AS CHECKS RATHER THAN AS PROSE
================================================================================

  * Cutscene assets live at `/Game/GrandpaNight/Cutscenes/` -- NOT `Sequences/`
    (`GNCutsceneEndpoint.cpp:33`, `CutsceneRoot`). The receipt records the resolved
    `ActiveCutsceneName` and `CutscenePackagePath` and sets
    `cutscene_root_ok` false if either mentions `Sequences`.
  * A live `CineCameraActor` defaults to FOV 90.0 and `author_cutscenes.py` never
    authors FOV. This script spawns NO camera, and says so in the receipt
    (`cameras_spawned: 0`). It still samples the view target every tick and, if a
    CineCameraActor is ever found to be the view target, records `cine_fov` and sets
    `camera_fov_is_unauthored_default` when that reads 90.0.
  * The editor quits the moment a `-ExecutePythonScript` script returns
    (`EditorPythonExecuter.cpp:71-78`), so `set_keep_python_script_alive(True)` is set
    before the tick is armed and released only in `finish()`. Two prior runs in this repo
    died at ~30 s with `LogExit: Exiting.` and produced zero samples
    (w7_camcut_pie.py:558-582).
  * `unregister_slate_post_tick_callback` takes the HANDLE `register_slate_post_tick_callback`
    returned, not the function. Passing the function raised TypeError on every tick in a
    prior run here and left a truncated JSON receipt (w7_camcut_pie.py:474-487).
  * `-ExecCmds` splits on COMMA ONLY, so `-ExecCmds="a; b"` arrives as ONE line and NEITHER
    command arms (`_staging/run_level_pie.ps1:104-131`). This script documents the working
    form in the usage block and does not assume any `-ExecCmds` was passed at all.
  * The gate and the command are one `-ExecCmds` string: `gn.night.autoplay` is issued from
    here over `execute_console_command`, so the harness does not need it on the line.

================================================================================
9. USAGE (the engine lane's part; NOT run here)
================================================================================

Config (all optional, defaults shown), at _staging/w11_6_config.json:

  {
    "map": "L_ParkNight",
    "do_load": true,
    "beam_mode": "retreat_only",     # "retreat_only" | "attack" | "off"
    "arm": "A",                      # free-form tag, lands in the receipt path
"night_s": 360.0,
    "wait_pie_s": 300.0,
    "log_path": "E:\\GNight\\Saved\\Logs\\NightWithGrandpa.log",
    "out_dir":  "E:\\GNight\\_staging\\w11_6_receipts",
    "quarantine_existing_verbdriver": true,
    "quit_editor_at_end": false
  }

PowerShell, from _staging (the shape `_staging/run_level_pie.ps1` uses):

  pwsh -File E:\\GNight\\_staging\\rebuild_and_launch.ps1
  # then, with the editor up and MCP on :8000, load the level, start PIE InViewPort
  # (bSimulate=$false -- SIMULATE HAS NO LOCAL PLAYER, so there is no player controller
  # and therefore no pawn: w7_camcut_pie.py:596-609 measured the view target as
  # SpectatorPawn for 75 samples), and run:
  UnrealEditor-Cmd.exe E:\\GNight\\NightWithGrandpa.uproject -log
      -ExecCmds="py E:/GNight/_staging/build/pie_moving_player_night.py"

  WAIT FOR: `[W11-6] FINISH` and then read the receipt JSON. The script prints one
  `COUNTERS <json>` line per 30 s of the night so a tail of the log is enough to tell a
  live run from a stalled one.
"""

import json
import math
import os
import sys
import time
import traceback

import unreal

# ======================================================================================
# CONFIG
# ======================================================================================

TAG = "W11-6"


def say(m):
    """Defined HERE, above every module-level statement that can fail, because `_R` does not
    exist yet when this is first called.

    ⛔ THAT IS A REAL BUG THIS LANE CAUSED AND THEN FIXED, and the shape is worth recording.
    `say` was originally defined below `_read_config`, so a run with NO config file -- the
    normal case on a first run, since the file is optional -- raised
    `NameError: name 'say' is not defined` at IMPORT, from inside the exception handler.
    The editor would have shown one warning and no receipt, which reads exactly like a
    script that ran and found nothing. A logging call that is only reached on the failure
    path is precisely the one that is not there.
    """
    unreal.log("[%s] %s" % (TAG, m))
    try:
        print("[%s] %s" % (TAG, m))
        sys.stdout.flush()
    except Exception:
        pass


def warn(m):
    try:
        unreal.log_warning("[%s] %s" % (TAG, m))
    except Exception:
        pass
    say("WARNING: " + m)


DEFAULT_CONFIG = {
    "map": "L_ParkNight",
    "do_load": True,
    "beam_mode": "retreat_only",
    "arm": "A",
"night_s": 360.0,
    "wait_pie_s": 300.0,
    "log_path": "E:\\GNight\\Saved\\Logs\\NightWithGrandpa.log",
    "out_dir":  "E:\\GNight\\_staging\\w11_6_receipts",
    "quarantine_existing_verbdriver": True,
    "quit_editor_at_end": False,
}
CONFIG_PATH = r"E:\GNight\_staging\w11_6_config.json"


def _read_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH) as fh:
            over = json.load(fh)
        if isinstance(over, dict):
            cfg.update(over)
        else:
            say("CONFIG IS NOT A DICT at %s -- defaults used, and this is recorded"
                % CONFIG_PATH)
            cfg["_config_error"] = "not a dict"
    except Exception as exc:
        # Not fatal and NOT silent: a missing config is the normal case on a first run,
        # and every default below is a measured constant rather than a guess.
        say("no config at %s (%s: %s) -- running on documented defaults"
            % (CONFIG_PATH, type(exc).__name__, exc))
        cfg["_config_error"] = "%s: %s" % (type(exc).__name__, exc)
    return cfg


# ======================================================================================
# THE MEASURED CONSTANTS. Every one carries its `file:line`. Re-derived 2026-10-06; do
# NOT trust a pointer from a brief or a predecessor (section 2 of the docstring).
# ======================================================================================

MAP_PKG = "/Game/GrandpaNight/Maps"
MAP_DISK = r"E:\GNight\Content\GrandpaNight\Maps"

STALK_THRESHOLD = 0.30      # AGNThreat::StalkHearingThreshold, GNThreat.h:51
CHARGE_THRESHOLD = 0.75     # AGNThreat::ChargeHearingThreshold, GNThreat.h:67
HEARING_RANGE_CM = 4000.0   # AGNThreat::HearingRange, GNThreat.h:98
CHARGE_ON_LOUD_NOISE = True  # AGNThreat::bChargeOnLoudNoise, GNThreat.h:76

FOOT_LOUDNESS = 0.55        # AGNCharacter::FootstepNoiseLoudness, GNCharacter.h:1079
CROUCH_MULT = 0.45          # AGNCharacter::CrouchedNoiseMultiplier, GNCharacter.h:1083
SPRINT_MULT = 3.00          # AGNCharacter::SprintNoiseLoudnessMultiplier, GNCharacter.h:745
LAND_LOUDNESS = 0.90        # AGNCharacter::LandingNoiseLoudness, GNCharacter.h:1104
DYING_TORCH_LOUDNESS = 0.35 # AGNCharacter::DyingFlashlightNoiseLoudness, GNCharacter.h:703

VELOCITY_GATE_CM_S = 40.0  # the `if (!bDead && GetVelocity().Size() > 40.0f)` gate,
                            # GNCharacter.cpp:355
FOOTSTEP_INTERVAL_CM = 120.0   # AGNCharacter::FootstepIntervalDistance, GNCharacter.h:1076
BATTERY_CAPACITY = 480.0       # GNCharacter.h:630
BATTERY_DRAIN = 1.0            # GNCharacter.h:638

# Chase windows, from the rules the GameMode builds in its own constructor:
#   Yard  TriggerGameHour 1.0  DurationSeconds 20.0   GrandpaNightGameMode.cpp:143-144
#   Tower TriggerGameHour 3.0  DurationSeconds 26.0   GrandpaNightGameMode.cpp:154-155
#   RealSecondsPerGameHour 60.0 (GrandpaNightGameMode.h:328), night = 6 h = 360 s.
SECONDS_PER_GAME_HOUR = 60.0
NIGHT_HOURS = 6.0
NIGHT_SECONDS = SECONDS_PER_GAME_HOUR * NIGHT_HOURS            # 360.0
CHASE_1 = (1.0 * SECONDS_PER_GAME_HOUR, 1.0 * SECONDS_PER_GAME_HOUR + 20.0)   # (60, 80)
CHASE_2 = (3.0 * SECONDS_PER_GAME_HOUR, 3.0 * SECONDS_PER_GAME_HOUR + 26.0)   # (180, 206)
SPRINT_REACHABLE_S = 20.0 + 26.0
SPRINT_REACHABLE_FRACTION = SPRINT_REACHABLE_S / NIGHT_SECONDS  # 0.12778 = 12.8 %

# Beam / terminal geometry, all AGNThreat.
BEAM_DOT = 0.925             # FlashlightBeamDotThreshold, GNThreat.h:114
BEAM_LETHAL_CM = 900.0       # FlashlightLethalRange, GNThreat.h:106
BEAM_VERTICAL_LETHAL_CM = 900.0  # FlashlightVerticalLethalRange, GNThreat.h:123
BEAM_SCARES_AFTER_S = 1.2    # FlashlightScareTime, GNThreat.h:127
RETREAT_DURATION_S = 8.0     # RetreatDuration, GNThreat.h:131
ATTACK_DISTANCE_CM = 220.0   # AttackDistance, GNThreat.h:102
PLAYER_FLASHLIGHT_RANGE_CM = 2400.0  # AGNCharacter::FlashlightRange, GNCharacter.h:596
PEEK_MAX_S = 2.5             # AGNCharacter::PeekMaxDuration, GNCharacter.h:813
CUTSCENE_ROOT_OK = "/Game/GrandpaNight/Cutscenes/"   # GNCutsceneEndpoint.cpp:33
CUTSCENE_ROOT_BAD = "Sequences"

# HARNESS CHOICES, and named as choices so nobody mistakes them for measurements.
BEAM_SAFE_MIN_CM = BEAM_LETHAL_CM + 200.0   # present the beam only above this
FLOOR_MARGIN_CM = 150.0   # mirrors AGNVerbDriver::FloorMarginCm's rationale: containment
                          # fires no later than the depth past which the product stops
                          # caring (GNCharacter.cpp:793, FallDeathHeight 150)
TRAVEL_CAP_CM = 60000.0  # 600 m; the park's own long axis is ~100 m and a runaway push
                         # is the failure this catches (measured elsewhere: 427516 cm)
DATUM_ARM_DELAY_S = 1.5   # do not latch the floor datum until the pawn has settled
YAW_MAX_DEG_PER_TICK = 12.0  # slew cap, so the aim is a turn and not a snap
BACKAWAY_S = 2.0          # how long to retreat when the beam would be lethal
COUNTER_LOG_EVERY_S = 30.0

STATES = ("Wander", "Stalk", "Charge", "Attack", "Retreat")

# ======================================================================================
# RECEIPT
# ======================================================================================

_CFG = _read_config()
_MAP = str(_CFG["map"])
_BEAM_MODE = str(_CFG["beam_mode"])
_ARM = str(_CFG["arm"])
_OUT_DIR = str(_CFG["out_dir"])
_RESULT_PATH = os.path.join(_OUT_DIR, "w11_6_%s_%s.json" % (_ARM, _MAP))
_LOG_PATH = str(_CFG["log_path"])

_R = {
    "tag": TAG,
    "config": _CFG,
    "run": {
        # `globals().get` rather than a bare `__file__`: under `-ExecutePythonScript` the
        # module may be exec'd without a filename, and a bare `__file__` in a dict literal
        # would be a NameError at import -- i.e. before the tick is even armed.
        "script": os.path.abspath(str(globals().get("__file__", "?"))),
        "python": sys.version,
        "started_wall": time.strftime("%Y-%m-%d %H:%M:%S"),
        "constants": {
            "stalk_threshold": STALK_THRESHOLD,
            "charge_threshold": CHARGE_THRESHOLD,
            "hearing_range_cm": HEARING_RANGE_CM,
            "charge_on_loud_noise": CHARGE_ON_LOUD_NOISE,
            "foot_loudness": FOOT_LOUDNESS,
            "crouch_mult": CROUCH_MULT,
            "sprint_mult": SPRINT_MULT,
            "land_loudness": LAND_LOUDNESS,
            "dying_torch_loudness": DYING_TORCH_LOUDNESS,
            "velocity_gate_cm_s": VELOCITY_GATE_CM_S,
            "footstep_interval_cm": FOOTSTEP_INTERVAL_CM,
            "night_seconds": NIGHT_SECONDS,
            "chase_1_window_s": list(CHASE_1),
            "chase_2_window_s": list(CHASE_2),
            "sprint_reachable_s": SPRINT_REACHABLE_S,
            "sprint_reachable_fraction": SPRINT_REACHABLE_FRACTION,
            "beam_lethal_cm": BEAM_LETHAL_CM,
            "beam_safe_min_cm": BEAM_SAFE_MIN_CM,
            "beam_scares_after_s": BEAM_SCARES_AFTER_S,
            "attack_distance_cm": ATTACK_DISTANCE_CM,
            "player_flashlight_range_cm": PLAYER_FLASHLIGHT_RANGE_CM,
            "beam_dot": BEAM_DOT,
            "floor_margin_cm": FLOOR_MARGIN_CM,
            "travel_cap_cm": TRAVEL_CAP_CM,
        },
    },
    "map_channels": {},
    "capabilities": {},
    "load": {},
    "pie": {},
    "quarantine": {},
    "pawn": {},
    "threat": {},
    "cutscene": {},
    "camera": {"cameras_spawned_by_this_script": 0,
               "cine_view_target_ticks": 0,
               "cine_fov_seen": [],
               "camera_fov_is_unauthored_default": None},
    "counters": {
        "tick_frames_total": 0,
        "sample_period_s_measured": None,
        "state_ticks": {s: 0 for s in STATES},
        "state_seconds": {s: 0.0 for s in STATES},
        "state_first_t": {s: None for s in STATES},
        "state_last_t": {s: None for s in STATES},
        "state_transitions": 0,
        "state_source_log_count": {s: 0 for s in STATES},
        "threat_object_reads": 0,
        "gait_ticks": {"walk": 0, "crouch": 0, "sprint": 0, "idle": 0, "airborne": 0},
        "player_ticks_over_40cmps": 0,
        "peak_speed_cm_s": 0.0,
        "player_steps_product": None,
        "player_steps_source": "none",
        "player_steps_estimate": 0,
        "loudness_gait_now": None,
        "loudness_gait_min": None,
        "loudness_gait_max": None,
        "loudness_threshold_crossings": {"stalk": 0, "charge": 0},
        "battery_start": None,
        "battery_end": None,
        "battery_min": None,
        "battery_max": None,
        "battery_band_seen": [],
        "stamina_min": None,
        "flashlight_on_ticks": 0,
        "flashlight_off_ticks": 0,
        "flashlight_on_edges": 0,
        "flashlight_off_edges": 0,
        "peek_ticks": 0,
        "peek_on_edges": 0,
        "listen_ticks": 0,
        "listen_on_edges": 0,
        "crouch_ticks": 0,
        "sprint_held_ticks": 0,
        "sprint_active_ticks": 0,
        "jump_attempts": 0,
        "jump_airborne_ticks": 0,
        "beam_presented_ticks": 0,
        "beam_withheld_lethal_ticks": 0,
        "beam_in_cone_ticks": 0,
        "beam_distance_min": None,
        "beam_distance_max": None,
        "threat_distance_min": None,
        "threat_distance_max": None,
        "threat_nav_on_mesh_ticks": 0,
        "floor_guard_trips": 0,
        "min_pawn_z": None,
        "max_travel_cm": 0.0,
        "player_below_killz": 0,
        "pawn_spawn": None,
        "pawn_death_observed": False,
    },
    "log_scrape": {},
    "phases": [],
    "positive_controls": {},
    "negative_controls": {},
    "verdict": None,
    "errors": [],
}

# Scratch that is not a receipt.
_S = {
    "tick_handle": None,
    "t0": None,
    "run_t": None,          # seconds since the first PIE tick
    "stage": "boot",
    "finished": False,
    "last_state": None,
    "last_flash": None,
    "last_peek": None,
    "last_listen": None,
    "last_sprint_held": None,
    "last_crouch": None,
    "last_loudness": None,
    "last_step_est_at": None,
    "prev_loc": None,
    "floor_z": None,
    "floor_z_armed_at": None,
    "floor_z_retired_after_trip": False,
    "backaway_until": None,
    "jump_at": None,
    "driver_quarantined": None,
    "last_counter_log": 0.0,
    "speed_sum": 0.0,
    "speed_n": 0,
    "phase_label": "",
    "last_killz_check": 0.0,
}


# `say` and `warn` are defined near the top of the file, before `_read_config`, because a
# missing config file is the NORMAL case and that path logs. A second definition here
# would shadow the early one harmlessly in CPython but would read as two owners, which is
# the exact defect class the project's own rule names (GNCharacter.h:409-421).


def dump():
    """Never swallow a write failure. A receipt that cannot be written is the difference
    between a measured run and a run that appears to have happened."""
    try:
        if not os.path.isdir(_OUT_DIR):
            os.makedirs(_OUT_DIR)
        tmp = _RESULT_PATH + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(_R, fh, indent=2, default=str)
        os.replace(tmp, _RESULT_PATH)
        say("wrote %s (%d bytes)" % (_RESULT_PATH, os.path.getsize(_RESULT_PATH)))
    except Exception as exc:
        say("COULD NOT WRITE RECEIPT: %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())


# ======================================================================================
# WORLD ACCESS. Three accessors, tried in order, EVERY failure recorded -- never a bare
# `except: return None`, which is how w7_camcut_pie.py produced a clean-looking run and a
# totally broken instrument (FAULT 2 in its docstring).
# ======================================================================================

def game_world():
    try:
        ws = unreal.EditorLevelLibrary.get_pie_worlds(False)
        if ws:
            for w in ws:
                if "UEDPIE_0_" in str(w.get_name()):
                    return w
            return ws[0]
    except Exception as exc:
        _R["errors"].append("get_pie_worlds: %s: %s" % (type(exc).__name__, exc))
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is not None:
            return w
    except Exception as exc:
        _R["errors"].append("UnrealEditorSubsystem.get_game_world: %s: %s"
                            % (type(exc).__name__, exc))
    return None


def editor_world():
    try:
        return unreal.EditorLevelLibrary.get_editor_world()
    except Exception as exc:
        _R["errors"].append("get_editor_world: %s: %s" % (type(exc).__name__, exc))
        return None


# ======================================================================================
# THE MAP, THREE INDEPENDENT CHANNELS (section 6 of the docstring)
# ======================================================================================

def assert_map_pre_pie():
    """CH1. Read in the phase where it is valid: `get_editor_world` returns None once PIE
    owns the tick, which was MEASURED in w7_camcut_pie.py. An assertion that can only be
    evaluated in a phase where it reads null is a gate that does not work."""
    ch = _R["map_channels"]
    try:
        cur = unreal.EditorLevelLibrary.get_current_level()
        ch["CH1_get_current_level"] = str(cur) if cur is not None else None
    except Exception as exc:
        ch["CH1_get_current_level"] = "EXC %s: %s" % (type(exc).__name__, exc)
    try:
        w = editor_world()
        ch["CH1b_editor_world_at_script_start"] = str(w.get_name()) if w else None
    except Exception as exc:
        ch["CH1b_editor_world_at_script_start"] = "EXC %s: %s" % (type(exc).__name__, exc)
    # Recorded, NOT asserted: EditorStartupMap is the park (Config/DefaultEngine.ini:3), so
    # for L_ParkNight this agreeing is a coincidence rather than a confirmation.
    ch["CH1c_editor_startup_map_note"] = (
        "EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight (Config/DefaultEngine.ini:3); "
        "for L_ParkNight CH1b agreeing is NOT independent evidence")


def assert_map_pie(w):
    """CH3 and CH4. CH2 (the engine's own LogPlayLevel line) is scraped separately."""
    ch = _R["map_channels"]
    try:
        ch["CH3_pie_world_name"] = str(w.get_name())
    except Exception as exc:
        ch["CH3_pie_world_name"] = "EXC %s: %s" % (type(exc).__name__, exc)
    try:
        ch["CH3b_pie_world_path_name"] = str(w.get_path_name())
    except Exception as exc:
        ch["CH3b_pie_world_path_name"] = "EXC %s: %s" % (type(exc).__name__, exc)
    for k in sorted(ch):
        say("map.%-38s = %r" % (k, ch[k]))


def count_map_channels():
    """How many of CH1..CH4 independently said the map we were asked for.

    NOT a boolean and NOT a bare count: the per-channel values are printed beside it
    wherever this is reported, because '3 of 5 agreed' without saying which three is the
    same class of defect as a wrong `file:line` -- a pointer that reads as evidence.
    POS-7 demands >= 3, and the verdict names the channels that agreed."""
    agree, which = 0, []
    for key, expect in (("CH1_get_current_level", _MAP),
                        ("CH2_logplaylevel", "UEDPIE_0_%s" % _MAP),
                        ("CH3_pie_world_name", "UEDPIE_0_%s" % _MAP),
                        ("CH3b_pie_world_path_name", _MAP),
                        ("CH4_threat_outer_world", "UEDPIE_0_%s" % _MAP)):
        val = str(_R["map_channels"].get(key) or "")
        if expect and expect in val:
            agree += 1
            which.append("%s=%s" % (key, val[:110]))
    _R["map_channels"]["channels_agreeing_detail"] = which
    say("map CHANNELS AGREEING = %d -> %s" % (agree, which))
    return agree


def scrape_logplaylevel():
    """CH2. The engine's own line, read out of the live log. Independent of every Python
    accessor in this file, which is the entire point of having it.

    The live log rotates on every editor launch and the editor deletes backups mid-session
    (AGENTS.md section 2.4), so this reads ONCE per phase and records how much it read.
    A zero here is recorded as a channel that is VOID, never as a map mismatch."""
    out = {"path": _LOG_PATH, "readable": None, "bytes": None,
           "logplaylevel_hits": 0, "logplaylevel_lines": []}
    try:
        if not os.path.isfile(_LOG_PATH):
            out["readable"] = "absent"
            _R["map_channels"]["CH2_logplaylevel"] = "VOID -- log absent"
            return out
        with open(_LOG_PATH, "r", errors="replace") as fh:
            data = fh.read()
        out["readable"] = True
        out["bytes"] = len(data)
        hits = []
        for line in data.splitlines():
            if "LogPlayLevel" in line and ("UEDPIE_0_" in line or "UEDPIE" in line):
                hits.append(line.strip()[-220:])
        out["logplaylevel_hits"] = len(hits)
        out["logplaylevel_lines"] = hits[-4:]
        if hits:
            _R["map_channels"]["CH2_logplaylevel"] = hits[-1]
        else:
            _R["map_channels"]["CH2_logplaylevel"] = "VOID -- 0 LogPlayLevel hits"
    except Exception as exc:
        out["readable"] = "EXC %s: %s" % (type(exc).__name__, exc)
        _R["map_channels"]["CH2_logplaylevel"] = out["readable"]
        _R["errors"].append("scrape_logplaylevel: %s: %s" % (type(exc).__name__, exc))
    return out


def scrape_log_counts():
    """A SECOND, independent count of the same facts the reflection counters measure.

    `[GNLog] threat state -> X` (GNThreat.cpp:1507) is the product's own record of every
    state it ever entered, because SetState is the single funnel for every transition
    (GNThreat.cpp:1504-1506). Counting it is therefore not a log-scraping workaround; it
    is the authoritative transition record, and comparing it against the sampled tick
    counters is the check that the sampler saw the same night."""
    res = {"readable": None, "bytes": None,
           "threat_state": {s: 0 for s in STATES},
           "threat_state_first_t": {s: None for s in STATES},
           "threat_state_last_t": {s: None for s in STATES},
           "threat_state_lines": 0,
           "anim_play": 0,
           "chase_noise_gait": {"walk": 0, "crouch": 0, "sprint": 0},
           "chase_noise_loudness_max": None,
           "flashlight_toggles": 0,
           "peek_start": 0,
           "peek_refused": 0,
           "listen_start": 0,
           "verbdriver_lines": 0,
           "night_terminal": []}
    try:
        if not os.path.isfile(_LOG_PATH):
            res["readable"] = "absent"
            return res
        with open(_LOG_PATH, "r", errors="replace") as fh:
            lines = fh.read().splitlines()
        res["readable"] = True
        res["bytes"] = sum(len(x) for x in lines)
        loud_max = None
        for raw in lines:
            line = raw
            if "[GNLog] threat state -> " in line:
                res["threat_state_lines"] += 1
                tail = line.split("threat state -> ", 1)[1]
                name = tail.split()[0] if tail.split() else "?"
                if name in res["threat_state"]:
                    res["threat_state"][name] += 1
                    res["threat_state_last_t"][name] = line[:23]
                    if res["threat_state_first_t"][name] is None:
                        res["threat_state_first_t"][name] = line[:23]
            elif "threat anim play" in line:
                res["anim_play"] += 1
            elif "chase noise gait=" in line:
                for key in ("sprint", "crouch", "walk"):
                    if "gait=%s" % key in line:
                        res["chase_noise_gait"][key] += 1
                        for tok in line.split():
                            if tok.startswith("loudness="):
                                try:
                                    v = float(tok.split("=", 1)[1])
                                    if loud_max is None or v > loud_max:
                                        loud_max = v
                                except Exception:
                                    pass
                        break
            elif "[GNLog] flashlight " in line:
                res["flashlight_toggles"] += 1
            elif "peek start" in line:
                res["peek_start"] += 1
            elif "peek refused" in line:
                res["peek_refused"] += 1
            elif "listen start" in line or "[GNLog] listen " in line:
                res["listen_start"] += 1
            elif "verbdriver" in line:
                res["verbdriver_lines"] += 1
            elif ("night survived" in line or "night failed" in line
                  or "night outcome" in line):
                res["night_terminal"].append(line.strip()[-200:])
        res["chase_noise_loudness_max"] = loud_max
    except Exception as exc:
        res["readable"] = "EXC %s: %s" % (type(exc).__name__, exc)
        _R["errors"].append("scrape_log_counts: %s: %s" % (type(exc).__name__, exc))
    return res


# ======================================================================================
# CAPABILITY PROBE. Everything downstream branches on this, so it is recorded in full and
# no branch is allowed to fail quietly.
# ======================================================================================

def probe_capabilities():
    cap = _R["capabilities"]

    def has(obj, name):
        try:
            return hasattr(obj, name)
        except Exception as exc:
            cap.setdefault("probe_errors", []).append(
                "hasattr(%s, %s): %s" % (obj, name, type(exc).__name__))
            return False

    cap["EditorLevelLibrary.get_pie_worlds"] = has(unreal.EditorLevelLibrary,
                                                   "get_pie_worlds")
    cap["EditorLevelLibrary.get_current_level"] = has(unreal.EditorLevelLibrary,
                                                      "get_current_level")
    cap["EditorLevelLibrary.load_level"] = has(unreal.EditorLevelLibrary, "load_level")
    cap["SubsystemBlueprintLibrary.get_game_instance_subsystem"] = has(
        getattr(unreal, "SubsystemBlueprintLibrary", object),
        "get_game_instance_subsystem")
    cap["class GNAudioDirector"] = has(unreal, "GNAudioDirector")
    cap["class GNCharacter"] = has(unreal, "GNCharacter")
    cap["class GnThreat"] = has(unreal, "GnThreat")
    cap["class AgNCutsceneEndpoint"] = has(unreal, "AgNCutsceneEndpoint")
    cap["class GnVerbDriver"] = has(unreal, "GnVerbDriver")

    # The pawn's verbs. Each is UFUNCTION(BlueprintCallable) on AGNCharacter, so the
    # snake_case binding is expected; but "expected" is not "measured", so it is measured
    # here against a real instance in `probe_pawn()` and recorded per verb.
    cap["pawn_verbs"] = {}

    for k in sorted(cap):
        if k != "probe_errors":
            say("cap.%-56s = %s" % (k, cap[k]))


# ======================================================================================
# LOAD, ONCE, BEFORE PIE
# ======================================================================================

def load_level_once():
    """`MAP LOAD FILE=` rather than the MCP `load_level`, which refuses a dirty package
    with 'Save the level before loading it' and leaves the editor on the park
    (_staging/build/w5_load_level.py:5-17). POLLED, never slept once: the load is queued,
    so an immediate read returns the OLD world."""
    info = {"requested": _MAP, "route": "MAP LOAD FILE= console command", "loaded": False}
    if not _CFG.get("do_load", True):
        info["skipped"] = "do_load=false -- the harness loaded it; the map assert still runs"
        _R["load"] = info
        say("LOAD skipped (do_load=false); the map assert will decide whether that was right")
        return True

    disk = os.path.join(MAP_DISK, "%s.umap" % _MAP)
    if not os.path.exists(disk):
        info["error"] = "%s does not exist" % disk
        _R["load"] = info
        warn("LOAD_FAILED %s does not exist -- the run will continue and the map assert "
             "will decide whether the level under it is the one that was asked for" % disk)
        return False

    w = editor_world()
    if w is None:
        info["error"] = "no editor world to run a console command against"
        _R["load"] = info
        warn("LOAD_FAILED no editor world")
        return False

    cmd = 'MAP LOAD FILE="%s" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4' % (
        disk.replace("\\", "/"))
    info["command"] = cmd
    say("issuing: %s" % cmd)
    try:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    except Exception as exc:
        info["error"] = "execute_console_command raised %s: %s" % (type(exc).__name__, exc)
        _R["load"] = info
        warn("LOAD_FAILED %s" % info["error"])
        return False

    want = "UEDPIE_0_%s" % _MAP
    deadline = time.time() + 240.0
    seen = []
    ready = False
    while time.time() < deadline:
        time.sleep(1.0)
        try:
            ww = editor_world()
            n = str(ww.get_name()) if ww else "<none>"
        except Exception:
            n = "<raise>"
        if not seen or seen[-1] != n:
            seen.append(n)
            say("editor world now: %s" % n)
        if n == _MAP or n.endswith(":" + _MAP) or want in n:
            # One extra settle: the world object exists a tick before all its actors are
            # loaded, and a census in that window under-reports (w5_load_level.py:107-110).
            time.sleep(3.0)
            ready = True
            break
    info["seen"] = seen
    info["loaded"] = ready
    _R["load"] = info
    if ready:
        say("LOADED %s (settled)" % _MAP)
    else:
        warn("LOAD_FAILED %s never became the world; last saw %s" % (_MAP, seen[-1:]))
    return ready


# ======================================================================================
# ACTORS
# ======================================================================================

def find_pawn(w):
    """Two accessors, both recorded if they disagree, because a disagreement IS the
    finding -- `GameplayStatics.get_player_character` is the same call the product makes
    (GrandpaNightGameMode.cpp:242)."""
    out = {"source": None, "name": None, "class": None}
    pawn = None
    try:
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        out["player_controller"] = str(pc.get_name()) if pc else None
        if pc is not None:
            try:
                pawn = pc.get_controlled_pawn()          # measured the only present member
                if pawn is not None:
                    out["source"] = "PlayerController.get_controlled_pawn"
            except Exception as exc:
                out["controlled_pawn_error"] = "%s: %s" % (type(exc).__name__, exc)
    except Exception as exc:
        out["player_controller_error"] = "%s: %s" % (type(exc).__name__, exc)
    other = None
    try:
        other = unreal.GameplayStatics.get_player_pawn(w, 0)
        if pawn is None and other is not None:
            pawn = other
            out["source"] = "GameplayStatics.get_player_pawn"
    except Exception as exc:
        out["get_player_pawn_error"] = "%s: %s" % (type(exc).__name__, exc)
    if pawn is not None and other is not None:
        out["two_accessors_agree"] = str(pawn.get_name()) == str(other.get_name())
    if pawn is not None:
        out["name"] = str(pawn.get_name())
        out["class"] = str(pawn.get_class().get_name())
        try:
            loc = pawn.get_actor_location()
            out["loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
            _R["counters"]["pawn_spawn"] = out["loc"]
        except Exception as exc:
            out["loc_error"] = "%s: %s" % (type(exc).__name__, exc)
    _R["pawn"] = out
    return pawn


def find_threat(w):
    """He WALKS, so his position is a measurement rather than an opinion. Matched on BOTH
    the class name and the actor name, because `find_actors(name=...)` over the MCP bridge
    filters on LABEL and not on actor name (AGENTS.md section 2.5) -- the most dangerous
    trap on that list, because it fails toward manufacturing work."""
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character)
    except Exception as exc:
        _R["errors"].append("threat census: %s: %s" % (type(exc).__name__, exc))
        return None
    info = {"character_count": len(actors),
            "classes": sorted(set(str(a.get_class().get_name()) for a in actors))}
    pick = None
    for a in actors:
        cn = str(a.get_class().get_name())
        an = str(a.get_name())
        if "Threat" in cn or "Threat" in an:
            pick = a
            info["matched_on"] = "class/name contains 'Threat'"
            break
    if pick is None:
        for a in actors:
            if str(a.get_class().get_name()) in ("BP_Threat_C", "BP_Threat"):
                pick = a
                info["matched_on"] = "class name whitelist"
                break
    if pick is None and len(actors) == 1:
        pick = actors[0]
        info["matched_on"] = "sole Character in the world -- a fallback, not a match"
        warn("threat not matched by name; using the sole Character. Recorded as a fallback "
             "so a reader can discount it.")
    if pick is not None:
        info["name"] = str(pick.get_name())
        info["class"] = str(pick.get_class().get_name())
        try:
            loc = pick.get_actor_location()
            info["loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
        except Exception as exc:
            info["loc_error"] = "%s: %s" % (type(exc).__name__, exc)
        try:
            outer = pick.get_outer()
            info["outer_world"] = str(outer.get_name()) if outer else None
            _R["map_channels"]["CH4_threat_outer_world"] = info["outer_world"]
        except Exception as exc:
            info["outer_error"] = "%s: %s" % (type(exc).__name__, exc)
    _R["threat"] = info
    return pick


def probe_pawn_api(pawn):
    """Which of the pawn's verbs this build actually exposes. Every one is
    UFUNCTION(BlueprintCallable) in source, which is a claim; this is the measurement."""
    verbs = _R["capabilities"].setdefault("pawn_verbs", {})
    wanted = [
        "set_sprint_held", "set_flashlight", "set_listening", "set_peeking",
        "crouch", "uncrouch", "jump", "stop_jumping", "add_movement_input",
        "is_crouched", "is_flashlight_on", "is_peeking", "is_listening",
        "is_dead", "is_chase_sprint_active", "is_battery_exhausted",
        "get_flashlight_battery_seconds", "get_flashlight_battery_normalized",
        "get_battery_band", "get_gait_noise_loudness", "get_landing_noise_loudness",
        "get_footstep_noise_loudness", "get_sprint_noise_loudness_multiplier",
        "get_crouched_noise_multiplier", "get_footstep_interval_distance",
        "get_peek_max_duration", "get_sprint_stamina_pool_seconds",
        "get_stamina_normalized", "get_listen_stamina_drain_rate",
        "get_flashlight_range", "get_movement_component", "get_controller",
        "get_velocity", "get_actor_rotation",
    ]
    for name in wanted:
        verbs[name] = hasattr(pawn, name)
    missing = sorted(n for n, ok in verbs.items() if not ok)
    if missing:
        warn("pawn is missing %d expected bindings: %s" % (len(missing), ", ".join(missing)))
    for k in sorted(verbs):
        say("pawn.%s = %s" % (k, verbs[k]))


def find_audio_director(w):
    """`UGNAudioDirector` is a UGameInstanceSubsystem (GNAudioDirector.h:507), so it is NOT
    in the actor list. `GetPlayerFootstepCount()` (GNAudioDirector.h:607) is BlueprintPure
    and is the PRODUCT's own footstep count -- the best `player_steps` source available.
    Probed, never assumed; a miss degrades to the estimate and says so."""
    cls = getattr(unreal, "GNAudioDirector", None)
    if cls is None:
        _R["capabilities"]["audio_director"] = "class GNAudioDirector not exposed"
        return None
    try:
        gi = unreal.GameplayStatics.get_game_instance(w)
    except Exception as exc:
        _R["capabilities"]["audio_director"] = "get_game_instance raised %s" % type(exc).__name__
        return None
    if gi is None:
        _R["capabilities"]["audio_director"] = "no game instance"
        return None
    lib = getattr(unreal, "SubsystemBlueprintLibrary", None)
    fn = getattr(lib, "get_game_instance_subsystem", None) if lib else None
    if fn is None:
        _R["capabilities"]["audio_director"] = "SubsystemBlueprintLibrary route absent"
        return None
    try:
        sub = fn(gi, cls)
    except Exception as exc:
        _R["capabilities"]["audio_director"] = "route raised %s: %s" % (type(exc).__name__, exc)
        return None
    if sub is None:
        _R["capabilities"]["audio_director"] = "route returned None"
        return None
    try:
        n = sub.get_player_footstep_count()
        _R["capabilities"]["audio_director"] = "OK, get_player_footstep_count()=%d" % n
        _R["counters"]["player_steps_product"] = int(n)
        _R["counters"]["player_steps_source"] = "UGNAudioDirector::GetPlayerFootstepCount"
        return sub
    except Exception as exc:
        _R["capabilities"]["audio_director"] = (
            "subsystem found but get_player_footstep_count raised %s: %s"
            % (type(exc).__name__, exc))
        return None


# ======================================================================================
# THE VERB SCHEDULE. This is the deliverable's content, and the ORDER is the point
# (section 1). `mode` values, all dispatched in `apply_phase`:
#     walk crouch sprint listen jump still backaway beam_safe torchpeek beam_attack
# ======================================================================================

def build_schedule():
    """Returns a list of (start_s, end_s, mode, label), sorted by start.

    Times are seconds on THIS script's clock, which starts at the first tick after the PIE
    world appears -- NOT world time and NOT game-hour time. A schedule written in game hours
    would be a second conversion of the same fact, and the project's own rule forbids a
    number with two owners.

    THE BEAM HAS THREE MODES, and the naming is the safety property:

      "beam_safe"    light on ONLY while 1100 < d <= 2400 cm, with steering. The interlock
                     is the DEFAULT, so a run cannot end in a loss by accident.
      "torchpeek"    light on subject to the same distance interlock, then PEEK. A separate
                     mode because a peek REQUIRES the light (`SetPeeking` refuses on
                     reason=light-off, GNCharacter.cpp:1015-1020) and requires NO movement
                     (any move input ends it, HandleMove :820-823) -- so it cannot be a
                     modifier on a walking window.
      "beam_attack"  light on UNCONDITIONALLY, with steering. Only the attack arm uses it,
                     only from t >= 60, and it is spelled as its own mode rather than as
                     beam_mode flipping the interlock off globally -- so no other window in
                     the schedule can accidentally become lethal.

    Every window is justified against a constant in section 2, and the justification is in
    the label so the log line carries the reason and not just the verb."""
    s = []

    def add(a, b, mode, label):
        s.append((float(a), float(b), mode, label))

    attack_arm = (_BEAM_MODE == "attack")
    beam_enabled = (_BEAM_MODE != "off")

    # 0-5: settle. The floor datum is latched here, before anything pushes the pawn.
    add(0.0, 5.0, "still", "settle; latch the floor datum before any input")

    # STALK FIRST. 0.55 >= StalkHearingThreshold 0.30 (GNThreat.h:51), and the promotion
    # arm is `State == Wander && bLoudEnoughToStalk` (GNThreat.cpp:1798), so he must be in
    # WANDER when the first walk step lands. Nothing before this window can open Charge,
    # which is exactly the fix for the 2026-10-05 run.
    add(5.0, 17.0, "walk",
        "WALK 0.55>=0.30 -> STALK. FIRST, and nothing before it opens Charge")

    # The crouch negative control. 0.2475 < 0.30, so this window must NOT promote him out
    # of Wander. Asserting that it does not is the point: it proves the gate is a real
    # comparison and not decoration (GNVerbDriver.h:536-539 makes the same argument).
    add(17.0, 26.0, "crouch",
        "CROUCH 0.2475<0.30 -> heard, NOT promoted. The negative control")

    add(26.0, 31.0, "still", "uncrouch, stand, let Stalk's 14 s (GNThreat.cpp:2166) lapse")

    # CHARGE from a jump. Landing 0.9 >= ChargeHearingThreshold 0.75 (GNThreat.h:67) with
    # NO movement input. From Stalk this is the `:1790` arm.
    add(31.0, 31.6, "jump", "JUMP landing 0.9>=0.75 -> CHARGE (no movement needed)")

    add(31.6, 34.0, "still",
        "let the landing noise propagate; Charge's 12 s (GNThreat.cpp:2189) runs")

    if beam_enabled:
        # BEAM WINDOW 1 -- Retreat. Needs the torch ON, the pawn aiming at him
        # (dot > 0.925, GNThreat.h:114), distance above FlashlightLethalRange 900
        # (GNThreat.h:106) and below the player's FlashlightRange 2400
        # (GNCharacter.h:596), held for FlashlightScareTime 1.2 s (GNThreat.h:127).
        # None of this is reachable by AGNVerbDriver, which never turns the pawn
        # (GNVerbDriver.cpp:1044-1046).
        add(34.0, 37.0, "beam_safe",
            "BEAM 1: torch on, stand, aim. 1100<d<=2400 for 1.2s -> RETREAT")

        # The peek, inside the lit window. If the interlock withholds the light the peek
        # is refused and the refusal is what the receipt records -- an honest outcome,
        # not a failure to paper over.
        add(37.0, 39.5, "torchpeek",
            "PEEK 2.0s of PeekMaxDuration 2.5 (GNCharacter.h:813); light is on, no movement")

        add(39.5, 52.0, "beam_safe", "BEAM 1 continued")
    else:
        add(34.0, 52.0, "still",
            "beam_mode=off: no torch in this window. THE PEEK IS ABSENT ON PURPOSE -- "
            "SetPeeking refuses on reason=light-off (GNCharacter.cpp:1015), so a peek "
            "here would be a guaranteed refusal, and a refusal standing in for a pass is "
            "worse than a missing verb")

    # CHASE_1 [60, 80] -- the sprint gate. `bChaseGateOpen` is ANDed into bWantsSprint
    # (GNCharacter.cpp:529), so SetSprintHeld outside the window yields 0.55, not 1.65.
    # 1.65 >= 0.75 -> CHARGE, plus the stamina evidence no other window gives.
    add(58.0, 78.0, "sprint",
        "CHASE_1 sprint 1.65>=0.75 -> CHARGE; window [60,80] from the GameMode rules")
    add(58.0, 78.0, "walk", "CHASE_1 walk alongside the sprint")

    add(78.0, 88.0, "walk", "post-chase walk; Charge times out back to Wander")

    # A SECOND walk window, placed AFTER the Charge that the sprint opened has timed out.
    # This is the redundancy: if the first Stalk window was missed for any reason -- he
    # was not in Wander, he was in Retreat, the walk was out of earshot -- this is a second
    # independent Wander->Stalk opportunity.
    add(90.0, 104.0, "walk", "SECOND STALK WINDOW: walk 0.55>=0.30 from Wander again")

    # LISTEN. It must come after every lit window, twice over: SetListening kills the torch
    # (GNCharacter.cpp:955-958) and ends any peek (:967-970), and it anchors the body
    # (StopMovementImmediately, :973-976).
    add(120.0, 124.0, "listen", "LISTEN 4s; drains stamina and forces the torch off")

    add(130.0, 176.0, "walk", "long walk; keeps the 0.55 noise train running")

    # CHASE_2 [180, 206]. This one expects STALK, not Charge
    # (GrandpaNightGameMode.cpp:156) -- `expectedState` is a LOGGED FIELD, not a command,
    # and the sprint verb here will open Charge anyway. Recorded so nobody reads the
    # mismatch as a defect.
    add(180.0, 204.0, "sprint",
        "CHASE_2 sprint. The beat's expectedState=Stalk (GameMode.cpp:156) is a LOGGED "
        "field, not a command; the verb still opens Charge")
    add(180.0, 204.0, "walk", "CHASE_2 walk alongside the sprint")

    add(204.0, 232.0, "walk", "post-chase walk")

    if beam_enabled:
        # BEAM WINDOW 2, longer, to give Retreat a second chance after the second Stalk.
        add(236.0, 258.0, "beam_safe", "BEAM 2: second Retreat opportunity")

    add(262.0, 272.0, "crouch", "CROUCH again; the negative control, second time")

    add(276.0, 348.0, "walk", "long walk to the end of the night")

    # THE TERMINAL WINDOW, and it is only armed in beam_mode="attack". Attack is terminal
    # (SetState(Attack) runs the player's death path inside the same call,
    # GNThreat.cpp:1547-1575) and the night resolves a LOSS, so it must be the LAST thing
    # this schedule attempts -- otherwise everything after it is void. It starts at 60, not
    # at 34, so the two chases and both Stalk windows still get their evidence before the
    # night is allowed to end; `phase_at` returns the FIRST row that contains t, and the
    # rows are sorted by start, so this row governs everything from 60 onward.
    if attack_arm:
        add(60.0, 358.0, "beam_attack",
            "ATTACK ARM: beam presented with no withdrawal, from t=60. Expect a LOSS, not "
            "a win. It starts at 60 so CHASE_1 and the first Stalk window still land first")
    else:
        add(348.0, 358.0, "still", "stand still through dawn; do not start anything terminal")

    s.sort(key=lambda row: row[0])
    return s


SCHEDULE = build_schedule()


def phase_at(t):
    for a, b, mode, label in SCHEDULE:
        if a <= t < b:
            return mode, label, a
    return "still", "past the end of the schedule", None


# ======================================================================================
# CONTAINMENT. Pure Z arithmetic against a FROZEN datum (the arm-agnostic half), plus a
# travel cap, plus steering TOWARD the threat. No trace: `line_trace_single` is measured
# broken in the park (AGENTS.md section 2.5), so a guard built on it is not a guard.
# ======================================================================================

def enforce_containment(pawn, t, pushing):
    c = _R["counters"]
    try:
        loc = pawn.get_actor_location()
    except Exception as exc:
        _R["errors"].append("containment loc: %s: %s" % (type(exc).__name__, exc))
        return None
    z = float(loc.z)
    if c["min_pawn_z"] is None or z < c["min_pawn_z"]:
        c["min_pawn_z"] = z

    if _S["floor_z"] is None:
        # After a trip the datum is retired for the rest of the run, NOT re-armed. Latching
        # it again is the single easiest way to turn this harness into a green lie: the
        # pawn would re-baseline wherever it had fallen to and every later containment
        # check would pass against a datum the pawn itself chose.
        if _S["floor_z_retired_after_trip"]:
            pass
        elif _S["floor_z_armed_at"] is None:
            _S["floor_z_armed_at"] = t
        elif t - _S["floor_z_armed_at"] >= DATUM_ARM_DELAY_S:
            _S["floor_z"] = z
            say("floor datum latched floor_z=%.1f at t=%.2f (margin %.0f cm, cap %.0f cm) "
                "-- pure Z arithmetic, no trace, so it holds in a world with no geometry"
                % (z, t, FLOOR_MARGIN_CM, TRAVEL_CAP_CM))

    if _S["prev_loc"] is not None:
        d = (loc - _S["prev_loc"]).length()
        if d > c["max_travel_cm"]:
            c["max_travel_cm"] = round(d, 1)

    if _S["floor_z"] is not None and z < _S["floor_z"] - FLOOR_MARGIN_CM:
        c["floor_guard_trips"] += 1
        # Reported ONCE per trip with the full transform, and movement stops. Continuing to
        # shove input after a trip manufactures contaminated evidence and buries the one
        # line that matters (the reasoning AGNVerbDriver's own guard uses,
        # GNVerbDriver.h:246-252).
        #
        # The datum is deliberately NOT re-latched here. A datum that follows the pawn
        # cannot catch the pawn -- that is the exact defect the frozen datum exists to
        # prevent (GNVerbDriver.h:626-632) -- and re-arming here would let a pawn that fell
        # 4.3 km re-baseline itself at the bottom of the fall and report a clean night.
        # Instead the datum is DROPPED, which is the honest state: no datum means no
        # containment claim for the rest of the run, and NEG-1 has already failed.
        warn("FLOOR_GUARD TRIP #%d phase=%s pawn_z=%.1f datum=%.1f depth=%.1fcm "
             "loc=(%.1f,%.1f,%.1f) -- movement suppressed from here, datum DROPPED (not "
             "re-latched: a datum that follows the pawn cannot catch the pawn, "
             "GNVerbDriver.h:626-632). This run's movement and perception evidence is VOID"
             % (c["floor_guard_trips"], _S["phase_label"], z, _S["floor_z"],
                _S["floor_z"] - z, loc.x, loc.y, loc.z))
        _S["floor_z"] = None
        _S["floor_z_armed_at"] = None
        _S["floor_z_retired_after_trip"] = True
        return None
    if c["max_travel_cm"] > TRAVEL_CAP_CM and pushing:
        c["floor_guard_trips"] += 1
        warn("TRAVEL CAP %d cm exceeded (%.1f) -- movement suppressed"
             % (TRAVEL_CAP_CM, c["max_travel_cm"]))
        return None
    return loc


# ======================================================================================
# THE TICK: steer, press verbs, count. This is the whole instrument.
# ======================================================================================

def apply_phase(pawn, threat, mode, t, dt):
    """Everything the script DOES, in one place. Each call is a public verb the player can
    also press -- `AddControllerYawInput` is literally the body of `HandleLook`
    (GNCharacter.cpp:837) and `AddMovementInput` the body of `HandleMove` (:831-832)."""
    c = _R["counters"]
    pc = pawn.get_controller() if hasattr(pawn, "get_controller") else None
    ploc = pawn.get_actor_location()
    tloc = threat.get_actor_location() if threat is not None else None
    dist = (ploc - tloc).length() if tloc is not None else None

    # `dt` is accepted for signature symmetry with `sample` and is deliberately unused:
    # nothing in here reads a clock, because every hold is edge-triggered and re-asserted
    # per tick. Same argument `ReapplyActiveHolds` makes about its own unused
    # `AtScriptSeconds` (GNVerbDriver.cpp:1092-1094).
    _ = dt

    # ---- MOVEMENT. StopMovementImmediately() every tick we are not pushing, because the
    # input vector is consumed and cleared each frame (Pawn.h:499/:530) and a coasting pawn
    # never crosses the 120 cm footstep gate.
    pushing = mode in ("walk", "sprint", "backaway")
    if not pushing and hasattr(pawn, "get_movement_component"):
        try:
            pawn.get_movement_component().stop_movement_immediately()
        except Exception:
            pass

    if mode == "walk" and pushing:
        # Forward along the pawn's own facing, so the harness and the product share one
        # notion of "forward" and the log can be read against MaxWalkSpeed.
        try:
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0)
        except Exception as exc:
            _R["errors"].append("add_movement_input: %s: %s" % (type(exc).__name__, exc))

    if mode == "backaway" and pushing and tloc is not None:
        away = (ploc - tloc)
        away.z = 0.0
        if away.length() < 1.0:
            away = unreal.Vector(1.0, 0.0, 0.0)
        else:
            away = away.get_safe_normal()
        try:
            pawn.add_movement_input(away, 1.0)
        except Exception as exc:
            _R["errors"].append("backaway add_movement_input: %s" % type(exc).__name__)

    if mode == "crouch" and pushing:
        try:
            pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0)
        except Exception:
            pass

    # ---- VERBS. `set_*` on the pawn; each is UFUNCTION(BlueprintCallable).
    #   walk/crouch/sprint/listen are the plain verbs.
    #   beam_safe  torch, subject to the DISTANCE interlock.
    #   beam_attack torch, unconditional. A separate mode rather than a global flag, so
    #                that no other window in the schedule can become lethal by accident.
    #   torchpeek  torch (interlocked) AND a peek. Separate because a peek needs the light
    #                (GNCharacter.cpp:1015) and forbids movement (:820-823), so it cannot
    #                ride on a walking window.
    want = {
        "crouch": False, "sprint": False, "torch": False, "unconditional_torch": False,
        "peek": False, "listen": False,
    }
    if mode == "crouch":
        want["crouch"] = True
    if mode == "sprint":
        want["sprint"] = True
    if mode == "listen":
        want["listen"] = True
    if mode in ("beam_safe", "torchpeek"):
        want["torch"] = True
    if mode == "beam_attack":
        want["torch"] = True
        want["unconditional_torch"] = True
    if mode == "torchpeek":
        want["peek"] = True

    def edge(key, fn, arg):
        if _S[key] == arg:
            return
        try:
            fn(arg)
        except Exception as exc:
            _R["errors"].append("%s(%s): %s: %s" % (key, arg, type(exc).__name__, exc))
            return
        _S[key] = arg

    # Crouch: a latched posture, so one call is enough -- but the READBACK is sampled
    # every tick below, because `Crouch()` can be refused by
    # `UCharacterMovementComponent::CanEverCrouch` and a grounded movement mode, and a
    # refused crouch is invisible in a call log.
    if want["crouch"] != bool(_S["last_crouch"]):
        try:
            if want["crouch"]:
                pawn.crouch()
            else:
                pawn.uncrouch()
            _S["last_crouch"] = want["crouch"]
        except Exception as exc:
            _R["errors"].append("crouch toggle: %s: %s" % (type(exc).__name__, exc))

    # Sprint: re-asserted EVERY tick, which is exactly what holding LeftShift does --
    # `SetSprintHeld` only records that the key is down (GNCharacter.h:495) and
    # `ApplySprintGait` arbitrates it per frame (GNCharacter.cpp:537). A one-shot call
    # would achieve nothing at all outside the window.
    try:
        pawn.set_sprint_held(bool(want["sprint"]))
        _S["last_sprint_held"] = bool(want["sprint"])
    except Exception as exc:
        if "set_sprint_held" not in _S.get("sprint_err", ""):
            _S["sprint_err"] = "%s: %s" % (type(exc).__name__, exc)
            _R["errors"].append("set_sprint_held: %s" % _S["sprint_err"])

    # Torch. THE BEAM SAFETY INTERLOCK, and it is the reason this script can present the
    # beam at all without ending the night by accident:
    #   mode "beam_safe" / "torchpeek" -> light only while 1100 < d <= 2400 cm
    #   mode "beam_attack"             -> light unconditionally (the attack arm only)
    #   mode "off" (no window at all)  -> never
    # The interlock is a PER-WINDOW property, not a global one, and that is deliberate: a
    # global flag means arming the attack arm silently makes every other window in the
    # schedule lethal too.
    presenting = False
    if want["torch"] and threat is not None and dist is not None:
        if want["unconditional_torch"]:
            presenting = True
        elif dist > BEAM_SAFE_MIN_CM and dist <= PLAYER_FLASHLIGHT_RANGE_CM:
            presenting = True
        else:
            # Withheld. The BACKAWAY interlock follows, so a withheld beam becomes movement
            # away from him rather than standing in the dark beside a Charge. The withholding
            # is also COUNTED, because "the light was never on because he was too close" and
            # "the light was never on because the script never asked" are otherwise the
            # same receipt.
            c["beam_withheld_lethal_ticks"] += 1
            _S["backaway_until"] = t + BACKAWAY_S
    elif want["torch"]:
        # Wanted the beam but could not evaluate the interlock (no threat actor, or no
        # distance). Treated as WITHHELD, never as "on": an interlock that cannot be
        # evaluated is not a pass, and defaulting it permissive is how a control arm turns
        # into the lethal one.
        c["beam_withheld_lethal_ticks"] += 1
    if presenting:
        c["beam_presented_ticks"] += 1
        c["beam_distance_min"] = (dist if c["beam_distance_min"] is None
                                  else min(c["beam_distance_min"], dist))
        c["beam_distance_max"] = (dist if c["beam_distance_max"] is None
                                  else max(c["beam_distance_max"], dist))
        edge("last_flash", pawn.set_flashlight, True)
        # ---- THE STEER. Closed loop on the pawn's LIVE forward vector, so the aim is a
        # turn and not a snap, and it converges instead of oscillating. This is the whole
        # reason this script exists: AGNVerbDriver deliberately never steers
        # (GNVerbDriver.cpp:1044-1046), so nothing on disk has ever put Grandpa in the beam.
        if pc is not None and tloc is not None:
            try:
                to = tloc - ploc
                to.z = 0.0
                want_yaw = math.degrees(math.atan2(to.y, to.x))
                have = float(pawn.get_actor_rotation().yaw)
                delta = ((want_yaw - have + 180.0) % 360.0) - 180.0
                delta = max(-YAW_MAX_DEG_PER_TICK, min(YAW_MAX_DEG_PER_TICK, delta))
                pc.add_controller_yaw_input(delta)
                # The cone test the product runs, evaluated HERE so the receipt can say
                # whether the beam was actually in the cone rather than assuming it.
                fwd = pawn.get_actor_forward_vector()
                full = (tloc - ploc)
                try:
                    n = full.get_safe_normal()
                    dot = fwd.x * n.x + fwd.y * n.y + fwd.z * n.z
                    if dot > BEAM_DOT:
                        c["beam_in_cone_ticks"] += 1
                except Exception:
                    pass
            except Exception as exc:
                _R["errors"].append("steer: %s: %s" % (type(exc).__name__, exc))
    else:
        edge("last_flash", pawn.set_flashlight, False)

    # Peek. MUST NOT coexist with movement: `HandleMove` ends a peek on ANY move input
    # (GNCharacter.cpp:820-823), so a harness that peeked while walking would be measuring
    # something no player can do. Gated on `pushing` rather than on the mode string, so the
    # rule holds even if a future window combines two modes.
    if want["peek"] and not pushing:
        if _S["last_peek"] is not True:
            try:
                pawn.set_peeking(True)
                _S["last_peek"] = True
                c["peek_on_edges"] += 1
            except Exception as exc:
                _R["errors"].append("set_peeking(True): %s: %s" % (type(exc).__name__, exc))
    elif _S["last_peek"] is True:
        try:
            pawn.set_peeking(False)
            _S["last_peek"] = False
        except Exception as exc:
            _R["errors"].append("set_peeking(False): %s: %s" % (type(exc).__name__, exc))

    # Listen. It kills the torch (GNCharacter.cpp:955) and stops movement (:975), so it is
    # scheduled alone and this is the reason the torch edge above is re-evaluated every tick.
    if want["listen"]:
        if _S["last_listen"] is not True:
            try:
                pawn.set_listening(True)
                _S["last_listen"] = True
                c["listen_on_edges"] += 1
            except Exception as exc:
                _R["errors"].append("set_listening(True): %s: %s" % (type(exc).__name__, exc))
    elif _S["last_listen"] is True:
        try:
            pawn.set_listening(False)
            _S["last_listen"] = False
        except Exception as exc:
            _R["errors"].append("set_listening(False): %s: %s" % (type(exc).__name__, exc))

    # Jump, with a cooldown longer than the measured apex time. Apex is
    # JumpZVelocity^2 / (2*980) = 480^2/1960 = 117.6 cm (GNCharacter.cpp:151), and
    # LandingNoiseLoudness 0.9 is emitted from `Landed()` (GNCharacter.cpp:803) --
    # a jump is the only Charge verb that needs NO movement input at all.
    if mode == "jump":
        if _S["jump_at"] is None or t - _S["jump_at"] > 2.0:
            try:
                pawn.jump()
                _S["jump_at"] = t
                c["jump_attempts"] += 1
            except Exception as exc:
                _R["errors"].append("jump: %s: %s" % (type(exc).__name__, exc))
    try:
        if _S["jump_at"] is not None and t - _S["jump_at"] < 0.6:
            pawn.stop_jumping()
    except Exception:
        pass

    return dist


def sample(pawn, threat, t, dist):
    """Count. Every readback is the pawn's OWN predicate, never an assumption about what
    the call did (the convention `FGNVerbDriverBeatResult::bStateReadBack` states)."""
    c = _R["counters"]
    c["tick_frames_total"] += 1

    # ---- the threat's state
    state = None
    if threat is not None:
        try:
            state = str(threat.get_threat_state()).split(".")[-1]
            c["threat_object_reads"] += 1
        except Exception as exc:
            if "threat state read" not in _S.get("ts_err", ""):
                _S["ts_err"] = "%s: %s" % (type(exc).__name__, exc)
                _R["errors"].append("get_threat_state: %s" % _S["ts_err"])
    if state in c["state_ticks"]:
        c["state_ticks"][state] += 1
        if c["state_first_t"][state] is None:
            c["state_first_t"][state] = round(t, 2)
        c["state_last_t"][state] = round(t, 2)
        if _S["last_state"] != state:
            c["state_transitions"] += 1
            say("t=%7.2f  threat state -> %-8s (sampled; the log count is independent)"
                % (t, state))
            _S["last_state"] = state

    # ---- velocity, and the 40 cm/s gate in front of the only footstep emitter
    speed = 0.0
    try:
        speed = float(pawn.get_velocity().length())
    except Exception:
        pass
    if speed > c["peak_speed_cm_s"]:
        c["peak_speed_cm_s"] = round(speed, 1)
    _S["speed_sum"] += speed
    _S["speed_n"] += 1
    if speed > VELOCITY_GATE_CM_S:
        c["player_ticks_over_40cmps"] += 1

    # ---- gait classification and the loudness this gait WOULD emit
    crouched = peeking = listening = flash = sprint_active = dead = False
    try:
        crouched = bool(pawn.is_crouched())
    except Exception:
        pass
    try:
        peeking = bool(pawn.is_peeking())
    except Exception:
        pass
    try:
        listening = bool(pawn.is_listening())
    except Exception:
        pass
    try:
        flash = bool(pawn.is_flashlight_on())
    except Exception:
        pass
    try:
        sprint_active = bool(pawn.is_chase_sprint_active())
    except Exception:
        pass
    try:
        dead = bool(pawn.is_dead())
    except Exception:
        pass
    if dead:
        c["pawn_death_observed"] = True

    if sprint_active:
        gait = "sprint"
    elif crouched:
        gait = "crouch"
    elif speed > VELOCITY_GATE_CM_S:
        gait = "walk"
    else:
        gait = "idle"
    try:
        mv = pawn.get_movement_component()
        if mv is not None and str(mv.get_movement_mode()).endswith("MOVE_Falling"):
            gait = "airborne"
    except Exception:
        pass
    c["gait_ticks"][gait] = c["gait_ticks"].get(gait, 0) + 1
    if gait == "airborne":
        c["jump_airborne_ticks"] += 1
    if crouched:
        c["crouch_ticks"] += 1
    if sprint_active:
        c["sprint_active_ticks"] += 1

    # The loudness the PAWN would emit for this gait, read off the pawn's own getter so
    # retuning GNCharacter moves this number too. NOT the threat's LastNoiseLoudness: that
    # is a plain member with no UPROPERTY (GNThreat.h:375) and is unreachable from Python,
    # which is stated here so nobody reads this as "he heard 1.65".
    loud = None
    try:
        loud = float(pawn.get_gait_noise_loudness(sprint_active, crouched))
    except Exception as exc:
        if "get_gait_noise_loudness" not in _S.get("lg_err", ""):
            _S["lg_err"] = "%s: %s" % (type(exc).__name__, exc)
            _R["errors"].append("get_gait_noise_loudness: %s" % _S["lg_err"])
    c["loudness_gait_now"] = None if loud is None else round(loud, 4)
    if loud is not None:
        if c["loudness_gait_min"] is None or loud < c["loudness_gait_min"]:
            c["loudness_gait_min"] = round(loud, 4)
        if c["loudness_gait_max"] is None or loud > c["loudness_gait_max"]:
            c["loudness_gait_max"] = round(loud, 4)
        prev = _S["last_loudness"]
        if prev is not None:
            if (prev < STALK_THRESHOLD) != (loud < STALK_THRESHOLD):
                c["loudness_threshold_crossings"]["stalk"] += 1
            if (prev < CHARGE_THRESHOLD) != (loud < CHARGE_THRESHOLD):
                c["loudness_threshold_crossings"]["charge"] += 1
        _S["last_loudness"] = loud

    # ---- footstep estimate, gated on BOTH of the product's conditions
    prod = poll_footstep_count()
    if prod is not None:
        # The PRODUCT's own count wins when it is available: it is the audio director's
        # footstep bus (GNAudioDirector.h:607), incremented by the shipping caller. It is
        # a monotonic total, so a DECREASE across ticks is itself the finding.
        prev = _R["counters"]["player_steps_product"]
        if prev is not None and prod < prev:
            _R["errors"].append(
                "GetPlayerFootstepCount went BACKWARDS: %d -> %d. A monotone counter that "
                "decreases means the subsystem handle is stale or the world was reloaded, "
                "so the product count for this run is not trustworthy."
                % (prev, prod))
        _R["counters"]["player_steps_product"] = prod
        _R["counters"]["player_steps_source"] = "UGNAudioDirector::GetPlayerFootstepCount"
    if speed > VELOCITY_GATE_CM_S:
        try:
            loc = pawn.get_actor_location()
        except Exception:
            loc = None
        if loc is not None:
            if _S["last_step_est_at"] is None:
                _S["last_step_est_at"] = loc
            elif (loc - _S["last_step_est_at"]).length() >= FOOTSTEP_INTERVAL_CM:
                _S["last_step_est_at"] = loc
                c["player_steps_estimate"] += 1

    # ---- battery
    bat = None
    try:
        bat = float(pawn.get_flashlight_battery_seconds())
    except Exception:
        pass
    if bat is not None:
        if c["battery_start"] is None:
            c["battery_start"] = round(bat, 2)
        c["battery_end"] = round(bat, 2)
        c["battery_min"] = (bat if c["battery_min"] is None else min(c["battery_min"], bat))
        c["battery_max"] = (bat if c["battery_max"] is None else max(c["battery_max"], bat))
    try:
        band = str(pawn.get_battery_band()).split(".")[-1]
        if band not in c["battery_band_seen"]:
            c["battery_band_seen"].append(band)
    except Exception:
        pass
    try:
        st = float(pawn.get_stamina_normalized())
        c["stamina_min"] = (st if c["stamina_min"] is None else min(c["stamina_min"], st))
    except Exception:
        pass

    # ---- flashlight / peek / listen edges
    if flash:
        c["flashlight_on_ticks"] += 1
        if _S["last_flash"] is not True:
            c["flashlight_on_edges"] += 1
    else:
        c["flashlight_off_ticks"] += 1
        if _S["last_flash"] is False:
            c["flashlight_off_edges"] += 1
    if peeking:
        c["peek_ticks"] += 1
    if listening:
        c["listen_ticks"] += 1

    # ---- distances, and the threat's own navmesh health
    if dist is not None:
        c["threat_distance_min"] = (round(dist, 1) if c["threat_distance_min"] is None
                                    else min(c["threat_distance_min"], dist))
        c["threat_distance_max"] = (round(dist, 1) if c["threat_distance_max"] is None
                                    else max(c["threat_distance_max"], dist))
    if threat is not None:
        try:
            ok = threat.get_editor_property("nav_agent_props") is not None
            if ok:
                c["threat_nav_on_mesh_ticks"] += 1
        except Exception:
            pass

    # ---- the camera trap (section 8). This script spawns NO camera; if one is ever the
    # view target, record its FOV and flag the unauthed 90.0 default.
    try:
        pc = unreal.GameplayStatics.get_player_controller(_WORLD[0], 0)
        if pc is not None:
            vt = pc.get_view_target()
            if vt is not None and str(vt.get_class().get_name()) == "CineCameraActor":
                _R["camera"]["cine_view_target_ticks"] += 1
                try:
                    comp = vt.get_cine_camera_component()
                    fov = float(comp.get_editor_property("field_of_view"))
                    if fov not in _R["camera"]["cine_fov_seen"]:
                        _R["camera"]["cine_fov_seen"].append(fov)
                    if abs(fov - 90.0) < 0.01:
                        _R["camera"]["camera_fov_is_unauthored_default"] = True
                except Exception as exc:
                    _R["errors"].append("cine fov read: %s" % type(exc).__name__)
    except Exception:
        pass

    return gait


# The PIE world and the audio director, held in one-element lists because a module-level
# rebind in the tick would not be visible to `sample()`. `_AUD` is POLLED every sample,
# not read once at setup: `GetPlayerFootstepCount` is a running total, so a single read at
# t=0 would report 0 and read as "no footsteps", which is the exact shape of a silent skip.
_WORLD = [None]
_AUD = [None]
_P = {"pawn": None, "threat": None}


def poll_footstep_count():
    sub = _AUD[0]
    if sub is None:
        return None
    try:
        return int(sub.get_player_footstep_count())
    except Exception:
        return None


def record_phase(t, mode, label):
    if _S["phase_label"] == label:
        return
    _S["phase_label"] = label
    _R["phases"].append({"t": round(t, 2), "mode": mode, "label": label})
    say("t=%7.2f  PHASE %-9s %s" % (t, mode, label))


# ======================================================================================
# VERDICT. A boolean built on a dead instrument is indistinguishable from a measured
# negative, so every failing control makes the verdict the STRING "UNDETERMINED".
# ======================================================================================

def build_verdict():
    c = _R["counters"]
    lg = _R["log_scrape"]

    agree = count_map_channels()

    bat_delta = None
    if c["battery_start"] is not None and c["battery_end"] is not None:
        bat_delta = round(c["battery_end"] - c["battery_start"], 3)

    controls = {
        "POS-1_sampler_ran": {
            "value": c["tick_frames_total"], "must_be": "> 0",
            "why": "without it every other counter is a measured zero"},
        "POS-2_velocity_gate_passed": {
            "value": c["player_ticks_over_40cmps"], "must_be": "> 0",
            "why": "GNCharacter.cpp:355 is the gate in front of the ONLY emitter that "
                   "produces Stalk; a run where it never passes has not tested the ladder"},
        "POS-3_engine_log_readable": {
            "value": lg.get("readable"), "must_be": "not a failure",
            "why": "the LogPlayLevel map channel and the independent state count both "
                   "come from this file; if it is unreadable those are VOID"},
        "POS-4_charge_threshold_crossed": {
            "value": c["loudness_threshold_crossings"]["charge"], "must_be": "> 0",
            "why": "if the schedule never pushed loudness across 0.75, Charge was never "
                   "on the table and a zero Charge counter means nothing"},
        "POS-5_battery_moved": {
            "value": bat_delta, "must_be": "abs 0",
            "why": "a frozen fixture would not drain; this separates a ticking world from "
                   "a stalled one"},
        "POS-6_threat_readable": {
            "value": c["threat_object_reads"], "must_be": "> 0",
            "why": "get_threat_state() returned a real enum, so the state counter reads "
                   "the engine rather than a default"},
        "POS-7_map_channels_agree": {
            "value": agree, "must_be": ">= 3",
            "why": "three of CH1..CH4 independently said %s" % _MAP},
    }
    negatives = {
        "NEG-1_floor_guard_trips": {
            "value": c["floor_guard_trips"], "must_be": "== 0",
            "why": "a trip means the pawn left the containment envelope and this run's "
                   "movement and perception evidence is VOID"},
        "NEG-2_travel_under_cap": {
            "value": c["max_travel_cm"], "must_be": "<= %.0f" % TRAVEL_CAP_CM,
            "why": "the measured runaway in this project was 427516 cm (4.3 km)"},
    }
    _R["positive_controls"] = controls
    _R["negative_controls"] = negatives

    failed = []
    if not c["tick_frames_total"] > 0:
        failed.append("POS-1")
    if not c["player_ticks_over_40cmps"] > 0:
        failed.append("POS-2")
    if str(lg.get("readable")) not in ("True",):
        failed.append("POS-3")
    if not c["loudness_threshold_crossings"]["charge"] > 0:
        failed.append("POS-4")
    if bat_delta is None or abs(bat_delta) < 0.001:
        failed.append("POS-5")
    if not c["threat_object_reads"] > 0:
        failed.append("POS-6")
    if agree < 3:
        failed.append("POS-7")
    if not c["floor_guard_trips"] == 0:
        failed.append("NEG-1")
    if c["max_travel_cm"] > TRAVEL_CAP_CM:
        failed.append("NEG-2")

    observed = {s: (c["state_ticks"][s] > 0) for s in STATES}
    logged = {s: (lg.get("threat_state", {}).get(s, 0) > 0) for s in STATES}

    verdict = {
        "arm": _ARM,
        "beam_mode": _BEAM_MODE,
        "map": _MAP,
        "controls_failed": failed,
        "instrument_trustworthy": len(failed) == 0,
        "states_observed_sampled": observed,
        "states_observed_from_engine_log": logged,
        "states_both_agree": {s: (observed[s] == logged[s]) for s in STATES},
        "loudness_crossings": c["loudness_threshold_crossings"],
        "counts": {
            "tick_frames_total": c["tick_frames_total"],
            "state_ticks": c["state_ticks"],
            "state_source_log_count": lg.get("threat_state"),
            "player_steps_product": c["player_steps_product"],
            "player_steps_estimate": c["player_steps_estimate"],
            "player_steps_source": c["player_steps_source"],
            "gait_ticks": c["gait_ticks"],
            "battery_delta_s": bat_delta,
            "battery_bands_seen": c["battery_band_seen"],
            "flashlight_on_edges": c["flashlight_on_edges"],
            "flashlight_off_edges": c["flashlight_off_edges"],
            "peek_ticks": c["peek_ticks"],
            "listen_ticks": c["listen_ticks"],
            "beam_presented_ticks": c["beam_presented_ticks"],
            "beam_in_cone_ticks": c["beam_in_cone_ticks"],
            "beam_withheld_lethal_ticks": c["beam_withheld_lethal_ticks"],
            "floor_guard_trips": c["floor_guard_trips"],
            "max_travel_cm": c["max_travel_cm"],
            "min_pawn_z": c["min_pawn_z"],
        },
        "sprint_reachable_fraction": SPRINT_REACHABLE_FRACTION,
        "errors": len(_R["errors"]),
        "error_sample": _R["errors"][:12],
        "sample_period_s_measured": _R["counters"]["sample_period_s_measured"],
    }

    if len(failed) > 0:
        verdict["VERDICT"] = (
            "UNDETERMINED -- control(s) %s failed. Every state counter below is a "
            "measured zero on an instrument that is not trustworthy, and a boolean here "
            "would be indistinguishable from a real negative." % ", ".join(failed))
        warn(verdict["VERDICT"])
    else:
        missing = [s for s in STATES if not observed[s]]
        verdict["VERDICT"] = (
            "MEASURED with all 7 positive and 2 negative controls satisfied. "
            "States never observed: %s. "
            "For beam_mode=retreat_only an unobserved Attack is the EXPECTED result; for "
            "beam_mode=attack an unobserved Retreat is expected and a Win is not."
            % (", ".join(missing) if missing else "none"))
        say(verdict["VERDICT"])

    # The cross-check that makes the two counters mean something.
    disagree = [s for s in STATES if not verdict["states_both_agree"][s]]
    if disagree:
        verdict["counter_disagreement"] = disagree
        warn("the sampled tick counter and the engine's own log DISAGREE about %s. That "
             "is a finding, not noise: either the sampler missed frames or the log line "
             "and the reflection read disagree. Do not pick one; investigate." % disagree)

    _R["verdict"] = verdict
    return verdict


# ======================================================================================
# FINISH
# ======================================================================================

def _do_quit():
    try:
        unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(False)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:
        say("quit_editor failed: %s: %s" % (type(exc).__name__, exc))


def finish(reason):
    """IDEMPOTENT, and it has to be: a non-idempotent finish rewrites the receipt
    dozens of times and a harness that kills the process mid-write leaves a truncated
    JSON, which is not a receipt (w7_camcut_pie.py:474-487)."""
    if _S["finished"]:
        return
    _S["finished"] = True
    say("FINISH (once): %s" % reason)

    try:
        if _S["tick_handle"] is not None:
            try:
                # The HANDLE, not the function.
                unreal.unregister_slate_post_tick_callback(_S["tick_handle"])
            except Exception as exc:
                say("unregister failed (%s: %s) -- the callback stays armed and will keep "
                    "returning here" % (type(exc).__name__, exc))
    except Exception:
        pass

    _R["log_scrape"] = scrape_log_counts()
    say("log scrape readable=%s threat_state=%s gait=%s anim_play=%s terminal=%s"
        % (_R["log_scrape"].get("readable"),
           json.dumps(_R["log_scrape"].get("threat_state"), default=str),
           json.dumps(_R["log_scrape"].get("chase_noise_gait"), default=str),
           _R["log_scrape"].get("anim_play"),
           json.dumps(_R["log_scrape"].get("night_terminal"), default=str)))

    # Map verdict, before the state verdict, because a wrong map voids everything.
    # CH2 is RE-SCRAPED here rather than reusing the reading taken at the first PIE tick:
    # `LogPlayLevel` is written as the PIE world is created, so a reading taken one tick
    # later can miss it, and a channel that read VOID for the whole night because of a
    # race would be an artefact dressed as a map mismatch.
    _R["map_channels"]["CH2_logplaylevel_at_finish"] = scrape_logplaylevel()
    _R["map_channels"]["channels_agreeing"] = count_map_channels()
    _R["map_channels"]["load_receipt"] = _R["load"]

    # Sample period, from the measured elapsed clock over the measured tick count.
    c = _R["counters"]
    if _S["t0"] is not None and _S["run_t"] is not None and c["tick_frames_total"] > 1:
        span = _S["run_t"]
        c["sample_period_s_measured"] = round(span / c["tick_frames_total"], 5)
        for s in STATES:
            c["state_seconds"][s] = round(c["state_ticks"][s]
                                          * c["sample_period_s_measured"], 3)

    # The cutscene root trap (section 8).
    ep = _R["cutscene"]
    if _R.get("_endpoint"):
        try:
            name = str(_R["_endpoint"].get_editor_property("active_cutscene_name"))
            ep["active_cutscene_name"] = name
        except Exception as exc:
            ep["active_cutscene_name_error"] = "%s: %s" % (type(exc).__name__, exc)
    ep["cutscene_root_ok"] = (CUTSCENE_ROOT_OK in str(ep.get("active_cutscene_name") or "")
                              or not ep.get("active_cutscene_name"))
    ep["expected_root"] = CUTSCENE_ROOT_OK
    ep["forbidden_substring"] = CUTSCENE_ROOT_BAD
    ep["root_violation"] = CUTSCENE_ROOT_BAD in str(
        ep.get("active_cutscene_name") or "") or CUTSCENE_ROOT_BAD in str(
        ep.get("package_path") or "")

    build_verdict()
    dump()
    say("COUNTERS %s" % json.dumps({
        "tick_frames_total": c["tick_frames_total"],
        "state_ticks": c["state_ticks"],
        "state_source_log_count": _R["log_scrape"].get("threat_state"),
        "player_steps_product": c["player_steps_product"],
        "player_steps_estimate": c["player_steps_estimate"],
        "battery_delta_s": (None if c["battery_start"] is None or c["battery_end"] is None
                            else round(c["battery_end"] - c["battery_start"], 2)),
        "flashlight_on_edges": c["flashlight_on_edges"],
        "floor_guard_trips": c["floor_guard_trips"],
        "max_travel_cm": c["max_travel_cm"],
    }, default=str))
    if _CFG.get("quit_editor_at_end", False):
        _do_quit()
    else:
        say("leaving the editor up (quit_editor_at_end=false) -- the harness kills it")


# ======================================================================================
# THE TICK
# ======================================================================================

def on_tick(_delta):
    if _S["finished"]:
        return
    try:
        now = time.time()
        if _S["t0"] is None:
            _S["t0"] = now
            return

        w = game_world()
        if w is None:
            if now - _S["t0"] > float(_CFG["wait_pie_s"]):
                _R["errors"].append("no PIE world after %.0fs" % float(_CFG["wait_pie_s"]))
                finish("no PIE world")
            return

        if _S["stage"] == "waiting-for-pie":
            _WORLD[0] = w
            assert_map_pie(w)
            _R["log_scrape"] = scrape_logplaylevel()
            say("map CH2 = %r" % _R["map_channels"].get("CH2_logplaylevel"))

            # The front end must come down or the night clock cannot advance. Harmless if
            # the -ExecCmds autoplay already armed it: the product logs
            # "autoplay already armed, ignoring the repeat".
            try:
                unreal.SystemLibrary.execute_console_command(w, "gn.night.autoplay")
                _R["pie"]["autoplay_issued"] = True
                say("gn.night.autoplay issued at t=%.2f" % (now - _S["t0"]))
            except Exception as exc:
                _R["pie"]["autoplay_issued"] = "EXC %s: %s" % (type(exc).__name__, exc)

            pawn = find_pawn(w)
            if pawn is None:
                _R["errors"].append("no player pawn -- SIMULATE has no local player, and a "
                                     "night with no pawn proves nothing "
                                     "(AGENTS.md section 4, L_ParkNight pawn row)")
                finish("no player pawn")
                return
            probe_pawn_api(pawn)
            _AUD[0] = find_audio_director(w)
            _P["pawn"] = pawn
            threat = find_threat(w)
            if threat is None:
                _R["errors"].append("no threat actor found; every state counter would be 0 "
                                     "and would mean nothing")
                finish("no threat actor")
                return
            _P["threat"] = threat

            # Cutscene endpoint: recorded so the Cutscenes-vs-Sequences root is checked.
            try:
                for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
                    if str(a.get_class().get_name()) == "GNCutsceneEndpoint":
                        _R["_endpoint"] = a
                        break
            except Exception as exc:
                _R["cutscene"]["endpoint_scan"] = "%s: %s" % (type(exc).__name__, exc)

            # Quarantine: two writers on one pawn is the hazard GNVerbDriver.cpp:1480-1482
            # names, and its symptom is interleaved beats with no way to tell who pressed
            # what. Detected, disabled and RECORDED -- never silently.
            try:
                for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
                    if "VerbDriver" in str(a.get_class().get_name()):
                        q = {"found": str(a.get_name())}
                        if _CFG.get("quarantine_existing_verbdriver", True):
                            try:
                                a.set_actor_tick_enabled(False)
                                q["tick_disabled"] = True
                            except Exception as exc:
                                q["tick_disabled"] = "EXC %s: %s" % (type(exc).__name__, exc)
                        else:
                            q["tick_disabled"] = False
                            warn("a GNVerbDriver is in the world and quarantine is OFF. Two "
                                 "writers on one pawn; this run's verb evidence is "
                                 "contaminated by construction.")
                        _R["quarantine"] = q
                        _S["driver_quarantined"] = q
                        say("verbdriver quarantine: %s" % json.dumps(q, default=str))
                        break
            except Exception as exc:
                _R["quarantine"] = "scan raised %s: %s" % (type(exc).__name__, exc)

            _R["pie"]["pawn"] = _R["pawn"]
            _R["pie"]["threat"] = _R["threat"]
            _R["run"]["schedule"] = [
                {"start_s": a, "end_s": b, "mode": m, "label": l} for a, b, m, l in SCHEDULE]
            _S["stage"] = "running"
            _S["run_t"] = 0.0
            _S["last_log_scrape"] = now
            _R["pie"]["first_pie_tick_t"] = 0.0
            say("=== armed. map=%s arm=%s beam_mode=%s phases=%d ==="
                % (_MAP, _ARM, _BEAM_MODE, len(SCHEDULE)))
            return

        # ---- RUNNING
        t = _S["run_t"]
        dt = float(_delta) if _delta else 0.0
        t += dt if dt > 0.0 else 0.016

        pawn = find_pawn_quiet(w)
        threat = find_threat_quiet(w)
        if pawn is None or threat is None:
            _R["errors"].append("pawn or threat vanished at t=%.2f" % t)
            finish("pawn or threat vanished")
            return

        mode, label, _ = phase_at(t)

        # The backaway interlock, so a withheld beam becomes movement away from him rather
        # than standing in the dark next to a Charge. Applied BEFORE the phase is
        # recorded, so a line reading PHASE backaway is never followed by a verb the
        # schedule did not ask for.
        if _S["backaway_until"] is not None and t < _S["backaway_until"]:
            mode = "backaway"
            label = "BACKAWAY interlock: the beam was withheld as lethal; " + label
        record_phase(t, mode, label)

        loc = enforce_containment(pawn, t, mode in ("walk", "sprint", "backaway"))
        if loc is None:
            mode = "still"
            label = "CONTAINMENT TRIP: all movement suppressed; " + label
            record_phase(t, mode, label)
            loc = pawn.get_actor_location()
        _S["prev_loc"] = loc

        dist = apply_phase(pawn, threat, mode, t, dt)
        sample(pawn, threat, t, dist)
        _S["run_t"] = t

        # A periodic line so a tail of the log distinguishes a live run from a stalled
        # one -- and the log is the ONLY thing a reader has while the run is in flight.
        if t - _S["last_counter_log"] >= COUNTER_LOG_EVERY_S:
            _S["last_counter_log"] = t
            c = _R["counters"]
            say("t=%7.1f  state_ticks=%s steps=%s bat=%.1f flash_on=%d beam=%d/%d "
                "guard=%d travel=%.0f"
                % (t, json.dumps(c["state_ticks"]),
                   c["player_steps_product"] if c["player_steps_product"] is not None
                   else c["player_steps_estimate"],
                   c["battery_end"] if c["battery_end"] is not None else -1.0,
                   c["flashlight_on_edges"], c["beam_in_cone_ticks"],
                   c["beam_presented_ticks"], c["floor_guard_trips"],
                   c["max_travel_cm"]))

        # Re-scrape the engine log every 30 s: a mid-run count is what catches a sampler
        # that has silently stopped, and the terminal night line is the thing this whole
        # lane exists to obtain.
        if now - _S.get("last_log_scrape", 0) >= 30.0:
            _S["last_log_scrape"] = now
            _R["log_scrape"] = scrape_log_counts()

        # Terminal conditions. Attack is checked first and deliberately so: it ends the
        # night, and continuing to count a run whose pawn is dead manufactures evidence.
        try:
            dead = bool(pawn.is_dead())
        except Exception:
            dead = False
        if dead:
            _R["run"]["terminal_reason"] = "pawn died at t=%.2f" % t
            say("the pawn died at t=%.2f -- end of night" % t)
            finish("pawn died (Attack or fall)")
            return

        if t >= float(_CFG["night_s"]):
            _R["run"]["terminal_reason"] = "clock reached %.0fs" % float(_CFG["night_s"])
            finish("clock")
            return

    except Exception as exc:
        _R["errors"].append("tick: %s: %s" % (type(exc).__name__, exc))
        say("TICK ERROR %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())
        finish("tick error")


def find_pawn_quiet(w):
    """Per-tick re-resolution, because the pawn can be REPLACED mid-night (a respawn, a
    seamless travel, a level's own BeginPlay) and a stale handle would keep counting ticks
    for an actor that no longer exists -- which reads exactly like a live run."""
    try:
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        p = pc.get_controlled_pawn() if pc is not None else None
        if p is None:
            p = unreal.GameplayStatics.get_player_pawn(w, 0)
        if p is not None:
            if _P["pawn"] is not None and str(_P["pawn"].get_name()) != str(p.get_name()):
                warn("the player pawn was REPLACED during the night: %s -> %s. The "
                     "counters before this point describe a different pawn."
                     % (_P["pawn"].get_name(), p.get_name()))
            _P["pawn"] = p
        return p
    except Exception as exc:
        _R["errors"].append("find_pawn_quiet: %s: %s" % (type(exc).__name__, exc))
        return _P["pawn"]


def find_threat_quiet(w):
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character)
        for a in actors:
            if "Threat" in str(a.get_class().get_name()) or "Threat" in str(a.get_name()):
                if _P["threat"] is not None and str(_P["threat"].get_name()) != str(a.get_name()):
                    warn("the threat actor was REPLACED mid-night: %s -> %s"
                         % (_P["threat"].get_name(), a.get_name()))
                _P["threat"] = a
                return a
        for a in actors:
            if str(a.get_class().get_name()) in ("BP_Threat_C", "BP_Threat"):
                _P["threat"] = a
                return a
        return _P["threat"]
    except Exception as exc:
        _R["errors"].append("find_threat_quiet: %s: %s" % (type(exc).__name__, exc))
        return _P["threat"]


# ======================================================================================
# BOOT
# ======================================================================================

def run():
    say("=== %s pie_moving_player_night  map=%s arm=%s beam_mode=%s ==="
        % (TAG, _MAP, _ARM, _BEAM_MODE))
    say("schedule phases: %d" % len(SCHEDULE))
    for a, b, m, l in SCHEDULE:
        say("  %6.1f-%6.1f %-9s %s" % (a, b, m, l))
    say("sprint reachable: %.1f s of %.0f s = %.2f %% (CHASE_1 %s + CHASE_2 %s)"
        % (SPRINT_REACHABLE_S, NIGHT_SECONDS, SPRINT_REACHABLE_FRACTION * 100.0,
           list(CHASE_1), list(CHASE_2)))

    probe_capabilities()
    assert_map_pre_pie()

    # The editor quits the moment a -ExecutePythonScript script returns
    # (EditorPythonExecuter.cpp:71-78). MEASURED twice in this repo: two prior runs died at
    # ~30 s with `LogExit: Exiting.` and produced zero samples. So hold it open, and release
    # it explicitly in finish().
    try:
        unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(True)
        _R["run"]["keep_alive_set"] = True
        say("keep_python_script_alive(True) set -- without this the editor quits when this "
            "script returns and no night can be sampled")
    except Exception as exc:
        _R["run"]["keep_alive_set"] = "EXC %s: %s" % (type(exc).__name__, exc)
        warn("could NOT set keep-alive; the editor will quit when this script returns")

    # LOAD ONCE, HERE, BEFORE PIE. Never inside the tick: swapping worlds in a slate
    # post-tick callback is what produced EditorServer.cpp:1951 "World Memory Leaks" and
    # killed the run meant to verify the fix (AGENTS.md section 3 trap 7).
    load_level_once()

    _S["tick_handle"] = unreal.register_slate_post_tick_callback(on_tick)
    say("slate post-tick handle = %s -- armed, waiting for the harness to start PIE"
        % _S["tick_handle"])
    _R["run"]["armed"] = True


try:
    run()
except Exception as exc:
    _R["errors"].append("run: %s: %s" % (type(exc).__name__, exc))
    say("RUN ERROR %s: %s" % (type(exc).__name__, exc))
    say(traceback.format_exc())
    finish("run error")