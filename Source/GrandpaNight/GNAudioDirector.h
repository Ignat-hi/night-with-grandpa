// Night with Grandpa — ambience / SFX director.
//
// Streams the procedurally synthesised clips off disk — 52 SFX from
// <project>/Audio/Generated/ plus 12 music cues from <project>/Audio/Music/,
// 64 in all across the two EGNClipLane values — and mixes them against the
// antagonist's state machine. Follows the streaming pattern already proven by
// UGNVoiceSubsystem (GNVoiceSubsystem.cpp: FFileHelper::LoadFileToArray ->
// ParseWav -> USoundWaveProcedural::QueueAudio -> a UAudioComponent on the
// player), because the loose files are the runtime source of truth for this
// subsystem.
//
// CORRECTED 2026-09-29. This line used to read "the 49 procedurally
// synthesised clips in Audio/Generated/" and to end "and imports nothing into
// Content/". BOTH halves were wrong, and the second was wrong in the direction
// that matters:
//
//   * "the 49 ... in Audio/Generated/" predates the music lane. The registry is
//     two lanes wide now — see EGNClipLane and the CORRECTED block further down
//     this header, which already retracts the single-lane claim. 61 clips, not 49.
//
//   * "imports nothing into Content/" IS NOW FALSE AND MEASURED SO. Content/Audio
//     holds 85 .uasset (directory count, 2026-12-09): 52 in SFX/ (the 49 SFX
//     plus the 3 carousel cues) and 12 in Music/ — those 61 audio assets are
//     exactly the figure the director's own registry reports at runtime
//     (`registry=61 clips`) — plus 9 UReverbEffect in Reverb/, 4
//     USoundAttenuation in Attenuation/ and 8 MetaSound (the four `MS_GN_*`
//     families and the four per-stinger assets authored 2026-12-09). The
//     earlier "74 .uasset" figure predates the carousel and the MetaSounds.
//
// The two facts are NOT in tension, and the distinction is the whole point: the
// imported assets are there for the EDITOR to reference (the reverb zones, the
// attenuation curves), while THIS subsystem decodes loose PCM at runtime and never
// touches a UAsset. The original sentence collapsed those into one claim and was
// therefore wrong whichever way it was read. Stated here because a header that
// misstates what is on disk is how a later reader decides a folder is safe to
// delete.
//
// ⛔ "the MetaSound families" WAS ITSELF THE FICTION, and this paragraph used to
// cut it rather than correct it, because it invented a consumer that did not
// exist. Measured 2026-10-04 against the four `MS_GN_*` assets in
// Content/Audio/MetaSound/: ZERO contract parameters bound, 1 of 6 footstep
// waves bound, ZERO C++ references and ZERO level references.
// ✅ CORRECTED AND THEN WIRED — 2026-12-09 (w19). Two things changed and both
// are recorded here rather than in a receipt only:
//   * "the 11 contract parameters" was wrong in four documents. The plan
//     (Research/audio_execution_plan.md:63-68) defines 8 SLOTS / 7 DISTINCT
//     NAMES — `InThreatState` appears on both the footstep and whisper rows.
//   * The C++ consumer now EXISTS: PlayMetaSoundFamily, the two call sites
//     (PlaySurfaceStep's footstep tail, PlayOneShot's stinger routes) and the
//     pair of pre-Play parameter writers are below. Activation is gated on the
//     loaded graph declaring the family's contract (see EGNMetaSoundFamily), so
//     a one-wave passthrough still falls back to the loose-WAV path — the graph
//     authoring remains EDITOR work and the seam starts using it without a C++
//     change the moment it lands.
//
// ⛔ CONSEQUENCE FOR THE MIX, and it is the same defect class as the retracted
// bIsUISound note in GNAudioDirector.cpp: reverb reaches a mix through the
// LISTENER's interior settings, resolved by position in
// FAudioDevice::UpdateAudioVolumeEffects (AudioDevice.cpp:4923-4939), not through
// anything a source sets for itself. So the 9 UReverbEffect assets and the 13
// placed AudioVolumes are a question about where the player's listener goes —
// UNVERIFIED, and not answerable from this header.
//
// (A sibling lane has separately flagged that one CS_FINALE_Escape_Dawn cue is
// named misleadingly. That is a name in GNAudioPlayMap's beat table, not in this
// header, so nothing here changes for it.)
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
//
// ⛔ RE-VERIFIED 2026-12-06 AGAINST THE ENGINE THIS PROJECT ACTUALLY BUILDS
// WITH: UE 5.9 Preview 2 (`NightWithGrandpa.uproject` EngineAssociation "5.9",
// tree at E:\fortnite\UE_5.9). This block said "UE 5.8.3" and carried 5.8 line
// numbers. The FACTS below did not change; every pointer did, so every pointer
// was re-read rather than shifted by arithmetic.
//  * UE 5.9 caps an imported sound at SPEAKER_Count = 8 channels and REQUIRES
//    16-bit per channel (Engine/Public/Audio/AudioSpeakers.h:5-15;
//    Runtime/Engine/Private/SoundWave.cpp:2057 `Expected 16bit audio`,
//    :2066 `check(ChannelOffsets.Num() == SPEAKER_Count)`). A 7.1.4 bed is
//    therefore NOT representable as a single UE sound, and 12-channel is not
//    representable at all.
//    ADDED 2026-09-28: the 49 generated clips are 1 ch / 48 kHz / 16-bit, and
//    the 12 MUSIC cues are 2 ch / 48 kHz / 24-bit (measured off the fmt chunk,
//    not taken from a doc). 2 ch is inside the 1..8 window, but 24-bit is NOT
//    past the engine's 16-bit gate, so the music lane is downconverted to 16-bit
//    on load and the source depth is logged. That is a real, irreversible
//    change to the masters on their way in, which is why it is reported per
//    file rather than left as a silent step. Spatialisation is done per-source
//    in engine, which is strictly more useful than a pre-baked channel bed.
//  * `AudioMaxChannels=32` at Config/DefaultEngine.ini:22 is a simultaneous-VOICE
//    cap (WindowsTargetSettings.h:97), not a channel count. It is NOT touched
//    here and no cvar is added to change it.
//    ⚠ IT IS NOT, BY ITSELF, THE CAP YOU GET. That line is one half of a
//    minimum: WindowsTargetSettings.h:97 says "The max channels used will be
//    the minimum of this value and the global audio quality settings", and the
//    [/script/Engine.AudioSettings] QualityLevels MaxChannels at :649 is that
//    global quality setting. So the effective cap is min(32, :649) and the
//    value at :649 decides it. This comment used to assert the cap "can never be
//    the thing that silently eats a footstep" on the strength of the 32 alone,
//    while the quality level still read 8 and the effective cap was therefore
//    8 - so that claim was false for as long as it was written, and nothing
//    anywhere warned. (An older revision of this comment cited that value at
//    ":620"; that pointer never held it, and the 10-05 truth pass recorded the
//    error. The setting lives inside the QualityLevels entry, which is what to
//    grep for.)
//    ⚠ WHEN A VOICE IS CULLED, NOTHING IS REPORTED. AudioDevice.cpp:4322-4323
//    (GetSortedActiveWaveInstances) computes
//    FirstActiveIndex = WaveInstances.Num() - GetMaxChannels() and the device
//    starts there, i.e. the oldest voices are dropped. No log line, no ensure.
//    "We stay under the cap" is therefore the ONLY thing standing between the
//    mix and a silently missing footstep, which is why the budget below is kept
//    explicit rather than left to arithmetic.
//    It IS why the one-shot pool is a fixed ring rather than "NewObject per
//    call": 3 beds x 2 voices (a crossfade needs the outgoing bed alive) +
//    1 music bus x 2 + 12 one-shots + 1 carousel voice = 21 concurrent
//    sources. 21 < 32, and :649 now reads 32 so the headroom is real rather
//    than nominal. (The 18-source figure in the tests predates the music bus;
//    20 predates the carousel voice; 21 is the current number.)
//  ⚠ THE OTHER 8 IN THIS FILE IS NOT THIS ONE. FGNDownmixMatrix::MaxChannels
//    (GNSpatialDownmix.h:153) is 8 and is correct: it is the 7.1 OUTPUT width,
//    matching EAudioSpeakers::SPEAKER_Count. Speaker width and voice count are
//    unrelated quantities that happen to share a number, and conflating them is
//    what put MaxChannels=8 into the quality level in the first place.
//  * Spatialisation is ALREADY configured project-wide:
//    Config/DefaultEngine.ini:24 `SpatializationPlugin=Resonance Audio`,
//    :26 `ReverbPlugin=Resonance Audio`.
//    ⛔ THIS BULLET USED TO END ":471 `bSpatializeAllSources=True`" AND THAT
//    WAS FALSE. Measured 2026-12-06 on the current 938-line config: the string
//    occurs exactly ONCE, at :598, inside a comment listing properties that are
//    not UAudioSettings properties at all — and no engine header declares it
//    (recursive scan of Engine/Source). The setting is ABSENT, so the engine
//    default applies; nothing here re-enables anything. The dry sources below
//    still set `bAllowSpatialization = !bDry2D` on EVERY play, for the reason
//    that survives: an attenuation override left on a pooled component would
//    otherwise outlive the dry play that followed it. That is a per-play
//    property write, not a reaction to a global flag — AudioComponent.h:207
//    describes the property as overriding the attenuation asset's enablement,
//    which is exactly the residual-override case. `bIsUISound` is a separate
//    flag and does NOT mean "no spatialisation, no reverb": it is the pause/UI
//    flag, and the full retraction with its seven engine consumers lives at
//    GNAudioDirector.cpp's comment above `Component.bIsUISound = bDry2D`.
//
// VOICE STAYS DRY AND 2D — AND IS STRUCTURALLY UNREACHABLE FROM HERE
// The 44 VoxCPM2 voice lines are owned by UGNVoiceSubsystem and must never enter the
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
//
// CORRECTED 2026-09-28. This header used to claim two things about the registry
// that were not both true, and adding the music lane made the difference
// impossible to ignore:
//   1. "built ONLY from Audio/Generated/" — was true, no longer is. It is now
//      two lanes wide (EGNClipLane: Generated and Music). The guarantee that
//      matters is narrower and survives: Audio/Voice/ IS NOT A LANE, so a voice
//      id has no registry row and cannot be resolved. See EGNClipLane.
//   2. "ResolveClip() additionally refuses any id whose file would have to come
//      from Audio/Voice/" — WAS FALSE, and is now removed rather than kept as
//      a claim. There was never a second check; there was only the absence of a
//      row, which is a stronger guarantee anyway, because a check that reads a
//      path can be defeated by a path while a missing row cannot. A comment
//      describing a code path that does not exist is worse than no comment:
//      it tells the next reader the property is defended twice when it is
//      defended once.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "GNGameTypes.h"
#include "GNLog.h"
// For SurfaceTypeToFootstepSurface's parameter type. EPhysicalSurface is an
// UNSCOPED enum declared in Chaos/ChaosEngineInterface.h:20 and
// PhysicalMaterial.h pulls it in at its own :5, so including the file is both
// shorter and safer than a forward declaration - and it is named rather than
// left transitive because that function is part of this class's interface, not
// an implementation detail. (ChaosEngineInterface.h warns against including
// Chaos headers directly; PhysicalMaterial.h already does exactly that, so
// there is no incremental cost here.)
#include "PhysicalMaterials/PhysicalMaterial.h"
// TFunctionRef, for the MetaSound start seam's per-call parameter writer (w21).
// The parameter block differs per family, so the writer is a call-site lambda
// rather than a struct on the signature — the design's StartMetaSoundOnVoice
// shape (design_metasound.md §3.0).
#include "Templates/Function.h"
#include "GNAudioDirector.generated.h"

class AActor;
class UAudioComponent;
class USoundBase;
class USoundWaveProcedural;

// LogGNLog — the project's single log category — is declared in GNLog.h
// (included above) so a TU can log without pulling in this director. The
// definition must stay at GNAudioDirector.cpp:35: DEFINE_LOG_CATEGORY may
// appear exactly once in the module. Every line is prefixed [GNLog] so a PIE
// session can be grepped for `LogGNLog` or `\[GNLog\]` and the whole mixer
// state recovered from Saved/Logs/NightWithGrandpa.log without a debugger.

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
// ⛔ THE ASSERTION THAT USED TO SIT HERE COULD NOT FAIL. It read
//   static_assert(static_cast<uint8>(EGNThreatAudioState::Retreat) + 1u
//              == static_cast<uint8>(EGNThreatState::Retreat) + 1u,
//              "EGNThreatState must have no members past Retreat");
// which is the same expression on both sides — its message named a property it
// did not test, and it would have stayed green through any addition to either
// enum. "No members past Retreat" is not expressible from outside the enum
// while neither enum has a sentinel: the only way to make it testable is to add
// a `Count` enumerator to EGNThreatState (GNGameTypes.h), which is not this
// file's to add. Removed rather than left as reassurance.

/**
 * Footstep surfaces. Exactly the three surface sets registered in GClipTable
 * (MANIFEST.md §2 "Footsteps (3 surfaces x 6 variants) - 18 files").
 * WetAsphalt and WoodPlank have no files; six StandingWater assets exist in
 * Content/Audio/SFX since w19 but are not wired here — no enumerator without
 * registry rows and a FootstepVariants slot.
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
 * Which on-disk folder a clip id resolves into.
 *
 * ADDED 2026-09-28. The registry used to be a single lane by construction —
 * ClipFilePath could only ever build a path under Audio/Generated/, and that
 * hard structural guarantee is exactly what kept the 44 VoxCPM2 voice lines out of the
 * spatial bed (see the header comment above). Widening the registry for the
 * music lane must NOT widen it to "any id", so the lane became an explicit
 * field rather than an open path:
 *
 *   Generated -> Audio/Generated/  (the 49 SFX, 16-bit mono)
 *   Music     -> Audio/Music/      (the 12 ACE-Step cues, 24-bit stereo)
 *
 * Audio/Voice/ has NO lane. That is the point: a voice id still has no registry
 * entry, so ResolveClip still refuses it and the dry/2D separation between the
 * voice bus and the ambience bus survives this change. The guarantee is now
 * carried by the absence of a third enumerator plus the path builder's hard
 * lane switch, rather than by there being only one path to spell.
 */
enum class EGNClipLane : uint8
{
	/** Audio/Generated/ — 52 clips (49 SFX + 3 carousel), 48 kHz / 16-bit / mono PCM. */
	Generated,
	/** Audio/Music/ — 12 cues, 48 kHz / 24-bit / stereo PCM. */
	Music
};

/** One registry row: the looped flag, and which folder the id resolves into. */
struct FGNDKnownClip
{
	bool bLooped = false;
	EGNClipLane Lane = EGNClipLane::Generated;
};

/**
 * What a voice is playing, for mix and ear-mode purposes.
 *
 * The three ambience roles are treated identically (duck + low-pass when the
 * player listens); Endo is treated in the OPPOSITE direction, because
 * GDD.md:45's whole sentence is "the world narrows, Grandpa's steps get louder
 * and more directional" — a duck on him would contradict the same clause that
 * asks for the duck on the world.
 */
enum class EGNVoiceRole : uint8
{
	/** An ambience bed (rain / wind / room tone). */
	Bed,
	/** A music bed. Its own bus, but the same ear-mode treatment as ambience. */
	Music,
	/** A prop, stinger or anything else on the dry 2D bus. */
	Prop,
	/** An Endo layer: spatial, boosted and never low-passed when listening. */
	Endo,
	/** The player's own footstep. */
	Footstep
};

/**
 * The four `MS_GN_*` MetaSound families this director can play.
 *
 * WIRED 2026-12-09 (w19). The header used to say these four assets were
 * ORPHANS — "ZERO of the 11 contract parameters bound". The 11 was wrong in
 * four documents; the plan (Research/audio_execution_plan.md:63-68) defines
 * 8 SLOTS / 7 DISTINCT NAMES — `InThreatState` appears on both the footstep
 * and the whisper rows. This enum is the C++ half of the wiring:
 * PlayMetaSoundFamily plays one of the four and sets the contract parameters
 * BY NAME before Play(); the two shipping call sites are PlaySurfaceStep's
 * footstep tail and PlayOneShot's stinger routes.
 *
 * ⚠ WHAT IS STILL EDITOR WORK, NOT THIS FILE'S: the graphs themselves. Under
 * the 2026-12-07 measurement (design_metasound.md §1.1) each asset was a
 * one-input passthrough with 0 graph inputs. The seam therefore PROBES the
 * loaded asset — USoundBase::IsParameterValid (SoundBase.h:400), overridden by
 * UMetaSoundSource to look at its own document's input vertices — and refuses
 * a family whose graph declares none of that family's contract names. So a
 * passthrough is never wired into the per-footstep path just to make the word
 * "orphan" untrue: the footstep and ambience families stay on the loose-WAV
 * path until their chooser/inputs are authored, and they switch over with no
 * C++ change the moment they are.
 *
 * Asset-gated families: Whisper and Stinger are played through whenever their
 * asset resolves, because their design IS one asset per stinger (design §3.2)
 * and `InVariant` is an optional override, not a prerequisite. Their contract
 * names are still sent when the graph declares them.
 */
enum class EGNMetaSoundFamily : uint8
{
	/** MS_GN_Footstep — InSurface / InThreatState / InIntensity. */
	Footstep,
	/** MS_GN_Stinger_Whisper — InThreatState / InAggression. */
	Whisper,
	/** MS_GN_Stinger_Jumpscare — InVariant (optional override). */
	Stinger,
	/** MS_GN_Ambience — InStormIntensity / InThreatTension. */
	Ambience
};

/**
 * The values the 8-slot / 7-name contract carries, filled per family by the
 * call site. A field the family does not use is simply never read.
 */
struct FGNMetaSoundParams
{
	/** InSurface (Int32): static_cast<int32>(EGNSurface) after the puddle substitution. */
	int32 Surface = 0;
	/** InThreatState (Int32): mirrors EGNThreatState (compile-pinned below). */
	int32 ThreatState = 0;
	/** InIntensity (Float): crouch 0.0 / walk 0.5 / sprint 1.0. */
	float Intensity = 0.0f;
	/** InAggression (Float): the whisper's Charge-state intensity. */
	float Aggression = 0.0f;
	/** InVariant (Int32): optional override; INDEX_NONE = do not send. */
	int32 Variant = INDEX_NONE;
	/** InStormIntensity (Float): ambience bed — not wired yet (design §3.3). */
	float StormIntensity = 0.0f;
	/** InThreatTension (Float): ambience bed — not wired yet (design §3.3). */
	float ThreatTension = 0.0f;
};

/**
 * One decoded clip, cached for the lifetime of the game instance.
 *
 * Deliberately a plain struct held by TSharedPtr and NOT a UPROPERTY: PCM is
 * raw sample data with no business in the reflection system or in a save game.
 *
 * The music lane makes this a bounded cache rather than "everything ever
 * played" — see MaxMusicCacheMb and TrimMusicCache. The 52 generated clips
 * (10.8 MB) are never evicted; the 12 music cues are, and each counts as BOTH
 * its narrowed 16-bit Pcm AND its float FloatPcm (a 60 s stereo cue is
 * ~34.5 MB resident), so the old "~109 MB as 16-bit" figure is half the
 * footprint. MaxMusicCacheMb carries the arithmetic.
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

	/**
	 * The bit depth the FILE was in, which is not always the bit depth Pcm is.
	 * All 52 generated clips are 16-bit; all 12 music cues are 24-bit and are
	 * downconverted to 16 on load (the engine gate is
	 * SoundWave.cpp:2057 "Expected 16bit audio"). Recorded so the load log
	 * line can report what was actually on disk, which is the only way a reader
	 * can tell a 24-bit master from a 16-bit one after the fact.
	 */
	int32 SourceBitDepth = 16;

	/**
	 * Full-precision samples, interleaved, 32-bit float — populated ONLY when the
	 * source file was deeper than 16 bits and the float read succeeded. When this
	 * is empty the clip plays from Pcm, which is always 16-bit.
	 *
	 * The narrowing in ParsePcmWav is a property of USoundWave, not of the mixer:
	 * the engine's asset gate is 16-bit, so a 24-bit master imported as an asset
	 * loses eight bits. A procedural voice does not go through that gate.
	 * USoundWaveProcedural::QueueAudio takes bytes (SoundWaveProcedural.h:84) and
	 * picks the payload width from GetGeneratedPCMDataFormat, which a plain
	 * procedural wave does not override and which therefore reports Int16.
	 * UGNFloatProceduralWave overrides it to report Float, and on the same queue
	 * call the payload is then read as float32 - so the 24 bits survive into the
	 * mixer at full mixer precision.
	 */
	TArray<float> FloatPcm;
};

/**
 * Everything a footstep needs beyond the surface, so the ONE call site a
 * character has to make can express the whole GDD.md:46 step rather than four
 * separate ones the caller has to remember to pair up.
 *
 * ADDED 2026-09-28. AGNCharacter has no EPhysicalSurface seam (see the report),
 * so the fields that describe the step are all this can offer until the next
 * wave adds one. Every field is a plain bool/float, never a UObject pointer, so
 * this stays cheap to fill in from a Blueprint movement tick.
 */
USTRUCT(BlueprintType)
struct FGNStepContext
{
	GENERATED_BODY()

	/** Which of the three generated surfaces the foot is on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Step")
	EGNSurface Surface = EGNSurface::WetConcrete;

	/**
	 * Crouched (C). GDD.md:46 wants crouch to be AUDIBLY quieter, not just
	 * visually slower, and the generated batch has no separate crouch set — so
	 * this is a trim, not a different file. See CrouchGainDb.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Step")
	bool bCrouched = false;

	/** Sprinting (Shift). GDD.md:46: 120 m noise radius, near-suicide. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Step")
	bool bSprinting = false;

	/**
	 * Standing in a puddle. GDD.md:46 calls this "уникальная механика дождя"
	 * and says the puddle under your own feet "звенит" (rings) while the downpour
	 * masks everything else.
	 *
	 * ⚠ NO StandingWater SET IS WIRED. Six Footstep_StandingWater_01..06
	 * assets exist in Content/Audio/SFX since w19 (and six WAVs in
	 * Audio/Generated/SFX_Batch2), but EGNSurface/GClipTable/FootstepVariants
	 * have no slot for them, and the 18 registered footsteps cover 3 surfaces.
	 * So this flag does NOT switch to a different file: it applies a documented
	 * wet transform (brighter, louder, and a splash tail) to the WetConcrete
	 * set, and PlaySurfaceStep logs the substitution every time so the gap
	 * stays visible in the log rather than being papered over. See the puddle
	 * block in the .cpp.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Step")
	bool bInPuddle = false;

	/** 0..1. Scales the puddle transform, for wading in and out of depth. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Step", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float PuddleStrength = 1.0f;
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

	/**
	 * What this voice is FOR, which is what the ear-mode transform keys off.
	 *
	 * ADDED 2026-09-28. GDD.md:45 asks for the world to narrow while the player
	 * listens, and for the antagonist's steps to get louder and MORE
	 * DIRECTIONAL — i.e. the bed and the Endo need OPPOSITE treatment in the same
	 * instant. A pooled component cannot carry that decision implicitly, because
	 * the same slot plays a footstep, a prop and a stinger in turn, so the role
	 * is recorded per play and the transform is re-derived from it.
	 */
	EGNVoiceRole Role = EGNVoiceRole::Prop;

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
 * Reachable without any actor plumbing — walk the world contexts, take the first
 * one that actually HAS a game instance, and ask that game instance:
 *     for (const FWorldContext& Context : GEngine->GetWorldContexts())
 *     {
 *         UWorld* const World = Context.World();
 *         if (World != nullptr && World->GetGameInstance() != nullptr)
 *         {
 *             Cast<UGameInstance>(World->GetGameInstance())
 *                 ->GetSubsystem<UGNAudioDirector>();
 *         }
 *     }
 *
 * NOT GetWorldContexts()[0]. GEngine->GetWorldContexts() is the engine's own
 * registry (Engine.h:3608) and CreateNewWorldContext APPENDS to it, so index 0
 * is the FIRST context this process ever created — in the editor, the editor
 * world, which has no game instance. That call returned null, which is why every
 * beat logged `reason=no-UGNAudioDirector` while the mixer was provably up. An
 * earlier version of this comment recommended exactly that call; it was wrong.
 * Working instances of the loop: GNAudioPlayMap.cpp ResolveWorld,
 * GNSpatialDownmix.cpp:719, and GNAudioDirector.cpp GNAudioWorldForConsole().
 * FWorldContext::World() is Engine.h:478, UWorld::GetGameInstance() is
 * World.h:4386.
 *
 * And from Blueprint: Get Game Instance Subsystem -> GNAudioDirector.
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

	/** True while any bed OR the music bus is still ramping (incoming or
	 *  outgoing) toward the current mix. Music is included because it uses the
	 *  same crossfade pair and its outgoing voice was otherwise invisible. */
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

	/**
	 * The ONE call a character movement tick has to make.
	 *
	 * Plays one step with the gait, the surface and the puddle all folded in,
	 * so the caller cannot forget the puddle (GDD.md:46's "уникальная механика
	 * дождя", which is the mechanic the whole rain design rests on). Subject to
	 * the same MinFootstepIntervalSeconds rate limit as PlayFootstep — they share
	 * one gate, so calling both in a frame cannot stack two steps.
	 *
	 * Returns false when the rate limiter rejected it or the surface had no
	 * variants, exactly like PlayFootstep. A rejected call is a no-op, not an
	 * error: see the note on MinFootstepIntervalSeconds.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")
	bool PlaySurfaceStep(const FGNStepContext& Context);

	/**
	 * The puddle splice, exposed on its own because it is also the RIGHT way to
	 * play a one-off splash (wading into a puddle, a leaking pipe) without
	 * pretending a footstep happened. Uses the WetConcrete set with the wet
	 * transform applied.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")
	bool PlayPuddleSplash(float Strength = 1.0f, float VolumeDb = 0.0f);

	/**
	 * How many player footsteps the SHIPPING path has actually played.
	 *
	 * ADDED 2026-10-06 (lane W8-1). The three Play* footstep entry points above
	 * had exactly ONE caller each in the whole module, and every one of them was
	 * a console command: `gn.audio.step`, `gn.audio.step2`, `gn.audio.splash`.
	 * Nothing in the game ever reached them, so the shipped build was silent on
	 * the player's own footsteps in a game whose antagonist hunts by sound. That
	 * was not a missing asset and not a broken mixer - the 18 files were imported
	 * and the 18 variant ids resolved - it was a MISSING CALL.
	 *
	 * This counter is the observable for that class of defect: it moves only when
	 * a step is really played, so `grep` for it in a PIE log, or the `steps=`
	 * token on the MIXER line, separates "footsteps are wired" from "footsteps
	 * exist on disk" without a debugger. It is incremented in EmitPlayerFootsteps
	 * and nowhere else, so it cannot drift from the mix.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|Ambience")
	int32 GetPlayerFootstepCount() const { return PlayerFootstepCount; }

	/**
	 * The surface the last played step resolved to.
	 *
	 * Reported so a surface fault is a NUMBER in the log rather than an absence:
	 * with this at WetConcrete while the player stands on the factory catwalk, the
	 * trace or the SurfaceType->EGNSurface mapping is what is wrong, and the MIXER
	 * dump says so. Paired with GetPlayerFootstepCount it is the difference
	 * between "no footsteps" and "footsteps, all on the wrong surface".
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|Ambience")
	EGNSurface GetLastFootstepSurface() const { return LastFootstepSurface; }

	/**
	 * EPhysicalSurface -> EGNSurface, as a pure table with no world and no trace.
	 *
	 * PUBLIC, and deliberately so. The trace that resolves a real step's surface
	 * cannot be exercised in a headless fixture — it needs a world, a mesh and a
	 * real physics scene — so a mapping that lived behind the trace would be a
	 * mapping that NOTHING can ever assert. Exposing
	 * it is what lets `GrandpaNight.AudioFootstep.Surface` check the table
	 * directly, and it is the same reason SurfaceGainOffsetDb's siblings are
	 * readable rather than buried.
	 *
	 * ⛔ AND THE HONEST LIMIT OF IT, re-measured 2026-12-07. The text here used
	 * to say "THE PROJECT HAS ZERO PhysicalMaterial ASSETS", and that is FALSE
	 * now: four .uasset files exist under Content/GrandpaNight/PhysicalMaterials/
	 * — PM_GN_Default, PM_GN_WetConcrete, PM_GN_Gravel, PM_GN_MetalGrate (a
	 * directory listing, alongside 669 .uasset under Content/ in total) — and
	 * DefaultEngine.ini :794 sets the engine default
	 * (DefaultPhysMaterialName=/Game/GrandpaNight/PhysicalMaterials/PM_GN_Default.PM_GN_Default).
	 * That key lives in [/Script/Engine.Engine], not in
	 * [/Script/Engine.PhysicsSettings] (:759), whose "DefaultPhysicalMaterial"
	 * name the old citation used and which is not a config property at all.
	 * PM_GN_Default carries SurfaceType_Default (ordinal 0; the config's own
	 * note at Config/DefaultEngine.ini:786-787), and
	 * UPhysicalMaterial::DetermineSurfaceType(nullptr) still falls back to
	 * GEngineDefaultPhysMaterial and returns SurfaceType_Default
	 * (PhysicalMaterial.cpp:186-193). CONSEQUENCE: every step still resolves to
	 * WetConcrete on every level — by ASSIGNMENT now, not by the absence of
	 * assets: the physical-material lane's census records the floors of all four
	 * levels at PM_GN_WetConcrete (ordinal 1, GNPhysicalMaterialAuthor.h:22-26),
	 * and Gravel and MetalGrate are authored but remain UNASSIGNED (no
	 * gravel-surface mesh; the only metal-grate mesh, SM_IndCatwalk, was never
	 * imported). So the three-surface bus is real but still UNDISCRIMINATING.
	 * That is a CONTENT gap, not a code one — the instant a designer assigns one
	 * of the unassigned assets to a mesh, SurfaceType2/3 below take effect with
	 * no code change, which is the shape this was built to have. Only the three
	 * surfaces wired into GClipTable get slots: WetAsphalt and WoodPlank have
	 * no files, and StandingWater exists on disk (six w19 assets) but is NOT
	 * given an enumerator until registry rows and a variant slot exist, for the
	 * same reason the puddle block refuses to invent one — a slot with no
	 * registry rows makes an ordinary step return false and the failure looks
	 * like a broken gate.
	 */
	static EGNSurface SurfaceTypeToFootstepSurface(EPhysicalSurface SurfaceType);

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

	// --- MetaSound seam (w19) ---
	//
	// WIRED 2026-12-09 per owner ruling #8 (owner_rulings_2026-12-08.md:
	// "WIRE them per design_metasound.md, not delete"). This is the C++ half;
	// the graph authoring is an editor lane. See EGNMetaSoundFamily for why the
	// footstep/ambience families stay on the loose-WAV path until the graphs
	// declare their contract, and why the stinger families do not.

	/**
	 * Plays one MetaSound family on the dry/spatial one-shot ring, with the
	 * contract parameters applied by name BEFORE Play().
	 *
	 * @return false when the family has no usable asset or graph — the caller
	 *         keeps its existing loose-WAV branch. FALSE IS THE CONTRACT: a
	 *         missing asset or an unauthored graph must never silence a sound.
	 */
	bool PlayMetaSoundFamily(EGNMetaSoundFamily Family, const FGNMetaSoundParams& Params,
		float VolumeDb, float Pitch, bool bDry2D, const FVector& WorldLocation, float FalloffCm,
		EGNVoiceRole Role);

	/** The asset name a family resolves to, e.g. `MS_GN_Footstep`. Pure. */
	static FName MetaSoundAssetName(EGNMetaSoundFamily Family);

	/**
	 * The family's contract names, verbatim from the plan's own table
	 * (Research/audio_execution_plan.md:63-68). Across the four families this
	 * is 8 slots and 7 distinct names; the tests assert that arithmetic.
	 */
	static const TArray<FName>& MetaSoundContractNames(EGNMetaSoundFamily Family);

	/**
	 * Splits a DECLARED name list into the family's contract names that are
	 * present and those that are missing. Pure — the runtime probe
	 * (USoundBase::IsParameterValid) and the tests call the same splitter.
	 */
	static void SplitMetaSoundContract(EGNMetaSoundFamily Family, const TArray<FName>& Declared,
		TArray<FName>& OutPresent, TArray<FName>& OutMissing);

	/**
	 * May a family's MetaSound be played at all, given the contract names its
	 * graph declares? Pure. Contract-gated families need at least one of their
	 * own names present; asset-gated families (Whisper, Stinger) are one asset
	 * per stinger by design and pass regardless.
	 */
	static bool IsMetaSoundFamilyUsable(EGNMetaSoundFamily Family, const TArray<FName>& PresentContractNames);

	/** InIntensity for a footstep: crouch 0.0 · walk 0.5 · sprint 1.0. Pure. */
	static float FootstepMetaSoundIntensity(bool bCrouched, bool bSprinting);

	/**
	 * The footstep family's whole parameter block, from ONE step context and the
	 * POST-PUDDLE surface. Pure, so the mapping has a test that needs no world,
	 * no asset and no audio device (design_metasound.md §4.1 test 2).
	 *
	 * InSurface is the surface the graph selects its wave set from, so the puddle
	 * substitution is applied HERE as well as in PlaySurfaceStep's gain/pool
	 * path: a caller can pass the post-puddle surface (as PlaySurfaceStep does)
	 * or the raw context surface, and either way a puddle step tells the graph
	 * WetConcrete. That is what keeps a future caller from wiring a splash to the
	 * gravel wave set, and it makes the substitution itself assertable instead of
	 * something a test would have to repeat.
	 */
	static FGNMetaSoundParams MakeFootstepMetaSoundParams(const FGNStepContext& Context,
		EGNSurface Surface, EGNThreatAudioState InThreatState);

	/**
	 * The stinger clip -> MetaSound route (design_metasound.md §3.2: ONE asset
	 * per stinger). Pure; a clip with no route keeps its loose-WAV play, and a
	 * ROUTED clip whose asset is missing falls through to that same loose-WAV
	 * play rather than to a different stinger's family asset — w21 removed the
	 * family second chance because §3.2 says not to keep a duplicated competing
	 * asset, and a miss must not play another stinger's identity.
	 */
	static bool MetaSoundRouteForClip(FName ClipId, EGNMetaSoundFamily& OutFamily, FName& OutAssetName);

	/** TEST SEAM: behave as if a family's asset were missing (and re-log once). */
	void ForceMetaSoundMissingForTesting(EGNMetaSoundFamily Family, bool bForceMissing);

	/**
	 * TEST SEAM over the loose-WAV parser. The parser is a file-local helper of
	 * ResolveClip and the only caller reads shipped files, so the D6 guards
	 * (odd-chunk pad, short fmt payload, BlockAlign) are otherwise unassertable:
	 * a crafted in-memory WAV is the only way to prove them. Freshness is the
	 * caller's business — this only forwards.
	 */
	static bool ParsePcmWavBytes(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm,
		int32& OutSampleRate, int32& OutChannels, int32& OutSourceBitDepth);

	// --- Carousel (w20) ---

	/**
	 * Plays a CAROUSEL cue at a world position on the SPATIAL bus.
	 *
	 * WHY ITS OWN ENTRY POINT AND ITS OWN VOICE
	 * GDD.md:170 asks for «точечный 3D» — a point source in the park, not a
	 * sound attached to the listener — and the two existing routes cannot
	 * provide it: PlayOneShot is the dry 2D bus, and the ambience beds are also
	 * dry 2D by design. The one-shot ring additionally STEALS its oldest slot
	 * when full, so an 8 s night loop on it would be cut by the player's own
	 * footsteps. This voice is never acquired from the ring and never carries a
	 * music cue.
	 *
	 * CONCURRENCY: exactly ONE. A call replaces whatever the carousel voice is
	 * playing, because the three cues are successive states of one physical
	 * source (spin up -> run -> stop), not layers. There is no queue and no
	 * crossfade; a caller that wants a gap calls StopCarouselCue first.
	 *
	 * LOOPING comes from the clip's registry row, never from this call
	 * (Carousel_Running is the only looped carousel id). A looped cue is
	 * re-queued by Tick from the same circular-buffer path the beds use.
	 *
	 * ATTENUATION is CarouselFalloffCm (below), a sphere with the engine's
	 * logarithmic curve — the same shape PlayEndoOneShot uses, tuned for the
	 * park instead of for the antagonist.
	 *
	 * @param ClipId        a GENERATED-lane id; music and voice ids are refused
	 * @param WorldLocation where the carousel stands (the level actor's location)
	 * @param VolumeDb      mix trim, folded into the start gain like every other
	 * @param Pitch         multiplier; the carousel is not pitch-jittered
	 * @param FadeSeconds   > 0 fades in; 0 starts at full level
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Carousel")
	bool PlayCarouselCue(FName ClipId, const FVector& WorldLocation, float VolumeDb = 0.0f,
		float Pitch = 1.0f, float FadeSeconds = 0.0f);

	/**
	 * Stops the carousel voice. FadeSeconds <= 0 stops immediately; > 0 ramps to
	 * silence on the audio thread's fader. The re-queue is disabled FIRST, so a
	 * looped cue cannot refill its FIFO during its own fade-out.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Carousel")
	void StopCarouselCue(float FadeSeconds = 0.0f);

	/** True while the carousel voice has a running instance (mirrors IsMusicPlaying). */
	UFUNCTION(BlueprintPure, Category = "Audio|Carousel")
	bool IsCarouselCuePlaying() const;

	/**
	 * Read seam on the clip registry: does this id exist, and is it looped?
	 *
	 * Both exist because the registry is deliberately private and a table row
	 * added or removed must be observable WITHOUT playing the clip — a missing
	 * file would otherwise fail a registration test for the wrong reason. They
	 * are also useful to Blueprint: "does this cue exist before I fire it".
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|Clips")
	bool IsClipRegistered(FName ClipId) const;

	UFUNCTION(BlueprintPure, Category = "Audio|Clips")
	bool IsClipLooped(FName ClipId) const;

	// --- Music bus ---
	//
	// A SEPARATE bus from the three ambience channels, and separate for two
	// reasons that are both load-bearing rather than tidiness:
	//
	//  1. The one-shot ring STEALS its oldest voice when it is full
	//     (AcquireOneShotVoice, and the 12-slot pool is deliberately small so a
	//     footstep is never lost to AudioMaxChannels' 32-voice cap). A 60 s chase
	//     cue sharing that ring would be stolen by the player's own footsteps,
	//     which fire up to 5/s. Music gets its own crossfade pair for the same
	//     reason the beds do: a UAudioComponent holds one wave, so a swap needs
	//     the outgoing voice alive.
	//  2. Music and ambience need independent trims. Ducking music 6 dB for a
	//     chase must not duck the rain the chase happens in.
	//
	// The three EGNAmbienceChannel enumerators are deliberately NOT extended with
	// a "Music" value: that enum is the index into BedChannels and its size is
	// part of the mixer's documented shape (and of the automation tests' channel
	// token expectations). Music is a sibling of BedChannels, not a member.

	/**
	 * Crossfades the music bus to a new looped cue.
	 *
	 * A negative FadeSeconds means "use MusicCrossfadeSeconds". Idempotent in the
	 * same way SetThreatState is: re-requesting the clip that is already playing
	 * re-asserts the gain and does NOT restart the fade, so a caller that reports
	 * its music state every frame is safe.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Music")
	bool SetMusicBed(FName MusicClipId, float GainDb = 0.0f, float FadeSeconds = -1.0f);

	/**
	 * Fades the music bus out. Used at chase end (GDD.md:173) and whenever a cue
	 * has to give way — see GNAudioPlayMap, which owns the beat table.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Music")
	void StopMusicBed(float FadeSeconds = -1.0f);

	UFUNCTION(BlueprintPure, Category = "Audio|Music")
	bool IsMusicPlaying() const;

	/** The music cue currently on the bus, or NAME_None. */
	UFUNCTION(BlueprintPure, Category = "Audio|Music")
	FName GetPlayingMusicId() const { return MusicChannel.Incoming.ClipId; }

	/**
	 * May a live re-level retarget THIS voice? (Defect D1's decision seam.)
	 *
	 * The two live re-level paths — RefreshPlayerMusicTrim (the player's Music
	 * slider) and ReapplyEarModeToLiveVoices (the Ctrl listen toggle) — walk a
	 * channel's Incoming and Outgoing voices. The Outgoing one is a component
	 * UAudioComponent::FadeOut has already been asked to take to zero, and
	 * AdjustVolume is NOT fade-aware:
	 *
	 *   AudioComponent.cpp:998-1001  AdjustVolume() passes bIsFadeOut = false
	 *   AudioComponent.cpp:1026-1027 bIsFadingOut = bInIsFadeOut || IsNearlyZero(level)
	 *   AudioComponent.cpp:1076      Fader.StartFade(new non-zero level, ...)
	 *
	 * so a re-level with a non-zero target clears the fade-out flag and retargets
	 * the fader. The old bed never reaches zero, RetireFinishedBedFades
	 * (.cpp:863 for the beds, :874 for the music bus) frees it only on
	 * `!IsPlaying()`, and two beds play together until the next bed change.
	 * Skipping the write leaves the fade's own target at 0, where it belongs.
	 *
	 * bIsRetiringSlot is the CHANNEL's knowledge (Incoming vs Outgoing), not a
	 * guess from the component: the engine exposes no "is fading out" read-back
	 * (bIsFadingOut is a private bit with no getter), and an Incoming voice may
	 * legitimately still be fading IN — that one MUST be re-levelled, or a
	 * slider move during a crossfade would never reach the bed the player is
	 * fading toward. A voice already in the retiring slot is the only case where
	 * the write is wrong.
	 *
	 * Pure and static so the decision is unit-testable without a mixer, a world
	 * or an audio device: GrandpaNight.Audio.RelevelSkipsRetiringVoice.
	 */
	static bool ShouldRelevelLiveVoice(const FGNDirectorVoice& Voice, bool bIsRetiringSlot);

	/**
	 * The authored trim for a music ONE-SHOT: the cutscene cues and the stingers.
	 *
	 * It lives here rather than in GNAudioPlayMap.cpp because two callers need the
	 * same number and they disagreed. GNAudioPlayMap.cpp authored -3 dB for every
	 * music one-shot row, while the cutscene path called PlayMusicOneShot with its
	 * 0.0 dB default and logged `music one-shot ... gain_db=0.00`. Measured in a
	 * packaged run, that made the opening cue CS_INTRO_Arrival (the loudest asset
	 * in the game at -18.2 LUFS integrated, LRA 22.4 LU) play 3 dB hotter over the
	 * intro dialogue than the same file did under the play map - which is what
	 * "some music is still very loud" turned out to be.
	 */
	static constexpr float MusicStingerTrimDb = -3.0f;

	/**
	 * Plays a music-lane clip ONCE, on the dry 2D bus - the stingers and the
	 * three cutscene cues, which are not beds.
	 *
	 * 24-bit stereo sources are downconverted to 16-bit on load, because the
	 * engine gate is 16-bit-only (SoundWave.cpp:2057). That is a real
	 * change to the masters, so it is logged with the source depth rather than
	 * being silent about it.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Music")
	bool PlayMusicOneShot(FName MusicClipId, float VolumeDb = 0.0f, float Pitch = 1.0f);

	// --- Listen / ear mode (GDD.md:45) ---
	//
	// "Слушай (зажатый Ctrl / ear-режим): Игнат замирает, мир «сужается»: экран
	// затемняется по краям, шаги Деда становятся громче/направленнее." The screen
	// darkening is GNCharacter's; the half that is audio is HERE, and it is the
	// highest-value thing in the audio layer because it is the mechanic the whole
	// design is built on and it had no sound at all.
	//
	// Implemented with the engine's OWN per-component filter rather than an
	// asset or a submix: UAudioComponent::SetLowPassFilterEnabled /
	// SetLowPassFilterFrequency (AudioComponent.h:702,:715) are BlueprintCallable
	// and take effect on instances that are ALREADY playing, which is what makes
	// this a toggle on a live mix rather than a restart. No ReverbVolume, no
	// submix graph, no Content/ asset is required.
	//
	// Two opposite transforms, because the GDD sentence asks for both halves in
	// one breath:
	//   * the world narrows  -> beds, music and props get a low-pass AND a duck;
	//   * HE gets louder      -> Endo layers get a gain boost and NO low-pass, so
	//                           his direction survives while the world closes in.

	/**
	 * The Ctrl ear-mode toggle. Idempotent and safe to call every frame — the
	 * guard is against the member, not the cvar, so a Blueprint that mirrors the
	 * input axis every tick costs one comparison.
	 *
	 * Re-applies the transform to the voices that are ALREADY playing (the beds
	 * and the music bus, which are long), and to the ear-mode-dependent part of
	 * new plays inside StartClipOnVoice.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|Listen")
	void SetEarMode(bool bEnabled);

	UFUNCTION(BlueprintPure, Category = "Audio|Listen")
	bool IsEarMode() const { return bEarMode; }

	/**
	 * Cutoff the world's own sounds are filtered down to while listening, in Hz.
	 * 850 Hz is roughly where a 10-12 s rain bed (MANIFEST.md §1: broadband,
	 * energy mostly under 2 kHz) stops being "weather" and starts being "a
	 * blanket over everything else", which is the GDD's "мир сужается".
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Listen", meta = (ClampMin = "100.0", ClampMax = "20000.0"))
	float EarModeLowPassHz = 850.0f;

	/**
	 * How far the world ducks while listening, in dB. Negative. Small on purpose:
	 * the filter does the narrowing, and a big duck on top would fight the Endo
	 * boost and collapse the contrast the mechanic is built on.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Listen", meta = (ClampMin = "-24.0", ClampMax = "0.0"))
	float EarModeWorldDuckDb = -4.0f;

	/**
	 * How much louder the antagonist gets while listening, in dB. This is the
	 * GDD.md:45 payoff: the player is not given new information, the EXISTING
	 * information is made easier to resolve.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Listen", meta = (ClampMin = "0.0", ClampMax = "18.0"))
	float EarModeEndoBoostDb = 7.0f;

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

	/**
	 * Sphere falloff for the carousel, in cm. The carousel is a park LANDMARK:
	 * it has to be audible while approaching it, not only beside it, and the
	 * same 6000 cm that carries the Endo across the "audible approach" band is
	 * the measured band the park was tuned around (NearProximityDistance 3600 at
	 * GrandpaNightGameMode.h:862, CloseProximityDistance 1200 at :859). A separate
	 * property rather than a shared constant because the two sources are tuned
	 * independently: the carousel is scenery, the Endo is a threat.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "100.0"))
	float CarouselFalloffCm = 6000.0f;

	/**
	 * Music bus crossfade. Longer than CrossfadeSeconds on purpose: the two
	 * ambience beds are 10-12 s loops, so a 2.5 s fade is a quarter of the loop,
	 * but the park and factory music beds are both 86 s (the music lane's own
	 * closing note), and a shorter crossfade between two long beds is audibly a
	 * jump rather than a move.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.1", ClampMax = "12.0"))
	float MusicCrossfadeSeconds = 4.0f;

	// --- Puddle / gait trims (GDD.md:46) ---

	/** Crouched steps are quieter. Negative, and small: this is the audible half of crouch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "-24.0", ClampMax = "0.0"))
	float CrouchGainDb = -5.0f;

	/** Sprinting steps are louder, because GDD.md:46 makes sprint near-suicide. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.0", ClampMax = "12.0"))
	float SprintGainDb = 2.0f;

	/** Full-strength puddle transform, in dB, over the plain WetConcrete step. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "-6.0", ClampMax = "12.0"))
	float PuddleGainDb = 3.5f;

	/**
	 * Puddle pitch lift, as a multiplier at full strength. Water is brighter than
	 * the concrete it sits on, and a step that only got louder would read as a
	 * louder footstep rather than a different substance.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "1.0", ClampMax = "2.0"))
	float PuddlePitchScale = 1.35f;

	// --- Player footstep surface probe (lane W8-1, 2026-10-06) ---

	/**
	 * How far ABOVE the foot the downward surface probe starts.
	 *
	 * 200 cm, and it is the same number with the same reasoning as
	 * GNVerbDriver's FloorProbeUpCm (GNVerbDriver.h:957): a probe origin at the
	 * capsule centre can sit inside a kerb, a step or a puddle, and a trace that
	 * starts inside geometry reports that geometry instead of the floor under it.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.0", ClampMax = "400.0"))
	float FootstepProbeUpCm = 200.0f;

	/**
	 * How far BELOW the foot the surface probe reaches.
	 *
	 * 400 cm, again GNVerbDriver's FloorProbeDownCm (GNVerbDriver.h:960) and again
	 * for its stated reason: a pawn standing on a floor must not read as standing
	 * over a void, and a floor is not always at the capsule's own height.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "50.0", ClampMax = "1000.0"))
	float FootstepProbeDownCm = 400.0f;

	/**
	 * How far the Endo reaches while listening, as a MULTIPLIER on EndoFalloffCm
	 * rather than a raw cm value, so the two cannot drift apart when the base
	 * falloff is retuned.
	 *
	 * ⚠ SHIPPED AT 1.0 DELIBERATELY, and it is not a missing feature. A larger
	 * falloff makes him audible FARTHER AWAY, which is the opposite of a horror
	 * mechanic: GDD.md:45's promise is that listening lets you resolve a
	 * direction you could already just barely hear, not that it gives you a
	 * bigger hearing radius. The knob is here so an owner who disagrees can move
	 * it without a recompile — not because more is recommended.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.25", ClampMax = "4.0"))
	float EarModeRangeScale = 1.0f;

	/**
	 * Ceiling on the music half of the decoded-clip cache, in MB. 0 disables the
	 * bound.
	 *
	 * ⚠ WHY A CAP EXISTS AT ALL. Audio/Generated/ is 9.5 MB, but Audio/Music/ is
	 * 163.7 MB of 24-bit stereo. The music cues are long (60-86 s each), so
	 * they cannot be trimmed at the source, and a looped bed re-queues from this
	 * cache roughly once a second, so its PCM has to stay resident while it
	 * plays. Without a cap, a night that touched every music cue would keep ~2x
	 * the source bytes resident for the whole game instance.
	 *
	 * ⛔ THE ACCOUNTING IS NOW BOTH COPIES, and that changed the arithmetic.
	 * A 24-bit clip keeps its narrowed 16-bit Pcm AND its float FloatPcm, and
	 * the cap used to count only the 16-bit copy — so 48 MB admitted roughly
	 * 100-140 MB of real PCM. Measured per clip: a 60 s stereo cue is
	 * 11 520 000 B as int16 plus 23 040 000 B as float, i.e. ~34.5 MB resident.
	 * 48 MB therefore holds ONE such cue comfortably and a second only across a
	 * crossfade's lifetime; the previous "three concurrent music clips" claim
	 * was true only of the uncounted-float version. Three live 24-bit cues need
	 * ~110 MB, which is a legitimate value to set — the OVER CAP warning exists
	 * so this is a tuning decision rather than a silent one. The rest is
	 * re-read from disk on next use, which costs a one-off load of a file the
	 * player is about to hear.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Audio|Tuning", meta = (ClampMin = "0.0", ClampMax = "512.0"))
	float MaxMusicCacheMb = 48.0f;

private:
	// --- Clip resolution / lazy loading ---

	/**
	 * The only door to audio data. Returns the cached clip, reading it off disk
	 * on first use. A voice id has no registry entry — Audio/Voice/ is not a
	 * lane at all — so the 44 VoxCPM2 voice lines are unreachable from this subsystem by
	 * construction, not by convention.
	 */
	const FGNDirectorClip* ResolveClip(FName ClipId);

	/**
	 * Absolute path of a clip in a named lane. A voice line can be named here but
	 * cannot be REACHED, because EGNClipLane has no Voice enumerator: the
	 * switch below returns an empty path for anything it does not know, and
	 * ResolveClip only ever asks with a lane it got out of the registry.
	 */
	FString ClipFilePath(FName ClipId, EGNClipLane Lane) const;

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
	 * Called by Deinitialize() and by HandleWorldCleanup() (the world-cleanup
	 * path for a level travel, which never runs Deinitialize).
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
	/**
	 * The one path a clip is ever started on. Every caller passes a Role, which
	 * is what the ear-mode transform and the mixer dump key off — a voice can
	 * therefore never be playing without a role having been recorded, and the
	 * "world ducks, he does not" rule cannot be applied by guesswork.
	 *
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
	 * @param Role       what this play is FOR, which decides its sound group,
	 *                   its ear-mode treatment and what DumpMixerState can say
	 *                   about it.
	 */
	bool StartClipOnVoice(FGNDirectorVoice& Voice, FName ClipId, float VolumeDb, float Pitch,
		bool bLooped, bool bDry2D, float FadeSeconds, const FVector& WorldLocation, float FalloffCm,
		EGNVoiceRole Role);

	/** Swaps a bed channel onto a new clip, crossfading through Outgoing. */
	void SetChannelClip(EGNAmbienceChannel Channel, FName ClipId, float GainDb);

	/** Fades a channel's Incoming bed down and moves it into the retiring slot. */
	void RetireChannel(FGNAmbienceChannel& Channel);

	/** Applies a spatial sphere + log falloff to a component. */
	void ApplySpatialAttenuation(UAudioComponent& Component, float FalloffCm);

	// --- Ear mode ---

	/**
	 * The one place the listen transform is defined. Every path that can be
	 * affected by SetEarMode goes through it — new plays (StartClipOnVoice) and
	 * already-playing long voices (ReapplyEarModeToLiveVoices) — so a toggle can
	 * never leave a bed filtered and the next one not.
	 */
	void ApplyEarModeTo(UAudioComponent& Component, EGNVoiceRole Role);

	/** The gain, in dB, that a role plays at while ear mode is ON. Zero when the
	 *  mode is off, so a start path can add it unconditionally. */
	float EarModeGainAdjustmentDb(EGNVoiceRole Role) const;

	/** The same per-role offset WITHOUT the bEarMode gate, in dB. Exists so a
	 *  toggle can compute a signed delta for voices that are already playing:
	 *  +Offset when enabling, -Offset when disabling. Its only callers are
	 *  EarModeGainAdjustmentDb and ReapplyEarModeToLiveVoices. */
	float EarModeRoleOffsetDb(EGNVoiceRole Role) const;

	// --- player music trim (settings) ---------------------------------------

	/**
	 * The player's music-lane trim in dB, folded into every `EGNVoiceRole::Music`
	 * voice at the point its gain is finalised. 0 by default and 0 for every
	 * other role, so a build with the row untouched is bit-identical to the mix
	 * as rendered.
	 *
	 * Kept on the director rather than read per call so a live slider change is
	 * ONE re-level of the voices that are already playing, not a settings lookup
	 * inside the audio start path.
	 */
	float PlayerMusicTrimDb = 0.0f;

	/** Re-reads `UGNGameUserSettings::GetMusicLoudnessDb()` and, if it moved,
	 *  re-levels the playing music voices so a slider takes effect without
	 *  waiting for the next cue. Called from Tick; a no-op when nothing changed,
	 *  which is every frame the player is not dragging.
	 *
	 * THE RING IS PART OF IT (D5, fixed w19): the one-shot ring can hold a
	 * Music-role voice — a cutscene cue (CS_FINALE_Escape_Dawn is 86 s) or a
	 * music stinger — and that voice used to keep the level it started with
	 * while the beds moved, because only MusicChannel was walked. Every live
	 * Music-role ring slot is re-levelled with the same delta now; no other
	 * role is, because PlayerRoleTrimDb is zero for them. */
	void RefreshPlayerMusicTrim();

	/** The per-role part of that trim. Music only: this knob exists to move the
	 *  music/dialogue RATIO, so applying it to beds or the Endo would defeat it. */
	float PlayerRoleTrimDb(EGNVoiceRole Role) const;

	/**
	 * Re-aims the voices that are already playing when the mode changes: the
	 * FILTER and the LEVEL. The long voices (three beds + the music bus, plus
	 * the outgoing voice of each during a crossfade) are the ones this was
	 * built for; since w19 the one-shot ring is walked too, because a playing
	 * stinger (the jumpscare cue is >5 s) is still audible across a toggle and
	 * used to be the one live voice population neither re-level path reached.
	 *
	 * The level half was missing until w99: the filter was re-aimed but the
	 * gain, which StartClipOnVoice folds into the start gain, was not, so
	 * toggling listen mode left a playing bed filtered but NOT ducked (and, on
	 * exit, left it ducked until its next restart). See the body.
	 */
	void ReapplyEarModeToLiveVoices();

	/** Resolves a negative fade argument to MusicCrossfadeSeconds. */
	float ResolveMusicFade(float FadeSeconds) const;

	/**
	 * Keeps the music half of the clip cache under MaxMusicCacheMb, dropping the
	 * LARGEST music clip that no live voice is currently using.
	 *
	 * Called only after a music clip is loaded, because only then can the cache
	 * have grown. A generated clip is never evicted and a playing voice is never
	 * evicted — a looped bed re-queues from this cache every second, so evicting
	 * one would starve it and kill the bed mid-note.
	 *
	 * @param JustLoaded the clip ResolveClip is about to return. It MUST be named
	 *        here: it is not on any voice yet, and on a cold cache it is the
	 *        largest music clip in the map, so without this the trim would evict
	 *        the pointer the caller is holding and ResolveClip would return a
	 *        dangling pointer. Passing NAME_None from anywhere else is a latent
	 *        use-after-free, so this function is private and has one caller.
	 */
	void TrimMusicCache(const FName& JustLoaded);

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

	// --- The player's own footsteps (lane W8-1, 2026-10-06) ---

	/**
	 * The SHIPPING caller of the footstep bus. Called from Tick, once per frame.
	 *
	 * It exists because the three public Play* entry points had no caller but a
	 * console command between them (see GetPlayerFootstepCount for the census).
	 * A game about a stalker who hunts by sound cannot ship with the player's own
	 * steps missing while his noise event - which drives him - is present, because
	 * those two things disagree with each other in exactly the way a player
	 * notices: he hears you, you do not hear yourself.
	 *
	 * The predicate is deliberately the SAME one AGNCharacter::Tick uses for its
	 * noise (GNCharacter.cpp:355-364): not dead, and at least
	 * GetFootstepIntervalDistance() of travel since the last step. The cadence
	 * number is READ OFF THE PAWN rather than re-declared here, which is the whole
	 * point - a second literal 120 cm in this file would be a second owner of the
	 * step cadence, and the audio bus and the AI noise bus would then be able to
	 * disagree about when a step happened.
	 */
	void EmitPlayerFootsteps();

	/**
	 * Which of the three generated surfaces is under a point.
	 *
	 * Traces down, reads the hit's UPhysicalMaterial, and maps its EPhysicalSurface
	 * through SurfaceTypeToFootstepSurface. Returns WetConcrete when the trace hits
	 * nothing: an un-hit trace must not be a silent footstep, and WetConcrete is
	 * the documented dominant surface of a wet 1979 park (SFX_IMPLEMENTATION_SPEC.md
	 * §"6 names", and EGNSurface's own comment), so the fallback is the surface
	 * that is actually under the player most of the time.
	 */
	EGNSurface ResolveFootstepSurface(const FVector& FootLocation) const;

	// --- World / player resolution ---

	/**
	 * The world to play into, or nullptr when there is nothing to play into:
	 * no game instance, no world yet, or a dedicated server. One guard, so no
	 * other entry point can forget it.
	 */
	UWorld* ResolveWorld() const;

	/**
	 * ResolveWorld plus the level-travel check: when the resolved world is not
	 * MixWorld, forget every voice, reset bMixStarted, and adopt the new world.
	 * Returns the current world (nullptr when there is none). Called at the top
	 * of Tick, SetThreatState and SetMusicBed — the three entry points that can
	 * be the FIRST caller in a fresh world.
	 */
	UWorld* SyncMixWorld();

	/**
	 * FWorldDelegates::OnWorldCleanup handler. Signature from
	 * Engine/Classes/Engine/World.h:4484 (UWorld*, bool bSessionEnded,
	 * bool bCleanupResources).
	 *
	 * WHY THIS EXISTS. A pooled UAudioComponent is outered to the world it was
	 * created in and registered into that world, with no owning actor
	 * (GNAudioDirector.cpp:3219/:3229; meta path :2253/:2259). Before this
	 * handler the ring was swept only in Deinitialize — which a LEVEL TRAVEL
	 * never runs: UEngine::LoadMap tears the world down (UnrealEngine.cpp:15674)
	 * without calling UGameInstance::Shutdown, the only caller of
	 * SubsystemCollection.Deinitialize (GameInstance.cpp:167). The components
	 * would otherwise survive into the engine's own
	 * ValidateComponentsRegistration (World.cpp:6496) and trip its ensure
	 * (World.cpp:6277) on every park teardown (_staging/w92_runB.log:2314).
	 * Destroying them from this broadcast is timely as well as safe: it is the
	 * FIRST thing CleanupWorldInternal does (World.cpp:6326), and DestroyComponent
	 * unregisters synchronously, which is exactly the predicate the validator
	 * reads (World.cpp:6256).
	 */
	void HandleWorldCleanup(UWorld* World, bool bSessionEnded, bool bCleanupResources);

	APlayerController* ResolveLocalPlayerController() const;

	// --- MetaSound seam (w19; reshaped w21) ---

	/**
	 * LoadObject<USoundBase> on "/Game/Audio/MetaSound/<Family>.<Family>", cached
	 * for the lifetime of the subsystem. Logs AT MOST ONE miss line per family —
	 * this runs up to 5 times a second on the footstep path, and a per-call
	 * diagnostic would be log spam rather than evidence (design_metasound.md
	 * §3.0).
	 *
	 * The class gate lives here too: anything under that path that is not a
	 * MetaSoundSource (a SoundWave, a SoundCue, a redirector) is refused and
	 * logged once, rather than handed parameter writes it has no graph for.
	 *
	 * @param Family the ASSET NAME, e.g. `MS_GN_Footstep`. The miss line reports
	 *        the family display name when the asset belongs to one (so a footstep
	 *        miss reads `family=Footstep`), and the asset name otherwise.
	 * @return the asset, or nullptr when it is missing/forced-missing — and
	 *         nullptr is the normal answer for a build whose cook excludes this
	 *         directory (Config/DefaultGame.ini:190 at this HEAD), never an
	 *         error.
	 */
	USoundBase* ResolveMetaSoundAsset(FName Family);

	/**
	 * Resolves the asset, then probes the graph's declared input names and
	 * caches the answer. Logs at most one probe line per asset per epoch — the
	 * present/missing split is the diagnostic the graph-authoring lane reads
	 * back, and it must not repeat per footstep.
	 *
	 * @return the asset only when the family is usable; nullptr means the caller
	 *         must take its loose-WAV branch, and that is the normal answer for
	 *         a family whose graph has not been authored yet.
	 */
	USoundBase* GetUsableMetaSound(EGNMetaSoundFamily Family, FName AssetName);

	/**
	 * The StartClipOnVoice tail for a MetaSound source: same component lifecycle,
	 * same gain carrier (ear-mode offset + player trim folded in), same
	 * attenuation and role transform — but SetSound(Asset) + SetParams BEFORE
	 * Play() instead of a procedural wave + QueueAudio. Parameters set before
	 * Play are stored on the component's InstanceParameters and copied into the
	 * start request (AudioComponent.cpp:932), so there is no one-frame race; the
	 * same flow a Blueprint uses.
	 *
	 * SetParams is the call site's own writer (w21): the family decides which
	 * names it sends, and the writer only writes the names the probe found the
	 * graph declaring. Pitch is carried because §3.1 keeps FootstepPitchJitter on
	 * the component — the design's signature block omits it while its own prose
	 * requires SetPitchMultiplier.
	 *
	 * Voice.Wave is nulled by construction: PumpVoiceLoop guards on
	 * `!Voice.bLooped || !Voice.Wave`, and a MetaSound voice is never looped
	 * through the PCM pump.
	 */
	bool StartMetaSoundOnVoice(FGNDirectorVoice& Voice, USoundBase* Asset, float VolumeDb, float Pitch,
		bool bDry2D, const FVector& WorldLocation, float FalloffCm, EGNVoiceRole Role,
		TFunctionRef<void(UAudioComponent&)> SetParams);

	/**
	 * Writes only the contract names the graph declared.
	 *
	 * Keyed by ASSET NAME, not family: the four per-stinger assets (and the
	 * Footstep/Ambience family assets) are probed separately and can declare
	 * different inputs, so the present-name list of the asset actually being
	 * played is the one that decides what is written.
	 */
	void ApplyMetaSoundParams(UAudioComponent& Component, FName AssetName,
		const FGNMetaSoundParams& Params);

	/** Cached resolution/probe result for one asset name. Plain struct: names
	 *  and flags, no UObject, so it needs no UPROPERTY sweep.
	 *
	 *  bResolveAttempted and bProbed are SEPARATE latches (w21): the load can
	 *  succeed while the probe has not run yet, and a cached negative from either
	 *  step must not re-log. They replace the single w19 bResolved flag, which
	 *  could not express "loaded, not probed". */
	struct FGNMetaSoundAssetState
	{
		bool bResolveAttempted = false;
		bool bProbed = false;
		bool bUsable = false;
		bool bForcedMissing = false;
		TArray<FName> PresentNames;
		TArray<FName> MissingNames;
	};

	/** Kept alive by this UPROPERTY: a LoadObject'd asset referenced only from
	 *  a plain pointer would be collected on the next GC. */
	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<USoundBase>> MetaSoundAssets;

	/** Keyed by asset name, same keys as MetaSoundAssets. */
	TMap<FName, FGNMetaSoundAssetState> MetaSoundAssetStates;

	// --- State ---

	UPROPERTY(Transient)
	TArray<FGNAmbienceChannel> BedChannels;

	UPROPERTY(Transient)
	TArray<FGNDirectorVoice> OneShots;

	/**
	 * The music bus: a crossfade pair, sibling to (not member of) BedChannels.
	 * See the "Music bus" comment above for why it is not a fourth
	 * EGNAmbienceChannel. Uses the same FGNAmbienceChannel struct because the
	 * crossfade shape is identical — the type is a pair of voices, not a channel.
	 */
	UPROPERTY(Transient)
	FGNAmbienceChannel MusicChannel;

	/**
	 * The carousel's own voice (w20): one source, never a ring slot and never a
	 * bed channel. See PlayCarouselCue for why it cannot share either — the ring
	 * steals its oldest slot under load and both existing routes are dry 2D.
	 * Reset by SyncMixWorld on level travel and destroyed by Deinitialize and
	 * HandleWorldCleanup, like every other voice in this class.
	 */
	UPROPERTY(Transient)
	FGNDirectorVoice CarouselVoice;

	/**
	 * Clip id -> decoded PCM. Not a UPROPERTY: raw sample data, not a UObject.
	 *
	 * BOUNDED, not "everything ever played". The generated lane is small enough
	 * to keep (10.8 MB for all 52), but one 60 s music cue is ~34.5 MB once both
	 * its 16-bit Pcm and its float FloatPcm are counted (see MaxMusicCacheMb), so
	 * TrimMusicCache drops the largest unused music clip past that cap.
	 */
	TMap<FName, TSharedPtr<const FGNDirectorClip>> ClipCache;

	/**
	 * The whitelist, two lanes wide. Built in Initialize() from the 52 generated
	 * ids and the 12 music ids in the .cpp and never extended at runtime, so
	 * ResolveClip() can only ever return a clip from Audio/Generated/ or
	 * Audio/Music/. Audio/Voice/ has no lane, which is what keeps the 44 VoxCPM2
	 * voice lines unreachable from this subsystem by construction.
	 *
	 * Value is the clip's looped flag AND its lane.
	 */
	TMap<FName, FGNDKnownClip> KnownClips;

	/**
	 * Surface -> its six variant ids, built once by BuildFootstepTable().
	 * A plain array indexed by static_cast<uint8>(EGNSurface) rather than a
	 * TMap: three contiguous entries do not want a hash, and IsValidIndex is a
	 * cheaper guard against an out-of-range enum than a failed lookup.
	 */
	TArray<TArray<FName>> FootstepVariants;

	/** Set between Initialize() and Deinitialize(); drives IsTickable(). */
	bool bInitialized = false;

	/** False until the first SetThreatState() has actually brought the beds up.
	 *  Reset by SyncMixWorld when the game instance's world changes: this
	 *  subsystem belongs to the GAME INSTANCE and survives a level travel, while
	 *  every component it created belongs to the world that was destroyed. */
	bool bMixStarted = false;

	EGNThreatAudioState ThreatState = EGNThreatAudioState::Wander;

	/**
	 * The world the current mix was built for. Weak, like every other world
	 * reference in this class. When ResolveWorld() returns a different world,
	 * SyncMixWorld forgets every voice and re-arms bMixStarted so the new
	 * night's first SetThreatState actually brings its beds up.
	 */
	TWeakObjectPtr<UWorld> MixWorld;

	/**
	 * The FWorldDelegates::OnWorldCleanup subscription, added in Initialize and
	 * removed in Deinitialize. A delegate that outlived the subsystem would call
	 * into a dead object on the next world teardown.
	 */
	FDelegateHandle WorldCleanupHandle;

	/**
	 * Whether the player is listening (GDD.md:45). Drives the low-pass on the
	 * world and the boost on the antagonist; see SetEarMode.
	 *
	 * A plain member and NOT a UPROPERTY: it is not a bool the designer needs to
	 * see in a details panel — the tuning values it acts on are the UPROPERTYs,
	 * and the mode itself is a runtime input, not content.
	 */
	bool bEarMode = false;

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

	// --- Player footstep cadence state (lane W8-1) ---

	/**
	 * Where the last player step was taken from. The datum the distance cadence
	 * is measured against, and it is primed before it is compared: a director
	 * that starts ticking a night 30 s into it must not fire one enormous step
	 * for all the distance the pawn covered while nobody was listening.
	 */
	FVector LastFootstepProbeLocation = FVector::ZeroVector;

	/**
	 * False until the first observation has been taken. A separate bool rather
	 * than a sentinel location because the pawn's real spawn point can be the
	 * origin, and FVector::ZeroVector cannot double as "not measured" - the same
	 * trap FGNVerbDriverBeatRecord::bHaveFloorZ exists to avoid
	 * (GNVerbDriver.h:927-930), where L_HomeDawn's floor is genuinely at z=0.
	 */
	bool bFootstepCadencePrimed = false;

	/**
	 * The pawn LastFootstepProbeLocation is a location ON.
	 *
	 * THE DIRECTOR SURVIVES A LEVEL TRANSITION, so the datum does not. This is a
	 * UGameInstanceSubsystem precisely so the ambience bed can cross
	 * L_ParkNight -> L_FactoryNight without re-loading 6 MB of PCM, which means
	 * it is still holding a coordinate from the level that just went away. On the
	 * next level the new pawn's location is thousands of centimetres from it, so
	 * the first distance comparison of every level after the first is a phantom
	 * step across the seam - audible, and reported at a wrong distance. Compared
	 * against the pawn it was measured for, this re-primes instead.
	 */
	UPROPERTY(Transient)
	TWeakObjectPtr<AActor> FootstepCadencePawn;

	/** Incremented in EmitPlayerFootsteps, and nowhere else. See the getter. */
	int32 PlayerFootstepCount = 0;

	/** The surface the last PLAYED step used, so the MIXER dump can report it. */
	EGNSurface LastFootstepSurface = EGNSurface::WetConcrete;

	/**
	 * True once EmitPlayerFootsteps has logged that the possessed pawn is not an
	 * AGNCharacter. A latch rather than a per-frame line: without it the log
	 * would carry one identical line per frame for a whole silent night, and a
	 * flood is not evidence.
	 */
	bool bLoggedNonGNCharacterPawn = false;

	/**
	 * Per-instance random stream, following GNThreat.h:302-303 (FRandomStream
	 * RandStream) so the director never perturbs the global FMath::Rand stream
	 * that the AI and the character also draw from. Seeded deterministically:
	 * a PIE audio pass has to be reproducible to debug a machine-gun footstep.
	 */
	FRandomStream RandStream;
};
