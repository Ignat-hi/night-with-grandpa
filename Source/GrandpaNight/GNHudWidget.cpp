// Night with Grandpa — night HUD implementation.
//
// Read GNHudWidget.h first: it carries the spec citations (UI_SPEC.md §3.2,
// §5.2, §1.2), the tick contract, and why the clock is polled rather than
// driven by OnGameHourPassed. This file is the mechanical half.

#include "GNHudWidget.h"

#include "Character/GNCharacter.h"
#include "GNUIStatics.h"
#include "GNVoiceSubsystem.h"
#include "GrandpaNightGameMode.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace GNHudPrivate
{
	// ⛔ THE SPEC COLOURS ARE sRGB BYTES, AND FLinearColor IS LINEAR LIGHT.
	// Slate encodes an element colour linear->sRGB on output (ElementBatcher
	// packs FLinearColor::ToFColor(true)), so a raw 200/255 float is displayed
	// as sRGB 0.898 (~229), not 200 — near-white. FromSRGBColor decodes once
	// and lands on the spec byte. This is the same conversion GNMenuStyle.cpp
	// documents at :37-41.

	/** UI_SPEC.md §3.2: #C8C2B4 dirty bone. Never pure white — pure white on a
	 *  night scene reads as a UI overlay, which is the one thing this must not
	 *  look like. */
	static const FLinearColor ClockColourNormal =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 0xFF));

	/** UI_SPEC.md §3.2: #D8C89A sodium amber, the last hour only. */
	static const FLinearColor ClockColourFinalHour =
		FLinearColor::FromSRGBColor(FColor(0xD8, 0xC8, 0x9A, 0xFF));

	/** UI_SPEC.md §5.2: #B0AA9C. */
	static const FLinearColor ObjectiveColour =
		FLinearColor::FromSRGBColor(FColor(0xB0, 0xAA, 0x9C, 0xFF));

	/** The last hour is 05:00-06:00, i.e. progress 5/6 onward. Stated as the
	 *  exact fraction rather than the spec's rounded 0.833, because 0.833 is
	 *  4.998 h: a rounded threshold would turn the clock amber two seconds
	 *  early, and UI_SPEC.md §3.2's parenthetical is "(hour 5)". */
	static const float FinalHourProgress = 5.0f / 6.0f;

	/** The stamina bar's three bands (GAMEPLAY_LOOP.md:590). Bone-white is the
	 *  clock's own dirty bone, amber is its final-hour sodium amber, and the
	 *  red is deliberately dirty: pure #FF0000 on a night scene reads as a
	 *  debug overlay, which is the class of thing UI_SPEC.md §1.4 bans. */
	static const FLinearColor StaminaColourHigh =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 0xFF));
	static const FLinearColor StaminaColourMid =
		FLinearColor::FromSRGBColor(FColor(0xD8, 0xC8, 0x9A, 0xFF));
	static const FLinearColor StaminaColourLow =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0x44, 0x2F, 0xFF));

	/** Band edges. 0.2 is where the pulse warning starts; 0.5 is the amber ->
	 *  bone-white edge. */
	static const float StaminaLowEdge = 0.2f;
	static const float StaminaHighEdge = 0.5f;
}

UGNHudWidget::UGNHudWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	// Deliberately empty: no TickFrequency, no meta=(DisableNativeTick). See the
	// tick contract in the header — setting a frequency DISABLES native ticking
	// for a WBP child (GNSubtitleWidget.h:64-75).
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
			// a narrow column (GNSubtitleWidget.cpp:78-82 measured this).
			ObjectiveSlot->SetAnchors(FAnchors(0.5f, 0.0f, 0.5f, 0.0f));
			ObjectiveSlot->SetAlignment(FVector2D(0.5f, 0.0f));
			ObjectiveSlot->SetAutoSize(false);
			ObjectiveSlot->SetPosition(FVector2D(0.0f, ObjectiveTopOffset));
			ObjectiveSlot->SetSize(FVector2D(900.0f, 80.0f));
			ObjectiveSlot->SetZOrder(20);
		}
	}

	// --- Stamina / breath: the ONE bar, 320 x 8 px, above the subtitles ---
	// No numerals and no label: UI_SPEC.md §1.2 permits digits only in the
	// clock, and GAMEPLAY_LOOP.md:590 asks for a shkala, not a readout. It is
	// collapsed at build time and only raised by UpdateStaminaBar while a chase
	// or a hide is active.
	//
	// PLACEMENT: UI_SPEC.md:138 asks for bottom offset 120 px, "clears the
	// subtitle's 90 px" - but that arithmetic assumes a BOTTOM-anchored
	// subtitle. The shipped subtitle is fraction-anchored (GNSubtitleWidget.h:146,
	// 0.86 x viewport height, 90 px tall), so at 1080p its band spans 61..151 px
	// from the bottom and BOTH the spec's 120 and the 64 this widget first
	// shipped sit inside it. No fixed pixel offset clears a band whose bottom
	// edge moves with the viewport, so the bar is anchored 6 px ABOVE that
	// band's top edge in the same fraction space - clearance by construction at
	// every resolution.
	StaminaBar = WidgetTree->ConstructWidget<UProgressBar>(
		UProgressBar::StaticClass(), TEXT("GNStaminaBar"));
	if (StaminaBar)
	{
		StaminaBar->SetPercent(1.0f);
		StaminaBar->SetFillColorAndOpacity(GNHudPrivate::StaminaColourHigh);
		StaminaBar->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* BarSlot = Cast<UCanvasPanelSlot>(Root->AddChild(StaminaBar)))
		{
			BarSlot->SetAnchors(FAnchors(0.5f, SubtitleBandTopFraction,
										0.5f, SubtitleBandTopFraction));
			BarSlot->SetAlignment(FVector2D(0.5f, 1.0f));
			BarSlot->SetAutoSize(false);
			BarSlot->SetPosition(FVector2D(0.0f, -StaminaBarGapAboveSubtitles));
			BarSlot->SetSize(FVector2D(StaminaBarWidth, StaminaBarHeight));
			BarSlot->SetZOrder(30);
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
	UpdateStaminaBar();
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
	ObjectiveOpacity = ObjectiveOpacityAt(ObjectiveElapsed, ObjectiveLifetimeSeconds);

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

float UGNHudWidget::ObjectiveOpacityAt(float Seconds, float LifetimeSeconds)
{
	// UI_SPEC.md §5.2: fade 0.6 s, hold 2.8 s, fade 0.6 s — proportions 15/70/15
	// of the lifetime. Scaling the curve by the property is what keeps the fade
	// and the clear at ObjectiveLifetimeSeconds one rule instead of two numbers
	// that agree only at the default of 4 s.
	if (LifetimeSeconds <= 0.0f || Seconds < 0.0f || Seconds >= LifetimeSeconds)
	{
		return 0.0f;
	}

	const float FadeInEnd = LifetimeSeconds * 0.15f;
	const float HoldEnd = LifetimeSeconds * 0.85f;
	const float FadeLength = LifetimeSeconds * 0.15f;

	if (Seconds < FadeInEnd)
	{
		return Seconds / FadeLength;
	}
	if (Seconds < HoldEnd)
	{
		return 1.0f;
	}
	return (LifetimeSeconds - Seconds) / FadeLength;
}

FText UGNHudWidget::ObjectiveTextForLanguage(bool bRussian)
{
	// No digits anywhere in this string: UI_SPEC.md §1.2 permits numerals only
	// in the night clock and the settings menu. Both lines say the same thing -
	// survive to dawn, and do not be found - because that IS the loop the code
	// runs: the win is the clock (GrandpaNightGameMode.cpp:1767) and the loss
	// is proximity (GNThreat.cpp:2302-2308).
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

// ---------------------------------------------------------------------------
// The stamina / breath bar
// ---------------------------------------------------------------------------

void UGNHudWidget::UpdateStaminaBar()
{
	if (!StaminaBar)
	{
		return;
	}

	const AGNCharacter* const Character = Cast<AGNCharacter>(GetOwningPlayerPawn());
	const bool bChaseActive = Character != nullptr && Character->IsChaseActive();
	const bool bHiding = Character != nullptr && Character->IsHiding();

	if (!ShouldShowStaminaBar(bChaseActive, bHiding))
	{
		StaminaBar->SetVisibility(ESlateVisibility::Collapsed);
		return;
	}

	const float Normalized = UGNUIStatics::GetStaminaNormalized(this);
	const float Seconds = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;

	// HitTestInvisible, not Visible: a HUD bar must never eat a click. The
	// value is the pawn's own zero-safe getter through GNUIStatics, so the bar
	// and the OnStaminaChanged push cannot disagree about what "full" means.
	StaminaBar->SetVisibility(ESlateVisibility::HitTestInvisible);
	StaminaBar->SetPercent(Normalized);
	StaminaBar->SetFillColorAndOpacity(StaminaBarColour(Normalized));
	StaminaBar->SetRenderOpacity(StaminaBarOpacity(Normalized,
		Character != nullptr && Character->IsHoldingBreath(), Seconds));
}

bool UGNHudWidget::ShouldShowStaminaBar(bool bChaseActive, bool bHiding)
{
	// Two verbs, one bar. Outside both the bar does not exist: GDD.md:166 keeps
	// sprint out of the base loop, and a visible sprint meter in a game with no
	// sprint would advertise a verb the player does not have.
	return bChaseActive || bHiding;
}

FLinearColor UGNHudWidget::StaminaBarColour(float Normalized)
{
	if (Normalized < GNHudPrivate::StaminaLowEdge)
	{
		return GNHudPrivate::StaminaColourLow;
	}
	if (Normalized <= GNHudPrivate::StaminaHighEdge)
	{
		return GNHudPrivate::StaminaColourMid;
	}
	return GNHudPrivate::StaminaColourHigh;
}

float UGNHudWidget::StaminaBarOpacity(float Normalized, bool bHoldingBreath, float Seconds)
{
	// The pulse is a warning, not decoration: it fires only when the bar is
	// BOTH low and being spent by a hold, i.e. the forced exhale is imminent.
	// 2 Hz from GAMEPLAY_LOOP.md:590. 0.45 is the trough - low enough to read
	// as a pulse on a dark scene, high enough that the bar never disappears.
	if (!bHoldingBreath || Normalized >= GNHudPrivate::StaminaLowEdge)
	{
		return 1.0f;
	}

	const float Phase01 = 0.5f + 0.5f * FMath::Sin(Seconds * 2.0f * PI * 2.0f);
	return FMath::Lerp(0.45f, 1.0f, Phase01);
}
