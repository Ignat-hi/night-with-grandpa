// Night with Grandpa - the menu's visual tree, built in C++.
// See GNMenuWidget.h for why this is C++ rather than a Widget Blueprint, and
// why every label is read from an enum's own UMETA(DisplayName).

#include "GNMenuWidget.h"

#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/EngineTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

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
								 EGNSettingKind InSettingKind, EGNScalarKind InScalarKind)
{
	Page = InPage;
	Action = InAction;
	SettingKind = InSettingKind;
	ScalarKind = InScalarKind;
	bTreeBuilt = false;
	ApplyState();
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

	// Dark style, matching the calibration screen. The default UButton style is
	// light grey, and on this backdrop three light-grey slabs read as unstyled
	// engine defaults rather than as a menu - which is also what the first
	// screenshot of this screen showed.
	FButtonStyle RowStyle = RowButton->GetStyle();
	RowStyle.Normal.TintColor = FSlateColor(FLinearColor(0.10f, 0.11f, 0.13f, 1.0f));
	RowStyle.Hovered.TintColor = FSlateColor(FLinearColor(0.18f, 0.20f, 0.24f, 1.0f));
	RowStyle.Pressed.TintColor = FSlateColor(FLinearColor(0.06f, 0.07f, 0.08f, 1.0f));
	RowStyle.Disabled.TintColor = FSlateColor(FLinearColor(0.05f, 0.05f, 0.06f, 1.0f));
	RowButton->SetStyle(RowStyle);

	// A Button's own content is a slot on its child, so the label is a child of
	// the button rather than a sibling - otherwise the row would show its text
	// but only the button's own area would be clickable.
	UTextBlock* NewLabel = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuRowLabel"));
	if (NewLabel != nullptr)
	{
		LabelText = NewLabel;
		NewLabel->SetJustification(ETextJustify::Left);
		NewLabel->SetAutoWrapText(false);
		NewLabel->SetFontSize(18);
		NewLabel->SetColorAndOpacity(FSlateColor(FLinearColor(0.88f, 0.86f, 0.82f, 1.0f)));
		RowButton->AddChild(NewLabel);

		if (UButtonSlot* LabelSlot = Cast<UButtonSlot>(NewLabel->Slot))
		{
			LabelSlot->SetPadding(FMargin(18.0f, 8.0f));
			LabelSlot->SetHorizontalAlignment(HAlign_Fill);
			LabelSlot->SetVerticalAlignment(VAlign_Center);
		}
	}

	// Only the setting rows carry a value, and the value has to be a child of
	// the button too, or clicking the value would not register.
	if (Page == EGNMenuPage::Settings)
	{
		UTextBlock* NewValue = WidgetTree->ConstructWidget<UTextBlock>(
			UTextBlock::StaticClass(), TEXT("GNMenuRowValue"));
		if (NewValue != nullptr)
		{
			ValueText = NewValue;
			NewValue->SetJustification(ETextJustify::Right);
			NewValue->SetAutoWrapText(false);
			NewValue->SetFontSize(18);
			NewValue->SetColorAndOpacity(FSlateColor(FLinearColor(0.62f, 0.78f, 0.92f, 1.0f)));
			RowButton->AddChild(NewValue);

			if (UButtonSlot* ValueSlot = Cast<UButtonSlot>(NewValue->Slot))
			{
				ValueSlot->SetPadding(FMargin(18.0f, 8.0f));
				ValueSlot->SetHorizontalAlignment(HAlign_Right);
				ValueSlot->SetVerticalAlignment(VAlign_Center);
			}
		}
	}

	WidgetTree->RootWidget = RowButton;

	RowButton->OnClicked.AddDynamic(this, &UGNMenuRowWidget::HandleClicked);
	ApplyState();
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
		LabelText->SetColorAndOpacity(bRowSelectable
			? FSlateColor(FLinearColor(0.88f, 0.86f, 0.82f, 1.0f))
			: FSlateColor(FLinearColor(0.42f, 0.42f, 0.45f, 1.0f)));
	}
}

FText UGNMenuRowWidget::LabelTextForRow() const
{
	switch (Page)
	{
	case EGNMenuPage::Settings:
	{
		FText Base = GNMenuTextForSetting(SettingKind);
		if (!bRowSelectable && Blocker != EGNSettingBlocker::Available)
		{
			return FText::Format(
				NSLOCTEXT("GrandpaNight", "RowBlocked",
					"{0}  ({1})"), Base, GNMenuTextForBlocker(Blocker));
		}
		return Base;
	}
	case EGNMenuPage::MainMenu:
	case EGNMenuPage::PauseMenu:
	default:
		return GNMenuTextForAction(Action);
	}
}

void UGNMenuRowWidget::RefreshFromMenu()
{
	UGNMenuSystem* Menu = ResolveMenu();
	if (Menu == nullptr)
	{
		return;
	}

	if (Page != EGNMenuPage::Settings)
	{
		ApplyState();
		return;
	}

	// Which of the two models owns a kind is decided by the model itself, not by
	// a duplicated list here: the scalar kinds are a distinct enum precisely
	// because a slider is not a combo box.
	bool bIsScalar = false;
	FGNSettingsRow DiscreteRow;
	FGNScalarSetting ScalarRow;

	const TArray<EGNSettingKind> Kinds = Menu->GetDiscreteSettingRows();
	if (Kinds.Contains(SettingKind))
	{
		DiscreteRow = Menu->DescribeSetting(SettingKind);
		bIsScalar = false;
	}
	else if (Menu->GetScalarSettingRows().Contains(ScalarKind))
	{
		ScalarRow = Menu->DescribeScalar(ScalarKind);
		bIsScalar = true;
	}
	else
	{
		// The model does not know this row any more. Grey it and say so rather
		// than showing a value nobody can vouch for.
		bRowSelectable = false;
		Blocker = EGNSettingBlocker::QueryFailed;
		ApplyState();
		return;
	}

	const bool bSelectable = bIsScalar ? ScalarRow.bSelectable : DiscreteRow.bSelectable;
	bRowSelectable = bSelectable;
	Blocker = bIsScalar ? ScalarRow.Blocker : DiscreteRow.Blocker;

	if (ValueText != nullptr)
	{
		if (!bSelectable)
		{
			ValueText->SetText(NSLOCTEXT("GrandpaNight", "Refused", "-"));
		}
		else if (bIsScalar)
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

	if (Page != EGNMenuPage::Settings)
	{
		// One dispatcher for every action row, which is what EGNMenuAction was
		// declared for (GNMenuSystem.h:132-133: "One enum rather than a function
		// per button, so a UMG list can bind every row to the same dispatcher").
		Menu->TriggerAction(Action);
		return;
	}

	// A setting row writes through the subsystem, never directly to a cvar. The
	// settings class is the only owner of these values (GNMenuSystem.h:11-17).
	const TArray<EGNSettingKind> Kinds = Menu->GetDiscreteSettingRows();
	if (Kinds.Contains(SettingKind))
	{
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
	int32 Count = 0;
	if (Button != nullptr)	{ ++Count; }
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
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNMenuBackdrop"));
	if (Backdrop == nullptr)
	{
		return;
	}
	Backdrop->SetBrushColor(FLinearColor(0.02f, 0.02f, 0.03f, 0.88f));
	Backdrop->SetPadding(FMargin(48.0f, 36.0f));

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
	UVerticalBox* RowBox = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNMenuRowBox"));
	UTextBlock* Title = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNMenuTitle"));
	if (Column == nullptr || RowBox == nullptr || Title == nullptr)
	{
		return;
	}

	TitleText = Title;
	Title->SetFontSize(34);
	Title->SetColorAndOpacity(FSlateColor(FLinearColor(0.90f, 0.88f, 0.84f, 1.0f)));
	Title->SetJustification(ETextJustify::Left);
	Title->SetAutoWrapText(false);

	PageBox = RowBox;

	if (UVerticalBoxSlot* TitleSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(Title)))
	{
		TitleSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 18.0f));
		TitleSlot->SetHorizontalAlignment(HAlign_Fill);
	}
	if (UVerticalBoxSlot* RowSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(RowBox)))
	{
		RowSlot->SetHorizontalAlignment(HAlign_Fill);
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
	if (Row != nullptr)
	{
		// EnsureTree, not Initialize: Initialize is protected on UUserWidget,
		// and this is the same self-heal CreateWidget would have done anyway.
		Row->EnsureTree();
	}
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
	// Configure BEFORE it is added, so BuildTree creates the widgets this row's
	// shape needs rather than the default set.
	Row->Configure(Page, Action, EGNSettingKind::DisplayMode, EGNScalarKind::HDRPaperWhiteNits);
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
	// at its default because exactly one of the two is read, and which one is
	// decided by which model knows the kind (RefreshFromMenu / HandleClicked).
	Row->Configure(Page, EGNMenuAction::None, Kind, EGNScalarKind::HDRPaperWhiteNits);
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
	Row->Configure(Page, EGNMenuAction::None, EGNSettingKind::DisplayMode, Kind);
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
	for (const UGNMenuRowWidget* Row : Rows)
	{
		if (Row != nullptr)
		{
			Count += Row->GetBuiltWidgetCount();
		}
	}
	return Count;
}
