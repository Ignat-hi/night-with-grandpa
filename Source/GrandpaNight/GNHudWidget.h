// Night with Grandpa — the night HUD (C++ half).
//
// WHY THIS EXISTS. The owner's 2026-11-03 playtest complaint was "where is the
// gameplay?" — and the measured answer was that the game showed the player
// NOTHING: no clock, no objective, no line of copy anywhere on screen. The park
// was enterable (see Research/w77_gate_court_2026-11-03.md) and the loop ran,
// but a first-time player had no way to learn that the night ends at 06:00 or
// what the night is for. A survival-horror game may hide the threat; it cannot
// hide the premise.
//
// ── Scope is taken from Research/UI_SPEC.md, not invented here ──
// The spec already defines both widgets this class builds, with their numbers:
//   §3.2  WBP_NightClock     top-centre, offset 40 px, Roboto 26, #C8C2B4,
//                            `%02d:%02d`, amber #D8C89A once past hour 5,
//                            50 % opacity in L_ParkNight (Phase 1: the clock is
//                            atmosphere, not a countdown).
//   §5.2  WBP_ObjectiveLine  top-centre, offset 96 px, Roboto 24, #B0AA9C,
//                            auto-wrap at 900 px, fade in 0.6 / hold 2.8 /
//                            out 0.6 = 4 s, and NEVER a persistent tracker.
//   §1.2  The ONLY numerals permitted in the HUD are the night clock. So the
//         objective line carries no numbers, and a test asserts that.
//
// ── The spec's delivery route could not be used, and this is why ──
// UI_SPEC.md §3.1 assumed a level Blueprint would call `Create Widget(WBP_HUD)`.
// This project has no WBP_HUD and no AHUD subclass, and `HUDClass` only accepts
// an AHUD. The proven route in this codebase is a C++ UUserWidget that builds
// its own tree — UGNSubtitleWidget does exactly that and is on screen in every
// packaged run. This class follows that pattern; the GameMode creates it.
//
// ── Tick contract ──
// Same as GNSubtitleWidget.h:64-75 and for the same reason. The clock is a PULL
// from AGrandpaNightGameMode::GetCurrentGameHour() in NativeTick, because
// UI_SPEC.md §3.2 measured that OnGameHourPassed has never been observed firing
// in PIE. This class must NOT carry meta=(DisableNativeTick).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GNHudWidget.generated.h"

class UTextBlock;
class UProgressBar;
class AGNCharacter;

/**
 * The night HUD: a clock, a one-shot objective line, and ONE bottom-centre
 * stamina/breath bar.
 *
 * ⛔ THE "no stamina bar" LINE THAT USED TO SIT HERE IS SUPERSEDED, and the
 * reason is the DEFEND design rather than a change of taste: breath-hold spends
 * the sprint pool (design_defend.md §3.4), and a resource the player cannot see
 * is a resource that reads as a broken key. UI_SPEC.md §3.3:131-133's rule is
 * "one pool ... no second bar, no second widget" - so this is the SAME one bar,
 * skinned for whichever of the two verbs is running, and it is on screen only
 * while a chase OR a hide is active. In the base loop it does not exist; that
 * is what keeps sprint from being advertised outside a chase.
 *
 * TWO DELIBERATE DEVIATIONS FROM UI_SPEC.md §3.3, both required by the design
 * that supersedes it (design_defend.md §3.4:390-393):
 *   - `UI_SPEC.md:138` says "No ProgressBar" - its default style draws a
 *     rounded, gradient-filled bar that cannot read as a Soviet gauge. The
 *     DEFEND design specifies a UProgressBar instead, because Percent and ONE
 *     flat fill tint (SetFillColorAndOpacity) are the values the headless suite
 *     can assert. The palette rule survives - the fill is a single tint per
 *     band, never a gradient of our own - and the default style's corner
 *     rounding at 8 px is a residual RENDER-GATE item, not a claim.
 *   - `UI_SPEC.md:149` requires the 2 Hz pulse to be a UWidgetAnimation rather
 *     than a tick. This class builds its tree in C++ and this project has no
 *     Widget Blueprint to author an animation in, so the pulse is the pure
 *     function `StaminaBarOpacity` - testable headless - and it costs one
 *     sin() per tick ONLY while the bar is visible, breath is held and the
 *     value is under 0.2, the one window in which the pulse can run. The
 *     spec's 1.06 scale is not implemented; opacity 0.45..1.0 is the pulse.
 *
 * GEOMETRY, measured rather than inherited: the spec's fixed "bottom offset
 * 120 px (clears the subtitle's 90 px)" assumes a bottom-anchored subtitle.
 * The shipped subtitle is fraction-anchored (`GNSubtitleWidget.h:146`,
 * 0.86 x screen height, 90 px tall), so at 1080p its band spans 61..151 px
 * from the bottom edge and BOTH 64 and the spec's own 120 sit inside it. A
 * fixed pixel offset cannot clear that band at every height, so the bar is
 * anchored 6 px ABOVE the subtitle band's top edge in the same fraction space
 * (BuildWidgetTree) and clears it by construction.
 *
 * STILL deliberately absent, per UI_SPEC.md §1.2-§1.4: no health bar (there is
 * no damage system), no minimap, no compass, no proximity readout. EGNProximity
 * is not included here and must never be (GNSubtitleWidget.h:34-44 argues the
 * same point from the other side: a "how close is he" number converts a
 * listening problem into a reading problem, and the listening problem is the
 * game). The bar carries no numerals: UI_SPEC.md §1.2 permits digits only in
 * the night clock.
 *
 * The static helpers are static so the formatting, colour and visibility rules
 * can be tested without a world, a controller or a viewport — the suite has no
 * PIE.
 */
UCLASS(Blueprintable)
class GRANDPANIGHT_API UGNHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UGNHudWidget(const FObjectInitializer& ObjectInitializer);

	// --- UUserWidget ---
	virtual bool Initialize() override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	// ---------------------------------------------------------------------
	// Pure formatting helpers — the spec's rules, as code a test can call.
	// ---------------------------------------------------------------------

	/**
	 * "00:00" .. "06:00", and nothing else.
	 *
	 * FText::AsNumber is WRONG here (UI_SPEC.md §3.2): it localises digits and
	 * adds grouping, so the RU and EN clocks would differ. A clock is not a
	 * sentence. Minutes are floored, never rounded, so 05:59.9 reads 05:59 and
	 * the clock cannot claim 06:00 before the night is actually over.
	 */
	static FString FormatNightClock(float GameHour);

	/** #C8C2B4 (dirty bone) until hour 5, then #D8C89A (sodium amber).
	 *  UI_SPEC.md §3.2: 05:00-06:00 is when the clock becomes the antagonist.
	 *  Threshold is NightProgress >= 5/6, i.e. hour 5.0 of 6 - the spec's own
	 *  parenthetical "(hour 5)". The literal 0.833 in that sentence is 4.998 h,
	 *  so the rounded number is not used: it would flip the colour two seconds
	 *  early and a test would have to encode the drift. */
	static FLinearColor NightClockColour(float NightProgress);

	/**
	 * The objective line's opacity for a time `Seconds` into a life of
	 * `LifetimeSeconds`. The curve is 15 % fade in, 70 % hold, 15 % fade out —
	 * at the default 4 s that is 0.6 / 2.8 / 0.6 (UI_SPEC.md §5.2); 0 outside
	 * [0, LifetimeSeconds). Scaling by the property is what makes the fade and
	 * the clear one rule. Exposed as a function of time rather than driven from
	 * a stored curve so a test can walk it without a tick.
	 */
	static float ObjectiveOpacityAt(float Seconds, float LifetimeSeconds = 4.0f);

	/** Bilingual objective copy. No digits (UI_SPEC.md §1.2). */
	static FText ObjectiveTextForLanguage(bool bRussian);

	/**
	 * Whether the objective line may be revealed yet.
	 *
	 * Two conditions, and the second one was measured rather than assumed. The
	 * spec says the line appears "past the intro cutscene" (UI_SPEC.md §5.2),
	 * and a fixed delay does not achieve that: with `ObjectiveRevealDelaySeconds
	 * = 8.0` the line was revealed at frame 649 while `CS_01_Gate` only reported
	 * FINISHED at frame 710 - 61 frames (about one second) EARLY, on top of the
	 * cutscene's last shot (`_staging/w84_hud.log:1936` vs `:1942`).
	 *
	 * So the delay is a MINIMUM and the cutscene is a veto: the line waits for
	 * both. That also survives a cutscene that runs long or short, which a
	 * second magic number would not.
	 */
	static bool ShouldRevealObjective(float ElapsedSeconds, float DelaySeconds, bool bCutscenePlaying);

	// ---------------------------------------------------------------------
	// The stamina/breath bar. Three pure helpers so the rules are asserted
	// without a widget, and one runtime update in NativeTick.
	// ---------------------------------------------------------------------

	/** Visible only while a chase OR a hide is active. A pure predicate
	 *  because "the bar must not advertise sprint in the base loop" is a
	 *  design rule, not a rendering detail. */
	static bool ShouldShowStaminaBar(bool bChaseActive, bool bHiding);

	/** >0.5 bone-white, 0.2..0.5 sodium amber, <0.2 a dirty red. The three
	 *  bands are GAMEPLAY_LOOP.md:590's, and the colours are the clock's own
	 *  pair plus one, so the HUD speaks one palette. */
	static FLinearColor StaminaBarColour(float Normalized);

	/** 1.0 normally, and a 2 Hz pulse while holding breath below 0.2 - the
	 *  "you are about to be forced to exhale" warning (GAMEPLAY_LOOP.md:590).
	 *  Takes the clock in seconds so the pulse is frame-rate independent and
	 *  reproducible in a test. */
	static float StaminaBarOpacity(float Normalized, bool bHoldingBreath, float Seconds);

	// --- Runtime state, Blueprint-readable ---

	/** The clock string currently on screen. Empty before the first tick. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	FText GetClockText() const;

	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	FText GetObjectiveText() const { return CurrentObjectiveText; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	float GetObjectiveOpacity() const { return ObjectiveOpacity; }

	/** Starts the objective line's 4 s life. Idempotent while one is running, so
	 *  a caller that asks twice does not restart the fade mid-sentence. */
	void ShowObjective();

	/** Phase 1 (L_ParkNight) renders the clock at 50 %: present and readable,
	 *  not a countdown the player is being timed against (UI_SPEC.md §3.2).
	 *
	 * ⛔ The implemented route is ONE value for every map: the GameMode applies
	 * its CDO property `HudClockOpacity = 0.5f` (GrandpaNightGameMode.h:668)
	 * at widget creation (GrandpaNightGameMode.cpp:3185). UI_SPEC.md:126 asks
	 * for a per-level parameter "set by the level Blueprint"; that mechanism is
	 * NOT implemented. A level wanting a different opacity must override the
	 * GameMode class or call this setter from its own Blueprint. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|HUD")
	void SetClockOpacity(float InOpacity);

protected:
	/** Builds the CanvasPanel + two TextBlocks in C++. Idempotent, and a no-op
	 *  if a Widget Blueprint already supplied a root. */
	void BuildWidgetTree();

	/** Polls the night clock and pushes it to the text block. */
	void UpdateClock();

	/** Drives the objective line's opacity, and clears the text when its life
	 *  has run out so no stale string survives. */
	void UpdateObjective(float DeltaSeconds);

	/** Resolves the owning pawn, applies the visibility rule, and pushes the
	 *  value, the band colour and the low-breath pulse. */
	void UpdateStaminaBar();

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float ClockTopOffset = 40.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float ObjectiveTopOffset = 96.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	int32 ClockFontSize = 26;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	int32 ObjectiveFontSize = 24;

	/** Total life of the objective line: 0.6 + 2.8 + 0.6 (UI_SPEC.md §5.2). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float ObjectiveLifetimeSeconds = 4.0f;

	/** Assigned by BuildWidgetTree(). NOT meta=(BindWidget): that tag is only
	 *  consumed by the Widget Blueprint compiler and would demand a WBP this
	 *  project does not have. */
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ClockTextBlock;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ObjectiveTextBlock;

	/** The one bar, 320 x 8 px, bottom-centre. Built by BuildWidgetTree(). */
	UPROPERTY(Transient)
	TObjectPtr<UProgressBar> StaminaBar;

	/** Fraction of viewport height at which the subtitle band's TOP edge sits.
	 *  Mirrors the CDO default of UGNSubtitleWidget::SubtitleScreenPosition.Y
	 *  (GNSubtitleWidget.h:146: 0.86). That property is protected, so it cannot
	 *  be read from here; if it moves, this must move with it. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float SubtitleBandTopFraction = 0.86f;

	/** Gap in px between the bar's bottom edge and the subtitle band's top edge.
	 *  The bar sits ABOVE the band so a subtitle can never overlap it - see the
	 *  geometry note in the class comment for the measurement that ruled out a
	 *  fixed bottom offset (including the spec's own 120 px). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float StaminaBarGapAboveSubtitles = 6.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float StaminaBarWidth = 320.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float StaminaBarHeight = 8.0f;

	/** Last string pushed to the clock, so SetText runs only on a change. */
	UPROPERTY(Transient)
	FString CachedClockString;

	UPROPERTY(Transient)
	FText CurrentObjectiveText;

	/** Seconds into the objective line's life; negative = not showing. */
	UPROPERTY(Transient)
	float ObjectiveElapsed = -1.0f;

	UPROPERTY(Transient)
	float ObjectiveOpacity = 0.0f;

	/** Multiplied into the clock's own render opacity. */
	UPROPERTY(Transient)
	float ClockOpacity = 1.0f;

};
