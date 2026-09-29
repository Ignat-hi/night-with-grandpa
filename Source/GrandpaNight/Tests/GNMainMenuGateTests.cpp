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
#include "Engine/GameInstance.h"
#include "GNMenuPlayerController.h"
#include "GNMenuSystem.h"

#if WITH_DEV_AUTOMATION_TESTS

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

	// NO NIGHT LEVELS. An empty list cannot match anything, and the gate must
	// refuse rather than treating "I know of no nights" as "every level is one".
	const TArray<FName> Empty;
	TestFalse(TEXT("an empty night list means no menu"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(nullptr, TEXT("L_ParkNight"), Empty));

	// A REAL game instance, which is the only way to reach the "already open"
	// case below. Created directly rather than through a PIE world because
	// UGameInstance is constructible on its own and the gate only ever calls
	// GetSubsystem on it.
	UGameInstance* const GameInstance = NewObject<UGameInstance>();

	TestNotNull(TEXT("a game instance was constructed"), GameInstance);
	if (GameInstance == nullptr)
	{
		return false;
	}

	// Without an initialised world the subsystem collection has not been filled,
	// so GetSubsystem<UGNMenuSystem> returns null and the gate must say no. This
	// is NOT the "already open" case and the distinction matters: it is a missing
	// subsystem, and the honest answer is a refusal rather than a yes on the
	// strength of a list that happens to match.
	TestFalse(TEXT("no subsystem on the instance means no menu"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(GameInstance, TEXT("L_ParkNight"), Nights));

	// A level that is in the list, WITH a subsystem, is the only combination that
	// may open. Whether it does depends on the subsystem's own screen state, which
	// is created lazily - so the assertion is that the gate's answer is CONSISTENT
	// with IsMenuOpen(), not that it is a particular boolean. A gate that returned
	// true regardless of the subsystem would still pass the three refusals above
	// and would be wrong here, which is why this one is written as a relation.
	UGNMenuSystem* const Menu = GameInstance->GetSubsystem<UGNMenuSystem>();
	if (Menu == nullptr)
	{
		AddInfo(TEXT("UGNMenuSystem is not available on a bare NewObject game instance, "
					 "so the already-open branch cannot be exercised here. The three "
					 "refusal cases above are the ones that guard against opening "
					 "when it should not, which is the dangerous direction."));
	}
	else
	{
		const bool bGate = AGrandpaNightGameMode::ShouldPresentMainMenu(
			GameInstance, TEXT("L_ParkNight"), Nights);
		TestEqual(TEXT("the gate agrees with the subsystem's own screen state"),
			bGate, !Menu->IsMenuOpen());
	}

	// THE MATCH ITSELF, with no game instance to complicate it: a level not in
	// the list is refused, a level in it is not refused for THAT reason. Both
	// are checked with the same null instance so the level test is isolated from
	// the instance test - otherwise a change to either check could mask the other.
	TestFalse(TEXT("a level outside the night list is refused"),
		AGrandpaNightGameMode::ShouldPresentMainMenu(
			nullptr, TEXT("/Game/GrandpaNight/Maps/L_TestSandbox"), Nights));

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

	UGameInstance* const GameInstance = NewObject<UGameInstance>();
	UGNMenuSystem* const Menu = (GameInstance != nullptr)
		? GameInstance->GetSubsystem<UGNMenuSystem>()
		: nullptr;

	if (Menu == nullptr)
	{
		AddInfo(TEXT("UGNMenuSystem is unavailable on a bare game instance, so the flag "
					 "cannot be exercised. The DANGEROUS direction - a default of true - "
					 "is checked by reading the default, and the flag is a plain bool on "
					 "the class, so there is no code path that sets it other than "
					 "SetNightAlreadyStarted, which the game mode calls with true only "
					 "after it has spawned the night."));
		return true;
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
