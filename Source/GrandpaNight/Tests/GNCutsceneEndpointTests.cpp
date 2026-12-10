// Night with Grandpa - the cutscene endpoint, and the three Sequencer cutscenes
// that nothing played.
//
// THE DEFECT THIS FILE EXISTS FOR
// ===============================
// A full 360 s PIE night on L_ParkNight produced ZERO cutscene lines while all 100
// automation tests passed. Three absences, each measured 2026-10-01:
//
//   1. No sequence was ever played. Nothing spawned an ALevelSequenceActor and
//      UMovieSceneSequencePlayer::Play() was never called.
//   2. AGNShotDirectorActor::PlayCutscene (GNShotDirector.cpp:139) has zero
//      callers: 7 occurrences across 62 source files, none of them a call.
//   3. OnCutsceneEvent and GNCutsceneReceiver are 0 occurrences in all three
//      .uasset, so MovieSceneEventTriggerSection.cpp:43-46 returns SILENTLY.
//
// Before these tests: 0 of the 14 files in Tests/ mention LevelSequence,
// ShotDirector or CutsceneReceiver. The whole stack was untested.
//
// EVERY TEST NAMES WHAT IT WOULD CATCH, because a green automation run is a
// statement about the tests that were FOUND, never about the tests that exist
// (the RunTests prefix-filter trap, AGENTS.md section 3 item 5).

#include "Misc/AutomationTest.h"

#include "Animation/AnimSequence.h"
#include "GNCutsceneEndpoint.h"
#include "GNCutsceneReceiver.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "MovieScene.h"
#include "Tracks/MovieSceneCameraCutTrack.h"
#include "Tracks/MovieSceneEventTrack.h"

#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "MovieSceneSequencePlayer.h"
#include "GNAudioDirector.h"   // LogGNLog
#include "GNVoiceSubsystem.h"

// The staged-hold seam's two other parties: the game mode that owns the
// cutscene -> mark table, the threat it holds, and the friended accessor that
// latches a live player for the transition check.
#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"
#include "GNThreat.h"
#include "Tests/GNTestAccessors.h"

// For FGNCutsceneVoiceLinesResolve's worldless subsystem, below.
//   Misc/Paths.h               FPaths::GetCleanFilename
//   UObject/Package.h          GetTransientPackage
//   UObject/StrongObjectPtr.h  TStrongObjectPtr
//   UObject/UObjectGlobals.h   NewObject
// All four are Core / CoreUObject, already PUBLIC dependencies
// (GrandpaNight.Build.cs:14-15), so no Build.cs change. They are spelled out
// rather than relied on transitively because the idiom they serve - a bare
// NewObject of a UWorldSubsystem - is the whole reason this file no longer
// needs an editor world, and a reader who cannot see why it works will
// re-add the world hunt.
#include "Misc/Paths.h"
#include "UObject/Class.h"         // UEnum::GetValueAsString, for the per-row language label
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"

// Log capture for the PlayAnim refusal tests (section 13): a scoped
// FOutputDevice on FOutputDeviceRedirector, copied from
// GNAudioMetaSoundTests.cpp:276-395 (which itself came from
// GNAudioDirectorTests.cpp:1170-1318) because that helper lives in another
// file's private namespace and this lane may not promote it - the same reason
// that copy records. The redirector is an ASYNCHRONOUS sink, so the reads are
// bounded waits, not one-shot reads.
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/ScopeLock.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNCutsceneEndpointTestsPrivate
{
	// The three shipped cutscenes, by the exact asset name on disk.
	static const TCHAR* Cutscenes[] = {
		TEXT("CS_01_Gate"), TEXT("CS_02_Factory"), TEXT("CS_03_Dawn")
	};

	static ULevelSequence* LoadCutscene(const FString& AssetName)
	{
		// LoadObject needs no world, which is the whole reason these tests can
		// run under -nullrhi with no PIE session.
		return LoadObject<ULevelSequence>(
			nullptr,
			*FString::Printf(TEXT("/Game/GrandpaNight/Cutscenes/%s"), *AssetName));
	}

	/** A game world to play in, or nullptr - which is reported, not hidden. */
	static UWorld* FindGameWorld()
	{
		if (GEngine == nullptr)
		{
			return nullptr;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* const World = Context.World();
			if (World != nullptr && World->IsGameWorld())
			{
				return World;
			}
		}
		return nullptr;
	}

	/** "grandpa_01_ru.wav" -> "grandpa_01".
	 *
	 *  EQUALITY, NOT `Contains`. A substring test asks "does the file name
	 *  contain the key", and "ignat_1" is contained in "ignat_10", so a
	 *  prefix would masquerade as a hit. That is the same species as the
	 *  UENUM _MAX sentinel documented at GNCutsceneReceiver.cpp:151-183: an
	 *  instrument that matches too much reports a green for a line that does
	 *  not exist. */
	static FString KeyOf(const FString& WavName)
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

	/**
	 * Every EGNVoiceLineId whose manifest row resolves to `Key` in `Lang`.
	 *
	 * WHY THIS IS THE ORACLE, because the obvious one is unreachable. The receiver
	 * validates a cutscene's LineId in two steps (GNCutsceneReceiver.cpp:519, then
	 * :532):
	 *
	 *   1. `VoiceKeyToId().Find(Key.ToLower())`  -> refuses reason=not-a-voice-line-id
	 *   2. `ResolveVoiceFile(*Found, Lang).IsEmpty()`
	 *                                      -> refuses reason=not-in-Audio/Voice/subtitles.json
	 *
	 * Step 1's map is defined at GNCutsceneReceiver.cpp:135 inside the .cpp's own
	 * `GNCutscenePrivate` namespace and is NOT declared in GNCutsceneReceiver.h
	 * (checked: the only two occurrences of `VoiceKeyToId` in the whole module are
	 * its definition and that one call). So a test cannot call it and cannot widen
	 * an API to reach it - and widening a shipping header for a test is the thing
	 * Tests/GNTestAccessors.h argues against at length.
	 *
	 * Step 2 IS public (GNVoiceSubsystem.h:168) and is documented there as "the
	 * single source of truth for which file does this line play". So this walks the
	 * same 22 ids step 1 would have keyed, and asks step 2 per key. What comes back
	 * is step 1's ANSWER, re-derived from the shipped manifest rather than asserted
	 * against a copy of the receiver's naming rule - which matters, because a test
	 * that re-implemented `VoiceEnumNameToKey` would pass when both were wrong the
	 * same way.
	 *
	 * A LIST, NOT A BOOL. `> 0` cannot tell "this key resolves" from "this key and
	 * two others all resolve to the same file", and that second case is a real
	 * corruption. The count is the assertion.
	 */
	static void VoiceIdsForKey(const UGNVoiceSubsystem& Voice, const FString& Key,
		EGNAudioLanguage Lang, TArray<EGNVoiceLineId>& OutIds)
	{
		OutIds.Reset();
		for (int32 Index = 0; Index < GNNumVoiceLineIds(); ++Index)
		{
			// Index + 1 skips EGNVoiceLineId::None, and walks only to
			// GNNumVoiceLineIds(), so UHT's appended _MAX sentinel - which sits
			// past the last real value - is never reached. Same cast the
			// subsystem's own ordinal-keyed code uses, and the one
			// GNSubtitleTests.cpp:640 already relies on.
			const EGNVoiceLineId Candidate = static_cast<EGNVoiceLineId>(Index + 1);
			const FString Resolved = Voice.ResolveVoiceFile(Candidate, Lang);
			if (!Resolved.IsEmpty() && KeyOf(FPaths::GetCleanFilename(Resolved)) == Key)
			{
				OutIds.Add(Candidate);
			}
		}
	}
}

// ===========================================================================
// 1. THE ASSETS EXIST AND ARE REAL SEQUENCES
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneAssetsAreRealSequences,
	"NightWithGrandpa.Cutscene.AssetsAreRealSequences",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneAssetsAreRealSequences::RunTest(const FString& Parameters)
{
	// CATCHES: the assets being renamed, moved, or failing to load, which would
	// make LoadObject return null and PlayCutsceneByName refuse with
	// reason=no-such-asset. Without this the refusal looks like a missing
	// sequence forever.
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);

		if (!TestNotNull(FString::Printf(TEXT("%s loads as a ULevelSequence"), AssetName), Sequence))
		{
			continue;
		}

		TestNotNull(FString::Printf(TEXT("%s has a movie scene"), AssetName),
			Sequence->GetMovieScene());
	}
	return true;
}

// ===========================================================================
// 2. EACH CUTSCENE HAS A BOUND CAMERA CUT  <-- "its camera cut plays"
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneCameraCutsAreBound,
	"NightWithGrandpa.Cutscene.CameraCutsAreBound",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneCameraCutsAreBound::RunTest(const FString& Parameters)
{
	// CATCHES: a cut whose CameraBindingID is invalid. A camera cut section with
	// no binding is the "a camera cut is not a cutscene" failure in its subtler
	// form: the track exists, the section exists, the sequence plays, and the
	// player never gets a view target. Nothing logs.
	//
	// FALSIFIABLE IN BOTH DIRECTIONS: this asserts CountCameraCutSections() > 0
	// AND CountBoundCameraCuts() == that count. An asset with cuts but no
	// bindings FAILS; an asset with no cuts at all also fails.
	//
	// ⛔ THE SECOND HALF OF THAT WAS FALSE UNTIL 2026-10-04, and it is worth reading why,
	// because the comment above is the design and the body did not implement it. See the
	// block above the assertions at the bottom of this function.
	//
	// Counters hoisted out of the per-asset loop so the run can be judged in aggregate: a
	// per-asset assertion is satisfiable by a loop that never ran, a total is not.
	int32 TotalSections = 0;
	int32 TotalBound = 0;
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (!TestNotNull(FString::Printf(
				TEXT("%s loads, so its camera cuts can be counted at all"), AssetName), Sequence))
		{
			// ⛔ NOT `continue` SILENTLY, which is what this was. A cut-coverage test whose
			// subject failed to load reported nothing and passed, which is the same disease as
			// a green run that tested nothing (AGENTS.md 3 item 5 / item 5b). TestNotNull has
			// already recorded the failure; skipping here keeps the null from crashing the
			// counter below, and the failure is now in the count instead of absent from it.
			AddInfo(FString::Printf(TEXT("%s: skipped, no sequence to inspect"), AssetName));
			continue;
		}

		const int32 Sections = AGNCutsceneEndpoint::CountCameraCutSections(Sequence);
		const int32 Bound = AGNCutsceneEndpoint::CountBoundCameraCuts(Sequence);

	// ⛔ MEASURED 2026-10-01, AND IT SETTLES A CONTRADICTION THE GDD RECORDED
	// WITHOUT RESOLVING. All three assets have EXACTLY ONE TRACK and it is the
	// event track:
	//
	//   CS_01_Gate:    tracks=1 cut_tracks=0 total_sections=1 | MovieSceneEventTrack(1)
	//   CS_02_Factory: tracks=1 cut_tracks=0 total_sections=1 | MovieSceneEventTrack(1)
	//   CS_03_Dawn:    tracks=1 cut_tracks=0 total_sections=1 | MovieSceneEventTrack(1)
	//
	// GDD.md:215-216 recorded "одна проверка даёт bindings=1 с привязанным camera
	// cut, другая — binding_count 0" and left both readings standing. Both are
	// now explained and only one is true. A byte scan of the .uasset finds the
	// STRINGS "MovieSceneCameraCutTrack" and "CameraCutSection" - which is what
	// produced `bindings=1` - because the package's NAME TABLE retains every name
	// ever referenced, including ones whose object was never written. The
	// LOADED track list has no camera cut track at all, which is `binding_count 0`.
	//
	// ⛔ AND "it is a master track, that is why GetTracks() misses it" IS NOT
	// AVAILABLE AS AN EXPLANATION ON THIS ENGINE. UMovieScene::GetMasterTracks
	// does not exist in 5.8; the field is MasterTracks_DEPRECATED
	// (MovieScene.h:1424), master tracks having been folded into GetTracks().
	// Recorded here so nobody reaches for it and burns a round trip on it.
	//
	// SO: the event track is real and the cutscenes will now PLAY - which is the
	// point of the endpoint, and the TTS the GDD asks for rides on it. The CAMERA
	// work is missing content, not a broken binding, and it cannot be authored
	// from C++. Two ways to close it, both a real decision:
	//   (a) open the Sequencer and add a Camera Cut track to each of the three,
	//       bound to a spawnable CineCameraActor - the assets already carry the
	//       event keys, so only the track is missing;
	//   (b) drive the framing from AGNShotDirectorActor's shot list instead
	//       (FGNShot has CameraLocation / CameraRotation / FOV and the whole
	//       camera path is implemented in C++), which needs no Sequencer work at
	//       all but means the cutscenes are shot in data rather than in Sequencer.
	// GDD.md:225-227 specifies the framing in prose for all three, so this is
	// authoring against a real spec, not a preference.
	// Hoisted out of the diagnostic block below, because the assertion that uses
	// it is the real one and must not depend on a scope a comment is holding open.
	int32 EventTrackCount = 0;
	// ⛔ CutTrackCount IS NOW ASSERTED BELOW (`cut_tracks>=1`), so it is hoisted to the same
	// function scope as EventTrackCount for the same reason: an assertion must not depend on a
	// variable that exists only inside the diagnostic block above.
	//
	// ⛔ AND THIS DIAGNOSTIC ITSELF HAD THE BLIND SPOT THE COUNTERS HAD. It counted camera cut
	// tracks by walking `Scene->GetTracks()`, which by ENGINE DESIGN never contains one:
	// UMovieScene stores it in a dedicated `CameraCutTrack` field (MovieScene.h:758,
	// MovieScene.cpp:1357-1376) and the scripting extension has to splice it in by hand
	// (MovieSceneSequenceExtensions.cpp:62-65, and :87-92 where Epic's own comment reads
	// "Have to check camera cut tracks separately since they're not in the root tracks array
	// (why?)"). So this line printed `cut_tracks=0` on a FULLY AUTHORED cutscene while the
	// assertions below were about to go green -- a diagnostic that contradicted its own test.
	//
	// It now asks the scene directly, through the only accessor that sees the dedicated field,
	// and prints the root-list count ALONGSIDE it so the two can never be confused again. The
	// comparison is the receipt: on all three assets `root-list only=0` while `cut_tracks=1`.
	int32 CutTrackCount = 0;
	int32 CutTrackCountFromRootList = 0;
	{
		ULevelSequence* const Seq = Cast<ULevelSequence>(Sequence);
		UMovieScene* const Scene = (Seq != nullptr) ? Seq->GetMovieScene() : nullptr;
		int32 TrackCount = 0;
		FString Types;
		if (Scene != nullptr)
		{
			TrackCount = Scene->GetTracks().Num();
			for (UMovieSceneTrack* const T : Scene->GetTracks())
			{
				const int32 N = (T != nullptr) ? T->GetAllSections().Num() : -1;
				Types += FString::Printf(TEXT("%s(%d) "),
					T ? *T->GetClass()->GetName() : TEXT("<null>"), N);
				if (T != nullptr && T->IsA<UMovieSceneCameraCutTrack>())
				{
					++CutTrackCountFromRootList;
				}
				if (T != nullptr && T->IsA<UMovieSceneEventTrack>())
				{
					++EventTrackCount;
				}
			}
			// The dedicated field, which is where a camera cut track actually lives when it was
			// authored through seq.add_track(...) or the Sequencer UI.
			if (Scene->GetCameraCutTrack() != nullptr)
			{
				++CutTrackCount;
			}
			CutTrackCount += CutTrackCountFromRootList;
		}
		AddInfo(FString::Printf(
			TEXT("%s: scene=%s tracks=%d cut_tracks=%d (root-list only=%d) event_tracks=%d "
				 "counted_cuts=%d | %s"),
			AssetName, (Scene != nullptr) ? TEXT("ok") : TEXT("NULL"),
			TrackCount, CutTrackCount, CutTrackCountFromRootList, EventTrackCount, Sections,
			Types.IsEmpty() ? TEXT("<no tracks>") : *Types));
	}

// What this asserts is the part that is TRUE and that the endpoint depends on: the
	// sequence is a real LevelSequence with a real event track, so it plays and its keys reach
	// the receiver. That is retained.
	//
	// ⛔ AND NOW THE CAMERA CUTS ARE ACTUALLY ASSERTED, which is what the comment at the top of
	// this function has always claimed. It said:
	//
	//     "FALSIFIABLE IN BOTH DIRECTIONS: this asserts CountCameraCutSections() > 0 AND
	//      CountBoundCameraCuts() == that count. An asset with cuts but no bindings FAILS;
	//      an asset with no cuts at all also fails."
	//
	// and the second half of that was FALSE. The only cut assertion in the body was
	// `TestEqual(Bound, Sections)`, and with no camera cut track BOTH counters return 0 -
	// CountCameraCutSections() sums GetAllSections() over tracks that Cast<UMovieSceneCameraCutTrack>
	// successfully, and there are none (GNCutsceneEndpoint.cpp:261-283). So the shipped state of
	// all three assets evaluated that line as TestEqual(0, 0): PASS. A test written to catch a
	// missing feature was green over the missing feature.
	//
	// The old code did not merely omit the check, it argued for omitting it:
	//
	//     "The camera cut is reported above as the tracked deficit it is, because asserting it
	//      here would make this test a permanent red for missing CONTENT, and a suite that is
	//      red for content nobody has authored yet stops being read."
	//
	// That reasoning is retired, and the reason is that it was self-defeating rather than
	// prudent. The suite did NOT stay readable: it stayed green, the three assets shipped with
	// cut_tracks=0, and the green sheet is precisely what stopped anyone reading the deficit
	// printed directly above it. A red for missing CONTENT is the suite working. A green for it
	// is the suite lying.
	//
	// ⛔ IT IS NOT RED ANY MORE, AND THIS COMMENT USED TO SAY IT WAS (RV26-10). The
	// sentence "EXPECTED TO BE RED until author_cutscenes.py re-authors the three
	// assets" was true when written and false by the 2026-10 re-authoring: the run
	// that last counted this suite reports `cut_tracks=1 counted_cuts=1` for each of
	// CS_01_Gate, CS_02_Factory and CS_03_Dawn, and
	// `camera cuts across the three assets: sections=3 bound=3`
	// (_staging/testrun_w98b_nullrhi.log:4142-4145), with the test Success. A stale
	// "expected red" is the same disease as a green over a missing feature, in the
	// other direction: it teaches the next reader to dismiss a genuine red.
	TestTrue(FString::Printf(
			TEXT("%s is a real LevelSequence with an event track, so it can be played and "
				 "its keys can reach the receiver"), AssetName),
		(Sequence != nullptr) && EventTrackCount > 0);

	// THE ASSERTION THAT WAS MISSING. Sections > 0 means the sequence has at least one
	// camera cut section, which is only possible on a UMovieSceneCameraCutTrack.
	TestTrue(FString::Printf(
			TEXT("%s has AT LEAST ONE camera cut section - a sequence with none has no view "
				 "target, so it plays its events over no camera at all (found %d)"), AssetName,
			Sections),
		Sections > 0);

	// The same claim stated as a track count, because that is the line the re-authoring run
	// prints and the acceptance criterion is written against (`cut_tracks>=1`).
	TestTrue(FString::Printf(
			TEXT("%s carries a MovieSceneCameraCutTrack, not just sections counted some other "
				 "way (cut_tracks=%d)"), AssetName, CutTrackCount),
		CutTrackCount >= 1);

	// THE MIRROR CHECK, and it is only meaningful now that Sections is pinned above 0: with
	// Sections == 0 this line is TestEqual(0, 0) and decides nothing.
	TestEqual(FString::Printf(
			TEXT("%s has a valid binding on every camera cut (bound=%d sections=%d)"), AssetName,
			Bound, Sections),
		Bound, Sections);

	TotalSections += Sections;
	TotalBound += Bound;
	}

	// A per-asset assertion can be satisfied by a loop that never ran. This cannot: if all three
	// assets reported zero cuts, the total is zero and this fails.
	AddInfo(FString::Printf(TEXT("camera cuts across the three assets: sections=%d bound=%d"),
		TotalSections, TotalBound));
	TestTrue(FString::Printf(
			TEXT("the three cutscenes carry camera cut sections in total (sections=%d bound=%d) - "
				 "with none, every per-asset pass above would have been vacuous"), TotalSections,
			TotalBound),
		TotalSections > 0);

	return true;
}

// ===========================================================================
// 3. EACH CUTSCENE HAS EVENT KEYS  <-- "its event reaches the receiver"
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneEventKeysExist,
	"NightWithGrandpa.Cutscene.EventKeysExist",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneEventKeysExist::RunTest(const FString& Parameters)
{
	// CATCHES: the trigger section being converted to a legacy MovieSceneEventSection,
	// which GatherTriggerKeys() would then skip entirely and CountEventKeys would
	// read 0. That is a REGRESSION this lane can cause: the assets use
	// MovieSceneEventTriggerSection (measured) and the legacy class is a different
	// class with a different payload struct.
	//
	// Also catches an event track being deleted from a sequence, which is the
	// difference between "a cutscene" and "a camera move".
	//
	// ⛔ AND THE `continue` BELOW WAS A VACUOUS PATH, THE SAME SHAPE AS THE ONE
	// FIXED IN CameraCutsAreBound ABOVE. It reported nothing: if all three assets
	// failed to load, the loop body never ran, no assertion was reached, and the
	// test returned true - a Success for a test that measured nothing. The
	// per-asset `TestTrue` cannot see that case, because the asset whose load
	// failed is exactly the asset whose assertion did not run. So the load is
	// recorded AND summed: three failures now produce three AddInfos and a total
	// of zero, and the total is what goes red.
	//
	// AssetsAreRealSequences does assert the same load, so a rename is caught
	// elsewhere - but "caught elsewhere" is not why a per-asset loop may skip its
	// own subject quietly.
	int32 TotalKeys = 0;
	int32 FailedLoads = 0;
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			++FailedLoads;
			AddInfo(FString::Printf(TEXT("%s: skipped, no sequence to inspect"), AssetName));
			continue;
		}

		const int32 Keys = AGNCutsceneEndpoint::CountEventKeys(Sequence);

		TestTrue(FString::Printf(TEXT("%s has authored event keys on a trigger section"), AssetName),
			Keys > 0);
		TotalKeys += Keys;
		AddInfo(FString::Printf(TEXT("%s event_keys=%d engine_bound=%d"),
			AssetName, Keys, AGNCutsceneEndpoint::CountEngineBoundEvents(Sequence)));
	}

	TestEqual(FString::Printf(
			TEXT("all three assets loaded, so every per-asset pass above was about a real "
				 "sequence (failed loads: %d) - a loop that skipped its subject reported nothing"),
			FailedLoads),
		FailedLoads, 0);
	// TestTrue and not a TestEqual against a computed expectation: an earlier
	// draft of this line read `TotalKeys > 0 ? TotalKeys : 1`, which is 1 == 1
	// whenever the total is zero - an assertion guarded by a condition that makes
	// it always true, i.e. the same defect as the loop, one level up.
	TestTrue(FString::Printf(
			TEXT("the three sequences carry event keys in total (total_event_keys=%d) - with none, "
				 "every per-asset pass would have been vacuous"),
			TotalKeys),
		TotalKeys > 0);
	return true;
}

// ===========================================================================
// 4. THE PAYLOADS ARE THE SIX-STRING CONTRACT
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutscenePayloadUsesTheContract,
	"NightWithGrandpa.Cutscene.PayloadUsesTheContract",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutscenePayloadUsesTheContract::RunTest(const FString& Parameters)
{
	// THE DEFENSIVE-PARSE TEST.
	//
	// CATCHES: a payload key being renamed in the sequence, which is silent by
	// construction - FMovieSceneEventPayloadVariable is a TMap
	// (MovieSceneEvent.h:83-84) and a renamed key simply is not there.
	// GNCutsceneReceiver.h:67-78 documents the legacy version of this trap: an
	// endpoint pin with no matching payload key is stripped and reported as a
	// Blueprint compile NOTE, not an error.
	//
	// The assertion is deliberately WEAK on Action: at least one key per cutscene
	// must be PlayVoiceLine or SetGameplayFlag, which is the real invariant. It
	// does NOT require every key to be PlayVoiceLine, because CS_03_Dawn's
	// authored values are GN_Dawn and GN_ScareArmed - SetGameplayFlag - and an
	// earlier draft of this test wrongly demanded a voice line from all three.
	//
	// It DOES require that each key with a non-empty Action names a known action,
	// because an unknown action is refused by HandleCutsceneEvent
	// (GNCutsceneReceiver.cpp:419-428) and a refused payload is a silent beat.
	//
	// ⛔ THE OUTER `continue` ON A NULL SEQUENCE WAS A VACUOUS PATH - the same
	// defect, fixed in CameraCutsAreBound and EventKeysExist, in a third place.
	// It was silent: a load failure skipped the only two assertions this test owns
	// (`WithAction > 0` and `KnownAction == WithAction`) without recording
	// anything, so three renamed assets would have produced a Success here. The
	// counters are hoisted and the loads are counted, so the aggregate now fails.
	//
	// THE INNER `continue`s ARE FINE, and the distinction is worth stating because
	// the two look identical:
	//   * :539 an unreadable payload already called AddError, so the skip does
	//     not hide the failure - it keeps a null Payload out of the counters.
	//   * :544 an empty Action is the AUTHORED form of "this beat does not use
	//     this key" (GNCutsceneReceiver.h:105-109), not a failure, and
	//     `WithAction > 0` is what holds the line on it.
	int32 FailedLoads = 0;
	int32 AssetsWithAnAction = 0;
	int32 TotalWithAction = 0;
	int32 TotalKnownAction = 0;
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			++FailedLoads;
			AddInfo(FString::Printf(TEXT("%s: skipped, no sequence to inspect"), AssetName));
			continue;
		}

		const int32 Keys = AGNCutsceneEndpoint::CountEventKeys(Sequence);
		int32 WithAction = 0;
		int32 KnownAction = 0;
		int32 WithFlag = 0;

		for (int32 Index = 0; Index < Keys; ++Index)
		{
			FGNCutscenePayload Payload;
			FString Refusal;
			if (!AGNCutsceneEndpoint::DescribeEventPayload(Sequence, Index, Payload, Refusal))
			{
				AddError(FString::Printf(TEXT("%s[%d] payload unreadable: %s"),
					AssetName, Index, *Refusal));
				continue;
			}

			if (Payload.Action.IsEmpty())
			{
				continue;
			}
			++WithAction;

			// The receiver's four dispatch arms. PlayAnim joined the contract
			// with the w23 CS_03_Dawn bake; a PlayAnim key authored into an
			// asset while this list lacks it is the red this line exists for.
			if (Payload.Action == TEXT("PlayVoiceLine")
				|| Payload.Action == TEXT("PlaySting")
				|| Payload.Action == TEXT("PlayAnim")
				|| Payload.Action == TEXT("SetGameplayFlag"))
			{
				++KnownAction;
			}
			else
			{
				AddError(FString::Printf(
					TEXT("%s[%d] unknown Action '%s' - HandleCutsceneEvent refuses it (GNCutsceneReceiver.cpp:419-428)"),
					AssetName, Index, *Payload.Action));
			}

			// A SetGameplayFlag with no Flag at all is refused too, and refusing it
			// is correct - but it means the beat does nothing, so it is named.
			if (!Payload.Flag.IsEmpty())
			{
				++WithFlag;
			}
			else if (Payload.Action == TEXT("SetGameplayFlag"))
			{
				AddError(FString::Printf(
					TEXT("%s[%d] SetGameplayFlag with an empty Flag - the beat does nothing"), AssetName, Index));
			}
		}

		TestTrue(FString::Printf(TEXT("%s has at least one key carrying an Action"), AssetName),
			WithAction > 0);
		TestEqual(FString::Printf(TEXT("%s: every authored Action is one the receiver knows"), AssetName),
			KnownAction, WithAction);
		TotalWithAction += WithAction;
		TotalKnownAction += KnownAction;
		if (WithAction > 0)
		{
			++AssetsWithAnAction;
		}
		AddInfo(FString::Printf(TEXT("%s keys=%d with_action=%d with_flag=%d"),
			AssetName, Keys, WithAction, WithFlag));
	}

	// The aggregate, for the reason given above the loop: with every asset failing
	// to load, the three per-asset pairs never run and the test is green.
	TestEqual(FString::Printf(
			TEXT("all three assets loaded, so every per-asset assertion above was about a real "
				 "sequence (failed loads: %d)"), FailedLoads),
		FailedLoads, 0);
	TestEqual(FString::Printf(
			TEXT("all three cutscenes carry at least one key with an Action (assets with one: %d) - "
				 "a payload-contract test whose subject did not load asserts nothing"),
			AssetsWithAnAction),
		AssetsWithAnAction, 3);
	TestEqual(FString::Printf(
			TEXT("across all three, every authored Action is one the receiver knows (%d of %d) - "
				 "an unknown Action is a beat HandleCutsceneEvent refuses"),
			TotalKnownAction, TotalWithAction),
		TotalKnownAction, TotalWithAction);
	return true;
}

// ===========================================================================
// 5. ⛔ A MISSING SEQUENCE FAILS LOUDLY RATHER THAN NO-OPING
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneMissingSequenceIsLoud,
	"NightWithGrandpa.Cutscene.MissingSequenceIsLoud",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneMissingSequenceIsLoud::RunTest(const FString& Parameters)
{
	// THE TEST THE BRIEF ASKED FOR BY NAME.
	//
	// CATCHES: PlayCutsceneByName returning true for a cutscene that did not
	// start, or returning false with nothing logged. Both are the project's
	// signature defect (AGENTS.md 4.1: the settings page whose only exit rendered
	// as a label; the Sequencer empty-open returning a false "added 2").
	//
	// No world is needed: an AActor constructed with NewObject has a null
	// GetWorld(), which is the first refusal and the most common one in a test
	// or a commandlet. LastRefusalReason is the observable - a refusal that does
	// not SET it is the failure this catches.
	AGNCutsceneEndpoint* const Endpoint = NewObject<AGNCutsceneEndpoint>();
	if (!TestNotNull(TEXT("an endpoint can be constructed with no world"), Endpoint))
	{
		return false;
	}

	// Before anything: no refusal is pending, because nothing has been refused.
	// A default of "some reason" would make every refusal assertion below pass for
	// the wrong reason - the same stale-flag mistake
	// PlayDoesNotReloadTheRunningNight pins at GNMainMenuGateTests.cpp:159.
	TestTrue(TEXT("a fresh endpoint reports no pending refusal"),
		Endpoint->LastRefusalReason.IsEmpty());

	// NAME_None - the cheapest refusal, and the one a level with no cutscene hits.
	TestFalse(TEXT("NAME_None does not play"), Endpoint->PlayCutsceneByName(NAME_None));
	TestEqual(TEXT("NAME_None names its reason"), Endpoint->LastRefusalReason, FString(TEXT("no-world")));

	// A REAL name that does not exist. On a world-less actor the no-world check
	// fires first, which is itself correct - but the name is still exercised so
	// that a future reordering shows up as a changed reason string rather than a
	// silent pass.
	TestFalse(TEXT("an unknown cutscene name does not play"),
		Endpoint->PlayCutsceneByName(FName(TEXT("CS_99_DoesNotExist"))));
	TestFalse(TEXT("a refused call always leaves a reason"),
		Endpoint->LastRefusalReason.IsEmpty());

	// And the contract that matters (RV26-05): StopCutscene is not a
	// PlayCutsceneByName call, so it must NOT clear the reason - the field means
	// "why the last PLAY attempt was refused", and clearing it here would erase
	// the diagnosis a caller actually wants. The assertion below used to say the
	// opposite ("the reason must be CLEARED by a refused call"), which the product
	// never did: StopCutscene leaves LastRefusalReason untouched, and the next
	// PlayCutsceneByName clears it at entry.
	TestTrue(TEXT("StopCutscene on nothing playing returns false"),
		!Endpoint->StopCutscene());
	TestEqual(TEXT("a failed StopCutscene does NOT clear the last play refusal"),
		Endpoint->LastRefusalReason, FString(TEXT("no-world")));

	return true;
}

// ===========================================================================
// 6. THE PER-KEY DOUBLE-FIRE GUARD IS EXACT
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneDoubleFireGuardIsExact,
	"NightWithGrandpa.Cutscene.DoubleFireGuardIsExact",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneDoubleFireGuardIsExact::RunTest(const FString& Parameters)
{
	// CATCHES: the mirror being switched on per-CUTSCENE rather than per-KEY,
	// which is the mistake that makes every line speak twice the moment an
	// endpoint is bound in the editor - a bug that only appears AFTER the fix
	// lands, which is the worst time to discover it.
	//
	// The invariant is an equality, not a threshold: mirrored + engine_bound must
	// account for every key, and today engine_bound must be 0.
	int32 TotalKeys = 0;
	int32 TotalBound = 0;
	// The same silent-skip shape as the two loops above. Here it is NOT vacuous
	// on its own - `TotalKeys > 0` below fails if all three loads fail - but a
	// PARTIAL failure (one asset renamed) would quietly shrink both totals and
	// still pass, which is the same hole with a smaller mouth. Counted, so the
	// receipt is in the report instead of only in the reader's head.
	int32 FailedLoads = 0;

	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			++FailedLoads;
			AddInfo(FString::Printf(TEXT("%s: skipped, no sequence to inspect"), AssetName));
			continue;
		}
		TotalKeys += AGNCutsceneEndpoint::CountEventKeys(Sequence);
		TotalBound += AGNCutsceneEndpoint::CountEngineBoundEvents(Sequence);
	}

	// MEASURED 2026-10-01: 0 occurrences of SequenceEvent__ENTRYPOINT and
	// OnCutsceneEvent in all three assets. This counter going non-zero is the
	// signal that a Phase B lane bound endpoints in the EDITOR (RV26-06).
	//
	// ⛔ The old text called this a tripwire whose message is "the instruction to
	// set bMirrorEventPayloads=false". That instruction is wrong: the mirror guard
	// is PER KEY (`Ptrs.Function == nullptr` in MirrorEventsInWindow), so a
	// PARTIALLY bound asset is handled as driver=mixed - engine-bound keys are
	// skipped and the unbound ones still mirror. Flipping the whole flag off on
	// the first bound key would silently drop every key the editor did not bind.
	// What this total is good for is the phase report ("no asset is bound yet"),
	// not a switch setting.
	TestEqual(FString::Printf(
			TEXT("all three assets loaded, so the two totals below are totals of all three "
				 "(failed loads: %d)"), FailedLoads),
		FailedLoads, 0);
	TestEqual(TEXT("no sequence has an engine-bound endpoint yet, so the C++ mirror is the only route"),
		TotalBound, 0);
	TestTrue(TEXT("the three sequences carry event keys in total"), TotalKeys > 0);

	AddInfo(FString::Printf(
		TEXT("total_event_keys=%d total_engine_bound=%d - engine_bound == total_event_keys means "
			 "EVERY key is bound and the mirror can go off; a smaller non-zero value is a MIX, "
			 "and the per-key guard (Ptrs.Function == nullptr) is what makes mixed mode safe"),
		TotalKeys, TotalBound));
	return true;
}

// ===========================================================================
// 6b. THE MIRROR WINDOW ADMITS t == 0 - the input-lock key
// ===========================================================================
//
// THE DEFECT, MEASURED, NOT INFERRED. The player was NEVER LOCKED during any of
// the three cutscenes, in any PIE run, ever.
//
//   * The window is half-open, (From, To].
//   * `MirroredUpToSeconds` was seeded `0.0`, so the first window was `(0.0, Now]`.
//   * `0.0 > 0.0` is FALSE, so a key authored at exactly t = 0 was dropped.
//   * Tick sets `From := To` for the next window (:608), so every later `From` is
//     `> 0` and `> From` excludes 0 for good. The key was unreachable, not merely
//     late.
//   * The dropped key is `event_index=0`, which on CS_01_Gate is
//     `SetGameplayFlag GN_InputLocked`.
//   * `_staging/pie_cutscene.log:3325` logs `event_keys=7` and `:3368` logs
//     `mirrored_events=6`. `event_index=0` occurs 0 times. `GN_InputLocked`
//     occurs 0 times. All 41 PIE logs read `mirrored_events=6`.
//
// ⛔ WHY THIS IS ASSERTED ON THE PREDICATE AND NOT ON A PIE COUNT. The end-to-end
// path cannot be tested headlessly - a synthesized UWorld does not drive a
// ULevelSequencePlayer even with a GameInstance attached - so an assertion on
// `MirroredEventCount` here would be an assertion about the fixture, and this
// project's standing rule is that a suite red for a fixture is a suite nobody
// reads. `KeyFallsInMirrorWindow` is the SAME expression the mirror runs
// (GNCutsceneEndpoint.cpp, in MirrorEventsInWindow), reached through the same
// header, so this is a test of the rule rather than of a copy of the rule.
//
// ⛔ AND THE SEED IS PART OF THE CLAIM. `FirstWindowOpenBoundSeconds` is asserted
// negative AND exercised as the first window's `From`, because the predicate alone
// is correct in both the old and the new code - it is the SEED that was wrong.
// A test of the predicate alone would have been green over the defect.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneMirrorWindowAdmitsTheFrameZeroKey,
	"NightWithGrandpa.Cutscene.MirrorWindowAdmitsTheFrameZeroKey",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneMirrorWindowAdmitsTheFrameZeroKey::RunTest(const FString& Parameters)
{
	using Window = AGNCutsceneEndpoint;

	// ---- the seed ------------------------------------------------------------------------
	TestTrue(TEXT("the first window's open bound is NEGATIVE - seeded 0.0 the first window was "
				  "(0.0, Now] and a t=0 key could never fire in any window"),
		Window::FirstWindowOpenBoundSeconds < 0.0);

	// A real playback time is never negative, so the seed admits exactly the keys
	// that were unreachable before and nothing else.
	TestTrue(TEXT("the seed is below any real playback time, so no existing key changes window"),
		Window::FirstWindowOpenBoundSeconds < -1.0);

	// ---- the boundary rows --------------------------------------------------------------
	// Rows are (From, To, Key, Expected, Why). `From`/`To`/`Key` are seconds.
	struct FRow
	{
		double From;
		double To;
		double Key;
		bool bExpected;
		const TCHAR* Why;
	};

	const double First = Window::FirstWindowOpenBoundSeconds;

	const FRow Rows[] =
	{
		// --- THE REGRESSION. First window, key exactly at t=0: GN_InputLocked lives here.
		{ First,                    0.0,        0.0,   true,
		  TEXT("FIRST WINDOW, t == 0 - this is event_index=0 / GN_InputLocked") },

		{ First,                    0.0,       -0.001, true,
		  TEXT("FIRST WINDOW, a NEGATIVE key IS admitted - the open bound is now below zero. "
			   "Harmless in the product and the clamp is what makes it harmless: "
			   "MirrorEventsInWindow clamps every key into the playback range BEFORE the "
			   "predicate (GNCutsceneEndpoint.cpp:1111-1115), and a range cannot start below "
			   "zero. Asserted as true so this file cannot imply the clamp is the predicate.") },
		{ First,                    0.5,        0.25,  true,
		  TEXT("FIRST WINDOW, strictly inside") },
		{ First,                    0.5,        0.5,   true,
		  TEXT("FIRST WINDOW, t == To is closed and fires") },
		{ First,                    0.5,        0.75,  false,
		  TEXT("beyond the first window") },

		// --- a normal mid-playback window: the rules the old code got right.
		{ 0.0,                     1.0,        0.0,   false,
		  TEXT("t == From is OPEN and was already mirrored - firing here would double it") },
		{ 0.0,                     1.0,        0.5,   true,
		  TEXT("strictly inside a mid window") },
		{ 0.0,                     1.0,        1.0,   true,
		  TEXT("t == To is CLOSED and fires now") },
		{ 0.0,                     1.0,        1.0001, false,
		  TEXT("one tick beyond To") },
		{ 0.0,                     1.0,       -0.5,   false,
		  TEXT("a key before the window") },

		// --- the shared-boundary regression: Tick does From := To, so consecutive
		//     windows share an endpoint. This is why `>= From` is the WRONG fix.
		{ 1.0,                     2.0,        1.0,   false,
		  TEXT("SHARED BOUNDARY: t == From is excluded, so the key fires once not twice") },
		{ 2.0,                     3.0,        2.0,   false,
		  TEXT("SHARED BOUNDARY, second window: still excluded - this is the doubled-voice-line "
			   "case that `>= From` would have shipped") },
		{ 2.0,                     3.0,        2.0001, true,
		  TEXT("just past the shared boundary fires, once") },

		// --- degenerate windows must admit nothing rather than everything.
		{ 5.0,                     5.0,        5.0,   false,
		  TEXT("empty window admits nothing") },
		{ 5.0,                     4.0,        4.5,   false,
		  TEXT("inverted window admits nothing") },
	};

	for (const FRow& Row : Rows)
	{
		TestEqual(FString::Printf(TEXT("window (%.1f, %.1f] key %.4f -> %s"),
				Row.From, Row.To, Row.Key,
				Row.bExpected ? TEXT("FIRES") : TEXT("does not fire")),
			Window::KeyFallsInMirrorWindow(Row.From, Row.To, Row.Key), Row.bExpected);
		AddInfo(Row.Why);
	}

	// ---- THE WHOLE NIGHT, END TO END ON THE PREDICATE -------------------------------
	// Walk the real shape of a night's playback at 60 fps and collect which keys a
	// mirror with this seed would dispatch. Seven keys spread over the cutscene,
	// one of them at t = 0. Asserts the two things a receipt must satisfy:
	// mirrored == total, and the dispatched set is exactly {0 .. N-1} with no
	// repeats. A dropped frame-zero key fails BOTH (6 != 7, and 0 is missing).
	// A `>= From` regression fails the second (index N dispatched twice).
	{
		const int32 NumKeys = 7;
		const double KeyTimes[NumKeys] = { 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0 };
		const double TickSeconds = 1.0 / 60.0;

		// ⛔ THE FIRST WINDOW IS NOT A RAMP FROM THE SEED, and getting this wrong
		// is what made the first version of this test dispatch ZERO keys. `To` is
		// the sequence PLAYER's current time (GNCutsceneEndpoint.cpp:604), not
		// `From + DeltaSeconds`. So on the first tick `To` is already a real
		// playback time and the seed contributes exactly ONE enormous window
		// (-1e9, firstTick] - after which `From := To` (:608) and the walk is
		// ordinary. Ramping `From` from -1e9 by 1/60 per step leaves it at about
		// -1e9 after 240 steps, and every window misses every key.
		TArray<int32> Dispatched;
		double From = Window::FirstWindowOpenBoundSeconds;
		for (int32 Step = 0; Step < 240; ++Step)
		{
			const double To = (Step == 0) ? TickSeconds : (From + TickSeconds);
			for (int32 Key = 0; Key < NumKeys; ++Key)
			{
				if (Window::KeyFallsInMirrorWindow(From, To, KeyTimes[Key]))
				{
					Dispatched.Add(Key);
				}
			}
			From = To;
		}

TestEqual(FString::Printf(TEXT("a %d-key night dispatches every key exactly once over "
									  "240 ticks (dispatched %d) - the count is an EQUALITY, "
									  "not `> 0`: `> 0` is green over a dropped key, which is "
									  "how the input lock shipped"),
				NumKeys, Dispatched.Num()), Dispatched.Num(), NumKeys);

		// The index SET, not just the tally: a duplicated index would keep the
		// count right only if another key were missing, and this catches the
		// doubled-voice-line regression directly.
		//
		// Counted by hand rather than with Algo::Count, so the test states the
		// property instead of delegating it. TArray has no Count() member - writing
		// one is C2039, which is exactly the class of thing this project's build
		// log exists to record.
		for (int32 Key = 0; Key < NumKeys; ++Key)
		{
			int32 Times = 0;
			for (const int32 DispatchedIndex : Dispatched)
			{
				Times += (DispatchedIndex == Key) ? 1 : 0;
			}
			TestEqual(FString::Printf(TEXT("event_index=%d (t=%.2f) dispatched exactly once"),
					Key, KeyTimes[Key]), Times, 1);
		}
	}

	// ---- and the old seed, asserted to FAIL the same rows ---------------------------
	// The regression needs to be shown to bite, or it is a comment. With the old
	// seed of 0.0 the frame-zero key is unreachable and the night dispatches 6.
	{
		const int32 NumKeys = 7;
		const double KeyTimes[NumKeys] = { 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0 };
		const double TickSeconds = 1.0 / 60.0;

		int32 DispatchedWithOldSeed = 0;
		double From = 0.0;   // the seed this change removed
		for (int32 Step = 0; Step < 240; ++Step)
		{
			// Same first-window shape as above: `To` is the player's time, so the
			// old seed's first window is (0.0, firstTick] - which is exactly why the
			// key at t=0 could not fire in it or any later one.
			const double To = (Step == 0) ? TickSeconds : (From + TickSeconds);
			for (int32 Key = 0; Key < NumKeys; ++Key)
			{
				if (Window::KeyFallsInMirrorWindow(From, To, KeyTimes[Key]))
				{
					++DispatchedWithOldSeed;
				}
			}
			From = To;
		}
		TestEqual(TEXT("the OLD seed of 0.0 dispatches 6 of 7 and drops event_index=0 - so the "
					   "seed, not the comparison, was the defect and this test bites on it"),
			DispatchedWithOldSeed, NumKeys - 1);
	}

	return true;
}

// ===========================================================================
// 7. THE LEVEL -> CUTSCENE MAP IS EXPLICIT AND REFUSES BY NAME
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneLevelMapIsExplicit,
	"NightWithGrandpa.Cutscene.LevelMapIsExplicit",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneLevelMapIsExplicit::RunTest(const FString& Parameters)
{
	// CATCHES: the level map growing a fallback, so a level with no cutscene plays
	// some other level's cutscene - the gate scene in the water tower. Every
	// unmapped name must return NAME_None rather than a guess.
	TestEqual(TEXT("L_ParkNight opens CS_01_Gate"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_ParkNight")), FName(TEXT("CS_01_Gate")));
	TestEqual(TEXT("L_FactoryNight opens CS_02_Factory"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_FactoryNight")), FName(TEXT("CS_02_Factory")));
	TestEqual(TEXT("L_HomeDawn opens CS_03_Dawn"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_HomeDawn")), FName(TEXT("CS_03_Dawn")));

	// The tower has no cutscene, on purpose.
	TestTrue(TEXT("L_TowerNight has no cutscene and says so"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_TowerNight")).IsNone());
	TestTrue(TEXT("an unknown level has no cutscene and says so"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_TestSandbox")).IsNone());
	TestTrue(TEXT("an empty level name has no cutscene"),
		AGNCutsceneEndpoint::CutsceneForLevel(FString()).IsNone());

	// And the path builder, because a typo in "/Game/GrandpaNight/Cutscenes/"
	// produces reason=no-such-asset, which reads like a missing sequence.
	TestEqual(TEXT("the package path is the folder the assets are actually in"),
		AGNCutsceneEndpoint::CutscenePackagePath(FName(TEXT("CS_01_Gate"))),
		FString(TEXT("/Game/GrandpaNight/Cutscenes/CS_01_Gate")));
	TestTrue(TEXT("NAME_None has no package path"),
		AGNCutsceneEndpoint::CutscenePackagePath(NAME_None).IsEmpty());
	return true;
}

// ===========================================================================
// 8. THE VOICE LINES THE SEQUENCES NAME ACTUALLY EXIST
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneVoiceLinesResolve,
	"NightWithGrandpa.Cutscene.VoiceLinesResolve",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneVoiceLinesResolve::RunTest(const FString& Parameters)
{
	// VoiceIdsForKey and KeyOf live in GNCutsceneEndpointTestsPrivate, which is a
	// NAMED namespace at file scope, so the call below needs this - exactly the
	// form FGNCutsceneActuallyPlays uses at its own top.
	using namespace GNCutsceneEndpointTestsPrivate;

	// CATCHES: a sequence naming a voice id that subtitles.json does not carry.
	// PlayVoiceLineById refuses it with reason=not-a-voice-line-id
	// (GNCutsceneReceiver.cpp:519-529, the refusal log at :527) and the cutscene
	// plays on without the line - a beat whose dialogue was authored and then
	// silently dropped.
	//
	// ⛔ THE KEY SET IS READ FROM THE ASSETS, NOT HARDCODED (RV26-01). This block
	// used to carry eight strings "verified from the byte scan on disk", and the
	// oracle had ALREADY drifted: the baked CS_03_Dawn table names `grandma_03` at
	// index 1 (CutsceneScripts/CS_03_Dawn.json:25), and it was
	// not in the list - so a cutscene naming any key outside those eight could be
	// refused at runtime while this test stayed green. It is the same "second
	// hand-written copy" defect the project fixed for the controls legend. The
	// LineIds now come from the three sequences themselves, so a re-authored
	// cutscene is covered without editing this file.
	//
	// ⛔ THE SUBSYSTEM IS A *WORLD* SUBSYSTEM, and the phase-A draft reached for
	// the GameInstance accessor. UGNVoiceSubsystem derives from
	// UTickableWorldSubsystem (GNVoiceSubsystem.h:85), so
	// UGameInstance::GetSubsystem<UGNVoiceSubsystem>() trips
	// SubsystemCollection.h's static_assert, "TSubsystemClass must be derived
	// from TBaseType".
	//
	// ⛔ AND THE ESCAPE FROM THAT IS NOT "FIND A WORLD" - IT IS `NewObject`.
	// THIS ENTIRE BLOCK IS THE CORRECTION, and it is recorded here because the
	// previous version of this test was GREEN BY ACCIDENT rather than by design.
	//
	// What it used to do: walk GEngine->GetWorldContexts() for any world at all
	// (not even a game world), take its UGNVoiceSubsystem, and if there was none
	// `AddInfo` a skip and `return true` - which is a Success having asserted
	// nothing. The skip DID NOT FIRE: the 2026-10-04 audit read
	// _staging\testrun_v43final_rhi.log:4386-:4390 and found the manifest was
	// loaded twice and the test completed Success. So the green was produced by
	// an editor world happening to exist, which is a property of HOW THE RUN WAS
	// LAUNCHED and not of the product.
	//
	// What is true instead, and was true all along: a UWorldSubsystem is an
	// ordinary UObject, `NewObject<UGNVoiceSubsystem>(GetTransientPackage())`
	// makes a real one with a null outer, and BOTH LoadVoiceManifest and
	// ResolveVoiceFile - the only two functions this test needs - read members
	// and touch no world. UWorldSubsystem::GetWorld() is
	// `Cast<UWorld>(GetOuter())` (WorldSubsystem.cpp:13-16), so a transient outer
	// simply reports no world, and nothing here asks for one.
	//
	// This is not a new idea and not a guess: GNSubtitleTests.cpp builds exactly
	// this object in `MakeWorldlessSubsystem()` (:254-257) and calls
	// LoadVoiceManifest on it at :662 and :726, in the same suite, green in the
	// same runs. The cutscene test was the only place still paying for a world it
	// did not need.
	//
	// What that buys, and it is the whole point of the change: the per-key loop
	// below now runs in EVERY population, including a bare `-nullrhi` commandlet
	// with no editor and no world, instead of only when a launcher happened to
	// provide one. The `AddInfo`-and-return-true skip is GONE, and with it the
	// possibility of a green result that asserted nothing.
	//
	// ⛔ AND FOR THE NEXT SWEEP, because this one was missed: an
	// `AddInfo(...)` + `return true` inside a test body is the SAME SHAPE as the
	// project's `SkipWithReason` helpers (eight of them - GNChaseTests.cpp:273 is
	// the one in a file this lane owns, cited exactly because it is stable; the
	// other seven are in files other lanes are actively editing, so their line
	// numbers are named rather than cited). Those helpers are lexically inside a
	// HELPER, so a body-level grep for AddInfo, AddWarning or SkipWithReason
	// returns ZERO hits across the whole suite and reports a clean bill of health.
	// The helpers have to be resolved by hand before any sweep can be trusted.
	//
	// The TStrongObjectPtr is not decoration: the subsystem is created with no
	// UPROPERTY reference to it, so a collection during the test would be free to
	// take it away mid-assertion. Same reason as GNSubtitleTests.cpp:254.
	TStrongObjectPtr<UGNVoiceSubsystem> Voice(NewObject<UGNVoiceSubsystem>(GetTransientPackage()));
	if (!TestNotNull(TEXT("a UGNVoiceSubsystem can be constructed with no world, so this "
						 "contract needs no editor and no PIE session"), Voice.Get()))
	{
		return false;
	}

	if (!Voice->LoadVoiceManifest())
	{
		AddError(TEXT("Audio/Voice/subtitles.json did not load - every voice assertion below is void"));
		return false;
	}

	// The keys the assets actually name, read from their own payload maps.
	// A SET, because two sequences naming the same line is one key and two rows
	// would double every per-key assertion below.
	TSet<FString> DerivedKeySet;
	for (const TCHAR* const AssetName : Cutscenes)
	{
		ULevelSequence* const Sequence = LoadCutscene(AssetName);
		if (!TestNotNull(FString::Printf(
				TEXT("%s loads, so the LineIds it names can be read"), AssetName), Sequence))
		{
			continue;
		}
		const int32 AssetKeys = AGNCutsceneEndpoint::CountEventKeys(Sequence);
		TestTrue(FString::Printf(TEXT("%s carries event keys to read (found %d)"),
			AssetName, AssetKeys), AssetKeys > 0);

		for (int32 KeyIndex = 0; KeyIndex < AssetKeys; ++KeyIndex)
		{
			FGNCutscenePayload Payload;
			FString Refusal;
			if (!AGNCutsceneEndpoint::DescribeEventPayload(Sequence, KeyIndex, Payload, Refusal))
			{
				AddError(FString::Printf(TEXT("%s[%d] payload unreadable: %s"),
					AssetName, KeyIndex, *Refusal));
				continue;
			}
			if (Payload.Action == TEXT("PlayVoiceLine") && !Payload.LineId.IsEmpty())
			{
				DerivedKeySet.Add(Payload.LineId);
			}
		}
	}
	TestTrue(FString::Printf(
			TEXT("the three cutscenes name at least one PlayVoiceLine LineId in total "
				 "(found %d DISTINCT keys) - with none, every per-key row below would be vacuous"),
			DerivedKeySet.Num()),
		DerivedKeySet.Num() > 0);

	TArray<FString> AuthoredKeys = DerivedKeySet.Array();
	AuthoredKeys.Sort();

	// =======================================================================
	// ⛔⛔ THE LOOP THIS REPLACES, AND WHY IT WAS WORTHLESS. Quoted in full
	// because a reader should not have to take the claim on trust:
	//
	//     for (const FString& Key : AuthoredKeys)
	//     {
	//         bool bResolved = false;
	//         for (int32 Index = 0; Index < GNNumVoiceLineIds(); ++Index)
	//         {
	//             const EGNVoiceLineId Candidate = static_cast<EGNVoiceLineId>(Index + 1);
	//             if (!Voice->ResolveVoiceFile(Candidate, Voice->GetLanguage()).IsEmpty())
	//             {
	//                 // A resolved file does not by itself prove the KEY matches; the key
	//                 // check below is what the receiver actually does.
	//                 bResolved = true;
	//             }
	//         }
	//         TestTrue(FString::Printf(TEXT("the manifest resolves at least one line")), bResolved);
	//         break; // one pass is enough; the per-key work is NEEDS-PHASE-B item 3
	//     }
	//
	// Three defects in eleven lines, and the third is the one that mattered:
	//
	//   1. `Key` IS NEVER READ. The loop variable is decorative; delete all eight
	//      authored keys and the loop body is unchanged.
	//   2. THE INNER LOOP IS OVER ALL 22 IDS, NOT OVER THE KEY. So the assertion
	//      is "at least one of subtitles.json's 22 rows resolves to some file",
	//      which is a property of the manifest and has nothing to do with which
	//      keys the three .uasset name.
	//   3. `break` ON THE FIRST ITERATION. One key of eight is examined.
	//
	// And the comment INSIDE it promised a check that did not exist: "A resolved
	// file does not by itself prove the KEY matches; the key check below is what
	// the receiver actually does" - immediately above a `break`, with nothing
	// below. The audit classified that as TRAP (Research/test_suite_integrity_
	// 2026-10-04.md 3.3) and it is now true: this IS the key check.
	//
	// ON THE `break`: its stated reason was "one pass is enough; the per-key work
	// is NEEDS-PHASE-B item 3". That is not a reason, it is a deferral to a
	// ticket - and per the brief for this change, a deferred iteration must be
	// expressed as an EXPLICIT COUNT ASSERTION instead of as an early exit. So
	// there is no `break` here, and "one pass is enough" is now the aggregate
	// equality further down: every derived key, both languages, no early exit.
	// =======================================================================

	// The two languages the manifest carries per row. The receiver resolves in
	// whatever is ACTIVE, so the active language is the contract that decides
	// the shipped file - but a manifest whose `file_en` is broken would play
	// silently-wrong audio for every English run, and the RU-only version could
	// not see it. Both are therefore asserted, in one loop, over one variable.
	const EGNAudioLanguage Languages[] = { EGNAudioLanguage::Russian, EGNAudioLanguage::English };

	// Totals hoisted out of the loop. A per-key assertion can be satisfied by a
	// loop that never ran; a total cannot, for the same reason the counters in
	// CameraCutsAreBound are hoisted.
	TArray<EGNVoiceLineId> IdsBehindRu;
	TArray<EGNVoiceLineId> IdsBehindEn;
	int32 KeysResolvedExactlyOnce = 0;
	int32 LanguageKeyRows = 0;

	for (const FString& Key : AuthoredKeys)
	{
		for (const EGNAudioLanguage Lang : Languages)
		{
			TArray<EGNVoiceLineId> Ids;
			VoiceIdsForKey(*Voice, Key, Lang, Ids);

			// THE PER-KEY CONTRACT, and it is an EQUALITY on purpose.
			//
			//   0 ids  -> the receiver refuses with reason=not-in-Audio/Voice/subtitles.json
			//             (GNCutsceneReceiver.cpp:532-538): the key is not a line the
			//             pack ships, so the cutscene plays on without its dialogue.
			//   2+ ids -> two different ids both point at this key's file. Nothing in
			//             the receiver can express that; one of the two is playing the
			//             wrong line's audio, and no log line says so.
			//
			// `> 0` would accept the second case. That is the same reason the mirror
			// count is an equality and not a threshold (MirrorWindowAdmitsTheFrameZeroKey
			// asserts `> 0` is green over a dropped key - which is how the input lock
			// shipped). The failure message names the key and the count, so the report
			// says WHICH line broke rather than that "a line" did.
			TestEqual(FString::Printf(
					TEXT("the manifest carries exactly one line for key '%s' in %s (found %d) - "
						 "0 is reason=not-in-Audio/Voice/subtitles.json at GNCutsceneReceiver.cpp:532-538, "
						 "and 2 or more means two ids share this file and one of them is playing "
						 "the wrong line's audio"),
					*Key, *UEnum::GetValueAsString(Lang), Ids.Num()),
				Ids.Num(), static_cast<int32>(1));

			++LanguageKeyRows;
			if (Ids.Num() == 1)
			{
				++KeysResolvedExactlyOnce;
				// An explicit branch rather than a ternary on the two arrays: both
				// arms would be same-typed lvalues so it would compile, but a
				// write-only lane should not spend a build discovering whether a
				// reviewer reads the same way twice.
				if (Lang == EGNAudioLanguage::Russian)
				{
					IdsBehindRu.AddUnique(Ids[0]);
				}
				else
				{
					IdsBehindEn.AddUnique(Ids[0]);
				}
			}
		}
	}

	AddInfo(FString::Printf(
		TEXT("authored keys=%d  (key,language) rows asserted=%d  resolved exactly once=%d  "
			 "distinct ids behind them: ru=%d en=%d"),
		AuthoredKeys.Num(), LanguageKeyRows, KeysResolvedExactlyOnce,
		IdsBehindRu.Num(), IdsBehindEn.Num()));

	// =======================================================================
	// THE THREE WAYS THIS NOW FAILS. Stated here rather than left to be
	// discovered, because a test whose failure modes nobody has worked out is a
	// test nobody trusts.
	//
	// (A) ONE KEY'S MANIFEST LINE CORRUPTED. Edit subtitles.json so grandpa_01's
	//     `file_ru` reads "grandpa_07_ru". Then ResolveVoiceFile(Grandpa01) still
	//     returns a non-empty path, so a `!IsEmpty()` check passes and a
	//     "resolves something" test stays green - but KeyOf() of that path is now
	 //     "grandpa_07", so:
	//       * key 'grandpa_01' finds 0 ids  -> its row FAILS (found 0, expected 1)
	//       * key 'grandpa_07' finds 2 ids -> its row FAILS (found 2, expected 1)
	//       * KeysResolvedExactlyOnce drops by two (one key, two languages) -> the
	//         aggregate FAILS
	//     Three red rows, and the message on each names the key and the count.
	//     This is the case the `break` made invisible: the old assertion read
	//     "at least one line resolves" and grandpa_01's row was never examined.
	//
	// (B) TWO KEYS SHARE AN ID. Point grandpa_02's `file_ru` at "grandpa_01_ru".
	//     Id Grandpa02 then resolves to a path whose KeyOf() is "grandpa_01":
	//       * key 'grandpa_01' finds 2 ids  -> FAILS (found 2, expected 1)
	//       * key 'grandpa_02' finds 0 ids  -> FAILS (found 0, expected 1)
	 //     The FIRST of those is the sharp one and the reason the assertion is an
	 //     equality: `> 0` reads 2 as a pass, so the sharing is invisible to a
	 //     threshold and loud under `== 1`.
	//
	// (C) A KEY MISSING ENTIRELY. Delete the grandpa_01 row from subtitles.json.
	 //     KeyToIndex loses it (GNVoiceSubsystem.cpp:428 is its only writer), so
	//     ResolveVoiceFile(Grandpa01, ...) takes the miss branch at :472 and
	 //     returns empty - which VoiceIdsForKey treats as "not this key":
	//       * key 'grandpa_01' finds 0 ids  -> FAILS (found 0, expected 1)
	//       * KeysResolvedExactlyOnce drops by two (one key, two languages) -> the
	//         aggregate FAILS
	 //       * IdsBehindRu drops by one -> the set-equality below FAILS
	//     Three independent rows, all naming grandpa_01.
	// =======================================================================

	// THE AGGREGATE, which is where "the dispatched set equals the authored set"
	// is actually stated. Both sides, because they fail in different directions:
	// the key side catches a key nobody can resolve, the id side catches two keys
	// landing on one id while the key side still reads every key.
	TestEqual(FString::Printf(
			TEXT("all %d authored keys resolve to exactly one line in EACH of the %d languages "
				 "(%d of %d rows) - a per-key assertion can be satisfied by a loop that "
				 "never ran; a total cannot"),
			AuthoredKeys.Num(), 2, KeysResolvedExactlyOnce, LanguageKeyRows),
		KeysResolvedExactlyOnce, LanguageKeyRows);

	TestEqual(FString::Printf(
			TEXT("the %d authored keys resolve to %d DISTINCT ids in Russian - fewer means two "
				 "of them share one file"), AuthoredKeys.Num(), AuthoredKeys.Num()),
		IdsBehindRu.Num(), AuthoredKeys.Num());

	TestEqual(FString::Printf(
			TEXT("and to %d DISTINCT ids in English, the same set - the two languages are two "
				 "columns of one manifest row, so a disagreement is a corrupted row"),
			AuthoredKeys.Num()),
		IdsBehindEn.Num(), AuthoredKeys.Num());

	// ---- THE INSTRUMENT IS A MEASUREMENT, NOT A CONSTANT ------------------------
	// Negative control. Without it, every `== 1` above is satisfied by a helper
	// that always returns one row, and the whole block would be a tautology with
	// one label per key on it. Same idea as GNVerbDriverTests.cpp's EmptyScriptProducesNothing
	// and the same reason the audit called those out as good practice.
	{
		TArray<EGNVoiceLineId> Ids;
		VoiceIdsForKey(*Voice, TEXT("grandpa_99"), EGNAudioLanguage::Russian, Ids);
		TestEqual(TEXT("a key EGNVoiceLineId cannot produce reports ZERO ids, so the per-key "
					   "equality above is a measurement rather than a constant that is always 1"),
			Ids.Num(), static_cast<int32>(0));

		VoiceIdsForKey(*Voice, TEXT("ignat_10"), EGNAudioLanguage::Russian, Ids);
		TestEqual(TEXT("and a key that is a PREFIX of a real one still resolves only itself - the "
					   "key comparison is equality, not Contains, or 'ignat_1' would match 'ignat_10'"),
			Ids.Num(), static_cast<int32>(1));

		TestEqual(TEXT("and the prefix case above is a live hazard, not a hypothetical: "
					   "EGNVoiceLineId runs Ignat01..Ignat10, so 'ignat_1' is not a key and "
					   "'ignat_10' is"),
			static_cast<int32>(GNNumVoiceLineIds()), static_cast<int32>(22));
	}

	// The default language is the one that decides which file each id plays, and
	// the project's is Russian (GNVoiceSubsystem.h:223). Asserted rather than
	// inherited: a flipped default would play EN over RU timings.
	//
	// ⛔ AND THE SUBJECT OF THAT CLAIM CHANGED WITH THE FIXTURE, so it is said out
	// loud rather than left to look like the same assertion. It used to read a
	// subsystem off a real editor world, so it was really asserting "Initialize
	// read GNVoice.ini and this machine has no English saved" - a fact about the
	// DEVELOPER'S MACHINE, which would have turned this row red the day someone
	// saved English and told them nothing about the game. It now reads a fresh
	// transient object, so it asserts what its own comment claims: the COMPILED-IN
	// default at GNVoiceSubsystem.h:223 is Russian. The ini path is the subsystem's
	// own product behaviour and is out of this test's declared scope; it is not
	// covered here and is not claimed to be.
	TestEqual(TEXT("the default spoken language is Russian"),
		Voice->GetLanguage(), EGNAudioLanguage::Russian);

	return true;
}

// ===========================================================================
// 8b. THE BAKED SCRIPT TABLES AGREE WITH THE ASSETS
// ===========================================================================
//
// RV12-F10. The cooked route reads <ProjectDir>/CutsceneScripts/<Name>.json
// instead of the sequence's WITH_EDITORONLY_DATA payload map, because a cook
// eats that map (GNCutsceneEndpoint.h:109-119). The consequence is a SECOND
// COPY of every payload, generated by _staging/build/bake_cutscene_scripts.py,
// and a generator with no cross-check drifts silently: the table is what a
// packaged build ACTUALLY dispatches, so a wrong row there is a wrong voice
// line or a missing input lock in the shipped game, and nothing in the editor
// notices.
//
// This is the cross-check. For each cutscene it asserts:
//   * the table parses at all (LoadScriptTable > 0, no refusal),
//   * the row count equals the sequence's own CountEventKeys,
//   * the indices are exactly {0 .. N-1}, each once,
//   * every payload field is byte-identical to DescribeEventPayload's reading
//     of the SAME flattened index.
//
// It does NOT assert the table's `frame` against the editor's tick resolution:
// the asset is the source of truth for timing, so a re-timed sequence
// legitimately re-bakes. Payload drift is the defect class this exists for.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneScriptTableMatchesTheAssets,
	"NightWithGrandpa.Cutscene.ScriptTableMatchesTheAssets",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneScriptTableMatchesTheAssets::RunTest(const FString& Parameters)
{
	using namespace GNCutsceneEndpointTestsPrivate;

	int32 TotalRows = 0;
	for (const TCHAR* const AssetName : Cutscenes)
	{
		const FName CutsceneName(AssetName);
		const FString TablePath = AGNCutsceneEndpoint::ScriptTablePath(CutsceneName);
		if (!TestTrue(FString::Printf(TEXT("%s has a script-table path (got '%s')"),
				AssetName, *TablePath), !TablePath.IsEmpty()))
		{
			continue;
		}

		TArray<FGNCutsceneScriptEvent> TableEvents;
		FString Refusal;
		const int32 TableCount = AGNCutsceneEndpoint::LoadScriptTable(
			CutsceneName, TableEvents, Refusal);
		if (!TestTrue(FString::Printf(
				TEXT("%s: the committed table at '%s' parses (count=%d, refusal='%s')"),
				AssetName, *TablePath, TableCount, *Refusal),
			TableCount > 0 && Refusal.IsEmpty()))
		{
			continue;
		}

		ULevelSequence* const Sequence = LoadCutscene(AssetName);
		if (!TestNotNull(FString::Printf(TEXT("%s loads, so its payload map can be read"),
				AssetName), Sequence))
		{
			continue;
		}
		const int32 AssetKeys = AGNCutsceneEndpoint::CountEventKeys(Sequence);
		TestEqual(FString::Printf(
				TEXT("%s: the table carries one row per event key on the asset"), AssetName),
			TableCount, AssetKeys);

		TSet<int32> SeenIndices;
		for (const FGNCutsceneScriptEvent& Row : TableEvents)
		{
			TestTrue(FString::Printf(
					TEXT("%s: table row index %d is inside [0, %d)"),
					AssetName, Row.Index, AssetKeys),
				Row.Index >= 0 && Row.Index < AssetKeys);
			TestFalse(FString::Printf(
					TEXT("%s: table row index %d occurs once - a doubled row means another key "
						 "is missing, which a bare count cannot see"), AssetName, Row.Index),
				SeenIndices.Contains(Row.Index));
			SeenIndices.Add(Row.Index);

			FGNCutscenePayload AssetPayload;
			FString AssetRefusal;
			if (!AGNCutsceneEndpoint::DescribeEventPayload(
					Sequence, Row.Index, AssetPayload, AssetRefusal))
			{
				AddError(FString::Printf(TEXT("%s: asset payload for index %d unreadable: %s"),
					AssetName, Row.Index, *AssetRefusal));
				continue;
			}

			// The six authored strings, field by field. Empty means "not authored"
			// on BOTH sides, so an empty table cell passes exactly when the asset is
			// empty too - the contract the receiver's own parser relies on.
			TestEqual(FString::Printf(TEXT("%s[%d].Action: table matches asset"),
				AssetName, Row.Index), Row.Payload.Action, AssetPayload.Action);
			TestEqual(FString::Printf(TEXT("%s[%d].LineId: table matches asset"),
				AssetName, Row.Index), Row.Payload.LineId, AssetPayload.LineId);
			TestEqual(FString::Printf(TEXT("%s[%d].CueId: table matches asset"),
				AssetName, Row.Index), Row.Payload.CueId, AssetPayload.CueId);
			TestEqual(FString::Printf(TEXT("%s[%d].Flag: table matches asset"),
				AssetName, Row.Index), Row.Payload.Flag, AssetPayload.Flag);
			TestEqual(FString::Printf(TEXT("%s[%d].Value: table matches asset"),
				AssetName, Row.Index), Row.Payload.Value, AssetPayload.Value);
			TestEqual(FString::Printf(TEXT("%s[%d].IntArg: table matches asset"),
				AssetName, Row.Index), Row.Payload.IntArg, AssetPayload.IntArg);
		}

		TestEqual(FString::Printf(
				TEXT("%s: the index set is exactly {0 .. %d}, each once"),
				AssetName, AssetKeys - 1),
			SeenIndices.Num(), AssetKeys);
		TotalRows += TableCount;
	}

	TestTrue(FString::Printf(
			TEXT("at least one table row was cross-checked in total (checked %d) - a zero here "
				 "would make every assertion above vacuous"), TotalRows),
		TotalRows > 0);
	return true;
}

// ===========================================================================
// 9. A CUTCENE ACTUALLY PLAYS. The runtime proof, not the asset proof.
//
// Tests 1-8 are all static: they read the three .uasset and check that they are
// real sequences with real event keys. That is necessary and it is NOT
// sufficient - it is exactly the shape of evidence that let a full 360 s night
// produce zero cutscene lines while every assertion was green. Nothing above
// calls Play(), creates a sequence player, or evaluates a single event.
//
// So this drives the real path: a real world, a real spawned endpoint, the real
// PlayCutsceneByName, and real ticks. What it proves is that the chain
// world -> load -> spawn player -> Play -> evaluate events -> finish is closed.
//
// THE MENU GATE IS BYPASSED DELIBERATELY, and the bypass is the point rather
// than a convenience. In the product the cue defers to the first tick after
// UGNMenuSystem::IsMenuOpen() goes false (GNCutsceneEndpoint.cpp:569-577, the
// gate at :574), which in a headless run is never. So bAutoCueOnMenuClose is
// set false and the cue is issued directly - the gate is tested by the fact
// that it exists in the source, and what is under test here is the playback
// chain BEHIND it.
//
// The mirrored-event COUNT is REPORTED here and decided in PIE, not asserted as
// a threshold (RV26-03). The plan's original acceptance line was
// "mirrored_events must be > 0" - and that line was green for this project's
// entire history while event_index=0 (SetGameplayFlag GN_InputLocked) was being
// dropped on all three cutscenes, so the player was never locked during any of
// them. The count is now an EQUALITY against event_keys in PIE, and the
// headless half that CAN be decided here - the frame-zero key the seed fix
// admits - is asserted on the window predicate in
// MirrorWindowAdmitsTheFrameZeroKey. Measured in this fixture:
// `event_keys=7 mirrored_events=1` (_staging/testrun_w98b_nullrhi.log:4123).
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneActuallyPlays,
	"NightWithGrandpa.Cutscene.ActuallyPlays",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneActuallyPlays::RunTest(const FString& Parameters)
{
	using namespace GNCutsceneEndpointTestsPrivate;

	if (GEngine == nullptr)
	{
		AddError(TEXT("no GEngine, so no world can be created and this proves nothing"));
		return false;
	}

	const FName WorldName = MakeUniqueObjectName(
		nullptr, UWorld::StaticClass(), NAME_None,
		EUniqueObjectNameOptions::GloballyUnique);
	UWorld* const World = UWorld::CreateWorld(EWorldType::Game, false, WorldName,
		GetTransientPackage());
	if (World == nullptr)
	{
		AddError(TEXT("UWorld::CreateWorld refused"));
		return false;
	}
	World->AddToRoot();
	FWorldContext* const Context = &GEngine->CreateNewWorldContext(EWorldType::Game);
	Context->SetCurrentWorld(World);

	// ⛔ THE GAME INSTANCE IS NOT OPTIONAL, and finding that out cost a run. A
	// ULevelSequencePlayer evaluates from the world's tick, and with no
	// UGameInstance the world has no game instance to route it through: Play()
	// succeeds, IsPlaying() goes true, and the player then never advances - the
	// cutscene sits at frame zero forever. That reads exactly like a broken
	// mirror and is not one. (The count itself is NOT the tell: with the seed fix
	// a frame-zero player still mirrors the t = 0 key, so `mirrored_events=1`
	// here means "admitted the first key", not "advanced".) This is the same
	// lesson the fall-death fixture learned (GameplayHomeTests.cpp:298-307).
	UGameInstance* const GameInstance = NewObject<UGameInstance>(GEngine);
	if (!TestNotNull(TEXT("a game instance exists for the world to route ticks through"),
			GameInstance))
	{
		return false;
	}
	GameInstance->AddToRoot();
	GameInstance->Init();
	Context->OwningGameInstance = GameInstance;
	World->SetGameInstance(GameInstance);

	// Both calls, both load-bearing: InitializeActorsForPlay route-initializes
	// the level, SetBegunPlay is what PostActorConstruction gates BeginPlay on
	// (Actor.cpp:4546-4563, `World->HasBegunPlay()` in PostActorConstruction). A
	// world without the second leaves every actor
	// pre-BeginPlay and the endpoint's own BeginPlay never runs.
	World->InitializeActorsForPlay(FURL());
	World->SetBegunPlay(true);

	struct FWorldCleanup
	{
		UWorld* World = nullptr;
		UGameInstance* OwningGameInstance = nullptr;
		~FWorldCleanup()
		{
			if (World == nullptr)
			{
				return;
			}
			// ⛔ END THE WORLD THE WAY THE ENGINE DOES (RV26-07). The manual
			// FActorRange + RouteEndPlay loop this replaces called every actor's
			// EndPlay but ran NONE of UWorld::EndPlay's own bookkeeping, and it left
			// the GameInstance alive past the world it owns. UWorld::EndPlay
			// (World.h:3980) routes EndPlay to every actor AND tears down the world's
			// own state; GameInstance->Shutdown() deinitializes the subsystems the
			// endpoint and the menu gate look up, which is what a process that
			// creates a world per test needs before the next one starts.
			if (OwningGameInstance != nullptr)
			{
				OwningGameInstance->Shutdown();
			}
			if (World->AreActorsInitialized())
			{
				World->EndPlay(EEndPlayReason::LevelTransition);
			}
			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			if (OwningGameInstance != nullptr)
			{
				OwningGameInstance->RemoveFromRoot();
			}
		}
	} Cleanup;
	Cleanup.World = World;
	Cleanup.OwningGameInstance = GameInstance;

	// The real actor, spawned the same way AGrandpaNightGameMode spawns it.
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGNCutsceneEndpoint* const Endpoint =
		World->SpawnActor<AGNCutsceneEndpoint>(AGNCutsceneEndpoint::StaticClass(),
			FTransform::Identity);
	if (!TestNotNull(TEXT("the endpoint spawns"), Endpoint))
	{
		return false;
	}

	// The product gate is a menu state a headless run never reaches, so it is
	// switched off and the cue issued directly - see the block comment above.
	Endpoint->bAutoCueOnMenuClose = false;

	const FName Cutscene(TEXT("CS_01_Gate"));
	// ⛔ THE SEQUENCE, NOT THE ENDPOINT. CountEventKeys is a static that reads an
	// asset's event track; handing it the actor returns 0, and the endpoint's own
	// log line for the very same cutscene reads event_keys=7. Two different objects,
	// two different numbers, and only one of them is the answer.
	ULevelSequence* const Sequence = LoadObject<ULevelSequence>(nullptr,
		*AGNCutsceneEndpoint::CutscenePackagePath(Cutscene));
	const int32 EventKeys = AGNCutsceneEndpoint::CountEventKeys(Sequence);
	TestTrue(FString::Printf(
			TEXT("CS_01_Gate carries event keys to mirror (found %d) - with none, a pass "
				 "below would mean nothing was tested"), EventKeys),
		EventKeys > 0);

	const bool bStarted = Endpoint->PlayCutsceneByName(Cutscene);
	if (!bStarted)
	{
		// PlayCutsceneByName sets LastRefusalReason and logs a Warning on EVERY
		// refusal, so the reason is available rather than guessed at.
		AddError(FString::Printf(
			TEXT("PlayCutsceneByName('CS_01_Gate') refused, reason='%s'"),
			Endpoint->LastRefusalReason.IsEmpty()
				? TEXT("<empty>") : *Endpoint->LastRefusalReason));
		return false;
	}

	TestTrue(TEXT("the endpoint reports itself playing straight after Play() - "
				  "started-and-already-finished is the silent version of this bug"),
		Endpoint->IsPlaying());
	TestEqual(TEXT("the active cutscene name is the one asked for"),
		Endpoint->ActiveCutsceneName, Cutscene);

	// Real ticks, past the first event key, so the mirror window is exercised
	// rather than skipped. The sequences are short; 4 s at 1/60 covers them.
	//
	// ⛔ THE WORLD IS TICKED, NOT Endpoint->Tick(). Tick is protected
	// (GNCutsceneEndpoint.h:375) and protected for a good reason - it is the
	// engine's tick slot, not an API. Driving the world instead is also the more
	// honest test: it is what actually happens in PIE, and it exercises the
	// actor's tick registration rather than bypassing it.
	for (int32 Step = 0; Step < 240; ++Step)
	{
		World->Tick(ELevelTick::LEVELTICK_All, 1.0f / 60.0f);
		if (!Endpoint->IsPlaying())
		{
			break;
		}
	}

	// MirroredEventCount is public. Read it after the run, not during: it
	// accumulates.
	//
	// ⛔ IT IS NOT ASSERTED HERE, and the header it used to point at has been
	// corrected. Its declaration said "A test asserts this is > 0, not == 0", which
	// was an acceptance criterion that was green over a dropped key. It now says
	// the criterion is an equality against CountEventKeys. Asserting the equality
	// in THIS fixture would be red for the fixture rather than for the product, and
	// the honest place for the arithmetic is MirrorWindowAdmitsTheFrameZeroKey.
	const int32 Mirrored = Endpoint->MirroredEventCount;

	AddInfo(FString::Printf(
		TEXT("CS_01_Gate: event_keys=%d mirrored_events=%d playing_after=%d"),
		EventKeys, Mirrored, Endpoint->IsPlaying() ? 1 : 0));

	// ⛔ THE MIRROR IS OBSERVED HERE - ONE EVENT, THE ONE AT t = 0 (RV26-03). A
	// ULevelSequencePlayer is not ADVANCED by a synthesized UWorld::CreateWorld
	// even with a GameInstance attached, so the player sits at frame zero; but the
	// endpoint's first tick still samples t = 0, and the half-open window admits
	// the frame-zero key - which is exactly the GN_InputLocked key the seed fix
	// exists for. Measured: `event_keys=7 mirrored_events=1 playing_after=1`
	// (_staging/testrun_w98b_nullrhi.log:4123). The sentence this replaces said
	// `mirrored_events=0` and "neither the mirror nor the end-of-sequence could be
	// observed here"; the mirror IS observed here, only the REST of the sequence
	// and its end are not.
	//
	// The research plan is explicit about the same thing: "Run this in PIE, not
	// the editor viewport".
	//
	// ⛔ AND ITS ACCEPTANCE LINE IS RETRACTED. The plan's criterion was
	// "mirrored_events must be > 0", and this comment used to defend relocating
	// it. That criterion is the same class of error as an assertion written to
	// match the defect: it was satisfied at `mirrored_events=6` while
	// `event_index=0` - SetGameplayFlag GN_InputLocked - was being dropped on all
	// three cutscenes, so the player was never locked during any cutscene and the
	// plan read green. `> 0` cannot distinguish "mirrored them" from "mirrored most
	// of them", and the defect lived precisely in the gap.
	//
	// So the assertion is neither dropped nor relocated to a weaker form. It is
	// REPLACED by an equality plus an index-set check (see the AddInfo below and
	// MirrorWindowAdmitsTheFrameZeroKey), and this test still asserts only what a
	// headless world can honestly decide - which is the fixture limit, not a
	// licence to assert nothing.
	//
	// WHAT IS PROVEN HEADLESSLY, and is asserted above: the endpoint spawns, the
	// package path resolves to the folder the assets are really in, the sequence
	// LOADS (a load failure refuses with reason=no-such-asset), Play() starts,
	// IsPlaying() goes true, and the active name is the one asked for. That is
	// the chain that used to be missing entirely - before this endpoint, a full
	// 360 s night produced zero cutscene lines.
	AddInfo(Endpoint->IsPlaying()
		? TEXT("PENDING PIE: still playing after 240 headless ticks, so only the "
			 "frame-zero mirror was observed here (mirrored_events=1); the rest of the "
			 "sequence and its end were not. Run L_ParkNight "
			 "in PIE and check TWO numbers, both against the same asset's event_keys:\n")
		  TEXT("  (1) 'cutscene endpoint FINISHED ... mirrored_events=N'  ->  N MUST EQUAL "
			 "event_keys (7 for CS_01_Gate), not merely N > 0. `> 0` is green over a "
			 "DROPPED key: it held at 6 of 7 for every run in this project's history, "
			 "and the dropped one was event_index=0 = SetGameplayFlag GN_InputLocked, so "
			 "the player was never locked during any cutscene.\n")
		  TEXT("  (2) the SET of event_index= values across the 'cutscene mirrored' lines "
			 "must be exactly {0 .. event_keys-1}, each once. The tally alone cannot "
			 "see a doubled voice line - the count would still be 7 with one index "
			 "twice and another missing.\n")
		  TEXT("  Grep: 'cutscene mirrored' for the set, 'cutscene endpoint FINISHED' for "
			 "the tally, 'event_keys=' for the denominator. The headless equivalent of "
			 "(1) and (2) is asserted directly on the window predicate in "
			 "MirrorWindowAdmitsTheFrameZeroKey, because a synthesized UWorld cannot "
			 "drive a sequence player.")
		: TEXT("PENDING PIE: the cutscene finished inside the headless world, which is "
			 "not expected - re-check the tick setup before trusting the mirror count."));

	// ⛔ Endpoint->IsPlaying() IS NOT A CONJUNCT HERE (RV26-03). It used to be, and
	// that made the assertion demand that the sequence player did NOT advance in
	// 240 ticks - a statement about the FIXTURE, not the product, which turns red
	// the day the fixture improves and says nothing about world -> load -> Play.
	// Sequence != nullptr, bStarted, the immediate IsPlaying() check after Play()
	// and the active-name equality above already close that chain.
	TestTrue(FString::Printf(
			TEXT("the sequence resolved and started: %d event keys are present to mirror, "
				 "so the chain world -> load -> Play is closed"), EventKeys),
		(Sequence != nullptr) && bStarted);

	return true;
}

// ===========================================================================
// 11. THE STAGED HOLD, DRIVEN THROUGH THE GAME-MODE SEAM  (CS_03_Dawn)
// ===========================================================================
//
// The threat-level seam is tested in GNThreatPerceptionTests.cpp. These two pin
// the layer above it: the GAME MODE owns the cutscene -> mark mapping, so it is
// the game mode that must decide which cutscene may freeze the antagonist - and
// its release must hand him back to the night.
//
// ⛔ WHAT IS NOT COVERED HERE, stated so nobody reads more into a green run:
// the endpoint -> game-mode call sites resolve the game mode through
// UWorld::GetAuthGameMode (GNCutsceneEndpoint.cpp, GetNightGameMode), and a
// synthesized world cannot install one - UWorld exposes the getter only
// (World.h:3879, :3888; there is no SetAuthGameMode). So a headless test cannot
// drive PlayCutsceneByName -> staging. The endpoint call sites are
// compile-checked and read by inspection; their runtime receipt is the PIE
// re-shoot log, which must carry one `cutscene stage ... applied=1` per CS_03
// playback and a matching `cutscene stage release applied=1`.
namespace GNCutsceneStagingTestsPrivate
{
	static FActorSpawnParameters StagingSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	/** A begun game world, transcribed from the chase fixture
	 *  (GNChaseTests.cpp:553-630) - the project's engine-blessed shape.
	 *
	 *  NO GAME INSTANCE, deliberately: AGrandpaNightGameMode::BeginPlay folds a
	 *  missing one into a logged refusal on every path that needs it (menu,
	 *  audio director), which is how the chase suite already runs this class.
	 *  The staged-hold seam touches none of those paths. */
	struct FScopedStagingWorld
	{
		FScopedStagingWorld()
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false,
				WorldName, GetTransientPackage());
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

		~FScopedStagingWorld()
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

		FScopedStagingWorld(const FScopedStagingWorld&) = delete;
		FScopedStagingWorld& operator=(const FScopedStagingWorld&) = delete;

		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	static void TickWorld(UWorld& World, int32 Steps, float DeltaSeconds = 1.0f / 60.0f)
	{
		for (int32 Step = 0; Step < Steps; ++Step)
		{
			World.Tick(ELevelTick::LEVELTICK_All, DeltaSeconds);
		}
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNStagingIsScopedToCS03Test,
	"NightWithGrandpa.Cutscene.StagingIsScopedToCS03",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNStagingIsScopedToCS03Test::RunTest(const FString& Parameters)
{
	using namespace GNCutsceneStagingTestsPrivate;

	FScopedStagingWorld World;
	if (World.World == nullptr)
	{
		AddError(TEXT("could not create a transient game world; GEngine is null in this "
					  "process or UWorld::CreateWorld refused"));
		return false;
	}

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
		StagingSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns, to be adopted"), Grandpa))
	{
		return false;
	}

	// ⛔ THE ORDER IS LOAD-BEARING. Threat first, game mode second, so SpawnThreat
	// ADOPTS the placed actor (GrandpaNightGameMode.cpp:1033-1050) instead of
	// spawning its own - and the test keeps a pointer to the very actor the seam
	// is supposed to hold.
	AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(
		AGrandpaNightGameMode::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
		StagingSpawnParams());
	if (!TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode))
	{
		return false;
	}
	TestTrue(TEXT("the game mode adopted the placed threat, so the seam has a subject"),
		GameMode->Threat == Grandpa);

	// --- the scope: CS_03_Dawn only -----------------------------------------
	TestFalse(TEXT("CS_01_Gate is NOT staged: CS_03_Dawn is the only row in the mark table"),
		GameMode->StageThreatForCutscene(FName(TEXT("CS_01_Gate"))));
	TestFalse(TEXT("and the refused cutscene left the threat out of hold"),
		Grandpa->IsStagedHold());
	TestFalse(TEXT("NAME_None is not staged either"),
		GameMode->StageThreatForCutscene(NAME_None));

	// --- and CS_03_Dawn stages him ------------------------------------------
	const FName CS03(TEXT("CS_03_Dawn"));
	TestTrue(TEXT("CS_03_Dawn stages the live threat"),
		GameMode->StageThreatForCutscene(CS03));
	TestTrue(TEXT("the threat reports the hold"), Grandpa->IsStagedHold());

	const FVector Mark(624.0f, 1197.0f, 348.2f);
	const FVector Held = Grandpa->GetActorLocation();
	TestTrue(FString::Printf(
			TEXT("and it is the authored mark, not wherever he spawned: (%.2f, %.2f, %.2f) "
				 "vs (%.1f, %.1f, %.1f)"),
			Held.X, Held.Y, Held.Z, Mark.X, Mark.Y, Mark.Z),
		FVector::Dist2D(Held, Mark) < 1.0f);

	const float HeldYaw = Grandpa->GetActorRotation().GetNormalized().Yaw;
	TestTrue(FString::Printf(TEXT("facing the lens: yaw %.2f deg vs authored -50.8"), HeldYaw),
		FMath::Abs(FRotator::NormalizeAxis(HeldYaw - (-50.8f))) < 1.0f);

	// --- release, twice: idempotent -----------------------------------------
	GameMode->ReleaseStagedThreat();
	TestFalse(TEXT("ReleaseStagedThreat clears the hold"), Grandpa->IsStagedHold());
	GameMode->ReleaseStagedThreat();
	TestFalse(TEXT("a second release is idempotent"), Grandpa->IsStagedHold());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNReleasingRestoresWanderTest,
	"NightWithGrandpa.Cutscene.ReleasingRestoresWander",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNReleasingRestoresWanderTest::RunTest(const FString& Parameters)
{
	using namespace GNCutsceneStagingTestsPrivate;

	FScopedStagingWorld World;
	if (World.World == nullptr)
	{
		AddError(TEXT("could not create a transient game world; GEngine is null in this "
					  "process or UWorld::CreateWorld refused"));
		return false;
	}

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
		StagingSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns, to be adopted"), Grandpa))
	{
		return false;
	}

	AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(
		AGrandpaNightGameMode::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
		StagingSpawnParams());
	if (!TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode))
	{
		return false;
	}
	if (!TestTrue(TEXT("the game mode adopted the placed threat"), GameMode->Threat == Grandpa))
	{
		return false;
	}

	// A live player is REQUIRED for the second half: TransitionCheck returns on
	// its very first line with a null player (GNThreat.cpp:2319-2322), and "the
	// stale noise did not promote him" would then be true because nothing ran.
	// Far from the mark, so the proximity kill cannot fire during the test.
	AGNCharacter* const Player = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector(5000.0f, 5000.0f, 0.0f),
		FRotator::ZeroRotator, StagingSpawnParams());
	if (!TestNotNull(TEXT("an AGNCharacter spawns to stand in as the player"), Player))
	{
		return false;
	}
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	const FName CS03(TEXT("CS_03_Dawn"));
	const FVector Mark(624.0f, 1197.0f, 348.2f);

	// ---- (a) the pin is real while staged, and gone after release -----------
	TestTrue(TEXT("the hold is taken"), GameMode->StageThreatForCutscene(CS03));

	// Negative control, as in the threat-level test: move him off the mark, then
	// let the world tick. Without the guard he would stay where he was moved.
	Grandpa->SetActorLocation(FVector::ZeroVector, /*bSweep=*/false,
		/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);
	TickWorld(*World.World, 3);
	TestTrue(TEXT("while staged, the tick guard pulls him back to the mark"),
		FVector::Dist2D(Grandpa->GetActorLocation(), Mark) < 1.0f);

	GameMode->ReleaseStagedThreat();
	TestFalse(TEXT("release clears the flag"), Grandpa->IsStagedHold());

	Grandpa->SetActorLocation(FVector::ZeroVector, /*bSweep=*/false,
		/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);
	TickWorld(*World.World, 2);
	TestTrue(TEXT("after release the SAME manual move sticks: the tick guard is off, so "
				  "wander can move him again"),
		FVector::Dist2D(Grandpa->GetActorLocation(), FVector::ZeroVector) < 1.0f);
	TestEqual(TEXT("and he is in Wander, so the night's patrol resumes"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	// ---- (b) a pre-cut noise does not promote him on release ----------------
	//
	// ⛔ THE CONFIGURATION IS NAMED ON PURPOSE. The shipped default promotes a
	// sprint to Charge inside the same stimulus (bChargeOnLoudNoise = true,
	// GNThreat.cpp:1987-1998), which makes the time-only Stalk -> Charge commit
	// (GNThreat.cpp:2454-2468) unreachable. That commit is the ONE mechanism
	// that can turn a remembered pre-cut noise into a charge on release, so the
	// test builds the documented escape-hatch configuration where it is live.
	// It asserts the product's own branch, not a hypothetical.
	Grandpa->bChargeOnLoudNoise = false;

	const AGNCharacter* const PlayerCDO = GetDefault<AGNCharacter>();
	const float SprintLoudness = PlayerCDO->GetFootstepNoiseLoudness()
		* PlayerCDO->GetSprintNoiseLoudnessMultiplier();

	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, SprintLoudness,
		Player->GetActorLocation());
	TestEqual(FString::Printf(
			TEXT("with charge-on-noise off, a sprint (%.4f) leaves him in Stalk holding a "
				 "LOUD remembered noise"), SprintLoudness),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	TestTrue(TEXT("the hold can be taken mid-stalk"), GameMode->StageThreatForCutscene(CS03));
	TickWorld(*World.World, 240, 1.0f / 60.0f);   // 4 s, past the 3 s commit window
	TestEqual(TEXT("four staged seconds do not let the state machine run"),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	GameMode->ReleaseStagedThreat();
	TestFalse(TEXT("the second release clears the flag too"), Grandpa->IsStagedHold());

	// Past the commit's own 2 s StateTimer gate (GNThreat.cpp:2454). If the hold
	// had left the remembered noise in place, this is where it would fire.
	TickWorld(*World.World, 150, 1.0f / 60.0f);   // 2.5 s
	TestEqual(TEXT("the pre-cut noise did NOT promote him on release: the hold cleared "
				   "the remembered stimulus, so the stale commit cannot fire"),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	return true;
}

// ===========================================================================
// 12. THE EXPLICIT SKIP  (ROADMAP P1-3's second half)
// ===========================================================================
//
// The skip has to be a REAL way out of a playing cutscene that cannot soft-lock
// the night. Three properties are pinned here, in the order they can go wrong:
//
//   1. the key is Enter and NOT one the pawn binds - a skip on Space would make
//      the player jump on the way out, and a skip on Esc would open the menu;
//   2. the input has a grace window - the same Enter that activates the focused
//      PLAY button is still "just pressed" on the tick the auto-cue starts the
//      cutscene (SButton's Slate "Accept" action), so an ungraced skip would
//      throw away the intro the player just asked to see;
//   3. SkipCutscene() stops a LIVE playback through the endpoint's own stop
//      path, counts once, refuses a second time, and leaves the identity of the
//      skipped cutscene on the endpoint.
//
// ⛔ WHAT IS NOT COVERED HERE, stated so a green run is not read as more: the
// key -> Tick link. A synthesized world has no key state, so "pressing Enter
// during a cutscene writes the SKIPPED line" is a PIE receipt. The exact line
// to grep is `cutscene endpoint SKIPPED ... key=Enter` with `at=` strictly
// between 0.5 and the cutscene's length, and `listened` by a human, not by an
// assertion.
//
// SABOTAGE RECIPES - RECORDED, NOT EXECUTED. This lane ran no build, so none of
// these has been carried out; each names the one edit that must turn exactly one
// test red, and the expected red text.
//
//   S1  GNCutsceneEndpoint.cpp, SkipKey(): `return EKeys::Enter;` -> `return
//       EKeys::SpaceBar;`
//       Expected: SkipKeyIsNotAGameplayVerb red on "the skip key is Enter" AND
//       on "the skip key is not 'SpaceBar', which GNIA_Jump (jump) binds" -
//       the second is the conflict check doing its job, because Space IS a
//       gameplay verb. GraceWindow must stay GREEN (it never reads the key).
//
//   S2  GNCutsceneEndpoint.cpp, IsSkipInputLive(): body -> `return true;`
//       Expected: SkipInputHasAGraceWindow red on the three "not live" cases
//       (0.0, 1/60, grace - 0.001, negative). The two "live" cases still pass,
//       which is why the test asserts BOTH sides.
//
//   S3a GNCutsceneEndpoint.cpp, SkipCutscene(): insert `return false;` as the
//       first statement.
//       Expected: SkipStopsThePlaybackAndCannotSkipTwice red on "SkipCutscene
//       reports that it stopped a playing cutscene" and on
//       "the skip is counted exactly once" (SkipCount stays 0). The
//       IsPlaying()==false assertion still passes here - which is exactly why
//       the return value and the counter are asserted, not only the state.
//
//   S3b GNCutsceneEndpoint.cpp, SkipCutscene(): replace the `StopCutscene()`
//       call with `Cast<ULevelSequencePlayer>(SequencePlayer)->Stop();` and
//       return true unconditionally.
//       Expected: "the endpoint no longer reports itself playing" red
//       (bPlaying is still true), and the second skip's "a second skip refuses"
//       red - it returns true again. This is the soft-lock-adjacent sabotage:
//       it proves the test reads the ENDPOINT's state, not just the player's.
//
//   S3c GNCutsceneEndpoint.cpp, SkipCutscene(): delete `++SkipCount;`.
//       Expected: only "the skip is counted exactly once" red (0 vs 1). Every
//       other assertion stays green - the counter is the sole witness that a
//       skip happened, which is why a receipt may not quote SkipCount without
//       this recipe.
namespace GNCutsceneSkipTestsPrivate
{
	/** The skip's measured line, for the receipt. */
	static const TCHAR* SkipLogToken = TEXT("cutscene endpoint SKIPPED");
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneSkipKeyIsSafe,
	"NightWithGrandpa.Cutscene.SkipKeyIsNotAGameplayVerb",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneSkipKeyIsSafe::RunTest(const FString& Parameters)
{
	const FKey Key = AGNCutsceneEndpoint::SkipKey();
	TestTrue(TEXT("the skip key is a real key"), Key.IsValid());
	TestTrue(TEXT("the skip key is Enter - the conventional 'continue', and unbound in the pawn"),
		Key == EKeys::Enter);

	// THE CONFLICT CHECK, over the pawn's real binding table. AGNCharacter::
	// ControlLegend() is the table the MapKey calls in the constructor are
	// written beside and the controls-legend test already compares it against
	// the mapping context, so this reads the keys the player actually has.
	const TArray<FGNControlLegendRow>& Legend = AGNCharacter::ControlLegend();
	TestTrue(FString::Printf(
			TEXT("the pawn's binding table is present to compare against (found %d rows) - "
				 "an empty table would make the loop below vacuous"), Legend.Num()),
		Legend.Num() > 0);

	int32 Compared = 0;
	for (const FGNControlLegendRow& Row : Legend)
	{
		for (const FKey& Bound : Row.MappedKeys)
		{
			++Compared;
			TestFalse(FString::Printf(
					TEXT("the skip key is not '%s', which %s (%s) binds"),
					*Bound.ToString(), *Row.ActionName.ToString(), *Row.VerbEn),
				Key == Bound);
		}
	}
	TestTrue(FString::Printf(
			TEXT("the conflict check actually ran over real keys (compared %d)"), Compared),
		Compared >= 10);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneSkipGrace,
	"NightWithGrandpa.Cutscene.SkipInputHasAGraceWindow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneSkipGrace::RunTest(const FString& Parameters)
{
	using Endpoint = AGNCutsceneEndpoint;

	TestTrue(TEXT("the grace is a positive duration - zero would be the no-grace build"),
		Endpoint::SkipInputGraceSeconds > 0.0f);

	const double Grace = static_cast<double>(Endpoint::SkipInputGraceSeconds);
	TestFalse(TEXT("the skip key is not live at the instant playback starts"),
		Endpoint::IsSkipInputLive(0.0));
	TestFalse(TEXT("nor one 60 Hz frame in"),
		Endpoint::IsSkipInputLive(1.0 / 60.0));
	TestFalse(TEXT("nor just under the grace"),
		Endpoint::IsSkipInputLive(Grace - 0.001));
	TestTrue(TEXT("it is live exactly at the grace"),
		Endpoint::IsSkipInputLive(Grace));
	TestTrue(TEXT("and live well past it"),
		Endpoint::IsSkipInputLive(4.0));
	TestFalse(TEXT("a negative elapsed time (stale clock, teardown) is not live"),
		Endpoint::IsSkipInputLive(-1.0));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneSkipStopsPlayback,
	"NightWithGrandpa.Cutscene.SkipStopsThePlaybackAndCannotSkipTwice",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneSkipStopsPlayback::RunTest(const FString& Parameters)
{
	if (GEngine == nullptr)
	{
		AddError(TEXT("no GEngine, so no world can be created and this proves nothing"));
		return false;
	}

	const FName WorldName = MakeUniqueObjectName(
		nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);
	UWorld* const World = UWorld::CreateWorld(EWorldType::Game, false, WorldName,
		GetTransientPackage());
	if (World == nullptr)
	{
		AddError(TEXT("UWorld::CreateWorld refused"));
		return false;
	}
	World->AddToRoot();
	FWorldContext* const Context = &GEngine->CreateNewWorldContext(EWorldType::Game);
	Context->SetCurrentWorld(World);

	// The same GameInstance + begun-play fixture FGNCutsceneActuallyPlays proved
	// necessary: without a GameInstance Play() succeeds but the player never
	// advances (Actor.cpp PostActorConstruction / the sequence player's world
	// tick). Transcribed rather than shared so an edit to that test cannot
	// silently weaken this one.
	UGameInstance* const GameInstance = NewObject<UGameInstance>(GEngine);
	if (!TestNotNull(TEXT("a game instance exists for the world to route ticks through"),
			GameInstance))
	{
		World->DestroyWorld(false);
		GEngine->DestroyWorldContext(World);
		World->RemoveFromRoot();
		return false;
	}
	GameInstance->AddToRoot();
	GameInstance->Init();
	Context->OwningGameInstance = GameInstance;
	World->SetGameInstance(GameInstance);

	World->InitializeActorsForPlay(FURL());
	World->SetBegunPlay(true);

	struct FWorldCleanup
	{
		UWorld* World = nullptr;
		UGameInstance* OwningGameInstance = nullptr;
		~FWorldCleanup()
		{
			if (World == nullptr)
			{
				return;
			}
			if (OwningGameInstance != nullptr)
			{
				OwningGameInstance->Shutdown();
			}
			if (World->AreActorsInitialized())
			{
				World->EndPlay(EEndPlayReason::LevelTransition);
			}
			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			if (OwningGameInstance != nullptr)
			{
				OwningGameInstance->RemoveFromRoot();
			}
		}
	} Cleanup;
	Cleanup.World = World;
	Cleanup.OwningGameInstance = GameInstance;

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGNCutsceneEndpoint* const Endpoint =
		World->SpawnActor<AGNCutsceneEndpoint>(AGNCutsceneEndpoint::StaticClass(),
			FTransform::Identity);
	if (!TestNotNull(TEXT("the endpoint spawns"), Endpoint))
	{
		return false;
	}

	// The product gate is a menu state a headless run never reaches - the same
	// switch FGNCutsceneActuallyPlays flips.
	Endpoint->bAutoCueOnMenuClose = false;

	const FName Cutscene(TEXT("CS_01_Gate"));
	const bool bStarted = Endpoint->PlayCutsceneByName(Cutscene);
	if (!bStarted)
	{
		AddError(FString::Printf(
			TEXT("PlayCutsceneByName('CS_01_Gate') refused, reason='%s'"),
			Endpoint->LastRefusalReason.IsEmpty()
				? TEXT("<empty>") : *Endpoint->LastRefusalReason));
		return false;
	}

	TestTrue(TEXT("the cutscene is playing before the skip"), Endpoint->IsPlaying());
	TestEqual(TEXT("nothing has been skipped yet"), Endpoint->SkipCount, 0);

	// THE SKIP, on a LIVE playback. This is the load-bearing assertion: the
	// method has to stop the real sequence player AND clear the endpoint's own
	// state, not merely report success.
	TestTrue(TEXT("SkipCutscene reports that it stopped a playing cutscene"),
		Endpoint->SkipCutscene());
	TestFalse(TEXT("and the endpoint no longer reports itself playing"),
		Endpoint->IsPlaying());
	TestEqual(TEXT("the skip is counted exactly once"), Endpoint->SkipCount, 1);
	TestEqual(TEXT("the skipped cutscene's name is still the one that was playing"),
		Endpoint->ActiveCutsceneName, Cutscene);

	// A SECOND skip has nothing to stop. It must refuse AND not move the
	// counter - a counter that incremented on a refusal would make every receipt
	// that quotes it a lie.
	TestFalse(TEXT("a second skip refuses because nothing is playing"),
		Endpoint->SkipCutscene());
	TestEqual(TEXT("a refused skip does not increment the counter"), Endpoint->SkipCount, 1);

	AddInfo(FString::Printf(
		TEXT("skip: skip_count=%d playing_after=%d log_token='%s' (grep the PIE log for "
			 "`%s ... key=Enter` to close the key -> Tick link this fixture cannot reach)"),
		Endpoint->SkipCount, Endpoint->IsPlaying() ? 1 : 0,
		GNCutsceneSkipTestsPrivate::SkipLogToken,
		GNCutsceneSkipTestsPrivate::SkipLogToken));

	return true;
}

// ===========================================================================
// 13. PlayAnim - THE FOURTH ACTION'S REFUSALS  (w23)
// ===========================================================================
//
// The fourth action plays one animation sequence on the night's antagonist:
// LineId is the SHORT NAME of a UAnimSequence under /Game/GN_Character, and
// CS_03_Dawn's bake names "GN_TurnHeadBack" (Content/GN_Character/
// GN_TurnHeadBack.uasset, a 1.0 s head tilt on GN_Grandpa_Skeleton). The
// receiver resolves it, finds the world's authority game mode, reads its
// Threat, and calls AGNThreat::PlayAnim(Anim, /*bLooping=*/false).
//
// WHAT IS PINNED HERE: the refusal paths that are reachable without a night.
// Each test drives the SHIPPING dispatch (HandleCutsceneEvent), not a copy of
// it, and asserts the reason string the implementation emits - the log line is
// the only observable, because the function returns a bare bool.
//
// ⛔ WHAT IS NOT PINNED HERE, so a green run is not read as more:
//
//   1. THE SUCCESS PATH. A synthesized world cannot install an authority game
//      mode - UWorld exposes the getter only (World.h:3879-3889) and this
//      file's staging fixture records the same limit at :1813-1821 - so "a
//      real threat plays the clip" is a PIE receipt, not an assertion here.
//      The lines to grep, in order:
//        [GNLog] threat anim play 'GN_TurnHeadBack' ... live='GN_TurnHeadBack'
//        [GNLog] cutscene anim at ... line_id='GN_TurnHeadBack' ... looping=0
//      UNVERIFIED until a PIE run produces them.
//   2. `reason=no-threat` and `reason=play-not-applied` - both need a live
//      game mode, and neither can be reached from this fixture.
//   3. `reason=no-world` - reachable only when NO world in the process has a
//      game instance, which is the editor-automation state but not a state a
//      test can pin without asserting the environment rather than the
//      product. The no-game-mode test below covers the world-present half.
namespace GNCutscenePlayAnimTestsPrivate
{
	/**
	 * FOutputDevice::Serialize is pure virtual in its 3-argument form
	 * (OutputDevice.h:150); FOutputDeviceRedirector::Get() is the 5.9 singleton
	 * (OutputDeviceRedirector.h:62). Copied from GNAudioMetaSoundTests.cpp:
	 * 276-398, including the Mutex: the redirector delivers on its own thread
	 * and an unsynchronised TArray read is a data race that reads like a
	 * missing line.
	 */
	class FGNLogCapture final : public FOutputDevice
	{
	public:
		mutable FCriticalSection Mutex;
		TArray<FString> Lines;

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type /*Verbosity*/, const FName& Category) override
		{
			if (Category == LogGNLog.GetCategoryName())
			{
				UE::TScopeLock<FCriticalSection> Lock(Mutex);
				Lines.Emplace(V);
			}
		}

		/** The most recent captured line containing Needle, or empty. */
		FString LastLineContaining(const FString& Needle) const
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			for (int32 Index = Lines.Num() - 1; Index >= 0; --Index)
			{
				if (Lines[Index].Contains(Needle))
				{
					return Lines[Index];
				}
			}
			return FString();
		}

		/** Bounded wait for a line - the redirector is ASYNCHRONOUS, so a line
		 *  emitted synchronously is not yet in Lines when the call returns. */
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
				FPlatformProcess::Sleep(0.005f);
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

		FString WaitForLineContaining(const FString& Needle, double TimeoutSeconds = 5.0) const
		{
			return Capture.WaitForLineContaining(Needle, TimeoutSeconds);
		}
	};

	/** A receiver needs no owner and no world to dispatch a payload: everything
	 *  it resolves is looked up lazily, and DescribeSite copes with a null
	 *  sequence player by reporting frame=?. */
	static UGNCutsceneReceiver* MakeReceiver()
	{
		return NewObject<UGNCutsceneReceiver>(GetTransientPackage());
	}

	/**
	 * A begun game world WITH a game instance and WITHOUT an authority game
	 * mode.
	 *
	 * WHY THIS EXACT SHAPE. GNCutscenePrivate::ResolveWorld()
	 * (GNCutsceneReceiver.cpp:68-83) accepts a world only if it has a game
	 * instance, so the editor world is not one; and UWorld exposes the
	 * game-mode getter only - there is no SetAuthGameMode (World.h:3879-3889),
	 * the same limit this file records at :1813-1821. A synthesized world can
	 * therefore build exactly one of the two facts: the world, not its game
	 * mode. That is the state the no-game-mode refusal must name, and it is
	 * what this fixture exists for.
	 *
	 * THE SHAPE IS TRANSCRIBED from FGNCutsceneActuallyPlays' inline fixture
	 * (:1566-1653), the project's proven world+game-instance setup in this
	 * suite; the actor half is dropped because nothing is spawned here.
	 */
	struct FScopedGameInstanceWorld
	{
		FScopedGameInstanceWorld()
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);
			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false,
				WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}
			World->AddToRoot();

			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			GameInstance = NewObject<UGameInstance>(GEngine);
			if (GameInstance == nullptr)
			{
				return;
			}
			GameInstance->AddToRoot();
			GameInstance->Init();
			WorldContext->OwningGameInstance = GameInstance;
			World->SetGameInstance(GameInstance);

			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedGameInstanceWorld()
		{
			if (World == nullptr)
			{
				return;
			}
			// The same teardown order as FGNCutsceneActuallyPlays: subsystems
			// down, then the world, then the context.
			if (GameInstance != nullptr)
			{
				GameInstance->Shutdown();
			}
			if (World->AreActorsInitialized())
			{
				World->EndPlay(EEndPlayReason::LevelTransition);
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
			if (GameInstance != nullptr)
			{
				GameInstance->RemoveFromRoot();
			}
			World = nullptr;
		}

		FScopedGameInstanceWorld(const FScopedGameInstanceWorld&) = delete;
		FScopedGameInstanceWorld& operator=(const FScopedGameInstanceWorld&) = delete;

		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
		UGameInstance* GameInstance = nullptr;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayAnimRefusesAnEmptyLineIdTest,
	"NightWithGrandpa.Cutscene.PlayAnimRefusesAnEmptyLineId",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPlayAnimRefusesAnEmptyLineIdTest::RunTest(const FString& Parameters)
{
	using namespace GNCutscenePlayAnimTestsPrivate;

	FGNScopedLogCapture Log;

	TStrongObjectPtr<UGNCutsceneReceiver> Receiver(MakeReceiver());
	if (!TestNotNull(TEXT("a cutscene receiver can be constructed with no world"), Receiver.Get()))
	{
		return false;
	}

	// CATCHES: an implementation that treats an empty LineId as "nothing to do"
	// and returns a success - the beat would then be mirrored as accepted=1
	// while no animation was ever named. The refusal is the product's contract:
	// PlayAnim's LineId is required, exactly as PlayVoiceLine's is.
	TestFalse(TEXT("PlayAnim with an empty LineId is refused"),
		Receiver->HandleCutsceneEvent(TEXT("PlayAnim"), FString(), FString(), FString(),
			FString(), FString()));

	const FString Line = Log.WaitForLineContaining(TEXT("reason=empty-LineId"));
	if (Line.IsEmpty())
	{
		AddError(TEXT("no `reason=empty-LineId` line reached LogGNLog within 5 s - every "
					 "refusal in this receiver must log its reason (GNCutsceneReceiver.cpp:665-671)"));
		return false;
	}
	TestTrue(FString::Printf(TEXT("the refusal names the action (captured: '%s')"), *Line),
		Line.Contains(TEXT("action=PlayAnim")));
	AddInfo(FString::Printf(TEXT("captured: %s"), *Line));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayAnimRefusesAMissingAssetTest,
	"NightWithGrandpa.Cutscene.PlayAnimRefusesAMissingAsset",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPlayAnimRefusesAMissingAssetTest::RunTest(const FString& Parameters)
{
	using namespace GNCutscenePlayAnimTestsPrivate;

	FGNScopedLogCapture Log;

	TStrongObjectPtr<UGNCutsceneReceiver> Receiver(MakeReceiver());
	if (!TestNotNull(TEXT("a cutscene receiver can be constructed with no world"), Receiver.Get()))
	{
		return false;
	}

	// CATCHES: a LineId that resolves to nothing being played anyway (a null
	// PlayAnim is a silent no-op - see AGNThreat.cpp:2024-2030) or, worse, the
	// handler crashing on a failed LoadObject. The refused PATH is asserted
	// too, because it is the whole contract: /Game/GN_Character/<LineId>.
	const FString MissingName(TEXT("GN_NoSuchAnimAsset"));
	TestFalse(TEXT("PlayAnim naming an asset that does not exist is refused"),
		Receiver->HandleCutsceneEvent(TEXT("PlayAnim"), MissingName, FString(), FString(),
			FString(), FString()));

	const FString Line = Log.WaitForLineContaining(TEXT("reason=no-such-anim-asset"));
	if (Line.IsEmpty())
	{
		AddError(TEXT("no `reason=no-such-anim-asset` line reached LogGNLog within 5 s - the "
					 "failed load must be refused loudly (GNCutsceneReceiver.cpp:675-681)"));
		return false;
	}
	TestTrue(FString::Printf(TEXT("the refusal names the action (captured: '%s')"), *Line),
		Line.Contains(TEXT("action=PlayAnim")));
	TestTrue(FString::Printf(
			TEXT("the refused path is the contract's own derivation, "
				 "/Game/GN_Character/%s (captured: '%s')"), *MissingName, *Line),
		Line.Contains(FString::Printf(TEXT("/Game/GN_Character/%s"), *MissingName)));
	AddInfo(FString::Printf(TEXT("captured: %s"), *Line));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPlayAnimNeedsAGameModeTest,
	"NightWithGrandpa.Cutscene.PlayAnimNeedsAGameMode",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPlayAnimNeedsAGameModeTest::RunTest(const FString& Parameters)
{
	using namespace GNCutscenePlayAnimTestsPrivate;

	// THE PRECONDITION IS ASSERTED, NOT ASSUMED. The refusal below is only the
	// handler's if the asset itself loads; without this, a renamed .uasset
	// would make the test report a handler defect for a content change.
	UAnimSequence* const Anim = LoadObject<UAnimSequence>(nullptr,
		TEXT("/Game/GN_Character/GN_TurnHeadBack"));
	if (!TestNotNull(TEXT("the contract's PlayAnim asset, /Game/GN_Character/GN_TurnHeadBack, "
						  "loads as a UAnimSequence"), Anim))
	{
		return false;
	}
	AddInfo(FString::Printf(TEXT("precondition: '%s' loads, %.2f s"),
		*Anim->GetPathName(), Anim->GetPlayLength()));

	FScopedGameInstanceWorld Fixture;
	if (!TestNotNull(TEXT("a game world with a game instance exists, so ResolveWorld has an "
						  "answer"), Fixture.World))
	{
		return false;
	}
	if (!TestTrue(TEXT("and that world has NO authority game mode, which is the state under "
					   "test (a synthesized world cannot install one - World.h:3879-3889)"),
			Fixture.World->GetAuthGameMode() == nullptr))
	{
		return false;
	}

	FGNScopedLogCapture Log;

	TStrongObjectPtr<UGNCutsceneReceiver> Receiver(MakeReceiver());
	if (!TestNotNull(TEXT("a cutscene receiver can be constructed with no owner"), Receiver.Get()))
	{
		return false;
	}

	// CATCHES: the handler reporting success - or crashing - when it cannot
	// find the game mode that owns the night's threat. The asset load has
	// already succeeded, so this is the world half, not the content half.
	TestFalse(TEXT("PlayAnim with a real asset but no authority game mode is refused"),
		Receiver->HandleCutsceneEvent(TEXT("PlayAnim"), TEXT("GN_TurnHeadBack"), FString(),
			FString(), FString(), FString()));

	const FString Line = Log.WaitForLineContaining(TEXT("reason=no-game-mode"));
	if (Line.IsEmpty())
	{
		AddError(TEXT("no `reason=no-game-mode` line reached LogGNLog within 5 s - the missing "
					 "owner must be refused loudly (GNCutsceneReceiver.cpp:693-704). If the "
					 "captured log instead carries `reason=no-such-anim-asset`, the content "
					 "precondition above and the handler disagree"));
		return false;
	}
	TestTrue(FString::Printf(TEXT("the refusal names the action and the LineId (captured: '%s')"),
			*Line),
		Line.Contains(TEXT("action=PlayAnim")) && Line.Contains(TEXT("GN_TurnHeadBack")));
	AddInfo(FString::Printf(TEXT("captured: %s"), *Line));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
