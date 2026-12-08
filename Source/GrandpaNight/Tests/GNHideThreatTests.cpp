// Night with Grandpa - the DEFEND verbs against the antagonist.
//
// ===========================================================================
// WHAT THIS FILE IS FOR
// ===========================================================================
//
// design_defend.md §2.3-§2.4 (the threat's two rules about a hidden player) and
// §6.2 (this roster):
//
//   D3  A hidden player is not found by the proximity sphere
//       (`GNThreat.cpp:2314-2318`, `&& !Player->IsHiding()`).
//   --  He is still HEARD while hidden. The breathing is real: a quiet breath
//       refreshes his fix without promoting him, and the forced exhale at
//       exactly `StalkHearingThreshold` promotes him to Stalk. A fix that
//       "solved" D3 by making a hidden player inaudible would fail the second
//       test below.
//
// THE STATIC TYPE DECIDES ACCESS. `AGNThreat::Tick` is a protected override
// (GNThreat.h:315), but `AActor::Tick` is public (Actor.h:3060, nearest
// access specifier `public:` at :2982) and the call is virtual, so driving the
// actor through an `AActor&` reaches the real override. That is the same route
// the engine's own ticker uses, and it avoids widening GNThreat.h - which this
// lane edits only for the D3 line itself.
//
// ===========================================================================
// WHAT THIS FILE CANNOT SEE, stated rather than implied
// ===========================================================================
//
// `LastKnownNoiseLocation` / `bHasNoiseLocation` are PRIVATE (GNThreat.h:375,
// :384) with no public getter, and `Tests/GNTestAccessors.h` exposes only
// `ReportNoise`. So the roster's `Threat.HiddenPlayerStillRefreshesHisFixFrom-
// Breath` cannot assert the fix LOCATION from this file. What is observable is
// the escalation the fix feeds, and that is what the second test asserts: the
// same loudness ladder ON A HIDDEN PLAYER. The location half is UNVERIFIED
// headless; it needs either a public getter or a PIE run, and neither is in
// this lane's write set.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"
#include "Hide/GNHideVolume.h"

#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNHideThreatTestPrivate
{
	// One filter, at least one application context, and no NonNullRHI: nothing
	// here draws, so the file must stay runnable under -nullrhi.
	static constexpr EAutomationTestFlags GNHideThreatTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	/** A transient game world - transcription of GNChaseTests.cpp:553-630; see
	 *  the note there and at GNThreatPerceptionTests.cpp:112-121 for why a
	 *  transcription is the established pattern. Both InitializeActorsForPlay
	 *  and SetBegunPlay are load-bearing (Actor.cpp:4509). */
	struct FScopedHideThreatWorld
	{
		explicit FScopedHideThreatWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false,
				WorldName, GetTransientPackage());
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

		~FScopedHideThreatWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : TActorRange<AActor>(World))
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
			World->DestroyWorld(/*bInformEngineOfWorld=*/false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedHideThreatWorld(const FScopedHideThreatWorld&) = delete;
		FScopedHideThreatWorld& operator=(const FScopedHideThreatWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine is null in this process, "
					 "or UWorld::CreateWorld refused)"), DebugName);
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}

	static FActorSpawnParameters HideThreatSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	/** Drive the antagonist's own tick through the PUBLIC base declaration.
	 *  See this file's header: the static type decides access, and the call is
	 *  virtual. The fixture does not tick UWorld (design_defend.md §6.4), and
	 *  AGNThreat's tick does no rendering or navigation work with no AI
	 *  controller - UpdateMovement returns immediately - so a manual step is
	 *  the honest way to run TransitionCheck. */
	static void TickThreat(AGNThreat& Threat, float DeltaSeconds)
	{
		static_cast<AActor&>(Threat).Tick(DeltaSeconds);
	}

	static AGNCharacter* SpawnHiddenPlayer(FAutomationTestBase& Test, UWorld& World)
	{
		AGNCharacter* const Player = World.SpawnActor<AGNCharacter>(
			AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
			HideThreatSpawnParams());
		if (!Test.TestNotNull(TEXT("an AGNCharacter spawns"), Player))
		{
			return nullptr;
		}

		AGNHideVolume* const Volume = World.SpawnActor<AGNHideVolume>(
			AGNHideVolume::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
			HideThreatSpawnParams());
		if (!Test.TestNotNull(TEXT("a hide volume spawns"), Volume))
		{
			return nullptr;
		}

		Player->RegisterHideVolume(Volume);
		Player->SetHiding(true);
		if (!Test.TestTrue(TEXT("the player is hidden (precondition)"), Player->IsHiding()))
		{
			return nullptr;
		}
		return Player;
	}
}

// ===========================================================================
// 1. D3: A HIDDEN PLAYER IS NOT FOUND BY PROXIMITY, AND UNHIDING AT THE SAME
//    DISTANCE KILLS. design_defend.md §2.3, §6.2 row 1.
// ===========================================================================
//
// The negative control is the whole test: a gate that simply never fires would
// pass the first assertion and fail the second.
//
// SABOTAGE: remove `&& !Player->IsHiding()` from `bCanKillByProximity`
// (GNThreat.cpp:2314-2318). The threat at 150 cm then enters Attack on the
// first tick while the player is hidden, and the first state assertion goes
// red. Removing the whole proximity block instead makes the second assertion
// red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHideThreatProximityTest,
	"GrandpaNight.Defend.Threat.HiddenPlayerIsNotKilledByProximity",
	GNHideThreatTestPrivate::GNHideThreatTestFlags)

bool FGNHideThreatProximityTest::RunTest(const FString& Parameters)
{
	using namespace GNHideThreatTestPrivate;

	FScopedHideThreatWorld World(TEXT("hide_threat_proximity"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	// The threat first, so the GameMode's BeginPlay ADOPTS it (SpawnThreat,
	// GrandpaNightGameMode.cpp:1024-1041) instead of spawning a second one.
	AGNThreat* const Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(150.0f, 0.0f, 0.0f), FRotator::ZeroRotator,
		HideThreatSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns"), Threat))
	{
		return false;
	}

	AGrandpaNightGameMode* const GameMode =
		World.World->SpawnActor<AGrandpaNightGameMode>(HideThreatSpawnParams());
	if (!TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode))
	{
		return false;
	}
	if (!TestTrue(TEXT("the GameMode adopted the placed threat"), GameMode->Threat == Threat))
	{
		return false;
	}

	AGNCharacter* const Player = SpawnHiddenPlayer(*this, *World.World);
	if (Player == nullptr)
	{
		return false;
	}
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	// The precondition the test is worth anything only inside.
	const float Distance = FVector::Dist(
		Threat->GetActorLocation(), Player->GetActorLocation());
	AddInfo(FString::Printf(TEXT("threat %.0f cm from the player, AttackDistance %.0f cm"),
		Distance, Threat->AttackDistance));
	if (!TestTrue(TEXT("the threat is inside its own AttackDistance"),
			Distance <= Threat->AttackDistance))
	{
		return false;
	}
	TestFalse(TEXT("the player is not dying"), Player->IsDead());

	TickThreat(*Threat, 0.1f);
	TestEqual(TEXT("hidden at point-blank range, he does not enter Attack - D3 is that "
				   "he cannot perceive what he cannot hear"),
		Threat->GetThreatState(), EGNThreatState::Wander);
	TestFalse(TEXT("and the player is still alive"), Player->IsDead());

	// The negative control: same distance, same tick, no longer hidden.
	Player->SetHiding(false);
	if (!TestFalse(TEXT("the player is out of cover"), Player->IsHiding()))
	{
		return false;
	}
	TickThreat(*Threat, 0.1f);
	TestEqual(TEXT("unhidden at the same 150 cm, the proximity sphere kills - the gate "
				   "was IsHiding, not the range"),
		Threat->GetThreatState(), EGNThreatState::Attack);

	return true;
}

// ===========================================================================
// 2. A HIDDEN PLAYER IS STILL HEARD: QUIET BREATH REFRESHES, THE EXHALE
//    PROMOTES. design_defend.md §2.4 and §3.3, §6.2 row 2 (observable half).
// ===========================================================================
//
// This is the pair that keeps D3 from being "fixed" by making cover silent. The
// stimulus is SYNTHESISED - it bypasses UAISense_Hearing's distance and
// occlusion, exactly as Tests/GNTestAccessors.h:225-230 says - so what this
// proves is the loudness gate against a hidden player, not the hearing
// pipeline.
//
// SABOTAGE: gate OnPerceptionUpdated on `!Player->IsHiding()` (a plausible
// wrong reading of D3): the Stalk assertion goes red. Raise the quiet breath
// above StalkHearingThreshold (author HideBreathAudibleCm as 2000 cm): the
// Wander assertion goes red instead.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHideThreatHeardTest,
	"GrandpaNight.Defend.Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness",
	GNHideThreatTestPrivate::GNHideThreatTestFlags)

bool FGNHideThreatHeardTest::RunTest(const FString& Parameters)
{
	using namespace GNHideThreatTestPrivate;

	FScopedHideThreatWorld World(TEXT("hide_threat_heard"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNThreat* const Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(500.0f, 0.0f, 0.0f), FRotator::ZeroRotator,
		HideThreatSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns"), Threat))
	{
		return false;
	}

	AGNCharacter* const Player = SpawnHiddenPlayer(*this, *World.World);
	if (Player == nullptr)
	{
		return false;
	}

	const float Quiet = AGNCharacter::ComputeHideBreathLoudness(
		GetDefault<AGNCharacter>()->GetHideBreathAudibleCm(),
		GetDefault<AGNThreat>()->HearingRange);
	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	AddInfo(FString::Printf(TEXT("hidden-player ladder: quiet %.4f, exhale %.4f"),
		Quiet, StalkAt));

	TestEqual(TEXT("he starts in Wander"), Threat->GetThreatState(), EGNThreatState::Wander);

	// The quiet breath is emitted from inside the cover, at the player's
	// position - the same location the character's EmitBreathNoise reports.
	const FVector Where = Player->GetActorLocation();
	FGNThreatTestAccessor::ReportNoise(*Threat, Player, Quiet, Where);
	TestEqual(TEXT("a quiet breath from a hidden player is heard but does not promote him"),
		Threat->GetThreatState(), EGNThreatState::Wander);

	FGNThreatTestAccessor::ReportNoise(*Threat, Player, StalkAt, Where);
	TestEqual(TEXT("the forced exhale at exactly the stalk gate promotes him while the "
				   "player is STILL hidden"),
		Threat->GetThreatState(), EGNThreatState::Stalk);

	TestTrue(TEXT("the player never left cover during the ladder"), Player->IsHiding());

	AddInfo(TEXT(
		"SCOPE: `LastKnownNoiseLocation` is private with no getter, so the fix "
		"LOCATION half of design §6.2's row is UNVERIFIED here; what is asserted is "
		"the escalation the fix feeds. The stimulus is synthesised, so the hearing "
		"PIPELINE (distance, occlusion) is the engine's and is not exercised."));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
