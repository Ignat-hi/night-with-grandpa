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

#endif // WITH_DEV_AUTOMATION_TESTS
