// Night with Grandpa — shot director implementation.

#include "GNShotDirector.h"

#include "Camera/CameraComponent.h"
#include "Engine/EngineTypes.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h" // complete AActor for the APawn* -> AActor* conversion at :636
#include "GameFramework/Pawn.h"   // complete APawn: Casts.h:24 says it was only forward-declared
#include "GameFramework/PlayerController.h"
#include "GNVoiceSubsystem.h"

namespace
{
	/**
	 * Resolves a subtitles.json key ("grandma_01") to the enum that
	 * UGNVoiceSubsystem::PlayVoiceLine takes. The inverse of VoiceIdToKey at
	 * GNVoiceSubsystem.cpp:208-236, which is file-local and so not linkable from
	 * here; the key strings themselves are the manifest's, built at
	 * GNVoiceSubsystem.cpp:340-488.
	 */
	EGNVoiceLineId GNNumberedLine(const FString& Number, EGNVoiceLineId First, int32 Count)
	{
		if (Number.Len() != 2)
		{
			return EGNVoiceLineId::None;
		}
		const int32 Offset = FCString::Atoi(*Number) - 1;
		if (Offset < 0 || Offset >= Count)
		{
			return EGNVoiceLineId::None;
		}
		// Contiguity of each run is a property this enum mapping relies on. The
		// subsystem no longer relies on it: it stores ActiveLineId, and the old
		// `static_cast<EGNVoiceLineId>(ActiveIndex + 1)` survives only as a
		// comment at GNVoiceSubsystem.cpp:327 and :782.
		return static_cast<EGNVoiceLineId>(static_cast<uint8>(First) + Offset);
	}

	EGNVoiceLineId GNLineIdFromKey(const FName Key)
	{
		if (Key.IsNone())
		{
			return EGNVoiceLineId::None;
		}

		FString Speaker;
		FString Number;
		if (!Key.ToString().ToLower().Split(TEXT("_"), &Speaker, &Number))
		{
			return EGNVoiceLineId::None;
		}

		// Run lengths and first members from the enum at GNVoiceSubsystem.h:64-69.
		if (Speaker == TEXT("ignat"))
		{
			return GNNumberedLine(Number, EGNVoiceLineId::Ignat01, 10);
		}
		if (Speaker == TEXT("grandpa"))
		{
			return GNNumberedLine(Number, EGNVoiceLineId::Grandpa01, 8);
		}
		if (Speaker == TEXT("grandma"))
		{
			return GNNumberedLine(Number, EGNVoiceLineId::Grandma01, 4);
		}
		return EGNVoiceLineId::None;
	}
}

// =========================================================================
// Construction
// =========================================================================

AGNShotDirectorActor::AGNShotDirectorActor()
{
	PrimaryActorTick.bCanEverTick = true;

	// Pause-safe timing, and the whole model rests on this line. Left at the
	// default false, a paused world never delivers a DeltaSeconds to Tick, so
	// the accumulator cannot advance and a paused cutscene cannot skip a beat.
	PrimaryActorTick.bTickEvenWhenPaused = false;

	// A cutscene holds no state another machine needs, and nothing here
	// replicates.
	bReplicates = false;

	CineCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("GNShotDirectorCamera"));

	// Direct assignment, not a setter: AActor exposes RootComponent as a public
	// TObjectPtr (Actor.h:1023) and has no SetRootComponent. The camera is the
	// root so that a subject parented to it rides the shot.
	RootComponent = CineCamera;

	// Absolute, so a shot's CameraLocation is a world position. A scene component
	// left relative multiplies its own transform by the owner's, and this actor
	// is placed wherever the level author put it — every framing would be
	// offset by that placement.
	CineCamera->SetAbsolute(true, true, true);
	CineCamera->SetMobility(EComponentMobility::Movable);
	CineCamera->SetFieldOfView(90.0f);

	// The pawn's control rotation must never steer a cinematic camera.
	CineCamera->bUsePawnControlRotation = false;
}

// =========================================================================
// Shot list lookup
// =========================================================================

const FGNShotList* AGNShotDirectorActor::FindShotList(FName CutsceneName) const
{
	if (CutsceneName.IsNone())
	{
		return &Shots;
	}
	for (const FGNShotList& List : Cutscenes)
	{
		if (List.Level == CutsceneName)
		{
			return &List;
		}
	}
	return nullptr;
}

float AGNShotDirectorActor::GetShotListDuration(const FGNShotList& ShotList)
{
	float Duration = 0.0f;
	for (const FGNShot& Shot : ShotList.Shots)
	{
		Duration = FMath::Max(Duration, Shot.StartTime + Shot.DurationSeconds);
	}
	return Duration;
}

// =========================================================================
// Public API
// =========================================================================

bool AGNShotDirectorActor::PlayCutscene(FName CutsceneName)
{
	UWorld* World = GetWorld();
	if (!World || World->bIsTearingDown)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] PLAY refused: no world for cutscene '%s'."), *CutsceneName.ToString());
		return false;
	}

	const FGNShotList* ShotList = FindShotList(CutsceneName);
	if (!ShotList)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] PLAY refused: '%s' is not a key of this director (%d cutscene(s) listed)."),
			*CutsceneName.ToString(), Cutscenes.Num());
		return false;
	}
	if (ShotList->Shots.Num() == 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] PLAY refused: cutscene '%s' has no shots."), *CutsceneName.ToString());
		return false;
	}

	// Tearing a live cutscene down first is what keeps the live-spawn list from
	// accumulating across cutscenes and returns the view target before a new one
	// is stolen. Input is deliberately NOT restored here: the new cutscene
	// re-locks on the next line, so an unlock/lock pair cannot be observed.
	if (bPlaying)
	{
		StopCutscene(false);
	}

	ActiveShotList = ShotList;
	ActiveCutsceneName = CutsceneName;
	CutsceneTime = 0.0f;
	NextShotIndex = 0;
	bPlaying = true;

	CachedPlayerController = World->GetFirstPlayerController();
	if (CachedPlayerController.IsValid())
	{
		// The pawn's camera is the view target for the whole cutscene, and
		// RestoreViewTarget() gives it back.
		SavedViewTarget = CachedPlayerController->GetViewTarget();
	}
	else
	{
		// Not fatal. A trigger can fire before possession, and a cutscene that
		// refuses to start because the pawn is late is worse than a cutscene
		// that plays with no view target for its first beat.
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] cutscene '%s': no PlayerController yet — camera cuts and input lock are inert until one exists."),
			*CutsceneName.ToString());
	}

	LockPlayerInput();

	UE_LOG(LogTemp, Log, TEXT("[GNShot] START cutscene='%s' shots=%d loop=%d duration=%.2fs"),
		*CutsceneName.ToString(), ShotList->Shots.Num(), ShotList->bLoop ? 1 : 0, GetShotListDuration(*ShotList));
	return true;
}

void AGNShotDirectorActor::StopCutscene(bool bRestorePlayerInput)
{
	if (!bPlaying)
	{
		return;
	}

	const FName FinishedName = ActiveCutsceneName;

	bPlaying = false;
	ActiveShotList = nullptr;
	NextShotIndex = 0;
	CutsceneTime = 0.0f;

	if (bRestorePlayerInput)
	{
		UnlockPlayerInput();
	}

	RestoreViewTarget();

	// Props die and placed actors go back where the level author put them, so a
	// cutscene that is not re-entered leaves the level exactly as it found it.
	RestoreAttachedActors();
	DestroyActorsPendingShotEnd();
	DestroyLiveSpawnedActors();

	UE_LOG(LogTemp, Log, TEXT("[GNShot] STOP cutscene='%s' inputRestored=%d"), *FinishedName.ToString(), bRestorePlayerInput ? 1 : 0);

	OnCutsceneFinished(FinishedName);
}

void AGNShotDirectorActor::SkipCutscene()
{
	// An empty list would make LastIndex -1 below. PlayCutscene() already refuses
	// one, but SkipCutscene is BlueprintCallable and the guard is one line.
	if (!bPlaying || !ActiveShotList || ActiveShotList->Shots.Num() == 0)
	{
		return;
	}

	// Jump to the last beat rather than straight to the end: the final beat still
	// has to cut to the closing framing and speak its line, otherwise a skip
	// strands the player on whatever the previous beat was framing.
	const int32 LastIndex = ActiveShotList->Shots.Num() - 1;
	const FGNShot& LastShot = ActiveShotList->Shots[LastIndex];
	StartShot(LastShot);

	UE_LOG(LogTemp, Log, TEXT("[GNShot] SKIP cutscene='%s' last shot '%s' at %.2fs"),
		*ActiveCutsceneName.ToString(), *LastShot.ShotName.ToString(), LastShot.StartTime);

	// Always restoring input: a skip is the player choosing to leave, and the one
	// failure mode a cutscene may not have is holding them in a scene they quit.
	StopCutscene(true);
}

// =========================================================================
// Tick — the world-time accumulator
// =========================================================================

void AGNShotDirectorActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!bPlaying || !ActiveShotList)
	{
		return;
	}

	CutsceneTime += DeltaSeconds;

	const FGNShotList& ShotList = *ActiveShotList;
	const float Duration = GetShotListDuration(ShotList);

	if (CutsceneTime >= Duration)
	{
		if (!ShotList.bLoop || Duration <= 0.0f)
		{
			StopCutscene(true);
			return;
		}
		// Wrapping, not resetting: the remainder of an over-long frame has to be
		// spent inside the new pass, otherwise every hitch would add a frame of
		// dead time to a looped list. Wrapping BEFORE the beat loop below is what
		// lets the first beat of the new pass fire on this same frame.
		CutsceneTime = FMath::Fmod(CutsceneTime, Duration);
		NextShotIndex = 0;
	}

	// Fire every beat that has come due, in array order, in the same frame. A
	// hitch therefore plays the cutscene forward instead of dropping beats: the
	// viewer would have seen those beats too, and the camera lands on the last
	// one due. Skipping instead would silently lose a beat the GDD requires —
	// the grandmother's call at GDD.md:225, or the head turn at :226.
	while (NextShotIndex < ShotList.Shots.Num() && ShotList.Shots[NextShotIndex].StartTime <= CutsceneTime)
	{
		StartShot(ShotList.Shots[NextShotIndex]);
		++NextShotIndex;
	}
}

// =========================================================================
// One beat
// =========================================================================

void AGNShotDirectorActor::StartShot(const FGNShot& Shot)
{
	const FString VoiceId = Shot.TTSLineId.IsNone() ? FString(TEXT("silent")) : Shot.TTSLineId.ToString();

	UE_LOG(LogTemp, Log, TEXT("[GNShot] SHOT '%s' t=%.2fs dur=%.2fs cameraCut=%d voice=%s"),
		*Shot.ShotName.ToString(), Shot.StartTime, Shot.DurationSeconds, Shot.bCutCamera ? 1 : 0, *VoiceId);

	// First, so a beat that asked for its own props to die releases them before
	// this beat's own attachments are made.
	DestroyActorsPendingShotEnd();

	if (Shot.bCutCamera)
	{
		ApplyCameraCut(Shot);
	}

	PlayShotVoice(Shot);
	HandleShotDressing(Shot);

	OnCutsceneShotStarted(Shot);
}

void AGNShotDirectorActor::ApplyCameraCut(const FGNShot& Shot)
{
	if (!CineCamera)
	{
		return;
	}

	// Teleport, not sweep: a cut is a hard cut, and a swept move would report a
	// blocking hit against the set the camera is flying through.
	CineCamera->SetWorldLocationAndRotation(Shot.CameraLocation, Shot.CameraRotation, false, nullptr, ETeleportType::TeleportPhysics);
	if (Shot.FOV > 0.0f)
	{
		CineCamera->SetFieldOfView(Shot.FOV);
	}

	// Staged on the component even with no controller, so a PlayerController that
	// appears mid-cutscene inherits the right framing instead of the pawn's.
	if (APlayerController* PC = CachedPlayerController.Get())
	{
		PC->SetViewTarget(this);
	}
}

void AGNShotDirectorActor::PlayShotVoice(const FGNShot& Shot)
{
	if (Shot.TTSLineId.IsNone())
	{
		return;
	}

	UWorld* World = GetWorld();
	UGNVoiceSubsystem* Voice = World ? World->GetSubsystem<UGNVoiceSubsystem>() : nullptr;
	if (!Voice)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': no UGNVoiceSubsystem — line '%s' dropped, cutscene continues silent."),
			*Shot.ShotName.ToString(), *Shot.TTSLineId.ToString());
		return;
	}

	const EGNVoiceLineId LineId = GNLineIdFromKey(Shot.TTSLineId);
	if (LineId == EGNVoiceLineId::None)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': '%s' is not a subtitles.json key — line dropped, cutscene continues silent."),
			*Shot.ShotName.ToString(), *Shot.TTSLineId.ToString());
		return;
	}

	// UGNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId LineId) — declared at
	// GNVoiceSubsystem.h:141, defined at GNVoiceSubsystem.cpp:537. It loads the
	// manifest on demand (:539) and returns false for an id the manifest does not
	// know (:553-561) or a missing WAV (:596-600), so false is a normal
	// outcome here and never a reason to abort a cutscene.
	if (!Voice->PlayVoiceLine(LineId))
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': PlayVoiceLine refused '%s' — cutscene continues silent."),
			*Shot.ShotName.ToString(), *Shot.TTSLineId.ToString());
	}
}

void AGNShotDirectorActor::HandleShotDressing(const FGNShot& Shot)
{
	// Two independent mechanisms. A prop is set dressing parked at SpawnTransform;
	// a tagged actor is a SUBJECT framed by the shot, parented to the camera so
	// it rides the cut. Neither depends on the other, which is why SpawnClass is
	// gated on bSpawnActor and AttachedActor is not.
	if (Shot.bSpawnActor)
	{
		SpawnShotActor(Shot);
	}

	if (Shot.AttachedActor.IsNone() || !CineCamera)
	{
		return;
	}

	AActor* Target = FindActorByTag(Shot.AttachedActor);
	if (!Target)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': no actor in the level is tagged '%s' — attach skipped."),
			*Shot.ShotName.ToString(), *Shot.AttachedActor.ToString());
		return;
	}

	// Save the placement BEFORE parenting: KeepWorldTransform only fixes the
	// relative transform at attach time, and from then on the actor's world
	// transform is composed from the camera every frame. RestoreAttachedActors()
	// needs the pre-cutscene value to undo that.
	FGNShotAttachedActorState State;
	State.Actor = Target;
	if (const USceneComponent* Root = Target->GetRootComponent())
	{
		State.OriginalParent = Root->GetAttachParent();
		State.OriginalParentSocket = Root->GetAttachSocketName();
	}
	State.OriginalWorldTransform = Target->GetActorTransform();

	if (!Target->AttachToComponent(CineCamera, FAttachmentTransformRules::KeepWorldTransform))
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': could not parent '%s' to the cinematic camera — attach skipped."),
			*Shot.ShotName.ToString(), *Target->GetName());
		return;
	}

	// A one-time placement, not world-space parking: the actor is now a child of
	// the camera, so this world position is stored camera-relative and every
	// later cut carries the subject with it. That is what "rides the shot" means.
	// The rotation is the shot's framing rotation, which is what turns Grandpa
	// toward the lens (GDD.md:226).
	Target->SetActorLocationAndRotation(
		CineCamera->GetComponentLocation() + Shot.AttachOffset, Shot.CameraRotation, false, nullptr, ETeleportType::TeleportPhysics);

	if (!AttachedActorStates.ContainsByPredicate(
			[Target](const FGNShotAttachedActorState& Entry) { return Entry.Actor.Get() == Target; }))
	{
		AttachedActorStates.Add(State);
	}

	if (Shot.bDestroyAttachedOnEnd)
	{
		// This actor was PLACED, not spawned by us, so it outlives the cutscene
		// unless the beat asked for it to go. DestroyActorsPendingShotEnd() runs
		// at the next beat and on stop, so it cannot leak if there is no next
		// beat.
		ActorsPendingShotEnd.Add(Target);
	}
}

AActor* AGNShotDirectorActor::SpawnShotActor(const FGNShot& Shot)
{
	UWorld* World = GetWorld();
	if (!Shot.SpawnClass)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': bSpawnActor is set but SpawnClass is empty — nothing spawned."),
			*Shot.ShotName.ToString());
		return nullptr;
	}
	if (!World || World->bIsTearingDown)
	{
		return nullptr;
	}

	// Stale entries first. A prop destroyed by the level or by a Blueprint leaves
	// a dead weak pointer behind, and counting those against the cap would
	// gradually wedge every later beat's spawn.
	LiveSpawnedActors.RemoveAll([](const TWeakObjectPtr<AActor>& Entry) { return !Entry.IsValid(); });

	if (LiveSpawnedActors.Num() >= MaxLiveSpawnedActors)
	{
		// A hard cap rather than a growable list: a looping shot list, or a
		// PlayCutscene() re-entered mid-cutscene, would otherwise fill the level
		// for as long as it stays loaded.
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': live prop cap %d reached — spawn skipped."),
			*Shot.ShotName.ToString(), MaxLiveSpawnedActors);
		return nullptr;
	}

	FActorSpawnParameters Params;
	// AlwaysSpawn: a cinematic prop that clips the set is a fixed camera problem,
	// not something to resolve by moving the prop out of the shot.
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	AActor* Spawned = World->SpawnActor<AActor>(Shot.SpawnClass, Shot.SpawnTransform, Params);
	if (!Spawned)
	{
		UE_LOG(LogTemp, Warning, TEXT("[GNShot] shot '%s': SpawnActor(%s) returned null."),
			*Shot.ShotName.ToString(), *Shot.SpawnClass->GetName());
		return nullptr;
	}

	LiveSpawnedActors.Add(Spawned);
	return Spawned;
}

AActor* AGNShotDirectorActor::FindActorByTag(FName Tag) const
{
	UWorld* World = GetWorld();
	if (!World || Tag.IsNone())
	{
		return nullptr;
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			return *It;
		}
	}
	return nullptr;
}

// =========================================================================
// Teardown
// =========================================================================

void AGNShotDirectorActor::DestroyActorsPendingShotEnd()
{
	for (const TWeakObjectPtr<AActor>& Entry : ActorsPendingShotEnd)
	{
		if (AActor* Actor = Entry.Get())
		{
			UE_LOG(LogTemp, Log, TEXT("[GNShot] DESTROY beat-scoped actor '%s'"), *Actor->GetName());
			Actor->Destroy();
		}
	}
	ActorsPendingShotEnd.Reset();
}

void AGNShotDirectorActor::DestroyLiveSpawnedActors()
{
	for (const TWeakObjectPtr<AActor>& Entry : LiveSpawnedActors)
	{
		if (AActor* Actor = Entry.Get())
		{
			Actor->Destroy();
		}
	}

	const int32 Destroyed = LiveSpawnedActors.Num();
	LiveSpawnedActors.Reset();

	if (Destroyed > 0)
	{
		UE_LOG(LogTemp, Log, TEXT("[GNShot] DESTROY %d spawned prop(s)"), Destroyed);
	}
}

void AGNShotDirectorActor::RestoreAttachedActors()
{
	int32 Restored = 0;

	for (const FGNShotAttachedActorState& State : AttachedActorStates)
	{
		AActor* Actor = State.Actor.Get();
		if (!Actor)
		{
			// Destroyed by gameplay or by bDestroyAttachedOnEnd — nothing left
			// to put back.
			continue;
		}

		Actor->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);

		if (USceneComponent* OriginalParent = State.OriginalParent.Get())
		{
			// Re-parent first, keeping the world transform, then write the saved
			// world transform. The write makes the result exact whether or not
			// the original parent moved during the cutscene.
			Actor->AttachToComponent(
				OriginalParent, FAttachmentTransformRules::KeepWorldTransform, State.OriginalParentSocket);
		}

		Actor->SetActorTransform(State.OriginalWorldTransform, false, nullptr, ETeleportType::TeleportPhysics);
		++Restored;
	}

	AttachedActorStates.Reset();

	if (Restored > 0)
	{
		UE_LOG(LogTemp, Log, TEXT("[GNShot] RESTORE %d placed actor(s) to their pre-cutscene transform"), Restored);
	}
}

void AGNShotDirectorActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Teardown only, deliberately not StopCutscene(): that broadcasts
	// OnCutsceneFinished, and a Blueprint event fired from EndPlay can land on a
	// world that is already being dismantled. The props still die here, which is
	// the part that leaks actors when it is missed.
	bPlaying = false;
	ActiveShotList = nullptr;
	NextShotIndex = 0;
	CutsceneTime = 0.0f;

	UnlockPlayerInput();
	RestoreAttachedActors();
	DestroyActorsPendingShotEnd();
	DestroyLiveSpawnedActors();
	SavedViewTarget.Reset();
	CachedPlayerController.Reset();

	Super::EndPlay(EndPlayReason);
}

// =========================================================================
// Player state
// =========================================================================

void AGNShotDirectorActor::RestoreViewTarget()
{
	if (APlayerController* PC = CachedPlayerController.Get())
	{
		if (AActor* Target = SavedViewTarget.Get())
		{
			PC->SetViewTarget(Target);
		}
		else
		{
			// The saved target died mid-cutscene (typically the pawn was
			// destroyed). Doing nothing used to leave the view on this director
			// with no log at all, so the player was stuck looking through the
			// last framing with no way to tell why.
			APawn* Pawn = PC->GetPawn();
			UE_LOG(LogTemp, Warning, TEXT("[GNShot] saved view target is stale — %s"),
				Pawn ? TEXT("falling back to the controller's pawn.")
					: TEXT("and the controller has no pawn; the view target is unchanged."));
			if (Pawn)
			{
				PC->SetViewTarget(Pawn);
			}
		}
	}
	SavedViewTarget.Reset();
	CachedPlayerController.Reset();
}

void AGNShotDirectorActor::LockPlayerInput()
{
	if (bPlayerInputLocked)
	{
		return;
	}

	APlayerController* PC = CachedPlayerController.Get();
	if (!PC)
	{
		// Nothing to lock, and the flag stays false so UnlockPlayerInput() is a
		// no-op rather than an unbalanced release.
		return;
	}

	// AController::SetIgnoreMoveInput / SetIgnoreLookInput (Controller.h:360 and
	// :375) are STACKED counters, so exactly one true and one false is the only
	// balanced way in and out. The guard above is what guarantees the pairing
	// across play / stop / skip / EndPlay.
	//
	// Scope, stated honestly: those two gate the legacy axis path only. Enhanced
	// Input never consults IsMoveInputIgnored (a grep of
	// Engine/Plugins/EnhancedInput for that symbol returns nothing), so this does
	// NOT stop AGNCharacter's MoveAction or LookAction. Taking the gameplay
	// mapping context away is the half that locks this project's input, and that
	// is Blueprint's, via OnCutsceneShotStarted / OnCutsceneFinished.
	PC->SetIgnoreMoveInput(true);
	PC->SetIgnoreLookInput(true);
	bPlayerInputLocked = true;
}

void AGNShotDirectorActor::UnlockPlayerInput()
{
	if (!bPlayerInputLocked)
	{
		return;
	}
	bPlayerInputLocked = false;

	// The controller can already be gone if the pawn died or the level swapped
	// under us; the guard on the raw bool above still balances the counters on
	// the controller that took them.
	if (APlayerController* PC = CachedPlayerController.Get())
	{
		PC->SetIgnoreMoveInput(false);
		PC->SetIgnoreLookInput(false);
	}
}
