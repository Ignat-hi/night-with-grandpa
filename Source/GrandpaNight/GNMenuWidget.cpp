// Night with Grandpa - the menu's visual tree, built in C++.
// See GNMenuWidget.h for why this is C++ rather than a Widget Blueprint, and
// why every label is read from an enum's own UMETA(DisplayName).

#include "GNMenuWidget.h"

#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"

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

namespace GNMenuWidgetPrivate
{
	/** A row's value is read from the enum that owns the option, where one owns
	 *  it. Four discrete rows are not enums -- Resolution is a packed FIntPoint,
	 *  ResolutionScale and FrameRateLimit are numbers, and VSync / RT / RR / FG /
	 *  HDROutput are booleans (GNMenuSystem.h:256-260) -- so those render as a
	 *  truthful number or an explicit On/Off. None of them gets an invented name.
	 *
	 *  RETURNING nullptr IS NOT AN ERROR. It is how the non-enum rows say "draw
	 *  me as a number", and the caller handles it. */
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
		default:									return nullptr;
		}
	}

	/** True for the discrete rows whose options are 0/1 rather than an enum. */
	bool IsBooleanRow(EGNSettingKind Kind)
	{
		switch (Kind)
		{
		case EGNSettingKind::VSync:
		case EGNSettingKind::HardwareRayTracing:
		case EGNSettingKind::RayReconstruction:
		case EGNSettingKind::FrameGeneration:
		case EGNSettingKind::HDROutput:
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
	 */
	FText WindowModeText(int32 Value)
	{
		switch (static_cast<EWindowMode::Type>(Value))
		{
		case EWindowMode::Fullscreen:
			return NSLOCTEXT("GrandpaNight", "WindowFull", "Fullscreen");
		case EWindowMode::WindowedFullscreen:
			return NSLOCTEXT("GrandpaNight", "WindowBorderless", "Borderless Window");
		case EWindowMode::Windowed:
			return NSLOCTEXT("GrandpaNight", "Windowed", "Windowed");
		default:
			// A mode this build does not know. Showing the number is honest;
			// guessing which mode it meant is not.
			return FText::AsNumber(static_cast<double>(Value));
		}
	}

	FText EnumText(const UEnum* Enum, int64 Value)
	{
		if (Enum != nullptr)
		{
			const FText Name = Enum->GetDisplayNameTextByValue(Value);
			if (!Name.IsEmpty())
			{
				return Name;
			}
		}
		// No display name: show the value. A number is honest; a guess is not.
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
	FButtonStyle MakeRowButtonStyle(const FGNMenuButtonPalette& Palette)	{
		FButtonStyle Style;
		Style.SetNormal(FSlateColorBrush(Palette.Slab));
		Style.SetHovered(FSlateColorBrush(Palette.SlabHovered));
		Style.SetPressed(FSlateColorBrush(Palette.SlabPressed));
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
		return FMath::Frac(static_cast<float>(Index) * 0.6180339887498949f);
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
// LABELS - every one read from an enum's own UMETA(DisplayName)
// ===========================================================================

FText GNMenuTextForPage(EGNMenuPage Page)
{
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNMenuPage>(),
		static_cast<int64>(Page));
}

FText GNMenuTextForAction(EGNMenuAction Action)
{
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNMenuAction>(),
		static_cast<int64>(Action));
}

FText GNMenuTextForSetting(EGNSettingKind Kind)
{
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNSettingKind>(),
		static_cast<int64>(Kind));
}

FText GNMenuTextForScalar(EGNScalarKind Kind)
{
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNScalarKind>(),
		static_cast<int64>(Kind));
}

FText GNMenuTextForBlocker(EGNSettingBlocker Blocker)
{
	return GNMenuWidgetPrivate::EnumText(StaticEnum<EGNSettingBlocker>(),
		static_cast<int64>(Blocker));
}

FText GNMenuTextForOption(const FGNSettingsRow& Row, int32 OptionIndex)
{
	if (!Row.OptionValues.IsValidIndex(OptionIndex))
	{
		// The honest answer for a row the model could not match, and for the
		// INDEX_NONE the model returns when the stored value is not one of the
		// options. Rendering a real option here would be a lie about state.
		return NSLOCTEXT("GrandpaNight", "NoMatchingOption", "not set");
	}

	const int32 Value = Row.OptionValues[OptionIndex];

	switch (Row.Kind)
	{
	case EGNSettingKind::DisplayMode:
		// Handled by its own switch: EWindowMode is a namespace, not a UENUM.
		return GNMenuWidgetPrivate::WindowModeText(Value);
	case EGNSettingKind::Resolution:
	{
		const FIntPoint Pixels = UGNMenuSystem::GetResolutionForValue(Value);
		return FText::FromString(FString::Printf(TEXT("%d x %d"), Pixels.X, Pixels.Y));
	}
	case EGNSettingKind::ResolutionScale:
		// A percentage. 100.0 is 100%, and the row is normalised 0..1 in the
		// settings class, so multiplying by 100 is arithmetic, not interpretation.
		return FText::AsNumber(static_cast<double>(Value) * 0.01);
	case EGNSettingKind::FrameRateLimit:
		// 0 is the row's own "uncapped" value, not a frame rate of zero.
		return (Value <= 0)
			? NSLOCTEXT("GrandpaNight", "Uncapped", "Uncapped")
			: FText::FromString(FString::Printf(TEXT("%d FPS"), Value));
	default:
		break;
	}

	if (GNMenuWidgetPrivate::IsBooleanRow(Row.Kind))
	{
		return (Value != 0)
			? NSLOCTEXT("GrandpaNight", "On", "On")
			: NSLOCTEXT("GrandpaNight", "Off", "Off");
	}

	return GNMenuWidgetPrivate::EnumText(GNMenuWidgetPrivate::OptionEnumFor(Row.Kind), Value);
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
								 bool bInIsScalarRow)
{
	// The SHAPE is decided by two things, not one: the page and whether this row
	// draws a value column. Asking only about the page left a real hole - a row
	// reconfigured from the Back action to a setting kind while staying on the
	// settings page kept the command's shape and never grew a value, which is the
	// same class of defect this function exists to close, one level down. It was
	// caught by a test rather than by a player, which is the only good outcome.
	const bool bWantedValueBefore = RowWantsValueColumn();
	Page = InPage;
	Action = InAction;
	SettingKind = InSettingKind;
	ScalarKind = InScalarKind;
	bIsScalarRow = bInIsScalarRow;
	const bool bShapeChanged = (Page != InPage) || (RowWantsValueColumn() != bWantedValueBefore);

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
	return Page == EGNMenuPage::Settings && Action == EGNMenuAction::None;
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
	//       +- GNMenuRowLabel  UTextBlock
	//       +- GNMenuRowValue  UTextBlock      setting rows only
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
	// hover, so the row does not shift sideways when the pointer arrives.
	NewAccentBox->SetWidthOverride(3.0f);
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
		// The 3px bar plus this gap is the row's left inset, which is why the
		// label's own padding below does not repeat it.
		AccentSlot->SetPadding(FMargin(0.0f, 0.0f, 16.0f, 0.0f));
	}

	UTextBlock* NewLabel = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuRowLabel"));
	if (NewLabel != nullptr)
	{
		LabelText = NewLabel;
		NewLabel->SetJustification(ETextJustify::Left);
		NewLabel->SetAutoWrapText(false);
		NewLabel->SetFontSize(20);
		NewLabel->SetColorAndOpacity(FSlateColor(Palette.Label));
		if (UOverlaySlot* LabelSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewLabel)))
		{
			LabelSlot->SetHorizontalAlignment(HAlign_Fill);
			LabelSlot->SetVerticalAlignment(VAlign_Center);
			// 3px of bar + 16px of gap, then the vertical padding that gives the
			// row its height - the button itself adds none.
			LabelSlot->SetPadding(FMargin(19.0f, 11.0f, 0.0f, 11.0f));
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
		if (NewValue != nullptr)
		{
			ValueText = NewValue;
			NewValue->SetJustification(ETextJustify::Right);
			NewValue->SetAutoWrapText(false);
			NewValue->SetFontSize(20);
			NewValue->SetColorAndOpacity(FSlateColor(Palette.Value));
			if (UOverlaySlot* ValueSlot = Cast<UOverlaySlot>(NewFields->AddChildToOverlay(NewValue)))
			{
				ValueSlot->SetHorizontalAlignment(HAlign_Right);
				ValueSlot->SetVerticalAlignment(VAlign_Center);
				ValueSlot->SetPadding(FMargin(0.0f, 11.0f, 20.0f, 11.0f));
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
		Button->SetIsEnabled(bRowSelectable);
	}
	if (LabelText != nullptr)
	{
		// A refused row says WHY, in the model's own words, rather than just
		// going grey. The whole point of EGNSettingBlocker being a value rather
		// than a sentence is that the UI supplies the sentence.
		LabelText->SetText(LabelTextForRow());
	}
	// Colour is NOT set here. It is a function of the animation, it lives in
	// ApplyAppearance, and having two places that write a label colour is how a
	// row ends up grey on one code path and lit on another.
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
	// native tick (UserWidget.cpp:2347-2361), so this is not dead code in game.
	SetVisualInput(Anim.bHoverInput, Anim.bPressInput,
		(Button != nullptr) ? Button->HasAnyUserFocus() : false, bRowSelectable);
	GNMenuButtonAnim::Step(Anim, InDeltaTime);
	ApplyAppearance();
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
	if (Action == EGNMenuAction::None)
	{
		FText Base = bIsScalarRow
			? GNMenuTextForScalar(ScalarKind)
			: GNMenuTextForSetting(SettingKind);
		if (!bRowSelectable && Blocker != EGNSettingBlocker::Available)
		{
			return FText::Format(
				NSLOCTEXT("GrandpaNight", "RowBlocked",
					"{0}  ({1})"), Base, GNMenuTextForBlocker(Blocker));
		}
		return Base;
	}

	// A command, on any page. Includes the Back row, which is the whole point of
	// this function's rewrite.
	return GNMenuTextForAction(Action);
}

void UGNMenuRowWidget::RefreshFromMenu()
{
	UGNMenuSystem* Menu = ResolveMenu();
	if (Menu == nullptr)
	{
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
			ValueText->SetText(GNMenuTextForOption(DiscreteRow, DiscreteRow.SelectedIndex));
		}
	}

	ApplyState();
}

void UGNMenuRowWidget::HandleClicked()
{
	UGNMenuSystem* Menu = ResolveMenu();
	if (Menu == nullptr || !bRowSelectable)
	{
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
	Backdrop->SetPadding(FMargin(56.0f, 40.0f));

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
	// The settings page is 18 rows: 17 settings plus the one row that lets the
	// player LEAVE. Measured from the 2026-09-30 render at 1280x720: the frame
	// holds the title, the rule and TEN rows. The remaining eight - including the
	// Back row at the bottom - are below the fold. That is a soft-lock by another
	// route, and it is invisible to every assertion in the suite, which counted
	// 18 rows and 128 widgets and passed. Reading the PNG is the only thing that
	// saw it.
	//
	// 18 rows at 55px plus the title is 1120px, so 1080p overflows too - a
	// scroll box is the answer at any resolution, and shrinking the rows until
	// 720p happens to fit would break at 900p and say nothing about the cause.
	// SScrollBox also scrolls the focused row into view, so the keyboard and a
	// gamepad reach the Back row without the player touching a mouse.
	UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>(
		UScrollBox::StaticClass(), TEXT("GNMenuScroll"));
	UVerticalBox* RowBox = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNMenuRowBox"));
	UTextBlock* Title = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuTitle"));
	USizeBox* RuleBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNMenuTitleRuleBox"));
	UBorder* Rule = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuTitleRule"));
	if (Column == nullptr || Scroll == nullptr || RowBox == nullptr || Title == nullptr
		|| RuleBox == nullptr || Rule == nullptr)
	{
		return;
	}

	PageScroller = Scroll;
	TitleText = Title;
	TitleRule = Rule;
	Title->SetFontSize(38);
	Title->SetColorAndOpacity(FSlateColor(Palette.Title));
	Title->SetJustification(ETextJustify::Left);
	Title->SetAutoWrapText(false);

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

	if (UVerticalBoxSlot* TitleSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(Title)))
	{
		TitleSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));
		TitleSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	if (UVerticalBoxSlot* RuleSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(RuleBox)))
	{
		RuleSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 20.0f));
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
}

void UGNMenuWidget::RebuildRows()
{
	if (PageBox == nullptr)
	{
		return;
	}
	PageBox->ClearChildren();
	Rows.Reset();

	UGNMenuSystem* Menu = ResolveMenu();

	switch (Page)
	{
	case EGNMenuPage::MainMenu:
		AddRow(EGNMenuAction::Play);
		AddRow(EGNMenuAction::OpenSettings);
		AddRow(EGNMenuAction::Quit);
		break;

	case EGNMenuPage::PauseMenu:
		AddRow(EGNMenuAction::Resume);
		AddRow(EGNMenuAction::OpenSettings);
		AddRow(EGNMenuAction::AbandonNight);
		break;

	case EGNMenuPage::Settings:
		if (Menu != nullptr)
		{
			// The model's own reading order, not a list written here, so a row
			// added to UGNMenuSystem appears on screen with no change to this file.
			for (const EGNSettingKind Kind : Menu->GetDiscreteSettingRows())
			{
				AddDiscreteRow(Kind);
			}
			for (const EGNScalarKind Kind : Menu->GetScalarSettingRows())
			{
				AddScalarRow(Kind);
			}
		}
		AddRow(EGNMenuAction::Back);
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

UGNMenuRowWidget* UGNMenuWidget::AddRow(EGNMenuAction Action)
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
	if (Row->GetBuiltWidgetCount() == 0)
	{
		// A cheap brake on a silent no-op: a row that built nothing is an
		// invisible line. EnsureTree is idempotent, so this costs nothing when the
		// tree is already up. A NET, not the fix - Configure's teardown is.
		Row->EnsureTree();
	}
	Row->SetAnimPhase(GNMenuWidgetPrivate::AnimPhaseForRow(Rows.Num()));
	// The page is a real answer only once the model has been read, so the resting
	// appearance is applied with the row already knowing whether it is refused.
	Row->SetVisualInput(false, false, false, Row->IsRowEnabled());
	if (UVerticalBoxSlot* RowSlot = PageBox->AddChildToVerticalBox(Row))
	{
		// Renamed from Slot: UWidget has a Slot MEMBER (C4458 "declaration of
		// 'Slot' hides class member"), and shadowing it inside a UUserWidget
		// method is the kind of shadow that later reads as a null dereference.
		RowSlot->SetPadding(FMargin(0.0f, 2.0f));
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	Rows.Add(Row);
	return Row;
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
	if (Row->GetBuiltWidgetCount() == 0)
	{
		Row->EnsureTree();
	}
	Row->SetAnimPhase(GNMenuWidgetPrivate::AnimPhaseForRow(Rows.Num()));
	Row->SetVisualInput(false, false, false, Row->IsRowEnabled());
	if (UVerticalBoxSlot* RowSlot = PageBox->AddChildToVerticalBox(Row))
	{
		// Renamed from Slot: UWidget has a Slot MEMBER (C4458 "declaration of
		// 'Slot' hides class member"), and shadowing it inside a UUserWidget
		// method is the kind of shadow that later reads as a null dereference.
		RowSlot->SetPadding(FMargin(0.0f, 2.0f));
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	Rows.Add(Row);
	return Row;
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
	if (Row->GetBuiltWidgetCount() == 0)
	{
		Row->EnsureTree();
	}
	Row->SetAnimPhase(GNMenuWidgetPrivate::AnimPhaseForRow(Rows.Num()));
	Row->SetVisualInput(false, false, false, Row->IsRowEnabled());
	if (UVerticalBoxSlot* RowSlot = PageBox->AddChildToVerticalBox(Row))
	{
		// Renamed from Slot: UWidget has a Slot MEMBER (C4458 "declaration of
		// 'Slot' hides class member"), and shadowing it inside a UUserWidget
		// method is the kind of shadow that later reads as a null dereference.
		RowSlot->SetPadding(FMargin(0.0f, 2.0f));
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	Rows.Add(Row);
	return Row;
}

void UGNMenuWidget::ShowPage(EGNMenuPage InPage)
{
	Page = InPage;
	// Build the tree if Initialize has not run yet, so ShowPage is safe to call
	// on a freshly constructed widget rather than assuming an order.
	BuildTree();
	if (TitleText != nullptr)
	{
		TitleText->SetText(GNMenuTextForPage(Page));
	}
	RebuildRows();
}

int32 UGNMenuWidget::GetBuiltWidgetCount() const
{
	int32 Count = 0;
	if (TitleText != nullptr)	{ ++Count; }
	if (PageBox != nullptr)		{ ++Count; }
	if (PageScroller != nullptr)	{ ++Count; }
	if (TitleRule != nullptr)	{ ++Count; }
	for (const UGNMenuRowWidget* Row : Rows)
	{
		if (Row != nullptr)
		{
			Count += Row->GetBuiltWidgetCount();
		}
	}
	return Count;
}
