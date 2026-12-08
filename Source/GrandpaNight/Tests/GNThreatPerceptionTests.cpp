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
// It was not broken. The gate at GNThreat.cpp:1889-1910 is correct, and it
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
#include "NavigationSystem.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

// The nav-probe seam, defined in GNThreat.cpp. Forward-declared rather than
// pulled in from a header on purpose: GNThreat.h is not this change's to widen,
// and these are world-free query helpers that no shipping caller outside
// GNProjectMoveDestination should be reaching for. See the section header on the
// nav probe tests for why a namespace-scope seam needs no accessor struct.
namespace GNThreatNavProbe
{
	float VerticalSnapBudgetCm();
	FVector QueryExtent();
	bool AcceptsProjection(const FVector& Desired, const FVector& Projected);
}

namespace GNThreatPerceptionTestPrivate
{
	// Exactly one filter (ProductFilter, AutomationTest.h:140), at least one
	// application context (:151). ProductFilter, not EngineFilter, because this
	// asserts a PROJECT design decision - the loudness ladder - and not engine
	// behaviour. No NonNullRHI, so it stays runnable under -nullrhi.
	static constexpr EAutomationTestFlags GNThreatPerceptionTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	/** The real player loudness ladder, read from the CDO rather than restated.
	 *
	 *  These are the numbers GNCharacter.cpp composes into each footstep event
	 *  (:2248-2249). Reading them means this test fails if a designer retunes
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
	 *  GetWorld()->GetTimeSeconds() (GNThreat.cpp:1881) and would crash without
	 *  one. A transcription of the project's own FScopedTestWorld
	 *  (GNNThreatCollisionTests.cpp:255-332), not an invention - that one lives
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
	 *  GNThreat.cpp has a file-static GNThreatStateName (:34) and it is exactly
	 *  the right thing - a hand-rolled table, deliberately, because
	 *  UEnum::GetValueAsString resolves StaticEnum<EGNThreatState>() which does not
	 *  link in this module (see the note at GNThreat.cpp:30-33). It is static, so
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

	/** Step the world, which is how an actor's Tick actually runs.
	 *
	 *  AGNThreat::Tick is protected (GNThreat.h:361), so a test cannot call it
	 *  directly, and driving the world is also the honest route: it exercises
	 *  the tick registration the shipped game uses rather than a hand-rolled
	 *  call the game never makes. */
	static void TickWorld(UWorld& World, int32 Steps, float DeltaSeconds = 1.0f / 60.0f)
	{
		for (int32 Step = 0; Step < Steps; ++Step)
		{
			World.Tick(ELevelTick::LEVELTICK_All, DeltaSeconds);
		}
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

	// --- and a QUIETER noise must not shake him out of Stalk ----------------
	// The old form re-read GetThreatState() here with nothing between the reads,
	// so it was the identical call on an unchanged object and could not fail on
	// its own. A below-threshold stimulus is a real input the gate must ignore:
	// silence (or a crouch) is not an all-clear.
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Crouch, Where);
	TestEqual(TEXT("a below-threshold noise heard while stalking does not demote him - "
				  "the creep is a commitment, not a one-frame flicker"),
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

	// (The former duplicate "he holds Charge" read is deleted: it re-read the same
	// field with nothing between the reads and could not fail. The commitment
	// property is genuinely exercised by the crouch-after-Charge stimulus below.)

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

// ===========================================================================
// 2b. THE STAGED HOLD. CS_03_Dawn's containment, at the threat seam.
//
// The dawn shot is behaviour-sensitive: AFTER1 and AFTER2 used the SAME camera
// and light, and AFTER2 failed its eye count only because the antagonist's route
// differed (1.44 deg -> 22.39 deg over 55 samples, 6/55 outside the half-FOV).
// The containment holds him on a measured mark for the 11 s cut. These tests pin
// the two halves that can be decided headlessly: the pose does not drift, and
// the AI cannot promote him while the hold is on.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatStagedHoldPinsTheMarkTest,
	"NightWithGrandpa.GNThreat.Staging.StagedHoldPinsTheMark",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatStagedHoldPinsTheMarkTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatPerceptionTestPrivate;

	FScopedPerceptionWorld World(TEXT("threat_staged_hold"));
	if (World.World == nullptr)
	{
		AddError(TEXT("could not create a transient world; the tick guard cannot be exercised "
					  "without one"));
		return false;
	}

	AGNThreat* const Grandpa = SpawnThreat(*this, *World.World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	const FVector Mark(624.0f, 1197.0f, 348.2f);
	const float Yaw = -50.8f;

	TestFalse(TEXT("he is not staged before BeginStagedHold"), Grandpa->IsStagedHold());
	TestEqual(TEXT("and he starts in Wander, the state the dawn cut finds him in"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	Grandpa->BeginStagedHold(Mark, Yaw);
	TestTrue(TEXT("BeginStagedHold raises the staged flag"), Grandpa->IsStagedHold());

	// ⛔ THE SETUP IS THE ASSERTION'S NEGATIVE CONTROL. He is moved 700 cm off
	// the mark BEFORE the ticks below, so "did not drift" cannot be satisfied by
	// a guard that never ran. A test that began the hold on the mark and then
	// asserted the mark would pass with the whole tick guard deleted.
	Grandpa->SetActorLocation(FVector::ZeroVector, /*bSweep=*/false,
		/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);
	Grandpa->SetActorRotation(FRotator::ZeroRotator);

	TickWorld(*World.World, 5);

	const FVector After = Grandpa->GetActorLocation();
	const float Dz = After.Z - Mark.Z;
	TestTrue(FString::Printf(
			TEXT("after 5 ticks the guard has re-pinned him to the mark: (%.2f, %.2f, %.2f) "
				 "vs authored (%.1f, %.1f, %.1f)"),
			After.X, After.Y, After.Z, Mark.X, Mark.Y, Mark.Z),
		FVector::Dist2D(After, Mark) < 1.0f);

	// Z tolerance is one frame of gravity, not zero: the re-pin happens inside
	// the actor tick and the character movement component may step after it in
	// the same frame. The drift therefore cannot exceed a single frame's fall,
	// which is what this bound asserts; a guard that did not run would leave him
	// at Z=0 and fail by hundreds of cm.
	TestTrue(FString::Printf(TEXT("and Z is held to within one frame of gravity: |dz|=%.3f cm"), Dz),
		FMath::Abs(Dz) < 5.0f);

	const float YawAfter = Grandpa->GetActorRotation().GetNormalized().Yaw;
	TestTrue(FString::Printf(TEXT("the yaw is re-pinned too: %.2f deg vs authored %.1f"),
			YawAfter, Yaw),
		FMath::Abs(FRotator::NormalizeAxis(YawAfter - Yaw)) < 1.0f);

	TestEqual(TEXT("and five staged ticks did not change the state"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	Grandpa->EndStagedHold();
	TestFalse(TEXT("EndStagedHold clears the flag"), Grandpa->IsStagedHold());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatStagedHoldSuspendsAndRestoresPerceptionTest,
	"NightWithGrandpa.GNThreat.Staging.StagedHoldSuspendsAndRestoresPerception",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatStagedHoldSuspendsAndRestoresPerceptionTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatPerceptionTestPrivate;

	FScopedPerceptionWorld World(TEXT("threat_staged_perception"));
	if (World.World == nullptr)
	{
		AddError(TEXT("could not create a transient world; OnPerceptionUpdated stamps "
					  "LastNoiseTime from it"));
		return false;
	}

	AGNThreat* const Grandpa = SpawnThreat(*this, *World.World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	AActor* const Player = World.World->SpawnActor<AActor>();
	if (!TestNotNull(TEXT("a player stand-in exists for the stimulus to name"), Player))
	{
		return false;
	}

	const FLoudnessLadder Ladder = ReadLoudnessLadder();
	const FVector Where(400.0f, 0.0f, 0.0f);

	if (!TestNotNull(TEXT("the perception component exists"), Grandpa->Perception.Get()))
	{
		return false;
	}

	// bAutoActivate is set on this component in AGNThreat's constructor
	// (GNThreat.cpp:957), so a false here is a fixture fault and not a staging
	// result - and the two transitions below are only meaningful from TRUE.
	TestTrue(TEXT("the perception component is ACTIVE before staging"), Grandpa->Perception->IsActive());

	Grandpa->BeginStagedHold(FVector(624.0f, 1197.0f, 348.2f), -50.8f);
	TestFalse(TEXT("BeginStagedHold deactivates the perception component"),
		Grandpa->Perception->IsActive());

	// ⛔ THE ASSERTION THAT MATTERS ON THIS ENGINE, and the reason the handler
	// carries a bStagedHold gate: UAIPerceptionComponent overrides neither
	// Activate nor Deactivate, so the component flag alone does NOT stop a
	// stimulus reaching OnPerceptionUpdated (see GNThreat.h). This stimulus is
	// the same one the ladder test uses to reach Charge from Wander, so if the
	// hold were not a real suspension the state would move right here.
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Sprint, Where);
	TestEqual(FString::Printf(
			TEXT("a SPRINT (%.4f) delivered while staged does NOT promote him"),
			Ladder.Sprint),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	TickWorld(*World.World, 2);
	TestEqual(TEXT("and two ticks later he is still in Wander - the tick guard stops "
				   "TransitionCheck too"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	Grandpa->EndStagedHold();
	TestTrue(TEXT("release reactivates the perception component"),
		Grandpa->Perception->IsActive());

	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Sprint, Where);
	TestEqual(TEXT("and the SAME sprint is answered after release: perception is restored, "
				   "not merely logged as restored"),
		Grandpa->GetThreatState(), EGNThreatState::Charge);

	return true;
}

// ===========================================================================
// 3. THE NAV PROBE. A projection must not change floors, and three states
//    had no rule saying so.
//
// ===========================================================================
//
// WHY A NAV QUERY LIVES UNDER THE Perception ROOT, because that looks wrong.
//
// GNProjectMoveDestination is fed by perception. Stalk aims at
// LastKnownNoiseLocation - a stimulus product - and Charge aims at
// Player->GetActorLocation(), the target of the very stimuli the ladder above
// escalates on. The query that consumes those two goals is the tail of the same
// chain, so its contract belongs beside the gate that produces them. The file
// owns one subject: "what the antagonist does with what he perceived".
//
// ⛔ AND THE HEADLINE IS A REFUTATION, NOT A FIX. The bug as reported was that
// the 200 cm uniform cube let a goal on a deck at z=520 project DOWN onto the
// ground floor, so the antagonist arrived 500 cm below the player and believed
// he had succeeded. That does not happen, and the engine tree says so twice:
//
//   DetourNavMeshQuery.cpp:1291    if (h > localExtents[1]) continue;
//   PImplRecastNavMesh.cpp:2013    && -ModifiedExtent.Z <= ClosestPointDelta.Z
//                                        && ClosestPointDelta.Z <= ModifiedExtent.Z
//
// `findNearestPoly2D` scores candidates by horizontal distance
// (DetourNavMeshQuery.cpp:1288) but FILTERS them by vertical extent at :1291,
// where `h` is Recast's Y axis = UE's Z. 520 > 200, so the ground-floor polygon
// is discarded before it can be scored and ProjectPointToNavMesh returns false.
// GNProjectMoveDestination already turned that into "issue no request at all".
//
// So what was actually wrong is narrower and is what these tests pin:
//
//   A. The bound existed only as a side effect of one constant serving X, Y and
//      Z. Retune the horizontal reach - which the function's own comment records
//      as a live need at 50/74/105/113 cm - and the VERTICAL snap moves with it,
//      which on any deck pitch below the new value re-opens exactly this hole.
//   B. Nothing tied the number to the project's own stated snap, so it was one
//      more literal free to drift.
//   C. ⛔ AND THE REFUSAL WAS SILENT, which is the expensive half. The
//      GNLogNavRequest call sat INSIDE the guard that issues the request, so a
//      querier that could not reach the player's floor logged nothing, moved
//      nothing, and stood still while the chase contact test counted the gap to
//      LoseDistanceCm. From outside that reads as "CHASE_2 ended LosesHim" - a
//      gameplay outcome - when the cause was a refused projection.
//
// ⛔ WHAT IS *NOT* PROVEN HERE, stated before the assertions rather than after.
// This is a WORLD-FREE test and it has to be. The end-to-end form - a real
// navmesh, a querier on the ground floor, a goal at z=520, assert no successful
// arrival - needs a baked ARecastNavMesh, and every route to one runs through
// world construction this project has already been billed for: AGENTS.md 3 trap
// 7 records EditorServer.cpp:1951 "World Memory Leaks" killing a run over world
// swapping inside a tick callback, and the FScopedPerceptionWorld above exists
// only because a synthesized world cannot carry a navmesh. Authoring geometry
// and forcing a synchronous bake inside a unit test is a different kind of test
// wearing this one's name.
//
// So what is asserted here is the ARITHMETIC, plus the relations that keep the
// number honest. Two consequences follow and both are load-bearing:
//
//   - ⛔ The predicate's own truth table is unit-tested; that GNProjectMove-
//     Destination still CALLS it is not. No world-free unit test can prove a
//     call site exists - that is a reachability property, and the receipt for it
//     is the `nav snap refused` log line in a PIE run, not an assertion here.
//   - ⛔ The end-to-end invariant "a goal on a deck the antagonist cannot reach
//     must not read as arrival" remains UNVERIFIED by test. What this file makes
//     true is that the query cannot silently return the wrong floor as a
//     success, because every caller now refuses a projection whose Z moved more
//     than the snap budget.
//
// ⛔ AND THE DECK PITCH BELOW IS THE ONE NUMBER HERE THAT CANNOT BE READ LIVE.
// 400 cm is a measured property of L_TowerNight's authored geometry, not a
// config value and not a CDO default, so it is restated here with its
// provenance rather than pretended to be read. Every other number in this
// section is read from the shipping code or from config at run time.
namespace GNThreatNavProbeTestPrivate
{
	/** The L_TowerNight deck pitch, in cm.
	 *
	 *  MEASURED, and it is the number the whole vertical-snap rule exists to stay
	 *  under: decks are pitched 400 cm apart against a 45 cm configured step
	 *  height, and across 105 measured links the largest rise is 40 cm with 6 gaps
	 *  the player cannot clear (worst 274.4 cm). 400 - 274.4 = 125.6 cm of that
	 *  pitch is simply not walkable by anyone, let alone by him. ⛔ Restated,
	 *  not read: see the note above. If the tower's decks are re-pitched, this
	 *  constant is what gets updated - NOT the snap budget assertion beside it. */
	static constexpr float TowerDeckPitchCm = 400.0f;

	/** The largest step the configured agent can physically take, read live from
	 *  the navigation system's supported agents rather than restated, because
	 *  Config/DefaultEngine.ini:896 authors it as
	 *  `AgentStepHeight=45.000000` inside `+SupportedAgents` and a designer can
	 *  retune it. Reading it is what stops this section from becoming a stale
	 *  copy of the config - the same reason ReadLoudnessLadder above exists. */
	static float ConfiguredAgentStepHeightCm()
	{
		const TArray<FNavDataConfig>& Agents =
			GetDefault<UNavigationSystemV1>()->GetSupportedAgents();
		return Agents.Num() > 0 ? Agents[0].AgentStepHeight : -1.0f;
	}
}

// ===========================================================================
// 3a. THE TRUTH TABLE. A projection that changed floors is not a success.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatNavProbeRefusesAFloorChangeTest,
	"NightWithGrandpa.GNThreat.Perception.NavProbeRefusesAFloorChange",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatNavProbeRefusesAFloorChangeTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatNavProbeTestPrivate;

	const float Snap = GNThreatNavProbe::VerticalSnapBudgetCm();

	AddInfo(FString::Printf(
		TEXT("vertical snap budget %.1f cm; tower deck pitch %.1f cm; configured "
			 "agent step %.1f cm"),
		Snap, TowerDeckPitchCm, ConfiguredAgentStepHeightCm()));

	// --- FAILURE MODE 1: the reported bug. A goal a storey up, projected onto
	// the floor the querier is standing on, must NOT read as a usable goal.
	const FVector GoalOnDeck(0.0f, 0.0f, 520.0f);
	const FVector LandedOnFloorBelow(0.0f, 0.0f, 0.0f);
	TestFalse(FString::Printf(
			TEXT("FAILURE MODE 1 - a goal at z=%.0f that lands on the floor at z=%.0f is "
				 "REFUSED (|dz|=%.0f > snap %.0f). A projection that changed floors is "
				 "indistinguishable from arrival, so it must not become a move goal"),
			GoalOnDeck.Z, LandedOnFloorBelow.Z,
			FMath::Abs(LandedOnFloorBelow.Z - GoalOnDeck.Z), Snap),
		GNThreatNavProbe::AcceptsProjection(GoalOnDeck, LandedOnFloorBelow));

	// --- the same storey, projected ONTO the deck, is accepted. Without this
	// the rule above would be satisfied by a predicate that refuses everything.
	TestTrue(TEXT("and the same goal projected onto ITS OWN deck at z=520 is accepted, so "
				  "the rule discriminates rather than blanket-refusing"),
		GNThreatNavProbe::AcceptsProjection(
			GoalOnDeck, FVector(0.0f, 0.0f, 520.0f)));

	// --- FAILURE MODE 2: the measured tower geometry, both directions.
	// The worst gap the player cannot clear (274.4 cm) is smaller than the
	// reported 520 cm, so it is the SHARPER case: a refusal has to survive a
	// rise well under a storey. 274.4 > 200, refused.
	TestFalse(TEXT("FAILURE MODE 2a - the tower's worst uncleared gap, 274.4 cm, is still "
				  "REFUSED. The reported 520 cm is the easy case; this is the one that "
				  "would survive a looser threshold"),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 0.0f), FVector(0.0f, 0.0f, 274.4f)));

	// And DOWNWARD, which is the direction the report described and the one a
	// cube extent makes easiest to get wrong: projecting from a deck onto the
	// floor beneath is refused by the same rule, not by an asymmetry.
	TestFalse(TEXT("FAILURE MODE 2b - the same 274.4 cm is refused DOWNWARD too. The rule "
				  "is on |dz|, so a querier on a deck cannot be sent to the floor below "
				  "any more than a querier below can be sent up"),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 274.4f), FVector(0.0f, 0.0f, 0.0f)));

	// --- FAILURE MODE 3: the fix must not be "reject anything that moved".
	// This is the anti-regression half and it is the assertion that catches a
	// wrong fix, which is the failure mode this project has hit four times.
	// Horizontal travel is unbounded ON PURPOSE: the walkable surface is eroded
	// by the agent radius (76 cm at 44 over a 38 cm cell) and measured goals sat
	// 50/74/105/113 cm outside it, all on the querier's own floor. A 3D distance
	// rule - which is what FindRetreatDestination uses - would refuse all of them
	// and reproduce the documented "Failed for 3 of 4 goals" regression.
	const FVector SameFloorGoal(-2500.0f, 4400.0f, 96.0f);
	const FVector SameFloorLanding(-2500.0f - 105.0f, 4400.0f, 96.0f);
	TestTrue(FString::Printf(
			TEXT("FAILURE MODE 3 - a 105 cm HORIZONTAL snap on the same floor (dz=%.1f) is "
				 "ACCEPTED. This is the measured worst goal travel in the project; "
				 "refusing it would put back the off-navmesh failure the 200 cm "
				 "horizontal reach exists to fix"),
			FMath::Abs(SameFloorLanding.Z - SameFloorGoal.Z)),
		GNThreatNavProbe::AcceptsProjection(SameFloorGoal, SameFloorLanding));

	// A large horizontal snap with a large X AND Y, still flat. The rule must be
	// blind to both horizontal axes independently, not just to the path length.
	TestTrue(TEXT("and a diagonal 199 cm horizontal snap (dx=140, dy=140) on the same floor "
				  "is still accepted - the rule is on Z alone and cannot be satisfied by a "
				  "3D distance"),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 0.0f), FVector(140.0f, 140.0f, 0.0f)));

	// --- one configured step up is a legitimate projection, not a floor change.
	// The navmesh builds links exactly this high, so a projection that snaps up
	// one tread must survive. This is what stops the budget being set so tight
	// that every stair in the game is rejected.
	const float Step = ConfiguredAgentStepHeightCm();
	TestTrue(FString::Printf(
			TEXT("a rise of one configured step (%.1f cm) is ACCEPTED - that is a tread, "
				 "and the navmesh builds links exactly this high"),
			Step),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 0.0f), FVector(0.0f, 0.0f, Step)));

	// --- the boundary is inclusive, and that is pinned deliberately.
	// `<=` not `<`: at exactly the budget the goal is accepted. If a future edit
	// flips this to `<`, the difference is one float at one value and no
	// gameplay-level symptom would ever show it - so it is pinned here.
	TestTrue(FString::Printf(
			TEXT("the boundary is INCLUSIVE: |dz| == snap (%.1f) is accepted"), Snap),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 0.0f), FVector(0.0f, 0.0f, Snap)));

	TestFalse(FString::Printf(
			TEXT("and one float past it (%.1f) is refused, so the inclusive boundary is "
				 "pinned from both sides rather than only the permissive one"),
			Snap + 1.0f),
		GNThreatNavProbe::AcceptsProjection(
			FVector(0.0f, 0.0f, 0.0f), FVector(0.0f, 0.0f, Snap + 1.0f)));

	// --- the querier's own position is not an input, and that is on purpose.
	// The rule cannot know which storey the querier is on without a navmesh
	// query, so it does not pretend to: it asks only whether the projection kept
	// the goal's floor. A caller that wants "my floor" gets it from the fact that
	// goals are generated at the querier's own Z - Wander forces Z to SpawnAnchor.Z
	// (GNThreat.cpp RandPoint), and Stalk/Chase aim at a perceived position.
	TestTrue(TEXT("the querier's own Z is not an input: a projection that kept the goal's "
				 "floor is accepted regardless of where the querier stands, which is why "
				 "no second nav query was needed to implement this"),
		GNThreatNavProbe::AcceptsProjection(
			FVector(900.0f, -900.0f, 520.0f), FVector(0.0f, 0.0f, 520.0f)));

	return true;
}

// ===========================================================================
// 3b. THE BOUND IS THE PROJECT'S OWN, AND IT CANNOT CROSS A STOREY.
//
// This is the test that would have caught the bug as a RELATION rather than as
// an incident. It does not need a tower, a deck or a bake: it needs the snap
// budget and the deck pitch to be the right pair of numbers, and it reads both.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatNavProbeVerticalBoundIsSaneTest,
	"NightWithGrandpa.GNThreat.Perception.NavProbeVerticalBoundIsSane",
	GNThreatPerceptionTestPrivate::GNThreatPerceptionTestFlags)

bool FGNThreatNavProbeVerticalBoundIsSaneTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatNavProbeTestPrivate;

	const float Snap = GNThreatNavProbe::VerticalSnapBudgetCm();
	const float Step = ConfiguredAgentStepHeightCm();
	const float RetreatSnap = GetDefault<AGNThreat>()->RetreatNavSnapRadius;
	const FVector Extent = GNThreatNavProbe::QueryExtent();

	AddInfo(FString::Printf(
		TEXT("snap budget %.1f | retreat snap %.1f | agent step %.1f | deck pitch %.1f | "
			 "query extent (%.0f, %.0f, %.0f)"),
		Snap, RetreatSnap, Step, TowerDeckPitchCm, Extent.X, Extent.Y, Extent.Z));

	// --- the invariant, stated as the bug in one comparison. If the vertical
	// snap can reach one deck pitch, it can silently snap down a storey, and
	// every reported symptom follows from that being possible.
	TestTrue(FString::Printf(
			TEXT("THE INVARIANT: the vertical snap budget (%.1f) is STRICTLY LESS THAN one "
				 "tower deck pitch (%.1f), so a projection can never silently cross a "
				 "storey. This is the reported bug, stated as a relation between two "
				 "numbers instead of as an incident on one level"),
			Snap, TowerDeckPitchCm),
		Snap < TowerDeckPitchCm);

	// --- and the same for the engine's own configured agent, which is the
	// number that decides what the navmesh links were even built to cross.
	TestTrue(FString::Printf(
			TEXT("the snap budget (%.1f) covers the configured agent step (%.1f) with room "
				 "to spare, so it cannot be tighter than one physical step and reject "
				 "every stair in the game"),
			Snap, Step),
		Step > 0.0f && Snap >= Step);

	// --- ⛔ THE BINDING ONE. The snap budget is tied to the value the project
	// already declared for exactly this question. GNThreat.h:136-140 states the
	// intent - "Deliberately tight so a projection grabs the floor of the deck he
	// is standing on and not the deck above" - and ships RetreatNavSnapRadius at
	// 200 for Retreat to use. This asserts the probe budget has not become a
	// THIRD independent literal: retune the retreat snap and this goes red, and
	// the budget is then updated to match rather than left stale.
	TestEqual(TEXT("the nav probe's vertical snap budget is the SAME number as the "
				  "retreat nav snap radius, so 'which floor does a projection land on' "
				  "has one answer in this codebase and not one per call site"),
		Snap, RetreatSnap);

	// --- the decoupling, as a structural property of the query.
	// The reported bug's enabling condition was ONE constant serving X, Y and Z.
	// This asserts Z is not read from the horizontal constant, which is the only
	// world-free way to say so.
	TestEqual(TEXT("the shipping query extent is not a cube in its Z: Z comes from the "
				  "vertical snap budget, so retuning horizontal reach cannot move the "
				  "vertical bound. ⛔ CAVEAT, and it is a real limit of this assertion: "
				  "while both constants are 200 the two values are equal, so this "
				  "cannot detect a future re-coupling on its own. It pins the SHAPE "
				  "(three independently named axes), not the divergence"),
		// Explicit double on both sides: FVector's components are double in 5.9
		// (FVector is TVector<FReal>, FReal = double) while the budget is a float,
		// and TestEqual has a float overload AND a double overload, so passing one
		// of each is C2666 rather than a conversion. It compiles either way once
		// named; the ambiguity is the only thing being resolved here.
		Extent.Z, static_cast<double>(Snap));

	TestEqual(TEXT("X and Y still carry the horizontal reach unchanged, so the measured "
				  "50/74/105/113 cm off-navmesh goals keep projecting"),
		Extent.X, Extent.Y);

	// --- and the honest ceiling on the whole section: the budget is tight
	// ENOUGH that the tower's walkable links are inside it. 40 cm is the largest
	// rise across 105 measured links; if the budget were under it, the antagonist
	// could not even follow the tower's own stairs and the refusal would be
	// rejecting legitimate navigation rather than only floor changes.
	TestTrue(FString::Printf(
			TEXT("the snap budget (%.1f) is above the tower's largest walkable link rise "
				 "(40.0 cm), so it refuses floor changes without refusing the tower's own "
				 "stairs"),
			Snap),
		Snap > 40.0f);

	AddInfo(TEXT(
		"SCOPE, so none of the above is overclaimed: every number above is read from the "
		"shipping code or from config at run time EXCEPT the 400 cm deck pitch, which is "
		"a measured property of L_TowerNight's authored geometry and is restated here "
		"with that provenance. These assertions cover the ARITHMETIC of the refusal and "
		"the SANITY of the bound. They do NOT cover that GNProjectMoveDestination calls "
		"it - a world-free unit test cannot prove a call site exists - and they do NOT "
		"cover the end-to-end invariant on a baked navmesh. The receipt for the call is "
		"a `nav snap refused` line in a PIE log; the receipt for the end-to-end "
		"invariant is still outstanding."));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
