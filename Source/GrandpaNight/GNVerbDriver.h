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
//     `!bDead && GetVelocity().Size() > 40.0f` (GNCharacter.cpp:308) AND at
//     least `FootstepIntervalDistance` = 120 cm apart (:310-311). An unattended
//     pawn has velocity 0.0, so `EmitFootstepNoise()` - the ONLY caller of the
//     footstep `ReportNoiseEvent` at :1646 - is never reached.
//   * every promotion in `AGNThreat::OnPerceptionUpdated` (GNThreat.cpp:1393) is
//     gated on `Stimulus.Strength`: Stalk at `>= StalkHearingThreshold` 0.30
//     (GNThreat.h:51, gate :1422), Charge at `>= ChargeHearingThreshold` 0.75
//     (GNThreat.h:67, gate :1420-1421).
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
//   footstep    GNCharacter.cpp:1646  `UAISense_Hearing::ReportNoiseEvent`
//   landing     GNCharacter.cpp:1651  via MakeNoiseForAI, called from :756
//   dying torch GNCharacter.cpp:1651  via MakeNoiseForAI, called from :1558
//
// There is no `ReportNoiseEvent` call anywhere in this file, and there must
// never be one. A driver that injected its own noise would make the escalation
// ladder testable and the game unwitnessable, which is the exact trade this
// project has already been burned by (`expectedState=%s` at
// GrandpaNightGameMode.cpp:1525 is a LOGGED FIELD, not a command).
//
// So what this class claims is bounded, and the bound is stated in the struct
// field names: a `FGNVerbDriverBeatResult` is evidence that THIS verb was
// called on THIS pawn at THIS script time, and that the loudness the verb is
// EXPECTED to emit - read off the pawn's own getter, never a literal here -
// crosses or does not cross the antagonist's own thresholds. Whether
// `UAISense_Hearing` then delivered it is the perception pipeline's business
// and only a PIE night with a live `BP_Threat` settles it. `bProductLogsNoise`
// on every record says which of the five emitters is loud enough for the
// product to have written a line about it; four of the five do not.
//
// ===========================================================================
// WHY AN AActor AND NOT A UObject
// ===========================================================================
//
// 1. `AActor::Tick` is the correct primitive here and a core ticker is not.
//    `gn.night.autoplay` has to use the CORE ticker because a PAUSED world
//    cannot tick its own tickers - that is the whole reason the command exists
//    (GNMenuSystem.cpp:1960-1963). This driver needs the opposite behaviour: it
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
//                          `ToggleFlashlight`, `Wait`.
//   DurationSeconds >  0   HOLD. The "on" side is applied at StartTimeSeconds,
//                          RE-APPLIED EVERY TICK for the duration, and the
//                          "off" side once at the end. `Walk`, `Crouch`,
//                          `Sprint`, `Peek`, `Listen`, `HoldFlashlight`.
//
// The re-application is not an optimisation, it is the whole contract.
// `AddMovementInput` accumulates into a pending vector that
// `ConsumeMovementInputVector` clears each frame (Pawn.h:499 / :530), so a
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
//  1. `SetListening(true)` FORCES THE FLASHLIGHT OFF - GNCharacter.cpp:908-911,
//     `if (bActive && bFlashlightOn) { SetFlashlight(false); }` - and also ends
//     any peek (:920-923). So a script that lights the torch and then listens
//     has its torch switched off by the listen, and from that moment
//     `bSpending` (GNCharacter.cpp:1391) is false and the battery RECOVERS at
//     2.0 units/s. Listen is therefore placed AFTER the drain evidence is banked.
//  2. Peek is REFUSED while the light is off (`peek refused
//     reason=light-off`, GNCharacter.cpp:970). So every peek beat must sit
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
//     (GNCharacter.cpp:1333-1335) compares `FlashlightBatterySeconds / 480`
//     against 0.20, so the band opens when `FlashlightBatterySeconds < 96`, and
//     from full at `FlashlightBatteryDrainRate` 1.0/s
//     (GNCharacter.cpp:1213) that is `480 - 96` = **384 s**. A night is
//     `6 x RealSecondsPerGameHour` = `6 x 60` = 360 s
//     (GrandpaNightGameMode.h:328), so with the torch lit from t=0 the night
//     ends at 120 units = 25 % - still band `full`, never flickering.
//     CONSEQUENCE: `bFlickering` (GNCharacter.cpp:1508) never becomes true in a
//     standard night, so the dying-torch noise at :1558 NEVER FIRES, and the
//     plan's "backup unblock" - hold the torch for 96 s and get a 0.35 Stalk -
//     DOES NOT EXIST. Asserting it would be asserting a phantom.
// (b) `SetListening` killing the torch (item 1) means the plan's own script -
//     torch at t=10, listen at t=30, then `battery band full -> low` at t=106 -
//     cannot produce that band line even setting (a) aside.
//
// The consequence for this driver is that `HoldFlashlight` is proven by the
// CHARGE VALUE falling, not by a band crossing, and the driver prints the
// predicted band time on every beat so the receipt says why the band line is
// absent rather than leaving a reader to guess.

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
 * `HoldFlashlight`/`ReleaseFlashlight` are the two sides of one channel, and a
 * channel has at most one hold running at a time. `OppositeOf` in the .cpp is
 * the only place that pairing is written down.
 *
 * `Jump` and `ToggleFlashlight` are instants. `Wait` and `None` are legal no-ops
 * so a table can carry a spacer without a special case.
 *
 * The values are hand-rolled names in the log rather than
 * `StaticEnum<>::GetValueAsString`, for the reason the project already gives at
 * GNCharacter.cpp:24-25 and GNThreat.cpp:26-37: a fixed string per value is
 * what keeps `grep "\[GNLog\] verbdriver beat="` working across a UHT rename.
 */
UENUM(BlueprintType)
enum class EGNVerbDriverVerb : uint8
{
	None,
	Wait,

	/** `ACharacter::Jump()`. The Charge unblock: landing emits
	 *  `LandingNoiseLoudness` 0.9 (GNCharacter.cpp:756), above the charge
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
	ReleaseFlashlight
};

/**
 * One scripted verb.
 *
 * Two kinds, told apart by DurationSeconds alone - see the header's DURATION
 * paragraph. A row with a duration is a HOLD whose state is re-applied every
 * tick; a row without one fires exactly once.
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

	/** 0 = instant, fires once. > 0 = hold, re-applied every tick for this long. */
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
 * or "the movement component says MOVE_Falling" for a jump. If a verb were
 * refused by the product, this field says so and the receipt is honest instead
 * of quiet.
 *
 * `NoiseLoudness` is read off the PAWN's getter (`GetLandingNoiseLoudness`,
 * `GetGaitNoiseLoudness`), not written here, so retuning the ladder in
 * GNCharacter moves these numbers and any test asserting a threshold fails.
 * It is 0 for a verb that makes no noise, and `bProductLogsNoise` is false for
 * four of the five emitters - see the header's FORGES NOTHING section.
 */
USTRUCT(BlueprintType)
struct FGNVerbDriverBeatResult
{
	GENERATED_BODY()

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

	/** Driver-clock time the onset fired on. Differs from StartTimeSeconds by up
	 *  to one frame, and that difference is worth having in the log: it is how a
	 *  reader tells a beat that fired late from one that was mistimed. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AppliedAtScriptSeconds = 0.0f;

	/** `UWorld::GetTimeSeconds()` at the same moment, so a receipt can be lined
	 *  up against `[GNLog] night clock hour=` (GrandpaNightGameMode.cpp:2075). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AppliedAtWorldSeconds = 0.0f;

	/** True for a duration-bearing beat. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	bool bHoldVerb = false;

	/** The pawn's own state predicate for this verb, read AFTER the call. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	bool bStateReadBack = false;

	/** Times the hold was re-applied. 1 for an instant verb, N for a hold that
	 *  ran N ticks. A hold that reads 1 across a multi-second window is the
	 *  exact defect the header's DURATION paragraph describes. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	int32 HoldTicks = 0;

	/** Loudness this verb is expected to emit, from the pawn's getter. 0 = the
	 *  verb is silent by design. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float NoiseLoudness = 0.0f;

	/** `AGNThreat::HearingRange` x NoiseLoudness - the radius at which
	 *  `UAISense_Hearing`'s range test admits it (GNThreat.h:98, :83). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float AudibleRadiusCm = 0.0f;

	/** Whether the PRODUCT writes a `[GNLog]` line for this noise. Only
	 *  footsteps do (GNCharacter.cpp:1639). Landing and the dying torch go
	 *  through `MakeNoiseForAI` (:1649-1652), which has no log statement at
	 *  all - their only observable is `[GNLog] threat state -> ...`
	 *  (GNThreat.cpp:1141). */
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

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	int32 BeatIndex = INDEX_NONE;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	EGNVerbDriverVerb Verb = EGNVerbDriverVerb::None;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|VerbDriver")
	float StartTimeSeconds = 0.0f;

	/** `past-night-end`, `negative-start`, `negative-duration`, or
	 *  `no-pawn`. A machine-readable token, per the project's refusal
	 *  convention (GNMenuSystem.cpp:12-16). */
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

	/** Length of the night in seconds. Default 360, which is
	 *  `6 x RealSecondsPerGameHour` at the shipped 60 s (GrandpaNightGameMode.h:328).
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
	 *   t=8   Jump. `LandingNoiseLoudness` 0.9 (GNCharacter.h:1104) >=
	 *         `ChargeHearingThreshold` 0.75 (GNThreat.h:67), so ONE jump opens
	 *         the Charge gate with no movement at all. Apex is
	 *         `JumpZVelocity^2 / (2*980)` = 480^2/1960 = 117.6 cm
	 *         (GNCharacter.cpp:113), far under `FallDeathHeight` 150
	 *         (GNCharacter.h:1092), so the pawn survives it.
	 *   t=10  Torch on, and it is released at t=115. Proves the drain by the
	 *         charge VALUE falling: 105 s at 1.0/s, so `[GNLog] flashlight off
	 *         battery=375.00/480.00` is the receipt. It does NOT reach the low
	 *         band: that needs 384 s of burn from full and a night is 360 s.
	 *   t=12  Crouch + walk. `GetGaitNoiseLoudness(false, true)` = 0.55*0.45 =
	 *         0.2475, which is BELOW the stalk threshold 0.30. Asserting that
	 *         it does NOT promote is the point: it proves the gate is a real
	 *         comparison and not decoration.
	 *   t=21  Walk. 0.55 >= 0.30, so this is the STALK evidence.
	 *   t=25  Peek, 25..27. Inside the lit window, so it is not refused at
	 *         GNCharacter.cpp:970.
	 *   t=62  Sprint + walk, 62..78. Must sit inside CHASE_1, which the GameMode
	 *         opens at hour 1.0 = t 60 for `DurationSeconds` 20
	 *         (GrandpaNightGameMode.cpp:136-137) and closes at :1567. Outside
	 *         that window `UpdateSprint` refuses and `SetSprintHeld` achieves
	 *         nothing. 1.65 >= 0.75, so this is the second CHARGE evidence and the
	 *         loudest verb in the game.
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
	 * is public (GNCharacter.h:264-278, "public so the automation suite can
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
	 *  one-shot per launch (GNMenuSystem.cpp:1944) so a driver re-armed by hand
	 *  is the only way to get a second night, and it should start clean. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|VerbDriver")
	void ResetRun();

	// ---------------------------------------------------------------------
	// Receipts. Every one of these is what a test asserts against.
	// ---------------------------------------------------------------------

	// The three receipt getters below are plain C++ for the same UHT reason given
	// on GetScript(): a `const TArray&` return cannot carry a UFUNCTION.

	const TArray<FGNVerbDriverBeatResult>& GetBeatResults() const { return BeatResults; }

	const TArray<FGNVerbDriverRejection>& GetRejections() const { return Rejections; }

	/** Onsets that actually fired. Equal to the number of rows that were neither
	 *  rejected nor left un-run. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetAppliedBeatCount() const { return BeatResults.Num(); }

	/** Total re-applications across every hold. The number that catches a
	 *  one-shot `AddMovementInput`: a hold that ran many seconds and reports 1
	 *  never actually held. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	int32 GetMovementHoldTicks() const { return MovementHoldTicks; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	bool HasFinished() const { return bFinished; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|VerbDriver")
	float GetScriptTimeSeconds() const { return ScriptTimeSeconds; }

	/**
	 * Seconds of torch the pawn has left, or -1.0f when there is no pawn.
	 *
	 * ⛔ WHY THERE IS NO "SECONDS UNTIL THE LOW BAND" FUNCTION HERE, when the
	 * header of this file spends a paragraph on that number: because the two
	 * tunables it would need are `BatteryLowFraction` (GNCharacter.h:660) and
	 * `FlashlightBatteryDrainRate` (:638), and NEITHER has a public getter -
	 * the battery section's public surface is capacity, seconds, normalized,
	 * exhausted and band (`:193`, `:198`, `:203`, `:239`, `:243`).
	 *
	 * A function returning 384 would therefore have to hardcode 0.20 and 1.0,
	 * and that is exactly the failure this project documents at
	 * GNCharacter.h:409-421: a number with two owners, one of them a comment,
	 * which cannot fail when the designer moves the real one. So the driver
	 * REPORTS the charge it measures and leaves every band claim to the
	 * product's own `[GNLog] battery band ...` line (GNCharacter.cpp:1488), which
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
	 *           the key is down (:495) and is arbitrated per frame by
	 *           `UpdateSprint` (:320), so re-asserting it is exactly what
	 *           holding LeftShift does.
	 *
	 *  Crouch, Peek, Listen and Flashlight are NOT re-asserted. They are plain
	 *  latched state setters whose effect persists until something changes it,
	 *  so a second call per frame would be a redundant write at best. */
	void ReapplyActiveHolds(float AtScriptSeconds);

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

	/** Channel count: Walk, Crouch, Sprint, Peek, Listen, Flashlight. Each holds
	 *  at most one beat, which is why the enum is shaped as on/off pairs. */
	static constexpr int32 ChannelCount = 6;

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
	float NightDurationSeconds = 360.0f;

	UPROPERTY()
	int32 MovementHoldTicks = 0;
	UPROPERTY()
	bool bFinished = false;

	/** Latched once the driver has logged that it is waiting for an unpaused
	 *  world, so the refusal is printed once rather than 60 times a second. */
	UPROPERTY()
	bool bLoggedWaiting = false;

	UPROPERTY()
	bool bLoggedNoPawn = false;
};