// Night with Grandpa — night HUD implementation.
//
// Read GNHudWidget.h first: it carries the spec citations (UI_SPEC.md §3.2,
// §5.2, §1.2), the tick contract, and why the clock is polled rather than
// driven by OnGameHourPassed. This file is the mechanical half.

#include "GNHudWidget.h"

#include "GNVoiceSubsystem.h"
#include "GrandpaNightGameMode.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace GNHudPrivate
{
	/** UI_SPEC.md §3.2: #C8C2B4 dirty bone. Never pure white — pure white on a
	 *  night scene reads as a UI overlay, which is the one thing this must not
	 *  look like. */
	static const FLinearColor ClockColourNormal(0.7843f, 0.7608f, 0.7059f, 1.0f);

	/** UI_SPEC.md §3.2: #D8C89A sodium amber, the last hour only. */
	static const FLinearColor ClockColourFinalHour(0.8471f, 0.7843f, 0.6039f, 1.0f);

	/** UI_SPEC.md §5.2: #B0AA9C. */
	static const FLinearColor ObjectiveColour(0.6902f, 0.6667f, 0.6118f, 1.0f);

	/** The last hour is 05:00-06:00, i.e. progress 5/6 onward. Stated as the
	 *  exact fraction rather than the spec's rounded 0.833, because 0.833 is
	 *  4.998 h: a rounded threshold would turn the clock amber two seconds
	 *  early, and UI_SPEC.md §3.2's parenthetical is "(hour 5)". */
	static const float FinalHourProgress = 5.0f / 6.0f;
}

UGNHudWidget::UGNHudWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// Deliberately empty: no TickFrequency, no meta=(DisableNativeTick). See the
	// tick contract in the header — setting a frequency DISABLES native ticking
	// for a WBP child (GNSubtitleWidget.h:69-81).
}

bool UGNHudWidget::Initialize()
{
	// MUST be here and not in NativeConstruct: RebuildWidget reads
	// WidgetTree->RootWidget to build the Slate widget and only calls
	// Initialize() first when !bInitialized. A tree built later arrives after
	// TakeWidget() has already fallen back to an empty SSpacer.
	const bool bOk = Super::Initialize();
	BuildWidgetTree();
	return bOk;
}

void UGNHudWidget::BuildWidgetTree()
{
	if (!WidgetTree || ClockTextBlock || WidgetTree->RootWidget)
	{
		return; // idempotent, and deferential to a Widget Blueprint
	}

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNHudRoot"));
	if (!Root)
	{
		return;
	}
	WidgetTree->RootWidget = Root;

	// --- Night clock: top-centre, 40 px down, 200 x 48 box -------------------
	ClockTextBlock = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNNightClock"));
	if (ClockTextBlock)
	{
		ClockTextBlock->SetJustification(ETextJustify::Center);
		ClockTextBlock->SetAutoWrapText(false);
		ClockTextBlock->SetFontSize(ClockFontSize);
		ClockTextBlock->SetColorAndOpacity(FSlateColor(GNHudPrivate::ClockColourNormal));
		// Same 2 px shadow as the subtitle. A thin numeral on a night scene
		// disappears into the sodium-lamp bloom without one.
		ClockTextBlock->SetShadowOffset(FVector2D(2.0f, 2.0f));
		ClockTextBlock->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
		ClockTextBlock->SetText(FText::GetEmpty());

		if (UCanvasPanelSlot* ClockSlot = Cast<UCanvasPanelSlot>(Root->AddChild(ClockTextBlock)))
		{
			// 5.8 FAnchors overloads: (), (uniform), (h, v), (MinX, MinY, MaxX, MaxY).
			// There is no (FVector2D, FVector2D) form.
			ClockSlot->SetAnchors(FAnchors(0.5f, 0.0f, 0.5f, 0.0f));
			ClockSlot->SetAlignment(FVector2D(0.5f, 0.0f));
			ClockSlot->SetAutoSize(false);
			ClockSlot->SetPosition(FVector2D(0.0f, ClockTopOffset));
			ClockSlot->SetSize(FVector2D(200.0f, 48.0f));
			ClockSlot->SetZOrder(10);
		}
	}

	// --- Objective line: top-centre, under the clock, 900 px wide band -------
	ObjectiveTextBlock = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNObjectiveLine"));
	if (ObjectiveTextBlock)
	{
		ObjectiveTextBlock->SetJustification(ETextJustify::Center);
		ObjectiveTextBlock->SetAutoWrapText(true);
		ObjectiveTextBlock->SetFontSize(ObjectiveFontSize);
		ObjectiveTextBlock->SetColorAndOpacity(FSlateColor(GNHudPrivate::ObjectiveColour));
		ObjectiveTextBlock->SetShadowOffset(FVector2D(2.0f, 2.0f));
		ObjectiveTextBlock->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
		ObjectiveTextBlock->SetText(FText::GetEmpty());

		if (UCanvasPanelSlot* ObjectiveSlot = Cast<UCanvasPanelSlot>(Root->AddChild(ObjectiveTextBlock)))
		{
			// A fixed band, not SetAutoSize(true): with auto-size plus auto-wrap
			// the block is measured against its own desired width and wraps into
			// a narrow column (GNSubtitleWidget.cpp:78-84 measured this).
			ObjectiveSlot->SetAnchors(FAnchors(0.5f, 0.0f, 0.5f, 0.0f));
			ObjectiveSlot->SetAlignment(FVector2D(0.5f, 0.0f));
			ObjectiveSlot->SetAutoSize(false);
			ObjectiveSlot->SetPosition(FVector2D(0.0f, ObjectiveTopOffset));
			ObjectiveSlot->SetSize(FVector2D(900.0f, 80.0f));
			ObjectiveSlot->SetZOrder(20);
		}
	}

	// Default UUserWidget visibility (SelfHitTestInvisible) is already correct:
	// a HUD must never eat a click meant for the game.
}

void UGNHudWidget::NativeConstruct()
{
	Super::NativeConstruct();

	// The clock is up for the whole night (UI_SPEC.md §3.2). The objective line
	// is NOT: it has to be asked for, so the first painted frame is a bare clock
	// rather than a line nobody has earned yet.
	if (ClockTextBlock)
	{
		ClockTextBlock->SetRenderOpacity(ClockOpacity);
	}
	if (ObjectiveTextBlock)
	{
		ObjectiveTextBlock->SetRenderOpacity(0.0f);
	}
	UpdateClock();
}

void UGNHudWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);

	UpdateClock();
	UpdateObjective(InDeltaTime);
}

void UGNHudWidget::UpdateClock()
{
	const AGrandpaNightGameMode* GM = GetWorld()
		? GetWorld()->GetAuthGameMode<AGrandpaNightGameMode>()
		: nullptr;
	if (!GM || !ClockTextBlock)
	{
		return;
	}

	const FString Now = FormatNightClock(GM->GetCurrentGameHour());
	if (Now != CachedClockString)
	{
		CachedClockString = Now;
		ClockTextBlock->SetText(FText::FromString(Now));

		// One line per change, and only six of them a night: this is the
		// evidence that the HUD is on screen with the right hour, which no
		// screenshot of a paused menu can supply.
		UE_LOG(LogTemp, Log, TEXT("[GNHud] clock %s"), *Now);
	}

	// Colour and opacity are pushed every frame on purpose: both are cheap, and
	// caching them would mean tracking two more pieces of state for no gain.
	ClockTextBlock->SetColorAndOpacity(
		FSlateColor(NightClockColour(GM->GetNightProgress())));
	ClockTextBlock->SetRenderOpacity(ClockOpacity);
}

void UGNHudWidget::UpdateObjective(float DeltaSeconds)
{
	if (ObjectiveElapsed < 0.0f)
	{
		return; // never asked for, or already finished and cleared
	}

	ObjectiveElapsed += DeltaSeconds;
	ObjectiveOpacity = ObjectiveOpacityAt(ObjectiveElapsed);

	if (ObjectiveTextBlock)
	{
		ObjectiveTextBlock->SetRenderOpacity(ObjectiveOpacity);
	}

	// Past the end of its life the line is cleared, not left at opacity 0 with
	// its text still set: UI_SPEC.md §5.2 forbids a persistent tracker, and a
	// stale string that is merely invisible is one render-opacity bug away from
	// becoming one.
	if (ObjectiveElapsed >= ObjectiveLifetimeSeconds)
	{
		ObjectiveElapsed = -1.0f;
		ObjectiveOpacity = 0.0f;
		CurrentObjectiveText = FText::GetEmpty();
		if (ObjectiveTextBlock)
		{
			ObjectiveTextBlock->SetText(CurrentObjectiveText);
			ObjectiveTextBlock->SetRenderOpacity(0.0f);
		}
	}
}

void UGNHudWidget::ShowObjective()
{
	if (ObjectiveElapsed >= 0.0f)
	{
		return; // one is already running; do not restart its fade
	}

	bool bRussian = true;
	if (const UWorld* World = GetWorld())
	{
		if (const UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			bRussian = (Voice->GetLanguage() == EGNAudioLanguage::Russian);
		}
	}

	CurrentObjectiveText = ObjectiveTextForLanguage(bRussian);
	ObjectiveElapsed = 0.0f;
	ObjectiveOpacity = 0.0f;

	if (ObjectiveTextBlock)
	{
		ObjectiveTextBlock->SetText(CurrentObjectiveText);
		ObjectiveTextBlock->SetRenderOpacity(0.0f);
	}

	UE_LOG(LogTemp, Log, TEXT("[GNHud] objective shown ru=%d text='%s'"),
		bRussian ? 1 : 0, *CurrentObjectiveText.ToString());
}

void UGNHudWidget::SetClockOpacity(float InOpacity)
{
	ClockOpacity = FMath::Clamp(InOpacity, 0.0f, 1.0f);
	if (ClockTextBlock)
	{
		ClockTextBlock->SetRenderOpacity(ClockOpacity);
	}
}

FString UGNHudWidget::FormatNightClock(float GameHour)
{
	const float Clamped = FMath::Clamp(GameHour, 0.0f, 6.0f);
	int32 Hour = FMath::FloorToInt(Clamped);
	int32 Minute = FMath::FloorToInt((Clamped - static_cast<float>(Hour)) * 60.0f);

	// Float dust: 2.9999999 floors to hour 2, minute 59 - correct. But
	// 5.9999995 would give 5:59 and 6.0 exactly gives 6:00, so no carry is
	// needed and a rounding-up minute is what the clamp below forbids.
	if (Minute < 0)
	{
		Minute = 0;
	}
	if (Minute > 59)
	{
		Minute = 59;
	}

	return FString::Printf(TEXT("%02d:%02d"), Hour, Minute);
}

FLinearColor UGNHudWidget::NightClockColour(float NightProgress)
{
	return (NightProgress >= GNHudPrivate::FinalHourProgress)
		? GNHudPrivate::ClockColourFinalHour
		: GNHudPrivate::ClockColourNormal;
}

float UGNHudWidget::ObjectiveOpacityAt(float Seconds)
{
	// UI_SPEC.md §5.2: fade in 0.6 s, hold 2.8 s, fade out 0.6 s.
	if (Seconds < 0.0f || Seconds >= 4.0f)
	{
		return 0.0f;
	}
	if (Seconds < 0.6f)
	{
		return Seconds / 0.6f;
	}
	if (Seconds < 3.4f)
	{
		return 1.0f;
	}
	return (4.0f - Seconds) / 0.6f;
}

FText UGNHudWidget::ObjectiveTextForLanguage(bool bRussian)
{
	// No digits anywhere in this string: UI_SPEC.md §1.2 permits numerals only
	// in the night clock and the settings menu. Both lines say the same thing -
	// survive to dawn, and do not be found - because that IS the loop the code
	// runs: the win is the clock (GrandpaNightGameMode.cpp:950-961) and the loss
	// is proximity (GNThreat.cpp:2141-2151).
	if (bRussian)
	{
		return FText::FromString(TEXT("\u0414\u043E\u0436\u0434\u0438\u0441\u044C \u0440\u0430\u0441\u0441\u0432\u0435\u0442\u0430. \u041D\u0435 \u0434\u0430\u0439 \u0414\u0435\u0434\u0443 \u043D\u0430\u0439\u0442\u0438 \u0442\u0435\u0431\u044F."));
	}
	return FText::FromString(TEXT("Survive until dawn. Do not let Grandpa find you."));
}

bool UGNHudWidget::ShouldRevealObjective(float ElapsedSeconds, float DelaySeconds, bool bCutscenePlaying)
{
	// Two independent gates, and the second one is measured rather than assumed.
	//
	// A pure delay cannot put the line "past the intro cutscene" (UI_SPEC.md
	// 5.2) because the cutscene is not a fixed length: `CS_01_Gate` ran 9.0 s in
	// the packaged build, so an 8.0 s delay fired 61 frames early and the line
	// landed on the cutscene's last shot (`_staging/w84_hud.log:1936` revealed
	// at frame 649, `:1942` FINISHED at frame 710). The delay is therefore a
	// minimum and the cutscene is a veto - which also holds for a cutscene that
	// runs longer, where a second guessed constant would fail the same way.
	if (ElapsedSeconds < DelaySeconds)
	{
		return false;
	}
	return !bCutscenePlaying;
}

FText UGNHudWidget::GetClockText() const
{
	return FText::FromString(CachedClockString);
}
