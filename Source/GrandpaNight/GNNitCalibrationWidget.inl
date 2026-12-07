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
		// ⛔ SetWrapTextAt IS THE FIX FOR THE OVERLAP, AND SetAutoWrapText ALONE
		// IS THE BUG. An auto-wrapping UTextBlock knows how wide it is ONLY from
		// the PREVIOUS paint, so its DESIRED HEIGHT is measured one frame late:
		//
		//   FSlateTextBlockLayout::CachedSize is constructed zeroed -
		//     SlateTextBlockLayout.cpp:11  , CachedSize(ForceInitToZero)
		//   and the header says what it is for -
		//     SlateTextBlockLayout.h:271-272  "The last known size of the layout
		//       from the previous OnPaint, used to guess at an auto-wrapping
		//       width in ComputeDesiredSize"
		//   CalculateWrappingWidth() therefore returns 0 on the first pass -
		//     SlateTextBlockLayout.cpp:397-408
		//         float WrappingWidth = CachedWrapTextAt;
		//         if (bCachedAutoWrapText && CachedSize.X >= 1.0f)
		//         { WrappingWidth = ... : CachedSize.X; }
		//         return FMath::Max(0.0f, WrappingWidth);
		//   and a wrapping width of 0 is NO WRAP, so ComputeDesiredSize returns a
		//     ONE-LINE height - STextBlock.cpp:352-355 returns TextLayoutCache->
		//     GetDesiredSize() computed at that width.
		//
		// The vertical box then allots the notice ONE line, and OnPaint - which
		// is where CachedSize finally gets set, SlateTextBlockLayout.cpp:240,
		//     CachedSize = FVector2f(InAllottedGeometry.GetLocalSize());
		// - re-wraps at the real width and paints the overflow on top of whatever
		// is next. On this screen that is the value line: the notice's second
		// line "display." landed on top of "no measurement yet".
		//
		// MEASURED off the render this replaced (Saved/shots/gn_calib_screen.png
		// at the 2249ad2 build, 1280x720, read with my own eyes): the notice runs
		// "...not a fault in your" on line 1 out to x=1157 and drops only
		// "display." to line 2, where it collides with "no measurement yet".
		//
		// WHY THE ColumnBox's WidthOverride(1100) COULD NOT HAVE FIXED IT, which
		// is the half of this that had been assumed rather than measured. The
		// WidthOverride only edits SBox's *desired* size; the Border arranges its
		// child through FSlateChildSlot, and a Fill-aligned slot is handed the
		// whole allotted rect regardless of what the child asked for. The measured
		// proof is in the same PNG: the entry box and all four buttons span
		// x = 56..1223, i.e. 1168 px = 1280 - 2*56, which is the Border's INNER
		// WIDTH. The column is 1168 px wide, not 1100, so the override is inert -
		// and even at a perfect 1100 the auto-wrap height would still have been
		// measured at 0 and the collision would still have happened.
		//
		// An explicit WrapTextAt sidesteps the whole chain, because
		// CalculateWrappingWidth() takes CachedWrapTextAt FIRST and only prefers
		// the cached size if it is SMALLER:
		//     WrappingWidth = (WrappingWidth >= 1.0f) ? FMath::Min(WrappingWidth,
		//                      CachedSize.X) : CachedSize.X;
		// so 1100 stands on the first pass and stays 1100 on every later one.
		// 1100 < the column's real 1168, so nothing is clipped; the wrap point
		// moves at most one word earlier than it was.
		Block->SetWrapTextAt(1100.0f);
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
	// ⚠ THE VERTICAL PADDING IS ZERO AND MUST STAY ZERO, but the reason the old
	// comment gave for it is wrong. It said the 700 px of content needed 720, so
	// any padding overflowed. The content now ends at y = 712 of 720 - it does
	// NOT fit in 700 either, and ColumnBox->SetHeightOverride(700) is exceeded by
	// 12 px. That override is inert for the same reason SetWidthOverride(1100) is
	// (see below): a Fill-aligned FSlateChildSlot hands the child the whole
	// allotted rect. The real budget is the Border's INNER HEIGHT, which is why
	// the padding stays 0 vertically: FMargin(56, 40) would cut the inner height
	// to 640 and would clip the button stack by 72 px. Do not read 700 as a
	// constraint that is being honoured - it is not, and the render is the
	// authority.
	//
	// MEASURED, not predicted, from the RHI render at this value
	// (Saved/shots/gn_calib_screen.png, 1280x720, read back with PIL):
	//   lit columns span x = 56..1223, i.e. 1168 px = 1280 - 2*56, so the inset
	//     is real on BOTH edges and not just the left.
	//   the patch's left edge sits at x = 430 and RendersThePatch still measures
	//     126000 white px = 13.7%, so the patch is whole and not clipped.
	//   four separate text bands, with empty rows between every one:
	//     y 342..371  x  57..526   the step title
	//     y 382..401  x  57..1155  notice line 1 (1099 px wide - i.e. it wraps
	//                               at WrapTextAt 1100, not at the column's 1168)
	//     y 406..425  x  56..122   notice line 2, "display.", 67 px, ALONE
	//     y 440..460  x  57..278   "no measurement yet", ALONE, 14 empty rows
	//                               below the line above it
	//   content ends at y = 712, leaving 7 px to the bottom of a 720 px frame.
	//     ⚠ THAT 7 px IS THE NEW BUDGET, down from 31 px before the wrap fix,
	//     because the notice now correctly claims its second line's height. It is
	//     enough - nothing is clipped and every button's border is complete - but
	//     it is one text line from being a clipped screen, so a LONGER notice
	//     string now needs the notice font or the wording shortened, not the
	//     padding trimmed.
	Backdrop->SetPadding(FMargin(56.0f, 0.0f));

	// A finite size for the column. ⚠ THIS IS NOT WHAT FIXES THE WRAP, and the
	// comment that used to stand here was wrong about that in a way that cost a
	// render: it claimed a fixed column "gives the wrapper a real width to break
	// against". It does not. The Border arranges this SizeBox through a Fill-
	// aligned FSlateChildSlot, which hands the child the whole allotted rect
	// regardless of the override, so the column is 1168 px wide and the 1100 below
	// is inert - MEASURED: the entry box and all four buttons span x = 56..1223 =
	// 1280 - 2*56. The wrap is fixed by SetWrapTextAt(1100) in MakeLabel above,
	// which is the only thing that changes the desired HEIGHT. The box is kept
	// because the 700 px height override is load-bearing for the fit, and because
	// it matches the wrap width the labels now use. The same reason
	// GNSubtitleWidget uses a fixed-width canvas band rather than SetAutoSize
	// (GNSubtitleWidget.cpp:78-84).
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
		// ColumnBox could not be built, so the column goes in directly. The labels
		// still wrap correctly - SetWrapTextAt is on the text blocks, not on the
		// box - which is why this fallback is safe, and the reason to keep the
		// wrap fix over there rather than here.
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

		// W99/RV11-M3. The box used to accept a number and discard it: nothing
		// bound OnTextCommitted, HandleManualSubmit had no caller, and the
		// UseTyped enum member never became a button. Enter (and focus loss) now
		// submits through the same clamp the measured path uses. A "Use Typed
		// Value" button was the other fix; the measured layout has 7 px of vertical
		// budget (:334), so a fifth button would clip the screen.
		Entry->OnTextCommitted.AddDynamic(this, &UGNNitCalibrationWidget::HandleManualTextCommitted);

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
	using namespace GNCalibWidgetPrivate;

	if (StepText != nullptr)
	{
		// W99/RV11-H1, and it is the exact defect this class was built to end:
		// StepText used to be written ONCE, at tree-build time, when CurrentStep was
		// still its member default. Every later page change went through this
		// function, which rewrote the notice, the value and the buttons but never
		// the title — so the four-page wizard displayed "SDR 1/4" on all four pages,
		// and on all three HDR pages too. The title is state; state is rendered here.
		StepText->SetText(StepLabel(CurrentStep));
	}

	if (NoticeText != nullptr)
	{
		// THE NOTICES COMPOSE; they used to compete. This was one if/else chain, so
		// the first true condition hid every later one. On this machine
		// IsHDRAvailable() is always false, which meant the player was told the game
		// is calibrating in SDR and was NEVER told the number must be typed when the
		// framebuffer could not be read back — the one thing the header says the UI
		// has to say (GNNitCalibration.h:706-712, W99/RV11-L2).
		//
		// ⚠ LENGTH BUDGET. The notice is the tallest label on the screen and the
		// measured layout ends at y = 712 of 720 (:334), i.e. one text line from a
		// clipped screen. Today's project sentence is 141 characters and renders as
		// a 1099-px line plus an 8-character second line (:328-333), so the line
		// capacity is ~133 characters. Appending the 100-character read-back
		// sentence makes 242 — still two lines (133 + 109), 24 characters inside the
		// measured width. A THIRD sentence would be a clipped screen, which is why
		// the write-refusal verdict goes on the value line below and not here.
		// ⚠ The render gate has not been re-run (no editor this pass), so this is
		// arithmetic against the recorded render, not a new measurement.
		FText Notice;
		auto Append = [&Notice](const FText& Sentence)
		{
			if (Sentence.IsEmpty())
			{
				return;
			}
			Notice = Notice.IsEmpty()
				? Sentence
				: FText::Format(FText::FromString(TEXT("{0} {1}")), Notice, Sentence);
		};

		if (!IsHDRAvailable())
		{
			// Both gates, and the ORDER matters: "your panel reports no HDR" is
			// unfixable in settings while "the project has HDR compiled out" is
			// one ini line, and folding them together makes the two
			// indistinguishable - which is the stated reason the two queries
			// are separate (GNNitCalibration.h:697-701).
			Append(IsHDRBlockedByProjectPolicy()
				? FText::FromString(TEXT("HDR is switched off in this build's configuration, so the "
										 "game is calibrating in SDR. This is a project setting, not "
										 "a fault in your display."))
				: FText::FromString(TEXT("This display reports no HDR output, so the game is "
										 "calibrating in SDR instead.")));
		}

		if (!IsReadBackAvailable())
		{
			// Says the number is TYPED, not measured. A read-back that cannot be
			// trusted is worse than none, and the screen must not imply otherwise.
			Append(FText::FromString(TEXT("The framebuffer cannot be read back right now, so "
										 "the value below is one you type, not one measured.")));
		}

		NoticeText->SetText(Notice);
	}

	if (ValueText != nullptr)
	{
		const bool bVerifyPage = (CurrentStep == EGNCalibStep::SDR_Verify)
			|| (CurrentStep == EGNCalibStep::HDR_Verify);

		FText Value;
		if (bVerifyPage)
		{
			// W99/RV11-M4. This page exists to report what the three working pages
			// recorded, and it used to show LastMeasuredNits like every other page —
			// a number AdvanceToNextStep has just cleared. MeasuredBlackNits had no
			// reader anywhere in C++ or Blueprint; it is read here through the new
			// getters. "not measured" is the honest word for a zero, because zero is
			// also what a skipped page stores.
			auto AsNits = [](float Nits)
			{
				return Nits > 0.0f
					? FText::Format(FText::FromString(TEXT("{0} nits")),
						FText::AsNumber(static_cast<double>(Nits)))
					: FText::FromString(TEXT("not measured"));
			};
			Value = FText::Format(
				FText::FromString(TEXT("black {0} / paper white {1} / peak {2}")),
				AsNits(MeasuredBlackNits),
				AsNits(MeasuredPaperWhiteNits),
				AsNits(MeasuredPeakNits));
		}
		else if (LastMeasuredNits > 0.0f)
		{
			// The manual marker is not decoration. bLastMeasurementManual is the
			// only thing distinguishing a typed number from a GPU one, and this is
			// where the player has to see it.
			Value = FText::Format(
				FText::FromString(TEXT("{0} nits{1}")),
				FText::AsNumber(static_cast<double>(LastMeasuredNits)),
				bLastMeasurementManual
					? FText::FromString(TEXT("  (typed by hand)"))
					: FText::GetEmpty());
		}
		else
		{
			Value = FText::FromString(TEXT("no measurement yet"));
		}

		// W99/RV11-M5: a refused cvar write was recorded in bLastWriteVerified and
		// never rendered, which is the silent refusal the writer warns about. It
		// goes on this line rather than the notice because this label has spare
		// horizontal room and the notice has none (see the length budget above).
		if (!bLastWriteVerified)
		{
			Value = FText::Format(
				FText::FromString(TEXT("{0} - the engine refused the last change")),
				Value);
		}

		ValueText->SetText(Value);
	}

	// Apply is live only on the last page of a branch, Next only before it; both
	// are greyed otherwise, because a live-looking button that silently does
	// nothing is the exact defect this project keeps finding (RV11-H5). Cancel
	// is greyed while the session is inactive — after Apply (:1430) or Cancel
	// (:1504) — since CancelCalibration early-returns on !bCalibrationActive
	// (:1472-1475); a live Cancel then is that defect. Done by Next is NOT that
	// state: AdvanceToNextStep (:1284-1287) keeps it active so Cancel can restore.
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
	if (CancelButton != nullptr)
	{
		CancelButton->SetIsEnabled(bCalibrationActive);
	}
}

// ===========================================================================
// BUTTONS
// ===========================================================================

void UGNNitCalibrationWidget::HandleMeasure()
{
	// The patch centre, in THIS widget's pixels, which is what MeasurePatchNits
	// documents it wants (GNNitCalibration.h:785-789). Taken from the patch's
	// cached geometry rather than the panel's, so the sample lands on the patch
	// even if the layout above it changes height.
	//
	// ⛔ W99/RV11-H2: the old code passed Geo.GetLocalSize() * 0.5f straight
	// through, and that is a PATCH-LOCAL coordinate. For the measured layout the
	// patch's left edge is at widget x = 430 (:325), so the rect (63,45)-(357,255)
	// sampled the black backdrop to the LEFT of the patch — on the black-point page
	// it read ~0 nits and looked plausible, and the paper-white page could never be
	// measured at all. The patch-local centre must be mapped to absolute, then back
	// into this widget's local pixels, because that is the frame the screenshot API
	// offsets from (SlateApplication.cpp:4521-4524).
	FVector2D Center(0.0f, 0.0f);
	FVector2D Half(160.0f, 120.0f);
	if (Patch != nullptr)
	{
		const FGeometry& Geo = Patch->GetCachedGeometry();
		const FVector2D PatchSize = Geo.GetLocalSize();
		const FVector2D PatchCenterLocal(PatchSize.X * 0.5f, PatchSize.Y * 0.5f);
		Half = FVector2D(FMath::Max(8.0f, PatchSize.X * 0.35f),
						 FMath::Max(8.0f, PatchSize.Y * 0.35f));

		const FVector2D PatchCenterAbsolute = Geo.LocalToAbsolute(PatchCenterLocal);
		if (const TSharedPtr<SWidget> Self = GetCachedWidget())
		{
			Center = Self->GetCachedGeometry().AbsoluteToLocal(PatchCenterAbsolute);
		}
		else
		{
			// Unreachable through the button: MeasurePatchNits refuses before it
			// reads the coordinate when there is no live window. Kept defined so a
			// direct call from a test has no uninitialised argument.
			Center = PatchCenterAbsolute;
		}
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
	// W99/RV11-H5: Cancel restores and removes the widget; NotifyClosed then clears
	// the owning menu's CalibrationWidget pointer so the calibration row still
	// opens a NEW screen later in the same menu session. Safe from this entry
	// point only — the menu reaches CancelCalibration directly, never through this
	// handler (see UGNNitCalibrationWidget::NotifyClosed in GNNitCalibration.cpp).
	CancelCalibration();
	NotifyClosed();
}

void UGNNitCalibrationWidget::HandleApply()
{
	ApplyCalibrationAndClose();
}

void UGNNitCalibrationWidget::HandleManualSubmit()
{
	// Kept as the BlueprintCallable "read the box now" entry point; the built
	// tree's own path is the commit handler below.
	if (ManualEntry == nullptr)
	{
		return;
	}
	HandleManualTextCommitted(ManualEntry->GetText(), ETextCommit::OnEnter);
}

void UGNNitCalibrationWidget::HandleManualTextCommitted(
	const FText& InText, ETextCommit::Type CommitMethod)
{
	// W99/RV11-M3: bound to UEditableTextBox::OnTextCommitted at tree build
	// (GNNitCalibrationWidget.inl, the manual-entry block). Ignore OnCleared — the
	// player emptying the box is not a submission — and refuse anything that is
	// not a number rather than letting LexTryParseString's partial parse calibrate
	// to a value the player did not type.
	if (CommitMethod == ETextCommit::OnCleared)
	{
		return;
	}

	FString Typed = InText.ToString();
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
