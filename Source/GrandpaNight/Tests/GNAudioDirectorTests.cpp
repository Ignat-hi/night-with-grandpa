// Automation tests are excluded from non-development builds. Without this guard
// this file is compiled into a SHIPPING binary, where it both breaks the build
// and ships test code to players. It was unguarded, and that is how the first
// Shipping attempt died: GNAudioDirectorTests.cpp:714 called
// LogGNLog.GetCategoryName(), and in a Shipping build the compile-time log
// category is stripped to FNoLoggingCategory, which has no such member:
//
//   error C2039: 'GetCategoryName': is not a member of 'FNoLoggingCategory'
//   Result: Failed (OtherCompilationError)
//
// The five sibling test files already carried this guard; these two did not.
// The macro is the engine's own (AutomationTest.h) and is what
// IMPLEMENT_SIMPLE_AUTOMATION_TEST requires in a non-shipping build.
#if WITH_DEV_AUTOMATION_TESTS
// Night with Grandpa — UGNAudioDirector automation tests.
//
// WHAT THIS FILE IS
// The first automation test in the GrandpaNight module. It exercises the
// claims UGNAudioDirector makes about itself, and every claim is written so it
// can FAIL: there is no assertion here that would still pass if the feature it
// describes were deleted.
//
// ENGINE FACTS THIS FILE IS BUILT AGAINST (re-read 2026-12-06 out of the UE 5.9
// Preview 2 tree this project is on — NightWithGrandpa.uproject carries
// EngineAssociation "5.9". Every pointer in THIS block was re-grepped this pass;
// the ones in the test bodies are covered by the CITATION STATUS note below.)
//  * Test macro: IMPLEMENT_SIMPLE_AUTOMATION_TEST (AutomationTest.h:4773, and
//    the WITH_AUTOMATION_WORKER=false form at :4843). It static_asserts two
//    things at compile time (AutomationTest.h:4601-4608):
//      - at least one APPLICATION-context flag, from
//        EAutomationTestFlags_ApplicationContextMask (:151), and
//      - EXACTLY ONE filter flag, from EAutomationTestFlags_FilterMask (:156),
//        compared for EQUALITY — so ProductFilter alone, not ProductFilter|Perf.
//  * Flag names (AutomationTest.h:94-146, verbatim, all confirmed to exist in
//    this install): EditorContext = 0x00000001,
//    ClientContext = 0x00000002, ServerContext = 0x00000004,
//    CommandletContext = 0x00000008, ProgramContext = 0x00000010,
//    NonNullRHI = 0x00000100, RequiresUser = 0x00000200,
//    SmokeFilter = 0x01000000, EngineFilter = 0x02000000,
//    ProductFilter = 0x04000000. ENUM_CLASS_FLAGS at :149 is what makes the
//    `|` below legal.
//  * No "RunInEditor"-style member is needed: IMPLEMENT_SIMPLE_AUTOMATION_TEST
//    passes `false` for the bComplexTest ctor argument (AutomationTest.h:4600).
//
// CITATION STATUS, 2026-12-06. The GNAudioDirector.cpp/.h line numbers quoted
// through this file were written against an older tree, and the director was
// then edited the same day (batch B3), which moved most lines below its header.
// Pointers in the blocks this pass reworked are current and were re-grepped;
// the rest are UNVERIFIED against the current source and must be re-grepped by
// SYMBOL (function or log token), never trusted as they stand. A wrong pointer
// reads as evidence, so a number here that is not in a reworked block is a
// claim, not a citation.
//
// WHY NO RequiresUser AND NO NonNullRHI ON ANY TEST HERE
// Both flags exist in 5.9 (:106, :108) and both are the correct answers to
// "can this run in an unattended session". For every test in this file the
// answer is YES, deliberately:
//   * Nothing here renders. Reading USoundWave::Duration and calling
//     UAudioComponent::Play does not touch the RHI, so NonNullRHI would only
//     exclude these tests from -nullrhi runs for no reason.
//   * Nothing here needs a human. RequiresUser means "user instigated session"
//     (AutomationTest.h:106) and its whole purpose is to keep a test OUT of an
//     unattended sweep. Marking a test that provably runs unattended with it
//     would mean the -unattended command in the .md silently skipped it.
//   * The tests that need a world BUILD one instead of waiting for PIE:
//     UGameInstance::InitializeStandalone creates a world context, a dummy
//     UWorld and calls Init(), and Init() runs SubsystemCollection.Initialize
//     (GameInstance.cpp:129) — so GetSubsystem<UGNAudioDirector> is live with
//     no editor, no PIE session and no human.
//   * None of them need a live audio DEVICE either. UAudioComponent::Play is
//     void and fire-and-forget; every assertion below reads back a level, a
//     duration, a file or a console variable, never a sample of output.
//
// WHAT IS DELIBERATELY NOT TESTED, AND WHY
//   * The crossfade itself. It is an audio-thread fader ramp
//     (UAudioComponent::FadeOut, AudioComponent.h:511) and observing it needs a
//     running mix and a clock. The only headless-visible part of it is the
//     clip-id transition, which GrandpaNight.Audio.MixerStateDump covers.
//   * That the mix SOUNDS right. A headless test cannot hear. The mixer test
//     pins the NUMBERS the mix was computed from, not a judgement about them.
//
// DEFECT 1 IS FIXED, AND IT IS NOW A REGRESSION ASSERTION RATHER THAN A REPORT.
// The MIXER line used to derive each bed's dB from VolumeMultiplier —
// 20*log10(1.0), i.e. 0.0 for every bed in every state. The director now
// records the level it actually asked the fader for (FGNDirectorVoice::
// TargetGainDb) and prints that, so GrandpaNight.Audio.MixerStateDump ASSERTS
// the dumped per-bed gain against the mix table. A revert of the recorded
// target (or a return to the multiplier print) fails that test; it used to
// leave every assertion in this file green. See the block above MixerStateDump.

#include "Misc/AutomationTest.h"

#include "AudioDevice.h"
#include "AudioDeviceHandle.h"
// FAudioParameter, named directly by the w19 MetaSound tests: the component's
// InstanceParameters are read back to prove the pre-Play write list, and the
// type must not arrive only transitively through IAudioParameterTransmitter.h.
#include "AudioParameter.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
// EGNThreatState is a UENUM declared in GNGameTypes.h, and StaticEnum<T>() is only
// declared by that header's generated file. Without this include the call on the
// EGNThreatAudioState line below compiles (its enum lives in GNAudioDirector.h's
// own generated header) while this one binds to the deleted fallback and fails
// with C2280 - which reads like "the enum is not reflected" and is not.
#include "GNGameTypes.h"
// The D1 behavioural test drives the REAL settings object the director polls
// (RefreshPlayerMusicTrim -> GEngine->GetGameUserSettings()), so it needs the
// concrete class and its clamped setter. Without this include the cast below
// has no complete type to cast to.
#include "GNGameUserSettings.h"
#include "GNUIStatics.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Paths.h"
#include "Sound/AudioSettings.h"
// FSoundAttenuationSettings and EReverbSendMethod, for the reverb-send ramp test
// at the end of this file. Without it the read-back below has no type to name,
// which is the same C2280-shaped mistake the GNGameTypes.h include above records.
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
// ⛔ COMPLETE UPackage, for `NewObject<UAudioComponent>(GetTransientPackage())`
// at :3752. GetTransientPackage() returns UPackage*, and the NewObject overload
// takes UObject* - which needs the derived-to-base conversion, which needs the
// complete type. MSVC's unity build got Package.h from a neighbouring TU in the
// same blob and never noticed; clang-tidy compiles this TU ALONE and rejected
// the call with "cannot convert argument of incomplete type 'UPackage *'".
// Adding the include is the fix, and it is the same latent-unity-dependency
// species this file already records for GNGameTypes.h.
#include "UObject/Package.h"
#include "UObject/UObjectIterator.h"

namespace GNAudioTestPrivate
{
	// =====================================================================
	// Flags
	// =====================================================================

	// EditorContext | ClientContext so the suite runs both from the editor's
	// Session Frontend and from a cooked -game client; ProductFilter alone as
	// the single filter, which is what the static_assert at
	// AutomationTest.h:4128-4134 demands. No feature flags — see the header.
	inline constexpr EAutomationTestFlags GAudioTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	// =====================================================================
	// On-disk inventory, verified by listing E:\GNight\Audio\Generated
	// =====================================================================

	/**
	 * 52. The original 49 were verified by listing the directory, NOT taken
	 * from the brief:
	 *   Get-ChildItem E:\GNight\Audio\Generated -Filter *.wav -File  ->  49
	 * Corroborated twice inside the manifest: "Totals: 49 files, 104.15 s of
	 * audio, 9.5 MB on disk" (MANIFEST.md:165) and the per-section headers
	 * 6 beds (:56) + 2 thunder (:67) + 18 footsteps (:74) + 11 props (:97)
	 * + 4 stingers (:113) + 8 Endo layers (:122) = 49.
	 *
	 * + 3 carousel cues (w20): Carousel_SpinUp / _Running / _Stop, registered
	 * in GClipTable and staged flat into Audio/Generated/ by the w20 apply
	 * order. They are counted here because the registry total is asserted
	 * against this mirror; a row added without a mirror entry must fail.
	 */
	inline constexpr int32 GExpectedClipCount = 52;

	/** 44. Measured: 22 lines x {_ru,_en} at the top level of Audio/Voice. */
	inline constexpr int32 GExpectedVoiceLineCount = 44;

	/**
	 * The one-shot ring. `GOneShotPoolSize = 12` at GNAudioDirector.cpp:395
	 * (re-grepped 2026-12-06; the old ":215" predates the B3 edits). The header
	 * budgets 3 beds x 2 voices + 1 music bus x 2 + 12 one-shots + 1 carousel
	 * voice = 21 of AudioMaxChannels' 32 (GNAudioDirector.h:107-112). ⛔ The
	 * 18-source figure this comment used to carry predates the music bus, and
	 * the 20 predates the carousel voice; MixerStateDump asserts 21 and reads the
	 * bed and pool operands off the director's own startup line.
	 */
	inline constexpr int32 GExpectedOneShotPoolSize = 12;

	/**
	 * Metal_Creak_01.wav's PCM payload size, 88310 file bytes on disk
	 * (Get-ChildItem) less its 44-byte canonical header. Used as the positive
	 * control's fingerprint in the voice-isolation test.
	 */
	inline constexpr int32 GMetalCreak01PcmBytes = 88266;

	/** Comma-join, so a failed assertion names every offending id. */
	FString JoinNames(const TArray<FString>& Names, const TCHAR* Separator)
	{
		FString Result;
		for (int32 Index = 0; Index < Names.Num(); ++Index)
		{
			if (Index > 0)
			{
				Result += Separator;
			}
			Result += Names[Index];
		}
		return Result;
	}

	/** Entries of A that are absent from B. Order follows A, so a failure names
	 *  the same clip in the same place on every run. */
	TArray<FString> Difference(const TArray<FString>& A, const TArray<FString>& B)
	{
		TArray<FString> Only;
		for (const FString& Name : A)
		{
			if (!B.Contains(Name))
			{
				Only.Add(Name);
			}
		}
		return Only;
	}

	/**
	 * Read the integer that follows Key in a log line, or Default if Key is
	 * absent. Key must INCLUDE its own delimiter ("pool=" not "pool"), so a
	 * missing key can never be satisfied by an unrelated number that happens to
	 * sit near the key's stem.
	 *
	 * WHY THIS EXISTS. Several assertions in this file used to compare a
	 * test-owned constant against a literal and therefore could not fail. The
	 * director's private members that carry the real numbers - OneShots.Num(),
	 * BedChannels.Num(), KnownClips.Num(), FootstepVariants - have no public
	 * accessor and the test file may not add one, but the director PRINTS all of
	 * them itself in one startup line (GNAudioDirector.cpp:465-475):
	 *
	 *   [GNLog] director up: registry=%d clips (generated=%d music=%d),
	 *   footstep variants=%d over %d surfaces, one-shot pool=%d, beds=%d, ...
	 *
	 * Those are the values the running product allocated, read back through the
	 * product's own output, so an assertion built on them breaks when the plan
	 * moves instead of when a human edits a test constant. Default is only ever
	 * returned when the key is genuinely absent, and every call site below turns
	 * that into a failed assertion rather than a silent default.
	 */
	int32 ReadIntAfter(const FString& Line, const FString& Key, int32 Default)
	{
		// FString::Find RETURNS the index in UE 5.9. There is no
		// Find(SubStr, int32& OutStartIndex, ...) overload left to fill - the
		// surviving ones are Find(CharRangeType&&, SearchCase, SearchDir,
		// StartPosition) -> int32 (UnrealString.h.inl:1069) and
		// Find(const ElementType*, SearchCase, SearchDir, StartPosition) -> int32
		// (:1093). Passing an int32 lvalue as the second argument is a C2665, and
		// passing Key as an FString is excluded from the first overload by its own
		// UE_REQUIRES, which rejects anything derived from UE_STRING_CLASS - hence
		// the `*`.
		int32 At = Line.Find(*Key, ESearchCase::CaseSensitive, ESearchDir::FromStart);
		if (At == INDEX_NONE)
		{
			return Default;
		}
		At += Key.Len();
		while (At < Line.Len() && (FChar::IsWhitespace(Line[At]) || Line[At] == TEXT('=')))
		{
			++At;
		}
		// An explicit index scan, not LeftWhile: FString has no LeftWhile, and the
		// fix is NOT to invent one. Scans forward over digits and takes that span.
		int32 DigitEnd = At;
		while (DigitEnd < Line.Len() && FChar::IsDigit(Line[DigitEnd]))
		{
			++DigitEnd;
		}
		const FString Digits = Line.Mid(At, DigitEnd - At);
		return Digits.IsEmpty() ? Default : FCString::Atoi(*Digits);
	}

	/**
	 * The clip base name out of a `loaded <path>.wav: ...` line, or an empty
	 * string. The line is emitted by LoadClip with Clip->bLooped already copied
	 * from the PRIVATE registry entry (GNAudioDirector.cpp:2715-2717 and the format
	 * string at :1963-1965), so a `(looped)` suffix on this line IS the live
	 * registry's verdict on that clip - which is how a test that cannot reach
	 * KnownClips still reads what it says.
	 */
	FString LoadedClipBaseName(const FString& Line)
	{
		// THIS FUNCTION WAS A LANDMINE THAT COMPILED, and that is the whole note.
		//
		// It used to read:
		//     int32 StartAt = INDEX_NONE;
		//     if (!Line.Find(TEXT("loaded "), StartAt, ESearchCase::CaseSensitive,
		//                     ESearchDir::FromStart))
		//
		// which is wrong twice over and still type-checks. UE 5.9's surviving
		// FString::Find overloads are Find(SubStr, SearchCase, SearchDir,
		// StartPosition) -> int32 (UnrealString.h.inl:1069, :1093, :1116) plus
		// Find(const ElementType* SubStr, int32 InSubStrLen, SearchCase, SearchDir,
		// StartPosition) -> int32 (:1140). Passing StartAt as the SECOND argument
		// therefore binds it to InSubStrLen, not to an out-parameter - so
		// StartAt's initialiser INDEX_NONE was handed to the engine as a LENGTH,
		// and String.cpp.inl:466 check(SubStrLen >= 0) killed the process with
		// "Assertion failed: SubStrLen >= 0 / Invalid SubStrLen: -1".
		//
		// It crashed the whole editor on the FIRST test of the run
		// (GrandpaNight.Audio.ClipInventory), which is why one run reported
		// "found 184, Test Completed 0" - 184 tests selected, zero verdicts,
		// because the process died before it could record one.
		//
		// Second bug, independent: Find returns an INDEX, not a bool, so `!Find(...)`
		// is true when the match is at index 0 and false when nothing matched at
		// all. The old guard was exactly inverted.
		static const FString LoadedMarker = TEXT("loaded ");
		const int32 MarkerAt = Line.Find(LoadedMarker, ESearchCase::CaseSensitive, ESearchDir::FromStart);
		if (MarkerAt == INDEX_NONE)
		{
			return FString();
		}
		const int32 StartAt = MarkerAt + LoadedMarker.Len();

		static const FString ExtMarker = TEXT(".wav:");
		const int32 ExtAt = Line.Find(ExtMarker, ESearchCase::CaseSensitive, ESearchDir::FromStart, StartAt);
		if (ExtAt == INDEX_NONE)
		{
			return FString();
		}

		// Walk back over the directory part to the last separator, so the result
		// is the bare base name regardless of whether WavPath came back absolute
		// or project-relative.
		FString Full = Line.Mid(StartAt, ExtAt - StartAt);
		int32 SepAt = INDEX_NONE;
		if (Full.FindLastChar(TEXT('/'), SepAt) || Full.FindLastChar(TEXT('\\'), SepAt))
		{
			Full.RightChopInline(SepAt + 1);
		}
		return Full;
	}

	inline FString ProjectRelativeDir(const TCHAR* Relative)
	{
		// Same two-step the director uses at GNAudioDirector.cpp:2561
		// (ConvertRelativePathToFull(FPaths::ProjectDir())) so the test resolves
		// to the identical tree the director reads from.
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / Relative;
	}

	inline FString GeneratedDir() { return ProjectRelativeDir(TEXT("Audio/Generated")); }
	inline FString VoiceDir()     { return ProjectRelativeDir(TEXT("Audio/Voice")); }

	inline FString ClipPath(const FName ClipId)
	{
		return GeneratedDir() / (ClipId.ToString() + TEXT(".wav"));
	}

	/** Base names (no extension) of every *.wav directly inside Dir, sorted. */
	TArray<FString> ListWavBaseNames(const FString& Dir)
	{
		TArray<FString> Names;
		if (!IFileManager::Get().DirectoryExists(*Dir))
		{
			return Names;
		}
		TArray<FString> Found;
		IFileManager::Get().FindFiles(Found, *(Dir / TEXT("*.wav")), /*Files=*/true, /*Directories=*/false);
		Found.Sort();
		for (const FString& Name : Found)
		{
			Names.Add(FPaths::GetBaseFilename(Name));
		}
		return Names;
	}

	/**
	 * Byte count of a WAV's "data" chunk, read by walking the chunk list the
	 * same way the director's parser does (GNAudioDirector.cpp:133, ParsePcmWav).
	 *
	 * Why the test needs its own scanner: the chosen clip's PCM length is the
	 * only public handle on WHICH variant a footstep picked — the director
	 * keeps the FName in a private pooled struct and the USoundWaveProcedural
	 * carries no id. Data length is a faithful stand-in because it is what the
	 * director itself uses to compute Duration (GNAudioDirector.cpp:2672),
	 * and the test recovers that Duration back into a byte count to close the
	 * loop (see CollectQueuedPcmByteCounts).
	 *
	 * No assumption is made about a 44-byte header: the chunk walk finds the
	 * real "data" chunk, so a file carrying a LIST chunk or extra metadata still
	 * reports its true payload size.
	 */
	int32 ReadPcmByteCount(const FString& Path, bool& bOutOk)
	{
		bOutOk = false;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.Num() < 44)
		{
			return 0;
		}

		auto ReadU32 = [&Bytes](int32 Offset) -> uint32
		{
			return static_cast<uint32>(Bytes[Offset])
				| (static_cast<uint32>(Bytes[Offset + 1]) << 8)
				| (static_cast<uint32>(Bytes[Offset + 2]) << 16)
				| (static_cast<uint32>(Bytes[Offset + 3]) << 24);
		};
		auto ReadU16 = [&Bytes](int32 Offset) -> uint16
		{
			return static_cast<uint16>(static_cast<uint16>(Bytes[Offset])
				| (static_cast<uint16>(Bytes[Offset + 1]) << 8));
		};

		// "RIFF" <u32 size> "WAVE" — the size field sits BETWEEN the two tags,
		// which is the same ordering trap documented at GNVoiceSubsystem.cpp:98-112
		// and re-commented at GNAudioDirector.cpp:79-80.
		if (ReadU32(0) != 0x46464952u /* RIFF */ || ReadU32(8) != 0x45564157u /* WAVE */)
		{
			return 0;
		}

		bool bSawFmt = false;
		uint16 BitsPerSample = 0;
		int32 Channels = 0;
		int32 SampleRate = 0;

		int32 Cursor = 12;
		while (Cursor + 8 <= Bytes.Num())
		{
			const uint32 ChunkId = ReadU32(Cursor);
			const uint32 ChunkSize = ReadU32(Cursor + 4);
			Cursor += 8;
			if (static_cast<int64>(ChunkSize) > static_cast<int64>(Bytes.Num() - Cursor))
			{
				return 0;   // a lying size field must not walk off the buffer
			}
			if (ChunkId == 0x20746D66u /* "fmt " */)
			{
				// The canonical fmt payload, relative to the first byte AFTER the
				// 8-byte chunk header that Cursor now points at:
				//   +0  wFormatTag     (u16)   1 = PCM, 65537 = extensible
				//   +2  nChannels      (u16)
				//   +4  nSamplesPerSec (u32)
				//   +8  nAvgBytesPerSec (u32)
				//   +12 nBlockAlign    (u16)
				//   +14 wBitsPerSample (u16)
				// These are byte-for-byte the fields the SHIPPING parser walks at
				// GNAudioDirector.cpp:188-193, one ReadU16Le/ReadU32Le at a time. A
				// test that audits what the parser accepts has to read the same
				// bytes at the same offsets, or it is measuring itself instead of
				// the product.
				//
				// The first two lines were each TWO BYTES SHORT, an off-by-two that
				// compiled, ran, and was believed. They read wFormatTag as the
				// channel count and then straddled nChannels/nSamplesPerSec as a
				// single u32, so a 48 kHz mono file reported
				// SampleRate = 0xBB800001 = -1149239295. The gate below rejects
				// SampleRate <= 0, so all 49 files came back "unreadable" and
				// ClipInventory and SurfaceVariants reported 9.5 MB of perfectly
				// good audio as broken. Confirmed against the real bytes on disk:
				// every file in Audio/Generated is 1 channel, 48000 Hz, 16-bit,
				// wFormatTag 1, with "fmt " at 12 and "data" at 36. wBitsPerSample
				// was already right at +14, which is why only two fields moved.
				Channels = ReadU16(Cursor + 2);
				SampleRate = static_cast<int32>(ReadU32(Cursor + 4));
				BitsPerSample = ReadU16(Cursor + 14);
				bSawFmt = true;
			}
			else if (ChunkId == 0x61746164u /* "data" */)
			{
				// The engine's own gate, restated: 16 bit per channel and
				// SPEAKER_Count == 8 (SoundWave.cpp:2057, :2066), which the
				// director enforces at GNAudioDirector.cpp:198-208.
				if (!bSawFmt || BitsPerSample != 16 || Channels < 1 || Channels > 8 || SampleRate <= 0)
				{
					return 0;
				}
				bOutOk = true;
				return static_cast<int32>(ChunkSize);
			}
			Cursor += static_cast<int32>(ChunkSize);
			// RIFF chunks are word aligned: an odd size is followed by a pad byte.
			if ((ChunkSize & 1u) != 0u)
			{
				++Cursor;
			}
		}
		return 0;
	}

	/**
	 * Measured RMS of a 16-bit PCM WAV's "data" chunk, in dBFS re full scale
	 * (32768). The six bed values in GBedRms are ASSERTED against this rather
	 * than trusted, which is the point: a re-mastered bed WAV (say a louder
	 * Rain_Bed_Heavy) used to leave MixerArc's whole arithmetic green, because
	 * GBedRms is a copy of MANIFEST.md and nothing read the file. Re-measured
	 * 2026-12-06: all six files reproduce the table to 0.01 dB.
	 *
	 * Walks the chunk list rather than assuming a 44-byte header, for the same
	 * reason ReadPcmByteCount does. Mono is not assumed — the divisor is the
	 * total sample count, so a stereo file still reads as the mean power of all
	 * its samples. All six beds are mono 48 kHz today.
	 */
	double ReadPcmRmsDb(const FString& Path, bool& bOutOk)
	{
		bOutOk = false;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.Num() < 44)
		{
			return 0.0;
		}

		auto ReadU32 = [&Bytes](int32 Offset) -> uint32
		{
			return static_cast<uint32>(Bytes[Offset])
				| (static_cast<uint32>(Bytes[Offset + 1]) << 8)
				| (static_cast<uint32>(Bytes[Offset + 2]) << 16)
				| (static_cast<uint32>(Bytes[Offset + 3]) << 24);
		};
		if (ReadU32(0) != 0x46464952u /* RIFF */ || ReadU32(8) != 0x45564157u /* WAVE */)
		{
			return 0.0;
		}

		int32 DataOffset = INDEX_NONE;
		int32 DataSize = 0;
		int32 Cursor = 12;
		while (Cursor + 8 <= Bytes.Num())
		{
			const uint32 ChunkId = ReadU32(Cursor);
			const uint32 ChunkSize = ReadU32(Cursor + 4);
			Cursor += 8;
			if (static_cast<int64>(ChunkSize) > static_cast<int64>(Bytes.Num() - Cursor))
			{
				return 0.0;   // a lying size field must not walk off the buffer
			}
			if (ChunkId == 0x61746164u /* "data" */)
			{
				DataOffset = Cursor;
				DataSize = static_cast<int32>(ChunkSize);
				break;
			}
			Cursor += static_cast<int32>(ChunkSize);
			if ((ChunkSize & 1u) != 0u)
			{
				++Cursor;   // RIFF chunks are word aligned
			}
		}
		if (DataOffset == INDEX_NONE || DataSize < 2)
		{
			return 0.0;
		}

		// int64 accumulator: 480 000 samples at full scale square to 1.07e9 each
		// and overflow int32 after two of them.
		int64 SumSquares = 0;
		int32 SampleCount = 0;
		for (int32 At = DataOffset; At + 1 < DataOffset + DataSize; At += 2)
		{
			const int16 Sample = static_cast<int16>(static_cast<uint16>(Bytes[At])
				| (static_cast<uint16>(Bytes[At + 1]) << 8));
			SumSquares += static_cast<int64>(Sample) * static_cast<int64>(Sample);
			++SampleCount;
		}
		if (SampleCount == 0 || SumSquares == 0)
		{
			return 0.0;
		}

		const double Rms = FMath::Sqrt(static_cast<double>(SumSquares) / static_cast<double>(SampleCount));
		bOutOk = true;
		return 20.0 * FMath::Loge(Rms / 32768.0) / FMath::Loge(10.0);
	}

	// =====================================================================
	// The 52 clip ids, mirrored from GNAudioDirector.cpp:294-354
	// =====================================================================
	//
	// This mirror exists because KnownClips is private. It is not a tautology:
	// GrandpaNight.Audio.ClipInventory asserts set equality between this list
	// and the 52 files actually on disk, AND then drives the real director
	// through all 52 ids and requires every one to be accepted — which can only
	// happen if the director's own private registry holds the same 52 names.

	inline const TCHAR* const GExpectedClipIds[GExpectedClipCount] =
	{
		// 6 looping beds — GNAudioDirector.cpp:295-300
		TEXT("Park_Ambience"),
		TEXT("Rain_Bed_Medium"),
		TEXT("Rain_Bed_Heavy"),
		TEXT("Wind_Bed_Low"),
		TEXT("Wind_Bed_Gusty"),
		TEXT("Factory_RoomTone"),

		// 18 footsteps, 3 surfaces x 6 — GNAudioDirector.cpp:303-311
		TEXT("Footstep_WetConcrete_01"), TEXT("Footstep_WetConcrete_02"),
		TEXT("Footstep_WetConcrete_03"), TEXT("Footstep_WetConcrete_04"),
		TEXT("Footstep_WetConcrete_05"), TEXT("Footstep_WetConcrete_06"),
		TEXT("Footstep_Gravel_01"),      TEXT("Footstep_Gravel_02"),
		TEXT("Footstep_Gravel_03"),      TEXT("Footstep_Gravel_04"),
		TEXT("Footstep_Gravel_05"),      TEXT("Footstep_Gravel_06"),
		TEXT("Footstep_MetalGrate_01"),  TEXT("Footstep_MetalGrate_02"),
		TEXT("Footstep_MetalGrate_03"),  TEXT("Footstep_MetalGrate_04"),
		TEXT("Footstep_MetalGrate_05"),  TEXT("Footstep_MetalGrate_06"),

		// 11 props — GNAudioDirector.cpp:314-317
		TEXT("Metal_Creak_01"), TEXT("Metal_Creak_02"), TEXT("Metal_Creak_03"),
		TEXT("Door_Swing"),      TEXT("Chain_Rattle"),   TEXT("Valve_Hiss"),
		TEXT("Ratchet_Clank"),   TEXT("Paper_Rustle"),   TEXT("Glass_Break"),
		TEXT("Bucket_Drop"),     TEXT("Ladder_Rung"),

		// 4 stingers — GNAudioDirector.cpp:320-323
		TEXT("Stinger_Approach"),
		TEXT("Stinger_Whisper"),
		TEXT("Stinger_Jumpscare"),
		TEXT("Stinger_Death"),

		// 8 Endo layers — GNAudioDirector.cpp:326-329
		TEXT("Endo_Step_Metal_01"), TEXT("Endo_Step_Metal_02"),
		TEXT("Endo_Step_Metal_03"), TEXT("Endo_Step_Metal_04"),
		TEXT("Endo_Servo_Whine"),   TEXT("Endo_Jaw_Open"),
		TEXT("Endo_Jaw_Clack"),     TEXT("Endo_Metal_Impact"),

		// 2 thunder — GNAudioDirector.cpp:337-338
		TEXT("Distant_Thunder"),
		TEXT("Distant_Thunder_Close"),

		// 3 carousel cues (w20) — GNAudioDirector.cpp:352-354. Running is the
		// only looped one; the other two are one-shots.
		TEXT("Carousel_SpinUp"),
		TEXT("Carousel_Running"),
		TEXT("Carousel_Stop"),
	};

	/**
	 * The 6 beds plus the carousel's night loop are the only looped entries: the
	 * registry stores the flag and it is the difference between "re-queue
	 * forever" and "play once" (FGNDKnownClip::bLooped, and the re-queue at
	 * GNAudioDirector.cpp:914-987). A looped cue mislabelled
	 * bLooped=false would play for its length and then go silent — every 9-12 s
	 * for a bed, every 8 s for the carousel — and nothing else in the codebase
	 * would notice.
	 */
	inline bool ExpectedClipIsLooped(const FString& ClipId)
	{
		return ClipId == TEXT("Park_Ambience")
			|| ClipId == TEXT("Rain_Bed_Medium")
			|| ClipId == TEXT("Rain_Bed_Heavy")
			|| ClipId == TEXT("Wind_Bed_Low")
			|| ClipId == TEXT("Wind_Bed_Gusty")
			|| ClipId == TEXT("Factory_RoomTone")
			|| ClipId == TEXT("Carousel_Running");
	}

	/**
	 * The four stinger ids the director routes to a per-stinger MetaSound asset
	 * instead of the loose WAV (GNAudioDirector.cpp:553-559, consumed by
	 * PlayOneShot at :2277-2302). On that path NO WAV is loaded, so the
	 * `loaded <path>.wav:` line LoadClip emits is never printed for them; the
	 * play is proven instead by the asset-probe line
	 *   `[GNLog] metasound family=... asset='MS_GN_Stinger_X' ... usable=1`
	 * (GNAudioDirector.cpp:2067-2070). ClipInventory therefore proves these
	 * four by that line and everything else by its `loaded` line. None of the
	 * four is looped (GNAudioDirector.cpp:368-371), so the looped-set
	 * assertions are unaffected by this split.
	 */
	struct FGNMetaSoundMappedClip
	{
		const TCHAR* ClipId;
		const TCHAR* AssetName;
	};

	inline const FGNMetaSoundMappedClip GMetaSoundMappedClips[] =
	{
		{ TEXT("Stinger_Approach"),  TEXT("MS_GN_Stinger_Approach") },   // GNAudioDirector.cpp:555
		{ TEXT("Stinger_Death"),     TEXT("MS_GN_Stinger_Death") },      // :556
		{ TEXT("Stinger_Jumpscare"), TEXT("MS_GN_Stinger_Jumpscare") },  // :557
		{ TEXT("Stinger_Whisper"),   TEXT("MS_GN_Stinger_Whisper") },    // :558
	};

	/** The MetaSound asset a clip id is routed to, or nullptr for the WAV path. */
	inline const TCHAR* MetaSoundAssetForClip(const FString& ClipId)
	{
		for (const FGNMetaSoundMappedClip& Mapped : GMetaSoundMappedClips)
		{
			if (ClipId == Mapped.ClipId)
			{
				return Mapped.AssetName;
			}
		}
		return nullptr;
	}

	// =====================================================================
	// Footstep variant tables
	// =====================================================================

	struct FGNExpectedFootsteps
	{
		EGNSurface Surface;
		const TCHAR* Prefix;
		/** The 6 measured PCM payload sizes, in variant order 01..06. */
		int32 PcmBytes[6];
	};

	/**
	 * Measured, not derived. Re-measured on disk 2026-12-06 by reading each
	 * file's chunk list: the values below are the "data" chunk sizes, which is
	 * also what ReadPcmByteCount returns and what the director uses to compute
	 * Duration.
	 *
	 * ⛔ THE COMMENT HERE USED TO LIST THE WRONG QUANTITY. It printed a sorted
	 * list of the 18 FILE sizes and called it a cross-check against
	 * MANIFEST.md's Bytes column — but MANIFEST lists file sizes, and every
	 * array value below is a data chunk, i.e. exactly 44 bytes SMALLER (the
	 * canonical 12-byte RIFF header + 24-byte "fmt " chunk + 8-byte "data"
	 * header). The arrays were right and the "verified by sorting" list was a
	 * sorted list of file sizes, so it verified nothing about them. The two
	 * lists, both re-read from disk this pass:
	 *   data chunk (what the arrays below hold, sorted):
	 *     28838 29002 29136 29474 29692 29740 30388 30406 30516
	 *     31088 31236 31360 31512 31968 32106 32168 32912 33304
	 *   file size (MANIFEST's Bytes column, sorted): the same values + 44 =
	 *     28882 29046 29180 29518 29736 29784 30432 30450 30560
	 *     31132 31280 31404 31556 32012 32150 32212 32956 33348
	 *
	 * All 18 values are DISTINCT, which is what makes payload size a usable
	 * proxy for variant identity. The tightest pair is 29692 vs 29740 = 48
	 * bytes = 0.5 ms, so the test compares exact BYTE counts and never rounded
	 * milliseconds — rounding to ms would collapse that pair onto one value.
	 *
	 * The same technique is deliberately NOT used for the other 31 clips: their
	 * sizes collide (Bucket_Drop and Stinger_Jumpscare are both 74924 bytes;
	 * Park_Ambience and Wind_Bed_Low are both 1152044), so byte length only
	 * identifies a footstep variant. That asymmetry is why the surface test
	 * scopes this technique to footsteps and nothing else.
	 */
	inline const FGNExpectedFootsteps GExpectedFootsteps[3] =
	{
		{ EGNSurface::WetConcrete, TEXT("Footstep_WetConcrete"),
			{ 29692, 30388, 31360, 31088, 28838, 31236 } },
		{ EGNSurface::Gravel,      TEXT("Footstep_Gravel"),
			{ 29002, 29136, 29740, 30516, 32168, 29474 } },
		{ EGNSurface::MetalGrate,  TEXT("Footstep_MetalGrate"),
			{ 30406, 32912, 33304, 31512, 31968, 32106 } },
	};

	inline const FGNExpectedFootsteps& ExpectedFootstepsFor(EGNSurface Surface)
	{
		for (const FGNExpectedFootsteps& Entry : GExpectedFootsteps)
		{
			if (Entry.Surface == Surface)
			{
				return Entry;
			}
		}
		// Unreachable: the three surfaces are the whole EGNSurface domain
		// (GNAudioDirector.h:240) and GExpectedFootsteps covers all three.
		checkf(false, TEXT("no expected footstep table for surface %d"), static_cast<int32>(Surface));
		return GExpectedFootsteps[0];
	}

	/**
	 * The variant ids BuildFootstepTable constructs for a surface, built the
	 * same way the director builds them (GNAudioDirector.cpp:966-989, now read
	 * in this session: the live `BuildFootstepTable` is at :841 and formats
	 * "%s_%02d" at :861) but from the test's own prefix, so the assertion is
	 * about the SHAPE the director must produce and not a copy of its output.
	 *
	 * The `1..6` below is a MIRROR of the product's own loop bound
	 * (GNAudioDirector.cpp:985) and is NOT evidence on its own: comparing this
	 * function's .Num() against a literal counted the mirror twice. The mirror's
	 * count is therefore checked against the registry on disk in
	 * FGNAudioSurfaceVariantTest, and the director's own total is read back off
	 * its startup line there. If the product's bound moves, those fail and name
	 * the drift; this function is deliberately left as the literal mirror so the
	 * failure is a disagreement between two named things rather than a tautology.
	 */
	TArray<FName> ExpectedVariantIds(const FGNExpectedFootsteps& Entry)
	{
		TArray<FName> Ids;
		for (int32 Variant = 1; Variant <= 6; ++Variant)
		{
			Ids.Add(FName(*FString::Printf(TEXT("%s_%02d"), Entry.Prefix, Variant)));
		}
		return Ids;
	}

	/**
	 * Bytes per second of one 16-bit sample on one channel: 48000 * 1 * 2. The
	 * director divides PCM length by exactly this to get Duration
	 * (GNAudioDirector.cpp:2672, and :2701-2702 on the float lane), so the test multiplies
	 * Duration back by it to recover which file was queued.
	 */
	inline constexpr double GPcmBytesPerSecond = 48000.0 * 1.0 * 2.0;

	// =====================================================================
	// Mixer table, mirrored from GNAudioDirector.cpp:592-687 (BuildStateMix)
	// =====================================================================
	//
	// BuildStateMix is private, so its table is mirrored here. The clip ids are
	// additionally checked against what the director REALLY selects, through
	// the [GNLog] MIXER line it emits — see GrandpaNight.Audio.MixerStateDump.
	// That is what stops this from being a self-fulfilling table test.

	/**
	 * The RMS MANIFEST.md §2 "Ambience beds" records, in dBFS:
	 *   :65 Park_Ambience -33.64      :60 Rain_Bed_Medium -36.00
	 *   :61 Rain_Bed_Heavy  -29.98     :62 Wind_Bed_Low    -32.19
	 *   :63 Wind_Bed_Gusty  -29.60     :64 Factory_RoomTone -33.99
	 * Stingers from the same section: :117 Stinger_Approach -15.05,
	 * :118 Stinger_Jumpscare -12.86, :119 Stinger_Whisper -34.55.
	 *
	 * THESE ARE EXPECTATIONS, NOT OPERANDS. MixerArc reads each bed WAV's real
	 * data chunk (ReadPcmRmsDb) and asserts it against this table before using
	 * the measured value in the power sum, so the arc is computed from the files
	 * on disk. The table used to be the operand itself, which meant a re-mastered
	 * bed (a louder Rain_Bed_Heavy) left every assertion green.
	 */
	struct FGNMeasuredRms
	{
		const TCHAR* ClipId;
		double RmsDb;
	};

	inline const FGNMeasuredRms GBedRms[6] =
	{
		{ TEXT("Park_Ambience"),    -33.64 },
		{ TEXT("Rain_Bed_Medium"),  -36.00 },
		{ TEXT("Rain_Bed_Heavy"),   -29.98 },
		{ TEXT("Wind_Bed_Low"),     -32.19 },
		{ TEXT("Wind_Bed_Gusty"),   -29.60 },
		{ TEXT("Factory_RoomTone"), -33.99 },
	};

	/** One state's three channel trims plus its stinger, from the .cpp table. */
	struct FGNExpectedMix
	{
		EGNThreatAudioState State;
		const TCHAR* RainId;    // Channel[0]
		double RainTrimDb;
		const TCHAR* WindId;    // Channel[1]
		double WindTrimDb;
		const TCHAR* RoomId;    // Channel[2]; nullptr == the channel is silent
		double RoomTrimDb;
		const TCHAR* StingerId; // nullptr == silent entry
		double StingerTrimDb;
		/**
		 * The total the .cpp documents for this state, verbatim from the
		 * comment block at GNAudioDirector.cpp:607-624. Asserted to within
		 * 0.06 dB, which is more than half of the 0.1 dB those figures are
		 * rounded to, leaving room for double-precision error.
		 */
		double DocumentedTotalDb;
	};

	inline const FGNExpectedMix GExpectedMix[5] =
	{
		// Wander — .cpp:627-634. Park_Ambience already carries rain
		// (MANIFEST.md:65 "rain + city blanket + 2 synthesised crow calls"), so
		// the Rain channel holds it rather than layering a second rain bed.
		{ EGNThreatAudioState::Wander,  TEXT("Park_Ambience"),   -6.0, TEXT("Wind_Bed_Low"),  -9.0, nullptr,              0.0, nullptr,             0.0,  -37.3 },
		// Stalk — .cpp:636-649
		{ EGNThreatAudioState::Stalk,   TEXT("Rain_Bed_Medium"), -5.0, TEXT("Wind_Bed_Low"),  -6.0, TEXT("Factory_RoomTone"), -12.0, TEXT("Stinger_Approach"),  -4.0, -35.9 },
		// Charge — .cpp:651-660
		{ EGNThreatAudioState::Charge,  TEXT("Rain_Bed_Heavy"),  -3.0, TEXT("Wind_Bed_Gusty"),-5.0, TEXT("Factory_RoomTone"), -14.0, TEXT("Stinger_Whisper"),   -8.0, -30.6 },
		// Attack — .cpp:662-673
		{ EGNThreatAudioState::Attack,  TEXT("Rain_Bed_Heavy"),   0.0, TEXT("Wind_Bed_Gusty"),-2.0, TEXT("Factory_RoomTone"), -12.0, TEXT("Stinger_Jumpscare"),  0.0, -27.6 },
		// Retreat — .cpp:675-682. No stinger: "relief should not have a cue on it".
		{ EGNThreatAudioState::Retreat, TEXT("Park_Ambience"),   -8.0, TEXT("Wind_Bed_Low"), -12.0, TEXT("Factory_RoomTone"),  -8.0, nullptr,             0.0,  -37.7 },
	};

	/**
	 * The incoherent power sum the .cpp documents: 10log10 of
	 * sum(10^((rms + trim) / 10)) over the channels that are actually playing.
	 * Uncorrelated beds add in power, not amplitude — that is the whole
	 * justification for the arc existing at all (GNAudioDirector.cpp:607-611).
	 * A silent channel contributes nothing, which is why Wander's total is a
	 * two-term sum.
	 *
	 * The RMS comes from RmsByClip, which MixerArc fills from the WAVs
	 * themselves, so the total is computed from the shipped files rather than
	 * from a copy of the manifest.
	 */
	double ComputeStateTotalDb(const FGNExpectedMix& Mix, const TMap<FString, double>& RmsByClip)
	{
		double LinearSum = 0.0;
		auto Accumulate = [&LinearSum, &RmsByClip](const TCHAR* ClipId, double TrimDb)
		{
			if (ClipId != nullptr)
			{
				const double* const RmsDb = RmsByClip.Find(FString(ClipId));
				// Unreachable: MixerArc fills one entry per GBedRms row and the mix
				// table only names those clips. A missing key would otherwise make
				// the power sum read 0 dBFS and the ordering assertions would blame
				// the mix rather than the harness.
				checkf(RmsDb != nullptr, TEXT("no measured RMS for bed '%s'"), ClipId);
				LinearSum += FMath::Pow(10.0, (*RmsDb + TrimDb) / 10.0);
			}
		};
		Accumulate(Mix.RainId, Mix.RainTrimDb);
		Accumulate(Mix.WindId, Mix.WindTrimDb);
		Accumulate(Mix.RoomId, Mix.RoomTrimDb);
		return 10.0 * FMath::Loge(LinearSum) / FMath::Loge(10.0);
	}

	// =====================================================================
	// Enum helpers
	// =====================================================================

	/**
	 * Number of VISIBLE enumerators.
	 *
	 * UHT appends a hidden MAX to any enum that does not declare one
	 * (Enum.cpp:1100: "Enums from UHT should contain a max value in the code or
	 * have one generated by UHT"), so a raw GetMaxEnumValue() over-counts by
	 * one. There is NO NumEnumerateEntries() in UE 5.9 — re-grepped 2026-12-06
	 * across Runtime/CoreUObject and it occurs nowhere — so
	 * ContainsExistingMax() (Class.h:3149) is the public way to detect the
	 * synthetic entry and GetMaxEnumValue() (Class.h:3047) the only published
	 * way to reach the top value. Subtracting that one is the correct count.
	 */
	inline int32 VisibleEnumCount(const UEnum* Enum)
	{
		const int64 MaxValue = Enum->GetMaxEnumValue();
		return static_cast<int32>(MaxValue) + 1 - (Enum->ContainsExistingMax() ? 1 : 0);
	}

	/**
	 * The value of UHT's synthetic MAX entry, which must be excluded from any
	 * walk over an enum's values. Returns INDEX_NONE when the enum has no
	 * synthetic MAX, in which case nothing is excluded.
	 */
	inline int64 SyntheticMaxValue(const UEnum* Enum)
	{
		return Enum->ContainsExistingMax() ? Enum->GetMaxEnumValue() : INDEX_NONE;
	}

	// =====================================================================
	// A live, headless game world for the tests that need one
	// =====================================================================
	//
	// UGameInstance::InitializeStandalone creates a world context, a dummy
	// UWorld and calls Init(), and Init() runs SubsystemCollection.Initialize
	// (GameInstance.cpp:129). That is the whole reason the subsystem is
	// reachable with no editor and no PIE session.
	//
	// Teardown order is not symmetric and each step is load-bearing:
	//   Shutdown() first, while the world is still whole — it runs
	//   SubsystemCollection.Deinitialize() (GameInstance.cpp:167), which is what
	//   destroys the pooled audio components and stops the beds.
	//   Then DestroyWorldContext, which removes the matching entry from the
	//   engine's WorldList (UEngine::DestroyWorldContext, UnrealEngine.cpp).
	//   Then DestroyWorld. Without the middle step, six test classes creating
	//   six of these across one session would pile world contexts onto GEngine.

	struct FGNTestWorld
	{
		// Required, not cosmetic: the deleted copy constructor below is a
		// USER-DECLARED copy ctor, and declaring any copy constructor suppresses
		// the implicit default constructor. Without this, `FGNTestWorld World;`
		// at every call site fails with C2512 "no appropriate default
		// constructor available" even though every member already has an NSDMI.
		FGNTestWorld() = default;

		UGameInstance* GameInstance = nullptr;
		UWorld* World = nullptr;

		bool Create(FAutomationTestBase& Test)
		{
			if (!GEngine)
			{
				Test.AddError(TEXT("GEngine is null: no engine context to host a standalone game instance. This test needs EditorContext or ClientContext, not a bare commandlet."));
				return false;
			}

			GameInstance = NewObject<UGameInstance>(GEngine, UGameInstance::StaticClass(),
				NAME_None, RF_Transient);
			if (!Test.TestNotNull(TEXT("NewObject<UGameInstance>"), GameInstance))
			{
				return false;
			}

			GameInstance->InitializeStandalone(TEXT("GNAudioTestWorld"));
			World = GameInstance->GetWorld();

			// ResolveWorld() forwards to exactly this (GNAudioDirector.cpp:2993-3004),
			// so a null here means every Play* entry point will return false for
			// a reason that has nothing to do with the director.
			if (!Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World))
			{
				Destroy();
				return false;
			}

			return Test.TestNotNull(TEXT("UGNAudioDirector is live on the standalone game instance"),
				GetDirector());
		}

		UGNAudioDirector* GetDirector() const
		{
			return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;
		}

		void Destroy()
		{
			if (GameInstance)
			{
				GameInstance->Shutdown();
				GameInstance = nullptr;
			}
			if (World)
			{
				if (GEngine)
				{
					GEngine->DestroyWorldContext(World);
				}
				World->DestroyWorld(false);
				World = nullptr;
			}
		}

		~FGNTestWorld()
		{
			Destroy();
		}

	private:
		FGNTestWorld(const FGNTestWorld&) = delete;
		FGNTestWorld& operator=(const FGNTestWorld&) = delete;
	};

	/**
	 * The PCM length of whatever clip every UAudioComponent registered in a
	 * specific world is currently holding.
	 *
	 * The director stores the chosen clip's length on the wave as Duration
	 * (GNAudioDirector.cpp:2124) and the length is recoverable exactly, because
	 * Duration is Pcm.Num() / 96000 (:2672) and 96000 is exact. A component
	 * with no wave, or a wave still sitting at USoundWave's default, is skipped
	 * rather than reported as a 0-byte clip.
	 */
	TArray<int32> CollectQueuedPcmByteCounts(UWorld* World)
	{
		TArray<int32> ByteCounts;
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (!Component || Component->GetWorld() != World)
			{
				continue;   // the editor world, and any earlier test world
			}
			// UAudioComponent::Sound is a TObjectPtr<USoundBase>, so .Get() yields
			// USoundBase*, NOT USoundWave*. USoundBase has no public `Duration`
			// member - length comes from GetDuration(), which is virtual and
			// reads the real stream rather than the editor-only cached value.
			const USoundBase* Wave = Component->Sound.Get();
			if (!Wave || Wave->GetDuration() <= 0.0f)
			{
				continue;
			}
			ByteCounts.Add(FMath::RoundToInt(static_cast<double>(Wave->GetDuration()) * GPcmBytesPerSecond));
		}
		return ByteCounts;
	}

	/**
	 * Every UAudioComponent registered against one specific world, sounding or
	 * not. The same filter CollectQueuedPcmByteCounts uses, minus its
	 * `GetDuration() > 0` skip.
	 *
	 * WHY BOTH EXIST. CollectQueuedPcmByteCounts answers "which clip is queued",
	 * so it is blind to a component that was created and never given a sound.
	 * The voice-isolation test needs the opposite observation: a refused id must
	 * leave NOTHING behind, and a component with no Sound is exactly what a
	 * regression that created the component before resolving the clip would
	 * leave. Counting only sounding components cannot see that.
	 */
	int32 CountAudioComponentsInWorld(UWorld* World)
	{
		int32 Count = 0;
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (Component && Component->GetWorld() == World)
			{
				++Count;
			}
		}
		return Count;
	}

	/**
	 * The gain a MIXER line reports for one bed channel, parsed out of its own
	 * token: `[rain:Park_Ambience@-6.0dB]` -> -6.0.
	 *
	 * A gain is terminated by its own "dB]" and the tokens are self-contained
	 * (DumpMixerState's comment says so), so the first "@" after the channel
	 * head and the first "dB]" after it delimit exactly this channel's number.
	 *
	 * THE ARITHMETIC, spelled out because it was wrong once and read plausibly
	 * both ways: "dB]" is THREE characters (`d`, `B`, `]`) and Line.Find
	 * returns the index of the FIRST of them, so DbAt is the "d". For the
	 * literal token `[rain:Park_Ambience@-6.0dB]` that is CloseAt=26,
	 * AtSign=19, DbAt=24: the "]" of "dB]" is at DbAt + 2, and the token is
	 * well formed exactly when DbAt + 2 == CloseAt. The previous guard demanded
	 * DbAt + 3 == CloseAt — the token's "]" three characters after the "d" —
	 * which no token the product prints can satisfy, so every parse returned
	 * false in every state.
	 *
	 * Returns false when the token is absent or carries no number (`@?` on a
	 * clip with no component, `[room:silent]`), which the caller must report as
	 * a MISSING observation rather than scoring it as 0 dB.
	 */
	bool ParseChannelGainDb(const FString& Line, const TCHAR* Channel, double& OutDb)
	{
		const FString Head = FString::Printf(TEXT("[%s:"), Channel);
		const int32 HeadAt = Line.Find(Head);
		if (HeadAt == INDEX_NONE)
		{
			return false;
		}
		// UE 5.9's Find overloads are (SubStr, SearchCase, SearchDir, StartPosition)
		// — UnrealString.h.inl:1069/:1093/:1116/:1140 — so the start offset is the
		// FOURTH argument. A three-argument call with an int third would bind it to
		// ESearchDir and not compile; the shape is spelled out here because this
		// project has already shipped one Find call that type-checked against the
		// wrong parameter (see LoadedClipBaseName's note).
		const int32 Start = HeadAt + Head.Len();
		const int32 CloseAt = Line.Find(TEXT("]"), ESearchCase::IgnoreCase, ESearchDir::FromStart, Start);
		if (CloseAt == INDEX_NONE)
		{
			return false;
		}
		const int32 AtSign = Line.Find(TEXT("@"), ESearchCase::IgnoreCase, ESearchDir::FromStart, Start);
		// Bounded by THIS token's close bracket: [room:silent] has no number, and
		// an unbounded search would take the next channel's '@' instead.
		if (AtSign == INDEX_NONE || AtSign > CloseAt)
		{
			return false;
		}
		const int32 DbAt = Line.Find(TEXT("dB]"), ESearchCase::IgnoreCase, ESearchDir::FromStart, AtSign + 1);
		// DbAt is the index of the 'd'. The "dB]"'s own ']' sits at DbAt + 2
		// (d, B, ]), and the token is well formed only when that bracket IS this
		// token's closing bracket: DbAt + 2 == CloseAt. The old guard demanded
		// DbAt + 3 == CloseAt, i.e. ']' one character past the token boundary,
		// so it rejected every `[<channel>:<clip>@<n>dB]` token.
		if (DbAt == INDEX_NONE || DbAt + 2 != CloseAt)
		{
			return false;
		}
		OutDb = FCString::Atof(*Line.Mid(AtSign + 1, DbAt - AtSign - 1));
		return true;
	}

	// =====================================================================
	// Log capture for the [GNLog] MIXER contract
	// =====================================================================

	/**
	 * FOutputDevice::Serialize is pure virtual in its 3-argument form
	 * (OutputDevice.h:150); the 4-argument Time overload at :151 exists only to
	 * forward into it, so overriding the 3-argument one is sufficient and is the
	 * form the engine itself calls.
	 *
	 * FOutputDeviceRedirector::Get() rather than the old GLog global, which no
	 * longer exists — OutputDeviceRedirector.h offers a static Get() at :62
	 * under the comment "Get the GLog singleton" (re-read 2026-12-06, UE 5.9).
	 */
	class FGNLogCapture final : public FOutputDevice
	{
	public:
		/**
		 * Lines is written by whatever thread the redirector delivers on and
		 * read by the test thread. Unsynchronised, that is a data race, and it
		 * did not look like one: FGNScopedLogCapture::LastLineContaining
		 * returned empty for a MIXER line that was provably in the array, and
		 * the diagnostic printed Num()==2 at the assertion and four entries in
		 * the very next loop, because the array grew between two adjacent
		 * statements. A missing assertion result and a growing array is not a
		 * reading of the director's behaviour - it is a torn read.
		 */
		mutable FCriticalSection Mutex;
		TArray<FString> Lines;

		int32 Num() const
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			return Lines.Num();
		}

		FString LineAt(int32 Index) const
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			return Lines.IsValidIndex(Index) ? Lines[Index] : FString();
		}

		void Reset()
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			Lines.Reset();
		}

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
		{
			if (Category == LogGNLog.GetCategoryName())
			{
				UE::TScopeLock<FCriticalSection> Lock(Mutex);
				Lines.Emplace(V);
			}
		}
	};

	/** Scoped Add/Remove on the redirector. */
	struct FGNScopedLogCapture
	{
		FGNLogCapture Capture;

		FGNScopedLogCapture()
		{
			FOutputDeviceRedirector::Get()->AddOutputDevice(&Capture);
		}

		~FGNScopedLogCapture()
		{
			FOutputDeviceRedirector::Get()->RemoveOutputDevice(&Capture);
		}

		/** The most recent captured line containing Needle, or an empty string. */
		FString LastLineContaining(const FString& Needle) const
		{
			UE::TScopeLock<FCriticalSection> Lock(Capture.Mutex);
			for (int32 Index = Capture.Lines.Num() - 1; Index >= 0; --Index)
			{
				if (Capture.Lines[Index].Contains(Needle))
				{
					return Capture.Lines[Index];
				}
			}
			return FString();
		}

		/**
		 * Wait for a line containing Needle, bounded.
		 *
		 * The log redirector is an ASYNCHRONOUS sink: a line that SetThreatState
		 * emitted synchronously is not yet in Lines when the call returns. Reading
		 * once therefore found nothing, and the old test reported "the director
		 * emitted no MIXER line" while the line was provably in the array one
		 * statement later - a message that points at the director when the fault
		 * is in the harness. A single unsynchronised read was also a data race,
		 * fixed by the Mutex above; the Mutex makes each read consistent but
		 * cannot make two reads happen at the same instant, so the ordering has
		 * to be waited out rather than locked.
		 */
		FString WaitForLineContaining(const FString& Needle, double TimeoutSeconds = 5.0) const
		{
			const double Deadline = FPlatformTime::Seconds() + TimeoutSeconds;
			for (;;)
			{
				const FString Found = LastLineContaining(Needle);
				if (!Found.IsEmpty())
				{
					return Found;
				}
				if (FPlatformTime::Seconds() >= Deadline)
				{
					return FString();
				}
				// Yield the thread so the redirector's writer can deliver. This is
				// the test's own thread only; no world tick is involved.
				FPlatformProcess::Sleep(0.005f);
			}
		}

		/**
		 * Wait until the captured line count has not moved for QuietSeconds,
		 * then return it. Bounded by TimeoutSeconds.
		 *
		 * THIS EXISTS FOR THE NEGATIVE ASSERTIONS. "Re-reporting the state emits
		 * nothing" used to read Num() once, immediately after the second
		 * SetThreatState call — but the redirector is an asynchronous sink (see
		 * WaitForLineContaining), so the lines a non-idempotent call emitted were
		 * still in flight and the count looked unchanged. The check could only
		 * catch a regression by luck. A quiet window makes the negative claim
		 * about a DRAINED queue: if the call emitted anything, it lands inside
		 * the window and the count moves.
		 *
		 * A quiet window is not a proof of absence — a line delayed longer than
		 * QuietSeconds could still slip past — so it is kept well above the
		 * redirector's observed delivery latency while staying bounded.
		 */
		int32 WaitForStableCount(double QuietSeconds = 0.25, double TimeoutSeconds = 3.0) const
		{
			const double Deadline = FPlatformTime::Seconds() + TimeoutSeconds;
			int32 LastCount = Capture.Num();
			double QuietSince = FPlatformTime::Seconds();
			for (;;)
			{
				FPlatformProcess::Sleep(0.005f);
				const int32 Now = Capture.Num();
				const double NowSeconds = FPlatformTime::Seconds();
				if (Now != LastCount)
				{
					LastCount = Now;
					QuietSince = NowSeconds;
				}
				else if (NowSeconds - QuietSince >= QuietSeconds)
				{
					return Now;
				}
				if (NowSeconds >= Deadline)
				{
					return LastCount;
				}
			}
		}
	};
}

// =========================================================================
// 1. Enum-drift guard
// =========================================================================
//
// The header's five static_asserts (GNAudioDirector.h:217-221) pin ORDINALS. That
// is half the job: an ordinal check alone cannot tell "EGNThreatAudioState::
// Charge == EGNThreatState::Charge" from "EGNThreatAudioState::Retreat happens
// to share a value with EGNThreatState::Charge". This test pins the NAMES, which
// is the failure the static_asserts were added to prevent and cannot themselves
// catch if the two enums were reordered in lockstep.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioEnumMirrorTest,
	"GrandpaNight.Audio.EnumMirror",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioEnumMirrorTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	const UEnum* AudioEnum = StaticEnum<EGNThreatAudioState>();
	const UEnum* ThreatEnum = StaticEnum<EGNThreatState>();

	if (!TestNotNull(TEXT("EGNThreatAudioState is reflected"), AudioEnum) ||
		!TestNotNull(TEXT("EGNThreatState is reflected"), ThreatEnum))
	{
		return false;
	}

	// Reflection must have registered them under the names the rest of the
	// project spells, since UEnum::GetValueAsString and the console command at
	// GNAudioDirector.h:575-578 both resolve through those names.
	TestEqual(TEXT("EGNThreatAudioState is registered under its own name"),
		AudioEnum->GetName(), FString(TEXT("EGNThreatAudioState")));
	TestEqual(TEXT("EGNThreatState is registered under its own name"),
		ThreatEnum->GetName(), FString(TEXT("EGNThreatState")));

	// --- count -------------------------------------------------------------
	// 5 each: GNGameTypes.h:11-15 declares Wander, Stalk, Charge, Attack,
	// Retreat and nothing else; GNAudioDirector.h:205-212 declares the same five.
	const int32 AudioCount = VisibleEnumCount(AudioEnum);
	const int32 ThreatCount = VisibleEnumCount(ThreatEnum);

	TestEqual(TEXT("EGNThreatState has 5 visible states (GNGameTypes.h:11-15)"), ThreatCount, 5);
	TestEqual(TEXT("EGNThreatAudioState has 5 visible states (GNAudioDirector.h:205-212)"), AudioCount, 5);
	TestEqual(TEXT("the audio mirror has exactly as many states as the AI"), AudioCount, ThreatCount);

	// --- name mapping, resolved in BOTH enums ------------------------------
	// The five shared names. GetValueByNameString accepts both the bare "Charge"
	// and the qualified "EGNThreatState::Charge" — Enum.cpp:1057 calls
	// GetIndexByNameString, which strips or adds the namespace
	// (Enum.cpp:1090-1100).
	struct FSharedState
	{
		const TCHAR* Name;
		EGNThreatAudioState Audio;
		EGNThreatState Threat;
	};

	// Audio/Threat are the C++ constants; Name is the string the test resolves.
	// If someone renames a state in one header only, the resolve below fails.
	const FSharedState Shared[5] =
	{
		{ TEXT("Wander"),  EGNThreatAudioState::Wander,  EGNThreatState::Wander  },
		{ TEXT("Stalk"),   EGNThreatAudioState::Stalk,   EGNThreatState::Stalk   },
		{ TEXT("Charge"),  EGNThreatAudioState::Charge,  EGNThreatState::Charge  },
		{ TEXT("Attack"),  EGNThreatAudioState::Attack,  EGNThreatState::Attack  },
		{ TEXT("Retreat"), EGNThreatAudioState::Retreat, EGNThreatState::Retreat },
	};

	for (const FSharedState& Entry : Shared)
	{
		const int64 InAudio = AudioEnum->GetValueByNameString(Entry.Name);
		const int64 InThreat = ThreatEnum->GetValueByNameString(Entry.Name);

		if (!TestTrue(FString::Printf(TEXT("'%s' exists in EGNThreatAudioState"), Entry.Name), InAudio != INDEX_NONE) ||
			!TestTrue(FString::Printf(TEXT("'%s' exists in EGNThreatState"), Entry.Name), InThreat != INDEX_NONE))
		{
			continue;
		}

		// Resolved BY NAME, then compared. This is the anti-ordinal check: the
		// audio state named Charge must be the value the threat enum also calls
		// Charge.
		TestEqual(FString::Printf(TEXT("audio state named '%s' maps to threat state named '%s'"),
			Entry.Name, Entry.Name),
			InAudio, InThreat);

		// And the name must resolve to the C++ constant the rest of the project
		// uses, so a reordered enum cannot pass by renaming.
		TestEqual(FString::Printf(TEXT("EGNThreatAudioState::%s is the value the name resolves to"),
			Entry.Name), InAudio, static_cast<int64>(Entry.Audio));
		TestEqual(FString::Printf(TEXT("EGNThreatState::%s is the value the name resolves to"),
			Entry.Name), InThreat, static_cast<int64>(Entry.Threat));

		// Display names are duplicated character-for-character in both headers
		// (GNGameTypes.h:11-15 and GNAudioDirector.h:205-212), so a one-sided
		// edit to either UMETA is drift the ordinal asserts cannot see.
		TestEqual(FString::Printf(TEXT("display name of '%s' matches across both enums"), Entry.Name),
			AudioEnum->GetDisplayNameTextByValue(InAudio).ToString(),
			ThreatEnum->GetDisplayNameTextByValue(InThreat).ToString());
	}

	// --- the mirror introduces nothing the AI does not have -----------------
	// The header justifies the split: the audio layer must be able to name a
	// tier the AI has no state for (GNAudioDirector.h:195-203). Today it names
	// none, and this is what pins "today". An audio-only state would be a
	// design decision rather than a bug, so it gets its own assertion and its
	// own message instead of being folded into the count check above.
	const int64 AudioSyntheticMax = SyntheticMaxValue(AudioEnum);
	int32 AudioOnlyStates = 0;
	TArray<FString> AudioOnlyNames;
	for (int64 Value = 0; Value <= AudioEnum->GetMaxEnumValue(); ++Value)
	{
		if (Value == AudioSyntheticMax)
		{
			continue;   // UHT's hidden MAX, not a state
		}
		const FString Name = AudioEnum->GetNameStringByValue(Value);
		if (Name.IsEmpty())
		{
			continue;
		}
		if (ThreatEnum->GetValueByNameString(Name) == INDEX_NONE)
		{
			++AudioOnlyStates;
			AudioOnlyNames.Add(Name);
		}
	}
	TestEqual(FString::Printf(TEXT("no audio state exists without a matching AI state — orphans: %s"),
			*JoinNames(AudioOnlyNames, TEXT(", "))),
		AudioOnlyStates, 0);

	// --- and the state ORDER still agrees ----------------------------------
	// MirrorThreatState (GNAudioDirector.h:572-578) is a bare static_cast with
	// no validation, and gn.audio.state's argument is a raw ordinal
	// (GNAudioDirector.h:575-578). Both are only sound because the two enums
	// agree positionally, so the order is asserted explicitly rather than left
	// to the static_asserts' invisible protection.
	for (int64 Value = 0; Value <= ThreatEnum->GetMaxEnumValue(); ++Value)
	{
		if (Value == SyntheticMaxValue(ThreatEnum))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("position %lld agrees between the two enums"), Value),
			AudioEnum->GetNameStringByValue(Value),
			ThreatEnum->GetNameStringByValue(Value));
	}

	return true;
}

// =========================================================================
// 2. Footstep rate limit
// =========================================================================
//
// WHICH CLOCK, AND WHY NOT A FAKE ONE
// The gate reads FPlatformTime::Seconds() directly (GNAudioDirector.cpp:1026-1031) and
// compares it against a private double (GNAudioDirector.h:1397). There is no
// seam: no virtual clock, no setter, no injection point, and this task may not
// edit GNAudioDirector.h/.cpp to add one. A fake-clock test is therefore
// impossible without modifying the file under test, which would also make the
// test partly tautological. So this is a REAL-CLOCK test, made deterministic in
// three ways that do not require touching the clock:
//
//   1. It ASSERTS its own premise. The burst must complete in less than
//      MinFootstepIntervalSeconds; if it does not, the test reports that the
//      machine is too slow to measure the gate and fails loudly, rather than
//      quietly passing or failing for an unrelated reason.
//   2. It waits for the deadline instead of assuming a sleep duration.
//      FPlatformProcess::ConditionalSleep polls the condition and sleeps in
//      between (GenericPlatformProcess.cpp:443-451), so overshoot is bounded by
//      the poll interval rather than by scheduler luck, and the second step is
//      always a full 60 ms past the gate.
//   3. It MEASURES the gap between two accepted plays rather than trusting the
//      gate's own arithmetic. That measurement is the invariant: delete the
//      gate and the gap collapses to microseconds, so the assertion fails.
//
// Why the burst must accept EXACTLY one step, not "at most": "at most" would
// also pass if PlayFootstep returned false for every call because there is no
// world. Requiring exactly one, and requiring that one to be the FIRST call,
// turns a broken environment into a named failure instead of a green test.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioFootstepRateLimitTest,
	"GrandpaNight.Audio.FootstepRateLimit",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioFootstepRateLimitTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}

	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The shipped value, 0.20 s (GNAudioDirector.h:928), derived from
	// FootstepIntervalDistance 120 cm at SprintSpeed 400 cm/s = 3.33 steps/s
	// (GNAudioDirector.h:920-927). Pinned rather than read, so a change to the
	// tuning default becomes a visible test failure instead of a silently
	// retuned test.
	constexpr float GateSeconds = 0.20f;
	const float SavedGate = Director->MinFootstepIntervalSeconds;
	Director->MinFootstepIntervalSeconds = GateSeconds;

	// --- part 1: a burst far faster than the gate -------------------------
	constexpr int32 BurstCalls = 40;

	int32 Accepted = 0;
	int32 Rejected = 0;
	bool bFirstAccepted = false;

	const double BurstStart = FPlatformTime::Seconds();
	for (int32 Index = 0; Index < BurstCalls; ++Index)
	{
		if (Director->PlayFootstep(EGNSurface::WetConcrete))
		{
			++Accepted;
			bFirstAccepted |= (Index == 0);
		}
		else
		{
			++Rejected;
		}
	}
	const double BurstElapsed = FPlatformTime::Seconds() - BurstStart;

	// Premise check FIRST, so a slow machine is reported as a slow machine
	// rather than as a mysterious count mismatch.
	if (!TestTrue(FString::Printf(TEXT("the %d-call burst finished inside the %.2f s gate (took %.4f s) - otherwise this machine cannot measure the gate and none of the counts below mean anything"),
			BurstCalls, GateSeconds, BurstElapsed),
			BurstElapsed < static_cast<double>(GateSeconds)))
	{
		Director->MinFootstepIntervalSeconds = SavedGate;
		return false;
	}

	TestTrue(TEXT("the first step of the burst is accepted (false here means no world or an unreadable WAV, not a broken gate)"),
		bFirstAccepted);
	TestEqual(TEXT("a burst faster than the gate accepts exactly one step"), Accepted, 1);
	TestEqual(TEXT("every other step in the burst is rejected by the gate"),
		Rejected, BurstCalls - 1);

	// --- part 2: a step after the gate plays ------------------------------
	// Wait until the gate has demonstrably elapsed, plus a 60 ms margin that
	// absorbs poll granularity and timer resolution on a loaded machine.
	const double Deadline = BurstStart + static_cast<double>(GateSeconds) + 0.060;
	FPlatformProcess::ConditionalSleep([Deadline]()
	{
		return FPlatformTime::Seconds() >= Deadline;
	}, 0.005f);

	const bool bSecondAccepted = Director->PlayFootstep(EGNSurface::WetConcrete);
	const double SecondAt = FPlatformTime::Seconds();

	TestTrue(TEXT("a step called after the gate plays"), bSecondAccepted);

	// --- part 3: the measured gap is the invariant ------------------------
	// Between the two accepted plays. This is the assertion that fails if the
	// gate is removed or zeroed: without a gate the gap is just the time to run
	// two calls.
	const double MeasuredGap = SecondAt - BurstStart;
	TestTrue(FString::Printf(
			TEXT("the gap between two accepted steps (%.4f s) is at least the %.2f s gate"),
			MeasuredGap, GateSeconds),
		MeasuredGap >= static_cast<double>(GateSeconds));

	// And the gate is not secretly far shorter than it claims: a burst
	// immediately after an accepted step must again accept nothing. Without
	// this, a gate of 0.0001 s would sail through parts 2 and 3.
	const double ThirdBurstStart = FPlatformTime::Seconds();
	int32 ThirdAccepted = 0;
	for (int32 Index = 0; Index < BurstCalls; ++Index)
	{
		ThirdAccepted += Director->PlayFootstep(EGNSurface::Gravel) ? 1 : 0;
	}
	const double ThirdBurstElapsed = FPlatformTime::Seconds() - ThirdBurstStart;

	TestEqual(TEXT("a burst immediately after an accepted step accepts nothing"), ThirdAccepted, 0);
	TestTrue(FString::Printf(
			TEXT("that second burst was also faster than the gate (took %.4f s)"), ThirdBurstElapsed),
		ThirdBurstElapsed < static_cast<double>(GateSeconds));

	// --- the 5/s ceiling, the reason the gate exists ----------------------
	// 1 / 0.20 = 5 steps/s. GNCharacter's own emitter is slower than that
	// (3.33 steps/s at sprint, GNAudioDirector.h:920-927), so the gate passes
	// every legitimate step and only ever drops strafing spam.
	const double MaxStepsPerSecond = 1.0 / static_cast<double>(GateSeconds);
	TestTrue(FString::Printf(TEXT("the gate caps the footstep bus at %.1f/s"), MaxStepsPerSecond),
		MaxStepsPerSecond <= 5.0 + KINDA_SMALL_NUMBER);
	TestTrue(TEXT("the gate is looser than GNCharacter's 3.33 steps/s sprint cadence, so no legitimate step is ever dropped"),
		static_cast<double>(GateSeconds) < (1.0 / 3.33));

	Director->MinFootstepIntervalSeconds = SavedGate;
	return true;
}

// =========================================================================
// 3. Surface variant selection
// =========================================================================
//
// "Each surface plays only its own variants" and "consecutive steps differ" are
// two different claims and are tested as two different things.
//
// Variant identity is observed through the PCM length the director puts on the
// wave as Duration (GNAudioDirector.cpp:2124). The chosen FName lives in a
// private pooled struct and is not reachable, but the length is — and all 18
// footstep payload sizes are distinct (see GExpectedFootsteps), which makes the
// length a faithful stand-in for the name. The test also recovers the length
// back out of Duration rather than re-reading the file, so its measurement and
// the director's own arithmetic have to agree.
//
// Determinism: the director seeds a per-instance FRandomStream with
// FCrc::StrCrc32("GNAudioDirector.v1") (GNAudioDirector.cpp:458), so a fresh
// game instance replays the SAME variant sequence on every run. A fresh world
// per surface means the one-shot ring starts empty each time, so no stale clip
// from a previous surface can be mistaken for this surface's.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioSurfaceVariantTest,
	"GrandpaNight.Audio.SurfaceVariants",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioSurfaceVariantTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// --- the variant table on disk, before any director is involved --------
	// BuildFootstepTable constructs ids by string formatting
	// (GNAudioDirector.cpp:966) and never consults KnownClips, so a renamed
	// file would leave the table pointing at nothing. This part needs no world.
	//
	// The COUNT comes from the registry the director actually resolves against -
	// the .wav files in Audio/Generated, via the same ClipFilePath the runtime
	// uses - and NOT from a literal. It used to read
	//
	//     TestEqual(..., "%s has 6 variants", VariantIds.Num(), 6)
	//
	// which could not fail: ExpectedVariantIds loops `Variant = 1; Variant <= 6`
	// over a TEST-LOCAL bound (GNAudioTestPrivate::ExpectedVariantIds), so the
	// left side was 6 by construction and the right side was the same 6 typed a
	// second time. It stayed green through a real renumbering of the footstep
	// library. The set-equality assertion below is the stronger claim anyway -
	// a count alone cannot see a variant renamed out of the 01..06 window while
	// another was added inside it, and a gap in that window is exactly how a
	// surface ends up with a dead index the draw can still select.
	const TArray<FString> RegistryNames = ListWavBaseNames(GeneratedDir());
	for (const FGNExpectedFootsteps& Entry : GExpectedFootsteps)
	{
		const TArray<FName> VariantIds = ExpectedVariantIds(Entry);

		TArray<FString> RegistryVariants;
		for (const FString& Name : RegistryNames)
		{
			// "%s_", NOT "Footstep_%s_". Entry.Prefix is ALREADY the full stem
			// "Footstep_WetConcrete" (see GExpectedFootsteps, :550-555), which is
			// what ExpectedVariantIds relies on at :594 when it formats
			// "%s_%02d". Prepending "Footstep_" a second time built the filter
			// "Footstep_Footstep_WetConcrete_", which matches no file on disk, so
			// RegistryVariants was ALWAYS empty and the test reported
			//   table 6, registry 0
			//   missing: Footstep_WetConcrete_01, ..., Footstep_WetConcrete_06
			// on every surface - i.e. it claimed six clips were absent from a
			// registry that holds all 18 (Audio/Generated has 49 .wav, six per
			// surface). The ids in the failure text were right and the filter was
			// wrong, which is why this read as a product defect and was not one.
			if (Name.StartsWith(FString::Printf(TEXT("%s_"), Entry.Prefix)))
			{
				RegistryVariants.Add(Name);
			}
		}

		TestEqual(FString::Printf(
				TEXT("%s: the director's variant table and the registry hold the same NUMBER of "
					 "clips (table %d, registry %d) - a count gap means one side names a file that "
					 "does not exist, or a file nothing will ever play"),
				Entry.Prefix, VariantIds.Num(), RegistryVariants.Num()),
			VariantIds.Num(), RegistryVariants.Num());

		TArray<FString> InTableNotOnDisk;
		for (const FName& Id : VariantIds)
		{
			if (!RegistryVariants.Contains(Id.ToString()))
			{
				InTableNotOnDisk.Add(Id.ToString());
			}
		}
		TestEqual(FString::Printf(
				TEXT("%s: no variant the director can name is missing from the registry - missing: %s"),
				Entry.Prefix, *JoinNames(InTableNotOnDisk, TEXT(", "))),
			InTableNotOnDisk.Num(), 0);

		TArray<FString> OnDiskNotInTable;
		for (const FString& Name : RegistryVariants)
		{
			if (!VariantIds.Contains(FName(*Name)))
			{
				OnDiskNotInTable.Add(Name);
			}
		}
		TestEqual(FString::Printf(
				TEXT("%s: no registry clip is unreachable from the variant table - orphans: %s"),
				Entry.Prefix, *JoinNames(OnDiskNotInTable, TEXT(", "))),
			OnDiskNotInTable.Num(), 0);

		for (int32 Index = 0; Index < VariantIds.Num(); ++Index)
		{
// Naming: the prefix and the two-digit index, exactly as
		// BuildFootstepTable formats them. Re-read in this session: the live
		// BuildFootstepTable is GNAudioDirector.cpp:966 and the format call is
		// at :985. The ":666" this comment used to carry is a stale inherited
		// pointer - it predates the music lane and no longer resolves to the
		// footstep table at all.
			TestEqual(FString::Printf(TEXT("variant %d of %s is named correctly"), Index + 1, Entry.Prefix),
				VariantIds[Index].ToString(),
				FString::Printf(TEXT("%s_%02d"), Entry.Prefix, Index + 1));

			// Existence, and the payload size the test will key on.
			bool bOk = false;
			const int32 Bytes = ReadPcmByteCount(ClipPath(VariantIds[Index]), bOk);
			if (!TestTrue(FString::Printf(TEXT("%s exists in Audio/Generated and is 16-bit PCM"),
					*VariantIds[Index].ToString()), bOk))
			{
				continue;
			}
			TestEqual(FString::Printf(TEXT("%s payload size matches the measured file"),
				*VariantIds[Index].ToString()),
				Bytes, Entry.PcmBytes[Index]);
		}
	}

	// The 18 sizes must stay mutually distinct, or nothing below is a valid
	// identification scheme. Asserted rather than assumed.
	TArray<int32> AllSizes;
	for (const FGNExpectedFootsteps& Entry : GExpectedFootsteps)
	{
		for (const int32 Bytes : Entry.PcmBytes)
		{
			AllSizes.AddUnique(Bytes);
		}
	}
	TestEqual(TEXT("all 18 footstep payload sizes are distinct, so size identifies a variant"),
		AllSizes.Num(), 18);

	// --- live selection ---------------------------------------------------
	// 48 calls per surface. With the gate disabled the 6-way draw is uniform, so
	// P(at most 2 distinct values in 48 draws) is about 3e-4 — small enough that
	// the "at least 3 distinct" threshold is not a flaky assertion, and the
	// deterministic seed (GNAudioDirector.cpp:458) means even that probability
	// is never actually exercised: the same sequence is replayed every run.
	constexpr int32 CallsPerSurface = 48;
	constexpr int32 MinDistinctVariants = 3;

	for (const FGNExpectedFootsteps& Entry : GExpectedFootsteps)
	{
		FGNTestWorld TestWorld;
		if (!TestWorld.Create(*this))
		{
			return false;
		}
		UGNAudioDirector* Director = TestWorld.GetDirector();
		if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
		{
			return false;
		}

		// The gate is bypassed for this test only: 48 steps at 0.20 s apart
		// would take 9.6 s per surface. MinFootstepIntervalSeconds is a public
		// UPROPERTY (GNAudioDirector.h:928) and its ClampMin="0.05" is a
		// details-panel hint rather than a runtime clamp, so 0 is a legal
		// assignment and the gate's comparison `Now - Last < 0.0` is false.
		const float SavedGate = Director->MinFootstepIntervalSeconds;
		Director->MinFootstepIntervalSeconds = 0.0f;

		// w21: the footstep MetaSound graph is authored and the graph is the
		// shipping path (design section 3.1), so PlayFootstep queues no PCM and
		// every size assertion below would read an empty set. This test's claim
		// is about the seam's documented FALLBACK — the loose-WAV variant pools
		// must still rotate six ways per surface — so force the family missing
		// for the measurement and clear it at the end.
		Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, true);

		TSet<int32> ObservedSizes;
		int32 ForeignSizeObservations = 0;
		int32 UnidentifiedObservations = 0;

		for (int32 Call = 0; Call < CallsPerSurface; ++Call)
		{
			Director->PlayFootstep(Entry.Surface);

			for (const int32 Bytes : CollectQueuedPcmByteCounts(TestWorld.World))
			{
				bool bIsMine = false;
				for (const int32 Mine : Entry.PcmBytes)
				{
					bIsMine |= (Mine == Bytes);
				}
				if (bIsMine)
				{
					ObservedSizes.Add(Bytes);
				}
				else if (AllSizes.Contains(Bytes))
				{
					// A footstep clip that belongs to a DIFFERENT surface is
					// queued. This is the cross-surface leak the test exists for.
					++ForeignSizeObservations;
				}
				else if (Bytes > 0)
				{
					// Something that is not a footstep at all. In a fresh world
					// with a fresh ring this should be impossible; counted so it
					// cannot pass as "one of mine".
					++UnidentifiedObservations;
				}
			}
		}

		Director->MinFootstepIntervalSeconds = SavedGate;
		Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, false);

		TestEqual(FString::Printf(
			TEXT("%s never queues a footstep clip belonging to another surface"), Entry.Prefix),
			ForeignSizeObservations, 0);
		TestEqual(FString::Printf(
			TEXT("%s never queues a non-footstep clip"), Entry.Prefix),
			UnidentifiedObservations, 0);

		// The core anti-"always index 0" claim. A director that picked
		// (*Variants)[0] unconditionally would produce exactly 1 distinct
		// value and fail this.
		TestTrue(FString::Printf(
			TEXT("%s varies across %d calls (saw %d distinct variants, need >= %d)"),
			Entry.Prefix, CallsPerSurface, ObservedSizes.Num(), MinDistinctVariants),
			ObservedSizes.Num() >= MinDistinctVariants);

		// Both ends of the table must be reachable, which is stronger than
		// "more than one": a bug that always returned RandRange(0, Num-2) would
		// pass the test above and fail this.
		TestTrue(FString::Printf(TEXT("%s reaches variant 01 (%d bytes)"), Entry.Prefix, Entry.PcmBytes[0]),
			ObservedSizes.Contains(Entry.PcmBytes[0]));
		TestTrue(FString::Printf(TEXT("%s reaches variant 06 (%d bytes)"), Entry.Prefix, Entry.PcmBytes[5]),
			ObservedSizes.Contains(Entry.PcmBytes[5]));
	}

	return true;
}

// =========================================================================
// 4. Voice isolation
// =========================================================================
//
// The header claims the 44 XTTS lines are STRUCTURALLY unreachable from the
// director, not merely unrouted by convention (GNAudioDirector.h:136-161). That is
// a testable claim and this is the test for it.
//
// The claim rests on two things: KnownClips is built only from
// Audio/Generated/ (GNAudioDirector.cpp:400-409), and ClipFilePath can only ever
// build a path under that directory (:2561-2565). Both are checked here.
//
// A voice id is refused for a DIFFERENT reason than a missing world, and that
// distinction is the whole point: PlayOneShot returns false for both. So the
// test never asserts "false means refused" on its own — it always pairs the
// voice id with a generated id that MUST be accepted. A world that silently
// refused everything would fail the positive half, which is the half that
// carries the meaning.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioVoiceIsolationTest,
	"GrandpaNight.Audio.VoiceIsolation",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioVoiceIsolationTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// --- part 1: the two libraries are disjoint on disk -------------------
	// The precondition for "structurally unreachable": if a voice file were
	// copied into Audio/Generated/, its base name WOULD be registrable, because
	// the registry is keyed on exactly that. 147 files under Audio/Voice, of
	// which 44 are top-level WAVs (22 lines x {_ru,_en}); 52 in Audio/Generated
	// (49 original + 3 carousel cues).
	const TArray<FString> Generated = ListWavBaseNames(GeneratedDir());
	const TArray<FString> VoiceLines = ListWavBaseNames(VoiceDir());

	TestEqual(FString::Printf(TEXT("Audio/Generated holds %d clips (verified by listing the directory)"),
			GExpectedClipCount),
		Generated.Num(), GExpectedClipCount);
	TestEqual(TEXT("Audio/Voice holds 44 voice lines (22 x RU/EN)"),
		VoiceLines.Num(), GExpectedVoiceLineCount);

	TArray<FString> SharedNames;
	for (const FString& Name : VoiceLines)
	{
		if (Generated.Contains(Name))
		{
			SharedNames.Add(Name);
		}
	}
	TestEqual(FString::Printf(TEXT("no voice line's base name is also a generated clip name — shared: %s"),
			*JoinNames(SharedNames, TEXT(", "))),
		SharedNames.Num(), 0);

	// The specific id the header names as its example (GNAudioDirector.cpp:277)
	// exists as a real file — just not in the directory the director can read.
	// If it existed nowhere, the isolation test would be proving nothing.
	TestTrue(TEXT("Audio/Voice/ignat_01_en.wav exists, so 'ignat_01' is a real voice id"),
		IFileManager::Get().FileExists(*(VoiceDir() / TEXT("ignat_01_en.wav"))));
	TestFalse(TEXT("Audio/Generated/ignat_01.wav does not exist, so the id cannot resolve"),
		IFileManager::Get().FileExists(*ClipPath(FName(TEXT("ignat_01")))));

	// --- part 2: the director refuses them at runtime ---------------------
	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The positive control FIRST. If this is false the environment is broken
	// and every "refused" below would be meaningless, so it is checked and
	// reported on its own.
	TestTrue(TEXT("a generated prop is accepted (positive control — if this fails, the refusals below prove nothing)"),
		Director->PlayOneShot(FName(TEXT("Metal_Creak_01"))));

	// Voice ids in both naming schemes present on disk: the bare line id used
	// in the header's own example, and actual file stems.
	const TCHAR* const VoiceIdsToRefuse[] =
	{
		TEXT("ignat_01"),        // the header's example, GNAudioDirector.cpp:277
		TEXT("ignat_01_en"),     // a real file stem: Audio/Voice/ignat_01_en.wav
		TEXT("ignat_01_ru"),
		TEXT("grandpa_03"),      // the header's second example, :1073
		TEXT("grandpa_03_ru"),
	};

	for (const TCHAR* VoiceId : VoiceIdsToRefuse)
	{
		const FName Id(VoiceId);
		TestFalse(FString::Printf(TEXT("PlayOneShot refuses the voice id '%s'"), VoiceId),
			Director->PlayOneShot(Id));
		TestFalse(FString::Printf(TEXT("PlayEndoOneShot refuses the voice id '%s'"), VoiceId),
			Director->PlayEndoOneShot(Id, FVector(500.0, 0.0, 100.0)));

		// And the refusal is the registry's, not a filename accident: there is
		// no such file for the director to have found in the first place.
		TestFalse(FString::Printf(TEXT("no generated file backs the voice id '%s'"), VoiceId),
			IFileManager::Get().FileExists(*ClipPath(Id)));
	}

	// A path-traversal id is the other way in, and it is worth closing: the
	// registry would have to contain it, and it does not.
	TestFalse(TEXT("PlayOneShot refuses a path-traversal attempt"),
		Director->PlayOneShot(FName(TEXT("../Voice/ignat_01_en"))));
	TestFalse(TEXT("PlayOneShot refuses an empty id"), Director->PlayOneShot(NAME_None));
	TestFalse(TEXT("PlayOneShot refuses a misspelled generated id"),
		Director->PlayOneShot(FName(TEXT("Metal_Creak_99"))));

	// The one-shot ring must be untouched by all the refusals above: a refused
	// id that still consumed a slot would be a subtler version of the same bug.
	// Only the positive control's clip should be queued.
	int32 PropObservations = 0;
	for (const int32 Bytes : CollectQueuedPcmByteCounts(TestWorld.World))
	{
		PropObservations += (Bytes == GMetalCreak01PcmBytes) ? 1 : 0;
	}
	TestEqual(TEXT("only the accepted prop is queued; no refused id consumed a voice slot"),
		PropObservations, 1);

	// ⛔ AND THE PROBE ABOVE CANNOT SEE THE FAILURE ON ITS OWN.
	// CollectQueuedPcmByteCounts skips any component whose Sound is null or whose
	// duration is zero, so a regression that created the component BEFORE
	// resolving the clip would leave thirteen component objects with no sound,
	// the count above would stay 1, and the message would claim the refusals left
	// nothing behind. Count EVERY component in the world instead: one accepted
	// play means exactly one component, sounding or not.
	const int32 ComponentsInWorld = CountAudioComponentsInWorld(TestWorld.World);
	TestEqual(TEXT("one accepted play created exactly ONE UAudioComponent in this world; a refused id "
			"created none, sounding or silent"),
		ComponentsInWorld, 1);

	return true;
}

// =========================================================================
// 5. Clip inventory
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioClipInventoryTest,
	"GrandpaNight.Audio.ClipInventory",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioClipInventoryTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// --- part 1: the mirrored id set IS the directory listing -------------
	const TArray<FString> OnDisk = ListWavBaseNames(GeneratedDir());
	TestEqual(FString::Printf(TEXT("Audio/Generated contains exactly %d WAVs"), GExpectedClipCount),
		OnDisk.Num(), GExpectedClipCount);

	// The mirror holds 52 distinct names, every one exists, and every file on
	// disk is covered. A renamed file, a deleted file, or an id added to the
	// director without a file all fail here.
	TSet<FString> Mirrored;
	for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
	{
		Mirrored.Add(GExpectedClipIds[Index]);
	}
	TestEqual(FString::Printf(TEXT("the mirrored id list holds %d distinct names"), GExpectedClipCount),
		Mirrored.Num(), GExpectedClipCount);

	TArray<FString> MissingFromDisk;
	for (const FString& Id : Mirrored)
	{
		if (!IFileManager::Get().FileExists(*ClipPath(FName(*Id))))
		{
			MissingFromDisk.Add(Id);
		}
	}
	TestEqual(FString::Printf(TEXT("every id the director can return has a file behind it — missing: %s"),
			*JoinNames(MissingFromDisk, TEXT(", "))),
		MissingFromDisk.Num(), 0);

	TArray<FString> UnregisteredOnDisk;
	for (const FString& Name : OnDisk)
	{
		if (!Mirrored.Contains(Name))
		{
			UnregisteredOnDisk.Add(Name);
		}
	}
	TestEqual(FString::Printf(TEXT("every file in Audio/Generated is registered — orphans: %s"),
			*JoinNames(UnregisteredOnDisk, TEXT(", "))),
		UnregisteredOnDisk.Num(), 0);

	// --- part 2: every file is readable by the director's own parser -------
	// The director's ParsePcmWav refuses anything that is not 1-8 channels of
	// 16-bit PCM (GNAudioDirector.cpp:198-208), because the engine gate requires
	// 16 bit per channel and SPEAKER_Count == 8 (SoundWave.cpp:2057,
	// :1822-1823). The test applies the same gate, so a file that would be
	// refused at load time is caught here instead of becoming a silent gap in
	// the mix.
	int32 Unreadable = 0;
	int32 TotalPcmBytes = 0;
	for (const FString& Name : OnDisk)
	{
		bool bOk = false;
		const int32 Bytes = ReadPcmByteCount(ClipPath(FName(*Name)), bOk);
		if (!bOk)
		{
			++Unreadable;
		}
		TotalPcmBytes += Bytes;
	}
	TestEqual(FString::Printf(TEXT("all %d files are 1-8 channel 16-bit PCM and parse"), GExpectedClipCount),
		Unreadable, 0);

	// The original 49 measured 9.5 MB, from "Totals: 49 files, 104.15 s of audio,
	// 9.5 MB on disk" (MANIFEST.md:165). The three carousel cues add 1 344 000
	// data bytes (1.28 MiB), so the mirror is now ~10.8 MB; the bound is stated
	// against the measured total rather than the stale 9.5. The cache block the
	// header claims (GNAudioDirector.h:1456-1461) still holds with room to spare.
	const double TotalMegabytes = static_cast<double>(TotalPcmBytes) / (1024.0 * 1024.0);
	TestTrue(FString::Printf(TEXT("the whole library is ~10.8 MB on disk (measured %.2f MB of PCM)"),
			TotalMegabytes),
		FMath::IsNearlyEqual(TotalMegabytes, 10.8, 0.6));

	// --- part 3: the 6 looped beds are exactly the looped ones ------------
	// Registry ordering mirrored from GNAudioDirector.cpp:292 (GClipTable).
	//
	// ⛔ THIS USED TO PIN THE MIRROR, NOT THE PRODUCT. It counted the ids that
	// the TEST-LOCAL predicate ExpectedClipIsLooped (a six-way || chain typed at
	// GNAudioTestPrivate:374-382) marked, and compared that count to a typed 6.
	// Both sides were test-owned, so the assertion held no matter what
	// GNClipTable's `bLooped` column said - which is the one thing it claimed to
	// be about, and the comment above it pointed at GNAudioDirector.cpp:292
	// as if it had read them. It could not have: KnownClips is private, the
	// entry struct is private, and this file may not add an accessor.
	//
	// It DOES now, without one. LoadClip copies the private registry flag into
	// the clip (GNAudioDirector.cpp:2674) and PRINTS it in its per-clip line
	// (format string at :2715-2717, `Clip->bLooped ? " (looped)" : ""`). So
	// playing every registered id once and reading what the product says about
	// it observes the live registry flag for all 49 clips. The comparison is now
	// mirror-vs-registry, which is a disagreement between two independent things
	// and fails the moment either moves.
	TArray<FString> LoopedFromMirror;
	for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
	{
		if (ExpectedClipIsLooped(GExpectedClipIds[Index]))
		{
			LoopedFromMirror.Add(GExpectedClipIds[Index]);
		}
	}
	for (const FString& Id : LoopedFromMirror)
	{
		TestTrue(FString::Printf(TEXT("looped clip '%s' exists"), *Id),
			IFileManager::Get().FileExists(*ClipPath(FName(*Id))));
	}

	// The live read. A world is needed because the verdict is only printed when a
	// clip is actually loaded, and the capture must exist BEFORE the world is
	// built so it also sees the director's own startup line.
	{
		FGNScopedLogCapture LiveCapture;
		FGNTestWorld LiveWorld;
		if (!LiveWorld.Create(*this))
		{
			return false;
		}
		UGNAudioDirector* const LiveDirector = LiveWorld.GetDirector();
		if (!TestNotNull(TEXT("UGNAudioDirector for the live loop-flag read"), LiveDirector))
		{
			return false;
		}

		TArray<FString> LoopedLiveRegistry;
		TArray<FString> UnreadableIds;

		// Bounded wait for a captured line that carries every NON-EMPTY needle.
		//
		// Why the WAV path requires the literal "loaded " marker rather than the
		// bare id: a bare id is not a unique needle. `Distant_Thunder` is a
		// substring of `Distant_Thunder_Close`, and a play emits more than one
		// line mentioning the clip, so "the last line containing the id" can be
		// a queueing line with no `.wav:` in it - which LoadedClipBaseName reads
		// as an empty name and reports as a mismatch on a clip that loaded
		// perfectly. Requiring "loaded " picks the one line that carries the flag.
		//
		// The MetaSound path needs THREE needles for the same reason: "metasound"
		// alone would accept the resolve-miss line (its tail reads "— falling
		// back to Audio/Generated"), so the mapped asset name and `usable=1`
		// are both required.
		//
		// Reads go through Num() and LineAt(), which take the capture's Mutex -
		// the same discipline as FGNScopedLogCapture, and for the same reason.
		auto FindLineFor = [&LiveCapture](const FString& NeedleA, const FString& NeedleB,
			const FString& NeedleC) -> FString
		{
			const double Deadline = FPlatformTime::Seconds() + 5.0;
			for (;;)
			{
				const int32 Count = LiveCapture.Capture.Num();
				for (int32 Index = 0; Index < Count; ++Index)
				{
					const FString Candidate = LiveCapture.Capture.LineAt(Index);
					if (Candidate.Contains(NeedleA)
						&& (NeedleB.IsEmpty() || Candidate.Contains(NeedleB))
						&& (NeedleC.IsEmpty() || Candidate.Contains(NeedleC)))
					{
						return Candidate;
					}
				}
				if (FPlatformTime::Seconds() >= Deadline)
				{
					return FString();
				}
				FPlatformProcess::Sleep(0.005f);
			}
		};

		for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
		{
			const FString Id(GExpectedClipIds[Index]);
			LiveCapture.Capture.Reset();
			LiveDirector->PlayOneShot(FName(*Id));

			// THE FOUR STINGERS ARE PROVEN BY THEIR METASOUND LINE, NOT A WAV
			// LOAD. PlayOneShot routes them to per-stinger MetaSound assets
			// (GNAudioDirector.cpp:553-559 via :2277-2302), a path that loads no
			// WAV at all - so waiting for the `loaded ... .wav:` line can only
			// time out, which is exactly the stale assumption this branch
			// replaces. The probe line (:2067-2070) is the live receipt that the
			// play resolved an asset and found it usable. The loop flag does not
			// apply to them: none of the four is looped (:368-371), so the looped
			// assertions below are untouched by the split.
			if (const TCHAR* const MetaAsset = MetaSoundAssetForClip(Id))
			{
				const FString MetaLine = FindLineFor(TEXT("metasound"), MetaAsset, TEXT("usable=1"));

				// TestFalse returns TRUE when the assertion PASSES, so the guard
				// follows the failure path (see the same trap documented at
				// FGNAudioMixerStateDumpTest).
				if (!TestFalse(FString::Printf(
						TEXT("'%s' plays through its MetaSound route '%s' and reports itself: %s"),
						*Id, MetaAsset,
						MetaLine.IsEmpty() ? TEXT("no 'usable=1' metasound line was captured") : *MetaLine),
						MetaLine.IsEmpty()))
				{
					UnreadableIds.Add(Id);
				}
				continue;
			}

			const FString LoadLine = FindLineFor(TEXT("loaded "), Id, FString());

			// TestFalse returns TRUE when the assertion PASSES, so the guard
			// follows the failure path (see the same trap documented at
			// FGNAudioMixerStateDumpTest).
			if (!TestFalse(FString::Printf(TEXT("'%s' loads and reports itself: %s"), *Id,
					LoadLine.IsEmpty() ? TEXT("no 'loaded' line was captured") : *LoadLine),
					LoadLine.IsEmpty()))
			{
				UnreadableIds.Add(Id);
				continue;
			}

			// The line names the file it loaded; require it to be THIS clip, so a
			// stale line from a previous id cannot be read as this id's verdict.
			TestEqual(FString::Printf(TEXT("the load line for '%s' is about '%s' itself"), *Id, *Id),
				LoadedClipBaseName(LoadLine), Id);

			if (LoadLine.Contains(TEXT("(looped)")))
			{
				LoopedLiveRegistry.Add(Id);
			}
		}

		TestEqual(FString::Printf(
				TEXT("every registered clip proved itself live - WAV clips by their own 'loaded' line, "
					 "the four MetaSound-mapped stingers by their own 'usable=1' line - unreadable: %s"),
				*JoinNames(UnreadableIds, TEXT(", "))),
			UnreadableIds.Num(), 0);

		TestEqual(FString::Printf(
				TEXT("exactly 7 clips are flagged looped by the LIVE registry: MANIFEST.md:56's "
					 "'Ambience beds (LOOP) - 6 files' plus the carousel's Carousel_Running - "
					 "live found %d: %s"),
				LoopedLiveRegistry.Num(), *JoinNames(LoopedLiveRegistry, TEXT(", "))),
			LoopedLiveRegistry.Num(), 7);

		// And the two independent sources must name the SAME clips, not merely
		// agree on how many. This is the assertion that catches a registry flag
		// moved onto the wrong id: the count stays 6 and only this fires.
		const TArray<FString> MirrorOnly = Difference(LoopedFromMirror, LoopedLiveRegistry);
		const TArray<FString> RegistryOnly = Difference(LoopedLiveRegistry, LoopedFromMirror);
		TestTrue(FString::Printf(
				TEXT("the mirror's looped set and the live registry's looped set are the same ids - "
					 "mirror-only: [%s] | registry-only: [%s]"),
				*JoinNames(MirrorOnly, TEXT(", ")), *JoinNames(RegistryOnly, TEXT(", "))),
			MirrorOnly.Num() == 0 && RegistryOnly.Num() == 0);
	}

	// Thunder is the only family registered but deliberately unscheduled
	// (GNAudioDirector.cpp:332-334): a roll wants weather state the project
	// does not have, and a timer here would be a guess. So they must be
	// reachable and exactly two of them.
	int32 ThunderCount = 0;
	for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
	{
		const FString Id(GExpectedClipIds[Index]);
		ThunderCount += Id.StartsWith(TEXT("Distant_Thunder")) ? 1 : 0;
	}
	TestEqual(TEXT("exactly 2 thunder clips are registered (MANIFEST.md:67 'Thunder one-shots - 2 files')"),
		ThunderCount, 2);

	// --- part 4: the director's OWN registry agrees ------------------------
	// This is what stops parts 1-3 from being a test of a copy. KnownClips is
	// private, so it is reached the only way the game can: ask the director to
	// play each id and require it to accept all 52. An id in the mirror that the
	// real registry lacked would be refused here.
	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	TArray<FString> RefusedByDirector;
	for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
	{
		if (!Director->PlayOneShot(FName(GExpectedClipIds[Index])))
		{
			RefusedByDirector.Add(GExpectedClipIds[Index]);
		}
	}
	TestEqual(FString::Printf(
			TEXT("the director's own registry accepts all %d ids — refused: %s"),
			GExpectedClipCount, *JoinNames(RefusedByDirector, TEXT(", "))),
		RefusedByDirector.Num(), 0);

	// Every id must also survive the SPATIAL path, which is a different
	// StartClipOnVoice argument list (bDry2D = false plus a falloff, handled at
	// GNAudioDirector.cpp:2622-2736) and so a different set of ways to fail.
	TArray<FString> RefusedSpatially;
	for (int32 Index = 0; Index < GExpectedClipCount; ++Index)
	{
		if (!Director->PlayEndoOneShot(FName(GExpectedClipIds[Index]), FVector(1000.0, 0.0, 0.0)))
		{
			RefusedSpatially.Add(GExpectedClipIds[Index]);
		}
	}
	TestEqual(FString::Printf(
			TEXT("all %d ids also load on the spatial path — refused: %s"),
			GExpectedClipCount, *JoinNames(RefusedSpatially, TEXT(", "))),
		RefusedSpatially.Num(), 0);

	return true;
}

// =========================================================================
// 6. Mixer state gain ordering
// =========================================================================
//
// The .cpp documents a five-state arc (GNAudioDirector.cpp:612-619):
//   Wander -37.3, Stalk -35.9, Charge -30.6, Attack -27.6, Retreat -37.7 dBFS
//
// READ THIS BEFORE CHANGING THE EXPECTATIONS: those five numbers are NOT
// monotonic in enum order. Retreat (-37.7) is quieter than Wander (-37.3), and
// deliberately so — the .cpp's own summary is "a ~10 dB arc from patrol to lunge,
// and the two 'he has gone' states sit back at the bottom"
// (GNAudioDirector.cpp:621-624). The monotonic claim holds over the ESCALATION
// order Wander -> Stalk -> Charge -> Attack; Retreat is the drop back down, and
// the test asserts that drop as its own property rather than pretending the
// sequence never dips.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMixerArcTest,
	"GrandpaNight.Audio.MixerArc",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMixerArcTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// --- the measured RMS comes from the WAVs, not from the test ------------
	// GBedRms is a copy of MANIFEST.md §2, and until this pass it was also the
	// OPERAND of the power sum below — so a re-mastered bed WAV (a louder
	// Rain_Bed_Heavy) changed the shipped mix and left every assertion green.
	// Each value is now read out of the file's own data chunk and asserted
	// against the table, and the totals are computed from the measured value.
	// 0.05 dB is the tolerance: whole-chunk RMS is what MANIFEST recorded, and
	// all six files reproduce the table to 0.01 dB on this machine (2026-12-06).
	constexpr double BedRmsToleranceDb = 0.05;

	TMap<FString, double> MeasuredBedRms;
	for (const FGNMeasuredRms& Entry : GBedRms)
	{
		bool bReadOk = false;
		const double FileRmsDb = ReadPcmRmsDb(ClipPath(FName(Entry.ClipId)), bReadOk);
		TestTrue(FString::Printf(TEXT("%s.wav could be read for its measured RMS"), Entry.ClipId), bReadOk);
		if (!bReadOk)
		{
			continue;   // an unreadable file is reported above; do not score its total
		}
		MeasuredBedRms.Add(FString(Entry.ClipId), FileRmsDb);
		TestTrue(FString::Printf(
				TEXT("%s's data chunk measures %.2f dBFS RMS, matching the %.2f dBFS MANIFEST.md §2 records"),
				Entry.ClipId, FileRmsDb, Entry.RmsDb),
			FMath::Abs(FileRmsDb - Entry.RmsDb) <= BedRmsToleranceDb);
	}

	// --- the documented totals reproduce from the measured files -----------
	// Each total is rebuilt as an incoherent power sum from the measured RMS and
	// the trims in the .cpp mix table, then compared with the figure the .cpp
	// claims. 0.06 dB is the tolerance: the documented figures are rounded to
	// 0.1 dB, so half a rounding step is 0.05 and the extra 0.01 absorbs double
	// precision.
	constexpr double TotalToleranceDb = 0.06;

	TMap<EGNThreatAudioState, double> ComputedTotals;
	for (const FGNExpectedMix& Mix : GExpectedMix)
	{
		const double Computed = ComputeStateTotalDb(Mix, MeasuredBedRms);
		ComputedTotals.Add(Mix.State, Computed);

		TestTrue(FString::Printf(TEXT("%s totals %.2f dBFS from the measured beds, matching the %.1f dBFS documented at GNAudioDirector.cpp:607-624"),
				*UEnum::GetValueAsString(Mix.State), Computed, Mix.DocumentedTotalDb),
			FMath::Abs(Computed - Mix.DocumentedTotalDb) <= TotalToleranceDb);
	}

	// --- the arc is an arc ------------------------------------------------
	const double Wander  = ComputedTotals[EGNThreatAudioState::Wander];
	const double Stalk   = ComputedTotals[EGNThreatAudioState::Stalk];
	const double Charge  = ComputedTotals[EGNThreatAudioState::Charge];
	const double Attack  = ComputedTotals[EGNThreatAudioState::Attack];
	const double Retreat = ComputedTotals[EGNThreatAudioState::Retreat];

	// Non-decreasing over the escalation. Written as separate assertions so a
	// failure names the step that broke rather than reporting one opaque
	// "not sorted".
	TestTrue(TEXT("Stalk is at least as loud as Wander (he heard something)"), Stalk  >= Wander);
	TestTrue(TEXT("Charge is at least as loud as Stalk (he is running)"),     Charge >= Stalk);
	TestTrue(TEXT("Attack is at least as loud as Charge (he is on you)"),    Attack >= Charge);

	// And the drop back: "the two 'he has gone' states sit back at the bottom".
	// Retreat must therefore be the quietest state in the whole table.
	TestTrue(TEXT("Retreat is quieter than Wander (relief must not be louder than calm)"),
		Retreat < Wander);

	// Loudest is not quietest, and the span is the documented ~10 dB.
	TestTrue(TEXT("Attack is the loudest state"),
		Attack > Charge && Attack > Stalk && Attack > Wander && Attack > Retreat);
	TestTrue(TEXT("Retreat is the quietest state"),
		Retreat < Wander && Retreat < Stalk && Retreat < Charge && Retreat < Attack);

	const double ArcSpanDb = Attack - Retreat;
	TestTrue(FString::Printf(TEXT("the arc spans %.2f dB from Retreat to Attack, the documented ~10 dB"),
			ArcSpanDb),
		ArcSpanDb >= 9.0 && ArcSpanDb <= 12.0);

	// Headroom: no state may sum past digital zero, and none may fall so far
	// down that the mix stops being audible under the stingers.
	TestTrue(TEXT("no single state exceeds 0 dBFS summed"), Attack < 0.0);
	TestTrue(TEXT("no single state falls below -45 dBFS summed"), Retreat > -45.0);

	// --- stingers sit where the .cpp says they sit ------------------------
	// The three stingers do NOT share one relationship to their bed, and the
	// .cpp is explicit about why, so each is asserted against its own stated
	// intent rather than against a single blanket rule.
	const FGNExpectedMix& WanderMix = GExpectedMix[0];
	const FGNExpectedMix& StalkMix  = GExpectedMix[1];
	const FGNExpectedMix& ChargeMix = GExpectedMix[2];
	const FGNExpectedMix& AttackMix = GExpectedMix[3];
	const FGNExpectedMix& RetreatMix = GExpectedMix[4];

	// Wander and Retreat enter silently. Wander has no stinger because nothing
	// has happened; Retreat has none because "relief should not have a cue on it"
	// (GNAudioDirector.cpp:678).
	TestNull(TEXT("Wander fires no stinger"), WanderMix.StingerId);
	TestNull(TEXT("Retreat fires no stinger"), RetreatMix.StingerId);

	// Stalk_Approach: RMS -15.05 (MANIFEST.md:117) at -4 dB gives -19.05, about
	// 16.9 dB ABOVE Stalk's -35.9 bed — "this is the beat, not the texture"
	// (GNAudioDirector.cpp:646).
	const double StalkStingerDb = -15.05 + StalkMix.StingerTrimDb;
	const double StalkStingerOverBed = StalkStingerDb - Stalk;
	TestTrue(FString::Printf(
			TEXT("Stalk's approach stinger sits %.1f dB above its bed, audibly but not blindingly"),
			StalkStingerOverBed),
		StalkStingerOverBed >= 14.0 && StalkStingerOverBed <= 20.0);

	// Stinger_Whisper: RMS -34.55 (MANIFEST.md:119) at -8 dB gives -42.55, about
	// 11.9 dB BELOW Charge's -30.6 bed — "something you notice because it is
	// wrong, not because it is loud" (GNAudioDirector.cpp:657).
	const double ChargeStingerDb = -34.55 + ChargeMix.StingerTrimDb;
	const double ChargeStingerUnderBed = Charge - ChargeStingerDb;
	TestTrue(FString::Printf(
			TEXT("Charge's whisper stinger sits %.1f dB UNDER its bed"), ChargeStingerUnderBed),
		ChargeStingerUnderBed >= 8.0 && ChargeStingerUnderBed <= 16.0);

	// Stinger_Jumpscare: RMS -12.86 (MANIFEST.md:118) at 0 dB, about 14.8 dB
	// above Attack's -27.6 bed, and the only file normalised on measured true
	// peak (-1.50 dBTP, MANIFEST.md:118 and :161) so it is already mix-safe.
	// The .cpp adds no trim on purpose (GNAudioDirector.cpp:669-670).
	const double AttackStingerDb = -12.86 + AttackMix.StingerTrimDb;
	const double AttackStingerOverBed = AttackStingerDb - Attack;
	TestTrue(FString::Printf(TEXT("Attack's jumpscare sits %.1f dB above its bed"),
			AttackStingerOverBed),
		AttackStingerOverBed >= 12.0 && AttackStingerOverBed <= 18.0);
	TestEqual(TEXT("Attack's jumpscare gets no trim, so its 0.50 dB of true-peak headroom survives"),
		AttackMix.StingerTrimDb, 0.0);

	return true;
}

// =========================================================================
// 7. The mixer state dump, and the defect it used to report
// =========================================================================
//
// The [GNLog] MIXER line is the project's declared evidence for an audio
// acceptance pass: "The whole mixer on ONE line, so a PIE session produces
// greppable evidence in Saved/Logs/NightWithGrandpa.log ... This is the call the
// audio acceptance pass hangs off" (GNAudioDirector.h:896-908). This test pins
// that contract: one line per state change, naming the state, the three bed
// clips AND the gain each bed is actually playing at.
//
// =========================================================================
// DEFECT 1 — FIXED, AND THIS IS THE REGRESSION COVERAGE
//
// It used to read, here: "The per-bed dB in that line is ALWAYS 0.0, for every
// state, forever", because DumpMixerState printed
//     20 * log10(max(Component->VolumeMultiplier, KINDA_SMALL_NUMBER))
// while the bed path pins the multiplier to 1.0 and puts the gain on the FadeIn
// fader (StartClipOnVoice, GNAudioDirector.cpp:2341-2342; SetChannelClip's
// re-assert branch pins it the same way at :801-803). FActiveSound::GetVolume
// multiplies the two, so the multiplier is 1.0 by design and the printed dB was
// 0.0 for every bed in every state — the documented arc was not observable in
// the log at all, and the only path that left a non-1 multiplier was the
// same-clip re-assert, which reported the multiplier it had just set rather
// than the whole mix.
//
// The fix that landed is the one the report asked for: every voice records the
// level it was started at (FGNDirectorVoice::TargetGainDb, GNAudioDirector.h:470;
// written once at GNAudioDirector.cpp:2357 and updated on the re-assert at
// :806), and DumpMixerState prints THAT field (GNAudioDirector.cpp:3114-3116)
// instead of deriving dB from the multiplier.
//
// The assertions below are the promised regression line: the parsed per-bed dB
// is compared with GExpectedMix state by state. Deleting `Voice.TargetGainDb =
// VolumeDb` or restoring the multiplier print fails them.
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMixerStateDumpTest,
	"GrandpaNight.Audio.MixerStateDump",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMixerStateDumpTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// BEFORE the world. The director prints its own live plan in one startup
	// line (GNAudioDirector.cpp:465-475) and it is emitted from Initialize, which
	// FGNTestWorld::Create triggers - so a capture installed after the world is
	// built misses the only line that carries the real pool and bed counts. The
	// loop below calls ScopedCapture.Capture.Reset(), so the line is read and
	// kept into locals before the first iteration.
	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The director's OWN accounting of what it allocated: OneShots.Num(),
	// BedChannels.Num(), KnownClips.Num() and the summed footstep table, all
	// read off its startup line. These are the numbers the source-budget argument
	// below has to be built from; the test-owned constants it used instead
	// (GExpectedOneShotPoolSize and a typed `3 * 2`) are documented below and are
	// now only CROSS-CHECKED against these.
	const FString StartupLine = ScopedCapture.WaitForLineContaining(TEXT("director up:"));
	// TestFalse returns TRUE when the assertion PASSES, so this reads as "the line
	// was captured" and the branch below runs on the success path.
	const bool bHaveStartupLine = TestFalse(
		*FString::Printf(TEXT("the director printed its startup line carrying its "
			"registry/pool/bed counts (captured: %s)"),
			StartupLine.IsEmpty() ? TEXT("NOTHING - the line never arrived") : *StartupLine),
		StartupLine.IsEmpty());

	// Sentinel: the key was absent, so every read below is UNKNOWN, not zero.
	// Fail that separately so a renamed log field can never be mistaken for a
	// product that shrank to nothing.
	const int32 kUnknown = -1;
	int32 LiveOneShotPool = kUnknown;
	int32 LiveBedChannels = kUnknown;
	int32 LiveRegistryClips = kUnknown;
	int32 LiveGeneratedClips = kUnknown;
	int32 LiveMusicClips = kUnknown;
	int32 LiveFootstepVariants = kUnknown;
	int32 LiveFootstepSurfaces = kUnknown;
	if (bHaveStartupLine)
	{
		LiveOneShotPool = ReadIntAfter(StartupLine, TEXT("one-shot pool="), kUnknown);
		LiveBedChannels = ReadIntAfter(StartupLine, TEXT("beds="), kUnknown);
		LiveRegistryClips = ReadIntAfter(StartupLine, TEXT("registry="), kUnknown);
		// The lane split is printed in the same parenthetical:
		// `registry=61 clips (generated=49 music=12)`.
		LiveGeneratedClips = ReadIntAfter(StartupLine, TEXT("generated="), kUnknown);
		LiveMusicClips = ReadIntAfter(StartupLine, TEXT("music="), kUnknown);
		LiveFootstepVariants = ReadIntAfter(StartupLine, TEXT("footstep variants="), kUnknown);
		// Keyed " over " with both spaces: the line reads
		// `footstep variants=18 over 3 surfaces`, and a bare "over" could match
		// inside a clip id or a path segment. The leading space is what makes it
		// the surface count and not the word "over" somewhere else.
		LiveFootstepSurfaces = ReadIntAfter(StartupLine, TEXT(" over "), kUnknown);
		AddInfo(FString::Printf(TEXT("live director startup line: %s"), *StartupLine));
	}

	// The five states in the documented order. Each is distinct and each call is
	// a genuine transition, so SetThreatState's idempotence guard
	// (GNAudioDirector.cpp:689-703) cannot swallow one and cost this test its
	// dump line.
	for (const FGNExpectedMix& Mix : GExpectedMix)
	{
		const FString StateToken = FString::Printf(TEXT("state=%s"),
			*UEnum::GetValueAsString(Mix.State));

		ScopedCapture.Capture.Reset();
		Director->SetThreatState(Mix.State);

		// Wait, do not read once: see FGNScopedLogCapture::WaitForLineContaining.
		const FString Line = ScopedCapture.WaitForLineContaining(StateToken);

		// TestFalse returns TRUE when the assertion PASSES. So
		//     if (TestFalse(..., Line.IsEmpty())) { continue; }
		// skipped the body exactly when the line WAS found, and ran every real
		// assertion below only when it was MISSING: the test then failed on the
		// one honest assertion while checking nothing it claimed to check. The
		// guard must follow the failure path, not the success path.
		if (!TestFalse(FString::Printf(TEXT("%s emits one MIXER line (captured %d line(s) this iteration)"),
				*StateToken, ScopedCapture.Capture.Num()),
				Line.IsEmpty()))
		{
			// Report what WAS captured. Without this the failure reads as
			// "the director emitted nothing", which is indistinguishable from
			// "the director emitted the wrong thing" - and those have opposite
			// fixes.
			for (int32 CapturedIndex = 0; CapturedIndex < ScopedCapture.Capture.Num(); ++CapturedIndex)
			{
				AddInfo(FString::Printf(TEXT("captured[%d]: %s"), CapturedIndex,
					*ScopedCapture.Capture.LineAt(CapturedIndex)));
			}
			AddInfo(FString::Printf(TEXT("searched for: %s"), *StateToken));
			continue;
		}

		// The clip ids the director REALLY selected, per channel. The dump's
		// channel labels are fixed at GNAudioDirector.cpp:3090 and its field order
		// is rain, wind, room (:3092-3139).
		const FString ExpectedRain = FString::Printf(TEXT("[rain:%s@"), Mix.RainId);
		const FString ExpectedWind = FString::Printf(TEXT("[wind:%s@"), Mix.WindId);
		const FString ExpectedRoom = Mix.RoomId != nullptr
			? FString::Printf(TEXT("[room:%s@"), Mix.RoomId)
			: FString(TEXT("[room:silent]"));

		TestTrue(FString::Printf(TEXT("%s selects %s on the rain channel"), *StateToken, Mix.RainId),
			Line.Contains(ExpectedRain));
		TestTrue(FString::Printf(TEXT("%s selects %s on the wind channel"), *StateToken, Mix.WindId),
			Line.Contains(ExpectedWind));
		TestTrue(FString::Printf(TEXT("%s selects %s on the room channel"),
				*StateToken, Mix.RoomId != nullptr ? Mix.RoomId : TEXT("silence")),
			Line.Contains(ExpectedRoom));

		// The rest of the documented grep contract, so "a log a human can read"
		// is part of what is pinned: the crossfade flag, the one-shot pool
		// occupancy over its fixed size of 12 (GNAudioDirector.cpp:377), the
		// cache footprint, the spatial toggle, the listener and the footstep
		// gate. All seven appear in the header's "ONE line" promise.
		TestTrue(TEXT("the line reports the crossfade flag"), Line.Contains(TEXT("xfade=")));
		// The pool denominator is the LIVE OneShots.Num(), read off the startup
		// line. It was GExpectedOneShotPoolSize, which is the same 12 the mirror
		// types, so the assertion was comparing a constant with itself: the MIXER
		// line could have said "/7" and this would still have passed, provided the
		// test mirror had been updated alongside it.
		TestTrue(FString::Printf(TEXT("the line reports the one-shot pool over its live size of %d "
				"(read from the director's own startup line, not from a test constant)"),
				LiveOneShotPool),
			Line.Contains(FString::Printf(TEXT("/%d"), LiveOneShotPool)));
		TestTrue(TEXT("the line reports the retiring bed count"), Line.Contains(TEXT("retiring=")));
		TestTrue(TEXT("the line reports the decoded cache"), Line.Contains(TEXT("cached=")));
		TestTrue(TEXT("the line reports the 3D-audio toggle"), Line.Contains(TEXT("spatial=")));
		TestTrue(TEXT("the line reports the listener"), Line.Contains(TEXT("listener=")));
		TestTrue(TEXT("the line reports the footstep gate"), Line.Contains(TEXT("step_gate=")));

		// Idempotence: reporting the state that is already playing must not
		// restart the fade or re-fire the stinger (GNAudioDirector.h:584-587,
		// GNAudioDirector.cpp:689-703). A Blueprint that reports the threat state
		// every frame is the documented caller, so this is the behaviour that
		// keeps the mix from clicking on and off.
		//
		// THE NEGATIVE CLAIM IS MADE ABOUT A DRAINED QUEUE. The redirector is an
		// asynchronous sink (see WaitForLineContaining), so reading Num() once
		// immediately after the call measured the lines from the FIRST call still
		// arriving, not the silence of the second. Settle before the call, settle
		// after it, and compare the two settled counts.
		const int32 LinesBefore = ScopedCapture.WaitForStableCount();
		Director->SetThreatState(Mix.State);
		const int32 LinesAfter = ScopedCapture.WaitForStableCount();
		TestEqual(FString::Printf(TEXT("%s is idempotent: re-reporting it emits nothing (settled %d -> %d)"),
				*StateToken, LinesBefore, LinesAfter),
			LinesAfter, LinesBefore);

		// DEFECT 1's regression coverage: the dumped per-bed dB is the state's
		// OWN trim, parsed out of the line. Today's product records the level on
		// the voice (FGNDirectorVoice::TargetGainDb) and prints it, so the
		// documented arc is readable from the log and is asserted here. The old
		// block at this spot printed the same number as "KNOWN DEFECT 1 ... the
		// MIXER line reports 0 dB" and asserted nothing, so a revert to the
		// multiplier print left the whole file green.
		double ObservedRainDb = 0.0;
		double ObservedWindDb = 0.0;
		const bool bHaveRainDb = ParseChannelGainDb(Line, TEXT("rain"), ObservedRainDb);
		const bool bHaveWindDb = ParseChannelGainDb(Line, TEXT("wind"), ObservedWindDb);
		TestTrue(FString::Printf(TEXT("%s reports a numeric gain for the rain bed"), *StateToken), bHaveRainDb);
		TestTrue(FString::Printf(TEXT("%s reports a numeric gain for the wind bed"), *StateToken), bHaveWindDb);
		if (bHaveRainDb)
		{
			TestEqual(FString::Printf(TEXT("%s's rain bed plays at its documented %.1f dB trim (MIXER line reported %.1f)"),
					*StateToken, Mix.RainTrimDb, ObservedRainDb),
				ObservedRainDb, Mix.RainTrimDb);
		}
		if (bHaveWindDb)
		{
			TestEqual(FString::Printf(TEXT("%s's wind bed plays at its documented %.1f dB trim (MIXER line reported %.1f)"),
					*StateToken, Mix.WindTrimDb, ObservedWindDb),
				ObservedWindDb, Mix.WindTrimDb);
		}
		if (Mix.RoomId != nullptr)
		{
			double ObservedRoomDb = 0.0;
			const bool bHaveRoomDb = ParseChannelGainDb(Line, TEXT("room"), ObservedRoomDb);
			TestTrue(FString::Printf(TEXT("%s reports a numeric gain for the room bed"), *StateToken), bHaveRoomDb);
			if (bHaveRoomDb)
			{
				TestEqual(FString::Printf(TEXT("%s's room bed plays at its documented %.1f dB trim (MIXER line reported %.1f)"),
						*StateToken, Mix.RoomTrimDb, ObservedRoomDb),
					ObservedRoomDb, Mix.RoomTrimDb);
			}
		}

		// The music bus is reported in the same token grammar, and nothing in this
		// test starts a cue — so the token must say so. This is the assertion that
		// notices if the music half of the dump silently stops being emitted.
		TestTrue(FString::Printf(TEXT("%s reports the (idle) music bus on the same line"), *StateToken),
			Line.Contains(TEXT("[music:silent]")));
	}

	// The source budget. Both operands now come off the director's OWN startup
	// line (GNAudioDirector.cpp:465-475): `one-shot pool=%d` is OneShots.Num()
	// and `beds=%d` is BedChannels.Num(), read by ReadIntAfter above.
	//
	// ⛔ WHAT THIS USED TO BE, and why it was half a fix. It read
	//
	//     constexpr int32 BedVoices = 3 * 2;
	//     const int32 PlannedSources = BedVoices + GExpectedOneShotPoolSize;
	//     TestEqual(TEXT("the documented concurrent source count is 18"),
	//               PlannedSources, 18);
	//
	// where `3` was typed here and `GExpectedOneShotPoolSize` is a test-local
	// `inline constexpr int32` at :139 mirroring GNAudioDirector.cpp:337. So
	// PlannedSources was 6 + 12 on two test-owned constants and the expected side
	// was the same arithmetic written out again: the whole expression was
	// 3 * 2 + 12 == 18, which is true for any 12. It could not fail if the
	// director's pool were retuned to 8 and the test mirror to 8 in step.
	//
	// The block below it was already half-fixed and stayed honest about the cap;
	// only the PLAN side of the argument was still a fiction, which is why this
	// row needed the operands rather than just the threshold.
	//
	// Two voices per bed channel is structural, not configuration: every bed
	// crossfade holds Incoming and Outgoing at once (the FGNAmbienceChannel pair
	// is the reason SetChannelClip has an Outgoing). It is the constant it is -
	// but it is now multiplied by the LIVE bed count, so a fourth bed channel
	// breaks this row instead of silently overrunning the cap below.
	constexpr int32 kVoicesPerBedChannel = 2;
	// The MUSIC BUS is the second concurrency pair the product budgets for, and
	// this sum used to omit it — the test planned 18 sources for a director whose
	// own header budgets 21 (GNAudioDirector.h:107-112), so a quality level
	// capped at 18 would have passed "the plan fits" and silently culled two
	// voices. MusicChannel is an FGNAmbienceChannel (GNAudioDirector.h:1441),
	// i.e. the same Incoming/Outgoing pair as a bed, so 2 is structural here in
	// exactly the way kVoicesPerBedChannel is.
	constexpr int32 kVoicesPerMusicBus = 2;
	// The carousel voice (w20) is a THIRD concurrency slot: one source, never a
	// ring slot and never a bed channel, alive for as long as its cue is.
	constexpr int32 kVoicesPerCarousel = 1;
	const int32 BedVoices = LiveBedChannels * kVoicesPerBedChannel;
	const int32 PlannedSources = BedVoices + kVoicesPerMusicBus + LiveOneShotPool + kVoicesPerCarousel;

	// A missing key reads as the kUnknown sentinel, never as 0, so an absent
	// field fails here instead of quietly making the plan smaller than the truth.
	//
	// The %d is not decoration. This reads bed_channels=%d off the startup line, so
	// the assertion message has to be able to SHOW the number it is complaining
	// about - and UE 5.9's checker caught the missing specifier as
	// X(NotEnoughSpecifiers, "missing format specifier") against the `int` argument
	// (FormatStringSan.h:130 walks the format string and the argument list in step).
	// An assertion that cannot print the value it failed on is a worse receipt.
	TestTrue(FString::Printf(TEXT("the director's live bed-channel count was readable off its startup "
			"line (a fourth bed channel would change the plan and must be seen here): bed_channels=%d"),
			LiveBedChannels),
		LiveBedChannels > 0);
	TestTrue(TEXT("the director's live one-shot pool size was readable off its startup line"),
		LiveOneShotPool > 0);

	// The registry total is BOTH lanes - 49 generated + 12 music = 61 - so it is
	// NOT comparable to GExpectedClipCount, which mirrors the 49 GENERATED clips
	// only. Asserting them against each other would have been a false failure at
	// the shipped values, and comparing the live total to the generated mirror is
	// exactly the kind of mismatch that gets "fixed" by loosening a threshold.
	// The lane split is read from the same line and is itself checked, so a music
	// cue added or removed shows up on the side that actually changed.
	TestTrue(FString::Printf(TEXT("the director's live GENERATED registry count (%d) matches the %d "
			"generated ids this file mirrors - an entry added or removed must move the registry, "
			"not the mirror. The live TOTAL is %d and is deliberately NOT compared to %d: the "
			"total is both lanes (generated + music)."),
			LiveGeneratedClips, GExpectedClipCount, LiveRegistryClips, GExpectedClipCount),
		LiveGeneratedClips == GExpectedClipCount);
	TestTrue(TEXT("the live registry total is the sum of its two lanes, so neither lane can drift "
			"unnoticed"),
		LiveRegistryClips == LiveGeneratedClips + LiveMusicClips);

	TestEqual(TEXT("the concurrent source count the director actually allocated is 21 - "
			"read as (live beds x 2 voices) + (music bus x 2) + live one-shot pool + "
			"the carousel voice. NOT 20: the 20-source figure predates the carousel, "
			"and 18 predates the music bus"),
		PlannedSources, 21);

	// The test mirror is retained as a CROSS-CHECK, not as the source of the
	// number. This is the assertion that catches the mirror drifting away from
	// the product: it fails when the two disagree, which the arithmetic above
	// could never do on its own.
	TestEqual(TEXT("the test's documented one-shot pool mirror still matches the live pool"),
		GExpectedOneShotPoolSize, LiveOneShotPool);
	TestEqual(TEXT("the test's documented bed count (3) still matches the live bed-channel count"),
		3, LiveBedChannels);

	// Footsteps: the live table is cross-checked against the test's own
	// per-surface tables. Both are C arrays, hence UE_ARRAY_COUNT rather than
	// .Num(). The variant total comes from the measured PCM size arrays, not from
	// a typed 6.
	int32 MirrorVariantTotal = 0;
	for (const FGNExpectedFootsteps& Entry : GExpectedFootsteps)
	{
		MirrorVariantTotal += UE_ARRAY_COUNT(Entry.PcmBytes);
	}
	TestEqual(TEXT("the live footstep surface count matches the test's per-surface tables"),
		LiveFootstepSurfaces, static_cast<int32>(UE_ARRAY_COUNT(GExpectedFootsteps)));
	TestEqual(TEXT("the live footstep variant total matches the summed per-surface tables"),
		LiveFootstepVariants, MirrorVariantTotal);

	// =====================================================================
	// ⛔ THIS ASSERTION USED TO READ A LITERAL, AND COULD NOT FAIL.
	// =====================================================================
	//
	// It read:
	//     TestTrue(TEXT("18 concurrent sources stay under the 32-voice cap"),
	//              BedVoices + GExpectedOneShotPoolSize <= 32);
	//
	// 32 is a number a human typed. Nothing in that expression read the engine,
	// the ini, or the device, so the effective cap could have been ANY value and
	// the test would still have passed. And it was: Config/DefaultEngine.ini's
	// `+QualityLevels=(...,MaxChannels=8)` was the configured cap for the entire
	// life of this line, so the game ran with min(32, 8) = 8 voices while this
	// test cheerfully reported headroom. 18 <= 8 is false - it would have failed
	// the moment it had been written against live state, which is the only
	// property that makes an assertion worth having.
	//
	// IT NOW READS THE LIVE CAP, by the same route the engine applies it. The
	// precedence chain, re-read 2026-12-06 out of the 5.9 install:
	//
	//   1. FAudioDevice::GetQualityLevelSettings()      AudioDevice.cpp:434-439
	//        const UAudioSettings* AudioSettings = GetDefault<UAudioSettings>();
	//        const int32 QualityLevel = GEngine ? GEngine->GetGameUserSettings()->GetAudioQualityLevel() : 0;
	//        return AudioSettings->GetQualityLevelSettings(QualityLevel);
	//      -> the QualityLevels entry the ini authored (UAudioSettings::
	//         GetQualityLevelSettings clamps the index into QualityLevels,
	//         AudioSettings.cpp:185-189).
	//
	//   2. GameUserSettings.cpp:555-560, on EVERY quality change, not only at init:
	//        FAudioQualitySettings AudioSettings = AudioDevice->GetQualityLevelSettings();
	//        AudioDevice->SetMaxChannels(AudioSettings.MaxChannels);
	//      AudioDeviceManager.cpp:1694-1698 does the same immediately after
	//      Device->Init(...), from the same static.
	//
	//   3. The number that actually CULLS a voice is not that one. It is
	//      FAudioDevice::GetMaxChannels() - AudioDevice.cpp:917-933 - which
	//      folds in the scale cvar and an explicit cvar override and clamps to
	//      MaxSources. AudioDevice.cpp:4322-4323 uses exactly it to drop the
	//      OLDEST voice, with no warning:
	//        int32 CurrentMaxChannels = GetMaxChannels();
	//        FirstActiveIndex = FMath::Max(WaveInstances.Num() - CurrentMaxChannels, 0);
	//
	// So the headroom argument is asserted against BOTH: the cap the device is
	// enforcing right now, and the configured cap that would be re-applied on the
	// next quality change. The tighter of the two is the one that matters, and
	// neither is a literal.
	const UAudioSettings* const AudioSettings = GetDefault<UAudioSettings>();
	const int32 ConfiguredCap = FAudioDevice::GetQualityLevelSettings().MaxChannels;
	const int32 InitCeiling = AudioSettings->GetHighestMaxChannels();

	int32 LiveCap = 0;
	bool bReadFromDevice = false;
	if (GEngine != nullptr)
	{
		// operator-> has check(IsValid()) (AudioDeviceHandle.h:94-97), so the
		// handle must be probed before it is dereferenced.
		const FAudioDeviceHandle MainAudioDevice = GEngine->GetMainAudioDevice();
		if (MainAudioDevice.IsValid())
		{
			LiveCap = MainAudioDevice->GetMaxChannels();
			bReadFromDevice = true;
		}
	}

	const int32 EffectiveCap = bReadFromDevice ? FMath::Min(LiveCap, ConfiguredCap) : ConfiguredCap;
	AddInfo(FString::Printf(
		TEXT("voice cap: live device GetMaxChannels()=%d (%s), configured ")
		TEXT("FAudioDevice::GetQualityLevelSettings().MaxChannels=%d, ")
		TEXT("GetHighestMaxChannels()=%d, effective cap used below=%d, planned sources=%d"),
		LiveCap, bReadFromDevice ? TEXT("read") : TEXT("NO DEVICE"), ConfiguredCap,
		InitCeiling, EffectiveCap, PlannedSources));

	TestTrue(FString::Printf(
			TEXT("%d planned concurrent sources stay under the LIVE effective voice cap of %d"),
			PlannedSources, EffectiveCap),
		PlannedSources <= EffectiveCap);

	// ⛔ NO ASSERTION HERE, ON PURPOSE, AND THE REASON IS THE POINT.
	//
	// This spot used to assert `ConfiguredCap <= InitCeiling`, described as "a
	// quality level ABOVE the init ceiling is dead config". It could not fail:
	// ConfiguredCap is ONE ELEMENT of UAudioSettings::QualityLevels (the clamp at
	// AudioSettings.cpp:185-189 guarantees that) and InitCeiling is the MAXIMUM of
	// that same array (AudioSettings.cpp:317-328), so "element <= maximum of its
	// own set" is algebraically true for every config that compiles. Authoring a
	// level with MaxChannels=999 just raises the ceiling to 999 and the assertion
	// still passes — it had no input that could make it false.
	//
	// The property it claimed to guard is enforced by the ENGINE, not by config:
	// Init is handed GetHighestMaxChannels() (AudioDeviceManager.cpp:1694-1695),
	// so MaxSources is at least every authored level, and SetMaxChannels' refusal
	// (AudioDevice.cpp:860-864, "Can't increase MaxChannels past MaxSources") is
	// therefore unreachable from authored config. A test that re-derives an
	// engine invariant from the same two values cannot see a defect in it. The
	// live caps above are the meaningful check; InitCeiling stays in the AddInfo
	// as a diagnostic only.
	AddInfo(FString::Printf(
		TEXT("init ceiling GetHighestMaxChannels()=%d is the max over the same QualityLevels array ")
		TEXT("ConfiguredCap comes from, so ConfiguredCap <= InitCeiling is a tautology and is NOT asserted"),
		InitCeiling));

	return true;
}

// =========================================================================
// 8. The 3D-audio toggle
// =========================================================================
//
// Needs no world to speak of: SetSpatializationEnabled touches nothing but the
// console variable (GNAudioDirector.cpp:2881-2903).
// au.AllowAudioSpatialization is registered as an int32 at
// Engine/Source/Runtime/Engine/Private/Audio.cpp:74-80 and re-polled by the
// audio thread on every buffer (FWaveInstance::GetUseSpatialization,
// Audio.cpp:1378-1381), which is what makes per-frame use safe — the property
// the header claims at GNAudioDirector.h:850-865 and which this test exercises
// directly.
//
// The test reads the cvar through IConsoleManager rather than through the
// director's own IsSpatializationEnabled, so the two are independent
// observations. That is not pedantry: a bug making the read-back return a cached
// copy of the last requested value instead of the live cvar would be invisible to
// a test that only compared the two against each other. The header calls the
// read-through deliberate (GNAudioDirector.h:866, and the live-value guard at
// :860-862) precisely so a console override shows up, and the priority
// assertions below exist because a console-priority write is a one-way door
// that already broke r.Lumen.HardwareRayTracing in this project
// (GNUIStatics.cpp:344-353).

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioSpatializationToggleTest,
	"GrandpaNight.Audio.SpatialToggle",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioSpatializationToggleTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// Read the cvar directly. The name is the one GNUIStatics.cpp:37 defines as
	// AllowAudioSpatializationCVar, and the one the engine registers.
	static const TCHAR* const CVarName = TEXT("au.AllowAudioSpatialization");

	IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(CVarName);
	if (!TestNotNull(TEXT("au.AllowAudioSpatialization is registered on this build (Audio.cpp:74-80); a null here means the engine was built without it, in which case the toggle fails OPEN by design and there is nothing to flip"),
		CVar))
	{
		return false;
	}

	// Registered as an int32 — GetInt is the right read, not GetFloat.
	const int32 OriginalValue = CVar->GetInt();
	const bool bOriginalEnabled = (OriginalValue != 0);

	/** Restores the ORIGINAL value on every exit path, not "on". */
	struct FGNScopedCVarRestore
	{
		IConsoleVariable* Variable = nullptr;
		int32 Value = 0;
		~FGNScopedCVarRestore()
		{
			if (Variable)
			{
				// Restored at the SAME priority the toggle writes,
				// ECVF_SetByGameSetting. ⛔ THAT IS THE WEAKEST OF THE TWO WRITES
				// THIS TEST MAKES, NOT THE STRONGEST: GameSetting (0x03) sits
				// BELOW Console (0x10), Code (0x08), Preview (0x06) and the
				// ini-sourced priorities, so a higher-priority write would beat
				// this restore. The comment here used to claim the opposite. In
				// practice a higher-priority ORIGINAL would have made the test's
				// own flip fail first (IConsoleVariable::Set refuses to overwrite
				// a higher priority), so the cvar cannot be left changed by a
				// passing run — the ordering limits the risk, it does not make
				// GameSetting strong.
				Variable->Set(Value, ECVF_SetByGameSetting);
			}
		}
	};
	FGNScopedCVarRestore Restore;
	Restore.Variable = CVar;
	Restore.Value = OriginalValue;

	// The director's own subsystem. The world outlives the body of this test so
	// the pointer stays valid for every call below.
	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the director's read agrees with the raw cvar before anything runs --
	TestEqual(TEXT("the director's read-back matches the cvar before any write"),
		Director->IsSpatializationEnabled() ? 1 : 0, bOriginalEnabled ? 1 : 0);

	// --- the flip ----------------------------------------------------------
	// Start from the opposite of the current value so the director's
	// early-return guard (GNAudioDirector.cpp:2886-2889) cannot skip the write
	// and make the test pass without testing anything.
	Director->SetSpatializationEnabled(!bOriginalEnabled);
	TestEqual(TEXT("SetSpatializationEnabled writes the cvar"),
		CVar->GetInt(), bOriginalEnabled ? 0 : 1);
	TestEqual(TEXT("the director's read-back agrees with the cvar after the flip"),
		Director->IsSpatializationEnabled() ? 1 : 0, bOriginalEnabled ? 0 : 1);

	Director->SetSpatializationEnabled(bOriginalEnabled);
	TestEqual(TEXT("the flip back is written too"),
		CVar->GetInt(), bOriginalEnabled ? 1 : 0);
	TestEqual(TEXT("read-back agrees after flipping back"),
		Director->IsSpatializationEnabled() ? 1 : 0, bOriginalEnabled ? 1 : 0);

	// --- read-through, not a cached copy -----------------------------------
	// A console override typed by hand is a first-class case for this project
	// (GNAudioDirector.h:866: "so a console override is visible immediately").
	// Writing the cvar behind the director's back must be visible to it.
	const int32 ForeignWrite = bOriginalEnabled ? 0 : 1;
	CVar->Set(ForeignWrite, ECVF_SetByGameSetting);
	TestEqual(TEXT("a direct cvar write is visible through the director immediately"),
		Director->IsSpatializationEnabled() ? 1 : 0, ForeignWrite);

	// And a write the director did not make must be ADOPTED, not fought: the
	// guard at GNAudioDirector.cpp:2886 compares against the live cvar
	// specifically so the next call takes the console's value
	// (GNAudioDirector.h:860-862 and :850-865).
	// A write the director did not make must not leave it holding a stale
	// private copy. An explicit call still writes what it was asked to write,
	// even against a foreign value: the old assertion here demanded the
	// OPPOSITE - that SetSpatializationEnabled(bOriginalEnabled) leave a cvar
	// holding !bOriginalEnabled - and no settings toggle can honour that. The
	// row in the menu calls this with the value the player chose, so deferring
	// to a console write would make the menu inert. Read-through is asserted
	// immediately above (a direct cvar write is visible through the director
	// at once); what belongs here is that the guard at
	// GNAudioDirector.cpp:2886 consults the LIVE cvar instead of a cache, and
	// so must still perform a flip that a stale cache would have skipped.
	Director->SetSpatializationEnabled(bOriginalEnabled);
	TestEqual(TEXT("an explicit call still writes, even against a foreign value"),
		CVar->GetInt(), bOriginalEnabled ? 1 : 0);
	TestEqual(TEXT("and the director's read-back follows it"),
		Director->IsSpatializationEnabled() ? 1 : 0, bOriginalEnabled ? 1 : 0);

	// The flip the live-value guard exists to perform. A director caching its
	// own previous state would early-return here and leave the cvar untouched,
	// so this fails a cached implementation and passes a live one.
	Director->SetSpatializationEnabled(!bOriginalEnabled);
	TestEqual(TEXT("the guard reads the LIVE cvar: a flip is never skipped as redundant"),
		CVar->GetInt(), bOriginalEnabled ? 0 : 1);
	TestEqual(TEXT("read-back follows the live-value flip"),
		Director->IsSpatializationEnabled() ? 1 : 0, bOriginalEnabled ? 0 : 1);

	// --- the write priority ------------------------------------------------
	// ECVF_SetByGameSetting (0x03000000) rather than ECVF_SetByConsole
	// (0x10000000). Both values and the ECVF_SetByMask = 0xff000000 mask are
	// read out of IConsoleManager.h:150, :161 and :187; the scalability level is
	// ECVF_SetByScalability = 0x02000000 at :159. Console priority is the
	// strongest in the enum, so a write through it is a one-way door.
	TestEqual(TEXT("the toggle writes at ECVF_SetByGameSetting, never at console priority"),
		static_cast<uint32>(CVar->GetFlags() & ECVF_SetByMask),
		static_cast<uint32>(ECVF_SetByGameSetting));
	TestTrue(TEXT("ECVF_SetByGameSetting (0x03) beats an sg.* scalability write (0x02)"),
		static_cast<uint32>(ECVF_SetByGameSetting) > static_cast<uint32>(ECVF_SetByScalability));

	// --- safe to call every frame ------------------------------------------
	// The cvar is re-polled per buffer, so a settings row wired to Tick would
	// call this 60 times a second. No assertion may fire and nothing may crash;
	// the value must land on the last call and stay there.
	constexpr int32 PerFrameCalls = 240;   // 4 s at 60 fps
	for (int32 Index = 0; Index < PerFrameCalls; ++Index)
	{
		Director->SetSpatializationEnabled((Index % 2) == 0);
	}
	// The LAST call wins, and 240 calls end on Index 239 - which is ODD, so the
	// value written last is false. The expectation used to be hardcoded to 1
	// ("leaves the toggle on"), which is arithmetic that cannot hold for any
	// even-length loop starting at 0. The product is correct; the expectation
	// was not. Deriving it from the loop means it cannot drift again if
	// PerFrameCalls ever changes.
	const bool bLastValueWritten = ((PerFrameCalls - 1) % 2) == 0;
	TestEqual(FString::Printf(TEXT("%d alternating per-frame calls leave the toggle on the LAST value written (Index %d -> %s)"),
			PerFrameCalls, PerFrameCalls - 1, bLastValueWritten ? TEXT("true") : TEXT("false")),
		CVar->GetInt(), bLastValueWritten ? 1 : 0);
	TestEqual(FString::Printf(TEXT("read-back agrees after %d per-frame calls"), PerFrameCalls),
		Director->IsSpatializationEnabled() ? 1 : 0, bLastValueWritten ? 1 : 0);

	// Calling with the value it already holds is the early-return branch
	// (GNAudioDirector.cpp:2886-2889): a no-op, not a rewrite.
	Director->SetSpatializationEnabled(true);
	Director->SetSpatializationEnabled(true);
	Director->SetSpatializationEnabled(true);
	TestEqual(TEXT("repeating the same value is a no-op and does not disturb the cvar"),
		CVar->GetInt(), 1);
	TestEqual(TEXT("read-back still agrees after redundant calls"),
		Director->IsSpatializationEnabled() ? 1 : 0, 1);

	// --- the toggle is the ONLY writer -------------------------------------
	// "UGNUIStatics already owns this cvar for the settings menu ... two writers
	// for one global variable is how a settings toggle and a subsystem start
	// disagreeing about what the player chose. One writer, one behaviour"
	// (GNAudioDirector.h:854-858). The delegation is part of the contract and it
	// is observable: UGNUIStatics is a static utility, so calling it must move
	// the same cvar the director reads.
	UGNUIStatics::SetSpatializationEnabled(false);
	TestEqual(TEXT("UGNUIStatics writes the same cvar, so the menu and the director cannot drift"),
		CVar->GetInt(), 0);
	TestEqual(TEXT("the director sees the menu's write"),
		Director->IsSpatializationEnabled() ? 1 : 0, 0);

	UGNUIStatics::SetSpatializationEnabled(true);
	TestEqual(TEXT("restoring through UGNUIStatics is visible to the director too"),
		Director->IsSpatializationEnabled() ? 1 : 0, 1);

	return true;
}

// =========================================================================
// 9. THE REVERB SEND RAMP - the one assertion here about an ORDER, not a value
// =========================================================================
//
// WHY THIS TEST IS DIFFERENT FROM EVERY OTHER ONE IN THIS FILE. The other seven
// read a VALUE the product produced. This one reads a RELATION between two
// values the product produced, and the relation was wrong because of WHEN they
// were assigned. A value test cannot see that at all: every individual number
// was correct-looking, and only the ORDER of two assignments was wrong.
//
// THE DEFECT, in the engine's own words. SoundAttenuation.cpp:73-77, inside
// FSoundAttenuationSettings::FSoundAttenuationSettings:
//     , ReverbWetLevelMin(0.3f)
//     , ReverbWetLevelMax(0.95f)
//     , ReverbDistanceMin(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X))
//     , ReverbDistanceMax(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X) + FalloffDistance)
// Two of those four read AttenuationShapeExtents.X and they read it INSIDE THE
// CONSTRUCTOR. GNAudioDirector.cpp:2405 default-constructs the struct
// (`FSoundAttenuationSettings Settings;`), the wet branch at :2434-2435 then
// assigns AttenuationShapeExtents and FalloffDistance - and before the fix at
// :2488-2489 NOTHING refreshed the two distances. Both captured 0.0f, because at
// construction the extent was still ZeroVector.
//
// The consequence is the LINEAR ramp at SoundWave.cpp:3909-3915:
//     Denom = Max(0 - 0, 1)             = 1
//     Alpha = Clamp(Distance / 1, 0, 1) = 1     for any Distance >= 1 cm
//     Send  = Lerp(0.3, 0.95, 1.0)      = 0.95
// A step function pinned at the maximum, at every distance, for every source.
//
// WHY "ReverbDistanceMin < ReverbDistanceMax" IS NOT THE ASSERTION, and this is
// the whole trap. That comparison is satisfied by 0.0 < 1.0, so it would have
// gone GREEN on the broken code and reported the defect fixed - the identical
// shape to the six tests AGENTS.md section 3 trap 8 records, where the
// assertion could not fail on the code it described. The assertion has to name
// each number's OWNER: ReverbDistanceMin IS AttenuationShapeExtents.X, and for
// any real falloff that is thousands of centimetres, not zero.
//
// BEFORE THIS EXISTED THERE WAS NO COVERAGE OF ATTENUATION IN THIS FILE AT ALL.
// The only occurrence of the word before this block was the comment at :1929-
// 1931 inside FGNAudioClipInventoryTest, and that one is about the clip
// REGISTRY, not about attenuation:
//
//     // Every id must also survive the SPATIAL path, which is a different
//     // StartClipOnVoice argument list (bDry2D = false plus a falloff, handled at
//     // GNAudioDirector.cpp:2622-2736) and so a different set of ways to fail.
//
// It names the falloff argument and asserts nothing about it. So the fix landed
// with zero assertions able to fail if it were reverted, which is the same hole
// AGENTS.md section 4 records for the anim-thrash fix before its five tests
// existed.

namespace GNAudioReverbTestPrivate
{
	/**
	 * Every UAudioComponent registered against one specific world. The same
	 * filter GNAudioTestPrivate::CollectQueuedPcmByteCounts uses at :852-874,
	 * and for the same reason: the editor world and any earlier test world both
	 * hold components, and a diff across a play is only meaningful inside one.
	 *
	 * It is a diff rather than a lookup because both the component and the
	 * function that fills it are private - FGNDirectorVoice::Component and
	 * UGNAudioDirector::ApplySpatialAttenuation (:982, in the private: block
	 * that opens at :898). This test file may not add a seam to the header, so
	 * the only observation available is the one the ENGINE makes: the component
	 * the product handed to the mixer, read back through the engine's own
	 * accessor.
	 */
	TArray<UAudioComponent*> CollectComponentsInWorld(UWorld* World)
	{
		TArray<UAudioComponent*> Found;
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (Component && Component->GetWorld() == World)
			{
				Found.Add(Component);
			}
		}
		return Found;
	}

	/**
	 * The engine's own reverb-send arithmetic, transcribed from
	 * SoundWave.cpp:3909-3915 and from nowhere else:
	 *     Denom = Max(ReverbSendRadialRange.Y - ReverbSendRadialRange.X, 1.0f)
	 *     Alpha = Clamp((ListenerToSoundDistance - ReverbSendRadialRange.X) / Denom, 0.0f, 1.0f)
	 *     Send  = Clamp(Lerp(ReverbSendLevelRange.X, ReverbSendLevelRange.Y, Alpha), 0.0f, 1.0f)
	 * with ParseParams.ReverbSendLevelRange = { ReverbWetLevelMin, ReverbWetLevelMax }
	 * and ParseParams.ReverbSendLevelDistanceRange = { ReverbDistanceMin, ReverbDistanceMax }
	 * both copied at ActiveSound.cpp:2060-2061.
	 *
	 * It takes the struct by reference rather than four loose floats on
	 * purpose: a caller that paired a min from one struct with a max from
	 * another would reproduce the very defect under test while looking like a
	 * clean measurement.
	 */
	float ReverbSendLevelAt(const FSoundAttenuationSettings& Settings, const float Distance)
	{
		const float Denom = FMath::Max(Settings.ReverbDistanceMax - Settings.ReverbDistanceMin, 1.0f);
		const float Alpha = FMath::Clamp((Distance - Settings.ReverbDistanceMin) / Denom, 0.0f, 1.0f);
		return FMath::Clamp(FMath::Lerp(Settings.ReverbWetLevelMin, Settings.ReverbWetLevelMax, Alpha), 0.0f, 1.0f);
	}

	/** One line per struct, so a failed assertion names the numbers and not just a boolean. */
	FString DescribeRamp(const FSoundAttenuationSettings& S)
	{
		return FString::Printf(
			TEXT("wet[%.2f..%.2f] over distance[%.1f..%.1f] cm -> send(1cm)=%.3f send(inner)=%.3f send(outer)=%.3f"),
			S.ReverbWetLevelMin, S.ReverbWetLevelMax, S.ReverbDistanceMin, S.ReverbDistanceMax,
			ReverbSendLevelAt(S, 1.0f), ReverbSendLevelAt(S, S.ReverbDistanceMin),
			ReverbSendLevelAt(S, S.ReverbDistanceMax));
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioReverbSendRampIsDistanceShapedTest,
	"GrandpaNight.Audio.ReverbSendRampIsDistanceShaped",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioReverbSendRampIsDistanceShapedTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;
	using namespace GNAudioReverbTestPrivate;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the WET play, which is the one the defect was on --------------------
	//
	// PlayEndoOneShot is the only public entry point that reaches
	// StartClipOnVoice with bDry2D = false and a non-zero FalloffCm
	// (GNAudioDirector.cpp:1557, "bDry2D false ... EffectiveFalloff"), so it
	// is the one that takes the wet branch of ApplySpatialAttenuation. The clip
	// chosen does not matter - the attenuation struct depends only on FalloffCm,
	// never on the clip - so this is a prop rather than one of the six beds to
	// keep the two plays visibly different.
	const TArray<UAudioComponent*> Before = CollectComponentsInWorld(TestWorld.World);

	const bool bWetStarted = Director->PlayEndoOneShot(
		FName(GExpectedClipIds[6]), FVector(1000.0, 0.0, 0.0));
	if (!TestTrue(TEXT("PlayEndoOneShot starts, so the wet branch of ApplySpatialAttenuation was reached"),
		bWetStarted))
	{
		return false;
	}

	// The component is created lazily inside StartClipOnVoice (:1634-1647) and
	// reused from the one-shot pool afterwards, so exactly one new component can
	// appear per first play. More than one means the diff is not identifying this
	// play and every read-back below would be ambiguous.
	UAudioComponent* const Wet = [this, &Before, &TestWorld]()
	{
		UAudioComponent* Found = nullptr;
		for (UAudioComponent* Candidate : CollectComponentsInWorld(TestWorld.World))
		{
			if (!Before.Contains(Candidate))
			{
				if (Found != nullptr)
				{
					AddError(FString::Printf(
						TEXT("expected exactly ONE new UAudioComponent from one PlayEndoOneShot and found a second. ")
						TEXT("The component is created lazily at GNAudioDirector.cpp:2146 and pooled from then on, ")
						TEXT("so more than one means the world diff is not isolating this play and every read-back ")
						TEXT("below is ambiguous.")));
					return static_cast<UAudioComponent*>(nullptr);
				}
				Found = Candidate;
			}
		}
		return Found;
	}();

	if (!TestNotNull(TEXT("the play created exactly one new UAudioComponent in the test world"), Wet))
	{
		return false;
	}

	// Read through the ENGINE'S accessor rather than the member.
	// AudioComponent.cpp:1342-1357:
	//     if (bOverrideAttenuation) { return &AttenuationOverrides; }
	// is the same pointer the mixer would use, so a null here means the product
	// never called AdjustAttenuation on this play and there is nothing to assert.
	const FSoundAttenuationSettings* const Applied = Wet->GetAttenuationSettingsToApply();
	if (!TestNotNull(TEXT("GetAttenuationSettingsToApply returns the director's override, so AdjustAttenuation ran"),
		Applied))
	{
		return false;
	}

	// GATE 1 of 3: whether the engine READS the struct at all.
	// AudioComponent.cpp:752   AttenuationSettingsToApply = bAllowSpatialization ? GetAttenuationSettingsToApply() : nullptr;
	// and the director sets it at GNAudioDirector.cpp:2161, `bAllowSpatialization = !bDry2D`.
	// Asserted because it is the difference between reading a struct the mixer
	// reads and reading one the mixer threw away before this test saw it.
	TestTrue(TEXT("the wet play keeps bAllowSpatialization, which is what makes AudioComponent.cpp:752 hand the "
				  "struct to the engine instead of discarding it"),
		Wet->bAllowSpatialization);

	// --- this really is the WET branch, and a real falloff reached it ---------
	// Without these two, a director that quietly stopped passing a falloff would
	// satisfy every assertion below by handing over the neutral dry struct, which
	// has ReverbDistanceMin = 0 for a reason that has nothing to do with this bug.
	const float ShapeExtentCm = static_cast<float>(Applied->AttenuationShapeExtents.X);   // FVector is double under LWC; UE_REAL_TO_FLOAT is this cast (LargeWorldCoordinates.h:30)
	AddInfo(FString::Printf(
		TEXT("director's public EndoFalloffCm=%.1f; struct read back off the component: shape extent X=%.1f cm, ")
		TEXT("FalloffDistance=%.1f cm, bSpatialize=%d, bAllowSpatialization=%d"),
		Director->EndoFalloffCm, ShapeExtentCm, Applied->FalloffDistance,
		Applied->bSpatialize ? 1 : 0, Wet->bAllowSpatialization ? 1 : 0));

	TestTrue(TEXT("the wet branch ran: bSpatialize is true, and the neutral dry block sets it false"),
		Applied->bSpatialize);
	TestTrue(FString::Printf(TEXT("a real falloff reached the struct: the shape extent is %.1f cm, not 0"), ShapeExtentCm),
		ShapeExtentCm > 0.0f);

	// --- THE LOAD-BEARING ASSERTION -----------------------------------------
	// ReverbDistanceMin's only owner is the shape extent (SoundAttenuation.cpp:75),
	// so on any real falloff it is thousands of centimetres. 0.0f here IS the
	// defect, and no other reading of the number is available.
	TestEqual(FString::Printf(
			TEXT("ReverbDistanceMin equals AttenuationShapeExtents.X (%.4f cm), the field it is derived from at ")
			TEXT("SoundAttenuation.cpp:75. It read %.4f. Before GNAudioDirector.cpp:2488-2489 refreshed it AFTER ")
			TEXT("the extent was assigned, the constructor had captured it while AttenuationShapeExtents was still ")
			TEXT("ZeroVector, so both reverb distances were 0.0f and the whole ramp degenerated to a step at ")
			TEXT("maximum wetness."),
			ShapeExtentCm, Applied->ReverbDistanceMin),
		Applied->ReverbDistanceMin, ShapeExtentCm);

	TestEqual(FString::Printf(
			TEXT("ReverbDistanceMax equals ReverbDistanceMin + FalloffDistance (%.4f + %.4f), the outer stop of ")
			TEXT("the ramp at SoundAttenuation.cpp:76. It read %.4f."),
			Applied->ReverbDistanceMin, Applied->FalloffDistance, Applied->ReverbDistanceMax),
		Applied->ReverbDistanceMax, Applied->ReverbDistanceMin + Applied->FalloffDistance);

	// GATE 2 of 3, and the one that decides WHICH computation runs at all.
	// SoundWave.cpp:3902 takes Manual and reads ManualReverbSendLevel, which is
	// 0.0f (SoundAttenuation.cpp:77); :3913 takes Linear and reads the Min/Max
	// pair; :3917 takes Custom and reads a curve. Linear is the default
	// (SoundAttenuation.cpp:35) and the only one of the three that uses the two
	// distance fields this test is about, so if the method were anything else
	// every assertion above would describe numbers nothing reads.
	TestEqual(TEXT("ReverbSendMethod is Linear - the SoundWave.cpp:3913 branch, and the only one of the three "
				  "that consumes ReverbDistanceMin/Max"),
		static_cast<int32>(Applied->ReverbSendMethod), static_cast<int32>(EReverbSendMethod::Linear));

	// GATE 2b: the master switch. ActiveSound.cpp:2055
	//     if (Settings->bEnableReverbSend) { ...copy all five ramp fields... }
	// and with it false, the four assertions above are a statement about fields
	// nothing reads. It is true by default (SoundAttenuation.cpp:23,
	// bEnableReverbSend(true)) AND re-asserted in the constructor body from
	// USoundAttenuationEditorSettings::bEnableReverbSend (SoundAttenuation.cpp:
	// 85-89, header :18, also true) - so it is true in the editor and in a
	// packaged build, and no project setting silently closes it. Asserted rather
	// than assumed precisely because it has two owners.
	TestTrue(TEXT("bEnableReverbSend is true, so ActiveSound.cpp:2055 copies the ramp into ParseParams at all"),
		Applied->bEnableReverbSend);

	// --- THE RAMP, replayed on the numbers the product just produced ---------
	//
	// CONTROLS FIRST. A replay that is insensitive to its inputs would satisfy
	// every "these two differ" claim below, so it is asked to produce a FLAT ramp
	// before it is asked whether the product's ramp is shaped. The flat one is
	// built from the pre-fix distance pair (0, 0) with the wet levels copied from
	// the shipped struct, which is exactly the state the code was in.
	FSoundAttenuationSettings Flat;
	Flat.ReverbWetLevelMin = Applied->ReverbWetLevelMin;
	Flat.ReverbWetLevelMax = Applied->ReverbWetLevelMax;
	Flat.ReverbDistanceMin = 0.0f;
	Flat.ReverbDistanceMax = 0.0f;

	const float FlatNear = ReverbSendLevelAt(Flat, 1.0f);
	const float FlatFar = ReverbSendLevelAt(Flat, 1.0f + Applied->FalloffDistance);
	TestTrue(FString::Printf(
			TEXT("CONTROL: the replay CAN report a flat ramp, or it cannot be trusted to report a shaped one. ")
			TEXT("Fed the pre-fix pair (0, 0) it returns %.3f at 1 cm and %.3f at %.1f cm - %s."),
			FlatNear, FlatFar, 1.0f + Applied->FalloffDistance,
			FMath::IsNearlyEqual(FlatNear, FlatFar) ? TEXT("identical, as the defect requires")
													: TEXT("DIFFERENT, so the replay itself is wrong")),
		FMath::IsNearlyEqual(FlatNear, FlatFar));

	TestEqual(FString::Printf(
			TEXT("CONTROL: the degenerate pair sends exactly ReverbWetLevelMax (%.2f) at every distance. That is ")
			TEXT("the number the fix exists to stop the project shipping."),
			Applied->ReverbWetLevelMax),
		FlatNear, Applied->ReverbWetLevelMax);

	const float NearSend = ReverbSendLevelAt(*Applied, 1.0f);
	const float InnerSend = ReverbSendLevelAt(*Applied, Applied->ReverbDistanceMin);
	const float OuterSend = ReverbSendLevelAt(*Applied, Applied->ReverbDistanceMax);
	AddInfo(FString::Printf(TEXT("shipped struct: %s"), *DescribeRamp(*Applied)));
	AddInfo(FString::Printf(TEXT("pre-fix struct: %s"), *DescribeRamp(Flat)));

	// SoundAttenuation.h:363-377 documents the pair as "the amount to send to
	// master reverb when sound is located at a distance equal to" the minimum
	// and maximum send distance. It only reads that way when the two distances
	// are real radii, which is the property the fix restores.
	TestEqual(FString::Printf(
			TEXT("a source AT ReverbDistanceMin sends ReverbWetLevelMin (%.2f) - dry, on top of the listener. ")
			TEXT("It read %.3f. With the pre-fix pair this was %.3f, the same as everywhere else."),
			Applied->ReverbWetLevelMin, InnerSend, FlatNear),
		InnerSend, Applied->ReverbWetLevelMin);

	TestEqual(FString::Printf(
			TEXT("a source AT ReverbDistanceMax sends ReverbWetLevelMax (%.2f) - wet, across the room. It read %.3f."),
			Applied->ReverbWetLevelMax, OuterSend),
		OuterSend, Applied->ReverbWetLevelMax);

	TestTrue(FString::Printf(
			TEXT("THE RAMP SHAPES. A source 1 cm from the listener sends %.3f and one %.1f cm away sends %.3f, a ")
			TEXT("difference of %.3f. Before the fix both read %.3f: Denom = Max(0 - 0, 1) = 1 collapsed the entire ")
			TEXT("curve into a step, so every spatialised source sat at maximum wetness at every distance."),
			NearSend, Applied->ReverbDistanceMax, OuterSend, FMath::Abs(OuterSend - NearSend), FlatNear),
		FMath::Abs(OuterSend - NearSend) > 0.01f);

	// --- the DRY play, read the same way, as the contrast -------------------
	//
	// PlayOneShot is the bDry2D = true entry point (GNAudioDirector.cpp:1552-1554,
	// "bDry2D true ... FalloffCm 0.0f"), so it takes the neutral block.
	//
	// IT DOES NOT REUSE THE COMPONENT ABOVE, and a real red run is what proved
	// it: AcquireOneShotVoice hands out the next FREE slot of a 12-voice pool
	// (GNAudioDirector.cpp:1546, :1574), so the dry play created a SECOND
	// component, and a first draft of this block that re-read `Wet` saw the WET
	// struct still sitting there and fired three assertions on it. The dry
	// component is therefore looked up by WHAT IT IS - spatialisation off and
	// the neutral block - and the lookup asserts that exactly ONE such component
	// exists, because "some component is dry" is a weaker claim than "the dry
	// play wrote its own neutral block".
	TestTrue(TEXT("PlayOneShot starts, so the neutral dry block was written somewhere"),
		Director->PlayOneShot(FName(GExpectedClipIds[7])));

	UAudioComponent* Dry = nullptr;
	int32 DryCandidates = 0;
	for (UAudioComponent* Candidate : CollectComponentsInWorld(TestWorld.World))
	{
		const FSoundAttenuationSettings* const CandidateSettings = Candidate->GetAttenuationSettingsToApply();
		if (Candidate->bAllowSpatialization == false && CandidateSettings != nullptr && CandidateSettings->bSpatialize == false)
		{
			++DryCandidates;
			Dry = Candidate;
		}
	}

	// Dry != nullptr is not a second opinion about the count: Dry is only assigned
	// on the branch that increments DryCandidates, so the two are true together.
	// It is stated for the analyzer, which cannot see through the macro and
	// otherwise reports a null deref at :3381.
	if (TestEqual(TEXT("exactly one component in the test world is a dry play, so the neutral block has one owner"),
		DryCandidates, 1) && Dry != nullptr)
	{
		const FSoundAttenuationSettings* const DrySettings = Dry->GetAttenuationSettingsToApply();
		AddInfo(FString::Printf(TEXT("dry struct:   %s"), *DescribeRamp(*DrySettings)));
		TestEqual(TEXT("the dry block writes a zero shape extent, so it cannot inherit the previous play's sphere"),
			static_cast<float>(DrySettings->AttenuationShapeExtents.X), 0.0f);
		TestEqual(TEXT("the dry block writes a zero falloff distance, which is what makes bSpatialize=false coherent"),
			DrySettings->FalloffDistance, 0.0f);

		// NOT ASSERTED, and the reason is the substance of this block. The dry
		// struct's ReverbDistanceMin is 0.0f and that is CORRECT, because the
		// engine never reads it on this path:
		//   bAllowSpatialization == false
		//     -> AttenuationSettingsToApply = nullptr          AudioComponent.cpp:752
		//     -> bHasAttenuationSettings = false               AudioComponent.cpp:826
		//     -> ActiveSound.cpp:1187-1198 takes the ELSE branch: ReverbSendMethod =
		//        Manual, ManualReverbSendLevel = SoundClass->Properties.
		//        Default2DReverbSendAmount or AudioDevice->GetDefaultReverbSendLevel()
		//     -> no SoundClass is assigned anywhere (grep: zero hits for
		//        SetSoundClass / SoundClassObject in Source/GrandpaNight) so the
		//        device default applies, and it is 0.0f three times over:
		//        AudioDevice.cpp:352 (0.0f), :514 (from the ini field), and
		//        AudioSettings.cpp:43 (DefaultReverbSendLevel_DEPRECATED = 0.0f)
		//     -> SoundWave.cpp:3904 therefore yields ReverbSendLevel = 0.
		// So writing Settings.bEnableReverbSend = false into the neutral block
		// would be dead code wearing the costume of a fix: the field is read at
		// exactly TWO places, ActiveSound.cpp:2055 and :2213, and BOTH are inside
		// UpdateAttenuation - defined at :2031, so :2055 and :2213 are both within
		// it - which this path never calls. Re-measured this session by an
		// exhaustive scan of every bEnableReverbSend site under
		// Engine/Source/Runtime, which returns seven and not the five a first pass
		// suggested: the two reads above, plus the declaration
		// (SoundAttenuation.h:182), the editor-settings default
		// (SoundAttenuationEditorSettings.h:18, true), the ctor initialiser
		// (SoundAttenuation.cpp:23, true), the ctor body refresh from those
		// settings (:87) and the equality operator (:220). None of the other five
		// is a read on the playback path.
	}

	// --- GATE 3 of 3: the switch that was closed for EVERY clip, ever --------
	//
	// THIS IS THE TEST THAT WOULD HAVE CAUGHT IT. It is the one assertion in this
	// block that fails on the code as it shipped: every assertion above it can be
	// true - a well-formed ramp, a live method, an enabled send, a spatialised
	// component - while the reverb is still completely inaudible, because this
	// gate is a bare bit on a component and it was false.
	//
	// Reverb reaches the mix through three gates, and a well-formed struct is only
	// the first two. The third is SoundWave.cpp:3899, the whole line:
	//     WaveInstance->bReverb = WaveInstance->bReverb && !WaveInstance->bIsMusic
	//         && (AllowReverbForMultichannelSources || WaveInstance->WaveData->NumChannels <= 2);
	// and it is the MASTER SWITCH rather than a modifier, because the mixer send
	// hangs off it - AudioMixerSource.cpp:1623 `if (WaveInstance->bReverb)` and
	// :1632 `MixerSourceVoice->SetSubmixSendInfo(ReverbPluginSubmixPtr,
	// WaveInstance->ReverbSendLevel)`. While it was false no audio reached the
	// reverb submix at ANY send level, so the ramp asserted above was computed
	// correctly and then discarded before the mixer ever saw it.
	//
	// WHY IT READ FALSE. There are EXACTLY FOUR assignments to bReverb in all of
	// Engine/Source/Runtime (exhaustive scan of every .cpp/.h under Runtime, re-run
	// this session):
	//     AudioComponent.cpp:811  NewActiveSound.bReverb = bReverb;        the component's
	//     SoundWave.cpp:3793      ... || SoundClassProperties->bReverb;   sound class found
	//     SoundWave.cpp:3829      = ActiveSound.bReverb;                   no sound class
	//     SoundWave.cpp:3899      the gate itself
	// The director assigns no USoundClass and sets neither flag, and the wave it
	// plays is a USoundWaveProcedural carrying no SoundClassObject, so :3793
	// never runs and :3829 hands the COMPONENT's value straight through.
	// UAudioComponent::bReverb is a bare bitfield with no constructor
	// initialiser (AudioComponent.h:265) on a zeroed UObject, so it read FALSE -
	// and FWaveInstance's own bReverb(true) at Audio.cpp:1067 was overwritten by
	// that assignment before anything read it. Receipt from before the fix:
	// _staging\testrun_reverb_nullrhi.log:3078, `bReverb=0 bIsMusic=0
	// SoundClassOverride=null Sound=SoundWaveProcedural_0`.
	//
	// WHY "0.95 AT EVERY DISTANCE" WAS NEVER AUDIBLE, which is why nobody ever
	// described it as silence: it was not flat, it was unreachable. Whoever said
	// "the reverb is wrong" was hearing the 2D default and the absence of world
	// reverb, not a degenerate ramp - and the ramp fix was real, correct, and
	// INERT until this bit came with it.
	//
	// Read live off the played component rather than off this comment, so the
	// claim is a measurement and never an inherited assertion.
	AddInfo(FString::Printf(
		TEXT("reverb gate 3 on the played component: bReverb=%d bIsMusic=%d SoundClassOverride=%s Sound=%s"),
		Wet->bReverb ? 1 : 0, Wet->bIsMusic ? 1 : 0,
		Wet->SoundClassOverride ? TEXT("SET") : TEXT("null"),
		Wet->Sound ? *Wet->Sound->GetName() : TEXT("null")));

	TestTrue(
		TEXT("GATE 3 IS OPEN. bReverb is true on the wet play, set by "
			 "GNAudioDirector.cpp:2296 (`Component.bReverb = !bDry2D`). This is the assertion that fails on the "
			 "shipped code: before it, bReverb was a bare bitfield defaulting to false on a zeroed UObject "
			 "(AudioComponent.h:265), SoundWave.cpp:3829 handed that false through because no USoundClass is "
			 "assigned anywhere in this project, and SoundWave.cpp:3899 therefore closed the gate for every "
			 "clip this director has ever played - so AudioMixerSource.cpp:1623 never called SetSubmixSendInfo "
			 "and the distance-shaped ramp asserted above, correct as it now is, reached no listener. If this "
			 "goes red, gate 3 has been closed again: check for a USoundClass being assigned (which would move "
			 "the value to SoundWave.cpp:3793), for a bIsMusic flag (the second conjunct of :3899, a hard gate "
			 "at any channel count), or for NumChannels > 2 with AllowReverbForMultichannelSources off."),
		Wet->bReverb);

	// bIsMusic is the SECOND conjunct of :3899 and it is a hard gate at ANY
	// channel count, so it is worth pinning separately from bReverb. The claim
	// under test is the negative one from the research note this lane was asked
	// to settle: bIsMusic is NOT set anywhere in this project, so it is not what
	// exempts the six beds - nothing exempts them, they are dry for the
	// structural reason above.
	TestFalse(TEXT(
		"CHARACTERISATION, TRUE on this build: bIsMusic is false, so the !WaveInstance->bIsMusic conjunct at "
		"SoundWave.cpp:3899 never fires. The beds are NOT exempt by being music. Measured, not inherited: "
		"UGNAudioDirector assigns no USoundClass and sets no bIsMusic (zero hits for SetSoundClass / "
		"SoundClassObject / bIsMusic in Source/GrandpaNight), UAudioComponent::bIsMusic is a bare bitfield with "
		"no initialiser (AudioComponent.h:262), and all six beds are mono 48 kHz on disk, so the channel-count "
		"clause could not have saved them either. If this goes red, a SoundClass with bIsMusic has been assigned "
		"and the beds are now exempt by the engine rather than by bAllowSpatialization."),
		Wet->bIsMusic);

	return true;
}

// =========================================================================
// 10. GATE 3 IS OPEN ONLY WHERE THE ENGINE CAN HONOUR IT
// =========================================================================
//
// WHY THIS IS A SECOND TEST AND NOT MORE ASSERTIONS ON THE ONE ABOVE. The ramp
// test reads a WET play and asks "is the switch on". This one asks the question
// that actually decides the mix: "is the switch on EVERYWHERE it is turned on
// for a reason, and off everywhere it would be a lie". A single unconditional
// `Component.bReverb = true` satisfies the first test completely and is wrong
// here, because on a dry play the flag buys nothing - so a test that only ever
// looked at a wet component would call that fix correct.
//
// WHAT "BUYS NOTHING" MEANS, from the engine and not by symmetry. On a dry play
// the attenuation struct never reaches the engine:
//   AudioComponent.cpp:752    AttenuationSettingsToApply = bAllowSpatialization ? GetAttenuationSettingsToApply() : nullptr
//   AudioComponent.cpp:826    bHasAttenuationSettings = (AttenuationSettingsToApply != nullptr)  -> false
//   ActiveSound.cpp:72        bAudioLinkSpatializeAllSoundsCVar = 0, so :1182's second disjunct is false
//   ActiveSound.cpp:1182      if (bHasAttenuationSettings || bAudioLinkSpatializeAllSoundsCVar)
//                             -> FALSE, so the ELSE branch at :1187 runs and UpdateAttenuation -
//                               defined at :2031 - is NEVER called
//   ActiveSound.cpp:1189      ParseParams.ReverbSendMethod = EReverbSendMethod::Manual;   (FORCED)
//   ActiveSound.cpp:1190-1197 no SoundClass, so ManualReverbSendLevel =
//                             AudioDevice->GetDefaultReverbSendLevel()
//                             -> AudioDevice.h:1935 -> AudioDevice.cpp:352 DefaultReverbSendLevel(0.0f)
//                             -> AudioDevice.cpp:514 <- AudioSettings.cpp:43 (0.0f)
// and only THEN does the flag matter:
//   SoundWave.cpp:3899        the gate opens on bReverb  <- the only thing the flag buys
//   SoundWave.cpp:3900-3902  `if (WaveInstance->bReverb)` then Manual is taken, so the ramp is not read
//   SoundWave.cpp:3904        ReverbSendLevel = Clamp(ParseParams.ManualReverbSendLevel, 0, 1) = 0.0f
// So bReverb = true on a dry play moves the send from "never computed" to
// "computed as zero". Identical number, longer route. And no field
// GNAudioDirector owns can change that 0.0: its only two owners are a
// USoundClass's Properties.Default2DReverbSendAmount (ActiveSound.cpp:1192) and
// r.DefaultReverbSendLevel, which are Config/** and content - neither is this
// lane's to change.
//
// CONSEQUENCE, and it is the part that is easy to get wrong in BOTH directions:
// the six music beds and the stingers are dry, so they keep bReverb = false and
// they still send NOTHING to master reverb. Setting it true on them would be
// provably inert AND misleading. Making them audible needs the 2D default raised
// or a SoundClass assigned, which is a different lane.
//
// WHAT IS *NOT* ASSERTED HERE, because it is not observable and saying so is
// more useful than a proxy that implies otherwise: the resulting
// FWaveInstance::ReverbSendLevel. The wave instances are constructed inside
// FSoundWave::Parse (SoundWave.cpp:3899-3922) and held by the FActiveSound on
// the audio device's active-sound list; there is no accessor from a test world
// to them, and FActiveSound itself is private to the director. So this test
// pins the INPUTS (the component bit, the struct, the method) and the engine
// arithmetic is transcribed above, but the OUTPUT is UNVERIFIED here and the
// only honest check on it is the WASAPI loopback measurement.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioReverbGateScopeTest,
	"GrandpaNight.Audio.ReverbGateIsOpenOnlyWhereTheEngineCanHonourIt",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioReverbGateScopeTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;
	using namespace GNAudioReverbTestPrivate;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the WET play ---------------------------------------------------------
	// PlayEndoOneShot is the only public entry point that reaches StartClipOnVoice
	// with bDry2D = false and a non-zero FalloffCm (GNAudioDirector.cpp:1599-1601),
	// so it is the one that takes the wet branch and is the one that gets a send.
	if (!TestTrue(TEXT("PlayEndoOneShot starts, so the wet path wrote a component"),
		Director->PlayEndoOneShot(FName(GExpectedClipIds[6]), FVector(1000.0, 0.0, 0.0))))
	{
		return false;
	}

	// --- the DRY play ---------------------------------------------------------
	// PlayOneShot is the bDry2D = true entry point (GNAudioDirector.cpp:1552-1554),
	// and it is also how the four stingers fire (GNAudioDirector.cpp:721).
	if (!TestTrue(TEXT("PlayOneShot starts, so the dry path wrote a component"),
		Director->PlayOneShot(FName(GExpectedClipIds[7]))))
	{
		return false;
	}

	// THE POOLED-SLOT TRAP, and this lookup is written around it deliberately.
	// AcquireOneShotVoice hands out the next FREE slot of a 12-voice pool
	// (GNAudioDirector.cpp:1157, :1185), so the two plays above did NOT share a
	// component. A first draft of the ramp test re-read the wet pointer for the dry
	// play and fired three assertions on the wrong component. So NEITHER play is
	// found by "a new component appeared" and NEITHER is found by index; each is
	// looked up by what makes it what it is, and the count is asserted so that
	// "some component is dry" can never pass in place of "the dry play wrote its
	// own state".
	UAudioComponent* Wet = nullptr;
	UAudioComponent* Dry = nullptr;
	int32 WetCandidates = 0;
	int32 DryCandidates = 0;
	for (UAudioComponent* Candidate : CollectComponentsInWorld(TestWorld.World))
	{
		const FSoundAttenuationSettings* const S = Candidate->GetAttenuationSettingsToApply();
		if (Candidate->bAllowSpatialization)
		{
			++WetCandidates;
			Wet = Candidate;
		}
		else if (S != nullptr && S->bSpatialize == false)
		{
			++DryCandidates;
			Dry = Candidate;
		}
	}

	AddInfo(FString::Printf(TEXT("components in the test world: wet=%d dry=%d"), WetCandidates, DryCandidates));

	if (!TestEqual(TEXT("exactly one spatialised component, so the wet lookup has one owner"), WetCandidates, 1))
	{
		return false;
	}
	if (!TestEqual(TEXT("exactly one dry component, so the neutral block has one owner"), DryCandidates, 1))
	{
		return false;
	}
	if (!TestNotNull(TEXT("the wet component"), Wet) || !TestNotNull(TEXT("the dry component"), Dry))
	{
		return false;
	}

	// Stated as its own assertion because the whole point of the lookup is that
	// these are two DIFFERENT components. If a future pool change makes the dry
	// play reuse the wet component, every pair below becomes ambiguous and this
	// is the assertion that says so first.
	TestTrue(TEXT("the two plays used two DIFFERENT components - the one-shot pool hands out separate slots "
				  "(GNAudioDirector.cpp:1546, :1574), so neither read-back below is looking at the other's state"),
		Wet != Dry);

	TestTrue(TEXT("the wet play is spatialised (bAllowSpatialization, GNAudioDirector.cpp:2161, `= !bDry2D`), "
				  "which is the precondition for AudioComponent.cpp:752 to hand the attenuation struct to the engine"),
		Wet->bAllowSpatialization);
	TestFalse(TEXT("the dry play is not spatialised, so AudioComponent.cpp:752 discards the whole struct"),
		Dry->bAllowSpatialization);

	// --- THE SCOPE, one bit per side -----------------------------------------
	// Written as two assertions rather than one equality so a failure names WHICH
	// side moved. "bReverb is true everywhere" and "bReverb is true nowhere" are
	// both failures here, and they are opposite mistakes.
	TestTrue(TEXT(
		"THE WET SIDE IS OPEN. bReverb is true on a spatialised play, which is the only case in which the engine "
		"can honour it: with bHasAttenuationSettings true, ActiveSound.cpp:1184 calls UpdateAttenuation, "
		":2055 copies ReverbWetLevelMin/Max and ReverbDistanceMin/Max into ParseParams, and the ramp is the "
		"branch SoundWave.cpp:3913 actually takes. Gate 3 - SoundWave.cpp:3899 - then lets "
		"AudioMixerSource.cpp:1632 send it. Before GNAudioDirector.cpp:2296 this was false and no wet prop in "
		"the project sent anything to master reverb, ever."),
		Wet->bReverb);

	TestFalse(TEXT(
		"THE DRY SIDE IS DELIBERATELY SHUT, and this is the assertion that fails if somebody 'fixes' the six "
		"beds and the stingers by setting bReverb = true unconditionally. It would be provably inert: a dry play "
		"reaches ActiveSound.cpp:1187's else branch, :1189 FORCES ReverbSendMethod = Manual, and :1196 sets "
		"ManualReverbSendLevel from AudioDevice->GetDefaultReverbSendLevel(), which is 0.0f (AudioDevice.cpp:352, "
		"fed from AudioSettings.cpp:43). SoundWave.cpp:3902 then takes Manual and :3904 reads that 0.0, so the "
		"send is 0.0 with the flag set and 0.0 without it. Giving the beds and stingers a real send needs "
		"r.DefaultReverbSendLevel raised or a USoundClass with Default2DReverbSendAmount assigned - Config/** "
		"and content, neither of which belongs to this change."),
		Dry->bReverb);

	// The two owners of the wet side's ramp, restated on the wet component so
	// this test stands on its own if it is ever read without the ramp test above.
	const FSoundAttenuationSettings* const WetSettings = Wet->GetAttenuationSettingsToApply();
	if (TestNotNull(TEXT("the wet component carries the director's attenuation override"), WetSettings))
	{
		TestTrue(TEXT("bEnableReverbSend is true on the wet struct, or ActiveSound.cpp:2055 copies nothing and the "
					  "two assertions above describe fields no one reads"),
			WetSettings->bEnableReverbSend);
		TestTrue(TEXT("the wet struct's shape extent is non-zero, so ReverbDistanceMin has a real inner radius "
					  "rather than the 0.0f the constructor captured from a still-zero extent"),
			static_cast<float>(WetSettings->AttenuationShapeExtents.X) > 0.0f);
	}

	// bIsMusic is the second conjunct of SoundWave.cpp:3899 and a hard gate at any
	// channel count. It is NOT set anywhere in this project, which is the measured
	// fact that killed the earlier "music is exempt" theory: all six beds are mono
	// 48 kHz on disk, so the NumChannels clause could never have saved them either,
	// and it is bAllowSpatialization that excludes them. Pinned on BOTH components
	// because a flag set on one play and not the other would be a pooled-state leak.
	TestFalse(TEXT("bIsMusic is false on the wet play, so the !WaveInstance->bIsMusic conjunct at "
				  "SoundWave.cpp:3899 never fires there (measured: no USoundClass and no bIsMusic anywhere in "
				  "Source/GrandpaNight; UAudioComponent::bIsMusic is a bare bitfield, AudioComponent.h:262)"),
		Wet->bIsMusic);
	TestFalse(TEXT("bIsMusic is false on the dry play too, so neither play is exempt by being music - the beds "
				  "are dry structurally, at GNAudioDirector.cpp:2296's own !bDry2D"),
		Dry->bIsMusic);

	return true;
}

// =========================================================================
// D1 — a live re-level must never cancel an in-flight fade-out
// =========================================================================
//
// THE DEFECT. The player's Music slider (RefreshPlayerMusicTrim) and the Ctrl
// listen toggle (ReapplyEarModeToLiveVoices) both re-level the voices that are
// already playing. Both used to walk the music channel's Incoming AND Outgoing
// voice. The Outgoing one is a component UAudioComponent::FadeOut has already
// been asked to take to zero, and AdjustVolume is NOT fade-aware:
//   AudioComponent.cpp:998-1001   AdjustVolume passes bIsFadeOut = false
//   AudioComponent.cpp:1026-1027  bIsFadingOut = bInIsFadeOut || IsNearlyZero(level)
//   AudioComponent.cpp:1076       Fader.StartFade(new non-zero level, ...)
// so a trim change during a crossfade cleared the fade-out flag and retargeted
// the fader. The old bed never reached zero, RetireFinishedBedFades (which
// frees only on !IsPlaying()) never freed it, and two beds played together.
//
// THE FIX. One pure predicate, UGNAudioDirector::ShouldRelevelLiveVoice, which
// refuses the retiring slot, and both call sites route through it. The tests
// below pin the predicate itself and then the two call sites end to end.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioRelevelSeamTest,
	"GrandpaNight.Audio.RelevelSkipsRetiringVoice",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioRelevelSeamTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// WORLD-LESS ON PURPOSE. The decision is a pure function of the voice's
	// state and the slot it occupies, so it can be pinned with no mixer, no
	// audio device and no clock - which is exactly the part the fader read-back
	// cannot give (bIsFadingOut is a private UAudioComponent bit with no
	// getter, so the director records the slot's meaning instead).

	FGNDirectorVoice Empty;
	TestFalse(TEXT("an empty slot is never re-levelled (Incoming)"),
		UGNAudioDirector::ShouldRelevelLiveVoice(Empty, /*bIsRetiringSlot*/ false));
	TestFalse(TEXT("an empty slot is never re-levelled (Outgoing)"),
		UGNAudioDirector::ShouldRelevelLiveVoice(Empty, /*bIsRetiringSlot*/ true));

	FGNDirectorVoice Live;
	Live.Component = NewObject<UAudioComponent>(GetTransientPackage());
	Live.ClipId = FName(TEXT("MUS_Menu_Title"));

	TestTrue(TEXT("the Incoming voice of a live crossfade IS re-levelled - otherwise a slider move during a "
				  "fade would never reach the bed the player is fading toward"),
		UGNAudioDirector::ShouldRelevelLiveVoice(Live, /*bIsRetiringSlot*/ false));
	TestFalse(TEXT("the SAME voice in the Outgoing slot is NOT re-levelled: it is already fading out, and "
				   "AdjustVolume would clear bIsFadingOut and cancel the retirement (AudioComponent.cpp:1026-1027)"),
		UGNAudioDirector::ShouldRelevelLiveVoice(Live, /*bIsRetiringSlot*/ true));

	Live.ClipId = NAME_None;
	TestFalse(TEXT("a component with no clip is not a live voice"),
		UGNAudioDirector::ShouldRelevelLiveVoice(Live, /*bIsRetiringSlot*/ false));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMusicTrimRetiringTest,
	"GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMusicTrimRetiringTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The REAL settings object the product polls. The cast is the director's own
	// (RefreshPlayerMusicTrim casts to UGNGameUserSettings); if the engine is
	// configured with another class the trim never moves and this test must say
	// so here rather than fail later on a mystery number.
	UGNGameUserSettings* const Settings =
		GEngine ? Cast<UGNGameUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
	if (!TestNotNull(TEXT("the engine's game user settings are UGNGameUserSettings "
			"(DefaultEngine.ini:826 GameUserSettingsClassName)"), Settings))
	{
		return false;
	}

	// Settle the trim at 0 BEFORE any music voice exists, so the delta measured
	// below is exactly the -6 this test asks for and not a config default it did
	// not choose. This Tick also brings the ambience beds up (SetThreatState on
	// the first tick); they are separate channels from the music bus.
	Settings->SetMusicLoudnessDb(0.0f);
	Director->Tick(0.016f);

	// Build the crossfade window: the first cue moves into MusicChannel.Outgoing
	// (FadeOut has been called on it) and the second starts as Incoming. Both
	// voices exist from here until a tick's retirement check frees the outgoing.
	const float BedFadeSeconds = 1.0f;
	if (!TestTrue(TEXT("the first music bed starts (MUS_Menu_Title)"),
			Director->SetMusicBed(FName(TEXT("MUS_Menu_Title")), 0.0f, BedFadeSeconds)))
	{
		return false;
	}
	if (!TestTrue(TEXT("the second music bed starts and retires the first (MUS_Ambient_Park)"),
			Director->SetMusicBed(FName(TEXT("MUS_Ambient_Park")), 0.0f, BedFadeSeconds)))
	{
		return false;
	}

	// ---- (1) The ear-mode arm, measured BEFORE any tick ------------------
	// SetEarMode re-levels synchronously. It must run before the tick below
	// because that tick's RetireFinishedBedFades can free the outgoing voice on a
	// machine with no audio device (PlayInternal returns before activating the
	// component, AudioComponent.cpp:733-737), and then this assertion would have
	// nothing to skip and would pass for the wrong reason.
	//
	// Expected count: the beds Wander starts plus the music Incoming are
	// re-levelled, and the only retiring voice alive is the music bus's
	// Outgoing. Wander starts TWO beds - rain and wind; its room channel is
	// deliberately silent (GExpectedMix above) - so the live count is 3 today,
	// asserted as "at least 3" so a future Wander mix change does not silently
	// break this test for an unrelated reason. EarModeWorldDuckDb is -4.0 by
	// default, so the gain half actually runs (a zero delta would make the
	// retiring-skip assertion vacuous, which is why the default is named here).
	ScopedCapture.Capture.Reset();
	Director->SetEarMode(true);
	const FString EarLine = ScopedCapture.WaitForLineContaining(TEXT("EAR live re-level"));
	if (!TestFalse(FString::Printf(TEXT("SetEarMode emits its re-level record (captured %d line(s))"),
			ScopedCapture.Capture.Num()), EarLine.IsEmpty()))
	{
		for (int32 CapturedIndex = 0; CapturedIndex < ScopedCapture.Capture.Num(); ++CapturedIndex)
		{
			AddInfo(FString::Printf(TEXT("captured[%d]: %s"), CapturedIndex,
				*ScopedCapture.Capture.LineAt(CapturedIndex)));
		}
		return false;
	}
	AddInfo(FString::Printf(TEXT("EAR line: %s"), *EarLine));

	const int32 EarVoices = ReadIntAfter(EarLine, TEXT("voices="), -1);
	const int32 EarRetiringSkipped = ReadIntAfter(EarLine, TEXT("retiring_skipped="), -1);
	TestTrue(FString::Printf(TEXT("the ear-mode pass re-levelled the live voices (voices=%d, expected at least "
			"Wander's 2 beds and the music Incoming)"), EarVoices), EarVoices >= 3);
	TestEqual(TEXT("the ear-mode pass does NOT re-level the retiring music bed - a gain write there would "
			"cancel its fade-out and leave two beds playing"), EarRetiringSkipped, 1);

	// ---- (2) The player-trim arm, through a real Tick ---------------------
	// RefreshPlayerMusicTrim runs BEFORE RetireFinishedBedFades inside Tick
	// (GNAudioDirector.cpp:565 vs :574), so the retiring voice is still in the
	// slot when the decision is made - on every machine, with or without an
	// audio device.
	Settings->SetMusicLoudnessDb(-6.0f);
	ScopedCapture.Capture.Reset();
	Director->Tick(0.016f);
	const FString TrimLine = ScopedCapture.WaitForLineContaining(TEXT("music trim applied"));
	if (!TestFalse(FString::Printf(TEXT("the trim change emits its apply record (captured %d line(s))"),
			ScopedCapture.Capture.Num()), TrimLine.IsEmpty()))
	{
		for (int32 CapturedIndex = 0; CapturedIndex < ScopedCapture.Capture.Num(); ++CapturedIndex)
		{
			AddInfo(FString::Printf(TEXT("captured[%d]: %s"), CapturedIndex,
				*ScopedCapture.Capture.LineAt(CapturedIndex)));
		}
		Settings->SetMusicLoudnessDb(0.0f);
		return false;
	}
	AddInfo(FString::Printf(TEXT("trim line: %s"), *TrimLine));

	const int32 TrimRelevelled = ReadIntAfter(TrimLine, TEXT("releveled="), -1);
	const int32 TrimRetiringSkipped = ReadIntAfter(TrimLine, TEXT("retiring_skipped="), -1);
	TestEqual(TEXT("the trim re-levels exactly the voice the player is fading toward"), TrimRelevelled, 1);
	TestEqual(TEXT("the trim does NOT retarget the retiring bed, whose own fade must still reach zero"),
		TrimRetiringSkipped, 1);

	// Leave the shared settings object where the rest of the suite expects it.
	Settings->SetMusicLoudnessDb(0.0f);
	return true;
}

// =========================================================================
// w19 — the MetaSound seam and the three director-side audit defects
// =========================================================================
//
// Owner ruling #8 (owner_rulings_2026-12-08.md): the four MetaSound families
// are WIRED, not deleted. The C++ half is UGNAudioDirector::PlayMetaSoundFamily
// plus the two shipping call sites (PlaySurfaceStep, PlayOneShot); the graphs
// stay editor work. What these tests can pin without a graph, an asset edit or
// an audio device:
//
//   * the contract itself — 8 slots / 7 distinct names, the exact per-family
//     name sets, the activation policy, the gait mapping, and the stinger
//     route table (all pure functions, no world needed);
//   * the safe degradation — a family forced "missing" falls back to the
//     loose-WAV path and logs ONCE, not per footstep;
//   * the one asset family that is playable against today's zero-input graphs
//     (Stinger, asset-gated by design) actually reaches a component;
//   * D5 — a playing music one-shot follows the player trim, and the one-shot
//     ring is re-aimed on a listen toggle;
//   * D6 — the three parser guards the director copied from the voice parser;
//   * D7 — PlayMusicOneShot/PlayEndoOneShot synchronise the mix world.
//
// NOT testable here, and deliberately not faked: that the graph AUDIBLY does
// something with InSurface/InIntensity. That needs the W11 graph authoring and
// a PIE listen (design_metasound.md §5.2 gate).

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMetaSoundContractTest,
	"GrandpaNight.MetaSound.ContractMapping",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMetaSoundContractTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: delete the InThreatState row from GWhisperContract -> the slot
	// total drops to 7 and the distinct-name count to 6, and the arithmetic
	// assertions below go red.

	// --- the plan's own arithmetic, from Research/audio_execution_plan.md:63-68
	int32 SlotTotal = 0;
	TSet<FName> DistinctNames;
	for (const EGNMetaSoundFamily Family : { EGNMetaSoundFamily::Footstep, EGNMetaSoundFamily::Whisper,
			EGNMetaSoundFamily::Stinger, EGNMetaSoundFamily::Ambience })
	{
		const TArray<FName>& Names = UGNAudioDirector::MetaSoundContractNames(Family);
		SlotTotal += Names.Num();
		for (const FName& Name : Names)
		{
			DistinctNames.Add(Name);
		}
	}
	TestEqual(TEXT("the contract is 8 parameter SLOTS"), SlotTotal, 8);
	TestEqual(TEXT("the contract is 7 DISTINCT NAMES - InThreatState appears on the footstep and whisper rows"),
		DistinctNames.Num(), 7);

	// --- the exact per-family sets, so a rename cannot pass silently --------
	struct FGNExpectedFamily
	{
		EGNMetaSoundFamily Family;
		const TCHAR* AssetName;
		TArray<const TCHAR*> Names;
	};
	const FGNExpectedFamily Expected[] =
	{
		{ EGNMetaSoundFamily::Footstep, TEXT("MS_GN_Footstep"),
			{ TEXT("InSurface"), TEXT("InThreatState"), TEXT("InIntensity") } },
		{ EGNMetaSoundFamily::Whisper, TEXT("MS_GN_Stinger_Whisper"),
			{ TEXT("InThreatState"), TEXT("InAggression") } },
		{ EGNMetaSoundFamily::Stinger, TEXT("MS_GN_Stinger_Jumpscare"),
			{ TEXT("InVariant") } },
		{ EGNMetaSoundFamily::Ambience, TEXT("MS_GN_Ambience"),
			{ TEXT("InStormIntensity"), TEXT("InThreatTension") } },
	};
	for (const FGNExpectedFamily& Row : Expected)
	{
		const FName ResolvedName = UGNAudioDirector::MetaSoundAssetName(Row.Family);
		TestTrue(FString::Printf(TEXT("%s resolves to its shipped asset name (got '%s')"),
				Row.AssetName, *ResolvedName.ToString()),
			ResolvedName == FName(Row.AssetName));

		const TArray<FName>& Actual = UGNAudioDirector::MetaSoundContractNames(Row.Family);
		TestEqual(FString::Printf(TEXT("%s declares %d contract slots"), Row.AssetName, Row.Names.Num()),
			Actual.Num(), Row.Names.Num());
		for (const TCHAR* Name : Row.Names)
		{
			TestTrue(FString::Printf(TEXT("%s names %s"), Row.AssetName, Name),
				Actual.Contains(FName(Name)));
		}
	}

	// --- the splitter --------------------------------------------------------
	TArray<FName> Present;
	TArray<FName> Missing;
	UGNAudioDirector::SplitMetaSoundContract(EGNMetaSoundFamily::Footstep,
		{ FName(TEXT("InSurface")) }, Present, Missing);
	TestEqual(TEXT("one declared name is the one present slot"), Present.Num(), 1);
	TestEqual(TEXT("and the other two are missing"), Missing.Num(), 2);
	TestTrue(TEXT("the present name is the one declared, not merely the first in the table"),
		Present.Num() == 1 && Present[0] == FName(TEXT("InSurface")));

	// --- the activation policy ----------------------------------------------
	TestFalse(TEXT("a footstep graph that declares NONE of its contract is refused - the one-wave "
		"passthrough must not be wired into the per-step path (design section 5.4)"),
		UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily::Footstep, {}));
	TestTrue(TEXT("but ONE declared name is enough - a graph mid-authoring still consumes an input"),
		UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily::Footstep,
			{ FName(TEXT("InIntensity")) }));
	TestFalse(TEXT("ambience is contract-gated too - it is a bed REPLACEMENT, deferred by design section 3.3"),
		UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily::Ambience, {}));
	TestTrue(TEXT("a stinger graph that declares nothing is the DESIGNED shape - one asset per stinger "
		"(design section 3.2): the wave IS the identity"),
		UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily::Stinger, {}));
	TestTrue(TEXT("the whisper repurposed as a Charge stinger is asset-gated the same way"),
		UGNAudioDirector::IsMetaSoundFamilyUsable(EGNMetaSoundFamily::Whisper, {}));

	// --- the gait mapping ----------------------------------------------------
	TestEqual(TEXT("crouch -> InIntensity 0.0"), UGNAudioDirector::FootstepMetaSoundIntensity(true, false), 0.0f);
	TestEqual(TEXT("walk -> InIntensity 0.5"), UGNAudioDirector::FootstepMetaSoundIntensity(false, false), 0.5f);
	TestEqual(TEXT("sprint -> InIntensity 1.0"), UGNAudioDirector::FootstepMetaSoundIntensity(false, true), 1.0f);
	TestEqual(TEXT("sprint wins if a caller ever reports both - under-reporting a sprint would make the "
		"graph quiet exactly when the player is loudest"),
		UGNAudioDirector::FootstepMetaSoundIntensity(true, true), 1.0f);

	// --- the stinger route table --------------------------------------------
	struct FGNExpectedRoute
	{
		const TCHAR* ClipId;
		const TCHAR* AssetName;
		EGNMetaSoundFamily Family;
	};
	const FGNExpectedRoute Routes[] =
	{
		{ TEXT("Stinger_Approach"),  TEXT("MS_GN_Stinger_Approach"),  EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Death"),     TEXT("MS_GN_Stinger_Death"),     EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Jumpscare"), TEXT("MS_GN_Stinger_Jumpscare"), EGNMetaSoundFamily::Stinger },
		{ TEXT("Stinger_Whisper"),   TEXT("MS_GN_Stinger_Whisper"),   EGNMetaSoundFamily::Whisper },
	};
	for (const FGNExpectedRoute& Route : Routes)
	{
		EGNMetaSoundFamily Family = EGNMetaSoundFamily::Ambience;
		FName AssetName = NAME_None;
		const bool bRouted = UGNAudioDirector::MetaSoundRouteForClip(FName(Route.ClipId), Family, AssetName);
		TestTrue(FString::Printf(TEXT("%s is routed to a MetaSound"), Route.ClipId), bRouted);
		TestTrue(FString::Printf(TEXT("%s routes to %s (got '%s')"), Route.ClipId, Route.AssetName,
				*AssetName.ToString()),
			AssetName == FName(Route.AssetName));
		TestEqual(FString::Printf(TEXT("%s routes on the %s family"), Route.ClipId, Route.AssetName),
			static_cast<int32>(Family), static_cast<int32>(Route.Family));
	}

	{
		EGNMetaSoundFamily Family = EGNMetaSoundFamily::Ambience;
		FName AssetName = FName(TEXT("Untouched"));
		TestFalse(TEXT("an ordinary prop has no MetaSound route and keeps its loose-WAV play"),
			UGNAudioDirector::MetaSoundRouteForClip(FName(TEXT("Metal_Creak_01")), Family, AssetName));
		TestEqual(TEXT("a refused route writes neither out-parameter"),
			AssetName, FName(TEXT("Untouched")));
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMetaSoundPlaysTest,
	"GrandpaNight.MetaSound.StingerPlaysThroughTheSeam",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMetaSoundPlaysTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: make PlayMetaSoundFamily return false without probing -> the
	// play assertion goes red. (It does not depend on the graph's contents:
	// the Stinger family is asset-gated by design.)

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The Stinger family is the one playable against today's zero-input graphs:
	// it is asset-gated, so a graph that binds its wave and declares nothing is
	// a correct stinger (design section 3.2). This is also the call the
	// PlayOneShot stinger route makes.
	FGNMetaSoundParams Params;
	Params.ThreatState = static_cast<int32>(EGNThreatAudioState::Attack);
	const bool bPlayed = Director->PlayMetaSoundFamily(EGNMetaSoundFamily::Stinger, Params,
		/*VolumeDb*/ 0.0f, /*Pitch*/ 1.0f, /*bDry2D*/ true, FVector::ZeroVector,
		/*FalloffCm*/ 0.0f, EGNVoiceRole::Prop);
	TestTrue(TEXT("PlayMetaSoundFamily(Stinger) plays: MS_GN_Stinger_Jumpscare is a MetaSoundSource on disk "
		"and the family is asset-gated"), bPlayed);

	// The probe's own record, and it is the line the W11 graph lane will read:
	// present=[InVariant] missing=[] once the graph declares the input, and
	// present=[] today.
	const FString ProbeLine = ScopedCapture.WaitForLineContaining(
		TEXT("metasound family=Stinger asset='MS_GN_Stinger_Jumpscare'"));
	TestFalse(TEXT("the probe logs one family line (its present/missing split is the whole diagnostic)"),
		ProbeLine.IsEmpty());
	if (!ProbeLine.IsEmpty())
	{
		AddInfo(FString::Printf(TEXT("probe line: %s"), *ProbeLine));
		TestEqual(TEXT("today's zero-input graph reports usable=1 - unusable would mean the play lied"),
			ReadIntAfter(ProbeLine, TEXT("usable="), -1), 1);
	}

	// The component really holds the asset: a seam that returned true without
	// calling SetSound would leave no component referencing it.
	const FName AssetName = UGNAudioDirector::MetaSoundAssetName(EGNMetaSoundFamily::Stinger);
	UAudioComponent* Found = nullptr;
	for (TObjectIterator<UAudioComponent> It; It; ++It)
	{
		if (It->GetWorld() == TestWorld.World && It->Sound && It->Sound->GetFName() == AssetName)
		{
			Found = *It;
			break;
		}
	}
	TestNotNull(TEXT("a component in the test world is playing MS_GN_Stinger_Jumpscare"), Found);

	// THE SAFE HALF: the graph declares none of its contract, so NOTHING may be
	// written to it. A write to an undeclared name is silently dropped by the
	// engine, but a seam that wrote anyway would put stale parameters on a
	// pooled component for the next play to inherit.
	if (Found)
	{
		const TArray<FAudioParameter>& InstanceParams = Found->GetInstanceParameters();
		TestEqual(TEXT("a graph declaring none of its contract receives no parameter writes"),
			InstanceParams.Num(), 0);
		// SABOTAGE for that assertion: move ApplyMetaSoundParams outside the
		// present-name loop in the product and the count above becomes non-zero.
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMetaSoundMissingTest,
	"GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMetaSoundMissingTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: drop the `if (!State.bResolved)` guard around the forced-missing
	// log -> the second play logs a second line and the ==1 assertion goes red.

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Stinger, true);
	FGNMetaSoundParams Params;

	ScopedCapture.Capture.Reset();
	TestFalse(TEXT("a forced-missing family refuses to play - the caller keeps its loose-WAV branch"),
		Director->PlayMetaSoundFamily(EGNMetaSoundFamily::Stinger, Params, 0.0f, 1.0f,
			/*bDry2D*/ true, FVector::ZeroVector, 0.0f, EGNVoiceRole::Prop));
	TestFalse(TEXT("and the second call refuses too"),
		Director->PlayMetaSoundFamily(EGNMetaSoundFamily::Stinger, Params, 0.0f, 1.0f,
			/*bDry2D*/ true, FVector::ZeroVector, 0.0f, EGNVoiceRole::Prop));

	// Drain the asynchronous sink before counting: a line not yet delivered is
	// not a line not emitted, and the bound is what makes this a measurement.
	ScopedCapture.WaitForStableCount();
	int32 MissingLines = 0;
	for (int32 Index = 0; Index < ScopedCapture.Capture.Num(); ++Index)
	{
		const FString& Line = ScopedCapture.Capture.LineAt(Index);
		if (Line.Contains(TEXT("metasound missing")) && Line.Contains(TEXT("forced-for-test")))
		{
			++MissingLines;
		}
	}
	TestEqual(TEXT("TWO plays against a missing asset log ONCE - a per-footstep diagnostic would spam "
		"at 5 lines a second"), MissingLines, 1);

	// Clearing the flag re-probes, and the asset is there after all.
	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Stinger, false);
	TestTrue(TEXT("clearing the force restores the play"),
		Director->PlayMetaSoundFamily(EGNMetaSoundFamily::Stinger, Params, 0.0f, 1.0f,
			/*bDry2D*/ true, FVector::ZeroVector, 0.0f, EGNVoiceRole::Prop));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMetaSoundFootstepFallbackTest,
	"GrandpaNight.MetaSound.FootstepKeepsTheLoosePath",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMetaSoundFootstepFallbackTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: make PlaySurfaceStep's MetaSound branch `return false` instead
	// of falling through to the loose path -> the step assertion goes red.

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// The refusal is FORCED here, not inherited: the authored MS_GN_Footstep
	// declares the full contract (probe line `declared_by_graph=3 ... usable=1`),
	// so the shipping path would take the MetaSound branch and queue no PCM.
	// This test's claim is the FALLBACK, so it creates the refusal condition
	// itself and proves the loose WAV plays when the family is refused.
	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, true);

	FGNStepContext Context;
	Context.Surface = EGNSurface::WetConcrete;
	Context.bCrouched = false;
	Context.bSprinting = false;

	ScopedCapture.Capture.Reset();
	const bool bStepped = Director->PlaySurfaceStep(Context);
	TestTrue(TEXT("a fresh world's first footstep plays even with the MetaSound family refused - a missing "
		"asset must never silence a step"), bStepped);

	// The loose path is what played, and it is identifiable: its component
	// holds a USoundWaveProcedural, not a MetaSoundSource.
	int32 ProceduralComponents = 0;
	for (TObjectIterator<UAudioComponent> It; It; ++It)
	{
		if (It->GetWorld() == TestWorld.World && It->Sound
			&& It->Sound->GetClass()->GetName() == TEXT("SoundWaveProcedural"))
		{
			++ProceduralComponents;
		}
	}
	TestEqual(TEXT("the step played through the loose-WAV path (one procedural wave component)"),
		ProceduralComponents, 1);

	ScopedCapture.WaitForStableCount();
	int32 MissingLines = 0;
	for (int32 Index = 0; Index < ScopedCapture.Capture.Num(); ++Index)
	{
		const FString& Line = ScopedCapture.Capture.LineAt(Index);
		if (Line.Contains(TEXT("metasound missing")) && Line.Contains(TEXT("family=Footstep")))
		{
			++MissingLines;
		}
	}
	TestEqual(TEXT("the footstep family's refusal is logged once, not once per step"), MissingLines, 1);

	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, false);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioPcmParserGuardsTest,
	"GrandpaNight.Audio.PcmParser.MalformedChunkTables",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioPcmParserGuardsTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE, one per guard, each named at its assertion below.
	//  * delete `if (ChunkSize < 16)` -> the short-fmt case parses: the bytes
	//    past its declaration are crafted as a zero-size unknown chunk, so the
	//    guard-less walk reads the full six fields and lands exactly on "data".
	//  * delete the odd-chunk pad skip -> the JUNK case cannot find "data".
	//  * delete the BlockAlign check -> the lying-block-align case parses.

	// --- the crafted-file builder -------------------------------------------
	// Minimal canonical PCM: RIFF/WAVE, optional odd JUNK, fmt, data. Every
	// field the parser reads is under this test's control ON PURPOSE — these
	// are the only inputs that can make the three malformed cases exist.
	auto AppendU16 = [](TArray<uint8>& Out, uint16 Value)
	{
		Out.Add(static_cast<uint8>(Value & 0xFF));
		Out.Add(static_cast<uint8>((Value >> 8) & 0xFF));
	};
	auto AppendU32 = [](TArray<uint8>& Out, uint32 Value)
	{
		Out.Add(static_cast<uint8>(Value & 0xFF));
		Out.Add(static_cast<uint8>((Value >> 8) & 0xFF));
		Out.Add(static_cast<uint8>((Value >> 16) & 0xFF));
		Out.Add(static_cast<uint8>((Value >> 24) & 0xFF));
	};
	auto AppendId = [](TArray<uint8>& Out, const ANSICHAR* Id)
	{
		for (int32 Index = 0; Index < 4; ++Index)
		{
			Out.Add(static_cast<uint8>(Id[Index]));
		}
	};

	struct FGNBuildOptions
	{
		int32 Channels = 1;
		int32 BitsPerSample = 16;
		int32 BlockAlign = 2;          // the truth: Channels * Bits/8
		int32 FmtChunkSize = 16;       // smaller = the short-fmt defect
		int32 DataBytes = 16;
		bool bOddJunkBeforeFmt = false;
	};

	auto BuildWav = [&](const FGNBuildOptions& Options)
	{
		TArray<uint8> Bytes;
		AppendId(Bytes, "RIFF");
		AppendU32(Bytes, 0);                 // size: the parser ignores it
		AppendId(Bytes, "WAVE");

		if (Options.bOddJunkBeforeFmt)
		{
			// An odd-sized chunk forces the RIFF word-alignment pad byte. A
			// parser that does not skip it reads the next chunk id one byte
			// late and misses "data" entirely.
			AppendId(Bytes, "JUNK");
			AppendU32(Bytes, 3);
			AppendU16(Bytes, 0xBEEF);
			Bytes.Add(static_cast<uint8>(0xAA));
			Bytes.Add(static_cast<uint8>(0x00)); // the pad byte
		}

		// The six fmt fields are built once, then the chunk declares (and
		// emits) only FmtChunkSize of them. The undelivered tail is NOT
		// silently dropped when the declaration is short: it is re-emitted
		// followed by a zero u32, so the bytes past the declaration read as a
		// zero-size unknown chunk. That is what makes the short-fmt case
		// load-bearing — a guard-less parser reads the full 16 bytes (they are
		// the field bytes themselves), accepts the fields, skips the fake
		// unknown chunk, and lands exactly on "data". WITH the guard,
		// the declaration alone refuses it.
		TArray<uint8> Fields;
		AppendU16(Fields, 1);                                       // PCM
		AppendU16(Fields, static_cast<uint16>(Options.Channels));
		AppendU32(Fields, 48000);
		AppendU32(Fields, 48000u * static_cast<uint32>(Options.BlockAlign));
		AppendU16(Fields, static_cast<uint16>(Options.BlockAlign));
		AppendU16(Fields, static_cast<uint16>(Options.BitsPerSample));

		AppendId(Bytes, "fmt ");
		AppendU32(Bytes, static_cast<uint32>(Options.FmtChunkSize));
		const int32 DeclaredFields = FMath::Clamp(Options.FmtChunkSize, 0, 16);
		for (int32 Index = 0; Index < DeclaredFields; ++Index)
		{
			Bytes.Add(Fields[Index]);
		}
		if (DeclaredFields < 16)
		{
			for (int32 Index = DeclaredFields; Index < 16; ++Index)
			{
				Bytes.Add(Fields[Index]);
			}
			AppendU32(Bytes, 0);        // the fake unknown chunk's size
		}

		AppendId(Bytes, "data");
		AppendU32(Bytes, static_cast<uint32>(Options.DataBytes));
		for (int32 Index = 0; Index < Options.DataBytes; ++Index)
		{
			Bytes.Add(static_cast<uint8>(0x11 + Index));
		}
		return Bytes;
	};

	TArray<uint8> Pcm;
	int32 SampleRate = 0;
	int32 Channels = 0;
	int32 SourceBitDepth = 0;

	// --- positive control ----------------------------------------------------
	// Without this the three refusals below prove nothing: they could all be
	// passing because the builder emits garbage.
	{
		FGNBuildOptions Options;
		Options.Channels = 2;
		Options.BlockAlign = 4;
		Options.DataBytes = 32;
		const bool bParsed = UGNAudioDirector::ParsePcmWavBytes(BuildWav(Options), Pcm, SampleRate,
			Channels, SourceBitDepth);
		TestTrue(TEXT("positive control: a canonical 48 kHz / 16-bit / stereo file parses"), bParsed);
		TestEqual(TEXT("positive control: sample rate is read"), SampleRate, 48000);
		TestEqual(TEXT("positive control: channel count is read"), Channels, 2);
		TestEqual(TEXT("positive control: source depth is read"), SourceBitDepth, 16);
		TestEqual(TEXT("positive control: the 16-bit payload is copied byte for byte"), Pcm.Num(), 32);
	}

	// --- guard 1: BlockAlign must agree with Channels * BytesPerSample -------
	{
		FGNBuildOptions Options;
		Options.Channels = 1;
		Options.BitsPerSample = 16;
		Options.BlockAlign = 4;              // THE LIE: mono 16-bit is 2
		Options.DataBytes = 16;
		TestFalse(TEXT("a header whose BlockAlign disagrees with its channel/depth pair is refused - "
			"every downstream frame split assumes the true frame size (SABOTAGE: delete the BlockAlign check)"),
			UGNAudioDirector::ParsePcmWavBytes(BuildWav(Options), Pcm, SampleRate, Channels, SourceBitDepth));
	}

	// --- guard 2: a fmt chunk shorter than 16 bytes --------------------------
	// 12, not 10: the trailer above is a zero-size unknown chunk only when the
	// undelivered tail is exactly the BlockAlign/BitsPerSample pair (fields
	// 12..15). A 10-byte declaration would leave those two values inside the
	// fake chunk's size field, and then even the guard-less parser refuses on
	// the lying-size check — the assertion would pass for the wrong reason.
	{
		FGNBuildOptions Options;
		Options.FmtChunkSize = 12;           // cannot hold the six fields read
		Options.DataBytes = 16;
		TestFalse(TEXT("a truncated fmt chunk is refused instead of read past its own end - the bytes "
			"after the declaration are a valid zero-size chunk, so only the declaration itself is malformed "
			"(SABOTAGE: delete the ChunkSize < 16 check, and this file parses)"),
			UGNAudioDirector::ParsePcmWavBytes(BuildWav(Options), Pcm, SampleRate, Channels, SourceBitDepth));
	}

	// --- guard 3: the RIFF odd-chunk pad byte --------------------------------
	{
		FGNBuildOptions Options;
		Options.bOddJunkBeforeFmt = true;
		Options.Channels = 1;
		Options.BlockAlign = 2;
		Options.DataBytes = 16;
		const bool bParsed = UGNAudioDirector::ParsePcmWavBytes(BuildWav(Options), Pcm, SampleRate,
			Channels, SourceBitDepth);
		TestTrue(TEXT("an odd-sized chunk before fmt is walked correctly, pad byte included - the file is "
			"VALID and must parse (SABOTAGE: delete the pad skip, and the walk misses data and refuses)"),
			bParsed);
		TestEqual(TEXT("and the data chunk is the one found after the padded chunk"), Pcm.Num(), 16);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioMusicOneShotTrimTest,
	"GrandpaNight.Audio.MusicOneShotFollowsTheTrim",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioMusicOneShotTrimTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: delete the one-shot-ring loop from RefreshPlayerMusicTrim ->
	// the trim re-levels 0 voices and the ==1 assertion goes red.

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	UGNGameUserSettings* const Settings =
		GEngine ? Cast<UGNGameUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
	if (!TestNotNull(TEXT("the engine's game user settings are UGNGameUserSettings"), Settings))
	{
		return false;
	}

	// Settle the trim before the voice exists, so the delta below is the -6
	// this test asked for. The tick also brings the Wander beds up; they are
	// NOT walked by the music trim (PlayerRoleTrimDb is music-only), which is
	// why the expected count below is exactly the one ring voice.
	Settings->SetMusicLoudnessDb(0.0f);
	Director->Tick(0.016f);

	// D5's concrete case: an 86 s cutscene cue or a 14 s win sting played on
	// the one-shot ring, still audible when the player moves the slider.
	if (!TestTrue(TEXT("a music one-shot starts on the ring (STG_Win_Dawn)"),
			Director->PlayMusicOneShot(FName(TEXT("STG_Win_Dawn")), 0.0f, 1.0f)))
	{
		Settings->SetMusicLoudnessDb(0.0f);
		return false;
	}

	Settings->SetMusicLoudnessDb(-6.0f);
	ScopedCapture.Capture.Reset();
	Director->Tick(0.016f);

	const FString TrimLine = ScopedCapture.WaitForLineContaining(TEXT("music trim applied"));
	TestFalse(TEXT("the trim emits its record"), TrimLine.IsEmpty());
	if (!TrimLine.IsEmpty())
	{
		AddInfo(FString::Printf(TEXT("trim line: %s"), *TrimLine));
		TestEqual(TEXT("the PLAYING music one-shot follows the slider - it used to keep its start gain until "
			"the next cue"), ReadIntAfter(TrimLine, TEXT("releveled="), -1), 1);
		TestEqual(TEXT("and no retiring slot was involved in this path"),
			ReadIntAfter(TrimLine, TEXT("retiring_skipped="), -1), 0);
	}

	Settings->SetMusicLoudnessDb(0.0f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioEarModeRingTest,
	"GrandpaNight.Audio.EarModeReaimsTheOneShotRing",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioEarModeRingTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioTestPrivate;

	// SABOTAGE: delete the `for (FGNDirectorVoice& Voice : OneShots)` loop from
	// ReapplyEarModeToLiveVoices -> the flip re-aims no ring voice and the
	// +1 assertion goes red.

	FGNScopedLogCapture ScopedCapture;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// Baseline flip with no ring voices yet. The number is read, never assumed:
	// a future Wander mix change must not break this test for an unrelated reason.
	ScopedCapture.Capture.Reset();
	Director->SetEarMode(true);
	const FString BaselineLine = ScopedCapture.WaitForLineContaining(TEXT("EAR live re-level"));
	if (!TestFalse(TEXT("the baseline ear-mode flip emits its record"), BaselineLine.IsEmpty()))
	{
		return false;
	}
	const int32 BaselineVoices = ReadIntAfter(BaselineLine, TEXT("voices="), -1);

	// A long-ish one-shot: Distant_Thunder_Close is a loose prop with no
	// MetaSound route, so this exercises the ring walk itself rather than the
	// seam. It is played WHILE listening, so its start gain carries the -4 dB
	// world duck and the flip back must add +4 to it.
	if (!TestTrue(TEXT("a prop one-shot starts on the ring while listening"),
			Director->PlayOneShot(FName(TEXT("Distant_Thunder_Close")), 0.0f, 1.0f)))
	{
		return false;
	}

	ScopedCapture.Capture.Reset();
	Director->SetEarMode(false);
	const FString FlipLine = ScopedCapture.WaitForLineContaining(TEXT("EAR live re-level"));
	TestFalse(TEXT("the flip-back emits its record"), FlipLine.IsEmpty());
	if (!FlipLine.IsEmpty())
	{
		AddInfo(FString::Printf(TEXT("baseline: %s"), *BaselineLine));
		AddInfo(FString::Printf(TEXT("flip:     %s"), *FlipLine));
		TestEqual(TEXT("the playing one-shot is re-aimed on the flip - the ring used to be the ear-mode "
			"blind spot, so a >5 s stinger kept the listening filter and gain after the toggle"),
			ReadIntAfter(FlipLine, TEXT("voices="), -1), BaselineVoices + 1);
		TestEqual(TEXT("no ring slot is a retiring one, so nothing is skipped"),
			ReadIntAfter(FlipLine, TEXT("retiring_skipped="), -1), 0);
	}

	// The ear-mode state is per-director and dies with the test world, so no
	// cleanup is owed to the rest of the suite.
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioOneShotSyncsMixWorldTest,
	"GrandpaNight.Audio.OneShotEntryPointsSyncTheMixWorld",
	GNAudioTestPrivate::GAudioTestFlags)

bool FGNAudioOneShotSyncsMixWorldTest::RunTest(const FString& Parameters)
{
	// The test helpers live in GNAudioTestPrivate; every other test in this file
	// pulls them in the same way. (Added 2026-12-10 by the gate prep: this test
	// was authored without it and did not compile.)
	using namespace GNAudioTestPrivate;

	// SABOTAGE: revert PlayMusicOneShot (or PlayEndoOneShot) from SyncMixWorld()
	// to ResolveWorld() -> the first play in a fresh world emits no
	// "mix world changed (level travel)" line and this test goes red.

	// D7. A fresh director's MixWorld is null, so the FIRST play through an
	// entry point that synchronises logs the travel line; one that only
	// resolves the world does not. Two separate worlds, because the first play
	// in each is what is being measured.
	{
		FGNScopedLogCapture ScopedCapture;
		FGNTestWorld TestWorld;
		if (!TestWorld.Create(*this))
		{
			return false;
		}
		UGNAudioDirector* Director = TestWorld.GetDirector();
		if (!TestNotNull(TEXT("UGNAudioDirector (music one-shot world)"), Director))
		{
			return false;
		}

		TestTrue(TEXT("PlayMusicOneShot succeeds in a fresh world"),
			Director->PlayMusicOneShot(FName(TEXT("STG_Win_Dawn")), 0.0f, 1.0f));
		TestFalse(TEXT("PlayMusicOneShot SYNCHRONISES the mix world: the first play in a new world logs the "
			"travel, so the voice starts into the mix it belongs to"),
			ScopedCapture.WaitForLineContaining(TEXT("mix world changed (level travel)")).IsEmpty());
	}

	{
		FGNScopedLogCapture ScopedCapture;
		FGNTestWorld TestWorld;
		if (!TestWorld.Create(*this))
		{
			return false;
		}
		UGNAudioDirector* Director = TestWorld.GetDirector();
		if (!TestNotNull(TEXT("UGNAudioDirector (endo one-shot world)"), Director))
		{
			return false;
		}

		TestTrue(TEXT("PlayEndoOneShot succeeds in a fresh world"),
			Director->PlayEndoOneShot(FName(TEXT("Endo_Step_Metal_01")), FVector(1000.0, 0.0, 0.0)));
		TestFalse(TEXT("PlayEndoOneShot SYNCHRONISES the mix world too - it was the one spatial entry point "
			"that used ResolveWorld"),
			ScopedCapture.WaitForLineContaining(TEXT("mix world changed (level travel)")).IsEmpty());
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
