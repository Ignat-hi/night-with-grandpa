// Night with Grandpa — 24-bit ingest implementation.

#include "GNAudio24.h"

#include "GNAudioDirector.h" // LogGNLog — the project's single [GNLog] category
#include "AudioDefines.h"    // MAX_AUDIOCHANNELS
#include "Misc/App.h"        // FApp::CanEverRenderAudio
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

// =========================================================================
// Chunk walk
// -------------------------------------------------------------------------
// Scalars are assembled byte by byte rather than through a reinterpret_cast:
// a chunk header is not guaranteed to be 4-byte aligned inside the file, and
// the sibling 16-bit parser in GNVoiceSubsystem.cpp does exactly that cast.
// =========================================================================
namespace
{
	constexpr uint32 GNRiffId = 0x46464952; // 'RIFF'
	constexpr uint32 GNWaveId = 0x45564157; // 'WAVE'
	constexpr uint32 GNFmtId  = 0x20746D66; // 'fmt '
	constexpr uint32 GNDataId = 0x61746164; // 'data'

	// Names are prefixed because mmreg.h defines WAVE_FORMAT_PCM and friends as
	// macros, and a macro would rewrite the constant into a syntax error.
	constexpr uint16 GNPcmTag        = 1;
	constexpr uint16 GNIeeeFloatTag  = 3;
	constexpr uint16 GNExtensibleTag = 0xFFFE;

	/** Byte offset of the SubFormat GUID inside a 40-byte EXTENSIBLE `fmt `. */
	constexpr int32 GNExtensibleSubFormatOffset = 24;
	constexpr int32 GNExtensibleFmtSize = 40;
	constexpr int32 GNFmtFixedPartSize = 16;

	/**
	 * Full-scale steps of the supported integer widths, pre-divided.
	 *
	 * Each is a power of two, so both the reciprocal and the multiply are exact
	 * in binary32 and no rounding is introduced by the conversion itself.
	 */
	constexpr float GN16BitInv = 1.0f / 32768.0f;        // 2^15
	constexpr float GN24BitInv = 1.0f / 8388608.0f;     // 2^23
	constexpr float GN32BitInv = 1.0f / 2147483648.0f;  // 2^31

	/** QueueAudio takes an int32 byte count, so this is a representability cap. */
	constexpr int64 GNMaxQueuedFloats = static_cast<int64>(MAX_int32) / static_cast<int64>(sizeof(float));

	bool Fail(FString& OutError, const FString& Reason)
	{
		OutError = Reason;
		return false;
	}

	/** Little-endian cursor over a bounded byte range. */
	struct FCursor
	{
		FCursor(const uint8* InData, int32 InSize)
			: Data(InData), Size(InSize), Pos(0)
		{
		}

		const uint8* Data;
		int32 Size;
		int32 Pos;

		int32 Remaining() const { return Size - Pos; }
		void Seek(int32 NewPos) { Pos = NewPos; }

		uint16 ReadU16()
		{
			const uint16 Value = static_cast<uint16>(
				static_cast<uint16>(Data[Pos]) | (static_cast<uint16>(Data[Pos + 1]) << 8));
			Pos += 2;
			return Value;
		}

		uint32 ReadU32()
		{
			const uint32 Value = static_cast<uint32>(Data[Pos])
				| (static_cast<uint32>(Data[Pos + 1]) << 8)
				| (static_cast<uint32>(Data[Pos + 2]) << 16)
				| (static_cast<uint32>(Data[Pos + 3]) << 24);
			Pos += 4;
			return Value;
		}
	};

	/** Two's-complement reinterprets, free of implementation-defined casts. */
	template <typename TSigned>
	FORCEINLINE TSigned AsSigned(uint32 Raw)
	{
		TSigned Value;
		FMemory::Memcpy(&Value, &Raw, sizeof(TSigned));
		return Value;
	}

	/**
	 * Sign-extends a 24-bit sample to int32.
	 *
	 * Bit 23 (the top bit of the third byte) is the sign, so it is copied into
	 * all 24 upper bits before the reinterpret. Without it every negative
	 * sample arrives as a large positive one and half the waveform inverts.
	 */
	FORCEINLINE int32 SignExtend24(uint32 Raw)
	{
		return AsSigned<int32>((Raw & 0x00800000u) != 0u ? (Raw | 0xFF000000u) : Raw);
	}

	/** Keeps a decoded source sample inside [-1,1] and keeps NaN out of the mix buffer. */
	FORCEINLINE float ClampUnit(float Value)
	{
		return FMath::IsFinite(Value) ? FMath::Clamp(Value, -1.0f, 1.0f) : 0.0f;
	}

	/**
	 * Validates one `fmt ` chunk and fills the format half of OutInfo.
	 * Returns false with OutError set on anything the reader will not guess at.
	 */
	bool ParseFmtChunk(const uint8* Data, int32 Size, FGNWaveInfo& OutInfo, int32& OutBlockAlign, FString& OutError)
	{
		if (Size < GNFmtFixedPartSize)
		{
			return Fail(OutError, FString::Printf(
				TEXT("\"fmt \" chunk is %d bytes, its fixed part needs %d"), Size, GNFmtFixedPartSize));
		}

		FCursor Cursor(Data, Size);
		const uint16 RawTag = Cursor.ReadU16();
		OutInfo.NumChannels = static_cast<int32>(Cursor.ReadU16());
		OutInfo.SampleRate = static_cast<int32>(Cursor.ReadU32());
		Cursor.ReadU32(); // byte rate — redundant with block align, not trusted
		OutBlockAlign = static_cast<int32>(Cursor.ReadU16());
		OutInfo.BitsPerSample = static_cast<int32>(Cursor.ReadU16());

		OutInfo.FormatTag = RawTag;
		if (RawTag == GNExtensibleTag)
		{
			if (Size < GNExtensibleFmtSize)
			{
				return Fail(OutError, FString::Printf(
					TEXT("WAVE_FORMAT_EXTENSIBLE needs a %d-byte \"fmt \" chunk, this one is %d"),
					GNExtensibleFmtSize, Size));
			}
			// The SubFormat GUID's Data1 is a DWORD whose low word carries the
			// real tag; the first two GUID bytes are therefore the tag.
			Cursor.Seek(GNExtensibleSubFormatOffset);
			OutInfo.FormatTag = static_cast<int32>(Cursor.ReadU16());
		}

		if (OutInfo.FormatTag == GNPcmTag)
		{
			OutInfo.bIsFloat = false;
		}
		else if (OutInfo.FormatTag == GNIeeeFloatTag)
		{
			OutInfo.bIsFloat = true;
		}
		else
		{
			return Fail(OutError, FString::Printf(
				TEXT("format tag 0x%04X is neither PCM (0x0001) nor IEEE float (0x0003)"),
				static_cast<uint32>(OutInfo.FormatTag)));
		}

		if (OutInfo.SampleRate <= 0)
		{
			return Fail(OutError, FString::Printf(TEXT("sample rate is %d"), OutInfo.SampleRate));
		}
		if (OutInfo.NumChannels <= 0 || OutInfo.NumChannels > MAX_AUDIOCHANNELS)
		{
			return Fail(OutError, FString::Printf(
				TEXT("channel count %d is outside 1..%d"), OutInfo.NumChannels, MAX_AUDIOCHANNELS));
		}

		static const int32 GNFloatDepths[] = { 32, 64 };
		static const int32 GNPcmDepths[] = { 16, 24, 32 };
		const int32* const SupportedDepths = OutInfo.bIsFloat ? GNFloatDepths : GNPcmDepths;
		const int32 NumSupportedDepths = OutInfo.bIsFloat ? UE_ARRAY_COUNT(GNFloatDepths) : UE_ARRAY_COUNT(GNPcmDepths);

		for (int32 Index = 0; Index < NumSupportedDepths; ++Index)
		{
			if (OutInfo.BitsPerSample == SupportedDepths[Index])
			{
				return true;
			}
		}
		return Fail(OutError, FString::Printf(
			TEXT("%d-bit is not supported for %s (want %s)"),
			OutInfo.BitsPerSample,
			OutInfo.bIsFloat ? TEXT("IEEE float") : TEXT("PCM"),
			OutInfo.bIsFloat ? TEXT("32 or 64") : TEXT("16, 24 or 32")));
	}

	/**
	 * Walks the RIFF chunk table and fills OutInfo.
	 *
	 * Rejects, each with its own message: a short header, a non-RIFF or
	 * non-WAVE container, a chunk that runs past end of file, a `data` chunk
	 * ahead of `fmt `, a second `fmt ` or `data` chunk, a format combination
	 * the reader will not guess at, and a payload with no whole frame in it.
	 */
	bool ParseWaveHeader(const TArray<uint8>& Bytes, FGNWaveInfo& OutInfo, FString& OutError)
	{
		OutInfo = FGNWaveInfo();

		// "RIFF" <u32 size> "WAVE" — 12 bytes precede the first chunk.
		if (Bytes.Num() < 12)
		{
			return Fail(OutError, FString::Printf(
				TEXT("truncated: %d bytes, a RIFF header needs 12"), Bytes.Num()));
		}

		FCursor Cursor(Bytes.GetData(), Bytes.Num());
		if (Cursor.ReadU32() != GNRiffId)
		{
			return Fail(OutError, TEXT("not a RIFF container (no \"RIFF\" tag)"));
		}
		Cursor.ReadU32(); // RIFF payload size; the chunk walk below is authoritative
		if (Cursor.ReadU32() != GNWaveId)
		{
			return Fail(OutError, TEXT("not a WAVE container (RIFF payload is not \"WAVE\")"));
		}

		bool bFmtFound = false;
		bool bDataFound = false;
		int32 BlockAlign = 0;

		while (Cursor.Remaining() >= 8)
		{
			const uint32 ChunkId = Cursor.ReadU32();
			const uint32 ChunkSizeRaw = Cursor.ReadU32();
			const int32 ChunkDataOffset = Cursor.Pos;

			if (static_cast<int64>(ChunkDataOffset) + static_cast<int64>(ChunkSizeRaw) > static_cast<int64>(Bytes.Num()))
			{
				return Fail(OutError, FString::Printf(
					TEXT("truncated: chunk at offset %d declares %u bytes but only %d remain"),
					ChunkDataOffset, ChunkSizeRaw, Bytes.Num() - ChunkDataOffset));
			}
			// ChunkSizeRaw now fits an int32: the line above bounded it by Bytes.Num().
			const int32 ChunkSize = static_cast<int32>(ChunkSizeRaw);

			if (ChunkId == GNFmtId)
			{
				if (bFmtFound)
				{
					return Fail(OutError, FString::Printf(
						TEXT("second \"fmt \" chunk at offset %d"), ChunkDataOffset));
				}
				bFmtFound = true;
				if (!ParseFmtChunk(Bytes.GetData() + ChunkDataOffset, ChunkSize, OutInfo, BlockAlign, OutError))
				{
					return false;
				}
			}
			else if (ChunkId == GNDataId)
			{
				if (!bFmtFound)
				{
					// Reading the payload without a format would be a guess about
					// bit depth and channel count, which is the exact guess that
					// plays a 24-bit file an octave down.
					return Fail(OutError, FString::Printf(
						TEXT("\"data\" chunk at offset %d precedes the \"fmt \" chunk"), ChunkDataOffset));
				}
				if (bDataFound)
				{
					return Fail(OutError, FString::Printf(
						TEXT("second \"data\" chunk at offset %d; concatenated RIFF is not supported"),
						ChunkDataOffset));
				}
				bDataFound = true;
				OutInfo.DataOffset = ChunkDataOffset;
				OutInfo.DataSize = ChunkSize;
			}

			// Chunks are word aligned: an odd payload is followed by one pad byte.
			Cursor.Seek(ChunkDataOffset + ChunkSize + ((ChunkSizeRaw & 1u) != 0u ? 1 : 0));
		}

		if (!bFmtFound)
		{
			return Fail(OutError, TEXT("no \"fmt \" chunk"));
		}
		if (!bDataFound)
		{
			return Fail(OutError, TEXT("no \"data\" chunk"));
		}

		const int32 FrameBytes = OutInfo.NumChannels * (OutInfo.BitsPerSample / 8);
		if (BlockAlign < FrameBytes)
		{
			return Fail(OutError, FString::Printf(
				TEXT("block align %d cannot hold a %d-channel %d-bit frame (%d bytes)"),
				BlockAlign, OutInfo.NumChannels, OutInfo.BitsPerSample, FrameBytes));
		}

		OutInfo.NumFrames = OutInfo.DataSize / FrameBytes;
		if (OutInfo.NumFrames <= 0)
		{
			return Fail(OutError, FString::Printf(
				TEXT("\"data\" chunk holds %d bytes, less than one %d-byte frame"),
				OutInfo.DataSize, FrameBytes));
		}
		if ((OutInfo.DataSize % FrameBytes) != 0)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio24 short-tail dropped=%d bytes of %d"),
				OutInfo.DataSize - (OutInfo.NumFrames * FrameBytes), OutInfo.DataSize);
		}
		return true;
	}
}

// =========================================================================
// FGNWaveReader
// =========================================================================

bool FGNWaveReader::ReadHeader(const FString& FilePath, FGNWaveInfo& OutInfo, FString& OutError)
{
	OutError.Reset();
	OutInfo = FGNWaveInfo();

	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *FilePath))
	{
		return Fail(OutError, FString::Printf(TEXT("file not found or unreadable: %s"), *FilePath));
	}
	return ParseWaveHeader(Bytes, OutInfo, OutError);
}

bool FGNWaveReader::ReadInterleavedFloats(const FString& FilePath, const FGNWaveInfo& Info, TArray<float>& OutSamples, FString& OutError)
{
	OutError.Reset();
	OutSamples.Reset();

	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *FilePath))
	{
		return Fail(OutError, FString::Printf(TEXT("file not found or unreadable: %s"), *FilePath));
	}

	// Re-parsed, not trusted. Info arrives from a separate ReadHeader call, and
	// decoding against a stale one would mix two files' bit depths.
	FGNWaveInfo Actual;
	if (!ParseWaveHeader(Bytes, Actual, OutError))
	{
		return false;
	}
	if (Actual.SampleRate != Info.SampleRate || Actual.NumChannels != Info.NumChannels
		|| Actual.BitsPerSample != Info.BitsPerSample || Actual.FormatTag != Info.FormatTag
		|| Actual.DataOffset != Info.DataOffset || Actual.DataSize != Info.DataSize)
	{
		return Fail(OutError, FString::Printf(
			TEXT("FGNWaveInfo does not describe this file: the header says %d ch / %d Hz / %d bits / tag %d at offset %d+%d"),
			Actual.NumChannels, Actual.SampleRate, Actual.BitsPerSample, Actual.FormatTag,
			Actual.DataOffset, Actual.DataSize));
	}

	const int64 TotalSamples = static_cast<int64>(Actual.NumFrames) * Actual.NumChannels;
	if (TotalSamples > GNMaxQueuedFloats)
	{
		return Fail(OutError, FString::Printf(
			TEXT("payload of %lld float samples exceeds the %lld QueueAudio can be told about in an int32"),
			TotalSamples, GNMaxQueuedFloats));
	}

	// Interleaved frames are a flat run of TotalSamples values, so the frame
	// loop and the sample loop are the same loop.
	const int32 SampleCount = static_cast<int32>(TotalSamples);
	const uint8* const Src = Bytes.GetData() + Actual.DataOffset;
	OutSamples.SetNumUninitialized(SampleCount);
	float* const Out = OutSamples.GetData();

	if (Actual.bIsFloat)
	{
		if (Actual.BitsPerSample == 64)
		{
			for (int32 Index = 0; Index < SampleCount; ++Index)
			{
				double Wide = 0.0;
				FMemory::Memcpy(&Wide, Src + (Index * 8), sizeof(double));
				Out[Index] = ClampUnit(static_cast<float>(Wide));
			}
		}
		else
		{
			for (int32 Index = 0; Index < SampleCount; ++Index)
			{
				float Wide = 0.0f;
				FMemory::Memcpy(&Wide, Src + (Index * 4), sizeof(float));
				Out[Index] = ClampUnit(Wide);
			}
		}
	}
	else if (Actual.BitsPerSample == 16)
	{
		for (int32 Index = 0; Index < SampleCount; ++Index)
		{
			const uint8* const P = Src + (Index * 2);
			const uint32 Raw = static_cast<uint32>(P[0]) | (static_cast<uint32>(P[1]) << 8);
			Out[Index] = static_cast<float>(AsSigned<int16>(Raw)) * GN16BitInv;
		}
	}
	else if (Actual.BitsPerSample == 24)
	{
		for (int32 Index = 0; Index < SampleCount; ++Index)
		{
			const uint8* const P = Src + (Index * 3);
			const uint32 Raw = static_cast<uint32>(P[0])
				| (static_cast<uint32>(P[1]) << 8)
				| (static_cast<uint32>(P[2]) << 16);
			Out[Index] = static_cast<float>(SignExtend24(Raw)) * GN24BitInv;
		}
	}
	else
	{
		for (int32 Index = 0; Index < SampleCount; ++Index)
		{
			const uint8* const P = Src + (Index * 4);
			const uint32 Raw = static_cast<uint32>(P[0])
				| (static_cast<uint32>(P[1]) << 8)
				| (static_cast<uint32>(P[2]) << 16)
				| (static_cast<uint32>(P[3]) << 24);
			Out[Index] = static_cast<float>(AsSigned<int32>(Raw)) * GN32BitInv;
		}
	}

	return true;
}

// =========================================================================
// UGNFloatProceduralWave
// =========================================================================

UGNFloatProceduralWave::UGNFloatProceduralWave(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

Audio::EAudioMixerStreamDataFormat::Type UGNFloatProceduralWave::GetGeneratedPCMDataFormat() const
{
	// Read by QueueAudio to pick the payload width, and by the mixer source
	// buffer to decide between the int16 decode path and the float one. The
	// comment on the base declaration notes the legacy engine was int16-only;
	// there is no such engine left to fall back to.
	return Audio::EAudioMixerStreamDataFormat::Float;
}

// =========================================================================
// UGNAudio24Subsystem
// =========================================================================

void UGNAudio24Subsystem::Deinitialize()
{
	// The cache is the only thing holding a queued voice against the collector,
	// so it is emptied here and nowhere earlier.
	VoiceCache.Empty();
	Super::Deinitialize();
}

int32 UGNAudio24Subsystem::GetGNEngineMaxChannels()
{
	// MAX_AUDIOCHANNELS, AudioDefines.h:10, described there as the maximum
	// channel count settable through ini. The live device count is a different
	// number: FAudioDevice::GetMaxChannels() (AudioDevice.h:652) is scaled by
	// AudioChannelCountCVar and MaxChannelsScale at call time, and reaching it
	// would mean going through the global engine pointer this module does not
	// use.
	return MAX_AUDIOCHANNELS;
}

bool UGNAudio24Subsystem::IsHighPrecisionPathAvailable()
{
	// The float sink is FMixerSourceBuffer::DoProceduralRendering, which is
	// compiled unconditionally into the mixer, so there is no build
	// configuration in which this path is unavailable. What can be unavailable
	// is the process rendering audio at all.
	return FApp::CanEverRenderAudio();
}

bool UGNAudio24Subsystem::GetWaveInfo(const FString& FilePath, FGNWaveInfo& OutInfo, FString& OutError) const
{
	return FGNWaveReader::ReadHeader(FilePath, OutInfo, OutError);
}

USoundWaveProcedural* UGNAudio24Subsystem::CreateFloatVoiceFrom24BitWave(const FString& FilePath, FString& OutError, float& OutDurationSeconds)
{
	OutError.Reset();
	OutDurationSeconds = 0.0f;

	if (const TObjectPtr<USoundWaveProcedural>* const Cached = VoiceCache.Find(FilePath))
	{
		if (USoundWaveProcedural* const Voice = Cached->Get())
		{
			OutDurationSeconds = Voice->Duration;
			// No rate here: USoundWave exposes no public sample-rate getter (the
			// GetSampleRate() at SoundWave.h:1629 belongs to FSoundWaveData), and
			// the rate was already logged when the voice was built.
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] audio24 cache hit file=%s seconds=%.4f ch=%d"),
				*FPaths::GetCleanFilename(FilePath), OutDurationSeconds, Voice->NumChannels);
			return Voice;
		}
		VoiceCache.Remove(FilePath);
	}

	if (!IsHighPrecisionPathAvailable())
	{
		OutError = TEXT("this process cannot render audio (FApp::CanEverRenderAudio() is false)");
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio24 refuse file=%s reason=%s"), *FPaths::GetCleanFilename(FilePath), *OutError);
		return nullptr;
	}

	FGNWaveInfo Info;
	if (!FGNWaveReader::ReadHeader(FilePath, Info, OutError))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio24 refuse file=%s reason=%s"),
			*FPaths::GetCleanFilename(FilePath), *OutError);
		return nullptr;
	}

	TArray<float> Samples;
	if (!FGNWaveReader::ReadInterleavedFloats(FilePath, Info, Samples, OutError))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio24 refuse file=%s reason=%s"),
			*FPaths::GetCleanFilename(FilePath), *OutError);
		return nullptr;
	}

	if (!FMath::IsNearlyEqual(static_cast<float>(Info.SampleRate), TargetSampleRate))
	{
		// The wave is built at the file's own rate. Converting to
		// TargetSampleRate here would throw away the high-rate detail the
		// 24-bit source was kept for, and the mixer resamples on its own terms
		// anyway.
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio24 rate-mismatch file_hz=%d target_hz=%.0f file=%s"),
			Info.SampleRate, TargetSampleRate, *FPaths::GetCleanFilename(FilePath));
	}

	UGNFloatProceduralWave* const Voice = NewObject<UGNFloatProceduralWave>(this);
	Voice->SetSampleRate(static_cast<uint32>(Info.SampleRate));
	Voice->NumChannels = Info.NumChannels;
	Voice->Duration = static_cast<float>(Info.NumFrames) / static_cast<float>(Info.SampleRate);
	Voice->SoundGroup = SOUNDGROUP_Voice;
	Voice->bCanProcessAsync = true;
	// Queued as float: QueueAudio copies the bytes into its own TArray, so the
	// local Samples array is free the moment this returns. ReadInterleavedFloats
	// already bounded the count so the byte total cannot overflow the int32.
	Voice->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()),
		static_cast<int32>(Samples.Num() * sizeof(float)));

	OutDurationSeconds = Voice->Duration;
	VoiceCache.Add(FilePath, Voice);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] audio24 voice ok file=%s rate=%d ch=%d bits=%d float=%d frames=%d seconds=%.4f samples=%d"),
		*FPaths::GetCleanFilename(FilePath), Info.SampleRate, Info.NumChannels, Info.BitsPerSample,
		Info.bIsFloat ? 1 : 0, Info.NumFrames, OutDurationSeconds, Samples.Num());
	return Voice;
}
