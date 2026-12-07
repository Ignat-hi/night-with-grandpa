// Night with Grandpa — genuine 24-bit / 48 kHz ingest path.
//
// A USoundWave that went through the import pipeline lives in Content/ as
// 16-bit, so a 24-bit master is read from disk in C++ and handed to the mixer
// as 32-bit float through a procedural wave. The reader (FGNWaveReader) and the
// float payload (UGNFloatProceduralWave) are both load-bearing, and both are
// consumed by UGNAudioDirector, which owns the 24-bit voice path. There is no
// second subsystem: a dead UGNAudio24Subsystem used to claim that ownership
// here, and was deleted because it had zero callers.

#pragma once

#include "CoreMinimal.h"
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

/*
 * There is deliberately no UGNAudio24Subsystem here. It was a GameInstance
 * subsystem whose four entry points (CreateFloatVoiceFrom24BitWave, GetWaveInfo,
 * GetGNEngineMaxChannels, IsHighPrecisionPathAvailable) had zero callers in
 * Source/, Config/ and Content/ — UGNAudioDirector builds and owns the float
 * voices (GNAudioDirector.cpp StartClipOnVoice). Its cache also returned the
 * same USoundWaveProcedural twice, and a procedural wave drains its FIFO on
 * render, so a replay would have been silent. Deleted 2026-12-06 rather than
 * left as a second, wrong owner of the 24-bit path.
 */
