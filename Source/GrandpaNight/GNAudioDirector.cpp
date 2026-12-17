// Night with Grandpa — ambience / SFX director implementation.
//
// See GNAudioDirector.h for the format contract, the voice cap reasoning, and
// why the 44 TTS lines are structurally unreachable from this file.

#include "GNAudioDirector.h"

// FAudioParameter, for the MetaSound contract probe and the named parameter
// writes. AudioExtensions is already a linked module of this project
// (GrandpaNight.Build.cs:129 explains why: IAudioProxyInitializer's symbols),
// and it is a PUBLIC dependency of Engine too, so this header resolves without
// any Build.cs change.
#include "AudioParameter.h"
#include "Character/GNCharacter.h"
#include "Components/AudioComponent.h"
#include "Engine/Attenuation.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GNGameUserSettings.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GNAudio24.h"
#include "GNSpatialDownmix.h"
#include "GNUIStatics.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
// UE_REAL_TO_FLOAT, used in ApplySpatialAttenuation to mirror the engine's own
// FSoundAttenuationSettings constructor formula (SoundAttenuation.cpp:75-76)
// verbatim. It happens to be reachable transitively via SoundAttenuation.h today;
// naming it means the reverb ramp does not silently change type if that stops.
#include "Misc/LargeWorldCoordinates.h"
#include "Misc/Paths.h"
#include "Sound/SoundAttenuation.h"
// USoundBase, for the MetaSound seam: the asset is held as USoundBase* and
// classified/probed through the two Engine-level virtuals
// (IsParameterValid, SoundBase.h:400) so this module never names a
// MetasoundEngine class and never needs that module in Build.cs.
#include "Sound/SoundBase.h"
#include "Sound/SoundWaveProcedural.h"
#include "Stats/Stats.h"

DEFINE_LOG_CATEGORY(LogGNLog);

// =========================================================================
// Constants
// =========================================================================

namespace GNDirectorPrivate
{
	/** Bytes per second of one 16-bit sample per channel. */
	FORCEINLINE int32 BytesPerSecond(int32 SampleRate, int32 Channels)
	{
		return SampleRate * Channels * 2;
	}

	/**
	 * Bytes a decoded clip actually holds: BOTH copies.
	 *
	 * A 24-bit source keeps the narrowed 16-bit Pcm (so the loop pump can fall
	 * back) AND the full-precision FloatPcm (what actually plays). The music
	 * cache used to count only Pcm, so MaxMusicCacheMb = 48 enforced ~100-140 MB
	 * of real PCM and the trim reported before/after numbers that were about a
	 * third of the truth. Every accounting site goes through this one function.
	 */
	FORCEINLINE int64 ClipMemoryBytes(const FGNDirectorClip& Clip)
	{
		return static_cast<int64>(Clip.Pcm.Num())
			+ static_cast<int64>(Clip.FloatPcm.Num()) * static_cast<int64>(sizeof(float));
	}

	FORCEINLINE float DbToLinear(float Db)
	{
		return FMath::Pow(10.0f, Db / 20.0f);
	}

	// --- WAV parsing -------------------------------------------------------
	//
	// GNVoiceSubsystem.cpp:75-205 has the same parser in an anonymous namespace,
	// so it cannot be reused, and extracting it would mean editing a file this
	// task may not touch. This is a second copy by constraint, not by choice.
	// It differs in two ways worth having:
	//   * it reads little-endian through FMemory::Memcpy instead of
	//     reinterpret_cast on a uint8*, which is unaligned and formally UB;
	//   * it reports the channel count instead of discarding it, so a future
	//     stereo bed cannot be silently played as if it were mono.
	// The "RIFF <size> WAVE" ordering trap that broke every voice line once
	// (documented at GNVoiceSubsystem.cpp:98-112) is preserved and re-commented.

	FORCEINLINE uint32 ReadU32Le(const uint8*& P)
	{
		uint32 V = 0;
		FMemory::Memcpy(&V, P, sizeof(V));
		P += sizeof(V);
		return V;
	}

	FORCEINLINE uint16 ReadU16Le(const uint8*& P)
	{
		uint16 V = 0;
		FMemory::Memcpy(&V, P, sizeof(V));
		P += sizeof(V);
		return V;
	}

	constexpr uint32 ChunkIdFmt = 0x20746D66;   // "fmt "
	constexpr uint32 ChunkIdData = 0x61746164;  // "data"

	/**
	 * 24-bit signed -> 16-bit signed, keeping the top two bytes.
	 *
	 * A 24-bit sample is stored little-endian as lo/mid/hi bytes, so the 16 bits
	 * that matter are the MID and HI bytes and the low byte is the fraction that
	 * does not fit. Dropping the low byte is a truncation, not a rounding — the
	 * worst case is half an LSB of 16-bit noise, which for a music bed at
	 * -18 dBFS is roughly -96 dBFS and therefore inaudible. The alternative,
	 * rounding on the low byte, would cost a branch per sample across 24 million
	 * samples per stereo cue for a difference nobody can hear; the truncation is
	 * the standard conversion and is what is done here.
	 */
	FORCEINLINE int16 Narrow24To16(const uint8* Sample)
	{
		return static_cast<int16>(static_cast<uint16>(Sample[1]) |
			(static_cast<uint16>(Sample[2]) << 8));
	}

	/**
	 * Parses a PCM WAV, accepting 16- or 24-bit, 1-8 channels.
	 *
	 * 24-bit support is ADDED 2026-09-28 because the music lane needed it: all
	 * 12 cues in Audio/Music/ are 48 kHz / 24-bit / stereo, and this parser
	 * hard-required 16 bits, so every music file was rejected at load. A 24-bit
	 * file is downconverted to 16 here, into OutPcm, so everything downstream
	 * (the Duration arithmetic in BytesPerSecond, USoundWaveProcedural's
	 * NumChannels, and the engine's own 16-bit gate) is unchanged and correct.
	 *
	 * @param OutSourceBitDepth 16 or 24 — what the FILE was, reported so the
	 *                           load log can distinguish a 24-bit master from a
	 *                           16-bit one.
	 */
	bool ParsePcmWav(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm, int32& OutSampleRate,
		int32& OutChannels, int32& OutSourceBitDepth)
	{
		OutPcm.Reset();
		OutSampleRate = 48000;
		OutChannels = 1;
		OutSourceBitDepth = 16;

		if (Bytes.Num() < 44)
		{
			return false;
		}

		const uint8* P = Bytes.GetData();
		const uint8* const End = P + Bytes.Num();

		// "RIFF" <u32 size> "WAVE" <chunks...>. The size field sits BETWEEN the
		// two tags: reading them as adjacent starts the chunk walk on the size.
		if (ReadU32Le(P) != 0x46464952u /* RIFF */)
		{
			return false;
		}
		ReadU32Le(P); // RIFF chunk size — occupies 4 bytes, value not needed
		if (ReadU32Le(P) != 0x45564157u /* WAVE */)
		{
			return false;
		}

		bool bFoundFmt = false;
		int32 BitsPerSample = 16;
		// A second pass is needed because in a canonical WAV the "data" chunk
		// comes AFTER "fmt ", but a chunked writer may emit them the other way
		// round and the depth is not known until "fmt " has been read. The raw
		// data is captured either way and converted once the header is complete.
		TArray<uint8> RawData;
		int32 RawChannels = 1;

		while (P + 8 <= End)
		{
			const uint32 ChunkId = ReadU32Le(P);
			const uint32 ChunkSize = ReadU32Le(P);

			// A lying size field must not walk the pointer past the buffer.
			if (static_cast<int64>(ChunkSize) > static_cast<int64>(End - P))
			{
				return false;
			}

			const uint8* const ChunkData = P;
			P += ChunkSize;

			// RIFF pads every odd-sized chunk with one byte that belongs to
			// neither chunk (the spec's word alignment). Skipping it is what the
			// voice parser does (GNVoiceSubsystem.cpp:143-146) and this parser
			// did NOT until w19: an odd-sized LIST or JUNK before "data" left P
			// one byte early, so the next chunk id was read as garbage and the
			// walk silently missed "data" — a refusal on a valid file whose only
			// symptom was "unreadable". No shipped clip hits it (measured
			// 2026-12-10: all 102 WAVs under Audio/Generated and top-level
			// Audio/Music carry a 16-byte fmt; the only two odd-sized chunks,
			// Footstep_StandingWater_01/02 under SFX_Batch2/_master24, are data
			// chunks that END their file, so no walk resumes past them); this is
			// the same latent class as D6's other two guards.
			if ((ChunkSize & 1u) != 0u && P < End)
			{
				++P;
			}

			if (ChunkId == ChunkIdFmt)
			{
				// A fmt chunk shorter than 16 bytes cannot hold the fields below,
				// and reading them anyway walks past the chunk into whatever
				// follows — a short fmt is how a truncated download presents. The
				// voice parser refuses the same way (GNVoiceSubsystem.cpp:153-156).
				if (ChunkSize < 16)
				{
					return false;
				}
				const uint8* Q = ChunkData;
				ReadU16Le(Q);                                  // wFormatTag: 1 = PCM, 65537 = extensible PCM
				OutChannels = static_cast<int32>(ReadU16Le(Q));
				OutSampleRate = static_cast<int32>(ReadU32Le(Q));
				ReadU32Le(Q);                                  // byte rate
				const int32 BlockAlign = static_cast<int32>(ReadU16Le(Q));
				BitsPerSample = static_cast<int32>(ReadU16Le(Q));
				// engine gate, see the header. 16 passes through untouched; 24 is
				// accepted and narrowed below because Audio/Music/ is 24-bit and
				// rejecting it made all 12 cues unloadable. Anything else (8-bit
				// PCM, 32-bit float, ADPCM) is refused rather than guessed at.
				if (BitsPerSample != 16 && BitsPerSample != 24)
				{
					return false;
				}
				// SoundWave.cpp caps an imported sound at SPEAKER_Count = 8 and
				// checks ChannelOffsets.Num() == SPEAKER_Count, so anything
				// outside 1..8 cannot be represented no matter what we do here.
				if (OutChannels < 1 || OutChannels > 8)
				{
					return false;
				}
				// BlockAlign is the file's own claim about its frame size, and
				// everything downstream (the 24-bit frame split, BytesPerSecond's
				// Duration arithmetic) assumes frames are exactly
				// Channels * BytesPerSample. A file whose header disagrees with
				// that is either lying or not the interleaved PCM it says it is;
				// both would play as noise at the wrong pitch. The voice parser
				// has the same guard (GNVoiceSubsystem.cpp:186-192).
				if (BlockAlign != OutChannels * (BitsPerSample / 8))
				{
					return false;
				}
				bFoundFmt = true;
			}
			else if (ChunkId == ChunkIdData)
			{
				RawData.Append(ChunkData, static_cast<int32>(ChunkSize));
			}
		}

		if (!bFoundFmt || OutSampleRate <= 0 || RawData.Num() == 0)
		{
			return false;
		}

		OutSourceBitDepth = BitsPerSample;
		RawChannels = OutChannels;

		if (BitsPerSample == 16)
		{
			// The generated lane: already the engine's format, so it is copied
			// byte for byte and Duration arithmetic is unchanged.
			OutPcm = MoveTemp(RawData);
			return true;
		}

		// 24-bit -> 16-bit. Interleaved, so one SAMPLE is 3 bytes and one FRAME is
		// 3 * channels. The destination holds one int16 per SAMPLE, i.e.
		// Frames * Channels * 2 bytes — not one per frame.
		//
		// This used to convert per FRAME: a one-int16-per-frame destination and a
		// source pointer advanced by 3 bytes per frame. On a stereo file that
		// reads channel 0 of frame N, then the interleaved bytes that belong to
		// channel 1 of frame N, and plays the pair as if it were a mono stream of
		// twice the rate: half length, wrong pitch, one channel gone. The shipped
		// receipt was exact — a 60 s stereo cue produced 5 760 000 B where the
		// interleaved payload is 11 520 000 B (`w49_beta1dev_drive1.log:1887`:
		// 5625 KB). The error was invisible for the first play only because
		// FloatPcm overwrote Duration; it was not invisible in PumpVoiceLoop,
		// which re-queues exactly this buffer.
		const int32 BytesPerSample = 3;
		const int32 FrameBytes = BytesPerSample * RawChannels;
		if (FrameBytes <= 0 || RawData.Num() < FrameBytes)
		{
			return false;
		}
		const int32 NumFrames = RawData.Num() / FrameBytes;
		const int64 TotalSamples = static_cast<int64>(NumFrames) * RawChannels;
		if (TotalSamples > MAX_int32 / 2)
		{
			return false;
		}
		OutPcm.SetNumUninitialized(static_cast<int32>(TotalSamples) * 2);

		const uint8* Src = RawData.GetData();
		uint8* Dst = OutPcm.GetData();
		for (int64 Index = 0; Index < TotalSamples; ++Index)
		{
			const int16 Narrowed = Narrow24To16(Src + Index * BytesPerSample);
			FMemory::Memcpy(Dst + Index * 2, &Narrowed, sizeof(int16));
		}
		return true;
	}

	// --- Clip registry ----------------------------------------------------
	//
	// Every one of the 52 clips in Audio/Generated/, by id (the file name
	// without ".wav"). Listing them explicitly rather than globbing the
	// directory means a renamed or deleted file shows up as an unresolvable id
	// in the log instead of silently vanishing from the mix, and it is the
	// reason a voice id ("ignat_01", "grandpa_03") cannot resolve: there is no
	// entry for it and ClipFilePath can only ever build a path under
	// Audio/Generated/.
	//
	// bLooped marks a circular timeline that PumpVoiceLoop re-queues. Six are the
	// ambience beds from MANIFEST.md §1 and the seventh is the carousel's night
	// loop (w20); every one of them passes the seam test, which is what makes a
	// sample-exact re-queue loop inaudible. The flag is the ONLY owner of
	// "re-queue me": a looped clip without it plays once and goes silent.

	struct FGNClipEntry
	{
		const TCHAR* Id;
		bool bLooped;
		EGNClipLane Lane;
	};

	const FGNClipEntry GClipTable[] =
	{
		// --- 6 looping ambience beds (MANIFEST.md §1, all PASS) ---
		{ TEXT("Park_Ambience"),       true, EGNClipLane::Generated },
		{ TEXT("Rain_Bed_Medium"),     true, EGNClipLane::Generated },
		{ TEXT("Rain_Bed_Heavy"),      true, EGNClipLane::Generated },
		{ TEXT("Wind_Bed_Low"),        true, EGNClipLane::Generated },
		{ TEXT("Wind_Bed_Gusty"),      true, EGNClipLane::Generated },
		{ TEXT("Factory_RoomTone"),    true, EGNClipLane::Generated },

		// --- 18 footsteps: 3 surfaces x 6 variants (MANIFEST.md §2) ---
		{ TEXT("Footstep_WetConcrete_01"), false, EGNClipLane::Generated }, { TEXT("Footstep_WetConcrete_02"), false, EGNClipLane::Generated },
		{ TEXT("Footstep_WetConcrete_03"), false, EGNClipLane::Generated }, { TEXT("Footstep_WetConcrete_04"), false, EGNClipLane::Generated },
		{ TEXT("Footstep_WetConcrete_05"), false, EGNClipLane::Generated }, { TEXT("Footstep_WetConcrete_06"), false, EGNClipLane::Generated },
		{ TEXT("Footstep_Gravel_01"),      false, EGNClipLane::Generated }, { TEXT("Footstep_Gravel_02"),      false, EGNClipLane::Generated },
		{ TEXT("Footstep_Gravel_03"),      false, EGNClipLane::Generated }, { TEXT("Footstep_Gravel_04"),      false, EGNClipLane::Generated },
		{ TEXT("Footstep_Gravel_05"),      false, EGNClipLane::Generated }, { TEXT("Footstep_Gravel_06"),      false, EGNClipLane::Generated },
		{ TEXT("Footstep_MetalGrate_01"),  false, EGNClipLane::Generated }, { TEXT("Footstep_MetalGrate_02"),  false, EGNClipLane::Generated },
		{ TEXT("Footstep_MetalGrate_03"),  false, EGNClipLane::Generated }, { TEXT("Footstep_MetalGrate_04"),  false, EGNClipLane::Generated },
		{ TEXT("Footstep_MetalGrate_05"),  false, EGNClipLane::Generated }, { TEXT("Footstep_MetalGrate_06"),  false, EGNClipLane::Generated },

		// --- 11 props (MANIFEST.md §2) ---
		{ TEXT("Metal_Creak_01"), false, EGNClipLane::Generated }, { TEXT("Metal_Creak_02"), false, EGNClipLane::Generated }, { TEXT("Metal_Creak_03"), false, EGNClipLane::Generated },
		{ TEXT("Door_Swing"),      false, EGNClipLane::Generated }, { TEXT("Chain_Rattle"),   false, EGNClipLane::Generated }, { TEXT("Valve_Hiss"),     false, EGNClipLane::Generated },
		{ TEXT("Ratchet_Clank"),   false, EGNClipLane::Generated }, { TEXT("Paper_Rustle"),   false, EGNClipLane::Generated }, { TEXT("Glass_Break"),    false, EGNClipLane::Generated },
		{ TEXT("Bucket_Drop"),    false, EGNClipLane::Generated }, { TEXT("Ladder_Rung"),    false, EGNClipLane::Generated },

		// --- 4 stingers (MANIFEST.md §2) ---
		{ TEXT("Stinger_Approach"),   false, EGNClipLane::Generated },
		{ TEXT("Stinger_Whisper"),    false, EGNClipLane::Generated },
		{ TEXT("Stinger_Jumpscare"), false, EGNClipLane::Generated },
		{ TEXT("Stinger_Death"),     false, EGNClipLane::Generated },

		// --- 8 Endo layers (MANIFEST.md §2) ---
		{ TEXT("Endo_Step_Metal_01"), false, EGNClipLane::Generated }, { TEXT("Endo_Step_Metal_02"), false, EGNClipLane::Generated },
		{ TEXT("Endo_Step_Metal_03"), false, EGNClipLane::Generated }, { TEXT("Endo_Step_Metal_04"), false, EGNClipLane::Generated },
		{ TEXT("Endo_Servo_Whine"),   false, EGNClipLane::Generated }, { TEXT("Endo_Jaw_Open"),       false, EGNClipLane::Generated },
		{ TEXT("Endo_Jaw_Clack"),     false, EGNClipLane::Generated }, { TEXT("Endo_Metal_Impact"),   false, EGNClipLane::Generated },

		// --- 2 thunder one-shots (MANIFEST.md §2) ---
		// Wired as reachable one-shots, deliberately NOT scheduled: a thunder
		// roll wants weather state the project does not have, and a timer here
		// would be a guess. PlayOneShot("Distant_Thunder_Close") fires it.
		{ TEXT("Distant_Thunder"),       false, EGNClipLane::Generated },
		{ TEXT("Distant_Thunder_Close"), false, EGNClipLane::Generated },

		// --- 3 carousel cues (w20) ---
		// GDD.md:69, :225 and :227 name the carousel as a SOUND SOURCE, not
		// scenery: it creaks in time with steps nobody can see (:69), spins up
		// under CS_INTRO (:225) and stops under CS_FINALE (:227). The five files
		// were generated in Batch2; three ship here and the two extras
		// (Carousel_HorseCreak, Carousel_OrganStrain) stay candidates, i.e. NOT
		// registered — an id with no row cannot be played by accident.
		//
		// Running is the ONLY looped one. It is 8 s = 4 revolutions at 0.5 rev/s
		// and its seam measures 0.0149, the 73.8th percentile of its own adjacent
		// sample deltas (w19 receipt §8), so the circular re-queue IS the loop —
		// the same mechanism as the six beds, not a different one.
		{ TEXT("Carousel_SpinUp"),  false, EGNClipLane::Generated },
		{ TEXT("Carousel_Running"), true,  EGNClipLane::Generated },
		{ TEXT("Carousel_Stop"),    false, EGNClipLane::Generated },

		// =================================================================
		// MUSIC LANE — Audio/Music/, 12 cues, 48 kHz / 24-bit / stereo.
		//
		// ADDED 2026-09-28. Before this lane existed the whole music folder was
		// unreachable from the engine: ClipFilePath could only spell a path
		// under Audio/Generated/, so all 12 cues — the two ambience beds, both
		// chases, the three cutscene cues, the three death/win stingers and the
		// menu title — were dead content. A second blocker sat behind the first:
		// every one of them is 24-BIT, and the parser required 16. Both are fixed
		// (EGNClipLane, Narrow24To16).
		//
		// bLooped means "re-queued on a circular timeline by PumpVoiceLoop", and
		// it is set here for a REASON, not copied from the generator: the five
		// bed-ish cues are looped, the seven stingers and cutscene cues play
		// once. The one place this is arguable is CS_FINALE_Escape_Dawn, which
		// the music lane marked loopable on its own judgement
		// (Research/music_generation_2026-09-28.md:119-124) — a 86 s credits cue
		// that restarts into its own opening. It is treated as a ONE-SHOT here
		// because it is the credits bed, and a credits cue that loops is a bug.
		// If the owner wants it to loop under the credits, that is a one-word
		// change in this table.
		// =================================================================
		{ TEXT("MUS_Ambient_Park"),            true,  EGNClipLane::Music },
		{ TEXT("MUS_Ambient_Factory"),         true,  EGNClipLane::Music },
		{ TEXT("MUS_Chase_1"),                 true,  EGNClipLane::Music },
		{ TEXT("MUS_Chase_2"),                 true,  EGNClipLane::Music },
		{ TEXT("MUS_Menu_Title"),              true,  EGNClipLane::Music },
		{ TEXT("CS_INTRO_Arrival"),            false, EGNClipLane::Music },
		{ TEXT("CS_MIDPOINT_Discovery"),       false, EGNClipLane::Music },
		{ TEXT("CS_FINALE_Escape_Dawn"),       false, EGNClipLane::Music },
		{ TEXT("STG_Jumpscare"),               false, EGNClipLane::Music },
		{ TEXT("STG_Death"),                   false, EGNClipLane::Music },
		{ TEXT("STG_Lose"),                    false, EGNClipLane::Music },
		{ TEXT("STG_Win_Dawn"),                false, EGNClipLane::Music },
	};

	constexpr int32 GClipTableCount = UE_ARRAY_COUNT(GClipTable);

	/** Clamp on the one-shot ring. 3 beds x 2 + this = 18 of AudioMaxChannels' 32. */
	constexpr int32 GOneShotPoolSize = 12;

	/** FName of the footstep variant prefix for a surface. */
	FName SurfaceToPrefix(EGNSurface Surface)
	{
		switch (Surface)
		{
		case EGNSurface::WetConcrete: return FName(TEXT("Footstep_WetConcrete"));
		case EGNSurface::Gravel:      return FName(TEXT("Footstep_Gravel"));
		case EGNSurface::MetalGrate:  return FName(TEXT("Footstep_MetalGrate"));
		default:                      return NAME_None;
		}
	}

	// --- MetaSound seam (w19) ---------------------------------------------
	//
	// The contract is 8 parameter SLOTS over 7 distinct NAMES, from
	// Research/audio_execution_plan.md:63-68. It is 8-vs-7 only because
	// InThreatState appears on two rows (footstep and whisper); every other
	// slot is its own name. The types below are the plan's, and they matter
	// twice: the probe that decides whether a family is usable passes the same
	// type the play will set, because UMetaSoundSource's IsParameterValid
	// override checks a parameter against the declared data type's parsability
	// (MetasoundSource.cpp:1583-1616), not just the name.

	struct FGNMetaSoundContractSlot
	{
		const TCHAR* Name;
		bool bFloat;
	};

	/**
	 * One MetaSound family: its asset, its contract, and whether the graph has
	 * to declare at least one contract name before the family is allowed to
	 * play.
	 *
	 * bContractGated is the safe-degradation rule, and it differs by family on
	 * purpose:
	 *
	 *  - Footstep and Ambience are USELESS without their inputs. The shipped
	 *    MS_GN_Footstep is a zero-input one-wave passthrough; wiring that into
	 *    the per-footstep path would spin up a graph per step for zero audible
	 *    change, which design_metasound.md §5.4 names as a non-goal. So these
	 *    two fall back to the loose WAV path until a graph declares an input.
	 *  - Whisper and Stinger are ONE ASSET PER STINGER by design (§3.2): the
	 *    graph IS the identity and InVariant is only an optional selector. A
	 *    zero-input Stinger graph that plays the right wave is correct, so
	 *    their gate is the asset, not the input list.
	 */
	struct FGNMetaSoundFamilyDef
	{
		const TCHAR* FamilyName;
		const TCHAR* AssetName;
		const FGNMetaSoundContractSlot* Slots;
		int32 NumSlots;
		bool bContractGated;
	};

	const FGNMetaSoundContractSlot GFootstepContract[] =
	{
		{ TEXT("InSurface"),     false },
		{ TEXT("InThreatState"), false },
		{ TEXT("InIntensity"),   true  },
	};

	const FGNMetaSoundContractSlot GWhisperContract[] =
	{
		{ TEXT("InThreatState"), false },
		{ TEXT("InAggression"),  true  },
	};

	const FGNMetaSoundContractSlot GStingerContract[] =
	{
		{ TEXT("InVariant"), false },
	};

	const FGNMetaSoundContractSlot GAmbienceContract[] =
	{
		{ TEXT("InStormIntensity"), true },
		{ TEXT("InThreatTension"),  true },
	};

	const FGNMetaSoundFamilyDef GMetaSoundFamilyDefs[] =
	{
		{ TEXT("Footstep"), TEXT("MS_GN_Footstep"), GFootstepContract, UE_ARRAY_COUNT(GFootstepContract), true  },
		{ TEXT("Whisper"),  TEXT("MS_GN_Stinger_Whisper"),  GWhisperContract,  UE_ARRAY_COUNT(GWhisperContract),  false },
		{ TEXT("Stinger"),  TEXT("MS_GN_Stinger_Jumpscare"), GStingerContract,  UE_ARRAY_COUNT(GStingerContract),  false },
		{ TEXT("Ambience"), TEXT("MS_GN_Ambience"), GAmbienceContract, UE_ARRAY_COUNT(GAmbienceContract), true  },
	};

	constexpr int32 GMetaSoundFamilyCount = UE_ARRAY_COUNT(GMetaSoundFamilyDefs);

	/**
	 * Stinger clip -> per-stinger asset.
	 *
	 * The four MS_GN_Stinger_* assets were authored 2026-12-09 by the editor
	 * lane, each binding its own Stinger_* wave with no InVariant input. They
	 * are what design_metasound.md §3.2 calls "one asset per stinger", and a
	 * routed clip whose own asset is missing plays the loose WAV — never a
	 * second stinger's family asset (the w19 second chance was removed in w21).
	 * The two legacy family assets are retired: the Whisper/Stinger family rows
	 * above resolve to the per-stinger replacements, so NO code path loads them.
	 *
	 * A clip with no row here is not an error — PlayOneShot's loose path is
	 * the shipped behaviour and stays the default for every other clip.
	 */
	struct FGNMetaSoundClipRoute
	{
		const TCHAR* ClipId;
		const TCHAR* AssetName;
		EGNMetaSoundFamily Family;
	};

	const FGNMetaSoundClipRoute GMetaSoundClipRoutes[] =
	{
		{ TEXT("Stinger_Approach"),  TEXT("MS_GN_Stinger_Approach"),  EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Death"),     TEXT("MS_GN_Stinger_Death"),     EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Jumpscare"), TEXT("MS_GN_Stinger_Jumpscare"), EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Whisper"),   TEXT("MS_GN_Stinger_Whisper"),   EGNMetaSoundFamily::Whisper },
	};

	constexpr int32 GMetaSoundClipRouteCount = UE_ARRAY_COUNT(GMetaSoundClipRoutes);

	// The family table is indexed by the enum's ordinal, so a reorder in the
	// header must fail here rather than silently play a stinger as a footstep.
	static_assert(static_cast<int32>(EGNMetaSoundFamily::Footstep) == 0, "GMetaSoundFamilyDefs[0] must be Footstep");
	static_assert(static_cast<int32>(EGNMetaSoundFamily::Whisper)  == 1, "GMetaSoundFamilyDefs[1] must be Whisper");
	static_assert(static_cast<int32>(EGNMetaSoundFamily::Stinger)  == 2, "GMetaSoundFamilyDefs[2] must be Stinger");
	static_assert(static_cast<int32>(EGNMetaSoundFamily::Ambience) == 3, "GMetaSoundFamilyDefs[3] must be Ambience");

	const FGNMetaSoundFamilyDef& MetaSoundDef(EGNMetaSoundFamily Family)
	{
		// Clamped, not merely checked: in a Shipping build check() compiles
		// out, and a bad enum value must not index past the table.
		const int32 Index = FMath::Clamp(static_cast<int32>(Family), 0, GMetaSoundFamilyCount - 1);
		return GMetaSoundFamilyDefs[Index];
	}

	/**
	 * The display name for a log line keyed by ASSET name (w21).
	 *
	 * ResolveMetaSoundAsset works on asset names, not on the enum — a per-stinger
	 * asset (`MS_GN_Stinger_Approach`) is not a family row at all. The miss line
	 * still has to read `family=Footstep` for the footstep asset (the w19 tests
	 * grep that), so the four family assets report their family name and every
	 * other asset reports its own name.
	 */
	FString MetaSoundFamilyNameForAsset(const FName& AssetName)
	{
		for (int32 Index = 0; Index < GMetaSoundFamilyCount; ++Index)
		{
			if (AssetName == FName(GMetaSoundFamilyDefs[Index].AssetName))
			{
				return FString(GMetaSoundFamilyDefs[Index].FamilyName);
			}
		}
		return AssetName.ToString();
	}
}

// =========================================================================
// Lifecycle
// =========================================================================

void UGNAudioDirector::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	KnownClips.Reserve(GNDirectorPrivate::GClipTableCount);
	int32 GeneratedCount = 0;
	int32 MusicCount = 0;
	for (int32 Index = 0; Index < GNDirectorPrivate::GClipTableCount; ++Index)
	{
		const GNDirectorPrivate::FGNClipEntry& Entry = GNDirectorPrivate::GClipTable[Index];
		FGNDKnownClip Known;
		Known.bLooped = Entry.bLooped;
		Known.Lane = Entry.Lane;
		KnownClips.Add(FName(Entry.Id), Known);
		Entry.Lane == EGNClipLane::Music ? ++MusicCount : ++GeneratedCount;
	}

	BedChannels.SetNum(static_cast<uint8>(EGNAmbienceChannel::Count));
	OneShots.SetNum(GNDirectorPrivate::GOneShotPoolSize);

	BuildFootstepTable();

	// THE OUTPUT STAGE. Attached here, once, on purpose.
	//
	// GNSpatialDownmix is a channel-count crossover: a binaural fold for
	// headphones, an LFE-managed matrix fold for speakers, and a bypass when the
	// device is already surround. ⛔ IT NEVER PROCESSES A SAMPLE ON THIS HOST —
	// measured 2026-12-09 by the audio-spatial lane: the engine slaves every
	// submix's width to the endpoint's (FMixerSubmix::NumChannels =
	// MixerDevice->GetNumDeviceChannels(), AudioMixerSubmix.cpp:473/:487/:1350;
	// block fill at :1589-1590/:1938), so the crossover resolves to a bit-exact
	// copy. The project's real binaural layer is Resonance Audio
	// (Config/DefaultEngine.ini:29). The stage is attached anyway because it is
	// the diagnostic seam (DescribeGNSpatialOutputState) and the only code in
	// the project that would fold a genuinely wider submix — a per-voice panner
	// still could not, because the fold has to happen after the mixer has summed
	// the bus. Status of record: GNSpatialDownmix.h:3-26.
	//
	// nullptr is the master submix (UGNSpatialDownmix.h:505-516). The call is
	// idempotent-by-intent, not by construction: attaching twice puts two
	// identical kernels on the chain, which is why it is here in Initialize and
	// nowhere else. A failure is LOGGED and not fatal — an unresolvable audio
	// device at this point in startup must not stop the game from booting, and
	// the log line is what tells an acceptance pass why the fold is missing.
	{
		const bool bOutputStageAttached = UGNSpatialDownmixLibrary::AttachToMasterSubmix(nullptr);
		// DescribeGNSpatialOutputState already carries the mode, the resolved mode,
		// the real device width, the fold target and the bypass verdict
		// (GNSpatialDownmix.h:522-528), so this one line is the whole diagnosis
		// and a screenshot of it is the evidence.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] output stage %s device_channels=%d state=[%s]"),
			bOutputStageAttached ? TEXT("attached") : TEXT("FAILED"),
			UGNSpatialDownmixLibrary::GetGNActiveDeviceChannelCount(),
			*UGNSpatialDownmixLibrary::DescribeGNSpatialOutputState());
	}

	int32 FootstepVariantCount = 0;
	int32 PopulatedSurfaces = 0;
	for (const TArray<FName>& Variants : FootstepVariants)
	{
		FootstepVariantCount += Variants.Num();
		PopulatedSurfaces += Variants.Num() > 0 ? 1 : 0;
	}

	// Deterministic on purpose: an audio acceptance pass has to be repeatable
	// to chase down a machine-gun footstep. GNThreat.h:302-303 uses the same
	// per-instance-stream approach so the global FMath::Rand stream that the AI
	// and the character also draw from is never perturbed by audio.
	RandStream.Initialize(static_cast<int32>(FCrc::StrCrc32(TEXT("GNAudioDirector.v1"))));

	// No audio is touched here. Every WAV is read on first use, so subsystem
	// construction stays free; the beds load on the first tick that has a world
	// (see Tick) and one-shots load when they are first asked for.
	bInitialized = true;

	// D2: hook world cleanup before any voice exists. Pooled components are
	// outered to the world they play in (StartClipOnVoice, :3219, and
	// StartMetaSoundOnVoice, :2253) and nothing else unregisters them on a
	// LEVEL TRAVEL: UEngine::LoadMap tears the world down
	// (UnrealEngine.cpp:15674) without UGameInstance::Shutdown, the only
	// caller of SubsystemCollection.Deinitialize (GameInstance.cpp:167).
	// Subscribed here, never in the constructor — a CDO must register nothing
	// (the same discipline the FTickableGameObject note above records).
	if (!WorldCleanupHandle.IsValid())
	{
		WorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddUObject(
			this, &UGNAudioDirector::HandleWorldCleanup);
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] director up: registry=%d clips (generated=%d music=%d), footstep variants=%d over %d surfaces, one-shot pool=%d, beds=%d, spatial=%d, path=%s"),
		KnownClips.Num(),
		GeneratedCount,
		MusicCount,
		FootstepVariantCount,
		PopulatedSurfaces,
		OneShots.Num(),
		BedChannels.Num(),
		IsSpatializationEnabled() ? 1 : 0,
		*FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()));
}

void UGNAudioDirector::Deinitialize()
{
	// The listener override lives on the APlayerController, which OUTLIVES this
	// subsystem, so it has to be released here or the next phase's audio stays
	// pinned to a pawn from the old one.
	if (APlayerController* PC = ResolveLocalPlayerController())
	{
		PC->ClearAudioListenerOverride();
	}
	ListenerTarget.Reset();
	ListenerActor.Reset();

	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		DestroyVoice(Channel.Incoming);
		DestroyVoice(Channel.Outgoing);
	}
	for (FGNDirectorVoice& Voice : OneShots)
	{
		DestroyVoice(Voice);
	}
	BedChannels.Reset();
	OneShots.Reset();

	ClipCache.Reset();
	KnownClips.Reset();
	FootstepVariants.Reset();
	DestroyVoice(MusicChannel.Incoming);
	DestroyVoice(MusicChannel.Outgoing);
	DestroyVoice(CarouselVoice);
	bEarMode = false;
	bMixStarted = false;
	bInitialized = false;

	// The subscription must not outlive the subsystem: the next world teardown
	// would call into a dead object. The sweep above stays the final net for the
	// quit path (GameInstance::Shutdown runs this before the world cleanup,
	// GameEngine.cpp:1394); a level travel is covered by the handler.
	if (WorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(WorldCleanupHandle);
		WorldCleanupHandle.Reset();
	}

	Super::Deinitialize();
}

void UGNAudioDirector::HandleWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (!World)
	{
		// The engine's broadcast always passes a world (World.cpp:6326); a null
		// here would only make the sweep below compare every voice to nullptr.
		return;
	}

	// DESTROY, not forget. These components have no owning actor, so
	// UWorld::ClearWorldComponents cannot unregister them — that is the engine's
	// own wording for this defect ("registered in the world without being owned
	// by an actor and never unregistered", World.cpp:6256). Destroying them from
	// this broadcast is both timely and safe:
	//   * it fires at the TOP of UWorld::CleanupWorldInternal (World.cpp:6326),
	//     while the scene is still whole — ReleaseScene has not run yet;
	//   * UActorComponent::DestroyComponent unregisters synchronously
	//     (ActorComponent.cpp:2180-2183 -> UnregisterComponent ->
	//     ExecuteUnregisterEvents, which destroys the render state), i.e. exactly
	//     the two-part predicate ValidateComponentsRegistration reads;
	//   * the validator itself runs at the END of the same cleanup
	//     (World.cpp:6496), long after this returns.
	// Only voices whose component belongs to the cleaned world are touched: a PIE
	// world being cleaned must not silence a voice that lives in another world.
	auto DestroyIfInWorld = [this, World](FGNDirectorVoice& Voice)
	{
		if (UAudioComponent* Component = Voice.Component.Get())
		{
			if (Component->GetWorld() == World)
			{
				DestroyVoice(Voice);
			}
		}
	};

	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		DestroyIfInWorld(Channel.Incoming);
		DestroyIfInWorld(Channel.Outgoing);
	}
	for (FGNDirectorVoice& Voice : OneShots)
	{
		DestroyIfInWorld(Voice);
	}
	DestroyIfInWorld(MusicChannel.Incoming);
	DestroyIfInWorld(MusicChannel.Outgoing);
	DestroyIfInWorld(CarouselVoice);
}

// =========================================================================
// Tick
// =========================================================================

TStatId UGNAudioDirector::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGNAudioDirector, STATGROUP_Tickables);
}

bool UGNAudioDirector::IsTickable() const
{
	// Between Initialize and Deinitialize only. FTickableGameObject registers in
	// its CONSTRUCTOR, so a UCLASS CDO is a registered tickable for the whole
	// class lifetime — and Initialize is never called on a CDO, so bInitialized
	// is exactly the flag that keeps it out. Without this the editor's class
	// default object would re-apply the console variable and re-resolve worlds
	// on behalf of every world that loads the module.
	return bInitialized;
}

UWorld* UGNAudioDirector::GetTickableGameObjectWorld() const
{
	// Lets the engine skip the tick entirely in contexts with no world (editor
	// utility worlds, transitional teardown frames), which also covers the CDO
	// a level above.
	return GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr;
}

// No DeltaTime: every ramp in this file is driven by the audio thread's own
// faders (UAudioComponent::FadeIn/FadeOut) or by FPlatformTime, never by a
// per-frame volume write, so a frame delta has nothing to scale.
void UGNAudioDirector::Tick(float /*DeltaTime*/)
{
	// The beds start on their own rather than waiting for a threat report:
	// Grandpas are spawned per phase and a player can stand in the rain for a
	// while before one exists, and "no threat yet" is still a state that has to
	// sound like something. Wander is that state.
	//
	// SyncMixWorld runs every frame, not only before the first start, because a
	// level travel can land between two Ticks and the stale-mix reset has to
	// happen before anything below touches a voice.
	UWorld* const MixWorldNow = SyncMixWorld();
	if (!bMixStarted && MixWorldNow != nullptr)
	{
		SetThreatState(EGNThreatAudioState::Wander);
	}

	UpdateListener();
	// Before the pumps, so a slider moved this frame is already in the gain the
	// pumps re-apply. See RefreshPlayerMusicTrim: it is a compare-and-return on
	// every frame the value did not move.
	RefreshPlayerMusicTrim();
	PumpBedLoops();
	// The music bus is a looped bed like any other and starves the same way if
	// nobody re-queues it: a 60 s chase cue played once through a
	// USoundWaveProcedural FIFO runs dry after the samples that were queued at
	// load are consumed. PumpVoiceLoop is a no-op for a non-looped voice, so this
	// also covers the crossfade's outgoing music voice for free.
	PumpVoiceLoop(MusicChannel.Incoming);
	PumpVoiceLoop(MusicChannel.Outgoing);
	// The carousel's night loop is an 8 s circular buffer and starves exactly
	// like a bed if nobody re-queues it. It lives on its OWN voice, not on a bed
	// channel and not on the one-shot ring: the beds are dry 2D by design while
	// the carousel is a point source (GDD.md:170), and a ring slot would be
	// stolen by the player's own footsteps. See PlayCarouselCue.
	PumpVoiceLoop(CarouselVoice);
	RetireFinishedBedFades();

	// LAST, and the ordering is the reason. Everything above it is starvation
	// insurance for a looped bed — a bed that runs dry audibly DROPS OUT — while a
	// footstep that is one frame late is a footstep a fraction of a stride out of
	// phase with the leg. So the two must never contend for the frame: if the
	// beds are re-queued first, a slow frame delays a footstep, and if the
	// footstep goes first, a slow frame starves a bed. The first-ever call also
	// has to come after SetThreatState above, because that is what brings the
	// mixer up, and a step played into a mixer that has not started is a step
	// that competes with the bed voices for the one-shot pool.
	EmitPlayerFootsteps();
}

// =========================================================================
// Ambience mixer
// =========================================================================

void UGNAudioDirector::BuildStateMix(EGNThreatAudioState State, FGNStateMix& OutMix) const
{
	using namespace GNDirectorPrivate;

	const FName ParkAmbience(TEXT("Park_Ambience"));
	const FName RainMedium(TEXT("Rain_Bed_Medium"));
	const FName RainHeavy(TEXT("Rain_Bed_Heavy"));
	const FName WindLow(TEXT("Wind_Bed_Low"));
	const FName WindGusty(TEXT("Wind_Bed_Gusty"));
	const FName RoomTone(TEXT("Factory_RoomTone"));

	OutMix = FGNStateMix();
	OutMix.StingerId = NAME_None;
	OutMix.StingerGainDb = 0.0f;

	// Gains are set so the summed power of the concurrent beds lands on a
	// deliberate arc rather than each bed being mixed by eye. Computed from the
	// measured RMS in MANIFEST.md §2 as an incoherent power sum, 10log10 of
	// (sum of 10^(rms+db)/10):
	//
	//   Wander   Park -33.64@-6  + Wind_Low -32.19@-9            = -37.3 dBFS
	//   Stalk    Rain_Med -36.00@-5 + Wind_Low -32.19@-6
	//            + Room -33.99@-12                                   = -35.9 dBFS
	//   Charge   Rain_Hvy -29.98@-3 + Wind_Gusty -29.60@-5
	//            + Room -33.99@-14                                  = -30.6 dBFS
	//   Attack   Rain_Hvy -29.98@0  + Wind_Gusty -29.60@-2
	//            + Room -33.99@-12                                  = -27.6 dBFS
	//   Retreat  Park -33.64@-8 + Wind_Low -32.19@-12 + Room -33.99@-8 = -37.7 dBFS
	//
	// A ~10 dB arc from patrol to lunge, and the two "he has gone" states sit
	// back at the bottom. These are RMS-derived, not LUFS: MANIFEST.md §7 is
	// explicit that BS.1770-4 was never measured for this batch, so the plan's
	// LUFS targets stay UNVERIFIED and must not be quoted as met.
	switch (State)
	{
	case EGNThreatAudioState::Wander:
		// Quiet park night. Park_Ambience already carries rain (MANIFEST.md §2:
		// "rain + city blanket + 2 synthesised crow calls"), so the Rain channel
		// holds it instead of layering a second rain bed under it.
		OutMix.Channel[0] = { ParkAmbience, -6.0f };
		OutMix.Channel[1] = { WindLow,      -9.0f };
		OutMix.Channel[2] = { NAME_None,     0.0f };
		break;

	case EGNThreatAudioState::Stalk:
		// He heard something. The rain bed comes forward on its own so the
		// change is audible even with the player's eyes on the dark: from
		// Park_Ambience (-33.64 RMS) to Rain_Bed_Medium (-36.00) plus the room
		// tone, the world gets a little more enclosed before he is visible.
		OutMix.Channel[0] = { RainMedium,   -5.0f };
		OutMix.Channel[1] = { WindLow,      -6.0f };
		OutMix.Channel[2] = { RoomTone,    -12.0f };
		// Approach is a 3.4 s cue with a 2.1 s swell (MANIFEST.md §2) and peaks
		// at -6.00 dBFS, so -4 puts its RMS (-15.05 -> -19.05) clearly above the
		// bed: this is the beat, not the texture.
		OutMix.StingerId = FName(TEXT("Stinger_Approach"));
		OutMix.StingerGainDb = -4.0f;
		break;

	case EGNThreatAudioState::Charge:
		OutMix.Channel[0] = { RainHeavy,   -3.0f };
		OutMix.Channel[1] = { WindGusty,   -5.0f };
		OutMix.Channel[2] = { RoomTone,   -14.0f };
		// Whisper is a 1.9 s breathy bed at -34.55 RMS, the quietest stinger in
		// the batch. -8 puts it at -42.55, i.e. under a -30.6 dBFS ambience:
		// something you notice because it is wrong, not because it is loud.
		OutMix.StingerId = FName(TEXT("Stinger_Whisper"));
		OutMix.StingerGainDb = -8.0f;
		break;

	case EGNThreatAudioState::Attack:
		OutMix.Channel[0] = { RainHeavy,    0.0f };
		OutMix.Channel[1] = { WindGusty,   -2.0f };
		OutMix.Channel[2] = { RoomTone,   -12.0f };
		// Jumpscare is the loudest file in the batch and the only one
		// normalised on measured true peak rather than sample peak: -6.49 dBFS
		// sample but -1.50 dBTP (MANIFEST.md §4), i.e. it is already mix-safe
		// with 0.50 dB of margin under the -1 dBTP budget. No trim is added
		// here; adding one would only throw that headroom away.
		OutMix.StingerId = FName(TEXT("Stinger_Jumpscare"));
		OutMix.StingerGainDb = 0.0f;
		break;

	case EGNThreatAudioState::Retreat:
		// He is gone. Park ambience back, wind pulled right down, room tone
		// audible and close: the emptier the mix, the more the player should
		// feel alone in it. No stinger — relief should not have a cue on it.
		OutMix.Channel[0] = { ParkAmbience,  -8.0f };
		OutMix.Channel[1] = { WindLow,      -12.0f };
		OutMix.Channel[2] = { RoomTone,      -8.0f };
		break;

	default:
		break;
	}
}

void UGNAudioDirector::SetThreatState(EGNThreatAudioState NewState)
{
	// A new world's GameMode calls this before this subsystem's next Tick, so
	// the travel check has to run here too — otherwise the retained
	// `bMixStarted && ThreatState == NewState` early-out below swallows the
	// first request of the second night.
	SyncMixWorld();

	// Idempotent, but only once the mix has actually started: the very first
	// call has the same state the member already holds and still has to bring
	// the beds up.
	if (bMixStarted && ThreatState == NewState)
	{
		return;
	}
	bMixStarted = true;
	ThreatState = NewState;

	FGNStateMix Mix;
	BuildStateMix(NewState, Mix);

	for (uint8 Index = 0; Index < static_cast<uint8>(EGNAmbienceChannel::Count); ++Index)
	{
		const FGNChannelTarget& Target = Mix.Channel[Index];
		SetChannelClip(static_cast<EGNAmbienceChannel>(Index), Target.ClipId, Target.GainDb);
	}

	// The stinger fires on ENTERING the state only, and only when the state
	// really changed — otherwise the first Wander call and a per-frame report
	// from a Blueprint would machine-gun it.
	if (!Mix.StingerId.IsNone())
	{
		PlayOneShot(Mix.StingerId, Mix.StingerGainDb, 1.0f);
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] state -> %s"), *UEnum::GetValueAsString(NewState));
	DumpMixerState();
}

bool UGNAudioDirector::IsCrossfading() const
{
	for (const FGNAmbienceChannel& Channel : BedChannels)
	{
		if (Channel.Outgoing.Component && Channel.Outgoing.Component->IsPlaying())
		{
			return true;
		}
	}
	// The music bus fades exactly like a bed and its outgoing voice is just as
	// real while it ramps — `retiring=` counted it only for the three beds, so a
	// music crossfade read as `xfade=0 retiring=0`.
	return MusicChannel.Outgoing.Component && MusicChannel.Outgoing.Component->IsPlaying();
}

void UGNAudioDirector::SetChannelClip(EGNAmbienceChannel Which, FName ClipId, float GainDb)
{
	const uint8 Index = static_cast<uint8>(Which);
	if (!BedChannels.IsValidIndex(Index))
	{
		return;   // not initialised; nothing to crossfade
	}
	FGNAmbienceChannel& Channel = BedChannels[Index];

	if (ClipId.IsNone())
	{
		if (Channel.Incoming.ClipId.IsNone())
		{
			return; // already silent
		}
		RetireChannel(Channel);
		return;
	}

	if (Channel.Incoming.ClipId == ClipId)
	{
		// Right bed, possibly wrong level. Re-assert the gain only: a state
		// change must never restart a fade that is already correct, or a
		// per-frame reporter would click the bed on and off every frame.
		if (Channel.Incoming.Component)
		{
			// The trim goes on the FADER, not the multiplier. FActiveSound::
			// GetVolume (ActiveSound.cpp:1788-1790) MULTIPLIES
			// VolumeMultiplier by ComponentVolumeFader, and a bed that was
			// started through FadeIn already has its state-table gain on the
			// fader — so writing the new trim through SetVolumeMultiplier
			// applied it on top of the old one and the bed landed at
			// (old + new) dB.
			//
			// Charge -> Attack keeps all three clips and moves only their
			// levels, so that is the case that occurs, and it is the worst
			// one: the beds arrived at -3/-7/-26 dB of trim where the table says
			// 0/-2/-12, so the loudest state of the arc played at -31.4 dBFS
			// instead of the documented -27.6 — the jumpscare mix, 3.8 dB under.
			// Stalk, Charge and Retreat each lost 3-14 dB on a retained bed the
			// same way.
			//
			// The multiplier is pinned back to 1.0 for the same reason
			// StartClipOnVoice pins it on the fade path: the fader is the single
			// carrier of the gain, so the two can never square. CrossfadeSeconds
			// rather than 0, so a state change that lands while the bed is still
			// fading glides to the new level instead of cutting the ramp short.
			//
			// THE RE-ASSERT APPLIES THE SAME OFFSETS THE START APPLIED. It used
			// to recompute the table's bare GainDb, which silently DROPPED the
			// ear-mode duck: ear mode on, a state change that keeps the same bed
			// (Charge -> Attack is exactly that case), and the world bed jumped
			// +4 dB during the loudest state — the listen mechanic making the
			// world louder, and TargetGainDb then reporting the un-ducked level.
			// SetMusicBed's same-id branch (:1569) has always included both
			// offsets; this is the missing half of the same rule.
			const float Effective = GainDb + EarModeGainAdjustmentDb(EGNVoiceRole::Bed)
				+ PlayerRoleTrimDb(EGNVoiceRole::Bed);
			Channel.Incoming.Component->SetVolumeMultiplier(1.0f);
			Channel.Incoming.Component->AdjustVolume(CrossfadeSeconds,
				GNDirectorPrivate::DbToLinear(Effective), EAudioFaderCurve::SCurve);
			// And the record, so the dump reports the level now being played
			// rather than the level this bed arrived with.
			Channel.Incoming.TargetGainDb = Effective;
		}
		return;
	}

	RetireChannel(Channel);

	if (!StartClipOnVoice(Channel.Incoming, ClipId, GainDb, 1.0f,
		/*bLooped*/ true, /*bDry2D*/ true, CrossfadeSeconds,
		/*WorldLocation*/ FVector::ZeroVector, /*FalloffCm*/ 0.0f,
		/*Role*/ EGNVoiceRole::Bed))
	{
		// A bed that cannot be loaded leaves Incoming EMPTY rather than sitting
		// at its target gain in silence — an unplayable channel must read as
		// "this asset is missing" in the log, not as "the rain stopped". The
		// next state change retries the load.
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] bed channel %d could not start '%s'"), Index, *ClipId.ToString());
	}
}

void UGNAudioDirector::RetireChannel(FGNAmbienceChannel& Channel)
{
	if (Channel.Incoming.ClipId.IsNone())
	{
		return;
	}

		if (Channel.Incoming.Component)

	{
		// FadeOut drives UAudioComponent's fader, which runs on the audio
		// thread's own curve (AudioComponent.h:511 -> AdjustVolumeInternal) —
		// frame-rate independent and sample accurate, which a per-frame
		// SetVolumeMultiplier ramp from Tick would not be.
		Channel.Incoming.Component->FadeOut(CrossfadeSeconds, 0.0f, EAudioFaderCurve::SCurve);
	}

		if (Channel.Outgoing.Component)
	{
		// Two retiring beds in one channel. Only reachable if the threat state
		// changes twice inside CrossfadeSeconds, which the AI's own state
		// timers do not allow; the older one is by then most of the way down its
		// own fade, so ReleaseVoice's hard Stop + DestroyComponent is inaudible
		// and beats adding a third voice to every channel.
		ReleaseVoice(Channel.Outgoing);
	}

	Channel.Outgoing = Channel.Incoming;
	Channel.Incoming = FGNDirectorVoice();
}

void UGNAudioDirector::RetireFinishedBedFades()
{
	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		// FadeOut ends by stopping the instance, so !IsPlaying() is the engine's
		// own report that the ramp is complete.
		if (Channel.Outgoing.Component && !Channel.Outgoing.Component->IsPlaying())
		{
			ReleaseVoice(Channel.Outgoing);
		}
	}

	// THE MUSIC BUS WAS NEVER RETIRED. It crossfades through the same pair, but
	// this loop only walked BedChannels, so after the last music bed stopped its
	// faded-out component stayed registered for the life of the world (one voice,
	// bounded) and every dump reported `retiring` from the beds alone. Freeing it
	// on the same condition is the whole fix.
	if (MusicChannel.Outgoing.Component && !MusicChannel.Outgoing.Component->IsPlaying())
	{
		ReleaseVoice(MusicChannel.Outgoing);
	}
}

void UGNAudioDirector::PumpBedLoops()
{
	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		PumpVoiceLoop(Channel.Incoming);
		PumpVoiceLoop(Channel.Outgoing);
	}
}

void UGNAudioDirector::PumpVoiceLoop(FGNDirectorVoice& Voice)
{
	if (!Voice.bLooped || Voice.ClipId.IsNone() || !Voice.Wave)
	{
		return;
	}

	const TSharedPtr<const FGNDirectorClip>* Cached = ClipCache.Find(Voice.ClipId);
	if (!Cached || !Cached->IsValid())
	{
		return;
	}
	const FGNDirectorClip& Clip = **Cached;

	// WHY NOT USoundWaveProcedural::OnSoundWaveProceduralUnderflow
	// The engine ships exactly this delegate for the job
	// (SoundWaveProcedural.h:92-93) and then warns against using it: at
	// SoundWaveProcedural.cpp:96-97, "this delegate may or may not fire inline
	// here. If you need to gaurantee that the audio will be filled, don't use
	// this delegate function" [sic]. A looping bed that depends on it can drop a
	// buffer. Re-queueing from the game thread cannot, as long as the head-room
	// is measured in buffers rather than samples: the audio thread pulls ~10 ms
	// per callback, so a full second of queued audio is ~100 callbacks of slack
	// against a game thread running at 60 Hz.
	//
	// THE WIDTH IS THE WAVE'S TO DECLARE, NOT THIS FUNCTION'S TO ASSUME. The
	// refill used to measure and queue in 16-bit unconditionally
	// (SampleRate*Channels*2, then QueueAudio(Clip.Pcm)). On a 24-bit source the
	// wave is a UGNFloatProceduralWave, whose GetGeneratedPCMDataFormat() is
	// Float, so QueueAudio sized the payload at 4 bytes per sample and the mixer
	// read the int16 bytes as float32: every 24-bit bed became digital noise at
	// its first refill, ~1 s before the end of its first pass. The threshold was
	// wrong by the same factor — a 2-byte "second" of a 4-byte-per-sample
	// stream is half a second of audio. So the byte rate and the payload are
	// both taken from the wave's own declaration; the clip supplies whichever
	// buffer that declaration names. All 12 music cues are 24-bit stereo, so
	// this is the normal music path, not an edge case.
	const bool bWaveFloat =
		Voice.Wave->GetGeneratedPCMDataFormat() == Audio::EAudioMixerStreamDataFormat::Float;
	const int32 BytesPerSample = bWaveFloat ? static_cast<int32>(sizeof(float)) : 2;
	const int32 RefillBelowBytes = Clip.SampleRate * Clip.Channels * BytesPerSample;
	if (Voice.Wave->GetAvailableAudioByteCount() >= RefillBelowBytes)
	{
		return;
	}

	// QueueAudio copies (SoundWaveProcedural.h:84 takes a raw const uint8*), so
	// the cached PCM stays valid for the whole game instance. The clip is
	// circular by construction, so this re-queue IS the loop — the seam is the
	// same kind of sample-to-sample step as anywhere else in the file
	// (MANIFEST.md §1), and all six beds pass the seam test.
	if (bWaveFloat)
	{
		if (Clip.FloatPcm.Num() == 0)
		{
			// The wave and the clip disagree about width. Refilling with either
			// buffer would reinterpret bytes, so the loop stops here and says so
			// once per clip rather than degrading into noise.
			UE_LOG(LogGNLog, Error,
				TEXT("[GNLog] loop refill refused clip='%s': wave declares Float but the clip has no float payload"),
				*Voice.ClipId.ToString());
			return;
		}
		Voice.Wave->QueueAudio(
			reinterpret_cast<const uint8*>(Clip.FloatPcm.GetData()),
			Clip.FloatPcm.Num() * static_cast<int32>(sizeof(float)));
	}
	else
	{
		Voice.Wave->QueueAudio(Clip.Pcm.GetData(), Clip.Pcm.Num());
	}
}

// =========================================================================
// Footsteps
// =========================================================================

void UGNAudioDirector::BuildFootstepTable()
{
	FootstepVariants.Reset();
	// Sized to the whole enum domain, not to how many surfaces resolve, so a
	// bad ordinal fails an IsValidIndex check rather than reading past the end.
	FootstepVariants.SetNum(3);

	for (uint8 Index = 0; Index < 3; ++Index)
	{
		const EGNSurface Surface = static_cast<EGNSurface>(Index);
		const FName Prefix = GNDirectorPrivate::SurfaceToPrefix(Surface);
		if (Prefix.IsNone())
		{
			continue;
		}

		TArray<FName>& Variants = FootstepVariants[Index];
		Variants.Reserve(6);
		for (int32 Variant = 1; Variant <= 6; ++Variant)
		{
			Variants.Add(FName(*FString::Printf(TEXT("%s_%02d"), *Prefix.ToString(), Variant)));
		}
	}
}

float UGNAudioDirector::SurfaceGainOffsetDb(EGNSurface Surface)
{
	// Level offsets from the measured sample peaks in MANIFEST.md §2, used to
	// bring all three surfaces to the loudest one's level so a surface change
	// is a timbre change rather than a level jump:
	//
	//   MetalGrate  -7.50 dBFS  -> +0.00 dB  (reference)
	//   WetConcrete -9.50 dBFS  -> +2.00 dB
	//   Gravel      -11.00 dBFS -> +3.50 dB
	//
	// The equalisation holds on true peak too, which is the number that
	// matters: after the trim the three worst-case true peaks are MetalGrate
	// -6.64, WetConcrete -6.68 and Gravel -6.73 dBTP (MANIFEST.md §2), so all
	// three still sit 5.6 dB under the -1 dBTP budget with the loudest file in
	// the batch being 5.49 dB hotter than any of them.
	switch (Surface)
	{
	case EGNSurface::WetConcrete: return 2.00f;
	case EGNSurface::Gravel:      return 3.50f;
	case EGNSurface::MetalGrate:  return 0.00f;
	default:                      return 0.00f;
	}
}

bool UGNAudioDirector::PlayFootstep(EGNSurface Surface)
{
	UWorld* World = ResolveWorld();
	if (!World)
	{
		return false;
	}

	// Hard rate limit, before anything is loaded or allocated. FPlatformTime is
	// monotonic and real-time, which is the right clock for a rate limit: it
	// does not slow down with the game or jump when a level streams.
	const double Now = FPlatformTime::Seconds();
	if (Now - LastFootstepTimeSeconds < MinFootstepIntervalSeconds)
	{
		return false;
	}
	LastFootstepTimeSeconds = Now;

	const TArray<FName>* Variants = FootstepVariants.IsValidIndex(static_cast<uint8>(Surface))
		? &FootstepVariants[static_cast<uint8>(Surface)]
		: nullptr;
	if (!Variants || Variants->Num() == 0)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no footstep variants for surface %d"), static_cast<int32>(Surface));
		return false;
	}

	const FName ClipId = (*Variants)[RandStream.RandRange(0, Variants->Num() - 1)];

	// Randomisation, not random noise: the six variants of a surface already
	// differ (MANIFEST.md §5 — concrete is a hard strike with a gap, gravel is
	// an unbroken crunch, grate rings for 150 ms), so the job of the jitter is
	// only to stop the SAME variant landing twice in a row, and to keep 0.31 s
	// clips from phase-locking into a buzz.
	const float Pitch = 1.0f + RandStream.FRandRange(-FootstepPitchJitter, FootstepPitchJitter);
	const float VolumeDb = FootstepGainDb
		+ SurfaceGainOffsetDb(Surface)
		+ RandStream.FRandRange(-FootstepVolumeJitterDb, FootstepVolumeJitterDb);

	// The listener is pinned to the camera, which sits above and behind the
	// pawn, so a footstep still needs a world position for the distance and
	// direction to mean anything. Falling back to the view point means an
	// unpossessed camera still gets a step at the right place and level.
	FVector StepLocation = FVector::ZeroVector;
	if (const APlayerController* PC = ResolveLocalPlayerController())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			StepLocation = Pawn->GetActorLocation();
		}
		else
		{
			FRotator UnusedRotation;
			PC->GetPlayerViewPoint(StepLocation, UnusedRotation);
		}
	}

	// METASOUND CALL SITE 3 (w21) — the console/test footstep path. Same
	// treatment as PlaySurfaceStep, and deliberately so: the two entry points
	// share one rate gate and one mix contract, so a path that stayed WAV-only
	// would be a second sound for the same event the moment the graph lands.
	// This path carries no gait flags (it is `gn.audio.step <surface>`), so the
	// context is default: walk intensity 0.5, no puddle.
	if (USoundBase* const FootstepMetaSound = GetUsableMetaSound(EGNMetaSoundFamily::Footstep, NAME_None))
	{
		FGNStepContext MetaContext;
		MetaContext.Surface = Surface;
		const FGNMetaSoundParams Params = MakeFootstepMetaSoundParams(MetaContext, Surface, ThreatState);
		if (FGNDirectorVoice* MetaVoice = AcquireOneShotVoice())
		{
			const FName AssetName = FootstepMetaSound->GetFName();
			return StartMetaSoundOnVoice(*MetaVoice, FootstepMetaSound, VolumeDb, Pitch,
				/*bDry2D*/ false, StepLocation, FootstepFalloffCm, EGNVoiceRole::Footstep,
				[this, AssetName, Params](UAudioComponent& Component)
				{
					ApplyMetaSoundParams(Component, AssetName, Params);
				});
		}
		return false;
	}

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	// Spatial, not 2D: the player's own steps carry a direction relative to
	// the camera, which is what makes the floor feel like a floor.
	return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		StepLocation, FootstepFalloffCm, EGNVoiceRole::Footstep);
}

// =========================================================================
// Puddle / gait — GDD.md:46
// =========================================================================

bool UGNAudioDirector::PlaySurfaceStep(const FGNStepContext& Context)
{
	// The rate limit is PlayFootstep's, and it is deliberately SHARED rather than
	// duplicated: two independent gates would let a caller that reports both a
	// raw step and a context step in one frame get two audible steps out of one
	// movement event. So the context path routes through the same gate by
	// stamping LastFootstepTimeSeconds here and calling the gated code below.
	const double Now = FPlatformTime::Seconds();
	if (Now - LastFootstepTimeSeconds < MinFootstepIntervalSeconds)
	{
		return false;
	}

	// Resolve the surface BEFORE the gate is stamped, so a call with no
	// variants for its surface is refused cleanly and the gate stays open for
	// the next real step instead of being consumed by a no-op.
	const TArray<FName>* Variants = FootstepVariants.IsValidIndex(static_cast<uint8>(Context.Surface))
		? &FootstepVariants[static_cast<uint8>(Context.Surface)]
		: nullptr;
	if (!Variants || Variants->Num() == 0)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] surface step REFUSED surface=%d reason=no-variants"),
			static_cast<int32>(Context.Surface));
		return false;
	}

	EGNSurface Surface = Context.Surface;
	float VolumeDb = FootstepGainDb + SurfaceGainOffsetDb(Surface);
	float Pitch = 1.0f;

	if (Context.bCrouched)
	{
		VolumeDb += CrouchGainDb;
		// Also slightly darker: crouching is "quiet AND low", and a quieter but
		// identically bright step does not read as a different gait.
		Pitch *= 0.94f;
	}
	if (Context.bSprinting)
	{
		// Loud on purpose — GDD.md:46 makes sprint a 120 m noise radius, i.e.
		// near-suicide, so it should be audible as a mistake.
		VolumeDb += SprintGainDb;
		Pitch *= 1.06f;
	}

	// ⚠ THE PUDDLE IS A SUBLIMATION, NOT A WIRED FILE SET, and this is the honest
	// version of GDD.md:46's "собственная лужь под ногами звенит".
	//
	// A complete StandingWater set EXISTS on disk: six
	// Footstep_StandingWater_01..06.uasset in Content/Audio/SFX (imported by the
	// w19 editor pack, 2026-12-09) and the six WAVs under
	// Audio/Generated/SFX_Batch2/. It is NOT WIRED into the director: GClipTable
	// registers only the 18 Footstep_WetConcrete / Gravel / MetalGrate ids,
	// EGNSurface has no StandingWater enumerator, and FootstepVariants has no
	// slot for it. (Audio/Generated/MANIFEST.md §7 predates the w19 import and
	// still lists StandingWater as missing and Content/ as having no audio
	// assets; do not cite it as current asset state.) The GDD's Phase 1 ground
	// is wet asphalt and puddles (GDD.md:33), and Phase 2 is "всё отражается в
	// лужах" (GDD.md:34).
	//
	// So a puddle step is the WetConcrete set with a documented wet transform:
	// louder, brighter, and always logged as a substitution. The alternative
	// readings were both rejected on purpose: adding a StandingWater enumerator
	// with no registry rows or FootstepVariants slot behind it would make
	// PlaySurfaceStep return false for a perfectly ordinary park step and the
	// failure would look like a broken gate; and silently routing a puddle to a
	// plain concrete step would make the mechanic inaudible while appearing to
	// work. The log line is what keeps the gap visible until the set is wired.
	if (Context.bInPuddle && Context.PuddleStrength > 0.0f)
	{
		Surface = EGNSurface::WetConcrete;
		const float Strength = FMath::Clamp(Context.PuddleStrength, 0.0f, 1.0f);
		VolumeDb += PuddleGainDb * Strength;
		// Pitch interpolated toward the lift, so wading in is a ramp and not a
		// switch: FMath::Lerp(1, PuddlePitchScale, Strength).
		Pitch *= FMath::Lerp(1.0f, PuddlePitchScale, Strength);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] surface step PUDDLE strength=%.2f surface=WetConcrete gain_db=%+.2f pitch=%.3f reason=no-StandingWater-set (MANIFEST.md 7)"),
			Strength, VolumeDb, Pitch);
	}

	LastFootstepTimeSeconds = Now;

	// The variant is drawn AFTER the surface is resolved, so a puddle really
	// does draw from the wet-concrete pool rather than from whatever the caller
	// asked for.
	// FootstepVariants is TArray<TArray<FName>>, so the element indexes to a
	// TArray<FName>& directly - there is nothing to dereference, and `*` on a
	// TArray is a hard compile error. Bounds-checked the same way as the other
	// three call sites in this file (:878, :950, :1062) rather than trusting the
	// enum, because a bad Surface would otherwise index off the end.
	static const TArray<FName> EmptyPool;
	const TArray<FName>* PoolPtr =
		FootstepVariants.IsValidIndex(static_cast<uint8>(Surface))
			? &FootstepVariants[static_cast<uint8>(Surface)]
			: &EmptyPool;
	const TArray<FName>& Pool = *PoolPtr;
	const FName ClipId = Pool.Num() > 0 ? Pool[RandStream.RandRange(0, Pool.Num() - 1)] : NAME_None;

	VolumeDb += RandStream.FRandRange(-FootstepVolumeJitterDb, FootstepVolumeJitterDb);
	Pitch = FMath::Clamp(Pitch * (1.0f + RandStream.FRandRange(-FootstepPitchJitter, FootstepPitchJitter)),
		0.05f, 4.0f);

	FVector StepLocation = FVector::ZeroVector;
	if (const APlayerController* PC = ResolveLocalPlayerController())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			StepLocation = Pawn->GetActorLocation();
		}
		else
		{
			FRotator UnusedRotation;
			PC->GetPlayerViewPoint(StepLocation, UnusedRotation);
		}
	}

	// METASOUND CALL SITE 1 OF 2 (w19; reshaped w21) — the SHIPPING footstep
	// path. The same context that picks the WAV variant above fills the
	// contract through the pure seam: InSurface is the POST-PUDDLE surface (a
	// puddle step is a WetConcrete step, so the graph must not be told the
	// caller's un-substituted surface — MakeFootstepMetaSoundParams enforces
	// that even if this call site ever stops doing it), InThreatState is the
	// director's own pinned threat-audio ordinal, and InIntensity is the gait
	// (crouch 0.0 / walk 0.5 / sprint 1.0). Gain and pitch deliberately stay on
	// the component — the graph chooses the WAVE, the director owns the mix.
	//
	// THE GATE IS THE POINT, AND IT IS NOW OPEN. The authored graph declares the
	// whole contract — the suite's own probe line reads `metasound family=Footstep
	// ... declared_by_graph=3 present=[InSurface InThreatState InIntensity ]
	// missing=[] usable=1` — so a footstep takes THIS branch. The gate still
	// guards it: GetUsableMetaSound refuses a contract-gated family whose graph
	// loses any declared name, and that refusal falls through to the loose WAV
	// below with no C++ change. A missing or degraded graph can never silence a
	// footstep; it only steps back to the shipped WAV behaviour.
	if (USoundBase* const FootstepMetaSound = GetUsableMetaSound(EGNMetaSoundFamily::Footstep, NAME_None))
	{
		const FGNMetaSoundParams Params = MakeFootstepMetaSoundParams(Context, Surface, ThreatState);
		if (FGNDirectorVoice* MetaVoice = AcquireOneShotVoice())
		{
			const FName AssetName = FootstepMetaSound->GetFName();
			return StartMetaSoundOnVoice(*MetaVoice, FootstepMetaSound, VolumeDb, Pitch,
				/*bDry2D*/ false, StepLocation, FootstepFalloffCm, EGNVoiceRole::Footstep,
				[this, AssetName, Params](UAudioComponent& Component)
				{
					ApplyMetaSoundParams(Component, AssetName, Params);
				});
		}
		return false;
	}

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	UE_LOG(LogGNLog, Verbose,
		TEXT("[GNLog] surface step surface=%d crouched=%d sprinting=%d clip='%s'"),
		static_cast<int32>(Surface), Context.bCrouched ? 1 : 0, Context.bSprinting ? 1 : 0,
		*ClipId.ToString());

	return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		StepLocation, FootstepFalloffCm, EGNVoiceRole::Footstep);
}

bool UGNAudioDirector::PlayPuddleSplash(float Strength, float VolumeDb)
{
	const float Clamped = FMath::Clamp(Strength, 0.0f, 1.0f);
	if (Clamped <= 0.0f)
	{
		return false;
	}

	// Deliberately NOT rate-limited like a footstep: a splash is its own event
	// (wading in, a pipe, something falling in), and gating it against the
	// player's own steps would swallow it whenever they were walking.
	const TArray<FName>* Pool = FootstepVariants.IsValidIndex(static_cast<uint8>(EGNSurface::WetConcrete))
		? &FootstepVariants[static_cast<uint8>(EGNSurface::WetConcrete)]
		: nullptr;
	if (!Pool || Pool->Num() == 0)
	{
		return false;
	}

	const FName ClipId = (*Pool)[RandStream.RandRange(0, Pool->Num() - 1)];

	// THE SPLASH IS THE SAME POOL AS A WET-CONCRETE STEP, SO IT CARRIES THE SAME
	// TWO OFFSETS. It drew from Footstep_WetConcrete_01..06 but mixed at
	// VolumeDb + PuddleGainDb*Strength + jitter only, while PlayFootstep and
	// PlaySurfaceStep both start from FootstepGainDb + SurfaceGainOffsetDb(
	// WetConcrete). The audible delta today is the +2.0 dB surface term
	// (FootstepGainDb is 0), i.e. the splash sat 2 dB BELOW the footsteps it is
	// supposed to blend into — and the equalisation is what makes the three
	// surface sets interchangeable in level, so omitting it makes the puddle
	// read as a different, quieter source rather than as the same boot.
	const float Gain = FootstepGainDb + SurfaceGainOffsetDb(EGNSurface::WetConcrete)
		+ VolumeDb + PuddleGainDb * Clamped
		+ RandStream.FRandRange(-FootstepVolumeJitterDb, FootstepVolumeJitterDb);
	const float Pitch = FMath::Clamp(
		FMath::Lerp(1.0f, PuddlePitchScale, Clamped)
		* (1.0f + RandStream.FRandRange(-FootstepPitchJitter, FootstepPitchJitter)), 0.05f, 4.0f);

	FVector SplashLocation = FVector::ZeroVector;
	if (const APlayerController* PC = ResolveLocalPlayerController())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			SplashLocation = Pawn->GetActorLocation();
		}
	}

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] puddle splash strength=%.2f clip='%s' gain_db=%+.2f reason=no-StandingWater-set (MANIFEST.md 7)"),
		Clamped, *ClipId.ToString(), Gain);

	return StartClipOnVoice(*Voice, ClipId, Gain, Pitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		SplashLocation, FootstepFalloffCm, EGNVoiceRole::Footstep);
}

// =========================================================================
// The player's own footsteps — the shipping caller (lane W8-1, 2026-10-06)
// -------------------------------------------------------------------------
// Everything above this block is reachable only from a console command. Nothing
// in a running game reached any of it, so the player never heard their own
// steps. The three functions below are what make the bus live, and each one is
// written so that the reason it exists is still readable when the defect comes
// back.
//
// They live here rather than in the character because the character's own
// footstep event, OnFootstepTaken (GNCharacter.h:547), is a
// BlueprintImplementableEvent, and a BlueprintImplementableEvent has no C++
// caller: only a Blueprint can implement one. MEASURED 2026-10-06: it has no
// implementer either — a latin1 byte scan of all 647 files under Content/
// (643 .uasset + 4 .umap) finds "OnFootstepTaken" in 0 of them, and
// "K2Node_OverrideFunction" in 0 of them, so not one Blueprint in the project
// overrides any function at all. The seam exists, is documented in three
// research notes as "the natural place to drive this", and is bound to nothing.
//
// That is also why this cannot be fixed from GNCharacter.cpp without touching
// that file: adding a C++ caller to OnFootstepTaken means editing the character.
// Driving it from the director instead costs one line in Tick and needs no
// change to a class that other lanes own.
//
// THE ONE COST OF DOING IT HERE, STATED RATHER THAN HIDDEN: the cadence detector
// is duplicated. AGNCharacter::Tick measures the same distance to decide when to
// report a noise event (GNCharacter.cpp:357-363), and this block measures it again
// to decide when to play a sound. The distance number is READ OFF THE PAWN
// (GetFootstepIntervalDistance) rather than re-typed, so the two cannot disagree
// about how far a step is — but they are two evaluations of one predicate, and
// the day GNCharacter grows a real footstep event this block should be deleted in
// favour of it. The alternative was worse: an audio bus with no steps.
//
void UGNAudioDirector::EmitPlayerFootsteps()
{
	// Same resolution as every other player-audio path in this file: the local
	// controller's OWN pawn. In the editor and in the front end there is no
	// local controller, so this is a no-op rather than a step per editor tick.
	APlayerController* PC = ResolveLocalPlayerController();
	APawn* const Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}

	AGNCharacter* const Character = Cast<AGNCharacter>(Pawn);
	if (!Character)
	{
		// Latched, and it names the class: a possessed pawn that is not an
		// AGNCharacter means the step cadence and the gait flags have no owner,
		// and the honest response to that is one line in the log rather than a
		// silent night. Falling back to a hard-coded 120 cm here instead would
		// invent a second cadence the moment it is needed, which is the thing
		// this block exists to avoid.
		if (!bLoggedNonGNCharacterPawn)
		{
			bLoggedNonGNCharacterPawn = true;
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] player footstep emitter OFF pawn_class=%s reason=not-an-AGNCharacter (the step cadence and gait live on the character; add an AGNCharacter pawn or the emitter will not fire)"),
				*GetNameSafe(Pawn->GetClass()));
		}
		return;
	}

	// A corpse does not walk, and the character gates its own noise on the same
	// fact (GNCharacter.cpp:355), so the two do not stop together.
	if (Character->IsDead())
	{
		return;
	}

	const FVector FootLocation = Pawn->GetActorLocation();

	// Primed, not compared. A director that comes up mid-night must not fire one
	// step for every centimetre the pawn covered while it was not listening.
	//
	// And re-primed whenever the pawn is not the one the datum belongs to, which
	// is the level-transition case: this subsystem is a UGameInstanceSubsystem
	// and so deliberately OUTLIVES the map, which means the datum is a coordinate
	// in a world that no longer exists and the new pawn is thousands of
	// centimetres from it. Without this the first step of every level after the
	// first is a phantom step across the seam, at a distance nothing walked.
	if (!bFootstepCadencePrimed || FootstepCadencePawn.Get() != Pawn)
	{
		bFootstepCadencePrimed = true;
		FootstepCadencePawn = Pawn;
		LastFootstepProbeLocation = FootLocation;
		return;
	}

	const float IntervalCm = Character->GetFootstepIntervalDistance();
	const float TravelledCm = FVector::Dist(FootLocation, LastFootstepProbeLocation);
	if (TravelledCm < IntervalCm)
	{
		return;
	}

	// The datum moves only on a step that is actually GIVEN to the bus. Moving it
	// before the call would let a rate-limited or variant-less step swallow the
	// distance and go silent for a second interval — the gate's rejected call is
	// a no-op by contract (PlayFootstep's own note), and this keeps that true for
	// the cadence too.
	//
	// NB the double gate: this distance check and MinFootstepIntervalSeconds are
	// NOT the same limit and neither subsumes the other. The distance one is the
	// step cadence; the seconds one stops strafing from stacking steps inside a
	// single interval. Both are needed, and PlaySurfaceStep still owns the second.
	//
	// AND THE DATUM IS ADVANCED ONLY AFTER THE PLAY SUCCEEDS, which is why the
	// assignment is not here. A step the seconds gate rejects is DEFERRED, not
	// lost: the pawn keeps the distance it has covered, so the very next tick
	// retries and succeeds the moment the gate opens. Advancing first would let a
	// rejected step swallow the whole interval and go silent for a second one.
	// In practice the gate almost never bites a legitimate step - the cadence at
	// sprint is 120 cm / 400 cm/s = 0.30 s against a 0.20 s gate - so this is the
	// strafing case, and there deferring is exactly the documented intent of a
	// gate whose rejected call is a no-op rather than an error.
	FGNStepContext Context;
	Context.Surface = ResolveFootstepSurface(FootLocation);
	Context.bCrouched = Character->IsCrouched();
	Context.bSprinting = Character->IsChaseSprintActive();
	// THE PUDDLE STATE IS NOW READ, NOT GUESSED. The block that used to sit here
	// said these fields were "left at defaults ON PURPOSE" because nothing in
	// the module could say whether the pawn was wading. That is no longer true:
	// AGNPuddleVolume reports overlap to the character, which owns the max
	// strength - the SAME getter the danger noise reads (GetGaitNoiseLoudness),
	// so the splash and the stimulus cannot disagree about whether a step was
	// wet. The six StandingWater assets imported in w19 are not wired into
	// EGNSurface/GClipTable, and the wet transform's own mandatory
	// reason=no-StandingWater-set log keeps that content gap visible rather
	// than silent.
	Context.bInPuddle = Character->IsInPuddle();
	Context.PuddleStrength = Character->GetPuddleStrength();
	if (!PlaySurfaceStep(Context))
	{
		return;
	}

	LastFootstepProbeLocation = FootLocation;
	++PlayerFootstepCount;
	// The requested surface, which on this path IS the played surface:
	// PlaySurfaceStep takes the context by const reference and does not write
	// back, and the bInPuddle substitution is applied INSIDE it (and logged
	// there, with its reason), so it cannot change the value recorded here.
	// Reading Context.Surface rather than trying to reconstruct what
	// PlaySurfaceStep did internally keeps this from becoming a second,
	// drifting copy of that function's surface logic.
	LastFootstepSurface = Context.Surface;

	UE_LOG(LogGNLog, Verbose,
		TEXT("[GNLog] player footstep n=%d surface=%s crouched=%d sprinting=%d travelled_cm=%.1f interval_cm=%.1f"),
		PlayerFootstepCount,
		*UEnum::GetValueAsString(LastFootstepSurface),
		Context.bCrouched ? 1 : 0,
		Context.bSprinting ? 1 : 0,
		TravelledCm,
		IntervalCm);
}

EGNSurface UGNAudioDirector::ResolveFootstepSurface(const FVector& FootLocation) const
{
	UWorld* const World = ResolveWorld();
	if (!World)
	{
		return EGNSurface::WetConcrete;
	}

	// Start ABOVE the foot and end BELOW it, so a foot resting inside a kerb or a
	// step still resolves to the floor underneath rather than to whatever the
	// probe origin happens to be buried in. The band is FootstepProbeUpCm /
	// FootstepProbeDownCm and both defaults are GNVerbDriver's floor-guard
	// numbers (GNVerbDriver.h:957, :960) for the same stated reason.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(FootstepSurfaceProbe), /*bTraceComplex*/ false);
	Params.bReturnPhysicalMaterial = true;

	// The pawn itself must not be the answer. Without this the trace starts
	// inside the character and every step reports the character's own capsule —
	// a permanent, plausible-looking wrong answer, which is worse than no trace.
	if (const APlayerController* PC = ResolveLocalPlayerController())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			Params.AddIgnoredActor(Pawn);
		}
	}

	FHitResult Hit;
	const FVector Start = FootLocation + FVector::UpVector * FootstepProbeUpCm;
	const FVector End = FootLocation - FVector::UpVector * FootstepProbeDownCm;

	// ECC_Visibility because it is the channel a footstep cares about: it answers
	// "what is under the boot", not "what can the player's body hit".
	if (!World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params) || !Hit.bBlockingHit)
	{
		// No floor under the foot. WetConcrete, not a silent step and not
		// MetalGrate: the documented dominant surface, and the choice that is
		// least alarming if it is ever wrong.
		return EGNSurface::WetConcrete;
	}

	// The engine's own resolver, not a hand-rolled read of the hit. It is what
	// every other surface query in the engine goes through, and it handles the
	// null case itself by falling back to GEngineDefaultPhysMaterial
	// (PhysicalMaterial.cpp:186-193) — so a hit with no physical material is a
	// SurfaceType_Default and is mapped by the table below, not special-cased
	// here.
	return SurfaceTypeToFootstepSurface(
		UPhysicalMaterial::DetermineSurfaceType(Hit.PhysMaterial.Get()));
}

EGNSurface UGNAudioDirector::SurfaceTypeToFootstepSurface(EPhysicalSurface SurfaceType)
{
	// Three slots for the three surfaces registered in GClipTable, and NOTHING
	// for WetAsphalt or WoodPlank; StandingWater assets exist on disk (six,
	// imported w19) but have no registry rows here, so the 18 registered
	// footstep clips cover exactly these three surfaces. A fourth enumerator
	// with no registry rows behind it is what the puddle block above refuses to
	// invent, and the reason is the same: PlaySurfaceStep would return false for
	// an ordinary park step and the failure would read as a broken rate gate.
	//
	// SurfaceType_Default is WetConcrete rather than an error because that is
	// what DetermineSurfaceType returns for a null material AND for the project's
	// default physical material, PM_GN_Default, which carries SurfaceType_Default
	// (Config/DefaultEngine.ini:794). ⛔ "ZERO PhysicalMaterial assets" was the
	// state when this table was written and it is FALSE now: the directory listing
	// of Content/GrandpaNight/PhysicalMaterials/ (re-read 2026-12-07) holds four
	// .uasset files — PM_GN_Default, PM_GN_WetConcrete, PM_GN_Gravel,
	// PM_GN_MetalGrate. The physical-material lane's census records the floors of
	// all four levels at PM_GN_WetConcrete (ordinal 1), so every step STILL
	// resolves to WetConcrete today — by assignment now, not by the absence of
	// assets — and Gravel and MetalGrate remain UNASSIGNED (no gravel-surface mesh;
	// the only metal-grate mesh, SM_IndCatwalk, was never imported;
	// GNPhysicalMaterialAuthor.h:22-26). The header's note explains the shape: a
	// PhysicalMaterial asset is a zero-code-change win, and this table is its
	// consumer — not a claim that the surfaces already discriminate.
	switch (SurfaceType)
	{
	case SurfaceType1: return EGNSurface::WetConcrete;
	case SurfaceType2: return EGNSurface::Gravel;
	case SurfaceType3: return EGNSurface::MetalGrate;
	default:           return EGNSurface::WetConcrete;
	}
}

// =========================================================================
// MetaSound seam (w19)
// -------------------------------------------------------------------------
// The C++ half of owner ruling #8: the four families are WIRED, not deleted.
// What this section can and cannot do is fixed by two facts measured in
// design_metasound.md: the graphs on disk are one-wave passthroughs with zero
// inputs (§1.1), and this module does not link MetasoundEngine (§5.1 item 3,
// GrandpaNight.Build.cs has no Metasound entry and Build.cs is not this
// lane's file). So:
//
//   * the asset is held as USoundBase*, never UMetaSoundSource;
//   * its class is established by the class NAME ("MetaSoundSource"), which
//     is the engine's own identity for the type, not a guess at a path;
//   * parameter presence is asked through USoundBase::IsParameterValid
//     (SoundBase.h:400 — the base implementation is virtual and the
//     UMetaSoundSource override at MetasoundSource.cpp:1583 reads the
//     document's RootGraph input vertices, so it answers WITHOUT
//     InitResources and therefore without an audio device);
//   * parameters are written with the same int/float types the plan's table
//     declares, because the override also type-checks against the declared
//     data type (MetasoundSource.cpp:1601-1616).
//
// Activation is deliberately split (see EGNMetaSoundFamily): footstep and
// ambience refuse to play until their graph declares a contract name — wiring
// a zero-input passthrough into the per-step path would add graph work per
// step and change no sound (design §5.4) — while whisper/stinger play as soon
// as their asset resolves, because one-asset-per-stinger IS their design and
// the four per-stinger assets authored 2026-12-09 are exactly that.
// =========================================================================

FName UGNAudioDirector::MetaSoundAssetName(EGNMetaSoundFamily Family)
{
	return FName(GNDirectorPrivate::MetaSoundDef(Family).AssetName);
}

const TArray<FName>& UGNAudioDirector::MetaSoundContractNames(EGNMetaSoundFamily Family)
{
	// One static per family, built on first call from the compile-time table.
	// A reference is returned because both the probe and the tests iterate it,
	// and the table never changes after startup.
	auto Build = [Family]()
	{
		const GNDirectorPrivate::FGNMetaSoundFamilyDef& Def = GNDirectorPrivate::MetaSoundDef(Family);
		TArray<FName> Names;
		Names.Reserve(Def.NumSlots);
		for (int32 Index = 0; Index < Def.NumSlots; ++Index)
		{
			Names.Add(FName(Def.Slots[Index].Name));
		}
		return Names;
	};

	switch (Family)
	{
	case EGNMetaSoundFamily::Footstep: { static const TArray<FName> Names = Build(); return Names; }
	case EGNMetaSoundFamily::Whisper:  { static const TArray<FName> Names = Build(); return Names; }
	case EGNMetaSoundFamily::Stinger:  { static const TArray<FName> Names = Build(); return Names; }
	case EGNMetaSoundFamily::Ambience: { static const TArray<FName> Names = Build(); return Names; }
	default:                           { static const TArray<FName> None;               return None;  }
	}
}

void UGNAudioDirector::SplitMetaSoundContract(EGNMetaSoundFamily Family, const TArray<FName>& Declared,
	TArray<FName>& OutPresent, TArray<FName>& OutMissing)
{
	OutPresent.Reset();
	OutMissing.Reset();
	for (const FName& Name : MetaSoundContractNames(Family))
	{
		if (Declared.Contains(Name))
		{
			OutPresent.Add(Name);
		}
		else
		{
			OutMissing.Add(Name);
		}
	}
}

bool UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily Family, const TArray<FName>& PresentContractNames)
{
	switch (Family)
	{
	case EGNMetaSoundFamily::Whisper:
	case EGNMetaSoundFamily::Stinger:
		// Asset-gated: the graph IS the identity. A stinger graph that binds
		// its wave and declares nothing is the designed shape (design §3.2,
		// §7: "none (InVariant superseded)"), and refusing it would leave the
		// family permanently unwired for no audible reason.
		return true;
	case EGNMetaSoundFamily::Footstep:
	case EGNMetaSoundFamily::Ambience:
	default:
		// Contract-gated: zero declared contract names means the graph cannot
		// respond to the only thing this director would tell it, so the
		// loose-WAV path stays. One name is enough — a graph mid-authoring
		// (say InTensity only) is still doing something with the input.
		return PresentContractNames.Num() > 0;
	}
}

float UGNAudioDirector::FootstepMetaSoundIntensity(bool bCrouched, bool bSprinting)
{
	// Sprint wins: a sprinting player is never also crouched (GNCharacter
	// clamps the gait), and if a caller ever reports both, the loud state is
	// the safe one to send — under-reporting a sprint would make the graph
	// quiet exactly when the player is loudest.
	if (bSprinting)
	{
		return 1.0f;
	}
	return bCrouched ? 0.0f : 0.5f;
}

FGNMetaSoundParams UGNAudioDirector::MakeFootstepMetaSoundParams(const FGNStepContext& Context,
	EGNSurface Surface, EGNThreatAudioState InThreatState)
{
	FGNMetaSoundParams Params;

	// THE PUDDLE SUBSTITUTION, APPLIED HERE AS WELL AS AT THE CALL SITE. The
	// graph selects its wave set from InSurface, and no StandingWater surface is
	// wired (no EGNSurface enumerator or GClipTable row), so a puddle step IS a
	// WetConcrete step — the same substitution PlaySurfaceStep applies for its
	// gain and pool. Doing it in this pure function means a future caller cannot
	// tell the graph "Gravel" while the mix plays concrete, and it makes the
	// rule assertable without a world (design §4.1 test 2). Idempotent:
	// PlaySurfaceStep passes the already-substituted surface.
	Params.Surface = static_cast<int32>(
		(Context.bInPuddle && Context.PuddleStrength > 0.0f)
			? EGNSurface::WetConcrete
			: Surface);

	// The mirror is compile-pinned to EGNThreatState by the static_asserts in
	// the header, so the cast is a no-op by construction.
	Params.ThreatState = static_cast<int32>(InThreatState);
	Params.Intensity = FootstepMetaSoundIntensity(Context.bCrouched, Context.bSprinting);
	return Params;
}

bool UGNAudioDirector::MetaSoundRouteForClip(FName ClipId, EGNMetaSoundFamily& OutFamily, FName& OutAssetName)
{
	for (int32 Index = 0; Index < GNDirectorPrivate::GMetaSoundClipRouteCount; ++Index)
	{
		const GNDirectorPrivate::FGNMetaSoundClipRoute& Route = GNDirectorPrivate::GMetaSoundClipRoutes[Index];
		if (ClipId == FName(Route.ClipId))
		{
			OutFamily = Route.Family;
			OutAssetName = FName(Route.AssetName);
			return true;
		}
	}
	return false;
}

void UGNAudioDirector::ForceMetaSoundMissingForTesting(EGNMetaSoundFamily Family, bool bForceMissing)
{
	const FName Name = MetaSoundAssetName(Family);
	FGNMetaSoundAssetState& State = MetaSoundAssetStates.FindOrAdd(Name);
	State.bForcedMissing = bForceMissing;
	// Un-resolve so the next resolve takes its branch again and emits exactly
	// ONE fresh line: forced -> "missing (forced)", cleared -> the normal probe
	// line. That is what makes "log once, do not spam" assertable from the log
	// instead of inferred.
	State.bResolveAttempted = false;
	State.bProbed = false;
	State.bUsable = false;
	State.PresentNames.Reset();
	State.MissingNames.Reset();
	MetaSoundAssets.Remove(Name);
}

bool UGNAudioDirector::ParsePcmWavBytes(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm,
	int32& OutSampleRate, int32& OutChannels, int32& OutSourceBitDepth)
{
	return GNDirectorPrivate::ParsePcmWav(Bytes, OutPcm, OutSampleRate, OutChannels, OutSourceBitDepth);
}

USoundBase* UGNAudioDirector::ResolveMetaSoundAsset(FName Family)
{
	if (Family.IsNone())
	{
		return nullptr;
	}

	FGNMetaSoundAssetState& State = MetaSoundAssetStates.FindOrAdd(Family);

	if (State.bForcedMissing)
	{
		if (!State.bResolveAttempted)
		{
			State.bResolveAttempted = true;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] metasound missing family=%s asset='%s' reason=forced-for-test — falling back to Audio/Generated"),
				*GNDirectorPrivate::MetaSoundFamilyNameForAsset(Family), *Family.ToString());
		}
		return nullptr;
	}

	if (State.bResolveAttempted)
	{
		// Cached answer, including the negative one: this runs up to 5 times a
		// second on the footstep path, and a per-call LoadObject + a per-call
		// miss line would both be wrong.
		return MetaSoundAssets.FindRef(Family);
	}
	State.bResolveAttempted = true;

	// The path is the shipped layout of Content/Audio/MetaSound (re-measured
	// 2026-12-09/2026-12-10: 8 .uasset — the four families plus the four
	// per-stinger assets). A missing asset is the NORMAL answer for a build
	// whose cook excludes this directory (Config/DefaultGame.ini:190 —
	// `/Game/Audio/MetaSound (four orphans with zero C++ references)` — still
	// excludes it at this HEAD; W12 owns that cook change), so it is a Log
	// line, not a Warning. The tail names the fallback explicitly: design §3.0 requires a
	// missing asset to never silence a sound, and the caller that reads this
	// line needs to know which path played instead.
	const FString Path = FString::Printf(TEXT("/Game/Audio/MetaSound/%s.%s"),
		*Family.ToString(), *Family.ToString());
	USoundBase* const Asset = LoadObject<USoundBase>(nullptr, *Path);
	if (!Asset)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] metasound missing family=%s asset='%s' path='%s' — falling back to Audio/Generated"),
			*GNDirectorPrivate::MetaSoundFamilyNameForAsset(Family), *Family.ToString(), *Path);
		return nullptr;
	}

	// THE CLASS GATE. This module cannot name UMetaSoundSource (see the
	// section comment), so the class's own name is the check. Anything else
	// under that path — a SoundWave, a SoundCue, a redirector — is refused
	// rather than sent parameter writes it has no graph for.
	const FString ClassName = Asset->GetClass()->GetName();
	if (ClassName != TEXT("MetaSoundSource"))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] metasound refused family=%s asset='%s' class='%s' reason=not-a-MetaSoundSource — falling back to Audio/Generated"),
			*GNDirectorPrivate::MetaSoundFamilyNameForAsset(Family), *Family.ToString(), *ClassName);
		return nullptr;
	}

	MetaSoundAssets.Add(Family, Asset);
	return Asset;
}

USoundBase* UGNAudioDirector::GetUsableMetaSound(EGNMetaSoundFamily Family, FName AssetName)
{
	const FName Name = AssetName.IsNone() ? MetaSoundAssetName(Family) : AssetName;
	USoundBase* const Asset = ResolveMetaSoundAsset(Name);
	if (!Asset)
	{
		return nullptr;
	}

	FGNMetaSoundAssetState& State = MetaSoundAssetStates.FindOrAdd(Name);
	if (State.bProbed)
	{
		// Cached answer, including the negative one. The probe runs ONCE per
		// asset, not once per footstep: UMetaSoundSource::IsParameterValid
		// reads the document on every call and footsteps fire up to 5/s.
		return State.bUsable ? Asset : nullptr;
	}
	State.bProbed = true;

	// THE PROBE. One typed FAudioParameter per contract slot, through the
	// engine-level virtual. A name the graph does not declare comes back
	// false; a name it declares with a DIFFERENT type also comes back false,
	// because the MetaSound override checks the declared data type — which is
	// correct: the play would write the wrong type into it.
	const GNDirectorPrivate::FGNMetaSoundFamilyDef& Def = GNDirectorPrivate::MetaSoundDef(Family);
	const TArray<FName>& Contract = MetaSoundContractNames(Family);
	TArray<FName> DeclaredNames;
	DeclaredNames.Reserve(Contract.Num());
	for (int32 Index = 0; Index < Contract.Num() && Index < Def.NumSlots; ++Index)
	{
		const FAudioParameter Probe = Def.Slots[Index].bFloat
			? FAudioParameter(Contract[Index], 0.0f)
			: FAudioParameter(Contract[Index], 0);
		if (Asset->IsParameterValid(Probe))
		{
			DeclaredNames.Add(Contract[Index]);
		}
	}
	SplitMetaSoundContract(Family, DeclaredNames, State.PresentNames, State.MissingNames);
	State.bUsable = IsMetaSoundFamilyUsable(Family, State.PresentNames);

	// ONE line per asset per epoch — the present/missing split is the whole
	// diagnostic, and it is what the W11 graph-authoring lane will read back
	// to prove a chooser was added without touching C++.
	FString PresentText;
	for (const FName& Present : State.PresentNames)
	{
		PresentText += Present.ToString();
		PresentText += TEXT(" ");
	}
	FString MissingText;
	for (const FName& Missing : State.MissingNames)
	{
		MissingText += Missing.ToString();
		MissingText += TEXT(" ");
	}
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] metasound family=%s asset='%s' declared_by_graph=%d present=[%s] missing=[%s] usable=%d"),
		GNDirectorPrivate::MetaSoundDef(Family).FamilyName, *Name.ToString(), DeclaredNames.Num(),
		*PresentText, *MissingText, State.bUsable ? 1 : 0);

	return State.bUsable ? Asset : nullptr;
}

void UGNAudioDirector::ApplyMetaSoundParams(UAudioComponent& Component, FName AssetName,
	const FGNMetaSoundParams& Params)
{
	const FGNMetaSoundAssetState* State = MetaSoundAssetStates.Find(AssetName);
	if (!State)
	{
		return;
	}

	// Only the names the probe found. A write to an undeclared name is a
	// silent no-op in the engine, so skipping it here changes nothing — but it
	// keeps the write list identical to the logged present list, which is what
	// makes the log a truthful record of what was sent.
	for (const FName& Name : State->PresentNames)
	{
		if (Name == FName(TEXT("InSurface")))
		{
			Component.SetIntParameter(Name, Params.Surface);
		}
		else if (Name == FName(TEXT("InThreatState")))
		{
			Component.SetIntParameter(Name, Params.ThreatState);
		}
		else if (Name == FName(TEXT("InIntensity")))
		{
			Component.SetFloatParameter(Name, Params.Intensity);
		}
		else if (Name == FName(TEXT("InAggression")))
		{
			Component.SetFloatParameter(Name, Params.Aggression);
		}
		else if (Name == FName(TEXT("InVariant")))
		{
			// INDEX_NONE means "no override" — the per-stinger assets are the
			// designed identity and must not be told a variant they do not have.
			if (Params.Variant != INDEX_NONE)
			{
				Component.SetIntParameter(Name, Params.Variant);
			}
		}
		else if (Name == FName(TEXT("InStormIntensity")))
		{
			Component.SetFloatParameter(Name, Params.StormIntensity);
		}
		else if (Name == FName(TEXT("InThreatTension")))
		{
			Component.SetFloatParameter(Name, Params.ThreatTension);
		}
	}
}

bool UGNAudioDirector::StartMetaSoundOnVoice(FGNDirectorVoice& Voice, USoundBase* Asset,
	float VolumeDb, float Pitch, bool bDry2D, const FVector& WorldLocation, float FalloffCm,
	EGNVoiceRole Role, TFunctionRef<void(UAudioComponent&)> SetParams)
{
	UWorld* const World = ResolveWorld();
	if (!World || !Asset)
	{
		return false;
	}

	if (!Voice.Component)
	{
		Voice.Component = NewObject<UAudioComponent>(World);
		// Same pooled lifecycle as StartClipOnVoice, for the same reasons:
		// no self-destroy while the ring holds the pointer, and an explicit
		// registration because PlayInternal does not register.
		Voice.Component->bAutoDestroy = false;
		Voice.Component->bStopWhenOwnerDestroyed = true;
		Voice.Component->RegisterComponentWithWorld(World);
	}

	UAudioComponent& Component = *Voice.Component;
	// SetSound STOPS a playing single-instance component (AudioComponent.cpp:
	// 364-389) and re-targets it, which is exactly the replace-on-play
	// behaviour the ring expects. It also swaps a pooled slot away from a
	// procedural wave without touching that wave — Voice.Wave is nulled below
	// so PumpVoiceLoop can never re-queue into a stale FIFO for this voice.
	Component.SetSound(Asset);
	Voice.Wave = nullptr;

	Component.bAllowSpatialization = !bDry2D;
	Component.bIsUISound = bDry2D;
	Component.bReverb = !bDry2D;
	Component.bSuppressSubtitles = true;
	Component.SetWorldLocation(WorldLocation);
	ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm);
	ApplyEarModeTo(Component, Role);

	// The same gain carrier as every other play in this file: ear-mode offset
	// and the player's music trim are added to the dB, the multiplier is the
	// only carrier, and TargetGainDb records what was actually played.
	VolumeDb += EarModeGainAdjustmentDb(Role);
	VolumeDb += PlayerRoleTrimDb(Role);
	Component.SetPitchMultiplier(FMath::Clamp(Pitch, 0.05f, 4.0f));

	// PARAMETERS BEFORE Play, and the ordering is the whole point. A write
	// before Play lands in UAudioComponent::InstanceParameters
	// (AudioComponent.h:189 through ISoundParameterControllerInterface::
	// SetParameters, SoundParameterControllerInterface.cpp:139-181), which
	// PlayInternal copies into the start request (AudioComponent.cpp:932) —
	// so the graph's first evaluation already has the values. Writing after
	// Play works too but needs an active sound to command.
	//
	// SetParams is the CALL SITE's writer (w21): the family decides which
	// parameter block it has, and the writer only writes the names the probe
	// found the graph declaring. That is the design's §3.0 shape — the seam
	// owns lifecycle and gain, and knows nothing about any contract row.
	SetParams(Component);

	Component.SetVolumeMultiplier(GNDirectorPrivate::DbToLinear(VolumeDb));
	Component.Play(0.0f);

	// A MetaSound voice records the ASSET name as its ClipId. It is not in
	// KnownClips and must not be looked up there — this name exists for the
	// dump, the relevel walk's "is this slot occupied" test, and the log.
	Voice.ClipId = Asset->GetFName();
	Voice.Role = Role;
	Voice.TargetGainDb = VolumeDb;
	Voice.bLooped = false;
	Voice.StartTimeSeconds = FPlatformTime::Seconds();

	UE_LOG(LogGNLog, Verbose,
		TEXT("[GNLog] metasound play family=%s asset='%s' gain_db=%.2f pitch=%.2f dry2d=%d"),
		*GNDirectorPrivate::MetaSoundFamilyNameForAsset(Asset->GetFName()),
		*Asset->GetFName().ToString(), VolumeDb, Pitch, bDry2D ? 1 : 0);
	return true;
}

bool UGNAudioDirector::PlayMetaSoundFamily(EGNMetaSoundFamily Family, const FGNMetaSoundParams& Params,
	float VolumeDb, float Pitch, bool bDry2D, const FVector& WorldLocation, float FalloffCm,
	EGNVoiceRole Role)
{
	// SyncMixWorld, like every other play entry point (D7). The probe is
	// cached, so calling this per footstep stays cheap.
	if (!SyncMixWorld())
	{
		return false;
	}

	USoundBase* const Asset = GetUsableMetaSound(Family, NAME_None);
	if (!Asset)
	{
		// FALSE IS THE CONTRACT: the caller keeps its loose-WAV branch. A
		// missing asset or an unauthored graph must never silence a sound.
		return false;
	}

	FGNDirectorVoice* const Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}
	const FName AssetName = Asset->GetFName();
	return StartMetaSoundOnVoice(*Voice, Asset, VolumeDb, Pitch, bDry2D, WorldLocation, FalloffCm, Role,
		[this, AssetName, Params](UAudioComponent& Component)
		{
			ApplyMetaSoundParams(Component, AssetName, Params);
		});
}

// =========================================================================
// One-shots
// =========================================================================

bool UGNAudioDirector::PlayOneShot(FName ClipId, float VolumeDb, float Pitch)
{
	if (!SyncMixWorld())
	{
		return false;
	}

	// THE MIRROR OF PlayMusicOneShot'S REFUSAL, and it was missing. A music-lane
	// id passed here plays as EGNVoiceRole::Prop on the shared one-shot ring: it
	// skips the music bus, its crossfade pair, its trim and its cache policy,
	// and if the bed is up the same cue plays twice. The other direction has
	// refused since the lane was added, so the asymmetry was the defect.
	//
	// The UNKNOWN-ID check is here for a second reason: AcquireOneShotVoice
	// RELEASES the slot it hands back, so validating after it means a bad id
	// kills whatever was playing in that slot and then fails. Both refusals run
	// before the ring is touched.
	const FGNDKnownClip* Known = KnownClips.Find(ClipId);
	if (!Known)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] one-shot REFUSED clip='%s' reason=unknown-id — not in the registry"),
			*ClipId.ToString());
		return false;
	}
	if (Known->Lane != EGNClipLane::Generated)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] one-shot REFUSED clip='%s' reason=not-in-generated-lane — music cues belong on PlayMusicOneShot/SetMusicBed"),
			*ClipId.ToString());
		return false;
	}

	// METASOUND CALL SITE 2 OF 2 (w19; tightened w21) — the STINGER route.
	// SetThreatState fires Stinger_Approach / Stinger_Whisper /
	// Stinger_Jumpscare through this function, and design_metasound.md
	// §3.2/§7 gives each its own asset; the four MS_GN_Stinger_* assets are on
	// disk (authored 2026-12-09, one per stinger). There is deliberately NO
	// second-chance family fallback: §3.2 says one asset per stinger and "do
	// not keep a duplicated competing asset", and a miss must play the loose
	// WAV below rather than a different stinger's identity.
	//
	// Asset-gated on purpose: a per-stinger graph that binds its wave and
	// declares nothing is the DESIGNED shape, so it plays. The parameter block
	// is still filled (InThreatState, and InAggression at full for the whisper)
	// because the writer only sends names the graph declares — on today's
	// zero-input graphs that is zero writes, which the w19 test pins. A clip
	// with no row in the route table (every other one-shot in the registry)
	// skips this branch entirely and keeps the loose-WAV play it shipped with.
	EGNMetaSoundFamily MetaFamily = EGNMetaSoundFamily::Stinger;
	FName MetaAssetName;
	if (MetaSoundRouteForClip(ClipId, MetaFamily, MetaAssetName))
	{
		if (USoundBase* const MetaAsset = GetUsableMetaSound(MetaFamily, MetaAssetName))
		{
			FGNMetaSoundParams Params;
			Params.ThreatState = static_cast<int32>(ThreatState);
			if (MetaFamily == EGNMetaSoundFamily::Whisper)
			{
				// The whisper's whole design is the Charge state it is fired
				// in (design §3.4): the graph gets the aggression at full.
				Params.Aggression = 1.0f;
			}
			if (FGNDirectorVoice* MetaVoice = AcquireOneShotVoice())
			{
				const FName AssetName = MetaAsset->GetFName();
				return StartMetaSoundOnVoice(*MetaVoice, MetaAsset, VolumeDb, Pitch,
					/*bDry2D*/ true, FVector::ZeroVector, /*FalloffCm*/ 0.0f, EGNVoiceRole::Prop,
					[this, AssetName, Params](UAudioComponent& Component)
					{
						ApplyMetaSoundParams(Component, AssetName, Params);
					});
			}
			return false;
		}
	}

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ true, /*FadeSeconds*/ 0.0f,
		FVector::ZeroVector, /*FalloffCm*/ 0.0f, EGNVoiceRole::Prop);
}

bool UGNAudioDirector::PlayEndoOneShot(FName ClipId, const FVector& WorldLocation, float VolumeDb, float Pitch)
{
	// D7 (w19): SyncMixWorld, not ResolveWorld. This was the one spatial play
	// entry point that did not go through the mix-world sync, so an Endo step
	// fired across a level travel could resolve the NEW world while the mix
	// still belonged to the old one — a voice started into a mix that is about
	// to be torn down. PlayOneShot, PlayCarouselCue and SetMusicBed all sync
	// first; the synchroniser's own comment explains why it is the only correct
	// world for a play to use.
	if (!SyncMixWorld())
	{
		return false;
	}

	// The same pitch spread as the player's footsteps, for the same reason:
	// Endo_Step_Metal_01..04 are 0.63-0.67 s long and he emits them on a cadence,
	// so unvaried they phase-lock into a machine hum. His steps are the
	// player's primary early-warning channel, which is exactly why they must
	// not become wallpaper.
	const float JitteredPitch = FMath::Clamp(
		Pitch * (1.0f + RandStream.FRandRange(-FootstepPitchJitter, FootstepPitchJitter)),
		0.05f, 4.0f);

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	// Occlusion: there is no occlusion path in this project's code to call
	// (grepping the module for Occlu/Attenuat returns nothing) and the
	// Resonance Audio plugin that would provide one has no ReverbVolumes yet —
	// MANIFEST.md §7 states the beds are dry by design because "the rooms come
	// from ReverbVolumes in-engine, and those do not exist yet". So this is
	// DISTANCE-aware (a real sphere with a log falloff, applied in code with no
	// attenuation asset) but not occlusion-aware, and pretending otherwise
	// would be a claim the level cannot currently support.
	//
	// The falloff IS ear-mode aware, because that is the one place the listen
	// mechanic can express RANGE — and EarModeRangeScale ships at 1.0, so by
	// default this is exactly EndoFalloffCm. A value above 1 would make him
	// audible FARTHER AWAY, which is the opposite of what GDD.md:45 promises
	// (the world narrows, HIS steps get louder); the knob is here so an owner
	// who disagrees can move it without touching this function.
	const float EffectiveFalloff = bEarMode
		? EndoFalloffCm * FMath::Clamp(EarModeRangeScale, 0.25f, 4.0f)
		: EndoFalloffCm;

	return StartClipOnVoice(*Voice, ClipId, VolumeDb, JitteredPitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		WorldLocation, EffectiveFalloff, EGNVoiceRole::Endo);
}

bool UGNAudioDirector::PlayCarouselCue(FName ClipId, const FVector& WorldLocation, float VolumeDb,
	float Pitch, float FadeSeconds)
{
	if (!SyncMixWorld())
	{
		return false;
	}

	// The same two refusals as PlayOneShot, and for the same reason: a bad id
	// must not touch the voice it is about to replace. KnownClips is also the
	// ONLY statement of whether this cue loops (Carousel_Running true, the other
	// two false) — the flag is read here, never guessed from the id.
	const FGNDKnownClip* Known = KnownClips.Find(ClipId);
	if (!Known)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] carousel cue REFUSED clip='%s' reason=unknown-id — not in the registry"),
			*ClipId.ToString());
		return false;
	}
	if (Known->Lane != EGNClipLane::Generated)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] carousel cue REFUSED clip='%s' reason=not-in-generated-lane — a music cue belongs on the music bus"),
			*ClipId.ToString());
		return false;
	}

	// ONE voice, replace-on-play. The carousel is one physical source and the
	// three cues are successive STATES of it (spin up -> run -> stop), so a
	// second call is the next state, not a layer: concurrency is 1 by design and
	// a new cue stops whatever the voice was playing. No ReleaseVoice first —
	// StartClipOnVoice resets the wave's FIFO and re-uses the registered
	// component, which is what every pooled play in this file does.
	return StartClipOnVoice(CarouselVoice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ Known->bLooped, /*bDry2D*/ false, FadeSeconds,
		WorldLocation, CarouselFalloffCm, EGNVoiceRole::Prop);
}

void UGNAudioDirector::StopCarouselCue(float FadeSeconds)
{
	if (CarouselVoice.ClipId.IsNone())
	{
		return;
	}

	// Clear bLooped FIRST. PumpVoiceLoop keys off it, so a voice still marked
	// looped would keep refilling the FIFO during its own fade-out and the cue
	// would never end.
	CarouselVoice.bLooped = false;

	if (FadeSeconds > 0.0f && CarouselVoice.Component)
	{
		// FadeOut ends by stopping the instance. The faded voice keeps its ClipId
		// until the next play on the voice, which re-uses it; PumpVoiceLoop is a
		// no-op once bLooped is false, so nothing re-queues it in the meantime.
		CarouselVoice.Component->FadeOut(FadeSeconds, 0.0f);
		return;
	}

	ReleaseVoice(CarouselVoice);
}

bool UGNAudioDirector::IsCarouselCuePlaying() const
{
	// Mirrors IsMusicPlaying: a clip named on the voice is not enough, because a
	// finished ONE-SHOT (SpinUp, Stop) leaves its id behind. The engine's own
	// IsPlaying() is the report that the instance is still running.
	return !CarouselVoice.ClipId.IsNone()
		&& CarouselVoice.Component != nullptr
		&& CarouselVoice.Component->IsPlaying();
}

bool UGNAudioDirector::IsClipRegistered(FName ClipId) const
{
	return KnownClips.Contains(ClipId);
}

bool UGNAudioDirector::IsClipLooped(FName ClipId) const
{
	const FGNDKnownClip* Known = KnownClips.Find(ClipId);
	return Known != nullptr && Known->bLooped;
}

// =========================================================================
// Music bus
// =========================================================================

float UGNAudioDirector::ResolveMusicFade(float FadeSeconds) const
{
	return FadeSeconds < 0.0f ? MusicCrossfadeSeconds : FadeSeconds;
}

bool UGNAudioDirector::SetMusicBed(FName MusicClipId, float GainDb, float FadeSeconds)
{
	// SyncMixWorld, not ResolveWorld: a music bed can be the first voice asked
	// for in a fresh world (a menu cue fired before the first Tick), and it must
	// not be refused by a channel still holding the dead world's ClipId.
	if (!SyncMixWorld())
	{
		return false;
	}

	if (MusicClipId.IsNone())
	{
		StopMusicBed(FadeSeconds);
		return true;
	}

	const float Fade = ResolveMusicFade(FadeSeconds);

	// A one-shot cue (a stinger, a cutscene bed) asked for as a BED would loop
	// for the rest of the night, which is not what any beat in the matrix wants.
	// Refused loudly rather than quietly looped.
	//
	// THE UNKNOWN-ID CASE IS A REFUSAL TOO, and it used to fall through: the
	// validation ran only `if` the id existed in KnownClips, then RetireChannel
	// retired the playing bed, then ResolveClip failed on the same id — so a
	// typo, or a play-map row added before the registry, silently faded the
	// current cue to nothing. Refusing before RetireChannel is the same rule
	// SetChannelClip documents for its own unplayable case: a channel that
	// cannot start must leave the previous mix alone, not half-retired.
	const FGNDKnownClip* Known = KnownClips.Find(MusicClipId);
	if (!Known)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music bed REFUSED clip='%s' reason=unknown-id — not in the registry, current bed left playing"),
			*MusicClipId.ToString());
		return false;
	}
	if (Known->Lane != EGNClipLane::Music)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music bed REFUSED clip='%s' reason=not-in-music-lane — a generated clip belongs on PlayOneShot"),
			*MusicClipId.ToString());
		return false;
	}
	if (!Known->bLooped)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music bed REFUSED clip='%s' reason=not-looped — use PlayMusicOneShot for a one-shot cue"),
			*MusicClipId.ToString());
		return false;
	}

	if (MusicChannel.Incoming.ClipId == MusicClipId)
	{
		// Same idempotence contract as SetChannelClip: re-assert the level, do
		// not restart the fade. A Blueprint that reports its music state every
		// frame is the documented caller.
		if (MusicChannel.Incoming.Component)
		{
			const float Effective = GainDb + EarModeGainAdjustmentDb(EGNVoiceRole::Music)
				+ PlayerRoleTrimDb(EGNVoiceRole::Music);
			MusicChannel.Incoming.Component->SetVolumeMultiplier(1.0f);
			MusicChannel.Incoming.Component->AdjustVolume(Fade,
				GNDirectorPrivate::DbToLinear(Effective), EAudioFaderCurve::SCurve);
			MusicChannel.Incoming.TargetGainDb = Effective;
		}
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] music bed reassert clip='%s' gain_db=%.2f fade=%.2f"),
			*MusicClipId.ToString(), GainDb, Fade);
		return true;
	}

	// Same retire-into-Outgoing shape as a bed channel: a UAudioComponent holds
	// one wave, so a crossfade needs the outgoing voice alive.
	RetireChannel(MusicChannel);

	const bool bStarted = StartClipOnVoice(MusicChannel.Incoming, MusicClipId, GainDb, 1.0f,
		/*bLooped*/ true, /*bDry2D*/ true, Fade,
		/*WorldLocation*/ FVector::ZeroVector, /*FalloffCm*/ 0.0f,
		/*Role*/ EGNVoiceRole::Music);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] music bed clip='%s' gain_db=%.2f fade=%.2f ear=%d started=%d trim_db=%.2f"),
		*MusicClipId.ToString(), GainDb, Fade, bEarMode ? 1 : 0, bStarted ? 1 : 0,
		PlayerRoleTrimDb(EGNVoiceRole::Music));
	return bStarted;
}

void UGNAudioDirector::StopMusicBed(float FadeSeconds)
{
	if (MusicChannel.Incoming.ClipId.IsNone())
	{
		return;
	}
	const float Fade = ResolveMusicFade(FadeSeconds);
	const FName Stopped = MusicChannel.Incoming.ClipId;

	if (MusicChannel.Incoming.Component)
	{
		MusicChannel.Incoming.Component->FadeOut(Fade, 0.0f, EAudioFaderCurve::SCurve);
	}
	if (MusicChannel.Outgoing.Component)
	{
		ReleaseVoice(MusicChannel.Outgoing);
	}
	MusicChannel.Outgoing = MusicChannel.Incoming;
	MusicChannel.Incoming = FGNDirectorVoice();

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] music bed stop clip='%s' fade=%.2f"), *Stopped.ToString(), Fade);
}

bool UGNAudioDirector::IsMusicPlaying() const
{
	return !MusicChannel.Incoming.ClipId.IsNone()
		&& MusicChannel.Incoming.Component != nullptr
		&& MusicChannel.Incoming.Component->IsPlaying();
}

bool UGNAudioDirector::PlayMusicOneShot(FName MusicClipId, float VolumeDb, float Pitch)
{
	// D7 (w19): the same missing synchronisation as PlayEndoOneShot — a stinger
	// fired by the GameMode across a level travel (the dawn cue after a win is
	// exactly this) resolved the new world without moving the mix, and the
	// voice's "revert" world was the wrong one. Sync first, then validate.
	if (!SyncMixWorld())
	{
		return false;
	}

	// A generated-lane id is refused rather than quietly played: the two lanes
	// are different buses with different sound groups, and a caller that mixed
	// them up should hear about it rather than get an SFX clip out of a music
	// call. An id in NEITHER lane is refused for the same reason and before the
	// same slot acquisition — the old code simply fell through to ResolveClip,
	// which failed only after AcquireOneShotVoice had already released a ring
	// slot that was playing.
	const FGNDKnownClip* Known = KnownClips.Find(MusicClipId);
	if (!Known)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music one-shot REFUSED clip='%s' reason=unknown-id — not in the registry"),
			*MusicClipId.ToString());
		return false;
	}
	if (Known->Lane != EGNClipLane::Music)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music one-shot REFUSED clip='%s' reason=not-in-music-lane — use PlayOneShot for a generated clip"),
			*MusicClipId.ToString());
		return false;
	}

	// The one-shot ring, deliberately: a stinger is short (the jumpscare cue is
	// 5.12 s, the win cue 14 s) and a one-shot is what the ring is for. Music
	// BEDS never come here — they would be stolen by the player's own footsteps,
	// which fire up to 5/s and take the oldest slot when the ring is full.
	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	const bool bPlayed = StartClipOnVoice(*Voice, MusicClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ true, /*FadeSeconds*/ 0.0f,
		FVector::ZeroVector, /*FalloffCm*/ 0.0f, EGNVoiceRole::Music);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] music one-shot clip='%s' gain_db=%.2f pitch=%.2f played=%d trim_db=%.2f"),
		*MusicClipId.ToString(), VolumeDb, Pitch, bPlayed ? 1 : 0,
		PlayerRoleTrimDb(EGNVoiceRole::Music));
	return bPlayed;
}

// =========================================================================
// Listen / ear mode — GDD.md:45
// =========================================================================

float UGNAudioDirector::EarModeGainAdjustmentDb(EGNVoiceRole Role) const
{
	return bEarMode ? EarModeRoleOffsetDb(Role) : 0.0f;
}

float UGNAudioDirector::EarModeRoleOffsetDb(EGNVoiceRole Role) const
{
	// The two halves of GDD.md:45's single sentence, on OPPOSITE signs: the
	// world narrows, and HE gets louder. Ducking the antagonist along with the
	// rain would delete the point of the mechanic, which is that listening makes
	// EXISTING information resolvable rather than adding any.
	switch (Role)
	{
	case EGNVoiceRole::Endo:
		return EarModeEndoBoostDb;
	case EGNVoiceRole::Bed:
	case EGNVoiceRole::Music:
	case EGNVoiceRole::Prop:
		return EarModeWorldDuckDb;
	case EGNVoiceRole::Footstep:
		// The player's OWN step is the one thing that must not change: the
		// sprint and puddle cues already carry that information, and filtering
		// your own footstep while trying to hear the world is the classic way
		// to make a listen mode feel broken.
		return 0.0f;
	default:
		return 0.0f;
	}
}

float UGNAudioDirector::PlayerRoleTrimDb(EGNVoiceRole Role) const
{
	// Music ONLY, and that is the design rather than an omission. The knob exists
	// because the music/dialogue RATIO was wrong (Research/beta1_receipt_2026-10-26.md
	// section 2.1); a trim that also moved the beds and the Endo would rescale the
	// whole mix and leave the ratio exactly where it was.
	return Role == EGNVoiceRole::Music ? PlayerMusicTrimDb : 0.0f;
}

bool UGNAudioDirector::ShouldRelevelLiveVoice(const FGNDirectorVoice& Voice, bool bIsRetiringSlot)
{
	// The full reason (drawing the engine's own fade-out behaviour) is on the
	// declaration in the header. In one line: a voice on its way to zero must be
	// left alone, because UAudioComponent::AdjustVolume would cancel that fade.
	return !bIsRetiringSlot
		&& Voice.Component != nullptr
		&& !Voice.ClipId.IsNone();
}

void UGNAudioDirector::RefreshPlayerMusicTrim()
{
	// The cast is a per-frame cost this subsystem can afford, and it is cheaper
	// than the alternative (an event from the settings object into the director,
	// which would need a delegate the project does not otherwise keep). Cached
	// would be faster and wrong: GEngine can replace the settings object.
	const UGNGameUserSettings* const Settings =
		GEngine ? Cast<UGNGameUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
	const float Desired = Settings ? Settings->GetMusicLoudnessDb() : 0.0f;

	if (FMath::IsNearlyEqual(Desired, PlayerMusicTrimDb, 0.01f))
	{
		return;
	}

	const float Delta = Desired - PlayerMusicTrimDb;
	PlayerMusicTrimDb = Desired;

	// Re-level the voices that are ALREADY playing, so dragging the slider
	// audibly moves a 60 s bed instead of waiting for the next cue. TargetGainDb
	// is the effective gain this voice was started with (StartClipOnVoice writes
	// it after the ear-mode offset), so adding the delta lands on the same
	// carrier and cannot square. A short fade, because a step would click.
	const float Step = 0.15f;
	int32 Relevelled = 0;
	int32 RetiringSkipped = 0;
	for (FGNDirectorVoice* Voice : { &MusicChannel.Incoming, &MusicChannel.Outgoing })
	{
		// D1: the Outgoing voice is already on a FadeOut to zero, and AdjustVolume
		// is not fade-aware (AudioComponent.cpp:1026-1027 clears bIsFadingOut and
		// :1076 retargets the fader). Re-levelling it during a crossfade would
		// leave the old bed playing forever. The decision is the seam, so it is
		// covered without a mixer: GrandpaNight.Audio.RelevelSkipsRetiringVoice.
		if (!ShouldRelevelLiveVoice(*Voice, /*bIsRetiringSlot*/ Voice == &MusicChannel.Outgoing))
		{
			// Counted only when a REAL voice was skipped for being retiring. An
			// empty slot reaches this branch too (the predicate rejects it) and
			// is not this defect; counting it would make the number meaningless.
			if (Voice->Component != nullptr && !Voice->ClipId.IsNone())
			{
				++RetiringSkipped;
			}
			continue;
		}
		Voice->Component->SetVolumeMultiplier(1.0f);
		Voice->Component->AdjustVolume(Step,
			GNDirectorPrivate::DbToLinear(Voice->TargetGainDb + Delta), EAudioFaderCurve::SCurve);
		Voice->TargetGainDb += Delta;
		++Relevelled;
	}

	// D5 (w19): the ONE-SHOT RING was the blind spot. This pass walked the two
	// bed/music crossfade slots only, so a music one-shot already playing —
	// STG_Win_Dawn is 14 s and CS_FINALE_Escape_Dawn is 86 s, both played
	// through PlayMusicOneShot — kept its start gain when the player moved the
	// slider, and only the next cue was correct. The ring is walked here too,
	// MUSIC ROLE ONLY: PlayerRoleTrimDb is music-only by design (a trim that
	// also moved footsteps and the Endo would rescale the whole mix and leave
	// the music/dialogue ratio where it was), so a ring slot carrying a
	// footstep or an Endo step must not move. No ring slot is ever a retiring
	// one — the crossfade's Outgoing is the only "fading to zero" state this
	// class has — so every live music slot is re-levelled.
	for (FGNDirectorVoice& Voice : OneShots)
	{
		if (Voice.Role != EGNVoiceRole::Music || !ShouldRelevelLiveVoice(Voice, /*bIsRetiringSlot*/ false))
		{
			continue;
		}
		Voice.Component->SetVolumeMultiplier(1.0f);
		Voice.Component->AdjustVolume(Step,
			GNDirectorPrivate::DbToLinear(Voice.TargetGainDb + Delta), EAudioFaderCurve::SCurve);
		Voice.TargetGainDb += Delta;
		++Relevelled;
	}

	// releveled/retiring_skipped are the game-thread record of what this pass
	// touched, and they are the only observable that distinguishes "the trim
	// skipped the retiring bed" from "the trim happened to run when no bed was
	// fading" — the fader itself is audio-thread only. Asserted by
	// GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] music trim applied trim_db=%.2f gain=%.4f delta_db=%+.2f releveled=%d retiring_skipped=%d"),
		PlayerMusicTrimDb, GNDirectorPrivate::DbToLinear(Desired), Delta, Relevelled, RetiringSkipped);
}

void UGNAudioDirector::ApplyEarModeTo(UAudioComponent& Component, EGNVoiceRole Role)
{
	// The engine's own per-component filter, not a submix and not an asset:
	// SetLowPassFilterEnabled / SetLowPassFilterFrequency (AudioComponent.h:702,
	// :715) are BlueprintCallable, need neither a ReverbVolume nor a Content/
	// asset, and are the only per-source filter this project can use.
	//
	// ⛔ THE SETTERS ALONE WERE A NO-OP ON EVERY NEW PLAY. MEASURED against
	// UE 5.9 this session:
	//   AudioComponent.cpp:1695-1709  SetLowPassFilterEnabled -> SendCommandToActiveSounds(...)
	//   AudioComponent.cpp:1719-1733  SetLowPassFilterFrequency -> SendCommandToActiveSounds(...)
	// Neither writes the component's own bEnableLowPassFilter (AudioComponent.h:228)
	// or LowPassFilterFrequency (:369). On a component that has not started yet
	// there IS no active sound, so both calls are silently dropped and the
	// following Play starts from the unmodified properties. PlayInternal copies
	// those properties into the new active sound (AudioComponent.cpp:807-810),
	// which is the one hook that exists for "this play starts filtered".
	//
	// So: write the PROPERTIES first (that is what a new play inherits), then
	// call the SETTERS (that is what a voice which is already audible reacts to,
	// and the path ReapplyEarModeToLiveVoices relies on).
	//
	// Written in BOTH directions on every play, not only while listening. A
	// pooled component low-passed by a bed during a listen would otherwise stay
	// filtered for the next footstep landing on the same ring slot, which is a
	// bug that only reproduces when the player happens to be holding Ctrl.
	const bool bWorld = (Role == EGNVoiceRole::Bed || Role == EGNVoiceRole::Music
		|| Role == EGNVoiceRole::Prop);
	const bool bFilterNow = bEarMode && bWorld;
	const float Freq = bFilterNow ? EarModeLowPassHz : 0.0f;

	Component.bEnableLowPassFilter = bFilterNow;
	// A frequency of 0.0 is the device sample rate and bypasses the filter
	// (AudioComponent.h:367), so disabling AND zeroing leaves nothing residual
	// for the next play on this pooled component to inherit.
	Component.LowPassFilterFrequency = Freq;

	Component.SetLowPassFilterEnabled(bFilterNow);
	Component.SetLowPassFilterFrequency(Freq);
}

void UGNAudioDirector::SetEarMode(bool bEnabled)
{
	// Guarded against the member, not a cvar, so a Blueprint that mirrors the
	// input axis every tick costs one comparison and emits no log spam.
	if (bEarMode == bEnabled)
	{
		return;
	}
	bEarMode = bEnabled;

	// The long voices need re-aiming: a bed that has been up for two minutes
	// does not hear about a mode change through StartClipOnVoice.
	ReapplyEarModeToLiveVoices();

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] EAR mode=%d lowpass_hz=%.0f world_duck_db=%.1f endo_boost_db=%.1f range_scale=%.2f"),
		bEarMode ? 1 : 0, EarModeLowPassHz, EarModeWorldDuckDb, EarModeEndoBoostDb, EarModeRangeScale);
}

void UGNAudioDirector::ReapplyEarModeToLiveVoices()
{
	// Only the voices long enough to still be audible. Incoming and Outgoing
	// alike, because during a crossfade both are real voices at real levels and
	// filtering only the incoming one would leave the outgoing bed at the old
	// filter for the whole fade.
	//
	// THE FILTER WAS NOT ENOUGH. The ear-mode offset is a ROLE GAIN folded into
	// the start gain (StartClipOnVoice), so a bed that was already up when the
	// mode toggled was re-filtered here but never re-levelled: the world stayed
	// at full loudness while muffled, and on exit it stayed ducked until the bed
	// restarted. The delta below is exact because the mode has exactly two
	// states and this function is only reached from SetEarMode after the flip:
	// enabling adds the role offset, disabling removes it. TargetGainDb is the
	// effective gain the voice was started with, so the adjustment rides the
	// same single carrier as everything else (FActiveSound::GetVolume multiplies
	// the fader by the multiplier; the multiplier is pinned to 1 exactly as in
	// RefreshPlayerMusicTrim).
	int32 Relevelled = 0;
	int32 RetiringSkipped = 0;
	auto Reaim = [this, &Relevelled, &RetiringSkipped](FGNDirectorVoice& Voice, bool bIsRetiringSlot)
	{
		if (Voice.Component == nullptr || Voice.ClipId.IsNone())
		{
			return;
		}

		// The FILTER is safe on a retiring voice: SetLowPassFilterEnabled /
		// SetLowPassFilterFrequency send a command to the active sound
		// (AudioComponent.cpp:1695-1733) and never touch its fader — that is why
		// the outgoing half has always been re-filtered below and must stay so,
		// or a toggle mid-crossfade would leave the fading bed at the old tone.
		ApplyEarModeTo(*Voice.Component, Voice.Role);

		const float Delta = bEarMode
			? EarModeRoleOffsetDb(Voice.Role)
			: -EarModeRoleOffsetDb(Voice.Role);
		if (Delta == 0.0f)
		{
			return;
		}
		// The GAIN write is the half that is not safe on a retiring voice: same
		// mechanism and same seam as the player-trim path. Skipping it leaves the
		// fade's target at 0, so the retired bed still stops.
		if (!ShouldRelevelLiveVoice(Voice, bIsRetiringSlot))
		{
			++RetiringSkipped;
			return;
		}
		Voice.Component->SetVolumeMultiplier(1.0f);
		Voice.Component->AdjustVolume(0.15f,
			GNDirectorPrivate::DbToLinear(Voice.TargetGainDb + Delta), EAudioFaderCurve::SCurve);
		Voice.TargetGainDb += Delta;
		++Relevelled;
	};

	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		Reaim(Channel.Incoming, /*bIsRetiringSlot*/ false);
		Reaim(Channel.Outgoing, /*bIsRetiringSlot*/ true);
	}
	Reaim(MusicChannel.Incoming, /*bIsRetiringSlot*/ false);
	Reaim(MusicChannel.Outgoing, /*bIsRetiringSlot*/ true);

	// D5 (w19): the one-shot ring, the same blind spot the trim pass had. The
	// long-lived non-bed voices live here — the >5 s stingers (STG_Win_Dawn 14 s,
	// CS_FINALE_Escape_Dawn 86 s) and the thunder one-shot — and they are
	// audible across a listen toggle, so they re-filter AND re-level with
	// everything else. No ring slot is retiring, so bIsRetiringSlot is false
	// for all of them; the role decides the delta, which is 0.0 for footsteps
	// by design (your own step must not change while listening — see
	// EarModeRoleOffsetDb), so a footstep slot gets the filter write only.
	for (FGNDirectorVoice& Voice : OneShots)
	{
		Reaim(Voice, /*bIsRetiringSlot*/ false);
	}

	// The same game-thread record as the trim line: the filter ran on every live
	// voice, the gain ran only on the ones that are not already fading out. A
	// flip during a crossfade is the ear-mode arm of D1.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] EAR live re-level voices=%d retiring_skipped=%d"),
		Relevelled, RetiringSkipped);
}

// =========================================================================
// Voice plumbing
// =========================================================================

FGNDirectorVoice* UGNAudioDirector::AcquireOneShotVoice()
{
	FGNDirectorVoice* Oldest = nullptr;
	for (FGNDirectorVoice& Voice : OneShots)
	{
		if (!Voice.Component || !Voice.Component->IsPlaying())
		{
			ReleaseVoice(Voice);
			return &Voice;
		}
		if (!Oldest || Voice.StartTimeSeconds < Oldest->StartTimeSeconds)
		{
			Oldest = &Voice;
		}
	}

	// Every slot busy. Steal the oldest rather than allocating a 13th source.
	// AudioMaxChannels=32 is a hard simultaneous-VOICE cap
	// (WindowsTargetSettings.h:97); at 3 beds x 2 + 12 one-shots the director
	// already accounts for 18, so growing without bound is the one way this
	// subsystem could start losing footsteps to the cap instead of to the
	// deliberate 5/s footstep limit.
	if (Oldest)
	{
		UE_LOG(LogGNLog, Verbose, TEXT("[GNLog] one-shot pool exhausted, stealing oldest voice"));
		ReleaseVoice(*Oldest);
	}
	return Oldest;
}

void UGNAudioDirector::ReleaseVoice(FGNDirectorVoice& Voice)
{
	if (UAudioComponent* Component = Voice.Component.Get())
	{
		// Stop only. The component stays REGISTERED and the wave stays alive so
		// the next play on this slot is a SetSound + queue rather than a
		// NewObject + RegisterComponentWithWorld + DestroyComponent — which at
		// 5 footsteps a second would be creating and tearing down a component
		// per step. Teardown is DestroyVoice's job: Deinitialize and
		// HandleWorldCleanup are the only callers.
		Component->Stop();
	}

	Voice.ClipId = NAME_None;
	Voice.TargetGainDb = 0.0f;
	Voice.bLooped = false;
	Voice.StartTimeSeconds = -1.0;
}

void UGNAudioDirector::DestroyVoice(FGNDirectorVoice& Voice)
{
	if (UAudioComponent* Component = Voice.Component.Get())
	{
		Component->Stop();
		Component->DestroyComponent();
	}
	Voice.Component = nullptr;
	// The wave is not destroyed explicitly: it is a UPROPERTY of a USTRUCT in a
	// UPROPERTY array, so nulling the reference hands it to the GC, and
	// destroying it while an audio-thread instance may still hold a raw pointer
	// to it is the unsafe half of that trade.
	Voice.Wave = nullptr;
	Voice.ClipId = NAME_None;
	Voice.TargetGainDb = 0.0f;
	Voice.bLooped = false;
	Voice.StartTimeSeconds = -1.0;
}

bool UGNAudioDirector::StartClipOnVoice(FGNDirectorVoice& Voice, FName ClipId, float VolumeDb, float Pitch,
	bool bLooped, bool bDry2D, float FadeSeconds, const FVector& WorldLocation, float FalloffCm,
	EGNVoiceRole Role)
{
	UWorld* World = ResolveWorld();
	if (!World)
	{
		return false;
	}

	const FGNDirectorClip* Clip = ResolveClip(ClipId);
	if (!Clip)
	{
		return false;
	}

	// Does this clip carry a float payload, i.e. was its source deeper than the
	// 16-bit the engine gate allows? Decided once, here, because it has to be
	// known BEFORE the wave is created AND it has to be re-checked for a pooled
	// wave, because the pool is not typed: a music channel that played a 16-bit
	// bed and then a 24-bit cue would otherwise queue float bytes over a wave
	// that still claims Int16, and the mixer would read the payload at half the
	// width - noise, not a subtle error.
	const bool bClipHasFloat = Clip->FloatPcm.Num() > 0;

	if (!Voice.Wave)
	{
		// Outer is this subsystem, not GetTransientPackage() as
		// GNVoiceSubsystem.cpp:310 does: a wave parented to the transient
		// package outlives the subsystem that made it, and a phase change would
		// leak one wave per clip. Parented here, they die together.
		Voice.Wave = bClipHasFloat
			? NewObject<UGNFloatProceduralWave>(this)
			: NewObject<USoundWaveProcedural>(this);
		Voice.Wave->bCanProcessAsync = true;
		Voice.Wave->SoundGroup = (Role == EGNVoiceRole::Music)
			? SOUNDGROUP_Music
			: SOUNDGROUP_Effects;
	}
	else
	{
		// A POOLED WAVE OF THE WRONG CLASS, IN EITHER DIRECTION. The pool hands
		// back whatever this channel last used, and only the float subclass
		// declares Float from GetGeneratedPCMDataFormat. QueueAudio sizes the
		// payload from that declaration, so the wave's class and the buffer's
		// width must agree or the bytes are reinterpreted.
		//
		// The upgrade (Int16 wave, float clip) was the one this comment used to
		// close. The DOWNGRADE was open: a slot that had played a 24-bit music
		// cue kept its UGNFloatProceduralWave, and the next 16-bit clip on that
		// slot — every footstep, prop and Endo step shares this ring with the
		// music one-shots — queued int16 bytes into a wave that still declared
		// Float. That is the same corruption in the opposite direction, and the
		// ring is deliberately shared, so it is normal play rather than misuse.
		// Replacing the wave is cheap: it is a subobject of this subsystem, and
		// the component below is re-pointed at whatever Wave ends up being.
		const bool bWaveIsFloat = Cast<UGNFloatProceduralWave>(Voice.Wave.Get()) != nullptr;
		if (bClipHasFloat != bWaveIsFloat)
		{
			Voice.Wave = bClipHasFloat
				? NewObject<UGNFloatProceduralWave>(this)
				: NewObject<USoundWaveProcedural>(this);
			Voice.Wave->bCanProcessAsync = true;
		}

		// A recycled slot still holds whatever the PREVIOUS clip left queued —
		// Stop() halts the instance but does not drain the wave's FIFO, so
		// queueing on top would play the tail of the old clip first. This is the
		// one case ResetAudio exists for (SoundWaveProcedural.h:86-88: "Remove
		// all queued data from the FIFO. This is only necessary if you want to
		// start over"). A one-shot that stopped 30 ms into a 3.4 s stinger
		// would otherwise leak 3.37 s of it into the next prop.
		Voice.Wave->ResetAudio();
		// Same reasoning for the sound group: a pooled component that played an
		// effect last time must not carry SOUNDGROUP_Effects into a music bus.
		Voice.Wave->SoundGroup = (Role == EGNVoiceRole::Music)
			? SOUNDGROUP_Music
			: SOUNDGROUP_Effects;
	}

	Voice.Wave->SetSampleRate(static_cast<uint32>(Clip->SampleRate));
	Voice.Wave->NumChannels = Clip->Channels;
	// Real duration, no infinite looping: the beds are looped by re-queue, not
	// by lying about the length.
	Voice.Wave->Duration = Clip->Duration;
	// THE QUEUE CALL, which is where 24-bit audio actually either survives or
	// does not.
	//
	// QueueAudio takes bytes either way (SoundWaveProcedural.h:84) and decides
	// the payload width from GetGeneratedPCMDataFormat, which a plain procedural
	// wave does not override. So the float path is not a different function - it
	// is the same function over a wave whose declared format is Float, and the
	// bytes are float32 either side. One branch, chosen by what the loader found.
	if (bClipHasFloat)
	{
		Voice.Wave->QueueAudio(
			reinterpret_cast<const uint8*>(Clip->FloatPcm.GetData()),
			Clip->FloatPcm.Num() * static_cast<int32>(sizeof(float)));
	}
	else
	{
		Voice.Wave->QueueAudio(Clip->Pcm.GetData(), Clip->Pcm.Num());
	}

	if (!Voice.Component)
	{
		Voice.Component = NewObject<UAudioComponent>(World);
		// Pooled, so it must NOT self-destruct on completion: the ring holds
		// TObjectPtrs to these and a self-destroyed component would dangle.
		Voice.Component->bAutoDestroy = false;
		Voice.Component->bStopWhenOwnerDestroyed = true;
		// Registration is not optional and PlayInternal does not do it: the
		// engine's own example path and this project's
		// GNVoiceSubsystem.cpp:329 both call it explicitly. An unregistered
		// component has no world as far as the mixer is concerned and the sound
		// is silently dropped.
		Voice.Component->RegisterComponentWithWorld(World);
	}

	UAudioComponent& Component = *Voice.Component;
	Component.SetSound(Voice.Wave);
	Component.bAllowSpatialization = !bDry2D;
	// ⛔⛔ TWO CLAIMS THAT WERE WRITTEN HERE WERE BOTH FALSE. Both are corrected
	// below, with the measurement that corrects them, because a comment that
	// misstates the engine is worse than no comment: it makes the next reader
	// "fix" the mix to satisfy a rule that does not exist.
	//
	// ⛔ CLAIM 1, RETRACTED: "DefaultEngine.ini:471 bSpatializeAllSources=True would
	// otherwise spatialize the beds and props like everything else."
	//   MEASURED 2026-10-04 against the real config (898 lines) and the real
	//   engine source. DefaultEngine.ini:471 is
	//     "; exactly this reason, choosing by provenance at GameUserSettings.cpp:1174:"
	//   - a comment about HDR/DLSS cvar write precedence, not audio. And
	//   `bSpatializeAllSources` occurs ONCE in the whole 898-line file, at :603, and
	//   that occurrence is ITSELF inside a comment listing properties that are not
	//   properties of UAudioSettings at all:
	//     "; ---   bSpatializeAllSources, bListenerFocusesSources, bEnableFocusInterpolation,"
	//   So the setting is not merely at the wrong line - it is ABSENT from the
	//   config entirely. It is not a property of UAudioSettings on this build (no
	//   engine header declares it either, verified by a recursive scan of
	//   Engine/Source). The recorded REASON was fiction on both halves.
	//
	//   THE FLAG ITSELF IS STILL CORRECT, for the boring reason: with the setting
	//   absent, the engine default already applies, and a dry bed must not be
	//   spatialised. That is a consequence, not a citation.
	//
	//   RE-MEASURED 2026-12-06 so the record above is not mistaken for a current
	//   pointer: the config is now 938 lines, `bSpatializeAllSources` STILL
	//   occurs exactly once (at :598, again inside the not-UAudioSettings
	//   comment), and :471 is now an unrelated comment line. The finding did not
	//   change; only every line number did, which is the point being made.
	//
	// ⛔ CLAIM 2, RETRACTED, AND IT IS THE ONE THAT MATTERED: "bIsUISound is the
	// engine's own 'no spatialisation, no world reverb, no occlusion' flag."
	//   MEASURED 2026-10-04. AudioComponent.h:222-224 says, in full:
	//     /** Whether or not this sound plays when the game is paused in the UI */
	//     UPROPERTY(..., Category = Sound, AdvancedDisplay)
	//     uint8 bIsUISound : 1;
	//   It is a UI/pause flag. EVERY consumer in Engine/Source agrees and none of
	//   them is reverb or spatialisation:
	//     AudioDevice.cpp:4228  PausedUpdate && !bIsUISound   (keep ticking while paused)
	//     AudioDevice.cpp:4405  LoopingMode != LOOP_Forever && !bIsUISound
	//     AudioDevice.cpp:4570  bGameTicking || bIsUISound    (concurrency while paused)
	//     AudioDevice.cpp:5203/5211  bShouldStopUISounds teardown
	//     AudioDevice.cpp:7762  bGameTicking || bIsUISound
	//     Audio.cpp:524  FSoundSource::IsGameOnly()
	//     Audio.cpp:840   global pitch scale is NOT applied to UI sounds
	//   So the recorded consequence was false: setting this on the beds does NOT
	//   take them out of world reverb.
	//
	// ⛔ AND THE REACHABILITY QUESTION ITERALLY CANNOT BE ANSWERED FROM THIS
	// COMMENT, so it is left open rather than answered in the direction this file
	// previously asserted. Reverb does not reach a source at all - it is resolved
	// PER LISTENER, by position:
	//     FAudioDevice::UpdateAudioVolumeEffects()  AudioDevice.cpp:4923
	//       for (FListener& Listener : Listeners)                      :4934
	//         GetAudioVolumeSettings(Listener.WorldID,
	//             Listener.Transform.GetLocation(), ...)                :4937
	//         Listener.ApplyInteriorSettings(...AudioVolumeID...)      :4939
	//   So whether the 13 placed and bound AudioVolumes are audible depends on
	//   whether the LISTENER - the UAudioListenerComponent on the player pawn -
	//   is inside one, and on nothing about bDry2D at all. Per-source
	//   spatialisation and bIsUISound are both irrelevant to that question.
	//   UNVERIFIED: whether the player listener actually enters those volumes
	//   during a night. Measuring it needs the pawn's listener position against
	//   each AudioVolume's bounds in PIE; no such run is on disk.
	//
	// WHAT bIsUISound = true ACTUALLY DOES to these beds, which is worth knowing
	// and is plausibly wanted: they keep playing and keep updating while the game
	// is paused, they survive a UI-sound teardown, and they ignore global pitch
	// scale - so a pause-menu pitch change will not detune the rain.
	Component.bIsUISound = bDry2D;
	// GATE 3 OF 3, and the only one that was CLOSED for every clip this director
	// has ever played. It goes here, immediately under the flag the retraction
	// above just corrected, because that retraction is the reason this line reads
	// the way it does: bIsUISound is NOT what takes a source out of world reverb,
	// and bDry2D is not what decides the send either.
	//
	// Reverb reaches a source through a chain of gates and this is the last one:
	//   AudioComponent.cpp:811   NewActiveSound.bReverb = bReverb;              <- this component
	//   SoundWave.cpp:3829       WaveInstance->bReverb = ActiveSound.bReverb;   (no SoundClass branch)
	//   SoundWave.cpp:3899       WaveInstance->bReverb = WaveInstance->bReverb && !WaveInstance->bIsMusic
	//                               && (AllowReverbForMultichannelSources || WaveInstance->WaveData->NumChannels <= 2);
	//   AudioMixerSource.cpp:1623  if (WaveInstance->bReverb) ... :1632 SetSubmixSendInfo(ReverbPluginSubmixPtr, WaveInstance->ReverbSendLevel);
	// :1623 is the master switch for the ACTUAL submux send, so with it closed the
	// ramp below was computed correctly and then thrown away before the mixer saw it.
	//
	// WHY IT WAS CLOSED, and this is measured on this build rather than inherited.
	// There are EXACTLY FOUR assignments to bReverb in all of Engine/Source/Runtime
	// (exhaustive scan of every .cpp/.h under Runtime): AudioComponent.cpp:811,
	// SoundWave.cpp:3793, :3829 and :3899. :3793 is the sound-class branch
	// (WaveInstance->bReverb = ActiveSound.bReverb || SoundClassProperties->bReverb)
	// and it never runs here - UGNAudioDirector assigns no USoundClass and the wave
	// is a USoundWaveProcedural carrying no SoundClassObject, grep: zero hits for
	// SetSoundClass / SoundClassObject / bIsMusic across Source/GrandpaNight. So
	// :3829 hands THIS component's value through, and UAudioComponent::bReverb is a
	// bare bitfield with no constructor initialiser (AudioComponent.h:265) on a
	// zeroed UObject - FALSE. FWaveInstance's own bReverb(true) at Audio.cpp:1067 is
	// overwritten by :3829 before anything reads it. Runtime receipt:
	// _staging\testrun_reverb_nullrhi.log:3078, `bReverb=0 bIsMusic=0
	// SoundClassOverride=null Sound=SoundWaveProcedural_0`.
	//
	// WHY IT IS TIED TO !bDry2D, and the dry case is measured, not a shrug. A dry
	// play never reaches the attenuation struct at all, and when bReverb IS set the
	// engine substitutes the device default for the ramp:
	//   AudioComponent.cpp:752    AttenuationSettingsToApply = bAllowSpatialization ? GetAttenuationSettingsToApply() : nullptr
	//   AudioComponent.cpp:826    bHasAttenuationSettings = (AttenuationSettingsToApply != nullptr)   -> false
	//   ActiveSound.cpp:72        bAudioLinkSpatializeAllSoundsCVar = 0, so the disjunct at :1182 is false
	//   ActiveSound.cpp:1187      the ELSE branch, so UpdateAttenuation is NEVER called
	//   ActiveSound.cpp:1189      ParseParams.ReverbSendMethod = EReverbSendMethod::Manual;   (FORCED)
	//   ActiveSound.cpp:1196      ManualReverbSendLevel = AudioDevice->GetDefaultReverbSendLevel()
	//                              -> AudioDevice.h:1935 -> AudioDevice.cpp:352 DefaultReverbSendLevel(0.0f)
	//                              -> AudioDevice.cpp:514 <- AudioSettings.cpp:43 (0.0f)
	//   SoundWave.cpp:3900        the gate OPENS on bReverb, which is the only thing this flag buys
	//   SoundWave.cpp:3902        Manual is taken, so the ramp is not read
	//   SoundWave.cpp:3904        ReverbSendLevel = Clamp(0.0f, 0, 1) = 0.0f
	// So on a dry play this flag moves the send from "never computed" to "computed
	// as zero" - the same number by a longer route - and NO field this file owns can
	// change it. The 0.0 has exactly two owners, a USoundClass's
	// Properties.Default2DReverbSendAmount (ActiveSound.cpp:1192) and
	// r.DefaultReverbSendLevel, and neither is reachable from here. Writing it as
	// !bDry2D is therefore not an aesthetic opinion that a rain bed is not a point
	// source - the engine has no such opinion - it is the only condition under which
	// the flag has ANY effect.
	//
	// CONSEQUENCE FOR THE SIX BEDS AND THE STINGERS, both dry, both unchanged here:
	// the beds loop through :739/:1283 and the stingers reach this function through
	// PlayOneShot (:660, and GrandpaNightGameMode.cpp:2037) and PlayMusicOneShot
	// (GNAudioPlayMap.cpp:457), so all of them keep bReverb = false and all of them
	// still send nothing to master reverb. That is the honest state: giving them a
	// send needs the 2D default raised in Config/** or a USoundClass assigned, and
	// NEITHER IS THIS FILE'S TO CHANGE. bIsMusic is deliberately NOT set either - it
	// is the second conjunct of :3899 and a hard gate at any channel count, and all
	// six beds are mono 48 kHz on disk, so the channel clause could never have saved
	// them. The earlier "music is exempt" theory was wrong on both counts and reached
	// the right answer for the wrong reason.
	Component.bReverb = !bDry2D;
	Component.bSuppressSubtitles = true;
	// Set after registration, not before: SetWorldLocation resolves against a
	// world the component does not have until it is registered.
	Component.SetWorldLocation(WorldLocation);

	// Attenuation is re-applied on EVERY play rather than only on the spatial
	// path, because a pooled component can have carried a 6000 cm Endo sphere
	// on a previous play. Applying a neutral block for the dry path keeps that
	// residual override from following the source onto the next prop; the dry
	// flags above already ignore it, and this makes the state correct rather
	// than merely inert.
	ApplySpatialAttenuation(Component, bDry2D ? 0.0f : FalloffCm);

	// The listen transform, at play time. A pooled component may have been left
	// low-passed by a previous play while the player was listening, so this is
	// written unconditionally in both directions rather than only when the mode
	// is on. See ApplyEarModeTo.
	ApplyEarModeTo(Component, Role);

	// The ear-mode boost/duck rides on the GAIN, not on the multiplier, for the
	// same reason the state's own trim does (FActiveSound::GetVolume multiplies
	// VolumeMultiplier by ComponentVolumeFader): adding it to VolumeDb here
	// means it goes down the same single carrier as the trim and the two cannot
	// square. For the Endo this is the GDD.md:45 payoff — he gets LOUDER while
	// the world gets quieter.
	VolumeDb += EarModeGainAdjustmentDb(Role);
	// The player's music trim rides the SAME carrier as the ear-mode offset, for
	// the same reason: it must not square against FActiveSound::GetVolume. Zero
	// for every role except Music, so this is a no-op for beds, props and steps.
	VolumeDb += PlayerRoleTrimDb(Role);

	Component.SetPitchMultiplier(FMath::Clamp(Pitch, 0.05f, 4.0f));

	if (FadeSeconds > 0.0f)
	{
		// FadeIn's level is the FADER target, and FActiveSound::GetVolume
		// (ActiveSound.cpp:1788-1790) MULTIPLIES the fader by VolumeMultiplier —
		// so the multiplier is pinned to 1 on this path or the two would square
		// and the bed would arrive 6 dB hot. It is also why nothing in this file
		// may read the multiplier back as "the level": the engine keeps the fade
		// target on the audio thread's FActiveSound and discards its request
		// (AudioComponent.cpp:962-970, :880-881), so 1.0 here is a
		// deliberate constant, not a missing value. The state's trim is recorded
		// on the voice instead — see FGNDirectorVoice::TargetGainDb.
		Component.SetVolumeMultiplier(1.0f);
		Component.FadeIn(FadeSeconds, GNDirectorPrivate::DbToLinear(VolumeDb), 0.0f, EAudioFaderCurve::SCurve);
	}
	else
	{
		// No fader on this path, so the multiplier carries the gain on its own.
		// Both branches record VolumeDb below, so the dump reads the same field
		// whichever one ran.
		Component.SetVolumeMultiplier(GNDirectorPrivate::DbToLinear(VolumeDb));
		Component.Play(0.0f);
	}

	Voice.ClipId = ClipId;
	Voice.Role = Role;
	// The one place a voice's level is recorded. Reached only on success, so a
	// clip that failed to load leaves a voice that claims nothing.
	Voice.TargetGainDb = VolumeDb;
	Voice.bLooped = bLooped;
	Voice.StartTimeSeconds = FPlatformTime::Seconds();
	return true;
}

void UGNAudioDirector::ApplySpatialAttenuation(UAudioComponent& Component, float FalloffCm)
{
	// Set at runtime on the component rather than through a USoundAttenuation asset.
	//
	// HISTORY, because the reason below used to be true and is now false. This
	// was written when the plan's Att_Grandpa / Att_Player did not exist, because
	// Content/ had no audio assets AT ALL (audio_integration_gap_2026-09-27.md
	// §1.3), and authoring one was out of scope for the task that added this.
	// That is no longer the situation: 61 clips are imported under Content/Audio
	// (SFX 49 + Music 12) and four USoundAttenuation assets now exist in
	// Content/Audio/Attenuation as ATT_GN_Park_Open / _Factory_Open /
	// _Tower_Close / _Home_Close, authored and read back by
	// _staging/build/author_audio_zones.py.
	//
	// WHY IT IS STILL CORRECT TO DO THIS IN CODE, which is a different question
	// from whether the assets exist, and the distinction is worth keeping:
	//  1. PER-SPACE vs PER-VOICE. The four assets describe a SPACE (how the
	//     tower shaft should sound from a fixed listener point). This function
	//     describes a VOICE, and the falloff is a per-call argument computed from
	//     the ear-mode distance tiers, so it changes with every play. An asset
	//     cannot carry a per-call radius without being re-authored per distance
	//     band, and there are four bands (Near 3600 / Close 1200 and the
	//     far/2D cases) x four spaces = 16 assets to keep in sync by hand.
	//  2. AdjustAttenuation sets bOverrideAttenuation and AttenuationOverrides
	//     itself (AudioComponent.cpp: UAudioComponent::AdjustAttenuation) and
	//     pushes the change to ALREADY-PLAYING instances. An asset assigned to
	//     the component would not, so a voice that changes ear-mode mid-play
	//     would keep its old curve.
	//  3. The 2D/neutral case below is a deliberate block of five explicit
	//     fields. A per-space asset has no representation for "this play is dry
	//     and must not inherit the room", so it cannot express the dry lanes.
	//
	// SO THE ASSETS ARE NOT ORPHANED, they are PER-SPACE, and the honest
	// statement is that no consumer exists for them yet: a per-space falloff
	// would be applied by an AudioVolume, and AAudioVolume has no Attenuation
	// property in 5.8 (author_audio_zones.py's own header notes this, alongside
	// the fact that a reverb zone has no bEnableInSpace/Attenuation either). The
	// correct consumer is a per-space sound asset or an audio component in the
	// level, and the zone table's `attenuation=` field is validated in preflight
	// but is NOT yet wired to anything. That is a known open item, recorded
	// rather than papered over -- see Research/audio_zone_wiring_gap_2026-09-29.md.
	//
	FSoundAttenuationSettings Settings;

	if (FalloffCm <= 0.0f)
	{
		// Neutral block for a 2D source: no spatialization from attenuation, no
		// distance falloff, no occlusion. Written explicitly so the values are
		// known rather than whatever a previous spatial play left behind.
		Settings.bSpatialize = false;
		Settings.bEnableOcclusion = false;
		Settings.DistanceAlgorithm = EAttenuationDistanceModel::Logarithmic;
		Settings.AttenuationShape = EAttenuationShape::Sphere;
		Settings.AttenuationShapeExtents = FVector::ZeroVector;
		Settings.FalloffDistance = 0.0f;
	}
	else
	{
		Settings.bSpatialize = true;
		// No occlusion path exists to enable: see PlayEndoOneShot.
		Settings.bEnableOcclusion = false;
		// Logarithmic, not linear: GrandmasNightGameMode's own audio tiers are
		// distance bands (Near 3600 cm, Close 1200 cm —
		// GrandpaNightGameMode.h:88-90), and a log curve is the one that reads as
		// "he is getting closer" across the whole band rather than going silent
		// and then arriving.
		Settings.DistanceAlgorithm = EAttenuationDistanceModel::Logarithmic;
		Settings.AttenuationShape = EAttenuationShape::Sphere;
		// For a Sphere only X is read, Y and Z are unused (FBaseAttenuationSettings
		// on AttenuationShapeExtents: "Sphere - X is Sphere Radius. Y and Z are
		// unused").
		Settings.AttenuationShapeExtents = FVector(FalloffCm, 0.0f, 0.0f);
		Settings.FalloffDistance = FalloffCm;
	}

	// THE REVERB RAMP, and its POSITION in this function - after the shape is
	// known, above AdjustAttenuation - is the entire content of this fix. Read it
	// against the engine's own constructor:
	//
	//   SoundAttenuation.cpp:73-77, in FSoundAttenuationSettings::FSoundAttenuationSettings
	//       , ReverbWetLevelMin(0.3f)
	//       , ReverbWetLevelMax(0.95f)
	//       , ReverbDistanceMin(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X))
	//       , ReverbDistanceMax(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X) + FalloffDistance)
	//
	// At the `FSoundAttenuationSettings Settings;` line above, the struct is
	// default-constructed, so AttenuationShapeExtents is still ZeroVector at the
	// moment those two ctor lines run and BOTH distances capture 0.0f. Nothing
	// refreshed them once the `else` branch assigned the extent and
	// FalloffDistance, and ReverbSendMethod defaults to Linear
	// (SoundAttenuation.cpp:35) - so the Manual branch that ManualReverbSendLevel
	// (0.0f) at :77 would otherwise have taken is NOT the branch that is taken.
	// The Linear ramp degenerated (SoundWave.cpp:3909-3915):
	//
	//     Denom     = Max(0 - 0, 1)             = 1
	//     Alpha     = Clamp(Distance / 1, 0, 1) = 1     for any Distance >= 1 cm
	//     SendLevel = Lerp(0.3, 0.95, 1.0)      = 0.95
	//
	// Every spatialised source in the project sent at MAXIMUM wetness at EVERY
	// distance, permanently. Too wet and completely flat - never absent - which is
	// exactly why it presented as "the reverb sounds wrong" rather than "there is no
	// reverb", and why nobody described 0.95-everywhere as silence.
	//
	// DERIVED, NEVER LITERAL, and that is the substance rather than a style note.
	// Both distances are computed from the two fields set by the branches above,
	// using the engine's own formula, so each number has exactly ONE owner and
	// AttenuationShapeExtents stays the single source of truth. A literal pair here
	// would be the BatteryLowFraction shape of defect - one number, two owners, one
	// of them a comment - and it would silently disagree with the shape the first
	// time a distance tier changed.
	//
	// Meaning, per SoundAttenuation.h:363-377: at ReverbDistanceMin the source
	// sends ReverbWetLevelMin (0.3 - dry, right on top of the listener) and at
	// ReverbDistanceMax it sends ReverbWetLevelMax (0.95 - wet, across the room).
	// That is the curve the Min/Max pair exists for. The inner radius is the sphere
	// radius, AttenuationShapeExtents.X; the outer is that plus FalloffDistance.
	//
	// The SAME trap is armed one line below it in the engine, at
	// SoundAttenuation.cpp:80-81, for PriorityAttenuationDistanceMin/Max, read from
	// the same two fields. It is inert today because bEnablePriorityAttenuation
	// defaults false (:24) and nothing here sets it - deliberately NOT set here
	// either, because writing a distance pair that is never read is exactly the
	// dead code this project does not ship. Whoever enables it must refresh those
	// two at this same point, with the same formula and the names swapped.
	const float ReverbInnerCm = UE_REAL_TO_FLOAT(Settings.AttenuationShapeExtents.X);
	Settings.ReverbDistanceMin = ReverbInnerCm;
	Settings.ReverbDistanceMax = ReverbInnerCm + Settings.FalloffDistance;

	// WHY THE DRY BRANCH STILL EVALUATES TO 0/0 HERE, AND WHY THAT IS NOT A SECOND
	// INSTANCE OF THIS BUG. Do not "fix" it with a special case.
	//
	// A dry play never reaches this struct at all:
	//   StartClipOnVoice, `Component.bAllowSpatialization = !bDry2D;`   (false when dry)
	//   AudioComponent.cpp:488 and :752  AttenuationSettingsToApply = bAllowSpatialization ? ... : nullptr
	//   AudioComponent.cpp:826          NewActiveSound.bHasAttenuationSettings = (AttenuationSettingsToApply != nullptr)
	//   ActiveSound.cpp:1182-1198       bHasAttenuationSettings is FALSE, so the ENGINE
	//                                     takes its own else branch:
	//                                       ParseParams.ReverbSendMethod = Manual;
	//                                       ManualReverbSendLevel = SoundClass->Properties.Default2DReverbSendAmount
	//                                                           or AudioDevice->GetDefaultReverbSendLevel();
	//                                     and both of those default to 0.0f (SoundClass.cpp:34,
	//                                     AudioDevice.cpp:352), so SoundWave.cpp:3904 yields
	//                                     ReverbSendLevel = 0.
	//
	// The six beds therefore send NOTHING to master reverb, which is precisely the
	// intent the "per-space asset has no representation for this play is dry"
	// paragraph above already promised, and which the neutral block already
	// delivers "rather than merely inert" (see the StartClipOnVoice comment on why
	// attenuation is re-applied on every play). bEnableReverbSend is read at
	// exactly one place, ActiveSound.cpp:2055, inside UpdateAttenuation - which
	// this path never calls - so setting it false in the dry block would be dead
	// code wearing the costume of a fix. Measured on this build, not assumed.
	//
	// Two consequences worth keeping. (1) The beds are already dry, so this fix
	// changes nothing for them and everything for the 52 generated clips and the
	// 44 voice lines, which is where the 0.95 was actually audible. (2) Because
	// AudioComponent.cpp:488 discards the struct whenever bAllowSpatialization is
	// false, the WET branch's ramp has to be right on its own merits: for a dry
	// play it is thrown away, and for a spatialised play it IS the entire send.
	Component.AdjustAttenuation(Settings);
}

// =========================================================================
// Clip resolution — the only door to audio data
// =========================================================================

FString UGNAudioDirector::ClipFilePath(FName ClipId, EGNClipLane Lane) const
{
	// ABSOLUTE, and derived from FPaths::ProjectDir() exactly the way
	// UGNVoiceSubsystem does it at GNVoiceSubsystem.cpp:203 and :296
	// (ConvertRelativePathToFull(FPaths::ProjectDir()) / "Audio/Voice/<file>").
	// Reasons, in order of how much they matter:
	//   1. The project ships audio as LOOSE files and cooks none of it — there
	//      is no pak and no /Game/ mount for Audio/Generated, so a /Game/ path
	//      would resolve to nothing at runtime.
	//   2. FPaths::ProjectDir() is the only root that is the same in the
	//      editor, in PIE and in a packaged build of this layout, and it is
	//      what the already-proven voice path uses, so both subsystems resolve
	//      to the same tree.
	//   3. ConvertRelativePathToFull is belt-and-braces: it collapses the
	//      "../../../GNight" form that ProjectDir() can hand back when the
	//      process was started from Binaries, which is what the voice
	//      subsystem's own comment describes.
	// It is NOT relative to FPaths::BaseDir(), which in the editor is the
	// project root but under a packaged build is the executable's directory.
	//
	// THE LANE IS A SWITCH, NOT A STRING. The folder comes from the
	// enumerator and is spelled by this function; the caller never supplies a
	// path. That is what keeps the traversal guard meaningful now that a second
	// folder exists — there is no way for a caller to reach Audio/Voice/ (there
	// is no lane for it) or Audio/Raw/ or anywhere else, by construction rather
	// than by a substring check that a crafted id could defeat.
	//
	// The ClipId is still sanitised, and not only for tidiness: FName carries
	// arbitrary text, and "../Voice/ignat_01" is a legal FName. The registry
	// lookup in ResolveClip already refuses any id that is not one of the 64
	// literal names in GClipTable, so this is the second of two independent
	// guards rather than the only one.
	const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
	const TCHAR* Folder = TEXT("");
	switch (Lane)
	{
	case EGNClipLane::Generated: Folder = TEXT("Audio/Generated"); break;
	case EGNClipLane::Music:     Folder = TEXT("Audio/Music");     break;
	default:
		// No enumerator, no folder. Unreachable while EGNClipLane has exactly
		// these two values, and returning an empty path is what makes it
		// unreachable rather than merely unlikely.
		return FString();
	}

	const FString Id = ClipId.ToString();
	if (Id.IsEmpty() || Id.Contains(TEXT("/")) || Id.Contains(TEXT("\\")) || Id.Contains(TEXT("..")))
	{
		return FString();
	}

	if (Lane == EGNClipLane::Music)
	{
		// THE 24-BIT MASTER IS PREFERRED, and this inverts the earlier preference
		// for a 16-bit copy.
		//
		// The old rule returned Audio/Music/PCM16/<id>.wav whenever that file
		// existed, because ParsePcmWav would then narrow the 24-bit original to
		// 16 bits anyway and the pre-converted copy saved the conversion. With
		// FGNWaveReader in play that trade is no longer free: it costs EIGHT BITS
		// of every music cue, permanently, in exchange for a little CPU on one
		// load. The owner's requirement is that the engine take 24-bit/48 kHz
		// audio, so the deeper file wins.
		//
		// AND THE PCM16 FALLBACK NOW EXISTS, instead of being described. This
		// function used to promise it in a comment and then return the 24-bit
		// path unconditionally, so on a tree where the original was missing the
		// read failed closed and ResolveClip had no clip at all — the exact
		// case the paragraph above said was covered. The probe is one FileExists
		// call on the miss path only; the 12 PCM16 WAVs are on disk today, so a
		// deleted or renamed master degrades to the 16-bit copy with a Warning
		// that names the 8 bits lost, rather than to silence with a generic
		// "cannot read" line.
		const FString Master = BaseDir / Folder / (Id + TEXT(".wav"));
		if (!IFileManager::Get().FileExists(*Master))
		{
			const FString Fallback = BaseDir / Folder / TEXT("PCM16") / (Id + TEXT(".wav"));
			if (IFileManager::Get().FileExists(*Fallback))
			{
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] music clip '%s': 24-bit master missing, using the PCM16 copy (8 bits lost)"),
					*Id);
				return Fallback;
			}
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] music clip '%s': neither the 24-bit master nor a PCM16 copy exists"), *Id);
		}
		return Master;
	}

	return BaseDir / Folder / (Id + TEXT(".wav"));
}

const FGNDirectorClip* UGNAudioDirector::ResolveClip(FName ClipId)
{
	// THE VOICE GUARD. The registry is built exclusively from the 64 literal ids
	// in GClipTable, spanning two lanes, and Audio/Voice/ is NEITHER of them — so
	// a voice id ("ignat_01", "grandpa_03_ru") has no registry row, cannot be
	// queued, cannot be spatialised, and cannot be mixed into the ambience or
	// music bus. That is a structural guarantee rather than a comment: the only
	// caller of QueueAudio in this file is StartClipOnVoice, and
	// StartClipOnVoice only ever gets here.
	const FGNDKnownClip* Known = KnownClips.Find(ClipId);
	if (!Known)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] unknown clip '%s' — not in Audio/Generated or Audio/Music (voice ids are owned by UGNVoiceSubsystem and are deliberately not routable here)"),
			*ClipId.ToString());
		return nullptr;
	}

	if (const TSharedPtr<const FGNDirectorClip>* Cached = ClipCache.Find(ClipId))
	{
		return Cached->Get();
	}

	// Lazy first read. The whole library is 9.5 MB on disk (MANIFEST.md §4) and
	// the six beds alone are 6.15 MB, so this cache is bounded by the size of
	// the source folders and can never grow without limit.
	const FString WavPath = ClipFilePath(ClipId, Known->Lane);
	if (WavPath.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] clip '%s' has no resolvable path for its lane"), *ClipId.ToString());
		return nullptr;
	}

	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *WavPath))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] cannot read %s"), *WavPath);
		return nullptr;
	}

	TSharedPtr<FGNDirectorClip> Clip = MakeShared<FGNDirectorClip>();
	if (!GNDirectorPrivate::ParsePcmWav(Bytes, Clip->Pcm, Clip->SampleRate, Clip->Channels, Clip->SourceBitDepth))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] %s is not 1-8ch / 16-or-24-bit PCM"), *WavPath);
		return nullptr;
	}

	// Pcm is ALWAYS 16-bit by this point — ParsePcmWav narrows 24-bit masters —
	// so the duration arithmetic is the same expression for both lanes. That is
	// the whole reason the conversion lives in the parser rather than here.
	Clip->Duration = static_cast<float>(Clip->Pcm.Num())
		/ static_cast<float>(GNDirectorPrivate::BytesPerSecond(Clip->SampleRate, Clip->Channels));
	Clip->bLooped = Known->bLooped;

	// FULL-PRECISION READ, for the clips that HAVE more than 16 bits to lose.
	//
	// ParsePcmWav has already produced a working 16-bit Pcm by this point, so
	// this is strictly additive: if the float read fails for any reason the clip
	// still plays, at 16 bits, exactly as before. Nothing below is on the
	// critical path to a playable sound.
	//
	// A float payload is 4 bytes per sample where Pcm is 2, so this doubles the
	// memory a music bed holds. That is the deliberate cost of not throwing away
	// eight bits, and it is why the read is attempted only when
	// SourceBitDepth says there is something to preserve: the 52 generated SFX
	// are 16-bit on disk and never enter this branch.
	if (Clip->SourceBitDepth > 16)
	{
		FString FfError;
		FGNWaveInfo FfInfo;
		// ReadHeader first, and pass ITS output to the payload read: the reader
		// re-parses the header and refuses a payload whose format disagrees with
		// the Info it was handed (GNAudio24.cpp:351), so a default-constructed
		// struct would fail every time and the branch would be dead by accident.
		if (FGNWaveReader::ReadHeader(WavPath, FfInfo, FfError)
			&& FGNWaveReader::ReadInterleavedFloats(WavPath, FfInfo, Clip->FloatPcm, FfError))
		{
			// Duration must come from the float payload, not from Pcm, or the wave
			// is told it is shorter than the audio it is about to be handed.
			Clip->Duration = static_cast<float>(Clip->FloatPcm.Num())
				/ static_cast<float>(FMath::Max(1, Clip->Channels * Clip->SampleRate));
		}
		else
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] %s is %d-bit on disk but the float read failed (%s) - playing it narrowed to 16-bit"),
				*WavPath, Clip->SourceBitDepth, *FfError);
		}
	}

	// The source depth is in the line on purpose: a 24-bit music master arriving
	// as 16-bit is a change to the audio that happened in this function, and a
	// log that reported only the output format would hide it.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] loaded %s: %d ch, %d Hz, %.2f s, %d KB, source %d-bit -> 16-bit%s"),
		*WavPath, Clip->Channels, Clip->SampleRate, Clip->Duration, Clip->Pcm.Num() / 1024,
		Clip->SourceBitDepth, Clip->bLooped ? TEXT(" (looped)") : TEXT(""));

	ClipCache.Add(ClipId, Clip);

	// The music lane made this cache an order of magnitude bigger, so it now has
	// a bound and a trim. See TrimMusicCache for the numbers.
	//
	// JustLoaded is passed because the clip being returned is NOT yet on any
	// voice: StartClipOnVoice sets Voice.ClipId only after this returns, so
	// without naming it here the trim could evict the largest music clip — which
	// on a cold cache is exactly the one just added — and ResolveClip would then
	// return a pointer into a TSharedPtr that only a soon-to-destroy local was
	// holding. That is a use-after-free, not a subtle quality issue.
	if (Known->Lane == EGNClipLane::Music)
	{
		TrimMusicCache(ClipId);
	}

	return Clip.Get();
}

void UGNAudioDirector::TrimMusicCache(const FName& JustLoaded)
{
	// WHY THIS EXISTS. The header used to say the cache is "bounded by the size of
	// the source library — 9.5 MB on disk (MANIFEST.md §4)". That was true for
	// Audio/Generated/ and stopped being true the moment the music lane was added:
	// Audio/Music/ is 163.7 MB of 24-bit stereo, which is ~109 MB once narrowed
	// to the 16 bits USoundWaveProcedural accepts. A night that touches the park
	// bed, the factory bed, both chases, the menu and the three cutscene cues
	// would hold ~109 MB of PCM for the whole game instance, and a looped bed
	// re-queues from this cache every second, so the data has to STAY resident
	// while it plays.
	//
	// So the cache is capped and trimmed, rather than left to grow. Eviction is
	// LARGEST-FIRST among music clips that no live voice is using, which is
	// chosen over least-recently-used because it converges in one pass and needs
	// no per-entry timestamp — a music clip is 9-16 MB, so dropping the biggest
	// is almost always the single clip that brings the cache back under the cap.
	//
	// A generated clip is NEVER evicted: all 52 together are 10.8 MB, and the
	// footstep and stinger lanes are the ones that must never miss.
	//
	// A live voice is never evicted, and "live" is built from every voice this
	// class owns — the three bed channels' Incoming and Outgoing, the music
	// channel's Incoming and Outgoing, and all twelve one-shot ring slots. A
	// bed that was evicted while playing would starve its own re-queue loop and
	// die mid-note, which is the failure this whole function exists to prevent.
	const int64 CapBytes = static_cast<int64>(MaxMusicCacheMb * 1024.0 * 1024.0);
	if (CapBytes <= 0)
	{
		return;   // 0 disables the bound entirely, which is a legitimate choice
	}

	auto TotalMusicBytes = [this]()
	{
		int64 Total = 0;
		for (const TPair<FName, TSharedPtr<const FGNDirectorClip>>& Pair : ClipCache)
		{
			const FGNDKnownClip* Known = KnownClips.Find(Pair.Key);
			if (Known && Known->Lane == EGNClipLane::Music && Pair.Value.IsValid())
			{
				Total += GNDirectorPrivate::ClipMemoryBytes(*Pair.Value);
			}
		}
		return Total;
	};

	int64 Total = TotalMusicBytes();
	if (Total <= CapBytes)
	{
		return;
	}

	// The live set, gathered once. JustLoaded is pre-seeded: the caller is still
	// holding the only reference to it and no voice has claimed it yet.
	TSet<FName> Live;
	if (!JustLoaded.IsNone())
	{
		Live.Add(JustLoaded);
	}
	auto MarkLive = [&Live](const FGNDirectorVoice& Voice)
	{
		if (!Voice.ClipId.IsNone())
		{
			Live.Add(Voice.ClipId);
		}
	};
	for (const FGNAmbienceChannel& Channel : BedChannels)
	{
		MarkLive(Channel.Incoming);
		MarkLive(Channel.Outgoing);
	}
	MarkLive(MusicChannel.Incoming);
	MarkLive(MusicChannel.Outgoing);
	for (const FGNDirectorVoice& Voice : OneShots)
	{
		MarkLive(Voice);
	}

	// Largest first, so the fewest possible clips leave the cache.
	TArray<FName> Evictable;
	int64 EvictableBytes = 0;
	for (const TPair<FName, TSharedPtr<const FGNDirectorClip>>& Pair : ClipCache)
	{
		const FGNDKnownClip* Known = KnownClips.Find(Pair.Key);
		if (Known && Known->Lane == EGNClipLane::Music && Pair.Value.IsValid() && !Live.Contains(Pair.Key))
		{
			Evictable.Add(Pair.Key);
			EvictableBytes += GNDirectorPrivate::ClipMemoryBytes(*Pair.Value);
		}
	}
	Evictable.Sort([this](const FName& A, const FName& B)
	{
		const TSharedPtr<const FGNDirectorClip>* Pa = ClipCache.Find(A);
		const TSharedPtr<const FGNDirectorClip>* Pb = ClipCache.Find(B);
		const int64 SizeA = (Pa && Pa->IsValid()) ? GNDirectorPrivate::ClipMemoryBytes(**Pa) : 0;
		const int64 SizeB = (Pb && Pb->IsValid()) ? GNDirectorPrivate::ClipMemoryBytes(**Pb) : 0;
		return SizeA > SizeB;
	});

	// Captured BEFORE the removals, so the log line reports a real before/after
	// pair rather than the same number twice.
	const int64 BeforeBytes = Total;

	int32 Evicted = 0;
	for (const FName& Id : Evictable)
	{
		if (Total <= CapBytes)
		{
			break;
		}
		if (const TSharedPtr<const FGNDirectorClip>* Found = ClipCache.Find(Id))
		{
			if (Found->IsValid())
			{
				Total -= GNDirectorPrivate::ClipMemoryBytes(**Found);
			}
			ClipCache.Remove(Id);
			++Evicted;
		}
	}

	// A cap that could not be met — every music clip is live — is worth saying
	// out loud, because the alternative is a silent return to "the music just
	// stopped appearing" with nothing in the log to explain it.
	if (Total > CapBytes)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] music cache OVER CAP after trim: %.1fMB > %.1fMB, every remaining music clip is playing. The cap is a tuning value (MaxMusicCacheMb), not a hard limit."),
			static_cast<double>(Total) / (1024.0 * 1024.0), MaxMusicCacheMb);
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] music cache trimmed evicted=%d live_protected=%d before=%.1fMB after=%.1fMB cap=%.1fMB (evictable was %.1fMB)"),
		Evicted, Live.Num(),
		static_cast<double>(BeforeBytes) / (1024.0 * 1024.0),
		static_cast<double>(Total) / (1024.0 * 1024.0),
		MaxMusicCacheMb, static_cast<double>(EvictableBytes) / (1024.0 * 1024.0));
}

// =========================================================================
// Settings: the 3D-audio toggle
// =========================================================================

void UGNAudioDirector::SetSpatializationEnabled(bool bEnabled)
{
	// Safe to call every frame: the comparison is against the LIVE cvar, not a
	// private cache, so it also means an `au.AllowAudioSpatialization 0` typed
	// into the PIE console is adopted on the next call instead of being fought.
	if (IsSpatializationEnabled() == bEnabled)
	{
		return;
	}

	// Delegated, not reimplemented. UGNUIStatics already owns this cvar for the
	// settings menu (GNUIStatics.cpp: UGNUIStatics::SetSpatializationEnabled,
	// with the same Audio.cpp:74-80 citation and the same ECVF_SetByGameSetting
	// reasoning), and two writers for one global variable is how a settings
	// toggle and a subsystem start disagreeing about what the player chose. One
	// writer, one behaviour — including its fail-OPEN semantics: a missing cvar
	// must never silently flatten a player's spatial audio.
	UGNUIStatics::SetSpatializationEnabled(bEnabled);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] au.AllowAudioSpatialization -> %d (%s)"),
		bEnabled ? 1 : 0,
		UGNUIStatics::IsSpatializationEnabled() ? TEXT("applied") : TEXT("cvar missing, left on"));
}

bool UGNAudioDirector::IsSpatializationEnabled() const
{
	// Read through to the cvar rather than returning a cached flag: the toggle is
	// also a plain console variable, so `au.AllowAudioSpatialization 0` typed
	// into the console must be visible here or the settings menu would show
	// stale state.
	return UGNUIStatics::IsSpatializationEnabled();
}

// =========================================================================
// Listener
// =========================================================================

void UGNAudioDirector::SetListenerToActor(AActor* NewListener)
{
	ListenerActor = NewListener;
	// Applied on the same frame, not the next tick: a cutscene that swaps the
	// listener should not spend a frame with the old one.
	UpdateListener();
}

void UGNAudioDirector::UpdateListener()
{
	APlayerController* PC = ResolveLocalPlayerController();
	if (!PC)
	{
		// Dedicated server, or a game instance with no local player yet. There
		// is no listener to move and no reason to touch one.
		return;
	}

	// An explicit override wins; otherwise follow the local pawn, which is the
	// brief's "keeps the audio listener on the player pawn" case.
	//
	// ⛔ THE EXPLICIT OVERRIDE USED TO MOVE NOTHING. This function resolved
	// Target, validated it, stored it — and then called GetPlayerViewPoint
	// unconditionally, so SetListenerToActor(CutsceneCamera) changed the dump
	// field and not the listener. The actor's own view point is now what an
	// explicit target contributes; the PC camera stays the fallback for the
	// no-override case, where it is more accurate than a pawn's eye height.
	AActor* Target = ListenerActor.Get();
	const bool bExplicit = IsValid(Target);
	if (!bExplicit)
	{
		APawn* Pawn = PC->GetPawn();
		Target = IsValid(Pawn) ? Cast<AActor>(Pawn) : nullptr;
	}

	if (!IsValid(Target))
	{
		// Pawn gone — death, possession change, or a level that has not spawned
		// one. Drop the override so the engine falls back to its own
		// GetPlayerViewPoint() instead of leaving the listener parked at the
		// last pawn's corpse.
		if (ListenerTarget.IsValid())
		{
			PC->ClearAudioListenerOverride();
			ListenerTarget.Reset();
		}
		return;
	}

	// The two arguments after the component are RELATIVE to it:
	// APlayerController::GetAudioListenerPosition computes
	//   ViewLocation = AudioListenerComponent->GetComponentLocation()
	//                 + ViewRotation.RotateVector(AudioListenerLocationOverride)
	// so passing a world position alongside a component would double-count it.
	// nullptr for the component takes the other branch of that if/else, which
	// uses the values absolutely — which is what both calls below return.
	FVector ViewLocation = FVector::ZeroVector;
	FRotator ViewRotation = FRotator::ZeroRotator;
	if (bExplicit)
	{
		Target->GetActorEyesViewPoint(ViewLocation, ViewRotation);
	}
	else
	{
		PC->GetPlayerViewPoint(ViewLocation, ViewRotation);
	}
	PC->SetAudioListenerOverride(nullptr, ViewLocation, ViewRotation);

	ListenerTarget = Target;
}

// =========================================================================
// World / player resolution
// =========================================================================

UWorld* UGNAudioDirector::ResolveWorld() const
{
	// A dedicated server has no audio device and no listener, so every entry
	// point funnels through this one guard rather than each remembering it.
	if (IsRunningDedicatedServer())
	{
		return nullptr;
	}
	const UGameInstance* GameInstance = GetGameInstance();
	return GameInstance ? GameInstance->GetWorld() : nullptr;
}

UWorld* UGNAudioDirector::SyncMixWorld()
{
	UWorld* const World = ResolveWorld();
	UWorld* const Previous = MixWorld.Get();
	if (World == Previous)
	{
		return World;
	}

	// ⛔ LEVEL TRAVEL, AND THE REASON THE SECOND NIGHT USED TO BE SILENT. This is
	// a UGameInstanceSubsystem: `OpenLevel` (GNMenuSystem.cpp:1226 Return to
	// Menu, :1155 Play with a destination) replaces the UWorld and the subsystem
	// lives on. Every UAudioComponent it created was outered to the world that
	// just died, but the per-channel ClipIds, the recorded gains, ThreatState
	// and — the one that actually silences the night — bMixStarted survived, and
	// the new GameMode's first SetThreatState(Wander) hit `bMixStarted &&
	// ThreatState == NewState` and returned at :689. The same-id branches in
	// SetChannelClip/SetMusicBed then saw a null Component and did nothing.
	//
	// Destroying the components here would be wrong twice: they are already
	// being torn down with their outer, and touching a half-destroyed world
	// during travel is how a subsystem crashes a level transition. The pointers
	// are DROPPED instead — the UPROPERTYs null themselves once GC catches up,
	// and every play path already treats a stale Component as dead. What is
	// rebuilt is the mix state, which is this class's own bookkeeping.
	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		Channel.Incoming = FGNDirectorVoice();
		Channel.Outgoing = FGNDirectorVoice();
	}
	for (FGNDirectorVoice& Voice : OneShots)
	{
		Voice = FGNDirectorVoice();
	}
	MusicChannel.Incoming = FGNDirectorVoice();
	MusicChannel.Outgoing = FGNDirectorVoice();
	CarouselVoice = FGNDirectorVoice();

	bMixStarted = false;
	ThreatState = EGNThreatAudioState::Wander;
	MixWorld = World;

	// A null world is the transitional half of a travel (or teardown), not a new
	// destination: log the release, not a "mix restarted" that never happened.
	if (World)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] mix world changed (level travel): voices forgotten, mix will restart in '%s'"),
			*World->GetMapName());
	}
	else
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] mix world left: voices forgotten, waiting for the next world"));
	}
	return World;
}

APlayerController* UGNAudioDirector::ResolveLocalPlayerController() const
{
	UWorld* World = ResolveWorld();
	if (!World)
	{
		return nullptr;
	}

	// IsLocalController(), not GetFirstPlayerController(): on a listen server
	// the first controller is the host's and IS local, on a client it is the
	// local player's, and on a dedicated server there is none. Without the test
	// a client would happily drive its audio off a remote player's pawn.
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* PC = It->Get();
		if (PC && PC->IsLocalController())
		{
			return PC;
		}
	}
	return nullptr;
}

// =========================================================================
// Diagnostics
// =========================================================================

void UGNAudioDirector::DumpMixerState()
{
	const TCHAR* ChannelNames[] = { TEXT("rain"), TEXT("wind"), TEXT("room") };

	FString Beds;
	FString RetiringBeds;
	int32 RetiringCount = 0;
	for (uint8 Index = 0; Index < static_cast<uint8>(EGNAmbienceChannel::Count) && BedChannels.IsValidIndex(Index); ++Index)
	{
		const FGNAmbienceChannel& Channel = BedChannels[Index];

		if (Channel.Incoming.ClipId.IsNone())
		{
			Beds += FString::Printf(TEXT("[%s:silent]"), ChannelNames[Index]);
		}
		else if (Channel.Incoming.Component)
		{
			// The state's own trim, in the mix table's units, so a dumped gain
			// can be compared with the BuildStateMix numbers directly. Read from
			// what the voice was started at, NOT derived from the component:
			// FActiveSound::GetVolume (ActiveSound.cpp:1788-1790) multiplies
			// VolumeMultiplier by the fader, the bed's gain is on the fader, and
			// the fader is audio-thread only — so 20*log10(VolumeMultiplier) was
			// 20*log10(1.0), i.e. 0.0 dB for every bed in every state, and the
			// documented arc could not be observed in the log at all. See
			// FGNDirectorVoice::TargetGainDb for the full reason.
			Beds += FString::Printf(TEXT("[%s:%s@%.1fdB]"), ChannelNames[Index],
				*Channel.Incoming.ClipId.ToString(),
				Channel.Incoming.TargetGainDb);
		}
		else
		{
			// A clip is named but has no component behind it, so nothing is
			// playing and no level can honestly be claimed for it — which clip
			// failed to load is already logged where it happened, by name.
			Beds += FString::Printf(TEXT("[%s:%s@?]"), ChannelNames[Index], *Channel.Incoming.ClipId.ToString());
		}

		// The bed this one is replacing, reported at the level it is being faded
		// OUT at. A crossfade has two live voices at once and the outgoing one
		// is a real voice at a real level, so listing only the incoming bed
		// records half the mix and hides which clip is on its way out and how
		// loud it still is. Counted on the same condition it is printed on, so
		// retiring=N and the N tokens cannot disagree.
		if (!Channel.Outgoing.ClipId.IsNone() && Channel.Outgoing.Component)
		{
			RetiringBeds += FString::Printf(TEXT("[%s_out:%s@%.1fdB]"), ChannelNames[Index],
				*Channel.Outgoing.ClipId.ToString(),
				Channel.Outgoing.TargetGainDb);
			++RetiringCount;
		}
	}

	int32 PoolBusy = 0;
	for (const FGNDirectorVoice& Voice : OneShots)
	{
		if (Voice.Component && Voice.Component->IsPlaying())
		{
			++PoolBusy;
		}
	}

	int64 CachedBytes = 0;
	for (const TPair<FName, TSharedPtr<const FGNDirectorClip>>& Pair : ClipCache)
	{
		CachedBytes += Pair.Value ? GNDirectorPrivate::ClipMemoryBytes(*Pair.Value) : 0;
	}

	const double StepGateRemaining = FMath::Max(0.0,
		MinFootstepIntervalSeconds - (FPlatformTime::Seconds() - LastFootstepTimeSeconds));

	// The music bus, in the same token shape as a bed so a reader who already
	// parses `[<channel>:<clip>@<n>dB]` needs no second grammar. Reported on the
	// SAME line as the beds rather than on its own, because the interesting
	// question is always relational: a chase cue only makes sense next to the
	// rain it is chasing you through.
	const FString MusicToken = MusicChannel.Incoming.ClipId.IsNone()
		? FString(TEXT("[music:silent]"))
		: FString::Printf(TEXT("[music:%s@%.1fdB]"),
			*MusicChannel.Incoming.ClipId.ToString(), MusicChannel.Incoming.TargetGainDb);

	// The music bus's outgoing half, in the retiring list beside the beds' — the
	// dump exists to report both sides of a fade and it printed only the music
	// incoming, so a crossfade was invisible in `retiring=`. Counted on the same
	// condition it is printed on, like the bed entries above.
	if (!MusicChannel.Outgoing.ClipId.IsNone() && MusicChannel.Outgoing.Component)
	{
		RetiringBeds += FString::Printf(TEXT("[music_out:%s@%.1fdB]"),
			*MusicChannel.Outgoing.ClipId.ToString(), MusicChannel.Outgoing.TargetGainDb);
		++RetiringCount;
	}

	// ONE line, so `grep "\[GNLog\] MIXER"` in Saved/Logs reconstructs the whole
	// mix at every state change instead of needing a debugger attached. The two
	// bed lists are kept separate rather than interleaved per channel so that
	// `[<channel>:<clip>@<n>dB]` stays a self-contained token: a gain is
	// terminated by its own "dB]" and never by the next bed's name.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] MIXER state=%s xfade=%d beds=%s retiring=%d retiring_beds=%s %s pool=%d/%d cached=%d/%.2fMB spatial=%d ear=%d listener=%s step_gate=%.2fs player_steps=%d last_step_surface=%s"),
		*UEnum::GetValueAsString(ThreatState),
		IsCrossfading() ? 1 : 0,
		*Beds,
		RetiringCount,
		*RetiringBeds,
		*MusicToken,
		PoolBusy,
		OneShots.Num(),
		ClipCache.Num(),
		static_cast<double>(CachedBytes) / (1024.0 * 1024.0),
		IsSpatializationEnabled() ? 1 : 0,
		bEarMode ? 1 : 0,
		*GetNameSafe(ListenerTarget.Get()),
		StepGateRemaining,
		PlayerFootstepCount,
		*UEnum::GetValueAsString(GetLastFootstepSurface()));
}

// =========================================================================
// Console triggers
// -------------------------------------------------------------------------
// Same reasoning as GNVoiceSubsystem.cpp:435-446: UWorld::Exec, WorldSubsystem
// and SubsystemCollection contain no Exec routing to subsystems, so a
// UFUNCTION(Exec) here would be unreachable from the console. Registered
// commands go through IConsoleManager and always work.
//
//   gn.audio.state <0-4>                 force a threat-audio state
//   gn.audio.step  <0-2>                 fire one footstep
//   gn.audio.step2 <0-2> <flags>          fire a contextual footstep
//                                        (flags bit0=crouch bit1=sprint bit2=puddle)
//   gn.audio.splash [strength]           one puddle splash
//   gn.audio.ear   <0|1>                  the GDD.md:45 listen-mode toggle
//   gn.audio.music <clipid|stop> [gain]   crossfade a music bed
//   gn.audio.musicshot <clipid> [gain]    play a music sting / cutscene cue once
//   gn.audio.endo  <clipid> [distance]   fire an Endo layer in front of the view
//   gn.audio.spatial <0|1>               the 3D-audio toggle
//   gn.audio.dump                        print the mixer state
// =========================================================================

static UWorld* GNAudioWorldForConsole()
{
	// NOT the first world context. GEngine->GetWorldContexts() is the engine's own
	// registry (Engine.h:3608) and CreateNewWorldContext APPENDS to it, so index 0
	// is the FIRST context this process ever created — in the editor that is the
	// editor world, which has no game instance, and GetSubsystem on it returns
	// null. This is the director, a UGameInstanceSubsystem (GNAudioDirector.h:
	// 433), so "has a game instance" is the predicate. Same loop as
	// GNAudioPlayMap.cpp ResolveWorld, which fixed the beat path this file's
	// sibling used; GNSpatialDownmix.cpp:719 is the same idiom. FWorldContext::
	// World() is Engine.h:478, UWorld::GetGameInstance() is World.h:4386.
	//
	// First match wins. Correct for this project, which is single-player; under
	// multi-client PIE there is more than one valid answer and this stays
	// arbitrary rather than wrong.
	if (!GEngine)
	{
		return nullptr;
	}
	for (const FWorldContext& Context : GEngine->GetWorldContexts())
	{
		UWorld* const World = Context.World();
		if (World != nullptr && World->GetGameInstance() != nullptr)
		{
			return World;
		}
	}
	return nullptr;
}

static UGNAudioDirector* GNAudioDirectorForConsole()
{
	UWorld* World = GNAudioWorldForConsole();
	UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;
}

static FAutoConsoleCommand GNAudioStateCmd(
	TEXT("gn.audio.state"),
	TEXT("Force a threat audio state: 0=Wander 1=Stalk 2=Charge 3=Attack 4=Retreat."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] usage: gn.audio.state <0-4>"));
			return;
		}
		const int32 Ordinal = FCString::Atoi(*Args[0]);
		if (Ordinal < 0 || Ordinal > static_cast<int32>(EGNThreatAudioState::Retreat))
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] state out of range: %d"), Ordinal);
			return;
		}
		Director->SetThreatState(static_cast<EGNThreatAudioState>(Ordinal));
	}));

static FAutoConsoleCommand GNAudioStepCmd(
	TEXT("gn.audio.step"),
	TEXT("Fire one footstep: 0=WetConcrete 1=Gravel 2=MetalGrate. Subject to the rate limit."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] usage: gn.audio.step <0-2>"));
			return;
		}
		const int32 Ordinal = FCString::Atoi(*Args[0]);
		if (Ordinal < 0 || Ordinal > static_cast<int32>(EGNSurface::MetalGrate))
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] surface out of range: %d"), Ordinal);
			return;
		}
		Director->PlayFootstep(static_cast<EGNSurface>(Ordinal));
	}));

static FAutoConsoleCommand GNAudioEndoCmd(
	TEXT("gn.audio.endo"),
	TEXT("Play an Endo layer (e.g. Endo_Jaw_Open) at <distance> cm in front of the view. Default 2000."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] usage: gn.audio.endo <clipid> [distance_cm]"));
			return;
		}

		// Placed 20 m ahead by default: close enough that the falloff and the
		// direction are unambiguous in a PIE listen, far enough that a 2D bug
		// (the failure this command exists to catch) is audible.
		float Distance = 2000.0f;
		if (Args.Num() > 1)
		{
			Distance = FCString::Atof(*Args[1]);
		}

		FVector Origin = FVector::ZeroVector;
		FRotator Facing = FRotator::ZeroRotator;
		if (const UWorld* World = GNAudioWorldForConsole())
		{
			if (APlayerController* Local = World->GetFirstPlayerController())
			{
				Local->GetPlayerViewPoint(Origin, Facing);
			}
		}
		Director->PlayEndoOneShot(FName(*Args[0]), Origin + Facing.Vector() * Distance, 0.0f, 1.0f);
	}));

static FAutoConsoleCommand GNAudioSpatialCmd(
	TEXT("gn.audio.spatial"),
	TEXT("Toggle au.AllowAudioSpatialization: 0 = all sources non-spatialised, 1 = normal."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] spatial = %d"), Director->IsSpatializationEnabled() ? 1 : 0);
			return;
		}
		Director->SetSpatializationEnabled(FCString::Atoi(*Args[0]) != 0);
	}));

static FAutoConsoleCommand GNAudioDumpCmd(
	TEXT("gn.audio.dump"),
	TEXT("Print the whole mixer state on one line (grep for [GNLog] MIXER)."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>&)
	{
		if (UGNAudioDirector* Director = GNAudioDirectorForConsole())
		{
			Director->DumpMixerState();
		}
		else
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
		}
	}));

// --- Listen / ear mode, and the contextual step ---------------------------
//
// These two exist because they are the two beats whose acceptance is "does it
// sound like the mechanic", and neither can be judged from a state table: a
// low-pass you cannot toggle and compare is a claim, and a puddle you cannot
// fire on demand is a claim. Both are single console calls with no editor
// round-trip, which is what makes an ear-mode A/B possible in one PIE session.

static FAutoConsoleCommand GNAudioEarCmd(
	TEXT("gn.audio.ear"),
	TEXT("Listen mode (GDD.md:45). 0 = off, 1 = on. No argument prints the current mode."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] ear mode = %d"), Director->IsEarMode() ? 1 : 0);
			return;
		}
		Director->SetEarMode(FCString::Atoi(*Args[0]) != 0);
		// The dump is emitted with the mode change on purpose: one line then
		// carries both the new state and the mix it produced.
		Director->DumpMixerState();
	}));

static FAutoConsoleCommand GNAudioStepContextCmd(
	TEXT("gn.audio.step2"),
	TEXT("Fire a contextual footstep: gn.audio.step2 <0-2 surface> [flags]. ")
	TEXT("flags bit0=crouched bit1=sprinting bit2=in-puddle (GDD.md:46)."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] usage: gn.audio.step2 <0-2 surface> [flags]"));
			return;
		}
		const int32 Ordinal = FCString::Atoi(*Args[0]);
		if (Ordinal < 0 || Ordinal > static_cast<int32>(EGNSurface::MetalGrate))
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] surface out of range: %d"), Ordinal);
			return;
		}

		FGNStepContext Context;
		Context.Surface = static_cast<EGNSurface>(Ordinal);
		int32 Flags = 0;
		if (Args.Num() > 1)
		{
			Flags = FCString::Atoi(*Args[1]);
		}
		Context.bCrouched = (Flags & 1) != 0;
		Context.bSprinting = (Flags & 2) != 0;
		Context.bInPuddle = (Flags & 4) != 0;

		Director->PlaySurfaceStep(Context);
	}));

static FAutoConsoleCommand GNAudioSplashCmd(
	TEXT("gn.audio.splash"),
	TEXT("One puddle splash (GDD.md:46), no footstep required. gn.audio.splash [strength 0-1]"),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		float Strength = 1.0f;
		if (Args.Num() > 0)
		{
			Strength = FCString::Atof(*Args[0]);
		}
		Director->PlayPuddleSplash(Strength);
	}));

// --- Music ---------------------------------------------------------------

static FAutoConsoleCommand GNAudioMusicCmd(
	TEXT("gn.audio.music"),
	TEXT("Crossfade a music bed: gn.audio.music <clipid|stop> [gain_db]. ")
	TEXT("e.g. MUS_Ambient_Park, MUS_Chase_1, stop."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] music = '%s' playing=%d"),
				*Director->GetPlayingMusicId().ToString(), Director->IsMusicPlaying() ? 1 : 0);
			return;
		}
		if (Args[0].Equals(TEXT("stop"), ESearchCase::IgnoreCase))
		{
			Director->StopMusicBed();
			return;
		}
		float Gain = 0.0f;
		if (Args.Num() > 1)
		{
			Gain = FCString::Atof(*Args[1]);
		}
		Director->SetMusicBed(FName(*Args[0]), Gain);
	}));

static FAutoConsoleCommand GNAudioMusicShotCmd(
	TEXT("gn.audio.musicshot"),
	TEXT("Play a music sting / cutscene cue once: gn.audio.musicshot <clipid> [gain_db] [pitch]"),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNAudioDirector* Director = GNAudioDirectorForConsole();
		if (!Director)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] no game instance / subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] usage: gn.audio.musicshot <clipid> [gain_db] [pitch]"));
			return;
		}
		float Gain = 0.0f;
		float Pitch = 1.0f;
		if (Args.Num() > 1)
		{
			Gain = FCString::Atof(*Args[1]);
		}
		if (Args.Num() > 2)
		{
			Pitch = FCString::Atof(*Args[2]);
		}
		Director->PlayMusicOneShot(FName(*Args[0]), Gain, Pitch);
	}));
