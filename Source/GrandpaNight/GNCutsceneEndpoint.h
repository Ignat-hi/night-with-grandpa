// Night with Grandpa - the ENDPOINT for the three Sequencer cutscenes.
//
// WHY THIS CLASS EXISTS
// =====================
// A full 360 s PIE night on L_ParkNight produced zero cutscene lines, and the cause
// is three separate absences, not one:
//
//   1. Nothing ever PLAYED the sequences. No ALevelSequenceActor was spawned and
//      UMovieSceneSequencePlayer::Play() was never called, so the camera cut track
//      in CS_01_Gate never evaluated even though the cut is authored and bound.
//   2. AGNShotDirectorActor::PlayCutscene (GNShotDirector.cpp:139) has ZERO callers.
//      Line-scanned: 7 occurrences across 62 source files, of which zero are a call.
//   3. The three ULevelSequence assets hold MovieSceneEventTriggerSection, whose
//      payload map (FMovieSceneEvent::PayloadVariables, MovieSceneEvent.h:83-84) is
//      WITH_EDITORONLY_DATA, and whose FMovieSceneEvent::Ptrs.Function
//      (MovieSceneEvent.h:56-57) is null in all three assets. The engine therefore
//      returns SILENTLY at MovieSceneEventTriggerSection.cpp:43-46 before any
//      project code is reached.
//
// This class closes 1 and 2 in C++, and closes 3 as far as C++ is allowed to.
//
// WHAT IT ACTUALLY DOES
// ---------------------
// It resolves /Game/GrandpaNight/Cutscenes/<name>, asks the engine to build a
// player (ULevelSequencePlayer::CreateLevelSequencePlayer spawns the
// ALevelSequenceActor and hands it back - LevelSequencePlayer.h:105-106), calls
// Play() on it, and then mirrors the authored event payloads into
// UGNCutsceneReceiver::HandleCutsceneEvent at the frame each key sits on.
//
// THE MIRROR IS NOT A HACK, IT IS THE ONLY C++ ROUTE
// -------------------------------------------------
// The payloads live in editor-only data, so:
//   - in editor/PIE the mirror is the ONLY thing that fires them (Ptrs.Function is
//     null), and it is complete;
//   - in Shipping the map does not exist and the mirror REFUSES LOUDLY rather than
//     playing a cutscene whose lines never speak.
//
// ⛔ THE DOUBLE-FIRE GUARD IS PER EVENT KEY, NOT PER CUTSCENE
// ----------------------------------------------------------
// A key is mirrored ONLY IF ITS OWN Ptrs.Function is null. When an endpoint is
// eventually bound in the editor, the engine path takes over that key on its own and
// the mirror steps aside for it - no configuration, no double-fire, and the
// transition is observable because every playback logs engine_bound=<N>.
//
// ⛔ WaitForMovieToFinish IS NEVER CALLED
// --------------------------------------
// It is = 0 pure-virtual at MoviePlayer.h:230 and IsMovieCurrentlyPlaying is at :236.
// NullMoviePlayer::WaitForMovieToFinish is an EMPTY inline body (NullMoviePlayer.h:44)
// and its IsMovieCurrentlyPlaying returns false unconditionally (:46), so an
// unguarded wait on a screen with no movie is a hang with no way out. Completion is
// driven from Tick off IsPlaying() (MovieSceneSequencePlayer.h:363-364) and the
// OnFinished delegate (:424-426). Nothing here blocks.
//
// WHY MovieScene TYPES NEVER APPEAR IN THIS HEADER
// -------------------------------------------------
// GrandpaNight.Build.cs:44-47 - "PRIVATE because no cutscene type crosses a public
// header of this module". LevelSequence/MovieScene/MovieSceneTracks are private deps
// (:52-54) and are not re-exported to includers. Every MovieScene type is therefore
// named in the .cpp only, and everything crossing this header is FName, FString,
// bool or int32. Same precedent as UGNCutsceneReceiver::SequencePlayer, which is
// TObjectPtr<UObject> for exactly this reason (GNCutsceneReceiver.h:190-198).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNCutsceneEndpoint.generated.h"

/**
 * One event payload as six strings.
 *
 * FIELD ORDER IS THE CONTRACT and must not be reordered: it is the parameter order
 * of UGNCutsceneReceiver::HandleCutsceneEvent (GNCutsceneReceiver.h:152-154), which
 * is in turn the endpoint pin order. All six are ALWAYS present as strings; a key the
 * sequence did not author is an empty string, which is the receiver's own documented
 * encoding for "this beat does not use that key" (GNCutsceneReceiver.h:103-105).
 */
USTRUCT(BlueprintType)
struct FGNCutscenePayload
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Action;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString LineId;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString CueId;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Flag;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Value;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString IntArg;
};

/**
 * Owns one cutscene's playback and the payload hand-off, and can fall back to the
 * code-driven AGNShotDirectorActor when a sequence asset is absent.
 *
 * Spawned by AGrandpaNightGameMode::BeginPlay. Never place one in a level by hand:
 * two of them would both mirror and the payloads would fire twice, which is the
 * duplicate-direction bug the per-key guard exists to make impossible for the
 * SEQUENCER path but cannot prevent for two actors.
 */
UCLASS(ClassGroup = (Grandpa), meta = (BlueprintSpawnableComponent))
class GRANDPANIGHT_API AGNCutsceneEndpoint : public AActor
{
	GENERATED_BODY()

public:
	AGNCutsceneEndpoint();

	/**
	 * Resolves /Game/GrandpaNight/Cutscenes/<CutsceneName>, creates a sequence
	 * player and starts playback.
	 *
	 * Returns false and logs ONE Warning carrying reason=<token> on every refusal
	 * path. It never returns true for a cutscene that did not start - an unplayed
	 * cutscene reporting success is the defect this whole lane exists to remove.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	bool PlayCutsceneByName(FName CutsceneName);

	/**
	 * Stops playback and releases the receiver's input lock. Safe to call when
	 * nothing is playing (returns false), so a caller never has to ask first.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	bool StopCutscene();

	/** True between a successful PlayCutsceneByName and the player's OnFinished. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	bool IsPlaying() const { return bPlaying; }

	/**
	 * Mirrors the authored payloads into the receiver. Default TRUE because all
	 * three shipped assets currently have Ptrs.Function == null (measured 2026-10-01)
	 * and therefore NO other route exists. Setting it false with no bound endpoint
	 * makes the endpoint REFUSE at play time rather than run a silent cutscene.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|Cutscene|Endpoint")
	bool bMirrorEventPayloads = true;

	/**
	 * Cues this level's own cutscene on the first Tick after the front end closes.
	 * Set false to require an explicit PlayCutsceneByName.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|Cutscene|Endpoint")
	bool bAutoCueOnMenuClose = true;

	/** Name of the cutscene most recently asked for, NAME_None before the first. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	FName ActiveCutsceneName = NAME_None;

	/** Event keys mirrored this playback. A test asserts this is > 0, not == 0. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 MirroredEventCount = 0;

	/** Event keys the ENGINE will fire itself, i.e. whose Ptrs.Function is set. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 EngineBoundEventCount = 0;

	/** reason= token from the last refusal, empty after a success. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	FString LastRefusalReason;

	// ------------------------------------------------------------------------
	// Static inspection surface. These take UObject* rather than ULevelSequence*
	// so that NO MovieScene type appears in this header (see the file header).
	// All are pure and world-free, which is what makes them testable under
	// -nullrhi with no PIE session.
	// ------------------------------------------------------------------------

	/** "/Game/GrandpaNight/Cutscenes/<Name>", or "" for NAME_None. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static FString CutscenePackagePath(FName CutsceneName);

	/**
	 * The cutscene a level opens with, matched on the CLEAN map name the same way
	 * PresentMainMenu does it (GrandpaNightGameMode.cpp:322). NAME_None for a level
	 * that has no cutscene - refusing by name rather than guessing is the point.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static FName CutsceneForLevel(const FString& CleanLevelName);

	/** Event keys authored on the asset's trigger sections. 0 if it is not a sequence. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountEventKeys(UObject* SequenceAsset);

	/** Camera-cut sections on the asset. 0 if it is not a sequence. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountCameraCutSections(UObject* SequenceAsset);

	/** Camera cuts with a VALID binding, i.e. cuts that will really show something. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountBoundCameraCuts(UObject* SequenceAsset);

	/** Event keys whose Ptrs.Function is set, i.e. keys the ENGINE will fire itself. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountEngineBoundEvents(UObject* SequenceAsset);

	/**
	 * Reads one event key's authored payload. OutPayload fields the sequence did
	 * not author stay EMPTY - never guessed.
	 *
	 * Returns false with OutRefusal set for a bad index, a non-sequence, an
	 * out-of-range key, or a build where the payload map does not exist.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	static bool DescribeEventPayload(UObject* SequenceAsset, int32 EventIndex,
		FGNCutscenePayload& OutPayload, FString& OutRefusal);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Fires every event key crossed since the previous tick. Returns how many. */
	int32 MirrorEventsInWindow(double FromSeconds, double ToSeconds);

	/** Logs the one-line plan for the current playback. Never silent. */
	void LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const;

	/**
	 * UObject* and not ULevelSequence* / UMovieSceneSequencePlayer* because no
	 * cutscene type may cross this header (GrandpaNight.Build.cs:44-47). Same
	 * reasoning as UGNCutsceneReceiver::SequencePlayer
	 * (GNCutsceneReceiver.h:190-198). The .cpp casts.
	 */
	UPROPERTY()
	TObjectPtr<UObject> SequenceActor;

	UPROPERTY()
	TObjectPtr<UObject> SequencePlayer;

	// AllowPrivateAccess, and it is load-bearing rather than cosmetic. UHT
	// rejects BlueprintReadOnly on a private member outright - "BlueprintReadOnly
	// should not be used on private members" - so the phase-A draft of this
	// header did not compile. The obvious fixes are to make the member public,
	// which widens the surface for no reason, or to drop the Blueprint flags,
	// which loses the inspector exposure the specifier exists for. The meta tag
	// is the engine's own answer: private in C++, visible in Blueprint, no
	// compiled access widened.
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint",
		meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UActorComponent> Receiver;

	/** Seconds already mirrored, so each key fires exactly once per playthrough. */
	double MirroredUpToSeconds = 0.0;

	/** Cached so Tick does not re-read the level name every frame. */
	FName PendingCueName = NAME_None;

	bool bPlaying = false;
	bool bAutoCueDone = false;
};
