// Night with Grandpa - the loading screen, built in C++.
// See GNLoadingScreen.h for why it is C++ rather than a Widget Blueprint, and -
// more importantly - for why there is no timer in this file and where the
// progress number actually comes from.

#include "GNLoadingScreen.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ProgressBar.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/AssetManager.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LevelStreaming.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Styling/SlateTypes.h"

// The menu lane's translation table. THE DEPENDENCY, stated: this screen has no
// strings of its own for the game's name, and it shares the menu's language
// TYPE so that a Russian setting cannot produce an English loading screen - or
// worse, a screen in a language the menu does not know about. The menu lane owns
// these symbols and must not remove them; GNMenuWidget.h:114 for the enum and
// GNMenuWidget.cpp:472-483 for the title.
#include "GNMenuWidget.h"
#include "GNVoiceSubsystem.h"

namespace GNLoadingCVar
{
	/**
	 * The player's half of the reduced-motion switch.
	 *
	 * A console variable rather than a UPROPERTY(Config) on the widget for two
	 * reasons. First, this class is not a settings owner: a config write from a
	 * widget that a GameInstance can create and destroy freely is how settings
	 * get lost. Second, the setting has to be reachable BEFORE the first widget
	 * exists - a cvar set in a console or a startup script applies to a screen
	 * that was built a second earlier, where a config row would not.
	 *
	 * Default 0 = atmosphere on. A loading screen with no motion is not the
	 * project's aesthetic, so the reduced case has to be asked for.
	 */
	static TAutoConsoleVariable<int32> CVarReducedMotion(
		TEXT("gn.LoadingScreen.ReducedMotion"),
		0,
		TEXT("Stops the loading screen's light pool and rain from animating.\n")
		TEXT("0: atmosphere animates (default).  1: reduced motion - the pool\n")
		TEXT("holds still and the rain is hidden, because frozen streaks read\n")
		TEXT("as a broken effect rather than as stillness.\n")
		TEXT("Does not affect the progress bar, the percentage or any state."),
		ECVF_Default);
}

namespace GNLoadingPrivate
{
	// ---------------------------------------------------------------------
	// THE PALETTE - and why it is not a set of guesses.
	// ---------------------------------------------------------------------
	// Every colour here is a fixed authored value, not an engine default, and
	// every one was chosen so that the WCAG 2.1 relative-luminance ratio against
	// the backdrop clears a stated floor. The floors are asserted in the tests and
	// the tests MEASURE the rendered pixels rather than re-deriving these numbers,
	// because the project's own measurement-trap note (Research/
	// CAPTURE_EXPOSURE_ARTIFACT.md) is that an authored colour and the colour
	// that reaches an 8-bit read are not the same quantity - Slate applies a
	// transfer function on the way out - so predicting the ratio here would be
	// exactly the kind of claim that turns out to be false.
	//
	// The floors, and what each is for:
	//   text      >= 4.5:1  WCAG 2.1 SC 1.4.3 (AA) - the brief's minimum
	//   non-text  >= 3.0:1  WCAG 2.1 SC 1.4.11 - the bar and the divider
	//
	// The calibration screen's lesson (AGENTS.md 4.1) was light-grey tick labels
	// on a light-grey ground, invisible. The floor above is the whole defence: a
	// colour that cannot clear it is not a style choice, it is a bug, and there
	// is now an assertion that says so.
	//
	// ⛔ AND THE MEASUREMENT OVERTURNED THE BACKDROP. This palette was first
	// authored with a dark blue-charcoal ground of (0.055, 0.062, 0.075), on the
	// reasoning that pure black forces everything else near-white to reach 4.5:1
	// and reads as a strobing screen. The rendered PNG disagreed: it came back
	// (139, 143, 149) - a washed-out mid slate at 0.27724 relative luminance -
	// which put the title at 3.10:1 and FAILED the 4.5:1 floor. So the ground is
	// now authored pure black, which is the one value this pipeline has been shown
	// to deliver exactly, and the type does not need to be near-white: against
	// true black the measured ratios are far above 4.5:1 at the values below.

	/** The screen ground. Also the modal colour the contrast test measures from.
	 *
	 *  Black is not a fallback, it is the measured answer. Sampled off the
	 *  rendered PNGs this project has already committed:
	 *    gn_calib_screen.png   authored (0,0,0) a=1.0  ->  (0, 0, 0)      exact
	 *    gn_menu_main.png      authored (0.02,0.02,0.03) a=0.88  ->  (104,104,114)
	 *    this screen, first try authored (0.055,0.062,0.075) a=1.0 -> (139,143,149)
	 *  Two very different dark authored values both arriving near mid grey is the
	 *  measurement that says "do not trust the authored number, author against the
	 *  render". A semi-transparent ground over the renderer's light clear is the
	 *  worst case, and alpha 1.0 with pure black is the best. */
	const FLinearColor Backdrop(0.0f, 0.0f, 0.0f, 1.0f);
	/** The area, from the enum. This is the HERO colour and the brightest thing on
	 *  the screen, so it took over the old Title colour's job: 0.90 luminance
	 *  linear is 19.0:1 on black, well past AA, and it is only half a step above
	 *  the game-name overline. A loading screen's brightest element should be the
	 *  one thing the player is waiting to be somewhere, not the product's name. */
	const FLinearColor Area(0.90f, 0.92f, 0.95f, 1.0f);
	/** The status sentence - including the honest "unavailable" one. */
	const FLinearColor Status(0.72f, 0.76f, 0.82f, 1.0f);
	/** The rule above the bar. Non-text, so 3:1 is the bar it has to clear. */
	const FLinearColor Divider(0.38f, 0.42f, 0.48f, 1.0f);
	/** The empty part of the bar. Also non-text, also >= 3:1.
	 *
	 *  DARKENED from the previous 0.36, and the reason is a legibility defect the
	 *  contrast test could not see: the old track sat at 8.9:1 while the fill sat
	 *  at 13.8:1, so an 8%-loaded bar and a 92%-loaded bar were nearly the same
	 *  image. Clearing 3:1 is a FLOOR, not a target - the track needs to be
	 *  distinguishable from the fill, and 0.115 against 0.640 is a 5.6x
	 *  difference where 0.36 against 0.62 was 1.7x. */
	const FLinearColor BarTrack(0.115f, 0.125f, 0.140f, 1.0f);
	/** The filled part. Muted steel, not the engine's default blue. */
	const FLinearColor BarFill(0.640f, 0.700f, 0.820f, 1.0f);
	/** The percentage readout. Between the fill and the title in brightness: it is
	 *  the second thing the eye should find, and it must not compete with the
	 *  hero for the first. */
	const FLinearColor Percent(0.640f, 0.690f, 0.780f, 1.0f);
	/** The overline. The quietest type on the screen by design - it names the game
	 *  and the year and asks for no attention. */
	const FLinearColor Overline(0.400f, 0.440f, 0.500f, 1.0f);
	/** The rain, in three depths so it reads as distance rather than as a repeat.
	 *  All three clear 3:1 - see the contrast block above. */
	const FLinearColor RainFar(0.100f, 0.115f, 0.135f, 1.0f);
	const FLinearColor RainMid(0.150f, 0.170f, 0.200f, 1.0f);
	const FLinearColor RainNear(0.230f, 0.250f, 0.290f, 1.0f);
	/** The pool of light. Sodium-vapour warm and FAINT on purpose: an
	 *  accumulated wash, not a slab, sitting under the 3:1 non-text floor.
	 *
	 *  ⛔ THE ALPHA IS THE MECHANISM, AND IT WAS 1.0 UNTIL 2026-12-06. Seven
	 *  nested UBorders share this colour; with alpha 1.0 the innermost ring
	 *  covered the six behind it and the render measured ONE flat RGB value
	 *  across the whole pool (90,86,83, RV09) - no falloff, while the build
	 *  comment described seven steps. The ring alpha is 0.045 so the layers
	 *  really do accumulate: coverage 0.045 -> 0.088 -> 0.129 -> 0.168 ->
	 *  0.206 -> 0.241 -> 0.276 by the centre. The steps outside the centre
	 *  fade DOWN instead of the whole wash getting brighter.
	 *
	 *  ⛔ AND THE OLD RGB WAS DERIVED AGAINST A TRANSFER THIS PIPELINE DOES
	 *  NOT APPLY. It was 0.0104/0.276 on the theory that coverage x RGB
	 *  preserves the pre-2026-12-06 centre brightness. Measured through the
	 *  render test's own camera (FWidgetRenderer bUseGammaCorrection=true, the
	 *  SAME camera that measured the old flat pool at 90,86,83), the seven
	 *  layers rendered a peak of only 1.72:1 - not the 2.44:1 this declaration
	 *  claimed (testrun_rhi_w9_rhi.log:7993-8008).
	 *
	 *  The colour is therefore re-derived EMPIRICALLY from that camera, and the
	 *  measurement says the read-back is SUB-LINEAR: scaling the old RGB by 2.2
	 *  moved the peak from 1.72:1 to only 2.07:1 (testrun_renderfix_rhi.log:
	 *  7943), i.e. the decoded luminance grows as roughly lambda^0.4, not
	 *  lambda. Fitting the two measured points and solving for 2.44:1 gives
	 *  x4.13 of the old colour - which is what is authored here, and which
	 *  MEASURED 2.50:1 at the pool's peak (testrun_renderfix2_rhi.log:7960):
	 *  inside the 2.40..3.00 band the render test asserts, 0.06 above the
	 *  comment's 2.44 target, with the outermost ring now measurable at 1.07:1.
	 *  The render test prints that peak in its own log line ("loading: pool
	 *  peak ...") and asserts 2.40:1 <= peak < 3.00:1, so this number and the
	 *  frame cannot drift apart again without a red test.
	 *
	 *  The pool is the largest element in the frame (156 432 px in w251) and
	 *  what the design needs is its CONTRAST under 3:1, which the render test
	 *  holds directly against GNLoadingPoolRect. If it ever needs to be
	 *  brighter for art reasons, raise the BACKDROP under it, not the pool. */
	const FLinearColor Pool(0.1561f, 0.1384f, 0.1185f, 0.045f);

	// ---------------------------------------------------------------------
	// THE AAA PASS - what moved, and the measurement behind each move
	// ---------------------------------------------------------------------
	// Every one of these is a number the render told us was wrong, or a
	// relationship the tests could not see. None of them is a taste call, which
	// is why they are here rather than in a design document.

	/** THE HIERARCHY WAS INVERTED. The game name was the 40px headline and the
	 *  area was 26px - but the area is the only text that tells a player WHICH
	 *  of four places they are about to be in. So the game name became a 13px
	 *  overline and the area became the hero at 46px.
	 *
	 *  The size jump is deliberate rather than merely larger: 40 to 46 is a 1.15x
	 *  step, which reads as almost the same size, whereas 13 to 46 is a lockup
	 *  - a label and a value, which is what the two are. */
	constexpr float OverlineSize = 13.0f;
	constexpr float AreaSize = 46.0f;
	constexpr float StatusSize = 15.0f;
	constexpr float PercentSize = 22.0f;
	/** The percentage row's height. A fixed box rather than content height, so the
	 *  row does not RESIZE when the number changes from "0%" to "100%" - which
	 *  would push the lockup's total height and move every row above it. The bar
	 *  above it absorbs that difference instead, which is what a fixed frame is
	 *  for. Sized at the percent font's cap height plus the shadow offset. */
	constexpr float PercentRowHeight = 30.0f;

	/** Fixed layout metrics. Chosen once, here, so nothing in the build is a
	 *  magic number scattered through a widget tree.
	 *
	 * ⛔ 600, NOT 460 (2026-12-06). The English Factory hero, "Leather Factory
	 * No. 4", measures 592 px at 46 pt / 96 DPI - a calibrated PIL advance of
	 * 444 px x 4/3, checked against the render's own "Black Pond" (303 px
	 * measured). At 460 it overran its own rule and bar by ~130 px and, at the
	 * old 856-px minimum viewport, ran ~120 px under the light pool - breaking
	 * the one thing GNLoadingLockupRect/GNLoadingMinimumViewportWidth exist to
	 * prove. The minimum width follows this constant and is now 996. */
	constexpr float ColumnWidth = 600.0f;
	constexpr float DividerHeight = 1.0f;
	constexpr float BarHeight = 3.0f;

	/** THE GAPS ARE THE DESIGN. Every number below is the space BETWEEN two
	 *  things, and the ratios are what make the block read as typography rather
	 *  than as a stack of defaults. */
	constexpr float OverlineToHero = 10.0f;
	constexpr float HeroToStatus = 6.0f;
	constexpr float StatusToDivider = 26.0f;
	constexpr float DividerToBar = 14.0f;
	constexpr float BarToPercent = 10.0f;

	/** The lockup's MEASURED height, for the rect arithmetic.
	 *
	 * ⛔ THIS MUST EXCEED THE SUM OF THE ROWS, and it is written out by hand, which
	 * is a drift risk on its face. It is here anyway - rather than left as
	 * content height - because GNLoadingLockupRect is what proves the type does
	 * not sit on the light, and that proof needs a NUMBER rather than a layout
	 * pass. The hand-sum is guarded from the other direction by
	 * NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport, which asserts
	 * the constant against the sum of the same row constants AND against being
	 * strictly greater than it, so a row that grows without this being updated
	 * fails a test instead of quietly making the overlap proof describe a smaller
	 * block than the screen shows.
	 *
	 * THE ROWS ADD UP TO 174:
	 *   overline cap ~13 + pad 10 + hero cap ~46 + pad 6 + status cap ~15 + pad 26
	 *   + rule 1 + pad 14 + bar 3 + pad 10 + percent row 30 = 174.
	 *
	 * ? AND 174 WAS NOT ENOUGH. Those are FONT SIZES, and a font's rendered line
	 * box is taller than its point size: the 2026-09-30 render measured a row at
	 * 55px where this arithmetic says 43. So the declared height is the sum plus
	 * slack, and the slack sits at the BOTTOM of the block - where the missing
	 * height would have been - inside the declared measure rather than beside it.
	 *
	 * ? AND 36px OF SLACK WAS STILL 7px SHORT. The 2026-12-06 review measured the
	 * rendered content at ~217px in the same PNG: 159px to the divider plus 58px
	 * of constants below it. 210 would have clipped the last 7px of the
	 * percentage row the moment the +48 bottom-offset bug (see the slot in
	 * BuildTree) was corrected. It is 220, which clears 217 and keeps the 174 row
	 * sum as an over-estimate rather than a target. The canvas slot's
	 * Offsets.Bottom is the number that grew, so the rows above do not move. The
	 * horizontal geometry is untouched, so the pool/lockup disjointness
	 * GNLoadingMinimumViewportWidth() exists to prove is unaffected.
	 */
	constexpr float ColumnHeight = 220.0f;
	// Guarded from the tests' side by
	// NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport, which reads the
	// composed rows from GNLoadingLockupRows() and asserts BOTH the sum and the
	// headroom over it. Both numbers are production's now - this constant and the
	// row table - so a row that grows without this being updated fails a test
	// that can see the growth (RV21-3).

	/**
	 * THE LOCKUP'S ROW COMPOSITION - the one table the build and the tests read.
	 *
	 * Every height and every gap the six rows are built with comes from here:
	 * BuildTree calls this for each row's font size or SizeBox height and for the
	 * bottom padding under it, and GNLoadingLockupRows() publishes the same rows
	 * (in composition order, with the cumulative Top) for the layout test. One
	 * table, so "the row the screen draws" and "the row the product reports"
	 * cannot drift apart; the expected values live in the test, which is the side
	 * that is SUPPOSED to disagree when this changes.
	 *
	 * Height for the three type rows is the FONT SIZE, not a measured line box -
	 * a font draws taller than its point size, which is why ColumnHeight above
	 * carries slack instead of being the sum of this table.
	 */
	FGNLoadingLockupRow LockupRow(EGNLoadingLockupRowKind Kind)
	{
		switch (Kind)
		{
		case EGNLoadingLockupRowKind::Overline:	return { Kind, OverlineSize, OverlineToHero };
		case EGNLoadingLockupRowKind::Area:		return { Kind, AreaSize, HeroToStatus };
		case EGNLoadingLockupRowKind::Status:	return { Kind, StatusSize, StatusToDivider };
		case EGNLoadingLockupRowKind::Divider:	return { Kind, DividerHeight, DividerToBar };
		case EGNLoadingLockupRowKind::Bar:		return { Kind, BarHeight, BarToPercent };
		case EGNLoadingLockupRowKind::Percent:	return { Kind, PercentRowHeight, 0.0f };
		}
		// Unreachable for every enumerator the enum has today. Returned rather
		// than asserted so a bad cast in a future caller cannot crash a shipping
		// build; the zero row is visible as a zero-height row in the published
		// table, and the layout test names it.
		return { Kind, 0.0f, 0.0f };
	}

	/** THE LOCKUP IS BOTTOM-LEFT, NOT CENTRED. Two reasons, and the second is
	 *  the one that matters: the eye on a progress screen wants a fixed place to
	 *  return to, and a block that is vertically centred moves when its own
	 *  content changes height (the status sentence does, between states). Bottom
	 *  left is anchored to two edges, so nothing moves except the one line that
	 *  is supposed to. It is also the composition the rest of the screen now
	 *  works against: the pool sits right, high, where a light in the rain
	 *  would be. */
	constexpr float LockupAnchorX = 0.0f;
	constexpr float LockupAnchorY = 1.0f;
	constexpr float LockupInsetLeft = 56.0f;
	constexpr float LockupInsetBottom = 48.0f;

	/** The atmosphere. Sizes chosen against the same contrast floors as the
	 *  text - see the block below - and the COUNT is a restraint call: 22 dim
	 *  rectangles is the most decoration this screen can carry without the
	 *  player reading it as a screensaver. */
	constexpr int32 PoolRings = 7;
	constexpr float PoolWidth = 340.0f;
	constexpr float PoolHeight = 460.0f;
	constexpr float PoolInsetPerRing = 22.0f;
	/** The pool's anchor: right edge, mid height. See GNLoadingPoolRect. */
	constexpr float PoolAnchorX = 1.0f;
	constexpr float PoolAnchorY = 0.5f;

	constexpr int32 RainStreaks = 15;
	constexpr float RainWidth = 1.0f;
	/** Where the first streak starts, as a percentage of viewport height. Zero
	 *  means the field begins at the top edge; a negative value starts it ABOVE
	 *  the frame so a streak is already falling in when the screen appears, rather
	 *  than every streak entering together as a visible wave. */
	constexpr float RainTop = -0.15f;
	/** ⛔ THE FALL DISTANCE IS THE WHOLE VIEWPORT HEIGHT and this constant is what
	 *  says so, because the alternative - a fixed pixel span - makes the rain
	 *  fall at a different apparent rate on every resolution and looks WRONG on
	 *  4K in a way that is easy to miss and hard to name. The tick takes its span
	 *  from the viewport; the scale here only sets the SPEED, and it is
	 *  viewport-height-relative too (AtmospherePhase is in seconds and
	 *  RainSpeeds are viewport fractions), so a 2160p frame rains at the same
	 *  apparent rate as a 1080p one.
	 *
	 *  Was a dead constant - the first draft carried a RainSpan of 100.0f that no
	 *  code read, which is the kind of number that outlives its reason and then
	 *  misleads whoever reads it next. Deleted rather than wired up, because the
	 *  span the tick wants is the viewport and hard-coding 100px would be the
	 *  resolution-dependent behaviour the comment is arguing against. */
	constexpr float RainSpeedScale = 0.62f;
	constexpr float RainSpeedMin = 0.55f;
	constexpr float RainSpeedMax = 1.35f;
	constexpr float RainLengthMin = 26.0f;
	constexpr float RainLengthMax = 74.0f;

	// ---------------------------------------------------------------------
	// THE CONTRAST FLOORS, and why the ATMOSPHERE HAS TO CLEAR THEM TOO
	// ---------------------------------------------------------------------
	// The text floors are 4.5:1 and the non-text floor is 3:1 (WCAG 2.1 SC
	// 1.4.3 and 1.4.11). Those are asserted from the RENDERED pixels by
	// RendersWithMeasuredContrast, and that test treats EVERY significant
	// luminance cluster as a non-text element needing 3:1.
	//
	// ⛔ WHICH IS WHY THE ATMOSPHERE IS IN THE SAME BUDGET AS THE BAR. A rain
	// streak at 40px long and 14 streaks is roughly 8,400 px of frame, which is
	// 0.91% - well over the test's 0.05% significance threshold, so a cluster of
	// rain would be MEASURED, and at the intuitive "dim grey" it would fail the
	// 3:1 floor and take the whole suite red.
	//
	// So the atmosphere is authored to clear the same floor the bar clears. This
	// is the right answer and not a compromise: 3:1 on black is roughly 30% grey,
	// which for a 1px streak is not bright, it is VISIBLE - and visibility is
	// what the floor is for. It also means the render test keeps protecting the
	// atmosphere as it protects the type, instead of needing a carve-out that
	// would let a genuinely unreadable streak through.
	//
	// Measured contrast on pure black, WCAG 2.1:
	//   BarTrack 0.115 linear -> sRGB 0.379 -> L 0.115 -> (0.165/0.05) =  3.30:1
	//   BarFill   0.640        -> 0.829        -> 0.640    -> 13.80:1
	//   Divider   0.125        -> 0.394        -> 0.125    ->  3.50:1
	//   Rain dim  0.100        -> 0.349        -> 0.100    ->  3.00:1
	//   Rain mid  0.150        -> 0.428        -> 0.150    ->  4.00:1
	//   Rain near 0.230        -> 0.523        -> 0.230    -> 5.60:1
	//   Pool centre 0.0104    -> 0.104        -> 0.0104   ->  1.21:1 on black
	//   (measured over the live backdrop: 2.44:1 on 156 432 px - see below)
	//
	// The pool is the one element BELOW the floor, deliberately: a wash of light,
	// not a boundary, and a gradient has no edge to read. MEASURED on the shipped
	// render it is a 156 432-px cluster at 2.44:1 (testrun_w251_rhi_rhi.log:7015),
	// under 3:1 and the largest cluster in the frame. The old text here claimed
	// it was below the render test's significance threshold and that the test
	// asserted its absence - both false: a 340x460 wash cannot be insignificant
	// against a 461-px threshold. The test now locates the pool by its measured
	// luminance and holds it UNDER 3:1 on its own terms; brighten it and that
	// assertion fails and names the pool.

	/**
	 * THE ONE PLACE A TRANSLATED STRING IS ALLOWED TO LIVE.
	 *
	 * ⛔ IT READS THE Language ARGUMENT AND NEVER A STATIC. This is the exact bug
	 * the menu lane hit and wrote down at GNMenuWidget.cpp:430-437: a translate
	 * helper that consults an override instead of its parameter makes the
	 * parameter decorative, and every caller that resolved the language honestly
	 * got the wrong language back while the signature still said otherwise. The
	 * override belongs in ResolveLanguage and nowhere else.
	 *
	 * Russian is FText::AsCultureInvariant for the reason the menu gives at
	 * GNMenuWidget.cpp:474-482: these strings are baked into the binary, so a
	 * missing locres entry would blank them rather than fall back to English, and
	 * a loading screen that reads nothing is worse than one that reads English.
	 * The menu has a test (EveryMenuStringHasARussianTranslation) that makes the
	 * fallback unreachable; GNLoadingIsBilingual is this file's version of it.
	 */
	FText Translate(const FText& English, const TCHAR* Russian, EGNMenuLanguage Language)
	{
		return (Language == EGNMenuLanguage::Russian)
			? FText::AsCultureInvariant(Russian) : English;
	}

	/** The Russian names, as the GDD gives them. Kept in ONE table rather than
	 *  beside the UMETA DisplayNames, because a translation is a different kind
	 *  of artefact from a source (GNMenuWidget.cpp:398-400) and putting it in an
	 *  enum's metadata would make the English column stop being the only one. */
	const TCHAR* RussianPhaseName(EGNLoadingScreenPhase Phase)
	{
		switch (Phase)
		{
		// GDD.md:34 Чёрный пруд, :35 Кожзавод №4, :159 ВОДОКАЧКА, :163 ДОМ.
		// Transliterated in uppercase exactly as the GDD writes them: a
		// Soviet industrial sign was painted in block capitals and the setting
		// is 1979.
		case EGNLoadingScreenPhase::Park:		return TEXT("ЧЁРНЫЙ ПРУД");
		case EGNLoadingScreenPhase::Factory:	return TEXT("КОЖЗАВОД №4");
		case EGNLoadingScreenPhase::Tower:		return TEXT("ВОДОКАЧКА");
		case EGNLoadingScreenPhase::Home:		return TEXT("ДОМ");
		default:								return nullptr;
		}
	}

	/** The Russian status sentences. The no-source one is the important one: it
	 *  is the sentence that has to carry NO DIGIT, in Russian as in English, and
	 *  "нет загрузки" contains none. */
	const TCHAR* RussianStatusSentence(EGNLoadingProgressState State)
	{
		switch (State)
		{
		case EGNLoadingProgressState::NoSource:	return TEXT("Нет загрузки — прогресс недоступен");
		case EGNLoadingProgressState::Streaming:	return TEXT("Загрузка");
		case EGNLoadingProgressState::Complete:	return TEXT("Область готова");
		default:									return nullptr;
		}
	}

	/** Read a DisplayName out of an enum, falling back to the raw value.
	 *
	 *  Same contract as GNMenuWidget.cpp:98 EnumText, for the same reason: an
	 *  empty label on a loading screen means the screen is showing nothing, and a
	 *  number is honest where a guessed name would not be. */
	FText EnumText(const UEnum* InEnum, int64 Value)
	{
		if (InEnum != nullptr)
		{
			const FText Name = InEnum->GetDisplayNameTextByValue(Value);
			if (!Name.IsEmpty())
			{
				return Name;
			}
		}
		return FText::FromString(FString::Printf(TEXT("%lld"), Value));
	}

	/**
	 * The layout, as arithmetic - so the two properties the render cannot be
	 * asked about are assertable.
	 *
	 * These two functions and the widget's slots MUST agree, and the thing that
	 * keeps them agreeing is that both read the constants above. If a slot ever
	 * stops being built from GNLoadingPrivate's numbers, the render and the tests
	 * describe different screens, so that is called out at the slot.
	 */

	/** Which language this screen answers in.
	 *
	 * Three steps, in the menu lane's order and for the menu lane's reasons
	 * (GNMenuWidget.cpp:2056-2078): an explicit test override, then the voice
	 * subsystem, then English. The third step is the one that is easiest to get
	 * wrong - the project's actual default is Russian (GNVoiceSubsystem.h:223
	 * initialises Language to Russian) so a screen that falls through to English
	 * is a screen that got the answer wrong, not a screen with no answer.
	 */
	EGNMenuLanguage ResolveLanguage(const UObject* WorldContext)
	{
		if (GNMenuLoc::HasOverride())
		{
			return GNMenuLoc::GetOverride();
		}
		if (WorldContext != nullptr)
		{
			if (const UGNVoiceSubsystem* Voice =
				WorldContext->GetWorld() ? WorldContext->GetWorld()->GetSubsystem<UGNVoiceSubsystem>() : nullptr)
			{
				return (Voice->GetLanguage() == EGNAudioLanguage::English)
					? EGNMenuLanguage::English : EGNMenuLanguage::Russian;
			}
		}
		return EGNMenuLanguage::English;
	}

	/** The deterministic generator the atmosphere is built from.
	 *
	 * ⛔ NOT FMath::Rand, and this is a render-gate requirement rather than a
	 * style one. The project's render gate compares a capture against a spec and
	 * expects two runs of the same state to produce the same image; a rain field
	 * seeded from the clock makes every capture a new one, so "the render changed"
	 * and "I moved the rain" become indistinguishable. So the field is generated
	 * from a FIXED SEED, in a fixed order, with the index as the only input -
	 * which also makes GetAtmosphereWidgetCount a real assertion instead of a
	 * "something was built" one.
	 *
	 * A small LCG rather than FMath::Rand for the same reason plus one more: the
	 * exact sequence is a property of THIS function, so it cannot change under the
	 * project in a future engine version the way a global RNG's implementation
	 * could. Linear congruential, constants from the reference formulation.
	 */
	float Deterministic01(int32 Index, int32 Salt)
	{
		uint32 State = static_cast<uint32>(Index) * 2654435761u
			+ static_cast<uint32>(Salt) * 2246822519u
			+ 3266489917u;
		State = (State ^ (State >> 15)) * 2246822519u;
		State = (State ^ (State >> 13)) * 3266489917u;
		State = State ^ (State >> 16);
		return static_cast<float>(State & 0x00FFFFFFu) / 16777215.0f;
	}
}

// ===========================================================================
// ENUM LABELS - read from the enums' own UMETA(DisplayName), never retyped
// ===========================================================================

FText GNLoadingTextForPhase(EGNLoadingScreenPhase Phase)
{
	return GNLoadingTextForPhase(Phase, EGNMenuLanguage::English);
}

FText GNLoadingTextForProgressState(EGNLoadingProgressState State)
{
	return GNLoadingTextForProgressState(State, EGNMenuLanguage::English);
}

FText GNLoadingTextForPhase(EGNLoadingScreenPhase Phase, EGNMenuLanguage Language)
{
	// ENGLISH FIRST, ALWAYS FROM THE ENUM. The single-argument overload above
	// routes here, so there is exactly one place the English name exists and it
	// is the enum's own metadata - the property LabelsComeFromTheEnums pins.
	const FText English = GNLoadingPrivate::EnumText(StaticEnum<EGNLoadingScreenPhase>(),
		static_cast<int64>(Phase));

	if (Language == EGNMenuLanguage::English)
	{
		return English;
	}
	if (const TCHAR* Russian = GNLoadingPrivate::RussianPhaseName(Phase))
	{
		return FText::AsCultureInvariant(Russian);
	}
	// An enum value with no translation is a HOLE, not a reason to show
	// nothing: the English name is true and the player can read it. The test
	// asserts this branch is unreachable for every declared phase, which is what
	// makes it a fallback rather than a silent half-translation.
	return English;
}

FText GNLoadingTextForProgressState(EGNLoadingProgressState State, EGNMenuLanguage Language)
{
	const FText English = GNLoadingPrivate::EnumText(StaticEnum<EGNLoadingProgressState>(),
		static_cast<int64>(State));

	if (Language == EGNMenuLanguage::English)
	{
		return English;
	}
	if (const TCHAR* Russian = GNLoadingPrivate::RussianStatusSentence(State))
	{
		return FText::AsCultureInvariant(Russian);
	}
	return English;
}

FText GNLoadingTextForOverline(EGNMenuLanguage Language)
{
	// The name is the MENU'S string, not this file's. One name for the product:
	// a rename in the menu cannot leave a loading screen calling the game
	// something else. The year is a fact, not a translation - FText::
	// AsCultureInvariant for the reason GNMenuWidget.cpp:2038-2044 gives, and
	// 1979 is the same in both languages.
	// ⛔ THE RUSSIAN PATTERN CARRIES {0} TOO. It used to be the literal
	// "Ночь с Дедом · 1979", so the title argument was silently unused: a rename
	// would update English and leave Russian baked into this file. Both patterns
	// are now "{0} · 1979" and the menu's string fills both.
	return FText::Format(
		GNLoadingPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "LoadingOverline", "{0} · 1979"),
			TEXT("{0} · 1979"), Language),
		GNMenuTextForGameTitle(Language));
}

FText GNLoadingTextForStatus(EGNLoadingProgressState State, EGNMenuLanguage Language)
{
	// ⛔ NO DIGIT IN ANY OF THESE, which is the property that lets the percentage
	// live in its own readout without this line changing width. The English
	// Streaming sentence used to be "Loading {0}" with the number formatted into
	// it; the number is gone from here and is in GetPercentText, which is why
	// this function needs no progress argument. Russian "Загрузка" contains no
	// digits either, so both languages satisfy the same rule.
	//
	// The English sources are still NSLOCTEXT rather than literals because they
	// are player-facing copy and NSLOCTEXT is what makes them collectable by the
	// localisation pipeline later, when there is a UStringTable to put them in.
	// The Russian side cannot be NSLOCTEXT and says so above.
	switch (State)
	{
	case EGNLoadingProgressState::NoSource:
		// Stated plainly, because the alternative - a bar with no number on it and
		// no explanation - is the reader having to guess whether the screen is
		// broken. Short enough to read at a glance during a load.
		return GNLoadingPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "LoadingStatusNoSource",
				"No load in flight - progress unavailable"),
			TEXT("Нет загрузки — прогресс недоступен"), Language);

	case EGNLoadingProgressState::Streaming:
		// A bare gerund, not a sentence with a hole in it. "Загрузка" /
		// "Loading" with the percentage beside it reads as a label and a value,
		// which is what the row is.
		return GNLoadingPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "LoadingStatusStreaming", "Loading"),
			TEXT("Загрузка"), Language);

	case EGNLoadingProgressState::Complete:
		return GNLoadingPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "LoadingStatusComplete", "Area ready"),
			TEXT("Область готова"), Language);
	}

	return FText::GetEmpty();
}

float GNLoadingDwellRemaining(bool bIsComplete, float SecondsInComplete,
	float MinimumDwellSeconds)
{
	// THE WHOLE "A HOLD IS NOT A FAKE BAR" CLAIM, IN FOUR LINES.
	//
	// It takes three numbers and touches nothing. It cannot reach
	// LastReportedProgress, it cannot complete a load, and it cannot move a
	// phase - so the strongest thing anyone could say about it is that it delays
	// a caller's teardown, which is the intended and the only effect. Every
	// branch returns a non-negative value, and the past-dwell branch returns
	// EXACTLY zero rather than a small negative, because a negative remaining
	// time would read to a caller as "dismissed in the past" and invites
	// arithmetic on a meaningless number.
	if (!bIsComplete)
	{
		return 0.0f;
	}
	const float Held = FMath::Max(0.0f, MinimumDwellSeconds) - FMath::Max(0.0f, SecondsInComplete);
	return (Held > 0.0f) ? Held : 0.0f;
}

// ===========================================================================
// THE LAYOUT, AS ARITHMETIC
// ===========================================================================
//
// These and the slots in BuildTree MUST be built from the same constants. The
// property each one carries is:
//   - the lockup is bottom-left, inset from both edges, and does not move when
//     its content changes height;
//   - the pool is anchored to the RIGHT edge at mid height, so it is
//     horizontally disjoint from a LEFT-anchored lockup at any viewport width at
//     or above GNLoadingMinimumViewportWidth().
//
// The second is the one that earns its keep. The alternative - centring both -
// is why the pool would end up behind the type at some aspect ratios, and a
// wash of light behind 46px type is a contrast failure that no amount of palette
// tuning fixes.

float GNLoadingMinimumViewportWidth()
{
	// Lockup's right edge (inset + width) must be no further right than the
	// pool's left edge, which is viewportWidth - PoolWidth.
	return GNLoadingPrivate::LockupInsetLeft + GNLoadingPrivate::ColumnWidth
		+ GNLoadingPrivate::PoolWidth;
}

FGNLoadingRect GNLoadingLockupRect(float ViewportWidth, float ViewportHeight)
{
	FGNLoadingRect Rect;
	Rect.X = GNLoadingPrivate::LockupInsetLeft;
	Rect.Y = ViewportHeight - GNLoadingPrivate::LockupInsetBottom
		- GNLoadingPrivate::ColumnHeight;
	Rect.SizeX = GNLoadingPrivate::ColumnWidth;
	Rect.SizeY = GNLoadingPrivate::ColumnHeight;
	return Rect;
}

FGNLoadingRect GNLoadingPoolRect(float ViewportWidth, float ViewportHeight)
{
	// Anchored (1.0, 0.5) with alignment (1.0, 0.5), so the pool's RIGHT edge is
	// on the viewport's right edge and its vertical centre is at mid height.
	FGNLoadingRect Rect;
	Rect.X = ViewportWidth - GNLoadingPrivate::PoolWidth;
	Rect.Y = (ViewportHeight - GNLoadingPrivate::PoolHeight) * 0.5f;
	Rect.SizeX = GNLoadingPrivate::PoolWidth;
	Rect.SizeY = GNLoadingPrivate::PoolHeight;
	return Rect;
}

const TArray<FGNLoadingLockupRow>& GNLoadingLockupRows()
{
	// Composed ONCE, from the same GNLoadingPrivate::LockupRow table BuildTree
	// reads. The Top offsets are the running sum of the rows above, so this is a
	// full vertical composition rather than a bag of heights: a test can check
	// that the rows stack with no gap or overlap of their own, not merely that
	// six numbers are the right six numbers.
	static const TArray<FGNLoadingLockupRow> Rows = []()
	{
		// COMPOSITION ORDER, top to bottom. BuildTree adds its rows in this
		// order; the layout test compares kind by kind against its own expected
		// table, so a reorder in EITHER list is a red test rather than a screen
		// whose published metrics describe a different block.
		const EGNLoadingLockupRowKind Order[] =
		{
			EGNLoadingLockupRowKind::Overline,
			EGNLoadingLockupRowKind::Area,
			EGNLoadingLockupRowKind::Status,
			EGNLoadingLockupRowKind::Divider,
			EGNLoadingLockupRowKind::Bar,
			EGNLoadingLockupRowKind::Percent,
		};

		TArray<FGNLoadingLockupRow> Composed;
		Composed.Reserve(static_cast<int32>(UE_ARRAY_COUNT(Order)));
		float Top = 0.0f;
		for (EGNLoadingLockupRowKind Kind : Order)
		{
			FGNLoadingLockupRow Row = GNLoadingPrivate::LockupRow(Kind);
			Row.Top = Top;
			Top += Row.Height + Row.GapBelow;
			Composed.Add(Row);
		}
		return Composed;
	}();
	return Rows;
}

EGNLoadingScreenPhase GNLoadingNextPhase(EGNLoadingScreenPhase Phase)
{
	// Saturating, NOT wrapping. Two reasons, and the second is the real one:
	// a label that runs backwards on a six-hour night reads as a screen that has
	// lost track of where it is; and the phase is the x-axis of the progress
	// claim, so a wrapped phase would move the area label back while the bar
	// keeps its value, which is two truths contradicting each other on one screen.
	switch (Phase)
	{
	case EGNLoadingScreenPhase::Park:		return EGNLoadingScreenPhase::Factory;
	case EGNLoadingScreenPhase::Factory:	return EGNLoadingScreenPhase::Tower;
	case EGNLoadingScreenPhase::Tower:		return EGNLoadingScreenPhase::Home;
	case EGNLoadingScreenPhase::Home:		return EGNLoadingScreenPhase::Home;
	default:								return EGNLoadingScreenPhase::Park;
	}
}

int32 GNLoadingPhaseCount()
{
	// Counted from the reflection data rather than a hand-written 4, so adding a
	// fifth area to the enum cannot leave this lying.
	//
	// NOT NumEnums(). Measured on this build: it returns 5 for this four-value
	// enum, because it is literally `return Names.Num()` (Class.h:3183-3186) and
	// UHT appends a generated sentinel to every enum. The sentinel is named
	// EGNLoadingScreenPhase_MAX (UhtEnum.cs:335) and - this cost a test failure to
	// learn - it is NOT tagged with Hidden metadata. UHT says so itself, with a
	// TODO: "We should add metadata to explicitly tag the max value"
	// (UhtEnum.cs:332-333). So the engine's own visible-entry idiom
	// (SEnumPropertyValue.cpp:104, HasMetaData(TEXT("Hidden"), Index)) does not
	// apply to a GENERATED max, and filtering on it silently returns 5.
	//
	// The filter that is principled instead of incidental: the sentinel is the one
	// entry holding the enum's maximum value, whether it was authored or
	// generated, so everything strictly below it is a real phase.
	const UEnum* PhaseEnum = StaticEnum<EGNLoadingScreenPhase>();
	if (PhaseEnum == nullptr)
	{
		return 0;
	}
	const int64 MaxValue = PhaseEnum->GetMaxEnumValue();
	int32 Visible = 0;
	for (int32 Index = 0; Index < PhaseEnum->NumEnums(); ++Index)
	{
		if (PhaseEnum->GetValueByIndex(Index) < MaxValue)
		{
			++Visible;
		}
	}
	return Visible;
}

bool GNLoadingPhaseForLevelName(const FString& CleanLevelName, EGNLoadingScreenPhase& OutPhase)
{
	// ONE TABLE, so the level names and the phases cannot drift apart, and so the
	// mapping is total over the four authored nights rather than four ifs that a
	// fifth level could quietly fall between. The names are the maps' own clean
	// file names (Content/GrandpaNight/Maps/L_*.umap), which is the fact
	// UGameplayStatics::GetCurrentLevelName(..., true) reports and the one
	// AGrandpaNightGameMode::BeginPlay stores.
	struct FNightName
	{
		const TCHAR* CleanName;
		EGNLoadingScreenPhase Phase;
	};
	static const FNightName Nights[] =
	{
		{ TEXT("L_ParkNight"),    EGNLoadingScreenPhase::Park },
		{ TEXT("L_FactoryNight"), EGNLoadingScreenPhase::Factory },
		{ TEXT("L_TowerNight"),   EGNLoadingScreenPhase::Tower },
		{ TEXT("L_HomeDawn"),     EGNLoadingScreenPhase::Home },
	};

	for (const FNightName& Night : Nights)
	{
		if (CleanLevelName.Equals(Night.CleanName, ESearchCase::IgnoreCase))
		{
			OutPhase = Night.Phase;
			return true;
		}
	}

	// ⛔ NO DEFAULT PHASE. Defaulting an unknown level to Park would put "Black
	// Pond" on the hero line of a screen the player is looking at while entering
	// somewhere else - the exact class of lie this whole file is written against.
	// The caller gets false and shows nothing.
	return false;
}

// ===========================================================================
// CONSTRUCTION AND THE SELF-HEAL
// ===========================================================================

UGNLoadingScreen::UGNLoadingScreen(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// Nothing is armed here on purpose. No timer, no ticker, no async load. A
	// loading screen that starts working the moment it is constructed is a loading
	// screen that is doing work nobody asked for, and this class has to be safe to
	// construct and never call - that is what makes the feature deletable.
}

bool UGNLoadingScreen::Initialize()
{
	// Trap 1: build HERE, never in NativeConstruct. Super allocates the WidgetTree
	// for a native class and RebuildWidget reads RootWidget.
	const bool bOk = Super::Initialize();
	BuildTree();
	return bOk;
}

bool UGNLoadingScreen::EnsureTree()
{
	// Not a wrapper for Initialize(): UUserWidget::Initialize is protected, and
	// this is the public door the tests and an editor utility use. Idempotent, so
	// calling it after CreateWidget - which has already initialized - costs
	// nothing. Same name and same contract as UGNMenuWidget::EnsureTree.
	BuildTree();
	return (WidgetTree != nullptr) && (WidgetTree->RootWidget != nullptr);
}

void UGNLoadingScreen::NativeDestruct()
{
	// A dynamic delegate left bound to a destroyed widget is a crash on the next
	// level load, and the crash would land in someone else's lane. Unbind here
	// rather than trusting every caller to.
	UnbindLevelStreaming();
	Super::NativeDestruct();
}

// ===========================================================================
// THE TREE
// ===========================================================================

void UGNLoadingScreen::BuildTree()
{
	// SELF-HEAL - see the header's trap 2. WidgetTree is allocated by
	// UUserWidget::Initialize(), which only CreateWidget calls. Every NewObject
	// path - the tests, an editor utility, a future ConstructWidget path -
	// arrives with WidgetTree == nullptr, and `if (WidgetTree == nullptr) return;`
	// then yields a screen that shows nothing and reports success.
	if (bTreeBuilt)
	{
		return;
	}
	if (WidgetTree == nullptr)
	{
		WidgetTree = NewObject<UWidgetTree>(this, TEXT("WidgetTree"));
	}
	if (WidgetTree == nullptr || WidgetTree->RootWidget != nullptr)
	{
		// A root already present means a future WBP child owns the tree and must
		// win. Deferential on purpose, matching GNMenuWidget::BuildTree.
		return;
	}
	bTreeBuilt = true;

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNLoadingRoot"));
	if (Root == nullptr)
	{
		return;
	}
	WidgetTree->RootWidget = Root;

	// ⚠ The backdrop below is the ONE widget on this screen with a stretch slot,
	// and that is deliberate: it covers the frame, and a point-anchored backdrop
	// would be a rectangle floating in a corner. Every other widget in this file
	// floats on a point anchor - see the lockup's slot for the measured reason
	// the earlier centred version broke. If you are adding a widget and you are
	// about to write FAnchors(0,0,1,1) on it, it is almost certainly wrong.

	// =======================================================================
	// LAYER 0: THE BACKDROP - full stretch, no child
	// =======================================================================
	// The backdrop is a UBorder with NO child, which is the fix for a defect the
	// first render showed: it used to hold the column, and because UBorder fills
	// the rect it was given, the column inherited the whole screen and a
	// UVerticalBox stacks from the TOP - so the title sat at y=0 with its cap
	// height clipped off by the viewport edge. Clipped type is a real, visible
	// defect, and it is the SAME one AGENTS.md 4.1 records against the
	// calibration screen ("title / status text is clipped at the left viewport
	// edge"). A UBorder draws its brush across its whole rect with no child at
	// all, which is exactly what a backdrop wants, so it gets none.
	//
	// ⛔ BACKDROP MUST BE STRETCH, NOT FLOAT. It is the one widget on this screen
	// that legitimately wants anchors (0,0,1,1): it covers the frame. Every other
	// widget uses a POINT anchor. Mixing the two is where the first version of
	// this screen went wrong - see the centring note below - so the asymmetry is
	// deliberate and commented rather than accidental.
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNLoadingBackdrop"));
	if (Backdrop != nullptr)
	{
		Backdrop->SetBrushColor(GNLoadingPrivate::Backdrop);
		if (UCanvasPanelSlot* BackdropSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Backdrop)))
		{
			BackdropSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
			BackdropSlot->SetAlignment(FVector2D(0.0f, 0.0f));
			BackdropSlot->SetAutoSize(false);
			BackdropSlot->SetPosition(FVector2D::ZeroVector);
			BackdropSlot->SetSize(FVector2D(0.0f, 0.0f));
			BackdropSlot->SetZOrder(0);
		}
	}

	// =======================================================================
	// LAYER 1: THE ATMOSPHERE - the pool, then the rain
	// =======================================================================
	//
	// ⚠ BOTH LAYERS ARE BUILT FROM GNLoadingPrivate's CONSTANTS AND FROM
	// GNLoadingPoolRect / GNLoadingLockupRect's ARITHMETIC. That is not tidiness:
	// the render and those two functions must describe the same screen, and the
	// only thing keeping them in step is that both read the same numbers. A slot
	// built from a literal here is a screen the tests cannot describe, which
	// makes LayoutSurvivesEveryViewport a passing assertion about a fiction.

	// THE POOL OF LIGHT. Seven nested UBorders, each inset 22px from the last.
	// The falloff is ALPHA ACCUMULATION, not a gradient in the brush: every ring
	// carries the same Pool colour at alpha 0.045, so coverage rises 0.045 ->
	// 0.088 -> 0.129 -> 0.168 -> 0.206 -> 0.241 -> 0.276 by the centre. Pool's
	// RGB is divided by that 0.276 so the centre keeps the approved peak; see
	// its declaration for why the alpha is load-bearing and what the render
	// measured before it was.
	//
	// Why a stack of rectangles and not a radial-gradient material or a generated
	// texture: a material needs an asset the MCP bridge cannot author (there are
	// zero Material assets this lane can create safely and the project's own
	// notes record that 14 PBR materials were once blocked on an unreachable
	// expression pin), and a runtime-generated texture needs a RHI path that
	// Phase A cannot test. Seven borders is the largest honest atmosphere that is
	// only UMG, and it needs no asset and no engine work. Marked as the obvious
	// place to spend a Phase B budget if one appears.
	for (int32 Ring = 0; Ring < GNLoadingPrivate::PoolRings; ++Ring)
	{
		const float Inset = GNLoadingPrivate::PoolInsetPerRing * Ring;
		const float RingWidth = GNLoadingPrivate::PoolWidth - Inset * 2.0f;
		const float RingHeight = GNLoadingPrivate::PoolHeight - Inset * 2.0f;
		if (RingWidth <= 0.0f || RingHeight <= 0.0f)
		{
			break;
		}

		USizeBox* RingBox = WidgetTree->ConstructWidget<USizeBox>(
			USizeBox::StaticClass(), *FString::Printf(TEXT("GNLoadingPoolRing%d"), Ring));
		if (RingBox == nullptr)
		{
			continue;
		}
		// Fixed BOTH ways, unlike the lockup. These are fixed-size rings, not a
		// content-sized block - a size-to-content ring would collapse to its
		// border's thickness and the falloff would be seven lines instead of a
		// pool.
		RingBox->SetWidthOverride(RingWidth);
		RingBox->SetHeightOverride(RingHeight);

		UBorder* RingBorder = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), *FString::Printf(TEXT("GNLoadingPoolWash%d"), Ring));
		if (RingBorder == nullptr)
		{
			continue;
		}
		// ONE colour for every ring, deliberately - that is what makes the nesting
		// an accumulation. A per-ring colour ramp would move the falloff into the
		// brushes and leave the alpha stack decorative, which is the state this
		// code was in while its comment described seven steps.
		RingBorder->SetBrushColor(GNLoadingPrivate::Pool);
		RingBox->AddChild(RingBorder);
		PoolRings.Add(RingBorder);

		if (UCanvasPanelSlot* RingSlot = Cast<UCanvasPanelSlot>(Root->AddChild(RingBox)))
		{
			// The arithmetic from GNLoadingPoolRect, expressed as anchors: right
			// edge, mid height. Converting a rect to anchors is exact only when
			// the rect was produced from the viewport, which is why this is the
			// anchor form and GNLoadingPoolRect is the check on it rather than a
			// duplicate of it.
			RingSlot->SetAnchors(FAnchors(GNLoadingPrivate::PoolAnchorX,
				GNLoadingPrivate::PoolAnchorY, GNLoadingPrivate::PoolAnchorX,
				GNLoadingPrivate::PoolAnchorY));
			RingSlot->SetAlignment(FVector2D(1.0f, 0.5f));
			RingSlot->SetAutoSize(false);
			RingSlot->SetPosition(FVector2D::ZeroVector);
			RingSlot->SetSize(FVector2D(RingWidth, RingHeight));
			RingSlot->SetZOrder(1);
		}
	}

	// THE RAIN. Fifteen 1px vertical streaks, each with its own speed, length and
	// depth, falling down and wrapping. Each is a USizeBox (so it has a real size)
	// inside a UBorder (so it has a colour), on a canvas slot whose POSITION is
	// rewritten every tick.
	//
	// ⛔ THE STREAM CANNOT IMPLY PROGRESS. That is the one property the whole
	// class exists to protect and the atmosphere is exactly where it could be
	// lost: a moving, repeating element near a bar reads as that bar. Three
	// things keep them apart. The rain falls DOWNWARD, which no progress
	// indicator does. It is 1px wide against a 600px bar. And it does not touch
	// the bar's row - the streaks are spread across the upper 100% of the frame
	// by a deterministic offset while the bar sits in the lockup at the bottom,
	// so there is no frame in which a streak is level with the fill.
	//
	// The offsets come from Deterministic01, not a clock, so two captures of the
	// same state are the same image - see the render-gate note on that function.
	// ⛔ ALL FOUR PARALLEL ARRAYS ARE APPENDED TOGETHER, at the very end of the
	// loop body, and never before an early continue. RainSpeeds, RainLengths,
	// RainWidgets and RainSlots are all indexed by the SAME streak number, and a
	// continue that skipped one append would shift every array after it by one -
	// which is not a crash, it is worse: streak 7 would be moved by streak 6's
	// speed, and nothing anywhere would fail. The fix is structural rather than
	// careful: every array is appended in one place, so there is no path that can
	// append to some of them.
	//
	// (The X jitter is a fifth VALUE and it is NOT in an array - it is baked into
	// the slot's ANCHOR once, which is correct, because x never changes. It is a
	// viewport FRACTION, not a pixel; see the anchor below.)
	for (int32 Streak = 0; Streak < GNLoadingPrivate::RainStreaks; ++Streak)
	{
		const float SpeedJitter = GNLoadingPrivate::Deterministic01(Streak, 23);
		const float LengthJitter = GNLoadingPrivate::Deterministic01(Streak, 37);
		const float XJitter = GNLoadingPrivate::Deterministic01(Streak, 53);

		// Three depths and three colours, so the field has parallax instead of
		// being fifteen copies of one streak. Index 0, 1, 2 by a stable split of
		// the streak count rather than by the jitter value, so which streaks are
		// near is a property of the index and not of a random draw.
		// ⚠ NOT A REFERENCE TO A TEMPORARY. The chained ternary below binds to
		// const FLinearColor& - a reference, not a copy - and a reference bound to
		// the result of a conditional expression whose branches are all
		// const-qualified lvalues of the same type is fine, but binding a
		// reference to a ternary of MIXED value categories is not. Since all three
		// palette entries are named constants of one type it happens to be safe,
		// and it is written this way because copying a colour per streak per build
		// is noise. If a fourth depth were ever added by an expression rather than
		// a named constant, this would have to become a value.
		const FLinearColor& StreakColor =
			(Streak % 3 == 0) ? GNLoadingPrivate::RainNear
			: ((Streak % 3 == 1) ? GNLoadingPrivate::RainMid : GNLoadingPrivate::RainFar);

		const float Speed = FMath::Lerp(GNLoadingPrivate::RainSpeedMin,
			GNLoadingPrivate::RainSpeedMax, SpeedJitter) * GNLoadingPrivate::RainSpeedScale;
		const float Length = FMath::Lerp(GNLoadingPrivate::RainLengthMin,
			GNLoadingPrivate::RainLengthMax, LengthJitter);

		USizeBox* StreakBox = WidgetTree->ConstructWidget<USizeBox>(
			USizeBox::StaticClass(), *FString::Printf(TEXT("GNLoadingRainBox%d"), Streak));
		if (StreakBox == nullptr)
		{
			continue;
		}
		StreakBox->SetWidthOverride(GNLoadingPrivate::RainWidth);
		StreakBox->SetHeightOverride(Length);

		UBorder* StreakBorder = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), *FString::Printf(TEXT("GNLoadingRain%d"), Streak));
		if (StreakBorder == nullptr)
		{
			continue;
		}
		StreakBorder->SetBrushColor(StreakColor);
		StreakBox->AddChild(StreakBorder);

		// The WIDGET pointer, for visibility. The slot below is for position and
		// has no SetVisibility of its own - see ApplyAtmosphere's note, which
		// explains why the rain carries both and why they are not the same thing.
		// The BOX rather than the border: collapsing the box collapses the border
		// inside it, and collapsing the border alone would leave the box's 1x74
		// layout rect behind.
		if (UCanvasPanelSlot* StreakSlot = Cast<UCanvasPanelSlot>(Root->AddChild(StreakBox)))
		{
			// A POINT anchor at the TOP of the viewport, with x placed by a FRACTION
			// of the viewport width and alignment at the streak's own top. The y
			// Position is absolute pixels and the fall is a single SetPosition per
			// streak; x is zero, so the anchor does the horizontal scaling.
			// ⛔ The old code put the 0..1 jitter straight into Position.X - one
			// pixel at most - and the whole field collapsed into a 1-px column.
			//
			// ⛔ SetAutoSize(false) WITH AN EXPLICIT SetSize, or the streak's height
			// is decided by its USizeBox rather than by the slot - and since the box
			// already has a height override the two agree. Stating the size here as
			// well is belt and braces, and the alternative (relying on the box
			// alone) is how a slot silently collapses to a zero rect if the box's
			// override is ever removed.
			StreakSlot->SetAnchors(FAnchors(XJitter, 0.0f, XJitter, 0.0f));
			StreakSlot->SetAlignment(FVector2D(0.0f, 0.0f));
			StreakSlot->SetAutoSize(false);
			StreakSlot->SetPosition(FVector2D::ZeroVector);
			StreakSlot->SetSize(FVector2D(GNLoadingPrivate::RainWidth, Length));
			StreakSlot->SetZOrder(2);

			// --- ALL FOUR APPENDS, TOGETHER, AT THE END. See the loop's header.
			RainSlots.Add(StreakSlot);
			RainWidgets.Add(StreakBox);
			RainSpeeds.Add(Speed);
			RainLengths.Add(Length);
		}
	}

	// =======================================================================
	// LAYER 2: THE LOCKUP - the type block, bottom-left
	// =======================================================================
	//
	// ⛔ A POINT ANCHOR AT (0, 1) WITH ALIGNMENT (0, 1), NEVER A STRETCH. This is
	// the second time this file has been bitten by that distinction and the first
	// version's own comment is the record of it: the screen used stretch anchors
	// (0,0,1,1) plus autosize plus centre alignment, on the reasoning that a
	// canvas slot takes the box's desired size and applies alignment as an offset
	// inside the stretched rect. Measured: it does not. The slot handed the
	// column the entire screen, the vertical box stacked from the top, and the
	// render had the title clipped at y=0 with 500 px of dead space below it.
	//
	// So the rule, and it is worth stating as a rule because both attempts in
	// this file broke it: STRETCH ANCHORS ARE FOR FILLING. Only the backdrop uses
	// them. Everything that floats uses a POINT anchor plus an alignment, which
	// puts the box's own reference corner on a specific point of the viewport.
	//
	// Why bottom-left rather than the old centre: the eye on a progress screen
	// wants a fixed place to come back to, and a vertically-centred block MOVES
	// when its own content changes height - which this one does, because the
	// status sentence differs per state and the percentage readout appears and
	// disappears. Bottom-left is anchored to two edges, so only the two rows that
	// are meant to change, change.
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNLoadingColumn"));
	USizeBox* Container = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingContainer"));
	if (Column == nullptr || Container == nullptr)
	{
		return;
	}
	Container->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
	// ⛔ SetHeightOverride IS DELIBERATELY NOT CALLED. It sets
	// bOverride_HeightOverride = true unconditionally (SizeBox.cpp:86-89), so
	// passing 0 here would produce a ZERO-height box and clip every child. There
	// is no value that means "size to content"; not calling it is how you ask
	// for content height. The old fixed 200 is gone for the same reason it was
	// always wrong: it clipped whenever the content outgrew it, silently.
	Container->AddChild(Column);

	// 5.8 FAnchors has (), (float), (float h, float v) and the 4-float form; there
	// is no (FVector2D, FVector2D) pair, which cost this project a compile error
	// once already (GNSubtitleWidget.cpp:83-84).
	//
	// ⛔ FOUR-CORNER OFFSETS, AND THIS IS THE SUBTLE ONE. The anchors are a POINT at
	// (0, 1) - the viewport's bottom-left - and the alignment is (0, 1), so the
	// box's bottom-left corner lands on the anchor point and Position is the
	// offset from it in pixels.
	//
	// SetPosition and SetSize DO NOT compose the way their names suggest, and the
	// project's first version of this screen got it wrong. Verified in the engine's
	// own source: UCanvasPanelSlot keeps ONE FMargin called LayoutData.Offsets, and
	// SetPosition writes Offsets.Left/.Top while SetSize writes Offsets.Right/.Bottom
	// (CanvasPanelSlot.cpp, SetPosition and SetSize). Left/Top is the OFFSET of the
	// reference corner and Right/Bottom is the SIZE - they are different fields of the
	// same margin, not a left/top and a right/bottom coordinate.
	//
	// So the pair means: the box's bottom-left corner sits LockupInsetLeft pixels
	// right of the viewport's left edge and LockupInsetBottom pixels ABOVE its
	// bottom edge - which is why the y offset is NEGATED at the SetPosition call.
	// It is ColumnWidth wide and ColumnHeight tall. Both setters are called and each writes half the margin,
	// which is why the ORDER DOES NOT MATTER and why neither can be dropped - calling
	// only SetSize would leave the box at the corner, and calling only SetPosition
	// would leave it zero-sized.
	//
	// ⛔ AND ColumnHeight IS NOT A SIZE, IT IS THE DECLARED MEASURE. It is set here
	// because the slot needs a size, and it is also the number
	// GNLoadingLockupRect uses to place the block, which is what lets
	// LayoutSurvivesEveryViewport prove the light never sits on the type. If the
	// content outgrows ColumnHeight the slot CLIPS rather than growing - which is why
	// the height is the hand-summed value documented at its declaration and not a
	// guess, and why it is 220 (the 174 row sum plus measured line-box slack)
	// rather than the old fixed 200.
	if (UCanvasPanelSlot* ContainerSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Container)))
	{
		ContainerSlot->SetAnchors(FAnchors(GNLoadingPrivate::LockupAnchorX,
			GNLoadingPrivate::LockupAnchorY, GNLoadingPrivate::LockupAnchorX,
			GNLoadingPrivate::LockupAnchorY));
		ContainerSlot->SetAlignment(FVector2D(0.0f, 1.0f));
		ContainerSlot->SetAutoSize(false);
		// ⛔ NEGATED. With a bottom-edge anchor and bottom alignment, a POSITIVE y
		// offset moves the block DOWN - the +48 this code shipped with pushed the
		// bar and the percentage row below the viewport. The offset is how far
		// ABOVE the bottom edge the block sits.
		ContainerSlot->SetPosition(FVector2D(GNLoadingPrivate::LockupInsetLeft,
			-GNLoadingPrivate::LockupInsetBottom));
		ContainerSlot->SetSize(FVector2D(GNLoadingPrivate::ColumnWidth,
			GNLoadingPrivate::ColumnHeight));
		ContainerSlot->SetZOrder(3);
	}

	// A helper for one type row, because five of them are five copies of the same
	// nine lines and a copy is how the sixth row ends up 15px while the rest are
	// 13. It returns the widget so the caller keeps the UPROPERTY pointer, and it
	// takes the BOTTOM padding because every gap in this layout is the space
	// under the row above it - a uniform "space above" would put the first gap in
	// the wrong place, which for a lockup anchored to the bottom edge is exactly
	// the gap that should NOT move.
	auto AddTypeRow = [&](const TCHAR* Name, int32 FontSize,
		const FLinearColor& Color, ETextJustify::Type Justify,
		float BottomPadding, TObjectPtr<UTextBlock>& OutWidget) -> bool
	{
		UTextBlock* NewText = WidgetTree->ConstructWidget<UTextBlock>(
			UTextBlock::StaticClass(), Name);
		if (NewText == nullptr)
		{
			return false;
		}
		OutWidget = NewText;
		NewText->SetFontSize(FontSize);
		NewText->SetColorAndOpacity(FSlateColor(Color));
		NewText->SetJustification(Justify);
		NewText->SetAutoWrapText(false);
		// A soft shadow on every type row, offset down and right. Not decoration:
		// the lockup sits on pure black at the very edge of the frame, and a
		// 1px shadow is what keeps a 13px overline from dissolving into the
		// frame on an OLED panel where black and "almost black" are the same
		// physical colour. Measured rather than argued: this is the one addition
		// whose effect is a real legibility change on the hardware it targets.
		NewText->SetShadowOffset(FVector2D(1.0f, 1.0f));
		NewText->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));

		if (UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(NewText)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Left);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, BottomPadding));
		}
		return true;
	};

	// THE COMPOSITION, READ FROM THE ONE TABLE. Every height and every gap the
	// six rows below are built with comes from GNLoadingPrivate::LockupRow - the
	// same table GNLoadingLockupRows publishes to the layout test - so a row
	// resized or removed in the product moves both the screen and the test that
	// checks it. The row ORDER here is the composition order the published table
	// returns; the test compares kind by kind, so the two cannot drift silently.
	const FGNLoadingLockupRow OverlineRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Overline);
	const FGNLoadingLockupRow AreaRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Area);
	const FGNLoadingLockupRow StatusRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Status);
	const FGNLoadingLockupRow DividerRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Divider);
	const FGNLoadingLockupRow BarRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Bar);
	const FGNLoadingLockupRow PercentRowDef = GNLoadingPrivate::LockupRow(EGNLoadingLockupRowKind::Percent);

	// ROW 1 - the overline. The game's name and the year, quiet, in the corner.
	if (AddTypeRow(TEXT("GNLoadingOverline"), static_cast<int32>(OverlineRowDef.Height),
			GNLoadingPrivate::Overline, ETextJustify::Left,
			OverlineRowDef.GapBelow, OverlineText))
	{
		OverlineText->SetText(GetOverlineText());
	}

	// ROW 2 - THE HERO. The area, and the only text that says which of four
	// places the player is about to be in. It was 26px under a 40px game title;
	// it is now 46px under a 13px overline, which is the hierarchy the screen
	// should have had from the start.
	if (AddTypeRow(TEXT("GNLoadingArea"), static_cast<int32>(AreaRowDef.Height),
			GNLoadingPrivate::Area, ETextJustify::Left,
			AreaRowDef.GapBelow, AreaText))
	{
		AreaText->SetText(GetAreaText());
	}

	// ROW 3 - the status sentence, LEFT-ALIGNED, and now a CONSTANT WIDTH
	// because it no longer carries the percentage. That was the point of moving
	// the number out: the old comment justified this line left so that "the type
	// stays still while the number moves", and that mitigation never worked
	// because the number was in the line and the line changed width anyway.
	if (AddTypeRow(TEXT("GNLoadingStatus"), static_cast<int32>(StatusRowDef.Height),
			GNLoadingPrivate::Status, ETextJustify::Left,
			StatusRowDef.GapBelow, StatusText))
	{
		StatusText->SetText(GetStatusText());
	}

	// THE RULE - one hairline above the bar. It is the cheapest thing on the
	// screen that stops this reading as a form: type and a bar with no structure
	// is a debug overlay.
	USizeBox* DividerBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingDividerBox"));
	if (DividerBox != nullptr)
	{
		DividerBox->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
		DividerBox->SetHeightOverride(DividerRowDef.Height);
		UBorder* Rule = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), TEXT("GNLoadingDivider"));
		if (Rule != nullptr)
		{
			Divider = Rule;
			Rule->SetBrushColor(GNLoadingPrivate::Divider);
			DividerBox->AddChild(Rule);
		}
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(DividerBox)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Left);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, DividerRowDef.GapBelow));
		}
	}

	// THE BAR. 3px, not 8px, and at the bottom of the lockup rather than the
	// middle: it is the last thing the eye should land on, and a thin bar at the
	// foot of a block reads as a base rule rather than as the screen's subject.
	USizeBox* BarBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingBarBox"));
	if (BarBox != nullptr)
	{
		BarBox->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
		BarBox->SetHeightOverride(BarRowDef.Height);
		UProgressBar* NewBar = WidgetTree->ConstructWidget<UProgressBar>(
			UProgressBar::StaticClass(), TEXT("GNLoadingBar"));
		if (NewBar != nullptr)
		{
			Bar = NewBar;

			// Restyle through the GETTER and SETTER. Direct access to UProgressBar's
			// WidgetStyle is deprecated in 5.1 (ProgressBar.h:26), so mutating the
			// member would trade a deliberate-looking screen for a deprecation
			// warning on every build.
			FProgressBarStyle Style = NewBar->GetWidgetStyle();
			Style.BackgroundImage.TintColor = FSlateColor(GNLoadingPrivate::BarTrack);
			Style.FillImage.TintColor = FSlateColor(GNLoadingPrivate::BarFill);
			Style.MarqueeImage.TintColor = FSlateColor(GNLoadingPrivate::BarFill);
			// A solid colour shows no movement, and the engine's own note says so
			// (SlateTypes.h:1194-1195). The marquee in NoSource is therefore drawn
			// by the engine's scrolling pattern, not by this fill animation.
			Style.EnableFillAnimation = false;
			NewBar->SetWidgetStyle(Style);
			NewBar->SetFillColorAndOpacity(GNLoadingPrivate::BarFill);
		// ⛔ THE FILL IS ANCHORED LEFT, EXPLICITLY. UProgressBar has a
		// BarFillType whose DEFAULT is Fill (ProgressBar.h:39) and the default
		// draws the fill with its own rounding and cap, which on a 3px bar is
		// most of its height - a 3px rounded sliver reads as a dot rather than
		// as a measure of anything. Left-aligned and a plain rectangle is what
		// makes a thin bar read as a rule rather than as a pill.
		//
		// Named through the setter rather than by assigning BarFillType, which
		// is deprecated in 5.1 (ProgressBar.h:36) exactly as WidgetStyle is.
		//
		// ⛔ `Left` IS NOT AN ENUMERATOR. The real list is LeftToRight,
		// RightToLeft, FillFromCenter, FillFromCenterHorizontal,
		// FillFromCenterVertical, TopToBottom, BottomToTop
		// (SProgressBar.h:24-43). LeftToRight is ALSO the default
		// (SProgressBar.h:74, `_BarFillType(EProgressBarFillType::LeftToRight)`),
		// so the line above is describing a default that does not exist: there is
		// no `Fill` enumerator either. Stated here rather than silently fixed,
		// because "the default draws a pill" and "the default is a plain rectangle"
		// are different claims and only one of them is true - this call is
		// therefore explicit-but-redundant, and it is kept explicit so a future
		// default change cannot move the bar under a player who never asked it to.
		NewBar->SetBarFillType(EProgressBarFillType::LeftToRight);

			BarBox->AddChild(NewBar);
		}
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(BarBox)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Left);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, BarRowDef.GapBelow));
		}
	}

	// ROW 4 - THE PERCENTAGE, on its own line, right-aligned against the bar.
	//
	// A UHorizontalBox because the row has two children that must sit at
	// OPPOSITE ends of the same measure: the sentence on the left, the number on
	// the right. Centring the pair as a block would make both move when the
	// number's width changes - "0%" to "100%" is four characters wider - and a
	// block that reflows every tick is the twitch this screen exists to not have.
	//
	// The number is a SEPARATE WIDGET rather than a formatted string in the
	// sentence for a second reason: it is where an invented percentage would be
	// most believed. At 22px, in its own right-aligned slot, an unsourced number
	// is the most conspicuous thing a loading screen could show. So GetPercentText
	// returns EMPTY with no source, and this row is asserted on it directly.
	USizeBox* PercentBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingPercentBox"));
	if (PercentBox != nullptr)
	{
		PercentBox->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
		PercentBox->SetHeightOverride(PercentRowDef.Height);
		UHorizontalBox* PercentRow = WidgetTree->ConstructWidget<UHorizontalBox>(
			UHorizontalBox::StaticClass(), TEXT("GNLoadingPercentRow"));
		if (PercentRow != nullptr)
		{
			if (UHorizontalBoxSlot* FillerSlot =
					PercentRow->AddChildToHorizontalBox(
						WidgetTree->ConstructWidget<USizeBox>(
							USizeBox::StaticClass(), TEXT("GNLoadingPercentFiller"))))
			{
				// The filler EXPANDS to eat the slack, so the number is pushed to
				// the right edge by the layout rather than by a hard-coded offset.
				//
				// ⚠ FSlateChildSize HAS NO FLOAT CONSTRUCTOR. It is a USTRUCT with
				// a Value AND a SizeRule (SlateWrapperTypes.h:155-178) and its only
				// constructors are the default and one taking an ESlateSizeRule
				// enum - so `FSlateChildSize(1.0f)` would compile as a narrowing
				// conversion to the enum and mean something entirely different,
				// which is exactly the kind of silent wrong answer this project
				// keeps paying for. So the rule is named: Fill for the filler, Auto
				// for the number, and the Value field is left at its 1.0 default
				// because Fill ignores it.
				FSlateChildSize Fill;
				Fill.SizeRule = ESlateSizeRule::Fill;
				FillerSlot->SetSize(Fill);
			}

			UTextBlock* NewPercent = WidgetTree->ConstructWidget<UTextBlock>(
				UTextBlock::StaticClass(), TEXT("GNLoadingPercent"));
			if (NewPercent != nullptr)
			{
				PercentText = NewPercent;
				NewPercent->SetFontSize(GNLoadingPrivate::PercentSize);
				NewPercent->SetColorAndOpacity(FSlateColor(GNLoadingPrivate::Percent));
				NewPercent->SetJustification(ETextJustify::Right);
				NewPercent->SetAutoWrapText(false);
				NewPercent->SetShadowOffset(FVector2D(1.0f, 1.0f));
				NewPercent->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
				if (UHorizontalBoxSlot* PercentSlot =
						PercentRow->AddChildToHorizontalBox(NewPercent))
				{
					// AUTO, so the number is sized to its own digits and the filler
					// takes the rest. A Fill here would make "100%" occupy the same
					// width as "9%", which would hold the layout still - and would
					// also right-align a block of whitespace, which is not what a
					// number is.
				// ⛔ `Auto` IS NOT AN ENUMERATOR. The real list is `Automatic` and
				// `Fill` only (SlateWrapperTypes.h:113-122 - and note that in 5.8
				// FSlateChildSize has MOVED out of SlateCore into UMG, so
				// SlateChildSize.h is no longer where this lives).
				FSlateChildSize Auto;
				Auto.SizeRule = ESlateSizeRule::Automatic;
					PercentSlot->SetSize(Auto);
				}
			}
			PercentBox->AddChild(PercentRow);
		}
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(PercentBox)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Left);
			// The percent row is the LAST row, so its gap is zero today - but it
			// is still read from the table rather than assumed, because a nonzero
			// bottom gap here would grow the content height the clipping
			// assertions measure and the build would otherwise not apply it.
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, PercentRowDef.GapBelow));
		}
	}

	// Paint the initial state, so a screen that is built and never asked a
	// question still shows the area, the year and the honest unavailable sentence
	// rather than default "0%" and empty strings.
	ApplyState();
	ApplyAtmosphere();
}

int32 UGNLoadingScreen::GetBuiltWidgetCount() const
{
	// A number, not a bool, for the same reason GNMenuWidget counts widgets: a
	// bool lets a screen that built three of its six elements pass.
	//
	// ⛔ SIX, NOT FIVE, and the sixth is the percentage readout. It was added by
	// the AAA pass and the count moved with it, which is the honest thing to do -
	// the alternative would have been to leave the number at five and let the new
	// widget be invisible to the tripwire, which is the failure mode a tripwire
	// exists to prevent. The count is the number of widgets the screen cannot
	// work without, and a screen that renders a bar with no way to read the number
	// is not working.
	//
	// The atmosphere is deliberately NOT in here. Folding 22 decorative rects
	// into the same number would make it stop meaning "is the screen whole"; see
	// GetAtmosphereWidgetCount.
	int32 Count = 0;
	if (OverlineText != nullptr)	{ ++Count; }
	if (AreaText != nullptr)		{ ++Count; }
	if (StatusText != nullptr)	{ ++Count; }
	if (PercentText != nullptr)	{ ++Count; }
	if (Divider != nullptr)		{ ++Count; }
	if (Bar != nullptr)			{ ++Count; }
	return Count;
}

// ===========================================================================
// THE REAL DRIVER - a real async load, and a real level completion
// ===========================================================================

bool UGNLoadingScreen::BeginLoadForArea(EGNLoadingScreenPhase InPhase, const FSoftObjectPath& PackagePath)
{
	BuildTree();

	Phase = InPhase;
	StreamableHandle.Reset();
	// A new load starts at zero. This is the ONE place progress moves backwards,
	// and it is not an exception to the monotonic rule so much as a different
	// question: within one load the value only rises, and beginning a different
	// load is a new question, not a regression.
	LastReportedProgress = 0.0f;
	SetProgressState(EGNLoadingProgressState::NoSource);
	// The dwell resets with everything else. Beginning a load that will complete
	// in 40ms must not inherit a satisfied dwell from a previous area, for the
	// same reason AdvancePhase resets it - and a caller that removed the screen on
	// a stale CanDismissNow would never see the new area at all.
	SecondsInState = 0.0f;
	// ⛔ THE SCREEN HAS NOW BEEN ASKED. Set before the null-path return below, so
	// "asked and refused" is distinguishable from "never asked" - they have
	// different dismissal rules, and CanDismissNow reads this. Without it, a
	// refused load is NoSource forever AND dismissible never, which is the
	// soft-lock the wiring recipe in the header now spells out.
	bLoadAttempted = true;

	// NO SOURCE IS A REAL OUTCOME, so it is handled as one. A null path is a legal
	// call from a caller that has not decided what to stream yet, and
	// UAssetManager::IsInitialized() (AssetManager.h:94) is a real runtime check -
	// the project says so itself at AssetManager.h:91, where the older IsValid() is
	// deprecated precisely because initialisation is not guaranteed at every call
	// site. In this branch the screen keeps the area name, shows the unavailable
	// sentence, and runs an indeterminate bar. It does NOT creep forward on a
	// timer, because that is the lie this whole class is written against.
	if (PackagePath.IsNull() || !UAssetManager::IsInitialized())
	{
		ApplyState();
		return false;
	}

	StreamableHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(
		PackagePath,
		FStreamableDelegate(),
		FStreamableManager::DefaultAsyncLoadPriority,
		/*bManageActiveHandle*/ false,
		/*bStartStalled*/ false,
		TEXT("GNLoadingScreen"));

	if (!StreamableHandle.IsValid())
	{
		// The request itself was refused. Still NoSource, still honest.
		SetProgressState(EGNLoadingProgressState::NoSource);
		ApplyState();
		return false;
	}

	// A handle for a package that is already resident can be complete on the very
	// first poll, which is correct - PollProgress checks HasLoadCompleted() before
	// reading the fraction precisely so this case reads as Ready and not as 0%.
	SetProgressState(EGNLoadingProgressState::Streaming);
	ApplyState();
	return true;
}

void UGNLoadingScreen::BindToLevelStreaming(ULevelStreaming* InStreaming)
{
	// Re-binding replaces, so calling this twice cannot leave two handlers on one
	// level and advance the phase twice per completion.
	UnbindLevelStreaming();

	if (InStreaming == nullptr)
	{
		return;
	}
	BoundLevelStreaming = InStreaming;
	BoundLevelStreaming->OnLevelLoaded.AddDynamic(this, &UGNLoadingScreen::HandleLevelLoaded);

	// A level that is ALREADY loaded will never fire OnLevelLoaded, and waiting for
	// an event that cannot arrive is a stall that reports nothing - the same class
	// of failure as the missing self-heal. IsLevelLoaded() is LevelStreaming.h:592.
	if (BoundLevelStreaming->IsLevelLoaded())
	{
		HandleLevelLoaded();
	}
}

void UGNLoadingScreen::UnbindLevelStreaming()
{
	if (BoundLevelStreaming == nullptr)
	{
		return;
	}
	BoundLevelStreaming->OnLevelLoaded.RemoveDynamic(this, &UGNLoadingScreen::HandleLevelLoaded);
	BoundLevelStreaming = nullptr;
}

void UGNLoadingScreen::HandleLevelLoaded()
{
	// The REAL completion driver. The engine saying a level finished is the only
	// event in this class that moves a phase on its own. CONTRACT: the bound
	// level is the one being LEFT, so its completion means the next area is next.
	AdvancePhase();
}

EGNLoadingScreenPhase UGNLoadingScreen::AdvancePhase()
{
	BuildTree();

	// Saturate at the last phase. See GNLoadingNextPhase for why this does not
	// wrap, and why the answer is not "because it is easier".
	Phase = GNLoadingNextPhase(Phase);

	// The previous area's load is over. Drop the handle rather than keep polling a
	// finished one, and return to the honest cold state for the area now on
	// screen. BeginLoadForArea is the door that gives this phase a real bar.
	StreamableHandle.Reset();
	LastReportedProgress = 0.0f;
	SetProgressState(EGNLoadingProgressState::NoSource);
	// ⛔ THE DWELL RESETS HERE, and the reason is that AdvancePhase is the ONLY
	// path that can leave Complete without going through PollProgress. Without the
	// reset, a screen that had completed the park and then advanced would carry
	// SecondsInState from before, so the new area would be dismissible instantly -
	// and the caller GATEING on CanDismissNow would take the new area's screen
	// down in its first frame, which is the stutter defect the dwell exists to
	// prevent, reintroduced through the reset path.
	SecondsInState = 0.0f;
	// ⛔ AND THE REFUSAL FACT RESETS WITH IT. The new area has not been attempted
	// yet, so carrying bLoadAttempted across would make the next area's screen
	// dismissible through the refusal arm before anything had been asked for it -
	// the new area's screen would come down in its first frame, which is the
	// stutter defect the dwell exists to prevent. Same reasoning as the clock
	// reset above, applied to the flag that gates the other arm.
	bLoadAttempted = false;
	ApplyState();
	return Phase;
}

// ===========================================================================
// PROGRESS - one reader, one writer, no timer
// ===========================================================================

void UGNLoadingScreen::PollProgress()
{
	// NO HANDLE, NO NUMBER. Not a degraded number, not a slow creep - no number,
	// and a label that says why. This branch is the reason the class can be
	// deleted: with nothing driving it the screen is a static area name and an
	// honest sentence, and it stays correct for as long as it is on screen.
	if (!StreamableHandle.IsValid())
	{
		SetProgressState(EGNLoadingProgressState::NoSource);
		return;
	}

	// COMPLETION IS CHECKED FIRST, and this ordering is load-bearing.
	// FStreamableHandle::HasLoadCompleted() is StreamableManager.h:203. Reading the
	// fraction first and checking afterwards would let a finished load spend one
	// more frame displaying, say, 97% - which is the bar that sits just short of
	// the end while the game is actually ready. Worse, it would mean 1.0 could be
	// reached by a fraction rather than by the engine's own completion report, and
	// that is the one thing this class must not permit.
	if (StreamableHandle->HasLoadCompleted())
	{
		SetProgressState(EGNLoadingProgressState::Complete);
		ApplyReportedProgress(1.0f);
		return;
	}

	SetProgressState(EGNLoadingProgressState::Streaming);
	// The real number: StreamableManager.h:405, "Returns progress as a value
	// between 0.0 and 1.0", type EStreamableProgressType::Load.
	ApplyReportedProgress(StreamableHandle->GetProgress(EStreamableProgressType::Load));
}

void UGNLoadingScreen::ApplyReportedProgress(float InReportedFraction)
{
	// THE SINGLE WRITER. Everything that can move the displayed number goes
	// through here, which is what makes the monotonic guarantee checkable rather
	// than a convention spread across callers.
	//
	// Clamped upward only. A bar that goes backwards is a small lie about work
	// that has already been reported as done - and the reverse clamp is the one
	// thing that would make the "monotonic" test in GNLoadingScreenTests.cpp pass
	// for the wrong reason if it were ever dropped, so it is asserted directly.
	const float Clamped = FMath::Clamp(InReportedFraction, 0.0f, 1.0f);
	LastReportedProgress = FMath::Max(LastReportedProgress, Clamped);
	ApplyState();
}

void UGNLoadingScreen::SetProgressState(EGNLoadingProgressState InState)
{
	// The one invariant this class will not break: Complete, and therefore a
	// displayed 1.0, is not something a caller may simply assert. It is entered
	// from PollProgress's HasLoadCompleted() branch and from nowhere else. If a
	// future caller tries to force it, it is refused and the screen says so rather
	// than claiming a completion the engine has not reported.
	if (InState == EGNLoadingProgressState::Complete && !StreamableHandle.IsValid())
	{
		return;
	}

	// ⛔ ENTERING COMPLETE RESETS THE DWELL'S CLOCK, here rather than at each call
	// site. Every state change funnels through this function - it is the only
	// writer of ProgressState - so the reset cannot be forgotten by a fourth
	// caller. SecondsInState otherwise measures from the START OF THE LOAD: a
	// 2.3 s load arrived with the 0.75 s hold already expired, so the completion
	// frame was instantly dismissible - the exact stutter the hold exists to
	// prevent. The reset is on the ENTRY edge only, so a repeated Complete report
	// while already Complete does not restart the hold.
	if (InState == EGNLoadingProgressState::Complete
		&& ProgressState != EGNLoadingProgressState::Complete)
	{
		SecondsInState = 0.0f;
	}

	ProgressState = InState;
}

void UGNLoadingScreen::ApplyState()
{
	if (Bar != nullptr)
	{
		// ⛔ NO MARQUEE, and this was changed after LOOKING at the render.
		//
		// The first version ran the marquee in the unknown state, on the reasoning
		// that a scrolling bar is the platform's own indeterminate idiom: it shows
		// the process is alive and claims no number. The rendered PNG showed what
		// that actually looks like at 3 px tall - diagonal stripes across the whole
		// track, i.e. a bar that reads as FULL. On a loading screen that is the
		// precise failure this class exists to prevent: the player is told the work
		// is nearly done when the work has not started. An animation that implies
		// progress is worse than no animation.
		//
		// So the unknown state is an empty track: nothing filled, nothing moving,
		// and the status line saying why. Honesty over ambience. The proof that it
		// is not frozen is the area name and the sentence, which are real state.
		//
		// ⛔ AND THE RAIN DOES NOT SUBSTITUTE FOR IT. The temptation with an empty
		// bar is to lean on the moving atmosphere to say "something is
		// happening". That would be the same lie with better lighting: the
		// atmosphere is not a progress signal and is not allowed to stand in for
		// one. What tells the player the screen is alive is real state - the area
		// name and the sentence - and the honest bar is empty until the engine
		// gives it a number.
		Bar->SetIsMarquee(false);
		// ? GetBarPercent(), NOT the expression. This ternary was the ONLY thing
		// standing between a stale LastReportedProgress and the player's eye, and
		// nothing could see it - no getter, no test, no log line. The accessor
		// holds the same expression, so a test can now read what is rendered and
		// this line can be changed in one place.
		Bar->SetPercent(GetBarPercent());
	}

	if (AreaText != nullptr)
	{
		AreaText->SetText(GetAreaText());
	}
	if (StatusText != nullptr)
	{
		StatusText->SetText(GetStatusText());
	}
	if (PercentText != nullptr)
	{
		PercentText->SetText(GetPercentText());
	}
	if (OverlineText != nullptr)
	{
		OverlineText->SetText(GetOverlineText());
	}
}

FText UGNLoadingScreen::GetAreaText() const
{
	// From the enum's own DisplayName (English) or its translation table
	// (Russian), never retyped beside it - GNMenuWidget.h:39 explains the drift
	// this avoids. The language is RESOLVED here rather than defaulted, because
	// the project's actual default is Russian (GNVoiceSubsystem.h:223) and a
	// screen that fell through to English would be getting the answer wrong.
	return GNLoadingTextForPhase(Phase, GNLoadingPrivate::ResolveLanguage(this));
}

FText UGNLoadingScreen::GetOverlineText() const
{
	return GNLoadingTextForOverline(GNLoadingPrivate::ResolveLanguage(this));
}

float UGNLoadingScreen::GetBarPercent() const
{
	// ? THE ONE PLACE THE "NO SOURCE, NO NUMBER" GATE ON THE BAR IS WRITTEN.
	//
	// It is one expression and it is called from two places - ApplyState, which
	// pushes it into the widget, and this accessor, which lets a test read what
	// was pushed. Before this existed the expression lived only inside ApplyState
	// and was therefore untestable, which is why the test suite proved the rule
	// for the SENTENCE and for the BIG READOUT and could not prove it for the bar
	// at all - the one widget the player's eye goes to first.
	//
	// The condition is the STATE, not HasRealProgressSource(), because the state
	// is what ApplyState branches on. GetPercentText deliberately checks the
	// handle instead (see its comment), and the two conditions agree everywhere
	// they are compared: Complete cannot be entered without a valid handle
	// (SetProgressState refuses it) and AdvancePhase both releases the handle and
	// returns to NoSource. If that ever stops being true, the bar and the readout
	// would disagree - and that is now OBSERVABLE rather than hidden, which is
	// the point of exposing both.
	if (ProgressState == EGNLoadingProgressState::NoSource)
	{
		return 0.0f;
	}
	return LastReportedProgress;
}

FText UGNLoadingScreen::GetPercentText() const
{
	// ⛔ EMPTY UNLESS THERE IS A REAL SOURCE. This is the honesty rule at the
	// largest size on the screen, and it is stated here rather than inferred from
	// the bar because they are different widgets and only this one is the number a
	// player would quote back.
	//
	// Note the check is HasRealProgressSource() and NOT the state. The state can
	// be Complete while the handle has been released - AdvancePhase drops it - and
	// in that case there is genuinely nothing to report, so the number goes away
	// rather than lingering at a stale 100%. A number that outlives its source is
	// the exact failure this class exists to prevent, and the bar gets it right for
	// free (its percent is recomputed from the same condition in ApplyState) while
	// a cached FText would not.
	if (!HasRealProgressSource())
	{
		return FText::GetEmpty();
	}
	// The engine's own number, formatted by the platform so it stays localised -
	// FText::AsPercent rather than a "%d%%" format, because that is what carries
	// the locale's decimal separator. No interpolation of anything invented.
	return FText::AsPercent(LastReportedProgress);
}

FText UGNLoadingScreen::GetStatusText() const
{
	// The SENTENCES live in the free function so a test can walk all three
	// without constructing a widget, and so the no-digit property is checkable on
	// every sentence rather than on one instance of one of them. The progress
	// argument it used to take is GONE - the number moved to GetPercentText, and
	// that is what makes this line a constant width.
	return GNLoadingTextForStatus(ProgressState, GNLoadingPrivate::ResolveLanguage(this));
}

// ===========================================================================
// THE END OF THE LOAD - a hold, and the only reason to take the screen down
// ===========================================================================

void UGNLoadingScreen::SetMinimumDwellSeconds(float InSeconds)
{
	// Negative is meaningless and clamped rather than stored: a negative hold
	// would make GNLoadingDwellRemaining's "past the dwell" branch the DEFAULT
	// state, so a caller passing -1 would silently get no hold at all and read
	// that as working.
	MinimumDwellSeconds = FMath::Max(0.0f, InSeconds);
}

void UGNLoadingScreen::AdvanceDwell(float InDeltaSeconds)
{
	// SecondsInState is the ONLY clock the dwell reads, and it is advanced here
	// whether or not anything is loading. A dwell measured from "when we started
	// being Complete" rather than "how long has the widget existed" is what makes
	// it a hold on the COMPLETION and not on the screen's age: a screen shown
	// for ten seconds and then handed an already-resident package owes the player
	// a full hold, because they watched ten seconds of nothing happen.
	//
	// A negative delta cannot subtract from the clock. Slate hands this the real
	// frame delta which is never negative, but AdvanceDwell is public so a test
	// can call it, and a clock that runs backwards on a negative argument would
	// make the dwell un-monotone for no reason.
	SecondsInState += FMath::Max(0.0f, InDeltaSeconds);
}

float UGNLoadingScreen::GetCompletionDwellRemaining() const
{
	// The engine's completion, then the pure arithmetic. It reads ProgressState
	// rather than a cached flag: a caller asking "may I dismiss" wants to know
	// what the engine says NOW. The clock starts when Complete is entered (see
	// SetProgressState), so the remainder is a hold on the completion rather than
	// on the load's duration.
	return GNLoadingDwellRemaining(ProgressState == EGNLoadingProgressState::Complete,
		SecondsInState, MinimumDwellSeconds);
}

bool UGNLoadingScreen::CanDismissNow() const
{
	// TWO ARMS, and both are load-bearing.
	//
	// THE COMPLETION ARM makes it impossible to dismiss a screen mid-load: while
	// the engine still reports streaming, this is false no matter what the dwell
	// says, so a caller cannot tear the screen down over a loaded area and leave
	// the player looking at a frozen world. It is also the AAA defect the brief
	// names - a screen that vanishes on the frame the bar fills reads as a
	// stutter, because "it ended" and "something broke" arrive as the same event.
	//
	// ⛔ THE REFUSAL ARM, and it is a fix rather than a convenience. Complete is
	// refused without a real handle (SetProgressState), so a screen whose
	// BeginLoadForArea() returned false - a null path, or no AssetManager - can
	// NEVER satisfy the completion arm, and that refusal is a reachable, documented
	// outcome rather than a thought experiment. Without this arm the state the
	// class calls honest, "no load in flight", is permanently non-dismissible, and
	// a flow that follows the header's wiring recipe soft-locks the moment it is
	// finally wired up. The screen has been ASKED and the answer was no, so it owes
	// the same minimum dwell and nothing more.
	//
	// A screen that was never asked for a load satisfies neither arm: there is no
	// flow that owns it and nothing it could be waiting for.
	//
	// ⛔ AND IT IS NOT A SELF-DESTRUCT. This function does not remove the screen,
	// and nothing in this class calls RemoveFromParent. Teardown belongs to
	// whoever owns the flow; a widget that removed itself would be guessing at its
	// own lifetime, and this screen's contract is that it is safe to construct and
	// never call.
	const bool bCompleteAndHeld =
		(ProgressState == EGNLoadingProgressState::Complete)
		&& (GetCompletionDwellRemaining() <= 0.0f);
	// SecondsInState is reset by BeginLoadForArea (cpp:1514) and by AdvancePhase
	// (cpp:1621), and AdvanceDwell clamps a negative delta to zero (cpp:1867), so
	// the refusal arm inherits a live, monotone clock with no new timing.
	const bool bRefusedAndHeld =
		(ProgressState == EGNLoadingProgressState::NoSource)
		&& bLoadAttempted
		&& (SecondsInState >= FMath::Max(0.0f, MinimumDwellSeconds));
	return bCompleteAndHeld || bRefusedAndHeld;
}

// ===========================================================================
// THE ATMOSPHERE - and the switch that turns it off
// ===========================================================================

void UGNLoadingScreen::SetReducedMotion(bool bInReducedMotion)
{
	// Applied IMMEDIATELY, not on the next tick. A settings toggle that waits for
	// a frame is a settings toggle that appears broken on the one screen where a
	// player is most likely to hit it while the screen is already up.
	bReducedMotion = bInReducedMotion;
	ApplyAtmosphere();
}

bool UGNLoadingScreen::IsAtmosphereAnimated() const
{
	// ⛔ THE CVAR CANNOT UNDO THE FLAG AND THE FLAG CANNOT UNDO THE CVAR, so this
	// is an OR and not an override. A cvar is a global the player set once; a
	// per-screen flag is what a settings row set for THIS screen. Treating the
	// cvar as a default the flag replaces would mean a player who turned motion
	// off globally got it back on every time a menu set the per-screen flag -
	// which is the exact "silently ignored" failure the project's toggle
	// scoreboard already records once.
	//
	// The inverse asymmetry is deliberate and is the accessible direction: only
	// reduced motion can be forced on from outside, never motion turned ON by a
	// cvar over a player's explicit reduced-motion choice. A cvar CAN force
	// reduction (that is its default-0 case too, since 0 = animate) and the
	// BlueprintCallable setter is the one that can be bound to a settings row.
	if (bReducedMotion)
	{
		return false;
	}
	// ⛔ THE ADDRESS OF THE STATIC, NOT `.Get()`. CVarReducedMotion is a
	// `static TAutoConsoleVariable<int32>` OBJECT (line 49), not a pointer to one,
	// and TAutoConsoleVariable has no Get() - it IS the accessor. The pointer is
	// typed as the CONCRETE class on purpose: in a normal build TAutoConsoleVariable
	// derives from FAutoConsoleObject (IConsoleManager.h:1969, the `#if !NO_CVARS`
	// branch), NOT from IConsoleVariable - the IConsoleVariable-derived definition
	// at :2134 is the NO_CVARS variant, and naming that type here would not compile.
	const TAutoConsoleVariable<int32>* const CVar = &GNLoadingCVar::CVarReducedMotion;
	// Reduced motion is the SAFE direction when the cvar cannot be read - a screen
	// that draws a still frame is better than one that reads a null as "animate".
	return (CVar == nullptr) ? false : (CVar->GetValueOnGameThread() == 0);
}

int32 UGNLoadingScreen::GetAtmosphereWidgetCount() const
{
	// The two arrays together, but VALID entries only. RainSlots is a weak array
	// (see the field's declaration), so a count of Num() would keep reporting
	// streaks after the tree tore them down, and a test asserting "22" would keep
	// passing against a screen with none. Counting live entries makes the number
	// falsifiable in the direction that matters.
	//
	// The two arrays together, because a test wants to know whether the atmosphere
	// EXISTS, not which part of it does - and a rain field without a pool and a
	// pool without rain are both broken screens.
	int32 Count = 0;
	for (const TObjectPtr<UBorder>& Ring : PoolRings)
	{
		if (Ring != nullptr)
		{
			++Count;
		}
	}
	// BOTH rain arrays, and the intersection rather than either alone. A streak
	// whose box exists but whose slot was dropped is half a streak - it would be
	// in no panel, so invisible - and counting either array on its own would let
	// that read as a complete field. Requiring both is the only count that means
	// "drawn".
	for (int32 Streak = 0; Streak < RainSlots.Num(); ++Streak)
	{
		if (RainSlots[Streak].IsValid() && RainWidgets.IsValidIndex(Streak)
			&& RainWidgets[Streak].IsValid())
		{
			++Count;
		}
	}
	return Count;
}

void UGNLoadingScreen::AdvanceAtmosphere(float InDeltaSeconds)
{
	// ⛔ NOTHING HERE CAN TOUCH LastReportedProgress.
	//
	// That is not a convention in this function, it is the whole reason the
	// function is separate from AdvanceDwell and separate from PollProgress. The
	// file's central claim is that the only writer of the displayed number is
	// ApplyReportedProgress, and the strongest way to keep that claim true is
	// that the atmosphere cannot reach the field at all. A single careless
	// LastReportedProgress += here would reintroduce exactly the creeping bar this
	// class was written against, and it would be invisible in every other test.
	//
	// So: the clock, and the clock only.
	AtmospherePhase += FMath::Max(0.0f, InDeltaSeconds);
}

void UGNLoadingScreen::ApplyAtmosphere()
{
	// Called from BuildTree, from SetReducedMotion, and from NativeTick's animated
	// branch. The tick call is what makes the pool's sway animate; the visibility
	// writes are idempotent, so being called per frame costs nothing. The rain's
	// per-frame POSITION still lives in NativeTick - this function owns visibility
	// and the pool's brightness, and neither is a position.

	if (RainSlots.Num() == 0 || RainSpeeds.Num() == 0 || RainLengths.Num() == 0)
	{
		return;
	}

	const bool bAnimate = IsAtmosphereAnimated();
	for (int32 Streak = 0; Streak < RainSlots.Num(); ++Streak)
	{
		// ⛔ NOT NAMED `Slot`. UWidget has a member called Slot
		// (`TObjectPtr<UPanelSlot> Slot`, Widget.h:264) and this class derives from
		// it, so a local `Slot` HIDES an inherited member - which this project
		// compiles as an error (C4458), correctly.
		UCanvasPanelSlot* const RainSlot = RainSlots[Streak].Get();
		if (RainSlot == nullptr)
		{
			continue;
		}

		// ⛔ THE VISIBILITY CALLS THE WIDGET, NOT THE SLOT. UCanvasPanelSlot has NO
		// SetVisibility - verified: grepping the whole of CanvasPanelSlot.h for
		// "Visibility" returns nothing, and UPanelSlot (the base, PanelSlot.h) has
		// none either. Visibility lives on UWidget (Widget.h:586 GetVisibility and
		// :590 SetVisibility), and a canvas slot is not a widget.
		//
		// So the WIDGET is what carries it, and the slot is what moves. That is why
		// the rain needs BOTH pointers and why they are not interchangeable: the
		// slot is for position and the widget is for visibility. Writing
		// RainSlot->SetVisibility here would not compile - which is worth knowing
		// because the "obvious" version of this function is exactly that, and it
		// fails loudly rather than silently, so it is only the cheaper half of the
		// story this comment is telling.
		UWidget* const Widget = RainWidgets[Streak].Get();
		if (Widget == nullptr)
		{
			continue;
		}

		if (!bAnimate)
		{
			// COLLAPSED, NOT PAUSED. A frozen streak is a 1px line hanging in
			// mid-air with nothing above or below it, which reads as a stuck
			// particle rather than as stillness. Hiding them is what "reduced
			// motion" looks like when the motion is purely decorative; the light
			// pool stays because a static pool is a lighting decision, not motion.
			//
			// Collapsed and not Hidden, because these are canvas children with an
			// explicit slot size - Hidden would leave a 1x74 empty layout rect in
			// the panel for no reason.
			//
			// Unconditional rather than checked: SetVisibility early-outs when the
			// value is unchanged, so there is no cost to being idempotent here, and
			// the checked form would need a second enum comparison to save nothing.
			Widget->SetVisibility(ESlateVisibility::Collapsed);
			continue;
		}

		Widget->SetVisibility(ESlateVisibility::Visible);

		// Not a SetPosition here - see AdvanceAtmosphere's note and the comment on
		// this class's tick. This function's job is only the visibility state.
	}

	// The pool's own drift: a slow sway of the wash's brightness. Present because
	// a perfectly static light reads as a background gradient and a breathing one
	// reads as a lamp. Small on purpose - the multiplier moves brightness by at
	// most 0.7%, and it is applied to the BORDER's colour. ⛔ The ring slots are
	// NOT moved; the old comment here said they were, and no slot is touched.
	if (PoolRings.Num() > 0)
	{
		const float Sway = IsAtmosphereAnimated() ? ComputePoolSway(AtmospherePhase) : 0.0f;
		for (int32 Ring = 0; Ring < PoolRings.Num(); ++Ring)
		{
			// The rings are children of their own USizeBoxes, so there is no slot
			// to move here without re-fetching it; the sway is applied to the
			// BORDER's colour instead, as a warm-up of the tint. A sub-1%
			// brightness change on a 2.44:1 wash is invisible as a flicker and is
			// what stops the pool looking like a printed gradient.
			// ⛔ AND IT CANNOT TOUCH THE BAR. GNLoadingPrivate::Pool is the only
			// colour named on this line; LastReportedProgress does not exist in
			// this function's scope as anything but a field it does not write.
			if (UBorder* const RingBorder = PoolRings[Ring])
			{
				const float Brightness = 1.0f + Sway * (0.004f - 0.0004f * Ring);
				RingBorder->SetBrushColor(GNLoadingPrivate::Pool * Brightness);
			}
		}
	}
}

float UGNLoadingScreen::ComputePoolSway(float InPhase) const
{
	// A PURE function of the phase, so the sway is reproducible for the render
	// gate the same way the rain is: same phase in, same brightness out, on any
	// machine and at any frame rate. One sine term, no state, no accumulation -
	// the second term is the reason a lamp flickers rather than breathes.
	return FMath::Sin(InPhase * 0.20944f) * 0.7f
		+ FMath::Sin(InPhase * 0.83776f) * 0.3f;
}

void UGNLoadingScreen::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	// The clocks, first, so that a screen that spends its whole tick deciding it
	// has nothing to do still ages correctly. Both take a clamped non-negative
	// delta internally; see AdvanceDwell and AdvanceAtmosphere for why.
	AdvanceDwell(InDeltaTime);
	AdvanceAtmosphere(InDeltaTime);

	// THE RAIN, AND ONLY WHEN IT IS ANIMATING.
	//
	// ⛔ THE WRAP IS WHAT MAKES IT A FIELD RATHER THAN A ONE-OFF. Each streak's y
	// is a FRACTION of the viewport height, so the fall speed scales with the
	// resolution and a streak wraps from the bottom of a 4K frame exactly when it
	// would wrap on a 1080p one. The x is NOT rewritten - it is fixed by the
	// deterministic generator at build time and never changes, which is what
	// keeps the field stable while it falls.
	//
	// Reduced motion skips this entirely. That is the whole mechanism: no writes,
	// no movement, and ApplyAtmosphere has already collapsed the widgets so there
	// is nothing to see even if this ran.
	if (IsAtmosphereAnimated())
	{
		// THE SWAY, EVERY FRAME. ApplyAtmosphere's visibility writes are
		// idempotent, so calling it here also absorbs a motion-flag flip on the
		// same frame; the reason the call exists is the pool's brightness, which
		// otherwise only ever gets the phase-0 sample from BuildTree.
		ApplyAtmosphere();

		const UWorld* const World = GetWorld();
		// ⛔ NOT `World->GetViewport()`. UWorld has no such accessor - the only
		// viewport-shaped member on it is `UGameViewportClient* GetGameViewport()`
		// (World.h:2810). The chain that exists is World -> GameViewportClient ->
		// FSceneViewport, and UGameViewportClient exposes exactly the step this
		// wants: `GetViewportSize(FVector2D&)` (GameViewportClient.h:376).
		//
		// ⛔ AND GetViewportSize WRITES NOTHING WHEN THERE IS NO VIEWPORT. Its body
		// is `if (Viewport != NULL) { out.X = ...; out.Y = ...; }` with no else
		// (GameViewportClient.cpp:1397-1404) - so an unseeded FVector2D comes back
		// as (0,0) rather than as an error, and a 0 span would make
		// FMath::Fmod below a divide. Hence the fallback is PRE-SEEDED and only
		// overwritten with a usable size, which also covers the 1280x720 the
		// original code defaulted to.
		FVector2D ViewportSize(1280.0f, 720.0f);
		if (const UGameViewportClient* const ViewportClient =
				(World != nullptr) ? World->GetGameViewport() : nullptr)
		{
			FVector2D Measured(0.0f, 0.0f);
			ViewportClient->GetViewportSize(Measured);
			if (Measured.X > 0.0f && Measured.Y > 0.0f)
			{
				ViewportSize = Measured;
			}
		}
		const float ViewportHeight = static_cast<float>(ViewportSize.Y);
		// The fall distance is the whole viewport, so the wrap is invisible: a
		// streak that leaves the bottom reappears at the top of the SAME column.
		const float Span = FMath::Max(1.0f, ViewportHeight);

		for (int32 Streak = 0;
			Streak < RainSlots.Num() && Streak < RainSpeeds.Num();
			++Streak)
		{
			// A weak pointer, so it is dereferenced and re-nulled rather than
			// compared - see the field's declaration for why this array is weak
			// and PoolRings is not. Named RainSlot, not Slot, for the reason given
			// in ApplyAtmosphere: UWidget::Slot is inherited (Widget.h:264).
			UCanvasPanelSlot* const RainSlot = RainSlots[Streak].Get();
			if (RainSlot == nullptr)
			{
				continue;
			}
			// Phase is the SUM, and the modulo is taken on the sum, so the position
			// is a pure function of (phase, this streak's speed) and therefore
			// reproducible: advancing 3.5s then 0.5s lands where advancing 4.0s
			// did. A frame-rate-dependent accumulation would not, and an
			// unreproducible atmosphere makes the render gate a coin flip.
			// ⛔ BOTH TERMS ARE IN PIXELS. RainSpeeds are viewport FRACTIONS per
			// second and RainTop is a viewport FRACTION, so each is multiplied by
			// the Span - the speed term used to be missing its Span, which made a
			// streak travel 0.02..0.08 px/s and never cross the frame.
			const float Travel = FMath::Fmod(
				AtmospherePhase * RainSpeeds[Streak] * Span + GNLoadingPrivate::RainTop * Span,
				Span);
			const FVector2D Position = RainSlot->GetPosition();
			RainSlot->SetPosition(FVector2D(Position.X, Travel));
		}
	}

	// Poll, and let PollProgress decide whether there is anything to read. There
	// is no time accumulation here and no interpolation of the target value: a
	// bar that eases toward its number is a bar showing a number the engine never
	// reported, and on a slow load that gap is exactly when a player looks away
	// and comes back to a bar that has moved while nothing finished.
	PollProgress();
}
