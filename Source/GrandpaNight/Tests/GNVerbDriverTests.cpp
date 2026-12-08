// Night with Grandpa - tests for the scripted verb driver (GNVerbDriver).
//
// ===========================================================================
// WHAT THIS FILE IS FOR
// ===========================================================================
//
// Outcome #5 - proven `listen` / `peek` / flashlight-battery - has never been
// closed, because an unattended PIE run cannot make a sound: the only
// movement-driven emitter is gated on `GetVelocity().Size() > 40.0f`
// (GNCharacter.cpp:515) and an unattended pawn has velocity 0. `AGNVerbDriver`
// is the seam that presses the verbs instead. This file is what makes that seam
// trustworthy BEFORE anyone spends a PIE night on it.
//
// The four properties worth stating, because they decide how much a green run
// here is worth:
//
//  1. EVERY loudness in these tests is read off a CDO at run time. Nothing is
//     restated. The driver records `Pawn->GetLandingNoiseLoudness()` and
//     `Pawn->GetGaitNoiseLoudness(...)`; the thresholds come from
//     `GetDefault<AGNThreat>()`. So retuning `LandingNoiseLoudness` below
//     `ChargeHearingThreshold` fails test 1, and hardcoding 0.9 in the driver
//     fails it too. That is the difference between testing the design and
//     testing a copy of it.
//
//  2. A CLAIM IS NOT A MEASUREMENT, and the driver says so in its own field
//     names. `FGNVerbDriverBeatResult::NoiseLoudness` is the loudness a verb is
//     EXPECTED to emit. Whether `UAISense_Hearing` delivered it, and whether
//     Grandpa escalated, is the perception pipeline's business and needs a live
//     `BP_Threat` in a PIE night. What these tests prove is the mapping
//     verb -> shipped loudness -> threshold, which is the part that was
//     unobserved and the part a night harness cannot fix retroactively.
//
//  3. THE COMMENTS ABOVE THE ASSERTIONS ARE THE SPECIFICATION. Four tests in
//     this project asserted the opposite of their own author's stated design,
//     and the tell is always the same: the comment states the intent and the
//     code beneath it states the reverse. Read the comment, then check the
//     assertion can be satisfied at all - an arithmetically impossible bracket
//     is a typo, not a finding.
//
//  4. EVERY SKIP IS LOUD. A world that will not build produces a WARNING naming
//     the reason, never a quiet pass. A skipped assertion is not a passing one,
//     and the difference has to be visible in the log rather than in a comment.
//
// ===========================================================================
// TWO CORRECTIONS TO Research/live_pie_night_plan_2026-10-04.md, ASSERTED HERE
// ===========================================================================
//
// Both were re-derived from source in the session that wrote this file. Both are
// load-bearing, and one of them invalidates a "backup unblock" the plan offers.
//
// (a) THE LOW BAND IS 384 SECONDS OF BURN AWAY, NOT 96. The plan multiplies
//     `BatteryLowFraction` 0.20 by `FlashlightBatteryCapacity` 480 to get 96 and
//     calls it "96 s of lit time". 96 is the CHARGE REMAINING at the band edge.
//     `GetBatteryBand()` (GNCharacter.cpp:2529, via `ClassifyBattery` at
//     :2427-2474) tests `FlashlightBatterySeconds / 480 < 0.20`, i.e. it opens
//     when the charge is BELOW 96, which from full at
//     `FlashlightBatteryDrainRate` 1.0/s (GNCharacter.h:1077) is `480 - 96` =
//     384 s. At the pre-P1-2 night length (`6 * RealSecondsPerGameHour` =
//     6 x 60 = 360 s) that was beyond the night, so `bFlickering` never became
//     true in a standard night and the dying-torch noise at GNCharacter.cpp:2193
//     NEVER FIRED. ⛔ SINCE THE 2026-12-08 RETUNE THE NIGHT IS 480 s (6 x 80), so
//     a torch held from t=0 DOES reach the band at t=384 and the warning is
//     reachable in the last 96 s - but only by a 384 s hold, which no shipped
//     verb script has (the longest is 105 s). The plan's "hold the torch for
//     96 s and get a 0.35 Stalk" STILL DOES NOT EXIST: 96 s of burn leaves 384
//     units, which is band Full.
//     `BatteryBandCrossesItsThresholdsInTheLastMinutes` below is the falsifiable
//     form of every number in this paragraph.
//
// (b) `SetListening(true)` FORCES THE FLASHLIGHT OFF (GNCharacter.cpp:1503-1506)
//     and ends any peek (GNCharacter.cpp:1508-1518). The plan's script lights the torch at t=10,
//     listens at t=30, and then asserts a battery band crossing at t=106 - which
//     its own listen would have prevented even setting (a) aside, because a dark
//     torch makes `bSpending` (GNCharacter.cpp:2026) false and the battery RECOVERS.
//     `DefaultScriptOrdersListenAfterTheTorchItKills` asserts the ordering.
//
// ===========================================================================
// TEST MACRO AND FLAGS
// ===========================================================================
//
// Same shape as every other file in Tests/: exactly one filter flag
// (ProductFilter, AutomationTest.h:140) and at least one application context
// (:151). EditorContext | CommandletContext and NO ClientContext, because the
// whole file is headless by construction and must stay runnable under
// -nullrhi - which is one of the two populations the suite is counted in.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 puts the flat module
// root on the include path, so this file writes "GNVerbDriver.h" and
// "Character/GNCharacter.h" and not "../...". Everything included is in Core,
// CoreUObject, Engine or this module.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNVerbDriver.h"

#include "Character/GNCharacter.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNVerbDriverTestPrivate
{
	static constexpr EAutomationTestFlags GNVerbDriverTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	/**
	 * A transient world, because a driver needs one: it is an AActor, so
	 * `GetWorld()` has to return something or every receipt reads zeros.
	 *
	 * Transcribed from the project's own `FScopedTestWorld`
	 * (GNNThreatCollisionTests.cpp:255-332 and GNFearToolsTests.cpp:247-312), which
	 * are themselves transcriptions of Epic's CQTest ActorTestSpawner. It is
	 * duplicated rather than shared because both of those live inside a .cpp and
	 * are not reachable from another unit - the reason is written out at
	 * GNThreatPerceptionTests.cpp:99-103.
	 *
	 * BOTH `InitializeActorsForPlay` and `SetBegunPlay` are load-bearing and both
	 * are called. `InitializeActorsForPlay` sets `bActorsInitialized`; it does NOT
	 * set `bBegunPlay`, and the flag `AActor::PostActorConstruction` actually
	 * gates BeginPlay on is `World->HasBegunPlay()` (Actor.cpp:4509). A fixture
	 * that stops at step 1 leaves every spawned actor pre-BeginPlay, which
	 * silently means `FlashlightBatterySeconds` is still the constructor's 0.0
	 * instead of the capacity (GNCharacter.cpp:455) - so "the battery starts
	 * full" reads zero and the battery tests below would be testing nothing.
	 */
	struct FScopedTestWorld
	{
		explicit FScopedTestWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedTestWorld()
		{
			if (World == nullptr)
			{
				return;
			}
			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : FActorRange(World))
				{
					if (Actor)
					{
						Actor->RouteEndPlay(EEndPlayReason::LevelTransition);
					}
				}
			}
			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedTestWorld(const FScopedTestWorld&) = delete;
		FScopedTestWorld& operator=(const FScopedTestWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine null?). Nothing in this file "
					 "should be read as evidence about the driver if this appears."),
				DebugName);
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** Skips LOUDLY: a warning the report shows next to the test name. */
	static bool SkipWithReason(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddWarning(FString::Printf(TEXT("SKIPPED, NOT VERIFIED: %s"), *Reason));
		return true;
	}

	/** AlwaysSpawn: a hand-built world has no floor and no navmesh, so the default
	 *  collision handling would refuse the spawn for reasons that have nothing to
	 *  do with what is under test. Same call as GNFearToolsTests.cpp:355-359. */
	static AGNCharacter* SpawnPlayer(FScopedTestWorld& World)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World.World->SpawnActor<AGNCharacter>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	static AGNVerbDriver* SpawnDriver(FScopedTestWorld& World)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World.World->SpawnActor<AGNVerbDriver>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	/** One row, with the two numbers spelled out at the call site. */
	static FGNVerbDriverBeat MakeBeat(EGNVerbDriverVerb Verb, float Start, float Duration,
		const TCHAR* Label)
	{
		FGNVerbDriverBeat Row;
		Row.Verb = Verb;
		Row.StartTimeSeconds = Start;
		Row.DurationSeconds = Duration;
		Row.Label = FName(Label);
		return Row;
	}

	/** The first record with this verb, or nullptr. */
	static const FGNVerbDriverBeatResult* FindResult(const AGNVerbDriver& Driver,
		EGNVerbDriverVerb Verb)
	{
		for (const FGNVerbDriverBeatResult& Result : Driver.GetBeatResults())
		{
			if (Result.Verb == Verb)
			{
				return &Result;
			}
		}
		return nullptr;
	}

	/** The first row with this verb, or nullptr. */
	static const FGNVerbDriverBeat* FindRow(const AGNVerbDriver& Driver, EGNVerbDriverVerb Verb)
	{
		for (const FGNVerbDriverBeat& Row : Driver.GetScript())
		{
			if (Row.Verb == Verb)
			{
				return &Row;
			}
		}
		return nullptr;
	}

	/** Real seconds at which CHASE_1 opens, read off the CDO rather than
	 *  restated: `TriggerGameHour * RealSecondsPerGameHour`
	 *  (GrandpaNightGameMode.h:129 reads the beat's TriggerGameHour; the beat rows
	 *  are set up in GrandpaNightGameMode.cpp:152-171). A test that typed the
	 *  current value would keep passing if a designer moved the beat to hour 2 -
	 *  and the P1-2 retune (60 -> 80 s/hour) is what that costs when it is typed. */
	static float ChaseWindowStartSeconds(int32 BeatIndex)
	{
		const AGrandpaNightGameMode* const CDO = GetDefault<AGrandpaNightGameMode>();
		if (!CDO->ChaseBeatRules.IsValidIndex(BeatIndex))
		{
			return -1.0f;
		}
		return CDO->ChaseBeatRules[BeatIndex].TriggerGameHour * CDO->RealSecondsPerGameHour;
	}

	static float ChaseWindowEndSeconds(int32 BeatIndex)
	{
		const AGrandpaNightGameMode* const CDO = GetDefault<AGrandpaNightGameMode>();
		if (!CDO->ChaseBeatRules.IsValidIndex(BeatIndex))
		{
			return -1.0f;
		}
		return ChaseWindowStartSeconds(BeatIndex) + CDO->ChaseBeatRules[BeatIndex].DurationSeconds;
	}
}

// ===========================================================================
// 1. THE CHARGE UNBLOCK. One jump, no movement, above the Charge threshold.
//
// This is the test the whole driver exists for. The claim under test is the one
// in the plan: `LandingNoiseLoudness` 0.9 >= `ChargeHearingThreshold` 0.75, so a
// single `Jump()` promotes Wander -> Stalk -> Charge in a live night with the
// pawn standing still - defeating the `velocity > 40` gate at
// GNCharacter.cpp:515 by not using it.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverJumpProducesNoiseAboveChargeThresholdTest,
	"NightWithGrandpa.GNVerbDriver.JumpProducesNoiseAboveChargeThreshold",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverJumpProducesNoiseAboveChargeThresholdTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_jump"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Pawn))
	{
		return false;
	}
	if (!TestTrue(TEXT("the pawn ran BeginPlay (else the battery reads its "
					   "constructor's 0.0 and nothing here means anything)"),
			Pawn->HasActorBegunPlay()))
	{
		return false;
	}

	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("an AGNVerbDriver spawned"), Driver))
	{
		return false;
	}

	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Jump, 8.0f, 0.0f, TEXT("gate-open-jump")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Script);
	Driver->ResetRun();

	// ONE AdvanceScriptTo, no movement input anywhere in this test. That is the
	// point: the verb is supposed to work with the pawn standing still.
	Driver->AdvanceScriptTo(9.0f, Pawn);

	TestEqual(TEXT("exactly one beat was applied"), Driver->GetBeatResults().Num(), 1);
	TestEqual(TEXT("nothing was rejected"), Driver->GetRejections().Num(), 0);
	TestEqual(TEXT("no movement was requested at all"), Driver->GetMovementHoldTicks(), 0);

	if (Driver->GetBeatResults().Num() != 1)
	{
		return false;
	}

	const FGNVerbDriverBeatResult& Jump = Driver->GetBeatResults()[0];
	TestTrue(TEXT("the beat that fired is the jump"),
		Jump.Verb == EGNVerbDriverVerb::Jump);

	// THE ASSERTION. Both numbers read off CDOs at run time.
	const float ChargeAt = GetDefault<AGNThreat>()->ChargeHearingThreshold;
	AddInfo(FString::Printf(
		TEXT("jump landing noise %.4f vs ChargeHearingThreshold %.2f (stalk %.2f); "
			 "the record says product_logs_noise=%d"),
		Jump.NoiseLoudness, ChargeAt,
		GetDefault<AGNThreat>()->StalkHearingThreshold,
		Jump.bProductLogsNoise ? 1 : 0));

	TestTrue(FString::Printf(
			TEXT("the jump's landing noise (%.4f) is AT OR ABOVE ChargeHearingThreshold "
				 "(%.2f), so one jump opens the Charge gate with NO movement input"),
			Jump.NoiseLoudness, ChargeAt),
		Jump.NoiseLoudness >= ChargeAt);

	// AND the number came off the pawn, not out of the driver. A driver that
	// hardcoded 0.9 fails this the moment a designer moves the tunable, which is
	// precisely what makes it worth having as a separate assertion.
	TestTrue(FString::Printf(
			TEXT("the recorded loudness IS the pawn's own GetLandingNoiseLoudness() "
				 "(%.4f), so it cannot be a literal baked into the driver"),
			Pawn->GetLandingNoiseLoudness()),
		FMath::IsNearlyEqual(Jump.NoiseLoudness, Pawn->GetLandingNoiseLoudness()));

	// AND the audible radius follows the antagonist's own hearing range, so the
	// claim "he can hear it from the park" is derived rather than typed.
	const float ExpectedRadius = Jump.NoiseLoudness * GetDefault<AGNThreat>()->HearingRange;
	TestTrue(TEXT("the audible radius is HearingRange x loudness, read live"),
		FMath::IsNearlyEqual(Jump.AudibleRadiusCm, ExpectedRadius, 0.5f));

	// AND the honest part: the product writes NO line for a landing. Its only
	// observable is the threat state it causes. Asserting the absence here is
	// what stops the next reader from grepping for a `chase noise` line that the
	// game never writes.
	TestFalse(TEXT("a landing makes NO [GNLog] line of its own (it goes through "
				  "MakeNoiseForAI, GNCharacter.cpp:2279-2282) - only footsteps log, "
				  "at GNCharacter.cpp:2269"),
		Jump.bProductLogsNoise);

	return true;
}

// ===========================================================================
// 2. AN EMPTY SCRIPT PRODUCES NOTHING.
//
// The negative control. Without it, "the driver logged some verbs" and "the
// driver logs verbs unconditionally" are the same observation - and a driver
// that pressed the torch on every tick would look like a success on every other
// test in this file.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverEmptyScriptProducesNothingTest,
	"NightWithGrandpa.GNVerbDriver.EmptyScriptProducesNothing",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverEmptyScriptProducesNothingTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_empty"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn and driver spawned"), Pawn) ||
		!TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	// An empty table, run across the whole night in 10 s steps so every code path
	// that could fire an onset is exercised at least once.
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(TArray<FGNVerbDriverBeat>());
	Driver->ResetRun();

	for (int32 Step = 1; Step <= 36; ++Step)
	{
		Driver->AdvanceScriptTo(static_cast<float>(Step) * 10.0f, Pawn);
	}

	TestEqual(TEXT("an empty script applies ZERO beats"), Driver->GetBeatResults().Num(), 0);
	TestEqual(TEXT("and rejects ZERO beats - an empty table is valid, not invalid"),
		Driver->GetRejections().Num(), 0);
	TestEqual(TEXT("and requests no movement"), Driver->GetMovementHoldTicks(), 0);

	// The torch was never touched, which is the observable that matters: an
	// empty script that switched the light on would be a very expensive bug.
	TestFalse(TEXT("the flashlight was never switched on by an empty script"),
		Pawn->IsFlashlightOn());
	TestFalse(TEXT("and nothing was crouched"), Pawn->IsCrouched());
	TestFalse(TEXT("and nothing was peeking"), Pawn->IsPeeking());
	TestFalse(TEXT("and nothing was listening"), Pawn->IsListening());

	// An empty script must still TERMINATE, and say so - otherwise a harness
	// polling for the finished line waits out its whole timeout on a run that
	// will never produce one.
	TestTrue(TEXT("an empty script still reaches the terminal state"),
		Driver->HasFinished());
	TestTrue(TEXT("and the terminal line says zero applied"),
		Driver->GetFinishedLogLine().Contains(TEXT("beats_applied=0")));

	return true;
}

// ===========================================================================
// 3. A BEAT PAST THE NIGHT'S END IS REJECTED, NOT SILENTLY DROPPED.
//
// The distinction this test exists to protect: a beat that can never fire and is
// quietly skipped produces a receipt indistinguishable from a night on which the
// verb was never asked for. So the driver refuses it, NAMES it, and COUNTS it -
// and does NOT clamp it forward to the last tick, because a clamped beat fires
// and looks like a success.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverBeatPastNightEndIsRejectedTest,
	"NightWithGrandpa.GNVerbDriver.BeatPastNightEndIsRejected",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverBeatPastNightEndIsRejectedTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_past_end"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	const float Night = 360.0f;

	// One row inside the night and one row ten seconds past it, so the test also
	// proves a valid neighbour is NOT collateral damage.
	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Jump, 8.0f, 0.0f, TEXT("in-range")));
	Script.Add(MakeBeat(EGNVerbDriverVerb::HoldFlashlight, Night + 10.0f, 5.0f,
		TEXT("past-the-end")));
	Driver->SetNightDurationSeconds(Night);
	Driver->SetScript(Script);
	Driver->ResetRun();

	// ---- the rejection, before a single tick has run. ----
	TestEqual(TEXT("exactly one row was rejected"), Driver->GetRejections().Num(), 1);
	if (Driver->GetRejections().Num() != 1)
	{
		return false;
	}

	const FGNVerbDriverRejection& Rejection = Driver->GetRejections()[0];
	AddInfo(FString::Printf(TEXT("rejected beat=%d verb reason=%s detail=%s"),
		Rejection.BeatIndex,
		Rejection.Verb == EGNVerbDriverVerb::HoldFlashlight ? TEXT("hold-flashlight") : TEXT("?"),
		*Rejection.Reason.ToString()));

	TestTrue(TEXT("the reason is the machine-readable token 'past-night-end', so a "
				 "receipt reader can match on it instead of parsing prose"),
		Rejection.Reason == FName(TEXT("past-night-end")));
	TestTrue(TEXT("the rejected row is the one authored past the end"),
		Rejection.Verb == EGNVerbDriverVerb::HoldFlashlight);
	TestTrue(FString::Printf(
			TEXT("the rejection DETAIL states the start and the night length (%.1f vs %.1f)"),
			Rejection.StartTimeSeconds, Night),
		Rejection.Detail.Contains(TEXT("night_s=")));

	// ---- and the rejected row is NOT in the runnable script. ----
	TestEqual(TEXT("only the in-range row was installed"), Driver->GetScript().Num(), 1);
	TestTrue(TEXT("the installed row is the jump, not the torch"),
		Driver->GetScript()[0].Verb == EGNVerbDriverVerb::Jump);

	// Nothing has run yet, so nothing may have been applied. Stated separately
	// from the counts below because a rejection that ALSO applied would be the
	// worst version of this bug and this is where it would show first.
	TestEqual(TEXT("validating a script applies nothing"), Driver->GetAppliedBeatCount(), 0);

	// ---- now run the whole night and prove it never fires. ----
	for (int32 Step = 1; Step <= 40; ++Step)
	{
		Driver->AdvanceScriptTo(static_cast<float>(Step) * 10.0f, Pawn);
	}

	TestEqual(TEXT("advancing past the night's end applies only the in-range row"),
		Driver->GetBeatResults().Num(), 1);
	TestTrue(TEXT("and that row is the jump"),
		Driver->GetBeatResults()[0].Verb == EGNVerbDriverVerb::Jump);

	// THE ASSERTION that separates "rejected" from "clamped and fired". A driver
	// that clamped 370 s forward to the last tick would have applied the torch
	// hold, and the torch would be lit right now.
	TestFalse(TEXT("the out-of-range row was NOT clamped forward and fired - the "
				  "flashlight is still off"),
		Pawn->IsFlashlightOn());

	// And the two states are countable, which is what lets a harness tell an
	// intentionally short script from a broken one.
	TestTrue(TEXT("the driver reached its terminal state"), Driver->HasFinished());
	TestTrue(TEXT("the terminal line counts BOTH the applied and the rejected beat"),
		Driver->GetFinishedLogLine().Contains(TEXT("beats_applied=1"))
		&& Driver->GetFinishedLogLine().Contains(TEXT("beats_rejected=1")));

	return true;
}

// ===========================================================================
// 4. CROUCH GETS A POSITIVE ASSERTION, AND SO DOES THE TORCH.
//
// ⛔ Crouch and jump are the only two verbs that log NOTHING about themselves
// (crouch has no [GNLog] line in `HandleCrouch`, GNCharacter.cpp:1643; jump's
// noise goes through a `MakeNoiseForAI` that has no log at all, GNCharacter.cpp:2279-2282).
// "Nothing broke" is therefore not a pass for either, and accepting it is how a
// broken crouch ships looking like a working one.
//
// So crouch is asserted POSITIVELY, twice over:
//
//   (a) CONSISTENCY. The record's `bStateReadBack` equals the engine's own
//       `ACharacter::IsCrouched()` read at the same moment. This can fail if the
//       driver ever fabricates the field instead of reading it - which is the
//       failure that would make every other assertion in this file decorative.
//       It is deliberately written as a comparison against the live engine
//       rather than as `IsCrouched()`, because `Crouch()` needs
//       `UCharacterMovementComponent::CanEverCrouch` and a grounded movement
//       mode, and a hand-built world with no floor is not a fair place to
//       demand that the ENGINE succeeds. What must hold everywhere is that the
//       driver tells the truth about what happened.
//
//   (b) THE ARITHMETIC. The crouch gait's loudness is the crouch multiplier on
//       the footstep value, read live, and it is BELOW the stalk threshold. That
//       is a positive, falsifiable claim about the design: a crouch is meant to
//       be heard and NOT obeyed, and asserting "below" is what proves the gate
//       discriminates rather than merely existing.
//
// The torch gets a genuine `state_readback=1` assertion because `SetFlashlight`
// writes `bFlashlightOn` unconditionally once past its two early-outs (:1381 and
// :1398) and a freshly spawned pawn is neither dead nor exhausted - so this one is
// deterministic in a headless world.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverCrouchIsAssertedPositivelyTest,
	"NightWithGrandpa.GNVerbDriver.CrouchIsAssertedPositively",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverCrouchIsAssertedPositivelyTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_crouch"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	// Crouch and walk TOGETHER, which is how a crouch-walk actually happens and
	// is the only way a crouch ever produces noise.
	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Crouch, 12.0f, 8.0f, TEXT("crouch")));
	Script.Add(MakeBeat(EGNVerbDriverVerb::Walk, 12.0f, 8.0f, TEXT("crouch-walk")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Script);
	Driver->ResetRun();

	Driver->AdvanceScriptTo(13.0f, Pawn);

	AddInfo(FString::Printf(
		TEXT("engine IsCrouched()=%d; the driver recorded state_readback=%d for the "
			 "crouch beat. Both are reported whether they agree or not."),
		Pawn->IsCrouched() ? 1 : 0,
		FindResult(*Driver, EGNVerbDriverVerb::Crouch) != nullptr
			? (FindResult(*Driver, EGNVerbDriverVerb::Crouch)->bStateReadBack ? 1 : 0)
			: -1));

	// ---- (a) the crouch beat produced a record, and it tells the truth. ----
	const FGNVerbDriverBeatResult* const Crouch =
		FindResult(*Driver, EGNVerbDriverVerb::Crouch);
	if (!TestNotNull(TEXT("the crouch beat produced a record - silence is not an option "
						  "for a verb that logs nothing"), Crouch))
	{
		return false;
	}

	TestTrue(TEXT("the record's state_readback IS the engine's own IsCrouched() read at "
				  "the same moment, so the driver reports what it observed and not what "
				  "it assumed"),
		Crouch->bStateReadBack == Pawn->IsCrouched());

	TestTrue(TEXT("the crouch beat is marked as a hold, so its record carries a "
				  "per-tick count rather than pretending to be an instant"),
		Crouch->bHoldVerb);

	// ---- (b) the arithmetic, which is positive and falsifiable. ----
	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	TestTrue(FString::Printf(
			TEXT("the crouch gait's loudness (%.4f) IS the pawn's own "
				 "GetGaitNoiseLoudness(false, true) (%.4f)"),
			Crouch->NoiseLoudness, Pawn->GetGaitNoiseLoudness(false, true)),
		FMath::IsNearlyEqual(Crouch->NoiseLoudness, Pawn->GetGaitNoiseLoudness(false, true)));

	TestTrue(FString::Printf(
			TEXT("a crouch-walk (%.4f) is BELOW StalkHearingThreshold (%.2f) - heard but "
				 "NOT obeyed, which is the whole point of the verb and the proof that "
				 "the gate discriminates"),
			Crouch->NoiseLoudness, StalkAt),
		Crouch->NoiseLoudness < StalkAt);

	TestTrue(TEXT("and unlike a landing, a crouch-walk IS a noise the product writes a "
				  "line about (`chase noise gait=crouch`, GNCharacter.cpp:2269)"),
		Crouch->bProductLogsNoise);

	// ---- the walk beside it, for contrast: the same verb, one threshold up. ----
	const FGNVerbDriverBeatResult* const Walk = FindResult(*Driver, EGNVerbDriverVerb::Walk);
	if (!TestNotNull(TEXT("the walk beat produced a record"), Walk))
	{
		return false;
	}
	TestTrue(FString::Printf(
			TEXT("the plain walk's loudness (%.4f) is AT OR ABOVE StalkHearingThreshold "
				 "(%.2f), so crouch and walk straddle it - one flag cannot satisfy both "
				 "of the two assertions above"),
			Walk->NoiseLoudness, StalkAt),
		Walk->NoiseLoudness >= StalkAt);

	// ---- and the torch, whose state read-back IS deterministic headless. ----
	AGNVerbDriver* const TorchDriver = SpawnDriver(World);
	if (!TestNotNull(TEXT("a second driver spawned for the torch case"), TorchDriver))
	{
		return false;
	}

	TArray<FGNVerbDriverBeat> TorchScript;
	TorchScript.Add(MakeBeat(EGNVerbDriverVerb::HoldFlashlight, 10.0f, 105.0f,
		TEXT("torch-drain")));
	TorchDriver->SetNightDurationSeconds(360.0f);
	TorchDriver->SetScript(TorchScript);
	TorchDriver->ResetRun();

	// On a fresh pawn the battery starts at capacity (GNCharacter.cpp:455, which
	// only happens because BeginPlay ran), so the exhausted latch is clear and
	// SetFlashlight cannot refuse at :1398.
	TestEqual(TEXT("a freshly spawned pawn's torch is full"),
		Pawn->GetFlashlightBatterySeconds(), Pawn->GetFlashlightBatteryCapacity());

	TorchDriver->AdvanceScriptTo(11.0f, Pawn);

	TestTrue(TEXT("the torch beat's state_readback is 1: the driver reports the light it "
				  "actually switched on, not the one it intended to"),
		Pawn->IsFlashlightOn());

	const FGNVerbDriverBeatResult* const Torch =
		FindResult(*TorchDriver, EGNVerbDriverVerb::HoldFlashlight);
	if (!TestNotNull(TEXT("the torch beat produced a record"), Torch))
	{
		return false;
	}
	TestTrue(TEXT("the torch record agrees with the engine"), Torch->bStateReadBack);

	// The dying-torch claim is deliberately 0. See the header: the low band is
	// 384 s of BURN away, and this hold is 105 s. Since the 2026-12-08 retune the
	// 480 s night does reach the band - at t=384 - but no beat in the default
	// script holds a torch that long, so quoting 0.35 here would still be quoting
	// a state this verb never reaches.
	TestEqual(TEXT("the torch verb claims NO noise: the dying-torch 0.35 needs 384 s of "
				   "burn, and this hold is 105 s"),
		Torch->NoiseLoudness, 0.0f);

	return true;
}

// ===========================================================================
// 5. A HOLD RE-APPLIES EVERY TICK. The plan's note (1), made load-bearing.
//
// `AddMovementInput` accumulates into a pending vector that the movement
// component consumes and clears every frame (Pawn.h:499 and :530). A ONE-SHOT
// call therefore accelerates the pawn once and then coasts - and a coasting pawn
// never crosses the 120 cm gate at GNCharacter.cpp:517-518, never emits a
// footstep, and produces a night that looks like a broken driver rather than a
// broken game. Nothing else in this file would notice that.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverHoldReappliesMovementEveryTickTest,
	"NightWithGrandpa.GNVerbDriver.HoldReappliesMovementEveryTick",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverHoldReappliesMovementEveryTickTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_hold"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Walk, 10.0f, 1.0f, TEXT("hold-forward")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Script);
	Driver->ResetRun();

	// Ten AdvanceScriptTo calls over the hold's one-second window, which is what
	// a ten-frame tick looks like. `AdvanceScriptTo` is the test seam for exactly
	// this: an actor's Tick needs a world tick, and a headless fixture has none.
	constexpr int32 Steps = 10;
	for (int32 Step = 1; Step <= Steps; ++Step)
	{
		Driver->AdvanceScriptTo(10.0f + static_cast<float>(Step) * 0.1f, Pawn);
	}

	TestEqual(TEXT("ten ticks of one hold produce exactly ONE beat record"),
		Driver->GetBeatResults().Num(), 1);

	// A COPY, not a reference. `GetBeatResults()` returns a const reference to the
	// live array, so with `&` the "the hold closed on its own duration" assertion
	// below compared an element with itself and was true for every possible
	// implementation. The copy is what gives the second read something independent
	// to compare against: an implementation that kept re-applying the closed hold
	// increments the live element and the assertion goes red.
	const FGNVerbDriverBeatResult Hold = Driver->GetBeatResults()[0];

	// THE ASSERTION. A one-shot implementation scores 1 here, or 2 at most; this
	// requires one re-application per tick.
	TestTrue(FString::Printf(
			TEXT("the hold re-applied movement at least %d times (it reports %d) - a "
				 "one-shot AddMovementInput scores 1 and produces a coasting pawn that "
				 "never emits a footstep"),
			Steps, Hold.HoldTicks),
		Hold.HoldTicks >= Steps);

	TestEqual(TEXT("the global movement counter agrees with the per-beat count"),
		Driver->GetMovementHoldTicks(), Hold.HoldTicks);

	// AND the input really is pending on the pawn, which is the observable that
	// the one-shot defect destroys: nothing consumes the vector in a headless
	// world, so a re-applied hold leaves it accumulated and non-zero.
	TestTrue(TEXT("the pawn's pending movement input vector is non-zero, so each "
				  "re-application was ACCEPTED rather than dropped"),
		Pawn->GetPendingMovementInputVector().SizeSquared() > 0.0f);

	TestTrue(TEXT("and the walk beat's state_readback is 1 for the same reason - the "
				  "record was written with this beat's own input already applied"),
		Hold.bStateReadBack);

	// The hold is now over, so the channel must be free: a second Walk beat must
	// not find the first one still running.
	Driver->AdvanceScriptTo(20.0f, Pawn);
	TestEqual(TEXT("the hold closed on its own duration"),
		Driver->GetBeatResults()[0].HoldTicks, Hold.HoldTicks);

	return true;
}

// ===========================================================================
// 6. THE DEFAULT SCRIPT'S ORDERING CONSTRAINTS.
//
// The table is data, so a designer can break it by editing a row. These three
// assertions are the constraints that make it WORK, expressed as relations
// against live product values rather than as restated numbers:
//
//   (a) the torch hold must END before listening starts, because
//       `SetListening(true)` forces the flashlight off (GNCharacter.cpp:1503-1506)
//       - so a torch hold ending on the same tick would race it and produce a
//       second, unexplained `flashlight off` line;
//   (b) every peek must sit inside a lit window, or it is refused with
//       `peek refused reason=light-off` (GNCharacter.cpp:1578) and the receipt carries a refusal
//       where it was supposed to carry a verb;
//   (c) the sprint hold must sit inside a chase window, or `UpdateSprint` refuses
//       it and the loudest verb in the game never fires. The window is read off
//       the GameMode CDO (`ChaseBeatRules[i].TriggerGameHour *
//       RealSecondsPerGameHour`), so moving the beat in the table moves this test.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverDefaultScriptRespectsItsConstraintsTest,
	"NightWithGrandpa.GNVerbDriver.DefaultScriptRespectsItsConstraints",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverDefaultScriptRespectsItsConstraintsTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_default"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	const TArray<FGNVerbDriverBeat> Rows = AGNVerbDriver::MakeDefaultParkNightScript();

	TestTrue(TEXT("the default script is not empty - an empty table would satisfy every "
				 "ordering relation below trivially"),
		Rows.Num() > 0);

	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Rows);

	// The strongest of the ordering statements, and the one a data edit breaks
	// first: not one authored row may be rejected.
	TestEqual(TEXT("EVERY default row survives validation, so none of them can be a row "
				   "the driver silently skipped"),
		Driver->GetRejections().Num(), 0);
	TestEqual(TEXT("and every row is installed"), Driver->GetScript().Num(), Rows.Num());

	const FGNVerbDriverBeat* const Torch = FindRow(*Driver, EGNVerbDriverVerb::HoldFlashlight);
	const FGNVerbDriverBeat* const Peek = FindRow(*Driver, EGNVerbDriverVerb::Peek);
	const FGNVerbDriverBeat* const Listen = FindRow(*Driver, EGNVerbDriverVerb::Listen);
	const FGNVerbDriverBeat* const Sprint = FindRow(*Driver, EGNVerbDriverVerb::Sprint);
	const FGNVerbDriverBeat* const Jump = FindRow(*Driver, EGNVerbDriverVerb::Jump);

	if (!TestNotNull(TEXT("the default script has a torch hold"), Torch)
		|| !TestNotNull(TEXT("the default script has a peek"), Peek)
		|| !TestNotNull(TEXT("the default script has a listen"), Listen)
		|| !TestNotNull(TEXT("the default script has a sprint"), Sprint)
		|| !TestNotNull(TEXT("the default script has a jump"), Jump))
	{
		return false;
	}

	// ---- (a) torch first, listening last, and not on the same tick. ----
	const float TorchEnds = Torch->StartTimeSeconds + Torch->DurationSeconds;
	TestTrue(FString::Printf(
			TEXT("the torch hold ENDS (%.1f s) STRICTLY BEFORE listening starts "
				 "(%.1f s): SetListening(true) forces the flashlight off "
				 "(GNCharacter.cpp:1503-1506), so a torch hold that ended on the same "
				 "tick would race it and log a second, unexplained switch"),
			TorchEnds, Listen->StartTimeSeconds),
		TorchEnds < Listen->StartTimeSeconds);

	// ---- (b) the peek sits inside the lit window. ----
	TestTrue(FString::Printf(
			TEXT("the peek (%.1f..%.1f s) is entirely inside the lit window "
				 "(%.1f..%.1f s), so it is not refused with `peek refused "
				 "reason=light-off` (GNCharacter.cpp:1578)"),
			Peek->StartTimeSeconds, Peek->StartTimeSeconds + Peek->DurationSeconds,
			Torch->StartTimeSeconds, TorchEnds),
		Peek->StartTimeSeconds >= Torch->StartTimeSeconds
		&& (Peek->StartTimeSeconds + Peek->DurationSeconds) <= TorchEnds);

	// ---- (c) the sprint sits inside a chase window. ----
	const float ChaseStart = ChaseWindowStartSeconds(0);
	const float ChaseEnd = ChaseWindowEndSeconds(0);
	AddInfo(FString::Printf(
		TEXT("CHASE_1 window %.1f..%.1f s (read off the GameMode CDO); sprint hold is "
			 "%.1f..%.1f s"),
		ChaseStart, ChaseEnd,
		Sprint->StartTimeSeconds, Sprint->StartTimeSeconds + Sprint->DurationSeconds));

	TestTrue(TEXT("the GameMode has a CHASE_1 row to check the sprint against"),
		ChaseStart >= 0.0f);

	TestTrue(FString::Printf(
			TEXT("the sprint hold (%.1f..%.1f s) is entirely inside CHASE_1 "
				 "(%.1f..%.1f s), because outside that window UpdateSprint refuses "
				 "and SetSprintHeld achieves nothing"),
			Sprint->StartTimeSeconds, Sprint->StartTimeSeconds + Sprint->DurationSeconds,
			ChaseStart, ChaseEnd),
		Sprint->StartTimeSeconds >= ChaseStart
		&& (Sprint->StartTimeSeconds + Sprint->DurationSeconds) <= ChaseEnd);

	// ---- and the jump is the FIRST thing in the night, because it is the
	//      cheapest unblock and there is no reason to spend a later beat on it. ----
	// "Earliest in the night" is a claim about the WHOLE table, so it is checked
	// against the minimum over every installed row, not against one neighbour.
	// Comparing it with the torch alone (the old form) would pass a new row
	// placed before the jump at any time other than t=10.
	float EarliestStart = TNumericLimits<float>::Max();
	for (const FGNVerbDriverBeat& Row : Driver->GetScript())
	{
		EarliestStart = FMath::Min(EarliestStart, Row.StartTimeSeconds);
	}
	TestEqual(TEXT("the jump is the earliest beat in the night (against the minimum over the "
				   "installed script, not against a single neighbour)"),
		Jump->StartTimeSeconds, EarliestStart, 0.0f);

	// ---- the jump really is a CHARGE, read live rather than typed. ----
	// The message used to call this "the loudest gate-opener in the script", which
	// is FALSE on the product's own values (the sprint's footstep is
	// 0.55 * 3.0 = 1.65; the landing is 0.9) and was never asserted anyway. Say
	// what is checked: the jump opens the Charge gate from a standstill, i.e.
	// without needing the velocity gate.
	TestTrue(FString::Printf(
			TEXT("the jump's landing noise (%.4f) clears ChargeHearingThreshold (%.2f), so the "
				 "no-movement beat opens the Charge gate without the velocity gate"),
			GetDefault<AGNCharacter>()->GetLandingNoiseLoudness(),
			GetDefault<AGNThreat>()->ChargeHearingThreshold),
		GetDefault<AGNCharacter>()->GetLandingNoiseLoudness()
			>= GetDefault<AGNThreat>()->ChargeHearingThreshold);

	return true;
}

// ===========================================================================
// 7. THE BATTERY CROSSES EVERY BAND IN THE LAST MINUTES - AND DIES AT DAWN.
//
// ⛔ THIS TEST USED TO ASSERT THE OPPOSITE, AND THE P1-2 RETUNE MADE IT FALSE.
// At 60 s/game-hour the night was 360 s and the capacity is 480 s of burn, so
// `battery exhausted darkFor=` could not appear in a night and the torch never
// left band Full: a harness that waited for either waited forever and then
// reported the torch as broken. Since 2026-12-08 the night is 480 s (6 x 80,
// owner_rulings_2026-12-08.md #3), so a torch held from t=0 burns down to
// exactly zero AT dawn: Full until t=384, Low from t=385, Critical from t=457,
// Empty and exhausted at t=480. Every one of those boundaries is asserted below
// against the SHIPPED integrator, not against arithmetic done in a comment -
// and the renamed test is the falsifiable form of the new claim rather than of
// the one it was written for.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverBatteryBandCrossesThresholdsTest,
	"NightWithGrandpa.GNVerbDriver.BatteryBandCrossesItsThresholdsInTheLastMinutes",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverBatteryBandCrossesThresholdsTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_battery"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn))
	{
		return false;
	}

	const float Capacity = Pawn->GetFlashlightBatteryCapacity();
	const float NightSeconds = 6.0f * GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour;

	AddInfo(FString::Printf(
		TEXT("capacity=%.1f, night=%.1f s, starts at band=%d"),
		Capacity, NightSeconds, static_cast<int32>(Pawn->GetBatteryBand())));

	TestEqual(TEXT("BeginPlay filled the battery to capacity (GNCharacter.cpp:455)"),
		Pawn->GetFlashlightBatterySeconds(), Capacity);

	// The checkpoints below are transcribed against the shipped 480-unit
	// capacity; if a designer retunes it, this line fails FIRST and says why.
	TestEqual(TEXT("the transcription below assumes the shipped 480-unit capacity"),
		Capacity, 480.0f);

	// Light the torch and drain it at 1 s per step, checking the band at each
	// boundary the product's own thresholds define (Low 0.20, Critical 0.05).
	Pawn->SetFlashlight(true);
	TestTrue(TEXT("the torch lit"), Pawn->IsFlashlightOn());

	auto DrainSeconds = [Pawn](int32 Count)
	{
		for (int32 Step = 0; Step < Count; ++Step)
		{
			// Public and deliberate (GNCharacter.h:316-334): the one place the
			// battery changes, exposed so a test can drive it without a world tick.
			Pawn->UpdateFlashlightBattery(1.0f);
		}
	};

	// ---- t=384: 96 units left, and the low band opens strictly BELOW 96. ----
	DrainSeconds(384);
	TestEqual(TEXT("384 s of burn leaves exactly 96 units"),
		Pawn->GetFlashlightBatterySeconds(), 96.0f, 0.0f);
	TestTrue(TEXT("96/480 is still band Full: the low threshold is a strict <, so the "
				  "edge itself belongs to Full"),
		Pawn->GetBatteryBand() == EGNBatteryBand::Full);

	// ---- t=385: the dying-bulb warning fires inside a shipped night for the
	//      first time - the 480 s retune is what moved this moment inside one. ----
	DrainSeconds(1);
	TestTrue(FString::Printf(
			TEXT("one second later (%.1f units, %.1f %% of capacity) the low band opens - "
				 "the dying-torch warning at GNCharacter.cpp:2193 is reachable in a "
				 "standard night, and only since the 480 s retune"),
			Pawn->GetFlashlightBatterySeconds(),
			Pawn->GetFlashlightBatteryNormalized() * 100.0f),
		Pawn->GetBatteryBand() == EGNBatteryBand::Low);

	// ---- t=456: 24 units = exactly 0.05, still Low; t=457 is Critical. ----
	DrainSeconds(456 - 385);
	TestEqual(TEXT("456 s of burn leaves exactly 24 units"),
		Pawn->GetFlashlightBatterySeconds(), 24.0f, 0.0f);
	TestTrue(TEXT("24/480 is exactly the Critical threshold, also a strict <, so this "
				  "instant is still Low"),
		Pawn->GetBatteryBand() == EGNBatteryBand::Low);

	DrainSeconds(1);
	TestTrue(TEXT("457 s of burn is Critical"),
		Pawn->GetBatteryBand() == EGNBatteryBand::Critical);

	// ---- t=480: zero units, Empty, and the hard cutoff latches. ----
	DrainSeconds(480 - 457);
	const float Left = Pawn->GetFlashlightBatterySeconds();
	TestEqual(TEXT("a whole night of lit torch ends at exactly zero charge"),
		Left, 0.0f, 0.0f);
	TestTrue(TEXT("the band at zero is Empty"),
		Pawn->GetBatteryBand() == EGNBatteryBand::Empty);
	TestTrue(FString::Printf(
			TEXT("the exhaustion latch is SET at dawn: 480 units at 1.0/s is exactly the "
				 "%.1f s night, so the torch dies at 6:00 and `battery exhausted "
				 "darkFor=` (GNCharacter.cpp:2674) is a reachable line in a standard "
				 "night - the pre-retune test asserted the reverse"),
			NightSeconds),
		Pawn->IsBatteryExhausted());
	TestFalse(TEXT("and the torch was force-cut by the hard cutoff rather than left on"),
		Pawn->IsFlashlightOn());

	// ---- and the pure model agrees with the stepped one. ----
	const float Modelled = AGNCharacter::IntegrateBatteryCharge(
		Capacity, Capacity,
		/*InRecoverSeconds=*/ 0.0f,   // irrelevant while bSpending is true
		/*InDrainRate=*/ 1.0f,
		/*bSpending=*/ true,
		/*bRecovering=*/ false,
		NightSeconds);
	TestTrue(FString::Printf(
			TEXT("the stepped drain (%.2f) and the pure integrator in one step (%.2f) "
				 "agree to within a second of charge, so the loop above is measuring "
				 "the shipped model and not accumulating its own error"),
			Left, Modelled),
		FMath::IsNearlyEqual(Left, Modelled, 1.0f));

	return true;
}

// ===========================================================================
// 8. THE TERMINAL LINE IS A CONTRACT THE HARNESS CAN POLL.
//
// `_staging/run_level_pie.ps1` has no bucket for any player verb
// (Research/live_pie_night_plan_2026-10-04.md §3), which is the mechanical reason
// outcome #5 never got a receipt. The harness needs ONE string, printed once,
// after every beat has either fired or been accounted for. This asserts that
// string exists and carries the four numbers a triage reader needs.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverTerminalLineIsAPollableContractTest,
	"NightWithGrandpa.GNVerbDriver.TerminalLineIsAPollableContract",
	GNVerbDriverTestPrivate::GNVerbDriverTestFlags)

bool FGNVerbDriverTerminalLineIsAPollableContractTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_terminal"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(AGNVerbDriver::MakeDefaultParkNightScript());
	Driver->ResetRun();

	TestFalse(TEXT("a driver that has not run has not finished"),
		Driver->HasFinished());

	// Step the whole default script in 2 s increments, which is what a tick does.
	for (int32 Step = 1; Step <= 100; ++Step)
	{
		Driver->AdvanceScriptTo(static_cast<float>(Step) * 2.0f, Pawn);
	}

	TestTrue(TEXT("running the default script reaches the terminal state"),
		Driver->HasFinished());

	const FString Line = Driver->GetFinishedLogLine();

	AddInfo(Line);

	// The string the harness greps for, plus the four counts that turn "the night
	// ran" into "the driver did its whole job".
	TestTrue(TEXT("the terminal line carries the exact token the harness polls for"),
		Line.Contains(TEXT("verbdriver FINISHED")));
	TestTrue(TEXT("...the number of beats applied"), Line.Contains(TEXT("beats_applied=")));
	TestTrue(TEXT("...the number of beats refused"), Line.Contains(TEXT("beats_rejected=")));
	TestTrue(TEXT("...the movement re-application count, which is the number that "
				  "catches a one-shot AddMovementInput"),
		Line.Contains(TEXT("movement_hold_ticks=")));
	TestTrue(TEXT("...and the script clock, so a reader can tell a short script from "
				  "a truncated one"),
		Line.Contains(TEXT("t_script=")));

	// The whole default script ran, so all nine rows fired and none was refused.
	TestEqual(TEXT("every default row fired"), Driver->GetBeatResults().Num(),
		Driver->GetScript().Num());
	TestEqual(TEXT("and none was refused"), Driver->GetRejections().Num(), 0);

	// And the run actually moved the pawn, which is the thing a PIE night needs
	// and the thing no field assertion would have caught.
	TestTrue(FString::Printf(
			TEXT("the default script requested movement %d times across the night, so a "
				 "live run will cross the 120 cm footstep gate (GNCharacter.cpp:517-518) "
				 "and emit `chase noise gait=`"),
			Driver->GetMovementHoldTicks()),
		Driver->GetMovementHoldTicks() > 0);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS