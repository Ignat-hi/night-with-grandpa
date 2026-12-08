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
// The spec already defines every widget this class builds, with their numbers:
//   §3.2  WBP_NightClock     top-centre, offset 40 px, Roboto 26, #C8C2B4,
//                            `%02d:%02d`, amber #D8C89A once past hour 5,
//                            50 % opacity in L_ParkNight (Phase 1: the clock is
//                            atmosphere, not a countdown).
//   §5.2  WBP_ObjectiveLine  top-centre, offset 96 px, Roboto 24, #B0AA9C,
//                            auto-wrap at 900 px, fade in 0.6 / hold 2.8 /
//                            out 0.6 = 4 s, and NEVER a persistent tracker.
//   §1.2  The ONLY numerals permitted in the HUD are the night clock. So the
//         objective line carries no numbers, and a test asserts that.
//   §3.3  WBP_StaminaBar     one pool, two skins, no second bar (DEFEND wave).
//   §3.4  WBP_FlashlightBattery  bottom-left, 5 discrete cells, flicker strip.
//   §4    WBP_ListenVignette     full-screen, Z 0: edge darkening, letterbox,
//                                pulse ring; engage 0.18 s / release 0.30 s.
//   §5.1  WBP_CrouchIndicator    bottom-centre above the bar, text only.
//
// The last three are the G-2 spec-gap widgets (owner ruling #7, 2026-12-08):
// docs_4_spec.md:52 recorded them as "NOT DRAWN — only clock + objective
// built". All four now exist in this tree.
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

class UBorder;
class UCanvasPanel;
class UImage;
class UTextBlock;
class UTexture2D;
class UProgressBar;
class AGNCharacter;

/** The character's charge band (GNCharacter.h:63-76). Forward-declared with the
 *  same fixed underlying type so the HUD's pure helpers can take it without
 *  this header dragging in all of Character/GNCharacter.h; the widget .cpp and
 *  the tests include that header for the enumerators. */
enum class EGNBatteryBand : uint8;

/**
 * The night HUD: a clock, a one-shot objective line, one bottom-centre
 * stamina/breath bar, a bottom-left flashlight gauge, a full-screen listen
 * vignette, and a crouch indicator.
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
 *     functions `StaminaBarOpacity` and `StaminaBarScale` - testable headless -
 *     and it costs one sin() per tick ONLY while the bar is visible, breath is
 *     held and the value is under 0.2, the one window in which the pulse can
 *     run. The spec's opacity band is 0.75..1.0; the shipped trough is 0.45
 *     (documented in the class history) and the spec's 1.0 -> 1.06 SCALE half
 *     is implemented here.
 *
 * GEOMETRY, measured rather than inherited: the spec's fixed "bottom offset
 * 120 px (clears the subtitle's 90 px)" assumes a bottom-anchored subtitle.
 * The shipped subtitle is fraction-anchored (`GNSubtitleWidget.h:146`,
 * 0.86 x screen height, 90 px tall), so at 1080p its band spans 61..151 px
 * from the bottom edge and BOTH 64 and the spec's own 120 sit inside it. A
 * fixed pixel offset cannot clear that band at every height, so the bar is
 * anchored 6 px ABOVE the subtitle band's top edge in the same fraction space
 * (BuildWidgetTree) and clears it by construction. The crouch indicator stacks
 * on the bar's own top edge for the same reason.
 *
 * ── The three G-2 widgets, and where their data comes from ──
 *   * Battery: `AGNCharacter::GetFlashlightBatteryNormalized()` (GNCharacter.h
 *     :353-354), `IsFlashlightOn()` (:243-244) and `GetBatteryBand()`
 *     (:361-364). The band thresholds are the CHARACTER's (BatteryLowFraction
 *     :1092 = 0.20, BatteryCriticalFraction :1097 = 0.05), so the gauge and the
 *     beam cannot disagree about when the light is dying. The gauge reads
 *     `UGNUIStatics::GetBatteryNormalized/IsBatteryDataAvailable` (GNUIStatics
 *     .h:77-88) rather than the pawn directly, mirroring the stamina bar.
 *     ⚠ RESIDUAL: the flicker RATES (`BatteryFlickerHz` :1109 = 7,
 *     `BatteryFlickerHzCritical` :1113 = 12) are protected on the character
 *     with no public getter, so the widget carries `BatteryLowFlickerHz` /
 *     `BatteryCriticalFlickerHz` defaults matching them. UI_SPEC.md §3.4 says
 *     the UI strobe must share the beam's rate; making that one value needs a
 *     `GetBatteryFlickerHz()` on GNCharacter (another lane's file).
 *   * Listen vignette: `AGNCharacter::IsListening()` (GNCharacter.h:246-247),
 *     per UI_SPEC.md §4: edge darkening 0 -> 0.82 over 0.18 s, letterbox 12 %
 *     of height at 0.55, pulse ring at 0.55 Hz scaling 0.86 -> 1.0 with
 *     opacity 0.10 -> 0.0, release 0.30 s (deliberately slower: a snap-off
 *     reads as a camera cut). The radial gradients are 256x256 transient
 *     textures generated at build time - Content/ has no vignette texture, and
 *     a UMG material is editor work. The FOV narrow and the audio duck that
 *     UI_SPEC.md §4.1 also lists are NOT this widget's: the FOV is the
 *     character's camera and the duck is the audio lane's.
 *   * Crouch: `ACharacter::IsCrouched()` (Character.h:855) - engine state, no
 *     project variable. UI_SPEC.md §5.1: text only, no icon (Content/ has no
 *     art), bottom-centre above the bar. The copy is [DRAFT]: no GDD- or
 *     LO-approved string exists; RU «ПРИСЕЛ» / EN "CROUCH".
 *
 * STILL deliberately absent, per UI_SPEC.md §1.2-§1.4: no health bar (there is
 * no damage system), no minimap, no compass, no proximity readout. EGNProximity
 * is not included here and must never be (GNSubtitleWidget.h:34-44 argues the
 * same point from the other side: a "how close is he" number converts a
 * listening problem into a reading problem, and the listening problem is the
 * game). The bar carries no numerals: UI_SPEC.md §1.2 permits digits only in
 * the night clock. The listen vignette must never point at the threat
 * (UI_SPEC.md §4: "your body changed", never "he is there") - it is a single
 * centred ring and an edge falloff, with no directional term anywhere.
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
	// The stamina/breath bar. Four pure helpers so the rules are asserted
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

	/** The SCALE half of the same pulse: 1.0 normally, 1.0 -> 1.06 at 2 Hz
	 *  under exactly the gate `StaminaBarOpacity` uses (UI_SPEC.md §3.3:145:
	 *  "scale 1.0->1.06, opacity 0.75->1.0"). Both helpers share one waveform,
	 *  so the two halves can never pulse out of phase. */
	static float StaminaBarScale(float Normalized, bool bHoldingBreath, float Seconds);

	// ---------------------------------------------------------------------
	// WBP_FlashlightBattery (UI_SPEC.md §3.4). Four pure helpers; the runtime
	// gauge is five UBorder cells and a 4 px flicker strip.
	// ---------------------------------------------------------------------

	/** UI_SPEC.md §3.4: hidden when the battery is full and the light is off.
	 *  Any other combination - beam on, or charge below full - shows the gauge,
	 *  so a recovering battery is visible while the light is off. */
	static bool ShouldShowBatteryGauge(bool bFlashlightOn, float Normalized);

	/** How many of the five cells are lit, 0..5.
	 *  `Ceil(Normalized * 5)`: any non-zero fraction of a cell lights it, and
	 *  exactly 1.0 lights all five. Ceil and not round, because a gauge that
	 *  reads "empty" while the battery still has 1 % is a gauge that lies at
	 *  the one moment the player is watching it. */
	static int32 BatteryCellCount(float Normalized);

	/** One cell's tint. Spent cells are #2A2620; lit cells are the spec's
	 *  charged amber #C89A3C, except in the critical band where the last cell
	 *  goes #A32B1E (UI_SPEC.md §3.4's `critical` state). The band comes from
	 *  AGNCharacter::GetBatteryBand(), so the widget does not own a second
	 *  threshold pair. */
	static FLinearColor BatteryCellColour(EGNBatteryBand Band, bool bLit);

	/** The flicker strip's opacity: 0 in the full and empty bands, otherwise a
	 *  square wave at the band's rate - ~7 Hz low, ~12 Hz critical
	 *  (UI_SPEC.md §3.4). The rates are parameters because the widget passes
	 *  its own UPROPERTY copies of the character's protected flicker fields;
	 *  see the residual note in the class comment. */
	static float BatteryBandStrobe(EGNBatteryBand Band, float Seconds, float LowHz, float CriticalHz);

	// ---------------------------------------------------------------------
	// WBP_ListenVignette (UI_SPEC.md §4). The spec's state machine, as three
	// pure functions: Engage 0.18 s, Holding (ring 0.55 Hz), Release 0.30 s.
	// ---------------------------------------------------------------------

	/** One frame of the vignette envelope. Rising at 0.82/0.18 per second,
	 *  falling at 0.82/0.30 - the release is deliberately slower
	 *  (UI_SPEC.md §4: "coming out of listening is the moment the player is
	 *  most vulnerable"). Clamped to [0, 0.82], and a mid-flight reversal just
	 *  changes which rate applies, so an interrupted engage fades from where it
	 *  actually is rather than snapping. */
	static float ListenVignetteStep(float Current, bool bListening, float DeltaSeconds);

	/** Letterbox bar height as a fraction of viewport height: 12 % at full
	 *  vignette, proportional below it (UI_SPEC.md §4 element 2). */
	static float ListenLetterboxFraction(float VignetteOpacity);

	/** The pulse ring's sine phase, 0..1, at UI_SPEC.md §4's 0.55 Hz. 0.55 and
	 *  not 0.5: at 0.55 Hz it reads as a heartbeat rather than an animation. */
	static float ListenRingPhase01(float Seconds);

	/** Ring render scale, 0.86 -> 1.0 across the phase. */
	static float ListenRingScale(float Phase01);

	/** Ring opacity, 0.10 -> 0.0 across the phase (dimmest as it is widest). */
	static float ListenRingOpacity(float Phase01);

	// ---------------------------------------------------------------------
	// WBP_CrouchIndicator (UI_SPEC.md §5.1)
	// ---------------------------------------------------------------------

	/** Visible while crouched, Collapsed otherwise (UI_SPEC.md §5.1). */
	static bool ShouldShowCrouchIndicator(bool bCrouched);

	/** [DRAFT] RU «ПРИСЕЛ» / EN "CROUCH": UI_SPEC.md §5.1 specifies the layout
	 *  and the register but no string, and no GDD or LO-approved copy exists.
	 *  Uppercase in both languages because the spec asks for uppercase. */
	static FText CrouchTextForLanguage(bool bRussian);

	// --- Runtime state, Blueprint-readable ---

	/** The clock string currently on screen. Empty before the first tick. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	FText GetClockText() const;

	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	FText GetObjectiveText() const { return CurrentObjectiveText; }

	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	float GetObjectiveOpacity() const { return ObjectiveOpacity; }

	/** The listen envelope currently applied, 0..0.82. 0 means the vignette is
	 *  collapsed and costs nothing. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	float GetListenVignetteOpacity() const { return ListenVignetteOpacity; }

	/** True while the crouch line is on screen. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|HUD")
	bool IsCrouchIndicatorVisible() const { return bCachedCrouchVisible; }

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
	/** Builds the CanvasPanel + two TextBlocks + the four G-2 widgets in C++.
	 *  Idempotent, and a no-op if a Widget Blueprint already supplied a root. */
	void BuildWidgetTree();

	/** Polls the night clock and pushes it to the text block. */
	void UpdateClock();

	/** Drives the objective line's opacity, and clears the text when its life
	 *  has run out so no stale string survives. */
	void UpdateObjective(float DeltaSeconds);

	/** Resolves the owning pawn, applies the visibility rule, and pushes the
	 *  value, the band colour and the low-breath pulse (opacity + scale). */
	void UpdateStaminaBar();

	/** Drives the five-cell gauge from the pawn's real battery. Reads the band
	 *  from the character, so the gauge and the beam agree by construction. */
	void UpdateBatteryGauge();

	/** Advances the listen envelope and pushes it to the vignette, the two
	 *  letterbox bars and the pulse ring. Collapses the whole group at 0. */
	void UpdateListenVignette(float DeltaSeconds);

	/** Shows/hides the crouch line and keeps its copy in the live language. */
	void UpdateCrouchIndicator();

	/** Re-anchors the two letterbox bars to `Fraction` of the viewport height
	 *  (top from the top edge, bottom from the bottom edge). Anchor-space, so
	 *  it is resolution-independent without reading the geometry. */
	void ApplyListenLetterboxAnchors(float Fraction);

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

	// --- WBP_FlashlightBattery ---
	// Five discrete cells and a flicker strip inside a 140 x 20 panel anchored
	// 48 px from the bottom-left corner (UI_SPEC.md §3.4's final layout).
	UPROPERTY(Transient)
	TObjectPtr<UCanvasPanel> BatteryPanel;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UBorder>> BatteryCells;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> BatteryFlickerStrip;

	// --- WBP_ListenVignette ---
	// Full-screen edge-darkening image + two letterbox bars + one ring, all
	// Z 0..2 so they sit UNDER the clock (10) and objective (20).
	UPROPERTY(Transient)
	TObjectPtr<UImage> ListenVignetteImage;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> LetterboxTop;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> LetterboxBottom;

	UPROPERTY(Transient)
	TObjectPtr<UImage> ListenRingImage;

	/** The 256x256 radial-gradient masks, generated once per widget. Held as
	 *  UPROPERTYs so a texture referenced only by a Slate brush cannot be
	 *  collected out from under it. */
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> ListenVignetteTexture;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> ListenRingTexture;

	// --- WBP_CrouchIndicator ---
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> CrouchTextBlock;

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

	/** Battery layout, UI_SPEC.md §3.4 verbatim: offsets 48/48, panel 140 x 20,
	 *  cells 24 x 14 with 4 px gaps, a 4 px flicker strip beneath. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryLeftOffset = 48.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryBottomOffset = 48.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryPanelWidth = 140.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryPanelHeight = 20.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryCellWidth = 24.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryCellHeight = 14.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryCellGap = 4.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryFlickerHeight = 4.0f;

	/** ⚠ COPIES, and the reason is a missing accessor, not a choice: the
	 *  character's BatteryFlickerHz/BatteryFlickerHzCritical (GNCharacter.h
	 *  :1109/:1113) are protected with no getter. Defaults match those fields
	 *  and UI_SPEC.md §3.4 (7 Hz low, 12 Hz critical). One source needs a
	 *  GetBatteryFlickerHz() on AGNCharacter. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryLowFlickerHz = 7.0f;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float BatteryCriticalFlickerHz = 12.0f;

	/** Crouch line: UI_SPEC.md §5.1's font size, letter-spacing and the gap it
	 *  keeps above the stamina bar's own top edge. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	int32 CrouchFontSize = 18;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	int32 CrouchLetterSpacing = 6;

	UPROPERTY(EditAnywhere, Category = "Grandpa|HUD")
	float CrouchGapAboveBar = 4.0f;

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

	/** The live listen envelope, 0..0.82 (UI_SPEC.md §4's max opacity). */
	UPROPERTY(Transient)
	float ListenVignetteOpacity = 0.0f;

	/** Last anchor fraction pushed to the letterbox, so layout is invalidated
	 *  only while the envelope actually moves. Negative = never applied. */
	UPROPERTY(Transient)
	float CachedLetterboxFraction = -1.0f;

	UPROPERTY(Transient)
	bool bCachedListenVisible = false;

	/** Last battery band pushed to the cells, as the enum's uint8. 255 = never
	 *  painted (EGNBatteryBand has no 255 value), so the first tick always
	 *  paints even at Full. Decimal because UHT parses these defaults. */
	UPROPERTY(Transient)
	uint8 CachedBatteryBand = 255;

	UPROPERTY(Transient)
	int32 CachedBatteryCells = -1;

	UPROPERTY(Transient)
	bool bCachedCrouchVisible = false;

	UPROPERTY(Transient)
	bool bCachedCrouchRussian = true;
};
