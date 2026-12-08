// Night with Grandpa - a timed script of player verbs, applied to the real pawn.
//
// ===========================================================================
// WHY THIS CLASS EXISTS
// ===========================================================================
//
// Outcome #5 (proven `listen` / `peek` / flashlight-battery) has never been
// closed, and the reason is not that the verbs are broken. It is that an
// unattended PIE run cannot make a sound:
//
//   * `AGNCharacter::Tick` only emits a footstep when
//     `!bDead && Move->IsMovingOnGround() && GetVelocity().Size() > 40.0f`
//     (GNCharacter.cpp:515) AND at least `FootstepIntervalDistance` = 120 cm
//     apart (:517-518). An unattended pawn has velocity 0.0, so
//     `EmitFootstepNoise()` - the ONLY caller of the footstep `ReportNoiseEvent`
//     at :2276 - is never reached.
//   * every promotion in `AGNThreat::OnPerceptionUpdated` (GNThreat.cpp:1862) is
//     gated on `Stimulus.Strength`: Stalk at `>= StalkHearingThreshold` 0.30
//     (GNThreat.h:50, gate :1891), Charge at `>= ChargeHearingThreshold` 0.75
//     (GNThreat.h:66, gate :1889-1890).
//   * so a night with a motionless player emits ZERO noise and the antagonist
//     has nothing to hear. "Never observed" and "does not work" look identical
//     from the outside.
//
// The fix is not a config change and not a threshold change. It is a seam that
// presses the verbs, so a night with no human at the keyboard produces the same
// log lines a human would.
//
// ===========================================================================
// WHAT THIS CLASS IS NOT, AND WHY THAT MATTERS MORE
// ===========================================================================
//
// It FORGES NOTHING. Every beat calls a public `AGNCharacter` verb, and every
// noise in this game is emitted by `AGNCharacter` itself:
//
//   footstep    GNCharacter.cpp:2276  `UAISense_Hearing::ReportNoiseEvent`
//   landing     GNCharacter.cpp:2279  via MakeNoiseForAI, called from :973
//   dying torch GNCharacter.cpp:2279  via MakeNoiseForAI, called from :2193
//
// There is no `ReportNoiseEvent` call anywhere in this file, and there must
// never be one. A driver that injected its own noise would make the escalation
// ladder testable and the game unwitnessable, which is the exact trade this
// project has already been burned by (`expectedState=%s` at
// GrandpaNightGameMode.cpp:2581 is a LOGGED FIELD, not a command).
//
// So what this class claims is bounded, and the bound is stated in the struct
// field names: a `FGNVerbDriverBeatResult` is evidence that THIS verb was
// called on THIS pawn at THIS script time, and that the loudness the verb is
// EXPECTED to emit - read off the pawn's own getter, never a literal here -
// crosses or does not cross the antagonist's own thresholds. Whether
// `UAISense_Hearing` then delivered it is the perception pipeline's business
// and only a PIE night with a live `BP_Threat` settles it. `bProductLogsNoise`
// on every record says which of the emitters MAY write a line of its own: only
// the footstep path has one at all, and it is additionally gated on a loudness
// change and a cooldown, so the flag is a permission and not a promise.
//
// ===========================================================================
// WHY AN AActor AND NOT A UObject
// ===========================================================================
//
// 1. `AActor::Tick` is the correct primitive here and a core ticker is not.
//    `gn.night.autoplay` has to use the CORE ticker because a PAUSED world
//    cannot tick its own tickers - that is the whole reason the command exists
//    (GNMenuSystem.cpp:2924-2928). This driver needs the opposite behaviour: it
//    must do NOTHING until the front end is dismissed. An actor's tick is
//    suppressed by the pause for free, so "did the driver act on a paused
//    world" stops being a question that can be got wrong.
// 2. `GetWorld()` is unambiguous. A UObject would re-derive the world on every
//    tick, which is precisely the PIE-vs-editor world trap (AGENTS.md §3 trap 7).
// 3. `TActorIterator<AGNVerbDriver>` can find a live one, so a test or a later
//    level lane can inspect a running driver instead of guessing.
// 4. It is spawned from C++, so NO `.uasset` is needed. That is the constraint
//    that decides it: this class was authored in a lane that may not open the
//    editor, and an actor that can only exist as a placed asset could not have
//    been written at all.
//
// `UCLASS()` is deliberately NOT `NotPlaceable`: a later lane SHOULD be able to
// drop one into a level and watch the log, and the flag would forbid that.
//
// ===========================================================================
// THE SCRIPT IS A TABLE
// ===========================================================================
//
// A night is `TArray<FGNVerbDriverBeat>`. One row is one verb, one start time,
// one duration. There is no code per beat and no per-beat special case, which is
// what makes "a night script" a data change rather than a recompile.
//
// DURATION IS THE ONLY THING THAT DISTINGUISHES THE TWO KINDS OF VERB:
//
//   DurationSeconds <= 0   INSTANT. Fires once at StartTimeSeconds. `Jump`,
//                          `ToggleFlashlight`, `Wait` - and a hold-channel verb
//                          left at the default 0 (`Walk`, `Crouch`, `Sprint`,
//                          `Peek`, `Listen`, `HoldFlashlight`, `Hide`,
//                          `HoldBreath`) is an instant
//                          too: its "on" side is applied once and NO channel is
//                          armed. A zero-duration hold row must never latch
//                          (RV10-F5: it used to arm the channel and could then
//                          never expire).
//   DurationSeconds >  0   HOLD. The "on" side is applied at StartTimeSeconds,
//                          re-asserted for the duration, and the "off" side
//                          once at the end.
//
// ... and "re-asserted" covers TWO mechanisms, which this paragraph used to
// conflate into "re-applied every tick" for all six verbs (RV10-F12):
//
//   RE-APPLIED EVERY TICK    `Walk`, `Sprint`. Their public setters are not
//                            state: the pending input vector is consumed and
//                            cleared each frame, and `SetSprintHeld` is
//                            arbitrated per frame.
//   LATCHED, NOT RE-ASSERTED `Crouch`, `Peek`, `Listen`, `HoldFlashlight`,
//                            `Hide`, `HoldBreath`.
//                            Plain state setters: one call persists until the
//                            off side changes it, so a per-frame re-write would
//                            be redundant - and for Peek/Listen, a second
//                            `Set*` call is a second refusal path.
//
// The Walk re-application is not an optimisation, it is the whole contract.
// `AddMovementInput` accumulates into a pending vector that
// `ConsumeMovementInputVector` clears each frame (Pawn.h:499 AddMovementInput /
// :530 ConsumeMovementInputVector), so a
// ONE-SHOT call accelerates the pawn once and then coasts - and a coasting pawn
// never crosses the 120 cm gate, never emits a footstep, and produces a night
// that looks like a broken driver rather than a broken game.
//
// ===========================================================================
// ORDERING IS A DESIGN CONSTRAINT, NOT A STYLE CHOICE
// ===========================================================================
//
// Two interactions in `AGNCharacter` make a naive script silently defeat
// itself. Both are measured, and the default script below is ordered around
// them:
//
//  1. `SetListening(true)` FORCES THE FLASHLIGHT OFF - GNCharacter.cpp:1503-1506,
//     `if (bActive && bFlashlightOn) { SetFlashlight(false); }` - and also ends
//     any peek (:1515-1518). So a script that lights the torch and then listens
//     has its torch switched off by the listen, and from that moment
//     `bSpending` (GNCharacter.cpp:2026) is false and the battery RECOVERS at
//     2.0 units/s. Listen is therefore placed AFTER the drain evidence is banked.
//  2. Peek is REFUSED while the light is off (`peek refused
//     reason=light-off`, GNCharacter.cpp:1578). So every peek beat must sit
//     inside a lit window or the receipt carries a refusal instead of a verb.
//
// ===========================================================================
// TWO ARITHMETIC CORRECTIONS TO Research/live_pie_night_plan_2026-10-04.md
// ===========================================================================
//
// Both were re-derived from source in the session that wrote this file, and
// both change what a receipt may be asserted to contain.
//
// (a) THE LOW BAND IS 384 SECONDS AWAY, NOT 96. The plan reads
//     `BatteryLowFraction 0.20` x `FlashlightBatteryCapacity 480` = 96 and
//     calls that "96 s of lit time". 96 is the CHARGE REMAINING at the band
//     edge, not the time taken to reach it: `GetBatteryBand()`
//     (GNCharacter.cpp:1954-1956) compares `FlashlightBatterySeconds / 480`
//     against 0.20, so the band opens when `FlashlightBatterySeconds < 96`, and
//     from full at `FlashlightBatteryDrainRate` 1.0/s
//     (GNCharacter.h:1077) that is `480 - 96` = **384 s**. A night is
//     `6 x RealSecondsPerGameHour` = `6 x 80` = 480 s
//     (GrandpaNightGameMode.h:516), so a torch lit from t=0 reaches the band at
//     t=384 and is Critical (< 24 units) from t=456 - `bFlickering` IS reachable
//     in the last 96 s of a standard night. But only by a torch held 384 s: no
//     shipped verb script holds one longer than 105 s (t=10..115), so the noise
//     below still never fires in a driven night, and the plan's "backup unblock"
//     - hold the torch for 96 s and get a 0.35 Stalk - STILL DOES NOT EXIST
//     (96 s of burn leaves 384 units, which is band `full`). Asserting it would
//     be asserting a phantom.
// (b) `SetListening` killing the torch (item 1) means the plan's own script -
//     torch at t=10, listen at t=30, then `battery band full -> low` at t=106 -
//     cannot produce that band line even setting (a) aside.
//
// The consequence for this driver is that `HoldFlashlight` is proven by the
// CHARGE VALUE falling, not by a band crossing, and the driver prints the
// predicted band time on every beat so the receipt says why the band line is
// absent rather than leaving a reader to guess.
//
// ===========================================================================
// ⛔ THE PAWN MUST NOT LEAVE THE WORLD - MEASURED 2026-10-04
// ===========================================================================
//
// Until this section existed, the driver shoved the pawn along its own forward
// vector with NO bound of any kind, and the pawn walked off the edge of the
// park and fell 4.3 km below the world for the remaining 280 s of a 360 s night.
// That contaminates THREE receipts at once - the two chase beats, the tower
// ladder CHASE_2 win, and every movement or perception claim derived from a
// night run - because all three were resolved against a player who was no
// longer in the game.
//
// THE EVIDENCE, from a command run in the session that wrote this section.
// Four samples of the player's own transform in one night, all from
// `_staging/pie_L_ParkNight_223254.log`, a 3 529-line file:
//
//   :3425  chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s
//          player=(-4090,4400,101)
//   :3455  chase end   beat=CHASE_1_YardSprint outcome=LosesHim elapsed=12.58s
//          player=(-8282,4400,-14142)
//   :3481  chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s
//          player=(-27251,4400,-427516)
//   :3490  chase end   beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.01s
//          player=(-27251,4400,-435547)
//
// THREE THINGS IN THOSE FOUR NUMBERS, AND THE THIRD IS THE MECHANISM:
//
//  1. Y IS CONSTANT AT 4400. Not approximately - exactly, across 15.9 m of X and
//     435 km of Z. A pawn driven by a navmesh, a `MoveTo`, or anything that
//     consults the world turns. This one drove in a straight line because the
//     driver fed it `GetActorForwardVector()`, which is pinned to the spawn yaw.
//  2. `-427516` cm is 4.3 km. That is not a fall onto the park's far side; it is
//     an unbounded descent with no landing, which is why `Landed()` never ran and
//     `FallDeathHeight` never fired - see item 3 of the trap list below.
//  3. X IS MONOTONIC DECREASING AND THE ARITHMETIC MATCHES `MaxWalkSpeed`. The
//     two pre-chase walk holds are 8 s crouched and 3 s upright, against
//     `MaxWalkSpeedCrouched` 110 (GNCharacter.cpp:73) and `WalkSpeed` 240
//     (GNCharacter.h:1154): 8*110 + 3*240 = **1600 cm**, and the log shows
//     -2500 -> -4090 = **1590 cm**. Then the 16 s sprint hold against
//     `SprintSpeed` 400 (GNCharacter.h:1166) plus a walk, with stamina cutting in
//     and out at :3446 and :3451, covers -4090 -> -8282 = **4192 cm** over
//     12.58 s = 333 cm/s average. Both agree to under 1%.
//     **The pawn was not teleported, not moved by a path, and not shoved off by
//     physics. It walked, at exactly the speed the movement component gives it,
//     in exactly the direction the driver told it to, until the ground ran out.**
//     So the mechanism is `AddMovementInput` with no containment - NOT a naive
//     `SetActorLocation`, NOT a `MoveTo` following an off-mesh path, and NOT a
//     target point outside the nav bounds. The driver contains none of those
//     three, and a reader hunting for them will find nothing.
//
// THE TRAP THAT MADE IT INVISIBLE FOR A WEEK: `FallDeathHeight` 150
// (GNCharacter.h:1690) is checked in `Landed()` (GNCharacter.cpp:955-965), which
// runs on LANDING. A pawn that leaves the world never lands, so the product's own
// fall-death safety net never fires, the pawn never dies, and the night resolves
// `OnNightSurvived` - logged once in this very file at `night survived` - with a
// player 4.3 km underground. **A survival receipt is not evidence that a player
// was present.** (The same trap retired the old park `OnNightSurvived` receipt;
// see AGENTS.md §4, `L_ParkNight` pawn.)
//
// The same signature is in two other runs on disk, so this is not one map:
//   `_staging/pie_L_ParkNight_195118.log:3436` `player=(-28282,4400,-445819)`
//   `_staging/pie_L_TowerNight_205717.log:3445` `player=(16388,554,-429330)`
// and the first one to be fixed is NOT evidence that the second is.
//
// ---------------------------------------------------------------------------
// THE TWO HALVES OF THE FIX, AND WHY THERE ARE TWO
// ---------------------------------------------------------------------------
//
// PREVENTION - `ProbeFloorAhead`. Before `ReapplyActiveHolds` adds movement
// input, look for a floor `FloorProbeAheadCm` ahead of the pawn and add the input
// only if there is one. The pawn decelerates at the rim and stops, instead of
// being launched off it. This is the ROOT, because it removes the unbounded push
// rather than repairing its consequence.
//
// INVARIANT - `EnforceFloorGuard`. Every advance and every beat re-checks the
// pawn's Z against a latched floor datum and, if the pawn is below it, logs the
// full transform plus the verb, zeroes the velocity and puts the pawn back. This
// is what makes the defect IMPOSSIBLE rather than unlikely, and it is
// deliberately NOT implemented as a trace: the floor probe is a heuristic that
// can be wrong at a navmesh seam or a doorway, and an invariant implemented as a
// heuristic is not an invariant. The guard is pure Z arithmetic against a datum
// latched from the pawn's own grounded position, so it holds in a world with no
// geometry at all - which is exactly the world a headless test fixture is, and
// exactly why it is the half a test can assert on.
//
// THE ONE DELIBERATE COMPROMISE, stated so a reviewer can reject it: the probe
// only takes effect once it has measured a floor UNDER THE PAWN at least once
// (`bFloorProbeArmed`). In a world containing no geometry the probe can never
// arm, and the driver then adds movement input exactly as it always did. That is
// not a silent pass - the guard, which is the half that makes the defect
// impossible, is armed unconditionally and is the part under test - but it IS a
// real limitation and it is logged (`floor probe never armed`) rather than left
// for a reader to infer from a missing line. The alternative, refusing to move
// on absence of evidence, is a driver that cannot run anywhere, including a real
// level before its first frame.
//
// WHY A TRIP SUPPRESSES MOVEMENT RATHER THAN ONLY REPOSITIONING: once the guard
// has had to rescue the pawn, the night's movement and perception evidence is
// already void - the pawn is no longer where a receipt says it is. Continuing to
// shove input after that manufactures more contaminated evidence and buries the
// one Error line that matters under thousands of repeats, so movement is
// suppressed, said so once, and the rest of the script runs.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"

#include "GNVerbDriver.generated.h"

class AGNCharacter;

/**
 * The verb vocabulary. Every row is one public `AGNCharacter` call; there is no
 * verb here that the player cannot also press.
 *
 * The pairs matter: `Walk`/`StopWalk`, `Crouch`/`UnCrouch`, `Sprint`/
 * `StopSprint`, `Peek`/`StopPeek`, `Listen`/`StopListen`,
 * `HoldFlashlight`/`ReleaseFlashlight`, `Hide`/`Unhide` and
 * `HoldBreath`/`ReleaseBreath` are the two sides of one channel, and a
 * channel has at most one hold running at a time. `OppositeOf` in the .cpp is
 * the only place that pairing is written down.
 *
 * `Hide` and `HoldBreath` are the two DEFEND verbs (`design_defend.md` §2-§3),
 * added so an unattended PIE night exercises cover and breath at all. They are
 * LATCHED setters like `Crouch` - with one ordering constraint a table must
 * respect: `HoldBreath` is REFUSED unless the pawn is already hiding
 * (`SetHoldingBreath`, `GNCharacter.cpp:2210-2214`), and a `Hide`-channel hold
 * expiring releases the hide, which also drops any breath hold. So a breath
 * beat must be strictly inside a hide hold's window, never touching either
 * edge.
 *
 * `Jump` and `ToggleFlashlight` are instants. `Wait` and `None` are legal no-ops
 * so a table can carry a spacer without a special case.
 *
 * The values are hand-rolled names in the log rather than
 * `StaticEnum<>::GetValueAsString`, for the reason the project already gives at
 * GNCharacter.cpp:24-25 and GNThreat.cpp:30-33: a fixed string per value is
 * what keeps `grep "\[GNLog\] verbdriver beat="` working across a UHT rename.
 */
UENUM(BlueprintType)
enum class EGNVerbDriverVerb : uint8
{
	None,
	Wait,

	/** `ACharacter::Jump()`. The Charge unblock: landing emits
	 *  `LandingNoiseLoudness` 0.9 (GNCharacter.cpp:973, field GNCharacter.h:1702), above the charge
	 *  threshold 0.75, with no movement input required. */
	Jump,

	/** `SetFlashlight(!bFlashlightOn)` - the F key's exact behaviour. */
	ToggleFlashlight,

	Walk,
	StopWalk,
	Crouch,
	UnCrouch,
	Sprint,
	StopSprint,
	Peek,
	StopPeek,
	Listen,
	StopListen,
	HoldFlashlight,
	ReleaseFlashlight,

	/** `SetHiding(true)` - enter cover. Refused with no volume in range, during
	 *  a chase gate, or while dead; the refusal is the pawn's own
	 *  (`GNCharacter.cpp:2057-2098`), and `ReadBackState` reports the outcome
	 *  rather than the request. */
	Hide,

	/** `SetHiding(false)`. A voluntary release is SILENT: the only breath noise
	 *  is the forced exhale's (`GNCharacter.cpp:2172-2175`). */
	Unhide,

	/** `SetHoldingBreath(true)` - spend the sprint pool to stop breathing.
	 *  REFUSED unless already hiding, and below `MinBreathToHoldSeconds` of pool
	 *  (`GNCharacter.cpp:2210-2223`). While held the pawn emits nothing; if the
	 *  pool empties inside the hold, the forced exhale fires at exactly
	 *  `AGNThreat::StalkHearingThreshold` and the beat's `state_readback` will
	 *  read 0 from that frame on. */
	HoldBreath,

	/** `SetHoldingBreath(false)`. Voluntary, silent, and the pool starts
	 *  recovering on the next tick unless the forced-exhale lock is running. */
	ReleaseBreath
};

/**
 * One scripted verb.
 *
 * Two kinds, told apart by DurationSeconds alone - see the header's DURATION
 * paragraph. A row with a duration is a HOLD: its state is re-asserted for the
 * window (re-applied every tick on Walk and Sprint, latched on the other four)
 * and released at the end. A row without one fires exactly once - including a
 * hold-channel verb, whose zero-duration row is an instant that arms no channel.
 */
USTRUCT(BlueprintType)
struct FGNVerbDriverBeat
{
	GENERATED_BODY()

	/** Which verb to press. `None` and `Wait` are legal and do nothing; they
	 *  exist so a table can carry a spacer without a special case. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|VerbDriver")
	EGNVerbDriverVerb Verb = EGNVerbDriverVerb::None;

	/** Seconds from the start of the driver's own clock. NOT world time and NOT
	 *  game-hour time: the driver counts from the first tick it is allowed to
	 *  run, which is the first tick after the front end is dismissed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|VerbDriver", meta = (Units = "s", ClampMin = "0.0"))
	float StartTimeSeconds = 0.0f;

	/** 0 = instant, fires once and arms nothing (a hold-channel verb included).
	 *  > 0 = hold: the on side is applied now, re-asserted for this long, and the
	 *  off side applied at the end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|VerbDriver", meta = (Units = "s", ClampMin = "0.0"))
	float DurationSeconds = 0.0f;

	/** Free-text tag echoed into the log line so a human reading a 30 000-line
	 *  receipt can tell which authored beat a row came from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|VerbDriver")
	FName Label;
};

/**
 * What actually happened to one beat.
 *
 * Every field is a MEASUREMENT read back off the engine or off the pawn after
 * the call, never an assumption about what the call did. `bStateReadBack` is
 * the pawn's own state predicate for that verb - `IsCrouched()`,
 * `IsListening()`, `IsPeeking()`, `IsFlashlightOn()`, `IsChaseSprintActive()`,
 * or the engine's jump-intent flag `bPressedJump` for a jump. (The jump reads
 * INTENT because the MOVE_Falling transition happens on the next movement
 * update, so a synchronous mode read could not observe it - RV10-F1.) If a verb
 * were refused by the product, this field says so and the receipt is honest
 * instead of quiet.
 *
 * `NoiseLoudness` is read off the PAWN's getter (`GetLandingNoiseLoudness`,
 * `GetGaitNoiseLoudness`), not written here, so retuning the ladder in
 * GNCharacter moves these numbers and any test asserting a threshold fails.
 * It is 0 for a verb that makes no noise; for Jump and Crouch it is the
 * loudness of the LATER event (the landing, the next crouched footstep), and
 * for Sprint it is the arbitrated figure the pawn would emit on this frame.
 * `bProductLogsNoise` is true only on the footstep path and means MAY - see
 * the header's FORGES NOTHING section.
 */
USTRUCT(BlueprintType)
struct FGNVerbDriverBeatResult
{
	GENERATED_BODY()

	/** Index into the VALIDATED, START-SORTED `Script`, not the input array.
	 *  `FGNVerbDriverRejection::BeatIndex` is an INPUT index, so the two
	 *  structures publish different numbering under one field name (RV10-F14):
	 *  for a table authored out of order, `verbdriver REFUSED beat=3` and
	 *  `verbdriver beat=3` can name different rows. Correlate by `Label` when
	 *  both appear in one receipt. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	int32 BeatIndex = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	EGNVerbDriverVerb Verb = EGNVerbDriverVerb::None;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	FName Label;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float StartTimeSeconds = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float DurationSeconds = 0.0f;

	/** Driver-clock time the onset was APPLIED at: the advance's target time,
	 *  i.e. the driver clock when BeginBeat ran. At the driver's own 60 Hz tick
	 *  that differs from StartTimeSeconds by at most one frame; a coarse caller
	 *  (a test stepping straight to 10.1 s) stamps every due onset with that
	 *  endpoint, so the difference can be the whole advance. The beat log prints
	 *  the authored start beside it as `authored=%.2f`, so a slip is visible
	 *  rather than inferred. RV10-F6: this used to be stamped with the
	 *  PRE-advance clock, which made a beat authored at t=10 log `t_script=0.00`. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AppliedAtScriptSeconds = 0.0f;

	/** `UWorld::GetTimeSeconds()` at the same moment, so a receipt can be lined
	 *  up against `[GNLog] night clock hour=` (GrandpaNightGameMode.cpp:3388). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AppliedAtWorldSeconds = 0.0f;

	/** True for a duration-bearing beat. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	bool bHoldVerb = false;

	/** The pawn's own state predicate for this verb, read AFTER the call. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	bool bStateReadBack = false;

	/** Re-applications folded in when the hold closed. 0 for an instant verb -
	 *  and also 0 for the LATCHED holds (`Crouch`, `Peek`, `Listen`,
	 *  `HoldFlashlight`, `Hide`, `HoldBreath`), which are not re-asserted. Only
	 *  the two re-applied channels (`Walk`, `Sprint`) accumulate here. A Walk hold that reads 1
	 *  across a multi-second window is the defect the DURATION paragraph
	 *  describes; for the latched verbs read `bStateReadBack` instead.
	 *  (RV10-F11: this field previously claimed "N for a hold that ran N ticks"
	 *  for all six verbs.) */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	int32 HoldTicks = 0;

	/** Loudness this verb is expected to emit, from the pawn's getter. 0 = the
	 *  verb is silent by design. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float NoiseLoudness = 0.0f;

	/** `AGNThreat::HearingRange` x NoiseLoudness - the radius at which
	 *  `UAISense_Hearing`'s range test admits it (GNThreat.h:80-85). The range
	 *  is the CDO's, not a live threat's, so a `BP_Threat` override of
	 *  `HearingRange` makes this number stale while the emitted loudness is still
	 *  right (RV10-F8; whether the shipped Blueprint overrides it is UNVERIFIED). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AudibleRadiusCm = 0.0f;

	/** Whether the PRODUCT MAY write a `[GNLog]` line for this noise - "may", not
	 *  "does". Only footsteps have a line at all, and even that one is gated on a
	 *  loudness change plus a 100 cm cooldown, so a beat's line can legitimately
	 *  never appear. Landing and the dying torch go through `MakeNoiseForAI`
	 *  (GNCharacter.cpp:2279-2282), which has no log statement at all - their only
	 *  observable is `[GNLog] threat state -> ...` (GNThreat.cpp:1610).
	 *  RV10-F8: the name is kept (it is part of the struct's Blueprint surface and
	 *  the `product_logs_noise=` log token), but read it as MAY. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	bool bProductLogsNoise = false;

	/** `GetFlashlightBatteryNormalized()` after the call, for the battery beats. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float BatteryNormalized = 1.0f;
};

/**
 * One beat the driver refused to run.
 *
 * Script validation happens in `SetScript`, before the night starts, so a row
 * that can never fire is reported once and loudly instead of being silently
 * skipped at some timestamp with nothing in the log. `RejectedBeats` is the
 * receipt for that: an empty script and a script whose every row was invalid
 * are different states and both are countable.
 */
USTRUCT(BlueprintType)
struct FGNVerbDriverRejection
{
	GENERATED_BODY()

	/** Index into the INPUT array passed to `SetScript`, BEFORE validation and
	 *  sorting (RV10-F14). `FGNVerbDriverBeatResult::BeatIndex` indexes the
	 *  sorted `Script` instead, so the two `beat=` numbers are different spaces.
	 *  The REFUSED line prints this one - the only index a rejected row has. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	int32 BeatIndex = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	EGNVerbDriverVerb Verb = EGNVerbDriverVerb::None;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float StartTimeSeconds = 0.0f;

	/** `past-night-end`, `negative-start`, or `negative-duration`. A
	 *  machine-readable token, per the project's refusal convention
	 *  (GNMenuSystem.cpp:12-16). `no-pawn` is NOT in this set (RV10-F11): a
	 *  missing pawn freezes the clock and emits its own warning, but it is a
	 *  runtime condition of an advance, not a verdict on a row. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	FName Reason;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	FString Detail;
};

/**
 * Applies a timed script of player verbs to the real pawn.
 *
 * Spawned from C++ by the `gn.night.verbdriver` console command; never placed
 * by necessity, placeable by choice. See the header for why it is an actor.
 */
UCLASS()
class GRANDPANIGHT_API AGNVerbDriver : public AActor
{
	GENERATED_BODY()

public:
	AGNVerbDriver();

	//~ Begin AActor
	virtual void Tick(float DeltaSeconds) override;
	//~ End AActor

	// ---------------------------------------------------------------------
	// Script.
	// ---------------------------------------------------------------------

	/**
	 * Validate and install a night script.
	 *
	 * Rows that can never fire - a start past the night's end, a negative time,
	 * a negative duration - go to `RejectedBeats` with a reason and are NOT
	 * installed. Everything else is sorted by start time, so a table may be
	 * authored in any order.
	 *
	 * RELEASE FIRST: any live hold is closed with its off side before the old
	 * table is replaced, so this is safe to call mid-run. Without that, the
	 * channel arrays held indexes into the array being replaced, and the next
	 * advance read `Script[Active]` with a stale index - a range-check trip or, in
	 * range, the wrong row's off side (RV10-F3/F7).
	 *
	 * Validation here rather than at fire time is the point: a bad row is a
	 * table-authoring error, it is knowable before the night begins, and
	 * reporting it once is worth more than skipping it silently 200 rows later.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void SetScript(const TArray<FGNVerbDriverBeat>& InScript);

	/**
	 * The validated, start-sorted rows. The rejected ones are not in here.
	 *
	 * ⛔ DELIBERATELY NOT A UFUNCTION. UHT does not accept a `const TArray&`
	 * RETURN type: the only two precedents in the whole engine,
	 * `AWorldSettings::GetHierarchicalLODSetup()`
	 * (WorldSettings.h:924, and it is additionally inside `#if WITH_EDITOR`) and
	 * `APlayerController::GetNetConditionGroups()` (PlayerController.h:1685), are
	 * both plain C++ with no UFUNCTION on them. A UFUNCTION here would be a UHT
	 * error at build time. This class is a harness seam consumed from C++, so
	 * there is nothing to lose.
	 */
	const TArray<FGNVerbDriverBeat>& GetScript() const { return Script; }

	/** Length of the night in seconds. Default 480, which is
	 *  `6 x RealSecondsPerGameHour` at the shipped 80 s (GrandpaNightGameMode.h:516).
	 *  A beat starting at or after this is rejected as `past-night-end`. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void SetNightDurationSeconds(float InSeconds) { NightDurationSeconds = InSeconds; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetNightDurationSeconds() const { return NightDurationSeconds; }

	/**
	 * The shipped default night: one jump, the torch, a crouch-walk, a walk, a
	 * peek, a chase-window sprint, and a listen placed LAST.
	 *
	 * Times are chosen against measured values, and two of them are load-bearing:
	 *
	 *   t=8   Jump. `LandingNoiseLoudness` 0.9 (GNCharacter.h:1702) >=
	 *         `ChargeHearingThreshold` 0.75 (GNThreat.h:66), so ONE jump opens
	 *         the Charge gate with no movement at all. Apex is
	 *         `JumpZVelocity^2 / (2*980)` = 480^2/1960 = 117.6 cm
	 *         (GNCharacter.cpp:156), far under `FallDeathHeight` 150
	 *         (GNCharacter.h:1690), so the pawn survives it.
	 *   t=10  Torch on, and it is released at t=115. Proves the drain by the
	 *         charge VALUE falling: 105 s at 1.0/s, so `[GNLog] flashlight off
	 *         battery=375.00/480.00` is the receipt. It does NOT reach the low
	 *         band: that needs 384 s of burn from full, and this hold is 105 s.
	 *   t=12  Crouch + walk. `GetGaitNoiseLoudness(false, true)` = 0.55*0.45 =
	 *         0.2475, which is BELOW the stalk threshold 0.30. Asserting that
	 *         it does NOT promote is the point: it proves the gate is a real
	 *         comparison and not decoration.
	 *   t=21  Walk. 0.55 >= 0.30, so this is the STALK evidence.
	 *   t=25  Peek, 25..27. Inside the lit window, so it is not refused at
	 *         GNCharacter.cpp:1578.
	 *   t=82  Sprint + walk, 82..98. Must sit inside CHASE_1, which the GameMode
	 *         opens at hour 1.0 = t 80 s at the shipped 80 s/hour for
	 *         `DurationSeconds` 20 (rule row at GrandpaNightGameMode.cpp:154-160;
	 *         the gate is opened in StartChaseBeat and closed in EndChaseBeat).
	 *         Outside that window `UpdateSprint` refuses and `SetSprintHeld`
	 *         achieves nothing. 1.65 >= 0.75, so this is the second CHARGE
	 *         evidence and the loudest verb in the game.
	 *   t=120 Listen, 120..124. LAST, because it forces the torch off
	 *         (:908-911) - see the header's ORDERING section. It also ends five
	 *         seconds after the torch hold closes, so the two never race.
	 *
	 * NOT A UFUNCTION. It is a static factory consumed from C++, and a static
	 * BlueprintPure on an actor class buys nothing here.
	 */
	static TArray<FGNVerbDriverBeat> MakeDefaultParkNightScript();

	// ---------------------------------------------------------------------
	// Driving.
	// ---------------------------------------------------------------------

	/** The pawn to drive. If unset the driver resolves one from the first
	 *  player controller, once, and logs which. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void SetTargetPawn(AGNCharacter* InPawn) { TargetPawn = InPawn; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	AGNCharacter* GetTargetPawn() const { return TargetPawn; }

	/**
	 * Run the script forward to an absolute driver-clock time.
	 *
	 * PUBLIC, and this is the same reason `AGNCharacter::UpdateFlashlightBattery`
	 * is public (GNCharacter.h:318-334, "public so the automation suite can
	 * drive it"): an actor's Tick needs a world tick, and a headless fixture has
	 * none, so without this seam every assertion about the script would be an
	 * assertion about a test's own re-implementation of it.
	 *
	 * Monotonic: a time at or before the current one does nothing.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void AdvanceScriptTo(float ScriptTimeSeconds, AGNCharacter* InPawn);

	/** Clear the clock, the results and the "finished" latch, keeping the script.
	 *  A second night in the same editor needs this; `gn.night.autoplay` is
	 *  one-shot per launch (GNMenuSystem.cpp:2922-2935) so a driver re-armed by hand
	 *  is the only way to get a second night, and it should start clean.
	 *
	 *  It also RELEASES any live hold with its off side (RV10-F3 - the documented
	 *  re-arm path used to abandon one latched), resets the per-run floor-guard
	 *  counter, and clears the rescue point even when `SetFloorZ` configured the
	 *  datum. The session defect counters are deliberately NOT cleared; see
	 *  `GetFloorGuardTripCount()`. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void ResetRun();

	// ---------------------------------------------------------------------
	// Receipts. Every one of these is what a test asserts against.
	// ---------------------------------------------------------------------

	// The three receipt getters below are plain C++ for the same UHT reason given
	// on GetScript(): a `const TArray&` return cannot carry a UFUNCTION.

	const TArray<FGNVerbDriverBeatResult>& GetBeatResults() const { return BeatResults; }

	const TArray<FGNVerbDriverRejection>& GetRejections() const { return Rejections; }

	/** Records written: one per row that fired, plus one per explicit `Stop*` row
	 *  that had no active hold to close. A `Stop*` row that DOES close an active
	 *  hold adds no record of its own - the hold it closed already has one - so
	 *  this is not "rows minus rejected" for a script containing explicit stops
	 *  (RV10-F11). */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetAppliedBeatCount() const { return BeatResults.Num(); }

	/** Total re-applications of the WALK channel (channel 0). The number that
	 *  catches a one-shot `AddMovementInput`: a walk hold that ran many seconds
	 *  and reports 1 never actually held. Sprint's re-applications are counted per
	 *  channel and never reach this total (RV10-F11).
	 *
	 *  ⛔ A run that tripped the floor guard reports a count SHORTER than its hold
	 *  windows, because a suppressed tick is not a re-application. That shortfall
	 *  is the honest receipt - do not "fix" it by counting suppressed ticks. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetMovementHoldTicks() const { return MovementHoldTicks; }

	// ---------------------------------------------------------------------
	// Containment. See the header's THE PAWN MUST NOT LEAVE THE WORLD section
	// for the measurement these four numbers are the receipt for.
	// ---------------------------------------------------------------------

	/**
	 * The floor datum: an ABSOLUTE Z, latched once and then FROZEN.
	 *
	 * Frozen is the safety property, and it was arrived at by being wrong first. An
	 * earlier version re-followed the pawn's Z on every grounded sample, and a pawn
	 * that is off the world but NOT in `MOVE_Falling` - because it was PLACED there
	 * by a bad spawn, a level script or a physics shove rather than having walked
	 * off an edge - dragged the datum down with it, so the guard measured the fall
	 * against itself and stayed silent. A datum that follows the pawn cannot catch
	 * the pawn. This one behaves like `AWorldSettings::KillZ`: measured once,
	 * compared forever.
	 *
	 * Read before the first advance it is 0.0f with `HasFloorDatum()` false, which
	 * is a real "not measured" and NOT a floor at z=0 - `L_HomeDawn` genuinely has
	 * one, which is why `HasFloorDatum()` exists at all.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetFloorZ() const { return FloorZ; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool HasFloorDatum() const { return bHaveFloorZ; }

	/**
	 * CONFIGURE the datum instead of letting it be latched.
	 *
	 * This is the "configured floor Z" the containment contract is written
	 * against, and it is what a level whose geometry drops more than
	 * `GetFloorMarginCm()` in one continuous stretch must call - the frozen datum
	 * will not follow it down. It also survives `ResetRun`, because an explicit
	 * configuration that a re-arm silently discarded would be a configuration
	 * that could be lost by pressing the wrong button.
	 *
	 * WHAT IT DOES NOT DO (RV10-F10, a known residual): it sets a datum, not a
	 * rescue point. `LastSafeLocation` is seeded by the first grounded, in-bounds
	 * sample, so a driver armed with a configured floor whose pawn is ALREADY
	 * below `FloorZ - FloorMarginCm` on the first advance trips before any sample
	 * and restores to `FVector::ZeroVector`. That is the bad-spawn case, and it
	 * is documented rather than fixed here: a setter with no pawn cannot know
	 * where "safe" is.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void SetFloorZ(float InFloorZ)
	{
		FloorZ = InFloorZ;
		bHaveFloorZ = true;
		bFloorZConfigured = true;
	}

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool IsFloorZConfigured() const { return bFloorZConfigured; }

	/** How far below `GetFloorZ()` the pawn may get before it is restored.
	 *
	 *  ⛔ 150.0f IS A DEPLOYED VALUE AND NOT A MIRROR OF `FallDeathHeight`, and the
	 *  distinction is the whole reason this paragraph exists.
	 *
	 *  The tempting claim is "the margin IS `FallDeathHeight`". It cannot be, and the
	 *  project's own rule forbids it - the one written on `GetBatteryChargeSeconds`
	 *  below: a number with two owners, one of them a comment, cannot fail when the
	 *  designer moves the real one. And the real one is UNREACHABLE from here:
	 *  `FallDeathHeight` is `private` in `AGNCharacter` (GNCharacter.h:1357 opens
	 *  `private`, :1690 declares the field) and there is NO public getter for it -
	 *  measured this session, zero `Fall` members in the whole `public` section. So
	 *  no test can read it and an equality assertion against it cannot be written at
	 *  all. (The same is true of `WalkSpeed` and `SprintSpeed`, which are
	 *  `protected` at :941 and :953 - citable, not callable.)
	 *
	 *  What is true, and is the actual rationale: `Landed()` calls
	 *  `TriggerDeath()` when a drop exceeds `FallDeathHeight` 150
	 *  (GNCharacter.cpp:955-965), so 150 cm is the depth past which the product
	 *  stops caring whether the night is still recoverable. The margin sits there
	 *  so containment fires no LATER than that. If a designer moves
	 *  `FallDeathHeight`, the guard keeps working and this rationale weakens - it
	 *  does not silently become wrong, because `floor_margin=` is printed on the
	 *  datum line AND on the polled FINISHED line, so the value actually in force is
	 *  on the record of every night that used it.
	 *
	 *  A level that needs a different tolerance does it the honest way: `SetFloorZ`
	 *  for a level whose floor genuinely sits elsewhere. There is deliberately NO
	 *  setter for the margin itself - nothing in the module or the suite moves it,
	 *  and a public setter with no caller is dead surface that reads as a supported
	 *  knob. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetFloorMarginCm() const { return FloorMarginCm; }

	/**
	 * Times the guard found the pawn below the floor and put it back. MUST be 0 in
	 * any receipt quoted as movement or perception evidence.
	 *
	 * A DEFECT COUNTER, NOT A RECEIPT, and `ResetRun` deliberately does not clear
	 * it: "did this ever happen" is the question a reader of a saved log asks
	 * across a whole editor session, and a counter that resets is a counter that
	 * can be made to read zero.
	 *
	 * ⛔ SO THIS IS A SESSION TOTAL, NOT A NIGHT VERDICT (RV10-F9). The terminal
	 * line prints the per-night number separately as
	 * `floor_guard_trips_this_run=`, and even that one is only the DRIVER's count:
	 * `AGNCharacter::UpdateFloorContainment` runs its own guard with its own
	 * policy and can rescue the pawn first, so a night that reads zero here must
	 * also be searched for `character PAWN_BELOW_FLOOR` before it is called
	 * containment-clean.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetFloorGuardTripCount() const { return FloorGuardTrips; }

	/** Times the ahead-probe refused to add movement input because there was no
	 *  floor in front of the pawn. The prevention half's own receipt. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetFloorProbeBlockCount() const { return FloorProbeBlocks; }

	/** True once a floor has been measured under the pawn. False in a world with
	 *  no geometry - see the compromise paragraph in the header. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool IsFloorProbeArmed() const { return bFloorProbeArmed; }

	/** True once a trip has switched the movement channel off for the rest of the
	 *  run. The flag a harness reads to decide the night's movement evidence is
	 *  void. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool IsMovementSuppressed() const { return bMovementSuppressed; }

	/** The last trip, verbatim, or an empty string if there has never been one.
	 *  Plain C++ for the reason given on `GetScript()`: nothing to gain from a
	 *  UFUNCTION on a getter a test and a harness both read from C++. */
	const FString& GetFloorGuardTripLine() const { return LastFloorGuardTrip; }

	/** Where the guard puts the pawn back to. Zero until the datum is latched. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	FVector GetLastSafePawnLocation() const { return LastSafeLocation; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool HasFinished() const { return bFinished; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetScriptTimeSeconds() const { return ScriptTimeSeconds; }

	/**
	 * Seconds of torch the pawn has left, or -1.0f when there is no pawn.
	 *
	 * ⛔ WHY THERE IS NO "SECONDS UNTIL THE LOW BAND" FUNCTION HERE, when the
	 * header of this file spends a paragraph on that number: because the two
	 * tunables it would need are `BatteryLowFraction` (GNCharacter.h:886) and
	 * `FlashlightBatteryDrainRate` (:864), and NEITHER has a public getter -
	 * the battery section's public surface is capacity, seconds, normalized,
	 * exhausted and band (`:293`, `:297`, `:247`, `:252`, `:257`).
	 *
	 * A function returning 384 would therefore have to hardcode 0.20 and 1.0,
	 * and that is exactly the failure this project documents at
	 * GNCharacter.cpp:2257-2263: one number, two owners, and the copy cannot fail
	 * when the designer moves the real one. So the driver
	 * REPORTS the charge it measures and leaves every band claim to the
	 * product's own `[GNLog] battery band ...` line (GNCharacter.cpp:2123), which
	 * reads the real tunable.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetBatteryChargeSeconds() const;

	/** The line the harness polls for. One per driver, and only after every
	 *  beat has either fired or been accounted for. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	FString GetFinishedLogLine() const;

private:
	/** Fire one row's "on" side and record the result. */
	void BeginBeat(int32 BeatIndex, float AtScriptSeconds);

	/** Append the receipt for one beat: the read-back state, the loudness read off
	 *  the pawn, and the one `[GNLog] verbdriver beat=` line. Separated from
	 *  `BeginBeat` because an explicit `Stop*` row with nothing running also
	 *  produces a record, and that path has no onset to hang it off. */
	void RecordBeat(int32 BeatIndex, float AtScriptSeconds, bool bHoldVerb);

	/** Fire one row's "off" side, if it is a hold, and close its record. */
	void EndBeat(int32 ScriptBeatIndex, float AtScriptSeconds);

	/** Re-assert whatever the active holds currently ask for. Called every tick
	 *  and once per `AdvanceScriptTo`, because a caller may step time in
	 *  arbitrary jumps.
	 *
	 *  ONLY THE TWO CHANNELS THAT NEED IT ARE RE-ASSERTED, and the distinction is
	 *  the whole point of the DURATION paragraph:
	 *
	 *    Walk   re-applies `AddMovementInput` every tick. It MUST: the pending
	 *           input vector is consumed and cleared each frame (Pawn.h:499 /
	 *           :530), so a one-shot call accelerates once and then coasts, and a
	 *           coasting pawn never crosses the 120 cm footstep gate.
	 *    Sprint re-applies `SetSprintHeld(true)`. That setter only records that
	 *           the key is down (GNCharacter.cpp:1744-1750) and is arbitrated per
	 *           frame by `UpdateSprint` (:527), so re-asserting it is exactly what
	 *           holding LeftShift does.
	 *
	 *  Crouch, Peek, Listen, Flashlight, Hide and HoldBreath are NOT re-asserted.
	 *  They are plain latched state setters whose effect persists until
	 *  something changes it, so a second call per frame would be a redundant
	 *  write at best.
	 *
	 *  CALL COUNT, stated because it looks like a bug and is now a pinned
	 *  contract (RV10-F6): an advance that fires an onset re-applies TWICE - once
	 *  inside `BeginBeat`, so that onset's own `state_readback` sees its input,
	 *  and once from `AdvanceScriptTo` - and a closing advance applies zero times,
	 *  because closures run before this call. `HoldTicks` therefore counts
	 *  advance calls by compensation, and
	 *  `GNVerbDriverTests.cpp` pins `HoldTicks >= Steps`. Do not "clean up" the
	 *  double apply without deciding the tick semantics and changing that test;
	 *  the double apply itself is physics-safe (ScaleInputAcceleration clamps the
	 *  accumulated vector, CharacterMovementComponent.cpp:8152). */
	void ReapplyActiveHolds();

	/** Apply a verb's "off" side. Shared by `EndBeat` (a hold's documented
	 *  release) and `BeginBeat`'s explicit-Stop arm (a `Stop*`/`UnCrouch`/
	 *  `ReleaseFlashlight`/`Unhide`/`ReleaseBreath` row with no hold running),
	 *  so the two paths that can release a verb cannot apply different calls.
	 *  Walk needs none: ceasing to add input IS the release. */
	void ApplyOffSideVerb(AGNCharacter& Pawn, EGNVerbDriverVerb Verb);

	/** Close every live hold through `EndBeat`, applying each off side and
	 *  folding its tick count. Called by `SetScript` and `ResetRun` BEFORE they
	 *  discard the state those holds refer to, so a mid-run re-arm cannot leave
	 *  the pawn latched; `EndBeat` validates each index and no-ops on a stale
	 *  one. */
	void ReleaseActiveHolds(float AtScriptSeconds);

	/** The loudness this verb is expected to emit, read off the pawn. Returns 0
	 *  for a verb that makes none, and `bOutLogsNoise` says whether the product
	 *  writes a line about it. */
	float ResolveExpectedLoudness(AGNCharacter& Pawn, EGNVerbDriverVerb Verb,
		bool& bOutLogsNoise) const;

	/** The pawn's own state predicate for a verb, read after the call. */
	bool ReadBackState(AGNCharacter& Pawn, EGNVerbDriverVerb Verb) const;

	/** Channel index for a two-sided hold verb, or INDEX_NONE for an instant. */
	static int32 ChannelOf(EGNVerbDriverVerb Verb);

	/** Is this verb a two-sided hold? */
	static bool IsHoldVerb(EGNVerbDriverVerb Verb);

	/** The "off" counterpart of a hold verb, or `None`. */
	static EGNVerbDriverVerb OppositeOf(EGNVerbDriverVerb Verb);

	/** The target pawn, resolving one from the first player controller if none was
	 *  set. Logs the resolution once, because a silent fallback to some other
	 *  pawn is the AGENTS.md §3 trap-7 shape. */
	AGNCharacter* ResolvePawn();

	/**
	 * THE INVARIANT. Latch or refresh the floor datum from the pawn's own grounded
	 * position, and if the pawn is below the datum by more than `FloorMarginCm`,
	 * log the full transform with the verb that caused it, suppress movement and
	 * put the pawn back.
	 *
	 * Called from THREE places and all three are load-bearing:
	 *   * `AdvanceScriptTo` on entry, for a pawn that was ALREADY falling when the
	 *     night began - the guard that only ran after a verb would never see it;
	 *   * `BeginBeat`, immediately after that beat's verbs, so a fall is
	 *     attributed to the beat that caused it rather than to whatever fired
	 *     last before the next advance;
	 *   * `AdvanceScriptTo` on exit, after `ReapplyActiveHolds`, for a fall caused
	 *     by this tick's own movement input.
	 *
	 * Returns true if it tripped. `Phase` is a token naming the call site and is
	 * printed, so the log distinguishes "arrived already falling" from "left the
	 * world on tick N".
	 */
	bool EnforceFloorGuard(AGNCharacter& Pawn, const TCHAR* Phase);

	/**
	 * THE PREVENTION. Is there a floor `FloorProbeAheadCm` in front of the pawn?
	 *
	 * A DOWNWARD LINE TRACE, not a capsule sweep and not a navmesh projection, and
	 * the choice is worth its reasons. A navmesh projection is what the threat uses
	 * (`ProjectPointToNavigation` in GNThreat.cpp) and it is the wrong instrument
	 * here for a measured reason: over a void it reports a refusal rather than a
	 * floor, which in this project produced three `nav snap refused
	 * reason=no-polygon-in-slab desired_z=-3684.5` warnings
	 * (`_staging/pie_L_ParkNight_223254.log:3449-3450, :3457`) that are the
	 * SYMPTOM of the fall rather than a way to prevent it. A sweep would test
	 * whether the capsule FITS, which is a stricter question than the one being
	 * asked and would block the pawn at kerbs the level intends to be walkable.
	 *
	 * `ECC_Visibility` because that is the channel gameplay traces conventionally
	 * use and the one these level meshes block by default. `UNVERIFIED` that every
	 * mesh in all four levels blocks it - this has never been measured, and if a
	 * mesh turns out to ignore Visibility the probe simply never arms, which the
	 * guard does not depend on and the `floor probe never armed` line reports.
	 */
	bool ProbeFloorAhead(const AGNCharacter& Pawn) const;

	/** Downward trace from `At`, over the `FloorProbeUpCm` /
	 *  `FloorProbeDownCm` band. Fills `OutFloorZ` and returns true on a hit. */
	bool TraceFloorBelow(const UWorld& World, const FVector& At, float& OutFloorZ) const;

	/** Log the one terminal line. */
	void EmitFinishedLine();

	// ---- state ----------------------------------------------------------

	/** Rows that passed validation, sorted by StartTimeSeconds. */
	UPROPERTY()
	TArray<FGNVerbDriverBeat> Script;

	UPROPERTY()
	TArray<FGNVerbDriverBeatResult> BeatResults;

	UPROPERTY()
	TArray<FGNVerbDriverRejection> Rejections;

	UPROPERTY()
	TObjectPtr<AGNCharacter> TargetPawn;

	/** Channel count: Walk, Crouch, Sprint, Peek, Listen, Flashlight, Hide,
	 *  Breath. Each holds at most one beat, which is why the enum is shaped as
	 *  on/off pairs. Two channels were added with the DEFEND verbs
	 *  (`design_defend.md` §5): Hide (6) and Breath (7). */
	static constexpr int32 ChannelCount = 8;

	/** Script index of the hold running on each channel, or INDEX_NONE. Plain
	 *  arrays rather than six named members because the .cpp indexes them by the
	 *  channel a verb belongs to, and a named member per channel would make that
	 *  a switch with six near-identical arms. */
	int32 ActiveHoldBeatByChannel[ChannelCount];

	/** Re-application count per channel, folded into each result's `HoldTicks`
	 *  when the hold ends. */
	int32 ChannelHoldTicks[ChannelCount];

	/** Index into `Script` of the next row whose onset has not fired. */
	UPROPERTY()
	int32 NextBeatIndex = 0;

	UPROPERTY()
	float ScriptTimeSeconds = 0.0f;

	UPROPERTY()
	float NightDurationSeconds = 480.0f;

	UPROPERTY()
	int32 MovementHoldTicks = 0;
	UPROPERTY()
	bool bFinished = false;

	// ---- containment state. The header's THE PAWN MUST NOT LEAVE THE WORLD
	// ---- section is the argument for every field in this block.

	/** Pawn ORIGIN Z. Latched once by `EnforceFloorGuard` or set by `SetFloorZ`, and
	 *  FROZEN after that - see `GetFloorZ()` for why following would be the bug. */
	UPROPERTY()
	float FloorZ = 0.0f;

	/** Separate from `FloorZ` BECAUSE A REAL FLOOR CAN BE AT Z 0 - `L_HomeDawn`
	 *  measures on-mesh at z=0.0 - so 0.0f cannot double as "not measured". */
	UPROPERTY()
	bool bHaveFloorZ = false;

	/** Set by `SetFloorZ`, and the reason `ResetRun` leaves the datum alone: a
	 *  configuration a re-arm could silently discard is a configuration that can be
	 *  lost by pressing the wrong button. */
	UPROPERTY()
	bool bFloorZConfigured = false;

	/** Depth below `FloorZ` the pawn may reach. 150, a deployed value with a
	 *  stated rationale rather than a mirror of a private tunable; see
	 *  `GetFloorMarginCm()` for why the distinction is load-bearing. */
	UPROPERTY()
	float FloorMarginCm = 150.0f;

	/** How far ahead of the pawn the probe looks. 200 cm against a capsule radius
	 *  of 34 (`GNCharacter.cpp:47 InitCapsuleSize(34.0f, 82.0f)`), so the probe
	 *  reaches 166 cm - nearly five capsule radii - past the leading edge, which is
	 *  more than the pawn covers while braking from `SprintSpeed` 400
	 *  (`GNCharacter.h:1166`). A property, not a constant, because that ratio is
	 *  the thing to retune if either number moves. */
	UPROPERTY()
	float FloorProbeAheadCm = 200.0f;

	/** The band the downward traces search. Up 200 so a probe point in a kerb or a
	 *  puddle still finds the surface below it; down 400 so a pawn standing on a
	 *  floor is not read as being over a void. */
	UPROPERTY()
	float FloorProbeUpCm = 200.0f;

	UPROPERTY()
	float FloorProbeDownCm = 400.0f;

	/** True once a floor has been measured UNDER the pawn. Gates the probe only;
	 *  the guard does not read it. */
	UPROPERTY()
	bool bFloorProbeArmed = false;

	/** Latched so the "probe never armed" line is printed once, not every tick. */
	UPROPERTY()
	bool bLoggedProbeUnarmed = false;

	UPROPERTY()
	int32 FloorGuardTrips = 0;

	/** Trips THIS RUN. Cleared by `ResetRun`; `FloorGuardTrips` above is not.
	 *  Printed on the FINISHED line as `floor_guard_trips_this_run=` (RV10-F9). */
	UPROPERTY()
	int32 RunFloorGuardTrips = 0;

	UPROPERTY()
	int32 FloorProbeBlocks = 0;

	UPROPERTY()
	bool bMovementSuppressed = false;

	UPROPERTY()
	FString LastFloorGuardTrip;

	/** The grounded transform the guard restores the pawn to, X and Y included. A
	 *  FULL transform and not a Z, because a rescue that only fixed the height
	 *  would drop the pawn at a different X and Y and call that a containment fix.
	 *
	 *  NOT frozen with the datum (RV10-F11): it is REFRESHED on every grounded,
	 *  in-bounds sample, so a late-night trip returns the pawn to where it had
	 *  legitimately walked rather than to the spawn. "In-bounds" means at or above
	 *  `FloorZ - FloorMarginCm` AND, once the probe is armed, a floor actually
	 *  under the pawn - height alone recorded positions over a hole (RV10-F4).
	 *  Cleared by `ResetRun` even when `SetFloorZ` configured the datum. */
	UPROPERTY()
	FVector LastSafeLocation = FVector::ZeroVector;

	/** Attribution for the trip line: the last beat the driver recorded, which is
	 *  the only verb the driver can blame. `EGNVerbDriverVerb::None` until the
	 *  first onset. */
	UPROPERTY()
	EGNVerbDriverVerb LastAppliedVerb = EGNVerbDriverVerb::None;

	UPROPERTY()
	int32 LastAppliedBeatIndex = INDEX_NONE;

	UPROPERTY()
	FName LastAppliedLabel;

	/** Latched once the driver has logged that it is waiting for an unpaused
	 *  world, so the refusal is printed once rather than 60 times a second. */
	UPROPERTY()
	bool bLoggedWaiting = false;

	UPROPERTY()
	bool bLoggedNoPawn = false;
};