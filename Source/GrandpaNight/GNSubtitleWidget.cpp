// Night with Grandpa — subtitle widget implementation.
//
// The whole class is a poll loop over two pure getters on UGNVoiceSubsystem.
// See GNSubtitleWidget.h for the legal, packaging and tick-contract notes; the
// three that matter most when reading this file are:
//
//   * no duration is ever cached or divided here — RU and EN are timed by the
//     subsystem in the language the line is actually playing, and a local timer
//     would desync by up to 1.667 s (grandma_03: 2.039 s RU vs 3.706 s EN);
//   * EGNProximity is never read, because a distance readout deletes the game;
//   * nothing is ever Collapsed — see ClearSubtitle() for why.

#include "GNSubtitleWidget.h"

#include "GNGameUserSettings.h"
#include "GNVoiceSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Engine/World.h"

UGNSubtitleWidget::UGNSubtitleWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// Deliberately empty. In particular this constructor does NOT set
	// TickFrequency and does NOT add meta=(DisableNativeTick) — see the tick
	// contract in the header. NativeConstruct() owns the initial state.
}

bool UGNSubtitleWidget::Initialize()
{
	// Super allocates WidgetTree for a native (non-BP) class. This MUST happen
	// here and not in NativeConstruct: RebuildWidget reads WidgetTree->RootWidget
	// to build the Slate widget, and it only calls Initialize() first when
	// !bInitialized. A tree added in NativeConstruct would arrive after
	// TakeWidget() had already fallen back to an empty SSpacer.
	const bool bOk = Super::Initialize();
	BuildWidgetTree();
	return bOk;
}

void UGNSubtitleWidget::BuildWidgetTree()
{
	// Idempotent, and deferential to a Widget Blueprint: if a root already
	// exists (WBP case) or the text block is already bound, do nothing.
	if (!WidgetTree || SubtitleText || WidgetTree->RootWidget)
	{
		return;
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNSubtitleRoot"));
	if (!Root)
	{
		return;
	}
	WidgetTree->RootWidget = Root;

	SubtitleText = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("SubtitleText"));
	if (!SubtitleText)
	{
		return;
	}

	SubtitleText->SetJustification(ETextJustify::Center);
	SubtitleText->SetAutoWrapText(true);
	SubtitleText->SetFontSize(SubtitleFontSize);
	// Drop shadow instead of a background brush: ClearSubtitle() drives
	// SetRenderOpacity only and never touches Visibility, so opacity 0 has to be
	// genuinely nothing on screen. A brush would leave an empty lit box behind.
	SubtitleText->SetShadowOffset(FVector2D(1.5f, 1.5f));
	SubtitleText->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.95f));
	SubtitleText->SetColorAndOpacity(FSlateColor(FLinearColor::White));

	if (UCanvasPanelSlot* CanvasSlot = Cast<UCanvasPanelSlot>(Root->AddChild(SubtitleText)))
	{
		// A fixed 88 %-wide band, NOT SetAutoSize(true). With auto-size plus
		// auto-wrap the text block was measured against its own desired width
		// and wrapped into a narrow three-line column mid-screen — it read as a
		// text box, not a subtitle. The band gives the wrapper a real width to
		// break against, so a long line becomes two wide lines instead.
		// 5.8 FAnchors overloads: (), (float uniform), (float h, float v) and
		// (MinX, MinY, MaxX, MaxY). There is NO (FVector2D, FVector2D) form.
		CanvasSlot->SetAnchors(FAnchors(0.06f, SubtitleScreenPosition.Y,
										0.94f, SubtitleScreenPosition.Y));
		CanvasSlot->SetAlignment(FVector2D(0.5f, 0.0f)); // top-centre of the band
		CanvasSlot->SetAutoSize(false);
		CanvasSlot->SetPosition(FVector2D(0.f, 0.f));
		CanvasSlot->SetSize(FVector2D(0.f, 90.f));
		CanvasSlot->SetZOrder(0);
	}

	// Default UUserWidget visibility (SelfHitTestInvisible) is already correct —
	// the subtitle must never eat clicks meant for the game.

	// The player's chosen size, applied before the first paint. BuildWidgetTree
	// runs inside Initialize(), which runs before RebuildWidget, so this is the
	// only place that can put the right size on the FIRST frame; doing it in
	// NativeConstruct would repaint after the first render and a 1.45x player
	// would see one line at 28 px.
	ApplySubtitleScale();
}

void UGNSubtitleWidget::ApplySubtitleScale()
{
	// Null-safe by construction: GetGNSettings is a Cast that returns null in a
	// commandlet, a server, and any build whose config names a different settings
	// class, and 1.0 is the authored size - the same value the widget had before
	// this setting existed.
	const UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
	const float Scale = (Settings != nullptr) ? Settings->GetSubtitleScaleMultiplier() : 1.0f;

	if (FMath::IsNearlyEqual(Scale, AppliedScale, KINDA_SMALL_NUMBER))
	{
		// Nothing changed. This early-out is what makes a per-frame call honest:
		// SetFontSize and a slot resize are layout invalidations, and doing them
		// 60 times a second for a value that changes once a session is the kind
		// of per-frame work that later reads as a stutter nobody can place.
		return;
	}

	AppliedScale = Scale;
	AppliedFontSize = static_cast<float>(SubtitleFontSize) * Scale;
	// The band scales WITH the text. A fixed 90 px box under a 1.45x two-line
	// subtitle clips the second line - and an auto-sized box was already rejected
	// (see the comment on SetAutoSize in BuildWidgetTree) because it wrapped into
	// a narrow column. Scaling the fixed box keeps the rejected behaviour
	// rejected and gives the larger text the room it needs.
	AppliedBandHeight = 90.0f * Scale;

	if (SubtitleText != nullptr)
	{
		SubtitleText->SetFontSize(AppliedFontSize);
		if (UCanvasPanelSlot* const CanvasSlot = Cast<UCanvasPanelSlot>(SubtitleText->Slot))
		{
			CanvasSlot->SetSize(FVector2D(0.0f, AppliedBandHeight));
		}
	}
}

void UGNSubtitleWidget::NativeConstruct()
{
	Super::NativeConstruct();

	// Runs before the first paint, so the widget's first visible frame is
	// already empty instead of showing one frame of bare text background.
	ClearSubtitle();
}

void UGNSubtitleWidget::NativeDestruct()
{
	// Drop the line text on the way out. DisplayedText is a UPROPERTY so the GC
	// would handle it anyway, but a destructed widget must not keep a stale
	// string alive in the designer preview either.
	ClearSubtitle();

	Super::NativeDestruct();
}

void UGNSubtitleWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	// Before the text poll, so a size change and a line change land on the same
	// frame. Cheap when nothing changed - see the early-out in the definition.
	ApplySubtitleScale();

	UGNVoiceSubsystem* Voice = GetVoiceSubsystem();
	if (!Voice)
	{
		// No world (teardown, designer preview, or a world type without world
		// subsystems). Show nothing rather than an empty box.
		ClearSubtitle();
		return;
	}

	const FText Line = Voice->GetActiveSubtitle();

	// Empty text is the ONLY reliable "nothing is playing" test.
	//
	// Not IsPlaying(): that is literally `ActiveAudio != nullptr`
	// (GNVoiceSubsystem.h:152), and the audio component is only created when
	// the player controller HAS a pawn (GNVoiceSubsystem.cpp:623-629). During a
	// cutscene, or any frame where the pawn is null, PlayVoiceLine still sets
	// ActiveIndex and still runs LineTimer, so the line is genuinely playing and
	// genuinely audible-to-subtitle — but IsPlaying() reports false. Keying the
	// widget off IsPlaying() would drop the subtitles for exactly the frames
	// CUTSCENE_SPECS.md §5.2 cares about.
	//
	// This also covers the manifest-failed case for free: LoadVoiceManifest()
	// returning false leaves ActiveIndex at INDEX_NONE, so GetActiveSubtitle()
	// returns empty and the widget stays hidden with no extra branch.
	if (Line.IsEmpty())
	{
		ClearSubtitle();
		return;
	}

	// Only touch the TextBlock when the string really changed. This is also the
	// live-language-switch path: SetLanguage() restarts the line in the new
	// language, the RU and EN rows differ, so the compare misses and the new
	// text lands on the same frame the subsystem swapped it.
	if (!Line.EqualTo(DisplayedText))
	{
		DisplayedText = Line;
		if (SubtitleText)
		{
			SubtitleText->SetText(DisplayedText);
		}
		// One line per line-change. This is the only place that can prove the
		// whole presentation chain end to end — widget built, TextBlock bound,
		// subsystem polled, manifest text non-empty — and it is the difference
		// between "the subtitle system is wired" and "a subtitle is on screen".
		UE_LOG(LogTemp, Log, TEXT("[GNSubtitle] line bound: bound=%d chars=%d text='%s'"),
			SubtitleText ? 1 : 0, DisplayedText.ToString().Len(), *DisplayedText.ToString());
	}

	// 0.25 s in / 0.5 s out, computed by the subsystem against ActiveLang's own
	// duration. Read verbatim, never recomputed.
	DisplayOpacity = Voice->GetSubtitleFade();
	SetRenderOpacity(DisplayOpacity);
}

UGNVoiceSubsystem* UGNSubtitleWidget::GetVoiceSubsystem() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;
}

void UGNSubtitleWidget::ClearSubtitle()
{
	// NOT SetVisibility(ESlateVisibility::Collapsed).
	//
	// Collapsing is the obvious way to hide a widget and it is the wrong one
	// here: this class lives or dies on NativeTick running every frame, and the
	// tick gate (UUserWidget::UpdateCanTick) is driven by SObjectWidget's
	// can-tick flag. Rather than reason about whether a collapsed SObjectWidget
	// keeps being ticked — untestable without the editor, and a wrong answer
	// kills every subtitle in the game — this class leaves Visibility alone and
	// drives SetRenderOpacity only. WBP_Subtitle contains a TextBlock and no
	// background brush, so opacity 0 is genuinely nothing on screen: there is no
	// empty box to see, which was the actual requirement.
	if (!DisplayedText.IsEmpty())
	{
		DisplayedText = FText::GetEmpty();
		if (SubtitleText)
		{
			SubtitleText->SetText(DisplayedText);
		}
	}

	if (DisplayOpacity > 0.0f)
	{
		DisplayOpacity = 0.0f;
		SetRenderOpacity(0.0f);
	}
}
