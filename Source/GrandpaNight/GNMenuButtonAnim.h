// Night with Grandpa - the menu rows' look and the curve that moves it.
//
// ===========================================================================
// WHY THIS IS A SEPARATE FILE
// ===========================================================================
// Three of the four findings about the menu screen are about APPEARANCE, and all
// three are arithmetic that has to be right rather than taste that has to be
// tuned:
//
//   1. The shipped row rendered as light engine grey (#A1A1AB measured) while
//      the code asked for #595D64. The cause was the brush, not the tint. The
//      class-default UButton style's brushes are procedurally drawn
//      FSlateRoundedBoxBrush objects filled with FUMGColor::Secondary =
//      FLinearColor(0.495466, 0.495466, 0.495466), and SButton::OnPaint is a
//      PURE MULTIPLY chain - Slate/Private/Widgets/Input/SButton.cpp:182-189,
//      specifically :188 - so a tint can only DARKEN. Multiply cannot brighten a
//      0.356-linear slab with a 0.10 tint, which is why no tint ever applied.
//      The fix is a brush whose colour IS its tint: FSlateColorBrush
//      (SlateCore/Public/Brushes/SlateColorBrush.h:12-49).
//
//   2. The row label measured about 2.24:1 against the slab it actually
//      rendered on. Contrast is computable in a header, testable in a test, and
//      checkable in CI. It is not a thing to eyeball.
//
//   3. THE ROW WAS BRICK-RED ON HOVER, AND THE REASON IS STRUCTURAL, NOT A TASTE
//      CALL. UGNMenuRowWidget::ApplyAppearance (GNMenuWidget.cpp:1991-2010)
//      paints four things: Accent, HoverWash, Label, Value. It does NOT paint
//      the slab - the slab is a STATIC FButtonStyle installed once at build
//      (GNMenuWidget.cpp:276-293, applied at :1688 and :1975). So the slab-lift term in
//      FAppearance::Slab reached no widget at all, and THE HOVER WASH WAS THE
//      ONLY ANIMATED HOVER SIGNAL ON THE ROW. At alpha 0.34 of Palette.Accent
//      over Slate's own SlabHovered it composited to sRGB #926366 - brick. Fixing
//      the hue of the only signal that exists is not a knob, it is the defect.
//
// WHY THE ANIMATION IS A STRUCT AND NOT A UWidgetAnimation
// =========================================================
// UWidgetAnimation is a UPROPERTY-backed timeline that a Widget Blueprint
// authors in the details panel. This project has ZERO WidgetBlueprint assets
// (measured: 0 files matching *Widget*.uasset under Content/), and there is no
// C++ API that authors a keyframe track - UWidgetAnimation's tracks are
// Blueprint-serialised, not constructible from script. So an animation in C++
// UMG has to be a function of state and time, and this file is that function.
//
// WHY NOT TIMERS AND NOT LATENT ACTIONS
// =====================================
// Both need a UWorld. The menu must animate on the pause screen, where the
// world is PAUSED and timers do not tick, and the render test that is this
// feature's only visual proof has no world at all. A timer-driven animation is
// an animation that cannot be photographed. A latent action is worse: it cannot
// be stepped by an exact amount.
//
// WHY A CRITICALLY DAMPED SPRING AND NOT PER-TICK EXPONENTIAL SMOOTHING
// =======================================================================
// Both are frame-rate independent from one code path and both hold no timer.
// The spring wins on four measurable properties, and each has a test:
//
//   (a) IT CARRIES MOMENTUM, SO A REVERSAL DOES NOT SNAP. Exponential smoothing
//       has no memory of direction: flip the input and the very next step already
//       moves the new way - measured at 0 ms of "carry" for every release tested.
//       A second-order system keeps its velocity, so a hover-in that is
//       interrupted keeps RISING for a while before it turns around. Measured on
//       the hover channel (omega 35 in, 20 out), released mid-flight:
//
//           released 10 ms in, at value 0.049  ->  rises 44 ms more, +0.147
//           released 20 ms in, at value 0.156  ->  rises 39 ms more, +0.189
//           released 30 ms in, at value 0.283  ->  rises 34 ms more, +0.180
//           released 40 ms in, at value 0.408  ->  rises 29 ms more, +0.149
//           released 50 ms in, at value 0.522  ->  rises 24 ms more, +0.114
//           released 80 ms in, at value 0.769  ->  rises 13 ms more, +0.038
//           exponential smoothing, every case  ->  rises  0 ms
//
//       The 30 ms case is the one that matters and it is not a subtlety: its
//       channel peaks at 0.462, a tenth of the way from rest to fully lit and
//       eighty per cent further along than where it started - while an
//       exponential smoother on the same channel, same release, is already down
//       at 0.241, BELOW where it started, thirty milliseconds later. A player
//       sweeping a pointer across a menu interrupts nearly every hover before it
//       finishes, so that is the case the player actually sees, and it is the
//       case where the two models differ on screen.
//   (b) IT IS EXACT IN dt, NOT MERELY MONOTONE. The critical solution is closed
//       form, so one 0.5 s step and thirty 1/60 s steps agree to float precision
//       - IN THE VALUE *AND* IN THE VELOCITY. That matters concretely:
//       AdvanceAppearance(0.5f, 30) is what the render test photographs
//       (GNMenuWidgetRenderTests.cpp:862) and AdvanceAppearance(0.6f) is what
//       the unit test asserts, and if those two disagree then the render gate
//       is photographing a state no test holds.
//   (c) DAMPING IS A STATED CONSTRAINT, NOT A LUCKY NUMBER. A spring rings unless
//       you damp it; zeta is the damping ratio and 1.0 is "as fast as possible
//       with no overshoot". An exponential smoothing constant has no such
//       statement to make.
//   (d) IT CANNOT RING, and a menu that rings looks like a physics toy.
//
// Everything here is a PURE FUNCTION of (state, time, dt). Nothing in this file
// touches a widget, a world, or a render thread. That is what lets the same code
// be driven by NativeTick in game and stepped by hand in a test.

#pragma once

#include "CoreMinimal.h"

// ===========================================================================
// TUNING - declared before the structs because FGNMenuButtonAnim initialises a
// member from one of them, and a struct cannot see a constant declared after it.
// ===========================================================================

namespace GNMenuButtonAnim
{
	/** Angular frequencies, in rad/s, of the CRITICALLY DAMPED springs that
	 *  drive each channel. For zeta = 1 a step response is
	 *  1 - (1 + w*t) * exp(-w*t), which is 63% complete at w*t = 0.75 and 90%
	 *  complete at w*t = 3.89 - so every number below is a readable "how long
	 *  until it looks finished", not a magic rate.
	 *
	 *  Attack is faster than release on every channel, because a real control
	 *  snaps toward you and eases back. A menu that eases in as fast as it eases
	 *  out reads as a screensaver. */
	inline constexpr float HoverInOmega		= 35.0f;	// 90% in ~0.111 s
	inline constexpr float HoverOutOmega	= 20.0f;	// 90% out in ~0.195 s
	inline constexpr float PressInOmega		= 78.0f;	// 90% in ~0.050 s
	inline constexpr float PressOutOmega	= 24.0f;	// 90% out in ~0.162 s
	inline constexpr float FocusInOmega		= 28.0f;	// 90% in ~0.139 s
	inline constexpr float FocusOutOmega	= 16.0f;	// 90% out in ~0.243 s
	inline constexpr float EntranceOmega		= 16.0f;	// 90% in ~0.243 s

	/** The base period of the idle breath. Two further partials ride on it at
	 *  golden-ratio multiples, so see BreathValue for why one sine is not enough.
	 *  3.6 s is slow enough to be felt rather than watched. */
	inline constexpr float BreathPeriod = 3.6f;

	/** The golden ratio, as the breath's detune AND as the stagger's stride. */
	inline constexpr float Golden = 1.6180339887498949f;

	/** Its reciprocal, declared HERE so a phase scatter and a length multiplier
	 *  cannot drift apart. UGNMenuWidget::AnimPhaseForRow multiplies by this;
	 *  before it existed the reciprocal was a second hardcoded literal in
	 *  GNMenuWidget.cpp and changing Golden moved nothing. */
	inline constexpr float InvGolden = 1.0f / Golden;

	/** The page backdrop: (0.02, 0.02, 0.03) linear at alpha 0.88, the
	 *  measured-correct value. THIS is the one production copy — the widget's
	 *  default member and FGNMenuStyle::Backdrop() both read it, so a change here
	 *  moves the painted page and every contrast measurement together. The
	 *  render/unit tests carry their own literal copies today; they should read
	 *  this constant instead (test lane). */
	inline constexpr FLinearColor BackdropColor(0.02f, 0.02f, 0.03f, 0.88f);

	/** The stagger between two consecutive rows' entrances, in seconds. At
	 *  0.055 s a nine-row page is fully in by ~0.5 s, which is under the 0.5 s
	 *  the eye needs to read a title, so the stagger is felt as a page assembling
	 *  rather than as a delay. Anything above ~0.12 s stops reading as one motion
	 *  and starts reading as lag.
	 *
	 *  ⛔ NOT THE LIVE STAGGER. Every shipped row's EntranceCountdown is 0, so
	 *  this system has no production writer; the page staggers with
	 *  UGNMenuWidget::RevealRowStagger (35 ms/item, uncapped). Removing this
	 *  API requires editing the tests that pin it (deferred, test lane); until
	 *  then do not tune a stagger here and expect the screen to move. */
	inline constexpr float StaggerStep = 0.055f;

	/** The shake a refused row makes. 21 Hz is above the point where a 3px mark
	 *  reads as travel and below the point where it aliases; 0.13 s of decay puts
	 *  the last visible swing around 35 ms after the refusal, which is inside the
	 *  ~100 ms people take to register "it did not respond" and therefore has to
	 *  be fast. */
	inline constexpr float RefusalShakeHz			= 21.0f;
	inline constexpr float RefusalShakeTau			= 0.13f;
	inline constexpr float RefusalShakeDuration	= 0.40f;
	/** Named AmplitudePx, not ShakePx: the function RefusalShakePx below shares
	 *  this namespace and a constant and a function cannot. */
	inline constexpr float RefusalShakeAmplitudePx	= 3.2f;
	/** How much the refusal adds to the accent bar's alpha. This is the refusal's
	 *  PRIMARY channel, not a garnish on the shake: the shake is an offset only
	 *  the row widget can apply (it needs a render transform) and as of this
	 *  writing nobody reads ShakeOffsetPx, so without this flash a refused row
	 *  would refuse silently. */
	inline constexpr float RefusalFlashAlpha		= 0.30f;

	/** The swing of the idle breath, in accent-alpha units either side of rest. */
	inline constexpr float BreathDepth = 0.5f;

	/** How far a focused bar shifts toward the focus hue. Not 1.0, because a full
	 *  shift means a focused row stops being its own colour entirely. */
	inline constexpr float FocusHueBlend = 0.85f;

	/** The longest a page may take to finish staggering in, however many rows it
	 *  has. See EntranceDelayFor for why the window is capped rather than
	 *  proportional. */
	inline constexpr float MaxEntranceWindow = 0.55f;

	/** Resting alpha of the accent bar. 0.22 was invisible enough to read as
	 *  "unbuilt" against a near-black slab; 0.32 is a mark you can find without
	 *  the menu feeling lit. The measured non-text contrast of this mark against
	 *  Palette.Slab is 1.77:1, reported rather than hidden: WCAG 1.4.11 asks 3:1
	 *  of a graphical object only where it is REQUIRED TO UNDERSTAND THE
	 *  CONTENT, and this bar is decorative - the row is understood by its label.
	 *  At full opacity the SHIPPED accent reaches 3.39:1 against Slab, so 3:1 is
	 *  reachable for this mark; it is the resting alpha that lands it at 1.77:1.
	 *  The boundary work on this screen is done by the light 1px rule
	 *  (FGNMenuStyle::Rule, 4.955:1 against the live backdrop), not by this
	 *  mark. ⛔ The earlier "unreachable at any alpha" text quoted the OLD
	 *  (0.640, 0.145, 0.120) accent and is superseded by the palette block at
	 *  :347. */
	inline constexpr float AccentRestAlpha		= 0.32f;
	/** At full hover / press / focus. */
	inline constexpr float AccentHoverAlpha		= 0.98f;

	/** How bright the hover wash gets at full hover.
	 *
	 *  0.34 was brick-red, and lowering it alone would not have helped, because
	 *  the wash's HUE was Palette.Accent - a dried-blood red - and the wash is the
	 *  only animated hover signal the row has (see the header). The two changes
	 *  together are the fix: 0.34 -> 0.28, and the hue moves off the accent and
	 *  onto Palette.WashBase, which is neutral. Measured composited label
	 *  contrast on a hovered row: 4.63:1 before, 6.37:1 after, against an AA floor
	 *  of 4.5:1. The bar at 0.28 also keeps the existing cross-lane assertion
	 *  (GNMenuWidgetTests.cpp:1385, "hovering raises the wash's alpha" -
	 *  `Hovered.Wash.A > 0.2f`) passing with 40% headroom, so no file this lane
	 *  does not own had to change. */
	inline constexpr float WashStrength		= 0.28f;

	/** A focused row gets this fraction of the hover wash, not the whole of it.
	 *  Focus is a softer signal than hover and should look like one. */
	inline constexpr float FocusWashFraction	= 0.55f;

	/** A destructive row's wash alpha AT REST, with nothing hovered and nothing
	 *  focused.
	 *
	 *  ⛔ THIS EXISTS BECAUSE "FIRST-CLASS STATE" WAS MEASURED AND FAILED. With
	 *  the wash gated entirely on hover and focus, a resting primary row and a
	 *  resting destructive row composite to the IDENTICAL slab - both #3E4046 -
	 *  so the only difference between "Quit" and "Play Settings" at rest was a
	 *  three-pixel bar at 42% alpha. The one row on the page that ends the game
	 *  was the hardest one to find. Ten percent is the smallest value that
	 *  separates them without the resting menu looking tinted: a hovered
	 *  destructive row still measures 5.91:1 composited and a resting one 8.28:1,
	 *  both well clear of AA. */
	inline constexpr float DestructiveRestWashAlpha = 0.10f;

	/** How much brighter the label gets at full hover. */
	inline constexpr float LabelLift			= 0.135f;

	/** The entrance never starts from zero. A row whose accent bar and wash
	 *  begin at 0 looks broken for the first frames; a row that begins at 35% and
	 *  climbs looks like a lamp warming up. It is also what keeps a row at a
	 *  default-constructed FGNMenuButtonAnim - Entrance = 0, which is what
	 *  UGNMenuRowWidget owns before its first tick - visible at all.
	 *
	 *  ⛔ AND IT IS NOT APPLIED TO THE LABEL OR THE VALUE. An entrance that fades
	 *  text in is an invisible-menu soft-lock waiting for any tick that does not
	 *  arrive. Text opacity is pinned to 1.0 in Evaluate and cannot be reduced by
	 *  anything in this file. */
	inline constexpr float EntranceFloor = 0.35f;
}

// ⛔ A PLAIN enum class, NOT UENUM(). Deliberately, and the reason is Phase A.
//
// UENUM() makes this header a UHT header, and UHT then REQUIRES
// `#include "GNMenuButtonAnim.generated.h"` as the last include - a file this
// lane cannot generate or verify without running UBT. Getting that wrong fails
// the module build, and the module build is the single serialized resource the
// whole Phase B queue is serialised behind. So the reflection surface is removed
// instead: nothing here is referenced from a Widget Blueprint (the project has
// zero), the enums only ever appear in C++ signatures, and a plain enum class is
// byte-for-byte the same thing to every caller in this module.
//
// ⛔ IF YOU ARE TEMPTED TO ADD UENUM BACK: add the `.generated.h` include in the
// SAME commit, and add the include to GNMenuButtonAnim.cpp's include list, and
// build it before you rely on it. Half of that change is worse than none of it.
//
// Which row this is, for colour. The menu lane reserves the SPACING for a
// destructive row and left the colour here, so this is the enum that answers it.
// Deliberately not EGNMenuRowBand: that one is a layout concern in a file this
// lane does not own, and a cross-file dependency on it would make a colour
// decision depend on a layout edit.
enum class EGNMenuButtonBand : uint8
{
	/** Play, Open Settings, every settings row. */
	Primary,
	/** Quit, Abandon Night. Anything that ends something. */
	Destructive
};

/** The interaction state, resolved once, in one place.
 *
 *  This exists because "what does hovered-AND-refused mean" has exactly one
 *  answer and it used to be spread across a dozen branches of Evaluate. As an
 *  enum it is a thing a test can ask, and asking is how the priority order got
 *  pinned down instead of arrived at by accident.
 *
 *  ⛔ ALSO A PLAIN enum class, for the reason above. */
enum class EGNMenuRowVisualState : uint8
{
	Rest,
	Hover,
	Press,
	/** Keyboard or gamepad focus. A DIFFERENT colour from hover on purpose: a
	 *  player driving with a pad must be able to tell "the cursor is over this"
	 *  from "this is the one I am about to press". */
	Focus,
	/** The row cannot be taken. Wins over every other state, because a refused
	 *  row that still looks live is worse than a refused row that looks dead. */
	Refused
};

/** sRGB bytes to a linear FLinearColor, with an explicit render alpha.
 *
 *  The one conversion this file allows: FLinearColor IS linear light, so a
 *  byte/255 literal is gamma-encoded twice. WCAG's relative luminance wants
 *  linear, which is why ContrastRatio can consume the result directly. */
inline FLinearColor SpecSRGB(uint8 R, uint8 G, uint8 B, float A = 1.0f)
{
	FLinearColor C = FLinearColor::FromSRGBColor(FColor(R, G, B, 255));
	C.A = A;
	return C;
}

/** Every colour the row draws, in LINEAR light. Not sRGB, not a hex literal:
 *  FLinearColor IS linear-light, which is also exactly what WCAG's relative
 *  luminance wants, so ContrastRatio below needs no conversion and cannot get
 *  the conversion wrong. */
struct FGNMenuButtonPalette
{
	/** The slab at rest. Cold near-black, not black: pure black on a near-black
	 *  backdrop has no edge, and a row the player cannot see the extent of is a
	 *  row they will not click.
	 *  ⛔ THESE FOUR ARE PAINTED BY SLATE, NOT BY THIS ANIMATION. They are the
	 *  static FButtonStyle brushes built at GNMenuWidget.cpp:276-293, so they
	 *  are the compositing base for every contrast number below - but no
	 *  channel in here animates them. */
	FLinearColor Slab			= FLinearColor(0.048f, 0.052f, 0.062f, 1.0f);
	FLinearColor SlabHovered	= FLinearColor(0.105f, 0.116f, 0.140f, 1.0f);
	FLinearColor SlabPressed	= FLinearColor(0.024f, 0.026f, 0.032f, 1.0f);
	/** A refused row still has to be READABLE - the whole reason
	 *  EGNSettingBlocker is a value and the UI supplies the sentence is that a
	 *  greyed row explains itself. So "off" is dim, never invisible. */
	FLinearColor SlabDisabled	= FLinearColor(0.030f, 0.030f, 0.034f, 1.0f);

	/** The 3px bar down the left of the row. The one saturated thing on a
	 *  desaturated screen, and it is THREE PIXELS WIDE, which is the entire
	 *  reason a red is affordable here.
	 *
	 *  Brightened from (0.640, 0.145, 0.120): that value's own luminance reaches
	 *  only 2.93:1 against Slab even at full opacity, so the bar could not read as
	 *  a boundary at any alpha. (0.720, 0.185, 0.145) reaches 3.39:1 at full
	 *  opacity, so 3:1 IS reachable for this mark - it is the resting alpha of
	 *  0.32 that lands it at 1.77:1, and that number is reported above rather
	 *  than dressed up. */
	FLinearColor Accent			= FLinearColor(0.720f, 0.185f, 0.145f, 1.0f);
	/** Keyboard / gamepad focus, deliberately a different HUE and not just a
	 *  different intensity: a player who cannot separate two intensities still
	 *  has to be able to tell focus from hover. */
	FLinearColor AccentFocus		= FLinearColor(0.780f, 0.320f, 0.150f, 1.0f);
	/** A destructive row's bar. Deeper and LESS orange than Accent, not hotter:
	 *  a brighter red on a menu that already has a red would read as an
	 *  advertisement, and the row has to read as "this one ends something"
	 *  rather than "this one is the important one". */
	FLinearColor AccentDestructive = FLinearColor(0.780f, 0.075f, 0.075f, 1.0f);

	/** The hover wash. ⛔ THIS USED TO BE `Accent`, AND THAT IS THE BRICK-RED.
	 *  A wash is a full-row overlay painted UNDER the text (the wash border is
	 *  added first to the overlay precisely so it is behind the label -
	 *  GNMenuWidget.cpp:1715-1716), so its hue is seen across the entire width of
	 *  the row, not as a 3px mark. It is now a near-neutral veil: the row lifts
	 *  because Slate's own SlabHovered brush lifts it, and the wash's job is to
	 *  soften that lift and to carry the destructive tint and the refusal flash.
	 *  All the colour on this row is on the bar. */
	FLinearColor WashBase		= FLinearColor(0.105f, 0.062f, 0.068f, 1.0f);
	/** A destructive row's wash: the same veil with the red let back in, at a
	 *  luminance low enough that a hovered destructive row still measures
	 *  5.51:1 composited. */
	FLinearColor WashDestructive = FLinearColor(0.340f, 0.055f, 0.045f, 1.0f);

	FLinearColor Label			= FLinearColor(0.860f, 0.845f, 0.815f, 1.0f);
	/** Blocked-row text. A refused row still has to be READABLE: the whole
	 *  reason EGNSettingBlocker is a value and the UI supplies the sentence is
	 *  that a greyed row explains itself. */
	FLinearColor LabelDisabled	= FLinearColor(0.420f, 0.420f, 0.450f, 1.0f);
	/** The value column. Cool against the warm label, so a value reads as data
	 *  and a label reads as a name. A DESTRUCTIVE ROW KEEPS THIS AND Label
	 *  UNCHANGED: the row is already unmistakable from the bar and the wash, and
	 *  tinting its text as well would be three signals for one fact. */
	FLinearColor Value			= FLinearColor(0.620f, 0.780f, 0.920f, 1.0f);
	FLinearColor ValueDisabled	= FLinearColor(0.400f, 0.460f, 0.520f, 1.0f);

	/** The page title and the hairline under it. */
	FLinearColor Title			= FLinearColor(0.870f, 0.880f, 0.910f, 1.0f);
	FLinearColor TitleRule		= FLinearColor(0.640f, 0.145f, 0.120f, 0.55f);

	/** The eyebrow / date line. A TEXT colour, so it has to clear AA 4.5:1 at
	 *  the alpha it is drawn with. It used TitleRule, which at 0.55 measured
	 *  2.855:1 — and even at full alpha TitleRule is 4.373:1, below the floor,
	 *  so opacity was not the only problem. This is bone #C8C2B4 at 0.55:
	 *  composited over the live backdrop it measures 5.22:1, dimmer than the
	 *  title (13.63:1) so it still reads as supporting copy. */
	FLinearColor Eyebrow		= SpecSRGB(0xC8, 0xC2, 0xB4, 0.55f);
};

/** The animated scalars. All 0..1, all of them read by Evaluate, none of
 *  them a colour - the colours are derived, so a state change can never leave a
 *  brush and a label disagreeing about what "hovered" means. */
struct FGNMenuButtonAnim
{
	/** The three interaction channels, each an analytic critically damped
	 *  spring. The value is Hover; the VELOCITY is what makes it a spring. */
	float Hover = 0.0f;
	float HoverVelocity = 0.0f;
	float Press = 0.0f;
	float PressVelocity = 0.0f;
	float Focus = 0.0f;
	float FocusVelocity = 0.0f;

	/** The staggered entrance, 0..1. Deferred by EntranceCountdown so rows arrive
	 *  in sequence instead of all at once. */
	float Entrance = 0.0f;
	float EntranceVelocity = 0.0f;
	/** Seconds after the row's own clock starts before its entrance begins. */
	float EntranceDelay = 0.0f;
	/** ⛔ NOT THE SAME FIELD. EntranceDelay is what the caller AUTHORED and is
	 *  never changed; this is the remainder, consumed by Step. Two fields rather
	 *  than one because subtracting the delay from the step every frame is a bug
	 *  that only shows up as a row which never arrives, and a field that is both
	 *  an input and an output is that bug waiting to be reintroduced. */
	float EntranceCountdown = 0.0f;

	/** Seconds since the row was built. Advanced by the caller, never read from
	 *  a clock in here, so a test can step it by an exact amount. */
	float Time = 0.0f;
	/** Where this row sits in the page, as a 0..1 offset into the breath cycle
	 *  and into the stagger order. The menu supplies it (SetAnimPhase) so rows do
	 *  not move in lockstep - a menu where eight identical slabs breathe together
	 *  reads as a screensaver rather than as a menu. */
	float Phase = 0.0f;

	/** Seconds since this row last refused a press, or >= RefusalShakeDuration
	 *  when it is not shaking. Advanced only by Step, never read from a clock. */
	float RefusalAge = 1.0f;
	/** Latches the auto-armed refusal so a held press cannot restart the shake
	 *  every frame - a shake that restarts on every frame of a held button is a
	 *  vibration, not a refusal. */
	bool bRefusalArmed = false;

	/** The raw, un-smoothed inputs, kept for exactly one reason: a test that
	 *  drives a hover frame by hand needs to say "hover, not pressed, not
	 *  focused" without having to guess which flag was set last. */
	bool bHoverInput = false;
	bool bPressInput = false;
	bool bFocusInput = false;
	bool bEnabled = true;

	/** Quit, Abandon Night. See EGNMenuButtonBand. */
	EGNMenuButtonBand Band = EGNMenuButtonBand::Primary;

	/** Reduced motion: every channel snaps to its target instead of travelling,
	 *  the idle breath is off, and the refusal shake does not move. A colour
	 *  change is not motion, so the refused row still changes colour - only the
	 *  travel is removed.
	 *
	 *  ⛔ IT IS AN EXPLICIT FLAG AND NOTHING MORE, ON PURPOSE. Wiring it to the
	 *  engine's own accessibility setting needs an API this lane cannot verify
	 *  without the editor, and inventing a cvar name is worse than leaving a
	 *  default that is obviously false. Reported as a Phase B wiring item. */
	bool bReducedMotion = false;

	/** What the row actually paints this frame. Six colours plus three scalars,
	 *  derived from the channels, so the bar, the wash and the two labels can
	 *  never disagree - which is the failure a "set the brush here and the label
	 *  there" design walks into the first time a state gets a fourth case. */
	struct FAppearance
	{
		FLinearColor Slab;
		FLinearColor Accent;
		FLinearColor Wash;
		FLinearColor Label;
		FLinearColor Value;
		/** The staggered entrance, exposed so a caller can additionally drive a
		 *  render transform from it. Nothing in this lane applies one, and text
		 *  opacity is deliberately NOT derived from it - see EntranceFloor. */
		float Entrance = 1.0f;
		/** The refusal shake, in pixels, on the row's horizontal centre line.
		 *  Zero in reduced motion. Exposed rather than applied for the same
		 *  reason: only the row widget can set a render transform, and it does
		 *  not yet. The refusal is ALSO carried by colour - see Evaluate - so a
		 *  player sees it whether or not anybody reads this field. */
		float ShakeOffsetPx = 0.0f;
	};
};

/**
 * The curve and the palette arithmetic. All pure; all usable from a test.
 *
 * Drawn as a namespace of free functions rather than static class members so the
 * same function can be handed to a lambda in NativeTick and called directly from
 * an assertion without a fixture object in between.
 */
namespace GNMenuButtonAnim
{
	/** The frame-rate independent exponential kernel, RETAINED.
	 *
	 *  Not used by any channel in this file any more - the springs replaced it.
	 *  It stays exported because UGNMenuWidget::AdvanceReveal and
	 *  UGNMenuWidget::NativeTick call it at their own RevealInRate for the
	 *  PAGE-level fade (GNMenuWidget.cpp:3623, :3638), and that page fade is a
	 *  different motion from a row's entrance. Removing the function would mean
	 *  editing a file this lane does not own, and duplicating the kernel in
	 *  there is exactly the second-source drift the function exists to prevent.
	 *
	 *  1 - exp(-dt * Rate) rather than a fixed 0.2: the fixed form is a function
	 *  of FRAME COUNT, so the same hover takes 60 ms at 240 fps and 200 ms at 30
	 *  fps. This form is a function of TIME, which is what "subtle" means. */
	GRANDPANIGHT_API float SmoothAlpha(float Dt, float Rate);

	/** ONE step of a critically damped spring, in closed form.
	 *
	 *  For zeta = 1, unit mass, with y = Value - Target:
	 *      y(t)  = (y0 + (v0 + w*y0) * t) * exp(-w*t)
	 *      y'(t) = (v0 - w*(v0 + w*y0) * t) * exp(-w*t)
	 *
	 *  which is EXACT, not an integration. That is the whole reason it is written
	 *  out rather than accumulated: n steps of dt/n and one step of dt agree to
	 *  float precision, in value AND in velocity, so a test that subdivides and
	 *  a render that does not are looking at the same row.
	 *
	 *  Returns the new Value and writes Value and Velocity in place. A step that
	 *  is not positive returns the value untouched rather than dividing by it. */
	GRANDPANIGHT_API float SpringStep(float& InOutValue, float& InOutVelocity,
		float Target, float Omega, float Dt);

	/** One step of the whole animation. Pure: same (Anim, inputs) in, same Anim
	 *  out, regardless of how many times it is called or from where.
	 *
	 *  A bEnabled = false row forces every interaction channel's target to zero,
	 *  so a refused row falls to rest on its own rather than having "disabled"
	 *  painted over a live hover. Evaluate applies the disabled palette over the
	 *  top as well; both, deliberately - one is the motion and one is the look,
	 *  and either alone leaves a state that only half happened. */
	GRANDPANIGHT_API void Step(FGNMenuButtonAnim& Anim, float Dt);

	/** The idle breath at a given time and phase, in 0..1.
	 *
	 *  THREE partials at golden-ratio detune, not one sine. The reason is
	 *  repetition: a single sine of period 3.6 s completes 33 cycles in two
	 *  minutes, so a player who looks away for ten seconds comes back to the
	 *  identical frame. 1 : 1/phi : 1/phi^2 has no common period, because phi is
	 *  irrational, so the composite is aperiodic for any interval a person will
	 *  sit through - while still being exactly evaluable from (Time, Phase) with
	 *  no state, which is what keeps it a pure function and keeps this testable.
	 *  Its envelope also varies: some stretches the row drifts one way for
	 *  seconds, some it wobbles. A single sine has a constant envelope and that
	 *  is most of what makes one read as a screensaver.
	 *
	 *  The weights sum to 1, so the argument of the outer 0.5 stays in -1..1 and
	 *  the result is in 0..1 with no second clamp - the property the existing
	 *  bounds assertion in NightWithGrandpa.Menu.Widget.RowAppearanceFollowsIts-
	 *  State relies on, and it still holds. */
	GRANDPANIGHT_API float ShimmerValue(float Time, float Phase);

	/** How much of the idle breath this row is currently allowed. 1 at rest, 0
	 *  the moment the player touches it.
	 *
	 *  THIS IS THE LARGEST SINGLE IMPROVEMENT OVER THE SINE, and it is not a
	 *  waveform argument. A sine has no state, so it cannot know the player is
	 *  there, so it keeps breathing under a held hover - and two motions on one
	 *  55px element read as noise. The breath yields to hover, to press, to focus,
	 *  to a running refusal, and to the entrance. */
	GRANDPANIGHT_API float BreathGain(const FGNMenuButtonAnim& Anim);

	/** The 0..1 envelope of a running refusal. 1 at the instant of refusal, 0
	 *  once it is over. Zero whenever there is no refusal in progress. */
	GRANDPANIGHT_API float RefusalAmount(const FGNMenuButtonAnim& Anim);

	/** The refusal shake in pixels, as a function of AGE ALONE. Age outside
	 *  [0, RefusalShakeDuration) and a non-positive amplitude both give 0, and a
	 *  zero amplitude gives 0 for every age - which is how reduced motion is
	 *  implemented rather than by a branch in here. */
	GRANDPANIGHT_API float RefusalShakePx(float Age, float AmplitudePx);

	/** Arm the refusal shake by hand.
	 *
	 *  Step also arms it automatically from an observed press on a row whose
	 *  bEnabled is false; the row widget keeps blocked rows Slate-enabled so
	 *  that press can arrive (see UGNMenuRowWidget::ApplyState). This entry
	 *  point covers the paths with no Slate press to observe - the keyboard
	 *  handler (UGNMenuRowWidget::HandleClicked calls it for a blocked row) and
	 *  a model refusal with no press at all - and tests. */
	GRANDPANIGHT_API void TriggerRefusal(FGNMenuButtonAnim& Anim);

	/** The entrance delay for the row at `Index` on a page of `Count` rows.
	 *
	 *  IN INDEX ORDER and evenly spread over a capped window - not the golden
	 *  ratio, which is where the golden ratio is NOT the answer. The idle breath
	 *  needs a de-synchronising stride because eight identical slabs breathing
	 *  together reads as one object; an ENTRANCE wants the opposite, because a
	 *  page that assembles top-to-bottom is what a reader expects and a
	 *  scrambled arrival order reads as random. Spreading by a count alone would
	 *  make the window depend on how many rows a page happens to have, which is
	 *  why MaxEntranceWindow caps it.
	 *
	 *  ⛔ NO PRODUCTION CALLER. The live page-level stagger is
	 *  UGNMenuWidget::RevealRowStagger; this function and the
	 *  EntranceDelay/EntranceCountdown consumption in Step are exercised only by
	 *  tests today. It is reported rather than deleted because the deletion
	 *  lands in the test lane. */
	GRANDPANIGHT_API float EntranceDelayFor(int32 Index, int32 Count);

	/** The one place "what state is this row in" is decided.
	 *
	 *  ⛔ THIS IS NOT WHAT Evaluate PAINTS FROM, AND ROUTING IT THROUGH HERE IS A
	 *  REGRESSION. ResolveState is the discrete answer - "what is true" - and it
	 *  is for logic and for tests. Evaluate paints from the CONTINUOUS channels,
	 *  which is what makes the springs mean anything. They are two questions with
	 *  two answers: a row 40 ms into a hover is TRUE Hover and is PAINTING
	 *  something between rest and hover, and only the second number belongs on
	 *  the screen. */
	GRANDPANIGHT_API EGNMenuRowVisualState ResolveState(const FGNMenuButtonAnim& Anim);

	/** The appearance, painted from the continuous channels. */
	GRANDPANIGHT_API FGNMenuButtonAnim::FAppearance Evaluate(
		const FGNMenuButtonPalette& Palette, const FGNMenuButtonAnim& Anim);

	/** The appearance of a state that has SETTLED, with no travel, no idle
	 *  breath and no entrance in progress.
	 *
	 *  A test should be able to ask what "hovered" looks like and get an answer
	 *  about a colour rather than about an integration. Reaching a settled state
	 *  by stepping springs and reading the result makes a failure report
	 *  "0.99812 is not 1.0", which is a nuisance, not a diagnosis. */
	GRANDPANIGHT_API FGNMenuButtonAnim::FAppearance EvaluateSettled(
		const FGNMenuButtonPalette& Palette, EGNMenuRowVisualState State,
		EGNMenuButtonBand Band);

	/** WCAG 2.x relative luminance contrast ratio between two LINEAR colours.
	 *
	 *  Both arguments are linear-light (they are FLinearColor), and WCAG's
	 *  formula is defined on linear-light sRGB, so there is no conversion here
	 *  and no way to get one wrong. Returns 1.0 for identical colours.
	 *
	 *  ⛔ ALPHA IS IGNORED, AND THAT IS A TRAP THIS FUNCTION CANNOT CLOSE. It
	 *  answers "how do these two RGB values read against each other", not "how
	 *  does this row read". A hovered row's real background is its Slate slab
	 *  COMPOSITED WITH the wash, and a caller that measures the wash and the slab
	 *  separately will report a ratio the screen never shows - which was the
	 *  cross-lane contrast test's defect, recorded and fixed at
	 *  GNMenuWidgetTests.cpp:1281-1290: it used to compare Look.Label against
	 *  Look.Slab and never mix the wash in, so its hovered 7.05:1 was a number
	 *  about an unpainted field. It now asks the product for the on-screen pair
	 *  through LabelContrastOnScreen / ValueContrastOnScreen
	 *  (GNMenuWidgetTests.cpp:1287-1290); ComposeOver below is the compositing
	 *  step they use. The measurement to quote is the composited one. */
	GRANDPANIGHT_API float ContrastRatio(const FLinearColor& A, const FLinearColor& B);

	/** `Over` composited onto `Base` at `Alpha`, the way a UBorder's
	 *  SetBrushColor lands on the slab beneath it: straight source-over in
	 *  linear light, which is what Slate does and what
	 *  FLinearColor::LerpUsingHSV-style shortcuts get wrong. */
	GRANDPANIGHT_API FLinearColor ComposeOver(const FLinearColor& Base,
		const FLinearColor& Over, float Alpha);

	/** The label contrast a row ACTUALLY presents, with every layer that is
	 *  painted under the text already mixed in.
	 *
	 *  This is the number a UI decision should be made on, and it is a function
	 *  rather than a constant because the wash alpha is animated - so the honest
	 *  question "how readable is a hovered row" has a different answer at 40 ms
	 *  into the hover than at 600 ms, and only one of those is a state a player
	 *  reads. */
	GRANDPANIGHT_API float LabelContrastOnScreen(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim);

	/** The value column's composited contrast. Same reasons. */
	GRANDPANIGHT_API float ValueContrastOnScreen(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim);
}
