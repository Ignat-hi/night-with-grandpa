// Night with Grandpa — channel-count-aware submix fold.
//
// ⛔ STATUS ON THIS PROJECT (2026-12-09) — THIS STAGE NEVER PROCESSES A SAMPLE.
// The engine slaves every submix's width to the endpoint's
// (FMixerSubmix::NumChannels = MixerDevice->GetNumDeviceChannels(),
// AudioMixerSubmix.cpp:473/:487/:1347-1350), and fills each block from that same
// value (InputData.NumChannels = NumChannels; InputData.NumDeviceChannels =
// GetNumDeviceChannels(), :1589-1590; OutputData.NumChannels = NumChannels,
// :1938). So SubmixChannels == DeviceChannels on every block and the channel
// crossover below resolves to a bit-exact copy — the ILD/ITD model, the LFE
// low-pass and the centre correction never execute. This module says that out
// loud instead of implying otherwise: FGNDownmixMatrix::GetStageStatus() names
// the state, DescribeGNSpatialOutputState() prints stage=inert(engine-width),
// and Tests/GNSpatialDownmixTests.cpp pins the predicate over every width.
//
// THE PROJECT'S BINAURAL LAYER IS RESONANCE AUDIO, NOT THIS FILE.
// Config/DefaultEngine.ini:29 sets SpatializationPlugin=Resonance Audio (the
// text here said :24 until 2026-12-10; the ini section shifted and :24 now lands
// on an unrelated line — re-measured, §2.4's pointer rule). The plugin's own
// default is HRTF (ResonanceAudioSpatializationSourceSettings.cpp:22)
// with BINAURAL_HIGH quality (ResonanceAudioSettings.cpp:10), and a packaged log
// confirms it as the live spatializer (_staging/w93_lure_run1.log:1564). Its
// EFFECTIVE quality mode is UNVERIFIED — no log line prints it (audio-chain
// audit V2). This module neither enforces nor violates the 2-channel contract:
// it is a dormant second implementation plus a diagnostic seam, kept because the
// width crossover is the only code in the project that would fold a genuinely
// wider submix, and silently deleting a working seam to make a report quieter is
// not a fix.
//
// WHY THIS FILE EXISTS INSTEAD OF A SubmixEffect
// The task brief specified USubmixEffect + FSubmixEffectKernel with an IsBypass
// and a ProcessAudio override. NONE of those exist in UE 5.9 — re-read against
// E:\fortnite\UE_5.9 on 2026-12-07: I searched the whole engine tree and a bare
// `USubmixEffect` and `FSubmixEffectKernel` have no declaration anywhere, and
// there is no file named SubmixEffect.h at either the AudioMixer or the
// Engine/Sound path. (The real base is Sound/SoundEffectSubmix.h, in
// Runtime/Engine/Classes/Sound — the names are easy to confuse, the files are
// not the same.) Epic replaced the whole architecture. What 5.9 actually has,
// and what this file is built against:
//
//   USoundEffectSubmixPreset   Sound/SoundEffectSubmix.h:25   (MinimalAPI, abstract)
//   FSoundEffectSubmix         Sound/SoundEffectSubmix.h:85   (the kernel base)
//   FSoundEffectSubmix::OnProcessAudio(const FSoundEffectSubmixInputData&,
//                                      FSoundEffectSubmixOutputData&)
//                             Sound/SoundEffectSubmix.h:120  (the only virtual
//                             the mixer calls per block; there is no IsBypass
//                             virtual and ProcessAudio at :130 is NON-virtual)
//   FSoundEffectBase::Update() Sound/SoundEffectBase.h:104 -> SoundEffectBase.cpp:44
//                             pumps OnPresetChanged() on the AUDIO THREAD once
//                             per block, so that is where settings land.
//
// The four properties the brief asked for map onto 5.9 as follows:
//   IsBypass      -> FGNDownmixMatrix::IsBypass(), a plain predicate. 5.9 spells
//                    "bypass" as copy-input-to-output, because the mixer
//                    memcpy's the effect's output back over its input whenever
//                    ProcessAudio returns true (AudioMixerSubmix.cpp:1981) — doing
//                    nothing would NOT pass audio through. FSubmixEffectStereoToQuad
//                    does the same memcpy (SubmixEffectStereoToQuad.cpp:24).
//   ProcessAudio  -> OnProcessAudio, same call, different name.
//   kernel        -> FGNSpatialDownmixKernel : FSoundEffectSubmix.
//   USubmixEffect -> UGNSpatialDownmixEffect : USoundEffectSubmixPreset.
//
// A BUILT-IN DOWNMIX ALREADY EXISTS AND THIS FILE DEFERS TO IT
// Audio::FMixerDevice::Get2DChannelMap (AudioMixerDevice.h:275, AUDIOMIXER_API)
// returns the engine's own output-major gain matrix, fed from a hardcoded
// "Tables based on Ac-3 down-mixing" set (SignalProcessing/Private/ChannelMap.cpp:
//10-11) via Create2DChannelMap (ChannelMap.cpp:400, cache-filled at
//AudioMixerChannelMaps.cpp:116). FMixerSubmix::DownmixBuffer (AudioMixerSubmix.h:
//371) is already built on it. So BuildMatrix calls Get2DChannelMap and copies its
// numbers out rather than reimplementing a downmix — only the two corrections
// below are local, and each is a documented deviation, not a rewrite.
//
//   1. The engine DROPS LFE. ToStereoMatrix (ChannelMap.cpp:26-31) has 0.0f in
//      the LowFrequency column of both rows. This project needs the LFE bus
//      (Grandpa's weight-shift, the factory press) folded at LfeGainDb, default
//      -10 dB, so the column is admitted.
//   2. The engine puts 0.707f on Centre for a stereo fold (ChannelMap.cpp:29-30),
//      i.e. -3.01 dB. The brief requires 0 dB — the centre must not be raised,
//      and it must not be ducked either, because on a 2-speaker rig C is the only
//      carrier of dialogue-range centre content. Restored to unity.
//
// The surrounds are already 0.707f = -3.012 dB, which IS the -3 dB the brief asks
// for, so they are left alone.
//
// WHAT THE EFFECT CANNOT DO, AND WHY THE FOLD IS IN-PLACE
// A submix effect cannot change the buffer width. GenerateEffectChainAudio
// (AudioMixerSubmix.cpp:1929) asserts InAudioBuffer.Num() == OutBuffer.Num()
// (:1931) and memcpy's sizeof(float) * NumSamples (:1981), where
// OutputData.NumChannels is the submix's own width (:1938). Any attempt to emit
// fewer channels trips that checkf. Separately, FMixerSubmix::NumChannels is
// slaved to MixerDevice->GetNumDeviceChannels() (AudioMixerSubmix.cpp:1347-1350,
// :473), so the buffer a submix effect sees is ALREADY the device width. The
// genuine width changes live in FMixerSubmix::DownmixBuffer for AudioBus sends
// (:1901) and audio endpoints (:2165).
// Therefore: the fold here is expressed as a square gain matrix applied in place,
// targeting min(mode width, device width), with the folded-away tail zeroed. The
// channel-crossover rule is exact and real — FSoundEffectSubmixInputData carries
// NumChannels and NumDeviceChannels side by side (SoundEffectSubmix.h:52,:55,
// filled at AudioMixerSubmix.cpp:1589-1590) and they differ whenever the device is
// hot-swapped, when an effect declares GetDesiredInputChannelCountOverride
// (:1952-1957), or in offline/multi-device rendering. A 7.1.4 device
// (NumDeviceChannels >= NumChannels) takes a bit-exact memcpy.
//
// AUTO CANNOT MEAN "HEADPHONES"
// FAudioPlatformDeviceInfo (AudioMixerCore/Public/AudioMixer.h:93) exposes Name,
// DeviceId, NumChannels, NumDirectOutChannels, SampleRate, Format,
// OutputChannelArray and bIsSystemDefault. There is no headphones-vs-speakers
// field, and no engine API surfaces one. Auto therefore resolves on channel count
// only, and HeadphonesBinaural has to be an explicit user choice — claiming
// otherwise would be a silent lie told to the mix.

#pragma once

#include "CoreMinimal.h"
#include "DSP/AlignedBuffer.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Sound/SoundEffectSubmix.h"
#include "Templates/Atomic.h"
#include "GNSpatialDownmix.generated.h"

class USoundSubmix;

/**
 * What the fold should do. Auto is the only value that is not an instruction:
 * it resolves against the device channel count at block time, because the engine
 * cannot tell headphones from speakers (see header).
 */
UENUM(BlueprintType)
enum class EGNOutputMode : uint8
{
	/** Resolve from the device channel count: 2..5 -> StereoSpeakers, 6 -> Surround51, >= 8 -> Surround71. */
	Auto				UMETA(DisplayName = "Auto (from device channels)"),

	/** Copy input to output untouched. Also what a device at least as wide as the submix gets. */
	BypassPassthrough	UMETA(DisplayName = "Bypass / passthrough"),

	/**
	 * Two-point head model: ILD gains + ITD delay + a head-shadow low-pass on the far ear.
	 *
	 * Selecting this on a stereo endpoint changes nothing audible today: the engine
	 * hands the kernel a submix buffer that is already the device width, so the
	 * crossover bypasses before any DSP runs (see the status block at the top). The
	 * mode is kept because the fold is real for a submix that is genuinely wider
	 * than the endpoint.
	 */
	HeadphonesBinaural	UMETA(DisplayName = "Headphones (binaural)"),

	/** Fold to 2 speakers. Surrounds at -3 dB, centre at 0 dB, LFE at LfeGainDb. */
	StereoSpeakers		UMETA(DisplayName = "Stereo speakers"),

	/** Fold to 5.1. The extra back pair is summed into its side speaker. */
	Surround51			UMETA(DisplayName = "5.1 surround"),

	/** 7.1 target. The 8-slot layout has no height channels, so this is identity. */
	Surround71			UMETA(DisplayName = "7.1 surround")
};

/**
 * Why the kernel's DSP branch can or cannot execute for one block. Computed by
 * FGNDownmixMatrix::GetStageStatus and printed by DescribeGNSpatialOutputState
 * as the `stage=` field.
 *
 * This exists because "bypass=YES" was ambiguous: it reads like a mode decision,
 * while the truth on every device this project has measured is that the engine's
 * width contract makes the fold unreachable. The status names the reason.
 */
enum class EGNStageStatus : uint8
{
	/** DeviceChannels < SubmixChannels: the fold actually runs and the DSP advances. */
	Active,

	/** DeviceChannels == SubmixChannels — the engine's own buffer contract (see header). The state on every measured device. */
	InertEngineWidth,

	/** DeviceChannels > SubmixChannels — a wider endpoint than the submix, so the copy is bit-exact by design. */
	InertDeviceWider,

	/** EGNOutputMode::BypassPassthrough — forced copy, whatever the widths are. */
	InertForcedBypass
};

/**
 * What the most recent AttachToMasterSubmix call actually did. Recorded in a
 * static so DescribeGNSpatialOutputState can print the real cause on the
 * caller's own log line.
 *
 * The D3 defect this replaces: AttachToMasterSubmix returned true whenever a
 * world existed, while the engine's AddMasterSubmixEffect / AddSubmixEffect
 * silently no-op when there is no mixer device (AudioMixerBlueprintLibrary.cpp:
 * 125-145 / :174-205). Every PIE log on disk shows the false positive on the
 * same line as `device=2 (fallback)`.
 */
enum class EGNSpatialAttachOutcome : uint8
{
	/** Nothing has called AttachToMasterSubmix in this process. */
	NotAttempted,

	/** The engine accepted the preset: named submix = synchronous chain count > 0; master = queued onto a live mixer device. */
	Attached,

	/** DetachFromMasterSubmix ran last. */
	Detached,

	/** No Game/PIE world could be resolved, so no audio device lookup was possible. */
	RefusedNoWorld,

	/** A world resolved, but no mixer device: the exact case in which the engine's Add* calls do nothing. */
	RefusedNoMixerDevice,

	/** A named submix was given and AddSubmixEffect returned 0 (invalid submix, not running, or no mixer). */
	RefusedNoSubmix
};

/**
 * What the live effect-chain query says, given the last attach outcome and
 * whether a preset of this module is currently on the chain.
 *
 * Pending exists because the master-submix add is QUEUED to the audio render
 * thread (FMixerDevice::AudioRenderThreadCommand, AudioMixerDevice.cpp:2497-2500)
 * and cannot be observed synchronously. Immediately after a successful attach
 * the chain legitimately reads empty for a block or two; reporting that as
 * absent would repeat D3 in the opposite direction.
 */
enum class EGNSpatialChainState : uint8
{
	/** A live preset of this module is on the main submix chain. */
	Present,

	/** The last attach was issued but the queued add has not landed yet. */
	Pending,

	/** No attach was issued, the last one was refused/detached, or it is gone from the chain. */
	Absent
};

/**
 * The gain matrix, the LFE trim and the LFE crossover, as a plain C++ struct of
 * statics — no UObject, no reflection, no editor dependency. Deliberately NOT a
 * USTRUCT: nothing here is content, and a USTRUCT would put an 8x8 float table
 * in the reflection system for no gain.
 *
 * CHANNEL ORDER — explicit, and it is the engine's own order, not an invention.
 * EAudioMixerChannel (AudioMixerCore/Public/AudioMixerChannel.h:14-21) orders a
 * multichannel buffer FrontLeft, FrontRight, FrontCenter, LowFrequency,
 * BackLeft, BackRight, FrontLeftOfCenter, FrontRightOfCenter, which for a 7.1
 * layout is the SMPTE/ITU order the mixer actually uses and is the column order
 * of the engine's own downmix tables (ChannelMap.cpp:28):
 *
 *   0 = L    FrontLeft          4 = Ls   SideLeft / BackLeft 7.1 pair
 *   1 = R    FrontRight         5 = Rs   SideRight / BackRight 7.1 pair
 *   2 = C    FrontCenter        6 = Lb   the extra rear-left speaker
 *   3 = LFE  LowFrequency       7 = Rb   the extra rear-right speaker
 *
 * The engine spells 4/5 "BackLeft/BackRight" and 6/7 "FrontLeftOfCenter/
 * FrontRightOfCenter" (the latter only on non-Windows, ChannelMap.cpp:155-171);
 * they are the same physical slots in an 8-channel 7.1 buffer, and the
 * non-Windows variant of the engine's own table swaps them, which is a known
 * engine quirk. The names used here are the speaker-position names.
 *
 * MATRIX LAYOUT is output-major: OutGains[outChannel][inChannel]. That is
 * EChannelMapOrder::OutputMajorOrder, which the mixer requires of its own
 * channel maps (AudioMixerChannelMaps.cpp:94) and which the static table in
 * ChannelMap.cpp is stored in. Get2DChannelMap itself does NOT hand back that
 * order on its generic path — it returns the compact input-major
 * Block[in*Out+out] (ChannelMap.cpp:228-235), which is also exactly how the
 * engine's own DownmixBuffer reads the gains
 * (BufferVectorOperations.cpp:1101: Gains[In*OutChannels+Out]). So the copy in
 * BuildMatrix transposes once; it is not a straight block copy.
 */
struct FGNDownmixMatrix
{
	/** The engine's own ceiling: ChannelMapMaxNumChannels = 8 (DSP/ChannelMap.h:11). */
	static constexpr int32 MaxChannels = 8;

	/**
	 * Largest entry Get2DChannelMap can return: the generic path emits
	 * NumInputChannels * NumOutputChannels floats input-major (ChannelMap.cpp:227-235)
	 * with both counts capped at 8, so 64. Sized in Init() on the game thread so the
	 * per-block TArray copy inside Get2DChannelMap reuses that allocation instead of
	 * reallocating on the audio thread.
	 */
	static constexpr int32 EngineMapCacheFloats = MaxChannels * MaxChannels;

	// Explicit channel indices, matching the order documented above.
	enum EGNChannelIndex : int32
	{
		ChL = 0,
		ChR = 1,
		ChC = 2,
		ChLFE = 3,
		ChLs = 4,
		ChRs = 5,
		ChLb = 6,
		ChRb = 7
	};

	/** Nominal output width each mode folds to. Headphones and stereo are both 2. */
	static int32 GetModeOutputWidth(EGNOutputMode Mode);

	/** Resolves Auto against a device channel count. Pure — no engine state. */
	static EGNOutputMode ResolveMode(EGNOutputMode Mode, int32 DeviceChannels);

	/**
	 * The channel-crossover rule. False (i.e. actually fold) only when the device
	 * is NARROWER than the submix, so a 7.1.4 device gets a bit-exact memcpy.
	 * BypassPassthrough forces true regardless of width.
	 */
	static bool IsBypass(EGNOutputMode Mode, int32 SubmixChannels, int32 DeviceChannels);

	/**
	 * Why the kernel will or will not process: the structured form of IsBypass,
	 * so one rule feeds both the decision and the diagnostic. Pure; no engine state.
	 *
	 * IsBypass(...) == (GetStageStatus(...) != EGNStageStatus::Active) holds for
	 * every input, and Tests/GNSpatialDownmixTests.cpp asserts exactly that.
	 */
	static EGNStageStatus GetStageStatus(EGNOutputMode Mode, int32 SubmixChannels, int32 DeviceChannels);

	/** Greppable name for the status: `active`, `inert(engine-width)`, `inert(device-wider)`, `inert(forced-bypass)`. */
	static const TCHAR* GetStageStatusName(EGNStageStatus Status);

	/**
	 * Builds the output-major gain matrix for InChannels -> OutChannels.
	 *
	 * Geometry is taken from the engine: Audio::FMixerDevice::Get2DChannelMap
	 * (AudioMixerDevice.h:275) and copied out. The two local corrections are the
	 * centre restored to unity and the LFE column admitted, both only when folding
	 * to 2, and both documented in the header.
	 *
	 * OutChannels is clamped to [1, MaxChannels] and InChannels likewise. An
	 * OutChannels >= InChannels request returns identity, which is the correct
	 * answer for an upmix request and is also the shape the surround modes need.
	 *
	 * HeadphonesBinaural additionally replaces the per-pair gains with a
	 * power-preserving ILD split. The ITD half of the model is NOT in the matrix —
	 * a matrix cannot express a delay — and lives in the kernel's delay lines.
	 *
	 * @param Scratch  optional pre-sized storage for the engine map lookup. The
	 *        kernel passes a buffer it sized once on the game thread, which is what
	 *        keeps this allocation-free when it runs on the audio thread. Omit it
	 *        and the call is still correct, just not realtime-safe.
	 */
	static void BuildMatrix(int32 InChannels, int32 OutChannels, EGNOutputMode Mode, float OutGains[MaxChannels][MaxChannels], Audio::FAlignedFloatBuffer* Scratch = nullptr);

	/** LFE trim, in dB, applied when the LFE channel is folded into mains. Default -10. */
	static float GetLfeGainDb();
	static void SetLfeGainDb(float InDb);

	/** LFE low-pass corner, in Hz. Default 120. */
	static float GetCrossoverHz();
	static void SetCrossoverHz(float InHz);

	/**
	 * Broadband ILD at hard lateral, in dB. Default 9.
	 *
	 * Lives here, and not only on the settings struct, because BuildMatrix is a
	 * static with a fixed signature that has nowhere to receive it. The library
	 * owns it alongside the mode and the two trims, so there is still exactly one
	 * writer for all four.
	 */
	static float GetIldDb();
	static void SetIldDb(float InDb);

	/** Bumped by every Set* so a kernel can tell it must re-read. */
	static uint32 GetRevision();
};

/**
 * The DSP the matrix cannot carry: the LFE one-pole, the far-ear head-shadow
 * one-pole, and the far-ear ITD delay line.
 *
 * DETERMINISTIC BY CONSTRUCTION. No FMath::Rand, no random phase, no
 * allocation: every buffer below is a fixed-size member, and the only state that
 * crosses a block boundary is filter memory and ring position, so the same input
 * frames produce the same output samples on every run.
 */
struct FGNSpatialDspState
{
	/** Power of two so the ring index is a mask, not a modulo. 256 covers a
	 *  1.33 ms delay at 192 kHz, i.e. the 0.7 ms HardMaxItdSeconds with headroom. */
	static constexpr int32 DelayRingSize = 256;
	static constexpr int32 DelayRingMask = DelayRingSize - 1;

	/** One ring + one low-pass per source-bearing pair (L/R, Ls/Rs, Lb/Rb). */
	static constexpr int32 NumPairs = 3;

	/**
	 * Far-ear ITD ring, PER EAR. A pair contributes to BOTH outputs — the left
	 * channel feeds the right ear through its far gain and vice versa — so one
	 * ring shared by both legs would advance one write cursor per call and
	 * interleave two independent delay lines into the same history. Ear 0 is the
	 * left output, ear 1 the right.
	 */
	float DelayRing[NumPairs][2][DelayRingSize] = {};
	int32 DelayWrite[NumPairs][2] = {};

	/** Far-ear head-shadow low-pass state, per pair AND per ear. */
	float FarShelfState[NumPairs][2] = {};

	/** LFE path low-pass state. */
	float LfeState = 0.0f;

	inline void Reset()
	{
		for (int32 Pair = 0; Pair < NumPairs; ++Pair)
		{
			for (int32 Ear = 0; Ear < 2; ++Ear)
			{
				for (int32 i = 0; i < DelayRingSize; ++i)
				{
					DelayRing[Pair][Ear][i] = 0.0f;
				}
				DelayWrite[Pair][Ear] = 0;
				FarShelfState[Pair][Ear] = 0.0f;
			}
		}
		LfeState = 0.0f;
	}

	/**
	 * Fractional delay by linear interpolation on one ear's ring.
	 * DelaySamples must already be in [0, DelayRingSize - 2].
	 *
	 * The write happens AFTER the read, so at the moment of the read the slot at
	 * DelayWrite is the one not yet written this frame — the oldest sample, not
	 * the newest. A delay of exactly 0 is therefore special-cased to the current
	 * input; without it the model would return a sample DelayRingSize old (the
	 * ring's whole history) at zero ITD, which is a 5.3 ms echo at 48 kHz.
	 * Total delay is floor(d) + frac samples.
	 */
	inline float Delayed(int32 Pair, int32 Ear, float In, float DelaySamples)
	{
		const int32 Whole = FMath::Clamp(FMath::FloorToInt(DelaySamples), 0, DelayRingSize - 2);
		const float Frac = FMath::Clamp(DelaySamples - static_cast<float>(Whole), 0.0f, 1.0f);

		const int32 Write = DelayWrite[Pair][Ear];
		const int32 Read = (Write - Whole) & DelayRingMask;
		const float Newer = (Whole == 0) ? In : DelayRing[Pair][Ear][Read];
		const float Older = DelayRing[Pair][Ear][(Read - 1) & DelayRingMask];

		DelayRing[Pair][Ear][Write] = In;
		DelayWrite[Pair][Ear] = (Write + 1) & DelayRingMask;

		return Newer + (Older - Newer) * Frac;
	}

	/**
	 * One-pole low-pass, y[n] = y[n-1] + A*(x[n] - y[n-1]) with
	 * A = 1 - exp(-2*pi*CutoffHz / SampleRate).
	 *
	 * The coefficient is the standard one-pole alpha, and with it the -3 dB point
	 * is CutoffHz to within 0.07 % at 120 Hz / 48 kHz and 0.15 % at 1600 Hz /
	 * 48 kHz. The complementary form exp(-...) is a pole near zero, i.e. a
	 * pass-through, and is what this file used to compute.
	 */
	inline float LowPass(float& State, float In, float Coefficient) const
	{
		State += Coefficient * (In - State);
		return State;
	}
};

/** Designer-facing settings. Mirrored onto the audio thread through OnPresetChanged. */
USTRUCT(BlueprintType)
struct FGNSpatialDownmixSettings
{
	GENERATED_BODY()

	/** See EGNOutputMode. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix")
	EGNOutputMode Mode = EGNOutputMode::Auto;

	/** LFE trim in dB when the LFE channel is folded into mains. -10 keeps it as rumble, not as boom. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix", meta = (ClampMin = "-30.0", ClampMax = "0.0"))
	float LfeGainDb = -10.0f;

	/** LFE low-pass corner in Hz. 120 is the conventional LFE band limit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix", meta = (ClampMin = "20.0", ClampMax = "500.0"))
	float LfeCrossoverHz = 120.0f;

	/**
	 * Broadband ILD at hard lateral, in dB. 9 dB is the measured differential
	 * for a human head near 90 degrees azimuth, and it is scaled by each pair's
	 * lateral component rather than applied flat, so a rear speaker is less
	 * lateralised than the front one.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix", meta = (ClampMin = "0.0", ClampMax = "24.0"))
	float BinauralIldDb = 9.0f;

	/**
	 * Far-ear head-shadow corner in Hz, implemented as a one-pole low-pass on the
	 * far ear only. 1600 Hz sits where the head's shadow starts acting on speech
	 * range content while leaving the low end of the far ear intact, which is what
	 * keeps a rear source audible as a rear source rather than as a quiet front one.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix", meta = (ClampMin = "400.0", ClampMax = "8000.0"))
	float HeadShadowCutoffHz = 1600.0f;
};

/**
 * The audio-thread kernel. One instance per attached preset.
 *
 * Overrides exactly the two virtuals that exist and are needed: OnProcessAudio
 * (the per-block work) and OnPresetChanged (the audio-thread settings hook, driven
 * by FSoundEffectBase::Update at SoundEffectBase.cpp:50). Init is the third
 * override and exists purely to capture the sample rate, which arrives there and
 * nowhere else on the audio thread (FSoundEffectSubmixInitData::SampleRate,
 * SoundEffectSubmix.h:38).
 */
class GRANDPANIGHT_API FGNSpatialDownmixKernel : public FSoundEffectSubmix
{
public:
	//~ Begin FSoundEffectSubmix
	virtual void Init(const FSoundEffectSubmixInitData& InData) override;
	virtual void OnProcessAudio(const FSoundEffectSubmixInputData& InData, FSoundEffectSubmixOutputData& OutData) override;
	//~ End FSoundEffectSubmix

	//~ Begin FSoundEffectBase
	virtual void OnPresetChanged() override;
	//~ End FSoundEffectBase

	/** GetDryLevel() is deliberately NOT overridden: the default 0.0f (SoundEffectSubmix.h:125) means the mixer adds no dry signal back, which is what a fold needs — the effect output replaces the input wholesale. */

private:
	/** Rebuilds the matrix and the coefficients when the width or the settings moved. */
	void EnsureConfiguration(int32 SubmixChannels, int32 DeviceChannels);

	/** Copies InData.AudioBuffer to OutData.AudioBuffer untouched. The 5.9 spelling of "bypass". */
	static void PassThrough(const float* RESTRICT In, float* RESTRICT Out, int32 NumSamples);

	FGNSpatialDownmixSettings CurrentSettings;

	FGNSpatialDspState Dsp;

	/** Output-major, [outChannel][inChannel]. Rebuilt only on a configuration change. */
	float Gains[FGNDownmixMatrix::MaxChannels][FGNDownmixMatrix::MaxChannels] = {};

	/**
	 * The engine's map scratch. Sized ONCE in Init(), which the engine documents
	 * as game thread (SoundEffectSubmix.h:153), so the per-block Get2DChannelMap
	 * call reuses this allocation and the audio thread never allocates.
	 * Audio-thread only after Init.
	 */
	Audio::FAlignedFloatBuffer EngineMap;

	/** What CachedOutChannels was resolved from, so the binaural branch agrees with it. */
	EGNOutputMode CachedMode = EGNOutputMode::Auto;

	/** One-pole coefficients derived from the settings and the device sample rate. */
	float LfeCoefficient = 0.0f;
	float ShelfCoefficient = 0.0f;

	/** Per-pair far-ear ITD in samples, derived from the head model and the sample rate. */
	float PairItdSamples[FGNSpatialDspState::NumPairs] = {};

	float SampleRate = 48000.0f;

	/** What the cached Gains were built for, so a channel-count change forces a rebuild. */
	int32 CachedSubmixChannels = 0;
	int32 CachedDeviceChannels = 0;
	int32 CachedOutChannels = 0;
	uint32 CachedRevision = 0;
};

/**
 * The UObject the mixer instantiates a kernel from.
 *
 * The boilerplate the engine's EFFECT_PRESET_METHODS macro (SoundEffectBase.h:34-87)
 * would generate is written out by hand here, because that macro hardcodes the
 * class name to UGNSpatialDownmix<Effect>Preset (SoundEffectBase.h:26-28) and the
 * required type is UGNSpatialDownmixEffect. The four virtuals it satisfies are
 * the same four: CanFilter, GetSupportedClass, CreateNewEffect, CreateNewPreset,
 * plus the pure-virtual Init (all declared in SoundEffectPreset.h:32-38).
 */
UCLASS(config = Engine, hidecategories = Object, editinlinenew, BlueprintType)
class GRANDPANIGHT_API UGNSpatialDownmixEffect : public USoundEffectSubmixPreset
{
	GENERATED_BODY()

public:
	/** Editor-facing settings. The audio thread never reads this directly; it reads SettingsCopy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "GNSpatialDownmix", meta = (ShowOnlyInnerProperties))
	FGNSpatialDownmixSettings Settings;

	/** Writes runtime settings without marking the asset dirty, then pushes to the audio thread. */
	UFUNCTION(BlueprintCallable, Category = "Audio|Effects|GNSpatialDownmix")
	void SetDynamicSettings(const FGNSpatialDownmixSettings& InSettings);

	//~ Begin USoundEffectPreset
	virtual bool CanFilter() const override { return false; }
	virtual bool HasAssetActions() const override { return true; }
	virtual FText GetAssetActionName() const override { return FText::FromString(TEXT("GNSpatialDownmix")); }
	virtual UClass* GetSupportedClass() const override { return UGNSpatialDownmixEffect::StaticClass(); }
	virtual FSoundEffectBase* CreateNewEffect() const override { return new FGNSpatialDownmixKernel; }
	virtual USoundEffectPreset* CreateNewPreset(UObject* InParent, FName Name, EObjectFlags Flags) const override;
	virtual void Init() override;
	//~ End USoundEffectPreset

	/** Locked copy the audio thread reads in OnPresetChanged. */
	FGNSpatialDownmixSettings GetSettingsCopy() const;

private:
	mutable FCriticalSection SettingsCritSect;
	FGNSpatialDownmixSettings SettingsCopy;
};

/**
 * The only door to this module from Blueprint or from a settings menu.
 *
 * Every function is a static, so there is no instance to place in a level and no
 * subsystem to tick.
 */
UCLASS()
class GRANDPANIGHT_API UGNSpatialDownmixLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Selects the fold. Also writes the mode and the two trims into every
	 * UGNSpatialDownmixEffect that is already live, so a mid-game change takes
	 * effect on the next audio block rather than at the next level load.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|GNSpatialDownmix")
	static void SetGNSpatialOutputMode(EGNOutputMode Mode);

	/** The mode as last set, including Auto. Does not report what Auto resolved to. */
	UFUNCTION(BlueprintPure, Category = "Audio|GNSpatialDownmix")
	static EGNOutputMode GetGNSpatialOutputMode();

	/**
	 * The mixer's real device channel count: FMixerDevice::GetNumDeviceChannels
	 * (AudioMixerDevice.h:260), i.e. PlatformInfo.NumChannels.
	 *
	 * ⛔ NOT FAudioDevice::GetMaxChannels. That function (AudioDevice.h:655) is the
	 * concurrent-VOICE cap that AudioMaxChannels feeds — it reads 32 on this
	 * project — and using it here made the diagnostic claim a 32-channel device on
	 * a stereo endpoint and turned every bypass verdict into a false "no" (the
	 * history is written out in QueryDeviceChannelCount in the .cpp). The two
	 * numbers are different quantities and only one of them is a speaker count.
	 *
	 * RETURNS 2 WHEN THE ENGINE CANNOT REPORT IT — with no game/PIE world, no audio
	 * device, or no mixer device (before the device exists, or where audio is not
	 * initialised). 2 is the safe direction: it makes the module fold rather than
	 * pass through, and a wrong fold is inaudible in shape while a wrongly-bypassed
	 * fold would not run at all. The value is never assumed to be 2 on the happy
	 * path; DescribeGNSpatialOutputState reports whether it is a real reading or
	 * this fallback.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|GNSpatialDownmix")
	static int32 GetGNActiveDeviceChannelCount();

	/**
	 * Attaches this module's effect to a submix, or to the master submix when
	 * Submix is null.
	 *
	 * The brief's parameter was USoundMix*. That cannot work in 5.9 and is not a
	 * near miss: USoundMix (Sound/SoundMix.h:170) holds sound-class adjusters, EQ
	 * and mix level only — it has no submix and no effect chain, so a USoundMix*
	 * here would be a parameter that does nothing. The real 5.9 API is a pair of
	 * UAudioMixerBlueprintLibrary functions, AddMasterSubmixEffect
	 * (AudioMixerBlueprintLibrary.h:228) and AddSubmixEffect (:240), which take a
	 * USoundSubmix, and that is what this takes.
	 *
	 * THE RETURN VALUE IS A MEASURED CLAIM, NOT AN INTENT (D3). It is true only
	 * when the engine accepted the preset: for a named submix that is
	 * AddSubmixEffect's synchronous chain count > 0, for the master submix it
	 * means the add was queued onto a LIVE mixer device — the exact lookup
	 * (FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext) that the
	 * engine's own Add* calls use as their only gate, and without which they
	 * silently do nothing. False comes with a recorded cause
	 * (GetLastAttachOutcome) that DescribeGNSpatialOutputState prints.
	 *
	 * Idempotent in the sense that matters: attaching twice puts two identical
	 * kernels on the chain, so the intended call is once at startup.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio|GNSpatialDownmix")
	static bool AttachToMasterSubmix(USoundSubmix* Submix);

	/** Detaches every instance of this module's effect from the given submix, or from the master. */
	UFUNCTION(BlueprintCallable, Category = "Audio|GNSpatialDownmix")
	static void DetachFromMasterSubmix(USoundSubmix* Submix);

	/**
	 * The attach verdict as a pure function, so the headless suite can drive every
	 * branch the engine can present without an audio device.
	 *
	 * Rules, in order: no world -> RefusedNoWorld; world but no mixer device ->
	 * RefusedNoMixerDevice; a named submix whose AddSubmixEffect returned <= 0 ->
	 * RefusedNoSubmix; otherwise Attached. The master path passes
	 * bNamedSubmix=false and its return count is ignored.
	 */
	static EGNSpatialAttachOutcome ResolveAttachOutcome(bool bWorldResolved, bool bMixerDevicePresent, bool bNamedSubmix, int32 AddSubmixReturnCount);

	/** Greppable name: `attached`, `detached`, `not-attempted`, `refused(no-world)`, `refused(no-mixer-device)`, `refused(no-submix)`. */
	static const TCHAR* AttachOutcomeName(EGNSpatialAttachOutcome Outcome);

	/** The chain-state rule as a pure function: present wins; else a queued attach is pending; else absent. */
	static EGNSpatialChainState ResolveChainState(EGNSpatialAttachOutcome LastOutcome, bool bPresentInChain);

	/** Greppable name: `present`, `pending`, `absent`. */
	static const TCHAR* ChainStateName(EGNSpatialChainState State);

	/** What the last attach attempt did. Never throws; safe before any attach. */
	static EGNSpatialAttachOutcome GetLastAttachOutcome();

	/**
	 * Live effect-chain query: is a preset of this module currently on the main
	 * submix chain?
	 *
	 * It asks the engine for the chain it is actually playing
	 * (FMixerSubmix::GetCurrentEffectChainPresets, AudioMixerSubmix.cpp:2228)
	 * rather than trusting this module's own bookkeeping. Game thread only; the
	 * engine checks that and this returns false off it.
	 *
	 * ⚠ A master-submix add is queued to the audio render thread, so immediately
	 * after a successful AttachToMasterSubmix this can read false for a block or
	 * two. False at that instant means "not landed yet", not "refused" — the
	 * refusal cause is GetLastAttachOutcome, and DescribeGNSpatialOutputState
	 * reports the difference as `chain=pending`.
	 */
	static bool IsGNSpatialStageAttached();

	/**
	 * One greppable line for the on-screen debug overlay, containing the mode, the
	 * resolved mode, the real device width, the fold target, the bypass verdict,
	 * the STAGE STATUS (`stage=inert(engine-width)` on this project's hardware),
	 * the last attach verdict and why (`attach=refused(no-mixer-device)`), the
	 * live chain state (`chain=present|pending|absent`) and the owner of the
	 * binaural layer (`hrtf=ResonanceAudio(config)`). Written so a screenshot of
	 * it is the whole diagnosis.
	 *
	 * Game thread preferred: the chain field uses the engine's game-thread chain
	 * query and degrades to `absent` if called elsewhere.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio|GNSpatialDownmix")
	static FString DescribeGNSpatialOutputState();
};
