// Night with Grandpa — subtitle widget (C++ half).
//
// The presentation side of UGNVoiceSubsystem. The subsystem owns the data and
// the clock; this class owns nothing but the pixels. Split that way on purpose:
// UGNVoiceSubsystem is a UTickableWorldSubsystem and must stay usable in a
// level with no HUD at all, which is the argument its own stub made — the stub
// just never got a real widget to point at.
//
// -----------------------------------------------------------------------------
// LEGAL: VoxCPM2 / Apache-2.0 — the old XTTS-v2/CPML block was REFUTED
// -----------------------------------------------------------------------------
// All 44 voice lines (22 entries x RU+EN in Audio/Voice/subtitles.json) are
// VoxCPM2 output under Apache-2.0. There is no Coqui model and no CPML anywhere
// on the playback path (AUDIO_SOURCES.md:17-23; GNVoiceSubsystem.h:6-12, which
// keeps the XTTS baseline archived as non-shipping provenance). The earlier
// block here claimed CPML output restrictions and demanded a re-recording pass;
// both claims are withdrawn — see docs/topic/known-false-claims.md.
//
// -----------------------------------------------------------------------------
// PACKAGING: the WAVs ARE staged — the old "packaged builds are silent" block
// was REFUTED
// -----------------------------------------------------------------------------
// UGNVoiceSubsystem streams its WAVs with FFileHelper::LoadFileToArray
// (GNVoiceSubsystem.cpp:504) against FPaths::ProjectDir() / TEXT("Audio/Voice")
// (the paths are built at :366-367 and :541-542; re-read 2026-12-09).
// Config\DefaultGame.ini:116 stages that folder with the MANDATORY leading `..`:
//     +DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")
// The `..` is explained at DefaultGame.ini:65-86: `Audio/Voice` is resolved
// relative to Content\, i.e. <Project>\Content\Audio\Voice, which does not
// exist, and UAT logs only a warning and continues — a silent no-op that reads
// like a fix. Do not "correct" the path by dropping the `..`; that is exactly
// the form those lines warn about.
//
// -----------------------------------------------------------------------------
// ⚠ HARD RULE: THIS WIDGET MUST NEVER SURFACE EGNProximity
// -----------------------------------------------------------------------------
// EGNProximity (GNGameTypes.h:37-42) is Far/Near/Close — a "how close is he"
// readout. Rendering it converts a LISTENING problem into a READING problem,
// and the listening problem is the game (GDD §2.1: he hunts by sound; there is
// no health bar). GAMEPLAY_LOOP.md §9.2 reached this independently from
// LEVELS_TOWER_HOMEDAWN_SPEC.md §380. There is deliberately no include of
// GNGameTypes.h here and no proximity member on this class. If a future
// revision wants a threat indicator, it must be a directional AUDIO cue, never
// a distance readout.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GNSubtitleWidget.generated.h"

class UGNVoiceSubsystem;
class UTextBlock;

/**
 * Renders the active voice line as a subtitle.
 *
 * Data source is UGNVoiceSubsystem, and it is a PULL, not a push:
 * GetActiveSubtitle() and GetSubtitleFade() are pure getters with no change
 * delegate behind them. The only push the subsystem offers is OnLineFinished,
 * which fires once the line is already over — useless for showing it. So this
 * widget polls in NativeTick, which is why the tick contract below matters.
 *
 * ── Tick contract (verified in the engine source on this machine, UE 5.9) ──
 * UUserWidget::UpdateCanTick() (UserWidget.cpp:2379) computes, at :2392,
 *     bCanTick |= !WidgetBPClass || WidgetBPClass->ClassRequiresNativeTick();
 * and UWidgetBlueprint::UpdateTickabilityStatsAndInputRegistration
 * (WidgetBlueprint.cpp:1563) sets that flag from
 *     bClassRequiresNativeTick = !NativeParent->HasMetaData("DisableNativeTick");
 * Therefore NativeTick below IS called for a WBP_Subtitle child, provided:
 *   1. this class does NOT carry meta=(DisableNativeTick)  — it does not, and
 *      adding it would silently stop every subtitle in the game;
 *   2. the WBP's Tick Frequency stays on Auto. Any other value skips the whole
 *      branch above and leaves bCanTick = false, i.e. setting a frequency
 *      DISABLES ticking. Leave it alone.
 *
 * ── RU and EN run on separate timelines, and this class does not merge them ──
 * The manifest self-times: each row carries dur_ru and dur_en, and
 * GetSubtitleFade() (GNVoiceSubsystem.cpp:707-721) fades against the duration
 * of ActiveLang — the language of the line actually playing, not of the current
 * setting. SetLanguage() restarts a mid-flight line from the top in the new
 * language (GNVoiceSubsystem.cpp:302-338), so the two timelines never overlap.
 * Measured off the shipped manifest (22 entries, re-derived 2026-12-06):
 *     RU  mean 2236 ms  min 870   max 3882
 *     EN  mean 2479 ms  min 1258  max 3706
 *     |difference|  mean 486 ms  max 1667 ms   (grandma_03: 2.039 s vs 3.706 s)
 * EN is longer on 16 of 22 rows and RU on 6, so neither language is "the one
 * the layout has to survive": it must survive the per-row maximum, and each row
 * is timed in the language actually playing. CONSEQUENCE FOR THIS CLASS: never
 * cache a duration, never keep a local timer, never divide elapsed time by
 * anything. Every timing number is read from the subsystem in the language it is
 * already expressed in (GetSubtitleFade(), GNVoiceSubsystem.cpp:707-721). A
 * single shared timeline here would desync by up to 1.667 s.
 */
// NOT UCLASS(Abstract). CreateInstanceInternal rejects CLASS_Abstract in every
// non-shipping build ("Abstract, Deprecated or Replaced classes are not allowed
// to be used to construct a user widget"), which is compiled out only under
// UE_BUILD_SHIPPING / UE_BUILD_TEST. With Abstract set, CreateWidget returned
// nullptr in PIE and the whole game had zero visible subtitles. The class needs
// no Widget Blueprint to subclass — it builds its own tree in BuildWidgetTree().
UCLASS(Blueprintable)
class GRANDPANIGHT_API UGNSubtitleWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UGNSubtitleWidget(const FObjectInitializer& ObjectInitializer);

	// --- UUserWidget ---
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	/** The one hook that runs BEFORE RebuildWidget reads WidgetTree->RootWidget,
	 *  so it is the only place a C++-built widget tree can be installed.
	 *  Verified: RebuildWidget calls Initialize() when !bInitialized, then
	 *  evaluates `WidgetTree->RootWidget ? ...->TakeWidget() : SNew(SSpacer)` —
	 *  an empty tree yields an invisible spacer, not a crash. */
	virtual bool Initialize() override;

	/** Text currently on screen. Empty when nothing is playing. Read by
	 *  WBP_Subtitle's Blueprint to drive its optional backing plate.
	 *  Returned BY VALUE: UFUNCTION return types are copied into reflection and
	 *  a const reference return is not a reflectable signature. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Subtitle")
	FText GetDisplayedText() const { return DisplayedText; }

	/** 0..1 opacity, straight from UGNVoiceSubsystem::GetSubtitleFade()
	 *  (0.25 s fade in, 0.5 s fade out). */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Subtitle")
	float GetDisplayOpacity() const { return DisplayOpacity; }

	/** True while a line is on screen. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Subtitle")
	bool IsSubtitleVisible() const { return !DisplayedText.IsEmpty(); }

	/** The font size actually pushed to the TextBlock, after the player's scale.
	 *
	 *  Exposed because it is the ONLY way to tell "the setting is stored" from
	 *  "the setting is drawn": the multiplier lives in UGNGameUserSettings and
	 *  the pixels live here, and a test that reads the settings object alone
	 *  would stay green while the widget ignored it. Equals SubtitleFontSize at
	 *  the Normal step. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Subtitle")
	float GetAppliedFontSize() const { return AppliedFontSize; }

	/** The line box's height in px, after the player's scale. The box scales with
	 *  the text on purpose: a 1.45x line inside a fixed 90 px band would clip its
	 *  second row, and a subtitle that loses the end of a sentence is worse than
	 *  a small one. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Subtitle")
	float GetAppliedBandHeight() const { return AppliedBandHeight; }

	/** Applies UGNGameUserSettings::GetSubtitleScaleMultiplier() to the font and
	 *  the line box. Idempotent and cheap: it reads one enum through a cast and
	 *  returns unless the multiplier changed, so calling it every tick costs a
	 *  compare and makes a settings change land on the next frame rather than at
	 *  the next widget construction - the player changes it in a menu that does
	 *  not rebuild the HUD.
	 *
	 *  Applied at BUILD time too, not only on tick: the first frame a subtitle
	 *  appears must already be at the chosen size, or a 1.45x player sees one
	 *  line at 28 px and then a jump.
	 *
	 *  Public because it is the only way to verify the draw-time half without a
	 *  renderer: a test can set the setting and ask the real widget to re-read it,
	 *  which is the exact call NativeTick makes. Calling it twice is a no-op. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Subtitle")
	void ApplySubtitleScale();

protected:
	/** Builds the UCanvasPanel + UTextBlock tree in C++ and assigns SubtitleText.
	 *  Idempotent, and a no-op if a Widget Blueprint already supplied a root —
	 *  so authoring a WBP later cannot double-parent the text. */
	void BuildWidgetTree();

	/** Bottom-centre anchor in normalised canvas coordinates. 0.86 leaves the
	 *  lower sixth clear so the line never sits on the battery/flashlight HUD. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Subtitle")
	FVector2D SubtitleScreenPosition = FVector2D(0.5, 0.86);

	UPROPERTY(EditAnywhere, Category = "Grandpa|Subtitle")
	int32 SubtitleFontSize = 28;

	/** Last multiplier applied. -1 forces the first call through, so a widget
	 *  built before the settings object exists still gets a paint once one does
	 *  (and one built after it exists does not wait for a change). */
	float AppliedScale = -1.0f;

	/** What was pushed to the TextBlock, in px. Reported by GetAppliedFontSize. */
	float AppliedFontSize = 0.0f;

	/** What was pushed to the line box, in px. Reported by GetAppliedBandHeight. */
	float AppliedBandHeight = 0.0f;

	/** The line box. Assigned by BuildWidgetTree() — deliberately NOT
	 *  meta=(BindWidget): that tag is consumed only by the Widget Blueprint
	 *  compiler, has no runtime consumer, and would demand a WBP that this
	 *  project does not have. */
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> SubtitleText;

	/** Cached copy of the line, so SetText is only called when the string
	 *  actually changes. This is also what makes a live language switch land on
	 *  the same frame: EN and RU rows differ, so the compare misses. */
	UPROPERTY(Transient)
	FText DisplayedText;

	/** Last opacity pushed to SetRenderOpacity. */
	UPROPERTY(Transient)
	float DisplayOpacity = 0.0f;

	/** The world subsystem, or nullptr when there is no world (editor
	 *  thumbnail, teardown). Every failure path tolerates nullptr. */
	UGNVoiceSubsystem* GetVoiceSubsystem() const;

	/** Clears text and drops opacity to zero. Called on every frame where no
	 *  line is active, and from NativeDestruct. */
	void ClearSubtitle();
};
