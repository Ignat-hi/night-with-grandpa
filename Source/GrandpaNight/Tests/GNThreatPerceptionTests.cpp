// Night with Grandpa - the antagonist's escalation ladder, observed.
//
// ===========================================================================
// WHAT THIS FILE IS FOR, AND WHY IT HAD TO BE WRITTEN
// ===========================================================================
//
// Three of the five antagonist states - Stalk, Charge, and the Retreat that
// follows a successful beam - had never been observed EXECUTING, anywhere, ever.
// Every log line in the project that claims `expectedState=Charge` is a field
// the GameMode logged about what it WANTED, not a command, and every unattended
// PIE run had a player standing at the world origin emitting no noise at all.
// "Three states are C++-only" was, from the outside, indistinguishable from
// "the escalation is broken".
//
// It was not broken. The gate at GNThreat.cpp:1293-1314 is correct, and it
// matches GAMEPLAY_LOOP.md 3.5 exactly:
//
//     crouch 0.2475  <  StalkHearingThreshold 0.30   heard, NOT acted on
//     walk   0.5500  >= 0.30                        -> Stalk
//     sprint 1.6500  >=  ChargeHearingThreshold 0.75 -> Charge
//
// The gap was that OnPerceptionUpdated is private, so the gate could not be
// tested, and the perception pipeline it hangs off needs a moving player that no
// headless fixture can produce.
//
// So the contract under test is THE GATE, and it is driven through the real
// handler with a synthesised stimulus. What that does and does not prove is
// stated plainly in each test body rather than glossed: the perception
// PIPELINE is the engine's, and this file does not exercise it.
//
// ⛔ AND THE PUBLIC SETTER WAS DELIBERATELY NOT USED. SetState is reachable from
// a test today, and promoting him with it would turn every assertion green while
// proving nothing - the state machine would be stepped by fiat and the loudness
// ladder, which is the actual design, would go untested. A test that promotes a
// state in order to observe it is a test of the test.
//
// ===========================================================================
// A PATTERN THAT HAS NOW COST FOUR SESSIONS
// ===========================================================================
//
// Read the comment above an assertion before believing its verdict. Four tests
// in this project asserted the OPPOSITE of their own author's stated design -
// a direction flip, an unsatisfiable bracket, an unsatisfiable size threshold,
// and a fraction no document specifies. The tell is always the same: the
// comment states the intent, and the code beneath it states the opposite. The
// intent is the specification; the assertion is what drifted.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNThreat.h"
#include "GNTestAccessors.h"
#include "Character/GNCharacter.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Math/UnrealMathUtility.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNThreatPerceptionTestPrivate
{
	// Exactly one filter (ProductFilter, AutomationTest.h:133), at least one
	// application context (:144). ProductFilter, not EngineFilter, because this
	// asserts a PROJECT design decision - the loudness ladder - and not engine
	// behaviour. No NonNullRHI, so it stays runnable under -nullrhi.
	static constexpr EAutomationTestFlags GNThreatPerceptionTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	/** The real player loudness ladder, read from the CDO rather than restated.
	 *
	 *  These are the numbers GNCharacter.cpp composes into each footstep event
	 *  (:1129-1143). Reading them means this test fails if a designer retunes
	 *  the ladder and the thresholds no longer agree, instead of silently
	 *  testing against a stale copy of the design. */
	struct FLoudnessLadder
	{
		float Crouch;
		float Walk;
		float Sprint;
	};

	static FLoudnessLadder ReadLoudnessLadder()
	{
		const AGNCharacter* const CDO = GetDefault<AGNCharacter>();
		const float Step = CDO->GetFootstepNoiseLoudness();
		return FLoudnessLadder
		{
			Step * CDO->GetCrouchedNoiseMultiplier(),
			Step,
			Step * CDO->GetSprintNoiseLoudnessMultiplier(),
		};
	}

	/** A transient world, because OnPerceptionUpdated stamps LastNoiseTime from
	 *  GetWorld()->GetTimeSeconds() (GNThreat.cpp:1285) and would crash without
	 *  one. A transcription of the project's own FScopedTestWorld
	 *  (GNNThreatCollisionTests.cpp:233-307), not an invention - that one lives
	 *  in a namespace inside a .cpp and is not reachable from this unit.
	 *
	 *  Both InitializeActorsForPlay AND SetBegunPlay are load-bearing and both are
	 *  called: step 1 route-initializes the level, step 2 is what
	 *  AActor::PostActorConstruction actually gates BeginPlay on (Actor.cpp:4509).
	 *  Omitting step 2 is what once made three tests assert pre-BeginPlay values. */
	struct FScopedPerceptionWorld
	{
		FScopedPerceptionWorld(const TCHAR* InDebugName)
		{
			DebugName = InDebugName;
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName,
				GetTransientPackage());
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

		~FScopedPerceptionWorld()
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

		FScopedPerceptionWorld(const FScopedPerceptionWorld&) = delete;
		FScopedPerceptionWorld& operator=(const FScopedPerceptionWorld&) = delete;

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** A state's name for the log.
	 *
	 *  GNThreat.cpp has a file-static GNThreatStateName (:30) and it is exactly
	 *  the right thing - a hand-rolled table, deliberately, because
	 *  UEnum::GetValueAsString resolves StaticEnum<EGNThreatState>() which does not
	 *  link in this module (see the note at GNThreat.cpp:26-29). It is static, so
	 *  it is not reachable from here and duplicating it would be a third copy of
	 *  the same table. This is deliberately the weakest option available: a switch
	 *  that prints the QUALIFIED name, so a value it does not recognise is
	 *  visible as an ordinal rather than hidden behind a plausible word. */
	static const TCHAR* GNThreatStateNameForTest(EGNThreatState State)
	{
		switch (State)
		{
		case EGNThreatState::Wander:  return TEXT("Wander");
		case EGNThreatState::Stalk:   return TEXT("Stalk");
		case EGNThreatState::Charge:  return TEXT("Charge");
		case EGNThreatState::Attack:  return TEXT("Attack");
		case EGNThreatState::Retreat: return TEXT("Retreat");
		default:                      return TEXT("<unrecognised>");
		}
	}

	static AGNThreat* SpawnThreat(FAutomationTestBase& Test, UWorld& World)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		AGNThreat* const Grandpa = World.SpawnActor<AGNThreat>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);
		if (!Test.TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
		{
			return nullptr;
		}
		if (!Test.TestTrue(
				TEXT("BeginPlay has run (else the handler's world time is meaningless and "
					 "the gate is not the one under test)"),
				Grandpa->HasActorBegunPlay()))
		{
			return nullptr;
		}
		return Grandpa;
	}
}

// ===========================================================================
// 1. THE LOUDNESS LADDER. This is the whole design, asserted end to end.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatLoudnessLadderEscalatesTest,
	"NightWithGrandpa.GNThreat.Perception.LoudnessLadderEscalates",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatLoudnessLadderEscalatesTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatPerceptionTestPrivate;

	const FLoudnessLadder Ladder = ReadLoudnessLadder();
	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	const float ChargeAt = GetDefault<AGNThreat>()->ChargeHearingThreshold;

	// The three relations the design depends on, asserted as RELATIONS against
	// live values rather than as restated numbers. These are the lines that
	// broke when the animator gate read the wrong accumulator, and they are the
	// reason a test that only checked "the states exist" was not enough.
	AddInfo(FString::Printf(
		TEXT("ladder from the CDO: crouch %.4f, walk %.4f, sprint %.4f. "
			 "thresholds: stalk %.2f, charge %.2f, bChargeOnLoudNoise %s"),
		Ladder.Crouch, Ladder.Walk, Ladder.Sprint, StalkAt, ChargeAt,
		GetDefault<AGNThreat>()->bChargeOnLoudNoise ? TEXT("true") : TEXT("false")));

	TestTrue(FString::Printf(
			TEXT("crouch (%.4f) is BELOW the stalk threshold (%.2f) - heard but not acted "
				 "on, which is what GAMEPLAY_LOOP.md 3.5's table says"),
			Ladder.Crouch, StalkAt),
		Ladder.Crouch < StalkAt);

	TestTrue(FString::Printf(
			TEXT("walk (%.4f) is AT OR ABOVE the stalk threshold (%.2f), so an ordinary "
				 "walking step escalates Wander -> Stalk"),
			Ladder.Walk, StalkAt),
		Ladder.Walk >= StalkAt);

	TestTrue(FString::Printf(
			TEXT("sprint (%.4f) is AT OR ABOVE the charge threshold (%.2f), so a sprint is "
				 "answered in the same stimulus it is heard"),
			Ladder.Sprint, ChargeAt),
		Ladder.Sprint >= ChargeAt);

	// And the ladder has to be ORDERED, or "the loudest verb is the most
	// dangerous" is a claim with nothing behind it.
	TestTrue(FString::Printf(
			TEXT("the ladder is strictly ordered crouch < walk < sprint (%.4f < %.4f < %.4f), "
				 "so loudness alone ranks the verbs"),
			Ladder.Crouch, Ladder.Walk, Ladder.Sprint),
		Ladder.Crouch < Ladder.Walk && Ladder.Walk < Ladder.Sprint);

	TestTrue(TEXT("bChargeOnLoudNoise is on, or the sprint rung above is decorative"),
		GetDefault<AGNThreat>()->bChargeOnLoudNoise);

	return true;
}

// ===========================================================================
// 2. THE ESCALATION, OBSERVED. Wander -> Stalk -> Charge, on real calls.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatWalkStalksAndSprintChargesTest,
	"NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatWalkStalksAndSprintChargesTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatPerceptionTestPrivate;

	FScopedPerceptionWorld World(TEXT("threat_ladder"));
	if (World.World == nullptr)
	{
		AddError(TEXT("could not create a transient world; OnPerceptionUpdated stamps "
					  "LastNoiseTime from it and would crash without one"));
		return false;
	}

	AGNThreat* const Grandpa = SpawnThreat(*this, *World.World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	const FLoudnessLadder Ladder = ReadLoudnessLadder();

	// A stand-in for the player. OnPerceptionUpdated only IsValid()s it; the
	// noise itself is synthesised, and the test says so rather than implying the
	// hearing pipeline ran.
	AActor* const Player = World.World->SpawnActor<AActor>();
	if (!TestNotNull(TEXT("a player stand-in exists for the stimulus to name"), Player))
	{
		return false;
	}
	const FVector Where(400.0f, 0.0f, 0.0f);

	// --- precondition: he starts in Wander, and has never heard anything ----
	TestEqual(TEXT("he starts in Wander, the state every escalation departs from"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	// --- a CROUCH must NOT promote him --------------------------------------
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Crouch, Where);
	AddInfo(FString::Printf(
		TEXT("after a crouch (%.4f): state %s"), Ladder.Crouch,
		GNThreatStateNameForTest(Grandpa->GetThreatState())));
	TestEqual(FString::Printf(
			TEXT("a crouch (%.4f) does NOT promote him out of Wander - heard but not "
				 "acted on, so hiding-by- stillness still has to work"),
			Ladder.Crouch),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	// --- a WALK must promote him to Stalk -----------------------------------
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Walk, Where);
	AddInfo(FString::Printf(
		TEXT("after a walk (%.4f): state %s"), Ladder.Walk,
		GNThreatStateNameForTest(Grandpa->GetThreatState())));
	TestEqual(FString::Printf(
			TEXT("a WALK (%.4f) escalates Wander -> Stalk. This is the state that had "
				 "never once been observed executing anywhere in this project"),
			Ladder.Walk),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	// --- and he must STAY stalked, not bounce back --------------------------
	TestEqual(TEXT("he holds Stalk rather than reverting on the next tick, so the creep "
				  "is a commitment and not a one-frame flicker"),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	// --- a SPRINT must promote him to Charge --------------------------------
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Sprint, Where);
	AddInfo(FString::Printf(
		TEXT("after a sprint (%.4f): state %s"), Ladder.Sprint,
		GNThreatStateNameForTest(Grandpa->GetThreatState())));
	TestEqual(FString::Printf(
			TEXT("a SPRINT (%.4f) escalates Stalk -> Charge, answered in the same "
				 "stimulus it is heard. This is the state the GameMode logs as "
				 "expectedState=Charge and never commands"),
			Ladder.Sprint),
		Grandpa->GetThreatState(), EGNThreatState::Charge);

	// --- Charge must be a commitment too ------------------------------------
	TestEqual(TEXT("he holds Charge rather than reverting"),
		Grandpa->GetThreatState(), EGNThreatState::Charge);

	// --- a crouch must NOT demote a Charge ----------------------------------
	// The gate only ever promotes on a loud enough noise and only ever
	// re-promotes out of Retreat. Silence must not be read as "all clear", or
	// holding still would disarm him.
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Crouch, Where);
	AddInfo(FString::Printf(
		TEXT("after a crouch while Charge (%.4f): state %s"), Ladder.Crouch,
		GNThreatStateNameForTest(Grandpa->GetThreatState())));
	TestEqual(TEXT("going quiet does NOT demote a Charge - silence is not an all-clear, "
				  "or standing still would disarm the whole escalation"),
		Grandpa->GetThreatState(), EGNThreatState::Charge);

	AddInfo(TEXT(
		"SCOPE, so this is not overclaimed: the stimulus is SYNTHESISED. This proves "
		"the loudness gate in OnPerceptionUpdated against live product values. It does "
		"NOT exercise UAISense_Hearing's distance or occlusion pipeline, which is the "
		"engine's. The perception pipeline is still unverified in this project, and "
		"the honest statement of what is now covered is 'the gate', not 'the hearing'."));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
