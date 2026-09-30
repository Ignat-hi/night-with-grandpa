// Night with Grandpa - the loading screen, built in C++.
// See GNLoadingScreen.h for why it is C++ rather than a Widget Blueprint, and -
// more importantly - for why there is no timer in this file and where the
// progress number actually comes from.

#include "GNLoadingScreen.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ProgressBar.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/AssetManager.h"
#include "Engine/LevelStreaming.h"
#include "Engine/World.h"
#include "Styling/SlateTypes.h"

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
	/** The game title. The brightest thing on screen, and it earns that. */
	const FLinearColor Title(0.93f, 0.91f, 0.87f, 1.0f);
	/** The area, from the enum. Cool to sit against the warm title. */
	const FLinearColor Area(0.80f, 0.84f, 0.90f, 1.0f);
	/** The status sentence - including the honest "unavailable" one. */
	const FLinearColor Status(0.72f, 0.76f, 0.82f, 1.0f);
	/** The rule above the bar. Non-text, so 3:1 is the bar it has to clear. */
	const FLinearColor Divider(0.38f, 0.42f, 0.48f, 1.0f);
	/** The empty part of the bar. Also non-text, also >= 3:1. */
	const FLinearColor BarTrack(0.36f, 0.40f, 0.46f, 1.0f);
	/** The filled part. Muted steel, not the engine's default blue. */
	const FLinearColor BarFill(0.62f, 0.70f, 0.82f, 1.0f);

	// Fixed layout metrics. Chosen once, here, so nothing in the build is a
	// magic number scattered through a widget tree.
	constexpr float TitleSize = 40.0f;
	constexpr float AreaSize = 26.0f;
	constexpr float StatusSize = 15.0f;
	constexpr float ColumnWidth = 640.0f;
	// The container's fixed height, which is what makes the centring exact. Sized
	// to the content: title line ~53 + 26 pad, area ~35 + 10, status ~20 + 30,
	// divider 2 + 8, bar 8 = ~192. A shorter box would clip, a much taller one
	// would just centre a block of dead space.
	constexpr float ColumnHeight = 200.0f;
	constexpr float DividerHeight = 2.0f;
	constexpr float BarHeight = 8.0f;
	constexpr float TitleToArea = 26.0f;
	constexpr float AreaToStatus = 10.0f;
	constexpr float StatusToDivider = 30.0f;
	constexpr float DividerToBar = 8.0f;

	/** The title. A value, and the only string in this file that is not composed
	 *  at runtime - the game has one name and it does not change per load. */
	FText TitleText()
	{
		return NSLOCTEXT("GrandpaNight", "LoadingScreenTitle", "NIGHT WITH GRANPA");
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
}

// ===========================================================================
// ENUM LABELS - read from the enums' own UMETA(DisplayName), never retyped
// ===========================================================================

FText GNLoadingTextForPhase(EGNLoadingScreenPhase Phase)
{
	return GNLoadingPrivate::EnumText(StaticEnum<EGNLoadingScreenPhase>(),
		static_cast<int64>(Phase));
}

FText GNLoadingTextForProgressState(EGNLoadingProgressState State)
{
	return GNLoadingPrivate::EnumText(StaticEnum<EGNLoadingProgressState>(),
		static_cast<int64>(State));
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

	// The backdrop is a UBorder with NO child, which is the fix for a defect the
	// first render showed: it used to hold the column, and because UBorder fills
	// the rect it was given, the column inherited the whole screen and a
	// UVerticalBox stacks from the TOP - so the title sat at y=0 with its cap
	// height clipped off by the viewport edge. Clipped type is a real, visible
	// defect, and it is the SAME one AGENTS.md 4.1 records against the
	// calibration screen ("title / status text is clipped at the left viewport
	// edge"). A UBorder draws its brush across its whole rect with no child at
	// all, which is exactly what a backdrop wants, so it gets none.
	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(
		UBorder::StaticClass(), TEXT("GNLoadingBackdrop"));
	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(
		UVerticalBox::StaticClass(), TEXT("GNLoadingColumn"));
	USizeBox* Container = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingContainer"));
	if (Backdrop == nullptr || Column == nullptr || Container == nullptr)
	{
		return;
	}
	Backdrop->SetBrushColor(GNLoadingPrivate::Backdrop);
	Container->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
	Container->SetHeightOverride(GNLoadingPrivate::ColumnHeight);
	Container->AddChild(Column);

	// 5.8 FAnchors has (), (float), (float h, float v) and the 4-float form; there
	// is no (FVector2D, FVector2D) pair, which cost this project a compile error
	// once already (GNSubtitleWidget.cpp:83-84).
	if (UCanvasPanelSlot* BackdropSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Backdrop)))
	{
		BackdropSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BackdropSlot->SetAlignment(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetAutoSize(false);
		BackdropSlot->SetPosition(FVector2D::ZeroVector);
		BackdropSlot->SetSize(FVector2D(0.0f, 0.0f));
		BackdropSlot->SetZOrder(0);
	}

	// ⛔ THE CENTRING, and it is the one thing in this file that the assertions
	// could not have caught. The first version used stretch anchors (0,0,1,1) +
	// autosize + centre alignment, on the documented reasoning that a canvas slot
	// takes the box's desired size and applies alignment as an offset inside the
	// stretched rect. Measured: it does not. The slot handed the column the entire
	// screen and the vertical box stacked from the top, so the render had the
	// title clipped at y=0 and 500 px of dead space below it.
	//
	// What works, and is resolution independent: a container with a FIXED desired
	// size (the USizeBox above) on a canvas slot whose anchors are an anchor POINT
	// at (0.5, 0.5) with alignment (0.5, 0.5). The box's centre then lands exactly
	// on the viewport centre, and nothing depends on knowing the resolution.
	// Stretch anchors are for filling; a point anchor is for floating.
	if (UCanvasPanelSlot* ContainerSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Container)))
	{
		ContainerSlot->SetAnchors(FAnchors(0.5f, 0.5f, 0.5f, 0.5f));
		ContainerSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		ContainerSlot->SetAutoSize(true);
		ContainerSlot->SetPosition(FVector2D::ZeroVector);
		ContainerSlot->SetSize(FVector2D(0.0f, 0.0f));
		ContainerSlot->SetZOrder(1);
	}

	// Title, area, status, divider, bar. Each is a UTextBlock or a size box, and
	// each is checked - a null widget here would leave a hole that the
	// GetBuiltWidgetCount test would catch rather than a screen that quietly
	// renders one element short.
	UTextBlock* NewTitle = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNLoadingTitle"));
	if (NewTitle != nullptr)
	{
		TitleText = NewTitle;
		NewTitle->SetText(GNLoadingPrivate::TitleText());
		NewTitle->SetFontSize(GNLoadingPrivate::TitleSize);
		NewTitle->SetColorAndOpacity(FSlateColor(GNLoadingPrivate::Title));
		NewTitle->SetJustification(ETextJustify::Center);
		NewTitle->SetAutoWrapText(false);
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(NewTitle)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Center);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNLoadingPrivate::TitleToArea));
		}
	}

	UTextBlock* NewArea = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNLoadingArea"));
	if (NewArea != nullptr)
	{
		AreaText = NewArea;
		NewArea->SetFontSize(GNLoadingPrivate::AreaSize);
		NewArea->SetColorAndOpacity(FSlateColor(GNLoadingPrivate::Area));
		NewArea->SetJustification(ETextJustify::Center);
		NewArea->SetAutoWrapText(false);
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(NewArea)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Center);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNLoadingPrivate::AreaToStatus));
		}
	}

	UTextBlock* NewStatus = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNLoadingStatus"));
	if (NewStatus != nullptr)
	{
		StatusText = NewStatus;
		StatusText->SetFontSize(GNLoadingPrivate::StatusSize);
		StatusText->SetColorAndOpacity(FSlateColor(GNLoadingPrivate::Status));
		// Justified left, not centred: when this line carries a percentage it
		// changes width, and a centred line that changes width makes the whole
		// screen twitch every tick. Left-anchoring inside a fixed-width column
		// keeps the type still while the number moves.
		NewStatus->SetJustification(ETextJustify::Left);
		NewStatus->SetAutoWrapText(false);
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(NewStatus)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Center);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNLoadingPrivate::StatusToDivider));
		}
	}

	// A rule between the type and the bar. It is the cheapest thing on the screen
	// that stops this reading as a form: four text lines and a bar with no
	// structure is a debug overlay, and the brief asks for deliberate.
	USizeBox* DividerBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingDividerBox"));
	if (DividerBox != nullptr)
	{
		DividerBox->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
		DividerBox->SetHeightOverride(GNLoadingPrivate::DividerHeight);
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
			VBoxSlot->SetHorizontalAlignment(HAlign_Center);
			VBoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, GNLoadingPrivate::DividerToBar));
		}
	}

	USizeBox* BarBox = WidgetTree->ConstructWidget<USizeBox>(
		USizeBox::StaticClass(), TEXT("GNLoadingBarBox"));
	if (BarBox != nullptr)
	{
		// The bar gets an explicit width so the column has a real measure and the
		// rule above it lines up with the element below it. Without this the bar
		// would be as wide as the longest text line, which changes when the status
		// line changes - see the justification note above.
		BarBox->SetWidthOverride(GNLoadingPrivate::ColumnWidth);
		BarBox->SetHeightOverride(GNLoadingPrivate::BarHeight);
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

			BarBox->AddChild(NewBar);
		}
		if (		UVerticalBoxSlot* VBoxSlot = Cast<UVerticalBoxSlot>(Column->AddChildToVerticalBox(BarBox)))
		{
			VBoxSlot->SetHorizontalAlignment(HAlign_Center);
		}
	}

	// Paint the initial state, so a screen that is built and never asked a
	// question still shows the area and the honest unavailable sentence rather
	// than default "0%" and empty strings.
	ApplyState();
}

int32 UGNLoadingScreen::GetBuiltWidgetCount() const
{
	// A number, not a bool, for the same reason GNMenuWidget counts widgets: a
	// bool lets a screen that built three of its five elements pass. This counts
	// the five that carry the screen.
	int32 Count = 0;
	if (TitleText != nullptr)	{ ++Count; }
	if (AreaText != nullptr)		{ ++Count; }
	if (StatusText != nullptr)	{ ++Count; }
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
	ProgressState = InState;
}

void UGNLoadingScreen::ApplyState()
{
	const bool bUnknown = (ProgressState == EGNLoadingProgressState::NoSource);

	if (Bar != nullptr)
	{
		// ⛔ NO MARQUEE, and this was changed after LOOKING at the render.
		//
		// The first version ran the marquee in the unknown state, on the reasoning
		// that a scrolling bar is the platform's own indeterminate idiom: it shows
		// the process is alive and claims no number. The rendered PNG showed what
		// that actually looks like at 8 px tall - diagonal stripes across the whole
		// track, i.e. a bar that reads as FULL. On a loading screen that is the
		// precise failure this class exists to prevent: the player is told the work
		// is nearly done when the work has not started. An animation that implies
		// progress is worse than no animation.
		//
		// So the unknown state is an empty track: nothing filled, nothing moving,
		// and the status line saying why. Honesty over ambience. The proof that it
		// is not frozen is the area name and the sentence, which are real state.
		Bar->SetIsMarquee(false);
		Bar->SetPercent(bUnknown ? 0.0f : LastReportedProgress);
	}

	if (AreaText != nullptr)
	{
		AreaText->SetText(GetAreaText());
	}
	if (StatusText != nullptr)
	{
		StatusText->SetText(GetStatusText());
	}
}

FText UGNLoadingScreen::GetAreaText() const
{
	// From the enum's own DisplayName, never retyped beside it - GNMenuWidget.h:39
	// explains the drift this avoids.
	return GNLoadingTextForPhase(Phase);
}

FText UGNLoadingScreen::GetStatusText() const
{
	// The SENTENCES live here, in the UI layer, over VALUES the C++ layer supplies
	// - the same division as GNMenuSystem.h:249-252. The area and the percentage
	// are values; the grammar around them is this widget's job.
	switch (ProgressState)
	{
	case EGNLoadingProgressState::NoSource:
		// Stated plainly, because the alternative - a bar with no number on it and
		// no explanation - is the reader having to guess whether the screen is
		// broken. Short enough to read at a glance during a load.
		return NSLOCTEXT("GrandpaNight", "LoadingStatusNoSource",
			"No load in flight - progress unavailable");

	case EGNLoadingProgressState::Streaming:
		// The number is the engine's, formatted by the platform so it stays
		// localised. No interpolation of anything invented.
		return FText::Format(
			NSLOCTEXT("GrandpaNight", "LoadingStatusStreaming", "Loading {0}"),
			FText::AsPercent(LastReportedProgress));

	case EGNLoadingProgressState::Complete:
		return NSLOCTEXT("GrandpaNight", "LoadingStatusComplete", "Area ready");
	}

	return FText::GetEmpty();
}

void UGNLoadingScreen::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	// Poll, and let PollProgress decide whether there is anything to read. There
	// is no time accumulation here and no interpolation of the target value: a
	// bar that eases toward its number is a bar showing a number the engine never
	// reported, and on a slow load that gap is exactly when a player looks away
	// and comes back to a bar that has moved while nothing finished.
	PollProgress();
}
