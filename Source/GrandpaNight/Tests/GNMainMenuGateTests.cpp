// Night with Grandpa - the gate that decides whether the front end comes up.
//
// WHY THIS FILE, AND WHY IT IS ABOUT A GATE
// =========================================
// UGNMenuWidget built a real tree, UGNMenuSystem is a finished state machine,
// and between them NOTHING called either one. The menu existed, was correct,
// had passed 63 assertions and then an actual rendered PNG, and had never been
// shown to anyone. A feature that is built, correct and never invoked is not a
// feature.
//
// So AGrandpaNightGameMode::PresentMainMenu now calls both, and its first
// decision is ShouldPresentMainMenu. That decision is where the mistakes would
// be, in two directions:
//
//   OPENING WHEN IT SHOULD NOT. A second night would have the front end slammed
//   over a night already in progress. The gate is what stops that, and the flag
//   it consults lives on the game instance precisely so a level transition
//   cannot reset it.
//
//   REFUSING WHEN IT SHOULD. If the gate is too strict the menu never appears
//   and every log line looks healthy - which is the failure this project has
//   produced six times, in a different costume each time.
//
// Every case below is falsifiable and each names the mistake it would catch.

#include "Misc/AutomationTest.h"

#include "GrandpaNightGameMode.h"
#include "Engine/Engine.h"		// GEngine - the world context a standalone instance needs
#include "Engine/GameInstance.h"
#include "Engine/World.h"		// UWorld::DestroyWorld, GEngine->DestroyWorldContext
#include "GNMenuPlayerController.h"
#include "GNMenuSystem.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	/** A standalone game instance WITH its subsystem collection initialised.
	 *
	 *  ⛔ THIS EXISTS BECAUSE A BARE `NewObject<UGameInstance>()` HAS NO SUBSYSTEM
	 *  COLLECTION (RV28-2). GetSubsystem returns null on one, so a gate assertion
	 *  written against a bare instance answers false at the null-subsystem check
	 *  no matter which of the THREE branches after the name match is deleted -
	 *  the assertion cannot fail, which is the disease this wave exists to cure.
	 *  InitializeStandalone is the same call FStandaloneMenuFixture makes in
	 *  GNMenuWidgetTests.cpp, green in this suite, and it fills the collection by
	 *  calling UGameInstance::Init (GameInstance.cpp:129, SubsystemCollection.
	 *  Initialize). The destructor tears the subsystem down before the world,
	 *  which is the fixture's own order. */
	struct FScopedGateWorld
	{
		UGameInstance* GameInstance = nullptr;
		UWorld* World = nullptr;

		UGNMenuSystem* Create(FAutomationTestBase& Test)
		{
			if (GEngine == nullptr)
			{
				Test.AddError(TEXT("GEngine is null: the gate test needs an engine context to "
								   "host a standalone game instance."));
				return nullptr;
			}
			GameInstance = NewObject<UGameInstance>(GEngine, UGameInstance::StaticClass(),
				NAME_None, RF_Transient);
			if (GameInstance == nullptr)
			{
				Test.AddError(TEXT("a standalone game instance could not be constructed"));
				return nullptr;
			}
			GameInstance->InitializeStandalone(TEXT("GNMenuGateTestWorld"));
			World = GameInstance->GetWorld();
			if (World == nullptr)
			{
				Test.AddError(TEXT("InitializeStandalone produced no world"));
				return nullptr;
			}
			return GameInstance->GetSubsystem<UGNMenuSystem>();
		}

		~FScopedGateWorld()
		{
			if (GameInstance != nullptr)
			{
				GameInstance->Shutdown();
				GameInstance = nullptr;
			}
			if (World != nullptr)
			{
				if (GEngine != nullptr)
				{
					GEngine->DestroyWorldContext(World);
				}
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMainMenuGate,
	"NightWithGrandpa.Menu.Gate.ShouldPresentMainMenu",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMainMenuGate::RunTest(const FString& Parameters)
{
	// The four night levels, plus one that is not. The gate is handed this list
	// rather than reading a list of its own, so the test controls the input
	// directly - a gate whose inputs cannot be varied in a test is a gate whose
	// behaviour is only ever observed on one path.
	const TArray<FName> Nights = {
		TEXT("L_ParkNight"), TEXT("L_FactoryNight"),
		TEXT("L_TowerNight"), TEXT("L_HomeDawn")
	};

	// NO GAME INSTANCE. A commandlet and a headless test world both land here,
	// and the answer has to be a clean no rather than a crash or a guess: there
	// is no subsystem to ask.
	TestFalse(TEXT("no game instance means no menu"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(nullptr, TEXT("/Game/Maps/L_ParkNight"), Nights));

	// ⛔ A BARE INSTANCE, AND THE ONE BRANCH IT CAN ISOLATE (RV28-2). It cannot
	// reach the name match at all: `NewObject<UGameInstance>()` has no subsystem
	// collection, so GetSubsystem returns null and the gate answers false at its
	// null-subsystem check for ANY list and ANY level name. That is why moving
	// the instance above the list assertions (the review's fix) was not enough -
	// every one of them stayed green with the branch it named deleted. This
	// instance is kept for the one thing it genuinely isolates: a missing
	// subsystem is a refusal rather than a yes on the strength of a list that
	// happens to match. Delete GrandpaNightGameMode.cpp:774-778 and this call
	// dereferences nullptr, which is a nameable failure.
	UGameInstance* const BareInstance = NewObject<UGameInstance>();
	if (!TestNotNull(TEXT("a bare game instance was constructed"), BareInstance))
	{
		return false;
	}
	TestFalse(TEXT("no subsystem on the instance means no menu"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(BareInstance, TEXT("L_ParkNight"), Nights));

	// ⛔ AND A REAL SUBSYSTEM THE GATE CAN CONSULT (RV28-2, corrected again).
	// With a live subsystem every branch is reachable, so each assertion below
	// names the mutation that reddens it. The fixture is torn down by its
	// destructor on every exit path, early returns included.
	FScopedGateWorld GateWorld;
	UGNMenuSystem* const Menu = GateWorld.Create(*this);
	if (Menu == nullptr)
	{
		AddError(TEXT("the gate's own subsystem could not be created, so every branch "
					  "below is unexercised - a fixture failure, not a pass"));
		return false;
	}

	// THE EMPTY LIST, AND WHY IT IS REPORTED RATHER THAN ASSERTED. An empty list
	// can never CONTAIN the level name, so the name match two branches down
	// answers false for the same call - deleting the empty-list fast path at
	// :756-759 leaves the answer false, and no product mutation can redden an
	// assertion here. Asserting the outcome anyway is the exact shape this wave
	// exists to remove, so the call is made and its answer is printed.
	const TArray<FName> Empty;
	AddInfo(FString::Printf(
		TEXT("an empty night list answers %d; the name match would answer false for the same "
			 "call, so the empty-list branch is a fast path whose outcome no assertion can "
			 "isolate"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(
			GateWorld.GameInstance, TEXT("L_ParkNight"), Empty) ? 1 : 0));

	// A night level, a live subsystem, no menu open: the one combination that may
	// present. A gate that answered false always reddens this, and so does a gate
	// that consulted the wrong flag.
	TestFalse(TEXT("the subsystem starts with no menu open"), Menu->IsMenuOpen());
	TestTrue(TEXT("a night level with a live subsystem and no menu open is presented"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(
			GateWorld.GameInstance, TEXT("/Game/GrandpaNight/Maps/L_ParkNight"), Nights));

	// ⛔ THE MATCH ITSELF, NOW FALSIFIABLE. With the subsystem live, deleting the
	// name match (:768-772) lets the call fall through to `!Menu->IsMenuOpen()`,
	// which is TRUE here - so this assertion reddens on exactly the branch it
	// names. On the old bare instance the same deletion still produced false at
	// the null-subsystem check.
	TestFalse(TEXT("a level outside the night list is refused"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(
			GateWorld.GameInstance, TEXT("/Game/GrandpaNight/Maps/L_TestSandbox"), Nights));

	// And the dangerous direction the file's header names: the front end is
	// already up, so a second presentation is refused. Deleting the
	// `!Menu->IsMenuOpen()` term at :784 reddens this one.
	Menu->OpenMainMenu();
	TestTrue(TEXT("the front end is up"), Menu->IsMenuOpen());
	TestFalse(TEXT("an already-open menu is not presented a second time"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(
			GateWorld.GameInstance, TEXT("/Game/GrandpaNight/Maps/L_ParkNight"), Nights));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuPlayDoesNotReloadTheRunningNight,
	"NightWithGrandpa.Menu.Gate.PlayDoesNotReloadTheRunningNight",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuPlayDoesNotReloadTheRunningNight::RunTest(const FString& Parameters)
{
	// THE LOOP THIS EXISTS TO PREVENT
	// ================================
	// Presenting the menu over a level that has already begun its night created a
	// trap. ConfirmPlay() travels to DestinationLevelName, and the presentation
	// code sets the destination to the CURRENT level, so pressing Play did:
	//
	//   1. CloseMenu()
	//   2. OpenLevel(L_ParkNight)          <- the level the player is standing in
	//   3. BeginPlay runs again
	//   4. PresentMainMenu runs again, and the gate passes because the menu is
	//      now Closed
	//   5. The menu is back. Goto 1, forever.
	//
	// A player pressing Play never reaches the night. Nothing crashes, no log line
	// is red, and every assertion in the project still passes - which is why it
	// had to be pinned as a BEHAVIOUR rather than left as a comment.
	//
	// What is testable without a world: the flag is what distinguishes the two
	// cases, it defaults to the SAFE answer, and it is the answer the game mode
	// sets. A default of true would mean a front-end map with no night running
	// would have a Play button that silently does nothing - the opposite trap.

	// ⛔ THE SUBSYSTEM IS CONSTRUCTED DIRECTLY, NOT FETCHED (RV28-3). The old
	// lookup was `GameInstance->GetSubsystem<UGNMenuSystem>()` on a bare
	// NewObject game instance, and a bare instance has no subsystem collection:
	// the lookup was null on every run, the test took its AddInfo branch and
	// returned true, and the three assertions below never executed once in any
	// suite. `UGNMenuSystem` is a concrete `UCLASS(BlueprintType)` subclass of
	// UGameInstanceSubsystem with these accessors inline and the flag a plain
	// bool defaulted false, so a directly constructed object answers all four
	// sides of the round trip with no world and no initialised subsystem.
	//
	// ⛔ AND ITS OUTER IS A GAME INSTANCE, NOT THE TRANSIENT PACKAGE. The base
	// declares `UCLASS(Abstract, Within = GameInstance)` (GameInstanceSubsystem.h:14),
	// so `NewObject<UGNMenuSystem>()` under the transient package violates
	// ClassWithin and trips the editor's own check (UObjectGlobals.cpp:3320-3325:
	// warning + ensureMsgf) on every suite run - a phantom failure in the fixture,
	// not a defect in the product. A bare UGameInstance is a legal outer and the
	// four accessors below touch a plain bool, so nothing needs initialising.
	UGameInstance* const Outer = NewObject<UGameInstance>();
	if (!TestNotNull(TEXT("the subsystem's outer game instance was constructed"), Outer))
	{
		return false;
	}
	UGNMenuSystem* const Menu = NewObject<UGNMenuSystem>(Outer);
	if (!TestNotNull(TEXT("a UGNMenuSystem was constructed"), Menu))
	{
		return false;
	}

	TestFalse(TEXT("a fresh subsystem does not claim a night is already running"),
		Menu->HasNightAlreadyStarted());

	Menu->SetNightAlreadyStarted(true);
	TestTrue(TEXT("the flag can be set, and reads back"),
		Menu->HasNightAlreadyStarted());

	// Round-tripping both ways matters because a flag that can only be set true is
	// a latch, and a latch on a game instance that outlives a level is exactly
	// what the header warns about.
	Menu->SetNightAlreadyStarted(false);
	TestFalse(TEXT("the flag can be cleared, so a second night is not a no-op"),
		Menu->HasNightAlreadyStarted());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuControllerTicksWhilePaused,
	"NightWithGrandpa.Menu.Gate.ControllerTicksWhilePaused",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuControllerTicksWhilePaused::RunTest(const FString& Parameters)
{
	// THE SELF-LOCKING PAUSE
	// =====================
	// UGNMenuSystem performs a real pause. A paused world does not tick, so the
	// PlayerController does not process input, so Esc never reaches
	// AGNCharacter::HandleMenuToggle, so the game cannot be UNPAUSED. The player
	// presses pause once and is locked out permanently - no crash, no error, and
	// every other test in this project still green.
	//
	// The fix is bShouldPerformFullTickWhenPaused, and it is protected on
	// APlayerController with no public setter, so it can only be set from a
	// derived class. That is why AGNMenuPlayerController exists, and this is the
	// test that would notice if someone deleted it.
	//
	// It can be asserted on a bare CDO with no world, because the flag is set in
	// the CONSTRUCTOR - which is also why setting it in BeginPlay would have been
	// too late for the very first input frame.

	const AGNMenuPlayerController* const CDO = GetDefault<AGNMenuPlayerController>();
	if (!TestNotNull(TEXT("the menu player controller class default object exists"), CDO))
	{
		return false;
	}

	// The public reader, because the engine's own flag is unreadable from here.
	// If this ever returns false the pause menu is a one-way door.
	TestTrue(TEXT("the controller asks to fully tick while paused"), CDO->TicksWhilePaused());

	// And a fresh instance, so this is not a default-object quirk: a CDO can be
	// correct while a spawned controller is not, and the spawned one is the one a
	// player reaches.
	AGNMenuPlayerController* const Instance = NewObject<AGNMenuPlayerController>();
	if (!TestNotNull(TEXT("a controller instance was constructed"), Instance))
	{
		return false;
	}
	TestTrue(TEXT("a constructed controller also ticks while paused"),
		Instance->TicksWhilePaused());

	// A default object with the flag off is what the ENGINE's own
	// APlayerController gives, and comparing against it is what makes this
	// assertion falsifiable: without the comparison, a future engine change that
	// flipped the default to true would make this test pass while the class did
	// nothing.
	//
	// The engine's flag is PROTECTED and unreadable from here - TicksWhilePaused
	// is this project's own function, not an engine one, which is C2039 on
	// APlayerController* and was the first version of this line. So the engine
	// default is NOT read here. What IS checked, and is the assertion that
	// actually matters, is the link: the game mode must USE this controller.
	//
	// Without that, AGNMenuPlayerController could be deleted, or simply never
	// assigned, and every level would quietly get the engine controller - which
	// does not tick while paused, so the pause menu becomes a one-way door. The
	// class would still pass its own test perfectly while being dead code, and a
	// dead class that looks alive is the failure this whole file is built to
	// catch.
	const AGrandpaNightGameMode* const ModeCDO = GetDefault<AGrandpaNightGameMode>();
	if (!TestNotNull(TEXT("the game mode class default object exists"), ModeCDO))
	{
		return false;
	}
	// TestTrue, not TestEqual: PlayerControllerClass is a TSubclassOf and the
	// comparison is against a UClass*, and there is no TestEqual overload that
	// converts between them (C2665). The pointer identity is the whole assertion.
	TestTrue(TEXT("the game mode uses the controller that can unpause"),
		ModeCDO->PlayerControllerClass == AGNMenuPlayerController::StaticClass());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
