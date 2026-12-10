#include "GNCutsceneEndpoint.h"

#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"   // WasInputKeyJustPressed, GetFirstPlayerController
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "UObject/UObjectGlobals.h"

#include "GNCutsceneReceiver.h"
#include "GNMenuSystem.h"
#include "GNAudioDirector.h"          // LogGNLog, declared at GNAudioDirector.h:126
#include "GrandpaNightGameMode.h"     // the cutscene -> staged-mark seam

// The three MovieScene includes are legal HERE and only here - see the header's
// closing note and GrandpaNight.Build.cs:44-47.
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "MovieSceneSequencePlayer.h"
#include "MovieSceneSequencePlaybackSettings.h"
#include "MovieScene.h"
#include "MovieSceneSequence.h"
#include "Tracks/MovieSceneEventTrack.h"
#include "Tracks/MovieSceneCameraCutTrack.h"
#include "Sections/MovieSceneEventTriggerSection.h"
#include "Sections/MovieSceneCameraCutSection.h"
#include "Channels/MovieSceneEventChannel.h"
#include "Channels/MovieSceneEvent.h"

namespace GNCutsceneEndpointPrivate
{
	static const TCHAR* CutsceneRoot = TEXT("/Game/GrandpaNight/Cutscenes/");

	// The six payload keys, as literals so a test can assert them and a reader
	// can grep them. Order matches FGNCutscenePayload.
	static const FName KeyAction(TEXT("Action"));
	static const FName KeyLineId(TEXT("LineId"));
	static const FName KeyCueId(TEXT("CueId"));
	static const FName KeyFlag(TEXT("Flag"));
	static const FName KeyValue(TEXT("Value"));
	static const FName KeyIntArg(TEXT("IntArg"));

	/** Case-insensitive key read, so "action" and "Action" both land. */
	static FString ReadKey(const TMap<FName, FMovieSceneEventPayloadVariable>& Map, const FName Key)
	{
		if (const FMovieSceneEventPayloadVariable* Found = Map.Find(Key))
		{
			return Found->Value;
		}
		// Deliberately NOT found-by-iteration. A receiver that guesses a key is a
		// receiver that hides a typo in a 1500-frame sequence
		// (GNCutsceneReceiver.cpp:300-302), and the map's own key set is the
		// contract - an unknown key is an empty string, which is what
		// HandleCutsceneEvent already documents for an unused key.
		return FString();
	}

	static ULevelSequence* AsSequence(UObject* Object)
	{
		return Cast<ULevelSequence>(Object);
	}

	/** The level's game mode, or null.
	 *
	 *  The staging seam lives there because the cutscene -> mark mapping is the
	 *  game mode's data (GrandpaNightGameMode.cpp, GrandpaNightStage), not the
	 *  endpoint's. A null here is a world with no auth game mode - a test
	 *  fixture or a teardown - and every call site treats it as "nothing to do"
	 *  rather than as an error. */
	static AGrandpaNightGameMode* GetNightGameMode(const UWorld* World)
	{
		return World ? World->GetAuthGameMode<AGrandpaNightGameMode>() : nullptr;
	}

	/** Every trigger section on the asset, in track order. */
	static void GatherTriggerSections(ULevelSequence* Sequence, TArray<const UMovieSceneEventTriggerSection*>& Out)
	{
		UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
		if (Scene == nullptr)
		{
			return;
		}
		// UMovieScene::GetTracks() at MovieScene.h:706.
		for (UMovieSceneTrack* const Track : Scene->GetTracks())
		{
			UMovieSceneEventTrack* const EventTrack = Cast<UMovieSceneEventTrack>(Track);
			if (EventTrack == nullptr)
			{
				continue;
			}
			// MovieSceneEventTrack.h:59 GetAllSections(). The cast to the TRIGGER
			// section is what these assets hold - MovieSceneEventTriggerSection.cpp:36-37
			// reads the same channel, and MovieSceneEventTrack.cpp:111-115 explains why
			// a trigger-only track never takes the legacy compile path.
			for (UMovieSceneSection* const Section : EventTrack->GetAllSections())
			{
				if (const UMovieSceneEventTriggerSection* const Trigger =
					Cast<UMovieSceneEventTriggerSection>(Section))
				{
					Out.Add(Trigger);
				}
			}
		}
	}

	/** Flattened (section, index) pairs so an event index is stable across sections. */
	static void GatherEventKeys(ULevelSequence* Sequence,
		TArray<TPair<const UMovieSceneEventTriggerSection*, int32>>& OutKeys)
	{
		TArray<const UMovieSceneEventTriggerSection*> Sections;
		GatherTriggerSections(Sequence, Sections);
		for (const UMovieSceneEventTriggerSection* const Section : Sections)
		{
			// MovieSceneEventTriggerSection.h:33 EventChannel, a
			// FMovieSceneEventChannel -> TMovieSceneChannelData<FMovieSceneEvent>
			// (MovieSceneEventChannel.h:25-49). TArrayView -> .Num()/.GetData(),
			// NOT .GetValues().
			const TArrayView<const FMovieSceneEvent> Events =
				Section->EventChannel.GetData().GetValues();
			for (int32 Index = 0; Index < Events.Num(); ++Index)
			{
				OutKeys.Emplace(Section, Index);
			}
		}
	}
}

// ===========================================================================
// Construction
// ===========================================================================

AGNCutsceneEndpoint::AGNCutsceneEndpoint()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	// The receiver is a SUBCOBJECT, never a placed component, so it cannot be
	// missing in one level and present in another. Its C++ default body is what
	// actually runs: OnCutsceneEvent is BlueprintNativeEvent
	// (GNCutsceneReceiver.h:138-140) with the dispatch at
	// GNCutsceneReceiver.cpp:287-291, so no Blueprint graph is required for the
	// payload to land.
	Receiver = CreateDefaultSubobject<UGNCutsceneReceiver>(TEXT("GNCutsceneReceiver"));
}

// ===========================================================================
// Statics
// ===========================================================================

FString AGNCutsceneEndpoint::CutscenePackagePath(FName CutsceneName)
{
	if (CutsceneName.IsNone())
	{
		return FString();
	}
	return FString::Printf(TEXT("%s%s"), GNCutsceneEndpointPrivate::CutsceneRoot, *CutsceneName.ToString());
}

FName AGNCutsceneEndpoint::CutsceneForLevel(const FString& CleanLevelName)
{
	// The three cutscenes are named after the three PHASES (CS_01_Gate /
	// CS_02_Factory / CS_03_Dawn), and their payload values confirm the mapping:
	// CS_02 carries GN_ChaseArmed, CS_03 carries GN_Dawn + GN_ScareArmed.
	if (CleanLevelName.Equals(TEXT("L_ParkNight"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_01_Gate"));
	}
	if (CleanLevelName.Equals(TEXT("L_FactoryNight"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_02_Factory"));
	}
	if (CleanLevelName.Equals(TEXT("L_HomeDawn"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_03_Dawn"));
	}
	// L_TowerNight deliberately has NO cutscene. Returning NAME_None here is the
	// honest answer; substituting the park cutscene would play a gate scene in
	// a water tower.
	return NAME_None;
}

int32 AGNCutsceneEndpoint::CountEventKeys(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(AsSequence(SequenceAsset), Keys);
	return Keys.Num();
}

	// ============================================================================================
	// THE CAMERA CUT TRACK IS NOT IN MovieScene->GetTracks(), AND THAT IS BY ENGINE DESIGN.
	// ============================================================================================
	// MEASURED on this engine, and it is the reason both counters below used to return 0 for
	// every cutscene in the project no matter how correctly the assets were authored.
	//
	// UMovieScene keeps the camera cut track in a DEDICATED FIELD, not in the root track list:
	//
	//   MovieScene.h:758          UMovieSceneTrack* GetCameraCutTrack() const;
	//   MovieScene.cpp:1357-1376  AddCameraCutTrack() assigns CameraCutTrack = NewObject<...>
	//                              and NEVER touches Tracks[]
	//   MovieScene.cpp:1379-1382  GetCameraCutTrack() { return CameraCutTrack; }
	//
	// and the scripting extension has to compensate for it, in two places, with Epic's own
	// comment naming the reason:
	//
	//   MovieSceneSequenceExtensions.cpp:141-143
	//       if (TrackType->IsChildOf(UMovieSceneCameraCutTrack::StaticClass()))
	//           return MovieScene->AddCameraCutTrack(TrackType);      // dedicated field
	//       else
	//           return MovieScene->AddTrack(TrackType);                // root Tracks[]
	//
	//   MovieSceneSequenceExtensions.cpp:62-65   (GetTracks)
	//       Tracks = MovieScene->GetTracks();
	//       if (UMovieSceneTrack* CameraCutTrack = MovieScene->GetCameraCutTrack())
	//           Tracks.Add(CameraCutTrack);
	//
	//   MovieSceneSequenceExtensions.cpp:87-92   (FindTracksByType)
	//       // Have to check camera cut tracks separately since they're not in the root tracks
	//       // array (why?)
	//
	// So a sequence whose ONLY cut track was authored through seq.add_track(...) -- which is
	// the route author_cutscenes.py uses, and the route the Sequencer UI itself uses -- has
	// GetTracks().Num() == 1 (the event track) and no camera cut track anywhere in it.
	//
	// ⛔ AND THIS IS THE THIRD WRONG EXPLANATION THIS FILE HAS ALREADY REFUTED, which is worth
	// recording because the first two were also plausible and also wrong:
	//   1. "a byte scan finds the track"            -- false, the name table retains every name
	//   2. "it is a MASTER track, that is why GetTracks() misses it"  -- the reasoning was
	//      RIGHT and the dismissal was wrong: GNCutsceneEndpointTests.cpp:171-175 rejected it
	//      because UMovieScene::GetMasterTracks does not exist in 5.8 (the field is
	//      MasterTracks_DEPRECATED, MovieScene.h:1424). The track is not a master track at
	//      all -- it is a sibling of the root list, in its own field.
	//   3. this one: a dedicated field, with GetCameraCutTrack() as the only accessor.
	//
	// WHY IT MATTERS BEYOND THE TEST: both counters are UFUNCTION(BlueprintPure), so any
	// Blueprint asking "does this cutscene have a view target?" was told 0 for all three
	// assets. A counter that cannot see the thing it counts is worse than no counter.
	//
	// The double-count guard is not paranoia: AddCameraCutTrack() never puts the track in
	// Tracks[], but an asset IMPORTED from FBX or Alembic can carry a legacy camera cut track
	// in the root list instead, and counting both would report 2 cuts where there is 1.
	//
	// File scope rather than inside GNCutsceneEndpointPrivate, because the namespace is already
	// closed above this point (the two counters below are AGNCutsceneEndpoint members and open
	// with `using namespace`). An earlier version of this edit closed the namespace a second
	// time here and did not compile.
static void GatherCameraCutTracks(const UMovieScene* Scene,
	TArray<const UMovieSceneCameraCutTrack*>& Out)
{
	if (Scene == nullptr)
	{
		return;
	}
	for (UMovieSceneTrack* const Track : Scene->GetTracks())
	{
		if (const UMovieSceneCameraCutTrack* const Cut = Cast<UMovieSceneCameraCutTrack>(Track))
		{
			Out.Add(Cut);
		}
	}
	// The dedicated field. Added only when it is not already in the root list.
	if (const UMovieSceneCameraCutTrack* const Dedicated =
			Cast<UMovieSceneCameraCutTrack>(Scene->GetCameraCutTrack()))
	{
		Out.AddUnique(Dedicated);
	}
}

int32 AGNCutsceneEndpoint::CountCameraCutSections(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
	if (Scene == nullptr)
	{
		return 0;
	}
	TArray<const UMovieSceneCameraCutTrack*> CutTracks;
	GatherCameraCutTracks(Scene, CutTracks);
	int32 Count = 0;
	for (const UMovieSceneCameraCutTrack* const CutTrack : CutTracks)
	{
		if (CutTrack != nullptr)
		{
			// GetAllSections(), NOT GetSections() - the latter does not exist.
			// Pure-virtual at MovieSceneTrack.h:539, overridden at
			// MovieSceneCameraCutTrack.h:54.
			Count += CutTrack->GetAllSections().Num();
		}
	}
	return Count;
}

int32 AGNCutsceneEndpoint::CountBoundCameraCuts(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
	if (Scene == nullptr)
	{
		return 0;
	}
	TArray<const UMovieSceneCameraCutTrack*> CutTracks;
	GatherCameraCutTracks(Scene, CutTracks);
	int32 Count = 0;
	for (const UMovieSceneCameraCutTrack* const CutTrack : CutTracks)
	{
		if (CutTrack == nullptr)
		{
			continue;
		}
		for (UMovieSceneSection* const Section : CutTrack->GetAllSections())
		{
			// GetCameraBindingID is public BlueprintPure at
			// MovieSceneCameraCutSection.h:41-45, so this needs no world.
			if (const UMovieSceneCameraCutSection* const Cut =
					Cast<UMovieSceneCameraCutSection>(Section))
			{
				if (Cut->GetCameraBindingID().IsValid())
				{
					++Count;
				}
			}
		}
	}
	return Count;
}

int32 AGNCutsceneEndpoint::CountEngineBoundEvents(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(AsSequence(SequenceAsset), Keys);

	int32 Count = 0;
	for (const auto& Pair : Keys)
	{
		// MovieSceneEvent.h:56-57 - a plain UPROPERTY, NOT editor-only, and
		// null in all three shipped assets. This is the counter that tells Phase B
		// whether binding the endpoints actually took.
		if (Pair.Key->EventChannel.GetData().GetValues()[Pair.Value].Ptrs.Function != nullptr)
		{
			++Count;
		}
	}
	return Count;
}

bool AGNCutsceneEndpoint::DescribeEventPayload(UObject* SequenceAsset, int32 EventIndex,
	FGNCutscenePayload& OutPayload, FString& OutRefusal)
{
	using namespace GNCutsceneEndpointPrivate;
	OutPayload = FGNCutscenePayload();
	OutRefusal.Reset();

	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	if (Sequence == nullptr)
	{
		OutRefusal = TEXT("not-a-level-sequence");
		return false;
	}

	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(Sequence, Keys);
	if (!Keys.IsValidIndex(EventIndex))
	{
		OutRefusal = FString::Printf(TEXT("event-index-out-of-range index=%d keys=%d"),
			EventIndex, Keys.Num());
		return false;
	}

#if WITH_EDITORONLY_DATA
	// PayloadVariables is WITH_EDITORONLY_DATA (MovieSceneEvent.h:80-84). In a
	// cooked build this whole block vanishes and the call says so - which is the
	// entire point: a cutscene that cannot speak must SAY it cannot speak.
	const TArrayView<const FMovieSceneEvent> Events =
		Keys[EventIndex].Key->EventChannel.GetData().GetValues();
	const TMap<FName, FMovieSceneEventPayloadVariable>& Map =
		Events[Keys[EventIndex].Value].PayloadVariables;

	// ObjectValue (MovieSceneEvent.h:37-39) is deliberately ignored: it is a bare
	// UPROPERTY with no reflection specifiers and is unreachable from any
	// authoring script. See GNCutsceneReceiver.h:83-93.
	OutPayload.Action = ReadKey(Map, KeyAction);
	OutPayload.LineId = ReadKey(Map, KeyLineId);
	OutPayload.CueId = ReadKey(Map, KeyCueId);
	OutPayload.Flag = ReadKey(Map, KeyFlag);
	OutPayload.Value = ReadKey(Map, KeyValue);
	OutPayload.IntArg = ReadKey(Map, KeyIntArg);
	return true;
#else
	(void)Keys;
	OutRefusal = TEXT("payloads-are-editor-only-data");
	return false;
#endif
}

// ===========================================================================
// The cooked-form script table
// ===========================================================================

FString AGNCutsceneEndpoint::ScriptTablePath(FName CutsceneName)
{
	if (CutsceneName.IsNone())
	{
		return FString();
	}
	// ProjectDir(), not a pak path: the directory is staged as UFS
	// (Config/DefaultGame.ini, DirectoriesToAlwaysStageAsUFS), so the pak is mounted at the
	// project root and an ordinary read finds the file in both a loose stage and an archive.
	// UGNVoiceSubsystem resolves its loose WAVs the same way.
	return FPaths::Combine(FPaths::ProjectDir(), TEXT("CutsceneScripts"),
		FString::Printf(TEXT("%s.json"), *CutsceneName.ToString()));
}

int32 AGNCutsceneEndpoint::LoadScriptTable(FName CutsceneName,
	TArray<FGNCutsceneScriptEvent>& OutEvents, FString& OutRefusal)
{
	OutEvents.Reset();
	OutRefusal.Reset();

	const FString File = ScriptTablePath(CutsceneName);
	if (File.IsEmpty())
	{
		OutRefusal = TEXT("script-table-name-none");
		return 0;
	}

	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *File))
	{
		OutRefusal = FString::Printf(TEXT("script-table-missing path='%s'"), *File);
		return 0;
	}

	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		OutRefusal = FString::Printf(TEXT("script-table-malformed path='%s'"), *File);
		return 0;
	}

	const TArray<TSharedPtr<FJsonValue>>* Events = nullptr;
	if (!Root->TryGetArrayField(TEXT("events"), Events) || Events == nullptr)
	{
		OutRefusal = FString::Printf(TEXT("script-table-malformed path='%s' field=events"), *File);
		return 0;
	}

	// ⛔ A DROPPED ROW IS A REFUSAL, NOT A SHRUNKEN TABLE (RV12-F5). Both skips below
	// used to `continue` silently, and only a fully EMPTY result was reported. A stale
	// or hand-edited table whose GN_InputFree row (CS_01_Gate index 2) lost its
	// time_seconds loaded with 6 rows, played every other beat, and left the player
	// input-locked for the rest of the night - with nothing in the log saying so,
	// because ScriptTableEventCount simply read 6 and the cutscene reached FINISHED.
	int32 DroppedRows = 0;
	for (const TSharedPtr<FJsonValue>& Value : *Events)
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		if (!Value.IsValid() || !Value->TryGetObject(Object) || Object == nullptr)
		{
			++DroppedRows;
			continue;
		}

		FGNCutsceneScriptEvent Event;
		// Numbers first: a key with no time can never fire, so it is worse than absent.
		if (!(*Object)->TryGetNumberField(TEXT("index"), Event.Index) ||
			!(*Object)->TryGetNumberField(TEXT("time_seconds"), Event.TimeSeconds))
		{
			++DroppedRows;
			continue;
		}
		// Optional, and only for diffing the table against the asset.
		(*Object)->TryGetNumberField(TEXT("frame"), Event.Frame);

		// The six strings are FLAT in the row, not nested, so a key the author never set is
		// visibly missing in the file instead of hiding inside an empty object. A missing key
		// stays an empty string, which is the receiver's own encoding for "this beat does not
		// use that key" (GNCutsceneReceiver.h:103-105) - never guessed (see ReadKey).
		(*Object)->TryGetStringField(TEXT("Action"), Event.Payload.Action);
		(*Object)->TryGetStringField(TEXT("LineId"), Event.Payload.LineId);
		(*Object)->TryGetStringField(TEXT("CueId"), Event.Payload.CueId);
		(*Object)->TryGetStringField(TEXT("Flag"), Event.Payload.Flag);
		(*Object)->TryGetStringField(TEXT("Value"), Event.Payload.Value);
		(*Object)->TryGetStringField(TEXT("IntArg"), Event.Payload.IntArg);

		OutEvents.Add(Event);
	}

	if (DroppedRows > 0)
	{
		// The partial table is NOT handed back: a caller that ignored the zero would
		// otherwise dispatch a beat pattern the author never wrote.
		OutRefusal = FString::Printf(
			TEXT("script-table-row-dropped dropped=%d parsed=%d path='%s' — every row must carry a numeric index and time_seconds"),
			DroppedRows, OutEvents.Num(), *File);
		OutEvents.Reset();
		return 0;
	}

	if (OutEvents.Num() == 0)
	{
		OutRefusal = FString::Printf(TEXT("script-table-empty path='%s'"), *File);
		return 0;
	}

	// The table declares its own row count (`event_keys`, written and read back by
	// _staging/build/bake_cutscene_scripts.py), and until 2026-12-06 nothing read it.
	// A mismatch means the rows and the metadata came from different generations of
	// the file, so the table cannot be trusted to be complete.
	int32 DeclaredEventKeys = INDEX_NONE;
	if (Root->TryGetNumberField(TEXT("event_keys"), DeclaredEventKeys)
		&& DeclaredEventKeys != OutEvents.Num())
	{
		OutRefusal = FString::Printf(
			TEXT("script-table-count-mismatch declared=%d parsed=%d path='%s'"),
			DeclaredEventKeys, OutEvents.Num(), *File);
		OutEvents.Reset();
		return 0;
	}

	return OutEvents.Num();
}

// ===========================================================================
// Lifecycle
// ===========================================================================

void AGNCutsceneEndpoint::BeginPlay()
{
	Super::BeginPlay();

	// Resolve the level's own cutscene ONCE, here, and log it - including the
	// refusal when the level has none. A level with no cutscene is a normal case
	// (L_TowerNight) and must not be an error, but it must also not be silence.
	const FString ThisLevel = UGameplayStatics::GetCurrentLevelName(this, true);
	const FString Clean = FPaths::GetCleanFilename(ThisLevel);
	PendingCueName = CutsceneForLevel(Clean);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint BEGIN level=%s cue=%s mirror=%d auto=%d receiver=%s"),
		*Clean,
		PendingCueName.IsNone() ? TEXT("<none>") : *PendingCueName.ToString(),
		bMirrorEventPayloads ? 1 : 0,
		bAutoCueOnMenuClose ? 1 : 0,
		Receiver ? *Receiver->GetName() : TEXT("None"));
}

void AGNCutsceneEndpoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// THE CUE, deferred to the first tick after the front end closes.
	//
	// BeginPlay spawns the night (GrandpaNightGameMode.cpp:229-248) and opens the
	// menu OVER it (:247, :355). A cutscene must not play behind the menu, so the
	// cue waits for UGNMenuSystem::IsMenuOpen() to go false - which is exactly the
	// player having pressed Play (GNMenuSystem.cpp:642-648).
	//
	// This lives here rather than in GNMenuSystem::ConfirmPlay for a hard reason:
	// GNMenuSystem.cpp is modified in the working tree and belongs to another
	// lane, and the wave brief makes file ownership absolute. Waiting on
	// IsMenuOpen() gets the same product behaviour by touching no shared file -
	// and the endpoint already ticks for the mirror, so it costs nothing.
	if (!bAutoCueDone && bAutoCueOnMenuClose)
	{
		if (PendingCueName.IsNone())
		{
			bAutoCueDone = true;
			UE_LOG(LogGNLog, Verbose,
				TEXT("[GNLog] cutscene endpoint auto-cue skipped level-no-cutscene"));
			return;
		}

		const UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
		const UGNMenuSystem* const Menu = GameInstance
			? GameInstance->GetSubsystem<UGNMenuSystem>()
			: nullptr;

		if (Menu != nullptr && Menu->IsMenuOpen())
		{
			return; // still the front end; try next tick
		}

		bAutoCueDone = true;
		PlayCutsceneByName(PendingCueName);
	}

	if (!bPlaying)
	{
		return;
	}

	// THE EXPLICIT SKIP'S INPUT PATH. Polled BEFORE the mirror so a keypress is
	// honoured on the frame it arrives rather than after one more event window.
	// The grace is measured on the WORLD clock (see PlaybackStartWorldSeconds):
	// the same Enter that activated the focused PLAY row can still be "just
	// pressed" on the tick the auto-cue starts the cutscene, and the sequence
	// clock is not a substitute because it can sit at zero.
	const UWorld* const TickWorld = GetWorld();
	const double SecondsSinceStart = TickWorld
		? TickWorld->GetTimeSeconds() - PlaybackStartWorldSeconds
		: 0.0;
	if (IsSkipInputLive(SecondsSinceStart) && IsSkipKeyJustPressed())
	{
		SkipCutscene();
		return;
	}

	ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer);
	if (Player == nullptr)
	{
		// Cannot happen through PlayCutsceneByName, which refuses without a player
		// (:see the no-sequence-player reason). Checked anyway because a null here
		// would otherwise be an endless tick with no log.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=lost-player cutscene='%s'"),
			*ActiveCutsceneName.ToString());
		bPlaying = false;
		return;
	}

	// FQualifiedFrameTime::AsSeconds() returns DOUBLE, not float
	// (Core/Public/Misc/QualifiedFrameTime.h:43-46). GetCurrentTime is
	// MovieSceneSequencePlayer.h:236-237.
	const double Now = Player->GetCurrentTime().AsSeconds();
	if (Now > MirroredUpToSeconds)
	{
		MirroredEventCount += MirrorEventsInWindow(MirroredUpToSeconds, Now);
		MirroredUpToSeconds = Now;
	}

	// Completion by POLL, never by blocking on the movie player.
	if (!Player->IsPlaying())   // MovieSceneSequencePlayer.h:363-364
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene endpoint FINISHED cutscene='%s' mirrored_events=%d engine_bound=%d"),
			*ActiveCutsceneName.ToString(), MirroredEventCount, EngineBoundEventCount);
		bPlaying = false;
		// A naturally finished cutscene has no further use for its sequence actor, and
		// leaving it alive is what made the next playback's actor a second one (RV12-F6).
		DestroySequenceActor();
		// And the antagonist is released with it: the hold exists for the cut and
		// must not outlive it by even one frame.
		if (AGrandpaNightGameMode* const GM = GNCutsceneEndpointPrivate::GetNightGameMode(GetWorld()))
		{
			GM->ReleaseStagedThreat();
		}
	}
}

void AGNCutsceneEndpoint::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// The staged hold is released unconditionally HERE, not only when bPlaying:
	// level teardown is exactly the edge where a leaked hold would follow the
	// antagonist into whatever world he lands in next. The call is idempotent.
	if (AGrandpaNightGameMode* const GM = GNCutsceneEndpointPrivate::GetNightGameMode(GetWorld()))
	{
		GM->ReleaseStagedThreat();
	}

	// The receiver releases its own input lock on EndPlay
	// (GNCutsceneReceiver.h:200-206, GNCutsceneReceiver.cpp:273), which is why a
	// cutscene cannot leave the next level's player unable to move. Nothing to do
	// beyond stopping playback so a level transition is not a half-played cutscene.
	if (bPlaying)
	{
		if (ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer))
		{
			Player->Stop();
		}
		bPlaying = false;
	}
	Super::EndPlay(EndPlayReason);
}

// ===========================================================================
// Public API
// ===========================================================================

bool AGNCutsceneEndpoint::PlayCutsceneByName(FName CutsceneName)
{
	LastRefusalReason.Reset();

	// Every refusal below sets LastRefusalReason AND logs a Warning. A caller can
	// therefore never confuse "started" with "did nothing" - which is the defect
	// class this lane exists to remove (see AGENTS.md 4.1: a passing assertion is a
	// claim about a field; a render is the only claim about the screen).

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		LastRefusalReason = TEXT("no-world");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-world cutscene='%s'"),
			*CutsceneName.ToString());
		return false;
	}
	if (World->bIsTearingDown)
	{
		// Same predicate the project already reads: PlayCutscene refuses on it at
		// GNShotDirector.cpp:142 and the GameMode folds null into it at
		// GrandpaNightGameMode.cpp:1804-1805.
		LastRefusalReason = TEXT("world-tearing-down");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=world-tearing-down cutscene='%s'"),
			*CutsceneName.ToString());
		return false;
	}
	if (CutsceneName.IsNone())
	{
		LastRefusalReason = TEXT("name-none");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=name-none"));
		return false;
	}

	const FString Path = CutscenePackagePath(CutsceneName);

	// LoadObject<ULevelSequence> needs no world, so a test can inspect an asset
	// without a PIE session - which is the whole reason the statics above exist.
	ULevelSequence* const Sequence = LoadObject<ULevelSequence>(nullptr, *Path);
	if (Sequence == nullptr)
	{
		LastRefusalReason = TEXT("no-such-asset");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-such-asset cutscene='%s' path='%s'"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	// A live cutscene first, so the live-mirrored window cannot leak into the new
	// one. MirroredUpToSeconds is reset below for exactly that reason.
	if (bPlaying)
	{
		StopCutscene();
	}

	// ⛔ THE NAME IS ASSIGNED HERE, BEFORE ANY PLAN LINE (RV12-F4). LogPlaybackPlan
	// used to run before the assignment, so the PLAN line named the previous cutscene
	// on a replay and 'None' on the first play. A real PIE receipt reads
	// `PLAN cutscene='None' path='.../CS_01_Gate'` (_staging/testrun_w98b_nullrhi.log:4113).
	// Everything below this point either starts THIS cutscene or refuses after the
	// previous one has already been stopped, so no other playback's identity can be
	// overwritten by a refusal.
	ActiveCutsceneName = CutsceneName;

	FMovieSceneSequencePlaybackSettings Settings;
	// bAutoPlay is a uint32 : 1 at MovieSceneSequencePlaybackSettings.h:69-70.
	// There is NO AutoPlayMethod on this struct in 5.8 - do not write one.
	Settings.bAutoPlay = false;
	// ⛔ ForceRestoreState is EMovieSceneCompletionModeOverride
	// (MovieSceneSequencePlaybackSettings.h:41), and the field is
	// FinishCompletionStateOverride (:117). It is NOT "RestoreState" and there is
	// NO EMovieSceneStateRestoreMode on this build - my first draft named both and
	// neither would have compiled.
	Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;

	// LevelSequencePlayer.h:105-106 - the ENGINE spawns the ALevelSequenceActor
	// and hands it back through OutActor. Nothing else in this module spawns it.
	ALevelSequenceActor* OutActor = nullptr;
	ULevelSequencePlayer* const Player =
		ULevelSequencePlayer::CreateLevelSequencePlayer(World, Sequence, Settings, OutActor);

	if (Player == nullptr || OutActor == nullptr)
	{
		LastRefusalReason = TEXT("create-player-failed");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=create-player-failed cutscene='%s' path='%s'"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	SequenceActor = OutActor;
	SequencePlayer = Player;

	// Stamp the sequence name onto the receiver so every refusal it logs names
	// the sequence (GNCutsceneReceiver.h:179-185), and hand it the player so it
	// can read the live frame (GNCutsceneReceiver.h:186-198, :215-221).
	if (UGNCutsceneReceiver* const CutsceneReceiver = Cast<UGNCutsceneReceiver>(Receiver))
	{
		CutsceneReceiver->ActiveSequence = CutsceneName;
		CutsceneReceiver->SequencePlayer = Player;
	}

	const int32 EventKeys = CountEventKeys(Sequence);
	EngineBoundEventCount = CountEngineBoundEvents(Sequence);

	if (EventKeys == 0)
	{
		// Refused rather than played: a sequence with no event keys is a camera
		// cut with no script, and starting it would report success for a cutscene
		// that can never speak a line.
		LastRefusalReason = TEXT("no-event-track");
		Player->Stop();
		DestroySequenceActor();
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-event-track cutscene='%s' path='%s' (a cut with no script would report success and never speak)"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	if (!bMirrorEventPayloads && EngineBoundEventCount == 0)
	{
		// The dangerous no-op: mirroring off with nothing bound. Every payload in
		// the sequence would be silently discarded and the cutscene would play to
		// an unvoiced room. Refused, loudly.
		LastRefusalReason = TEXT("no-payload-route");
		Player->Stop();
		DestroySequenceActor();
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-payload-route cutscene='%s' event_keys=%d engine_bound=0 mirror=0"),
			*CutsceneName.ToString(), EventKeys);
		return false;
	}

	// ---- THE COOKED ROUTE -------------------------------------------------------
	//
	// ⛔ THIS IS THE PACKAGED-BETA DEFECT, AND IT IS NOT A LOG LINE.
	// PayloadVariables lives inside `#if WITH_EDITORONLY_DATA` (MovieSceneEvent.h:80-84,
	// measured 2026-10-26). A cook therefore keeps the TIMES and strips every STRING, and
	// the packaged beta refused in its own words:
	//
	//   _staging/w45_devpost.log:1868
	//   [GNLog] cutscene endpoint REFUSED reason=payloads-editor-only-data cutscene='CS_01_Gate' event_keys=7 engine_bound=0
	//
	// The player-visible consequence was no intro voice line and no subtitle in the shipped
	// build, while the editor mirrored six events per cutscene. The table below is generated
	// FROM this same sequence (_staging/build/bake_cutscene_scripts.py), so the asset stays
	// the single source of truth and the runtime never invents a beat. It is read ONLY when
	// the sequence cannot speak for itself, so the two routes can never both fire.
	ScriptEvents.Reset();
	bUseScriptTable = false;
	ScriptTableEventCount = 0;

	if (EngineBoundEventCount == 0 && bMirrorEventPayloads)
	{
		bool bTableMayDrive = bPreferScriptTable;
#if !WITH_EDITORONLY_DATA
		// No payload map exists in a cooked build, so the table is the ONLY route left.
		// This is not an override of an explicit setting: bPreferScriptTable exists for
		// the editor, where there are two working routes to choose between.
		bTableMayDrive = true;
#endif
		if (bTableMayDrive)
		{
			FString TableRefusal;
			const int32 TableCount = LoadScriptTable(CutsceneName, ScriptEvents, TableRefusal);
			ScriptTableEventCount = TableCount;

			// ⛔ THE TABLE IS BAKED FROM THIS ASSET, so a count that differs means it was
			// baked from a DIFFERENT version of it - and a stale table plays the wrong beat
			// pattern with no warning of its own (RV12-F5). The declared `event_keys`
			// check inside LoadScriptTable catches a self-inconsistent file; this one
			// catches a self-consistent file baked from another asset. Handled exactly
			// like an unusable table: the editor falls through to the authored payload
			// map, a cooked build refuses rather than play it.
			if (TableCount > 0 && TableCount != EventKeys)
			{
				TableRefusal = FString::Printf(
					TEXT("script-table-asset-mismatch table_events=%d asset_event_keys=%d"),
					TableCount, EventKeys);
				ScriptTableEventCount = 0;
				ScriptEvents.Reset();
			}

			if (ScriptTableEventCount > 0)
			{
				bUseScriptTable = true;
				UE_LOG(LogGNLog, Log,
					TEXT("[GNLog] cutscene endpoint PLAN cutscene='%s' path='%s' event_keys=%d engine_bound=0 driver=script-table table_events=%d table='%s'"),
					*CutsceneName.ToString(), *Path, EventKeys, ScriptTableEventCount,
					*ScriptTablePath(CutsceneName));
			}
			else
			{
				// Name BOTH halves: the payload map is unavailable and the file that should
				// stand in for it is unusable, with the reason and the path that was tried.
				LastRefusalReason = FString::Printf(
					TEXT("payloads-editor-only-data; %s"), *TableRefusal);
#if WITH_EDITORONLY_DATA
				// An editor build that explicitly asked for the table still has the authored
				// payload map, so a missing table must not break PIE. Loud, then fall through.
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] cutscene endpoint script table unavailable cutscene='%s' reason='%s' - falling back to the sequence's own payload map"),
					*CutsceneName.ToString(), *TableRefusal);
#else
				Player->Stop();
				DestroySequenceActor();
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] cutscene endpoint REFUSED reason=payloads-editor-only-data cutscene='%s' event_keys=%d engine_bound=0 table_reason='%s'"),
					*CutsceneName.ToString(), EventKeys, *TableRefusal);
				return false;
#endif
			}
		}
	}

	if (!bUseScriptTable)
	{
		LogPlaybackPlan(Path, EventKeys, EngineBoundEventCount);
	}

	MirroredEventCount = 0;
	MirroredUpToSeconds = FirstWindowOpenBoundSeconds;

	// MovieSceneSequencePlayer.h:192-193. The camera cut track evaluates from
	// here, which is the FIRST thing that has ever made it evaluate.
	Player->Play();

	// ⛔ Play() IS VOID AND CAN EARLY-RETURN WITHOUT STARTING (RV12-F7). PlayInternal
	// returns before Status becomes Playing when an observer cannot observe the
	// sequence or a latent action is queued (MovieSceneSequencePlayer.cpp:311-322), and
	// IsPlaying() is exactly `Status == Playing` (:764-767). Without this check the
	// endpoint reported success - bPlaying=true, `return true` - for a cutscene that
	// never started, which is the one thing its contract forbids
	// (GNCutsceneEndpoint.h: "It never returns true for a cutscene that did not start").
	if (!Player->IsPlaying())
	{
		LastRefusalReason = TEXT("play-did-not-start");
		DestroySequenceActor();
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=play-did-not-start cutscene='%s' path='%s' (Play() returned with the player not Playing)"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	// Containment (CS_03_Dawn): the pose must settle on the cut's first frame -
	// the same tick the camera-cut track first evaluates - so the stage is
	// applied here, after playback is CONFIRMED and before bPlaying is set. The
	// game mode owns the scope: it stages CS_03_Dawn only and logs applied=0
	// reason=not-scoped for every other cutscene.
	if (AGrandpaNightGameMode* const GM = GNCutsceneEndpointPrivate::GetNightGameMode(GetWorld()))
	{
		GM->StageThreatForCutscene(CutsceneName);
	}

	// The skip grace starts when playback was CONFIRMED, not when it was
	// requested - a refused play must not arm a skip for the next one.
	PlaybackStartWorldSeconds = World->GetTimeSeconds();
	bPlaying = true;
	return true;
}

bool AGNCutsceneEndpoint::StopCutscene()
{
	// Containment first, and ABOVE the bPlaying early-out: a hold that only
	// released while "playing" would leak wherever playback stopped some other
	// way. The game mode's release is idempotent, so the extra call on a
	// non-playing endpoint costs one log line and changes nothing.
	if (AGrandpaNightGameMode* const GM = GNCutsceneEndpointPrivate::GetNightGameMode(GetWorld()))
	{
		GM->ReleaseStagedThreat();
	}

	if (!bPlaying)
	{
		return false;
	}
	if (ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer))
	{
		Player->Stop();
	}
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint STOPPED cutscene='%s' mirrored_events=%d"),
		*ActiveCutsceneName.ToString(), MirroredEventCount);
	// ⛔ Stop() does not remove the engine-spawned actor; Destroy() does. Without this,
	// every replay (PlayCutsceneByName stops the live one first) leaked one
	// ALevelSequenceActor into the level until unload (RV12-F6).
	DestroySequenceActor();
	bPlaying = false;
	return true;
}

FKey AGNCutsceneEndpoint::SkipKey()
{
	// Enter, and the header states why: unbound in the pawn's mapping context
	// (GNCharacter.cpp:288-344), so the skip cannot double as a gameplay verb.
	return EKeys::Enter;
}

bool AGNCutsceneEndpoint::IsSkipInputLive(double SecondsSincePlaybackStart)
{
	// >=, so the exact boundary is live and a test can pin one side of it. A
	// negative value (teardown, a stale clock) is not live.
	return SecondsSincePlaybackStart >= static_cast<double>(SkipInputGraceSeconds);
}

bool AGNCutsceneEndpoint::IsSkipKeyJustPressed() const
{
	// The FIRST local controller: this is a single-player game, and the receiver
	// locks move/look on the same one (GNCutsceneReceiver.cpp:697-718).
	const UWorld* const World = GetWorld();
	const APlayerController* const PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC != nullptr && PC->WasInputKeyJustPressed(SkipKey());
}

bool AGNCutsceneEndpoint::SkipCutscene()
{
	// Refused, not silent: a caller that asked to skip nothing gets an answer
	// and a line a log can show. Verbose because a player holding Enter after a
	// cutscene has already ended would otherwise write a Warning every frame.
	if (!bPlaying)
	{
		UE_LOG(LogGNLog, Verbose,
			TEXT("[GNLog] cutscene endpoint SKIP skipped=0 reason=not-playing"));
		return false;
	}

	// MEASURE BEFORE STOPPING. Player->Stop() resets the sequence clock, so a
	// skip line that read the time afterwards would report 0.000 for every skip.
	double AtSeconds = 0.0;
	if (const ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer))
	{
		AtSeconds = Player->GetCurrentTime().AsSeconds();
	}
	const int32 MirroredBefore = MirroredEventCount;

	// THE INPUT LOCK FIRST, through the receiver's own idempotent path. This is
	// the call the authored GN_InputFree key reaches; without it a skip before
	// the last key leaves SetIgnoreMoveInput/SetIgnoreLookInput stacked and the
	// player cannot move for the rest of the night - the soft-lock this method's
	// contract exists to make impossible. The guard in SetPlayerInputLocked makes
	// the already-free case a no-op.
	int32 InputLockedAfter = -1;   // -1 = no receiver, so nothing to report
	if (UGNCutsceneReceiver* const CutsceneReceiver = Cast<UGNCutsceneReceiver>(Receiver))
	{
		CutsceneReceiver->SetPlayerInputLocked(false);
		InputLockedAfter = CutsceneReceiver->IsPlayerInputLocked() ? 1 : 0;
	}

	// THE ENDPOINT'S OWN FINISH PATH, in one call. StopCutscene() releases the
	// staged hold (the CS_03 containment must not outlive the cut), stops the
	// player, destroys the engine-spawned ALevelSequenceActor and clears
	// bPlaying - the same four things the natural FINISHED branch does in Tick.
	const bool bStopped = StopCutscene();

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint SKIPPED cutscene='%s' at=%.3fs mirrored_events=%d input_locked_after=%d stopped=%d key=%s"),
		*ActiveCutsceneName.ToString(), AtSeconds, MirroredBefore,
		InputLockedAfter, bStopped ? 1 : 0, *SkipKey().ToString());

	if (bStopped)
	{
		++SkipCount;
	}
	return bStopped;
}

void AGNCutsceneEndpoint::LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const
{
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint PLAN cutscene='%s' path='%s' event_keys=%d engine_bound=%d driver=%s mirror=%d"),
		*ActiveCutsceneName.ToString(), *Path, EventKeys, EngineBound,
		EngineBound > 0 ? (bMirrorEventPayloads ? TEXT("mixed") : TEXT("engine")) : TEXT("cxx-mirror"),
		bMirrorEventPayloads ? 1 : 0);
}

void AGNCutsceneEndpoint::DestroySequenceActor()
{
	// CreateLevelSequencePlayer spawns an ALevelSequenceActor with RF_Transient
	// (LevelSequencePlayer.cpp:64-85) and hands it to the endpoint; ULevelSequencePlayer
	// ::Stop only stops playback and leaves the actor in the level. Destroy() is the call
	// that removes it, and the pointers are cleared so nothing later reads a pending-kill
	// actor. Called from every refusal that got as far as creating a player, from
	// StopCutscene, from the natural-FINISHED path in Tick, and from the Play()-failed
	// path - which together cover every lifecycle exit (RV12-F6).
	if (AActor* const Actor = Cast<AActor>(SequenceActor))
	{
		Actor->Destroy();
	}
	SequenceActor = nullptr;
	SequencePlayer = nullptr;
}

// ===========================================================================
// The mirror
// ===========================================================================

bool AGNCutsceneEndpoint::KeyFallsInMirrorWindow(double FromSeconds, double ToSeconds,
	double KeySeconds)
{
	// (From, To] and nothing else. Deliberately not `>= From`: Tick hands the next
	// window the previous window's `To` as its `From` (:608), so consecutive
	// windows SHARE an endpoint and a key sitting exactly on it would be admitted
	// twice - a doubled voice line. Deliberately not `> To` either, for the
	// mirrored reason: a key at To belongs to the window that just closed.
	//
	// An inverted or empty window admits nothing, which is what makes the seed
	// change to FirstWindowOpenBoundSeconds safe rather than a widening.
	return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;
}

int32 AGNCutsceneEndpoint::MirrorEventsInWindow(double FromSeconds, double ToSeconds)
{
	using namespace GNCutsceneEndpointPrivate;

	// THE COOKED ROUTE'S MIRROR. Dispatches the JSON table's events in the same half-open
	// window the sequence mirror uses, so the once-per-playthrough guarantee is the same
	// expression and not a second implementation of it. Deliberately BEFORE the asset walk:
	// a cooked build has no payload map to walk, and the table needs no asset at all.
	if (bUseScriptTable)
	{
		UGNCutsceneReceiver* const TableReceiver = Cast<UGNCutsceneReceiver>(Receiver);
		if (TableReceiver == nullptr)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene REFUSED at cutscene='%s' reason=no-receiver (script table payloads have nowhere to go)"),
				*ActiveCutsceneName.ToString());
			return 0;
		}

		int32 TableFired = 0;
		for (const FGNCutsceneScriptEvent& Event : ScriptEvents)
		{
			if (!KeyFallsInMirrorWindow(FromSeconds, ToSeconds, Event.TimeSeconds))
			{
				continue;
			}

			const bool bHandled = TableReceiver->HandleCutsceneEvent(
				Event.Payload.Action, Event.Payload.LineId, Event.Payload.CueId,
				Event.Payload.Flag, Event.Payload.Value, Event.Payload.IntArg);

			++TableFired;
			// Two calls, not a ternary, for the reason recorded in the sequence mirror below:
			// UE_LOG's verbosity argument is consumed by the macro.
			if (bHandled)
			{
				UE_LOG(LogGNLog, Log,
					TEXT("[GNLog] cutscene mirrored cutscene='%s' event_index=%d t=%.3fs action='%s' line_id='%s' flag='%s' accepted=1 driver=script-table"),
					*ActiveCutsceneName.ToString(), Event.Index, Event.TimeSeconds,
					*Event.Payload.Action, *Event.Payload.LineId, *Event.Payload.Flag);
			}
			else
			{
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] cutscene mirrored cutscene='%s' event_index=%d t=%.3fs action='%s' line_id='%s' flag='%s' accepted=0 driver=script-table"),
					*ActiveCutsceneName.ToString(), Event.Index, Event.TimeSeconds,
					*Event.Payload.Action, *Event.Payload.LineId, *Event.Payload.Flag);
			}
		}
		return TableFired;
	}

	// The asset comes off the PLAYER, not off SequenceActor: SequenceActor is the
	// ALevelSequenceActor and carries no asset reference worth reading here.
	ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer);
	ULevelSequence* const Asset = (Player != nullptr)
		? Cast<ULevelSequence>(Player->GetSequence())
		: nullptr;

	if (Asset == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at cutscene='%s' reason=no-sequence-asset (the mirror has no timestamps to read)"),
			*ActiveCutsceneName.ToString());
		return 0;
	}

	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(Asset, Keys);
	if (Keys.Num() == 0)
	{
		return 0;
	}

	// Frame numbers -> seconds. UMovieScene::GetPlaybackRange() is at
	// MovieScene.h:803 and returns TRange<FFrameNumber>; GetTickResolution() is at
	// MovieScene.h:811 and returns FFrameRate, so a sequence authored at 24 fps is
	// not read at 30. (GetDisplayRate() at :824 is the DISPLAY rate and is the
	// wrong one here - a sequence authored at 24 fps displayed at 30 would place
	// every event at the wrong second.)
	const TRange<FFrameNumber> Range = Asset->GetMovieScene()->GetPlaybackRange();
	const FFrameRate TickRate = Asset->GetMovieScene()->GetTickResolution();
	const double FramesPerSecond = static_cast<double>(TickRate.AsDecimal());

	UGNCutsceneReceiver* const CutsceneReceiver = Cast<UGNCutsceneReceiver>(Receiver);
	if (CutsceneReceiver == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at cutscene='%s' reason=no-receiver (payloads have nowhere to go)"),
			*ActiveCutsceneName.ToString());
		return 0;
	}

	int32 Fired = 0;

	// ⛔ THE LOOP COUNTER IS THE FLATTENED INDEX, AND `Index` IS NOT (RV12-F3).
	// GatherEventKeys builds a FLATTENED (section, index-within-section) array, and
	// DescribeEventPayload's EventIndex argument indexes THAT array (`Keys[EventIndex]`).
	// Pair.Value is the key's position inside its own section, so with a second trigger
	// section the mirror would read the FIRST section's key 0 payload for the second
	// section's key 0 - the wrong voice line at the right time, duplicate
	// `event_index=` values in the log, and the header's {0..event_keys-1}-each-once
	// criterion unsatisfiable. All three shipped assets have one section, which is why
	// this was latent. Everything index-of-a-key uses FlatIndex; everything
	// index-within-a-channel uses Index.
	for (int32 FlatIndex = 0; FlatIndex < Keys.Num(); ++FlatIndex)
	{
		const UMovieSceneEventTriggerSection* const Section = Keys[FlatIndex].Key;
		const int32 Index = Keys[FlatIndex].Value;

		const TArrayView<const FMovieSceneEvent> Events = Section->EventChannel.GetData().GetValues();
		if (!Events.IsValidIndex(Index))
		{
			continue;
		}

		// ⛔ THE PER-KEY GUARD. MovieSceneEventTriggerSection.cpp:43-46 returns
		// SILENTLY when Ptrs.Function is null - so a key WITH a function is one the
		// engine will fire itself, and mirroring it would fire it twice.
		// Checking per key rather than per cutscene is what makes this incapable of
		// a double-fire in either direction: bound keys are skipped by the mirror,
		// unbound keys are invisible to the engine.
		if (Events[Index].Ptrs.Function != nullptr)
		{
			continue;
		}

		const TArrayView<const FFrameNumber> Times = Section->EventChannel.GetData().GetTimes();
		if (!Times.IsValidIndex(Index) || FramesPerSecond <= 0.0)
		{
			continue;
		}

		const double KeySeconds = static_cast<double>(Times[Index].Value) / FramesPerSecond;
		// ⛔ GetValue(), NOT .Value, on the range bounds. FFrameNumber::Value is
		// public (Core/Public/Misc/FrameNumber.h:77, a bare `int32 Value;` with no
		// access specifier), which is why the line above is fine. TRangeBound's own
		// `Value` is PRIVATE and the phase-A draft reached for it, so the range end
		// was unreadable. The public accessor is GetValue() and it returns an
		// FFrameNumber, hence the second .Value and the explicit double cast - a
		// static_cast<double> on the FFrameNumber itself has no conversion.
		//
		// ⛔ AND THE BOUNDS ARE FRAMES, SO THEY CONVERT WITH THE SAME DIVISOR AS THE
		// KEY (RV12-F2 / RV26-04). GetPlaybackRange() is a TRange<FFrameNumber> at the
		// TICK resolution (MovieScene.h:805-809), not seconds. Until 2026-12-06 this
		// compared seconds against raw frame numbers: inert on the three shipped
		// assets only because their playback range starts at frame 0 and a
		// 216000-"second" upper bound can never bind. A sequence with a non-zero
		// playback start would clamp every key UP to a frame count read as seconds,
		// mirror nothing, and report a silent `mirrored_events=0`.
		const double RangeStartSeconds =
			static_cast<double>(Range.GetLowerBound().GetValue().Value) / FramesPerSecond;
		const double RangeEndSeconds =
			static_cast<double>(Range.GetUpperBound().GetValue().Value) / FramesPerSecond;
		const double ClampedKey = FMath::Clamp(KeySeconds, RangeStartSeconds, RangeEndSeconds);

		// Half-open window (From, To]. A key exactly at From already fired on the
		// previous tick; a key at To fires now. This is what makes each key fire
		// EXACTLY once per playthrough even with a 10 fps hitch, which a
		// "frame == last frame" test would double-fire and a ">= From" test would
		// drop on a boundary.
		//
		// ⛔ The comparison lives in KeyFallsInMirrorWindow and is asserted there,
		// because it is the expression that silently ate event_index=0 on all three
		// cutscenes: with the old seed of 0.0 the first window was `(0.0, Now]`, a
		// key at t=0 evaluated `0.0 > 0.0` false, and no later window could admit
		// it. The fix is the SEED (FirstWindowOpenBoundSeconds), not this test -
		// `>= From` would double-fire every key landing on a shared boundary, which
		// Tick manufactures on every tick at :395.
		if (!KeyFallsInMirrorWindow(FromSeconds, ToSeconds, ClampedKey))
		{
			continue;
		}

		FGNCutscenePayload Payload;
		FString Refusal;
		if (!DescribeEventPayload(Asset, FlatIndex, Payload, Refusal))
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene REFUSED at cutscene='%s' event_index=%d reason=%s"),
				*ActiveCutsceneName.ToString(), FlatIndex, *Refusal);
			continue;
		}

		// The receiver is already fully defensive about all six strings
		// (GNCutsceneReceiver.cpp:293-382) and returns false with a logged reason
		// for every one of them. Its answer is passed straight through, so an
		// unplayable payload is counted here too rather than hidden.
		const bool bHandled = CutsceneReceiver->HandleCutsceneEvent(
			Payload.Action, Payload.LineId, Payload.CueId,
			Payload.Flag, Payload.Value, Payload.IntArg);

		++Fired;
		// ⛔ TWO CALLS, NOT A TERNARY. UE_LOG's verbosity argument is consumed by a
		// macro that reaches for ELogVerbosity::Verbosity, so `bHandled ? Log :
		// Warning` does not compile - it reports "bHandled is not a member of
		// ELogVerbosity". The split is also better than the ternary it replaces:
		// a REFUSED payload is a Warning and a handled one is not, and that
		// difference is exactly what makes a refused line findable in a log.
		if (bHandled)
		{
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] cutscene mirrored cutscene='%s' event_index=%d t=%.3fs action='%s' line_id='%s' flag='%s' accepted=%d"),
				*ActiveCutsceneName.ToString(), FlatIndex, ClampedKey,
				*Payload.Action, *Payload.LineId, *Payload.Flag, 1);
		}
		else
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene mirrored cutscene='%s' event_index=%d t=%.3fs action='%s' line_id='%s' flag='%s' accepted=0"),
				*ActiveCutsceneName.ToString(), FlatIndex, ClampedKey,
				*Payload.Action, *Payload.LineId, *Payload.Flag);
		}
	}

	return Fired;
}
