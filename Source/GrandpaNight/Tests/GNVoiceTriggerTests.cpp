// Night with Grandpa — automation tests for the w14 voice-trigger layer.
//
// WHAT THIS FILE POLICES
// ----------------------
// The voice pack has 22 lines and, before this layer, 11 of them were
// unreachable: the play map authored a row for almost every line, but a row
// with no caller is a line nobody ever hears while every test stays green.
// The layer this file covers supplies callers — four level cues fired by the
// night clock, and three once-per-night latches (flashlight first use, sprint
// rising edge, carousel proximity) — and every one of them dispatches through
// UGNAudioPlayMap::FireBeat. No second audio system.
//
// WHY THE ASSERTIONS ARE SHAPED LIKE THIS
// ---------------------------------------
//   * The beat table exposes no row reader for its Voice column, so a row
//     silently repointed to Voice=None used to keep every "FireBeat returned
//     true" assertion green (FireBeat can return true off a music or SFX
//     layer). UGNAudioPlayMap::GetBeatVoiceId is the read seam that closes
//     that hole, and EveryLevelCueNamesARealLine is its first consumer.
//   * A table nobody calls is the exact failure this project keeps shipping
//     (built, correct, never invoked). DriverFiresEachRowOnce therefore drives
//     the REAL Tick, not CheckLevelVoiceCues directly, so deleting the Tick
//     call turns it red.
//   * The latch tests assert the DISPATCH COUNT, via the game mode's
//     observation counter, not the process log: the automation controller owns
//     log capture, and this project has already lost three tests to that.
//   * The double-ownership test reads the SHIPPED constants (ChaseMusicCue,
//     FlashlightCueBeat, RainCueBeat, CarouselCueBeat) rather than
//     transcribing them, so repointing a latch at a cutscene-owned line fails
//     here instead of silently cutting a delivered line mid-word.
//
// Every test carries a SABOTAGE RECIPE in its comment: the exact product line
// to revert so the assertion goes red. A test that cannot fail is not a test.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED 5.9 HEADER
// ---------------------------------------------------------
// AutomationTest.h:4773-4778 (IMPLEMENT_SIMPLE_AUTOMATION_TEST) carries two
// static_asserts: one application-context flag (:4601) and exactly one filter
// flag (:4602-4608). The flags below are the same pair GNChaseTests.cpp uses:
// EditorContext | CommandletContext | ProductFilter.
//
// THE WORLD FIXTURE is the one GNChaseTests.cpp and GNNThreatCollisionTests.cpp
// use, copied for the same reason all five world fixtures in this project are
// separate: a shared test-only world helper has no home outside Tests/, and
// this file must not edit a test file another lane owns.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNAudioPlayMap.h"
#include "GrandpaNightGameMode.h"
#include "GNCutsceneEndpoint.h"
#include "Character/GNCharacter.h"

// The friended accessor. FGNGameModeTestAccessor::Tick reaches the protected
// AGrandpaNightGameMode::Tick override, which is how the level-cue driver is
// exercised through the REAL frame path rather than through a direct call.
#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNVoiceTriggerTestPrivate
{
	static constexpr EAutomationTestFlags GNVoiceTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * A throwaway UWorld for the two tests that need a live game mode.
	 *
	 * The sequence is GNChaseTests.cpp's FScopedChaseWorld, which is itself the
	 * engine's own CQTest pattern (ActorTestSpawner.cpp:80-93):
	 * CreateWorld -> CreateNewWorldContext -> SetCurrentWorld ->
	 * InitializeActorsForPlay -> SetBegunPlay.
	 *
	 * SetBegunPlay is NOT optional. Actor.cpp:4546-4547 gates BeginPlay on
	 * World->HasBegunPlay(), and a hand-built world never gets it from
	 * InitializeActorsForPlay (which sets bActorsInitialized, not bBegunPlay).
	 * Without it a spawned game mode's BeginPlay never runs, NightLevelName is
	 * never resolved and the level-cue driver silently sees an empty level.
	 */
	struct FScopedVoiceTestWorld
	{
		explicit FScopedVoiceTestWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false, WorldName, GetTransientPackage());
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

		~FScopedVoiceTestWorld()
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

		FScopedVoiceTestWorld(const FScopedVoiceTestWorld&) = delete;
		FScopedVoiceTestWorld& operator=(const FScopedVoiceTestWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine is null in this process, or UWorld::CreateWorld refused)"),
				DebugName);
		}

		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	static FActorSpawnParameters VoiceSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	/** Skip loudly, never silently: returning true keeps the suite green so a
	 *  real regression is the only red, and the warning keeps "passed" and
	 *  "never checked" from looking identical in the report. */
	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}

	/** The nine voice keys carried by the three shipped cutscene assets, from
	 *  the design's §0 table (CS_01: grandpa_01/ignat_02/ignat_03/grandpa_02;
	 *  CS_02: ignat_05/ignat_08/grandpa_04; CS_03: grandma_03/grandpa_08). */
	static const EGNVoiceLineId GCutsceneKeys[] =
	{
		EGNVoiceLineId::Grandpa01, EGNVoiceLineId::Ignat02, EGNVoiceLineId::Ignat03,
		EGNVoiceLineId::Grandpa02, EGNVoiceLineId::Ignat05, EGNVoiceLineId::Ignat08,
		EGNVoiceLineId::Grandpa04, EGNVoiceLineId::Grandma03, EGNVoiceLineId::Grandpa08,
	};

	static bool IsCutsceneKey(EGNVoiceLineId Id)
	{
		for (const EGNVoiceLineId Key : GCutsceneKeys)
		{
			if (Key == Id)
			{
				return true;
			}
		}
		return false;
	}
}

// =========================================================================
// Phase 0 — the seam, and the predicate.
// =========================================================================

/**
 * Every level-cue row names a real voice line, and it is the line the design
 * assigns.
 *
 * Sabotage: in GNAudioPlayMap.cpp's GLevelCueTable, point the park row at
 * `EGNBeatCue::HoldBreath` (whose beat row carries Voice=None). Red: the row's
 * voice assertion, and the row identity assertion.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceEveryLevelCueNamesARealLineTest,
	"NightWithGrandpa.Voice.PlayMap.EveryLevelCueNamesARealLine",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceEveryLevelCueNamesARealLineTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTriggerTestPrivate;

	struct FExpectedCue
	{
		const TCHAR* Level;
		float AtSeconds;
		EGNBeatCue Beat;
		EGNVoiceLineId Voice;
	};

	// The design's §3.1 table, transcribed independently of the product table so
	// a repointed row fails here rather than agreeing with itself.
	static const FExpectedCue Expected[] =
	{
		{ TEXT("L_ParkNight"),    10.0f, EGNBeatCue::ParkOpening,        EGNVoiceLineId::Ignat01 },
		{ TEXT("L_FactoryNight"), 10.0f, EGNBeatCue::IgnatSmellsLeather, EGNVoiceLineId::Ignat10 },
		{ TEXT("L_FactoryNight"), 13.0f, EGNBeatCue::GrandpaInWorkshop,  EGNVoiceLineId::Grandpa07 },
		{ TEXT("L_TowerNight"),   10.0f, EGNBeatCue::HourZeroMark,       EGNVoiceLineId::Ignat03 },
	};

	const int32 ExpectedCount = UE_ARRAY_COUNT(Expected);
	if (!TestEqual(TEXT("the Phase-1 level-cue table has exactly four rows"),
		UGNAudioPlayMap::NumLevelCues(), ExpectedCount))
	{
		return false;
	}

	for (int32 Index = 0; Index < ExpectedCount; ++Index)
	{
		FGNLevelCueRow Row;
		if (!TestTrue(*FString::Printf(TEXT("row %d reads back"), Index),
			UGNAudioPlayMap::GetLevelCue(Index, Row)))
		{
			return false;
		}

		TestEqual(*FString::Printf(TEXT("row %d level"), Index),
			Row.Level.ToString(), FString(Expected[Index].Level));
		TestEqual(*FString::Printf(TEXT("row %d second"), Index),
			Row.AtSeconds, Expected[Index].AtSeconds);
		TestEqual(*FString::Printf(TEXT("row %d beat ordinal"), Index),
			static_cast<int32>(Row.Beat), static_cast<int32>(Expected[Index].Beat));

		const EGNVoiceLineId Voice = UGNAudioPlayMap::GetBeatVoiceId(Row.Beat);
		TestFalse(*FString::Printf(TEXT("row %d names a real voice line, not None"), Index),
			Voice == EGNVoiceLineId::None);
		TestEqual(*FString::Printf(TEXT("row %d carries the line the design assigns"), Index),
			static_cast<int32>(Voice), static_cast<int32>(Expected[Index].Voice));
	}

	// The out-of-range contract: false, and the out param is not written.
	FGNLevelCueRow Sentinel;
	Sentinel.AtSeconds = -1.0f;
	TestFalse(TEXT("index -1 is refused"), UGNAudioPlayMap::GetLevelCue(-1, Sentinel));
	TestFalse(TEXT("index NumLevelCues is refused"),
		UGNAudioPlayMap::GetLevelCue(UGNAudioPlayMap::NumLevelCues(), Sentinel));
	TestEqual(TEXT("a refused read does not write the out param"),
		Sentinel.AtSeconds, -1.0f);

	return true;
}

/**
 * One row per (Level, Beat), and ascending seconds within a level.
 *
 * Sabotage: duplicate the factory 10.0 row in GLevelCueTable (append
 * `{ FName(TEXT("L_FactoryNight")), 10.0f, EGNBeatCue::IgnatSmellsLeather }`).
 * Red: the duplicate check.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceLevelCueRowsAreUniqueAndSortedTest,
	"NightWithGrandpa.Voice.PlayMap.LevelCueRowsAreUniqueAndSorted",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceLevelCueRowsAreUniqueAndSortedTest::RunTest(const FString& Parameters)
{
	const int32 Count = UGNAudioPlayMap::NumLevelCues();
	TestTrue(TEXT("the table has rows to check"), Count > 0);

	for (int32 A = 0; A < Count; ++A)
	{
		FGNLevelCueRow RowA;
		if (!TestTrue(TEXT("row A reads back"), UGNAudioPlayMap::GetLevelCue(A, RowA)))
		{
			return false;
		}

		for (int32 B = A + 1; B < Count; ++B)
		{
			FGNLevelCueRow RowB;
			if (!TestTrue(TEXT("row B reads back"), UGNAudioPlayMap::GetLevelCue(B, RowB)))
			{
				return false;
			}

			if (RowA.Level == RowB.Level && RowA.Beat == RowB.Beat)
			{
				AddError(FString::Printf(
					TEXT("rows %d and %d are the same (level=%s, beat=%d): one row per (Level, Beat)"),
					A, B, *RowA.Level.ToString(), static_cast<int32>(RowA.Beat)));
			}

			if (RowA.Level == RowB.Level && RowB.AtSeconds < RowA.AtSeconds)
			{
				AddError(FString::Printf(
					TEXT("rows %d and %d are out of order within %s: %.1f s appears before %.1f s"),
					A, B, *RowA.Level.ToString(), RowA.AtSeconds, RowB.AtSeconds));
			}
		}
	}

	return true;
}

/**
 * The level-cue gate: the second is a floor and a cutscene is a veto.
 *
 * The four cases mirror GNHudWidgetTests.cpp's ShouldRevealObjective test,
 * because the predicate is deliberately the same shape.
 *
 * Sabotage: in UGNAudioPlayMap::ShouldFireLevelCue, delete the
 * `return !bCutscenePlaying;` clause and return true instead. Red: the
 * "at the second while a cutscene runs" case and the overrun case.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceShouldFireLevelCueTest,
	"NightWithGrandpa.Voice.PlayMap.ShouldFireLevelCue",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceShouldFireLevelCueTest::RunTest(const FString& Parameters)
{
	constexpr float AtSeconds = 10.0f;

	TestFalse(TEXT("before the second, no cutscene: not yet"),
		UGNAudioPlayMap::ShouldFireLevelCue(AtSeconds - 0.1f, AtSeconds, false));

	TestTrue(TEXT("at the second, no cutscene: fire"),
		UGNAudioPlayMap::ShouldFireLevelCue(AtSeconds, AtSeconds, false));

	TestFalse(TEXT("at the second, a cutscene running: veto — the line would replace the cutscene's own"),
		UGNAudioPlayMap::ShouldFireLevelCue(AtSeconds, AtSeconds, true));

	TestFalse(TEXT("a cutscene overrunning the second by 6 s still vetoes"),
		UGNAudioPlayMap::ShouldFireLevelCue(AtSeconds + 6.0f, AtSeconds, true));

	TestTrue(TEXT("past the second, cutscene over: fire"),
		UGNAudioPlayMap::ShouldFireLevelCue(AtSeconds + 0.1f, AtSeconds, false));

	return true;
}

// =========================================================================
// Phase 1 — the driver and the three latches.
// =========================================================================

/**
 * The level-cue driver fires each row exactly once, and the REAL Tick is what
 * drives it.
 *
 * Sabotage: delete `CheckLevelVoiceCues(NightLevelName);` from
 * AGrandpaNightGameMode::Tick. Red: every fire-count assertion here, because
 * this test never calls CheckLevelVoiceCues directly.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceLevelCueDriverTest,
	"NightWithGrandpa.Voice.LevelCue.DriverFiresEachRowOnce",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceLevelCueDriverTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTriggerTestPrivate;

	FScopedVoiceTestWorld World(TEXT("voice_level_cues"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	// --- the park: floor 10.0, fired once -----------------------------------
	{
		AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(VoiceSpawnParams());
		if (!TestNotNull(TEXT("a game mode spawns"), GameMode))
		{
			return false;
		}
		GameMode->NightLevelName = TEXT("L_ParkNight");

		GameMode->NightElapsedSeconds = 9.9f;
		FGNGameModeTestAccessor::Tick(*GameMode, 0.05f); // 9.95 — below the floor
		TestEqual(TEXT("9.95 s: ParkOpening has not fired"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::ParkOpening), 0);

		FGNGameModeTestAccessor::Tick(*GameMode, 0.05f); // 10.0 — the boundary
		TestEqual(TEXT("10.00 s: ParkOpening fired exactly once"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::ParkOpening), 1);

		FGNGameModeTestAccessor::Tick(*GameMode, 0.5f);
		TestEqual(TEXT("and the latch holds: still once at 10.5 s"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::ParkOpening), 1);
	}

	// --- the factory: two rows, 10.0 and 13.0 -------------------------------
	{
		AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(VoiceSpawnParams());
		if (!TestNotNull(TEXT("a second game mode spawns"), GameMode))
		{
			return false;
		}
		GameMode->NightLevelName = TEXT("L_FactoryNight");

		GameMode->NightElapsedSeconds = 9.99f;
		FGNGameModeTestAccessor::Tick(*GameMode, 0.02f); // 10.01
		TestEqual(TEXT("10.01 s: IgnatSmellsLeather fired once"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::IgnatSmellsLeather), 1);
		TestEqual(TEXT("10.01 s: GrandpaInWorkshop has NOT fired — its row is at 13.0"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::GrandpaInWorkshop), 0);

		GameMode->NightElapsedSeconds = 12.99f;
		FGNGameModeTestAccessor::Tick(*GameMode, 0.02f); // 13.01
		TestEqual(TEXT("13.01 s: GrandpaInWorkshop fired once"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::GrandpaInWorkshop), 1);
		TestEqual(TEXT("and the factory's first row did not fire a second time"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::IgnatSmellsLeather), 1);
	}

	// --- the tower: the no-cutscene fallback --------------------------------
	{
		AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(VoiceSpawnParams());
		if (!TestNotNull(TEXT("a third game mode spawns"), GameMode))
		{
			return false;
		}
		GameMode->NightLevelName = TEXT("L_TowerNight");

		GameMode->NightElapsedSeconds = 9.99f;
		FGNGameModeTestAccessor::Tick(*GameMode, 0.02f); // 10.01
		TestEqual(TEXT("10.01 s on the tower: HourZeroMark fired once"),
			GameMode->GetVoiceTriggerFireCount(EGNBeatCue::HourZeroMark), 1);
	}

	return true;
}

/**
 * The flashlight latch: the first ON of the night fires Ignat04 once.
 *
 * Sabotage: in AGrandpaNightGameMode::NotifyFlashlightToggled, delete
 * `&& !bFlashlightIntroFired` from the guard. Red: the second ON fires again
 * and the count reads 2.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceFlashlightFirstUseTest,
	"NightWithGrandpa.Voice.Flashlight.FirstUseFiresOnce",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceFlashlightFirstUseTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTriggerTestPrivate;

	FScopedVoiceTestWorld World(TEXT("voice_flashlight"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(VoiceSpawnParams());
	if (!TestNotNull(TEXT("a game mode spawns"), GameMode))
	{
		return false;
	}

	// The latch is tied to the line the design names. Read the shipped row, not
	// a transcription: FlashlightCueBeat is a named constant on the class.
	TestEqual(TEXT("the flashlight latch fires the row that carries Ignat04"),
		static_cast<int32>(UGNAudioPlayMap::GetBeatVoiceId(AGrandpaNightGameMode::FlashlightCueBeat)),
		static_cast<int32>(EGNVoiceLineId::Ignat04));

	const FVector Location = FVector::ZeroVector;
	const FVector Forward = FVector::ForwardVector;

	GameMode->NotifyFlashlightToggled(/*bOn=*/false, Location, Forward);
	TestEqual(TEXT("an OFF toggle is not a trigger"),
		GameMode->GetVoiceTriggerFireCount(AGrandpaNightGameMode::FlashlightCueBeat), 0);

	GameMode->NotifyFlashlightToggled(/*bOn=*/true, Location, Forward);
	TestEqual(TEXT("the first ON fires once"),
		GameMode->GetVoiceTriggerFireCount(AGrandpaNightGameMode::FlashlightCueBeat), 1);

	GameMode->NotifyFlashlightToggled(/*bOn=*/true, Location, Forward);
	GameMode->NotifyFlashlightToggled(/*bOn=*/false, Location, Forward);
	GameMode->NotifyFlashlightToggled(/*bOn=*/true, Location, Forward);
	TestEqual(TEXT("and the latch holds across further toggles: still once"),
		GameMode->GetVoiceTriggerFireCount(AGrandpaNightGameMode::FlashlightCueBeat), 1);

	return true;
}

/**
 * The sprint cue is a RISING EDGE, once per night.
 *
 * Headless scope, stated rather than hidden: this asserts the predicate the
 * Tick path calls, not a real character's sprint state — forcing
 * IsChaseSprintActive() would need the chase gate AND a held Shift input, and
 * that seam is not in FGNCharacterTestAccessor. The hookup is exercised in PIE
 * by the recipe in the w14 receipt.
 *
 * Sabotage: in AGrandpaNightGameMode::ShouldFireSprintCue, delete the
 * `!bWasSprinting` term. Red: the "already sprinting last frame" case.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceSprintRisingEdgeTest,
	"NightWithGrandpa.Voice.Sprint.RisingEdgeOnlyOnce",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceSprintRisingEdgeTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("the sprint latch fires the row that carries Ignat07"),
		static_cast<int32>(UGNAudioPlayMap::GetBeatVoiceId(AGrandpaNightGameMode::RainCueBeat)),
		static_cast<int32>(EGNVoiceLineId::Ignat07));

	TestFalse(TEXT("not sprinting, was not sprinting: no edge"),
		AGrandpaNightGameMode::ShouldFireSprintCue(false, false, false));

	TestTrue(TEXT("not sprinting -> sprinting: edge, fire"),
		AGrandpaNightGameMode::ShouldFireSprintCue(false, false, true));

	TestFalse(TEXT("already sprinting last frame: no second edge"),
		AGrandpaNightGameMode::ShouldFireSprintCue(false, true, true));

	TestFalse(TEXT("the night already fired it: nothing repeats"),
		AGrandpaNightGameMode::ShouldFireSprintCue(true, false, true));

	TestFalse(TEXT("sprint ended: falling edge is not a trigger"),
		AGrandpaNightGameMode::ShouldFireSprintCue(false, true, false));

	return true;
}

/**
 * The carousel cue: park only, 2D, and the 1200 cm boundary is INSIDE.
 *
 * Sabotage, either one turns this red:
 *   * in ShouldFireCarouselCue change `<=` to `<` — the 1200 cm case fails;
 *   * delete the L_ParkNight level check — the wrong-level case fails.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceCarouselProximityTest,
	"NightWithGrandpa.Voice.Carousel.ProximityPredicate",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceCarouselProximityTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("the carousel latch fires the row that carries Ignat06"),
		static_cast<int32>(UGNAudioPlayMap::GetBeatVoiceId(AGrandpaNightGameMode::CarouselCueBeat)),
		static_cast<int32>(EGNVoiceLineId::Ignat06));

	constexpr float Radius = 1200.0f;

	TestTrue(TEXT("1199 cm from the park origin: inside"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_ParkNight"), FVector(1199.0f, 0.0f, 0.0f), Radius));
	TestTrue(TEXT("exactly 1200 cm: inside (the boundary is <=)"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_ParkNight"), FVector(1200.0f, 0.0f, 0.0f), Radius));
	TestFalse(TEXT("1201 cm: outside"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_ParkNight"), FVector(1201.0f, 0.0f, 0.0f), Radius));

	TestTrue(TEXT("the distance is 2D: Z is ignored"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_ParkNight"), FVector(1199.0f, 0.0f, 9999.0f), Radius));

	TestFalse(TEXT("wrong level: the carousel line is park-only"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_FactoryNight"), FVector::ZeroVector, Radius));
	TestFalse(TEXT("an empty level name (headless world) never fires"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(FString(), FVector::ZeroVector, Radius));
	TestFalse(TEXT("a non-positive radius never fires"),
		AGrandpaNightGameMode::ShouldFireCarouselCue(TEXT("L_ParkNight"), FVector::ZeroVector, 0.0f));

	return true;
}

/**
 * The tower fallback owns Ignat03 BECAUSE the tower has no cutscene; the park
 * must not also get the clock row.
 *
 * Sabotage: add `{ FName(TEXT("L_ParkNight")), 10.0f, EGNBeatCue::HourZeroMark }`
 * to GLevelCueTable. Red: the "park has no HourZeroMark row" assertion.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceTowerHourZeroFallbackTest,
	"NightWithGrandpa.Voice.LevelCue.TowerHourZeroFallback",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceTowerHourZeroFallbackTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTriggerTestPrivate;

	// The premise, read off the shipped cutscene mapping rather than asserted
	// from memory: the tower is the one night level with no intro cutscene.
	TestTrue(TEXT("L_TowerNight has no cutscene, which is why the clock may own Ignat03 there"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_TowerNight")).IsNone());
	TestFalse(TEXT("CONTROL: the park DOES have one, so the premise above is not vacuous"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_ParkNight")).IsNone());

	// Exactly one tower row, and it is HourZeroMark.
	int32 TowerRows = 0;
	bool bTowerHasClockRow = false;
	bool bParkHasClockRow = false;

	const int32 Count = UGNAudioPlayMap::NumLevelCues();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FGNLevelCueRow Row;
		if (!TestTrue(TEXT("row reads back"), UGNAudioPlayMap::GetLevelCue(Index, Row)))
		{
			return false;
		}

		if (Row.Level == FName(TEXT("L_TowerNight")))
		{
			++TowerRows;
			if (Row.Beat == EGNBeatCue::HourZeroMark)
			{
				bTowerHasClockRow = true;
			}
		}
		if (Row.Level == FName(TEXT("L_ParkNight")) && Row.Beat == EGNBeatCue::HourZeroMark)
		{
			bParkHasClockRow = true;
		}
	}

	TestEqual(TEXT("the tower has exactly one level cue"), TowerRows, 1);
	TestTrue(TEXT("and it is the clock row"), bTowerHasClockRow);
	TestFalse(TEXT("the park has NO HourZeroMark row — CS_01's payload owns Ignat03 there"),
		bParkHasClockRow);

	// The row's line, read through the beat table.
	TestEqual(TEXT("the clock row carries Ignat03"),
		static_cast<int32>(UGNAudioPlayMap::GetBeatVoiceId(EGNBeatCue::HourZeroMark)),
		static_cast<int32>(EGNVoiceLineId::Ignat03));

	return true;
}

/**
 * No cutscene-owned line is double-owned by the Phase-1 wiring, beyond the
 * overlaps that are deliberate.
 *
 * WHAT IS DELIBERATE. The chase rows fire `grandpa_01` (hush at chase start)
 * and CS_01 also carries it; the tower clock row fires `ignat_03` and CS_01
 * carries it on the park — sanctioned because the tower HAS no cutscene
 * (pinned by TowerHourZeroFallback above). The threat's state cues
 * (`grandpa_02`, `grandpa_08`) are not beat rows at all — they are dispatched
 * by GNThreat::PlayStateVoiceCue — so a row-level test cannot see them; their
 * overlap with CS_01/CS_03 is the threat lane's contract, named here so the
 * full §4.1 expectation is on the record.
 *
 * Sabotage: change `CarouselCueBeat` in GrandpaNightGameMode.h to
 * `EGNBeatCue::GrandpaChecksCarousel` (the tempting wiring §2 row 14 forbids,
 * whose voice Grandpa04 is a CS_02 key). Red: the intersection gains
 * Grandpa04.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceCutsceneOwnedLinesNotDoubleOwnedTest,
	"NightWithGrandpa.Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned",
	GNVoiceTriggerTestPrivate::GNVoiceTestFlags)

bool FGNVoiceCutsceneOwnedLinesNotDoubleOwnedTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTriggerTestPrivate;

	// The beats this implementation can actually dispatch from gameplay. Every
	// entry is read from the product's own named constant or mapping — none is
	// a transcription of a call site.
	TArray<EGNBeatCue> WiredBeats;
	WiredBeats.Add(AGrandpaNightGameMode::ChaseMusicCue(EGNChaseBeat::YardSprint));
	WiredBeats.Add(AGrandpaNightGameMode::ChaseMusicCue(EGNChaseBeat::TowerClimb));
	WiredBeats.Add(AGrandpaNightGameMode::FlashlightCueBeat);
	WiredBeats.Add(AGrandpaNightGameMode::RainCueBeat);
	WiredBeats.Add(AGrandpaNightGameMode::CarouselCueBeat);

	const int32 LevelCueCount = UGNAudioPlayMap::NumLevelCues();
	for (int32 Index = 0; Index < LevelCueCount; ++Index)
	{
		FGNLevelCueRow Row;
		if (!TestTrue(TEXT("level-cue row reads back"), UGNAudioPlayMap::GetLevelCue(Index, Row)))
		{
			return false;
		}
		WiredBeats.Add(Row.Beat);
	}

	// Every wired beat must carry a line, or the wire is dead on arrival.
	for (const EGNBeatCue Beat : WiredBeats)
	{
		TestFalse(*FString::Printf(TEXT("wired beat %d is a real beat"), static_cast<int32>(Beat)),
			Beat == EGNBeatCue::None);
		TestFalse(*FString::Printf(TEXT("wired beat %d carries a real voice line"), static_cast<int32>(Beat)),
			UGNAudioPlayMap::GetBeatVoiceId(Beat) == EGNVoiceLineId::None);
	}

	// The intersection with the nine cutscene keys must be exactly the two
	// sanctioned overlaps.
	int32 Grandpa01Owners = 0;
	int32 Ignat03Owners = 0;
	TArray<EGNVoiceLineId> UnexpectedOverlaps;

	for (const EGNBeatCue Beat : WiredBeats)
	{
		const EGNVoiceLineId Voice = UGNAudioPlayMap::GetBeatVoiceId(Beat);
		if (!IsCutsceneKey(Voice))
		{
			continue;
		}

		if (Voice == EGNVoiceLineId::Grandpa01)
		{
			++Grandpa01Owners;
		}
		else if (Voice == EGNVoiceLineId::Ignat03)
		{
			++Ignat03Owners;
		}
		else
		{
			UnexpectedOverlaps.Add(Voice);
		}
	}

	for (const EGNVoiceLineId Voice : UnexpectedOverlaps)
	{
		AddError(FString::Printf(
			TEXT("a Phase-1 wire fires cutscene-owned line %d, which has another owner and would be cut mid-word"),
			static_cast<int32>(Voice)));
	}

	TestTrue(TEXT("the chase rows fire grandpa_01 (deliberate double home: hush at chase start and in the intro)"),
		Grandpa01Owners >= 1);
	TestTrue(TEXT("ignat_03 is owned by the tower clock row (the tower has no cutscene)"),
		Ignat03Owners >= 1);

	// The lines CS_02/CS_03 deliver must not be reachable from this layer at
	// all — no Ignat05/08, Grandpa04, Grandma03 via the carousel, the factory
	// cues or the latches.
	for (const EGNVoiceLineId Forbidden : { EGNVoiceLineId::Ignat05, EGNVoiceLineId::Ignat08,
		EGNVoiceLineId::Grandpa04, EGNVoiceLineId::Grandma03, EGNVoiceLineId::Ignat02,
		EGNVoiceLineId::Grandpa02, EGNVoiceLineId::Grandpa08 })
	{
		bool bFound = false;
		for (const EGNBeatCue Beat : WiredBeats)
		{
			if (UGNAudioPlayMap::GetBeatVoiceId(Beat) == Forbidden)
			{
				bFound = true;
				break;
			}
		}
		TestFalse(*FString::Printf(
			TEXT("cutscene-delivered line %d is not also fired by a Phase-1 beat row"), static_cast<int32>(Forbidden)),
			bFound);
	}

	AddInfo(TEXT("NOTE: grandpa_02 and grandpa_08 are cutscene keys whose gameplay home is the "
		"threat's state cues (GNThreat::PlayStateVoiceCue), not a beat row; that overlap is the "
		"threat lane's contract and is outside this file's reach."));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
