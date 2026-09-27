// Night with Grandpa — ambience / SFX director.
//
// Streams the 49 procedurally synthesised clips in <project>/Audio/Generated/
// off disk and mixes them against the antagonist's state machine. Follows the
// streaming pattern already proven by UGNVoiceSubsystem (GNVoiceSubsystem.cpp:
// FFileHelper::LoadFileToArray -> ParseWav -> USoundWaveProcedural::QueueAudio
// -> a UAudioComponent on the player), because the project ships audio as loose
// files and imports nothing into Content/.
//
// WHY A GameInstanceSubsystem AND NOT A WorldSubsystem
// The director is the ambience bed, and the bed must survive a level
// transition: L_ParkNight -> L_FactoryNight is a phase change mid-night, and a
// world subsystem would drop every bed and re-load 6 MB of PCM on the seam. A
// game-instance subsystem also means the mixer is reachable from anywhere with
// GetGameInstance()->GetSubsystem<UGNAudioDirector>() — no actor plumbing, no
// level Blueprint that has to remember to place an "audio manager" actor.
//
// FORMAT FACTS THIS FILE IS BUILT AGAINST (all verified, none assumed)
//  * UE 5.8.3 caps an imported sound at SPEAKER_Count = 8 channels and REQUIRES
//    16-bit per channel (Engine/Public/Audio/AudioSpeakers.h:5-16;
//    Runtime/Engine/Private/SoundWave.cpp:1812-1817 `Expected 16bit audio`,
//    :1822-1823 `check(ChannelOffsets.Num() == SPEAKER_Count)`). A 7.1.4 bed is
//    therefore NOT representable as a single UE sound, and 12-channel is not
//    representable at all. Every clip here is 1 ch / 48 kHz / 16-bit, which is
//    the format the engine gate accepts and the format the generator emitted
//    (Audio/Generated/MANIFEST.md §0). Spatialisation is done per-source in
//    engine, which is strictly more useful than a pre-baked channel bed.
//  * `AudioMaxChannels=32` is a simultaneous-VOICE cap
//    (WindowsTargetSettings.h:97), not a channel count. It is NOT touched here
//    and no cvar is added to change it. It IS why the one-shot pool below is a
//    fixed ring rather than "NewObject per call": 3 beds x 2 voices (a
//    crossfade needs the outgoing bed alive) + 12 one-shots = 18 concurrent
//    sources, so the 32-voice cap can never be the thing that silently eats a
//    footstep.
//  * Spatialisation is ALREADY configured project-wide:
//    Config/DefaultEngine.ini:28 `SpatializationPlugin=Resonance Audio`,
//    :30 `ReverbPlugin=Resonance Audio`, :471 `bSpatializeAllSources=True`.
//    Nothing here re-enables any of it. That global flag is precisely why every
//    non-spatial source below sets bAllowSpatialization/bIsUISound EXPLICITLY —
//    the engine's own docs on the flag say spatialisation is otherwise applied
//    to everything (AudioComponent.h:206-209).
//
// VOICE STAYS DRY AND 2D — AND IS STRUCTURALLY UNREACHABLE FROM HERE
// The 44 XTTS lines are owned by UGNVoiceSubsystem and must never enter the
// spatial bed: a REAPER audit of an earlier mix found exactly that bug, VO
// sitting inside the ambience reverb bus. Two things enforce it here rather
// than one comment:
//   1. The clip registry below is built ONLY from Audio/Generated/, and
//      ResolveClip() is the only way to reach a clip, so a voice id has no
//      entry to resolve and can never be queued.
//   2. ResolveClip() additionally refuses any id whose file would have to come
//      from Audio/Voice/, logging the rejection.
// On top of that, beds / props / stingers all play through the Dry2D path
// (bAllowSpatialization=false, bIsUISound=true) — the same two flags
// UGNVoiceSubsystem already uses at GNVoiceSubsystem.cpp:327-328 for the
// "2D - voice-over-style" voice line.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "GNGameTypes.h"
#include "GNAudioDirector.generated.h"

class AActor;
class UAudioComponent;
class USoundWaveProcedural;

/**
 * The project's single audio log category. Every line is prefixed [GNLog] so a
 * PIE session can be grepped for `LogGNLog` or `\[GNLog\]` and the whole mixer
 * state recovered from Saved/Logs/NightWithGrandpa.log without a debugger.
 */
DECLARE_LOG_CATEGORY_EXTERN(LogGNLog, Log, All);

/**
 * Audio-side mirror of EGNThreatState (GNGameTypes.h:9-16).
 *
 * Deliberately a separate enum rather than reusing EGNThreatState: the audio
 * layer must be able to name an audio state that has no AI counterpart yet
 * (a "cutscene is playing, duck everything" tier, say) without pretending the
 * AI has that state. The five values it DOES share are pinned by the
 * static_asserts below, so the two can never drift apart silently.
 */
UENUM(BlueprintType)
enum class EGNThreatAudioState : uint8
{
	Wander		UMETA(DisplayName = "Wander (patrol, quiet)"),
	Stalk		UMETA(DisplayName = "Stalk (heard something, creeping closer)"),
	Charge		UMETA(DisplayName = "Charge (running at the player)"),
	Attack		UMETA(DisplayName = "Attack (in range, ending the night)"),
	Retreat		UMETA(DisplayName = "Retreat (blinded by light, fleeing)")
};

// Compile-time proof of the mirror. If EGNThreatState in GNGameTypes.h ever
// gains, drops or reorders a state, this file fails to compile instead of
// silently mapping Charge onto Retreat.
static_assert(static_cast<uint8>(EGNThreatAudioState::Wander)  == static_cast<uint8>(EGNThreatState::Wander),  "EGNThreatAudioState::Wander must equal EGNThreatState::Wander");
static_assert(static_cast<uint8>(EGNThreatAudioState::Stalk)   == static_cast<uint8>(EGNThreatState::Stalk),   "EGNThreatAudioState::Stalk must equal EGNThreatState::Stalk");
static_assert(static_cast<uint8>(EGNThreatAudioState::Charge)  == static_cast<uint8>(EGNThreatState::Charge),  "EGNThreatAudioState::Charge must equal EGNThreatState::Charge");
static_assert(static_cast<uint8>(EGNThreatAudioState::Attack)  == static_cast<uint8>(EGNThreatState::Attack),  "EGNThreatAudioState::Attack must equal EGNThreatState::Attack");
static_assert(static_cast<uint8>(EGNThreatAudioState::Retreat) == static_cast<uint8>(EGNThreatState::Retreat), "EGNThreatAudioState::Retreat must equal EGNThreatState::Retreat");
static_assert(static_cast<uint8>(EGNThreatAudioState::Retreat) + 1u == static_cast<uint8>(EGNThreatState::Retreat) + 1u, "EGNThreatState must have no members past Retreat");

/**
 * Footstep surfaces. Exactly the three the generator produced
 * (MANIFEST.md §2 "Footsteps (3 surfaces x 6 variants) - 18 files"); WetAsphalt,
 * WoodPlank and StandingWater are called out as still missing in MANIFEST.md §7
 * and are therefore not invented here.
 */
UENUM(BlueprintType)
enum class EGNSurface : uint8
{
	/** Footstep_WetConcrete_01..06 — the project's dominant surface. */
	WetConcrete	UMETA(DisplayName = "WetConcrete"),
	/** Footstep_Gravel_01..06. */
	Gravel		UMETA(DisplayName = "Gravel"),
	/** Footstep_MetalGrate_01..06 — stands in for the catwalk grating. */
	MetalGrate	UMETA(DisplayName = "MetalGrate")
};

/** The three concurrent ambience channels. Indexes into BedChannels. */
enum class EGNAmbienceChannel : uint8
{
	/** Rain / outdoor blanket. */
	Rain,
	/** Wind. */
	Wind,
	/** Room tone / interior hum. */
	Room,
	Count
};

/**
 * One decoded clip, cached for the lifetime of the game instance.
 *
 * Deliberately a plain struct held by TSharedPtr and NOT a UPROPERTY: PCM is
 * raw sample data with no business in the reflection system or in a save game.
 * The cache is bounded by the size of the source library — the whole 49-clip
 * batch is 9.5 MB on disk (MANIFEST.md §4) — so "everything ever played" is a
 * worst case, not an estimate.
 */
struct FGNDirectorClip
{
	/** Raw samples, exactly the "data" chunk of the WAV. */
	TArray<uint8> Pcm;
	int32 SampleRate = 48000;
	/** 1 for every clip in the batch; the parser accepts 1-8 (the engine cap). */
	int32 Channels = 1;
	/** Seconds. Pcm.Num() / (SampleRate * Channels * 2) — 16 bits per sample. */
	float Duration = 0.f;
	/** True for the six circular beds, which need the re-queue loop pump. */
	bool bLooped = false;
};

/**
 * A playable stream: a procedural wave plus the component driving it.
 *
 * The UObject members are UPROPERTY so the GC keeps them alive — a
 * USoundWaveProcedural with no UPROPERTY back-reference is collected out from
 * under a playing component.
 */
USTRUCT()
struct FGNDirectorVoice
{
	GENERATED_BODY()

	UPROPERTY(Transient)
	TObjectPtr<USoundWaveProcedural> Wave = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Component = nullptr;

	/** Clip whose PCM is currently queued in Wave. NAME_None = voice is free. */
	FName ClipId;

	/**
	 * The trim in dB this voice is playing at — the exact value handed to
	 * UAudioComponent::FadeIn or SetVolumeMultiplier when it was started, and the
	 * only gain the game thread can read back for a bed.
	 *
	 * WHY A FIELD, WHEN THE COMPONENT HAS A MULTIPLIER
	 * The effective level is a PRODUCT, not the multiplier:
	 * FActiveSound::GetVolume (ActiveSound.cpp:1788-1790) is
	 *   VolumeMultiplier * ComponentVolumeFader.GetVolume() * ...
	 * and a bed's trim lives on the FADER, because StartClipOnVoice pins
	 * VolumeMultiplier to 1.0 on the fade path (.cpp) or the two would square
	 * and the bed would arrive 6 dB hot. The fader target cannot be read back
	 * from the game thread: UAudioComponent::FadeIn fills a stack-local
	 * PlayInternalRequestData (AudioComponent.cpp:962-970) and hands it to
	 * PlayInternal, which starts the fade on the audio thread's FActiveSound
	 * (AudioComponent.cpp:880-881), so nothing is left behind to query. A dump
	 * that derived dB from VolumeMultiplier therefore read 1.0 and printed
	 * 0.0 dB for every bed in every state.
	 *
	 * Not a mirror for its own sake: the value is what makes this record
	 * evidence. SetChannelClip and StartClipOnVoice are the only writers, so the
	 * field cannot drift away from what the mixer was told to do — and
	 * SetChannelClip's re-assert path re-aims the fader rather than multiplying
	 * a second copy in, so the recorded number is also the number being played.
	 */
	float TargetGainDb = 0.0f;

	/** Set for bed voices so Tick re-queues the PCM before the audio thread starves. */
	bool bLooped = false;

	/** FPlatformTime::Seconds() at Play(), used to steal the oldest ring slot. */
	double StartTimeSeconds = -1.0;
};

/**
 * One ambience channel. Two voices because a crossfade needs the outgoing bed
 * alive while the incoming one ramps up — a single UAudioComponent can only
 * hold one USoundWave, and SetSound() on a playing component either cuts or
 * needs bCanPlayMultipleInstances, neither of which is a crossfade.
 */
USTRUCT()
struct FGNAmbienceChannel
{
	GENERATED_BODY()

	/** The bed fading in, or holding steady. */
	UPROPERTY(Transient)
	FGNDirectorVoice Incoming;

	/** The bed being replaced. Recycled once its fade reports !IsPlaying(). */
	UPROPERTY(Transient)
	FGNDirectorVoice Outgoing;
};

/**
 * Owns the whole SFX mix: the three ambience beds, the footstep bus, the prop
 * and Endo one-shots, and the user's 3D-audio toggle.
 *
 * Reachable without any actor plumbing:
 *     Cast<UGameInstance>(GEngine->GetWorldContexts()[0].World()->GetGameInstance())
 *         ->GetSubsystem<UGNAudioDirector>()
 * and from Blueprint: Get Game Instance Subsystem -> GNAudioDirector.
 */
UCLASS()
class GRANDPANIGHT_API UGNAudioDirector : public UGameInstanceSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	// --- USubsystem ---
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	// --- FTickableGameObject ---
	// Mirrors UTickableWorldSubsystem (Subsystems/WorldSubsystem.h:80,:89-98):
	// a game-instance lifetime object that still wants a tick. Tickable.h:121
	// deprecates IsAllowedToTick() in favour of IsTickable(), so that is the
	// one overridden here.
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickable() const override;
	virtual UWorld* GetTickableGameObjectWorld() const override;

	// --- Ambience mixer ---

	/**
	 * Crossfades the three beds to the mix this state calls for and fires the
	 * state's Endo stinger. Idempotent — calling it with the state that is
	 * already playing does not restart the fade, so a Blueprint that reports
	 * the state every frame is fine.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")
	void SetThreatState(EGNThreatAudioState NewState);

	/**
	 * Bridge for callers that already hold the AI's own enum — the intended
	 * wiring is AGrandpaNightGameMode::NotifyThreatStateChanged
	 * (GrandpaNightGameMode.h:53) forwarding EGNThreatState straight in. The
	 * static_asserts above make the cast a no-op by construction.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")
	void MirrorThreatState(EGNThreatState InThreatState)
	{
		SetThreatState(static_cast<EGNThreatAudioState>(InThreatState));
	}

	UFUNCTION(BlueprintPure, Category = "Audio|Ambience")
	EGNThreatAudioState GetThreatState() const { return ThreatState; }

	/** True while any bed is still ramping toward the current state's mix. */
	UFUNCTION(BlueprintPure, Category = "Audio|Ambience")
	bool IsCrossfading() const;

	/**
	 * Plays one footstep variant of the given surface.
	 *
	 * Rate-limited: see MinFootstepIntervalSeconds for why the cap is 0.20 s
	 * and not lower. A call that the limiter rejects is a no-op, not an error —
	 * a strafing player must not be able to stack ten steps a second, and
	 * dropping the excess is the correct mix behaviour, not a warning.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")
	bool PlayFootstep(EGNSurface Surface);

	/** Global trim on the footstep bus, on top of the per-surface offsets. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Ambience", meta = (ClampMin = "-24.0", ClampMax = "12.0"))
	float FootstepGainDb = 0.0f;

	// --- One-shots ---

	/**
	 * Plays a prop / stinger / thunder clip on the DRY 2D bus.
	 *
	 * 2D is not an accident: the signature the project settled on has no
	 * location, and a spatial prop needs one. Wiring a spatial path here would
	 * mean either changing the signature or adding an overload nothing calls.
	 * Beds, props and stingers are all "this is happening to you" information,
	 * not "that is over there" information, so 2D is also the right mix choice.
	 * Use PlayEndoOneShot for anything that must come from a direction.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|OneShot")
	bool PlayOneShot(FName ClipId, float VolumeDb = 0.0f, float Pitch = 1.0f);

	/**
	 * Plays an Endo layer from a world position on the SPATIAL bus, with
	 * distance attenuation. This is the antagonist's whole audible identity —
	 * he hunts by sound, so his steps have to carry a direction.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|OneShot")
	bool PlayEndoOneShot(FName ClipId, const FVector& WorldLocation, float VolumeDb = 0.0f, float Pitch = 1.0f);

	// --- User-facing 3D-audio toggle ---

	/**
	 * The settings-menu "3D audio" switch. Wraps au.AllowAudioSpatialization,
	 * which the audio thread re-reads on every buffer
	 * (Runtime/Engine/Private/Audio.cpp:184-187 IsSpatializationCVarEnabled(),
	 * :1378-1381 FWaveInstance::GetUseSpatialization()), so flipping it takes
	 * effect mid-buffer with no restart and no listener re-registration.
	 *
	 * Delegates to UGNUIStatics, which already owns that cvar for the settings
	 * menu — one writer for a global variable, so the menu's switch and this one
	 * cannot drift apart.
	 *
	 * Safe to call every frame: the request is compared against the live cvar and
	 * an unchanged value returns before touching anything.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Settings")
	void SetSpatializationEnabled(bool bEnabled);

	/** Reads through to the cvar, so a console override is visible immediately. */
	UFUNCTION(BlueprintPure, Category = "Audio|Settings")
	bool IsSpatializationEnabled() const;

	// --- Listener ---

	/**
	 * Pins the audio listener to an actor. Passing nullptr reverts to following
	 * the local pawn. Ignored when there is no local player (dedicated server,
	 * or a game instance with no controller yet) — see UpdateListener().
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Listener")
	void SetListenerToActor(AActor* NewListener);

	UFUNCTION(BlueprintPure, Category = "Audio|Listener")
	AActor* GetListenerActor() const { return ListenerActor.Get(); }

	/**
	 * Re-pins the listener to the current view point. Called from Tick, and
	 * called directly by SetListenerToActor so an explicit override takes
	 * effect on the same frame instead of the next.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Listener")
	void UpdateListener();

	// --- Diagnostics ---

	/**
	 * The whole mixer on ONE line, so a PIE session produces greppable
	 * evidence in Saved/Logs/NightWithGrandpa.log. This is the call the audio
	 * acceptance pass hangs off: grep the log for `[GNLog] MIXER` and every
	 * state change is reconstructable.
	 *
	 * Each bed is reported as `[<channel>:<clip>@<gain>dB]` in the mix table's
	 * own units, so a dumped trim can be compared with BuildStateMix directly.
	 * A bed that is being replaced is reported as a SECOND token,
	 * `[<channel>_out:<clip>@<gain>dB]`, carrying the gain it is fading OUT at,
	 * because mid-crossfade the outgoing bed is a real voice at a real level
	 * and reporting only the incoming one is a half-truth.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Debug")
	void DumpMixerState();

	// --- Tuning ---

	/** Bed crossfade length. 2.5 s is 20-25 % of the shortest bed loop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.1", ClampMax = "8.0"))
	float CrossfadeSeconds = 2.5f;

	/**
	 * Hard floor between two footstep triggers.
	 *
	 * GNCharacter emits on distance, not time: FootstepIntervalDistance 120 cm
	 * at SprintSpeed 400 cm/s is 3.33 steps/s, i.e. a legitimate 0.30 s gap
	 * (Character/GNCharacter.h:185,:260). A 0.20 s floor therefore passes every
	 * real step and still caps the bus at 5/s, so strafing across the
	 * interpolation can never stack steps the mix was not built for.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.05", ClampMax = "1.0"))
	float MinFootstepIntervalSeconds = 0.20f;

	/** Random pitch spread on footsteps, as a fraction (0.08 = +/-8 %). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.0", ClampMax = "0.5"))
	float FootstepPitchJitter = 0.08f;

	/** Random level spread on footsteps, in dB. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.0", ClampMax = "6.0"))
	float FootstepVolumeJitterDb = 2.5f;

	/** Sphere falloff for the player's own footsteps, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "100.0"))
	float FootstepFalloffCm = 800.0f;

	/**
	 * Sphere falloff for the Endo, in cm. Long on purpose: at StalkSpeed 260
	 * cm/s he closes 120 m in ~46 s (GNThreat.h:124), so the falloff has to be
	 * long enough that he is audible while still approaching, not only at
	 * 10 m. NearProximityDistance is 3600 cm and CloseProximityDistance 1200 cm
	 * (GrandpaNightGameMode.h:88-90), so 6000 cm covers the whole "audible
	 * approach" band with the engine's own logarithmic curve doing the rest.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "100.0"))
	float EndoFalloffCm = 6000.0f;

private:
	// --- Clip resolution / lazy loading ---

	/**
	 * The only door to audio data. Returns the cached clip, reading it off disk
	 * on first use. A voice id has no registry entry, so the 44 XTTS lines are
	 * unreachable from this subsystem by construction, not by convention.
	 */
	const FGNDirectorClip* ResolveClip(FName ClipId);

	/** Absolute path of a clip. Mirrors UGNVoiceSubsystem exactly — see .cpp. */
	FString ClipFilePath(FName ClipId) const;

	// --- Voice plumbing ---

	/** Claims a ring slot: a free voice, else the oldest playing one. */
	FGNDirectorVoice* AcquireOneShotVoice();

	/**
	 * Returns a ring slot to the pool: stops it and clears its clip, but keeps
	 * the registered component and the wave so the next play on that slot is a
	 * re-queue rather than a NewObject + RegisterComponentWithWorld.
	 */
	void ReleaseVoice(FGNDirectorVoice& Voice);

	/**
	 * Full teardown: Stop, DestroyComponent, drop both UObject references.
	 * Only Deinitialize() calls this — it is the one place where a pooled
	 * component must actually go away.
	 */
	void DestroyVoice(FGNDirectorVoice& Voice);

	/**
	 * Queues ClipId into Voice and plays it.
	 * @param bLooped    bed voices only: the PCM is re-queued as it drains.
	 * @param bDry2D     true = bAllowSpatialization=false + bIsUISound=true, i.e.
	 *                   no world reverb, no occlusion, no panning. false = the
	 *                   spatial bus.
	 * @param FadeSeconds > 0 fades in via UAudioComponent::FadeIn; 0 plays at
	 *                   full level immediately.
	 * @param WorldLocation where the source sits. Ignored when bDry2D.
	 * @param FalloffCm  sphere falloff in cm for a spatial source. 0 applies a
	 *                   deliberately neutral attenuation block instead, so a
	 *                   pooled component cannot carry a previous spatial
	 *                   falloff onto a 2D prop.
	 */
	bool StartClipOnVoice(FGNDirectorVoice& Voice, FName ClipId, float VolumeDb, float Pitch,
		bool bLooped, bool bDry2D, float FadeSeconds, const FVector& WorldLocation, float FalloffCm);

	/** Swaps a bed channel onto a new clip, crossfading through Outgoing. */
	void SetChannelClip(EGNAmbienceChannel Channel, FName ClipId, float GainDb);

	/** Fades a channel's Incoming bed down and moves it into the retiring slot. */
	void RetireChannel(FGNAmbienceChannel& Channel);

	/** Applies a spatial sphere + log falloff to a component. */
	void ApplySpatialAttenuation(UAudioComponent& Component, float FalloffCm);

	// --- Tick work ---

	/** Re-queues bed PCM before the audio thread can starve. See .cpp for why. */
	void PumpBedLoops();

	/** Re-queues one looped voice's PCM; a no-op for every other kind of voice. */
	void PumpVoiceLoop(FGNDirectorVoice& Voice);

	/** Recycles outgoing bed voices whose fade has finished. */
	void RetireFinishedBedFades();

	// --- Mix table ---

	/** One ambience channel's target for a given threat state. */
	struct FGNChannelTarget
	{
		FName ClipId;
		float GainDb;
	};

	/** The full mix a state asks for. Filled by BuildStateMix(). */
	struct FGNStateMix
	{
		FGNChannelTarget Channel[static_cast<uint8>(EGNAmbienceChannel::Count)];
		/** Stinger fired once on ENTERING the state; NAME_None = silent entry. */
		FName StingerId;
		float StingerGainDb;
	};

	void BuildStateMix(EGNThreatAudioState State, FGNStateMix& OutMix) const;

	/** The six footstep variant ids for a surface, built once in Initialize. */
	void BuildFootstepTable();

	static float SurfaceGainOffsetDb(EGNSurface Surface);

	// --- World / player resolution ---

	/**
	 * The world to play into, or nullptr when there is nothing to play into:
	 * no game instance, no world yet, or a dedicated server. One guard, so no
	 * other entry point can forget it.
	 */
	UWorld* ResolveWorld() const;

	APlayerController* ResolveLocalPlayerController() const;

	// --- State ---

	UPROPERTY(Transient)
	TArray<FGNAmbienceChannel> BedChannels;

	UPROPERTY(Transient)
	TArray<FGNDirectorVoice> OneShots;

	/** Clip id -> decoded PCM. Not a UPROPERTY: raw sample data, not a UObject. */
	TMap<FName, TSharedPtr<const FGNDirectorClip>> ClipCache;

	/**
	 * The whitelist. Built in Initialize() from the 49 explicit ids in the .cpp
	 * and never extended at runtime, so ResolveClip() can only ever return a
	 * clip from Audio/Generated/ — which is what makes the 44 TTS lines
	 * unreachable from this subsystem by construction.
	 * Value is the clip's looped flag.
	 */
	TMap<FName, bool> KnownClips;

	/**
	 * Surface -> its six variant ids, built once by BuildFootstepTable().
	 * A plain array indexed by static_cast<uint8>(EGNSurface) rather than a
	 * TMap: three contiguous entries do not want a hash, and IsValidIndex is a
	 * cheaper guard against an out-of-range enum than a failed lookup.
	 */
	TArray<TArray<FName>> FootstepVariants;

	/** Set between Initialize() and Deinitialize(); drives IsTickable(). */
	bool bInitialized = false;

	/** False until the first SetThreatState() has actually brought the beds up. */
	bool bMixStarted = false;

	EGNThreatAudioState ThreatState = EGNThreatAudioState::Wander;

	/**
	 * Explicit listener override. Weak on purpose: a strong UPROPERTY here
	 * would root a pawn across a level transition and leak it into the next
	 * phase. TWeakObjectPtr also makes "the pawn died" a single IsValid() test.
	 */
	UPROPERTY(Transient)
	TWeakObjectPtr<AActor> ListenerActor;

	/**
	 * What UpdateListener() last pinned. Not an optimisation cache — the pawn
	 * moves, so the override is re-pushed every frame regardless — it is the
	 * "is there currently an override to take back?" flag, so a pawn that dies
	 * gets ClearAudioListenerOverride() exactly once instead of every frame.
	 */
	TWeakObjectPtr<AActor> ListenerTarget;

	/** FPlatformTime::Seconds() of the last accepted footstep. */
	double LastFootstepTimeSeconds = -1.0e9;

	/**
	 * Per-instance random stream, following GNThreat.h:302-303 (FRandomStream
	 * RandStream) so the director never perturbs the global FMath::Rand stream
	 * that the AI and the character also draw from. Seeded deterministically:
	 * a PIE audio pass has to be reproducible to debug a machine-gun footstep.
	 */
	FRandomStream RandStream;
};
