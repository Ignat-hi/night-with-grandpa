// Night with Grandpa — subtitle widget (C++ half).
//
// The presentation side of UGNVoiceSubsystem. The subsystem owns the data and
// the clock; this class owns nothing but the pixels. Split that way on purpose:
// UGNVoiceSubsystem is a UTickableWorldSubsystem and must stay usable in a
// level with no HUD at all, which is the argument its own stub made — the stub
// just never got a real widget to point at.
//
// -----------------------------------------------------------------------------
// ⚠ LEGAL: THE TEXT THIS WIDGET DISPLAYS IS NOT SHIPPABLE AS IT STANDS
// -----------------------------------------------------------------------------
// All 44 XTTS-v2 lines (22 entries x RU+EN in Audio/Voice/subtitles.json) were
// produced by coqui/XTTS-v2, which is distributed under the Coqui Public Model
// License (CPML). CPML clause 4 restricts "a machine learning model AND ITS
// OUTPUTS" to non-commercial use. This is an OUTPUT-level restriction, so
// re-licensing the audio files, or the model's own voice, does not clear it —
// the lines must be RE-RECORDED by a voice actor before any commercial build.
// Building this widget is correct engineering and is not blocked by that. The
// content it displays is. See CLAIMS_LEDGER.md row 12 and AUDIO_SOURCES.md.
//
// -----------------------------------------------------------------------------
// ⚠ PACKAGED BUILDS ARE SILENT — THIS WIDGET WILL LOOK PERFECT AND BE DEAF
// -----------------------------------------------------------------------------
// UGNVoiceSubsystem streams its WAVs with FFileHelper::LoadFileToArray against
// FPaths::ProjectDir() / TEXT("Audio/Voice") (GNVoiceSubsystem.cpp:277-287). It
// does NOT reference them as a staged asset, so nothing puts them in the pak.
// In PIE and in a launched editor build the absolute project path resolves and
// audio plays. In a packaged build the path does not exist, PlayVoiceLine logs
// "[GNVoice] WAV missing", and the night is MUTED while the subtitles keep
// timing out perfectly from the manifest. A packaged-build audio pass will look
// like a subtitle-timing bug and is not one.
//
// Fix, owned by the Config lane and NOT by this file: stage the folder, e.g. in
// the packaging settings
//     +DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")
// which also covers subtitles.json, without which LoadVoiceManifest() fails
// outright and this widget has nothing to show.
//
// -----------------------------------------------------------------------------
// ⚠ HARD RULE: THIS WIDGET MUST NEVER SURFACE EGNProximity
// -----------------------------------------------------------------------------
// EGNProximity (GNGameTypes.h:29-35) is Far/Near/Close — a "how close is he"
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
 * ── Tick contract (verified in the installed UE 5.8 source) ──
 * UUserWidget::UpdateCanTick() (UserWidget.cpp:2348) computes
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
 * GetSubtitleFade() (GNVoiceSubsystem.cpp:349-362) fades against the duration
 * of ActiveLang — the language of the line actually playing, not of the current
 * setting. SetLanguage() restarts a mid-flight line from the top in the new
 * language (GNVoiceSubsystem.cpp:163-170), so the two timelines never overlap.
 * Measured off the real manifest (22 entries):
 *     RU  mean 3466 ms  min 1560  max 5930
 *     EN  mean 2827 ms  min 1050  max 4131
 *     |difference|  mean 798 ms  max 2857 ms   (grandpa_04: 5.930 s vs 3.073 s)
 * RU is the longer timeline across the board, so RU is what the layout has to
 * survive. CONSEQUENCE FOR THIS CLASS: never cache a duration, never keep a
 * local timer, never divide elapsed time by anything. Every timing number is
 * read from the subsystem in the language it is already expressed in. A single
 * shared timeline here would desync by up to 2.857 s.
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
