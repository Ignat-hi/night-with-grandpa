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
// 2026-09-30 and is ABSENT - and RE-VERIFIED on the same day against the engine
// tree at C:\Users\Ignat\UE5.8\UE_5.8 (Build.version: 5.8.3, CL 58210709), which
// matches the engine this project links:
//   - ULevelStreaming::GetAsyncLoadProgress  - ABSENT from LevelStreaming.h.
//     The only completion signal there is the dynamic multicast OnLevelLoaded at
//     LevelStreaming.h:636, which is a DELegate with no parameters and carries no
//     fraction - it fires, or it does not.
//   - FCoreDelegates::OnPreLoadMap / OnPostLoadMapWithWorld - ABSENT from
//     Misc/CoreDelegates.h (zero hits, searched this session). The only hit for
//     either name anywhere in the runtime tree is DefaultGameMoviePlayer.h:156
//     and :159 - a movie player's own methods, not a map-load hook.
//   - any fractional map-load percentage on UEngine or UWorld - none.
//   - UAssetManager::GetResourceAcquireProgress IS real -
//     AssetManager.h:678, `virtual bool GetResourceAcquireProgress(int32&
//     OutAcquiredCount, int32& OutRequestedCount)` - but it is CHUNK DOWNLOAD
//     progress for DLC installs, not a level load, and it reports a ratio of two
//     integer counts rather than a level's progress.
//
// ⛔ THE HONEST CONSEQUENCE: the obvious design - "bind the bar to the engine's
// map-load progress" - HAS NO API TO BIND TO on UE 5.8.3. That is why this class
// owns its own request instead of listening for one, and it is why the no-source
// state below is a real, reachable state rather than a defensive thought
// experiment. The absence was searched for rather than assumed, which is the
// difference between "there is no API" and "I did not find one".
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
//
// THE AAA PASS - WHAT CHANGED AND WHY NOTHING IT TOUCHED IS A PROGRESS CLAIM
// ==========================================================================
// The screen was structurally correct and visually a debug overlay: five widgets
// centred on black, one of them a bar. This block records the four things that
// changed and, for each, the honesty rule it had to respect.
//
//  1. THE NUMBER LEFT THE SENTENCE. The status line used to read "Loading {0}"
//     with the percentage inside it, and the mitigation at
//     GNLoadingScreen.cpp's ApplyState comment was to justify the line LEFT so
//     that "the type still sits still while the number moves". That mitigation
//     does not work: the number was IN the line, so the line changed width every
//     tick anyway. The percentage now has its own right-aligned readout in a
//     fixed-width row (UHorizontalBox, HorizontalBox.h:27), so the sentence is a
//     constant width and the number has a home that cannot move. The sentences
//     themselves now carry NO DIGIT IN ANY STATE, which is strictly stronger
//     than the rule they replaced - see GNLoadingPercentIsTheOnlyNumber.
//  2. THE AREA BECAME THE HERO. The game name was the 40px headline and the
//     area - the only thing that tells a player WHICH of four places they are
//     about to be in - was 26px second. Now the game name is a 13px overline
//     with the year, and the area is 46px. Hierarchy, not decoration.
//  3. ATMOSPHERE THAT CANNOT BE MISREAD AS PROGRESS. A pool of light and rain,
//     built from nothing but UBorder, both dim enough to clear the same 3:1
//     non-text floor the bar already had to clear, and the pool is placed where
//     it CANNOT overlap a single pixel of type. That last one is an assertion,
//     not an intention: GNLoadingLockupRect and GNLoadingPoolRect are pure and
//     NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport walks a table
//     of viewports. The rain falls across the type on purpose - it is 1px wide
//     and 15 streaks and it moves downward, which no progress indicator does.
//  4. THE END IS NOT A DISAPPEARING ACT. A loading screen that is torn down the
//     frame after the bar fills reads as a stutter. CanDismissNow() answers the
//     question honestly: it becomes true only after the ENGINE has reported
//     HasLoadCompleted() AND a minimum dwell has elapsed. It delays a caller's
//     teardown and it CANNOT delay the number - GNLoadingDwellRemaining is a
//     pure function of (is-complete, seconds-in-state, minimum) that never
//     touches LastReportedProgress. That is the difference between a minimum
//     screen time and a fake progress bar, and it is the whole reason the dwell
//     lives behind a pure function.
//
// ⛔ THE SCREEN STILL REMOVES ITSELF NEITHER NOW NOR EVER. Teardown belongs to
// whoever owns the flow; a widget that took itself down would be guessing. The
// dwell is a QUERY, and the wiring recipe (which this class does not own, and
// which is reported as a dependency rather than performed) is to gate the remove
// on CanDismissNow(), whose doc below states the two arms it now answers with.
//
// THE TWO WIDGETS THAT ARE NOT PROGRESS AND WHY THEY ARE COUNTED SEPARATELY
// =========================================================================
// GetBuiltWidgetCount() counts the six widgets the screen cannot work without.
// GetAtmosphereWidgetCount() counts the light pool's rings and the rain. Keeping
// them apart is deliberate: the tripwire's whole value is that a missing widget
// fails loudly, and folding 22 decorative rects into the same number would mean
// the number stops meaning "is the screen whole".

// ============================================================================
// THE AAA PASS - AND THE ONE RULE THAT GOVERNS ALL OF IT
// ============================================================================
// Written 2026-09-30. The screen was structurally correct and visually a bare
// progress bar. It is now a title card with weather. What changed is NOT a
// palette; it is that there is now MOTION on this screen, and the whole pass
// turns on one question:
//
//     DOES THIS MOTION DESCRIBE THE WORLD, OR DOES IT DESCRIBE THE PROGRESS?
//
//   - Motion that describes the WORLD is allowed and is the point of the pass:
//     rain falling, drawn by SGNLoadingRain, at a speed that has nothing to do
//     with how much has loaded. A player watching it cannot infer anything about
//     the load from it, which is what makes it safe.
//   - Motion that describes the PROGRESS stays forbidden, exactly as before:
//     no fill animation (Style.EnableFillAnimation = false, SlateTypes.h:1194
//     says it needs a pattern or it shows nothing), no marquee, no creep timer,
//     no easing toward a target fraction. Each of those is a number the engine
//     never reported.
//
// That rule is why this pass can make the screen atmospheric without touching
// MakesNoNumberWithoutASource, and it is asserted rather than asserted-in-
// comment: NightWithGrandpa.Loading.Widget.AtmosphereNeverImpliesProgress.
//
// THE VANISHING END - the defect the brief names, answered honestly
// ==============================================================
// A loading screen that snaps away at 100% is a well-known bad feeling, and the
// tempting fix - hold the screen, or keep the bar moving - is a lie, because
// during that hold there is nothing happening. So the hold here is a HOLD ON A
// TRUE VALUE, and the distinction is the entire design:
//
//   - The engine reported HasLoadCompleted(). The value on screen is 1.0 and
//     that is now a FACT, not a claim.
//   - Holding a fact for a moment does not make it untrue, and does not require
//     inventing a new one. So SetMinimumDisplayTime exists, and while it runs the
//     reported value CANNOT MOVE and the state STAYS Complete. Both are asserted
//     (MinimumDisplayTimeHoldsOnlyTruth), because the failure mode - a hold
//     quietly implemented as a creep - is invisible to every other test here.
//   - What actually makes the hold pleasant is the RAIN. A held 100% with dead
//     air above it looks like a stall; the same frame with weather on it looks
//     like the game settling. That is why the atmosphere and the hold are built
//     together, and why reduced motion degrades the hold to a still frame rather
//     than to a shorter one: removing the motion must not remove information.
//
// The engine's own field for the same job is FLoadingScreenAttributes::
// MinimumLoadingScreenDisplayTime (MoviePlayer.h:150, default -1.0f at :135).
// That belongs to whoever wires this up - see the wiring dependency in the lane
// report; this class deliberately owns no timing of its own beyond the hold.
//
// REDUCED MOTION - a measured absence, and what it forced
// =====================================================
// MEASURED 2026-09-30 over the whole 5.8.3 engine tree INCLUDING every plugin:
// UE 5.8.3 has NO user-facing reduced-motion setting. The only ReduceMotion in
// the entire engine is UCEClonerEffectorSettings::bReduceMotionGhosting
// (Plugins/VirtualProduction/ClonerEffector/.../CEClonerEffectorSettings.h:85,
// :44) - a nDisplay clone-effector ghosting option with nothing to do with UI.
// So there is nothing to read, nothing to bind, and no accessibility flag to
// poll: reduced motion has to be PROJECT-OWNED.
//
// It is owned here as a console variable plus a static setter, so it can be
// driven from DefaultEngine.ini, from the command line, or by a settings row,
// none of which requires editing this file or GNGameUserSettings.h. And the
// invariant that matters is asserted: reduced motion changes the WEATHER and
// changes NOTHING about what the screen claims. It is not allowed to blank the
// screen, shorten the hold, or alter a single reported value.
//
// BILINGUAL - status is now RU/EN, and the enum is not touched
// ============================================================
// The phase names come from UMETA(DisplayName), which is English-only and stays
// that way: LabelsComeFromTheEnums pins the exact GDD strings, and an enum is the
// wrong place for a translation table. Instead the same division the menu lane
// uses applies - the C++ layer supplies the VALUE, the widget supplies the
// SENTENCE - so GNLoadingTextForPhase stays byte-identical (English, from the
// enum) and a localized layer sits over it. EveryLoadingStringHasARussian is
// what makes an English-only string impossible to add without failing a test.
//
// ⛔ THE ONE CROSS-LANE LINK, and it is deliberate. The title is not retyped
// here: it calls GNMenuTextForGameTitle from GNMenuWidget.h:755, which is
// GRANDPANIGHT_API and already returns the game's name in both languages as
// CultureInvariant (GNMenuWidget.cpp:472-483). A second copy of the game's name
// in a second file is exactly the drift the enum-metadata rule exists to
// prevent, and a loading screen whose title disagrees with the title screen it
// loads into is a worse bug than the duplication. If that lane changes the
// symbol's signature this file is the only place that breaks, which is the
// correct blast radius. Nothing of theirs is edited, and no type of theirs
// appears in this header: the language is resolved at runtime from
// GNMenuLoc::HasOverride()/GetOverride() plus the voice subsystem, mirroring
// UGNMenuWidget::ResolveLanguage (GNMenuWidget.cpp:2056-2079) step for step.
//
// ============================================================================

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
// ULevelStreaming is forward declared below rather than included, so this header
// stays a declaration surface. It is used only as a TObjectPtr member and as a
// pointer parameter, neither of which needs the complete type.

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
class UCanvasPanelSlot;
class ULevelStreaming;
class UProgressBar;
class USizeBox;
class UTextBlock;
class UVerticalBox;
class UWidget;

/**
 * The menu lane's language type, forward declared on purpose.
 *
 * GNMenuWidget.h is included by GNLoadingScreen.cpp and NOT by this header, which
 * is a containment decision rather than a style one. GNMenuWidget.h:68-69 pulls
 * in GNMenuSystem.h and GNMenuButtonAnim.h, so including it here would make this
 * screen's public header depend on two more files that other lanes own and are
 * actively editing - and the failure mode of that is a compile error in this file
 * when someone else's edit lands, which is exactly how a lane's bug becomes
 * somebody else's afternoon.
 *
 * A forward declaration is sufficient and is the only correct tool here: every
 * language-taking function in this header is PLAIN C++, never a UFUNCTION, so
 * UHT never has to resolve the type. That was a deliberate constraint on the
 * design - adding EGNMenuLanguage to a UFUNCTION would force the include back
 * and the coupling with it.
 */
enum class EGNMenuLanguage : uint8;

/**
 * An axis-aligned rectangle in viewport pixels.
 *
 * The layout is authored as numbers in GNLoadingScreen.cpp and the two things
 * that must be true about them - that the type never sits on the light, and that
 * the lockup stays on screen - are ARITHMETIC over these, so they can be
 * asserted instead of eyeballed. A designer moving the pool by two pixels does
 * not get a screenshot; they get a failing test.
 */
struct FGNLoadingRect
{
	float X = 0.0f;
	float Y = 0.0f;
	float SizeX = 0.0f;
	float SizeY = 0.0f;

	/** Intersection area. Zero when they are merely touching, which is allowed. */
	float OverlapArea(const FGNLoadingRect& Other) const
	{
		const float Right = FMath::Min(X + SizeX, Other.X + Other.SizeX);
		const float Left = FMath::Max(X, Other.X);
		const float Bottom = FMath::Min(Y + SizeY, Other.Y + Other.SizeY);
		const float Top = FMath::Max(Y, Other.Y);
		return FMath::Max(0.0f, Right - Left) * FMath::Max(0.0f, Bottom - Top);
	}
};

/**
 * Which row of the lockup a composed row is.
 *
 * A PLAIN enum class, not UENUM(): these rows are layout arithmetic, they never
 * appear in a UFUNCTION signature, and this header's other pure seams
 * (FGNLoadingRect, GNLoadingMinimumViewportWidth) exist so a test can check the
 * screen without constructing one. The enumerators are in COMPOSITION ORDER,
 * top to bottom - GNLoadingLockupRows returns them in exactly this order.
 */
enum class EGNLoadingLockupRowKind : uint8
{
	/** The game's name and the year: the quiet line at the top. */
	Overline,
	/** The area - the hero, and the only text that says which place is loading. */
	Area,
	/** The honest state sentence. */
	Status,
	/** The hairline rule above the bar. */
	Divider,
	/** The progress track. */
	Bar,
	/** The right-aligned percentage readout. */
	Percent
};

/**
 * One row of the lockup, as the product composes it.
 *
 * `Height` is the row's own box. For the three type rows it is the FONT SIZE,
 * not the rendered line box: a font draws taller than its point size (the
 * 2026-09-30 render measured a row at 55 px where this arithmetic said 43), so
 * the sum of these rows is a LOWER bound on what the block draws, and
 * ColumnHeight carries the slack. Do not read the sum as "the lockup's height";
 * GNLoadingLockupRect(...).SizeY is the declared measure.
 *
 * `GapBelow` is the space UNDER the row, which is where every gap in this
 * layout lives - BuildTree sets it as the row's vertical-box bottom padding, so
 * a gap belongs to the row above it and the first row's top edge does not move
 * when a gap changes.
 */
struct FGNLoadingLockupRow
{
	EGNLoadingLockupRowKind Kind = EGNLoadingLockupRowKind::Overline;
	float Height = 0.0f;
	float GapBelow = 0.0f;
	/** Distance from the lockup's TOP edge to this row's top, in px. Composed by
	 *  GNLoadingLockupRows in row order: the first row's Top is 0 and every
	 *  later Top is the running sum of the earlier heights and gaps. */
	float Top = 0.0f;
};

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
 * ✅ NOW BILINGUAL, and the split is the menu lane's split exactly. The ENGLISH
 * name is still read out of this enum's own DisplayName and is still the only
 * place it is typed - GNLoadingTextForPhase(Phase) is unchanged and the test that
 * pins "Black Pond" and "Leather Factory No. 4" is unchanged. The RUSSIAN name is
 * a TRANSLATION in a switch beside it, reached through the same shape
 * GNMenuWidget.cpp:439 Translate() uses. That is the menu lane's own reasoning
 * (GNMenuWidget.cpp:398-400): a translation is a different kind of artefact from
 * a source and is checked differently, so it is allowed to be a second place -
 * and GNLoadingIsBilingual is what makes the fallback unreachable in practice.
 *
 * ⛔ THE LANGUAGE ARGUMENT IS READ, NEVER THE STATIC. This is the exact bug the
 * menu lane hit and documented at GNMenuWidget.cpp:430-437: a Translate() that
 * consults the override instead of the parameter makes the parameter decorative,
 * and every honest caller silently gets English back.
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

	/**
	 * The number of widgets the screen cannot work without: overline, hero,
	 * status, percentage, rule, bar. SIX after the AAA pass, and the sixth is the
	 * percentage readout - it is counted rather than added outside the number,
	 * because a tripwire that does not move when the thing it watches grows is a
	 * tripwire that has stopped watching.
	 *
	 * Exposed as a constant so a test asserts against it without repeating the
	 * number, and so a failure message can say what it wanted.
	 */
	static constexpr int32 LoadBearingWidgetCount = 6;

	/** How many widgets this screen actually built. 0 is the "renders nothing"
	 *  failure, which is why it is a number and not a bool. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	int32 GetBuiltWidgetCount() const;

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	EGNLoadingScreenPhase GetPhase() const { return Phase; }

	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	EGNLoadingProgressState GetProgressState() const { return ProgressState; }

	/** ? THE STORED VALUE, NOT THE VALUE ON SCREEN. Monotonic within one load;
	 *  reset by a new load.
	 *
	 *  This comment used to say "The value on screen", and that was FALSE, and it
	 *  was false in the direction that matters: with no real source the screen
	 *  shows an EMPTY track while this returns whatever the last raw write left
	 *  behind, because the gate lives in ApplyState (see GetBarPercent). A test
	 *  that trusted the old comment read 0.8 out of here on a screen that was
	 *  showing nothing at all, and concluded - correctly, from the comment - that
	 *  a stale number had reached the player. It had not. GetBarPercent is the
	 *  value the bar actually renders; this is the raw accumulator behind it. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetReportedProgress() const { return LastReportedProgress; }

	/** THE VALUE THE BAR RENDERS, which is not always the stored value.
	 *
	 *  ApplyState hands the bar `bUnknown ? 0.0f : LastReportedProgress`, so with
	 *  no real source the track is empty even though the accumulator holds
	 *  whatever the last write put there. That gate is the whole reason a stale
	 *  number cannot reach the screen - and until this accessor existed, NOTHING
	 *  could observe it. The test that exists to prove the rule could only get at
	 *  the raw member and had to guess at the ternary, which is how a green test
	 *  came to be sitting on top of the one line protecting the screen.
	 *
	 *  Same expression, same predicate, as ApplyState: if that ternary is ever
	 *  changed, this returns what changed and the two cannot drift. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetBarPercent() const;

	/** The composed status sentence, including the honest "unavailable" one.
	 *  ⛔ CARRIES NO DIGIT IN ANY STATE. The percentage moved to its own readout
	 *  (GetPercentText) so that this line has a constant width; see the header's
	 *  "THE NUMBER LEFT THE SENTENCE". */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetStatusText() const;

	/** The area, read from EGNLoadingScreenPhase's own DisplayName. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetAreaText() const;

	/**
	 * The game's name and the year - the 13px overline above the hero.
	 *
	 * The name is NOT typed here. It is GNMenuTextForGameTitle's return value, so
	 * the product has one name rather than two, and a rename in the menu cannot
	 * leave a loading screen calling the game something else. The year is
	 * FText::AsCultureInvariant for the reason the menu gives at
	 * GNMenuWidget.cpp:2038-2044: 1979 is the same word in both languages, so it
	 * is a fact rather than a translation.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetOverlineText() const;

	/**
	 * The big percentage readout - and EMPTY whenever there is no real source.
	 *
	 * This is the honesty rule applied to the largest number on the screen. Before
	 * the AAA pass the only number in the UI was inside a 15px sentence; it is now
	 * a 22px readout in the top-right of the lockup, which is precisely where an
	 * invented percentage would be most visible and most believable. So it is
	 * empty in NoSource rather than reading "0%", exactly as the sentence is.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	FText GetPercentText() const;

	/** True only when a real handle is held. Falsifiable, and not derivable from
	 *  the state alone in the Complete case. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool HasRealProgressSource() const { return StreamableHandle.IsValid(); }

	// ---------------------------------------------------------------------
	// THE END OF THE LOAD - a minimum screen time, honestly derived
	// ---------------------------------------------------------------------
	//
	// WHY THIS IS HERE. A loading screen that is removed on the frame the bar
	// reaches full reads as a stutter: the player registers "it ended" and
	// "something went wrong" as the same event. Every shipped game holds the
	// finished screen briefly.
	//
	// WHY IT IS NOT A TIMER, which is the only thing that could make it dishonest.
	// It delays a CALLER'S TEARDOWN and nothing else. It cannot create, raise or
	// complete a percentage: the number still comes from exactly one place,
	// FStreamableHandle::GetProgress, and Complete is still reachable only from
	// HasLoadCompleted(). GNLoadingDwellRemaining is a pure function of three
	// numbers precisely so that this claim is testable rather than a promise -
	// see NightWithGrandpa.Loading.Widget.HoldsAtCompletion.

	/** Seconds of dwell still owed before a caller may dismiss. 0 unless the
	 *  engine has reported completion. Never negative. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetCompletionDwellRemaining() const;

	/** How long the finished screen is held. 0 disables the hold entirely, which
	 *  is the correct value for a level that was already resident: there is
	 *  nothing to have waited for, so there is nothing to sit with. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void SetMinimumDwellSeconds(float InSeconds);
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetMinimumDwellSeconds() const { return MinimumDwellSeconds; }

	/** The one question a teardown owner should ask, and the only supported
	 *  reason to remove this screen. False while the engine still says "loading",
	 *  which makes it impossible to dismiss a screen mid-load by accident.
	 *
	 *  ⛔ TWO ARMS, AND THE SECOND IS NOT A CONVENIENCE. Complete is refused
	 *  without a real handle (SetProgressState), so a screen whose
	 *  BeginLoadForArea() returned false - a null path, or no AssetManager -
	 *  can never satisfy the completion arm, and that refusal is a REACHABLE,
	 *  documented outcome. Without the refusal arm this function is false forever
	 *  in that state, and a flow that follows the recipe at the top of this header
	 *  soft-locks on it. The refusal arm is the same minimum dwell, measured from
	 *  the refused attempt. A screen that was never asked for a load returns false
	 *  through both arms, deliberately: it belongs to no flow. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool CanDismissNow() const;

	/** Advances the dwell clock. Split out of NativeTick so a test can drive time
	 *  without a frame loop; production reaches it from the tick and from nowhere
	 *  else. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void AdvanceDwell(float InDeltaSeconds);

	// ---------------------------------------------------------------------
	// THE ATMOSPHERE - and the switch that turns it off
	// ---------------------------------------------------------------------
	//
	// The pool and the rain are the only thing on this screen that moves for no
	// reason at all, and "moves for no reason" is exactly what reduced-motion
	// exists for. So the switch is a real one: SetReducedMotion stops the drift
	// and hides the streaks (frozen rain reads as a broken particle system, so
	// they go rather than stop), and IsAtmosphereAnimated is the falsifiable
	// answer that a test can assert rather than a comment.
	//
	// It is a per-screen flag plus a CVar, not a setting in GNGameUserSettings,
	// because that class is protected state and has no accessibility axis at all -
	// measured: its enums are GI mode, reflections, AA, shadows, quality tier,
	// frame gen, audio quality, HDR calib step, and 100+ graphics accessors,
	// none of them motion. Wiring the flag into the settings menu is a
	// dependency on the menu lane, not something this file can do alone.

	/** Stops the atmosphere animating. The static light pool stays: it is a
	 *  lighting decision, not motion. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void SetReducedMotion(bool bInReducedMotion);
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool GetReducedMotion() const { return bReducedMotion; }
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	bool IsAtmosphereAnimated() const;

	/** Advances the atmosphere clock. Also a test seam, same reason as
	 *  AdvanceDwell. Never touches LastReportedProgress - asserted directly. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	void AdvanceAtmosphere(float InDeltaSeconds);

	/** Writes the pool's sway and the rain's VISIBILITY decision, and collapses
	 *  every streak when reduced motion is on.
	 *
	 *  Called from BuildTree, from SetReducedMotion, and from NativeTick's
	 *  animated branch. The tick call is what animates the sway; the visibility
	 *  writes are idempotent, so the per-frame call costs nothing. The rain's
	 *  per-frame POSITION is written separately in NativeTick.
	 *
	 *  Not a UFUNCTION - it takes no argument, returns nothing, and has no caller
	 *  outside this class. It is declared rather than defined inline because its
	 *  definition is long and the declaration keeps the call sites readable. */
	void ApplyAtmosphere();

	/**
	 * The pool's brightness sway for a given phase - PURE, and 0..1-scaled.
	 *
	 * Exposed so a test can assert the sway is reproducible (same phase in, same
	 * number out) and bounded, which is what keeps the render gate meaningful:
	 * an atmosphere that accumulated a float across frames would make two captures
	 * of the same state different images.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float ComputePoolSway(float InPhase) const;

	/** The atmosphere's own clock, in seconds. Exposed so a test can prove two
	 *  identically-driven screens agree - see GNLoadingIsDeterministic. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	float GetAtmospherePhase() const { return AtmospherePhase; }

	/** The decorative widgets that are not the screen: the pool's rings and the
	 *  rain. Counted apart from GetBuiltWidgetCount on purpose - see the
	 *  header's "TWO WIDGETS THAT ARE NOT PROGRESS". */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Loading")
	int32 GetAtmosphereWidgetCount() const;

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

	/** The tree's four type rows plus the rule and the bar. The pool and the rain
	 *  live in their own array and their own count. */
	UPROPERTY(Transient) TObjectPtr<UTextBlock> OverlineText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> AreaText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> PercentText;
	UPROPERTY(Transient) TObjectPtr<UBorder> Divider;
	UPROPERTY(Transient) TObjectPtr<UProgressBar> Bar;

	/** The light pool's rings, innermost first, and the rain streaks. A plain
	 *  TArray rather than UPROPERTY children, because they are decoration with no
	 *  behaviour of their own; the UPROPERTY that matters for GC is the tree. */
	UPROPERTY(Transient) TArray<TObjectPtr<UBorder>> PoolRings;
	/** The per-streak constants the deterministic generator produced, kept so the
	 *  drift can be recomputed without regenerating. Four parallel arrays
	 *  (speeds, lengths, slots and boxes) are indexed by the same streak number
	 *  rather than gathered into a struct, because the tick reads all of them in
	 *  one loop and the types differ; a struct would be tidier and would add a
	 *  third per-streak allocation to keep alive. */
	TArray<float> RainSpeeds;
	TArray<float> RainLengths;
	/**
	 * The rain's canvas slots.
	 *
	 * ⛔ NOT UPROPERTY, and this is deliberate. UPROPERTY() on a TObjectPtr array
	 * inside a UCLASS is fine in principle, but UCanvasPanelSlot is owned by the
	 * UCanvasPanel and holds a weak back-pointer to its parent - and the slots are
	 * transient children of the WidgetTree, which is itself already a UPROPERTY.
	 * Registering them separately would make the GC hold a second reference to
	 * objects whose lifetime the tree owns, and the only harm the existing array
	 * of TObjectPtr could do would be a dangling read after teardown. Since
	 * AdvanceDwell and NativeTick both null-check every entry before use, and the
	 * tree cannot be destroyed while the widget holds a live Tick, the array is
	 * left unregistered and every access is guarded. PoolRings above IS registered,
	 * because those pointers are read in ApplyAtmosphere on a path that does not
	 * check for the tree - the difference in risk is the reason for the difference
	 * in annotation, and reversing either one would be a mistake.
	 */
	TArray<TWeakObjectPtr<UCanvasPanelSlot>> RainSlots;
	/**
	 * The rain's BOXES, parallel to RainSlots above.
	 *
	 * A separate array rather than a struct array because the two pointers do
	 * genuinely different jobs and neither can do the other's: the slot moves
	 * (SetPosition) and the widget hides (SetVisibility). Verified on this engine:
	 * UCanvasPanelSlot has no visibility API at all - grepping CanvasPanelSlot.h
	 * and its UPanelSlot base for "Visibility" returns nothing - while visibility
	 * lives on UWidget (Widget.h:590). One struct holding both would work, but the
	 * split makes the "which one does this" question impossible to get wrong at a
	 * use site, which is the property that matters here.
	 */
	TArray<TWeakObjectPtr<UWidget>> RainWidgets;

	/** The real handle. Not a UPROPERTY: FStreamableHandle is a plain struct, not
	 *  a UObject, so GC has nothing to do with it. */
	TSharedPtr<FStreamableHandle> StreamableHandle;

	UPROPERTY(Transient) TObjectPtr<ULevelStreaming> BoundLevelStreaming;

	EGNLoadingScreenPhase Phase = EGNLoadingScreenPhase::Park;
	EGNLoadingProgressState ProgressState = EGNLoadingProgressState::NoSource;
	float LastReportedProgress = 0.0f;

	/** Seconds since the clock was last reset: the start of a load, a phase
	 *  change, or the ENTRY to Complete. The dwell is measured from that last
	 *  reset, which is what makes it a hold on the completion rather than on the
	 *  load's duration. */
	float SecondsInState = 0.0f;

	/** The atmosphere's own clock, deliberately separate from SecondsInState so
	 *  that a phase change does not restart the rain mid-fall. */
	float AtmospherePhase = 0.0f;

	/** Not UPROPERTY(Config): this screen is not a settings owner and must not
	 *  write to the player's config on destruction. A cvar (GNLoadingCVar*) is the
	 *  persistence-free half of the switch and the default a player can change
	 *  without a settings row existing. */
	float MinimumDwellSeconds = 0.75f;

	bool bTreeBuilt = false;
	bool bReducedMotion = false;
	/** Whether BeginLoadForArea() has been called since the last phase change.
	 *  A refused request (null path / no AssetManager, cpp:1530-1534) is a
	 *  DIFFERENT state from a screen nobody has asked anything: the first may be
	 *  dismissed once the minimum dwell has been served, the second may not - it
	 *  belongs to no flow and there is nothing to have waited for. See
	 *  CanDismissNow, which reads this in its second arm. */
	bool bLoadAttempted = false;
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

/**
 * Which night a clean map name belongs to - the flow owner's one mapping step.
 *
 * The screen's hero line is the AREA, so whoever wires the screen into a
 * transition has to know which area it is entering and must not guess. The four
 * names are the maps' own clean file names, which is what
 * UGameplayStatics::GetCurrentLevelName(..., bRemovePrefixString=true) returns
 * and what AGrandpaNightGameMode stores in NightLevelName.
 *
 * Returns FALSE and leaves OutPhase untouched when the name is not one of the
 * four authored nights. That is not an error path to paper over: a level this
 * build cannot name has no honest hero line, and the caller should show no
 * screen at all rather than a screen claiming the wrong place. (It would also
 * sit in NoSource with no load attempted, which CanDismissNow refuses forever -
 * a pinned screen, not merely a wrong label.)
 *
 * Matched case-insensitively: the name arrives from a file path.
 */
GRANDPANIGHT_API bool GNLoadingPhaseForLevelName(const FString& CleanLevelName,
	EGNLoadingScreenPhase& OutPhase);

// ===========================================================================
// BILINGUAL OVERLOADS - same names, one extra argument
// ===========================================================================
//
// Every function above has an overload that takes EGNMenuLanguage. The overloads
// exist rather than a default argument on the original for a reason that is
// about honesty rather than taste: "English" as a default is a claim that
// English is the project's language, and it is not (GNVoiceSubsystem.h:223
// initialises Language to Russian, and the menu makes the same argument at
// GNMenuWidget.h:104-111). A caller that wants a language has to say which one.
//
// ⛔ FORWARD DECLARED TYPE, so these four are PLAIN C++ and never UFUNCTION. See
// the enum's own comment for why that constraint is load-bearing.

/** The area in the requested language. English is the enum's DisplayName;
 *  Russian is a translation of it. */
GRANDPANIGHT_API FText GNLoadingTextForPhase(EGNLoadingScreenPhase Phase,
	EGNMenuLanguage Language);
/** The state name in the requested language. */
GRANDPANIGHT_API FText GNLoadingTextForProgressState(EGNLoadingProgressState State,
	EGNMenuLanguage Language);
/**
 * The overline: the game's own name and the year, in the requested language.
 *
 * The NAME is not translated here - it comes from GNMenuTextForGameTitle, so the
 * product has one name and the menu and the loading screen cannot disagree about
 * what the game is called. The year needs no translation.
 */
GRANDPANIGHT_API FText GNLoadingTextForOverline(EGNMenuLanguage Language);
/** The status sentence for a state, in the requested language. Pure, so a test
 *  can walk all three without a widget - and so that the no-digit property can be
 *  checked on every sentence rather than on one instance of one of them. */
GRANDPANIGHT_API FText GNLoadingTextForStatus(EGNLoadingProgressState State,
	EGNMenuLanguage Language);

/**
 * How long the finished screen is still owed to the player.
 *
 * PURE, and pure is the point. This is the whole "the hold is not a fake bar"
 * claim reduced to arithmetic that cannot reach LastReportedProgress:
 *
 *   - not complete          -> 0. The engine has not finished; there is nothing
 *                             to hold, and holding would delay a load.
 *   - complete, under dwell -> the remainder
 *   - complete, past dwell  -> exactly 0, never negative
 *
 * Total, monotone non-increasing in SecondsInComplete, and independent of every
 * other field on the widget.
 */
GRANDPANIGHT_API float GNLoadingDwellRemaining(bool bIsComplete,
	float SecondsInComplete, float MinimumDwellSeconds);

// ===========================================================================
// LAYOUT - authored as numbers, checked as arithmetic
// ===========================================================================

/** The lockup's rect: the type block, bottom-left, inset from both edges. */
GRANDPANIGHT_API FGNLoadingRect GNLoadingLockupRect(float ViewportWidth,
	float ViewportHeight);
/** The light pool's rect: a fixed size, anchored to the RIGHT edge at mid
 *  height, so it is horizontally disjoint from a left-anchored lockup at every
 *  viewport the project ships to. */
GRANDPANIGHT_API FGNLoadingRect GNLoadingPoolRect(float ViewportWidth,
	float ViewportHeight);
/** The smallest viewport width at which the lockup and the pool provably cannot
 *  overlap. Below it the arithmetic fails honestly rather than clipping - the
 *  layout test asserts disjointness at this width and collision below it. */
GRANDPANIGHT_API float GNLoadingMinimumViewportWidth();

/**
 * The lockup's rows, in the order BuildTree adds them: overline, area, status,
 * divider, bar, percentage.
 *
 * PURE and side-effect free - no world, no widget instance, no time - so a test
 * can assert the COMPOSED block without constructing one. It is not a second
 * description of the build: BuildTree reads the same GNLoadingPrivate::LockupRow
 * table for every row height and gap it sets, and this function composes those
 * rows in order with their Top offsets. So a row resized, added or removed in
 * that table moves both the screen and this table, and a reorder on either side
 * is caught by the layout test's kind-by-kind comparison - which is what lets
 * NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport compare the
 * product against the design instead of comparing a test-side restatement to
 * itself (RV21-3).
 *
 * The returned reference is to a function-local static built on first call.
 */
GRANDPANIGHT_API const TArray<FGNLoadingLockupRow>& GNLoadingLockupRows();
