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
#include "InputCoreTypes.h"   // FKey, for SkipKey() - InputCore is a PUBLIC dep (Build.cs:17)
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
 * One authored cutscene event, in COOKED form.
 *
 * ⛔ WHY THIS TYPE EXISTS, AND IT IS THE PACKAGED-BETA DEFECT.
 * The authored event keys carry their strings in FMovieSceneEvent::PayloadVariables, which
 * lives inside `#if WITH_EDITORONLY_DATA` (MovieSceneEvent.h:80-84, measured 2026-10-26 in
 * C:\Users\Ignat\UE5.8). A cook strips that block, so a packaged build keeps the TIMES (the
 * channel is cooked) and NONE OF THE STRINGS. The endpoint refuses honestly -
 * `REFUSED reason=payloads-editor-only-data` (_staging/w45_devpost.log:1868) - and the
 * consequence is that the packaged beta played no intro voice line and drew no subtitle
 * while the editor mirrored 6 events per cutscene.
 *
 * The payload therefore has to exist in a form a cook does not eat. It is generated FROM
 * the sequence - the .uasset stays the single source of truth - by
 * _staging/build/bake_cutscene_scripts.py, which reads the keys back through the editor's
 * own Sequencer API and writes one JSON table per cutscene under <ProjectDir>/CutsceneScripts/.
 * The runtime reads that table ONLY when the sequence carries no engine-bound events, so the
 * editor/PIE route is unchanged and the two can never both fire.
 */
USTRUCT(BlueprintType)
struct FGNCutsceneScriptEvent
{
	GENERATED_BODY()

	/** Key index in the sequence's flattened event-key order; matches event_index in the log. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	int32 Index = -1;

	/** Raw tick-resolution frame as authored, so a table can be diffed against the asset. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	int32 Frame = 0;

	/** Frame converted with the sequence's own tick resolution: the second the mirror compares. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	double TimeSeconds = 0.0;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FGNCutscenePayload Payload;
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
// No meta= here: BlueprintSpawnableComponent is meaningful on a UActorComponent and
// is wrong on an AActor (RV12-F11). The endpoint is spawned by the game mode only.
UCLASS(ClassGroup = (Grandpa))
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

	/**
	 * Ends a PLAYING cutscene early, through the endpoint's own stop path.
	 *
	 * ⛔ WHY THE STOP PATH AND NOT A RAW Player->Stop() - this is the soft-lock
	 * question the skip exists inside. A cutscene's only C++ night state is
	 * (a) the input lock its frame-0 GN_InputLocked key takes and (b) the CS_03
	 * staged hold. Stopping the player alone would leave both: the player unable
	 * to move for the rest of the night and the antagonist pinned at the mark.
	 * So this calls SetPlayerInputLocked(false) on the receiver - the SAME call
	 * the authored GN_InputFree key reaches (GNCutsceneReceiver.cpp:626-643) -
	 * and then StopCutscene(), which releases the staged hold, stops the player,
	 * destroys the engine-spawned sequence actor and clears bPlaying
	 * (GNCutsceneEndpoint.cpp:933-961).
	 *
	 * The Blueprint-only flags (GN_Dawn / GN_ScareArmed / GN_ChaseArmed /
	 * GN_CarouselTurning) have no C++ target (GNCutsceneReceiver.cpp:646-668),
	 * so a skip that passes over one changes no C++ state; the voice lines and
	 * stingers it passes over are audio, not state. That is why stopping here is
	 * safe and a raw Stop() would not be.
	 *
	 * Refuses (false, one Verbose line) when nothing is playing, so a caller
	 * never has to ask first - the same contract StopCutscene has.
	 *
	 * Logs ONE measured Log line carrying the playback second the skip happened
	 * at, the mirrored-event count, the key that asked and the input-lock state
	 * AFTER the release.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	bool SkipCutscene();

	/** True between a successful PlayCutsceneByName and the player's OnFinished. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	bool IsPlaying() const { return bPlaying; }

	/**
	 * The key that asks a playing cutscene to end: ENTER.
	 *
	 * A SEAM, not a convenience. The test asserts BOTH that it is Enter and that
	 * it is not one of the pawn's bound keys (AGNCharacter::ControlLegend()), so
	 * a skip can never fire a gameplay verb on its way out. Enter is unbound in
	 * the pawn's mapping context (GNCharacter.cpp:288-344), so the skip costs no
	 * InputAction asset and no mapping-context edit - which is the reason the key
	 * is read here instead of added as an action: the mapping context belongs to
	 * the pawn, not to this class.
	 *
	 * ⛔ IT IS POLLED, NOT AN INPUT ACTION, and the poll is the engine's own:
	 * APlayerController::WasInputKeyJustPressed (PlayerController.h:1606) reads
	 * the same key state the action system consumes, consumes nothing, and keeps
	 * working while the receiver holds SetIgnoreMoveInput / SetIgnoreLookInput
	 * (Controller.h:360/:375) - those ignore MOVE and LOOK input, not key events.
	 */
	static FKey SkipKey();

	/**
	 * How long a playback must be live before the skip KEY is accepted.
	 *
	 * ⛔ NOT POLITENESS. The main menu's rows are SButtons, and SButton treats
	 * Slate's "Accept" navigation action - Enter - as a click
	 * (Slate/Private/Widgets/Input/SButton.cpp:293-296, via
	 * FSlateApplication::GetNavigationActionFromKey). A player who starts the
	 * night by pressing Enter on the focused PLAY row can therefore still have
	 * that key "just pressed" on the tick the auto-cue starts the cutscene, and a
	 * skip with no grace would throw away the intro the player just asked to see.
	 * 0.5 s is many frames at any frame rate this game runs at and short enough
	 * that a deliberate skip is not felt as a delay.
	 *
	 * The grace gates the INPUT only. SkipCutscene() itself has no grace, so the
	 * Blueprint/console route and a test are not subject to a wall clock.
	 */
	static constexpr float SkipInputGraceSeconds = 0.5f;

	/**
	 * The grace predicate: is the skip key live this far into a playback?
	 *
	 * A static seam for the same reason KeyFallsInMirrorWindow is one - the tick
	 * that reads a real key cannot be driven headlessly (a synthesized world has
	 * no key state), but this expression can, and Tick and the test therefore
	 * evaluate ONE owner rather than two copies of the rule.
	 */
	static bool IsSkipInputLive(double SecondsSincePlaybackStart);

	/** Times a PLAYING cutscene was ended by SkipCutscene(). Never reset, so a
	 *  receipt can say a skip happened. A refused skip (nothing playing) does not
	 *  increment it. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 SkipCount = 0;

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

	/**
	 * Read the JSON script table even where the sequence's own payload map still exists.
	 *
	 * Default FALSE, so the editor keeps using the authored asset and nothing about the
	 * PIE route changes. Flip it in a test (or in a PIE session) to exercise the cooked
	 * route without packaging - which is the only way that code is ever covered before
	 * an archive exists.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|Cutscene|Endpoint")
	bool bPreferScriptTable = false;

	/** Events the last playback mirrored out of the JSON script table (0 = the sequence was used). */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 ScriptTableEventCount = 0;

	/** Name of the cutscene whose playback this endpoint owns, NAME_None before the first.
	 *
	 *  ⛔ Assigned once the request has cleared the world/name/asset checks and BEFORE any
	 *  plan line is logged. The PLAN line used to name the PREVIOUS cutscene (or 'None')
	 *  because the assignment came after it (RV12-F4); a PIE run carried the receipt at
	 *  _staging/testrun_w98b_nullrhi.log:4113 - `PLAN cutscene='None'` for CS_01_Gate.
	 *  A refusal that leaves an earlier cutscene still playing (no-world / name-none /
	 *  no-such-asset, all of which happen before the stop) therefore does not overwrite
	 *  that playback's identity. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	FName ActiveCutsceneName = NAME_None;

	/** Event keys mirrored this playback.
	 *
	 *  ⛔ WAS "A test asserts this is > 0, not == 0" - RETRACTED, because that
	 *  criterion was green over a real defect. Every PIE log in this project's
	 *  history reads `mirrored_events=6` against `event_keys=7`: the mirror was
	 *  dropping `event_index=0` on all three cutscenes, and `> 0` never noticed.
	 *  The dropped key is `SetGameplayFlag GN_InputLocked`, so THE PLAYER WAS NEVER
	 *  LOCKED DURING ANY CUTSCENE. Root cause was the seed of
	 *  `MirroredUpToSeconds`, not the comparison - see FirstWindowOpenBoundSeconds.
	 *
	 *  The criterion is now an EQUALITY against the asset's `CountEventKeys`, and
	 *  the dispatched index SET must additionally be {0 .. event_keys-1}, each once.
	 *  A tally alone cannot see a doubled dispatch. */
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

	/**
	 * <ProjectDir>/CutsceneScripts/<CutsceneName>.json, or "" for NAME_None.
	 *
	 * Staged as UFS from Config/DefaultGame.ini so it travels inside the pak, and read
	 * through the ordinary file manager - which works identically in the editor, in a
	 * loose stage and in a paked archive. That is why the route is exercised in PIE too
	 * and not only in the one build that can log.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static FString ScriptTablePath(FName CutsceneName);

	/**
	 * Parses a cutscene's script table. Returns the number of events read, 0 when the
	 * table is absent or unusable, with OutRefusal naming which:
	 * `script-table-name-none`, `script-table-missing`, `script-table-malformed`
	 * (unparseable file, or no `events` array), `script-table-empty`,
	 * `script-table-row-dropped` (a row without a numeric index/time_seconds - a dropped
	 * GN_InputFree row would soft-lock the player for the rest of the night), and
	 * `script-table-count-mismatch` (the parsed rows disagree with the table's own
	 * declared `event_keys`). PlayCutsceneByName adds `script-table-asset-mismatch` when
	 * an otherwise-valid table disagrees with the sequence's CountEventKeys.
	 *
	 * A BlueprintCallable static so the packaged route has a headless test: the parse is
	 * the part that can be wrong in a build no log can inspect. That test now exists -
	 * `NightWithGrandpa.Cutscene.ScriptTableMatchesTheAssets` drives this parse against
	 * the three committed tables and cross-checks every row against the sequence's own
	 * payload map (RV12-F10 previously recorded the claim with zero test hits).
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	static int32 LoadScriptTable(FName CutsceneName,
		TArray<FGNCutsceneScriptEvent>& OutEvents, FString& OutRefusal);

	/**
	 * The open bound the FIRST mirror window is seeded with.
	 *
	 * ⛔ IT IS NEGATIVE ON PURPOSE, and it is the whole fix for the player never
	 * being locked. The window is half-open, (From, To] (see
	 * KeyFallsInMirrorWindow), and `MirroredUpToSeconds` was seeded `0.0`. So the
	 * first window was `(0.0, Now]`: a key authored at exactly t = 0.0 evaluated
	 * `0.0 > 0.0` -> false and was DROPPED, and because every later window's `From`
	 * is `> 0` (Tick sets `From := To`, :395) no later window could ever admit it.
	 * The dropped key was `event_index=0`, which on CS_01_Gate is
	 * `SetGameplayFlag GN_InputLocked` - the author wrote "lock the player before
	 * frame 0 evaluates, not after" (author_cutscenes.py:269-270), so the one key
	 * that could lock the player before the cutscene was the one the window ate.
	 *
	 * WHY NOT `>= FromSeconds`, WHICH IS THE OBVIOUS ONE-CHARACTER FIX: Tick makes
	 * consecutive windows SHARE an endpoint (`From := To`, :395), so a closed-open
	 * window would admit a key sitting exactly on a shared boundary in BOTH
	 * windows - a doubled voice line. Seeding the first bound below zero keeps
	 * `(From, To]` byte-identical: every key at `t > 0` lands in exactly the same
	 * window as before, and the t = 0 key becomes reachable because its window's
	 * `From` is now negative. No key can be admitted twice, because after the
	 * first tick `From` is a real playback time `>= 0` and `> From` excludes 0.
	 *
	 * -1.0e9 rather than -DBL_MAX so the value stays a perfectly ordinary finite
	 * double: nothing downstream ever compares it to infinity or subtracts from it.
	 */
	static constexpr double FirstWindowOpenBoundSeconds = -1.0e9;

	/**
	 * The mirror window predicate: does a key at KeySeconds fire in (From, To]?
	 *
	 * PUBLIC, and it is a seam rather than a convenience. The arithmetic here is
	 * what silently ate event_index=0 on all three cutscenes, and the end-to-end
	 * path cannot be tested headlessly: a synthesized UWorld does not drive a
	 * ULevelSequencePlayer even with a GameInstance attached, so the only place the
	 * real count is observable is PIE. A pure predicate CAN be tested anywhere, and
	 * it is the same expression the mirror runs - one owner, so a test cannot pass
	 * against a re-implementation of the rule it is meant to police.
	 *
	 * NOT a UFUNCTION: two doubles in and a bool out buys nothing in Blueprint, and
	 * a static on an actor that is only ever called from C++ keeps the surface as
	 * small as the defect was.
	 */
	static bool KeyFallsInMirrorWindow(double FromSeconds, double ToSeconds, double KeySeconds);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Fires every event key crossed since the previous tick. Returns how many. */
	int32 MirrorEventsInWindow(double FromSeconds, double ToSeconds);

	/** True on the frame SkipKey() was pressed on the first local player
	 *  controller. False when there is no controller, which is every headless
	 *  context and is reported as "no input", never as a skip. */
	bool IsSkipKeyJustPressed() const;

	/** World time at which the current playback was CONFIRMED started. The skip
	 *  grace is measured from here and not from the sequence clock: a sequence
	 *  that has not advanced yet (the headless fixture, a stalled player) still
	 *  must not accept a stale keypress, and the world clock is the one that
	 *  always moves. */
	double PlaybackStartWorldSeconds = 0.0;

	/** Logs the one-line plan for the current playback. Never silent. */
	void LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const;

	/**
	 * Destroys the engine-spawned ALevelSequenceActor and clears both pointers.
	 *
	 * CreateLevelSequencePlayer spawns it RF_Transient into the world
	 * (LevelSequencePlayer.cpp:64-85); Stop() only stops playback, so every refusal and
	 * every replay used to leave one alive until level unload (RV12-F6). Destroy() is
	 * the only call that removes it from the level.
	 */
	void DestroySequenceActor();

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

	/** Seconds already mirrored, so each key fires exactly once per playthrough.
	 *
	 *  Seeded to FirstWindowOpenBoundSeconds, NOT 0.0 - see that constant for the
	 *  whole argument. In one line: the first window is half-open, so a seed of 0.0
	 *  made `(0.0, Now]` and a key authored at t = 0 could never fire in any window. */
	double MirroredUpToSeconds = FirstWindowOpenBoundSeconds;

	/** Cached so Tick does not re-read the level name every frame. */
	FName PendingCueName = NAME_None;

	/**
	 * The cooked-form script for the playback in flight, and whether it is the driver.
	 *
	 * Only one of the two routes is ever live: bUseScriptTable is set in
	 * PlayCutsceneByName and MirrorEventsInWindow branches on it, so the sequence mirror
	 * cannot ALSO dispatch the same key.
	 */
	TArray<FGNCutsceneScriptEvent> ScriptEvents;

	/** True when ScriptEvents is the driver for the current playback. */
	bool bUseScriptTable = false;

	bool bPlaying = false;
	bool bAutoCueDone = false;
};
