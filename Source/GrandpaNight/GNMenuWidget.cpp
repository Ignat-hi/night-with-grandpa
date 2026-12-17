// Night with Grandpa - the menu's visual tree, built in C++.
// See GNMenuWidget.h for why this is C++ rather than a Widget Blueprint, and
// why every label is read from an enum's own UMETA(DisplayName).

#include "GNMenuWidget.h"

#include "GNAudioDirector.h"		// LogGNLog - the project's own category, for the page-change line
#include "Character/GNCharacter.h"	// AGNCharacter::ControlLegend - the controls legend's only source
#include "GNGameUserSettings.h"
#include "GNHudWidget.h"			// UGNHudWidget::ObjectiveTextForLanguage - the pause page's objective is the HUD's own string
#include "GNMenuSystem.h"
#include "GNVoiceSubsystem.h"

#include "Blueprint/WidgetTree.h"
#include "Brushes/SlateColorBrush.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "Components/ScrollBox.h"
#include "Components/ScrollBoxSlot.h"
#include "Components/SizeBoxSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/EngineTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateTypes.h"	// ETextOverflowPolicy, explicitly rather than transitively

namespace GNMenuWidgetPrivate
{
/** A row's value is read from the enum that owns the option, where one owns
	 *  it. Resolution is a packed FIntPoint, ResolutionScale and FrameRateLimit
	 *  are numbers, and VSync / RT / RR / HDROutput are booleans
	 *  (GNMenuSystem.h:256-260) -- so those render as a truthful number or an
	 *  explicit On/Off. None of them gets an invented name.
	 *
	 *  ⛔ FrameGeneration USED TO BE in the boolean list above and was WRONG:
	 *  its options are the eight EGN_FrameGenMode ordinals, so listing it here
	 *  as a boolean rendered every one of them "On"/"Off" - a player who picked
	 *  4X could not tell it from Off. It is an enum row and always was; see
	 *  IsBooleanRow below for the fix.
	 *
	 *  RETURNING nullptr IS NOT AN ERROR. It is how the non-enum rows say "draw
	 *  me as a number", and the caller handles it. It is also how a row that
	 *  SHOULD have an entry here fails: EnumText(nullptr, Value) falls through
	 *  to the bare number at the bottom of that function, and "2" is non-empty,
	 *  so every assertion that only checks for text keeps passing.
	 *
	 *  ⚠ ALL SEVEN ENUM ROWS ARE LISTED AND ALL SEVEN RESOLVE. This function is
	 *  private, so the census that keeps it honest runs through the PUBLIC
	 *  surface instead - NightWithGrandpa.Menu.Widget.
	 *  OptionColumnNamesEveryEnumRow - passes each of the seven enum-backed rows
	 *  to GNMenuTextForOption and asserts none of them renders a bare integer,
	 *  which is the failure mode this paragraph describes. A new enum row that
	 *  arrives without an entry here is therefore a red test, not a silent
	 *  "2" on the screen. */
	/** NULLPTR for the rows that are numbers or booleans, and for DisplayMode,
	 *  which is handled before this is ever consulted (see WindowModeText). */
	const UEnum* OptionEnumFor(EGNSettingKind Kind)
	{
		switch (Kind)
		{
		case EGNSettingKind::GlobalIllumination:	return StaticEnum<EGN_GIMode>();
		case EGNSettingKind::Reflections:			return StaticEnum<EGN_Reflections>();
		case EGNSettingKind::Shadows:				return StaticEnum<EGN_Shadows>();
		case EGNSettingKind::QualityTier:			return StaticEnum<EGN_QualityTier>();
		case EGNSettingKind::AntiAliasing:			return StaticEnum<EGN_AAMode>();
		case EGNSettingKind::FrameGeneration:		return StaticEnum<EGN_FrameGenMode>();
		case EGNSettingKind::Reflex:				return StaticEnum<EGN_ReflexMode>();
		case EGNSettingKind::SubtitleScale:		return StaticEnum<EGN_SubtitleScale>();
		case EGNSettingKind::Difficulty:			return StaticEnum<EGNDifficulty>();
		default:									return nullptr;
		}
	}

/** True for the discrete rows whose options really are 0/1 rather than an
	 *  enum - which is what the sentence this function used to carry claimed,
	 *  and what it now matches.
	 *
	 *  ⛔ FRAME GENERATION WAS HERE AND WAS A DEFECT. EGNSettingKind::FrameGeneration
	 *  has the eight EGN_FrameGenMode ordinals for options (Off / Auto / Dynamic /
	 *  2X..6X), so this function contradicted its own contract, and because the
	 *  boolean test fires BEFORE the OptionEnumFor lookup further down, FG could
	 *  never reach the entry it does have. Every one of its eight modes rendered
	 *  as either "On" or "Off": a player who selected 4X saw the same text as a
	 *  player who selected Off. Nothing asserted this - the suite never passed
	 *  FrameGeneration to GNMenuTextForOption at all.
	 *  FG is now resolved through OptionEnumFor like every other enum row, so it
	 *  renders "Off", "Auto", "Dynamic (scales to refresh rate)", "2X".."6X".
	 *  ⛔ THE TRADE WAS STATED AND HAS NOW BEEN PAID. It read: "those are
	 *  EGN_FrameGenMode's own UMETA DisplayNames and EnumText has no translation
	 *  table, so the option column is now correct-but-ENGLISH in a Russian menu,
	 *  where it was wrong-but-Russian. Localising the option column is the
	 *  remaining copy decision and it is a copy decision, not a code one." That
	 *  was honest and it left the job undone, on the grounds that FrameGeneration
	 *  and Reflex had to move together.
	 *  ✅ THEY HAVE MOVED. GNMenuOptionEnumText translates all eight
	 *  EGN_FrameGenMode values and all three EGN_ReflexMode values, and falls
	 *  back to the English DisplayName for anything it does not know - so a
	 *  missing translation degrades to correct English, never to a bare integer.
	 *  ⛔ THE SENTENCE THAT FOLLOWED IS RETRACTED. It read: "The English half of
	 *  that function is the SAME EnumText call this fall-through made, so the
	 *  English rendering is provably unchanged." That was true of the CODE and
	 *  false of the BUILD: the call read UMETA metadata, which a cook cannot see
	 *  (Enum.cpp:880-900), so the shipped English was the RAW ENTRY NAME -
	 *  "HardwareRayTracing" where the editor showed "Hardware Ray Tracing". The
	 *  English is authored per member now (GNMenuEnglishLabel /
	 *  GNMenuOptionEnglishLabel) and the fallback derives from the enum's
	 *  AUTHORED name, so editor and cook agree by construction. Read that
	 *  function before changing anything here.
	 *
	 *  ⛔ Reflex is deliberately NOT here, and must not be added. It has THREE
	 *  options and a boolean collapse would render Boost identically to On. It
	 *  gets its names from OptionEnumFor above. */
	bool IsBooleanRow(EGNSettingKind Kind)
	{
		switch (Kind)
		{
		case EGNSettingKind::VSync:
		case EGNSettingKind::HardwareRayTracing:
		case EGNSettingKind::RayReconstruction:
		case EGNSettingKind::HDROutput:
		// ⛔ NANITE IS HERE BECAUSE THE ROW IS TWO-STATE AND THE MENU SAID SO IN
		// DIGITS. DescribeSetting builds OptionValues {0,1} and calls the row "A
		// GENUINE TWO-STATE ROW" (GNMenuSystem.cpp:2173, :2214-2215), and
		// CommitRow reads it as `Value != 0` (:2450) - so there is no third state
		// for a boolean collapse to erase, which is the entire reason Reflex is
		// not here. Without this case the row fell past OptionEnumFor (nullptr for
		// Nanite) into EnumText(nullptr, Value) and printed the ORDINAL: the
		// shipped settings page read the label "Nanite" beside the value "1" in
		// English and in Russian, measured in pixels
		// (_staging\w68_prefix_nanite_row.png). That is
		// PRE-EXISTING, not caused by the English-copy fix, and it was invisible
		// to every assertion because "1" is not empty.
		case EGNSettingKind::Nanite:
			return true;
		default:
			return false;
		}
	}

	/**
	 * EWindowMode is the ONE option type in this set that is not reflected.
	 *
	 * It is a NAMESPACE holding a plain `enum Type : int`
	 * (ApplicationCore/Public/GenericPlatform/GenericWindow.h:14-27), not a
	 * UENUM, so there is no UEnum to read a DisplayName from and
	 * StaticEnum<EWindowMode>() is a compile error - "illegal use of namespace
	 * identifier in expression". So this is the one place the copy is typed by
	 * hand, and it is typed from the engine's OWN doc comments on those three
	 * values, quoted:
	 *   Fullscreen           "The window is in true fullscreen mode"
	 *   WindowedFullscreen   "has no border and takes up the entire area"
	 *   Windowed             "has a border and may not take up the entire area"
	 * The project's other copy is read from DisplayName metadata; this is not,
	 * and a reader should know that instead of assuming it was derived.
	 *
	 * The Russian variants are the engine's own comment, not a translation of the
	 * English above: "без рамки" and "во весь экран" are the two ways a Russian
	 * settings screen says these, and both are unambiguous where "полноэкранный
	 * режим" alone is not - it is used for both Fullscreen and WindowedFullscreen.
	 */
	FText WindowModeText(int32 Value, EGNMenuLanguage Language)
	{
		const bool bRu = (Language == EGNMenuLanguage::Russian);
		switch (static_cast<EWindowMode::Type>(Value))
		{
		case EWindowMode::Fullscreen:
			return bRu
				? FText::AsCultureInvariant(TEXT("Во весь экран"))
				: FText(NSLOCTEXT("GrandpaNight", "WindowFull", "Fullscreen"));
		case EWindowMode::WindowedFullscreen:
			return bRu
				? FText::AsCultureInvariant(TEXT("Без рамки"))
				: FText(NSLOCTEXT("GrandpaNight", "WindowBorderless", "Borderless Window"));
		case EWindowMode::Windowed:
			return bRu
				? FText::AsCultureInvariant(TEXT("Окно"))
				: FText(NSLOCTEXT("GrandpaNight", "Windowed", "Windowed"));
		default:
			// A mode this build does not know. Showing the number is honest;
			// guessing which mode it meant is not.
			return FText::AsNumber(static_cast<double>(Value));
		}
	}

	/** The fallback for a value that no authored table names.
	 *
	 *  ⛔ IT USED TO RETURN GetDisplayNameTextByValue, AND THAT IS THE DEFECT THIS
	 *  FILE NOW AVOIDS BY CONSTRUCTION. That metadata text exists only under
	 *  WITH_EDITOR (Enum.cpp:880-900); a cook returns the RAW ENTRY NAME
	 *  (:907). So this derives from the entry name in BOTH populations instead
	 *  of reading metadata:
	 *    * the editor and the cook therefore agree - one string, not two;
	 *    * a missing table entry becomes VISIBLE rather than silently shipped.
	 *      The drift test (NightWithGrandpa.Menu.Widget.
	 *      EnglishLabelsAgreeWithTheEnumMetadata) compares this file's labels
	 *      with the headers' UMETA text, so a member with no table entry renders
	 *      this derived form, differs from the authored metadata, and goes red.
	 *
	 *  "HardwareRayTracing" -> "Hardware Ray Tracing": readable and LOSSY - the
	 *  authored "(composite)" is not recoverable from a name - which is exactly
	 *  why no shipped row relies on this path.
	 */
	FText EnumText(const UEnum* Enum, int64 Value)
	{
		if (Enum != nullptr && Enum->IsValidEnumValue(Value))
		{
			// IsValidEnumValue rather than IsEmpty on the display text: a member
			// genuinely named "None" has the same FName as NAME_None, and an
			// ordinal outside the enum is the only case that must not be named.
			//
			// ⛔ GetAuthoredNameStringByValue, NOT GetNameByValue, and the
			// difference is one qualifier that reaches a player's screen.
			// GetNameByValue returns Names[].Key, the FULLY QUALIFIED entry
			// (Enum.cpp:356-367) - "EGN_GIMode::EGN_MAX" - and NameToDisplayString
			// turns that into "EGN GIMode:: EGN MAX". The AUTHORED name is the
			// short one: GetNameStringByIndex strips the scope unless the enum was
			// declared in the plain "enum" form (Enum.cpp:769-786), and that is
			// what the engine's own display-name fallback feeds to
			// NameToDisplayString (Enum.cpp:892-893). A UENUM enum class is not
			// the plain form, so the short name is what this must produce too.
			// Class.h:3029-3041 states the contract outright: the authored name is
			// "consistent in cooked and editor builds", which is the only property
			// this function promises.
			const FString Authored = Enum->GetAuthoredNameStringByValue(Value);
			return FText::AsCultureInvariant(FName::NameToDisplayString(Authored, false));
		}
		// No name at all: show the value. A number is honest; a guess is not.
		return FText::FromString(FString::Printf(TEXT("%lld"), Value));
	}

	/** One step for a scalar row: a tenth of its own range, at least 1. Taken
	 *  from the range UGNMenuSystem reports, which is the range the SETTINGS
	 *  class itself enforces (GNMenuSystem.h:301-306) - not a number invented
	 *  here, and not a percentage of a nominal maximum. */
	float ScalarStep(const FGNScalarSetting& Row)
	{
		const float Span = Row.MaxValue - Row.MinValue;
		return Span > 0.0f ? FMath::Max(1.0f, Span / 10.0f) : 1.0f;
	}

	/**
	 * The row's button style, with EXPLICIT brushes.
	 *
	 * ⛔ WHY THE OLD ONE - four TintColor assignments on the class-default
	 * style - PRODUCED A LIGHT GREY SLAB. The class default's brushes are
	 * procedurally drawn FSlateRoundedBoxBrush objects (SlateCore/Private/
	 * Styling/UMGCoreStyle.cpp:407) whose fill is FUMGColor::Secondary =
	 * FLinearColor(0.495466, 0.495466, 0.495466) (same file, :66) and whose
	 * foregrounds are FUMGColor::ForegroundHover = FLinearColor(0, 1, 1) - CYAN -
	 * and Foreground = 0.527115. The shipped render sampled #A1A1AB, which
	 * decodes to 0.356 linear: engine grey, and nothing like the authored
	 * (0.10, 0.11, 0.13). So a tint on that style is not a way to colour a
	 * button; the exact mechanism by which the tint failed to reach the rounded
	 * box's fill is still UNVERIFIED in this file, and the fix does not depend
	 * on knowing it.
	 *
	 * An FSlateColorBrush is the opposite kind of object: a plain image brush
	 * over a white resource whose TINT *IS* the colour. There is no procedural
	 * fill to override and no second colour to fight, so the value written here
	 * is the value that reaches the screen - and the render test samples the
	 * row's interior to prove it rather than trusting this comment.
	 *
	 * The FOREGROUNDS are set explicitly for the reason above: SButton pushes
	 * the style's foreground onto its child slot as a colour multiplier, so
	 * leaving the default in place would multiply our carefully chosen label
	 * colour by the engine's cyan and the contrast work in GNMenuButtonAnim.h
	 * would be measured against a number the screen never shows.
	 */
	FButtonStyle MakeRowButtonStyle(const FGNMenuButtonPalette& Palette, bool bRefused = false)
	{
		// A blocked row is Slate-ENABLED so its press can reach the refusal
		// animation (SButton gates OnPressed on IsEnabled, SButton.cpp:351-355).
		// It must still look dead, so every state gets the disabled slab: without
		// this a refused row would light up under the pointer while its label and
		// wash said it could not be used.
		const FLinearColor Hovered = bRefused ? Palette.SlabDisabled : Palette.SlabHovered;
		const FLinearColor Pressed = bRefused ? Palette.SlabDisabled : Palette.SlabPressed;
		const FLinearColor Normal = bRefused ? Palette.SlabDisabled : Palette.Slab;

		FButtonStyle Style;
		Style.SetNormal(FSlateColorBrush(Normal));
		Style.SetHovered(FSlateColorBrush(Hovered));
		Style.SetPressed(FSlateColorBrush(Pressed));
		Style.SetDisabled(FSlateColorBrush(Palette.SlabDisabled));
		// White, so the label and value colours this file chooses are the colours
		// the screen shows. Not "unset": the default is cyan.
		Style.SetNormalForeground(FSlateColor(FLinearColor::White));
		Style.SetHoveredForeground(FSlateColor(FLinearColor::White));
		Style.SetPressedForeground(FSlateColor(FLinearColor::White));
		Style.SetDisabledForeground(FSlateColor(FLinearColor::White));
		// The row's own padding lives on the inner slots, so the button adds none
		// of its own and the slab's edge is exactly the row's edge.
		Style.SetNormalPadding(FMargin(0.0f));
		Style.SetPressedPadding(FMargin(0.0f));
		return Style;
	}

	/**
	 * Where a row sits in the page's idle shimmer, as a 0..1 offset.
	 *
	 * The golden ratio rather than Index/Count or Index/8: dividing by a count
	 * spreads the rows evenly, which is exactly the problem - an evenly spread
	 * bank of oscillators still reads as one object pulsing. Multiplying by the
	 * reciprocal golden ratio scatters them so no two rows are ever in step and
	 * no row repeats another's phase, and FMath::Frac keeps it in 0..1 however
	 * many rows the page grows to.
	 */
	float AnimPhaseForRow(int32 Index)
	{
		// One definition of the reciprocal, next to Golden itself. A second
		// literal here meant changing GNMenuButtonAnim::Golden moved the breath
		// detune and not the row phase.
		return FMath::Frac(static_cast<float>(Index) * GNMenuButtonAnim::InvGolden);
	}

	/** The next option index a click should select: one past the current one,
	 *  wrapping, and SKIPPING the option the model refused. Cycling into a row's
	 *  own UnavailableIndex would either grey the row or silently no-op, and the
	 *  former makes the menu feel broken. */
	int32 NextSelectableOption(const FGNSettingsRow& Row)
	{
		const int32 Count = Row.OptionValues.Num();
		if (Count <= 0)
		{
			return INDEX_NONE;
		}
		// Start from 0 when nothing is selected: INDEX_NONE is a real state, and
		// clicking an unselected row should select its first usable option.
		int32 Candidate = (Row.SelectedIndex == INDEX_NONE) ? 0 : Row.SelectedIndex + 1;
		if (Candidate >= Count)
		{
			Candidate = 0;
		}
		for (int32 Step = 0; Step < Count; ++Step)
		{
			if (Candidate != Row.UnavailableIndex)
			{
				return Candidate;
			}
			Candidate = (Candidate + 1) % Count;
		}
		return INDEX_NONE;
	}
}

// ===========================================================================
// LAYOUT POLICY - functions, not a struct of numbers
// ===========================================================================
//
// WHY FUNCTIONS AND NOT MEMBERS. If Spacing() returned a struct the WIDGET and
// the TEST would read the same member, and a test that asserts what the code it
// is testing just wrote is a comment with a green line. As functions the
// production path provably calls what the test asserts on, and the test can ask
// a question about a RELATIONSHIP - which is the part worth pinning. Every
// assertion in NightWithGrandpa.Menu.Widget.TypeScaleHasHierarchy and
// SpacingIsOnAFourPixelModule is a relationship between two calls into this
// namespace, so none of them can be satisfied by editing a number here.

const FGNMenuTypeScale& GNMenuLayout::TypeScale()
{
	// Function-local static rather than a namespace-scope constant, so the
	// initialisation is on the first call and there is exactly one instance
	// whichever translation unit asks.
	static const FGNMenuTypeScale Scale;
	return Scale;
}

const FGNMenuSpacing& GNMenuLayout::Spacing()
{
	static const FGNMenuSpacing Spacing;
	return Spacing;
}

float GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand Band)
{
	switch (Band)
	{
	case EGNMenuRowBand::Primary:
		// Zero above the first thing on the page: the rule-to-rows gap already
		// separates the title block from the list, and adding to it here would
		// make the top margin depend on which band happened to be first.
		return 0.0f;
	case EGNMenuRowBand::Destructive:
		// ⛔ THE DESTRUCTIVE-ROW QUARANTINE, AND IT IS THE WHOLE OF IT.
		//
		// "Quit" and "Abandon Night" end the player's session. They were
		// rendered identically to "Play" and "Resume" - the same slab, the same
		// 55px, the same 2px of air above - so the row that ends everything was
		// exactly as easy to hit as the row that starts everything, and a player
		// moving fast does not read, they hit the muscle-memory slot.
		//
		// Four RowGaps. Enough that the eye registers a seam BEFORE it registers
		// a word, which is the only order that helps: by the time a player has
		// read "Abandon Night" the click is already theirs.
		//
		// NOT a colour. A red "Quit" is a design decision that belongs to the
		// styling lane's palette, this one is spacing, and spacing is in this
		// file. It adds no widget, so a row still counts 6.
		return Spacing().GroupGap;
	case EGNMenuRowBand::Secondary:
	default:
		return Spacing().RowGap;
	}
}

float GNMenuLayout::RowHeight()
{
	// The label's point size plus the row's own vertical inset, twice: 21 + 22 =
	// 43. The 55px measured in the 2026-09-30 render was the font's LINE BOX
	// (which includes leading this module cannot compute), and the old comment
	// here claimed 21 + 11 + 11 = 55 - which is 43. The 43 is the floor the
	// arithmetic can defend; the measured line box is why the lockup carries
	// explicit slack elsewhere.
	return static_cast<float>(TypeScale().Row) + 2.0f * Spacing().RowInsetY;
}

float GNMenuLayout::LegendLineHeight()
{
	// 24: the 18px value face plus 6px of leading, on the 4px module. A line of
	// the legend is not a row - it has no inset, no slab and no value column -
	// so it cannot borrow RowHeight's 43px (55 rendered), and a legend measured as rows would
	// over-report the page by about 280px on the one page that already scrolls.
	//
	// ? ONE METRIC FOR TWO FACES, and it is an approximation the receipt says so
	// about: the BODY is drawn at TypeScale().Value (18) and the HEADING at
	// TypeScale().Row (21). 24 is right for the body; the heading's real line box
	// is a few px taller and nothing counts it separately. The rendered frame
	// shows the page fits with room to spare (the scroll box is there for the
	// overflow it already had), so the approximation is safe in the direction it
	// errs - but do not read this number as a measurement of the heading.
	return 24.0f;
}

float GNMenuLayout::LegendSectionGap()
{
	// Four GroupGaps above the heading. The destructive band uses ONE GroupGap to
	// say "this row is not like the others"; a section is a bigger claim than a
	// row, so it gets four.
	return Spacing().GroupGap * 4.0f;
}

float GNMenuLayout::LegendBlockPad()
{
	// Under the heading and under the block: the same 8px twice, named once.
	return Spacing().GroupGap;
}

float GNMenuLayout::TextSectionHeight(int32 LineCount)
{
	// ⛔ ONE SECTION'S WHOLE CONTRIBUTION TO THE PAGE, IN ONE FUNCTION. It is
	// computed here and nowhere else because it was first written THREE times -
	// once in the section (with literal 8s), once in GetContentHeight (with a
	// literal 16 that restates those two 8s) and once in the test (a third copy
	// of the whole formula). Changing the heading's bottom padding then moved the
	// painted page and left every assertion green, which is the "a test that
	// asserts a copy" defect this file's own layout comment rejects.
	//
	// The three figures keep their Legend names: LegendSectionGap is the section
	// break, LegendLineHeight is one text line, LegendBlockPad is the padding
	// above and below. Both sections - the controls legend and the pause page's
	// objective - are that shape, so both are priced by this function.
	return LegendSectionGap()
		+ static_cast<float>(LineCount) * LegendLineHeight()
		+ 2.0f * LegendBlockPad();
}

float GNMenuLayout::PageContentHeight(int32 RowCount, const EGNMenuRowBand* Bands,
	int32 BandCount, bool bHasEyebrow, bool bHasSubtitle)
{
	// The title block, as a sum of the type scale and the module. Font metrics
	// make an exact pixel figure a fiction, so this is a FLOOR: it is the height
	// that cannot be argued with, and a page that clears it fits.
	float Height = static_cast<float>(TypeScale().Title);
	// The title slot's own bottom padding. Settings has no subtitle, so its
	// title sits against the rule at EyebrowToTitle; every page with a subtitle
	// uses TitleToSubtitle. Read from the same fields AddTextLevel is given.
	Height += bHasSubtitle ? Spacing().TitleToSubtitle : Spacing().EyebrowToTitle;
	Height += Spacing().RuleToRows;

	if (bHasEyebrow)
	{
		Height += static_cast<float>(TypeScale().Eyebrow) + Spacing().EyebrowToTitle;
	}
	if (bHasSubtitle)
	{
		Height += static_cast<float>(TypeScale().Subtitle) + Spacing().SubtitleToRule;
	}
	// The rule is a real 1px child of the column - RuleBox has a 1.0f height
	// override - and SubtitleToRule/RuleToRows are the slot paddings AROUND it,
	// not the rule itself. The old comment claimed the rule lived inside those
	// intervals and omitted this pixel (RV03 F11). 1.0f is the same number
	// RuleBox->SetHeightOverride is given at the widget site.
	Height += 1.0f;

	for (int32 Index = 0; Index < RowCount; ++Index)
	{
		Height += RowHeight();
		if (Index > 0)
		{
			// The padding ABOVE this row, and above the first row there is none -
			// which is why the loop starts the padding at one and not at zero.
			const EGNMenuRowBand Band = (Bands != nullptr && Index < BandCount)
				? Bands[Index] : EGNMenuRowBand::Secondary;
			Height += SlotTopPaddingFor(Band);
		}
	}
	return Height;
}

int32 GNMenuLayout::BandsForPage(EGNMenuPage Page, EGNMenuRowBand* Out, int32 MaxCount)
{
	// THE PAGE'S OWN GROUPING, in reading order, in one place. RebuildRows asks
	// this, and so does a test - so "the destructive row is third" is a claim
	// about the product rather than a list a test maintains in parallel and lets
	// drift. The order below is the order RebuildRows adds the rows in; if one
	// changes the other has to, and there is only one list to change.
	EGNMenuRowBand Local[5] = { EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary,
		EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary };
	int32 Count = 0;

	switch (Page)
	{
	case EGNMenuPage::MainMenu:
		// Play, Open Settings, Credits, Quit. The session-ending row is last and
		// banded. Credits sits between the two configuration-ish rows and Quit
		// rather than beside Play: it is read, not done, and a player running
		// down the list from Play should not pass a page-turner on the way to
		// the night.
		Local[0] = EGNMenuRowBand::Primary;
		Local[3] = EGNMenuRowBand::Destructive;
		Count = 4;
		break;
	case EGNMenuPage::PauseMenu:
		// Resume, Open Settings, Abandon Night. Same shape: one way forward, one
		// neutral, one way out for good.
		Local[0] = EGNMenuRowBand::Primary;
		Local[2] = EGNMenuRowBand::Destructive;
		Count = 3;
		break;
	case EGNMenuPage::Settings:
		// Every row is a setting and none of them ends anything, so the page is
		// one band. The Back row is Secondary, not Destructive: leaving the
		// settings screen is the least destructive thing a player can do there.
		Count = 1;
		break;
	case EGNMenuPage::NightResult:
		// Return to Menu, then Quit. The first is Primary because after a
		// night ends it is the only thing a player is expected to do; Quit is
		// Destructive because it closes the game, and it is last so the row a
		// tired player reaches for by reflex is not the one that exits.
		Local[0] = EGNMenuRowBand::Primary;
		Local[1] = EGNMenuRowBand::Destructive;
		Count = 2;
		break;
	case EGNMenuPage::Controls:
		// One band, like Settings and for the same reason: none of these rows
		// ends anything. Reset to Defaults is the one row that changes several
		// keys at once, and it is NOT banded Destructive because everything it
		// does is reversible from the same screen - the destructive band is for
		// a row that throws away a night or closes the game.
		Count = 1;
		break;
	case EGNMenuPage::Credits:
		// One row - Back - so one band. Nothing on this page changes anything,
		// and a gap above Back would read as a warning about leaving a page the
		// player has simply finished reading.
		Count = 1;
		break;
	}

	if (Out == nullptr)
	{
		return Count;
	}
	const int32 Copy = FMath::Min(Count, FMath::Max(0, MaxCount));
	for (int32 Index = 0; Index < Copy; ++Index)
	{
		Out[Index] = Local[Index];
	}
	return Copy;
}


// ===========================================================================
// LABELS
// ===========================================================================
//
// ⛔ TWO LAYERS, AND THE SECOND ONE IS NOT A COPY.
//
// Layer one is unchanged and is still the single source for the ENGLISH copy: the
// enum's own UMETA(DisplayName). GNMenuTextForAction(EGNMenuAction::Back) has
// never been retyped here and must not start now, because a retyped string is a
// second source that drifts (GNMenuWidget.h:38-43).
//
// Layer two is the RUSSIAN table below, and it is a TRANSLATION of layer one, not
// a second authoring of it. That is the whole reason it is allowed to exist: a
// translation is a different kind of artefact from a source, it is checked
// against the source by a test rather than by reading, and when the project grows
// a UStringTable (GNUIStatics.h:258 already has the setter) this whole table
// disappears and layer one is left untouched.
//
// The DEFAULT language for a bare call is English, and that is not a claim that
// English is the project's language. It is a claim that with no world there is
// no language to read, and inventing one is worse than admitting there isn't one.
// The WIDGET passes ResolveLanguage(), which reads the voice subsystem, and the
// voice subsystem's own default is Russian (GNVoiceSubsystem.h:223).
//
// WHY THE NVIDIA PRODUCT NAMES STAY IN LATIN. "DLSS Frame Generation" and "DLSS
// Ray Reconstruction" are NVIDIA's product names and they are not translated in
// Russian retail; a Russian player looking for the frame-generation setting
// looks for the Latin name. So the RU table does not translate them, which is
// also why the assertion in TextComesFromTheEnums that they name DLSS holds in
// BOTH languages and is not a hidden English-only row.

namespace GNMenuLocPrivate
{
	bool bHasOverride = false;
	EGNMenuLanguage Override = EGNMenuLanguage::English;

	/** The one place a translated string is allowed to live. Every entry is
	 *  reached through Translate(), which falls back to the English source when a
	 *  row has no translation - so a missing translation shows the English word
	 *  rather than an empty row, and
	 *  NightWithGrandpa.Menu.Widget.EveryMenuStringHasARussianTranslation is what
	 *  makes the fallback unreachable in practice.
	 *
	 *  ⛔ IT READS THE LANGUAGE ARGUMENT AND NOT THE STATIC OVERRIDE. An earlier
	 *  version of this function checked the override directly, which meant
	 *  GNMenuTextForAction(Action, EGNMenuLanguage::Russian) returned ENGLISH
	 *  unless the static happened to be set to Russian as well - so the
	 *  parameter was decorative for every string that goes through Translate, and
	 *  a caller that resolved the language honestly got the wrong language back.
	 *  The override belongs in ResolveLanguage(), which is the ONE place that
	 *  decides, and the parameter is how its answer travels. Two places deciding
	 *  is the bug, not the design. */
	bool WantsRussian(EGNMenuLanguage Language)
	{
		return Language == EGNMenuLanguage::Russian;
	}

	FText Translate(const FText& English, const TCHAR* Russian, EGNMenuLanguage Language)
	{
		return WantsRussian(Language)
			? FText::AsCultureInvariant(Russian) : English;
	}
}

void GNMenuLoc::SetOverride(EGNMenuLanguage Language)
{
	GNMenuLocPrivate::bHasOverride = true;
	GNMenuLocPrivate::Override = Language;
}

void GNMenuLoc::ClearOverride()
{
	GNMenuLocPrivate::bHasOverride = false;
}

bool GNMenuLoc::HasOverride()
{
	return GNMenuLocPrivate::bHasOverride;
}

EGNMenuLanguage GNMenuLoc::GetOverride()
{
	return GNMenuLocPrivate::Override;
}

FText GNMenuTextForGameTitle(EGNMenuLanguage Language)
{
	// As CultureInvariant, and this is the ONE place in the menu that must be:
	// these two strings are the product's own name in two languages at once, so
	// a missing locres translation would blank the title screen rather than fall
	// back to English. See also GNMenuTextForGameTitleSubtitle.
	if (GNMenuLocPrivate::WantsRussian(Language))
	{
		return FText::AsCultureInvariant(TEXT("Ночь с Дедом"));
	}
	return FText::AsCultureInvariant(TEXT("Night with Grandpa"));
}

FText GNMenuTextForGameTitleSubtitle(EGNMenuLanguage Language)
{
	// The OTHER language's title, so the two are never the same two words. A
	// Russian player reads «Ночь с Дедом» with "Night with Grandpa" set small
	// underneath, which is the lockup a Russian title screen for a Western name
	// uses; an English player gets the mirror image.
	if (GNMenuLocPrivate::WantsRussian(Language))
	{
		return FText::AsCultureInvariant(TEXT("Night with Grandpa"));
	}
	return FText::AsCultureInvariant(TEXT("Ночь с Дедом"));
}

FText GNMenuTextForPage(EGNMenuPage Page, EGNMenuLanguage Language, EGNMenuResult Result)
{
	const FText English = GNMenuWidgetPrivate::EnumText(StaticEnum<EGNMenuPage>(),
		static_cast<int64>(Page));
	// ⛔ THIS IS A DISPATCH ON THE PAGE, AND IT IS THE CORRECT USE OF ONE.
	//
	// The whole file is built on the rule that a row's identity is its Action and
	// never its page, because the settings page carries two kinds of row and a
	// page-keyed dispatcher could not tell them apart. That defect was a
	// DISPATCHER: a function that routed a click. This one does not route
	// anything - it picks a title, and it is total over EGNMenuPage, so there is
	// no member it can be wrong about. The rule is "a row is not identified by
	// where it sits", not "a page is not allowed to know what it is".
	switch (Page)
	{
	case EGNMenuPage::MainMenu:
		// NOT "Main Menu". A title screen that says "Main Menu" in 46px is
		// telling the player the name of the widget they are looking at, and the
		// project's own name is the one string on this screen that matters.
		return GNMenuTextForGameTitle(Language);
	case EGNMenuPage::PauseMenu:
		// The game's name, not "Paused": the pause screen is the game's name
		// with the night interrupted, and naming the game is what keeps the
		// two screens reading as one product.
		return GNMenuTextForGameTitle(Language);
	case EGNMenuPage::Settings:
		// The one page whose name IS its title. A settings screen with the
		// game's name in 46px above a list of frame-rate options is a splash
		// screen wearing a menu's clothes.
		return GNMenuLocPrivate::Translate(English, TEXT("Настройки"), Language);
	case EGNMenuPage::NightResult:
		// The title IS the outcome, so it cannot come from the enum's
		// DisplayName - "Night Result" would be the widget naming itself, which
		// is the same mistake "Main Menu" was above.
		//
		// None is not a result and must not borrow either sentence: a page
		// reached with no result is a bug upstream, and the honest thing to
		// draw is the neutral one rather than a coin flip between "you won"
		// and "you died".
		// ⛔ THE ENGLISH TEXT IS PASSED EXPLICITLY, NOT THE ENUM'S DisplayName.
		//
		// The other pages can pass `English` because their DisplayName is a
		// reasonable English title ("Main Menu" is wrong for a title screen and
		// is overridden above, but "Settings" is right). This page's DisplayName
		// is "Night Result", and using it would make BOTH outcomes read "Night
		// Result" in English while the Russian said "Ночь пережита" or "Вас
		// поймали". A player would be told which night it was and never how it
		// ended - which is the single thing this screen exists to say, and it
		// would have passed every row count and every "the title is non-empty"
		// assertion in this suite.
		switch (Result)
		{
		case EGNMenuResult::Survived:
			return GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "ResultTitleSurvived", "You Survived"),
				TEXT("Ночь пережита"), Language);
		case EGNMenuResult::Caught:
			return GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "ResultTitleCaught", "Caught"),
				TEXT("Вас поймали"), Language);
		case EGNMenuResult::None:
			break;
		}
		return GNMenuLocPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "ResultTitleUnknown", "Night Over"),
			TEXT("Ночь окончена"), Language);
	case EGNMenuPage::Controls:
		// Its own name IS its title, like Settings and unlike the two pages that
		// show the game's name: a player who opened this page is looking for the
		// controls, and the largest word on screen should be the thing they asked
		// for.
		return GNMenuLocPrivate::Translate(English, TEXT("Управление"), Language);
	case EGNMenuPage::Credits:
		// Its own name IS its title, and the ENGLISH IS PASSED EXPLICITLY for the
		// reason the comment above the label tables gives: EnumText reads
		// UMETA(DisplayName) only #if WITH_EDITOR and the raw entry name
		// otherwise. Here the two happen to agree ("Credits"), so this line is
		// the same word either way - but writing it down is what keeps that a
		// fact rather than a coincidence.
		//
		// "Титры" is the word GDD.md §10/§11 uses for the roll (GDD.md:208,
		// GDD.md:227), and it is the Russian convention for a credits screen.
		return GNMenuLocPrivate::Translate(
			FText::AsCultureInvariant(TEXT("Credits")), TEXT("Титры"), Language);
	default:
		// An unknown page from a newer build. Settings is the answer it has
		// always given, and it is still the least wrong one: a page with a
		// name is better than a blank header over a row list.
		return GNMenuLocPrivate::Translate(English, TEXT("Настройки"), Language);
	}
}

FText GNMenuTextForPaused(EGNMenuLanguage Language)
{
	// Its own function because it is not a page name, and reusing
	// GNMenuTextForPage for it is exactly how "Pause Menu" got onto the pause
	// screen in the first place. The eyebrow, not the title - see
	// UGNMenuWidget::EyebrowTextForPage.
	return GNMenuLocPrivate::Translate(
		NSLOCTEXT("GrandpaNight", "Paused", "Paused"), TEXT("Пауза"), Language);
}

// ===========================================================================
// THE CREDITS TABLE
// ===========================================================================
//
// ⛔ EVERY LINE HERE IS A MEASURED FACT ABOUT THE SHIPPED TREE, NOT DECORATION.
// docs/topic/licensing-and-provenance.md §6.1 measured the shipped tree on
// 2026-12-08: 672 `.uasset`, "0 Fab assets, 0 third-party-seller assets, 0
// attribution obligations, 0 DO-NOT-SHIP". So there is no attribution debt to
// pay here - what a credits screen owes in a tree like this is the TRUTH: the
// engine, the two CC0 sources, the MIT music model, the tools, and the one
// AI-generated image the owner ruled on. A studio name, an author, a publisher
// or a "special thanks" would each be the single invented string in the build,
// and none is written.
//
// The RegisterRow slug is the traceability half, not a label: the test asserts
// every line carries a unique non-empty one, and
// `_staging/roadmap/w19_credits_receipt.md` §2 maps each slug to the register's
// own row and its citation. A line with no register row is a line nobody
// measured, and it fails the suite rather than shipping.
//
// The wording is a PROPOSAL. GDD.md §10/§11 name the roll and specify no
// wording, so every sentence below is written from the register and flagged for
// owner sign-off in the receipt.
const TArray<FGNCreditLine>& GNMenuCreditLines()
{
	// Function-local static: one instance, initialised on first use, and the
	// initialiser is constant - so the table cannot be edited by a caller and
	// cannot drift between the page and the test.
	static const TArray<FGNCreditLine> Lines = {
		// The engine. Customary rather than EULA-required; see receipt §2.
		{ TEXT("Unreal Engine 5.9 — Epic Games"),
			TEXT("Unreal Engine 5.9 — Epic Games"),
			FName(TEXT("engine-ue59")) },
		// The two CC0 sources: surfaces from ambientCG, models and environment
		// from Poly Haven. Neither licence requires attribution; both are named
		// because the player is entitled to know what the place is made of.
		{ TEXT("Surfaces — ambientCG (CC0 1.0)"),
			TEXT("Текстуры — ambientCG (CC0 1.0)"),
			FName(TEXT("ambientcg-cc0")) },
		{ TEXT("Models and environment — Poly Haven (CC0 1.0)"),
			TEXT("Модели и окружение — Poly Haven (CC0 1.0)"),
			FName(TEXT("polyhaven-cc0")) },
		// The music model's licence is MIT, which DOES carry an attribution
		// term, so this line is doing real work rather than being polite.
		{ TEXT("Music — ACE-Step 1.5 (MIT licence)"),
			TEXT("Музыка — ACE-Step 1.5 (лицензия MIT)"),
			FName(TEXT("acestep-mit")) },
		// Own work: 49 SFX generated for the project.
		{ TEXT("Sound effects — created for this game"),
			TEXT("Звуковые эффекты — созданы для этой игры"),
			FName(TEXT("own-sfx")) },
		// Own work: the endoskeleton, the hero props and all four levels.
		{ TEXT("Character, props and levels — original work"),
			TEXT("Персонаж, реквизит и уровни — оригинальная работа"),
			FName(TEXT("own-meshes")) },
		// The tool is named, the LICENCE IS NOT CLAIMED: the 44 voice lines are
		// VoxCPM2, and the real VoxCPM2 licence is unread
		// (licensing-and-provenance.md:18-24 - the coqui/XTTS-v2 CPML verdict
		// does not apply to this model). Naming the tool is true; calling it
		// "licensed" would be a claim nobody has checked. The distribution
		// decision stays where the register put it: the owner's.
		{ TEXT("Voice — synthesised with VoxCPM2"),
			TEXT("Голос — синтезирован в VoxCPM2"),
			FName(TEXT("voxcpm2-voice")) },
		// Owner ruling #4, 2026-12-08: the face image is AI-generated, not a
		// photograph of a real person.
		{ TEXT("Grandpa's face — AI-generated image"),
			TEXT("Лицо Деда — изображение, созданное ИИ"),
			FName(TEXT("antag-ai-face")) },
		// And the negative half of the §6.1 verdict, stated as the register
		// states it: no asset-store content is in the build. This is the line
		// that would have to be deleted first if a Megascans asset ever shipped.
		{ TEXT("No asset-store content is included"),
			TEXT("Контент из магазинов ассетов не используется"),
			FName(TEXT("no-store-content")) },
	};
	return Lines;
}

// ===========================================================================
// THE ENGLISH HALF IS AUTHORED HERE NOW, AND IT USED TO BE REFLECTED. THAT RULE
// WAS TRUE IN THE EDITOR AND FALSE IN A SHIPPED BUILD.
//
// Every English label in this file used to come from
// `Enum->GetDisplayNameTextByValue(...)` (EnumText, :208), on the stated
// reasoning further down that such a table "can only ever ADD Russian" and
// "cannot make the English wrong, and cannot drift from it".
//
// The rule fails for one mechanical reason: GetDisplayNameTextByValue reads
// UMETA(DisplayName) only #if WITH_EDITOR
// (Engine\Source\Runtime\CoreUObject\Private\UObject\Enum.cpp:880-900) and
// otherwise returns THE RAW ENTRY NAME (:907). The raw name lives in the FName
// table and always ships; the DisplayName text does not.
//
// MEASURED, NOT INFERRED, in the cooked Development archive, language selected
// through Saved\GNVoice.ini:
//   _staging\w67_lang_menu_en.png      row 2 reads "OpenSettings"
//   _staging\w67_lang_settings_en.png  reads "DisplayMode", "ResolutionScale",
//                                      "FrameRateLimit", "HardwareRayTracing",
//                                      "GlobalIllumination", "AntiAliasing",
//                                      "RayReconstruction", and the blocker
//                                      suffix reads "(NotActiveOnThisDisplay)"
//   _staging\w67_lang_settings_ru.png  shows the three deliberately-delegated
//                                      NVIDIA rows as "RayReconstruction" and
//                                      "FrameGeneration" - THE SAME ROOT CAUSE,
//                                      because a delegated row returns `English`
//
// So the English is spelled out per member, exactly as the Russian already was.
// The literals are the enums' own UMETA text and are kept in step with the
// headers by NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata,
// which reads the metadata in the editor and fails on any drift.
//
// WHY NOT DERIVE IT INSTEAD: FName::NameToDisplayString("HardwareRayTracing")
// gives "Hardware Ray Tracing" and loses "(composite)", drops "DLSS" from
// "RayReconstruction", and turns "NotOnThisHardware" into "Not On This
// Hardware". Readable, but a silent rewrite of authored copy that agrees with
// neither the header nor the cook.
// ===========================================================================

static FText GNMenuEnglishLabel(EGNMenuAction Action)
{
	switch (Action)
	{
	case EGNMenuAction::Play:				return FText::AsCultureInvariant(TEXT("Play"));
	case EGNMenuAction::OpenSettings:		return FText::AsCultureInvariant(TEXT("Open Settings"));
	case EGNMenuAction::Quit:				return FText::AsCultureInvariant(TEXT("Quit"));
	case EGNMenuAction::Resume:				return FText::AsCultureInvariant(TEXT("Resume"));
	case EGNMenuAction::AbandonNight:		return FText::AsCultureInvariant(TEXT("Abandon Night"));
	case EGNMenuAction::Back:				return FText::AsCultureInvariant(TEXT("Back"));
	case EGNMenuAction::NitsCalibration:	return FText::AsCultureInvariant(TEXT("Nits Calibration"));
	case EGNMenuAction::ReturnToMenu:		return FText::AsCultureInvariant(TEXT("Return to Menu"));
	case EGNMenuAction::OpenControls:		return FText::AsCultureInvariant(TEXT("Controls"));
	// Not "Reset": the row does not reset the SCREEN or the night, it puts every
	// key back to the one the game shipped with, and "Reset" alone would read as
	// "undo everything on this page" including a rebind the player just made and
	// likes.
	case EGNMenuAction::ResetRebinds:		return FText::AsCultureInvariant(TEXT("Reset to Defaults"));
	// The noun the page is called. Not "Acknowledgements": the row opens a page
	// titled Credits, and a row that named a different thing than the page it
	// opens would read as a second destination.
	case EGNMenuAction::Credits:			return FText::AsCultureInvariant(TEXT("Credits"));
	case EGNMenuAction::None:
	default:
		// Not dead copy: None IS rendered, as the label of a row that has not
		// been configured yet.
		return FText::AsCultureInvariant(TEXT("None"));
	}
}

static FText GNMenuEnglishLabel(EGNSettingKind Kind)
{
	switch (Kind)
	{
	case EGNSettingKind::DisplayMode:			return FText::AsCultureInvariant(TEXT("Display Mode"));
	case EGNSettingKind::Resolution:			return FText::AsCultureInvariant(TEXT("Resolution"));
	case EGNSettingKind::ResolutionScale:		return FText::AsCultureInvariant(TEXT("Resolution Scale"));
	case EGNSettingKind::VSync:					return FText::AsCultureInvariant(TEXT("VSync"));
	case EGNSettingKind::FrameRateLimit:		return FText::AsCultureInvariant(TEXT("Frame Rate Limit"));
	case EGNSettingKind::QualityTier:			return FText::AsCultureInvariant(TEXT("Quality Tier"));
	case EGNSettingKind::HardwareRayTracing:	return FText::AsCultureInvariant(TEXT("Hardware Ray Tracing (composite)"));
	case EGNSettingKind::GlobalIllumination:	return FText::AsCultureInvariant(TEXT("Global Illumination"));
	case EGNSettingKind::Reflections:			return FText::AsCultureInvariant(TEXT("Reflections"));
	case EGNSettingKind::Shadows:				return FText::AsCultureInvariant(TEXT("Shadows"));
	case EGNSettingKind::AntiAliasing:			return FText::AsCultureInvariant(TEXT("Anti-Aliasing / Upscaling"));
	case EGNSettingKind::RayReconstruction:		return FText::AsCultureInvariant(TEXT("DLSS Ray Reconstruction"));
	case EGNSettingKind::FrameGeneration:		return FText::AsCultureInvariant(TEXT("DLSS Frame Generation"));
	case EGNSettingKind::HDROutput:				return FText::AsCultureInvariant(TEXT("HDR Output"));
	case EGNSettingKind::Reflex:				return FText::AsCultureInvariant(TEXT("NVIDIA Reflex"));
	case EGNSettingKind::Nanite:				return FText::AsCultureInvariant(TEXT("Nanite"));
	case EGNSettingKind::PathTracing:			return FText::AsCultureInvariant(TEXT("Path Tracing"));
	case EGNSettingKind::SubtitleScale:		return FText::AsCultureInvariant(TEXT("Subtitle Size"));
	case EGNSettingKind::Difficulty:			return FText::AsCultureInvariant(TEXT("Difficulty"));
	default:									break;
	}
	// An ordinal from a newer build that no table here names. EnumText derives a
	// readable name from the enum entry, so this degrades to something a player
	// can read rather than to "HardwareRayTracing" or to a bare integer.
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNSettingKind>(), static_cast<int64>(Kind));
}

static FText GNMenuEnglishLabel(EGNScalarKind Kind)
{
	switch (Kind)
	{
	case EGNScalarKind::HDRPaperWhiteNits:	return FText::AsCultureInvariant(TEXT("HDR Paper White (nits)"));
	case EGNScalarKind::HDRPeakNits:		return FText::AsCultureInvariant(TEXT("HDR Peak Brightness (nits)"));
	case EGNScalarKind::HDRUILevel:			return FText::AsCultureInvariant(TEXT("HDR UI Level"));
	case EGNScalarKind::MusicVolume:		return FText::AsCultureInvariant(TEXT("Music Volume (dB)"));
	case EGNScalarKind::MasterVolume:		return FText::AsCultureInvariant(TEXT("Master Volume (dB)"));
	default:								break;
	}
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNScalarKind>(), static_cast<int64>(Kind));
}

static FText GNMenuEnglishLabel(EGNSettingBlocker Blocker)
{
	switch (Blocker)
	{
	case EGNSettingBlocker::Available:				return FText::AsCultureInvariant(TEXT("Available"));
	case EGNSettingBlocker::NotOnThisHardware:		return FText::AsCultureInvariant(TEXT("Not available on this hardware"));
	case EGNSettingBlocker::NotActiveOnThisDisplay:	return FText::AsCultureInvariant(TEXT("Not active on this display"));
	case EGNSettingBlocker::QueryFailed:			return FText::AsCultureInvariant(TEXT("The platform query failed"));
	case EGNSettingBlocker::NotInThisBuild:			return FText::AsCultureInvariant(TEXT("Not available in this build"));
	default:										break;
	}
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNSettingBlocker>(), static_cast<int64>(Blocker));
}

FText GNMenuTextForAction(EGNMenuAction Action, EGNMenuLanguage Language)
{
	const FText English = GNMenuEnglishLabel(Action);

	// ⛔ EXHAUSTIVE BY CONSTRUCTION, AND THE TEST IS WHAT KEEPS IT THAT WAY.
	//
	// A switch that silently fell through would be a half-translated menu, which
	// is worse than an English one: a player sees "Играть" above "Open Settings"
	// and cannot tell whether the second one is a different menu. So every member
	// is spelled out, including None - which IS rendered, as the label of a row
	// that has not been configured yet, and leaving it out would mean the one row
	// that has no business being on screen is also the one row with no
	// translation.
	switch (Action)
	{
	case EGNMenuAction::Play:
		return GNMenuLocPrivate::Translate(English, TEXT("Играть"), Language);
	case EGNMenuAction::OpenSettings:
		return GNMenuLocPrivate::Translate(English, TEXT("Настройки"), Language);
	case EGNMenuAction::Quit:
		return GNMenuLocPrivate::Translate(English, TEXT("Выход"), Language);
	case EGNMenuAction::Resume:
		return GNMenuLocPrivate::Translate(English, TEXT("Продолжить"), Language);
	case EGNMenuAction::AbandonNight:
		// "Leave the night", not "quit": the action abandons a run in progress,
		// and a player who reads "Выход" here may believe they are closing the
		// game rather than throwing away two hours.
		return GNMenuLocPrivate::Translate(English, TEXT("Бросить ночь"), Language);
	case EGNMenuAction::Back:
		return GNMenuLocPrivate::Translate(English, TEXT("Назад"), Language);
	case EGNMenuAction::NitsCalibration:
		return GNMenuLocPrivate::Translate(English, TEXT("Калибровка нитс"), Language);
	case EGNMenuAction::ReturnToMenu:
		// "To the main menu", not "quit": the row leaves a finished night for
		// the front end, where the player can start another one. The quit word
		// here would be read as closing the game, which is the next row down on
		// exactly this page.
		return GNMenuLocPrivate::Translate(English, TEXT("В главное меню"), Language);
	case EGNMenuAction::OpenControls:
		return GNMenuLocPrivate::Translate(English, TEXT("Управление"), Language);
	case EGNMenuAction::ResetRebinds:
		return GNMenuLocPrivate::Translate(English, TEXT("Сбросить клавиши"), Language);
	case EGNMenuAction::Credits:
		// The GDD's own word for the roll: GDD.md:208 and :227 end the finale on
		// "титры".
		return GNMenuLocPrivate::Translate(English, TEXT("Титры"), Language);
	case EGNMenuAction::None:
	default:
		return GNMenuLocPrivate::Translate(English, TEXT("Нет"), Language);
	}
}

FText GNMenuTextForSetting(EGNSettingKind Kind, EGNMenuLanguage Language)
{
	const FText English = GNMenuEnglishLabel(Kind);
	if (!GNMenuLocPrivate::WantsRussian(Language))
	{
		return English;
	}
	// Settings are not on the main or pause pages - this lane is those two - but
	// leaving the settings page English-only while the two other pages are
	// bilingual would produce a game that changes language halfway through, and
	// an untranslated row would be indistinguishable from a broken one. So the
	// table is complete even where this lane's brief does not reach. The three
	// NVIDIA product-name rows are the deliberate exception, below.
	switch (Kind)
	{
	case EGNSettingKind::DisplayMode:			return FText::AsCultureInvariant(TEXT("Режим окна"));
	case EGNSettingKind::Resolution:			return FText::AsCultureInvariant(TEXT("Разрешение"));
	case EGNSettingKind::ResolutionScale:		return FText::AsCultureInvariant(TEXT("Масштаб разрешения"));
	case EGNSettingKind::VSync:					return FText::AsCultureInvariant(TEXT("Вертикальная синхронизация"));
	case EGNSettingKind::FrameRateLimit:		return FText::AsCultureInvariant(TEXT("Ограничение частоты кадров"));
	case EGNSettingKind::QualityTier:			return FText::AsCultureInvariant(TEXT("Уровень качества"));
	case EGNSettingKind::HardwareRayTracing:	return FText::AsCultureInvariant(TEXT("Трассировка лучей"));
	case EGNSettingKind::GlobalIllumination:	return FText::AsCultureInvariant(TEXT("Глобальное освещение"));
	case EGNSettingKind::Reflections:			return FText::AsCultureInvariant(TEXT("Отражения"));
	case EGNSettingKind::Shadows:				return FText::AsCultureInvariant(TEXT("Тени"));
	case EGNSettingKind::AntiAliasing:			return FText::AsCultureInvariant(TEXT("Сглаживание / Апскейл"));
	case EGNSettingKind::HDROutput:			return FText::AsCultureInvariant(TEXT("Вывод HDR"));
	// The two DLSS product names, deliberately NOT translated. See the note above
	// the table.
	case EGNSettingKind::RayReconstruction:	return English;
	case EGNSettingKind::FrameGeneration:		return English;
	// "NVIDIA Reflex" is a THIRD NVIDIA product name and follows the same rule
	// for the same reason: a player looking for the low-latency setting looks
	// for the Latin name, and NVIDIA does not translate it in Russian retail.
	// Delegating it here is also what keeps the Delegated count in
	// FGNMenuEveryStringHasARussianTranslation honest at 3 rather than 2.
	case EGNSettingKind::Reflex:				return English;
	// ⛔ THE LAST TWO ROWS, AND WHY NEITHER IS A FOURTH PRODUCT NAME.
	//
	// Nanite and PathTracing were appended to EGNSettingKind (GNMenuSystem.h:258,
	// :267) and the table above was not extended, so they fell to `default:
	// return English` and shipped UNTRANSLATED. That is a real gap and not a
	// stylistic one: the test at GNMenuWidgetTests.cpp:2422 asserts every census
	// row renders in Russian, so the pair was a live red test, and a Russian
	// player saw two English labels in an otherwise Russian page.
	//
	// The delegation rule above is deliberately NARROW - it names NVIDIA's product
	// names, and says why (a player looking for the setting looks for the Latin
	// name, and NVIDIA does not translate them in Russian retail). Neither of
	// these two is an NVIDIA product name, so neither may join that set:
	//
	//  * PathTracing is a RENDERING TECHNIQUE, not a trademark, and its own
	//    sibling one row up is already translated - HardwareRayTracing is
	//    "Трассировка лучей" at :875. Translating the parent while leaving the
	//    child Latin would be the inconsistency, not the translation.
	//  * Nanite is EPIC's, and it has no Russian word: Epic ships it Latin in
	//    every locale, so there is nothing to translate TO. Inventing a
	//    neologism for it would be worse than useless.
	//
	// ⛔ SO NANITE KEEPS ITS LATIN NAME AND GAINS A RUSSIAN GLOSS, which is the
	// same shape AntiAliasing already uses at :879 ("Сглаживание / Апскейл"):
	// the proper noun a player will search for stays findable, and the row also
	// says in Russian what the thing IS. That is a genuine translation - the
	// Russian string differs from the English one and carries Russian words, so
	// `Delegated` correctly stays at 3 and the "exactly three" count in
	// FGNMenuEveryStringHasARussianTranslation remains TRUE rather than being
	// edited to match. A row that reads "Nanite" alone in a Russian menu is
	// indistinguishable, to the player, from a row that failed to load.
	case EGNSettingKind::Nanite:
		return FText::AsCultureInvariant(TEXT("Nanite (виртуализация геометрии)"));
	case EGNSettingKind::PathTracing:
		return FText::AsCultureInvariant(TEXT("Трассировка путей"));
	// "Размер субтитров", not "Масштаб": the row's four steps are named sizes a
	// player picks by eye, not a scale factor they compute, and the option column
	// carries the percentages for anyone who wants the number.
	case EGNSettingKind::SubtitleScale:
		return FText::AsCultureInvariant(TEXT("Размер субтитров"));
	// "Сложность": the four options name themselves (Лёгкая / Обычная / Хоррор /
	// Кошмар); the row label only has to name the axis.
	case EGNSettingKind::Difficulty:
		return FText::AsCultureInvariant(TEXT("Сложность"));
	default:									return English;
	}
}

FText GNMenuTextForScalar(EGNScalarKind Kind, EGNMenuLanguage Language)
{
	const FText English = GNMenuEnglishLabel(Kind);
	if (!GNMenuLocPrivate::WantsRussian(Language))
	{
		return English;
	}
	switch (Kind)
	{
	case EGNScalarKind::HDRPaperWhiteNits:	return FText::AsCultureInvariant(TEXT("HDR: белая точка (нитс)"));
	case EGNScalarKind::HDRPeakNits:		return FText::AsCultureInvariant(TEXT("HDR: пиковая яркость (нитс)"));
	case EGNScalarKind::HDRUILevel:			return FText::AsCultureInvariant(TEXT("Уровень интерфейса HDR"));
	case EGNScalarKind::MusicVolume:			return FText::AsCultureInvariant(TEXT("Громкость музыки (дБ)"));
	case EGNScalarKind::MasterVolume:		return FText::AsCultureInvariant(TEXT("Общая громкость (дБ)"));
	default:								return English;
	}
}

FText GNMenuTextForBlocker(EGNSettingBlocker Blocker, EGNMenuLanguage Language)
{
	const FText English = GNMenuEnglishLabel(Blocker);
	if (!GNMenuLocPrivate::WantsRussian(Language))
	{
		return English;
	}
	// These four are the sentences a player reads to find out WHY a row will not
	// do what they asked, so they are the copy that most needs to be in the
	// player's language rather than in the developer's.
	switch (Blocker)
	{
	case EGNSettingBlocker::Available:				return FText::AsCultureInvariant(TEXT("Доступно"));
	case EGNSettingBlocker::NotOnThisHardware:		return FText::AsCultureInvariant(TEXT("Не поддерживается этим компьютером"));
	case EGNSettingBlocker::NotActiveOnThisDisplay:	return FText::AsCultureInvariant(TEXT("Не работает на этом дисплее"));
	case EGNSettingBlocker::QueryFailed:			return FText::AsCultureInvariant(TEXT("Не удалось опросить систему"));
	// RETRACTION: THE FIFTH ONE, which this switch did not have and the census did not check.
	// PathTracing's blocker fell to `default: return English`, so a Russian player read a
	// Russian row label beside an English reason - the half-translated shape this file exists
	// to prevent. Measured in _staging\w67_lang_settings_ru.png before this fix. Adding it
	// also closes the census hole: the blocker loop in GNMenuWidgetTests.cpp walked four of
	// the five members.
	case EGNSettingBlocker::NotInThisBuild:			return FText::AsCultureInvariant(TEXT("«Недоступно в этой сборке»"));
	default:										return English;
	}
}

/** The Russian name of an OPTION: the value column BESIDE a row's label.
 *
 *  FILE-SCOPE AND `static`, DELIBERATELY: this function is not in
 *  GNMenuWidget.h and must not be. It is one arm of GNMenuTextForOption, and a
 *  test that reached past the public function to call it would be asserting the
 *  table rather than what a player reads. Every assertion about it in
 *  GNMenuWidgetTests.cpp goes through GNMenuTextForOption instead.
 *
 *  ⛔ WHY THIS IS A SEPARATE FUNCTION AND NOT A `case` INSIDE
 *  GNMenuTextForOption. It has to be, and the reason is where the two
 *  namespaces sit: GNMenuWidgetPrivate (which owns OptionEnumFor and EnumText)
 *  opens at :34 and GNMenuLocPrivate (which owns Translate) opens at :529, so a
 *  helper inside the first namespace cannot call into the second one. A table
 *  written at :34 would have had to forward-declare Translate or reimplement it,
 *  and a second Translate is how two half-tables become one half-translated
 *  menu. So this is a file-scope function, placed after both namespaces and
 *  immediately before its only caller - the same position GNMenuTextForSetting
 *  occupies at :854.
 *
 *  ⛔ RETRACTED, AND BY MEASUREMENT RATHER THAN BY TASTE: "THE ENGLISH HALF IS
 *  READ FROM REFLECTION, NEVER RETYPED ... it cannot make the English wrong,
 *  and it cannot drift from it" WAS FALSE IN A COOK.
 *
 *  Reading the English from reflection is precisely what broke it: the metadata
 *  text is editor-only (Enum.cpp:880-900) and a cook returns the raw entry name
 *  (:907), so the `return English` at the bottom of this function shipped
 *  "LumenHW" and "RayTraced" to an English player while every editor test was
 *  green (_staging\w67_lang_settings_en.png). A shared source is not a guarantee
 *  that the shared source is CORRECT IN THE BUILD BEING SHIPPED.
 *
 *  So the English is authored in GNMenuOptionEnglishLabel above, per value, and
 *  the drift test compares it against the headers' UMETA text so the two cannot
 *  part company silently. What survives from the paragraph above, and is still
 *  the point: this table can only ever ADD Russian.
 *
 *  ⛔ THE FALLBACK IS STILL THE CONTRACT. `return English` at the bottom is
 *  reached by:
 *   1. a value GNMenuOptionEnglishLabel does not know - an ordinal written into a
 *      config by a build whose option list was longer, which
 *      FGNSettingsRow::SelectedIndex's own doc calls a real case
 *      (GNMenuSystem.h:310-315);
 *   2. any Kind that function does not name.
 *  It degrades to the name derived by EnumText - readable, never a bare entry
 *  name, never a bare integer, never an empty cell.
 */
// THE VALUE COLUMN'S ENGLISH, AUTHORED FOR THE SAME MEASURED REASON AS THE ROW
// LABELS ABOVE: UMETA(DisplayName) does not survive a cook, so
// GetDisplayNameTextByValue returns the entry name and the column reads
// "LumenHW" / "RayTraced" instead of "Lumen (Hardware RT)" / "Ray Traced (HW)".
// Both of those were read off the shipped page in _staging\w67_lang_settings_en.png.
//
// The values are the enums' own UMETA text, and
// NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata fails if a
// header's DisplayName and this table drift apart.
//
// A value this table does not know - an ordinal written into a config by a build
// whose option list was longer (GNMenuSystem.h:310-315) - falls through to
// EnumText, which now derives a readable first name rather than a bare entry
// name. It never degrades to a bare integer and never to an empty cell.
static FText GNMenuOptionEnglishLabel(EGNSettingKind Kind, int32 Value)
{
	// static_cast through uint8, not straight from int32: every one of these
	// enums is uint8-backed, and a value outside its range has to be a
	// well-defined fall-through to `default` rather than a narrowing conversion
	// whose behaviour is the compiler's choice.
	const uint8 Ordinal = static_cast<uint8>(Value);
	switch (Kind)
	{
	case EGNSettingKind::GlobalIllumination:
		switch (static_cast<EGN_GIMode>(Ordinal))
		{
		case EGN_GIMode::LumenSW:		return FText::AsCultureInvariant(TEXT("Lumen (Software)"));
		case EGN_GIMode::LumenHW:		return FText::AsCultureInvariant(TEXT("Lumen (Hardware RT)"));
		case EGN_GIMode::PathTracing:	return FText::AsCultureInvariant(TEXT("Path Tracing (Reference)"));
		default:						break;
		}
		break;
	case EGNSettingKind::Reflections:
		switch (static_cast<EGN_Reflections>(Ordinal))
		{
		case EGN_Reflections::ScreenSpace:	return FText::AsCultureInvariant(TEXT("Screen Space"));
		case EGN_Reflections::Lumen:		return FText::AsCultureInvariant(TEXT("Lumen"));
		case EGN_Reflections::RayTraced:	return FText::AsCultureInvariant(TEXT("Ray Traced (HW)"));
		default:							break;
		}
		break;
	case EGNSettingKind::Shadows:
		switch (static_cast<EGN_Shadows>(Ordinal))
		{
		case EGN_Shadows::CSM:			return FText::AsCultureInvariant(TEXT("Shadow Maps (CSM)"));
		case EGN_Shadows::VSM:			return FText::AsCultureInvariant(TEXT("Virtual Shadow Maps"));
		case EGN_Shadows::RayTraced:	return FText::AsCultureInvariant(TEXT("Ray Traced Shadows (HW)"));
		default:						break;
		}
		break;
	case EGNSettingKind::QualityTier:
		switch (static_cast<EGN_QualityTier>(Ordinal))
		{
		case EGN_QualityTier::Low:			return FText::AsCultureInvariant(TEXT("Low (No RTX Features)"));
		case EGN_QualityTier::Medium:		return FText::AsCultureInvariant(TEXT("Medium"));
		case EGN_QualityTier::High:			return FText::AsCultureInvariant(TEXT("High"));
		case EGN_QualityTier::Ultra:		return FText::AsCultureInvariant(TEXT("Ultra"));
		case EGN_QualityTier::Reference:	return FText::AsCultureInvariant(TEXT("Reference (Ampere 8 GB)"));
		default:							break;
		}
		break;
	case EGNSettingKind::AntiAliasing:
		switch (static_cast<EGN_AAMode>(Ordinal))
		{
		case EGN_AAMode::Off:				return FText::AsCultureInvariant(TEXT("Off"));
		case EGN_AAMode::TAA:				return FText::AsCultureInvariant(TEXT("TAA"));
		case EGN_AAMode::TSR:				return FText::AsCultureInvariant(TEXT("TSR"));
		case EGN_AAMode::DLSSQuality:		return FText::AsCultureInvariant(TEXT("DLSS Super Resolution"));
		case EGN_AAMode::DLSSBalanced:		return FText::AsCultureInvariant(TEXT("DLSS Super Resolution (legacy Balanced)"));
		case EGN_AAMode::DLSSPerformance:	return FText::AsCultureInvariant(TEXT("DLSS Super Resolution (legacy Performance)"));
		case EGN_AAMode::DLSSUltraPerf:		return FText::AsCultureInvariant(TEXT("DLSS Super Resolution (legacy Ultra Performance)"));
		case EGN_AAMode::DLSSUltraQuality:	return FText::AsCultureInvariant(TEXT("DLSS Super Resolution (legacy Ultra Quality)"));
		case EGN_AAMode::DLSSDLAA:			return FText::AsCultureInvariant(TEXT("DLSS Super Resolution (legacy DLAA)"));
		case EGN_AAMode::FSRQuality:		return FText::AsCultureInvariant(TEXT("FSR Quality"));
		case EGN_AAMode::FSRBalanced:		return FText::AsCultureInvariant(TEXT("FSR Balanced"));
		case EGN_AAMode::FSRPerformance:	return FText::AsCultureInvariant(TEXT("FSR Performance"));
		default:							break;
		}
		break;
	case EGNSettingKind::FrameGeneration:
		switch (static_cast<EGN_FrameGenMode>(Ordinal))
		{
		case EGN_FrameGenMode::Off:		return FText::AsCultureInvariant(TEXT("Off"));
		case EGN_FrameGenMode::Auto:	return FText::AsCultureInvariant(TEXT("Auto"));
		case EGN_FrameGenMode::Dynamic:	return FText::AsCultureInvariant(TEXT("Dynamic (scales to refresh rate)"));
		case EGN_FrameGenMode::X2:		return FText::AsCultureInvariant(TEXT("2X"));
		case EGN_FrameGenMode::X3:		return FText::AsCultureInvariant(TEXT("3X"));
		case EGN_FrameGenMode::X4:		return FText::AsCultureInvariant(TEXT("4X"));
		case EGN_FrameGenMode::X5:		return FText::AsCultureInvariant(TEXT("5X"));
		case EGN_FrameGenMode::X6:		return FText::AsCultureInvariant(TEXT("6X"));
		default:						break;
		}
		break;
	case EGNSettingKind::Reflex:
		switch (static_cast<EGN_ReflexMode>(Ordinal))
		{
		case EGN_ReflexMode::Off:	return FText::AsCultureInvariant(TEXT("Off"));
		case EGN_ReflexMode::On:	return FText::AsCultureInvariant(TEXT("On"));
		case EGN_ReflexMode::Boost:	return FText::AsCultureInvariant(TEXT("Boost"));
		default:					break;
		}
		break;
	case EGNSettingKind::SubtitleScale:
		// The percentage is DERIVED FROM the settings class's own multiplier table
		// rather than retyped, so "Large" cannot say 120% on a screen where it
		// renders at 1.45x. Reading it once per option keeps the value column
		// honest through any future change to the four steps - which is the one
		// thing a player would use to check that the setting did something.
		switch (static_cast<EGN_SubtitleScale>(Ordinal))
		{
		case EGN_SubtitleScale::Small:
			return FText::FromString(FString::Printf(TEXT("Small (%d%%)"), FMath::RoundToInt(
				UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Small) * 100.0f)));
		case EGN_SubtitleScale::Normal:
			return FText::FromString(FString::Printf(TEXT("Normal (%d%%)"), FMath::RoundToInt(
				UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Normal) * 100.0f)));
		case EGN_SubtitleScale::Large:
			return FText::FromString(FString::Printf(TEXT("Large (%d%%)"), FMath::RoundToInt(
				UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::Large) * 100.0f)));
		case EGN_SubtitleScale::ExtraLarge:
			return FText::FromString(FString::Printf(TEXT("Extra Large (%d%%)"), FMath::RoundToInt(
				UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale::ExtraLarge) * 100.0f)));
		default:					break;
		}
		break;
	case EGNSettingKind::Difficulty:
		// Authored per member to match the header's UMETA DisplayNames exactly
		// (GNDifficultyProfile.h:89-92): UMETA text does not survive a cook, and
		// OptionColumnNamesEveryEnumRow compares this table against the metadata.
		switch (static_cast<EGNDifficulty>(Ordinal))
		{
		case EGNDifficulty::Easy:		return FText::AsCultureInvariant(TEXT("Easy"));
		case EGNDifficulty::Normal:		return FText::AsCultureInvariant(TEXT("Normal (the shipped night)"));
		case EGNDifficulty::Horror:		return FText::AsCultureInvariant(TEXT("Horror"));
		case EGNDifficulty::Nightmare:	return FText::AsCultureInvariant(TEXT("Nightmare"));
		default:						break;
		}
		break;
	default:
		break;
	}
	return GNMenuWidgetPrivate::EnumText(GNMenuWidgetPrivate::OptionEnumFor(Kind), Value);
}

static FText GNMenuOptionEnumText(EGNSettingKind Kind, int32 Value, EGNMenuLanguage Language)
{
	const FText English = GNMenuOptionEnglishLabel(Kind, Value);
	if (!GNMenuLocPrivate::WantsRussian(Language))
	{
		// Not "no table entry means English" - the whole translation table is
		// unreachable in English, deliberately, so a missing Russian arm can
		// never leak into the English column.
		//
		// ⛔ "AND THE ENGLISH RENDERING CANNOT HAVE CHANGED" IS RETRACTED. It
		// was true in the EDITOR and false in a COOKED BUILD, which is the whole
		// subject of this file. English used to come from EnumText, which calls
		// GetDisplayNameTextByValue - and that reads UMETA(DisplayName) only
		// #if WITH_EDITOR (Enum.cpp:880-900), returning the RAW ENTRY NAME
		// otherwise (Enum.cpp:907). So this row printed "Dynamic (scales to
		// refresh rate)" in the editor and "Dynamic" in the package, which is
		// exactly what _staging\w68_prefix_settings_en.png shows.
		// GNMenuOptionEnglishLabel authors that UMETA text per member so the cook
		// matches the editor, and it invents nothing (GNGameUserSettings.h:245).
		// The invariant that survives is narrower and is the one worth keeping:
		// any enum GNMenuOptionEnglishLabel does not name falls to
		// EnumText(OptionEnumFor(Kind), Value) in its default arm, and THAT is
		// the old fall-through. Measured in pixels, both languages:
		// Research\w68_english_menu_receipt_2026-11-01.md.
		return English;
	}

	switch (Kind)
	{
	case EGNSettingKind::FrameGeneration:
		// EGN_FrameGenMode, all eight, because this is the row the boolean
		// collapse made a lie and therefore the row whose option column is the
		// one a player reads most often.
		//
		// static_cast through uint8, not straight from int32: EGN_FrameGenMode is
		// uint8-backed, and a value outside its range has to be a well-defined
		// fall-through to `default` rather than a narrowing conversion whose
		// behaviour is the compiler's choice.
		switch (static_cast<EGN_FrameGenMode>(static_cast<uint8>(Value)))
		{
		case EGN_FrameGenMode::Off:
			return GNMenuLocPrivate::Translate(English, TEXT("Выкл."), Language);
		case EGN_FrameGenMode::Auto:
			return GNMenuLocPrivate::Translate(English, TEXT("Авто"), Language);
		case EGN_FrameGenMode::Dynamic:
			// SHORTER THAN ITS ENGLISH SOURCE, on the reasoning WindowModeText
			// already applied to a rejected candidate: "полноэкранный режим" was rejected
			// because it meant two different modes, and a long word is worse still
			// in a value column with no width cap and no ellipsis (the value text
			// block sets AutoWrapText(false) at :1781 and no SizeBox ever wraps
			// it). "масштабируется под частоту обновления" is the accurate
			// rendering; at 18px in a right-aligned overlay slot it would share
			// the row with the label, and "по частоте обновления" carries the
			// same claim in 22 fewer characters.
			return GNMenuLocPrivate::Translate(
				English, TEXT("Динамический (по частоте обновления)"), Language);
		case EGN_FrameGenMode::X2:
		case EGN_FrameGenMode::X3:
		case EGN_FrameGenMode::X4:
		case EGN_FrameGenMode::X5:
		case EGN_FrameGenMode::X6:
			// THE SAME STRING IN BOTH LANGUAGES, DELIBERATELY, and there is a test
			// that asserts it rather than allowing it to rot: "4X" is a number and
			// a unit, the same kind of string as the "144 FPS" FrameRateLimit row,
			// and translating a multiplier would dress a measurement up as a word.
			return English;
		default:
			break;
		}
		break;
	case EGNSettingKind::Reflex:
		// EGN_ReflexMode, all three. Reflex's ROW label is English on purpose -
		// "NVIDIA Reflex" is a product name, same rule as DLSS (GNMenuWidget.cpp
		// :522-523) - and this table does not touch that. What it does is make the
		// three VALUES readable, which is what a player comparing On against Boost
		// actually has to do.
		switch (static_cast<EGN_ReflexMode>(static_cast<uint8>(Value)))
		{
		case EGN_ReflexMode::Off:
			return GNMenuLocPrivate::Translate(English, TEXT("Выкл."), Language);
		case EGN_ReflexMode::On:
			return GNMenuLocPrivate::Translate(English, TEXT("Вкл."), Language);
		case EGN_ReflexMode::Boost:
			// "Boost" STAYS LATIN, and this is the product-name rule applied to a
			// VALUE rather than to a label: it is the name NVIDIA gives the mode,
			// and a Russian player who has read about Reflex is looking for that
			// word. Translating it would make the one mode that is genuinely a
			// choice the hardest one to find.
			return English;
		default:
			break;
		}
		break;
	case EGNSettingKind::SubtitleScale:
	{
		// The word is translated; the number is READ FROM the settings class's own
		// multiplier table, in both languages, so the two columns cannot disagree
		// about what "Large" means. A Russian space before the percent sign is the
		// typographic convention this table already follows elsewhere.
		const auto PercentOf = [](EGN_SubtitleScale Step)
		{
			return FMath::RoundToInt(
				UGNGameUserSettings::GetSubtitleScaleMultiplier(Step) * 100.0f);
		};
		switch (static_cast<EGN_SubtitleScale>(static_cast<uint8>(Value)))
		{
		case EGN_SubtitleScale::Small:
			return FText::FromString(FString::Printf(TEXT("Мелкий (%d %%)"),
				PercentOf(EGN_SubtitleScale::Small)));
		case EGN_SubtitleScale::Normal:
			return FText::FromString(FString::Printf(TEXT("Обычный (%d %%)"),
				PercentOf(EGN_SubtitleScale::Normal)));
		case EGN_SubtitleScale::Large:
			return FText::FromString(FString::Printf(TEXT("Крупный (%d %%)"),
				PercentOf(EGN_SubtitleScale::Large)));
		case EGN_SubtitleScale::ExtraLarge:
			return FText::FromString(FString::Printf(TEXT("Очень крупный (%d %%)"),
				PercentOf(EGN_SubtitleScale::ExtraLarge)));
		default:
			break;
		}
		break;
	}
	case EGNSettingKind::Difficulty:
		// All four presets are translated and every Russian string differs from
		// the English, so the census branch in OptionColumnNamesEveryEnumRow
		// expects four differences like SubtitleScale.
		switch (static_cast<EGNDifficulty>(static_cast<uint8>(Value)))
		{
		case EGNDifficulty::Easy:
			return GNMenuLocPrivate::Translate(English, TEXT("Лёгкая"), Language);
		case EGNDifficulty::Normal:
			return GNMenuLocPrivate::Translate(English, TEXT("Обычная"), Language);
		case EGNDifficulty::Horror:
			return GNMenuLocPrivate::Translate(English, TEXT("Хоррор"), Language);
		case EGNDifficulty::Nightmare:
			return GNMenuLocPrivate::Translate(English, TEXT("Кошмар"), Language);
		default:
			break;
		}
		break;
	default:
		// The five option-column enums with no Russian: EGN_GIMode,
		// EGN_Reflections, EGN_Shadows, EGN_QualityTier, EGN_AAMode. They fall
		// through to the authored English, which they use in BOTH languages by
		// design (the product-name argument in the test census), so this is a
		// no-op for them and not a behaviour change.
		break;
	}
	return English;
}

FText GNMenuTextForOption(const FGNSettingsRow& Row, int32 OptionIndex, EGNMenuLanguage Language)
{
	if (!Row.OptionValues.IsValidIndex(OptionIndex))
	{
		// The honest answer for a row the model could not match, and for the
		// INDEX_NONE the model returns when the stored value is not one of the
		// options. Rendering a real option here would be a lie about state.
		return GNMenuLocPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "NoMatchingOption", "not set"), TEXT("не задано"), Language);
	}

	const int32 Value = Row.OptionValues[OptionIndex];

	switch (Row.Kind)
	{
	case EGNSettingKind::DisplayMode:
		// Handled by its own switch: EWindowMode is a namespace, not a UENUM.
		return GNMenuWidgetPrivate::WindowModeText(Value, Language);
	case EGNSettingKind::Resolution:
	{
		const FIntPoint Pixels = UGNMenuSystem::GetResolutionForValue(Value);
		return FText::FromString(FString::Printf(TEXT("%d x %d"), Pixels.X, Pixels.Y));
	}
	case EGNSettingKind::ResolutionScale:
		// A percentage, and the row's value IS the percentage: the authored steps
		// are 70/80/90/100 and GetResolutionScaleInformationEx reports the same
		// units SetResolutionScaleValueEx takes. The old line multiplied by 0.01
		// and rendered "0.7" for the 70% step.
		return FText::FromString(FString::Printf(TEXT("%d%%"), Value));
	case EGNSettingKind::FrameRateLimit:
		// 0 is the row's own "uncapped" value, not a frame rate of zero.
		return (Value <= 0)
			? GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "Uncapped", "Uncapped"), TEXT("Без ограничения"), Language)
			: FText::FromString(FString::Printf(TEXT("%d FPS"), Value));
	default:
		break;
	}

	if (GNMenuWidgetPrivate::IsBooleanRow(Row.Kind))
	{
		return (Value != 0)
			? GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "On", "On"), TEXT("Вкл."), Language)
			: GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "Off", "Off"), TEXT("Выкл."), Language);
	}

	// The last case is the enum DisplayName, which comes out of the ENGINE's
	// reflection and has no Russian translation anywhere - no locres in the
	// project (Content/Localization does not exist, measured) and no entry in
	// the row table above, because that table labels ROWS and this is the value
	// column beside them.
	//
	// ⛔ CORRECTION TO WHAT THIS COMMENT USED TO SAY, TWICE OVER, and both
	// corrections were forced by a later change rather than chosen.
	//
	// FIRST: it claimed "EveryMenuStringHasARussianTranslation knows which keys
	// fall through here" and therefore that a new fall-through had to be added
	// deliberately. That is not true of the test as written:
	// FGNMenuEveryStringHasARussianTranslation has no fall-through list at all,
	// it only walks EGNSettingKind and checks the ROW label. So the six rows -
	// GlobalIllumination, Reflections, Shadows, QualityTier, AntiAliasing,
	// FrameGeneration - plus Reflex were, and are, unchecked on the Russian side.
	//
	// SECOND, and this one changed the CODE rather than the prose: the paragraph
	// that replaced it ended by declaring the Russian option column "a copy
	// decision, not a code one" and refusing to take it because the same question
	// was open for FrameGeneration's eight names and Reflex's three. Taking them
	// together is what GNMenuOptionEnumText (immediately above) does, so this
	// call is no longer a bare EnumText: it is EnumText plus a Russian table for
	// exactly two of the seven enums.
	//
	// ⛔ "THE FIVE THAT REMAIN REACH THE IDENTICAL EnumText ... SO THEIR RENDERING
	// IS UNCHANGED" IS RETRACTED, and it was retracted by the BUILD POPULATION
	// rather than by the retype. It read: "The five that remain - GI,
	// Reflections, Shadows, QualityTier, AntiAliasing - reach the identical
	// EnumText through that function's `return English`, so their rendering is
	// unchanged." In the editor that was true. In a cook it was FALSE, because
	// EnumText's GetDisplayNameTextByValue returns the raw entry name outside
	// WITH_EDITOR (Enum.cpp:880-900 vs :907), so those five printed "LumenHW",
	// "VSM", "Reference" - the prefix frames - where the editor printed their
	// UMETA text. GNMenuOptionEnglishLabel now authors that UMETA text for all
	// five ("Lumen (Hardware RT)", "Virtual Shadow Maps", "Reference (Ampere
	// 8 GB)"), reproducing the enum's own metadata rather than inventing copy.
	// Pixels, both languages: Research\w68_english_menu_receipt_2026-11-01.md.
	//
	// ⚠ WHAT IS STILL TRUE AND STILL MATTERS: EGN_GIMode, EGN_Reflections,
	// EGN_Shadows, EGN_QualityTier and EGN_AAMode render their VALUES in English
	// in a Russian menu, and that is a KNOWN GAP rather than a fixed one. Their
	// row labels are Russian (:869-924), so those five rows are a Russian name
	// beside an English value. Four of the five are dominated by product names
	// that the same "NVIDIA product names stay Latin" rule (:522-523) already
	// keeps untranslated - Lumen, TSR, DLSS Super Resolution, FSR, VSM - so
	// translating their qualifiers would produce a MIXED string
	// ("DLSS Super Resolution (качественный)") which is worse than either. They
	// are listed by name in the test rather than by count, so the day one is
	// translated the list is what changes.
	return GNMenuOptionEnumText(Row.Kind, Value, Language);
}


// ===========================================================================
// UGNMenuRowWidget
// ===========================================================================

UGNMenuRowWidget::UGNMenuRowWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// Deliberately empty, exactly as UGNSubtitleWidget.cpp:22-28. The tick
	// contract and the initial state belong to the code below, not here.
}

void UGNMenuRowWidget::Configure(EGNMenuPage InPage, EGNMenuAction InAction,
								 EGNSettingKind InSettingKind, EGNScalarKind InScalarKind,
								 bool bInIsScalarRow, FName InRebindActionName)
{
	// The SHAPE is decided by two things, not one: the page and whether this row
	// draws a value column. Asking only about the page left a real hole - a row
	// reconfigured from the Back action to a setting kind while staying on the
	// settings page kept the command's shape and never grew a value, which is the
	// same class of defect this function exists to close, one level down. It was
	// caught by a test rather than by a player, which is the only good outcome.
	const bool bWantedValueBefore = RowWantsValueColumn();
	// Captured BEFORE the assignment. `Page != InPage` after `Page = InPage` is
	// always false - the page term the comment above advertises was dead code
	// until 2026-12-06. The value-column comparison covers today's real
	// transition, but a second shape input keyed on the page would have been
	// silently ignored.
	const bool bPageChanged = (Page != InPage);
	Page = InPage;
	Action = InAction;
	SettingKind = InSettingKind;
	ScalarKind = InScalarKind;
	bIsScalarRow = bInIsScalarRow;
	// Stated, not inferred from the page: the Controls page carries Reset and
	// Back as well as the verb rows, and only the verb rows draw a value column.
	bIsRebindRow = !InRebindActionName.IsNone();
	RebindActionName = InRebindActionName;
	const bool bShapeChanged = bPageChanged || (RowWantsValueColumn() != bWantedValueBefore);

	// ⛔ THE VALUE COLUMN IS DECIDED AT BUILD TIME, SO A TREE BUILT UNDER THE
	// WRONG SHAPE HAS TO BE TORN DOWN. Not re-flagged - torn down.
	//
	// The chain that shipped the bug, in order:
	//   1. CreateWidget -> CreateInstanceInternal -> NewWidget->Initialize()
	//      (UserWidget.cpp:2816). Initialize is INSIDE the CreateWidget call, so
	//      this all happens at the CreateWidget line in MakeRow, before Configure
	//      is ever reached - whatever MakeRow does with EnsureTree afterwards.
	//   2. UGNMenuRowWidget::Initialize calls BuildTree. Page is still the
	//      default MainMenu, so the "does this row want a value" gate reads false
	//      and no value column is constructed. WidgetTree->RootWidget is set.
	//   3. Configure arrives. Setting bTreeBuilt = false clears the FIRST guard,
	//      and BuildTree then falls into the SECOND one - the
	//      `RootWidget != nullptr` early return that exists so a future Widget
	//      Blueprint child can own the tree and win. That guard is load-bearing
	//      and is NOT relaxed here.
	//   4. The row keeps the shape it was born with: no value, and a label chosen
	//      by the WRONG branch of LabelTextForRow.
	//
	// So this function removes the root, rebuilds under the shape it has just
	// been given, and redraws. bShapeChanged gates it because rebuilding on every
	// Configure would throw away a live Slate widget for nothing, and because a
	// same-shape re-Configure is a value refresh, not a shape change.
	//
	// The guard below is the deferential one from the header: it only fires when
	// the tree WE built is there. A WBP child's root is not torn down.
	if (bShapeChanged && WidgetTree != nullptr && WidgetTree->RootWidget != nullptr
		&& Button != nullptr)
	{
		WidgetTree->RemoveWidget(WidgetTree->RootWidget);
		WidgetTree->RootWidget = nullptr;
		Button = nullptr;
		AccentBox = nullptr;
		Accent = nullptr;
		Fields = nullptr;
		HoverWash = nullptr;
		LabelText = nullptr;
		ValueText = nullptr;
	}
	bTreeBuilt = false;

	ApplyState();

	if (bShapeChanged)
	{
		// Now that the page is known, build the shape this row actually needs.
		// BuildTree ends with its own ApplyState, which would run against the
		// members that were just nulled, so the second ApplyState is the one whose
		// output survives.
		EnsureTree();
		ApplyState();
		ApplyAppearance();
	}
}

void UGNMenuRowWidget::ConfigureRebindRow(EGNMenuPage InPage, FName InActionName)
{
	// One call, no second configuration path: the kind and scalar slots carry
	// their documented sentinels (DisplayMode is the slot AddRow already passes on
	// an action row) and bIsRebindRow is what tells the row which model its value
	// comes from. A rebind row is Action == None like a setting row, so it takes
	// the same shape gate - see RowWantsValueColumn.
	Configure(InPage, EGNMenuAction::None, EGNSettingKind::DisplayMode,
		EGNScalarKind::HDRPaperWhiteNits, /*bInIsScalarRow*/ false,
		/*InRebindActionName*/ InActionName);

	// A rebind row must be able to TAKE keyboard focus: UUserWidget's
	// NativeSupportsKeyboardFocus is what SObjectWidget::SupportsKeyboardFocus
	// reports (SObjectWidget.cpp:175-182 -> UserWidget.cpp:2443-2446), and
	// HandleClicked only moves focus here when it is true. Set after Configure so
	// it survives the tree teardown, and on every configuration rather than once
	// because the flag is what the capture depends on.
	SetIsFocusable(true);
}

bool UGNMenuRowWidget::Initialize()
{
	// Trap 1 from the header: Super allocates the WidgetTree for a native class
	// and RebuildWidget reads RootWidget, so the tree is built HERE and never in
	// NativeConstruct.
	const bool bOk = Super::Initialize();
	BuildTree();
	return bOk;
}

bool UGNMenuRowWidget::EnsureTree()
{
	BuildTree();
	return (WidgetTree != nullptr) && (WidgetTree->RootWidget != nullptr);
}

UGNMenuSystem* UGNMenuRowWidget::ResolveMenu() const
{
	const UWorld* World = GetWorld();
	UGameInstance* GameInstance = (World != nullptr) ? World->GetGameInstance() : nullptr;
	return (GameInstance != nullptr) ? GameInstance->GetSubsystem<UGNMenuSystem>() : nullptr;
}

EGNMenuLanguage UGNMenuRowWidget::ResolveLanguage() const
{
	// Same three steps as the page's, in the same order, and it is worth spelling
	// out why the SUBSYSTEM rather than the page: a row is a separate object with
	// its own world lookup, and asking the page would mean a back-pointer from
	// every row to its owner, which is a cycle for a value that both can read.
	if (GNMenuLoc::HasOverride())
	{
		return GNMenuLoc::GetOverride();
	}
	if (const UWorld* World = GetWorld())
	{
		if (const UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			return (Voice->GetLanguage() == EGNAudioLanguage::English)
				? EGNMenuLanguage::English : EGNMenuLanguage::Russian;
		}
	}
	return EGNMenuLanguage::English;
}


bool UGNMenuRowWidget::RowWantsValueColumn() const
{
	// A SETTING row on the settings page. Deliberately keyed on the ACTION as
	// well as the page, and the reason is a rendering of the bug this file
	// shipped:
	//
	// The settings page is the one page that carries BOTH kinds of row - setting
	// rows (Action == None) and the single Back row (Action == Back). A gate on
	// the page alone therefore gives the Back row a value column, and the Back
	// row's SettingKind is EGNSettingKind::DisplayMode - the one kind AddRow
	// hardcodes - so the screen would render
	//
	//     Back                                Fullscreen
	//
	// on the last row. That is a visible claim that pressing Back changes the
	// display mode, which is the SAME confusion that made the row dispatch to
	// SelectSetting in the first place. Fixing the dispatch and leaving the
	// value on screen would have fixed the soft-lock and kept the lie.
	//
	// EGNMenuAction::None is the documented sentinel for "this row is not a
	// command" (GNMenuSystem.h:137-138), so reading it here is reading its
	// meaning, not working around its absence.
	if (Page == EGNMenuPage::Controls)
	{
		// The controls page is the OTHER page with two kinds of row: verb rows
		// (Action == None, and they carry a key) and Reset/Back (real actions).
		// The page test alone would give Reset and Back a key column showing the
		// DisplayMode the row was configured with - the identical defect the
		// settings page shipped, one screen over. bIsRebindRow is stated by
		// Configure from the rebind name, so there is no lookup to get wrong.
		return bIsRebindRow;
	}
	return Page == EGNMenuPage::Settings && Action == EGNMenuAction::None;
}

namespace GNMenuRowPrivate
{
	/**
	 * THE LONGEST STRING THE VALUE COLUMN CAN CURRENTLY HOLD, IN CHARACTERS.
	 *
	 * Read from the model's own output, not from taste: the longest REACHABLE
	 * value is EGN_FrameGenMode::Dynamic's Russian
	 * "Динамический (по частоте обновления)" at 36 characters. The next longest
	 * are EGN_GIMode::PathTracing's "Path Tracing (Reference)" at 24,
	 * EGN_AAMode::DLSSQuality's "DLSS Super Resolution" at 21 and
	 * EGN_Shadows' "Ray Traced Shadows (HW)" at 23.
	 *
	 * ⛔ 36 AND NOT 48, and the difference is EGN_AAMode's six legacy DLSS rows,
	 * whose DisplayNames run 35 to 48 characters ("DLSS Super Resolution (legacy
	 * Ultra Performance)" is 48). The menu NEVER offers them: the AA row reads
	 * the settings class's own filtered list rather than the raw enum
	 * (GNMenuSystem.cpp:1624-1644), and GetSelectableAAModes
	 * (GNGameUserSettings.cpp:824-847) returns Off, TAA, TSR plus one
	 * representative per plugin family. Sizing the cap from the raw enum would
	 * hand 216px of the label's band to twelve pixels of dead space.
	 *
	 * ⛔ THIS NUMBER IS THE ONE THAT WILL GO STALE, so it is not asserted
	 * anywhere by value. FGNMenuRowValueColumnCannotOverdrawItsLabel re-derives
	 * the longest length by asking GNMenuTextForOption for every REACHABLE value
	 * of all seven option enums in both languages, skipping the legacy AA rows by
	 * name for the reason above, and then asserts the cap is at least that length
	 * in pixels. A ninth option enum, or a longer Russian string, therefore turns
	 * the suite RED rather than quietly overdrawing the label - which is the same
	 * discipline the Delegated count in FGNMenuEveryStringHasARussianTranslation
	 * needed after its "four" rotted into a conflation of two lists.
	 */
	constexpr int32 ValueColumnMaxChars = 36;

	/**
	 * The value column's width cap, in pixels. THE SINGLE OWNER of that number in
	 * the whole module: both the cap on the value box and the right-hand padding
	 * that reserves the same band for the label are read from here, so the two
	 * cannot disagree.
	 *
	 * ⛔ WHY IT IS NOT IN FGNMenuSpacing, which is the project's owner for every
	 * other number on this screen (GNMenuWidget.h:191-223). Adding a member there
	 * means editing GNMenuWidget.h, which this lane does not own; and a copy of
	 * the number in the .cpp with the struct asserting a stale twin is the exact
	 * two-owner failure GNCharacter.h:409-421 describes ("a test that re-declares
	 * 0.55 and 0.75 tests its own arithmetic"). One constant, one literal, and
	 * the test reads it back OFF THE BUILT WIDGET.
	 *
	 * ⛔ WHY IT IS A CHARACTER COUNT AND NOT A MEASURED PIXEL WIDTH. This is the
	 * honest answer to "what has to be measured, and by what".
	 *
	 * A measured pixel width is NOT derivable from this project's numbers.
	 * Nothing in FGNMenuSpacing is a width in the sense this needs - BackdropX is
	 * a margin, the row insets are paddings, and AccentWidth (3) is the only true
	 * width and it is the accent bar. So the measurement has to come from the
	 * engine's font, and the instrument is
	 *
	 *     FSlateApplication::Get().GetRenderer()->GetFontMeasureService()
	 *         ->Measure(Text, FSlateFontInfo)
	 *
	 * which requires a live renderer. This project's own render tests gate on
	 * exactly that condition - GNMenuWidgetRenderTests.cpp:104,
	 * FApp::CanEverRender() - so under -nullrhi there is no font measure service
	 * and the measurement CANNOT be asserted in the suite that is green in both
	 * populations. It is therefore NOT claimed here. What must still be run, in an
	 * editor session, before this constant is trusted for the shipped fonts:
	 *
	 *     measure every value string at TypeScale().Value and every row label at
	 *     TypeScale().Row, in both languages, and confirm the widest is under the
	 *     cap. The render that settles it visually is the settings page at
	 *     1280x720 with Frame Generation set to Dynamic.
	 *
	 * What the constant below IS, is an UPPER BOUND that needs no font at all:
	 *
	 *     ValueColumnMaxChars x TypeScale().Value
	 *
	 * because no glyph in the engine's default font advances more than 1 em - the
	 * widest are 'W' at about 0.89 em and the Cyrillic Ш/Щ at about 0.77 em - so
	 * characters x 1 em x font size is a bound that neither font substitution nor
	 * a bold face can exceed. 36 x 18 = 648px.
	 *
	 * ⛔ AND 648 IS NOT A PRETTY NUMBER, which is the point. It is the smallest
	 * bound that provably cannot clip today's longest string, so the cap cannot
	 * ellipsize copy that fits, and the partition below is exact rather than
	 * approximate.
	 */
	float ValueColumnWidth()
	{
		return static_cast<float>(ValueColumnMaxChars)
			* static_cast<float>(GNMenuLayout::TypeScale().Value);
	}
}

void UGNMenuRowWidget::BuildTree()
{
	// Trap 2 from the header: idempotent, and deferential to a future WBP child.
	// And the same self-heal as UGNMenuWidget::BuildTree - a row built without
	// Initialize() has no WidgetTree, and a row with no tree is a blank line in
	// the menu that costs the player a click and reports nothing.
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
		return;
	}
	bTreeBuilt = true;

	UButton* RowButton = WidgetTree->ConstructWidget<UButton>(
		UButton::StaticClass(), TEXT("GNMenuRowButton"));
	if (RowButton == nullptr)
	{
		return;
	}
	Button = RowButton;
	RowButton->SetStyle(GNMenuWidgetPrivate::MakeRowButtonStyle(Palette));

	// The authored tree, top down:
	//
	//   GNMenuRowButton    UButton     the slab; static style, explicit brushes
	//    +- GNMenuRowFields  UOverlay
	//       +- GNMenuRowHoverWash UBorder  behind the text. ANIMATED.
	//       +- GNMenuRowAccentBox USizeBox  a 3px column, left aligned
	//          +- GNMenuRowAccent  UBorder  the bar. ANIMATED.
	//       +- GNMenuRowLabel  UTextBlock      band bounded right by the value width
	//       +- GNMenuRowValueBox USizeBox      setting rows only. A FIXED width.
	//          +- GNMenuRowValue  UTextBlock  Right-justified inside it, Ellipsis
	//
	// ⛔ WHY THE VALUE COLUMN IS A SizeBox AND THE LABEL IS NOT. The two texts are
	// SIBLINGS IN ONE OVERLAY, and an overlay gives a child no width of its own -
	// HAlign_Fill means "all of it", HAlign_Right means "your desired width, placed
	// at the right". So with both texts unbounded the row had no layout at all: each
	// text's allotted width was a function of the OTHER string's length, and whether
	// a row read correctly depended on how long its copy happened to be. The value
	// needs a fixed width to have a band to live in; the label does not, because
	// HAlign_Fill plus the value's width as right padding already bounds it. Two
	// numbers, one owner, an exact partition. The arithmetic is at
	// GNMenuRowPrivate::ValueColumnWidth and at the two slots below.
	//
	// WHY AN OVERLAY. UButton's content is ONE slot (UButtonSlot), so the label
	// and the value cannot both be direct children - the first version of this
	// file put them in and the second lost the value. An overlay stacks them, and
	// paints in the order they were added, which is why the wash is added FIRST:
	// an overlay drawn over its own text is not a wash.
	//
	// WHY THE ACCENT IS A SizeBox AND NOT A PANEL SLOT. ESlateSizeRule has exactly
	// TWO members on this engine - Automatic and Fill
	// (Components/SlateWrapperTypes.h:111-122) - and no Fixed, so there is no way
	// to ask a box panel for "3 pixels and no more". A USizeBox with a width
	// override is the only construct here whose width is a number, and an overlay
	// slot with HAlign_Left gives it exactly that width while VAlign_Fill lets it
	// run the row's full height. Both are single, checkable facts; a percentage
	// Fill in a box panel would have made the bar a percentage of the window.
	UOverlay* NewFields = WidgetTree->ConstructWidget<UOverlay>(
		UOverlay::StaticClass(), TEXT("GNMenuRowFields"));
	UBorder* NewWash = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuRowHoverWash"));
	USizeBox* NewAccentBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNMenuRowAccentBox"));
	UBorder* NewAccent = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuRowAccent"));
	if (NewFields == nullptr || NewWash == nullptr
		|| NewAccentBox == nullptr || NewAccent == nullptr)
	{
		return;
	}
	Fields = NewFields;
	HoverWash = NewWash;
	AccentBox = NewAccentBox;
	Accent = NewAccent;

	// Both borders carry a PLAIN white colour brush so that SetBrushColor is the
	// whole of their appearance and nothing procedural is in the way.
	const FSlateBrush SolidWhite = FSlateColorBrush(FLinearColor::White);
	NewAccent->SetBrush(SolidWhite);
	NewAccent->SetBrushColor(Palette.Accent);
	NewAccent->SetPadding(FMargin(0.0f));
	NewWash->SetBrush(SolidWhite);
	NewWash->SetBrushColor(FLinearColor::Transparent);

	// 3px. The gutter the bar lives in, and it is there at rest as well as on
	// hover, so the row does not shift sideways when the pointer arrives. The
	// width comes from the same spacing struct as every other number on this
	// screen, which is what makes AccentWidth one fact rather than a 3 that lives
	// in three places and is changed in one of them.
	NewAccentBox->SetWidthOverride(GNMenuLayout::Spacing().AccentWidth);
	if (USizeBoxSlot* AccentInner = Cast<USizeBoxSlot>(NewAccentBox->AddChild(NewAccent)))
	{
		AccentInner->SetHorizontalAlignment(HAlign_Fill);
		AccentInner->SetVerticalAlignment(VAlign_Fill);
	}

	if (UButtonSlot* FieldsSlot = Cast<UButtonSlot>(RowButton->AddChild(NewFields)))
	{
		FieldsSlot->SetPadding(FMargin(0.0f));
		FieldsSlot->SetHorizontalAlignment(HAlign_Fill);
		FieldsSlot->SetVerticalAlignment(VAlign_Fill);
	}
	if (UOverlaySlot* WashSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewWash)))
	{
		WashSlot->SetHorizontalAlignment(HAlign_Fill);
		WashSlot->SetVerticalAlignment(VAlign_Fill);
		WashSlot->SetPadding(FMargin(0.0f));
	}
	if (UOverlaySlot* AccentSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewAccentBox)))
	{
		AccentSlot->SetHorizontalAlignment(HAlign_Left);
		AccentSlot->SetVerticalAlignment(VAlign_Fill);
		// NO PADDING. The slot is HAlign_Left and the accent is a fixed-width
		// SizeBox, so a right padding neither moves it nor shrinks it (AlignChild
		// caps the child at Allotted - TotalMargin, and the child is already 3px).
		// The 16px gutter belongs to the LABEL's RowLabelInsetX, which is
		// AccentWidth + 16; this line used to claim the derivation while doing
		// nothing, so a change to AccentWidth would not have moved the label
		// through it (RV03 F10).
	}

	UTextBlock* NewLabel = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuRowLabel"));
	if (NewLabel != nullptr)
	{
		LabelText = NewLabel;
		NewLabel->SetJustification(ETextJustify::Left);
		NewLabel->SetAutoWrapText(false);
		// Ellipsis, and the reason is that the label's band is bounded from the
		// RIGHT by the slot padding below - which this line used to leave at 0, so
		// the label was allotted the row's entire width and its only defence
		// against the value was that it happened to be short. With AutoWrapText
		// false and the default Clip policy, a label that outgrew its band lost
		// its last glyphs mid-stroke with nothing to say so; Ellipsis says there
		// is more, and the value column keeps the space it is entitled to.
		NewLabel->SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis);
		// 21, from the scale, and NOT the 20 it was: the value column is 18, and
		// a label and its value set at the same size is a settings screen with two
		// columns of identical type and no way to tell which one is the setting's
		// name. The size difference says it before the colour does.
		NewLabel->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Row));
		NewLabel->SetColorAndOpacity(FSlateColor(Palette.Label));
		if (UOverlaySlot* LabelSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewLabel)))
		{
			LabelSlot->SetHorizontalAlignment(HAlign_Fill);
			LabelSlot->SetVerticalAlignment(VAlign_Center);
			// RowLabelInsetX, which IS AccentWidth plus the 16px gutter above. It is
			// read from the struct rather than re-added here, which is the whole
			// point of the change: the member used to be a dead number that this
			// line duplicated by hand, so the two could agree today and drift
			// apart tomorrow with the test still green over the copy. The derivation
			// itself is asserted in GNMenuWidgetTests.cpp, because "read from the
			// struct" and "actually equals AccentWidth + 16" are different claims.
			const FGNMenuSpacing& Space = GNMenuLayout::Spacing();
			// ⛔ THE RIGHT PADDING IS NOT COSMETIC AND WAS 0.0f UNTIL NOW. It is
			// the value column's width PLUS the value slot's right inset, read
			// from the same owners that cap and place the value box below, and
			// that is what turns two texts sharing one unallocated band into a
			// partition that cannot overlap:
			//
			//   row content width      W
			//   label band             [19, W - (648 + 20)] = [19, W - 668]
			//   value band             [W - 668, W - 20]
			//
			// They meet at W - 668 and do not cross, at ANY frame width. The old
			// arithmetic here was W - 667 and was WRONG: it counted RowLabelInsetX
			// twice and omitted the value slot's RowValueInsetX, so the two bands
			// overlapped by exactly 20px at every width (RV03 F4). At the 1280
			// design width (W = 1136) that is label [19, 468], value [468, 1116].
			// Before this the label was allotted all W and the value was free to
			// grow leftwards out of its HAlign_Right slot until it reached x = 0,
			// so whether a row read correctly depended entirely on how long its
			// copy happened to be - a property of the strings, not of the layout.
			//
			// ⚠ THE NARROW-FRAME LIMIT OF THIS CHOICE, stated rather than hidden:
			// the label's band goes to zero when W - 668 <= 0, i.e. below about
			// 812px of frame width, and Slate clamps a negative allotted width to
			// zero. So on a window narrower than that the LABEL disappears instead
			// of overdrawing the value. That is the right way round - a missing
			// word is legible and an overprinted one is not - and the project
			// designs at 1280x720 and above, where the band is 449px against a
			// 21px label that needs about 222px.
			LabelSlot->SetPadding(FMargin(
				Space.RowLabelInsetX, Space.RowInsetY,
				GNMenuRowPrivate::ValueColumnWidth() + Space.RowValueInsetX,
				Space.RowInsetY));
		}
	}

	// Only a SETTING row carries a value, and the value has to be inside the
	// button rather than beside it, or clicking the value would not register.
	// The gate is RowWantsValueColumn(), which is Action-aware - see its body for
	// why the Back row must not get one.
	if (RowWantsValueColumn())
	{
		UTextBlock* NewValue = WidgetTree->ConstructWidget<UTextBlock>(
			UTextBlock::StaticClass(), TEXT("GNMenuRowValue"));
		USizeBox* NewValueBox = WidgetTree->ConstructWidget<USizeBox>(
			USizeBox::StaticClass(), TEXT("GNMenuRowValueBox"));
		if (NewValue != nullptr && NewValueBox != nullptr)
		{
			ValueText = NewValue;
			NewValue->SetJustification(ETextJustify::Right);
			NewValue->SetAutoWrapText(false);
			// ⛔ THE CAP, AND WHY IT IS A SizeBox AND NOT ANYTHING ON THE TEXT.
			//
			// There is no SetMaxWidth on UTextBlock. It was checked, because
			// "set a max width on the value" is the obvious first move and it does
			// not exist: UTextBlock's own width API is GetMinDesiredWidth /
			// SetMinDesiredWidth (Engine/Source/Runtime/UMG/Public/Components/
			// TextBlock.h), and a MINIMUM cannot bound an overflow. USizeBox is
			// therefore not a preference here, it is the only construct on this
			// screen whose width is a number - which is the same argument the
			// accent bar's SizeBox makes above, for the same reason.
			//
			// WHY THIS SHAPE AND NOT THE OTHER TWO, decided once:
			//   * truncating the UMETA strings would have papered over a layout
			//     defect by deleting the copy that exposed it, and the Russian
			//     "Динамический (по частоте обновления)" was chosen DELIBERATELY
			//     (see GNMenuOptionEnumText) - shortening it again to suit a
			//     missing constraint is the wrong end of the trade;
			//   * a bare cap with the default Clip policy would cut the last
			//     glyphs off mid-stroke with nothing to say so.
			// So: cap the box, and let the text say that it is longer than the
			// space it was given.
			NewValueBox->SetWidthOverride(GNMenuRowPrivate::ValueColumnWidth());
			// MiddleEllipsis, from the ENGINE'S OWN enum: ETextOverflowPolicy's
			// values are Clip, Ellipsis, MultilineEllipsis, MiddleEllipsis
			// (SlateCore/Public/Styling/SlateTypes.h). The single-line overflow
			// direction is derived from the justification - Right becomes
			// RightToLeft (SlateTextLayout.cpp:187-191) - and the text block
			// auto-scrolls to the right (SlateTextBlockLayout.cpp:261-262), so the
			// visible window is the string's TAIL. Plain Ellipsis puts the
			// ellipsis at the LEFT of the surviving run (ElementBatcher.cpp:1645,
			// :3716-3745): the rendered result would be "...(scales to refresh
			// rate)" and "Dynamic", the one word that names the mode, would be the
			// text that is cut. That is the opposite of what the comment here used
			// to claim - and that comment also called the engine source available
			// nowhere, while it was on this machine the whole time (UE 5.9 tree).
			//
			// MiddleEllipsis keeps both ends, so the identifying token survives:
			// "Dynamic (scales ... rate)". It changes nothing while the value
			// fits; it only changes the string shown at the cap.
			NewValue->SetTextOverflowPolicy(ETextOverflowPolicy::MiddleEllipsis);
			// 18 against the label's 21. Smaller because it is DATA beside a NAME,
			// and the size difference is what says so before the cooler hue does.
			NewValue->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Value));
			NewValue->SetColorAndOpacity(FSlateColor(Palette.Value));
			// The text goes INSIDE the box, and the box is what the overlay holds.
			// The inner slot is Fill on both axes so the box's 648px is the text's
			// 648px; the accent box below does the same thing with HAlign_Fill.
			if (USizeBoxSlot* ValueInner = Cast<USizeBoxSlot>(NewValueBox->AddChild(NewValue)))
			{
				ValueInner->SetHorizontalAlignment(HAlign_Fill);
				ValueInner->SetVerticalAlignment(VAlign_Fill);
			}
			// ⛔ AND THE COUNT IS UNCHANGED, deliberately. GetBuiltWidgetCount()
			// (see its body) counts seven NAMED MEMBERS - Button, AccentBox,
			// Accent, Fields, HoverWash, LabelText, ValueText - not nodes it finds
			// by walking the tree, so a SizeBox in the middle of the tree does not
			// move it and the six/seven assertions across this suite keep their
			// meaning. ValueText is still the UTextBlock, still assigned at the top
			// of this block, and FindWidget("GNMenuRowValue") still resolves it
			// because UWidgetTree::FindWidget recurses.
			if (UOverlaySlot* ValueSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewValueBox)))
			{
				ValueSlot->SetHorizontalAlignment(HAlign_Right);
				ValueSlot->SetVerticalAlignment(VAlign_Center);
				// Left stays 0: the box is a fixed 648px so the band's right edge is
				// already implied by its width, and a left padding here would only
				// move the text off the right margin the row has always had.
				ValueSlot->SetPadding(FMargin(0.0f, GNMenuLayout::Spacing().RowInsetY,
					GNMenuLayout::Spacing().RowValueInsetX, GNMenuLayout::Spacing().RowInsetY));
			}
		}
	}

	WidgetTree->RootWidget = RowButton;

	RowButton->OnClicked.AddDynamic(this, &UGNMenuRowWidget::HandleClicked);
	// Hover and press are DYNAMIC delegates, so they can be bound. Focus is NOT -
	// UButton::OnReceivedFocus/OnLostFocus are FSimpleDelegate - so focus is read
	// in NativeTick through UWidget::HasAnyUserFocus instead. One line here that
	// cannot compile is cheaper than a delegate that silently never fires.
	RowButton->OnHovered.AddDynamic(this, &UGNMenuRowWidget::HandleHovered);
	RowButton->OnUnhovered.AddDynamic(this, &UGNMenuRowWidget::HandleUnhovered);
	RowButton->OnPressed.AddDynamic(this, &UGNMenuRowWidget::HandlePressed);
	RowButton->OnReleased.AddDynamic(this, &UGNMenuRowWidget::HandleReleased);

	ApplyState();
	ApplyAppearance();
}

void UGNMenuRowWidget::ApplyState()
{
	if (Button != nullptr)
	{
		// Slate-enabled even for a blocked row. SButton calls OnPressed only when
		// IsEnabled() is true (SButton.cpp:351-355), and a disabled button can
		// therefore never emit the press that arms the refusal animation — which
		// is why the refusal was unreachable before this line. Activation is
		// still refused in HandleClicked, so a press on a blocked row changes
		// nothing; it only lets the row acknowledge the attempt. The refused
		// style keeps every Slate state on the dead slab so the enabled button
		// does not start lighting up under the pointer.
		Button->SetIsEnabled(true);
		Button->SetStyle(GNMenuWidgetPrivate::MakeRowButtonStyle(Palette, !bRowSelectable));
	}
	if (LabelText != nullptr)
	{
		// A refused row says WHY, in the model's own words, rather than just
		// going grey. The whole point of EGNSettingBlocker being a value rather
		// than a sentence is that the UI supplies the sentence.
		LabelText->SetText(LabelTextForRow());
	}
	// The LABEL and VALUE colours are not set here. They are a function of the
	// animation, they live in ApplyAppearance, and having two places that write
	// a label colour is how a row ends up grey on one code path and lit on
	// another. The slab style above is Slate's static state, not the animation.
	ApplyAppearance();
}

void UGNMenuRowWidget::ApplyAppearance()
{
	const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Anim);
	if (Accent != nullptr)
	{
		Accent->SetBrushColor(Look.Accent);
	}
	if (HoverWash != nullptr)
	{
		HoverWash->SetBrushColor(Look.Wash);
	}
	if (LabelText != nullptr)
	{
		LabelText->SetColorAndOpacity(FSlateColor(Look.Label));
	}
	if (ValueText != nullptr)
	{
		ValueText->SetColorAndOpacity(FSlateColor(Look.Value));
	}
}

void UGNMenuRowWidget::SetVisualInput(bool bHover, bool bPress, bool bFocus, bool bEnabled)
{
	Anim.bHoverInput = bHover;
	Anim.bPressInput = bPress;
	Anim.bFocusInput = bFocus;
	Anim.bEnabled = bEnabled && bRowSelectable;
}

void UGNMenuRowWidget::AdvanceAppearance(float Seconds, int32 Steps)
{
	// Subdivided rather than stepped once, because the exponential kernel is
	// exact in dt only in the limit: one 0.5 s jump would not look the same as
	// thirty 16 ms frames, and the point of this entry point is that a test
	// reproduces what a player sees.
	Steps = FMath::Max(1, Steps);
	const float Dt = Seconds / static_cast<float>(Steps);
	for (int32 Index = 0; Index < Steps; ++Index)
	{
		GNMenuButtonAnim::Step(Anim, Dt);
	}
	ApplyAppearance();
}

void UGNMenuRowWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	// Focus cannot be bound - UButton::OnReceivedFocus is an FSimpleDelegate, not
	// a dynamic one - so it is read here. A native UUserWidget does tick: with
	// TickFrequency Auto, a class with no Widget Blueprint counts as requiring a
	// native tick (UserWidget.cpp:2388-2393), so this is not dead code in game.
	SetVisualInput(Anim.bHoverInput, Anim.bPressInput,
		(Button != nullptr) ? Button->HasAnyUserFocus() : false, bRowSelectable);
	GNMenuButtonAnim::Step(Anim, InDeltaTime);
	ApplyAppearance();
}

FReply UGNMenuRowWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (Page == EGNMenuPage::Controls && bIsRebindRow)
	{
		if (UGNMenuSystem* const Menu = ResolveMenu())
		{
			const bool bArmed = Menu->IsRebindCaptureActive()
				&& Menu->GetRebindCaptureAction() == RebindActionName;
			if (bArmed)
			{
				// Escape is the way OUT of a capture, never a bindable key.
				// UGNMenuSystem::EvaluateRebind would also refuse it, but the
				// refusal would leave the capture ARMED and the player pressing
				// Escape in a loop - so the cancel happens here, where the key
				// arrives, and the row is redrawn in the same event.
				if (InKeyEvent.GetKey() == EKeys::Escape)
				{
					Menu->CancelRebind();
					RefreshFromMenu();
					return FReply::Handled();
				}

				// EVERY other key is consumed. Returning Unhandled for one the
				// rule refuses would let it reach the button or Slate's own
				// navigation - and Space, which is Jump's default, is exactly the
				// key SButton would eat.
				Menu->CaptureRebindKey(InKeyEvent.GetKey());
				RefreshFromMenu();
				return FReply::Handled();
			}
		}
	}

	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UGNMenuRowWidget::HandleHovered()	{ Anim.bHoverInput = true; }
void UGNMenuRowWidget::HandleUnhovered()	{ Anim.bHoverInput = false; }
void UGNMenuRowWidget::HandlePressed()	{ Anim.bPressInput = true; }
void UGNMenuRowWidget::HandleReleased()	{ Anim.bPressInput = false; }

FText UGNMenuRowWidget::LabelTextForRow() const
{
	// ⛔ THE THIRD SITE OF "THE ACTION DECIDES, NOT THE PAGE", AND THE ONE THAT
	// PUT THE WRONG WORD ON THE SCREEN.
	//
	// This used to switch on Page. A settings-page row therefore labelled itself
	// with its SETTING KIND - and the settings page's only command, the Back row,
	// carries EGNSettingKind::DisplayMode because AddRow hardcodes it. So the one
	// row that exists to leave the screen rendered "Display Mode", and the
	// rendered PNG showed exactly that. Fixing the dispatch without fixing this
	// would have produced a menu that navigates correctly and lies about what its
	// escape row is.
	//
	// The partition is the same total one HandleClicked uses: Action == None is a
	// setting row, anything else is a command. And for a setting row the label
	// comes from the kind the row ACTUALLY carries - a scalar row is named by its
	// EGNScalarKind and a discrete row by its EGNSettingKind.
	//
	// That last clause is a FOURTH instance of the same family, and it was live:
	// AddScalarRow passed EGNSettingKind::DisplayMode in the discrete slot, so
	// all three HDR rows on the settings page read "Display Mode" - and because
	// DisplayMode is a real member of the model's discrete list, RefreshFromMenu
	// and HandleClicked both took the DISCRETE branch for them, so all three
	// displayed, and on a click WROTE, the display mode. Three rows of the
	// settings screen were silently wired to the wrong setting.
	const EGNMenuLanguage Language = ResolveLanguage();
	if (Page == EGNMenuPage::Controls && bIsRebindRow)
	{
		// The verb's name, from the same table the pawn's key bindings are
		// written beside. A row whose verb is not in the table prints its action
		// name rather than an empty line - a blank row is indistinguishable from
		// a broken one, which is the failure this whole file is organised against.
		if (UGNMenuSystem* const Menu = ResolveMenu())
		{
			for (const FGNVerbBinding& Binding : Menu->GetVerbBindings())
			{
				if (Binding.ActionName == RebindActionName)
				{
					FString Verb = (Language == EGNMenuLanguage::Russian)
						? Binding.VerbRu : Binding.VerbEn;
					if (!Verb.IsEmpty())
					{
						// Sentence case: the legend stores lower-case verbs
						// ("идти", "move") because it prints them mid-line, and a
						// row label starts a line.
						Verb[0] = FChar::ToUpper(Verb[0]);
					}
					return FText::FromString(Verb);
				}
			}
		}
		return FText::FromName(RebindActionName);
	}
	if (Action == EGNMenuAction::None)
	{
		FText Base = bIsScalarRow
			? GNMenuTextForScalar(ScalarKind, Language)
			: GNMenuTextForSetting(SettingKind, Language);
		if (!bRowSelectable && Blocker != EGNSettingBlocker::Available)
		{
			// The refusal sentence in the row's OWN language. It used to be read
			// with the default English argument, which meant a Russian player who
			// could not enable a setting was told why in English - and "why is this
			// grey" is the one piece of copy on this screen that is guaranteed to
			// be read by someone who did not expect to be reading anything.
			return FText::Format(
				NSLOCTEXT("GrandpaNight", "RowBlocked",
					"{0}  ({1})"), Base, GNMenuTextForBlocker(Blocker, Language));
		}
		return Base;
	}

	// A command, on any page. Includes the Back row, which is the whole point of
	// this function's rewrite.
	return GNMenuTextForAction(Action, Language);
}

void UGNMenuRowWidget::RefreshFromMenu()
{
	UGNMenuSystem* Menu = ResolveMenu();
	if (Menu == nullptr)
	{
		return;
	}

	if (Page == EGNMenuPage::Controls && bIsRebindRow)
	{
		// The key column, and it has three states a player must be able to tell
		// apart: armed and waiting ("press a key"), carrying a key the player
		// chose, and carrying the authored key. A row whose verb is fixed - Move,
		// Look, Interact, Menu - still shows its authored keys, because the page's
		// job is also to TEACH the keys; it is greyed instead, and its label says
		// nothing about being editable.
		const TArray<FGNVerbBinding> Bindings = Menu->GetVerbBindings();
		const FGNVerbBinding* Binding = Bindings.FindByPredicate(
			[this](const FGNVerbBinding& Candidate)
			{
				return Candidate.ActionName == RebindActionName;
			});

		if (Binding == nullptr)
		{
			// The model does not know this verb any more. Grey it and say so.
			bRowSelectable = false;
			Blocker = EGNSettingBlocker::QueryFailed;
			ApplyState();
			return;
		}

		bRowSelectable = Binding->bRebindable;
		Blocker = EGNSettingBlocker::Available;

		if (ValueText != nullptr)
		{
			const EGNMenuLanguage Language = ResolveLanguage();
			const bool bCapturing =
				Menu->IsRebindCaptureActive() && Menu->GetRebindCaptureAction() == RebindActionName;

			if (bCapturing)
			{
				ValueText->SetText(GNMenuLocPrivate::Translate(
					NSLOCTEXT("GrandpaNight", "RebindPressAKey", "press a key..."),
					TEXT("нажмите клавишу..."), Language));
			}
			else if (Binding->IsCustomised())
			{
				// The player's own key, by the name their keyboard prints. This is
				// the ONLY branch that reads an FKey for display; the default
				// branch uses the authored caps ("Shift", "Space") because those
				// are what the legend and the settings page already show, and two
				// spellings of the same key on two screens is how a help screen
				// starts disagreeing with itself.
				ValueText->SetText(FText::FromString(
					Binding->GetPrimaryKey().GetDisplayName().ToString()));
			}
			else
			{
				const FString& Caps = (Language == EGNMenuLanguage::Russian
					&& !Binding->DefaultCapsRu.IsEmpty())
					? Binding->DefaultCapsRu : Binding->DefaultCaps;
				ValueText->SetText(FText::FromString(Caps));
			}
		}

		ApplyState();
		return;
	}

	// AN ACTION ROW HAS NO VALUE TO REFRESH, and running the settings path on
	// one is not a harmless extra. RefreshFromMenu ends by writing bRowSelectable
	// and Blocker from whatever setting the row's SettingKind names - and the Back
	// row's SettingKind is EGNSettingKind::DisplayMode, which AddRow hardcodes.
	// So on the pre-fix code, a Back row inherited Display Mode's selectability:
	// if Display Mode were ever refused, the ONLY WAY OUT OF THE SETTINGS SCREEN
	// WENT GREY AND UNCLICKABLE. A hard soft-lock, one layer under the one that
	// shipped. Return before any of that.
	if (Action != EGNMenuAction::None)
	{
		bRowSelectable = true;
		Blocker = EGNSettingBlocker::Available;
		ApplyState();
		return;
	}

	// Which of the two models owns this row is stated by the row itself - the
	// discrete/scalar split is a property of the row's construction, not
	// something a lookup can infer, and the previous version inferred it and got
	// all three HDR rows wrong (see LabelTextForRow).
	const TArray<EGNSettingKind> DiscreteKinds = Menu->GetDiscreteSettingRows();
	const TArray<EGNScalarKind> ScalarKinds = Menu->GetScalarSettingRows();

	FGNSettingsRow DiscreteRow;
	FGNScalarSetting ScalarRow;
	const bool bModelKnowsThisRow =
		bIsScalarRow
			? ScalarKinds.Contains(ScalarKind)
			: DiscreteKinds.Contains(SettingKind);

	if (!bModelKnowsThisRow)
	{
		// The model does not know this row any more. Grey it and say so rather
		// than showing a value nobody can vouch for.
		bRowSelectable = false;
		Blocker = EGNSettingBlocker::QueryFailed;
		ApplyState();
		return;
	}

	if (bIsScalarRow)
	{
		ScalarRow = Menu->DescribeScalar(ScalarKind);
	}
	else
	{
		DiscreteRow = Menu->DescribeSetting(SettingKind);
	}

	const bool bSelectable = bIsScalarRow ? ScalarRow.bSelectable : DiscreteRow.bSelectable;
	bRowSelectable = bSelectable;
	Blocker = bIsScalarRow ? ScalarRow.Blocker : DiscreteRow.Blocker;

	if (ValueText != nullptr)
	{
		if (!bSelectable)
		{
			ValueText->SetText(NSLOCTEXT("GrandpaNight", "Refused", "-"));
		}
		else if (bIsScalarRow)
		{
			ValueText->SetText(FText::FromString(FString::Printf(
				TEXT("%.0f  (%.0f - %.0f)"), ScalarRow.Value,
				ScalarRow.MinValue, ScalarRow.MaxValue)));
		}
		else
		{
			ValueText->SetText(GNMenuTextForOption(DiscreteRow, DiscreteRow.SelectedIndex,
				ResolveLanguage()));
		}
	}

	ApplyState();
}

void UGNMenuRowWidget::HandleClicked()
{
	if (!bRowSelectable)
	{
		// The press reached this handler because blocked rows stay Slate-enabled
		// (see ApplyState). Nothing may change - the model says this row is
		// unavailable - but the row must ACKNOWLEDGE the attempt, which is the
		// refusal animation's whole job. Step also arms it from the observed
		// press; calling it here covers the keyboard path, which invokes this
		// handler directly with no Slate press event at all.
		GNMenuButtonAnim::TriggerRefusal(Anim);
		ApplyAppearance();
		return;
	}

	UGNMenuSystem* Menu = ResolveMenu();
	if (Menu == nullptr)
	{
		return;
	}

	if (Page == EGNMenuPage::Controls && bIsRebindRow)
	{
		// Arm the capture and TAKE FOCUS. The focus move is the load-bearing half:
		// a click lands keyboard focus on the row's SButton, and SButton consumes
		// Space and Enter itself (it treats them as "press me"), so a capture left
		// there could never bind Space - Jump's own default key. Focus goes to this
		// UUserWidget, whose SObjectWidget forwards keys to NativeOnKeyDown.
		if (!Menu->BeginRebind(RebindActionName))
		{
			// A fixed verb, or no such verb. Refused loudly by the subsystem and
			// acknowledged here, because a row that silently does nothing reads as
			// a row that is broken.
			GNMenuButtonAnim::TriggerRefusal(Anim);
			ApplyAppearance();
			return;
		}

		if (APlayerController* const PC = GetOwningPlayer())
		{
			SetUserFocus(PC);
		}
		RefreshFromMenu();
		return;
	}

	// ⛔ THE ACTION DECIDES, NOT THE PAGE. This branch order is the fix for the
	// shipped soft-lock and it is not a style preference.
	//
	// What happened: the Settings page is the ONLY page that carries both kinds
	// of row - setting rows (Action == None) and the single Back row (Action ==
	// Back). The old test asked the PAGE first, so it could not tell them apart,
	// the TriggerAction branch was skipped for every row on that page, and the
	// Back row fell through to
	//
	//     Menu->SelectSetting(EGNSettingKind::DisplayMode, Next)
	//
	// which SUCCEEDED. So the only way out of the settings screen silently
	// changed the player's display mode and left them on the screen - a
	// soft-lock whose click is visibly wrong, which is worse than one that does
	// nothing at all.
	//
	// Asking the ACTION first is TOTAL: every row this class builds is either an
	// action row or a setting row and never both, because EGNMenuAction::None is
	// documented as exactly that sentinel - "Never dispatched; makes an unbound
	// row a no-op instead of a wrong jump" (GNMenuSystem.h:137-138). The page test
	// is not total: Page == Settings is true for the Back row too, and that row is
	// not a setting. A dispatcher keyed on context cannot separate a row from its
	// own page when the page legitimately contains rows of two different kinds.
	//
	// What a row MEANS has to beat where it SITS.
	if (Action != EGNMenuAction::None)
	{
		// One dispatcher for every action row, which is what EGNMenuAction was
		// declared for (GNMenuSystem.h:132-133: "One enum rather than a function
		// per button, so a UMG list can bind every row to the same dispatcher").
		Menu->TriggerAction(Action);
		return;
	}

	// Everything below is the SETTINGS path and is reached only by setting rows.
	// This guard is what gives EGNMenuAction::None its documented meaning on a
	// non-settings page too: an unbound row there is a no-op, not a wrong write
	// into a setting it never named.
	if (Page != EGNMenuPage::Settings)
	{
		return;
	}

	// A setting row writes through the subsystem, never directly to a cvar. The
	// settings class is the only owner of these values (GNMenuSystem.h:11-17).
	// The discrete/scalar split is the ROW's own, not a lookup's - the previous
	// version asked the discrete list first and every scalar row matched it,
	// because AddScalarRow passes EGNSettingKind::DisplayMode as the discrete
	// kind. So all three HDR rows on the settings page were writing the display
	// mode on a click, and the row's label said "Display Mode" to match.
	const TArray<EGNSettingKind> DiscreteKinds = Menu->GetDiscreteSettingRows();
	if (!bIsScalarRow)
	{
		if (!DiscreteKinds.Contains(SettingKind))
		{
			return;
		}
		const FGNSettingsRow Row = Menu->DescribeSetting(SettingKind);
		const int32 Next = GNMenuWidgetPrivate::NextSelectableOption(Row);
		if (Next != INDEX_NONE)
		{
			Menu->SelectSetting(SettingKind, Next);
		}
		RefreshFromMenu();
		return;
	}

	const FGNScalarSetting Row = Menu->DescribeScalar(ScalarKind);
	if (!Row.bSelectable)
	{
		return;
	}
	// Nudge by one step, up at the top of the range and back to the bottom.
	const float Step = GNMenuWidgetPrivate::ScalarStep(Row);
	const bool bAtTop = (Row.Value + Step) > Row.MaxValue;
	const float Target = bAtTop ? Row.MinValue : Row.Value + Step;
	Menu->SetScalar(ScalarKind, Target);
	RefreshFromMenu();
}

int32 UGNMenuRowWidget::GetBuiltWidgetCount() const
{
	// The WHOLE authored tree, not the three widgets it used to have. Counting
	// only the three would let the four decoration widgets go missing and the
	// count would not notice - and "it renders nothing" is exactly the failure
	// this function exists to make impossible.
	int32 Count = 0;
	if (Button != nullptr)		{ ++Count; }
	if (AccentBox != nullptr)	{ ++Count; }
	if (Accent != nullptr)		{ ++Count; }
	if (Fields != nullptr)		{ ++Count; }
	if (HoverWash != nullptr)	{ ++Count; }
	if (LabelText != nullptr)	{ ++Count; }
	if (ValueText != nullptr)	{ ++Count; }
	return Count;
}

bool UGNMenuRowWidget::IsRowEnabled() const
{
	return bRowSelectable;
}

void UGNMenuRowWidget::Activate()
{
	// The keyboard and gamepad path into the ONE dispatcher, not a second one.
	//
	// ⛔ There is deliberately no "if it is a setting row, call SelectSetting
	// here instead" branch. UGNMenuWidget::ActivateSelection used to be
	// tempted by exactly that, and taking it would have re-created the shipped
	// defect in a second place: a page-aware dispatcher that cannot tell a
	// command from a setting. HandleClicked already asks the row's OWN Action
	// first, and that question has one answer per row, so there is nothing left
	// for a caller to get wrong. This function exists to make the click
	// reachable, not to re-decide what it means.
	HandleClicked();
}

// ===========================================================================
// UGNMenuWidget
// ===========================================================================

UGNMenuWidget::UGNMenuWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

bool UGNMenuWidget::EnsureTree()
{
	BuildTree();
	return (WidgetTree != nullptr) && (WidgetTree->RootWidget != nullptr);
}

UGNMenuSystem* UGNMenuWidget::ResolveMenu() const
{
	const UWorld* World = GetWorld();
	UGameInstance* GameInstance = (World != nullptr) ? World->GetGameInstance() : nullptr;
	return (GameInstance != nullptr) ? GameInstance->GetSubsystem<UGNMenuSystem>() : nullptr;
}

bool UGNMenuWidget::Initialize()
{
	const bool bOk = Super::Initialize();
	BuildTree();
	return bOk;
}

void UGNMenuWidget::BuildTree()
{
	// SELF-HEAL, and this is the important part of this function.
	//
	// WidgetTree is allocated by UUserWidget::Initialize(), which only
	// CreateWidget/CreateWidgetInstance calls. A widget built any other way -
	// NewObject in a test, a NewObject in an editor utility, a future
	// ConstructWidget path - arrives here with WidgetTree == nullptr, and the
	// obvious version of this code (if (WidgetTree == nullptr) return;) then
	// produces NOTHING and says nothing. That is the sixth instance in this
	// project of a no-op that reports success: a menu with no rows that still
	// has a healthy state machine behind it.
	//
	// So allocate the tree if it is missing rather than bailing out, and only
	// bail if the tree genuinely cannot be built. Measured: the four tree tests
	// failed with "the main menu has exactly its three specified rows ... but it
	// was 0" for exactly this reason, while the label test passed.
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
		// RootWidget already set means a future WBP child owns the tree and must
		// win. Deferential on purpose, so a Blueprint can still parent this.
		return;
	}
	bTreeBuilt = true;

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNMenuRoot"));
	if (Root == nullptr)
	{
		return;
	}
	WidgetTree->RootWidget = Root;

	// A dimming backdrop. Without it a settings screen over live gameplay reads
	// as a transparent overlay with text on it, and the player cannot see what
	// they are changing.
	//
	// The COLOUR HERE IS NOT UP FOR DISCUSSION: (0.02, 0.02, 0.03) at alpha
	// 0.88 was measured on 2026-09-30 as #686872 and matches the code exactly, so
	// the backdrop is the one thing in this file that was already right. Every
	// colour that needed changing was on a BUTTON. Changing the backdrop would
	// have been fixing the thing that worked.
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuBackdrop"));
	if (Backdrop == nullptr)
	{
		return;
	}
	Backdrop->SetBrushColor(BackdropColor);
	// The one place Spacing() is read for the page's outer inset, and 72/48
	// rather than the 56/40 it was. 56px on a 1280 frame is a 4.4% left margin;
	// 72 is 5.6%, and the difference is not the margin, it is that the title
	// block stops looking like it is floating in the middle of a wide frame and
	// starts looking like it is sitting on a margin. Both are multiples of 4,
	// which SpacingIsOnAFourPixelModule checks along with everything else.
	Backdrop->SetPadding(FMargin(GNMenuLayout::Spacing().BackdropX,
		GNMenuLayout::Spacing().BackdropY));

	// UBorder holds ONE child, and the first version of this file put the title
	// and the page box into it as two children. The render came back with the
	// title and NO ROWS. The second version put the title INSIDE the page box to
	// satisfy the one-child rule, and the render came back with the rows and NO
	// TITLE - because RebuildRows() calls PageBox->ClearChildren(), which then
	// deleted the title along with the rows.
	//
	// So the title needs its own level: a Column that holds the title AND a
	// separate RowBox, and only the RowBox is ever cleared. The Border then has
	// exactly one child, the title is never cleared, and the rows still rebuild.
	// This is the same structure UGNNitCalibrationWidget uses and which
	// demonstrably renders.
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNMenuColumn"));
	// ⛔ THE ROWS GO IN A SCROLL BOX, AND THIS IS NOT POLISH.
	//
	// The settings page is 24 rows: 17 discrete settings + 5 scalar + the HDR
	// nits calibration row + the Back row that lets the player LEAVE. Measured
	// from the 2026-09-30 render at 1280x720 (when the page had 18 rows): the
	// frame held the title, the rule and TEN rows, and the remaining eight -
	// including Back - were below the fold. That is a soft-lock by another
	// route, and it is invisible to every assertion in the suite, which counted
	// 18 rows and 128 widgets and passed. Reading the PNG is the only thing that
	// saw it.
	//
	// The current page is taller still: 24 rows at the model's 43px row height
	// is 1148px of rows alone, 1436 with the controls legend, so 1080p overflows
	// too - a scroll box is the answer at any resolution, and shrinking the rows
	// until 720p happens to fit would break at 900p and say nothing about the
	// cause. SScrollBox also scrolls the focused row into view, so the keyboard
	// and a gamepad reach the Back row without the player touching a mouse.
	UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>(
		UScrollBox::StaticClass(), TEXT("GNMenuScroll"));
	// A scrollable region with no visible scrollbar is a DISCOVERABILITY defect,
	// and this page is where it bites hardest: the only exit is the Back row at
	// 24 of 24, so a player who does not realise there is more below has no cue
	// at all. Scrolling does work - SScrollBox brings the focused row into view
	// for keyboard and gamepad - so this is not a soft-lock, and the difference
	// is worth stating rather than overclaiming. What was missing was the
	// affordance, and an affordance is exactly what no assertion can check:
	// the suite counted 18 rows and 128 widgets at the time and passed either
	// way.
	//
	// Verified against the capture: gn_settings.png shows nine rows running off
	// the bottom edge with no indicator anywhere on the right.
	// UE 5.8 takes an ESlateVisibility here, not the EScrollBarVisibility the
	// 4.x/5.0 API used - Components/ScrollBox.h:164 is the signature to check.
	Scroll->SetScrollBarVisibility(ESlateVisibility::Visible);
	UVerticalBox* RowBox = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNMenuRowBox"));
	// The eyebrow, the title and the SUBTITLE are three levels, and the order in
	// the column is the reading order: date, name, name in the other language,
	// hairline, rows.
	//
	// All three are in COLUMN, never in RowBox. RebuildRows calls
	// PageBox->ClearChildren(), so anything put in the row box is deleted every
	// time the page changes - which is how the first version of this file lost
	// its title (the comment below explains the whole chain) and how a second
	// version would have lost an eyebrow and a subtitle. Column is never cleared.
	UTextBlock* Eyebrow = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuEyebrow"));
	UTextBlock* Title = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuTitle"));
	UTextBlock* Subtitle = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuSubtitle"));
	USizeBox* RuleBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNMenuTitleRuleBox"));
	UBorder* Rule = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuTitleRule"));
	if (Column == nullptr || Scroll == nullptr || RowBox == nullptr || Eyebrow == nullptr
		|| Title == nullptr || Subtitle == nullptr || RuleBox == nullptr || Rule == nullptr)
	{
		return;
	}

	PageScroller = Scroll;
	EyebrowText = Eyebrow;
	TitleText = Title;
	SubtitleText = Subtitle;
	TitleRule = Rule;

	// ⛔ THREE SIZES FROM ONE SCALE, WHICH IS THE WHOLE OF THE HIERARCHY FIX.
	//
	// 38 / 20 / 20 was the old page: a 1.9:1 jump from the row to the title, and
	// the value column set at exactly the label's size, so a settings screen
	// showed two columns of identical type with no way to tell which one is the
	// name of the setting and which one is its data. Now: 46 / 19 / 21 / 18 / 13,
	// from GNMenuLayout::TypeScale(), and the RATIOS are what
	// TypeScaleHasHierarchy asserts - not the numbers, because a number is a
	// taste and a ratio is a decision.
	//
	// The colours are still the palette's, and the palette is still the styling
	// lane's. This changes size and position only. See FGNMenuTypeScale in the
	// header for why the type scale is settled HERE while the colours are settled
	// in GNMenuStyle.h, which is a reported dependency and not a decision taken
	// quietly.
	Title->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Title));
	Title->SetColorAndOpacity(FSlateColor(Palette.Title));
	Title->SetJustification(ETextJustify::Left);
	Title->SetAutoWrapText(false);

	// The eyebrow sits ABOVE the title and is the only thing on the page drawn in
	// the rule's own colour rather than the title's. At 13px in a 46px title's
	// colour it would be a third headline; in the hairline's colour at 13px it is
	// a caption. Hierarchy is mostly a matter of not letting a third thing
	// compete.
	//
	// "1979" AND ONLY "1979". It is the setting this project's own AGENTS.md
	// states, and it is a year, so it needs no translation and cannot be wrong in
	// either language. A city, a district or a month would all be inventions, and
	// an invented place on a title screen is a piece of lore the rest of the game
	// then has to agree with.
	//
	// NOT on the settings page. A settings screen with a date on it reads as a
	// museum placard, and it would push the 24 rows further down a page that
	// already overflows 1080p.
	Subtitle->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Subtitle));
	Subtitle->SetColorAndOpacity(FSlateColor(Palette.Value));
	Subtitle->SetJustification(ETextJustify::Left);
	Subtitle->SetAutoWrapText(false);

	// A 1px accent rule under the title. A plain white brush tinted, for the same
	// reason the row's bars are: an explicit brush means the colour written here
	// is the colour on screen. The USizeBox is not decoration - a UBorder with no
	// child, no padding and a colour brush has no height to draw, so without the
	// height override the rule is a zero-pixel line and the screen looks exactly
	// as it did before this was added.
	Rule->SetBrush(FSlateColorBrush(FLinearColor::White));
	Rule->SetBrushColor(Palette.TitleRule);
	Rule->SetPadding(FMargin(0.0f));
	RuleBox->SetHeightOverride(1.0f);
	if (USizeBoxSlot* RuleInner = Cast<USizeBoxSlot>(RuleBox->AddChild(Rule)))
	{
		RuleInner->SetHorizontalAlignment(HAlign_Fill);
		RuleInner->SetVerticalAlignment(VAlign_Fill);
	}

	PageBox = RowBox;

	if (UScrollBoxSlot* RowBoxSlot = Cast<UScrollBoxSlot>(Scroll->AddChild(RowBox)))
	{
		RowBoxSlot->SetHorizontalAlignment(HAlign_Fill);
		RowBoxSlot->SetVerticalAlignment(VAlign_Top);
		RowBoxSlot->SetPadding(FMargin(0.0f));
	}

	// A helper rather than four near-identical blocks: the four levels differ only
	// in their bottom padding, and four copies of SetPadding is four places for the
	// spacing module to drift out of.
	auto AddTextLevel = [Column](UTextBlock* Block, float BottomPad) -> bool
	{
		if (UVerticalBoxSlot* Slot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(Block)))
		{
			Slot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, BottomPad));
			Slot->SetHorizontalAlignment(HAlign_Fill);
			Slot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
			return true;
		}
		return false;
	};

	const FGNMenuSpacing& Space = GNMenuLayout::Spacing();
	if (Page == EGNMenuPage::Settings)
	{
		// The settings page keeps the two-level block it had: a title, a rule, the
		// rows. Adding an eyebrow and a subtitle here would push 24 rows further
		// down a page that already does not fit in 1080p, and the whole reason the
		// scroll box exists is that this page is the one that overflows. The
		// furniture is page-aware for that reason and not because it is tidier.
		// GetRenderedText returns empty for the two that are not there, so a test
		// can tell "no subtitle" from "a blank subtitle".
		//
		// ⛔ THIS BRANCH IS UNREACHABLE ON THE SHIPPED ROUTE. CreateWidget runs
		// Initialize -> BuildTree while Page is still MainMenu, and bTreeBuilt
		// makes every later BuildTree a no-op - so ShowPage(Settings) never
		// reaches this line, and the shipped Settings page gets the else branch
		// with Eyebrow/Subtitle collapsed by ShowPage. A NewObject'd widget that
		// is shown without CreateWidget does reach it (ShowPage assigns Page
		// before calling BuildTree), which is why the branch is kept and why the
		// two entry points can produce structurally different trees. See
		// ShowPage's doc.
		if (!AddTextLevel(Title, Space.EyebrowToTitle))
		{
			return;
		}
	}
	else
	{
		Eyebrow->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Eyebrow));
		// Its own colour, not the rule's: TitleRule at this text's alpha
		// measured 2.855:1, below the 4.5:1 AA floor. Palette.Eyebrow measures
		// 5.22:1 against the live backdrop (see the palette block).
		Eyebrow->SetColorAndOpacity(FSlateColor(Palette.Eyebrow));
		Eyebrow->SetJustification(ETextJustify::Left);
		Eyebrow->SetAutoWrapText(false);
		if (!AddTextLevel(Eyebrow, Space.EyebrowToTitle)
			|| !AddTextLevel(Title, Space.TitleToSubtitle)
			|| !AddTextLevel(Subtitle, Space.SubtitleToRule))
		{
			return;
		}
	}

	if (UVerticalBoxSlot* RuleSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(RuleBox)))
	{
		// 24 rather than the 20 it was, and equal to the gap the rule will sit
		// above the rows, so the hairline divides the title block from the list
		// with the SAME interval on both sides. A rule with 20 above and 24 below
		// reads as a line that slipped.
		RuleSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Space.RuleToRows));
		RuleSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	if (UVerticalBoxSlot* ScrollSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(Scroll)))
	{
		// Fill, not Automatic: the scroll box has to take ALL the height the title
		// and rule did not, or it will size itself to its content and scroll
		// nothing.
		ScrollSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
		ScrollSlot->SetHorizontalAlignment(HAlign_Fill);
		ScrollSlot->SetVerticalAlignment(VAlign_Fill);
	}
	Backdrop->AddChild(Column);

	// 5.8 FAnchors has (), (float), (float h, float v) and the 4-float form.
	// There is no (FVector2D, FVector2D), which cost this project a compile
	// error once already (GNSubtitleWidget.cpp:83-84).
	if (UCanvasPanelSlot* BackdropSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Backdrop)))
	{
		BackdropSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BackdropSlot->SetAlignment(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetAutoSize(false);
		BackdropSlot->SetPosition(FVector2D::ZeroVector);
		BackdropSlot->SetSize(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetZOrder(0);
	}

	// ⛔ AND THIS IS WHY THE ENTRANCE CANNOT SHIP A BLANK MENU.
	//
	// Reveal is initialised to 1.0, not 0.0, in the header, and this call is what
	// writes it. So a tree that was built and never shown - the state every
	// test in this file constructs, and the state a caller gets from a plain
	// EnsureTree() - is FULLY VISIBLE, and only an explicit ShowPage arms the
	// entrance and sets it to zero.
	//
	// The alternative - initialising to 0 - is one line shorter and it is a
	// soft-lock: the entrance only advances in NativeTick, so any context where
	// this widget does not tick renders a menu with no content on it, a
	// perfectly healthy UGNMenuSystem behind it, and no error anywhere. That is
	// the sixth instance of this project's "reports success and shows nothing",
	// and this file exists to make it impossible. The default is visible because
	// the default is the state nobody asked for.
	ApplyReveal();
}

void UGNMenuWidget::RebuildRows()
{
	// ? THE LEGEND IS CLEARED BEFORE THE GUARD, NOT AFTER IT. The header says
	// "cleared by every RebuildRows", and a legend left behind on a page that
	// then failed to rebuild would be text from the PREVIOUS page - the exact
	// stale-state shape this reset exists to prevent. Unreachable today (a null
	// PageBox means a WBP owns the tree, in which case this was never set), but
	// the doc should be true rather than nearly true.
	ControlsLegendBody.Reset();
	ControlsLegendLineCount = 0;
	ObjectiveLine = FText::GetEmpty();
	ObjectiveLineCount = 0;
	CreditsBody.Reset();
	CreditsLineCount = 0;
	if (PageBox == nullptr)
	{
		return;
	}
	PageBox->ClearChildren();
	Rows.Reset();
	RowBands.Reset();
	// The legend is page furniture, not a row, so it is reset beside the two
	// arrays that ARE the page. A stale line count would inflate the height of
	// whichever page was built next. (Reset at the top of this function - see
	// there - so the guard cannot return with a stale body.)

	UGNMenuSystem* Menu = ResolveMenu();

	// ⛔ THE BANDS COME FROM THE PAGE'S OWN POLICY, IN READING ORDER, AND THE ROWS
	// ARE ADDED IN THE SAME ORDER. One list, not two.
	//
	// The obvious version - a band argument written at each AddRow call - has two
	// lists that drift: someone adds a row and forgets the band, or moves a row and
	// forgets the band, and the gap lands above the wrong row. Worse, the failure
	// is INVISIBLE - a wrong band is a wrong number of pixels, not a missing
	// widget, so every widget count in the suite stays green. So the band list is
	// read from GNMenuLayout::BandsForPage and the rows are added in that same
	// order, and MenuPagesGroupTheDestructiveRow asserts the two agree rather than
	// asserting a copy of either.
	EGNMenuRowBand Bands[5] = { EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary,
		EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary, EGNMenuRowBand::Secondary };
	const int32 BandCount = GNMenuLayout::BandsForPage(Page, Bands, UE_ARRAY_COUNT(Bands));
	auto BandAt = [Bands, BandCount](int32 Index) -> EGNMenuRowBand
	{
		return (Index < BandCount) ? Bands[Index] : EGNMenuRowBand::Secondary;
	};

	int32 Index = 0;
	switch (Page)
	{
	case EGNMenuPage::MainMenu:
		AddRow(EGNMenuAction::Play, BandAt(Index++));
		AddRow(EGNMenuAction::OpenSettings, BandAt(Index++));
		// Between the two configuration-ish rows and Quit: it is read, not done,
		// and it must not sit on the path from Play to the night.
		AddRow(EGNMenuAction::Credits, BandAt(Index++));
		AddRow(EGNMenuAction::Quit, BandAt(Index++));
		break;

	case EGNMenuPage::PauseMenu:
		AddRow(EGNMenuAction::Resume, BandAt(Index++));
		AddRow(EGNMenuAction::OpenSettings, BandAt(Index++));
		AddRow(EGNMenuAction::AbandonNight, BandAt(Index++));
		// The night's goal, below the rows, for the player who did not read it in
		// the four seconds the HUD allows it. Not a row: see AddObjectiveSection.
		AddObjectiveSection();
		break;

	case EGNMenuPage::NightResult:
		// Two rows, and NOT Resume/Settings: there is nothing to resume and
		// nothing to configure about a night that already ended. The first row
		// is the way out to the front end, the second closes the game.
		AddRow(EGNMenuAction::ReturnToMenu, BandAt(Index++));
		AddRow(EGNMenuAction::Quit, BandAt(Index++));
		break;

	case EGNMenuPage::Settings:
		if (Menu != nullptr)
		{
			// The model's own reading order, not a list written here, so a row
			// added to UGNMenuSystem appears on screen with no change to this file.
			// No band argument, and that is deliberate: GNMenuLayout::BandsForPage
			// returns ONE band for the settings page, so BandAt would hand every
			// setting row the Secondary band anyway, and the Back row is stated
			// explicitly below so the one row a player might misread as destructive
			// is not carrying a gap that says it is.
			for (const EGNSettingKind Kind : Menu->GetDiscreteSettingRows())
			{
				AddDiscreteRow(Kind);
			}
		for (const EGNScalarKind Kind : Menu->GetScalarSettingRows())
		{
			AddScalarRow(Kind);
		}

		// The HDR nits calibration, and it belongs HERE rather than on the front
		// end: it is a once-per-machine display adjustment, not a way into the
		// game, and UGNMenuSystem::OpenNitsCalibration's own comment (GNMenuSystem.cpp
		// :771-773) already assumes it is reached "under the settings screen".
		//
		// Inside the guard, not beside it, and that is load-bearing rather than
		// tidy: with no subsystem the model cannot be enumerated and the page is
		// exactly one row, which is the row that lets the player leave. A
		// calibration row added outside the guard would leave a no-subsystem page
		// with two rows and a test that exists precisely because that page shipped.
		//
		// Before Back, so Back stays last. The scroll box handles the height; see
		// the render test's ContentHeightFitsTheFrame.
		//
		// Banded Secondary explicitly, like Back below and for the same reason
		// BandsForPage gives this page one band: nothing here ends anything.
		AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);

		// THE CONTROLS LEGEND, and it is the answer to the second half of the
		// 2026-11-01 playtest report: a player who enters the park with a clock
		// and an objective still does not know that Ctrl listens, Q peeks or C
		// crouches, and no screen anywhere said so.
		//
		// Inside the guard and before Back, for the same two reasons the
		// calibration row is: a no-subsystem page stays one row (the way out),
		// and Back stays last.
		//
		// The text is NOT written here. AGNCharacter::ControlLegend() is defined
		// under the MapKey calls it describes, and
		// NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings
		// compares that table against the mapping context the pawn builds.
		AddControlsLegendSection();

		// THE WAY IN TO THE REBIND SCREEN, and it exists because the legend above
		// it is READ-ONLY copy. Owner ruling G-3 asks for a screen where a player
		// can change the keys; a page with no row that opens it is the "zero
		// callers" defect this project has shipped twice. Inside the guard, before
		// Back, for the same reasons as the calibration row.
		AddRow(EGNMenuAction::OpenControls, EGNMenuRowBand::Secondary);
	}
	AddRow(EGNMenuAction::Back, EGNMenuRowBand::Secondary);
	break;

	case EGNMenuPage::Controls:
		if (Menu != nullptr)
		{
			// The legend's own reading order, every verb including the fixed ones.
			// The fixed rows are not filtered out: this page also has to TEACH the
			// keys a player cannot change (Move, Look, Read, Menu), and a page that
			// showed only the seven editable verbs would leave a player looking for
			// the movement keys on a screen called Controls.
			for (const FGNVerbBinding& Binding : Menu->GetVerbBindings())
			{
				AddRebindRow(Binding.ActionName);
			}

			// Inside the guard, like the settings page's Back-adjacent rows: with no
			// subsystem there is no verb table and no reset to perform, so the page
			// stays one row - the way out.
			AddRow(EGNMenuAction::ResetRebinds, EGNMenuRowBand::Secondary);
		}
		// Back LAST on this page as on every other. A player who walked onto a
		// controls screen and found the exit above eleven rows they did not want
		// would learn the wrong thing about it.
		AddRow(EGNMenuAction::Back, EGNMenuRowBand::Secondary);
		break;

	case EGNMenuPage::Credits:
		// The credits themselves: heading plus one line per table row, as TEXT
		// BLOCKS. Not rows, and that is the same rule the legend set - a row is
		// a button with a value column and a click, none of which a credit line
		// has, and nine non-selectable rows would be nine focus stops on nine
		// paragraphs. The page's row count stays ONE, and the test asserts it.
		AddCreditsSection();

		// Back last, and the only row. Outside any model guard: the credits
		// table is static, so this page builds the same way with or without a
		// subsystem - and a page with no way out would be the soft-lock the
		// w73 fix exists for.
		AddRow(EGNMenuAction::Back, EGNMenuRowBand::Secondary);
		break;
	}


	// NOT const, because RefreshFromMenu writes the value text. The previous
	// version ranged over const pointers and could not call it.
	for (UGNMenuRowWidget* Row : Rows)
	{
		if (Row != nullptr)
		{
			Row->RefreshFromMenu();
		}
	}
}

void UGNMenuWidget::AddControlsLegendSection()
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return;
	}

	const bool bRussian = (ResolveLanguage() == EGNMenuLanguage::Russian);
	const TArray<FGNControlLegendRow>& Legend = AGNCharacter::ControlLegend();

	// The heading, in ROW-sized type and the label colour. Not a second title: a
	// 46px line here would compete with the page's own title, and the type
	// scale's whole hierarchy exists to stop two sizes fighting on one screen.
	UTextBlock* Heading = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuControlsHeading"));
	if (Heading != nullptr)
	{
		Heading->SetText(FText::FromString(bRussian ? TEXT("Управление") : TEXT("Controls")));
		Heading->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Row));
		Heading->SetColorAndOpacity(FSlateColor(Palette.Label));
		if (UVerticalBoxSlot* HeadingSlot = PageBox->AddChildToVerticalBox(Heading))
		{
			// ? FOUR GROUP GAPS, NOT FOUR ROW GAPS. The first version wrote
			// SlotTopPaddingFor(Secondary) * 4, and Secondary is RowGap = 2px, so
			// the "section break" was 8px: the shipped frame put "Управление"
			// close enough under "Калибровка нитс" that it read as part of that
			// row. A row gap separates two rows; a section is a GroupGap (8px),
			// and four of those is 32 - the same unit the destructive band uses
			// to say "this row is not like the others", multiplied because a
			// section is a bigger claim than a row. The two figures are read from
			// LegendSectionGap/LegendBlockPad, so GetContentHeight cannot disagree.
			HeadingSlot->SetPadding(FMargin(0.0f,
				GNMenuLayout::LegendSectionGap(), 0.0f, GNMenuLayout::LegendBlockPad()));
			HeadingSlot->SetHorizontalAlignment(HAlign_Left);
			HeadingSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
		++ControlsLegendLineCount;
	}

	// One line per verb: the keys, then the verb, in the VALUE face - cool
	// against the warm labels above, which is the same "this is data beside a
	// name" rule the settings rows follow.
	FString Body;
	for (const FGNControlLegendRow& Row : Legend)
	{
		// The label, which is not always the caps: "arrows" and "mouse" are
		// WORDS, and on a Russian page they were the only two English words on an
		// otherwise translated screen - measured in the first frame of this
		// section, Research/evidence/w89_settings_legend_before_ru.png. KeysRu is
		// empty for every label that is a key cap, because "F" is "F" in both.
		Body += (bRussian && !Row.KeysRu.IsEmpty()) ? Row.KeysRu : Row.Keys;
		Body += TEXT("  —  ");
		Body += bRussian ? Row.VerbRu : Row.VerbEn;
		Body += TEXT("\n");
		++ControlsLegendLineCount;
	}
	// ? NO TRAILING NEWLINE. The loop appends one after every line, so the block
	// would end with an empty tenth line that nothing counts - and an under-count
	// is the unsafe direction on the one page whose height is compared against a
	// frame. Rendered impact of the empty line was UNVERIFIED; removing it costs
	// nothing either way.
	Body.RemoveFromEnd(TEXT("\n"));
	ControlsLegendBody = Body;

	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuControlsLegend"));
	if (Block != nullptr)
	{
		Block->SetText(FText::FromString(Body));
		Block->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Value));
		Block->SetColorAndOpacity(FSlateColor(Palette.Value));
		// No wrapping: every line is short, and a wrapped key line would break
		// the one-to-one reading between a key and its verb.
		Block->SetAutoWrapText(false);
		if (UVerticalBoxSlot* BlockSlot = PageBox->AddChildToVerticalBox(Block))
		{
			BlockSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNMenuLayout::LegendBlockPad()));
			BlockSlot->SetHorizontalAlignment(HAlign_Left);
			BlockSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
	}
}

void UGNMenuWidget::AddObjectiveSection()
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return;
	}

	const bool bRussian = (ResolveLanguage() == EGNMenuLanguage::Russian);

	// The heading, announced exactly as the controls legend's is: row-sized type in
	// the label colour, on the same section gap. A section is not a second title.
	UTextBlock* Heading = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuObjectiveHeading"));
	if (Heading != nullptr)
	{
		Heading->SetText(FText::FromString(bRussian ? TEXT("Задача") : TEXT("Objective")));
		Heading->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Row));
		Heading->SetColorAndOpacity(FSlateColor(Palette.Label));
		if (UVerticalBoxSlot* HeadingSlot = PageBox->AddChildToVerticalBox(Heading))
		{
			HeadingSlot->SetPadding(FMargin(0.0f,
				GNMenuLayout::LegendSectionGap(), 0.0f, GNMenuLayout::LegendBlockPad()));
			HeadingSlot->SetHorizontalAlignment(HAlign_Left);
			HeadingSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
		++ObjectiveLineCount;
	}

	// ⛔ THE SENTENCE IS NOT WRITTEN HERE. It is UGNHudWidget::ObjectiveTextForLanguage's
	// own string - the same call the HUD makes when it reveals the objective at the end
	// of the intro - so the page and the HUD cannot drift. A second hand-written copy is
	// the "help text that describes verbs the game does not bind" defect, one screen over.
	const FText Line = UGNHudWidget::ObjectiveTextForLanguage(bRussian);
	ObjectiveLine = Line;
	// The body line counts even if the block fails to construct, for the legend's
	// reason: the counter feeds GetContentHeight, and an under-count is the unsafe
	// direction on the one page whose height is compared against a frame.
	++ObjectiveLineCount;

	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuObjectiveLine"));
	if (Block != nullptr)
	{
		Block->SetText(Line);
		Block->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Value));
		Block->SetColorAndOpacity(FSlateColor(Palette.Value));
		// No wrapping, for the legend's reason: the sentence is one measured line at
		// this page's width, and ObjectiveLineCount prices it as one. A wrap would be a
		// second line the height arithmetic cannot see, and an under-count is the unsafe
		// direction on the one page whose height is compared against a frame.
		Block->SetAutoWrapText(false);
		if (UVerticalBoxSlot* BlockSlot = PageBox->AddChildToVerticalBox(Block))
		{
			BlockSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNMenuLayout::LegendBlockPad()));
			BlockSlot->SetHorizontalAlignment(HAlign_Left);
			BlockSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
	}
}

void UGNMenuWidget::AddCreditsSection()
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return;
	}

	const bool bRussian = (ResolveLanguage() == EGNMenuLanguage::Russian);

	// The heading, announced exactly as the controls legend's is: row-sized type
	// in the label colour, on the same section gap. A section is not a second
	// title - the page's own 46px title already says "Credits", and a second
	// left-aligned line at that size would compete with it.
	UTextBlock* Heading = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuCreditsHeading"));
	if (Heading != nullptr)
	{
		Heading->SetText(FText::FromString(
			bRussian ? TEXT("Благодарности") : TEXT("Acknowledgements")));
		Heading->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Row));
		Heading->SetColorAndOpacity(FSlateColor(Palette.Label));
		if (UVerticalBoxSlot* HeadingSlot = PageBox->AddChildToVerticalBox(Heading))
		{
			HeadingSlot->SetPadding(FMargin(0.0f,
				GNMenuLayout::LegendSectionGap(), 0.0f, GNMenuLayout::LegendBlockPad()));
			HeadingSlot->SetHorizontalAlignment(HAlign_Left);
			HeadingSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
		++CreditsLineCount;
	}

	// ⛔ THE LINES COME FROM THE TABLE, NOT FROM THIS LOOP. Writing them here -
	// or worse, in two places per language - is the "two sources that drift"
	// defect this file's label tables already rejected. GNMenuCreditLines() is
	// the one list; the test compares the rendered block back to it line by
	// line, so a line added to the table appears on screen with no change here
	// and a line the page invented would fail the comparison.
	FString Body;
	for (const FGNCreditLine& Line : GNMenuCreditLines())
	{
		Body += bRussian ? Line.TextRu : Line.TextEn;
		Body += TEXT("\n");
		// Counted per line rather than from the table's Num(): the counter feeds
		// GetContentHeight, and an under-count is the unsafe direction on a page
		// whose height arithmetic is compared against a frame.
		++CreditsLineCount;
	}
	// No trailing newline: the loop appends one after every line, so the block
	// would end with an empty line nothing counts. Same fix, same reason, as the
	// controls legend above.
	Body.RemoveFromEnd(TEXT("\n"));
	CreditsBody = Body;

	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuCreditsBody"));
	if (Block != nullptr)
	{
		Block->SetText(FText::FromString(Body));
		Block->SetFontSize(static_cast<float>(GNMenuLayout::TypeScale().Value));
		Block->SetColorAndOpacity(FSlateColor(Palette.Value));
		// No wrapping: every line is short, and the line count is what prices
		// the block - a wrapped line would be a second line the height
		// arithmetic cannot see, and an under-count is the unsafe direction.
		Block->SetAutoWrapText(false);
		if (UVerticalBoxSlot* BlockSlot = PageBox->AddChildToVerticalBox(Block))
		{
			BlockSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNMenuLayout::LegendBlockPad()));
			BlockSlot->SetHorizontalAlignment(HAlign_Left);
			BlockSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
		}
	}
}

UGNMenuRowWidget* UGNMenuWidget::MakeRow()
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return nullptr;
	}

	// CreateWidget is the correct construction and the one gameplay uses, but it
	// needs an owning player or a world: it resolves them from GEngine's world
	// contexts. In a commandlet or a test there is neither and it returns null,
	// which would leave the menu rowless with no error at all. So fall back to
	// NewObject, which is a legitimate UUserWidget construction for a UMG TREE -
	// it has no Slate widget until TakeWidget, and nothing here needs one.
	UGNMenuRowWidget* Row = CreateWidget<UGNMenuRowWidget>(GetOwningPlayer());
	if (Row == nullptr)
	{
		Row = NewObject<UGNMenuRowWidget>(this);
	}

	// ⛔ NO EnsureTree HERE, AND THE COMMENT THAT USED TO SIT ABOVE IT WAS THE
	// EXACT INVERSE OF THE CODE. It said "Configure BEFORE it is added, so
	// BuildTree creates the widgets this row's shape needs" - while calling
	// BuildTree on a row whose Page was still the default.
	//
	// Building here is what froze every row into the MainMenu shape. The explicit
	// call was a no-op anyway: UUserWidget::CreateWidget already called
	// Initialize() (UserWidget.cpp:2816) INSIDE the call above, Initialize called
	// BuildTree, bTreeBuilt was already true, and BuildTree returned at its first
	// guard. So it changed nothing in game and only did something in a test -
	// where CreateWidget returns null and MakeRow takes the NewObject path.
	//
	// Which is precisely the false green: a fix that only moves this line gets a
	// green contract test and a still-broken game, because the test and the game
	// construct rows by different routes. Configure() now owns the shape, because
	// it is the first place that knows the page - see UGNMenuRowWidget::Configure.
	return Row;
}

UGNMenuRowWidget* UGNMenuWidget::AttachRow(UGNMenuRowWidget* Row, EGNMenuRowBand Band)
{
	if (Row == nullptr || PageBox == nullptr)
	{
		return nullptr;
	}
	if (Row->GetBuiltWidgetCount() == 0)
	{
		// A cheap brake on a silent no-op: a row that built nothing is an
		// invisible line. EnsureTree is idempotent, so this costs nothing when the
		// tree is already up. A NET, not the fix - Configure's teardown is.
		Row->EnsureTree();
	}
	// The golden-ratio phase is keyed on the row's POSITION, and it has to be read
	// before Rows.Add so a row gets the phase of the slot it is landing in.
	Row->SetAnimPhase(GNMenuWidgetPrivate::AnimPhaseForRow(Rows.Num()));
	// The page is a real answer only once the model has been read, so the resting
	// appearance is applied with the row already knowing whether it is refused.
	Row->SetVisualInput(false, false, false, Row->IsRowEnabled());

	// The COLOUR band, pushed from the same value that decides the row's spacing.
	// One source: EGNMenuRowBand is the page's layout enum and
	// EGNMenuButtonBand is the animation's colour enum, and this is the only
	// place the two are mapped. Before this call existed the animation's Band
	// stayed Primary for every shipped row, so Quit differed from Play by an 8 px
	// gap and nothing else.
	Row->SetBand(Band == EGNMenuRowBand::Destructive
		? EGNMenuButtonBand::Destructive
		: EGNMenuButtonBand::Primary);

	if (UVerticalBoxSlot* RowSlot = PageBox->AddChildToVerticalBox(Row))
	{
		// Renamed from Slot: UWidget has a Slot MEMBER (C4458 "declaration of
		// 'Slot' hides class member"), and shadowing it inside a UUserWidget
		// method is the kind of shadow that later reads as a null dereference.
		//
		// The padding IS the band, and it is TOP-ONLY. FMargin(Horizontal,
		// Vertical) sets BOTH Top and Bottom (Margin.h:58-64), so the old
		// two-argument form applied the gap above the row AND below it - every
		// inter-row gap was twice the policy, and PageContentHeight counted it
		// once. FMargin(Left, Top, Right, Bottom) with only Top set is the form
		// that matches the function's name and the model: 2px for an ordinary
		// row, four times that above a row that ends the player's session.
		RowSlot->SetPadding(FMargin(
			0.0f, GNMenuLayout::SlotTopPaddingFor(Band), 0.0f, 0.0f));
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
		RowSlot->SetSize(FSlateChildSize(ESlateSizeRule::Automatic));
	}
	Rows.Add(Row);
	// Parallel to Rows. The layout band stays here because it is a property of
	// the PAGE's grouping, not of the row; the row's animation only receives the
	// COLOUR decision above, through SetBand. Keeping the layout copy here is
	// what lets SlotTopPaddingFor stay a pure function of the page's bands.
	RowBands.Add(Band);
	return Row;
}

UGNMenuRowWidget* UGNMenuWidget::AddRow(EGNMenuAction Action, EGNMenuRowBand Band)
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return nullptr;
	}
	UGNMenuRowWidget* Row = MakeRow();
	if (Row == nullptr)
	{
		return nullptr;
	}
	// Configure BEFORE the row is added, and Configure is also what (re)builds the
	// tree - see UGNMenuRowWidget::Configure. The old comment claimed this
	// ordering protected the row's shape; it did not, because the tree had already
	// been built by CreateWidget one call earlier, with the default page.
	//
	// The kind below is a KNOWN HAZARD and is documented rather than fixed here:
	// AddRow hands its Back row EGNSettingKind::DisplayMode, which is member 0 of
	// the enum and a real, selectable entry in the model's reading order. So any
	// future dispatch that consults the kind on an ACTION row silently finds a
	// valid setting and writes it. Making that unrepresentable needs an
	// EGNSettingKind::None threaded through DescribeSetting, SelectSetting and
	// every switch on the enum - a real change with a real blast radius, and
	// out of scope for the fix that closed the soft-lock. Fix 2 makes it
	// unreachable; the test SettingsBackRowNavigatesInsteadOfCycling makes it
	// VISIBLE.
	Row->Configure(Page, Action, EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
	return AttachRow(Row, Band);
}

UGNMenuRowWidget* UGNMenuWidget::AddDiscreteRow(EGNSettingKind Kind)
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return nullptr;
	}
	UGNMenuRowWidget* Row = MakeRow();
	if (Row == nullptr)
	{
		return nullptr;
	}
	// A discrete row passes its kind in the SETTING slot; the scalar slot is left
	// at its default and bIsScalarRow is false, which is the whole of the
	// discrete/scalar decision. It is passed EXPLICITLY rather than inferred: both
	// enums have a member 0 that is a real setting, so no lookup can tell a
	// discrete row from a scalar one by looking at the kinds.
	Row->Configure(Page, EGNMenuAction::None, Kind, EGNScalarKind::HDRPaperWhiteNits, /*bInIsScalarRow*/ false);
	// Secondary, STATED. No settings row is destructive - none of them ends the
	// session - and writing the band out rather than relying on the default is the
	// difference between the next reader being told and the next reader guessing.
	return AttachRow(Row, EGNMenuRowBand::Secondary);
}

UGNMenuRowWidget* UGNMenuWidget::AddScalarRow(EGNScalarKind Kind)
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return nullptr;
	}
	UGNMenuRowWidget* Row = MakeRow();
	if (Row == nullptr)
	{
		return nullptr;
	}
	// bIsScalarRow TRUE is the only thing that makes this a scalar row. Before it
	// was stated, this row carried EGNSettingKind::DisplayMode as well, and
	// DisplayMode is member 0 of the discrete enum AND a real entry in the
	// model's discrete list - so RefreshFromMenu and HandleClicked both matched
	// it against the DISCRETE branch, and all three HDR rows on the settings page
	// displayed, labelled and wrote the display mode.
	Row->Configure(Page, EGNMenuAction::None, EGNSettingKind::DisplayMode, Kind, /*bInIsScalarRow*/ true);
	return AttachRow(Row, EGNMenuRowBand::Secondary);
}

UGNMenuRowWidget* UGNMenuWidget::AddRebindRow(FName ActionName)
{
	if (PageBox == nullptr || WidgetTree == nullptr)
	{
		return nullptr;
	}
	UGNMenuRowWidget* Row = MakeRow();
	if (Row == nullptr)
	{
		return nullptr;
	}
	// The verb name IS the row's model. ConfigureRebindRow routes through the one
	// Configure so the value-column shape decision stays in RowWantsValueColumn,
	// and states the rebind name rather than letting any caller infer it from the
	// page - see the Controls arm there.
	Row->ConfigureRebindRow(Page, ActionName);
	return AttachRow(Row, EGNMenuRowBand::Secondary);
}

void UGNMenuWidget::ShowPage(EGNMenuPage InPage)
{
	Page = InPage;

	// The result page's copy is the OUTCOME, and the widget cannot derive it
	// from the page. Read it from the subsystem at the one moment the page is
	// shown, so the widget never holds a stale verdict - and leave whatever a
	// caller set with SetNightResult alone when there is no subsystem (the
	// render tests' case, where there is no GameInstance at all).
	if (InPage == EGNMenuPage::NightResult)
	{
		if (const UGNMenuSystem* const Menu = ResolveMenu())
		{
			NightResult = Menu->GetNightResult();
		}
	}
	// Build the tree if Initialize has not run yet, so ShowPage is safe to call
	// on a freshly constructed widget rather than assuming an order.
	BuildTree();

	// ⛔ THE TITLE, THE EYEBROW AND THE SUBTITLE ARE THREE SEPARATE QUESTIONS.
	//
	// They used to be one: TitleText->SetText(GNMenuTextForPage(Page)), and
	// GNMenuTextForPage returned the enum's DisplayName, so the main menu's
	// headline was the words "Main Menu". A title screen whose largest text is the
	// name of the widget is telling the player what they are looking at instead
	// of what the game is - and the game's name is the one string on this screen
	// that is not optional.
	//
	// Each is asked once here and each has its own function, because the three
	// answers are genuinely different: the title is the game's name on the two
	// pages a player lands on, the eyebrow is a date on one and the word "paused"
	// on the other, and the subtitle is the game's name in the other language.
	// The settings page keeps its own name as the title, because a settings screen
	// with the game's name in 46px above a list of frame-rate options is a splash
	// screen wearing a menu's clothes.
	const EGNMenuLanguage Language = ResolveLanguage();
	if (TitleText != nullptr)
	{
		TitleText->SetText(TitleTextForPage());
	}
	if (EyebrowText != nullptr)
	{
		// An EMPTY text, not a blank one: a text block with no text and a text
		// block that was never created are different outcomes, and GetRenderedText
		// is what lets a test tell them apart.
		const FText Eyebrow = EyebrowTextForPage();
		EyebrowText->SetText(Eyebrow);
		EyebrowText->SetVisibility(Eyebrow.IsEmpty() ? ESlateVisibility::Collapsed
			: ESlateVisibility::SelfHitTestInvisible);
	}
	if (SubtitleText != nullptr)
	{
		const FText Subtitle = SubtitleTextForPage();
		SubtitleText->SetText(Subtitle);
		SubtitleText->SetVisibility(Subtitle.IsEmpty() ? ESlateVisibility::Collapsed
			: ESlateVisibility::SelfHitTestInvisible);
	}

	RebuildRows();

	// The selection starts on the first selectable row, and it is set HERE rather
	// than left at INDEX_NONE because a menu whose keyboard selection starts
	// nowhere is a menu with no keyboard: the focus state exists in the row's
	// animation and nothing in the project ever put a row into it, so a player
	// with a gamepad had hover-only or nothing at all.
	//
	// ? AND IT IS CLEARED FIRST, BECAUSE MoveSelection(0) IS NOT "GO TO THE
	// TOP". That was the bug this line used to have, and it was invisible in
	// every screenshot.
	//
	// MoveSelection walks RELATIVE: with a live index it takes its live-index
	// branch and adds one, because Delta >= 0 reads as "down" to a function whose
	// only inputs are an index, a delta and a step. So calling it with 0 on a page
	// change advanced the selection ONE ROW rather than re-arming it, and the
	// paragraph above - "the selection starts on the first selectable row" - was
	// simply not true of any page the player arrived at with a selection already
	// somewhere else. Measured: navigate the main menu down to row 1, open the
	// pause page, and row 2 is selected. On the pause page row 2 is Abandon
	// Night, so the first keypress a gamepad player makes after pausing is a
	// destructive one they did not aim at.
	//
	// Clearing to INDEX_NONE first routes through the FROM-NOTHING branch
	// instead, which is the branch that actually means "from nothing" and which
	// already skips refused rows. The index is stale by construction here anyway - RebuildRows
	// above replaced the whole Rows array - so keeping it across a page change was
	// never a preservation of anything.
	SelectedRowIndex = INDEX_NONE;
	MoveSelection(0);

	// And the entrance, armed LAST, after the rows exist, because ApplyReveal walks
	// them and an empty row list would make the entrance do nothing on the first
	// page and then work on every page after.
	Reveal = 0.0f;
	ApplyReveal();

	// One log line per page change, in the project's own category, because "the
	// menu opened" is otherwise indistinguishable from "the menu opened with
	// nothing on it" and the second is the defect this file is about. The row
	// count and the language are in it because both are things a log reader
	// cannot get any other way. AFTER RebuildRows, so the count is the count.
	UE_LOG(LogGNLog, Display, TEXT("[GNLog] menu page=%s lang=%d title='%s' rows=%d"),
		*UEnum::GetValueAsString(Page), static_cast<int32>(Language),
		*TitleTextForPage().ToString(), Rows.Num());
}

FText UGNMenuWidget::TitleTextForPage() const
{
	// The result travels with the page. Passing it rather than letting the copy
	// function read a member is what makes "the win screen says you were caught"
	// impossible to reach and trivial to test.
	return GNMenuTextForPage(Page, ResolveLanguage(), NightResult);
}

FText UGNMenuWidget::EyebrowTextForPage() const
{
	const EGNMenuLanguage Language = ResolveLanguage();
	if (Page == EGNMenuPage::Settings || Page == EGNMenuPage::Controls)
	{
		// Nothing. Both of these pages overflow - Settings with its settings list
		// and legend, Controls with eleven verbs plus Reset and Back - and every
		// pixel added above their rows is a pixel taken from the scroll area.
		return FText::GetEmpty();
	}
	if (Page == EGNMenuPage::Credits)
	{
		// Nothing, and for a different reason: the eyebrow's job on the two pages
		// that have one is to say which frame this is (1979 / Paused). A credits
		// page is not a frame of the fiction - "1979" above a list of licences
		// would read as another credit line, and a wrong one.
		return FText::GetEmpty();
	}
	if (Page == EGNMenuPage::PauseMenu)
	{
		// The word a paused game says. On the main menu the eyebrow is the DATE
		// instead, because a title screen that says "paused" above a list of
		// Play/Settings/Quit is a lie - the player is not in a paused game yet,
		// they are at the front door.
		return GNMenuTextForPaused(Language);
	}
	if (Page == EGNMenuPage::NightResult)
	{
		// Nothing above the result. The eyebrow's job on the other pages is to
		// say which frame this is (1979 / Paused); this page's title already IS
		// the frame, and a second label above it would be the widget introducing
		// the sentence it is about to say.
		return FText::GetEmpty();
	}
	// CultureInvariant because a year is the same word in both languages, and
	// because this is the project's setting as its own AGENTS.md states it: a
	// rain-soaked Soviet-styled park and factory, 1979. No month, no city, no
	// district - an invented place on a title screen is lore the rest of the game
	// then has to agree with, and GDD.md is not readable in this checkout
	// (double-encoded, measured) so nothing beyond the year could be sourced.
	return FText::AsCultureInvariant(TEXT("1979"));
}

FText UGNMenuWidget::SubtitleTextForPage() const
{
	const EGNMenuLanguage Language = ResolveLanguage();
	if (Page == EGNMenuPage::Controls)
	{
		// The ONE page whose interaction is not "click a row and something
		// obvious happens": a rebind row arms a capture and then waits for a key,
		// and a player who has never seen that flow needs the instruction before
		// they press something. The sentence is short on purpose - the row itself
		// says "press a key" while it is armed.
		return GNMenuLocPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "ControlsHint",
				"Choose a row, then press the new key. Esc cancels."),
			TEXT("Выберите строку и нажмите новую клавишу. Esc отменяет."), Language);
	}
	if (Page == EGNMenuPage::Settings)
	{
		return FText::GetEmpty();
	}
	if (Page == EGNMenuPage::Credits)
	{
		// The subtitle is the game's name in the other language on the pages that
		// carry the title lockup. This page's title is its own name, like Settings
		// and Controls, so there is no lockup to complete - and a credits roll
		// that opened with the game telling you its own name twice would be the
		// splash-screen mistake the title comments warn about, one page over.
		return FText::GetEmpty();
	}
	if (Page == EGNMenuPage::NightResult)
	{
		// The subtitle is the SENTENCE under the verdict, and on this page it is
		// the only place the outcome is stated in full: the title is two words
		// and the rows are commands. Same three-way split as the title, for the
		// same reason - a result page with no result must not guess.
		switch (NightResult)
		{
		case EGNMenuResult::Survived:
			return GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "ResultSurvivedLine", "You made it to six o'clock."),
				TEXT("Вы дожили до шести утра."), Language);
		case EGNMenuResult::Caught:
			return GNMenuLocPrivate::Translate(
				NSLOCTEXT("GrandpaNight", "ResultCaughtLine", "Grandpa caught you."),
				TEXT("Дед догнал вас."), Language);
		case EGNMenuResult::None:
			break;
		}
		return GNMenuLocPrivate::Translate(
			NSLOCTEXT("GrandpaNight", "ResultUnknownLine", "The night is over."),
			TEXT("Ночь окончена."), Language);
	}
	return GNMenuTextForGameTitleSubtitle(Language);
}

EGNMenuLanguage UGNMenuWidget::ResolveLanguage() const
{
	// Three steps, in this order, and the order is the whole design:
	//   1. an explicit override, which only a test or a preview sets;
	//   2. the voice subsystem, which is the project's own record of what language
	//      the game is in - it is the thing the subtitles already answer in, so
	//      the menu agreeing with it is the menu being consistent rather than the
	//      menu inventing a second language setting;
	//   3. English, because with no world there is nothing to read and inventing
	//      a preference is worse than admitting there isn't one.
	if (GNMenuLoc::HasOverride())
	{
		return GNMenuLoc::GetOverride();
	}
	if (const UWorld* World = GetWorld())
	{
		if (const UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			return (Voice->GetLanguage() == EGNAudioLanguage::English)
				? EGNMenuLanguage::English : EGNMenuLanguage::Russian;
		}
	}
	return EGNMenuLanguage::English;
}

FString UGNMenuWidget::GetRenderedText(const FName WidgetName) const
{
	// Named lookup, not a member read, for the same reason the tests read the
	// label out of the tree by name: a function that returned TitleText's text
	// would be asserting that the member is set, and the question here is whether
	// the widget the screen draws is the one holding the string.
	if (WidgetTree == nullptr)
	{
		return FString();
	}
	if (const UTextBlock* Block = Cast<UTextBlock>(WidgetTree->FindWidget(WidgetName)))
	{
		return Block->GetText().ToString();
	}
	return FString();
}

void UGNMenuWidget::ApplySlateFocus()
{
	if (SelectedRowIndex < 0 || SelectedRowIndex >= Rows.Num())
	{
		bFocusRequestPending = false;
		return;
	}
	UGNMenuRowWidget* const Row = Rows[SelectedRowIndex].Get();
	if (Row == nullptr)
	{
		bFocusRequestPending = false;
		return;
	}
	if (UButton* RowButton = Row->GetButton())
	{
		// ⛔ GUARDED. The comment that used to stand here claimed the call "does
		// nothing there and says nothing, which is correct". The second half is
		// FALSE and it is what failed 14 tests.
		//
		// UWidget::SetUserFocus does not quietly no-op on a null controller. It
		// raises an ERROR: `FMessageLog("PIE").Error()->AddToken(... LOCTEXT(
		// "NoPlayerControllerToFocus", "The PlayerController is not a valid local
		// player so it can't focus on "))->AddToken(FUObjectToken::Create(this))`
		// (Components/Widget.cpp:703-710, inside `#if !(UE_BUILD_SHIPPING ||
		// UE_BUILD_TEST)`).
		//
		// Three measured details of that line, all of which had to be true before
		// I believed it: it is an FMessageLog, which is where the `PIE:` log
		// category in the failure comes from - the category is NOT "PIE" as a
		// UE_LOG category and no such category exists in the engine; the text is
		// an LOCTEXT, which is why it arrives in Russian on this machine's
		// editor locale and why it is mojibake in the log; and the FUObjectToken
		// is why the message ends in the focused widget's name, `GNMenuRowButton`.
		//
		// And an Error logged inside an automation window fails the test that
		// produced it, whatever the assertions said - measured on
		// _staging/testrun_wave_aaa.log: 14 NightWithGrandpa.Menu.Widget tests
		// failed on this line alone, every assertion passing.
		//
		// So the request is made only when there is a controller to make it to.
		// SelectedRowIndex holds the selection either way, which is what
		// MenuSelectionStartsOnAPrimaryRow asserts; asserting a Slate side effect
		// from a test that has no Slate would still be asserting a fiction, and
		// the guard is what lets the rest of the suite see that distinction.
		if (APlayerController* const OwningPlayer = GetOwningPlayer())
		{
			// ⛔ THE SLATE WIDGET MAY NOT EXIST YET. ShowPage arms the selection
			// BEFORE the GameMode's AddToPlayerScreen (GrandpaNightGameMode.cpp
			// :852 vs :863), and UWidget::SetUserFocus runs its body only when
			// GetCachedWidget() is valid (Widget.cpp:713-714, no else). The old
			// call was therefore dropped without an error and nothing re-issued
			// it. Record the request and let NativeTick retry.
			if (RowButton->GetCachedWidget().IsValid())
			{
				RowButton->SetUserFocus(OwningPlayer);
				bFocusRequestPending = false;
			}
			else
			{
				bFocusRequestPending = true;
			}
		}
		else
		{
			// No controller: nothing to focus, and no later tick can conjure one.
			bFocusRequestPending = false;
		}
	}
}

void UGNMenuWidget::MoveSelection(int32 Delta)
{
	// ⛔ A SELECTION THAT CAN LAND ON A REFUSED ROW IS A SELECTION THAT LOOKS LIKE
	// IT ACCEPTS INPUT AND DOES NOTHING.
	//
	// The settings page has rows the model refuses - HDR calibration on a display
	// that does not support it - and a Down key that walks onto one and stops
	// there is indistinguishable, to a player, from a broken menu. So the walk
	// skips them, and it is bounded: a page where EVERY row is refused has no
	// selection at all, which is the honest answer, and the loop below proves it
	// terminates rather than spinning.
	const int32 Count = Rows.Num();
	if (Count <= 0)
	{
		SelectedRowIndex = INDEX_NONE;
		return;
	}

	// From nothing, Down lands on the first selectable row and Up on the last -
	// the two conventions every menu uses, and both of them are a claim about
	// intent rather than about arithmetic.
	if (SelectedRowIndex == INDEX_NONE)
	{
		for (int32 Probe = 0; Probe < Count; ++Probe)
		{
			const int32 Candidate = (Delta >= 0) ? Probe : (Count - 1 - Probe);
			const UGNMenuRowWidget* const Row = Rows[Candidate].Get();
			if (Row != nullptr && Row->IsRowEnabled())
			{
				SelectedRowIndex = Candidate;
				ApplySlateFocus();
				return;
			}
		}
		SelectedRowIndex = INDEX_NONE;
		return;
	}

	int32 Candidate = SelectedRowIndex;
	for (int32 Step = 0; Step < Count; ++Step)
	{
		// Wrapping, not clamping. A menu that stops at the ends needs a second
		// thought from the player and reads as a list with a bottom.
		Candidate = (Candidate + (Delta >= 0 ? 1 : -1) + Count) % Count;
		UGNMenuRowWidget* const Row = Rows[Candidate].Get();
		if (Row != nullptr && Row->IsRowEnabled())
		{
			SelectedRowIndex = Candidate;
			ApplySlateFocus();
			return;
		}
	}
	// Every row on the page is refused. The selection stays where it was rather
	// than parking on a greyed row, and this is the only way out of the loop.
}

bool UGNMenuWidget::ActivateSelection()
{
	if (SelectedRowIndex < 0 || SelectedRowIndex >= Rows.Num())
	{
		return false;
	}
	UGNMenuRowWidget* const Row = Rows[SelectedRowIndex].Get();
	if (Row == nullptr || !Row->IsRowEnabled())
	{
		return false;
	}
	// Row->Activate, which is HandleClicked. Not a second dispatcher: see the note
	// on UGNMenuRowWidget::Activate. A keyboard press and a mouse click must not
	// be able to disagree about what a row does, and the only way to guarantee
	// that is for there to be one of them.
	Row->Activate();
	return true;
}

void UGNMenuWidget::ApplyReveal()
{
	// The entrance, written onto UWidget-level render properties.
	//
	// ⛔ UWidget::SetRenderOpacity AND NOT a colour on the text. A fade by
	// multiplying the text's colour toward the backdrop is a fade that changes
	// the CONTRAST as it goes, so a label is briefly unreadable while it arrives
	// and the accessibility floor the whole palette was built to clear is not
	// held for the duration of the animation. Render opacity is a separate
	// multiplier applied at composite time, so the arrival dims the whole row
	// together and the text's own colour - and therefore its contrast - is
	// exactly what the palette says at every point of the animation.
	//
	// The rows are staggered, which is the whole of the entrance's character: a
	// page whose rows arrive together is a page that blinks. The stagger is in
	// SECONDS and the per-row curve is evaluated from (Reveal - Index*Stagger),
	// so a row that has not started yet is fully hidden and a row that has
	// finished is fully opaque, with everything between in between.
	const int32 Count = Rows.Num();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		UGNMenuRowWidget* const Row = Rows[Index].Get();
		if (Row == nullptr)
		{
			continue;
		}
		const float Delay = static_cast<float>(Index) * RevealRowStagger;
		// 1 - delay, clamped: a row whose turn has not come is at 0, which is
		// hidden. Note this is a CLAMP of a derived value and not a lookup - the
		// curve itself is the same exponential kernel the rows use, and calling
		// the same public function rather than open-coding a lerp is why the page
		// and the rows cannot drift apart in how they move.
		//
		// ⛔ AND IT IS NORMALISED BY THE REMAINING WINDOW, NOT LEFT AS A PERMANENT
		// OFFSET. The previous form was `Clamp(Reveal - Delay, 0, 1)`, and the
		// comment above it promises "a row that has finished is fully opaque" -
		// which that form CANNOT deliver, for any row with a non-zero delay.
		// `Reveal` is an exponential that asymptotes to 1.0 and never exceeds it,
		// so row 1 topped out at 1 - 0.035 = 0.965 and row 2 at 0.930, forever.
		// Measured on _staging/testrun_wave_aaa.log before this change: row 0
		// 0.973652, row 1 0.938652, row 2 0.903652 - the differences are exactly
		// RevealRowStagger, which is the signature of a stuck offset rather than
		// of a row still travelling. The consequence is not cosmetic: those rows
		// sit permanently 3.5% and 7% translucent and 0.42px and 0.84px below
		// their resting line, so the menu never finishes arriving - the soft-lock
		// shape this whole function exists to prevent.
		//
		// Dividing by the window that is left AFTER the delay makes the delay a
		// start offset instead of a ceiling: row Index runs its own copy of the
		// curve across [Delay, 1] and reaches 1.0 exactly when the page does.
		// The stagger is preserved - it is still a head start, which is what
		// MenuEntranceArrivesAndIsReversible's "the rows do not all arrive at the
		// same moment" assertion measures, and that assertion still holds because
		// at any Reveal < 1 the higher rows are still proportionally behind.
		const float Remaining = FMath::Max(1.0f - Delay, UE_KINDA_SMALL_NUMBER);
		const float RowReveal = FMath::Clamp((Reveal - Delay) / Remaining, 0.0f, 1.0f);
		Row->SetRenderOpacity(RowReveal);
		// Twelve pixels of travel, from below. The row slides UP into place, which
		// is the direction that reads as "arriving" rather than "leaving".
		Row->SetRenderTranslation(FVector2D(0.0f,
			(1.0f - RowReveal) * RevealRowTravel));
	}

	// The furniture arrives as one lockup, with no stagger: the eyebrow, the title
	// and the subtitle are a single thought, and staggering them would make the
	// title arrive after the thing that explains it.
	if (TitleText != nullptr)
	{
		TitleText->SetRenderOpacity(Reveal);
	}
	if (EyebrowText != nullptr)
	{
		// Multiplied by its own visibility, which ShowPage may have collapsed. A
		// collapsed widget that is given an opacity is still collapsed, so this is
		// harmless - and doing it unconditionally means ApplyReveal never has to
		// know whether the page has an eyebrow.
		EyebrowText->SetRenderOpacity(Reveal);
	}
	if (SubtitleText != nullptr)
	{
		SubtitleText->SetRenderOpacity(Reveal);
	}
	if (TitleRule != nullptr)
	{
		TitleRule->SetRenderOpacity(Reveal);
	}

	// THE SECTIONS ARRIVE WITH THE FURNITURE. The controls legend and the pause
	// page's objective are plain column children with default opacity, so
	// without this the rows faded and slid in while a fully painted objective sat
	// beside them - the "furniture arrives as one lockup" rule above did not
	// cover the two sections added after that paragraph was written (RV03 F8).
	//
	// Found by NAME rather than cached in members: RebuildRows replaces the tree
	// per page, and a cached pointer would need resetting on every teardown path
	// or go stale silently. FindWidget reads the CURRENT tree and returns null
	// when a page does not carry the section.
	if (WidgetTree != nullptr)
	{
		static const FName SectionNames[] =
		{
			FName(TEXT("GNMenuControlsHeading")),
			FName(TEXT("GNMenuControlsLegend")),
			FName(TEXT("GNMenuObjectiveHeading")),
			FName(TEXT("GNMenuObjectiveLine"))
		};
		for (const FName& SectionName : SectionNames)
		{
			if (UWidget* const Section = WidgetTree->FindWidget(SectionName))
			{
				Section->SetRenderOpacity(Reveal);
			}
		}
	}
}

void UGNMenuWidget::AdvanceReveal(float Seconds, int32 Steps)
{
	// Subdivided for the same reason UGNMenuRowWidget::AdvanceAppearance is: the
	// kernel is exact in dt only in the limit, and the point of this entry point
	// is that a render test photographs what a player sees rather than what one
	// big step produces.
	Steps = FMath::Max(1, Steps);
	const float Dt = Seconds / static_cast<float>(Steps);
	for (int32 Index = 0; Index < Steps; ++Index)
	{
		// Reused, not reimplemented: GNMenuButtonAnim::SmoothAlpha is the
		// project's frame-rate-independent kernel and this is the same motion, so
		// the page and the rows cannot disagree about what "eases" means. This is a
		// CALL into the animation lane's public function, not a fork of it.
		Reveal += (1.0f - Reveal) * GNMenuButtonAnim::SmoothAlpha(Dt, RevealInRate);
	}
	ApplyReveal();
}

void UGNMenuWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	// A native UUserWidget with no Widget Blueprint counts as requiring a native
	// tick, so this is not dead code in game - and it rides the SAME tick the
	// rows' idle shimmer already rides, so the entrance introduces no failure
	// mode the menu did not already have. The entrance cannot be a new soft-lock
	// for the same reason the shimmer cannot: if Slate stopped ticking this menu,
	// the accent bars would freeze too, and that is a different bug with its own
	// symptom.
	Reveal += (1.0f - Reveal) * GNMenuButtonAnim::SmoothAlpha(InDeltaTime, RevealInRate);
	ApplyReveal();

	// A FOCUS REQUEST MADE BEFORE THE SLATE TREE EXISTED IS RETRIED HERE. The
	// product sequence is ShowPage (which arms the selection) followed by
	// AddToPlayerScreen; the first SetUserFocus runs against a widget with no
	// cached SWidget, and UWidget::SetUserFocus returns silently in that case.
	// ApplySlateFocus clears this flag once the request is actually made.
	if (bFocusRequestPending)
	{
		ApplySlateFocus();
	}
}

float UGNMenuWidget::GetContentHeight() const
{
	// ⛔ IT ASKS THE BANDS THE PAGE ACTUALLY USED, NOT A ZEROED ARRAY.
	//
	// An earlier version of this function passed a `const EGNMenuRowBand[24] = {}`
	// as a stand-in, which meant every row was measured as an ordinary row and
	// the destructive row's extra gap was not counted. The number came out 6px
	// short on a three-row page - small enough to look fine and wrong for exactly
	// the reason this function exists, which is to catch a page that does not
	// fit. RowBands is the array AttachRow filled while placing the rows, so it
	// is the real thing rather than a guess.
	//
	// THE QUESTION THAT REPLACES "COUNT THE FLAT RUNS IN THE FRAMEBUFFER".
	//
	// The 2026-09-30 overflow - at the time 18 rows at 55px plus the title was
	// 1120px on a 720px frame - was found by reading a PNG, because no assertion
	// in the suite could see it: they counted 18 rows and 128 widgets and passed.
	// The page is 24 rows now (1148px of rows alone, 1436 with the legend), so
	// the 1120 figure is HISTORY and must never be the number a fix is sized
	// against. The arithmetic behind the current page lives in one function a
	// test can ask, and the render test's honest move is to compare THAT against
	// a frame height instead of counting bright columns and calling the count
	// "the rows".
	const bool bSettings = (Page == EGNMenuPage::Settings);
	// The result page draws a subtitle but no eyebrow: EyebrowTextForPage
	// returns empty for it and ShowPage collapses that block. Counting an
	// eyebrow that is not drawn over-states the page by one 13px line plus its
	// gap - the safe direction for a "does it fit" test, and the wrong number
	// to hand anything that lays the page out.
	// The controls page joins them: EyebrowTextForPage returns empty for it too,
	// and counting an eyebrow that is not drawn is the same over-statement the
	// sentence above rejects. Its SUBTITLE is real - the "choose a row, then press
	// the new key" line - so bHasSubtitle stays true for it.
	const bool bHasEyebrow = !bSettings && Page != EGNMenuPage::NightResult
		&& Page != EGNMenuPage::Controls && Page != EGNMenuPage::Credits;
	// Credits joins Settings in having NO subtitle: EyebrowTextForPage and
	// SubtitleTextForPage both return empty for it, and counting a line that is
	// not drawn is the over-statement the eyebrow comment above rejects.
	const bool bHasSubtitle = !bSettings && Page != EGNMenuPage::Credits;
	const float RowsHeight = GNMenuLayout::PageContentHeight(Rows.Num(), RowBands.GetData(),
		RowBands.Num(), bHasEyebrow, bHasSubtitle);

	// ? THE LEGEND IS COUNTED HERE BECAUSE IT IS NOT A ROW. It has no action, no
	// value column and no slot padding, so Rows.Num() cannot see it and
	// PageContentHeight cannot know about it. Leaving it out would make the one
	// function whose job is the honest page height under-report the page by the
	// whole block - and the block is ~240px, on the page that already scrolls.
	//
	// The gap above the heading, the line height and the padding are NOT restated
	// here: TextSectionHeight owns them, and the widget's two slots read the same
	// two functions. This used to be a third copy of the formula.
	const float LegendHeight = (ControlsLegendLineCount > 0)
		? GNMenuLayout::TextSectionHeight(ControlsLegendLineCount)
		: 0.0f;

	// The Pause page's objective section, same shape, same function. Zero on
	// every other page, so this costs nothing where it does not apply.
	const float ObjectiveHeight = (ObjectiveLineCount > 0)
		? GNMenuLayout::TextSectionHeight(ObjectiveLineCount)
		: 0.0f;

	// The Credits page's block, same shape a third time and the same function -
	// which is the whole point of TextSectionHeight existing: three sections in
	// this module and one formula between them. CreditsLineCount includes the
	// heading.
	const float CreditsHeight = (CreditsLineCount > 0)
		? GNMenuLayout::TextSectionHeight(CreditsLineCount)
		: 0.0f;

	return RowsHeight + LegendHeight + ObjectiveHeight + CreditsHeight;
}

int32 UGNMenuWidget::GetBuiltWidgetCount() const
{
	int32 Count = 0;
	if (TitleText != nullptr)		{ ++Count; }
	if (PageBox != nullptr)			{ ++Count; }
	if (PageScroller != nullptr)	{ ++Count; }
	if (TitleRule != nullptr)		{ ++Count; }
	// The eyebrow and the subtitle are counted when they EXIST rather than when
	// they are in the column. On the settings page they are in the column with
	// collapsed visibility, and counting them there would report a widget the
	// player cannot see - which is the "it renders something" ambiguity this
	// count exists to remove, in the other direction.
	if (EyebrowText != nullptr)		{ ++Count; }
	if (SubtitleText != nullptr)	{ ++Count; }
	for (const UGNMenuRowWidget* Row : Rows)
	{
		if (Row != nullptr)
		{
			Count += Row->GetBuiltWidgetCount();
		}
	}
	return Count;
}
