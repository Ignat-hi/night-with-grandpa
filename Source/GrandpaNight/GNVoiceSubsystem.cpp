// Night with Grandpa — voice subsystem implementation.
// Streams WAVs from disk via USoundWaveProcedural, drives subtitles.

#include "GNVoiceSubsystem.h"

#include "Blueprint/UserWidget.h"
#include "GNAudioDirector.h" // LogGNLog — the project's single [GNLog] category
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Components/AudioComponent.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ConfigCacheIni.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
// PlayPhoneCallBeat's beat -> line mapping. Declared beside EGNVoiceLineId in
// the header; the TABLE lives in Narrative/ so the four narrative rows have one
// owner and the voice lane has one wiring function.
#include "Narrative/GNPhoneCallMap.h"
#include "UObject/Class.h" // UEnum::GetValueAsString / StaticEnum
// Non-unity completeness: GetTransientPackage at :611 (UPackage), GEngine and
// FWorldContext at :836-843 (Engine/Engine.h). Unity supplied both.
#include "UObject/Package.h"
#include "Engine/Engine.h"

// =========================================================================
// Helpers
// =========================================================================
namespace
{
	/** "ru" / "en" — the two-letter tag used in file names and in [GNLog] lines. */
	const TCHAR* LangTag(EGNAudioLanguage Lang)
	{
		return Lang == EGNAudioLanguage::English ? TEXT("en") : TEXT("ru");
	}

	/**
	 * "ignat_01_ru.wav" -> "ignat_01".
	 *
	 * Anchored on the end of the name, unlike the `Replace(TEXT("_ru.wav"), "")`
	 * this replaces: Replace rewrites EVERY occurrence, so a key that happened
	 * to contain "_ru.wav" mid-string would have been silently truncated.
	 */
	FString KeyFromWavName(const FString& WavName)
	{
		FString Base = WavName;
		int32 Dot = INDEX_NONE;
		if (Base.FindLastChar(TEXT('.'), Dot) && Dot > 0)
		{
			Base.LeftInline(Dot);
		}
		static const TCHAR* const LangSuffixes[] = { TEXT("_ru"), TEXT("_en") };
		for (const TCHAR* Suffix : LangSuffixes)
		{
			const int32 Len = FCString::Strlen(Suffix);
			if (Base.Len() > Len && Base.EndsWith(Suffix))
			{
				Base.LeftInline(Base.Len() - Len);
				break;
			}
		}
		return Base;
	}

	/** Minimal WAV parsing — the shipped voice pack's output is always
	 *  48 kHz / 16-bit / mono PCM (re-measured 2026-12-06 against the live
	 *  VoxCPM2 pack: all 44 files declare fmt tag=1, ch=1, rate=48000, bits=16).
	 *
	 *  OutError distinguishes the failure modes. The caller previously logged
	 *  "WAV missing" for everything, which AUDIO_SOURCES.md calls out as
	 *  "the misleading WAV missing" — a wrong-format file was indistinguishable
	 *  from an absent one, so a re-render at 44.1 kHz or in stereo looked like
	 *  a missing asset on disk.
	 *
	 *  Channel count is now VALIDATED rather than discarded. THIS FILE sets
	 *  USoundWaveProcedural::NumChannels = 1 on the wave it builds, so a stereo
	 *  file used to be accepted and played as if it were mono: interleaved frames
	 *  read at half speed, an octave down. (The engine's own default is 0, set in
	 *  SoundWave.cpp:1888; the mono contract is this subsystem's, not the base
	 *  class's.) */
	bool ParseWav(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm, int32& OutRate, FString* OutError)
	{
		OutPcm.Reset();
		OutRate = 48000;

		const auto Fail = [&OutError](const FString& Reason)
		{
			if (OutError)
			{
				*OutError = Reason;
			}
			return false;
		};

		if (Bytes.Num() < 44)
		{
			return Fail(FString::Printf(TEXT("truncated: %d bytes, a 44-byte header is the minimum"), Bytes.Num()));
		}

		const uint8* P = Bytes.GetData();
		const uint8* const End = P + Bytes.Num();
		const auto ReadU32 = [&P]() { const uint32 V = *reinterpret_cast<const uint32*>(P); P += 4; return V; };

		// The canonical RIFF header is: "RIFF" <u32 size> "WAVE" <chunks...>.
		// Two bugs used to live here and both killed all 44 lines:
		//   1. written as `ReadU32() != RIFF || ReadU32() != WAVE`, the first
		//      comparison is false for a valid file, so || short-circuits, the
		//      second ReadU32() never runs, and P advances by 4 instead of 8;
		//   2. even reading unconditionally, "WAVE" does NOT follow "RIFF" — the
		//      4-byte RIFF chunk size sits between them, so the second read
		//      returned 360390 (the size) and the check could never pass.
		// The chunk walk then started on the size field, never matched "fmt ",
		// and ParseWav returned false for every file while the log blamed a
		// missing WAV.
		const uint32 RiffId = ReadU32();
		ReadU32(); // RIFF chunk size — not needed, but it occupies 4 bytes
		const uint32 WaveId = ReadU32();
		if (RiffId != 0x46464952 /*RIFF*/ || WaveId != 0x45564157 /*WAVE*/)
		{
			return Fail(TEXT("not a RIFF/WAVE container"));
		}

		int32 FmtFound = 0;
		int32 Channels = 0;
		while (P + 8 <= End)
		{
			const uint32 ChunkId = ReadU32();
			const uint32 ChunkSize = ReadU32();
			if (static_cast<int64>(ChunkSize) > static_cast<int64>(End - P))
			{
				// A lying size must not walk P past the buffer.
				break;
			}
			const uint8* const ChunkData = P;
			P += ChunkSize;
			// RIFF chunks are WORD-ALIGNED: an odd-sized chunk is followed by one
			// pad byte that its size field does not count. Without this skip, a
			// legal file with an odd LIST/cue chunk desynchronises and every later
			// id is read from the wrong offset — the line is then refused as
			// "no fmt chunk", which names the wrong cause.
			if ((ChunkSize & 1u) != 0u && P < End)
			{
				++P;
			}

			if (ChunkId == 0x20746D66 /*"fmt "*/)
			{
				// The 16 bytes below are read unconditionally, so the chunk must
				// declare at least that many. Q is not covered by the walk's bounds
				// check, and a short trailing fmt chunk would read past the buffer.
				if (ChunkSize < 16)
				{
					return Fail(FString::Printf(TEXT("fmt chunk is %u bytes, 16 is the minimum"), ChunkSize));
				}
				FmtFound = 1;
				const uint8* Q = ChunkData;
				const auto QReadU16 = [&Q]() { const uint16 V = *reinterpret_cast<const uint16*>(Q); Q += 2; return V; };
				const auto QReadU32 = [&Q]() { const uint32 V = *reinterpret_cast<const uint32*>(Q); Q += 4; return V; };

				QReadU16(); // audio format (1=PCM, 65537=WAVE_FORMAT_EXTENSIBLE with PCM sub)
				Channels = (int32)QReadU16();
				OutRate = (int32)QReadU32(); // sample rate
				QReadU32(); // byte rate
				const uint16 BlockAlign = QReadU16();
				const uint16 Bits = QReadU16();

				if (Channels != 1)
				{
					return Fail(FString::Printf(TEXT("channels=%d, the streaming path is mono-only (this subsystem sets USoundWaveProcedural::NumChannels = 1)"), Channels));
				}
				if (Bits != 16)
				{
					return Fail(FString::Printf(TEXT("bits=%u, only 16-bit PCM is supported"), Bits));
				}
				if (OutRate <= 0)
				{
					return Fail(TEXT("sample rate is zero"));
				}
				// BlockAlign is the STRIDE the decoder walks, and this decoder walks
				// one 2-byte sample per mono frame. A file with padding in the frame
				// (BlockAlign > 2 for 16-bit mono) would decode every sample after
				// the first from the wrong offset, silently. The shipped pack is
				// packed, so refuse rather than guess.
				const uint16 FrameBytes = static_cast<uint16>(Channels * (Bits / 8));
				if (BlockAlign != FrameBytes)
				{
					return Fail(FString::Printf(
						TEXT("block align=%u but %u-byte frames are required (padded frames are not decoded)"),
						BlockAlign, FrameBytes));
				}
			}
			else if (ChunkId == 0x61746164 /*"data"*/)
			{
				OutPcm.Append(ChunkData, ChunkSize);
			}
		}

		if (!FmtFound)
		{
			return Fail(TEXT("no \"fmt \" chunk"));
		}
		if (OutPcm.Num() == 0)
		{
			return Fail(TEXT("no \"data\" chunk, or it is empty"));
		}
		// Whole frames only. A truncated final frame would otherwise be queued
		// as a partial sample and click at the end of the line.
		const int32 FrameBytes = Channels * (16 / 8);
		OutPcm.SetNum(OutPcm.Num() - (OutPcm.Num() % FrameBytes), EAllowShrinking::No);
		return true;
	}


	FString VoiceIdToKey(EGNVoiceLineId Id)
	{
		switch (Id)
		{
		case EGNVoiceLineId::Ignat01: return TEXT("ignat_01");
		case EGNVoiceLineId::Ignat02: return TEXT("ignat_02");
		case EGNVoiceLineId::Ignat03: return TEXT("ignat_03");
		case EGNVoiceLineId::Ignat04: return TEXT("ignat_04");
		case EGNVoiceLineId::Ignat05: return TEXT("ignat_05");
		case EGNVoiceLineId::Ignat06: return TEXT("ignat_06");
		case EGNVoiceLineId::Ignat07: return TEXT("ignat_07");
		case EGNVoiceLineId::Ignat08: return TEXT("ignat_08");
		case EGNVoiceLineId::Ignat09: return TEXT("ignat_09");
		case EGNVoiceLineId::Ignat10: return TEXT("ignat_10");
		case EGNVoiceLineId::Grandpa01: return TEXT("grandpa_01");
		case EGNVoiceLineId::Grandpa02: return TEXT("grandpa_02");
		case EGNVoiceLineId::Grandpa03: return TEXT("grandpa_03");
		case EGNVoiceLineId::Grandpa04: return TEXT("grandpa_04");
		case EGNVoiceLineId::Grandpa05: return TEXT("grandpa_05");
		case EGNVoiceLineId::Grandpa06: return TEXT("grandpa_06");
		case EGNVoiceLineId::Grandpa07: return TEXT("grandpa_07");
		case EGNVoiceLineId::Grandpa08: return TEXT("grandpa_08");
		case EGNVoiceLineId::Grandma01: return TEXT("grandma_01");
		case EGNVoiceLineId::Grandma02: return TEXT("grandma_02");
		case EGNVoiceLineId::Grandma03: return TEXT("grandma_03");
		case EGNVoiceLineId::Grandma04: return TEXT("grandma_04");
		default: return TEXT("");
		}
	}
}

int32 GNNumVoiceLineIds()
{
	// Walk the reflected enum rather than trusting a literal. The console
	// trigger used to hardcode "1..22", so adding a 23rd line to
	// EGNVoiceLineId would have left it unreachable from the console with no
	// error anywhere. VoiceIdToKey is the authority on what counts as a real
	// line: it returns "" for None and for any out-of-range value.
	const UEnum* Enum = StaticEnum<EGNVoiceLineId>();
	if (!Enum)
	{
		return 0;
	}
	int32 Count = 0;
	for (int32 Index = 0; Index < Enum->NumEnums(); ++Index)
	{
		if (!VoiceIdToKey(static_cast<EGNVoiceLineId>(Enum->GetValueByIndex(Index))).IsEmpty())
		{
			++Count;
		}
	}
	return Count;
}

// =========================================================================
// UGNVoiceSubsystem
// =========================================================================

TStatId UGNVoiceSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGNVoiceSubsystem, STATGROUP_Tickables);
}

UGNVoiceSubsystem::UGNVoiceSubsystem()
{
}

void UGNVoiceSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	// Language preference persists next to GameUserSettings (ini-style file).
	const FString IniPath = FPaths::ProjectSavedDir() / TEXT("GNVoice.ini");
	FString LangStr;
	if (GConfig->GetString(TEXT("Audio"), TEXT("Language"), LangStr, IniPath))
	{
		Language = (LangStr == TEXT("en")) ? EGNAudioLanguage::English : EGNAudioLanguage::Russian;
	}
}

void UGNVoiceSubsystem::Deinitialize()
{
	Super::Deinitialize();
}

void UGNVoiceSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// Must precede TickVoice: TickVoice early-outs when nothing is playing, and
	// the widget has to exist even during silent frames.
	EnsureSubtitleWidget();
	TickVoice(DeltaTime);
}

void UGNVoiceSubsystem::SetLanguage(EGNAudioLanguage NewLang)
{
	if (Language == NewLang)
	{
		// Idempotent by contract, and not merely an optimisation: re-running the
		// restart below would restart the same line from the top for no reason,
		// which is audible as a stutter every time a settings screen re-applies
		// its selection.
		return;
	}
	Language = NewLang;

	// Persist.
	//
	// ⛔ DO NOT put this back to a bare SetString + Flush. Measured 2026-12-10:
	// Saved/GNVoice.ini was never created, so Initialize's read (:288-293)
	// always missed and a language choice could not survive a restart.
	//
	// Engine reason, from the installed 5.9 tree:
	//   - `FConfigCacheIni::SetString` starts with `Find(Filename)`
	//     (ConfigCacheIni.cpp:5060-5067). For a file that does not exist Find
	//     returns nullptr — it only Adds a branch when
	//     `DoesConfigFileExistWrapper()` is true (:4443-4465) — so the old call
	//     was a silent no-op on the first run, which is every run until some
	//     other code creates the file.
	//   - When the file DOES exist, Find marks the branch it adds
	//     `NoSave = true` (:4452), and `SaveBranch` refuses to write NoSave
	//     branches (:1343-1346). So even a later write could never reach disk.
	//
	// `SetFile` installs a branch this subsystem OWNS, and that branch carries
	// the constructor default `NoSave = false` (FConfigFile ctor,
	// ConfigCacheIni.h:580 / ConfigCacheIni.cpp:1381-1390). `SetString` then
	// marks it Dirty (:3027-3043) and `Flush` -> `SaveBranch` -> `WriteToString`
	// -> `SaveConfigFileWrapper` -> `FFileHelper::SaveStringToFile` (:552, :564)
	// actually creates the file. The READ side needs no change: `Find` loads an
	// existing file from disk (:4445-4463) and `GetString` reads the value.
	const FString IniPath = FPaths::ProjectSavedDir() / TEXT("GNVoice.ini");

	// SetFile replaces the whole cached branch, so seed it from disk first. The
	// file is this subsystem's alone today (one section, one key); reading it
	// keeps a future neighbour key from being silently dropped on a language
	// change, and is a no-op on the first run.
	FConfigFile Persisted;
	if (FPaths::FileExists(IniPath))
	{
		Persisted.Read(IniPath);
	}
	GConfig->SetFile(IniPath, &Persisted);
	GConfig->SetString(TEXT("Audio"), TEXT("Language"), NewLang == EGNAudioLanguage::English ? TEXT("en") : TEXT("ru"), IniPath);
	GConfig->Flush(false, IniPath);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice lang lang=%s live=%d key=%s"),
		LangTag(NewLang), (ActiveLineId != EGNVoiceLineId::None) ? 1 : 0,
		*VoiceIdToKey(ActiveLineId));

	// If a line is mid-playback, restart it in the new language from the top —
	// partial-language switching mid-sentence sounds worse than a clean restart.
	//
	// The id comes from the stored ActiveLineId, NOT from
	// `static_cast<EGNVoiceLineId>(ActiveIndex + 1)`. ActiveIndex is a position
	// in the manifest array and the enum is a gameplay contract; the two only
	// agree while the manifest happens to be written in enum order. Nothing
	// enforces that — subtitles.json is a loose data file — so the old
	// arithmetic would have restarted, and finished, a different line.
	if (ActiveLineId != EGNVoiceLineId::None)
	{
		const EGNVoiceLineId RestartId = ActiveLineId;
		StopActive();
		PlayVoiceLine(RestartId);
	}
}

bool UGNVoiceSubsystem::LoadVoiceManifest()
{
	if (bManifestLoaded)
	{
		return true;
	}

	// The manifest ships in <project>/Audio/Voice/subtitles.json (source tree
	// next to Content). An absolute path from the project dir is what makes this
	// work in the editor, where the process CWD is three directories below the
	// project root.
	//
	// PACKAGED BUILDS depend on the packaging setting, and it EXISTS: the measured
	// line is `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")` at
	// Config/DefaultGame.ini:116 (re-read 2026-12-09). The `../` is not a typo —
	// UAT resolves these paths relative to Content/, so a bare "Audio/Voice" stages
	// nothing and fails silently, which is why the earlier comment in this file
	// described a setting that looked right and did nothing.
	const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
	const FString ManifestPath = BaseDir / TEXT("Audio/Voice/subtitles.json");
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice manifest reading path=%s"), *ManifestPath);

	FString JsonRaw;
	if (!FFileHelper::LoadFileToString(JsonRaw, *ManifestPath))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest NOT FOUND at %s - no subtitles, and PlayVoiceLine will refuse every id"), *ManifestPath);
		return false;
	}

	Lines.Reset();
	KeyToIndex.Reset();

	// Parse as array directly.
	TArray<TSharedPtr<FJsonValue>> ArrayRoot;
	TSharedRef<TJsonReader<>> Reader2 = TJsonReaderFactory<>::Create(JsonRaw);
	if (!FJsonSerializer::Deserialize(Reader2, ArrayRoot) || ArrayRoot.Num() == 0)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest FAILED to parse: %s"), *ManifestPath);
		return false;
	}

	int32 Rejected = 0;
	int32 RowIndex = 0;
	for (const TSharedPtr<FJsonValue>& Item : ArrayRoot)
	{
		const TSharedPtr<FJsonObject> Obj = Item->AsObject();
		++RowIndex;
		if (!Obj.IsValid())
		{
			++Rejected;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest row %d rejected: not a JSON object"), RowIndex);
			continue;
		}

		// TryGet*, never GetStringField. GetField returns a FJsonValueNull for a
		// missing key (JsonObject.cpp:357), so GetStringField silently yields ""
		// and GetNumberField silently yields 0. A manifest with a typo'd
		// "dur_ru" therefore loaded as a line with an empty RU subtitle and a
		// zero-length window, and the line finished on the first tick. Every
		// field is now required, and a row that cannot supply all of them is
		// dropped and counted rather than half-loaded.
		FGNVoiceLine Line;
		FString FileRu, FileEn, Speaker, TextRu, TextEn;
		double DurRu = 0.0, DurEn = 0.0;
		const bool bOk =
			Obj->TryGetStringField(TEXT("file"), FileRu) &&
			Obj->TryGetStringField(TEXT("file_en"), FileEn) &&
			Obj->TryGetStringField(TEXT("speaker"), Speaker) &&
			Obj->TryGetStringField(TEXT("text_ru"), TextRu) &&
			Obj->TryGetStringField(TEXT("text_en"), TextEn) &&
			Obj->TryGetNumberField(TEXT("dur_ru"), DurRu) &&
			Obj->TryGetNumberField(TEXT("dur_en"), DurEn);

		// `file_en` is the manifest's own declaration of the EN half of the pair
		// and used to be ignored in favour of reconstructing it by string surgery
		// from `file`. The declared names are now the source of truth, which is
		// what makes the RU/EN pairing verifiable rather than assumed.
		if (!bOk || FileRu.IsEmpty() || FileEn.IsEmpty())
		{
			++Rejected;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest row %d rejected: missing or unreadable field"), RowIndex);
			continue;
		}

		// Both halves must reduce to the same key, or the pair is not a pair.
		const FString KeyRu = KeyFromWavName(FileRu);
		const FString KeyEn = KeyFromWavName(FileEn);
		if (KeyRu.IsEmpty() || KeyRu != KeyEn)
		{
			++Rejected;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest pair rejected: ru='%s' key='%s' vs en='%s' key='%s'"),
				*FileRu, *KeyRu, *FileEn, *KeyEn);
			continue;
		}
		// THE SAME FILE IN BOTH SLOTS IS NOT A PAIR. Key equality alone is
		// trivially satisfied when `file_en` is a copy of `file`, and the result
		// would load cleanly and then play the Russian audio under the English
		// subtitle — exactly the desync this check exists to prevent.
		if (FileRu.Equals(FileEn, ESearchCase::IgnoreCase))
		{
			++Rejected;
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] voice manifest pair rejected: ru and en name the same file '%s'"),
				*FileRu);
			continue;
		}
		if (DurRu <= 0.0 || DurEn <= 0.0)
		{
			++Rejected;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest '%s' rejected: non-positive duration ru=%.3f en=%.3f"), *KeyRu, DurRu, DurEn);
			continue;
		}
		if (KeyToIndex.Contains(FName(*KeyRu)))
		{
			// A duplicate would leave two rows in Lines with only the last one
			// reachable through KeyToIndex — an unreachable line and a silent
			// loss of a subtitle, with nothing on screen to explain it.
			++Rejected;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest duplicate key '%s' rejected"), *KeyRu);
			continue;
		}

		Line.FileRu = FileRu;
		Line.FileEn = FileEn;
		Line.Speaker = FName(*Speaker);
		Line.TextRu = FText::FromString(TextRu);
		Line.TextEn = FText::FromString(TextEn);
		Line.DurationRu = (float)DurRu;
		Line.DurationEn = (float)DurEn;

		KeyToIndex.Add(FName(*KeyRu), Lines.Num());
		Lines.Add(MoveTemp(Line));
	}

	if (Lines.Num() == 0)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice manifest yielded 0 usable lines from %d rows: %s"), ArrayRoot.Num(), *ManifestPath);
		return false;
	}

	bManifestLoaded = true;

	// One line, so `grep "\[GNLog\] voice manifest"` in Saved/Logs is the whole
	// acceptance record for outcome #6: how many paired lines, how many files
	// that is, and whether anything had to be thrown away.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice manifest ok pairs=%d files=%d rejected=%d path=%s"),
		Lines.Num(), Lines.Num() * 2, Rejected, *ManifestPath);
	return true;
}

bool UGNVoiceSubsystem::LoadPcmFromDisk(const FString& WavPath, int32& OutSampleRate, TArray<uint8>& OutPcm, FString* OutError)
{
	OutPcm.Reset();
	OutSampleRate = 48000;

	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *WavPath))
	{
		if (OutError)
		{
			*OutError = TEXT("file not found or unreadable");
		}
		return false;
	}

	return ParseWav(Bytes, OutPcm, OutSampleRate, OutError);
}

FString UGNVoiceSubsystem::ResolveVoiceFile(EGNVoiceLineId LineId, EGNAudioLanguage InLang) const
{
	if (!bManifestLoaded)
	{
		return FString();
	}
	const int32* Idx = KeyToIndex.Find(FName(*VoiceIdToKey(LineId)));
	if (!Idx || !Lines.IsValidIndex(*Idx))
	{
		return FString();
	}
	const FGNVoiceLine& Line = Lines[*Idx];

	// Editor: <proj>/Audio/Voice/<file> — the SHIPPED pack, which as of
	// 2026-09-28 is VoxCPM2 (Apache-2.0) plus the procedural "тс-с-с" gesture
	// for grandpa_01_ru. This folder is the single root deliberately: the
	// manifest, the .srt sidecars, the REAPER peak cache, the tests and the
	// packaging setting (below) all name Audio/Voice, so a second root
	// (Audio/Voice_Upgrade/voxcpm2) would stage the manifest without the
	// audio and go silent in a packaged build.
	// Packaged builds get this folder because DefaultGame.ini:116 stages it as
	// NonUFS with the correct "../Audio/Voice" form — see LoadVoiceManifest().
	// Whether a given packaged artifact actually carries the files is still a
	// per-build question that only a packaged run answers; the setting is not in
	// doubt.
	return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice") /
		(InLang == EGNAudioLanguage::English ? Line.FileEn : Line.FileRu);
}

bool UGNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId LineId)
{
	if (!bManifestLoaded && !LoadVoiceManifest())
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice refuse lang=%s reason=no-manifest"), LangTag(Language));
		return false;
	}

	// Explicit before the map lookup. VoiceIdToKey returns "" for None and for
	// any out-of-range enum value, and FName(TEXT("")) is NAME_None, so the
	// lookup would miss anyway — but the refusal then has to be reported, and
	// naming the reason is the difference between "it is broken" and "you
	// passed a bad id".
	const FString Key = VoiceIdToKey(LineId);
	if (Key.IsEmpty())
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice refuse lang=%s reason=unknown-id ordinal=%d"), LangTag(Language), (int32)LineId);
		return false;
	}

	const int32* Idx = KeyToIndex.Find(FName(*Key));
	if (!Idx || !Lines.IsValidIndex(*Idx))
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice refuse id=%s lang=%s reason=not-in-manifest"), *Key, LangTag(Language));
		return false;
	}

	// A world is mandatory: the audio component is parented to a pawn inside it.
	// This is also what makes the subsystem safe to drive from an automation
	// test as a bare NewObject — UWorldSubsystem::GetWorld() is
	// Cast<UWorld>(GetOuter()), so with no world it returns null and the old
	// unguarded GetWorld()->GetFirstPlayerController() would have crashed.
	if (!GetWorld())
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice refuse id=%s lang=%s reason=no-world"), *Key, LangTag(Language));
		return false;
	}

	// NO PAWN IS NOT A REFUSAL. The component is parented to the player pawn, so
	// with no pawn the line makes no sound — but the line is still genuinely
	// playing for everything that reads the subsystem, and UGNSubtitleWidget
	// documents this case as deliberate: during a cutscene the subtitle and its
	// timing must keep running, which is why the widget keys off
	// GetActiveSubtitle() being non-empty and never off IsPlaying(). Returning
	// false here would delete exactly the frames CUTSCENE_SPECS.md cares about.
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;

	StopActive();

	ActiveIndex = *Idx;
	ActiveLineId = LineId;
	ActiveLang = Language;

	const FString WavFile = ResolveVoiceFile(LineId, Language);

	TArray<uint8> Pcm;
	int32 SampleRate = 48000;
	FString LoadError;
	if (!LoadPcmFromDisk(WavFile, SampleRate, Pcm, &LoadError))
	{
		// Refused, not played. Deliberately NO cross-language fallback: a RU
		// player handed an EN file would be reading a Russian subtitle over an
		// English voice in a game whose whole subject is sound. Silence plus a
		// precise log line is the honest outcome.
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice refuse id=%s lang=%s reason=wav-unreadable file=%s err=%s"),
			*Key, LangTag(Language), *WavFile, *LoadError);
		ActiveIndex = INDEX_NONE;
		ActiveLineId = EGNVoiceLineId::None;
		return false;
	}

	// --- Procedural wave ---
	// Pattern straight from OnlineSubsystemUtils voice streaming.
	ActiveWave = NewObject<USoundWaveProcedural>(GetTransientPackage());
	ActiveWave->SetSampleRate(SampleRate);
	ActiveWave->NumChannels = 1;
	// 16-bit mono: 2 bytes per sample — real duration, no infinite looping.
	ActiveWave->Duration = static_cast<float>(Pcm.Num()) / (2.0f * SampleRate);
	ActiveWave->SoundGroup = SOUNDGROUP_Voice;
	ActiveWave->bCanProcessAsync = true;
	ActiveWave->QueueAudio(Pcm.GetData(), Pcm.Num());

	// --- Audio component on the player ---
	if (Pawn)
	{
		UAudioComponent* Comp = NewObject<UAudioComponent>(Pawn);
		Comp->SetSound(ActiveWave);
		Comp->bAllowSpatialization = false; // 2D — voice-over style
		Comp->bIsUISound = true;
		Comp->RegisterComponentWithWorld(GetWorld());
		Comp->Play(0.0f);
		ActiveAudio = Comp;
	}

	// THE SYNC DECISION. The subtitle window is the length of the samples that
	// were actually queued, not the manifest's declared dur_ru/dur_en. Since the
	// Beta 1 conform (_staging/w49_voice_conform.py, 2026-10-26) every file is
	// exactly round(dur x 48000) frames, and a 3-decimal duration is a whole
	// number of frames by construction at 48 kHz (1 ms = 48 samples), so the two
	// agree exactly: re-measured 2026-12-09 by a RIFF walk over 44/44 files,
	// worst |drift| = 0.000000 s. Taking the measured value makes the window
	// exact by construction and immune to a REAPER re-render, which is the
	// desync the audio plan warned about. manifest_s and drift_ms are logged so
	// any future re-render that moves them is visible immediately.
	//
	// History: before the conform the worst split was 0.50 ms (grandma_01_en,
	// -0.500 ms) — the manifest's 3-decimal rounding of a length that was not a
	// whole millisecond; _staging/w49_duration_audit_stdout.txt records it as
	// "|HEAD - manifest| worst 0.500 ms" against "|now - manifest| worst 0.000 ms".
	// Before the VoxCPM2 swap the same check read a mean of -911 ms and a worst
	// case of -3570 ms, because the manifest had been retimed to VoxCPM2 while
	// this folder still held XTTS.
	ActiveDuration = ActiveWave->Duration;
	LineTimer = ActiveDuration;
	// The wall-clock origin for TickVoice. Set at play, not at construction, so
	// the first tick measures the line's own elapsed time rather than the whole
	// session's.
	LastTickRealtimeSeconds = FPlatformTime::Seconds();
	const FGNVoiceLine& ActiveLine = Lines[ActiveIndex];
	const FString FileName = (ActiveLang == EGNAudioLanguage::English) ? ActiveLine.FileEn : ActiveLine.FileRu;
	const FString ActiveText = (ActiveLang == EGNAudioLanguage::English ? ActiveLine.TextEn : ActiveLine.TextRu).ToString();
	const float ManifestSeconds = (ActiveLang == EGNAudioLanguage::English) ? ActiveLine.DurationEn : ActiveLine.DurationRu;
	const float DriftMs = (ManifestSeconds - ActiveDuration) * 1000.f;

	// One line per played line, and it carries the whole chain: which id, which
	// language, which file was resolved, how long the audio really is, how long
	// the subtitle will be up, whether a COMPONENT was created, whether that
	// component believes it is playing, and how many bytes are still queued.
	// `component=` is the old `audible=` — it means "a component exists", not
	// "sound is audible"; `playing=` and `buffered_bytes=` are the honest signals
	// a reader can use without a listen. This is what a PIE session for outcome
	// #6 needs to grep.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice play id=%s line=%s ordinal=%d lang=%s file=%s audio_s=%.4f manifest_s=%.3f drift_ms=%+.2f subtitle_s=%.4f component=%d playing=%d buffered_bytes=%d chars=%d"),
		*Key, *UEnum::GetValueAsString(LineId), (int32)LineId, LangTag(ActiveLang), *FileName,
		ActiveDuration, ManifestSeconds, DriftMs, ActiveDuration, ActiveAudio ? 1 : 0,
		ActiveAudio && ActiveAudio->IsPlaying() ? 1 : 0,
		ActiveWave ? ActiveWave->GetAvailableAudioByteCount() : 0,
		ActiveText.Len());
	return true;
}

bool UGNVoiceSubsystem::PlayPhoneCallBeat(EGNPhoneBeat Beat)
{
	// The mapping is read, never duplicated: a row repointed in the table must
	// move this call site with it. An unknown beat and a row with no line are
	// separate refusals because they are separate authoring mistakes.
	FGNPhoneBeatRow Row;
	if (!UGNPhoneCallMap::FindPhoneBeat(Beat, Row))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] phone beat REFUSED reason=unknown-beat ordinal=%d"), (int32)Beat);
		return false;
	}
	if (Row.Line == EGNVoiceLineId::None)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] phone beat REFUSED reason=no-line beat=%s"), Row.Name);
		return false;
	}

	// THE ONE RULE THIS FUNCTION ADDS. PlayVoiceLine replaces whatever is
	// active — correct for a scripted cutscene cue, wrong for a phone call:
	// grandma must never be cut off mid-word because a chase started or the
	// scheduler fired while another line was still speaking. Refuse and let the
	// caller retry; the scheduled path (GNPhoneCallSubsystem) checks the lane
	// before calling, so this is the guard for every other caller.
	if (GetActiveLineId() != EGNVoiceLineId::None)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] phone beat DEFERRED reason=line-active beat=%s active=%s"),
			Row.Name, *UEnum::GetValueAsString(GetActiveLineId()));
		return false;
	}

	const bool bPlayed = PlayVoiceLine(Row.Line);
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] phone beat beat=%s line=%s level=%s at=%.1fs played=%d"),
		Row.Name, *UEnum::GetValueAsString(Row.Line), *Row.Level.ToString(),
		Row.AtSeconds, bPlayed ? 1 : 0);
	return bPlayed;
}

void UGNVoiceSubsystem::StopActive()
{
	if (ActiveAudio)
	{
		ActiveAudio->Stop();
		ActiveAudio->DestroyComponent();
		ActiveAudio = nullptr;
	}
	ActiveWave = nullptr;
	ActiveIndex = INDEX_NONE;
	// Every piece of active state is cleared together. ActiveLineId and
	// ActiveDuration used to have no counterpart to reset against, and
	// SetLanguage reads ActiveLineId to decide whether to restart the line —
	// a stale id there would have restarted a line that had already finished.
	ActiveLineId = EGNVoiceLineId::None;
	ActiveDuration = 0.f;
	LastTickRealtimeSeconds = 0.0;
	LineTimer = 0.f;
}

FText UGNVoiceSubsystem::GetActiveSubtitle() const
{
	// IsValidIndex, not == INDEX_NONE: the guard has to hold against a manifest
	// that shrank as well as against "nothing is playing".
	if (!Lines.IsValidIndex(ActiveIndex))
	{
		return FText::GetEmpty();
	}
	const FGNVoiceLine& Line = Lines[ActiveIndex];
	return ActiveLang == EGNAudioLanguage::English ? Line.TextEn : Line.TextRu;
}

float UGNVoiceSubsystem::GetSubtitleFade() const
{
	if (!Lines.IsValidIndex(ActiveIndex) || ActiveDuration <= 0.f)
	{
		return 0.f;
	}
	// Both terms come from the SAME measured duration, so the ramp cannot
	// disagree with itself. Fading against the manifest value while counting
	// down the measured one is what let the fade-out start early.
	const float Elapsed = ActiveDuration - LineTimer;
	// fade in 0.25s, fade out 0.5s
	const float In = FMath::Clamp(Elapsed / 0.25f, 0.f, 1.f);
	const float Out = FMath::Clamp(LineTimer / 0.5f, 0.f, 1.f);
	return FMath::Min(In, Out);
}

void UGNVoiceSubsystem::EnsureSubtitleWidget()
{
	if (SubtitleWidget || !GetWorld())
	{
		return; // already up, or no world
	}

	// Deferred to the first tick that owns a PlayerController. AGameModeBase's
	// BeginPlay is not guaranteed to run after controller creation on every net
	// topology, and CreateWidget requires a local controller with a valid
	// Player — it returns nullptr otherwise, which is how this stayed invisible.
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return; // no controller yet; retry on the next tick
	}

	UGNSubtitleWidget* Widget = CreateWidget<UGNSubtitleWidget>(PC, UGNSubtitleWidget::StaticClass());
	if (!Widget)
	{
		if (!bWarnedWidgetCreateFailed)
		{
			bWarnedWidgetCreateFailed = true;
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] voice subtitle widget creation FAILED (logged once; retrying silently)"));
		}
		return;
	}

	Widget->AddToViewport(0);
	SubtitleWidget = Widget;

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice subtitle widget added to viewport"));
}

void UGNVoiceSubsystem::TickVoice(float DeltaTime)
{
	if (!Lines.IsValidIndex(ActiveIndex))
	{
		return;
	}

	// WALL CLOCK, not the frame delta. bIsUISound keeps the voice component
	// playing through a paused world, but a UTickableWorldSubsystem does not tick
	// while paused (Tickable.h:171-174; Tickable.cpp:202). On unpause the audio
	// is therefore N seconds ahead of a LineTimer that never counted the pause.
	// FPlatformTime::Seconds() advanced throughout, so the first post-pause tick
	// subtracts the whole pause at once and the subtitle / OnLineFinished land
	// where the audio actually is. DeltaTime is used only when no origin exists,
	// which the play path guarantees cannot happen for a live line.
	const double NowSeconds = FPlatformTime::Seconds();
	const float ElapsedSeconds = LastTickRealtimeSeconds > 0.0
		? static_cast<float>(FMath::Max(0.0, NowSeconds - LastTickRealtimeSeconds))
		: DeltaTime;
	LastTickRealtimeSeconds = NowSeconds;

	LineTimer -= ElapsedSeconds;
	if (LineTimer <= 0.f)
	{
		// The stored id, not `static_cast<EGNVoiceLineId>(ActiveIndex + 1)`.
		// OnLineFinished is a gameplay contract — GNThreat listens to state
		// changes and other listeners will branch on the id — and the old
		// arithmetic reported whichever line happened to sit at that array
		// position.
		const EGNVoiceLineId FinishedId = ActiveLineId;
		const FString FinishedKey = VoiceIdToKey(FinishedId);
		StopActive();
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice end id=%s line=%s"),
			*FinishedKey, *UEnum::GetValueAsString(FinishedId));
		OnLineFinished.Broadcast(FinishedId);
	}

	// Free the handle if the component died early (pawn change/level swap).
	if (ActiveAudio && !ActiveAudio->IsPlaying() && LineTimer < 0.05f)
	{
		StopActive();
	}
}

// =========================================================================
// Console triggers
// -------------------------------------------------------------------------
// Why not UFUNCTION(Exec) on this subsystem: UWorld::Exec, WorldSubsystem.cpp
// and SubsystemCollection.cpp contain no Exec routing to subsystems at all, so
// an Exec-marked method here would be unreachable from the console. Registered
// console commands route through IConsoleManager instead and always work.
//
//   gn.voice.play <1-N>   play one line (enum ordinal; 11 = Grandpa01)
//   gn.voice.lang <ru|en>  switch language (restarts a live line)
//   gn.voice.list          dump the loaded manifest
// =========================================================================

static UGNVoiceSubsystem* GNVoiceSubsystemForConsole()
{
	// NOT the first world context, and here that is worse than null. GEngine->
	// GetWorldContexts() is the engine's own registry (Engine.h:3608) and
	// CreateNewWorldContext APPENDS to it, so index 0 is the FIRST context this
	// process ever created — in the editor, the editor world. And unlike the
	// audio director, this subsystem is a UTickableWorldSubsystem
	// (GNVoiceSubsystem.h:85), so World->GetSubsystem (World.h:4312) is an
	// ungated lookup in THAT world's collection: [0] did not return null, it
	// returned a real subsystem owned by the editor world, and the console
	// command then drove an instance the game never plays through.
	//
	// "Has a game instance" is still the right predicate, for a different
	// reason: it is the engine's own marker for a real game/PIE world, and the
	// editor world has none. Same loop as GNAudioPlayMap.cpp ResolveWorld
	// (which fixed the beat path) and GNSpatialDownmix.cpp:719. FWorldContext::
	// World() is Engine.h:478, UWorld::GetGameInstance() is World.h:4386.
	//
	// First match wins. Correct for this project, which is single-player; under
	// multi-client PIE there is more than one valid answer and this stays
	// arbitrary rather than wrong.
	if (!GEngine)
	{
		return nullptr;
	}
	const UWorld* World = nullptr;
	for (const FWorldContext& Context : GEngine->GetWorldContexts())
	{
		const UWorld* const Candidate = Context.World();
		if (Candidate != nullptr && Candidate->GetGameInstance() != nullptr)
		{
			World = Candidate;
			break;
		}
	}
	return World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;
}

static FAutoConsoleCommand GNVoicePlayCmd(
	TEXT("gn.voice.play"),
	TEXT("Play a voice line by enum ordinal 1-N (e.g. 11 = Grandpa01)."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNVoiceSubsystem* V = GNVoiceSubsystemForConsole();
		if (!V)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: no world/subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: usage: gn.voice.play <1-%d>"), GNNumVoiceLineIds());
			return;
		}
		const int32 Ord = FCString::Atoi(*Args[0]);
		// The upper bound comes from the enum, not a literal: it used to be
		// hardcoded to 22, so a 23rd line would have been silently unreachable
		// from this command.
		const int32 NumIds = GNNumVoiceLineIds();
		if (Ord < 1 || Ord > NumIds)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: ordinal out of range: %d (1-%d)"), Ord, NumIds);
			return;
		}
		V->PlayVoiceLine(static_cast<EGNVoiceLineId>(Ord));
	}));

static FAutoConsoleCommand GNVoiceLangCmd(
	TEXT("gn.voice.lang"),
	TEXT("Switch voice/subtitle language: ru | en."),
	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
	{
		UGNVoiceSubsystem* V = GNVoiceSubsystemForConsole();
		if (!V)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: no world/subsystem"));
			return;
		}
		if (Args.Num() < 1)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: usage: gn.voice.lang <ru|en>"));
			return;
		}
		const bool bEn = Args[0].ToLower().Contains(TEXT("en"));
		V->SetLanguage(bEn ? EGNAudioLanguage::English : EGNAudioLanguage::Russian);
	}));

/**
 * Advertised in the usage block above since before this pass and never
 * implemented. It is the cheapest possible acceptance check for outcome #6: it
 * resolves every id in BOTH languages and reports, per line, whether the file
 * exists and how long it really is, so one PIE console call produces the whole
 * 44-file table without a build or a screenshot.
 */
static FAutoConsoleCommand GNVoiceListCmd(
	TEXT("gn.voice.list"),
	TEXT("Resolve every voice line in both languages and report file presence and true duration."),
	FConsoleCommandDelegate::CreateLambda([]()
	{
		UGNVoiceSubsystem* V = GNVoiceSubsystemForConsole();
		if (!V)
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice console: no world/subsystem"));
			return;
		}
		if (!V->LoadVoiceManifest())
		{
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] voice list: manifest failed to load, nothing to list"));
			return;
		}

		const int32 NumIds = GNNumVoiceLineIds();
		int32 Resolved = 0, Missing = 0;
		static const EGNAudioLanguage BothLangs[] = { EGNAudioLanguage::Russian, EGNAudioLanguage::English };
		for (int32 Ord = 1; Ord <= NumIds; ++Ord)
		{
			const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ord);
			for (const EGNAudioLanguage Lang : BothLangs)
			{
				const FString Path = V->ResolveVoiceFile(Id, Lang);
				const bool bExists = !Path.IsEmpty() && FPaths::FileExists(Path);

				// Measure with the same parser playback uses, so the number here
				// is the number the subtitle window will actually be.
				float Seconds = 0.f;
				int32 Rate = 0;
				TArray<uint8> Pcm;
				if (bExists && V->LoadPcmFromDisk(Path, Rate, Pcm) && Rate > 0)
				{
					Seconds = static_cast<float>(Pcm.Num()) / (2.0f * Rate);
					++Resolved;
				}
				else
				{
					++Missing;
				}
				UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice list id=%s ordinal=%d lang=%s ok=%d rate=%d samples=%d seconds=%.4f file=%s"),
					*VoiceIdToKey(Id), Ord, LangTag(Lang), bExists ? 1 : 0, Rate, Pcm.Num(), Seconds,
					*FPaths::GetCleanFilename(Path));
			}
		}
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice list TOTAL ids=%d files=%d resolved=%d missing=%d"),
			NumIds, NumIds * 2, Resolved, Missing);
	}));
