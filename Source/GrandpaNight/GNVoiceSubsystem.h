// Night with Grandpa — voice & subtitle system.
// Streams the 44 shipped voice WAVs (48 kHz mono 16-bit) from
// <project>/Audio/Voice/<file> through USoundWaveProcedural,
// shows synchronized subtitles, and switches RU/EN at runtime.
//
// The pack in Audio/Voice/ is **VoxCPM2** (Apache-2.0), with one exception:
// grandpa_01_ru is the procedurally-synthesised "тс-с-с" gesture, because no
// TTS renders a hush correctly. The superseded XTTS-v2 baseline (CPML) is
// archived at Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/.
// Audio/Archive/silero_backup/ (moved out of Audio/Voice/ on 2026-10-04, so
// packaging no longer stages it) is a THIRD, older pack — the render reference
// every TTS was cut against — and is not a backup of the shipped one.
// See Audio/Voice/PACK_PROVENANCE.md.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Sound/SoundWaveProcedural.h"
#include "Stats/Stats.h"
#include "GNSubtitleWidget.h"
#include "GNVoiceSubsystem.generated.h"

// UPROPERTY(Transient) UAudioComponent* below is a pointer member; a forward
// declaration is sufficient. Without it the header only compiled because a
// unity blob happened to include AudioComponent.h first (found by the
// non-unity clang-tidy compile database).
class UAudioComponent;

/** One line of dialogue with both language variants. */
USTRUCT(BlueprintType)
struct FGNVoiceLine
{
	GENERATED_BODY()

	// The trigger key ("ignat_01") is not stored: KeyToIndex already owns the
	// id -> row mapping and every consumer reaches a row through it. Keeping a
	// second copy on the row was a write-only field.

	/** RU + EN WAV file names, resolved inside <project>/Audio/Voice/. */
	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	FString FileRu;
	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	FString FileEn;

	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	FText TextRu;
	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	FText TextEn;

	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	float DurationRu = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	float DurationEn = 0.f;

	/**
	 * The manifest's `speaker` field, kept as VALIDATION-ONLY data: the loader
	 * requires the field to be present and readable for every row, and this is
	 * the parsed value. Nothing in Source/ reads it yet; it is not a second
	 * routing key.
	 */
	UPROPERTY(BlueprintReadOnly, Category = "Voice")
	FName Speaker;
};

/**
 * Voice line ids for gameplay triggers (kept in sync with subtitles.json).
 */
UENUM(BlueprintType)
enum class EGNVoiceLineId : uint8
{
	None = 0,
	Ignat01, Ignat02, Ignat03, Ignat04, Ignat05, Ignat06, Ignat07, Ignat08, Ignat09, Ignat10,
	Grandpa01, Grandpa02, Grandpa03, Grandpa04, Grandpa05, Grandpa06, Grandpa07, Grandpa08,
	Grandma01, Grandma02, Grandma03, Grandma04,
};
static_assert(TIsEnum<EGNVoiceLineId>::Value, "EGNVoiceLineId must be an enum");

/**
 * Phone-call narrative beats.
 *
 * The beat -> line TABLE is Narrative/GNPhoneCallMap.h; this enum lives here
 * because PlayPhoneCallBeat below is the voice lane's one entry point for a
 * beat. Declaring the vocabulary beside EGNVoiceLineId keeps a beat's id and
 * the line it plays in the same header a caller already includes.
 *
 * Count is the sentinel, as it is for EGNVoiceLineId and EGNBeatCue, so "no
 * beat" is representable and a caller cannot accidentally fire the first row.
 */
UENUM(BlueprintType)
enum class EGNPhoneBeat : uint8
{
	None = 0,
	IntroShift,			/**< grandma_01 — "I'm on my shift, back in the morning." */
	IntroNotByWindow,	/**< grandma_02 — "Don't sit by the window, please." */
	IntroGoodnight,		/**< grandma_04 — "Kisses. Sleep tight, dear." */
	FinaleCallback,		/**< ignat_09 — "Grandma, pick up... please pick up..." */
	Count
};
static_assert(TIsEnum<EGNPhoneBeat>::Value, "EGNPhoneBeat must be an enum");

/** Spoken-language selector persisted via GNVoice.ini. */
UENUM(BlueprintType)
enum class EGNAudioLanguage : uint8
{
	Russian		UMETA(DisplayName = "Русский"),
	English		UMETA(DisplayName = "English")
};

/** Number of playable EGNVoiceLineId values, i.e. every id except None.
 *  Derived from the enum itself so adding a line cannot leave a hardcoded
 *  count behind in a caller (the console trigger used to hardcode 22). */
GRANDPANIGHT_API int32 GNNumVoiceLineIds();

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGNLineFinished, EGNVoiceLineId, LineId);

/**
 * World subsystem that owns all voice playback and subtitles.
 */
UCLASS()
class UGNVoiceSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UGNVoiceSubsystem();

	// --- UTickableWorldSubsystem ---
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	// --- API ---
	/** Language is global for the game, persisted to Saved/GNVoice.ini (see SetLanguage). */
	UFUNCTION(BlueprintCallable, Category = "Voice")
	void SetLanguage(EGNAudioLanguage NewLang);

	UFUNCTION(BlueprintPure, Category = "Voice")
	EGNAudioLanguage GetLanguage() const { return Language; }

	/**
	 * Loads subtitles.json and registers every voice line.
	 *
	 * Loaded LAZILY: the first PlayVoiceLine call triggers it, and the
	 * GameMode does NOT call it. (An earlier version of this comment claimed it
	 * was called on world begin play, which was never true — grep of
	 * GrandpaNightGameMode.cpp shows no call.) Safe to call more than once: the
	 * second call is a no-op and returns true.
	 */
	UFUNCTION(BlueprintCallable, Category = "Voice")
	bool LoadVoiceManifest();

	/**
	 * Streams one WAV as procedural audio and runs its subtitle window.
	 *
	 * The file is read from <project>/Audio/Voice/ off disk and is never
	 * imported as a USoundWave — by design, so a re-record needs no reimport.
	 *
	 * Returns false, and plays nothing, when the id names no line, the manifest
	 * failed to load, there is no world, or the WAV is missing or malformed.
	 *
	 * Returns TRUE with no audio component when there is no player pawn: the
	 * line is still timed and still subtitled, which is the cutscene path and is
	 * why UGNSubtitleWidget keys off GetActiveSubtitle() rather than
	 * IsPlaying(). The [GNLog] voice play line reports which of the two
	 * happened via component=0/1; `playing=` and `buffered_bytes=` on the same
	 * line are what distinguish a live component from a starved one.
	 */
	UFUNCTION(BlueprintCallable, Category = "Voice")
	bool PlayVoiceLine(EGNVoiceLineId LineId);

	/**
	 * Plays one phone-call beat through the voice lane.
	 *
	 * The beat -> line mapping is Narrative/GNPhoneCallMap.h; this function is
	 * the wiring between that map and PlayVoiceLine, and it adds exactly one
	 * rule: a beat is REFUSED (false, logged) while another line is active.
	 * PlayVoiceLine itself replaces the active line — which is correct for a
	 * scripted replacement and wrong for a phone call, where cutting grandma
	 * off mid-word because the player sprinted is a defect, not a beat.
	 *
	 * The scheduled caller (Narrative/GNPhoneCallSubsystem) checks the lane
	 * first and retries on a later tick, so this refusal is the Blueprint/
	 * direct-call guard rather than the normal path.
	 */
	UFUNCTION(BlueprintCallable, Category = "Voice")
	bool PlayPhoneCallBeat(EGNPhoneBeat Beat);

	/**
	 * True only while an audio component EXISTS. Not a synonym for "a line is
	 * audible": the component can exist while starved (buffered_bytes=0), and a
	 * cutscene line plays and is subtitled with NO component at all, so this is
	 * false there. The [GNLog] voice play line reports component=0/1 plus
	 * playing= and buffered_bytes= — read those, not this, when the question is
	 * whether sound is actually coming out.
	 */
	UFUNCTION(BlueprintPure, Category = "Voice")
	bool IsPlaying() const { return ActiveAudio != nullptr; }

	/** Subtitle text for the active line in the current language. */
	UFUNCTION(BlueprintPure, Category = "Voice")
	FText GetActiveSubtitle() const;

	/**
	 * Which line is currently playing.
	 *
	 * Read from a stored id, never reconstructed from the array position: the
	 * manifest is a loose JSON file whose row order is not a contract, and
	 * `static_cast<EGNVoiceLineId>(Index + 1)` silently reports a DIFFERENT
	 * line than the one playing the moment the two orders diverge. That bug
	 * reached OnLineFinished and the mid-playback language restart.
	 */
	UFUNCTION(BlueprintPure, Category = "Voice")
	EGNVoiceLineId GetActiveLineId() const { return ActiveLineId; }

	/**
	 * WAV file a line id resolves to in a given language, absolute.
	 * Empty when the id is unknown or the manifest has not loaded. This is the
	 * single source of truth for "which file does this line play" — playback and
	 * the language switch both go through it, and the automation tests assert
	 * against it.
	 */
	UFUNCTION(BlueprintPure, Category = "Voice")
	FString ResolveVoiceFile(EGNVoiceLineId LineId, EGNAudioLanguage InLang) const;

	/** Ratio 0..1 of the active line's progress for fade-in/out. */
	UFUNCTION(BlueprintPure, Category = "Voice")
	float GetSubtitleFade() const;

	/** Fired when the current line finishes (natural end or stop). */
	UPROPERTY(BlueprintAssignable, Category = "Voice")
	FGNLineFinished OnLineFinished;

	/**
	 * Load a raw 16-bit mono PCM wav from disk into OutPcm.
	 *
	 * OutSampleRate is a REFERENCE and is always overwritten with the rate read
	 * from the file's own `fmt ` chunk. It used to be a by-value parameter, so
	 * the parsed rate was written into the parameter copy and discarded —
	 * invisible only because every shipped file happens to be 48 kHz. A 44.1 kHz
	 * re-render would have played at the wrong speed.
	 *
	 * OutError, when supplied, receives a specific reason on failure. The
	 * caller used to log "WAV missing" for every failure mode, so a stereo or
	 * 24-bit file was indistinguishable from an absent one.
	 */
	bool LoadPcmFromDisk(const FString& WavPath, int32& OutSampleRate, TArray<uint8>& OutPcm, FString* OutError = nullptr);

protected:
	/** Ticks playing lines: queue refill, subtitle timing, end detection. */
	void TickVoice(float DeltaTime);

	/** Stops and frees the active wave/component cleanly. */
	void StopActive();

	/** TickBookkeeping wrapper for subtitle widget binding. */
	void EnsureSubtitleWidget();

private:
	/** All 22 lines from subtitles.json. */
	TArray<FGNVoiceLine> Lines;

	/** Line currently playing (index into Lines). */
	int32 ActiveIndex = INDEX_NONE;

	/**
	 * Line currently playing, as the id the caller asked for.
	 *
	 * The reason this exists separately from ActiveIndex: the enum is a
	 * gameplay contract and the manifest row order is not, so the id must be
	 * carried, never recomputed. See GetActiveLineId().
	 */
	EGNVoiceLineId ActiveLineId = EGNVoiceLineId::None;

	/** Enum -> index mapping for fast lookup. */
	TMap<FName, int32> KeyToIndex;

	/** Current language. */
	EGNAudioLanguage Language = EGNAudioLanguage::Russian;

	/** Procedural wave bound to the audio component. */
	UPROPERTY(Transient)
	USoundWaveProcedural* ActiveWave = nullptr;

	/** Audio component playing the wave. */
	UPROPERTY(Transient)
	UAudioComponent* ActiveAudio = nullptr;

	/** Seconds left on the active line, counted down in TickVoice. */
	float LineTimer = 0.f;

	/**
	 * FPlatformTime::Seconds() at the previous TickVoice, and 0 when no line is
	 * active. TickVoice decrements LineTimer by WALL-CLOCK delta rather than by
	 * the frame delta: a voice component is bIsUISound and keeps playing through
	 * a pause while this world subsystem does not tick, so on unpause the line is
	 * already N seconds further along than the frame clock knows. Reading the
	 * wall clock makes the first post-pause tick absorb the whole pause and
	 * re-syncs the subtitle and OnLineFinished with the audio that never stopped.
	 */
	double LastTickRealtimeSeconds = 0.0;

	/**
	 * Full length of the active line in seconds, taken from the DECODED PCM
	 * (PcmSamples / (BytesPerSample * SampleRate)) rather than from the
	 * manifest's dur_ru/dur_en.
	 *
	 * This is the subtitle window, and it is exact by construction: the old
	 * code computed exactly this number for USoundWaveProcedural::Duration and
	 * then threw it away in favour of the manifest value. Measured against the
	 * 44 real files the two agree to within 0.5 ms, with the manifest sitting
	 * up to half a millisecond LONG on 22 of them — so the subtitle outlived
	 * its audio, always in the same direction, and a re-render in REAPER would
	 * have desynced the line from its own text.
	 */
	float ActiveDuration = 0.f;

	/** Language of the *playing* line (switching mid-line restarts it in the new language). */
	EGNAudioLanguage ActiveLang = EGNAudioLanguage::Russian;

	/** Live subtitle widget, or nullptr before the first successful
	 *  EnsureSubtitleWidget(). UPROPERTY so the GC keeps it alive: the viewport
	 *  subsystem holds only a Slate slot, which is not a GC root. */
	UPROPERTY(Transient)
	TObjectPtr<UGNSubtitleWidget> SubtitleWidget = nullptr;

	/** Loaded manifest flag. */
	bool bManifestLoaded = false;

	/**
	 * True once the widget-creation failure has been logged. EnsureSubtitleWidget
	 * runs every tick; a persistent failure (e.g. a broken widget class) would
	 * otherwise warn at frame rate for the whole session, and a flood is not
	 * evidence. The retry continues silently behind this latch.
	 */
	bool bWarnedWidgetCreateFailed = false;
};

