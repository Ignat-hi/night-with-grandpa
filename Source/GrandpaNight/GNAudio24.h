// Night with Grandpa — genuine 24-bit / 48 kHz ingest path.
//
// A USoundWave that went through the import pipeline lives in Content/ as
// 16-bit, so a 24-bit master is read from disk in C++ and handed to the mixer
// as 32-bit float through a procedural wave. The reader (FGNWaveReader) and the
// float payload (UGNFloatProceduralWave) are both load-bearing: see
// CreateFloatVoiceFrom24BitWave() for why a plain USoundWaveProcedural cannot
// carry that payload.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Sound/SoundWaveProcedural.h"
#include "AudioMixerTypes.h" // Audio::EAudioMixerStreamDataFormat

#include "GNAudio24.generated.h"

/** Container facts read off a RIFF/WAVE file's `fmt ` and `data` chunks. */
USTRUCT(BlueprintType)
struct GRANDPANIGHT_API FGNWaveInfo
{
	GENERATED_BODY()

	/** Frames per second as declared by `fmt `, never resampled by this module. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 SampleRate = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 NumChannels = 0;

	/** 16/24/32 for integer PCM, 32/64 for IEEE float. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 BitsPerSample = 0;

	/** True when FormatTag resolved to WAVE_FORMAT_IEEE_FLOAT rather than PCM. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	bool bIsFloat = false;

	/** Whole interleaved frames present. A short trailing frame is dropped. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 NumFrames = 0;

	/** Absolute byte offset of the first audio byte. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 DataOffset = 0;

	/** Byte count the `data` chunk declares, verbatim. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 DataSize = 0;

	/** Resolved tag: 1 = WAVE_FORMAT_PCM, 3 = WAVE_FORMAT_IEEE_FLOAT. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	int32 FormatTag = 0;
};

/**
 * RIFF/WAVE reader for the shapes the engine's importer cannot preserve.
 *
 * Integer PCM at 16/24/32 bits and IEEE float at 32/64 bits, with
 * WAVE_FORMAT_EXTENSIBLE (0xFFFE) resolved through the `fmt ` chunk's
 * SubFormat GUID. Every rejection carries its own reason in OutError.
 */
struct GRANDPANIGHT_API FGNWaveReader
{
	/** Parses the chunk table and validates the format. Reads the whole file. */
	static bool ReadHeader(const FString& FilePath, FGNWaveInfo& OutInfo, FString& OutError);

	/**
	 * Converts the payload to interleaved float: NumFrames * NumChannels
	 * entries, frame-major, which is the layout the mixer hands to
	 * GeneratePCMData.
	 */
	static bool ReadInterleavedFloats(const FString& FilePath, const FGNWaveInfo& Info, TArray<float>& OutSamples, FString& OutError);
};

/**
 * Procedural wave that reports its queued buffer as float.
 *
 * USoundWaveProcedural does NOT override USoundWave::GetGeneratedPCMDataFormat,
 * so a plain instance reports Int16: QueueAudio then sizes the payload at two
 * bytes per sample and the mixer reads the queued bytes as int16, which would
 * turn a 32-bit float payload into noise at half rate. This is the one-method
 * override the engine itself uses for float synth voices; the float branch that
 * consumes it is unconditional in the mixer.
 */
UCLASS()
class GRANDPANIGHT_API UGNFloatProceduralWave : public USoundWaveProcedural
{
	GENERATED_BODY()

public:
	UGNFloatProceduralWave(const FObjectInitializer& ObjectInitializer);

	virtual Audio::EAudioMixerStreamDataFormat::Type GetGeneratedPCMDataFormat() const override;
};

/**
 * Builds and owns the project's 24-bit voices.
 *
 * A GameInstance subsystem, not a World one: a voice outlives any single map
 * load, and the cache must not be torn down on a level swap.
 */
UCLASS()
class GRANDPANIGHT_API UGNAudio24Subsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;

	/**
	 * Mix rate the project wants. A file that disagrees is still built at the
	 * file's own rate and logged, because resampling here would discard exactly
	 * the precision the 24-bit source was kept for.
	 */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Audio24")
	float TargetSampleRate = 48000.f;

	/**
	 * Reads a 24-bit WAV and returns a float procedural voice for it, cached by
	 * path so a repeat request neither re-reads the file nor allocates a second
	 * voice.
	 *
	 * Returns nullptr with a specific reason in OutError when the file is
	 * missing, not a RIFF/WAVE, has no `fmt ` before its `data`, is truncated,
	 * or uses a channel count / bit depth this reader will not guess at.
	 * OutDurationSeconds is zero on failure and is the voice's own Duration on
	 * success, on both the fresh and the cached path.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Audio24")
	USoundWaveProcedural* CreateFloatVoiceFrom24BitWave(const FString& FilePath, FString& OutError, float& OutDurationSeconds);

	/** Header facts only, no payload decode. Same failure modes as above. */
	UFUNCTION(BlueprintCallable, Category = "GN|Audio24")
	bool GetWaveInfo(const FString& FilePath, FGNWaveInfo& OutInfo, FString& OutError) const;

	/**
	 * The engine's declared ceiling on audio channel count (MAX_AUDIOCHANNELS,
	 * AudioDefines.h:10). This is the ini-settable maximum, NOT the live
	 * device's channel count: FAudioDevice::GetMaxChannels() is a cvar- and
	 * platform-scaled runtime value and needs a live FAudioDevice to ask.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Audio24")
	static int32 GetGNEngineMaxChannels();

	/**
	 * False when the process cannot render audio at all — a dedicated server, a
	 * commandlet, or -nosound. A voice built under -nosound is not broken, it
	 * is simply never pulled, so callers can skip the whole read.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Audio24")
	static bool IsHighPrecisionPathAvailable();

private:
	/**
	 * Strong refs by path. TWeakObjectPtr would be wrong here: a queued voice
	 * with no owner is collected mid-playback, the line goes silent, and
	 * nothing in this class would report it.
	 */
	UPROPERTY(Transient)
	TMap<FString, TObjectPtr<USoundWaveProcedural>> VoiceCache;
};
