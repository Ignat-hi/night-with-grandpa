// Night with Grandpa - the calibration screen's visual tree, built in C++.
//
// This file is an APPENDIX to GNNitCalibration.cpp and is #included from it, so
// the state machine and its presentation stay in one translation unit and the
// protected members are reachable without widening the class.
//
// WHY IT EXISTS
// =============
// UGNNitCalibrationWidget was a finished, tested state machine whose four
// BlueprintImplementableEvents had no Blueprint behind them. OnStepChanged fired
// into nothing, so the screen never turned a page: the model advanced, the class
// reported the right step, and the display showed nothing at all. That is
// strictly worse than having no class, because every log line and every query
// says the feature works.
//
// The fix is the one GNMenuWidget already proved in this project: build the
// WidgetTree in C++ and give the four hooks real C++ bodies. A future Widget
// Blueprint can still override all of them - a C++ _Implementation is the
// default that an override replaces, not something that blocks one.
//
// THE ONE NON-OBVIOUS CONSTRAINT
// ==============================
// MeasurePatchNits() samples the CENTRE of this widget's framebuffer. So the
// white patch must be a plain block with nothing drawn over its middle - not a
// number, not a label, not an outline, not a progress bar. Anything there lands
// inside the sample and corrupts the measurement it exists to take. That is why
// Patch is a UBorder with a flat brush colour and every other element is laid
// out around it in the same panel rather than on top of it.

#include "Blueprint/WidgetTree.h"
// String/, not Misc/: Core's public headers moved, and "Misc/LexFromString.h" is
// a C1083 on this install. The file is at Core/Public/String/LexFromString.h.
#include "String/LexFromString.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/EditableTextBox.h"
#include "Components/PanelWidget.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

namespace GNCalibWidgetPrivate
{
	/** Label for a step, from its own DisplayName. EGNCalibStep already carries
	 *  authored copy ("SDR 2/4 - Paper White"), so this never retypes it. */
	FText StepLabel(EGNCalibStep Step)
	{
		if (const UEnum* Enum = StaticEnum<EGNCalibStep>())
		{
			const FText Name = Enum->GetDisplayNameTextByValue(static_cast<int64>(Step));
			if (!Name.IsEmpty())
			{
				return Name;
			}
		}
		return FText::FromString(TEXT("Calibration"));
	}

	FText ButtonText(EGNCalibButton Button)
	{
		if (const UEnum* Enum = StaticEnum<EGNCalibButton>())
		{
			const FText Name = Enum->GetDisplayNameTextByValue(static_cast<int64>(Button));
			if (!Name.IsEmpty())
			{
				return Name;
			}
		}
		return FText::GetEmpty();
	}

	/** A full-width text row.
	 *
	 *  Parent is a UVerticalBox, not a UPanelWidget: AddChildToVerticalBox is
	 *  declared on the concrete class, so widening this to UPanelWidget is the
	 *  exact 164-error mistake this file made on its first build. */
	UTextBlock* MakeLabel(UWidgetTree* Tree, UVerticalBox* Parent, const TCHAR* Name,
						  const FText& InText, int32 FontSize, const FLinearColor& Colour)
	{
		UTextBlock* Block = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
		if (Block == nullptr || Parent == nullptr)
		{
			return nullptr;
		}
		Block->SetText(InText);
		Block->SetFontSize(FontSize);
		Block->SetColorAndOpacity(FSlateColor(Colour));
		Block->SetAutoWrapText(true);
		if (UVerticalBoxSlot* Slot = Parent->AddChildToVerticalBox(Block))
		{
			Slot->SetPadding(FMargin(0.0f, 3.0f));
			Slot->SetHorizontalAlignment(HAlign_Fill);
		}
		return Block;
	}

	/** A button whose label comes from the enum, not from a literal.
	 *
	 *  THE CAPTION NAME MUST BE UNIQUE PER BUTTON, and the first version got
	 *  this wrong in a way that only a screenshot could show: every caption was
	 *  constructed as TEXT("Caption") inside ONE WidgetTree, so all four
	 *  buttons shared a single UTextBlock and the last SetText won. The render
	 *  came back with four buttons all reading "Cancel".
	 *
	 *  Two things make it a name and not an index: the name is what a
	 *  UMGWidgetTree query uses to find a widget, and a duplicate name in a tree
	 *  is a collision rather than a duplicate. The suffix is the button's own
	 *  identity, so a reader can find "the caption of the Cancel button" without
	 *  counting. */
	UButton* MakeButton(UWidgetTree* Tree, UVerticalBox* Parent, const TCHAR* Name,
						 EGNCalibButton Which, FName DelegateName,
						 UObject* Handler, const FLinearColor& Colour)
	{
		UButton* Button = Tree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
		if (Button == nullptr || Parent == nullptr)
		{
			return nullptr;
		}

		const FString CaptionName = FString::Printf(TEXT("%s_Caption"), Name);
		UTextBlock* Caption = Tree->ConstructWidget<UTextBlock>(
			UTextBlock::StaticClass(), *CaptionName);
		if (Caption != nullptr)
		{
			Caption->SetText(ButtonText(Which));
			Caption->SetFontSize(16);
			Caption->SetColorAndOpacity(FSlateColor(Colour));
			Button->AddChild(Caption);
			if (UButtonSlot* CaptionSlot = Cast<UButtonSlot>(Caption->Slot))
			{
				CaptionSlot->SetPadding(FMargin(16.0f, 7.0f));
				CaptionSlot->SetHorizontalAlignment(HAlign_Center);
			}
		}

		// A dark button. The default UButton style is light grey, which on a
		// black calibration backdrop read as four unstyled engine defaults rather
		// than as this screen, and grey-on-grey is what made the first render
		// look broken even where it was not.
		// SetStyle, NOT SetWidgetStyle: the UPROPERTY is called WidgetStyle but
		// 5.2 deprecated direct access to it and the setter is SetStyle
		// (Button.h:37-40 with Setter="SetStyle", declared at Button.h:117).
		FButtonStyle Style = Button->GetStyle();
		Style.Normal.TintColor = FSlateColor(FLinearColor(0.10f, 0.11f, 0.13f, 1.0f));
		Style.Hovered.TintColor = FSlateColor(FLinearColor(0.18f, 0.20f, 0.24f, 1.0f));
		Style.Pressed.TintColor = FSlateColor(FLinearColor(0.06f, 0.07f, 0.08f, 1.0f));
		Style.Disabled.TintColor = FSlateColor(FLinearColor(0.05f, 0.05f, 0.06f, 1.0f));
		Button->SetStyle(Style);

		// Bound by NAME because a UFUNCTION pointer in a map is not the shape
		// AddDynamic takes, and the handler is chosen by which of the five
		// buttons this is.
		if (Handler != nullptr)
		{
			FScriptDelegate Bound;
			Bound.BindUFunction(Handler, DelegateName);
			Button->OnClicked.Add(Bound);
		}
		if (UVerticalBoxSlot* Slot = Parent->AddChildToVerticalBox(Button))
		{
			Slot->SetPadding(FMargin(0.0f, 3.0f));
			Slot->SetHorizontalAlignment(HAlign_Fill);
		}
		return Button;
	}
}

// ===========================================================================
// LIFECYCLE
// ===========================================================================

bool UGNNitCalibrationWidget::Initialize()
{
	// Trap 1: Super allocates the WidgetTree for a native class, and
	// RebuildWidget reads RootWidget and only calls Initialize when
	// !bInitialized. So the tree is built HERE, never in NativeConstruct.
	const bool bOk = Super::Initialize();
	BuildWidgetTree();
	return bOk;
}

bool UGNNitCalibrationWidget::EnsureTree()
{
	BuildWidgetTree();
	return (WidgetTree != nullptr) && (WidgetTree->RootWidget != nullptr);
}

void UGNNitCalibrationWidget::BuildWidgetTree()
{
	// Trap 2: idempotent, deferential to a future WBP child, and SELF-HEALING.
	// WidgetTree is allocated by Initialize(), which only CreateWidget calls, so
	// every NewObject path arrives with none. Returning on null here is what left
	// the menu blank while its state machine reported itself healthy; the same
	// code in a second class would have done the same thing to this screen.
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

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNCalibRoot"));
	if (Root == nullptr)
	{
		return;
	}
	WidgetTree->RootWidget = Root;

	// Full-screen backdrop. Calibration is judged by eye against a patch, so
	// everything around the patch is pushed as dark as it will go - a light
	// surround changes the reader's judgement of the patch, which is the one
	// thing the screen must not do.
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNCalibBackdrop"));
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNCalibColumn"));
	if (Backdrop == nullptr || Column == nullptr)
	{
		return;
	}
	Backdrop->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.0f, 1.0f));

	// A HORIZONTAL INSET ONLY, and the asymmetry is deliberate - do not
	// "tidy" it into FMargin(56.0f, 40.0f) again.
	//
	// This was FMargin(56.0f, 40.0f) until 0c74419 set it to FMargin(0.0f). That
	// commit's real fix was the finite ColumnBox below (a wrapped UTextBlock in an
	// unbounded-width slot is allotted one line of desired height and paints two,
	// so the notice landed on top of the value line). Zeroing the padding looks
	// like part of that fix and is not what it was for - it is what that fix
	// REQUIRES, because the new fixed 700 px height plus 80 px of vertical padding
	// is 780 px of content in a 720 px frame (GNMenuWidgetRenderTests.cpp:88-89,
	// DrawW = 1280 / DrawH = 720).
	//
	//   FMargin(56, 40) : inner 1168 x 640, ColumnBox wants 1100 x 700 -> 60 px OVERFLOW
	//   FMargin(56,  0) : inner 1168 x 720, ColumnBox wants 1100 x 700 -> fits
	//   FMargin( 0,  0) : inner 1280 x 720, fits - and flush against the left edge
	//
	// With BackdropSlot->SetAlignment(0,0) below pinning this Border to the top
	// left, padding 0 put the first lit pixel of the title and status column at
	// x = 1, i.e. the text was cut off by the viewport edge. Restoring the
	// horizontal half gives the column x = 56 and keeps the vertical at 0 so the
	// 700 px content still fits 720.
	//
	// ⚠ IF YOU EVER ADD VERTICAL PADDING, you must lower
	// ColumnBox->SetHeightOverride (700) by at least twice that amount or the
	// bottom row is clipped.
	//
	// MEASURED, not predicted, from the RHI render at this value
	// (Saved/shots/gn_calib_screen.png, 1280x720, read back with PIL):
	//   lit columns span x = 56..1223, i.e. 1168 px = 1280 - 2*56, so the inset
	//     is real on BOTH edges and not just the left.
	//   the 420x300 patch's left edge sits at x = 430 and the content ends at
	//     y = 576, leaving 143 px of slack to the bottom of a 720 px frame -
	//     which is the 60 px of overflow that FMargin(56, 40) would have caused.
	//   RendersThePatch still measures 126000 white px = 13.7%, so the patch is
	//     whole and not clipped.
	Backdrop->SetPadding(FMargin(56.0f, 0.0f));

	// A FINITE size for the column, which is what makes AutoWrapText behave.
	// The first render had the notice wrap onto a second line that was then drawn
	// ON TOP of the value line: a wrapped UTextBlock in an unbounded-width slot is
	// allotted one line of desired height and paints two, so two of them collide.
	// A fixed 1100 x 700 inside a 1280 x 720 frame gives the wrapper a real width
	// to break against, which is the same reason GNSubtitleWidget uses a
	// fixed-width canvas band rather than SetAutoSize (GNSubtitleWidget.cpp:78-84).
	USizeBox* ColumnBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNCalibColumnBox"));
	if (ColumnBox != nullptr)
	{
		ColumnBox->SetWidthOverride(1100.0f);
		ColumnBox->SetHeightOverride(700.0f);
		ColumnBox->SetMinDesiredWidth(1100.0f);
		ColumnBox->AddChild(Column);
		Backdrop->AddChild(ColumnBox);
	}
	else
	{
		// ColumnBox could not be built, so the column goes in directly. The text
		// may wrap badly again, which is better than showing nothing.
		Backdrop->AddChild(Column);
	}

	// --- the patch --------------------------------------------------------
	// A SizeBox holding a plain Border: sized so it is unambiguous on screen,
	// and with NOTHING drawn over it. See the note at the top of this file.
	USizeBox* PatchBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNCalibPatchBox"));
	UBorder* PatchBorder = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNCalibPatch"));
	if (PatchBox != nullptr && PatchBorder != nullptr)
	{
		PatchBox->SetWidthOverride(420.0f);
		PatchBox->SetHeightOverride(300.0f);
		PatchBorder->SetBrushColor(FLinearColor::White);
		PatchBorder->SetPadding(FMargin(0.0f));
		PatchBox->AddChild(PatchBorder);
		Patch = PatchBorder;
		if (UVerticalBoxSlot* RowSlot = Column->AddChildToVerticalBox(PatchBox))
		{
			RowSlot->SetPadding(FMargin(0.0f, 18.0f));
			RowSlot->SetHorizontalAlignment(HAlign_Center);
		}
	}

	// --- the readouts -----------------------------------------------------
	using namespace GNCalibWidgetPrivate;
	const FLinearColor Bright(0.92f, 0.90f, 0.86f, 1.0f);
	const FLinearColor Dim(0.62f, 0.66f, 0.72f, 1.0f);

	StepText = MakeLabel(WidgetTree, Column, TEXT("GNCalibStepText"),
		StepLabel(CurrentStep), 22, Bright);
	NoticeText = MakeLabel(WidgetTree, Column, TEXT("GNCalibNoticeText"),
		FText::GetEmpty(), 15, Dim);
	ValueText = MakeLabel(WidgetTree, Column, TEXT("GNCalibValueText"),
		FText::GetEmpty(), 18, Bright);

	// --- manual entry -----------------------------------------------------
	// Present from the start and marked as manual, because a typed number must
	// never be presented as a measurement. SubmitManualNits() is what sets
	// bLastMeasurementManual, and RefreshDisplay() is what says so out loud.
	UEditableTextBox* Entry = WidgetTree->ConstructWidget<UEditableTextBox>(
		UEditableTextBox::StaticClass(), TEXT("GNCalibManualEntry"));
	if (Entry != nullptr && Column != nullptr)
	{
		ManualEntry = Entry;
		Entry->SetHintText(FText::FromString(TEXT("nits, typed by hand")));
		if (UVerticalBoxSlot* RowSlot = Column->AddChildToVerticalBox(Entry))
		{
			RowSlot->SetPadding(FMargin(0.0f, 6.0f));
			RowSlot->SetHorizontalAlignment(HAlign_Fill);
		}
	}

	MeasureButton = MakeButton(WidgetTree, Column, TEXT("GNCalibMeasure"),
		EGNCalibButton::Measure, GET_FUNCTION_NAME_CHECKED(UGNNitCalibrationWidget, HandleMeasure),
		this, Bright);
	NextButton = MakeButton(WidgetTree, Column, TEXT("GNCalibNext"),
		EGNCalibButton::Next, GET_FUNCTION_NAME_CHECKED(UGNNitCalibrationWidget, HandleNext),
		this, Bright);
	ApplyButton = MakeButton(WidgetTree, Column, TEXT("GNCalibApply"),
		EGNCalibButton::Apply, GET_FUNCTION_NAME_CHECKED(UGNNitCalibrationWidget, HandleApply),
		this, Bright);
	CancelButton = MakeButton(WidgetTree, Column, TEXT("GNCalibCancel"),
		EGNCalibButton::Cancel, GET_FUNCTION_NAME_CHECKED(UGNNitCalibrationWidget, HandleCancel),
		this, Dim);

	// NO Backdrop->AddChild(Column) here. The Border takes ONE child, and it
	// already took the ColumnBox (or the Column, as a fallback) further up. A
	// second AddChild would replace that child with the raw Column, throwing away
	// the finite width that makes the text wrap correctly.

	// 5.8 FAnchors overloads: (), (float), (float h, float v) and the 4-float
	// form. There is no (FVector2D, FVector2D), which has cost this project a
	// compile error once already (GNSubtitleWidget.cpp:83-84).
	if (UCanvasPanelSlot* BackdropSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Backdrop)))
	{
		BackdropSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BackdropSlot->SetAlignment(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetAutoSize(false);
		BackdropSlot->SetPosition(FVector2D::ZeroVector);
		BackdropSlot->SetSize(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetZOrder(0);
	}

	RefreshDisplay();
}

int32 UGNNitCalibrationWidget::GetBuiltWidgetCount() const
{
	int32 Count = 0;
	if (Patch != nullptr)			{ ++Count; }
	if (StepText != nullptr)		{ ++Count; }
	if (NoticeText != nullptr)	{ ++Count; }
	if (ValueText != nullptr)		{ ++Count; }
	if (ManualEntry != nullptr)	{ ++Count; }
	if (MeasureButton != nullptr)	{ ++Count; }
	if (NextButton != nullptr)		{ ++Count; }
	if (ApplyButton != nullptr)	{ ++Count; }
	if (CancelButton != nullptr)	{ ++Count; }
	return Count;
}

// ===========================================================================
// THE FOUR HOOKS
// ===========================================================================
//
// There is deliberately no _Implementation for OnStepChanged, OnMeasuredValue,
// OnApplied or OnSDRFallbackNotice. UHT emits no virtual `_Implementation` for a
// BlueprintImplementableEvent on this build - the generated header contains
// neither the token nor any of the four names - so writing them fails C3668.
// The C++ display is therefore refreshed at the state-transition sites in
// GNNitCalibration.cpp, immediately before each event is fired, and the event
// is still fired for a future Widget Blueprint to react to.
//
// The difference matters and is the whole point: the screen used to advance its
// state machine correctly and display nothing, because OnStepChanged had no
// implementation anywhere. Refreshing at the transition site cannot fail that
// way, because it is not a hook that anything has to implement.

// ===========================================================================
// DISPLAY
// ===========================================================================

void UGNNitCalibrationWidget::RefreshDisplay()
{
	if (NoticeText != nullptr)
	{
		FText Notice;
		if (!IsHDRAvailable())
		{
			// Both gates, and the ORDER matters: "your panel reports no HDR" is
			// unfixable in settings while "the project has HDR compiled out" is
			// one ini line, and folding them together makes the two
			// indistinguishable - which is the stated reason the two queries
			// are separate (GNNitCalibration.h:630-635).
			Notice = IsHDRBlockedByProjectPolicy()
				? FText::FromString(TEXT("HDR is switched off in this build's configuration, so the "
										 "game is calibrating in SDR. This is a project setting, not "
										 "a fault in your display."))
				: FText::FromString(TEXT("This display reports no HDR output, so the game is "
										 "calibrating in SDR instead."));
		}
		else if (!IsReadBackAvailable())
		{
			// Says the number is TYPED, not measured. A read-back that cannot be
			// trusted is worse than none, and the screen must not imply otherwise.
			Notice = FText::FromString(TEXT("The framebuffer cannot be read back right now, so "
											 "the value below is one you type, not one measured."));
		}
		NoticeText->SetText(Notice);
	}

	if (ValueText != nullptr)
	{
		if (LastMeasuredNits > 0.0f)
		{
			// The manual marker is not decoration. bLastMeasurementManual is the
			// only thing distinguishing a typed number from a GPU one, and this is
			// where the player has to see it.
			ValueText->SetText(FText::Format(
				FText::FromString(TEXT("{0} nits{1}")),
				FText::AsNumber(static_cast<double>(LastMeasuredNits)),
				bLastMeasurementManual
					? FText::FromString(TEXT("  (typed by hand)"))
					: FText::GetEmpty()));
		}
		else
		{
			ValueText->SetText(FText::FromString(TEXT("no measurement yet")));
		}
	}

	// Apply is only honest on the last page of a branch, and Next only before
	// the last. Both are greyed otherwise, because a button that appears to work
	// and silently does not is the exact class of defect this project keeps
	// finding.
	const bool bAtEnd = (CurrentStep == EGNCalibStep::Done);
	if (NextButton != nullptr)
	{
		NextButton->SetIsEnabled(bCalibrationActive && !bAtEnd);
	}
	if (ApplyButton != nullptr)
	{
		ApplyButton->SetIsEnabled(bCalibrationActive && bAtEnd);
	}
	if (MeasureButton != nullptr)
	{
		MeasureButton->SetIsEnabled(bCalibrationActive && !bAtEnd);
	}
}

// ===========================================================================
// BUTTONS
// ===========================================================================

void UGNNitCalibrationWidget::HandleMeasure()
{
	// The patch centre, in THIS widget's pixels, which is what
	// MeasurePatchNits documents it wants (GNNitCalibration.h:708-711). Taken
	// from the patch's cached geometry rather than the panel's, so the sample
	// lands on the patch even if the layout above it changes height.
	FVector2D Center(0.0f, 0.0f);
	FVector2D Half(160.0f, 120.0f);
	if (Patch != nullptr)
	{
		const FGeometry& Geo = Patch->GetCachedGeometry();
		Center = Geo.GetLocalSize() * 0.5f;
		Half = FVector2D(FMath::Max(8.0f, Geo.GetLocalSize().X * 0.35f),
						 FMath::Max(8.0f, Geo.GetLocalSize().Y * 0.35f));
	}

	if (MeasurePatchNits(Center, Half))
	{
		// Measured: OnMeasuredValue fired and RefreshDisplay ran through it.
		return;
	}

	// It could not. The screen must SAY that rather than leaving the old number
	// on display as though it were current.
	LastMeasuredNits = 0.0f;
	RefreshDisplay();
}

void UGNNitCalibrationWidget::HandleNext()
{
	AdvanceToNextStep();
}

void UGNNitCalibrationWidget::HandleCancel()
{
	CancelCalibration();
}

void UGNNitCalibrationWidget::HandleApply()
{
	ApplyCalibrationAndClose();
}

void UGNNitCalibrationWidget::HandleManualSubmit()
{
	if (ManualEntry == nullptr)
	{
		return;
	}
	FString Typed = ManualEntry->GetText().ToString();
	// Trim, and refuse anything that is not a number. A partial parse would
	// silently calibrate to a value the player did not type.
	Typed.TrimStartAndEndInline();
	if (Typed.IsEmpty())
	{
		return;
	}
	float Nits = 0.0f;
	if (!LexTryParseString(Nits, *Typed))
	{
		RefreshDisplay();
		return;
	}
	SubmitManualNits(Nits);
}
