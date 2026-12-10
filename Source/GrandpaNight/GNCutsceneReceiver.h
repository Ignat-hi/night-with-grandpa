// Night with Grandpa - the RECEIVING half of the three Sequencer cutscenes
// (CS_01_Gate, CS_02_Factory, CS_03_Dawn, authored by
// _staging/build/author_cutscenes.py into /Game/GrandpaNight/Cutscenes/).
//
// WHY A COMPONENT AND NOT AN ACTOR. The Sequencer Event Endpoint binds to a
// function on a Blueprint, and the thing that has to carry those functions is
// the Director Blueprint - the same object that owns the sequence player and
// the camera. A UActorComponent dropped on that Blueprint is inherited by all
// three sequences' directors at once, so binding the endpoint is one step per
// asset instead of a reimplementation per level. AGNShotDirectorActor
// (GNShotDirector.h) is the OTHER half of this feature and is not replaced by
// it: that actor plays a hardcoded shot list and needs no LevelSequence asset
// at all, which is why it is the fallback. This one is what makes the real
// Sequencer assets live.
//
// WHAT IS STILL MISSING, AND CANNOT BE DONE FROM C++. A payload is INERT until
// the sequence's event track has an Event Endpoint whose bound object is an
// actor carrying this component. The engine facts that decide how, all read out
// of the editor modules:
//
//   1. Bind the sequence's Event track to the Director Blueprint actor and put a
//      Cutscene Receiver on it. The track's Director Blueprint gets a
//      "Sequencer Events" ubergraph created for it
//      (Editor/MovieSceneTools/Private/MovieSceneDirectorBlueprintUtils.cpp:
//      131-132).
//   2. Implement OnCutsceneEvent in that Blueprint and choose the override as
//      the track's endpoint. An endpoint may be an event override, a function or
//      a custom event
//      (Editor/MovieSceneTools/Private/MovieSceneEventUtils.cpp:229-232), and
//      the event case is the one that matters here: the endpoint's UFunction is
//      resolved by name off the Blueprint's skeleton class
//      (MovieSceneDirectorBlueprintUtils.cpp:148-151), and a
//      BlueprintNativeEvent override IS such an event. That is the whole reason
//      this class is BlueprintNativeEvent and not BlueprintImplementableEvent -
//      the C++ body is the default, so an implementation that only forwards is
//      optional.
//   3. The engine then generates `SequenceEvent__ENTRYPOINT<BlueprintName>`
//      (:168-169), which calls that function once per event key, re-exposing
//      the bound-object pin (:228-238) and writing each payload string onto the
//      matching pin's default value (:323-326).
//
// The six pin NAMES must be exactly PAYLOAD_KEYS, or the key is stripped and
// reported only as a Blueprint Message Log Note - see the contract below.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GNCutsceneReceiver.generated.h"

class APlayerController;

/**
 * ============================================================================
 * THE PAYLOAD CONTRACT - read this before renaming a parameter below
 * ============================================================================
 *
 * A Sequencer Event track key carries a
 * TMap<FName, FMovieSceneEventPayloadVariable>
 * (Runtime/MovieSceneTracks/Public/Channels/MovieSceneEvent.h:84). The engine
 * generates the endpoint's entry-point function as a graph whose body is a CALL
 * to a function on the bound object, and each payload key is used to set the
 * DEFAULT VALUE of the matching input pin on that call
 * (Editor/MovieSceneTools/Private/MovieSceneDirectorBlueprintUtils.cpp:323-326,
 * Schema->TrySetDefaultValue). So:
 *
 *   - the PIN NAMES of OnCutsceneEvent ARE the payload keys. Rename one here
 *     and that key stops arriving.
 *   - a payload key with no matching pin is dropped from the payload and
 *     reported as a Blueprint compile NOTE, "Stale Sequencer endpoint payload
 *     parameter {0} has been removed." (same file, :337-347). It is a Note, not
 *     an error: it appears in the Blueprint Message Log among every other note
 *     and is easy to scroll past, which is the practical meaning of "silent"
 *     here. Nothing else reports it - the section does not even validate the
 *     function's signature, carrying only
 *     `// @todo: Validate that the function is good`
 *     (Runtime/MovieSceneTracks/Private/Sections/MovieSceneEventSectionBase.cpp:28).
 *
 * EIGHT KEYS IS THE MAXIMUM. The generator refuses an array pin outright
 * ("Array parameters aren't supported", :293), and every parameter here is a
 * single String, so the six keys below are within the limit with room to spare.
 *
 * EVERY VALUE IS A STRING. That is an engine limit, not a style choice.
 * FMovieSceneEventPayloadVariable (MovieSceneEvent.h:33-43) has exactly two
 * fields:
 *
 *     ObjectValue : FSoftObjectPath   UPROPERTY()             <- bare
 *     Value       : FString           UPROPERTY(EditAnywhere) <- `value`
 *
 * A bare UPROPERTY carries no reflection specifiers and is not exposed to
 * Python, so ObjectValue is unreachable from an authoring script: a USoundWave
 * cannot travel in a payload on this build. Everything therefore travels as an
 * IDENTIFIER and is resolved against a real runtime object here.
 *
 *   Action  | PlayVoiceLine | PlaySting | SetGameplayFlag | PlayAnim
 *   LineId  | a key in Audio/Voice/subtitles.json, e.g. "grandpa_02" —
 *           | or, for PlayAnim, an animation sequence's SHORT NAME under
 *           | /Game/GN_Character, e.g. "GN_TurnHeadBack"
 *   CueId   | a clip id in UGNAudioDirector's 64-row registry (count derived: GNAudioDirector.cpp:438)
 *   Flag    | GN_InputLocked | GN_InputFree | GN_CarouselTurning |
 *            | GN_ChaseArmed | GN_ScareArmed | GN_Dawn
 *   Value   | a float, decimal string, e.g. "0.75"
 *   IntArg  | an int, decimal string, e.g. "1"
 *
 * An empty string is the authored form of "this beat does not use that key" and
 * is accepted for all six. The key an action ITSELF needs is the exception:
 * PlayVoiceLine and PlayAnim refuse an empty LineId, and PlaySting an empty
 * CueId. A NON-empty string that does not parse, or a name that resolves to
 * nothing, is a refusal with a log line, never a silent zero.
 */

/** A flag reached the receiver that has no C++ target. See ApplyGameplayFlag. */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FGNCutsceneGameplayFlag, FName, Flag, float, Value, int32, IntArg);

/**
 * Turns one Sequencer event payload into a voice line, a sting, a gameplay
 * flag, or one animation on the night's antagonist. Attach to a Director
 * Blueprint and bind the sequence's event track to OnCutsceneEvent; nothing
 * else is required for the three shipped cutscenes.
 */
UCLASS(ClassGroup = (Grandpa), meta = (BlueprintSpawnableComponent))
class GRANDPANIGHT_API UGNCutsceneReceiver : public UActorComponent
{
	GENERATED_BODY()

public:
	UGNCutsceneReceiver();

	/**
	 * THE ENDPOINT TARGET, and the only six-parameter entry point.
	 *
	 * BlueprintNativeEvent rather than BlueprintImplementableEvent so that a
	 * Director Blueprint which does nothing else still WORKS: the C++
	 * implementation below is the default body, and a Blueprint that wants to
	 * add camera work overrides it and calls HandleCutsceneEvent.
	 *
	 * A BlueprintNativeEvent is exposed to Blueprint as an overridable event with
	 * pins named after the parameters, which is exactly the shape the generated
	 * endpoint function needs. Note the parameters are const FString& and the
	 * endpoint pins are therefore String inputs; nothing here is a USoundWave,
	 * a UObject or an int pin, because the payload cannot carry one.
	 */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Grandpa|Cutscene|Event")
	void OnCutsceneEvent(const FString& Action, const FString& LineId, const FString& CueId,
		const FString& Flag, const FString& Value, const FString& IntArg);

	/**
	 * The dispatch itself, callable from a Blueprint override of
	 * OnCutsceneEvent and from the gn.cutscene.event console command.
	 *
	 * Returns false for a refused payload, and a refusal ALWAYS logs. The two
	 * things a string-only payload makes easy to get wrong are an unparseable
	 * number and a misspelled identifier, and both are silent by construction
	 * on the engine side, so both are a Warning here carrying the sequence, the
	 * frame and the offending text.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Event")
	bool HandleCutsceneEvent(const FString& Action, const FString& LineId, const FString& CueId,
		const FString& Flag, const FString& Value, const FString& IntArg);

	/**
	 * A recognised flag with no C++ target, broadcast after the receiver has
	 * recorded it. GN_ChaseArmed, GN_ScareArmed, GN_CarouselTurning and GN_Dawn
	 * land here; GN_InputLocked / GN_InputFree do not, because those have a real
	 * C++ target (SetPlayerInputLocked) and are applied before this is reached.
	 */
	UPROPERTY(BlueprintAssignable, Category = "Grandpa|Cutscene|Event")
	FGNCutsceneGameplayFlag OnGameplayFlag;

	/** True between a GN_InputLocked key and the GN_InputFree that hands the
	 *  player back. Every shipped cutscene pairs the two. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Event")
	bool IsPlayerInputLocked() const { return bPlayerInputLocked; }

	/**
	 * Locks or releases move and look input. Idempotent, and the guard is load
	 * bearing: SetIgnoreMoveInput / SetIgnoreLookInput are STACKED counters, so
	 * two lock keys in a row would need two unlocks and a player who never gets
	 * their input back has no log line explaining it. See the .cpp.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Event")
	void SetPlayerInputLocked(bool bLocked);

	/**
	 * FName of the sequence being played, stamped onto every line this component
	 * writes. Set it from the Director Blueprint's OnPlay; NAME_None is reported
	 * honestly as <no-sequence> rather than omitted.
	 */
	UPROPERTY(BlueprintReadWrite, Category = "Grandpa|Cutscene|Event")
	FName ActiveSequence = NAME_None;

	/**
	 * The director's UMovieSceneSequencePlayer, used only to name the frame a
	 * refusal happened on.
	 *
	 * Typed as UObject on purpose: MovieScene is a PRIVATE dependency of this
	 * module (GrandpaNight.Build.cs:39-54, "no cutscene type crosses a public
	 * header of this module") and a MovieScene type here would break that. The
	 * .cpp casts it. Leave it None and every line reports frame=?, which is
	 * worse but not wrong.
	 */
	UPROPERTY(BlueprintReadWrite, Category = "Grandpa|Cutscene|Event")
	TObjectPtr<UObject> SequencePlayer = nullptr;

protected:
	/**
	 * Releases the lock on every exit path, including a level transition, and
	 * does so on the SAME controller that took it. A lock left standing across a
	 * seamless travel is a player who cannot move in the next level.
	 */
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Action -> subsystem. Each logs its own refusal and returns false. */
	bool PlayVoiceLineById(const FString& LineId, const FString& Site);
	bool PlayCueById(const FString& CueId, const FString& Site);

	/**
	 * Action -> the night's antagonist. Resolves /Game/GN_Character/<LineId>,
	 * finds the authority game mode and its Threat, and plays the sequence
	 * once through AGNThreat::PlayAnim. Same contract as the two above: every
	 * refusal logs its own reason and returns false.
	 */
	bool PlayAnimById(const FString& LineId, const FString& Site);
	bool ApplyGameplayFlag(const FString& Flag, float Value, int32 IntArg,
		bool bValueGiven, bool bIntArgGiven, const FString& Site);

	/**
	 * The "seq='CS_01_Gate' frame=48" prefix every log line carries.
	 *
	 * The frame is read LIVE off the sequence player, because the payload
	 * carries no frame and a refusal without one cannot be traced back to a key.
	 */
	FString DescribeSite() const;

	/**
	 * The controller that took the lock, weakly.
	 *
	 * Weak because it must not be kept alive by a cutscene, and remembered
	 * because possession can change between the lock and the unlock: the ignore
	 * counters live on the controller, so releasing on a different one would
	 * leave the original locked forever. Same reason as
	 * AGNShotDirectorActor::CachedPlayerController (GNShotDirector.h:239).
	 */
	TWeakObjectPtr<APlayerController> LockedController;

	bool bPlayerInputLocked = false;
};
