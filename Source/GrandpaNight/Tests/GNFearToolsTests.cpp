// Night with Grandpa — unit tests for the fear kit: battery, listen, peek.
//
// WHAT THIS FILE COVERS, AND WHY IT IS MOSTLY WORLD-FREE
// --------------------------------------------------------
// Fifteen tests in two tiers, and the split is a deliberate consequence of what
// a headless automation run can and cannot do:
//
//   TIER 1 — EIGHT tests, NO WORLD, they always run:
//     the shipped-tunable gate (production values vs the transcription further
//     down), the battery integrator (drain, recovery, both clamps, monotonicity,
//     non-finite rejection), the band classifier and the flicker curve. All of
//     it exercises AGNCharacter's own STATIC model functions, which is the point
//     of them being static: the test asserts the shipped arithmetic, not a
//     re-implementation of it.
//
//   TIER 2 — FIVE tests, they need a spawned AGNCharacter:
//     the no-softlock invariant, the exhaustion latch and its re-arm, peek's
//     refusals and cost, the listen stamina price, and the dying-light loudness
//     measured against the THREAT's live thresholds.
//
//   TWO MORE, Tier 1 by construction (CDO only): the binding table
//   (EveryVerbHasAKey) and the camera-relative movement contract
//   (MovementFollowsTheCamera).
//
// (The header used to say "Twelve tests". That count missed the two input tests
// entirely; the shipped-tunable gate was added 2026-12-06 with RV23-F4.)
//
// WHY TIER 2 CANNOT ASSERT "COST ACCUMULATED OVER TIME", said plainly
// ------------------------------------------------------------------
// The stamina pool and the battery are both advanced inside private helpers —
// AGNCharacter::UpdateSprint and UpdateAbilities — which only Tick calls, and
// Tick is a protected override. A headless FScopedTestWorld is a UWorld that
// nothing ever calls UWorld::Tick on, so a spawned pawn's Tick never runs.
//
// UWorld::Tick(ELevelTick, float) IS public (World.h:3418), so a test could
// drive it. This file deliberately does NOT, and the reason is that a failure
// inside UWorld::Tick on a hand-built world is an ensure/check, which takes the
// whole automation run down, rather than a skipped assertion, which does not.
// The sibling suite's own header records that its fixture was "transcribed from
// source rather than executed", and nothing in this project's history since
// makes that safer. So the cost assertions read the CONFIGURED RATE through a
// getter and compute the expected spend, and the APPLIED spend over time is
// filed below as requiring PIE. This is a stated gap, not a pass.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED UE 5.9 HEADER
// -------------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4773-4778, verbatim:
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TFlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, FAutomationTestBase, \
//             PrettyName, TFlags, __FILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// It expands through the macro at :4595-4612, and that is where the two
// static_asserts live which decide the flag choice:
//
//   :4601  static_assert(!!((TFlags) & EAutomationTestFlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4602-4608  static_assert( one of exactly-one-of
//              SmokeFilter | EngineFilter | ProductFilter | PerfFilter |
//              StressFilter | NegativeFilter, from EAutomationTestFlags_FilterMask )
//
// and the masks, quoted:
//
//   :151  EAutomationTestFlags_ApplicationContextMask = EditorContext |
//         ClientContext | ServerContext | CommandletContext | ProgramContext
//   :156  EAutomationTestFlags_FilterMask = SmokeFilter | EngineFilter |
//         ProductFilter | PerfFilter | StressFilter | NegativeFilter
//
// So: at least one application context, and EXACTLY ONE filter. ProductFilter,
// not EngineFilter, because every assertion here is about a PROJECT design
// decision — the same call GNAudioDirectorTests.cpp and
// GNNThreatCollisionTests.cpp make. EditorContext | CommandletContext because
// the whole file is headless by construction and needs neither a game window nor
// a LocalPlayer, so ClientContext is deliberately absent. It does NOT set
// NonNullRHI (:106), so it stays runnable under a null-RHI commandlet.
//
// The assertion helpers used below are all CORE_API members of
// FAutomationTestBase, quoted from the same header:
//   :2124-2142  TestEqual's non-template overloads — int32, int64, SIZE_T, float,
//               double, FVector, FTransform, FRotator, FColor, FLinearColor,
//               TCHAR*, FStringView, FString, FUtf8StringView, FText, FName. A
//               same-type template follows at :2325, but its failure path
//               (:2297-2306) prints "The two values are not equal." with NO
//               values for a type without a ToString, so every enum comparison
//               in this file is cast to int32 explicitly — that selects the
//               int32 overload and names both numbers on failure.
//   :2506  TestFalse, :2742  TestTrue, :2588  TestNotNull
//   :1813  AddWarning, :1820  AddInfo
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 already puts the flat
// module root on the include path, which is why this file writes
// "Character/GNCharacter.h" and not a relative path — GNCharacter lives in
// Source/GrandpaNight/Character/, NOT in the module root, and that mistake is on
// PHYSICS_REBUILD.md's refuted list. Everything included below is in Core,
// CoreUObject or Engine, all already PUBLIC dependencies (Build.cs:14-16).
//
// COMPILED AND EXECUTED. This section used to say "NOT YET EXECUTED ... compiled
// by nothing and run by nothing", with the compile marked UNVERIFIED. That was
// true only on the day the file was written, in a pass where the build was off
// limits. It is false now: the file is part of the module, its tests are on the
// automation roster, and every full suite run compiles and executes them
// (current counts: BUILD_REPORT.md). Every engine API it calls was re-read
// against the installed UE 5.9 source for this revision, and the citation is at
// the call site.
//
// What would settle it if that ever becomes untrue again: build the module and run
//   Automation RunTests NightWithGrandpa.GNFearTools
// FScopedTestWorld below produces a usable world in this project's editor and
// commandlet configurations. It is transcribed from the fixture in
// GNNThreatCollisionTests.cpp rather than shared, because a .cpp cannot be
// included from another .cpp and there is no shared test header to put it in.
// If a TIER 2 test cannot build a world it registers a WARNING and returns true,
// so a skipped run is visibly different from a passing one. (Turning that
// warning into a red verdict is a `run_suite.ps1` change and is deferred with
// RV23-F10 / dispatch decision D5.)

#include "Misc/AutomationTest.h"
#include "Tests/GNTestAccessors.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNThreat.h"

// For FGNInputBindingsTest, which reads the constructor-built input table off the
// class default object. GNCharacter.h forward-declares UInputAction and
// UInputMappingContext (they are TObjectPtr members), which is enough to DECLARE
// them but not to walk GetMappings() or read GetName(), so the complete types are
// needed here. EKeys comes with InputCoreTypes.
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InputCoreTypes.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "UObject/UObjectGlobals.h"
// For the reflective action census in FGNInputBindingsTest: TFieldIterator and
// FObjectProperty (property class + GetObjectPropertyValue_InContainer,
// UnrealType.h:2795 / :2911). A hand-listed table is what let a tenth verb go
// unnoticed; the census is the fix.
#include "UObject/UnrealType.h"

// For std::numeric_limits<float>::quiet_NaN(), which is how a NaN is spelled
// here. NOT TNumericLimits<float>::QuietNaN(): in UE 5.9 TNumericLimits has
// only Min(), Max() and Lowest() (Core/Public/Math/NumericLimits.h:76-86 and the
// per-type specialisations) and no NaN accessor at all, so the "obvious" spelling
// is a compile error. std::numeric_limits<T>::quiet_NaN() is what the engine
// itself uses for this — Core/Public/Math/Box.h:63-64 — so it is reachable from
// a game module.
#include <limits>
#include <initializer_list>

namespace GNFearToolsTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductFilter,
	// AutomationTest.h:140), at least one application context (:151).
	static constexpr EAutomationTestFlags GNFearToolsTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	// ------------------------------------------------------------------------
	// The shipped constants, written out here ON PURPOSE.
	// ------------------------------------------------------------------------
	//
	// These are not re-read from a live actor in TIER 1, and the reason is worth
	// stating because it is the opposite of the usual instinct: a test that reads
	// its expectations out of the code under test proves only that the code agrees
	// with itself. The battery numbers are DESIGN decisions justified in
	// GNCharacter.h against the shipped 480 s night (GrandpaNightGameMode.h:516
	// RealSecondsPerGameHour 80 since the P1-2 retune of 2026-12-08, and the
	// `>= 6.0f` dawn test in GrandpaNightGameMode::Tick) and against
	// ui_spec_2026-09-27.md §4.3's 20 % / 5 % gauge boundaries. They are
	// transcribed here so that changing a tunable in GNCharacter.h BREAKS this
	// file, which is the only way a pacing number stays a decision instead of
	// drifting into whatever the code happens to say.
	//
	// A test that must be edited when a designer retunes is not a bad test. A
	// test that silently follows a retune is a test that cannot fail.
	constexpr float ShippedCapacity    = 480.0f;   // GNCharacter.h FlashlightBatteryCapacity
	constexpr float ShippedRecovery    = 240.0f;   // GNCharacter.h FlashlightBatteryRecovery
	constexpr float ShippedDrainRate   = 1.0f;     // GNCharacter.h FlashlightBatteryDrainRate
	constexpr float ShippedLowFraction = 0.20f;    // GNCharacter.h BatteryLowFraction
	constexpr float ShippedCritical    = 0.05f;    // GNCharacter.h BatteryCriticalFraction
	constexpr float ShippedRearm       = 0.20f;    // GNCharacter.h BatteryRearmFraction

	/** The shipped night, in real seconds: 6 game hours x 80 s per hour.
	 *  It was 6 x 60 = 360 until the P1-2 retune (owner_rulings_2026-12-08.md #3). */
	constexpr float ShippedNightSeconds = 480.0f;

	/** GDD.md:93 «фаза 2 — реальные 8 минут до 6:00». The figure the battery
	 *  capacity was originally sized against as "the worst legal night" - and since
	 *  2026-12-08 it IS the shipped night, so this pair is equal by ruling rather
	 *  than tiered. Kept as its own constant because the two claims are different:
	 *  one is what the clock ships, the other is what the GDD promises. */
	constexpr float LongestAuthoredNightSeconds = 480.0f;

	// ------------------------------------------------------------------------
	// FScopedTestWorld — transcribed from GNNThreatCollisionTests.cpp.
	// ------------------------------------------------------------------------
	//
	// The sequence is Epic's, from
	// Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
	// and :13-30:
	//
	//   :83  FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	//   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	//   :86  Result->AddToRoot();
	//   :87  WorldContext.SetCurrentWorld(Result);
	//   :89  Result->InitializeActorsForPlay(FURL());
	//
	// UWorld::CreateWorld is World.h:3375 and UWorld::InitializeActorsForPlay is
	// World.h:3958.
	//
	// The same ONE ORDERING DEVIATION as the sibling file: CQTest creates the
	// CONTEXT first, this creates the WORLD first. UWorld::CreateWorld is called
	// with bInformEngineOfWorld = false and with that flag it never touches a
	// context, so the only real constraint is that the context must exist before
	// SetCurrentWorld — and creating the world first means a failure there leaves
	// no context to clean up.
	//
	// AddToRoot is called explicitly even though CreateWorld's bAddToRoot already
	// defaults to true; UObjectBaseUtility::AddToRoot is guarded on !IsRooted(),
	// so the second call is a no-op rather than a double registration.
	//
	// bDeferBeginPlay is NOT a parameter here because no test in this file needs
	// it: nothing here is about the gap between construction and BeginPlay, which
	// is what the sibling file's fourth test is for. Every TIER 2 test here wants
	// a fully begun world so that BeginPlay has filled the battery and captured
	// the camera's rest pose.
	//
	// ⛔ AND "FULLY BEGUN" MEANT IT DIDN'T ACTUALLY BEGIN, UNTIL 2026-09-28.
	// This fixture used to stop at InitializeActorsForPlay, believing — as the
	// comment in GNNThreatCollisionTests.cpp used to — that this was enough for
	// BeginPlay to be dispatched. It is not. The gate is
	//
	//     Actor.cpp:4509
	//         bool bRunBeginPlay = !bDeferBeginPlayAndUpdateOverlaps
	//                              && (BeginPlayCallDepth > 0 || World->HasBegunPlay());
	//
	// World->HasBegunPlay(), not AreActorsInitialized(), and
	// InitializeActorsForPlay sets bActorsInitialized (World.cpp:6020-6021) and
	// never sets bBegunPlay. So every TIER 2 test in this file was running
	// against a character whose BeginPlay had never executed — which is why
	// "the battery starts full" read 0.0 and "a fresh character starts with a
	// full pool" read 0.0. Two lines below is the one-line fix;
	// UWorld::SetBegunPlay is public (World.h:1323 public:, :1325) and is exactly
	// the flag that line reads. See the sibling file for the full derivation.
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

			// Both calls, in this order. The second is the one that was missing and
			// is what makes HasActorBegunPlay() true — see the long comment above.
			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedTestWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			// The AreActorsInitialized() guard on the EndPlay sweep, as in the
			// sibling fixture: in a world that failed to initialise, routing
			// EndPlay at actors that never began play would be wrong.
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

		/**
		 * Usable means a world exists AND a pawn can actually be spawned into it.
		 * The sibling fixture also demands a physics scene because its assertions
		 * are about collision bodies; nothing here is, so requiring one would
		 * skip five tests for a reason that does not apply to them. What is
		 * required is only that GetPhysicsScene() being null is not what makes a
		 * spawn fail, so the check is deliberately the weaker one.
		 */
		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(TEXT("no UWorld could be created for %s (GEngine null?)"), DebugName);
		}

		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/**
	 * Skips a test LOUDLY. Returns true so RunTest can `return true` and the
	 * suite stays green, but it registers a WARNING, which the automation report
	 * shows next to the test name — the difference between "passes" and "was
	 * never checked" has to be visible in the log, not in a comment.
	 */
	static bool SkipWithReason(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("SKIPPED, NOT VERIFIED: %s. TIER 2 needs a headless UWorld it can spawn an ")
			TEXT("AGNCharacter into; see FScopedTestWorld in this file. A skipped assertion is not a ")
			TEXT("passing one, and nothing in this file should be read as evidence about the battery ")
			TEXT("if this warning appears."), *Reason));
		return true;
	}

	/**
	 * Spawns the player. AlwaysSpawn because a hand-built world has no floor and
	 * no navmesh, so the default collision handling would refuse the spawn for
	 * reasons that have nothing to do with what is being tested.
	 */
	static AGNCharacter* SpawnPlayer(FScopedTestWorld& World)
	{
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World.World->SpawnActor<AGNCharacter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	}
}

// ---------------------------------------------------------------------------
// 0. THE SHIPPED TUNABLES, read from PRODUCTION and compared to the transcription.
// ---------------------------------------------------------------------------
// ⛔ F4, ADDED 2026-12-06 (w99 RV23). The constants above are the design, and the
// rest of this file legitimately computes with them — but nothing linked them back
// to GNCharacter.h, so retuning BatteryLowFraction to 0.10 left every assertion
// green while the shipped HUD bands moved. This gate is that link.
//
// It needs no world: the CDO carries the class defaults, and the accessors in
// GNTestAccessors.h read the protected UPROPERTYs. A retune now fails HERE, by
// name, once — instead of drifting through the file. An intended retune updates
// the transcription and this gate in the same commit, which is exactly the
// "editing the test" signal the header describes.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsShippedTunablesTest,
	"NightWithGrandpa.GNFearTools.Battery.ShippedTunablesMatchTheTranscription",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsShippedTunablesTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	const AGNCharacter* const CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the AGNCharacter class default object"), CDO))
	{
		return false;
	}

	TestEqual(TEXT("FlashlightBatteryCapacity matches the transcription"),
		CDO->GetFlashlightBatteryCapacity(), ShippedCapacity, 0.0f);
	TestEqual(TEXT("FlashlightBatteryRecovery matches the transcription"),
		FGNCharacterTestAccessor::GetFlashlightBatteryRecovery(*CDO), ShippedRecovery, 0.0f);
	TestEqual(TEXT("FlashlightBatteryDrainRate matches the transcription"),
		FGNCharacterTestAccessor::GetFlashlightBatteryDrainRate(*CDO), ShippedDrainRate, 0.0f);
	TestEqual(TEXT("BatteryLowFraction matches the transcription"),
		FGNCharacterTestAccessor::GetBatteryLowFraction(*CDO), ShippedLowFraction, 0.0f);
	TestEqual(TEXT("BatteryCriticalFraction matches the transcription"),
		FGNCharacterTestAccessor::GetBatteryCriticalFraction(*CDO), ShippedCritical, 0.0f);
	TestEqual(TEXT("BatteryRearmFraction matches the transcription"),
		FGNCharacterTestAccessor::GetBatteryRearmFraction(*CDO), ShippedRearm, 0.0f);

	// The flicker pair, whose only other use is the sweep in test 7.
	TestEqual(TEXT("FlashlightIntensity (the flicker base) matches the transcription"),
		FGNCharacterTestAccessor::GetFlashlightIntensity(*CDO), 26000.0f, 0.0f);
	TestEqual(TEXT("BatteryFlickerFloor matches the transcription"),
		FGNCharacterTestAccessor::GetBatteryFlickerFloor(*CDO), 0.25f, 0.0f);

	// ⛔ THE LITERAL-VS-LITERAL PAIR, REPLACED. The rearm==low claim used to compare
	// two test literals (see test 6); this is the live version, and it is asserted
	// here as well so the coupling is checked by the gate that owns tunables.
	TestEqual(TEXT("BatteryRearmFraction equals BatteryLowFraction on the LIVE class: one line, two meanings"),
		FGNCharacterTestAccessor::GetBatteryRearmFraction(*CDO),
		FGNCharacterTestAccessor::GetBatteryLowFraction(*CDO), 0.0f);

	return true;
}

// ===========================================================================
// TIER 1 — the battery model. No world, no actor, always runs.
// ===========================================================================

// ---------------------------------------------------------------------------
// 1. The drain rate, and the one invariant that makes the whole thing safe:
//    a torch that is on for the entire night still reaches dawn.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryDrainAndPacingTest,
	"NightWithGrandpa.GNFearTools.Battery.DrainRateAndNightPacing",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryDrainAndPacingTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	// The drain is exactly one unit per second, so "seconds of charge" and
	// "seconds of light" are the same number. Asserted by draining one second and
	// reading the result, not by trusting the header.
	const float AfterOneSecond = AGNCharacter::IntegrateBatteryCharge(
		ShippedCapacity, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/false, 1.0f);
	TestEqual(TEXT("one second of light costs exactly 1.0 s of charge"),
		AfterOneSecond, ShippedCapacity - 1.0f, 0.001f);

	const float AfterAHalfSecond = AGNCharacter::IntegrateBatteryCharge(
		ShippedCapacity, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/false, 0.5f);
	TestEqual(TEXT("the rate is linear, not per-frame: half a second costs half"),
		AfterAHalfSecond, ShippedCapacity - 0.5f, 0.001f);

	// THE INVARIANT. This is the single assertion in the file that matters most,
	// and it is the reason FlashlightBatteryCapacity is 480 and not, say, 300.
	//
	// If the capacity were under the shipped night length, a player who left the
	// beam on would run out of torch before 6 AM — and the light is the only
	// defence, so the battery would not be a pacing pressure, it would be the
	// cause of death. GDD.md:93's «дожить» and the objective's own "a battery that
	// dies before dawn ruins the loop" are the same requirement.
	//
	// ⛔ THE OPERATOR FLIPPED FROM `>` TO `>=` ON 2026-12-08, AND THAT IS THE
	// RULING, NOT A LOOSENED TEST. The night is now 480 s and the battery is 480 s
	// of burn: light-on-all-night reaches dawn at exactly zero, which the owner
	// accepted knowingly (owner_rulings_2026-12-08.md #3: "Battery headroom goes
	// 120 s -> 0 (accepted)"). Equality is the shipped case; a capacity below the
	// night is still a failure, which is what this assertion guards.
	TestTrue(FString::Printf(
		TEXT("the capacity (%.0f s) is at least the shipped night (%.0f s), so light-on-all-night still reaches dawn at exactly zero"),
		ShippedCapacity, ShippedNightSeconds),
		ShippedCapacity >= ShippedNightSeconds);

	// And the GDD's own 8-minute phase 2 is the SAME number now, so this pair
	// states that the promise and the clock agree - at the worst legal night
	// length a player who never turns the torch off arrives at dawn at precisely
	// zero, the worst legal outcome, and still a win.
	TestTrue(FString::Printf(
		TEXT("the capacity (%.0f s) is at least the longest authored night (%.0f s)"),
		ShippedCapacity, LongestAuthoredNightSeconds),
		ShippedCapacity >= LongestAuthoredNightSeconds);

	// The margin that buys the design its "экономь" (GDD.md:42) room: how much
	// torch is left at dawn if the player DID economise, say by spending half
	// the shipped night in the beam.
	const float SpentHalfTheNight = ShippedNightSeconds * 0.5f;
	const float AtDawn = AGNCharacter::IntegrateBatteryCharge(
		ShippedCapacity, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/false, SpentHalfTheNight);
	TestTrue(TEXT("a half-night of light still leaves a usable charge at dawn"),
		AtDawn > 0.0f);

	AddInfo(FString::Printf(
		TEXT("capacity=%.0fs  shippedNight=%.0fs  longestAuthoredNight=%.0fs  margin=%.0fs (%.0f%%). ")
		TEXT("Zero margin is the 2026-12-08 ruling, so the torch burning out at dawn is a clock, not a death. ")
		TEXT("A capacity BELOW the shipped night would make the light, the only defence, a cause of death."),
		ShippedCapacity, ShippedNightSeconds, LongestAuthoredNightSeconds,
		ShippedCapacity - ShippedNightSeconds,
		(ShippedCapacity / ShippedNightSeconds - 1.0f) * 100.0f));

	return true;
}

// ---------------------------------------------------------------------------
// 2. Recovery, and the break-even duty cycle it was chosen to produce.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryRecoveryTest,
	"NightWithGrandpa.GNFearTools.Battery.RecoveryAndBreakEvenDutyCycle",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryRecoveryTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	const float RecoverRate = ShippedCapacity / ShippedRecovery;
	TestEqual(TEXT("recovery is 2.0 units/s at the shipped 480/240"), RecoverRate, 2.0f, 0.001f);

	// The rate is derived INSIDE the integrator from the recovery TIME, so this
	// is an assertion about the derivation rather than about a passed-in number:
	// halving the recovery time must double the refill.
	//
	// ⛔ THE REFILL *AMOUNT*, MEASURED AS A DELTA FROM A PARTIALLY SPENT BATTERY.
	// This block has now been wrong twice, in the same way, and both times the
	// error was in the ARITHMETIC AROUND the integrator rather than in the
	// integrator. The first version compared two raw return values and failed
	// with "expected 956.0, but it was 476.0"; 956 is not a charge this battery
	// can hold, so no integrator could ever have satisfied it. The second version
	// "fixed" it by computing `ShippedCapacity - return` and calling that the
	// refill amount, and failed with "expected 2.0, but it was 478.0" — because
	// from an EMPTY battery the return IS the refill amount (2.0), and
	// `480 - 2.0` is 478. The comment above the second version diagnosed the
	// first error correctly and then reintroduced it one level up: `Capacity -
	// return` measures the REMAINING charge, not the amount added, whenever the
	// starting charge is not full.
	//
	// The measurement that cannot be wrong: start from a half-spent battery and
	// take the DIFFERENCE. It states the claim directly — the charge went UP by
	// the refill — it is independent of the starting level, and it would still be
	// correct if the integrator changed how it clamps.
	const float HalfSpent = ShippedCapacity * 0.5f;   // 240 of 480
	const float SlowRefillAmount = AGNCharacter::IntegrateBatteryCharge(
		HalfSpent, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/false, /*bRecovering=*/true, 1.0f) - HalfSpent;
	const float FastRefillAmount = AGNCharacter::IntegrateBatteryCharge(
		HalfSpent, ShippedCapacity, ShippedRecovery * 0.5f, ShippedDrainRate,
		/*bSpending=*/false, /*bRecovering=*/true, 1.0f) - HalfSpent;
	TestEqual(TEXT("halving FlashlightBatteryRecovery doubles the refill RATE (2.0/s -> 4.0/s in one second), "
		"so the rate cannot desync from the time"),
		FastRefillAmount, SlowRefillAmount * 2.0f, 0.001f);
	// And the two absolute figures, so "doubling" cannot be satisfied by both
	// amounts being wrong in the same proportion.
	TestEqual(TEXT("the shipped recovery refills exactly capacity/recovery units in one second"),
		SlowRefillAmount, RecoverRate, 0.001f);

	// Full refill in exactly the authored time.
	float Charge = 0.0f;
	const float Step = 0.1f;
	for (float Elapsed = 0.0f; Elapsed < ShippedRecovery + Step; Elapsed += Step)
	{
		Charge = AGNCharacter::IntegrateBatteryCharge(Charge, ShippedCapacity, ShippedRecovery,
			ShippedDrainRate, /*bSpending=*/false, /*bRecovering=*/true, Step);
	}
	TestEqual(TEXT("an empty battery is full again after exactly FlashlightBatteryRecovery seconds"),
		Charge, ShippedCapacity, 0.5f);

	// THE BREAK-EVEN DUTY CYCLE, which is the number the design actually rests
	// on. Drain 1.0/s against recovery 2.0/s means light and dark are worth
	// 1:2, so over any window in which the battery returns to where it started,
	// lit fraction f satisfies
	//
	//     f * (-Drain) + (1 - f) * (+Recovery) = 0
	//  =>  f = Recovery / (Drain + Recovery) = 2 / 3
	//
	// ⛔ 2/3, NOT 1/3, AND THE OLD ASSERTION WAS SIMPLY INVERTED. It read
	// "the break-even lit fraction is exactly 1/3 ... but it was 0.666667" while
	// computing exactly the formula above. The comment immediately above it had
	// already worked its way to the right prose and then asserted the wrong
	// number: a third of the window must be DARK, not lit. The player keeps the
	// beam on for two thirds of the time to stand still, and the free third is
	// the dark. Both readings of "a third is free" are true; only one of them is
	// the LIT fraction, and this variable is the lit fraction.
	//
	// So the two halves are asserted separately and each is named, because
	// conflating them is exactly the error that was here.
	const float BreakEvenLitFraction = RecoverRate / (RecoverRate + ShippedDrainRate);
	TestEqual(TEXT("the break-even LIT fraction is Recovery/(Recovery+Drain) = 2/3, i.e. the beam is on "
		"two thirds of the time for a standing start"),
		BreakEvenLitFraction, 2.0f / 3.0f, 0.0001f);
	TestEqual(TEXT("and the fraction that is therefore FREE is the remaining 1/3 — a third of any window "
		"in the dark costs nothing"),
		1.0f - BreakEvenLitFraction, 1.0f / 3.0f, 0.0001f);

	// THE ACTUAL BREAK-EVEN CASE, BY SIMULATION, because the ratio above is
	// algebra and this is the integrator. TWO THIRDS lit and ONE THIRD dark is
	// the break-even point established above, so a night spent that way must land
	// back where it started — not above it, not below. This is the assertion the
	// prose in GDD.md:42 («экономь») is actually about: the player can hold the
	// beam on for two thirds of the time and neither gain nor lose charge, which
	// is what makes the number something a player can do in their head.
	{
		float Cycled = ShippedCapacity;
		const int32 LitSteps = static_cast<int32>(ShippedNightSeconds * BreakEvenLitFraction / Step);
		const int32 DarkSteps = static_cast<int32>(ShippedNightSeconds * (1.0f - BreakEvenLitFraction) / Step);
		for (int32 i = 0; i < LitSteps; ++i)
		{
			Cycled = AGNCharacter::IntegrateBatteryCharge(Cycled, ShippedCapacity, ShippedRecovery,
				ShippedDrainRate, /*bSpending=*/true, /*bRecovering=*/false, Step);
		}
		for (int32 i = 0; i < DarkSteps; ++i)
		{
			Cycled = AGNCharacter::IntegrateBatteryCharge(Cycled, ShippedCapacity, ShippedRecovery,
				ShippedDrainRate, /*bSpending=*/false, /*bRecovering=*/true, Step);
		}
		// One step of slack in each direction, because LitSteps/DarkSteps are
		// integer-truncated and each integrator call moves the charge by a
		// fractional amount. A step is 0.1 s of a 2.0/s recovery, so this bounds
		// the flatness claim to 0.2 units of charge over a whole night.
		TestTrue(FString::Printf(
			TEXT("two thirds lit and one third dark over a %.0fs night is FLAT: %.1f in, %.1f out"),
			ShippedNightSeconds, ShippedCapacity, Cycled),
			FMath::Abs(Cycled - ShippedCapacity) <= 2.0f * Step * RecoverRate);
	}

	// And the CHEAPER case, for the other direction: a third lit is well under
	// break-even, so it must saturate at full rather than merely survive. This
	// used to be the only duty-cycle simulation, and it could not fail — a night
	// spent mostly in the dark has no way to run out — so it asserted nothing
	// about the ratio it was placed next to.
	{
		float Cycled = ShippedCapacity;
		const int32 LitSteps = static_cast<int32>(ShippedNightSeconds / 3.0f / Step);
		const int32 DarkSteps = static_cast<int32>((ShippedNightSeconds - ShippedNightSeconds / 3.0f) / Step);
		for (int32 i = 0; i < LitSteps; ++i)
		{
			Cycled = AGNCharacter::IntegrateBatteryCharge(Cycled, ShippedCapacity, ShippedRecovery,
				ShippedDrainRate, /*bSpending=*/true, /*bRecovering=*/false, Step);
		}
		for (int32 i = 0; i < DarkSteps; ++i)
		{
			Cycled = AGNCharacter::IntegrateBatteryCharge(Cycled, ShippedCapacity, ShippedRecovery,
				ShippedDrainRate, /*bSpending=*/false, /*bRecovering=*/true, Step);
		}
		TestTrue(FString::Printf(
			TEXT("a night spent a third lit and two thirds dark finishes at or above where it started (%.1f of %.1f)"),
			Cycled, ShippedCapacity),
			Cycled >= ShippedCapacity - Step);
	}

	AddInfo(FString::Printf(
		TEXT("drain=%.2f/s  recover=%.2f/s  breakEvenLitFraction=%.3f over a %.0fs night. ")
		TEXT("Recovery is 2x drain on purpose: an overspend must be a scare inside one phase, ")
		TEXT("never a death spiral — at 1:1 a single bad segment would be unrecoverable before dawn. ")
		TEXT("Break-even is the LIT fraction: the beam is on two thirds of the time, and the free ")
		TEXT("third is the dark."),
		ShippedDrainRate, RecoverRate, BreakEvenLitFraction, ShippedNightSeconds));

	return true;
}

// ---------------------------------------------------------------------------
// 3. The floor. Clamps at zero, never negative, and survives absurd frames.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryFloorTest,
	"NightWithGrandpa.GNFearTools.Battery.ClampsAtZeroAndNeverGoesNegative",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryFloorTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	// A single enormous frame — the hitch, the breakpoint, the alt-tab — must
	// land on zero, not past it. A negative charge would render as -300 % on a
	// gauge whose whole job is to be believable.
	const float AfterAHugeFrame = AGNCharacter::IntegrateBatteryCharge(
		5.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/false, 10000.0f);
	TestEqual(TEXT("a 10000 s frame drains to exactly zero, not past it"), AfterAHugeFrame, 0.0f, 0.0f);
	TestTrue(TEXT("and the result is never negative"), AfterAHugeFrame >= 0.0f);

	// From exactly zero, spending more must not go below.
	const float FromZero = AGNCharacter::IntegrateBatteryCharge(
		0.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/false, 1.0f);
	TestEqual(TEXT("spending from an empty battery stays at zero"), FromZero, 0.0f, 0.0f);

	// NEGATIVE dt and NON-FINITE dt are both rejected as no-ops rather than
	// integrated. A paused game hands 0; a NaN from upstream would survive
	// FMath::Clamp and then poison every value derived from the charge, so
	// "never negative" is exactly the guarantee a NaN would break.
	TestEqual(TEXT("a zero-length frame is a no-op"),
		AGNCharacter::IntegrateBatteryCharge(100.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate, true, false, 0.0f),
		100.0f, 0.0f);
	TestEqual(TEXT("a negative frame length is a no-op, so a reversed clock cannot charge the torch"),
		AGNCharacter::IntegrateBatteryCharge(100.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate, true, false, -5.0f),
		100.0f, 0.0f);

	const float NaNCharge = AGNCharacter::IntegrateBatteryCharge(100.0f, ShippedCapacity, ShippedRecovery,
		ShippedDrainRate, true, false, std::numeric_limits<float>::quiet_NaN());
	TestTrue(TEXT("a NaN frame length is rejected, and the charge survives it"), FMath::IsFinite(NaNCharge));
	TestEqual(TEXT("...and the charge is untouched"), NaNCharge, 100.0f, 0.0f);

	// A NEGATIVE capacity must not invert the clamp interval. This is why the
	// capacity is floored before the bounds are ordered.
	const float NegativeCapacity = AGNCharacter::IntegrateBatteryCharge(
		-50.0f, -10.0f, ShippedRecovery, ShippedDrainRate, true, false, 1.0f);
	TestTrue(TEXT("a negative capacity yields a non-negative, finite result rather than an inverted clamp"),
		FMath::IsFinite(NegativeCapacity) && NegativeCapacity >= 0.0f);

	// A negative DRAIN must not charge the torch. This is the tunable-authoring
	// hazard that matters: someone typing -1 into a designer-facing field would
	// otherwise get a battery that fills while it burns, which is invisible in a
	// short playtest.
	const float WithNegativeDrain = AGNCharacter::IntegrateBatteryCharge(
		100.0f, ShippedCapacity, ShippedRecovery, -5.0f, true, false, 1.0f);
	TestEqual(TEXT("a negative drain rate cannot make the torch charge while it is lit"),
		WithNegativeDrain, 100.0f, 0.0f);

	// A zero RECOVERY time must not divide by zero.
	const float WithZeroRecovery = AGNCharacter::IntegrateBatteryCharge(
		0.0f, ShippedCapacity, 0.0f, ShippedDrainRate, false, true, 1.0f);
	TestTrue(TEXT("a zero recovery time is floored, not divided by"),
		FMath::IsFinite(WithZeroRecovery) && WithZeroRecovery >= 0.0f);

	return true;
}

// ---------------------------------------------------------------------------
// 4. The ceiling. Recovery clamps at the top rather than banking a surplus.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryCeilingTest,
	"NightWithGrandpa.GNFearTools.Battery.ClampsAtCapacityOnRecovery",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryCeilingTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	// A long dark window must not overfill. If it did, the optimal play would be
	// to hoard in the dark and burst later, and the battery would stop being a
	// budget and become a bank.
	const float AfterALongDarkWindow = AGNCharacter::IntegrateBatteryCharge(
		ShippedCapacity, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/false, /*bRecovering=*/true, 10000.0f);
	TestEqual(TEXT("a 10000 s dark window refills to exactly the capacity, not past it"),
		AfterALongDarkWindow, ShippedCapacity, 0.0f);
	TestTrue(TEXT("and the result never exceeds the capacity"),
		AfterALongDarkWindow <= ShippedCapacity);

	// One second short of full must be BELOW full, or the clamp is eating
	// real charge.
	const float JustShort = ShippedCapacity - 1.0f;
	const float RecoveredOneSecond = AGNCharacter::IntegrateBatteryCharge(
		JustShort, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		false, true, 1.0f);
	TestEqual(TEXT("one second of recovery from just-short-of-full lands exactly on full, and stops"),
		RecoveredOneSecond, ShippedCapacity, 0.001f);

	// Spending and recovering together is not a thing: spending wins, because it
	// is the one the player is paying for. A caller that passes both true must
	// not get a net gain.
	const float BothFlags = AGNCharacter::IntegrateBatteryCharge(
		200.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/true, /*bRecovering=*/true, 1.0f);
	TestEqual(TEXT("spending beats recovering when both are requested, so a confused caller cannot gain charge"),
		BothFlags, 199.0f, 0.001f);

	// Neither flag: the charge is held, not nudged. This is the case a
	// future third verb would land in, and it is asserted now so the arithmetic
	// is pinned before anything can depend on it.
	const float NeitherFlag = AGNCharacter::IntegrateBatteryCharge(
		200.0f, ShippedCapacity, ShippedRecovery, ShippedDrainRate,
		/*bSpending=*/false, /*bRecovering=*/false, 1.0f);
	TestEqual(TEXT("neither spending nor recovering holds the charge exactly"),
		NeitherFlag, 200.0f, 0.0f);

	return true;
}

// ---------------------------------------------------------------------------
// 5. Monotonicity: draining is non-increasing, forever, at any frame rate.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryMonotonicTest,
	"NightWithGrandpa.GNFearTools.Battery.MonotonicWhileDraining",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryMonotonicTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	// A gauge that goes UP while the torch burns is a lie the player can see, so
	// monotonicity is asserted as a property over a whole night rather than as a
	// single step. Swept at three frame rates because the step size is the only
	// thing a test controls here, and a bug that only appears at 144 fps is still
	// a bug.
	const float FrameSizes[] = { 1.0f / 30.0f, 1.0f / 60.0f, 1.0f / 144.0f };

	for (const float Step : FrameSizes)
	{
		float Charge = ShippedCapacity;
		bool bEverIncreased = false;
		bool bEverHeldWhilePositive = false;
		int32 Steps = 0;

		// Long past exhaustion, so the clamp-at-zero tail is included: a
		// monotonicity check that stops at zero would miss a rebound out of the
		// clamp, which is the most likely way for it to go wrong.
		while (Charge > 0.0f && Steps < 200000)
		{
			const float Previous = Charge;
			Charge = AGNCharacter::IntegrateBatteryCharge(Charge, ShippedCapacity, ShippedRecovery,
				ShippedDrainRate, /*bSpending=*/true, /*bRecovering=*/false, Step);
			if (Charge > Previous)
			{
				bEverIncreased = true;
			}
			if (Previous > 0.0f && Charge >= Previous)
			{
				bEverHeldWhilePositive = true;
			}
			++Steps;
		}

		TestFalse(FString::Printf(
			TEXT("at %.4f s steps the charge never increases while the torch is lit"), Step), bEverIncreased);
		TestFalse(FString::Printf(
			TEXT("at %.4f s steps the charge strictly decreases every step while it is above zero"), Step),
			bEverHeldWhilePositive);
		TestEqual(FString::Printf(
			TEXT("at %.4f s steps it reaches zero in capacity/drainRate steps, not one frame later"), Step),
			Charge, 0.0f, 0.0f);
	}

	// The steps-to-empty count is the frame-rate independence claim: 480 s of
	// light at 1.0/s must take 480 steps at 1 s, 28800 at 1/60 s, and the same
	// 480 s of wall time either way.
	TestEqual(TEXT("480 s of light is 480 one-second steps"), 480.0f, ShippedCapacity / ShippedDrainRate, 0.001f);

	// And the same claim in seconds, which is what the player experiences.
	float Elapsed = 0.0f;
	float Charge = ShippedCapacity;
	const float Step = 1.0f / 60.0f;
	// ⛔ F6, FIXED 2026-12-06 (w99 RV23): BOUNDED. Expected 28 800 steps; the cap is
	// ~1.4x that. Hitting the cap leaves Elapsed at 666.7 s and the assertion below
	// fails, so the bound cannot mask a regression — it converts a hang into a red.
	int32 SixtyHzSteps = 0;
	while (Charge > 0.0f && SixtyHzSteps < 40000)
	{
		Charge = AGNCharacter::IntegrateBatteryCharge(Charge, ShippedCapacity, ShippedRecovery,
			ShippedDrainRate, true, false, Step);
		Elapsed += Step;
		++SixtyHzSteps;
	}
	TestEqual(FString::Printf(
		TEXT("drained at 60 fps it still takes 480 s of wall time, not 480 frames' worth of drift ")
		TEXT("(%d steps, cap 40000 not hit)"), SixtyHzSteps),
		Elapsed, 480.0f, 0.05f);

	return true;
}

// ---------------------------------------------------------------------------
// 6. The band boundaries, pinned to the numbers the UI spec renders.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryBandsTest,
	"NightWithGrandpa.GNFearTools.Battery.BandsMatchTheUISpecThresholds",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryBandsTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	// EGNBatteryBand comparisons are cast to int32: that selects the int32 overload
	// (AutomationTest.h:2124) and its failure message names both numbers. The
	// same-type template at :2325 would accept the enum pair but reports through
	// :2297-2306, which prints no values for a type with no ToString — the comment
	// in the sibling file makes the same argument.
	auto Band = [](const float Normalized)
	{
		return static_cast<int32>(AGNCharacter::ClassifyBattery(Normalized, ShippedLowFraction, ShippedCritical));
	};

	// The four states, and the boundary behaviour. `low` is < 20 % and `critical`
	// is < 5 % in ui_spec §4.3's table, so 0.20 itself is Full and 0.05 itself is
	// Low — the spec's comparisons are strict less-than, and matching them exactly
	// is the whole point, because a widget that turns amber one frame before the
	// beam starts stuttering trains the player to distrust the gauge.
	TestEqual(TEXT("100 % is Full"), Band(1.0f), static_cast<int32>(EGNBatteryBand::Full));
	TestEqual(TEXT("20.1 % is still Full"), Band(0.201f), static_cast<int32>(EGNBatteryBand::Full));
	TestEqual(TEXT("exactly 20 % is Full, because ui_spec's low band is a strict <"),
		Band(ShippedLowFraction), static_cast<int32>(EGNBatteryBand::Full));
	TestEqual(TEXT("19.9 % is Low, the first value the gauge turns amber"),
		Band(0.199f), static_cast<int32>(EGNBatteryBand::Low));
	TestEqual(TEXT("exactly 5 % is Low, because ui_spec's critical band is a strict <"),
		Band(ShippedCritical), static_cast<int32>(EGNBatteryBand::Low));
	TestEqual(TEXT("4.9 % is Critical, the last red cell"),
		Band(0.049f), static_cast<int32>(EGNBatteryBand::Critical));
	TestEqual(TEXT("exactly 0 is Empty"), Band(0.0f), static_cast<int32>(EGNBatteryBand::Empty));

	// A NEGATIVE normalized value cannot occur in shipping (the integrator clamps
	// at 0) but a designer-authored gauge could produce one, and it must not
	// classify as Full — a NaN or a negative reading must be treated as the
	// conservative end, which is Empty.
	TestEqual(TEXT("a negative reading classifies as Empty, not Full"),
		Band(-0.5f), static_cast<int32>(EGNBatteryBand::Empty));
	TestEqual(TEXT("a NaN reading classifies as Empty, not Full"),
		Band(std::numeric_limits<float>::quiet_NaN()), static_cast<int32>(EGNBatteryBand::Empty));

	// A descriptor INVERTING the thresholds — Low below Critical, which a
	// mis-edited property would do — must not produce an unreachable band.
	//
	// ✅ THIS CONTRACT IS NOW SATISFIED, AND THE ASSERTION BELOW IS UNCHANGED
	// FROM THE ONE THAT DISCOVERED THE BUG. It is the exhaustiveness sweep a few
	// lines down that used to be written backwards; the value assertion here was
	// always right and has been passing since the fix.
	//
	// WHAT THE BUG WAS, for the record, because "this used to be broken" is only
	// useful if it says what. AGNCharacter::ClassifyBattery claimed in its own
	// comment (GNCharacter.cpp:1865-1868) that "The two boundaries are ordered
	// before they are compared", and did not order them — it only clamped both to
	// non-negative. With Low = 0.05 and Critical = 0.20 the first test
	// (`Normalized < Critical`) took every value below 0.20 and the second test's
	// window `[Critical, Low)` was empty, so the Low band could never be returned
	// and a HUD cell that has a Low state for would render a cell nothing can ever
	// light. The shipped values (Low 0.20, Critical 0.05) were already correctly
	// ordered, which is exactly why the bug was invisible until this test swept
	// the whole domain with the pair the other way round.
	//
	// THE FIX ORDERS THE PAIR BY VALUE, not by argument position, because Critical
	// is the LOWER boundary: GNCharacter.cpp:1883-1886 takes the larger of the two
	// as Low and the smaller as Critical. That keeps all four bands reachable
	// whatever a designer types.
	//
	// NOTE THIS TEST REACHES THE FIXED CODE DIRECTLY. It calls the STATIC
	// ClassifyBattery with explicit bounds, not GetBatteryBand(), which would
	// read BatteryLowFraction and BatteryCriticalFraction off an instance and
	// clamp the question to the shipped pair. That distinction was the open
	// question — a test that exercised the instance accessor would have kept
	// passing or failing for reasons that had nothing to do with the ordering —
	// and it is settled by the fact that this assertion PASSED in the same run
	// (_staging/automation_run_2026-09-28.txt) that the sweep below failed: with
	// the old un-ordered code, ClassifyBattery(0.10, 0.05, 0.20) returns Critical
	// and this line would have errored. It did not. The fixed code was in the
	// tested binary, and this assertion is what proved it.
	TestEqual(TEXT("inverted thresholds do not make a band unreachable: 10 %% of a 0.05/0.20 pair is a "
		"renderable state, not Critical. ClassifyBattery (GNCharacter.cpp:1883-1886) orders the two bounds "
		"against each other BY VALUE, so the pair works whichever way round a designer types it"),
		static_cast<int32>(AGNCharacter::ClassifyBattery(0.10f, 0.05f, 0.20f)),
		static_cast<int32>(EGNBatteryBand::Low));

	// Exhaustive over the whole domain, so the claim is not mistaken for a single
	// good sample point. Every band the function can return for a correctly
	// ordered pair, sampled, must also be reachable for the inverted pair. This is
	// the assertion that turns "0.10 came back odd" into "one whole band is
	// dead", and it is written so the failure message can name the band.
	//
	// ⛔ THE DIRECTION OF THIS ONE WAS INVERTED, AND IT WAS THE ONLY RED ASSERTION
	// IN THE TEST. It read
	//
	//     TestFalse(TEXT("with Low BELOW Critical the Low band is UNREACHABLE ..."),
	//               (ReachableMask & (1u << Low)) != 0u);
	//
	// i.e. it asserted that the Low band CANNOT be reached — pinning the DEFECT as
	// the expected behaviour. That is the mirror image of pinning a fix, and it
	// is the same mistake in the other direction: once the production code stopped
	// being broken, an assertion demanding that it stay broken fails on correct
	// code, and the failure text ("Expected '...the Low band is UNREACHABLE...' to
	// be false") reads like a new regression. What the run of 2026-09-28 recorded
	// was the fixed code satisfying the contract and the test refusing to believe
	// it. The observed mask is now 0x7 (Full 0, Low 1, Critical 2 all reachable;
	// Empty is absent only because the sweep starts above 0, and ClassifyBattery
	// returns Empty only at or below 0 — GNCharacter.cpp:1888-1891).
	//
	// A bitmask rather than a TSet<int32>: it needs no container include in a
	// file whose include list is deliberately short, and EGNBatteryBand is small
	// and dense so the shift is safe. Empty(0) is deliberately not swept for —
	// ClassifyBattery returns Empty only for a reading at or below 0
	// (GNCharacter.cpp:1888-1891) and the sweep starts at 0.01, so Empty's
	// absence here is correct rather than a second defect.
	{
		uint32 ReachableMask = 0;
		for (int32 Step = 1; Step <= 100; ++Step)
		{
			ReachableMask |= 1u << static_cast<int32>(
				AGNCharacter::ClassifyBattery(Step / 100.0f, 0.05f, 0.20f));
		}

		// EGNBatteryBand is Full=0, Low=1, Critical=2, Empty=3
		// (GNCharacter.h), so Low is bit 1. Asserted TRUE: with the bounds ordered
		// by value, the Low band is reachable whatever order the two were written
		// in, and the sample sweep above proves it across the whole 0.01..1 domain
		// rather than at one hand-picked point.
		TestTrue(*FString::Printf(
			TEXT("with Low BELOW Critical the Low band is still REACHABLE across the whole 0.01..1 domain — "
				 "sweep mask 0x%x, and Low is bit 1. ClassifyBattery orders the two bounds by value "
				 "(GNCharacter.cpp:1883-1886), so a designer who types the pair the wrong way round loses "
				 "nothing. Before that ordering existed the mask was 0x5: only Full and Critical, and a HUD "
				 "cell that nothing could ever enter"),
			ReachableMask),
			(ReachableMask & (1u << static_cast<int32>(EGNBatteryBand::Low))) != 0u);
	}

	// The re-arm line and the low line are ONE number on purpose, so "warned" and
	// "re-armed" cannot drift apart. ⛔ F4, FIXED 2026-12-06 (w99 RV23): this used to
	// compare ShippedRearm against ShippedLowFraction — two TEST LITERALS — so
	// decoupling the two production members in GNCharacter.h still passed. It now
	// compares the LIVE values.
	const AGNCharacter* const CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the AGNCharacter class default object"), CDO))
	{
		return false;
	}
	TestEqual(TEXT("BatteryRearmFraction equals BatteryLowFraction on the LIVE class: one line, two meanings"),
		FGNCharacterTestAccessor::GetBatteryRearmFraction(*CDO),
		FGNCharacterTestAccessor::GetBatteryLowFraction(*CDO), 0.0f);

	// And the number the re-arm costs, which is the concrete price of running the
	// battery dry and therefore the thing a designer needs to see change.
	const float DarkWindow = (ShippedRearm * ShippedCapacity) / (ShippedCapacity / ShippedRecovery);
	AddInfo(FString::Printf(
		TEXT("running the battery dry costs %.0f s of enforced dark (%.0f %% of the shipped %.0f s night), ")
		TEXT("re-armed at %.0f %%. A window, not a death — and survivable only because listening costs no battery."),
		DarkWindow, (DarkWindow / ShippedNightSeconds) * 100.0f, ShippedNightSeconds, ShippedRearm * 100.0f));

	return true;
}

// ---------------------------------------------------------------------------
// 7. The dying bulb: it flickers, and it never strobes to black.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsFlickerTest,
	"NightWithGrandpa.GNFearTools.Battery.FlickerStaysInRangeAndActuallyFlickers",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsFlickerTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	constexpr float BaseIntensity = 26000.0f;   // GNCharacter.h FlashlightIntensity
	constexpr float FlickerFloor = 0.25f;        // GNCharacter.h BatteryFlickerFloor
	constexpr float PhaseSteps = 512.0f;        // sweep the whole sawtooth

	float Minimum = TNumericLimits<float>::Max();
	float Maximum = -TNumericLimits<float>::Max();
	int32 DistinctBuckets = 0;
	int32 LastBucket = -1;

	for (int32 i = 0; i <= static_cast<int32>(PhaseSteps); ++i)
	{
		const float Phase = static_cast<float>(i) / PhaseSteps;
		const float Intensity = AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, FlickerFloor, Phase);

		TestTrue(TEXT("the flicker output is finite at every phase"), FMath::IsFinite(Intensity));
		Minimum = FMath::Min(Minimum, Intensity);
		Maximum = FMath::Max(Maximum, Intensity);

		// It really flickers, rather than sitting at one value: bucketed into 16
		// steps so a continuous curve is distinguished from a two-state strobe
		// without being sensitive to float noise.
		const int32 Bucket = FMath::FloorToInt(Intensity / BaseIntensity * 16.0f);
		if (Bucket != LastBucket)
		{
			LastBucket = Bucket;
			++DistinctBuckets;
		}
	}

	// The two bounds. Never above base (that would make a dying bulb BRIGHTER
	// than a healthy one) and never at zero (that is a strobe, not a failing
	// bulb — and ui_spec §2.5 item N-8, the photosensitivity control, is still
	// unresolved while GDD.md:46 mandates a red flash regardless, so the floor is
	// deliberately conservative until someone owns that decision).
	TestTrue(FString::Printf(TEXT("the dimmest frame is %.0f, at or above the %.0f floor (25 %% of base)"),
		Minimum, BaseIntensity * FlickerFloor),
		Minimum >= BaseIntensity * FlickerFloor - 0.01f);
	TestTrue(TEXT("the beam never blacks out"), Minimum > 0.0f);
	TestTrue(TEXT("the brightest frame is the base intensity, so a dying bulb is never brighter than a healthy one"),
		Maximum <= BaseIntensity + 0.01f);
	TestTrue(TEXT("and it actually reaches full brightness somewhere in the cycle"),
		Maximum >= BaseIntensity - 0.01f);

	// A curve, not a switch.
	TestTrue(TEXT("the flicker takes many distinct values across one cycle, so it reads as a curve and not a strobe"),
		DistinctBuckets > 4);

	// The floor is clamped, so a designer typing 1.5 cannot make the "dimmest"
	// state the brightest one, and typing -1 cannot drive the light negative and
	// invert its attenuation.
	TestTrue(TEXT("a floor above 1 is clamped: the result never exceeds the base"),
		AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, 1.5f, 0.0f) <= BaseIntensity + 0.01f);
	TestTrue(TEXT("a negative floor is clamped: the result stays non-negative"),
		AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, -1.0f, 0.0f) >= 0.0f);

	// Purity, which is what lets the UI strip share the beam's rate as
	// ui_spec §4.3 requires. A phase in must always give the same intensity out;
	// an FMath::FRand per frame would break this and make the widget's
	// "same rate" requirement unachievable.
	TestEqual(TEXT("the same phase always gives the same intensity, so the flicker is reproducible"),
		AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, FlickerFloor, 0.37f),
		AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, FlickerFloor, 0.37f), 0.0f);

	// The phase is wrapped, so a caller that passes seconds instead of a 0..1
	// sawtooth gets a still image rather than a beam pinned to one value.
	//
	// ⛔ TOLERANCE SCALED TO THE MAGNITUDE, because 0.001 is BELOW ONE ULP here.
	// It failed with "expected 9575.666016, but it was 9575.669922". A float32
	// near 9576 has a ULP of 2^-10 ≈ 0.00098, so the 0.001 this test allowed is
	// one representable step — and the two calls are not the same input:
	// ComputeFlashlightIntensity takes FMath::Frac of the phase, and Frac(2.37f)
	// and Frac(0.37f) come from two DIFFERENT float32 values that are not exactly
	// 2.0 apart, so their fracs already differ by a few ULP before the intensity
	// curve amplifies them. The observed gap is 0.0039, i.e. 4 ULP, which is
	// precisely what "the same wrapped phase" means in float32.
	//
	// The tolerance below is relative (2e-6 of the value ≈ 19 ULP), which is what
	// a "same phase in, same intensity out" claim needs to say, and it is still
	// tight enough that an UNWRAPPED phase — which changes the intensity by a
	// visible fraction of the base — fails immediately. The Max keeps the floor
	// for the small-magnitude cases in the same sweep.
	const float WrappedOut = AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, FlickerFloor, 2.37f);
	const float UnwrappedOut = AGNCharacter::ComputeFlashlightIntensity(BaseIntensity, FlickerFloor, 0.37f);
	TestEqual(TEXT("the phase wraps, so an out-of-range phase is not a constant beam"),
		WrappedOut, UnwrappedOut, FMath::Max(0.001f, FMath::Abs(UnwrappedOut) * 2.0e-6f));

	// A degenerate base is refused rather than propagated.
	TestEqual(TEXT("a zero base intensity is a dark beam, not a NaN"),
		AGNCharacter::ComputeFlashlightIntensity(0.0f, FlickerFloor, 0.5f), 0.0f, 0.0f);
	TestTrue(TEXT("a NaN base intensity is refused"),
		FMath::IsFinite(AGNCharacter::ComputeFlashlightIntensity(std::numeric_limits<float>::quiet_NaN(), FlickerFloor, 0.5f)));

	return true;
}

// ===========================================================================
// TIER 2 — needs a spawned AGNCharacter in a headless world.
// ===========================================================================

// ---------------------------------------------------------------------------
// 8. THE NO-SOFTLOCK INVARIANT. An empty battery must not remove the verb.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsListenSurvivesEmptyBatteryTest,
	"NightWithGrandpa.GNFearTools.Abilities.ListenSurvivesAnEmptyBattery",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsListenSurvivesEmptyBatteryTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("GNFearToolsListenSurvivesEmptyBattery"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Player = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		return false;
	}

	// Drive the battery to genuinely empty, through the PUBLIC step, so the
	// exhaustion latch and its side effects all run rather than being simulated.
	TestTrue(TEXT("BeginPlay ran, so the battery was filled"), Player->HasActorBegunPlay());
	TestEqual(TEXT("the battery starts full"), Player->GetFlashlightBatteryNormalized(), 1.0f, 0.001f);

	// A peek is refused without the light, so the light is the only way to spend
	// — turn it on and hold it past the capacity.
	Player->SetFlashlight(true);
	TestTrue(TEXT("the light is on"), Player->IsFlashlightOn());

	// ⛔ F6, FIXED 2026-12-06 (w99 RV23): BOUNDED. Expected 480 one-second steps
	// (capacity 480 at 1.0/s). An unbounded `while (!IsBatteryExhausted())` hangs the
	// entire automation run if a regression stops the step from reaching the latch,
	// and a hang loses all 262 tests, not one. The cap is 20x the expected count, and
	// the assertion below is the "cap was not hit" check: exit via the cap leaves the
	// battery unexhausted and goes red.
	int32 DrainSteps = 0;
	while (!Player->IsBatteryExhausted() && DrainSteps < 10000)
	{
		// Stepped, so the band edges and the exhaustion branch are all genuinely
		// executed rather than jumped over.
		Player->UpdateFlashlightBattery(1.0f);
		++DrainSteps;
	}

	TestTrue(FString::Printf(
		TEXT("holding the light until the capacity is reached exhausts the battery (took %d one-second ")
		TEXT("steps, cap 10000 not hit)"), DrainSteps),
		Player->IsBatteryExhausted());
	TestEqual(TEXT("the charge is exactly zero, never negative"),
		Player->GetFlashlightBatterySeconds(), 0.0f, 0.0f);
	TestEqual(TEXT("the gauge reads exactly zero, so the HUD renders an empty battery and not a negative one"),
		Player->GetFlashlightBatteryNormalized(), 0.0f, 0.0f);
	TestEqual(TEXT("the band is Empty"), static_cast<int32>(Player->GetBatteryBand()),
		static_cast<int32>(EGNBatteryBand::Empty));

	// THE ASSERTION. With no torch and no charge, listening must still work —
	// because listening is the game's primary verb (GDD.md:38 names it verb #1)
	// and it is the ONLY thing that costs no battery. If this ever fails, the
	// battery has become a gate rather than a pressure and the night can be lost
	// to a resource instead of to Grandpa.
	Player->SetListening(true);
	TestTrue(TEXT("THE INVARIANT: listening is available on a completely dead battery"),
		Player->IsListening());

	// And listening did not secretly spend anything, and did not re-arm the
	// torch: the charge is still zero and the light is still off.
	TestEqual(TEXT("listening costs no battery, so the charge is untouched"),
		Player->GetFlashlightBatterySeconds(), 0.0f, 0.0f);
	TestFalse(TEXT("and the light is still off"), Player->IsFlashlightOn());

	// The light stays refused while exhausted, which is what makes the dark
	// window a real window rather than a suggestion.
	Player->SetFlashlight(true);
	TestFalse(TEXT("the light is still refused after pressing F on a dead battery"),
		Player->IsFlashlightOn());

	Player->Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// 9. Exhaustion is a latch with a re-arm, not a per-frame test.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsBatteryRearmTest,
	"NightWithGrandpa.GNFearTools.Battery.ExhaustionLatchesUntilRearm",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsBatteryRearmTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("GNFearToolsBatteryRearm"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Player = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		return false;
	}

	const float Capacity = Player->GetFlashlightBatteryCapacity();
	const float RearmAt = Capacity * ShippedRearm;

	// Empty it through the public step, with the light on. Bounded (RV23-F6): a
	// latch regression must fail the test, not hang the run.
	Player->SetFlashlight(true);
	int32 DrainSteps = 0;
	while (!Player->IsBatteryExhausted() && DrainSteps < 10000)
	{
		Player->UpdateFlashlightBattery(1.0f);
		++DrainSteps;
	}
	TestTrue(FString::Printf(
		TEXT("the battery is exhausted (took %d one-second steps, cap 10000 not hit)"), DrainSteps),
		Player->IsBatteryExhausted());

	// Now recover in the dark, one second at a time, and watch the latch clear at
	// the re-arm line and NOT before it. A latch that cleared on the first
	// recovered unit would let a player machine-gun the switch on a sliver, which
	// is the flicker-at-frame-rate failure bStaminaExhausted already documents
	// for the sprint pool.
	bool bLatchedBelowRearm = false;
	float ChargeAtFirstRefusalClear = -1.0f;

	for (int32 Second = 0; Second < 200; ++Second)
	{
		Player->UpdateFlashlightBattery(1.0f);
		const float Charge = Player->GetFlashlightBatterySeconds();
		const bool bLatched = Player->IsBatteryExhausted();

		if (bLatched && Charge < RearmAt)
		{
			bLatchedBelowRearm = true;
		}
		if (!bLatched && ChargeAtFirstRefusalClear < 0.0f)
		{
			ChargeAtFirstRefusalClear = Charge;
		}
		if (!bLatched)
		{
			break;
		}
	}

	TestTrue(TEXT("the latch holds through the whole dark window below the re-arm line"),
		bLatchedBelowRearm);
	TestTrue(TEXT("and it clears on recovery"), !Player->IsBatteryExhausted());
	TestTrue(FString::Printf(TEXT("it cleared at or above the re-arm line (%.2f of %.2f)"),
		ChargeAtFirstRefusalClear, RearmAt),
		ChargeAtFirstRefusalClear >= RearmAt - 0.001f);

	// The window's real length, measured rather than asserted from a comment.
	TestTrue(FString::Printf(TEXT("the enforced dark window is around %.0f s, as the header claims"),
		ChargeAtFirstRefusalClear / (Capacity / ShippedRecovery)),
		FMath::Abs(ChargeAtFirstRefusalClear / (Capacity / ShippedRecovery) - 48.0f) < 3.0f);

	// The light works again once re-armed, and refused no more.
	Player->SetFlashlight(true);
	TestTrue(TEXT("the light fires again after the re-arm"), Player->IsFlashlightOn());

	// A battery pickup clears the latch too, and only if it actually re-arms:
	// a 1-second pickup into an empty battery must not be a free full charge.
	Player->SetFlashlight(false);
	Player->SetFlashlight(true);
	// Bounded (RV23-F6), same reason as the drain above.
	DrainSteps = 0;
	while (!Player->IsBatteryExhausted() && DrainSteps < 10000)
	{
		Player->UpdateFlashlightBattery(1.0f);
		++DrainSteps;
	}
	TestTrue(FString::Printf(
		TEXT("drained again (took %d one-second steps, cap 10000 not hit)"), DrainSteps),
		Player->IsBatteryExhausted());

	Player->AddFlashlightCharge(1.0f);
	TestTrue(TEXT("a 1 s pickup into a dead battery does NOT clear the latch, because 1 s is below the re-arm line"),
		Player->IsBatteryExhausted());

	Player->AddFlashlightCharge(RearmAt);
	TestFalse(TEXT("a pickup that carries the charge past the re-arm line does clear it"),
		Player->IsBatteryExhausted());

	// A negative pickup is refused rather than silently turned into a drain or a
	// refill, because a mis-wired trigger volume is the likely way to produce one.
	const float Before = Player->GetFlashlightBatterySeconds();
	Player->AddFlashlightCharge(-100.0f);
	TestEqual(TEXT("a negative pickup changes nothing"),
		Player->GetFlashlightBatterySeconds(), Before, 0.0f);

	// A pickup cannot bank a surplus, so hoarding in the dark is not a strategy.
	Player->AddFlashlightCharge(100000.0f);
	TestEqual(TEXT("a pickup clamps at the capacity rather than overflowing it"),
		Player->GetFlashlightBatteryNormalized(), 1.0f, 0.001f);

	Player->Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// 10. Peek's refusals, and the fact that it costs the battery.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsPeekRefusalsTest,
	"NightWithGrandpa.GNFearTools.Abilities.PeekRefusalsAndCost",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsPeekRefusalsTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("GNFearToolsPeekRefusals"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Player = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		return false;
	}

	// REFUSAL 1 — no light. Peeking is looking, and looking here means the torch,
	// so a peek with the beam off is refused rather than half-performed. And it is
	// NOT auto-enabling the light, because switching a light on behind the player's
	// back also notifies the GameMode, i.e. it tells Grandpa something.
	TestFalse(TEXT("the light is off to begin with"), Player->IsFlashlightOn());
	Player->SetPeeking(true);
	TestFalse(TEXT("REFUSAL: peeking with the light off is a no-op"), Player->IsPeeking());
	TestFalse(TEXT("...and it did not switch the light on as a side effect"), Player->IsFlashlightOn());

	// With the light on, the peek engages.
	Player->SetFlashlight(true);
	Player->SetPeeking(true);
	TestTrue(TEXT("with the light on, a peek engages"), Player->IsPeeking());

	// THE COST. The battery must actually move while peeking, at the same rate
	// as the beam, which is the pricing claim in the header: peeking is exactly
	// as expensive as holding the torch and strictly cheaper, because it does not
	// move you.
	const float BeforePeek = Player->GetFlashlightBatterySeconds();
	Player->UpdateFlashlightBattery(10.0f);
	const float AfterPeek = Player->GetFlashlightBatterySeconds();
	TestEqual(TEXT("a peek spends the battery, 10 s of it for 10 s of peek"),
		BeforePeek - AfterPeek, 10.0f, 0.01f);

	// And it is the SAME rate as the beam, so there is no third price to
	// remember: the only way to spend the battery is to use your eyes.
	TestEqual(TEXT("peek and beam cost the same per second, because they are the same act"),
		BeforePeek - AfterPeek, 10.0f * ShippedDrainRate, 0.01f);

	// REFUSAL 2 — a dead battery. This is the coupling that makes exhaustion
	// bite: it takes the look away as well as the beam.
	Player->SetPeeking(false);
	// Bounded (RV23-F6), same reason as the other drains.
	int32 DrainSteps = 0;
	while (!Player->IsBatteryExhausted() && DrainSteps < 10000)
	{
		Player->UpdateFlashlightBattery(1.0f);
		++DrainSteps;
	}
	TestTrue(FString::Printf(
		TEXT("the battery is exhausted (took %d one-second steps, cap 10000 not hit)"), DrainSteps),
		Player->IsBatteryExhausted());
	Player->SetPeeking(true);
	TestFalse(TEXT("REFUSAL: peeking on a dead battery is a no-op"), Player->IsPeeking());

	// REFUSAL 3 — and the light going out ends a running peek, because a peek
	// cannot outlive the torch it is paid for.
	Player->AddFlashlightCharge(Player->GetFlashlightBatteryCapacity());
	Player->SetFlashlight(false);
	Player->SetFlashlight(true);
	TestTrue(TEXT("the battery is refilled and the light is back"), Player->IsFlashlightOn());
	Player->SetPeeking(true);
	TestTrue(TEXT("a peek engages again"), Player->IsPeeking());
	Player->SetFlashlight(false);
	TestFalse(TEXT("REFUSAL: turning the light off ends the peek"), Player->IsPeeking());

	// Listen and peek are mutually exclusive, in both directions. Two verbs that
	// both claim the body cannot both be true, and each has to give way.
	Player->SetFlashlight(true);
	Player->SetPeeking(true);
	TestTrue(TEXT("peeking"), Player->IsPeeking());
	Player->SetListening(true);
	TestTrue(TEXT("listening starts"), Player->IsListening());
	TestFalse(TEXT("and it ended the peek"), Player->IsPeeking());

	// The peek's own ceiling. PeekElapsed is only advanced by UpdateAbilities,
	// which only Tick calls, so the DEADLINE is not assertable here — see the
	// file header. What IS assertable is the configured duration, and it is
	// asserted against the literal so that retuning PeekMaxDuration breaks this
	// test rather than silently changing the design.
	TestEqual(TEXT("the peek is a lean and not a stance: 2.5 s"),
		FGNCharacterTestAccessor::GetPeekMaxDuration(*Player), 2.5f, 0.0f);
	TestTrue(TEXT("and one 5 % gauge cell funds several peeks, which is the pricing claim"),
		(0.05f * Player->GetFlashlightBatteryCapacity()) / FGNCharacterTestAccessor::GetPeekMaxDuration(*Player) > 5.0f);

	Player->Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// 11. The stamina price of listening, and that it is a different resource.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsListenStaminaCostTest,
	"NightWithGrandpa.GNFearTools.Abilities.ListenCostsStaminaNotBattery",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsListenStaminaCostTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("GNFearToolsListenStaminaCost"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Player = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		return false;
	}

	// THE PRICE, as configured. This is the assertion the file can make about a
	// pool that is only advanced inside a private Tick-driven helper; the APPLIED
	// spend over time is the PIE item listed in the file header.
	const float DrainRate = FGNCharacterTestAccessor::GetListenStaminaDrainRate(*Player);
	TestEqual(TEXT("listening costs 0.35 stamina units per second"), DrainRate, 0.35f, 0.0f);

	const float Pool = Player->GetSprintStaminaPoolSeconds();
	TestTrue(TEXT("the pool buys a bounded, non-trivial session rather than a whole night"),
		Pool / DrainRate > 10.0f);
	TestTrue(TEXT("and short enough that listening cannot be camped"),
		Pool / DrainRate < ShippedNightSeconds);

	// The derivation behind the number, restated as an assertion so it cannot be
	// re-tuned past its own justification. The pool is 6 s and the recovery is
	// 12 s, so at 0.5/s a listen session would cost exactly what a full recovery
	// restores and the verb would be strictly unaffordable — usable only inside a
	// chase, which is SPRINT's scope and not its own.
	const float Recovery = Player->GetSprintStaminaRecoverySeconds();
	// ⛔ F7, FIXED 2026-12-06 (w99 RV23). The old assertion compared
	// Pool * DrainRate against Recovery * (Pool / Recovery), which is exactly Pool —
	// Recovery cancelled out, so it reduced to DrainRate < 1 (already asserted two
	// blocks below) and a 0.1 s recovery passed.
	//
	// The claim the comment above actually makes is a RATE claim: a listen session
	// spends `DrainRate` units/s while a full sprint-stamina refill restores
	// `Pool / Recovery` units/s (Pool units in Recovery seconds). Listening is
	// sustainable iff the spend is slower than the refill. Both sides are units per
	// second, so nothing cancels, and the sensitivity is the right way round:
	//   * Recovery 20 s -> refill 0.30/s -> 0.35 < 0.30 fails  (slower refill = unsustainable)
	//   * Recovery 0.1 s -> refill 60/s  -> passes            (faster refill IS more sustainable)
	//   * DrainRate 0.6  -> fails                              (a dearer listen is unsustainable)
	// Note this is deliberately NOT `Pool * DrainRate < Recovery`: that compares a
	// unit count against a duration and FAILS when the recovery gets FASTER, which
	// would be the wrong direction.
	const float RefillRatePerSecond = Pool / Recovery;
	TestTrue(FString::Printf(
		TEXT("listening spends %.2f units/s and a full refill restores %.2f units/s, so listening is ")
		TEXT("sustainable: %s"),
		DrainRate, RefillRatePerSecond, DrainRate < RefillRatePerSecond ? TEXT("yes") : TEXT("NO")),
		DrainRate < RefillRatePerSecond);

	// And it drains faster than the sprint per second — listening is the cheaper
	// verb, so a player who over-listens arrives at a chase tired rather than
	// broken. Sprint is the hard-currency drain at 1.0/s.
	TestTrue(TEXT("listening is cheaper per second than sprinting, so over-listening costs the reserve without emptying it"),
		DrainRate < 1.0f);

	// THE RESOURCE SPLIT, which is the load-bearing design claim and the one a
	// reviewer should check first. Listening is priced in stamina and peek in
	// battery; if both were priced in one, they would be one ability with two
	// animations, and the "no softlock" property in test 8 would be an accident
	// rather than a rule.
	Player->SetFlashlight(true);

	// ⛔ THE BATTERY IS SPENT DOWN FIRST, AND THAT IS THE WHOLE POINT OF THIS
	// BLOCK. "The battery recovers while listening" was asserted against a battery
	// that BeginPlay had just filled to capacity (GNCharacter.cpp:455,
	// `FlashlightBatterySeconds = FlashlightBatteryCapacity`), so the comparison
	// was `clamp(full + 20, 0, full) > full` — false for every value of the
	// world. It failed with "Expected 'the battery RECOVERS while listening' to be
	// true" in the run of 2026-09-28, and no correct integrator could ever have
	// satisfied it: a full battery cannot get fuller.
	//
	// Production was never in question. The spending predicate is
	// `bFlashlightOn || bPeeking` (GNCharacter.cpp:2026) and listening forces the
	// light off, so the torch genuinely does idle while you listen. What was wrong
	// is the PRECONDITION, so the precondition is what changes: spend the charge
	// first, which makes "recovers" measurable at all, and the assertion then
	// states the design property its own comment describes — a player whose torch
	// has just died gets their charge back while doing the thing they must do in
	// the dark.
	Player->UpdateFlashlightBattery(300.0f);   // 300 s at 1.0/s drains 480 -> 180
	const float BatteryBefore = Player->GetFlashlightBatterySeconds();
	TestTrue(TEXT("the precondition holds: the torch is lit and the charge is below capacity, so 'recovers' "
		"is a measurable claim and not a comparison of a full battery against itself"),
		BatteryBefore > 0.0f && BatteryBefore < ShippedCapacity);

	Player->SetListening(true);

	// Listening forces the light off, which is the mechanism by which it avoids
	// the battery entirely.
	TestFalse(TEXT("starting to listen switches the light off — that is why it is battery-free"),
		Player->IsFlashlightOn());
	TestTrue(TEXT("and listening is now engaged"), Player->IsListening());

	// With the light off and no peek, the battery RECOVERS while listening. This
	// is the strongest form of the no-softlock claim: listening does not merely
	// avoid the battery, it repairs it, so a player whose torch has just died gets
	// their charge back while doing the thing they have to do in the dark.
	Player->UpdateFlashlightBattery(10.0f);
	TestTrue(TEXT("the battery RECOVERS while listening, because listening needs no torch"),
		Player->GetFlashlightBatterySeconds() > BatteryBefore);

	Player->Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// 12. The dying flashlight is measured against the THREAT's live thresholds.
// ---------------------------------------------------------------------------
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFearToolsDyingLightNoiseBandTest,
	"NightWithGrandpa.GNFearTools.Noise.DyingLightSitsBetweenStalkAndCharge",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNFearToolsDyingLightNoiseBandTest::RunTest(const FString& Parameters)
{
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("GNFearToolsDyingLightNoiseBand"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	// A real threat, because the two THRESHOLDS are read live. ⛔ F5, CORRECTED
	// 2026-12-06 (w99 RV23): this used to claim the values checked against are "the
	// ones the SHIPPED BP_Threat will actually carry — and BP_Threat overrides them".
	// That is not what the code reads. A bare AGNThreat carries the C++ class
	// defaults (GNThreat.h StalkHearingThreshold / ChargeHearingThreshold); BP_Threat's
	// per-instance overrides are invisible to this test, and they are the project's
	// top UNVERIFIED item. So this asserts the band against the C++ DEFAULTS, and the
	// Blueprint-tuned band remains a PIE measurement.
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
	{
		return false;
	}

	AGNCharacter* const Player = SpawnPlayer(World);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		Grandpa->Destroy();
		return false;
	}

	// ⛔ F5, FIXED 2026-12-06 (w99 RV23): the loudness is READ FROM PRODUCTION, not
	// typed. It used to be a hardcoded 0.35f on both sides of every comparison, so
	// retuning DyingFlashlightNoiseLoudness to 0.8 (above Charge) made a dying bulb
	// charge the player while every assertion here stayed green. The accessor reads
	// the protected UPROPERTY (there is no public getter).
	const float DyingLoudness = FGNCharacterTestAccessor::GetDyingFlashlightNoiseLoudness(*Player);

	// Those two are PUBLIC UPROPERTYs on AGNThreat, and this is the assertion that
	// keeps a gameplay tune and a UI tune from drifting apart: the audible band a
	// dying torch occupies is defined in character code and consumed in threat code,
	// and nothing else in the module ties those two files together.
	TestTrue(FString::Printf(
		TEXT("the dying flashlight is loud enough to be HEARD: %.3f is at or above StalkHearingThreshold %.3f"),
		DyingLoudness, Grandpa->StalkHearingThreshold),
		DyingLoudness >= Grandpa->StalkHearingThreshold);
	TestTrue(FString::Printf(
		TEXT("but never loud enough to charge: %.3f is below ChargeHearingThreshold %.3f"),
		DyingLoudness, Grandpa->ChargeHearingThreshold),
		DyingLoudness < Grandpa->ChargeHearingThreshold);

	// The consequence, stated as the design claim it is: a dying torch makes him
	// come, and it does not kill you. The band is exactly one wide.
	AddInfo(FString::Printf(
		TEXT("dying-light loudness %.3f vs the live threat's Stalk=%.2f Charge=%.2f -> the band is ")
		TEXT("Stalk-only, so a low battery warns without executing. A value >= Charge would make a ")
		TEXT("dying battery the most lethal thing in the game."),
		DyingLoudness, Grandpa->StalkHearingThreshold, Grandpa->ChargeHearingThreshold));

	// The hearing path itself, as far as it can be checked without a running
	// perception update. UAISense_Hearing::ReportNoiseEvent is
	// static AIMODULE_API at AISense_Hearing.h:106 with the signature
	// (UObject*, FVector, float Loudness = 1.f, AActor* = nullptr,
	//  float MaxRange = 0.f, FName = NAME_None), and AGNCharacter calls it with
	// four arguments — which is what leaves MaxRange at 0 = unlimited, so the
	// MaxRange branch at AISense_Hearing.cpp:152 is inactive and the audible
	// radius is exactly HearingRange * Loudness, linear (:147).
	//
	// What is asserted here is the ARITHMETIC of that model, at the shipped
	// HearingRange. What is NOT assertable without a live perception system is
	// that the sense actually fires; that is the PIE item in the file header and
	// the `grep "\[GNLog\] battery band"` evidence in Saved/Logs.
	const float HearingRange = Grandpa->HearingRange;
	const float AudibleRadius = HearingRange * DyingLoudness;
	AddInfo(FString::Printf(
		TEXT("at the shipped HearingRange=%.0f a dying torch is audible to %.0f cm (%.1f m). ")
		TEXT("GDD.md:41 puts a walk at 40 m and a sprint at 120 m, which the shipped 4000 cm does NOT ")
		TEXT("yet deliver (GNThreat.h:89-92 files that as a separate measured pass) — so this radius is ")
		TEXT("the tuned one, not the GDD one, and the number to watch if the band feels wrong in PIE."),
		HearingRange, AudibleRadius, AudibleRadius / 100.0f));

	TestTrue(TEXT("the dying torch is audible at a radius that is a nuisance, not a death sentence"),
		AudibleRadius > 500.0f && AudibleRadius < HearingRange);

	// The noise ladder the rest of the module already established, with the dying
	// bulb placed in it. These are the CHARACTER's own values, read live, so the
	// ordering claim in EmitFootstepNoise's comment is asserted rather than
	// restated.
	const float Crouch = Player->GetGaitNoiseLoudness(false, true);
	const float Walk = Player->GetGaitNoiseLoudness(false, false);
	const float Sprint = Player->GetGaitNoiseLoudness(true, false);

	TestTrue(FString::Printf(
		TEXT("crouch < dying light < walk, so a failing bulb is louder than a careful step but ")
		TEXT("quieter than an ordinary one (%.4f < %.4f < %.4f)"),
		Crouch, DyingLoudness, Walk),
		Crouch < DyingLoudness && DyingLoudness < Walk);
	TestTrue(TEXT("the dying bulb is well below a landing and far below a sprint"),
		DyingLoudness < Player->GetLandingNoiseLoudness() && DyingLoudness < Sprint);
	AddInfo(FString::Printf(
		TEXT("noise ladder: crouch %.4f | walk %.4f | DYING LIGHT %.4f | land %.4f | sprint %.4f"),
		Crouch, Walk, DyingLoudness, Player->GetLandingNoiseLoudness(), Sprint));

	Player->Destroy();
	Grandpa->Destroy();
	return true;
}

// ===========================================================================
// THE BINDING TEST. Added 2026-10-01, and its existence is the point.
// ===========================================================================
//
// WHY THIS TEST EXISTS, IN ONE PARAGRAPH
//
// Peek had been fully built and fully tested since 26.09 — SetPeeking,
// OnPeekingChanged, PeekMaxDuration 2.5 s, the FOV offset, the camera move, the
// battery cost, the listen-interlock — and SIX tests drove it. **None of them
// could have noticed that no player could ever reach it**, because all six call
// SetPeeking(true) DIRECTLY, bypassing the input layer entirely. The verb was
// unreachable and the suite was green.
//
// That is the defect this test is for, and it is a defect about the TESTS rather
// than the gameplay: nothing in the module asserted that a binding EXISTS. A verb
// with no key is indistinguishable from a working verb to every other assertion
// in the file. So this test does not test peek. It tests the binding TABLE.
//
// WHY IT READS THE CDO AND NOT A SPAWNED PAWN
//
// The whole point is the input layer, and the input layer is built in the
// CONSTRUCTOR (InitializeInputBootstrap), so the class default object already
// holds the finished UInputAction set and the finished GNRuntimeIMC. Reading the
// CDO means the assertion needs no world, no spawn, and no PIE — so it cannot be
// one of the Tier-2 tests that silently does not run headless. It is Tier 1 by
// construction.
//
// The one thing this CANNOT see, stated so it is not over-read later: the
// BindAction half. SetupPlayerInputComponent only runs on a possessed pawn with a
// real UEnhancedInputComponent, so this asserts that every action is MAPPED TO A
// KEY and that the key is the intended one. It does not assert that each mapping
// is bound to a handler. Both halves are covered together by the PIE evidence —
// the mapping by this test, the handler by a night where Q visibly peeks.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNInputBindingsTest,
	"NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNInputBindingsTest::RunTest(const FString& Parameters)
{
	// The constructor built all of this. If it is missing, the failure is in
	// InitializeInputBootstrap, and every assertion below would be a lie.
	const AGNCharacter* CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the AGNCharacter class default object"), CDO))
	{
		return false;
	}

	const UInputMappingContext* IMC = CDO->DefaultMappingContext;
	if (!TestNotNull(TEXT("GNRuntimeIMC was built in the constructor"), IMC))
	{
		return false;
	}

	// ⛔ F3/F15, FIXED 2026-12-06 (w99 RV23). This table used to be the ONLY notion
	// of "every action": a hand-listed nine, checked one key each, with the loop
	// breaking at the first match. Two blindnesses followed:
	//   * a TENTH action added to GNCharacter.h was invisible — the final count
	//     compared table ROWS against 9, not the class's actions;
	//   * a SECOND KEY deleted from a multi-key action was invisible — Move has
	//     eight keys and Look one, and losing A/S/D/arrow keys left the table green.
	// The fix is the shape the settings legend already uses: enumerate the class's
	// UInputAction-typed UPROPERTYs reflectively, compare the set against the table
	// in BOTH directions, and list EVERY required key per action.
	struct FExpected
	{
		const UInputAction* Action;
		const TCHAR* ActionName;
		TArray<FName> RequiredKeys;
	};

	TArray<FExpected> Expected;
	auto AddRow = [&Expected](const UInputAction* Action, const TCHAR* ActionName,
		std::initializer_list<const TCHAR*> Keys)
	{
		FExpected Row;
		Row.Action = Action;
		Row.ActionName = ActionName;
		for (const TCHAR* Key : Keys)
		{
			Row.RequiredKeys.Add(FName(Key));
		}
		Expected.Add(MoveTemp(Row));
	};

	// Move is EIGHT keys (GNCharacter.cpp MapMoveKey x8); Look is ONE — Mouse2D is
	// the engine's paired axis and carries both deltas, and MouseX/MouseY were
	// removed on 2026-12-06 because a 1D mapping stores its delta in X and merging
	// them made every vertical look turn the player sideways. The rest are
	// single-key verbs. Compare FNames, never display strings: a display name is
	// localised, so asserting on it would make this test locale-dependent.
	AddRow(CDO->MoveAction, TEXT("GNIA_Move"),
		{ TEXT("W"), TEXT("S"), TEXT("A"), TEXT("D"),
		  TEXT("Up"), TEXT("Down"), TEXT("Left"), TEXT("Right") });
	AddRow(CDO->LookAction,       TEXT("GNIA_Look"),       { TEXT("Mouse2D") });
	AddRow(CDO->FlashlightAction, TEXT("GNIA_Flashlight"), { TEXT("F") });
	AddRow(CDO->ListenAction,     TEXT("GNIA_Listen"),     { TEXT("LeftControl") });
	AddRow(CDO->PeekAction,       TEXT("GNIA_Peek"),       { TEXT("Q") });
	AddRow(CDO->CrouchAction,     TEXT("GNIA_Crouch"),     { TEXT("C") });
	AddRow(CDO->SprintAction,     TEXT("GNIA_Sprint"),     { TEXT("LeftShift") });
	// The DEFEND verb (design_defend.md §2.1): E enters and leaves cover, and
	// Space becomes breath inside it. E was RESERVED for this row in README 3
	// long before the action existed; it is now bound, so the reservation is
	// discharged rather than pending.
	AddRow(CDO->HideAction,       TEXT("GNIA_Hide"),       { TEXT("E") });
	// The narrative verb: R reads the nearest in-range note (Narrative/GNNoteActor.h).
	// R is bound to nothing else, and GetInteractKey() plus the legend row are its
	// single owners — NightWithGrandpa.Narrative.Interaction.KeyIsFreeAndInTheLegend
	// asserts the same pairing from the other side.
	AddRow(CDO->InteractAction,   TEXT("GNIA_Interact"),   { TEXT("R") });
	AddRow(CDO->JumpAction,       TEXT("GNIA_Jump"),       { TEXT("SpaceBar") });
	AddRow(CDO->MenuAction,       TEXT("GNIA_Menu"),       { TEXT("Escape") });

	// THE CENSUS. Every UPROPERTY whose type is UInputAction (or a subclass).
	// FObjectPropertyBase::PropertyClass is UnrealType.h:2795 and
	// GetObjectPropertyValue_InContainer is :2911. TFieldIterator includes
	// superclass fields by default, so inherited properties are covered too.
	TSet<const UInputAction*> Declared;
	for (TFieldIterator<FObjectProperty> It(AGNCharacter::StaticClass()); It; ++It)
	{
		const FObjectProperty* const Property = *It;
		if (Property->PropertyClass == nullptr ||
			!Property->PropertyClass->IsChildOf(UInputAction::StaticClass()))
		{
			continue;
		}
		const UInputAction* const Value =
			Cast<UInputAction>(Property->GetObjectPropertyValue_InContainer(CDO));
		// Named first: *Temp->GetName() would dereference a temporary, which UE's
		// format-string checker rejects at compile time (same trap as the sibling
		// collision test documents).
		const FString ClassNameForLog = AGNCharacter::StaticClass()->GetName();
		const FString PropertyNameForLog = Property->GetName();
		TestNotNull(FString::Printf(TEXT("%s.%s is a non-null UInputAction"),
			*ClassNameForLog, *PropertyNameForLog), Value);
		if (Value != nullptr)
		{
			Declared.Add(Value);
		}
	}

	TSet<const UInputAction*> Tabulated;
	for (const FExpected& Row : Expected)
	{
		if (Row.Action != nullptr)
		{
			Tabulated.Add(Row.Action);
		}
	}

	// DIRECTION 1 — every declared action has a table row. This is the assertion a
	// twelfth verb breaks: its new UPROPERTY lands in Declared and matches no row.
	// (It has already caught one: HideAction arrived with the DEFEND lane and this
	// census is why the row above had to be added rather than remembered.
	// InteractAction (R) added its row in the same change as the action, which is
	// the shape this comment asks for.)
	for (const UInputAction* Action : Declared)
	{
		const FString ActionNameForLog =
			(Action != nullptr) ? Action->GetName() : FString(TEXT("<null>"));
		TestTrue(FString::Printf(
			TEXT("%s is in the binding table — a new UPROPERTY on AGNCharacter must get a row here, ")
			TEXT("or the verb can ship unbound with every test green"),
			*ActionNameForLog),
			Tabulated.Contains(Action));
	}

	// DIRECTION 2 — every table row names a declared action, so a row cannot survive
	// the action it describes.
	for (const FExpected& Row : Expected)
	{
		TestTrue(FString::Printf(TEXT("%s is a declared UPROPERTY on AGNCharacter"), Row.ActionName),
			Row.Action != nullptr && Declared.Contains(Row.Action));
	}

	// Cardinality, after both subset directions, means equal sets — and it is the
	// assertion that catches two verbs MERGED onto one row, which keeps every key
	// claimed and loses a verb between them.
	TestEqual(TEXT("no two table rows share one action"), Tabulated.Num(), Expected.Num());
	TestEqual(TEXT("the table has exactly one row per declared UInputAction"),
		Tabulated.Num(), Declared.Num());

	// THE PER-ACTION KEY SETS. Presence semantics, not first-match: every required
	// key must actually be mapped, so deleting MouseX-era Look keys or A from Move
	// is red.
	int32 UnmappedKeys = 0;
	const int32 TotalMapKeyEntries = IMC->GetMappings().Num();
	for (const FExpected& Row : Expected)
	{
		if (!TestNotNull(FString::Printf(TEXT("%s exists as a subobject"), Row.ActionName), Row.Action))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("%s carries its own name, so a swapped member is visible"), Row.ActionName),
			Row.Action->GetName(), FString(Row.ActionName));

		TSet<FName> ActualKeys;
		for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
		{
			if (Mapping.Action == Row.Action)
			{
				ActualKeys.Add(Mapping.Key.GetFName());
			}
		}

		for (const FName& Required : Row.RequiredKeys)
		{
			if (!ActualKeys.Contains(Required))
			{
				++UnmappedKeys;
				const FString RequiredName = Required.ToString();
				AddError(FString::Printf(
					TEXT("UNREACHABLE KEY: %s has no mapping for %s. A multi-key action loses one ")
					TEXT("direction silently when a single MapKey call is deleted, and the old ")
					TEXT("first-match loop could not see it."),
					Row.ActionName, *RequiredName));
			}
		}

		// Extra keys are REPORTED, not failed: an intentional second binding is a
		// design choice, while a missing one is a dead input. The counts are printed
		// so a surprise is visible in the log.
		if (ActualKeys.Num() != Row.RequiredKeys.Num())
		{
			AddInfo(FString::Printf(
				TEXT("%s: %d mapped key(s), %d required — extras are allowed, missing ones are not"),
				Row.ActionName, ActualKeys.Num(), Row.RequiredKeys.Num()));
		}
	}

	TestEqual(TEXT("every required key of every declared action is mapped"),
		UnmappedKeys, 0);

	// The specific claim that caused this file to gain a test at all.
	const bool bPeekIsQ = IMC->GetMappings().ContainsByPredicate(
		[CDO](const FEnhancedActionKeyMapping& M)
		{
			return M.Action == CDO->PeekAction && M.Key.GetFName() == EKeys::Q.GetFName();
		});
	TestTrue(TEXT("peek is bound to Q, the key that collides with no other verb "
		"(E is Hide's key, bound above - the README 3 reservation is discharged, not "
		"pending)"), bPeekIsQ);

	// ⛔ F15, FIXED 2026-12-06 (w99 RV23): the diagnostics used to say "%d MapKey
	// entries" while counting at most ONE key per action (the old loop broke on the
	// first match), and the comment claimed "eleven keys before peek, twelve after".
	// Both under-reported by about half. This counts the context's real mappings.
	AddInfo(FString::Printf(
		TEXT("input table: %d row(s) tabulated, %d MapKey entries in the IMC, %d declared ")
		TEXT("UInputActions, %d missing required key(s)"),
		Tabulated.Num(), TotalMapKeyEntries, Declared.Num(), UnmappedKeys));

	// The count is asserted against the CENSUS, not against a table literal: a
	// twelfth action already fails DIRECTION 1 by name; this line keeps the number
	// visible. Eleven since the narrative lane added InteractAction (R); the tenth
	// was the DEFEND lane's HideAction (E).
	TestEqual(TEXT("the character declares exactly eleven input actions"),
		Declared.Num(), 11);

	return true;
}

// ===========================================================================
// MOVEMENT: the 2026-11-01 playtest report, both halves.
//
// The report was "pressing any of W/A/S/D always walks backwards, and the
// direction does not follow the camera". That is TWO defects wearing one symptom,
// and neither is visible from the other:
//
//   1. THE MAPPING. A key mapped to an Axis2D action with no modifiers emits
//      (1, 0) - a key is a button, not an axis. All eight movement keys were
//      mapped bare, so W, A, S, D and the four arrows were literally the same
//      input. Nothing in HandleMove could tell them apart afterwards.
//   2. THE HANDLER. It applied that value along the WORLD axes (+X forward), so
//      even a correct axis would never follow the view. At the park's authored
//      PlayerStart_0 the camera faces roughly -X, which is why the symptom read
//      as "backwards" rather than "sideways".
//
// This test asserts BOTH, and it runs the modifier chain the engine runs rather
// than checking that modifier objects exist: a chain of the wrong modifiers would
// pass a presence check and still move the player the wrong way.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMovementFollowsCameraTest,
	"NightWithGrandpa.GNFearTools.Input.MovementFollowsTheCamera",
	GNFearToolsTestPrivate::GNFearToolsTestFlags)

bool FGNMovementFollowsCameraTest::RunTest(const FString& Parameters)
{
	const AGNCharacter* CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the AGNCharacter class default object"), CDO))
	{
		return false;
	}

	const UInputMappingContext* IMC = CDO->DefaultMappingContext;
	if (!TestNotNull(TEXT("GNRuntimeIMC was built in the constructor"), IMC))
	{
		return false;
	}

	// The raw value the engine produces for a digital key on an Axis2D action.
	const FVector2D Raw(1.0f, 0.0f);

	struct FKeyExpectation
	{
		FKey Key;
		const TCHAR* Name;
		FVector2D Expected;
	};

	// Axis.X = strafe, Axis.Y = forward. This table IS the contract.
	const FKeyExpectation Expectations[] =
	{
		{ EKeys::W,     TEXT("W"),     FVector2D( 0.0f,  1.0f) },
		{ EKeys::S,     TEXT("S"),     FVector2D( 0.0f, -1.0f) },
		{ EKeys::A,     TEXT("A"),     FVector2D(-1.0f,  0.0f) },
		{ EKeys::D,     TEXT("D"),     FVector2D( 1.0f,  0.0f) },
		{ EKeys::Up,    TEXT("Up"),    FVector2D( 0.0f,  1.0f) },
		{ EKeys::Down,  TEXT("Down"),  FVector2D( 0.0f, -1.0f) },
		{ EKeys::Left,  TEXT("Left"),  FVector2D(-1.0f,  0.0f) },
		{ EKeys::Right, TEXT("Right"), FVector2D( 1.0f,  0.0f) },
	};

	int32 Checked = 0;
	for (const FKeyExpectation& E : Expectations)
	{
		const FEnhancedActionKeyMapping* Found = IMC->GetMappings().FindByPredicate(
			[CDO, &E](const FEnhancedActionKeyMapping& M)
			{
				return M.Action == CDO->MoveAction && M.Key.GetFName() == E.Key.GetFName();
			});

		if (!TestNotNull(FString::Printf(TEXT("%s is mapped to the move action"), E.Name), Found))
		{
			continue;
		}

		// Run the chain in order, exactly as UEnhancedPlayerInput would.
		FInputActionValue Value(Raw);
		for (const TObjectPtr<UInputModifier>& Modifier : Found->Modifiers)
		{
			if (Modifier)
			{
				// nullptr PlayerInput: Swizzle and Negate are pure value
				// transforms and read no player state (InputModifiers.h).
				Value = Modifier->ModifyRaw(nullptr, Value, 0.0f);
			}
		}

		const FVector2D Actual = Value.Get<FVector2D>();
		TestTrue(FString::Printf(
			TEXT("%s produces (%.1f, %.1f), got (%.2f, %.2f) - a key with no modifier "
			     "on an Axis2D action emits (1, 0), which is why every movement key "
			     "used to mean the same direction"),
			E.Name, E.Expected.X, E.Expected.Y, Actual.X, Actual.Y),
			Actual.Equals(E.Expected, KINDA_SMALL_NUMBER));
		++Checked;
	}

	TestEqual(TEXT("all eight movement keys were checked"), Checked, 8);

	// --- half 2: the handler's arithmetic, as the pure function it now is ------
	struct FYawExpectation
	{
		float Yaw;
		FVector2D Axis;
		const TCHAR* What;
		FVector Expected;
	};

	const FYawExpectation YawCases[] =
	{
		{   0.0f, FVector2D(0.0f,  1.0f), TEXT("W at yaw 0 walks along +X"),                  FVector( 1.0f,  0.0f, 0.0f) },
		{  90.0f, FVector2D(0.0f,  1.0f), TEXT("W at yaw 90 walks along +Y, i.e. it turned"), FVector( 0.0f,  1.0f, 0.0f) },
		{ 180.0f, FVector2D(0.0f,  1.0f), TEXT("W at yaw 180 walks along -X"),                FVector(-1.0f,  0.0f, 0.0f) },
		{   0.0f, FVector2D(0.0f, -1.0f), TEXT("S at yaw 0 walks along -X"),                   FVector(-1.0f,  0.0f, 0.0f) },
		{   0.0f, FVector2D( 1.0f, 0.0f), TEXT("D at yaw 0 walks along +Y (right of +X)"),     FVector( 0.0f,  1.0f, 0.0f) },
		{   0.0f, FVector2D(-1.0f, 0.0f), TEXT("A at yaw 0 walks along -Y"),                   FVector( 0.0f, -1.0f, 0.0f) },
	};

	for (const FYawExpectation& C : YawCases)
	{
		const FVector Actual = AGNCharacter::ComputeCameraRelativeMove(C.Axis, C.Yaw);
		TestTrue(FString::Printf(TEXT("%s (got %s)"), C.What, *Actual.ToCompactString()),
			Actual.Equals(C.Expected, KINDA_SMALL_NUMBER));
	}

	// A diagonal must not be faster than a straight line.
	const FVector Diagonal = AGNCharacter::ComputeCameraRelativeMove(FVector2D(1.0f, 1.0f), 0.0f);
	TestTrue(TEXT("W+D is a unit vector, so a diagonal walk is not 1.41x faster"),
		FMath::IsNearlyEqual(Diagonal.Size(), 1.0f, KINDA_SMALL_NUMBER));

	// Looking up must not lift the walk off the floor.
	const FVector Forward = AGNCharacter::ComputeCameraRelativeMove(FVector2D(0.0f, 1.0f), 37.0f);
	TestTrue(TEXT("the direction stays horizontal at a non-zero yaw"),
		FMath::IsNearlyZero(Forward.Z, KINDA_SMALL_NUMBER));

	// --- half 2, the call site: does HandleMove actually READ the control yaw? -
	//
	// Every assertion above would still pass if HandleMove had been reverted to
	// the world axes, because they call the helper directly and a reverted
	// handler simply leaves the helper unused. So this drives the real handler on
	// a possessed pawn and reads back the vector the movement component would
	// consume. On the reverted code W at yaw 90 measured (1.00, 0.00) - the
	// playtest symptom, in the suite.
	using namespace GNFearToolsTestPrivate;

	FScopedTestWorld World(TEXT("movement call site"));
	// ⛔ F16, FIXED 2026-12-06 (w99 RV23): use the fixture's own predicate, like the
	// other five world tests do. The old `World.World == nullptr` duplicated a
	// narrower check with a different message, so the day IsUsable() grows a second
	// condition this test would silently diverge from the rest of the file.
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* Pawn = SpawnPlayer(World);
	if (!TestNotNull(TEXT("a spawned AGNCharacter"), Pawn))
	{
		return false;
	}

	// A real controller, because APawn::GetControlRotation() returns
	// FRotator::ZeroRotator when the pawn is unpossessed (Pawn.cpp:610-613) - a
	// yaw-90 case with no controller would assert nothing at all.
	APlayerController* PC = World.World->SpawnActor<APlayerController>(
		FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("a spawned APlayerController"), PC))
	{
		return false;
	}

	PC->Possess(Pawn);
	// TestTrue, not TestEqual(bool, true): 5.9 has no bool TestEqual overload, so the
	// old form relied on an implicit bool->int32 conversion and read as a mixed-type
	// equality (RV23-F16).
	TestTrue(TEXT("the pawn is possessed, so GetControlRotation reads the controller's yaw"),
		Pawn->GetController() == PC);

	struct FCallSiteCase
	{
		float Yaw;
		FVector2D Axis;
		FVector Expected;
		const TCHAR* What;
	};

	const FCallSiteCase CallSite[] =
	{
		{   0.0f, FVector2D(0.0f, 1.0f), FVector( 1.0f,  0.0f, 0.0f), TEXT("W with the camera at yaw 0 pushes along +X") },
		{  90.0f, FVector2D(0.0f, 1.0f), FVector( 0.0f,  1.0f, 0.0f), TEXT("W with the camera at yaw 90 pushes along +Y") },
		{ 180.0f, FVector2D(0.0f, 1.0f), FVector(-1.0f,  0.0f, 0.0f), TEXT("W with the camera at yaw 180 pushes along -X") },
		{   0.0f, FVector2D(1.0f, 0.0f), FVector( 0.0f,  1.0f, 0.0f), TEXT("D at yaw 0 pushes along +Y, i.e. to the right") },
		{   0.0f, FVector2D(0.0f, -1.0f), FVector(-1.0f, 0.0f, 0.0f), TEXT("S at yaw 0 pushes along -X, i.e. backwards") },
	};

	for (const FCallSiteCase& C : CallSite)
	{
		PC->SetControlRotation(FRotator(0.0f, C.Yaw, 0.0f));

		// Drop anything a previous iteration left in the accumulator; the vector
		// is consumed by the movement component's tick, and a test world does not
		// tick between these calls.
		Pawn->ConsumeMovementInputVector();
		FGNCharacterTestAccessor::HandleMove(*Pawn, C.Axis);

		const FVector Pending = Pawn->GetPendingMovementInputVector();
		TestTrue(FString::Printf(TEXT("%s (got %s)"), C.What, *Pending.ToCompactString()),
			Pending.Equals(C.Expected, 0.01f));
	}

	return true;
}

// ===========================================================================
// WHAT IS *NOT* COVERED HERE, AND WHY. Filed so it is not mistaken for a pass.
// ===========================================================================
//
//   * "The stamina pool drops WHILE listening, in a real frame." The pool is
//     advanced by UpdateSprint, which only the protected Tick calls, and
//     UWorld::Tick on a hand-built world is unverified here (an ensure there takes
//     down the run rather than skipping one assertion). Test 11 asserts the
//     CONFIGURED rate and its derivation; the applied spend is a PIE check.
//   * "The camera reaches 74 deg and leans 40 cm." FirstPersonCamera->FieldOfView
//     and SetRelativeLocation are only written by UpdateCameraForAbilities, i.e.
//     by Tick. UNVERIFIED: needs a live PIE pawn and a screenshot.
//   * "The band crossing fires OnBatteryBandChanged and the logs appear." The
//     hooks are BlueprintImplementableEvent, so a headless spawn has no Blueprint
//     to implement them; what is assertable is the resulting BAND, which tests 6,
//     8 and 9 do. The log lines themselves are the PIE evidence.
//   * "A dying flashlight actually makes Grandpa stalk." Needs a running
//     UAIPerceptionSystem, i.e. a game. Test 12 asserts the loudness falls in the
//     right band of the live thresholds, which is the half that is a decision
//     rather than an engine behaviour.
//   * The AudioDirector's reaction to any of the new events. No [GNLog] line in
//     GNAudioDirector.cpp reads a battery or an ability state today, so wiring the
//     audio lane to these is an open task, not something this file could assert.

#endif // WITH_DEV_AUTOMATION_TESTS
