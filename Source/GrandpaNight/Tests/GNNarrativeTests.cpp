// Night with Grandpa — automation tests for the G-5 narrative braid.
//
// WHAT THIS FILE POLICES
// ----------------------
// `_staging/roadmap/docs_4_spec.md:60` records the braid as UNVERIFIED /
// MISSING: "no note/collectible code or asset refs found — source search
// `1979|JobSlip|WorkNote` = comments only". The delivery is four files under
// Narrative/ (the note table, the note subsystem, the note actor, the
// phone-call map), one phone-call driver, and one input hook on AGNCharacter.
// Every one of them is a table with a caller, and this file is what keeps the
// three failure modes this project has shipped before from coming back:
//
//   * a TABLE nobody can reach (built, correct, never invoked — the defect the
//     voice layer shipped with for 11 of 22 lines);
//   * a PROMPT that names a key the pawn does not listen for (the "help screen
//     lies" family, one verb down);
//   * a LINE with TWO owners (the Ignat03 mistake; grandma_03 is CS_03's, and
//     this file asserts no phone beat re-owns it).
//
// WHAT IS ASSERTED AGAINST WHAT
// -----------------------------
//   * The three work-order phrases are transcribed HERE from GDD.md:81 and
//     checked against GDD.md ON DISK first, then against the table. A reworded
//     note is red, and so is a reworded GDD, and the failure says which.
//   * Placements are asserted against the level builders' numbers
//     (`_staging/build/build_home_umap.py`, `build_tower_umap.py`,
//     `_staging/eo_full_factory.json`), not against the table itself.
//   * The phone-call timing is checked against subtitles.json's OWN durations,
//     so "no line is cut mid-word" is arithmetic over the shipped manifest
//     rather than a comment.
//
// Every test carries a SABOTAGE RECIPE: the one-line product revert that must
// turn it red. A test that cannot fail is not a test.
//
// TEST MACRO AND FLAGS: same pair as GNVoiceTriggerTests.cpp — at least one
// application context and exactly one filter flag (AutomationTest.h:4601-4608).
// EditorContext | CommandletContext | ProductFilter, so the file runs headless
// under the `-nullrhi` commandlet where the suite of record is measured.
//
// THE WORLD FIXTURE is GNVoiceTriggerTests.cpp's FScopedVoiceTestWorld,
// transcribed rather than shared: a .cpp cannot be included from another .cpp,
// and this file must not edit a test file another lane owns.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h" // TActorRange in the fixture's teardown
#include "EnhancedActionKeyMapping.h"
#include "GNVoiceSubsystem.h"
#include "HAL/FileManager.h" // IFileManager::Delete (byte-level ini guard)
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Narrative/GNNoteActor.h"
#include "Narrative/GNNoteSubsystem.h"
#include "Narrative/GNNoteTable.h"
#include "Narrative/GNPhoneCallMap.h"
#include "Narrative/GNPhoneCallSubsystem.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Class.h"          // UEnum::GetValueAsString
#include "UObject/Package.h"        // GetTransientPackage
#include "UObject/UObjectGlobals.h" // MakeUniqueObjectName

namespace GNNarrativeTestPrivate
{
	static constexpr EAutomationTestFlags GNNarrativeTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/** Readable enum names for failure messages (TestEqual on an enum without a
	 *  ToString prints "The two values are not equal." with no values —
	 *  GNSubtitleTests.cpp:83-87 records the trap). */
	FString LineName(EGNVoiceLineId Line)
	{
		return UEnum::GetValueAsString(Line);
	}

	FString BeatName(EGNPhoneBeat Beat)
	{
		return UEnum::GetValueAsString(Beat);
	}

	/**
	 * True when Text carries Phrase with ONLY the first letter's case free — the
	 * matching rule GNNoteTable.h states ("case-insensitive only on the first
	 * letter, because a sentence starts with a capital").
	 *
	 * This is spelled out because FString's ESearchCase::IgnoreCase cannot do it
	 * on this engine: the fold is ASCII-only. `TChar::ToUpper`/`ToLower` are
	 * documented "Only converts ASCII characters, same as CRT to[w]upper() with
	 * standard C locale" (Engine/Source/Runtime/Core/Public/Misc/Char.h:77-91);
	 * FString::Find(IgnoreCase) routes to TCString::Strnistr
	 * (Runtime/Core/Private/Containers/String.cpp.inl:478-480, implementation
	 * Public/Misc/CString.h:874-912), whose first-letter gate compares through
	 * that fold (CString.h:893-911). A Cyrillic capital П (U+041F) and its
	 * lowercase п (U+043F) are therefore NEVER equal under IgnoreCase — and the
	 * GDD's phrases sit mid-sentence in lowercase while the shipped bodies start
	 * the sentence with a capital, which is exactly the shape that made all three
	 * body assertions red in the w17 suite.
	 */
	bool ContainsQuoteIgnoringFirstLetterCase(const FString& Text, const FString& Phrase)
	{
		if (Phrase.IsEmpty())
		{
			return false;
		}
		if (Text.Contains(Phrase, ESearchCase::CaseSensitive))
		{
			return true;
		}

		FString Flipped = Phrase;
		TCHAR First = Flipped[0];
		if (First >= TEXT('a') && First <= TEXT('z'))
		{
			First = static_cast<TCHAR>(First - (TEXT('a') - TEXT('A')));
		}
		else if (First >= TEXT('A') && First <= TEXT('Z'))
		{
			First = static_cast<TCHAR>(First + (TEXT('a') - TEXT('A')));
		}
		else if (First >= 0x0430 && First <= 0x044F) // Cyrillic а-я
		{
			First = static_cast<TCHAR>(First - 0x20); // -> А-Я
		}
		else if (First >= 0x0410 && First <= 0x042F) // Cyrillic А-Я
		{
			First = static_cast<TCHAR>(First + 0x20); // -> а-я
		}
		else if (First == 0x0451) // ё
		{
			First = static_cast<TCHAR>(0x0401); // Ё
		}
		else if (First == 0x0401) // Ё
		{
			First = static_cast<TCHAR>(0x0451); // ё
		}
		else
		{
			// No case to flip (digit/punctuation): the exact match above already
			// failed, so the phrase is genuinely absent.
			return false;
		}
		Flipped[0] = First;
		return Text.Contains(Flipped, ESearchCase::CaseSensitive);
	}

	/**
	 * A throwaway UWorld with its subsystems created AND begun play.
	 *
	 * GNVoiceTriggerTests.cpp's fixture, verbatim in shape: CreateWorld ->
	 * AddToRoot -> CreateNewWorldContext -> InitializeActorsForPlay ->
	 * SetBegunPlay, with the same symmetric teardown. CreateWorld (no
	 * InitializationValues argument) already runs InitializeNewWorld with the
	 * defaults, which is where world subsystems are installed —
	 * GNSubtitleTests.cpp:326-384 records why calling InitializeNewWorld a
	 * second time crashes, and why none of the other fixtures do.
	 */
	struct FScopedNarrativeWorld
	{
		explicit FScopedNarrativeWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false, WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedNarrativeWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : TActorRange<AActor>(World))
				{
					if (Actor)
					{
						Actor->RouteEndPlay(EEndPlayReason::LevelTransition);
					}
				}
			}

			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(/*bInformEngineOfWorld=*/false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedNarrativeWorld(const FScopedNarrativeWorld&) = delete;
		FScopedNarrativeWorld& operator=(const FScopedNarrativeWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }  // guards also test World == nullptr: the analyzer cannot model TestTrue's return

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine is null in this process, or UWorld::CreateWorld refused)"),
				DebugName);
		}

		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** Skip loudly, never silently: returning true keeps the suite green so a
	 *  real regression is the only red, and the warning keeps "passed" and
	 *  "never checked" from looking identical in the report. */
	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}

	static FActorSpawnParameters NarrativeSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	/**
	 * The language preference, saved and restored around a test that calls
	 * SetLanguage (it persists to Saved/GNVoice.ini). A test that leaves the
	 * game in English changes what the NEXT full run ships.
	 *
	 * Adapted from GNSubtitleTests.cpp FScopedSavedLanguage (w24 voice-persist
	 * receipt §6 residual 1). ⛔ RESTORE IS BYTE-LEVEL ON PURPOSE: the GConfig
	 * route cannot restore unconditionally. `FConfigCacheIni::Find` marks a file
	 * it adds from disk `NoSave = true` (engine ConfigCacheIni.cpp:4452) and
	 * `SaveBranch` refuses to write NoSave branches (:1343-1346), so `SetString`
	 * + `Flush` is a silent no-op whenever the cached branch is the one Find
	 * created — a restore that runs without a product write in between restores
	 * nothing. It happens to work after a SetLanguage call today only because
	 * the product's write installs a saveable branch first (GConfig->SetFile,
	 * see GNVoiceSubsystem.cpp SetLanguage) — this guard must not depend on
	 * that. Raw bytes restore exactly, and deleting restores a first-run state.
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

	/** One row of subtitles.json, read without the production parser. */
	struct FPhoneManifestRow
	{
		FString FileRu;
		double DurRu = 0.0;
		double DurEn = 0.0;
	};

	/** "grandma_01_ru.wav" -> "grandma_01". Independent of the production copy. */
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

	FString ManifestPath()
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice/subtitles.json");
	}

	bool ReadPhoneManifest(TArray<FPhoneManifestRow>& OutRows, FString& OutError)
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

		for (const TSharedPtr<FJsonValue>& Item : Root)
		{
			const TSharedPtr<FJsonObject> Obj = Item->AsObject();
			if (!Obj.IsValid())
			{
				OutError = TEXT("a manifest row is not a JSON object");
				return false;
			}
			FPhoneManifestRow Row;
			if (!Obj->TryGetStringField(TEXT("file"), Row.FileRu) ||
				!Obj->TryGetNumberField(TEXT("dur_ru"), Row.DurRu) ||
				!Obj->TryGetNumberField(TEXT("dur_en"), Row.DurEn))
			{
				OutError = TEXT("a manifest row is missing file/dur_ru/dur_en");
				return false;
			}
			OutRows.Add(Row);
		}
		return true;
	}

	const FPhoneManifestRow* FindManifestRow(const TArray<FPhoneManifestRow>& Rows, const TCHAR* Key)
	{
		for (const FPhoneManifestRow& Row : Rows)
		{
			if (KeyOf(Row.FileRu) == Key)
			{
				return &Row;
			}
		}
		return nullptr;
	}
}

// =========================================================================
// 1. The note table is well-formed, and the park is empty ON PURPOSE.
// =========================================================================

/**
 * Sabotage: in GNNoteTable.cpp set one row's BodyEn to TEXT("") — the failure
 * names the row by id. Red: that row's non-empty assertion (and the count
 * assertion if a row was deleted instead).
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativeNoteTableRowsAreWellFormedTest,
	"NightWithGrandpa.Narrative.NoteTable.RowsAreWellFormed",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativeNoteTableRowsAreWellFormedTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	// The shipped count. Not a design ceiling — the assertion exists so a row
	// silently DELETED is a red test and not a shorter table.
	const int32 ExpectedNotes = 7;
	if (!TestEqual(TEXT("the braid ships seven notes"), UGNNoteTable::NumNotes(), ExpectedNotes))
	{
		return false;
	}

	TSet<FName> Ids;
	int32 QuoteRows = 0;
	for (int32 Index = 0; Index < UGNNoteTable::NumNotes(); ++Index)
	{
		FGNNoteRow Row;
		if (!TestTrue(FString::Printf(TEXT("row %d reads back"), Index),
			UGNNoteTable::GetNote(Index, Row)))
		{
			continue;
		}

		const FString Id = Row.NoteId.ToString();
		TestFalse(FString::Printf(TEXT("row %d has an id"), Index), Row.NoteId.IsNone());
		TestEqual(FString::Printf(TEXT("note id '%s' is unique"), *Id),
			Ids.Contains(Row.NoteId) ? 1 : 0, 0);
		Ids.Add(Row.NoteId);

		// Only levels that exist. A typo here is a note no night can ever reach
		// (the level-cue table had the same class of bug reachable by a typo).
		const bool bKnownLevel =
			Row.Level == FName(TEXT("L_FactoryNight")) ||
			Row.Level == FName(TEXT("L_TowerNight")) ||
			Row.Level == FName(TEXT("L_HomeDawn"));
		TestTrue(FString::Printf(TEXT("'%s' names a shipped level (got %s)"), *Id, *Row.Level.ToString()),
			bKnownLevel);

		TestFalse(FString::Printf(TEXT("'%s' has a zone label"), *Id), FString(Row.Zone).IsEmpty());
		TestFalse(FString::Printf(TEXT("'%s' has a source citation"), *Id), FString(Row.Source).IsEmpty());

		const FString TitleRu(Row.TitleRu);
		const FString TitleEn(Row.TitleEn);
		const FString BodyRu(Row.BodyRu);
		const FString BodyEn(Row.BodyEn);
		TestFalse(FString::Printf(TEXT("'%s' has a RU title"), *Id), TitleRu.IsEmpty());
		TestFalse(FString::Printf(TEXT("'%s' has an EN title"), *Id), TitleEn.IsEmpty());
		TestFalse(FString::Printf(TEXT("'%s' has a RU body"), *Id), BodyRu.IsEmpty());
		TestFalse(FString::Printf(TEXT("'%s' has an EN body"), *Id), BodyEn.IsEmpty());
		// A "translation" that is the Russian string copied is not a translation.
		TestNotEqual(FString::Printf(TEXT("'%s' body is translated, not copied"), *Id), BodyRu, BodyEn);

		TestTrue(FString::Printf(TEXT("'%s' has a finite position"), *Id),
			FMath::IsFinite(Row.Location.X) && FMath::IsFinite(Row.Location.Y) && FMath::IsFinite(Row.Location.Z));

		if (Row.bGddQuote)
		{
			++QuoteRows;
		}
	}

	// Three rows quote GDD.md:81 and no more: a fourth "quote" would be a row
	// claiming GDD text the GDD does not contain, which the test below would
	// also catch — this one names the count.
	TestEqual(TEXT("exactly three rows are GDD.md:81 quotes"), QuoteRows, 3);

	// The park carries no note BY DESIGN (GNNoteTable.h:51-53). Asserting the
	// zero keeps "the park is empty" from being confused with "the park was
	// forgotten", in either direction.
	TestEqual(TEXT("the park deliberately carries no note"),
		UGNNoteTable::NumNotesForLevel(FName(TEXT("L_ParkNight"))), 0);
	TestEqual(TEXT("the factory carries four papers"),
		UGNNoteTable::NumNotesForLevel(FName(TEXT("L_FactoryNight"))), 4);
	TestEqual(TEXT("the tower carries one rounds board"),
		UGNNoteTable::NumNotesForLevel(FName(TEXT("L_TowerNight"))), 1);
	TestEqual(TEXT("home carries two papers"),
		UGNNoteTable::NumNotesForLevel(FName(TEXT("L_HomeDawn"))), 2);

	return true;
}

// =========================================================================
// 2. GDD.md:81's phrases are in the GDD on disk AND in the shipped bodies.
// =========================================================================

/**
 * Sabotage: reword the 1979 body to "Проверил карусели — чисто." in
 * GNNoteTable.cpp. Red: the substring assertion for factory_workorder_1979.
 * (The GDD-side assertions stay green, which is the point: the test separates
 * "the GDD says this" from "the table still quotes it".)
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativeGddPhrasesOnDiskTest,
	"NightWithGrandpa.Narrative.NoteTable.GddPhrasesAreOnDiskAndInTheTable",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativeGddPhrasesOnDiskTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	// Transcribed from GDD.md:81 INDEPENDENTLY of GNNoteTable.cpp. Matching frees
	// ONLY the first letter's case (each phrase starts a sentence in the table and
	// sits mid-sentence in the GDD), spelled out in
	// ContainsQuoteIgnoringFirstLetterCase because ESearchCase::IgnoreCase folds
	// ASCII only and can never match Cyrillic П against п.
	static const TCHAR* const GddPhrases[] =
	{
		TEXT("проверил карусели, всё чисто"),
		TEXT("грипп, в цех не пошёл"),
		TEXT("внук родился, карусели починил"),
	};
	static const TCHAR* const QuoteIds[] =
	{
		TEXT("factory_workorder_1979"),
		TEXT("factory_workorder_1983"),
		TEXT("factory_workorder_1987"),
	};

	FString Gdd;
	const FString GddPath = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("GDD.md");
	if (!TestTrue(FString::Printf(TEXT("GDD.md is readable at %s"), *GddPath),
		FFileHelper::LoadFileToString(Gdd, *GddPath)))
	{
		return false;
	}

	const int32 PhraseCount = static_cast<int32>(UE_ARRAY_COUNT(GddPhrases));
	for (int32 Index = 0; Index < PhraseCount; ++Index)
	{
		TestTrue(FString::Printf(TEXT("GDD.md still carries the phrase '%s'"), GddPhrases[Index]),
			ContainsQuoteIgnoringFirstLetterCase(Gdd, GddPhrases[Index]));

		FGNNoteRow Row;
		if (!TestTrue(FString::Printf(TEXT("'%s' is in the table"), QuoteIds[Index]),
			UGNNoteTable::FindNote(FName(QuoteIds[Index]), Row)))
		{
			continue;
		}
		TestTrue(FString::Printf(TEXT("'%s' is marked as a GDD quote"), QuoteIds[Index]), Row.bGddQuote);
		TestTrue(FString::Printf(TEXT("'%s' quotes the GDD phrase '%s' verbatim"),
			QuoteIds[Index], GddPhrases[Index]),
			ContainsQuoteIgnoringFirstLetterCase(FString(Row.BodyRu), GddPhrases[Index]));
	}

	return true;
}

// =========================================================================
// 3. Placements match the measured level geometry.
// =========================================================================

/**
 * Sabotage: move tower_workorder_rounds to FVector(-430, 0, 100) in
 * GNNoteTable.cpp. Red: the Z4 deck-height assertion, by id.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePlacementMatchesGeometryTest,
	"NightWithGrandpa.Narrative.NoteTable.PlacementMatchesTheLevelGeometry",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePlacementMatchesGeometryTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	// The numbers below are transcribed from the level builders, not from the
	// note table:
	//   _staging/eo_full_factory.json  floor +-3000, walls +-6000, machine tops z=300
	//   _staging/build/build_home_umap.py  H1 x 0..320 y 0..260; H5 x 640..1020 y 180..520
	//   _staging/build/build_tower_umap.py  Z4 deck top z=1600 (decks z 240..1721),
	//                                       SM_Tower_Tank radius 348, shaft radius 500
	const float FactoryHalfExtent = 5950.0f;

	FGNNoteRow Row;
	// --- Factory: four papers, inside the hall, at reachable heights ---
	static const TCHAR* const FactoryIds[] =
	{
		TEXT("factory_workorder_1979"), TEXT("factory_workorder_1983"),
		TEXT("factory_workorder_1987"), TEXT("factory_workorder_1991"),
	};
	for (const TCHAR* Id : FactoryIds)
	{
		if (!TestTrue(FString::Printf(TEXT("'%s' is in the table"), Id),
			UGNNoteTable::FindNote(FName(Id), Row)))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("'%s' belongs to the factory"), Id),
			Row.Level, FName(TEXT("L_FactoryNight")));
		TestTrue(FString::Printf(TEXT("'%s' is inside the factory hall (%.0f,%.0f)"),
			Id, Row.Location.X, Row.Location.Y),
			FMath::Abs(Row.Location.X) <= FactoryHalfExtent && FMath::Abs(Row.Location.Y) <= FactoryHalfExtent);
		TestTrue(FString::Printf(TEXT("'%s' sits at hand height (z=%.0f)"), Id, Row.Location.Z),
			Row.Location.Z >= 100.0f && Row.Location.Z <= 400.0f);
	}

	// The 1979 paper is pinned to SM_Machine_1 (0,-3000,150), bounds
	// x -200..200, y -3100..-2900 — 20 cm proud of the room-facing face.
	if (TestTrue(TEXT("factory_workorder_1979 is in the table"),
		UGNNoteTable::FindNote(FName(TEXT("factory_workorder_1979")), Row)))
	{
		TestTrue(FString::Printf(TEXT("1979 sits on SM_Machine_1's room face (y=%.0f)"), Row.Location.Y),
			FMath::Abs(Row.Location.X) <= 200.0f && Row.Location.Y >= -2900.0f && Row.Location.Y <= -2800.0f);
	}

	// --- Home: H1 vestibule (SM_Home_Chest) and H5 bedroom (SM_Home_Bed) ---
	if (TestTrue(TEXT("home_workorder_stack is in the table"),
		UGNNoteTable::FindNote(FName(TEXT("home_workorder_stack")), Row)))
	{
		TestEqual(TEXT("the stack belongs to Home"), Row.Level, FName(TEXT("L_HomeDawn")));
		TestTrue(FString::Printf(TEXT("the stack sits on SM_Home_Chest in H1 (%.0f,%.0f)"),
			Row.Location.X, Row.Location.Y),
			Row.Location.X >= 18.5f && Row.Location.X <= 113.9f &&
			Row.Location.Y >= 197.0f && Row.Location.Y <= 247.9f &&
			Row.Location.Z >= 49.4f);
	}
	if (TestTrue(TEXT("home_pharmacy_memo is in the table"),
		UGNNoteTable::FindNote(FName(TEXT("home_pharmacy_memo")), Row)))
	{
		TestEqual(TEXT("the memo belongs to Home"), Row.Level, FName(TEXT("L_HomeDawn")));
		TestTrue(FString::Printf(TEXT("the memo sits on SM_Home_Bed in H5 (%.0f,%.0f)"),
			Row.Location.X, Row.Location.Y),
			Row.Location.X >= 700.0f && Row.Location.X <= 900.4f &&
			Row.Location.Y >= 240.0f && Row.Location.Y <= 380.4f &&
			Row.Location.Z >= 76.2f);
	}

	// --- Tower: the Z4 tank ring, on the deck, outside the tank ---
	if (TestTrue(TEXT("tower_workorder_rounds is in the table"),
		UGNNoteTable::FindNote(FName(TEXT("tower_workorder_rounds")), Row)))
	{
		TestEqual(TEXT("the rounds board belongs to the tower"), Row.Level, FName(TEXT("L_TowerNight")));
		TestTrue(FString::Printf(TEXT("the rounds board is at Z4 deck height (z=%.0f)"), Row.Location.Z),
			Row.Location.Z > 1600.0f && Row.Location.Z <= 1721.0f);
		const float RadiusCm = FVector2D(Row.Location.X, Row.Location.Y).Size();
		TestTrue(FString::Printf(TEXT("the rounds board is on the ring outside the tank (r=%.0f)"), RadiusCm),
			RadiusCm > 348.0f && RadiusCm <= 500.0f);
	}

	return true;
}

// =========================================================================
// 4. The collected set counts once, and only real ids.
// =========================================================================

/**
 * Sabotage: in GNNoteSubsystem::MarkCollected drop the `Collected.Contains`
 * check so it always returns true. Red: "the second read is not a first time".
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativeNoteSubsystemCollectsOnceTest,
	"NightWithGrandpa.Narrative.NoteSubsystem.CollectsOnce",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativeNoteSubsystemCollectsOnceTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	FScopedNarrativeWorld TestWorld(TEXT("GNNarrativeNotesWorld"));
	if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)
	{
		return SkipWithReason(*this, TEXT("no world, so the subsystem lifetime cannot be exercised"));
	}

	UGNNoteSubsystem* const Notes = TestWorld.World->GetSubsystem<UGNNoteSubsystem>();
	if (!TestNotNull(TEXT("the note subsystem exists in a game world"), Notes))
	{
		return false;
	}

	const FName Id(TEXT("factory_workorder_1979"));
	const FName Level(TEXT("L_FactoryNight"));

	TestFalse(TEXT("a fresh world has nothing collected"), Notes->IsCollected(Id));
	TestEqual(TEXT("a fresh world counts zero"), Notes->GetCollectedCount(), 0);

	TestTrue(TEXT("the first read is a first time"), Notes->MarkCollected(Id));
	TestTrue(TEXT("the note is now collected"), Notes->IsCollected(Id));
	TestFalse(TEXT("the second read is not a first time"), Notes->MarkCollected(Id));
	TestEqual(TEXT("the count is one, not two"), Notes->GetCollectedCount(), 1);
	TestEqual(TEXT("one of four in the factory"), Notes->GetCollectedCountForLevel(Level), 1);
	TestEqual(TEXT("the factory roster is four"), Notes->GetTotalCountForLevel(Level), 4);

	// An unknown id is a placement typo: refused, count untouched.
	TestFalse(TEXT("an unknown id is refused"),
		Notes->MarkCollected(FName(TEXT("not_a_real_note"))));
	TestEqual(TEXT("a typo does not inflate the count"), Notes->GetCollectedCount(), 1);
	TestFalse(TEXT("and it is not remembered as collected"),
		Notes->IsCollected(FName(TEXT("not_a_real_note"))));

	Notes->ResetCollected();
	TestEqual(TEXT("reset empties the set"), Notes->GetCollectedCount(), 0);
	TestFalse(TEXT("and the note is uncollected again"), Notes->IsCollected(Id));

	return true;
}

// =========================================================================
// 5. The character hook: register -> R -> read -> collected, in two languages.
// =========================================================================

/**
 * Sabotage: in AGNNoteActor::ReadNote remove the `Notes->MarkCollected(NoteId)`
 * call. Red: "the note counts as collected" — the text assertions stay green,
 * which is the split the actor's contract describes (show always, count once).
 * Second sabotage, same file: make ResolveLanguage always return Russian. Red:
 * the two EN assertions.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativeNoteActorHookTest,
	"NightWithGrandpa.Narrative.NoteActor.ReadsThroughTheCharacterHook",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativeNoteActorHookTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	FScopedSavedLanguage RestoreIni;

	FScopedNarrativeWorld TestWorld(TEXT("GNNarrativeActorWorld"));
	if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)
	{
		return SkipWithReason(*this, TEXT("no world, so the overlap registration cannot be exercised"));
	}

	UGNVoiceSubsystem* const Voice = TestWorld.World->GetSubsystem<UGNVoiceSubsystem>();
	UGNNoteSubsystem* const Notes = TestWorld.World->GetSubsystem<UGNNoteSubsystem>();
	if (!TestNotNull(TEXT("the voice subsystem exists"), Voice) ||
		!TestNotNull(TEXT("the note subsystem exists"), Notes))
	{
		return false;
	}
	Voice->SetLanguage(EGNAudioLanguage::Russian);

	AGNCharacter* const Player = TestWorld.World->SpawnActor<AGNCharacter>(
		FVector::ZeroVector, FRotator::ZeroRotator, NarrativeSpawnParams());
	AGNNoteActor* const Note = TestWorld.World->SpawnActor<AGNNoteActor>(
		FVector(50.0f, 0.0f, 0.0f), FRotator::ZeroRotator, NarrativeSpawnParams());
	if (!TestNotNull(TEXT("a player pawn spawned"), Player) ||
		!TestNotNull(TEXT("a note actor spawned"), Note))
	{
		return false;
	}

	const FName NoteId(TEXT("factory_workorder_1979"));
	Note->NoteId = NoteId;

	// Nothing registered yet: R has nothing to read and says so.
	TestFalse(TEXT("R refuses with no note in range"), Player->TryInteract());
	TestEqual(TEXT("and nothing was collected"), Notes->GetCollectedCount(), 0);

	// The prompt names the key the pawn actually listens for, read from the one
	// owner of that key — a second literal is how a prompt starts lying.
	const FString InteractKeyName = AGNCharacter::GetInteractKey().GetDisplayName().ToString();
	TestTrue(FString::Printf(TEXT("the RU prompt names the interact key '%s'"), *InteractKeyName),
		Note->GetPromptText().ToString().Contains(InteractKeyName));
	TestTrue(TEXT("the RU prompt is Russian"), Note->GetPromptText().ToString().Contains(TEXT("Прочитать")));

	// The real hook: the overlap handler's call, then R.
	Player->RegisterNoteActor(Note);
	if (!TestTrue(TEXT("R reads the registered note"), Player->TryInteract()))
	{
		return false;
	}
	TestTrue(TEXT("the note counts as collected"), Note->IsCollected());
	TestEqual(TEXT("exactly one note collected"), Notes->GetCollectedCount(), 1);
	TestEqual(TEXT("the actor shows the table's RU title"),
		Note->GetNoteTitle().ToString(),
		UGNNoteTable::GetNoteTitle(NoteId, EGNAudioLanguage::Russian).ToString());
	TestEqual(TEXT("the actor shows the table's RU body"),
		Note->GetNoteBody().ToString(),
		UGNNoteTable::GetNoteBody(NoteId, EGNAudioLanguage::Russian).ToString());

	// A RE-READ shows the text again and does not count twice.
	TestTrue(TEXT("a re-read still shows the note"), Player->TryInteract());
	TestEqual(TEXT("a re-read is not a second collection"), Notes->GetCollectedCount(), 1);

	// An unknown id refuses AND does not count, even when it is the nearest.
	AGNNoteActor* const Typo = TestWorld.World->SpawnActor<AGNNoteActor>(
		FVector(10.0f, 0.0f, 0.0f), FRotator::ZeroRotator, NarrativeSpawnParams());
	if (!TestNotNull(TEXT("the typo note spawned"), Typo))
	{
		return false;
	}
	Typo->NoteId = FName(TEXT("not_a_real_note"));
	Player->RegisterNoteActor(Typo);
	TestFalse(TEXT("a note with an unknown id refuses to read"), Player->TryInteract());
	TestEqual(TEXT("and the typo does not inflate the count"), Notes->GetCollectedCount(), 1);
	Player->UnregisterNoteActor(Typo);

	// The language switch reaches the actor through the voice subsystem.
	Voice->SetLanguage(EGNAudioLanguage::English);
	TestEqual(TEXT("the actor shows the table's EN title"),
		Note->GetNoteTitle().ToString(),
		UGNNoteTable::GetNoteTitle(NoteId, EGNAudioLanguage::English).ToString());
	TestEqual(TEXT("the actor shows the table's EN body"),
		Note->GetNoteBody().ToString(),
		UGNNoteTable::GetNoteBody(NoteId, EGNAudioLanguage::English).ToString());
	TestTrue(TEXT("the EN prompt names the interact key"),
		Note->GetPromptText().ToString().Contains(InteractKeyName));

	// Leaving the sphere ends the offer.
	Player->UnregisterNoteActor(Note);
	TestFalse(TEXT("R refuses again once the note is out of range"), Player->TryInteract());

	return true;
}

// =========================================================================
// 6. Every phone beat names the line the design assigns, and no cutscene line.
// =========================================================================

/**
 * Sabotage: point IntroNotByWindow at Grandma01 in GNPhoneCallMap.cpp. Red:
 * the per-beat line assertion names both beats sharing one line.
 * Second sabotage: add a beat mapped to Grandma03. Red: the CS_03-ownership
 * assertion and the row count.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePhoneBeatsNameLinesTest,
	"NightWithGrandpa.Narrative.PhoneMap.BeatsNameTheDesignsLines",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePhoneBeatsNameLinesTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	// The design's mapping, transcribed from GDD.md:225 / :113-114 +
	// Research/SEQUENCER_BUILD_SPEC.md INTRO.4/5 and FINALE.6 — NOT read from
	// the product table, so a repointed row fails here instead of agreeing
	// with itself.
	struct FExpectedBeat
	{
		EGNPhoneBeat Beat;
		EGNVoiceLineId Line;
		const TCHAR* Level;
	};
	static const FExpectedBeat Expected[] =
	{
		{ EGNPhoneBeat::IntroShift,      EGNVoiceLineId::Grandma01, TEXT("L_ParkNight") },
		{ EGNPhoneBeat::IntroNotByWindow, EGNVoiceLineId::Grandma02, TEXT("L_ParkNight") },
		{ EGNPhoneBeat::IntroGoodnight,  EGNVoiceLineId::Grandma04, TEXT("L_ParkNight") },
		{ EGNPhoneBeat::FinaleCallback,  EGNVoiceLineId::Ignat09,   TEXT("L_HomeDawn") },
	};

	const int32 ExpectedCount = UE_ARRAY_COUNT(Expected);
	if (!TestEqual(TEXT("the phone map has exactly four rows"),
		UGNPhoneCallMap::NumPhoneBeats(), ExpectedCount))
	{
		return false;
	}

	TSet<int32> SeenLines;
	for (const FExpectedBeat& Want : Expected)
	{
		FGNPhoneBeatRow Row;
		if (!TestTrue(FString::Printf(TEXT("beat %s has a row"), *BeatName(Want.Beat)),
			UGNPhoneCallMap::FindPhoneBeat(Want.Beat, Row)))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("%s plays the design's line"), *BeatName(Want.Beat)),
			LineName(Row.Line), LineName(Want.Line));
		TestEqual(FString::Printf(TEXT("%s belongs to %s"), *BeatName(Want.Beat), Want.Level),
			Row.Level, FName(Want.Level));
		TestFalse(FString::Printf(TEXT("%s has a log token"), *BeatName(Want.Beat)),
			FString(Row.Name).IsEmpty());
		TestFalse(FString::Printf(TEXT("%s has a source citation"), *BeatName(Want.Beat)),
			FString(Row.Source).IsEmpty());
		TestTrue(FString::Printf(TEXT("%s fires at a positive second"), *BeatName(Want.Beat)),
			Row.AtSeconds > 0.0f);
		SeenLines.Add((int32)Row.Line);
	}
	TestEqual(TEXT("no two beats share one line"), SeenLines.Num(), ExpectedCount);

	// ONE LINE, ONE OWNER. grandma_03 is CS_03_Dawn's (design_voice_triggers.md
	// §2 row 21). A phone beat re-owning it would double-fire the line the
	// cutscene already carries — the Ignat03 mistake, hidden by the cutscene
	// veto until the cutscene stopped playing.
	for (int32 Index = 0; Index < UGNPhoneCallMap::NumPhoneBeats(); ++Index)
	{
		FGNPhoneBeatRow Row;
		if (UGNPhoneCallMap::GetPhoneBeat(Index, Row))
		{
			TestNotEqual(FString::Printf(TEXT("beat %s does not re-own CS_03's grandma_03"),
				*BeatName(Row.Beat)),
				LineName(Row.Line), LineName(EGNVoiceLineId::Grandma03));
		}
	}

	return true;
}

// =========================================================================
// 7. The gate: the clock, the cutscene veto, and the zone term.
// =========================================================================

/**
 * Sabotage: in GNPhoneCallMap::ShouldFirePhoneBeat delete `bPlayerInZone &&`.
 * Red: the out-of-zone case (the gate would fire from the wrong room).
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePhoneGateTest,
	"NightWithGrandpa.Narrative.PhoneMap.GateIsTimeCutsceneAndZone",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePhoneGateTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	// The gate is delegated to UGNAudioPlayMap::ShouldFireLevelCue (whose own
	// four-case test lives in GNVoiceTriggerTests.cpp) plus the zone term.
	const float AtSeconds = 16.0f;

	TestFalse(TEXT("a second before the row's time is refused"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds - 0.1f, AtSeconds, false, true));
	TestTrue(TEXT("at the row's second, with no cutscene and in zone, it fires"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds, AtSeconds, false, true));
	TestFalse(TEXT("a playing cutscene vetoes the beat"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds, AtSeconds, true, true));
	TestFalse(TEXT("a player outside the row's zone is refused"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds, AtSeconds, false, false));
	TestFalse(TEXT("both refusals at once still refuse"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds + 30.0f, AtSeconds, true, false));
	TestTrue(TEXT("a late frame still fires once the way is clear"),
		UGNPhoneCallMap::ShouldFirePhoneBeat(AtSeconds + 0.1f, AtSeconds, false, true));

	return true;
}

// =========================================================================
// 8. The intro cluster cannot cut a line mid-word, in either language.
// =========================================================================

/**
 * Sabotage: move IntroNotByWindow to 13.0f in GNPhoneCallMap.cpp. Red: it is
 * inside grandma_01's measured duration (3.351 s RU), so the line would be cut.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePhoneIntroNoOverlapTest,
	"NightWithGrandpa.Narrative.PhoneMap.IntroLinesDoNotOverlap",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePhoneIntroNoOverlapTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	TArray<FPhoneManifestRow> Rows;
	FString Error;
	if (!TestTrue(TEXT("subtitles.json parses"), ReadPhoneManifest(Rows, Error)))
	{
		AddError(Error);
		return false;
	}

	const FPhoneManifestRow* const Line1 = FindManifestRow(Rows, TEXT("grandma_01"));
	const FPhoneManifestRow* const Line2 = FindManifestRow(Rows, TEXT("grandma_02"));
	const FPhoneManifestRow* const Line4 = FindManifestRow(Rows, TEXT("grandma_04"));
	if (!TestNotNull(TEXT("grandma_01 is in the manifest"), Line1) ||
		!TestNotNull(TEXT("grandma_02 is in the manifest"), Line2) ||
		!TestNotNull(TEXT("grandma_04 is in the manifest"), Line4))
	{
		return false;
	}

	FGNPhoneBeatRow Shift, NotByWindow, Goodnight;
	if (!TestTrue(TEXT("IntroShift has a row"), UGNPhoneCallMap::FindPhoneBeat(EGNPhoneBeat::IntroShift, Shift)) ||
		!TestTrue(TEXT("IntroNotByWindow has a row"), UGNPhoneCallMap::FindPhoneBeat(EGNPhoneBeat::IntroNotByWindow, NotByWindow)) ||
		!TestTrue(TEXT("IntroGoodnight has a row"), UGNPhoneCallMap::FindPhoneBeat(EGNPhoneBeat::IntroGoodnight, Goodnight)))
	{
		return false;
	}

	// The gap must outlast the PREVIOUS line in BOTH languages — the RU and EN
	// takes have different lengths, and a single-language check would pass
	// while the other language is cut.
	const double MaxDur1 = FMath::Max(Line1->DurRu, Line1->DurEn);
	const double MaxDur2 = FMath::Max(Line2->DurRu, Line2->DurEn);

	TestTrue(FString::Printf(
		TEXT("grandma_02 starts after grandma_01 ends in both languages (gap %.2f s, longest take %.2f s)"),
		NotByWindow.AtSeconds - Shift.AtSeconds, MaxDur1),
		NotByWindow.AtSeconds - Shift.AtSeconds >= MaxDur1);
	TestTrue(FString::Printf(
		TEXT("grandma_04 starts after grandma_02 ends in both languages (gap %.2f s, longest take %.2f s)"),
		Goodnight.AtSeconds - NotByWindow.AtSeconds, MaxDur2),
		Goodnight.AtSeconds - NotByWindow.AtSeconds >= MaxDur2);

	// And "after" must mean the NEXT second, not a minute later: a fix that
	// silences the cluster by pushing it apart is a different defect, and this
	// is the assertion that would see it.
	TestTrue(TEXT("the first gap is the next whole second after the line ends"),
		NotByWindow.AtSeconds - Shift.AtSeconds <= MaxDur1 + 1.0);
	TestTrue(TEXT("the second gap is the next whole second after the line ends"),
		Goodnight.AtSeconds - NotByWindow.AtSeconds <= MaxDur2 + 1.0);

	return true;
}

// =========================================================================
// 9. The voice lane refuses to cut an active line for a phone beat.
// =========================================================================

/**
 * Sabotage: delete the `GetActiveLineId() != EGNVoiceLineId::None` guard in
 * UGNVoiceSubsystem::PlayPhoneCallBeat. Red: the second beat is accepted and
 * the active line changes to grandma_02 — grandma_01 cut mid-word.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePhoneCallRefusesToCutTest,
	"NightWithGrandpa.Narrative.PhoneCall.RefusesToCutAnActiveLine",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePhoneCallRefusesToCutTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	FScopedNarrativeWorld TestWorld(TEXT("GNNarrativePhoneWorld"));
	if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)
	{
		return SkipWithReason(*this, TEXT("no world, so the voice lane cannot be exercised"));
	}

	UGNVoiceSubsystem* const Voice = TestWorld.World->GetSubsystem<UGNVoiceSubsystem>();
	if (!TestNotNull(TEXT("the voice subsystem exists"), Voice))
	{
		return false;
	}
	if (!TestTrue(TEXT("the manifest loads"), Voice->LoadVoiceManifest()))
	{
		return false;
	}

	TestEqual(TEXT("nothing is speaking yet"),
		LineName(Voice->GetActiveLineId()), LineName(EGNVoiceLineId::None));

	// The first beat takes the lane. With no pawn the line is timed and
	// subtitled and silent — the cutscene path PlayVoiceLine documents — which
	// is exactly what the headless suite can prove and no more.
	TestTrue(TEXT("the first phone beat is accepted"),
		Voice->PlayPhoneCallBeat(EGNPhoneBeat::IntroShift));
	TestEqual(TEXT("grandma_01 is speaking"),
		LineName(Voice->GetActiveLineId()), LineName(EGNVoiceLineId::Grandma01));

	// The second beat must NOT replace it. This is the whole reason
	// PlayPhoneCallBeat exists instead of a bare PlayVoiceLine call.
	TestFalse(TEXT("a phone beat refuses to cut an active line"),
		Voice->PlayPhoneCallBeat(EGNPhoneBeat::IntroNotByWindow));
	TestEqual(TEXT("grandma_01 is still the active line"),
		LineName(Voice->GetActiveLineId()), LineName(EGNVoiceLineId::Grandma01));

	// Defensive ids: no row exists for None or Count, and neither may play.
	TestFalse(TEXT("the None beat is refused"), Voice->PlayPhoneCallBeat(EGNPhoneBeat::None));
	TestFalse(TEXT("the Count sentinel is refused"), Voice->PlayPhoneCallBeat(EGNPhoneBeat::Count));

	return true;
}

// =========================================================================
// 10. The interact key is free, bound once, and named once in the legend.
// =========================================================================

/**
 * Sabotage: change AGNCharacter::GetInteractKey to return EKeys::T. Red: the
 * legend row still says "R" while the context binds T, so the legend-vs-context
 * assertion fails — a prompt naming a key nobody listens for.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativeInteractionKeyTest,
	"NightWithGrandpa.Narrative.Interaction.KeyIsFreeAndInTheLegend",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativeInteractionKeyTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	const AGNCharacter* const CDO = GetDefault<AGNCharacter>();
	if (!TestNotNull(TEXT("the AGNCharacter class default object"), CDO))
	{
		return false;
	}
	const UInputMappingContext* const IMC = CDO->DefaultMappingContext;
	if (!TestNotNull(TEXT("the constructor built the mapping context"), IMC))
	{
		return false;
	}
	const UInputAction* const InteractAction = CDO->InteractAction;
	if (!TestNotNull(TEXT("the constructor created GNIA_Interact"), InteractAction))
	{
		return false;
	}

	const FKey InteractKey = AGNCharacter::GetInteractKey();
	TestEqual(TEXT("the interact action carries its own name"),
		InteractAction->GetName(), FString(TEXT("GNIA_Interact")));

	// THE KEY IS FREE: exactly one mapping in the whole context uses it, and it
	// is the interact action. A second owner would make R do two things.
	int32 MappingsForKey = 0;
	bool bMappedToInteract = false;
	for (const FEnhancedActionKeyMapping& Mapping : IMC->GetMappings())
	{
		if (Mapping.Key == InteractKey)
		{
			++MappingsForKey;
			bMappedToInteract = (Mapping.Action == InteractAction);
		}
	}
	TestEqual(FString::Printf(TEXT("exactly one mapping uses %s"), *InteractKey.ToString()),
		MappingsForKey, 1);
	TestTrue(FString::Printf(TEXT("%s is mapped to GNIA_Interact and nothing else"),
		*InteractKey.ToString()), bMappedToInteract);

	// THE LEGEND NAMES IT ONCE, with this exact key — and no other legend row
	// claims it either (the reverse direction: the settings screen must not
	// tell a player that R does two things).
	int32 LegendRowsForVerb = 0;
	int32 LegendRowsClaimingKey = 0;
	for (const FGNControlLegendRow& Row : AGNCharacter::ControlLegend())
	{
		if (Row.ActionName == FName(TEXT("GNIA_Interact")))
		{
			++LegendRowsForVerb;
			TestEqual(TEXT("the read row's key cap is the interact key"),
				FString(Row.Keys), InteractKey.GetDisplayName().ToString());
			TestTrue(TEXT("the read row claims exactly the interact key"),
				Row.MappedKeys.Num() == 1 && Row.MappedKeys[0] == InteractKey);
		}
		for (const FKey& Key : Row.MappedKeys)
		{
			if (Key == InteractKey)
			{
				++LegendRowsClaimingKey;
			}
		}
	}
	TestEqual(TEXT("exactly one legend row describes the interact verb"), LegendRowsForVerb, 1);
	TestEqual(TEXT("exactly one legend row claims the interact key"), LegendRowsClaimingKey, 1);

	return true;
}

// =========================================================================
// 11. The driver: each beat fires once, on its level, after its second.
// =========================================================================

/**
 * Sabotage: in GNPhoneCallSubsystem::EvaluateBeats remove `Fired.Add(Row.Beat)`
 * after a successful dispatch. Red: "a second pass at the same second fires
 * nothing" — the beat would replay every frame.
 * Second sabotage: remove the `break` on a busy voice lane. Red: the deferral
 * assertions — the second row would latch a failure instead of waiting.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNarrativePhoneCallDriverTest,
	"NightWithGrandpa.Narrative.PhoneCallSubsystem.EvaluateBeatsFiresEachRowOnce",
	GNNarrativeTestPrivate::GNNarrativeTestFlags)

bool FGNNarrativePhoneCallDriverTest::RunTest(const FString& Parameters)
{
	using namespace GNNarrativeTestPrivate;

	const FName Park(TEXT("L_ParkNight"));
	const FName Home(TEXT("L_HomeDawn"));
	const FVector Origin = FVector::ZeroVector;

	// ---- World A: the park cluster, its latch, and the deferral ----
	{
		FScopedNarrativeWorld TestWorld(TEXT("GNNarrativeDriverA"));
		if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)
		{
			return SkipWithReason(*this, TEXT("no world, so the driver's dispatch cannot be exercised"));
		}

		UGNPhoneCallSubsystem* const Phone = TestWorld.World->GetSubsystem<UGNPhoneCallSubsystem>();
		if (!TestNotNull(TEXT("the phone-call subsystem exists in a game world"), Phone))
		{
			return false;
		}
		Phone->ResetForNewNight();
		TestEqual(TEXT("a fresh night has fired nothing"), Phone->GetFiredCount(), 0);

		TestEqual(TEXT("nothing fires before the row's second"),
			Phone->EvaluateBeats(11.9f, Park, false, Origin, false), 0);
		TestFalse(TEXT("and the row is not latched"), Phone->HasFired(EGNPhoneBeat::IntroShift));

		TestEqual(TEXT("nothing fires on the wrong level"),
			Phone->EvaluateBeats(12.0f, FName(TEXT("L_FactoryNight")), false, Origin, false), 0);
		TestFalse(TEXT("the park row is not latched by another level's pass"),
			Phone->HasFired(EGNPhoneBeat::IntroShift));

		TestEqual(TEXT("a playing cutscene vetoes the beat"),
			Phone->EvaluateBeats(12.0f, Park, true, Origin, false), 0);
		TestFalse(TEXT("the veto does not latch either"), Phone->HasFired(EGNPhoneBeat::IntroShift));

		TestEqual(TEXT("the first park beat fires once the way is clear"),
			Phone->EvaluateBeats(12.0f, Park, false, Origin, false), 1);
		TestTrue(TEXT("IntroShift is latched"), Phone->HasFired(EGNPhoneBeat::IntroShift));

		TestEqual(TEXT("a second pass at the same second fires nothing"),
			Phone->EvaluateBeats(12.0f, Park, false, Origin, false), 0);
		TestEqual(TEXT("one beat fired in total"), Phone->GetFiredCount(), 1);

		// grandma_01 is now speaking, so the next due row WAITS — it must not be
		// latched, or the middle of the cluster would be skipped for the night.
		TestEqual(TEXT("a due row waits while a line is speaking"),
			Phone->EvaluateBeats(16.0f, Park, false, Origin, false), 0);
		TestFalse(TEXT("the waiting row is not latched"),
			Phone->HasFired(EGNPhoneBeat::IntroNotByWindow));

		Phone->ResetForNewNight();
		TestEqual(TEXT("reset clears the latches"), Phone->GetFiredCount(), 0);
	}

	// ---- World B: the FinaleCallback zone, with the lane free ----
	{
		FScopedNarrativeWorld TestWorld(TEXT("GNNarrativeDriverB"));
		if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)
		{
			return SkipWithReason(*this, TEXT("no world, so the zone gate cannot be exercised"));
		}

		UGNPhoneCallSubsystem* const Phone = TestWorld.World->GetSubsystem<UGNPhoneCallSubsystem>();
		if (!TestNotNull(TEXT("the phone-call subsystem exists in the second world"), Phone))
		{
			return false;
		}
		Phone->ResetForNewNight();

		// The H6 alcove: centre (1360,-80), radius 300 (GNPhoneCallMap.cpp).
		const FVector InZone(1360.0f, -80.0f, 0.0f);
		const FVector OutOfZone(400.0f, 200.0f, 0.0f);

		TestEqual(TEXT("nothing fires before the finale second"),
			Phone->EvaluateBeats(449.0f, Home, false, InZone, true), 0);
		TestEqual(TEXT("a player outside the alcove does not trigger the callback"),
			Phone->EvaluateBeats(450.0f, Home, false, OutOfZone, true), 0);
		TestFalse(TEXT("the out-of-zone pass does not latch"),
			Phone->HasFired(EGNPhoneBeat::FinaleCallback));

		// No pawn means the zone cannot be PROVEN, so a zoned row still refuses.
		TestEqual(TEXT("an unprovable zone refuses the callback"),
			Phone->EvaluateBeats(450.0f, Home, false, InZone, false), 0);

		TestEqual(TEXT("a player in the alcove triggers the callback"),
			Phone->EvaluateBeats(450.0f, Home, false, InZone, true), 1);
		TestTrue(TEXT("FinaleCallback is latched"), Phone->HasFired(EGNPhoneBeat::FinaleCallback));
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
