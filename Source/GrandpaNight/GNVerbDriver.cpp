// Night with Grandpa - implementation of the scripted verb driver.
//
// READ GNVerbDriver.h FIRST. It carries the design argument, the five measured
// facts this file is built on, and the two corrections it makes to
// Research/live_pie_night_plan_2026-10-04.md. This file is mechanics only.
//
// THE ONE RULE THAT CANNOT BE BROKEN HERE: there is no `ReportNoiseEvent` call
// in this file, and there must never be one. Every noise in this game is emitted
// by `AGNCharacter` (GNCharacter.cpp:1646 for footsteps, :1651 via :756 for a
// landing and via :1558 for a dying torch). A driver that injected its own noise
// would make the escalation ladder testable and the game unwitnessable.

#include "GNVerbDriver.h"

#include "Character/GNCharacter.h"
#include "GNAudioDirector.h"
#include "GNThreat.h"

#include "Containers/Ticker.h"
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
	 * GNCharacter.cpp:24-25 and GNThreat.cpp:26-37: a fixed string per value is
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
		default:                                   return TEXT("<unrecognised>");
		}
	}

	/**
	 * The one game world to act on. Deliberately not `GWorld`, which is the
	 * editor world whenever PIE is running (AGENTS.md §3 trap 7).
	 *
	 * IDENTICAL POLICY to GNMenuSystem.cpp:1855-1877 - PIE first, then Game or
	 * GamePreview - deliberately duplicated rather than shared. It could not be
	 * shared: that copy lives in an anonymous namespace inside a .cpp
	 * (GNMenuSystem.cpp:1850), so it has internal linkage and is not reachable,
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
	// bCanEverTick, exactly as AGNCharacter does it (GNCharacter.cpp:40). The
	// actor's tick is what makes this class pause-aware for free: a paused world
	// does not tick its actors, so the driver cannot press a verb while the front
	// end is still up. The CORE ticker that gn.night.autoplay needs for the
	// opposite reason (GNMenuSystem.cpp:1960-1963) would lose that property.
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
	// at t=12 and the sprint+walk pair at t=62, where the order is the difference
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
	//    flashlight off by itself (GNCharacter.cpp:908-911), so a torch hold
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
	// LandingNoiseLoudness 0.9 (GNCharacter.h:1104) >= ChargeHearingThreshold
	// 0.75 (GNThreat.h:67). Apex 480^2 / (2*980) = 117.6 cm
	// (JumpZVelocity, GNCharacter.cpp:113) against FallDeathHeight 150
	// (GNCharacter.h:1092), so the pawn survives its own unblock.
	Add(EGNVerbDriverVerb::Jump, 8.0f, 0.0f, TEXT("gate-open-jump"));

	// t=10..115. Torch lit for 105 s at 1.0/s (GNCharacter.h:638) = 105 units
	// burned, so `[GNLog] flashlight off battery=375.00/480.00` is the drain
	// receipt. It does NOT reach the low band: that needs 384 s from full and a
	// night is 360 s. See the header's correction (a).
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
	// GNCharacter.cpp:970 (`peek refused reason=light-off`).
	Add(EGNVerbDriverVerb::Peek, 25.0f, 2.0f, TEXT("peek"));

	// t=62..78. Sprint + walk, INSIDE CHASE_1. The GameMode opens the chase gate
	// at hour 1.0 = t 60 for DurationSeconds 20
	// (GrandpaNightGameMode.cpp:136-137) and closes it at :1567; outside that
	// window `UpdateSprint` refuses and `SetSprintHeld` achieves nothing.
	// 0.55 * 3.0 = 1.65 >= 0.75, the loudest verb in the game.
	Add(EGNVerbDriverVerb::Sprint, 62.0f, 16.0f, TEXT("chase1-sprint"));
	Add(EGNVerbDriverVerb::Walk, 62.0f, 16.0f, TEXT("chase1-walk"));

	// t=120..124. Listen LAST. Costs stamina, not battery
	// (`listening is free of the torch`, GNCharacter.cpp:945), and forces the
	// torch off on the way in (:908-911).
	Add(EGNVerbDriverVerb::Listen, 120.0f, 4.0f, TEXT("listen"));

	return Rows;
}

void AGNVerbDriver::ResetRun()
{
	BeatResults.Reset();
	ScriptTimeSeconds = 0.0f;
	NextBeatIndex = 0;
	MovementHoldTicks = 0;
	bFinished = false;
	bLoggedWaiting = false;
	bLoggedNoPawn = false;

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

	// 1. Fire every onset in (ScriptTimeSeconds, Target]. A beat whose authored
	//    start is already in the past fires NOW, at the current time, and the log
	//    line carries both numbers so a reader can see the slip rather than
	//    infer it from a mismatch.
	while (NextBeatIndex < Script.Num()
		&& Script[NextBeatIndex].StartTimeSeconds <= TargetScriptTimeSeconds)
	{
		BeginBeat(NextBeatIndex, ScriptTimeSeconds);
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
	ReapplyActiveHolds(ScriptTimeSeconds);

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
		// LandingNoiseLoudness, 0.9 (GNCharacter.h:1104). Public getter at :438.
		// PRODUCT LOGS NOTHING for it: it goes through MakeNoiseForAI
		// (:1649-1652), which has no UE_LOG. Its only observable is the threat
		// state it causes (GNThreat.cpp:1141).
		return Pawn.GetLandingNoiseLoudness();

	case EGNVerbDriverVerb::Walk:
	case EGNVerbDriverVerb::StopWalk:
		// 0.55 (GNCharacter.h:1079). The ONLY emitter in this game that writes a
		// line of its own: `chase noise gait=%s loudness=%.4f` at :1639.
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(false, false);

	case EGNVerbDriverVerb::Crouch:
	case EGNVerbDriverVerb::UnCrouch:
		// 0.55 * 0.45 = 0.2475 (GNCharacter.h:1083). Logs, and is BELOW the stalk
		// threshold, which is the correct and intended result.
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(false, true);

	case EGNVerbDriverVerb::Sprint:
	case EGNVerbDriverVerb::StopSprint:
		// 0.55 * 3.0 = 1.65 (GNCharacter.h:745). Logs, and is the loudest verb.
		bOutLogsNoise = true;
		return Pawn.GetGaitNoiseLoudness(true, false);

	case EGNVerbDriverVerb::HoldFlashlight:
		// 0, AND THAT IS THE HONEST ANSWER, not a missing one.
		//
		// The dying-torch noise is DyingFlashlightNoiseLoudness 0.35
		// (GNCharacter.h:703), emitted at :1558 once `bFlickering` is true -
		// and `bFlickering` (:1508) requires the band to be Low or Critical,
		// which needs FlashlightBatterySeconds < 0.20 * 480 = 96, i.e. 480 - 96 =
		// 384 s of burn from full at 1.0/s. A night is 6 * 60 = 360 s
		// (GrandpaNightGameMode.h:328). So in a standard night this verb NEVER
		// makes a sound, and quoting 0.35 here would be quoting something no run
		// can produce. See the header's correction (a).
		return 0.0f;

	default:
		// Peek, Listen, ToggleFlashlight, ReleaseFlashlight, Wait, None: none of
		// them emits a noise event. Peek and Listen are silent by design - the peek
		// spends battery, the listen spends stamina - and neither reaches the AI
		// at all.
		return 0.0f;
	}
}

bool AGNVerbDriver::ReadBackState(AGNCharacter& Pawn, EGNVerbDriverVerb Verb) const
{
	switch (Verb)
	{
	case EGNVerbDriverVerb::Jump:
	{
		// Did the pawn actually leave the ground? MovementMode is a public member
		// (CharacterMovementComponent.h:3007) and MOVE_Falling is the state a jump
		// enters. A refused jump - no floor, bCanJump false - reads false here,
		// which is the honest outcome and NOT something to paper over.
		const UCharacterMovementComponent* const Move = Pawn.GetCharacterMovement();
		return Move != nullptr && Move->MovementMode == MOVE_Falling;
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
			// Nothing was running. Still recorded, because "I asked to stop walking
			// and nothing was walking" is information a receipt should carry rather
			// than swallow.
			RecordBeat(BeatIndex, AtScriptSeconds, false);
		}
		return;
	}

	if (Channel != INDEX_NONE)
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
	case EGNVerbDriverVerb::Walk:
		// No call here on purpose. Movement is applied by ReapplyActiveHolds on the
		// same tick, and only THERE, because a one-shot AddMovementInput is exactly
		// the defect this design exists to avoid.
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
	ReapplyActiveHolds(AtScriptSeconds);

	RecordBeat(BeatIndex, AtScriptSeconds, bOnSide);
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

	// ---- the off side. Movement needs none: it stops when input stops. --------
	switch (OppositeOf(Row.Verb))
	{
	case EGNVerbDriverVerb::StopSprint:
		Pawn->SetSprintHeld(false);
		break;
	case EGNVerbDriverVerb::StopPeek:
		Pawn->SetPeeking(false);
		break;
	case EGNVerbDriverVerb::StopListen:
		Pawn->SetListening(false);
		break;
	case EGNVerbDriverVerb::ReleaseFlashlight:
		Pawn->SetFlashlight(false);
		break;
	case EGNVerbDriverVerb::UnCrouch:
		Pawn->UnCrouch();
		break;
	default:
		// StopWalk is a no-op by design: `AddMovementInput` accumulates into a
		// vector the movement component clears every frame (Pawn.h:530), so
		// ceasing to add IS the release. There is no call that means "stop", and
		// inventing one would be a second way to do what stopping already does.
		break;
	}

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

void AGNVerbDriver::ReapplyActiveHolds(float AtScriptSeconds)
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
	// crosses the 120 cm gate at GNCharacter.cpp:310-311, never emits a footstep,
	// and produces a night that looks like a broken driver rather than a broken
	// game. THIS IS THE WHOLE REASON A DURATION EXISTS IN THE SCHEMA.
	if (ActiveHoldBeatByChannel[0] != INDEX_NONE)
	{
		Pawn->AddMovementInput(Pawn->GetActorForwardVector(), 1.0f);
		++ChannelHoldTicks[0];
		++MovementHoldTicks;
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

	// Crouch, Peek, Listen and Flashlight are deliberately NOT re-asserted. They
	// are latched state setters whose effect persists until something changes it,
	// so a second call per frame would be a redundant write at best - and for
	// Peek and Listen, a repeated `SetPeeking(true)` would extend nothing while
	// adding a second refusal path to reason about.
	//
	// `AtScriptSeconds` is accepted for symmetry with the call site and is
	// intentionally unused: nothing here reads the clock.
	(void)AtScriptSeconds;
}

float AGNVerbDriver::GetBatteryChargeSeconds() const
{
	return (TargetPawn != nullptr)
		? TargetPawn->GetFlashlightBatterySeconds()
		: -1.0f;
}

// ===========================================================================
// Terminal line
// ===========================================================================

FString AGNVerbDriver::GetFinishedLogLine() const
{
	return FString::Printf(
		TEXT("[GNLog] verbdriver FINISHED beats_applied=%d beats_rejected=%d "
			 "movement_hold_ticks=%d t_script=%.2f night_s=%.1f"),
		BeatResults.Num(), Rejections.Num(), MovementHoldTicks,
		ScriptTimeSeconds, NightDurationSeconds);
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
//     returns false on success (GNMenuSystem.cpp:1944), which unsubscribes its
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
	 * Wait for a game world, then put exactly one driver in it and stop.
	 *
	 * Returns true to KEEP WAITING and false to unsubscribe, which is the mirror
	 * image of autoplay's shape (GNMenuSystem.cpp:1903 keeps waiting, :1944 stops).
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

		for (TActorIterator<AGNVerbDriver> It(World); It; ++It)
		{
			AGNVerbDriver* const Existing = *It;
			// Re-arm in place rather than spawning a rival. Two drivers would both
			// call SetFlashlight / SetPeeking on the same pawn and the receipt would
			// show interleaved beats with no way to tell which driver pressed what.
			Existing->SetNightDurationSeconds(360.0f);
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

		Driver->SetNightDurationSeconds(360.0f);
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
	TEXT("(GNCharacter.cpp:1646 footsteps, :1651 for a landing and a dying torch).\n")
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
			// (GNMenuSystem.cpp:1960-1963): the command has to be able to fire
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