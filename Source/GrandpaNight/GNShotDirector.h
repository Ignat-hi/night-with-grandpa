// Night with Grandpa — code-driven cutscene director for CS_INTRO / CS_MID /
// CS_FIN.  FGNShot = one beat, FGNShotList = one cutscene, this actor plays them.
//
// WHY THIS CLASS EXISTS. Sequencer can author cameras, cuts and transform keys
// through MCP, but it cannot author an event key carrying a payload: the
// parameters need a UUserDefinedStruct (MovieSceneEventSection.cpp:278) and a
// UFunction generated inside a Director Blueprint
// (MovieSceneEventBlueprintExtension.cpp:43-59). See
// Research/sequencer_event_track_workaround.md §4. A director actor crosses the
// same boundary with a plain C++ call and needs no editor asset, so it remains
// the C++ fallback route. It is not the shipping path: the three Sequencer
// assets exist (CS_01_Gate, CS_02_…, CS_03_Dawn under Content/GrandpaNight/Cutscenes) and
// AGrandpaNightGameMode::SpawnCutsceneEndpoint() plays them. This class has no
// product caller and is maintained as the alternative shot list.
//
// DESIGN. A cutscene is data, not code: a list of (camera cut, TTS line, props)
// beats authored against the timeline in GDD.md §11 (CS_INTRO at :162,
// CS_MIDPOINT at :163, CS_FINALE at :164). Timing is a world-time accumulator
// advanced from Tick and compared against each shot's StartTime, so playback is
// frame-rate independent by construction and a paused world cannot advance it at
// all (see the constructor). One actor hosts every cutscene; the only thing
// C++ decides is WHEN a beat happens, never what it looks like — camera blends,
// letterbox, input lock and the Enhanced Input context are Blueprint's, through
// OnCutsceneShotStarted and OnCutsceneFinished.
//
// The shot list starts even when the pawn does not exist yet (a trigger can fire
// before possession); that path logs a warning and plays without a view target
// rather than refusing to start.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNShotDirector.generated.h"

class APlayerController;
class UCameraComponent;
class USceneComponent;

/**
 * Where a PLACED actor was before a beat parented it to the camera.
 *
 * Saved on attach and consumed by RestoreAttachedActors() on stop/EndPlay, so
 * a cutscene leaves the level exactly as it found it. Weak pointers: a level
 * actor destroyed mid-cutscene must not be kept alive by a cinematic.
 */
struct FGNShotAttachedActorState
{
	TWeakObjectPtr<AActor> Actor;
	TWeakObjectPtr<USceneComponent> OriginalParent;
	FName OriginalParentSocket;
	FTransform OriginalWorldTransform;
};

/**
 * One beat of a cutscene: a camera framing held for a span of the timeline,
 * optionally speaking a TTS line, optionally dressing the set.
 */
USTRUCT(BlueprintType)
struct FGNShot
{
	GENERATED_BODY()

	/** Editor label for the log line and for Blueprint to branch on. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot")
	FName ShotName;

	/** Seconds from the start of the cutscene at which this beat fires. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot", meta = (Units = "s", ClampMin = "0.0"))
	float StartTime = 0.0f;

	/**
	 * Length this beat contributes to the cutscene. A beat itself ends when the
	 * NEXT one starts — this value is what the total length is computed from, so
	 * it is the LAST shot's DurationSeconds that decides when the cutscene ends.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot", meta = (Units = "s", ClampMin = "0.1"))
	float DurationSeconds = 8.0f;

	/** False keeps the current framing: a beat can speak without a cut. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Camera")
	bool bCutCamera = true;

	/** World-space eye position. The camera component is absolute, so this is
	 *  not relative to wherever the director was placed in the level. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Camera", meta = (EditCondition = "bCutCamera"))
	FVector CameraLocation = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Camera", meta = (EditCondition = "bCutCamera"))
	FRotator CameraRotation = FRotator::ZeroRotator;

	/** Horizontal FOV in degrees; 90 is UE's default. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Camera", meta = (ClampMin = "5.0", ClampMax = "170.0", UIMin = "5.0", UIMax = "170.0", Units = "deg", EditCondition = "bCutCamera"))
	float FOV = 90.0f;

	/**
	 * Voice line to speak, named exactly as Audio/Voice/subtitles.json names it
	 * ("ignat_01" ... "grandma_04"). None = a silent beat. Those key strings are
	 * built at GNVoiceSubsystem.cpp:340-488 by stripping the "_ru.wav" suffix
	 * off the manifest's "file" field, so they are the manifest's own ids rather
	 * than a second naming scheme.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Voice")
	FName TTSLineId;

	/** Spawns SpawnClass at SpawnTransform for the duration of the cutscene. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn")
	bool bSpawnActor = false;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn", meta = (EditCondition = "bSpawnActor"))
	TSubclassOf<AActor> SpawnClass;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn", meta = (EditCondition = "bSpawnActor"))
	FTransform SpawnTransform;

	/**
	 * Tag of an actor already in the level to parent to the cinematic camera, so
	 * a framed character rides the shot. Independent of bSpawnActor: a beat can
	 * frame Grandpa without spawning anything.
	 *
	 * The attachment is restored on stop by RestoreAttachedActors(), so a
	 * cutscene does not leave a placed actor displaced.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn")
	FName AttachedActor;

	/** WORLD-space offset from the camera used when the beat parks
	 *  AttachedActor. It is applied once, with SetActorLocationAndRotation, and
	 *  because the actor is parented to the camera that placement is stored
	 *  camera-relative — later camera moves DO carry the subject. That is the
	 *  point of the attach; the offset only decides where the subject starts
	 *  each beat. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn")
	FVector AttachOffset = FVector::ZeroVector;

	/**
	 * Destroys AttachedActor when this beat ends (i.e. when the next beat starts
	 * or the cutscene stops). Opt-in per beat and only meaningful alongside
	 * AttachedActor, because it removes a PLACED actor from the level for good.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic|Shot|Spawn")
	bool bDestroyAttachedOnEnd = false;
};

/** One named cutscene: the beats plus how it ends. */
USTRUCT(BlueprintType)
struct FGNShotList
{
	GENERATED_BODY()

	/**
	 * Lookup key for PlayCutscene(). Named "Level" because each GDD cutscene
	 * belongs to exactly one scene (CS_INTRO is the park, CS_MIDPOINT the
	 * factory, CS_FINALE the flat). NAME_None selects the bare `Shots` list on
	 * the actor instead of this array.
	 */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic", meta = (DisplayName = "Cutscene Key (PlayCutscene)"))
	FName Level;

	/** Wraps the accumulator instead of ending: for a held idle framing. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic")
	bool bLoop = false;

	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic")
	TArray<FGNShot> Shots;
};

/**
 * Plays FGNShotList beats: camera cuts, TTS cues, prop spawns, teardown.
 */
UCLASS()
class GRANDPANIGHT_API AGNShotDirectorActor : public AActor
{
	GENERATED_BODY()

public:
	AGNShotDirectorActor();

	/**
	 * Starts the shot list whose key is CutsceneName. NAME_None plays `Shots`.
	 * Returns false without touching any state when the key is unknown, the
	 * list is empty, or the world is going away.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cinematic")
	bool PlayCutscene(FName CutsceneName);

	/**
	 * Ends the live cutscene, hands the view target back and destroys every prop
	 * this actor spawned. bRestorePlayerInput releases the input lock; pass false
	 * to keep it (the caller is taking over, e.g. a chase handoff).
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cinematic")
	void StopCutscene(bool bRestorePlayerInput);

	/**
	 * Jumps to the last beat — it still cuts to the final framing and speaks its
	 * line — then finishes with input restored. A horror game must let the player
	 * leave a cutscene, and it must never leave them locked out of one they left.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cinematic")
	void SkipCutscene();

	UFUNCTION(BlueprintPure, Category = "Grandpa|Cinematic")
	bool IsPlaying() const { return bPlaying; }

	/** Fired on every beat, after C++ has applied camera, voice and props.
	 *  Blueprint's half: blends, letterbox, IMC swap. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Cinematic")
	void OnCutsceneShotStarted(const FGNShot& Shot);

	/** Fired once, on stop, skip or natural end. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Cinematic")
	void OnCutsceneFinished(FName CutsceneName);

	/** Single unnamed shot list, played by PlayCutscene(NAME_None). */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic")
	FGNShotList Shots;

	/** The named cutscenes this actor hosts. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic")
	TArray<FGNShotList> Cutscenes;

	/** Hard ceiling on props alive at once, so a looping list or a repeated
	 *  PlayCutscene() cannot fill the level. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic", meta = (ClampMin = "1"))
	int32 MaxLiveSpawnedActors = 24;

	/**
	 * The cinematic camera. Its transform is absolute, so a shot's
	 * CameraLocation is a world position — see the constructor.
	 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Cinematic")
	TObjectPtr<UCameraComponent> CineCamera;

protected:
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	const FGNShotList* FindShotList(FName CutsceneName) const;
	static float GetShotListDuration(const FGNShotList& ShotList);

	/** Runs one beat: camera, voice, props, then the Blueprint hook. */
	void StartShot(const FGNShot& Shot);
	void ApplyCameraCut(const FGNShot& Shot);
	void PlayShotVoice(const FGNShot& Shot);
	void HandleShotDressing(const FGNShot& Shot);

	AActor* SpawnShotActor(const FGNShot& Shot);
	AActor* FindActorByTag(FName Tag) const;

	/** Called at the top of every beat, so a bDestroyAttachedOnEnd actor dies
	 *  when its beat ends even if the next beat never arrives. */
	void DestroyActorsPendingShotEnd();
	void DestroyLiveSpawnedActors();

	/** Detaches every actor a beat parented to the camera and puts it back at
	 *  the transform (and parent) it had before the cutscene touched it. Runs on
	 *  every stop path including EndPlay. */
	void RestoreAttachedActors();

	void RestoreViewTarget();
	void LockPlayerInput();
	void UnlockPlayerInput();

	/** View target stolen from the player on start, given back on stop. Weak: a
	 *  stale controller or pawn must not be kept alive by a cinematic. */
	TWeakObjectPtr<APlayerController> CachedPlayerController;
	TWeakObjectPtr<AActor> SavedViewTarget;

	/** Props this actor spawned. */
	TArray<TWeakObjectPtr<AActor>> LiveSpawnedActors;

	/** Pre-existing tagged actors parked on the cinematic camera by a beat that
	 *  asked for them to die with it. */
	TArray<TWeakObjectPtr<AActor>> ActorsPendingShotEnd;

	/** Original placement of every level actor this cutscene parented to the
	 *  camera, in first-attach order. Empty outside a cutscene. */
	TArray<FGNShotAttachedActorState> AttachedActorStates;

	/** Points into this actor's own `Shots` / `Cutscenes`, never a copy, and
	 *  neither array is resized at runtime — so the pointer outlives playback. */
	const FGNShotList* ActiveShotList = nullptr;
	FName ActiveCutsceneName;

	/** Seconds since the cutscene started. The only clock. */
	float CutsceneTime = 0.0f;

	/** First shot that has not fired yet. Only ever moves forward, which is what
	 *  makes a hitch replay beats in order instead of dropping them. */
	int32 NextShotIndex = 0;

	bool bPlaying = false;

	/** Guards the stacked SetIgnore*Input counters so lock and unlock pair up
	 *  exactly once, on every exit path including EndPlay. */
	bool bPlayerInputLocked = false;
};
