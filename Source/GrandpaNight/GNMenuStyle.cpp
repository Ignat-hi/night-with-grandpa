// GNMenuStyle.cpp -- implementation of FGNMenuStyle.
//
// TWO COLOUR LITERALS USED TO LIVE HERE AND ONE IS NOW SHARED. The backdrop
// reads GNMenuButtonAnim::BackdropColor (the same constant the page's default
// member uses), and the rule is authored below as sRGB bytes because #8A93A0
// appears in no palette. Every OTHER colour is read out of
// FGNMenuButtonPalette by name. The previous version of this file carried its
// own 34/18/18/14 type scale and its own eight sRGB literals, none of which any
// code called, next to a live palette that was twenty times darker - a second
// source for one screen, which is a defect rather than a style. See
// GNMenuStyle.h for the measurement and the reasoning.

#include "GNMenuStyle.h"

#include "Brushes/SlateColorBrush.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/TextBlock.h"

// ===========================================================================
// PALETTE - all derived, none owned
// ===========================================================================

FLinearColor FGNMenuStyle::Backdrop()
{
	// THE SAME CONSTANT THE PAGE USES, not a restatement of it:
	// GNMenuButtonAnim::BackdropColor is the initialiser of
	// UGNMenuWidget::BackdropColor (GNMenuWidget.h:905), so the two cannot
	// disagree. The opaque sRGB #242830 this used to return composited to the
	// same colour with no alpha, which is not a difference you can see and is a
	// real difference to a panel: the translucent one lets the scene read
	// through behind the menu.
	return GNMenuButtonAnim::BackdropColor;
}

FLinearColor FGNMenuStyle::Rule()
{
	// sRGB #8A93A0, authored as bytes and converted, because FLinearColor IS
	// linear light and a raw float literal would be read as linear by whoever
	// copied it. The conversion is FLinearColor::FromSRGBColor,
	// Core/Public/Math/Color.h:180.
	return FLinearColor::FromSRGBColor(FColor(0x8A, 0x93, 0xA0, 255));
}

FLinearColor FGNMenuStyle::RowFill(EGNMenuRowState State)
{
	const FGNMenuButtonPalette Palette;
	switch (State)
	{
	case EGNMenuRowState::Hovered:  return Palette.SlabHovered;
	case EGNMenuRowState::Pressed:  return Palette.SlabPressed;
	case EGNMenuRowState::Disabled: return Palette.SlabDisabled;
	case EGNMenuRowState::Normal:
	default:                        return Palette.Slab;
	}
}

FLinearColor FGNMenuStyle::Text(EGNMenuTextRole Role)
{
	const FGNMenuButtonPalette Palette;
	switch (Role)
	{
	case EGNMenuTextRole::Title:         return Palette.Title;
	case EGNMenuTextRole::Value:         return Palette.Value;
	case EGNMenuTextRole::LabelDisabled: return Palette.LabelDisabled;
	case EGNMenuTextRole::Label:
	default:                             return Palette.Label;
	}
}

// ===========================================================================
// BRUSHES
//
// FSlateColorBrush, never the inherited default. See the header for the full
// root-cause chain and for why multiply cannot brighten.
// ===========================================================================

FSlateBrush FGNMenuStyle::FlatBrush(const FLinearColor& InColor)
{
	// The FLinearColor overload, deliberately. FSlateColorBrush(const FColor&)
	// calls ReinterpretAsLinear() (SlateColorBrush.h:29-31), which reads the
	// bytes as if they were already linear and brightens every colour authored.
	return FSlateColorBrush(InColor);
}

FSlateBrush FGNMenuStyle::RuleBrush() { return FSlateColorBrush(Rule()); }

FButtonStyle FGNMenuStyle::ButtonStyle()
{
	FButtonStyle Style;
	Style.SetNormal(FlatBrush(RowFill(EGNMenuRowState::Normal)));
	Style.SetHovered(FlatBrush(RowFill(EGNMenuRowState::Hovered)));
	Style.SetPressed(FlatBrush(RowFill(EGNMenuRowState::Pressed)));
	Style.SetDisabled(FlatBrush(RowFill(EGNMenuRowState::Disabled)));

	// These tints describe the CONTENT, not the box. Setting them white stops the
	// engine applying its own foreground tint on top of the text colour set by
	// ApplyToText. Not "unset": the default is cyan, and a cyan multiply on a
	// carefully chosen label would make every contrast number in GNMenuButtonAnim
	// a measurement of a colour the screen never shows.
	Style.SetNormalForeground(FSlateColor(FLinearColor::White));
	Style.SetHoveredForeground(FSlateColor(FLinearColor::White));
	Style.SetPressedForeground(FSlateColor(FLinearColor::White));
	Style.SetDisabledForeground(FSlateColor(FLinearColor::White));

	const FMargin Pad(18.0f, 8.0f, 18.0f, 8.0f);
	Style.SetNormalPadding(Pad);
	Style.SetPressedPadding(Pad);
	return Style;
}

// ===========================================================================
// APPLICATION
// ===========================================================================

void FGNMenuStyle::ApplyToButton(UButton& Button)
{
	// SetStyle, not direct .WidgetStyle access: the UPROPERTY is deprecated for
	// direct access since 5.2 (Button.h:37-40) and the setter is declared at
	// Button.h:117. UButton::SetStyle stores into WidgetStyle and forwards to the
	// slate widget at Button.cpp:140-147.
	Button.SetStyle(ButtonStyle());
}

void FGNMenuStyle::ApplyToBorder(UBorder& Border)
{
	Border.SetBrush(RuleBrush());
	// ⛔ FMargin(0), NOT FMargin(1). The rule is ONE pixel tall and this border
	// adds nothing to it. See RuleThickness for the 2px disagreement this
	// removes: this function used to make the brush a hairline AND add a pixel of
	// padding, so a row wrapped in it came out one pixel fatter than a row whose
	// rule was built with a USizeBox, and mixing the two constructions gave a line
	// two pixels thicker than either.
	Border.SetPadding(FMargin(0.0f));
	Border.SetBrushColor(FLinearColor::White);
}

// NOTE the parameter is named Block, not Text: a parameter named Text would shadow
// the Text() accessor this very function calls.
void FGNMenuStyle::ApplyToText(UTextBlock& Block, EGNMenuTextRole Role)
{
	Block.SetColorAndOpacity(FSlateColor(Text(Role)));
	// ⛔ NO SetFontSize HERE, AND ITS ABSENCE IS THE POINT. This function used to
	// take an EGNMenuFontSize and call FGNMenuStyle::FontSize, which returned
	// 34/18/18/14 - a second type scale for one screen, with zero call sites.
	// The scale that goes with a role is FGNMenuTypeScale (GNMenuWidget.h:179),
	// and it is the one the rows are actually laid out with. Setting a size here
	// would pair this file's colours with the layout lane's sizes, which is the
	// third combination nobody chose.
}
