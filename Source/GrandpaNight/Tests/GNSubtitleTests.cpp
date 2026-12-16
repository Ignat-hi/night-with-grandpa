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
// Night with Grandpa — automation tests for the voice / subtitle system.
//
// WHAT THIS FILE PROVES, AND WHAT IT DELIBERATELY DOES NOT
// ---------------------------------------------------------
// Outcome #6 claims "all 44 XTTS-v2 lines playable in-engine RU/EN with synced
// subtitles; language switch" — the claim and its XTTS naming predate the
// 2026-09-28 VoxCPM2 swap; the pack these tests exercise is VoxCPM2, see
// Audio/Voice/PACK_PROVENANCE.md. Before this file NOTHING tested any of it, which
// is how a subsystem could compute the exact audio length for
// USoundWaveProcedural::Duration, throw it away, and time the subtitle off a
// JSON number instead without a single failing test.
//
// The tests are split into two groups, and the split is the point:
//
//   1. DATA tests (no world, no audio device). They read
//      Audio/Voice/subtitles.json INDEPENDENTLY of the production parser, then
//      cross-check production resolution against it. An independent reader is
//      the only kind of cross-check worth anything: asserting the production
//      parser against itself would pass when both are wrong the same way.
//
//   2. BEHAVIOUR tests (a real UWorld, still no audio device). They drive
//      PlayVoiceLine / SetLanguage and assert which line id, which language and
//      which file come out — the exact path the mid-playback language switch
//      and the OnLineFinished broadcast used to get wrong.
//
// WHAT NO TEST HERE CAN PROVE, STATED PLAINLY
// --------------------------------------------
// That a sound reaches a speaker. Not one test in this file needs the audio
// device, and that is by construction rather than luck: every assertion is about
// WHICH FILE was resolved, HOW LONG its samples are, and WHICH LINE ID came back
// — all decidable from bytes on disk. Audible output is a property of the audio
// device and the mixer, and the honest way to evidence it is a PIE session, not
// a unit test. The grep target for that session is one line per playback:
//
//     [GNLog] voice play id=... lang=... file=... audio_s=... manifest_s=... drift_ms=... subtitle_s=... component=1 playing=1 buffered_bytes=...
//
// `component=1 playing=1` is the part no test here can stand in for. `component=`
// was renamed from `audible=` in ce1fa9e, and it means "a component exists", not
// "sound reached a speaker" — the honest signals are `playing=` and
// `buffered_bytes=` (GNVoiceSubsystem.cpp:666-673, emitted at :674; re-read
// 2026-12-09). A PIE run
// that shows component=0 everywhere means lines are timing and subtitling
// perfectly while the night is silent — the exact failure the packaged-build
// staging gap produces.
//
// TEST MACRO AND FLAGS, quoted from the installed 5.8.3 header
// ----------------------------------------------------------
//   Misc/AutomationTest.h:4121  IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE
//   Misc/AutomationTest.h:4297  IMPLEMENT_SIMPLE_AUTOMATION_TEST (public form)
//   Misc/AutomationTest.h:4148  `virtual bool RunTest(const FString& Parameters)`
//                               — declared PROTECTED by the macro, so each
//                               definition below is an out-of-class member
//                               definition, exactly as GNNitMathTests.cpp:140.
//   Misc/AutomationTest.h:4127  static_assert: an application context flag is
//                               mandatory.
//   Misc/AutomationTest.h:4128-4134  static_assert: "All AutomationTests must
//                               have exactly 1 filter type specified." A COMPILE
//                               error, not a warning — ProductFilter and
//                               EngineFilter cannot be combined.
//
//   EAutomationTestFlags::EditorContext  (enum in the same header)
//   EAutomationTestFlags::ProductFilter
//
// EditorContext only, deliberately not ClientContext: these tests read loose
// files from the PROJECT directory, and nothing stages Audio/Voice into a pak
// yet, so a packaged client would fail them for a packaging reason that is
// already documented rather than for anything these tests actually check.
//
// TestEqual AND ENUMS
// -------------------
// AutomationTest.h:2157-2168 shows the generic ReportError is guarded by
// `if constexpr (TModels_V<FHasToString, ValueType>)`, so a bare enum compares
// CORRECTLY but reports the useless "The two values are not equal." Every enum
// assertion below therefore compares UEnum::GetValueAsString output, so a
// failure names EGNVoiceLineId::Grandma01 rather than two integers.
//
// INCLUDES AND Build.cs
// ---------------------
// "GNVoiceSubsystem.h" resolves through GrandpaNight.Build.cs:32
// (PublicIncludePaths.Add("GrandpaNight")), the same way GNNitMathTests.cpp:77
// reaches GNNitCalibration.h from inside Tests\. No Build.cs change is needed:
// CoreMinimal.h, UObject/Class.h and UObject/StrongObjectPtr.h come from Core /
// CoreUObject (both PUBLIC, Build.cs:14-15), Engine/World.h and FPaths from
// Engine, and Dom/JsonObject.h from Json, which is a PRIVATE dependency
// (Build.cs:38) and therefore still visible to every .cpp in this module — to
// no other module.

#include "Misc/AutomationTest.h"

#include "Dom/JsonObject.h"
#include "Engine/Engine.h"         // GEngine, CreateNewWorldContext, DestroyWorldContext
#include "Engine/World.h"
#include "GNAudioDirector.h" // LogGNLog
#include "GNVoiceSubsystem.h"
#include "HAL/FileManager.h" // IFileManager::Delete (byte-level ini guard)
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Class.h"          // UEnum::GetValueAsString
#include "UObject/Package.h"        // GetTransientPackage
#include "UObject/StrongObjectPtr.h" // TStrongObjectPtr
#include "UObject/UObjectGlobals.h" // MakeUniqueObjectName, EUniqueObjectNameOptions

namespace GNVoiceTestPrivate
{
	/** One manifest row, read WITHOUT the production parser.
	 *
	 *  Deliberately a separate implementation of the same shape: the production
	 *  loader in GNVoiceSubsystem.cpp validates and transforms, this one only
	 *  reads, so agreement between the two means something. */
	struct FManifestRow
	{
		FString FileRu;
		FString FileEn;
		FString Speaker;
		FString TextRu;
		FString TextEn;
		double DurRu = 0.0;
		double DurEn = 0.0;
	};

	/** Both languages, as a named array.
	 *
	 *  A range-for over a braced initializer_list of an enum class works, but a
	 *  named array is unambiguous under every compiler setting and reads better
	 *  at the call sites, which all want exactly this pair. */
	static constexpr EGNAudioLanguage BothLanguages[] = { EGNAudioLanguage::Russian, EGNAudioLanguage::English };

	/** Readable enum names — see the TestEqual section of the file header. */
	FString LangName(EGNAudioLanguage Lang)
	{
		return UEnum::GetValueAsString(Lang);
	}

	FString LineName(EGNVoiceLineId Line)
	{
		return UEnum::GetValueAsString(Line);
	}

	/** "ignat_01_ru.wav" -> "ignat_01". Independent of the production copy. */
	FString KeyOf(const FString& WavName)
	{
		FString Base = WavName;
		int32 Dot = INDEX_NONE;
		if (Base.FindLastChar(TEXT('.'), Dot) && Dot > 0)
		{
			Base.LeftInline(Dot);
		}
		if (Base.Len() > 3 && Base.EndsWith(TEXT("_ru")))
		{
			Base.LeftInline(Base.Len() - 3);
		}
		else if (Base.Len() > 3 && Base.EndsWith(TEXT("_en")))
		{
			Base.LeftInline(Base.Len() - 3);
		}
		return Base;
	}

	/** Absolute path of the manifest, resolved the way the subsystem resolves it. */
	FString ManifestPath()
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice/subtitles.json");
	}

	FString VoiceDir()
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice");
	}

	bool ReadManifest(TArray<FManifestRow>& OutRows, FString& OutError)
	{
		OutRows.Reset();
		FString Raw;
		if (!FFileHelper::LoadFileToString(Raw, *ManifestPath()))
		{
			OutError = FString::Printf(TEXT("cannot read %s"), *ManifestPath());
			return false;
		}

		TArray<TSharedPtr<FJsonValue>> Root;
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
		if (!FJsonSerializer::Deserialize(Reader, Root))
		{
			OutError = TEXT("subtitles.json is not a JSON array");
			return false;
		}

		// TryGet*, because a missing key here must be a readable test failure and
		// not a silent empty string. GetField returns a FJsonValueNull for an
		// absent key (JsonObject.cpp:357).
		for (const TSharedPtr<FJsonValue>& Item : Root)
		{
			const TSharedPtr<FJsonObject> Obj = Item->AsObject();
			if (!Obj.IsValid())
			{
				OutError = TEXT("a manifest row is not a JSON object");
				return false;
			}
			FManifestRow Row;
			if (!Obj->TryGetStringField(TEXT("file"), Row.FileRu) ||
				!Obj->TryGetStringField(TEXT("file_en"), Row.FileEn) ||
				!Obj->TryGetStringField(TEXT("speaker"), Row.Speaker) ||
				!Obj->TryGetStringField(TEXT("text_ru"), Row.TextRu) ||
				!Obj->TryGetStringField(TEXT("text_en"), Row.TextEn) ||
				!Obj->TryGetNumberField(TEXT("dur_ru"), Row.DurRu) ||
				!Obj->TryGetNumberField(TEXT("dur_en"), Row.DurEn))
			{
				OutError = TEXT("a manifest row is missing one of file/file_en/speaker/text_ru/text_en/dur_ru/dur_en");
				return false;
			}
			OutRows.Add(MoveTemp(Row));
		}

		if (OutRows.Num() == 0)
		{
			OutError = TEXT("subtitles.json has zero rows");
			return false;
		}
		return true;
	}

	/** Find a manifest row by line key, e.g. "grandpa_04". */
	const FManifestRow* FindRow(const TArray<FManifestRow>& Rows, const FString& Key)
	{
		return Rows.FindByPredicate([&Key](const FManifestRow& Row) { return KeyOf(Row.FileRu) == Key; });
	}

	/**
	 * A subsystem with no world, for the data tests.
	 *
	 *  TStrongObjectPtr rather than a bare pointer or TObjectPtr: the object is
	 *  created with GetTransientPackage() as its outer and no UPROPERTY
	 *  references it, so a collection during the test would otherwise be free to
	 *  take it away mid-assertion.
	 *
	 *  UWorldSubsystem::GetWorld() is `Cast<UWorld>(GetOuter())`
	 *  (WorldSubsystem.cpp:13-16), so this reports no world — which is exactly
	 *  the state that used to crash PlayVoiceLine on an unguarded
	 *  GetWorld()->GetFirstPlayerController(). It refuses instead, and that
	 *  refusal is asserted in FGNVoiceRefusalTest.
	 *
	 *  The subsystem is NOT initialized through a collection, so bInitialized is
	 *  false and UTickableWorldSubsystem::Tick would assert
	 *  (WorldSubsystem.cpp:91-93). Nothing here ticks it.
	 */
	TStrongObjectPtr<UGNVoiceSubsystem> MakeWorldlessSubsystem()
	{
		return TStrongObjectPtr<UGNVoiceSubsystem>(NewObject<UGNVoiceSubsystem>(GetTransientPackage()));
	}

	/**
	 * SetLanguage persists to Saved/GNVoice.ini. A test that calls it without
	 * this guard silently overwrites the developer's saved language preference,
	 * which is the kind of test that only surfaces weeks later as "why is my
	 * game in English again".
	 *
	 * ⛔ RESTORE IS BYTE-LEVEL ON PURPOSE: the GConfig route cannot restore
	 * unconditionally. `FConfigCacheIni::Find` marks a file it adds from disk
	 * `NoSave = true` (engine ConfigCacheIni.cpp:4452) and `SaveBranch` refuses
	 * to write NoSave branches (:1343-1346), so `SetString` + `Flush` is a
	 * no-op whenever the cached branch is the one Find created. It happens to
	 * work after a SetLanguage call today only because the product's write
	 * installs a saveable branch first (GConfig->SetFile, see
	 * GNVoiceSubsystem.cpp SetLanguage) — this guard must not depend on that.
	 * Raw bytes restore exactly, and deleting restores a first-run state.
	 */
	struct FScopedSavedLanguage
	{
		FScopedSavedLanguage()
			: IniPath(FPaths::ProjectSavedDir() / TEXT("GNVoice.ini"))
		{
			// Raw file state, NOT the cached value: the cache is exactly what
			// cannot be trusted to write back (see the comment above).
			bHadFile = FFileHelper::LoadFileToString(SavedContents, *IniPath);
		}

		~FScopedSavedLanguage()
		{
			if (bHadFile)
			{
				FFileHelper::SaveStringToFile(SavedContents, *IniPath);
			}
			else
			{
				IFileManager::Get().Delete(*IniPath, /*RequireExists*/ false, /*EvenReadOnly*/ true, /*Quiet*/ true);
			}
			// Leave no branch behind: the next GetString must answer from disk,
			// not from a cache entry this process installed. Both keys, because
			// Find() may have cached the file under the normalized path while
			// the writer installs it under the raw one.
			GConfig->UnloadFile(IniPath);
			GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath));
		}

		FString IniPath;
		FString SavedContents;
		bool bHadFile = false;
	};

	/** A real UWorld, so the subsystem exists the way it does in PIE.
	 *
	 *  CreateWorld + InitializeNewWorld is what installs the subsystem:
	 *  UWorld::InitWorld calls InitializeSubsystems (World.cpp:2447), and
	 *  InitializeNewWorld calls InitWorld unless bInSkipInitWorld
	 *  (World.cpp:2752-2761). Every heavy service is switched off — no physics
	 *  scene, no navigation, no AI, no hit proxies, no audio playback — because
	 *  the subject is the id/language plumbing, not a running game. */
	struct FScopedTestWorld
	{
		explicit FScopedTestWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			// A GLOBALLY UNIQUE object name, generated before the world is built —
			// not a hardcoded literal. All five world fixtures in this project do
			// this: GNNThreatCollisionTests.cpp:243, GNFearToolsTests.cpp:226,
			// GNChaseTests.cpp:507, GNTerminalStateTests.cpp:690 and this one.
			// It is correct hygiene and it is NOT what fixed the crash — see the
			// block at the end of this constructor for what did.
			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			// GetTransientPackage() is the 4th argument, InWorldPackage, and every
			// sibling passes it explicitly. Kept for consistency. It is NOT the crash
			// fix: with InWorldPackage nulled, UWorld::CreateWorld uses
			// GetTransientPackage() as the outer anyway, so passing it or not
			// resolves to the same object. Tried first, on the theory that the
			// omitted argument was the fault; the crash survived it unchanged.
			// Recorded so nobody repeats that experiment.
			// ⛔⛔ THE ACTUAL FIX, and it is a double initialisation. ⛔⛔
			//
			// UWorld::CreateWorld ALREADY INITIALISES THE WORLD. It calls
			// InitializeNewWorld for you, from inside itself:
			//
			//   World.cpp:2817  UWorld* UWorld::CreateWorld(..., const InitializationValues* InIVS,
			//                                              bool bInSkipInitWorld)
			//   World.cpp:2850    NewWorld->InitializeNewWorld(InIVS ? *InIVS : <defaults>,
			//                                              bInSkipInitWorld);
			//
			// And InitializeNewWorld builds a brand-new PersistentLevel and then
			// spawns the world's AWorldSettings into it under a CONSTANT, EXPLICITLY
			// REQUESTED name:
			//
			//   World.cpp:2694  PersistentLevel = NewObject<ULevel>(this, TEXT("PersistentLevel"));
			//   World.cpp:2723  // Set constant name for WorldSettings to make a network
			//                   // replication work between new worlds on host and client
			//   World.cpp:2724  SpawnInfo.Name = GEngine->WorldSettingsClass->GetFName();
			//   World.cpp:2725  AWorldSettings* WorldSettings = SpawnActor<AWorldSettings>(...);
			//
			// This fixture used to call CreateWorld(...) and THEN call
			// World->InitializeNewWorld(IVS) as a separate statement. That ran the
			// whole sequence TWICE on one UWorld, and the second pass re-requested the
			// same name "WorldSettings" for an actor the first pass had already
			// created. LevelActor.cpp:576 takes that branch, and because the spawn
			// asked for the name in Required_Fatal mode, :586 is a Fatal:
			//
			//   Fatal error: [File:...Engine\Private\LevelActor.cpp] [Line: 586]
			//   Cannot generate unique name for 'WorldSettings' in level
			//   'Level /Engine/Transient.<name>:PersistentLevel'.
			//     [Callstack] FGNVoiceMidPlaybackLanguageSwitchKeepsLineIdTest::RunTest()
			//               [E:\GNight\Source\GrandpaNight\Tests\GNSubtitleTests.cpp]
			//
			// So the fix is to initialise the world EXACTLY ONCE: hand the
			// InitializationValues straight to CreateWorld, which is what its
			// InIVS parameter exists for, and delete the separate InitializeNewWorld
			// call. Same IVS, same services switched off — one InitWorld instead of
			// two, so the WorldSettings spawn happens once and there is no second
			// request to collide with.
			//
			// Why no other fixture in the project hit this: the four others never
			// call InitializeNewWorld at all. Measured over the 11 test files, this
			// file was the only one that called it —
			//
			//   file                      InitializeNewWorld  CreateNewWorldContext
			//   GNSubtitleTests.cpp                    3                    2
			//   GNTerminalStateTests.cpp               2                    4
			//   GNChaseTests.cpp                       0                    3
			//   GNNThreatCollisionTests.cpp            0                    3
			//   GNFearToolsTests.cpp                   0                    2
			//   (the other 6 files create no world at all)
			//
			// — they go CreateWorld then InitializeActorsForPlay, which does not
			// rebuild the level. InitializeNewWorld cannot simply be swapped for
			// InitializeActorsForPlay here, because UGNVoiceSubsystem is a
			// UTickableWorldSubsystem (GNVoiceSubsystem.h:85) and
			// World->GetSubsystem<UGNVoiceSubsystem>() only returns something once
			// InitializeSubsystems has run inside it. That is why this file needs a
			// real initialised world at all — and why it needed the IVS.
			const UWorld::InitializationValues InitializationValues
			= UWorld::InitializationValues()
				.AllowAudioPlayback(false)
				.CreatePhysicsScene(false)
				.RequiresHitProxies(false)
				.CreateNavigation(false)
				.CreateAISystem(false)
				.ShouldSimulatePhysics(false)
				.CreateFXSystem(false)
				.SetTransactional(false);

			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage(),
				/*bAddToRoot=*/true, ERHIFeatureLevel::Num, &InitializationValues,
				/*bInSkipInitWorld=*/false);
			if (World == nullptr)
			{
				return;
			}

			// A world context on the engine, in the same order the four sibling
			// fixtures use (GNNThreatCollisionTests.cpp:252-257,
			// GNFearToolsTests.cpp:235-237, GNChaseTests.cpp:516-518,
			// GNTerminalStateTests.cpp:699-701). NOT the crash fix — the crash is
			// above and was already closed by initialising once — but the context is
			// what makes this world a well-behaved member of the engine's WorldList
			// instead of an orphan, and its absence was a real divergence from all
			// four references. Kept, with symmetric teardown below.
			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);
		}

		~FScopedTestWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			// Symmetric with the registration above, and in the same order the
			// siblings use (GNNThreatCollisionTests.cpp:299-306, GNFearToolsTests.cpp
			// and GNTerminalStateTests.cpp:876 all identical). Without
			// DestroyWorldContext the entry stays in the engine's WorldList and the
			// next fixture to run inherits it.
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			// CreateWorld's bAddToRoot defaults to true, so the world is still
			// rooted here. All four siblings RemoveFromRoot.
			World->RemoveFromRoot();
			World = nullptr;
			WorldContext = nullptr;
		}

		UGNVoiceSubsystem* Get() const
		{
			return World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;
		}

		const TCHAR* DebugName = TEXT("Unnamed");

		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};
}

// Exactly one filter flag (ProductFilter) plus at least one context flag
// (EditorContext) — AutomationTest.h:4127 and :4128-4134 enforce both at compile
// time.
static constexpr EAutomationTestFlags GNVoiceTestFlags =
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

/** The contract this file exists to defend: 22 logical lines, 44 files, both
 *  languages, nothing silently empty. */
static constexpr int32 ExpectedPairs = 22;
static constexpr int32 ExpectedFiles = 44;

// =========================================================================
// 1. The manifest itself is well-formed
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceManifestShapeTest,
	"GrandpaNight.Voice.ManifestIsWellFormed", GNVoiceTestFlags)

bool FGNVoiceManifestShapeTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TArray<FManifestRow> Rows;
	FString Error;
	if (!TestTrue(TEXT("subtitles.json parses into rows"), ReadManifest(Rows, Error)))
	{
		AddError(Error);
		return false;
	}

	TestEqual(TEXT("manifest holds 22 paired entries"), Rows.Num(), ExpectedPairs);

	TSet<FString> RuNames, EnNames, Keys;
	for (const FManifestRow& Row : Rows)
	{
		const FString KeyRu = KeyOf(Row.FileRu);
		const FString KeyEn = KeyOf(Row.FileEn);

		// The pair has to BE a pair. A row whose two names reduce to different
		// keys is the shape of bug where RU and EN subtitles drift apart.
		TestEqual(FString::Printf(TEXT("'%s' ru/en share a key"), *Row.FileRu), KeyRu, KeyEn);
		TestFalse(FString::Printf(TEXT("'%s' has a key"), *KeyRu), KeyRu.IsEmpty());

		TestFalse(FString::Printf(TEXT("'%s' has RU text"), *KeyRu), Row.TextRu.IsEmpty());
		TestFalse(FString::Printf(TEXT("'%s' has EN text"), *KeyRu), Row.TextEn.IsEmpty());
		TestTrue(FString::Printf(TEXT("'%s' dur_ru is positive"), *KeyRu), Row.DurRu > 0.0);
		TestTrue(FString::Printf(TEXT("'%s' dur_en is positive"), *KeyRu), Row.DurEn > 0.0);

		// A subtitle that never changes language is a localisation bug that
		// looks like a localisation feature in a screenshot.
		TestNotEqual(FString::Printf(TEXT("'%s' RU and EN text differ"), *KeyRu), Row.TextRu, Row.TextEn);

		RuNames.Add(Row.FileRu);
		EnNames.Add(Row.FileEn);
		Keys.Add(KeyRu);
	}

	TestEqual(TEXT("22 distinct RU filenames"), RuNames.Num(), ExpectedPairs);
	TestEqual(TEXT("22 distinct EN filenames"), EnNames.Num(), ExpectedPairs);
	TestEqual(TEXT("22 distinct line keys"), Keys.Num(), ExpectedPairs);
	return true;
}

// =========================================================================
// 2. All 44 ids resolve, in both languages, to files that exist
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceAllIdsResolveTest,
	"GrandpaNight.Voice.AllFortyFourIdsResolve", GNVoiceTestFlags)

bool FGNVoiceAllIdsResolveTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestNotNull(TEXT("subsystem constructed"), Subsystem.Get()))
	{
		return false;
	}
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// The enum must carry exactly the 22 lines the manifest declares. This is
	// the check that catches a line added to one side only.
	const int32 NumIds = GNNumVoiceLineIds();
	TestEqual(TEXT("EGNVoiceLineId exposes 22 playable ids"), NumIds, ExpectedPairs);

	int32 Resolved = 0;
	for (int32 Ordinal = 1; Ordinal <= NumIds; ++Ordinal)
	{
		const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ordinal);
		for (const EGNAudioLanguage Lang : BothLanguages)
		{
			const FString Path = Subsystem->ResolveVoiceFile(Id, Lang);
			const FString What = FString::Printf(TEXT("id %d (%s) resolves"), Ordinal, *LangName(Lang));

			if (!TestFalse(*What, Path.IsEmpty()))
			{
				continue;
			}
			if (!TestTrue(FString::Printf(TEXT("%s -> %s exists on disk"),
				*What, *FPaths::GetCleanFilename(Path)), FPaths::FileExists(Path)))
			{
				continue;
			}
			++Resolved;
		}
	}

	TestEqual(TEXT("all 44 id+language combinations resolve to a real file"), Resolved, ExpectedFiles);
	return true;
}

// =========================================================================
// 3. The RU/EN mapping is bijective and total
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceRuEnMappingIsBijectiveTest,
	"GrandpaNight.Voice.RuEnMappingIsBijectiveAndTotal", GNVoiceTestFlags)

bool FGNVoiceRuEnMappingIsBijectiveTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TArray<FManifestRow> Rows;
	FString Error;
	if (!TestTrue(TEXT("subtitles.json parses"), ReadManifest(Rows, Error)))
	{
		AddError(Error);
		return false;
	}

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// TOTAL: everything the manifest declares is reachable, and nothing else is.
	// Comparing the two SETS rather than counts is the part that matters — equal
	// counts with different members is exactly how a renamed file passes.
	TSet<FString> Declared, Produced;
	for (const FManifestRow& Row : Rows)
	{
		Declared.Add(FPaths::GetCleanFilename(Row.FileRu));
		Declared.Add(FPaths::GetCleanFilename(Row.FileEn));
	}
	for (int32 Ordinal = 1; Ordinal <= GNNumVoiceLineIds(); ++Ordinal)
	{
		const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ordinal);
		for (const EGNAudioLanguage Lang : BothLanguages)
		{
			const FString Path = Subsystem->ResolveVoiceFile(Id, Lang);
			if (!Path.IsEmpty())
			{
				Produced.Add(FPaths::GetCleanFilename(Path));
			}
		}
	}

	TestEqual(TEXT("manifest declares 44 filenames"), Declared.Num(), ExpectedFiles);
	TestEqual(TEXT("resolution produces 44 filenames"), Produced.Num(), ExpectedFiles);

	TArray<FString> OnlyDeclared, OnlyProduced;
	for (const FString& Name : Declared)
	{
		if (!Produced.Contains(Name))
		{
			OnlyDeclared.Add(Name);
		}
	}
	for (const FString& Name : Produced)
	{
		if (!Declared.Contains(Name))
		{
			OnlyProduced.Add(Name);
		}
	}
	TestEqual(TEXT("no declared file is unreachable"), OnlyDeclared.Num(), 0);
	TestEqual(TEXT("resolution invents no file"), OnlyProduced.Num(), 0);
	for (const FString& Name : OnlyDeclared) { AddError(FString::Printf(TEXT("declared but never resolved: %s"), *Name)); }
	for (const FString& Name : OnlyProduced) { AddError(FString::Printf(TEXT("resolved but not declared: %s"), *Name)); }

	// BIJECTIVE per language: the RU map and the EN map are both injective over
	// the 22 ids, and they land on the same key set.
	TSet<FString> RuKeys, EnKeys;
	for (int32 Ordinal = 1; Ordinal <= GNNumVoiceLineIds(); ++Ordinal)
	{
		const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ordinal);
		RuKeys.Add(KeyOf(FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Id, EGNAudioLanguage::Russian))));
		EnKeys.Add(KeyOf(FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Id, EGNAudioLanguage::English))));
	}
	TestEqual(TEXT("RU side is injective over 22 ids"), RuKeys.Num(), ExpectedPairs);
	TestEqual(TEXT("EN side is injective over 22 ids"), EnKeys.Num(), ExpectedPairs);
	TestEqual(TEXT("RU and EN cover the same 22 keys"), RuKeys.Difference(EnKeys).Num(), 0);
	return true;
}

// =========================================================================
// 4. Every file is the format the streaming path actually requires
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceFileFormatTest,
	"GrandpaNight.Voice.AllFilesArePcm16Mono48k", GNVoiceTestFlags)

bool FGNVoiceFileFormatTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	int32 Checked = 0;
	for (int32 Ordinal = 1; Ordinal <= GNNumVoiceLineIds(); ++Ordinal)
	{
		const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ordinal);
		for (const EGNAudioLanguage Lang : BothLanguages)
		{
			const FString Path = Subsystem->ResolveVoiceFile(Id, Lang);
			const FString Name = FPaths::GetCleanFilename(Path);

			// Parsed with the SAME function playback uses. A second decoder here
			// would let the test pass while the game refuses the file.
			TArray<uint8> Pcm;
			int32 Rate = 0;
			FString LoadError;
			if (!TestTrue(FString::Printf(TEXT("%s decodes"), *Name),
				Subsystem->LoadPcmFromDisk(Path, Rate, Pcm, &LoadError)))
			{
				AddError(FString::Printf(TEXT("%s (%s): %s"), *Name, *LangName(Lang), *LoadError));
				continue;
			}

			// ParseWav validates 16-bit and mono itself, so the rate is the only
			// format fact left to assert here.
			TestEqual(FString::Printf(TEXT("%s sample rate"), *Name), Rate, 48000);
			TestTrue(FString::Printf(TEXT("%s has samples"), *Name), Pcm.Num() > 0);
			// 16-bit mono => an even byte count. ParseWav trims a partial final
			// frame, so an odd count would mean that trimming stopped happening.
			TestEqual(FString::Printf(TEXT("%s is whole 16-bit mono frames"), *Name), Pcm.Num() % 2, 0);
			++Checked;
		}
	}

	TestEqual(TEXT("all 44 files decode"), Checked, ExpectedFiles);
	return true;
}

// =========================================================================
// 5. The subtitle window fits inside its audio, and by how much
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceSubtitleWindowWithinAudioTest,
	"GrandpaNight.Voice.SubtitleWindowWithinAudio", GNVoiceTestFlags)

bool FGNVoiceSubtitleWindowWithinAudioTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TArray<FManifestRow> Rows;
	FString Error;
	if (!TestTrue(TEXT("subtitles.json parses"), ReadManifest(Rows, Error)))
	{
		AddError(Error);
		return false;
	}

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// The RUNTIME subtitle window is the decoded sample count, not the manifest
	// number (UGNVoiceSubsystem::ActiveDuration = USoundWaveProcedural::Duration
	// over the queued PCM), so the window the player actually sees cannot
	// outlive its audio by construction. What is still worth measuring is the
	// DATA: how far the manifest's declared dur_ru/dur_en sit from the real
	// samples, and in which direction. That is the number that says whether sync
	// is real or approximate.
	//
	// Tolerance is the manifest's OWN quantisation, not a sample count.
	// subtitles.json stores durations to three decimals, so the largest
	// representable rounding error is +/- 0.5 ms and the assertion bound is set
	// at 1 ms.
	//
	// ⛔ THE MEASURED BASELINE IS 0.000 ms, NOT 0.5 ms (RV26-08). This comment
	// used to say "the worst deviation is 0.5 ms and the manifest sits LONG on
	// exactly 22 of the 44" - true when written, and falsified by the Beta 1
	// conform that rewrote every delivered file to round(dur x 48000) frames
	// (AGENTS.md section 6 item 7, _staging/w49_voice_conform.py). The current
	// run says `worst_over= +0.000000 s worst_under= 0.000000 s`
	// (_staging/testrun_w98b_nullrhi.log:4045). Leaving the old numbers here
	// would teach a maintainer to treat a 0.5 ms drift as the normal baseline,
	// and to re-derive the 1 ms bound as "2x the observed 0.5" instead of "2x
	// the data file's own quantum". The BOUND is unchanged and still right;
	// only the measurement of what this build actually does was stale.
	constexpr double ManifestQuantumSeconds = 0.001; // three-decimal field, so +/- 0.5 ms
	const double ToleranceSeconds = ManifestQuantumSeconds;

	double WorstOvershoot = 0.0;   // subtitle would outlast its audio
	double WorstUndershoot = 0.0;  // audio would outlast its subtitle
	FString WorstOvershootName, WorstUndershootName;

	for (const FManifestRow& Row : Rows)
	{
		const FString Key = KeyOf(Row.FileRu);

		// Resolve the id through the production lookup rather than assuming the
		// enum ordinal matches the manifest position — the very assumption the
		// subsystem used to make.
		EGNVoiceLineId Id = EGNVoiceLineId::None;
		for (int32 Ordinal = 1; Ordinal <= GNNumVoiceLineIds(); ++Ordinal)
		{
			const EGNVoiceLineId Candidate = static_cast<EGNVoiceLineId>(Ordinal);
			for (const EGNAudioLanguage Lang : BothLanguages)
			{
				if (KeyOf(FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Candidate, Lang))) == Key)
				{
					Id = Candidate;
					break;
				}
			}
			if (Id != EGNVoiceLineId::None)
			{
				break;
			}
		}
		if (Id == EGNVoiceLineId::None)
		{
			AddError(FString::Printf(TEXT("manifest key '%s' is not reachable from any id"), *Key));
			continue;
		}

		for (const EGNAudioLanguage Lang : BothLanguages)
		{
			const FString FileName = FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Id, Lang));
			const double Declared = (Lang == EGNAudioLanguage::English) ? Row.DurEn : Row.DurRu;

			TArray<uint8> Pcm;
			int32 Rate = 0;
			if (!TestTrue(FString::Printf(TEXT("%s decodes"), *FileName),
				Subsystem->LoadPcmFromDisk(Subsystem->ResolveVoiceFile(Id, Lang), Rate, Pcm)))
			{
				continue;
			}

			const double Measured = static_cast<double>(Pcm.Num()) / (2.0 * static_cast<double>(Rate));
			const double Delta = Declared - Measured; // > 0 => subtitle outlives audio

			TestTrue(FString::Printf(TEXT("%s subtitle window within %.4f s of the audio (delta %+.6f s)"),
				*FileName, ToleranceSeconds, Delta), FMath::Abs(Delta) <= ToleranceSeconds);

			if (Delta > WorstOvershoot)
			{
				WorstOvershoot = Delta;
				WorstOvershootName = FileName;
			}
			if (-Delta > WorstUndershoot)
			{
				WorstUndershoot = -Delta;
				WorstUndershootName = FileName;
			}
		}
	}

	// Evidence, not assertion: the numbers a reviewer needs to judge whether sync
	// is real or approximate. Both are sub-millisecond, which is what "the
	// manifest carries measured durations" looks like as opposed to "somebody
	// typed approximations next to the text".
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice test window-delta worst_over=%s %+.6f s  worst_under=%s %.6f s  tolerance=%.6f s"),
		*WorstOvershootName, WorstOvershoot, *WorstUndershootName, WorstUndershoot, ToleranceSeconds);
	return true;
}

// =========================================================================
// 6. SetLanguage flips which file a line resolves to, and is idempotent
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceLanguageSwitchTest,
	"GrandpaNight.Voice.SetLanguageFlipsResolutionAndIsIdempotent", GNVoiceTestFlags)

bool FGNVoiceLanguageSwitchTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	FScopedSavedLanguage RestoreIni;

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// Start from a known language rather than whatever the ini happened to hold.
	Subsystem->SetLanguage(EGNAudioLanguage::Russian);
	TestEqual(TEXT("starts in Russian"), LangName(Subsystem->GetLanguage()), LangName(EGNAudioLanguage::Russian));

	// grandpa_04 is NOT the widest RU/EN gap in the set: the live manifest has
	// 2.360 s RU vs 2.771 s EN (0.411 s apart); the widest is grandma_03 at
	// 2.039 vs 3.706 s. The 5.93/3.07 pair was the superseded XTTS-era table.
	const EGNVoiceLineId Probe = EGNVoiceLineId::Grandpa04;
	const FString RuPath = Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::Russian);
	const FString EnPath = Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::English);

	TestTrue(TEXT("probe resolves a RU file"), RuPath.EndsWith(TEXT("_ru.wav")));
	TestTrue(TEXT("probe resolves an EN file"), EnPath.EndsWith(TEXT("_en.wav")));
	TestNotEqual(TEXT("RU and EN resolve to different files"), RuPath, EnPath);

	// FLIP FORWARD. SetLanguage does not re-resolve a stored path; it changes the
	// language that PlayVoiceLine and ResolveVoiceFile read. So the honest test
	// is that the SUBSYSTEM's resolution flips, not that a local does.
	Subsystem->SetLanguage(EGNAudioLanguage::English);
	TestEqual(TEXT("language is now English"), LangName(Subsystem->GetLanguage()), LangName(EGNAudioLanguage::English));
	TestEqual(TEXT("English resolves the _en.wav file"),
		FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::English)),
		FPaths::GetCleanFilename(EnPath));
	TestNotEqual(TEXT("English no longer resolves the _ru.wav file"),
		FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::English)),
		FPaths::GetCleanFilename(RuPath));

	// IDEMPOTENT AS OBSERVED FROM A WORLDLESS SUBSYSTEM (RV26-09). The second
	// call must leave the stored language and its resolution unchanged.
	//
	// ⛔ WHAT THIS DOES NOT TEST, said out loud so the name stops implying it. The
	// audible half of the contract - SetLanguage restarts a live line, so a
	// redundant call would be a stutter - cannot run here: MakeWorldlessSubsystem
	// never starts a line, so ActiveLineId is EGNVoiceLineId::None and the restart
	// branch (GNVoiceSubsystem.cpp:303-308) is never entered. Delete the early-out
	// at :275-282 and every assertion below still passes: SetLanguage would assign
	// the same language, re-persist it, log, and with no active line do nothing
	// else. What is asserted here is the STORED value, which is what this fixture
	// can decide; the stutter contract needs a live line and a world, and is not
	// claimed by this test.
	Subsystem->SetLanguage(EGNAudioLanguage::English);
	TestEqual(TEXT("repeat call leaves the language alone"),
		LangName(Subsystem->GetLanguage()), LangName(EGNAudioLanguage::English));
	TestEqual(TEXT("repeat call leaves resolution alone"),
		FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::English)),
		FPaths::GetCleanFilename(EnPath));

	// FLIP BACK.
	Subsystem->SetLanguage(EGNAudioLanguage::Russian);
	TestEqual(TEXT("language returns to Russian"),
		LangName(Subsystem->GetLanguage()), LangName(EGNAudioLanguage::Russian));
	TestEqual(TEXT("Russian resolves the _ru.wav file again"),
		FPaths::GetCleanFilename(Subsystem->ResolveVoiceFile(Probe, EGNAudioLanguage::Russian)),
		FPaths::GetCleanFilename(RuPath));

	// The flip must hold for EVERY line, not just the probe — a per-line table
	// bug would otherwise hide behind one convenient sample.
	int32 Mismatches = 0;
	for (int32 Ordinal = 1; Ordinal <= GNNumVoiceLineIds(); ++Ordinal)
	{
		const EGNVoiceLineId Id = static_cast<EGNVoiceLineId>(Ordinal);
		if (!Subsystem->ResolveVoiceFile(Id, EGNAudioLanguage::Russian).EndsWith(TEXT("_ru.wav")) ||
			!Subsystem->ResolveVoiceFile(Id, EGNAudioLanguage::English).EndsWith(TEXT("_en.wav")))
		{
			++Mismatches;
			AddError(FString::Printf(TEXT("id %d does not map to a _ru/_en pair"), Ordinal));
		}
	}
	TestEqual(TEXT("every id maps to a _ru/_en pair"), Mismatches, 0);
	return true;
}

// =========================================================================
// 7. Refusals: a bad id and a missing file are refused, never played
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceRefusalTest,
	"GrandpaNight.Voice.BadIdAndMissingFileAreRefused", GNVoiceTestFlags)

bool FGNVoiceRefusalTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// EGNVoiceLineId::None is a real enum value that names no line.
	TestFalse(TEXT("None is refused"), Subsystem->PlayVoiceLine(EGNVoiceLineId::None));
	TestEqual(TEXT("None leaves no active line"),
		LineName(Subsystem->GetActiveLineId()), LineName(EGNVoiceLineId::None));

	// An out-of-range ordinal: the console trigger and any Blueprint cast can
	// both produce one, and it must not resolve onto a neighbouring line.
	TestFalse(TEXT("out-of-range id 999 is refused"), Subsystem->PlayVoiceLine(static_cast<EGNVoiceLineId>(999)));
	TestFalse(TEXT("out-of-range id 23 is refused"), Subsystem->PlayVoiceLine(static_cast<EGNVoiceLineId>(23)));

	// This subsystem has no world, which is the state that used to crash
	// PlayVoiceLine. It must now refuse cleanly, and refuse BEFORE touching any
	// active state, so nothing downstream believes a line is playing.
	TestFalse(TEXT("a line with no world is refused"),
		Subsystem->PlayVoiceLine(EGNVoiceLineId::Ignat01));

	// A missing file. This is the refusal the outcome depends on, and the
	// assertion is on the loader because making a real WAV disappear would mean
	// touching Audio\, which is outside what this change may modify.
	// LoadPcmFromDisk is the exact predicate PlayVoiceLine branches on, so a
	// pass here passes the production decision — just not end-to-end.
	const FString Missing = VoiceDir() / TEXT("this_file_does_not_exist_ru.wav");
	TArray<uint8> Pcm;
	int32 Rate = 0;
	FString LoadError;
	TestFalse(TEXT("a missing WAV is refused"), Subsystem->LoadPcmFromDisk(Missing, Rate, Pcm, &LoadError));
	TestFalse(TEXT("the missing-file refusal carries a reason"), LoadError.IsEmpty());

	// A real file that is not a WAV at all, proving the refusal is about CONTENT
	// and not merely about the name. subtitles.json is right there.
	TestFalse(TEXT("a non-RIFF file is refused"),
		Subsystem->LoadPcmFromDisk(ManifestPath(), Rate, Pcm, &LoadError));
	TestFalse(TEXT("the non-RIFF refusal carries a reason"), LoadError.IsEmpty());

	// Nothing above may have left the subsystem believing a line is playing.
	TestEqual(TEXT("no active line after the refusals"),
		LineName(Subsystem->GetActiveLineId()), LineName(EGNVoiceLineId::None));
	TestTrue(TEXT("no active subtitle after the refusals"), Subsystem->GetActiveSubtitle().IsEmpty());
	TestEqual(TEXT("no fade after the refusals"), Subsystem->GetSubtitleFade(), 0.0f);
	return true;
}

// =========================================================================
// 8. A line survives a mid-playback language switch with its ID intact
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoiceMidPlaybackLanguageSwitchKeepsLineIdTest,
	"GrandpaNight.Voice.MidPlaybackLanguageSwitchKeepsLineId", GNVoiceTestFlags)

bool FGNVoiceMidPlaybackLanguageSwitchKeepsLineIdTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	// WHY THIS TEST NEEDS A WORLD AND STILL NOT THE AUDIO DEVICE
	// --------------------------------------------------------
	// SetLanguage's mid-playback branch is guarded on there being a live line, so
	// a worldless subsystem can never reach it. A world is therefore required.
	// The audio device is not: this world has no PlayerController and no pawn,
	// so PlayVoiceLine takes its no-pawn path and the line is timed and
	// subtitled but inaudible. That is deliberate — it is the same path a cutscene
	// uses — which is why the assertion below is that PlayVoiceLine SUCCEEDS
	// there, and why "the line is audible" is not asserted here.
	//
	// The [GNLog] voice play line this test emits carries component=0 playing=0,
	// and that is the honest record: this test proves the plumbing, not the sound.

	FScopedSavedLanguage RestoreIni;

	TArray<FManifestRow> Rows;
	FString ReadError;
	if (!TestTrue(TEXT("subtitles.json parses"), ReadManifest(Rows, ReadError)))
	{
		AddError(ReadError);
		return false;
	}

	FScopedTestWorld TestWorld(TEXT("GNVoiceTestWorld"));
	UGNVoiceSubsystem* Subsystem = TestWorld.Get();
	if (!TestNotNull(TEXT("voice subsystem exists in the test world"), Subsystem))
	{
		return false;
	}
	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	Subsystem->SetLanguage(EGNAudioLanguage::Russian);

	// The subtitle assertions compare against the MANIFEST's declared text for
	// this line rather than a literal copied into this file. A hardcoded string
	// would break for a content reason — a re-record — and teach nothing about
	// the mapping, which is the thing actually under test.
	const FManifestRow* const ManifestLine = FindRow(Rows, TEXT("grandpa_04"));
	if (!TestNotNull(TEXT("grandpa_04 is in the manifest"), ManifestLine))
	{
		return false;
	}

	// grandpa_04 is NOT the widest RU/EN split in the set — the live manifest has
	// 2.360 s RU against 2.771 s EN, 0.411 s apart. (The 5.93/3.07 quoted here was
	// the XTTS-era _durations.json, superseded 2026-09-28.) The widest split is
	// grandma_03 at 2.039 vs 3.706 s = 1.667 s, as GNSubtitleWidget.h:83-86 records.
	// grandpa_04 still works as this test's fixture because every assertion below
	// reads the manifest's own values; a restart that drifted onto the wrong line is
	// obvious here because neighbouring ids have visibly different durations.
	const EGNVoiceLineId Line = EGNVoiceLineId::Grandpa04;

	// The cutscene contract, asserted on purpose. With no pawn the line is still
	// accepted, still timed, and still subtitled. Returning false here would drop
	// the subtitles for exactly the frames a cutscene needs, which is why
	// UGNSubtitleWidget keys off GetActiveSubtitle() and never off IsPlaying().
	TestTrue(TEXT("a line with no pawn is still accepted (cutscene path)"), Subsystem->PlayVoiceLine(Line));
	TestEqual(TEXT("the requested line is the active line"),
		LineName(Subsystem->GetActiveLineId()), LineName(Line));
	TestEqual(TEXT("the active subtitle is the manifest's RU text"),
		Subsystem->GetActiveSubtitle().ToString(), ManifestLine->TextRu);
	// Fade is computed from the measured length, so it starts at exactly zero.
	TestEqual(TEXT("fade starts at zero"), Subsystem->GetSubtitleFade(), 0.0f);

	// THE REGRESSION THIS TEST EXISTS FOR. SetLanguage restarts the live line and
	// used to recover which line that was with
	// `static_cast<EGNVoiceLineId>(ActiveIndex + 1)` — an arithmetic guess that
	// maps an array position onto a gameplay enum. It is right only while the
	// manifest happens to be written in enum order, which nothing enforces. With
	// the id carried instead, this holds regardless of manifest order.
	Subsystem->SetLanguage(EGNAudioLanguage::English);

	TestEqual(TEXT("the same line id survives the language switch"),
		LineName(Subsystem->GetActiveLineId()), LineName(Line));
	TestEqual(TEXT("the subtitle swapped to the manifest's EN text"),
		Subsystem->GetActiveSubtitle().ToString(), ManifestLine->TextEn);
	TestEqual(TEXT("the restarted line's language is English"),
		LangName(Subsystem->GetLanguage()), LangName(EGNAudioLanguage::English));

	// And back again, so the round trip is proven in both directions on a live
	// line rather than only RU -> EN.
	Subsystem->SetLanguage(EGNAudioLanguage::Russian);
	TestEqual(TEXT("the line id survives switching back"),
		LineName(Subsystem->GetActiveLineId()), LineName(Line));
	TestEqual(TEXT("the subtitle is RU again"),
		Subsystem->GetActiveSubtitle().ToString(), ManifestLine->TextRu);

	// RU and EN are separate timelines and the window follows the one actually
	// playing. This row's live gap is 2.360 s vs 2.771 s (0.411 s); the widest
	// row in the set is grandma_03 at 2.039 s vs 3.706 s, a 1.667 s gap. One
	// shared timeline would desync by up to that much, which is what the
	// per-language window in the subsystem exists to prevent.
	TestTrue(TEXT("still resolves the RU file"),
		Subsystem->ResolveVoiceFile(Line, EGNAudioLanguage::Russian).EndsWith(TEXT("grandpa_04_ru.wav")));
	TestTrue(TEXT("still resolves the EN file"),
		Subsystem->ResolveVoiceFile(Line, EGNAudioLanguage::English).EndsWith(TEXT("grandpa_04_en.wav")));

	// A new line replaces the old one rather than layering on top of it.
	TestTrue(TEXT("a second line is accepted"), Subsystem->PlayVoiceLine(EGNVoiceLineId::Grandma01));
	TestEqual(TEXT("a new line replaces the old one"),
		LineName(Subsystem->GetActiveLineId()), LineName(EGNVoiceLineId::Grandma01));
	return true;
}

// =========================================================================
// 9. SetLanguage really CREATES Saved/GNVoice.ini, and the product's own read
//    path round-trips what it wrote (w24)
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoicePersistenceTest,
	"GrandpaNight.Voice.LanguagePersistsToAnIniFile", GNVoiceTestFlags)

bool FGNVoicePersistenceTest::RunTest(const FString& Parameters)
{
	using namespace GNVoiceTestPrivate;

	// Byte-level guard: captures the developer's real file before this test
	// touches it and restores it on every exit path, including the early
	// returns below.
	FScopedSavedLanguage RestoreIni;
	const FString IniPath = RestoreIni.IniPath;

	// FIRST-RUN SETUP, and it is the honest one: the measured defect
	// (2026-12-10, w23 stage 4) was that the file was never created, so an
	// empty disk is the only start that can prove the fix. The cache eviction
	// is not redundant with the delete — a branch left by an earlier test or
	// by a previous write would let the GetString below answer without any
	// file existing, which is exactly how the old no-op stayed invisible.
	IFileManager::Get().Delete(*IniPath, /*RequireExists*/ false, /*EvenReadOnly*/ true, /*Quiet*/ true);
	GConfig->UnloadFile(IniPath);
	GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath));
	if (!TestFalse(TEXT("the test starts with no Saved/GNVoice.ini"), FPaths::FileExists(IniPath)))
	{
		return false;
	}

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestNotNull(TEXT("the voice subsystem is constructed"), Subsystem.Get()))
	{
		return false;
	}

	// The default is Russian (GNVoiceSubsystem.h:280), so this takes
	// SetLanguage's write branch. No line is active on a worldless subsystem,
	// so the mid-playback restart at the end of SetLanguage does not run.
	Subsystem->SetLanguage(EGNAudioLanguage::English);

	// 1. THE FILE NOW EXISTS. This is the assertion the defect failed: the old
	//    SetString + Flush left no file on disk, ever, on a first run.
	if (!TestTrue(TEXT("SetLanguage created Saved/GNVoice.ini"), FPaths::FileExists(IniPath)))
	{
		return false;
	}

	// 2. THE BYTES ON DISK carry the choice. Read raw, not through GConfig:
	//    GConfig would consult the branch the writer just installed and could
	//    pass on cache state even if the file were empty.
	FString Written;
	if (!TestTrue(TEXT("the new ini is readable"), FFileHelper::LoadFileToString(Written, *IniPath)))
	{
		return false;
	}
	TestTrue(TEXT("the file carries Language=en"), Written.Contains(TEXT("Language=en")));

	// 3. THE PRODUCT'S OWN READ PATH round-trips it - Initialize reads with
	//    exactly this call and this path (GNVoiceSubsystem.cpp:290). The
	//    UnloadFile first makes this a DISK read: a fresh process starts with
	//    an empty cache and Find loads the file from disk, whereas this process
	//    still holds the branch the writer installed.
	GConfig->UnloadFile(IniPath);
	GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath));
	FString RoundTripped;
	if (TestTrue(TEXT("GConfig->GetString reads the file back"),
		GConfig->GetString(TEXT("Audio"), TEXT("Language"), RoundTripped, IniPath)))
	{
		TestEqual(TEXT("the round-tripped value is en"), RoundTripped, FString(TEXT("en")));
	}

	// 4. A SECOND CHANGE REWRITES IT. The branch from the first write was
	//    evicted above and the file now exists on disk; this proves SetLanguage
	//    installs a saveable branch again on every change (that is what
	//    GConfig->SetFile in the product does), not only on the first run.
	Subsystem->SetLanguage(EGNAudioLanguage::Russian);
	FString Rewritten;
	if (!TestTrue(TEXT("the rewritten ini is readable"), FFileHelper::LoadFileToString(Rewritten, *IniPath)))
	{
		return false;
	}
	TestTrue(TEXT("the file carries Language=ru"), Rewritten.Contains(TEXT("Language=ru")));
	FString SecondRead;
	if (TestTrue(TEXT("GConfig->GetString reads the rewrite back"),
		GConfig->GetString(TEXT("Audio"), TEXT("Language"), SecondRead, IniPath)))
	{
		TestEqual(TEXT("the second write persisted ru"), SecondRead, FString(TEXT("ru")));
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
