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
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "TextureResource.h"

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

	// --- WBP_FlashlightBattery (UI_SPEC.md §3.4:159-165) ---
	/** The spec names all three bytes: charged #C89A3C, spent #2A2620, and the
	 *  critical last cell #A32B1E. Decoded once, here, like the clock's pair. */
	static const FLinearColor BatteryCellCharged =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0x9A, 0x3C, 0xFF));
	static const FLinearColor BatteryCellSpent =
		FLinearColor::FromSRGBColor(FColor(0x2A, 0x26, 0x20, 0xFF));
	static const FLinearColor BatteryCellCritical =
		FLinearColor::FromSRGBColor(FColor(0xA3, 0x2B, 0x1E, 0xFF));

	/** UI_SPEC.md §3.4:159 - FIVE discrete cells. A bar graph would imply a
	 *  smooth measurement the fiction does not have. Named because the layout
	 *  loop and BatteryCellCount must agree about it. */
	static const int32 BatteryCellTotal = 5;

	// --- WBP_ListenVignette (UI_SPEC.md §4:187-190, state machine :221-230) ---
	/** The spec's four numbers, one place each. */
	static const float ListenMaxOpacity = 0.82f;
	static const float ListenEngageSeconds = 0.18f;
	static const float ListenReleaseSeconds = 0.30f;
	static const float ListenLetterboxMaxFraction = 0.12f;

	/** UI_SPEC.md §4:189 - the letterbox bars are "#000000 at 0.55". Constant:
	 *  the envelope drives their HEIGHT (the slide), not their opacity. */
	static const float ListenLetterboxOpacity = 0.55f;

	/** UI_SPEC.md §4:190 - 0.55 Hz, scale 0.86 -> 1.0, opacity 0.10 -> 0.0. */
	static const float ListenRingHz = 0.55f;
	static const float ListenRingMinScale = 0.86f;
	static const float ListenRingOpacityMax = 0.10f;

	/** §4 names no ring colour; this is the HUD's own dirty bone, borrowed so
	 *  the ring speaks the same palette as the clock. Taste call, `[DRAFT]`. */
	static const FLinearColor ListenRingColour = ClockColourNormal;

	// --- WBP_CrouchIndicator (UI_SPEC.md §5.1:239) ---
	/** #8A8578 at 70 % opacity - both values are the spec's. */
	static const FLinearColor CrouchColour =
		FLinearColor::FromSRGBColor(FColor(0x8A, 0x85, 0x78, 0xFF));
	static const float CrouchOpacity = 0.7f;

	/**
	 * A 256x256 alpha mask for the listen overlay, exactly as UI_SPEC.md §4:188
	 * asks ("Brush resource: a 256x256 radial-gradient texture"). White RGB plus
	 * a computed alpha, so the UImage tint decides the colour: black for the
	 * vignette, bone for the ring.
	 *
	 * bRing=false: edge darkening - clear through the middle, smoothstepping to
	 *              opaque at the rim (the «экран затемняется по краям» element).
	 * bRing=true : a thin soft-edged ring at 86 % of the half-width, so a
	 *              RenderScale of 0.86..1.0 has a visible ring to grow.
	 *
	 * The texture is filled through the mip's BulkData because that is the only
	 * write path a non-UFG texture has without a render command list;
	 * CreateTransient allocates the BGRA8 mip itself (Texture2D.h:342).
	 * Generating it at build time is a deliberate substitute for a UMG
	 * material, which is editor work and Content/ carries no such texture.
	 */
	static UTexture2D* CreateRadialAlphaTexture(const TCHAR* DebugName, bool bRing)
	{
		constexpr int32 Size = 256;
		UTexture2D* const Texture = UTexture2D::CreateTransient(
			Size, Size, PF_B8G8R8A8, FName(DebugName));
		if (!Texture || !Texture->GetPlatformData()
			|| Texture->GetPlatformData()->Mips.Num() == 0)
		{
			return nullptr;
		}

		FTexture2DMipMap& Mip = Texture->GetPlatformData()->Mips[0];
		uint8* const Pixels = static_cast<uint8*>(Mip.BulkData.Lock(LOCK_READ_WRITE));
		if (!Pixels)
		{
			Mip.BulkData.Unlock();
			return nullptr;
		}

		const float Centre = (Size - 1) * 0.5f;
		for (int32 Y = 0; Y < Size; ++Y)
		{
			for (int32 X = 0; X < Size; ++X)
			{
				const float DX = (X - Centre) / Centre;
				const float DY = (Y - Centre) / Centre;
				const float R = FMath::Sqrt(DX * DX + DY * DY);

				float Alpha = 0.0f;
				if (bRing)
				{
					// Squared shoulder: soft at both edges, no hard banding ring.
					const float Edge = 1.0f - FMath::Clamp(
						FMath::Abs(R - 0.86f) / 0.10f, 0.0f, 1.0f);
					Alpha = Edge * Edge;
				}
				else
				{
					// Clear through the centre so the game is never dimmed where
					// the player is looking; opaque only at the rim.
					const float T = FMath::Clamp((R - 0.35f) / (1.15f - 0.35f), 0.0f, 1.0f);
					Alpha = T * T * (3.0f - 2.0f * T);
				}

				const uint8 A = static_cast<uint8>(FMath::RoundToInt32(Alpha * 255.0f));
				uint8* const Pixel = Pixels + (Y * Size + X) * 4;
				Pixel[0] = 255; // B
				Pixel[1] = 255; // G
				Pixel[2] = 255; // R
				Pixel[3] = A;
			}
		}

		Mip.BulkData.Unlock();

		// The payload is alpha, not colour: no sRGB decode, and clamp so a
		// stretched brush cannot wrap the rim into the centre.
		Texture->SRGB = false;
		Texture->AddressX = TA_Clamp;
		Texture->AddressY = TA_Clamp;
		Texture->UpdateResource();
		return Texture;
	}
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
		// The pulse's scale half (UI_SPEC.md §3.3:145) grows about the bar's
		// own centre; without a pivot it would grow toward the bottom-right.
		StaminaBar->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
		StaminaBar->SetRenderScale(FVector2D(1.0f, 1.0f));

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

	// --- WBP_ListenVignette: under everything, Z 0..2 (UI_SPEC.md §4:187) ----
	// Full-screen, hit-test invisible, and Collapsed until the envelope rises.
	// Composition back to front: edge darkening, two letterbox bars, one ring.
	ListenVignetteTexture = GNHudPrivate::CreateRadialAlphaTexture(
		TEXT("GNHudListenVignette"), /*bRing=*/false);
	ListenVignetteImage = WidgetTree->ConstructWidget<UImage>(
		UImage::StaticClass(), TEXT("GNListenVignette"));
	if (ListenVignetteImage)
	{
		ListenVignetteImage->SetBrushFromTexture(ListenVignetteTexture, /*bMatchSize=*/false);
		ListenVignetteImage->SetDesiredSizeOverride(FVector2D(1920.0f, 1080.0f)); // §4:188; the old SetBrushSize body was exactly this call (Image.cpp:117-120)
		// §4:188 - tint #000000; the mask supplies the shape, the envelope the
		// strength. A null texture would draw the white no-resource brush, so a
		// failed generation is made fully transparent instead of white.
		ListenVignetteImage->SetColorAndOpacity(ListenVignetteTexture
			? FLinearColor::Black
			: FLinearColor(0.0f, 0.0f, 0.0f, 0.0f));
		ListenVignetteImage->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* const ImageSlot =
			Cast<UCanvasPanelSlot>(Root->AddChild(ListenVignetteImage)))
		{
			ImageSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
			ImageSlot->SetOffsets(FMargin(0.0f));
			ImageSlot->SetZOrder(0);
		}
	}

	// The letterbox bars start at zero height on their own edge and are grown
	// in ANCHOR space by ApplyListenLetterboxAnchors, so the slide is
	// resolution-independent without reading the viewport geometry.
	auto BuildLetterbox = [this, Root](const TCHAR* DebugName, float MinY, float MaxY) -> UBorder*
	{
		UBorder* const Bar = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), DebugName);
		if (!Bar)
		{
			return nullptr;
		}
		Bar->SetBrushColor(FLinearColor::Black);
		Bar->SetRenderOpacity(GNHudPrivate::ListenLetterboxOpacity);
		Bar->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* const BarSlot = Cast<UCanvasPanelSlot>(Root->AddChild(Bar)))
		{
			BarSlot->SetAnchors(FAnchors(0.0f, MinY, 1.0f, MaxY));
			BarSlot->SetOffsets(FMargin(0.0f));
			BarSlot->SetZOrder(1);
		}
		return Bar;
	};
	LetterboxTop = BuildLetterbox(TEXT("GNListenLetterboxTop"), 0.0f, 0.0f);
	LetterboxBottom = BuildLetterbox(TEXT("GNListenLetterboxBottom"), 1.0f, 1.0f);

	ListenRingTexture = GNHudPrivate::CreateRadialAlphaTexture(
		TEXT("GNHudListenRing"), /*bRing=*/true);
	ListenRingImage = WidgetTree->ConstructWidget<UImage>(
		UImage::StaticClass(), TEXT("GNListenRing"));
	if (ListenRingImage)
	{
		ListenRingImage->SetBrushFromTexture(ListenRingTexture, /*bMatchSize=*/false);
		ListenRingImage->SetColorAndOpacity(ListenRingTexture
			? GNHudPrivate::ListenRingColour
			: FLinearColor(0.0f, 0.0f, 0.0f, 0.0f));
		ListenRingImage->SetRenderTransformPivot(FVector2D(0.5f, 0.5f));
		ListenRingImage->SetRenderScale(FVector2D(GNHudPrivate::ListenRingMinScale));
		ListenRingImage->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* const RingSlot =
			Cast<UCanvasPanelSlot>(Root->AddChild(ListenRingImage)))
		{
			RingSlot->SetAnchors(FAnchors(0.5f, 0.5f, 0.5f, 0.5f));
			RingSlot->SetAlignment(FVector2D(0.5f, 0.5f));
			RingSlot->SetAutoSize(false);
			RingSlot->SetPosition(FVector2D(0.0f, 0.0f));
			// A 620 px square at 1080p: the ring is a centred eye, not a
			// screen-wide pulse (§4:192). Exact framing is a render-gate item.
			RingSlot->SetSize(FVector2D(620.0f, 620.0f));
			RingSlot->SetZOrder(2);
		}
	}

	// --- WBP_FlashlightBattery: bottom-left, Z 30 (UI_SPEC.md §3.4:159) -----
	// Hidden at 100 % with the light off; raised by UpdateBatteryGauge. The
	// panel is a plain canvas: it draws nothing itself, it positions the cells.
	BatteryPanel = WidgetTree->ConstructWidget<UCanvasPanel>(
		UCanvasPanel::StaticClass(), TEXT("GNBatteryPanel"));
	if (BatteryPanel)
	{
		BatteryPanel->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* const PanelSlot =
			Cast<UCanvasPanelSlot>(Root->AddChild(BatteryPanel)))
		{
			// Anchor bottom-left, alignment (0, 1): the panel's bottom-left
			// corner sits 48 px in from each edge, which is §3.4:159's
			// "offsets left 48, bottom 48" without assuming a viewport size.
			PanelSlot->SetAnchors(FAnchors(0.0f, 1.0f, 0.0f, 1.0f));
			PanelSlot->SetAlignment(FVector2D(0.0f, 1.0f));
			PanelSlot->SetAutoSize(false);
			PanelSlot->SetPosition(FVector2D(BatteryLeftOffset, -BatteryBottomOffset));
			PanelSlot->SetSize(FVector2D(BatteryPanelWidth, BatteryPanelHeight));
			PanelSlot->SetZOrder(30);
		}

		// Five discrete cells, 24x14 with 4 px gaps, inset 2 px so
		// 5*24 + 4*4 = 136 fits the spec's 140 px panel.
		for (int32 Index = 0; Index < GNHudPrivate::BatteryCellTotal; ++Index)
		{
			UBorder* const Cell = WidgetTree->ConstructWidget<UBorder>(
				UBorder::StaticClass(),
				*FString::Printf(TEXT("GNBatteryCell%d"), Index));
			if (!Cell)
			{
				continue;
			}
			Cell->SetBrushColor(GNHudPrivate::BatteryCellCharged);
			Cell->SetVisibility(ESlateVisibility::HitTestInvisible);

			if (UCanvasPanelSlot* const CellSlot =
				Cast<UCanvasPanelSlot>(BatteryPanel->AddChild(Cell)))
			{
				CellSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
				CellSlot->SetAutoSize(false);
				CellSlot->SetPosition(FVector2D(
					2.0f + Index * (BatteryCellWidth + BatteryCellGap), 0.0f));
				CellSlot->SetSize(FVector2D(BatteryCellWidth, BatteryCellHeight));
			}
			BatteryCells.Add(Cell);
		}

		// The 4 px flicker strip beneath the cells. Hidden until a band actually
		// strobes (Low / Critical); UpdateBatteryGauge drives it.
		BatteryFlickerStrip = WidgetTree->ConstructWidget<UBorder>(
			UBorder::StaticClass(), TEXT("GNBatteryFlicker"));
		if (BatteryFlickerStrip)
		{
			BatteryFlickerStrip->SetBrushColor(GNHudPrivate::BatteryCellCharged);
			BatteryFlickerStrip->SetVisibility(ESlateVisibility::Hidden);

			if (UCanvasPanelSlot* const StripSlot =
				Cast<UCanvasPanelSlot>(BatteryPanel->AddChild(BatteryFlickerStrip)))
			{
				StripSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
				StripSlot->SetAutoSize(false);
				StripSlot->SetPosition(FVector2D(2.0f, BatteryCellHeight + 2.0f));
				StripSlot->SetSize(FVector2D(
					GNHudPrivate::BatteryCellTotal * BatteryCellWidth
						+ (GNHudPrivate::BatteryCellTotal - 1) * BatteryCellGap,
					BatteryFlickerHeight));
			}
		}
	}

	// --- WBP_CrouchIndicator: bottom-centre, above the bar, Z 50 ------------
	// UI_SPEC.md §5.1: text only (no icon: Content/ has no art), 18 pt,
	// uppercase, letter-spacing +6, #8A8578 at 70 %. The spec's fixed bottom
	// offset of 152 px assumes its own 120 px bar; this widget stacks on the
	// bar's actual top edge, so the two cannot overlap at any resolution.
	CrouchTextBlock = WidgetTree->ConstructWidget<UTextBlock>(
		UTextBlock::StaticClass(), TEXT("GNCrouchIndicator"));
	if (CrouchTextBlock)
	{
		CrouchTextBlock->SetJustification(ETextJustify::Center);
		CrouchTextBlock->SetAutoWrapText(false);
		CrouchTextBlock->SetFontSize(CrouchFontSize);

		FSlateFontInfo CrouchFont = CrouchTextBlock->GetFont();
		CrouchFont.LetterSpacing = CrouchLetterSpacing;
		CrouchTextBlock->SetFont(CrouchFont);

		CrouchTextBlock->SetColorAndOpacity(FSlateColor(GNHudPrivate::CrouchColour));
		CrouchTextBlock->SetRenderOpacity(GNHudPrivate::CrouchOpacity);
		CrouchTextBlock->SetShadowOffset(FVector2D(1.0f, 1.0f));
		CrouchTextBlock->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
		CrouchTextBlock->SetText(CrouchTextForLanguage(/*bRussian=*/true));
		CrouchTextBlock->SetVisibility(ESlateVisibility::Collapsed);

		if (UCanvasPanelSlot* const CrouchSlot =
			Cast<UCanvasPanelSlot>(Root->AddChild(CrouchTextBlock)))
		{
			CrouchSlot->SetAnchors(FAnchors(
				0.5f, SubtitleBandTopFraction, 0.5f, SubtitleBandTopFraction));
			CrouchSlot->SetAlignment(FVector2D(0.5f, 1.0f));
			// Auto-size: §5.1's 40x20 box cannot hold the word at 18 pt with
			// +6 spacing - it would clip to a few letters. The line still
			// stays centred and above the bar, which is the spec's intent.
			CrouchSlot->SetAutoSize(true);
			CrouchSlot->SetPosition(FVector2D(0.0f,
				-(StaminaBarGapAboveSubtitles + StaminaBarHeight + CrouchGapAboveBar)));
			CrouchSlot->SetZOrder(50);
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
	UpdateBatteryGauge();
	UpdateListenVignette(InDeltaTime);
	UpdateCrouchIndicator();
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
	const bool bHoldingBreath = Character != nullptr && Character->IsHoldingBreath();

	StaminaBar->SetVisibility(ESlateVisibility::HitTestInvisible);
	StaminaBar->SetPercent(Normalized);
	StaminaBar->SetFillColorAndOpacity(StaminaBarColour(Normalized));
	StaminaBar->SetRenderOpacity(StaminaBarOpacity(Normalized, bHoldingBreath, Seconds));
	// UI_SPEC.md §3.3:145's scale half, on the same gate and waveform as the
	// opacity, so the pulse's two halves cannot beat out of phase.
	StaminaBar->SetRenderScale(FVector2D(StaminaBarScale(Normalized, bHoldingBreath, Seconds)));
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

float UGNHudWidget::StaminaBarScale(float Normalized, bool bHoldingBreath, float Seconds)
{
	// The scale half of the spec's pulse (UI_SPEC.md §3.3:145), behind the SAME
	// gate and on the SAME waveform as StaminaBarOpacity. Two separate phase
	// computations would drift apart by construction; sharing the gate means a
	// scale can never advertise "about to exhale" while the bar is steady.
	if (!bHoldingBreath || Normalized >= GNHudPrivate::StaminaLowEdge)
	{
		return 1.0f;
	}

	const float Phase01 = 0.5f + 0.5f * FMath::Sin(Seconds * 2.0f * PI * 2.0f);
	return FMath::Lerp(1.0f, 1.06f, Phase01);
}

// ---------------------------------------------------------------------------
// WBP_FlashlightBattery — five cells and a flicker strip (UI_SPEC.md §3.4)
// ---------------------------------------------------------------------------

void UGNHudWidget::UpdateBatteryGauge()
{
	if (!BatteryPanel)
	{
		return;
	}

	const AGNCharacter* const Character = Cast<AGNCharacter>(GetOwningPlayerPawn());
	if (!Character)
	{
		// No pawn, no battery: the gauge is a reading of AGNCharacter's own
		// state, so with nothing to read it must not invent one.
		BatteryPanel->SetVisibility(ESlateVisibility::Collapsed);
		return;
	}

	const bool bFlashlightOn = Character->IsFlashlightOn();
	const float Normalized = UGNUIStatics::GetBatteryNormalized(this);

	if (!ShouldShowBatteryGauge(bFlashlightOn, Normalized))
	{
		// 100 % and light off (§3.4:162): the gauge would say nothing the
		// player does not already know, and the HUD stays out of the way.
		BatteryPanel->SetVisibility(ESlateVisibility::Collapsed);
		return;
	}

	const EGNBatteryBand Band = Character->GetBatteryBand();
	const int32 Lit = BatteryCellCount(Normalized);
	const uint8 BandByte = static_cast<uint8>(Band);

	BatteryPanel->SetVisibility(ESlateVisibility::HitTestInvisible);

	// Repaint the cells only when the picture actually changes: five
	// SetBrushColor calls every frame would rebuild five brushes for nothing.
	if (BandByte != CachedBatteryBand || Lit != CachedBatteryCells)
	{
		CachedBatteryBand = BandByte;
		CachedBatteryCells = Lit;

		for (int32 Index = 0; Index < BatteryCells.Num(); ++Index)
		{
			if (UBorder* const Cell = BatteryCells[Index])
			{
				Cell->SetBrushColor(BatteryCellColour(Band, Index < Lit));
			}
		}

		// Evidence line for packaged runs: the gauge is on screen with this
		// band and this many cells. Fires on band/cell changes only.
		UE_LOG(LogTemp, Log, TEXT("[GNHud] battery band=%d lit=%d normalized=%.3f"),
			static_cast<int32>(BandByte), Lit, Normalized);
	}

	if (BatteryFlickerStrip)
	{
		const float Seconds = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
		const float Strobe = BatteryBandStrobe(Band, Seconds,
			BatteryLowFlickerHz, BatteryCriticalFlickerHz);

		BatteryFlickerStrip->SetBrushColor(BatteryCellColour(Band, /*bLit=*/true));
		BatteryFlickerStrip->SetRenderOpacity(Strobe);
		// Hidden, not Collapsed: the strip is absolutely positioned inside the
		// panel, so neither state reflows anything, and Hidden keeps a steady
		// Full/Empty battery from toggling visibility every single frame.
		BatteryFlickerStrip->SetVisibility(
			Strobe > 0.0f ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Hidden);
	}
}

bool UGNHudWidget::ShouldShowBatteryGauge(bool bFlashlightOn, float Normalized)
{
	// UI_SPEC.md §3.4:162 - hidden only at "100 % and light off". A recovering
	// cell under a switched-off beam is exactly the state the player needs to
	// see before re-arming, so anything short of full shows the gauge.
	if (bFlashlightOn)
	{
		return true;
	}
	return Normalized < 1.0f;
}

int32 UGNHudWidget::BatteryCellCount(float Normalized)
{
	// Ceil, not round: a gauge that reads "empty" while the cell still holds
	// charge lies at the one moment the player is watching it. 1.0 lights all
	// five; any fraction of the last cell lights it.
	return FMath::Clamp(
		FMath::CeilToInt(FMath::Clamp(Normalized, 0.0f, 1.0f) * GNHudPrivate::BatteryCellTotal),
		0, GNHudPrivate::BatteryCellTotal);
}

FLinearColor UGNHudWidget::BatteryCellColour(EGNBatteryBand Band, bool bLit)
{
	if (!bLit)
	{
		return GNHudPrivate::BatteryCellSpent;
	}

	// In Critical the whole gauge is one cell (under 5 % of five cells), so
	// "the last cell goes red" (GNCharacter.h:71) and "every lit cell is red"
	// are the same picture at the shipped thresholds.
	if (Band == EGNBatteryBand::Critical)
	{
		return GNHudPrivate::BatteryCellCritical;
	}
	if (Band == EGNBatteryBand::Empty)
	{
		return GNHudPrivate::BatteryCellSpent; // no charge: nothing to light
	}
	return GNHudPrivate::BatteryCellCharged;
}

float UGNHudWidget::BatteryBandStrobe(
	EGNBatteryBand Band, float Seconds, float LowHz, float CriticalHz)
{
	float Hz = 0.0f;
	if (Band == EGNBatteryBand::Low)
	{
		Hz = LowHz;
	}
	else if (Band == EGNBatteryBand::Critical)
	{
		Hz = CriticalHz;
	}

	if (Hz <= 0.0f)
	{
		// Full and Empty do not strobe (UI_SPEC.md §3.4:163-165): one is
		// healthy, the other is over - neither is the "failing bulb" signal.
		return 0.0f;
	}

	// Square wave, not a sine: a failing incandescent bulb switches, it does
	// not breathe. On for the first half of each period.
	const float Phase = FMath::Fmod(FMath::Max(Seconds, 0.0f) * Hz, 1.0f);
	return (Phase < 0.5f) ? 1.0f : 0.0f;
}

// ---------------------------------------------------------------------------
// WBP_ListenVignette — the envelope, the letterbox and the ring (UI_SPEC.md §4)
// ---------------------------------------------------------------------------

void UGNHudWidget::UpdateListenVignette(float DeltaSeconds)
{
	const AGNCharacter* const Character = Cast<AGNCharacter>(GetOwningPlayerPawn());
	const bool bListening = Character != nullptr && Character->IsListening();

	ListenVignetteOpacity = ListenVignetteStep(ListenVignetteOpacity, bListening, DeltaSeconds);

	const bool bVisible = ListenVignetteOpacity > 0.0001f;
	if (bVisible != bCachedListenVisible)
	{
		bCachedListenVisible = bVisible;

		// Collapsed, not opacity 0: an invisible full-screen image still costs
		// a paint pass, and the whole group must cost nothing in the base loop.
		const ESlateVisibility GroupVisibility = bVisible
			? ESlateVisibility::HitTestInvisible
			: ESlateVisibility::Collapsed;

		if (ListenVignetteImage) { ListenVignetteImage->SetVisibility(GroupVisibility); }
		if (LetterboxTop)        { LetterboxTop->SetVisibility(GroupVisibility); }
		if (LetterboxBottom)     { LetterboxBottom->SetVisibility(GroupVisibility); }
		if (ListenRingImage)     { ListenRingImage->SetVisibility(GroupVisibility); }

		UE_LOG(LogTemp, Log, TEXT("[GNHud] listen vignette visible=%d listening=%d"),
			bVisible ? 1 : 0, bListening ? 1 : 0);
	}

	if (!bVisible)
	{
		return; // the whole group is collapsed; nothing left to push
	}

	// 1 - edge darkening: the mask carries the shape, the envelope the strength.
	if (ListenVignetteImage)
	{
		ListenVignetteImage->SetRenderOpacity(ListenVignetteOpacity);
	}

	// 2 - letterbox: 12 % of height at full envelope, sliding in with it.
	const float Fraction = ListenLetterboxFraction(ListenVignetteOpacity);
	if (CachedLetterboxFraction < 0.0f
		|| !FMath::IsNearlyEqual(Fraction, CachedLetterboxFraction))
	{
		CachedLetterboxFraction = Fraction;
		ApplyListenLetterboxAnchors(Fraction);
	}

	// 3 - the pulse ring: one ring, one sine, and NO directional term anywhere.
	// §4:219 is the hard rule - the vignette says "your body changed", never
	// "he is there". If this ever grows a side-dependent value, the game has
	// become a radar and the audio has stopped being necessary.
	if (ListenRingImage)
	{
		const float Seconds = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
		const float Phase = ListenRingPhase01(Seconds);
		// The spec's 0.10 opacity is scaled by how far the envelope has risen,
		// so the ring cannot pop in at full strength on the engage's first frame.
		const float Engagement = FMath::Clamp(
			ListenVignetteOpacity / GNHudPrivate::ListenMaxOpacity, 0.0f, 1.0f);

		ListenRingImage->SetRenderOpacity(ListenRingOpacity(Phase) * Engagement);
		ListenRingImage->SetRenderScale(FVector2D(ListenRingScale(Phase)));
	}
}

void UGNHudWidget::ApplyListenLetterboxAnchors(float Fraction)
{
	const float Clamped = FMath::Clamp(Fraction, 0.0f, 0.5f);

	// Anchor-space, not pixel offsets: the bar grows from its own screen edge
	// by a fraction of viewport height, so it is correct at every resolution
	// without reading MyGeometry.
	if (LetterboxTop)
	{
		if (UCanvasPanelSlot* const BarSlot = Cast<UCanvasPanelSlot>(LetterboxTop->Slot))
		{
			BarSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, Clamped));
		}
	}
	if (LetterboxBottom)
	{
		if (UCanvasPanelSlot* const BarSlot = Cast<UCanvasPanelSlot>(LetterboxBottom->Slot))
		{
			BarSlot->SetAnchors(FAnchors(0.0f, 1.0f - Clamped, 1.0f, 1.0f));
		}
	}
}

float UGNHudWidget::ListenVignetteStep(float Current, bool bListening, float DeltaSeconds)
{
	Current = FMath::Clamp(Current, 0.0f, GNHudPrivate::ListenMaxOpacity);
	if (DeltaSeconds <= 0.0f)
	{
		return Current;
	}

	// Engage 0.18 s / release 0.30 s to cross the full 0.82 (UI_SPEC.md §4:226-228).
	// A reversal mid-flight only changes which rate applies, so an interrupted
	// engage fades from where it actually is instead of snapping to an endpoint.
	if (bListening)
	{
		return FMath::Min(
			Current + DeltaSeconds
				* (GNHudPrivate::ListenMaxOpacity / GNHudPrivate::ListenEngageSeconds),
			GNHudPrivate::ListenMaxOpacity);
	}
	return FMath::Max(
		Current - DeltaSeconds
			* (GNHudPrivate::ListenMaxOpacity / GNHudPrivate::ListenReleaseSeconds),
		0.0f);
}

float UGNHudWidget::ListenLetterboxFraction(float VignetteOpacity)
{
	return GNHudPrivate::ListenLetterboxMaxFraction
		* FMath::Clamp(VignetteOpacity / GNHudPrivate::ListenMaxOpacity, 0.0f, 1.0f);
}

float UGNHudWidget::ListenRingPhase01(float Seconds)
{
	// 0.55 Hz, not 0.5: at 0.55 it reads as a heartbeat rather than as a
	// metronome (UI_SPEC.md §4:190).
	return FMath::Frac(FMath::Max(Seconds, 0.0f) * GNHudPrivate::ListenRingHz);
}

float UGNHudWidget::ListenRingScale(float Phase01)
{
	return FMath::Lerp(
		GNHudPrivate::ListenRingMinScale, 1.0f, FMath::Clamp(Phase01, 0.0f, 1.0f));
}

float UGNHudWidget::ListenRingOpacity(float Phase01)
{
	return FMath::Lerp(
		GNHudPrivate::ListenRingOpacityMax, 0.0f, FMath::Clamp(Phase01, 0.0f, 1.0f));
}

// ---------------------------------------------------------------------------
// WBP_CrouchIndicator (UI_SPEC.md §5.1)
// ---------------------------------------------------------------------------

void UGNHudWidget::UpdateCrouchIndicator()
{
	if (!CrouchTextBlock)
	{
		return;
	}

	// ACharacter::IsCrouched() is engine state (UI_SPEC.md §5.1:238): no
	// project variable, no extra plumbing, and a Blueprint that calls
	// Crouch()/UnCrouch() moves this line for free.
	const ACharacter* const Character = Cast<ACharacter>(GetOwningPlayerPawn());
	const bool bCrouched = Character != nullptr && Character->IsCrouched();

	if (bCrouched != bCachedCrouchVisible)
	{
		bCachedCrouchVisible = bCrouched;
		CrouchTextBlock->SetVisibility(
			bCrouched ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
		UE_LOG(LogTemp, Log, TEXT("[GNHud] crouch visible=%d"), bCrouched ? 1 : 0);
	}

	// Keep the copy in the live language even while hidden, so raising it never
	// flashes the wrong locale for a frame. Cheap: no allocation unless the
	// language actually changed.
	bool bRussian = bCachedCrouchRussian;
	if (const UWorld* const World = GetWorld())
	{
		if (const UGNVoiceSubsystem* const Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			bRussian = (Voice->GetLanguage() == EGNAudioLanguage::Russian);
		}
	}
	if (bRussian != bCachedCrouchRussian)
	{
		bCachedCrouchRussian = bRussian;
		CrouchTextBlock->SetText(CrouchTextForLanguage(bRussian));
	}
}

bool UGNHudWidget::ShouldShowCrouchIndicator(bool bCrouched)
{
	// UI_SPEC.md §5.1:241 - visible while crouched, Collapsed otherwise. The
	// predicate exists so that rule is a headless assertion rather than a line
	// of code only a render could catch.
	return bCrouched;
}

FText UGNHudWidget::CrouchTextForLanguage(bool bRussian)
{
	// [DRAFT] copy: §5.1 fixes the layout, size, spacing and colour but names
	// no string, and no GDD- or LO-approved line exists. Uppercase in both
	// languages because the spec asks for uppercase.
	if (bRussian)
	{
		return FText::FromString(TEXT("ПРИСЕЛ"));
	}
	return FText::FromString(TEXT("CROUCH"));
}
