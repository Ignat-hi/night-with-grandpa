// Night with Grandpa - the loading screen, built in C++.
//
// WHY THIS FILE IS C++ AND NOT A WIDGET BLUEPRINT
// ================================================
// The same reason as GNMenuWidget.h: the project has ZERO WidgetBlueprint
// assets, and the MCP bridge authors assets and properties but cannot author a
// Blueprint GRAPH - and UMG's real content IS a graph plus a tree. A WBP whose
// graph cannot be written is a WBP that shows nothing. So the tree is built in
// C++ with WidgetTree->ConstructWidget, which is exactly what
// GNSubtitleWidget.cpp:42 and GNMenuWidget.cpp:562 already do in this project.
//
// Two traps, both inherited from that precedent, both documented there:
//  1. Build in Initialize(), NEVER in NativeConstruct(). RebuildWidget reads
//     WidgetTree->RootWidget to build the Slate widget and only calls
//     Initialize() first when !bInitialized, so a tree added in NativeConstruct
//     arrives too late and the widget falls back to an empty SSpacer
//     (GNSubtitleWidget.cpp:30-40).
//  2. SELF-HEAL a missing WidgetTree rather than returning on it. WidgetTree is
//     allocated by UUserWidget::Initialize(), which only the CreateWidget path
//     calls - so a widget built by NewObject (the tests, an editor utility, a
//     future ConstructWidget path) arrives with WidgetTree == nullptr, and the
//     obvious `if (WidgetTree == nullptr) return;` produces NOTHING and says
//     nothing. That is the sixth instance in this project of a no-op that
//     reports success. So the tree is allocated if missing and the public
//     self-heal is named EnsureTree(), the same name GNMenuWidget uses.
//
// THE POINT OF THIS SCREEN: IT MUST NOT LIE
// ==========================================
// This is a six-hour night that is mostly dark, so a loading screen is on screen
// at the exact moment the player is most willing to believe a number. A bar that
// animates to 100% and then sits there for eight seconds while the level streams
// in is worse than no bar at all, because the player has been told the wait is
// over and it is not.
//
// So there is no timer anywhere in this class. Progress comes from ONE real
// engine source and nowhere else:
//
//   FStreamableHandle::GetProgress(EStreamableProgressType::Load)
//     Engine/Source/Runtime/Engine/Classes/Engine/StreamableManager.h:405
//     "/** Returns progress as a value between 0.0 and 1.0. */"
//
// and the handle comes from a real request:
//
//   FStreamableManager::RequestAsyncLoad(...)
//     Engine/Source/Runtime/Engine/Classes/Engine/StreamableManager.h:756
//   reached through UAssetManager::GetStreamableManager()
//     Engine/Source/Runtime/Engine/Classes/Engine/AssetManager.h:105
//
// ⛔ AND HERE IS WHAT DOES **NOT** EXIST, because it was searched for rather
// than assumed. Every one of these was checked in this engine's own headers on
// 2026-09-30 and is ABSENT:
//   - ULevelStreaming::GetAsyncLoadProgress  - not in LevelStreaming.h
//   - FCoreDelegates::OnPreLoadMap / OnPostLoadMapWithWorld - not in
//     CoreDelegates.h; the only hit for either name in the whole runtime tree is
//     DefaultGameMoviePlayer.h:156, a movie player, not a map-load hook
//   - any fractional map-load percentage on UEngine or UWorld
//   - UAssetManager::GetResourceAcquireProgress (AssetManager.h:678) is real but
//     it is CHUNK DOWNLOAD progress for DLC installs, not a level load
// So the obvious design - "bind the bar to the engine's map-load progress" -
// has no API to bind to on UE 5.8.3. That is why this class owns its own
// request instead of listening for one, and it is why the no-source state below
// is a real, reachable state rather than a defensive thought experiment.
//
// THE THREE STATES, AND WHY NONE OF THEM CAN LIE
// ==============================================
// EGNLoadingProgressState is the honesty axis and it is separate from the phase:
//   NoSource  - no handle. The bar is an EMPTY TRACK and shows NO percentage,
//               because there is nothing to measure. The status line says progress
//               is unavailable. This is the state a player sees if the screen is
//               shown with no load in flight, and it is reachable on this project
//               because UAssetManager::IsInitialized()
//               (AssetManager.h:94) can legitimately be false.
//               ⛔ NOT a marquee. A marquee was tried and the render showed it as
//               diagonal stripes across the full track, which READS AS A FULL BAR -
//               telling the player the work is nearly done when it has not started.
//               An animation that implies progress is worse than no animation.
//   Streaming - a handle exists and has not completed. The percentage on screen
//               is the engine's own GetProgress() value, clamped upward only.
//   Complete  - reachable ONLY from FStreamableHandle::HasLoadCompleted()
//               (StreamableManager.h:203). 1.0 is therefore never displayed
//               before the engine reports the load finished. The "jumps to 100%
//               and waits" failure is structurally impossible, not merely
//               avoided by convention.
//
// The two axes are deliberately independent. Phase is WHERE (the area), state is
// WHETHER (anything is actually loading). Collapsing them would force the screen
// to claim a phase it has not reached, or to claim progress for a phase that is
// not loading.
// DELETABLE BY CONSTRUCTION
// =========================
// Nothing in this module references UGNLoadingScreen, GNLoadingScreen.h or any
// symbol in it. Every entry point is safe when nothing calls it: the tree
// self-heals, NativeTick with no handle enters NoSource rather than touching a
// null handle, and AdvancePhase with nothing registered stays in NoSource instead
// of inventing progress. Deleting these three files removes the feature and
// breaks nothing, which is the constraint AGENTS.md 2.6 states for additive work.
//
// THE CONSTRUCTION CONTRACT - a real footgun, stated rather than left implicit
// ============================================================================
//   CreateWidget(...)  -> calls Initialize() -> BuildTree(). Production needs
//                         nothing further. This is the normal path.
//   NewObject(...)      -> calls nothing. GetBuiltWidgetCount() is 0 and stays 0
//                         until EnsureTree(), BeginLoadForArea() or
//                         AdvancePhase() is called.
//
// Measured, not assumed: the first version of the tests asserted that a
// never-called screen "still has a tree" and it FAILED with 0, which is how this
// paragraph is here. It is the same contract UGNMenuWidget has - its ShowPage
// calls BuildTree instead of assuming an order (GNMenuWidget.cpp:834) - and it is
// a genuine trap: a caller who does NewObject then AddToViewport without
// EnsureTree gets a blank screen, and the widget reports itself perfectly healthy.
// Both sides are asserted in Tests/GNLoadingScreenTests.cpp (LaysOutTheCanvas and
// SelfHealsWithoutInitialize).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"

// A real handle is a TSharedPtr over a non-UObject. StreamableManager.h is
// included rather than forward declared because TSharedPtr's default deleter is
// instantiated where the member is destroyed, and a forward-declared
// FStreamableHandle there is a use-after-free waiting for the widget's
// destruction. StreamableManager.h is a public Engine header and Engine is a
// public dependency of this module (GrandpaNight.Build.cs:16).
#include "Engine/StreamableManager.h"
#include "UObject/SoftObjectPath.h"
#include "GNLoadingScreen.generated.h"

class UBorder;
class UProgressBar;
class USizeBox;
class UTextBlock;
class UVerticalBox;

/**
 * Which area of the night is being entered. Ordered: AdvancePhase walks this in
 * declaration order and SATURATES at the last value rather than wrapping, because
 * a phase label that runs backwards reads as the screen having lost track of
 * where it is.
 *
 * Every DisplayName is a PLACE, not a sentence. That is the project rule the menu
 * follows (GNMenuWidget.h:39-45): the C++ layer supplies the value and the widget
 * supplies the sentence, so a value is read out of the enum's own metadata rather
 * than retyped next to it, and there is no second source to drift. The four names
 * are the GDD's own - "Чёрный пруд" (GDD.md:34), "Кожзавод №4" (GDD.md:35),
 * "ВОДОКАЧКА" (GDD.md:159), "ДОМ" (GDD.md:163) - one per level that exists on
 * disk (L_ParkNight, L_FactoryNight, L_TowerNight, L_HomeDawn).
 *
 * ⚠ ENGLISH ONLY. The project is RU/EN bilingual and these are English. The
 * sibling screens are in the same state and that gap is already recorded at
 * AGENTS.md 4.1; it is not widened or quietly fixed here, because the RU copy
 * belongs to whichever lane owns player-facing text as a whole.
 */
UENUM(BlueprintType)
enum class EGNLoadingScreenPhase : uint8
{
	Park		UMETA(DisplayName = "Black Pond"),
	Factory		UMETA(DisplayName = "Leather Factory No. 4"),
	Tower		UMETA(DisplayName = "Water Tower"),
	Home		UMETA(DisplayName = "Home")
};

/**
 * Whether a real progress source exists, and what it says.
 *
 * The value is the MECHANISM, not a mood, so a reader of this enum can tell from
 * the type alone that NoSource is a measurement state and not a stylistic one.
 */
UENUM(BlueprintType)
enum class EGNLoadingProgressState : uint8
{
	/** No handle. The bar is indeterminate and shows no percentage at all. */
	NoSource	UMETA(DisplayName = "No Progress Source"),
	/** A handle exists and has not completed. The percentage is the engine's. */
	Streaming	UMETA(DisplayName = "Streaming"),
	/** The engine reported HasLoadCompleted(). Reachable from nowhere else. */
	Complete	UMETA(DisplayName = "Ready")
};

/**
 * The loading screen.
 *
 * Two real drivers, and they are separate seams on purpose:
 *   - BeginLoadForArea(Phase, Path) STARTS a load. It issues a genuine
 *     RequestAsyncLoad and binds the bar to the resulting handle.
 *   - BindToLevelStreaming(Level) ADVANCES on a real completion. It subscribes to
 *     ULevelStreaming::OnLevelLoaded (LevelStreaming.h:636, a DYNAMIC multicast,
 *     hence the UFUNCTION) and calls AdvancePhase when that level finishes.
 *     The CONTRACT is that the bound level is the one being LEFT, so its
 *     completion means the next area is next. A level that is already loaded is
 *     honoured on bind (LevelStreaming.h:592) rather than waiting for an event
 *     that will never fire.
 * AdvancePhase() is also public and callable directly, which is the third door in
 * and the one the tests use.
 *
 * Safe to construct and never call: no timers are armed, NativeTick is harmless
 * with no handle, and the screen sits in NoSource showing the area and an
 * explicit "progress unavailable".
 */
UCLASS(BlueprintType)
class GRANDPANIGHT_API UGNLoadingScreen : public UUserWidget
{
	GENERATED_BODY()

public:
	UGNLoadingScreen(const FObjectInitializer& ObjectInitializer);

	/**
	 * Starts a real async load for an area and binds the progress bar to it.
	 *
	 * This is the honest door. It returns false - and says so on screen - when
	 * there is nothing to load or no AssetManager to ask, rather than falling
	 * back to a bar that invents its own progress.
	 *
	 * @param InPhase     The area being entered. Set on the screen immediately.
	 * @param PackagePath The level package to stream, e.g. /Game/.../L_TowerNight.
	 *                    A null path is a legal call and means "no source".
	 * @return true if a handle exists and the bar is now bound to real progress.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool BeginLoadForArea(EGNLoadingScreenPhase InPhase, const FSoftObjectPath& PackagePath);

	/**
	 * Moves to the next area. Saturates at Home and does not wrap.
	 *
	 * A new area is a NEW load, so the bar restarts at zero and the state returns
	 * to NoSource. That reset is the one place progress moves backwards, and it is
	 * deliberate: within a single load the displayed value is monotonic, but
	 * carrying a finished 100% into an area that has not started loading is
	 * precisely the "bar jumps to 100% and then waits" lie this class exists to
	 * avoid. Call BeginLoadForArea afterwards to bind the new area to a real load.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	EGNLoadingScreenPhase AdvancePhase();

	/** Subscribes to a level's real OnLevelLoaded so a completion advances the
	 *  phase. Unbinds whatever was bound before, so this is safe to call twice. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void BindToLevelStreaming(ULevelStreaming* InStreaming);

	/** Unsubscribes. Called from NativeDestruct, and safe when nothing is bound. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void UnbindLevelStreaming();

	/**
	 * Reads the real handle and refreshes the bar.
	 *
	 * The ONLY caller of ApplyReportedProgress in production, and the only place
	 * the engine's number is read. HasLoadCompleted() is checked BEFORE
	 * GetProgress() so the bar never shows a stale fraction after the load is
	 * actually done, and Complete - the only state that may display 1.0 - is
	 * entered from that check and nowhere else.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void PollProgress();

	/**
	 * The single writer of the displayed progress value.
	 *
	 * Clamped UPWARD ONLY, because a bar that goes backwards is a small lie about
	 * work already done. Public so a test can drive the exact production
	 * invariant with a scripted sequence; production reaches it only through
	 * PollProgress, which feeds it the engine's own number.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void ApplyReportedProgress(float InReportedFraction);

	/** Ensures the widget tree exists and returns whether it does. See the
	 *  header's trap 2 and UGNMenuWidget::EnsureTree. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool EnsureTree();

	/** How many widgets this screen actually built. 0 is the "renders nothing"
	 *  failure, which is why it is a number and not a bool. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	int32 GetBuiltWidgetCount() const;

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	EGNLoadingScreenPhase GetPhase() const { return Phase; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	EGNLoadingProgressState GetProgressState() const { return ProgressState; }

	/** The value on screen. Monotonic within one load; reset by a new load. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetReportedProgress() const { return LastReportedProgress; }

	/** The composed status sentence, including the honest "unavailable" one. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetStatusText() const;

	/** The area, read from EGNLoadingScreenPhase's own DisplayName. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetAreaText() const;

	/** True only when a real handle is held. Falsifiable, and not derivable from
	 *  the state alone in the Complete case. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool HasRealProgressSource() const { return StreamableHandle.IsValid(); }

protected:
	virtual bool Initialize() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual void NativeDestruct() override;

	/** The dynamic-multicast handler. Must be a UFUNCTION: ULevelStreaming::
	 *  OnLevelLoaded is DECLARE_DYNAMIC_MULTICAST_DELEGATE (LevelStreaming.h:107),
	 *  which AddDynamic only accepts a UFunction. */
	UFUNCTION()
	void HandleLevelLoaded();

private:
	void BuildTree();
	void ApplyState();
	/** Enter a state and repaint. Every state change goes through here. */
	void SetProgressState(EGNLoadingProgressState InState);

	UPROPERTY(Transient) TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> AreaText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TObjectPtr<UBorder> Divider;
	UPROPERTY(Transient) TObjectPtr<UProgressBar> Bar;

	/** The real handle. Not a UPROPERTY: FStreamableHandle is a plain struct, not
	 *  a UObject, so GC has nothing to do with it. */
	TSharedPtr<FStreamableHandle> StreamableHandle;

	UPROPERTY(Transient) TObjectPtr<ULevelStreaming> BoundLevelStreaming;

	EGNLoadingScreenPhase Phase = EGNLoadingScreenPhase::Park;
	EGNLoadingProgressState ProgressState = EGNLoadingProgressState::NoSource;
	float LastReportedProgress = 0.0f;

	bool bTreeBuilt = false;
};

/** The area name, read from EGNLoadingScreenPhase's own DisplayName. */
GRANDPANIGHT_API FText GNLoadingTextForPhase(EGNLoadingScreenPhase Phase);
/** The state name, read from EGNLoadingProgressState's own DisplayName. */
GRANDPANIGHT_API FText GNLoadingTextForProgressState(EGNLoadingProgressState State);
/** The next phase, saturating at the last one. Total and side-effect free, so a
 *  test can walk the whole sequence without constructing a widget. */
GRANDPANIGHT_API EGNLoadingScreenPhase GNLoadingNextPhase(EGNLoadingScreenPhase Phase);
/** How many phases there are - the length of the walk, for tests and for the
 *  saturation claim. */
GRANDPANIGHT_API int32 GNLoadingPhaseCount();
