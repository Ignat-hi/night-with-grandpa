// Night with Grandpa - implementation of the scripted verb driver.
//
// READ GNVerbDriver.h FIRST. It carries the design argument, the five measured
// facts this file is built on, and the two corrections it makes to
// Research/live_pie_night_plan_2026-10-04.md. This file is mechanics only.
//
// THE ONE RULE THAT CANNOT BE BROKEN HERE: there is no `ReportNoiseEvent` call
// in this file, and there must never be one. Every noise in this game is emitted
// by `AGNCharacter` (GNCharacter.cpp:2276 for footsteps, :2279 via :973 for a
// landing and via :2193 for a dying torch). A driver that injected its own noise
// would make the escalation ladder testable and the game unwitnessable.

#include "GNVerbDriver.h"

#include "Character/GNCharacter.h"
#include "GNLog.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"

#include "Containers/Ticker.h"
#include "CollisionQueryParams.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace GNVerbDriverPrivate
{
	/**
	 * One name per verb, hand-rolled.
	 *
	 * Deliberately a switch and not `StaticEnum<EGNVerbDriverVerb>()
	 * ::GetValueAsString`, for the reason the project already gives at
	 * GNCharacter.cpp:24-25 and GNThreat.cpp:30-33: a fixed string per value is
	 * what keeps `grep "\[GNLog\] verbdriver beat="` working across a UHT rename,
	 * and a switch that meets an unrecognised value can PRINT that fact instead of
	 * hiding it behind a plausible word.
	 */
	const TCHAR* VerbName(EGNVerbDriverVerb Verb)
	{
		switch (Verb)
		{
		case EGNVerbDriverVerb::None:              return TEXT("none");
		case EGNVerbDriverVerb::Wait:              return TEXT("wait");
		case EGNVerbDriverVerb::Jump:              return TEXT("jump");
		case EGNVerbDriverVerb::ToggleFlashlight:  return TEXT("toggle-flashlight");
		case EGNVerbDriverVerb::Walk:              return TEXT("walk");
		case EGNVerbDriverVerb::StopWalk:          return TEXT("stop-walk");
		case EGNVerbDriverVerb::Crouch:            return TEXT("crouch");
		case EGNVerbDriverVerb::UnCrouch:          return TEXT("uncrouch");
		case EGNVerbDriverVerb::Sprint:            return TEXT("sprint");
		case EGNVerbDriverVerb::StopSprint:        return TEXT("stop-sprint");
		case EGNVerbDriverVerb::Peek:              return TEXT("peek");
		case EGNVerbDriverVerb::StopPeek:          return TEXT("stop-peek");
		case EGNVerbDriverVerb::Listen:            return TEXT("listen");
		case EGNVerbDriverVerb::StopListen:        return TEXT("stop-listen");
		case EGNVerbDriverVerb::HoldFlashlight:    return TEXT("hold-flashlight");
		case EGNVerbDriverVerb::ReleaseFlashlight: return TEXT("release-flashlight");
		case EGNVerbDriverVerb::Hide:              return TEXT("hide");
		case EGNVerbDriverVerb::Unhide:            return TEXT("unhide");
		case EGNVerbDriverVerb::HoldBreath:        return TEXT("hold-breath");
		case EGNVerbDriverVerb::ReleaseBreath:     return TEXT("release-breath");
		default:                                   return TEXT("<unrecognised>");
		}
	}

	/**
	 * The one game world to act on. Deliberately not `GWorld`, which is the
	 * editor world whenever PIE is running (AGENTS.md §3 trap 7).
	 *
	 * IDENTICAL POLICY to GNMenuSystem.cpp:2819-2841 - PIE first, then Game or
	 * GamePreview - deliberately duplicated rather than shared. It could not be
	 * shared: that copy lives in an anonymous namespace inside a .cpp
	 * (GNMenuSystem.cpp:2814), so it has internal linkage and is not reachable,
	 * and GNMenuSystem.cpp is owned by another lane and dirty. Eleven lines
	 * duplicated is the cheaper trade than a cross-lane edit.
	 */
	UWorld* FindPlayableWorld()
	{
		if (GEngine == nullptr)
		{
			return nullptr;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType == EWorldType::PIE && Ctx.World() != nullptr)
			{
				return Ctx.World();
			}
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if ((Ctx.WorldType == EWorldType::Game || Ctx.WorldType == EWorldType::GamePreview)
				&& Ctx.World() != nullptr)
			{
				return Ctx.World();
			}
		}
		return nullptr;
	}
}

// ===========================================================================
// Construction and the tick
// ===========================================================================

AGNVerbDriver::AGNVerbDriver()
{
	// bCanEverTick, exactly as AGNCharacter does it (GNCharacter.cpp:44). The
	// actor's tick is what makes this class pause-aware for free: a paused world
	// does not tick its actors, so the driver cannot press a verb while the front
	// end is still up. The CORE ticker that gn.night.autoplay needs for the
	// opposite reason (GNMenuSystem.cpp:2924-2928) would lose that property.
	PrimaryActorTick.bCanEverTick = true;

	for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
	{
		ActiveHoldBeatByChannel[Channel] = INDEX_NONE;
		ChannelHoldTicks[Channel] = 0;
	}
}

void AGNVerbDriver::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return;
	}

	// A paused world stops ticking actors, so this is belt and braces - but it
	// is the branch that would otherwise be silently wrong if someone enabled
	// PrimaryActorTick.bTickEvenWhenPaused, and it costs one comparison.
	if (World->IsPaused())
	{
		if (!bLoggedWaiting)
		{
			bLoggedWaiting = true;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] verbdriver WAITING world=%s map=%s reason=world-paused "
					 "(gn.night.autoplay must dismiss the front end first)"),
				*World->GetName(), *World->GetMapName());
		}
		return;
	}

	AdvanceScriptTo(ScriptTimeSeconds + FMath::Max(DeltaSeconds, 0.0f), TargetPawn);
}

// ===========================================================================
// Script installation and validation
// ===========================================================================

void AGNVerbDriver::SetScript(const TArray<FGNVerbDriverBeat>& InScript)
{
	// CLOSE FIRST, REPLACE SECOND. `Script` may be replaced mid-run: this is a
	// BlueprintCallable, and nothing in its old doc forbade installing a shorter
	// table during a night. The channel arrays hold indexes into the array being
	// replaced, and step 2 of the next advance reads `Script[Active]` with one of
	// them - in-range but pointing at a different row, or out of range. Releasing
	// here makes the API safe by itself, instead of relying on every caller to
	// pair it with ResetRun (RV10-F3/F7). The close is logged through EndBeat, so
	// the receipt still shows the hold that was cut short.
	ReleaseActiveHolds(ScriptTimeSeconds);

	Rejections.Reset();
	Script.Reset();
	NextBeatIndex = 0;

	const float Night = NightDurationSeconds;

	for (int32 Index = 0; Index < InScript.Num(); ++Index)
	{
		const FGNVerbDriverBeat& Row = InScript[Index];

		FGNVerbDriverRejection Rejection;
		Rejection.BeatIndex = Index;
		Rejection.Verb = Row.Verb;
		Rejection.StartTimeSeconds = Row.StartTimeSeconds;

		if (!FMath::IsFinite(Row.StartTimeSeconds) || Row.StartTimeSeconds < 0.0f)
		{
			Rejection.Reason = TEXT("negative-start");
			Rejection.Detail = FString::Printf(
				TEXT("start=%f is not a finite non-negative time"), Row.StartTimeSeconds);
		}
		else if (!FMath::IsFinite(Row.DurationSeconds) || Row.DurationSeconds < 0.0f)
		{
			Rejection.Reason = TEXT("negative-duration");
			Rejection.Detail = FString::Printf(
				TEXT("duration=%f is not a finite non-negative time; 0 means INSTANT "
					 "and >0 means HOLD, so a negative value is neither"),
				Row.DurationSeconds);
		}
		else if (Row.StartTimeSeconds >= Night)
		{
			// THE REJECTION THE HARNESS MUST NOT BE ABLE TO MISS. A row at or past
			// the night's end can never fire, and a driver that silently skipped it
			// would produce a receipt indistinguishable from a night on which the
			// verb was never asked for. So it is refused here, named, and counted -
			// and it is NOT clamped forward to the last tick, because a clamped beat
			// would fire and look like a success.
			Rejection.Reason = TEXT("past-night-end");
			Rejection.Detail = FString::Printf(
				TEXT("start=%.2f is at or past night_s=%.2f, so this beat can never fire"),
				Row.StartTimeSeconds, Night);
		}
		else
		{
			Script.Add(Row);
			continue;
		}

		Rejections.Add(Rejection);

		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] verbdriver REFUSED beat=%d verb=%s label=%s start=%.2f "
				 "reason=%s detail=%s"),
			Rejection.BeatIndex,
			GNVerbDriverPrivate::VerbName(Rejection.Verb),
			*Row.Label.ToString(),
			Rejection.StartTimeSeconds,
			*Rejection.Reason.ToString(),
			*Rejection.Detail);
	}

	// Sorted so a table may be authored in any order. StableSort, not Sort,
	// because two rows landing on the same timestamp MUST keep their authored
	// relative order - the default script relies on it for the crouch+walk pair
	// at t=12 and the sprint+walk pair at t=82, where the order is the difference
	// between the intended gait and the wrong one. `TArray::Sort` is not stable
	// and would silently permute them.
	Script.StableSort([](const FGNVerbDriverBeat& A, const FGNVerbDriverBeat& B)
	{
		return A.StartTimeSeconds < B.StartTimeSeconds;
	});

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] verbdriver armed beats=%d rejected=%d night_s=%.1f"),
		Script.Num(), Rejections.Num(), Night);
}

TArray<FGNVerbDriverBeat> AGNVerbDriver::MakeDefaultParkNightScript()
{
	// Every time below is chosen against a measured value, and the derivation is
	// in the comment on the declaration. The two that are NOT obvious:
	//
	//  * the torch is released at t=115, FIVE SECONDS BEFORE listening starts at
	//    t=120. That gap is load-bearing: `SetListening(true)` forces the
	//    flashlight off by itself (GNCharacter.cpp:1503-1506), so a torch hold
	//    ending on the same tick as the listen onset would race it, and the
	//    resulting `[GNLog] flashlight off` would land after the torch was
	//    already dark and read as a second, unexplained switch.
	//
	//  * listening is LAST. Not for tidiness - because listening kills the torch,
	//    anything after it would run in darkness, and the drain evidence has to be
	//    banked before the verb that cancels it arrives.
	TArray<FGNVerbDriverBeat> Rows;
	Rows.Reserve(9);

	auto Add = [&Rows](EGNVerbDriverVerb Verb, float Start, float Duration, const TCHAR* Label)
	{
		FGNVerbDriverBeat Row;
		Row.Verb = Verb;
		Row.StartTimeSeconds = Start;
		Row.DurationSeconds = Duration;
		Row.Label = FName(Label);
		Rows.Add(Row);
	};

	// t=8. ONE jump opens the Charge gate with no movement at all:
	// LandingNoiseLoudness 0.9 (GNCharacter.h:1702) >= ChargeHearingThreshold
	// 0.75 (GNThreat.h:66). Apex 480^2 / (2*980) = 117.6 cm
	// (JumpZVelocity, GNCharacter.cpp:156) against FallDeathHeight 150
	// (GNCharacter.h:1690), so the pawn survives its own unblock.
	Add(EGNVerbDriverVerb::Jump, 8.0f, 0.0f, TEXT("gate-open-jump"));

	// t=10..115. Torch lit for 105 s at 1.0/s (GNCharacter.h:1077) = 105 units
	// burned, so `[GNLog] flashlight off battery=375.00/480.00` is the drain
	// receipt. THIS BEAT does not reach the low band: it ends at 375 units, while
	// the band needs < 96, i.e. 384 s of burn from full. The 480 s night DOES reach
	// it at t=384, but only a torch held that long - no row in this script does.
	// See the header's correction (a).
	Add(EGNVerbDriverVerb::HoldFlashlight, 10.0f, 105.0f, TEXT("torch-drain"));

	// t=12..20. Crouch + walk together. GetGaitNoiseLoudness(false, true) =
	// 0.55 * 0.45 = 0.2475, which is BELOW StalkHearingThreshold 0.30. Asserting
	// that it does NOT promote is the point of the pair: it shows the gate is a
	// real comparison and not decoration.
	Add(EGNVerbDriverVerb::Crouch, 12.0f, 8.0f, TEXT("crouch"));
	Add(EGNVerbDriverVerb::Walk, 12.0f, 8.0f, TEXT("crouch-walk"));

	// t=21..24. Plain walk. 0.55 >= 0.30, so THIS is the Stalk evidence.
	Add(EGNVerbDriverVerb::Walk, 21.0f, 3.0f, TEXT("walk-stalk"));

	// t=25..27. Peek, inside the lit window so it is not refused at
	// GNCharacter.cpp:1578 (`peek refused reason=light-off`).
	Add(EGNVerbDriverVerb::Peek, 25.0f, 2.0f, TEXT("peek"));

	// t=82..98. Sprint + walk, INSIDE CHASE_1. The GameMode opens the chase gate
	// at hour 1.0, which is t 80 at the shipped 80 s/hour, for DurationSeconds 20
	// (rule row at GrandpaNightGameMode.cpp:154-160; opened in StartChaseBeat,
	// closed in EndChaseBeat). Outside that window `UpdateSprint` refuses and
	// `SetSprintHeld` achieves nothing. 0.55 * 3.0 = 1.65 >= 0.75, the loudest
	// verb in the game.
	Add(EGNVerbDriverVerb::Sprint, 82.0f, 16.0f, TEXT("chase1-sprint"));
	Add(EGNVerbDriverVerb::Walk, 82.0f, 16.0f, TEXT("chase1-walk"));

	// t=120..124. Listen LAST. Costs stamina, not battery
	// (`listening is free of the torch`, GNCharacter.cpp:1540), and forces the
	// torch off on the way in (:1503-1506).
	Add(EGNVerbDriverVerb::Listen, 120.0f, 4.0f, TEXT("listen"));

	return Rows;
}

void AGNVerbDriver::ResetRun()
{
	// CLOSE BEFORE CLEARING. Clearing `ActiveHoldBeatByChannel` alone abandons a
	// live hold without its documented "off" side: the re-arm path below
	// (`gn.night.verbdriver` on an existing actor) can land while the torch,
	// crouch, sprint, peek or listen hold is running, and the pawn would keep the
	// state into the next night - the torch draining, `bSprintHeld` true so he
	// sprints the moment the chase gate opens - with no driver record left to
	// close it (RV10-F3). EndBeat applies the off side, logs the close and folds
	// the tick count, so this is also the receipt for the abandoned hold.
	ReleaseActiveHolds(ScriptTimeSeconds);

	BeatResults.Reset();
	ScriptTimeSeconds = 0.0f;
	NextBeatIndex = 0;
	MovementHoldTicks = 0;
	RunFloorGuardTrips = 0;
	bFinished = false;
	bLoggedWaiting = false;
	bLoggedNoPawn = false;

	// The datum and the probe are per-WORLD, not per-night, so a second night in
	// the same editor - possibly on a different level - must re-measure them.
	// Re-latching is what stops a night in the factory being judged against the
	// park's floor.
	//
	// ⛔ EXCEPT an explicitly configured datum, which survives on purpose. See
	// `bFloorZConfigured`: a `SetFloorZ` that a `ResetRun` could wipe is a
	// configuration that can be lost by pressing the wrong button, and a guard
	// silently re-latching a different datum mid-session is the AGENTS.md §3
	// trap-7 shape - the receipt looks fine and describes a different world.
	//
	// The RESCUE POINT is deliberately NOT part of that exception (RV10-F10): it
	// is a position, not a datum, so a configured floor survives while the
	// previous night's last-safe point - possibly on a different level - is
	// cleared. The first grounded, in-bounds sample of the new night reseeds it
	// before the depth check in the same call, so a healthy pawn never trips on
	// the empty value.
	LastSafeLocation = FVector::ZeroVector;
	if (!bFloorZConfigured)
	{
		bHaveFloorZ = false;
		FloorZ = 0.0f;
	}
	bFloorProbeArmed = false;
	bLoggedProbeUnarmed = false;
	bMovementSuppressed = false;
	LastAppliedVerb = EGNVerbDriverVerb::None;
	LastAppliedBeatIndex = INDEX_NONE;
	LastAppliedLabel = NAME_None;

	// ⛔ FloorGuardTrips, FloorProbeBlocks and LastFloorGuardTrip are DELIBERATELY
	// NOT CLEARED HERE, and this is the one asymmetry in ResetRun. They are DEFECT
	// COUNTERS, not receipts: the question a reader of a saved log asks is "did
	// this ever happen", across a whole editor session, and a counter that resets
	// is a counter that can be made to read zero by re-arming the driver. The
	// script, the clock and the results are all per-night; these are not.
	//
	// RV10-F9: because of that, the terminal line prints BOTH the session total
	// (`floor_guard_trips=`) and this night's count (`floor_guard_trips_this_run=`,
	// reset above). The cumulative number alone cannot be attributed to a night.

	for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
	{
		ActiveHoldBeatByChannel[Channel] = INDEX_NONE;
		ChannelHoldTicks[Channel] = 0;
	}
}

// ===========================================================================
// The clock
// ===========================================================================

AGNCharacter* AGNVerbDriver::ResolvePawn()
{
	if (TargetPawn != nullptr)
	{
		return TargetPawn;
	}

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return nullptr;
	}

	APlayerController* const PC = World->GetFirstPlayerController();
	TargetPawn = (PC != nullptr) ? Cast<AGNCharacter>(PC->GetPawn()) : nullptr;

	if (TargetPawn != nullptr)
	{
		// Logged rather than assumed. A driver silently driving some pawn other
		// than the player's is the AGENTS.md §3 trap-7 shape: the receipt looks
		// fine and describes the wrong world.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] verbdriver resolved pawn=%s from the first player controller"),
			*TargetPawn->GetName());
	}
	return TargetPawn;
}

void AGNVerbDriver::AdvanceScriptTo(float TargetScriptTimeSeconds, AGNCharacter* InPawn)
{
	if (!FMath::IsFinite(TargetScriptTimeSeconds))
	{
		// Refused loudly. A non-finite time that quietly became 0 would advance a
		// whole night in one tick and fire every onset at once, which is exactly
		// the "a run that passes by testing nothing" failure in AGENTS.md §3.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] verbdriver REFUSED reason=non-finite-target-time value=%f"),
			TargetScriptTimeSeconds);
		return;
	}

	if (TargetScriptTimeSeconds <= ScriptTimeSeconds)
	{
		// Monotonic by design: re-advancing to a past time would re-run the
		// scheduler's bookkeeping and is not a request the class supports.
		return;
	}

	if (InPawn != nullptr)
	{
		TargetPawn = InPawn;
	}
	AGNCharacter* const Pawn = ResolvePawn();
	if (Pawn == nullptr)
	{
		// The clock does NOT advance. Pressing verbs with no pawn would produce a
		// receipt full of beats applied to nothing.
		if (!bLoggedNoPawn)
		{
			bLoggedNoPawn = true;
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] verbdriver REFUSED reason=no-AGNCharacter-pawn "
					 "world=%s - set one with SetTargetPawn; the clock is NOT advancing"),
				(GetWorld() != nullptr) ? *GetWorld()->GetName() : TEXT("<no world>"));
		}
		return;
	}

	// CONTAINMENT ON ENTRY, and it must be here rather than only after a verb: a
	// pawn that is ALREADY below the datum when the night starts must not be
	// driven - verbs fired, movement shoved - for the rest of the night by a
	// driver that only looks after it has acted. This call also latches the floor
	// datum on the first grounded sample, which is what arms the guard at all.
	//
	// Precisely, because the old wording overclaimed (RV10-F13): with NO datum and
	// a FALLING pawn, the latch deliberately declines and the depth check cannot
	// run - there is nothing to be below yet. Containment of an already-falling
	// pawn starts at the first grounded sample, or immediately when a datum was
	// configured through SetFloorZ.
	EnforceFloorGuard(*Pawn, TEXT("advance-entry"));

	// 1. Fire every onset in (ScriptTimeSeconds, Target]. Each one is stamped with
	//    TARGET time - the moment the driver actually applies it - not with the
	//    pre-advance clock. The old stamp read `ScriptTimeSeconds` before it was
	//    advanced, so a coarse or stalled advance (a test stepping 0 -> 10.1, a
	//    tick that resumed after a no-pawn freeze) recorded `t_script=0.00` for a
	//    beat authored at 10 and made `AppliedAtScriptSeconds` disagree with
	//    `AppliedAtWorldSeconds` by the whole advance (RV10-F6). The authored
	//    start is printed next to it as `authored=%.2f`, so the slip stays
	//    visible; at the driver's own 60 Hz tick the two differ by one frame.
	while (NextBeatIndex < Script.Num()
		&& Script[NextBeatIndex].StartTimeSeconds <= TargetScriptTimeSeconds)
	{
		BeginBeat(NextBeatIndex, TargetScriptTimeSeconds);
		++NextBeatIndex;
	}

	ScriptTimeSeconds = TargetScriptTimeSeconds;

	// 2. Close any hold whose window has elapsed.
	for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
	{
		const int32 Active = ActiveHoldBeatByChannel[Channel];
		if (Active == INDEX_NONE)
		{
			continue;
		}
		const FGNVerbDriverBeat& Row = Script[Active];
		if (Row.DurationSeconds > 0.0f
			&& ScriptTimeSeconds >= Row.StartTimeSeconds + Row.DurationSeconds)
		{
			EndBeat(Active, ScriptTimeSeconds);
		}
	}

	// 3. Re-assert the live holds. AFTER the onsets and the closures, so a tick
	//    that both opens and closes a verb does not leave a stale input applied.
	ReapplyActiveHolds();

	// CONTAINMENT ON EXIT, after this tick's movement input. Between the two
	// calls above and this one, the only things that can have moved the pawn are
	// the verbs and the shove, so this is where a fall caused by either is caught.
	EnforceFloorGuard(*Pawn, TEXT("advance-exit"));

	// 4. Close out. The night ends when the clock passes its end OR when the last
	//    onset has fired and every hold has closed; the first is what a real night
	//    looks like, the second is what a script shorter than the night looks like.
	//    Either way the terminal line is emitted exactly once.
	//
	// ⛔⛔ THE `!bAnyHoldActive` TERM IS A FIX, NOT A RESTATEMENT, and it was
	// missing while this comment already claimed the behaviour. The condition was
	// `NextBeatIndex >= Script.Num()` alone, which means "every ONSET has fired" -
	// and says nothing about a hold that is still RUNNING. So the moment a
	// script's last onset fired, the block below closed every live hold.
	//
	// MEASURED, in this project's own suite, two failures with one cause:
	//   * NightWithGrandpa.GNVerbDriver.HoldReappliesMovementEveryTick expected 10
	//     re-applications over a 1 s hold and measured 2.
	//   * NightWithGrandpa.GNVerbDriver.CrouchIsAssertedPositively asserted
	//     `IsFlashlightOn()` after a HoldFlashlight onset and read FALSE.
	// Both are the same instant: EndBeat runs `OppositeOf(HoldFlashlight)` and
	// that is ReleaseFlashlight, so it called `SetFlashlight(false)` on the very
	// tick the torch was switched on, and reset ChannelHoldTicks to 0 before the
	// count could be folded.
	//
	// ⛔ AND IT WAS NOT COSMETIC FOR THE SHIPPED SCRIPT. The default park night
	// ends with `Listen` at t=120, duration 4 - a HOLD. Its Listen beat therefore
	// lasted ONE advance instead of four seconds, and the same truncation would
	// have killed the torch hold at t=10..115, which is the entire battery-drain
	// receipt the header's correction (a) reasons about. A receipt that says
	// "105 s of torch" while the driver switched it off after one frame is exactly
	// the failure this class was written to end.
	//
	// A hold still active here has NOT elapsed: step 2 above already closed every
	// hold whose window has passed, so anything left is mid-hold and must survive
	// to its own duration.
	bool bAnyHoldActive = false;
	for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
	{
		if (ActiveHoldBeatByChannel[Channel] != INDEX_NONE)
		{
			bAnyHoldActive = true;
			break;
		}
	}
	const bool bAllOnsetsFired = (NextBeatIndex >= Script.Num());

	if (!bFinished
		&& (ScriptTimeSeconds >= NightDurationSeconds
			|| (bAllOnsetsFired && !bAnyHoldActive)))
	{
		// Any hold still running at the end is closed explicitly, so no record is
		// left with a HoldTicks count that was never folded in. Reachable only on
		// the NightDurationSeconds branch now - which is the point: at the night
		// end a hold is genuinely being cut short, and it is logged as closed.
		for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
		{
			const int32 Active = ActiveHoldBeatByChannel[Channel];
			if (Active != INDEX_NONE)
			{
				EndBeat(Active, ScriptTimeSeconds);
			}
		}
		bFinished = true;
		EmitFinishedLine();
	}
}

// ===========================================================================
// Beat application
// ===========================================================================

int32 AGNVerbDriver::ChannelOf(EGNVerbDriverVerb Verb)
{
	switch (Verb)
	{
	case EGNVerbDriverVerb::Walk:
	case EGNVerbDriverVerb::StopWalk:          return 0;
	case EGNVerbDriverVerb::Crouch:
	case EGNVerbDriverVerb::UnCrouch:          return 1;
	case EGNVerbDriverVerb::Sprint:
	case EGNVerbDriverVerb::StopSprint:        return 2;
	case EGNVerbDriverVerb::Peek:
	case EGNVerbDriverVerb::StopPeek:          return 3;
	case EGNVerbDriverVerb::Listen:
	case EGNVerbDriverVerb::StopListen:        return 4;
	case EGNVerbDriverVerb::HoldFlashlight:
	case EGNVerbDriverVerb::ReleaseFlashlight: return 5;
	case EGNVerbDriverVerb::Hide:
	case EGNVerbDriverVerb::Unhide:            return 6;
	case EGNVerbDriverVerb::HoldBreath:
	case EGNVerbDriverVerb::ReleaseBreath:     return 7;
	default:                                    return INDEX_NONE;
	}
}

bool AGNVerbDriver::IsHoldVerb(EGNVerbDriverVerb Verb)
{
	switch (Verb)
	{
	case EGNVerbDriverVerb::Walk:
	case EGNVerbDriverVerb::Crouch:
	case EGNVerbDriverVerb::Sprint:
	case EGNVerbDriverVerb::Peek:
	case EGNVerbDriverVerb::Listen:
	case EGNVerbDriverVerb::HoldFlashlight:
	case EGNVerbDriverVerb::Hide:
	case EGNVerbDriverVerb::HoldBreath:
		return true;
	default:
		return false;
	}
}

EGNVerbDriverVerb AGNVerbDriver::OppositeOf(EGNVerbDriverVerb Verb)
{
	switch (Verb)
	{
	case EGNVerbDriverVerb::Walk:              return EGNVerbDriverVerb::StopWalk;
	case EGNVerbDriverVerb::Crouch:            return EGNVerbDriverVerb::UnCrouch;
	case EGNVerbDriverVerb::Sprint:            return EGNVerbDriverVerb::StopSprint;
	case EGNVerbDriverVerb::Peek:              return EGNVerbDriverVerb::StopPeek;
	case EGNVerbDriverVerb::Listen:            return EGNVerbDriverVerb::StopListen;
	case EGNVerbDriverVerb::HoldFlashlight:    return EGNVerbDriverVerb::ReleaseFlashlight;
	case EGNVerbDriverVerb::Hide:              return EGNVerbDriverVerb::Unhide;
	case EGNVerbDriverVerb::HoldBreath:        return EGNVerbDriverVerb::ReleaseBreath;
	default:                                    return EGNVerbDriverVerb::None;
	}
}

float AGNVerbDriver::ResolveExpectedLoudness(AGNCharacter& Pawn, EGNVerbDriverVerb Verb,
	bool& bOutLogsNoise) const
{
	bOutLogsNoise = false;

	switch (Verb)
	{
	case EGNVerbDriverVerb::Jump:
		// A PREDICTION OF THE LANDING, not an emission of the jump: the jump itself
		// makes no noise, and 0.9 (`GetLandingNoiseLoudness()`,
		// GNCharacter.h:1702) fires later in `Landed()` - or not at all within the
		// night on a jump that never comes down inside it. The product logs nothing
		// for a landing either: it goes through MakeNoiseForAI (GNCharacter.cpp:
		// 2279-2282), whose only observable is the threat state it causes
		// (GNThreat.cpp:1610). RV10-F8: documented as a prediction, kept as the
		// pawn's own getter so the number still has exactly one owner.
		return Pawn.GetLandingNoiseLoudness();

	case EGNVerbDriverVerb::Walk:
	case EGNVerbDriverVerb::StopWalk:
		// 0.55 (GNCharacter.h:1677). The ONLY emitter in this game that writes a
		// line of its own: `chase noise gait=%s loudness=%.4f` at :2269.
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(false, false);

	case EGNVerbDriverVerb::Crouch:
	case EGNVerbDriverVerb::UnCrouch:
		// 0.55 * 0.45 = 0.2475 (the crouch multiplier, GNCharacter.h:1681) - the
		// loudness of a CROUCHED FOOTSTEP, not of pressing crouch. The press emits
		// nothing; the next footstep does. Below the stalk threshold, which is the
		// correct and intended result. `bOutLogsNoise` means MAY: the product's
		// `chase noise gait=` line additionally needs a loudness change and a 100 cm
		// cooldown (RV10-F8).
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(false, true);

	case EGNVerbDriverVerb::Sprint:
	case EGNVerbDriverVerb::StopSprint:
		// THE ARBITRATED FIGURE, not the multiplier. `GetGaitNoiseLoudness(true,
		// false)` returns 0.55 x 3.0 = 1.65 unconditionally, but the product emits
		// `bSprintActive ? sprint : walk` - the chase gate and stamina decide per
		// frame (GNCharacter.cpp:697-703 arbitration; the emit path reads the same
		// flag at :2248-2249). A sprint beat outside a chase therefore used to record
		// `noise_loudness=1.6500 audible_cm=6600` while the pawn was actually
		// emitting 0.55 / 2200 cm (RV10-F8). `IsChaseSprintActive()` is the
		// product's own arbitration result - the same readback the sprint record
		// uses - so the receipt now quotes what the pawn would emit on this frame.
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(Pawn.IsChaseSprintActive(), false);

	case EGNVerbDriverVerb::HoldFlashlight:
		// 0, AND THAT IS THE HONEST ANSWER, not a missing one.
		//
		// The dying-torch noise is DyingFlashlightNoiseLoudness 0.35
		// (GNCharacter.h:1142), emitted at :2193 once `bFlickering` is true -
		// and `bFlickering` (:2143) requires the band to be Low or Critical,
		// which needs FlashlightBatterySeconds < 0.20 * 480 = 96, i.e. 480 - 96 =
		// 384 s of burn from full at 1.0/s. The night is 6 * 80 = 480 s
		// (GrandpaNightGameMode.h:516), so a torch held from t=0 does reach the band
		// at t=384 - but THIS BEAT ends at 375 units, 279 s short of it. Quoting
		// 0.35 here would be quoting a state this verb never holds. See the
		// header's correction (a).
		return 0.0f;

	case EGNVerbDriverVerb::Hide:
		// THE QUIET BREATH, and it is the same "MAY" as Crouch: entering cover
		// emits nothing on the entry frame, and while hidden the pawn breathes
		// once per `BreathNoiseIntervalSeconds` at the latched loudness
		// (GNCharacter.cpp:897-910). Read off the pawn's own latch, so a hide
		// that was refused records 0 - the honest answer for a verb that did
		// not happen. `bOutLogsNoise` stays false because the product writes no
		// line for the quiet breath; only the FORCED EXHALE logs one, and that
		// is not this verb.
		return Pawn.GetHideBreathLoudness();

	case EGNVerbDriverVerb::HoldBreath:
		// 0 WHILE HELD, and that IS the verb: holding your breath is silence.
		// The forced exhale at pool-empty is a FAILURE that fires only if the
		// hold runs its full 5.0 s at the defaults, so quoting
		// `StalkHearingThreshold` here would quote a noise the verb does not
		// promise - unlike Jump, whose landing is inevitable and is therefore
		// predicted above.
		return 0.0f;

	default:
		// Peek, Listen, ToggleFlashlight, ReleaseFlashlight, Unhide,
		// ReleaseBreath, Wait, None: none of them emits a noise event. A
		// voluntary release is silent by design (GNCharacter.cpp:2172-2175),
		// and peek/listen spend battery and stamina respectively - neither
		// reaches the AI at all.
		return 0.0f;
	}
}

bool AGNVerbDriver::ReadBackState(AGNCharacter& Pawn, EGNVerbDriverVerb Verb) const
{
	switch (Verb)
	{
	case EGNVerbDriverVerb::Jump:
	{
		// INTENT, because intent is the only thing a synchronous read can observe.
		// `ACharacter::Jump()` sets `bPressedJump` and resets `JumpKeyHoldTime`
		// (Character.cpp:1565-1569); the transition to MOVE_Falling happens later,
		// in `CheckJumpInput` -> `CharacterMovement->DoJump` on the movement update
		// (Character.cpp:1582-1613). Reading `MovementMode == MOVE_Falling` in the
		// same call stack could therefore never see the jump it had just requested:
		// it read 0 on every successful jump and 1 on a jump pressed while already
		// falling, i.e. wrong in both directions (RV10-F1). `bPressedJump` is public
		// (Character.h:655-657).
		//
		// What the field therefore means for Jump: "the pawn accepted the request".
		// CanJump is checked later, by CheckJumpInput; a jump refused there clears
		// the flag on the following input clear (Character.cpp:1616-1629), so the
		// OUTCOME has to be judged from a later record or from world position, not
		// from this one.
		return Pawn.bPressedJump != 0;
	}

	case EGNVerbDriverVerb::ToggleFlashlight:
	case EGNVerbDriverVerb::HoldFlashlight:
		return Pawn.IsFlashlightOn();

	case EGNVerbDriverVerb::ReleaseFlashlight:
		return !Pawn.IsFlashlightOn();

	case EGNVerbDriverVerb::Walk:
		// The pending input vector is exactly what AddMovementInput accumulates
		// into and what consumes it each frame (Pawn.h:499, :509, :530), so a
		// non-zero pending vector is a direct observation that the input was
		// ACCEPTED - which is the thing a one-shot call silently fails to do.
		return Pawn.GetPendingMovementInputVector().SizeSquared() > 0.0f;

	case EGNVerbDriverVerb::StopWalk:
		return Pawn.GetPendingMovementInputVector().SizeSquared() <= 0.0f;

	case EGNVerbDriverVerb::Crouch:
		return Pawn.IsCrouched();

	case EGNVerbDriverVerb::UnCrouch:
		return !Pawn.IsCrouched();

	// IsChaseSprintActive() is the product's own arbitration result, not the
	// driver's intent: it is false when the chase gate is shut or stamina is out,
	// which is exactly what a receipt needs to be told.
	case EGNVerbDriverVerb::Sprint:
		return Pawn.IsChaseSprintActive();

	case EGNVerbDriverVerb::StopSprint:
		return !Pawn.IsChaseSprintActive();

	case EGNVerbDriverVerb::Peek:
		return Pawn.IsPeeking();

	case EGNVerbDriverVerb::StopPeek:
		return !Pawn.IsPeeking();

	case EGNVerbDriverVerb::Listen:
		return Pawn.IsListening();

	case EGNVerbDriverVerb::StopListen:
		return !Pawn.IsListening();

	// The DEFEND verbs read the pawn's own state, so a refused call - a hide
	// with no volume in range, a breath hold outside cover or below the
	// minimum pool - records 0 and the receipt names the refusal rather than
	// echoing the request. Same rule as Jump's "the pawn accepted the request".
	case EGNVerbDriverVerb::Hide:
		return Pawn.IsHiding();

	case EGNVerbDriverVerb::Unhide:
		return !Pawn.IsHiding();

	case EGNVerbDriverVerb::HoldBreath:
		return Pawn.IsHoldingBreath();

	case EGNVerbDriverVerb::ReleaseBreath:
		return !Pawn.IsHoldingBreath();

	default:
		return false;
	}
}

void AGNVerbDriver::BeginBeat(int32 BeatIndex, float AtScriptSeconds)
{
	AGNCharacter* const Pawn = ResolvePawn();
	if (Pawn == nullptr || !Script.IsValidIndex(BeatIndex))
	{
		// Cannot happen through AdvanceScriptTo, which resolves the pawn first and
		// bounds the index. Logged rather than returned silently so that if it ever
		// does happen, the receipt says the driver was at fault.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] verbdriver REFUSED beat=%d reason=could-not-begin "
				 "(pawn=%d valid=%d)"),
			BeatIndex, Pawn != nullptr ? 1 : 0, Script.IsValidIndex(BeatIndex) ? 1 : 0);
		return;
	}

	const FGNVerbDriverBeat& Row = Script[BeatIndex];
	const int32 Channel = ChannelOf(Row.Verb);
	const bool bOnSide = IsHoldVerb(Row.Verb);

	// A HOLD-CHANNEL ROW WITH NO DURATION IS AN INSTANT, NOT A LATCH (RV10-F5).
	// The schema at the top of the header says `DurationSeconds <= 0` is INSTANT,
	// and a `Crouch`/`Walk`/`HoldFlashlight`/`Hide`/`HoldBreath` row left at the
	// default 0 used to
	// become the active hold regardless: expiry requires a positive duration and
	// the terminal condition waits on `bAnyHoldActive`, so one such row kept its
	// verb applied for the rest of the night and delayed `verbdriver FINISHED` to
	// the night's end - while the beat recorded `hold=1` and a growing tick count
	// that reads like a legitimate hold. The row now fires its "on" side once and
	// never arms a channel.
	const bool bInstantHoldRow = bOnSide && Row.DurationSeconds <= 0.0f;

	// A hold-channel row arrives here for BOTH sides. An explicit `StopWalk` row
	// is a request to close whatever is running on that channel; it does NOT get
	// a result of its own, because the hold it closes already has one and two
	// records for one physical action is a receipt that over-counts.
	if (Channel != INDEX_NONE && !bOnSide)
	{
		const int32 Active = ActiveHoldBeatByChannel[Channel];
		if (Active != INDEX_NONE)
		{
			EndBeat(Active, AtScriptSeconds);
		}
		else
		{
			// Nothing was running, and the row STILL APPLIES ITS OFF SIDE. A
			// `StopSprint`/`UnCrouch`/`StopPeek`/`StopListen`/`ReleaseFlashlight`/
			// `Unhide`/`ReleaseBreath` row
			// is an explicit request to put the pawn in the off state; recording it
			// without the call left an externally latched state untouched while the
			// log claimed the stop (RV10-F2). Recorded AFTER the call so
			// `state_readback` is read with the off side already live. "I asked to
			// stop walking and nothing was walking" is still recorded rather than
			// swallowed.
			ApplyOffSideVerb(*Pawn, Row.Verb);
			RecordBeat(BeatIndex, AtScriptSeconds, false);
		}
		return;
	}

	if (Channel != INDEX_NONE && !bInstantHoldRow)
	{
		// A new hold on an occupied channel replaces the old one. Two overlapping
		// `Walk` rows are a table bug, and silently letting both run would leave
		// two records for one channel and a `HoldTicks` split across both.
		const int32 Active = ActiveHoldBeatByChannel[Channel];
		if (Active != INDEX_NONE)
		{
			EndBeat(Active, AtScriptSeconds);
		}
		ActiveHoldBeatByChannel[Channel] = BeatIndex;
		ChannelHoldTicks[Channel] = 0;
	}

	// ---- apply the verb. One call per verb, on the public API, nothing else. --
	switch (Row.Verb)
	{
	case EGNVerbDriverVerb::Jump:
		Pawn->Jump();
		break;
	case EGNVerbDriverVerb::ToggleFlashlight:
		Pawn->SetFlashlight(!Pawn->IsFlashlightOn());
		break;
	case EGNVerbDriverVerb::Crouch:
		Pawn->Crouch();
		break;
	case EGNVerbDriverVerb::UnCrouch:
		Pawn->UnCrouch();
		break;
	case EGNVerbDriverVerb::Sprint:
		Pawn->SetSprintHeld(true);
		break;
	case EGNVerbDriverVerb::StopSprint:
		Pawn->SetSprintHeld(false);
		break;
	case EGNVerbDriverVerb::Peek:
		Pawn->SetPeeking(true);
		break;
	case EGNVerbDriverVerb::StopPeek:
		Pawn->SetPeeking(false);
		break;
	case EGNVerbDriverVerb::Listen:
		Pawn->SetListening(true);
		break;
	case EGNVerbDriverVerb::StopListen:
		Pawn->SetListening(false);
		break;
	case EGNVerbDriverVerb::HoldFlashlight:
		Pawn->SetFlashlight(true);
		break;
	case EGNVerbDriverVerb::ReleaseFlashlight:
		Pawn->SetFlashlight(false);
		break;
	case EGNVerbDriverVerb::Hide:
		Pawn->SetHiding(true);
		break;
	case EGNVerbDriverVerb::Unhide:
		Pawn->SetHiding(false);
		break;
	case EGNVerbDriverVerb::HoldBreath:
		Pawn->SetHoldingBreath(true);
		break;
	case EGNVerbDriverVerb::ReleaseBreath:
		Pawn->SetHoldingBreath(false);
		break;
	case EGNVerbDriverVerb::Walk:
		// No call here on purpose. Movement is applied by ReapplyActiveHolds on the
		// same tick, and only THERE, because a one-shot AddMovementInput is exactly
		// the defect this design exists to avoid. A zero-duration `Walk` row is
		// therefore a record with no movement: it arms no channel, and a one-shot
		// shove is precisely what `ReapplyActiveHolds` exists to replace.
		break;
	case EGNVerbDriverVerb::None:
	case EGNVerbDriverVerb::Wait:
		break;
	default:
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] verbdriver REFUSED beat=%d reason=unhandled-verb value=%d"),
			BeatIndex, static_cast<int32>(Row.Verb));
		break;
	}

	// Re-assert BEFORE the record is written, so a hold's `bStateReadBack` is read
	// with this beat's own contribution already live. Without this, a `Walk`
	// onset would record `state_readback=0` - movement input has not been added
	// yet - and the receipt would say the verb did nothing when it did.
	ReapplyActiveHolds();

	// CONTAINMENT, HERE AND NOT ONLY IN AdvanceScriptTo, because this is the only
	// place the causal verb is known. `EnforceFloorGuard` reads `LastAppliedVerb`,
	// which `RecordBeat` sets - and `RecordBeat` runs on the line below, AFTER this
	// guard. So the attribution is set here, explicitly, from this beat's own row,
	// rather than inherited from whatever fired last.
	LastAppliedVerb = Row.Verb;
	LastAppliedBeatIndex = BeatIndex;
	LastAppliedLabel = Row.Label;
	EnforceFloorGuard(*Pawn, TEXT("beat"));

	RecordBeat(BeatIndex, AtScriptSeconds, bOnSide && !bInstantHoldRow);
}

void AGNVerbDriver::EndBeat(int32 ScriptBeatIndex, float AtScriptSeconds)
{
	if (!Script.IsValidIndex(ScriptBeatIndex))
	{
		return;
	}

	const FGNVerbDriverBeat& Row = Script[ScriptBeatIndex];
	const int32 Channel = ChannelOf(Row.Verb);
	if (Channel == INDEX_NONE || ActiveHoldBeatByChannel[Channel] != ScriptBeatIndex)
	{
		// Already closed, or this row was never the active hold on its channel.
		// The expected path when a duration expiry and an explicit `Stop*` row
		// name the same close, so it is silent by design rather than by omission.
		return;
	}

	AGNCharacter* const Pawn = ResolvePawn();
	ActiveHoldBeatByChannel[Channel] = INDEX_NONE;
	const int32 Ticks = ChannelHoldTicks[Channel];
	ChannelHoldTicks[Channel] = 0;

	if (Pawn == nullptr)
	{
		return;
	}

	// ---- the off side. Shared with BeginBeat's explicit-Stop arm, so the two
	// ---- paths that can release a verb can never apply different calls.
	ApplyOffSideVerb(*Pawn, OppositeOf(Row.Verb));

	const bool bReadBack = ReadBackState(*Pawn, OppositeOf(Row.Verb));

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] verbdriver beat=%d closed verb=%s label=%s t_script=%.2f "
			 "held_ticks=%d state_readback=%d battery=%.2f/%.2f"),
		ScriptBeatIndex,
		GNVerbDriverPrivate::VerbName(Row.Verb),
		*Row.Label.ToString(),
		AtScriptSeconds,
		Ticks,
		bReadBack ? 1 : 0,
		Pawn->GetFlashlightBatterySeconds(),
		Pawn->GetFlashlightBatteryCapacity());

	// Fold the hold's tick count into the record BeginBeat wrote.
	//
	// ONLY HoldTicks and the charge are folded. `bStateReadBack` is deliberately
	// NOT overwritten with the close-time predicate: this record describes what
	// the verb did WHILE IT WAS RUNNING, and `StopWalk`'s predicate ("no pending
	// input") is the state after it stopped. The close-time reading is on the
	// `closed` log line above, where it belongs.
	for (int32 Index = BeatResults.Num() - 1; Index >= 0; --Index)
	{
		if (BeatResults[Index].BeatIndex == ScriptBeatIndex && BeatResults[Index].bHoldVerb)
		{
			BeatResults[Index].HoldTicks = Ticks;
			BeatResults[Index].BatteryNormalized = Pawn->GetFlashlightBatteryNormalized();
			break;
		}
	}
}

void AGNVerbDriver::ApplyOffSideVerb(AGNCharacter& Pawn, EGNVerbDriverVerb Verb)
{
	// THE ONE PLACE an "off" side is applied, called from EndBeat (a hold's
	// documented release) and from BeginBeat's explicit-Stop arm (a Stop* row with
	// no hold running). Keeping the switch in one function is what stops those two
	// paths from drifting apart: RV10-F2 existed because EndBeat had the switch
	// and the no-active-hold arm had nothing, so an explicit `StopSprint` recorded
	// a beat and left the key latched.
	//
	// Movement needs no call: `AddMovementInput` accumulates into a pending vector
	// the movement component consumes and clears every frame (Pawn.h:499 / :530),
	// so ceasing to add IS the release. There is no call that means "stop", and
	// inventing one would be a second way to do what stopping already does.
	switch (Verb)
	{
	case EGNVerbDriverVerb::StopSprint:
		Pawn.SetSprintHeld(false);
		break;
	case EGNVerbDriverVerb::StopPeek:
		Pawn.SetPeeking(false);
		break;
	case EGNVerbDriverVerb::StopListen:
		Pawn.SetListening(false);
		break;
	case EGNVerbDriverVerb::ReleaseFlashlight:
		Pawn.SetFlashlight(false);
		break;
	case EGNVerbDriverVerb::Unhide:
		Pawn.SetHiding(false);
		break;
	case EGNVerbDriverVerb::ReleaseBreath:
		Pawn.SetHoldingBreath(false);
		break;
	case EGNVerbDriverVerb::UnCrouch:
		Pawn.UnCrouch();
		break;
	default:
		// StopWalk, and any non-hold verb a caller could name: nothing to release.
		break;
	}
}

void AGNVerbDriver::ReleaseActiveHolds(float AtScriptSeconds)
{
	for (int32 Channel = 0; Channel < ChannelCount; ++Channel)
	{
		const int32 Active = ActiveHoldBeatByChannel[Channel];
		if (Active != INDEX_NONE)
		{
			// EndBeat applies the off side, logs the `closed` line, folds the tick
			// count into the record and clears the channel. It validates the index
			// and returns silently if the script has already been replaced.
			EndBeat(Active, AtScriptSeconds);
		}
	}
}

void AGNVerbDriver::RecordBeat(int32 BeatIndex, float AtScriptSeconds, bool bHoldVerb)
{
	AGNCharacter* const Pawn = ResolvePawn();
	if (Pawn == nullptr || !Script.IsValidIndex(BeatIndex))
	{
		return;
	}

	const FGNVerbDriverBeat& Row = Script[BeatIndex];

	FGNVerbDriverBeatResult Result;
	Result.BeatIndex = BeatIndex;
	Result.Verb = Row.Verb;
	Result.Label = Row.Label;
	Result.StartTimeSeconds = Row.StartTimeSeconds;
	Result.DurationSeconds = Row.DurationSeconds;
	Result.AppliedAtScriptSeconds = AtScriptSeconds;
	Result.AppliedAtWorldSeconds = (GetWorld() != nullptr)
		? GetWorld()->GetTimeSeconds()
		: 0.0f;
	Result.bHoldVerb = bHoldVerb;
	Result.bStateReadBack = ReadBackState(*Pawn, Row.Verb);
	Result.HoldTicks = 0;
	Result.NoiseLoudness = ResolveExpectedLoudness(*Pawn, Row.Verb, Result.bProductLogsNoise);
	Result.AudibleRadiusCm = Result.NoiseLoudness * GetDefault<AGNThreat>()->HearingRange;
	Result.BatteryNormalized = Pawn->GetFlashlightBatteryNormalized();

	// Attribution for the containment trip line, and set HERE as well as in
	// BeginBeat so that a record written by any other path still leaves the driver
	// knowing which verb was last pressed. Cheap, and it removes a whole class of
	// "the log blamed the wrong verb" report.
	LastAppliedVerb = Row.Verb;
	LastAppliedBeatIndex = BeatIndex;
	LastAppliedLabel = Row.Label;

	BeatResults.Add(Result);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] verbdriver beat=%d verb=%s label=%s t_script=%.2f t_world=%.2f "
			 "authored=%.2f hold=%d dur=%.2f state_readback=%d noise_loudness=%.4f "
			 "audible_cm=%.0f product_logs_noise=%d battery=%.2f/%.2f"),
		BeatResults.Num() - 1,
		GNVerbDriverPrivate::VerbName(Row.Verb),
		*Row.Label.ToString(),
		AtScriptSeconds,
		Result.AppliedAtWorldSeconds,
		Row.StartTimeSeconds,
		bHoldVerb ? 1 : 0,
		Row.DurationSeconds,
		Result.bStateReadBack ? 1 : 0,
		Result.NoiseLoudness,
		Result.AudibleRadiusCm,
		Result.bProductLogsNoise ? 1 : 0,
		Pawn->GetFlashlightBatterySeconds(),
		Pawn->GetFlashlightBatteryCapacity());
}

void AGNVerbDriver::ReapplyActiveHolds()
{
	AGNCharacter* const Pawn = ResolvePawn();
	if (Pawn == nullptr)
	{
		return;
	}

	// Movement. The one channel that genuinely must be re-asserted every tick:
	// AddMovementInput accumulates into a pending vector that the movement
	// component consumes and clears each frame (Pawn.h:499 / :530), so a one-shot
	// call accelerates the pawn once and then coasts - and a coasting pawn never
	// crosses the 120 cm gate at GNCharacter.cpp:517-518, never emits a footstep,
	// and produces a night that looks like a broken driver rather than a broken
	// game. THIS IS THE WHOLE REASON A DURATION EXISTS IN THE SCHEMA.
	//
	// ⛔⛔ AND THIS IS THE LINE THAT WALKED THE PAWN OFF THE EDGE OF THE WORLD.
	// Unguarded, it was `AddMovementInput(GetActorForwardVector(), 1.0f)` re-asserted
	// every tick with no distance bound, no floor probe, no steering and no
	// containment, against a forward vector pinned to the spawn yaw - which is why
	// Y reads 4400 at every one of the four samples in the header's evidence while
	// X runs monotonically to -27251 and Z to -427516. Read the header's section
	// before changing the arithmetic here; the three branches below are the whole
	// difference between that and a pawn that stops at the rim.
	if (ActiveHoldBeatByChannel[0] != INDEX_NONE)
	{
		bool bAddInput = true;

		if (bMovementSuppressed)
		{
			// Already reported in EnforceFloorGuard, once, with the reason. Nothing
			// to add per tick. The counters are deliberately NOT incremented: a
			// suppressed tick is not a re-application, and a receipt that counted it
			// would be claiming movement evidence the run did not produce.
			bAddInput = false;
		}
		else if (!bFloorProbeArmed)
		{
			// ⛔ THE COMPROMISE, and it is stated here rather than in a comment
			// somewhere else because it is the one thing a reviewer should reject
			// if they disagree. The probe cannot conclude anything in a world where
			// no floor has ever been found, and this branch ADDS THE INPUT ANYWAY.
			//
			// The alternative - refuse to move on absence of evidence - is a driver
			// that cannot run anywhere: not in a headless fixture (this module's own
			// tests build one with no geometry), and not in a real level before its
			// first grounded sample. It would also break
			// `HoldReappliesMovementEveryTick`, whose comment at
			// Tests/GNVerbDriverTests.cpp:795-811 states the design being tested:
			// "nothing consumes the vector in a headless world, so a re-applied hold
			// leaves it accumulated and non-zero". That test is the specification
			// and it is not being weakened to get green here - the guarantee has been
			// moved onto the arm-agnostic half, which is `EnforceFloorGuard`.
			//
			// Not silent, though: the first tick that reaches this branch says so.
			if (!bLoggedProbeUnarmed)
			{
				bLoggedProbeUnarmed = true;
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] verbdriver floor probe NOT ARMED - no floor has been found "
						 "under the pawn, so the ahead-probe cannot refuse anything and "
						 "movement input is unshaped. The PAWN_BELOW_FLOOR guard is armed "
						 "regardless and is what makes leaving the world impossible"));
			}
		}
		else if (!ProbeFloorAhead(*Pawn))
		{
			// ⛔ THE ROOT FIX. There is no floor in front of the pawn, so this tick
			// adds no input. The pawn is already at the rim and decelerates to a
			// stop on it; it is not launched over. This is a clamp against a floor
			// trace and explicitly NOT "pick a safer path" - the driver never turns
			// the pawn, because steering is pathfinding and the driver's job is to
			// press verbs, not to route.
			++FloorProbeBlocks;
			bAddInput = false;

			if (FloorProbeBlocks == 1)
			{
				// The first one in full, because it is the one that says WHERE the
				// rim is. The count carries the rest.
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] verbdriver movement blocked floor_ahead=0 "
						 "probe_ahead=%.1fcm loc=(%.1f,%.1f,%.1f) fwd=(%.2f,%.2f,%.2f) "
						 "blocks=%d - the pawn is at a rim and will decelerate instead of "
						 "walking off it"),
					FloorProbeAheadCm,
					Pawn->GetActorLocation().X, Pawn->GetActorLocation().Y,
					Pawn->GetActorLocation().Z,
					Pawn->GetActorForwardVector().X, Pawn->GetActorForwardVector().Y,
					Pawn->GetActorForwardVector().Z,
					FloorProbeBlocks);
			}
		}

		if (bAddInput)
		{
			Pawn->AddMovementInput(Pawn->GetActorForwardVector(), 1.0f);
			++ChannelHoldTicks[0];
			++MovementHoldTicks;
		}
	}

	// Sprint. `SetSprintHeld` only records that the key is down (:495) and is
	// arbitrated per frame by `UpdateSprint` (:320), so re-asserting it every
	// tick is exactly what holding LeftShift does - and it is what keeps the verb
	// honest across a chase gate that opens and closes mid-hold.
	if (ActiveHoldBeatByChannel[2] != INDEX_NONE)
	{
		Pawn->SetSprintHeld(true);
		++ChannelHoldTicks[2];
	}

	// Crouch, Peek, Listen, Flashlight, Hide and HoldBreath are deliberately NOT
	// re-asserted. They are latched state setters whose effect persists until
	// something changes it, so a second call per frame would be a redundant
	// write at best - and for Peek and Listen, a repeated `SetPeeking(true)`
	// would extend nothing while adding a second refusal path to reason about.
	// The same holds twice over for the two DEFEND verbs: a repeated
	// `SetHoldingBreath(true)` would be silently swallowed by its idempotency
	// guard, and a repeated `SetHiding(true)` likewise.
	//
	// The function therefore takes no clock: nothing here reads one, and the old
	// `(void)AtScriptSeconds` parameter was dressing around a parameter that had
	// no reader (RV10-F15).
}

float AGNVerbDriver::GetBatteryChargeSeconds() const
{
	return (TargetPawn != nullptr)
		? TargetPawn->GetFlashlightBatterySeconds()
		: -1.0f;
}

// ===========================================================================
// CONTAINMENT - the pawn must not leave the world
// ===========================================================================
//
// READ THE HEADER'S "THE PAWN MUST NOT LEAVE THE WORLD" SECTION FIRST. It carries
// the measurement (four player transforms, Y constant at 4400 across 435 km of Z)
// and the arithmetic that identifies the mechanism as this class's own unbounded
// `AddMovementInput` rather than a `SetActorLocation`, a `MoveTo` or a bad target
// point - none of which this file contains.

bool AGNVerbDriver::TraceFloorBelow(const UWorld& World, const FVector& At, float& OutFloorZ) const
{
	OutFloorZ = 0.0f;

	const FVector Start = At + FVector(0.0f, 0.0f, FloorProbeUpCm);
	const FVector End = At - FVector(0.0f, 0.0f, FloorProbeDownCm);

	FCollisionQueryParams Query(FName(TEXT("GNVerbDriverFloorProbe")),
		/*bInTraceComplex=*/false);

	// The pawn itself must not be its own floor. A character capsule blocks
	// Visibility, so without this the trace started just above the pawn would find
	// the pawn and every level would look like solid ground - a probe that cannot
	// fail is not a probe.
	//
	// `TargetPawn` and not `ResolvePawn()`: this function is `const` and
	// `ResolvePawn` is not, and resolving here would also have the tick mutate the
	// pawn pointer as a side effect of a measurement.
	Query.AddIgnoredActor(this);
	if (TargetPawn != nullptr)
	{
		Query.AddIgnoredActor(TargetPawn);
	}

	FHitResult Hit;
	if (!World.LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Query))
	{
		return false;
	}

	// `static_cast` and not a bare assignment, because `FVector` is `FVector3d` in
	// UE5 and `Hit.ImpactPoint.Z` is a `double` being narrowed into a `float&`. The
	// project builds with a strict warning policy, and C4244 on a reference
	// assignment is exactly the kind of thing that turns a green build red for a
	// reason nobody is looking at.
	OutFloorZ = static_cast<float>(Hit.ImpactPoint.Z);
	return true;
}

bool AGNVerbDriver::ProbeFloorAhead(const AGNCharacter& Pawn) const
{
	const UWorld* const World = Pawn.GetWorld();
	if (World == nullptr)
	{
		return false;
	}

	// Normalised and horizontal on purpose. `GetActorForwardVector()` is the full
	// 3D vector, so on any pitch or roll it has a Z component and the probe point
	// would sit above or below the pawn's own level - a driver that measures the
	// floor ahead from the wrong height.
	const FVector Forward = Pawn.GetActorForwardVector().GetSafeNormal2D();
	if (Forward.IsNearlyZero())
	{
		// Refuse rather than guess a direction. A pawn with no horizontal forward
		// has no "ahead" to probe, and reporting "no floor" for it would stop the
		// driver moving a pawn that is standing on perfectly good ground.
		return true;
	}

	float FloorZFound = 0.0f;
	return TraceFloorBelow(*World, Pawn.GetActorLocation() + Forward * FloorProbeAheadCm, FloorZFound);
}

bool AGNVerbDriver::EnforceFloorGuard(AGNCharacter& Pawn, const TCHAR* Phase)
{
	const FVector Location = Pawn.GetActorLocation();
	const FRotator Rotation = Pawn.GetActorRotation();
	UCharacterMovementComponent* const Move = Pawn.GetCharacterMovement();

	// `IsFalling()` and not `MovementMode == MOVE_Falling`. The old comment here
	// said MovementMode was not exposed, which is false - it is public
	// (CharacterMovementComponent.h:230) - and the line it cited in GNCharacter.cpp
	// is camera-blend code. IsFalling() is still the right call, for a different
	// reason: it is also true for custom falling modes that do not report
	// MOVE_Falling, which is the question the guard actually asks (RV10-F13).
	const bool bFalling = (Move != nullptr) && Move->IsFalling();

	const UWorld* const World = GetWorld();

	// One trace serves both halves: the datum needs to know whether the pawn is
	// standing on something, and the prevention probe needs to know whether there
	// is a floor at all. Asking once and reusing the answer keeps the guard and the
	// probe from disagreeing about the same world on the same tick.
	float ProbedFloorZ = 0.0f;
	const bool bFloorUnderPawn = (World != nullptr)
		&& TraceFloorBelow(*World, Location, ProbedFloorZ);

	// ---- arm the prevention half ------------------------------------------------
	//
	// Separate from the datum below and deliberately NOT nested inside it: the probe
	// must still be able to arm on a tick when the datum is already latched, because
	// a pawn may spawn airborne and only find ground a frame later.
	if (!bFloorProbeArmed && bFloorUnderPawn)
	{
		bFloorProbeArmed = true;
		// The counterpart to `floor probe NOT ARMED`. A reader who sees one of these
		// two lines knows which half of the containment is doing the work, and the
		// gap between the floor and the pawn's origin is the capsule half-height -
		// printed so that assumption is checked rather than inherited.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] verbdriver floor probe ARMED floor_z=%.1f pawn_origin_z=%.1f "
				 "gap=%.1fcm - movement input is now gated on a floor %.1fcm ahead"),
			ProbedFloorZ, Location.Z, Location.Z - ProbedFloorZ, FloorProbeAheadCm);
	}

	// ---- latch the datum, ONCE --------------------------------------------------
	//
	// ⛔ AND THEN FREEZE IT. That is the whole safety property, and it was arrived at
	// by being wrong first: an earlier version re-followed the pawn's Z on every
	// grounded sample, and a pawn that is off the world but NOT in MOVE_Falling -
	// because it was PLACED there by a bad spawn, a level script or a physics shove,
	// rather than having walked off an edge - dragged the datum down with it and the
	// guard measured the fall against itself and stayed silent. A datum that
	// follows the pawn cannot catch the pawn. This one is an ABSOLUTE reference, the
	// way `AWorldSettings::KillZ` is: measured once, compared forever.
	//
	// The cost is stated rather than hidden: a level that descends more than
	// `FloorMarginCm` in one continuous stretch must have its floor configured
	// through `SetFloorZ`, because the datum will not follow it down. The park, the
	// factory and the tower's ground floor are all flat or stepped well inside 150 cm
	// (`MaxStepSize` is 45 cm), and the tower stairwell is the documented case that
	// would need the setter.
	if (!bHaveFloorZ)
	{
		if (bFalling)
		{
			// A falling pawn's origin is not a floor, so latching one would set the
			// datum in mid-air. The next grounded sample latches it instead.
			return false;
		}

		bHaveFloorZ = true;
		// Narrowing cast for the same reason as the trace above: `Location.Z` is a
		// `double` in UE5 and `FloorZ` is a `float`.
		FloorZ = static_cast<float>(Location.Z);
		LastSafeLocation = Location;

		// `floor_under_pawn` is in this line DELIBERATELY, and it is the one field
		// that can read 0 on a perfectly healthy run: in a world whose geometry the
		// Visibility trace cannot see, the datum is taken ON FAITH. Printing it is
		// the difference between a reader who knows and a reader who assumes - the
		// rule this project keeps re-learning at `get_simple_collision_count` and
		// `find_path_to_location_synchronously`, both of which reported a confident
		// wrong answer and neither of which admitted it.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] verbdriver floor datum latched floor_z=%.1f margin=%.1f "
				 "probe_ahead=%.1f floor_under_pawn=%d from pawn origin at loc=(%.1f,%.1f,%.1f) "
				 "- the datum is FROZEN from here; a level that drops more than the "
				 "margin in one stretch must call SetFloorZ"),
			FloorZ, FloorMarginCm, FloorProbeAheadCm, bFloorUnderPawn ? 1 : 0,
			Location.X, Location.Y, Location.Z);
	}

	// ---- the rescue point -------------------------------------------------------
	//
	// Refreshed on every grounded, in-bounds sample, and SEPARATE from the datum
	// above. Two reasons it cannot just be "where the datum was latched":
	//
	//   * `SetFloorZ` arms the datum without ever knowing where the pawn is, so a
	//     configured datum arrives with no rescue point and the first trip would
	//     restore the pawn to `FVector::ZeroVector` - the world origin, which on
	//     this project's park is roughly 60 m from the authored spawn and a
	//     spectacularly wrong "safe" position;
	//   * a rescue point that is only ever the spawn means every trip in a night
	//     teleports the pawn back to t=0's location, discarding wherever it had
	//     legitimately walked to.
	//
	// "IN-BOUNDS" MEANS HEIGHT **AND**, WHEN THE PROBE IS ARMED, A FLOOR. The old
	// rule was height alone, and its comment claimed that could never record an
	// off-world position - which is false: after stepping into a hole the pawn
	// stays above `FloorZ - FloorMarginCm` for several frames before `IsFalling()`
	// flips, and those frames were recorded as the rescue point. The character's
	// own guard (`AGNCharacter::UpdateFloorContainment`) documents the same defect
	// and the 23 re-trips it caused in one packaged night, and it requires a floor
	// under the pawn; the driver had kept the old rule (RV10-F4).
	//
	// The gate is `!bFloorProbeArmed || bFloorUnderPawn` on purpose. In a
	// geometry-free world - the headless fall-guard fixture, which configures
	// `FloorZ` and relies on the arithmetic-only rule - the probe never arms and
	// the height rule is all that exists. Requiring a floor there would leave the
	// rescue point at the world origin, the exact failure it exists to prevent.
	if (!bFalling && Location.Z >= FloorZ - FloorMarginCm
		&& (!bFloorProbeArmed || bFloorUnderPawn))
	{
		LastSafeLocation = Location;
	}

	// `>` and not `>=`: a pawn exactly `FloorMarginCm` below the datum is still inside
	// the depth the product itself tolerates before `Landed()` calls
	// `TriggerDeath()` (GNCharacter.cpp:955-965), so reporting it as a containment
	// failure would be reporting a survivable stair misstep as a defect. The
	// relationship between the two numbers - and the fact that it is a stated
	// rationale rather than a shared constant, because `FallDeathHeight` is private
	// with no getter - is written out on `GetFloorMarginCm()` in the header.
	//
	// `double`, not `float`: `FVector` is `FVector3d` in UE5, so `Location.Z` is a
	// `double` and computing the depth in `float` would be a narrowing conversion
	// at a place where the value is four orders of magnitude away from zero. The
	// `%.1f` that prints it below reads a `double` correctly either way.
	const double Depth = (static_cast<double>(FloorZ) - FloorMarginCm) - Location.Z;
	if (Depth <= 0.0)
	{
		return false;
	}

	++FloorGuardTrips;
	++RunFloorGuardTrips;

	// ⛔ LOUD, AND LOUD WITH THE FULL TRANSFORM AND THE VERB, because a clamp
	// without the numbers is the same disease as a silent clamp: the reader cannot
	// tell which verb did it, and cannot tell 4 km from 4 cm.
	//
	// `trips=` is in the line because the volume of this log IS the diagnostic. If
	// a night's guard fires once, the movement evidence is void. If it fires
	// thousands of times, the suppression below is not working and the count says
	// so without anyone re-reading the log.
	LastFloorGuardTrip = FString::Printf(
		TEXT("[GNLog] verbdriver PAWN_BELOW_FLOOR trips=%d phase=%s verb=%s beat=%d "
			 "label=%s t_script=%.2f loc=(%.1f,%.1f,%.1f) rot=(pitch=%.2f,yaw=%.2f,"
			 "roll=%.2f) vel=(%.1f,%.1f,%.1f) falling=%d floor_z=%.1f margin=%.1f "
			 "below_by=%.1f restore=(%.1f,%.1f,%.1f) movement_hold_ticks=%d"),
		FloorGuardTrips,
		Phase,
		GNVerbDriverPrivate::VerbName(LastAppliedVerb),
		LastAppliedBeatIndex,
		*LastAppliedLabel.ToString(),
		ScriptTimeSeconds,
		Location.X, Location.Y, Location.Z,
		Rotation.Pitch, Rotation.Yaw, Rotation.Roll,
		// `Pawn.GetVelocity()`, not `Move->Velocity`. `AActor::GetVelocity()` is
		// public and is the idiom this project already uses
		// (`GetVelocity().Size() > 40.0f`, GNCharacter.cpp:515); reaching into
		// `UMovementComponent::Velocity` has no precedent here and buys nothing.
		Pawn.GetVelocity().X, Pawn.GetVelocity().Y, Pawn.GetVelocity().Z,
		bFalling ? 1 : 0,
		FloorZ, FloorMarginCm, Depth,
		LastSafeLocation.X, LastSafeLocation.Y, LastSafeLocation.Z,
		MovementHoldTicks);

	UE_LOG(LogGNLog, Error, TEXT("%s"), *LastFloorGuardTrip);

	// RESTORE, AND STOP THE MOTION THAT CAUSED IT.
	//
	// Both halves matter. `SetActorLocation` alone leaves the horizontal velocity
	// the fall inherited, so the pawn is teleported back to the floor and
	// immediately slides off it again - the rescue would undo itself. And
	// `TeleportPhysics`, not `TeleportNone`, because `TeleportNone` respects
	// collision and can therefore refuse to put a pawn back on the very floor it
	// is being rescued to, which is a clamp that reports success and does nothing.
	Pawn.SetActorLocation(LastSafeLocation, /*bSweep=*/false, nullptr, ETeleportType::TeleportPhysics);
	if (Move != nullptr)
	{
		// StopMovementImmediately zeroes Velocity AND calls UpdateComponentVelocity
		// (MovementComponent.cpp), so a second explicit Velocity write here would
		// be dead code rather than belt-and-braces.
		Move->StopMovementImmediately();

		// ⛔ AND THE PAWN HAS TO STOP BELIEVING IT IS STILL FALLING. Without this
		// the rescue is a two-frame fix: the pawn is teleported to the floor still
		// in MOVE_Falling, gravity takes it again on the next movement tick, and the
		// guard trips once per frame for the rest of the night - which is the log
		// flood that would get the Error line ignored, and the reason a reader would
		// learn to dismiss the one line that matters.
		//
		// Safe here because it runs ONLY after a rescue, and the rescue point is by
		// construction a position at which the pawn was not falling. If the
		// movement component disagrees on the next tick and re-enters falling, the
		// guard catches it again and `trips=` says so - which is the diagnosable
		// case, and the reason `trips=` is in the line rather than only the first
		// occurrence.
		if (Move->IsFalling())
		{
			Move->SetMovementMode(MOVE_Walking);
		}
	}

	// ⛔ NOTHING IS RE-LATCHED HERE, and the absence is deliberate. An earlier
	// version reset `FloorZ = LastSafeLocation.Z` on the way out, on the reasoning
	// that the datum should follow the rescue. It is a no-op - the datum is frozen
	// and `LastSafeLocation` is frozen with it - so it was dead code asserting a
	// behaviour the guard does not have. The trip count is the only thing that
	// changes.

	if (!bMovementSuppressed)
	{
		bMovementSuppressed = true;
		// Said once, because a trip that repeats every tick would bury the Error
		// line above under the same Warning thousands of times.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] verbdriver movement SUPPRESSED reason=pawn-left-the-world "
				 "trips=%d - this night's movement, chase and perception evidence is VOID, "
				 "because the pawn was not where the receipt says it was. The remaining "
				 "beats still fire so the script's own receipt stays complete"),
			FloorGuardTrips);
	}

	return true;
}

// ===========================================================================
// Terminal line
// ===========================================================================

FString AGNVerbDriver::GetFinishedLogLine() const
{
	// The five original tokens are UNCHANGED and in their original order, because
	// `_staging/run_level_pie.ps1` and Tests/GNVerbDriverTests.cpp:1119-1134 (plus
	// the `floor_guard_trips=` assertions in GNVerbDriverFallGuardTests.cpp:855-1170)
	// both read this string and neither is mine to edit. Only APPENDED to.
	//
	// ⛔ WHY THE CONTAINMENT COUNTS HAVE TO BE ON THIS LINE, which is the one the
	// harness polls for. A night in which the pawn fell 4.3 km below the world
	// still printed `verbdriver FINISHED` with every beat applied and a healthy
	// `movement_hold_ticks`, because nothing was wrong from the driver's own point
	// of view - it had pressed every verb it was asked to press. That line is
	// therefore a claim about the SCRIPT, and a reader who took it as a claim about
	// the NIGHT was reading a contaminated receipt. `floor_guard_trips=` is what
	// turns it into a claim about the night: it MUST be 0 for any movement, chase
	// or perception evidence quoted from that run, and a harness that does not read
	// it is reading a number that no longer means what it looks like.
	//
	// ⛔ AND IT IS A SESSION TOTAL, NOT A NIGHT VERDICT (RV10-F9): it deliberately
	// survives ResetRun, so a clean night that follows an earlier night's trip
	// prints a nonzero value. `floor_guard_trips_this_run=` is the per-night number
	// and is the one a single night's receipt should be read against. Separately,
	// `AGNCharacter::UpdateFloorContainment` runs its own guard in the character's
	// tick and can rescue the pawn first, so a night where only the character's
	// guard fired reads `floor_guard_trips_this_run=0` here; a reader must also
	// search for `character PAWN_BELOW_FLOOR` before calling a night
	// containment-clean.
	FString Line = FString::Printf(
		TEXT("[GNLog] verbdriver FINISHED beats_applied=%d beats_rejected=%d "
			 "movement_hold_ticks=%d t_script=%.2f night_s=%.1f"),
		BeatResults.Num(), Rejections.Num(), MovementHoldTicks,
		ScriptTimeSeconds, NightDurationSeconds);

	Line += FString::Printf(
		TEXT(" floor_z=%.1f floor_margin=%.1f floor_probe_armed=%d floor_probe_blocks=%d "
			 "floor_guard_trips=%d movement_suppressed=%d floor_guard_trips_this_run=%d"),
		FloorZ, FloorMarginCm, bFloorProbeArmed ? 1 : 0, FloorProbeBlocks,
		FloorGuardTrips, bMovementSuppressed ? 1 : 0, RunFloorGuardTrips);

	return Line;
}

void AGNVerbDriver::EmitFinishedLine()
{
	UE_LOG(LogGNLog, Display, TEXT("%s"), *GetFinishedLogLine());
}

// ===========================================================================
// gn.night.verbdriver - the console entry point
// ===========================================================================
//
// WHY A SEPARATE COMMAND AND NOT AN EXTENSION OF gn.night.autoplay:
//
//   * AGENTS.md §2.1 rule 4 forbids two agents writing one file, and
//     Source/GrandpaNight/GNMenuSystem.cpp is DIRTY (another lane owns it). This
//     file overlaps nothing, so the change is additive and zero-conflict.
//   * The two commands have DIFFERENT lifetimes and must not share one. Autoplay
//     returns false on success (GNMenuSystem.cpp:2908), which unsubscribes its
//     ticker - it is one-shot by design, and `soak_pie.ps1:126-136` measured the
//     consequence across 5 nights. This bootstrap is also one-shot, but it
//     finishes as soon as the driver ACTOR exists; from then on the actor's own
//     tick owns the night, so nothing here has to invert the one-shot rule.
//   * Registering both on the command line works because -ExecCmds is
//     `;`-separated: "gn.night.autoplay; gn.night.verbdriver".

namespace GNVerbDriverPrivate
{
	FTSTicker::FDelegateHandle GVerbDriverBootstrapHandle;

	/**
	 * The shipped night length, read off the product's own GameMode CDO:
	 * 6 game hours x RealSecondsPerGameHour.
	 *
	 * DERIVED, not transcribed. Two literals of 360 lived here until the P1-2
	 * retune (owner_rulings_2026-12-08.md #3, 80 s/hour = 480 s) and each would
	 * have finished the driven night 120 s before dawn, silently - the driver's
	 * own `past-night-end` filter would have dropped the late beats instead of
	 * reporting anything wrong.
	 */
	float ProductNightDurationSeconds()
	{
		return 6.0f * GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour;
	}

	/**
	 * Wait for a game world, then put exactly one driver in it and stop.
	 *
	 * Returns true to KEEP WAITING and false to unsubscribe, which is the mirror
	 * image of autoplay's shape (GNMenuSystem.cpp:2867 keeps waiting, :2908 stops).
	 * Once a driver exists this returns false immediately, so a second PIE session
	 * in the same editor reuses the actor already in the world rather than adding
	 * a second one that would fight it for the pawn.
	 */
	bool VerbDriverBootstrapTick(float)
	{
		UWorld* const World = FindPlayableWorld();
		if (World == nullptr)
		{
			return true; // no game world yet; the front end may still be starting
		}

		// Re-arm the first existing driver and return. Written as an `if`, not a
		// for/break: the loop's increment could never execute, and clang's
		// -Wloop-analysis says so correctly. Same search, no unreachable increment.
		TActorIterator<AGNVerbDriver> It(World);
		if (It)
		{
			AGNVerbDriver* const Existing = *It;
			// Re-arm in place rather than spawning a rival. Two drivers would both
			// call SetFlashlight / SetPeeking on the same pawn and the receipt would
			// show interleaved beats with no way to tell which driver pressed what.
			Existing->SetNightDurationSeconds(ProductNightDurationSeconds());
			Existing->SetScript(AGNVerbDriver::MakeDefaultParkNightScript());
			Existing->ResetRun();
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] verbdriver re-armed on the existing actor=%s world=%s map=%s"),
				*Existing->GetName(), *World->GetName(), *World->GetMapName());
			return false;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		AGNVerbDriver* const Driver = World->SpawnActor<AGNVerbDriver>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);

		if (Driver == nullptr)
		{
			// Reported, not swallowed: a driver that failed to spawn leaves a night
			// that plays perfectly and produces no verb lines at all, which reads
			// exactly like "the verbs are broken".
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] verbdriver REFUSED world=%s map=%s reason=spawn-failed - "
					 "this night will play and NO verb will be pressed"),
				*World->GetName(), *World->GetMapName());
			return false;
		}

		Driver->SetNightDurationSeconds(ProductNightDurationSeconds());
		Driver->SetScript(AGNVerbDriver::MakeDefaultParkNightScript());

		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] verbdriver SPAWNED actor=%s world=%s map=%s beats=%d - "
				 "the night below is driven, and the terminal line is 'verbdriver FINISHED'"),
			*Driver->GetName(), *World->GetName(), *World->GetMapName(),
			Driver->GetScript().Num());

		return false;
	}
}

static FAutoConsoleCommand GNVerbDriverCmd(
	TEXT("gn.night.verbdriver"),
	TEXT("Spawn one AGNVerbDriver into the first game world and run the default night\n")
	TEXT("script against the real pawn, so an unattended PIE night exercises listen, peek,\n")
	TEXT("flashlight-battery, jump, crouch, walk and sprint and produces the log lines a\n")
	TEXT("human keypress would.\n")
	TEXT("\n")
	TEXT("It presses PUBLIC AGNCharacter verbs and nothing else. It calls no\n")
	TEXT("ReportNoiseEvent of its own: every noise is emitted by AGNCharacter itself\n")
	TEXT("(GNCharacter.cpp:2276 footsteps, :2279 for a landing and a dying torch).\n")
	TEXT("\n")
	TEXT("Put it AFTER the front-end dismissal on the command line:\n")
	TEXT("  -ExecCmds=\"gn.night.autoplay; gn.night.verbdriver\"\n")
	TEXT("The quoting is load-bearing - an unquoted -ExecCmds is split on spaces by\n")
	TEXT("PowerShell and arrives truncated (AGENTS.md §3 trap 5b).\n")
	TEXT("\n")
	TEXT("ONE PIE SESSION PER EDITOR LAUNCH. This bootstrap is one-shot: it returns\n")
	TEXT("false as soon as the driver exists, after which the driver's own actor tick\n")
	TEXT("owns the night. Re-issue it to re-arm a driver that is already in the world.\n")
	TEXT("\n")
	TEXT("The line to wait for is 'verbdriver FINISHED'; see 'verbdriver beat=' for the\n")
	TEXT("per-verb receipt and 'verbdriver REFUSED' for anything the driver would not run."),
	FConsoleCommandDelegate::CreateLambda([]()
	{
		if (!GNVerbDriverPrivate::GVerbDriverBootstrapHandle.IsValid())
		{
			// The CORE ticker, for the same reason autoplay uses one
			// (GNMenuSystem.cpp:2924-2928): the command has to be able to fire
			// before a game world exists, and -ExecCmds runs long before PIE has
			// finished starting. The DRIVER then lives on the actor's own tick, so
			// the core ticker is only ever the boot path.
			GNVerbDriverPrivate::GVerbDriverBootstrapHandle =
				FTSTicker::GetCoreTicker().AddTicker(
					FTickerDelegate::CreateStatic(&GNVerbDriverPrivate::VerbDriverBootstrapTick),
					0.0f);
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] verbdriver armed on the core ticker, waiting for a game world"));
		}
		else
		{
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] verbdriver already armed, ignoring the repeat"));
		}
	}));