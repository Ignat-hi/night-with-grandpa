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
// ENGINE SYMBOLS. ⛔ The heading used to read "all verified against the
// installed 5.8.3 tree"; the project has since migrated to 5.9 (measured
// 2026-12-07: E:\fortnite\UE_5.9\Engine\Build\Build.version = 5.9.0, CL
// 60738873). The citations in the HARDWARE PROBES block below were re-read
// against that 5.9 tree on 2026-12-07. The list in THIS block is 5.8.3-era and
// was not re-pointed line by line — read a number here as a symbol name with a
// date, not as a verified pointer.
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
// SETTINGS ACCESS — HISTORY, because this file used to be unable to reach the
// audio surface
// ---------------------------------------------------------------------------
// UGNGameUserSettings used to close `public:` at its graphics surface, which
// left the entire audio API behind `protected:` — so this file could not bind a
// loudness row and did not pretend to. ⛔ THAT GAP IS CLOSED: the class
// re-opens `public:` before its audio API (measured 2026-12-07:
// GNGameUserSettings.h:1612), and this file ships MusicVolume and MasterVolume
// as scalar rows (GetScalarSettingRows, DescribeScalar, SetScalar). The header
// states the full history and the one remaining caveat (there is still no
// audio-quality-tier row here, and the specifier is no longer the reason).

#include "GNMenuSystem.h"

// The screen decides whether the front end is visible, and it does that by
// calling SetVisibility/ShowPage on the widget it was handed - so this file
// needs the concrete type, not just the UUserWidget base. The include is
// one-way: GNMenuWidget.h already includes GNMenuSystem.h (GNMenuWidget.h:68),
// which is the direction that must stay possible.
#include "GNMenuWidget.h"

#include "Blueprint/UserWidget.h"
#include "Components/Widget.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"   // LogGNLog
#include "GNNitCalibration.h"
#include "GrandpaNightGameMode.h"
#include "GameFramework/PlayerController.h"
// The controls rebind screen reads AGNCharacter::ControlLegend() and mutates the
// character's own runtime mapping context. READ-ONLY on the character: this file
// never edits GNCharacter, it only walks the table the character's constructor
// publishes and rewrites key fields on the context the character built.
#include "Character/GNCharacter.h"
// Enhanced Input: the local-player subsystem is what owns the applied mapping
// contexts and what can rebuild them, and the mapping-context header is what
// makes GetMapping()/FEnhancedActionKeyMapping concrete (see the rebind section
// at the end of this file for the engine citations).
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "EnhancedInputLibrary.h"   // RequestRebuildControlMappingsUsingContext
#include "Engine/LocalPlayer.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/PlatformMisc.h"
#include "HAL/IConsoleManager.h"   // the before/after cvar receipt below
#include "Containers/Ticker.h"   // FTSTicker - gn.night.autoplay
// The hardware probes in GNMenuPrivate below. RenderCore and RHI are both
// private dependencies of this module (GrandpaNight.Build.cs), and these are the
// headers that actually own the queries:
//   RenderUtils.h                    IsRayTracingEnabled / UseNanite (RENDERCORE_API)
//   RHIGlobals.h                     GRHISupportsRayTracing, GIsRHIInitialized
//   DataDrivenShaderPlatformInfo.h   GetSupportsPathTracing / GetSupportsNanite
#include "DataDrivenShaderPlatformInfo.h"
#include "RenderUtils.h"
#include "RHIGlobals.h"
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

	/** Which page a menu screen draws. ONE mapping, used by SetScreen (on a
	 *  screen change) and by PresentScreen (on a widget handoff) — before this
	 *  existed only SetScreen paged the widget, so a re-presented menu kept
	 *  whichever page was drawn last.
	 *
	 *  Closed has no page of its own: its widget is collapsed, so the default is
	 *  a neutral MainMenu that is never shown. */
	EGNMenuPage PageForScreen(EGNMenuScreen Screen)
	{
		switch (Screen)
		{
		case EGNMenuScreen::MainMenu:    return EGNMenuPage::MainMenu;
		case EGNMenuScreen::PauseMenu:   return EGNMenuPage::PauseMenu;
		case EGNMenuScreen::Settings:    return EGNMenuPage::Settings;
		case EGNMenuScreen::Controls:    return EGNMenuPage::Controls;
		case EGNMenuScreen::Credits:     return EGNMenuPage::Credits;
		case EGNMenuScreen::NightResult: return EGNMenuPage::NightResult;
		case EGNMenuScreen::Closed:
		default:
			return EGNMenuPage::MainMenu;
		}
	}

	// =======================================================================
	// Hardware probes. Six of them, one per fact, and every fact is read from
	// a real engine query. NO DEVICE-NAME STRING MATCHING, which is the defect
	// this block exists to replace.
	//
	// ? WHAT WAS REPLACED, AND WHY IT WAS NOT A GATE AT ALL. The RT row used to
	// ask UGNGameUserSettings::IsRayReconstructionAvailable() (the old line 1361),
	// whose body is settings-state + plugin-presence and nothing else:
	//
	//     const bool bHardwareRTInUse = (GIMode == LumenHW || GIMode == PathTracing)
	//         || ReflectionsMode == RayTraced || ShadowsMode == RayTraced;
	//     return bHardwareRTInUse
	//         && FindGNConsoleVariable(G_DLSSDenoiserModeCVarNames, ...) != nullptr;
	//
	// Both halves are things THIS PROJECT DECIDED (what the player picked) and
	// things a PLUGIN DID (did DLSS load). Neither is a property of the GPU, and
	// the class default is GIMode = LumenHW (GNGameUserSettings.h:1066), so on a
	// GTX 1660 box - a tier this project itself calls "Low (No RTX Features)"
	// (GNGameUserSettings.h:186) - the row reported SELECTABLE. The blocker it
	// set is literally named NotOnThisHardware, and the code could not support
	// the name.
	//
	// ? SELECTABILITY IS HARDWARE CAPABILITY, NEVER FEATURE STATE. Every probe
	// that gates a row below is a "can this machine do it" question. None of them
	// folds in whether the feature happens to be ON right now, because that is
	// the exact mistake the HDR row's own comment names (old line 1465-1473):
	// "Gating the enable on IsHDRActive() would make HDR permanently
	// unrequestable on a real panel that happens to be in SDR right now." Read it
	// the other way and a player who has RT switched OFF can never switch it ON.
	//
	// ⛔ AND THE LIVE-STATE PROBE IS NOT DEAD CODE — it is the COMMIT RECEIPT.
	// This sentence used to say IsRayTracingUsableNow existed "for the
	// SelectedIndex read-back", which was false (the row's SelectedIndex is
	// computed from the STORED modes) and contradicted the HardwareRayTracing
	// case below. The probe is now spent exactly where the Nanite probe is: the
	// commit arm logs requested vs the renderer's own runtime answer, which is
	// the only evidence that a click changed what the renderer does.
	// =======================================================================

	/** Is there an RHI to ask, and is its shader platform a real one?
	 *
	 *  ⛔ NOT DECORATION. This gate is load-bearing in a headless run and it was
	 *  found by reading the probes, not by testing them:
	 *    - FDataDrivenShaderPlatformInfo::GetSupportsPathTracing opens with
	 *      `check(IsValid(Platform))`  (DataDrivenShaderPlatformInfo.h:446
	 *      function, :448 check; measured in the 5.9 tree 2026-12-07 — the
	 *      5.8.3 number was :431)
	 *    - FDataDrivenShaderPlatformInfo::GetSupportsNanite opens with the same
	 *      `check(IsValid(Platform))` (DataDrivenShaderPlatformInfo.h:554
	 *      function, :556 check; the 5.8.3 number was :539)
	 *    - RenderUtils.cpp:2064 puts `checkf(GIsRHIInitialized, ...)` inside
	 *      IsRayTracingAllowed(), which IsRayTracingEnabled() calls. (The
	 *      5.8.3 number was :1917.)
	 *  GMaxRHIShaderPlatform is SP_NumPlatforms before the RHI starts, and
	 *  DescribeSetting runs during widget construction, so an ungated probe here
	 *  would take down a dedicated server and every -nullrhi automation run in
	 *  this project. "Nothing is rendering" is answered false, never asserted. */
	static bool IsRHIAvailable()
	{
		return GIsRHIInitialized
			&& FDataDrivenShaderPlatformInfo::IsValid(GMaxRHIShaderPlatform);
	}

	/** PROBE 1 of 6 - are there RT cores on this GPU?
	 *
	 *  GRHISupportsRayTracing is a macro for GRHIGlobals.RayTracing.Supported
	 *  (RHIGlobals.h:934; the 5.8.3 number was :907), the same global the
	 *  ENGINE'S OWN boot-time gate reads:
	 *
	 *      if (GRHISupportsRayTracing && bRayTracingAllowedOnCurrentPlatform)
	 *      { GRayTracingMode = DesiredRayTracingMode; ... }
	 *
	 *  (Runtime/RenderCore/Private/RenderUtils.cpp:1217; the 5.8.3 number was
	 *  :1028). Using it means the menu and the renderer cannot disagree about
	 *  what this machine supports. */
	static bool HasRayTracingCores()
	{
		return IsRHIAvailable() && GRHISupportsRayTracing;
	}

	/** PROBE 2 of 6 - does the driver/shader platform expose the RT SHADERS?
	 *
	 *  A GPU can have RT cores and no RT shader library: that is the exact
	 *  combination the full pipeline needs and does not have. The engine keeps
	 *  the two apart as two independent globals (RHIGlobals.h:934 vs :935;
	 *  the 5.8.3 numbers were :907 vs :908), so a probe that reads only the
	 *  cores answers true on a platform that exposes no RT shader library.
	 *  ⛔ The 5.8-era citation "VulkanRHI.cpp:961-963 clears both on one AMD
	 *  driver path" was REMOVED rather than re-pointed: it could not be found
	 *  in the 5.9 tree (0 matches for SupportsShaders / RayTracing.Supported
	 *  under Runtime/VulkanRHI), and an unverifiable pointer is worse than no
	 *  pointer. The two-flag distinction itself is measured at the lines above.
	 *  RR and the path tracer both need this half. */
	static bool HasRayTracingShaders()
	{
		return IsRHIAvailable() && GRHISupportsRayTracingShaders;
	}

	/** PROBE 3 of 6 - is RT RUNNING right now?
	 *
	 *  IsRayTracingEnabled(), declared `extern RENDERCORE_API bool
	 *  IsRayTracingEnabled();` at Runtime/RenderCore/Public/RenderUtils.h:681
	 *  (measured 2026-12-07 in the 5.9 tree; the 5.8.3 number was :612), whose
	 *  own doc comment reads: "Returns `true` when running on RT-capable
	 *  machine, RT support is enabled for the project and by game graphics
	 *  options and RT is enabled with r.Raytracing.Enable. This function may only
	 *  be called at runtime, never during cooking."
	 *
	 *  Body at Runtime/RenderCore/Private/RenderUtils.cpp:2085 (the 5.8.3
	 *  number was :1903-1913), folding in GRayTracingMode and
	 *  r.Raytracing.Enable. ⛔ SO IT IS NEVER A SELECTABILITY GATE - see the block
	 *  comment above. It is the COMMIT RECEIPT: CommitRow's HardwareRayTracing
	 *  arm logs `runtime_now=`, i.e. whether the renderer is actually tracing,
	 *  which no stored setting can answer. */
	static bool IsRayTracingUsableNow()
	{
		return IsRHIAvailable() && IsRayTracingEnabled();
	}

	/** PROBE 4 of 6 - can this shader platform run the PATH TRACER?
	 *
	 *  FDataDrivenShaderPlatformInfo::GetSupportsPathTracing(GMaxRHIShaderPlatform)
	 *  (DataDrivenShaderPlatformInfo.h:446-450, return at :449; the 5.8.3
	 *  number was :429-433) is a two-flag AND:
	 *
	 *      return Infos[Platform].bSupportsRayTracing && Infos[Platform].bSupportsPathTracing;
	 *
	 *  and the header declares what the second flag means
	 *  (DataDrivenShaderPlatformInfo.h:68, where the 5.8.3 number was :54):
	 *  "Whether real-time path tracer is supported on this platform (avoids
	 *  compiling unnecessary shaders)". The engine asks it for exactly this
	 *  purpose in the editor's own view-mode menu
	 *  (Editor/UnrealEd/Private/ViewportToolbar/UnrealEdViewportToolbar.cpp:1897,
	 *  re-checked and unchanged in 5.9). */
	static bool IsPathTracingSupported()
	{
		return IsRHIAvailable()
			&& FDataDrivenShaderPlatformInfo::GetSupportsPathTracing(GMaxRHIShaderPlatform);
	}

	/** PROBE 5 of 6 - does this shader platform support NANITE at all?
	 *
	 *  FDataDrivenShaderPlatformInfo::GetSupportsNanite(GMaxRHIShaderPlatform)
	 *  (DataDrivenShaderPlatformInfo.h:554-558, reading bSupportsNanite declared
	 *  at :75; the 5.8.3 numbers were :537-541 and :61). This is the hardware
	 *  half, and it is NOT the whole answer - see probe 6. */
	static bool IsNaniteSupported()
	{
		return IsRHIAvailable()
			&& FDataDrivenShaderPlatformInfo::GetSupportsNanite(GMaxRHIShaderPlatform);
	}

	/** PROBE 6 of 6 - is NANITE actually in use for this shader platform?
	 *
	 *  UseNanite(), declared `RENDERCORE_API bool UseNanite(EShaderPlatform
	 *  ShaderPlatform, bool bCheckForAtomicSupport = true, bool bCheckForProjectSetting = true);`
	 *  at Runtime/RenderCore/Public/RenderUtils.h:501 (the 5.8.3 number was
	 *  :448), and its body (RenderUtils.cpp:1666-1673; the 5.8.3 number was
	 *  :1478-1483) is the engine's own whole answer in one line:
	 *
	 *      static const auto EnableNaniteCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite"));
	 *      const bool bNaniteEnabled = (EnableNaniteCVar != nullptr) ? (EnableNaniteCVar->GetInt() != 0) : true;
	 *      return bNaniteEnabled && DoesMaterialQualitySupportNanite(ShaderPlatform)
	 *          && DoesRuntimeSupportNanite(ShaderPlatform, bCheckForAtomicSupport, bCheckForProjectSetting);
	 *
	 *  Which is cvar AND material-quality AND the runtime gate, and the runtime
	 *  gate is DoesRuntimeSupportNanite (RenderUtils.cpp:1613; the 5.8.3 number
	 *  was :1274-1327): the project
	 *  switch r.Nanite.ProjectEnabled, a valid DDPI entry, GPUScene, SupportsNanite,
	 *  64-bit image atomics, and - on D3D12 - an SM 6.6 + Agility SDK driver.
	 *
	 *  ⛔ READ THIS ROW BEFORE CHANGING IT. UseNanite() reads `r.Nanite` through a
	 *  function-local `static const auto`, i.e. it binds the POINTER ONCE on first
	 *  call. RenderCore is a lower module than Engine, and `r.Nanite` is registered
	 *  by the ENGINE module (Runtime/Engine/Private/StaticMeshSceneProxy.cpp:109-117
	 *  in the 5.9 tree; the 5.8.3 range was :109-118)
	 *  - so if the first UseNanite() call ever happened before the Engine module
	 *  finished loading, this would cache nullptr and then report Nanite ON for
	 *  the rest of the session no matter what the cvar says. UNVERIFIED whether
	 *  that ordering can occur; it is named because a menu probe that can silently
	 *  disagree with the renderer is the defect this whole block exists to end. */
	static bool IsNaniteUsableNow()
	{
		return IsNaniteSupported() && UseNanite(GMaxRHIShaderPlatform);
	}

	/** The composite the RT row and the DLSS Ray Reconstruction row gate on.
	 *
	 *  Probes 1 and 2 only. Probe 3 is deliberately absent, and its exclusion is
	 *  the difference between a row a player can turn ON and a row that is greyed
	 *  out forever the moment RT is off - which is the state this project ships
	 *  in on a Low tier, so the mistake would be invisible on the dev box and
	 *  permanent on a player's.
	 *
	 *  RR is gated on the same two and not on IsRayReconstructionAvailable(): a
	 *  DLSS denoiser is a property of the plugin being present, which
	 *  IsRayReconstructionAvailable() already answers; what it cannot answer is
	 *  whether there is any RT signal for it to denoise, and probes 1+2 are that. */
	static bool IsRTFeatureHardwareAvailable()
	{
		return HasRayTracingCores() && HasRayTracingShaders();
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
	case EGNMenuAction::ReturnToMenu:		return TEXT("ReturnToMenu");
	case EGNMenuAction::OpenControls:		return TEXT("OpenControls");
	case EGNMenuAction::ResetRebinds:		return TEXT("ResetRebinds");
	case EGNMenuAction::Credits:			return TEXT("Credits");
	case EGNMenuAction::None:
		// ⛔ None is a KNOWN value of THIS build, not a value from a newer one.
		// It is what every refusal that is not about a menu action passes
		// (no-result, set-pause, pending-state, scalar), so the old
		// `return TEXT("Unknown")` made routine refusals read as
		// forward-compatibility noise. "Unknown" is kept for the default arm.
		return TEXT("None");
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
	case EGNMenuScreen::Controls:	return TEXT("Controls");
	case EGNMenuScreen::Credits:	return TEXT("Credits");
	case EGNMenuScreen::NightResult:	return TEXT("NightResult");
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
	case EGNSettingKind::Reflex:				return TEXT("Reflex");
	case EGNSettingKind::Nanite:				return TEXT("Nanite");
	case EGNSettingKind::PathTracing:			return TEXT("PathTracing");
	case EGNSettingKind::SubtitleScale:			return TEXT("SubtitleScale");
	case EGNSettingKind::Difficulty:			return TEXT("Difficulty");
	}
	return TEXT("Unknown");
}

// ===========================================================================
// The receipt: what a row's cvars held, BEFORE and AFTER the apply
// ===========================================================================
//
// WHY THIS EXISTS, AND IT IS NOT A MATTER OF TASTE.
//
// UGNGameUserSettings::SetGNCVarInt is the single write path for every cvar the
// settings class owns, and it logs to LogTemp on exactly THREE conditions and no
// others (GNGameUserSettings.cpp:611-653): the cvar is not registered, the cvar
// is ECVF_ReadOnly, and the post-write read-back did not match the request. On a
// SUCCESSFUL write it returns true and says nothing at all.
//
// So "no line in the log" is not a receipt - it is indistinguishable from a
// writer that was never called. That is why the GI, shadows, reflections and
// Nanite rows were all marked UNVERIFIED by the prior lane and why no amount of
// re-reading that log could ever settle them: the instrument they would have had
// to use does not log in the case they were asking about.
//
// Note also that the three lines it DOES write are LogTemp, not LogGNLog, so a
// grep for this module's own marker finds none of them. Both halves matter, and
// this helper is what supplies the missing half: a positive LogGNLog receipt per
// cvar, carrying the value before the write and the value after.
//
// ⛔ READ-ONLY BY CONSTRUCTION. This function only ever READS. It finds cvars
// through IConsoleManager::Get().FindConsoleVariable and calls GetInt() on them.
// It never calls Set(), so adding it cannot change what any setting writes, and
// it cannot reintroduce the class of bug this project has already paid for once
// - GNGameUserSettings.cpp writing 0 over a deliberately-authored ini 12, which is
// why all 239 preserved DLSS observations read Default(0) while preset L was
// supposed to be live.
//
// ? WHY THE CVAR LISTS ARE NAMED HERE RATHER THAN ASKED OF THE SETTINGS CLASS.
// The names are duplicated from the apply functions
// (GNGameUserSettings.cpp:1289-1307 GI, :1325-1339 reflections, :1399-1410
// shadows, :1382 Nanite) rather than exported from them, and that duplication is
// a real cost. It is paid deliberately for one reason: UGNGameUserSettings is not
// this lane's file, and a receipt that had to modify the write path in order to
// observe it would not be a receipt. A DRIFT between the list below and the list
// the class writes is the defect this introduces, and it is visible rather than
// silent: a cvar in the snapshot that does not move across the apply is logged as
// before == after, which is exactly the signal a drifted name would produce.

/** One cvar, and its value at the moment it was read.
 *
 *  ⛔ There used to be a `bRegistered` field here, set by Read() and read
 *  nowhere. The registration fact IS logged, but `LogRowCVarEffect` re-queries
 *  FindConsoleVariable for it, so the field was a second spelling of a fact the
 *  log already answered — deleted rather than left as a hint that something
 *  reads it. */
struct FGNCVarReading
{
	const TCHAR* Name = nullptr;
	int32 Value = 0;
};

/**
 * The cvars a given row's apply is expected to touch.
 *
 * ⛔ THIS IS NOT AN EXHAUSTIVE MAP OF THE CLASS. Four rows are covered - the four
 * this project's register listed as UNVERIFIED - and a row not named here returns
 * an empty list, which logs nothing. That is honest: a receipt that claimed to
 * describe a row's cvars while naming two of the nine it writes would be worse
 * than silence. The empty case is why LogRowCVarEffect reports the row it was
 * given even when the list is empty.
 */
static TArray<FGNCVarReading> SnapshotRowCVars(EGNSettingKind Kind)
{
	auto Read = [](const TCHAR* CVarName)
	{
		FGNCVarReading Reading;
		Reading.Name = CVarName;
		if (const IConsoleVariable* const Var = IConsoleManager::Get().FindConsoleVariable(CVarName))
		{
			Reading.Value = Var->GetInt();
		}
		return Reading;
	};

	auto ReadAll = [&Read](std::initializer_list<const TCHAR*> Names)
	{
		TArray<FGNCVarReading> Out;
		Out.Reserve(Names.size());
		for (const TCHAR* const Name : Names)
		{
			Out.Add(Read(Name));
		}
		return Out;
	};

	switch (Kind)
	{
	case EGNSettingKind::GlobalIllumination:
		// Every branch of ApplyGIMode writes DynamicGlobalIlluminationMethod and
		// Lumen.HardwareRayTracing; the third and fourth are branch-specific, which
		// is why all four are listed. Listing all four means the receipt shows
		// which pair the chosen branch actually moved.
		return ReadAll({
			TEXT("r.DynamicGlobalIlluminationMethod"),
			TEXT("r.Lumen.HardwareRayTracing"),
			TEXT("r.Lumen.HardwareRayTracing.LightingMode"),
			TEXT("r.Lumen.TraceMeshSDFs.Allow") });

	case EGNSettingKind::Reflections:
		// The third entry is the SHARED Lumen backend switch in 5.9: 5.8's
		// per-reflection r.Lumen.Reflections.HardwareRayTracing is not
		// registered, and only the RayTraced branch moves this one, so the
		// receipt still shows which cvars the chosen branch actually moved.
		return ReadAll({
			TEXT("r.ReflectionMethod"),
			TEXT("r.Lumen.Reflections.Allow"),
			TEXT("r.Lumen.HardwareRayTracing") });

	case EGNSettingKind::Shadows:
		return ReadAll({
			TEXT("r.Shadow.Virtual.Enable"),
			TEXT("r.RayTracing.Shadows") });

	case EGNSettingKind::Nanite:
		return ReadAll({ TEXT("r.Nanite") });

	default:
		return TArray<FGNCVarReading>();
	}
}

/**
 * Log one line per cvar, carrying the reading from before the apply beside the
 * one from after it.
 *
 * `changed` is logged as its own field rather than left for the reader to derive
 * from before != after, because "did not change" and "changed back to the same
 * value" print identically in a before/after pair and are different facts - the
 * first is a dead toggle, the second is a working one on a no-op click. Both are
 * in the log; the reader is spared the inference.
 */
static void LogRowCVarEffect(const TCHAR* What, const TArray<FGNCVarReading>& Before)
{
	for (const FGNCVarReading& Was : Before)
	{
		const IConsoleVariable* const Var =
			IConsoleManager::Get().FindConsoleVariable(Was.Name);
		const int32 Now = (Var != nullptr) ? Var->GetInt() : Was.Value;
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] menu setting cvar row=%s name=%s before=%d after=%d changed=%d registered=%d"),
			What,
			Was.Name,
			Was.Value,
			Now,
			(Now != Was.Value) ? 1 : 0,
			(Var != nullptr) ? 1 : 0);
	}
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
			// A travel (or a fresh PIE start) builds a new pawn, and the pawn's
			// constructor builds a fresh mapping context from the authored
			// defaults. Re-apply the player's remaps here. The pawn may not be
			// spawned yet at this instant, in which case this returns false and
			// the menu-open calls cover it; the call is cheap and idempotent.
			ApplyInputRebinds();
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

	// ⛔ CANCEL the calibration, never just drop the pointer. CloseNitsCalibration's
	// own comment says closing without cancelling would leave a calibration
	// half-applied; the HDR/settings snapshot is restored by CancelCalibration
	// (GNNitCalibration.h:625-634), and at game-instance shutdown this is the last
	// chance to put it back.
	//
	// CloseNitsCalibration() itself is NOT called here, and that is deliberate:
	// its tail re-applies the input mode and can ARM the retry ticker, and this
	// method has just disarmed it — a ticker armed here would outlive the
	// subsystem that owns it. The two calls that matter (cancel, detach) are
	// the whole of the function without that tail.
	if (CalibrationWidget)
	{
		CalibrationWidget->CancelCalibration();
		CalibrationWidget->RemoveFromParent();
		CalibrationWidget = nullptr;
	}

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
	// The front end is the first thing up in a session, and it is presented
	// after the pawn exists (GrandpaNightGameMode::BeginPlay spawns, then
	// PresentMainMenu). Applying here means a player's saved remap is in force
	// before the first frame of gameplay rather than at the first settings
	// visit. No-op when there is nothing stored.
	ApplyInputRebinds();
}

void UGNMenuSystem::OpenPauseMenu()
{
	switch (GetPauseBlocker())
	{
	case EGNMenuBlocker::Available:
	case EGNMenuBlocker::NoDestinationLevel:
		// ⛔ NoDestinationLevel is UNREACHABLE from GetPauseBlocker — the pause
		// menu needs no destination level, and the accessor never answers this
		// value. It shares this arm rather than owning a case, so the switch stays
		// exhaustive without a dead arm.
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

	// Settings is where the model learns what the player has already changed, and
	// it is the page whose Back row the rebind screen returns to. Re-applying the
	// live remaps here costs one walk over ten bindings and closes the one gap
	// the world-init hook cannot: a pawn that spawned after the world was
	// initialised.
	ApplyInputRebinds();
}

void UGNMenuSystem::OpenControls()
{
	// ONLY from Settings, and the refusal is not ceremony. The controls screen's
	// Back goes to Settings and Settings' Back goes to SettingsOriginScreen; an
	// entry from anywhere else would leave the origin pointing at a menu the
	// player never opened the settings page from.
	if (ActiveScreen != EGNMenuScreen::Settings)
	{
		LogRefusal(EGNMenuAction::OpenControls, TEXT("OpenControls"), TEXT("not-on-settings"));
		return;
	}

	// Arming a capture is meaningless across a page change; SetScreen's guard
	// would clear it, but clearing it here keeps the log line truthful about
	// what the player did.
	CancelRebind();

	// The rows show the CURRENT keys, so the live context and the model are
	// reconciled before the page is built.
	ApplyInputRebinds();

	SetScreen(EGNMenuScreen::Controls);
}

void UGNMenuSystem::OpenCredits()
{
	// ONLY from the main menu, and the refusal is not ceremony. BackFromCredits
	// lands on the main menu unconditionally (there is deliberately no
	// credits-origin field: credits are not a setting, so there is no second
	// page they are ever opened from), and an entry from anywhere else would
	// send Back to a page the player never opened this one from. Same guard
	// shape as OpenControls', for the same reason, from the other side.
	if (ActiveScreen != EGNMenuScreen::MainMenu)
	{
		LogRefusal(EGNMenuAction::Credits, TEXT("OpenCredits"), TEXT("not-on-main-menu"));
		return;
	}

	SetScreen(EGNMenuScreen::Credits);
}

void UGNMenuSystem::OpenNightResult(EGNMenuResult Result)
{
	// A screen with nothing to say is not a screen. None is the value the
	// subsystem starts with, and a caller that reached here with it has a bug
	// upstream; saying so beats drawing an empty result page.
	if (Result == EGNMenuResult::None)
	{
		// None, not Resume: no action was refused here. The call itself was
		// malformed, and naming a verb would send the next reader looking for a
		// row that never existed.
		LogRefusal(EGNMenuAction::None, TEXT("OpenNightResult"), TEXT("no-result"));
		return;
	}

	// ⛔ NO GetPauseBlocker HERE, and that is the whole point of this function.
	//
	// The night's result is recorded before anything presents it: ResolveWin /
	// ResolveLose set bNightOver and then call FinishNight, which is where the
	// game mode calls this. So by now GetPauseBlocker answers NightAlreadyOver
	// and OpenPauseMenu refuses - correctly, because a pause over a finished
	// night would freeze the presentation. But refusing THIS screen on the same
	// answer is the soft-lock: the player is left on a black frame with no
	// reachable row anywhere, since Abandon Night refuses on it too. The
	// blocker's own comment (GetPauseBlocker, :1590-1592) names "a win or a death
	// screen" as the thing that owns this frame; this is that screen arriving.
	if (ActiveScreen == EGNMenuScreen::NightResult)
	{
		// Idempotent when the result matches. FinishNight is latched, but a retry
		// from a Blueprint is not, and re-opening the same result must not
		// restart its entrance.
		if (NightResult != Result)
		{
			// ⛔ REFUSED, not redrawn, and the reason is that SetScreen cannot
			// express this case: the screen does not change, so it returns at
			// its `if (!bChanged)` arm before it ever tells the widget to show a
			// page - the stored result would move and the sentence on screen
			// would not, which is the one inconsistency this screen cannot
			// afford. First result wins because the night ends once: ResolveWin
			// and ResolveLose both latch bNightOver (FinishNight at
			// GrandpaNightGameMode.cpp:2935 sets it at :2937; called from :2193
			// and :2219, measured 2026-12-07 — the old pointer was :1792-1796),
			// so a conflicting second call is a bug upstream.
			LogRefusal(EGNMenuAction::None, TEXT("OpenNightResult"),
				TEXT("result-already-shown"));
		}
		return;
	}

	NightResult = Result;

	// Unpausing is not the same as "not pausing": a player who opened the pause
	// menu and then died would otherwise get a result screen over a frozen
	// world, with the death fade stuck at whatever alpha the scare left it.
	// SetScreen requests the pause from the screen, so the exemption is stated
	// there once (see the NightResult arm) rather than here.
	SetScreen(EGNMenuScreen::NightResult);
}

namespace
{
	/** Sanctioned result-page teardowns in flight (B13-06).
	 *
	 *  ⛔ THE RESULT PAGE IS EXITED THROUGH ITS OWN ROWS, AND NOWHERE ELSE.
	 *  CloseMenu() is the "resume the night" verb everywhere else in this file.
	 *  On a finished night that verb is a lie, and not merely a stylistic one:
	 *  the world is NOT paused under the result page (SetScreen exempts
	 *  NightResult from RequestPause), the night clock has stopped, and both
	 *  OpenPauseMenu and AbandonNight refuse once the night has a result
	 *  (GetPauseBlocker answers NightAlreadyOver; GetAbandonBlocker answers the
	 *  same without bAllowFinishedNight). So a bare close strands the player on
	 *  the frame the page was covering, with no reachable row anywhere.
	 *
	 *  The shipped exits are the page's own two rows, and BOTH of them reach
	 *  CloseMenu on their way out: ReturnToMenu -> ConfirmReturnToMenu ->
	 *  LeaveNight, and Quit -> ConfirmQuit. The guard in CloseMenu therefore has
	 *  to admit exactly those two calls and nothing else, and that is what this
	 *  depth counter is for: it is set only around the CloseMenu calls in
	 *  LeaveNight and ConfirmQuit, and its destructor runs on every exit path,
	 *  so an early return cannot leave the door open.
	 *
	 *  A file-scope latch rather than a parameter or a CloseMenuCore(): the
	 *  header is not this lane's to change, and a new parameter would change
	 *  the signature of a function Blueprints can call. Neither exit path calls
	 *  back into CloseMenu, so counting is enough, and it tolerates the one
	 *  shape a bool does not: a future exit that legitimately closes twice. */
	int32 GNSanctionedResultExitDepth = 0;

	struct FGNScopedResultExit
	{
		FGNScopedResultExit() { ++GNSanctionedResultExitDepth; }
		~FGNScopedResultExit() { --GNSanctionedResultExitDepth; }
		FGNScopedResultExit(const FGNScopedResultExit&) = delete;
		FGNScopedResultExit& operator=(const FGNScopedResultExit&) = delete;
	};
}

void UGNMenuSystem::CloseMenu()
{
	if (ActiveScreen == EGNMenuScreen::Closed)
	{
		LogRefusal(EGNMenuAction::Resume, TEXT("CloseMenu"), TEXT("already-closed"));
		return;
	}

	// ⛔ THE RESULT PAGE OWNS THE FRAME (B13-06). The refusal exists for the
	// same reason ToggleMenuFromEscape's NightResult arm (:1105-1111) leaves Esc
	// inert: the page requires a choice, and every alternative exit - pause,
	// abandon, a bare resume - already refuses on a finished night. The two
	// sanctioned calls, LeaveNight (:1426) and ConfirmQuit (:1460), set the
	// latch above; anything else gets one refusal line instead of a black frame
	// with no reachable row. */
	if (ActiveScreen == EGNMenuScreen::NightResult && GNSanctionedResultExitDepth == 0)
	{
		LogRefusal(EGNMenuAction::Resume, TEXT("CloseMenu"),
			TEXT("result-page-owns-the-frame"));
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

	if (bReturnToPause)
	{
		SettingsOriginScreen = EGNMenuScreen::Closed;

		// SetScreen fires OnPauseMenuShown itself, on the change. Firing it
		// again here would make a Blueprint rebuild its layout twice on one
		// keypress.
		SetScreen(EGNMenuScreen::PauseMenu);
		return;
	}

	// ⛔ BACK LANDS ON THE MAIN MENU. It used to call CloseMenu() here, on the
	// theory that the two were "the same end state", and they are not.
	//
	// MEASURED, on the packaged Development archive, with the old call: one
	// click on Back logged `menu world paused=0`, `menu widget visible=0
	// screen=Closed`, `menu state=Closed paused=0`, and the row called Back
	// STARTED THE NIGHT - CS_01_Gate planned and grandpa_01 played
	// (_staging\w72_back_reach_run.log:1879, :1882-1883, :1885, :1896). The
	// main menu is presented OVER the night level with the world paused
	// (GrandpaNightGameMode.cpp:787-942, PresentMainMenu; the old pointer was
	// :680-740), so there is no front end for a close
	// to return to: unpausing here drops the player into the night they were
	// reading a menu on top of.
	//
	// OpenMainMenu() rather than a bare SetScreen(MainMenu): it is the same
	// entry point the game mode presents through
	// (GrandpaNightGameMode.cpp:872; the old pointer was :738), so the pause and
	// the input mode are still
	// derived in exactly one place - which is the half of the old comment that
	// was right.
	OpenMainMenu();
}

void UGNMenuSystem::BackFromControls()
{
	if (ActiveScreen != EGNMenuScreen::Controls)
	{
		LogRefusal(EGNMenuAction::Back, TEXT("BackFromControls"), TEXT("not-on-controls"));
		return;
	}

	// Disarm BEFORE the screen change. SetScreen also clears it, but a capture
	// that survived into the settings page for even one frame could swallow the
	// keypress that was meant to leave the page.
	CancelRebind();

	// SettingsOriginScreen is deliberately untouched: Controls is a child of
	// Settings, so one Back returns to Settings and the NEXT Back still reaches
	// whichever menu the settings page was opened from.
	SetScreen(EGNMenuScreen::Settings);
}

void UGNMenuSystem::BackFromCredits()
{
	if (ActiveScreen != EGNMenuScreen::Credits)
	{
		LogRefusal(EGNMenuAction::Back, TEXT("BackFromCredits"), TEXT("not-on-credits"));
		return;
	}

	// ⛔ OpenMainMenu, NOT CloseMenu, and this is the measured w72 rule applied
	// to a second page. BackFromSettings' main-menu arm carries the receipt: the
	// front end is presented OVER the running night level, so a close here would
	// unpause the world and drop the player into the night they were reading the
	// credits on top of. OpenMainMenu is also the entry point the game mode
	// presents through, so the pause and the input mode stay derived in one
	// place.
	OpenMainMenu();
}

void UGNMenuSystem::ToggleMenuFromEscape()
{
	// ⛔ THE POLICY LIVES HERE AND NOWHERE ELSE. GNCharacter::HandleMenuToggle
	// resolves the subsystem and calls this; it holds no copy of the per-screen
	// rules. The header states each arm and why.

	if (!IsMenuOpen())
	{
		// OpenPauseMenu logs its own refusals and its own pending-controller
		// line, so reporting the attempt here would duplicate both.
		OpenPauseMenu();
		return;
	}

	switch (ActiveScreen)
	{
	case EGNMenuScreen::Settings:
		// Esc on a settings page is "go back", not "resume the night". This is
		// the arm the decision exists for: the old toggle called CloseMenu()
		// from every screen, which unpaused the world and started or resumed
		// the night from under the player's settings page - the measured w72
		// defect BackFromSettings was fixed for, reached by a second key.
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu escape screen=Settings action=BackFromSettings"));
		BackFromSettings();
		break;

	case EGNMenuScreen::Controls:
		// Esc is "back" here for the same reason it is on Settings. While a row
		// is capturing, Escape is consumed by the row's own key handler as a
		// CANCEL (UGNMenuRowWidget::NativeOnKeyDown), so this arm only sees the
		// key when nothing is armed.
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu escape screen=Controls action=BackFromControls"));
		BackFromControls();
		break;

	case EGNMenuScreen::Credits:
		// Esc is "back" here exactly as it is on Settings and Controls: the page
		// exists to be read and left, and closing the menu would unpause the
		// night under it (the w72 defect again). Logged because this is the
		// second screen whose Esc does NOT mean resume, and a log that only said
		// "escape" would not tell the two policies apart.
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu escape screen=Credits action=BackFromCredits"));
		BackFromCredits();
		break;

	case EGNMenuScreen::PauseMenu:
		// Esc means resume here, and only here. CloseMenu is the same call the
		// Resume row makes through TriggerAction.
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu escape screen=PauseMenu action=CloseMenu(resume)"));
		CloseMenu();
		break;

	case EGNMenuScreen::MainMenu:
		// ⛔ DOCUMENTED, NOT CHANGED, AND THE REASON IS THE BUILD'S ARRANGEMENT.
		// The front end is layered OVER the already-running night
		// (PresentMainMenu), so closing it does not return to a front-end map -
		// it unpauses the night the player is standing in. That is the SAME
		// OUTCOME as Play's already-started branch, and it is intended here.
		// ConfirmPlay() is deliberately NOT called instead: on an arrangement
		// where no night has started, ConfirmPlay travels to the destination
		// level, and Escape must never travel.
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] menu escape screen=MainMenu action=CloseMenu(night starts, same outcome as Play)"));
		CloseMenu();
		break;

	case EGNMenuScreen::NightResult:
		// INERT. The result page requires a choice, it is the one UIOnly screen
		// (so this should never be reached), and a dismiss would leave a
		// finished night with no reachable row - OpenPauseMenu and
		// AbandonNight both refuse once the night has a result.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] menu escape screen=NightResult ignored=1 reason=result-page-owns-the-frame"));
		break;

	case EGNMenuScreen::Closed:
	default:
		// Unreachable: guarded by IsMenuOpen() above.
		break;
	}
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

	case EGNMenuAction::Credits:
		OpenCredits();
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

	case EGNMenuAction::ReturnToMenu:
		ConfirmReturnToMenu();
		break;

	case EGNMenuAction::NitsCalibration:
		// OpenNitsCalibration logs each of its own refusals, so calling it
		// bare is what keeps a refusal to a single line.
		OpenNitsCalibration();
		break;

	case EGNMenuAction::OpenControls:
		OpenControls();
		break;

	case EGNMenuAction::ResetRebinds:
		ResetRebinds();
		break;

	case EGNMenuAction::Back:
		if (ActiveScreen == EGNMenuScreen::Controls)
		{
			BackFromControls();
		}
		else if (ActiveScreen == EGNMenuScreen::Credits)
		{
			BackFromCredits();
		}
		else if (ActiveScreen == EGNMenuScreen::Settings)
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

	// A capture only means anything on the controls screen. Leaving that screen
	// by ANY route (Back, Escape, CloseMenu, a travel) disarms it here, because
	// this function is the single writer of ActiveScreen: an armed capture that
	// outlived its page would eat the next keypress on whatever page came next.
	if (NewScreen != EGNMenuScreen::Controls && !RebindCaptureAction.IsNone())
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind capture cancelled reason=left-controls-screen"));
		RebindCaptureAction = NAME_None;
	}

	if (bChanged)
	{
		// The input mode only needs re-seating when the screen changed; see
		// ApplyInputMode for why re-applying it every frame is a bug.
		bInputModeDirty = true;
	}

	// Unconditional rather than gated on bChanged: the whole point of keeping
	// the pause as a separate fact is that the screen and the pause can never
	// be written in two places and drift, so the request is made every time.
	//
	// ⛔ EXCEPT FOR THE RESULT SCREEN, and the exception is the design. Every
	// other screen exists to interrupt a running world, and freezing that world
	// is what makes the interruption honest. This one arrives AFTER the night
	// ended, so there is nothing left to interrupt - and the two things that
	// must keep running are exactly the two a pause would freeze: the death fade
	// on the PlayerCameraManager and the dawn beat. A paused world still draws
	// Slate on top, so a paused result screen is not invisible; it is a result
	// screen over a frame frozen mid-transition, which is the failure
	// GetPauseBlocker's comment describes, reached from the other side.
	//
	// ⚠ The fade therefore runs BEHIND the page rather than in front of it: on a
	// death, CommitDeath starts PlayDeathFadeToBlack and ResolveLose calls
	// FinishNight in the same frame (GrandpaNightGameMode.cpp:1885-1936 —
	// CommitDeath starts PlayDeathFadeToBlack at :1918 and ResolveLose at :1936;
	// the old pointer was :1504-1524), so the
	// page is up on the fade's first frame and its own panel covers the middle of
	// the frame. That is the intended presentation - the outcome arrives with the
	// world darkening behind it - and it is stated here because "the fade must
	// keep running" reads as though the player watches it unobstructed.
	RequestPause(NewScreen != EGNMenuScreen::Closed
		&& NewScreen != EGNMenuScreen::NightResult);

	if (!bChanged)
	{
		// The event already fired for this screen. Firing it again would make
		// a widget that shows itself by calling OpenMainMenu() rebuild itself
		// every time it is constructed.
		return;
	}

	// =======================================================================
	// THE WIDGET FOLLOWS THE SCREEN. Until this existed, nothing did.
	// =======================================================================
	//
	// MEASURED, on the packaged Shipping build, before this block was written:
	// clicking PLAY closed the screen, unpaused the world and re-seated the
	// input mode - holding W for 3 s moved the player (102 448 sampled pixels
	// changed, park edges included) and a mouse sweep turned the camera
	// (144 245 changed) - and the front end stayed drawn on top of the running
	// night, because CloseMenu() changed a FACT and no code changed a PIXEL.
	// From outside that reads as "PLAY does nothing", which is how it read for
	// four rounds of measurement.
	//
	// HIDDEN, NOT REMOVED, and that half is load-bearing. The Escape key
	// reaches ToggleMenuFromEscape (Character/GNCharacter.cpp:930, inside
	// HandleMenuToggle; bound at :869, key mapped at :319),
	// and its Closed arm opens the pause menu — so the menu has to be able to
	// bring the SAME widget back: removing it here would trade a stale frame
	// for a paused world with no menu and no cursor, i.e. a soft-lock.
	// Collapsed is enough to take it out of layout, out of hit testing and off
	// the screen.
	//
	// The PAGE is derived from the screen for the same reason. Without it a
	// pause would show whichever page was presented last - the main menu's
	// PLAY/SETTINGS/QUIT over a paused night - so the only way out would be to
	// press PLAY, which is the wrong verb and the wrong handler.
	if (PresentedWidget != nullptr)
	{
		const bool bWantVisible = (NewScreen != EGNMenuScreen::Closed);

		PresentedWidget->SetVisibility(bWantVisible ? ESlateVisibility::Visible
			: ESlateVisibility::Collapsed);

		if (bWantVisible)
		{
			const EGNMenuPage Page = GNMenuPrivate::PageForScreen(NewScreen);

			// Cast rather than a stored UGNMenuWidget*: PresentScreen() takes a
			// UUserWidget*, and a caller that ever presents something else must
			// still be able to hide it without this file assuming its class.
			if (UGNMenuWidget* const MenuWidget = Cast<UGNMenuWidget>(PresentedWidget))
			{
				MenuWidget->ShowPage(Page);
			}
		}

		// The receipt for this transition. It is the one line that says the
		// front end left the screen, which is what a player sees and what no
		// screen-state log alone could prove.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu widget visible=%d screen=%s"),
			bWantVisible ? 1 : 0,
			GNMenuScreenName(NewScreen));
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

	case EGNMenuScreen::Controls:
		OnControlsShown();
		break;

	case EGNMenuScreen::Credits:
		OnCreditsShown();
		break;

	case EGNMenuScreen::NightResult:
		// The result travels with the event. A Blueprint that had to ask the
		// subsystem would be reading state that another screen could have
		// overwritten in between.
		OnNightResultShown(NightResult);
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
	// A night that already has a result cannot be abandoned - there is nothing
	// left to give up and the result is already recorded. The result screen's
	// exit is ConfirmReturnToMenu, which passes true here.
	LeaveNight(EGNMenuAction::AbandonNight, /*bAllowFinishedNight=*/false);
}

void UGNMenuSystem::ConfirmReturnToMenu()
{
	// The one exit from the end-of-night screen. Everything the abandon path
	// does is still done - unpause, close, travel - and the only difference is
	// that a finished night is the REASON for the travel rather than a reason
	// to refuse it.
	LeaveNight(EGNMenuAction::ReturnToMenu, /*bAllowFinishedNight=*/true);
}

void UGNMenuSystem::LeaveNight(EGNMenuAction Action, bool bAllowFinishedNight)
{
	switch (GetAbandonBlocker(bAllowFinishedNight))
	{
	case EGNMenuBlocker::Available:
		break;

	case EGNMenuBlocker::NoDestinationLevel:
		LogRefusal(Action, GNMenuActionName(Action), TEXT("no-destination-level"));
		return;

	case EGNMenuBlocker::NoWorld:
		LogRefusal(Action, GNMenuActionName(Action), TEXT("no-world"));
		return;

	case EGNMenuBlocker::NoPlayerController:
		// NOT a refusal: a travel is legal without a local controller, and
		// blocking it on one would make ABANDON NIGHT impossible on exactly
		// the screen the player is most likely to be looking at.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu leave with no local player controller"));
		break;

	case EGNMenuBlocker::NightAlreadyOver:
		// Reachable only from the abandon path. The result screen's exit
		// cannot get here, because it asked with bAllowFinishedNight=true and
		// GetAbandonBlocker does not answer NightAlreadyOver to that call.
		LogRefusal(Action, GNMenuActionName(Action), TEXT("night-already-over"));
		return;

	case EGNMenuBlocker::NotANightLevel:
		LogRefusal(Action, GNMenuActionName(Action), TEXT("not-a-night-level"));
		return;
	}

	UWorld* const World = ResolveWorld();

	// Unpause BEFORE the travel. A travel issued while the world is paused
	// still happens, but the loading screen is composited by the same paused
	// frame loop, so the player would be watching a frozen world during the one
	// moment they are guaranteed to be reading it. The unpause also restores
	// game-only input, which is what a freshly loaded map wants anyway.
	//
	// ⛔ THE SCOPED LATCH IS THE RESULT PAGE'S SANCTIONED EXIT (B13-06). This is
	// the call ConfirmReturnToMenu reaches, and it is one of the two closes
	// CloseMenu's NightResult guard must admit; anywhere else the latch is a
	// no-op because the screen is not NightResult. It is scoped to the call
	// rather than set on the object so no early return between here and the
	// close can leave it behind.
	if (IsMenuOpen())
	{
		const FGNScopedResultExit SanctionedExit;
		CloseMenu();
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu leave action=%s level=%s"),
		GNMenuActionName(Action), *DestinationLevelName.ToString());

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
	//
	// ⛔ CloseMenu() cancels the calibration modal itself (its first step), so
	// the explicit CloseNitsCalibration() that used to sit here was the same
	// close twice on one path. Nothing can be stranded by removing it: the
	// modal can only be open under the settings screen (OpenNitsCalibration
	// refuses elsewhere), and the settings screen means IsMenuOpen() is true.
	//
	// ⛔ QUIT IS THE RESULT PAGE'S OTHER SANCTIONED EXIT (B13-06), so it closes
	// under the same scoped latch as LeaveNight. Without it this call would be
	// refused on a finished night and the quit request below would ask the
	// engine to exit while leaving a widget up over a dead menu - the crash
	// shape the teardown-before-quit comment above exists to prevent.
	if (IsMenuOpen())
	{
		const FGNScopedResultExit SanctionedExit;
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
	// ⛔ THE PREMISE IS ENFORCED, NOT ASSUMED (RV06-08). This function's own
	// comment says "the world is already paused under the settings screen", and
	// both the pause and the input mode come from that screen being up. A caller
	// from anywhere else would switch the menu to GameAndUI over a LIVE world
	// with nothing having requested a pause. The only shipped caller is the
	// settings row, so this guard costs nothing and closes the hole.
	if (ActiveScreen != EGNMenuScreen::Settings)
	{
		LogRefusal(EGNMenuAction::NitsCalibration,
			GNMenuActionName(EGNMenuAction::NitsCalibration), TEXT("not-on-settings"));
		return false;
	}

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
	// and keeps the cursor where a player expects to find it. The screen guard
	// above is what makes "already paused" true rather than hoped for.
	bInputModeDirty = true;
	ApplyPendingStateOrArm();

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
	// (GNNitCalibration.h:625-634). Closing the widget without cancelling would
	// leave a calibration half-applied.
	CalibrationWidget->CancelCalibration();
	CalibrationWidget->RemoveFromParent();
	CalibrationWidget = nullptr;

	// Back to whatever the settings screen wants, which may be UI-only.
	bInputModeDirty = true;
	ApplyPendingStateOrArm();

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

	// ⛔ VISIBILITY AND PAGE ARE DERIVED FROM THE SCREEN, NOT ASSUMED.
	// This used to force Visible unconditionally and never page the widget, and
	// two failures followed: a widget presented while the screen was Closed was
	// drawn over a running world with GameOnly input — visible, with no cursor
	// and no click events — and a re-presented menu kept whichever page was
	// drawn last, because only a screen CHANGE re-paged it. SetScreen derives
	// both from ActiveScreen; this does the same, through the same mapping.
	//
	// The collapse still gets undone on a re-present while a screen is up, so a
	// front end that was closed once can be shown again — it is now derived
	// rather than forced, which is what makes the Closed case honest too.
	if (PresentedWidget)
	{
		const bool bWantVisible = (ActiveScreen != EGNMenuScreen::Closed);

		PresentedWidget->SetVisibility(bWantVisible ? ESlateVisibility::Visible
			: ESlateVisibility::Collapsed);

		if (bWantVisible)
		{
			if (UGNMenuWidget* const MenuWidget = Cast<UGNMenuWidget>(PresentedWidget))
			{
				MenuWidget->ShowPage(GNMenuPrivate::PageForScreen(ActiveScreen));
			}
		}
	}

	// A new widget is the thing that should own keyboard focus, so the input
	// mode has to be re-seated — through the same pending path the pause uses,
	// because there may still be no controller to re-seat it on.
	bInputModeDirty = true;
	ApplyPendingStateOrArm();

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
		// night, and the beat needs real time on screen. AGrandpaNightGameMode.h:40-49.
		return EGNMenuBlocker::NightAlreadyOver;
	}

	return EGNMenuBlocker::Available;
}

EGNMenuBlocker UGNMenuSystem::GetAbandonBlocker(bool bAllowFinishedNight) const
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

	if (GameMode->IsNightOver() && !bAllowFinishedNight)
	{
		// The pause menu's ABANDON NIGHT refuses here, and that is right: a
		// night with a recorded result has nothing left to abandon. The
		// bAllowFinishedNight caller is the RESULT SCREEN's exit, where the
		// finished night is the reason for the travel rather than a reason to
		// refuse it - see LeaveNight.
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

	ApplyPendingStateOrArm();
}

void UGNMenuSystem::ApplyPendingStateOrArm()
{
	// The same "try, then arm or disarm" pair used to be written out four times
	// (here, PresentScreen, OpenNitsCalibration, CloseNitsCalibration). One arm
	// fixed and three missed was a real divergence risk, so it is one call.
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

	// ⛔ THE RESULT SCREEN IS THE ONE MENU SCREEN OVER A LIVE, CONTROLLABLE WORLD,
	// so it is the one that cannot use FInputModeGameAndUI.
	//
	// Every other screen here arrives over a paused world, which is what makes
	// GameAndUI safe for them: game input cannot reach anything. The result
	// screen deliberately does not pause (SetScreen's NightResult arm), and on a
	// WIN nothing disables the pawn either - DisableInput has exactly one call
	// site in the whole character, GNCharacter.cpp:2335 inside TriggerDeath
	// (:2298); the old pointer was :2078 inside :2041. That is the death path
	// only. Under GameAndUI the
	// mouse would still turn the camera and WASD would still walk the park while
	// the player reads the outcome, so the backdrop would slide under the words.
	// UIOnly is the mode that matches the design: the page is the only thing the
	// player may touch until they choose a row.
	if (WantsUiOnlyInput())
	{
		FInputModeUIOnly UiMode;
		// No SetHideCursorDuringCapture here: FInputModeUIOnly has no such
		// switch - PlayerController.h:126-147 gives it exactly two setters,
		// SetWidgetToFocus and SetLockMouseToViewportBehavior. The cursor itself
		// is the controller's bShowMouseCursor, set below. DoNotLock is stated
		// rather than assumed because a row is a target the player is allowed to
		// miss, and a cursor pinned to the viewport edge cannot miss.
		UiMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);

		if (UUserWidget* const ResultFocus = PresentedWidget.Get())
		{
			UiMode.SetWidgetToFocus(ResultFocus->TakeWidget());
		}

		PC.SetInputMode(UiMode);
		PC.bShowMouseCursor = true;
		PC.bEnableClickEvents = true;
		PC.bEnableMouseOverEvents = true;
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
		LastPendingFailureReason = TEXT("no-local-player-controller");
		return false;
	}

	// ⛔ INPUT MODE FIRST, AND INDEPENDENTLY OF THE PAUSE OUTCOME (D12/RV06-03).
	// The screen is open; that fact is what ApplyInputMode derives the mode
	// from, and it is true whether or not SetPause is answerable yet. Applying
	// it only after a successful pause left a visible menu with no cursor and
	// live gameplay input for the whole retry window — a menu the player clicks
	// straight through into the game. The dirty flag is cleared even when the
	// pause below fails: re-applying an input mode re-seats keyboard focus, and
	// the 0.1 s retry would then eat the keypress that opened the menu.
	if (bInputModeDirty)
	{
		ApplyInputMode(*PC);
		bInputModeDirty = false;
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
			LastPendingFailureReason = bPauseRequested
				? TEXT("controller-refused-pause") : TEXT("controller-refused-resume");
			return false;
		}

		// ⛔ VERIFY THE OBSERVED STATE; DO NOT TRUST THE RETURN VALUE
		// (D12/RV06-02). SetPause returns true as long as the game mode's
		// AllowPausing(PC) does, and GameModeBase::SetPause stores
		// PC->PlayerState as the pauser WITH NO NULL GUARD and returns true
		// regardless (GameModeBase.cpp:218-234, store :230, return :232). IsPaused() is
		// `GetWorldSettings()->GetPauserPlayerState() != nullptr` (PlayerController.cpp:1964-1967), so a
		// controller that exists without a PlayerState gets `true` from the
		// call and an unpaused world. The menu would then log paused=1, arm
		// GameAndUI over a running night and disarm the only retry loop — the
		// exact "menu the player is playing straight through" this class
		// exists to prevent.
		const bool bObservedPaused = PC->IsPaused();
		if (bObservedPaused != bPauseRequested)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] menu pause verify requested=%d observed=%d retrying=1"),
				bPauseRequested ? 1 : 0, bObservedPaused ? 1 : 0);
			bStatePending = true;
			LastPendingFailureReason = bPauseRequested
				? TEXT("pause-not-observed") : TEXT("resume-not-observed");
			return false;
		}

		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu world paused=%d"), bPauseRequested ? 1 : 0);
	}

	bStatePending = false;
	LastPendingFailureReason = nullptr;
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
		// One line, then give up. A session whose requested state never lands
		// would otherwise spin this until the process exits.
		//
		// ⛔ THE REASON IS THE LAST OBSERVED FAILURE, carried from
		// TryApplyPendingState. This line used to say
		// `no-local-player-controller-within-timeout` on EVERY timeout, which
		// sent the next reader looking for a missing controller even when one
		// existed and the pause call itself was what refused (RV06-03, RV06-15).
		const TCHAR* const Reason = (LastPendingFailureReason != nullptr)
			? LastPendingFailureReason : TEXT("unknown");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] menu pending-state gave up after %.1f s reason=%s"),
			PendingStateSeconds, Reason);
		LogRefusal(EGNMenuAction::None, TEXT("pending-state"), Reason);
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
		EGNSettingKind::HDROutput,
		// ? APPENDED, AND THE ORDERING IS THE SPEC. The three rows below are
		// appended LAST because EGNSettingKind's ordinals are written into configs
		// already on player disks (GNMenuSystem.h:260-267 — the EGNSettingKind
		// doc block; the old pointer :224-226 landed in EGNMenuBlocker), and
		// inserting mid-enum would silently re-label every saved row above
		// them. Read order is
		// features, then output: Reflex and Nanite are rendering features and
		// belong with the RT block, and Path Tracing is last because it is the one
		// row that can never be chosen.
		EGNSettingKind::Reflex,
		EGNSettingKind::Nanite,
		EGNSettingKind::PathTracing,
		// ⛔ APPENDED LAST, ordinal 17, for the same reason the three above are:
		// the ordinal is persisted in GameUserSettings.ini on player disks and
		// must not move. It is an INTERFACE row rather than a graphics one and
		// reads oddly after a greyed Path Tracing row - accepted deliberately,
		// because appending to the LIST as well as the enum is what keeps a
		// saved ordinal and a screen position from ever disagreeing.
		EGNSettingKind::SubtitleScale,
		// ⛔ APPENDED LAST, ordinal 18, for the same reason as SubtitleScale
		// above: the ordinal is persisted in GameUserSettings.ini (as
		// DifficultyPreset) and the list position must stay in step with the
		// enum. A gameplay row after a greyed Path Tracing row reads oddly,
		// accepted deliberately for the same ordinal-stability rule.
		EGNSettingKind::Difficulty
	};
}

TArray<EGNScalarKind> UGNMenuSystem::GetScalarSettingRows() const
{
	return TArray<EGNScalarKind>
	{
		EGNScalarKind::HDRPaperWhiteNits,
		EGNScalarKind::HDRPeakNits,
		EGNScalarKind::HDRUILevel,
		// Appended, and FIRST of the two in reading order on purpose: music is
		// the lane a player reaches for after a night, master is the one they
		// reach for once. See the enum comments for why appending is mandatory.
		EGNScalarKind::MusicVolume,
		EGNScalarKind::MasterVolume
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

		// A REAL HARDWARE GATE, and this line is the whole point of the probe
		// block above. It used to ask IsRayReconstructionAvailable(), which is a
		// question about this project's own settings plus whether the DLSS plugin
		// loaded - so on this project's own "Low (No RTX Features)" tier it
		// answered TRUE and offered a player on a no-RT card three ray-traced
		// features. NotOnThisHardware is a claim about the GPU, and this now
		// asks the GPU, through the same two globals the engine's own boot gate
		// reads (RenderUtils.cpp:1217; the 5.8.3 number was :1028).
		//
		// Probe 3 (is RT running RIGHT NOW) is deliberately not part of it: it
		// gates nothing here, and folding it in would grey the row out for a
		// player who has RT switched off - i.e. it would make RT impossible to
		// turn on. The row reports the STORED modes (SelectedIndex above), and
		// probe 3 is spent in CommitRow instead, as the pre-apply runtime
		// receipt, so "the click changed nothing visible" is diagnosable from
		// one log line. (This comment used to claim probe 3 was "what
		// SelectedIndex would need", which was false and is why the probe read
		// as dead code.)
		//
		// What this gate does NOT cover, and the reason the row is still not proof
		// that RT runs: r.RayTracing.Scene.BuildMode is 0 at the dev box's own tier
		// (Config/DefaultScalability.ini:256, inside [GlobalIlluminationQuality@2],
		// and ApplyQualityTier maps Reference -> 2). No RT scene, no RT passes,
		// whatever these three writable cvars say. Writing it belongs to the
		// settings class - this file writes no cvar, and GNMenuSystem.h:12-17 is
		// the rule that says why.
		if (!GNMenuPrivate::IsRTFeatureHardwareAvailable())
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
		// ⛔ THE STORED VALUE CAN BE AN ALIAS, AND THE ROW USED TO LIE ABOUT IT.
		// The list above is one entry per delivered behaviour, so a config that
		// stores one of the five non-representative DLSS rows (legal, and kept
		// legal on purpose) matches nothing here, FindIndex returns INDEX_NONE,
		// and GNMenuWidget.cpp:875-881 renders INDEX_NONE as "not set" — while
		// DLSS Super Resolution is exactly what is running. Measured on the
		// committed whole-page render against `AAMode=DLSSUltraPerf`
		// (Saved\Config\WindowsEditor\GameUserSettings.ini:42), audit P1-7.
		//
		// Resolving the alias is the settings class's job — see the comment on
		// the list two blocks up for why this file must not re-derive it.
		if (Row.SelectedIndex == INDEX_NONE)
		{
			Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues,
				static_cast<int32>(Settings->GetRepresentativeAAMode(Settings->GetAAMode())));
		}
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
		// A DLSS Ray Reconstruction row needs BOTH halves, and until now it had
		// only one. IsRayReconstructionAvailable() answers the plugin half (did
		// DLSS register its denoiser cvar). It cannot answer the signal half: a
		// denoiser with no ray-traced input has nothing to denoise, and on a card
		// with no RT cores the row was offering exactly that. Probes 1 and 2 are
		// the signal half, straight off the GPU.
		//
		// Probe 3 stays out of this too, for the same reason as the composite RT
		// row: a gate that folds in whether the feature is currently ON makes the
		// feature impossible to switch on.
		if (!Settings->IsRayReconstructionAvailable()
			|| !GNMenuPrivate::IsRTFeatureHardwareAvailable())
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

	case EGNSettingKind::Reflex:
	{
		// THE ROW THAT WAS MISSING IN THREE PLACES, NOT ONE.
		//
		// EGNSettingKind::Reflex is ordinal 14 (GNMenuSystem.h:298-307) and the enum
		// member, GNSettingKindName's arm (GNMenuSystem.cpp:534) and the whole
		// settings surface behind it - IsReflexAvailable, GetSupportedReflexModes,
		// GetReflexMode, SetReflexMode, GetAppliedReflexMode, ApplyReflexSettings
		// (GNGameUserSettings.h:789-862) - all existed and worked. What did not
		// exist was any way for a PLAYER to reach them, because this switch had no
		// arm for the kind. The prior lane recorded the row list as the only gap;
		// it is one of three, and the other two are worse than an absent row:
		//
		//   * GetDiscreteSettingRows() never listed it, so the settings screen
		//     never built a widget for it.
//   * THIS switch had no arm either, and a switch with no default: means an
	//     unhandled kind leaves Row with bSelectable=true and
	//     Blocker=Available - both set unconditionally at :2018-2019 - and an
		//     EMPTY OptionValues. So the row would have reported itself as
		//     AVAILABLE while offering no options at all: a dropdown with nothing
		//     in it, claimed to be working.
//   * CommitRow had no arm either, which is the fall-through the PathTracing
	//     case below documents at :2728-2744: it would ApplyAndSaveSettings,
	//     inherit the PREVIOUS row's DidLastApplyTakeEffect(), and log
	//     `applied=1` for a setting it never wrote.
		//
		// All three are fixed here, and the three-way pattern is the same one the
		// Frame Generation row uses below, because Reflex is the same SHAPE as FG:
		// an enum with three ordinals that are also the cvar's own range, filtered
		// by a plugin support list rather than offered raw.
		const TArray<EGN_ReflexMode> Supported = Settings->GetSupportedReflexModes();
		for (const EGN_ReflexMode Mode : Supported)
		{
			Row.OptionValues.Add(static_cast<int32>(Mode));
		}

		// GetReflexMode(), NOT GetAppliedReflexMode(), for the same reason FG uses
		// GetFrameGenMode(): the dropdown shows what the PLAYER CHOSE. And for
		// Reflex that distinction is not academic - GNGameUserSettings.h:828-847
		// spells out that GetReflexMode() reads the requested mode while
		// GetAppliedReflexMode() decodes what the plugin is actually running, and
		// the two can disagree because t.Streamline.Reflex.Auto is ECVF_ReadOnly
		// (StreamlineReflex.cpp:223, :277) and the Auto path forces Reflex On
		// regardless of what was asked for. A dropdown that showed the decoded
		// value would snap back to "On" under a player who had chosen Boost, and
		// the fix they would reach for is to click it again.
		Row.SelectedIndex = GNMenuPrivate::FindIndex(
			Row.OptionValues, static_cast<int32>(Settings->GetReflexMode()));

		// Two greys, and the second one is the FG rule rather than a reflex on FG:
		// a feature the hardware cannot run, and a feature with nothing to choose
		// between. GetSupportedReflexModes() is documented as never empty and
		// always containing Off (GNGameUserSettings.h:794-802), so Num() <= 1
		// means "this build offers exactly one mode" - a row with a single option
		// is a dropdown that cannot be changed, which is the setting-page defect
		// this project already shipped once.
		if (!Settings->IsReflexAvailable() || Row.OptionValues.Num() <= 1)
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;
	}

	case EGNSettingKind::Nanite:
	{
		// A GENUINE TWO-STATE ROW, and the first honest statement about Nanite
		// this project has made. What was true before this row existed,
		// measured this session in the installed 5.8.3 tree:
		//
		//   * r.Nanite IS a registered console variable, and it is NOT
		//     read-only. Runtime/Engine/Private/StaticMeshSceneProxy.cpp:109-117
		//     in the 5.9 tree (the 5.8.3 range was :109-118; the 5.9 text
		//     differs only in the unused lambda parameter name):
		//         TAutoConsoleVariable<int32> CVarRenderNaniteMeshes(
		//             TEXT("r.Nanite"),
		//             1,
		//             TEXT("Render static meshes using Nanite."),
		//             FConsoleVariableDelegate::CreateLambda([](IConsoleVariable*)
		//                 { FGlobalComponentRecreateRenderStateContext Context; }),
		//             ECVF_Scalability | ECVF_RenderThreadSafe);
		//     ECVF_Scalability, default 1, and it CARRIES AN OnChanged DELEGATE.
		//
		//     ? THIS REFUTES THE AUDIT THAT SAID NO WRITABLE NANITE CVAR EXISTS.
		//     Research/rt_userselectable_audit_2026-10-04.md section 5.2 row S6
		//     says "writable cvar does not exist" and rests it on
		//     r.Nanite.ProjectEnabled being ECVF_ReadOnly. That is true OF THAT
		//     CVAR and irrelevant to the question: the runtime master is
		//     r.Nanite, it is writable, and a scan for the literal "r.Nanite"
		//     misses it because a registration site and a read site are
		//     indistinguishable in a text search.
		//
		//   * NANITE IS ALREADY ON in the shipped build, from two independent
		//     defaults: r.Nanite defaults to 1 (StaticMeshSceneProxy.cpp:111)
		//     and Config/DefaultEngine.ini:243 sets r.Nanite.ProjectEnabled=True.
		//     So SelectedIndex starts at 1 and the row tells the truth about the
		//     present rather than proposing a change nobody asked for.
		//
		//   * ITS Off STATE IS MEANINGFUL, which is what makes a toggle honest
		//     rather than decorative: Config/DefaultEngine.ini:20 sets
		//     bGenerateNaniteFallbackMeshes=True, so every Nanite mesh in this
		//     project has a fallback mesh to become. Off does not mean the
		//     geometry disappears.
		//
		//   * AND IT TAKES EFFECT IMMEDIATELY, which is the whole difference
		//     from the four read-only masters. The OnChanged delegate builds a
		//     FGlobalComponentRecreateRenderStateContext, so every primitive is
		//     rebuilt against the new value in the same frame. No restart, no
		//     "relaunch to apply" note, no silent no-op.
		Row.OptionValues.Add(0);
		Row.OptionValues.Add(1);
		Row.SelectedIndex = Settings->IsNaniteEnabled() ? 1 : 0;
		//
		// Gated on probe 5 ONLY (GetSupportsNanite, the hardware/platform flag).
		// Probe 6 (UseNanite) folds in r.Nanite's CURRENT value among other
		// things, so gating on it would grey the row the moment the player
		// switched Nanite off - the row would become the one control that
		// cannot undo its own last change. Probe 6 is not discarded: the commit
		// branch below logs it, so a toggle whose effect cannot otherwise be
		// observed still says what it did.
		if (!GNMenuPrivate::IsNaniteSupported())
		{
			Row.bSelectable = false;
			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
		}
		break;
	}

	case EGNSettingKind::PathTracing:
	{
		// OFF IS THE ONLY OPTION, AND THAT IS NOT A PLACEHOLDER. Two-state was
		// the wrong question. The real problem is that there is NO CVAR TO
		// WRITE, which three independent engine sites establish:
		//
		//   1. The path tracer is entered from exactly one place, and it is a
		//      SHOW FLAG, not a cvar -
		//      Runtime/Renderer/Private/DeferredShadingRenderer.cpp:4113-4114:
		//          if (ViewFamily.EngineShowFlags.PathTracing
		//              && FDataDrivenShaderPlatformInfo::GetSupportsPathTracing(Scene->GetShaderPlatform()))
		//          { ... RenderPathTracing(...); }
		//   2. That show flag is set from a view mode and nowhere else -
		//      Runtime/Engine/Private/ShowFlags.cpp:437:
		//          EngineShowFlags.SetPathTracing(ViewModeIndex == VMI_PathTracing);
		//   3. VMI_PathTracing is bound only by EDITOR surfaces -
		//      SLevelViewport.cpp:2014, SEditorViewport.cpp:691,
		//      SSCSEditorViewport.cpp:73, UnrealEdViewportToolbar.cpp:1901-1903 -
		//      and the game client falls back to VMI_Lit instead
		//      (GameViewportClient.cpp:4752-4761).
		//
		// So r.PathTracing is NOT "render with the path tracer". Its own help
		// text says what it is (PathTracing.cpp:10): "Enables the path tracing
		// renderer (to guard the compilation of path tracer specific material
		// permutations)". It is a shader-permutation guard, ECVF_ReadOnly
		// (PathTracing.cpp:11), read at boot by UnrealEngine.cpp:3913 to decide
		// whether to load energy textures. A row that offered On/Off and wrote
		// it would be a switch that flips a field and changes no pixels - the
		// defect class this project has now been bitten by four separate times.
		//
		// WHY NOT GATED ON HARDWARE: probe 4 (GetSupportsPathTracing) is TRUE on
		// this RTX 3070, so gating on it would report the row selectable and
		// then refuse it on click, which is worse than grey. WHY NOT
		// QueryFailed: nothing failed. WHY NOT NotActiveOnThisDisplay: the
		// display is irrelevant to a renderer. The blocker this row needs did
		// not exist, so NotInThisBuild is appended to EGNSettingBlocker - and
		// its player-facing sentence is the UI lane's to write, per the
		// no-player-facing-copy rule at GNMenuSystem.h:78-83.
		Row.OptionValues.Add(0);
		Row.SelectedIndex = 0;
		Row.bSelectable = false;
		Row.Blocker = EGNSettingBlocker::NotInThisBuild;
		break;
	}

	case EGNSettingKind::SubtitleScale:
	{
		// Four named steps, straight from the enum that persists them. No
		// hardware probe and no blocker: the only thing this row needs in order
		// to work is a subtitle widget, and that is a class this build always
		// has. It is therefore the one row on the page that cannot be greyed.
		const int32 MaxOrdinal = static_cast<int32>(EGN_SubtitleScale::ExtraLarge);
		for (int32 Ordinal = 0; Ordinal <= MaxOrdinal; ++Ordinal)
		{
			Row.OptionValues.Add(Ordinal);
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues,
			static_cast<int32>(Settings->GetSubtitleScale()));
		if (Row.SelectedIndex == INDEX_NONE)
		{
			// A config from a newer build can carry an ordinal this one does not
			// know. The settings class's own reader falls back to Normal, so the
			// row shows what is actually in effect rather than "not set".
			Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues,
				static_cast<int32>(EGN_SubtitleScale::Normal));
		}
		break;
	}

	case EGNSettingKind::Difficulty:
	{
		// Four named presets, straight from the enum that persists them. No
		// hardware probe and no blocker: a difficulty is a data table, so this
		// row cannot be greyed. The fallback is Normal (ordinal 1), not Easy
		// (ordinal 0): the settings class's own reader clamps an unknown ordinal
		// to Normal (GNGameUserSettings.cpp:3933-3958), so the row shows what is
		// actually in effect rather than "not set".
		const int32 MaxOrdinal = static_cast<int32>(EGNDifficulty::Nightmare);
		for (int32 Ordinal = 0; Ordinal <= MaxOrdinal; ++Ordinal)
		{
			Row.OptionValues.Add(Ordinal);
		}
		Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues,
			static_cast<int32>(Settings->GetDifficultyPreset()));
		if (Row.SelectedIndex == INDEX_NONE)
		{
			Row.SelectedIndex = GNMenuPrivate::FindIndex(Row.OptionValues,
				static_cast<int32>(EGNDifficulty::Normal));
		}
		break;
	}
	} // <- the switch terminator. It used to sit here, right after HDROutput's
	// break, and stayed there when the Nanite and PathTracing cases were appended
	// BELOW it - so both new cases were outside the switch and MSVC reported
	// "illegal case" on each plus an "illegal break" on the break that ended the
	// HDROutput case it had just orphaned. Four of the eight errors in this file
	// were that one misplaced brace. The Nanite and PathTracing cases keep their
	// own braces (they scope case-local names) unlike every other case here,
	// which is why this closing brace is not adjacent to its own case body.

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
	// ⛔ THE BOUNDS CHECK IS HERE, not only in SelectSetting (RV06-14). This
	// function's header doc claimed a bounds-check it did not perform: the next
	// statement indexes the array, and the only check lived in the single
	// caller. A second caller, or a reorder, would have made that a silent
	// out-of-range read in Shipping (checkSlow compiled out).
	if (!Row.OptionValues.IsValidIndex(OptionIndex))
	{
		LogRefusal(EGNMenuAction::None, What, TEXT("commit-index-out-of-range"));
		return false;
	}

	// The VALUE, not the index. The row was resolved from the settings object
	// one call ago, and a row rebuilt from a stale read must not be able to
	// write a value the list no longer offers.
	const int32 Value = Row.OptionValues[OptionIndex];

	// READ THE CVARS BEFORE THE SWITCH, not after it and not inside the arms.
	// Inside an arm it would be too late for that arm, and after the apply it
	// would only ever be able to report `before == after` - which is the one
	// pair of values that cannot tell a working toggle from a dead one.
	const TArray<FGNCVarReading> CVarBefore = SnapshotRowCVars(Row.Kind);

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
		// THE RECEIPT for this row, mirroring the Nanite arm below. The three
		// stored switches say what was ASKED; IsRayTracingUsableNow() is the
		// renderer's own answer to "is RT running right now". Before this the
		// probe had zero call sites, so the row's runtime effect was
		// unobservable and the probe read as dead design.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] menu rt pre-apply requested=%d runtime_now=%d hardware=%d"),
			Value,
			GNMenuPrivate::IsRayTracingUsableNow() ? 1 : 0,
			GNMenuPrivate::IsRTFeatureHardwareAvailable() ? 1 : 0);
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

	case EGNSettingKind::Reflex:
		// Not an inlined cvar write, and the reason is the same one that keeps
		// AA, Ray Reconstruction, Nanite and the RT rows out of this switch:
		// SetReflexMode is a FIELD write that does not apply
		// (GNGameUserSettings.h:817-822), and UStreamlineLibraryReflex is the
		// only writer that can translate EGN_ReflexMode into the cvar's own
		// 0..2 range at ECVF_SetByCommandline (GNGameUserSettings.h:749-756,
		// StreamlineReflex.cpp:199, :259, :263, :267). Writing the cvar here would
		// put a third ordinal vocabulary in the project for the same switch - the
		// exact drift GetSupportedReflexModes exists to prevent.
		//
		// The apply itself arrives through ApplyAndSaveSettings() below, which is
		// what reaches ApplyReflexSettings(). That ordering is load-bearing and is
		// why the field write must come first.
		Settings.SetReflexMode(static_cast<EGN_ReflexMode>(Value));
		break;

	case EGNSettingKind::Nanite:
		// Not an inlined field write, for the same reason the AA and Ray
		// Reconstruction rows are not (GNMenuSystem.h:288-293): the
		// class has to own the cvar AND report whether the write landed, because
		// ECVF_Scalability is 0x02 and DefaultScalability.ini can own
		// r.Nanite.ProjectEnabled out from under a menu. SetNaniteEnabled() is
		// the single owner; this row is not a second writer.
		Settings.SetNaniteEnabled(Value != 0);
		// Probe 6, spent here rather than in DescribeSetting. It is the ONLY
		// place a [GNLog] line can carry the engine's own verdict on whether the
		// toggle changed anything, and that is the receipt this whole feature has
		// never had: 0 rows in the project have ever logged their runtime effect.
		// Written BEFORE the apply so the pair brackets it - the second number is
		// the verdict the renderer will use on the next frame, because
		// UseNanite() re-reads r.Nanite on every call (RenderUtils.cpp:1480-1482).
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] menu nanite pre-apply requested=%d runtime_now=%d hardware=%d"),
			Value,
			GNMenuPrivate::IsNaniteUsableNow() ? 1 : 0,
			GNMenuPrivate::IsNaniteSupported() ? 1 : 0);
		break;

	case EGNSettingKind::PathTracing:
		// UNREACHABLE BY CONSTRUCTION, and that is the point. DescribeSetting
		// sets bSelectable = false unconditionally, so SelectSetting refuses at
		// its row-unavailable guard before it can reach here. The case exists
		// anyway, and it exists for a specific reason worth naming: CommitRow's
		// switch has no default:, so an unhandled EGNSettingKind falls straight
		// through to ApplyAndSaveSettings() and then asserts on
		// DidLastApplyTakeEffect() - i.e. it reports the PREVIOUS apply as this
		// row's success. That is the FrameGeneration defect shape, and the only
		// cure is an exhaustive switch. So this arm refuses in its own words
		// rather than falling through.
		LogRefusal(EGNMenuAction::None, What,
			TEXT("no-cvar-to-write-path-tracing-is-a-view-mode-in-5.8"));
		return false;

	case EGNSettingKind::SubtitleScale:
	{
		// ⛔ THIS ARM RETURNS EARLY, AND THE EARLY RETURN IS THE DESIGN.
		// Every other row's value is a cvar, so the shared tail (ApplyAndSave →
		// DidLastApplyTakeEffect) is what makes it live. This row writes no
		// cvar: UGNSubtitleWidget polls UGNGameUserSettings::SubtitleScale on
		// its next tick and rescales itself, so the SAVE is the whole effect.
		// Letting it fall into the shared tail would also give it a false
		// failure channel - DidLastApplyTakeEffect reports the last GRAPHICS
		// apply, and a graphics cvar refused elsewhere on the machine would make
		// a font-size click report "apply-did-not-take-effect".
		const int32 MaxOrdinal = static_cast<int32>(EGN_SubtitleScale::ExtraLarge);
		if (Value < 0 || Value > MaxOrdinal)
		{
			LogRefusal(EGNMenuAction::None, What, TEXT("subtitle-scale-ordinal-out-of-range"));
			return false;
		}

		Settings.SetSubtitleScale(static_cast<EGN_SubtitleScale>(Value));
		// SaveSettings rather than ApplyAndSaveSettings: nothing in
		// ApplyNonResolutionSettings reads this field, so applying the graphics
		// stack would be work with no consumer.
		Settings.SaveSettings();
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu setting row=%s value=%d applied=1"),
			What, Value);
		return true;
	}

	case EGNSettingKind::Difficulty:
	{
		// ⛔ THIS ARM RETURNS EARLY, for the same reason as SubtitleScale above:
		// this row writes no cvar. AGNThreat reads GetDifficultyPreset() in
		// BeginPlay (GNGameUserSettings.h:1702-1707), so the SAVE is the whole
		// effect and the shared tail (ApplyAndSaveSettings -> DidLastApplyTakeEffect)
		// would only add a false failure channel from the graphics apply.
		const int32 MaxOrdinal = static_cast<int32>(EGNDifficulty::Nightmare);
		if (Value < 0 || Value > MaxOrdinal)
		{
			LogRefusal(EGNMenuAction::None, What, TEXT("difficulty-ordinal-out-of-range"));
			return false;
		}
		Settings.SetDifficultyPreset(static_cast<EGNDifficulty>(Value));
		// The setter does not save (GNGameUserSettings.cpp:3946-3953); SaveSettings
		// -> SaveConfig writes DifficultyPreset= into GameUserSettings.ini.
		Settings.SaveSettings();
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu setting row=%s value=%d applied=1"),
			What, Value);
		return true;
	}
	} // <- the switch terminator, and the SECOND misplaced brace of the same two.
	// See the note on the matching brace at the end of DescribeSetting: this one
	// also stayed behind after HDROutput when the two cases were appended below
	// it, which put Nanite and PathTracing outside CommitRow's switch. That is
	// the fall-through the PathTracing comment above warns about, made real.

	ApplyAndSaveSettings();

	// ? LOGGED BEFORE THE VERDICT, AND ON BOTH PATHS, DELIBERATELY.
	//
	// The obvious place is next to the applied=1 line further down, and that
	// would be wrong twice. First, that line is only reached when the apply
	// verified - so a row whose apply FAILED would produce no per-cvar evidence
	// at all, which is precisely the run in which you most want to know which
	// cvar refused. Second, the refusal reason this switch already logs
	// (apply-did-not-take-effect) names no cvar, because SetGNCVarInt's own
	// report is aggregated into a bool.
	//
	// So this sits between the apply and the check, and emits one line per cvar
	// either way. `changed=0` on a row that then reports applied=1 is a real and
	// diagnosable state: the row reports success and the cvars it is supposed to
	// own did not move, which means the apply reached a different function than
	// the snapshot names.
	LogRowCVarEffect(What, CVarBefore);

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

bool UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind Kind)
{
	// The gate, as one predicate rather than a condition inside DescribeScalar,
	// because it is now a question with two possible answers and a test that can
	// see it: every scalar row used to be an HDR row, so "gate the scalars" was
	// correct by accident. The volume rows are the first non-HDR scalars, and on
	// this machine (HDR off for good: r.AllowHDR is ECVF_ReadOnly, default 0)
	// inheriting the gate would make both of them permanently grey - a control
	// the player can see and cannot use.
	return Kind == EGNScalarKind::HDRPaperWhiteNits
		|| Kind == EGNScalarKind::HDRPeakNits
		|| Kind == EGNScalarKind::HDRUILevel;
}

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

	case EGNScalarKind::MusicVolume:
		// The lane the ratio complaint was about. Range and clamp come from the
		// settings class itself, so the row cannot advertise a value its own
		// setter would refuse to reproduce.
		Scalar.Value = Settings->GetMusicLoudnessDb();
		Scalar.MinValue = UGNGameUserSettings::GetMinMusicLoudnessDb();
		Scalar.MaxValue = UGNGameUserSettings::GetMaxMusicLoudnessDb();
		break;

	case EGNScalarKind::MasterVolume:
		// -60..+12, the pair MasterLoudnessDb's own UPROPERTY meta advertises.
		// -60 is the mute floor the class documents; +12 is the same modest
		// boost ceiling, and both are stated here rather than read back because
		// the class has no min/max accessors for this one.
		Scalar.Value = Settings->GetMasterLoudnessDb();
		Scalar.MinValue = -60.0f;
		Scalar.MaxValue = 12.0f;
		break;
	}

	// The three HDR-* rows are HDR-OUTPUT numbers. On an SDR path they are
	// stored but not emitted, so a live slider there would move a number the
	// frame does not read — which is the failure UGNNitCalibration's own doc
	// calls "the player's slider is decorative" (GNNitCalibration.h:22-26).
	// Grey them, and report WHICH state the display is in rather than leaving a
	// dead control.
	//
	// ⛔ The VOLUME rows must not inherit that gate, and before they existed it
	// could not be told apart: every scalar was an HDR scalar, so "gate the
	// scalars" and "gate the HDR rows" were the same sentence. They are not any
	// more. On this machine HDR is off for good (r.AllowHDR is ECVF_ReadOnly,
	// default 0 — rendering-and-dlss.md section 4), so an inherited gate would
	// have shipped a volume slider that cannot be moved on exactly the build a
	// player has, which is the decorative-slider defect this comment exists to
	// prevent.
	const bool bIsHDRRow = IsHDROnlyScalar(Kind);

	if (!bIsHDRRow || Settings->IsHDRActive())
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

	case EGNScalarKind::MusicVolume:
		// Stored, clamped by the setter to the same pair the row advertised, and
		// picked up by UGNAudioDirector::RefreshPlayerMusicTrim on the next tick.
		// Deliberately NOT pushed into the director here: the menu knows nothing
		// about the audio subsystem, and one pull per frame is the cheaper and
		// less brittle direction.
		Settings->SetMusicLoudnessDb(Clamped);
		break;

	case EGNScalarKind::MasterVolume:
		// Has an immediate device side effect by design (SetMasterLoudnessDb ->
		// SetTransientPrimaryVolume), which is why this row needs no tick path.
		Settings->SetMasterLoudnessDb(Clamped);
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

// ===========================================================================
// gn.night.autoplay  -  unattended-playback affordance (added 2026-10-01)
// ===========================================================================
//
// WHY THIS EXISTS - and it is not a harness.
//
// The front end is a hard gate on unattended evidence. On boot the game mode
// presents the main menu and the menu PAUSES the world:
//
//   [GNLog] menu world paused=1
//   [GNLog] menu state=MainMenu paused=1 origin=MainMenu
//   [GNLog] main menu presented level=L_ParkNight ... night_started=1
//
// A paused world does not tick, so the night clock (GrandpaNightGameMode.cpp:929,
// `CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour`) never advances, no
// AI ticks, no audio beat fires, and dawn is unreachable unattended. Measured in
// both routes this session: -game froze at 2760 log lines with the world frame
// counter stuck at [116], and PIE froze identically.
//
// No console command dismisses the menu, and no console command can reach an
// input API. The engine DOES have one -
// APlayerController::InputKey(const FInputKeyParams&) at
// GameFramework/PlayerController.h:1787 - but it is not reachable from a console
// command, and the only input route that WAS reachable (a Slate inspector
// toolset, which drives the editor window's widget tree with
// ProcessKeyCharEvent / ProcessMouseButtonDownEvent) does not see this menu: the
// menu is a UMG widget inside the game's viewport, and that tree renders the 3D
// viewport as a childless splitter. PressKey on the focused element returned
// true and changed nothing.
//
// So this command performs EXACTLY the call the menu's own Play row makes -
// UGNMenuSystem::CloseMenu() - on the core ticker, once a game world exists.
// That is a front-end dismissal and nothing more: it sets no game state, touches
// no actor, forges no outcome, and asserts nothing. Everything measured after
// it is the engine running the real night.
//
// It prints the one fact that decides whether the run is real at all:
//
//   [GNLog] autoplay world=<name> map=<map> menu_open=<0|1> paused=<0|1>
//                 -> menu_open=<0|1> paused=<0|1> attempt=<n>
//
// paused=0 on the 'after' side, followed by a rising night clock, is the proof
// that the pause is gone and the log below it is a game rather than a paused
// screenshot. If menu_open stays 1 the dismissal did not take and nothing after
// it may be reported as gameplay.

namespace
{
	/** The one game world to act on: a PIE world if there is one, else the first
	 *  game world. Deliberately not GWorld, which is the editor world whenever
	 *  PIE is running. */
	UWorld* GNFindPlayableWorld()
	{
		if (GEngine == nullptr)
		{
			return nullptr;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType == EWorldType::PIE && Ctx.World() != nullptr)
			{
				return Ctx.World();
			}
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if ((Ctx.WorldType == EWorldType::Game || Ctx.WorldType == EWorldType::GamePreview)
				&& Ctx.World() != nullptr)
			{
				return Ctx.World();
			}
		}
		return nullptr;
	}

	UGNMenuSystem* GNResolvePlayableMenu(UWorld* World)
	{
		if (World == nullptr)
		{
			return nullptr;
		}
		UGameInstance* const GI = World->GetGameInstance();
		return GI != nullptr ? GI->GetSubsystem<UGNMenuSystem>() : nullptr;
	}

FTSTicker::FDelegateHandle GNAutoplayHandle;
	int32 GNAutoplayAttempts = 0;

	/** Seconds spent waiting for the requested dismissal to land. CloseMenu only
	 *  RECORDS the intent when there is no PlayerController yet (the menu
	 *  system's retry ticker applies it up to 0.1 s later), so reading the world
	 *  on the same tick as the call and declaring GAVE UP reported a dismissal
	 *  that was still in flight (RV06-15). */
	float GNAutoplayStuckSeconds = 0.0f;

	/** How long the dismissal may take before the run is reported as blocked.
	 *  Well under the menu system's own 5 s pending timeout, so a REAL refusal
	 *  is still reported by the GAVE UP line rather than swallowed. */
	constexpr float GNAutoplayStuckGrace = 1.0f;

	bool GNNightAutoplayTick(float DeltaSeconds)
	{
		++GNAutoplayAttempts;

		UWorld* const World = GNFindPlayableWorld();
		if (World == nullptr)
		{
			if (GNAutoplayAttempts % 600 == 0)
			{
				UE_LOG(LogGNLog, Log, TEXT("[GNLog] autoplay waiting for a game world, attempt=%d"), GNAutoplayAttempts);
			}
			return true; // keep waiting
		}

		UGNMenuSystem* const Menu = GNResolvePlayableMenu(World);
		const bool bMenuBefore = Menu != nullptr && Menu->IsMenuOpen();
		const bool bPausedBefore = World->IsPaused();

		if (Menu == nullptr)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] autoplay REFUSED world=%s map=%s reason=no-UGNMenuSystem-on-the-game-instance"),
				*World->GetName(), *World->GetMapName());
			return false; // stop: retrying cannot fix a missing subsystem
		}

		if (bMenuBefore)
		{
			Menu->CloseMenu();
		}

		const bool bMenuAfter = Menu->IsMenuOpen();
		const bool bPausedAfter = World->IsPaused();

		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] autoplay world=%s map=%s menu_open=%d paused=%d -> menu_open=%d paused=%d attempt=%d"),
			*World->GetName(), *World->GetMapName(),
			bMenuBefore ? 1 : 0, bPausedBefore ? 1 : 0,
			bMenuAfter ? 1 : 0, bPausedAfter ? 1 : 0, GNAutoplayAttempts);

		if (bMenuAfter || bPausedAfter)
		{
			// The dismissal did not take YET. Give the menu system's own retry a
			// moment before declaring the run blocked: on the no-PC path
			// CloseMenu only RECORDS the intent, so the old code read the world
			// on the same tick and gave up on a dismissal still in flight.
			const bool bFirstStuck = (GNAutoplayStuckSeconds <= 0.0f);
			GNAutoplayStuckSeconds += DeltaSeconds;

			if (GNAutoplayStuckSeconds < GNAutoplayStuckGrace)
			{
				if (bFirstStuck)
				{
					UE_LOG(LogGNLog, Log,
						TEXT("[GNLog] autoplay dismissal in flight menu_open=%d paused=%d"),
						bMenuAfter ? 1 : 0, bPausedAfter ? 1 : 0);
				}
				return true; // keep ticking inside the grace
			}

			// Still not dismissed after the grace. Stop rather than spin, so the
			// run is reported as blocked instead of as a night that quietly did
			// nothing - and report the OBSERVED state rather than only "paused".
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] autoplay GAVE UP after %d attempts (%.1f s): menu_open=%d paused=%d, so the night clock cannot advance. Nothing below this line is gameplay."),
				GNAutoplayAttempts, GNAutoplayStuckSeconds,
				bMenuAfter ? 1 : 0, bPausedAfter ? 1 : 0);
			return false;
		}

		GNAutoplayStuckSeconds = 0.0f;
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night."));
		return false;
	}
}

static FAutoConsoleCommand GNNightAutoplayCmd(
	TEXT("gn.night.autoplay"),
	TEXT("Dismiss the front end once a game world exists, and print whether the world is actually unpaused.\n")
	TEXT("This is the same call the menu's Play row makes (UGNMenuSystem::CloseMenu). It sets no game\n")
	TEXT("state and forges no outcome; it exists only because a paused world cannot tick, so an\n")
	TEXT("unattended run cannot otherwise reach dawn. Requires a game world to already be starting\n")
	TEXT("(PIE or -game) - run it from -ExecCmds and it waits for one."),
	FConsoleCommandDelegate::CreateLambda([]()
	{
		GNAutoplayAttempts = 0;
		GNAutoplayStuckSeconds = 0.0f;
		if (!GNAutoplayHandle.IsValid())
		{
			// The CORE ticker, not the world's: a paused world does not tick its
			// own tickers, so a world ticker could never perform the dismissal
			// that unpauses it. That ordering is the whole reason this command
			// needs a ticker at all.
			GNAutoplayHandle = FTSTicker::GetCoreTicker().AddTicker(
				FTickerDelegate::CreateStatic(&GNNightAutoplayTick), 0.0f);
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] autoplay armed on the core ticker"));
		}
		else
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] autoplay already armed, ignoring the repeat"));
		}
	}));
// ===========================================================================
// Controls rebind
//
// WHY THIS LAYER EXISTS, and it is an engine fact rather than a preference.
// UE 5.9 ships a player-facing rebinding system, UEnhancedInputUserSettings, and
// it cannot serve this project. That system only manages mappings whose
// FEnhancedActionKeyMapping::IsPlayerMappable() is true, which requires the
// mapping's PlayerMappableKeySettings (protected, editor-authored) and, for an
// action-level default, UInputAction::PlayerMappableKeySettings; its registration
// walk explicitly SKIPS everything else
// (EnhancedInputUserSettings.cpp:1631-1730). Every action and mapping in this
// game is built in C++ at pawn construction (GNCharacter.cpp:233-331), so no
// mapping carries that metadata and the registry would see an empty action set.
//
// What the engine DOES expose is enough for a real runtime remap, and it is
// what this file uses:
//   UInputMappingContext::GetMapping(int32) returns a MUTABLE
//     FEnhancedActionKeyMapping& (InputMappingContext.h:220), and
//     FEnhancedActionKeyMapping::Key is a public UPROPERTY
//     (EnhancedActionKeyMapping.h:105-107).
//   UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext is the
//     rebuild call the plugin actually ships (EnhancedInputLibrary.h:37); it
//     filters to subsystems whose HasMappingContext() names the edited context
//     and forwards to IEnhancedInputSubsystemInterface::
//     RequestRebuildControlMappings (EnhancedInputSubsystemInterface.h:336).
//     ⛔ InputMappingContext.h:217 tells you to call
//     RequestRebuildControlMappingsForContext - a function that exists nowhere
//     in the 5.9 source. The comment is stale; the compiler is the authority.
//
// Editing the mapping IN PLACE is deliberate: unmapping and re-mapping would
// drop the mapping's Triggers and Modifiers, and AGNCharacter's movement
// mappings carry swizzles and negations that turn one 2D axis into W/S/A/D.
// A remap that silently removes strafing is worse than no remap at all.
//
// WHERE IT IS APPLIED. Not on the class default object: FObjectInitializer's
// subobject instancing only copies CDO subobjects for Blueprint-generated
// classes (UObjectGlobals.cpp:4435, call site :4329; bInitPropsWithArchetype
// requires CLASS_CompiledFromBlueprint), and AGNCharacter is native, so its
// instances re-run the constructor and build a fresh IMC. The target is
// therefore the LIVE pawn's own DefaultMappingContext, resolved through the
// local player controller, at world initialisation and at every menu open.
// ===========================================================================

namespace
{
	/** A verb is editable when the authored table gives it exactly one key, that
	 *  key is a keyboard key, and no OTHER owner publishes that key.
	 *
	 *  Data-derived on purpose: the moment a verb gains or loses a binding in
	 *  AGNCharacter::ControlLegend this predicate follows it, so the fixed set
	 *  cannot drift from the table that binds. The two exclusions are named
	 *  because each would be a real defect if it were editable:
	 *
	 *  GNIA_Menu (Escape) is the way OUT of every screen. A player who rebinds
	 *  it to a key the game does not route, or to a key another verb owns, can
	 *  lock themselves in a paused world.
	 *
	 *  GNIA_Interact (R) is published through AGNCharacter::GetInteractKey(),
	 *  a static that returns the literal EKeys::R and is read by the note
	 *  actor's prompt as well as by the MapKey call. Rebinding the action would
	 *  leave the prompt naming R while the pawn listened for something else -
	 *  exactly the "the help screen lies" defect the legend test exists to
	 *  prevent. It becomes rebindable the day that key has a runtime owner.
	 *
	 *  Multi-key verbs (Move's eight mappings, Look's Mouse2D) are excluded by
	 *  the arity test rather than by name: a single captured key cannot express
	 *  them, and the screen shows them as fixed.
	 */
	bool IsVerbRebindable(const FGNControlLegendRow& Row)
	{
		if (Row.ActionName == FName(TEXT("GNIA_Menu")))
		{
			return false;
		}

		if (Row.ActionName == FName(TEXT("GNIA_Interact")))
		{
			return false;
		}

		if (Row.MappedKeys.Num() != 1)
		{
			return false;
		}

		return UGNMenuSystem::IsKeyboardRebindKey(Row.MappedKeys[0]);
	}

	const TCHAR* RebindResultName(EGN_RebindResult Result)
	{
		switch (Result)
		{
		case EGN_RebindResult::NoCapture:           return TEXT("no-capture");
		case EGN_RebindResult::Applied:             return TEXT("applied");
		case EGN_RebindResult::Swapped:             return TEXT("swapped");
		case EGN_RebindResult::RefusedSameKey:      return TEXT("refused-same-key");
		case EGN_RebindResult::RefusedReserved:     return TEXT("refused-reserved");
		case EGN_RebindResult::RefusedInUse:        return TEXT("refused-in-use");
		case EGN_RebindResult::RefusedNotRebindable:return TEXT("refused-not-rebindable");
		case EGN_RebindResult::RefusedNotAKey:      return TEXT("refused-not-a-key");
		}

		return TEXT("unknown");
	}
}

bool UGNMenuSystem::IsKeyboardRebindKey(FKey Key)
{
	if (!Key.IsValid())
	{
		return false;
	}

	// FKey::IsKeyboardKey() does not exist in 5.9 (checked against the installed
	// tree: InputCoreTypes.h has IsGamepadKey/IsMouseButton/IsFloatAxis/
	// IsDigitalAxis/IsGesture, not IsKeyboardKey). The registry's own category
	// is the supported discriminator: EKeys::GetKeyDetails returns the
	// FKeyDetails record (InputCoreTypes.h:773), GetMenuCategory() is its
	// grouping (InputCoreTypes.h:762), and keyboard keys get the keyboard
	// category by default (InputCoreTypes.cpp:491-507). A key the registry does
	// not know has no details and is refused, which is the safe direction.
	const TSharedPtr<FKeyDetails> Details = EKeys::GetKeyDetails(Key);
	return Details.IsValid() && Details->GetMenuCategory() == EKeys::NAME_KeyboardCategory;
}

TArray<FGNVerbBinding> UGNMenuSystem::GetVerbBindings() const
{
	// The legend is the only source of verbs AND of the authored keys, so the
	// controls screen cannot print a key the pawn does not listen for.
	const TArray<FGNControlLegendRow>& Legend = AGNCharacter::ControlLegend();
	const UGNGameUserSettings* const Settings = ResolveSettings();

	TArray<FGNVerbBinding> Out;
	Out.Reserve(Legend.Num());

	for (const FGNControlLegendRow& Row : Legend)
	{
		FGNVerbBinding Binding;
		Binding.ActionName = Row.ActionName;
		Binding.VerbEn = Row.VerbEn;
		Binding.VerbRu = Row.VerbRu;
		Binding.DefaultCaps = Row.Keys;
		Binding.DefaultCapsRu = Row.KeysRu;
		Binding.DefaultKeys = Row.MappedKeys;
		Binding.Keys = Row.MappedKeys;
		Binding.bRebindable = IsVerbRebindable(Row);

		if (Binding.bRebindable && Settings != nullptr)
		{
			FKey Stored;
			if (Settings->FindInputRebind(Row.ActionName, Stored) && IsKeyboardRebindKey(Stored))
			{
				Binding.Keys[0] = Stored;
			}
		}

		Out.Add(MoveTemp(Binding));
	}

	return Out;
}

bool UGNMenuSystem::BeginRebind(FName ActionName)
{
	if (ActiveScreen != EGNMenuScreen::Controls)
	{
		LogRefusal(EGNMenuAction::None, TEXT("BeginRebind"), TEXT("not-on-controls"));
		return false;
	}

	TArray<FGNVerbBinding> Bindings = GetVerbBindings();
	for (const FGNVerbBinding& Binding : Bindings)
	{
		if (Binding.ActionName != ActionName)
		{
			continue;
		}

		if (!Binding.bRebindable)
		{
			LogRefusal(EGNMenuAction::None, TEXT("BeginRebind"), TEXT("verb-not-rebindable"));
			return false;
		}

		RebindCaptureAction = ActionName;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind capture verb=%s"),
			*ActionName.ToString());
		return true;
	}

	LogRefusal(EGNMenuAction::None, TEXT("BeginRebind"), TEXT("no-such-verb"));
	return false;
}

void UGNMenuSystem::CancelRebind()
{
	if (RebindCaptureAction.IsNone())
	{
		return;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind capture cancelled verb=%s reason=explicit"),
		*RebindCaptureAction.ToString());
	RebindCaptureAction = NAME_None;
}

EGN_RebindResult UGNMenuSystem::EvaluateRebind(TArray<FGNVerbBinding>& InOutBindings,
	FName ActionName, FKey Key)
{
	FGNVerbBinding* Source = nullptr;
	for (FGNVerbBinding& Binding : InOutBindings)
	{
		if (Binding.ActionName == ActionName)
		{
			Source = &Binding;
			break;
		}
	}

	if (Source == nullptr || !Source->bRebindable || Source->Keys.Num() != 1
		|| Source->DefaultKeys.Num() != 1)
	{
		return EGN_RebindResult::RefusedNotRebindable;
	}

	if (!UGNMenuSystem::IsKeyboardRebindKey(Key))
	{
		return EGN_RebindResult::RefusedNotAKey;
	}

	// Escape is refused by name even though IsVerbRebindable already keeps
	// GNIA_Menu out of the editable set: a player can PRESS Escape while a row
	// is armed, and the answer must be a clean refusal rather than "applied" on
	// a verb that shares the key with the way out of the pause menu.
	if (Key == EKeys::Escape)
	{
		return EGN_RebindResult::RefusedReserved;
	}

	const FKey OldKey = Source->Keys[0];
	if (Key == OldKey)
	{
		return EGN_RebindResult::RefusedSameKey;
	}

	// A key owned by another REBINDABLE verb is exchanged, not refused: the two
	// rows trade, which is what a player pressing "the key I want" means. This
	// branch must run before the in-use test or every swap would be refused.
	for (FGNVerbBinding& Other : InOutBindings)
	{
		if (&Other == Source || !Other.bRebindable || Other.Keys.Num() != 1)
		{
			continue;
		}

		if (Other.Keys[0] == Key)
		{
			Other.Keys[0] = OldKey;
			Source->Keys[0] = Key;
			return EGN_RebindResult::Swapped;
		}
	}

	// A key owned by a FIXED verb, or one more of a multi-key verb, is refused.
	// Move owns WASD and the arrows; taking W for the flashlight would leave
	// walking forward working from three keys and silently missing one.
	for (const FGNVerbBinding& Other : InOutBindings)
	{
		if (&Other == Source)
		{
			continue;
		}

		if (Other.Keys.Contains(Key))
		{
			return EGN_RebindResult::RefusedInUse;
		}
	}

	Source->Keys[0] = Key;
	return EGN_RebindResult::Applied;
}

int32 UGNMenuSystem::ApplyRebindsToMappingContext(UInputMappingContext& Context,
	const TArray<FGNVerbBinding>& Bindings)
{
	int32 Changed = 0;

	for (const FGNVerbBinding& Binding : Bindings)
	{
		if (!Binding.bRebindable || Binding.Keys.Num() != 1)
		{
			continue;
		}

		const FKey Wanted = Binding.Keys[0];

		// GetMappings() for the count (a const view), GetMapping() for the
		// mutable reference the engine sanctions. Both are indexed into the
		// same array; no mapping is added or removed here, so no reallocation
		// can invalidate the reference held across this loop body.
		const int32 MappingCount = Context.GetMappings().Num();
		for (int32 Index = 0; Index < MappingCount; ++Index)
		{
			FEnhancedActionKeyMapping& Mapping = Context.GetMapping(Index);
			if (Mapping.Action == nullptr || Mapping.Action->GetFName() != Binding.ActionName)
			{
				continue;
			}

			// The key field only. Triggers and Modifiers are untouched, which
			// is the whole reason this edits in place.
			if (!(Mapping.Key == Wanted))
			{
				UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind mapping verb=%s %s -> %s"),
					*Binding.ActionName.ToString(),
					*Mapping.Key.ToString(),
					*Wanted.ToString());
				Mapping.Key = Wanted;
				++Changed;
			}

			// One mapping per rebindable verb by construction (the predicate
			// requires exactly one authored key). Stop at the first match so a
			// future multi-mapping verb cannot be half-rewritten.
			break;
		}
	}

	return Changed;
}

bool UGNMenuSystem::ApplyInputRebinds()
{
	APlayerController* const PC = ResolveLocalPlayerController();
	if (PC == nullptr)
	{
		// Normal at boot and between a travel's worlds. The menu-open calls
		// cover the pawn that spawns after this instant.
		return false;
	}

	AGNCharacter* const Character = Cast<AGNCharacter>(PC->GetPawn());
	if (Character == nullptr || Character->DefaultMappingContext == nullptr)
	{
		return false;
	}

	const TArray<FGNVerbBinding> Bindings = GetVerbBindings();
	const int32 Changed = ApplyRebindsToMappingContext(*Character->DefaultMappingContext, Bindings);
	if (Changed == 0)
	{
		// Either nothing is stored, or this context already carries the remaps.
		return false;
	}

	// The context was added to the subsystem at BeginPlay; mutating the asset
	// after that does not reach the already-registered mappings until the
	// subsystem rebuilds. The route is UEnhancedInputLibrary::
	// RequestRebuildControlMappingsUsingContext (EnhancedInputLibrary.h:37,
	// implementation :55-67), which walks every registered Enhanced Input
	// subsystem, keeps the ones whose HasMappingContext() names THIS context,
	// and calls IEnhancedInputSubsystemInterface::RequestRebuildControlMappings
	// with bForceImmediately - so the new key is live on the same frame rather
	// than at the end of it.
	//
	// ⛔ Do not follow InputMappingContext.h:217's own note here. It names
	// "UEnhancedInputLibrary::RequestRebuildControlMappingsForContext", and
	// that function does not exist anywhere in the 5.9 plugin source (a
	// repo-wide grep over Engine/Plugins/EnhancedInput/Source returns exactly
	// that one comment line). RequestRebuildControlMappingsUsingContext is the
	// real sibling, and calling the name the comment gives would not compile.
	UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(
		Character->DefaultMappingContext, /*bForceImmediately=*/true);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind applied keys_changed=%d"), Changed);
	return true;
}

EGN_RebindResult UGNMenuSystem::CaptureRebindKey(FKey Key)
{
	return CaptureRebindKeyInternal(Key, /*bPersist*/ true);
}

EGN_RebindResult UGNMenuSystem::CaptureRebindKeyInternal(FKey Key, bool bPersist)
{
	if (RebindCaptureAction.IsNone())
	{
		return EGN_RebindResult::NoCapture;
	}

	const FName Verb = RebindCaptureAction;
	TArray<FGNVerbBinding> Bindings = GetVerbBindings();
	const EGN_RebindResult Result = EvaluateRebind(Bindings, Verb, Key);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind verb=%s key=%s result=%s"),
		*Verb.ToString(), *Key.ToString(), RebindResultName(Result));

	if (Result == EGN_RebindResult::Applied || Result == EGN_RebindResult::Swapped)
	{
		if (UGNGameUserSettings* const Settings = ResolveSettings())
		{
			// Store only what differs from the authored key, and REMOVE an entry
			// that has been returned to its default (SetInputRebind with an
			// invalid key is a removal). A swap moves two entries at once, so
			// persisting the whole post-rule table is the only correct write -
			// writing just the captured verb would leave the other half of the
			// exchange at its old stored key.
			for (const FGNVerbBinding& Binding : Bindings)
			{
				if (!Binding.bRebindable)
				{
					continue;
				}

				Settings->SetInputRebind(Binding.ActionName,
					Binding.IsCustomised() ? Binding.GetPrimaryKey() : FKey());
			}

			// The ONE line a test must not run - see CaptureRebindKeyInternal's
			// declaration. Everything above it is the same code in a test and in a
			// player's session.
			if (bPersist)
			{
				Settings->SaveSettings();
			}
		}
		else
		{
			LogRefusal(EGNMenuAction::None, TEXT("CaptureRebindKey"), TEXT("no-settings-object"));
		}

		RebindCaptureAction = NAME_None;
		ApplyInputRebinds();
	}

	// A refusal leaves the capture ARMED: the player pressed a key the rule
	// will not take, and the next thing they expect is to try another one, not
	// to click the row again. Escape never reaches here from the widget - it
	// cancels before capture - so "armed" cannot become a trap.
	return Result;
}

bool UGNMenuSystem::ResetRebinds()
{
	return ResetRebindsInternal(/*bPersist*/ true);
}

bool UGNMenuSystem::ResetRebindsInternal(bool bPersist)
{
	UGNGameUserSettings* const Settings = ResolveSettings();
	if (Settings == nullptr)
	{
		LogRefusal(EGNMenuAction::None, TEXT("ResetRebinds"), TEXT("no-settings-object"));
		return false;
	}

	const int32 Removed = Settings->GetInputRebinds().Num();
	Settings->ClearInputRebinds();
	if (bPersist)
	{
		Settings->SaveSettings();
	}
	CancelRebind();

	// Report the number that was actually stored, not the number of rebindable
	// verbs: "reset 7" when nothing was customised would be a receipt for work
	// that did not happen.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] menu rebind reset entries_removed=%d"), Removed);

	// Re-applying with an empty override set restores every authored key in the
	// live context, which is the half a player feels.
	ApplyInputRebinds();
	return true;
}
