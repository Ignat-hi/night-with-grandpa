// Night with Grandpa — channel-count-aware submix fold. See GNSpatialDownmix.h for
// the UE 5.9 API mapping (USubmixEffect and FSubmixEffectKernel do not exist in
// 5.9 — re-read against E:\fortnite\UE_5.9 on 2026-12-07) and for why the gain
// matrix defers to the engine's own Ac-3 downmix tables instead of reimplementing
// one.

#include "GNSpatialDownmix.h"

#include "AudioDevice.h"
#include "AudioDeviceManager.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioMixerDevice.h"
#include "AudioMixerSubmix.h"
#include "DSP/Dsp.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GNLog.h"
#include "HAL/Platform.h"
#include "Math/UnrealMathUtility.h"
#include "Sound/SoundSubmix.h"
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage()) at :846
#include "UObject/UObjectIterator.h"

namespace GNPrivate
{
	// --- Head model (two-point / Woodworth) ---------------------------------
	// Two-point simplification: ITD(theta) = (a / c) * sin(theta), maximum a/c at
	// hard lateral, with a the ear-to-axis half distance and c the speed of sound.
	//
	// a = 0.0875 m. That is the standard Woodworth head radius used throughout the
	// spatial-audio literature, and it is the EAR-TO-EAR half distance: the same
	// sources quote an adult interaural distance of ~17-18 cm, so 8.75 cm is
	// exactly half of that. An earlier draft of this file used 0.12 m, which is
	// NOT a head measurement - it overstates the model maximum by 37 percent and
	// made the hard clamp below appear to be load-bearing when it is not.
	//
	//     a / c = 0.0875 / 343 = 2.55102e-4 s = 0.2551 ms   at hard lateral
	//
	// Full Woodworth is ITD = (a/c) * (theta + sin(theta)), which reaches
	// 6.56e-4 s = 0.656 ms at 90 degrees - the ~690 us ceiling usually quoted for
	// a human head. Both forms therefore sit UNDER the 0.7 ms clamp, so
	// HardMaxItdSeconds is a ceiling and not an operating point, which is the
	// correct relationship: no natural source should ever be delayed by the full
	// interaural maximum, because that only occurs on the median plane's mirror.
	constexpr float SpeedOfSoundMetersPerSecond = 343.0f;
	constexpr float InterauralHalfWidthMeters = 0.0875f;
	constexpr float HardMaxItdSeconds = 0.0007f;

	constexpr float DefaultLfeGainDb = -10.0f;
	constexpr float DefaultCrossoverHz = 120.0f;
	constexpr float DefaultIldDb = 9.0f;

	/** One source-bearing channel pair and how lateral it sits. */
	struct FGNPairRoute
	{
		int32 LeftChannel;
		int32 RightChannel;
		/** sin() of the azimuth off the front axis: 1 = hard lateral, 0 = on-axis. */
		float Lateral;
	};

	// The value is the SINE of the azimuth off the front axis, not the azimuth in
	// degrees: L/R hard lateral sin(90 deg) = 1, Ls/Rs rear-side sin(135 deg) =
	// 0.70710678, Lb/Rb rear-back sin(150 deg) = 0.5. This line used to label the
	// L/R pair "180 deg", whose sine is 0 (the rear) — the opposite of the hard
	// lateral the struct means.
	constexpr FGNPairRoute PairRoutes[FGNSpatialDspState::NumPairs] =
	{
		{ FGNDownmixMatrix::ChL,  FGNDownmixMatrix::ChR,  1.0f },
		{ FGNDownmixMatrix::ChLs, FGNDownmixMatrix::ChRs, 0.70710678f },
		{ FGNDownmixMatrix::ChLb, FGNDownmixMatrix::ChRb, 0.5f }
	};

	/**
	 * One writer for the four tunables, all of them reachable from the game thread
	 * and read from the audio thread. TAtomic (Core/Public/Templates/Atomic.h:537)
	 * rather than plain statics: OnPresetChanged runs on the audio thread and the
	 * library setters run on the game thread, so these are genuinely concurrent.
	 */
	TAtomic<uint8> GOutputMode{ static_cast<uint8>(EGNOutputMode::Auto) };
	TAtomic<float> GLfeGainDb{ DefaultLfeGainDb };
	TAtomic<float> GCrossoverHz{ DefaultCrossoverHz };
	TAtomic<float> GIldDb{ DefaultIldDb };
	TAtomic<uint32> GRevision{ 0 };

	/** The last AttachToMasterSubmix verdict, so the caller's log line and the debug
	 *  overlay can print what actually happened instead of re-deriving it. */
	TAtomic<uint8> GLastAttachOutcome{ static_cast<uint8>(EGNSpatialAttachOutcome::NotAttempted) };

	EGNSpatialAttachOutcome LoadAttachOutcome()
	{
		return static_cast<EGNSpatialAttachOutcome>(GLastAttachOutcome.Load());
	}

	void RecordAttachOutcome(EGNSpatialAttachOutcome Outcome)
	{
		GLastAttachOutcome.Store(static_cast<uint8>(Outcome));
	}

	EGNOutputMode LoadMode()
	{
		return static_cast<EGNOutputMode>(GOutputMode.Load());
	}

	void BumpRevision()
	{
		GRevision.Store(GRevision.Load() + 1u);
	}

	/**
	 * Power-preserving ILD split for one pair.
	 *
	 * The differential is IldDb scaled by the pair's lateral component, so a rear
	 * speaker is less lateralised than a front one. The two gains are then solved
	 * so the differential is exactly IldDb AND the pair's power is preserved:
	 * with r = 10^(Ild/20), gNear = r/sqrt(r^2+1) and gFar = 1/sqrt(r^2+1), so
	 * gNear/gFar = r exactly and gNear^2 + gFar^2 = 1 exactly. Without the
	 * normalisation a 9 dB ILD would also be a level change, and the fold would
	 * pump the level of every source that moved.
	 */
	void SolveIldPair(float Lateral, float IldDb, float& OutNear, float& OutFar)
	{
		const float Ratio = FMath::Pow(10.0f, (IldDb * Lateral) / 20.0f);
		const float Norm = FMath::InvSqrt(Ratio * Ratio + 1.0f);
		OutNear = Ratio * Norm;
		OutFar = Norm;
	}

	/** One-pole alpha, A = 1 - exp(-2*pi*CutoffHz / SampleRate). The -3 dB
	 *  point of the resulting filter is CutoffHz to within 0.07 % at 120 Hz /
	 *  48 kHz and 0.15 % at 1600 Hz / 48 kHz, so naming the corner as the -3 dB
	 *  frequency is honest at every frequency this module uses. */
	float OnePoleCoefficient(float CutoffHz, float InSampleRate)
	{
		return 1.0f - FMath::Exp(-2.0f * UE_PI * CutoffHz / InSampleRate);
	}

	/** A short, reflection-free name for the debug string. */
	const TCHAR* ModeName(EGNOutputMode Mode)
	{
		switch (Mode)
		{
		case EGNOutputMode::Auto:                return TEXT("Auto");
		case EGNOutputMode::BypassPassthrough:  return TEXT("BypassPassthrough");
		case EGNOutputMode::HeadphonesBinaural: return TEXT("HeadphonesBinaural");
		case EGNOutputMode::StereoSpeakers:      return TEXT("StereoSpeakers");
		case EGNOutputMode::Surround51:          return TEXT("Surround51");
		case EGNOutputMode::Surround71:          return TEXT("Surround71");
		}
		return TEXT("Unknown");
	}
}

// --- FGNDownmixMatrix ---------------------------------------------------------

int32 FGNDownmixMatrix::GetModeOutputWidth(EGNOutputMode Mode)
{
	switch (Mode)
	{
	case EGNOutputMode::HeadphonesBinaural:
	case EGNOutputMode::StereoSpeakers:
		return 2;
	case EGNOutputMode::Surround51:
		return 6;
	case EGNOutputMode::BypassPassthrough:
	case EGNOutputMode::Surround71:
		break;
	case EGNOutputMode::Auto:
		// Auto is never seen here: callers resolve it first. Treated as the widest
		// layout so an unresolved value can never fold audio away by accident.
		break;
	}
	return MaxChannels;
}

EGNOutputMode FGNDownmixMatrix::ResolveMode(EGNOutputMode Mode, int32 DeviceChannels)
{
	if (Mode != EGNOutputMode::Auto)
	{
		return Mode;
	}

	// Channel count is the ONLY signal available: FAudioPlatformDeviceInfo
	// (AudioMixerCore/Public/AudioMixer.h:93) has no headphones flag and the engine
	// exposes none, so Auto must not claim to detect a headphone jack.
	if (DeviceChannels <= 5)
	{
		return EGNOutputMode::StereoSpeakers;
	}
	if (DeviceChannels <= 7)
	{
		return EGNOutputMode::Surround51;
	}
	return EGNOutputMode::Surround71;
}

EGNStageStatus FGNDownmixMatrix::GetStageStatus(EGNOutputMode Mode, int32 SubmixChannels, int32 DeviceChannels)
{
	// THE CHANNEL CROSSOVER. Active — i.e. the DSP actually folds — only when the
	// device is strictly narrower than the submix. A 7.1.4 device therefore takes
	// a bit-exact copy and the kernel's DSP state is never even advanced.
	//
	// ⚠ THIS IS THE RULE THAT MAKES THE WHOLE STAGE A NO-OP ON THIS PROJECT'S
	// HARDWARE. The engine slaves the submix width to the device width
	// (FMixerSubmix::NumChannels = MixerDevice->GetNumDeviceChannels(),
	// AudioMixerSubmix.cpp:473/:487/:1347-1350), and fills the block from that
	// same value (:1589-1590, :1938), so SubmixChannels == DeviceChannels on every
	// block: InertEngineWidth. The stage is documented and TESTED as dormant
	// (Tests/GNSpatialDownmixTests.cpp) rather than silently pretending. The two
	// ways out, if the owner ever wants the fold audible: (a) delete the channel
	// crossover and always process (removes the "bit-exact on a wide device"
	// property), or (b) force the submix to a fixed 8 channels independent of the
	// endpoint (needs a submix asset / engine setting, and makes NumChannels !=
	// NumDeviceChannels). Neither is taken here; both are product decisions.
	if (Mode == EGNOutputMode::BypassPassthrough)
	{
		return EGNStageStatus::InertForcedBypass;
	}
	if (DeviceChannels > SubmixChannels)
	{
		return EGNStageStatus::InertDeviceWider;
	}
	if (DeviceChannels == SubmixChannels)
	{
		return EGNStageStatus::InertEngineWidth;
	}
	return EGNStageStatus::Active;
}

bool FGNDownmixMatrix::IsBypass(EGNOutputMode Mode, int32 SubmixChannels, int32 DeviceChannels)
{
	// One rule, two spellings: the kernel branches on the boolean, the diagnostic
	// prints the reason. Expressed from GetStageStatus so they cannot drift.
	return GetStageStatus(Mode, SubmixChannels, DeviceChannels) != EGNStageStatus::Active;
}

const TCHAR* FGNDownmixMatrix::GetStageStatusName(EGNStageStatus Status)
{
	switch (Status)
	{
	case EGNStageStatus::Active:            return TEXT("active");
	case EGNStageStatus::InertEngineWidth:  return TEXT("inert(engine-width)");
	case EGNStageStatus::InertDeviceWider:  return TEXT("inert(device-wider)");
	case EGNStageStatus::InertForcedBypass: return TEXT("inert(forced-bypass)");
	}
	return TEXT("unknown");
}

void FGNDownmixMatrix::BuildMatrix(int32 InChannels, int32 OutChannels, EGNOutputMode Mode, float OutGains[MaxChannels][MaxChannels], Audio::FAlignedFloatBuffer* Scratch)
{
	FMemory::Memzero(OutGains, sizeof(float) * MaxChannels * MaxChannels);

	const int32 In = FMath::Clamp(InChannels, 1, MaxChannels);
	const int32 Out = FMath::Clamp(OutChannels, 1, MaxChannels);

	// --- DEFER TO THE ENGINE'S OWN DOWNMIX ---------------------------------
	// Audio::FMixerDevice::Get2DChannelMap (AudioMixerDevice.h:275, AUDIOMIXER_API
	// so it links through this module's existing AudioMixer dependency) is the
	// public door onto the hardcoded "Tables based on Ac-3 down-mixing" in
	// SignalProcessing/Private/ChannelMap.cpp:10-11. It is the same table
	// FMixerSubmix::DownmixBuffer (AudioMixerSubmix.h:371) and the mixer's own
	// source/bus/endpoint paths use (AudioMixerChannelMaps.cpp:37).
	//
	// LAYOUT. The cache is a TArray<TArray<float>> (AudioMixerChannelMaps.cpp:12)
	// and Get2DChannelMap COPIES the one entry for the requested config (:73), so the
	// result begins at index 0 — there is no cache offset to skip. On the generic
	// path the entry is the COMPACT, INPUT-MAJOR Block[in * Out + out] with a length
	// of In*Out, not output-major over a stride of 8. The producer is
	// Create2DGenericInputChannelMap (ChannelMap.cpp:228-235), which appends
	// Matrix[out * 8 + in] inside an input-outer / output-inner loop; the
	// OutputMajorOrder its caller requested is then a no-op, because the transpose
	// only runs for InputMajorOrder (:427-430). The engine's own consumer proves the
	// order: DownmixBuffer reads Gains[in * NumDestinationChannels + out]
	// (BufferVectorOperations.cpp:1101). So the copy below transposes explicitly.
	//
	// WIDTHS THAT ARE NOT THE GENERIC PATH. Create2DChannelMap (ChannelMap.cpp:412-423)
	// special-cases 1 and 4 input channels and NEITHER result can be read with the
	// indexing above: the mono path emits exactly Out values (:257, :263) and the
	// quad path emits 4*Out values in INPUT-major order (:319-357). So 1 and 4 input
	// channels are excluded here and take the identity fallback — which is also the
	// right answer, because a 1- or 4-channel input is an UPMIX request rather than a
	// fold.
	//
	// The block is still VALIDATED before it is trusted, because the layout above is
	// read out of engine internals rather than off a header contract. Better a
	// documented degradation to identity than a silent wrong matrix.
	const bool bGenericPath = (In != 1 && In != 4);

	// The scratch is the caller's when it passed one. A local here would allocate,
	// which is why the kernel hands in a buffer it already sized on the game thread.
	Audio::FAlignedFloatBuffer LocalScratch;
	Audio::FAlignedFloatBuffer& EngineMap = (Scratch != nullptr) ? *Scratch : LocalScratch;

	const float* Block = nullptr;
	if (bGenericPath)
	{
		Audio::FMixerDevice::Get2DChannelMap(false, In, Out, false, EngineMap);
		if (EngineMap.Num() >= In * Out)
		{
			Block = EngineMap.GetData();
		}
	}

	bool bUseEngineMap = (Block != nullptr);
	if (bUseEngineMap)
	{
		float Sum = 0.0f;
		for (int32 o = 0; o < Out && bUseEngineMap; ++o)
		{
			for (int32 i = 0; i < In; ++i)
			{
				const float Gain = Block[i * Out + o];
				// A downmix gain is never above unity. An all-zero entry is
				// Get2DChannelMap's own unsupported-configuration fallback
				// (AudioMixerChannelMaps.cpp:46), caught by the sum test below.
				if (!FMath::IsFinite(Gain) || Gain > 1.0f + 1.0e-3f)
				{
					bUseEngineMap = false;
					break;
				}
				Sum += Gain;
			}
		}
		bUseEngineMap = bUseEngineMap && (Sum > 0.0f);
	}

	if (bUseEngineMap)
	{
		for (int32 o = 0; o < Out; ++o)
		{
			for (int32 i = 0; i < In; ++i)
			{
				OutGains[o][i] = Block[i * Out + o];
			}
		}
	}
	else
	{
		// Fallback: pass the first min(In, Out) channels straight through. Not a
		// downmix, but it is the one fallback that cannot make anything quieter or
		// wrong-panned.
		for (int32 i = 0; i < FMath::Min(In, Out); ++i)
		{
			OutGains[i][i] = 1.0f;
		}
	}

	// --- CORRECTION 1: the LFE column -------------------------------------
	// The engine drops the LFE bus in BOTH narrow folds: ToStereoMatrix has 0.0f in
	// the LowFrequency column of both rows (ChannelMap.cpp:29-30) and ToMonoMatrix
	// likewise (ChannelMap.cpp:17). This project has an LFE bus that matters —
	// Grandpa's weight shifts and the factory press are mixed to it — so the column
	// is admitted at LfeGainDb, default -10 dB.
	// Into BOTH stereo outputs equally rather than one, so a mono downcheck still
	// reads the correct -10 dB and there is no left/right imbalance to collapse the
	// mono image.
	if (In > ChLFE && (Out == 2 || Out == 1))
	{
		const float LfeGain = FMath::Pow(10.0f, GetLfeGainDb() / 20.0f);
		OutGains[0][ChLFE] = LfeGain;
		if (Out > 1)
		{
			OutGains[1][ChLFE] = LfeGain;
		}
	}

	// --- CORRECTION 2: the centre, when folding to two ---------------------
	// The engine puts 0.707f (-3.012 dB) on Centre for a stereo fold
	// (ChannelMap.cpp:29-30). The centre is restored to unity: at 0 dB it is
	// neither raised above the fronts nor ducked below them, and on a two-speaker
	// rig it is the only carrier of centre content.
	//
	// Worth being explicit about the cost. With C at unity a centre-carrying signal
	// sums to L_out = 1.0 + 1.0 = 2.0 (+6.02 dB); with the engine's 0.707 it would be
	// 1.707 (+4.64 dB). So unity buys 1.38 dB per leg, and 2.76 dB on a mono
	// downcheck of the same signal. That is inherent in "centre at 0 dB" rather than
	// a bug here, and it is the deliberate trade: ducking the only speaker carrying
	// centre content to save 1.4 dB is the wrong way round.
	if (Out == 2 && In > ChC)
	{
		OutGains[0][ChC] = 1.0f;
		OutGains[1][ChC] = 1.0f;
	}

	// --- THE BINAURAL REPLACEMENT -----------------------------------------
	// Everything above is the engine's or a documented correction to it. The head
	// model is NOT available as a submix fold: re-read against E:\fortnite\UE_5.9
	// on 2026-12-07, the engine's only ITD support is per-source
	// (Engine/Plugins/Runtime/Spatialization, ITDSpatializationSourceSettings.h:
	// 10-24 — a USpatializationPluginSourceSettingsBase), and there is no binaural
	// fold anywhere in 5.9, which is the entire reason this module exists. Only the
	// pair gains are replaced — the interaural DELAY cannot be expressed in a matrix
	// at all and lives in the kernel's per-pair delay lines.
	if (Mode == EGNOutputMode::HeadphonesBinaural && Out == 2)
	{
		// Centre is on-axis: no lateral, so no ILD and no ITD, and it keeps the
		// unity gain the correction above gave it.
		for (int32 p = 0; p < FGNSpatialDspState::NumPairs; ++p)
		{
			const GNPrivate::FGNPairRoute& Route = GNPrivate::PairRoutes[p];
			if (Route.LeftChannel >= In || Route.RightChannel >= In)
			{
				continue;
			}

			float Near = 0.0f;
			float Far = 0.0f;
			GNPrivate::SolveIldPair(Route.Lateral, GetIldDb(), Near, Far);

			// A left-side source is NEAR the left ear and FAR from the right one,
			// and the right-side source is the mirror. The far legs are the ones the
			// kernel delays and low-passes, so the matrix only carries their level.
			OutGains[0][Route.LeftChannel] = Near;
			OutGains[1][Route.LeftChannel] = Far;
			OutGains[1][Route.RightChannel] = Near;
			OutGains[0][Route.RightChannel] = Far;
		}
	}
}

float FGNDownmixMatrix::GetLfeGainDb()
{
	return GNPrivate::GLfeGainDb.Load();
}

void FGNDownmixMatrix::SetLfeGainDb(float InDb)
{
	GNPrivate::GLfeGainDb.Store(FMath::Clamp(InDb, -30.0f, 0.0f));
	GNPrivate::BumpRevision();
}

float FGNDownmixMatrix::GetCrossoverHz()
{
	return GNPrivate::GCrossoverHz.Load();
}

void FGNDownmixMatrix::SetCrossoverHz(float InHz)
{
	GNPrivate::GCrossoverHz.Store(FMath::Clamp(InHz, 20.0f, 500.0f));
	GNPrivate::BumpRevision();
}

float FGNDownmixMatrix::GetIldDb()
{
	return GNPrivate::GIldDb.Load();
}

void FGNDownmixMatrix::SetIldDb(float InDb)
{
	GNPrivate::GIldDb.Store(FMath::Clamp(InDb, 0.0f, 24.0f));
	GNPrivate::BumpRevision();
}

uint32 FGNDownmixMatrix::GetRevision()
{
	return GNPrivate::GRevision.Load();
}

// --- FGNSpatialDownmixKernel -------------------------------------------------

void FGNSpatialDownmixKernel::Init(const FSoundEffectSubmixInitData& InData)
{
	// The sample rate reaches the audio thread here and nowhere else:
	// FSoundEffectSubmixInitData::SampleRate (SoundEffectSubmix.h:38) is the only
	// rate in the per-block input data, which carries channels and frames but no
	// rate (SoundEffectSubmix.h:43-74).
	SampleRate = FMath::Max(1000.0f, InData.SampleRate);

	// Sized here, on the GAME THREAD — SoundEffectSubmix.h:153 states Init runs
	// "on main thread before audio processing begins". Get2DChannelMap returns a
	// sub-range of the device's cache, and TArray's copy-assign reuses the existing
	// allocation when the source fits. Pre-sizing to the full cache makes that the
	// guaranteed case, so the per-block matrix rebuild is allocation-free. The
	// alternative — sizing it on the audio thread — would put a heap allocation in
	// ProcessAudio, which is the one thing that must not happen there.
	EngineMap.SetNumZeroed(FGNDownmixMatrix::EngineMapCacheFloats);

	Dsp.Reset();
	CachedSubmixChannels = 0;
	CachedDeviceChannels = 0;
	CachedOutChannels = 0;
	CachedRevision = 0;

	// Pulled now rather than waiting for the first Update(), so block zero is not
	// a frame behind the preset. FSoundEffectBase::Update only calls
	// OnPresetChanged once bChanged is set (SoundEffectBase.cpp:50) and nothing has
	// set it yet at Setup time.
	OnPresetChanged();
}

void FGNSpatialDownmixKernel::OnPresetChanged()
{
	// FSoundEffectBase::Update calls this on the AUDIO THREAD (SoundEffectBase.cpp:44-57,
	// pumped once per block from FSoundEffectSubmix::ProcessAudio at
	// SoundEffectSubmix.cpp:17), so everything below is a snapshot the next block
	// reads. Preset is the TWeakObjectPtr on FSoundEffectBase
	// (SoundEffectBase.h:110) and is assigned before Setup() runs
	// (SoundEffectPreset.h:112-116), so it is valid here.
	if (const UGNSpatialDownmixEffect* Effect = Cast<UGNSpatialDownmixEffect>(Preset.Get()))
	{
		CurrentSettings = Effect->GetSettingsCopy();
	}
	else
	{
		CurrentSettings = FGNSpatialDownmixSettings();
	}

	// PUBLISH THE ASSET'S THREE TRIMS. BuildMatrix and the LFE filter read the
	// FGNDownmixMatrix statics, and until this line the designer-facing
	// LfeGainDb / LfeCrossoverHz / BinauralIldDb were written by nobody: editing
	// them on the preset did nothing, while the statics' defaults decided the mix.
	// One owner, fed from the asset copy on every preset change (including Init).
	FGNDownmixMatrix::SetLfeGainDb(CurrentSettings.LfeGainDb);
	FGNDownmixMatrix::SetCrossoverHz(CurrentSettings.LfeCrossoverHz);
	FGNDownmixMatrix::SetIldDb(CurrentSettings.BinauralIldDb);

	// The LFE corner comes from the FGNDownmixMatrix static rather than from
	// CurrentSettings, so the filter and the matrix can never disagree about it.
	LfeCoefficient = GNPrivate::OnePoleCoefficient(FGNDownmixMatrix::GetCrossoverHz(), SampleRate);
	ShelfCoefficient = GNPrivate::OnePoleCoefficient(
		FMath::Clamp(CurrentSettings.HeadShadowCutoffHz, 400.0f, 8000.0f), SampleRate);

	for (int32 p = 0; p < FGNSpatialDspState::NumPairs; ++p)
	{
		// Woodworth ITD scaled by the pair's lateral component, then hard-clamped.
		// Clamped in SECONDS, not samples, so the 0.7 ms ceiling holds at any rate.
		const float ItdSeconds = FMath::Min(
			GNPrivate::InterauralHalfWidthMeters / GNPrivate::SpeedOfSoundMetersPerSecond * GNPrivate::PairRoutes[p].Lateral,
			GNPrivate::HardMaxItdSeconds);

		PairItdSamples[p] = FMath::Clamp(
			ItdSeconds * SampleRate, 0.0f,
			static_cast<float>(FGNSpatialDspState::DelayRingSize - 2));
	}
}

void FGNSpatialDownmixKernel::PassThrough(const float* RESTRICT In, float* RESTRICT Out, int32 NumSamples)
{
	// NOT a no-op. The mixer memcpy's the effect's output back over its input
	// whenever ProcessAudio returns true (AudioMixerSubmix.cpp:1981), so "bypass"
	// in 5.9 means copying. Returning without writing would leave the output buffer
	// holding whatever the previous effect in the chain left there.
	// FSubmixEffectStereoToQuad does the same copy (SubmixEffectStereoToQuad.cpp:24).
	FMemory::Memcpy(Out, In, sizeof(float) * NumSamples);
}

void FGNSpatialDownmixKernel::EnsureConfiguration(int32 SubmixChannels, int32 DeviceChannels)
{
	const uint32 Revision = FGNDownmixMatrix::GetRevision();
	if (CachedOutChannels > 0
		&& SubmixChannels == CachedSubmixChannels
		&& DeviceChannels == CachedDeviceChannels
		&& Revision == CachedRevision)
	{
		return;
	}

	// THE DSP STATE BELONGS TO THE OLD CONFIGURATION. A revision bump means the
	// mode or a trim moved; the delay rings and filter memory were primed by the
	// previous layout, and carrying them into a different matrix is at best a
	// transient of stale samples and at worst an audible echo of the old mode.
	// The cost is one block of filter settling on a settings change, which is the
	// intended behaviour of Reset().
	Dsp.Reset();

	CachedMode = FGNDownmixMatrix::ResolveMode(CurrentSettings.Mode, DeviceChannels);

	// The fold target is the NARROWER of what the mode asks for and what the device
	// can take. HeadphonesBinaural on a 4-channel device therefore still folds to
	// 2, because an explicit headphone request is a request, not a hint.
	const int32 ModeWidth = FGNDownmixMatrix::GetModeOutputWidth(CachedMode);
	CachedOutChannels = FMath::Clamp(FMath::Min(ModeWidth, DeviceChannels), 1, FGNDownmixMatrix::MaxChannels);

	FGNDownmixMatrix::BuildMatrix(SubmixChannels, CachedOutChannels, CachedMode, Gains, &EngineMap);

	CachedSubmixChannels = SubmixChannels;
	CachedDeviceChannels = DeviceChannels;
	CachedRevision = Revision;
}

void FGNSpatialDownmixKernel::OnProcessAudio(const FSoundEffectSubmixInputData& InData, FSoundEffectSubmixOutputData& OutData)
{
	// BOTH buffers are the same width by construction. GenerateEffectChainAudio
	// asserts InAudioBuffer.Num() == OutBuffer.Num() (AudioMixerSubmix.cpp:1931),
	// sets OutputData.NumChannels to the submix's own width (:1938) and memcpy's
	// sizeof(float) * NumSamples back over the input (:1981). There is therefore no
	// way to emit a narrower buffer from here, which is why the fold is in place and
	// zeroes the tail instead of shrinking.
	const int32 NumChannels = FMath::Clamp(InData.NumChannels, 1, FGNDownmixMatrix::MaxChannels);
	const int32 DeviceChannels = FMath::Clamp(InData.NumDeviceChannels, 1, FGNDownmixMatrix::MaxChannels);

	if (InData.AudioBuffer == nullptr || OutData.AudioBuffer == nullptr || InData.NumFrames <= 0)
	{
		return;
	}

	const float* const In = InData.AudioBuffer->GetData();
	float* const Out = OutData.AudioBuffer->GetData();
	const int32 NumSamples = InData.NumFrames * NumChannels;

	// BOTH sides, not only the output. The kernel reads NumSamples floats from the
	// input below; trusting the output width alone would read past the input buffer
	// on a short block, which is the one failure mode that is memory-unsafe rather
	// than merely wrong.
	if (InData.AudioBuffer->Num() < NumSamples || OutData.AudioBuffer->Num() < NumSamples)
	{
		return;
	}

	const EGNOutputMode Mode = FGNDownmixMatrix::ResolveMode(CurrentSettings.Mode, DeviceChannels);

	// THE CHANNEL CROSSOVER. A device at least as wide as the submix gets a
	// bit-exact copy and the DSP state is not even advanced, so re-patching a 7.1.4
	// device to 2 and back is inaudible.
	if (FGNDownmixMatrix::IsBypass(Mode, NumChannels, DeviceChannels))
	{
		PassThrough(In, Out, NumSamples);
		return;
	}

	EnsureConfiguration(NumChannels, DeviceChannels);

	const int32 OutChannels = CachedOutChannels;
	if (OutChannels <= 0)
	{
		PassThrough(In, Out, NumSamples);
		return;
	}

	// Which input channels the model consumes, so the plain matrix pass below does
	// not add them a second time.
	uint8 Consumed = 0;

	// The binaural path needs both of a pair present, and two outputs to put the
	// near and far ear into.
	const bool bBinaural = (CachedMode == EGNOutputMode::HeadphonesBinaural)
		&& (OutChannels == 2)
		&& (NumChannels >= 2);

	int32 ActiveLeft[FGNSpatialDspState::NumPairs] = {};
	int32 ActiveRight[FGNSpatialDspState::NumPairs] = {};
	int32 NumActivePairs = 0;

	if (bBinaural)
	{
		for (int32 p = 0; p < FGNSpatialDspState::NumPairs; ++p)
		{
			const GNPrivate::FGNPairRoute& Route = GNPrivate::PairRoutes[p];
			if (Route.LeftChannel >= NumChannels || Route.RightChannel >= NumChannels)
			{
				continue;
			}
			ActiveLeft[NumActivePairs] = Route.LeftChannel;
			ActiveRight[NumActivePairs] = Route.RightChannel;
			++NumActivePairs;
			Consumed |= static_cast<uint8>((1u << Route.LeftChannel) | (1u << Route.RightChannel));
		}

		// Centre is on-axis: no ITD, no ILD, so it is consumed here and taken at the
		// matrix's unity gain rather than being left to the plain pass.
		if (FGNDownmixMatrix::ChC < NumChannels)
		{
			Consumed |= static_cast<uint8>(1u << FGNDownmixMatrix::ChC);
		}
	}

	// The LFE column is low-passed whenever the fold actually admits it, in either
	// mode. The LFE bus is a low band by definition; folding it in raw drives mains
	// with infrasonic energy the cabinets cannot reproduce and which only eats
	// headroom.
	const bool bLfeActive = (FGNDownmixMatrix::ChLFE < NumChannels)
		&& (Gains[0][FGNDownmixMatrix::ChLFE] != 0.0f || Gains[1][FGNDownmixMatrix::ChLFE] != 0.0f);
	if (bLfeActive)
	{
		Consumed |= static_cast<uint8>(1u << FGNDownmixMatrix::ChLFE);
	}

	for (int32 Frame = 0; Frame < InData.NumFrames; ++Frame)
	{
		const float* const InFrame = In + Frame * NumChannels;
		float* const OutFrame = Out + Frame * NumChannels;

		for (int32 o = 0; o < NumChannels; ++o)
		{
			OutFrame[o] = 0.0f;
		}

		if (bBinaural)
		{
			for (int32 p = 0; p < NumActivePairs; ++p)
			{
				const int32 LeftCh = ActiveLeft[p];
				const int32 RightCh = ActiveRight[p];

				// Near ear: same side as the source, level only.
				OutFrame[0] += InFrame[LeftCh] * Gains[0][LeftCh];
				OutFrame[1] += InFrame[RightCh] * Gains[1][RightCh];

				// Far ear: the matrix's far gain, THEN the interaural delay, THEN
				// the head-shadow low-pass. Order matters — filtering before the
				// delay would put the shelf on the wrong spectrum for the arrival.
				// The left source feeds the RIGHT ear (ear index 1) and the right
				// source feeds the LEFT ear (index 0), each with its own ring and
				// filter state: sharing one would interleave two delay lines.
				const float FarLeft = Dsp.LowPass(
					Dsp.FarShelfState[p][1],
					Dsp.Delayed(p, 1, InFrame[LeftCh] * Gains[1][LeftCh], PairItdSamples[p]),
					ShelfCoefficient);
				const float FarRight = Dsp.LowPass(
					Dsp.FarShelfState[p][0],
					Dsp.Delayed(p, 0, InFrame[RightCh] * Gains[0][RightCh], PairItdSamples[p]),
					ShelfCoefficient);

				OutFrame[1] += FarLeft;
				OutFrame[0] += FarRight;
			}

			if (FGNDownmixMatrix::ChC < NumChannels)
			{
				OutFrame[0] += InFrame[FGNDownmixMatrix::ChC] * Gains[0][FGNDownmixMatrix::ChC];
				OutFrame[1] += InFrame[FGNDownmixMatrix::ChC] * Gains[1][FGNDownmixMatrix::ChC];
			}
		}

		if (bLfeActive)
		{
			const float Lfe = Dsp.LowPass(Dsp.LfeState, InFrame[FGNDownmixMatrix::ChLFE], LfeCoefficient);
			OutFrame[0] += Lfe * Gains[0][FGNDownmixMatrix::ChLFE];
			OutFrame[1] += Lfe * Gains[1][FGNDownmixMatrix::ChLFE];
		}

		// Everything the model did not consume is folded by its plain matrix row.
		// With a full 8-in buffer every channel is consumed above and this loop finds
		// nothing; it earns its keep at the odd widths, where a 5-channel buffer
		// leaves an unpaired Ls with no partner to model against.
		for (int32 o = 0; o < OutChannels; ++o)
		{
			float Acc = 0.0f;
			for (int32 i = 0; i < NumChannels; ++i)
			{
				if ((Consumed & (1u << i)) != 0)
				{
					continue;
				}
				Acc += InFrame[i] * Gains[o][i];
			}
			OutFrame[o] += Acc;
		}

		// OutFrame was zeroed across the full buffer width, so the channels the fold
		// retired are already silent.
	}
}

// --- UGNSpatialDownmixEffect -------------------------------------------------

USoundEffectPreset* UGNSpatialDownmixEffect::CreateNewPreset(UObject* InParent, FName Name, EObjectFlags Flags) const
{
	UGNSpatialDownmixEffect* NewPreset = NewObject<UGNSpatialDownmixEffect>(InParent, GetSupportedClass(), Name, Flags);
	NewPreset->Init();
	return NewPreset;
}

void UGNSpatialDownmixEffect::Init()
{
	FScopeLock ScopeLock(&SettingsCritSect);
	SettingsCopy = Settings;
}

void UGNSpatialDownmixEffect::SetDynamicSettings(const FGNSpatialDownmixSettings& InSettings)
{
	{
		FScopeLock ScopeLock(&SettingsCritSect);
		SettingsCopy = InSettings;
	}

	// USoundEffectPreset::Update (SoundEffectPreset.h:42) marks every live instance
	// changed, and the audio thread picks it up on its next block
	// (SoundEffectBase.cpp:50). Without this a runtime change would only reach the
	// mixer on a preset reload.
	Update();
}

FGNSpatialDownmixSettings UGNSpatialDownmixEffect::GetSettingsCopy() const
{
	FScopeLock ScopeLock(&SettingsCritSect);
	return SettingsCopy;
}

// --- UGNSpatialDownmixLibrary ------------------------------------------------

namespace GNPrivate
{
	/** The first game or PIE world, or nullptr. GEngine->GetWorldContexts() is the
	 *  engine's own registry (Engine.h:3608) and FWorldContext::World() / WorldType
	 *  are at Engine.h:478 / :357. */
	UWorld* ResolveGameWorld()
	{
		if (GEngine == nullptr)
		{
			return nullptr;
		}

		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* const World = Context.World();
			if (World != nullptr && (Context.WorldType == EWorldType::Game || Context.WorldType == EWorldType::PIE))
			{
				return World;
			}
		}
		return nullptr;
	}

	/** The active device's real channel count, or 0 when there is no device yet. */
	int32 QueryDeviceChannelCount()
	{
		UWorld* const World = ResolveGameWorld();
		if (World == nullptr)
		{
			return 0;
		}

		// THE WIDTH IS THE MIXER'S DEVICE CHANNEL COUNT, NOT GetMaxChannels.
		// FAudioDevice::GetMaxChannels (AudioDevice.h:655) is the concurrent-VOICE
		// cap — the thing AudioMaxChannels feeds — and on this project it reads 32.
		// The speaker count is FMixerDevice::GetNumDeviceChannels
		// (AudioMixer/Public/AudioMixerDevice.h:260), i.e. PlatformInfo.NumChannels.
		// Using the voice cap here made the diagnostic claim a 32-channel device on a
		// stereo endpoint and turned every bypass verdict into a false "no".
		FAudioDevice* const AudioDevice = FAudioDeviceManager::GetAudioDeviceFromWorldContext(World);
		if (AudioDevice == nullptr)
		{
			return 0;
		}
		const Audio::FMixerDevice* const Mixer = FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(World);
		return Mixer != nullptr ? FMath::Max(0, Mixer->GetNumDeviceChannels()) : 0;
	}

	/**
	 * The mixer device for a world, or nullptr.
	 *
	 * Deliberately the SAME lookup the engine's own AddMasterSubmixEffect /
	 * AddSubmixEffect perform as their only gate (AudioMixerBlueprintLibrary.cpp:
	 * 125-145 / :174-205). When it returns nullptr those calls do nothing at all,
	 * silently — which is precisely how D3's false "attached" was produced.
	 */
	Audio::FMixerDevice* QueryMixerDeviceForWorld(UWorld* World)
	{
		return World != nullptr
			? FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(World)
			: nullptr;
	}
}

void UGNSpatialDownmixLibrary::SetGNSpatialOutputMode(EGNOutputMode Mode)
{
	GNPrivate::GOutputMode.Store(static_cast<uint8>(Mode));
	GNPrivate::BumpRevision();

	// Push into every live effect so the change lands on the next audio block
	// instead of at the next level load. The three runtime statics stay the
	// authority for the trims; only the mode is written back onto the assets.
	for (TObjectIterator<UGNSpatialDownmixEffect> It; It; ++It)
	{
		UGNSpatialDownmixEffect* const Effect = *It;
		if (!IsValid(Effect))
		{
			continue;
		}
		FGNSpatialDownmixSettings Live = Effect->GetSettingsCopy();
		Live.Mode = Mode;
		Effect->SetDynamicSettings(Live);
	}
}

EGNOutputMode UGNSpatialDownmixLibrary::GetGNSpatialOutputMode()
{
	return GNPrivate::LoadMode();
}

int32 UGNSpatialDownmixLibrary::GetGNActiveDeviceChannelCount()
{
	const int32 Real = GNPrivate::QueryDeviceChannelCount();

	// 2, documented on the header, and deliberately the safe direction: it makes the
	// module FOLD rather than bypass, so an unreadable device costs a downmix instead
	// of costing the whole layer.
	return Real > 0 ? Real : 2;
}

bool UGNSpatialDownmixLibrary::AttachToMasterSubmix(USoundSubmix* Submix)
{
	UWorld* const World = GNPrivate::ResolveGameWorld();
	if (World == nullptr || GEngine == nullptr)
	{
		// No world, so no audio device lookup is possible and there is no chain to
		// attach to. This is the documented startup-order case; it is now RECORDED
		// and logged instead of being reported as a success (D3).
		GNPrivate::RecordAttachOutcome(EGNSpatialAttachOutcome::RefusedNoWorld);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] output stage attach refused cause=no-world (no Game/PIE world, so no audio device can be resolved)"));
		return false;
	}

	// THE D3 GATE. UAudioMixerBlueprintLibrary::AddMasterSubmixEffect
	// (AudioMixerBlueprintLibrary.cpp:125-145) and AddSubmixEffect (:174-205) act
	// only inside `if (Audio::FMixerDevice* MixerDevice =
	// FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(WorldContextObject))`
	// and are otherwise SILENT — one returns void, the other 0. Returning true
	// without this check is exactly the false "attached" that every PIE log on
	// disk prints next to `device=2 (fallback)`.
	Audio::FMixerDevice* const MixerDevice = GNPrivate::QueryMixerDeviceForWorld(World);
	if (MixerDevice == nullptr)
	{
		GNPrivate::RecordAttachOutcome(EGNSpatialAttachOutcome::RefusedNoMixerDevice);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] output stage attach refused cause=no-mixer-device (the engine's Add* calls no-op without one; this is the startup-order case the old log reported as attached)"));
		return false;
	}

	UGNSpatialDownmixEffect* Effect = NewObject<UGNSpatialDownmixEffect>(GetTransientPackage());
	if (Effect == nullptr)
	{
		return false;
	}

	// ROOTED, because nothing else references it. The submix effect chain holds the
	// preset weakly (FSoundEffectSubmix is a TSharedPtr the mixer owns), and a
	// transient-package object with no strong UPROPERTY reference is exactly what
	// the GC collects. The comment on the constructor used to say the chain kept it
	// alive; it does not, so the stage could vanish on any GC pass and the fold
	// would silently stop. Detach unroots it.
	Effect->AddToRoot();

	// Seed the asset copy from the runtime statics so a freshly attached effect
	// agrees with the module's current state instead of reverting to the UPROPERTY
	// defaults for one block.
	FGNSpatialDownmixSettings Seed;
	Seed.Mode = GNPrivate::LoadMode();
	Seed.LfeGainDb = FGNDownmixMatrix::GetLfeGainDb();
	Seed.LfeCrossoverHz = FGNDownmixMatrix::GetCrossoverHz();
	Seed.BinauralIldDb = FGNDownmixMatrix::GetIldDb();
	Effect->Settings = Seed;
	Effect->Init();

	const bool bNamedSubmix = (Submix != nullptr);
	int32 AddSubmixReturnCount = 0;
	if (bNamedSubmix)
	{
		// UAudioMixerBlueprintLibrary::AddSubmixEffect (AudioMixerBlueprintLibrary.h:240)
		// appends to the end of the given submix's chain and RETURNS the new count.
		// 0 is every refusal path (invalid submix, not running, no mixer), so this
		// branch has a synchronous verification.
		AddSubmixReturnCount = UAudioMixerBlueprintLibrary::AddSubmixEffect(World, Submix, Effect);
	}
	else
	{
		// UAudioMixerBlueprintLibrary::AddMasterSubmixEffect (:228), the same call for
		// the master submix. Both are the 5.9 replacements for the
		// USubmix::AddSubmixEffect the brief asked for; that function does not exist.
		// The master add is QUEUED to the audio render thread (AudioMixerDevice.cpp:
		// 2497-2500), so "attached" here means queued onto a LIVE mixer device — the
		// strongest synchronous claim the engine allows; IsGNSpatialStageAttached()
		// observes it landing on the chain.
		UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(World, Effect);
	}

	const EGNSpatialAttachOutcome Outcome = ResolveAttachOutcome(
		/*bWorldResolved*/ true,
		/*bMixerDevicePresent*/ MixerDevice != nullptr,
		bNamedSubmix,
		AddSubmixReturnCount);
	GNPrivate::RecordAttachOutcome(Outcome);

	if (Outcome != EGNSpatialAttachOutcome::Attached)
	{
		// The preset never reached a chain; keeping it rooted would leak a transient
		// forever. Same balance as the RemoveFromRoot in DetachFromMasterSubmix.
		Effect->RemoveFromRoot();
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] output stage attach refused cause=%s add_submix_return=%d target=%s"),
			AttachOutcomeName(Outcome),
			AddSubmixReturnCount,
			bNamedSubmix ? TEXT("named-submix") : TEXT("master-submix"));
		return false;
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] output stage attach ok target=%s verdict=attached (the fold's own stage status is a separate question; see state=[...])"),
		bNamedSubmix ? TEXT("named-submix") : TEXT("master-submix"));
	return true;
}

void UGNSpatialDownmixLibrary::DetachFromMasterSubmix(USoundSubmix* Submix)
{
	UWorld* const World = GNPrivate::ResolveGameWorld();
	if (World == nullptr)
	{
		return;
	}

	// RemoveSubmixEffect (:248) removes every instance of the preset from the
	// submix, so a double-attach is undone by one call.
	for (TObjectIterator<UGNSpatialDownmixEffect> It; It; ++It)
	{
		UGNSpatialDownmixEffect* const Effect = *It;
		if (!IsValid(Effect))
		{
			continue;
		}
		if (Submix != nullptr)
		{
			UAudioMixerBlueprintLibrary::RemoveSubmixEffect(World, Submix, Effect);
		}
		else
		{
			UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(World, Effect);
		}
		// Balanced with AddToRoot in AttachToMasterSubmix. RemoveSubmixEffect only
		// takes it off the chain; without this the preset outlives the stage as a
		// permanent root.
		Effect->RemoveFromRoot();
	}

	// The last explicit operation was a detach; the chain query that Describe runs
	// will report absent (or pending only if a stale "Attached" were kept).
	GNPrivate::RecordAttachOutcome(EGNSpatialAttachOutcome::Detached);
}

EGNSpatialAttachOutcome UGNSpatialDownmixLibrary::ResolveAttachOutcome(
	bool bWorldResolved,
	bool bMixerDevicePresent,
	bool bNamedSubmix,
	int32 AddSubmixReturnCount)
{
	if (!bWorldResolved)
	{
		return EGNSpatialAttachOutcome::RefusedNoWorld;
	}
	if (!bMixerDevicePresent)
	{
		// THE D3 ROW. The engine's Add* calls no-op here, so nothing may be
		// reported as attached, whatever else is true.
		return EGNSpatialAttachOutcome::RefusedNoMixerDevice;
	}
	if (bNamedSubmix && AddSubmixReturnCount <= 0)
	{
		return EGNSpatialAttachOutcome::RefusedNoSubmix;
	}
	return EGNSpatialAttachOutcome::Attached;
}

const TCHAR* UGNSpatialDownmixLibrary::AttachOutcomeName(EGNSpatialAttachOutcome Outcome)
{
	switch (Outcome)
	{
	case EGNSpatialAttachOutcome::NotAttempted:         return TEXT("not-attempted");
	case EGNSpatialAttachOutcome::Attached:             return TEXT("attached");
	case EGNSpatialAttachOutcome::Detached:             return TEXT("detached");
	case EGNSpatialAttachOutcome::RefusedNoWorld:       return TEXT("refused(no-world)");
	case EGNSpatialAttachOutcome::RefusedNoMixerDevice: return TEXT("refused(no-mixer-device)");
	case EGNSpatialAttachOutcome::RefusedNoSubmix:      return TEXT("refused(no-submix)");
	}
	return TEXT("unknown");
}

EGNSpatialChainState UGNSpatialDownmixLibrary::ResolveChainState(EGNSpatialAttachOutcome LastOutcome, bool bPresentInChain)
{
	if (bPresentInChain)
	{
		return EGNSpatialChainState::Present;
	}
	if (LastOutcome == EGNSpatialAttachOutcome::Attached)
	{
		// The add was issued but the audio render thread has not pumped the queued
		// command yet (AudioMixerDevice.cpp:2497-2500). Calling this absent would
		// turn a healthy attach into a false negative.
		return EGNSpatialChainState::Pending;
	}
	return EGNSpatialChainState::Absent;
}

const TCHAR* UGNSpatialDownmixLibrary::ChainStateName(EGNSpatialChainState State)
{
	switch (State)
	{
	case EGNSpatialChainState::Present: return TEXT("present");
	case EGNSpatialChainState::Pending: return TEXT("pending");
	case EGNSpatialChainState::Absent:  return TEXT("absent");
	}
	return TEXT("unknown");
}

EGNSpatialAttachOutcome UGNSpatialDownmixLibrary::GetLastAttachOutcome()
{
	return GNPrivate::LoadAttachOutcome();
}

bool UGNSpatialDownmixLibrary::IsGNSpatialStageAttached()
{
	// FMixerSubmix::GetCurrentEffectChainPresets checks IsInGameThread() itself;
	// answer false rather than trip its check from a non-game thread.
	if (!IsInGameThread() || GEngine == nullptr)
	{
		return false;
	}

	UWorld* const World = GNPrivate::ResolveGameWorld();
	Audio::FMixerDevice* const Mixer = GNPrivate::QueryMixerDeviceForWorld(World);
	if (Mixer == nullptr)
	{
		return false;
	}

	// Ask the engine what it is playing, rather than trusting our own bookkeeping.
	// GetMasterSubmix is a rename of GetMainSubmix (AudioMixerDevice.cpp:2060-2068)
	// and AddMasterSubmixEffect lands on the same Main instance (:2099-2110).
	auto const Master = Mixer->GetMainSubmix().Pin();
	if (!Master.IsValid())
	{
		return false;
	}

	bool bIsOverride = false;
	const TArray<USoundEffectSubmixPreset*> Chain = Master->GetCurrentEffectChainPresets(bIsOverride);
	for (USoundEffectSubmixPreset* const Preset : Chain)
	{
		if (Cast<UGNSpatialDownmixEffect>(Preset) != nullptr)
		{
			return true;
		}
	}
	return false;
}

FString UGNSpatialDownmixLibrary::DescribeGNSpatialOutputState()
{
	const EGNOutputMode Requested = GNPrivate::LoadMode();
	const int32 RealDeviceChannels = GNPrivate::QueryDeviceChannelCount();
	const int32 DeviceChannels = RealDeviceChannels > 0 ? RealDeviceChannels : 2;
	const EGNOutputMode Resolved = FGNDownmixMatrix::ResolveMode(Requested, DeviceChannels);

	// THE SUBMIX WIDTH IS THE DEVICE WIDTH. FMixerSubmix::NumChannels is slaved to
	// MixerDevice->GetNumDeviceChannels() (AudioMixerSubmix.cpp:1347-1350, :473) and
	// the block's NumChannels is that same value (:1938), so a fixed 8 was a
	// fiction that made the bypass line read "no" on a stereo endpoint whose kernel
	// can only ever take the bypass branch. Reporting the device width describes the
	// buffer the effect actually receives.
	const int32 AssumedSubmixChannels = DeviceChannels;

	const bool bBypass = FGNDownmixMatrix::IsBypass(Resolved, AssumedSubmixChannels, DeviceChannels);
	const int32 ModeWidth = FGNDownmixMatrix::GetModeOutputWidth(Resolved);
	const int32 FoldTarget = bBypass ? DeviceChannels : FMath::Min(ModeWidth, DeviceChannels);

	// THE HONEST DIAGNOSIS (D2/D3). `bypass=YES` alone reads like a mode choice;
	// `stage=` says WHY (on this project: the engine slaves the submix width to the
	// endpoint, so the fold is unreachable), `attach=` says what the last attach
	// attempt actually did and why it failed, and `chain=` asks the engine whether
	// the preset is really on the main submix chain right now.
	const EGNStageStatus Stage = FGNDownmixMatrix::GetStageStatus(Resolved, AssumedSubmixChannels, DeviceChannels);
	const EGNSpatialAttachOutcome LastAttach = GNPrivate::LoadAttachOutcome();
	const EGNSpatialChainState ChainState = ResolveChainState(LastAttach, IsGNSpatialStageAttached());

	return FString::Printf(
		TEXT("[GNSPATIAL] mode=%s resolved=%s device=%d (%s) submix<=%d bypass=%s fold->%d stage=%s attach=%s chain=%s hrtf=ResonanceAudio(config) ILD=%.2fdB LFE=%.2fdB@%.0fHz"),
		GNPrivate::ModeName(Requested),
		GNPrivate::ModeName(Resolved),
		DeviceChannels,
		RealDeviceChannels > 0 ? TEXT("reported") : TEXT("fallback"),
		AssumedSubmixChannels,
		bBypass ? TEXT("YES") : TEXT("no"),
		FoldTarget,
		FGNDownmixMatrix::GetStageStatusName(Stage),
		AttachOutcomeName(LastAttach),
		ChainStateName(ChainState),
		FGNDownmixMatrix::GetIldDb(),
		FGNDownmixMatrix::GetLfeGainDb(),
		FGNDownmixMatrix::GetCrossoverHz());
}

