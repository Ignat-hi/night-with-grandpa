// Night with Grandpa - the menu rows' look and the curve that moves it.
//
// WHY THIS IS A SEPARATE FILE
// ===========================
// Two of the three findings about the menu screen are about APPEARANCE, and both
// are arithmetic that has to be right rather than taste that has to be tuned:
//
//   1. The shipped row rendered as light engine grey (#A1A1AB measured) while the
//      code asked for #595D64. The cause was the brush, not the tint: the
//      class-default UButton style's brushes are procedurally drawn
//      FSlateRoundedBoxBrush objects filled with FUMGColor::Secondary =
//      FLinearColor(0.495466, 0.495466, 0.495466)
//      (SlateCore/Private/Styling/UMGCoreStyle.cpp:66,407), and a per-instance
//      TintColor on that did not reach the fill. The fix is a style whose brushes
//      are EXPLICIT - FSlateColorBrush, where the colour IS the value. That is a
//      fact about brushes, and it belongs in the file that builds the brushes.
//
//   2. The row label measured about 2.24:1 against the slab it actually rendered
//      on - under WCAG AA's 4.5:1. Contrast is computable in a header, testable
//      in a test, and checkable in CI. It is not a thing to eyeball.
//
// WHY THE ANIMATION IS A STRUCT AND NOT A UWidgetAnimation
// =========================================================
// UWidgetAnimation is a UPROPERTY-backed timeline that a Widget Blueprint
// authors in the details panel. This project has ZERO WidgetBlueprint assets (see
// GNMenuWidget.h:4-14), and there is no C++ API that authors a keyframe track -
// UWidgetAnimation's tracks are Blueprint-serialised, not constructible from
// script. So an animation in C++ UMG has to be a function of state and time, and
// this file is that function.
//
// WHICH TECHNIQUE, AND WHY THIS ONE
// =================================
// Per-tick exponential smoothing toward a target, plus a sine for the idle
// shimmer. Chosen over FTimerManager and over latent actions for three reasons
// that are all about this screen specifically:
//
//   * FTimerManager needs a UWorld. The menu must animate on the pause screen
//     (the world is PAUSED - timers do not tick), and the render test that is
//     this feature's only visual proof has no world at all. A timer-driven
//     animation is an animation that cannot be photographed.
//   * A latent action also needs a world, and cannot be stepped deterministically.
//   * Exponential smoothing is FRAME-RATE INDEPENDENT and REVERSIBLE from one
//     code path: hover-in and hover-out are the same lerp toward two different
//     targets, so there is no second code path to get wrong, and a dropped frame
//     slows the motion instead of teleporting it.
//
// Everything here is a PURE FUNCTION of (state, time, dt). Nothing in this file
// touches a widget, a world, or a render thread. That is what lets the same code
// be driven by NativeTick in game and stepped by hand in a test.

#pragma once

#include "CoreMinimal.h"

/** Every colour the row draws, in LINEAR light. Not sRGB, not a hex literal:
 *  FLinearColor IS linear-light, which is also exactly what WCAG's relative
 *  luminance wants, so ContrastRatio below needs no conversion and cannot get
 *  the conversion wrong. */
struct FGNMenuButtonPalette
{
	/** The slab at rest. Cold near-black, not black: pure black on a near-black
	 *  backdrop has no edge, and a row the player cannot see the extent of is a
	 *  row they will not click. */
	FLinearColor Slab			= FLinearColor(0.048f, 0.052f, 0.062f, 1.0f);
	FLinearColor SlabHovered	= FLinearColor(0.105f, 0.116f, 0.140f, 1.0f);
	FLinearColor SlabPressed	= FLinearColor(0.024f, 0.026f, 0.032f, 1.0f);
	/** A refused row still has to be READABLE - the whole reason
	 *  EGNSettingBlocker is a value and the UI supplies the sentence is that a
	 *  greyed row explains itself. So "off" is dim, never invisible. */
	FLinearColor SlabDisabled	= FLinearColor(0.030f, 0.030f, 0.034f, 1.0f);

	/** The 3px bar down the left of the row, and the hover wash behind the text.
	 *  The one saturated thing in a desaturated screen: a dried-blood red, at a
	 *  low alpha at rest so the menu already reads as deliberate rather than as
	 *  a list of engine defaults. */
	FLinearColor Accent			= FLinearColor(0.640f, 0.145f, 0.120f, 1.0f);
	/** Keyboard / gamepad focus is a DIFFERENT colour from hover on purpose: a
	 *  player driving with a pad must be able to tell "the cursor is over this"
	 *  from "this is the one I am about to press". */
	FLinearColor AccentFocus		= FLinearColor(0.780f, 0.320f, 0.150f, 1.0f);

	FLinearColor Label			= FLinearColor(0.860f, 0.845f, 0.815f, 1.0f);
	/** Blocked-row text. 5.9:1 on SlabDisabled - computed in
	 *  NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG, not asserted here,
	 *  because a number in a comment is a number nobody re-checks. A refused row
	 *  still has to be READABLE: the whole reason EGNSettingBlocker is a value
	 *  and the UI supplies the sentence is that a greyed row explains itself. */
	FLinearColor LabelDisabled	= FLinearColor(0.420f, 0.420f, 0.450f, 1.0f);
	/** The value column. Cool against the warm label, so a value reads as data
	 *  and a label reads as a name. */
	FLinearColor Value			= FLinearColor(0.620f, 0.780f, 0.920f, 1.0f);
	/** 6.3:1 on SlabDisabled. Same reasoning as LabelDisabled: a blocked setting
	 *  still shows its value, so its value column has to stay legible. */
	FLinearColor ValueDisabled	= FLinearColor(0.400f, 0.460f, 0.520f, 1.0f);

	/** The page title and the hairline under it. */
	FLinearColor Title			= FLinearColor(0.870f, 0.880f, 0.910f, 1.0f);
	FLinearColor TitleRule		= FLinearColor(0.640f, 0.145f, 0.120f, 0.55f);
};

/** The animated scalars. All 0..1, all of them read by ApplyAppearance, none of
 *  them a colour - the colours are derived, so a state change can never leave a
 *  brush and a label disagreeing about what "hovered" means. */
struct FGNMenuButtonAnim
{
	/** Smoothed 0..1 toward "the pointer is over this row". */
	float Hover = 0.0f;
	/** Smoothed 0..1 toward "this row is held down". */
	float Press = 0.0f;
	/** Smoothed 0..1 toward "this row owns the keyboard/gamepad focus". */
	float Focus = 0.0f;
	/** Seconds since the row was built. Advanced by the caller, never read from
	 *  a clock in here, so a test can step it by an exact amount. */
	float Time = 0.0f;
	/** Where this row sits in the page, as a 0..1 offset into the shimmer cycle.
	 *  The menu supplies it (SetAnimPhase) so rows do not pulse in lockstep -
	 *  a menu where eight identical slabs breathe together reads as a screensaver
	 *  rather than as a menu. */
	float Phase = 0.0f;

	/** The raw, un-smoothed inputs, kept for exactly one reason: a test that
	 *  drives a hover frame by hand needs to say "hover, not pressed, not
	 *  focused" without having to guess which flag was set last. */
	bool bHoverInput = false;
	bool bPressInput = false;
	bool bFocusInput = false;
	bool bEnabled = true;

	/** What the row actually paints this frame. Six colours, derived from the
	 *  scalars, so the brush, the wash and the two labels can never disagree -
	 *  which is the failure a "set the brush here and the label there" design
	 *  walks into the first time a state gets a fourth case. */
	struct FAppearance
	{
		FLinearColor Slab;
		FLinearColor Accent;
		FLinearColor Wash;
		FLinearColor Label;
		FLinearColor Value;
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
	/** Seconds for a 0->1 move to be 63% of the way. Separate in and out rates
	 *  because a menu that eases in as fast as it eases out feels mechanical:
	 *  attack should be quicker than release, the way a real control feels. */
	inline constexpr float HoverInRate		= 1.0f / 0.11f;
	inline constexpr float HoverOutRate		= 1.0f / 0.19f;
	inline constexpr float PressInRate		= 1.0f / 0.05f;
	inline constexpr float PressOutRate		= 1.0f / 0.13f;
	inline constexpr float FocusInRate		= 1.0f / 0.14f;
	inline constexpr float FocusOutRate		= 1.0f / 0.24f;

	/** Seconds per idle breath. Slow enough to be felt rather than watched. */
	inline constexpr float ShimmerPeriod	= 3.6f;

	/** How far the breath moves the accent's alpha. */
	inline constexpr float ShimmerDepth		= 0.5f;

	/** How bright the hover wash gets, at full hover. A wash, not a fill: the
	 *  slab behind it is already dark, and a wash keeps the text's contrast
	 *  essentially unchanged while still reading as a hover. */
	inline constexpr float WashStrength		= 0.34f;

	/** How much brighter the label gets at full hover. */
	inline constexpr float LabelLift		= 0.135f;

	/** The frame-rate independent smoothing kernel.
	 *
	 *  1 - exp(-dt * Rate) rather than a fixed 0.2: the fixed form is a function
	 *  of FRAME COUNT, so the same hover takes 60 ms at 240 fps and 200 ms at 30
	 *  fps. This form is a function of TIME, which is what "subtle" means. */
	GRANDPANIGHT_API float SmoothAlpha(float Dt, float Rate);

	/** One step of the whole animation. Pure: same (Anim, inputs) in, same Anim
	 *  out, regardless of how many times it is called or from where. */
	GRANDPANIGHT_API void Step(FGNMenuButtonAnim& Anim, float Dt);

	/** The idle breath at a given time and phase, in 0..1. Deterministic in its
	 *  two arguments so a test can assert an exact value. */
	GRANDPANIGHT_API float ShimmerValue(float Time, float Phase);

	/** The resting alpha of the accent bar. Non-zero ON PURPOSE: the bar is
	 *  always there, dim, and the shimmer modulates it - which is what makes the
	 *  idle state animated instead of merely hoverable. */
	inline constexpr float AccentRestAlpha	= 0.22f;
	/** At full hover. */
	inline constexpr float AccentHoverAlpha	= 0.95f;

	GRANDPANIGHT_API FGNMenuButtonAnim::FAppearance Evaluate(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim);

	/** WCAG 2.x relative luminance contrast ratio between two LINEAR colours.
	 *
	 *  Both arguments are linear-light (they are FLinearColor), and WCAG's
	 *  formula is defined on linear-light sRGB, so there is no conversion here
	 *  and no way to get one wrong. Returns 1.0 for identical colours. */
	GRANDPANIGHT_API float ContrastRatio(const FLinearColor& A, const FLinearColor& B);
}
