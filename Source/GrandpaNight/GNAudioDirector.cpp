// Night with Grandpa — ambience / SFX director implementation.
//
// See GNAudioDirector.h for the format contract, the voice cap reasoning, and
// why the 44 TTS lines are structurally unreachable from this file.

#include "GNAudioDirector.h"

#include "Components/AudioComponent.h"
#include "Engine/Attenuation.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GNUIStatics.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundAttenuation.h"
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

	FORCEINLINE float DbToLinear(float Db)
	{
		return FMath::Pow(10.0f, Db / 20.0f);
	}

	// --- WAV parsing -------------------------------------------------------
	//
	// GNVoiceSubsystem.cpp:28-96 has the same parser in an anonymous namespace,
	// so it cannot be reused, and extracting it would mean editing a file this
	// task may not touch. This is a second copy by constraint, not by choice.
	// It differs in two ways worth having:
	//   * it reads little-endian through FMemory::Memcpy instead of
	//     reinterpret_cast on a uint8*, which is unaligned and formally UB;
	//   * it reports the channel count instead of discarding it, so a future
	//     stereo bed cannot be silently played as if it were mono.
	// The "RIFF <size> WAVE" ordering trap that broke every voice line once
	// (documented at GNVoiceSubsystem.cpp:41-55) is preserved and re-commented.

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

	bool ParsePcmWav(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm, int32& OutSampleRate, int32& OutChannels)
	{
		OutPcm.Reset();
		OutSampleRate = 48000;
		OutChannels = 1;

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

			if (ChunkId == ChunkIdFmt)
			{
				const uint8* Q = ChunkData;
				ReadU16Le(Q);                                  // wFormatTag: 1 = PCM, 65537 = extensible PCM
				OutChannels = static_cast<int32>(ReadU16Le(Q));
				OutSampleRate = static_cast<int32>(ReadU32Le(Q));
				ReadU32Le(Q);                                  // byte rate
				ReadU16Le(Q);                                  // block align
				if (ReadU16Le(Q) != 16)                        // engine gate, see the header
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
				bFoundFmt = true;
			}
			else if (ChunkId == ChunkIdData)
			{
				OutPcm.Append(ChunkData, static_cast<int32>(ChunkSize));
			}
		}

		return bFoundFmt && OutSampleRate > 0 && OutPcm.Num() > 0;
	}

	// --- Clip registry ----------------------------------------------------
	//
	// Every one of the 49 clips in Audio/Generated/, by id (the file name
	// without ".wav"). Listing them explicitly rather than globbing the
	// directory means a renamed or deleted file shows up as an unresolvable id
	// in the log instead of silently vanishing from the mix, and it is the
	// reason a voice id ("ignat_01", "grandpa_03") cannot resolve: there is no
	// entry for it and ClipFilePath can only ever build a path under
	// Audio/Generated/.
	//
	// bLooped marks the six circular beds from MANIFEST.md §1. They are built
	// on a circular timeline and every one of them passes the seam test, which
	// is what makes a sample-exact re-queue loop inaudible.

	struct FGNClipEntry
	{
		const TCHAR* Id;
		bool bLooped;
	};

	const FGNClipEntry GClipTable[] =
	{
		// --- 6 looping ambience beds (MANIFEST.md §1, all PASS) ---
		{ TEXT("Park_Ambience"),       true },
		{ TEXT("Rain_Bed_Medium"),     true },
		{ TEXT("Rain_Bed_Heavy"),      true },
		{ TEXT("Wind_Bed_Low"),        true },
		{ TEXT("Wind_Bed_Gusty"),      true },
		{ TEXT("Factory_RoomTone"),    true },

		// --- 18 footsteps: 3 surfaces x 6 variants (MANIFEST.md §2) ---
		{ TEXT("Footstep_WetConcrete_01"), false }, { TEXT("Footstep_WetConcrete_02"), false },
		{ TEXT("Footstep_WetConcrete_03"), false }, { TEXT("Footstep_WetConcrete_04"), false },
		{ TEXT("Footstep_WetConcrete_05"), false }, { TEXT("Footstep_WetConcrete_06"), false },
		{ TEXT("Footstep_Gravel_01"),      false }, { TEXT("Footstep_Gravel_02"),      false },
		{ TEXT("Footstep_Gravel_03"),      false }, { TEXT("Footstep_Gravel_04"),      false },
		{ TEXT("Footstep_Gravel_05"),      false }, { TEXT("Footstep_Gravel_06"),      false },
		{ TEXT("Footstep_MetalGrate_01"),  false }, { TEXT("Footstep_MetalGrate_02"),  false },
		{ TEXT("Footstep_MetalGrate_03"),  false }, { TEXT("Footstep_MetalGrate_04"),  false },
		{ TEXT("Footstep_MetalGrate_05"),  false }, { TEXT("Footstep_MetalGrate_06"),  false },

		// --- 11 props (MANIFEST.md §2) ---
		{ TEXT("Metal_Creak_01"), false }, { TEXT("Metal_Creak_02"), false }, { TEXT("Metal_Creak_03"), false },
		{ TEXT("Door_Swing"),      false }, { TEXT("Chain_Rattle"),   false }, { TEXT("Valve_Hiss"),     false },
		{ TEXT("Ratchet_Clank"),   false }, { TEXT("Paper_Rustle"),   false }, { TEXT("Glass_Break"),    false },
		{ TEXT("Bucket_Drop"),    false }, { TEXT("Ladder_Rung"),    false },

		// --- 4 stingers (MANIFEST.md §2) ---
		{ TEXT("Stinger_Approach"),   false },
		{ TEXT("Stinger_Whisper"),    false },
		{ TEXT("Stinger_Jumpscare"), false },
		{ TEXT("Stinger_Death"),     false },

		// --- 8 Endo layers (MANIFEST.md §2) ---
		{ TEXT("Endo_Step_Metal_01"), false }, { TEXT("Endo_Step_Metal_02"), false },
		{ TEXT("Endo_Step_Metal_03"), false }, { TEXT("Endo_Step_Metal_04"), false },
		{ TEXT("Endo_Servo_Whine"),   false }, { TEXT("Endo_Jaw_Open"),       false },
		{ TEXT("Endo_Jaw_Clack"),     false }, { TEXT("Endo_Metal_Impact"),   false },

		// --- 2 thunder one-shots (MANIFEST.md §2) ---
		// Wired as reachable one-shots, deliberately NOT scheduled: a thunder
		// roll wants weather state the project does not have, and a timer here
		// would be a guess. PlayOneShot("Distant_Thunder_Close") fires it.
		{ TEXT("Distant_Thunder"),       false },
		{ TEXT("Distant_Thunder_Close"), false },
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
}

// =========================================================================
// Lifecycle
// =========================================================================

void UGNAudioDirector::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	KnownClips.Reserve(GNDirectorPrivate::GClipTableCount);
	for (int32 Index = 0; Index < GNDirectorPrivate::GClipTableCount; ++Index)
	{
		const GNDirectorPrivate::FGNClipEntry& Entry = GNDirectorPrivate::GClipTable[Index];
		KnownClips.Add(FName(Entry.Id), Entry.bLooped);
	}

	BedChannels.SetNum(static_cast<uint8>(EGNAmbienceChannel::Count));
	OneShots.SetNum(GNDirectorPrivate::GOneShotPoolSize);

	BuildFootstepTable();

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

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] director up: registry=%d clips, footstep variants=%d over %d surfaces, one-shot pool=%d, beds=%d, spatial=%d, path=%s"),
		KnownClips.Num(),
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
	bMixStarted = false;
	bInitialized = false;

	Super::Deinitialize();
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
	if (!bMixStarted && ResolveWorld() != nullptr)
	{
		SetThreatState(EGNThreatAudioState::Wander);
	}

	UpdateListener();
	PumpBedLoops();
	RetireFinishedBedFades();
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
	return false;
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
			Channel.Incoming.Component->SetVolumeMultiplier(1.0f);
			Channel.Incoming.Component->AdjustVolume(CrossfadeSeconds,
				GNDirectorPrivate::DbToLinear(GainDb), EAudioFaderCurve::SCurve);
			// And the record, so the dump reports the level now being played
			// rather than the level this bed arrived with.
			Channel.Incoming.TargetGainDb = GainDb;
		}
		return;
	}

	RetireChannel(Channel);

	if (!StartClipOnVoice(Channel.Incoming, ClipId, GainDb, 1.0f,
		/*bLooped*/ true, /*bDry2D*/ true, CrossfadeSeconds,
		/*WorldLocation*/ FVector::ZeroVector, /*FalloffCm*/ 0.0f))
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
	const int32 RefillBelowBytes = GNDirectorPrivate::BytesPerSecond(Clip.SampleRate, Clip.Channels);
	if (Voice.Wave->GetAvailableAudioByteCount() >= RefillBelowBytes)
	{
		return;
	}

	// QueueAudio copies (SoundWaveProcedural.h:84 takes a raw const uint8*), so
	// the cached PCM stays valid for the whole game instance. The clip is
	// circular by construction, so this re-queue IS the loop — the seam is the
	// same kind of sample-to-sample step as anywhere else in the file
	// (MANIFEST.md §1), and all six beds pass the seam test.
	Voice.Wave->QueueAudio(Clip.Pcm.GetData(), Clip.Pcm.Num());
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

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	// Spatial, not 2D: the player's own steps carry a direction relative to
	// the camera, which is what makes the floor feel like a floor.
	return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		StepLocation, FootstepFalloffCm);
}

// =========================================================================
// One-shots
// =========================================================================

bool UGNAudioDirector::PlayOneShot(FName ClipId, float VolumeDb, float Pitch)
{
	if (!ResolveWorld())
	{
		return false;
	}

	FGNDirectorVoice* Voice = AcquireOneShotVoice();
	if (!Voice)
	{
		return false;
	}

	return StartClipOnVoice(*Voice, ClipId, VolumeDb, Pitch,
		/*bLooped*/ false, /*bDry2D*/ true, /*FadeSeconds*/ 0.0f,
		FVector::ZeroVector, /*FalloffCm*/ 0.0f);
}

bool UGNAudioDirector::PlayEndoOneShot(FName ClipId, const FVector& WorldLocation, float VolumeDb, float Pitch)
{
	UWorld* World = ResolveWorld();
	if (!World)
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
	return StartClipOnVoice(*Voice, ClipId, VolumeDb, JitteredPitch,
		/*bLooped*/ false, /*bDry2D*/ false, /*FadeSeconds*/ 0.0f,
		WorldLocation, EndoFalloffCm);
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
		// per step. Teardown is DestroyVoice's job, and Deinitialize is the only
		// caller.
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
	bool bLooped, bool bDry2D, float FadeSeconds, const FVector& WorldLocation, float FalloffCm)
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

	if (!Voice.Wave)
	{
		// Outer is this subsystem, not GetTransientPackage() as
		// GNVoiceSubsystem.cpp:310 does: a wave parented to the transient
		// package outlives the subsystem that made it, and a phase change would
		// leak one wave per clip. Parented here, they die together.
		Voice.Wave = NewObject<USoundWaveProcedural>(this);
		Voice.Wave->bCanProcessAsync = true;
		Voice.Wave->SoundGroup = SOUNDGROUP_Effects;
	}
	else
	{
		// A recycled slot still holds whatever the PREVIOUS clip left queued —
		// Stop() halts the instance but does not drain the wave's FIFO, so
		// queueing on top would play the tail of the old clip first. This is the
		// one case ResetAudio exists for (SoundWaveProcedural.h:86-88: "Remove
		// all queued data from the FIFO. This is only necessary if you want to
		// start over"). A one-shot that stopped 30 ms into a 3.4 s stinger
		// would otherwise leak 3.37 s of it into the next prop.
		Voice.Wave->ResetAudio();
	}

	Voice.Wave->SetSampleRate(static_cast<uint32>(Clip->SampleRate));
	Voice.Wave->NumChannels = Clip->Channels;
	// Real duration, no infinite looping: the beds are looped by re-queue, not
	// by lying about the length.
	Voice.Wave->Duration = Clip->Duration;
	Voice.Wave->QueueAudio(Clip->Pcm.GetData(), Clip->Pcm.Num());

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
	// bIsUISound is the engine's own "no spatialisation, no world reverb, no
	// occlusion" flag — the same two flags UGNVoiceSubsystem.cpp:327-328 sets
	// for the 2D voice line. Needed explicitly because
	// DefaultEngine.ini:471 bSpatializeAllSources=True would otherwise
	// spatialize the beds and props like everything else.
	Component.bIsUISound = bDry2D;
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
	// The one place a voice's level is recorded. Reached only on success, so a
	// clip that failed to load leaves a voice that claims nothing.
	Voice.TargetGainDb = VolumeDb;
	Voice.bLooped = bLooped;
	Voice.StartTimeSeconds = FPlatformTime::Seconds();
	return true;
}

void UGNAudioDirector::ApplySpatialAttenuation(UAudioComponent& Component, float FalloffCm)
{
	// Set at runtime on the component rather than through a USoundAttenuation
	// asset, because the plan's Att_Grandpa / Att_Player do not exist:
	// Content/ has no audio assets at all
	// (audio_integration_gap_2026-09-27.md §1.3) and adding one would mean
	// creating content this task may not touch.
	// AdjustAttenuation sets bOverrideAttenuation and AttenuationOverrides
	// itself (AudioComponent.cpp: UAudioComponent::AdjustAttenuation) and pushes
	// the change to already-playing instances, so no extra plumbing is needed.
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

	Component.AdjustAttenuation(Settings);
}

// =========================================================================
// Clip resolution — the only door to audio data
// =========================================================================

FString UGNAudioDirector::ClipFilePath(FName ClipId) const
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
	const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
	return BaseDir / TEXT("Audio/Generated") / (ClipId.ToString() + TEXT(".wav"));
}

const FGNDirectorClip* UGNAudioDirector::ResolveClip(FName ClipId)
{
	// THE VOICE GUARD. KnownClips is built exclusively from the 49 ids in
	// Audio/Generated/, and ClipFilePath can only ever build a path under
	// Audio/Generated/. A voice id — "ignat_01", "grandpa_03_ru" — has no
	// registry entry, so it cannot be queued, spatialised, or mixed into the
	// ambience bus. That is a structural guarantee rather than a comment: the
	// only caller of QueueAudio in this file is StartClipOnVoice, and
	// StartClipOnVoice only ever gets here.
	const bool* bLooped = KnownClips.Find(ClipId);
	if (!bLooped)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] unknown clip '%s' — not in Audio/Generated (voice ids are owned by UGNVoiceSubsystem and are deliberately not routable here)"),
			*ClipId.ToString());
		return nullptr;
	}

	if (const TSharedPtr<const FGNDirectorClip>* Cached = ClipCache.Find(ClipId))
	{
		return Cached->Get();
	}

	// Lazy first read. The whole library is 9.5 MB on disk (MANIFEST.md §4) and
	// the six beds alone are 6.15 MB, so this cache is bounded by the size of
	// the source folder and can never grow without limit.
	const FString WavPath = ClipFilePath(ClipId);
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *WavPath))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] cannot read %s"), *WavPath);
		return nullptr;
	}

	TSharedPtr<FGNDirectorClip> Clip = MakeShared<FGNDirectorClip>();
	if (!GNDirectorPrivate::ParsePcmWav(Bytes, Clip->Pcm, Clip->SampleRate, Clip->Channels))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] %s is not 1-8ch / 16-bit PCM"), *WavPath);
		return nullptr;
	}

	Clip->Duration = static_cast<float>(Clip->Pcm.Num())
		/ static_cast<float>(GNDirectorPrivate::BytesPerSecond(Clip->SampleRate, Clip->Channels));
	Clip->bLooped = *bLooped;

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] loaded %s: %d ch, %d Hz, %.2f s, %d KB%s"),
		*WavPath, Clip->Channels, Clip->SampleRate, Clip->Duration, Clip->Pcm.Num() / 1024,
		Clip->bLooped ? TEXT(" (looped)") : TEXT(""));

	ClipCache.Add(ClipId, Clip);
	return Clip.Get();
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
	AActor* Target = ListenerActor.Get();
	if (!IsValid(Target))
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
	// uses the values absolutely — which is what GetPlayerViewPoint returns.
	FVector ViewLocation = FVector::ZeroVector;
	FRotator ViewRotation = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(ViewLocation, ViewRotation);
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
		CachedBytes += Pair.Value ? Pair.Value->Pcm.Num() : 0;
	}

	const double StepGateRemaining = FMath::Max(0.0,
		MinFootstepIntervalSeconds - (FPlatformTime::Seconds() - LastFootstepTimeSeconds));

	// ONE line, so `grep "\[GNLog\] MIXER"` in Saved/Logs reconstructs the whole
	// mix at every state change instead of needing a debugger attached. The two
	// bed lists are kept separate rather than interleaved per channel so that
	// `[<channel>:<clip>@<n>dB]` stays a self-contained token: a gain is
	// terminated by its own "dB]" and never by the next bed's name.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] MIXER state=%s xfade=%d beds=%s retiring=%d retiring_beds=%s pool=%d/%d cached=%d/%.2fMB spatial=%d listener=%s step_gate=%.2fs"),
		*UEnum::GetValueAsString(ThreatState),
		IsCrossfading() ? 1 : 0,
		*Beds,
		RetiringCount,
		*RetiringBeds,
		PoolBusy,
		OneShots.Num(),
		ClipCache.Num(),
		static_cast<double>(CachedBytes) / (1024.0 * 1024.0),
		IsSpatializationEnabled() ? 1 : 0,
		*GetNameSafe(ListenerTarget.Get()),
		StepGateRemaining);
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
//   gn.audio.endo  <clipid> [distance]   fire an Endo layer in front of the view
//   gn.audio.spatial <0|1>               the 3D-audio toggle
//   gn.audio.dump                        print the mixer state
// =========================================================================

static UWorld* GNAudioWorldForConsole()
{
	if (!GEngine)
	{
		return nullptr;
	}
	return GEngine->GetWorldContexts().Num() ? GEngine->GetWorldContexts()[0].World() : nullptr;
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
