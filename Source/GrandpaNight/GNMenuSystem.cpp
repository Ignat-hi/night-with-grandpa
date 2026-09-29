// Night with Grandpa — the menu state machine. See GNMenuSystem.h for the
// design argument; this file is the implementation and the log evidence.
//
// LOGGING CONTRACT
// ----------------
// Everything here writes into the project's single [GNLog] category, LogGNLog
// (declared GNAudioDirector.h:126, defined GNAudioDirector.cpp:26), so a menu
// line and a night-clock line live in the same stream and can be correlated
// without a second log file. Two shapes are used and they are not
// interchangeable:
//
//   [GNLog] menu state=<value> ... — a STATE fact, one line per transition.
//   [GNLog] menu REFUSED what=<token> reason=<token> — a REFUSAL, and a
//     refusal that only shows up as a missing reaction is indistinguishable
//     from a button nobody wired. Every refused path in this file goes through
//     LogRefusal.
//
// The values are hand-rolled table entries, not UEnum::GetValueAsString, for
// the reason the project already gives at GNThreat.cpp:26-37: a fixed string
// per value is what makes a log line greppable across a UHT rename.
//
// ENGINE SYMBOLS, all verified against the installed 5.8.3 tree before use
// -----------------------------------------------------------------------
//   UGameInstanceSubsystem                          Subsystems/GameInstanceSubsystem.h:16
//   USubsystem::ShouldCreateSubsystem               Subsystems/Subsystem.h:56
//   USubsystem::Initialize / Deinitialize           Subsystems/Subsystem.h:59, :62
//   UGameInstanceSubsystem::GetGameInstance         Subsystems/GameInstanceSubsystem.h:25
//   UGameInstance::GetWorld                          Engine/GameInstance.h:211
//   UGameInstance::GetFirstLocalPlayerController    Engine/GameInstance.h:371
//   UEngine::GetWorldFromContextObject               Engine/Engine.h:2994
//   EGetWorldErrorMode                               Engine/Engine.h:62
//   FWorldDelegates::OnPostWorldInitialization        Engine/World.h:4539
//     (FWorldInitializationEvent = (UWorld*, const UWorld::InitializationValues),
//      World.h:4488; FWorldDelegates is `class` at World.h:4485)
//   UWorld::GetGameInstance                          Engine/World.h:4386
//   UWorld::GetAuthGameMode                          Engine/World.h:3887
//   UWorld::IsPaused                                 Engine/World.h:3721
//   APlayerController::SetPause                      GameFramework/PlayerController.h:658
//   APlayerController::IsPaused                      GameFramework/PlayerController.h:2140
//   APlayerController::SetInputMode                  GameFramework/PlayerController.h:1649
//   APlayerController::bShowMouseCursor              GameFramework/PlayerController.h:527
//   FInputModeGameOnly                               GameFramework/PlayerController.h:212
//   FInputModeGameAndUI                              GameFramework/PlayerController.h:181
//     (FInputModeGameAndUI::SetHideCursorDuringCapture at :194,
//      FInputModeGameAndUI::SetWidgetToFocus at :188)
//   UGameplayStatics::OpenLevel                      Kismet/GameplayStatics.h:340
//   UKismetSystemLibrary::GetSupportedFullscreenResolutions
//                                                    Kismet/KismetSystemLibrary.h:1786
//   EWindowMode                                      GenericPlatform/GenericWindow.h:14
//     (EWindowMode::NumWindowModes = 3 at :26; ConvertIntToWindowMode at :29)
//     ⛔ NOT taken from GameUserSettings.h for the compiler: that copy sits
//     inside `#if !CPP` (GameUserSettings.h:13-30), i.e. it is UHT-only. The
//     compiler sees the GenericWindow.h one, pulled in at
//     GameUserSettings.h:9.
//   UGameUserSettings::GetScreenResolution           GameUserSettings.h:59
//   UGameUserSettings::SetScreenResolution           GameUserSettings.h:71
//   UGameUserSettings::GetFullscreenMode             GameUserSettings.h:75
//   UGameUserSettings::SetFullscreenMode             GameUserSettings.h:83
//   UGameUserSettings::GetDesktopResolution          GameUserSettings.h:67
//   UGameUserSettings::SetVSyncEnabled               GameUserSettings.h:115
//   UGameUserSettings::IsVSyncEnabled                GameUserSettings.h:119
//   UGameUserSettings::SetFrameRateLimit             GameUserSettings.h:167
//   UGameUserSettings::GetFrameRateLimit             GameUserSettings.h:171
//   UGameUserSettings::GetResolutionScaleInformationEx  GameUserSettings.h:184
//   UGameUserSettings::SetResolutionScaleValueEx     GameUserSettings.h:192
//   UGameUserSettings::ApplySettings                 GameUserSettings.h:49
//   UUserWidget::AddToViewport                       Blueprint/UserWidget.h:342
//   UUserWidget::CreateWidget                        Blueprint/UserWidget.h:1818-1837
//     (static_assert at :1823-1827 admits a UWorld owner)
//   UWidget::TakeWidget                              Components/Widget.h:823
//   UWidget::RemoveFromParent                        Components/Widget.h:776
//   UWidget::IsInViewport                            Components/Widget.h:549
//   TSubclassOf cross-class conversion                Templates/SubclassOf.h:56-60
//   FTSTicker::GetCoreTicker                         Containers/Ticker.h:35
//   FTSTicker::AddTicker                             Containers/Ticker.h:45
//   FTSTicker::RemoveTicker                          Containers/Ticker.h:66
//   FTSTicker::FDelegateHandle = TWeakPtr<FElement>  Containers/Ticker.h:32
//   FTickerDelegate = RetVal_OneParam(bool, float)   Containers/Ticker.h:21
//   FDelegateHandle::Reset                           Delegates/DelegateSignatureImpl.inl:1062
//     (Remove at the same line; AddLambda at :823)
//   FPlatformMisc::RequestExit                       Windows/WindowsPlatformMisc.h:167
//     (typedef FWindowsPlatformMisc FPlatformMisc at :414, reached through
//      HAL/PlatformMisc.h:8)
//   IsRunningDedicatedServer                         Misc/CoreMisc.h:152
//
// SETTINGS ACCESS, and the one thing this file cannot reach
// -------------------------------------------------------
// UGNGameUserSettings opens `public:` at GNGameUserSettings.h:406 and closes it
// at :1057, so everything from ApplyNonResolutionSettings (:1060) to the end of
// the class (:1578) is PROTECTED. That includes the entire audio surface, which
// is why there is no loudness row and no audio-tier row here. The header states
// the full list; the plan file says what it would take to fix it.

#include "GNMenuSystem.h"

#include "Blueprint/UserWidget.h"
#include "Components/Widget.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"   // LogGNLog
#include "GNNitCalibration.h"
#include "GrandpaNightGameMode.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CoreMisc.h"

namespace GNMenuPrivate
{
	/** Retry cadence for the "no PlayerController yet" path, and the ceiling on
	 *  how long that path is allowed to wait. The ceiling exists so a session
	 *  that never gets a controller logs ONE line instead of spinning a ticker
	 *  until the process exits. */
	constexpr float PendingRetryInterval = 0.1f;
	constexpr float PendingRetryTimeout = 5.0f;

	/** X * 10000 + Y. Any real mode fits: 3840 * 10000 = 38,400,000. */
	constexpr int32 ResolutionPackFactor = 10000;

	// --- Fixed option tables -------------------------------------------------
	//
	// Hand-rolled on purpose, for the same reason the log tables are: a row
	// list a widget has to re-derive is a row list that will drift. These are
	// the DECLARATION ORDINALS of the enums in GNGameUserSettings.h, and every
	// one of those enums is gap-free, so the ordinal IS the index. Appending a
	// row to any of them means appending here too; nothing enforces that, so
	// every loop below is written as a range-for over the array rather than
	// over a hand-typed count.

	/** EGN_QualityTier, GNGameUserSettings.h:182-197. */
	const EGN_QualityTier QualityTiers[] =
	{
		EGN_QualityTier::Low,
		EGN_QualityTier::Medium,
		EGN_QualityTier::High,
		EGN_QualityTier::Ultra,
		EGN_QualityTier::Reference
	};

	/** EGN_GIMode, GNGameUserSettings.h:43-51. */
	const EGN_GIMode GIModes[] =
	{
		EGN_GIMode::LumenSW,
		EGN_GIMode::LumenHW,
		EGN_GIMode::PathTracing
	};

	/** EGN_Reflections, GNGameUserSettings.h:55-63. */
	const EGN_Reflections ReflectionModes[] =
	{
		EGN_Reflections::ScreenSpace,
		EGN_Reflections::Lumen,
		EGN_Reflections::RayTraced
	};

	/** EGN_Shadows, GNGameUserSettings.h:147-155. */
	const EGN_Shadows ShadowModes[] =
	{
		EGN_Shadows::CSM,
		EGN_Shadows::VSM,
		EGN_Shadows::RayTraced
	};

	/** Render-scale steps as whole percentages. The engine's own Min and Max
	 *  are added around these, so a project that narrowed the range still gets
	 *  a legal list instead of steps the setter would refuse. */
	const int32 ScaleSteps[] = { 70, 80, 90, 100 };

	/** 0 = uncapped, which is the engine's own "no limit" value
	 *  (GameUserSettings.h:165-167). */
	const int32 FrameRateSteps[] = { 0, 30, 60, 90, 120, 144, 165, 240 };

	// The composite RT row. See DescribeSetting's HardwareRayTracing case for
	// why there is a composite and why it is named as one.

	/** Off: the three features the settings class can actually switch off. */
	constexpr EGN_GIMode GIModeNoRT = EGN_GIMode::LumenSW;
	constexpr EGN_Reflections ReflectionsNoRT = EGN_Reflections::ScreenSpace;
	constexpr EGN_Shadows ShadowsNoRT = EGN_Shadows::CSM;

	/** On: the same three, with the hardware path. */
	constexpr EGN_GIMode GIModeRT = EGN_GIMode::LumenHW;
	constexpr EGN_Reflections ReflectionsRT = EGN_Reflections::RayTraced;
	constexpr EGN_Shadows ShadowsRT = EGN_Shadows::RayTraced;

	/** Exact index of Needle, or INDEX_NONE. */
	int32 FindIndex(const TArray<int32>& Values, int32 Needle)
	{
		for (int32 Index = 0; Index < Values.Num(); ++Index)
		{
			if (Values[Index] == Needle)
			{
				return Index;
			}
		}
		return INDEX_NONE;
	}

	/** Index of the option CLOSEST to Needle. Used where the stored value is a
	 *  float and the list is whole numbers, so an exact match is the exception
	 *  rather than the rule. */
	int32 FindNearestIndex(const TArray<int32>& Values, int32 Needle)
	{
		int32 Best = INDEX_NONE;
		int32 BestDistance = MAX_int32;
		for (int32 Index = 0; Index < Values.Num(); ++Index)
		{
			const int32 Distance = FMath::Abs(Values[Index] - Needle);
			if (Distance < BestDistance)
			{
				BestDistance = Distance;
				Best = Index;
			}
		}
		return Best;
	}
}

// ===========================================================================
// Name tables. One stable string per value, for the [GNLog] lines.
// ===========================================================================

const TCHAR* UGNMenuSystem::GNMenuActionName(EGNMenuAction Action)
{
	switch (Action)
	{
	case EGNMenuAction::Play:				return TEXT("Play");
	case EGNMenuAction::OpenSettings:		return TEXT("OpenSettings");
	case EGNMenuAction::Quit:				return TEXT("Quit");
	case EGNMenuAction::Resume:				return TEXT("Resume");
	case EGNMenuAction::AbandonNight:		return TEXT("AbandonNight");
	case EGNMenuAction::Back:				return TEXT("Back");
	case EGNMenuAction::NitsCalibration:	return TEXT("NitsCalibration");
	case EGNMenuAction::None:
		break;
	}
	// A value from a newer build. Saying so beats printing a name this build
	// cannot vouch for.
	return TEXT("Unknown");
}

const TCHAR* UGNMenuSystem::GNMenuScreenName(EGNMenuScreen Screen)
{
	switch (Screen)
	{
	case EGNMenuScreen::Closed:		return TEXT("Closed");
	case EGNMenuScreen::MainMenu:	return TEXT("MainMenu");
	case EGNMenuScreen::PauseMenu:	return TEXT("PauseMenu");
	case EGNMenuScreen::Settings:	return TEXT("Settings");
	}
	return TEXT("Unknown");
}

const TCHAR* UGNMenuSystem::GNSettingKindName(EGNSettingKind Kind)
{
	switch (Kind)
	{
	case EGNSettingKind::DisplayMode:			return TEXT("DisplayMode");
	case EGNSettingKind::Resolution:			return TEXT("Resolution");
	case EGNSettingKind::ResolutionScale:		return TEXT("ResolutionScale");
	case EGNSettingKind::VSync:				return TEXT("VSync");
	case EGNSettingKind::FrameRateLimit:		return TEXT("FrameRateLimit");
	case EGNSettingKind::QualityTier:			return TEXT("QualityTier");
	case EGNSettingKind::HardwareRayTracing:	return TEXT("HardwareRayTracing");
	case EGNSettingKind::GlobalIllumination:	return TEXT("GlobalIllumination");
	case EGNSettingKind::Reflections:			return TEXT("Reflections");
	case EGNSettingKind::Shadows:				return TEXT("Shadows");
	case EGNSettingKind::AntiAliasing:		return TEXT("AntiAliasing");
	case EGNSettingKind::RayReconstruction:	return TEXT("RayReconstruction");
	case EGNSettingKind::FrameGeneration:		return TEXT("FrameGeneration");
	case EGNSettingKind::HDROutput:			return TEXT("HDROutput");
	}
	return TEXT("Unknown");
}

// ===========================================================================
// USubsystem
// ===========================================================================

bool UGNMenuSystem::ShouldCreateSubsystem(UObject* Outer) const
{
	// A server has no viewport and no local player, so a menu there could never
	// be opened and would only be one more object for a replication test to
	// account for. This is also the reason the header marks every lookup
	// null-safe: Subsystem.h:50-52 requires exactly that of any subsystem whose
	// ShouldCreateSubsystem can return false.
	return !IsRunningDedicatedServer();
}

void UGNMenuSystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	// A menu can be asked to open before there is anything to pause through —
	// the main menu at boot is exactly that case. Two hooks close that gap
	// without polling every frame:
	//   1. this one, which fires the moment a world exists, so a PIE start or a
	//      travel gets an immediate attempt instead of waiting out the ticker
	//      interval;
	//   2. a core ticker armed only while something is still pending, so the
	//      steady state costs nothing.
	// AddLambda rather than AddUObject because the handler's second parameter
	// is UWorld::InitializationValues by value (World.h:4488), which would drag
	// Engine/World.h into this module's public header for no reason.
	WorldInitHandle = FWorldDelegates::OnPostWorldInitialization.AddLambda(
		[this](UWorld* InWorld, const UWorld::InitializationValues InIVS)
		{
			if (bStatePending || bInputModeDirty)
			{
				TryApplyPendingState();
			}
		});

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu subsystem up screen=Closed pending=0"));
}

void UGNMenuSystem::Deinitialize()
{
	DisarmPendingStateTicker();

	if (WorldInitHandle.IsValid())
	{
		FWorldDelegates::OnPostWorldInitialization.Remove(WorldInitHandle);
		WorldInitHandle.Reset();
	}

	if (PresentedWidget)
	{
		PresentedWidget->RemoveFromParent();
		PresentedWidget = nullptr;
	}
	CalibrationWidget = nullptr;

	Super::Deinitialize();
}

// ===========================================================================
// Lookup
// ===========================================================================

UGNMenuSystem* UGNMenuSystem::GetMenuSystem(const UObject* WorldContextObject)
{
	if (WorldContextObject == nullptr || GEngine == nullptr)
	{
		return nullptr;
	}

	// ReturnNull, not LogAndReturnNull: this is called from widget construction,
	// and a menu that failed to resolve because it is being built in an asset
	// editor must not write an error into the log of a normal play session.
	UWorld* const World = GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull);
	if (World == nullptr)
	{
		return nullptr;
	}

	// The editor's own world and any preview world land here — they have no
	// game instance, so there is no menu that could own them. The audio
	// director hit exactly this case and answered it by walking the world
	// contexts instead (GNAudioDirector.h:436-457); a menu belongs to a game
	// instance, and the game instance knows its own world, so the one-hop
	// lookup is both simpler and more correct than picking a world by index.
	UGameInstance* const GameInstance = World->GetGameInstance();
	if (GameInstance == nullptr)
	{
		return nullptr;
	}

	return GameInstance->GetSubsystem<UGNMenuSystem>();
}

// ===========================================================================
// Destination level
// ===========================================================================

void UGNMenuSystem::SetDestinationLevelName(FName InLevelName)
{
	DestinationLevelName = InLevelName;
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu destination set level='%s'"),
		*DestinationLevelName.ToString());
}

// ===========================================================================
// Screen control
// ===========================================================================

void UGNMenuSystem::OpenMainMenu()
{
	SettingsOriginScreen = EGNMenuScreen::MainMenu;
	SetScreen(EGNMenuScreen::MainMenu);
}

void UGNMenuSystem::OpenPauseMenu()
{
	switch (GetPauseBlocker())
	{
	case EGNMenuBlocker::Available:
		break;

	case EGNMenuBlocker::NoWorld:
		LogRefusal(EGNMenuAction::Resume, TEXT("OpenPauseMenu"), TEXT("no-world"));
		return;

	case EGNMenuBlocker::NoPlayerController:
		// NOT a refusal. A local PlayerController not existing yet is a normal
		// state during boot, and the screen still opens: the pause is held as
		// intent and lands the moment a controller exists. Refusing here is
		// exactly what produces a menu that cannot be opened at all.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu pause open pending-player-controller=1"));
		break;

	case EGNMenuBlocker::NightAlreadyOver:
		LogRefusal(EGNMenuAction::Resume, TEXT("OpenPauseMenu"), TEXT("night-already-over"));
		return;

	case EGNMenuBlocker::NotANightLevel:
		LogRefusal(EGNMenuAction::Resume, TEXT("OpenPauseMenu"), TEXT("not-a-night-level"));
		return;

	case EGNMenuBlocker::NoDestinationLevel:
		// Unreachable for a pause and deliberately not folded into the cases
		// above: the pause menu needs no destination level, and naming the
		// reason keeps the next reader from "fixing" it by demanding one.
		break;
	}

	SetScreen(EGNMenuScreen::PauseMenu);
}

void UGNMenuSystem::OpenSettings()
{
	if (ActiveScreen == EGNMenuScreen::Settings)
	{
		// Idempotent, and deliberately NOT re-recording the origin: a second
		// press from the pause menu must not rewrite where Back leads, or Back
		// would send the player somewhere they have never been.
		return;
	}

	SettingsOriginScreen = (ActiveScreen == EGNMenuScreen::PauseMenu)
		? EGNMenuScreen::PauseMenu
		: EGNMenuScreen::MainMenu;

	SetScreen(EGNMenuScreen::Settings);
}

void UGNMenuSystem::CloseMenu()
{
	if (ActiveScreen == EGNMenuScreen::Closed)
	{
		LogRefusal(EGNMenuAction::Resume, TEXT("CloseMenu"), TEXT("already-closed"));
		return;
	}

	// A calibration modal is a child of whatever opened it, so closing the
	// screen out from under it would leave a widget with no owner. Cancel it
	// first; CancelCalibration restores the settings class's own snapshot
	// exactly (GNNitCalibration.h:576-578), so this cannot lose a calibration.
	CloseNitsCalibration();

	SetScreen(EGNMenuScreen::Closed);
	SettingsOriginScreen = EGNMenuScreen::Closed;
	OnMenuHidden();
}

void UGNMenuSystem::BackFromSettings()
{
	if (ActiveScreen != EGNMenuScreen::Settings)
	{
		LogRefusal(EGNMenuAction::Back, TEXT("BackFromSettings"), TEXT("not-on-settings"));
		return;
	}

	CloseNitsCalibration();

	const bool bReturnToPause = (SettingsOriginScreen == EGNMenuScreen::PauseMenu);

	SettingsOriginScreen = EGNMenuScreen::Closed;

	if (bReturnToPause)
	{
		// SetScreen fires OnPauseMenuShown itself, on the change. Firing it
		// again here would make a Blueprint rebuild its layout twice on one
		// keypress.
		SetScreen(EGNMenuScreen::PauseMenu);
		return;
	}

	// Settings opened from the main menu, so "back" lands on the main menu,
	// which is the same end state as a close. Routed through CloseMenu so the
	// input mode and the pause are still derived in exactly one place.
	CloseMenu();
}

void UGNMenuSystem::TriggerAction(EGNMenuAction Action)
{
	switch (Action)
	{
	case EGNMenuAction::Play:
		ConfirmPlay();
		break;

	case EGNMenuAction::OpenSettings:
		OpenSettings();
		break;

	case EGNMenuAction::Quit:
		ConfirmQuit();
		break;

	case EGNMenuAction::Resume:
		CloseMenu();
		break;

	case EGNMenuAction::AbandonNight:
		ConfirmAbandonNight();
		break;

	case EGNMenuAction::NitsCalibration:
		// OpenNitsCalibration logs each of its own refusals, so calling it
		// bare is what keeps a refusal to a single line.
		OpenNitsCalibration();
		break;

	case EGNMenuAction::Back:
		if (ActiveScreen == EGNMenuScreen::Settings)
		{
			BackFromSettings();
		}
		else
		{
			CloseMenu();
		}
		break;

	case EGNMenuAction::None:
	default:
		LogRefusal(Action, GNMenuActionName(Action), TEXT("no-such-action"));
		break;
	}
}

void UGNMenuSystem::SetScreen(EGNMenuScreen NewScreen)
{
	const bool bChanged = (ActiveScreen != NewScreen);
	ActiveScreen = NewScreen;

	if (bChanged)
	{
		// The input mode only needs re-seating when the screen changed; see
		// ApplyInputMode for why re-applying it every frame is a bug.
		bInputModeDirty = true;
	}

	// Unconditional rather than gated on bChanged: the whole point of keeping
	// the pause as a separate fact is that the screen and the pause can never
	// be written in two places and drift, so the request is made every time.
	RequestPause(NewScreen != EGNMenuScreen::Closed);

	if (!bChanged)
	{
		// The event already fired for this screen. Firing it again would make
		// a widget that shows itself by calling OpenMainMenu() rebuild itself
		// every time it is constructed.
		return;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu state=%s paused=%d origin=%s"),
		GNMenuScreenName(NewScreen),
		bPauseRequested ? 1 : 0,
		GNMenuScreenName(SettingsOriginScreen));

	switch (NewScreen)
	{
	case EGNMenuScreen::MainMenu:
		OnMainMenuShown();
		break;

	case EGNMenuScreen::PauseMenu:
		OnPauseMenuShown();
		break;

	case EGNMenuScreen::Settings:
		OnSettingsShown();
		break;

	case EGNMenuScreen::Closed:
		// Fired by CloseMenu(), which owns this transition INCLUDING the
		// calibration cleanup. Deliberately not fired here as well: one event
		// per transition, and a Blueprint that rebuilt its layout on a
		// duplicate would be doing work nobody asked for.
		break;
	}
}

// ===========================================================================
// The three confirmations
// ===========================================================================

void UGNMenuSystem::ConfirmPlay()
{
	// A NIGHT IS ALREADY RUNNING IN THIS WORLD. Do not travel.
	//
	// This is the case UI_SPEC.md:304 sanctioned by choosing the second option -
	// the menu "layered over the first level's BeginPlay" - and the only reason
	// this is knowable is that the game mode says so. Travelling here would be
	// OpenLevel to the level the player is standing in, which reloads it, re-runs
	// BeginPlay, presents this menu again, and leaves a player who can press Play
	// forever without ever reaching the night. That loop was not hypothetical: it
	// is what the first version of the presentation code did, and the only reason
	// it was caught is that the log line said "menu play level=L_ParkNight" while
	// the player was standing in L_ParkNight.
	if (bNightAlreadyStarted)
	{
		if (IsMenuOpen())
		{
			CloseMenu();
		}
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu play RESUMED a night already in progress (no level travel) screen=%s"),
			*UEnum::GetValueAsString(GetActiveScreen()));
		return;
	}

	if (DestinationLevelName.IsNone())
	{
		LogRefusal(EGNMenuAction::Play, GNMenuActionName(EGNMenuAction::Play), TEXT("no-destination-level"));
		return;
	}

	UWorld* const World = ResolveWorld();
	if (World == nullptr)
	{
		LogRefusal(EGNMenuAction::Play, GNMenuActionName(EGNMenuAction::Play), TEXT("no-world"));
		return;
	}

	if (IsMenuOpen())
	{
		CloseMenu();
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu play level=%s"), *DestinationLevelName.ToString());
	UGameplayStatics::OpenLevel(World, DestinationLevelName, true);
}

void UGNMenuSystem::ConfirmAbandonNight()
{
	switch (GetAbandonBlocker())
	{
	case EGNMenuBlocker::Available:
		break;

	case EGNMenuBlocker::NoDestinationLevel:
		LogRefusal(EGNMenuAction::AbandonNight, GNMenuActionName(EGNMenuAction::AbandonNight), TEXT("no-destination-level"));
		return;

	case EGNMenuBlocker::NoWorld:
		LogRefusal(EGNMenuAction::AbandonNight, GNMenuActionName(EGNMenuAction::AbandonNight), TEXT("no-world"));
		return;

	case EGNMenuBlocker::NoPlayerController:
		// NOT a refusal: a travel is legal without a local controller, and
		// blocking it on one would make ABANDON NIGHT impossible on exactly
		// the screen the player is most likely to be looking at.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu abandon with no local player controller"));
		break;

	case EGNMenuBlocker::NightAlreadyOver:
		LogRefusal(EGNMenuAction::AbandonNight, GNMenuActionName(EGNMenuAction::AbandonNight), TEXT("night-already-over"));
		return;

	case EGNMenuBlocker::NotANightLevel:
		LogRefusal(EGNMenuAction::AbandonNight, GNMenuActionName(EGNMenuAction::AbandonNight), TEXT("not-a-night-level"));
		return;
	}

	UWorld* const World = ResolveWorld();

	// Unpause BEFORE the travel. A travel issued while the world is paused
	// still happens, but the loading screen is composited by the same paused
	// frame loop, so the player would be watching a frozen world during the one
	// moment they are guaranteed to be reading it. The unpause also restores
	// game-only input, which is what a freshly loaded map wants anyway.
	if (IsMenuOpen())
	{
		CloseMenu();
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu abandon level=%s"), *DestinationLevelName.ToString());

	if (World != nullptr)
	{
		UGameplayStatics::OpenLevel(World, DestinationLevelName, true);
	}
}

void UGNMenuSystem::ConfirmQuit()
{
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu quit requested"));

	// Tear the menu down BEFORE asking to quit. ConfirmQuit can be called from
	// inside a widget's click handler, and a widget that outlives the object
	// that is tearing it down is a real crash shape.
	CloseNitsCalibration();
	if (IsMenuOpen())
	{
		CloseMenu();
	}

	// Force = false, so the engine still saves and a console's own close
	// request still wins. FGenericPlatformMisc::RequestExit's contract is a
	// REQUEST; nothing here assumes it returns or that the process has gone.
	FPlatformMisc::RequestExit(false);
}

// ===========================================================================
// The nits calibration screen, which already exists
// ===========================================================================

void UGNMenuSystem::SetCalibrationWidgetClass(TSubclassOf<UGNNitCalibrationWidget> InClass)
{
	CalibrationWidgetClass = InClass;
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu calibration class set valid=%d"),
		CalibrationWidgetClass != nullptr ? 1 : 0);
}

bool UGNMenuSystem::OpenNitsCalibration()
{
	if (CalibrationWidgetClass == nullptr)
	{
		LogRefusal(EGNMenuAction::NitsCalibration, GNMenuActionName(EGNMenuAction::NitsCalibration), TEXT("no-widget-class"));
		return false;
	}

	if (CalibrationWidget != nullptr)
	{
		// Already up. Beginning again would throw away a calibration in
		// progress, so this is a no-op that says so.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu calibration already open"));
		return true;
	}

	UWorld* const World = ResolveWorld();
	if (World == nullptr)
	{
		LogRefusal(EGNMenuAction::NitsCalibration, GNMenuActionName(EGNMenuAction::NitsCalibration), TEXT("no-world"));
		return false;
	}

	// Created against the WORLD, not a PlayerController, for the same reason
	// the whole class exists: during boot there may be no local controller yet
	// and the calibration still has to be reachable. CreateWidget accepts a
	// UWorld owner (UserWidget.h:1823-1827) and resolves the game instance from
	// it, which is what makes the widget's own settings lookups work.
	UGNNitCalibrationWidget* const Created = CreateWidget<UGNNitCalibrationWidget>(World, CalibrationWidgetClass);
	if (Created == nullptr)
	{
		LogRefusal(EGNMenuAction::NitsCalibration, GNMenuActionName(EGNMenuAction::NitsCalibration), TEXT("CreateWidget-returned-null"));
		return false;
	}

	CalibrationWidget = Created;
	Created->AddToViewport(200);
	Created->BeginCalibration();

	// The calibration is a mouse-driven modal and the world is already paused
	// under the settings screen, so GameAndUI costs nothing in gameplay terms
	// and keeps the cursor where a player expects to find it.
	bInputModeDirty = true;
	if (TryApplyPendingState())
	{
		DisarmPendingStateTicker();
	}
	else
	{
		ArmPendingStateTicker();
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu calibration opened hdr-branch=%d"),
		Created->IsUsingHDRBranch() ? 1 : 0);

	return true;
}

void UGNMenuSystem::CloseNitsCalibration()
{
	if (CalibrationWidget == nullptr)
	{
		return;
	}

	// Cancel, never "just remove it": an HDR swapchain change can black-flash
	// and the settings class holds the snapshot that has to be put back
	// (GNNitCalibration.h:549). Closing the widget without cancelling would
	// leave a calibration half-applied.
	CalibrationWidget->CancelCalibration();
	CalibrationWidget->RemoveFromParent();
	CalibrationWidget = nullptr;

	// Back to whatever the settings screen wants, which may be UI-only.
	bInputModeDirty = true;
	if (TryApplyPendingState())
	{
		DisarmPendingStateTicker();
	}
	else
	{
		ArmPendingStateTicker();
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu calibration closed"));
}

// ===========================================================================
// Presentation
// ===========================================================================

bool UGNMenuSystem::PresentScreen(UUserWidget* InWidget, int32 ZOrder)
{
	if (PresentedWidget && PresentedWidget != InWidget)
	{
		PresentedWidget->RemoveFromParent();
	}

	PresentedWidget = InWidget;

	if (PresentedWidget && !PresentedWidget->IsInViewport())
	{
		PresentedWidget->AddToViewport(ZOrder);
	}

	// A new widget is the thing that should own keyboard focus, so the input
	// mode has to be re-seated — through the same pending path the pause uses,
	// because there may still be no controller to re-seat it on.
	bInputModeDirty = true;
	if (TryApplyPendingState())
	{
		DisarmPendingStateTicker();
	}
	else
	{
		ArmPendingStateTicker();
	}

	OnScreenPresented(InWidget);

	return (PresentedWidget != nullptr) && PresentedWidget->IsInViewport();
}

// ===========================================================================
// State
// ===========================================================================

bool UGNMenuSystem::IsWorldPaused() const
{
	const UWorld* const World = ResolveWorld();
	return (World != nullptr) && World->IsPaused();
}

EGNMenuBlocker UGNMenuSystem::GetPauseBlocker() const
{
	UWorld* const World = ResolveWorld();
	if (World == nullptr)
	{
		return EGNMenuBlocker::NoWorld;
	}

	if (ResolveLocalPlayerController() == nullptr)
	{
		// A pending state, not a prohibition — see OpenPauseMenu. Returned
		// honestly so a UI can show "waiting" instead of a dead button.
		return EGNMenuBlocker::NoPlayerController;
	}

	const AGrandpaNightGameMode* const GameMode = ResolveNightGameMode();
	if (GameMode == nullptr)
	{
		return EGNMenuBlocker::NotANightLevel;
	}

	if (GameMode->IsNightOver())
	{
		// The night has a result. A win or a death screen owns that frame, and
		// pausing over it would freeze the presentation that exists to end the
		// night. AGrandpaNightGameMode.h:331-333.
		return EGNMenuBlocker::NightAlreadyOver;
	}

	return EGNMenuBlocker::Available;
}

EGNMenuBlocker UGNMenuSystem::GetAbandonBlocker() const
{
	if (DestinationLevelName.IsNone())
	{
		return EGNMenuBlocker::NoDestinationLevel;
	}

	if (ResolveWorld() == nullptr)
	{
		return EGNMenuBlocker::NoWorld;
	}

	const AGrandpaNightGameMode* const GameMode = ResolveNightGameMode();
	if (GameMode == nullptr)
	{
		return EGNMenuBlocker::NotANightLevel;
	}

	if (GameMode->IsNightOver())
	{
		return EGNMenuBlocker::NightAlreadyOver;
	}

	return EGNMenuBlocker::Available;
}

// ===========================================================================
// Resolution of the deferred state: world, controller, game mode
// ===========================================================================

UWorld* UGNMenuSystem::ResolveWorld() const
{
	UGameInstance* const GameInstance = GetGameInstance();
	return (GameInstance != nullptr) ? GameInstance->GetWorld() : nullptr;
}

APlayerController* UGNMenuSystem::ResolveLocalPlayerController() const
{
	UGameInstance* const GameInstance = GetGameInstance();
	// Null is NORMAL and is not an error: a commandlet, a server (excluded by
	// ShouldCreateSubsystem), the editor's thumbnail world, and the frames
	// between a travel and the next PlayerController all land here.
	return (GameInstance != nullptr) ? GameInstance->GetFirstLocalPlayerController() : nullptr;
}

AGrandpaNightGameMode* UGNMenuSystem::ResolveNightGameMode() const
{
	UWorld* const World = ResolveWorld();
	if (World == nullptr)
	{
		return nullptr;
	}
	// A static cast would be a lie in every non-night map, and this class is
	// asked to open a main menu over all of them.
	return Cast<AGrandpaNightGameMode>(World->GetAuthGameMode());
}

UGNGameUserSettings* UGNMenuSystem::ResolveSettings() const
{
	// UGNGameUserSettings::GetGNSettings (GNGameUserSettings.cpp:676-679) is a
	// Cast and CAN return null — a dedicated server, or a build whose config
	// names a different settings class. Every caller in this file checks.
	return UGNGameUserSettings::GetGNSettings();
}

// ===========================================================================
// Pause and input mode
// ===========================================================================

void UGNMenuSystem::RequestPause(bool bShouldBePaused)
{
	bPauseRequested = bShouldBePaused;

	if (TryApplyPendingState())
	{
		DisarmPendingStateTicker();
	}
	else
	{
		ArmPendingStateTicker();
	}
}

void UGNMenuSystem::ApplyInputMode(APlayerController& PC)
{
	const bool bWantMenuInput = IsMenuOpen() || (CalibrationWidget != nullptr);

	if (!bWantMenuInput)
	{
		PC.SetInputMode(FInputModeGameOnly());
		PC.bShowMouseCursor = false;
		PC.bEnableClickEvents = false;
		PC.bEnableMouseOverEvents = false;
		return;
	}

	// FInputModeGameAndUI rather than FInputModeUIOnly, for a gameplay reason
	// and not a taste: the world is paused, so game input cannot reach
	// anything, and GameAndUI leaves the cursor addressable for a settings
	// screen and for the calibration modal without depending on a live world to
	// keep it responsive.
	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);

	// The calibration modal wins the focus when it is up: it is the thing the
	// player is driving, and focus sitting behind a modal is how a click lands
	// on the row underneath.
	UUserWidget* const FocusTarget = (CalibrationWidget != nullptr)
		? static_cast<UUserWidget*>(CalibrationWidget.Get())
		: PresentedWidget.Get();

	if (FocusTarget != nullptr)
	{
		// TakeWidget is safe on a widget that was never added: UWidget keeps a
		// weak cached Slate widget and builds one on demand (Widget.h:820-823).
		Mode.SetWidgetToFocus(FocusTarget->TakeWidget());
	}

	PC.SetInputMode(Mode);
	PC.bShowMouseCursor = true;
	PC.bEnableClickEvents = true;
	PC.bEnableMouseOverEvents = true;
}

bool UGNMenuSystem::TryApplyPendingState()
{
	APlayerController* const PC = ResolveLocalPlayerController();
	if (PC == nullptr)
	{
		// The boot case, and the whole reason this method exists separately
		// from RequestPause. Nothing is wrong and nothing is refused: there is
		// simply no controller to pause through. APlayerController::SetPause
		// needs one AND a GameMode before it will even try, so the intent is
		// held and re-attempted instead of being reported as a failure.
		bStatePending = true;
		return false;
	}

	if (PC->IsPaused() != bPauseRequested)
	{
		// The default FCanUnpause is UNBOUND, and APlayerController::SetPause
		// only consults the delegate when it IsBound(), so nothing supplied
		// here can refuse the call.
		if (!PC->SetPause(bPauseRequested))
		{
			// Which means there is no GameMode yet, or the net mode is
			// NM_Client. Both are transient in practice and both are worth a
			// line, because a menu that has not paused is a menu the player is
			// playing straight through.
			LogRefusal(EGNMenuAction::None, TEXT("set-pause"),
				bPauseRequested ? TEXT("controller-refused-pause") : TEXT("controller-refused-resume"));
			bStatePending = true;
			return false;
		}

		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu world paused=%d"), bPauseRequested ? 1 : 0);
	}

	if (bInputModeDirty)
	{
		ApplyInputMode(*PC);
		bInputModeDirty = false;
	}

	bStatePending = false;
	return true;
}

void UGNMenuSystem::ArmPendingStateTicker()
{
	if (PendingTickerHandle.IsValid())
	{
		return;
	}

	PendingStateSeconds = 0.0f;
	PendingTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateUObject(this, &UGNMenuSystem::TickPendingState),
		GNMenuPrivate::PendingRetryInterval);
}

void UGNMenuSystem::DisarmPendingStateTicker()
{
	if (!PendingTickerHandle.IsValid())
	{
		return;
	}

	FTSTicker::RemoveTicker(PendingTickerHandle);
	PendingTickerHandle.Reset();
}

bool UGNMenuSystem::TickPendingState(float DeltaSeconds)
{
	PendingStateSeconds += DeltaSeconds;

	if (TryApplyPendingState())
	{
		// Returning false unregisters the element, so the ticker stops costing
		// anything the moment the state landed.
		PendingTickerHandle.Reset();
		return false;
	}

	if (PendingStateSeconds >= GNMenuPrivate::PendingRetryTimeout)
	{
		// One line, then give up. A session that never gets a local player
		// controller would otherwise spin this until the process exits.
		LogRefusal(EGNMenuAction::None, TEXT("pending-state"), TEXT("no-local-player-controller-within-timeout"));
		PendingTickerHandle.Reset();
		return false;
	}

	return true;
}

void UGNMenuSystem::LogRefusal(EGNMenuAction Action, const TCHAR* What, const TCHAR* Reason) const
{
	UE_LOG(LogGNLog, Warning, TEXT("[GNLog] menu REFUSED what=%s reason=%s screen=%s action=%s"),
		What,
		Reason,
		GNMenuScreenName(ActiveScreen),
		GNMenuActionName(Action));

	// The event carries the ACTION, because a Blueprint cannot read a log line
	// and a settings refusal genuinely has no menu action — EGNMenuAction::None
	// is the honest value there, and a Blueprint that reacts to it can say
	// "something was refused" without this file inventing a copy of why.
	OnActionRefused(Action);
}

// ===========================================================================
// Settings: the discrete rows
// ===========================================================================

TArray<EGNSettingKind> UGNMenuSystem::GetDiscreteSettingRows() const
{
	// Reading order, not importance: display, then performance, then features.
	// A data list so a settings screen never hardcodes the set.
	return TArray<EGNSettingKind>
	{
		EGNSettingKind::DisplayMode,
		EGNSettingKind::Resolution,
		EGNSettingKind::ResolutionScale,
		EGNSettingKind::VSync,
		EGNSettingKind::FrameRateLimit,
		EGNSettingKind::QualityTier,
		EGNSettingKind::HardwareRayTracing,
		EGNSettingKind::GlobalIllumination,
		EGNSettingKind::Reflections,
		EGNSettingKind::Shadows,
		EGNSettingKind::AntiAliasing,
		EGNSettingKind::RayReconstruction,
		EGNSettingKind::FrameGeneration,
		EGNSettingKind::HDROutput
	};
}

TArray<EGNScalarKind> UGNMenuSystem::GetScalarSettingRows() const
{
	return TArray<EGNScalarKind>
	{
		EGNScalarKind::HDRPaperWhiteNits,
		EGNScalarKind::HDRPeakNits,
		EGNScalarKind::HDRUILevel
	};
}

FGNSettingsRow UGNMenuSystem::MakeEmptyRow(EGNSettingKind Kind) const
{
	FGNSettingsRow Row;
	Row.Kind = Kind;
	Row.bSelectable = false;
	// Nothing was asked of the engine, so nothing was answered. QueryFailed is
	// the truthful blocker here, and it is also the right default for the paths
	// that cannot produce options.
	Row.Blocker = EGNSettingBlocker::QueryFailed;
	// Label is left EMPTY on purpose: see FGNSettingsRow::Label.
	return Row;
}

int32 UGNMenuSystem::GetResolutionValue(FIntPoint Resolution)
{
	return (Resolution.X * GNMenuPrivate::ResolutionPackFactor) + Resolution.Y;
}

FIntPoint UGNMenuSystem::GetResolutionForValue(int32 Value)
{
	return FIntPoint(
		Value / GNMenuPrivate::ResolutionPackFactor,
		Value % GNMenuPrivate::ResolutionPackFactor);
}

FGNSettingsRow UGNMenuSystem::DescribeSetting(EGNSettingKind Kind) const
{
	FGNSettingsRow Row = MakeEmptyRow(Kind);

	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		// No settings object at all. An empty, unselectable row is the right
		// answer: this runs from widget construction, and a crash there takes
		// the whole session with it.
		return Row;
	}

	Row.bSelectable = true;
	Row.Blocker = EGNSettingBlocker::Available;

	switch (Kind)
	{
	case EGNSettingKind::DisplayMode:
	{
		// EWindowMode::NumWindowModes is 3 (GenericWindow.h:26) and the three
		// values are contiguous from 0 (GenericWindow.h:18-24), so the ordinal
		// is the option value and there is nothing to translate.
		for (int32 Index = 0; Index < static_cast<int32>(EWindowMode::NumWindowModes); ++Index)
		{
			Row.OptionValues.Add(Index);
		}
		// GetFullscreenMode, NOT GetLastConfirmedFullscreenMode: the latter only
		// moves on ConfirmVideoMode (GameUserSettings.h:79 vs :75), so reading
		// it would show the mode from BEFORE the player's own change for as
		// long as the settings screen stays open.
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetFullscreenMode()));
		break;
	}

	case EGNSettingKind::Resolution:
	{
		// The display's own list, not a hardcoded table of modes this engine
		// generation has heard of.
		TArray<FIntPoint> Resolutions;
		const bool bQueryOk = UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
		if (!bQueryOk)
		{
			// Not fatal: the two fallbacks below still give a usable dropdown.
			// Logged, because "the display query failed" is a different
			// situation from "the display only offers one mode" and the two
			// look identical from the outside.
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] menu row=Resolution supported-resolutions-query-failed=1"));
		}

		for (const FIntPoint& Resolution : Resolutions)
		{
			Row.OptionValues.Add(GetResolutionValue(Resolution));
		}

		// Two fallbacks, so the row is never empty: the desktop resolution and
		// whatever is already stored. A row with no options is a dropdown the
		// player cannot use; a row with two honest ones is a dropdown that
		// works.
		const FIntPoint Desktop = Settings->GetDesktopResolution();
		if (Desktop.X > 0 && Desktop.Y > 0)
		{
			const int32 PackedDesktop = GetResolutionValue(Desktop);
			if (GNMenuPrivate::FindIndex(Row.OptionValues, PackedDesktop) == INDEX_NONE)
			{
				Row.OptionValues.Add(PackedDesktop);
			}
		}

		const FIntPoint Current = Settings->GetScreenResolution();
		const int32 PackedCurrent = GetResolutionValue(Current);
		if (Current.X > 0 && Current.Y > 0
			&& GNMenuPrivate::FindIndex(Row.OptionValues, PackedCurrent) == INDEX_NONE)
		{
			Row.OptionValues.Add(PackedCurrent);
		}

		Row.OptionValues.Sort();
		Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues, PackedCurrent);

		if (Row.OptionValues.Num() == 0)
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::QueryFailed;
		}
		break;
	}

	case EGNSettingKind::ResolutionScale:
	{
		float CurrentNormalized = 0.0f;
		float CurrentValue = 0.0f;
		float MinValue = 0.0f;
		float MaxValue = 0.0f;
		Settings->GetResolutionScaleInformationEx(CurrentNormalized, CurrentValue, MinValue, MaxValue);

		// The engine's own bounds, then the authored steps, then the engine's
		// other bound. A project that narrowed the range gets a legal list
		// instead of steps the setter would refuse.
		Row.OptionValues.Add(FMath::RoundToInt(MinValue));
		for (const int32 Step : GNMenuPrivate::ScaleSteps)
		{
			if (Step >= MinValue && Step <= MaxValue)
			{
				Row.OptionValues.Add(Step);
			}
		}
		Row.OptionValues.Add(FMath::RoundToInt(MaxValue));

		// Ascending insertion, so the duplicate check is a backwards walk.
		Row.OptionValues.Sort();
		for (int32 Index = Row.OptionValues.Num() - 1; Index > 0; --Index)
		{
			if (Row.OptionValues[Index] == Row.OptionValues[Index - 1])
			{
				Row.OptionValues.RemoveAt(Index);
			}
		}

		// NEAREST, not exact: the value is stored as a float and the list is
		// whole percentages, so an exact match is the exception.
		Row.SelectedIndex = GNMenuPrivate::FindNearestIndex(
			Row.OptionValues, FMath::RoundToInt(CurrentValue));
		break;
	}

	case EGNSettingKind::VSync:
		Row.OptionValues.Add(0);
		Row.OptionValues.Add(1);
		Row.SelectedIndex = Settings->IsVSyncEnabled() ? 1 : 0;
		break;

	case EGNSettingKind::FrameRateLimit:
		for (const int32 Step : GNMenuPrivate::FrameRateSteps)
		{
			Row.OptionValues.Add(Step);
		}
		Row.SelectedIndex = GNMenuPrivate::FindNearestIndex(
			Row.OptionValues, FMath::RoundToInt(Settings->GetFrameRateLimit()));
		break;

	case EGNSettingKind::QualityTier:
		for (const EGN_QualityTier Tier : GNMenuPrivate::QualityTiers)
		{
			Row.OptionValues.Add(static_cast<int32>(Tier));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetQualityTier()));
		break;

	case EGNSettingKind::HardwareRayTracing:
		// A COMPOSITE, and labelled as one in the enum. The reason is forced by
		// the cvar: r.RayTracing is ECVF_ReadOnly
		// (GNGameUserSettings.cpp:1329-1333) and the device profile pins it on
		// (:160-161), so no menu on any hardware can switch the renderer-level
		// flag. What the settings class DOES own is three writable switches —
		// r.Lumen.HardwareRayTracing (:1216), r.Lumen.Reflections.
		// HardwareRayTracing (:1259) and r.RayTracing.Shadows (:1289) — and
		// those are what actually decide whether any RT pass is scheduled
		// (:1344-1346). So "RT on" here means those three, and the row says so
		// rather than implying a global switch the engine forbids.
		Row.OptionValues.Add(0);
		Row.OptionValues.Add(1);
		Row.SelectedIndex =
			(Settings->GetGIMode() == GNMenuPrivate::GIModeRT
				&& Settings->GetReflectionsMode() == GNMenuPrivate::ReflectionsRT
				&& Settings->GetShadowsMode() == GNMenuPrivate::ShadowsRT) ? 1 : 0;

		// The one honest availability gate the settings class exposes for RT
		// hardware, rather than a device-name guess.
		if (!Settings->IsRayReconstructionAvailable())
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;

	case EGNSettingKind::GlobalIllumination:
		for (const EGN_GIMode Mode : GNMenuPrivate::GIModes)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetGIMode()));

		// Path Tracing is an OPTION this row refuses, not a row it refuses:
		// the rest of the row works. r.PathTracing is ECVF_ReadOnly, so the
		// class cannot turn it on and records the refusal through
		// GetUnappliedCVarNames() after applying that option
		// (GNGameUserSettings.cpp:1221-1232). Greying the option is the whole
		// difference between an honest menu and a switch that appears to work.
		if (!Settings->IsPathTracingAvailable())
		{
			Row.UnavailableIndex = GNMenuPrivate::FindIndex(
				Row.OptionValues, static_cast<int32>(EGN_GIMode::PathTracing));
		}
		break;

	case EGNSettingKind::Reflections:
		for (const EGN_Reflections Mode : GNMenuPrivate::ReflectionModes)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetReflectionsMode()));
		break;

	case EGNSettingKind::Shadows:
		for (const EGN_Shadows Mode : GNMenuPrivate::ShadowModes)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetShadowsMode()));
		break;

	case EGNSettingKind::AntiAliasing:
	{
		// The settings class's OWN filtered list, never EGN_AAMode's twelve raw
		// rows. The class keeps the twelve for ordinal compatibility with
		// configs already on player disks and collapses the six DLSS rows into
		// one (GNGameUserSettings.h:492-506); re-deriving that collapse here is
		// exactly the drift that function exists to prevent.
		const TArray<EGN_AAMode> Selectable = Settings->GetSelectableAAModes();
		for (const EGN_AAMode Mode : Selectable)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetAAMode()));
		if (Row.OptionValues.Num() == 0)
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;
	}

	case EGNSettingKind::RayReconstruction:
		Row.OptionValues.Add(0);
		Row.OptionValues.Add(1);
		Row.SelectedIndex = Settings->IsRayReconstructionEnabled() ? 1 : 0;
		if (!Settings->IsRayReconstructionAvailable())
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;

	case EGNSettingKind::FrameGeneration:
	{
		// The plugin's own per-mode support list, so the dropdown can never
		// offer a mode the hardware will refuse. IsFrameGenAvailable() stays
		// the "does the feature exist at all" gate; the list only says which
		// modes.
		const TArray<EGN_FrameGenMode> Supported = Settings->GetSupportedFrameGenModes();
		for (const EGN_FrameGenMode Mode : Supported)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetFrameGenMode()));
		if (!Settings->IsFrameGenAvailable() || Row.OptionValues.Num() <= 1)
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;
	}

	case EGNSettingKind::HDROutput:
		Row.OptionValues.Add(0);
		Row.OptionValues.Add(1);
		Row.SelectedIndex = Settings->IsHDROutputEnabled() ? 1 : 0;
		// Gated on the DISPLAY's verdict, not on the post-enable state. Gating
		// the enable on IsHDRActive() would make HDR permanently unrequestable
		// on a real panel that happens to be in SDR right now, which is the
		// exact mistake UGNNitCalibration::IsHDRAvailable's doc block warns
		// about (GNNitCalibration.h:612-616). The cost of that choice is named
		// in the plan: the project's r.AllowHDR policy gate is not exposed as a
		// static predicate on the settings class, so on an HDR panel the
		// project has HDR switched off for, this row stays live and the apply
		// reports the refusal instead.
		if (!Settings->IsHDRDisplayCapable())
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotActiveOnThisDisplay;
		}
		break;
	}

	return Row;
}

bool UGNMenuSystem::SelectSetting(EGNSettingKind Kind, int32 OptionIndex)
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		LogRefusal(EGNMenuAction::None, GNSettingKindName(Kind), TEXT("no-settings-object"));
		return false;
	}

	const TCHAR* const What = GNSettingKindName(Kind);
	const FGNSettingsRow Row = DescribeSetting(Kind);

	if (!Row.bSelectable)
	{
		LogRefusal(EGNMenuAction::None, What, TEXT("row-unavailable"));
		return false;
	}
	if (!Row.OptionValues.IsValidIndex(OptionIndex))
	{
		LogRefusal(EGNMenuAction::None, What, TEXT("index-out-of-range"));
		return false;
	}
	if (OptionIndex == Row.UnavailableIndex)
	{
		LogRefusal(EGNMenuAction::None, What, TEXT("option-refused-by-the-settings-class"));
		return false;
	}

	return CommitRow(What, *Settings, Row, OptionIndex);
}

bool UGNMenuSystem::CommitRow(const TCHAR* What, UGNGameUserSettings& Settings, const FGNSettingsRow& Row, int32 OptionIndex)
{
	// The VALUE, not the index. The row was resolved from the settings object
	// one call ago, and a row rebuilt from a stale read must not be able to
	// write a value the list no longer offers.
	const int32 Value = Row.OptionValues[OptionIndex];

	switch (Row.Kind)
	{
	case EGNSettingKind::DisplayMode:
		// Bounds-checked against NumWindowModes rather than trusting the cast:
		// EWindowMode::ConvertIntToWindowMode (GenericWindow.h:29-46) silently
		// falls back to Windowed for anything out of range, which turns a bad
		// value into a plausible one.
		if (Value < 0 || Value >= static_cast<int32>(EWindowMode::NumWindowModes))
		{
			LogRefusal(EGNMenuAction::None, What, TEXT("window-mode-out-of-range"));
			return false;
		}
		Settings.SetFullscreenMode(static_cast<EWindowMode::Type>(Value));
		break;

	case EGNSettingKind::Resolution:
		Settings.SetScreenResolution(GetResolutionForValue(Value));
		break;

	case EGNSettingKind::ResolutionScale:
		Settings.SetResolutionScaleValueEx(static_cast<float>(Value));
		break;

	case EGNSettingKind::VSync:
		Settings.SetVSyncEnabled(Value != 0);
		break;

	case EGNSettingKind::FrameRateLimit:
		Settings.SetFrameRateLimit(static_cast<float>(Value));
		break;

	case EGNSettingKind::QualityTier:
		Settings.SetQualityTier(static_cast<EGN_QualityTier>(Value));
		// The tier is two half-applyable things: the field and the sg.* level
		// the class writes for it. Setting only the field would leave the
		// dropdown reading "Ultra" while the engine ran the previous level.
		Settings.ApplyQualityTier();
		break;

	case EGNSettingKind::HardwareRayTracing:
		if (Value != 0)
		{
			Settings.SetGIMode(GNMenuPrivate::GIModeRT);
			Settings.SetReflectionsMode(GNMenuPrivate::ReflectionsRT);
			Settings.SetShadowsMode(GNMenuPrivate::ShadowsRT);
		}
		else
		{
			Settings.SetGIMode(GNMenuPrivate::GIModeNoRT);
			Settings.SetReflectionsMode(GNMenuPrivate::ReflectionsNoRT);
			Settings.SetShadowsMode(GNMenuPrivate::ShadowsNoRT);
		}
		break;

	case EGNSettingKind::GlobalIllumination:
		Settings.SetGIMode(static_cast<EGN_GIMode>(Value));
		break;

	case EGNSettingKind::Reflections:
		Settings.SetReflectionsMode(static_cast<EGN_Reflections>(Value));
		break;

	case EGNSettingKind::Shadows:
		Settings.SetShadowsMode(static_cast<EGN_Shadows>(Value));
		break;

	case EGNSettingKind::AntiAliasing:
		// Not inlined to a field write, deliberately: the AA row owns
		// r.NGX.DLSS.Enable, so choosing it is what transfers the DLSS surface
		// from the project config to the player (GNGameUserSettings.h:429-434).
		Settings.SetAAMode(static_cast<EGN_AAMode>(Value));
		break;

	case EGNSettingKind::RayReconstruction:
		// Same reason as the AA row: the denoiser mode is only meaningful while
		// DLSS is live, so deciding it is deciding DLSS state
		// (GNGameUserSettings.h:445-451).
		Settings.SetRayReconstruction(Value != 0);
		break;

	case EGNSettingKind::FrameGeneration:
		Settings.SetFrameGenMode(static_cast<EGN_FrameGenMode>(Value));
		break;

	case EGNSettingKind::HDROutput:
		// The PEAK is passed alongside the switch because that is the signature
		// the class exposes (GNGameUserSettings.h:811-812), and the slider that
		// owns the number lives on the same screen. Passing the STORED value is
		// what keeps the two rows independent instead of one silently
		// overwriting the other.
		Settings.SetHDROutput(Value != 0, Settings.GetPeakNits());
		break;
	}

	ApplyAndSaveSettings();

	// The settings class writes every cvar and reads it back, because a
	// GameSetting-priority write loses to [SystemSettings] and to a device
	// profile, and the engine logs that refusal at VERBOSE only
	// (GNGameUserSettings.h:674-681). Reading its own report back is what turns
	// a toggle that silently did nothing into one that says so.
	if (!Settings.DidLastApplyTakeEffect())
	{
		LogRefusal(EGNMenuAction::None, What, TEXT("apply-did-not-take-effect"));
		return false;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu setting row=%s value=%d applied=1"), What, Value);
	return true;
}

// ===========================================================================
// Settings: the scalar rows
// ===========================================================================

FGNScalarSetting UGNMenuSystem::DescribeScalar(EGNScalarKind Kind) const
{
	FGNScalarSetting Scalar;
	Scalar.Kind = Kind;
	// Label stays EMPTY: see FGNSettingsRow::Label.
	Scalar.bSelectable = false;
	Scalar.Blocker = EGNSettingBlocker::NotOnThisHardware;

	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		return Scalar;
	}

	switch (Kind)
	{
	case EGNScalarKind::HDRPaperWhiteNits:
		Scalar.Value = Settings->GetPaperWhiteNits();
		Scalar.MinValue = UGNGameUserSettings::GetMinPaperWhiteNits();
		Scalar.MaxValue = UGNGameUserSettings::GetMaxPaperWhiteNits();
		break;

	case EGNScalarKind::HDRPeakNits:
		Scalar.Value = static_cast<float>(Settings->GetPeakNits());
		Scalar.MinValue = static_cast<float>(UGNGameUserSettings::GetMinPeakNits());
		Scalar.MaxValue = static_cast<float>(UGNGameUserSettings::GetMaxPeakNits());
		break;

	case EGNScalarKind::HDRUILevel:
		Scalar.Value = Settings->GetHDRUILevel();
		// 1.0..4.0, from the class's own UPROPERTY bounds
		// (GNGameUserSettings.h:1142). The ceiling is the class's policy
		// comment, not an invention: past 4.0 the UI is brighter than its
		// content, which is the opposite of what a calibration is for. This is
		// the only reason it is 4.0 and not 8.0.
		Scalar.MinValue = 1.0f;
		Scalar.MaxValue = 4.0f;
		break;
	}

	// All three are HDR-OUTPUT numbers. On an SDR path they are stored but not
	// emitted, so a live slider there would move a number the frame does not
	// read — which is the failure UGNNitCalibration's own doc calls "the
	// player's slider is decorative" (GNNitCalibration.h:22-26). Grey them, and
	// report WHICH state the display is in rather than leaving a dead control.
	if (Settings->IsHDRActive())
	{
		Scalar.bSelectable = true;
		Scalar.Blocker = EGNSettingBlocker::Available;
	}
	else
	{
		Scalar.Blocker = EGNSettingBlocker::NotActiveOnThisDisplay;
	}

	// Clamp the REPORTED value too, so a config that stored something outside
	// the class's own range cannot make the widget show a number the setter
	// would refuse to reproduce.
	Scalar.Value = FMath::Clamp(Scalar.Value, Scalar.MinValue, Scalar.MaxValue);

	return Scalar;
}

bool UGNMenuSystem::SetScalar(EGNScalarKind Kind, float Value)
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		LogRefusal(EGNMenuAction::None, TEXT("scalar"), TEXT("no-settings-object"));
		return false;
	}

	// The non-finite guard, and it is the one GNNitCalibration.h:129-174
	// exists for: FMath::Clamp in 5.8 is Max(Min(X, Hi), Lo)
	// (UnrealMathUtility.h:594 with GenericPlatformMath.h:949-971), so a NaN
	// becomes the UPPER bound of whatever range it was clamped into — a
	// plausible-looking number a player cannot tell from a real measurement.
	if (!FMath::IsFinite(Value))
	{
		LogRefusal(EGNMenuAction::None, TEXT("scalar"), TEXT("value-not-finite"));
		return false;
	}

	const FGNScalarSetting Row = DescribeScalar(Kind);
	if (!Row.bSelectable)
	{
		LogRefusal(EGNMenuAction::None, TEXT("scalar"), TEXT("row-unavailable"));
		return false;
	}

	const float Clamped = FMath::Clamp(Value, Row.MinValue, Row.MaxValue);

	switch (Kind)
	{
	case EGNScalarKind::HDRPaperWhiteNits:
		Settings->SetPaperWhiteNits(Clamped);
		break;

	case EGNScalarKind::HDRPeakNits:
		// Rounded HERE rather than in the setter, so the value the class stores
		// is the value the menu reported. Its own setter clamps to the same
		// pair (GNGameUserSettings.h:814-818).
		Settings->SetPeakNits(FMath::RoundToInt(Clamped));
		break;

	case EGNScalarKind::HDRUILevel:
		Settings->SetHDRUILevel(Clamped);
		break;
	}

	ApplyAndSaveSettings();

	if (!Settings->DidLastApplyTakeEffect())
	{
		LogRefusal(EGNMenuAction::None, TEXT("scalar"), TEXT("apply-did-not-take-effect"));
		return false;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu scalar kind=%d value=%.2f applied=1"),
		static_cast<int32>(Kind), Clamped);
	return true;
}

// ===========================================================================
// Settings: the single apply path
// ===========================================================================

void UGNMenuSystem::ApplyAndSaveSettings()
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		LogRefusal(EGNMenuAction::None, TEXT("apply"), TEXT("no-settings-object"));
		return;
	}

	// ApplySettings, NOT ApplyGraphicsSettings, and that distinction is the
	// whole reason there is exactly one apply call in this file: ApplySettings
	// reaches ApplyNonResolutionSettings, which is UGNGameUserSettings' own
	// override (GNGameUserSettings.cpp:1810-1844) and therefore carries
	// graphics, frame generation, audio loudness, audio tier and HDR in ONE
	// pass before saving. A menu that called the narrower function would set a
	// frame-generation mode and not apply frame generation.
	//
	// bCheckForCommandLineOverrides = false: a menu choice is the player's most
	// recent statement of intent and must not lose to a -dpcvars= line they
	// typed once.
	Settings->ApplySettings(false);
}

TArray<FString> UGNMenuSystem::GetUnappliedSettingNames() const
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		return TArray<FString>();
	}
	return Settings->GetUnappliedCVarNames();
}

bool UGNMenuSystem::DidLastApplyTakeEffect() const
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	return (Settings != nullptr) && Settings->DidLastApplyTakeEffect();
}
