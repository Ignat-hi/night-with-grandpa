// GNMenuStyle.h -- the brush factory, and the role -> palette mapping.
//
// ===========================================================================
// WHY THIS FILE EXISTS AT ALL, AND WHY IT IS NO LONGER A PALETTE
// ===========================================================================
// It was one, and it was a SECOND one, which is the failure the project has
// already paid for twice. Measured 2026-12-06: `FGNMenuStyle` has ZERO
// PRODUCTION consumers. Every reference is in Tests/GNMenuButtonAnimTests.cpp
// (:1492, :1507, :1518, :1544, :1551, :1570, :1582); `RuleBrush`,
// `ButtonStyle`, `ApplyToButton`, `ApplyToBorder` and `ApplyToText` have zero
// call sites anywhere. The project has 0 WidgetBlueprint assets (measured:
// nothing under Content/ matches *Widget*.uasset), so nothing can hold a
// reference to its enums either.
//
// Meanwhile the LIVE palette is `FGNMenuButtonPalette`
// (GNMenuButtonAnim.h:320-395), which is what UGNMenuRowWidget actually paints
// from - see GNMenuWidget.cpp:276-293 for the row's brushes and :1991-2010 for
// the animated read. And the live type scale is `FGNMenuTypeScale`
// (GNMenuWidget.h:179).
//
// ⛔ TWO COMPETING SOURCES FOR ONE SCREEN IS THE DEFECT, NOT A STYLE CHOICE. The
// two did not even agree on the rows: this file's RowFill(Normal) was
// sRGB #0D0F13 and FGNMenuButtonPalette::Slab is a colour twenty times darker in
// linear light. A title set in this file's colour at the layout lane's size is a
// third combination that nobody chose.
//
// THE RESOLUTION, AND WHY DELETION IS NOT DONE HERE
// ==================================================
// Deleting the file would break Tests/GNMenuButtonAnimTests.cpp, which is not
// this lane's to edit, and it would NOT survive the generator:
// `_staging/build/author_ui_style.py` rewrites both files unconditionally
// (emit_cpp, :604-641, `open(path, "w")` at :636) with the PRE-REWRITE template
// — opaque FromSRGB(0x24,0x28,0x30) backdrop at :480, literal RowFill/Text at
// :491-513, and the deleted FontSize/EGNMenuFontSize API at :469-470/:515-525.
// It has no --check guard. Running it would revert every derivation below, and
// its generated .cpp says "edit the palette there ... then re-run". ⛔ DO NOT.
// Both the tests and the generator belong to other lanes; a deletion waits for
// them and is recorded as deferred, not silently done.
//
// So the palette MOVES OUT instead. Every colour below is DERIVED from
// FGNMenuButtonPalette, by name. (That is the claim this file can support; the
// old "there is exactly one set of numbers and this one is it" was rhetoric —
// the live palette is the anim header.)
//
//   RowFill(Normal)    ->  Palette.Slab            RowFill(Hovered)  -> Palette.SlabHovered
//   RowFill(Pressed)   ->  Palette.SlabPressed     RowFill(Disabled) -> Palette.SlabDisabled
//   Text(Title)        ->  Palette.Title           Text(Label)       -> Palette.Label
//   Text(Value)        ->  Palette.Value           Text(LabelDisabled) -> Palette.LabelDisabled
//
// WHAT SURVIVES, BECAUSE IT IS LOAD-BEARING
// =========================================
// The brush factory, and the root cause recorded below it. The brush fact is not
// a style preference: it is why a tint cannot recolour a default UButton, it cost
// a whole wave to find, and if it is lost the next person re-adds
// `Style.Normal.TintColor` and watches it silently do nothing again.
//
// ===========================================================================
// ROOT CAUSE: WHY A TINT CANNOT RECOLOUR A DEFAULT UButton
// ===========================================================================
// A UButton's default FButtonStyle does NOT have plain tinted brushes. Its
// Normal / Hovered / Pressed brushes are FSlateRoundedBoxBrush objects created
// at SlateCore/Private/Styling/UMGCoreStyle.cpp:407 with FUMGColor::Secondary,
// and the FSlateBrush base constructor receives that colour as its TintColor
// argument (SlateCore/Public/Brushes/SlateRoundedBoxBrush.h:188-194) while the
// outline is put into OutlineSettings (same file, :201). FUMGColor::Secondary is
// FLinearColor(0.495466, ...) -- SlateCore/Private/Styling/UMGCoreStyle.cpp:66.
//
// Those brushes are installed as the UButton default at
// Runtime/UMG/Private/Components/Button.cpp:26 (runtime) and :33 (editor), sourced
// via SlateCore/Private/Styling/DefaultStyleCache.cpp:25-26 and :79-80.
//
// SButton::OnPaint draws with a pure multiply chain --
// Slate/Private/Widgets/Input/SButton.cpp:182-189, and specifically :188:
//
//     BrushResource->GetTint(InWidgetStyle)
//         * InWidgetStyle.GetColorAndOpacityTint()
//         * GetBorderBackgroundColor().GetColor(InWidgetStyle)
//
// Every factor multiplies, so a tint can only DARKEN what the brush already
// carries. ⛔ AND THE MEASURED SLAB IS BRIGHTER THAN THE TINT EVER ASKED FOR: the
// shipped row rendered #A1A1AB, linear 0.356, against a 0.10 tint. Multiply
// cannot brighten, so the inherited brush wins and NO TINT CAN FIX IT. Assigning
// .Normal.TintColor on an inherited default brush is not an unreliable way to
// recolour a button, it is no way at all.
//
// THE FIX: replace the brushes instead of tinting them. FSlateColorBrush
// (SlateCore/Public/Brushes/SlateColorBrush.h:12-49) is a flat box with
// DrawAs = Image, ImageType = NoImage, ResourceName = None and zero margins. It
// has no texture and no outline, so TintColor is its only colour channel and it
// cannot be overridden by an inherited resource.
//
// ⛔ Do NOT use FSlateColorBrush(const FColor&) -- SlateColorBrush.h:29-31 calls
// InColor.ReinterpretAsLinear(), which reinterprets the bytes as already-linear
// and will brighten every colour you author. Use the FLinearColor overload, or
// let FromSRGBColor do the conversion.

#pragma once

#include "CoreMinimal.h"
#include "GNMenuButtonAnim.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateTypes.h"
#include "UObject/ObjectMacros.h"
#include "GNMenuStyle.generated.h"

class UBorder;
class UButton;
class UTextBlock;

/**
 * What a colour in this header is FOR. ⛔ There is deliberately no
 * EGNMenuFontSize any more - see the header. A role is a colour question, and
 * the size that goes with it lives in FGNMenuTypeScale (GNMenuWidget.h:179),
 * which is the only type scale any code calls.
 */
UENUM(BlueprintType)
enum class EGNMenuTextRole : uint8
{
	Title,
	Label,
	Value,
	LabelDisabled
};

/** The four slab states, in the same order as EGNMenuRowVisualState's slab
 *  choices. Note it is a SELECTOR, not a colour: RowFill maps it to
 *  FGNMenuButtonPalette and holds nothing of its own. */
UENUM(BlueprintType)
enum class EGNMenuRowState : uint8
{
	Normal,
	Hovered,
	Pressed,
	Disabled
};

/** A thin adapter over FGNMenuButtonPalette, plus the brush factory.
 *
 *  Every colour here is DERIVED. Nothing in this struct is a second copy of
 *  anything, which is the entire point of the rewrite: a role that read a
 *  literal was a role that could drift away from the colour on screen. */
struct FGNMenuStyle
{
	// -- palette (derived; see the header) ---------------------------------
	/** ⛔ The backdrop is the MEASURED one, not the opaque one this file used to
	 *  return.
	 *
	 *  They were very nearly the same colour and the difference was the alpha:
	 *  this returned sRGB #242830 opaque, and UGNMenuWidget::BackdropColor
	 *  (GNMenuWidget.h:905) is (0.020, 0.020, 0.030) at alpha 0.88 - measured,
	 *  and left alone deliberately by the menu lane because a translucent
	 *  backdrop lets the scene read through it behind the panel.
	 *
	 *  ⛔ THE LIVE COPY IS `UGNMenuWidget::BackdropColor`, IN A FILE THIS LANE
	 *  DOES NOT OWN, AND THIS FUNCTION IS NOT HOW THE PAGE GETS ITS BACKDROP.
	 *  It is restated here, equal to that value, so the two cannot disagree -
	 *  and the assertion GrandpaNight.Menu.ButtonAnim.EveryReachableState-
	 *  MeetsWCAAG checks the title against it for exactly that reason. If the two
	 *  ever diverge, the page is right and this function is a stale copy: fix it
	 *  here, but believe the page. */
	static FLinearColor Backdrop();

	/** The 1px boundary. This single element is what satisfies WCAG 1.4.11: two
	 *  colours that are both darker than roughly Y = 0.05 can never reach 3:1
	 *  against each other, because (Lhi + 0.05) / (Llo + 0.05) stays at or below
	 *  2.0 while Lhi <= 0.05. A dark UI therefore CANNOT get its component
	 *  boundary from the fill and needs an explicit rule.
	 *
	 *  ⛔ RETRACTED TWICE, AND THE FIRST RETRACTION WAS THE WRONG ONE. The
	 *  original 4.76:1 was CORRECT. It was then "corrected" to 1.73:1 and
	 *  12.18:1; both are instrument errors. 1.73:1 double-linearises a value
	 *  that is already linear, and 12.18:1 computes luminance in BYTES. WCAG's
	 *  denominator floor is 0.05, so a colour of this luminance tops out at
	 *  6.76:1 against pure black — 12.18:1 cannot exist on any backdrop.
	 *
	 *  Measured (WCAG 2.x relative luminance, sRGB transfer applied to the
	 *  bytes). Rule #8A93A0 has L = 0.28809:
	 *      old opaque #242830            L = 0.02106 -> 4.758:1
	 *      live backdrop x 0.88 on black L = 0.01824 -> 4.955:1
	 *      pure black                    L = 0.00000 -> 6.762:1 (maximum)
	 *
	 *  The live backdrop is the number to quote: 4.955:1, 1.65x the 3:1 floor,
	 *  not four times it. The claim it supports — that this element carries the
	 *  boundary — SURVIVES. GrandpaNight.Menu.ButtonAnim.MenuStyleIsADerivation-
	 *  NotASecondPalette asserts only the >= 3.0 floor, so the figure exists
	 *  nowhere but a comment: keep it measured or stop quoting one. */
	static FLinearColor Rule();

	/** How thick the rule is, in pixels. Named, and exported, so a construction
	 *  that is not a UBorder can be given the same number.
	 *
	 *  ⛔ THIS IS THE RESOLUTION OF A 2px DISAGREEMENT. ApplyToBorder used to set
	 *  FMargin(1.0) as its PADDING while treating the brush as a hairline, and
	 *  the menu lane built the title rule with a USizeBox instead - so mixing
	 *  the two constructions produced a line two pixels thicker than either
	 *  alone. The rule is ONE PIXEL TALL and adds NO padding, so both
	 *  constructions produce the same one pixel and the discrepancy is arithmetic
	 *  rather than a disagreement about intent. */
	static constexpr float RuleThickness = 1.0f;

	static FLinearColor RowFill(EGNMenuRowState State);
	static FLinearColor Text(EGNMenuTextRole Role);

	// -- brushes ------------------------------------------------------------
	/** A flat, textureless box whose only colour channel is TintColor. */
	static FSlateBrush FlatBrush(const FLinearColor& InColor);
	/** The 1px boundary brush, for a UBorder wrapping the row. */
	static FSlateBrush RuleBrush();
	/** A complete button style, built from scratch. Inherits nothing. */
	static FButtonStyle ButtonStyle();

	// -- application --------------------------------------------------------
	static void ApplyToButton(UButton& Button);
	/** Gives a UBorder the one-pixel rule. ⛔ NO PADDING - see RuleThickness. */
	static void ApplyToBorder(UBorder& Border);
	/** ⛔ NO SIZE PARAMETER. The type scale that goes with a role lives in
	 *  FGNMenuTypeScale (GNMenuWidget.h:179), which is the only one any code
	 *  calls; this file's own 34/18/18/14 had zero call sites and was a second
	 *  scale on one screen. */
	static void ApplyToText(UTextBlock& Block, EGNMenuTextRole Role);
};
