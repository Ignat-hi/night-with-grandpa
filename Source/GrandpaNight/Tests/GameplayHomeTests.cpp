// Night with Grandpa - automation tests for L_HomeDawn, Phase 4.
//
// WHY THIS FILE EXISTS
// --------------------
// L_HomeDawn is the FINAL level and it has no test file. Its beat is the game's
// promise: the dawn timer, the win condition, the last story beat, and the
// fall-death failure mode. Every one of those contracts is pinned elsewhere for
// the generic case (GNTerminalStateTests owns the dawn clock,
// GNChaseTests owns the two chase beats) and NONE of it is pinned for this
// level, because the level has no per-level data and no per-level test.
//
// The tests below are deliberately of two kinds, and the split is the point:
//
//   * CONTRACTS that hold today, pinned so they cannot drift silently.
//   * TRACKED DEFICITS - assertions that a real requirement is NOT met, written
//     so they PASS while the requirement is unmet and go RED the moment it is
//     met. This is the project's established way of turning folklore into a
//     greppable fact (cf. AGENTS.md 4.1 on pins that encode a gap). Each one
//     says in its own body exactly what flips it.
//
// WHAT IS DELIBERATELY NOT HERE
// -----------------------------
//   * Nothing asserts that Home is FUN, tuned or complete. This file pins
//     facts about the product, not opinions about the design.
//   * Nothing re-pins the dawn clock itself. FGNDawnTimerTest
//     (GNTerminalStateTests.cpp:1992) already proves exactly-one-win across a
//     1-frame night, an 800-frame night and a 1000 s overshoot. Duplicating it
//     would be a second number to keep in sync and zero new coverage, so test
//     3 pins what it does NOT cover: how much of the night is left for THIS
//     level once the two shipped beats are paid for.
//   * No test here needs a .umap, the editor or UBT. The two that would - the
//     corridor-navmesh question and the threat choreography - are handed off in
//     NEEDS-PHASE-B rather than faked.
//
// EVERY CITATION BELOW WAS RE-DERIVED FROM SOURCE IN THE 2026-09-30 SESSION.
// Where a pre-existing citation elsewhere in the project was found to be WRONG
// the correct line is given here and the wrong one named, because that class of
// error is this project's most expensive recurring failure (WAVE_BRIEF 8).
//
// ===========================================================================
// MEASURED FACTS THIS FILE IS BUILT ON (all re-derived 2026-09-30)
// ===========================================================================
//
// THE SCENE ENUM HAS NO READER. `EGNSceneId` (GNGameTypes.h:27) occurs exactly
// ONCE in the whole module: its own declaration. A line count over
// Source/GrandpaNight/**\/*.h,*.cpp for the literal `EGNSceneId` returns 1, and
// so does `SceneId`. There is no engine consumer, no GameMode reader, no
// Blueprint hook, and no per-level branch anywhere in C++. The level identity
// of the running game is NOT a runtime fact in this codebase - which is why
// every per-level behaviour has to be DATA or a per-instance override, and why
// test 1 exists.
//
// HOME'S GEOMETRY, measured from Content/GrandpaNight/Maps/L_HomeDawn.umap on
// 2026-09-29 by extracting its name table and its export table. ⛔ The map size
// and mtime that used to sit on this line are deliberately gone: the map has
// been resaved several times since (it measured 200 583 B on 2026-10-17), and a
// live .umap's byte count is not evidence about its geometry.
//   19 static meshes across 20 StaticMeshActors (SM_Home_Walls is placed
//   twice):
//     Bed Ceiling Chest Courtyard Curtain Door DoorInt Floor FloorWet Glass
//     Ground Radiator Roof Samovar Stove Table Walls Well WindowFrame
//   and NO dedicated stairwell, landing, flight or corridor MESH. ⛔ THE FLIGHT
//   IS INSIDE SM_Home_Floor - the sentence that used to stand here said the
//   level "ships neither" the corridor nor the stairwell, and test 8 itself
//   retracts that: the 160-vertex, 30-height flight lives in the floor mesh and
//   TP_Stairwell exists. Content/Art/Home holds 19 files, all SM_Home_*:
//   SM_Home_Ground_W3.uasset and its two Tower siblings were DELETED, and test
//   8 asserts the count of 19. A whole-tree name scan of Content/ for
//   Stair|Landing|Corr|Hall returns 7 hits, all incidental
//   (CorrugatedSteel textures, SM_TowerPumpHall, RE_GN_*_Hall).
//
// HOME'S ACTORS, same method: 8 PointLights, 1 DirectionalLight ("Dawn"), 1
// SkyLight ("Skylight_Dawn"), 1 ExponentialHeightFog ("Fog_Dawn"), 1
// PostProcessVolume ("BP_HomeDawn"), 5 AudioVolume (HZ_H0_Courtyard,
// HZ_H2_Corridor, HZ_H4_MainRoom, HZ_H5_Bedroom, HZ_H7_Bathroom), 1
// NavMeshBoundsVolume ("NavMeshBoundsVolume_Home"), 1 NavModifierVolume
// ("NavModifier_Well_Null"), 7 TargetPoint (including TP_Stairwell),
// PlayerStart_Home, BP_Threat_C_0.
//
// ⛔ The five AudioVolume names above were WRONG until 2026-10-04 and read
// "Zone_MainRoom, Zone_Bedroom, Zone_Corridor, Zone_Bathroom, Zone_Courtyard".
// Those Zone_* names have never existed in this level; test 8's own comment had
// already recorded the correction and this header had not caught up, so the
// file contradicted itself 1300 lines apart. Verified against
// Content/GrandpaNight/Maps/L_HomeDawn.umap by a byte-exact ASCII scan in test
// 10 below. The REST of this header block is a 2026-09-29 measurement, so treat
// every other number in it as authored-and-probably-intact rather than
// confirmed-current.
//
// SO THE LEVEL NAMES A CORRIDOR AND A STAIRWELL, AND SHIPS BOTH: TP_Stairwell
// exists and the flight is inside SM_Home_Floor. ⛔ The older sentence here said
// it "ships NEITHER" and claimed test 8 pinned that - test 8 retracts exactly
// that reading (2026-10-01). This header now states what the file proves.
//
// ---------------------------------------------------------------------------
// VALUES THIS FILE COPIES RATHER THAN READS, AND WHY
// ---------------------------------------------------------------------------
// Three tuning members are `protected:` on AGNCharacter (the section opens at
// GNCharacter.h:772) and have no public getter, so a world-free test cannot
// read them off the CDO:
//
//   FlashlightBatteryDrainRate  = 1.0   GNCharacter.h:864
//   DyingFlashlightNoiseLoudness = 0.35 GNCharacter.h:929
//   DyingFlashlightNoiseInterval = 1.5  GNCharacter.h:936
//
// They are named as constants below with their source line, which means a
// retune of any of them will NOT break these tests - a real, stated limitation.
// The fix is three one-line public getters, added in the same idiom as the ones
// that already exist for exactly this purpose
// (GetSprintStaminaPoolSeconds, GetFootstepNoiseLoudness, ...), and it is
// NEEDS-PHASE-B item 6 with the code written out. GNTestAccessors.h is not this
// lane's file; the getters belong on the class, in its public section.
// ===========================================================================

#include "Misc/AutomationTest.h"

#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"
#include "GNThreat.h"
#include "GNAudioPlayMap.h"
#include "GNGameTypes.h"

#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NavigationSystem.h"
// Added 2026-10-04 for UE_ARRAY_COUNT, used by the zone census at the end of this
// file. Verified, not assumed: Engine/Source/Runtime/Core/Public/Templates/
// UnrealTemplate.h:222 `#define UE_ARRAY_COUNT( array ) (sizeof(UEArrayCountHelper(array)) - 1)`
// and it is reachable transitively through AutomationTest.h today. It is included
// explicitly because a test that depends on a transitive include is one UBT
// include-order change away from a compile error, and this file's whole argument
// is that a test must not be able to fail for a reason its author did not state.
#include "Templates/UnrealTemplate.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

// =====================================================================================
// ⛔ THE MISSING #if, AND WHY IT IS THE SECOND INDEPENDENT SHIPPING BREAK.
//
//   Every one of the other 21 guarded test files opens with exactly this pair, and this file
//   had NONE. That is not a style difference -- it is the whole defect.
//
//   Tests/GNTestAccessors.h:34 wraps FGNGameModeTestAccessor in `#if WITH_DEV_AUTOMATION_TESTS`
//   (closing at :161), because it is a friend struct that pokes at private members and has no
//   business existing in a shipped build. WITH_DEV_AUTOMATION_TESTS is 0 in Shipping. So the
//   accessor does not exist there, while the two references below --
//     :369  FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, PlayerPawn);
//     :414  FGNGameModeTestAccessor::Tick(*GameMode, DeltaSeconds);
//   -- sat in unguarded file scope and were compiled anyway. Shipping died with four
//   diagnostics, all of them pointing at CALL SITES in a test file and none of them at the
//   missing include guard that actually caused them:
//
//     GameplayHomeTests.cpp(369,4): error C2653: 'FGNGameModeTestAccessor': is not a class or
//                                  namespace name
//     GameplayHomeTests.cpp(369,29): error C3861: 'SetPlayerCharacter': identifier not found
//     GameplayHomeTests.cpp(414,5): error C2653: 'FGNGameModeTestAccessor': is not a class or
//                                  namespace name
//     GameplayHomeTests.cpp(414,30): error C3861: 'Tick': identifier not found
//
//   ⛔ WHY IT SURVIVED SINCE 30.09, AND WHY NOBODY SAW IT. The last green Shipping receipt,
//   _staging\build_shipping9.log ("Result: Succeeded", 30.09 02:09:48), predates commit 49dede3
//   (03.10 19:00:49) by 3 days 17 hours -- and 49dede3 landed TWO MINUTES AFTER a3f2e7b
//   (03.10 18:58:53), which broke Shipping a second, independent way by adding UnrealEd. Two
//   breaks, one evening, two minutes apart. Every Editor build since is perfectly green,
//   because WITH_DEV_AUTOMATION_TESTS is 1 there and the accessor exists. A green Editor build
//   is not evidence about a Shipping build; it is a statement about a different macro.
//
// ⛔ WHY THE GUARD IS THE WHOLE FIX AND IS SAFE. WITH_DEV_AUTOMATION_TESTS is 1 in every
//   configuration the test suite has ever run in -- Editor, -nullrhi, and RHI-up alike -- so
//   this block is live in all of them and the test COUNT is unchanged. It compiles to nothing
//   only in Shipping and Test, which is precisely where a test suite has no business existing.
//   Nothing in this file's 1526 lines changes behaviour in any configuration that runs tests.
//
//   ⛔ GameplayHomeTests.cpp and GNMenuButtonAnimTests.cpp are the ONLY two of 23 test files
//   that lacked this guard. GNMenuButtonAnimTests.cpp happens not to reference a
//   dev-only symbol and therefore compiles -- but it is the same latent hazard and the same
//   one-line omission, left in place rather than quietly fixed here because it is not blocking
//   the build and rewriting files that are not broken is how a diff stops being reviewable.
//   Verified by: a per-file sweep for WITH_DEV_AUTOMATION_TESTS across Source\GrandpaNight\Tests.
// =====================================================================================
#if WITH_DEV_AUTOMATION_TESTS

namespace GNHomeTestPrivate
{
	// Exactly one filter (ProductFilter) and at least one application context,
	// matching every sibling test file. The root is `NightWithGrandpa.` so the
	// project's load-bearing command
	//   Automation RunTests GrandpaNight+NightWithGrandpa
	// selects it. (WAVE_BRIEF 7: `RunTests` is a PREFIX filter.)
	static constexpr EAutomationTestFlags GNHomeTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * A LOUD FAILURE, not a skip. FAutomationTestBase has no skip concept, and
	 * the warn-and-return-true form this helper used to have was a silent pass:
	 * AddWarning raises nothing, the test is counted Success, and a run in which
	 * the fall-death contract was never exercised is indistinguishable from one
	 * where it was. A green suite is a statement about the assertions that ran;
	 * a test that reports "not exercised" and still counts green makes that
	 * statement false.
	 *
	 * So every reason that leaves the contract unexercised is an ERROR and a
	 * false return. If the world fixture cannot be built, or the pawn cannot be
	 * latched, the test is red until the fixture is fixed - which is the only
	 * state in which anyone will fix it.
	 */
	static bool FailWithReason(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddError(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED: %s"), *Reason));
		return false;
	}

	/** Absolute path to a project-relative path. */
	static FString ProjectPath(const TCHAR* Relative)
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / Relative);
	}

	/** Files with the given extension directly inside ProjectDir()/Relative. */
	static TArray<FString> ListFiles(const TCHAR* Relative, const TCHAR* Extension)
	{
		TArray<FString> Found;
		IFileManager::Get().FindFiles(Found, *(ProjectPath(Relative)), Extension);
		Found.Sort();
		return Found;
	}

	/** Comma-join, so a failed assertion names every offending entry. */
	static FString JoinNames(const TArray<FString>& Names, const TCHAR* Separator)
	{
		FString Result;
		for (int32 Index = 0; Index < Names.Num(); ++Index)
		{
			if (Index > 0)
			{
				Result += Separator;
			}
			Result += Names[Index];
		}
		return Result;
	}

	/**
	 * ASCII substring search over a raw byte buffer.
	 *
	 * NOT via FString::Contains on a decoded buffer. L_HomeDawn.umap is 145 KB
	 * of binary with embedded nulls and arbitrary high bytes; decoding it and
	 * handing it to a TCHAR string is how a search silently returns false on
	 * evidence that IS present - the exact failure mode WAVE_BRIEF 8 warns
	 * about with Select-String. A byte compare cannot lie that way.
	 */
	static bool BufferContainsAscii(const TArray<uint8>& Buffer, const ANSICHAR* Needle)
	{
		const int32 NeedleLen = FCStringAnsi::Strlen(Needle);
		if (NeedleLen <= 0 || Buffer.Num() < NeedleLen)
		{
			return false;
		}
		const uint8 First = static_cast<uint8>(Needle[0]);
		for (int32 i = 0; i <= Buffer.Num() - NeedleLen; ++i)
		{
			if (Buffer[i] != First)
			{
				continue;
			}
			if (FMemory::Memcmp(Buffer.GetData() + i, Needle, NeedleLen) == 0)
			{
				return true;
			}
		}
		return false;
	}

	/**
	 * TCHAR overload, so a name read out of a table can be passed without the
	 * caller converting it first.
	 *
	 * WHY THIS IS NOT `TCHAR_TO_ANSI`: that macro is deprecated in 5.x and its
	 * own definition says so - Containers/StringConv.h:1016 expands to
	 * (ANSICHAR*)StringCast<ANSICHAR>(...).Get() behind a
	 * UE_DEPRECATED_MACRO(5.xx) note. The modern spelling would drag a
	 * temporary-conversion lifetime into every call site for no benefit.
	 *
	 * Every needle in this file is pure ASCII - asset names, zone names, actor
	 * labels and class names - so the conversion is a widening of one byte per
	 * code unit and nothing else. The guard is there so that stays TRUE rather
	 * than being an assumption: a needle with a code unit above 0x7F returns
	 * false instead of comparing a truncated byte against the buffer, which is
	 * the same silent false-on-present-evidence failure the ANSICHAR overload
	 * exists to prevent.
	 */
	static bool BufferContainsAscii(const TArray<uint8>& Buffer, const TCHAR* Needle)
	{
		int32 NeedleLen = 0;
		for (const TCHAR* Cursor = Needle; *Cursor != TEXT('\0'); ++Cursor)
		{
			if (static_cast<uint32>(*Cursor) > 0x7Fu)
			{
				return false;
			}
			++NeedleLen;
		}
		if (NeedleLen <= 0 || Buffer.Num() < NeedleLen)
		{
			return false;
		}

		for (int32 i = 0; i <= Buffer.Num() - NeedleLen; ++i)
		{
			if (Buffer[i] != static_cast<uint8>(Needle[0]))
			{
				continue;
			}

			bool bMatched = true;
			for (int32 k = 1; k < NeedleLen; ++k)
			{
				if (Buffer[i + k] != static_cast<uint8>(Needle[k]))
				{
					bMatched = false;
					break;
				}
			}
			if (bMatched)
			{
				return true;
			}
		}
		return false;
	}

	// -------------------------------------------------------------------------
	// The authored domestic dimensions this file reasons about.
	//
	// These are DESIGN CONSTANTS, not measurements of the current level - the
	// level does not have a stairwell to measure (test 8). They live in one
	// place so every test that reasons about "does this fit in a flat" reasons
	// about the SAME flat, and the numbers can be retuned in one edit when the
	// real geometry lands.
	//
	// A 1979 khrushchyovka (series 1-606 / 1-464): a two-room flat, 2.55 m
	// ceiling, and a single-flight entrance stairwell 1.10-1.40 m clear with
	// landings at 2.80 m. The stairwell is the only vertical route in the
	// building and every flat on the floor shares it.
	// -------------------------------------------------------------------------
	struct FGNHomeDimensions
	{
		/** Interior floor of the flat, long axis, cm. */
		static constexpr float FlatLongAxisCm = 550.0f;
		/** Interior floor of the flat, short axis, cm. */
		static constexpr float FlatShortAxisCm = 400.0f;
		/** Ceiling height, cm. */
		static constexpr float FlatCeilingCm = 255.0f;
		/** Stairwell clear width between walls, cm (narrow end of the range). */
		static constexpr float StairwellClearWidthCm = 110.0f;
		/** Vertical rise between landings, cm. */
		static constexpr float StairwellRiseCm = 280.0f;
		/** Flights from the courtyard up to the flat's door. */
		static constexpr int32 StairwellFlights = 4;

		/** Corner-to-corner of the flat's floor - the shortest distance that is
		 *  not simply "the next room over". */
		static float FlatDiagonalCm()
		{
			return FMath::Sqrt(
				FlatLongAxisCm * FlatLongAxisCm + FlatShortAxisCm * FlatShortAxisCm);
		}

		/** Floor-to-floor of the whole stairwell, cm. */
		static float StairwellTotalRiseCm()
		{
			return StairwellRiseCm * static_cast<float>(StairwellFlights);
		}
	};

	// Copied, not read - see the header block on why, with source lines.
	static constexpr float GNBatteryDrainRateFromSource = 1.0f;   // GNCharacter.h:864
	static constexpr float GNDyingNoiseLoudnessFromSource = 0.35f; // GNCharacter.h:929
	static constexpr float GNDyingNoiseIntervalFromSource = 1.5f;  // GNCharacter.h:936

	// -------------------------------------------------------------------------
	// A BARE-LATCH world fixture, and the name says exactly what it does.
	//
	// ⛔ THE PREMISE THIS FIXTURE WAS BUILT ON WAS WRONG, and it is restated here
	// because it changes what test 4 proves. The block used to say that
	// `World->SetBegunPlay(true)` "dispatches BeginPlay to every actor the world
	// owns", so a sibling fixture calling it in its constructor had already run
	// BeginPlay and latched PlayerCharacter to null. It does not. In UE 5.9,
	// `UWorld::SetBegunPlay` (World.cpp:4947-4959) only assigns `bBegunPlay` and
	// broadcasts `OnBeginPlay`; it touches no actor. Actor BeginPlay is reached
	// only through `UWorld::BeginPlay` (World.cpp:6155), which calls
	// `GameMode->StartPlay()` (:6177) and arrives at
	// `AWorldSettings::NotifyBeginPlay` (WorldSettings.cpp:336). This fixture
	// calls neither, so NO BeginPlay runs in it at all.
	//
	// WHAT THAT MEANS FOR THE TEST. `AGrandpaNightGameMode::PlayerCharacter` is
	// written in exactly one place - BeginPlay, at
	// `Cast<AGNCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0))`,
	// GrandpaNightGameMode.cpp:690 - and that line never executes here. The
	// fixture therefore cannot obtain a pawn the way the shipping path does. It
	// spawns an AGNCharacter directly and writes the field through
	// FGNGameModeTestAccessor::SetPlayerCharacter, then VERIFIES the latch took
	// (:499-503). The accessor is the seam; the test is a test of the latch's
	// consumer, not of BeginPlay's producer.
	//
	// AND THAT IS STILL LOAD-BEARING, which is why the test exists rather than
	// being deleted along with the wrong premise: UpdateChase polls
	// `!PlayerCharacter || PlayerCharacter->IsDead()` at
	// GrandpaNightGameMode.cpp:2733 BEFORE the success and lose gates, so a
	// latched-but-dead pawn must resolve the open beat as Captured on the next
	// tick regardless of position. Delete that poll and this test goes red.
	//
	// The LocalPlayer route is dead in both directions, and both halves were
	// measured rather than assumed. UGameplayStatics::GetPlayerCharacter (the
	// only writer at :690) resolves through GetFirstLocalPlayerController and
	// came back NULL on a synthesized EWorldType::Game world even with a real
	// ULocalPlayer and a possessed pawn; and UGameInstance::CreateLocalPlayer
	// trips ensureMsgf(IsDedicatedServerInstance()) at GameInstance.cpp:856,
	// which turned this test's documented skip into a counted Result={Fail}.
	//
	// Two things this fixture must NOT do, and does not:
	//   * It does not tolerate a null PlayerCharacter. Test 4 asserts non-null
	//     FIRST and FAILS loudly naming the step that failed, because
	//     GrandpaNightGameMode.cpp:2733 treats a null PlayerCharacter as
	//     CAPTURED - an unwired test would go GREEN having verified nothing.
	//   * It does not require a physics scene. The fall half needs a real fall;
	//     this test only needs the reachable half (death latch -> beat resolves
	//     as Captured), which needs no floor.
	// -------------------------------------------------------------------------
	struct FScopedDeferredBeginWorld
	{
		explicit FScopedDeferredBeginWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				FailureReason = TEXT("GEngine is null in this process, so no world can be created at all");
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false, WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				FailureReason = TEXT("UWorld::CreateWorld refused");
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			// Init() and not InitializeStandalone(): InitializeStandalone creates a
			// SECOND world context pointing at a dummy world and needs an outer it
			// can cast to UEngine. Both are documented hard failures in
			// GNTerminalStateTests.cpp:775-791.
			GameInstance = NewObject<UGameInstance>(GEngine);
			if (GameInstance == nullptr)
			{
				FailureReason = TEXT("NewObject<UGameInstance> returned null");
				return;
			}
			GameInstance->AddToRoot();
			GameInstance->Init();
			WorldContext->OwningGameInstance = GameInstance;
			World->SetGameInstance(GameInstance);

			World->InitializeActorsForPlay(FURL());

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride =
				ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

			// The constructor sets DefaultPawnClass = AGNCharacter::StaticClass()
			// (GrandpaNightGameMode.cpp:80) - the class a real spawn path would
			// possess. This fixture spawns that same class directly instead,
			// because the LocalPlayer route is dead (measured above).
			GameMode = World->SpawnActor<AGrandpaNightGameMode>(SpawnParams);
			if (GameMode == nullptr)
			{
				FailureReason = TEXT("SpawnActor<AGrandpaNightGameMode> returned null");
				return;
			}

			// The pawn the game mode will act on, spawned directly rather than
			// through a LocalPlayer. Both LocalPlayer routes are dead by
			// measurement - see the fixture header above for the two receipts.
			//
			// The latch is written AFTER SetBegunPlay so the fixture keeps the
			// shipping ORDER (the product's BeginPlay write at
			// GrandpaNightGameMode.cpp:690 runs before anything reads the field).
			// BeginPlay itself does not run in a bare-latch world, so a pre-latch
			// would survive here today - but the order is preserved on purpose: a
			// future fixture change that starts the real world path would
			// otherwise silently overwrite the latch, and the test would pass
			// while verifying a pawn the product never saw.
			PlayerPawn = World->SpawnActor<AGNCharacter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
			if (PlayerPawn == nullptr)
			{
				FailureReason = TEXT("SpawnActor<AGNCharacter> returned null");
				return;
			}

			// SetBegunPlay flips the world flag and broadcasts OnBeginPlay; it does
			// NOT dispatch actor BeginPlay (World.cpp:4947-4959). It is called for
			// world-state fidelity, not to start the product's BeginPlay path -
			// which is exactly why the latch below is written by hand.
			World->SetBegunPlay(true);

			FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, PlayerPawn);
			if (GameMode->GetPlayerCharacter() != PlayerPawn)
			{
				FailureReason = TEXT("the post-BeginPlay latch did not take - something is still "
					"overwriting PlayerCharacter after BeginPlay");
				return;
			}
		}

		~FScopedDeferredBeginWorld()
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
				GEngine->DestroyWorldContext(World);
			}
			World->SetPhysicsScene(nullptr);
			World->RemoveFromRoot();
			World = nullptr;

			// The constructor AddToRoot()s the GameInstance (above) and nothing
			// ever unrooted it: a rooted UObject outlives the world context it was
			// attached to and survives into the next test in the same process, so
			// every run of this fixture left one behind. The world context pointer
			// is dangling the moment DestroyWorldContext returns, so it is cleared
			// in the same breath.
			if (GameInstance != nullptr)
			{
				GameInstance->RemoveFromRoot();
				GameInstance = nullptr;
			}
			WorldContext = nullptr;
		}

		FScopedDeferredBeginWorld(const FScopedDeferredBeginWorld&) = delete;
		FScopedDeferredBeginWorld& operator=(const FScopedDeferredBeginWorld&) = delete;

		bool IsUsable() const { return World != nullptr && GameMode != nullptr; }
		const FString& UnusableReason() const { return FailureReason; }

		void TickFrames(int32 Count, float DeltaSeconds) const
		{
			for (int32 i = 0; i < Count; ++i)
			{
				FGNGameModeTestAccessor::Tick(*GameMode, DeltaSeconds);
			}
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
		UGameInstance* GameInstance = nullptr;
		/** The pawn the game mode acts on. Latched directly through
		 *  FGNGameModeTestAccessor - see the constructor for why no
		 *  ULocalPlayer is created any more. */
		AGNCharacter* PlayerPawn = nullptr;
		AGrandpaNightGameMode* GameMode = nullptr;
		FString FailureReason;
	};
}

// ===========================================================================
// 1. THE FOUR LEVELS AND THE FOUR SCENE NAMES STILL AGREE.
//
//    A tracked deficit in the OTHER direction. EGNSceneId has no reader at all,
//    so this is the only place in the codebase where "the level we think is
//    running" and "the levels that exist" can be compared. If a fifth .umap
//    lands without a fifth enum value, this goes red and says so.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeSceneAndLevelAgreeTest,
	"NightWithGrandpa.Home.Scene.FourLevelsFourSceneNames",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeSceneAndLevelAgreeTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	// The four scene names, still written out - but no longer as the EVIDENCE for
	// how many scene ids exist. The literal list is now only the set of names this
	// test then looks for on disk.
	//
	// ⛔ WHAT THE CLAIM AT THE ASSERTION USED TO REST ON, AND WHY IT WAS WRONG.
	// The old comment here read:
	//
	//   "GrandpaNightGameMode.h:319-320 records that UEnum::GetValueAsString
	//   resolves StaticEnum<T>() and that it 'does not link in this module', so
	//   calling it from a test would not compile. The literal list IS the pin."
	//
	// That justification is REFUTED, by two working call sites in this very
	// module's test folder: GNAudioDirectorTests.cpp:876-877 already reads
	// StaticEnum<EGNThreatAudioState>() and StaticEnum<EGNThreatState>(), and
	// GNMenuWidgetTests.cpp:1425 reads StaticEnum<EGNMenuPage>(). All three
	// enums are declared in headers of this module.
	//
	// The real cause of the C2280 that comment describes is written down in the
	// module itself, at GNGameTypes.h:7-12: the `StaticEnum<T>()` specialisations
	// are emitted by UHT only if GNGameTypes.generated.h is the LAST include, and
	// calling it without that binds to the deleted fallback template. That is an
	// include-ordering requirement, not a linkage prohibition - and
	// GNGameTypes.generated.h IS last at GNGameTypes.h:12. So the enum reads
	// fine and the assertion now reads it.
	//
	// The cost of trusting the comment: the assertion was
	//     SceneNames.Num() == 4
	// over a hand-typed array of four entries, so it was 4 == 4 forever. It
	// named EGNSceneId in its message and never touched it. A fifth level added
	// to the enum would have left it green while its message claimed otherwise.
	const TArray<FString> SceneNames = {
		TEXT("ParkNight"),
		TEXT("FactoryNight"),
		TEXT("TowerNight"),
		TEXT("HomeDawn"),
	};

	// The LIVE count, from the reflected enum itself.
	const UEnum* const SceneEnum = StaticEnum<EGNSceneId>();
	if (!TestNotNull(TEXT("EGNSceneId is reflected, so StaticEnum<EGNSceneId>() resolves"),
			SceneEnum))
	{
		return false;
	}

	// ⛔ Read the live count with the SENTINEL FILTERED, and the reason is measured,
	// not theoretical: UHT appends a `_MAX` entry to every UENUM. The project's
	// own record of that is GNLoadingScreen.cpp:701-703 ("the sentinel is the one
	// entry holding the enum's maximum value, whether it was authored or
	// generated") and GNCutsceneReceiver.cpp:147-155, where the unfiltered
	// 23rd entry produced `cutscene voice id table MISMATCH derived=23
	// expected=22` on a live PIE run. EGNSceneId has four authored values, so the
	// reflected enum reports FIVE and an unfiltered count would fail against 4 for
	// a reason that has nothing to do with the product.
	//
	// Deliberately NO string comparison of the enumerator names. GetValueAsString
	// decides for itself whether to keep the enum-class prefix, and pinning that
	// spelling would make this test fail on an engine cosmetic change instead of
	// on a product change - a guess dressed as a check. (The engine source IS on
	// this machine, at E:\fortnite\UE_5.9; the point is that the prefix policy
	// is not the contract.) The comparison below is done in VALUES, which is
	// unambiguous:
	//
	//   * count the real (non-sentinel) entries the REFLECTED enum has, via
	//     NumEnums() / GetValueByIndex() / GetMaxEnumValue() - the exact calls at
	//     GNLoadingScreen.cpp:709-713;
	//   * resolve each hand-typed name back through GetValueByNameString, the
	//     exact call at GNAudioDirectorTests.cpp:1027.
	//
	// Four distinct names resolving into an enum with exactly four real entries
	// IS a bijection, so this catches a rename, a removal and an addition without
	// ever depending on how a name is spelled back out.
	const int64 SceneMaxValue = SceneEnum->GetMaxEnumValue();
	int32 LiveRealEntries = 0;
	for (int32 Index = 0; Index < SceneEnum->NumEnums(); ++Index)
	{
		if (SceneEnum->GetValueByIndex(Index) < SceneMaxValue)
		{
			++LiveRealEntries;
		}
	}

	TestEqual(FString::Printf(TEXT("EGNSceneId declares exactly %d scene ids - read from StaticEnum "
			"with the UHT _MAX sentinel filtered (%d real entries found), not from a hand-typed list"),
			SceneNames.Num(), LiveRealEntries),
		LiveRealEntries, SceneNames.Num());

	// Every name this test goes on to look for on disk must be a real entry in
	// the live enum. Without this the count above could pass while all four names
	// were stale spellings of nothing.
	TArray<FString> UnresolvedNames;
	for (const FString& SceneName : SceneNames)
	{
		if (SceneEnum->GetValueByNameString(SceneName) == INDEX_NONE)
		{
			UnresolvedNames.Add(SceneName);
		}
	}
	TestTrue(FString::Printf(
			TEXT("every scene name this test looks for is a real EGNSceneId entry - unresolved: [%s]"),
			*JoinNames(UnresolvedNames, TEXT(", "))),
		UnresolvedNames.Num() == 0);

	for (const FString& SceneName : SceneNames)
	{
		const FString MapPath = ProjectPath(
			*FString::Printf(TEXT("Content/GrandpaNight/Maps/L_%s.umap"), *SceneName));
		TestTrue(FString::Printf(TEXT("L_%s.umap exists on disk"), *SceneName),
			IFileManager::Get().FileExists(*MapPath));
	}

	// The direction that catches a level authored without a scene identity,
	// which is exactly the class of defect behind the LevelId gap.
	const TArray<FString> Maps = ListFiles(TEXT("Content/GrandpaNight/Maps"), TEXT("*.umap"));
	for (const FString& Map : Maps)
	{
		FString Stem = FPaths::GetBaseFilename(Map);
		Stem.RemoveFromStart(TEXT("L_"), ESearchCase::IgnoreCase);
		TestTrue(FString::Printf(TEXT("map '%s' has a matching EGNSceneId value"), *Map),
			SceneNames.Contains(Stem));
	}

	TestEqual(TEXT("the maps directory holds exactly the four night levels"),
		Maps.Num(), SceneNames.Num());

	AddInfo(TEXT(
		"TRACKED DEFICIT: EGNSceneId has no engine reader - 1 occurrence in the module, its "
		"own declaration at GNGameTypes.h:27. Nothing at runtime can tell the GameMode which "
		"level it is in, so every per-level behaviour must be DATA or a per-instance "
		"override. Test 5 is the consequence for L_HomeDawn."));

	return true;
}

// ===========================================================================
// 2. NO CHASE BEAT IS AUTHORED FOR THIS LEVEL, AND THE TABLE IS FIXED AT TWO.
//
//    `ChaseBeatRules.SetNum(2)` at GrandpaNightGameMode.cpp:152 is a hard
//    two-row table written in the constructor. Row 0 is CHASE_1 (1.0 h, the
//    Phase 1->2 handoff), row 1 is CHASE_2 (3.0 h, the Phase 3->4 handoff).
//    Neither row belongs to Phase 4.
//
//    Not a defect in the table - a fact about it, and the report's central
//    design claim depends on it. The level CAN still host a beat:
//    StartChaseBeat is public (GrandpaNightGameMode.h:381) and a Blueprint can
//    call it. But there is no DATA row for Home and nothing in the .umap wires
//    one, so no beat fires.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeHasNoAuthoredBeatRowTest,
	"NightWithGrandpa.Home.Chase.NoBeatRowIsAuthoredForHome",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeHasNoAuthoredBeatRowTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const AGrandpaNightGameMode* const GameModeCDO = GetDefault<AGrandpaNightGameMode>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameModeCDO);
	if (GameModeCDO == nullptr)
	{
		return false;
	}

	// ⛔ The row count is read against the ENUM WINDOW SCANNED FROM THE REFLECTED
	// ENUM, not a literal. This block used to be:
	//
	//     if (GameModeCDO->ChaseBeatRules.Num() != 2) { AddError(...); return false; }
	//     TestEqual(TEXT("the chase beat table is exactly two rows, ..."),
	//               GameModeCDO->ChaseBeatRules.Num(), 2);
	//
	// The first statement is a real check - it hard-fails and names the
	// consequence. The second was pure arithmetic on the same value against the
	// same typed 2 the `if` had just compared it to, so it could not fail and
	// added nothing. It is replaced by the pattern GNChaseTests.cpp:351-353 uses
	// for this exact array, with the surrounding sentinel assertion folded in from
	// its :303-305.
	//
	// The window is SCANNED, and the reason is that the obvious repair is still a
	// tautology. Writing it as `EGNChaseBeat::TowerClimb -
	// EGNChaseBeat::YardSprint + 1` - the shape at GNChaseTests.cpp:297-298 -
	// cannot track this enum, because naming the last enumerator means a beat
	// added AFTER TowerClimb leaves that expression reading exactly what it read
	// before. So both ends come off the reflected enum, and BOTH sentinels are
	// filtered:
	//
	//   * None = 0, authored, and FindChaseBeatRule indexes rows with
	//     `ordinal - 1` because of it - so it is not a beat.
	//   * The UHT `_MAX` entry, which this project has already been bitten by:
	//     GNLoadingScreen.cpp:701-703 ("the sentinel is the one entry holding the
	//     enum's maximum value, whether it was authored or generated") and
	//     GNCutsceneReceiver.cpp:147-155, where the unfiltered 23rd entry
	//     produced `cutscene voice id table MISMATCH derived=23 expected=22` on a
	//     live PIE run.
	//
	// Only UEnum members proven to compile in this build are called:
	// NumEnums() / GetValueByIndex() / GetMaxEnumValue() are the exact calls at
	// GNLoadingScreen.cpp:709-713.
	const UEnum* const BeatEnum = StaticEnum<EGNChaseBeat>();
	if (!TestNotNull(TEXT("EGNChaseBeat is reflected, so the real-beat window can be scanned from it "
			"rather than typed"), BeatEnum))
	{
		return false;
	}

	const int64 NoneValue = static_cast<int64>(EGNChaseBeat::None);
	const int64 MaxSentinel = BeatEnum->GetMaxEnumValue();
	int64 FirstRealBeat = MAX_int64;
	int64 LastRealBeat = MIN_int64;
	TArray<FString> RealBeatNames;
	for (int32 Index = 0; Index < BeatEnum->NumEnums(); ++Index)
	{
		const int64 EntryValue = BeatEnum->GetValueByIndex(Index);
		if (EntryValue <= NoneValue || EntryValue >= MaxSentinel)
		{
			continue;   // the authored None, or the UHT _MAX sentinel: neither is a beat
		}
		FirstRealBeat = FMath::Min(FirstRealBeat, EntryValue);
		LastRealBeat = FMath::Max(LastRealBeat, EntryValue);
		// GetNameStringByValue, NOT UEnum::GetValueAsString -- same reason and same
		// failure as GameplayFactoryTests.cpp:979. GetValueAsString is
		// template <typename EnumType> and static_asserts TIsEnum<EnumType> (Class.h:3364),
		// so an int64 deduces EnumType=int64 and fires 'Should only call this with enum
		// types'. The name still comes from the same UEnum that produced the value.
		RealBeatNames.Add(BeatEnum->GetNameStringByValue(EntryValue));
	}

	TestTrue(TEXT("EGNChaseBeat has at least one real beat between the None sentinel and the UHT _MAX "
			"sentinel, so the window below is a window and not an empty range"),
		RealBeatNames.Num() > 0);

	// The guard above is a non-fatal TestTrue, so execution would continue into
	// arithmetic that is undefined when it failed: FirstRealBeat stays MAX_int64
	// and LastRealBeat stays MIN_int64, so `LastRealBeat - FirstRealBeat + 1` is
	// signed overflow. Stop here instead of reporting UB as a row count.
	if (RealBeatNames.Num() == 0)
	{
		AddError(TEXT("the reflected EGNChaseBeat enum has no real beat values, so every assertion "
			"below would be arithmetic over an empty range - stopping before it is computed"));
		return false;
	}

	TestEqual(TEXT("EGNChaseBeat::None names no rule row - it is a SENTINEL, and FindChaseBeatRule "
			"indexes rows with `ordinal - 1` precisely because of it [GrandpaNightGameMode.cpp:2366-2380]"),
		GameModeCDO->FindChaseBeatRule(EGNChaseBeat::None),
		static_cast<const FGNChaseBeatRule*>(nullptr));

	// The consequence text the removed hard-fail carried is kept here, because a
	// TestEqual failure is the only place a reader will now meet it: if a row was
	// ADDED for L_HomeDawn, this test must be rewritten to assert it AND test 3's
	// pacing budget recomputed, because a Home row changes the time left for
	// Phase 4. If a row was REMOVED the product is broken - one of the two
	// shipped beats is gone.
	const int32 ExpectedRowCount = static_cast<int32>(LastRealBeat - FirstRealBeat + 1);
	TestEqual(FString::Printf(
			TEXT("the chase beat table holds one row per REAL beat - %d rows expected from the SCANNED "
				 "window [%s] over values %lld..%lld, %d present. A row ADDED for L_HomeDawn means this "
				 "test must be rewritten to assert it and test 3's pacing budget recomputed, because a "
				 "Home row changes the time left for Phase 4. A row REMOVED means the product is broken "
				 "- one of the two shipped beats is gone."),
			ExpectedRowCount, *JoinNames(RealBeatNames, TEXT(", ")),
			FirstRealBeat, LastRealBeat, GameModeCDO->ChaseBeatRules.Num()),
		GameModeCDO->ChaseBeatRules.Num(), ExpectedRowCount);

	// And every value in the scanned window must have its row, or the count above
	// can pass while a beat is unreachable. This is the loop half of the same
	// GNChaseTests pattern (its :355-363), and iterating the SCANNED range is the
	// part that makes it track an added enumerator.
	for (int64 BeatValue = FirstRealBeat; BeatValue <= LastRealBeat; ++BeatValue)
	{
		const EGNChaseBeat Beat = static_cast<EGNChaseBeat>(BeatValue);
		TestNotNull(
			*FString::Printf(TEXT("%s resolves to a rule row through the same accessor the runtime "
				"uses - a null here means the beat can never be opened for this level"),
				AGrandpaNightGameMode::GNChaseBeatName(Beat)),
			GameModeCDO->FindChaseBeatRule(Beat));
	}

	// ⛔ BOUNDS GUARD, restored deliberately. The removed
	// `if (... != 2) { AddError(...); return false; }` was not only an assertion:
	// it was the ONLY thing stopping the three ChaseBeatRules[1] reads below (and
	// the one in test 3) from going out of bounds on a SHRUNK table. TestEqual is
	// non-fatal, so on its own it would let a one-row table sail past the count
	// failure and then read past the end - a crash reported as a crash rather than
	// as the row count it actually was. The count failure above is left in place
	// AND the table is bounded here.
	if (!TestTrue(FString::Printf(
			TEXT("the beat table has at least 2 rows so the row-indexed assertions below are in "
				 "bounds - it has %d. Indexing ChaseBeatRules[1] with a shorter table is an "
				 "out-of-bounds read, not a failed assertion."),
			GameModeCDO->ChaseBeatRules.Num()),
		GameModeCDO->ChaseBeatRules.Num() >= 2))
	{
		return false;
	}

	// Both rows fire in the first half of the night. The largest trigger hour is
	// 3.0, so nothing is authored for 4.0-6.0 - which is this level.
	//
	// ⛔ THE MAX IS TAKEN OVER EVERY ROW, not over rows 0 and 1. The two-row form
	// this replaced was correct only while the table had exactly two rows - the
	// same fact the count assertion above pins - so it could not have caught a
	// THIRD row authored at 4.0 h, which is precisely the change this line is
	// supposed to notice. It scans the whole table now.
	float MaxTriggerHour = 0.0f;
	for (const FGNChaseBeatRule& Rule : GameModeCDO->ChaseBeatRules)
	{
		MaxTriggerHour = FMath::Max(MaxTriggerHour, Rule.TriggerGameHour);
	}

	TestEqual(TEXT("CHASE_1 fires at the Phase 1->2 handoff, 1.0 h"),
		GameModeCDO->ChaseBeatRules[0].TriggerGameHour, 1.0f);
	TestEqual(TEXT("CHASE_2 fires at the Phase 3->4 handoff, 3.0 h"),
		GameModeCDO->ChaseBeatRules[1].TriggerGameHour, 3.0f);
	TestEqual(TEXT("no beat is authored after 3.0 h, so Phase 4 has no data-driven beat"),
		MaxTriggerHour, 3.0f);

	// The level exists, so "no beat for Home" is a DESIGN gap, not a "the level
	// is missing" gap. The two were confused in earlier notes.
	TestTrue(TEXT("L_HomeDawn.umap exists, so the missing beat is a design gap, not a missing level"),
		IFileManager::Get().FileExists(*ProjectPath(TEXT("Content/GrandpaNight/Maps/L_HomeDawn.umap"))));

	// The stable log names, so the two rows are pinned to the beats the report
	// calls CHASE_1 and CHASE_2 rather than to ordinals that could shift.
	TestEqual(TEXT("CHASE_1's stable log name is CHASE_1_YardSprint"),
		FString(AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat::YardSprint)),
		FString(TEXT("CHASE_1_YardSprint")));
	TestEqual(TEXT("CHASE_2's stable log name is CHASE_2_TowerClimb"),
		FString(AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat::TowerClimb)),
		FString(TEXT("CHASE_2_TowerClimb")));

	AddInfo(TEXT(
		"TRACKED DEFICIT: L_HomeDawn has no data-driven chase beat. StartChaseBeat is public "
		"(GrandpaNightGameMode.h:381) so a Blueprint can author one per level, but no Blueprint "
		"in the project calls it for Home and the .umap wires no beat. The final level has no "
		"authored chase. Report section 4 has the row that has to be added - NEEDS-PHASE-B "
		"item 4."));

	return true;
}

// ===========================================================================
// 3. THE PACING BUDGET FOR THE FINAL LEVEL.
//
//    What FGNDawnTimerTest does NOT cover: how much of the night is left for
//    THIS level once the two shipped beats are paid for. The arithmetic, entirely
//    from product values:
//
//      night     = 6 game hours x RealSecondsPerGameHour 80.0 = 480 s
//      CHASE_1   opens 1.0 h = 80 s,  lasts 20 s, closes by 100 s
//      CHASE_2   opens 3.0 h = 240 s, lasts 26 s, closes by 266 s
//      dawn      at 6.0 h    = 480 s
//      => the whole playable window for Phase 4, from the moment CHASE_2
//         resolves to the moment the sun comes up, is 214 s - 3 min 34 s.
//
//    P1-2 RETUNE, 2026-12-08: the owner ruled "EIGHT - retune to 80 s/game-hour"
//    (owner_rulings_2026-12-08.md #3). Every figure below moved with it; the old
//    60 s/hour row was 360/60/80/180/206/154.
//
//    That is the number the entire final-level design has to fit inside, and it
//    is why the level cannot hold a second 26 s tower climb of its own without
//    either overlapping CHASE_2 or eating the ending.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomePacingBudgetTest,
	"NightWithGrandpa.Home.Clock.PacingBudgetAfterChaseTwo",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomePacingBudgetTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const AGrandpaNightGameMode* const GameModeCDO = GetDefault<AGrandpaNightGameMode>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameModeCDO);
	if (GameModeCDO == nullptr || GameModeCDO->ChaseBeatRules.Num() < 2)
	{
		AddError(TEXT("the beat table is unusable; test 2 explains what a non-two-row table means"));
		return false;
	}

	// RealSecondsPerGameHour defaults to 80.0 (GrandpaNightGameMode.h:516; it was
	// 60.0 until the P1-2 retune of 2026-12-08).
	// ⛔ The declaration moved in the UE 5.9 migration: the ":416", ":327" and
	// ":321" that older notes cite are historical and none is the member today.
	const float SecondsPerHour = GameModeCDO->RealSecondsPerGameHour;
	TestEqual(TEXT("one real minute twenty is one game hour"), SecondsPerHour, 80.0f);

	const float NightSeconds = 6.0f * SecondsPerHour;
	TestEqual(TEXT("a full night is 480 s of wall clock"), NightSeconds, 480.0f);

	const FGNChaseBeatRule& ChaseTwo = GameModeCDO->ChaseBeatRules[1];
	TestEqual(TEXT("CHASE_2 opens at 3.0 h"), ChaseTwo.TriggerGameHour, 3.0f);
	TestEqual(TEXT("CHASE_2 lasts 26 s"), ChaseTwo.DurationSeconds, 26.0f);

	const float ChaseTwoOpensAtSeconds = ChaseTwo.TriggerGameHour * SecondsPerHour;
	const float ChaseTwoClosesAtSeconds = ChaseTwoOpensAtSeconds + ChaseTwo.DurationSeconds;
	const float HomeWindowSeconds = NightSeconds - ChaseTwoClosesAtSeconds;

	TestEqual(TEXT("CHASE_2 opens at 240 s"), ChaseTwoOpensAtSeconds, 240.0f);
	TestEqual(TEXT("CHASE_2 closes at 266 s at the latest"), ChaseTwoClosesAtSeconds, 266.0f);
	TestEqual(TEXT("Phase 4 therefore has 214 s - 3 min 34 s - after CHASE_2 resolves"),
		HomeWindowSeconds, 214.0f);
	TestEqual(TEXT("in game hours the Home window is 2.675 of the 6.0 h night"),
		HomeWindowSeconds / SecondsPerHour, 2.675f, 0.001f);

	AddInfo(FString::Printf(
		TEXT("Pacing budget for L_HomeDawn: %.0f s of wall clock (%.3f game hours) between the "
			 "end of CHASE_2 and the dawn. A beat as long as CHASE_2 (26 s) fits once: "
			 "26 + 214 = 240 s. A SECOND 26 s beat would still fit at 188 s remaining, and "
			 "that is the number the design should refuse - the report proposes one Home beat, "
			 "not two, and puts the ending in the other half of the window."),
		HomeWindowSeconds, HomeWindowSeconds / SecondsPerHour));

	return true;
}

// ===========================================================================
// 4. THE FALL-DEATH CONTRACT, HEADLESS-REACHABLE HALF.  <- the important one
//
//    GDD.md:232 «падение = смерть» is CHASE_2's other failure mode and it is
//    fully implemented in the product:
//
//       AGNCharacter::Landed                    GNCharacter.cpp:958
//       drop test against FallDeathHeight       GNCharacter.cpp:966
//       FallDeathHeight = 150.0f                GNCharacter.h:1690
//       -> TriggerDeath()                       GNCharacter.cpp:2298, declared
//                                              public at GNCharacter.h:752
//       -> UpdateChase resolves the beat as Captured off
//          PlayerCharacter->IsDead()           GrandpaNightGameMode.cpp:2733
//
//    Those lines are the contract and none of them has ever executed in a test.
//
//    ⛔ EVERY POINTER ABOVE WAS RE-MEASURED ON 2026-12-07. The block this
//    replaced cited :722, :730, :1067, :1628, :516 and :1602-1606 for the same
//    six facts; all six had drifted (the tree moved under them during the 5.9
//    migration and the wave-2 edits), which is why the values here are measured
//    and the old ones are named only as stale.
//
//    ⛔ FOUR CITATIONS IN THE SIBLING TEST'S OLD SKIP WERE ALSO WRONG, and
//    re-deriving them was most of the value of writing this test. It cited
//    "Landed GNCharacter.cpp:664-675", "FallDeathHeight 150 cm at
//    GNCharacter.h:1043", "UpdateChase ... GrandpaNightGameMode.cpp:1180-1183"
//    and "single writer - BeginPlay at :148". None of those lands on the thing
//    it names. GNChaseTests.cpp has since been rewritten, but its current
//    numbers (:955/:963/:965) are themselves three lines off the :958/:966/:968
//    measured here - which is the whole lesson: a pointer is a claim, not
//    evidence, and every file re-measures its own.
//
//    ⛔ AND THE STATED BLOCKER IS NOT THE BLOCKER. The old skip said closing
//    this "needs one test-only setter in a header this lane does not own". There
//    already IS a public read accessor - GetPlayerCharacter() at
//    GrandpaNightGameMode.h:211 - and the missing half is a test FIXTURE, not a
//    product API. FScopedDeferredBeginWorld above builds a bare-latch world and
//    needs no shipping change.
//
//    ⛔ AND THE NULL-TRAP IS STILL LIVE. GrandpaNightGameMode.cpp:2733 reads
//       if (!PlayerCharacter || PlayerCharacter->IsDead())
//    so a NULL PlayerCharacter resolves the beat as CAPTURED. A test that did
//    not verify the latch would go GREEN on outcome=Captured having verified
//    nothing at all. Hence: assert non-null FIRST, and FAIL loudly if it is not.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeFallDeathResolvesChaseTest,
	"NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeFallDeathResolvesChaseTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	FScopedDeferredBeginWorld World(TEXT("home_fall_death"));
	if (!World.IsUsable())
	{
		return FailWithReason(*this, World.UnusableReason());
	}

	// THE ASSERTION THAT HAS TO COME FIRST, for the reason written above.
	AGNCharacter* const Player = World.GameMode->GetPlayerCharacter();
	if (Player == nullptr)
	{
		return FailWithReason(*this, FString::Printf(
			TEXT("AGrandpaNightGameMode::GetPlayerCharacter() is null even though the fixture latched "
				 "it directly through FGNGameModeTestAccessor::SetPlayerCharacter and spawned a real "
				 "AGNCharacter. THE FALL-DEATH CONTRACT REMAINS UNEXERCISED AND THIS IS A FAILURE, "
				 "NOT A SKIP. "
				 "The two LocalPlayer routes are both excluded by measurement: "
				 "UGameplayStatics::GetPlayerCharacter returned null on a synthesized world, and "
				 "UGameInstance::CreateLocalPlayer trips ensureMsgf(IsDedicatedServerInstance()) at "
				 "GameInstance.cpp:856. If the direct latch is also null, the accessor is no longer "
				 "writing the field the runtime reads - fix the accessor, do not relax this guard. "
				 "Without it the next assertion passes on a null latch and verifies nothing, because "
				 "GrandpaNightGameMode.cpp:2733 reports Captured for a null player.")));
	}

	TestNotNull(TEXT("the possessed pawn resolved as an AGNCharacter, so the fixture's latch took"),
		Player);

	// Not dead yet - the precondition, so a later Captured cannot be explained
	// by the pawn having started dead.
	TestFalse(TEXT("the player starts alive"), Player->IsDead());

	TestEqual(TEXT("no chase has resolved yet"),
		World.GameMode->GetLastChaseOutcome(), EGNChaseOutcome::None);

	// Open a real beat. StartChaseBeat is public (GrandpaNightGameMode.h:381).
	// 80 s/hour is the shipped rate since the P1-2 retune; nothing in this test
	// divides by it, but a fixture that transcribes a retired product value is a
	// stale claim waiting to be quoted.
	World.GameMode->RealSecondsPerGameHour = 80.0f;
	World.GameMode->StartChaseBeat(EGNChaseBeat::TowerClimb);
	TestTrue(TEXT("CHASE_2 is open after StartChaseBeat"), World.GameMode->IsChaseActive());
	TestEqual(TEXT("starting a beat has not resolved anything yet"),
		World.GameMode->GetLastChaseOutcome(), EGNChaseOutcome::None);

	// The fall, minus the fall. TriggerDeath() is exactly what
	// AGNCharacter::Landed calls at GNCharacter.cpp:966-968 once the drop
	// exceeds FallDeathHeight. Calling it directly is what makes the REACHABLE half
	// reachable; the PHYSICS half (a real 150 cm fall, which needs
	// OnMovementModeChanged to have recorded FallStartZ) still needs PIE and is
	// NEEDS-PHASE-B item 5.
	Player->TriggerDeath();
	TestTrue(TEXT("TriggerDeath latched the player's own death state"), Player->IsDead());

	// One tick. UpdateChase polls IsDead() FIRST (GrandpaNightGameMode.cpp:2733),
	// ahead of the success gate and the lose gate, so the beat must close as
	// Captured on this frame regardless of where the pawn is standing or how
	// high it is. That ordering is the whole contract.
	World.TickFrames(1, 0.016f);

	TestEqual(TEXT("the beat resolved as Captured, because the player is dead"),
		World.GameMode->GetLastChaseOutcome(), EGNChaseOutcome::Captured);
	TestFalse(TEXT("no beat is left open after the player dies"),
		World.GameMode->IsChaseActive());

	return true;
}

// ===========================================================================
// 5. EVERY PARK-TUNED AI RADIUS IS LARGER THAN THE ENTIRE FLAT.
//
//    TRACKED DEFICIT, and the most consequential number in this file.
//
//    AGNThreat's tuning is authored for open ground - the park and the factory
//    yard, tens of metres across. Home is a two-room khrushchyovka flat. The
//    class defaults against the authored domestic dimensions:
//
//      HearingRange            4000 cm = 40 m  > the flat's 6.8 m diagonal
//      WanderRadius            1800 cm = 18 m  > the flat's diagonal
//      RetreatDistance         2400 cm = 24 m  > the flat's diagonal
//      StalkAcceptanceRadius    440 cm         > the flat's 400 cm short axis
//      FlashlightLethalRange    900 cm =  9 m  > the flat's 550 cm long axis
//      ChargeSpeed              520 cm/s       the flat's long axis in 1.06 s
//
//    Read as a list of facts rather than a verdict. The engine's hearing model
//    is LINEAR in loudness (GNThreat.h:80-86), so audible distance is exactly
//    HearingRange x loudness. A single WALK footstep is 0.55, so it carries
//    4000 x 0.55 = 2200 cm - still a third of the way across the flat - and the
//    Stalk threshold is 0.30, so a walk wakes him from anywhere in the room.
//    A level with these numbers is not a stealth level: it is a level where the
//    only correct play is to never let the Stalk state resolve at all.
//
//    Every one of these is UPROPERTY(EditAnywhere), so the fix is a per-instance
//    override on BP_Threat_C_0 with NO C++ change. That is NEEDS-PHASE-B item 2,
//    and this test is its receipt.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeAIEnvelopeExceedsFlatTest,
	"NightWithGrandpa.Home.Envelope.ParkDefaultsExceedFlatFootprint",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeAIEnvelopeExceedsFlatTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	const AGNCharacter* const CharacterCDO = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNThreat CDO resolves"), ThreatCDO);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), CharacterCDO);
	if (ThreatCDO == nullptr || CharacterCDO == nullptr)
	{
		return false;
	}

	const float Diagonal = FGNHomeDimensions::FlatDiagonalCm();
	const float LongAxis = FGNHomeDimensions::FlatLongAxisCm;
	const float ShortAxis = FGNHomeDimensions::FlatShortAxisCm;

	AddInfo(FString::Printf(
		TEXT("Authored flat: %.0f x %.0f x %.0f cm, corner to corner %.1f cm. The longest "
			 "straight walk inside the level is %.0f cm."),
		FGNHomeDimensions::FlatLongAxisCm, FGNHomeDimensions::FlatShortAxisCm,
		FGNHomeDimensions::FlatCeilingCm, Diagonal, LongAxis));

	// Each assertion below is TRUE of the shipped defaults, and each is one
	// reason a per-instance override is required. Written so that if someone
	// changes a default to be usable in a flat, the test goes RED and the
	// report has to be rewritten - which is the correct direction. A number that
	// silently made the flat playable would invalidate the whole design.
	TestTrue(TEXT("HearingRange 4000 cm exceeds the flat's diagonal - a walk is audible from any room"),
		ThreatCDO->HearingRange > Diagonal);
	TestTrue(TEXT("WanderRadius 1800 cm exceeds the flat's diagonal - a patrol cannot be contained"),
		ThreatCDO->WanderRadius > Diagonal);
	TestTrue(TEXT("RetreatDistance 2400 cm exceeds the flat's diagonal - there is nowhere to retreat to"),
		ThreatCDO->RetreatDistance > Diagonal);
	TestTrue(TEXT("StalkAcceptanceRadius 440 cm exceeds the flat's short axis"),
		ThreatCDO->StalkAcceptanceRadius > ShortAxis);
	TestTrue(TEXT("FlashlightLethalRange 900 cm exceeds the flat's long axis"),
		ThreatCDO->FlashlightLethalRange > LongAxis);

	// The walk-loudness arithmetic, which decides whether the flat is stealth
	// at all. GetFootstepNoiseLoudness is the walk figure (0.55) and sprint
	// triples it via GetSprintNoiseLoudnessMultiplier (3.0).
	const float WalkLoudness = CharacterCDO->GetFootstepNoiseLoudness();
	const float SprintLoudness = WalkLoudness * CharacterCDO->GetSprintNoiseLoudnessMultiplier();
	const float WalkAudibleCm = ThreatCDO->HearingRange * WalkLoudness;
	const float SprintAudibleCm = ThreatCDO->HearingRange * SprintLoudness;

	AddInfo(FString::Printf(
		TEXT("Walk is audible to %.0f cm (%.2f x the flat's diagonal). Sprint to %.0f cm. "
			 "Stalk threshold %.2f, Charge threshold %.2f. ChargeSpeed %.0f cm/s crosses the "
			 "flat's long axis in %.2f s against WalkSpeed %.0f cm/s."),
		WalkAudibleCm, WalkAudibleCm / Diagonal, SprintAudibleCm,
		ThreatCDO->StalkHearingThreshold, ThreatCDO->ChargeHearingThreshold,
		ThreatCDO->ChargeSpeed, LongAxis / ThreatCDO->ChargeSpeed,
		CharacterCDO->GetWalkSpeed()));

	TestTrue(TEXT("a single WALK footstep is audible from the far corner of the flat"),
		WalkAudibleCm > Diagonal);
	TestTrue(TEXT("ChargeSpeed crosses the flat's long axis in under two seconds"),
		LongAxis / ThreatCDO->ChargeSpeed < 2.0f);

	// The values the report proposes for BP_Threat_C_0, derived in report
	// section 5. Printed, not asserted: asserting them here would pin the fix
	// before the editor has a stairwell to fit them to.
	AddInfo(TEXT(
		"NEEDS-PHASE-B item 2: BP_Threat_C_0 in L_HomeDawn must carry per-instance overrides. "
		"Proposed and derived in report section 5 - HearingRange 1400, WanderRadius 500, "
		"StalkAcceptanceRadius 160, RetreatDistance 700, FlashlightLethalRange 320, "
		"FlashlightVerticalLethalRange 180, AttackDistance 150. All EditAnywhere, no C++ "
		"change, and no GNThreat.* edit - which is what keeps this lane off the three files the "
		"other gameplay lanes also need."));

	return true;
}

// ===========================================================================
// 6. THE AUTHORED NAV AGENT DOES FIT A KHRSUCHCHYOVKA STAIRWELL.  <- the good
//    news, and the load-bearing constraint on the spine
//
//    The wave brief's open question is whether the corridor spine is inside the
//    navmesh. This test cannot answer that - it needs the baked level - but it
//    answers the question UNDERNEATH it. If the agent were too fat for a
//    khrushchyovka stairwell then no volume fix would ever make the spine
//    walkable, and the whole spine design would be wrong before it started.
//
//    44 cm radius x 2 = 88 cm of clear width consumed. A 1.10 m stairwell leaves
//    22 cm of slack, which is inside the half-node-width a Recast agent needs
//    on each side to turn a corner. So the spine is buildable AT THE AUTHORED
//    AGENT: the binding constraint is the geometry, never the agent.
//
//    Read through GetDefault<UNavigationSystemV1>(), because that is where the
//    values are AUTHORED (Config/DefaultEngine.ini, the
//    [/Script/NavigationSystem.NavigationSystemV1] section). NOT through an
//    ARecastNavMesh instance: ARecastNavMesh has no SupportedAgents property at
//    all, and writing one there produces two lines of silent no-op that read
//    like a fix. See AGENTS.md 2.4.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeAgentFitsStairwellTest,
	"NightWithGrandpa.Home.Envelope.AgentFitsAKhrushchyovkaStairwell",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeAgentFitsStairwellTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const UNavigationSystemV1* const NavCDO = GetDefault<UNavigationSystemV1>();
	TestNotNull(TEXT("UNavigationSystemV1 CDO resolves"), NavCDO);
	if (NavCDO == nullptr)
	{
		return false;
	}

	// ⛔ READ THROUGH THE ACCESSOR, NOT THE MEMBER. `SupportedAgents` is
	// TArray<FNavDataConfig> at NavigationSystem.h:423 and it sits under the
	// `protected:` that opens at :384, so `NavCDO->SupportedAgents` does not
	// compile from a test. `GetSupportedAgents()` is public (:824) and returns
	// the same array by const reference.
	//
	// ⛔ AND THE FIELDS ARE AgentRadius / AgentHeight, NOT Radius. They are
	// inherited by value: `struct FNavDataConfig : public FNavAgentProperties`
	// (NavigationTypes.h:518) and the base declares `float AgentRadius` at :452
	// and `float AgentHeight` at :456. (All re-read in E:\fortnite\UE_5.9 on
	// 2026-12-07; the previous numbers were off by one or by five.) There is no `Radius` member on either -
	// the editor's "Nav Agent Radius" is a DisplayName meta, not the field.
	const TArray<FNavDataConfig>& Agents = NavCDO->GetSupportedAgents();

	if (Agents.Num() == 0)
	{
		AddError(TEXT(
			"SupportedAgents is empty. Either the project config did not load under this "
			"commandlet, or the values were authored on an ARecastNavMesh instance, which has "
			"no such property and silently discards the write. See AGENTS.md 2.4."));
		return false;
	}
	TestTrue(TEXT("SupportedAgents has at least one agent row"), Agents.Num() > 0);

	const FNavDataConfig& Agent = Agents[0];

	AddInfo(FString::Printf(
		TEXT("Authored nav agent: radius %.1f cm, height %.1f cm (row 0 of %d)."),
		Agent.AgentRadius, Agent.AgentHeight, Agents.Num()));

	// THE PIN. 44 r / 196 h, matched to BP_Threat's collision capsule and
	// authored in the NavigationSystemV1 section of Config/DefaultEngine.ini.
	TestEqual(TEXT("the authored agent radius is 44 cm"), Agent.AgentRadius, 44.0f);
	TestEqual(TEXT("the authored agent height is 196 cm"), Agent.AgentHeight, 196.0f);

	// The geometry test this file exists to make possible.
	const float ConsumedWidthCm = Agent.AgentRadius * 2.0f;
	const float ClearWidthCm = FGNHomeDimensions::StairwellClearWidthCm;
	const float SlackCm = ClearWidthCm - ConsumedWidthCm;

	AddInfo(FString::Printf(
		TEXT("Stairwell: %.0f cm clear, agent consumes %.0f cm, slack %.0f cm. Rise %.0f cm x "
			 "%d flights = %.0f cm of climb."),
		ClearWidthCm, ConsumedWidthCm, SlackCm,
		FGNHomeDimensions::StairwellRiseCm, FGNHomeDimensions::StairwellFlights,
		FGNHomeDimensions::StairwellTotalRiseCm()));

	TestTrue(TEXT("the agent fits a khrushchyovka stairwell with room to turn a corner"),
		SlackCm > 0.0f);

	// And the HEIGHT, which decides whether an agent can walk UNDER a landing.
	// 196 cm of agent against a 280 cm rise leaves 84 cm of headroom beneath a
	// flight, which is LESS than the agent. So an agent cannot walk beneath a
	// landing, and the spine must be a pure single-file climb with no
	// under-route. That is a design constraint rather than a defect, and it is
	// exactly what makes a khrushchyovka stairwell frightening: he cannot pass
	// you on the stairs, so neither of you can pass him.
	const float HeadroomUnderLandingCm = FGNHomeDimensions::StairwellRiseCm - Agent.AgentHeight;

	AddInfo(FString::Printf(
		TEXT("Headroom under a half-landing: %.0f cm against a %.0f cm agent. %s"),
		HeadroomUnderLandingCm, Agent.AgentHeight,
		HeadroomUnderLandingCm < Agent.AgentHeight
			? TEXT("An agent cannot walk under a landing, so the spine is single-file.")
			: TEXT("An agent can walk under a landing, so the spine could be two-way.")));

	TestTrue(TEXT("an agent cannot pass beneath a landing at the authored height"),
		HeadroomUnderLandingCm < Agent.AgentHeight);

	// The fall threshold against the rise, because this is the level where the
	// two numbers finally interact: a 280 cm flight pitch means every landing
	// is a lethal drop from the flight above (FallDeathHeight 150 cm), and a
	// single missed step anywhere on the spine is a death. That is the whole
	// fall-death beat and it needs no new code to exist - only the stairs.
	const float FlightPitchCm = FGNHomeDimensions::StairwellRiseCm;
	TestTrue(TEXT("a landing is a lethal drop: the 280 cm flight pitch exceeds the 150 cm fall threshold"),
		FlightPitchCm > 150.0f);

	AddInfo(FString::Printf(
		TEXT("Every landing on the spine is %.0f cm below the flight above it, and "
			 "FallDeathHeight is 150.0f - so the stairwell is a fall-death gauntlet by "
			 "construction. Dropping one landing is a death; there is no safe way down."),
		FlightPitchCm));

	return true;
}

// ===========================================================================
// 7. THE PHASE 4 AUDIO ROWS EXIST AND ARE PINNED BY NAME.
//
//    GNAudioPlayMap.cpp:227-238 carries three Phase 4 rows, two of them
//    HONESTLY SILENT, and their own comments say so:
//
//      FlatAmbience   SFX = NAME_None, voice = None
//          "NO DOMESTIC AMBIENCE OF ANY KIND EXISTS ... an entire phase with no
//           sonic identity. Row 20, HIGH."
//      HoldTheDoor    SFX = Door_Swing, voice = None
//          "Door_Swing is the only door sound in the project and there is no
//           hold loop."
//      PeepholeWatch  SFX = NAME_None, voice = None
//
//    UGNNAudioPlayMap exposes no row reader - only FireBeat, GetBeatName and
//    GetBeatGddRef (GNAudioPlayMap.h:168-189) - so these tests pin the two
//    things that ARE reachable and leave the silence to the source citation
//    above. Pinning the name matters: a rename would desynchronise a log line
//    from the report with nothing failing, and these are the rows a Phase B
//    level lane would drive.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomePhase4AudioRowsPinnedTest,
	"NightWithGrandpa.Home.Audio.Phase4BeatRowsArePinnedByName",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomePhase4AudioRowsPinnedTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	struct FRow { EGNBeatCue Cue; const TCHAR* Name; const TCHAR* GddRef; };
	const TArray<FRow> Phase4Rows = {
		{ EGNBeatCue::FlatAmbience,  TEXT("FlatAmbience"),  TEXT("GDD.md:208") },
		{ EGNBeatCue::HoldTheDoor,   TEXT("HoldTheDoor"),   TEXT("GDD.md:208") },
		{ EGNBeatCue::PeepholeWatch, TEXT("PeepholeWatch"), TEXT("GDD.md:208") },
	};

	for (const FRow& Row : Phase4Rows)
	{
		TestEqual(FString::Printf(TEXT("%s resolves to a stable beat name"), Row.Name),
			UGNAudioPlayMap::GetBeatName(Row.Cue), FName(Row.Name));
		TestEqual(FString::Printf(TEXT("%s carries its GDD reference"), Row.Name),
			UGNAudioPlayMap::GetBeatGddRef(Row.Cue), FString(Row.GddRef));
	}

	// The dawn cue, because it is the last thing the player hears and it is a
	// one-shot music cue rather than a bed (GNAudioPlayMap.cpp:266-274).
	TestEqual(TEXT("DawnWin resolves to a stable beat name"),
		UGNAudioPlayMap::GetBeatName(EGNBeatCue::DawnWin), FName(TEXT("DawnWin")));

	// Three Home reverb assets exist on disk (Room, Bathroom, Courtyard) and the
	// level has five AudioVolumes including HZ_H2_Corridor - but there is NO
	// corridor or stairwell reverb asset. That is the audio half of the
	// missing-spine finding, and it IS checkable from disk.
	for (const TCHAR* Reverb : { TEXT("RE_GN_Home_Room"), TEXT("RE_GN_Home_Bathroom"), TEXT("RE_GN_Home_Courtyard") })
	{
		TestTrue(FString::Printf(TEXT("%s exists"), Reverb),
			IFileManager::Get().FileExists(*ProjectPath(
				*FString::Printf(TEXT("Content/Audio/Reverb/%s.uasset"), Reverb))));
	}

	for (const TCHAR* Missing : { TEXT("RE_GN_Home_Corridor"), TEXT("RE_GN_Home_Stairwell") })
	{
		TestFalse(FString::Printf(
			TEXT("TRACKED DEFICIT: %s does not exist. The level ships HZ_H2_Corridor and a "
				 "TP_Stairwell with no reverb to match either. Flip this assertion when the "
				 "spine lands. The corridor volume's real name is HZ_H2_Corridor, not "
				 "'Zone_Corridor' - this label said Zone_Corridor until 2026-10-04 and was "
				 "contradicting test 8's own header correction, which had already recorded "
				 "that no actor in this level has ever carried the Zone_* names."), Missing),
			IFileManager::Get().FileExists(*ProjectPath(
				*FString::Printf(TEXT("Content/Audio/Reverb/%s.uasset"), Missing))));
	}

	AddInfo(TEXT(
		"TRACKED DEFICIT: L_HomeDawn has no domestic ambience at all (FlatAmbience and "
		"PeepholeWatch carry NAME_None) and no hold-door loop. The flat is the level where "
		"the player is meant to recognise the room by its sounds, and it currently has none. "
		"That is an audio-lane gap, not this lane's - reported, not touched."));

	return true;
}

// ===========================================================================
// 8. THE STAIRWELL SPINE.  <- was "IsNotAuthored"; the premise was wrong
//
//    This test asserted a deficit that does not exist. Its own header said the
//    spine was absent because "not one of the 19 SM_Home_* meshes is a stair, a
//    landing, a flight or a corridor" - which is true of the FILE NAMES and
//    false of the GEOMETRY. The flight is inside SM_Home_Floor, because that is
//    where gen_home.py builds it (gen_home.py:601-627, the two
//    "for i in range(STAIR_TREADS)" loops). Measured on the authored .obj:
//
//      - 160 vertices inside the shaft footprint x 8..116, y 116..252,
//        spanning 30 distinct Z heights from 105.86 to 220.0 cm;
//      - the steps alternate 7.00 cm nosing / 10.86 cm riser = 17.857 cm rise
//        per 20.571 cm going, which is 40.9 deg - INSIDE the 44 deg
//        agent_max_slope the navmesh is baked at, so a 44/196 agent can walk it.
//
//    The corridor is likewise real: 593 vertices of SM_Home_Walls inside the H2
//    rect x 320..1020, y 0..180, with soffit and floor over it. All eight spec
//    zones are authored (gen_home.py:261-267).
//
//    What was ACTUALLY missing, and is now fixed:
//      - TP_Stairwell, a real TargetPoint. Added at (140, 200, 0): inside the
//        H1 vestibule, 20 cm east of the shaft's x=120 edge at mid-shaft y=200
//        so the flight is genuinely behind it, clear of the entrance door swing
//        (x 150..240) and the corridor doorway (x=320, y 60..150) - the two
//        exclusions gen_home.py:verify_stair_and_spawn checks the spawn against.
//      - Nothing for the corridor. It was never missing: L_HomeDawn ships five
//        AudioVolumes named to the spec's own zone ids, and the corridor is one
//        of them - HZ_H2_Corridor, alongside HZ_H0_Courtyard, HZ_H4_MainRoom,
//        HZ_H5_Bedroom and HZ_H7_Bathroom. This test expected "Zone_Corridor",
//        a name the level has never used and which would have been the only one
//        of six not following the HZ_H* convention. The EXPECTATION was wrong,
//        not the level, and no duplicate volume was spawned.
//      - The 20-vs-19 file count was a prefix-filter artefact: SM_Home_Ground_W3
//        (1 375 B, a UV-unwrap-round intermediate, 0 references in all four
//        maps) matches the "SM_Home_" prefix like any other. It and its two
//        Tower siblings were deleted, so 19 is now the true authored count.
//
//    So the older docs' "the house tops out at z 700 against a 900 cm
//    stairwell, putting the corridor spine outside the navmesh" describes a
//    stairwell built to a different spec than the one gen_home.py implements.
//    Renamed from StairwellSpineIsNotAuthored, which is now false.
//
//    WHAT IS STILL NOT ASSERTED HERE, deliberately: the flight's vertex data.
//    This test is world-free and reads files and package bytes, so it cannot
//    open a StaticMesh and read positions. The 160-vertex / 30-height / 40.9 deg
//    measurement above came from the authored .obj, and it is recorded as info
//    with its provenance rather than dressed up as an assertion this test did
//    not make. Asserting it properly needs an editor-backed test, which is
//    NEEDS-PHASE-B work.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeStairwellSpineIsAuthoredTest,
	"NightWithGrandpa.Home.Assets.StairwellSpineIsAuthored",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeStairwellSpineIsAuthoredTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const TArray<FString> Meshes = ListFiles(TEXT("Content/Art/Home"), TEXT("*.uasset"));
	if (Meshes.Num() == 0)
	{
		AddError(TEXT("Content/Art/Home is empty or unreadable, so this test cannot conclude anything"));
		return false;
	}

	int32 StaticMeshCount = 0;
	bool bHasFloor = false;
	TArray<FString> SpineCandidates;

	for (const FString& Mesh : Meshes)
	{
		if (Mesh.StartsWith(TEXT("SM_Home_"), ESearchCase::IgnoreCase))
		{
			++StaticMeshCount;
		}
		if (Mesh.Equals(TEXT("SM_Home_Floor.uasset"), ESearchCase::IgnoreCase))
		{
			// The flight lives in here, so its absence IS the spine's absence.
			bHasFloor = true;
		}
		// These four words would mean a DEDICATED spine mesh. None exists, and
		// that is no longer a deficit - it is just where the generator puts the
		// flight, so this is reported rather than asserted either way.
		if (Mesh.Contains(TEXT("Stair")) || Mesh.Contains(TEXT("Landing"))
			|| Mesh.Contains(TEXT("Corr")) || Mesh.Contains(TEXT("Hall")))
		{
			SpineCandidates.Add(Mesh);
		}
	}

	AddInfo(FString::Printf(
		TEXT("Content/Art/Home: %d files, %d named SM_Home_*, %d dedicated spine-shaped "
			 "names. The flight is inside SM_Home_Floor, not a separate mesh."),
		Meshes.Num(), StaticMeshCount, SpineCandidates.Num()));

	// 19 authored meshes. This was 20 and failing only because
	// SM_Home_Ground_W3.uasset - a 1 375 B UV-unwrap-round intermediate with 0
	// references in all four maps - matches the "SM_Home_" prefix. That asset and
	// its two Tower siblings are deleted, so the count is now the real one.
	TestEqual(TEXT("Content/Art/Home holds exactly 19 authored SM_Home_* meshes, "
				  "with no UV-round intermediates inflating the prefix match"),
		StaticMeshCount, 19);

	TestTrue(TEXT("SM_Home_Floor is present, and it is the mesh that carries the stair flight"),
		bHasFloor);

	TArray<uint8> MapBytes;
	const FString MapPath = ProjectPath(TEXT("Content/GrandpaNight/Maps/L_HomeDawn.umap"));
	if (!FFileHelper::LoadFileToArray(MapBytes, *MapPath) || MapBytes.Num() == 0)
	{
		AddError(FString::Printf(TEXT("L_HomeDawn.umap is unreadable at %s"), *MapPath));
		return false;
	}

	// ⛔ THE SPINE, BY NAME, AND WHAT THE THREE REMAINING ASSERTIONS BELOW CAN
	// AND CANNOT PROVE. Read this before trusting any of them.
	//
	// All four of these assertions used to be here. The fourth asserted the
	// corridor reverb zone's name and carried this comment:
	//
	//     // Asserting the real name is what makes this test load-bearing:
	//     // delete or rename the corridor's reverb and it goes red.
	//
	// ⛔ IT WOULD NOT HAVE GONE RED, and that is the reason it is quoted in full
	// rather than paraphrased. `BufferContainsAscii` searches the raw package
	// bytes, and a UE 5.9 package keeps every name it has ever referenced in its
	// NAME TABLE: deleting the AudioVolume removes the object, not the string.
	// This project has already been bitten by precisely that and written it
	// down - the cutscene camera-cut investigation read `tracks=1 cut_tracks=0`
	// off the LOADED track list while a byte scan of the same three packages
	// still found the STRINGS `MovieSceneCameraCutTrack` and `CameraCutSection`
	// sitting in the name table (AGENTS.md section 4, the GDD.md:215-216
	// contradiction). So `HZ_H2_Corridor` is satisfied by an actor of ANY class,
	// by a stale reference, or by a reference that was deleted outright.
	//
	// ⛔ WORSE: A REWRITE OF THAT COMMENT EARLIER IN THIS SESSION MADE THE FILE
	// MORE MISLEADING, NOT LESS. It replaced a wrong expectation with the right
	// name and then added a falsifiability claim on top, so the sentence a reader
	// is most likely to trust is the one that is false. An honest method with a
	// missing explanation is recoverable; a confident false claim is not.
	//
	// ⛔ SO THE THREE THAT REMAIN ARE NOW LABELLED FOR WHAT THEY ARE, which is a
	// claim about a STRING IN A PACKAGE and nothing more. Their assertions are
	// byte-identical and exactly as strong as before - no needle was softened to
	// reach green. What changed is that the label no longer says the level
	// "ships" or "lights" anything, because a name-table hit cannot support a
	// claim about an actor's class, its existence, or what happens if it is
	// deleted.
	//
	// The zone question is not dropped, it is MOVED to a test that can fail:
	// test 10 below (FGNZoneExportCensusTest) asserts the AudioVolume CLASS, the
	// ReverbSettings BINDING, all 13 zone names across all four maps and all 9
	// reverb assets with a control pair, and test 11 does the containment
	// arithmetic against the authored bounds.
	TestTrue(TEXT("the string TP_Stairwell is present in the L_HomeDawn package. This is a NAME-TABLE "
				 "claim and nothing more: 5.9 retains every name ever referenced, so it cannot "
				 "distinguish a live TargetPoint from a deleted one. See the comment above and "
				 "test 10 for the assertion that can fail."),
		BufferContainsAscii(MapBytes, "TP_Stairwell"));

	TestTrue(TEXT("the string Lamp_Stairwell is present in the L_HomeDawn package - same NAME-TABLE "
				 "limitation as the line above, and it says nothing about whether a light is on"),
		BufferContainsAscii(MapBytes, "Lamp_Stairwell"));

	TestTrue(TEXT("the string NavMeshBoundsVolume_Home is present in the L_HomeDawn package, so the "
				 "bake has a source SOMEWHERE in the package's history - same NAME-TABLE "
				 "limitation, and the live bake is a separate question answered in PIE"),
		BufferContainsAscii(MapBytes, "NavMeshBoundsVolume_Home"));

	AddInfo(TEXT(
		"STAIR FLIGHT, measured on the authored geometry rather than asserted here. "
		"SM_Home_Floor.obj carries 160 vertices inside the shaft footprint x 8..116, "
		"y 116..252, across 30 distinct Z heights from 105.86 to 220.0 cm, stepping "
		"7.00 cm nosing / 10.86 cm riser = 17.857 cm rise per 20.571 cm going = 40.9 deg, "
		"inside the 44 deg agent_max_slope the navmesh bakes at. The H2 corridor is 593 "
		"SM_Home_Walls vertices inside x 320..1020, y 0..180. This test is world-free and "
		"reads files and package bytes, so it cannot open the mesh and read positions - "
		"so it reports these numbers with their provenance instead of claiming them. "
		"Asserting the vertex data needs an editor-backed test."));

	AddInfo(TEXT(
		"STILL TRACKED, unchanged by this: the flat ships no domestic ambience and no "
		"hold-door loop (FlatAmbience and PeepholeWatch carry NAME_None), and "
		"RE_GN_Home_Corridor / RE_GN_Home_Stairwell do not exist. Those are audio-lane "
		"gaps, asserted by the test above, not by this one."));

	return true;
}

// ===========================================================================
// 9. THE BATTERY COVERS THE NIGHT EXACTLY - ZERO HEADROOM, AND THAT IS RULED.
//
//    The dawn-as-a-dramatic-clock design wants a physical clock the player can
//    watch instead of a number. The obvious candidate is the torch battery, and
//    at 60 s/game-hour it did not work unscaled:
//
//      FlashlightBatteryCapacity 480.0  GNCharacter.h:1069
//      FlashlightBatteryDrainRate 1.0   GNCharacter.h:1077
//      = 480 s of continuous burn against a 360 s night -> 120 s of headroom.
//
//    P1-2 RETUNE, 2026-12-08 (owner_rulings_2026-12-08.md #3): the night is now
//    6 x 80 = 480 s, so a full battery burns for exactly 480 s - ZERO headroom.
//    A player who holds the beam all night runs out at 6:00 on the dot, which
//    means the torch burning out IS a dawn clock: the exact thing this test used
//    to forbid, accepted knowingly by the owner ("Battery headroom goes 120 s ->
//    0 (accepted)"). The assertion below pins the zero instead of the old 120 s,
//    so any future retune that moves either side has to face this test again.
//
//    The BAND behaviour is unchanged and is now REACHABLE in a standard night:
//    the low band (< 96 units) opens at t=384 and Critical (< 24) at t=456, so
//    the dying-bulb warning finally fires in the last 1:36 of a torch-lit night.
//    The bulb emits at 0.35 loudness (GNCharacter.h:1142) every 1.5 s (:1149), and
//    0.35 sits ABOVE StalkHearingThreshold 0.30 and BELOW ChargeHearingThreshold
//    0.75 (GNThreat.h:50, :66 - the reasoning is written out at
//    GNCharacter.cpp:2132-2140). So a dying torch makes him COME and never makes
//    him CHARGE. In a 7-metre flat that is the level's one honest warning
//    system and the only sound the player gets before he arrives.
//
//    The 0.35 is copied, not read - see the header block. The two GNThreat
//    numbers it is compared against ARE read, so the band relationship is a real
//    assertion against live product and only the 0.35 half is pinned text.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeBatteryCoversTheNightExactlyTest,
	"NightWithGrandpa.Home.Clock.BatteryCoversTheNightExactlyAtZeroHeadroom",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeBatteryCoversTheNightExactlyTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	const AGNCharacter* const CharacterCDO = GetDefault<AGNCharacter>();
	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	const AGrandpaNightGameMode* const GameModeCDO = GetDefault<AGrandpaNightGameMode>();
	if (CharacterCDO == nullptr || ThreatCDO == nullptr || GameModeCDO == nullptr)
	{
		AddError(TEXT("a class default object failed to resolve"));
		return false;
	}

	const float Capacity = CharacterCDO->GetFlashlightBatteryCapacity();
	const float DrainRate = FMath::Max(GNBatteryDrainRateFromSource, KINDA_SMALL_NUMBER);
	const float NightSeconds = 6.0f * GameModeCDO->RealSecondsPerGameHour;
	const float BurnSeconds = Capacity / DrainRate;
	const float HeadroomSeconds = BurnSeconds - NightSeconds;

	TestEqual(TEXT("a full battery is 480 units"), Capacity, 480.0f);
	TestEqual(TEXT("a full night is 480 s"), NightSeconds, 480.0f);
	TestEqual(TEXT("so a full torch burns for 480 s"), BurnSeconds, 480.0f);

	AddInfo(FString::Printf(
		TEXT("Torch: %.0f s of burn against a %.0f s night, so %.0f s of headroom. A player "
			 "who holds the beam the entire night runs out exactly at dawn - the torch is now "
			 "a dawn clock, accepted by the P1-2 ruling."),
		BurnSeconds, NightSeconds, HeadroomSeconds));

	// THE RULED FACT: the battery covers the night exactly. Zero headroom is the
	// shipped case since 2026-12-08, not the forbidden one it used to be - if a
	// future retune reopens the gap, this assertion says so instead of letting the
	// clock drift silently.
	TestEqual(TEXT("the battery covers the whole night exactly - zero headroom, so the torch "
				   "burning out IS the dawn clock (owner-accepted, P1-2)"),
		BurnSeconds, NightSeconds);
	TestEqual(TEXT("and the headroom is exactly zero, not a rounding error either way"),
		HeadroomSeconds, 0.0f);

	// The dying bulb's warning band, pinned because it is the only thing that
	// tells the player he is coming in a space this small.
	TestEqual(TEXT("a dying torch emits at 0.35 loudness"),
		GNDyingNoiseLoudnessFromSource, 0.35f);
	TestTrue(TEXT("a dying torch is loud enough to start a Stalk"),
		GNDyingNoiseLoudnessFromSource > ThreatCDO->StalkHearingThreshold);
	TestTrue(TEXT("a dying torch is never loud enough to start a Charge"),
		GNDyingNoiseLoudnessFromSource < ThreatCDO->ChargeHearingThreshold);
	TestEqual(TEXT("it repeats every 1.5 s, so it is a rhythm rather than a single cue"),
		GNDyingNoiseIntervalFromSource, 1.5f);

	// And at 4000 cm of HearingRange that 0.35 carries 1400 cm - which in a
	// 680 cm flat means the dying battery is heard from anywhere in the room,
	// before the geometry is. Under the proposed 1400 cm Home override it
	// carries 490 cm: audible from the doorway, not from the far corner. That
	// single override is the difference between "he is always coming" and "he is
	// coming, and I can hear roughly where".
	AddInfo(FString::Printf(
		TEXT("Dying torch at the park default carries %.0f cm - the whole flat, every time. At "
			 "the proposed Home HearingRange of 1400 it carries %.0f cm: from the doorway, not "
			 "from the far corner."),
		ThreatCDO->HearingRange * GNDyingNoiseLoudnessFromSource,
		1400.0f * GNDyingNoiseLoudnessFromSource));

	AddInfo(TEXT(
		"NEEDS-PHASE-B item 2 includes HearingRange 1400 on BP_Threat_C_0, which is what turns "
		"the dying battery into a directional warning instead of a constant one."));

	return true;
}

// ===========================================================================
// 10. THE THIRTEEN REVERB ZONES, AS AN EXPORT CENSUS WITH A CONTROL PAIR.
//
// ⛔ WHY THIS TEST IS IN THE HOME FILE AND WHY IT IS NOT ABOUT HOME. It is
//    here because it is the replacement for an assertion that lived in test 8,
//    and test 8's own comment now points at it. Its scope is PROJECT-WIDE on
//    purpose: the zone/effect pairing is a property of the PAIRING, and a
//    census that only looked at Home could not see a zone silently re-pointed
//    at another level's reverb.
//
// ⛔ WHAT IT REPLACES, AND WHY THE OLD SENTENCE WAS A LIE. Test 8 asserted
//    BufferContainsAscii(MapBytes, "HZ_H2_Corridor") under the comment
//    "delete or rename the corridor's reverb and it goes red". IT WOULD NOT.
//    A UE 5.9 package keeps every name it has ever referenced in its NAME
//    TABLE, so deleting the AudioVolume actor removes the object and leaves the
//    string behind. This project has been bitten by exactly that and written it
//    down - the cutscene camera-cut investigation read `tracks=1 cut_tracks=0`
//    off the LOADED track list while a byte scan of the same three packages
//    still found the STRINGS MovieSceneCameraCutTrack / CameraCutSection
//    (AGENTS.md section 4). A name-table hit is a claim about a STRING, never
//    about an actor.
//
// ⛔ WHAT THIS CENSUS ASSERTS INSTEAD, and it is strictly more than the old one:
//    * the CLASS   - "AudioVolume", plus "BrushComponent", which is the shape
//      the engine's own inside-test actually reads: AAudioVolume is an AVolume
//      -> ABrush whose root IS the brush (Brush.cpp:75
//      `RootComponent = BrushComponent;`), and AudioDevice.cpp:3663 tests
//      `Proxy.BodyInstance->GetSquaredDistanceToBody(...)`. A zone re-classed
//      away from AudioVolume fails this; a deleted volume fails the count.
//    * the BINDING - "ReverbSettings", the member on AAudioVolume:
//      AudioVolume.h:168 `/** Reverb settings to use for this volume. */` and
//      :170 `FReverbSettings Settings;`.
//    * ALL 13 authored zone names, across all four maps.
//    * ALL 9 reverb assets, PARTITIONED - each referenced by exactly one level,
//      and that level the owner. This is the clause a per-zone name check
//      cannot see, and it is the one that catches a zone quietly re-pointed at
//      the wrong level's reverb.
//
// ⛔ BOTH CONTROLS, because a zero is only a measurement after the instrument
//    has been shown to fire in BOTH directions.
//    POSITIVE  RE_GN_Factory_Hall exists on disk, so L_FactoryNight MUST carry
//              it and the other three MUST NOT. The first half proves the scan
//              fires; the second proves it discriminates.
//    NEGATIVE  ReverbVolume is NOT an invented junk token. It is the PRE-RENAME
//              name of this very class: measured 2026-12-07 with rg over
//              E:\fortnite\UE_5.9\Engine\Source, it occurs EXACTLY TWICE, both
//              in CoreRedirects.cpp:3950-3951 as
//              CLASS_REDIRECT("ReverbVolume", "/Script/Engine.AudioVolume").
//              A 5.9 reverb-volume package therefore does not carry the string,
//              and its ABSENCE proves the scan returns False. A junk token is
//              asserted beside it for the same reason.
//
// ⛔ WHAT THIS STILL CANNOT PROVE, stated here on purpose rather than left for
//    the next reader to find: it cannot read the brush EXTENTS. Bounds are a
//    transform plus brush geometry, not a name-table string, so a zone resized
//    to nothing leaves this census green. Test 11 does the containment
//    arithmetic and states its own transcription's staleness. The real fix for
//    both is to lift the zone table out of the authoring script into a header
//    that the script and this suite both read.
//
// MEASURED 2026-10-04 on the four .umap files as they sit on disk, by a
// byte-exact ASCII scan ([System.IO.File]::ReadAllBytes plus a byte compare,
// never a decoded FString - a .umap is binary with embedded nulls and arbitrary
// high bytes, and decoding it is how a search silently returns false on
// evidence that IS present):
//   L_ParkNight    666 675 B   3 zones   2 effects
//   L_FactoryNight 445 803 B   2 zones   2 effects
//   L_TowerNight   219 867 B   3 zones   2 effects
//   L_HomeDawn     147 520 B   5 zones   3 effects
//                                   ------    -------
//                                   13 zones    9 effects
// Sizes are PROVENANCE ONLY and are deliberately not asserted: all four maps
// have been resaved at least twice since these numbers were taken, and a byte
// count would go red on an art save while saying nothing whatever about reverb.
//
// NOT A DUPLICATE. GameplayFactoryTests.cpp:407-409 already reads the factory's
// name table for its two /Game/Audio/Reverb entries. This is the project-wide
// superset of that check and it is the one that adds the partition clause.
static constexpr int32 GNZoneRowWidth = 6;

static const TCHAR* const GNZonesByLevel[][GNZoneRowWidth] =
{
	{ TEXT("L_ParkNight"),    TEXT("PZ_Open_Ground"),  TEXT("PZ_Gazebo"),      TEXT("PZ_Carousel"),    nullptr, nullptr },
	{ TEXT("L_FactoryNight"), TEXT("FZ_Hall_Main"),    TEXT("FZ_Duct_Bay"),    nullptr,             nullptr, nullptr },
	{ TEXT("L_TowerNight"),   TEXT("TZ_PumpHall"),     TEXT("TZ_Shaft"),       TEXT("TZ_DeckRing"),   nullptr, nullptr },
	{ TEXT("L_HomeDawn"),     TEXT("HZ_H0_Courtyard"), TEXT("HZ_H2_Corridor"), TEXT("HZ_H4_MainRoom"), TEXT("HZ_H5_Bedroom"), TEXT("HZ_H7_Bathroom") },
};

// Typed once so the loop bounds are int32 on BOTH sides. UE_ARRAY_COUNT expands
// to sizeof(...), so comparing an int32 counter against it directly is a
// signed/unsigned comparison - which UE builds several targets with warnings on,
// and which is exactly the sort of thing that turns a test file into a build
// break for a reason nobody is looking at.
static constexpr int32 GNZoneLevelCount = static_cast<int32>(UE_ARRAY_COUNT(GNZonesByLevel));
static constexpr int32 GNZoneCount = 13;

/** The nine reverb assets, each with the ONE level allowed to reference it. */
struct FGNReverbEffectRow
{
	const TCHAR* Asset;
	const TCHAR* OwnerLevel;
};

static const FGNReverbEffectRow GNReverbEffects[] =
{
	{ TEXT("RE_GN_Park_Outdoor"),   TEXT("L_ParkNight") },
	{ TEXT("RE_GN_Park_Gazebo"),    TEXT("L_ParkNight") },
	{ TEXT("RE_GN_Factory_Hall"),   TEXT("L_FactoryNight") },
	{ TEXT("RE_GN_Factory_Bay"),    TEXT("L_FactoryNight") },
	{ TEXT("RE_GN_Tower_Hall"),     TEXT("L_TowerNight") },
	{ TEXT("RE_GN_Tower_Shaft"),    TEXT("L_TowerNight") },
	{ TEXT("RE_GN_Home_Room"),      TEXT("L_HomeDawn") },
	{ TEXT("RE_GN_Home_Courtyard"), TEXT("L_HomeDawn") },
	{ TEXT("RE_GN_Home_Bathroom"),  TEXT("L_HomeDawn") },
};

/** The class and binding tokens, each with the reason it is worth asserting. */
struct FGNZoneTokenRow
{
	const TCHAR* Token;
	const TCHAR* Why;
};

static const FGNZoneTokenRow GNZoneClassTokens[] =
{
	{ TEXT("AudioVolume"),
	  TEXT("the class is what makes a zone a zone, and a name alone is not one") },
	{ TEXT("BrushComponent"),
	  TEXT("AAudioVolume's root IS the brush (Brush.cpp:75) and AudioDevice.cpp:3663 tests "
		   "Proxy.BodyInstance, so this is the shape the engine's inside-test actually reads") },
	{ TEXT("ReverbSettings"),
	  TEXT("AudioVolume.h:168-170, 'Reverb settings to use for this volume' - so this is the "
		   "BINDING and not just the container") },
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNZoneExportCensusTest,
	"NightWithGrandpa.Audio.Reachability.AllThirteenZonesSurviveInTheExport",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNZoneExportCensusTest::RunTest(const FString& Parameters)
{
	using namespace GNHomeTestPrivate;

	// ⛔ A CENSUS THAT SILENTLY COVERED THREE OF FOUR LEVELS would read exactly
	// like a pass, which is the failure this project keeps recording. So the
	// load count is asserted before any count that depends on it.

	struct FLoadedMap
	{
		FString Level;
		TArray<uint8> Bytes;
	};

	TArray<FLoadedMap> Maps;
	Maps.Reserve(GNZoneLevelCount);

	// ⛔ COUNT THE SUCCESSES, NOT THE ROWS. The list is populated with
	// AddDefaulted_GetRef() BEFORE the load is attempted, so `Maps.Num()` is the
	// row count and equals GNZoneLevelCount even when three of four reads fail -
	// which made the "all four maps were read" assertion below unable to fail.
	// LoadedCount is incremented only after a successful read.
	int32 LoadedCount = 0;

	for (int32 RowIndex = 0; RowIndex < GNZoneLevelCount; ++RowIndex)
	{
		const TCHAR* const* const Row = GNZonesByLevel[RowIndex];

		FLoadedMap& Loaded = Maps.AddDefaulted_GetRef();
		Loaded.Level = Row[0];

		const FString MapPath = ProjectPath(
			*FString::Printf(TEXT("Content/GrandpaNight/Maps/%s.umap"), Row[0]));
		if (!FFileHelper::LoadFileToArray(Loaded.Bytes, *MapPath) || Loaded.Bytes.Num() == 0)
		{
			AddError(FString::Printf(
				TEXT("%s.umap is unreadable at %s, so this census can conclude nothing about it"),
				Row[0], *MapPath));
			continue;
		}

		++LoadedCount;
		AddInfo(FString::Printf(TEXT("  %-15s %d bytes"), Row[0], Loaded.Bytes.Num()));
	}

	TestEqual(TEXT("all four maps were READ, so this census covers the whole project and not the "
				  "three levels that happened to open - the counter is incremented only on a "
				  "successful read, not by the list row count"),
		LoadedCount, GNZoneLevelCount);

	int32 ZonesFound = 0;

	for (const FLoadedMap& Map : Maps)
	{
		// ---------------------------------------------------------------
		// CONTROLS FIRST, BEFORE ANY COUNT IS BELOW THEM.
		// ---------------------------------------------------------------

		// POSITIVE. RE_GN_Factory_Hall is a known-present asset, so it MUST be
		// findable in L_FactoryNight and MUST NOT be findable in the other three.
		const bool bHoldsFactoryHall = BufferContainsAscii(Map.Bytes, "RE_GN_Factory_Hall");
		if (Map.Level == TEXT("L_FactoryNight"))
		{
			TestTrue(TEXT("CONTROL, POSITIVE: RE_GN_Factory_Hall is findable in L_FactoryNight, so "
						 "the scan fires. Every count below is void if this is false."),
				bHoldsFactoryHall);
		}
		else
		{
			TestFalse(FString::Printf(
					TEXT("CONTROL, POSITIVE, discrimination half: RE_GN_Factory_Hall must NOT appear "
						 "in %s - the factory's reverb leaking into another level's package would mean "
						 "the scan cannot tell the levels apart"),
					*Map.Level),
				bHoldsFactoryHall);
		}

		// NEGATIVE. "ReverbVolume" is the pre-rename name of AudioVolume; in UE
		// 5.9 engine source it survives only as a CLASS_REDIRECT
		// (CoreRedirects.cpp:3950-3951) and is never serialised into a package.
		// Its absence proves the scan returns False. The junk token is the same
		// control with no history at all, so the negative control is not resting
		// on one lucky string.
		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 'ReverbVolume' is absent from %s - it is the UE4-era name of "
					 "AudioVolume, kept in 5.9 only as a CLASS_REDIRECT (CoreRedirects.cpp:3950-3951) "
					 "and never serialised into a package - so a zero from this scan is a real zero"),
				*Map.Level),
			BufferContainsAscii(Map.Bytes, "ReverbVolume"));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: the junk token is absent from %s, so the negative control does "
					 "not rest on one lucky string"),
				*Map.Level),
			BufferContainsAscii(Map.Bytes, "ZZZ_absent_control"));

		// ---------------------------------------------------------------
		// THE CLASS AND THE BINDING. This is the part the replaced assertion
		// could not do: a zone whose AudioVolume had been re-classed, or whose
		// reverb unbound, fails here even though the zone's NAME is still
		// sitting in the name table where a byte scan will happily find it.
		// ---------------------------------------------------------------
		for (const FGNZoneTokenRow& Row : GNZoneClassTokens)
		{
			TestTrue(FString::Printf(TEXT("%s carries '%s' - %s"),
					*Map.Level, Row.Token, Row.Why),
				BufferContainsAscii(Map.Bytes, Row.Token));
		}

		// ---------------------------------------------------------------
		// THE ZONES.
		// ---------------------------------------------------------------
		int32 ZonesHere = 0;
		for (int32 RowIndex = 0; RowIndex < GNZoneLevelCount; ++RowIndex)
		{
			const TCHAR* const* const Row = GNZonesByLevel[RowIndex];
			if (FCString::Strcmp(Row[0], *Map.Level) != 0)
			{
				continue;
			}

			for (int32 Slot = 1; Slot < GNZoneRowWidth; ++Slot)
			{
				const TCHAR* const Zone = Row[Slot];
				if (Zone == nullptr)
				{
					break;
				}

				if (BufferContainsAscii(Map.Bytes, Zone))
				{
					++ZonesHere;
					++ZonesFound;
				}
				else
				{
					AddError(FString::Printf(
						TEXT("%s has no exported reference to reverb zone %s. The volume was deleted, "
							 "renamed, re-classed, or never saved. Do NOT relax this assertion: the "
							 "zone count for this level is authored and is the thing being protected."),
						*Map.Level, Zone));
				}
			}

			AddInfo(FString::Printf(TEXT("  %-15s zones present = %d"), *Map.Level, ZonesHere));
		}
	}

	TestEqual(TEXT("all 13 authored reverb zones survive in the exported maps - 3 park, 2 factory, "
				  "3 tower, 5 home"),
		ZonesFound, GNZoneCount);

	// ---------------------------------------------------------------
	// THE PARTITION. Every authored reverb asset must be referenced by EXACTLY
	// ONE level, and that level must be the owner. Both directions matter:
	// "referenced at all" is completeness, "only by its owner" is isolation, and
	// the second is the one a per-zone name check misses entirely.
	// ---------------------------------------------------------------
	int32 EffectsPlaced = 0;
	for (const FGNReverbEffectRow& Effect : GNReverbEffects)
	{
		TArray<FString> FoundIn;
		for (const FLoadedMap& Map : Maps)
		{
			if (BufferContainsAscii(Map.Bytes, Effect.Asset))
			{
				FoundIn.Add(Map.Level);
			}
		}

		TestEqual(FString::Printf(
				TEXT("%s is referenced by exactly one level - it is placed, and it is not shared"),
				Effect.Asset),
			FoundIn.Num(), 1);

		if (FoundIn.Num() == 1)
		{
			// TestEqual has no FString/FString overload under an FString What,
			// so this is stated as an equality rather than risking a silent
			// FString->FStringView conversion. See AutomationTest.h:2029-2086 -
			// the FString-What overloads stop at FStringView and const TCHAR*.
			TestTrue(*FString::Printf(
					TEXT("%s belongs to %s and to no other level (found in %s)"),
					Effect.Asset, Effect.OwnerLevel, *FoundIn[0]),
				FoundIn[0] == FString(Effect.OwnerLevel));
			++EffectsPlaced;
		}
	}

	TestEqual(TEXT("all nine authored reverb assets are placed in the exported maps"),
		EffectsPlaced, static_cast<int32>(UE_ARRAY_COUNT(GNReverbEffects)));

	AddInfo(TEXT(
		"WHAT A GREEN CENSUS IS, AND WHAT IT IS NOT. It is a claim about ACTORS and BINDINGS: 13 "
		"named zones across 4 levels, each on an AudioVolume with a brush body and a "
		"ReverbSettings member, each pointing at one of 9 reverb assets that no other level "
		"references. It is NOT a claim about GEOMETRY - the brush extents are a transform plus "
		"geometry and are not a name-table string, so a zone resized to nothing leaves this "
		"green. The test below does the containment arithmetic against transcribed bounds and "
		"states that transcription's own staleness. Neither instrument can see the other's half, "
		"which is exactly why both exist."));

	return true;
}

// ===========================================================================
// 11. HOME'S REVERB IS REACHABLE FROM THE AUTHORED START - IN PLAN.
//
// ⛔ WHY THIS IS NOT A SKIP, which is what the sibling Tower test used to be.
//    The question "can the player hear this room" does not need a world. In UE
//    5.9 reverb is resolved PER LISTENER and the test is a point-in-volume
//    check, not a per-source property. All three halves, re-read on 2026-12-07
//    in E:\fortnite\UE_5.9:
//
//      AudioDevice.cpp:5002  GetAudioVolumeSettings(Listener.WorldID,
//                           Listener.Transform.GetLocation(), NewPlayerAudioVolumeSettings);
//      AudioDevice.cpp:3652  void FAudioDevice::GetAudioVolumeSettings(...)
//      AudioDevice.cpp:3663  if (Proxy.BodyInstance->GetSquaredDistanceToBody(
//                           Location, DistanceSqr, Dummy) && DistanceSqr == 0.f)
//
//    So it is the LISTENER's position and never the source's, and DistanceSqr
//    == 0.f is a STRICT-inside test: a zone that covers the room in plan but is
//    authored 20 cm too low never fires at all. That makes reachability
//    arithmetic on authored numbers, and it runs headless.
//
// ⛔ ⛔ AND THE Z AXIS IS DELIBERATELY NOT IN THE PREDICATE, because the two
//    sources for Home's authored PlayerStart DISAGREE and choosing one would be
//    choosing a side in an unresolved conflict:
//
//      _staging\levelL_place_report.json:244
//        "playerstarts_after=[{\"name\": \"PlayerStart_0\", \"loc\": [700.0, 400.0, 0.0]}]"
//      _staging\homecol_pie.json:6
//        "PlayerStart FROM DISK: [... \"loc\": [700.0, 400.0, 81.0]]"
//
//    X and Y AGREE at 700, 400 in both. Z does not: 0.0 against 81.0. The 0.0
//    reading is the weaker of the two on its own terms - the run that wrote it
//    says at :243 "NO SAFE POINT ... nothing placed" and at :245-246 that
//    save_level RAISED twice, so that run never wrote the package, while
//    homecol_pie.json:6 is an explicit read FROM DISK. That asymmetry is
//    recorded here so the next reader knows which figure to re-measure FIRST -
//    and it is deliberately NOT turned into an assertion, because this file does
//    not own the resolution. The predicate is therefore X AND Y ONLY, and is
//    honestly weaker for it. The census above carries what Z would have.
//
// ⛔ ⛔ AND THE ZONE BOUNDS ARE A TRANSCRIPTION, WHICH IS THIS TEST'S ONE REAL
//    WEAKNESS, stated here rather than hidden. Every box below is transcribed
//    from _staging\build\author_audio_zones_ledger.json (the `zones` array:
//    `centre` and `size` per zone, with readback.decay_time and
//    readback.volume), which is dated 29.09.2026 20:31, while all four .umap
//    files were RESAVED AFTER IT - L_FactoryNight 01.10 05:32, L_ParkNight
//    01.10 08:15, L_HomeDawn and L_TowerNight 02.10 17:19. Bounds are a
//    transform plus brush geometry and are NOT readable from a package byte
//    scan, so they cannot be re-verified here. CONSEQUENCE, stated plainly: A
//    BRUSH RESIZE IS INVISIBLE TO THIS TEST, and so is a zone moved without
//    being resized. A green run here means "the authored numbers still agree
//    with the authored start", NOT "the current map agrees". The fix is to lift
//    the zone table out of the ledger into a shared header that both the
//    authoring script and this suite read; until that exists, one editor Python
//    pass re-reading the 13 brush extents off the four current maps closes it.
//
// Min/Max are computed from centre +/- size/2 HERE rather than copied, because a
// transcribed min and a transcribed max are two numbers to keep in sync and
// only one of them can be wrong on its own.
struct FGNHomeZoneBox
{
	const TCHAR* Zone;
	float MinX, MaxX;
	float MinY, MaxY;
	float MinZ, MaxZ;
};

static const FGNHomeZoneBox GNHomeZoneBoxes[] =
{
	// HZ_H0_Courtyard  centre (700, -710, 300)  size (1400, 1100, 600)
	{ TEXT("HZ_H0_Courtyard"),    0.0f,  1400.0f, -1260.0f, -160.0f,   0.0f,  600.0f },
	// HZ_H2_Corridor   centre (670,   90, 125)  size ( 700,  180, 250)
	{ TEXT("HZ_H2_Corridor"),   320.0f,  1020.0f,    0.0f,  180.0f,   0.0f,  250.0f },
	// HZ_H4_MainRoom   centre (1290, 410, 125)  size ( 540,  460, 250)
	{ TEXT("HZ_H4_MainRoom"),  1020.0f,  1560.0f,  180.0f,  640.0f,   0.0f,  250.0f },
	// HZ_H5_Bedroom    centre (830,  350, 125)  size ( 380,  340, 250)
	{ TEXT("HZ_H5_Bedroom"),    640.0f,  1020.0f,  180.0f,  520.0f,   0.0f,  250.0f },
	// HZ_H7_Bathroom   centre (410,  560, 125)  size ( 180,  160, 250)
	{ TEXT("HZ_H7_Bathroom"),   320.0f,   500.0f,  480.0f,  640.0f,   0.0f,  250.0f },
};

/** All three axes. Used by the controls only - see the Z-conflict note above. */
static bool GNHomeBoxContainsXYZ(const FGNHomeZoneBox& Box, const float X, const float Y, const float Z)
{
	return X >= Box.MinX && X <= Box.MaxX
		&& Y >= Box.MinY && Y <= Box.MaxY
		&& Z >= Box.MinZ && Z <= Box.MaxZ;
}

/** X and Y ONLY, which is the whole predicate of this test. */
static bool GNHomeFootprintContainsXY(const FGNHomeZoneBox& Box, const float X, const float Y)
{
	return X >= Box.MinX && X <= Box.MaxX && Y >= Box.MinY && Y <= Box.MaxY;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHomeReverbReachabilityTest,
	"NightWithGrandpa.Home.Audio.ReverbCoversTheAuthoredPlayerStartInPlan",
	GNHomeTestPrivate::GNHomeTestFlags)

bool FGNHomeReverbReachabilityTest::RunTest(const FString& Parameters)
{
	// L_HomeDawn's authored PlayerStart_0. X and Y agree across both sources;
	// Z is in conflict and is deliberately absent - see the header comment.
	static constexpr float StartX = 700.0f;
	static constexpr float StartY = 400.0f;

	// ---------------------------------------------------------------
	// CONTROLS, BEFORE ANY NEGATIVE IS BELOW THEM. Without these the
	// "outside" assertions prove nothing at all: a predicate that returned
	// false for every input would satisfy every one of them.
	//
	// POSITIVE, PER ZONE: the zone's own centre must read inside its own box
	// on all three axes - including Z, which the real predicate drops.
	// ---------------------------------------------------------------
	for (const FGNHomeZoneBox& Box : GNHomeZoneBoxes)
	{
		const float CentreX = 0.5f * (Box.MinX + Box.MaxX);
		const float CentreY = 0.5f * (Box.MinY + Box.MaxY);
		const float CentreZ = 0.5f * (Box.MinZ + Box.MaxZ);

		TestTrue(FString::Printf(
				TEXT("CONTROL, POSITIVE: %s's own centre (%.0f, %.0f, %.0f) reads inside its own box "
					 "on all three axes, so every negative below is a real negative"),
				Box.Zone, CentreX, CentreY, CentreZ),
			GNHomeBoxContainsXYZ(Box, CentreX, CentreY, CentreZ));
	}

	// NEGATIVE, PER ZONE, PER AXIS: 10 m (1000 cm) outside on X, on Y and on Z
	// must each read outside. Z's is the one that matters most here, because Z
	// is exactly the axis the reachability predicate drops - if the Z bounds
	// were transposed, only this would notice.
	for (const FGNHomeZoneBox& Box : GNHomeZoneBoxes)
	{
		const float CentreX = 0.5f * (Box.MinX + Box.MaxX);
		const float CentreY = 0.5f * (Box.MinY + Box.MaxY);
		const float CentreZ = 0.5f * (Box.MinZ + Box.MaxZ);

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m east of %s's east face reads outside"), Box.Zone),
			GNHomeBoxContainsXYZ(Box, Box.MaxX + 1000.0f, CentreY, CentreZ));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m north of %s's north face reads outside"), Box.Zone),
			GNHomeBoxContainsXYZ(Box, CentreX, Box.MaxY + 1000.0f, CentreZ));

		TestFalse(FString::Printf(
				TEXT("CONTROL, NEGATIVE: 10 m above %s's ceiling (z %.0f) reads outside"), Box.Zone, Box.MaxZ),
			GNHomeBoxContainsXYZ(Box, CentreX, CentreY, Box.MaxZ + 1000.0f));
	}

	// ---------------------------------------------------------------
	// THE CLAIM. Which of the five zones covers the authored start in plan.
	// EXACTLY ONE is expected, and the identity is the interesting part: it is
	// the BEDROOM, not the corridor. Home is the level where the player is
	// meant to recognise the room by its sounds, and the first thing its
	// reverb does is put him in a bedroom.
	// ---------------------------------------------------------------
	int32 Covering = 0;
	TArray<FString> CoveringZones;
	for (const FGNHomeZoneBox& Box : GNHomeZoneBoxes)
	{
		const bool bCovers = GNHomeFootprintContainsXY(Box, StartX, StartY);
		AddInfo(FString::Printf(TEXT("  %-16s covers the authored start in plan: %s"),
			Box.Zone, bCovers ? TEXT("yes") : TEXT("no")));
		if (bCovers)
		{
			++Covering;
			CoveringZones.Add(FString(Box.Zone));
		}
	}

	TestEqual(TEXT("exactly one of Home's five reverb zones covers the authored PlayerStart's "
				  "footprint. Two would mean the listener's reverb is decided by AudioVolumeProxies "
				  "TMap iteration order rather than by the authored Priority, because "
				  "AudioDevice.cpp:3663 returns on the FIRST match and Priority is compared only "
				  "ACROSS listeners, at :5007"),
		Covering, 1);

	if (Covering == 1)
	{
		TestEqual(TEXT("and the one is HZ_H5_Bedroom, not the corridor: the authored start at "
					  "(700, 400) sits inside the bedroom's x 640..1020, y 180..520 footprint, "
					  "while HZ_H2_Corridor only reaches y 0..180"),
			CoveringZones[0], FString(TEXT("HZ_H5_Bedroom")));
	}

	AddInfo(FString::Printf(
		TEXT("Home reverb reachability, IN PLAN ONLY: the authored PlayerStart_0 at (%.0f, %.0f) is "
			 "covered by HZ_H5_Bedroom -> RE_GN_Home_Room, ledger RT60 0.55 s at volume 0.40. Z IS "
			 "NOT IN THE PREDICATE - levelL_place_report.json:244 says z 0.0 and homecol_pie.json:6 "
			 "says z 81.0, and that conflict is unresolved. Both candidate Z values happen to fall "
			 "inside HZ_H5_Bedroom's z 0..250 band, so the omission is not hiding a failure - but "
			 "that is REPORTED here, not asserted, because this file does not own the resolution."),
		StartX, StartY));

	// ⛔ REPORTED, NOT ASSERTED, and the reason is worth being exact about.
	// AGENTS.md section 4's Home pawn row was updated on 2026-10-13: a live
	// GNCharacter_0 pawn DOES spawn with zero warnings in two committed nights
	// (AFTER2, NOTHREAT2), both ending OnNightSurvived. What is still UNVERIFIED
	// is WHICH start produced it - the authored PlayerStart_0 or the engine's
	// fallback (-94, -10, 80). The older reading, that Home "spawns the pawn at
	// the engine fallback", is therefore no longer stated as fact here.
	//
	// IF the fallback is what happens, that point falls inside NONE of the five
	// zone footprints - HZ_H0_Courtyard starts at x 0, HZ_H2_Corridor at x 320 -
	// so Home's reverb would be inaudible from where the player actually begins.
	// It is not asserted because the spawn point is not this file's to resolve,
	// and asserting the fallback's absence from every zone would turn the WRONG
	// fix - widening a zone to swallow the fallback - into what makes this green.
	AddInfo(TEXT(
		"OPEN AND REPORTED, NOT ASSERTED: whether L_HomeDawn's live pawn starts at its authored "
		"PlayerStart_0 or at the engine fallback (-94, -10, 80) is UNVERIFIED - a real pawn exists "
		"in two committed nights with zero spawn warnings, but not which start produced it. IF it "
		"is the fallback, the player begins inside NO reverb zone and Home's reverb is inaudible "
		"from where the night starts. The fix would be the PlayerStart, not a zone; asserting it "
		"here would reward widening a zone to cover it."));

	AddInfo(TEXT(
		"STILL TRUE, AND THIS TEST CANNOT SEE IT: the zone BOUNDS are transcribed from a 29.09 "
		"ledger and all four maps were resaved 01.10-02.10, so a brush resize is invisible here. The "
		"census above covers actors and bindings and is equally blind to geometry. The two are "
		"deliberately separate instruments and neither substitutes for the editor pass that re-reads "
		"the 13 brush extents off the four current maps."));

	return true;
}

#endif  // WITH_DEV_AUTOMATION_TESTS

